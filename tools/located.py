"""Where a stop is. A stop is a place of the site only if the map has it and it lies where the timetable puts it: between the stops before and after it, and
within reach of them in the time printed. What the map does not have needs a reason to be there, and says what it is:
  - a town under the name of 1948 (Mauch Chunk, Osborn), a railroad station of today's or yesterday's map (Wikidata), a name read a little wrong: that place
  - a station within a larger town (Journal Square, Clybourn, Western Avenue): the town, with the station beside it
  - the junction, corner or road of a town close by (Scottsville Jct.): a place of its own, between its neighbours
  - a name that several tables print alike, or made of words that names are made of: a place between its neighbours if it is a town by its name; a store, an inn, a camp or an airport is told as a stop near the next town
  - letters that are no name: not shown, and counted here
Everything is decided once for a company and a name, so that the way there and the way back agree."""
import re,math,pickle,json,hashlib,inspect
from functools import lru_cache
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from rapidfuzz import fuzz,process
import clocks,firms
PAIRS=[('l','i'),('i','l'),('v','y'),('e','c'),('c','e'),('h','b'),('b','h'),('rn','m'),('m','rn'),('ii','il'),('t','f'),('f','t'),('u','n'),('n','u'),('n','h'),('e','o'),('o','e'),('0','o'),('1','l'),('tl','ti'),('nn','un'),('a','o'),('o','a'),('r','c'),('rr','r')]      # letters that the reader takes for each other
KINDS={'RSTN','RSTP','RSD','RSTNQ','RSTNB','RYD','MTRO','BUSTN','LCTY','ISL','FY','FYT','LDNG','AIRP','AIRF','AIRB','RSRT','UNIV','SCHC','HTL','PRK','INSM','AREA'}
DISTANT={'AIRP','AIRF','AIRB','RSRT','UNIV','SCHC','HTL','PRK','INSM'}      # only with the very name
STATION=re.compile(r"(?i)\s+((union|amtrak|metra|septa|lirr|mbta|bart|train|railroad|railway|rail|subway|metro|light rail|transit|commuter rail|transportation|intermodal|passenger|metro-north|path|and|freight|depot) )*(station|depot|terminal|stop|(transportation|transit|intermodal) cent(er|re))$")
STREET=re.compile(r"(?i)\b(streets?|str?|sts|avenues?|ave|road|rd|boulevard|blvd|place|pl|square|sq|broadway|b.?way|\d+(st|nd|rd|th|d))\b\.?\W*$")
DEPOT=re.compile(r"(?i)^\W*(penn(a|sylvania)?|union|central|broad st\w*|city|main)\b\W*(sta(tion)?|depot|terminal)\W*$")
B_STATES={'New Jersey','New York','Pennsylvania','Illinois','Massachusetts','Connecticut','California','Maryland','Ohio','Michigan'}
ROADSIDE=re.compile(r"(?i)\b(inn|camps?|stores?|cab[ie]ns?|kabin|garage|serv(ice)?|ser|s\W?s|tavern|rest|restaurant|cafe|hotels?|courts?|farms?|airport|field|school|college|university|hospital|sanator\w*|plants?|motel|lodge|station|sta|house|club|park|theat\w+|pool|bridge|river|creek|p\W?o|office|gate|base|prison|church|golf|ranch|mine|mill|dam|resort|market|nursery|cemetery|boundary|line|tourist|grounds?|crossing|xing|hwy|highway|route|project|homes?|works|co|company|gas|oil|terminal|depot|cafeteria|drug|post)\b")
TAIL=re.compile(r"(?i)[\s,.]*\b(junction|jct|jnct|junc|jn|jct\w|j[eo]t|jetb|junct|corners?|cors?|cornrs?|crossroads|x ?-?roads?|cross ?-?roads?|xrds?|crossing|xing|crsg|road|rd|roads|station|sta|siding|switch|spur|transfer|yard|turn|turnoff|fork|forks|wye|y|p\W?o|airport|depot|ferry|landing|dock|beach|park|city|village|town|limits)\b\W*$")

LONE=re.compile(r"^(?![NSEWLDOÀ] )[A-Z] (?=[A-Z][\w.])|(?<=[a-z.]{2}) (?![NSEW]$)[A-Z]$")      # a letter that is a mark beside the name: 'P Ada', 'Florence Jct. A'
GENERIC=re.compile(r"(?i)^\W*(the |half ?way |highway |bus |old |new |city |state |county |\d+ ?(st|nd|rd|th)? )*(jct|junction|station|sta|crossroads|crossing|corners?|airport|depot|hotels?|college|school|store|inn|camp|cafe|restaurant|garage|line|bridge|park|hospital|post house|terminal|house|office|church|cemetery|stop)\W*$")
SHORT=set('hwys rts rte bway trailways greyhound hosp gen sch bldg hwy hy jct jcts sta stn ser serv rd ave st blvd natl nat govt co cos mt pt ft univ coll mfg apts twp ter term hts crs crsg xing lts lmts dept corp inc bros the try its and for off our two one six ten rds sts pk ctr cem dist bd'.split())
HEAD=re.compile(r"(?i)^\W*(north|south|east|west|upper|lower|old|new|center|centre|mid|n|s|e|w|jct|junction|junction of|jct of|the)\b\W+")
ARTICLE=re.compile(r"^(the|les|los|las|del|le|la|el|de|l|d)(?=[a-z]{4})")
MARK=re.compile(r"(?i)^\W*(?:[a-z]\W+|\d|[lk]?v\d?|ar|a[ei]|[tlikb]r\d?|ly)[\W_]*(?=[a-z]{4})|x?\s*[-\u2014]\s*[a-z][\w ]+ county.*$")      # an 'arrive' or 'leave' that stuck to the name; the county behind it
OUTER=set()      # names such as 'Frankford Junction (Philadelphia)': stations out in a great city
@lru_cache(None)
def full(n):
    n=re.sub(r'(?i)\b(jct|jet|jot|jnct|junc|jn|junct|jct[a-z]|jetb)\b\.?','Junction',n); n=re.sub(r'(?i)\bcor(s|n?rs)?\b\.?$','Corners',n); n=re.sub(r"(?i)\b(x|cross) ?-?(r(oa)?ds?)\b\.?",'Crossroads',n)
    n=re.sub(r'(?i)\bC\.? ?H\b\.?\W*$','Court House',n); n=re.sub(r'(?i)\bspgs?\b\.?','Springs',n); return re.sub(r'(?i)\bpl\b\.?$','Place',re.sub(r'(?i)\b(xing|crsg|crsng)\b\.?','Crossing',n))
def features(R,key,CA,extra=()):
    """Every name of the maps that a stop can have, today's and former ones: (key, state, lat, lon, kind, people, name, the town that a station is in or the name of today); and the words of which names are made."""
    F=[R/f'work/geo/{c}.txt' for c in('US','CA','MX','CU','PR')]; W=R/'work/geo/stations.json'; out=R/'work/geo/names.pkl'
    sig=hashlib.md5((inspect.getsource(features)+inspect.getsource(key)+STATION.pattern+repr([f.stat()[6:9:2] for f in F+[W] if f.exists()])).encode()).hexdigest()
    if out.exists():
        with open(out,'rb') as f:
            if pickle.load(f)==sig: return pickle.load(f)
    L=[]; words=Counter(); seen=set()
    for x in F:
        if not x.exists(): continue
        for l in open(x,encoding='utf8'):
            f=l.split('\t')
            if f[6] in 'PSLT' and x.stem!='CU': words.update(set(re.findall(r"[a-z]{3,}",f[1].lower())))
            if f[6]!='P' and f[7] not in KINDS: continue
            s=f[10] if x.stem=='US' else CA.get(f[10]) if x.stem=='CA' else x.stem
            if not s: continue
            now=re.sub(r' \(.*','',f[1])
            for n in [now]+[n for n in f[3].split(',') if n and n!=f[1] and n[0].isupper() and not re.search(r"[^\w .,'’()-]|\d",n) and '(' not in n and all(ord(z)<592 for z in n)]:
                k=key(n); z=(k,f[4],f[5])
                if len(k)>3 and z not in seen: old=n!=now and fuzz.ratio(k,key(now))<84; seen.add(z); L.append((k,s,round(float(f[4]),3),round(float(f[5]),3),f[7],int(f[14] or 0),n if old else now,now if old else ''))      # a former name, or only another spelling of today's
    for w in json.load(open(W,encoding='utf8')) if W.exists() else ():
        n=STATION.sub('',re.sub(r"\s*\(.*?\)|,.*$",'',w['n'])).strip(); k=key(n)
        if len(k)>3: L.append((k,'',w['lat'],w['lon'],'RAIL',0,n,w.get('a','')))
    tri=Counter()      # which letters follow which in a name: 'Strongheart' could be one, 'Raltrn' could not
    for w,n in words.items():
        z='^^'+w+'$'; tri.update({z[i:i+3]:1 for i in range(len(z)-2)}); tri.update({z[i:i+2]:1 for i in range(len(z)-2)})
    o=(L,{w for w,n in words.items() if n>2},tri); t=out.with_suffix('.tmp')
    with open(t,'wb') as f: pickle.dump(sig,f); pickle.dump(o,f,5)
    t.replace(out); return o
class Map:
    def __init__(self,L,alike):
        self.L=L; self.la=np.array([f[2] for f in L]); self.lo=np.array([f[3] for f in L]); self.town=np.array([f[4].startswith('PPL') or f[4] in('LCTY','RAIL','RSTN','RSTNQ','RSTP') for f in L])
        cell=np.floor(self.la*4).astype(int)*10000+np.floor(self.lo*4).astype(int); o=np.argsort(cell,kind='stable'); c=cell[o]; at=np.flatnonzero(np.r_[True,c[1:]!=c[:-1]]); self.cell={int(c[a]):o[a:b] for a,b in zip(at,np.r_[at[1:],len(c)])}
        self.key=[f[0] for f in L]; self.like=[alike(k) for k in self.key]
    def box(self,p,r):
        d=r/69; e=d/max(.2,math.cos(math.radians(p[0]))); g=[self.cell[i*10000+j] for i in range(math.floor((p[0]-d)*4),math.floor((p[0]+d)*4)+1) for j in range(math.floor((p[1]-e)*4),math.floor((p[1]+e)*4)+1) if i*10000+j in self.cell]
        return np.concatenate(g) if g else np.empty(0,int)
    def far(self,ix,p):
        y=np.radians(self.la[ix]-p[0]); x=np.radians(self.lo[ix]-p[1])*np.cos(np.radians((self.la[ix]+p[0])/2)); return 3959*np.hypot(x,y)
    def state(self,p):
        """the state of a point: that of the towns around it, if they agree"""
        for r in(6,14,30):
            ix=self.box(p,r); ix=[int(i) for i in ix if self.L[i][1]] if len(ix) else []
            if len(ix)<4: continue
            d=self.far(np.array(ix),p); l=[self.L[ix[j]][1] for j in np.argsort(d)[:9]]; s,n=Counter(l).most_common(1)[0]
            return s if n>=.75*len(l) else None
# towns that are part of another one today, or go by another name there
FORMER=[('Fort William','ON',48.382,-89.246,30000),('Port Arthur','ON',48.434,-89.219,30000),('St. Johns','QC',45.307,-73.263,15000),('Macleod','AB',49.726,-113.398,1500),('Port aux Basques','NL',47.572,-59.137,3000)]
@lru_cache(None)
def bare(n):
    n=re.sub(r'\s*[(\[{].*','',n) if len(re.sub(r'\s*[(\[{].*','',n))>3 else n
    return re.sub(r',\s*[A-Za-z][A-Za-z. ]{0,6}\W*$','',n).strip(' .,-*')
@lru_cache(None)
def heart(n):
    """a name without what many names have: (its heart, which way, what kind)"""
    way=kind=''
    while (m:=HEAD.match(n)) and len(n)-m.end()>3:
        w=m[1].lower(); n=n[m.end():]; way+={'n':'north','s':'south','e':'east','w':'west','centre':'center','the':''}.get(w,w)+' '
    while (m:=TAIL.search(n)) and m.start()>2:
        w=m[1].lower(); n=n[:m.start()]; kind+=('junction' if re.match(r'j',w) else 'corners' if w.startswith('cor') else 'crossroads' if w[0]=='x' and w!='xing' or w.startswith('cross') and w!='crossing' else 'road' if w.startswith('r') else 'station' if w.startswith('sta') else '' if w in('town','village','city','limits') else w)+' '
    return n.strip(" .,-'"),way,kind
WORDS=set(); TRI=Counter(); PLAIN=str      # the words of names and which letters follow which, once they are read
FIXED={}; DEPOTS=set('union bus greyhound junction station depot terminal house street avenue highway creek village railroad hotel oakland kentucky central post office airport square market church main bogalusa gilman mccook broadway routes route plaza grocery drug store cafe restaurant'.split())
def mended(n):
    """Junctlon, Vallev, Hillerest: a word that is none, and is one with another of the letters that look like it"""
    def one(m):
        w=m[0]; l=w.lower()
        if l in WORDS or l in SHORT: return w
        if w not in FIXED:
            o={l[:i]+b+l[i+len(a):] for a,b in PAIRS for i in range(len(l)) if l.startswith(a,i)}; o=sorted((z for z in o if z in WORDS),key=lambda z:-TRI['^^'+z[0]]); FIXED[w]=w[0]+o[0][1:] if len(o)==1 and o[0][0]==l[0] else w
        return FIXED[w]
    return re.sub(r'[A-Za-z][a-z]{4,}',one,n)
def proper(n):
    """Is this a name? Every word of it is one of which names are made."""
    if re.search(r"[^\w .,'’&/()-]|_",n) or not re.search(r'[A-Za-z]{3}',n): return False
    w=[x for x in re.findall(r"[A-Za-zÀ-ÿ]+",re.sub(r"['’]s?\b",'',n)) if x.lower() not in SHORT]; return (bool(w) or re.search('[A-Z][a-z]',n) is not None) and all(len(x)<3 or PLAIN(x).lower() in WORDS or x.lower().rstrip('s') in WORDS for x in w) and not re.search(r'\b[a-z]{1,2}$|[a-z][A-Z]{2}|\b[A-Z][a-z]?[A-Z]\b',n)
def likely(n):
    """Could this be a name that the map does not have? Words written as names are, of letters that follow each other in names."""
    if re.search(r"[^\w .,'’&/-]|_|\d",n): return False
    w=[x for x in re.findall(r"[A-Za-zÀ-ÿ]+",re.sub(r"['’]s?\b",'',n)) if len(x)>2 and x.lower() not in SHORT and x.lower() not in WORDS]
    def odd(x):
        z='^^'+PLAIN(x).lower()+'$'; return sum(math.log((TRI[z[i:i+3]]+.05)/(TRI[z[i:i+2]]+2)) for i in range(len(z)-2))/(len(z)-2)
    return all(re.fullmatch(r'[A-ZÀ-Þ][a-zß-ÿ]{3,}|M[ac]c[A-Z][a-z]{2,}',x) and odd(x)>-3.1 for x in w)
def pared(w):
    """a word without the 'ar' or 'lv' that has run into it, if it is a word only then: 'Stationar', 'Depotkr'"""
    m=re.fullmatch(r"([A-Za-z]{4,}?)(ar|arr|lv|lve|kr|br|ly|zar)|((?i:house|depot|station|terminal|bluff|tracks))[a-z]{1,2}",w); m=m and [m[0],m[1] or m[3]]; return m[1] if m and w.lower() not in WORDS and w.lower() not in SHORT and m[1].lower() in WORDS else w
def label(n):
    """A name as the site prints it: without the notes in brackets, reference marks and scraps of the column beside it, its abbreviations written alike."""
    m=re.fullmatch(r'\W*\((.+?)\)?\W*',n); n=m[1] if m else re.sub(r'\s*\(.*$','',n) if re.search(r'[A-Za-z]{2}.*\(',n) else n
    n=re.sub(r'[()\[\]{}"”“§†‡*#^|\\_;:?÷+<>=~`´]+','',re.sub(r"(?<=[a-z]{2})['`´](?=[A-Z][a-z])",' ',n)); n=re.sub(r'^(Ft|St|Ste|Mt)[, ]+(?=[A-Za-z])',r'\1. ',n.strip(' ,-'))
    n=re.sub(r'(?<=[A-Za-z]\.)(?=[A-Za-z][A-Za-z\']|&)|(?<=&)(?=\S)|(?<=[a-z],)(?=\S)',' ',n); n=re.sub(r'^([NSEW])\.? (?=[A-Za-z][a-z]{2})',lambda m:dict(N='North ',S='South ',E='East ',W='West ')[m[1]],n)
    n=re.sub(r"\bJ[ceo]?t\b\.?",'Jct.',n); n=re.sub(r'(?<=[ .])(Rd|Jn|Hosp|P\. ?O|R\. ?R|Sta|Sch|Ave)$',r'\1.',n); n=re.sub(r'(?<=[A-Za-z][a-z]{3})\.(?= [A-Z])|(?<=[a-z]{4})\.$|(?<=\b[A-Z]\.) (?=[A-Z]\.)','',re.sub(r'(?<=Jct\.)(?=\S)',' ',n))
    return re.sub(r'(?:(?<= )|^)(?!(?:and|of|the|at|on|in|by|to|near|via|or|de|du|des|la|le|les|sur|au|aux|et|en|und|von|van|y|el|del|los|las|da|do|dos|d|l)\b)[a-zà-ÿ](?=[\w.])',lambda m:m[0].upper(),re.sub(r'\s+',' ',n).strip(' ,-'))
def told(n):
    """The same for a stop that no map has: a store, an inn, the corner of two highways. -> None if it is no name"""
    n=re.sub(r'^\W*(Ir|Iv|Lv|Ar|Arr|Ara|Kr|Tv|F|P|R|L|I|Ive|Jr|Lvw|Iy|Lr|Nr)\b\.? (?=[A-Z][a-z])','',n); n=re.sub(r'(?<=\d)(Lv|Ar|Kr|lv|ar)$','',n); n=re.sub(r"[A-Za-z]{5,}",lambda m:mended(pared(m[0])),n)
    n=re.sub(r'(?i)\b(hy|hwy|hiway)\b\.? ?','Hwy. ',label(n)); n=re.sub(r'(?i)\bs\.? ?s$|\bser(v|vice)?\b\.? ?(sta|stn)\b\.?$','Service Station',n); n=re.sub(r'(?i)\b(sta|stn)\b\.?$','Station',n); return n
def corner(n):
    """a station or a street corner in a town, or None where the letters make no words"""
    n=re.sub(r'(?i)\s*\(?\bsee note.*$|[§†‡*#^|\\_;:?÷+à].*$','',n); n=re.sub(r'^\W*(Lv|Ly|Iy|Kr|Ar|Tv|Lr|Nr|Llv)\b\W*','',n); n=re.sub(r'^\W*[A-Z](?=\d{3,} )','',n); n=re.sub(r'(?<![\d-])\d?0(?=[a-z]{4})','O',re.sub(r'\(\d+\)?$','',re.sub(r"(?i)\bB'?way\b",'Broadway',n)))
    n=re.sub(r'(?i)\b[l1]{2}th\b','11th',re.sub(r'\b5ist\b','51st',re.sub(r"\bM[ec] ?g[eo]e\w{0,2}\b|\bMc ?Gee\w{0,2}\b",'McGee',re.sub(r'(?i)\bhiway\b','Hwy.',n),flags=re.I)))
    n=re.sub(r"[A-Za-z]{5,}",lambda m:(lambda w,z:z if z.lower() in DEPOTS else w)(pared(m[0]),mended(pared(m[0]))),n); n=re.sub(r"(?<=Post House).{1,4}$",'',n); n=re.sub(r'^\W*\(([^()]+)\)\(.*$',r'\1',n)
    while n.count('(')!=n.count(')'): n=re.sub(r'\)(?=[^)]*$)','',n) if n.count(')')>n.count('(') else re.sub(r'\((?=[^(]*$)','',n)
    m=re.fullmatch(r'\W*\((.+)\)\W*',n); n=(m[1] if m else n).strip(' ,&-/'); w=[x for x in re.findall(r"[A-Za-zÀ-ÿ]{4,}",re.sub(r"['’]s?\b",'',n))]; odd=[x for x in w if PLAIN(x).lower() not in WORDS and x.lower() not in SHORT and x.lower()!='trailways' and not likely(x)]
    return None if len(n)<2 or odd or re.search(r'\d[A-Z][a-z]|\d\d ?\d\dA?r|\b[A-Z]\d[a-z]|\b(?!Mc|Mac|De|La|Le|Du)[A-Za-z]*[a-z][A-Z][a-z]|\b[A-Z]{2}[a-z]{2}',n) else n
def ordinal(n):
    """the Guide prints 63d Street and 42d Street"""
    return re.sub(r'(?<=\d)d\b',lambda m:'nd' if n[m.start()-1]=='2' else 'rd' if n[m.start()-1]=='3' else 'd',n)
SPELT=[(r'\bGrey\. ?(?:Dpt|Dep(?:ot)?)\b\.?','Greyhound Depot'),(r'\bGrey\.','Greyhound'),(r'\b(?:P[eo][nr]n|Penna)\. ?(?=Greyhound)','Pennsylvania '),(r'\bCap\. ?(?=Greyhound)','Capitol '),(r'\bUn\. (?=Bus|Dep|Sta|Term)','Union '),(r'\bCons\. (?=Bus|Term)','Consolidated '),
 (r'\b[NS]\. ?(?=[A-Z][a-z]{2})',lambda m:{'N':'North ','S':'South '}[m[0][0]]),(r'\b[EW]\. ?(?=[A-Z][a-z]|\d)',lambda m:{'E':'East ','W':'West '}[m[0][0]]),(r'\b(?:Jct|Jet)\b\.?','Junction'),(r'\bHwys\b\.?','Highways'),(r'\bHwy\b\.?','Highway'),(r'(?i)(?<=[\w)]) ?\bsts\b\.?',' Streets'),
 (r"(?<=[a-z\d'] )[Ss]t\b\.?(?= ?(?:$|[,.)&]|at\b|and\b|Term|Sta))",'Street'),(r'\bAve?s?\b\.?(?=$|[ ,)&-])','Avenue'),(r'\bBlvd\b\.?','Boulevard'),(r'\bRd\b\.?(?=$|[ ,)&])','Road'),(r'\bSta\b\.?$|\bSta\.(?=\))','Station'),(r'\bX [Rr]oads?\b','Crossroads'),(r'\bX Rd\b\.?','Crossroad'),(r'(?: X| N\.I| - Ar\d*| -| A?ar\d*| Ar\d[\d ]*)$',''),(r' {2,}',' ')]
SPELT=[(re.compile(a),b) for a,b in SPELT]
def infull(n,town):
    """the name of a station in full: Greyhound Depot, 170 North State Street, and not Grey. Dpt., 170 N. State St. None where it only says the town again"""
    n=ordinal(n)
    for a,b in SPELT: n=a.sub(b,n)
    n=n.strip(' ,-'); m=re.match(re.escape(town)+r',? +(?=[A-Z\d][\w. ]{3})',n); n=n[m.end():] if m and not re.match(r'(Central Falls|Heights|Junction|(?:Avenue|Street|Road|Boulevard|Station)$)',n[m.end():]) else n; return n if n and n!=town else None
def names(R):
    """tools/station_names.txt -> {(town, state, name): (name or None, (town, state) or None)}"""
    out={}
    for l in (R/'tools/station_names.txt').read_text(encoding='utf8').splitlines():
        if l[:1] in('','#'): continue
        a=[v.strip() for v in l.split(' | ')]; t=lambda s:tuple(s.rsplit(', ',1)); out[(*t(a[0]),a[1])]=(None if a[2]=='-' else a[2],t(a[3]) if len(a)>3 else None)
    return out
located_={}      # what was found, by the way it was found: for a look at it
def learn(R,B):
    "the words that names are made of, once: a run that takes the settled trips from the last one needs them for the stations"
    global WORDS,TRI,PLAIN,LAND_
    if not WORDS: LAND_,WORDS,TRI=features(R,B.key,B.CA); PLAIN=B.plain
    return LAND_
def locate(keep,R,B,miles):
    """keep: the trips. Every stop of theirs that is not on the map gets its place, or says what it is, or is left out. -> what is told beside the plain names"""
    key,alike=B.key,B.alike; loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=defaultdict(Counter); name=lambda c:c[1][0] if isinstance(c[1],tuple) else c[1]
    L=learn(R,B); M=None; here=defaultdict(Counter); size={}
    for x in keep:
        for c in x['q']:
            if loc(c): here[round(c[1][2][0],2),round(c[1][2][1],2)][c[1]]+=1
    for n,s,la,lo,p in FORMER: i=len(L); L.append((key(n),s,la,lo,'PPL',p,n,''))
    M=Map(L,alike) if FORMER else M
    real={f[0] for f in L if f[4].startswith('PPL') and not f[7]}
    for f in L:
        if f[5] and f[4]!='PPLX': z=(f[0],f[1]); size[z]=max(size.get(z,0),f[5])
    forms={}
    def forms_(n,text):
        """the ways a printed name can be written: {key: how sure}"""
        z=(n,text)
        if z not in forms:
            o={}
            for b in(bare(n),bare(B.clean(B.plain(text or '')))):
                if not b: continue
                for v,s in[(b,100),(full(b),100)]+[(v,96) for v in B.variants(b)]:
                    k=key(v)
                    if len(k)>3: o[k]=max(o.get(k,0),s)
                    if k[:1]=='f' and len(k)>5 or 'function' in k: k=re.sub('function','junction',re.sub('^f','j',k)); o[k]=max(o.get(k,0),s-3)      # a slanted J is read as F: Fournal Square
            if not any(k in real for k in o):
                for b in(bare(n),bare(B.clean(B.plain(text or '')))):
                    for w,s in((MARK.sub('',b),94),(re.sub(r'\W+[A-Za-z](\W[A-Za-z])?\W*$','',b),93),(b[:-1],93),(b[:-2] if len(b)>8 else '',92)):      # and a letter or two behind it: 'Brighamr', 'Mapleton C', 'Underwoodof'
                        k=key(w)
                        if len(k)>4 and k!=key(b) and k in real: o[k]=max(o.get(k,0),s)
            forms[z]=o,heart(full(bare(n)))
        return forms[z]
    hearts={}
    def heart_(i):
        if i not in hearts: h=heart(L[i][6]); hearts[i]=(key(h[0]),h[1],h[2])
        return hearts[i]
    def within(m,a,b,da,db,more=0):
        """the names of the map between two stops, in reach of both: [(number, detour in miles)]"""
        v=1. if m=='train' else .8; da,db=(None if d is None else 10 if d<-5 else max(0,d) for d in(da,db)); ra=4+more+v*(da or 0); rb=4+more+v*(db or 0)
        if a and b:
            D=miles(a[2],b[2])
            if D>260: return np.empty(0,int),None,D
            lim=1.2*D+5+2*more; ix=M.box(((a[2][0]+b[2][0])/2,(a[2][1]+b[2][1])/2),lim/2)
            if not len(ix): return ix,None,D
            x,y=M.far(ix,a[2]),M.far(ix,b[2]); g=(x+y<=lim)&(x<=ra)&(y<=rb); return ix[g],np.minimum(6,.3*np.maximum(0,x+y-D)[g])+5*np.abs(x/np.maximum(1,x+y)-da/max(1,da+db))[g],D
        p,r=(a,ra) if a else (b,rb); r=min(60,r); ix=M.box(p[2],r)
        if not len(ix): return ix,None,None
        x=M.far(ix,p[2]); g=x<=r; return ix[g],.08*x[g],None
    def contexts():
        C=defaultdict(list)
        for x in keep:
            q=x['q']; last=None; before=[None]*len(q)
            for i,c in enumerate(q):
                before[i]=last
                if loc(c): last=c
            nx=None
            for i in range(len(q)-1,-1,-1):
                c=q[i]
                if loc(c): nx=c; continue
                a=before[i]; C[x['m'],x['op'],name(c),c[1][1] if isinstance(c[1],tuple) else '',a and a[1],nx and nx[1],a and c[0]-a[0],nx and nx[0]-c[0],c[4] if len(c)>4 else ''].append((x,c))
        return C
    def town(i):
        """what a name of the map is on the site: (town, station in it)"""
        k,s,la,lo,kind,pop,n,at=L[i]; p=(la,lo)
        if kind=='RAIL':
            t=re.sub(r"(?i)\b(charter |civil )?township\b.*|^city of |,.*",'',at).strip(); k_=key(t)
            if t in('The Bronx','Brooklyn','Manhattan','Queens','Staten Island','New York City'): return ('New York','NY',(40.714,-74.006)),n,(p,t.replace('The ','').replace(' City',''))
            if t and k_!=k:
                ix=M.box(p,7); c=[int(j) for j in ix if L[j][0]==k_ and L[j][4].startswith('PPL')] if len(ix) else []
                if c: j=max(c,key=lambda j:L[j][5]); return called(L[j][6],L[j][1],(L[j][2],L[j][3])),n,(p,L[j][6])
            elif t in B_STATES:
                p_=city(p); s=M.state(p)
                if p_ and size.get((key(p_[0]),p_[1]),0)>=20000 and key(p_[0])!=k: return p_,n,(p,p_[0])
            s=M.state(p)
        return (called(n,s,p),None,None) if s else (None,None,None)
    def called(n,s,p):
        """a place that the site has already, under this or its other name"""
        l=[z for z in here.get((round(p[0],2),round(p[1],2)),()) if z[1]==s and (miles(z[2],p)<.4 or key(z[0])==key(n))]
        return max(l,key=lambda z:here[round(p[0],2),round(p[1],2)][z]) if l else (n,s,p)
    spot={}; how_={}; was_={}
    def put(c,p,how,label=None,n='',at=None):
        was=name(c); c[1]=p
        if label and at: spot[id(c)]=at
        c[2]&=~32; how_[id(c)]=how; st[how]+=1; show[how][was,p[0],p[1],label or '']+=1
        if label:
            c[3]=(ordinal(label),0)
        here[round(p[2][0],2),round(p[2][1],2)][p]+=1
    seen={}
    def onmap():
        C=contexts(); geo=defaultdict(list); G_=defaultdict(list); got={}
        for z in C:
            if z not in seen: geo[z[0],z[4],z[5],z[6],z[7]].append(z)
        for (m,a,b,da,db),Z in geo.items():
            if not a and not b: continue
            ix,cost,D=within(m,a,b,da,db)
            if not len(ix): continue
            K=[M.key[i] for i in ix]; K_=[M.like[i] for i in ix]; pos=defaultdict(list); two=a and b
            for j,k in enumerate(K): pos[k].append(j)
            for z in Z:
                F,(h,way,kind)=forms_(z[2],z[8]); o={}
                for k,s in F.items():
                    for j in pos.get(k,()): o[j]=max(o.get(j,0),s)
                    if k[0] in 'tledhwn' or len(k)>5:
                        for j in pos.get(ARTICLE.sub('',k),()): o[j]=max(o.get(j,0),94)
                k=next(iter(F),''); hk=key(h)
                if two and len(k)>4 and not o:      # 'Delray' is Delray Beach
                    for j,t in enumerate(K):
                        if t.startswith(k) and L[ix[j]][5]>=500 and heart_(ix[j])[0]==k and not heart_(ix[j])[1] and re.fullmatch(r'(beach|city|village|town|park|springs|station|)',t[len(k):]): o[j]=92
                if len(k)>4:
                    for q_,l_,less in((k,K,0),(alike(k),K_,3)):
                        for _,s,j in process.extract(q_,l_,scorer=fuzz.ratio,score_cutoff=82+less if two else 90+less,limit=6):
                            if o.get(j,0)>=s-less or L[ix[j]][4] in DISTANT and s<95: continue
                            hj,wj,kj=heart_(ix[j])
                            if kind and s<95 and hj!=hk and hk in pos: continue      # Clinton Junction is by Clinton, not Milton Junction
                            if wj!=way or kj!=kind or len(hk)>2 and len(hj)>2 and fuzz.ratio(hk,hj)<(76 if two else 86): continue
                            if hk.startswith('saint') and hj.startswith('saint') and fuzz.ratio(hk[5:],hj[5:])<76: continue
                            o[j]=s-less
                for j in list(o):
                    i=ix[j]; f=L[i]
                    if f[7] and f[4]!='RAIL' and any(key(p[0])==key(f[7]) for p in here.get((round(f[2],2),round(f[3],2)),())): del o[j]      # the town goes by today's name here already: it is not the one
                    elif o[j]<90 and two and cost[j]>(2.5 if key(bare(z[2])) in real else 4): del o[j]      # read a little wrong, and a little out of the way: another place
                    elif f[4]=='RAIL' and (size.get((f[0],z[3] or (a or b)[1]),0)>=20000 or not two and STREET.search(f[6]) and cost[j]>.4): del o[j]
                if o: got[z]={int(ix[j]):s-cost[j]+min(3,math.log10(L[ix[j]][5]+1)/2)-(4 if z[3] and L[ix[j]][1] and L[ix[j]][1]!=z[3] else 0)-(0 if M.town[ix[j]] else 3) for j,s in o.items()}
                seen[z]=got.get(z)
        for z in C:
            if seen.get(z): got[z]=seen[z]; G_[z[0],z[1],next(iter(forms_(z[2],z[8])[0]))].append(z)
        for g,Z in G_.items():      # one company, one name: one place, where the most of its trips can have it
            Z=[z for z in Z if z in got]
            while Z:
                v=Counter(); w=Counter()
                for z in Z:
                    for i,s in got[z].items(): v[i]+=len(C[z]); w[i]+=s*len(C[z])
                top=max(v.values()); i=max((i for i in v if v[i]>=.8*top),key=lambda i:(w[i]/v[i]+4*v[i]/top,-i)); p,l,at=town(i)
                for z in Z:
                    if i in got[z] and p:
                        for x,c in C[z]: put(c,p,'station in a town' if l else 'on the map',l,at=at)
                Z=[z for z in Z if i not in got[z]]
    def onmap_(n,e,r):
        """a junction that the map has by its full name near where it was put"""
        k=key(full(n)); g=[i for i in M.box(e,r) if L[i][0]==k and L[i][4] not in DISTANT]
        return town(min(g,key=lambda i:miles((L[i][2],L[i][3]),e))) if g else (None,None,None)
    def said(z):
        """the name as it is printed, with its small words written alike"""
        a,b=bare(B.clean(B.plain(z[8] or ''))),bare(z[2]); n=a if len(key(a))>3 and (proper(a) or not proper(b)) else b; n=re.sub(r'(?i)[ .(]+h\.? ?s\.?[ \d.]*[\d⁄/½¼¾].*$|(?<=j[ceo]t)\.?\s*[\d⁄/½¼¾][\d⁄/½¼¾ ]*\s?[nsew]?\d*$','',re.sub(r"(?<=[a-z]{2})['`´](?=[A-Z][a-z])",' ',n)); n=re.sub(r"\b(Ma?c)l(?=[bcdfghjklmnpqrstvwxz])",r'\1I',re.sub(r"\b([FSM])['’]t\b",r'\1t',n)); n=mended(re.sub(r'(?i)\b[fj]un[ce]?tion\b','Junction',re.sub(r'[\s#^*§†‡+|.,:;]+$','',n))); n=re.sub(r'(?i)\b(jct|jet|jot|jnct|junc|jn|junct|jct[a-z]|jetb)\b\.?','Jct.',re.sub(r"(?i)\b(x|cross) ?-?(r(oa)?ds?)\b\.?",'Crossroads',n))
        n=re.sub(r'(?i)\bcor(s|n?rs)\b\.?$','Corners',re.sub(r'(?i)\bcor\b\.?$','Corner',n)); return B.spaced(n) if B.GLUED.search(n) else n
    def between(a,b,da,db,p=None):
        """about where a stop is: as far along as the clock says, or beside the town it is named after"""
        da,db=max(1,da),max(1,db); u=da/(da+db)
        if p is not None:
            k=math.cos(math.radians(p[0])); y,x=b[0]-a[0],(b[1]-a[1])*k; n=y*y+x*x; u=min(1,max(0,((p[0]-a[0])*y+(p[1]-a[1])*k*x)/n)) if n else 0
        return round(a[0]+u*(b[0]-a[0]),3),round(a[1]+u*(b[1]-a[1]),3)
    def cities():
        """A street where a train stops is one of the city beside it."""
        found=[]; votes=defaultdict(Counter)
        for z,l in contexts().items():
            m,op,n,s,a,b,da,db,text=z; raw=re.sub(r'\s+',' ',re.sub(r'^\W+|(?<=[a-z])[\'`´](?=[A-Z])',' ',B.plain(text or n))).strip()
            if m!='train' or not(a or b): continue
            raw=re.sub(r'^\W*\((.*?)\)?\W*$',r'\1',raw) if text and text.strip()[:1]=='(' else raw; t=re.search(r'\(([A-Z][a-z]{3,}[a-z ]*)\)?\W*$|,\s*([A-Z][a-z]{3,}[a-z ]*)\W*$',raw); n=re.sub(r'\([^)]*\)|[(,].*$','',raw).strip()
            if not STREET.search(n) and not DEPOT.match(n) and not(re.search(r'(?i)\bhotel\b',n) and any(p[:2]==('New York','NY') and d<=20 for p,d in((a,da),(b,db)) if p)): continue
            near=[(p,d) for p,d in((a,da),(b,db)) if p and -5<=d<=30]
            if not near: continue
            e=between(a[2],b[2],da,db) if a and b and miles(a[2],b[2])<40 else min(near,key=lambda v:v[1])[0][2]; t=t and key(t[1] or t[2])
            p=t and next((called(L[i][6],L[i][1],(L[i][2],L[i][3])) for i in M.box(e,9) if L[i][0]==t and L[i][4].startswith('PPL')),None) or city(e)
            if p and (miles(p[2],e)<=3+.25*max(d for _,d in near) or any(p==q for q,_ in near)):
                n=street(n); found.append((m,op,n,p,e,l)); votes[m,op,key(n)][p]+=len(l)*(100 if t and key(p[0])==t else 1)
        for m,op,n,p,e,l in found:      # one company, one street: one city, that printed beside it or the one most of its trips say
            p=max((q for q in votes[m,op,key(n)] if q==p or miles(q[2],e)<=9),key=lambda q:votes[m,op,key(n)][q])
            for x,c in l: put(c,p,'street of a town',n,at=(e,p[0]))
    def city(e):
        """the city a point is in: the larger, the farther it reaches, but not over the line of its state"""
        s_=M.state(e); o=[(math.log10(L[i][5])*2.5-miles((L[i][2],L[i][3]),e),i) for i in M.box(e,10) if L[i][5]>=8000 and L[i][1]==s_ and L[i][4]!='PPLX' and L[i][4].startswith('PPL') and not L[i][7]]
        if not o: return None
        i=max(o)[1]; return ('New York','NY',(40.714,-74.006)) if L[i][6] in('The Bronx','Brooklyn','Manhattan','Queens','Staten Island','New York City') else called(L[i][6],L[i][1],(L[i][2],L[i][3]))
    def street(n):
        n=re.sub(r'^\W*[A-Z],\s*|^[\d.]+\w*\.(?=[A-Z])','',n).strip(' .,'); n=re.sub(r'\bAve?\b\.?$','Avenue',re.sub(r'\bStr?\b\.?$','Street',re.sub(r'\b(Blvd)\b\.?$','Boulevard',re.sub(r'\bRd\b\.?$','Road',n))))
        if n[:1]=='F' and not proper(n) and proper('J'+n[1:]): n='J'+n[1:]
        return mended(n)
    def bynext():
        """The junction, the corner or the road of a town close by: between its neighbours, as near to the town as they allow."""
        G_=defaultdict(list)
        for z,l in contexts().items():
            m,op,n,s,a,b,da,db,text=z; n=said(z); h,way,kind=heart(full(n)); k=key(h)
            if not(a or b) or not way and not kind or len(k)<4 or re.search(r'\d',n): continue
            ix,cost,D=within(m,a,b,da,db,10)
            if not len(ix) or D and D>70: continue
            g=[int(i) for i,j in sorted(zip(ix,cost),key=lambda v:v[1]) if M.town[i] and (M.key[i]==k or len(k)>5 and fuzz.ratio(M.key[i],k)>=91)]
            if not g: continue
            i=max(g,key=lambda i:(M.key[i]==k,math.log10(L[i][5]+1)-.15*min(miles((L[i][2],L[i][3]),p[2]) for p in(a,b) if p))); p=(L[i][2],L[i][3])
            if not a or not b:
                if miles(p,(a or b)[2])>18: continue
                e=p
            else: e=between(a[2],b[2],da,db,p)
            p_,name_,at_=onmap_(n,e,6)
            if p_:
                for x,c in l: put(c,p_,'station in a town' if name_ else 'on the map',name_,at=at_)
                continue
            if miles(e,p)<=12: G_[key(n)].append((e,z,l,n))
        settle(G_,'junction or corner of a town')
    def settle(G_,how):
        """one name in one region is one place"""
        for k,l in G_.items():
            while l:
                w=max(l,key=lambda v:sum(len(u[2]) for u in l if miles(u[0],v[0])<=12))[0]; near=[u for u in l if miles(u[0],w)<=12]; l=[u for u in l if miles(u[0],w)>12]
                e=tuple(sorted(u[0][i] for u in near)[len(near)//2] for i in(0,1)); s=M.state(e); names=Counter(); [names.update({u[3]:len(u[2])}) for u in near]
                if not s:
                    v={p[1] for u in near for p in u[1][4:6] if p}
                    if len(v)!=1: continue
                    s=v.pop()
                n=names.most_common(1)[0][0]; p=called(n,s,e); p=p if heart(full(p[0]))[1:]==heart(full(n))[1:] and key(heart(p[0])[0])==key(heart(n)[0]) else (n,s,e)
                for _,z,calls,_ in near:
                    for x,c in calls: put(c,p,how)
    def own():
        """Letters that are no name, where the company has a town just there: 'Gaaserrg Oart' is Galesburg, 'Mowark' is Newark."""
        T_=defaultdict(Counter)
        for x in keep:
            for p in {c[1] for c in x['q'] if loc(c)}: T_[x['m'],x['op']][p]+=1
        for z,l in contexts().items():
            m,op,n,s,a,b,da,db,text=z; n=said(z); k=key(n)
            if (len(k)<4 or proper(n)) and (len(k)<5 or k in real or not(a and b) or ' ' in n) or heart(full(n))[2] or STREET.search(n) or ROADSIDE.search(n): continue
            o=[]; v=1. if m=='train' else .8
            for p in T_[m,op]:
                if a and miles(p[2],a[2])>5+v*max(5,da) or b and miles(p[2],b[2])>5+v*max(5,db) or a and b and miles(p[2],a[2])+miles(p[2],b[2])>1.25*miles(a[2],b[2])+6: continue
                h=key(p[0])
                if re.search(r'\d',p[0]): continue
                o.append((max(fuzz.ratio(k,h),fuzz.ratio(alike(k),alike(h))-3,(fuzz.partial_ratio(h,k)-88)*2+62 if 4<len(h)<=len(k) else 0),T_[m,op][p],p))
            o.sort(key=lambda v:(-v[0],-v[1]))
            if o and o[0][0]>=(61 if a and b else 74)+(17 if likely(n) or proper(n) else 0) and (len(o)<2 or o[0][0]-o[1][0]>=8):
                for x,c in l: put(c,o[0][2],'read wrong: a town of the same company')
    def scraps():
        """'Kson' between Sherburn and Lakefield is Jackson, 'P Ada' is Ada and 'Norris O' is Norris: the first letters were lost, or a mark beside the name ran into it, and the map has a town of the rest just there."""
        for z,l in contexts().items():
            m,op,n,s,a,b,da,db,text=z; n=said(z); w=LONE.sub('',n).strip(); k=key(full(w))
            if not(a and b) or len(k)<3 or re.match(r'(?i)(alta|miss|mass|penna?|tenn|wash|sask|minn|conn|okla)\b',w) or w==n and (len(k)<4 or proper(n) and len(k)>5): continue
            ix,cost,D=within(m,a,b,da,db); o=[(cost[j] if cost is not None else 0,i) for j,i in enumerate(ix) if L[i][4] not in DISTANT and (w!=n and M.key[i]==k or len(k)>3 and M.key[i].endswith(k) and 0<len(M.key[i])-len(k)<4 and L[i][4].startswith('PPL') and L[i][5]>=1000)]
            if len({L[i][0] for _,i in o})==1:
                p,station,at=town(min(o)[1])
                for x,c in l*(p is not None): put(c,p,'the rest of a name',station,'',at)
            elif w!=n:
                for x,c in l: c[1]=w; st['a lone letter beside a name']+=1
    def region():
        """A company of which the map knows next to nothing runs somewhere else: the American Railroad in Puerto Rico. The land that has the most of its names is the one."""
        firms=defaultdict(list); land=defaultdict(lambda:defaultdict(list))
        for x in keep: firms[x['m'],x['op']].append(x)
        for f in L:
            if M_TOWN(f): land[f[0]][f[1]].append(f)
        for (m,op),X in firms.items():
            calls=[c for x in X for c in x['q']]; names={key(bare(name(c))) for c in calls}
            if len(names)<6 or sum(map(loc,calls))>.4*len(calls): continue
            v=Counter(s for k in names for s in land.get(k,())); s,n=v.most_common(1)[0] if v else ('',0)
            if n<.6*len(names) or n<1.5*(v.most_common(2)[1][1] if len(v)>1 else 0): continue
            for c in calls:
                g=land.get(key(bare(name(c))),{}).get(s)
                if g: f=max(g,key=lambda f:f[5]); put(c,called(f[6],s,(f[2],f[3])),'a company in another land')
                elif loc(c): c[1]=c[1][0]
    M_TOWN=lambda f:f[4].startswith('PPL') and not f[7] and f[4]!='PPLX'
    def late():
        """A town of the map that is on the way, but not in the time printed: the time was read wrong, not the name."""
        at=defaultdict(list)
        for i,f in enumerate(L):
            if M_TOWN(f) and f[5]>=3000: at[f[0]].append(i)
        T_=defaultdict(set)
        for x in keep:
            for c in x['q']:
                if loc(c): T_[x['m'],x['op']].add((key(c[1][0]),c[1][1]))
        for z,l in contexts().items():
            m,op,n,s,a,b,da,db,text=z; n=said(z); g=[i for i in at.get(key(n)) or at.get(key(MARK.sub('',n))) or () if (L[i][0],L[i][1]) in T_[m,op]]
            if not g or not(a or b): continue
            d=lambda i:sum(miles((L[i][2],L[i][3]),p[2]) for p in(a,b) if p); i=min(g,key=d); D=miles(a[2],b[2]) if a and b else 0
            if D>30 and d(i)<=1.35*D+15 or not(a and b) and d(i)<=60:
                for x,c in l: put(c,called(L[i][6],L[i][1],(L[i][2],L[i][3])),'on the way, at a time that cannot be'); c[2]|=8
    def rest():
        """Names that no map has."""
        C=contexts(); tab=defaultdict(set); big={(f[0],f[1]) for f in L if M_TOWN(f) and f[5]>=5000}; anybig={k for k,_ in big}; G_=defaultdict(list); gone=set(); near=defaultdict(Counter)
        for z,l in C.items():
            for x,_ in l: tab[key(said(z))].add(x['t'])
        served=defaultdict(set)
        for x in keep:
            for c in x['q']:
                if loc(c) and people(c[1])>=20000: served[x['m'],x['op']].add(key(c[1][0]))
        road=lambda n:bool(re.match(r'(?i)(jct|junction)\b.*\d',n))
        for z,l in C.items():
            m,op,n,s,a,b,da,db,text=z; n=said(z); k=key(n); D=miles(a[2],b[2]) if a and b else None
            if not(proper(n) or likely(n) or road(n)) or not ROADSIDE.search(n) and {k,key(MARK.sub('',n))}&served[m,op] or len(k)<4 or n[0]=='(' or re.fullmatch(r'(\w{1,2}[. ]+)+\w{0,2}\.?',n) or not ROADSIDE.search(n) and any((k,p[1]) in big for p in(a,b) if p) or D is not None and D>100 and (k in anybig or not proper(n)):
                l=[(x,c) for x,c in l if id(c) not in was_ or not proper(n)]
                for x,c in l: gone.add(id(c)); show['left out'][name(c),a and a[0],b and b[0],'']+=1
                st['left out: no name, or a town that cannot be there']+=len(l); continue
            if D is not None and not GENERIC.match(n) and D<=60 and da>=0 and db>=0 and not re.search(r'\d',n) and not STREET.search(n) and (m=='train' and proper(n) or not ROADSIDE.search(n) and len(tab[k])>1): G_[k].append((between(a[2],b[2],da,db),z,l,n))
        settle(G_,'a town or station that no map has, between its neighbours')
        made=defaultdict(list)
        for x in keep:
            for c in x['q']:
                if loc(c) and len(c)>4 and key(c[1][0]) in G_ and c[1] not in made[key(c[1][0])]: made[key(c[1][0])].append(c[1])
        for z,l in contexts().items():
            m,op,n,s,a,b,da,db,text=z; n=said(z); o=[p for p in made.get(key(n),()) if all(miles(p[2],q[2])<=8+.9*max(0,d) for q,d in((a,da),(b,db)) if q)] if a or b else []
            if o:
                for x,c in l: put(c,o[0],'the same elsewhere')
                continue
            for q,d in((a,da),(b,db)):
                if q and 0<=d<=45: near[m,op,key(n)][q]+=len(l)*(60-d)
        tell=[]; spelt=defaultdict(Counter)
        for z,l in contexts().items(): spelt[key(said(z))][said(z)]+=len(l)
        for z,l in contexts().items():
            m,op=z[:2]; n=said(z); v=near.get((m,op,key(n))); p=v and v.most_common(1)[0][0]; n=max(spelt[key(n)].items(),key=lambda v:(v[1],v[0]))[0]
            for x,c in l:
                if id(c) in gone: continue
                n_=told(n); show['told beside its next town'][n,p and p[0],p and p[1],'']+=1; c[1]=n_; tell.append((c,m,p)); st['told beside its next town']+=1
        for x in keep: trim(x,[c for c in x['q'] if id(c) not in gone])
        return tell
    def onespot():
        """Peterborough and Peterboro, Ste.-Adele and Sainte-Adèle: one town in two spellings. That of the map stays, or the one more often printed."""
        n=Counter(c[1] for x in keep for c in x['q'] if loc(c)); cell=defaultdict(list); new={}; k_=lambda p:re.sub('^sainte','saint',key(p[0]))
        for p in n: cell[round(p[2][0]*20),round(p[2][1]*20)].append(p)
        for (y,x),l in list(cell.items()):
            for p in l:
                for q in [q for j in(-1,0,1) for i in(-1,0,1) for q in cell.get((y+j,x+i),())]:
                    if p==q or p[1]!=q[1] or k_(p)==k_(q)==key(p[0]) or miles(p[2],q[2])>(1.5 if heart(full(p[0]))[2]==heart(full(q[0]))[2] else .4) or (n[q],q[0])<(n[p],p[0]): continue
                    a,b=heart(full(p[0])),heart(full(q[0]))
                    if a[1]!=b[1] or re.sub('beach|city','',a[2]).strip()!=re.sub('beach|city','',b[2]).strip() or re.search(r'\d',p[0]+q[0]): continue
                    s=100 if k_(p)==k_(q) or key(a[0])==key(b[0]) else fuzz.ratio(key(a[0]),key(b[0]))
                    if s>=(86 if not(key(p[0]) in real and key(q[0]) in real) else 100): new[p]=q; show['one town in two spellings'][p[0],q[0],q[1],'']+=n[p]
        for x in keep:
            for c in x['q']:
                while c[1] in new: c[1]=new[c[1]]
        st['one town in two spellings']=sum(n[p] for p in new)
    people=lambda p:size.get((key(p[0]),p[1]),0)
    def misfits():
        """Stops that have a place where they cannot be: too far to be reached in the time, or off the line under another name than the printed one. They are looked for again, by what is printed."""
        bad=defaultdict(list); all_=Counter(); read={}
        zone=lambda p:60*B.ZONE.get(p[1],1); reach=lambda m,a,b:miles(a[1][2],b[1][2])<=10+(1.3 if m=='train' else 1.)*max(4,abs(b[0]-a[0]+zone(b[1])-zone(a[1])))
        for x in keep:
            q=[c for c in x['q'] if loc(c)]; m=x['m']
            for i,c in enumerate(q):
                g=(m,x['op'],c[1]); all_[g]+=1; a=next((d for d in reversed(q[:i]) if d[1]!=c[1]),None); b=next((d for d in q[i+1:] if d[1]!=c[1]),None); t=c[4] if len(c)>4 else ''
                if not a and not b: continue
                slow=[d for d,o in((a,reach(m,a,c) if a else 1),(b,reach(m,c,b) if b else 1)) if not o]; D=miles(a[1][2],b[1][2]) if a and b else 0; way=miles(a[1][2],c[1][2])+miles(c[1][2],b[1][2])-D if a and b else 0
                off=slow or way>max(8,.5*D); z=(t,c[1])
                if z not in read:      # by the printed name: another place, a junction of it, the junction of another town close by
                    n=full(bare(B.clean(B.plain(t)))) if t else ''; k=key(n); a_,b_=heart(n),heart(full(c[1][0])); h_=key(a_[0]); other=len(k)>4 and proper(n) and fuzz.ratio(k,key(c[1][0]))<95 and not key(c[1][0]).startswith(k) and key(b_[0] or c[1][0]) not in k
                    if other and people(c[1])>=20000 and(STREET.search(n) or re.search(r'(?i)\d|\b(term\w*|depot\w*|dpt|sta(tion)?|hotel|ave|st)\b',n)): other=False      # a station of the city that it has
                    read[z]=other,len(k)>4 and a_[2].strip() in('junction','crossroads','corners') and b_[2]!=a_[2] and h_==key(b_[0]),other and b_[2]==a_[2] and fuzz.ratio(h_,key(b_[0]))<85 and any(L[i][0]==h_ and M_TOWN(L[i]) for i in M.box(c[1][2],15))
                other,fork,near_=read[z]; other=other and not c[3]; fork=off and fork or other and near_ and way>1
                small=slow and (way>max(15,.5*D) if a and b else max(miles(d[1][2],c[1][2]) for d in slow)>60) and people(c[1])<5000 and (len(slow)==(a is not None)+(b is not None) and len(slow)>1 or all(people(d[1])>=people(c[1]) for d in slow))
                if off and other or off and small or fork: bad[g].append((c,other or fork))
        for g,l in bad.items():
            for c,sure in l:
                if sure or len(l)>=.5*all_[g]: show['moved from where it could not be'][name(c),(c[4] if len(c)>4 else ''),'','']+=1; st['moved from where it could not be']+=1; was_[id(c)]=(c,c[1],sure); c[1]=c[1][0]
    def second():
        """The second station of a city, where the trains that come from afar stop once more before or after the main one: Tower Grove is St. Louis. Where the next stop out is near as well it is a suburb."""
        n=defaultdict(Counter); calls=defaultdict(list)
        for x in keep:
            if x['m']!='train': continue
            q=[c for c in x['q'] if loc(c)]
            for i,c in enumerate(q):
                if c[3] or people(c[1])>=5000: continue
                a=next((d for d in reversed(q[:i]) if d[1]!=c[1]),None); b=next((d for d in q[i+1:] if d[1]!=c[1]),None)
                g=(x['op'],c[1]); v=[(d,o) for d,o in((a,b),(b,a)) if d and people(d[1])>=200000 and d[1][1]==c[1][1] and miles(d[1][2],c[1][2])<=6 and abs(d[0]-c[0])<=16]; calls[g].append(c)
                if v and (v[0][1] is None or miles(v[0][1][1][2],c[1][2])>12): n[g][v[0][0][1]]+=1
        for g,v in n.items():
            p,k=v.most_common(1)[0]
            if k>=.6*len(calls[g]) and not re.search(r'(?i)junction|jct',g[1][0]):
                for c in calls[g]: put(c,p,'second station of a city',c[1][0])
    def twins():
        """Of several towns with one name the one next door: Nashville beside Murfreesboro in Arkansas is not that of Tennessee, though a time that was read half a day off would let a train get there. And a village
        where the company has no other train is the town of that name where it has many: Portland is in Maine."""
        of=defaultdict(list); calls=defaultdict(Counter); at=defaultdict(set); land=Counter(); whole=Counter(); busy=Counter()      # land: how often a company calls in a state; whole: in all; busy: how often anyone calls in a town
        for x in keep:
            for c in x['q']:
                if loc(c): calls[x['m'],x['op'],key(bare(c[1][0]))][c[1]]+=1; at[key(bare(c[1][0]))].add(c[1]); land[x['op'],c[1][1]]+=1; whole[x['op']]+=1; busy[c[1]]+=1
        for i,f in enumerate(L):
            if f[0] in at and M.town[i] and f[4]!='RAIL' and f[1]: of[f[0]].append(i)
        zone=lambda p:60*B.ZONE.get(p[1],1); took=lambda a,c:c[0]-a[0]+zone(c[1])-zone(a[1]); new={}
        for x in keep:
            q=[c for c in x['q'] if loc(c)]; m=x['m']; v=1.3 if m=='train' else 1.
            day=x['q'][0][0]//1440 if x['q'] else 0
            for i,c in enumerate(q):
                a=next((d for d in reversed(q[:i]) if loc(d) and d[1]!=c[1]),None); b=next((d for d in q[i+1:] if loc(d) and d[1]!=c[1]),None); nb=[(d,abs(took(d,c))) for d in(a,b) if d]; k=key(bare(c[1][0]))
                if not nb or c[3]: continue
                here_=sum(miles(d[1][2],c[1][2]) for d,_ in nb)
                if here_<60: continue
                n=calls[m,x['op'],k]; small=people(c[1])<5000; z=(m,x['op'],c[1],*(d[1] for d,_ in nb),*(t for _,t in nb))
                if z not in new:
                    best=None
                    for o in [p for p in at[k] if p!=c[1]]+[called(L[j][6],L[j][1],(L[j][2],L[j][3])) for j in of[k]]:
                        if miles(o[2],c[1][2])<15 or o==c[1] or land[x['op'],o[1]]<land[x['op'],c[1][1]]: continue
                        far=[miles(d[1][2],o[2]) for d,_ in nb]; there=sum(far); near=there<=.2*here_ and all(w<=10+v*max(4,min(t,t%720)) and (small and min(t,t%720)<=60+12*w or n[o] and min(t,t%720)<=20+8*w or (717<=t<=765 or t>765 and t%720<=45 and land[x['op'],o[1]]>=5*land[x['op'],c[1][1]]) and w<=15) for w,(_,t) in zip(far,nb))
                        own_=small and n[o]>=5 and n[o]>=5*n[c[1]] and all(w<=10+v*max(4,t) for w,(_,t) in zip(far,nb)) and (len(nb)<2 or there<=1.3*here_)
                        if (near or own_) and (best is None or (near,-there)>best[0]): best=((near,-there),o)
                    new[z]=best and best[1]
                    if not best and len(nb)==1 and nb[0][1]>=717 and nb[0][1]%720<=45 and n[c[1]]==land[x['op'],c[1][1]]<=.04*whole[x['op']] and people(c[1])<100000 and (busy[c[1]]<60 or max((abs(took(d,e)) for d,e in zip(q,q[1:]) if c is not d and c is not e),default=999)<=90): new[z]=c[1][0]      # half a day and five minutes from the next town, in a state where the company has next to nothing: some place next door that no map has
                if new[z]: show['another town of that name'][name(c),c[1][1],new[z][1] if isinstance(new[z],tuple) else '',' & '.join(f'{d[1][0]} {t}' for d,t in nb)]+=1; st['another town of that name']+=1; c[1]=new[z]; how_[id(c)]='another town of that name'; spot.pop(id(c),None)
                if new[z] and len(nb)==1 and (nb[0][1]>765 or isinstance(new[z],str)) and x['q'][0 if b else -1] is c: c[0]+=(1 if b else -1)*(nb[0][1]//720*720); st['a day or half a day too many']+=1      # the clock had been set for the town far away
            if x['q'] and (n:=x['q'][0][0]//1440-day): x['d']=clocks.rolled(x["d"],n)
    def usual():
        """Huntington, Rochester and Hammond of the Erie are in Indiana, though West Virginia and Ohio have them as well, an hour from each other: where several stops in a row went astray together none of them looks
        wrong. So all of a trip that the company has elsewhere far more often are put there at once, and stay if that makes its way much shorter. And a hamlet at the end of a trip that takes hours to get there
        is the great city of that name: St. Louis, not Old Saint Louis in Indiana."""
        n=defaultdict(Counter); of=defaultdict(set); zone=lambda p:60*B.ZONE.get(p[1],1); took=lambda a,c:c[0]-a[0]+zone(c[1])-zone(a[1]); all_=Counter()
        for x in keep:
            for p in {c[1] for c in x['q'] if loc(c)}: k=key(bare(p[0])); n[x['m'],x['op'],k][p]+=1; of[x['m'],x['op']].add(k); all_[p]+=1
        length=lambda v:sum(miles(a[2],b[2]) for a,b in zip(v,v[1:])); like={}; great={}
        for p,w in all_.most_common(): (w>=300 or w>=5 and people(p)>=100000) and great.setdefault(key(bare(p[0])),p)
        def homes(m,op,p):      # the towns of that name that the company has elsewhere, or of one that this is the rest of: (Ro)chester
            z=(m,op,p)
            if z not in like:
                k=key(bare(p[0])); mine=n[m,op,k][p]; ks=[k]+([o for o in of[m,op] if o!=k and len(o)<=len(k)+3 and o.endswith(k)] if len(k)>5 and mine<4 else [])
                like[z]=[o for j in ks for o,w in n[m,op,j].items() if o!=p and miles(o[2],p[2])>40 and (w>mine or mine<5) and 'historical' not in o[0]]
            return like[z]
        for x in keep:
            q=[c for c in x['q'] if loc(c)]; m=x['m']; v=1.3 if m=='train' else 1.
            if len({c[1] for c in q})<2: continue
            can=[[c[1]]+([] if c[3] else homes(m,x['op'],c[1])) for c in q]
            if any(len(l)>1 for l in can):
                was=[c[1] for c in q]; best=[(0 if p==was[0] else 10,[p]) for p in can[0]]      # the shortest way through all of them, every change being worth ten miles
                for l,o in zip(can[1:],was[1:]): best=[min(((s+miles(w[-1][2],p[2])+(0 if p==o else 10),w+[p]) for s,w in best),key=lambda z:z[0]) for p in l]
                new=min(best,key=lambda z:z[0])[1]; legs=[(miles(a[2],b[2]),abs(d[0]-c[0]+zone(b)-zone(a))%720) for a,b,c,d in zip(new,new[1:],q,q[1:]) if (a,b)!=(c[1],d[1])]
                if new!=was and length(new)<=.8*length(was) and all(w<=10+v*max(4,t) and (t<80 or w/t*60>=12) for w,t in legs):
                    for c,p in zip(q,new):
                        if p!=c[1]: show['where the company has it'][name(c),c[1][1],p[0],p[1],x['op']]+=1; st['where the company has it']+=1; c[1]=p; how_[id(c)]='where the company has it'; spot.pop(id(c),None)
            for l in(q,q[::-1]):
                c=l[0]; a=next((d for d in l if d[1]!=c[1]),None); k=re.sub('^old','',key(bare(c[1][0])))
                if c[3] or a is None or all_[c[1]]>10 or k not in great: continue
                o=great[k]; t=abs(took(c,a)); d,e=miles(c[1][2],a[1][2]),miles(o[2],a[1][2])
                if o!=c[1] and t>=80 and not 650<=t<=800 and d/t*60<=18 and e>=4*d and 15<=e/t*60<=(70 if m=='train' else 50):
                    show['where the company has it'][name(c),c[1][1],o[0],o[1],x['op']]+=1; st['the great city of that name']+=1; was=c[1]
                    for z in l:
                        if z[1]!=was: break
                        z[1]=o; how_[id(z)]='the great city of that name'; spot.pop(id(z),None)
    def leap(q,i,j):
        """where between two stops the time that is too long was put: the stops between them are on no map"""
        return max(range(i+1,j+1),key=lambda k:q[k][0]-q[k-1][0])
    def jumped():
        """Aldreds 8:00 AM, Louisville 8:15 PM: Kentucky is only in reach because half a day was put between the two. On a bus or local train that stops every few minutes such a town, near to no stop beside it, is the one of that name just
        there, Louisville in Georgia; and where no map has one it is a stop without a place."""
        zone=lambda p:60*B.ZONE.get(p[1],1); busy=Counter(c[1] for x in keep for c in x['q'] if loc(c)); new={}
        for x in keep:
            q=[c for c in x['q'] if loc(c)]; m=x['m']; v=1.3 if m=='train' else 1.; hops=sorted(b[0]-a[0] for a,b in zip(q,q[1:]) if a[1]!=b[1]); day=x['q'][0][0]//1440 if x['q'] else 0
            if len(hops)<3 or hops[len(hops)//2]>45: continue
            for i,c in enumerate(q):
                if c[3]: continue
                nb=[(d,abs(c[0]-d[0]+zone(c[1])-zone(d[1])),d[0]<=c[0]) for d in(next((d for d in reversed(q[:i]) if d[1]!=c[1]),None),next((d for d in q[i+1:] if d[1]!=c[1]),None)) if d]
                if not nb or any(t<717 or t%720>45 or miles(d[1][2],c[1][2])<=30+v*max(5,t%720) for d,t,_ in nb): continue
                k=key(bare(c[1][0])); z=(m,x['op'],c[1],*(d[1] for d,*_ in nb))
                if z not in new:
                    l=[(w,int(j)) for d,t,_ in nb for r in(8+v*max(5,t%720),) for j in M.box(d[1][2],r) if M.key[j]==k and L[j][4] not in DISTANT and (people(c[1])<20000 or L[j][4].startswith('PPL') and L[j][5]>=500) and (w:=miles((L[j][2],L[j][3]),d[1][2]))<=r]; new[z]=town(min(l)[1]) if l else (c[1][0],None,None) if people(c[1])<20000 and busy[c[1]]<60 else None
                if not new[z] or not new[z][0]: continue
                p,station,at=new[z]; show['half a day off, and not the town of that name'][name(c),c[1][1],p[1] if isinstance(p,tuple) else '',' & '.join(f'{d[1][0]} {t}' for d,t,_ in nb)]+=1; j=next(j for j,y in enumerate(x['q']) if y is c)
                if isinstance(p,tuple): put(c,p,'half a day off, and not the town of that name',station,'',at)
                else: c[1]=p; spot.pop(id(c),None); st['half a day off, and not the town of that name']+=1
                for d,t,before in nb:
                    off=t//720*720; h=next(h for h,y in enumerate(x['q']) if y is d); g=leap(x['q'],*sorted((j,h)))
                    for y in x['q'][g:] if before or len(nb)>1 else x['q'][:g]: y[0]-=off if before or len(nb)>1 else -off
            if x['q'] and (n:=x['q'][0][0]//1440-day): x['d']=clocks.rolled(x["d"],n)
    def cityof():
        """New York, Easton 11:18 PM, Harrisburg 2:25 AM, Pittsburgh 7:10: that is the city, not the hamlet of that name near Jenkintown. A bus or train that comes from an hour away and goes on for another does not stop at a hamlet: it is only
        one where a stop close by says so. Where the company knows that name as the city everywhere else, the hour may have been misread as well."""
        zone=lambda p:60*B.ZONE.get(p[1],1); big={}; of=defaultdict(Counter)
        for i,f in enumerate(L):
            if f[4].startswith('PPL') and f[5]>=20000 and not f[7] and M.key[i] in key(f[6]) and f[5]>big.get((M.key[i],f[1]),(0,))[0]: big[M.key[i],f[1]]=(f[5],(f[2],f[3]),i)
        for x in keep:
            for c in x['q']:
                if loc(c): of[x['m'],x['op'],key(bare(c[1][0])),c[1][1]][c[1]]+=1
        fits_=lambda p,nb,v:all(miles(p[2],d[1][2])<=10+v*t for d,t in nb); small={}
        def city_(p):      # the city of that name in the state, where p is a far smaller place
            if p not in small:
                k=key(bare(p[0])); b=big.get((k,p[1])); far=b and miles(b[1],p[2])>25; here_=far and max([L[j][5] for j in M.box(p[2],6) if M.key[j]==k and L[j][4].startswith('PPL')],default=0); small[p]=(called(L[b[2]][6],p[1],b[1]),b[0]) if far and here_<b[0]/10 else None
            return small[p]
        for x in keep:
            m=x['m']; v=1.3 if m=='train' else 1.; q=[c for c in x['q'] if loc(c)]
            if not any(city_(c[1]) for c in q): continue
            for i,c in enumerate(q):
                C=city_(c[1])
                if not C or c[3]: continue
                C,big_=C; nb=[(d,(c[0]-d[0])*s+(zone(c[1])-zone(d[1]))*s) for s,l in((1,reversed(q[:i])),(-1,q[i+1:])) if (d:=next((d for d in l if d[1] not in(c[1],C) and not city_(d[1])),None))]; nb=[(d,t) for d,t in nb if t>=0]
                there=lambda p,by:all(miles(p[2],d[1][2])<=10+by*v*t for d,t in nb)
                w=of[m,x['op'],key(bare(c[1][0])),c[1][1]]
                if w[C]>=50*w[c[1]] and not any(t<45 and miles(C[2],d[1][2])>10+3*v*(t+30) for d,t in nb) or not nb and w[C]>=3*w[c[1]]:      # the Pennsylvania has hundreds of trains at the city and none at the hamlet: the hour was misread
                    put(c,C,'the city, not a hamlet of that name'); c[2]|=0 if nb and fits_(C,nb,v) else 8; show['the city, not a hamlet: beside'][C[0],C[1],x['op'],'known']+=1; continue
                if not nb or any(t<45 for _,t in nb) and there(c[1],1.5) or big_<200000 and any(t>=720 for _,t in nb): continue
                more=60 if w[C]>=3*w[c[1]] else 0; fits=lambda p,more:all(.2*t<=miles(p[2],d[1][2])<=10+v*(t+more) for d,t in nb)
                if not(ok:=fits(C,more)) and(big_<200000 or there(c[1],1.5) and not there(C,2)): continue
                put(c,C,'the city, not a hamlet of that name'); c[2]|=0 if ok else 8; show['the city, not a hamlet: beside'][C[0],C[1],x['op'],' & '.join(f'{d[1][0]} {t}' for d,t in nb)]+=1
    def clock():
        """Noxapater 6:41 PM, Louisville 6:57 AM: the half day was put there because Louisville was thought to be in Kentucky. A town nine miles off is reached the same evening: once it is where it belongs, the days and half days made for the
        way to the other one come off again, on the side of the stop that was moved."""
        zone=lambda p:60*B.ZONE.get(p[1],1)
        for x in keep:
            v=1.3 if x['m']=='train' else 1.; day=x['q'][0][0]//1440 if x['q'] else 0
            for _ in range(4):
                q=x['q']; at=[i for i,c in enumerate(q) if loc(c)]; hit=None
                for i,j in zip(at,at[1:]):
                    a,b=q[i],q[j]; t=b[0]-a[0]+zone(b[1])-zone(a[1]); w=miles(a[1][2],b[1][2])
                    if t<720 or a[1]==b[1]: continue
                    new=[id(c) in how_ for c in(a,b)]
                    for k in((1440,720) if any(new) else (1440,)):
                        r=t-t//k*k
                        if t>=k and w<=8+(v if w<100 else .72*v)*max(4,r) and r<=25+4*w and (k>720 or w<150): hit=(i,j,t//k*k,new); break
                    if hit: break
                if not hit: break
                i,j,off,new=hit; st['a day or half a day too many']+=1; show['a day or half a day too many'][name(q[i]),name(q[j]),off,x['op']]+=1
                g=leap(q,i,j); early=off%1440 and new[0] and not new[1]
                for c in q[:g] if early else q[g:]: c[0]-=-off if early else off
            if x['q'] and (n:=x['q'][0][0]//1440-day): x['d']=clocks.rolled(x["d"],n)
    def depots():
        """"Union Bus Depot" is not the town of Union, Illinois, and "Grey. Dpt., 6302 Stony Island" is not in Joliet. A depot with its street stands in the city that nearly all buses have it in. One that is only called the union depot is in the city
        of the station beside it, or in the largest one within the time from there; where that is not plain it has no town."""
        zone=lambda p:60*B.ZONE.get(p[1],1); raw=lambda c:c[4] if len(c)>4 and c[4] else ''; votes=defaultdict(Counter)
        def street(c):
            m=re.search(r'\d{2,5}\W*(?:[nsew]\W+)?[a-z]{4,}.*|\bstony is.*|\b[nsew]\W+state\b.*',raw(c).lower()); k=m and re.sub(r'(st|ave?|dr|isl(and)?)?(x|ar|lv|arr|iar)?$','',re.sub(r'\W','',m[0]))
            return k if k and len(k)>5 and not re.search('line|jct|junction|bridge|hwy|route',k) else None
        big=[(f[5],(f[2],f[3]),f[1],i) for i,f in enumerate(L) if f[4].startswith('PPL') and f[5]>=40000 and M.key[i]==key(f[6])]; near_={}
        def largest(p,far):      # (city, people) within so many miles
            k=p[2],round(far)
            if k not in near_: near_[k]=max((b for b in big if miles(b[1],p[2])<=far),default=None,key=lambda b:b[0])
            return near_[k]
        bus=[x for x in keep if x['m']=='bus']
        for x in bus:
            for c in x['q']:
                if (k:=street(c)) and loc(c):
                    for w in {k,k.lstrip('0123456789')}: votes[w][c[1]]+=1      # "Stony Island Ave" without its number is where 6302 and 7834 of it are
        sure={k:p for k,l in votes.items() for p,n in l.most_common(1) if n>=5 and n>=.6*sum(l.values()) and people(p)>=40000}
        for x in bus:
            q=x['q']
            for c in q:
                p=sure.get(street(c))
                if p and c[1][:2]!=p[:2] and not(loc(c) and key(bare(c[1][0])) in key(raw(c)) and key(bare(c[1][0])) not in street(c)): put(c,p,'depot in another city than all others of its street',B.clean(B.plain(raw(c))).strip(' .,'))
            for i,c in enumerate(q):
                if not(loc(c) and key(c[1][0])=='union' and re.match(r"(?i)\W*union\W+(bus|grey\w*|trailways|motor|station|sta|dep\w*|term\w*)\b(?!.*\b(r\.?r|m\.? ?& ?o)\b)",raw(c))): continue
                nb=sorted((abs((c[0]-d[0])+zone(c[1])-zone(d[1])),k,d) for k,d in enumerate(q) if loc(d) and d is not c and key(d[1][0])!='union'); p=None
                if nb:
                    t,_,d=nb[0]; p=d[1] if t<=25 and people(d[1])>=40000 else None
                    if not p and t<=130 and (b:=largest(d[1],10+t)) and b[2]==c[1][1] and miles(b[1],d[1][2])>=.3*t: p=called(L[b[3]][6],b[2],b[1])
                if p: put(c,p,'union depot, not the town of Union','Union Bus Depot')
                else: st['union depot, no town']+=1; show['union depot, no town'][name(c),x['op'],'','']+=1; c[1]='Union Bus Depot'; c[3]=None
    def twolines():
        """Galveston 4:10 PM, Mexico City 8:50 AM in one column: two branches of the train, one below the other. The cars that reach Mexico City at 8:50 leave Laredo, far nearer, that same morning before those are in Galveston. Where the same train
        has cars that need longer from a nearer town to be there at that minute, or to come from there, nobody goes straight across: the far end comes off."""
        zone=lambda p:60*B.ZONE.get(p[1],1); cols=defaultdict(list); one=lambda x,y,w:w>=600 or x['tn'] and x['tn']==y['tn'] or x['no'] and x['no']==y['no'] and abs(x['t']-y['t'])<6
        for x in keep:
            if x['m']=='train' and x['op']:
                q=[c for c in x['q'] if loc(c)]; x_=[(c[1],c[0]+zone(c[1])) for c in q]
                for s in(1,-1):
                    l=x_[::s]
                    if len(l)>1: cols[s,x['op'],l[-1][0],l[-1][1]%1440].append((x,l))
        for (s,op,far,_),l in cols.items():
            if len(l)<2: continue
            for x,a in l:
                k=next((k for k in range(len(a)-2,-1,-1) if a[k][0]!=far),None)
                if k is None: continue
                p,t=a[k][0],(a[-1][1]-a[k][1])*s; w=miles(p[2],far[2])
                if w<300 or t<0: continue
                if not any(y is not x and one(x,y,w) and all(o[0]!=p for o in b) and any(o[0]!=far and miles(o[0][2],far[2])<.9*w and t+60<(b[-1][1]-o[1])*s<2880 for o in b) for y,b in l): continue
                if any(any(o[0]==p and abs((b[-1][1]-o[1])*s-t)<30 for o in b) and any(o[0]!=far and miles(o[0][2],far[2])<w-20 and 0<(b[-1][1]-o[1])*s<t for o in b) for y,b in l if y is not x): continue
                q=x['q']; i=[c for c in q if loc(c)][::s]
                if len(i)!=len(a): continue      # cut at its other end already
                i=i[k]; i=next(j for j,c in enumerate(q) if c is i); trim(x,q[:i+1] if s>0 else q[i:]); st['two branches below each other']+=1; show['two branches below each other'][p[0],far[0],op,round(w),t]+=1
    def onward():
        """A stretch by itself in the column of a train, two far towns and nothing between, Texarkana 8:43 PM and St. Louis 8:30 AM, and beside it another one from the same town at the same minute that ends on the way there, in Little Rock at 11:50 PM: one
        train, and the far town comes behind the last stop of the other one, not straight after the first."""
        zone=lambda p:60*B.ZONE.get(p[1],1); cols=defaultdict(list); gone=set()
        for x in keep:
            if x['m']=='train' and x.get('col'): cols[x['t'],tuple(x['col'])].append(x)
        for l in cols.values():
            for x in l if len(l)>1 else ():
                a=[c for c in x['q'] if loc(c)]
                if len({c[1][:2] for c in a})!=2 or miles(a[0][1][2],a[-1][1][2])<120: continue
                for s in(1,-1):
                    e,f=a[::s][0],a[::s][-1]; w=miles(e[1][2],f[1][2]); all_=(f[0]+zone(f[1])-e[0]-zone(e[1]))*s
                    for y in l:
                        b=[c for c in y['q'] if loc(c)]
                        if y is x or id(y) in gone or len(b)<2 or any(c[1][:2]==f[1][:2] for c in b): continue
                        o=next((c for c in b if c[1][:2]==e[1][:2] and min((c[0]-e[0])%1440,(e[0]-c[0])%1440)<=2),None); z=b[::s][-1]
                        if o is None or z[1][:2]==e[1][:2]: continue
                        m,r=miles(e[1][2],z[1][2]),miles(z[1][2],f[1][2]); t=all_-(z[0]+zone(z[1])-o[0]-zone(o[1]))*s
                        if m<.25*w or m+r>1.12*w or r<20 or not r*60/65<=t<=r*60/15+60: continue
                        c=list(f); c[0]=f[0]+o[0]-e[0]; d=0 if s>0 else c[0]//1440-y['q'][0][0]//1440; y['q'].insert(len(y['q']) if s>0 else 0,c); gone.add(id(x))
                        if d: y['d']=clocks.rolled(y['d'],d)
                        if c[0]<0:
                            for k in y['q']: k[0]+=1440
                        st['the far town behind the last stop']+=1; show['the far town behind the last stop'][x['op'],x['no'] or '',f'{e[1][0]} {z[1][0]} {f[1][0]}',t]+=1; break
                    if id(x) in gone: break
        keep[:]=[x for x in keep if id(x) not in gone]
    def guided():
        """A summary only guides: a stretch by itself with two far towns and nothing between, in a table that has no train with stops between them, is no train of its own where a detailed table has trains from the one town to the other. Within twenty minutes of
        one of these it is that train, else a connection or a time read wrong, and it goes. "Boston, Washington" above a train of the Southern is for those who change at New York. What no detailed table has stays: Boston to Halifax. Of two starting towns one above the other, Halifax and Saint John,
        each goes to the stretch of the column that a detailed table lets it reach: to Moncton."""
        apart=lambda a,b:min((a-b)%1440,(b-a)%1440); Q=[(x,[c for c in x['q'] if loc(c)]) for x in keep if x['m']=='train']; two=[(x,q) for x,q in Q if x.get('col') and len({c[1][:2] for c in q})==2 and miles(q[0][1][2],q[-1][1][2])>=100]
        rides=defaultdict(list); cols=defaultdict(list)
        for x,q in Q:
            if x.get('col'): cols[x['t'],tuple(x['col'])].append(x)
            if len({c[1][:2] for c in q})>3:
                for p in {c[1][:2] for c in q}: rides[p].append(q)
        want={(q[0][1][:2],q[-1][1][:2]) for _,q in two}; to=defaultdict(set); there=defaultdict(list); own=set(); gone=set()
        for a,b in want: to[a].add(b)
        for x,q in Q:
            P={}
            for c in q: P.setdefault(c[1][:2],[]).append(c[0])
            if len(P)<3: continue
            for a in P:
                for b in to[a]&P.keys() if a in to else ():
                    if P[b][-1]<=P[a][0]: continue
                    own.add((x['t'],a,b))
                    if len(P)>3: there[a,b]+=[(f,t) for f in P[a] for t in P[b]]
        for x,q in two:
            a,b=q[0],q[-1]; k=a[1][:2],b[1][:2]
            if not there[k] or (x['t'],*k) in own or any(apart(f,a[0])<=20 and apart(t,b[0])<=20 for f,t in there[k]): continue
            for s,e,o_ in((1,a,b),(-1,b,a)):
                for y in cols[x['t'],tuple(x['col'])]:
                    l=[c for c in y['q'] if loc(c)]
                    if y is x or id(y) in gone or len(l)<3 or any(c[1][:2]==e[1][:2] for c in l): continue
                    z=l[::s][0]; w=(z[0]-e[0])*s%1440; m=miles(e[1][2],z[1][2])
                    if z[1][:2]==o_[1][:2] or not m/65*60<=w<=m/15*60+30 or not any(any(c[1][:2]==e[1][:2] and apart(c[0],e[0])<=5 for c in o) and any(c[1][:2]==z[1][:2] and apart(c[0],z[0])<=20 for c in o) for o in rides[e[1][:2]]): continue
                    c=list(e); c[0]=z[0]-w*s; y['q'].insert(0 if s>0 else len(y['q']),c); n=-(c[0]//1440) if c[0]<0 else 0
                    if n: y['d']=clocks.rolled(y['d'],-n)
                    for v in y['q'] if n else (): v[0]+=1440*n
                    st['a town that begins or ends another stretch of its column']+=1; show['a town that begins or ends another stretch of its column'][e[1][0],z[1][0],x['op'],x['no'] or '']+=1
            gone.add(id(x)); st['left out: two far towns that only a summary has']+=1; show['two far towns that only a summary has'][k[0][0],k[1][0],x['op'],x['no'] or '',f'{a[0]//60%24}:{a[0]%60:02}',f'{b[0]//60%24}:{b[0]%60:02}']+=1
        keep[:]=[x for x in keep if id(x) not in gone]
    def met():
        """Miami 8:30 AM, Miami 5:35 PM, Hollywood 5:57: the steamer from Havana comes in at 8:30, and the train leaves at 5:35. The town where a column begins, or ends, twice and three hours or more apart: only the time beside the rest of the way is one of the train."""
        for x in keep:
            if x['m']!='train': continue
            q=[c for c in x['q'] if loc(c)]; at={n:[i for i,c in enumerate(q) if c[1][:2]==('New York','NY') and c[3] and c[3][0].startswith(n)] for n in('Grand Central T','Pennsylvania S')}
            if all(at.values()):      # Grand Central 10:30, 125th Street 10:40, Pennsylvania Station 10:00, Stamford 11:18: who takes the train from Pennsylvania Station changes on the way
                far=lambda l:min((abs(q[i][0]-c[0]) for i in l for c in q if c[1][:2]!=('New York','NY')),default=0); out={id(q[i]) for i in max(at.values(),key=far)}; trim(x,[c for c in x['q'] if id(c) not in out]); st['left out: the other station of New York']+=len(out)
            for e in(0,1):
                q=[c for c in x['q'] if loc(c)]; q=q[::-1] if e else q
                if len({c[1][:2] for c in q})<2 or len(q)<3 or q[0][1][:2]!=q[1][1][:2] or abs(q[1][0]-q[0][0])<180: continue
                i=next(i for i,c in enumerate(x['q']) if c is q[1]); trim(x,x['q'][:i+1] if e else x['q'][i:]); st['left out: what the train meets where it begins or ends']+=1
    def tubes():
        """A train at Pennsylvania Station in New York does not call at Exchange Place or Journal Square: these are the Hudson Tubes, printed between its lines for those who change at Newark. So is a line that is at Exchange Place three minutes from Hudson
        Terminal, or needs longer to Newark than a train does. What leaves twelve minutes after the tube is a train of the Pennsylvania from Exchange Place itself."""
        W=lambda a,b:min((a[0]-b[0])%1440,(b[0]-a[0])%1440)
        for x in keep:
            if x['m']!='train' or not(x['op'] or '').startswith('Pennsylvania R'): continue
            q=[c for c in x['q'] if loc(c)]; at=lambda n:[c for c in q if c[1][0]=='Jersey City' and c[3] and re.match(n,c[3][0])]; E,J=at('Exchange P')+[c for c in q if c[1][0]=='Jersey City' and not c[3]],at('Journal Sq'); N=[c for c in q if c[1][0]=='Newark' or J and c[1][0]=='Harrison']
            if not E or not N: continue
            H=[c for c in q if c[1][0]=='New York' and(c[3] and c[3][0].startswith('Hudson T') or W(c,E[0])<=4)]; own=not J and min(W(c,E[0]) for c in N)<=15 and not any(W(c,E[0])<=4 for c in H)
            off=H if own else H+E+J+[c for c in q if c[1][0]=='Harrison']; ids={id(c) for c in off}; l=[c for c in x['q'] if id(c) not in ids]
            if len({c[1][:2] for c in l if loc(c)})<2:      # Newark 9:41, Exchange Place 9:58, Hudson Terminal 10:01, by themselves under the number of the train
                if not own and all(c[1][:2] in(('Newark','NJ'),('Harrison','NJ'),('Jersey City','NJ'),('New York','NY')) for c in q): trim(x,[c for c in x['q'] if id(c) in ids]); x['op']=firms.TUBES; x['no']=None; x['tn']=None; st['the Hudson Tubes by themselves']+=1
                continue
            st['left out: the Hudson Tubes']+=len(x['q'])-len(l); trim(x,l)
        for x in keep:
            if x['m']!='train' or not any(c[3] and c[3][0]=='Pennsylvania Station' and loc(c) and c[1][0]=='New York' for c in x['q']): continue
            q=[c for c in x['q'] if not(loc(c) and c[1][0]=='Jersey City' and(not c[3] or re.match('Exchange P|Journal Sq',c[3][0])))]; st['left out: the Hudson Tubes']+=len(x['q'])-len(q); trim(x,q)
    def trim(x,q):
        if len(q)==len(x['q']): return
        if not q: x['q'][:]=x['q'][:1]; return
        n=q[0][0]//1440-x['q'][0][0]//1440
        if n: x['d']=clocks.rolled(x["d"],n)
        x['q'][:]=q
    def back():
        """One for which there is no better place, and which has the name of the one it had: its time was read wrong, not the name."""
        def like(a,b):      # without the words both end in: Mile Creek is not Silver Creek
            a,b=a.lower().split(),b.lower().split()
            while a and b and key(a[-1])==key(b[-1]): a.pop(); b.pop()
            a,b=key(' '.join(a)),key(' '.join(b))
            if a!=b and not(a and b): return 90 if len(a+b)<4 else 60
            return 100 if a==b else 95 if len(b)>4 and b in a or len(a)>4 and a in b else fuzz.ratio(a,b)
        for c,p,sure in was_.values():
            t=c[4] if len(c)>4 and c[4] else name(c); a,b=heart(full(bare(B.clean(B.plain(t))))),heart(full(p[0])); fit=lambda q:like(a[0],heart(full(re.sub(r' \(.*','',q[0])))[0]); kin=lambda v:re.sub('s$','',v[2].strip())
            if not sure or a[1]!=b[1] or kin(a)!=kin(b) or fit(p)<78 or loc(c) and how_.get(id(c)) in('on the map','station in a town','street of a town') and(c[3] or fit(c[1])>fit(p)): continue
            show['put back: no better place'][t,p[0],p[1],'']+=1; st['put back: no better place']+=1; c[1]=p; c[2]|=8
    def alone():
        """A station of a great city that lies out among its suburbs, with other towns before and after it: a place of its own. A train that calls at 183d Street between Tremont and Fordham is not in New York yet."""
        n=defaultdict(Counter)
        for x in keep:
            q=[c for c in x['q'] if loc(c)]
            for i,c in enumerate(q):
                if id(c) not in spot: continue
                a=next((d for d in reversed(q[:i]) if d[1]!=c[1]),None); b=next((d for d in q[i+1:] if d[1]!=c[1]),None); n[x['m'],x['op'],c[1],c[3][0]][bool(a and b and (any(d[1]==c[1] for d in q[:q.index(a)]+q[q.index(b):]) or miles(a[1][2],c[1][2])+miles(c[1][2],b[1][2])-miles(a[1][2],b[1][2])>8))]+=1
        where=defaultdict(list); out=lambda c:id(c) in spot and loc(c) and c[3]
        for x in keep:
            for c in x['q']:
                if out(c): where[x['m'],x['op'],c[1],c[3][0]].append(spot[id(c)])
        for x in keep:
            for c in x['q']:
                if not out(c): continue
                g=(x['m'],x['op'],c[1],c[3][0]); v=n[g]
                if v[True]>v[False]:
                    l=where[g]; own=Counter(o for _,o in l).most_common(1)[0][0]; l=sorted(p for p,o in l if o==own); p=l[len(l)//2]; st['station out in a great city']+=1; show['station out in a great city'][c[3][0],own,p[0],'']+=1; n_=f'{c[3][0]} ({own})'; OUTER.add(n_); c[1]=(n_ if STREET.search(c[3][0]) or own in('Bronx','Brooklyn','Manhattan','Queens','Staten Island') or people(c[1])>=20000 else c[3][0],c[1][1],p); c[3]=None
    def onetable():
        """In one table one name is one place. Where the columns have it in two, 41 times Cambridge and once another Cambridge 116 miles away because an hour was misread, it is the place that lies on the way of them all.
        Two rows with the same name, far from each other, stay two places: neither lies on the way of the other."""
        zone=lambda p:60*B.ZONE.get(p[1],1); more=lambda p,a,b:miles(a[1][2],p[2])+miles(p[2],b[1][2])-miles(a[1][2],b[1][2]) if a and b else miles(p[2],(a or b)[1][2]) if a or b else 0
        for _ in(1,2):      # what stands beside it may have gone astray with it
            G_=defaultdict(list)
            for x in keep:
                q=[c for c in x['q'] if loc(c)]
                for i,c in enumerate(q):
                    if not c[3] and not re.match(r'(?i)mile\b|.*\d',c[1][0]): G_[x['t'],key(bare(c[1][0])),c[1][1]].append((c,next((d for d in reversed(q[:i]) if d[1]!=c[1]),None),next((d for d in q[i+1:] if d[1]!=c[1]),None),1.3 if x['m']=='train' else 1.))
            for (_,k,_),l in G_.items():
                n=Counter(c[1] for c,*_ in l)
                if len(n)<2 or max(miles(p[2],q[2]) for p in n for q in n)<=15: continue
                o=min(n,key=lambda p:(sum(min(400,more(p,a,b)) for _,a,b,_ in l),-n[p]))
                for c,a,b,v in l:
                    p=c[1]
                    if p==o or miles(p[2],o[2])<=15 or more(o,a,b)>more(p,a,b)+(60 if n[o]>=3*n[p] else 15): continue
                    show['one name of one table'][p[0],p[1],f'{miles(p[2],o[2]):.0f} miles',f'{n[p]} of {len(l)}']+=1; st['one name of one table']+=1; c[1]=o; how_[id(c)]='one name of one table'; spot.pop(id(c),None)
                    if any(miles(o[2],d[1][2])>10+v*max(4,(c[0]-d[0])*s+(zone(o)-zone(d[1]))*s) for d,s in((a,1),(b,-1)) if d): c[2]|=8
    n0=sum(not loc(c) for x in keep for c in x['q']); depots(); misfits(); region(); onmap(); onmap(); cities(); own(); scraps(); onmap(); bynext(); late(); back(); second(); twins(); usual(); jumped(); cityof(); onetable(); clock(); twolines(); onward(); guided(); tell=rest(); onespot(); alone(); tubes(); met()
    print('stops not on the map',n0,dict(st)); [print('  ',h,sum(c.values()),[' '.join(str(v) for v in k if v)+f' {n}' for k,n in c.most_common(6)]) for h,c in show.items()]
    located_.update(show=show); return tell

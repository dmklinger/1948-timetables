"""Stage 4: data/pages -> site-ready JSON.
 site-data/places.json    [[id, name, state, [table ids]]]      city search
 site-data/operators.json [{name, mode, tables}]
 site-data/tables.json    one summary row per table
 site-data/t/<page>.json  full tables with trips
Run with a Python that has rapidfuzz."""
import json,re,sys,bisect
from collections import defaultdict,Counter
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from rapidfuzz import fuzz,process
import gazetteer as Z, clocks, from_baseline
R=Z.R; OUT=R/'site-data'
key=lambda s:re.sub(r'[^a-z0-9]','',re.sub(r'\bst[e]?\.','saint',re.sub(r'\bmt\.','mount',s.lower())).replace('junction','jct').replace('junc','jct').replace('jet','jct').replace('jot','jct').replace('jn','jct'))
def load():
    G=json.load(open(R/'work/gazetteer.json',encoding='utf8')); bytab=defaultdict(dict); byst={'bus':defaultdict(dict),'rail':defaultdict(dict)}; nm={'bus':defaultdict(set),'rail':defaultdict(set)}
    for g in G:
        k=key(g['name'])
        if len(k)<3: continue
        e=(g['name'],g['state']); byst[g['mode']][g['state']].setdefault(k,e); nm[g['mode']][k].add(g['state'])
        for t in g['tables']: bytab[t].setdefault(k,e)
    for n,st in (('Bloomington','IL'),): byst['rail'][st].setdefault(key(n),(n,st)); nm['rail'][key(n)].add(st)      # towns that the railroad guide's index leaves out
    # a town confirmed by both guides outranks an OCR variant
    return bytab,byst,nm
BY=None
FIRST=False
def init(prior=None):
    global PRIOR,FIRST; FIRST=prior is None; PRIOR=prior or {}
    MAJ.update({key(k):(k,v) for k,v in MAJOR.items()})
    global BY,RO,OPS; BY=load(); RO=[(int(l.split(' ',1)[0]),l.split(' ',1)[1].strip()) for l in open(R/'tools/rail_operators.txt',encoding='utf8') if l[0].isdigit()]; OPS=json.load(open(R/'work/operators.json',encoding='utf8'))
JUNK=re.compile(r'(?i)leave|arrive|^run n|^\W*$|time\)|^via |standard|^daily|^read|connection|railway|railroad|r\. ?r\.')
MAJOR={k:v for v,ks in {'NY':'New York,Buffalo,Rochester,Syracuse,Albany,Utica,Brooklyn,Schenectady,Yonkers,Binghamton,Poughkeepsie','IL':'Chicago,Peoria,Decatur,Joliet,Galesburg,East St. Louis,Cairo,Englewood','PA':'Philadelphia,Pittsburgh,Harrisburg,Altoona,Scranton,Wilkes-Barre,Erie,Reading,Bethlehem,Paoli,Johnstown,York','MA':'Boston,Worcester,Springfield,Pittsfield,Fall River,Lowell','RI':'Providence','CT':'Hartford,New Haven,Bridgeport,Stamford,New London','NJ':'Newark,Trenton,Jersey City,Camden,Atlantic City,Elizabeth,Asbury Park,Paterson','DE':'Wilmington','MD':'Baltimore,Hagerstown,Cumberland','DC':'Washington','VA':'Richmond,Norfolk,Roanoke,Alexandria,Lynchburg,Newport News','WV':'Huntington,Wheeling,Bluefield','NC':'Charlotte,Raleigh,Greensboro,Winston-Salem,Asheville,Durham','SC':'Spartanburg','GA':'Atlanta,Savannah,Augusta,Macon','FL':'Jacksonville,Miami,Tampa,Orlando,West Palm Beach,St. Petersburg,Pensacola,Tallahassee','AL':'Birmingham,Mobile,Montgomery','TN':'Memphis,Nashville,Chattanooga,Knoxville','KY':'Louisville,Paducah','OH':'Cincinnati,Cleveland,Toledo,Akron,Dayton,Youngstown,Canton','IN':'Indianapolis,Fort Wayne,South Bend,Evansville,Terre Haute,Gary','MI':'Detroit,Grand Rapids,Kalamazoo,Battle Creek,Flint,Ann Arbor','WI':'Milwaukee,Madison,Green Bay,La Crosse','MN':'Minneapolis,St. Paul,Duluth','IA':'Des Moines,Cedar Rapids,Davenport,Sioux City,Council Bluffs,Dubuque','MO':'St. Louis,Kansas City,St. Joseph','KS':'Wichita,Topeka','NE':'Omaha,Grand Island','ND':'Fargo,Bismarck','SD':'Sioux Falls,Rapid City','LA':'New Orleans,Shreveport,Baton Rouge','AR':'Little Rock,Texarkana','MS':'Meridian','OK':'Oklahoma City,Tulsa','TX':'Dallas,Fort Worth,Houston,San Antonio,El Paso,Austin,Galveston,Amarillo,Lubbock,Laredo,Corpus Christi,Waco','NM':'Albuquerque,Santa Fe','AZ':'Phoenix,Tucson,Flagstaff','CO':'Denver,Colorado Springs,Pueblo','UT':'Salt Lake City,Ogden','WY':'Cheyenne,Laramie','ID':'Boise,Pocatello','MT':'Butte,Billings,Missoula,Helena','WA':'Seattle,Spokane,Tacoma','OR':'Eugene','NV':'Reno,Las Vegas','CA':'Los Angeles,San Francisco,Sacramento,Oakland,San Diego,San Jose,Fresno,Bakersfield,Stockton,Pasadena,San Bernardino','ON':'Toronto,Ottawa','QC':'Montreal,Quebec','MB':'Winnipeg','AB':'Calgary,Edmonton','BC':'Vancouver','SK':'Regina,Saskatoon'}.items() for k in ks.split(',')}
MAJ={}
ALIAS=[(r'new york, n\. y\.?$','New York','NY'),(r'baltimore, md\.?$','Baltimore','MD'),(r'colo\.? ?(spgs|springs)\W*$','Colorado Springs','CO'),(r'afton \(college','Alton','IL'),(r'wash\w*\W+ave\W+st\W+louis','St. Louis','MO'),(r'(gr|gd|grand)\.? ?cent(ral)?\.? ?term(inal)?\.?$','New York','NY'),(r'hud(son)?\.? ?ter(m|minal)?\b.*','New York','NY'),(r'(foot )?(barclay|christopher|chambers|liberty|cortlandt|liberty-cortlandt|west 23d|west 42d|w\.? ?42d|[x1×]25th|138th) ?(st|street)?\.?( ferry)?$|foot (west )?(42d|cortlandt|chambers|barclay|liberty).*','New York','NY'),
 (r'(back bay|south station|north station|trinity place|huntington ave(nue)?)$','Boston','MA'),(r'(north|no|n)\.? ?phila\w*\W*$|reading term(inal)?|(north )?broad st(reet)?\b.*|([pn]a\.? ?st[ae]p?\.? ?\(?\w{0,3}th st.*|penna?\W{0,3}sta\w*\W{0,3}[3z8][o0]th.*|pa\W{1,3}sta\W*(\W{0,3}[3z8][o0]th.*)?$|suburban sta.*|30th st.*|24th ?& ?chestnut.*|24th and chestnut.*|penn(?:a|sylvania)?\.? ?sta(?:tion)?\.? ?\(\w{1,2}th st.*)','Philadelphia','PA'),(r'mt\.? royal( sta.*)?$','Baltimore','MD'),(r'bay at dundas.*','Toronto','ON')]
ALIAS=[(re.compile('(?i)^(?:'+a+')'),b,c) for a,b,c in ALIAS]
# Liberty is a street with a ferry in New York, and a town in Texas, Missouri, Indiana ...: printed without 'Street' it is the street only where the table goes to New York harbor
BARE=re.compile(r'(?i)(liberty|barclay|chambers|christopher)$'); HARBOR=re.compile(r'(?i)jersey city|hoboken|weehawken|(42d|23d|cortlandt|liberty|barclay|chambers|christopher) ?st|^\W*new york\W*$')
NB={a:set(b.split()) for a,b in (x.split(':') for x in "ME:NH NB QC;NH:ME VT MA QC;VT:NH MA NY QC;MA:NH VT NY CT RI;RI:MA CT;CT:MA RI NY;NY:VT MA CT NJ PA ON QC;NJ:NY PA DE;PA:NY NJ DE MD WV OH;DE:PA NJ MD;MD:PA DE VA WV DC;DC:MD VA;VA:MD DC WV KY TN NC;WV:PA MD VA KY OH;NC:VA TN GA SC;SC:NC GA;GA:NC SC FL AL TN;FL:GA AL;AL:GA FL MS TN;MS:AL TN AR LA;TN:VA NC GA AL MS AR MO KY;KY:VA WV OH IN IL MO TN;OH:PA WV KY IN MI;MI:OH IN WI ON;IN:OH KY IL MI;IL:IN KY MO IA WI;WI:MI IL IA MN;MN:WI IA SD ND ON MB;IA:MN WI IL MO NE SD;MO:IA IL KY TN AR OK KS NE;AR:MO TN MS LA TX OK;LA:AR MS TX;TX:LA AR OK NM MX;OK:KS MO AR TX NM CO;KS:NE MO OK CO;NE:SD IA MO KS CO WY;SD:ND MN IA NE WY MT;ND:MN SD MT MB SK;MT:ND SD WY ID BC AB SK;WY:MT SD NE CO UT ID;CO:WY NE KS OK NM UT;NM:CO OK TX AZ UT MX;AZ:NM UT NV CA MX;UT:ID WY CO NM AZ NV;NV:ID UT AZ CA OR;ID:MT WY UT NV OR WA BC;WA:ID OR BC;OR:WA ID NV CA;CA:OR NV AZ MX;BC:WA ID MT AB;AB:BC MT SK;SK:AB MT ND MB;MB:SK ND MN ON;ON:MB MN MI NY QC;QC:ON NY VT NH ME NB;NB:QC ME NS PE;NS:NB PE;PE:NB NS".split(';'))}
DEPOT_=re.compile(r"(?i)\b(p\W?enn\w*|pa|union|central|windsor|grand|r\.? ?r|terminal)(\W+)(s\w{5,8})(?=\W|$)")
def depot(s):
    """'Pennsylvania Statlon', 'Penna.Statron', 'P.enna.station1', 'Central Stution': the word Station with a letter or two misread, behind a name that calls for it. And 'Now SPenna.Station', 'York Hudson Term', 'Vork Pennsyivania Station': New York
    stands before a bracket, and its stations behind it, one below the other"""
    s=re.sub(r'^\W*(?:N[eo]w(?:\W*[YV]ork)?|[YV]ork)[^\w(]*(?:[sS](?=[A-Z]))?(?=\W*(?i:penn\w*|hud\w*)\W+(?i:sta|ter(?!ra)|tor))','New York ',re.sub(r'(?i)\bpenn\w{6,9}\b',lambda m:'Pennsylvania' if fuzz.ratio(m[0].lower(),'pennsylvania')>=85 else m[0],s))
    if re.match(r'(?i)^\W*(?:\w{3} ?\w{4}\W+)?\w{2,5}th st(?:reet|\.)?\W*\(?\W*(?:see\b)?\W*note\b',s): s='New York (125th Street)'      # 'Xagth Street (See Note A)' of the New Haven
    m=DEPOT_.search(s); return s if not m or m[3].lower()=='station' or max(fuzz.ratio(re.sub(r'(1|l|ar|tv)$','',m[3].lower()),'station'),fuzz.ratio(m[3].lower(),'station'))<85 else s[:m.start()]+re.sub(r'(?i)^p\Wenn','Penn',m[1])+m[2]+'Station'+s[m.end():]
def split_state(s):
    m=re.match(r'^(.*?)[,.]\s*([A-Za-z]{1,6}\.?\s?[A-Za-z]{0,8}\.?)\s*(?:\(\d+\))?\W*$',s)
    if m and Z.state(m[2]) and len(m[1])>2: return m[1].strip(),Z.state(m[2])
    return s,None
blur=lambda k:re.sub('[l1j]','i',k.replace('rn','m').replace('vv','w')).replace('q','g').replace('c','e').replace('h','b')
_shape={}
def SHAPE(src,st):
    if (id(src),st) not in _shape:
        d=_shape[id(src),st]={}
        for q in src.get(st,()): d.setdefault(blur(q),[]).append(q)
    return _shape[id(src),st]
WAY={'N':'North ','S':'South ','E':'East ','W':'West '}
def wide(s):
    """'No. Philadelphia' is North Philadelphia, 'W.Asheville' West Asheville; 'N.State St' stays a street"""
    return s if re.search(r'(?i)\b(st|sts|street|ave|avenue|blvd|rd|road)\b\.?[^a-z]*(arr?|lve?|n\.i)?\W*$',s) else re.sub(r"^\W*(N|No|S|So|E|W)\.\s*(?=(?:St\.? ?)?[A-Z][a-z']{2})",lambda m:WAY[m[1][0]],s)
def led(n,l):
    """only the names that begin with the same direction: North Philadelphia is not a misread Philadelphia"""
    d=re.match(r'(North|South|East|West) (?=[A-Z])',n); return l if not d else [k for k in l if k.startswith(d[1].lower())]
def unglued(n,known):
    """'St.Paular', 'Peoriaar': the 'ar' beside the name was read with it. Without it the name is a known one; with it the likest would be St. Paul Park, or Peoria Yard"""
    k=key(n)
    if k in known: return n
    for e in('ar','lv','arr','lve','ive','aar','zar','ear','lar','oar','iar','tar','sar'):
        if k.endswith(e) and len(k)-len(e)>4 and k[:-len(e)] in known and (z:=re.sub(r'(?i)\W*'+r'\W*'.join(e)+r'\W*$','',n))!=n: return z
    return n
PENN=re.compile(r'(?i)\W*penn(a|s[yv]\w*nia)?\b[.,]? ?sta(t\w*|\b)(?!.*(st\b|exch|street))'); BALTO=re.compile(r'(?i)\bba[ilt1]ti?more|calvert\b|hillen'); NYC=re.compile(r'(?i)[nm]\w ?w\W*[vy]ork|\b\w?ud\w*\W*t')
NEWARK=re.compile(r'(?i)\W*(broad|(east )?ferry) st(reet)?\b')      # the stations of the Jersey Central in Newark; Broad Street is one of Philadelphia as well
def resolve(names,mode,no,pr=None,sure=None):
    """names -> {raw: (name,state,how)}"""
    bytab,byst,nm=BY; out={}; src=byst['bus' if mode=='bus' else 'rail']; alt=nm['bus' if mode=='bus' else 'rail']; tab=bytab.get(no,{}) if no else {}
    P={}
    for r in names:
        s=re.sub(r'\s*\(.*?\)|\d+\s*$','',re.sub(r'^\W*(?:[Ll]\W?v\W?e?|Arr?)\W+(?=[A-Z][a-z]{2})','',r)).strip(' .,-*+'); s=re.sub(r'(?<=[a-zA-Z]{3})\W?(arr|lve|ARR|LVE|zarr|aarr|ar\.)\W*$','',s); s=re.sub(r'(?<=[a-z]{3})\d+\W*$|[\W_]+[a-zA-Z]?$','',s); w=wide(s); w='New '+w[6:] if re.match(r'N\.',s) and w[:6]=='North ' and key(w) not in alt and key('New '+w[6:]) in alt else w; n,st=split_state(w); n=unglued(n,alt); P[r]=(n,st,key(n))      # 'N.Kensington', where there is no North Kensington, is New Kensington
    ferry=any(HARBOR.search(r) for r in names); jersey=bool(pr and re.search('of New Jersey',pr))
    if sure: out.update(sure)
    for r in names:
        t=re.sub(r'(arr|lve)\W*$','',r).strip(' .,»')
        for a,b,c in ALIAS:
            if a.match(t) and (ferry or not BARE.match(t)): out[r]=(b,c,'station'); break
        if jersey and NEWARK.match(t): out[r]=('Newark','NJ','station')
    for r,(n,st,k) in P.items():
        if r in out or len(k)<3 or JUNK.search(r): continue
        if tab:
            T={a:b for a,b in tab.items() if not st or b[1]==st} or tab
            if k in T: out[r]=(*T[k],'index'); continue
            b=process.extractOne(k,led(n,T.keys()),scorer=fuzz.ratio,score_cutoff=80 if len(k)>5 else 86)
            if b: out[r]=(*T[b[0]],'index'); continue
        if st:
            if k not in src[st] and len(k)>6:      # 'Mempbis': letters that the scan confuses
                same=[q for q in SHAPE(src,st).get(blur(k),())]
                if len(same)==1: out[r]=(*src[st][same[0]],'fuzzy'); continue
            if k in src[st]: out[r]=(*src[st][k],'state'); continue
            b=process.extractOne(k,led(n,src[st].keys()),scorer=fuzz.ratio,score_cutoff=88)
            out[r]=(*src[st][b[0]],'state') if b else (n.title() if n.isupper() or n.islower() else n,st,'printed')
    if mode=='air': return out
    order=[r for r in P if r not in out or out[r][2]!='station']; order=[r for r in P]
    # Same-named towns exist in many states. Pick the states along the line that need the fewest and shortest jumps.
    def cand(r):
        n,st,k=P[r]
        if r in out: return {out[r][1]:(0.,out[r])}
        if len(k)<3 or JUNK.search(r): return {}
        c={s:(0.,(*src[s][k],'line')) for s in sorted(alt.get(k,()))}      # in order, so that a tie falls the same way every time
        if k in MAJ: c={s:((9. if k in BIG else 3.5) if s!=MAJ[k][1] else 0.,v[1]) for s,v in c.items()}; c.setdefault(MAJ[k][1],(0.,(*MAJ[k],'line')))
        return c
    K=[cand(r) for r in order]; seen=[i for i,c in enumerate(K) if c]
    if seen:
        near=lambda a,b:0. if a==b else 1. if b in NB.get(a,()) or a in NB.get(b,()) else 2.2 if NB.get(a,set())&NB.get(b,set()) else 4.
        fav=PRIOR.get(pr,{}); D=[]; 
        for i in seen:       # cost of naming a stop's state; "None" = leave it open
            cur={}
            opts=[(s,c+(.0 if out.get(order[i]) else .5*(1-fav.get(s,0.) if fav and P[order[i]][2] not in MAJ else 0))) for s,(c,_) in K[i].items()]
            for s,c in opts:
                if not D: cur[s]=(c,None)
                else: q=min(D[-1],key=lambda a:D[-1][a][0]+near(a,s)); cur[s]=(D[-1][q][0]+near(q,s)+c,q)
            if order[i] not in out and D:      # skip: carry each previous state on
                for a,(w,*_) in D[-1].items():
                    v=(w+(3.2 if P[order[i]][2] in MAJ else 1.6),a)      # a city that everyone knows is not left open for one step over a border and back: Boston, Providence, Springfield
                    if a not in cur or v[0]<cur[a][0]: cur[a]=(v[0],a,'skip')
            D.append(cur)
        s=min(D[-1],key=lambda a:D[-1][a][0])
        for i,cur in zip(seen[::-1],D[::-1]):
            e=cur[s]
            if len(e)<3 and order[i] not in out: out[order[i]]=K[i][s][1]
            s=e[1] if e[1] is not None else s
        # an isolated guess with nothing to back it up is not kept unless the name is unique or a major city
        if len(out)<2:
            for r in [r for r,v in out.items() if v[2]=='line' and len(alt.get(P[r][2],()))>1 and P[r][2] not in MAJ]: del out[r]
        # Cleveland between Riceville and Ooltewah, Tennessee, is not the one in Ohio: a great city's name in the middle of another state that has a town of that name
        if not sure:
            own={}
            for i,r in enumerate(order):
                k=P[r][2]
                if r not in out or out[r][2]!='line' or k not in MAJ or k in('kansascity','trenton'): continue      # on the border: either is possible
                town=lambda q:q in out and out[q][2]!='station'; l=[out[q][1] for q in order[:i] if town(q)][-4:]; g=[out[q][1] for q in order[i+1:] if town(q)][:4]; t=max(Counter(l+g).items(),key=lambda v:v[1],default=(None,0))[0]
                about=[q for q in order[max(0,i-6):i]+order[i+1:i+7] if q in out and P[q][2] not in MAJ]; mine_=lambda s: k not in BIG and (any(out[q][1]==out[r][1] and P[q][2] not in src[s] for q in about) or sum(out[q][1]==s for q in about)<2)      # a small town that only the city's own state has, or no small towns of the other state
                if t!=out[r][1] and l and g and k in src.get(t,()) and not mine_(t) and max(l.count(t),g.count(t))>2 and all(v.count(t)>2 or set(v)=={t} for v in (l,g)): own[r]=(*src[t][k],'state'); continue
                mine=out[r][1]; sides=[[q for q in l if len(P[q][2])>3 and P[q][2] not in BIG and not JUNK.search(q) and (town(q) or q not in out)] for l in (order[:i][::-1],order[i+1:])]; sides=[l[:4] for l in sides]
                def of(q,s): t,k=out[q][1] if q in out else None,P[q][2]; return t==s or t!=mine and (k in src[s] or t is None and len(k)>5 and process.extractOne(k,src[s].keys(),scorer=fuzz.ratio,score_cutoff=84) is not None)      # it is in that state, or may be
                at=max(((sum(of(q,s) for q in sides[0]),sum(of(q,s) for q in sides[1]),s) for s in Counter(out[q][1] for l in sides for q in l if q in out) if s!=mine and k in src[s]),key=lambda v:v[0]+v[1],default=None)
                if at and not mine_(at[2]) and min(at[:2])>0 and max(at[:2])>2 and at[0]>=.6*len(sides[0]) and at[1]>=.6*len(sides[1]): own[r]=(*src[at[2]][k],'state')
            if own: return resolve(names,mode,no,pr,own)
    known=[(i,out[r][1]) for i,r in enumerate(order) if r in out]
    for i,r in enumerate(order):      # spelling slips: look only in the states of the nearest placed stops
        n,st,k=P[r]
        if r in out or len(k)<4 or JUNK.search(r) or not known: continue
        near4=[s for _,s in sorted((abs(i-j),s) for j,s in known)[:4]]
        for s in dict.fromkeys(near4):
            b=process.extract(k,led(n,src[s].keys()),scorer=fuzz.ratio,score_cutoff=87 if len(k)>5 else 89,limit=4); b=next((v for v in b if v[0] in BIG and v[0][0]==k[0] and abs(len(v[0])-len(k))<2),b[0] if b else None)      # Montroal is Montreal, not Mount Royal beside it
            if b: out[r]=(*src[s][b[0]],'neighbour'); break
        else:       # not in the guide's own index, but both sides agree on the state
            lo=[s for j,s in known if j<i][-1:]; hi=[s for j,s in known if j>i][:1]
            if (lo or hi) and len(set(lo+hi))==1 and re.fullmatch(r"[A-Z][a-z']{3,}( [A-Z][a-z']+)?\.?",n): out[r]=(n.rstrip('.'),(lo+hi)[0],'inferred')
    return out
BIG={key(x) for x in 'Chicago,New York,Los Angeles,Denver,Philadelphia,Pittsburgh,Detroit,St. Louis,Cleveland,Boston,San Francisco,Baltimore,Cincinnati,Minneapolis,Milwaukee,New Orleans,Seattle,Dallas,Houston,San Antonio,Fort Worth,Omaha,Indianapolis,Los Angeles,Memphis,Atlanta,Buffalo,Toronto,Montreal,Kansas City,Salt Lake City,Oklahoma City,Tulsa,Oakland,Sacramento,Spokane,Tacoma,Birmingham,Chattanooga,Knoxville'.split(',')}
PRIOR={}
OPW=re.compile(r'(?i)coach|\blines?\b|stages?\b|trailways|greyhound|\bbus|transit|transport|\binc\b|\bltd|system|railway|company|\bco\b')
STATE=r'(?:N\. ?[YJHCD]\.?|S\. ?[CD]\.?|W\. ?Va\.?|R\. ?I\.?|New (?:York|Jersey)|West Virginia|Pa\.?|Mass\.?|Ont\.?|Ill\.?|Ia\.?|Iowa|Mo\.?|Ark\.?|Wis(?:\.|consin)?|Oregon|Kansas|Ohio|Kans?\.?|Tex(?:\.|as)?|Missouri|Nebr\.?|[NS]\. ?Dak\.?)'
ADDRESS=[re.compile(r) for r in (r'\s*\([^()]*(?:\d{2,}[^()]*,|Owner|Prop\.|President|Mgr|Manager)[^()]*\)',r"\s*\((?:[^()]+, )?[A-Z][\w .']+, "+STATE+r'\)',r'[,;.]\s+(?:R\. ?F\. ?D\.|\d{2,}½? (?!Bus|Island)).*$',r'[,;.]\s+[^,;()]+, (?:Owner|President|Pres\.|Prop\.|(?:Gen\. |Traffic )?(?:Mgr\.|Manager))(?!\w).*$',r', [A-Z][\w .]+, '+STATE+r'$')]
def no_address(c):
    "'Cayuga Omnibus Corporation, 41 Osborne Street, Auburn, N.Y.', 'Route 80 Short Way; G. W. Horrell, Owner, Saltsburg, Pa.': the name alone"
    for _ in 1,2:
        for r in ADDRESS: c=r.sub('',c)
    return c
def bus_op(t,mast,eye=False):
    """eye: from a transcript. Its name was read by eye and is no scrap, so one that the index of the guide lacks stays as printed: 'Harmony Short Line', 'S M T (Eastern) Limited'; without the address in brackets, which made it too long to be found"""
    if eye and t.get('operator_from')!='index':
        c=no_address(t.get('operator') or mast or ''); b=bus_op(dict(t,operator=c),None)
        if b[0] and ';' not in b[0]: return b
        c=re.sub(r'(?i)\s*\((?=[^()]*(?:\d|street|\bst\b|manager|mgr|pres|lines\)))[^()]*\)|\s+and connections\W*$','',c).strip(' .;')
        if not c or re.search(r'(?i)schedules?\b|connecting|^(?:[A-Z]\. ?)+$',c+('.' if re.search(r'\b[A-Z]$',c) else '')): return None,None
        w=bus_op(dict(t,operator=c),None); return w if w[0] else (re.sub(r'\s*;\s*',' / ',c),'heading_unlisted')
    if t.get('operator_from')=='index': return t['operator'],'index'
    for c in (t.get('operator'),mast):
        if not c or re.fullmatch(r'(?i)\W*(national\W*)?trailways(\W*system)?\W*|\W*trailways\W.*(ave|okla|peace).*|.*(coaches? no change|new air-cond|thru (air|coach)|connecting bus|greyhound inn).*|\W*bus ?terminal\W*|\W*bus company\W*',c) or '|' in c or not OPW.search(c) or len(c)>60 or re.match(r'^\W*(\(|lv|ar)\b',c,re.I): continue
        b=process.extractOne(key(c),{o['name']:key(o['name']) for o in OPS},scorer=fuzz.ratio,score_cutoff=84)
        if b: return b[2],'heading'
        if c.count('—')+c.count('-')<2 and re.search(r'(?i)coach|bus|greyhound|trailways|stage|transit|transport',c): return c,'heading_unlisted'
    return None,None
# second lines of wrapped index entries and other scraps taken for a company: the name in the page's heading, read by eye
OPFIX=[(r'Via Capito',(140,140),'Capitol Greyhound Lines'),(r'^Through coaches',(183,183),'Southeastern Greyhound Lines'),(r'^Bus goes into',(234,234),'Northland Greyhound Lines'),(r'^Coach Co',(391,391),'Indianapolis-Vincennes Coach Co., Inc'),(r'(?i)^coaches, ?inc',(490,491),'Red Star Motor Coaches, Inc'),(r'^Buses now operate',(683,683),'American Buslines, Inc'),(r'New Aero Coaches',(1,999),'New Aero Coaches'),(r'^Western Louisiana via',(799,799),'Missouri Pacific Trailways'),
 (r'^Inc\.?\)?$',(852,859),'Smoky Mountain Trailways'),(r'^Company\)?$',(849,849),'Santa Fe Trailways'),(r'^Lines\.? ?Inc',(454,454),'Blue and White Lines, Inc'),(r'^Lines\.? ?Inc',(782,784),'Metropolitan Trailways'),(r'^R\.R\.Co',(513,515),'West Virginia Transportation Co'),
 (r'^Through Coaches|^Bus ?Terminal',(784,795),'Missouri Pacific Trailways'),(r'^Dixietrailways',(1,999),'Dixie Trailways'),(r'^Crawford-Chadron',(1,999),'Crawford-Chadron-Gordon Bus Line'),(r'^Gold Star Line',(1,999),'Gold Star Line'),(r'(?i)^eastern shore transit',(541,541),'Eastern Shore Transit Co'),
 (r'Union Bus Term',(445,446),'Harmony Short Line Motor Transportation Co'),(r'LvTrailways',(612,612),'T.N.M. & O. Coaches, Inc'),(r'(?i)^central texas bus lines|^LvGreyhound',(642,642),'Central Texas Bus Lines'),(r'^Featuring',(324,324),'Inter City Bus Lines'),(r'Queen City Coaches between',(551,551),'Carolina-Tennessee Coach Company'),
 (r'^649 Bus Line',(521,521),'Southern Stages, Inc'),(r'^Guletransport',(1,999),'Gulf Transport Co'),(r'^Rosebudline',(1,999),'Rosebud Line'),(r'^Woodsideline',(1,999),'Woodside Line')]
# whose page it is, read by eye from its heading: often printed sideways, or in letters the software could not read. A company named in the list replaces only the one given before it
PAGEOP=[((55,60),None,'Pennsylvania Greyhound Lines, Inc'),((70,75),None,'New England Greyhound Lines'),((76,77),None,'Central Greyhound Lines'),((113,113),None,'Illinois Greyhound Lines'),((125,127),None,'Great Lakes Greyhound Lines, Inc. of Indiana'),((125,127),'Clipper','Great Lakes Greyhound Lines, Inc. of Indiana'),
 ((151,151),'Bridgeport','Southwestern Greyhound Lines, Inc'),((164,164),None,'Dixie Greyhound Lines, Inc'),((168,175),None,'Southeastern Greyhound Lines'),((219,219),None,'Northland Greyhound Lines'),((291,306),'Interstate Transit','Overland Greyhound Lines'),((328,328),None,'Swanson Bus Lines'),((338,338),None,'Springfield-Sioux Falls Bus Line'),
 ((387,387),None,'Chicago South Shore and South Bend Railroad'),((401,402),None,'Indian Trails'),((409,409),'.','Michigan & Southern Short Route'),((413,413),None,'Red Star Way Lines'),((489,489),None,'The Short Line, Inc'),((534,534),None,'Bowling Green-Hopkinsville Bus Co., Inc'),((536,536),None,'Owensboro-Central City-Greenville Bus Lines'),
 ((537,537),None,'Short Way Lines'),((592,593),None,'The Des Moines, Springfield & Southern Route'),((611,611),None,'T.-N.M. & O. Coaches, Inc'),((659,659),None,'Orange Belt Stages'),((662,662),None,'Kelso-Ocean Beach Stage Line'),((672,687),None,'American Buslines, Inc'),((690,690),None,'Atlantic-Pacific Short Route'),((702,702),'Capitol Bus$','Capitol Bus Company'),
 ((757,764),None,'Dixie Trailways'),((776,779),None,'Modern Trailways'),((782,782),'Mathis','M.K. & O. Trailways'),((782,782),None,'Mathis Trailways'),((800,801),None,'Pacific Trailways'),((805,819),None,'Queen City Trailways'),((805,819),'Greensboro','Queen City Trailways'),((820,823),None,'Rio Grande Trailways'),((831,831),None,'Santa Fe Trailways'),
 ((861,863),None,'Mid-Continent Coaches, Inc'),((874,874),None,'Southern Trailways'),((880,881),None,'Tamiami Trailways'),((899,900),None,'Virginia Trailways')]
PAGETABLE={(659,'6300'):'Canyon Transportation Co',(337,'950'):'Interstate Transportation Co',(337,'950B'):'Interstate Transportation Co',(337,'950C'):'Central Bus Lines',(337,'951'):'Manitoba Border Bus Line',(372,'1231'):'American Stages, Inc',(372,'1231A'):'American Stages, Inc',(541,'3409A'):'Wayne F. McJunkin Bus Line'}
def pageop(bus):
    """Table numbers climb through the guide. One that does not was misread, and the company the index gives for it is not the one of this page."""
    from statistics import median
    num=lambda t:int(re.match(r'\d+',t['table'])[0]) if re.match(r'\d+',t['table'] or '') else None; at=defaultdict(list); pg=lambda t:t['source']['pdf_page']
    for t in bus:
        if num(t): at[pg(t)].append(num(t))
    mid={p:median(v) for p,v in at.items()}
    for t in bus:
        near=sorted(mid[q] for q in range(pg(t)-4,pg(t)+5) if q in mid)
        if t['operator_from']=='index' and num(t) and len(near)>3 and abs(num(t)-near[len(near)//2])>max(25,.06*near[len(near)//2]): t['operator']=t['operator_from']=None
        for (a,b),was,name in PAGEOP:
            if a<=pg(t)<=b and (t['operator'] is None if was is None else t['operator'] and re.search(was,t['operator'])): t['operator'],t['operator_from']=name,'eye'; break
        if (pg(t),t['table']) in PAGETABLE: t['operator'],t['operator_from']=PAGETABLE[pg(t),t['table']],'eye'
    on=defaultdict(Counter)
    for t in bus:
        if t['operator']: on[pg(t)][t['operator']]+=len(t['trips'])
    for t in bus:      # the company with most of the page
        if t['operator'] is None and on[pg(t)]: t['operator'],t['operator_from']=on[pg(t)].most_common(1)[0][0],'page'
OWNERS=defaultdict(list)
for l in open(R/'tools/owners.txt',encoding='utf8'):
    if l[0].isdigit() and ' > ' not in l: a,b=l.rstrip().split(' = '); OWNERS['rail_'+a[:4]].append([a[5:],b,0])
def opfix(t):
    ends=[c['stop'] for c in (t['trips'][0]['segments'][0][0],t['trips'][0]['segments'][-1][-1])] if t['trips'] else []; near=lambda a,b: key(b).startswith(key(a)) or fuzz.ratio(key(a),key(b)[:len(key(a))+3])>=84
    given=t['operator'] and t['operator_from']=='heading' and t['id'][:9]!='rail_1207'
    fix=next((o for o in OWNERS.get(t['id'][:9],()) if (not given if o[0]=='*' else any(near(o[0],e) for e in ends))),None) if t['mode']!='air' else None
    if fix:
        fix[2]+=1; t['operator'],t['operator_from']=fix[1].removesuffix(', by bus'),'eye'
        if fix[1].endswith(', by bus'): t['mode']='bus'
    elif t['operator'] and t['operator'].startswith('Railwayscomp'): t['operator']='Northern Alberta Railways'
    elif t['mode']=='bus' and t['operator']:
        for r,(a,b),n in OPFIX:
            if a<=t['source']['pdf_page']<=b and re.search(r,t['operator']): t['operator'],t['operator_from']=n,'heading'; break
CASE={'AND','OF','THE','&'}
def nice(s):
    if not s: return s
    s=re.sub(r'\s*&\s*',' & ',re.sub(r'\.(?=[A-Za-z]{3})|(?<=[a-z]),(?=[A-Za-z])',lambda m:m[0]+' ',s))      # 'M.K.& O.TRAILWAYS'
    s=re.sub(r'\s+',' ',s).strip(' .,'); s=re.sub(r'^(.*), THE$',r'The \1',s); up=sum(c.isupper() for c in s)>.75*max(1,sum(c.isalpha() for c in s))
    s=re.sub(r'(?i)trallways','TRAILWAYS' if up else 'Trailways',s).replace('Virginla','Virginia')
    s=re.sub(r'(?i)\bl ?\. ?ines\b','LINES' if up else 'Lines',re.sub(r'\. Runs .*$','',s)); s=re.sub(r'\s+(?=[.,])','',s)      # 'COACH L . INES'
    s=re.sub(r',(?=\w)',', ',s)
    if up: s=' '.join(w if re.fullmatch(r'\W*([A-Z]\.)+,?|&|[A-Z]|T\.-N\.M\.',w) else w.lower() if w in CASE and i else '-'.join(p[:1]+p[1:].lower() for p in w.split('-')) for i,w in enumerate(s.split()))
    return re.sub(r'(?i),? \b(inc|ltd)\b\.?$',lambda m:', '+m[1].title(),s)
BUSES=re.compile(r'(?i)\bbus(?:es)?\b|\bmotor ?(?:coach|bus|b.s\b|line)|coach corporation'); MIXED=re.compile(r'(?i)rail ?(?:and|&|-) ?(?:motor|bus)|transit motor ?coach time|tickets')
NOTNAME=re.compile(r"(?i)baggage|holiday|sleeping|lounge|coach(?!ella)|compt|\btables?\b|\bdaily\b|\btrains?\b|\bpage|agent|manager|president|treasurer|\bmiles?\b|\bfares?\b|\brates?\b|leave|arrive|\bstations\b|sunday|saturday|service|dining|parlor|r\. ?r\.|railroad|railway|company|\bnote\b|express|\bonly\b|standard|\btime\b|connect|\b19\d\d\b|\d{3}|tickets?|passenger|\b(jan|febr)uary\b|^\W*(march|april|june|july|august|(septem|octo|novem|decem)ber)\W")
NAMELIKE=re.compile(r"\W{0,2}(?:(?:Ar|Lv)[. ]+)?[A-Z][\w.'’/-]*(?:[ ,(&]+(?:[A-Z\d][\w.'’/-]*|de|del|la|las|los|el|y|of|the|and)\)?){0,4}\W{0,3}")
def timetable(t):
    """Towns that are on no map here (Cuba, a trolley line) make a timetable all the same, when what stands beside clean columns of times are names, not sentences or fares."""
    good=[x for x in t['trips'] if x['confidence']!='low' and sum(c['time'] is not None for s in x['segments'] for c in s)>2]; n=Counter(c['stop'] for x in good for s in x['segments'] for c in s if c['time']); like=[a for a in n if len(a)>2 and NAMELIKE.fullmatch(a) and not NOTNAME.search(a) and re.search('[aeiouy]',a.lower())]
    return len(good)>1 and len(like)>2 and len(like)>=.7*len(n)
def shuttle(t):
    """Syracuse, Oneida and Utica eighteen times a day, Berlin and New Britain twenty-two times: a line of two to four towns has too few names to be judged by how many of them are known. It is a timetable if its columns are clean and all of its names look
    like towns; whether some map has them is asked later."""
    good=[x for x in t['trips'] if x['confidence']!='low' and sum(c['time'] is not None for s in x['segments'] for c in s)>1]; n=Counter(c['stop'] for x in good for s in x['segments'] for c in s if c['time'])
    plain=lambda a:re.sub(r'\b([a-z])\.? ?(?=[A-Z])',lambda m:m[1].upper()+'. ',re.sub(r"^\W*(Lv|Ar|LvX|Arr)\W*(?=[A-Z])|\W*(\d.*)$",'',a))
    like=[a for a in n if len(a)>2 and (NAMELIKE.fullmatch(plain(a)) or re.search(r',\s*[A-Za-z]{1,5}\.?\s?[A-Za-z]?\b',a)) and not NOTNAME.search(a) and re.search('[aeiouy]',a.lower())]
    return len(good)>=3 and len(good)>=.7*len(t['trips']) and 1<len(like)<5 and len(like)>=.7*len(n)
def beside(A):
    """New York 5:30, Jersey City 5:42, Bayonne c5:34, Newark c5:42, Elizabeth c5:49, Elizabethport 5:58, Matawan 6:29: in the column of a train the Jersey Central has what meets it in Elizabethport from its other lines, too, each with a small sign, 'change at Elizabethport'. The train itself goes by Jersey City,
    unless the sign is there or the time does not fit, and else by Newark, or by Kearny. The others are no part of it. Those between Newark and Elizabethport, and between Newark and Jackson Avenue in Jersey City, make a table of their own, without the number; they are in Elizabethport as early as for the first of the trains
    that they meet. Elizabeth, from where the main line goes to the west, is no way to the shore, and Kearny alone is none at all."""
    m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); near=lambda a,b:(m(b)-m(a)+720)%1440-720; raw=lambda c:c['stop']+' '+(c.get('printed_stop') or ''); n=0; soon={}; new=[]
    KIND=[('avenue','[JF]ackson Ave'),('city',r'Jersey City|New York|Liberty|Bayonne|(East|West) ?\d\d?'),('newark','Newark'),('kearny','Kearny'),('elizabeth',r'Elizabeth\b')]; SHORE=('Perth Amboy','South Amboy','Matawan','Red Bank')
    for o,t in [(o,t) for _,o in A for t in o if t['operator']=='Central Railroad of New Jersey']:
        cells=lambda r:[c for s in r['segments'] for c in s if c.get('time')]; coast=any(c['stop'] in SHORE for r in t['trips'] for c in cells(r)); T=[]
        for r in t['trips']:
            l=cells(r); port=next((c for c in l if c['stop']=='Elizabethport'),None); shore=any(c['stop'] in SHORE for c in l) or coast and bool(re.match(r'[34]\d{3}\b',r['number'] or ''))
            if not port: continue
            side={k:[] for k,_ in KIND}
            for c in l:
                k=next((k for k,x in KIND if re.match(x,c['stop']) or k=='avenue' and re.search(x,raw(c))),None)
                if k and (k!='elizabeth' or shore): side[k].append(c)
            first=lambda *w:next((c for c in side['city'] if re.match('|'.join(w),c['stop'])),None); j=first('Jersey City'); k=first('New York','Liberty'); way=j or k or (side['newark']+side['kearny']+[None])[0]
            if not way: continue
            up=near(way,port)>0; gap=lambda c:near(c,port) if up else near(port,c); sign=shore and any(re.search('[cCiq#]',c.get('printed') or '') for c in(j,k) if c)
            own='city' if not sign and (5<gap(j)<=(28 if shore else 45) if j else k and 5<gap(k)<=60) else 'newark' if side['newark'] and 5<gap(side['newark'][0])<=28 else 'kearny' if side['kearny'] else 'city'
            keep=[c for c in side[own] if own!='city' or c in(j,k) or c['stop'][:3] in('Jer','New','Lib') or 0<gap(c)<(gap(j) if j else 60)]; out=[c for v in side.values() for c in v if all(c is not q for q in keep)]
            if out or side['newark']: r['segments']=[sorted((c for c in l if all(c is not q for q in out)),key=lambda c:near(l[0],c))]; n+=len(out)
            at=sorted(side['newark'],key=gap)
            if own!='newark' and at and 5<gap(at[0])<=30: k=(up,at[-1]['time']); soon[k]=min(soon.get(k,99),gap(at[-1])); T.append((dict(r,number=None),[at[-1],port],up,k))      # Broad Street; the train is in Ferry Street and East Ferry Street within five minutes
            for c in side['avenue'][:1]:
                q=at[-1] if at else None
                if q and 7<(near(c,q) if up else near(q,c))<=25: T.append((dict(r,number=None),[c,q],up,None))
        if T: new.append((o,t,T))
    for o,t,T in new:
        for r,g,up,k in T:
            g=[dict(c) for c in g]
            if k: v=(m(g[0])+(soon[k] if up else -soon[k]))%1440; g[-1].update(time=f'{v//60:02}:{v%60:02}'); g[-1].pop('printed',None)
            r['segments']=[sorted(g,key=lambda c:near(g[0],c))]
        o.append(dict(t,id=t['id']+'j',title='Newark, Elizabethport and Jersey City',trips=[r for r,*_ in T],aside=True))
    print('times of trains that meet another one in Elizabethport',n)
def real(names,towns):
    """the share of these names that some map has (a long one may be a letter off), or that are street corners and depots"""
    c=list(dict.fromkeys(re.sub(r'(?i)^\W*((lv|ar|leave|arrive)\b[. ]*)?|[\d.\W]+$|\s*[(\[].*$|(?<=[a-z.])[\W]*(lv|ar|arr|ive|lve|iv|zar)$','',re.split(',',a)[0]) for a in names)); n=0
    for a in c:
        k=re.sub('[^a-z]','',a.lower()); k=next((z for z in(re.sub('[^a-z]','',b.lower()) for b in(re.split('-',a)[0],re.sub(r'(?i) cent(er|re)$','',a))) if k not in towns and z in towns),k); n+=1 if k in towns or re.search(r'(?i)\b(st|ave?|road|rd|depot|station|jct|junction|bridge|park|square|loop|beach)\b',a) else .8 if len(k)>5 and process.extractOne(k,towns,scorer=fuzz.ratio,score_cutoff=88) else 0
    return n/max(1,len(c))
def inline(trips):
    """The towns in the order of the table, not in that of their first train: a town that only the third train calls at stands beside its neighbors, not after the last town. Petersburg, printed below Richmond, had come after
    Miami and Havana, and the shortest way on from there led through Tennessee."""
    L=[]
    for q in trips:
        q=list(dict.fromkeys(q)); at={n:i for i,n in enumerate(L)}; i=0
        if not at: L=q; continue
        put=defaultdict(list)      # new names -> the gap of the list they go into
        while i<len(q):
            if q[i] in at: i+=1; continue
            j=i
            while j<len(q) and q[j] not in at: j+=1
            a=at[q[i-1]] if i else None; b=at[q[j]] if j<len(q) else None; new=q[i:j]
            if a is None and b is None: put[len(L)]+=new
            elif a is None: c=next((at[n] for n in q[j+1:] if n in at),None); up=c is not None and c<b; put[b+up]+=new[::-1] if up else new
            elif b is None: c=next((at[n] for n in q[i-2::-1] if n in at),None) if i>1 else None; up=c is not None and c>a; put[a+(not up)]+=new[::-1] if up else new
            else: up=b<a; put[a+(not up)]+=new[::-1] if up else new
            i=j
        L=[n for k in range(len(L)+1) for n in put[k]+L[k:k+1]]
    return L
NOTE=re.compile(r"\W*\((?=[^()]*(?i:sta|depot|term|airport|field|airdrome|time|street|\bst\b|r\. ?r\.|branch|connection|hotel|yard|via bus|urbana)|(?i:ington\)|[A-Z]\. ?T\.\)))[^()]{3,}\)\W*(?i:arr?|lve?|\w)?\W*")
DEPOT=[(re.compile(p),w) for p,w in((r'(?i)\W*P\. ?& ?L\. ?E\. ?sta','Pittsburgh'),(r'\W*King St','Seattle'),(r'\W*Broad Street Sta','Philadelphia'),(r'\W*Grand Cen\w*\.? Sta','Houston'),(r'\W*Terminal Station','Atlanta'))]      # a depot printed on a line of its own, in a table that has its town
def beneath(t):
    """A town printed on two lines has a note on the second: 'Champaign' over '(Urbana)', 'Cincinnati' over '(Eastern time.)', 'Newark' over '(Broad Street)'. The times beside the note are those of the town in the row above."""
    rows=t.get('stops') or []; above=defaultdict(set); [above[b].add(a) for a,b in zip(rows,rows[1:]) if NOTE.fullmatch(b) and not NOTE.fullmatch(a) and re.search('[A-Z][a-z]{2,}',a) and not re.search(r'19\d\d|(?i:flights|daily|connection|post house|station|depot|arrive|leave)',a)]
    for x in t['trips']:
        l=[c for s in x['segments'] for c in s if c['time']]
        for i,c in enumerate(l):
            if not NOTE.fullmatch(c['stop']): continue
            up=above.get(c['stop'],()); w=next(iter(up)) if len(up)==1 else next((l[k]['stop'] for k in(i-1,i+1) if 0<=k<len(l) and l[k]['stop'] in up),None)
            if w: c['stop']=w
    for d,w in DEPOT:
        if any(re.match(w,r) for r in rows):
            for c in (c for x in t['trips'] for s in x['segments'] for c in s):
                if c['stop'].startswith('(') and d.match(c['stop']): c['stop']=w
    for a,b in zip(rows,rows[1:]):      # 'Bloom- (arr' over '(ington) (lve': the word goes on in the row below
        h=re.match(r'\W*([A-Z][a-z]{2,})\b',a); r=re.fullmatch(r'\W*\(([a-z]{3,})\)\W*',b)
        if not h or not r or key(r[1]) in MAJ: continue
        w=max((q[0] for q in process.extract(key(h[1]+r[1]),BY[2]['rail'].keys(),scorer=fuzz.ratio,score_cutoff=90)),key=lambda q:len(BY[2]['rail'][q]),default=None)      # 'Bloem' and 'ington': the name that most states have
        if not w: continue
        w=next(d[w][0] for d in BY[1]['rail'].values() if w in d)
        for c in (c for x in t['trips'] for s in x['segments'] for c in s):
            if c['stop'] in(a,b): c['stop']=w
HOUSED=re.compile(r"(?i)\b(dep\w{0,2}|dpt|ter|term|terminal\w{0,2}|sta|station\w{0,2}|bus|grey|greyhound|trailways|trlwy\W?s)\b")
CORNER=re.compile(r"(?i)^\W*(?:\d{1,3}(?:st|nd|rd|th)\s*&|\d{2,5}\s+|[nsew]\.\s*|[nsew]\s+).*\b(sts?|aves?|av|blvd|street)\b\W*$")
HOUSEWORD=set('dep depot dpt ter term terminal terminai sta station bus buses grey greyhound gray capitol capital capitoi cap penn pennsylvania trailways trlwys trlwy union un consolidated cons central cent national natl intermountain railroad rail rr mo pac all american the and of in quaker city red star harmony short line dixie public service north south east west end uptown downtown crown st street square times old homestead dupuis freres prov trans grand gd plaza washington heights santa fe burlington burl sioux lines ar lv arr lve burr center centre hotel'.split())
TOWNLINE=re.compile(r"^\W*(?:L[Vv]e?\W*|A[Rr]r?\W*)?([A-Z][A-Za-z.' ]{2,}?)\s*,\s*([A-Za-z][A-Za-z. ]{0,14}|0)\W*(?:\(?\d*\)?)\W*(?:arr?|lve?)?\W*$")
def penn(t):
    """'Pennsylvania Station' alone on its line is that of the city printed next to it, Baltimore or New York"""
    rows=[r for r in t.get('stops') or [] if isinstance(r,str)]; at=lambda rx:[i for i,r in enumerate(rows) if rx.search(r)]; b,n=at(BALTO),at(NYC); to={}
    for i in at(PENN): to[rows[i]]='Baltimore, Md.' if b and min(abs(i-k) for k in b)<min((abs(i-k) for k in n),default=99) else 'New York, N. Y.'
    for c in (c for x in t['trips'] for s in x['segments'] for c in s):
        if PENN.match(c['stop']): c['housed']=re.sub(r'^\W+|[\s\W]+$','',c['stop']); c['stop']=to.get(c['stop'],'New York, N. Y.')
def housed(t,mode):
    """The city stands on a line without times and its depots below it: 'Joliet, Ill.' over 'Grey. Depot' over 'Trlwy's Depot'. These times are the city's, not the next town's. -> how many"""
    rows=[r for r in t.get('stops') or [] if isinstance(r,str)]; timed=Counter(c['stop'] for x in t['trips'] for s in x['segments'] for c in s if c['time']); to=defaultdict(set); n=0
    def house(r):
        if CORNER.match(r): return True
        r=re.sub(r'\d+ .*$','',r) if HOUSED.search(re.sub(r'\d+ .*$','',r)) else r      # 'Greyhound Depot, 170 N. State St'
        w=re.findall('[a-z]+',re.sub(r"[.'](?=[a-z]\b)|\b[a-z]+ (?:st|ave)\b",'',r.lower())); w=[k for k in w if len(k)>1 and k not in HOUSEWORD]
        return bool(HOUSED.search(r)) and not any(key(k) in MAJ or key(k) in BY[2]['bus'] for k in w) and len(w)<2
    i=0
    while i<len(rows)-1:
        r=rows[i]; m=TOWNLINE.match(r); k=i+1
        if (m or key(re.sub(r'\W*\(\d+\)\W*$','',r)) in MAJ) and timed[r]<=timed[rows[k]]//8 and not HOUSED.search(r) and not CORNER.match(r):
            while k<len(rows) and house(rows[k]): to[rows[k]].add(m and f'{m[1].strip()}, {m[2].strip()}' or r); k+=1
        i=max(k,i+1)
    for c in (c for x in t['trips'] for s in x['segments'] for c in s) if to else ():
        w=to.get(c['stop'],())
        if len(w)==1: c['housed']=re.sub(r'^\W+|[\s\W]+$','',c['stop']); c['stop']=next(iter(w)); n+=1
    return n
def alike(tables,mode):
    """The towns of a suburban line stand twice or four times on the page, out and back, on weekdays and Sundays. A name garbled in one of these lists is read from the same row of another: 'Shesanut' beside 'Chestnut Hill'"""
    alt=BY[2]['bus' if mode=='bus' else 'rail']; bare=lambda r:re.sub(r'\W*(arr?|lve?)?\W*$','',re.sub(r'\s*[(\[].*$','',re.sub(r'^\W+','',r)))
    good=lambda r:key(split_state(wide(bare(r)))[0]) in alt or PENN.match(r) or any(a.match(re.sub(r'^\W+','',r)) for a,_,_ in ALIAS); L=[]
    for n,t in enumerate(tables):
        l=[]
        for r in (t.get('stops') or [] if 'error' not in t else [])+['STATIONS']:
            if re.search(r'STATI[O0]NS',r):      # another list begins
                if len(l)>7 and len(set(l))==len(l): L.append((n,l))
                l=[]
            elif re.search('[A-Za-z]{2}',r) and not re.search(r'LEAVE|ARRIVE|\b19\d\d\b|^\W*L?E?[AI]?VE\W*$',r): l.append(r)
    new=[{} for _ in tables]; k=[[key(bare(r)) or key(r) for r in l] for _,l in L]
    for i,(n,l) in enumerate(L):
        for j,(_,m) in enumerate(L):
            if i==j or abs(len(l)-len(m))>3: continue
            for way in (1,-1):
                b=m[::way]; u,v=k[i],k[j][::way]; fix={}
                for p in range(len(l)):
                    q=max((q for q in range(max(0,p-3),min(len(b),p+4))),key=lambda q:fuzz.ratio(u[p],v[q]),default=None)
                    if q is not None and fuzz.ratio(u[p],v[q])>=80: fix[p]=q
                if len(fix)<.6*len(l) or any(fix[p]>=fix[q] for p,q in zip(fix,list(fix)[1:])): continue
                for p,r in enumerate(l):      # beside a row that is the same in both, or between two of them with as many rows between; more alike where only one side tells
                    if p in fix or good(r) or r in new[n]: continue
                    s={fix[q]+p-q for q in (p-1,p+1) if q in fix} or {fix[q]+p-q for q in (max((q for q in fix if q<p),default=None),min((q for q in fix if q>p),default=None)) if q is not None}
                    if len(s)==1 and 0<=(q:=s.pop())<len(b) and q not in fix.values() and good(b[q]) and fuzz.ratio(u[p],v[q])>=(45 if fix.keys()>={p-1,p+1} else 55): new[n][r]=b[q]
    return new
def doubled(tables):
    """One column read twice: by its own table, and by the next one, whose names stand on the other side of it. The same number with the same minutes,
    one after the other, but beside other names: the reading with fewer of them goes, if the other is a clear one. Where the names agree it is one train that the page prints twice. (No. 857 from Chestnut Hill was also a train to Hill Crest.)"""
    of=defaultdict(list); gone=set()
    for i,t in enumerate(tables):
        for x in t.get('trips',()):
            v=[c for s in x['segments'] for c in s if c['time']]
            if x.get('number') and len(v)>5: of[str(x['number'])].append((i,x,[c['time'] for c in v],[key(c['stop']) for c in v]))
    for l in of.values():
        for i,x,m,a in l:
            for j,y,n,b in l:
                if i==j or len(n)<len(m)+2 or y['confidence']!='high': continue
                for o in (0,1):      # all but the first or the last
                    p,q=m[o:len(m)-1+o],a[o:len(m)-1+o]; k=next((k for k in range(len(n)-len(p)+1) if n[k:k+len(p)]==p),None)
                    if k is not None and sum(fuzz.ratio(u,v)>=60 for u,v in zip(q,b[k:]))<len(q)/2: gone.add(id(x))
    for t in tables:
        if any(id(x) in gone for x in t.get('trips',())): t['trips']=[x for x in t['trips'] if id(x) not in gone]
    return len(gone)
def unnumbered(tables,st):
    """A line of times taken for one of numbers: "Enon Osborn" 6:38, "No. 647", Patterson Field 6:50. The two names were read as one, the times of Osborn had none, and a number in the middle of a column begins another bus. Where most
    of these numbers are clock times between the line above and the line below, the pieces are one trip again, and the name is two where the page has both."""
    m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); timed=lambda x:[c for s in x['segments'] for c in s if c['time']]; names={key(c['stop']) for t in tables for x in t.get('trips',()) for c in timed(x)}
    for t in tables:
        by=defaultdict(list); hit=[]; other=0
        for x in t.get('trips',()): by[x.get('column'),x['direction']].append(x)
        for l in by.values():
            for a,b in zip(l,l[1:]):
                n=str(b['number'] or '').strip(); A,B=timed(a),timed(b)
                if not n or not A or not B: continue
                v=int(n[:-2])%12*60+int(n[-2:]) if re.fullmatch(r'(1[0-2]|[1-9])[0-5]\d',n) else None; p,q=m(A[-1])%720,m(B[0])%720
                if v is not None and (v-p)%720<=90 and (q-v)%720<=90 and (q-p)%720<=150: hit.append((a,b,(v-p)%720))
                else: other+=1
        if len(hit)<2 or len(hit)<=2*other: continue
        into={}
        for a,b,late in hit:
            while id(a) in into: a=into[id(a)]
            A,B=timed(a),timed(b); at=m(A[-1])+late; day=A[-1].get('day_offset',0); name=A[-1]['stop'].split(); cut=next((i for i in range(1,len(name)) if key(' '.join(name[:i])) in names and key(' '.join(name[i:])) in names),None); new=[]
            if cut:
                A[-1]['stop']=' '.join(name[:cut]); d=day+at//1440; new=[dict(stop=' '.join(name[cut:]),printed=str(b['number']),time=f'{at%1440//60:02}:{at%60:02}',**({'day_offset':d} if d else {}))]
            d=day+(m(B[0])<m(A[-1]))-B[0].get('day_offset',0)
            for c in B if d else (): c['day_offset']=c.get('day_offset',0)+d
            s=a['segments']; a['segments']=s[:-1]+[s[-1]+new+b['segments'][0]]+b['segments'][1:]; a['days']=a['days'] or b['days']; a['confidence']=max(a['confidence'],b['confidence'],key=['high','medium','low'].index); into[id(b)]=a; st['times taken for numbers']+=1
        t['trips']=[x for x in t['trips'] if id(x) not in into]
HEAD=re.compile(r'(?i)^\W*(january|february|march|april|june|july|august|september|october|november|december|jan|feb|mar|apr|aug|sept?|oct|nov|dec)(?![a-z])\W*(\d[\dxlo ,.]*)?\W*$|\b19[34]\d\b')
FOOT=re.compile(r'(?i)^\W*((cen|eas|mou|pac|atl)[a-z]*\W*time\b|daily serv|via [a-z]|table\b|(l?e?ave|m[l1i8]s?|194|no|[1i])\W*$)')      # the same beside another line of the heading, above the first stop or below the last
def headline(x):
    """The line with the date and the numbers of the trains, read as a line of times: "February 101 103 107" is no stop at 1:01. A train that had neither a number nor a name has its number from there."""
    C=[c for s in x['segments'] for c in s]; H=[c for c in C if HEAD.search(c['stop'])]+[c for c in C[:1]+C[-1:] if len(C)>2 and FOOT.search(c['stop'])]
    if not H: return 0
    x['segments']=[l for s in x['segments'] if (l:=[c for c in s if not any(c is h for h in H)])]; m=re.fullmatch(r'\W*(?:No\. ?|[MBΨ])?(\d{1,2})[ .-]?(\d{1,2})\W*',str(H[0].get('printed') or ''))
    if m and not x['number'] and not x.get('train_name') and len({c.get('printed') for c in H})==1: x['number']=m[1]+('-' if '-' in str(H[0]['printed']) else '')+m[2]
    return 1
def as_printed(names):
    """read by eye: 'Portland, Me.' is Portland in Maine, and no index made from the scans ('Portiand') knows better"""
    return {r:(n,st,'printed') for r in names for n,st in [split_state(wide(r))] if st}
def spelled(res):
    """and the spelling of the page is kept where the index has another: only the state comes from there"""
    out={}
    for r,(n,st,how) in res.items():
        own=split_state(wide(r))[0].strip(' ,'); same=key(own)==key(n); torn=re.search(r"[a-z]\.?[A-Z]|\.[A-Z]|[^A-Za-z.' -]",re.sub(r'\b(Mc|Mac|De|Du|La|Le|D|O)(?=[A-Z])','',n))
        out[r]=(own,st,how) if how!='station' and (same and (torn or '.' not in own) or not same and '.' not in own and fuzz.ratio(key(own),key(n))>=75) else (n,st,how)
    return out
def one(p):
    base=from_baseline.has(p.stem); d=from_baseline.load(p.stem,SimpleNamespace(**globals())) if base else json.load(open(p,encoding='utf8')); pg=d['pdf_page']; book=p.stem[:4].strip('_'); out=[]; st=Counter()
    mode='bus' if book=='bus' else 'air' if pg<80 else 'train'
    if (book=='bus' and (pg<35 or pg>928)) or (book=='rail' and pg>1229): return p.stem,[],st     # front matter, indexes, ads
    for c in (c for t in d['tables'] for x in t.get('trips',()) for s in x['segments'] for c in s): c['stop']=depot(c['stop'])
    if not base: unnumbered(d['tables'],st)
    st['read twice']+=doubled(d['tables']) if mode=='train' and not base else 0      # what was read by eye needs no repair
    if base: st['pages from the baseline']+=1; st.update({'baseline: '+k:v for k,v in d['st'].items()})
    for t,w in zip(d['tables'],alike(d['tables'],mode) if mode!='air' and not base else ()):
        for c in (c for x in t.get('trips',()) for s in x['segments'] for c in s) if w else (): c['stop']=w.get(c['stop'],c['stop'])
    for t in d['tables']:
        if 'error' in t: st['errors']+=1; continue
        no=re.match(r'\d+',t['table'] or ''); no=int(no[0]) if no and book=='bus' else None
        for c in (c for x in t['trips'] for s in x['segments'] for c in s):      # 'Ogden (Mount. time)' is Ogden: the note is where the clock changes, and those are the towns where trains end and connect
            if k:=clocks.of(c['stop']): c['clock']=k
            if base: continue
            w=re.sub(r"(?i)[\s.*]*[(\[][^)\]]*time\b[^)\]]*(?:[)\]]|$)",' ',c['stop']).strip()
            if k and re.search('[A-Z][A-Za-z]{2,}',v:=clocks.TAG.sub(' ',w).strip()): w=v      # 'San Francisco(P.T.)': the same for the short form
            w=re.sub(r"[\s+.*]*[\[{(]?\s*(LEAVE|ARRIVE)\s*[\]})]?\W*$",'',w); w=re.sub(r"(?i)\s*\([^)]*\bstation\b[^)]*\)?\W*$",'',w) if re.match(r"[A-Z][A-Za-z.]{2,}",w) else w      # 'Newark [LEAVE', 'Washington (P.R.R. Union Station)'
            if w!=c['stop'] and re.search('[A-Z][A-Za-z]{2,}',w) and not re.match(r'\W*(ARR|L?E?A[VY]E|LVE|I?VE|NBi)\b',w):
                if mode=='train' and re.search(r'(?i)\([^)]*\w\W*station\b',c['stop']): c['housed']=c['stop']      # which station it is stays with the stop
                c['stop']=w
        if not base: beneath(t)
        if mode=='bus': st['depot below its city']+=housed(t,mode)
        else: penn(t)
        whole={}      # a name printed on two lines, 'Knox-' over 'ville': the arrival stands beside the one half and the departure beside the other
        for x in t['trips']:
            c=[c for s in x['segments'] for c in s]
            for u,v in zip(c,c[1:]):
                if re.fullmatch(r'(?i)(ville|burgh?|field)[\W\d]*(arr?|lv|lve)?\W*',v['stop']) and re.fullmatch(r'[A-Z][a-z]{2,}\W*',u['stop']):
                    w=re.sub(r'\W+$','',u['stop'])+re.match('[A-Za-z]+?(?=arr?$|lve?$|[^A-Za-z]|$)',v['stop'])[0].lower()
                    if key(w) in MAJ: whole[u['stop']]=whole[v['stop']]=w
                elif u['stop']=='Bowling' and re.match('Green',v['stop']): whole[u['stop']]=whole[v['stop']]='Bowling Green'
                elif book=='rail' and re.fullmatch(r'(North|South|East|West|Grand|Fort|Salt|New|Saint|San|Los|Des|El|La|Lake)',u['stop']) and re.fullmatch(r"[A-Z][a-z']{2,}",v['stop']) and key(u['stop']+v['stop']) in BY[2]['rail'] and key(v['stop']) not in BY[2]['rail']: whole[u['stop']]=whole[v['stop']]=u['stop']+' '+v['stop']      # 'North (Mt. time)' over 'Platte (Cent. time)'
        for c in (c for x in t['trips'] for s in x['segments'] for c in s) if whole else (): c['stop']=whole.get(c['stop'],c['stop'])
        names=inline([[c['stop'] for s in x['segments'] for c in s if len(c['stop'])>2] for x in t['trips']]); pr=RO[bisect.bisect([a for a,_ in RO],pg)-1][1] if mode=='train' else None; res=resolve(names,mode,no,pr,as_printed(names) if base else None); res=spelled(res) if base else res; good=sum(v[2]!='inferred' for v in res.values())/max(1,len(names))
        if FIRST: 
            for v in res.values(): st['prior',pr,v[1]]+=v[2]!='inferred'
        word=sum(bool(re.search(r"[A-Z][a-z]{2,}|[A-Z]{4,}",n)) and not re.search(r'(?i)baggage|holiday|sleeping|lounge|coaches?\b|compt',n) for n in names)/max(1,len(names))
        poor=len(names)<2 or (good<.3 and word<.6) or (mode!='air' and good<(.2 if len(names)>4 else .34))
        few=poor and not timetable(t) and shuttle(t)
        if base: poor=few=False
        if poor and not few and not timetable(t): st['junk_tables']+=1; st['J',t['id'],' | '.join(names[:5])]+=0; st['junk_trips']+=len(t['trips']); continue
        if mode=='bus': op,of=bus_op(t,d['masthead'],d.get('source')=='baseline')
        else:
            op=RO[bisect.bisect([a for a,_ in RO],pg)-1][1]; of='page_range'
            nx=bisect.bisect([a for a,_ in RO],pg); short=nx>=len(RO) or RO[nx][0]-RO[nx-1][0]<=2; lh=re.sub(r'\s+',' ',t.get('local_heading') or '')
            if short and mode=='train' and re.fullmatch(r"[A-Z][A-Z .,&'\-—()]+",lh) and re.search(r'RAIL|LINES|COMPANY|R\. ?R',lh) and len(lh)<60: op,of=lh.title(),'heading'
            if op=='-': op=t['operator'] if t['operator'] and OPW.search(t['operator']) and len(t['operator'])<60 else None; of='masthead' if op else None
        T=[]
        for x in t['trips']:
            if mode=='train' and not base: st['heading read as a time']+=headline(x)
            if mode=='train' and not base and any(k_:=[all(re.fullmatch(r'\W*\d*\W*',c['stop']) for c in g) for g in x['segments']]) and not all(k_): x['segments']=[g for g,o_ in zip(x['segments'],k_) if not o_]; st['a line of figures below the train']+=sum(k_)
            seg=[]; un=0
            for s in x['segments']:
                S=[]
                for c in s:
                    r=res.get(c['stop']); c=dict(c); c['printed_stop']=c.pop('housed',None) or c['stop']
                    if not base and c.get('stop_type')=='flag' and (c.get('mark') or ' ')[0] in '*†‡§¶': del c['stop_type']; st['signs of the days that were read as an f']+=1      # Pennsylvania Station, New York: †12 55
                    if r:
                        c['stop'],c['state']=r[0],r[1]
                        if r[2]=='inferred': c['state_inferred']=True
                    else: un+=1; c['stop']=wide(c['stop'])
                    if c['printed_stop']==c['stop']: c.pop('printed_stop')
                    S.append(c)
                if S: seg.append(S)
            n=sum(map(len,seg)); conf=x['confidence']
            if n<2: st['too_short']+=1; continue
            if conf=='high' and un>.25*n: conf='medium'
            if mode=='air' and conf=='high': conf='medium'
            if x['days'] is None and conf=='high' and mode=='bus': conf='medium'
            y=dict(number=x['number'],days=x['days'],days_printed=x['days_printed'],direction=x['direction'],confidence=conf,column=x.get('column'),**{k:x[k] for k in('train_name','twice','line','beside') if x.get(k)},segments=seg)
            f=[c for c in x.get('flag_stops_untimed',[]) if c['stop'] in res]
            if f: y['flag_stops_untimed']=[dict(stop=res[c['stop']][0],state=res[c['stop']][1]) for c in f]
            T.append(y); st[conf]+=1; st['stops']+=n; st['stops_resolved']+=n-un
        if not T: continue
        out.append(dict(id=t['id'],mode=mode,operator=nice(op),operator_from=of,table=t['table'],title=t['title'],effective=t['effective'],timezone=t['timezone'],timezone_from=t['timezone_from'],**({'motor':True} if t.get('motor') else {}),**({'clock':t['clock']} if t.get('clock') is not None else {}),**({'heading_zone':t['heading_zone']} if 'heading_zone' in t else {}),**({'page_clock':d['clock']} if d.get('clock') else {}),source=dict(guide=d['guide'],issue=d['issue'],pdf_page=pg),trips=T,**({'poor':names} if poor else {}),**({'few':1} if few else {}))); st['tables']+=1; st['trips']+=len(T); st['m_'+mode]+=len(T)
    return p.stem,out,st
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); F=[f for f in sorted((R/'data/pages').glob('*.json')) if b'"later":true' not in f.read_bytes()[:400]]; F=sorted(F+[R/f'data/pages/{n}.json' for n in from_baseline.names()-{f.stem for f in F}]); init(); tot=Counter(); A=[]
    with ProcessPoolExecutor(12,initializer=init) as e:      # pass 1 only learns which states each railroad serves
        c=Counter()
        for n,o,s in e.map(one,[f for f in F if f.stem.startswith('rail')],chunksize=8): c.update({k:v for k,v in s.items() if isinstance(k,tuple)})
    pr=defaultdict(dict)
    for (_,o,s),v in c.items(): pr[o][s]=v
    pr={o:{s:min(1.,4*v/max(1,sum(d.values()))) for s,v in d.items()} for o,d in pr.items()}
    with ProcessPoolExecutor(12,initializer=init,initargs=(pr,)) as e:
        for n,o,s in e.map(one,F,chunksize=8): tot+=s; A+=[(n,o)]
    if any('poor' in t for _,o in A for t in o):      # a table let in on the look of its names has to have some that a map knows
        from build_site import official
        towns=dict.fromkeys(k for k,_ in official() if len(k)>2)
        for _,o in A:
            for t in [t for t in o if 'poor' in t]:
                a=t.pop('poor'); r=real(a,towns); least=.5 if t.pop('few',0) else .28; tot['kept although few names are known' if r>=least else 'junk_tables']+=1; print('few names known',t['id'],'kept' if r>=least else 'left out',round(r,2),' | '.join(a[:6]))
                if r<least: o.remove(t)
    import by_hand      # pages copied out by eye
    EYE=from_baseline.names(); B={n:o for n,o in A if n in EYE}; A=[(n,o) for n,o in A if n not in EYE]      # the baseline is right as it is: nothing below is done to it until the names of the companies
    PAGES_={n:o for n,o in by_hand.PAGES.items() if n not in EYE}; ADD_={n:o for n,o in by_hand.ADD.items() if n not in EYE}
    A=[(n,PAGES_.get(n,o)) for n,o in A]; A+=[(n,o) for n,o in PAGES_.items() if n not in {a for a,_ in A}]; A=[(n,[t for t in o if t['id'] not in by_hand.INSTEAD]+ADD_.get(n,[])) for n,o in A]; A+=[(n,o) for n,o in ADD_.items() if n not in {a for a,_ in A}]
    A=[(n,by_hand.aurora(o) if n=='rail_1197' and o else o) for n,o in by_hand.corrected(A)]
    print('smudges that are no times',sum(by_hand.smudged(r) for _,o in A for t in o if t['mode']!='air' for r in t['trips']))
    print('signs that were read as a figure',sum(by_hand.blotted(r) for _,o in A for t in o if t['mode']!='air' for r in t['trips']))
    print('noon that is midnight',sum(by_hand.midnight(r) for _,o in A for t in o if t['mode']!='air' for r in t['trips']))
    A=sorted(A+list(B.items()),key=lambda e:e[0]) if B else A
    for n,o in A:
        for t in o: opfix(t)
    beside(A)
    print('owners that fit no table',[(p,o[0]) for p,l in OWNERS.items() for o in l if not o[2]])
    # tables with no heading of their own: take the operator when the tables before and after agree
    bus=[t for n,o in A for t in o if t['mode']=='bus']; pageop(bus)
    for i,t in enumerate(bus):
        if t['operator'] is None:
            a=next((x['operator'] for x in bus[i-1::-1][:12] if x['operator']),None) if i else None; b=next((x['operator'] for x in bus[i+1:i+13] if x['operator']),None)
            if a and a==b: t['operator'],t['operator_from']=a,'neighbouring_tables'
    # the rides that the Guide itself gives to another bus company
    import carriers; st=Counter(); used={t['operator'] for t in bus if t['operator']}
    for n,o in A:
        if n.startswith('bus'):
            carriers.owned(o,n,st,OPS,used)
            for t in o:
                if t['operator']: t['operator']=nice(t['operator'])
    print('bus tables and the name above them',dict(st)); st=Counter()
    for n,o in A:
        if n.startswith('bus') and any(m:=carriers.meaning(o,n).values()):
            for t,of in zip(o,m):
                t['trips']=carriers.split(t,of,st)
                for r in t['trips']:
                    if r.get('line'): r['line']=nice(r['line'])
    print('buses that belong to another company than their timetable',dict(st))
    # the trains of another railroad, whose name stands over the column, are in a table of its own
    for n,o in A:
        for t in list(o):
            by={}; [by.setdefault(r.pop('line',None) or t['operator'],[]).append(r) for r in t['trips']]
            if len(by)==1 and (w:=next(iter(by)))!=t['operator']: t['operator'],t['operator_from']=w,'heading'
            elif len(by)>1 and (t['mode']=='bus' or all(len(l)>1 or w.startswith('Baltimore & Ohio') for w,l in by.items())): t['trips']=by.pop(t['operator'],[]); o+=[{**t,'id':t['id']+(str(i) if i else '')+'l','operator':w,'operator_from':'heading','trips':l} for i,(w,l) in enumerate(by.items())]
        o[:]=[t for t in o if t['trips']]
    # a column headed 'Bus' among those of the trains is no train: it stands in a table of its own
    split=0
    for n,o in A:
        for t in list(o) if n.startswith('rail') else ():
            if t['mode']!='train' or t.get('motor'): continue
            l=[r for r in t['trips'] if (c:=[c for s in r['segments'] for c in s if c['time']]) and all(x.get('by')=='bus' for x in c)]
            if not l: continue
            split+=len(l)
            if len(l)==len(t['trips']): t['motor']=True; continue
            t['trips']=[r for r in t['trips'] if not any(r is x for x in l)]; own=next((x for x in o if x['id']==t['id']+'b'),None)
            if own: own['trips']+=l
            else: o.append({**t,'id':t['id']+'b','trips':l,'motor':True})
    print('columns headed Bus on the pages of trains',split)
    # the bus lines of the railroads stand among their trains: 'Bus Service - Providence, Buzzards Bay, Hyannis'. Not a table of trains and buses in one ('Rail and Motor service'), nor one that marks the lines of the bus: 'Train connections between New York and Providence' above that to Hyannis
    both=lambda t:len({x.get('by')=='bus' for r in t['trips'] for s in r['segments'] for x in s if x['time']})>1
    motor=[t for n,o in A if n.startswith('rail') for t in o if t.pop('motor',t['mode']=='train' and bool(BUSES.search(str(t['title'] or ''))) and not MIXED.search(str(t['title'])) and not both(t))]
    for t in motor: t['mode']='bus'
    print('tables of buses on the pages of railroads',len(motor),[t['id'] for t in motor])
    print('stops whose table says nothing of its clock, as the rest of the company',clocks.printed([t for n,o in A for t in o if t['mode']!='air']))
    (OUT/'t').mkdir(parents=True,exist_ok=True); P=defaultdict(set); O=defaultdict(lambda:[None,0]); I=[]
    for f in (OUT/'t').glob('*.json'): f.unlink()      # generated files only
    for n,o in A:
        if not o: continue
        (OUT/f't/{n}.json').write_text(json.dumps(o,ensure_ascii=False,separators=(',',':')),encoding='utf8')
        for t in o:
            pl=list(dict.fromkeys((c['stop'],c['state']) for x in t['trips'] for s in x['segments'] for c in s if c.get('state') and not c.get('state_inferred')))
            for q in pl: P[q].add(t['id'])
            I.append(dict(id=t['id'],mode=t['mode'],operator=t['operator'],table=t['table'],title=t['title'],effective=t['effective'],trips=len(t['trips']),first=pl[0] if pl else None,last=pl[-1] if pl else None)); O[t['operator'],t['mode']][1]+=1
    w=lambda n,x:(OUT/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    w('places.json',[[i,a,b,sorted(t)] for i,((a,b),t) in enumerate(sorted(P.items(),key=lambda z:(z[0][0],z[0][1])))]); w('tables.json',I); w('operators.json',[dict(name=a,mode=m,tables=v[1]) for (a,m),v in sorted(O.items(),key=lambda z:-z[1][1]) if a])
    J=[k[1:] for k in tot if isinstance(k,tuple) and k[0]=='J']; tot=Counter({k:v for k,v in tot.items() if isinstance(k,str)})
    if '-v' in sys.argv:
        import random; [print(*j) for j in random.sample(J,min(30,len(J)))]
    print(dict(tot)); print('places',len(P),'operators',len({a for a,_ in O if a}),'tables without operator',sum(t['operator'] is None for n,o in A for t in o),'| size MB',round(sum(f.stat().st_size for f in OUT.rglob('*.json'))/1e6,1))
    print('without operator',[t['id'] for n,o in A for t in o if t['operator'] is None])
    print('operator source',Counter(t['operator_from'] for n,o in A for t in o))
    for q in (('Chicago','IL'),('Boise','ID'),('Denver','CO'),('New York','NY'),('Los Angeles','CA'),('Atlanta','GA'),('Seattle','WA'),('Memphis','TN')): print(q,len(P.get(q,())),end=' ; ')

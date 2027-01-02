"""What the railroads say of the cars of their trains: "No. 19-The Chief. Sleeping Cars, Chicago to Phoenix". Reads the transcribed lists of equipment (baseline/pages) and writes work/cars.json:
[page, the numbers over the list, the names over it, from, to, the kind of car, the numbers in the line itself, the line]. Towns stand as they are called there; join_runs.mjs finds the ones on the way of the train (tools/through.mjs)."""
import json,os,re,sys
from bisect import bisect
from pathlib import Path
R=Path(__file__).resolve().parent.parent
SAME=str.maketrans({'l':'i','1':'i','|':'i','j':'i','0':'o','5':'s','8':'b','é':'e','ö':'o'})
def bare(s): return re.sub(r'[^a-z0-9]','',s.lower()).translate(SAME).replace('rn','m')
SHORT={'N.Y.':'New York','New York City':'New York','Los Ang.':'Los Angeles','Los Ange.':'Los Angeles','L.A.':'Los Angeles','Phila.':'Philadelphia','Phila':'Philadelphia','Wash.':'Washington','Balto.':'Baltimore','Pitts.':'Pittsburgh','Minn':'Minneapolis','Mpls.':'Minneapolis','San Fran.':'San Francisco',
       'San Francisco-Oakland':'San Francisco','K.C.':'Kansas City','Ft. Worth':'Fort Worth','Jax.':'Jacksonville','St. Pete':'St. Petersburg','St. Pete.':'St. Petersburg','Winston Salem':'Winston-Salem','Saint Louis':'St. Louis','Saint Paul':'St. Paul','Mont.':'Montreal','Grand Rapids':'Grand Rapids','New Orl.':'New Orleans','Cinti.':'Cincinnati','Cin.':'Cincinnati','Okla. City':'Oklahoma City',
       'Paul':'St. Paul','Waukee':'Milwaukee','Wayne':'Ft. Wayne','Smith':'Fort Smith','Myers':'Ft. Myers','Pines':'Southern Pines','Angeles':'Los Angeles','Mexico':'Mexico City'}      # and what is left of a name after the end of a line
NO_TOWN='Section Barber Vale Rains West North Junction Hiawatha California Texas Kansas Ohio Okla Lahoma Nigh Pacific Frisco Katy Southland Chesapeake'.split()      # towns of these names there are, but not in the lists: 14-Section, Barber-Valet
STATES=re.compile(r',\s*(?:N\.? ?[YJCHM]|S\.? ?C|Pa|W\. ?Va|Va|Ohio|O|Ill|Ind|Mo|Kans?|Texas|Tex|La|Miss|Ala|Ga|Fla|Tenn|Ky|Mich|Wis|Minn|Iowa|Ia|Neb|Colo|Ore|Wash|Calif|Cal|Ont|Que|Md|Del|Conn|Mass|Vt|Me|Okla|Ark|Mont|Utah|D\. ?C)\b\.?,?(?![a-z])')
STATION=re.compile(r'\([^()]{2,22}\)(?=\W{0,2}(?:to|and)\b)')      # New York (G.C.T.) to Montreal
KINDS=[('sleep',r'sleep|section|bedroom|roomette|compartment|drawing|\bsec\b|d\. ?r\.|pullman|berth|cpt'),('coach',r'coach|chair|reclining|seats'),('parlor',r'parlor'),('dining',r'din(ing|er)|caf|grill|buffet|meal'),('lounge',r'lounge|club|observation|tavern')]
HEAD=re.compile(r"^\W*(?:(?:the )?[A-Z][A-Za-z .'’&-]{3,40}?\W{0,4})?(?:Train|TRAIN|No|NO)s?\b[.,:\s]*(?=[\dIlO])"); NUM=re.compile(r'(?<![\d.:$])(\d{1,4}[A-Z]?(?: ?[-–—] ?\d{1,4}[A-Z]?)*)(?![\d%/:])')
def towns():
    P=json.loads((R/os.environ.get('DATA','docs/data')/'places.json').read_text(encoding='utf8')); out={}
    for q in P:
        for a,b in (('',''),('Fort ','Ft. '),('Ft. ','Fort ')):
            k=bare(b+q[0][len(a):]) if q[0].startswith(a) else ''
            if len(k)>=4 and q[0] not in NO_TOWN: out.setdefault(k,q[0])
        if q[0].endswith(' Junction') and len(q[0])>12: out.setdefault(bare(q[0][:-8]+'Jx'),q[0])
    for a,b in SHORT.items(): out[bare(a)]=b
    return out
def titles(): return {bare(re.sub(r'^the ','',t,flags=re.I)):t for t in json.loads((R/os.environ.get('DATA','docs/data')/'network.json').read_text(encoding='utf8'))['nm'] if t and len(t)>4}
CAR=re.compile(r'\W*(Standard |Through |Tourist |Observation |Club |Buffet )?(Sleep|Coach|Dining|Diner|Parlor|Chair|Lounge|Cafe|Tavern)')
class Towns:
    def __init__(s,names): s.at=names; s.long=max(map(len,names))
    def before(s,k):      # the longest name that k ends with
        for n in range(min(s.long,len(k)),1,-1):
            if k[-n:] in s.at: return n,s.at[k[-n:]]
    def after(s,k):
        for n in range(min(s.long,len(k)),1,-1):
            if k[:n] in s.at: return n,s.at[k[:n]]
def squeeze(s):      # the line without blanks and points, and where each letter stood
    out,at=[],[]
    for i,c in enumerate(s.replace('rn','m ')):
        if c.isalnum(): out.append(c.lower().translate(SAME)); at.append(i)
    return ''.join(out),at
def pairs(s,T,back=False):
    """'Chicago to Dallas-Fort Worth' -> [(where it begins, where it ends, 'Chicago', ['Dallas', 'Fort Worth'], whether it is said for both ways)]"""
    for r in (STATES,STATION): s=r.sub(lambda m: ' '*len(m[0]),s)
    k,at=squeeze(re.sub(r'\bJn\b','Jx',s)); out=[]; end=0; both=s.lower().find('between')
    for m in re.finditer(r'to|and|(?<=[a-z])(?=[a-z])',k) if back else re.finditer('to',k):      # back: Norfolk and Cincinnati, Washington-Memphis, for both ways
        i,j=m.span()
        if i==j and not re.fullmatch(r' ?[-–—] ?',s[at[i-1]+1:at[i]]): continue
        if i<end or j>=len(k) or not s[at[j]:at[j]+1].isupper() and s[at[j]:at[j]+1] not in '0158': continue
        a,b=T.before(k[end:i]),T.after(k[j:] if '(' not in s[at[j]:] else k[j:bisect(at,s.index('(',at[j]))])
        if not a or not b or i==j and any(k[i-x:i+y] in T.at for x in range(1,min(i,14)+1) for y in range(2,12)): continue      # Winston-Salem is one town
        p=at[i-a[0]]
        if p and not s[p].isupper() and s[p] not in '0158': continue      # the and of Cleveland
        z=j+b[0]; to=[b[1]]
        while z<len(k):      # and on to the next one: Houston-Galveston, Dallas and Fort Worth
            gap=s[at[z-1]+1:at[z]]; w=3 if k.startswith('and',z) else 0; n=T.after(k[z+w:]) if w or re.fullmatch(r'\W{0,2}[-–—,/&]\W{0,2}',gap) else None
            if not n or not s[at[z+w]].isupper() or n[0]<4: break
            to.append(n[1]); z+=w+n[0]
        out.append((at[i-a[0]],at[z-1]+1,a[1],to if m[0]=='to' and both<0 else to[-1:],m[0]!='to')); end=z
    return out
def heads(s,names):
    """The numbers and the name of a heading, or None."""
    m=HEAD.match(s)
    if m:
        rest=s[m.end():]; first=re.split(r'(?<=\d)\W*(?:[-–—.(★ ]\W*)(?=[A-Za-z]{4})',rest,maxsplit=1)[0]; first=re.sub(r'(?<![A-Za-z])[Il](?=[\dIl])|(?<=\d)[Il]','1',first); first=re.sub(r'(?<=\d)O|O(?=\d)','0',first); nos=[re.sub(r'\W+','-',n) for n in NUM.findall(first)]
        if nos: k=bare(s); return nos,[t for b,t in names.items() if len(b)>5 and b in k][:4]
    k=re.sub('^the','',bare(s))
    if k in names and s.upper()==s or k in names and s.rstrip('. ').endswith(('Limited','Special')): return [],[names[k]]
def gutters(L,wide):
    """Where the columns of a page of lists are divided: in two, or in three."""
    def cross(x): return sum(l[0]<x-6 and l[2]>x+6 for l in L)/max(1,len(L))
    best=lambda f: min((cross(x),abs(x-f*wide),x) for x in range(int((f-.07)*wide),int((f+.07)*wide),4))
    two,three=best(.525),[best(.375),best(.665)]
    return [three[0][2],three[1][2]] if two[0]>.12 and max(t[0] for t in three)<two[0]/2 else [two[2]] if two[0]<.5 else []
def read(page,T,names):
    d=json.loads((R/f'work/raw/rail_{page:04d}.json').read_text(encoding='utf8')); text=[t for t in d['text'] if t[5]>.5]; found=[(t,pairs(t[4],T)) for t in text]; good=[t for t,p in found if p]
    if len(good)<2 and not any(re.search("Sleeping Car",t[4]) for t in text): return []
    good=good or text
    listed=sum(bool(CAR.match(t[4])) for t in text)>3; G=gutters(good,d['size'][0]); col=lambda x: sum(x>g for g in G); tops=[]
    for t in text:
        h=heads(t[4],names)
        if h: tops.append([col(t[0]+10 if t[2]-t[0]>.5*d['size'][0] else (t[0]+t[2])/2),t[1],h,t])
    tops.sort(key=lambda h:h[:2]); starts=[(col(t[0]+5),t[1]) for t in text if CAR.match(t[4])]
    if listed: found=[(t,p or pairs(t[4],T,True)) for t,p in found]
    ways=[(col(t[0]+5),t[1]) for t,p in found if p and not heads(t[4],names)]
    for a,b in zip(tops,tops[1:]):      # No. 19, Chicago to Ash Fork; No. 47, Ash Fork to Phoenix; and then the cars from Chicago to Phoenix, in both. Not where the first has cars of its own: Nos. 95 and 96, Washington and Birmingham
        if a[0]==b[0] and b[1]-a[1]<75 and a[2][0] and b[2][0] and not any(c==a[0] and a[1]-3<y<b[1]+3 for c,y in starts) and not any(c==a[0] and a[1]+3<y<b[1]-3 for c,y in ways): b[2]=([*a[2][0],*[n for n in b[2][0] if n not in a[2][0]]],[*a[2][1],*b[2][1]])
    kinds=sorted((col(t[0]+5),t[1],k) for t in text for k,r in KINDS if re.search(r,t[4],re.I) and re.match(r'\W*[A-Z]',t[4])); out=[]
    for t,ps in found:
        for a,z,p,to,back in ps:
            x=t[0]+(t[2]-t[0])*a/max(1,len(t[4])); c=col(x+5); over=[h for h in tops if h[0]==c and h[1]<=t[1]+3]; h=max(over,key=lambda h:h[1],default=None)
            part=t[4][max(0,a-40):]; kind=next((k for k,r in KINDS if re.search(r,part,re.I)),'') or next((k for cc,y,k in reversed(kinds) if cc==c and t[1]-60<y<=t[1]+3),'')
            if back and not (kind and h and t[1]-h[1]<420): continue
            below=' '.join(u[4] for u in sorted(text,key=lambda u:u[1]) if col(u[0]+5)==c and t[1]+4<u[1]<t[1]+22 and not pairs(u[4],T) and not heads(u[4],names)); line=(t[4][a:]+' '+below)[:150]
            nos=[re.sub(r'\W+','-',n) for m in re.finditer(r'(?<!car)(?<!car )(?<!cars )(?:Nos?|Trains?|from|in|to|with)\W{0,3}(?=\d)((?:[\d\-–—]+(?:\W{0,3}(?:and|,|&)\W{0,2})?)+)',re.sub(r'(?<=\d)o\b','0',line),re.I) for n in NUM.findall(m[1])]
            for q in to:
                for a_,b_ in [(p,q),(q,p)][:1+back]:
                    if q!=p: out.append([page,h[2][0] if h else [],h[2][1] if h else [],a_,b_,kind,nos,line])
    return out
# --- the transcribed lists (baseline/pages, [equipment] and the notes that speak of cars): since 2027-01-01 instead of read() above, which goes by the software's reading of the scans
TOP=re.compile(r"(?:\b(?:Nos?|Trains?|Pool)\b\.?|#)\s*((?:\d{1,4}[A-Z]?)(?:\s*[-–—/]\s*\d{1,4}[A-Z]?(?![\d%]))*(?:\s*(?:,|and|&)\s*(?:(?:Nos?|Trains?)\b\.?\s*)?\d{1,4}[A-Z]?(?:\s*[-–—/]\s*\d{1,4}[A-Z]?)*(?!\s*(?:a|p)\.? ?m\b))*)",re.I)
def top(title,names):
    """The numbers and the names over a list: 'Florida Special (New York Section), No. 87, Daily. Last trip May 6', 'Morning Star - Trains 5 and 6'"""
    nos=[re.sub(r'\W+','-',k) for m in TOP.finditer(title) for k in re.findall(r'\d{1,4}[A-Z]?(?:\s*[-–—/]\s*\d{1,4}[A-Z]?)*',m[1])]; k=bare(title)
    return list(dict.fromkeys(nos)),[t for b,t in names.items() if len(b)>5 and b in k][:4]
def inside(line): return [re.sub(r'\W+','-',n) for m in re.finditer(r'(?<!car)(?<!car )(?<!cars )(?:Nos?|Trains?|from|in|to|with)\W{0,3}(?=\d)((?:[\d\-–—]+(?:\W{0,3}(?:and|,|&)\W{0,2})?)+)',line,re.I) for n in NUM.findall(m[1])]
def typed(f,T,names):
    d=json.loads(f.read_text(encoding='utf8')); page=int(f.stem[-4:]); out=[]; over=([],[]); loose=False
    kind_=lambda s:next((k for k,r in KINDS if re.search(r,s,re.I)),'')
    def put(h,text,kind,both):
        for a,z,p,to,back in pairs(text,T,both):
            for q in to:
                for a_,b_ in [(p,q),(q,p)][:1+back]:
                    if q!=p: out.append([page,*h,a_,b_,kind,inside(text),text[:300]])
    for e in d['equipment']:
        h=top(e['title'] or '',names); ways=[r for r in e['rows'] if any(pairs(c,T,True) for c in r['cells'])]
        if loose and h[0]: h=([*over[0],*[n for n in h[0] if n not in over[0]]],list(dict.fromkeys([*over[1],*h[1]])))      # No. 19, Chicago to Ash Fork; No. 47, Ash Fork to Phoenix; and then the cars from Chicago to Phoenix, in both
        over=h; loose=not e['rows']; last=''
        for r in e['rows']:
            text=' | '.join(r['cells']); kind=last=kind_(r['cells'][0]) or kind_(text) or last; m=re.match(r'[^\w]*(?:(?:Nos?|Trains?)\b\.?\s*)?((?:\d{1,4}[A-Z]?(?:\s*(?:,|and|&|-|–)\s*)?)+)(?=\s|\||$)(?!\s*[-–]?\s*(?i:sec|bed|comp|room|double|a\.? ?m|p\.? ?m))',text) if not h[0] else None; put((top('No. '+m[1],{})[0],h[1]) if m else h,text,kind,True)      # '41 and 42 | Jackson-Shreveport | Cafe-Lounge car': the number stands in the row
    for t in [*d['notes'],*(n for t in d['tables'] for n in t.get('notes',[]))]:
        t=t if isinstance(t,str) else ' '.join(t['text']) if isinstance(t.get('text'),list) else t.get('text') or ''
        if re.search(r'(?i)\b(?:sleep|coach|pullman|parlor|through car|cars?\b)',t) and not re.search(r'(?i)motor ?coach|\bbus',t) and (h:=top(t,names))!=([],[]): put(h,t,kind_(t),False)
    return out
if __name__=='__main__':
    T,names=Towns(towns()),titles(); out=[]
    for f in sorted((R/'baseline/pages').glob('rail_????.json')):
        if int(f.stem[-4:])>95: out+=typed(f,T,names)      # the pages before are fares to airports and the lines of small railroads: "New York City; to Newark and vicinity" is no car
    (R/'work/cars.json').write_text('[\n'+',\n'.join(json.dumps(o,ensure_ascii=False) for o in out)+'\n]\n',encoding='utf8'); print(len(out),'ways of cars on',len({o[0] for o in out}),'pages,',sum(not o[1] and not o[2] for o in out),'without a train over them')

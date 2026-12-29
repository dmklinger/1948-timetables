"""Stage 2: work/raw/*.json -> tables with trips. Pure geometry + timetable logic; no OCR here."""
import json,re,pathlib,sys,copy,by_box
from collections import defaultdict
import numpy as np
from PIL import Image
from statistics import median
R=pathlib.Path(__file__).resolve().parent.parent; RAW=R/'work/raw'
DIG={'n':'11','u':'11','H':'11','o':'0','O':'0','Q':'0','D':'0','l':'1','I':'1','i':'1','r':'1','x':'1','L':'1','j':'1','!':'1','|':'1','一':'1','S':'5','s':'5','z':'2','Z':'2','B':'8','a':'2','g':'9','e':'2','£':'f','t':'†','T':'†'}
INFIX=True      # bus guide prints note letters between hour and minute; old-style rail digits would be mistaken for them
BLANK=re.compile(r'^[\s.\-–—=_~…·,:;\'"`一二=]*$')
def snap(m):
    """cell rows come from evenly spaced lines and can slip where a column has gaps; the page-wide text pass knows the true height"""
    dg=lambda t:re.sub(r'\D','',t); T=[(x[0],x[2],(x[1]+x[3])/2,dg(x[4])) for x in m['text'] if re.search(r'\d\D?\d\d',x[4])]; C=m['cols']; P=m['pitch']
    B=defaultdict(list)
    for t in T: B[int(t[2]//32)].append(t)
    for c in m['cells']:
        d=dg(c[4])
        if not 3<=len(d)<=4 or C[c[0]][1]-C[c[0]][0]>95 or len(c[4])>9: continue
        x=(C[c[0]][0]+C[c[0]][1])/2; y=(c[1]+c[2])/2; b=int(y//32)
        h=[t for i in(b-1,b,b+1) for t in B.get(i,()) if t[0]-4<x<t[1]+4 and abs(t[2]-y)<P*1.05 and d in t[3]]
        if h:
            k=min(h,key=lambda t:abs(t[2]-y))[2]-y
            if abs(k)>2: c[1]+=k; c[2]+=k
def source(n):
    """a leaning page has been straightened and read again (turned.py -flat): that reading takes the place of the first"""
    return n+'_u' if (RAW/f'{n}_u.json').exists() else n
def load(n):
    """page json with the cell boldness replaced by a combined, page-normalised score"""
    global INFIX; INFIX=not n.startswith('rail'); n=source(n)
    m=json.load(open(RAW/f'{n}.json',encoding='utf8')); p=R/f'work/bold/{n}.json'
    if p.exists():
        B=json.load(open(p)); K=(0,1) if n.startswith('rail') else (0,2,3); W=(.4,1.) if n.startswith('rail') else (.7,1.,1.)
        if len(B)>5:
            S=[]
            for k in K:
                v=sorted(f[k] for f in B.values()); q=(v[int(.85*(len(v)-1))]-v[int(.15*(len(v)-1))]) or 1; S.append((v[len(v)//2],q))
            for i,f in B.items(): m['cells'][int(i)][3]=sum(w*max(-2.,min(2.,(f[k]-a)/q)) for k,w,(a,q) in zip(K,W,S))/sum(W)
            m['bold']=True
    snap(m); reread(m,n); m['centre']={id(m['cells'][int(i)]):v for i,v in CENTRES().get(n,{}).items()}
    if not INFIX: unbrace(m); snapnames(m)
    return m
def unbrace(m):
    """a city's name set sideways, with a brace, in front of its two or three depots: 'Phila. { North Phila., Pa. Sta., Broad St.' The names behind the brace begin further right, so they stood in a
    column of their own, and the trains to the city ended one stop short of it. They are the last names of the column they end level with"""
    C=m['cols']; P=m['pitch']; mid=lambda c:(c[1]+c[2])/2; of=defaultdict(list)
    for c in m['cells']: of[c[0]].append(c)
    for j,b in enumerate(C):
        N=of[j]
        if b[1]-b[0]<60 or not 2<=len(N)<=8 or b[3]-b[2]>9*P or not all(re.match(r'\W*[A-Z(\[{]',c[4]) for c in N) or sum(bool(re.search('[A-Za-z]{3}',c[4])) for c in N)<.6*len(N) or any(re.match(r'\W*(Daily|STATIONS)',c[4]) for c in N): continue
        level=[i for i,a in enumerate(C) if i!=j and a[1]-a[0]>=90 and abs(a[1]-b[1])<=3 and 15<=b[0]-a[0]<=90 and len(of[i])>3]; up=[i for i in level if abs(b[2]-C[i][3])<4]; down=[i for i in level if abs(b[3]-C[i][2])<4]
        if not up or any(not any(re.search(r'STATIONS|ARRIVE|LEAVE',c[4]) for c in of[i][:3]) for i in down): continue      # where the column goes on below them they are put together already
        x0=min(C[i][0] for i in up); strip=[c for k,o in enumerate(C) if x0-2<=o[0] and o[1]<=b[0]+3 for c in of[k] if b[2]-3<mid(c)<b[3]+3]      # the sideways letters
        if any(re.search('[A-Za-z]{4}',c[4]) for c in strip) or sum(bool(re.search(r'\d',c[4])) for c in strip)>max(1,.34*len(strip)): continue      # a column of miles, or names cut in two by a rule
        drop={id(c) for c in strip+N}; m['cells']=[c for c in m['cells'] if id(c) not in drop]
        for i in up: C[i][3]=b[3]; m['cells']+=[[i,*c[1:]] for c in N]
        m['braced']=m.get('braced',0)+1
def snapnames(m):
    """station names too are cut on an even grid that can slip by a line; the page-wide text pass knows their true height"""
    k=lambda s:re.sub('[^a-z]','',s.lower()); C=m['cols']; P=m['pitch']; B=defaultdict(list)
    for x in m['text']:
        if len(k(x[4]))>=4: B[k(x[4])[:4]].append(((x[1]+x[3])/2,x[0],x[2],k(x[4])))
    for c in m['cells']:
        w=C[c[0]]
        if w[1]-w[0]<90: continue
        s=re.sub(r'^(lve?|arr?|ive)(?=[a-z]{4})','',k(c[4])); y=(c[1]+c[2])/2
        if len(s)<4: continue
        h=[t for t in B.get(s[:4],[])+B.get(k(c[4])[:4],[]) if w[0]-8<t[1] and t[2]<w[1]+60 and abs(t[0]-y)<P*1.4 and (t[3][:7] in k(c[4]) or s[:7] in t[3])]
        if h:
            d=min(h,key=lambda t:abs(t[0]-y))[0]-y
            if abs(d)>1.5: c[1]+=d; c[2]+=d
NET=True
def DOTS(D={}):
    p=R/'work/reader/dots.json'
    if not D and p.exists(): D.update(json.load(open(p)))
    return D
ONE=set('IlrxiXLjnuNoOQDz|![]') # letters the OCR gives for figures
def lead(t):
    "footnote mark or flag letter in front of the figures"
    q=re.match(r'^\W*?([A-Za-z*†‡§¶♮#])[\s.]*(?=.*\d)',t.strip()); return q[1] if q and q[1] not in ONE and not(q[1]=='H' and len(re.sub(r'\D','',t))<4) else ''
def CENTRES(D={}):
    p=R/'work/reader/centre.json'
    if not D: D.update(json.loads(p.read_text()) if p.exists() else {'':{}})
    return D
def SIGNS(D={}):
    if not D: p=R/'work/reader/marks.json'; D.update(json.loads(p.read_text(encoding='utf8')) if p.exists() else {'':{}})
    return D
def reread(m,n):
    """rail guide: second opinion from the purpose-made time reader (reader.py). Each cell gains [6]=dict(kind,p,c=candidates,pm) and,
    when the reader is sure and the general OCR made no sense of it, the reader's text"""
    p=R/f'work/reader/pred/{n}.npz'
    if INFIX or not NET or not p.exists(): return
    import numpy as np
    z=np.load(p); V=z['v'].astype(np.float32); m['net']=True
    dp=set(DOTS().get(n,())); sg=SIGNS().get(n,{})
    for j,i in enumerate(z['idx']):
        c=m['cells'][i]; o=times(c[4])
        if int(i) in dp and set(re.sub(r'\D','',c[4]))<={'0','1'} and not re.search('[A-Za-z]',c[4]) and not(o and o[0][2]<.1 and c[5]>.9): c[4]='....'; c[3]=None; c.append(dict(kind=1,p=.99,c=[],pm=.5)); continue      # nothing taller than a leader dot in there
        judge(c,V[j])
        if len(c)>6 and str(int(i)) in sg: c[6]['sign']=sg[str(int(i))]
def judge(c,V):
    """V: variants x 34 log-probabilities from the time reader for this cell"""
    import numpy as np
    K=V[:,:4].argmax(1); S=V[:,:4].max(1)+(K==0)*(V[:,4:16].max(1)+V[:,16:22].max(1)+V[:,22:32].max(1)); w=int((S-np.array([0,.05,.5,.5])[:len(S)]).argmax())
    v=V[w]; k=int(K[w]); pr=float(np.exp(S[w])); t=c[4]; kp=float(np.exp(v[k])); r=dict(kind=k,p=pr,c=None,pm=float(np.exp(v[33]))); ocr=times(t); dg=re.sub(r'\D','',t)
    if len(dg)>5: return      # two columns run together: dealt with by unfuse
    if k==0:
        h,a,b=v[4:16],v[16:22],v[22:32]; cost=lambda q:max(0.,float(-(h[q//60]+a[q%60//10]+b[q%60%10]))-.25)
        H=np.argsort(-h)[:3]; A_=np.argsort(-a)[:3]; B_=np.argsort(-b)[:4]; D={int(x)*60+int(y)*10+int(u) for x in H for y in A_ for u in B_}|{q for _,q,_ in ocr}; oc={q:(mk,co) for mk,q,co in ocr}; sure=bool(ocr) and ocr[0][2]<.1 and c[5]>.9
        mk=lead(t); L=[]
        for q in D:
            o=oc.get(q); L.append((o[0] if o else (mk+('#' if '#' in (ocr[0][0] if ocr else '') else '')),q,cost(q)+(min(o[1],1.) *.5 if o else .5 if sure else .1)-max(0.,-.0)))
        L.sort(key=lambda x:x[2]); best=L[0]; r['c']=[x for x in L[:5] if pr<.8 or x[2]<best[2]+3]      # clearly printed figures are not argued with
        if kp>.75 and (not ocr or ocr[0][1]!=best[1]) and best[2]<1.2:
            ip=INL.search(t); tail=(' '+ip[1].upper()+'M') if ip and re.search(r'\d',t[:ip.start(1)]) else ''; r['ocr']=t
            c[4]=(mk if best[0] or mk else '')+f"{best[1]//60 or 12} {best[1]%60:02}"+tail
        c[5]=round(min(1.,pr/.9),3); c[3]=float(np.clip(v[33]-v[32],-3,3))/3
    elif k==2 and kp>.8 and len(dg)<2 and not AP.match(t) and max(r['pm'],1-r['pm'])>.8: c[4]='P M' if r['pm']>.5 else 'A M'; c[5]=max(c[5],kp)
    elif t=='?' and k==2: c[4]='P M' if r['pm']>.5 else 'A M'
    elif k==1 and kp>.85 and len(set(dg))<2 and not re.search(r'[A-Za-z]{2}',t): c[4]='....'
    elif k==3 and kp>.85: r['c']=[]
    if k!=0: c[3]=None
    c.append(r)
def times(raw):
    """candidate readings of one cell: [(marks, minute of 12h clock, cost)]"""
    s=re.sub('[²³¹⁰-₉①-⓿❶-➓٠-٩０-９]','',raw).strip().replace('·','').replace('.','').replace(',','').replace("'",'').replace('`','').replace('£','f')
    if not INFIX: s=re.sub(r'(?<=\d)\s*[^\w\s#‖|]+$','',s)      # ditto marks after the figures
    if not INFIX and re.fullmatch(r'[IlioO\s]{3,5}',s): s=re.sub('[Ili]','1',re.sub('[oO]','0',s))      # II IO
    if not re.search(r'\d',s) or len(s)>9: return []
    out={}
    def add(m,d,c):
        if len(d) not in (3,4): return
        h,mi=int(d[:-2]),int(d[-2:])
        if 1<=h<=12 and mi<60 and d[0]!='0':
            k=(h%12)*60+mi
            if k not in out or out[k][1]>c: out[k]=(m,c)
    t=re.sub(r'\s+','',s); t=re.sub(r'(?<=\d)[#‖|]+(?=\d\d$)','',t) if re.search(r'\d[#‖|]+\d\d$',t) else t
    rest=re.search(r'\d[#‖|]+\d\d$',re.sub(r'\s+','',s)) is not None
    z=re.fullmatch(r'(\D?)(\d{1,2})[+×✕†‡](\d\d)',t) or (re.fullmatch(r'()(1[0-2])1(\d\d)',t) if INFIX else None)
    if z: add(z[1]+'~x',z[2]+z[3],.1)
    if z and out: return [(m,k,c) for k,(m,c) in out.items()]
    z=re.fullmatch(r'([^\d\s]?)(\d{1,2})([a-hj-kmnp-wyzA-HJ-NP-Z*§†]|x)(\d\d)',re.sub(r'\s+','',s)) if INFIX else None
    if z: add(z[1]+'~'+z[3],z[2]+z[4],0.)      # 7a50 = 7:50 with note 'a'
    if z and out: return [(m,k,c) for k,(m,c) in out.items()]
    z=re.fullmatch(r'(\D{0,2})(\d{1,2}?)(?:11|1l|l1|ll|H|N|11?\|)(\d\d)',t)
    if z and len(t)>=5: add(z[1]+'#',z[2]+z[3],.3)
    for k in range(0,min(4,len(t))):
        m,b=t[:k],t[k:]; c=0.
        if any(ch.isdigit() for ch in m): c+=.9*sum(ch.isdigit() for ch in m)+(0 if m in ('1','5','8','11') and not INFIX else 1.5)
        if m and m[0].isalpha() and k<=2: c+=.9 if m[0] in 'IlrxioL' else .05
        d=''
        for ch in b:
            if ch.isdigit(): d+=ch
            elif ch in DIG and DIG[ch].isdigit(): d+=DIG[ch]; c+=.25
            else: d=None; break
        if d is None: continue
        add(m+('#' if rest else ''),d,c)
        if len(d)==3 and d[0]=='1' : add(m,'1'+d,c+2.)          # 11 30 read as 1 30
        if len(d)==3 and d[0] in '012' and k: add(m,'1'+d,c+.5)
    if not out or min(c for _,c in out.values())>.5:      # no clean reading: a rule or a mark beside the figures was read as one more figure
        z=re.fullmatch(r'(\d|1[0-2])[1457|+](\d\d)',t)
        if z: add('~x',z[1]+z[2],.6 if t[len(z[1])] in '1|+' else 1.2)      # 4121 = 4|21
        z=re.fullmatch(r'(\d|1[0-2])[023689](\d\d)',t)
        if z: add('~x',z[1]+z[2],1.3)      # 9041 = 9*41, on bus pages 8645 = 8 (drop) 45: the mark between hour and minutes
        z=re.fullmatch(r'(\d{3,4})\d',t)
        if z: add('',z[1],1.3)      # 7303 = 7 30 with a reference mark
    return sorted(((m,k,c) for k,(m,c) in out.items()),key=lambda x:x[2])[:4]
ANCH=6.
def solve(cells,anchor=None,bw=.35,glyph=None):
    """cells: [(cands, bold)] in travel order. anchor={index:'AM'|'PM'}. Viterbi over absolute minutes. Returns choices [(marks,abs minute)], cost."""
    S=[]; told=anchor and not glyph and len(anchor)>=.8*len(cells)      # AM or PM is printed beside every time: then a train may take 20 hours from Salt Lake City to Sacramento
    for i,(c,b) in enumerate(cells):
        cur={}; most=1439 if told and i in anchor and i-1 in anchor else 1080
        for m,k,cost in c:
            for h in range(0,9):
                v=k+720*h
                if i==0:
                    if h>1: continue
                    p,q=0,None
                else:
                    p,q=None,None
                    for u,(pc,_,_) in S[-1].items():
                        d=v-u
                        if d<(-1000 if glyph else -90) or d>most: continue
                        w=pc+(d/400. if d>=0 else 3.5+min(2.,-d/240) if glyph else 3.+(-d)/60 if d<-62 else 2.6-d/120)+(2.2 if d>600 else 1.5 if d>300 else 0)      # the clock steps back up to an hour at a time zone or where daylight time ends
                        if p is None or w<p: p,q=w,u
                    if p is None: continue
                a=0
                if anchor and i in anchor and ('PM' if h%2 else 'AM')!=anchor[i]: a=2.5 if glyph and i in glyph else ANCH
                if glyph and i in glyph and ('PM' if h%2 else 'AM')!=glyph[i]: a+=ANCH      # light figures are a.m., heavy ones p.m.
                a+=(bw*max(0,-b if h%2 else b) if b is not None else 0)
                w=p+cost+a
                if v not in cur or w<cur[v][0]: cur[v]=(w,q,m)
        if not cur: return None
        S.append(cur)
    v=min(S[-1],key=lambda k:S[-1][k][0]); tot=S[-1][v][0]; out=[]
    for i in range(len(S)-1,-1,-1): w,q,m=S[i][v]; out.append((m,v)); v=q
    return out[::-1],tot
TAILS=re.compile(r'(?<=[a-z\d)])[\s.,…·]*[\s.…·]([AVMN]|[LI][irlsxv]?)[.,\s]*$')
def tails(rows):
    """'Oakland A' and under it 'Oakland L': the small 'Ar' and 'Lv' at the end of the line of dots, of which only the first letter was read. Only where several names of a table end so."""
    E=[(r,m) for r in rows if not r['role'][0] and not r['role'][1] for m in [TAILS.search(r['name'])] if m and len(r['name'][:m.start()])>=4 and not re.search(r'(?i)\b(ave|avenue|street|st|track|gate|pier|route|rt|hwy|jct|unit)\W*$',r['name'][:m.start()])]
    if len(E)<3 or not any(m[1]=='A' for _,m in E) and not any(m[1][0]=='L' for _,m in E): return
    for r,m in E: r['name']=r['name'][:m.start()].rstrip(' .,'); r['role'][1]={'A':'ar','L':'lv'}.get(m[1][0])
def clean_name(s):
    s=re.sub(r'[^\x00-\u024f…‐-―‘-”²³ᵃ]','',s); s=re.sub(r'^\W*(Ar|Lv)[^\w(]+(?=\w)',r'\1 ',s); s=s.replace('…','.').replace('·','.'); role=[None,None]
    s=re.sub(r'^\W*(Ar|Lv|ar|lv)[aA](?=[A-Z][a-z])',r'\1 ',s); s=re.sub(r'^(?:art|zarr|aarr)\b(?=\W)','arr',s)
    s=re.sub(r'\.{2,}|[-=_—"]{2,}',' ',s).strip(' .,-=_*+^\'"|十:;')
    m=re.match(r'^(?i:(lve|lye|ive|1ve|lv|ly|iv|arr|ar|le))[\s.,^²*]*(?=[^a-z]|\Z)',s)
    if m: role[0]='ar' if m[1].lower().startswith('ar') else 'lv'; s=s[m.end():]
    m=re.search(r'(?:(?<=[\s.,)a-z^]))(lve|ive|1ve|1v|Lv|lv|Ly|arr|aarr|zarr|Ar|ar)[\s.,]*$',s)
    if m and len(s)-len(m[0])>=3 and (m[1] in('lve','ive','1ve','Lv','Ly','Ar','aarr','zarr') or s[m.start()-1:m.start()] in ' .,)' ): role[1]='ar' if 'ar' in m[1].lower() else 'lv'; s=s[:m.start()]
    if not role[1]:
        m=re.search(r'(?<=[A-Za-z&.])(Ar|Lv|lv)$|(?<=,\s[A-Z][a-z]{2})(ar)$|(?<=,\s[A-Z][a-z])(ar)$',s)
        if m and len(s)>5: role[1]='ar' if 'ar' in m[0].lower() else 'lv'; s=s[:m.start()].rstrip('& ')
    if not role[0] and re.match(r'[Ll]v[a-z]{3}',s): role[0]='lv'; s=s[2:].capitalize()
    if not role[0] and re.match(r'Lye[ .]?[A-Z]',s): role[0]='lv'; s=s[3:].strip(' .')
    if not role[0]:
        m=re.match(r'^(Ar|Lv|Ly)(?=[a-z]{3})',s)
        if m and not re.match(r'(?i)ar(k|l|m|n|p|r|t|c|a|d|g|e|i|v|senal)|ly(n|o|t|d|l|m)',s): role[0]='ar' if m[1]=='Ar' else 'lv'; s=s[2:].capitalize()
    s=re.sub(r'\((?:MT|CT|ET|PT|EST|CST|H\.?S\.?)\)','',s,flags=re.I); s=re.sub(r'^[\s\d^²*+.,\-|;:\'«»a]*(?=[A-Z])','',s); s=re.sub(r'[\sóöòéèôδΔ&.,\-=_*|^²ᵃ]+$','',s)
    s=re.sub(r'(?<=[a-z])(?=[A-Z])',lambda m:'' if re.search(r'(?:Mc|Mac|De|La|Le|Du)$',s[:m.start()]) else ' ',s); s=re.sub(r',(?=\S)',', ',s)
    s=re.sub(r'^[^\w("]+','',s)
    if s[:1].islower() and len(s)>3 and not re.match(r'(?i)via|foot',s): s=s[0].upper()+s[1:]
    return re.sub(r'\s+',' ',s).strip(),role
def near(a,b,t=3.6): return abs(a-b)<t
def two(raw):
    """'4 55 12 15' -> ('4 55','12 15') when a faint rule let two columns fuse"""
    d=re.sub(r'[^0-9]','',raw)
    if not 6<=len(d)<=8 or re.search(r'[A-Za-eg-z]{2}',raw): return None
    ok=lambda t:1<=int(t[:-2])<=12 and int(t[-2:])<60 and t[0]!='0'
    o=[(d[:k],d[k:]) for k in (3,4) if 3<=len(d)-k<=4 and ok(d[:k]) and ok(d[k:])]
    if not o: return None
    if len(o)>1:
        g=re.match(r'\D*(\d{1,2})\s*(\d\d)\s',raw+' '); o=[x for x in o if g and x[0]==g[1]+g[2]] or o[:1]
    return o[0]
def unfuse(cols):
    out=[]
    for c in cols:
        T=[x for x in c['cells'] if len(re.findall(r'\d',x[4]))>=3]; P=[x for x in T if two(x[4])]
        if len(P)<3 or len(P)<.4*len(T): out.append(c); continue
        x0,x1=c['x']; mid=(x0+x1)/2; A,B=[],[]
        for x in c['cells']:
            q=two(x[4])
            if q: A.append(x[:4]+[q[0],x[5]]); B.append(x[:4]+[q[1],x[5]]); continue
            w=x[4].split()
            if len(w)==2 and not re.search(r'\d',x[4]): A.append(x[:4]+[w[0],x[5]]); B.append(x[:4]+[w[1],x[5]])
            elif re.fullmatch(r'\D*',x[4]) and re.match(r'(?i)^(am|pm)(am|pm)$',x[4].replace(' ','')): t=x[4].replace(' ',''); A.append(x[:4]+[t[:2],x[5]]); B.append(x[:4]+[t[2:],x[5]])
            elif re.fullmatch(r'\d{6}',x[4]): A.append(x[:4]+[x[4][:3],x[5]]); B.append(x[:4]+[x[4][3:],x[5]])
            # a lone time in a fused column: which half it belongs to is unknown, so it is left out rather than guessed
        out+=[dict(side=c['side'],x=(x0,mid),cells=A,fused=True),dict(side=c['side'],x=(mid,x1),cells=B,fused=True)]
    return out
def splitfused(C,by,ph):
    """a rule that fades half-way leaves one wide column below (or above) two narrow ones: cut it where the narrow ones meet"""
    C=[list(c) for c in C]
    for k in range(len(C)):
        T=[x for x in by[k] if len(re.findall(r'\d',x[4]))>=3]; P=[x for x in T if two(x[4])]
        if k in ph or not 45<C[k][1]-C[k][0]<130 or len(P)<3 or len(P)<.35*len(T): continue
        x0,x1,y0,y1=C[k]; mid=[(abs(C[a][1]-(x0+x1)/2),C[a][1]) for a in range(len(C)) if a!=k and a not in ph and near(C[a][0],x0) and x0+18<C[a][1]<x1-18 and (abs(C[a][3]-y0)<9 or abs(C[a][2]-y1)<9)]
        if not mid: continue
        c=min(mid)[1]; u=unfuse([dict(side='',x=(x0,x1),cells=by[k])])
        if len(u)!=2: continue
        C[k]=[x0,c,y0,y1]; by[k]=u[0]['cells']; C.append([c,x1,y0,y1]); by[len(C)-1]=u[1]['cells']
    return C,by
class Middle(list):
    "a cell of both halves of a column: what was read of one half of it does not count"
def halve(cols,centre={}):
    """rail guide: two time columns whose dividing rule was too faint. The column is about twice as wide as its neighbours; cut it down the middle
    and let the time reader read each half (cells holding '?' are read by readcells.py rest). What stands in the middle of it belongs to both: the Morning Daylight, No. 99, has the whole width from Los Angeles to San Jose, and
    from there a train and a bus to Oakland side by side"""
    W=[c['x'][1]-c['x'][0] for c in cols if sum(bool(times(x[4])) for x in c['cells'])>=2]; out=[]; med=median(W) if W else 0
    for c in cols:
        w=c['x'][1]-c['x'][0]; T=[x for x in c['cells'] if len(re.findall(r'\d',x[4]))>=3]; n2=sum(bool(two(x[4])) for x in T); inl=sum(bool(INL.search(x[4])) for x in T); PR=re.compile(r'(?i)\W*[ap]\W?m\W*[ap]\W?m\W*'); pair=sum(bool(PR.fullmatch(x[4])) for x in c['cells'])
        if not(62<w<130 and inl<.2*len(T)+1 and ((n2>=2 and n2+pair>=.12*len(T)) or (n2+pair>=1 and len(W)>4 and w>1.7*med))): out.append(c); continue
        x0,x1=c['x']; mid=(x0+x1)/2; H=([],[]); both=[x for x in c['cells'] if abs(centre.get(id(x),1)-.03)<.1 and not two(x[4]) and not PR.fullmatch(x[4]) and not re.search(r'(?i)[ap]\W?m\W*\d|\d\W*[ap]\W?m',x[4])]
        if sum(bool(times(x[4])) for x in both)<3: both=[]
        for x in c['cells']:
            if any(x is o for o in both): H[0].append(Middle(x)); H[1].append(Middle(x)); continue
            q=two(x[4]); a=re.findall(r'(?i)[ap]\W?m',x[4]) if PR.fullmatch(x[4]) else None; d=re.fullmatch(r'(\d{2,3})\s*[-–]?\s*(\d{2,3})',x[4].strip())
            for k in(0,1): H[k].append(x[:3]+[None,q[k] if q else a[k] if a else d[k+1] if d and not times(x[4]) else '?',x[5]])
        head=next((x for x in c['cells'] if re.search(r'\d|(?i:[ap]\W?m)',x[4])),None); whole=dict(whole=(x0,x1)) if any(x is head for x in both) else {}      # its number stands over both halves
        out+=[dict(side=c['side'],x=(x0,mid),cells=H[0],fused=True,**whole),dict(side=c['side'],x=(mid,x1),cells=H[1],fused=True,**whole)]
    return out
def stray(m,C,t,st,y0,y1):
    """an outermost column whose rule was too faint to detect, or detected at its foot alone: rebuild it from the page-wide text pass (no boldness known)"""
    read=lambda s:times(s if INFIX else INL.sub('',s))
    if sum(bool(read(x[4])) for c in t for x in c['cells'])<(6 if INFIX else 4) or max(sum(bool(read(x[4])) and '.' not in x[4] for x in c['cells']) for c in t)<3: return t
    Y=[(c[1]+c[2])/2 for c in m['cells'] if c[0]<len(m['cols']) and abs(m['cols'][c[0]][0]-st[0])<3]
    free=lambda x:y0<(x[1]+x[3])/2<y1 and not any(c[0]<(x[0]+x[2])/2<c[1] and c[2]<(x[1]+x[3])/2<c[3] for c in C); level=lambda T:not Y or median([min(abs((x[1]+x[3])/2-y) for y in Y) for x in T])<=4.5; cell=lambda x:[-1,x[1],x[3],None,x[4],x[5]]
    if not INFIX:
        for q in t:
            T=[x for x in m['text'] if q['x'][0]-4<x[0] and x[2]<q['x'][1]+9 and free(x)]
            if q['x'][1]-q['x'][0]<90 and sum(bool(read(x[4])) for x in T)>2 and level(T) and not any(abs(x[1]+x[3]-c[1]-c[2])<9 for x in T for c in q['cells'] if times(c[4])): q['cells']=sorted(q['cells']+[cell(x) for x in T],key=lambda c:c[1])
    for side in(-1,1):
        for _ in range(4):
            e=min([st[0]]+[c['x'][0] for c in t]) if side<0 else max([st[1]]+[c['x'][1] for c in t])
            best=(0,[])
            for r,w in((50,62),) if INFIX else ((50,62),(58,74)):      # the wider one, 'f10 25 AM' in one, only where it holds more
                a,b=(e-r,e-6) if side<0 else (e+6,e+r); T=[x for x in m['text'] if a<(x[0]+x[2])/2<b and x[2]-x[0]<(w if w<70 or not INL.search(x[4]) else 95) and free(x)]; k=sum(bool(read(x[4])) for x in T)
                if k>2 and (k>best[0]+3*bool(best[0]) or k>best[0] and all(INL.search(x[4]) for x in T if read(x[4]) and x not in best[1])) and level(T): best=(k,T)
            if not best[0]: break
            T=best[1]
            if not INFIX and abs(e-st[side>0])<4:      # 'Ossian...... 600' is one line of the page
                for x in m['text']:
                    v=re.search(r'^\W*([^\s.…·]{3,7})[\s.…·]' if side<0 else r'[\s.…·]([^\s.…·]{3,7})\W*$',x[4]) if y0<(x[1]+x[3])/2<y1 and (x[0]<e-40 and e+18<x[2]<e+70 if side>0 else x[2]>e+40 and e-70<x[0]<e-18) else None
                    if v and times(v[1]) and re.search(r'\d{3}',v[1]) and all(abs(x[1]+x[3]-z[1]-z[3])>9 for z in T): T.append([(e+4 if side>0 else x[0]),x[1],(x[2] if side>0 else e-4),x[3],v[1],x[5]])
            T.sort(key=lambda x:x[1]); q=dict(side='L' if side<0 else 'R',x=(min(x[0] for x in T)-3,e) if side<0 else (e,max(x[2] for x in T)+3),cells=[cell(x) for x in T],fused=True)
            t=[q]+t if side<0 else t+[q]
    return t
def unlined(m,T):
    """rail pages: no line at all between the names and their only column on that side. 'Leicester Junc.. 10 25' is one line of the page, and the time stands beyond the edge of the names"""
    for t in T:
        if t.get('across') or len(t['names'])<4 or not t['cols']: continue
        Y=[(c[1]+c[2])/2 for c in t['names']]
        for side in(-1,1):
            e=t['sx'][side>0]; o=0 if side<0 else 2
            if any(c['side']==('L' if side<0 else 'R') for c in t['cols']): continue
            V=[(x,re.search(r'^\W*([^\s.…·]{2,7})' if side<0 else r'([^\s.…·]{2,7})\W*$',x[4])) for x in m['text'] if t['y0']<(x[1]+x[3])/2<t['y1'] and 18<(x[o]-e)*side<64 and ((e-x[2-o])*side>40 or x[2]-x[0]<62)]
            V=[(x,v[1] if v and re.search(r'\d',v[1]) else '?') for x,v in V]; n=sum(bool(times(v)) for _,v in V)
            if n<2 or n+sum(v!='?' for _,v in V)<6 or median([min(abs((x[1]+x[3])/2-y) for y in Y) for x,_ in V])>4.5: continue
            z=(max if side>0 else min)(x[o] for x,_ in V)+3*side; t['cols'].append(dict(side='L' if side<0 else 'R',x=(min(e,z),max(e,z)),cells=sorted([[-1,x[1],x[3],None,v,x[5]] for x,v in V],key=lambda c:c[1]),fused=True)); t['x0']=min(t['x0'],z); t['x1']=max(t['x1'],z); t['cols'].sort(key=lambda c:(c['side']=='R',c['x'][0]+c['x'][1]))
    return T
TITLE=re.compile(r'(?i)^\W*tab[l1i]e\s*(no\.?)?\s*\d+\s?[a-z]?\b')
LEAD=re.compile(r'(?i)[.·…]{2}|[.…]\W*$|^\W*[.…+]|\b(lve?|arr?)\b|leave|arrive|stations|19\d\d')
def notstation(names,yt,P):
    """maps, footnotes and pictures: their lines are not level with the times and carry no leader dots or lve/arr"""
    yn=[(c[1]+c[2])/2 for c in names]; R_=[c for c in names if len(re.findall('[A-Za-z]',c[4]))>=3]
    if not R_ or not yt: return True
    al=sum(min(abs(a-b) for b in yn)<P*.33 for a in yt)/len(yt); dot=sum(bool(LEAD.search(c[4])) for c in R_)/len(R_)
    return al<(.33 if dot>.6 else .45) or (dot<.2 and al<.72) or median(c[5] for c in R_)<.5
def fill(m,names,st,y0,y1):
    """rows of the station column that inner rules or brackets hid from the cell reader, taken from the page-wide text pass"""
    P=m['pitch']; q=defaultdict(list); Y=[(c[1]+c[2])/2 for c in names]
    for x in sorted(m['text'],key=lambda x:x[0]):
        y=(x[1]+x[3])/2
        if y0<y<y1 and x[0]>st[0]-7 and x[2]<st[1]+7 and re.search('[A-Za-z]{2}',x[4]) and x[3]-x[1]<P*2 and all(abs(y-v)>P*.55 for v in Y):
            k=next((k for k in q if abs(k-y)<P*.4),y); q[k].append(x)
    return sorted(names+[[-1,min(x[1] for x in v),max(x[3] for x in v),None,' '.join(x[4] for x in v),min(x[5] for x in v)] for v in q.values() if sum(len(re.findall('[A-Za-z]',x[4])) for x in v)>=3],key=lambda c:c[1]+c[2])
def unite(C,by,ph,P):
    """brackets and inner frames chop a station column into stacked pieces while the time columns beside it run on: put it back together. Not where a piece begins with a date: that is the next table, whose rule happens to run on (Oxford and Chestertown Branch)"""
    for sd in(0,1):      # names left of the times, then right of them
        for k in sorted(range(len(C)),key=lambda k:C[k][2]-C[k][3]):
            c=C[k]
            if k in ph or c[1]-c[0]>=90 or c[3]-c[2]<120 or len(by[k])<6: continue
            W=[w for w in range(len(C)) if by[w] and C[w][1]-C[w][0]>=90 and near(C[w][1-sd],c[sd]) and C[w][2]>c[2]-12 and C[w][3]<c[3]+12 and sum(len(re.findall('[A-Za-z]',x[4]))>=4 for x in by[w])>=.4*len(by[w])]
            if W: q=C[max(W,key=lambda w:len(by[w]))][sd]; W=[w for w in W if (q-C[w][sd])*(1 if sd==0 else -1)<60 or len(by[w])>4]      # a table title reaches across the time columns too
            if not W or max(C[w][3]-C[w][2] for w in W)>.9*(c[3]-c[2]): continue
            new=[C[w][2] for w in W if any(DATEROW.match(x[4]) for x in by[w][:3])]
            if any(DATEROW.match(x[4]) for w in W for x in by[w][3:]): new=[]      # a piece that is several tables already: anew() takes them apart
            own=lambda w:sum(y<C[w][2]+20 for y in new); g=max({own(w) for w in W},key=lambda g:sum(C[w][3]-C[w][2] for w in W if own(w)==g)); whole=len({own(w) for w in W})<2; W=[w for w in W if own(w)==g]
            top,foot=(c[2],c[3]) if whole else (min(C[w][2] for w in W),max(C[w][3] for w in W))
            lo=sorted((C[w][2],C[w][3]) for w in W); sp=[[*lo[0]]]
            for a,b in lo[1:]:
                if a<sp[-1][1]-12: sp[-1][1]=max(sp[-1][1],b)
                else: sp.append([a,b])
            if len(sp)<2 or sum(b-a for a,b in sp)<.5*(c[3]-c[2]): continue
            got=[]
            for w in sorted(W,key=lambda w:C[w][0]-C[w][1]):
                got+=[x for x in by[w] if all(abs((x[1]+x[2]-y[1]-y[2])/2)>P*.5 for y in got)]
            e=(min if sd==0 else max)(C[w][sd] for w in W)
            for w in W: by[w]=[]; ph.add(w)
            C.append([e,c[0],top,foot] if sd==0 else [c[1],e,top,foot]); by[len(C)-1]=sorted(got,key=lambda x:x[1])
def rejoin(C,by,ph,P):
    """a brace beside four stations of a borough, or a note printed sideways, cuts the station column and the time columns at different heights:
    pieces with one outer edge that follow straight on each other, with times running past the joint, are one column"""
    whole=set(); al=lambda t:len(re.findall('[A-Za-z]',t))>=4
    for sd in(0,1):
        W=sorted((w for w in range(len(C)) if w not in ph and by[w] and 90<=C[w][1]-C[w][0]<=420 and sum(al(x[4]) for x in by[w])>=max(3,.4*len(by[w]))),key=lambda w:C[w][2]); used=set(); o=1-sd; far=max if o else min
        nar=[k for k in range(len(C)) if k not in ph and C[k][1]-C[k][0]<90 and sum(bool(times(x[4])) for x in by[k])>=2]
        for a in W:
            if a in used: continue
            G=[a]; K=[]
            while True:
                e=G[-1]; N=[b for b in W if b not in used and b not in G and near(C[b][sd],C[a][sd],5) and -18<C[b][2]-C[e][3]<16]
                if not N: break
                b=max(N,key=lambda b:len(by[b]))
                if any(DATEROW.match(x[4]) for x in by[b][:3]): break      # the next table's heading
                X=far(C[g][o] for g in G+[b]); y=(C[e][3]+C[b][2])/2
                full=lambda w:near(C[w][o],X,5) or any(near(C[j][sd],C[w][o],5) and near(C[j][o],X,5) and min(C[j][3],C[w][3])-max(C[j][2],C[w][2])>.7*(C[w][3]-C[w][2]) for j in range(len(C)) if j not in ph)
                go=[k for k in nar if near(C[k][sd],X,12) and C[k][2]<y-12 and C[k][3]>y+20]
                if not(full(e) and full(b)) or not go: break
                K+=go
                G.append(b)
            used|=set(G)
            if len(G)<2 or sum(len(by[g]) for g in G)<8: continue
            X=C[max(K,key=lambda k:C[k][3]-C[k][2])][sd]; y0,y1=C[G[0]][2],C[G[-1]][3]; got=sorted((x for g in G for x in by[g]),key=lambda x:x[1])
            for g in G: ph.add(g); by[g]=[]
            for j in range(len(C)):      # the braces themselves
                if j not in ph and C[j][2]>y0-8 and C[j][3]<y1+8 and min(C[a][sd],X)-5<C[j][0] and C[j][1]<max(C[a][sd],X)+5: ph.add(j); by[j]=[]
            C.append([C[a][0],X,y0,y1] if sd==0 else [X,C[a][1],y0,y1]); by[len(C)-1]=got; whole.add(len(C)-1)
    return whole
def crossways(C,by,K,P):
    """columns of a table printed "read across": one bus to a line, the towns side by side over it. From column to column the times then differ by a few
    minutes, from line to line by half an hour or more; in an ordinary table it is the other way round"""
    V={k:[(((x[1]+x[2])/2),times(x[4])[0][1]) for x in by[k] if times(x[4]) and times(x[4])[0][2]<.7 and len(re.sub(r'\D','',x[4]))>2] for k in K}; g=lambda a,b:min((a-b)%720,(b-a)%720); out=set()
    for k in K:
        if len(V[k])<4: continue
        D=[g(a[1],b[1]) for a,b in zip(V[k],V[k][1:])]; near_=[j for j in K if j!=k and (abs(C[j][0]-C[k][1])<14 or abs(C[j][1]-C[k][0])<14) and min(C[j][3],C[k][3])-max(C[j][2],C[k][2])>.6*(C[k][3]-C[k][2])]
        A=[g(a[1],b[1]) for j in near_ for a in V[k] for b in V[j] if abs(a[0]-b[0])<P*.4]
        if len(A)>=4 and 0<median(A) and median(A)*1.7<median(D) and median(A)<25: out.add(k)      # two buses at the same minute are no table read across
    return out
def strays(m,T):
    """rail pages: ruled columns of times left over beside a table (behind a doubled rule or a wide merged cell) go to it when their times sit level with its stations"""
    C=m['cols']; P=m['pitch']; by=defaultdict(list)
    for c in m['cells']: by[c[0]].append(c)
    clear=lambda c:(c[6]['kind']==0 and c[6]['p']>.7 if len(c)>6 else INFIX and bool(times(c[4])) and len(re.sub(r'\D','',c[4]))>=2) and re.search(r'\d',c[4])
    inbox=lambda w:any(c['x'][0]-3<(w[0]+w[1])/2<c['x'][1]+3 and min(w[3],t['y1'])-max(w[2],t['y0'])>.3*(w[3]-w[2]) for t in T for c in t['cols'])
    K=[k for k,w in enumerate(C) if 28<w[1]-w[0]<112 and sum(map(bool,map(clear,by[k])))>=3 and not inbox(w)]
    L=[]      # the inner of two nested frames
    for k in sorted(K,key=lambda k:(-len(by[k]),C[k][1]-C[k][0])):
        if not any(abs(C[k][0]+C[k][1]-C[j][0]-C[j][1])<24 and min(C[k][3],C[j][3])-max(C[k][2],C[j][2])>.4*(C[k][3]-C[k][2]) for j in L): L.append(k)
    if INFIX: x_=crossways(C,by,L,P); L=[k for k in L if k not in x_]
    names=[w for i,w in enumerate(C) if w[1]-w[0]>=90 and sum(len(re.findall('[A-Za-z]',c[4]))>=4 for c in by[i])>=max(3,.5*len(by[i]))]
    for _ in range(12):
        hit=False
        for k in L[:]:
            w=C[k]; xm=(w[0]+w[1])/2; best=None; tm=[(c[1]+c[2])/2 for c in by[k] if clear(c)]
            for t in T:
                if min(w[3],t['y1'])-max(w[2],t['y0'])<.75*((min(w[3]-w[2],t['y1']-t['y0'])) if INFIX else w[3]-w[2]): continue
                g=t['x0']-w[1] if xm<t['x0'] else w[0]-t['x1'] if xm>t['x1'] else 0
                if not -12<g<165 or t['sx'][0]<xm<t['sx'][1]: continue
                a,b=sorted((xm,(t['sx'][0]+t['sx'][1])/2))
                if any(a<(n[0]+n[1])/2<b and not(n[0]<t['sx'][1]-9 and n[1]>t['sx'][0]+9) and min(n[3],w[3])-max(n[2],w[2])>.5*(w[3]-w[2]) for n in names): continue      # another list of stations in between
                yn=[(c[1]+c[2])/2 for c in t['names']]; q=[v for v in tm if t['y0']<=v<=t['y1']]
                if len(q)<3 or sum(min(abs(v-y) for y in yn)<P*.36 for v in q)<.85*len(q): continue
                if best is None or g<best[0]: best=(g,t)
            if best:
                t=best[1]; sd='L' if xm<t['sx'][0] else 'R'; t['cols'].append(dict(side=sd,x=(w[0],w[1]),cells=sorted((c for c in by[k] if t['y0']<=(c[1]+c[2])/2<=t['y1']),key=lambda c:c[1])))
                t['cols'].sort(key=lambda c:(c['side']=='R',c['x'][0]+c['x'][1])); t['x0']=min(t['x0'],w[0]); t['x1']=max(t['x1'],w[1]); L.remove(k); hit=True
        if not hit: break
    return T
CLOCK=re.compile(r"\W?[A-Za-zγΨΦφ£†‡*§¶$2468]?\W?\d{1,2}[ .:]?(?:[0-5oO]\s?[0-9oO]|∞)")
def stacks(m,T):
    """rail pages: columns of times that no ruled column covers, because a rule is broken or too faint to be found, that were taken for one with their neighbour, or that the list of
    stations swallowed. The page-wide text pass has read them, so they are put together from that: times one below the other that sit level with the stations of a table next to
    them. They were most often the last columns of a table, the trains back"""
    P=m['pitch']; X=[((x[0]+x[2])/2,(x[1]+x[3])/2,x) for x in m['text'] if isinstance(x[4],str) and x[2]-x[0]<62]; clock=[q for q in X if CLOCK.fullmatch(q[2][4].strip())]
    words=[(x[0],x[2],(x[1]+x[3])/2) for x in m['text'] if len(re.findall('[A-Za-z]',str(x[4])))>=4]; mid=lambda s:median([q[0] for q in s]); real=lambda c:sum(bool(times(z[4])) and len(re.sub(r'\D','',z[4]))>2 for z in c['cells'])
    for t in sorted(T,key=lambda t:t['y0']-t['y1']):
        if t.get('across') or len(t['names'])<4: continue
        yn=sorted((c[1]+c[2])/2 for c in t['names']); S=[]
        other=lambda x,y:any(o is not t and o['x0']<x<o['x1'] and o['y0']-2<=y<=o['y1']+2 for o in T)
        for q in sorted((q for q in clock if t['y0']<=q[1]<=t['y1'] and t['x0']-420<q[0]<t['x1']+420 and not other(q[0],q[1])),key=lambda q:q[1]):
            g=min((s for s in S if abs(median([v[0] for v in s[-5:]])-q[0])<13),key=lambda s:abs(median([v[0] for v in s[-5:]])-q[0]),default=None)
            g.append(q) if g else S.append([q])
        S=[s for s in S if len(s)>=4 and sum(min(abs(q[1]-y) for y in yn)<P*.36 for q in s)>=.8*len(s)]
        S=[s for s in S if not any(o is not s and abs(mid(o)-mid(s))<24 and len(o)>len(s) for o in S)]
        for c in t['cols'][:]:      # what the ruled columns hold already; one that holds two, or little of what stands in it, is given up
            lo,hi=min([z[1] for z in c['cells']] or [t['y1']])-P,max([z[2] for z in c['cells']] or [t['y0']])+P; I=[s for s in S if c['x'][0]-5<mid(s)<c['x'][1]+5 and sum(lo<q[1]<hi for q in s)>.7*len(s)]
            if not I: continue
            big=[s for s in I if len(s)>=5]
            if len(big)>1 and max(map(mid,big))-min(map(mid,big))>26 or c['x'][1]-c['x'][0]<90 and len(I[0])>=6 and len(I[0])>2*real(c): t['cols'].remove(c); continue
            S=[s for s in S if not any(s is i for i in I)]
        S=[s for s in S if sum(any(c['x'][0]-5<q[0]<c['x'][1]+5 and any(abs((z[1]+z[2])/2-q[1])<P*.5 and re.search(r'\d',z[4]) for z in c['cells']) for c in t['cols']) for q in s)<.4*len(s)]
        for s in S[:]:
            x=mid(s)
            if t['sx'][0]<x<t['sx'][1]:
                if sum(w[0]<x+10 and w[1]>x-10 and min(abs(w[2]-q[1]) for q in s)<P*.4 for w in words)>.25*len(s): S=[o for o in S if o is not s]; continue      # the names run on under them
                t['sx']=(t['sx'][0],min(t['sx'][1],x-19)) if x>sum(t['sx'])/2 else (max(t['sx'][0],x+19),t['sx'][1])
                for c in t['names']: c[4]=re.sub(r'(?<=[A-Za-z.)])[\s.…*†‡]*(?:\d[\s.*†‡]*){3,}.*$','',c[4]) if x>sum(t['sx'])/2 else re.sub(r'^.*(?:\d[\s.*†‡]*){3,}(?=[A-Za-z(])','',c[4])
        for _ in range(12):
            z=[(max(t['x0']-mid(s),mid(s)-t['x1'],0),mid(s),s) for s in S]; z=[v for v in z if v[0]<75]
            if not z: break
            d,x,s=min(z,key=lambda v:v[:2]); S=[o for o in S if o is not s]; ys=[q[1] for q in s]
            a,b=(x,t['x0']) if x<t['x0'] else (t['x1'],x)
            if d>19 and sum(a<(w[0]+w[1])/2<b and min(ys)<w[2]<max(ys) for w in words)>.3*len(s): continue      # another list of stations in between, and not the letters printed sideways in the column itself: No. 6, the Florida Sunbeam
            cells=[[-1,q[2][1],q[2][3],None,q[2][4].replace('∞','00'),q[2][5]] for q in X if abs(q[0]-x)<17 and t['y0']-2<=q[1]<=t['y1']+2]
            t['cols'].append(dict(side='L' if x<t['sx'][0] else 'R',x=(x-19.,x+19.),cells=sorted(cells,key=lambda c:c[1]),loose=True)); t['x0']=min(t['x0'],x-19); t['x1']=max(t['x1'],x+19)
        t['cols'].sort(key=lambda c:(c['side']=='R',c['x'][0]+c['x'][1]))
    return T
def boxed(m,B):
    """tables whose frame is given in by_box.py: the cells come from the scan as always"""
    C=[list(c) for c in m['cols']]; by=defaultdict(list); P=m['pitch']; out=[]
    for c in m['cells']: by[c[0]].append(c)
    C,by=splitfused(C,by,set()); wide=lambda k:C[k][1]-C[k][0]>=90
    for b in B:
        x0,y0,x1,y1=b['box']
        if b['way']=='down':
            a,z=b['sx']; K=[k for k in range(len(C)) if by[k] and x0<=(C[k][0]+C[k][1])/2<=x1 and not a<(C[k][0]+C[k][1])/2<z and not any(abs(C[k][0]-v)<5 for v in b['skip']) and min(C[k][3],y1)-max(C[k][2],y0)>16]; G=[]
            for k in sorted(K,key=lambda k:-len(by[k])):      # one printed column may have been cut into several boxes, or found twice
                g=next((g for g in G if abs((C[g[0]][0]+C[g[0]][1]-C[k][0]-C[k][1])/2)<12),None)
                g.append(k) if g else G.append([k])
            if b['names']: names=[[-1,y-P*.45,y+P*.45,None,t,1.] for y,t in b['names']]
            else:
                q=defaultdict(list)
                for x in sorted(m['text']):
                    y=(x[1]+x[3])/2
                    if y0<y<y1 and x[0]>a-8 and x[2]<z+8 and re.search('[A-Za-z]{2}',x[4]) and x[3]-x[1]<P*2: k=next((k for k in q if abs(k-y)<P*.4),y); q[k].append(x)
                names=[[-1,min(x[1] for x in v),max(x[3] for x in v),None,' '.join(x[4] for x in v),1.] for v in q.values()]
            cols=[]
            for g in G:
                cs=[]
                for k in g: cs+=[c for c in by[k] if y0<=(c[1]+c[2])/2<=y1 and all(abs(c[1]+c[2]-o[1]-o[2])>P for o in cs)]
                cols.append(dict(side='L' if C[g[0]][1]<=a+6 else 'R',x=(C[g[0]][0],C[g[0]][1]),cells=sorted(cs,key=lambda c:c[1])))
            out.append(dict(y0=y0,y1=y1,x0=min([a]+[c['x'][0] for c in cols]),x1=max([z]+[c['x'][1] for c in cols]),sx=(a,z),names=sorted(names,key=lambda c:c[1]),cols=sorted(cols,key=lambda c:(c['side']=='R',c['x'][0])),meta=b['meta'])); continue
        L=[]; near_=lambda x:min(b['names'],key=lambda n:abs(n[0]-x))[0]      # a line of print is one train: turn the table on its side
        for k in range(len(C)):
            x=(C[k][0]+C[k][1])/2
            if not x0<=x<=x1 or wide(k) and not any(abs(n[0]-x)<14 for n in b['names']): continue
            for c in by[k]:
                y=(c[1]+c[2])/2
                if y0<=y<=y1 and re.search(r'\d',c[4]) and abs(near_(x)-x)<26: L.append((y,near_(x),c))
        L.sort(key=lambda z:z[0]); rows=[]
        for y,x,c in L:
            if rows and y-rows[-1][0]<P*.62 and x not in rows[-1][1]: rows[-1][1][x]=c; rows[-1][0]+=(y-rows[-1][0])/len(rows[-1][1])
            else: rows.append([y,{x:c}])
        cols=[dict(side='R',x=(y-P/2,y+P/2),cells=[[c[0],x-5.,x+5.,*c[3:]] for x,c in sorted(d.items())]) for y,d in rows if len(d)>1]
        out.append(dict(y0=x0,y1=x1,x0=y0,x1=y1,sx=(-1e4*(len(out)+1),-1e4*(len(out)+1)),names=[[-1,x-5.,x+5.,None,t,1.] for x,t in b['names']],cols=cols,meta=b['meta'],across=True))
    return out
def headed(T,P):
    """rail pages: the trains back stand below the trains out, and the cut between the two tables can fall just under the line of train numbers of the lower one: the numbers go down to it"""
    mid=lambda c:(c[1]+c[2])/2; num=re.compile(r'\W{0,2}\d{1,4}(?:\W\d{1,4})?\W{0,2}')
    for a in T:
        for b in T:
            if a is b or abs(b['y0']-a['y1'])>1.2*P or min(a['x1'],b['x1'])-max(a['x0'],b['x0'])<.5*(b['x1']-b['x0']): continue
            low=max([mid(n) for n in a['names'] if len(re.sub('[^A-Za-z]','',n[4]))>2 and not re.search(r'[\[(]|(?i:arrive|leave|stations|^\W*arr?\W*$)',n[4]) and mid(n)<b['y0']-1.2*P] or [a['y0']]); M=[]
            for c in a['cols']:
                d=next((d for d in b['cols'] if abs(sum(c['x'])-sum(d['x']))<18),None)
                for x in c['cells'] if d else []:
                    q=x[6] if len(x)>6 else None
                    if mid(x)>max(low+.6*P,b['y0']-1.6*P) and num.fullmatch(x[4].strip()) and not any(re.search(r'\d\d',z[4]) and num.fullmatch(z[4].strip()) and mid(z)<b['y0']+1.1*P for z in d['cells']): M.append((c,d,x,not q or q['pm']>.4))
            if sum(v[3] for v in M)<max(2,.6*len(M)): continue
            for c,d,x,_ in M: c['cells']=[z for z in c['cells'] if z is not x]; d['cells']=sorted([x,*d['cells']],key=mid)
    return T
def tables(m):
    global BANDS
    if INFIX and not BANDS:      # read the page both ways and keep what hangs together better
        k=copy.deepcopy(m); a=strays(m,tables0(m)); BANDS=True
        try: b=strays(k,tables0(k))
        finally: BANDS=False
        T=b if worth(b,m['pitch'])>=worth(a,m['pitch']) else a
    else: T=[q for t in unlined(m,stacks(m,strays(m,tables0(m)))) for q in anew(m,t)]
    T=missed(m,T)
    if not INFIX: T=halfsided(m,holes(m,onward(m,T)))
    B=by_box.BOX.get(pathlib.Path(m['name']).stem)
    if B:
        hit=lambda t,b:min(t['x1'],b[2])-max(t['x0'],b[0])>.4*(t['x1']-t['x0']) and min(t['y1'],b[3])-max(t['y0'],b[1])>.4*(t['y1']-t['y0'])
        T=[t for t in T if not any(hit(t,b['box']) for b in B)]+boxed(m,B)
    if not INFIX and NET and m.get('net'):
        p=R/f"work/reader/pred/{pathlib.Path(m['name']).stem}_x.npz"
        if p.exists():
            import numpy as np
            z=np.load(p); D={tuple(k):v for k,v in zip(z['key'].tolist(),z['v'])}
            for t in T:
                for c in t['cols']:
                    for x in c['cells']:
                        if len(x)<7 and not isinstance(x,Middle):
                            v=D.get(boxkey(c,x))
                            if v is None: continue
                            was=list(x); judge(x,v.astype(np.float32))
                            if len(x)>6 and x[6]['p']<.6 and CLOCK.search(was[4]) and re.search(r'[AP]\W{0,2}M',was[4]): x[:]=was      # the box holds half of a time that stands over two columns: the page-wide reading has all of it
        between(m,T)
    return T if INFIX else headed(T,m['pitch'])
def gaps(m,T):
    """[(x0, x1, y)]: the stations of a table that lie between two boxes of a column of times"""
    P=m['pitch']; mid=lambda c:(c[1]+c[2])/2; out=[]
    for t in T:
        N=[mid(q) for q in t['names'] if len(re.findall('[A-Za-z]',q[4]))>2 and not TOWN.search(q[4])]
        for c in t['cols'] if not t.get('across') else []:
            Y=[mid(x) for x in c['cells']]
            if 24<c['x'][1]-c['x'][0]<96 and not c.get('fused') and sum(bool(CLOCK.search(x[4])) for x in c['cells'])>1: out+=[(*c['x'],y) for y in N if min(Y)-1.6*P<y<max(Y)+1.6*P and min(abs(y-v) for v in Y)>.33*P]
    return out
def between(m,T):
    """the times that readcells.py found there. One that a box beside it has as well is that box's"""
    p=R/f"work/reader/pred/{pathlib.Path(m['name']).stem}_b.npz"; P=m['pitch']; mid=lambda c:(c[1]+c[2])/2; plain=lambda s:re.sub(r'\D','',s.replace('I','1').replace('l','1').replace('O','0').replace('o','0'))
    if not p.exists(): return
    import numpy as np
    z=np.load(p); D={tuple(k):v for k,v in zip(z['key'].tolist(),z['v'])}
    for t in T:
        for c in t['cols']:
            for (x0,x1,y),v in D.items():
                if (x0,x1)!=(round(c['x'][0]),round(c['x'][1])) or not t['y0']-P<y<t['y1']+P: continue
                x=[-1,y-P*.45,y+P*.45,None,'?',.7]; judge(x,v.astype(np.float32)); d=plain(x[4])
                if len(x)<7 or x[6]['kind'] or x[6]['p']<.8 or not d or any(d in plain(o[4]) for o in c['cells'] if abs(mid(o)-y)<P*.8): continue
                c['cells']=sorted(c['cells']+[x],key=mid); m['between']=m.get('between',0)+1
def missed(m,T):
    """A column of times that no table took, though it stands among those of one and level with its stations: a mark in the print cut its box in two, or it is as wide as a column of names. The George Washington, No. 2, between No. 6 and No. 42. Below or above it, in the same place, may stand the rest of its box; and where two columns do,
    their trains run together on that part of the way, and it belongs to both."""
    P=m['pitch']; mid=lambda c:(c[1]+c[2])/2; by=defaultdict(list); word=lambda c:re.search(r'\w',str(c[4]))
    for c in m['cells']: by[c[0]].append(c)
    def clock(c):      # one time, whatever stands around it
        q=re.sub(r'(?i)[^a-z\d]|am|pm|sun|mon|tue|wed|thu|fri|sat','',str(c[4])).replace('I','1').replace('O','0').replace('l','1'); return bool(re.fullmatch(r'[a-zA-Z]?(1[0-2]|[1-9])[0-5]\d[a-z]?',q))
    for i,t in enumerate(T):
        cols=[dict(c) for c in t['cols']]; got=0; N=[mid(n) for n in t['names']]
        for k,l in sorted(by.items(),key=lambda e:m['cols'][e[0]][2] if 0<=e[0]<len(m['cols']) else 0):
            if not 0<=k<len(m['cols']): continue
            x0,x1,y0,y1=m['cols'][k][:4]; full=[c for c in l if word(c)]; own=[c for c in full if clock(c)]; wide=lambda a,b:min(x1,b)-max(x0,a)
            if not 26<x1-x0<260 or len(own)<5 or len(own)<.6*len(full) or len({re.sub(r'\D','',str(c[4])) for c in own})<.6*len(own) or not(t['x0']-14<=x0 and x1<=t['x1']+14) or min(y1,t['y1'])-max(y0,t['y0'])<.8*(y1-y0) or wide(*t['sx'])>8: continue
            here=[c for c in cols if wide(*c['x'])>.3*min(x1-x0,c['x'][1]-c['x'][0])]      # another column in its place, or only the stubs of its box
            if any(sum(y0<mid(o)<y1 for o in h['cells'])>.4*len(l) for h in here): continue      # its box has been read already, as the two trains that share it
            there=lambda l:sum(any(abs(mid(c)-mid(o))<P*.4 and word(o) for h in here for o in h['cells']) for c in l)
            if there(own)>.3*len(own) or sum(y0<mid(o)<y1 and bool(word(o)) for h in here for o in h['cells'])>.3*len(full) or sum(min(abs(mid(c)-y) for y in N)<P*.4 for c in own)<.8*len(own): continue
            n=lambda h:sum(clock(o) for o in h['cells']); big=[h for h in here if n(h)>2]; real=[h for h in here if n(h)>2 or n(h) and any(wide(*g['x'])>0 and min(g['x'][1],h['x'][1])<=max(g['x'][0],h['x'][0])+2 for g in big)]; stubs=[h for h in here if h not in real]; got+=1
            if any(h['x'][0]<x0-9 or h['x'][1]>x1+9 for h in here) or len(real)>2 or len(real)==2 and max(h['x'][1] for h in real)-min(h['x'][0] for h in real)<.9*(x1-x0): continue      # the boxes do not stand in line
            add=lambda g,l:sorted(g+[c for c in l if not any(abs(mid(c)-mid(o))<P*.4 and word(o) for o in g)],key=lambda c:c[1]); rest=[o for h in stubs for o in h['cells']]
            if real:
                for h in real: h['cells']=add(h['cells'],l+(rest if len(real)<2 else []))
                if len(real)<2: real[0]['x']=(min(x0,real[0]['x'][0]),max(x1,real[0]['x'][1]))
            else: cols.append(dict(side='L' if x1<=t['sx'][0]+8 else 'R',x=(x0,x1),cells=add(list(l),rest)))
            cols=[c for c in cols if not any(c is h for h in stubs)]
        if got: T[i]=dict(t,cols=sorted(cols,key=lambda c:c['x'][0]))
    return T
def onward(m,T):
    """rail pages: a table whose last columns nobody took. The ruled boxes go on beside it, one touching the other, and their times are level with its lines; but one of them is empty, or a note is printed down it, or its rule is doubled, and the chain of
    boxes broke there: the Dixieland and the Southland of the Florida East Coast, Nos. 22, 376 and 94 of the Richmond, Fredericksburg & Potomac. Where the boxes end as well, the page-wide text goes on (stacks)"""
    P=m['pitch']; C=m['cols']; mid=lambda c:(c[1]+c[2])/2; by=defaultdict(list); wide=lambda a,b:min(a[1],b[1])-max(a[0],b[0])
    for c in m['cells']: by[c[0]].append(c)
    timed=lambda c:bool(CLOCK.search(c[4])) and len(c[4])<14
    for t in sorted(T,key=lambda t:-(t['y1']-t['y0'])*len(t['cols'])):
        if t.get('across') or len(t['names'])<4: continue
        rows=sorted([mid(n) for n in t['names']]+[mid(x) for c in t['cols'] for x in c['cells'] if timed(x)]); more=0; level=lambda y:min(abs(y-v) for v in rows)<P*.36
        for side in (1,0):
            edge=t['x1'] if side else t['x0']; pending=[]
            for _ in range(40):
                K=[]
                for k,w in enumerate(C):
                    if not(26<w[1]-w[0]<112 and -9<((w[0]-edge) if side else (edge-w[1]))<22) or min(w[3],t['y1'])-max(w[2],t['y0'])<.7*min(w[3]-w[2],t['y1']-t['y0']): continue
                    cells=[c for c in by[k] if t['y0']-2<=mid(c)<=t['y1']+2]
                    if any(q is not t and any(wide(q_['x'],w)>.5*min(w[1]-w[0],q_['x'][1]-q_['x'][0]) for q_ in q['cols']+[dict(x=q['sx'])]) and min(w[3],t['y1'],q['y1'])-max(w[2],t['y0'],q['y0'])>P for q in T): continue
                    K.append((len(cells),k,cells))
                if not K: break
                n,k,cells=max(K,key=lambda e:e[0]); w=C[k]; own=[c for c in cells if timed(c)]; letters=sum(len(re.findall('[A-Za-z]',c[4]))>=4 for c in cells); edge=w[1] if side else w[0]
                if letters>max(3,.3*len(cells)) and letters>len(own): break      # a list of stations: another table
                if len(own)<2 or len(own)<sum(bool(re.fullmatch(r'\D{0,2}\d{1,4}(\.\d{1,2})?\D{0,2}',c[4])) and not timed(c) for c in cells): pending.append(k); continue      # empty, or miles and heights: 9.57, 1251
                if sum(level(mid(c)) for c in own)<.8*len(own): break
                t['cols'].append(dict(side='R' if (w[0]+w[1])/2>sum(t['sx'])/2 else 'L',x=(w[0],w[1]),cells=sorted(cells,key=lambda c:c[1]))); more+=1
                if side: t['x1']=max(t['x1'],w[1])
                else: t['x0']=min(t['x0'],w[0])
        if more: t['cols'].sort(key=lambda c:(c['side']=='R',c['x'][0]+c['x'][1])); t['cols']=halve(t['cols'],m.get('centre',{})) if NET else t['cols']; stacks(m,[t]+[q for q in T if q is not t]); m['onward']=m.get('onward',0)+more
    return T
TOWN=re.compile(r'(?i)leave|arrive|stations|\btime\b|(18|19)\d\d')
CLOCK=re.compile(r'(?:^|[^\d.])((?:1[0-2]|[1-9])\W{0,2}[0-5]\d)\W*(?:[AP]\W{0,2}M\W*|[»”"„]\W*)?$',re.I)
def holes(m,T):
    """rail pages: the box of a column is broken, and a few lines between its two pieces were never cut out: 4 00, then nothing, then 3 04. The page-wide reading has them"""
    mid=lambda c:(c[1]+c[2])/2; X=[(x,(x[1]+x[3])/2) for x in m['text'] if x[2]-x[0]<80 and CLOCK.search(x[4]) and len(x[4])<10]
    for t in T:
        N=[mid(n) for n in t['names']]
        for c in t['cols']:
            Y=sorted(mid(z) for z in c['cells'])
            if c.get('fused') or len(Y)<5: continue
            L=[x for x,y in X if c['x'][0]-5<x[0] and x[2]<c['x'][1]+6 and Y[0]<y<Y[-1] and min(abs(y-v) for v in Y)>9 and min(abs(y-v) for v in N)<5]
            if L: c['cells']=sorted(c['cells']+[[-1,x[1],x[3],None,x[4],x[5]] for x in L],key=lambda z:z[1]); m['holes']=m.get('holes',0)+len(L)
    return T
def halfsided(m,T):
    """rail pages: a table that has its trains on one side only. The times of the other side are there in the print, level with its towns, but no table took them: their column goes on far above and below it (Streator and Pekin), or was read in one with a note beside it ('Thursday+615'), or not ruled at all"""
    P=m['pitch']; mid=lambda c:(c[1]+c[2])/2; C=m['cols']; own={id(x):i for i,t in enumerate(T) for c in t['cols'] for x in c['cells']}
    for i,t in enumerate(T):
        N=[mid(n) for n in t['names'] if len(re.findall('[A-Za-z]',n[4]))>2 and not TOWN.search(n[4])]
        if t.get('across') or not 2<=len(N)<=40: continue
        rows=lambda l:len({min(N,key=lambda y:abs(y-v)) for v in l if min(abs(y-v) for y in N)<P*.4}); has={s:rows([mid(x) for c in t['cols'] if c['side']==s for x in c['cells'] if CLOCK.search(x[4])]) for s in 'LR'}
        for s,o in ('LR','RL'):
            if has[s]>.3*len(N) or has[o]<.6*len(N): continue
            a,b=(t['sx'][0]-170,t['sx'][0]+4) if s=='L' else (t['sx'][1]-4,t['sx'][1]+170); L=[]
            for x0,x1,y,z,k in [(max(C[c[0]][0],C[c[0]][1]-66),C[c[0]][1],mid(c),c[4],own.get(id(c),i)) for c in m['cells'] if 0<=c[0]<len(C) and C[c[0]][1]-C[c[0]][0]<270]+[(x[0] if x[2]-x[0]<80 else x[2]-66,x[2]+3,(x[1]+x[3])/2,x[4],i) for x in m['text']]:
                v=CLOCK.search(z); row=min(N,key=lambda q:abs(q-y))
                if v and k==i and a<x1-30 and x0+8<b and x1<=max(b,t['sx'][0]+4) and abs(row-y)<P*.4 and not re.search(r'[.…·]{3}',z[:v.start(1)]) and not any(q is not t and q['y0']<y<q['y1'] and any(o['x'][0]<(x0+x1)/2<o['x'][1] and sum(bool(CLOCK.search(e[4])) for e in o['cells'])>2 for o in q['cols']) for q in T): L.append((x0,x1,y,row,re.search(r'\W{0,2}(?:(?<![A-Za-z])[a-z])?\W?$',z[:v.start(1)])[0]+z[v.start(1):]))
            best=max(([q for q in L if abs(q[1]-e)<9] for e in {q[1] for q in L}),key=lambda l:len({q[3] for q in l}),default=[]); n=len({q[3] for q in best})
            if n<2 or n<.6*len(N) or n<=has[s]: continue
            x=(median([q[0] for q in best]),max(q[1] for q in best)); cells=[]
            for y in sorted({q[3] for q in best}): q=max((q for q in best if q[3]==y),key=lambda q:len(q[4])); cells.append([-1,q[2]-P*.45,q[2]+P*.45,None,q[4],.7])
            t=T[i]=dict(t,cols=sorted([c for c in t['cols'] if min(c['x'][1],x[1])-max(c['x'][0],x[0])<.4*(c['x'][1]-c['x'][0])]+[dict(side=s,x=x,cells=cells,fused=True)],key=lambda c:(c['side']=='R',c['x'][0]+c['x'][1]))); t['x0']=min(t['x0'],x[0]); t['x1']=max(t['x1'],x[1]); m['halfsided']=m.get('halfsided',0)+1
    return T
def anew(m,t):
    """a column may hold several tables, one under the other. Where STATIONS stands once more, level with a row of train numbers, the next one begins: Chestnut Hill to Philadelphia below the
    trains out to it. Left together, the trains back had the numbers of those above"""
    P=m['pitch']; mid=lambda c:(c[1]+c[2])/2; N=sorted(t['names'],key=mid); out=[]
    for k,n in enumerate(N):
        if k<4 or len(N)-k<4 or not re.fullmatch(r'\W*[1lI|]?\W*STATI[O0]NS\W*',n[4].replace(' ','')): continue
        y=mid(n); row=[c for o in t['cols'] for c in o['cells'] if abs(mid(c)-y)<P*.6 and re.search(r'\w',str(c[4]))]; nos=[re.sub(r'\W','',str(c[4])) for c in row]
        if len(row)<3 or sum(bool(re.fullmatch(r'\d{1,4}',v)) for v in nos)<.7*len(row): continue
        cut=y-P*.55; part=lambda f:dict(t,names=[c for c in t['names'] if f(mid(c))],cols=[dict(o,cells=[c for c in o['cells'] if f(mid(c))]) for o in t['cols']])
        a,b=part(lambda v:v<cut),part(lambda v:v>=cut); a['y1']=b['y0']=cut
        for q in(a,b): q['cols']=[o for o in q['cols'] if o['cells']]
        return [a]+anew(m,b)
    return [t]
def boxkey(c,x): return (round(c['x'][0]),round(c['x'][1]),round((x[1]+x[2])/2))
def tables0(m):
    """tables of a page; rail pages get a second look for blocks of times that touch no ruled station column"""
    T=tables1(m)
    if m.get('synth'): return T
    m['synth']=True; C=m['cols']; n0=len(C); P=m['pitch']; used={id(x) for t in T for c in t['cols'] for x in c['cells']}; box=[(c['x'][0],c['x'][1],t['y0'],t['y1']) for t in T for c in t['cols']]
    left=defaultdict(int)
    for c in m['cells']:
        w=C[c[0]]; xm,ym=(w[0]+w[1])/2,(c[1]+c[2])/2
        if w[1]-w[0]<90 and id(c) not in used and (c[6]['kind']==0 and c[6]['p']>.7 if len(c)>6 else bool(times(c[4]))) and not any(a<xm<b and y0<ym<y1 for a,b,y0,y1 in box): left[c[0]]+=1
    L=[k for k,v in left.items() if v>=3]; new=[]; names=[x for x in m['text'] if len(re.findall('[A-Za-z]',x[4]))>=3 and x[5]>.5]
    for side in(0,1):      # names printed left (or right) of the outermost column, with no rule beyond them
        for k in L:
            y0,y1=C[k][2:4]; j=k
            for _ in range(40):      # step over the mileage column and any other narrow ones on the way
                z=[i for i,o in enumerate(C[:n0]) if o[1]-o[0]<90 and near(o[1-side],C[j][side]) and min(o[3],y1)-max(o[2],y0)>.7*(y1-y0)]
                if not z: break
                j=min(z,key=lambda i:abs(C[i][1-side]-C[j][side]))
            x=C[j][side]
            if any(near(o[1-side],x) and o[1]-o[0]>=90 and min(o[3],y1)-max(o[2],y0)>.6*(y1-y0) for o in C[:n0]): continue
            Q=[q for q in names if y0-3<(q[1]+q[3])/2<y1+3 and (x-360<q[0]<x-60 and q[2]<x+9 if side==0 else x-9<q[0]<x+75 and q[2]<x+330)]
            ty=[(c[1]+c[2])/2 for c in m['cells'] if c[0]==k and (c[6]['kind']==0 if len(c)>6 else bool(times(c[4])))]      # the time reader has only seen the rail guide
            if not ty or median([min([abs(v-(q[1]+q[3])/2) for q in Q] or [99]) for v in ty])>P*.33: continue      # prose, not names in line with the times
            if len(Q)<4 or len(Q)*P<.3*(y1-y0) or any(near(o[1-side],x,6) and min(o[3],y1)-max(o[2],y0)>.5*(y1-y0) for o,_ in new): continue
            new.append(([min(q[0] for q in Q)-3,x,y0,y1] if side==0 else [x,max(q[2] for q in Q)+3,y0,y1],Q))
    nc=defaultdict(int)
    for c in m['cells']: nc[c[0]]+=bool(re.search(r'\d',c[4])) and len(re.findall('[A-Za-z]',c[4]))<3
    clash=lambda o:any(nc[k]>2 and o[0]+4<(c[0]+c[1])/2<o[1]-4 and min(c[3],o[3])-max(c[2],o[2])>.3*(o[3]-o[2]) for k,c in enumerate(C[:n0]))
    new=[(o,Q) for o,Q in new if 90<=o[1]-o[0]<=420 and not clash(o)]
    if not new: return T
    for o,Q in new:
        C.append(o); m['cells']+=[[len(C)-1,q[1],q[3],None,q[4],q[5]] for q in sorted(Q,key=lambda q:q[1])]
    T2=tables1(m)
    return T2 if not INFIX or worth(T2,P)>1.02*worth(T,P) else T      # bus pages: only where it gives more stops that hang together
def worth(T,P):
    "stops that fit into trips, less what had to be bent to make them fit"
    n=0
    for t in copy.deepcopy(T):
        for tr in build(t,P)[1]: n+=sum(len(q['seq'])-q['sol'][1]*.5 for q in tr['sec'] if q['sol'] and len(q['seq'])>1)
    return n
TNUM=re.compile(r'\W*\d{2,4}\s?[A-Z]?\W*')
def stack(C,by,ph,P,m):
    """bus guide: brackets, doubled rules and Lv/Ar strips chop the station column into boxes one above the other, of slightly different widths, while the
    columns of times beside it run straight through. Joins the boxes, so that the table is one table and a trip is read from top to bottom."""
    al=lambda s:len(re.findall('[A-Za-z]',s))>=4; tm=lambda k:sum(bool(times(x[4])) and not al(x[4]) for x in by[k]); whole=set(); n0=len(C)
    W=sorted((k for k in range(n0) if k not in ph and C[k][1]-C[k][0]>=90 and by[k] and sum(al(x[4]) for x in by[k])>=.35*len(by[k])),key=lambda k:C[k][2]); Z=[k for k in range(n0) if k not in ph and k not in W and 26<C[k][1]-C[k][0]<130 and tm(k)>=2]
    ovx=lambda a,b:min(C[a][1],C[b][1])-max(C[a][0],C[b][0]); used=set()
    def runs(a,b):      # do the times beside them carry on past the joint?
        y=(C[a][3]+C[b][2])/2; q=min((a,b),key=lambda k:C[k][1]-C[k][0]); l,r=C[q][:2]; on=off=0
        if max(C[a][1]-C[a][0],C[b][1]-C[b][0])>1.75*(r-l): return False      # a note or a heading right across the table
        for k in Z:
            if C[k][1]-C[k][0]>=90 or not(l-240<C[k][0] and C[k][1]<r+240) or C[k][3]<y-40 or C[k][2]>y+40: continue
            if C[k][2]<y-30 and C[k][3]>y+30: on+=1
            elif abs(C[k][2]-y)<14 or abs(C[k][3]-y)<14: off+=1
        return on>=2 and on>=off
    for a in W:
        if a in used: continue
        G=[a]
        while True:
            e=G[-1]; N=[b for b in W if b not in used and b not in G and -18<C[b][2]-C[e][3]<16 and ovx(e,b)>.7*min(C[e][1]-C[e][0],C[b][1]-C[b][0])]
            if not N: break
            b=max(N,key=lambda b:ovx(e,b))
            if any(TNUM.fullmatch(x[4]) and len(re.sub(r'\D','',x[4]))>1 for x in by[b][:2]) or not runs(e,b): break
            G.append(b)
        if len(G)<2: continue
        used|=set(G); y0,y1=C[G[0]][2],C[G[-1]][3]
        edge=lambda g,sd:[C[g][sd]] if any(near(C[k][1-sd],C[g][sd]) and min(C[k][3],C[g][3])-max(C[k][2],C[g][2])>.4*min(C[g][3]-C[g][2],C[k][3]-C[k][2]) for k in Z) else []
        r=[v for g in G for v in edge(g,1)]; l=[v for g in G for v in edge(g,0)]; R_=min(r) if r else max(C[g][1] for g in G); L=max(l) if l else min(C[g][0] for g in G)
        if not 90<=R_-L<=460: continue
        got=[]; extra=[]; strips=[k for k in range(n0) if k not in G and L-6<C[k][0] and C[k][1]<R_+6 and C[k][2]>y0-8 and C[k][3]<y1+8]
        for g in G:
            if C[g][0]>=L-8 and C[g][1]<=R_+8: got+=[x[:4]+[x[4],x[5]] for x in by[g]]; continue
            Q=[]      # wider than the station column: a rule is missing and times stand in the same box. The page-wide text pass has them apart
            for x in m['text']:
                y=(x[1]+x[3])/2; c=(x[0]+x[2])/2
                if not C[g][2]<y<C[g][3] or not C[g][0]<c<C[g][1]: continue
                if L-4<c<R_+4 and al(x[4]): Q.append(x)
                elif not L<c<R_ and times(x[4]) and not al(x[4]):
                    k=next((k for k in Z if C[k][0]-3<c<C[k][1]+3 and C[k][1]-C[k][0]<90 and C[k][2]>y0-60 and C[k][3]<y1+60),None)
                    if k is not None: extra.append((round(C[k][0]),round(C[k][1]),g,[x[1],x[3],None,x[4],x[5]]))
            for x in by[g]:
                y=(x[1]+x[2])/2; q=[z for z in Q if abs((z[1]+z[3])/2-y)<P*.5]; t=' '.join(z[4] for z in sorted(q)) if q else x[4]
                t=re.sub(r'^\W*\d[\d\s]{1,}\W*(?=[A-Za-z*])','',t); t=re.sub(r'(?<=[A-Za-z.)\-])\s*\d[\d\s]{1,}\W*$','',t); got.append(x[:4]+[t,x[5]])
        for k in strips:      # the Lv / Ar strip beside the names
            for x in by[k]:
                q=re.fullmatch(r'\W*(lv|ar|ly|iv)\W*',x[4],re.I); y=(x[1]+x[2])/2; o=min(got,key=lambda z:abs((z[1]+z[2])/2-y)) if got else None
                if q and o and abs((o[1]+o[2])/2-y)<P*.5 and not re.search(r'(Lv|Ar)\W*$',o[4]): o[4]+=' Ar' if q[1].lower()=='ar' else ' Lv'
            ph.add(k); by[k]=[]
        for g in G: ph.add(g); by[g]=[]
        C.append([L,R_,y0,y1]); by[len(C)-1]=sorted(got,key=lambda x:x[1]); whole.add(len(C)-1)
        for v in sorted({e[:3] for e in extra}): C.append([v[0],v[1],C[v[2]][2],C[v[2]][3]]); by[len(C)-1]=[[-1]+e[3] for e in extra if e[:3]==v]
    # the heading with AM and PM stands beside an empty box above the names: the station column begins where its times do
    for g in [k for k in W if k not in used]+sorted(whole):
        t=sorted(C[k][2] for k in Z if by[k] and any(AP.match(x[4]) for x in by[k][:5]) and C[k][2]<C[g][2]+20 and C[k][3]>C[g][2]+30 and C[g][0]-170<C[k][0] and C[k][1]<C[g][1]+170 and not C[g][0]+20<(C[k][0]+C[k][1])/2<C[g][1]-20)
        if len(t)<2: continue
        t0=t[len(t)//2]
        if 8<C[g][2]-t0<110 and not any(ovx(g,k)>60 and C[k][2]<C[g][2]-6 and C[k][3]>t0+6 and by[k] and sum(al(x[4]) for x in by[k])>=2 for k in range(len(C)) if k!=g and C[k][1]-C[k][0]>=90): C[g][2]=t0
    return whole
BANDS=False      # bus pages: follow the columns band by band, as on rail pages
def stretch(m,C,by):
    """The rule beside the names is broken, and their box ends at Amawalk, while the times go on to Brewster, and so do the names: the box of a column of names reaches as far as those of the times beside it, where nothing else is boxed there and three lines of names or more stand level with times."""
    mid=lambda c:(c[1]+c[2])/2; C=[list(c) for c in C]; got=0
    for s,c in enumerate(C):
        if c[1]-c[0]<90 or sum(bool(re.search(r'[A-Za-z]{4}',x[4])) for x in by[s])<4: continue
        T=[k for k,d in enumerate(C) if d[1]-d[0]<90 and (near(d[0],c[1]) or near(d[1],c[0])) and min(c[3],d[3])-max(c[2],d[2])>60]
        far=[k for k,d in enumerate(C) if d[1]-d[0]<90 and min(c[3],d[3])-max(c[2],d[2])>60 and by[k]]
        if not T: continue
        for e in(3,2):
            sg=1 if e==3 else -1; v=(max if e==3 else min)(C[k][e] for k in T); a,b=sorted((c[e],v))
            if (v-c[e])*sg<24 or sum(near(C[k][e],v,8) for k in far)<3: continue
            if any(k!=s and min(d[1],c[1])-max(d[0],c[0])>.2*(c[1]-c[0]) and min(d[3],b)-max(d[2],a)>12 and by[k] for k,d in enumerate(C)): continue
            N=[x for x in m['text'] if c[0]-4<(x[0]+x[2])/2<c[1]+4 and x[0]>c[0]-12 and x[2]<c[1]+40 and a<(x[1]+x[3])/2<b and re.search(r'[A-Za-z]{4}',x[4])]
            level=sum(any(abs(mid(z)-(x[1]+x[3])/2)<6 and times(z[4]) for k in far for z in by[k]) for x in N)
            if len(N)>=3 and level>=3 and level>=.5*len(N): c[e]=v; got+=1
    m['stretched']=got; return C
HALF=re.compile(r'\W*\d{1,2}\W*(?:[AP]\W{0,2}M|[»”"„])',re.I)
def uncut(m,C,by):
    """The ones of 11 45, 11 43 and 11 37 stand under each other and look like a rule, which cuts the column in two: '45 »', '43 »'. The whole of it was mostly read too, as a wider column; or else it is put together from the two pieces, and readcells.py reads it again"""
    mid=lambda c:(c[1]+c[2])/2; n0=len(C); lies=lambda k,b:min(C[k][3],C[b][3])-max(C[k][2],C[b][2])>.6*(C[b][3]-C[b][2])
    for b in range(n0):
        if not 40<C[b][1]-C[b][0]<90: continue
        L=[c for c in by[b] if HALF.match(c[4]) or CLOCK.search(c[4])]; two=[c for c in L if HALF.match(c[4])]
        if len(two)<3 or len(two)<.6*len(L): continue
        full=lambda k:sum(bool(CLOCK.search(c[4])) and any(abs(mid(c)-mid(z))<7 for z in two) for c in by[k])>=max(3,.5*len(two)); over=[k for k in range(n0) if k!=b and C[k][0]<C[b][0]-2 and C[k][1]>C[b][1]-24 and C[k][1]-C[k][0]<150 and lies(k,b)]
        if any(full(k) for k in over): by[b]=[]; continue
        bits=[k for k in range(n0) if abs(C[k][1]-C[b][0])<4 and C[k][1]-C[k][0]<34 and lies(k,b)]; edge=[v for k in range(n0) if k!=b and lies(k,b) for v in C[k][:2] if 10<C[b][0]-v<48]
        x0=min(C[k][0] for k in bits) if bits else max(edge,default=C[b][0]-32); l=[]
        for c in by[b]: l.append([len(C),*c[1:4],next((z[4].strip()+c[4].strip() for k in bits for z in by[k] if abs(mid(z)-mid(c))<7),'?') if HALF.match(c[4]) else c[4],c[5]])
        C.append([x0,*C[b][1:]]); by[len(C)-1]=l; m['uncut']=m.get('uncut',0)+1
        for k in bits+[b]: by[k]=[]
    return C
def beside(C,reach):
    """Two tables side by side: a column between their two lists of towns is ruled as far down the page as the list it belongs to (Minneapolis to Houston, 1594, beside Little Rock to Los Angeles, 1000), and stands in that table only: {list: the columns that are not its own}.
    Where both lists are as long, they could be one table with its towns printed twice"""
    out=defaultdict(set); far=lambda k,s:abs(C[k][2]-C[s][2])+abs(C[k][3]-C[s][3])
    for k in {k for v in reach.values() for k in v}:
        S=[s for s,v in reach.items() if k in v]; b=min(S,key=lambda s:far(k,s))
        if far(k,b)<25 and C[k][1]-C[k][0]<90:      # a wider one holds the space between the tables as well, and the times can be those of either: again() of finalize.py sees which
            for s in S:
                if far(k,s)>60 and (C[s][0]<C[k][0])!=(C[b][0]<C[k][0]): out[s].add(k)
    return out
def tables1(m):
    C=m['cols']; P=m['pitch']; by=defaultdict(list)
    for c in m['cells']: by[c[0]].append(c)
    if not INFIX: C=uncut(m,stretch(m,C,by),by)
    # double divider lines between tables: a column that starts/ends on the FAR line of the pair is a phantom; the pair is a barrier
    ph=set()
    for a in range(len(C)):
        for b in range(len(C)):
            if a!=b and min(C[a][3],C[b][3])-max(C[a][2],C[b][2])>16 and (INFIX or len(by[b])>=.4*len(by[a])*min(1,(C[b][3]-C[b][2])/(C[a][3]-C[a][2])) and by[b]):
                v=b if C[b][3]-C[b][2]<.6*(C[a][3]-C[a][2]) and (not INFIX or len(by[a])>1.5*len(by[b])) else a      # a short stub never outranks the full column
                if abs(C[a][1]-C[b][1])<1.6 and 2.4<C[b][0]-C[a][0]<17: ph.add(v)
                if abs(C[a][0]-C[b][0])<1.6 and 2.4<C[a][1]-C[b][1]<17: ph.add(v)
    for k in ph: by[k]=[]
    C,by=splitfused(C,by,ph)
    whole=set() if not INFIX else stack(C,by,ph,P,m)
    if not INFIX: unite(C,by,ph,P); whole=rejoin(C,by,ph,P) if int(re.search(r'\d+',str(m['name']))[0])>=80 else set()      # not the airlines' pages, which have no braces
    def stationlike(k):
        n=[c[4] for c in by[k] if not BLANK.match(c[4])]; a=[x for x in n if len(re.findall(r'[A-Za-z]',x))>=4]; t=[x for x in n if times(x) and len(re.findall(r'[A-Za-z]',x))<3]
        return bool(n) and len(a)>=.5*len(n) and len(t)<.35*len(n)
    wide=[k for k,c in enumerate(C) if c[1]-c[0]>=90 and by[k]]; wid=[k for k in wide if stationlike(k)]
    if not INFIX:
        def prose(k):      # no leader dots at all and out of step with the columns beside it
            yt=[(x[1]+x[2])/2 for j,c in enumerate(C) if c[1]-c[0]<90 and (near(c[0],C[k][1],9) or near(c[1],C[k][0],9)) and min(c[3],C[k][3])-max(c[2],C[k][2])>16 for x in by[j] if C[k][2]<x[1]<C[k][3] and times(x[4])]
            return len(yt)>4 and len(by[k])>4 and notstation(by[k],yt,P)
        wid=[k for k in wid if not prose(k)]
    nar=[k for k,c in enumerate(C) if k not in ph and c[1]-c[0]<90 or (k in wide and not stationlike(k) and c[1]-c[0]<150)]
    ov=lambda a,b:min(C[a][3],C[b][3])-max(C[a][2],C[b][2])
    def chain(x,y0,y1,side,top,bot):
        if INFIX and not BANDS: return chain1(x,y0,y1,side,top,bot)
        # follow the ruled columns outward; where the page is printed in bands with different rulings each band is followed on its own
        front=[(x,y0,y1)]; seen={}; got=[]      # seen: the heights at which a column has been passed. One reached low down is passed again higher up
        def new(k,a,b):
            a,b=max(a,C[k][2]-6),min(b,C[k][3]+6); return b-a>16 and not any(u-8<=a and b<=v+8 for u,v in seen.get(k,()))
        while front:
            x,a,b=front.pop(0); e=1 if side<0 else 0
            tol=[k for k in nar if near(C[k][e],x) and min(C[k][3],b)-max(C[k][2],a)>16 and new(k,a,b)]
            if not tol and claimed is not None:      # a thick or doubled rule: step across it unless what lies beyond belongs to another table
                tol=[k for k in nar if new(k,a,b) and k not in claimed and -9<(C[k][e]-x)*side<16 and min(C[k][3],b)-max(C[k][2],a)>16]
                if tol: q=min(tol,key=lambda k:abs(C[k][e]-x)); tol=[k for k in tol if near(C[k][e],C[q][e])]
            for k in tol:
                if min(C[k][3],b)-max(C[k][2],a)<=16 or not(C[k][2]>top-45 or C[k][3]<bot+45): continue
                if k not in seen: got.append(k)
                seen.setdefault(k,[]).append((max(a,C[k][2]-6),min(b,C[k][3]+6))); front.append((C[k][0 if side<0 else 1],max(a,C[k][2]-6),min(b,C[k][3]+6)))
        G=[]
        for k in sorted(got,key=lambda k:(C[k][2])):
            for g in G:
                if near(C[g[0]][0],C[k][0],7) and near(C[g[0]][1],C[k][1],7) and all(ov(k,j)<12 for j in g): g.append(k); break
            else: G.append([k])
        return sorted(G,key=lambda g:(round(C[g[0]][0]),C[g[0]][2]))
    def chain1(x,y0,y1,side,top,bot):
        got=[]
        for _ in range(60):
            N=[k for k in nar if near(C[k][1 if side<0 else 0],x) and min(C[k][3],y1)-max(C[k][2],y0)>16 and (C[k][2]>top-45 or C[k][3]<bot+45)]
            if not N: break
            w=max(N,key=lambda k:min(C[k][3],y1)-max(C[k][2],y0)); x=C[w][0 if side<0 else 1]
            got.append([k for k in N if near(C[k][0 if side<0 else 1],x,7)])
        return got[::-1] if side<0 else got
    claimed=None
    if not INFIX:
        z={s:{k for sd,x in((-1,C[s][0]),(1,C[s][1])) for g in chain(x,C[s][2],C[s][3],sd,C[s][2],C[s][3]) for k in g} for s in wid}
        claimed=set().union(*z.values())
    def made(other):
        out=[]
        for s in sorted(wid,key=lambda k:(C[k][2],C[k][0])):
            # y-extents of the time columns touching this station column
            T=sorted({(round(C[k][2]),round(C[k][3])) for k in nar if (near(C[k][1],C[s][0]) or near(C[k][0],C[s][1])) and ov(k,s)>24}); ext=[]
            for a,b in T:
                for e in ext:
                    if min(b,e[1])-max(a,e[0])>.5*min(b-a,e[1]-e[0]) or 0<=a-e[1]<14 and False: e[0]=min(e[0],a); e[1]=max(e[1],b); break
                else: ext.append([a,b])
            if s in whole: ext=[[C[s][2],C[s][3]]]
            cut=sorted((x[1]+x[3])/2 for x in m['text'] if TITLE.match(x[4]) and x[0]<C[s][1] and x[2]>C[s][0])+[c[1]-2 for c in by[s] if re.match(r'(?i)^\W*stat[il1]on[s5]?\W*$',c[4]) or DATEROW.match(c[4])] if not INFIX else [c[1]-3 for c in by[s] if re.fullmatch(r'\W*\d{2,4}\s?[A-Z]?\W*',c[4]) and sum(bool(re.search(r'[A-Za-z]{4}',d[4])) for d in by[s] if d[1]<c[1]-20)>=2]; e2=[]
            for y0,y1 in ext:      # a "Table 107a" title inside the block starts a new table
                for v in sorted(cut):
                    if y0+30<v<y1-30: e2.append((y0,v-4)); y0=v+4
                e2.append((y0,y1))
            for y0,y1 in e2:
                y0,y1=max(y0-4,C[s][2]-4),min(y1+4,C[s][3]+4)
                names=[c for c in by[s] if y0<=(c[1]+c[2])/2<=y1]
                tp=min(C[s][2],min(e[0] for e in ext)); bt=max(C[s][3],max(e[1] for e in ext)); L,Q=([g for h in chain(C[s][e],y0,y1,sd,tp,bt) if (g:=[k for k in h if k not in other.get(s,())])] for e,sd in((0,-1),(1,1)))
                if not INFIX: names=fill(m,names,C[s],y0,y1)
                if len(names)<2 or is_legend(names) or not(L or Q): continue
                cols=[('L',g) for g in L]+[('R',g) for g in Q]; t=[]
                for side,g in cols:
                    cs=[c for k in g for c in by[k] if y0<=(c[1]+c[2])/2<=y1]; cs.sort(key=lambda c:c[1]); t.append(dict(side=side,x=(C[g[0]][0],C[g[0]][1]),cells=cs))
                t=stray(m,C,t,C[s],y0,y1); t=(halve(t,m.get('centre',{})) if not INFIX and NET else unfuse(t)); Z=[x for c in t for x in c['cells'] if times(x[4])]
                late=len(Z)<4
                if late: Z=[x for c in t for x in c['cells'] if times(INL.sub('',x[4]))]      # '8 40 AM': a table that says so after every time, as those of the through trains do
                if len(Z)<4: continue
                if not INFIX:      # a note box is not a station column: its lines do not sit level with the times
                    yt=[(x[1]+x[2])/2 for x in Z]
                    if notstation(names,yt,P): continue      # maps, notes, pictures
                out.append(dict(y0=y0,y1=y1,x0=min([C[s][0]]+[c['x'][0] for c in t]),x1=max([C[s][1]]+[c['x'][1] for c in t]),sx=(C[s][0],C[s][1]),names=names,cols=t,late=late))
        return out
    out=made({}); other=beside(C,{s:v for s,v in z.items() if any(t['sx']==(C[s][0],C[s][1]) for t in out)}) if not INFIX else {}
    if other: out=made(other)
    # overlapping duplicates (nested rules): keep the one with more columns
    out.sort(key=lambda t:-len(t['cols'])*(t['y1']-t['y0'])); keep=[]
    for t in out:
        c=((t['sx'][0]+t['sx'][1])/2,(t['y0']+t['y1'])/2)
        if not any(k['sx'][0]<c[0]<k['sx'][1] and k['y0']<c[1]<k['y1'] for k in keep): keep.append(t)
    if INFIX: keep=apart(keep,P)
    return sorted(keep,key=lambda t:(t['y0'],t['x0']))
def apart(T,P):
    """bus guide: two tables side by side with only a thin line between them, and each is followed right across into the other. A time belongs to the table
    whose station names it stands level with: finds the line where the one ends and the other begins, and gives every column to one side only."""
    mid=lambda c:(c[1]+c[2])/2; same=lambda c,d:abs(c['x'][0]-d['x'][0])<8 and abs(c['x'][1]-d['x'][1])<8; al=lambda n:re.sub('[^a-z]','',n[4].lower())
    for a in T:
        for b in T:
            if a is b or a['sx'][1]>b['sx'][0]+4: continue
            y0,y1=max(a['y0'],b['y0']),min(a['y1'],b['y1'])
            if y1-y0<20: continue
            X=sorted(((c,d) for c in a['cols'] for d in b['cols'] if same(c,d) and a['sx'][1]-8<c['x'][0] and c['x'][1]<b['sx'][0]+8),key=lambda q:q[0]['x'][0])
            if not X: continue
            na,nb=[[mid(n) for n in t['names'] if len(al(n))>=3] for t in (a,b)]; A_={al(n) for n in a['names']}; B_={al(n) for n in b['names']}
            if len(A_&B_)>.7*min(len(A_),len(B_)): cut=len(X)      # the names stand on both sides of one and the same table
            else:
                S=[]
                for c,d in X:
                    q={(x[1],x[2]):x for x in c['cells']+d['cells'] if y0<=mid(x)<=y1 and times(x[4])}; S.append([sum(any(abs(mid(x)-n)<P*.3 for n in N) for x in q.values()) for N in(na,nb)])
                cut=max(range(len(X)+1),key=lambda k:(sum(v[0] for v in S[:k])+sum(v[1] for v in S[k:]),-abs(2*k-len(X))))
            for i,(c,d) in enumerate(X):
                e=d if i<cut else c; e['cells']=[x for x in e['cells'] if not y0<=mid(x)<=y1]
    for t in T:
        k=[c for c in t['cols'] if c['cells'] or c['side']=='L' and any(d['cells'] for d in t['cols'][:t['cols'].index(c)]) or c['side']=='R' and any(d['cells'] for d in t['cols'][t['cols'].index(c):])]
        if len(k)<len(t['cols']): t['cols']=k; t['x0']=min([t['sx'][0]]+[c['x'][0] for c in k]); t['x1']=max([t['sx'][1]]+[c['x'][1] for c in k])
    return [t for t in T if sum(1 for c in t['cols'] for x in c['cells'] if times(x[4]))>=4]
AP=re.compile(r'^[\W_]*([APN])\W?M?[\W_]*M[\W_]*$|^(AM|PM|A M|P M)$')
INL=re.compile(r'(?<=[\dOoIl\s])\s*([AaPp])\s?\.?\s?[Mm]\W*$')
MILE=re.compile(r'(?i)^\W*(m[il1][l1i]?[s8e]|ms\.?$|m[il1]\.?$|km[s8]?|[mk]s\.|dist|fare|o\.?\s?w\b|r\.?\s?t\.?$)')
DATEROW=re.compile(r'(?i)^\W*\w{0,2}(anuary|ebruary|arch|may|pril|pr[il]l|une|uly|ugust|eptember|ctober|ovember|ecember)\W+(?:\d{1,2}\W+)?19?\d\d')
NAMEROW=re.compile(r'^\W*(Lv|Ar|lve|arr)\W{0,3}[A-Z][a-z]{3}')
RUNROW=re.compile(r'(?i)run ?n?um|(?<![a-z])r[uo]n(?: n|namb|n(?![a-tv-z]))')      # "Run Numbers", but not Runnells, Ronneby or Corunna
def clocklike(cells):
    "rail guide: a run of three/four-figure values none of which has minutes above 59 is a column of times, not of miles"
    v=[int(d) for d in (re.sub(r'\D','',x[4]) for x in cells if len(x)>6 and x[6]['kind']==0 and x[6]['p']>.6) if 3<=len(d)<=4]; o=sum(len(x)>6 and x[6]['kind']==3 and bool(re.search(r'\d',x[4])) for x in cells); return len(v)>=5 and o<=.25*len(v) and sum(k%100>59 for k in v)==0
CLEAN=re.compile(r'\W?[a-zA-Z#*†]?\W?(1[0-2]|[1-9]) ?[0-5]\d\W?([A-Z][a-z]{2})?')
def miles(cells,ap,real):
    """unlabelled distance column: plain whole numbers running steadily one way, no AM/PM anywhere"""
    g=[x for x in cells if len(x)>6 and re.search(r'\d',x[4])]; o=[x for x in g if x[6]['kind']==3]; d=[re.sub(r'\D','',x[4]) for x in g]
    if ap and not INFIX and len(d)>4 and all(2<len(k)<5 and int(k)%100<60 for k in d): return False      # an AM or PM, and every number a time of day (Beaver Dam 1 55, 1 59, 2 13 ... 3 15)
    if len(g)>=5 and len(o)>=.4*len(g) and not any(e[5] for e in real) and not(ap and sum(x[6]['kind']==0 and x[6]['p']>.7 for x in g)>3):      # the reader sees plain numbers, and they only ever grow
        v=[float(re.sub(r'[^\d.]','',x[4]).strip('.') or 0) for x in g if x[4].count('.')<2]; u=sum(b>=a for a,b in zip(v,v[1:]))/max(1,len(v)-1)
        if max(u,1-u)>.8: return True
    if ap or any(e[5] for e in real): return False
    if clocklike(cells): return False
    V=[re.sub(r'\s','',x[4]) for x in cells]; V=[v.replace('o','0').replace('O','0').replace('r','1').replace('I','1').replace('l','1').rstrip('.') for v in V]; N=[int(v) for v in V if re.fullmatch(r'\d{1,4}',v) and not (INFIX and v=='1')]      # the shaft of a long arrow is read as a row of ones
    if len(N)<4: return False
    small=sum(v<100 for v in N); bad=sum(v>=100 and v%100>59 for v in N)
    up=sum(b>=a for a,b in zip(N,N[1:]))/(len(N)-1); return (small>=.4*len(N) and len(N)>.6*sum(bool(re.search(r'\d',v)) for v in V)) or (max(up,1-up)>.88 and bad>=(max(2,.12*len(N)) if INFIX else 2))
def KNOWN(D={}):
    "every town of the maps, letters only (kept beside the cache of build_site.py)"
    if not D:
        p=R/'work/geo/keys.txt'; q=R/'work/geo/cache.pkl'
        if q.exists() and (not p.exists() or p.stat().st_mtime<q.stat().st_mtime):
            import pickle,os; k=sorted(pickle.loads(q.read_bytes())[1][3]); t=p.with_suffix(f'.{os.getpid()}'); t.write_text('\n'.join(k),encoding='utf8'); D['']=set(k)
            try: os.replace(t,p)
            except PermissionError: t.unlink(missing_ok=True)      # another process has it open; it has written the same
        else: D['']=set(p.read_text(encoding='utf8').split('\n')) if p.exists() else set()
    return D['']
def core(s):
    s=re.sub(r'[(\[].*','',s); s=re.sub(r"(?i)^\W*(lve?|arr?|leave|arrive)\b\W*",'',s); s=re.sub(r"(?i)[\W_]+(lve?|arr?|leave|arrive)\W*$",'',s); s=re.sub(r",\s*[A-Z][A-Za-z. ]{0,6}\W*$",'',s); return re.sub('[^a-z]','',s.lower())
LOOK=[(a,b) for p in('vy','oe','li','lt','ce','nh','bh','uo','ao','rn') for a,b in(p,p[::-1])]
def spelt(k,K):
    "is this a town, or one with a single letter taken for one that looks like it? Those are put right later on, with the map"
    return k in K or any(k[:i]+b+k[i+1:] in K for i,c in enumerate(k) for a,b in LOOK if c==a)
ENDS=re.compile(r'(lve?|lye|ive|iv|ve|arr?|zar)$')
def whole(m,t,n,D={}):
    """one line cut in two at half its height, and the same time read in both halves: the lower one would be the time of the next station (Hume 5:57 below Jacksonville 5:57). The scan tells whether two lines are printed there or one"""
    P=m['pitch']; fig=lambda c:re.sub(r'\D','',c[4]); rows=[(c[1]+c[2])/2 for c in t['names']]
    def lay(z,a,x):      # where the line is, or, if no station stands there, where that one of the two frames was that lies beside a station: the stations have frames of their own
        far=lambda k:min((abs((k[0]+k[1])/2-y) for y in rows),default=0); return z if far(z)<.45*P else min((z,a[1:3],x[1:3]),key=far)
    def lines(c,a,b,wide=False):      # the lines of print between two heights: (top, bottom)
        if n not in D: D.clear(); f=RAW.parent/'pages'/f'{source(n)}.jpeg'; D[n]=np.asarray(Image.open(f).convert('L'))<128 if f.exists() else None
        if D[n] is None: return []
        k=D[n][max(0,int(a)-3):int(b)+4,int(c['x'][0])+2 if wide else int((c['x'][0]+c['x'][1])/2):max(int(c['x'][0])+8,int(c['x'][1])-2)]; k=k[:,k.mean(0)<.75]; r=k.sum(1); out=[]
        for y,v in enumerate(r):
            if v<2 or v>.8*k.shape[1]: continue
            if out and y-out[-1][1]<=2: out[-1][1]=y
            else: out.append([y,y])
        return [(u+int(a)-3,v+int(a)-3) for u,v in out if v-u>=.3*P]
    def slid(c,p,a,x,q):   # frames set closer than the lines are printed: three lines under four frames, and the doubled time is the one in the middle
        p,q=[k if k and len(fig(k))>2 and fig(k)!=fig(a) and g<=.3*P else None for k,g in((p,p and a[1]-p[2]),(q,q and q[1]-x[2]))]
        if not(p or q): return None
        u,v=(p or a)[1],(q or x)[2]; z=[k for k in lines(c,u-.3*P,v+.3*P) if u<=(k[0]+k[1])/2<=v]
        if any(k[1]-k[0]>=P or k[1]-k[0]<.5*P for k in z) or len(z)!=1+bool(p)+bool(q): return None
        return z[1 if p else 0:][:1]
    def other(c,a,x):      # the two readings differ: 6 36 and 6 30. The one that is a time of day is right, or that has more of the figures, or whose frame lies better on the line
        if any(re.search(r"[-.'*]\d|\d[-.'*]",k[4]) for k in(a,x)): return None
        z=lines(c,a[1],x[2],not any(AP.match(k[4]) and k[2]<=a[1]+.5*P for k in c['cells']))
        if len(z)!=1 or not .5*P<z[0][1]-z[0][0]<P or min(cov:=[min(k[2],z[0][1])-max(k[1],z[0][0]) for k in(a,x)])<0: return None
        u,v=fig(a),fig(x); day=[len(k)>2 and 0<int(k[:-2])<13 and int(k[-2:])<60 for k in(u,v)]; pick=day[1]>day[0] if day[0]!=day[1] else True if v.startswith(u) else False if u.startswith(v) else cov[1]>cov[0]
        b=x if pick else a; return type(b)([b[0],*lay(z[0],a,x),*b[3:]])
    for c in t['cols']:
        l=sorted(c['cells'],key=lambda x:x[1]+x[2]); out=[]
        for i,x in enumerate(l):
            a=out[-1] if out else None; u,v=(fig(a),fig(x)) if a else ('','')
            if min(len(u),len(v))>2 and max(len(u),len(v))<6 and (u.endswith(v) or v.endswith(u)) and x[1]-a[2]<=.3*P and x[1]+x[2]-a[1]-a[2]<2.4*P and len(z:=lines(c,a[1],x[2]))==1 and z[0][1]-z[0][0]<P or len(u)>2 and u==v and abs(x[1]-a[2])<=.3*P and (z:=slid(c,out[-2] if len(out)>1 else None,a,x,l[i+1] if i+1<len(l) else None)):
                b=max(a,x,key=lambda k:min(k[2],z[0][1])-max(k[1],z[0][0])); out[-1]=type(b)([b[0],*lay(z[0],a,x),*b[3:]]); continue
            if a and u!=v and 1<len(u)<5 and 1<len(v)<5 and abs(x[1]-a[2])<=.3*P and x[1]+x[2]-a[1]-a[2]<2.4*P and (b:=other(c,a,x)): out[-1]=b; continue
            out.append(x)
        if len(out)<len(l): c['cells']=out
def unnamed(m,t):
    """An empty cell of the station column stands beside times, and the page-wide pass has the town of that line, with the miles or the time before it: '928ar.+ISaltLakeCity(M.T.)lv.', 'ArNew Orleans.La.'"""
    K=KNOWN(); P=m['pitch']; a,b=t['sx']; n=0; at=lambda c:(c[1]+c[2])/2; words=lambda s:len(re.findall('[A-Za-z]',s))>2; has=[at(c) for c in t['names'] if words(c[4])]
    if not K or t.get('across') or a<0: return 0
    def town(s,far):      # the part of the line that is a town on a map, and whether it arrives or leaves there
        w=re.match(r'.*?(?:\b|\d)(arr?|lve?)[.\W]+(?=[A-Z+])|.{0,40}?(Ar|L[vy])\W{0,3}(?=[A-Z][a-z])|\W*A(?=[A-Z][a-z])',s); s,role=(s[w.end():],(w[1] or w[2] or '').lower()[:2]) if w else (s,'')
        if far and not role: return None
        for z in re.finditer(r"[A-Z][A-Za-z.' &-]{3,}",s):
            for i in(0,1) if z[0][0] in 'IATl' else (0,):
                q=z[0][i:].split('.')[0] if re.search(r'[a-z]\.\s?[A-Z][a-z]{0,4}\W*$',z[0]) else z[0][i:]; k=ENDS.sub('',core(q))
                if len(k)>3+i and (k in K or k[:2]=='no' and 'north'+k[2:] in K): return {'ar':'arr ','lv':'lve ','ly':'lve '}.get(role,'')+re.sub(r'(?<=[a-z])(?:6(lve?|arr?)|(lve|arr))\W*$',lambda v:' '+(v[1] or v[2]),(q+(', '+z[0][i:][len(q):].strip(' .') if len(q)<len(z[0])-i else '')+s[z.end():]).strip())
    for c in t['names']:
        y=at(c)
        if words(c[4]): continue
        X=[(abs((x[1]+x[3])/2-y),x) for x in m['text'] if min(x[2],b)-max(x[0],a)>.6*min(b-a,x[2]-x[0]) and x[2]<b+70 and x[3]-x[1]<1.8*P and not DATED.search(x[4]) and not re.search(r'(?i)\bmarch|\b(pages?|table)\b|^\W*nos?\W+\d',x[4])]
        for d,x in sorted((v for v in X if v[0]<.65*P and all(abs((v[1][1]+v[1][3])/2-h)>.45*P for h in has)),key=lambda v:v[0]):
            if q:=town(x[4],x[0]<a-60): d=(x[1]+x[3])/2-y; c[1]+=d; c[2]+=d; c[4]=q; SURER.append(('',q)); n+=1; break
    return n
def surer(m,t):
    """A line of the station column is often read more than once: by the page-wide text pass and by a second frame around the same column. Where the one that was taken is no town on any map
    ('Wanlanos', 'HIghI is[LEA') and another reading of that line is ('Highlands.'), that one is right."""
    from rapidfuzz import fuzz
    K=KNOWN(); P=m['pitch']; a,b=t['sx']; L=t['names']; mid=lambda c:(c[1]+c[2])/2; have=[(mid(c),core(c[4])) for c in L]; n=0
    if INFIX or not K or t.get('across') or a<0: return 0      # the bus guide prints arrive and leave on lines of their own, close together
    wide=[i for i,c in enumerate(m['cols']) if c[1]-c[0]>=90 and min(b,c[1])-max(a,c[0])>.7*(c[1]-c[0])]; T=[((x[1]+x[3])/2,x[4]) for x in m['text'] if x[0]>a-12 and x[2]<b+40]+[(mid(c),c[4]) for c in m['cells'] if c[0] in wide]; T=[(y,s,core(s)) for y,s in T if t['y0']-P<y<t['y1']+P]; T=[x for x in T if len(x[2])>4 and x[2] in K]
    for c in list(L):
        k=core(c[4]); y=mid(c); k_=ENDS.sub('',k)
        if len(k_)<4 or spelt(k,K) or spelt(k_,K) or any(q in K for i in(1,2,3) for q in(k_[i:],k_[:-i]) if len(q)>5) or not any(c is x for x in L): continue
        o=[(fuzz.ratio(k_,q)-20*abs(v-y)/P,s,q,v) for v,s,q in T if abs(v-y)<1.2*P and not any(q==h and abs(u-y)<2.6*P for u,h in have)]
        if o and (z:=max(o))[0]>=50:
            d=z[3]-y; c[1]+=d; c[2]+=d; SURER.append((k,z[1])); w=re.search(r'(?i)(lve?|lye|ive|arr?|zar)\W*$',c[4]) if k!=k_ else None; c[4]=z[1]+(' '+('arr' if w[1].lower()[-2:] in('ar','rr') else 'lve') if w and not re.search(r'(?i)(lve?|arr?)\W*$',z[1]) else ''); n+=1; have.append((z[3],z[2]))
            for x in [x for x in L if x is not c and abs(mid(x)-z[3])<.8*P and not ENDS.search(core(x[4])) and not spelt(core(x[4]),K) and not any(abs(v-mid(x))<1.2*P and fuzz.ratio(core(x[4]),q)>=50 for v,_,q in T if q!=z[2])]: SURER.append((core(x[4]),'-')); L.remove(x)      # the even grid had cut that line in two
    return n
def sided(s,o):
    """The name s with the small words for leave and arrive before and after it that it has itself, or else those of the reading o."""
    A_,Z=re.compile(r'(?i)^\W*(lve?|lye|ive|iv|arr?|zar|ly)\b[\W_]*|^\W*(lve|arr)(?=[A-Z])'),re.compile(r'(?i)[\W_]+(lve?|lye|ive|iv|arr?|zar)\W*$|(?<=[a-z.])(lve|arr|ive)\W*$'); part=lambda r,v:(lambda m:'' if not m else 'arr' if (m[1] or m[2]).lower()[-2:] in('ar','rr') else 'lve')(r.search(v))
    a,z=part(A_,s) or part(A_,o),part(Z,s) or part(Z,o); return re.sub(r'\s+',' ',f"{a} {Z.sub('',A_.sub('',s)).strip()} {z}").strip()
def lined(m,t):
    """The even grid of a column of towns in the bus guide does not keep step with the print: over thirty lines it had fallen behind by one, Ogallala was lost, and from there on every time stood beside the next town. The page-wide pass has each line at its own height. Where four
    of them stand between the lines of the grid, or two and the times are level with them, the names go to their heights, and a town that the grid had passed over comes back."""
    from rapidfuzz import fuzz
    P=m['pitch']; a,b=t['sx']; N=sorted(t['names'],key=lambda c:c[1]+c[2]); mid=lambda c:(c[1]+c[2])/2; low=lambda s:re.sub('[^a-z]','',s.lower()); word=lambda s:len(re.findall('[A-Za-z]',s))>3
    X=sorted((x for x in m['text'] if x[0]>a-12 and x[2]<b+10 and t['y0']<(x[1]+x[3])/2<t['y1'] and x[3]-x[1]<1.8*P),key=lambda x:x[1]+x[3]); L=[]
    for x in X:      # what stands at one height is one line: "Kearney." and "Ar"
        y=(x[1]+x[3])/2; g=next((g for g in L[-3:] if abs(g['y']-y)<.3*P),None)
        if g is None: L.append(dict(y=y,x=[x],n=len(x[4])))
        else:
            g['x'].append(x)
            if len(x[4])>g['n']: g['y'],g['n']=y,len(x[4])
    for g in L:      # without the miles in front and the times behind that the box of the names has caught
        g['x'].sort(key=lambda x:x[0]); s=' '.join(x[4] for x in g['x'] if re.search(r'[A-Za-z(]',x[4])); g['s']=re.sub(r'[\s.]+\d[\d\s]*$','',re.sub(r'^\d{1,4}\s+(?=\W?[A-Z][a-zA-Z.])','',s)); g['p']=min((x[5] for x in g['x'] if word(x[4])),default=0)
    L=sorted((g for g in L if word(g['s']) and g['p']>=.55),key=lambda g:g['y']); K=KNOWN(); known=[bool(K) and spelt(ENDS.sub('',re.sub(r'^(lve?|arr?|ive)(?=[a-z]{4})','',core(c[4]))),K) for c in N]
    if len(L)<8 or len(N)<8: return 0
    off=[(g['y'],mid(min(N,key=lambda c:abs(mid(c)-g['y'])))) for g in L if g['p']>=.9]; off=[(y,z) for y,z in off if abs(y-z)>.28*P]
    if len(off)<2: return 0
    clock=[mid(c) for o in t['cols'] for c in o['cells'] if times(c[4])]; at=lambda y:sum(abs(v-y)<.3*P for v in clock)      # the times may stand in the same grid as the names; then these stay with them
    if len(off)<4 and sum(at(y) for y,_ in off)<=1.2*sum(at(z) for _,z in off): return 0
    like=lambda c,g:fuzz.partial_ratio(low(c[4]),low(g['s'])) if low(c[4]) else 0
    n,k=len(N),len(L); D=[[0.]*(k+1) for _ in range(n+1)]; W=[[0]*(k+1) for _ in range(n+1)]
    for i in range(n+1):
        for j in range(k+1):
            if not i and not j: continue
            o=[]
            if i and j and (d:=abs(mid(N[i-1])-L[j-1]['y']))<1.1*P: q=like(N[i-1],L[j-1]) if word(N[i-1][4]) else 55; o+=[(D[i-1][j-1]+d/P*.5+1-q/100+(.6 if q<60 and known[i-1] else 0),0)]*(q>=75 or d<.62*P)
            if i: o.append((D[i-1][j]+(.7 if word(N[i-1][4]) else .3),1))
            if j: o.append((D[i][j-1]+.7,2))
            D[i][j],W[i][j]=min(o)
    i,j=n,k; pair={}; more=[]
    while i or j:
        w=W[i][j]
        if w==0: pair[i-1]=L[j-1]; i-=1; j-=1
        elif w==1: i-=1
        else: more.append(L[j-1]); j-=1
    out=[]
    for i,c in enumerate(N):
        g=pair.get(i); c=list(c)
        if g:
            h=(c[2]-c[1])/2; c[1],c[2]=g['y']-h,g['y']+h
            two=any(o is not g and abs(o['y']-g['y'])<1.6*P and len(low(o['s']))>4 and like(c,o)>=85 and fuzz.ratio(low(g['s']),low(o['s']))<60 for o in L)      # a cell with the halves of two lines
            if g['p']>=.9 and (like(c,g)<75 or two): LINED.append((c[4],g['s'])); c[4]=sided(g['s'],c[4])
        out.append(c)
    was=len(out); new=[g for g in more if g['p']>=.9 and all(abs(mid(c)-g['y'])>.45*P for i,c in enumerate(out) if i in pair)]
    out=[c for i,c in enumerate(out) if i in pair or all(abs(mid(c)-g['y'])>.5*P for g in [*new,*pair.values()])]
    for g in new: LINED.append(('',g['s'])); out.append([-1,g['y']-.45*P,g['y']+.45*P,None,g['s'],g['p']])
    t['names']=sorted(out,key=mid); return 1
LINED=[]
def level(m,t):
    """The even grid of the column of names had slipped by half a line: 'Mircnnano', 'KitchawLaak' and 'Croton Leights' are Millwood, Kitchawan and Croton Lake, which the page-wide pass reads without a doubt. A line of it that stands between two cells takes their place, and one that is level with a cell that is no town on any map
    is what stands there, whether it is on a map or not."""
    from rapidfuzz import fuzz
    K=KNOWN(); P=m['pitch']; a,b=t['sx']; L=t['names']; mid=lambda c:(c[1]+c[2])/2; n=0
    if INFIX and not t.get('across'): return lined(m,t)
    if INFIX or not K or t.get('across') or a<0: return 0
    bare=lambda s:(lambda k:k if k in K else ENDS.sub('',re.sub(r'^(lve?|arr?|ive)(?=[a-z]{4})','',k)))(core(s)); sure=lambda k:spelt(k,K)
    X=sorted(((x[1]+x[3])/2,x[1],x[3],x[4],bare(x[4])) for x in m['text'] if x[5]>=.97 and x[0]>a-12 and x[2]<b+10 and t['y0']<(x[1]+x[3])/2<t['y1'] and x[3]-x[1]<1.8*P and len(bare(x[4]))>4 and not re.search(r'(?i)daily|except|sunday|\btime\b|\d\d|\bnote|connect',x[4]))
    if len(X)<4: return 0
    clock=[mid(c) for o in t['cols'] for c in o['cells'] if times(c[4])]
    every=[(x[1]+x[3])/2 for x in m['text'] if x[0]>a-12 and x[2]<b+10 and len(re.findall('[A-Za-z]',x[4]))>3]      # the doubtful lines too: they show that something stands there
    off=[x for x in X if (d:=min((abs(mid(c)-x[0]) for c in L),default=99))>.28*P and d<.8*P]; own=[y for y in every if not any(y==x[0] for x in off)]; new=[]; gone=[]
    for x in off:
        by=[c for c in L if abs(mid(c)-x[0])<.8*P and not any(abs(o-mid(c))<min(.4*P,abs(x[0]-mid(c))) for o in own)]
        if not by or any(sure(bare(c[4])) and bare(c[4])!=x[4] and fuzz.ratio(bare(c[4]),x[4])<85 for c in by) or any(fuzz.ratio(bare(c[4]),x[4])>=85 and abs(mid(c)-x[0])<1.6*P for c in L if c not in by): continue
        at=lambda y:sum(abs(v-y)<.3*P for v in clock)
        if at(x[0])<max(at(mid(c)) for c in by): continue      # the times stand where the cells do
        for c in by: L.remove(c); gone.append(mid(c))
        new.append([-1,x[1],x[2],None,x[3],.97]); n+=1; LEVEL.append(('between',by[0][4],x[3]))
    for x in m['text']:      # what else stood in the cells that went: 'Dgent' was the lower half of Bergenfield and the upper one of Dumont
        y=(x[1]+x[3])/2
        if x[0]>a-12 and x[2]<b+10 and x[3]-x[1]<1.8*P and len(re.findall('[A-Za-z]',x[4]))>3 and any(abs(y-g)<.8*P for g in gone) and all(abs(mid(c)-y)>.55*P for c in L+new): new.append([-1,x[1],x[3],None,x[4],x[5]]); n+=1; LEVEL.append(('left over','',x[4]))
    for c in L:
        k=bare(c[4])
        if len(k)<4 or sure(k): continue
        z=min(X,key=lambda x:abs(x[0]-mid(c)))
        if abs(z[0]-mid(c))<.28*P and k!=z[4] and not(z[4].startswith(k) and z[4] not in K) and fuzz.ratio(k,z[4])>=50: was=c[4]; c[4]=sided(z[3],c[4]); LEVEL.append(('level',was,c[4])); n+=1
    if new: L+=new; L.sort(key=mid)
    T=[((x[1]+x[3])/2,bare(x[4])) for x in m['text'] if x[0]>a-12 and x[2]<b+10 and x[3]-x[1]<1.8*P and len(bare(x[4]))>4]
    for c in L:      # the same name, half a line higher or lower than the page-wide pass sees it: the second Petersburg of the Norfolk & Western stood nearer to the times of Richmond
        k=bare(c[4]); z=min(((abs(y-mid(c)),y,s) for y,s in T),default=None)
        if len(k)>4 and z and .3*P<z[0]<.8*P and fuzz.ratio(k,z[2])>=70 and all(o is c or abs(mid(o)-z[1])>.7*P for o in L): d=z[1]-mid(c); c[1]+=d; c[2]+=d; n+=1; LEVEL.append(('moved',c[4],round(d)))
    return n
LEVEL=[]
SURER=[]
DAYW=re.compile(r'(?i)^\W*(d[l1i]y|daily|exs|exsh|xsh|sun|sat|mon|fri|fss|sh|ss)\b')
BYBUS=re.compile(r"(?i)^\W*(?:via\W*)?(?:motor\W*)?(?:b[uo]s|buses|coach|stage)\W*$"); ONRAIL=re.compile(r"(?i)^\W*no\W*(\d{1,4})\W*$"); BYBOAT=re.compile(r"(?i)^\W*(?:via\W*)?(?:ferry|steamer|boat|stmr|str)\W*$")
KIND=re.compile(r"(?i)^\W*(?:\d{1,4}\W+)?(?:(mix(?:ed)?)|(motor)|(fr(?:eigh)?t))(?:\W*(?:car|train))?\W*$"); KINDS=('mixed','motor','freight','taxi')      # what kind of train the guide says it is: one of freight and passenger cars, a rail motor car, a freight train that takes passengers
LINES=[(re.compile(p),o) for p,o in((r'(?i)^\W*penn[a.]?\W*$','Pennsylvania Railroad'),(r'(?i)^\W*J\W?\s?C\W?\s?L\W*$','Central Railroad of New Jersey'))]      # over the trains of two railroads on one line, the New York and Long Branch
def kind(s): m=KIND.match(s); return m and KINDS[m.lastindex-1]
def numrows(t,rows,pitch):
    """rail guide: the heights inside a table where the train numbers of the next block stand: [(height, None or {column: number})]. Heavy figures in two columns or more on a line that names no town, and times again below them; or in single columns, on
    whatever line, a number of two figures or more (a sign or a letter of sideways print looks like a single one: for that a train has to start below it) that is no time with A M or P M right under it: No. 11 of the Norfolk & Western begins beside Ada"""
    L=[]; T=[]
    for ci,c in enumerate(t['cols']):
        for x in c['cells']:
            q=x[6] if len(x)>6 else None
            if not q: continue
            y=(x[1]+x[2])/2; T.append((ci,y,x,q))
    town=lambda r:len(re.sub('[^A-Za-z]','',r['name']))>2 and not COMPANY.match(r['raw']) and not DATED.search(r['raw']) and not HEADING.fullmatch(r['raw'])      # the numbers of the return stand beside STATIONS
    clock=lambda x,q:q['kind']==0 and q['c'] is not None and q['pm']<.4 or bool(re.search(r'[*†‡§f]\s*\d',x[4]))
    for ci,y,x,q in T:
        if not re.fullmatch(r"\W{0,2}\d{1,4}(?:\W\d{1,4})?\W{0,2}",x[4].strip()) or q['pm']<.6 or q['p']<.5 or re.search(r'[*†‡§:]',x[4]): continue
        r=min(rows,key=lambda r:abs(r['y']-y))
        if abs(r['y']-y)<.6*pitch and town(r): continue
        L.append((y,ci))
    out=[]
    for y,ci in sorted(L):
        if out and y-out[-1][0]<.55*pitch: out[-1][1].add(ci); out[-1][2].append(y); continue
        out.append([y,{ci},[y]])
    keep=[]
    for _,C,Y in out:
        y=Y[len(Y)//2]
        said=[re.sub(r'\D','',x[4]) for ci,v,x,q in T if ci in C and abs(v-y)<.45*pitch]; clocks=sum(bool(re.fullmatch(r'(?:1[0-2]|\d)[0-5]\d',s)) for s in said)>.8*len(C) and (len(C)<8 or len({s[:-2] for s in said})>3)      # 1006, 1008, 1010 ... are no times
        if len(C)>4 and not clocks and sum(any(c_==ci and v<y-pitch and q['kind']==0 and q['c'] is not None for c_,v,x,q in T) for ci in C)>=min(3,.4*len(C)) and sum(any(c_==ci and .5*pitch<abs(v-y)<1.5*pitch and q['kind']==0 and q['c'] is not None and q['p']>.7 for c_,v,x,q in T) for ci in C)<=.1*len(C): keep.append((y,None)); continue      # heavy figures in five columns with no time right over or under them, on the line of no town
        side=[(ci,x,q) for ci,v,x,q in T if abs(v-y)<.45*pitch]; near=min((abs(r['y']-y) for r in rows if town(r)),default=9e9)
        if len(C)<2 or sum(clock(x,q) for _,x,q in side)>.2*len(C): continue
        if near<1.4*pitch or len(C)>3:      # they could all be the times of a town whose line stands a little off
            if clocks and len(C)>4 and sum(any(c_==ci and .5*pitch<y-v<1.5*pitch and q['kind']==0 and q['c'] is not None and q['p']>.7 for c_,v,x,q in T) for ci in C)>.3*len(C): continue
            if clocks and sum(any(c_==ci and .5*pitch<v-y<1.8*pitch and AP.match(x[4]) for c_,v,x,q in T) for ci in C)<.5*len(C): continue
        up=[sum(1 for c_,v,x,q in T if c_==ci and v<y-.5*pitch and q['kind']==0 and q['c'] is not None) for ci in C]; dn=[any(c_==ci and .5*pitch<v-y<2.7*pitch and (q['kind']==0 and q['c'] is not None or AP.match(x[4])) for c_,v,x,q in T) for ci in C]
        if sum(v>1 for v in up)>=1 and sum(dn)>=.5*len(C): keep.append((y,None))
    keep=[v for i,v in enumerate(keep) if not i or v[0]-keep[i-1][0]>=.6*pitch]
    alone=defaultdict(dict)
    for ci,y,x,q in T:
        s=x[4].strip(' .')
        if y<t['y0']+6*pitch or q['kind']!=3 or q['p']<.6 or q['pm']<.475 or not re.fullmatch(r'\W?\d{1,4}(?:\W?-\W?\d{1,4})?\W?',s) or re.search(r'[*†‡§:.]',s) or '-' not in s and BIGMIN.match(s) or any(abs(y-v)<.45*pitch for v,_ in keep): continue
        below=[(v,z,p) for c_,v,z,p in T if c_==ci and .5*pitch<v-y<4.7*pitch]; ap=next((v for v,z,_ in below if v-y<1.8*pitch and AP.match(z[4])),None)
        if len(s)<2 and not any(re.match(r'[*†‡§]',z[4].strip()) for v,z,_ in below): continue      # No. 1 begins at Chicago *6 45, below No. 26 to Dubuque
        if ap is None or not any(v>ap and p['kind']==0 and p['c'] is not None for v,z,p in below) or sum(c_==ci and v<y and p['kind']==0 and p['c'] is not None for c_,v,z,p in T)<2 and not any(c_==ci and v<y-2*pitch and AP.match(z[4]) for c_,v,z,p in T) and y<t['y0']+20*pitch: continue
        alone[round(y,1)][ci]=re.sub(r'[^\d-]','',s)
        while (up:=next(((v,z) for c_,v,z,_ in T if c_==ci and .6*pitch<y-v<1.4*pitch and re.fullmatch(r'\W?\d{1,4}\W?-',z[4].strip())),None)): y=up[0]; alone[round(y,1)][ci]=re.sub(r'[^\d-]','',up[1][4])      # 420- over 480
    return keep+list(alone.items())
def sideways(cells,pitch):
    """the places of the letters of words that stand sideways in a column, "Sundays only": one of them looks like a 3 or a 5, and is no train number"""
    out=set(); run=[]
    for i,x in [*enumerate(cells),(None,None)]:
        if x and len(x)>6 and x[6] and x[6]['kind']==1: continue      # an i or an l, which is seen as dots
        one=x and len(x)>6 and x[6] and x[6]['kind']==3 and len(x[4].strip())<4 and not re.fullmatch(r'\W?\d{2,3}\W?',x[4].strip())
        if one and run and x[1]-cells[run[-1]][1]<3.8*pitch: run.append(i); continue
        if len(run)>3 and sum(bool(re.search(r'[^\W\d]',cells[k][4])) for k in run)>1: out|=set(run)
        run=[i] if one else []
    return out
def midrows(t,pitch):
    """the heights of the lines of numbers inside a table"""
    rows=[dict(y=(c[1]+c[2])/2,raw=c[4],name=clean_name(c[4])[0]) for c in t['names']]; return [y for y,v in numrows(t,rows,pitch) if v is None] if rows and not t.get('plain') else []
def second(t,NR,pitch):
    """what headnums.py read on the lines of numbers inside the table (t['mid'] = [(left edge, height, [[height, number, certainty], ...])]) goes where the first reading has nothing or something else, or has it beside the line: 507 at the height of the second of the four lines of 17-512-51-17. A number in two lines, 901- over 853, is one"""
    bare=lambda s:re.sub(r'\D','',s)
    for x0,y,L in sorted(t.get('mid',()),key=lambda m:m[1]):
        if not any(v is None and abs(v_-y)<3 for v_,v in NR): continue
        c=min(t['cols'],key=lambda c:abs(c['x'][0]-x0)); L=sorted([v[0]+7,v[1],v[2]] for v in L if v[2]>=.9 and re.search(r'\d',v[1])); k=[v for v in L if abs(v[0]-y)<.55*pitch]
        far=lambda c:min((abs((x[1]+x[2])/2-y) for x in c['cells']),default=1e9)      # of columns in two blocks, one below the other and printed a little further to the side, the one that has times near the line
        if not k or far(c)>6*pitch or any(far(o)<far(c) for o in t['cols'] if o is not c and abs(o['x'][0]-c['x'][0])<20): continue
        at=lambda x:(x[1]+x[2])/2; L+=[[at(x),x[4].strip(),.95] for x in c['cells'] if re.fullmatch(r'\d{1,4}-',x[4].strip()) and not any(abs(at(x)-v[0])<.5*pitch for v in L)]      # the first of four lines stands above what was read again
        while (up:=next((v for v in L if v[1][-1]=='-' and .5*pitch<k[0][0]-v[0]<1.4*pitch),None)): k=[up]+k
        k+=[v for v in L if (k[-1][1][-1]=='-' or v[1][0]=='-') and .5*pitch<v[0]-k[-1][0]<1.4*pitch]
        if len(k)>1 and not any(v[1][-1]=='-' for v in k[:-1]) and not any(v[1][0]=='-' for v in k[1:]): continue
        near=[x for x in c['cells'] if k[0][0]-.5*pitch<at(x)<k[-1][0]+.5*pitch and re.search(r'\d',x[4])]; n='-'.join(v[1].strip('-') for v in k); old=''.join(bare(x[4]) for x in near)
        if old==bare(n) and len(near)<2 and abs(at(near[0])-y)<.45*pitch or min(v[2] for v in k)<.95 and near or '-' in ''.join(x[4] for x in near) and bare(n) in old!=bare(n): continue
        c['cells']=[x for x in c['cells'] if not(k[0][0]-.5*pitch<at(x)<k[-1][0]+.5*pitch) or AP.match(x[4])]+[[c['cells'][0][0] if c['cells'] else 0,y-6,y+6,1.,n,0.]]; c['cells'].sort(key=lambda x:x[1])
def three(s,x):
    """a train number of three heavy figures that was read as the four of a time: 10 07 for 107, 11 18 for 118"""
    return re.sub(r'(?<!\d)(\d)(\d)[ .]\2(\d)(?!\d)',r'\1\2\3',s) if len(x)>6 and x[6] and x[6]['p']<.75 else s
DATED=re.compile(r'(?i)\b(?:st[a-z]{4,8}d|daylight|saving|eastern|central|mountain|pacific|atlantic)\W+time|\W19[34]\d\W*$')      # "Eastern Standard time", "Sept. 28, 1947": in the line of the numbers
COMPANY=re.compile(r'^[\W_]*\([^()]{4,40}\)[\W_]*$|^\W*[^()]{4,30}\b(?:Nos|Div|Division)\W*$|^\W*Connection from Train')      # (Union Pacific.), Falls Road Nos., over the block of its trains
BIGMIN=re.compile(r'^\W*\d{1,2}[0-5]\d\W*$')
def straight(t,rows,pitch):
    """The columns of a table whose times stand level with the names of the towns, though the page is not known to be tilted. There the lines are not followed any further: the drift had run on by a whole line and stayed there, and the arrival at San Francisco became
    the departure from Salt Lake City. A column counts only while those between it and the names are not off by half a line, for at a whole line it would seem level again."""
    Y=[r['y'] for r in rows]; out={}
    if not Y: return out
    for side in 'LR':
        l=sorted((i for i,c in enumerate(t['cols']) if c['side']==side),key=lambda i:t['cols'][i]['x'][0],reverse=side=='L'); ok=True
        for i in l:
            d=[abs(min((y-v for v in Y),key=abs)) for x in t['cols'][i]['cells'] if times(x[4]) for y in [(x[1]+x[2])/2]]
            if len(d)<4: continue
            good=sum(v<.25*pitch for v in d)>=.85*len(d); ok=ok and (good or sum(v<.4*pitch for v in d)>=.85*len(d)); out[i]=ok and good
    return out
def timerows(t,rows,pitch):
    """bus guide: the lines whose town was not read and that are lines of times all the same, for most of their figures lie between the time above and the time below: Alice, not the numbers of the next buses"""
    out=set(); half=lambda s:next((v for _,v,_ in times(s)),None)
    for k,r in enumerate(rows):
        if r['name'][1:] or any(abs(o['y']-r['y'])<1.7*pitch and RUNROW.search(o['raw']) for o in rows): continue
        fits=[]
        for c in t['cols']:
            l=sorted(((x[1]+x[2])/2,x[4]) for x in c['cells']); i=next((i for i,(y,s) in enumerate(l) if abs(y-r['y'])<.6*pitch and re.fullmatch(r'\W*\d{3,4}\W*',s)),None)
            if i is None: continue
            a,m,b=next((v for y,s in l[:i][::-1] if (v:=half(s)) is not None),None),half(l[i][1]),next((v for y,s in l[i+1:] if (v:=half(s)) is not None),None)
            if a is not None and b is not None: fits.append(m is not None and ((m-a)%720<=100 and (b-m)%720<=100 or (a-m)%720<=100 and (m-b)%720<=100))
        if fits and sum(fits)>=.7*len(fits): out.add(k)
    return out
def trips(t,pitch):
    rows=[dict(y=(c[1]+c[2])/2,raw=c[4]) for c in t['names']]
    for r in rows: r['name'],r['role']=clean_name(r['raw'])
    tails(rows)
    T=[]; rail_=not INFIX; NR=numrows(t,rows,pitch) if rail_ and rows and not t.get('plain') else []
    if rail_: second(t,NR,pitch)
    level_={} if rail_ else straight(t,rows,pitch); timed=set() if rail_ else timerows(t,rows,pitch)
    for ci,c in enumerate(t['cols']):
        head=[];ent=[];ap=[];newrun=[];lost=[];by=[];kinds=[];line=None; lower=False; off=0.; lim=.3 if rail_ or level_.get(ci) else .9
        aps=[((z[1]+z[2])/2,'PM' if 'P' in z[4].upper() else 'AM') for z in c['cells'] if AP.match(z[4])]
        upright=sideways(c['cells'],pitch) if rail_ else ()
        for h,x in enumerate(c['cells']):
            y0=(x[1]+x[2])/2; s=x[4].strip()
            if len(x)>6 and x[6] and x[6]['kind']==1 and x[6]['p']>.6 and x[2]-x[1]<=.6*pitch: continue      # a row of dots: figures are taller, whatever the first reading made of them
            if h in upright and re.search(r'\d',s): continue
            if rail_ and not ent and not ap and any(0<v-y0<pitch*5 for v,_ in aps): s=three(s,x)
            if rail_ and not ent and not line: line=next((o for p,o in LINES if p.match(s)),None)
            if rail_ and (w:=kind(s) or ('mixed' if t.get('m_mixed') and re.fullmatch(r'\W*M\W?(\d{1,4}\W*)?',s) and not(h and c['cells'][h-1][4].strip(' .') in('A','P') and abs(c['cells'][h-1][1]-x[1])<5) else None)): kinds.append((y0,w))
            if rail_ and (BYBUS.match(s) or BYBOAT.match(s)):      # what stands below it goes by road, or over the water; not below "Coach" alone, which is a train of coaches ("Coach Streamliner", "Coach Train to Washington")
                if not re.match(r'(?i)^\W*coach\W*$',s) or h and re.match(r'(?i)^\W*motor\W*$',c['cells'][h-1][4].strip()): by.append((y0,'bus' if BYBUS.match(s) else 'ferry'))
                continue
            if rail_ and (ent or by and by[-1][1]) and (d:=ONRAIL.match(s)):      # No. 5 to Youngstown, and below it "No. 282"; "Motor Coach" to Bakersfield, and from there "No. 7"
                newrun.append((y0,d[1]))
                if by and by[-1][1]: by.append((y0,None))
                continue
            at_=next((o for v,o in NR if abs(y0-v)<.45*pitch and (o is None or ci in o)),0); sure_=len(x)>6 and x[6]['kind']==0 and x[6]['p']>.7
            if at_==0 and not sure_ and any(o is None and 0<v-y0<.8*pitch for v,o in NR): at_=None      # the upper half of 7-11
            if at_ and not ent: head=(head if lower and y0-head[-1][0]<1.4*pitch and head[-1][1][-1]=='-' else [])+[(y0,at_[ci])]; lower=True; continue      # what stood higher up in the column is not the number of this train
            if at_ is None and not ent and (d:=re.sub(r'[^\d-]','',three(s,x))).strip('-'): head=(head if lower and y0-head[-1][0]<1.4*pitch else [])+[(y0,d)]; lower=True; continue
            if ent and at_!=0:      # the numbers of the next block of trains; 111- over -11 is one with two numbers
                if (d:=re.sub(r'[^\d-]','',three(s,x))).strip('-'):
                    if newrun and y0-off-newrun[-1][0]<1.4*pitch and newrun[-1][0]>rows[ent[-1][0]]['y'] and (d[0]=='-' or newrun[-1][1][-1]=='-' or at_ is None): newrun[-1]=newrun[-1] if d.strip('-') in newrun[-1][1].split('-') else (newrun[-1][0],newrun[-1][1].strip('-')+'-'+d.strip('-')+('-' if d[-1]=='-' else ''))
                    else: newrun.append((y0-off,d))
                    by.append((y0,None))
                continue
            y=y0-off      # follow the slow drift of a tilted column
            k=min(range(len(rows)),key=lambda i:abs(rows[i]['y']-y)); fit=abs(rows[k]['y']-y)<pitch*.6
            if abs(rows[k]['y']-y)<pitch*.45 and re.search(r'\d',s) and len(s)<8: off=max(-pitch*lim,min(pitch*lim,off+.35*(y0-rows[k]['y']-off)))
            if fit and DATEROW.match(rows[k]['raw']) and not(INL.search(s)):      # the date line carries train numbers, never times
                d=re.sub(r'\D','',s) if INFIX else re.sub(r'[^\d-]|(?<!\d)-|-(?!\d)','',s)      # 143-51 has two
                if d: (newrun if ent else head).append((y,d))
                if d or not INFIX: continue      # on bus pages the days (Dly, ExS) or AM/PM may stand level with the date
            if k in timed and fit and re.fullmatch(r'\W*\d{3,4}\W*',s): continue
            if not rail_ and ent and re.fullmatch(r'\W*\d{3,4}\W*',s) and not rows[k]['name'][1:]: newrun.append((y,re.sub(r'\D','',s))); continue      # number row whose arrow label was not read
            if fit and re.match(r'^\W*\(\s*transfer',rows[k]['raw'],re.I): continue
            if not ent and re.match(r'(?i)^\W*n[o0]\W*\d',s): head.append((y,re.sub(r'(?i)^\W*n[o0]\W*','',s))); continue
            u=re.sub(r"[\s.'`´,*·•]",'',s).upper(); nr=x[6] if len(x)>6 else None
            if rail_ and re.fullmatch(r'(?i)\W*[O0Q□tTfh]?\W*[apfn]\W*[mnh]\W*',s): u=re.sub('[^A-Z]','',u)[-2:]; u=('A' if u[0]=='A' else 'P')+'M'
            elif nr and nr['kind']==2 and nr['p']>.85 and max(nr['pm'],1-nr['pm'])>.9 and not re.search(r'\d{2}',s): u='PM' if nr['pm']>.5 else 'AM'
            if INFIX and not ent and re.fullmatch(r'\W*[\dA-Za-z&]\W*[AP]\W?M\W*',s): u=re.sub('[^A-Z]','',s.upper())[-2:]      # a day sign in front of it
            if u in('AM','PM','NOON','NN','AMX','PMX','PMQ','FM','AN','PN'): ap.append((y,'AM' if u[0]=='A' else 'PM')); continue
            # the number of the next train in one column alone, with its A M, its P M or its "Fht." right below: 72 at Logansport, where the freight train begins. A sign or a letter of sideways print looks like one, and has a time below it
            its=rail_ and ent and fit and ap and ap[-1][0]>rows[ent[-1][0]]['y'] and y-rows[ent[-1][0]]['y']>pitch*2.2 and re.fullmatch(r'\W?\d{1,2}[A-Za-z]?\W?',s) and any(.6*pitch<(z[1]+z[2])/2-y0<2.7*pitch and (AP.match(z[4]) or kind(z[4].strip()) or re.match(r'(?i)\W*noon',z[4])) for z in c['cells'])
            if ent and fit and (its or RUNROW.search(rows[k]['raw'])):
                if re.search(r'\d',s) and not(INFIX and re.sub(r'\W','',s)=='1'): newrun.append((y,re.sub(r'\W','',s) if INFIX else re.sub(r'[^\w-]|(?<!\d)-|-(?!\d)','',s)))      # 143-51 has two numbers. Bus guide: the shaft of an arrow through the row of run numbers is no number, the same bus goes on
                continue
            if INFIX and not ent and fit and RUNROW.search(rows[k]['raw']) and re.fullmatch(r'\W{0,2}\d[\dA-Za-z -]{0,6}\W{0,2}',s): head.append((y,re.sub(r'^\W+|\W+$','',s))); continue      # the line of run numbers above the first town: 144 is no 1:44
            s=re.sub(r'(?i)(?<=\d)\s*noon\W*$',' PM',s); ip=INL.search(s)
            if ip and re.search(r'\d',s[:ip.start(1)]): s=s[:ip.start(1)].strip(); 
            else: ip=None
            if INFIX and not ent and not ap and re.fullmatch(r'\D{0,2}\d{1,4}\D?',s) and any(0<(z[1]+z[2])/2-y0<pitch*2.6 and DAYW.match(z[4]) for z in c['cells']): head.append((y,s)); continue      # the run number above 'Dly', whatever is printed at its height
            cs=times(s)
            if nr and nr['c'] is not None: cs=nr['c']
            if rail_ and cs and fit and not ent and re.match(r'(?i)^\W*stations?\W*$',rows[k]['raw']): head.append((y,s)); continue      # '15-35' beside the word STATIONS is no 3:35
            if rail_ and cs and not ent and not ap and nr and nr['pm']>.5 and re.fullmatch(r'\W?\d{2,4}\W?',s):      # heavy figures standing over the first AM/PM line: the train number
                z=[a for v,a in aps if 0<v-y0<pitch*3.6 and not any(y0<o[1] and o[2]<v and len(o)>6 and o[6]['kind']==0 and o[6]['p']>.8 for o in c['cells'])]      # nor does the PM under the last of three times make the first one a number
                if z and (z[0]=='PM' or not re.search('[A-Za-z]{4}.*[.…]{2}|,',rows[k]['raw'])): head.append((y,s)); continue
            if rail_ and cs and fit and re.match(r'(?i)^\W*\(?(eastern|central|mountain|pacific|atlantic)\W+(stand[a-z]*\W+)?time\W*$',rows[k]['raw']) and re.fullmatch(r'\W?\d{1,4}\W?',s) and any(0<v-y0<pitch*3.6 for v,a in aps): (newrun if ent else head).append((y,re.sub(r'\D','',s))); continue      # train numbers of the next block
            if cs and fit and not(not ent and not ap and re.fullmatch(r'\d{1,4}[A-Za-z]?',s.replace(' ','')) and ' ' not in s and y<t['y0']+pitch*2.2 and not (rows[k]['role'][0] or rows[k]['role'][1] or NAMEROW.match(rows[k]['raw']))): ent.append((k,cs,x[3],s,x[5],('AM' if ip[1] in 'Aa' else 'PM') if ip else None,x))
            elif not ent and not BLANK.match(s): head.append((y,s))
            elif cs and not fit and nr and nr['kind']==0 and nr['p']>.7: lost.append(y0)      # a clear time standing beside no station
            elif fit and re.match(r'^f[\s.\-=_]',s+' ') and rows[k]['name']: ent.append((k,None,x[3],s,x[5],None,x))
        newrun=[(v,x.strip('-')) for v,x in newrun]
        letters=[c['cells'][i] for i in upright]
        for v,w in by:      # "Bus." where the others have the number of their next train: here begins a bus, not the rest of the train above
            if w=='bus' and any(abs(v-y)<.6*pitch for y,_ in NR) and not any(abs(y-v)<1.2*pitch for y,_ in newrun) and any(e[1] is not None and rows[e[0]]['y']<v for e in ent): newrun.append((v,""))
        for v,o in NR:      # its number on this line was not read: it is not the one over the block above. Dots are no number, and there the train goes on: No. 371 begins below No. 11, and beside it No. 47 runs on to Detroit. Nor is it cut where its name is printed sideways across the line
            if any(len(x)>6 and x[6] and x[6]['kind']==1 and x[6]['p']>.6 and abs((x[1]+x[2])/2-v)<.6*pitch for x in c['cells']): continue
            if any(x[1]<v+.4*pitch for x in letters) and any(x[2]>v+.6*pitch for x in letters) and min(abs((x[1]+x[2])/2-v) for x in letters)<pitch: continue
            on=[rows[e[0]]['y'] for e in ent if e[1] is not None]; a_,b_=max((y for y in on if y<v),default=-9e9),min((y for y in on if y>v),default=9e9); through=b_-a_<2.6*pitch and not any(a_<y<b_ for y,_ in aps)      # its times go on past the line, without another AM or PM: only the columns beside it begin anew
            if o is None and not through and not any(abs(y-v)<1.2*pitch for y,_ in newrun) and sum(e[1] is not None and rows[e[0]]['y']<v for e in ent)>1 and sum(e[1] is not None and rows[e[0]]['y']>v for e in ent)>1: newrun.append((v,''))
        newrun.sort(key=lambda r:r[0])
        if rail_: sure_={(z[1]+z[2])/2:z for z in c['cells']}; near_=lambda y:min(sure_.items(),key=lambda k:abs(k[0]-y))[1]; head=[(y,three(x,near_(y))) for y,x in head]
        if rail_: head=[(y,x) for y,x in head if not(re.fullmatch(r'\W?1?\d ?[0-5]\d\W?',x) and (k_:=near_(y))[6:7] and k_[6] and k_[6]['kind']==0 and any(len(z)>6 and z[6] and z[6]['kind']==0 and z[6]['c'] and .5*pitch<(z[1]+z[2])/2-y<1.2*pitch for z in c['cells']))]      # a time with a time right under it
        top=[(z[1],x,z[6]['p'] if len(z)>6 and z[6] else .5) for y,x in head for z in [near_(y)] if re.search(r'\d',x) and re.fullmatch(r'\W?[\d\-– ]{1,9}[A-Za-z]?',x)] if rail_ else []
        under=c['cells']
        if rail_ and ap and any(MILE.match(z[4]) and z[2]<ap[0][0] for z in c['cells']):      # miles in the first block of trains and, below them, times: the trains of the next blocks are printed one column further to the left (Chicago, Aurora and Elgin)
            y1=ap[0][0]; over=[z for z in c['cells'] if (z[1]+z[2])/2<y1-pitch*.5 and re.fullmatch(r'\W*\d{1,3}(\.\d)?\W*',z[4])]; low=[e for e in ent if rows[e[0]]['y']>y1]; v=[int(d) for e in low if e[1] and 3<=len(d:=re.sub(r'\D','',e[3]))<=4]
            if len(over)>=3 and len(v)>=5 and sum(k%100<60 for k in v)>=.8*len(v): ent=low; under=[z for z in under if z[1]>y1]; head=[h for h in head if h[0]>y1-pitch*3.6 and not MILE.match(h[1]) and re.search(r'\d{2}',h[1])]; newrun=[h for h in newrun if h[0]>y1-pitch*3.6]; lost=[y for y in lost if y>y1]
        real=[e for e in ent if e[1]]
        if len(real)<2: continue
        pn=[e[6][6]['p'] for e in real if len(e[6])>6]
        if rail_ and len(pn)>1 and median(pn)<.5 and not(len(real)>(7 if len(ap)<2 else 1 if head and all(CLEAN.fullmatch(e[3].strip()) for e in real) else 4) and sum(bool(CLEAN.fullmatch(e[3].strip())) for e in real)>=.8*len(real) and (ap or any(INL.search(e[3]) for e in real))): continue      # maps and pictures. A faint column still reads as times, with an AM or PM in it
        dd=[int(re.sub(r'\D','',z[4])) for z in c['cells'] if re.fullmatch(r'\W{0,2}\d ?\d ?\d ?\d?\W?',z[4])]
        if rail_ and not ap and len(dd)>4 and sum(v%100>59 for v in dd)>.25*len(dd) and len(dd)>.6*len(real) and not any(INL.search(z[4]) for z in c['cells']): continue      # mileages, elevations
        # miles / fares column: decimals or monotone small numbers
        if (sum('.' in e[3].strip('.') for e in real)>len(real)*.4 or any(MILE.match(h[1]) for h in head)) and not(rail_ and ap and (clocklike(c['cells']) or sum(p_>.8 for p_ in pn)>=max(min(3,len(real)),.8*len(real)))) or miles(under,ap,real) and not(rail_ and len(real)>2 and min(pn or [0])>.9): continue
        T.append(dict(lost=lost,line=line,by=by,kinds=sorted(kinds+[(v,None) for v,_ in newrun if not any(0<=v-k<2.2*pitch for k,_ in kinds)],key=lambda k:k[0]),newrun=newrun,top=top,lower=lower,fused=c.get('fused',False),ci=ci,side=c['side'],head=head,ap=ap,ent=ent))
    if not INFIX and any(c['ap'] for c in T):      # a distance column whose decimal points were lost: no heading, no AM/PM, only ever growing
        def dist(c):
            same=[o['ci'] for o in T if o['side']==c['side']]
            if len(same)<2 or c['ci']!=(max(same) if c['side']=='L' else min(same)): return False      # distances sit right next to the station names
            if clocklike([e[6] for e in c['ent']]) or c['ap'] or c['head'] or c['newrun'] or any(e[5] for e in c['ent']): return False
            v=[int(re.sub(r'\D','',e[3]) or 0) for e in c['ent'] if e[1]]; return len(v)>4 and max(sum(b>=a for a,b in zip(v,v[1:])),sum(b<=a for a,b in zip(v,v[1:])))>=.88*(len(v)-1)
        T=[c for c in T if not dist(c)]
    return rows,T
LEG=re.compile(r'(?i)daily|except|stops|passengers|only|station|sunday|saturday|signal|meals|agency|standard time|reference|explanation|refer to|parlor|dining|buffet|lounge|sleep')
HEADING=re.compile(r'\W*[\dlI|]?\W*(MlsS|S)TATI[O0]NS?\W*')
def is_legend(names):
    """notes on signs and services, not stations. The heading STATIONS says nothing, nor does a station's own name, South Station: with them counted, every branch of two or three stations was
    taken for a note"""
    n=[re.sub(r'\bStation\b|\bSta\b','',c[4]) for c in names if len(c[4])>3 and not HEADING.fullmatch(c[4])]; return bool(n) and sum(bool(LEG.search(x)) for x in n)>.3*len(n)
SEC=re.compile(r'(?i)leave.*arr|arrive.*leave|^\W*\(.*\)\W*$|run ?n|^\W*(lve?|arr)\.?\W*$|\bVE\]\[')
def direction(col):
    """(hops that go down the page, hops that go up). By the hands of the clock alone 10:35 to 8:20 seems to go up, though it is the night from Omaha to Denver: where both times have their A M or P M, printed behind them or in the weight of the figures, the half of the day counts. -> also what the hops weigh, the shorter the more, where all have it: twenty hours are Denver to Salt Lake City"""
    said=any(e[5] for e in col['ent']); half=lambda e:e[5] if said else (q:=e[6][6] if len(e[6])>6 else None) and q['kind']==0 and q['p']>.8 and max(q['pm'],1-q['pm'])>.9 and ('PM' if q['pm']>.5 else 'AM') or None
    a=[(e[1][0][1]%720,half(e)) for e in col['ent'] if e[1]]; H=[(v+720*(k=='PM')-u-720*(h=='PM'))%1440 if h and k else (v-u)%720*2 for (u,h),(v,k) in zip(a,a[1:]) if u!=v]; f,n=sum(d<720 for d in H),len(H)
    return f,n-f,sum(720-d for d in H) if all(h for _,h in a) else 0
book_rail=bool
def otsu(v):
    v=sorted(v); n=len(v); best=(0,None); tot=sum(v); c=0
    for i in range(1,n):
        c+=v[i-1]
        if i<n*.04 or i>n*.96: continue
        a,b=c/i,(tot-c)/(n-i); w=i*(n-i)*(b-a)**2
        if w>best[0]: best=(w,(v[i-1]+v[i])/2,b-a)
    return best[1:] if best[1] is not None else (median(v) if v else 0,0)
def calibrate(L):
    """L: [(column, boldness, is_pm)] for times whose AM/PM is known from a printed heading. Ink darkness drifts across a page,
    so fit  boldness = base + column offset + step*is_pm  and return ({column:threshold}, default threshold, step, agreement)"""
    n1=sum(l[2] for l in L); n0=len(L)-n1
    if n1<4 or n0<4: return None
    off={}; mean=lambda v:sum(v)/len(v)
    for _ in range(25):
        a=mean([v-off.get(c,0) for c,v,p in L if not p]); step=mean([v-off.get(c,0) for c,v,p in L if p])-a
        for c in {l[0] for l in L}: r=[v-a-step*p for d,v,p in L if d==c]; off[c]=sum(r)/(len(r)+2.)
    if step<.2: return None
    th={c:a+o+step/2 for c,o in off.items()}
    return th,a+step/2,step,mean([(v>th[c])==p for c,v,p in L])
def glyphs(t,pitch):
    """does this table follow the guide's rule - light figures a.m., heavy figures p.m.? Checked against times that sit right under (or carry) a printed AM/PM"""
    ok=n=0; G=[0,0]
    for c in t['cols']:
        last=None
        for x in c['cells']:
            q=x[6] if len(x)>6 else None; y=(x[1]+x[2])/2; u=re.sub('[^A-Z]','',x[4].upper())
            if u in('AM','PM') and not re.search(r'\d',x[4]): last=(u,y); continue
            if q and q['kind']==0 and q['p']>.7:
                g=q['pm']>.5; G[g]+=1; ip=INL.search(x[4]); h='AP'.index(ip[1].upper()) if ip else 'AP'.index(last[0][0]) if last and y-last[1]<pitch*1.6 else None
                if h is not None: n+=1; ok+=h==g
            last=None
    return ok>=.8*n if n>=4 else sum(G)>0 and min(G)>=.1*sum(G)
def build(t,pitch,rail=False,hl=()):
    """two passes: the first ignores bold print and labels the times that follow from printed AM/PM headings;
    those labels calibrate the bold/light threshold (and how far to trust it) for the second"""
    if rail and glyphs(t,pitch): return build1(t,pitch,rail,hl,None,True)[:2]
    lab=build1(t,pitch,rail,hl,None)[2]; k=calibrate(lab)
    if k is None or k[3]<.85:
        best=(k[3] if k else .6,lab)
        for c in {l[0] for l in lab}:
            q=[l for l in lab if l[0]!=c]; z=calibrate(q)
            if z and z[3]>best[0]+.04: best=(z[3],q)
        lab=best[1]
    return build1(t,pitch,rail,hl,(calibrate(lab),len(lab)))[:2]
def ruled(t,hl):
    """bus guide: a rule across the table that the scan broke into pieces, or that stands only here and there between the columns: below the towns and below some of the times. Between two such rules
    stands another line, Columbus 11:35 and Cincinnati 3:10, Cleveland 5:15 and Columbus 10:20, inside the column of the bus from Pittsburgh to St. Louis"""
    w=t['x1']-t['x0']; a,b=t['sx']; L=sorted((h for h in hl if t['y0']<h[2]<t['y1'] and min(h[1],t['x1'])>max(h[0],t['x0'])),key=lambda h:h[2]); out=[]
    for h in L:
        if min(h[1],b)-max(h[0],a)<.6*(b-a): continue      # below the towns
        S=sorted((max(o[0],t['x0']),min(o[1],t['x1'])) for o in L if abs(o[2]-h[2])<=3.5); n=0; at=-1e9
        for p,q in S:
            if q>at: n+=q-max(p,at); at=q
        if n>.35*w: out.append(h[2])
    return out
def build1(t,pitch,rail,hl,cal,gl=False):
    rows,T=trips(t,pitch); out=[]; net=rail and any(len(e[6])>6 for c in T for e in c['ent']); sc={'L':[0,0],'R':[0,0]}
    for c in T: a,b,_=direction(c); sc[c['side']][0]+=a; sc[c['side']][1]+=b
    B=[e[2] for c in T for e in c['ent'] if e[1] and e[2] is not None]; mid,gap=otsu(B); bw=.3 if rail else .6
    if gap<.35: bw*=.3     # one weight only in this table
    elif net: bw=1.
    ev=lambda x,c=None:None if x is None else max(-1.,min(1.,(x-mid)/max(gap,.3)*2))
    labels=[]; first=cal is None; K=cal and cal[0]
    if K:
        th,t0,step,trust=K; ev=lambda x,c=None:None if x is None else max(-1.,min(1.,(x-th.get(c,t0))/step*2.4))
        wt=1.3 if trust>=.93 else 1. if trust>=.85 else .5 if trust>=.7 else .15
        cap=(lambda n,an:1.6 if trust>=.97 else .8 if trust>=.93 else .3 if trust>=.85 else .1) if net else lambda n,an:min((.35 if rail else .6)*wt,2.4*wt/n)
    else: cap=lambda n,an:.02 if first else bw if rail else min(bw,(1.8 if an else 3.)/n)
    GL=(lambda q:{i:'PM' if e[2]>0 else 'AM' for i,e in enumerate(q) if e[2] is not None and len(e[6])>6 and abs(e[2])>.6}) if gl else lambda q:None
    marks=[r['y'] for r in rows if SEC.search(r['raw'])]
    # a printed rule across most of the table is a section break
    w=t['x1']-t['x0']; ys=sorted(h[2] for h in hl if t['y0']<h[2]<t['y1'] and min(h[1],t['x1'])-max(h[0],t['x0'])>.35*w); marks+=ys
    if not rail: marks+=[y for y in ruled(t,hl) if all(abs(y-v)>3 for v in ys)]
    town=lambda i:re.sub('[^a-z]','',rows[i]['name'].lower())[:6]
    # "Ar Stratford / Lv Toronto": the printed column starts over with another run of towns
    for i in range(len(rows)-1):
        if rows[i]['role'][0]=='ar' and rows[i+1]['role'][0]=='lv' and town(i) and town(i+1) and town(i)[:4]!=town(i+1)[:4]: marks.append((rows[i]['y']+rows[i+1]['y'])/2)
    for c in T:
        a,b,w_=direction(c); s=sc[c['side']]; up=(b>a) if abs(a-b)>=3 and max(a,b)>=.75*(a+b) else w_<0 if w_ and max(s)<.8*sum(s) and (a+b>2 or abs(w_)>480) else s[1]>s[0]
        E=[e for e in c['ent'] if e[1]]
        # sections: split where the station column has a heading row or an AM/PM line sits between two times
        G=[[E[0]]]
        for p,q in zip(E,E[1:]):
            y,z=rows[p[0]]['y'],rows[q[0]]['y']; cut=any(y<v<z for v in marks) or any(y<v<z for v,_ in c['newrun']) or sum(y<v<z for v,_ in c['ap'])>=(1 if rail else 2)
            (G.append([q]) if cut else G[-1].append(q))
        sec=[]
        for gi,g in enumerate(G):
            y0,y1=rows[g[0][0]]['y'],rows[g[-1][0]]['y']; before=rows[G[gi-1][-1][0]]['y'] if gi else -1; prev=[p for v,p in c['ap'] if max(before,y0-(400 if g is G[0] else pitch*4))<v<y0]; after=rows[G[gi+1][0][0]]['y'] if gi+1<len(G) else 1e9; nxt=[p for v,p in c['ap'] if y1<v<min(after,y1+pitch*1.7)]
            seq=g[::-1] if up else g; n=len(seq)-1; an={}
            if prev: an[n if up else 0]=prev[-1]
            if nxt and rail and (g is G[-1] or after-y1>pitch*2.4): an.setdefault(0 if up else n,nxt[0])
            for i,e in enumerate(seq):
                if e[5]: an[i]=e[5]
            r=solve([(e[1],ev(e[2],c['ci'])) for e in seq],an,cap(len(seq),bool(an)),GL(seq))
            if first and r and an:
                for j0 in list(an)[:1]+list(an)[-1:]:
                    labels+=[(c['ci'],e[2],(v//720)%2==1) for j,(e,(_,v)) in enumerate(zip(seq,r[0])) if e[2] is not None and abs(j-j0)<5 and abs(v-r[0][j0][1])<300]
            sec.append(dict(num=next((x for v,x in c['newrun'][::-1] if v<y0),None),seq=seq,sol=r,anch=bool(an) or bool(gl and GL(seq))))
        if up: sec=sec[::-1]
        # a section with no AM/PM line of its own: choose the half-day that fits a town it shares with a dated section, else its neighbours
        gap24=lambda a,b:min((a-b)%1440,(b-a)%1440*1.3)
        T=lambda q:[(town(e[0]),v) for e,(_,v) in zip(q['seq'],q['sol'][0]) if town(e[0])]
        def pick(q,link):
            opt=[]
            for h in ('AM','PM'):
                r=solve([(e[1],ev(e[2],c['ci'])) for e in q['seq']],{0:h},cap(len(q['seq']),False),GL(q['seq']))
                if r: opt.append((r[1]+link(r[0])/240.,r))
            if opt: q['sol']=min(opt,key=lambda x:x[0])[1]; q['anch']='soft'
        ok=lambda o:o['anch'] and o['sol']
        def ends(i,r):
            st,en,g=r[0][1],r[-1][1],[]
            for o in sec[:i][::-1]:
                if ok(o): z=o['sol'][0][-1][1]; g.append(min(gap24(st,z),gap24(en,z))); break
            for o in sec[i+1:]:
                if ok(o): z=o['sol'][0][0][1]; g.append(min(gap24(z,en),gap24(z,st))); break
            return min(g) if g else 0
        for _ in sec:
            todo=[i for i,q in enumerate(sec) if q['sol'] and not q['anch']]
            if not todo: break
            hard=any(ok(o) for o in sec); D={}
            for i in todo:
                mine={town(e[0]) for e in sec[i]['seq']}; D[i]=[x for o in sec if ok(o) for x in T(o) if x[0] in mine]
            i=next((i for i in todo if D[i]),None)
            if i is not None: q=sec[i]; pick(q,lambda r:2*min(gap24(v,w) for e,(_,v) in zip(q['seq'],r) for n,w in D[i] if n==town(e[0])))
            else:
                i=min(todo,key=lambda i:min([abs(i-j) for j,o in enumerate(sec) if ok(o)] or [i])); pick(sec[i],lambda r:ends(i,r))
                if not hard: sec[i]['guess']=True
        if any(q.get('guess') for q in sec):      # nothing in this column is tied to a printed AM/PM
            for q in sec: q['anch']=False
        groups=[]; own=[re.sub(r'\D','',x) for _,x in c['head'] if re.search(r'\d',x)]     # a new train/run number part-way down a column starts a separate trip, unless it is the number the column has already
        for q in sec:
            if rail and q['num'] and re.sub(r'\D','',q['num']) in own: q['num']=None
            again=rail and groups and any(len({town(e[0]) for e in q['seq']}&{town(e[0]) for e in o['seq']}-{''})>=3 for o in groups[-1][1])      # the list of towns starts over: another train
            if groups and groups[-1][0]==q['num'] and not again: groups[-1][1].append(q)
            else: groups.append((q['num'],[q]))
        rr=any(RUNROW.search(r['raw']) for r in rows); run=[x for _,x in c['head'] if re.fullmatch(r'[\d\-– ]{1,9}[A-Za-z]?',x) and (rail or rr or len(re.sub(r'\D','',x))>1)]; days=[x for _,x in c['head'] if x not in run]
        if rail and len(run)>1:      # only a hyphen joins two numbers (9-209); dots and upright lettering under the number are not part of it
            ys={x:y for y,x in c['head'][::-1]}; k=[run[0]]
            for x in run[1:]:
                near=abs(ys[x]-ys[k[-1]])<pitch*1.7; big=len(re.sub(r'\D','',x))>1
                if near and (re.search(r'[-–]\s*$',k[-1]) or re.match(r'\s*[-–]',x) or big and len(re.sub(r'\D','',k[-1]))>1): k.append(x)
                else: break
            run=k
        for num,ss in groups: out.append(dict(lost=c['lost'],line=c['line'],by=c['by'],kinds=c['kinds'],fused=c['fused'],ci=c['ci'],side=c['side'],up=up,run=[num] if num else run if num is None else [],top=c['top'],inside=num is not None or c['lower'],days=[] if num is not None and book_rail(rail) else days,sec=ss,flags=[e for e in c['ent'] if not e[1]] if num is None else []))
    return rows,out,labels
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    for n in sys.argv[1:]:
        m=load(n)
        for t in tables(m):
            rows,o=build(t,m['pitch'],n.startswith('rail')); print(f"== {n} y{t['y0']:.0f}-{t['y1']:.0f} x{t['x0']:.0f}-{t['x1']:.0f} cols {len(t['cols'])} trips {len(o)}"); print('  rows:',' | '.join((r['role'][0]+'>' if r['role'][0] else '')+r['name'] for r in rows)[:900])
            for c in o[:30]: print('  ','^' if c['up'] else 'v',c['run'],c['days'],' // '.join('FAIL' if not q['sol'] else '%.1f '%q['sol'][1]+' '.join(f"{a}{v//60%24:02}:{v%60:02}" for a,v in q['sol'][0]) for q in c['sec']))

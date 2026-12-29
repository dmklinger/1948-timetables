"""Stage 3: assembled tables + metadata -> data/pages/<page>.json. Every time keeps its printed reading; doubtful trips are labelled, never silently fixed."""
import json,re,sys,os
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import busdays, assemble as A, clocks
from printed_heads import HEAD
import headnums
R=A.R; OUT=Path(os.environ['OUT']) if os.environ.get('OUT') else R/'data/pages'
HL=OPS=None
BOOK={'rail':dict(mode='train',guide='Official Guide of the Railways',issue='1948-04'),'bus':dict(mode='bus',guide='Official Motor Coach Guide',issue='1948-07')}
MON={m:i+1 for i,m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
def date(s):
    m=re.search(r'(?<!\d)(\d{1,2})\s*[-–—]\s*(\d{1,2})\s*[-–—]\s*(4\d)(?!\d)',s)
    if m:
        a,b=int(m[1]),int(m[2])
        if a>12 and str(a)[-1]!='0': a=int(str(a)[-1])
        if 1<=a<=12 and 1<=b<=31: return f'19{m[3]}-{a:02}-{b:02}'
    m=re.search(r'(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[.,]?\s*(\d{1,2})?\s*[.,]*\s*(19[34]\d)',s)
    if m: return f'{m[3]}-{MON[m[1].lower()]:02}'+(f'-{int(m[2]):02}' if m[2] and 1<=int(m[2])<=31 else '')
def tz(s):
    m=re.search(r'(?i)\b(eastern|central|mountain|pacific|atlantic)\.?\s*(standard|daylight)?\s*(saving)?\s*time',s)
    if m: return m[1].title()+(' '+m[2].title() if m[2] else '')
    m=re.search(r'(?i)\b(east|cent|mount|mtn|pac|atl)[a-z]*\.?\s*(?:std|stand)?\.?\s*time',s)
    if m: return dict(e='Eastern',c='Central',m='Mountain',p='Pacific',a='Atlantic')[m[1][0].lower()]
    m=re.search(r'\(\s*([ECMP])\.?\s?(?:S\.?\s?)?T\.?\s*\)|\b([ECMP])\.\s?(?:S\.?\s?)?T\.|\b([ECMP])S?T\b(?!\.)',s); return {'E':'Eastern','C':'Central','M':'Mountain','P':'Pacific'}[m[1] or m[2] or m[3]] if m else None      # "MT. DALLAS" is no time zone
DAY=[(r'^D[lif1I][yv]$|^D[A-Za-z]{1,2}y$|^Daily$|^[uO0]ly$','daily'),(r'^[EÉ]xS$|^E[xX][SsC5]$|^[EÉ]xSu?n?$','except_sunday'),(r'^ExSH$','except_sunday_holidays'),(r'^Sun\.?$|^SO$','sunday_only'),(r'^S[aA]t\.?$','saturday_only'),(r'^SH$|^SSH$','sundays_holidays'),(r'^SS$','saturdays_sundays'),(r'^ExSat?$|^XSat?$','except_saturday'),(r'^Mon\.?$','monday_only'),(r'^Fri\.?$','friday_only')]
MARK={'*':'daily','†':'except_sunday','t':'except_sunday','T':'except_sunday','‡':'except_saturday','§':'sunday_only','$':'sunday_only','S':'sunday_only','¶':'except_monday'}
def days(tok):
    for t in tok:
        t=t.replace(' ','').strip(',:;'); t=re.sub(r'^(\w{2,3}?)\W*(?:\1\W*)+$',r'\1',t).strip('|[]')      # 'DlyDly', 'Dly|Dly': two columns read as one
        for p,v in DAY:
            if re.match(p,t): return v,t
    return None,None
RW=re.compile(r'(?i)rail|\bRy|R\. ?R\.|system|lines?\b|\bco\b|company|coach|stages?\b|trailways|greyhound|\bbus|transit|transport|motor|route|inc\b|ltd')
BADH=re.compile(r'(?i)table|read (up|down)|^this|international bag|standard time|through (car|time)|equipment|explanation|index|continued|savings|bonds|serving|^via|schedule|now more|service|condensed|refer')
def heads(m):
    """big heading lines: [(y, x0, x1, height, text)] with same-line fragments joined"""
    T=sorted([t for t in m['text'] if t[3]-t[1]>=19 and len(re.sub('[^A-Za-z]','',t[4]))>=4 and t[2]-t[0]>2.2*(t[3]-t[1]) and not BADH.search(t[4])],key=lambda t:(t[1],t[0])); L=[]
    for t in T:
        for l in L:
            if abs((t[1]+t[3])/2-l[0])<7 and -8<t[0]-l[2]<60: l[2]=max(l[2],t[2]); l[4]+=' '+t[4]; break
        else: L.append([(t[1]+t[3])/2,t[0],t[2],t[3]-t[1],t[4]])
    for l in L: l[4]=re.sub(r'\s+',' ',re.sub(r'\b(\w+) \1\b',r'\1',l[4])).strip(' .,-')
    return L
def masthead(m):
    L=[l for l in heads(m) if l[0]<m['size'][1]*.17]
    if not L: return None
    return max(L,key=lambda l:(bool(RW.search(l[4])),l[3]*min(len(l[4]),30)))[4]
def local_op(m,t):
    """nearest company-like heading above this table (pages often carry several small operators)"""
    L=[l for l in heads(m) if m['size'][1]*.17<l[0]<t['y0'] and l[1]<(t['x0']+t['x1'])/2+60 and l[2]>(t['x0']+t['x1'])/2-60 and l[3]>=21 and RW.search(l[4])]
    return max(L,key=lambda l:l[0])[4] if L else None
def page_range(m):
    H=m['size'][1]
    for t in m['text']:
        if t[1]<H*.09 or t[0]>m['size'][0]*.9:
            q=re.search(r'(?i)tab[l1i]es?\s*(\d+)\s*([a-z]?)\s*(?:[-–—]\s*(\d+))?',t[4])
            if q:
                lo=int(q[1]); hi=int(q[3]) if q[3] else lo
                if lo<=hi<lo+60: return lo,hi
def fix_no(no,rng):
    """use the page's printed 'Tables a-b' to reject or repair a misread number"""
    if not rng: return no,False
    q=re.match(r'(\d+)([A-Z]?)$',no or '')
    if q and rng[0]<=int(q[1])<=rng[1]: return no,False
    if rng[0]==rng[1]: return str(rng[0])+(q[2] if q else ''),True
    if q:
        c=[n for n in range(rng[0],rng[1]+1) if len(str(n))==len(q[1]) and sum(x!=y for x,y in zip(str(n),q[1]))<=1]
        if len(c)==1: return str(c[0])+q[2],True
    return None,bool(no)
def op_for(no,m):
    n=re.match(r'\d+',no or '')
    if not n: return None
    n=int(n[0]); c=sorted((o['b']-o['a'],o['name']) for o in OPS if o['a']<=n<=o['b']); return c[0][1] if c else None
BYROAD=re.compile(r"(?i)^\W*(?:daily )?(?:motor ?(?:coach|bus)|bus)(?:es)?\W*(?:service|on public|operating on)\b(?!.*(?:connect|train|note|season))|[a-z.] ?[-—–] ?bus\b(?! ?(?:depot|sta))|\b(?:greyhound lines|coach corporation|passenger service by bus|highway route|bus lines|trailways bus)\b")
def table_meta(t,rows,m,book,mast):
    X=[x for x in m['text'] if x[0]<t['x1'] and x[2]>t['x0']]; top=min(t['y0'],rows[0]['y'] if rows else t['y0'])
    above=sorted([x for x in X if top-95<(x[1]+x[3])/2<top+6 and (x[0]+x[2])/2>t['x0']-10 and (x[0]+x[2])/2<t['x1']+10],key=lambda x:x[1]); sx=[r['raw'] for r in rows[:7]]; inner=[x[4] for x in X if top<=(x[1]+x[3])/2<top+75 and x[0]>=t['sx'][0]-20 and x[2]<=t['sx'][1]+20]
    no=None; title=None
    if book=='rail':
        for x in above[::-1]:
            q=re.search(r'(?i)tab[l1i]e(?!s\b)\s*(?:no\.?)?\s*([A-Z]?-?\d+\s?[a-zA-Z]?|[A-Z])\b\.?\s*[-—–.]*\s*(.*)',x[4])
            if q and not re.match(r'(?i)\W*\(|.*\bsee\b',x[4]): no=re.sub(r'(?<=\d)[OoIl]',lambda z:'0' if z[0] in 'Oo' else '1',q[1].replace(' ','')); title=q[2].strip(' .—-') or None; break      # "(Tables 1, 2 and 3.)" and "see Tables 35, 37 and 41" send the reader elsewhere
    else:
        for s in inner+sx:
            q=re.fullmatch(r'\W*(\d{1,4}\s?[A-Za-z]?)\W*',s.strip())
            if q and not no: no=q[1].replace(' ','').upper()
            elif not no:
                q=re.match(r'^\W*(\d{3,4}[A-Za-z]?)\D{0,3}\d{1,2}-\d{1,2}-4\d',s.strip()); no=q[1].upper() if q else None
        rng=page_range(m); q=re.match(r'\d+',no or '')
        if rng and not(q and rng[0]<=int(q[0])<=rng[1]):      # another reading of the big number that does fit the page's range
            g=[z[1].upper() for x in inner+sx for z in [re.fullmatch(r'\W*(\d{1,4}[A-Za-z]?)\W*',x.strip())] if z and rng[0]<=int(re.match(r'\d+',z[1])[0])<=rng[1]]
            if g: no=g[0]
    if not title:
        c=[x for x in above if re.search(r'[A-Z]{3}.*[-—–].*[A-Z]{3}',x[4]) and not re.search(r'(?i)read (down|up)|run num|^tables',x[4]) and sum(k.isupper() for k in x[4])>sum(k.islower() for k in x[4])]
        title=' '.join(x[4] for x in c[-2:]) or None
    # the lines between the number of the table and its first train: "(Bus Service.)", "Via Santa Fe Trailways Bus Service"
    i=max((k for k,x in enumerate(above) if re.search(r'(?i)\btab[l1i]e\W*\d',x[4])),default=-1); road=book=='rail' and any(BYROAD.search(x[4]) and not re.search(r'(?i)\brail ?(?:and|&|-)|\bnote\b|\bcar ferry',x[4]) for x in above[max(i,0):])
    title=re.sub(r'(?i)\s*read\s*(down|up)\s*|^\W*down\s+|\s+up\W*$',' ',title).strip() if title else None
    blob=' '.join(inner+sx+[x[4] for x in above]); eff=date(blob); zone=tz(blob); zb='table'
    if not zone: zone=tz(' '.join(x[4] for x in m['text'] if re.search(r'(?i)standard|time',x[4]) and len(x[4])<60)); zb='page'
    fixed=False
    if book=='bus': no,fixed=fix_no(no,page_range(m))
    op=op_for(no,m) if book=='bus' else None; loc=local_op(m,t)
    told=clocks.heading([x[4] for x in above]+inner+[r for r in sx if r]) if book=='bus' else None      # the railroads print standard time, and say on the page and behind the name of a town where they do not
    if told is None and book=='bus': told=clocks.heading([x[4] for x in X if t['y0']-95<(x[1]+x[3])/2<t['y1'] and not clocks.STD.search(x[4])],False)      # a heading further down
    return dict(**({'motor':True} if road else {}),table=no,title=title,effective=eff,timezone=zone,timezone_from=zb if zone else None,**({} if told is None else {'clock':told}),operator=op or (loc if book=='bus' else None) or mast,local_heading=loc,operator_from='index' if op else ('heading' if loc and book=='bus' else 'masthead' if mast else None),table_number_inferred=fixed or None)
PLAIN={l.split()[0] for l in open(R/'tools/corrections.txt',encoding='utf8') if ' * numbers: ' in l}      # pages whose columns were set right by hand from top to bottom, or where a row of times looks like one of numbers
RANK=['high','medium','low']
def COLN(D={}):      # train names printed over or in the columns (names.py)
    p=A.R/'work/colnames.json'
    if not D and p.exists():      # found in two tables that reach over each other, it is in the smaller: Twin Cities 400 stands over No. 401, not over the local in the table below
        for n,l in json.load(open(p,encoding='utf8')).items(): D[n]=[b for b in l if not any(a[3]==b[3] and abs(a[0]-b[0])<=6 and a[1]>=b[1]-15 and a[2]<=b[2]-150 for a in l)]
    return D
def one_name(trips):
    """A name in a column with several trains belongs to one of them: the one right below it, or beside which it is printed. The others keep it only with the same number, or where one goes on from the town the other has come to within the hour:
    'Merchants Limited' is 27 at 5:00 PM and not the local 551 at 7:05 PM below it"""
    by={}; ends=lambda x:[(s[0],s[-1]) for s in [[c for g in x['segments'] for c in g if c.get('time')]] if s]; mins=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); word=lambda c:re.sub(r'[^a-z].*','',(c['stop'] or '').lower())
    for x in trips:
        if '_by' in x: by.setdefault((x['column'],x['_by'][0][1],x['train_name']),[]).append(x)
    for l in by.values():
        if len({x['number'] for x in l})<2: continue
        v=l[0]['_by'][0]; mid=(v[1]+v[2])/2; near=lambda x:x['_by'][1] if v[4]=='heading' else max(0,x['_by'][1]-mid,mid-x['_by'][2]); own=[min(l,key=near)]; more=True
        while more:
            more=False
            for x in l:
                if x in own: continue
                goes=any(word(a[1])==word(b[0]) and (mins(b[0])-mins(a[1]))%1440<=60 for o in own for p,q in((o,x),(x,o)) for a in ends(p) for b in ends(q))
                if x['number'] and x['number']==own[0]['number'] or goes: own.append(x); more=True
        for x in l:
            if x not in own: del x['train_name']
    for x in trips: x.pop('_by',None)
def COLD(n,t,c,T,what='days',D={}):      # the days, or 'Mixed.' and 'Motor.' (what='kinds'), in a note printed sideways in the column (names.py), for the train that stands nearest to it
    p=A.R/f'work/col{what}.json'
    if what not in D: D[what]=json.load(open(p,encoding='utf8')) if p.exists() else {}
    x=round(t['cols'][c['ci']]['x'][0])
    def off(o,y): l=[(e[6][1]+e[6][2])/2 for q in o['sec'] for e in q['seq']]; return max(0,min(l)-y,y-max(l)) if l else 1e9
    for x_,y0,y1,y,d in D[what].get(n,()):
        if abs(x_-x)<3 and min(y1,t['y1'])-max(y0,t['y0'])>.8*(y1-y0) and off(c,y)<=min(off(o,y) for o in T if o['ci']==c['ci']): return d
def HEADN(n,t,every,D={}):      # train numbers over the columns, read on their own (headnums.py)
    p=A.R/'work/headnums.json'
    if not D and p.exists(): D.update(json.load(open(p,encoding='utf8')))
    t['mid']=[(r[0],r[1],r[3]) for r in D.get(n,()) if r[1]==r[2] and t['y0']<r[1]<t['y1'] and any(abs(r[0]-c['x'][0])<2 for c in t['cols'])]
    clock=[(c['x'][0],x[1]) for o in every if o is not t for c in o['cols'] for x in c['cells'] if len(x)>6 and x[6]['kind']==0 and x[6]['p']>.7 and x[1]>o['y0']+50]      # a time of the table above
    return [[*r[:3],[v for v in r[3] if not any(abs(x-r[0])<3 and abs(y-v[0])<7 for x,y in clock)]] for r in D.get(n,()) if abs(r[1]-t['y0'])<2 and abs(r[2]-t['y1'])<2]
def towns(x,K=set()):      # which part of the names beside its times stand in the indexes of stations at the back of the Guides
    k=lambda s:re.sub(r'(?<=[a-z]{3})(ar|lv|arr|lve|ive)$','',re.sub('[^a-z]','',re.sub(r'\(.*','',s).lower()))
    if not K: K.update(k(g['name']) for g in json.load(open(R/'work/gazetteer.json',encoding='utf8')))
    w={k(c['stop']) for g in x['segments'] for c in g if c.get('time')}; return sum(v in K for v in w)/max(1,len(w))
def again(n,out):
    """Two frames that overlap read the same print: a train that stands in both, in the same column at the same heights beside the same names, stays where more of it was read. Beside other names it stays where they are names of stations: the officers of the company or the footnotes of the table beside it are none. Where both are, neighbours() settles it. The number is that of the reading that has one."""
    T=[t for t in out if 'error' not in t]; gone=[]; wrong=[]
    for i,a in enumerate(T):
        for b in T[i+1:]:
            same=min(a['_g'][4][1],b['_g'][4][1])-max(a['_g'][4][0],b['_g'][4][0])>.5*min(a['_g'][4][1]-a['_g'][4][0],b['_g'][4][1]-b['_g'][4][0])
            if min(a['_g'][3],b['_g'][3])<max(a['_g'][2],b['_g'][2]): continue
            for p in a['trips'][:]:
                for q in b['trips'][:]:
                    if abs(p['_x'][0]-q['_x'][0])>4 or sum(any(abs(u-v)<5 for v in q['_at']) for u in p['_at'])<max(2,.7*min(len(p['_at']),len(q['_at']))): continue
                    if not p['number'] or not q['number']: p['number']=q['number']=p['number'] or q['number']
                    if not same:
                        u,v=towns(p),towns(q)
                        if min(u,v)>.34 or abs(u-v)<(.34 if min(u,v) else .15): continue      # the indexes know few towns of Cuba, but none of the officers
                        t,x=(b,q) if u>v else (a,p); wrong.append((x['column'],x['number'],x['segments'][0][0]['stop'][:20]))
                        if any(x is z for z in t['trips']): t['trips']=[z for z in t['trips'] if z is not x]
                        if x is p: break
                        continue
                    t,x=(b,q) if (len(p['_at']),a['_g'][3]-a['_g'][2])>=(len(q['_at']),b['_g'][3]-b['_g'][2]) else (a,p); gone.append((x['column'],x['number']))
                    if any(x is z for z in t['trips']): t['trips']=[z for z in t['trips'] if z is not x]
                    if x is p: break
    if gone: print('READ TWICE',n,gone)
    if wrong: print('BESIDE NO TOWNS',n,wrong); out[:]=[t for t in out if 'error' in t or t['trips']]
def neighbours(n,out):
    """Of two tables side by side each took the columns in the gap between their names, its own and those of the other, whose times then stand beside the wrong towns: New York to San Francisco with the stops of Los Angeles. A table that has trains
    down on the left and up on the right owns those that lie so; which of the two owns a column is told by those that are its alone."""
    from difflib import SequenceMatcher
    T=[t for t in out if 'error' not in t]; gone=[]; said=lambda x:[c['printed'] for g in x['segments'] for c in g if c.get('time')]
    def alike(p,q):
        p,q=said(p),said(q); k=sum(m.size for m in SequenceMatcher(None,p,q,autojunk=False).get_matching_blocks()); return k>1 and k>=.5*min(len(p),len(q))
    for _ in range(4):      # a column that was given to one of them tells more about its other neighbour
        both=[]; shared=set(); drop=[]
        for i,a in enumerate(T):
            for b in T[i+1:]:
                l,r=(a,b) if a['_g'][4][0]<b['_g'][4][0] else (b,a); g,h=l['_g'],r['_g']; lo,hi=g[4][1],h[4][0]
                if hi-lo<20 or min(g[3],h[3])-max(g[2],h[2])<.5*min(g[3]-g[2],h[3]-h[2]): continue
                for p in l['trips']:
                    for q in r['trips']:
                        if lo-20<p['_x'][0]<hi and abs(p['_x'][0]-q['_x'][0])<7:
                            shared|={id(p),id(q)}
                            if alike(p,q): both.append((l,p,r,q))
        def fits(t,side,d):      # does a column of this direction belong on this side of the names?
            v=0; own=[x for x in t['trips'] if id(x) not in shared and len(said(x))>3]
            for x in own: k=len(said(x)); v+=(k if x['direction']==d else -k) if (x['_x'][0]>t['_g'][4][0])==side else .3*(-k if x['direction']==d else k)
            return v>0 if own else None      # None: a table with no column that is its alone
        for l,p,r,q in both:
            u,v=fits(l,True,p['direction']),fits(r,False,q['direction'])
            if False in(u,v) and u!=v: drop.append((r,q) if v is False else (l,p))
        for t,x in drop:
            if any(x is z for z in t['trips']): t['trips']=[z for z in t['trips'] if z is not x]; gone.append((t['id'],x['column'],x['direction']))
        if not drop: break
    if gone: print('COLUMNS OF THE TABLE BESIDE',n,gone)
    left=[(p,q) for l,p,r,q in both if any(p is z for z in l['trips']) and any(q is z for z in r['trips'])]      # the print does not tell: the map will (claimed in mend.py)
    for k,(p,q) in enumerate(left):
        for x in(p,q): x.setdefault('twice',[]).append(k)
    return [t for t in out if 'error' in t or t['trips']]
def merge(out):
    """a table printed in stacked bands (same station column, no number of its own) continues the band above"""
    keep=[]; town=lambda x:[re.sub('[^a-z]','',c['stop'].lower())[:6] for g in x['segments'] for c in g if c['time']]
    def back(y,x):      # the lower band runs back over the towns of the upper one: those are the trains home, not the same train
        a,b=town(y),town(x); q=[z for z in dict.fromkeys(b) if z and z in a]; r=[a.index(z) for z in q]
        return len(q)>2 and sum(u>v for u,v in zip(r,r[1:]))>=.8*(len(r)-1) and (len(q)>3 or len(q)==len(set(b)))
    def other(y,x):      # three towns or more in both, never at the same time: another train of the same line (Seattle 4:00 PM and, below it, Seattle 11:30 PM), whose black heading was not read
        a,b=(defaultdict(set) for _ in'ab')
        for d,z in((a,y),(b,x)):
            for g in z['segments']:
                for c in g:
                    if c['time'] and (n:=re.sub('[^a-z]','',c['stop'].lower())[:6]): d[n].add(c['time'])
        q=[n for n in a if n in b]; return len(q)>2 and sum(bool(a[n]&b[n]) for n in q)<.34*len(q)
    def wait(x,y):      # the minutes from the last time of the upper part to the first of the lower one, the way the train runs
        a,b=(x,y) if x['direction']=='down' else (y,x); l,m=([c['time'] for g in z['segments'] for c in g if c['time']] for z in(a,b)); at=lambda h:int(h[:2])*60+int(h[3:])
        return (at(l[0])-at(m[-1]))%1440 if l and m else 1440
    def on(x,y):      # train x begins below train y, within an hour and a quarter of its last time, and at other towns: the second half of the same column
        return abs(y['_x'][0]-x['_x'][0])<9 and y['direction']==x['direction'] and len(({*town(x)}&{*town(y)})-{''})<2 and wait(x,y)<=75
    def under(t,k):      # the names of both in one column, or, without a heading, in a part of it, and nearly every train goes on from one of the upper band: then a figure read as its number is none
        g,h=t['_g'],k['_g']; l,r=(abs(h[4][i]-g[4][i])<8 for i in(0,1)); d=g[2]-h[3]
        if l and r and -6<d<40: return True
        if (l or r) and -12<d<60 and not t['title'] and not t['table'] and len(t['trips'])>2 and sum(any(on(x,y) for y in k['trips']) for x in t['trips'])>=.8*len(t['trips']):
            for x in t['trips']: x['number']=None if any(on(x,y) for y in k['trips']) else x['number']
            return True
    for t in sorted([t for t in out if 'error' not in t],key=lambda t:t['_g'][2]):
        g=t['_g']; p=next((k for k in keep[::-1] if under(t,k)),None)
        if p and t['table'] in(None,p['table']) and not (t['title'] and t['title']!=p['title']):
            for x in t['trips']:
                q=next((y for y in sorted(p['trips'],key=lambda y:not on(x,y)) if abs(y['_x'][0]-x['_x'][0])<9 and y['direction']==x['direction'] and x['number'] in(None,y['number']) and (x['number'] or wait(x,y)<=480) and not back(y,x) and not other(y,x)),None)
                if q:
                    q['segments']=q['segments']+x['segments'] if x['direction']=='down' else x['segments']+q['segments']; q['confidence']=max(q['confidence'],x['confidence'],key=RANK.index)
                    if 'flag_stops_untimed' in x: q.setdefault('flag_stops_untimed',[]).extend(x['flag_stops_untimed'])
                else: p['trips'].append(x)
            p['stops']+=t['stops']; p['_g']=(min(p['_g'][0],g[0]),max(p['_g'][1],g[1]),p['_g'][2],g[3],p['_g'][4])
        else: keep.append(t)
    for t in keep:   # an inferred number that collides with another table on the page is not trustworthy
        if t.get('table_number_inferred') and any(o is not t and o['table']==t['table'] and o['title']!=t['title'] for o in keep): t['table']=None
    for t in keep:
        t.pop('_g'); [(x.pop('_x'),x.pop('_at')) for x in t['trips']]
        for k in [k for k in t if t[k] is None and k in('table_number_inferred',)]: t.pop(k)
    return keep+[t for t in out if 'error' in t]
DN=['sun','mon','tue','wed','thu','fri','sat']
def daymask(s):
    """'Tuesday, Thursday and Saturday' / 'daily, except Sunday' -> set of days (0=Sunday), or None if the note says anything else"""
    s=re.sub(r'[^a-z]','',s.lower().replace('week-days','weekdays')); s=re.sub(r'^(runs?|operates?|trainruns?)','',s); w=r'(?:mon|tues|wednes|thurs|fri|satur|sun)days?'
    q=re.fullmatch(rf'(dail[yv]|weekdays?)?(except)?((?:{w}|and|holidays?)*)(only)?',s)
    if not q or not(q[1] or q[3]): return None
    L={i for i,d in enumerate(('sun','mon','tues','wednes','thurs','fri','satur')) if re.search(d+'day',q[3])}
    if q[2]: return (set(range(7)) if (q[1] or '')[:1]!='w' else set(range(1,7)))-L if L or 'holiday' in q[3] else None
    if q[1]: return None if L else set(range(7)) if q[1][0]=='d' else set(range(1,7))
    return L or None
def dayname(L):
    n=len(L); return 'daily' if n==7 else 'except_'+('sunday','monday','tuesday','wednesday','thursday','friday','saturday')[next(i for i in range(7) if i not in L)] if n==6 else ('sunday','monday','tuesday','wednesday','thursday','friday','saturday')[min(L)]+'_only' if n==1 else '_'.join(DN[i] for i in (1,2,3,4,5,6,0) if i in L)
LONG=dict(Mon='Monday',Tue='Tuesday',Tues='Tuesday',Wed='Wednesday',Thu='Thursday',Thur='Thursday',Thurs='Thursday',Fri='Friday',Sat='Saturday',Sun='Sunday')
def inwords(s):
    """'daily, except Sat, and Sun.; k Sat. only' in whole words, and the little letters that were read with an accent"""
    s=re.sub(r'(?<![A-Za-z]{2})(Mon|Tues?|Wed|Thur?s?|Fri|Sat|Sun)(?![a-z])[.,]?(?=\s*(?:only|and|or|[;:,&]|\.?\s*(?:;|$)))',lambda k:LONG[k[1]]+' ',s); s=re.sub(r'(?i)satur+day','Saturday',s); s=re.sub(r'\b([dD])al+y\b',r'\1aily',s)
    return re.sub(r'(^|[;.:]\s*)([àáâä])(?=\s?(?:daily|[A-Z]))',r'\1a',s)
def footnotes(m):
    """letters explained at the foot of the page: 'b Monday, Wednesday and Friday;' -> {'b':'mon_wed_fri'}"""
    T=sorted(m['text'],key=lambda t:t[1]); used=set(); out={}; bad=set()
    for i,t in enumerate(T):
        if i in used or not re.search(r'(?i)day|daily|\b(?:sat|sun|mon)\b|[a-z§]\W?S(?:at|un)\b',t[4]): continue
        s=t[4]; cur=t; j=i
        for _ in range(9):      # follow the paragraph down its column
            nx=next((k for k in range(j+1,min(len(T),j+60)) if abs(T[k][0]-cur[0])<26 and 8<T[k][1]-cur[1]<30),None)
            if nx is None: break
            used.add(nx) if re.search(r'(?i)day|daily',T[nx][4]) else 0; s+=' '+T[nx][4]; cur=T[nx]; j=nx
        s=inwords(re.sub(r'-\s+(?=[a-z])','',s))
        for x in re.split(r'[;.:]',s):
            q=re.match(r'^\W*?([a-z*†‡§¶])[\s"\'’]*(?=[A-Z]|daily|except|runs|week)(.*)$',x.strip())
            if not q: continue
            L=daymask(q[2])
            if L:
                v=dayname(L)
                if out.setdefault(q[1],v)!=v: bad.add(q[1])
    # k is Saturday only on every one of the 126 pages that say what it is. The letter in front of a note is often lost: 'Saturday only;'
    said={q[1] for t in T for q in re.finditer(r'(?:^|[;.]\s*)\W*([a-z])\s?(?=stops|arr|by |change|runs holidays|trains|will |leave)',t[4])}; [out.pop(k) for k in said if out.get(k)=='saturday_only' and k!='k']      # 'k Sat. only' read as e, where e stops only to leave passengers
    if 'k' not in out and 'k' not in bad and not any(re.search(r'(?:^|[;.:]\s*)\W*k\W{0,2}(?=[A-Z][a-z]|[a-z]{3})',t[4]) for t in T): out['k?']='saturday_only'      # used only where the column has no other sign of its days
    return {k:v for k,v in out.items() if k not in bad}
LATER=re.compile(r'(?i)for prior schedules?,? see page')      # 'Schedules this page effective April 25; for prior schedules, see page 568.': the same trains at a later date. publish.py leaves such a page out, or two timetables of one train would be joined into one that never ran
LIM=re.compile(r'(?:^|[;.]\s*)\W*([a-z†‡§¶])\W{0,3}\s*(?=(?:Trains? )?(?:No\. ?\d+ )?(?:will )?[Ss]tops?)')
def limits(m):
    """letters for stops that serve only one way: 'c Stops only to receive passengers.' -> {'c':'receive_only'}. One that is for both says nothing."""
    T=[t for t in m['text'] if t[4].strip()]; out={}; bad=set()
    for t in T:
        if not LIM.search(t[4]): continue
        s=t[4]; y=t[3]; h=max(8,t[3]-t[1])
        for _ in range(3):      # the lines below it, to the end of the sentence
            if re.search(r'\.\s*$',s): break
            n=[u for u in T if u is not t and -.6*h<u[1]-y<.9*h and abs(u[0]-t[0])<60 and u[1]>t[1]+.4*h]
            if not n: break
            u=min(n,key=lambda u:abs(u[1]-y))
            if LIM.match(u[4]): break
            s=s[:-1]+u[4] if s.endswith('-') else s+' '+u[4]; y=u[3]
        q=list(LIM.finditer(s))
        for i,k in enumerate(q):
            x=s[k.end():q[i+1].start() if i+1<len(q) else len(s)]; x=re.split(r'(?<=[a-z])\.\s',x)[0]
            on=re.search(r'(?i)rec.{0,2}[ie]*v|\btake|entrain|pick ?up',x); off=re.search(r'(?i)disch|let ?of|detrain|to ?leave',x); v='receive_only' if on and not off else 'discharge_only' if off and not on else None
            if out.setdefault(k[1],v)!=v: bad.add(k[1])
    return {k:v for k,v in out.items() if v and k not in bad}
def one(n):
    m=A.load(n); NOTE_=footnotes(m) if n.startswith('rail') else {}; LIM_={k:v for k,v in limits(m).items() if k not in NOTE_} if n.startswith('rail') else {}; book=n.split('_')[0]; mast=masthead(m); out=[]; mixed=book=='rail' and any(re.search(r'\bM\W{0,3}Mixed',str(x[4])) for x in m['text'])      # the Canadian lines print an M over their mixed trains
    look=busdays.reader(m,A.source(n),dayname,days) if book=='bus' and (A.RAW.parent/'pages'/f'{A.source(n)}.jpeg').exists() else None
    every=sorted(A.tables(m),key=lambda t:bool(t.get('late')))
    for i,t in enumerate(every):      # those last that an earlier version did not find: printed_heads.py and corrections.txt know a table by its number
        A.whole(m,t,n); A.level(m,t); A.surer(m,t); A.unnamed(m,t); t['plain']=n in PLAIN; t['m_mixed']=mixed; heads=HEADN(n,t,every) if book=='rail' else []; A_=headnums.level(t) if book=='rail' else None; spare=headnums.lift(t,heads) if book=='rail' else {}
        try: rows,T=A.build(t,m['pitch'],book=='rail',() if t.get('across') else HL.get(n,()))
        except Exception as e: out.append(dict(id=f'{n}_{i}',error=repr(e))); continue
        if not T: continue
        seen=dict(HEAD.get(f'{n}_{i}',{})); over=seen.pop('days',()); named=seen.pop('names',{}); meta={**table_meta(t,rows,m,book,mast),**t.get('meta',{}),**seen}; trips=[]
        for r in rows:
            for k_,v_ in named.items():
                if r['name'] and r['name'].startswith(k_): r['name']=v_ or ''; r['out']=v_ is None
        if book=='rail' and (heads or spare):
            y_=lambda c:min([e[6][1] for q in c['sec'] for e in q['seq']] or [0]); first={ci:min(y_(c) for c in T if c['ci']==ci) for ci in {c['ci'] for c in T}}      # the number over a column is that of its first train, however far down that one starts
            lines=[y-6 for y in A.midrows(t,m['pitch'])]; at=[v[0] for c in T for v in c['top'] if v[2]>.8 and v[0]>t['y0']+100]; lines+=[y for y in at if sum(abs(o-y)<5 for o in at)>2]
            x_=lambda c:t['cols'][c['ci']]['x'][0]; low=lambda c:not any(o is not c and abs(x_(o)-x_(c))<15 and y_(o)<y_(c) for o in T) and not any(abs(v[0]-y)<m['pitch'] for v in c['top'] for y in lines) and not any(re.search(r'\d-\d',v[1]) or re.search(r'\d.*\d',v[1]) and any(6<z[1]-v[0]<2.7*m['pitch'] and (A.AP.match(z[4]) or A.kind(z[4])) for z in t['cols'][c['ci']]['cells']) for v in c['top'])      # letters of sideways print over the A M: the number at the head of the column is still its own
            z=[(t['cols'][c['ci']]['x'][0],c['run'],c['top'],not c['inside'] and (not c['top'] or min(v[0] for v in c['top'])<t['y0']+100 or bool(low(c))) and bool(c['run'] or y_(c)<=max(first[c['ci']],t['y0']+150))) for c in T]
            for c,(x_,r_,_,top_),v in zip(T,z,headnums.settle(z,heads,spare,A_,t['y0'],[w[:5] for w in m['text'] if t['y0']-75<w[1] and w[3]<t['y0']+12 and len(re.findall('[A-Za-z]',str(w[4])))>7])):
                if v and v!='-'.join(x.strip(' -–') for x in r_):
                    if os.environ.get('HEADS'): print('HEADS',n,round(x_),round(t['y0']),'|',*r_,'|',v,'|',top_)
                    c['run']=[v]
        for c in T:
            d,dp=days(c['days'] if n[0]=='b' else [x_ for x_ in c['days'] if x_.replace(' ','').strip(',:;.')!='SO'])      # only the bus guide writes SO for Sundays. In the rail guide it was a letter or two of a name: the John Wilkes and the Liberty Limited run daily
            if d is None and look: d,dp=look(t['cols'][c['ci']]['cells'],m['pitch']) or (None,None)
            for a_,b_,v_ in over:
                if a_<=t['cols'][c['ci']]['x'][0]<b_: d,dp=v_,'heading'
            segs=[]; bad=0; n_t=0; cost=0; low=0; unc=0
            for q in c['sec']:
                if not q['sol']: bad+=1; segs.append([dict(stop=rows[e[0]]['name'],printed=e[3],time=None) for e in q['seq']]); continue
                sol,k=q['sol']; cost+=k; calls=[]; base=sol[0][1]//1440; prev=None
                for e,(mk,v) in zip(q['seq'],sol):
                    r=rows[e[0]]
                    if r.get('out'): continue
                    role=r['role'][1 if c['up'] and r['role'][1] else 0]; x=dict(stop=r['name'],printed=e[3],time=f'{v//60%24:02}:{v%60:02}')
                    if v//1440>base: x['day_offset']=v//1440-base
                    if role: x['type']='arrive' if role=='ar' else 'depart'
                    if c['by'] and (w_:=[v_ for y_,v_ in c['by'] if y_<(e[6][1]+e[6][2])/2]) and w_[-1]: x['by']=w_[-1]      # by bus, or by ferry
                    if c['kinds'] and (w_:=[v_ for y_,v_ in c['kinds'] if y_<(e[6][1]+e[6][2])/2]) and w_[-1]: x['kind']=w_[-1]
                    k0=mk.replace('#','').strip(); nt=k0.split('~')[1] if '~' in k0 else None; k0=k0.split('~')[0]
                    if '#' in mk: x['rest_or_meal_stop']=True
                    if k0: x['mark']=k0
                    if nt in ('f','F'): x['stop_type']='flag'
                    elif nt: x['note']=nt
                    if k0[:1] in('f','£'): x['stop_type']='flag'
                    if book=='rail':
                        g_=e[6][6].get('sign') if len(e[6])>6 else None; g_=g_[0] if g_ and (g_[1]>.8 or (g_[1]>.45 and (g_[0] in NOTE_ or g_[0] in LIM_))) else None
                        if g_=='-' and k0[:1] not in '*†‡§¶': k0='' if len(k0)<2 else k0
                        elif g_ and g_!='-': k0=g_; x['mark']=g_
                        if not k0: x.pop('mark',None)
                        if k0 and k0[0] in LIM_: x['stop_type']=LIM_[k0[0]]
                        if d is None and k0 and (not segs or len(calls)<3):
                            if k0[0] in NOTE_: d,dp=NOTE_[k0[0]],k0
                            elif k0[0] in '*†‡§¶': d,dp=MARK[k0[0]],k0
                    elif d is None and k0[:1] in MARK and not calls: d,dp=MARK[k0[0]],k0
                    if prev is not None and (v<prev or v-prev>420): bad+=1
                    prev=v; n_t+=1; nr=e[6][6] if len(e[6])>6 else None; low+=e[4]<.75
                    if (nr['p']<.45 or nr['kind']!=0) if nr else e[4]<.6: x['uncertain']=True; unc+=1      # hard to read on the scan: shown, but flagged
                    calls.append(x)
                segs.append(calls)
            fl=[dict(stop=rows[e[0]]['name'],stop_type='flag',time=None) for e in c['flags'] if rows[e[0]]['name']]
            anch=sum(bool(q['anch']) for q in c['sec']); un=sum(not x['stop'] for s in segs for x in s)
            conf='high' if not bad and cost<=.6*len(segs)+.12*n_t and low<=.1*n_t and anch and not un and unc<=.1*n_t else 'medium' if bad<=1 and cost<=4*len(segs)+.4*n_t and un<=1 else 'low'
            if book=='rail':
                off=sorted(abs((e[6][1]+e[6][2])/2-rows[e[0]]['y'])/m['pitch'] for q in c['sec'] for e in q['seq']); lev=bool(off) and off[len(off)//2]<.25 and off[int(.9*(len(off)-1))]<.45      # do the times sit level with the station names?
                strong=[len(e[6])>6 and e[6][6]['kind']==0 and e[6][6]['p']>.7 and e[2] is not None for q in c['sec'] for e in q['seq']]; sure=bool(strong) and sum(strong)>=.9*len(strong)
                if conf=='high' and not lev: conf='medium'
                elif conf!='high' and lev and sure and anch and not un and all(q['sol'] for q in c['sec']) and bad<=max(1,.12*n_t): conf='high'      # every figure clear; the order is unusual because connections are printed in the column
                elif conf=='low' and lev and sum(strong)>=.75*len(strong): conf='medium'
                if n_t and unc>.5*n_t and len(set(strong))<2 and not any(strong) and not(n_t>3 and any(q['anch'] is True for q in c['sec']) and sum(bool(A.CLEAN.fullmatch(e[3].strip())) for q in c['sec'] for e in q['seq'])>=.8*sum(len(q['seq']) for q in c['sec'])): (print("DROP",n,c["ci"],[(e[3],round(e[6][6]["p"],2) if len(e[6])>6 else None) for q in c["sec"] for e in q["seq"]][:7]) if os.environ.get("SHOW") else 0); continue      # not a timetable column at all
                if conf=='high':      # a time left over right next to this train's stops: the column may sit one line off
                    ys=[(e[6][1]+e[6][2])/2 for q in c['sec'] for e in q['seq']]
                    if ys and any(min(ys)-1.8*m['pitch']<y<max(ys)+1.8*m['pitch'] for y in c.get('lost',())): conf='medium'
            if c['fused'] and conf=='high' and book!='rail': conf='medium'
            tr=dict(number=re.sub(r'(?<!\d)(\d+)(?:-\1)+(?!\d)',r'\1','-'.join(x.strip(' -–') for x in c['run'])) or None,days=d,days_printed=dp,direction='up' if c['up'] else 'down',confidence=conf,segments=[s for s in segs if s])
            tr['_x']=t['cols'][c['ci']]['x']; tr['column']=round(tr['_x'][0]); tr['_at']=[(e[6][1]+e[6][2])/2 for q in c['sec'] for e in q['seq'] if e[1]]      # pieces of one printed column
            ys_=[(e[6][1]+e[6][2])/2 for q in c['sec'] for e in q['seq']]
            z=[v for v in COLN().get(n,()) if abs(v[0]-tr['column'])<3 and min(v[2],t['y1'])-max(v[1],t['y0'])>.8*(v[2]-v[1]) and (not ys_ or min(ys_)<v[2] and max(ys_)>v[1])]      # the table may since have been joined with the one below
            if d is None and 'k?' in NOTE_ and next((c_.get('mark') for g_ in segs for c_ in g_ if c_.get('time')),None)=='k': d=NOTE_['k?']; tr.update(days=d,days_printed='k')
            if d is None and book=='rail' and (d_:=COLD(n,t,c,T)): tr.update(days=d_,days_printed='sideways')
            if book=='rail' and (k_:=COLD(n,t,c,T,'kinds')) and not any('kind' in c_ or 'by' in c_ for g_ in segs for c_ in g_):
                for g_ in segs:
                    for c_ in g_: c_.update({'by':'bus'} if k_=='bus' else {'kind':k_})
            if z: v=min(z,key=lambda v:(v[4]!='heading',v[1])); tr['train_name']=v[3]; tr['_by']=(v,min(ys_,default=0),max(ys_,default=0))
            if fl: tr['flag_stops_untimed']=fl
            if c['line']: tr['line']=c['line']
            trips.append(tr)
        one_name(trips)
        if sum(len(r['name'])>2 for r in rows)<2: continue
        out.append(dict(id=f"{n}_{i}",_g=(t['x0'],t['x1'],t['y0'],t['y1'],t['sx']),**meta,stops=[r['name'] for r in rows if len(r['name'])>2 and not A.SEC.search(r['raw'])],trips=trips))
    again(n,out); out=merge(neighbours(n,out))
    pg=int(n.split('_')[1]); doc=dict(**BOOK[book],pdf_page=pg,**({'later':True} if any(LATER.search(t[4]) for t in m['text']) else {}),sideways=n.endswith('_r'),masthead=mast,**({'clock':w} if (w:=clocks.page([x[4] for x in m['text'] if isinstance(x[4],str)])) else {}),tables=out)
    if not out: (OUT/f'{n}.json').unlink(missing_ok=True)      # generated earlier, now empty
    if out: OUT.mkdir(parents=True,exist_ok=True); (OUT/f'{n}.json').write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    return n,doc
def init():
    global HL,OPS; HL=json.load(open(R/'work/hlines.json')); p=R/'work/operators.json'; OPS=json.load(open(p,encoding='utf8')) if p.exists() else []
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); init(); N=sys.argv[1:] or [p.stem for p in sorted(A.RAW.glob('*.json')) if not p.stem.endswith('_u')]; from collections import Counter; C=Counter(); K=Counter()
    A.KNOWN()      # written once, before the processes start
    with ProcessPoolExecutor(int(os.environ.get('W','10')),initializer=init) as e:
        for n,d in e.map(one,N,chunksize=4):
            for t in d['tables']:
                C['tables']+=1; C['error']+='error' in t
                if 'error' in t: print(t); continue
                for k in('table','title','effective','timezone','operator'): C[k]+=t[k] is not None
                if len(N)<14: print(n,{k:t[k] for k in('table','title','effective','timezone','operator','operator_from')},Counter(x['confidence'] for x in t['trips']))
                for x in t['trips']: K[n[:4]+x['confidence']]+=1; K['days']+=x['days'] is not None; K['number']+=x['number'] is not None; K['trips']+=1
    print(len(N),'views',dict(C)); print(dict(K))

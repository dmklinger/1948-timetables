"""The train numbers over the columns, read on their own. Where a rule stands between the numbers and the times, or the numbers stand in two lines (33-47-63), read_page.py leaves them out.
Every column of every rail table: the strip over its first times is cut into lines, and the lines that are a number go to work/headnums.json as [left edge, top of the table, bottom, [[y, number, certainty], ...]].
finalize.py takes them for a column without a number. A column headed "Bus.", "Mixed" or "Motor" has a line with that word instead."""
import json,re,sys,time,pathlib
from collections import Counter
R=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'tools'))
import assemble as A
UP=135      # how far over the table the numbers may stand
AMPM=re.compile(r'(?i)^\W*[AP]\W?M\W*$'); WORD=re.compile(r'(?i)^\W*(bus|mix|motor|fr(?=t|eight))(?:es|ed|t|eight)?\W*$'); SAID=dict(bus='Bus',mix='Mixed',motor='Motor',fr='Freight')
def level(t):
    """(the line of the train numbers, the line of A M and P M below it), or None. The guide prints the numbers over A M and P M and the times below it, so that 126 on that line is no 1:26, though it could be one"""
    top=lambda l:max(((sum(abs(v-u)<=5 for v in l),-u) for u in l),default=(0,0)); C=[sorted((q for q in c['cells'] if q[1]<t['y0']+80),key=lambda q:q[1]) for c in t['cols'] if c['x'][1]-c['x'][0]<95]
    n,m=top([y for l in C if (y:=next((q[1] for q in l if AMPM.match(q[4])),None)) is not None]); m=-m
    if not n: return None
    k,y=top([q[1] for l in C for q in l if q[1]<m-9 and re.fullmatch(r'\D{0,4}\d[\d -]{0,7}\D?',q[4].strip())]); y=-y
    return (y,m) if k>=max(2,(.3 if n>=max(2,.2*len(C)) else .5)*len(C)) else None      # where few columns begin at the head of the table, more of them must show the line
def lift(t,rows):
    """takes the numbers out of the times of a table and writes "Bus." where a column says so. -> {left edge: [(height, number)]}, what was taken out"""
    out={}; at=level(t); seen=heights(rows)
    for c in t['cols']:
        x=c['x'][0]; r=[v for o in rows if abs(o[0]-x)<2 for v in o[3]]
        if at:
            for q in [q for q in c['cells'] if abs(q[1]-at[0])<=7 and len(q)>6 and q[6]['kind']==0]:
                c['cells'].remove(q)
                if re.fullmatch(r'\W?\d{1,4}\W?',s:=A.three(q[4].strip(),q)): out.setdefault(x,[]).append((q[1],re.sub(r'\D','',s),q[6]['p']))
        for b,s,p in r:
            if not WORD.match(s) or p<.6 or b<=t['y0']-12 or at and abs(b-at[0])>26 or any(WORD.match(q[4]) for q in c['cells']) or s=='Bus' and (seen and any(DIGIT(v) and abs(v[0]-seen)<=12 for v in r) or at and abs(b-at[0])>16): continue
            c['cells'].append([c['cells'][0][0] if c['cells'] else 0,b,b+12,1.,s+'.',0.]); c['cells'].sort(key=lambda q:q[1])
    return out
def strips(stem):
    import cv2,numpy as np,assemble as A,read_page as RP
    stem=A.source(stem); f=R/'work/pages'/(re.sub('_r$','',stem)+'.jpeg')      # a page that was read again has its own picture
    if not f.exists(): return []
    m=A.load(stem); T=A.tables(m); P=m['pitch']; g=cv2.imread(str(f),0)
    if stem.endswith('_r'): g=RP.turn(g,stem)
    g,_=RP.deskew(g); H,W=g.shape; out=[]
    for t in T:
        end=lambda o:min(o['y1'],max([x[2]+2 for c in o['cols'] for x in c['cells'] if (x[6]['kind']==0 and x[6]['p']>.6 if len(x)>6 else A.times(x[4]))] or [o['y1']]))      # its last line of times: the numbers of this table can stand over the cut between the two
        over=max([0]+[end(o) for o in T if o is not t and o['y1']<=t['y0']+5 and min(o['x1'],t['x1'])-max(o['x0'],t['x0'])>40])      # the table above ends there
        first=sorted(min(f) for c in t['cols'] if len(f:=[x[1] for x in c['cells'] if len(x)>6 and x[6]['kind']==0 and x[6]['p']>.6])>1); base=next((v for v in first if sum(abs(u-v)<=6 for u in first)>2),0)      # the first line of times; a number with a sign beside it may pass for a time
        head=level(t); W=[]
        for c in t['cols']:
            x0,x1=c['x'][:2]
            if not 20<x1-x0<(150 if head else 95): continue
            fig=sorted(x[1] for x in c['cells'] if (len(x)>6 and x[6]['kind']==0 and x[6]['p']>.6 if not c.get('loose') else A.times(x[4]) and x[1]>t['y0']+40))
            if head: fig=[y for y in fig if y>head[1]-6]
            if len(fig)<2: continue
            W.append((c['x'][0],x0,x1,int(max(over,t['y0']-UP,0)),int(head[1]-1 if head else min(max(fig[0],base),t['y0']+60)),t['y0'],t['y1']))
            if 'whole' in c: W.append((x0,*c['whole'],*W[-1][3:]))      # one number over two halves: 98 is neither 9 nor 8
        A.level(m,t); A.surer(m,t)
        W+=[(c['x'][0],*c['x'][:2],int(y)-22,int(y)+22,y,y) for y in A.midrows(t,P) for c in t['cols'] if 20<c['x'][1]-c['x'][0]<95]      # the numbers of the next block, inside the table: a row of their own, whose top and bottom are that line
        for key,x0,x1,a,b,y0,y1 in W:
            e0=max(0,int(x0)-13); im=g[a:b,e0:int(x1)+14]
            if im.shape[0]<12 or im.shape[1]<15: continue
            q=(im<min(170,.5*(float(np.median(im))+float(im.min())))).astype(np.uint8); v=cv2.morphologyEx(np.pad(q,((20,20),(0,0))),cv2.MORPH_OPEN,np.ones((18,1),np.uint8))[20:-20]; q[cv2.dilate(v,np.ones((1,3),np.uint8))>0]=0      # an upright rule, also where a sign touches it
            z_=v[-60:]; rule=np.flatnonzero((z_>0).sum(0)>=.6*len(z_)); l,r=int(x0)+1-e0,int(x1)-e0; near=lambda u:[k for k in rule if abs(k-u)<=13]      # the column ends at the rules that stand here: far down the page they drift
            l=max((k for k in near(l) if abs(k-min(near(l),key=lambda k:abs(k-l)))<=3),default=l-1)+1; r=min((k for k in near(r) if abs(k-min(near(r),key=lambda k:abs(k-r)))<=3),default=r); q=q[:,l:r]; im=im[:,l:r]
            if q.shape[1]<15: continue
            im=np.where(cv2.dilate(q,np.ones((5,5),np.uint8))>0,im,int(np.median(im))).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(q)
            for i in range(1,n):      # rules, and specks
                if st[i][3]>26 or st[i][2]<4 and (st[i][0]<2 or st[i][0]+st[i][2]>q.shape[1]-2) or st[i][2]>.75*q.shape[1] or st[i][4]<8: q[lab==i]=0
            top=y0-12-a; S=[i for i in range(1,n) if st[i][1]>=top and q[lab==i].any()]      # a name printed sideways at the edge of the column, The Trail Blazer beside 76
            for side in (0,1):
                e=[i for i in S if (st[i][0]+st[i][2]<=20 if not side else st[i][0]>=q.shape[1]-20)]
                e.sort(key=lambda i:st[i][1]); near=all(st[j][1]-st[i][1]-st[i][3]<=7 for i,j in zip(e,e[1:]))
                if len(e)<3 or not near or max(st[i][1]+st[i][3] for i in e)-st[e[0]][1]<30: continue
                edge=max(st[i][0]+st[i][2] for i in e) if not side else min(st[i][0] for i in e)
                if not any((edge-6<st[i][0]<edge+6 if not side else edge-6<st[i][0]+st[i][2]<edge+6) for i in S if i not in e): q[np.isin(lab,e)]=0
            ink=q.sum(1)>0; ys=np.flatnonzero(ink); L=[]
            if not len(ys): continue
            s=p=ys[0]
            for y in ys[1:]:
                if y-p>1: L.append((s,p)); s=y
                p=y
            L.append((s,p)); k=[]
            for s,p in L:
                if not 8<=p-s+1<=21: continue
                xs=np.flatnonzero(q[s:p+1].sum(0)); cut=cv2.copyMakeBorder(im[max(0,s-3):p+4,max(0,xs[0]-4):xs[-1]+5],0,0,4,4,cv2.BORDER_CONSTANT,value=int(np.median(im)))
                if xs[-1]-xs[0]>=(2 if p-s>8 else 4): k.append((a+int(s),np.ascontiguousarray(cut)))
            if k: out.append((round(key),round(y0),round(y1),k))
    return out
DIGIT=lambda v:bool(re.search(r'\d',v[1]))
def heights(rows):
    """the height on which the numbers of one table stand (rows of headnums.json); None where they show none; 0 for lines of times"""
    Y=[(k,y) for k,r in enumerate(rows) for y,s,p in r[3] if p>=.85 and re.search(r'\d',s)]; n,l=max(((len({k for k,y in Y if abs(y-l)<=7}),l) for _,l in Y),default=(0,0))
    if n<max(1,min(2,len(rows)),.5*len(rows)): return None
    return 0 if 2*sum(sum(len(s)>2 and '-' not in s and abs(y-l)<40 for y,s,p in r[3] if p>.5)>2 for r in rows)>len(rows) else l
def one(got,page,l,y0):
    """The number of one column: got = the lines [height, text, certainty] the reader of the headings saw, page = [(height, text, certainty)] read with the times, l = the height of the numbers, y0 = the head of the table. Each line is taken from
    whoever saw it better. Lines at the usual distance are one number in several lines, 162- over 956, which stands with its middle on that height; further apart they need a hyphen, or are two trains"""
    L=[]
    for y,s,p in sorted(v for v in got if DIGIT(v) and v[2]>=(.5 if abs(v[0]-l)<=3 else .8)):
        s=re.sub(r'^(N[0Oo]|[BD])(?=\d)','',s)
        if L and y-L[-1][0]<=6: L[-1]=max(L[-1],[y,s,p,False],key=lambda q:q[2])
        else: L.append([y,s,p,False])
    seen=L[:]
    for y,s,p in page:
        s=re.sub(r'[^\dA-Za-z-]','',s.replace('–','-')); d=s.strip('-'); q=min(L,key=lambda q:abs(q[0]-y),default=None); r=q and q[1].strip('-'); off=abs(q[0]-y) if q else 99
        if not DIGIT((0,d)) or 8<off<=11 or q and off>8 and (p<.8 and '-' not in s and not(q[1][-1]=='-' and y>q[0]) or re.search('[A-Za-z]',d)): continue      # one line cut in two, half a line off; or dust
        if off>8: q=[y,d,p,False]; L.append(q)
        elif r!=d and r.replace('-','')!=d and d[0]!='0' and (q[2]<.985 and (p>=.8 or p>q[2]) or d.startswith(r) and d!=r+'1' and (p>=.8 or '-' in d)): q[1]=d+'-'*(q[1][-1]=='-')
        q[3]=s[0]=='-'
        if s[-1]=='-' and q[1][-1]!='-': q[1]+='-'
    L=[q for q in sorted(L) if q[1].strip('-0')]; cut=[None]+[0 if b[0]-a[0]>36 else 25 if a[1][-1]=='-' or b[3] or 13<b[0]-a[0]<=18 and a[1]!=b[1] and all(q[2]>=(.8 if q in seen else .98) for q in(a,b)) else -30 if b[0]-a[0]<28 else 0 for a,b in zip(L,L[1:])]+[0]; best=(26,'')
    loose=[None]+[a[1][-1]!='-' and not b[3] for a,b in zip(L,L[1:])]
    for i in range(len(L)):      # cut: what it costs to part two lines, or, below 0, to join them
        for j in range(i,len(L)):
            if j>i and not cut[j] or sum(loose[k] for k in range(i+1,j+1))>2: break
            c=abs((L[i][0]+L[j][0])/2-l)+sum(max(0,-v) for v in cut[i+1:j+1])+max(0,cut[i] or 0)+max(0,cut[j+1])
            if c<best[0] and any(abs(q[0]-l)<=13 for q in L[i:j+1]): best=(c,'-'.join(q[1].strip('-') for q in L[i:j+1]))
    return best[1]
def settle(cols,rows,out,at,y0,over):
    """the numbers of one table: cols = [(left edge, the number read with the times, its lines [(height, text, certainty)], is that number the one at the head of the column)], rows = those of headnums.json, out = lift(), at = level(),
    y0 = the head of the table, over = the lines of text over it [left, top, right, bottom, text], whose figures are no train numbers: the 65 of "65-Lanigan and Gronlid". -> the number of each, or None to leave it as it is"""
    of=lambda x:[v for o in rows if abs(o[0]-x)<2 for v in o[3]]; own=lambda x,page:page+next((v for k,v in out.items() if abs(k-x)<2),[]); bare=lambda r:'-'.join(v.strip(' -–') for v in r)
    long=lambda v:len(v[1])>2 and '-' not in v[1]; stack=lambda v,l:long(v) and (sum(long(w) and 5<abs(w[0]-v[0])<37 for w in l)>1 or sum(long(w) and w[0]<y0-5 for w in l)>2)      # times under times
    high=[(o[0],v[0]) for o in rows for v in o[3] if v[0]<y0-5 and v[2]>=.8]; lone=lambda x,v,l:v[0]<y0-5 and any(18<w[0]-v[0]<30 and DIGIT(w) for w in l) and not any(abs(k-x)>60 and abs(y-v[0])<=5 for k,y in high)      # a title stands a little further off than the first half of a number
    rows=[[*r[:3],[v for v in r[3] if v[0]>y0-70 and not stack(v,r[3]) and not lone(r[0],v,r[3]) and not any(b-3<v[0]+7<d+3 and c>r[0]+50 and (a<r[0]+14 or a<r[0]+80 and str(s).startswith(v[1].strip('-'))) for a,b,c,d,s in over)]] for r in rows]
    l=heights(rows); sure=bool(l)
    if at and (not l or len(rows)<4 and abs(l-at[0])>14): l=at[0]
    if not l: l=(lambda v:v[len(v)//2] if v else None)(sorted(p[0][0] for x,_,p,head in cols if head and p))
    if not l: return [None]*len(cols)
    N=[one(g,own(x,page),l,y0) if (g:=[v for v in of(x) if DIGIT(v)]) and (own(x,page) or sure and not any(v[1]=='Bus' for v in of(x))) or not page and own(x,page) else '' for x,_,page,_ in cols]
    same=[n==bare(r) for (x,r,p,head),n in zip(cols,N) if head and n and len(r)==1 and '-' not in n and any(abs(v[0]-l)<13 for v in p)]
    if len(same)>2 and sum(same)<.6*len(same): return [None]*len(cols)      # another line than that of the numbers was taken
    return [n if n and head and n!=bare(r) else None for (x,r,p,head),n in zip(cols,N)]
def said(s):
    """what a line over a column says: a number ("No. 5", with a sign in front, "13-", and "N 36" of the New Canaan locals), or "Bus", "Mixed", "Motor", "Freight"; else nothing"""
    if (m:=WORD.match(s)): return SAID[m[1].lower()]
    s=re.sub(r'(?i)^\W*\w?n[o0]\b\W*(?=\d)|^\W*[AΔ△▲](?=\d)','',s); s=s.translate(str.maketrans('πOo','700')) if re.search(r'\d',s) else s
    z=re.fullmatch(r'[^\w]*((?:[NBD][ -]?)?\d{1,4}(?:\s*[-–—]\s*\d{1,4})*\s*[-–—]?)[^\w]*',s)
    return re.sub(r'^([NBD])\W',r'\1',re.sub(r'\s*[-–—]\s*','-',z[1]).strip()) if z else None
READER=[]
def rec(ims):
    import read_page as RP
    if not READER: READER.append(RP.OCR())
    return READER[0].rec([RP.prep(im) for im in ims])
def main(names):
    from concurrent.futures import ProcessPoolExecutor; import os,read_page as RP
    sys.stdout.reconfigure(encoding='utf8'); T0=time.time(); N=names or sorted(p.stem for p in (R/'work/raw').glob('rail_*.json') if not p.stem.endswith('_u'))
    with ProcessPoolExecutor(int(os.environ.get('W','10'))) as e: S=list(e.map(strips,N,chunksize=8))
    J=[(i,j,y,im) for i,s in enumerate(S) for j,(*_,k) in enumerate(s) for y,im in k]; print('columns',sum(map(len,S)),'lines',len(J),round(time.time()-T0),'s',flush=True)
    J.sort(key=lambda a:a[3].shape[1]/a[3].shape[0]); D={}
    with ProcessPoolExecutor(1 if __import__('torch').cuda.is_available() else 6) as e: X=[r for l in e.map(rec,[[im for *_,im in J[i:i+256]] for i in range(0,len(J),256)]) for r in l]
    for (i,j,y,_),r in zip(J,X):
        s=said(r[0] if r else '')
        if s: D.setdefault(N[i],{}).setdefault(j,[]).append([y,s,round(float(r[1]),2)])
    for d in D.values(): [v.sort() for v in d.values()]
    for n,d in D.items():      # a column that splits in two farther down: the number stands over both halves, or one stands over each
        same=lambda j:tuple(S[N.index(n)][j][:3]); num=lambda j:[re.sub(r'\D','',v[1]) for v in d.get(j,()) if DIGIT(v)]; at={}; [at.setdefault(same(j),[]).append(j) for j in range(len(S[N.index(n)]))]; gone=[]
        for j,k in [l for l in at.values() if len(l)==2]:
            pair=[num(i) for i,l in at.items() if len(l)==2 and i[1:]==same(j)[1:] and num(l[1])==num(k) for i in l[:1]]
            gone.append(j if num(k) and not any(a+b==w for w in num(k) for p in pair for q in pair for a in p for b in q) else k)
        [d.pop(j,None) for j in gone]
    f=R/'work/headnums.json'; old={k:v for k,v in json.load(open(f)).items() if k not in N} if names and f.exists() else {}      # single pages: the others stay
    json.dump({**old,**{n:[[*S[N.index(n)][j][:3],v] for j,v in d.items()] for n,d in D.items()}},open(f,'w'),separators=(',',':')); print('columns with a number',sum(map(len,D.values())),round(time.time()-T0),'s')
if __name__=='__main__': main(sys.argv[1:])

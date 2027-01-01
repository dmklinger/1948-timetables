"""cell_sheet.py OUT PAGE:LINE[:LINE2] ... - strips of the scan around given transcript lines, full table width, stacked; prints those lines of the transcript"""
import sys; sys.path[:0]=['tools','work']; import town_rows as W, transcript as T
from PIL import Image,ImageDraw
import statistics as st
from difflib import SequenceMatcher
out=sys.argv[1]; ims=[]
for a in sys.argv[2:]:
    n,l1,*r=a.split(':'); l1=int(l1); l2=int(r[0]) if r else l1+6
    P=T.load(W.DIR/f'{n}.txt'); C,_=W.raw(n); w,h=W.size(n); im=Image.open(f'work/pages/{n}.jpeg').convert('L')
    t=[t for t in P['tables'] if t['line']<=l1][-1]
    try: x0,y0,x1,y1=[float(v) for v in t['at'].split()[:4]]
    except Exception: x0,y0,x1,y1=0,0,1,1
    box=((x0-.03)*w,(y0-.03)*h,(x1+.03)*w,(y1+.03)*h); ys=[]
    for hd,side,col in T.columns(t):
        A=[(r_,f"{c['h']}{c['m']:02}") for r_,c in col if c and 'h' in c]; best=None
        for L in C.values():
            L=[z for z in L if box[0]<z[2]<box[2] and box[1]<z[0]<box[3]]
            B=[b for b in SequenceMatcher(None,[x[1] for x in A],[z[1] for z in L],False).get_matching_blocks() if b.size]; k=sum(b.size for b in B)
            if k and (best is None or k>best[0]): best=(k,B,L)
        if best and best[0]>=.5*len(A):
            for b in best[1]:
                for z in range(b.size):
                    ln=A[b.a+z][0]['line']
                    if l1-2<=ln<=l2+2: ys.append((ln,best[2][b.b+z][0]))
    by={}
    for l,y in ys: by.setdefault(l,[]).append(y)
    m=[st.median(v) for v in by.values()] or [y0*h,y1*h]
    c=im.crop((max(0,int(box[0])),max(0,int(min(m)-35)),min(w,int(box[2])),min(h,int(max(m)+35)))); s=1900/c.width; s=min(s,2.2); c=c.resize((int(c.width*s),int(c.height*s)),Image.LANCZOS)
    b=Image.new('L',(1900,c.height+26),255); b.paste(c,(0,26)); ImageDraw.Draw(b).text((4,6),a,fill=0); ims.append(b)
    print('##',a,t['id']); L=open(W.DIR/f'{n}.txt',encoding='utf8').read().split('\n')
    for k in range(l1-2,min(l2+2,len(L))): print(k+1,L[k][:230])
H=sum(i.height for i in ims); o=Image.new('L',(1900,H),255); y=0
for i in ims: o.paste(i,(0,y)); y+=i.height
o.save(out); print(o.size)

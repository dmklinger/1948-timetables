"""flip_sheet.py OUT FROM TO: strips of the columns listed in work/flips.txt (without first columns, whose rule the measurement takes for bold), to compare light and bold by eye"""
import sys,re; sys.path[:0]=['tools','work']; import town_rows as W, transcript as T
from PIL import Image,ImageDraw
from difflib import SequenceMatcher
out,a0,a1=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); L=[m for l in open('work/flips.txt',encoding='utf8') if (m:=re.match(r'(\S+) table l\.(\d+) column (\d+) .*?: (\d+) of (\d+)',l)) and (m[3]!='1' or 'mark' in l)]
print(len(L),'columns'); ims=[]
for k,m in enumerate(L[a0:a1],a0):
    n,l,c=m[1],int(m[2]),int(m[3]); P=T.load(W.DIR/f'{n}.txt'); C,_=W.raw(n); t=next(t for t in P['tables'] if t['line']==l); h,side,col=T.columns(t)[c-1]; A=[(r,q) for r,q in col if q and 'h' in q]; d=[f"{q['h']}{q['m']:02}" for r,q in A]; best=None
    for X in C.values():
        B=[b for b in SequenceMatcher(None,d,[z[1] for z in X],False).get_matching_blocks() if b.size]; s=sum(b.size for b in B)
        if s and (best is None or s>best[0]): best=(s,B,X)
    if not best: continue
    s,B,X=best; z=[X[b.b+i] for b in B for i in range(b.size)]; ys=sorted(v[0] for v in z)[:9]; xs=sorted(v[2] for v in z)[len(z)//2]
    im=Image.open(f'work/pages/{n}.jpeg').convert('L')
    q=im.crop((int(xs-75),int(ys[0]-12),int(xs+75),int(min(ys[-1],ys[0]+150)+12))).resize((450,int((min(ys[-1],ys[0]+150)-ys[0]+24)*3)),3)
    o=Image.new('L',(450,500),255); o.paste(q,(0,14)); ImageDraw.Draw(o).text((2,1),f"{k} {n} l.{l} c{c} {m[4]}/{m[5]} "+' '.join(T.show(q) for r,q in A[:5]),fill=0); ims.append(o)
w=4; H=(len(ims)+w-1)//w; o=Image.new('L',(450*w,500*H),255); [o.paste(i,(450*(k%w),500*(k//w))) for k,i in enumerate(ims)]; o.save(out); print(o.size)

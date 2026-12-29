"""A column twice as wide as the others can be two whose rule has faded, or one that splits in two farther down: the Morning Daylight goes up the whole width of its column, and below San Jose there are two trains side by side.
How far from the middle of such a column the figures stand, in parts of its width -> work/reader/centre.json {page: {cell: -.25 the left half, 0 the whole, .25 the right half}}"""
import cv2,json,numpy as np
from concurrent.futures import ProcessPoolExecutor
import read_page as R
from cells import image
def centre(g,x0,x1,a,b):
    "leader dots and the rules at the sides and between the halves do not count"
    s=g[max(0,int(a)):int(b)+1,max(0,int(x0)+2):int(x1)-1]
    if min(s.shape)<5: return None
    t=(s<min(170,np.percentile(s,90)-55)).astype(np.uint8); n,_,st,cc=cv2.connectedComponentsWithStats(t,connectivity=8); h,w=s.shape
    k=[(x,x+ww) for (x,y,ww,hh,ar),c in zip(st[1:],cc[1:]) if hh>=6 and ww>=2 and .2*h<c[1]<.8*h and not(ww<=3 and hh>=h-2)]
    return round((min(v[0] for v in k)+max(v[1] for v in k))/2/w-.5,2) if k else None
def job(n):
    cv2.setNumThreads(1); m=json.load(open(R.R/f'work/raw/{n}.json',encoding='utf8')); C=m['cols']; o={}; g=None
    for i,c in enumerate(m['cells']):
        x0,x1=C[c[0]][:2]
        if not 62<x1-x0<130 or not any(ch.isalnum() for ch in c[4]): continue
        if g is None: g=image(n)
        v=centre(g,x0,x1,c[1],c[2])
        if v is not None: o[i]=v
    return n,o
if __name__=='__main__':
    N=[p.stem for p in sorted((R.R/'work/raw').glob('rail*.json')) if 80<=int(p.stem.split('_')[1])<1230]
    with ProcessPoolExecutor(10) as e: D={n:o for n,o in e.map(job,N,chunksize=8) if o}
    json.dump(D,open(R.R/'work/reader/centre.json','w')); print(len(D),'pages',sum(map(len,D.values())),'cells')

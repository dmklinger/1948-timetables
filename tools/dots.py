"""Leader dots and dashes are never taller than ~4 px, figures always are: marks cells that hold no figure at all -> work/reader/dots.json {page: [cell numbers]}"""
import cv2,json,numpy as np
from concurrent.futures import ProcessPoolExecutor
import read_page as R
from cells import image
def tall(g,x0,x1,a,b):
    """number of ink blobs at least 5 px high in the middle of the cell"""
    s=g[max(0,int(a)-1):int(b)+2,max(0,int(x0)+3):int(x1)-2]
    if min(s.shape)<5: return 0
    t=(s<min(170,np.percentile(s,90)-55)).astype(np.uint8); n,_,st,cc=cv2.connectedComponentsWithStats(t,connectivity=8); h=s.shape[0]; w=s.shape[1]
    return sum(1 for (x,y,ww,hh,ar),c in zip(st[1:],cc[1:]) if hh>=5 and ww>=2 and ar>=7 and .2*h<c[1]<.8*h and not(ww<=3 and hh>=h-1 and (x<3 or x+ww>w-3)))
def job(n):
    cv2.setNumThreads(1); m=json.load(open(R.R/f'work/raw/{n}.json',encoding='utf8')); C=m['cols']; g=image(n); o={}
    for i,c in enumerate(m['cells']):
        x0,x1=C[c[0]][:2]
        if x1-x0<=90: o[i]=tall(g,x0,x1,c[1],c[2])
    return n,o
if __name__=='__main__':
    N=[p.stem for p in sorted((R.R/'work/raw').glob('rail*.json')) if 80<=int(p.stem.split('_')[1])<1230]
    with ProcessPoolExecutor(14) as e: D=dict(e.map(job,N,chunksize=8))
    json.dump({n:[i for i,k in o.items() if k<2] for n,o in D.items()},open(R.R/'work/reader/dots.json','w'))
    import assemble as A; A.INFIX=False; T=[];B=[]
    for n in N[::25]:
        for i,c in enumerate(json.load(open(R.R/f'work/raw/{n}.json',encoding='utf8'))['cells']):
            if i in D[n] and c[5]>.93: (T if __import__('re').fullmatch(r'\d{1,2} ?\d\d',c[4]) and A.times(c[4]) else B if len(c[4])>2 and A.BLANK.match(c[4]) else []).append(D[n][i])
    print('sure times flagged as dots %.4f of %d; dots flagged %.4f of %d'%(np.mean(np.array(T)<2),len(T),np.mean(np.array(B)<2),len(B)))

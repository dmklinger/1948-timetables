"""Stage 1c (CPU): boldness features for every time-like cell -> work/bold/<page>.json. PM is printed in bold in both guides."""
import cv2,json,sys,re,numpy as np
from concurrent.futures import ProcessPoolExecutor
import read_page as R
OUT=R.R/'work/bold'
def feats(im):
    u=cv2.resize(im,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); lo,hi=np.percentile(u,2),np.percentile(u,85); n=np.clip((hi-u.astype(np.float32))/max(hi-lo,1),0,1)
    t=(n>.5).astype(np.uint8); k,lab,st,_=cv2.connectedComponentsWithStats(t)
    if k<2: return None
    H=st[1:,3].max(); ok=np.zeros(k,bool); ok[1:]=st[1:,3]>.6*H; keep=ok[lab]; t2=(t&keep).astype(np.uint8); d=cv2.distanceTransform(t2,cv2.DIST_L2,5); pk=(d>=cv2.dilate(d,np.ones((3,3))))&(d>1)
    e=np.diff(np.pad(t2.astype(np.int8),((0,0),(1,1))),axis=1); a=np.argwhere(e==1); b=np.argwhere(e==-1); runs=(b-a)[:,1]
    return [round(float(v),2) for v in (d[pk].mean() if pk.any() else 0,np.median(runs)+runs.mean()/10,n[keep].sum()/max(1,keep.any(0).sum()),t2.sum()/max(1,(cv2.Canny(t2*255,50,150)>0).sum()))]
def job(n):
    cv2.setNumThreads(1); p=OUT/f'{n}.json'
    if p.exists(): return 0
    m=json.load(open(R.OUT/f'{n}.json',encoding='utf8')); C=m['cols']; g=cv2.imread(str(R.PG/(n.removesuffix('_r')+'.jpeg')),0)
    if n.endswith('_r'): g=R.turn(g,n)
    g,_=R.deskew(g); o={}
    for i,c in enumerate(m['cells']):
        if C[c[0]][1]-C[c[0]][0]<90 and len(re.findall(r'\d',c[4]))>=2:
            f=feats(R.crop(g,C[c[0]][0],C[c[0]][1],c[1],c[2]))
            if f: o[i]=f
    p.write_text(json.dumps(o)); return 1
if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True); N=sys.argv[1:] or [p.stem for p in R.OUT.glob('*.json')]
    with ProcessPoolExecutor(8) as e: print(sum(e.map(job,N,chunksize=4)),'pages done')

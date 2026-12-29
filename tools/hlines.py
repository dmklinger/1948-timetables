"""Stage 1b (CPU): horizontal printed rules per page view -> work/hlines.json. Used as section breaks inside tables."""
import cv2,json,numpy as np
from concurrent.futures import ProcessPoolExecutor
import read_page as R
def job(n):
    cv2.setNumThreads(1); g=cv2.imread(str(R.PG/n.replace('_r.','.')),0)
    if n.endswith('_r.jpeg'): g=R.turn(g,n)
    g,_=R.deskew(g); b=R.binar(g); h=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((1,24),np.uint8)); h=cv2.morphologyEx(h,cv2.MORPH_CLOSE,np.ones((1,30),np.uint8))
    k,_,st,_=cv2.connectedComponentsWithStats(cv2.dilate(h,np.ones((2,1),np.uint8)))
    return n[:-5],[[int(x),int(x+w),round(float(y+hh/2),1)] for x,y,w,hh,a in st[1:] if w>=60 and hh<=9]
def jobs():
    J=[]
    for p in sorted(R.PG.glob('*.jpeg')):
        J.append(p.name)
        from PIL import Image
        w,h=Image.open(p).size
        if w>h and p.stem.count('_')<2: J.append(p.stem+'_r.jpeg')
    return J
if __name__=='__main__':
    with ProcessPoolExecutor(10) as e: d=dict(e.map(job,jobs(),chunksize=16))
    (R.R/'work/hlines.json').write_text(json.dumps(d)); print(len(d),'views',sum(map(len,d.values())),'lines')

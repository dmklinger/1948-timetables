"""signs.py : printed day signs on bus pages that no text reader knows (diamond, ring, block, drop …), told apart by comparing them with samples (signs.npz).
They stand above the columns and beside their explanation at the foot of the page. finalize.py asks for them; nothing is written."""
import numpy as np, pathlib, functools, cv2
cv2.setNumThreads(1); R=pathlib.Path(__file__).resolve().parents[1]; P=R/'work/pages'; S=20
@functools.lru_cache(2)
def page(n):
    f=next(P.glob(n+'.*'),None); return cv2.imdecode(np.fromfile(f,np.uint8),0) if f else None
def blobs(q):
    """separate marks of ink in a piece of the page: [(x0,y0,x1,y1)], pieces of one sign joined"""
    if min(q.shape)<8: return []
    bg=float(np.percentile(q,80)); lo=float(q.min())
    if bg-lo<45: return []
    dk=(q<bg-.4*(bg-lo)).astype(np.uint8); k,L,s,_=cv2.connectedComponentsWithStats(cv2.dilate(dk,np.ones((2,2),np.uint8)),connectivity=8); out=[]
    for i in range(1,k):
        x,y,w,h,a=s[i]
        if not(7<=w<=24 and 7<=h<=28): continue
        yy,xx=np.nonzero(dk[y:y+h,x:x+w]&(L[y:y+h,x:x+w]==i))
        if len(yy)>20: out.append((int(x+xx.min()),int(y+yy.min()),int(x+xx.max()+1),int(y+yy.max()+1)))
    return out
def patch(g,b):
    """the sign alone, brought to one size: (picture, width, height)"""
    q=g[b[1]:b[3],b[0]:b[2]].astype(np.float32); m=g[max(0,b[1]-3):b[3]+3,max(0,b[0]-3):b[2]+3]; q=np.clip(np.percentile(m,85)-q,0,None)
    q=cv2.resize(q,(S,S),interpolation=cv2.INTER_AREA if min(q.shape)>S else cv2.INTER_LINEAR); return q/(np.percentile(q,97)+1e-6),b[2]-b[0],b[3]-b[1]
def norm(q): q=np.clip(q,0,1); q=q-.45; return q/(np.linalg.norm(q)+1e-6)
@functools.lru_cache(1)
def samples():
    z=np.load(pathlib.Path(__file__).with_name('signs.npz')); return [str(k) for k in z['kind']],z['pic'],z['w'],z['h']
def like(p,only=False):
    """(likeness, sign, likeness of the next best other sign)"""
    K,T,W,H=samples(); q,w,h=p; v=T@norm(q).ravel()-.6*np.abs(np.log(w/h)-np.log(W/H))-.4*np.maximum(0,np.abs(np.log(w*h/(W*H)))/2-.12); B={}
    for k,s in zip(K,v):
        if only and k=='no': continue
        B[k]=max(B.get(k,-1),float(s))
    o=sorted(((s,k) for k,s in B.items()),reverse=True); return o[0][0],o[0][1],o[1][0]
def find(n,x0,y0,x1,y1,least=.72,only=False):
    g=page(n)
    if g is None: return []
    x0,y0,x1,y1=max(0,int(x0)),max(0,int(y0)),int(x1),int(y1); out=[]
    for b in blobs(g[y0:y1,x0:x1]):
        b=(b[0]+x0,b[1]+y0,b[2]+x0,b[3]+y0); s,k,t=like(patch(g,b),only)
        if s>=least and k!='no' and s-t>(.015 if only else .03): out.append([k,*b,round(s,2)])
    return sorted(out,key=lambda r:r[1])
def before_dash(n,x0,y0,x1,y1,least=.6):
    """the sign that opens an explanation ('<sign>—Daily except Sundays'): it touches the dash, so it is cut off where the ink becomes a thin line"""
    g=page(n)
    if g is None: return None
    x0,y0,x1,y1=max(0,int(x0)),max(0,int(y0)),int(x1),int(y1); q=g[y0:y1,x0:x1]
    if min(q.shape)<8: return None
    bg=float(np.percentile(q,80)); lo=float(q.min()); dk=(q<bg-.4*(bg-lo)).astype(np.uint8); k,L,s,_=cv2.connectedComponentsWithStats(cv2.dilate(dk,np.ones((2,2),np.uint8)),connectivity=8); best=None
    for i in range(1,k):
        x,y,w,h,a=s[i]
        if not(5<=h<=24 and w>=5) or (x==0 and h>14): continue
        m=dk[y:y+h,x:x+w]&(L[y:y+h,x:x+w]==i); e=[int(np.ptp(np.flatnonzero(c)))+1 if c.any() else 0 for c in m.T]; j=next((j for j in range(4,len(e)) if e[j]<=3 and all(v<=3 for v in e[j:j+4])),len(e))
        if j>=len(e)-3 and w>14 or j>20: continue
        yy,xx=np.nonzero(m[:,:j])
        if len(yy)<12: continue
        b=(x0+x+int(xx.min()),y0+y+int(yy.min()),x0+x+int(xx.max())+1,y0+y+int(yy.max())+1)
        if b[2]-b[0]<5 or b[3]-b[1]<5: continue
        dash=j<len(e)-3 or (dk[y+h//4:y+h-h//4,x+w+1:x+w+9].any(0).sum()>5)      # does a dash follow?
        if not dash: continue
        v,c,t=like(patch(g,b),True)
        if v>=least and (best is None or b[0]>best[1]): best=(c,b[0],round(v,2),round(v-t,2))
    return best

"""Stage 1: page image -> work/raw/<page>.json : ruled columns, cells (text, score, boldness, position) and free text lines."""
import cv2,numpy as np,json,sys,time,pathlib,re
R=pathlib.Path(__file__).resolve().parent.parent; PG=R/'work/pages'; OUT=R/'work/raw'; OUTER=False
def binar(g): return cv2.adaptiveThreshold(cv2.GaussianBlur(g,(3,3),0),255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY_INV,31,12)
def deskew(g):
    h=cv2.morphologyEx(cv2.dilate(binar(g),np.ones((2,1),np.uint8)),cv2.MORPH_OPEN,np.ones((1,45),np.uint8)); h=cv2.dilate(h,np.ones((3,9),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(h); A=[];W=[]
    for i in range(1,n):
        x,y,w,hh,_a=st[i]
        if w<220 or hh>w*.06+8: continue
        yy,xx=np.nonzero(lab[y:y+hh,x:x+w]==i); A.append(np.degrees(np.arctan(np.polyfit(xx,yy,1)[0]))); W.append(w)
    a=0.
    if len(A)>2:
        o=np.argsort(A); c=np.cumsum(np.array(W)[o]); a=float(np.array(A)[o][np.searchsorted(c,c[-1]/2)])
    if abs(a)>.04:
        hh,w=g.shape; g=cv2.warpAffine(g,cv2.getRotationMatrix2D((w/2,hh/2),a,1),(w,hh),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return g,a
def ridge(g,t=28):
    """thin dark vertical lines: darker than the paper on BOTH sides (digit strokes are broad or ragged)"""
    G=cv2.blur(g,(1,3)).astype(np.int16); r=np.zeros(g.shape,np.int16)
    for k in (2,3): 
        m=np.minimum(np.roll(G,k,1),np.roll(G,-k,1))-G; r=np.maximum(r,m)
    return ((r>t)*255).astype(np.uint8)
def rules(b,g,minlen=17,minrun=40,t=28):
    v=cv2.morphologyEx(ridge(g,t),cv2.MORPH_OPEN,np.ones((minlen,1),np.uint8)); raw=v.copy()
    v=cv2.morphologyEx(cv2.dilate(v,np.ones((1,3),np.uint8)),cv2.MORPH_CLOSE,np.ones((31,1),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(v); C=[]
    for i,(x,y,w,h,a) in enumerate(st[1:],1):
        if h<minrun or w>14: continue
        sub=(lab[y:y+h,x:x+w]==i)&(raw[y:y+h,x:x+w]>0)
        if sub.any(1).mean()<.5: continue
        C.append([float(np.nonzero(sub)[1].mean())+x,int(y),int(y+h)])
    # join collinear pieces
    C.sort(key=lambda r:(r[1])); M=[]
    for c in C:
        for m in M:
            if abs(m[0]-c[0])<4 and -5<c[1]-m[2]<90 and b[m[2]:c[1],max(0,int(c[0])-2):int(c[0])+3].any(1).mean()>(.5 if c[1]-m[2]>0 else -1): m[2]=max(m[2],c[2]); break
        else: M.append(c)
    def nb(r,S,side):
        c=[s for s in S if s is not r and (s[0]-r[0])*side>5 and min(s[2],r[2])-max(s[1],r[1])>.6*min(r[2]-r[1],s[2]-s[1])]
        return min(c,key=lambda s:abs(s[0]-r[0]),default=None)
    # stubs made of stacked digits: begin inside a column that two taller rules already bound on both sides
    for r in sorted(M,key=lambda r:r[2]-r[1]):
        S=[t for t in M if t is not r and t[1]<r[1]-12 and t[2]>r[1]+20 and (t[2]-t[1])>1.25*(min(r[2],t[2])-r[1])]
        L=[t for t in S if 3<r[0]-t[0]<62]; Q=[t for t in S if 3<t[0]-r[0]<62]
        if not L or not Q: continue
        l,q=max(L,key=lambda t:t[0]),min(Q,key=lambda t:t[0])
        if q[0]-l[0]>84: continue
        end=min(l[2],q[2])
        if r[2]<=end+15: r[2]=r[1]          # wholly inside: discard
        else: r[1]=end                      # keep only the part below the table
    M=[r for r in M if r[2]-r[1]>=minrun]
    # extend rules that stop short of both neighbours
    for r in M:
        a,c=nb(r,M,-1),nb(r,M,1)
        if a and c and c[0]-a[0]<200:
            lo,hi=max(a[1],c[1]),min(a[2],c[2])
            if lo<r[1]<lo+150: r[1]=lo
            if hi-250<r[2]<hi: r[2]=hi
    return sorted(M)
def nostrokes(rs,g):
    """strokes of digits under each other pass for a line; no column is under 20 px wide, so of two lines nearer than that one goes: the one with gaps between the rows, else the shorter; what is left of it above or below stays"""
    k=ridge(g,12)>0; full=lambda r:float(k[r[1]:r[2],max(0,int(round(r[0]))-1):int(round(r[0]))+2].any(1).mean()); out=[]
    for r in sorted(rs,key=lambda r:(r[1]-r[2])*(full(r)-.5)):
        free=[(r[1],r[2])]
        for s in out:
            if abs(s[0]-r[0])<(28 if full(r)<.8<full(s) else 20): free=[(p,q) for a,b in free for p,q in((a,min(b,s[1])),(max(a,s[2]),b)) if q-p>=60]
        out+=[[r[0],a,b] for a,b in free]
    return sorted(out)
def halves(rs,g):
    """a box twice as wide as its neighbours holds two columns: look for the faint line between them"""
    k=ridge(g,8)>0; N=[c for c in columns(rs) if c[1]-c[0]<90]; add=[]
    for x0,x1,a,z in N:
        w=[c[1]-c[0] for c in N if min(c[3],z)-max(c[2],a)>.5*(z-a) and c[1]-c[0]>20]; m=float(np.median(w)); w=x1-x0
        if len(N)<4 or w<1.6*m or w<46 or z-a<40: continue
        X=np.arange(int(x0+max(20,.36*w)),int(x1-max(20,.36*w))+1); q=[min(float(t.mean()) for t in np.array_split(k[int(a):int(z),x-1:x+2].any(1),3)) for x in X]; j=int(np.argmax(q))
        if q[j]>.6: add.append([float(X[j]),int(a),int(z)])
    return sorted(rs+add)
def outer(rs,b):
    """a table's first and last column often have no line on the outside: add one where the ink of the times ends"""
    N=[]
    for r in rs:
        x,y0,y1=r; ov=lambda s:min(s[2],y1)-max(s[1],y0)
        for d in (-1,1):
            if any(5<(s[0]-x)*d<78 and ov(s)>.25*(y1-y0) for s in rs) or not any(20<(x-s[0])*d<75 and ov(s)>.6*(y1-y0) for s in rs): continue
            a,z=(int(x)-78,int(x)-3) if d<0 else (int(x)+4,int(x)+79)
            if a<0 or z>=b.shape[1]: continue
            E=[]
            for p,q in lines(b,a-3,z+2,y0,y1):
                if not 5<=q-p<=16: continue
                k=np.flatnonzero(b[p:q,a:z].any(0)); k=(z-a-1-k)[::-1] if d<0 else k; g=np.flatnonzero(np.diff(k)>9)
                if len(k) and k[0]<22: E.append(int(k[g[0]] if len(g) else k[-1]))
            if len(E)<4: continue
            m=float(np.median(E))
            if 20<=m<=54 and sum(abs(e-m)<=9 for e in E)>=.6*len(E): N.append([x+d*(min(np.percentile(E,85),m+9)+7),y0,y1])
    M=[]
    for n in N:
        if not any(abs(n[0]-m[0])<8 and min(n[2],m[2])>max(n[1],m[1]) for m in M): M.append(n)
    return sorted(rs+M)
def columns_of_cut(n,rs,g,b):
    import turned; rs=outer(nostrokes(rs,g),b); return turned.grid(n,halves(rs,g) if n in turned.HALVES else rs,g)
def columns(rs,wmax=520):
    out=[]
    for i,(x,y0,y1) in enumerate(rs):
        free=[(y0,y1)]
        for X,Y0,Y1 in rs[i+1:]:
            if X-x<14: continue
            if X-x>wmax or not free: break
            nf=[]
            for a,b in free:
                lo,hi=max(a,Y0),min(b,Y1)
                if hi-lo>=24:
                    out.append((x,X,lo,hi)); nf+=[(p,q) for p,q in((a,lo),(hi,b)) if q-p>=24]
                else: nf.append((a,b))
            free=nf
    return out
def lines(b,x0,x1,y0,y1):
    s=b[y0:y1,int(x0)+3:int(x1)-2]
    if s.size==0: return []
    s=s[:, :]; full=(s>0).mean(1)>.85; p=(s>0).sum(1); p[full]=0; on=p>=2; L=[]; st=None
    for i,o in enumerate(list(on)+[False]):
        if o and st is None: st=i
        elif not o and st is not None:
            if i-st>=2: L.append([st,i])
            st=None
    M=[]
    for l in L:   # reattach fragments
        if M and l[0]-M[-1][1]<=1 and l[1]-M[-1][0]<=15: M[-1][1]=l[1]
        else: M.append(l)
    return [(y0+a,y0+c) for a,c in M]
def split(L,pitch):
    R=[]
    for a,c in L:
        k=max(1,round((c-a+2)/pitch)) if c-a>1.45*pitch else 1
        R+=[(a+(c-a)*j/k,a+(c-a)*(j+1)/k) for j in range(k)]
    return R
def bold(im):
    """mean stroke width in px, measured on a 4x upsample"""
    u=cv2.resize(im,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); _,t=cv2.threshold(u,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    d=cv2.distanceTransform(t,cv2.DIST_L2,3); pk=(d>=cv2.dilate(d,np.ones((3,3))))&(d>1)
    return round(float(d[pk].mean()/2),2) if pk.any() else 0.
class OCR:
    def __init__(s):
        import torch,rapidocr as r; torch.set_num_threads(2); s.torch=torch; card=torch.cuda.is_available()
        if card: torch.cuda.set_per_process_memory_fraction(float(__import__('os').environ.get('GPU_SHARE','.38')))
        s.TI=__import__('rapidocr.ch_ppocr_rec',fromlist=['x']).TextRecInput; E=r.EngineType.TORCH if card else r.EngineType.ONNXRUNTIME      # without a graphics card the same model runs on the processor
        s.e=r.RapidOCR(params={'Global.log_level':'error','Global.use_cls':False,'Global.max_side_len':4200,'Global.text_score':.4,'EngineConfig.torch.use_cuda':card,'EngineConfig.onnxruntime.intra_op_num_threads':3,
            'Det.engine_type':E,'Rec.engine_type':E,'Det.limit_side_len':3100,'Det.limit_type':'max','Rec.lang_type':r.LangRec.EN,'Rec.rec_batch_num':128})
        s.e._load_rec_model()
    def rec(s,ims):
        out=[None]*len(ims); order=sorted(range(len(ims)),key=lambda i:ims[i].shape[1]/ims[i].shape[0]); i=0; n=64
        while i<len(order):
            ix=order[i:i+n]
            try: r=s.e._load_rec_model()(s.TI(img=[ims[j] for j in ix]))
            except s.torch.OutOfMemoryError:
                s.torch.cuda.empty_cache()
                if n<=4: raise
                n//=4; continue
            for j,t,q in zip(ix,r.txts,r.scores): out[j]=(t,float(q))
            i+=len(ix)
        return out
    def page(s,g):
        r=s.e(cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)); 
        return [] if r.txts is None else [(*map(float,(*bx.min(0),*bx.max(0))),t,round(float(q),3)) for bx,t,q in zip(r.boxes,r.txts,r.scores)]
def crop(g,x0,x1,a,c):
    im=g[max(0,int(a)-2):int(np.ceil(c))+2,max(0,int(x0)+2):int(np.ceil(x1))-1]
    return im
def noleader(im):
    """blank runs of dot/dash leaders between a station name and Ar/Lv"""
    _,t=cv2.threshold(im,0,1,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU); h=t.shape[0]; t=t.copy(); t[:2]=0; t[-2:]=0
    any_=t.any(0); top=np.where(any_,t.argmax(0),h); bot=np.where(any_,h-1-t[::-1].argmax(0),-1); low=(bot-top)<=4
    out=im.copy(); bg=int(np.percentile(im,85)); st=None
    for i,o in enumerate(list(low)+[False]):
        if o and st is None: st=i
        elif not o and st is not None:
            if i-st>=22: out[:,st+2:i-2]=bg
            st=None
    return out
def prep(im): return cv2.cvtColor(cv2.copyMakeBorder(cv2.resize(im,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),5,5,10,10,cv2.BORDER_REPLICATE),cv2.COLOR_GRAY2BGR)
def turn(g,stem):
    # sideways tables on landscape pages: their head is on the right, on a few it is on the left
    return cv2.rotate(g,cv2.ROTATE_90_CLOCKWISE if stem[:9] in('rail_0932',) else cv2.ROTATE_90_COUNTERCLOCKWISE)
def geometry(name):
    turned=name.endswith('_r.jpeg'); g=cv2.imread(str(PG/name.replace('_r.jpeg','.jpeg')),0); rot=g.shape[1]>g.shape[0]
    if turned: g=turn(g,name)
    g,ang=deskew(g); b=binar(g); cut=OUTER or bool(re.search(r'_[su]\d?\.',name)); rs=rules(b,g,t=16 if cut else 28); rs=columns_of_cut(name[:-5],rs,g,b) if cut else rs; cs=columns(rs)
    nar=[(c,lines(b,*c)) for c in cs]
    cen=[(L[i+1][0]-L[i][0]) for c,L in nar if c[1]-c[0]<90 for i in range(len(L)-1)]; cen=[d for d in cen if 9<=d<=20]
    pitch=float(np.median(cen)) if len(cen)>8 else 13.
    cells=[];ims=[];wide=[];wims=[];mask=g.copy()
    edges=[(round(x),c[2],c[3]) for c,_ in nar if c[1]-c[0]<90 for x in c[:2]]
    for k,(c,L) in enumerate(nar):
        w=c[1]-c[0]
        if w>=90:   # station-name column: must share an edge with a time column and hold text lines
            if not any(abs(e[0]-x)<4 and min(e[2],c[3])-max(e[1],c[2])>20 for e in edges for x in c[:2]): continue
            for a,d in split(L,pitch):
                if d-a<5: continue
                im=crop(g,c[0],c[1],a,d); wide.append([k,round(a,1),round(d,1),bold(im)]); wims.append(prep(noleader(im)))
            continue
        for a,d in split(L,pitch):
            if d-a<4: continue
            im=crop(g,c[0],c[1],a,d)
            if min(im.shape)<5: continue
            cells.append([k,round(a,1),round(d,1),bold(im)]); ims.append(prep(im))
        mask[c[2]:c[3],int(c[0])+1:int(c[1])]=255
    for x,y0,y1 in rs: mask[y0:y1,max(0,int(x)-2):int(x)+3]=255
    return dict(name=name,size=g.shape[::-1],landscape=bool(rot),turned=turned,angle=round(ang,3),pitch=pitch,cols=[[round(float(v),1) for v in c] for c in cs]),cells+wide,ims+wims,mask
def finish(o,m,cells,ims,mask):
    if o.torch.cuda.memory_reserved()>2.2e9: o.torch.cuda.empty_cache()
    m['cells']=[c+[t,round(q,3)] for c,(t,q) in zip(cells,o.rec(ims))]; 
    o.torch.cuda.empty_cache()
    for z in (1.5,1.0):
        try: T=o.page(cv2.resize(mask,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)); break
        except o.torch.OutOfMemoryError: o.torch.cuda.empty_cache()
    m['text']=[[round(v/z,1) for v in t[:4]]+[t[4],t[5]] for t in T]
    OUT.mkdir(parents=True,exist_ok=True); p=OUT/(m['name'][:-5]+'.json'); q=p.with_suffix('.tmp'); q.write_text(json.dumps(m,ensure_ascii=False),encoding='utf8'); q.replace(p); return m
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); o=OCR()
    for n in sys.argv[1:]:
        t=time.time(); G=geometry(n+'.jpeg'); t1=time.time(); m=finish(o,*G); print(n,'geom %.1fs ocr %.1fs'%(t1-t,time.time()-t1),'cols',len(m['cols']),'cells',len(m['cells']),'text',len(m['text']),'pitch',m['pitch'],'angle',m['angle'])

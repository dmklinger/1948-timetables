"""Run the time reader over every narrow cell of the rail guide -> work/reader/pred/<page>.npz : idx (cell number), v (cells x variants x 34 log-probs)
variants: 0 the box as cut, 1 a box of exactly one line height, 2/3 the same shifted up/down"""
import sys,numpy as np,json,cv2,os
from concurrent.futures import ProcessPoolExecutor
import read_page as R, assemble as A
from cells import norm,image,H,W
OUT=R.R/'work/reader/pred'; NV=4
def job(n):
    cv2.setNumThreads(1); m=json.load(open(R.R/f'work/raw/{n}.json',encoding='utf8')); C=m['cols']; P=m['pitch']; g=image(n); I=[];X=[]; A.INFIX=False; live={c[0] for c in m['cells'] if A.times(c[4])}      # columns with at least one time
    for i,c in enumerate(m['cells']):
        x0,x1=C[c[0]][:2]
        if x1-x0>90 or c[0] not in live: continue
        y=(c[1]+c[2])/2; h=min(P,13.5)/2-1.; b=[(c[1],c[2]),(y-h,y+h),(y-h-3,y+h-3),(y-h+3,y+h+3)]; q=[norm(R.crop(g,x0,x1,*z)) for z in b]
        if any(z is None for z in q): continue
        I.append(i); X+=q
    return n,np.array(I,np.int32),np.array(X,np.uint8).reshape(-1,H,W)
def rest(n):
    """second pass: cells of the finished tables that the first pass did not cover (wide, split or rebuilt columns)"""
    cv2.setNumThreads(1); (OUT/f'{n}_x.npz').unlink(missing_ok=True); m=A.load(n); P=m['pitch']; K=[];X=[]; g=None
    for t in A.tables(m):
        for c in t['cols']:
            x0,x1=c['x']
            for x in c['cells']:
                if len(x)>6 or not(x[4]=='?' or any(ch.isdigit() for ch in x[4])): continue
                if g is None: g=image(n)
                y=(x[1]+x[2])/2; h=min(P,13.5)/2-1.; q=[(x0,x1,y-h,y+h),(x0,x1,x[1],x[2])]
                if x1-x0>90:      # start the window at the first ink so that no figure is cut off
                    s=g[int(y-h):int(y+h)+1,int(x0)+4:int(x1)-3]; ink=np.flatnonzero((s<np.percentile(s,85)-70).sum(0)>=2); a=x0+4+(ink[0] if len(ink) else 0)-5; q=[(a,a+88,y-h,y+h),(a,a+88,x[1],x[2])] if A.INL.search(x[4]) or x1-x0<96 else [(x1-86,x1,y-h,y+h),(a,a+88,y-h,y+h)]
                im=[norm(R.crop(g,*z)) for z in q]
                if all(z is not None for z in im): K.append(A.boxkey(c,x)); X+=im
    return n,np.array(K,np.int32).reshape(-1,3),np.array(X,np.uint8).reshape(-1,H,W)
def between(n):
    """third pass: a station that lies between two boxes of a column. The boxes are cut in even steps, and below the line of A M and P M the steps slip: Chicago 11 00 of the Daylight, half in one box and half in the next"""
    cv2.setNumThreads(1); (OUT/f'{n}_b.npz').unlink(missing_ok=True); m=A.load(n); K=[];X=[]; g=None      # what an earlier run found would close the gap
    for x0,x1,y in A.gaps(m,A.tables(m)):
        if g is None: g=image(n)
        P=m['pitch']; s=g[int(y-P*.4):int(y+P*.4)+1,int(x0)+3:int(x1)-2]
        if not s.size or (s<128).mean()<.06: continue
        h=min(P,13.5)/2-1.; im=[norm(R.crop(g,x0,x1,y-h+d,y+h+d)) for d in (0,-2,2)]
        if all(z is not None for z in im): K.append((round(x0),round(x1),round(y))); X+=im
    return n,np.array(K,np.int32).reshape(-1,3),np.array(X,np.uint8).reshape(-1,H,W)
if __name__=='__main__':
    import torch; from reader import Net,predict,D
    card='cuda' if torch.cuda.is_available() else 'cpu'; net=Net().to(card); net.load_state_dict(torch.load(D/'net.pt',map_location=card)); OUT.mkdir(exist_ok=True); X2='rest' in sys.argv; X3='between' in sys.argv; N=[a for a in sys.argv[1:] if a not in('rest','between')] or [p.stem for p in sorted((R.R/'work/raw').glob('rail*.json')) if 80<=int(p.stem.split('_')[1])<1230]; k=0; i,j=map(int,os.environ.get('SHARD','0/1').split('/')); N=N[i::j]      # SHARD=0/3, 1/3, 2/3 in three terminals to share the work
    with ProcessPoolExecutor(min(14//j+1,len(N))) as e:
        if X2:
            for n,i,x in e.map(rest,N,chunksize=4):
                if len(i): np.savez(OUT/f'{n}_x.npz',key=i,v=predict(net,x).reshape(len(i),2,34).astype(np.float16)); k+=len(i)
        elif X3:
            for n,i,x in e.map(between,N,chunksize=4):
                v=predict(net,x[::3]); t=np.flatnonzero(v[:,:4].argmax(1)==0)      # only what looks like a time is read three times
                if len(t): np.savez(OUT/f'{n}_b.npz',key=i[t],v=np.stack([v[t],*(predict(net,x[d::3][t]) for d in(1,2))],1).astype(np.float16)); k+=len(t)
        else:
          for n,i,x in e.map(job,N,chunksize=2): np.savez(OUT/f'{n}.npz',idx=i,v=predict(net,x).reshape(len(i),NV,34).astype(np.float16)); k+=len(i)
    print(len(N),'pages',k,'cells')

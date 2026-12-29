"""Reads the small sign in front of a rail time (* daily, † except Sunday, § Sunday only, a/b/c footnotes ...), which the general OCR often
drops or takes for a digit. Trains on cells the OCR was sure about, then reads every time cell -> work/reader/marks.json {page:{cell:[sign,p]}}"""
import sys,json,re,cv2,numpy as np,torch,torch.nn as nn,torch.nn.functional as F
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import read_page as R
from cells import image
W,H=40,28
def job(n):
    cv2.setNumThreads(1); m=json.load(open(R.R/f'work/raw/{n}.json',encoding='utf8')); C=m['cols']; g=image(n); X=[];I=[];L=[]
    p=R.R/f'work/reader/pred/{n}.npz'
    if not p.exists(): return n,None,None,None
    z=np.load(p); V=z['v']; ok={int(i) for i,v in zip(z['idx'],V) if v[:,:4].argmax(1)[0]==0}
    for i in ok:
        c=m['cells'][i]; x0,x1=C[c[0]][:2]; y=(c[1]+c[2])/2; s=g[max(0,int(y)-12):int(y)+12,max(0,int(x0)-4):int(x1)+2]
        if s.shape[0]<20 or s.shape[1]<16: continue
        t=s<150; col=t.sum(0); rule=col>=s.shape[0]-3; t=t.copy(); t[:,rule]=False; k=np.flatnonzero(t[3:-3].sum(0)>=2)
        k=k[k>(np.flatnonzero(rule[:10]).max()+1 if rule[:10].any() else 0)]
        if not len(k): continue
        a=max(0,k[0]-3); r=s[:,a:a+34]; r=cv2.copyMakeBorder(r,0,0,0,34-r.shape[1],cv2.BORDER_CONSTANT,value=255); X.append(cv2.resize(r,(W,H),interpolation=cv2.INTER_AREA)); I.append(i)
        o=c[4].strip(); q=re.fullmatch(r"([*†‡§¶+a-zA-Z])? ?\d{1,2} ?\d\d",o); L.append((q[1] or '-').replace('+','†').replace('t','†') if q and c[5]>.93 else '')
    return n,np.array(X,np.uint8).reshape(-1,H,W),I,L
class Net(nn.Module):
    def __init__(s,k):
        super().__init__(); L=[];i=1
        for o in(32,64,128): L+=[nn.Conv2d(i,o,3,padding=1,bias=False),nn.BatchNorm2d(o),nn.ReLU(True),nn.Conv2d(o,o,3,padding=1,bias=False),nn.BatchNorm2d(o),nn.ReLU(True),nn.MaxPool2d(2)]; i=o
        s.f=nn.Sequential(*L,nn.Flatten(),nn.Dropout(.3),nn.Linear(128*3*5,192),nn.ReLU(True),nn.Dropout(.3),nn.Linear(192,k))
    def forward(s,x): return s.f(x)
if __name__=='__main__':
    N=[p.stem for p in sorted((R.R/'work/reader/pred').glob('*.npz')) if not p.stem.endswith('_x')]
    with ProcessPoolExecutor(14) as e: D=[d for d in e.map(job,N,chunksize=6) if d[1] is not None and len(d[1])]
    X=np.concatenate([d[1] for d in D]); L=[l for d in D for l in d[3]]; P=np.concatenate([[i]*len(d[2]) for i,d in enumerate(D)]); cnt=Counter(L); print(cnt.most_common(40))
    K=[k for k,v in cnt.items() if k and v>=60 and k not in 'SIOlioT']; ix={k:i for i,k in enumerate(K)}; Y=np.array([ix.get(l,-1) for l in L]); rng=np.random.default_rng(0)
    te=(Y>=0)&(P%11==3); w=np.array([min(1.,9000/cnt[K[y]]) if y>=0 else 0 for y in Y]); tr=np.flatnonzero((Y>=0)&~te&(rng.random(len(Y))<w)); tr=np.concatenate([tr]+[np.repeat(tr[Y[tr]==i],max(0,min(12,1500//max(1,(Y[tr]==i).sum())))) for i in range(len(K))]); print('train',len(tr),'classes',''.join(K))
    net=Net(len(K)).cuda(); ep=7; bs=512; opt=torch.optim.AdamW(net.parameters(),2e-3,weight_decay=.02); sch=torch.optim.lr_scheduler.OneCycleLR(opt,3e-3,ep*(len(tr)//bs)+1); G=torch.from_numpy(X).cuda(); Yt=torch.from_numpy(Y).cuda(); tr=torch.from_numpy(tr).cuda()
    for e in range(ep):
        net.train(); pm=tr[torch.randperm(len(tr),device='cuda')]
        for i in range(len(tr)//bs):
            b=pm[i*bs:i*bs+bs]; x=G[b][:,None].float()/255; th=torch.zeros(bs,2,3,device='cuda'); th[:,0,0]=1+.06*torch.randn(bs,device='cuda'); th[:,1,1]=1+.06*torch.randn(bs,device='cuda'); th[:,0,2]=.12*(torch.rand(bs,device='cuda')-.5); th[:,1,2]=.25*(torch.rand(bs,device='cuda')-.5)
            x=F.grid_sample(x,F.affine_grid(th,x.shape,align_corners=False),padding_mode='border',align_corners=False); x=(x+.05*torch.randn_like(x)).clamp(0,1); l=F.cross_entropy(net(x),Yt[b],label_smoothing=.05); opt.zero_grad(); l.backward(); opt.step(); sch.step()
    net.eval(); O=[]
    with torch.no_grad():
        for i in range(0,len(G),4096): O.append(net(G[i:i+4096][:,None].float()/255).softmax(1).cpu().numpy())
    O=np.concatenate(O); q=O.argmax(1); p=O.max(1); print('held %.4f'%(q[te]==Y[te]).mean(),{K[i]:(int(((Y==i)&te).sum()),round(float((q[te&(Y==i)]==i).mean()),3),round(float((Y[te&(q==i)]==i).mean()),3)) for i in range(len(K)) if ((Y==i)&te).sum()})
    out={};j=0
    for n,_,I,_l in D: out[n]={str(i):[K[q[j+a]],round(float(p[j+a]),3)] for a,i in enumerate(I)}; j+=len(I)
    json.dump(out,open(R.R/'work/reader/marks.json','w',encoding='utf8'),ensure_ascii=False)
    # contact sheet: first-column signs the OCR did not see
    from random import Random; S=[]; rr=Random(1); pick=[i for i in range(len(L)) if not L[i] and p[i]>.9 and K[q[i]]!='-']; rr.shuffle(pick)
    for i in pick[:120]: t=cv2.copyMakeBorder(cv2.resize(X[i],None,fx=2,fy=2),20,4,4,4,cv2.BORDER_CONSTANT,value=255); cv2.putText(t,{'†':'dag','‡':'ddag','§':'sec','¶':'para'}.get(K[q[i]],K[q[i]]),(4,15),0,.5,0,1); S.append(t)
    cv2.imwrite(sys.argv[1],np.vstack([np.hstack(S[a:a+20]) for a in range(0,120,20)]))

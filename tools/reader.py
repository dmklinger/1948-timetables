"""Time reader for the rail guide: one crop -> kind, hour, minute, bold(PM). Train: python reader.py [epochs]"""
import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time,pathlib
D=pathlib.Path(__file__).resolve().parent.parent/'work/reader'
class Net(nn.Module):
    def __init__(s,c=(32,64,128,192)):
        super().__init__(); L=[];i=1
        for k,o in enumerate(c): L+=[nn.Conv2d(i,o,3,padding=1,bias=False),nn.BatchNorm2d(o),nn.ReLU(True),nn.Conv2d(o,o,3,padding=1,bias=False),nn.BatchNorm2d(o),nn.ReLU(True),nn.MaxPool2d(2 if k<3 else (2,1))]; i=o
        s.f=nn.Sequential(*L); s.q=nn.Sequential(nn.Dropout(.3),nn.Linear(192*2*12,384),nn.ReLU(True),nn.Dropout(.3)); s.o=nn.Linear(384,4+12+6+10+2)
    def forward(s,x):
        z=s.f(x); z=F.adaptive_avg_pool2d(z,(2,12)).flatten(1); return s.o(s.q(z)).split([4,12,6,10,2],1)
def aug(x):
    n=len(x); th=torch.zeros(n,2,3,device=x.device); sc=1+.08*torch.randn(n,device=x.device).clamp(-2,2); th[:,0,0]=sc; th[:,1,1]=1+.06*torch.randn(n,device=x.device).clamp(-2,2); th[:,0,1]=.03*torch.randn(n,device=x.device); th[:,1,0]=.15*torch.randn(n,device=x.device)*.2
    th[:,0,2]=(torch.rand(n,device=x.device)-.5)*.3; th[:,1,2]=(torch.rand(n,device=x.device)-.5)*.35
    x=F.grid_sample(x,F.affine_grid(th,x.shape,align_corners=False),align_corners=False)
    g=(torch.randn(n,1,1,1,device=x.device)*.25).exp(); x=x.clamp(0,1)**g
    if torch.rand(1)<.3: x=F.avg_pool2d(x,3,1,1)
    return (x+torch.randn_like(x)*.06*torch.rand(n,1,1,1,device=x.device)).clamp(0,1)
def loss(o,y,w=None):
    k=y[:,0]; t=k==0; l=F.cross_entropy(o[0],k,label_smoothing=.03); 
    if t.any(): l=l+sum(F.cross_entropy(a[t],b[t],label_smoothing=.03) for a,b in((o[1],y[:,1]),(o[2],y[:,2]//10),(o[3],y[:,2]%10)))
    u=(k==0)|(k==2)
    if u.any(): l=l+F.cross_entropy(o[4][u],y[u,3],label_smoothing=.03)
    return l
@torch.no_grad()
def predict(net,X,bs=2048):
    net.eval(); O=[]
    for i in range(0,len(X),bs):
        x=torch.from_numpy(X[i:i+bs]).to(card:=next(net.parameters()).device).float()[:,None]/255
        with torch.autocast('cuda',dtype=torch.float16,enabled=card.type=='cuda'): o=net(x)      # a computer without a graphics card reads as well, only slower
        O.append(torch.cat([a.float().log_softmax(1) for a in o],1).cpu().numpy())
    return np.concatenate(O) if O else np.zeros((0,34),np.float32)
def decode(o):
    return o[:,:4].argmax(1),o[:,4:16].argmax(1),o[:,16:22].argmax(1)*10+o[:,22:32].argmax(1),o[:,32:34].argmax(1)
if __name__=='__main__':
    from cells import HELD
    ep=int(sys.argv[1]) if len(sys.argv)>1 else 10; z=np.load(D/'train.npz'); X,Y,P=z['X'],z['Y'].astype(np.int64),z['P']; h=np.isin(P,list(HELD))|(P%17==3); W=z['W'] if 'W' in z else np.ones(len(X),bool); tr=np.flatnonzero(~h&W); te=np.flatnonzero(h)
    torch.manual_seed(0); net=Net().cuda(); opt=torch.optim.AdamW(net.parameters(),2e-3,weight_decay=.02); bs=512; n=ep*(len(tr)//bs); sch=torch.optim.lr_scheduler.OneCycleLR(opt,4e-3,n); G=torch.from_numpy(X[tr]).cuda(); Yt=torch.from_numpy(Y[tr]).cuda(); sca=torch.amp.GradScaler('cuda'); t0=time.time()
    for e in range(ep):
        net.train(); pm=torch.randperm(len(tr),device='cuda')
        for i in range(len(tr)//bs):
            b=pm[i*bs:i*bs+bs]
            with torch.autocast('cuda',dtype=torch.float16): l=loss([a.float() for a in net(aug(G[b][:,None].float()/255))],Yt[b])
            opt.zero_grad(); sca.scale(l).backward(); sca.step(opt); sca.update(); sch.step()
        o=predict(net,X[te]); k,H,M,B=decode(o); y=Y[te]; t=y[:,0]==0
        print(e,'%.0fs'%(time.time()-t0),'loss %.3f'%l.item(),'kind %.4f'%(k==y[:,0]).mean(),'time %.4f'%((H==y[:,1])&(M==y[:,2]))[t].mean(),'bold/PM %.4f'%(B==y[:,3])[t].mean(),'heading AM/PM %.4f'%(B==y[:,3])[y[:,0]==2].mean(),flush=True)
    torch.save(net.state_dict(),D/'net.pt'); np.savez(D/'held.npz',idx=te,o=o)

"""Training data for the rail time reader: crops of cells whose value is already certain. -> work/reader/train.npz
Labels: kind (0 time,1 blank/leaders,2 AM/PM word,3 other), hour 0-11, minute, bold(PM). Pages used for checking are never trained on."""
import cv2,json,re,random,numpy as np
from concurrent.futures import ProcessPoolExecutor
import read_page as R, assemble as A
H,W,Z=40,192,2.25
# pages compared with the scans by hand
HELD={5,1046,1004,973,1129,1193,681,895,230,1142,1169,1034,1184,323,1081,901,1173,775,953,386,1175,530,1105,720,852,119,531,915,213,1080,978,858,1174,1123,595,1192,813,284,216,754,637,787}
def norm(im):
    if min(im.shape)<5: return None
    u=cv2.resize(im,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC).astype(np.float32); lo,hi=np.percentile(u,1),np.percentile(u,80); n=np.clip((hi-u)/max(hi-lo,45),0,1)
    o=np.zeros((H,W),np.float32); h,w=n.shape
    if h>H: a=(h-H)//2; n=n[a:a+H]; h=H
    if w>W: n=cv2.resize(n,(W,h)); w=W
    y,x=(H-h)//2,(W-w)//2; o[y:y+h,x:x+w]=n; return (o*255).astype(np.uint8)
def image(n):
    g=cv2.imread(str(R.PG/(n.removesuffix('_r')+'.jpeg')),0)
    if n.endswith('_r'): g=R.turn(g,n)
    return R.deskew(g)[0]
def job(n):
    cv2.setNumThreads(1); random.seed(n); A.NET=False; m=A.load(n); g=None; X=[];Y=[]; HL=job.HL.get(n,())
    def add(x0,x1,c,y,wmax=0):
        nonlocal g
        if g is None: g=image(n)
        im=norm(R.crop(g,x0,x1,c[1],c[2]))
        if wmax and im is not None:
            q=np.flatnonzero((im[8:32,14:-10]>110).sum(0)>2)
            if not len(q) or q[-1]-q[0]>wmax: return
        if im is not None: X.append(im); Y.append(y)
    for t in A.tables(m):
        try: rows,out=A.build(t,m['pitch'],True,HL)
        except Exception: continue
        for tr in out:
            x0,x1=t['cols'][tr['ci']]['x']
            if tr['fused'] or x1-x0>90: continue
            for q in tr['sec']:
                if not q['sol'] or q['anch'] is not True or q['sol'][1]>.6+.1*len(q['seq']) or len(q['seq'])<4: continue
                for e,(mk,v) in zip(q['seq'],q['sol'][0]):
                    k=[z for z in e[1] if z[1]==v%720]
                    if k and k[0][2]<=.3 and e[4]>=.88: add(x0,x1,e[6],(0,v%720//60,v%60,int((v//720)%2)))
        for c in t['cols']:
            if c.get('fused') or c['x'][1]-c['x'][0]>90: continue
            for z in c['cells']:
                s=re.sub(r'[\s.]','',z[4]).upper(); r=random.random()
                if z[5]>.6 and A.BLANK.match(z[4]) and r<.12: add(*c['x'],z,(1,0,0,0))
                elif s in('AM','PM') and r<.5 and z[5]>.8: add(*c['x'],z,(2,0,0,int(s=='PM')))
                elif re.fullmatch(r'\D{0,1}\s?\d{1,4}\.\d',z[4]) and z[5]>.9 and r<.3: add(*c['x'],z,(3,0,0,0))
                elif z[5]>.97 and re.fullmatch(r'\d{1,2}',s) and r<.6: add(*c['x'],z,(3,0,0,0),52)      # really only two figures wide
                elif z[5]>.95 and re.fullmatch(r'[2-9]?\d{3}',s) and (int(s[-2:])>59 or len(s)==4): add(*c['x'],z,(3,0,0,0))
                elif re.fullmatch(r'[A-Za-z]{3,}\.?',s) and sum(ch in 'IOLXTHNURSZQGFE' for ch in s)<.7*len(s) and z[5]>.8: add(*c['x'],z,(3,0,0,0))
                elif re.fullmatch(r'[f][-—–=.]*',z[4].replace(' ','')) and r<.5: add(*c['x'],z,(3,0,0,0))
    # hard cells the general OCR stumbled on but the previous reader read with confidence inside a trip that hangs together
    if (R.R/f'work/reader/pred/{n}.npz').exists():
        A.NET=True; m2=A.load(n)
        for t in A.tables(m2):
            try: rows,out=A.build(t,m2['pitch'],True,HL)
            except Exception: continue
            for tr in out:
                x0,x1=t['cols'][tr['ci']]['x']
                if x1-x0>90 or tr['fused']: continue
                for q in tr['sec']:
                    if not q['sol'] or len(q['seq'])<4 or q['sol'][1]>1.+.25*len(q['seq']): continue
                    V=[v for _,v in q['sol'][0]]
                    for i,(e,v) in enumerate(zip(q['seq'],V)):
                        r=e[6][6] if len(e[6])>6 else None
                        if not r or r['p']<.55 or e[1][0][1]!=v%720 or (r.get('ocr') is None and random.random()>.06): continue
                        if (i==0 or 0<=v-V[i-1]<200) and (i==len(V)-1 or 0<=V[i+1]-v<200): add(x0,x1,e[6],(0,v%720//60,v%60,int((v//720)%2)))
    return n,np.array(X,np.uint8).reshape(-1,H,W),np.array(Y,np.int16).reshape(-1,4)
def init(): job.HL=json.load(open(R.R/'work/hlines.json'))
if __name__=='__main__':
    N=[p.stem for p in sorted(A.RAW.glob('rail*.json')) if 80<=int(p.stem.split('_')[1])<1230]; X=[];Y=[];P=[]
    with ProcessPoolExecutor(12,initializer=init) as e:
        for n,x,y in e.map(job,N,chunksize=6): X.append(x);Y.append(y);P+=[int(n.split('_')[1])]*len(x)
    X=np.concatenate(X);Y=np.concatenate(Y);P=np.array(P); (R.R/'work/reader').mkdir(exist_ok=True); np.savez(R.R/'work/reader/train.npz',X=X,Y=Y,P=P); print(X.shape,'kinds',np.bincount(Y[:,0]),'pm share',Y[Y[:,0]==0,3].mean(),'held out',np.isin(P,list(HELD)).sum())

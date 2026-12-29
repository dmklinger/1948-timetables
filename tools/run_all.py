"""Stage 1 over every page. Resumable: finished pages are skipped. usage: run_all.py [workers]"""
import sys,time,traceback,cv2,multiprocessing as mp
import read_page as R
def work(q,done):
    cv2.setNumThreads(2); o=R.OCR()
    while True:
        n=q.get()
        if n is None: return
        try: R.finish(o,*R.geometry(n)); done.put((n,None))
        except Exception: done.put((n,traceback.format_exc()))
if __name__=='__main__':
    W=int(sys.argv[1]) if len(sys.argv)>1 else 3; J=[]
    for p in sorted(R.PG.glob('*.jpeg')):
        J.append(p.name); h,w=cv2.imread(str(p),0).shape
        if w>h and p.stem.count('_')<2: J.append(p.stem+'_r.jpeg')
    J=[n for n in J if not (R.OUT/(n[:-5]+'.json')).exists()]; print(len(J),'to do',flush=True)
    q,d=mp.Queue(),mp.Queue(); [q.put(n) for n in J]; [q.put(None) for _ in range(W)]
    P=[mp.Process(target=work,args=(q,d),daemon=True) for _ in range(W)]; [p.start() for p in P]; t=time.time(); bad=0
    for i in range(1,len(J)+1):
        n,e=d.get()
        if e: bad+=1; print('FAIL',n,e.splitlines()[-1],flush=True)
        if i%100==0: print(i,'%.0fs'%(time.time()-t),flush=True)
    print('finished',len(J),'failed',bad,'%.0fs'%(time.time()-t))

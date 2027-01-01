"""The queue of pages still to be transcribed.   python tools/claim.py 6      gives six pages to whoever asks, and to nobody else
python tools/claim.py            how many are done, taken, left        python tools/claim.py --free      gives back pages that were taken and have no transcript (only when nobody is at work)
Order: the railroads, airlines and ships of the Official Guide, then the Motor Coach Guide, then the first transcripts (format 1), whose old text is kept in transcripts/format1."""
import os,re,sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=R/'transcripts/pages'; C=R/'transcripts/claims'; OLD=R/'transcripts/format1'
RANGE=[('rail',27,1262),('bus',35,928)]      # before and after: title pages, officers, advertisements, and the indexes: left out on purpose until the trip redesign is done (bus 9-33, 929-1045, rail 1263-1515; work/brief_index.md) (until 2027-01-01 it began at 40, and the airlines on 27-39 were missing)
def version(n): f=T/f'{n}.txt'; return 0 if not f.exists() else int(m[1]) if (m:=re.search(r'^format:\s*(\d)',f.read_text(encoding='utf8')[:400],re.M)) else 1
def pages():
    L=[f'{b}_{i:04}' for b,x,y in RANGE for i in range(x,y+1) if (R/f'work/pages/{b}_{i:04}.jpeg').exists()]; V={n:version(n) for n in L}; return [n for n in L if V[n]==0]+[n for n in L if V[n]==1],V
def main():
    C.mkdir(exist_ok=True); L,V=pages(); held={f.name for f in C.iterdir()}
    if '--free' in sys.argv:
        k=[n for n in L if n in held]; [(C/n).unlink() for n in k]; return print('given back',len(k),*k)
    if len(sys.argv)<2: return print(f'{len(V)} pages in the queue: {sum(v==2 for v in V.values())} done, {sum(n in held for n in L)} taken, {sum(n not in held for n in L)} left (of these {sum(V[n]==1 for n in L)} once more, from format 1)')
    got=[]
    for n in L:
        if len(got)==int(sys.argv[1]): break
        if n in held: continue
        try: os.close(os.open(C/n,os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        got.append(n)
        if V[n]==1: OLD.mkdir(exist_ok=True); (OLD/f'{n}.txt').exists() or (T/f'{n}.txt').rename(OLD/f'{n}.txt')
    print(*got or ['nothing left'])
if __name__=='__main__': main()

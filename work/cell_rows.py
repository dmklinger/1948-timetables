"""Does every time stand in the row it is printed in?   cell_rows.py [--dir FOLDER] [PAGES]
A stretch of a column one row off reads the same as a sequence, so transcript.py check does not see it. Here the height of each figure (software reading) is compared with the heights of the other figures of its row."""
import sys,statistics as st; sys.path[:0]=['tools','work']; import town_rows as W, transcript as T
from pathlib import Path
from difflib import SequenceMatcher
from concurrent.futures import ProcessPoolExecutor
def one(n):
    try: P=T.load(W.DIR/f'{n}.txt'); R=W.raw(n)
    except Exception as e: return n,[],0
    if not R: return n,[],0
    C,_=R; out=[]; seen=0
    for t in P['tables']:
        if t['across'] or len(t['rows'])<4: continue
        try: a_,b_,c_,d_=map(float,t['at'].split()[:4]); w,h_=W.size(n); box=((a_-.03)*w,(b_-.03)*h_,(c_+.03)*w,(d_+.03)*h_)
        except Exception: box=None
        cols=[]; at={}
        for ci,(h,side,col) in enumerate(T.columns(t)):
            A=[(r,f"{c['h']}{c['m']:02}") for r,c in col if c and 'h' in c]
            if len(A)<2: continue
            a=[x[1] for x in A]; best=None
            for L in C.values():
                if box: L=[z for z in L if box[0]<z[2]<box[2] and box[1]<z[0]<box[3]]
                if not L: continue
                g=[d for _,d,_ in L]
                if len(set(a)&set(g))<max(2,len(a)*.3): continue
                B=[b for b in SequenceMatcher(None,a,g,False).get_matching_blocks() if b.size]; k=sum(b.size for b in B)
                if best is None or k>best[0]: best=(k,B,L)
            if not best or best[0]<max(2,.3*len(a)): continue
            M=[]
            for b in best[1]:
                for z in range(b.size): y,d,x=best[2][b.b+z]; M.append((A[b.a+z][0],d,x,y))
            cols.append((ci,h,side,M))
            for r,d,x,y in M: at.setdefault(r['line'],[]).append((ci,x,y))
        # tilt
        num=den=0
        for v in at.values():
            if len(v)>1:
                mx=sum(x for _,x,_ in v)/len(v); my=st.median(y for *_,y in v)
                for _,x,y in v:
                    if abs(y-my)<9: num+=(x-mx)*(y-my); den+=(x-mx)**2
        k=num/den if den else 0; k=k if abs(k)<.03 else 0
        Y={l:st.median(y-k*x for _,x,y in v) for l,v in at.items() if len(v)>1}
        o=sorted(Y.values()); g=[b-a for a,b in zip(o,o[1:]) if b-a>6]
        if len(g)<3: continue
        pitch=st.median(g)
        for ci,h,side,M in cols:
            bad=[]; S=[]
            for r,d,x,y in M:
                v=[yy-k*xx for c,xx,yy in at[r['line']] if c!=ci]
                if len(v)<2: continue
                # the figures of the nearest columns count most
                v=[q for _,q in sorted((abs(xx-x),yy-k*xx) for c,xx,yy in at[r['line']] if c!=ci)[:7]]
                seen+=1; yr=st.median(v); e=(y-k*x-yr)/pitch
                if abs(e)>.65 and any(q==d and abs(yy-k*xx-yr)<.5*pitch for L in C.values() for yy,q,xx in L): e=0      # the same time does stand on the line of the row
                S.append((r,d,e))
            i=0
            while i<len(S):
                j=i
                while j<len(S) and abs(S[j][2])>.65 and S[j][2]*S[i][2]>0: j+=1
                if j-i>=2 or j-i==1 and .65<abs(S[i][2])<1.6: bad.append(S[i:j])
                i=max(j,i+1)
            for b in bad: out.append((t['line'],t['id'],h,side,[(r['line'],r['name'][:16],d,round(e,1)) for r,d,e in b]))
    return n,out,seen
if __name__=='__main__':
    a=sys.argv[1:]
    if '--dir' in a: i=a.index('--dir'); W.DIR=Path(a[i+1]); a=a[:i]+a[i+2:]
    A=a or [p.stem for p in sorted(W.DIR.glob('*.txt'))]
    R=[one(n) for n in A] if len(A)<9 else list(ProcessPoolExecutor(7).map(one,A,chunksize=8))
    import json; json.dump([(n,*o) for n,O,_ in R for o in O],open("work/cell_all.json","w",encoding="utf8"),ensure_ascii=False)
    long=[(n,o) for n,O,_ in R for o in O if len(o[4])>=2]; single=sum(len(o[4])==1 for _,O,_ in R for o in O)
    print(f'{sum(s for *_,s in R)} times placed; {len(long)} stretches off their row on {len({n for n,_ in long})} pages, {single} single times')
    for n,o in long if a==[] or len(A)>20 else [(n,o) for n,O,_ in R for o in O]:
        print(f"{n} [{o[1]}] col {o[2]} {o[3]}: {len(o[4])}x "+', '.join(f'{l} {s} {d} ({e:+})' for l,s,d,e in o[4][:4]))

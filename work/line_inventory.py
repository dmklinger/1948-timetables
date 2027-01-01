"""Is every figure that is printed on the line of a row also in that row of the transcript?   line_inventory.py [--dir F] [PAGES]
Finds stretches of a column that are missing (empty places in the transcript where the software read times). Printed: three or more in one column of the software reading, one under the other."""
import sys,statistics as st; sys.path[:0]=['tools','work']; import town_rows as W, transcript as T
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher
from concurrent.futures import ProcessPoolExecutor
def one(n):
    try: P=T.load(W.DIR/f'{n}.txt'); R=W.raw(n)
    except Exception: return n,[]
    if not R: return n,[]
    C,_=R; out=[]
    ALL=[{f"{c['h']}{c['m']:02}" for _,c in col if c and 'h' in c} for t in P['tables'] if not t['across'] for _,_,col in T.columns(t)]
    for t in P['tables']:
        if t['across'] or len(t['rows'])<4: continue
        try: a_,b_,c_,d_=map(float,t['at'].split()[:4]); w,h_=W.size(n); box=((a_-.03)*w,(b_-.03)*h_,(c_+.03)*w,(d_+.03)*h_)
        except Exception: box=None
        at={}; have={}; names={}; xs=[]; CX=[]
        for r in t['rows']:
            if r.get('name') is None: continue
            names[r['line']]=r['name']; k=[T.cell(c) for s in('left','right') for c in r.get(s,[])]
            have[r['line']]=Counter(f"{c['h']}{c['m']:02}" for c in k if c and 'h' in c)
        import re
        src=(W.DIR/f'{n}.txt').read_text(encoding='utf8').split('\n')
        for h,side,col in T.columns(t):
            A=[(r,f"{c['h']}{c['m']:02}") for r,c in col if c and 'h' in c]
            if len(A)<2: continue
            a=[x[1] for x in A]; best=None
            for L in C.values():
                if box: L=[z for z in L if box[0]<z[2]<box[2] and box[1]<z[0]<box[3]]
                g=[d for _,d,_ in L]
                if len(set(a)&set(g))<max(2,len(a)*.3): continue
                B=[b for b in SequenceMatcher(None,a,g,False).get_matching_blocks() if b.size]; k=sum(b.size for b in B)
                if best is None or k>best[0]: best=(k,B,L)
            if not best or best[0]<max(2,.5*len(a)): continue
            for b in best[1]:
                for z in range(b.size): y,d,x=best[2][b.b+z]; at.setdefault(A[b.a+z][0]['line'],[]).append((x,y)); xs.append(x)
            CX.append((st.median(best[2][b.b+z][2] for b in best[1] for z in range(b.size)),{r['line']:c for r,c in col}))
        if len(at)<4: continue
        num=den=0
        for v in at.values():
            if len(v)>1:
                mx=sum(x for x,_ in v)/len(v); my=st.median(y for _,y in v)
                for x,y in v:
                    if abs(y-my)<9: num+=(x-mx)*(y-my); den+=(x-mx)**2
        k=num/den if den else 0; k=k if abs(k)<.03 else 0
        Y={l:st.median(y-k*x for x,y in v) for l,v in at.items() if len(v)>1}
        o=sorted(Y.values()); g=[b-a for a,b in zip(o,o[1:]) if b-a>6]
        if len(g)<3: continue
        pitch=st.median(g); xo=sorted({round(x) for x,_ in CX}); cw=st.median([b-a for a,b in zip(xo,xo[1:]) if b-a>12] or [30]); lo,hi=min(xs)-.5*cw,max(xs)+.5*cw; L0=sorted(Y.items(),key=lambda q:q[1])
        for ci,L in C.items():
            miss=[]
            for y,d,x in L:
                if not lo<x<hi or not re.fullmatch(r'(1[0-2]|[1-9])[0-5]\d',d): continue
                q=min(L0,key=lambda z:abs(z[1]-(y-k*x)))
                if abs(q[1]-(y-k*x))>.4*pitch: continue
                near=[l for l,yy in L0 if abs(yy-(y-k*x))<1.5*pitch]
                # digits also stand in the source line when the row carries mileages, run numbers or a doubtful ?
                if d in have[q[0]] or any(h.endswith(d) for l in near for h in have[l]): continue
                if re.search(r'(?<!\d)'+d[:-2]+r'[ :.]?'+d[-2:]+r'(?!\d)',src[q[0]-1]): continue
                if sum(len(h)==len(d) and sum(a!=b for a,b in zip(h,d))==1 for h in have[q[0]])==1 and d[:-2] in {h[:-2] for h in have[q[0]]}: pass
                # at this place the transcript has a time of its own: a difference in reading, which transcript.py check reports
                own=[c for cx,c in CX if abs(cx-x)<.45*cw]
                if any((c.get(l) or {}).get('h') is not None or 'bad' in (c.get(l) or {}) for c in own for l in near): continue
                miss.append((q[0],names[q[0]][:18],d,round(x)))
            if miss and any(len({m[2] for m in miss}&a)>=max(3,.75*len({m[2] for m in miss})) and len(a)>=5 for a in ALL): continue      # a column of another table on the page
            if len(miss)>=3 and not any(len({m[0] for m in miss}&{m[0] for m in o[2]})>1 and abs(miss[0][3]-o[2][0][3])<12 and len(o[2])>=len(miss) for o in out):
                out=[o for o in out if not(len({m[0] for m in miss}&{m[0] for m in o[2]})>1 and abs(miss[0][3]-o[2][0][3])<12)]; out.append((t['line'],t['id'],miss))
    return n,out
if __name__=='__main__':
    a=sys.argv[1:]
    if '--dir' in a: i=a.index('--dir'); W.DIR=Path(a[i+1]); a=a[:i]+a[i+2:]
    A=a or [p.stem for p in sorted(W.DIR.glob('*.txt'))]
    R=[one(n) for n in A] if len(A)<9 else list(ProcessPoolExecutor(7).map(one,A,chunksize=8))
    print(sum(len(o) for _,o in R),'columns with three or more printed times that the transcript lacks')
    for n,O in R:
        for l,i,m in O: print(f"{n} [{i}] x={m[0][3]}: {len(m)}x "+', '.join(f'{a} {b} {c}' for a,b,c,_ in m[:5]))

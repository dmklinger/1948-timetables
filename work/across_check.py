# sideways ("across") tables are not compared by transcript.py check: here each line is laid against the line of the software reading that fits it best
import sys,re,collections; sys.path.insert(0,'tools'); import transcript as T
from pathlib import Path
A=sys.argv[1:] or [p.stem for p in sorted(Path('transcripts/pages').glob('*.txt')) if re.search(r'^\[table [^\]]*across\]',p.read_text('utf8'),re.M)]
for n in A:
    P=T.load(f'transcripts/pages/{n}.txt'); cells=[(y,x,d) for x,L in T.scanned(n) if x is not None for y,d,_ in L]; ys=sorted({round(y) for y,_,_ in cells})
    R=[(y,[(x,d) for yy,x,d in cells if abs(yy-y)<=6]) for y in ys]; ok=tot=0; odd=[]
    for t in P['tables']:
        if not t['across']: continue
        for r in t['rows']:
            L=[T.cell(c.replace(' ','')) for c in r.get('cells',[])]; L=[f"{c['h']}{c['m']:02}" for c in L if c and 'h' in c]
            if len(L)<2: continue
            best=max(R,key=lambda q:len(set(L)&{d for _,d in q[1]}),default=(0,[])); have={d for _,d in best[1]}; miss=[d for d in L if d not in have]
            tot+=len(L); ok+=len(L)-len(miss)
            if miss: odd.append((r['line'],len(L),miss,sorted(best[1])))
    print(f'{n}: sideways times {tot}, confirmed {ok}')
    for l,k,m,b in odd[:(60 if len(A)<3 else 0)]: print('  line',l,k,'times, not found:',' '.join(m),'| software:',' '.join(d for _,d in b)[:150])

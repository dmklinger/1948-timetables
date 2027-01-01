"""Times whose print weight says the other half of the day AND whose column gets shorter by it: AM/PM really wrong in the transcript. halfday.py [PAGE ...]"""
import sys,json; sys.path[:0]=['tools','work']; import transcript as T
import weight
R={n:weight.job(n)[1] for n in sys.argv[1:]} if sys.argv[1:] else json.load(open('work/weight.json',encoding='utf8')); N=sys.argv[1:] or [n for n,r in R.items() if r]; O=[]
def span(m,d): return sum(((b-a)*d)%1440 for a,b in zip(m,m[1:]))
def goes(m):
    a,b=span(m,1),span(m,-1); return min(a,b)
for n in N:
    if not R.get(n): continue
    P=T.load(T.T/f'{n}.txt'); bad={}
    for l,h,s,c in R[n]['bad']: bad.setdefault((l,h),set()).add(c)
    for t in P['tables']:
        if t['across']: continue
        for h,side,C in T.columns(t):
            A=[(r,c) for r,c in C if c and 'h' in c]
            m=[T.minute(c) for r,c in A]; w=[i for i,(r,c) in enumerate(A) if T.show(c) in bad.get((r['line'],h),())]
            if not w or len(m)<3: continue
            g=goes(m); runs=[]; 
            for i in w:
                if runs and i-runs[-1][-1]<=2: runs[-1].append(i)
                else: runs.append([i])
            for q in runs:
                q=list(range(q[0],q[-1]+1)); f=[(x+720)%1440 if i in q else x for i,x in enumerate(m)]
                edge=q[0]==0 or q[-1]==len(m)-1
                if g-goes(f)>=(600 if edge else 1300): O.append((n,h,side,q and A[q[0]][0]['line'],A[q[0]][0]['name'],[T.show(A[i][1]) for i in q],g-goes(f)))
from collections import Counter
K=Counter()
json.dump(O,open('work/halfday.json','w')) if not sys.argv[1:] else [print(n,'columns that seem to have no PM or no AM where the print has:',r['wrong'],'of',r['n'],'times in print of the other weight') for n,r in R.items() if r and r['wrong']>.1*r['n']]
for o in O: K[o[0]]+=len(o[5])
print(len(O),'runs,',sum(K.values()),'times on',len(K),'pages')
for n,k in K.most_common(60): print(n,k,'/',R[n]['n'],' || '.join(f"l.{o[3]} {o[4][:12]} {' '.join(o[5][:5])}" for o in [o for o in O if o[0]==n][:3])[:170])

# the mark AM or PM at the head of a column against the first time under it (or, in a column that is read upwards, the last mark at its foot)
H=[]
for f in __import__('pathlib').Path('baseline/pages').glob('*.json'):
    if sys.argv[1:] and f.stem not in N: continue
    P=json.load(open(f,encoding='utf8'))
    for t in P['tables']:
        if t.get('layout')=='across': continue
        W=[r for r in t['rows'] if r.get('cells')]; K_={}
        for r in W:
            for c in r['cells']: K_.setdefault(c['c'],[]).append((r['line'],c))
        for k,L in K_.items():
            for i in range(len(L)-1):
                a,b=L[i][1],L[i+1][1]
                if a.get('half') in('am','pm') and b.get('min') is not None and b['min']%720>=5 and (b['min']>=720)!=(a['half']=='pm') and not any(x[1].get('half') and x[1].get('t')!='half' for x in L[i+1:i+2]): H.append((f.stem,k,L[i+1][0],a['half'],b.get('raw')))
J=Counter(h[0] for h in H); print('\nmark at the head against the first time:',len(H),'on',len(J),'pages'); sys.argv[1:] or json.dump(H,open('work/headmarks.json','w'))
for n,k in J.most_common(30): print(n,k,[h[1:] for h in H if h[0]==n][:4])

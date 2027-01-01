"""Whole columns with AM and PM the wrong way round: flips.py [PAGE ...]   (halfday.py sees only stretches that make a column longer; a column turned round as a whole runs on evenly)
Three witnesses: the mark AM/PM over the column against its first time, the one under it against its last, the weight of the print. Both kinds together = surely wrong."""
import sys,json; sys.path[:0]=['tools','work']; import transcript as T, weight
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
def job(n):
    r=weight.job(n)[1]; P=T.load(T.T/f'{n}.txt'); bad={}; out=[]
    for l,h,s,c in (r or {}).get('bad',[]): bad.setdefault((l,h),set()).add(c)
    f=Path(f'baseline/pages/{n}.json'); B=json.loads(f.read_text(encoding='utf8')) if f.exists() else {'tables':[]}; marks={}
    for t in B['tables']:
        if t.get('layout')=='across': continue
        K={}
        for q in t['rows']:
            for c in q.get('cells') or []: K.setdefault(c['c'],[]).append((q['line'],c))
        for k,L in K.items():
            last=None; half=None
            for l,c in L:
                if c.get('min') is not None:
                    if half and c['min']%720>=5: marks.setdefault((t['rows'][0]['line'],k),[]).append((half=='pm')!=(c['min']>=720))
                    half=None; last=c
                elif c.get('half') in('am','pm'): half=c['half']
    from difflib import SequenceMatcher
    D=[(t['line'],i,[f"{c['h']}{c['m']:02}" for q,c in C if c and 'h' in c]) for t in P['tables'] if not t['across'] for i,(h,side,C) in enumerate(T.columns(t))]
    def twin(l,i,a):      # the same minutes in another column: the software may have measured that one (hourly buses)
        return any((l,i)!=(l2,i2) and sum(b.size for b in SequenceMatcher(None,a,b2,False).get_matching_blocks())>=.5*len(a) for l2,i2,b2 in D)
    for t in P['tables']:
        if t['across']: continue
        for i,(h,side,C) in enumerate(T.columns(t)):
            A=[(q,c) for q,c in C if c and 'h' in c]
            if len(A)<2: continue
            k=sum(T.show(c) in bad.get((q['line'],h),()) for q,c in A); m=[v for (l,c),v in marks.items() if c==i+1 and t['line']<l<=A[-1][0]['line'] ]
            M=m[0][0] if m and m[0] else None
            if (k>=max(3,.55*len(A)) or M and k>=.3*len(A) and k>=2) and not twin(t['line'],i,[f"{c['h']}{c['m']:02}" for q,c in A]): out.append((n,t['line'],i+1,h,side,k,len(A),M,r and r['auc'],' '.join(T.show(c) for q,c in A[:6])))
    return out
if __name__=='__main__':
    N=sys.argv[1:] or sorted(p.stem for p in T.T.glob('*.txt'))
    with ProcessPoolExecutor(14) as e: O=[o for x in e.map(job,N,chunksize=4) for o in x]
    O.sort(key=lambda o:(-bool(o[7]),-(o[5]/o[6])*(o[8] or 0)))
    for n,l,c,h,s,k,a,M,u,x in O: print(f"{n} table l.{l} column {c} {h[:12]} {s}: {k} of {a} in the other weight (page {u}){', mark at the head against it' if M else ''}: {x}")
    print(len(O),'columns on',len({o[0] for o in O}),'pages')

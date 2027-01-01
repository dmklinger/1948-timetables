"""Times whose print weight (light = AM, bold = PM) disagrees with the transcript, column by column: weights.py PAGE ..."""
import sys; sys.path[:0]=['tools','work']
import weight, transcript as T
for n in sys.argv[1:]:
    r=weight.job(n)[1]; P=T.load(T.T/f'{n}.txt'); bad={}; print('==',n,{k:v for k,v in (r or {}).items() if k!='bad'})
    for l,h,s,c in (r or {}).get('bad',[]): bad.setdefault((l,h),set()).add(c)
    for t in P['tables']:
        if t['across']: continue
        for i,(h,side,C) in enumerate(T.columns(t)):
            A=[(q,c) for q,c in C if c and 'h' in c]; B=[(q['line'],T.show(c)) for q,c in A if T.show(c) in bad.get((q['line'],h),())]
            if len(B)>=max(3,.25*len(A)): print(f"  line {t['line']} column {i+1} {h} ({side}): {len(B)} of {len(A)}: "+' '.join(f'{l}:{c}' for l,c in B)[:400])

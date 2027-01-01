"""twice.py PAGE ... - a page read twice (transcripts/format1 and transcripts/pages): which times does only one of the two readings have? Each is a figure to look at in the scan"""
import re,sys; from collections import Counter; from pathlib import Path
T=Path('transcripts'); num=re.compile(r'(?<![\d.:/$-])(\d{3,4})(p?)(?![\d./]|-\d)')
def times(f):      # only lines with cells
    out=Counter(); at={}
    for i,l in enumerate(f.read_text(encoding='utf8').splitlines(),1):
        if '|' not in l or l.startswith(('[','text','note','at:')): continue
        for h,p in num.findall(re.sub(r'\{[^}]*\}','',l)):
            if int(h[-2:])<60 and 1<=int(h[:-2])<=12: out[h+p]+=1; at.setdefault(h+p,[]).append(i)
    return out,at
for n in sys.argv[1:]:
    o=T/'format1'/f'{n}.txt'
    if not o.exists(): print('==',n,'has no first reading'); continue
    (a,x),(b,y)=times(o),times(T/'pages'/f'{n}.txt')
    print('==',n,sum(a.values()),sum(b.values()),'times; only first:',' '.join(f"{t}@{x[t][0]}" for t in (a-b))[:500],'| only second:',' '.join(f"{t}@{y[t][0]}" for t in (b-a))[:500])

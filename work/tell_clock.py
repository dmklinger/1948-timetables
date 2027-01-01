"""Which clock every table of a state is taken to be printed by: python work/tell_clock.py FL   (from site-data/t, as the last build left it)"""
import json,sys,glob
from collections import Counter
st=sys.argv[1]; out={}
for f in glob.glob('site-data/t/*.json'):
    d=json.load(open(f,encoding='utf8')); T=d if isinstance(d,list) else d.get('tables',[d])
    for t in T:
        c=Counter()
        for x in t.get('trips',[]):
            for s in x['segments']:
                for r in s:
                    if r.get('state')==st and r.get('time'): k=r.get('told'); c['-' if not k else ('D' if k[1] else 'S')+('h' if len(k)>2 else '')]+=1
        if c: out[t.get('mode'),t.get('id') or f,t.get('table'),t.get('operator')]=(dict(c),t.get('clock'),t.get('page_clock'))
for k,v in sorted(out.items(),key=str):
    if any(q[0]=='D' for q in v[0]): print('DAYLIGHT',k,v)
print(Counter((k[0],*sorted(v[0])) for k,v in out.items()))

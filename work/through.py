"""What the page step of publish does to the pages from the baseline: times in, times out, and names not placed."""
import sys,json,re
from pathlib import Path
from collections import Counter
sys.path.insert(0,'tools'); sys.stdout.reconfigure(encoding='utf8')
import publish as P
P.init(); tot=Counter()
for p in sorted(Path('data/parsed').glob('*_[0-9]*.json')):
    if not P.from_baseline.has(p.stem): continue
    d=json.load(open(p,encoding='utf8')); I=Counter((c['time']) for t in d['tables'] for x in t['trips'] for s in x['segments'] for c in s if c.get('time')); ds=Counter(x['days'] for t in d['tables'] for x in t['trips'])
    try: n,o,s=P.one(p)
    except Exception as e: print(p.stem,'CRASH',type(e).__name__,e); tot['crash']+=1; continue
    O=Counter((c.get('time')) for t in o for x in t['trips'] for s2 in x['segments'] for c in s2 if c.get('time')); l=I-O; g=O-I
    tot['in']+=sum(I.values()); tot['out']+=sum(O.values()); tot['gone']+=sum(l.values()); tot['new']+=sum(g.values())
    if l or g: print(p.stem,'in',sum(I.values()),'gone',sum(l.values()),'new',sum(g.values()),'tables',len(d['tables']),'->',len(o),{k:v for k,v in s.items() if isinstance(k,str) and k not in('stops','stops_resolved','tables','trips','high','medium')})
print(dict(tot))

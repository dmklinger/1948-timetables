# all buses that from_baseline ties to a train by one stop: the new ones, with a wait over 90 minutes
import sys; sys.path.insert(0,'tools'); import from_baseline as f, publish; from types import SimpleNamespace; from pathlib import Path; from collections import Counter
publish.init(); P=SimpleNamespace(**vars(publish)); m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); S=Counter()
for p in sorted(Path('data/parsed').glob('rail_*.json')):
    if p.stem<'rail_0080': continue
    d=f.load(p.stem,P); S.update({k:v for k,v in d['st'].items() if 'single' in k or 'bus' in k})
    for t in d['tables']:
        for x in t['trips']:
            if x.get('mode')=='bus' and len(x['segments'])==1 and len(x['segments'][0])==2:
                a,b=x['segments'][0]; w=(m(b)-m(a))%1440
                if w>90: print(p.stem,a['stop'],a['time'],'>',b['stop'],b['time'])
print(S)

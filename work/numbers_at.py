"the trips of a page as the site gets them, by number: work/numbers_at.py rail_0833 11 12 9-3 ..."
import sys; sys.path.insert(0,'tools'); import from_baseline as f
p,*N=sys.argv[1:]; r=f.load(p); d=r[0] if isinstance(r,tuple) else r
for i,t in enumerate(d['tables']):
    for x in t['trips']:
        if str(x['number']) in N: print(p[-3:],i,x['number'],x['direction'],x['at']['column'],' | '.join(', '.join(f"{c['stop'][:11]} {c['time']}" for c in (s if len(s)<4 else [s[0],s[-1]])) for s in x['segments'])[:250])

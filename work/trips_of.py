# the parsed trips of a table by number: trips_of.py rail_0747 5B 11 [folder ...]
import json,sys
pg,tb,no,*D=sys.argv[1:]
for d in D or ['data/parsed']:
    P=json.load(open(f'{d}/{pg}.json',encoding='utf-8'))
    for i,t in enumerate(P['tables']):
        if t.get('table')!=tb and str(i)!=tb: continue
        for k,x in enumerate(t['trips']):
            if str(x.get('number'))==no:
                print(d,i,k,'col',x.get('column'),{q:x[q] for q in('meets','branch','comes','change') if q in x})
                for s in x['segments']: print('     ',' | '.join(f"{c['stop'][:22]} {c.get('time')}" for c in (s if len(s)<9 else s[:3]+s[-4:])))

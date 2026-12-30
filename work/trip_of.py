# a numbered train as parsed: PYTHONUTF8=1 python work/trip_of.py rail_0447 1 [22 ...]   (--now: with the parser as it is now, not data/parsed)
import sys,json; sys.path.insert(0,'tools')
a=[x for x in sys.argv[1:] if x!='--now']; p,n=a[0],set(a[1:])
if '--now' in sys.argv:
    import parse; d=parse.page(p)[0]
else: d=json.load(open(f'data/parsed/{p}.json',encoding='utf8'))
for t in d['tables']:
    for x in t['trips']:
        if str(x['number']) in n:
            print(p,t['id'],t['table'],'No.',x['number'],'col',x['column'],x['direction'],x.get('train_name'),x.get('mode') or '')
            for s in x['segments']: print('   ',' · '.join(f"{c['stop'][:16]} {c.get('printed')}={c['time']}" for c in s))

# a page as publish gets it from the parsed one: pub_page.py rail_1039 [number]
import sys; sys.path.insert(0,'tools'); import from_baseline as f, publish; from types import SimpleNamespace
publish.init(); d=f.load(sys.argv[1],SimpleNamespace(**vars(publish))); print(dict(d['st']))
for t in d['tables']:
    for x in t['trips']:
        if len(sys.argv)<3 or str(x.get('number'))==sys.argv[2]: print(t.get('table'),x.get('number'),x.get('column'),' || '.join(f"{g[0]['stop']} {g[0]['time']} > {g[-1]['stop']} {g[-1]['time']}" for g in x['segments'])[:400])

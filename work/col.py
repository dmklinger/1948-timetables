"""the trips of one printed column: python work/col.py rail_0198 57 [published]"""
import json,sys
d=json.load(open(f'data/parsed/{sys.argv[1]}.json',encoding='utf-8'))
for i,t in enumerate(d['tables']):
    for x in t['trips']:
        if sys.argv[2] in (str(x.get('number')),str(x.get('head')),f"#{x.get('column')}"):
            q=[c for s in x['segments'] for c in s]
            print(i,t.get('table'),'col',x.get('column'),'no',x.get('number'),x.get('train_name'),x.get('days'),{k:v for k,v in x.items() if k in('by','link','meets','branch','mode','kind','operator','line','head','said_over')},'|',' '.join(f"{c['stop'][:16]} {c['time']}" for c in q)[:300])

# how a printed column was split into trips: work/splits.py rail_0152 5
import json,sys
sys.path.insert(0,'tools'); d=json.load(open(f'data/parsed/{sys.argv[1]}.json',encoding='utf-8'))
for i,t in enumerate(d['tables']):
    for j,x in enumerate(t.get('trips') or t.get('trains') or []):
        n=str(x.get('number') or x.get('no') or x.get('train') or '')
        if n in sys.argv[2:]:
            l=[v for v in x.values() if isinstance(v,list) and len(v)>=1 and isinstance(v[0],(dict,list))]
            print(i,j,{k:v for k,v in x.items() if not (isinstance(v,list) and v in l)},'|',*[json.dumps(v,ensure_ascii=False)[:420] for v in l]); print()

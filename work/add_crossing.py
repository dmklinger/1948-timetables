# puts a line of tools/crossings.txt into a copy of the site data, to try it without a build: python work/add_crossing.py work/data_t32 "Ft. Smith, AR" "Mena, AR" 3 "Kansas City Southern"
import json,sys
d,a,b,kind,firm=sys.argv[1:]; P=json.load(open(f'{d}/places.json',encoding='utf8')); N=json.load(open(f'{d}/network.json',encoding='utf8')); at={}
for i,p in enumerate(P): at.setdefault(f'{p[0]}, {p[1]}',i)
N['x'].append([at[a],at[b],int(kind),[i for i,o in enumerate(N['ops']) if (o if isinstance(o,str) else o[0]).startswith(firm)],0,1440]); print(N['x'][-1]); json.dump(N,open(f'{d}/network.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))

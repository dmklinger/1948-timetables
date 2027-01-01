"""Try the naming of trains by itself on the trips of the last build (SAVE3=work/keep3.pkl tools/build_site.py): name_try.py NAMES.json OUT.json"""
import sys,pickle,json,gc,time; gc.disable(); sys.path.insert(0,'tools')
from pathlib import Path
import build_site as B, trains
t=time.time(); keep,grp=pickle.load(open('work/keep3.pkl','rb')); kk=lambda p:(B.key(p[0]),p[1],grp[(B.key(p[0]),p[1]),p[2]])
for i,x in enumerate(keep): x['i_']=i
was={i:x['tn'] for i,x in enumerate(keep)}; ids=[id(x) for x in keep]
p=Path('work/try_'+Path(sys.argv[2]).stem); p.mkdir(exist_ok=True); (p/'names.json').write_bytes(Path(sys.argv[1]).read_bytes())
trains.name(keep,kk,B.miles,p/'names.json')
json.dump([[x['i_'],x['no'],x['op'],was[x['i_']],x['tn'],x['t'],[x['q'][0][1][0],x['q'][0][0],x['q'][-1][1][0],x['q'][-1][0]],id(x)==ids[x['i_']]] for x in keep if x['m']=='train' and isinstance(x['q'][0][1],tuple) and isinstance(x['q'][-1][1],tuple)],open(sys.argv[2],'w',encoding='utf8'),ensure_ascii=False)
print(f'{time.time()-t:.0f}s')

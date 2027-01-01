"""the stops whose town (group) another parse has differently: work/groups.py work/parsed_was"""
import json,glob,os,sys
from collections import Counter
C=Counter(); W=sys.argv[1]
for f in glob.glob('data/parsed/rail_*.json'):
    a=open(f,encoding='utf8').read(); b=open(W+'/'+os.path.basename(f),encoding='utf8').read()
    if a==b: continue
    A,B=[[q for t in json.loads(z)['tables'] for x in t.get('trips',[]) for s in x['segments'] for q in s] for z in (a,b)]
    if len(A)!=len(B): print('len',f)
    for q,r in zip(A,B):
        if q.get('group')!=r.get('group'): C[f[-9:-5],q['stop'],r.get('group'),q.get('group')]+=1
for k,v in C.most_common(60): print(k,v)

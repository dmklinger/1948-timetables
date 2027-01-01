"""Whose tables are they: what carrier() in parse.py gives for the bus pages whose heading or tables name several"""
import json,glob,sys; sys.path[:0]=['tools']; import parse
from collections import Counter
for p in sorted(glob.glob('baseline/pages/bus_*.json')):
    P=json.load(open(p,encoding='utf8')); C=Counter(); 
    if not any(';' in h['text'] or ' / ' in h['text'] for h in P['head']+[h for t in P['tables'] for h in t['head']] if h['key']=='company'): continue
    for t in P['tables']:
        if t.get('id') and t['id']!='said': C[parse.carrier(P,{h['key']:h['text'] for h in t['head']})]+=1
    print(P['page'],' || '.join(f'{k} x{v}' for k,v in C.items())[:330])

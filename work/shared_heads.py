"""Bus tables that name no company of their own on a page whose heading names several: whose are they? Prints page, heading, and the tables without one"""
import json,glob,re,os,sys
n=0
for p in sorted(glob.glob('baseline/pages/bus_*.json')):
    P=json.load(open(p,encoding='utf8')); h=next((x['text'] for x in P['head'] if x['key']=='company'),'')
    if ';' not in h and ' / ' not in h: continue
    L=[f"{t.get('id')}" for t in P['tables'] if t.get('type')=='table' and not any(x['key']=='company' for x in t['head']) and not any(x['key']=='kind' and 'fare' in x['text'].lower() for x in t['head'])]
    own=sum(1 for t in P['tables'] if any(x['key']=='company' for x in t['head']))
    if L: n+=1; print(P['page'],'|',h[:200],'| own',own,'| without:',' '.join(L)[:140])
print(n,'pages')

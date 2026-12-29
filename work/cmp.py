import json,sys
a,b=[json.load(open(p+'/places.json',encoding='utf8')) for p in ('work/snapshot-2026-12-29/docs/data','docs/data')]
print(type(a),len(a),len(b)); 
def L(d):
    l=d if isinstance(d,list) else d.get('places',d)
    return l
A,B=L(a),L(b); print(str(A[0])[:300] if isinstance(A,list) else list(A)[:8])
ka,kb=[{json.dumps(x,ensure_ascii=False) for x in l} for l in (A,B)]
print(len(ka-kb),len(kb-ka)); print(*sorted(ka-kb)[:25],sep='\n'); print('--'); print(*sorted(kb-ka)[:25],sep='\n')

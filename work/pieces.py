# numbered trains in more or fewer pieces than in data/parsed: PYTHONUTF8=1 python work/pieces.py
import sys,json,collections; sys.path.insert(0,'tools'); import parse
f_=lambda x:x['segments'][0][0]['stop'][:14]+' '+x['segments'][0][0]['time']+'>'+x['segments'][-1][-1]['stop'][:14]+' '+x['segments'][-1][-1]['time']+f" ({sum(map(len,x['segments']))})"
def cnt(d):
    C=collections.defaultdict(list)
    for t in d['tables']:
        for x in t['trips']:
            if x['number'] and x.get('mode')!='bus': C[(t['id'],x['number'],x['column'])].append(f_(x))
    return C
up=dn=lost=twice=0
for f in sorted(parse.IN.glob('*.json')):
    o=parse.OUT/f.name; d,l,m=parse.page(f.stem); lost+=sum(l.values()); twice+=sum(m.values())
    if not o.exists(): continue
    a,b=cnt(json.loads(o.read_text(encoding='utf8'))),cnt(d); dn+=sum(len(a[k])>len(b[k]) for k in list(a)); w=[k for k in list(b) if len(b[k])>len(a[k])]; up+=len(w); ch=[k for k in list(b) if a[k]!=b[k] and len(b[k])==len(a[k])]
    for k in w[:2]: print('MORE',k,a[k],'->',b[k])
    for k in [k for k in a if len(a[k])>len(b[k])][:2]: print('FEWER',k,a[k],'->',b[k])
    for k in ch[:2]: print('OTHER',k,a[k],'->',b[k])
print('more pieces',up,'fewer',dn,'lost',lost,'twice',twice)

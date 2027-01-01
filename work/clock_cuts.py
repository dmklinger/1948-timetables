"""columns still cut in two where the time goes back by less than 70 minutes from one stop to the next: is a change of clocks missed there? python work/clock_cuts.py"""
import json,glob,os,re
from collections import Counter
m=lambda s:int(s[:2])*60+int(s[3:]); C=Counter(); ex={}
for p in sorted(glob.glob('data/parsed/*.json')):
    d=json.load(open(p,encoding='utf-8'))
    for t in d['tables']:
        by={}
        for x in t.get('trips',[]):
            q=[c for s in x['segments'] for c in s]
            if q and x.get('column') is not None: by.setdefault((x['column'],x.get('number'),x.get('direction')),[]).append((x,q))
        for k,l in by.items():
            for (x,a),(y,b) in zip(l,l[1:]):
                back=(m(a[-1]['time'])-m(b[0]['time']))%1440
                if 15<=back<=70 and len(a)>1 and len(b)>1 and abs(y['at']['lines'][0]-x['at']['lines'][-1])<=3:
                    key=(os.path.basename(p)[:-5],t.get('table'),a[-1]['stop'][:20],b[0]['stop'][:20]); C[key]+=1; ex.setdefault(key,(k[1],a[-1]['time'],b[0]['time'],t.get('clock_text')))
if len(__import__('sys').argv)>1: C=Counter({k:v for k,v in C.items() if re.search(r'mark|beside|CT|ET|MT|PT',str(ex[k][3])) or len(set(re.findall('Eastern|Central|Mountain|Pacific|Atlantic',str(ex[k][3]))))>1})
print(len(C),sum(C.values()))
for k,v in C.most_common(60): print(v,*k,*ex[k],sep=' | ')

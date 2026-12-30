# long waits in one town inside one parsed train: PYTHONUTF8=1 python work/waits.py [minutes]
import sys,json,glob,re
lim=int(sys.argv[1]) if len(sys.argv)>1 else 120; m=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); t_=lambda n:re.sub(r'[^a-z]','',re.sub(r'\([^)]*\)|\{[^}]*\}','',n.lower())); L=[]
for f in sorted(glob.glob('data/parsed/*.json')):
    d=json.load(open(f,encoding='utf8')); b=json.load(open(f.replace('data/parsed','baseline/pages').replace('data\\parsed','baseline\\pages'),encoding='utf8'))
    rows={r['line']:r for t in b['tables'] for r in t['rows']}
    for t in d['tables']:
        for x in t['trips']:
            if x.get('mode')=='bus' or x.get('change'): continue
            c=[q for s in x['segments'] for q in s]
            for p,q in zip(c,c[1:]):
                w=(m(q)-m(p))%1440
                if t_(p['stop'])==t_(q['stop']) and w>=lim and w<1300:
                    lo,hi=sorted((p['line'],q['line'])); mid=[rows[i].get('text') or rows[i]['type'] for i in range(lo+1,hi) if i in rows]
                    L.append((w,f[-14:-5],x['number'],p['stop'][:22],p['time'],q['time'],q.get('mark',''),' / '.join(mid)[:110]))
print(len(L)); [print(*l,sep=' | ') for l in sorted(L,key=lambda l:(l[0],l[1]))]

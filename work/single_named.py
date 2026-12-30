# single-time buses and connections whose sign or brace names the town where they meet the train: PYTHONUTF8=1 python work/single_named.py
import sys,collections,re; sys.path.insert(0,'tools'); import parse,json
C=collections.Counter(); ex=collections.defaultdict(list)
for f in sorted(parse.IN.glob('*.json')):
    P=json.loads(f.read_text(encoding='utf8')); d=parse.page(f.stem)[0]; S={s['sign']:s['text'] for t in P['tables'] for s in t['signs']}|{s['sign']:s['text'] for s in P['signs']}
    marks={r['line']:r['stop'].get('marks',[]) for t in P['tables'] for r in t['rows'] if r['type']=='stop'}
    for t in d['tables']:
        for x in t['trips']:
            c=[q for s in x['segments'] for q in s]
            if 'meets' not in x or type(x['meets']) is not int or len(c)!=1: continue
            q=c[0]; said=' '.join(S.get(z,'') for z in [*(q.get('mark') or ''),*marks.get(q['line'],[])])
            T=[y for y in t['trips'] if y['column']==x['column'] and y.get('mode')!='bus' and not y.get('change')]; H=[h for y in T for s in y['segments'] for h in s]
            n=[h for h in H if len(parse.plain_town(h['stop']))>3 and parse.plain_town(h['stop']) in parse.plain_town(said)]
            k=('bus' if x.get('mode')=='bus' else 'link','named' if n else 'not named'); C[k]+=1; ex[k].append((f.stem,q['stop'][:22],q['time'],q.get('type'),said[:90],n and n[0]['stop'][:16]+' '+n[0]['time']))
print(C)
for k,v in ex.items():
    seen=collections.Counter()
    for e in v:
        seen[e[0]]+=1
        if seen[e[0]]<3 and sum(seen.values())<400: print(*k,*e,sep=' | ')

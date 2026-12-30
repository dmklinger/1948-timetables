# buses and connections printed inside a train's column that show only one town: PYTHONUTF8=1 python work/one_town.py
import sys,json,re,collections; sys.path.insert(0,'tools'); import parse
C=collections.Counter(); show=[]
for f in sorted(parse.IN.glob('*.json')):
    d=parse.page(f.stem)[0]
    for t in d['tables']:
        for x in t['trips']:
            if not x.get('meets') is not None and 'meets' not in x: continue
            c=[q for s in x['segments'] for q in s]; towns={q.get('group') or parse.plain_town(q['stop']) for q in c}
            k=('bus' if x.get('mode')=='bus' else 'link' if x.get('change') else 'other'); C[k,'one town' if len(towns)==1 else 'more']+=1
            if len(towns)==1:
                T=[q for s in t['trips'][x['meets']]['segments'] for q in s] if isinstance(x['meets'],int) and not isinstance(x['meets'],bool) else []
                lo=[q for q in T if q['line']<c[0]['line']]; hi=[q for q in T if q['line']>c[0]['line']]
                pr,nx=(hi,lo) if x['direction']=='up' else (lo,hi); a=max(pr,key=lambda q:-abs(q['line']-c[0]['line']),default=None); b=min(nx,key=lambda q:abs(q['line']-c[0]['line']),default=None)
                C[k,'ends' if a and not b else 'begins' if b and not a else 'middle' if a else 'no train', c[0].get('type')]+=1
                show.append((k,f.stem,x['direction'],a and a['stop'][:16]+' '+a['time'],'['+' '.join(q['stop'][:20]+' '+q['time']+' '+(q.get('type') or '-')[:3] for q in c)[:90]+']',b and b['stop'][:16]+' '+b['time']))
for k,v in C.most_common(): print(k,v)
import random; random.seed(2); [print(*x,sep=' | ') for x in sorted(random.sample([s for s in show if s[0]=='bus'],min(40,sum(s[0]=='bus' for s in show))),key=lambda s:s[1])]

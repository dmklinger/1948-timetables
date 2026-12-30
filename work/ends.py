# buses that got their end at the train: PYTHONUTF8=1 python work/ends.py [how many to show per page]
import sys,collections; sys.path.insert(0,'tools'); import parse
k=int(sys.argv[1]) if len(sys.argv)>1 else 2; C=collections.Counter(); ex=[]; seen=collections.Counter()
for f in sorted(parse.IN.glob('*.json')):
    d,l,m=parse.page(f.stem)
    if l or m: print('LOST',f.stem,dict(l),dict(m))
    for t in d['tables']:
        for x in t['trips']:
            c=[q for s in x['segments'] for q in s]
            if x.get('mode')=='bus' and 'meets' in x:
                j=any(q.get('joint') for q in c); C['one time' if len(c)==1 else 'end from the train' if j else 'printed whole']+=1
                if j:
                    e=' '.join(q['stop'][:20]+' '+q['time']+('*' if q.get('joint') else '') for q in c)
                    if (f.stem,e) not in seen and sum(a[0]==f.stem for a in ex)<k: ex.append((f.stem,e))
                    seen[f.stem,e]+=1
print(dict(C)); [print(*e,sep=' | ') for e in ex]

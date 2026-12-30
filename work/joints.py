# coaches of one town that got (or lack) their end at the train: PYTHONUTF8=1 python work/joints.py
import sys,collections; sys.path.insert(0,'tools'); import parse
n=no=0; L=[]
for f in sorted(parse.IN.glob('*.json')):
    d,l,m=parse.page(f.stem)
    if l or m: print('LOST/TWICE',f.stem,dict(list(l.items())[:3]),dict(list(m.items())[:3]))
    for t in d['tables']:
        for x in t['trips']:
            c=[q for s in x['segments'] for q in s]
            if x.get('mode')=='bus' and 'meets' in x and len(c)>1:
                j=any(q.get('joint') for q in c); one=len({q.get('group') or parse.plain_town(q['stop']) for q in c if not q.get('joint')})==1
                if one: n+=j; no+=not j; L.append((f.stem,x['direction'],'JOINT' if j else 'none',' '.join(q['stop'][:18]+' '+q['time']+('*' if q.get('joint') else '') for q in c)))
print('given an end',n,'without',no); seen=collections.Counter()
for l in L:
    seen[l[0],l[2]]+=1
    if seen[l[0],l[2]]<=(12 if l[2]=='JOINT' else 6): print(*l,sep=' | ')

# every sign and note whose meaning changes against another meaning.py: PYTHONUTF8=1 python work/days_diff.py work/meaning.before_short_days.py
import sys,json,glob,collections,importlib.util; sys.path.insert(0,'tools'); import meaning as B
sp=importlib.util.spec_from_file_location('old',sys.argv[1]); A=importlib.util.module_from_spec(sp); src=open(sys.argv[1],encoding='utf8').read().replace('Path(__file__)',"Path('tools/meaning.py')"); exec(compile(src,'old','exec'),A.__dict__)
T=collections.Counter()
for f in glob.glob('baseline/pages/*.json'):
    P=json.load(open(f,encoding='utf8'))
    for s in P['signs']+[s for t in P['tables'] for s in t['signs']]: T[s['text']]+=1
    for t in P['tables']:
        for a in t['about']: T[a['text']]+=1
        for r in t['rows']:
            if r.get('text'): T[r['text']]+=1
n=0
for x,k in T.most_common():
    a,b=A.meaning(x),B.meaning(x)
    if a!=b: n+=1; print(k,x[:110],'|',{q:a.get(q) for q in {*a,*b} if a.get(q)!=b.get(q)},'->',{q:b.get(q) for q in {*a,*b} if a.get(q)!=b.get(q)})
print(len(T),'texts,',n,'changed')

# where parse.apart() cuts a table at a printed line.   PYTHONUTF8=1 python work/apart.py
import sys,json,glob; sys.path.insert(0,'tools'); import parse
from meaning import meaning,STAR
k=0
for f in sorted(glob.glob('baseline/pages/*.json')):
    P=json.load(open(f,encoding='utf8'))
    for i,t in enumerate(P['tables']):
        rows=t.get('rows') or []; M={}
        def means(s):
            if s not in M: x=t['uses'].get(s); M[s]=meaning(x) if x else {'days':STAR[s]} if s in STAR else {}
            return M[s]
        for l in sorted(parse.apart(rows,means,{c for c,x in enumerate(t['columns']) if x.get('side')=='right'})):
            j=next(j for j,r in enumerate(rows) if r['line']==l); a,b=rows[j-1],rows[j+1]; k+=1
            print(P['page'],t.get('id'),'|',a['stop']['name'][:28],[x.get('raw','')for x in a['cells']][:7],'|',b['stop']['name'][:28],[x.get('raw','') for x in b['cells']][:7])
print(k)

# which columns tools/forks.py would cut, without a build: PYTHONUTF8=1 work/venv/Scripts/python work/forks_try.py [page ...]
import sys,json,re; from pathlib import Path; from collections import Counter; from multiprocessing import Pool
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'tools'))
def one(name):
    import parse; P=parse.page(name); P=P[0] if isinstance(P,tuple) else P; return name,{(t['id'],c['line']):c['mi'] for t in P['tables'] for x in t['trips'] for s in x['segments'] for c in s if c.get('mi')}
if __name__=='__main__':
    names=sys.argv[1:] or sorted(p.stem for p in (R/'baseline/pages').glob('rail_*.json'))
    with Pool(8) as p: MI=dict(p.imap_unordered(one,names,8))
    import build_site as B, forks; B.init(); st=Counter(); n=0
    from math import radians,sin,cos,asin,sqrt
    def miles(a,b): x=sin(radians(b[0]-a[0])/2)**2+cos(radians(a[0]))*cos(radians(b[0]))*sin(radians(b[1]-a[1])/2)**2; return 7918*asin(sqrt(x))
    def where(c):
        g=B.G.get(c.get('state'),{}).get(B.key(c['stop'])); return g[0][:2] if g else None
    for name in names:
        f=R/f'site-data/t/{name}.json'
        if not f.exists() or not MI.get(name): continue
        for t in json.load(open(f,encoding='utf-8')):
            C=[c for x in t['trips'] for s in x['segments'] for c in s]
            for c in C:
                if m:=MI[name].get((t['id'],c.get('line'))): c['mi']=m
            T=forks.tree(C,where,miles)
            if not T: continue
            st['tables']+=1; seen=[]
            for x in t['trips']: x['cut']=set(); forks.cut(x,T,miles,st,B.mins,seen)
            if seen: n+=1; print(t['id'],len(seen),seen[:3])
    print(st,'tables cut',n)

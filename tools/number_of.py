"""The number of a branch: what stands in the column of a train, and comes to it from another side, has the number under which another table of the Guide prints it. In the column of No. 26 from Kansas City to Milwaukee stands also 'Sioux Falls 4:40, Sioux City 7:10, Savanna 5:00': that is No. 108, by its own table.
python tools/number_of.py [how many]    lists what it finds"""
import json,re,sys
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
IN=Path(__file__).resolve().parent.parent/'data/parsed'
from parse import plain_town
nos=lambda s:frozenset(re.findall(r'\d+',re.sub(r'@\d+','',str(s or ''))))
at=lambda x:[(plain_town(c['stop']),c['time']) for g in x['segments'] for c in g if c.get('time')]
@lru_cache(None)
def index():
    D=defaultdict(list); N=[]
    for f in sorted(IN.glob('rail_*.json')):
        for t in json.loads(f.read_text(encoding='utf8'))['tables']:
            for x in t['trips']:
                if x.get('mode') or not nos(x.get('number')) or 'branch' in x: continue
                k=len(N); N.append((nos(x['number']),f.stem,t['id'],str(x['number'])))
                for q in dict.fromkeys(at(x)): D[q].append(k)
    return D,N
def number_of(x,page=None):
    "the number that other columns give to these stops at these times, if it is not that of the column; None: no other, or not sure; empty: others have these stops, and none of them under this number"
    own=nos(x.get('number')); l=list(dict.fromkeys(at(x)))
    if len(l)<3 or not own: return None
    D,N=index(); C=Counter(k for q in l for k in D.get(q,()) if N[k][1:3]!=(page,x.get('_table')))
    if any(n>=.6*len(l) and N[k][0]&own for k,n in C.items()): return None      # its own number too
    V=defaultdict(int)
    for k,n in C.items():
        if n>=max(3,.7*len(l)) and len(N[k][0])==1: V[next(iter(N[k][0]))]=max(V[next(iter(N[k][0]))],n)
    if len(V)==1: return max(V,key=V.get)
    # Sioux Falls 4:40, Sioux City, Omaha, Des Moines, Savanna: the connections of several trains, and none of them No. 26
    seen=[q for q in l if any(N[k][1:3]!=(page,x.get('_table')) for k in D.get(q,()))]; mine=[q for q in l if any(N[k][1:3]!=(page,x.get('_table')) and N[k][0]&own for k in D.get(q,()))]
    return '' if len(seen)>=max(3,.7*len(l)) and len(mine)<2 else None
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); k=Counter(); show=int(sys.argv[1]) if len(sys.argv)>1 else 40
    for f in sorted(IN.glob('rail_*.json')):
        for t in json.loads(f.read_text(encoding='utf8'))['tables']:
            for x in t['trips']:
                if x.get('mode') or 'branch' not in x: continue
                k['branches']+=1; z=number_of(dict(x,_table=t['id']),f.stem)
                if z is not None:
                    k['with another number' if z else 'not its number']+=1
                    if not z and k['not its number']%max(1,600//show)==0: l=at(x); print(t['id'],t['table'],x['number'],'->',z,'|',*l[0],'>',*l[1],'>',*l[-1],len(l))
    print(dict(k))

"""the lone towns that from_baseline.fork_ makes a branch of"""
import sys,json,glob; sys.path.insert(0,'tools'); sys.stdout.reconfigure(encoding='utf8'); import publish as P; P.init(); import from_baseline as B
was=B.fork_; L=[]; now=''
def f(c,h):
    r=was(c,h)
    if r: L.append((now,h.get('number'),[(q['stop'],q['time']) for q in r]))
    return r
B.fork_=f
for p in sorted(glob.glob('data/parsed/rail_*.json')):
    now=p[-14:-5]
    try: B.load(now)
    except TypeError: B.load(P,now)
print(len(L)); [print(*x) for x in L[::max(1,len(L)//45)]]

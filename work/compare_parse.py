"""compare_parse.py [PAGE-START ...] - what the parse.py in the working folder reads otherwise than the committed one; nothing is written. Without a page: both guides, 8 parts side by side, about 20 s"""
import sys,subprocess,importlib.util,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path[:0]=[str(ROOT/'tools')]; sys.stdout.reconfigure(encoding='utf8')
def load(name,src):
    m=types.ModuleType(name); m.__file__=str(ROOT/'tools/parse.py'); m.__name__=name; sys.modules[name]=m; exec(compile(src,name,'exec'),m.__dict__); return m
def rows(doc):
    o=[]
    for i,t in enumerate(doc['tables']):
        for x in t['trips']:
            S=[c for s in x['segments'] for c in s]; o.append(f"{i} {x.get('number')} {x.get('train_name') or ''} {x.get('mode','')} {'meets' if 'meets' in x else ''} {x.get('days')} {len(S)}: "+' '.join(f"{c['stop'][:13]} {c['time']}{c.get('by') or ''}" for c in (S if len(S)<7 else S[:3]+S[-3:])))
    return o
A=sys.argv[1:]
if A[:1]!=['-part']:
    N=[p.stem for p in sorted((ROOT/'baseline/pages').glob('*.json')) if not A or any(p.stem.startswith(a) for a in A)]
    P=[subprocess.Popen([sys.executable,__file__,'-part',*N[i::8]],stdout=subprocess.PIPE) for i in range(8) if N[i::8]]; out=[p.communicate()[0].decode('utf8','replace') for p in P]; n=sum(o.count('\n==') +o.startswith('==') for o in out); print(*[o for o in out if o.strip()],sep=''); print(n,'of',len(N),'pages changed'); sys.exit()
old=load('old_parse',subprocess.run(['git','show','HEAD:tools/parse.py'],capture_output=True,cwd=ROOT).stdout.decode('utf8')); new=load('new_parse',(ROOT/'tools/parse.py').read_text(encoding='utf8'))
for n in A[1:]:
    (a,*_),(b,l,m)=old.page(n),new.page(n); a,b=rows(a),rows(b)
    if a!=b or l or m: print('==',n,'LOST' if l else '','TWICE' if m else ''); print(*[' - '+z for z in a if z not in b]+[' + '+z for z in b if z not in a],sep='\n')

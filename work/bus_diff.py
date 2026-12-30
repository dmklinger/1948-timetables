# bus segments that differ between two parsers, all pages: python work/bus_diff.py OLD.py
import sys,importlib.util,glob,os
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'tools')
f=lambda d:{(t['id'],str(x['number']),x['column'],x['direction'],x.get('mode'),' · '.join(q['stop'][:24]+' '+q['time'] for z in x['segments'] for q in z)) for t in d['tables'] for x in t['trips']}
def one(p):
    import parse; s=importlib.util.spec_from_file_location('old',sys.argv[1]); old=importlib.util.module_from_spec(s); s.loader.exec_module(old); a,b=f(old.page(p)[0]),f(parse.page(p)[0]); return [('-',*x) for x in sorted(a-b)]+[('+',*x) for x in sorted(b-a)]
if __name__=='__main__':
    P=sorted(os.path.basename(p)[:-5] for p in glob.glob('baseline/pages/*.json'))
    with ProcessPoolExecutor(6) as E:
        for r in E.map(one,P,chunksize=20):
            for x in r: print(*[str(v)[:260] for v in x])

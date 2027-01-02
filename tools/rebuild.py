"""From the read pages to the finished site, and then every check:  python tools/rebuild.py            (about twelve minutes)
With PROFILE=1 it also writes down where the joining spends its time (work/log/join.cpuprofile).
Only the later steps:  python tools/rebuild.py --from build      steps: finalize, baseline (transcripts/pages to tokens), parse (tokens to trips), names (the railroads' lists of named trains), publish, build, cars, join, trips, sections, split (a file of departures for every town), stamp, check
The step before these, reading the scans (run_all, hlines, bold, marks, centre, readcells, names, headnums), takes hours and is needed only for new scans.
Everything is built in work/building; docs/data, which the site shows, gets it in one go after the step split. Until then the site shows the last build."""
import os,shutil,subprocess,sys,time
from pathlib import Path
R=Path(__file__).resolve().parent.parent; PY=sys.executable
BUILDING='work/building'      # the steps before stamp read and write here (the setting DATA)
LIMIT=dict(join=30,build=30,trips=8,check=8)      # minutes; the usual times are 7, 4, 1 and 1. A step that takes longer than this is caught in a loop
def limited(c,most,**kw):
    p=subprocess.Popen(c,**kw)
    try: out,_=p.communicate(timeout=most)
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill','/T','/F','/PID',str(p.pid)],capture_output=True) if os.name=='nt' else p.kill()      # with what it has started itself
        out,_=p.communicate(); out+=f'\nSTOPPED after {most//60} minutes: it seems to be caught in a loop (node work/where.mjs PID tells where, while it runs)\n'.encode()
    return subprocess.CompletedProcess(c,p.returncode,out)
STEPS=[('finalize',[PY,'tools/finalize.py']),('baseline',[PY,'tools/baseline.py']),('parse',[PY,'tools/parse.py']),('names',[PY,'tools/names.py']),('publish',[PY,'tools/publish.py']),('build',[PY,'tools/build_site.py']),('cars',[PY,'tools/cars.py']),('join',['node','--max-semi-space-size=128',*(['--cpu-prof','--cpu-prof-dir=work/log','--cpu-prof-name=join.cpuprofile'] if os.environ.get('PROFILE') else []),'tools/join_runs.mjs']),('trips',['node','--max-semi-space-size=128','--max-old-space-size=10000','tools/share_runs.mjs']),('sections',['node','tools/sections.mjs']),('split',['node','--max-old-space-size=10000','tools/split.mjs']),('stamp',['node','tools/stamp.mjs']),('check',['node','tools/check.mjs'])]
def publish_():
    "the finished files to where the site has them: first beside the old ones, then one renaming each, so that no page finds half a file"
    new,out=R/BUILDING,R/'docs/data'; late=out/'towns_new'; shutil.rmtree(late,ignore_errors=True); shutil.copytree(new/'towns',late)
    for f in new.glob('*.json'): shutil.copyfile(f,out/(f.name+'_new'))
    for f in new.glob('*.json'): os.replace(out/(f.name+'_new'),out/f.name)
    shutil.rmtree(out/'towns',ignore_errors=True); os.rename(late,out/'towns')
if __name__=='__main__':
    names=[n for n,_ in STEPS]
    if len(sys.argv)>1 and '--from' not in sys.argv: sys.exit('usage: python tools/rebuild.py [--from '+'|'.join(names)+']')      # anything else must not start a rebuild
    first=sys.argv[sys.argv.index('--from')+1] if '--from' in sys.argv else names[0]
    if first not in names: sys.exit('steps: '+', '.join(names))
    (R/'work/log').mkdir(parents=True,exist_ok=True)
    if not (R/BUILDING).exists(): shutil.copytree(R/'docs/data',R/BUILDING,ignore=shutil.ignore_patterns('towns'))
    for n,c in STEPS[names.index(first):]:
        here={} if n in ('stamp','check') else {'DATA':BUILDING}
        t=time.time(); p=limited(c,LIMIT.get(n,20)*60,cwd=R,env={**os.environ,**here,'PYTHONUTF8':'1','PYTHON':PY,'W':os.environ.get('W',str(max(2,(os.cpu_count() or 4)-2)))},stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (R/f'work/log/{n}.txt').write_bytes(p.stdout); print(f'{n:9}{time.time()-t:5.0f} s'+('' if not p.returncode else '  FAILED'),flush=True)
        if n=='check' or p.returncode: print(p.stdout.decode('utf8','replace')[-6000:])
        if n=='split' and not p.returncode: publish_()
        if p.returncode: sys.exit(1)      # a step that fails leaves the later ones undone

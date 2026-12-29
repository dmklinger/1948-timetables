"""Regression test: finished JSON vs hand transcriptions (24h time, AM/PM and days included)."""
import json,pathlib,sys
sys.stdout.reconfigure(encoding='utf8'); R=pathlib.Path(__file__).resolve().parent.parent
def flat(p): return [c['time'] for c in p['calls'] if c['time']]
D={'daily':7,'except_sunday':6,'except_saturday':6,'sunday_only':1}
for src,page in (('bus-0664','bus_0301'),('rail-mec-005','rail_0100')):
    T=json.load(open(R/f'data/tables/{src}.json',encoding='utf8')); P=json.load(open(R/f'data/pages/{page}.json',encoding='utf8'))
    G=[x for t in P['tables'] if t['table']==T['table'] for x in t['trips']]; ok=tot=dok=perfect=0; bad=[]
    for t in T['trips']:
        want=flat(t)+[c['time'] for k in t['connections'] for c in k['calls'] if c['time']]
        best=max(G,key=lambda g:2*(g['number']==t['number'])+len(set(want)&{c['time'] for s in g['segments'] for c in s})); got=[c['time'] for s in best['segments'] for c in s]; pool=got[:]; h=0
        for w in want:
            if w in pool: pool.remove(w); h+=1
        ok+=h; tot+=len(want); perfect+=h==len(want) and not pool; dok+=bool(best['days'] and D.get(best['days'])==len(t['days']))
        if h<len(want): bad.append((t['number'],best['confidence'],[w for w in want if w not in got],pool))
    print(f'{src}: times incl AM/PM {ok}/{tot} = {ok/tot:.1%}; trips fully right {perfect}/{len(T["trips"])}; days right {dok}'); [print('   ',b) for b in bad]

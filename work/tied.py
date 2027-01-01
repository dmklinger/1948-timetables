"""The buses tied to trains, on the trips saved before the naming (work/keep3.pkl): tied.py 'bus operator' 'town' -> every bus of it and the trains it hangs on"""
import pickle,sys,collections,gc; gc.disable()
keep,grp=pickle.load(open('work/keep3.pkl','rb')); g=lambda x:[(c[1][0],f"{c[0]//60%24}:{c[0]%60:02}") for c in x['q'] if isinstance(c[1],tuple)]
of=collections.defaultdict(set)
for x in keep:
    for z in x.get('coaches',()): of[id(z)].add(f"{x['no']} {x['tn'] or ''}".strip())
for a in sys.argv[1:]:
    op,town=a.split('|'); print('##',a); seen=set()
    for y in keep:
        if y['m']=='bus' and (y['op'] or '').startswith(op) and any(t==town for t,_ in g(y)):
            k=(g(y)[0],g(y)[-1],y['t'],tuple(sorted(of[id(y)]))[:4])
            if k not in seen and len(seen)<14: seen.add(k); print('  ',*k)

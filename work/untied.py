"""Why a bus printed in the column of a train is not tied to it (work/keep3.pkl): counts and samples by reason"""
import pickle,re,collections,gc; gc.disable()
keep,grp=pickle.load(open('work/keep3.pkl','rb')); D=1440
g=lambda x:[c for c in x['q'] if isinstance(c[1],tuple)]; town=lambda c:c[1][:2]; dg=lambda n:set(re.findall(r'\d+',re.sub('@.*','',n or ''))); tied={id(z) for x in keep for z in x.get('coaches',())}
by=collections.defaultdict(list); nos=collections.defaultdict(list)
for x in keep:
    if x['m']=='train':
        for n in dg(x['no']): by[x['op'],n].append(x); nos[n].append(x)
C=collections.Counter(); ex=collections.defaultdict(list); hm=lambda m:f"{m//60%24}:{m%60:02}"
for y in keep:
    if y['m']!='bus' or not isinstance(y.get('col'),tuple) or len(y['col'])<3 or id(y) in tied: continue
    b=g(y); T=[x for n in dg(y['col'][2]) for x in by.get((y['op'],n),())]
    if not b: C['no town']+=1; continue
    if len(b)<2: r='one stop'
    elif not T: r='no such train of this company' + (', but of another' if any(nos[n] for n in dg(y['col'][2])) else '')
    else:
        near=[(abs((c[0]-e[0]+720)%D-720),town(c)) for x in T for c in g(x) for e in(b[0],b[-1]) if town(c)==town(e)]
        r='another hour at the junction' if near else 'junction not among its towns'
    C[r]+=1; ex[r].append((y['op'][:16],y['col'][2],b[0][1][0]+' '+hm(b[0][0]),b[-1][1][0]+' '+hm(b[-1][0]),[hm(c[0]) for x in T for c in g(x) if b and town(c) in(town(b[0]),town(b[-1]))][:4]))
print(C)
for r,l in ex.items(): print('##',r); [print('  ',*e) for e in l[::max(1,len(l)//9)][:9]]

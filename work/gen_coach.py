# lines for tools/in_words.txt from the transcripts: the railroads' coaches between New York and their trains
import sys,re; sys.path.insert(0,'tools'); sys.stdout.reconfigure(encoding='utf8'); import transcript as T
P=T.load('transcripts/pages/rail_0412.txt'); D=lambda c:(c['h']%12+12*c['pm'])*60+c['m']; W=lambda c:f"{c['h']}:{c['m']:02}{'p' if c['pm'] else 'a'}"
NAME={'42d Street Station (122 E. 42d St.) (Opp. Grand Cent. Term. and Commodore Hotel)':'42d Street Station, 122 East 42d Street','Rockefeller Center Station (49th Street and Rockefeller Plaza)':'Rockefeller Center Station, 49th Street','Columbus Circle Sta. (Broadway and 59th St.)':'Columbus Circle Station, Broadway and 59th Street','Brooklyn Sta. (Washington and Johnson Sts.)':None}
def name(s):
    s=re.sub(r'^(Lve|Arr)\. ','',s)
    if s in NAME: s=NAME[s]
    if s is None: return 'Brooklyn (Washington and Johnson Streets), NY'
    s=re.sub(r' \((.*)\)$',r', \1',s).replace('Aves.','Avenues').replace('Ave.','Avenue').replace('Sts.','Streets').replace('St.','Street')
    return f'New York ({s}), NY'
out=[]
for t in P['tables'][:2]:
    west='Westward' in t['title']; heads=t['cols'].split('|')[1].split(); rows=t['rows']; groups=[]; g=[]; inside=False
    for r in rows:
        if 'open' in r: inside=True; continue
        if 'close' in r: inside=False; groups.append(g); g=[]; continue
        if inside and ('text' in r or 'rule' in r):
            if g: groups.append(g); g=[]
            continue
        if inside and 'right' in r: g.append(r)
    groups=[g for g in groups if g]; jc=next(r for r in rows if 'Jersey City' in r.get('name',''))
    for g in groups:
        trips={}
        for i,h in enumerate(heads):
            c=[(r,T.cell(r['right'][i])) for r in g]; c=[(name(r['name']),x) for r,x in c if x and 'h' in x]
            if not c: continue
            j=T.cell(jc['right'][i]) or T.cell(jc['right'][heads.index(h.split('@')[0])]); jt=W(j)
            if not west and h.startswith('528'): jt={'528':'6:40a','528@2':'7:30a','528@3':'7:58a'}[h]
            c=c+[('Jersey City, NJ',jt)] if west else [('Jersey City, NJ',jt)]+c
            trips.setdefault(tuple(n for n,_ in c),[]).append(' '.join(x if isinstance(x,str) else W(x) for _,x in c))
        for k,v in trips.items(): out.append(f"rail 412 bus Baltimore & Ohio Railroad = {' > '.join(k)}: D {', '.join(v)}")
P=T.load('transcripts/pages/rail_0138.txt'); by={}
for t in P['tables']:
    rows=[r for r in t['rows'] if 'name' in r]; a=next((r for r in rows if 'Times Square' in r['name']),None); b=next((r for r in rows if r['name'].startswith('Susquehanna Transfer')),None)
    if not a: continue
    side='right' if any(x!='-' for x in a.get('right',[])) else 'left'
    for x,y in zip(a[side],b[side]):
        x,y=T.cell(x),T.cell(y)
        if not x or 'h' not in x: continue
        assert y and 'h' in y,(x,y)
        s=x['sign'].replace('●',''); d={'k':'K','t':'X','d':'W','†':'X','§':'S'}[s]; by.setdefault(d,[]).append((D(x),f'{W(x)} {W(y)}'))
for d,l in by.items(): out.append(f"rail 138 bus New York, Susquehanna & Western Railroad = New York (Times Square Bus Terminal), NY > Susquehanna Transfer, NJ: {d} {', '.join(v for _,v in sorted(set(l)))}")
print('\n'.join(out))

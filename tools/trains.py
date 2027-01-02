"""Which named train a printed table belongs to.

A number alone gives no name, because railroads reuse numbers on other lines: the table must also meet, at some place and at the same time, one that has the name
printed on it. A table printed without any name gets one when it runs along with that train and with no other named train as far."""
from rapidfuzz import fuzz
import json,re,os
from functools import lru_cache
from collections import Counter,defaultdict
W=4      # minutes two railroads may differ by
NUM,NUM1='(?<![A-Z0-9])[0-9]+','(?<![A-Z0-9])0*([1-9][0-9]*)'      # the numbers over a column; N45 of the New Haven, the Sunday local to New Canaan, is not its No. 45
def misnumbered(keep,kk,NN):
    """No. 23 read as No. 3, which would make the Grand Canyon the California Limited: at every town the column has another hour than all the other columns of that number, and those agree with one another.
    It has the number of the columns it does agree with, if there are such; otherwise its number is not known. A name that goes with the misread number goes too; another one, printed over the column, stays."""
    D=1440; one=lambda x:x['m']=='train' and re.fullmatch('[1-9][0-9]*',x['no'] or ''); near=lambda a,b:abs((a-b+D*1.5)%D-D/2)<=2; by=defaultdict(list); at=defaultdict(list); M={}; show=Counter(); lost=0
    for x in keep:
        if not one(x): continue
        m=defaultdict(set); [m[kk(c[1])].add(c[0]%D) for c in x['q'] if isinstance(c[1],tuple)]; M[id(x)]=m; by[x['op'],x['no']].append(x)
        for p,t in m.items():
            for v in t: at[x['op'],p,v].append(x)
    def agree(a,b): same=[any(near(v,w) for v in t for w in b[p]) for p,t in a.items() if p in b]; return sum(same),len(same)
    for (op,no),l in by.items():
        if len(l)<3: continue
        # the columns that share a minute somewhere are one train, also when two of them carry the same misreading; the largest such group has the number
        n=len(l); V=[[agree(M[id(x)],M[id(y)]) for y in l] for x in l]; group=list(range(n))
        for i in range(n):
            for j in range(i):
                if V[i][j][0] and group[i]!=group[j]: a,b=group[i],group[j]; group=[b if g==a else g for g in group]
        size=Counter(group)
        for i,x in enumerate(l):
            # over the same line, that is half the towns of the shorter one: the Harlem Division has a No. 22 too, which meets the Lake Shore Limited at New York only
            m=M[id(x)]; z=size[group[i]]; o=[j for j in range(n) if group[j]!=group[i] and V[i][j][1]>=max(2,.5*min(len(m),len(M[id(l[j])]))) and size[group[j]]>=2*z]
            if len(o)<2 or sum(V[i][j][1] for j in o)<(4 if z==1 else 3) or not any(V[j][k][0]>1 for j in o for k in o if k<j): continue
            votes=Counter(); [votes.update({y['no'] for v in t for d in range(-1,2) for y in at.get((op,p,(v+d)%D),()) if y['no']!=no}) for p,t in m.items()]; votes.pop(no,None); best=votes.most_common(2)
            x['was_']=best[0][0] if best and best[0][1]>=3 and best[0][1]>=.6*len(m) and (len(best)<2 or best[1][1]<best[0][1]) else ''
    for x in keep:
        if 'was_' in x:
            w=x.pop('was_'); show[x['op'][:24],x['no'],w or '-']+=1; own=x['tn'] and x['tn']==NN.get(f"{x['op']}|{int(x['no'])}"); x['no']=w or None
            if own: x['not']=x['tn']; x['tn']=None
    print('columns with the number of another train',sum(show.values()),'number found',sum(n for (_,_,w),n in show.items() if w!='-'),show.most_common(12))
def name(keep,kk,miles,path):
    """Names for all; then the trains that a through table takes past their terminal are cut there, and the names are given once more."""
    for x in keep:
        if x['tn']=='-': x['tn']=None; x['not']='-'      # corrections.txt: the Guide has no name there, and its number is to give it none
    misnumbered(keep,kk,json.load(open(path,encoding='utf8')).get('numbers',{}) if path.exists() else {})
    was=[x['tn'] for x in keep]; settle(keep,kk,miles,path); cut,beyond,link=terminals(keep,kk,json.load(open(path,encoding='utf8')) if path.exists() else {}); done={id(x) for x,*_ in cut}|{id(x) for x,_ in beyond}; more=[(x,*x['cut_']) for x in keep if 'cut_' in x and id(x) not in done]; cut+=more; print('cut where the cars of the list end',len(more),Counter(m[3] for m in more).most_common(99))
    for x,n in zip(keep,was): x['tn']=n
    for x,title in beyond: x['tn']=None; x['not']=title
    for x,i,first,title in cut:      # first: the named train is the part before the wait
        x.pop('cut_',None); y=dict(x,q=x['q'][i:]); x['q']=x['q'][:i]
        other=y if first else x; other['tn']=None; other['no']=None; other['not']=title; keep.append(y); link.append((title,other,first,y['q'][0][1][:2]))
    settle(keep,kk,miles,path)
    # a column that parts in two is read as two pieces: No. 17, the Owl, to Ennis and Fort Worth, and from Ennis to Dallas. The second one sets out where the first has just come in, or comes in where that sets out, and is the
    # same train when another table of the name has its other end at the same minute
    column=defaultdict(list); [column[x['t'],x['no'],x['op']].append(x) for x in keep if x['m']=='train' and x['no']]; part=[]; has=defaultdict(set); [has[x['tn']].add((kk(c[1]),c[0]%1440)) for x in keep if x['m']=='train' and x['tn'] for c in x['q'] if isinstance(c[1],tuple)]
    for g in column.values():
        for y in g:
            if y['tn'] or y.get('not') or not isinstance(y['q'][0][1],tuple) or not isinstance(y['q'][-1][1],tuple): continue
            a,b=y['q'][0],y['q'][-1]; at=lambda x:[(kk(c[1]),c[0]) for c in x['q'][1:-1] if isinstance(c[1],tuple)]
            z={x['tn'] for x in g if x['tn'] and ((kk(b[1]),b[0]%1440) in has[x['tn']] and any(k==kk(a[1]) and 0<=(a[0]-t)%1440<=30 for k,t in at(x)) or (kk(a[1]),a[0]%1440) in has[x['tn']] and any(k==kk(b[1]) and 0<=(t-b[0])%1440<=30 for k,t in at(x)))}
            if len(z)==1: part.append((y,z.pop()))
    for y,n in part: y['tn']=n
    print('part of the same column',len(part),[(n,y['no'],y['q'][0][1][0],y['q'][-1][1][0]) for y,n in part][:99])
    for x in keep: x.pop('not',None); x.pop('cut_',None)
    apart(keep,kk,miles,json.load(open(path,encoding='utf8')).get('numbers',{}) if path.exists() else {})
    # the connection belongs on the page of the train that makes it: [its name, 'from' or 'for', the train it meets, town]
    calls=lambda x:{(kk(c[1]),c[0]%1440) for c in x['q'] if isinstance(c[1],tuple)}; pairs=set(); all_=[(x['tn'],calls(x)) for x in keep if x['m']=='train' and x['tn']]
    for title,o,first,k in link:
        mine=calls(o); names=Counter()      # a part without a name of its own: the named train that is at two of its towns at the same minutes
        for n,c in all_:
            if n!=title and len(mine&c)>1: names[n]+=len(mine&c)
        n=o['tn'] or (names.most_common(1)[0][0] if names else None)
        if n and n!=title: pairs.add((n,'from' if first else 'for',title,re.sub(r'\W+$','',k[0])+', '+k[1]))
    path.with_name('connections.json').write_text(json.dumps(sorted(pairs)),encoding='utf8')

SHORT={'New York, New Haven':'New Haven','New York Central':'New York Central','Chicago, Milwaukee':'Milwaukee Road','Burlington':'Burlington','Delaware, Lackawanna':'Lackawanna','Chicago, Rock':'Rock Island','Chicago and North':'North Western','Baltimore':'Baltimore & Ohio','Nashville, Chatt':'Nashville Chattanooga & St. Louis','St. Louis-San':'Frisco','Missouri-Kansas':'Katy','Atchison':'Santa Fe','Denver & Rio':'Rio Grande','Seaboard':'Seaboard','Atlantic Coast':'Atlantic Coast Line','Chicago, Ind':'Monon','Minneapolis, St.':'Soo Line'}
def apart(keep,kk,miles,NN):
    """Owl is a train from New York to Boston and another from Houston to Fort Worth. Two railroads have the same one when it is at two towns at the same minutes in the tables of both, or when it goes on with the other, and comes back the same way.
    The train with the most tables keeps the name as it is, the others get their railroad behind it. Where terminals.txt lists both, "Washingtonian" from Montreal and "Washingtonian (Baltimore & Ohio)" from Cleveland, a railroad that
    reaches the end that only one of them has belongs to that one, and the two are never put together."""
    ends=defaultdict(dict)
    for w,_,towns in (l.strip().partition(': ') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'terminals.txt'),encoding='utf8') if l.strip() and l[0]!='#'): ends[re.sub(r' \(.*\)$','',w)][w]=set(re.split(r' - | \| ',towns))
    short=lambda o:next((v for k,v in SHORT.items() if o.startswith(k)),re.sub(r'\s*(\(.*|/.*|\b(Railroad|Railway|Railways|Rail Road|System|Lines|Company)\b.*)$','',o)); G=defaultdict(list); out=[]; none=[]; has=defaultdict(set); [has[k.rsplit('|',1)[0]].add(v) for k,v in NN.items()]
    for x in keep:
        if x['m']=='train' and x['tn'] and x['op'] and (c:=[(kk(v[1]),v[0]%1440,v[1][2]) for v in x['q'] if isinstance(v[1],tuple)]): G[x['tn']].append((x,c))
    for tn,l in G.items():
        size=Counter(x['op'] for x,_ in l); P={o:o for o in size}
        if len(P)<2: continue
        known=ends.get(tn,{}); kind={}      # railroad: which of the trains of terminals.txt it has. An end near one of the other train says nothing: Baltimore and Washington
        where={f'{v[1][0]}, {v[1][1]}':v[1][2] for x,_ in l for v in x['q'] if isinstance(v[1],tuple) and v[1][2]}; close=lambda p,q:p==q or p in where and q in where and miles(where[p],where[q])<60
        if len(known)>1:
            for o in P:
                calls={f'{v[1][0]}, {v[1][1]}' for x,_ in l if x['op']==o for v in x['q'] if isinstance(v[1],tuple)}; mine=[w for w,t in known.items() if w.endswith(f'({short(o)})')] or [w for w,t in known.items() if any(p in calls and not any(close(p,q) for z,u in known.items() if z!=w for q in u) for p in t)]
                if len(mine)==1: kind[o]=mine[0]
        def goes(c,d,f_=.8,w=500):      # d goes on from a town where c calls, or from one farther on that c can have reached by then
            e,f,h=c[0],d[0],d[-1]
            if not e[2] or not f[2] or not h[2]: return False
            i=next((i for i,v in enumerate(c) if v[0]==f[0] and (f[1]-v[1])%1440<=120),None); v=c[i] if i is not None else c[-1]
            if i is None and not(v[2] and 30<(m:=miles(v[2],f[2]))<w and 28<=m*60/max(1,(f[1]-v[1])%1440)<=62): return False
            if f_>.8 and v[0][0][:6] in re.sub('[^a-z]','',tn.lower()): return False      # the New Yorker ends in New York
            return v[2] and miles(e[2],v[2])>30 and miles(e[2],h[2])>f_*(miles(e[2],v[2])+miles(v[2],h[2]))
        def runs_in(c,d):      # at the same town at the same minute, and on the way of the other: Troy to New York, 144, in the Laurentian from Montreal
            e,f=c[0][2],c[-1][2]; t={k:m for k,m,_ in c}
            return e and f and miles(e,f)>30 and any(k in t and near(m,t[k]) for k,m,_ in d) and all(g and miles(e,g)+miles(g,f)<=1.25*miles(e,f)+20 for g in(d[0][2],d[-1][2])) and miles(e,d[0][2])<miles(e,d[-1][2])
        def top(o):
            while P[o]!=o: o=P[o]
            return o
        at=defaultdict(lambda:defaultdict(set)); [at[x['op']][k].add(m) for x,c in l for k,m,_ in c]; near=lambda a,b:min(d:=(a-b)%1440,1440-d)<=W
        if kind:      # a railroad that reaches neither end has the train it shares its times with: the New York Central's Washingtonian from Pittsburgh to Youngstown is that of the Baltimore & Ohio
            alike={o:Counter({w:max((sum(any(near(u,v) for u in at[o][k] for v in at[b][k]) for k in at[o] if k in at[b]) for b in kind if kind[b]==w),default=0) for w in set(kind.values())}) for o in P if o not in kind}
            for o,c_ in alike.items():
                w=c_.most_common(2)
                if w and w[0][1]>1 and (len(w)<2 or w[0][1]>w[1][1]): kind[o]=w[0][0]
        # the Chicagoan of the Lackawanna, which has its own line in terminals.txt, is that of another railroad only where both print it at the same minutes: a connection to Jamestown had made it one with that of the New York Central
        own_=lambda a,b:any(kind.get(top(o),'').endswith(f'({short(o)})') and top(q) not in kind for o,q in((a,b),(b,a)))
        for a in P:
            for b in P:
                if top(a)==top(b) or kind.get(top(a),0)!=kind.get(top(b),0) and top(a) in kind and top(b) in kind: continue
                A,B=([(x['no'] or id(x),c) for x,c in l if x['op']==o] for o in (a,b)); out_={(m,n) for m,c in A for n,d in B if goes(c,d)}; home={(m,n) for m,c in A for n,d in B if goes(d,c)}      # one way it goes on with the other, and comes from it on the way back, with other numbers: once may be chance
                if sum(any(near(u,v) for u in at[a][k] for v in at[b][k]) for k in at[a] if k in at[b])>1 or not own_(a,b) and (any(m!=u and n!=v for m,n in out_ for u,v in home) or min(len({m for m,_ in A}),len({n for n,_ in B}))==1 and any(goes(c,d,.9,300) or goes(d,c,.9,300) for _,c in A for _,d in B) or any(runs_in(c,d) or runs_in(d,c) for _,c in A for _,d in B)):
                    if top(b) in kind: kind[top(a)]=kind[top(b)]
                    P[top(b)]=top(a)
        S=defaultdict(list); [S[top(o)].append(o) for o in P]
        for t_,g in list(S.items()):      # two or three tables of railroads whose own lists do not have the name, while another's has it: no such train there
            if len(S)>1 and tn!='Fast Mail' and sum(size[o] for o in g)<4 and any(tn in v for v in has.values()) and all(len(has[o])>4 and tn not in has[o] for o in g):
                none.append((tn,[short(o) for o in g],sum(size[o] for o in g))); del S[t_]
                for x,_ in l:
                    if x['op'] in g: x['tn']=None
        said=lambda g:next((kind[o] for o in g if o in kind and top(o)==o),None)
        for g in sorted(S.values(),key=lambda g:(said(g) not in(None,tn),said(g)!=tn,-sum(size[o] for o in g)))[1:]:
            name_=said(g) or f"{tn} ({short(max(g,key=lambda o:size[o]))})"; out.append((name_,sum(size[o] for o in g)))
            for x,_ in l:
                if x['op'] in g: x['tn']=name_
    print('one name, several trains',len(out),out,'no such train there',none)

def terminals(keep,kk,LIST={}):
    """Panama Limited, Chicago to New Orleans, 9:30; 11:30, Houston, Los Angeles: a railroad prints the connection below its own train. A town is the terminal when at
    least two tables of the name end there and two set out from there, six in all, at most one runs through with a stop under half an hour, and only one railroad shows cars that go
    on, in three tables or fewer: with more of them it is a page of through cars (Royal Palm, from Chicago, Detroit and Buffalo). Where the railroad's own list has cars of the train to that
    town, and to none of those on the other side of it, no count is needed: the Louisiane and New Orleans.
    Returns [(table, where the second part begins, is the first part the named train?, name)], and the tables of the other train that took the name."""
    title=defaultdict(list); out=[]; beyond=[]; apart=[]; show=Counter(); own=defaultdict(set); [own[v].update(t for pair in LIST[w].get(k,[]) for t in pair) for k,v in LIST.get('numbers',{}).items() for w in ('runs','other')]
    town=lambda q:re.sub('^saint','st',q[0]) if q else None
    for x in keep:
        if x['m']=='train' and x['tn'] and len(x['q'])>1: title[x['tn']].append((x,[(kk(c[1]),c[0]) if isinstance(c[1],tuple) else (None,c[0]) for c in x['q']]))
    hub=defaultdict(set)      # the names that end or start in a town: at Yuma it is only the clock that changes
    for tn,l in title.items():
        for x,c in l: hub[c[0][0]].add(tn); hub[c[-1][0]].add(tn)
    for tn,l in title.items():
        ends=Counter(); starts=Counter(); past=defaultdict(list)
        for x,c in l:
            if len({k for k,_ in c if k})<2: continue
            starts[c[0][0]]+=1; ends[c[-1][0]]+=1; i=0
            while i<len(c):
                j=i
                while j+1<len(c) and c[j+1][0]==c[i][0]: j+=1
                if c[i][0] and i and j<len(c)-1: past[c[i][0]].append((x,c,i,j,c[j][1]-c[i][1]))
                i=j+1
        column=defaultdict(list)      # one column that was already cut at the terminal: Chicago to New Orleans 7:15 PM, New Orleans 11:00 PM to San Francisco
        for x,c in l: column[x['t'],x['no'],x['op']].append((x,c))
        for g in column.values():
            for x,c in g if g[0][0]['no'] and '-' not in g[0][0]['no'] else ():      # '221-21' says itself that the cars go on
                for y,d in g:
                    wait=(d[0][1]-c[-1][1])%1440
                    if x is not y and c[-1][0] and c[-1][0]==d[0][0] and 30<=wait<=720: past[c[-1][0]].append((x,c+[(q,m-d[0][1]+c[-1][1]+wait) for q,m in d],len(c)-1,len(c),wait,y))
        n=Counter(k for _,c in l for k in {k for k,_ in c if k}); core={k for k,v in n.items() if v>=.4*len(l)}      # the towns that most tables of the name have are never another train's
        done=set()
        for k,p in past.items():
            go=[h for h in p if h[4]>=30]
            says=len(own[tn])>3 and town(k) in own[tn] and min(ends[k],starts[k])>0 and bool(go) and all(any(len(w)>1 and not w&own[tn] for w in ({town(q) for q,_ in d}-{town(k),None} for d in (c[:i],c[j+1:]))) for x,c,i,j,*_ in go)
            if not go or len(p)-len(go)>(len(go)<3) or len(go)>3 or not says and (min(ends[k],starts[k])<2 or ends[k]+starts[k]<6) or len({h[0]['op'] for h in go})>1+(firm:=says or ends[k]+starts[k]>=max(10,3*len(go))) or len(hub[k])<4: continue      # sure of its terminal: ten tables end or start there, three for each that goes on
            sure=Counter((q,m%1440) for x,c in l if (len({h[0]['op'] for h in go})>1 or x['op']==go[0][0]['op']) and not any(x is h[0] for h in go) for q,m in c if q and q!=k)      # what this railroad's other tables of the name say
            every=Counter((q,m%1440) for x,c in l if not any(x is h[0] for h in go) for q,m in c if q and q!=k)      # and what all of them say
            on=set(); to=set(); far=set(); near={k}      # when the other train leaves the terminal, or gets there
            for x,c,i,j,w,*half in go:
                if id(x) in done: continue
                a,b=(sum(sure[q,m%1440] for q,m in part) for part in (c[:i],c[j+1:]))
                if a==b or min(a,b)*4>max(a,b): continue      # tables of this train on both sides: Winnipeg and Yuma are only where the page is folded
                if (a>b)!=(sum(every[q,m%1440] for q,m in c[:i])>=sum(every[q,m%1440] for q,m in c[j+1:])): continue
                if {q for q,_ in (c[j+1:] if a>b else c[:i])}&(core-{k}): continue
                if w<50 and sum(bool(({q for q,_ in d}-{k,None})&{q for q,_ in (c[j+1:] if a>b else c[:i])}) and bool(({q for q,_ in d}-{k,None})&{q for q,_ in (c[:i] if a>b else c[j+1:])}) for y,d in l if not any(y is h[0] for h in go))>1: continue      # so short a stop is a change of trains only where hardly any other table of the name goes on through the town
                far|={q for q,_ in (c[j+1:] if a>b else c[:i])}; near|={q for q,_ in (c[:i] if a>b else c[j+1:])}
                done.add(id(x))
                if half: y=half[0] if a>b else x; done|={id(half[0]),id(y)}; beyond.append((y,tn)); apart.append((tn,y,a>b,k))
                else: out.append((x,j,a>b,tn))
                show[tn,k[0]]+=1; (on if a>b else to).add(c[j if a>b else i][1]%1440)
            if far:
                for x,c in l:
                    if id(x) not in done and k in(c[0][0],c[-1][0]) and not ({q for q,_ in c}-{k,None})&(near|core) and (c[0][1]%1440 in on or {q for q,_ in c}&(far-{k,None})): far|={q for q,_ in c}
            far-=near|{None}; beyond+=[(x,tn) for x,c in l if id(x) not in done and not ({q for q,_ in c}-{k,None})&(near|core) and (far and {q for q,_ in c}-{k,None}<=far and len({q for q,_ in c})>1 or c[0][0]==k and c[0][1]%1440 in on or c[-1][0]==k and c[-1][1]%1440 in to)]
            gone={(x['t'],x['no']) for x,n in beyond if n==tn and x['no']}; have={id(x) for x,_ in beyond}|done      # the rest of a column goes with it
            beyond+=[(x,tn) for x,c in l if id(x) not in have and (x['t'],x['no']) in gone and not {q for q,_ in c}&(near|core)]
    print(*[(x['tn'],x['no'],x['op'][:14],x['q'][0][1][0],x['q'][-1][1][0]) for x,_ in beyond],sep='\n') if os.environ.get('SHOW') else None; print('cut at the terminal',len(out),'and the other train itself',len(beyond),show.most_common(60)); return out,beyond,apart

NAMES_={}
def names_():
    if not NAMES_: NAMES_.update((a.strip(),b.strip()) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'train_names.txt'),encoding='utf8') if l.strip() and l[0]!='#' for a,b in [l.split(': ',1)])
    return NAMES_
def settle(keep,kk,miles,path):
    """The pages are read by eye: a name that is printed over a column is the name of that train. Only what stands in the column of a train it meets, on another number or on none, does not have it.
    A train without a name gets it from another table, where the same number of the same railroad is at the same towns at the same minutes, or from the railroad's own list (names.py), where the cars of that number run as this train does."""
    LIST=json.load(open(path,encoding='utf8')) if path.exists() else {}; T=[x for x in keep if x['m']=='train']; FIX=names_()
    nos=lambda x:frozenset(re.findall(NUM1,x['no'] or '')); flat=lru_cache(None)(lambda k:re.sub('^saint','st',k[0] if isinstance(k,tuple) else k))
    for x in T: x['c']=[(kk(c[1]),c[0],c[1][2]) for c in x['q'] if isinstance(c[1],tuple)]; x['tn']=FIX.get(x['tn'],x['tn']); x['tn']=None if x['tn']=='-' else x['tn']
    # two names over one column
    plain_=Counter(x['tn'] for x in T if x['tn']); low={re.sub('[^a-z0-9]','',n.lower()):n for n in plain_}; two={}
    def parts(n):
        w=re.findall(r"[^\s;,/-]+",n); out=[]
        def go(i,got):
            if i==len(w): out.append(got); return
            for j in range(len(w),i,-1):
                v=w[i:j]; k=re.sub('[^a-z0-9]','',''.join(v[1:] if v[0]=='The' and len(v)>1 else v).lower())
                if k in low and low[k]!=n: go(j,got+[low[k]])
        go(0,[]); return max((o for o in out if len(o)>1),key=lambda o:-len(o),default=None)
    for n in plain_:
        if z:=parts(n): two[n]=z
    at=defaultdict(list)      # (town, minute) -> trains with one name
    for x in T:
        if x['tn'] and x['tn'] not in two:
            for k,m,_ in x['c']: at[k,m%1440].append(x)
    def met(x):
        """trains with a name that are where this one is: [train, the calls of x they share]"""
        h=defaultdict(set); who={}
        for i,(k,m,_) in enumerate(x['c']):
            for d in range(-W,W+1):
                for y in at.get((k,(m+d)%1440),()):
                    if y is not x: h[id(y)].add(i); who[id(y)]=y
        return [(who[i],s_) for i,s_ in h.items()]
    for x in T:
        if x['tn'] in two:
            n=Counter()
            for y,s_ in met(x):
                if y['tn'] in two[x['tn']]: n[y['tn']]=max(n[y['tn']],len(s_))
            x['tn']=max(two[x['tn']],key=lambda v:n[v])      # the first one, if none is known elsewhere
    # a train in the column of another that it meets: Boston to New York under the Silver Comet; San Diego to Los Angeles, No. 71, under the Chief, 19 and 20
    usual=defaultdict(Counter); [usual[x['op'],x['tn']].update([n]) for x in T if x['tn'] for n in nos(x)]; by_table=defaultdict(list); [by_table[x['t'],x['tn']].append(x) for x in T if x['tn'] and x['c']]; lost=Counter(); listed=defaultdict(set); [listed[n].add((op,k)) for op,k,n,_ in LIST.get('entries',()) if n]
    def joins(x,y): a,b=x['c'][0],x['c'][-1]; return any(k==a[0] and 0<=(a[1]-m)%1440<=720 or k==b[0] and 0<=(m-b[1])%1440<=720 for k,m,_ in y['c'])
    for g in by_table.values():
        for x in g:
            n=nos(x); u=usual[x['op'],x['tn']]; top=max(u.values(),default=0)
            own=lambda v:u[v]*3>=top or any((o,v) in listed[x['tn']] for o in {x['op']}) or any(str(int(v)+d) in u and u[str(int(v)+d)]*3>=top for d in(-1,1))
            if any(own(v) for v in n): continue
            main=[y for y in g if y is not x and y['tn'] and any(own(v) for v in nos(y))]
            if any(joins(x,y) and not (len(c:={k for k,_,_ in x['c']}&{k for k,_,_ in y['c']})>2 and any((k,m%1440) in {(k_,m_%1440) for k_,m_,_ in y['c']} for k,m,_ in x['c'][1:-1])) for y in main): lost[x['tn'],x['no']]+=1; x['tn']=None
    def own_(x):
        u=usual[x['op'],x['tn']]; top=max(u.values(),default=0); n=nos(x); return any(u[v]*3>=top or (x['op'],v) in listed[x['tn']] for v in n) if n else not u
    alone=defaultdict(Counter); [alone[x['op'],x['tn']].update(nos(x)) for x in T if x['tn'] and len(nos(x))==1]; [alone[op,n].update({k:3}) for op,k,n,_ in LIST.get('entries',()) if n and '-' not in k]
    good=lambda y,v:(a:=alone[y['op'],y['tn']])[v]*3>=max(a.values()) if alone[y['op'],y['tn']] else False      # 31-43 is the General Pershing Zephyr, No. 31, and No. 43 is not
    foreign={id(x) for x in T if x['tn'] and not own_(x)}; at.clear(); [at[k,m%1440].append(x) for x in T if x['tn'] for k,m,_ in x['c']]; print('name of the train it meets',sum(lost.values()),lost.most_common(40))
    lists=defaultdict(list); [lists[op,k].append((n,[tuple(e) for e in r])) for op,k,n,r in LIST.get('entries',())]; how=Counter(); ends_=defaultdict(list)
    def span(x,s_):      # how much of its way
        g=[c[2] for c in x['c']]; m=[miles(a,b) if a and b else 0 for a,b in zip(g,g[1:])]; return sum(m[min(s_):max(s_)])/max(1,sum(m))
    def goes(x,pairs,part=0): w=[flat(k) for k,_,_ in x['c']]; return any(a in w and b in w and (i:=w.index(a))<(j:=len(w)-1-w[::-1].index(b)) and (not part or span(x,(i,j))>=part) for a,b in pairs)
    def give(x,n,why): x['tn']=n; how[why]+=1; [at[k,m%1440].append(x) for k,m,_ in x['c']]
    def by_list(x):      # the cars that the railroad lists under a number and a name run between two towns of this train, in this order
        z=set()
        for v in {*nos(x),'-'.join(re.findall(NUM1,x['no'] or ''))}:
            for n,r in lists.get((x['op'],v),()):
                if goes(x,r,2/3*(len(nos(x))>1 and '-' not in v)): z.add(n)
        return next(iter(z)) if len(z)==1 else None      # also None when it is listed without a name there
    left=[x for x in T if not x['tn'] and not x.get('not') and len(x['c'])>1]
    src={}; why_=os.environ.get('WHY_NAME','').split('|')      # WHY_NAME='Rocket|19-213' shows where a train got its name
    numbered={x['op'] for x in T if nos(x)}
    while True:
        got=[]
        for x in left:
            if x['tn']: continue
            n=nos(x); best=Counter()
            for y,s_ in met(x):
                same=n&nos(y); all_way=span(x,s_)>=2/3; sure=any(good(y,v) for v in same); full=len(s_)==len(x['c'])
                if x['op']==y['op'] and n and nos(y) and not same: continue      # another number of this railroad: a train it runs beside
                if id(y) in foreign: continue
                if x['op']!=y['op'] and x['op'] not in numbered: continue      # the North Shore Line prints no numbers at all: its train that is in Racine with the Commuter 400 is not that of the North Western
                if same and x['op']==y['op'] and (len(s_)>1 or not y['c'][0][0]!=y['c'][-1][0]) and (sure or not alone[y['op'],y['tn']]) and (len(n)==1 or all_way) or not same and (len(s_)>3 or full and len(s_)>2) and span(x,s_)>=.9: best[y['tn']]=max(best[y['tn']],len(s_)+100*bool(same)); src[id(x),y['tn']]=(y['no'],y['op'][:9],y['t'],y['q'][0][1][0],y['q'][-1][1][0],len(s_))
            b=best.most_common(2)
            if os.environ.get('WHY_NOT')==f"{x['no']}|{x['q'][0][1][0]}|{x['q'][-1][1][0]}": print('WHYNOT',x['t'],b,[(y['tn'],y['no'],y['op'][:9],len(s_),id(y) in foreign) for y,s_ in met(x)][:12])
            if b and (len(b)<2 or b[0][1]>b[1][1]): got.append((x,b[0][0],'same minutes'))
        if not got: got=[(x,n,'list') for x in left if not x['tn'] and (n:=by_list(x))]
        if not got:      # it goes on with its number where the named part stops: Spokane 11:45, Spokane 11:59
            tips=defaultdict(list)
            for y in T:
                if y['tn'] and y['c']: tips[y['op'],y['c'][-1][0],1].append((y['c'][-1][1],y)); tips[y['op'],y['c'][0][0],-1].append((y['c'][0][1],y))
            for x in left:
                if x['tn'] or len(nos(x))!=1 or any(not m or goes(x,r) for v in nos(x) for m,r in lists.get((x['op'],v),())): continue
                z={y['tn'] for e,far,s_ in((x['c'][0],x['c'][-1],1),(x['c'][-1],x['c'][0],-1)) for m,y in tips[x['op'],e[0],s_] if 0<=s_*(e[1]-m)%1440<=60 and nos(x)==nos(y) and e[2] and far[2] and (o:=y['c'][0 if s_>0 else -1][2]) and miles(o,far[2])>=.75*(miles(o,e[2])+miles(e[2],far[2]))}
                if len(z)==1: got.append((x,z.pop(),'goes on'))
        if not got: break
        for x,n,why in got:
            if n==why_[0] and (len(why_)<2 or why_[1]==x['no']): print('WHY',n,x['no'],x['op'][:12],x['q'][0][1][0],x['q'][-1][1][0],why,src.get((id(x),n)))
            give(x,n,why)
    print('names given',dict(how),'trains with a name',sum(bool(x['tn']) for x in T),'without',sum(not x['tn'] for x in T))
    for x in T: x.pop('c')

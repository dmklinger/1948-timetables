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

def settle(keep,kk,miles,path):
    LIST=json.load(open(path,encoding='utf8')) if path.exists() else {}; NN=LIST.get('numbers',{}); CARS=LIST.get('runs',{}); ELSE=LIST.get('other',{}); T=[x for x in keep if x['m']=='train']; vote=defaultdict(Counter)
    for x in T:
        x['c']=[(kk(c[1]),c[0],c[1][2]) for c in x['q'] if isinstance(c[1],tuple)]
        if x['no']=='17' and x['op'].startswith('Atchison') and x['tn'] in(None,'Chief'): x['tn']='Super Chief'      # only the second of its two printed lines was read; its twin 18 is whole
        if x['tn']=='Washingtonian' and re.match('Chesapeake|Southern',x['op'] or ''): x['tn']='George Washington' if x['op'][0]=='C' else None      # only the word Washington was read
        if x['tn']=='Kansas Cityan' and not (x['op'] or '').startswith('Atchison'): x['tn']='Kansas City-Florida Special' if re.fullmatch('10[56]',x['no'] or '') else None      # the city's name over a column
        if x['tn']=='Illini' and not (x['op'] or '').startswith('Illinois') or (x['tn'] or '').endswith(' 400') and not (x['op'] or '').startswith('Chicago and North'): x['tn']=None      # only the word Illinois was read; the 400s are the North Western's
        if x['tn'] and re.fullmatch(r'0+',x['no'] or ''): x['tn']=None      # a local printed lower down in the column
    plain_names={x['tn'] for x in T if x['tn']}|set(NN.values())
    for x in T:
        if x['tn'] and x['tn'].startswith('New ') and x['tn'][4:] in plain_names: x['tn']=x['tn'][4:]      # the New Empire Builder, when it was new
    # the list also says where the cars of a number run, Cincinnati to Boston for No. 16: a train of that number that calls at two such towns in that order is the one, the local No. 16 of another division is not
    flat=lru_cache(None)(lambda k:re.sub('^saint','st',k[0] if isinstance(k,tuple) else k))
    all_=lambda x:[v for v in re.findall(NUM,x['no'] or '') if v[0]!='0']; num=lambda n:'-'.join(str(int(v)) for v in str(n).split('-'))      # 304-400 is a number too: cars that go on with another train
    def cars(x,n): return CARS.get(f"{x['op']}|{num(n)}",[])
    spot=defaultdict(set); [spot[flat(k)].add((round(g[0],1),round(g[1],1))) for x in T for k,_,g in x['c'] if g]
    def there_(x,l): w=[flat(k) for k,_,_ in x['c']]; return any(a in w and b in w and w.index(a)<len(w)-1-w[::-1].index(b) for a,b in l)
    def listed_(x,n): return there_(x,cars(x,n))
    def on_way(x,n):      # it lies between two such towns: from its first to its last town is no great detour
        c=[g for _,_,g in x['c'] if g]; return bool(c) and any(miles(a,c[0])+miles(c[0],c[-1])+miles(c[-1],b)<=1.3*miles(a,b)+20 for p,q in cars(x,n) for a in spot.get(p,()) for b in spot.get(q,()) if miles(a,b)>30)
    def strange(x,n):      # it runs somewhere else than those cars, or as another train of that number does, one without a name
        return bool(cars(x,n)) and not listed_(x,n) and (there_(x,else_(x['op'],num(n))) or not on_way(x,n))
    far_=lambda p,q:min((miles(a,b) for a in spot.get(p,()) for b in spot.get(q,())),default=None); els={}
    def else_(op,n):      # San Antonio to Houston, listed under No. 6 without a name, lies on the way of its cars from El Paso to New Orleans: the same train
        if (op,n) not in els: els[op,n]=[(a,b) for a,b in ELSE.get(f'{op}|{n}',[]) if not any((d:=far_(p,q)) and None not in (e:=(far_(p,a),far_(a,b),far_(b,q))) and sum(e)<=1.1*d+10 for p,q in CARS.get(f'{op}|{n}',[]))]
        return els[op,n]
    # 48 and 49 on the Pennsylvania, 25 and 26 on the New York Central: which of the two numbers is the higher, as the railroad's own list has it
    odd_=defaultdict(Counter); [odd_[k.rsplit('|',1)[0]].update([(int(k.rsplit('|',1)[1])+1)%2]) for k,v in NN.items() if '-' not in k.rsplit('|',1)[1] and NN.get(f"{k.rsplit('|',1)[0]}|{int(k.rsplit('|',1)[1])+1}")==v]
    even_=defaultdict(int,{o:c.most_common(1)[0][0] for o,c in odd_.items() if sum(c.values())>2})
    by_name=defaultdict(list); [by_name[k.rsplit('|',1)[0],v].append(k) for k,v in NN.items()]
    def mate(x,n):
        """No. 22 is the Manhattan Limited from Chicago to New York: No. 23 from New York to Chicago has the name too. Not when the list has another name for it, or has it without one, or has another number for this way; not from New York to
        Washington, where the numbers do not go in pairs; and a train called after the town it goes to, the Montrealer, is not the one that leaves from there"""
        k=f"{x['op']}|"; n=int(n); u=k+str(n+1 if n%2!=even_[x['op']] else n-1); z=NN.get(u)
        if not z or k+str(n) in NN or k+str(n) in ELSE: return None
        at={flat(k):g for k,_,g in x['c'] if g}; back=[(b,a) for a,b in CARS.get(u,[]) if b[:6] not in re.sub('[^a-z]','',z.lower()) and a in at and b in at and miles(at[a],at[b])>220]
        return z if there_(x,back) and not any(there_(x,CARS.get(o,[])) for o in by_name[x['op'],z]) else None
    # a train of two railroads stands in the list of one of them: No. 193 of the Reading, New York to Harrisburg, in that of the Jersey Central
    shared=defaultdict(list); [shared[k.rsplit('|',1)[1]].append((v,CARS.get(k,[]))) for k,v in NN.items() if '-' not in k.rsplit('|',1)[1] and int(k.rsplit('|',1)[1])>=100]
    def says_(x,n):
        k=f"{x['op']}|{num(n)}"
        if '-' in n: return NN.get(k) if listed_(x,n) else None
        if k in NN: return NN[k] if listed_(x,n) else None
        z={v for v,l in shared[str(int(n))] if (flat(x['c'][0][0]),flat(x['c'][-1][0])) in map(tuple,l)} if k not in ELSE and not x['tn'] else (); return z.pop() if len(z)==1 else None if x['tn'] else mate(x,n)      # what the numbers would say against what is printed: No. 5 of the Lackawanna is the Chicagoan, but No. 6 the Lackawanna Limited
    # a name printed over the column that the list gives to other numbers, not to this one: over No. 23 stand the Manhattan Limited and the Akronite, which takes its cars along; Rocket over No. 8 is short for the Rocky Mountain Rocket
    def along_(x,with_):      # how much of its way it is with the other: a table of six towns may meet one of two only at both ends
        c=[(k,g) for k,_,g in x['c'] if g]; m=[miles(a[1],b[1]) for a,b in zip(c,c[1:])]; i=[j for j,(k,_) in enumerate(c) if k in with_]; return sum(m[i[0]:i[-1]])/max(1,sum(m)) if i else 0
    # Cleveland over a column is the town, not the Clevelander of another railroad, and Florida Special over No. 106 of the Frisco is what is left of Kansas City-Florida Special, two numbers that go together: a name that some list knows is believed
    # over the numbers of that list, and where the train meets one of those; made from the name of a town, only there; else only until the railroad's own list has another name for the number
    towns_in={re.sub('[^a-z]','',flat(k)) for x in T for k,_,_ in x['c']}; small=lambda v:re.sub('[^a-z]','',v.lower()); of_town=lambda v:any(small(v)[:-i] in towns_in and small(v)[-i:] in('n','r','er','an','ian','ite','itan') for i in (1,2,3,4))
    tail=Counter(); short=defaultdict(Counter); [short[x['op'],int(x['no'])].update([x['tn']]) for x in T if x['tn'] and re.fullmatch('0*[1-9][0-9]*',x['no'] or '')]
    for x in T:
        if x['tn'] and not by_name[x['op'],x['tn']] and re.fullmatch('0*[1-9][0-9]*',x['no'] or ''):
            z={v for d in (-1,0,1) for v in short[x['op'],int(x['no'])+d] if re.search('[ -]'+re.escape(x['tn'])+'$',v)}
            if len(z)==1: tail[x['tn'],x['no']]+=1; x['tn']=z.pop()
    any_=set(NN.values()); anywhere={(v,k.rsplit('|',1)[1]) for k,v in NN.items()}
    def own_(x):      # its number in the list, or the one next to it, the way back; or in that of another railroad: the Vermonter keeps 303 and 304, the Tennessean 45 and 46
        near={int(q)+d for k in by_name[x['op'],x['tn']] for q in k.rsplit('|',1)[1].split('-') for d in (-1,0,1)}; return any(int(n) in near or (x['tn'],n) in anywhere and (not of_town(x['tn']) or int(n)>=100 and len(all_(x))==1) for n in all_(x))
    groups_=defaultdict(list); doubt=Counter()
    for x in T:
        if x['tn'] in any_ and x['c']: groups_[x['tn']].append(x)
    for tn,g in groups_.items():
        ok=[x for x in g if own_(x)]; rest=[x for x in g if not own_(x)]; seen_={(k,(m+d)%1440) for x in ok for k,m,_ in x['c'] for d in range(-W,W+1)}
        while (new:=[x for x in rest if any((k,m%1440) in seen_ for k,m,_ in x['c'])]):
            seen_|={(k,(m+d)%1440) for x in new for k,m,_ in x['c'] for d in range(-W,W+1)}; rest=[x for x in rest if not any(x is y for y in new)]
        for x in rest:
            z={v for n in all_(x) if (v:=NN.get(f"{x['op']}|{n}")) and (listed_(x,n) or not strange(x,n) and (v.split()[0]==tn.split()[0] or fuzz.ratio(v.lower(),tn.lower())>=80))}      # Capitol 400 over No. 6 is the Capitol Limited
            if of_town(tn): doubt[tn,x['op'][:12],x['no']]+=1; x['tn']=None
            elif not by_name[x['op'],tn] and len(z)==1 and not any(y['op']==x['op'] for y in g if not any(y is v for v in rest)): doubt[tn,x['op'][:12],x['no']]+=1; x['tn']=None
    print('short for a longer name',tail.most_common(9),'a town, or the train of another railroad',sum(doubt.values()),doubt.most_common(99))
    better=Counter(); chg=defaultdict(list); printed={id(x) for x in T if x['tn']}
    for x in T:
        n='-'.join(all_(x))
        if not x['tn'] or not n or not x['c']: continue
        z=says_(x,n) or (NN.get(f"{x['op']}|{n}") if not cars(x,n) and by_name[x['op'],x['tn']] and f"{x['op']}|{n}" not in ELSE and not any(n in k.rsplit('|',1)[1] for k in by_name[x['op'],x['tn']]) else None)      # 23 and 24, the Grand Canyon, beside the Golden Gate, 60 to 63: a list without the cars
        if not z and '-' in n and not own_(x):      # 21-1 from Denver to Dallas is the Texas Zephyr, No. 1, all the way; the Twin Star Rocket stands farther down in its column
            y={v for m in all_(x) if (v:=NN.get(f"{x['op']}|{m}")) and listed_(x,m) and along_(x,{k for k,_,_ in x['c'] if flat(k) in {t for r_ in cars(x,m) for t in r_}})>=.8}
            if len(y)==1 and (z:=y.pop())!=x['tn']: better[x['tn'],z,n]+=1; x['tn']=z
            continue
        if z and z!=x['tn'] and (by_name[x['op'],x['tn']] or z.endswith(' '+x['tn']) or fuzz.ratio(z.lower(),x['tn'].lower())>=80): better[x['tn'],z,n]+=1; chg[x['op'],n,x['tn']].append((z,x)); x['tn']=z
    more_=0      # and so in the other tables where the same number is at the same towns at the same minutes: Manhattan Limited from New York to Harrisburg too
    for x in T:
        for z,y in chg.get((x['op'],'-'.join(all_(x)),x['tn']),()):
            if len({(k,m%1440) for k,m,_ in x['c']}&{(k,m%1440) for k,m,_ in y['c']})>0: x['tn']=z; more_+=1; break
    print('the list knows better',sum(better.values()),'and in other tables',more_,better.most_common(60))
    # San Diego to Los Angeles, No. 71, in the column of the Chief: a train that meets it. The name belongs to 19 and 20, which never see San Diego
    plain=lambda x:int(x['no']) if x['no'] and re.fullmatch(r'[0-9]+',x['no']) else 0; usual=defaultdict(Counter); calls=defaultdict(set); lost=Counter()
    for x in T:
        if x['tn'] and plain(x): usual[x['op'],x['tn']][plain(x)]+=1; calls[x['op'],x['tn'],plain(x)]|={k for k,_,_ in x['c']}
    twins=defaultdict(list); meets=defaultdict(set)      # the same number at the same minutes elsewhere; the minutes of the named train itself
    for x in T:
        if not plain(x): continue
        at={(k,m%1440) for k,m,_ in x['c']}; twins[x['op'],plain(x)].append((x['tn'],at))
        if x['tn']: meets[x['op'],x['tn'],plain(x)]|=at
    same=defaultdict(list); [same[x['op'],x['tn']].append(x) for x in T if x['tn']]
    for x in T:
        if not x['tn'] or not plain(x) or not x['c']: continue
        u=usual[x['op'],x['tn']]; main=[n for n,v in u.items() if v>=max(3,3*u[plain(x)])]
        road=set().union(*(calls[x['op'],x['tn'],n] for n in main)); mine={k for k,_,_ in x['c']}&road; longest=max((y['c'] for y in same[x['op'],x['tn']] if y['tn']==x['tn'] and y['op']==x['op'] and plain(y) in main and y['c']),key=len,default=[]); along=len(mine)>1 or bool(mine-{longest[0][0],longest[-1][0]}) if longest else False      # Boston to Albany and on to Buffalo, No. 49, leaves the Knickerbocker in the middle of its way and keeps the name; San Diego lies beyond the end of the Chief
        if main and not along and all(abs(n-plain(x))>1 for n in main) and not {x['c'][0][0],x['c'][-1][0]}<=road and any(tn!=x['tn'] and len(m&{(k,t%1440) for k,t,_ in x['c']})>1 for tn,m in twins[x['op'],plain(x)]) and not {(k,t%1440) for k,t,_ in x['c']}&set().union(*(meets[x['op'],x['tn'],n] for n in main)): lost[x['tn'],x['no']]+=1; x['tn']=None
    titles={x['tn'] for x in T if x['tn']}|set(NN.values()); family={a for a in titles if ' ' not in a and sum(b.endswith(' '+a) for b in titles)>1}
    # the Daylight, No. 98, in a column headed with the Golden State it meets in Los Angeles: the railroad's own list of names knows the number, or it leaves the named train's way at one town, hours from it
    routes_={}
    for x in T:
        if not x['tn'] or not plain(x) or not x['c']: continue
        u=usual[x['op'],x['tn']]; main=[n for n,v in u.items() if v>=max(3,2*u[plain(x)])]; z=NN.get(f"{x['op']}|{plain(x)}")
        if x['tn'] in family: continue      # Rocket is the name of many trains
        if not main or plain(x) in main or any(abs(n-plain(x))<=1 for n in main): continue
        road=routes_.get((x['op'],x['tn'])) or routes_.setdefault((x['op'],x['tn']),[y['c'] for y in T if y['tn']==x['tn'] and y['op']==x['op'] and plain(y) in main and y['c']])
        bare=routes_.get((x['op'],x['tn'],0)) or routes_.setdefault((x['op'],x['tn'],0),[y['c'] for y in T if y['tn']==x['tn'] and y['op']==x['op'] and not plain(y) and y['c']])
        mine={k for k,_,_ in x['c']}&{k for c in road for k,_,_ in c}; e0,e1=x['c'][0],x['c'][-1]
        # cars of its own go on after the train comes in, or come in before it leaves
        close=any(k==e0[0] and i and (e0[1]-m)%1440<=180 or k==e1[0] and i<len(c)-1 and (m-e1[1])%1440<=180 for c in road+bare for i,(k,m,_) in enumerate(c))
        # or, for a long run, another table of the train takes over farther on as soon as a train can be there: New York to Buffalo 11:50 PM, Galion 4:44 AM
        if not close and e0[2] and e1[2] and miles(e0[2],e1[2])>250:
            on=lambda a,b:a[2] and b[2] and 30<(d:=miles(a[2],b[2]))<300 and 25<=d*60/max(1,(b[1]-a[1])%1440)<=65
            close=any(on(e1,y['c'][0]) or on(y['c'][-1],e0) for y in T if y['tn']==x['tn'] and y['op']==x['op'] and y['c'] and any(abs(plain(y)-n)<=1 for n in main))
        if len(mine)<2 and z!=x['tn'] and (z or mine and not close): lost[x['tn'],x['no']]+=1; x['tn']=None
    print('name of the train it meets',sum(lost.values()),lost.most_common(90))
    for x in T:
        if x['tn'] and plain(x): vote[x['op'],plain(x)][x['tn']]+=1
    # Denver to Dallas, 21-1, under the name of the Twin Star Rocket that stands further down the column: the Texas Zephyr of the same number has these minutes, on more than one page, and no other table of the Rocket does
    call=defaultdict(list); other=0; show_=[]
    for x in T:
        if x['tn']:
            for k,m,_ in x['c']: call[k,m%1440].append(x)
    for x in T:
        if not x['tn'] or not x['no'] or not x['c']: continue
        mine={(k,m%1440) for k,m,_ in x['c']}; seen=defaultdict(Counter)
        for v in mine:
            for y in {id(y):y for y in call[v] if y is not x}.values(): seen[y['tn']][y['t'],y['no'],y['op']]+=1
        own=max((n for (t,no,op),n in seen[x['tn']].items() if (t,no)!=(x['t'],x['no'])),default=0)
        z=[tn for tn,c in seen.items() if tn!=x['tn'] and any(no==x['no'] and op==x['op'] and n>=4 for (t,no,op),n in c.items()) and sum(n>=4 for n in c.values())>1]
        if own<2 and len(z)==1 and not any(y is not x and y['tn']==x['tn'] and y['op']==x['op'] and y['no']==x['no'] and y['t']!=x['t'] for y in T): other+=1; show_.append((x['tn'],z[0],x['no'])); x['tn']=z[0]
    print('the name of another part of its column',other,show_[:30])
    there=defaultdict(lambda:defaultdict(set)); named=defaultdict(list); who=defaultdict(set); runs=[]      # (place, minute) -> named tables that call there then
    towns_=defaultdict(lambda:defaultdict(set)); [towns_[x['tn']][k].add(m%1440) for x in T if x['tn'] and '-' not in (x['no'] or '') for k,m,_ in x['c']]
    def seed(x):
        for k,a,_ in x['c']: who[k,a%1440].add(len(runs)); there[k][a%1440].add(len(runs))
        named[x['tn'],x['op']].append(x)
        if '-' not in (x['no'] or ''): [towns_[x['tn']][k].add(m%1440) for k,m,_ in x['c']]
        runs.append(x)
    def met(x):
        """named table -> its calls that agree: (index in x, minute there)"""
        h=defaultdict(list)
        for i,(k,a,_) in enumerate(x['c']):
            for d in range(-W,W+1):
                for r in who.get((k,(a+d)%1440),()): h[r].append((i,a+d))
        return h
    edge=Counter((x['tn'],k) for x in T if x['tn'] and x['c'] and '-' not in(x['no'] or '') for k in{x['c'][0][0],x['c'][-1][0]}); left=[]      # how many tables that have the name in print begin or end in a town
    away=defaultdict(list); [away[x['tn'],e[0]].append((e[2],f[2])) for x in T if x['tn'] and x['c'] and '-' not in(x['no'] or '') for e,f in((x['c'][0],x['c'][-1]),(x['c'][-1],x['c'][0])) if e[2] and f[2]]
    num_={}; sure_=0
    for k,l in away.items():      # San Antonio, where one table of the Sunset Limited goes off to El Paso and another to New Orleans, is where its timetable is divided, not its terminal
        if edge[k]>1 and any((a_:=miles(e,p))>30 and (b_:=miles(e,q))>30 and miles(p,q)**2>=a_*a_+b_*b_+a_*b_ for e,p in l for _,q in l): edge[k]=1      # more than 120 degrees apart
    over={id(x) for x in T if x['tn']}      # the name stands over the column
    for x in T:
        if x['tn']: seed(x); continue
        if x.get('not'): continue
        one_='-'.join(all_(x))
        if one_ and x['c'] and (z:=says_(x,one_)): x['tn']=z; seed(x); sure_+=1; continue
        for n in [*([one_] if '-' in one_ and f"{x['op']}|{one_}" in NN else []),*all_(x)[:3]]:
            z=(not strange(x,n) or None) and NN.get(f"{x['op']}|{num(n)}") or (vote[x['op'],int(n)].most_common(1)[0][0] if '-' not in n and (x['op'],int(n)) in vote else None)
            if z and num(n)!='0': left.append((x,z)); num_[id(x)]=n; break
    print('number and route as in the list',sure_,end=' | '); known={x['tn'] for x in runs}
    def rides(x,z):      # 5-13 from New Orleans to Denver, 14-6 from Dallas to New Orleans: cars that are with the train for a part of their way only. It has the name when that is two thirds of the way, at the minutes of the train where those are known
        if len(set(all_(x)))<2 or {NN.get(f"{x['op']}|{n}") for n in all_(x)}=={z}: return True
        own={t for n in [*all_(x)[:3],'-'.join(all_(x))] if NN.get(f"{x['op']}|{n}")==z for r_ in cars(x,n) for t in r_}; return along_(x,{k for k,m,_ in x['c'] if (any(min(d:=(m-v)%1440,1440-d)<=W for v in towns_[z][k]) if k in towns_[z] else flat(k) in own)})>=2/3
    at=defaultdict(set)      # the first table to get the name is the one that most others of the number agree with; the longest of them, when there is a choice
    for i,(x,z) in enumerate(left):
        for k,m,_ in x['c']: at[z,k,m%1440].add(i)
    agree={id(x):len(set().union(*(at[z,k,m%1440] for k,m,_ in x['c']))) for x,z in left if x['c']}
    road=defaultdict(lambda:defaultdict(set))      # San Diegan, 71 to 79: not the 73 of another division, but the road where most of its numbers run
    for x,z in left:
        if x['c']: road[z,x['op']][frozenset((x['c'][0][0],x['c'][-1][0]))].add(num_[id(x)])
    for (z,op),e in road.items():
        ends_,n=max(e.items(),key=lambda a:len(a[1]))
        if z in known or len(by_name[op,z])<4 or len(n)<3 or len(ends_)<2 or any(CARS.get(k) for k in by_name[op,z]): continue
        towns=set().union(*({k for k,_,_ in x['c']} for x,v in left if v==z and x['op']==op and x['c'] and {x['c'][0][0],x['c'][-1][0]}==ends_))
        for x,v in left:
            if v==z and x['op']==op and x['c'] and not x['tn'] and {x['c'][0][0],x['c'][-1][0]}<=towns: x['tn']=z; seed(x)
        known.add(z)
    for x,z in sorted(left,key=lambda a:(-agree[id(a[0])],a[0]['c'][0][1]-a[0]['c'][-1][1]) if a[0]['c'] else (0,0)):
        if not x['tn'] and z not in known and x['c'] and not strange(x,num_[id(x)]) and rides(x,z): known.add(z); x['tn']=z; seed(x)
    tip={}; [tip.setdefault(e[0],e[2]) for x in T if x['c'] for e in (x['c'][0],x['c'][-1]) if e[2]]; next_to={}
    def beside(e):
        if e[0] not in next_to: next_to[e[0]]=[e[0],*(k for k,g in tip.items() if k!=e[0] and e[2] and abs(g[0]-e[2][0])<.05 and abs(g[1]-e[2][1])<.06 and miles(g,e[2])<=3)]
        return next_to[e[0]]
    def spread():      # to every table of that number that meets one already named
        n=0
        while True:
            got=[]
            for x,z in left:
                if x['tn'] or not x['c'] or not rides(x,z): continue
                ends={x['c'][0][0],x['c'][-1][0]}      # one meeting on the way may be chance: it takes two, or one where this table begins or ends
                road_={flat(k) for y in named[z,x['op']] for k,_,_ in y['c']}|{t for r_ in cars(x,num_[id(x)]) for t in r_}
                if strange(x,num_[id(x)]) and len({flat(k) for k,_,_ in x['c']}&road_)<2: continue
                if any(runs[r]['tn']==z and ((p:={x['c'][i][0] for i,_ in h})&ends or len(p)>1 or set(re.findall(NUM,x['no'] or ''))&set(re.findall('[0-9]+',runs[r]['no'] or ''))&{str(k) for k in range(1,9999)} and p&{runs[r]['c'][0][0],runs[r]['c'][-1][0]}) for r,h in met(x).items()): got.append((x,z))
            if not got:      # or it goes on with its number where the named part stops, within three hours: El Paso 7:35, El Paso 8:05
                for x,z in left:
                    if x['tn'] or not x['c'] or len({k for k,_,_ in x['c']})<3 or not rides(x,z): continue
                    mine=[k for k,_,_ in x['c']]; way=lambda r:len(v:=[mine.index(k) for k,_,_ in r['c'] if k in mine])>1 and v[-1]>v[0]
                    if any(r['tn']==z and r['op']==x['op'] and plain(r) and way(r) for r in named[z,x['op']]): continue      # its own tables show this stretch already
                    for e,sign,k_ in((e_,s_,k_) for e_,s_ in((x['c'][0],1),(x['c'][-1],-1)) for k_ in beside(e_)):      # Phenix City and Columbus are the two banks of a river
                        if edge[z,e[0]]>1 and not all(NN.get(f"{x['op']}|{int(n)}")==z for n in re.findall(NUM,x['no'] or '')): continue      # its terminal: what goes on from there is another train of the number
                        for r in {r for m_,l_ in there.get(k_,{}).items() if 5<=sign*(e[1]-m_)%1440<=180 for r in l_}:
                            y=runs[r]; far=y['c'][0 if sign>0 else -1]; end=x['c'][-1 if sign>0 else 0]
                            if y['tn']!=z or y['op']!=x['op'] or not far[2] or not e[2] or not end[2]: continue
                            if y['no'] and not set(re.findall('[0-9]+',y['no']))&set(re.findall(NUM,x['no'] or '')): continue
                            m,q=miles(far[2],e[2]),miles(e[2],end[2])
                            if m>30 and miles(far[2],end[2])>=.75*(m+q): got.append((x,z)); break
                        else: continue
                        break
            for x,z in got: x['tn']=z; seed(x)
            n+=len(got)
            if not got: return n
    a=spread(); lent=[]; nos=defaultdict(set)
    for y in runs: nos[y['tn']]|=set(re.findall(NUM,y['no'] or ''))
    # the other direction: the same printed table has a named train over the same places, as fast, that does not yet run this way
    byt=defaultdict(list)
    for x in T: byt[x['t']].append(x)
    says=lambda x:NN.get(f"{x['op']}|{int(x['no'])}") if re.fullmatch('0*[1-9][0-9]*',x['no'] or '') else None
    line=lambda x:list(dict.fromkeys(k for k,_,_ in x['c']))
    def other(n,x,a,b):      # another table has the train of that name go from a to b at an hour of its own: the Portland Rose goes on to Seattle as 457, so 459 is not the return of 458
        at=lambda z:{k:m for k,m,_ in z['c'][::-1]}; u=at(x)
        for z in runs:
            if z['tn']!=n or z is x: continue
            v=at(z)
            if a in v and b in v and line(z).index(a)<line(z).index(b) and all(30<(v[k]-u[k])%1440<1410 for k in(a,b)): return True
        return False
    def turned(x,g):
                a_=line(x); fit={}
                if len(a_)<4: return []
                nr=lambda z:{int(v) for v in all_(z)}; own_name=says(x); fit_=lambda n:own_name in(None,n)      # the two ways have neighbouring numbers: 17 and 18
                for y in g:
                    if nr(x) and nr(y) and not any(abs(u-v)==1 for u in nr(x) for v in nr(y)) or x['no'] and not nr(x) or not fit_(y['tn']): continue
                    b_=line(y); both=[k for k in b_ if k in a_]
                    if not y['tn'] or len(both)<max(.85*len(a_),.6*len(b_)) or len(both)<4 or [k for k in a_ if k in b_]!=both[::-1]: continue
                    if not(nr(x) and nr(y)) and any(z is not x and not z['tn'] and [k for k in line(z) if k in(both[0],both[-1])]==[both[-1],both[0]] for z in g): continue      # one of forty without a number from New York to Philadelphia
                    far=lambda z:(lambda t:abs(t[both[-1]]-t[both[0]]))({k:m for k,m,_ in z['c']})
                    p,q=far(x),far(y)
                    if max(p,q)<=1.1*min(p,q) and not any(z['tn']==y['tn'] and z is not y and [k for k in line(z) if k in(both[0],both[-1])]==[both[-1],both[0]] for z in g) and not other(y['tn'],x,both[-1],both[0]): fit[y['tn']]=1
                return list(fit)
    heads=defaultdict(set); [heads[x['t'],x['no'],x['op'],x['c'][0][0]].add((x['c'][0][1]//30,x['tn'] or '')) for x in T if x['c'] and re.fullmatch('[0-9]+',x['no'] or '')]
    # one number over two trains from the same town, '68' over the Commodore Vanderbilt (16:00) and the Lake Shore Limited (18:30), is no number of the second
    vague=lambda x:any(n and m!=x['c'][0][1]//30 for m,n in heads.get((x['t'],x['no'],x['op'],x['c'][0][0]),()))
    # New Orleans to San Antonio 0:45, without a name, and the Sunset Limited goes on from there at 1:00: it is that train, when the railroad runs it back over the whole of this stretch and shows it nowhere else on the way out. Before any name is lent: the cars of the Piedmont Limited go on with it
    leads=0; back_=defaultdict(list); [back_[y['op'],y['tn']].append([k for k,_,_ in y['c']]) for y in runs if y['c']]
    while True:
        got=[]
        for x in T:
            if x['tn'] or x.get('not') or len({k for k,_,_ in x['c']})<3: continue
            own=set(re.findall(NUM1,x['no'] or '')); fits=set(); e0,e1=x['c'][0],x['c'][-1]; mine=[k for k,_,_ in x['c']]
            if not e0[2] or not e1[2] or miles(e0[2],e1[2])<100: continue
            shown=lambda c:len(v:=[mine.index(k) for k in c if k in mine])>1 and v[-1]>v[0]      # the named train runs this way here already, in a table of its own
            for e,far,sign in((e1,e0,1),(e0,e1,-1)):
                for m_,l_ in there[e[0]].items():
                    if not 0<=sign*(m_-e[1])%1440<=30: continue
                    for r in l_:
                        y=runs[r]; end=y['c'][-1 if sign>0 else 0]; two=set(re.findall(NUM1,y['no'] or ''))
                        if y['op']!=x['op'] or edge[y['tn'],e[0]]>1 or y['c'][0 if sign>0 else -1][0]!=e[0] or own and not own&two or not end[2]: continue
                        if miles(far[2],end[2])<.75*(miles(far[2],e[2])+miles(e[2],end[2])): continue
                        if any(e0[0] in c and e1[0] in c and c.index(e0[0])>c.index(e1[0]) for c in back_[y['op'],y['tn']]) and not any(shown(c) for c in back_[y['op'],y['tn']]): fits.add(y['tn'])
            if len(fits)==1: got.append((x,fits.pop()))
        for x,n in got: x['tn']=n; seed(x); back_[x['op'],n].append([k for k,_,_ in x['c']])
        leads+=len(got)
        if not got: break
    # the number next to that of a named train, over the same road the other way: No. 400 from Minneapolis to Chicago is the return of the Twin Cities 400, No. 401, before the cars it takes along from Ashland lend it the name of their own train
    byno=defaultdict(list); [byno[y['op'],plain(y)].append(y) for y in runs if y['c'] and plain(y)]; next_=0
    for x in T:
        n=plain(x)
        if x['tn'] or x.get('not') or not n or not x['c'] or f"{x['op']}|{n}" in NN or f"{x['op']}|{n}" in ELSE: continue
        e0,e1=x['c'][0],x['c'][-1]; z=set()
        if not e0[2] or not e1[2] or miles(e0[2],e1[2])<100: continue
        for y in byno[x['op'],n+1 if n%2!=even_[x['op']] else n-1]:
            w=[k for k,_,_ in y['c']]
            if id(y) in printed and not by_name[x['op'],y['tn']] and e0[0] in w and e1[0] in w and w.index(e0[0])>w.index(e1[0]) and flat(e0[0])[:6] not in re.sub('[^a-z]','',y['tn'].lower()): z.add(y['tn'])
        z={v for v in z if not any(e0[0] in w and e1[0] in w and w.index(e0[0])<w.index(e1[0]) for y in named[v,x['op']] if id(y) in printed for w in [[k for k,_,_ in y['c']]])}      # that way has its train of this name already
        if len(z)==1: x['tn']=z.pop(); seed(x); next_+=1
    print('the next number over the same road the other way',next_,end=' | ')
    lone={}; beside_=Counter(); firms=defaultdict(set); [firms[y['tn']].add(y['op']) for y in runs]
    for x in T:
        if x['tn'] or x.get('not') or len(x['c'])<3: continue
        C=x['c']; cov=defaultdict(set)
        for r,h in met(x).items():
            if len(h)<2: continue
            at={k:[b for q,b,_ in runs[r]['c'] if q==k] for k in {C[i][0] for i,_ in h}}; calls_={k for k,_,_ in runs[r]['c']}
            # the calls that fit one and the same journey: same time between them in both tables, and really apart
            best=set()
            for i,_ in h:
                for b in at[C[i][0]]:
                    if abs((C[i][1]-b+720)%1440-720)>W: continue
                    s={j for j,_ in h if any(abs((C[j][1]-C[i][1])-(u-b))<=2*W for u in at[C[j][0]])}
                    if len(s)>len(best): best=s
            # a train of another railroad that calls at the same towns, and leaves and arrives at other hours, runs on a line beside it: the North Shore at 7:00 and the Commuter 400 of the North Western at 7:30 are together only from Waukegan to Racine
            if x['op']!=runs[r]['op'] and best and {C[0][0],C[-1][0]}<=calls_ and (not {0,len(C)-1}<=best or sum(C[i][0] in calls_ for i in range(len(C)))>=2*len(best)): beside_[runs[r]['tn'],x['op'][:14],x['no']]+=1; continue
            if any(C[i][2] and C[j][2] and miles(C[i][2],C[j][2])>20 for i in best for j in best): cov[runs[r]['tn']]|={C[i][0] for i in best}
        if not cov: continue
        o=sorted(cov,key=lambda n:-len(cov[n])); own=cov[o[0]]-set().union(*(cov[n] for n in o[1:])) if o[1:] else cov[o[0]]; pos={k:g for k,_,g in C}
        far=max((miles(pos[p],pos[q]) for p in own for q in own if pos[p] and pos[q]),default=0)
        if os.environ.get('SHOW') and x['q'][0][1][0]=='Miami' and 'Eastern Ill' in x['op']: print('SHOW',C[0][1]%1440,{n:sorted(k[0] for k in v) for n,v in cov.items()})
        back=turned(x,byt[x['t']])      # running along with another train for a part of the way says less than its own twin beside it
        if len(back)==1 and back[0]!=o[0] and back[0] in cov: lent.append((x,back[0])); continue
        if (own_:=set(re.findall(NUM,x['no'] or ''))) and not own_&nos[o[0]] and not vague(x) and len(cov[o[0]])<.8*len(pos): lone[id(x)]=along_(x,cov[o[0]])
        ends_={C[0][0],C[-1][0]}<=cov[o[0]] and len(cov[o[0]])>3 and far>300      # a summary with few stops names the whole of it: Chicago, Reno, Sacramento, San Francisco for the San Francisco Overland, No. 27
        if far>40 and (len(cov[o[0]])>=.3*len({k for k,_,_ in C}) or ends_) and all(len(cov[n]-cov[o[0]])*2<=len(cov[o[0]]-cov[n]) for n in o[1:]): lent.append((x,o[0]))
    # A number of its own says that it is a train of its own: Atlanta to San Francisco, No. 47, meets the Argonaut in New Orleans, and the cars go on with that. Not when such cars run both ways (Cincinnati to
    # New Orleans, No. 11, and No. 12 back, with the City of New Orleans), nor when another railroad has it nearly all the way: each gives its own number (Mount Royal, City of Denver)
    tips=lambda x:(x['c'][0][0],x['c'][-1][0]); way_=defaultdict(list); [way_[x['op'],*tips(x)].append(x) for x in T if x['c']]
    back_=defaultdict(list); [back_[n].append([k for k,_,_ in x['c']]) for x,n in [*lent,*((y,y['tn']) for y in runs)] if x['c']]
    def runs_back(x,n): p,q=tips(x); return any(p in c and q in c and c.index(p)-c.index(q)+1>=.8*len(c) for c in back_[n])
    # the number next to one that has the name, on the same railroad and the other way: No. 52 is the return of No. 51, the Mount Royal
    nums_=defaultdict(list); [nums_[y['op'],y['tn']].append((int(v),[k for k,_,_ in y['c']])) for y in runs if y['c'] for v in re.findall(NUM,y['no'] or '')[:3] if int(v)]
    def pair_(x,n,own_name=False):
        w=[k for k,_,_ in x['c']]; own=[int(v) for v in re.findall(NUM,x['no'] or '')[:3]]
        return any(abs(v-u)==1 and (own_name or max(u,v)%2==even_[x['op']]) and len(z:=[c.index(k) for k in w if k in c])>1 and z[0]>z[-1] for v,c in nums_[x['op'],n] for u in own)
    comes=lambda x,n:runs_back(x,n) or pair_(x,n) or any(not y['tn'] and plain(x) and plain(y) and abs(plain(y)-plain(x))==1 and any(runs[r]['tn']==n and len({y['c'][i][0] for i,_ in h})>1 for r,h in met(y).items()) for y in way_[x['op'],*tips(x)[::-1]])
    # and a railroad knows its own trains: No. 18 of the Southern is the Birmingham Special in its list, and No. 17 has that name, though its cars meet the Pocahontas
    b_=len(lent); lent=[(x,n) for x,n in lent if says(x) in(None,n) or not pair_(x,says(x),True)]; print('the list says otherwise',b_-len(lent),end=' | ')
    b_=len(lent); lent=[(x,n) for x,n in lent if x['op'] not in firms[n] or not set(all_(x))&nos[n] or rides(x,n)]; print('with the train for less than two thirds of the way',b_-len(lent),end=' | ')
    kept_=[(x,n) for x,n in lent if id(x) not in lone or comes(x,n) or x['op'] not in firms[n] and lone[id(x)]>=.8]
    print('beside it on another line',sum(beside_.values()),beside_.most_common(8),end=' | '); print('a number of its own',len(lone),'without the name',len(lent)-len(kept_)); lent=kept_
    for x,n in lent: x['tn']=n; seed(x)
    listed=0      # the railroad's own list gives the number that name, and the train of the number next to it has it the other way
    for x in T:
        if x['tn'] or x.get('not') or len(x['c'])<2: continue
        z={NN.get(f"{x['op']}|{v}") for v in all_(x)[:3]}-{None}
        if len(z)==1 and not any(strange(x,v) for v in re.findall(NUM1,x['no'] or '')[:3]) and pair_(x,(z:=z.pop()),True) and rides(x,z): x['tn']=z; seed(x); listed+=1
    print('named by the list, as the return of the next number',listed,end=' | ')
    print('leads up to a named train that comes back the same way',leads,end=' | '); turn=0
    # where nearly every other train that way has its name in print, the one without has none: No. 24 from Pittsburgh ends at Broad Street, and is not the Metropolitan
    def blank(x,g):
        w={k:i for i,(k,_,_) in enumerate(x['c'])}; l=[y for y in g if y is not x and len(z:=[w[k] for k,_,_ in y['c'] if k in w])>1 and z[0]<z[-1]]; return sum(id(y) in over for y in l)>=max(4,.7*len(l))
    for g in byt.values():
        for x in g:
            if x['tn'] or x.get('not'): continue
            fit=turned(x,g)
            if len(fit)==1: x['tn']=fit[0]; seed(x); turn+=1
    a+=spread(); print('the other way',turn,end=' | '); print('trains with a name',len(runs),'names',len({x['tn'] for x in runs}),'| by number',a,'by running along',len(lent),'| same number, another train',sum(not x['tn'] for x,_ in left))
    print_=defaultdict(set); [print_[x['tn']].update(int(v) for v in all_(x)) for x in T if id(x) in over]; bare_={(x['op'],plain(x),x['tn']) for g in byt.values() for x in g if x['tn'] and x['c'] and id(x) not in over and plain(x) and plain(x) not in print_[x['tn']] and says(x)!=x['tn'] and blank(x,g)}
    for x in T:
        if x['tn'] and id(x) not in over and plain(x) and (x['op'],plain(x),x['tn']) in bare_: x['tn']=None
    print('no name, where the others have theirs',len(bare_),sorted(f'{n} {t} {o[:12]}' for o,n,t in bare_)[:80])
    # A railroad with several divisions uses a number in each of them: No. 26 of the West Shore leaves Albany at 5:55, and the Twentieth Century Limited, which is No. 26 too, at 6:38. Where the columns that have the name in print are in its towns at other hours all the way, or
    # in the one town that it shares with them go on by themselves an hour before, it is no train of that name
    others=defaultdict(list); [others[x['op'],x['tn'],plain(x)].append({k:[m for v,m,_ in x['c'] if v==k] for k,_,_ in x['c']}) for x in T if id(x) in over and x['tn'] and plain(x) and x['c']]; shed=[]
    for x in T:
        if not x['tn'] or not plain(x) or not x['c'] or id(x) in over: continue
        l=others[x['op'],x['tn'],plain(x)]; off={}; inner=set()
        for at in l:
            for k,m,_ in x['c']:
                for t in at.get(k,()): d=(t-m)%1440; off[k]=min(off.get(k,1440),d,1440-d)
            inner|=set(list(at)[1:-1])
        if off and (min(off.values())>45 if len(off)>1 else min(off.values())>60 and inner&set(off)): shed.append((x['tn'],x['no'],x['c'][0][0][0] if isinstance(x['c'][0][0],tuple) else x['c'][0][0])); x['tn']=None
    print('the number, but at other hours',len(shed),shed[:60])
    # No. 34 is the Northwest Special to Salt Lake City; its column goes on to Chicago with the trains that leave there half an hour later or more: cut where the cars of the list end, or begin
    for x in T:
        n=plain(x); z=NN.get(f"{x['op']}|{n}")
        if x['tn'] or x.get('not') or not n or not z: continue
        q=x['q']; at_=lambda c:kk(c[1]) if isinstance(c[1],tuple) else None; piece=lambda l:dict(x,c=[(kk(c[1]),c[0],c[1][2]) for c in l if isinstance(c[1],tuple)])
        for i in range(2,len(q)-1):
            if at_(q[i]) is None or at_(q[i])!=at_(q[i-1]) or q[i][0]-q[i-1][0]<30: continue
            for first,towns,l in((True,{b for _,b in cars(x,n)},q[:i]),(False,{a for a,_ in cars(x,n)},q[i:])):
                if flat(at_(q[i])) in towns and len(l)>2 and 'cut_' not in x and not strange(y:=piece(l),n) and on_way(y,n): x['cut_']=(i,first,z)
    for x in T: del x['c']

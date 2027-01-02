"""The buses in the tables of trains. A railroad prints the coach that takes the passengers of its train on, or brings them, in the column of that train: to Long Beach from the Chief at Pasadena, to New York from Jersey City. The Guide marks many
of them, tools/crossings.txt lists the others. Every one is a bus of the railroad with a trip, a number of none and a page of its own:
  - a column that is a bus from end to end is no train
  - a town that the bus goes to is not on the way of the train: its column ends where the bus leaves it, or begins where it meets it
  - what one table of the railroad marks is a bus in all of them, though another prints it like stops of the train: Del Monte, Monterey and Pacific Grove between San Jose and Santa Barbara
  - only over a harbour, from Jersey City and from Oakland, the column keeps the way, for the train is one to New York and to San Francisco; the bus that did it is a trip as well, and the page of the train names it
A ferry is none: it was the traffic of the harbour. What the tables have of one alone is left out, but for the ships of the railroads and those that sail farther than HARBOUR miles."""
import re
from collections import Counter,defaultdict
from itertools import count
CITY={'newyork','philadelphia','norfolk','sanfrancisco'}      # where a ferry comes in from the last station of a railroad
LOG=[]; D=1440; HARBOUR=60; HOP=15; OVER=12      # and of a railroad's own ferry a few miles are no ship
def crossings(path):
    "crossings.txt: (town, town, 1 bus / 2 ferry / 3 connection, the minutes it takes at most, whether a company is one of those the line is about)"
    for l in path.read_text(encoding='utf8').splitlines():
        m=re.fullmatch(r'(.+?) = (.+?): (bus|ferry|connection)(?: up to (\d+) minutes)?(?:; (only|not) (.+))?',l)
        if not m: assert not l.strip() or l[0]=='#',l; continue
        yield m[1],m[2],('bus','ferry','connection').index(m[3])+1,int(m[4] or D),lambda o,not_=m[5]!='only',w=tuple(w.strip() for w in (m[6] or '').split('|') if w.strip()):bool(w and o.startswith(w))!=not_
def apart(keep,A,key,kk,miles,path):
    """keep: the trips; A: the tables, {number or place in the list: (table, page, …)}. The trips are changed, and those of the buses put after them. -> {new table: its company} x['coaches']: the buses that a train which goes on itself meets"""
    lines=defaultdict(list); st=Counter(); town=lambda c:c[1][:2]; at=lambda c:(kk(c[1]),c[0]%D); name=lambda s:(key(s.rsplit(', ',1)[0]),s.rsplit(', ',1)[1]); stops=lambda x:[c for c in x['q'] if isinstance(c[1],tuple)]
    for a,b,kind,most,of in crossings(path):
        for k in((name(a),name(b)),(name(b),name(a))): lines[k].append((kind,most,of))
    def ways(x):
        """the stops of a trip, and for each but the last what goes from it to the next one: 0 the train, 1 a bus, 2 a ferry, 3 something else, None within a town. As Network.by has it: to a town that is marked, and from there too; where the bus has a way of its own beyond that, the train goes as far as its first town"""
        l=stops(x); n=len(l); out=[]
        def beyond(i,d):
            t=town(l[i])
            while 0<=i<n and town(l[i])==t:
                if not l[i][2]&1024: return True
                i+=d
            return 0<=i<n and l[i-d][2]&l[i][2]&1024
        for i in range(n-1):
            a,b=l[i],l[i+1]; m=a[2]&1024,b[2]&1024
            if town(a)==town(b): out.append(None); continue
            by=1 if all(m) or (not beyond(i,-1) if m[0] else m[1] and not beyond(i+1,1)) else 2 if (a[2]|b[2])&2048 else next((kind for kind,most,of in lines.get(((key(a[1][0]),a[1][1]),(key(b[1][0]),b[1][1])),()) if of(x['op'] or '') and b[0]-a[0]<=most),0)
            out.append(2 if by==1 and any(c[3] and re.search(r'(?i)\bferr(y|ies)|\bliberty',str(c[3][0])) for c in(a,b)) else by)
        return l,out
    trains=[x for x in keep if x['m']=='train' and not x['hung']]; way={id(x):ways(x) for x in trains}; rail={x['op'] for x in trains if 0 in way[id(x)][1]}; gone=set()
    for x in trains:
        l,w=way[id(x)]
        if 2 in w and 0 not in w and l[0][1][2] and l[-1][1][2] and miles(l[0][1][2],l[-1][1][2])<=(HOP if x['op'] in rail else HARBOUR): gone.add(id(x)); st['ferries, left out']+=1
    keep[:]=[x for x in keep if id(x) not in gone]; trains=[x for x in trains if id(x) not in gone]; gone=set(); own=count(max(x['i'] for x in keep)+1)      # x['i']: by that another trip names it
    city=lambda c:key(c[1][0]) in CITY
    for x in list(trains):      # Cape May, Camden, over the river to Philadelphia, and from another station to North Philadelphia: a train ends at the harbour or begins there, and what stands beyond in the column is another one. Only to Prince Edward Island and over the Straits of Mackinac the cars go along
        l,w=ways(x); i=next((i for i,o in enumerate(w) if o==2 and 0 in w[:i] and 0 in w[i+1:] and (city(l[i]) or city(l[i+1]))),None)
        if i is None: continue
        c=l[i] if city(l[i]) else l[i+1+(w[i+1]!=2)]; k=next(k for k,z in enumerate(x['q']) if z is c); parts=[x['q'][:k],x['q'][k:]]; few=min(parts,key=len); x['q']=max(parts,key=len); st['cut at a harbour']+=1; LOG.append((x,few,c,None))
        if len({town(z) for z in few if isinstance(z[1],tuple)})>1: y={**x,'i':next(own),'q':few,'no':None,'tn':None}; keep.append(y); trains.append(y)
    n=len(keep)
    for x in trains:      # the town that a crossing leads to is marked like one that the Guide marks
        l,w=ways(x); by={}
        for i,o in enumerate(w):
            if o is not None: by.setdefault(town(l[i]),[]).append(o==1); by.setdefault(town(l[i+1]),[]).append(o==1)
        for c in l:
            if town(c) in by and all(by[town(c)]): c[2]|=1024
    for x in trains:      # Lamy, Santa Fe by motor coach, Albuquerque: a town off the way
        q=x['q']; i=1
        while i<len(q)-1:
            u,c,v=q[i-1:i+2]
            if c[2]&1024 and not (u[2]|v[2])&1024 and all(isinstance(z[1],tuple) and z[1][2] for z in(u,c,v)) and len({town(z) for z in(u,c,v)})==3 and miles(u[1][2],c[1][2])+miles(c[1][2],v[1][2])>1.25*miles(u[1][2],v[1][2])+3:
                keep+=[{**x,'i':next(own),'q':[list(z) for z in p]} for p in((u,c),(c,v)) if 0<(p[1][0]-p[0][0])%D<=240]; del q[i]; st['towns off the way']+=1
            else: i+=1
    trains+=keep[n:]
    F={}; far=lambda a,b:not a[1][2] or not b[1][2] or miles(a[1][2],b[1][2])>250      # the last or first towns of a train that one table says are served by a bus are that in all others with the same minutes: Miami, Key West
    within=lambda a,b:town(a)==town(b) and tuple(c[3] and c[3][0] for c in(a,b))      # from one station of a town to another: the coach of the Erie leaves Rockefeller Center at 8:30, and that says nothing of a train from Grand Central
    for mark in(False,True):
        for x in trains:
            for d,l in enumerate((stops(x),stops(x)[::-1])):
                i=0
                while i<len(l)-1 and ((k:=(d,*at(l[i]),kk(l[i+1][1]),within(l[i],l[i+1]))) in F if mark else l[i][2]&1024 and not far(l[i],l[i+1])):
                    if mark: st['at the end of a train, as another table says']+=not l[i][2]&1024; l[i][2]|=1024; l[i+1][2]|=F[k]
                    else: F[(d,*at(l[i]),kk(l[i+1][1]),within(l[i],l[i+1]))]=l[i+1][2]&1024
                    i+=1
    def rides(x):      # [(first, last)] of the stops that are one ride on a bus
        l,w=ways(x); out=[]; i=0
        while i<len(w):
            if w[i]!=1: i+=1; continue
            j=i+1; k=j
            while k<len(w) and w[k] in(None,1):
                k+=1
                if w[k-1]: j=k
            if k==len(l)-1: j=k      # all that is left are stations of the last town
            if not any(o is not None for o in w[:i]): i=0
            out.append((i,j)); i=j
        return l,out
    index=A if isinstance(A,dict) else dict(enumerate(A)); road={(index[x['t']][0]['id'],x['op']):x['t'] for x in keep if x['m']=='bus'}; firms={}      # the tables of the buses, those that there are and new ones: one for each company
    def table(t,op):
        a=index[t]; k=a[0]['id'],op
        if k not in road:
            road[k]=t=max(index)+1; firms[t]=op; index[t]=e=(dict(a[0],mode='bus'),*a[1:])
            if index is not A: A.append(e)
        return road[k]
    there=defaultdict(Counter); when=defaultdict(set); plain=Counter((x['op'],town(c)) for x in trains for c in stops(x) for _ in range(1 if c[2]&1024 else 2)); known={k for k,v in Counter((x['op'],town(c)) for x in trains for c in stops(x) if not c[2]&1024).items() if 3*v>=plain[k]}      # where the trains of a company are, and which of these towns most of its tables have without a mark
    over=lambda x,l,i,j:all(a[1][2] and b[1][2] and miles(a[1][2],b[1][2])<=OVER for a,b in zip(l[i:j],l[i+1:j+1])) and any(kind==1 and of(x['op'] or '') for a,b in zip(l[i:j],l[i+1:j+1]) for kind,_,of in lines.get(tuple((key(c[1][0]),c[1][1]) for c in(a,b)),()))
    for x in trains:
        l,w=ways(x)
        for t in {town(c) for c in l}: there[t][x['op']]+=1
        for a,b,o in zip(l,l[1:],w):
            if o==0: when[at(a)].add(x['op']); when[at(b)].add(x['op'])
    spot=lambda x:(index[x['t']][0]['id'],x['col']) if x.get('col') else None; column=defaultdict(list)      # the buses that stand in a column
    calls=lambda l:frozenset(map(at,l)); had=defaultdict(list); new=[]; as_bus=lambda x,op:dict(m='bus',op=op,no=None,tn=None,col=None,t=table(x['t'],op))
    for x in keep:
        if x['m']=='bus':
            had[x['op']].append((calls(stops(x)),x))
            if spot(x): column[spot(x)].append(x)
    for x in trains:
        for d in(0,-1):      # Trenton 7:42, and once more 7:56, when the bus from West Trenton is there
            while len(l:=stops(x))>1 and l[d][2]&1024 and town(l[d])==town(b:=l[1+3*d]) and not b[2]&1024: x['q'][:]=[c for c in x['q'] if c is not l[d]]
        l,w=rides(x)
        if not w: continue
        if len(w)==1 and w[0]==(0,len(l)-1): s=spot(x); s and column[s].append(x); x.update(as_bus(x,x['op'])); had[x['op']].append((calls(l),x)); st['columns that are a bus']+=1; continue
        cut={}
        for i,j in w:      # the stop of the train that the bus goes from or comes to: where only buses are, at Del Monte, it is the one before
            its=[(x['op'],town(l[k])) in known for k in(i,j)]; end=j==len(l)-1; both=i and not end and all(its)
            if over(x,l,i,j): st['over a harbour']+=1; continue
            if both:
                side=[town(l[k])==town(l[k+d]) and bool(l[m][2]&1024) for k,d,m in((i,-1,j),(j,1,i))]; its=side      # Shoshone 14:50, and by bus Shoshone 15:00, Sun Valley 17:00; from Shoshone the train goes on
                if side[0]==side[1]:
                    st['between two trains']+=1; LOG.append((x,l[i:j+1],l[i],x)); off=[c for c in l[i+1:j] if c[2]&1024]
                    if not(l[i][2]|l[j][2])&1024 and len(off)==j-i-1: x['q'][:]=[c for c in x['q'] if not any(c is o for o in off)]; gone.add((id(x),i,j))      # Elmira, Ithaca, Utica: nobody says from where its bus goes
                    elif j-i==1 and town(l[i-1])==town(l[i]) and not l[j][2]&1024: l[i][2]&=~1024; gone.add((id(x),i,j))
                    continue
            hub=town(l[(i if its[0] else i-1) if i and (its[0] or end or not its[1]) else j if its[1] or end else j+1]); cut[i,j]=hub,[c for k,c in enumerate(l) if i<=k<=j and (town(c)!=hub or c[2]&1024)]
        for i,j in w:      # of two rides that no train is between, to the Grand Canyon and to Long Beach, each is one; and in the table of another railroad, the Southland to Tampa in that of the Pennsylvania, it is a bus of the one whose trains are there
            if (id(x),i,j) in gone: continue
            far_=[i,*(k+1 for k in range(i,j) if far(l[k],l[k+1])),j+1]
            for a,b in zip(far_,far_[1:]):
                if len({town(c) for c in l[a:b]})<2: continue
                h=l[a] if a else l[b-1]; n_=there[town(h)]; mine=n_[x['op']]; firm=next((o for l_ in(when[at(h)],n_) if mine<=15 and (o:=max(l_,key=lambda o:(n_[o],o),default=None)) and n_[o]>=3*mine),x['op'])
                new.append(({**x,**as_bus(x,firm),'i':next(own),'q':[list(c) for c in l[a:b]],'hub':town(l[a] if j==len(l)-1 or i else l[b-1])},x if (i,j) in cut else None))
        for hub,out in cut.values():      # what is left of the column is the train's
            q=[c for c in x['q'] if not any(c is o for o in out)]; st['cut off a train']+=1
            if not any(isinstance(c[1],tuple) and town(c)==hub for c in q): c=next(c for c in x['q'] if any(c is o for o in out) and town(c)==hub); q=[z for z in x['q'] if z is c or any(z is o for o in q)]
            for c in q: c[2]&=~1024 if isinstance(c[1],tuple) and town(c)==hub else ~0
            x['q'][:]=q
            if len({town(c) for c in stops(x)})<2: gone.add(id(x)); st['nothing left of the train']+=1
    keep[:]=[x for x in keep if id(x) not in gone]; trains=[x for x in trains if id(x) not in gone]
    for y,x in sorted(new,key=lambda e:-len(e[0]['q'])):
        s=calls(stops(y)); z=next((z for o,z in had[y['op']] if s<=o),None)
        if z is None: z=y; had[y['op']].append((s,y)); keep.append(y); st['made of the column of a train']+=1
        if x: x.setdefault('coaches',[]).append(z)
    ends=lambda y:(y['op'],frozenset(town(stops(y)[k]) for k in(0,-1))); hubs=defaultdict(Counter); [hubs[ends(y)].update([y['hub']]) for y,_ in new]; hub_=lambda z,c:(z.get('hub') or max(hubs[ends(z)],key=hubs[ends(z)].get,default=town(c)))==town(c)
    ride=defaultdict(list)      # the buses that call at a town at that minute
    for op,l in had.items():
        for _,z in l:
            if index[z['t']][0]['mode']=='bus' and any(c[2]&1024 for c in z['q']):
                for k,c in enumerate(stops(z)): ride[(op,*at(c))].append((z,k))
    for x in trains:
        if x['m']!='train': continue
        i=0
        while i<len(l:=stops(x))-1:
            best=(i,None)
            for z,k in ride.get((x['op'],*at(l[i])),()):
                b=stops(z); j=i
                while j+1<len(l) and k+1<len(b) and (k:=next((n for n in range(k+1,len(b)) if at(b[n])==at(l[j+1])),len(b)))<len(b): j+=1
                if j>best[0] and len({town(c) for c in l[i:j+1]})>1: best=(j,z)
            j,z=best; w=ways(x)[1]
            if z is None or not any(o!=1 for o in w[i:j] if o is not None): i+=1; continue
            if i==0 and j==len(l)-1: x.update(as_bus(x,x['op'])); st['columns that another table has as a bus']+=1; break
            b=stops(z); u,v=l[i-1] if i else None,l[j+1] if j+1<len(l) else None; off=lambda c:sum(miles(a[1][2],b[1][2]) for a,b in((u,c),(c,v)) if a and b and a[1][2] and b[1][2])
            hub=min([c for c,o,e in((l[i],u,b[0]),(l[j],v,b[-1])) if o and at(c)==at(e) and hub_(z,c)],key=off,default=None); out=[c for c in l[i:j+1] if c is not hub]      # where the train and the bus meet
            if hub and not(u and v) and over(x,l,i,j):
                for c in out: c[2]|=1024
                i=j; st['at the end of a train, as another table says']+=1; continue
            if len(l)-len(out)<2: i=j; continue
            if hub: hub[2]&=~1024
            LOG.append((x,out,hub,z)); x['q'][:]=[c for c in x['q'] if not any(c is o for o in out)]; x.setdefault('coaches',[]).append(z); st['among the stops of a train that goes on']+=1; i=max(0,i-1)
        for y in column.get(spot(x),()):      # the coach has a piece of the column to itself: from Pasadena to Long Beach under the Chief
            b=stops(y); z=next((z for o,z in had[y['op']] if calls(b)<=o),y)
            if any(town(c)==town(b[k]) and abs((b[k][0]-c[0]+D//2)%D-D//2)<=240 for c in stops(x) for k in(0,-1)) and not any(o is z for o in x.get('coaches',())): x.setdefault('coaches',[]).append(z); st['beside its train in the column']+=1
    # the coach that the railroad prints in a block of its own above or below its trains, from Rockefeller Center to the train at Jersey City (tools/in_words.txt): the train that is there at that minute is the one it meets
    meet=defaultdict(list)
    for x in trains:
        if x['m']=='train':
            for c in stops(x): meet[(x['op'],*at(c))].append(x)
    for y in keep:
        if y['m']!='bus' or y['op'] not in rail: continue
        b=stops(y)
        if len(b)<2 or not y.get('worded') and (not b[0][1][2] or not b[-1][1][2] or miles(b[0][1][2],b[-1][1][2])>40): continue      # also one that stands in the table itself: from the ferry station into the city
        for c in (b[0],b[-1]):
            way_=lambda x:y.get('worded') or (lambda s_:len(s_)>1 and s_[0]==town(b[0]) and s_[1]==town(b[-1]))([t for t in dict.fromkeys(town(z) for z in stops(x)) if t in(town(b[0]),town(b[-1]))])      # it goes the same way: not the local that comes in as the bus does
            for x in [x for x in meet.get((y['op'],*at(c)),()) if way_(x)] or (next((l for d in range(5,181,5) if (l:=meet.get((y['op'],at(c)[0],(at(c)[1]-d)%D)))),()) if c is b[0] and c[2]&4096 else ()):      # a time that is not printed: the last train before it
                if town(b[0]) in {town(z) for z in stops(x)} and town(b[-1]) in {town(z) for z in stops(x)} and not any(z is y for z in x.get('coaches',())): x.setdefault('coaches',[]).append(y); st['printed beside its train']+=1
    # printed in the column of a train, with its number over it: that train, in every table it has, when it is where the bus sets out, or where the bus comes in, within four hours
    by_no=defaultdict(list); digits=lambda n:set(re.findall(r'\d+',re.sub('@.*','',n or '')))
    for x in trains:
        if x['m']=='train':
            for n in digits(x['no']): by_no[x['op'],n].append(x); by_no[None,n].append(x)
    for y in keep:
        if y['m']!='bus' or not isinstance(y.get('col'),tuple) or len(y['col'])<3: continue
        b=stops(y); hit=0
        if len(b)<2 or not index[y['t']][0]['id'].startswith('rail'): continue
        near=lambda c,e:town(c)==town(e) or bool(c[1][2] and e[1][2]) and miles(c[1][2],e[1][2])<=3      # Bisbee Jct. and Bisbee Junction
        own={id(x):x for n in digits(y['col'][2]) for x in by_no.get((y['op'],n),())}; all_={id(x):x for n in digits(y['col'][2]) for x in by_no.get((None,n),())}
        for x,wait in [*((x,240) for x in own.values()),*((x,75) for i,x in all_.items() if i not in own)]:      # the bus may be that of another company than the train: then the hour is to fit better
            if any(z is y for z in x.get('coaches',())): hit=1; continue
            if any(near(c,b[0]) and -5<=(b[0][0]-c[0]+D//2)%D-D//2<=wait or near(c,b[-1]) and -5<=(c[0]-b[-1][0]+D//2)%D-D//2<=wait for c in stops(x)): x.setdefault('coaches',[]).append(y); hit=1; st['printed in the column of its train']+=1
        st['its train found' if hit else 'its train not found']+=1
    print('buses in the tables of trains',dict(st),'tables',len(firms)); return firms

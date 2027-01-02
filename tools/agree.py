"""What the tables of the guide say about each other. Two tables that print the same train check each other, and one that prints it with more stops explains one that prints it with fewer.

  Rows     the lines of every table in their order, and how many of them lie between two towns
  kinds    detailed, summary (another table prints the same way with twice the stops) or foreign (the way of another company), for every table and for every stretch of it
  Trains   the trains and buses themselves: company, number, and minutes at towns. Every printed column is split into the trains it rides in: "141-14-3" is a passenger's way with three trains

build_site.py calls look() when every stop has its place, and number() when the trains have their names; nothing after it compares minutes to find out whether two columns are one train."""
import re,math,firms
from stations import TWO
from pathlib import Path
from collections import Counter,defaultdict
from itertools import groupby
from clocks import HOME as ZONE,daybits,dayname
DAY=1440
EXPLAINED={}      # (company, the two numbers): are they one train?
for l in open(Path(__file__).with_name('explained.txt'),encoding='utf8'):
    if '|' in l and l[0]!='#': o,n,_=map(str.strip,l.split('|',2)); EXPLAINED[o,frozenset(n.replace('=',' ').split())]='=' in n
def numbers(s):
    "the numbers over a column, in their order: '141-14-3' -> ['141','14','3']; N4 of the Shore Line is another train than 4, and ~90001 is one the site does not show (by_hand.aurora)"
    o=[]
    for n in re.findall(r'~\d+|(?:\b[BDN])?\d+[A-Z]?',re.sub(r'(?<=\d)[a-z]',lambda m:m[0].upper(),s or '')):
        n=n.lstrip('0')
        if n and n not in o: o.append(n)
    return o
def miles(a,b):
    k=math.pi/180; y=(a[1]-b[1])*k; x=(a[2]-b[2])*k*math.cos((a[1]+b[1])/2*k); return 3959*math.hypot(x,y)
apart=lambda a,b:abs((a-b+DAY*100+DAY//2)%DAY-DAY//2)
together=lambda d,e:bool(daybits(d)[1]&daybits(e)[1])      # is there a day on which both run?
NEXT=2      # a table that goes on on the following page is that many tables later at most

class Rows:
    "lines[t]: {town: its line in table t}, both ways in one order"
    def __init__(s,W,tab):
        s.lines={}; s.at=defaultdict(set)
        for t,I in tab.items():
            L=[]
            for w in sorted((W[i] for i in I),key=len,reverse=True):
                p=[a for k,(a,_) in enumerate(w) if not k or w[k-1][0]!=a]
                if not p: continue
                if L:
                    at={a:k for k,a in enumerate(L)}; k=[at[a] for a in p if a in at]; up=sum((b>a)-(b<a) for a,b in zip(k,k[1:]))
                    if up<0: p=p[::-1]
                    for j,a in enumerate(p):
                        if a in at: continue
                        before=next((x for x in reversed(p[:j]) if x in at),None); after=next((x for x in p[j:] if x in at),None)
                        k=at[before]+1 if before is not None else at[after] if after is not None else len(L); L.insert(k,a); at={a:k for k,a in enumerate(L)}
                else: L=list(dict.fromkeys(p))
            s.lines[t]={a:k for k,a in enumerate(L)}
            for a in L: s.at[a].add(t)
    def between(s,t,a,b):
        l=s.lines[t]; return abs(l[a]-l[b]) if a in l and b in l else 0

def ways(keep):
    "the stops of every column that are on the map: [((state, latitude, longitude), minute)]. Two towns with a border between them on one spot are one: the Soo Line comes to Portal, ND, and the Canadian Pacific goes on from North Portal, SK"
    one={}; at=lambda g,st:one.setdefault((round(g[0],2),round(g[1],2)),(st,round(g[0],2),round(g[1],2)))
    return [[(at(c[1][2],c[1][1]),c[0]) for c in x['q'] if isinstance(c[1],tuple) and c[1][2]] for x in keep]

ONLY=lambda s:re.sub('[^A-Za-z]','',s); SAID=defaultdict(list)      # page -> [({town, town}, the railroad between them)], as the Guide prints it behind a town: 'St. Louis (Wabash)' in the tables of the Union Pacific
for l in open(Path(__file__).with_name('owners.txt'),encoding='utf8'):
    if m:=re.match(r'([\d ]+) (.+) > (.+) = (.+)$',l): [SAID[int(p)].append(({ONLY(m[2]),ONLY(m[3])},m[4].strip())) for p in m[1].split()]

def kinds(keep,W,tab,rows,page):
    """{t: dict(kind, foreign, hops)}: for every hop between two towns of a table, who prints most lines there, and whose trains have most stops there (between Montgomery and Birmingham a summary can have ten lines, all of other ways). A company that prints far more of them than the one whose page it is runs the way, and the table is foreign there, if that company
    has these trains in its own tables: those of the Baltimore & Ohio from Philadelphia to Baltimore are not in the tables of the Pennsylvania, and so they run on a line of their own.
    But a full table with far more stretches of this company than of the other is its own, however many trains of others are printed around it: page 606 is that of the Richmond, Fredericksburg & Potomac, though the Seaboard has more trains in it"""
    out={}; seen={}; at=defaultdict(set)
    for i,x in enumerate(keep):
        for p,m in W[i]: at[x['op'],x['m'],p,m%DAY].add(i)
    calls=defaultdict(dict)
    for u,I in tab.items():
        for i in I:
            for k,(p,_) in enumerate(W[i]): calls[u,p].setdefault(i,k)
    def stops(u,a,b): A,B=calls[u,a],calls[u,b]; l=[abs(A[i]-B[i]) for i in A.keys()&B.keys()]; return max(l,default=0),len(l)
    def best(a,b,m):
        k=(m,a,b)
        if k not in seen:
            c={}
            for u in rows.at[a]&rows.at[b]:
                x=keep[tab[u][0]]
                if x['m']==m:
                    n=rows.between(u,a,b)
                    c.setdefault(x['op'],[]).append((n,u))
            seen[k]={o:sorted(l,reverse=True)[:2] for o,l in c.items()},{o:tuple(map(max,zip(*(stops(u,a,b) for _,u in l)))) for o,l in c.items()}
        return seen[k]
    def theirs(o,m,l,many):
        "does company o have at least a fifth of these rides in its own tables? One or two are there by chance where trains are many: with fifty a day between Chicago and Waukegan it takes more than half, or the North Shore Line would run on the rails of the North Western. One table has when it comes to Montgomery, 7:15, the other when it goes on, 7:25"
        there=lambda p,t,n=1:set().union(*(at.get((o,m,p,(t+d)%DAY),()) for d in range(-n,n+1)))
        l=set(l); n=sum(bool(there(p,t)&there(q,u,10) or there(p,t,10)&there(q,u)) for p,t,q,u in l); return min(5,max(80/max(1,many),1/.6))*n>=len(l) and n>(many>=20 and len(l)>1)
    # beyond the border a train is that of the other country, though only this company's page has it: from Laredo to Mexico City. Whoever prints more than three towns there is at home in it
    south=defaultdict(set)
    for t,I in tab.items():
        if keep[I[0]]['m']=='train': south[keep[I[0]]['op']]|={p for i in I for p,_ in W[i] if p[0]=='MX'}
    there_=max(south,key=lambda o:len(south[o]),default=None)
    for t,I in tab.items():
        x=keep[I[0]]; op=x['op']; m=x['m']; thin=mine_=0; whose=Counter(); of=Counter(); hops={}; able={}; also={}; weak={}; rides=defaultdict(list)
        for i in sorted(I,key=lambda i:-len(W[i])):
            for (p,t0),(q,t1) in zip(W[i],W[i][1:]):
                if p!=q: rides[(p,q) if p<q else (q,p)].append((p,t0,q,t1))
        for i in sorted(I,key=lambda i:-len(W[i]))[:8]: hops.update({(p,q) if p<q else (q,p):None for (p,_),(q,_) in zip(W[i],W[i][1:]) if p!=q})
        main=set(hops); hops.update({k:None for k in rides if k not in hops})
        for a,b in hops:
            c,most=best(a,b,m); mine=rows.between(t,a,b) or 1; l=[(n,o==op,o,u) for o,v in c.items() for n,u in v if u!=t]; own=max((n for n,_ in c.get(op,())),default=1); mine_+=own if (a,b) in main else 0
            if not l: hops[a,b]=(op,0); weak[a,b]=True; continue
            n,_,o,u=max(l); own_=most.get(op,(0,0)); more=[(v,o_) for o_,(v,_) in most.items() if o_!=op and v>1.6*max(1,own_[0])+2]; maybe=[o_ for _,_,o_ in sorted(((c[o_][0][0],v,o_) for v,o_ in more),reverse=True) if theirs(o_,m,rides[a,b],most[o_][1])] if not x.get('line') else []; its=next(iter(maybe),None); also[a,b]=set(maybe); hops[a,b]=(its or op,n/mine); able[a,b]=() if its or x.get('line') else {o_ for _,o_ in more}|{o_ for o_,v in most.items() if m=='train' and o_!=op and v[0]>=own_[0] and (c[o_][0][0]>=3*own and own<=mine or v[1]>=own_[1] and c[o_][0][0]>=own and (v[0],c[o_][0][0])!=(own_[0],own) and theirs(o_,m,rides[a,b],v[1]))}; weak[a,b]=own<=mine
            if (a,b) not in main: continue
            if its:
                for o_,v in c.items():
                    if o_!=op: whose[o_]+=v[0][0]
            if n>=1.8*mine and n>mine+1: thin+=1; of[u]+=1
        # beside a hop of another company, one that this company prints with no less: a minute misread on the hop from Daytona Beach to Miami, and none of the trains there is known, but the hop before it is of the Florida East Coast; the trains of the Rock
        # Island for Los Angeles call at the towns beyond El Paso where those of the Southern Pacific call
        for _ in range(6 if not x.get('line') else 0):
            for i in I:
                w=W[i]; l=[(p,q) if p<q else (q,p) for (p,_),(q,_) in zip(w,w[1:]) if p!=q and ((p,q) if p<q else (q,p)) in hops]
                for h,g in [*zip(l,l[1:]),*zip(l[1:],l)]:
                    if hops[g][0]!=op and hops[h][0]==op and hops[g][0] in able.get(h,()): hops[h]=(hops[g][0],hops[h][1])
        # a stretch between two of the same other company, no table of this one with more of its towns, and no train that begins or ends there: the Southern Pacific prints the way from Hutchinson to Kansas City, and the Rock Island runs before and behind it
        if m=='train' and not x.get('line'):
            tips={W[i][k][0] for i in I if W[i] for k in(0,-1)}
            for i in I:
                w=W[i]; l=[(p,q) if p<q else (q,p) for (p,_),(q,_) in zip(w,w[1:]) if p!=q]; j=0
                while j<len(l):
                    e=j
                    while e<len(l) and hops[l[e]][0]==op: e+=1
                    if e>j and j and e<len(l) and hops[l[j-1]][0]==hops[l[e]][0] and all(weak.get(h) for h in l[j:e]) and not any(p in tips for h,g in zip(l[j:e],l[j+1:e]) for p in {*h}&{*g}):
                        for h in l[j:e]: hops[h]=(hops[l[e]][0],hops[h][1])
                    j=max(e,j+1)
        if m=='train' and len(south[op])<4:
            for h in hops:
                if 'MX' in (h[0][0],h[1][0]) and miles(*h)>100: hops[h]=(there_,hops[h][1])
        said={}
        if m=='train' and SAID.get(page[t]):
            name={p:ONLY(c[1][0]+c[1][1]) for i in I for (p,_),c in zip(W[i],(c for c in keep[i]['q'] if isinstance(c[1],tuple) and c[1][2]))}
            for ends,firm in SAID[page[t]]: said.update({h:firm for h in hops if {name.get(h[0]),name.get(h[1])}==ends})
            hops.update({h:(o,hops[h][1]) for h,o in said.items()})
        o,n=max(whose.items(),key=lambda v:v[1],default=(None,0))
        kind='summary' if thin>.5*len(main) and not any(keep[i].get('aside') for i in I) else 'detailed'; out[t]=dict(kind=kind,foreign=o if n>1.6*mine_+2 and (kind=='summary' or sum(f==op for f,_ in hops.values())<min(.5*len(hops),max(.4*len(hops),1.6*sum(f==o for f,_ in hops.values())))) else None,thin=round(thin/max(1,len(main)),2),of=of.most_common(4),lines=len(rows.lines[t]),hops=hops,also=also,said=said)
    return out

class Trains:
    """The trains (or buses) of the guide: self.of[k] = dict(m, tokens {(company, number)}, cols [column], at {town: [minutes]}). self.legs[i] = [(first stop, last stop, train)] of column i.
    First the columns with one number, of the tables that print most stops: those with the same number that agree are one train. Then every other column is laid along these trains."""
    def __init__(s,keep,W,tab,K,rows,mode,near=3):
        s.keep,s.W,s.K,s.rows,s.near=keep,W,K,rows,near; s.of=[]; s.at=defaultdict(set); s.legs={}; s.by=defaultdict(set)
        s.named={} if mode=='bus' else {i:l for i,x in enumerate(keep) if (l:=[(k,c[1][:2],c[3][0]) for k,c in enumerate(c for c in x['q'] if isinstance(c[1],tuple) and c[1][2]) if c[3] and not c[3][1] and c[1][:2] in TWO])}
        I=[i for t,l in tab.items() for i in l if keep[i]['m']==mode and len(W[i])>1 and not keep[i]['hung']]      # what is printed above or below a bus and is not its own has no train
        s.no={i:numbers(keep[i]['no']) for i in I}
        if mode=='train':      # the Missouri Pacific prints 11 over its Colorado Eagle and over what goes on from Denver to San Francisco: the Rio Grande, whose line that is, has no No. 11
            has=defaultdict(set); [has[keep[i]['op']].update(s.no[i]) for i in I if K[keep[i]['t']]['kind']=='detailed' and not K[keep[i]['t']]['foreign']]; s.W=W; s.K=K; s.keep=keep; s.not_its=[(keep[i]['op'],o,i) for i in I if len(s.no[i])==1 and len(has[o:=s.company(i,0,len(W[i])-1)])>7 and o!=keep[i]['op'] and s.no[i][0] not in has[o] and None not in [r for k,r in enumerate(s.runs(i,0,len(W[i]))) if k and W[i][k-1][0]!=W[i][k][0]]]      # not where it runs a part of the way itself: No. 87 of the Coast Line from New York by the Pennsylvania
            for _,_,i in s.not_its: s.no[i]=[]
            print('a number that the company of the line does not have',len(s.not_its),Counter((a[:12],b[:12]) for a,b,_ in s.not_its).most_common(12))
        s.bus=mode=='bus'; s.same=defaultdict(list); [s.same[keep[i]['t'],n].append(i) for i in I for n in s.no[i]]; s.up=[]; s.changed=[]; s.inexact=[]; s.numbered=defaultdict(set); rank=lambda i:(K[keep[i]['t']]['foreign'] is not None,K[keep[i]['t']]['kind']=='summary',-len(W[i]),i); I.sort(key=rank)
        s.lent=s.connections(I) if not s.bus else {}
        # 1. what a company prints of its own lines, under one number; 2. all columns with one number, from end to end; 3. several numbers; 4. none
        for i in I:
            if len(s.no[i])==1 and K[keep[i]['t']]['kind']=='detailed':
                for a,b in s.own(i): s.place(i,a,b,False)
        s.every(I)
        if s.changed: print('one number up to a town, the other from there',len(s.changed),s.changed[::max(1,len(s.changed)//30)])
        if not s.bus: s.unite(); s.every(s.nameless(I,True)); s.unite(); s.every(s.nameless(I)); s.lend(I); s.hand(); s.rest(); s.unite(); s.inside(); s.unite(True); s.alike(); s.left()
        s.said(I); s.end()
    def said(s,I):
        "between two towns where the table says whose train it is no train of another company, though it leaves and comes at the same minutes: at 4:00 from St. Louis and at 9:00 to Kansas City the Colorado Eagle of the Missouri Pacific as well as No. 9 of the Wabash"
        name=lambda z:{c for c,_ in s.of[s.root(z)]['tokens']}; run=defaultdict(Counter); near=lambda a,b:(a[0],b[0],(b[1]-a[1])%DAY//45,a[1]%DAY)
        for i in I:
            for a,b,z in s.legs.get(i,()) if s.K[s.keep[i]['t']]['said'] else ():
                for u,v in zip(s.W[i][a:b],s.W[i][a+1:b+1]): run[near(u,v)][z]+=1
        for i in I:
            w=s.W[i]; said=s.K[s.keep[i]['t']]['said']
            for k,(a,b,z) in enumerate(s.legs.get(i,()) if said else ()):
                its={said.get(tuple(sorted((w[a][0],w[b][0])))),s.keep[i]['op']}
                if None not in its and z is not None and not its&name(z) and (l:=[(n,y) for y,n in run[near(w[a],w[b])].items() if y is not None and its&name(y)]): s.legs[i][k]=(a,b,max(l)[1])
    def every(s,I):
        "3. columns without a number that ride in one train only, 4. several numbers: a passenger's way with changes, 5. the others without a number"
        many=False
        for n in (1,0,2,0):
            wait=[]
            for i in I:
                if min(len(s.no[i]),2)==n and (n or i not in s.legs) and not s.place(i,wait=n==1 or n==0 and not many): wait.append(i)
            if n==1:      # Seattle to Omaha as No. 18: by then it is known that No. 458 goes from Seattle to Portland at these minutes
                for i in wait: s.place(i)
            many=n==2
    def nameless(s,I,lent=False):
        """trains without a number that were made of what a column shows beyond the trains known by then: they are given up, and their columns laid once more when every train with a number is whole. The Columbian was No. 17 to Harlowton when the
        summary from Chicago to Three Forks came, and one from Jacksonville to Chicago had made a train of its own of the South Wind, L. & N. No. 16.
        lent: and so are the columns with one number that go over the lines of others: the Wabash has No. 10 from Los Angeles to St. Louis, and from Los Angeles to Cheyenne that is No. 4 of the Union Pacific, which stands under 4-14 in its own tables. What such
        a column says of its company's own line stays with the train: no table of the Texas & Pacific has No. 16 without its way over the Missouri Pacific"""
        gone={z for z in range(len(s.of)) if s.up[z]==z and not s.of[z]['tokens']}; again=[i for i in I if any(s.root(z) in gone for *_,z in s.legs.get(i,()))]
        for z in gone:
            for p,l in s.of[z]['at'].items(): [s.at[p,m].discard(z) for m in l]
        if lent:
            far=[i for i in I if i in s.legs and len(s.no[i])==1 and len({s.W[i][k][0] for k,o in enumerate(s.runs(i,0,len(s.W[i]))) if o})>1 and any(s.own(i))]; again=[*dict.fromkeys(again+far)]; hit={s.root(z) for i in far for *_,z in s.legs[i]}-gone
        its=[(z,i,max(a,c),min(b,d)) for i in far for a,b,z in s.legs[i] if (s.keep[i]['op'],s.no[i][0]) in s.of[s.root(z)]['tokens'] and s.K[s.keep[i]['t']]['kind']=='detailed' for c,d in s.own(i) if max(a,c)<min(b,d)] if lent else ()
        for i in again: del s.legs[i]
        if lent: s.anew(hit); [s.add(*v) for v in its]; print('columns with one number over the lines of others',len(far))
        return again
    def anew(s,Z):
        "the stops of some trains, from the columns that are left to them"
        for z in Z: [s.at[p,m].discard(z) for p,l in s.of[z]['at'].items() for m in l]; s.of[z]['at']={}
        for i,l in s.legs.items():
            for a,b,z in l:
                if s.root(z) in Z: s.add(z,i,a,b)
    def rest(s):
        """parts without a number that the columns can tell the number of: 21-1 is No. 21 to Pueblo, so the rest is No. 1; and what looked like the way to another train (connections), but no table has a train for it, belongs to the number over the column after all"""
        on=defaultdict(set); [on[s.root(z)].add(i) for i,l in s.legs.items() for *_,z in l]; bare=lambda z:not s.of[s.root(z)]['tokens']; st=Counter(); SHOWN=[]; solo=defaultdict(list)
        for i in s.legs:
            if len(s.no[i])==1 and s.K[s.keep[i]['t']]['kind']=='detailed': solo[s.keep[i]['op'],s.no[i][0]].append(i)
        for i,l in s.legs.items():
            no=s.no[i]; op=s.keep[i]['op']; k=s.K[s.keep[i]['t']]
            if len(set(no))<2 or k['kind']!='detailed' or k['foreign']: continue
            gap=[j for j,(_,_,z) in enumerate(l) if bare(z)]; free=[n for n in dict.fromkeys(no) if not any(n==v for *_,z in l for _,v in s.of[s.root(z)]['tokens'])]
            if not free:      # between two trains it is the one that does not go its own way there: 514-418-400 is No. 418 from Mankato at 12:10, as No. 514 rests there until 5:30
                its=lambda j:next((n for n in no if any(n==v for _,v in s.of[s.root(l[j][2])]['tokens'])),None) if 0<=j<len(l) else None
                for j in gap:
                    n,m=its(j-1),its(j+1); a,b,z=l[j]
                    if not n or not m or no.index(m)!=no.index(n)+1 or not bare(z) or s.company(i,a,b)!=op: continue
                    way=s.W[i][a:b+1]; mine=[v for v,p,e in((n,way[0][0],1),(m,way[-1][0],-1)) if not any((w:=s.W[o][::e]) and any(q==p for q,_ in w[:-1]) and not any(q==r and apart(t,u)<=2 for q,t in way[1:-1] or way for r,u in w) for o in solo[op,v])]
                    if len(mine)==1: s.of[s.root(z)]['tokens'].add((op,mine[0])); s.numbered[op,mine[0]].add(s.root(z)); st['the number of the other']+=1; SHOWN.append((op[:12],'-'.join(no),way[0][0],way[-1][0],mine[0]))
            if len(free)!=1 or not gap or gap[-1]-gap[0]!=len(gap)-1 or any(s.company(i,*l[j][:2])!=op for j in gap): continue
            z=l[gap[0]][2]
            for j in gap[1:]: z=s.join(z,l[j][2])
            s.of[s.root(z)]['tokens'].add((op,free[0])); s.numbered[op,free[0]].add(s.root(z)); st['the number that is left']+=1
        for i,l in s.legs.items():
            if len(s.no[i])!=1 or i not in s.lent: continue
            for a,b,z in l:      # the train of the column that connections() found
                if not bare(z) or (j:=s.lent[i].get(b if a==0 else a)) is None: continue
                its=[v for c,d,v in s.legs.get(j,()) if not bare(v) and all(any(p==q and apart(m,n)<=1 for q,n in s.W[j][c:d+1]) for p,m in (s.W[i][a],s.W[i][b]))]
                if its: s.join(its[0],z); st['the train that it meets']+=1
            for (*_,y),(*_,z) in (*zip(l,l[1:]),*zip(l[1:],l)):
                if bare(z) and any(n==s.no[i][0] for _,n in s.of[s.root(y)]['tokens']) and all(s.no[j]==s.no[i] for v in [s.root(z)] for j in on[v]): s.join(y,z); st['its own after all']+=1
        print('parts without a number',dict(st),SHOWN)
    def left(s):
        "what no table explains in the end between two parts of the train over the column, or on the line of its own company: the Birmingham Special, No. 18, from Roanoke to Washington"
        on=defaultdict(set); [on[s.root(z)].add(i) for i,l in s.legs.items() for *_,z in l]; k=0
        for i,l in s.legs.items():
            if len(s.no[i])!=1: continue
            has=[any(n==s.no[i][0] for _,n in s.of[s.root(z)]['tokens']) for *_,z in l]
            for j,(a,b,z) in enumerate(l):
                r=s.root(z); by=[e for e in (j-1,j+1) if 0<=e<len(l) and has[e]]
                if not by or s.of[r]['tokens'] or not(len(by)>1 or s.company(i,a,b)==s.keep[i]['op']) or any(s.no[o]!=s.no[i] for o in on[r]): continue
                s.join(l[by[0]][2],z); has[j]=True; k+=1
        print('and those that are the train of the column after all',k)
    def lend(s,I):
        """A column that begins or ends on the lines of another company has a train of that one there, where one is in the towns at the minute: the Wabash prints No. 10 from Los Angeles 10:30, Salt Lake City 4:50 to St. Louis, and to Salt Lake City that is No. 4 of
        the Union Pacific. Not where a table that leaves these lines out of it has the number there as well"""
        n=0; hit=set(); known=defaultdict(set)
        for i,l in s.legs.items():
            own_=s.own(i)
            for a,b,z in l: known[s.root(z)]|={w for k,w in enumerate(s.W[i][a:b+1],a) if any(c<=k<=d for c,d in own_)}
        for i in I:
            if len(s.no[i])!=1 or not s.legs.get(i) or len({s.root(z) for *_,z in s.legs[i]})>1 and not all((s.keep[i]['op'],s.no[i][0]) in s.of[s.root(z)]['tokens'] for *_,z in s.legs[i]): continue      # No. 1 of the Bangor & Aroostook goes on from Oakfield to Fort Kent by two ways
            w=s.W[i]; r=s.runs(i,0,len(w)); part=[]
            if s.legs[i][0][0] or s.legs[i][-1][1]!=len(w)-1 or not s.own(i): continue
            for end,step in ((0,1),(len(w)-1,-1)):
                k=end; z0=s.root(s.legs[i][0 if step>0 else -1][2]); last=s.legs[i][0][1] if step>0 else s.legs[i][-1][0]
                while 0<=k+step<len(w) and r[max(k,k+step)]: k+=step
                L=range(end,k+step,step)
                if len({w[v][0] for v in L})<2 or w[end] in known[z0]: continue
                here=end; go=[]
                while here!=k:      # the Boston & Maine as far as Portland, and from there the Maine Central
                    may={s.root(y) for d in(-1,0,1) for y in s.at.get((w[here][0],(w[here][1]+d)%DAY),())}-{z0}; best=None; M=range(here,k+step,step); near=next((v for v in M if w[v][0]!=w[here][0]),None)
                    for y in may if near is not None else ():
                        if not {o for o,_ in s.of[y]['tokens']}&r[max(here,here+step)]: continue
                        at=s.of[y]['at']; f=[v for v in M if any(apart(w[v][1],u)<2 for u in at.get(w[v][0],()))]; far=f[-1]; miss=len([v for v in M if min(here,far)<=v<=max(here,far) and v not in f]); m=None
                        if len({w[v][0] for v in f})>1 and miss<=len(f)//2 and s.forward(y,w,sorted(f))==sorted(f): m=(len(f),far,y)
                        elif len({w[v][0] for v in f})==1 and any(0<=step*(w[near][1]-u)%DAY<=30 for u in at.get(w[near][0],())): m=(1,near,y)      # it is in Portland at 11:50, and the column has when the next one leaves there, 12:05
                        if m and (best is None or m>best): best=m
                    if not best or not(best[1]<last if step>0 else best[1]>last): break
                    go.append((here,*best)); here=best[1]
                if any(m>1 for _,m,_,_ in go): part+=[(a,b,y,step) for a,_,b,y in go]
            if not part: continue
            a,b=0,len(w)-1; legs=[]; mine={s.root(z) for *_,z in s.legs[i]}
            for end,far,y,step in part:
                if step>0: legs.append((end,far,y)); a=far
                else: legs.append((far,end,y)); b=far
            if a>=b: continue
            s.legs[i]=sorted([*legs,*((max(a,c),min(b,d),z) for c,d,z in s.legs[i] if max(a,c)<min(b,d) or c==d and a<=c<=b)]); hit|={*mine,*(y for *_,y in legs)}; n+=1
        # nothing but the way to the train, on the lines of others: over Boston 9:30, Portland, Bangor 3:35 stands the No. 9 that leaves Bangor at 4, and that is no reason for No. 1 to come from Boston
        way=[i for i in I if len(s.no[i])==1 and s.legs.get(i) and len({s.root(z) for *_,z in s.legs[i]})==1 and not any(s.W[i][a][0]!=s.W[i][b][0] for a,b in s.own(i)) and not any(s.no[i][0]==n_ for _,n_ in s.of[s.root(s.legs[i][0][2])]['tokens'])]
        for i in way: hit.add(s.root(s.legs.pop(i)[0][2])); s.no[i]=[]
        s.anew(hit); s.every(way); print('parts of columns that are trains of another company',n,'and columns that are only the way to one',len(way),[(s.keep[i]['op'][:12],s.keep[i]['no'],s.W[i][0][0][0],s.W[i][-1][0][0]) for i in way[:12]])
    def root(s,z):
        while s.up[z]!=z: z=s.up[z]
        return z
    def halls(s,i,a,b):
        "the stations that the table itself names, in towns where they tell trains apart"
        h=defaultdict(set); [h[t].add(n) for k,t,n in s.named.get(i,()) if a<=k<=b]; return h
    def elsewhere(s,h,k):
        "is that another station than this one? The Silver Star leaves Richmond at 10:55 from Main Street, and the Vacationer at 10:55 from Broad Street"
        return any(k.get(p) and not l&k[p] for p,l in h.items())
    def join(s,y,z):
        "two trains that turn out to be one"
        y,z=s.root(y),s.root(z)
        if y==z: return z
        y,z=min(y,z),max(y,z); a,b=s.of[y],s.of[z]; s.up[z]=y; a['tokens']|=b['tokens']; a['days']|=b['days']; a['by']|=b['by']; [a['halls'][p].update(l) for p,l in b['halls'].items()]
        for p,l in b['at'].items():
            for m in l:
                if m not in a['at'].setdefault(p,[]): a['at'][p].append(m)
                s.at[p,m].discard(z); s.at[p,m].add(y)
        return y
    def unite(s,late=False):
        """One railroad has one train of a number: the Great Northern prints No. 1 from St. Paul to Havre, from Havre to Troy and from Spokane to Seattle. Two of one company and number are one train where they are in one town at the same minute, where
        the one begins in the town the other has come to, where the one ends (or begins) in a town that the other passes soon after: No. 17 from Chicago in Harlowton, and No. 17 from Lewistown to Tacoma, which Assembly.split takes apart again; and where it
        goes on from there, by the way that some table prints, or in the same table or the next ("continued on following page"), at the pace of a train and no other piece of that number does. late: at the end, those as well of which it is known by then that they have several numbers, where they
        are together in three towns or more: No. 76 of the Coast Line, that is 276 as well. Or in one, when they have one name as well and are nowhere apart: the Flamingo is No. 18 of the Central of Georgia to Macon, and in the next table "18-17" to Albany"""
        S=defaultdict(list); [S[s.root(z)].append((i,a,b)) for i,l in s.legs.items() for a,b,z in l]; way={}; st=Counter(); G=defaultdict(set)
        def span(z):      # its first and last stop on one calendar, and its days
            L=sorted(S[z],key=lambda v:v[1]-v[2]); at={}
            for i,a,b in L:
                w=s.W[i][a:b+1]; d=0 if not at else next((at[p,m%DAY]-m for p,m in w if (p,m%DAY) in at),None)
                if d is not None: [at.setdefault((p,m%DAY),m+d) for p,m in w]
            l=sorted((v,p) for (p,_),v in at.items()); return (l[0],l[-1],[s.keep[i]['d'] for i,*_ in L])
        for z in S:
            for o,n in s.of[z]['tokens'] if late or len({n for _,n in s.of[z]['tokens']})==1 else (): G[o,n].add(z)      # not where it is open which of several numbers it has
        def tips(z):      # where its columns begin and end, but for those from where another column of it goes on: ([(town, minute)], [(town, minute)])
            on=defaultdict(list); come=defaultdict(list); first=set(); last=set()
            for i,a,b in S[z]:
                w=s.W[i][a:b+1]; [on[p].append(m) for p,m in w if p!=w[-1][0]]; [come[p].append(m) for p,m in w if p!=w[0][0]]; first.add((w[0][0],w[0][1]%DAY)); last.add((w[-1][0],w[-1][1]%DAY))
            return [(p,u) for p,u in first if not any((u-m)%DAY<=120 for m in come[p])],[(p,t) for p,t in last if not any((m-t)%DAY<=120 for m in on[p])]
        def meets(y,z,but=None):      # one column ends in Garrison at 9:25, the other begins there at 9:35: that is no other time
            a,b=s.of[y]['at'],s.of[z]['at']; c={p:min(apart(t,u) for t in a[p] for u in b[p]) for p in a if p in b and p!=but}; far=[p for p,v in c.items() if v>5]
            if far:
                f,g=[({(s.W[i][k][0],s.W[i][k][1]%DAY) for i,k,_ in S[v]},{(s.W[i][k][0],s.W[i][k][1]%DAY) for i,_,k in S[v]}) for v in (y,z)]
                far=[p for p in far if not any(q==p and (u-t)%DAY<=60 for ends,on,starts,at in ((f[1],b,g[0],a),(g[1],a,f[0],b)) for q,t,u in [(q,t,u) for q,t in ends if q==p for u in on[p]]+[(q,t,u) for q,u in starts if q==p for t in at[p]])]
            on=[p for p,v in c.items() if v<=(5 if late else s.near)]
            # No. 15 of the Harlem Division leaves New York at 4:02, and the Ohio State Limited, which is No. 15 too, at 4:00: the terminal is all they have in common
            if len(on)==1 and c[on[0]] and any(all(s.W[i][k[e]][0]==on[0] for v in (y,z) for i,*k in S[v] if any(s.W[i][m][0]==on[0] for m in range(k[0],k[1]+1))) for e in (0,1)): on=[]
            return len(on),len(far)
        named={}; two=set()
        def alike(y,z): f,g=[{s.keep[i]['tn'] for i,*_ in S[v] if s.keep[i].get('tn')} for v in (y,z)]; return len(f)==1 and f==g
        def others(y,z):      # each with a name of its own that two of its columns tell: the Maritime Express comes to Montreal as No. 1, and the Continental Limited leaves there as No. 1
            for v in (y,z):
                if v not in named: named[v]=Counter(s.keep[i]['tn'] for i in {i for i,*_ in S[v]} if s.keep[i].get('tn') and len(s.no[i])==1)
            return not named[y].keys()&named[z].keys() and min(max(named[v].values(),default=0) for v in (y,z))>1
        for k,g in G.items():
            for how in ('at one minute','from where it ends','passes','goes on')[:1 if late else None]:
                more=True
                while more:
                    more=False; l=sorted({s.root(z) for z in g}); C=[]
                    if len(l)<2: break
                    for y in l:
                        for z in l:
                            if y==z: continue
                            if how=='at one minute':
                                same,off=meets(y,z)
                                if y<z and (same>2*late or same and not off and alike(y,z)) and off*(2+late)<=same and (not late or any(together(s.keep[i]['d'],s.keep[j]['d']) for i,*_ in S[y] for j,*_ in S[z])): C.append((-same,y,z))
                                continue
                            if others(y,z): two.add((*k,*sorted(max(named[v],key=named[v].get) for v in (y,z)))); continue
                            for v in (y,z): way.setdefault(v,(*span(v),*tips(v)))
                            (_,(t,p),D,_,last),((u,q),_,E,first,_)=way[y],way[z]
                            if how=='from where it ends':      # No. 1 of the Northern Pacific comes to Butte, and goes on from there; its cars from Helena join it farther on
                                soon=min(((u_-t_)%DAY for p_,t_ in last for q_,u_ in first if p_==q_ and (u_-t_)%DAY<=120 and not any(meets(y,z,p_))),default=None)
                                a,c=way[y][0][1],way[z][1][1]      # not back to where it came from: No. 223 from Fox Lake to Chicago, and No. 223 from there to Elgin
                                if soon is not None and any(together(d,e) for d in D for e in E) and miles(a,p)+miles(q,c)<=2*miles(a,c)+15: C.append((soon,y,z))
                                continue
                            if how=='passes':
                                # it may be a few towns farther on: No. 26 from Bethlehem 4:11 PM to Philadelphia, and No. 26 from Easton 4:41 PM to New York
                                A,B=s.of[y]['at'],s.of[z]['at']; soon=[]; one={s.keep[i]['t'] for i,*_ in S[y]}&{s.keep[i]['t'] for i,*_ in S[z]}
                                for p_,t_,q_,u_ in [(p_,t_,q_,m) for p_,t_ in last for q_ in B if q_ not in(q,way[z][1][1]) for m in B[q_]]+[(p_,m,q_,u_) for q_,u_ in first for p_ in A if p_ not in(p,way[y][0][1]) for m in A[p_]]:
                                    far=miles(p_,q_) if p_!=q_ else 0; gone=(u_-t_)%DAY-60*(ZONE.get(p_[0],1)-ZONE.get(q_[0],1) if far else 0)
                                    if gone<=60 if not far else one and far<40 and .75*far-5<=gone<=3*far+15: soon.append((far,gone,p_,q_))
                                if soon and any(together(d,e) for d in D for e in E):
                                    far,gone,p_,q_=min(soon); a,c=way[y][0][1],way[z][1][1]
                                    if not any(meets(y,z,p_)) and a!=c and miles(a,p_)+far+miles(q_,c)<=1.3*miles(a,c)+10: C.append((far,gone,y,z))
                                continue
                            if any(meets(y,z,p)): continue
                            # the column itself says which train it was before, or is then: No. 1 of the North Western's lines in Dakota was 202 as far as Sioux City (202-1), and is not the Los Angeles Limited, which comes to Omaha as No. 1
                            if all(a or s.W[i][a][0]!=q for i,a,_ in S[z]) or all(b<len(s.W[i])-1 or s.W[i][b][0]!=p for i,_,b in S[y]): continue
                            gone=(u-t+5)%DAY-5; far=0 if p==q else miles(p,q)
                            if not any(together(d,e) for d in D for e in E): continue
                            gone-=60*(ZONE.get(p[0],1)-ZONE.get(q[0],1))
                            if p!=q and how=='goes on' and far<150 and .75*far-5<=gone<=3*far+15 and (any(s.rows.between(t,p,q)<4 for t in s.rows.at[p]&s.rows.at[q]) or any(abs(s.keep[i]['t']-s.keep[j]['t'])<=NEXT for i,*_ in S[y] for j,*_ in S[z])):
                                a,b=way[y][0][1],way[z][1][1]; whole=miles(a,b); mine=miles(a,p); its=miles(q,b)
                                if mine+far+its<=1.3*whole+10: C.append((far,y,z))
                    if how=='goes on': C=[c for c in C if sum(c[1]==o[1] or c[2]==o[2] for o in C)==1]
                    if C:
                        *_,y,z=min(C); st[how]+=1; s.shown.append((how,k,y,z,way.get(y),way.get(z))) if hasattr(s,'shown') else None; r=s.join(y,z); o=z if r==y else y; S[r]+=S.pop(o); [m.pop(v,None) for m in (way,named) for v in (y,z)]; more=True
        print('pieces of one train',dict(st),'and two trains of one number, one after the other:',sorted(two)) if two else print('pieces of one train',dict(st))
    def alike(s):
        """Two parts of a column, one after the other, that have the same two numbers or more are one train, as nothing tells them apart: the Union Pacific prints the Idahoan below "1-3-11", from Green River to Shoshone and from there to Portland"""
        done=[]
        for i,l in s.legs.items():
            for (_,b,y),(c,_,z) in zip(l,l[1:]):
                y,z=s.root(y),s.root(z); two=s.of[y]['tokens']&s.of[z]['tokens']
                if y!=z and len({n for _,n in two})>1 and s.W[i][b][0]==s.W[i][c][0]: done.append(('-'.join(sorted(n for _,n in two)),s.W[i][b][0])); s.join(y,z)
        print('parts of a column with the same numbers',len(done))
    def called(s,z,I):
        "the names of a train in the tables of the companies that run it, over its own number alone"
        return {s.keep[i]['tn'] for i in I if s.keep[i].get('tn') and len(s.no[i])==1 and (s.keep[i]['op'],s.no[i][0]) in s.of[z]['tokens']}
    def hand(s):
        """One railroad hands its train to the next, and both keep the number: No. 39 of the Rock Island is No. 39 of the Southern Pacific from El Paso, and either prints the whole way. Where two trains of one number and two companies are in two towns
        at the same minutes, and not both have other stops between these, each stretch is of the one whose line it is, or that has more stops there: No. 9 is a train of the Wabash to Kansas City, and of the Union Pacific from there"""
        L=defaultdict(list); [L[s.root(z)].append(i) for i,l in s.legs.items() for *_,z in l]; G=defaultdict(set); st=Counter()
        for z in L:
            for _,n in s.of[z]['tokens']: G[n].add(z)
        names={z:s.called(z,L[z]) for z in L}; who=lambda z:{o for o,_ in s.of[z]['tokens']}; there=lambda z,p,m:any(apart(m,t)<=s.near for t in s.of[z]['at'].get(p,())); own=lambda i,z:[(j,a,b) for j,(a,b,v) in enumerate(s.legs[i]) if s.root(v)==z]
        def gaps(y,z):
            "the stretches of the columns of y between two towns where z is as well: [(column, first stop, last stop, how much speaks for z)]"
            for i in dict.fromkeys(L[y]):
                w=s.W[i]
                for _,a,b in own(i,y):
                    both=[k for k in range(a,b+1) if there(z,*w[k])]
                    for k,e in zip(both,both[1:]):
                        (q,t),(p,m)=w[k],w[e]
                        if p==q: continue
                        y_,z_=({r for r,l in s.of[v]['at'].items() if r not in(p,q) and any(0<(u-t)%DAY<m-t for u in l)} for v in(y,z)); y_,z_=len(y_-z_),len(z_-y_); o=s.company(i,k,e); its=(o in who(z))-(o in who(y))
                        if min(y_,z_)<=max(y_,z_)//(3 if its else 8): yield i,k,e,99*its+z_-y_
        def give(y,z,cut):
            "hops of the columns of y that are of z; what is left of y before and behind them is two trains"
            for i,h in cut.items():
                new=[]; w=s.W[i]
                for _,a,b in own(i,y):      # from the arrival to the departure in one town it is still the train that has come, unless both are of z
                    for k in range(a+1,b+1):
                        if w[k][0]==w[k-1][0] and (k-1<=a or k-1 in h) and (k==b or k+1 in h): h.add(k)
                for a,b,v in s.legs[i]:
                    if s.root(v)!=y: new.append((a,b,v)); continue
                    k=a
                    while k<b:
                        e=k+1
                        while e<b and (e+1 in h)==(k+1 in h): e+=1
                        new.append((k,e,z if k+1 in h else y)); k=e
                    if a==b: new.append((a,b,v))
                s.legs[i]=new
                for a,b,v in new:
                    if v==z: L[z].append(i); s.add(z,i,a,b)
        def left(y,z):
            "the minutes of y from what it has left; its columns behind the stretch of z are another train"
            at=lambda I,v:[(p,m%DAY) for i in I for _,a,b in own(i,v) for p,m in s.W[i][a:b+1]]
            L[y]=[i for i in dict.fromkeys(L[y]) if own(i,y)]; back=[]; fore=set()
            for i in L[y]:
                its=[j for j,_,_ in own(i,z)]
                for j,a,b in own(i,y):
                    if its and j>max(its): back.append((i,j,a,b))
                    elif its and j<min(its): fore.add(i)
            if back and fore:
                v=len(s.of); s.up.append(v); s.of.append(dict(s.of[y],at={},tokens=set(s.of[y]['tokens']),days=set(s.of[y]['days']),by=set(s.of[y]['by']))); st['in two']+=1
                for i,j,a,b in back: s.legs[i][j]=(a,b,v)
                far=set(at({i for i,*_ in back},v))
                for i in L[y]:      # its other columns there, though they do not show the way between
                    s.legs[i]=[(a,b,v) if s.root(u)==y and i not in fore and 2*sum((p,m%DAY) in far for p,m in s.W[i][a:b+1])>b-a+1 else (a,b,u) for a,b,u in s.legs[i]]
                L[v]=[i for i in L[y] if own(i,v)]; L[y]=[i for i in L[y] if own(i,y)]
                for p,m in at(L[v],v): s.of[v]['at'].setdefault(p,[]); m in s.of[v]['at'][p] or s.of[v]['at'][p].append(m)
            s.of[y]['at']={}
            for p,m in at(L[y],y): s.of[y]['at'].setdefault(p,[]); m in s.of[y]['at'][p] or s.of[y]['at'][p].append(m)
        # what has its number only from the page of another company: the Wabash prints No. 9 as far as Seattle
        for n,g in G.items():
            for z in sorted(g):
                if len(s.of[z]['tokens'])>1: continue
                far=defaultdict(dict)
                for i in dict.fromkeys(L[z]):
                    w=s.W[i]
                    for _,a,b in own(i,z):
                        run=[]
                        for k in range(a+1,b+1):
                            if w[k][0]==w[k-1][0]: continue
                            o=s.company(i,k-1,k)
                            if run and run[-1][0]==o: run[-1][2]=k
                            else: run.append([o,k-1,k])
                        for j,(o,c,d) in enumerate(run):
                            if o and o not in who(z) and j in(0,len(run)-1) and len({p for p,_ in w[c:d+1]})>2 and miles(w[c][0],w[d][0])>40: far[o].update({(p,m%DAY):1 for p,m in w[c:d+1]})
                for o,at in far.items():
                    v=next((v for v in sorted(g) if (o,n) in s.of[v]['tokens'] and sum(there(v,p,m) for p,m in at)>1),None); st['of the company whose line it is']+=1
                    if v is None: v=len(s.of); s.up.append(v); s.of.append(dict(m=s.of[z]['m'],tokens={(o,n)},at={},days=set(s.of[z]['days']),by={o})); g.add(v); L[v]=[]
                    for p,m in at:
                        if not there(v,p,m): s.of[v]['at'].setdefault(p,[]).append(m)
        pairs=set()
        for g in G.values():
            for y in g:
                for z in g:
                    if y>=z or who(y)&who(z) or names.get(y) and names.get(z) and not names[y]&names[z]: continue      # No. 1 of the Katy is the Texas Special and No. 1 of the Missouri Pacific the Sunshine Special, and both are in Austin at 3:20 and in San Antonio at 5:35
                    a,b=s.of[y]['at'],s.of[z]['at']; c=[min(apart(t,u) for t in a[p] for u in b[p]) for p in a if p in b]; k=sum(v<=s.near for v in c); D=[{s.keep[i]['d'] for i in L[v]} for v in(y,z)]
                    if k>1 and 2*sum(v>5 for v in c)<=k and any(together(d,e) for d in D[0] for e in D[1]): pairs.add((-k,y,z))
        for _,y,z in sorted(pairs):
            A,B=list(gaps(y,z)),list(gaps(z,y)); all_=sum(v[3] for v in A)-sum(v[3] for v in B) or len(s.of[z]['at'])-len(s.of[y]['at']); cut=defaultdict(set),defaultdict(set)
            for (i,a,b,n),k in [(v,0) for v in A]+[(v,1) for v in B]:
                if (n or (all_ if not k else -all_))>0: cut[k][i].update(range(a+1,b+1))
            for (u,v),c in zip(((y,z),(z,y)),cut): give(u,v,c)
            for u,v in ((y,z),(z,y)): left(u,v)
            st['pairs']+=any(cut)
        print('one number on two railroads',dict(st))
    def inside(s):
        """A train that is in every one of its towns at the minute of another is that one: No. 5 of the Reading from Jersey City to Philadelphia is No. 5 of the Baltimore & Ohio on its way to Chicago, and No. 3 that the Seaboard prints from New York to
        Washington is No. 119 there. The number is that of the company's own table with all stops. Where both numbers stand in such a table one of them is an error, until somebody has looked at the scan and explained.txt knows: self.open. Two companies can have a number each for a train that they run together, and one column can say both: 561-62-20-6. The column of No. 339 of the North Western begins with the
        night train from Chicago that it waits for: where the rest of the printed column has the number too, it is that one's"""
        s.end(); s.up=list(range(len(s.of)))      # what each train does by the columns that are left to it
        L=defaultdict(list); [L[z].append(i) for i,l in s.legs.items() for *_,z in l]; at=defaultdict(set); st=Counter(); s.open=[]
        def runs(z):      # its days, by the columns with its own number
            N={n for _,n in s.of[z]['tokens']}; I=[i for i in L[z] if N&set(s.no[i])] or L[z]; return sum(1<<k for k in range(7) if any(daybits(s.keep[i]['d'])[1]>>k&1 for i in I))
        def where(z,n): return sorted({(s.keep[i]['t'],s.keep[i]['no']) for i in L[z] if n[1] in s.no[i] and s.keep[i]['op']==n[0]})
        for z in L: [at[p,m].add(z) for p,l in s.of[z]['at'].items() for m in l]
        strip=defaultdict(set); spot=lambda i:(s.keep[i]['t'],s.keep[i].get('col')); [strip[spot(i)].add(z) for i,l in s.legs.items() if s.keep[i].get('col') for *_,z in l]
        def begins(z,n): return any(s.root(v) not in(z,y) and n in s.of[s.root(v)]['tokens'] for i in L[z] for v in strip.get(spot(i),()))
        def own(z): return {(o,n) for o,n in s.of[z]['tokens'] if n[0]!='~' for i in L[z] if s.keep[i]['op']==o and n in s.no[i] and not (k:=s.K[s.keep[i]['t']])['foreign'] and k['kind']=='detailed'}
        for z in sorted(L,key=lambda z:len(s.of[z]['at'])):
            c=defaultdict(set); T=s.of[z]['at']; [c[y].add(p) for p,l in T.items() for m in l for d in(-1,0,1) for y in at.get((p,(m+d)%DAY),()) if s.root(y)==y!=z]
            for y in sorted(c,key=lambda y:-len(s.of[y]['at'])):
                g=own(z); alone=any(len(s.legs[i])==1 and (s.keep[i]['op'],n) in g for i in L[z] for n in s.no[i]); met=len(T)==2 and not alone and miles(*T)>60 and all(any(s.root(v) not in(z,y) and n in {k for _,k in s.of[s.root(v)]['tokens']} for i in L[z] for v in strip.get(spot(i),())) for _,n in s.of[z]['tokens'])      # two towns only, without a number or in the column of a train that has a part of its own: from Roanoke to Winston-Salem, under No. 16, that is No. 21. But No. 11 has a column of its own from Evansville to Nashville, and is not No. 81
                if met: g=set()
                if met and list(T)[-1] in c[y] and any(0<=(n-m)%DAY<=90 for m in T[list(T)[0]] for n in s.of[y]['at'].get(list(T)[0],())): c[y]|=set(T)      # Albany 0:55, Jacksonville 7:20 under No. 9 of the Illinois Central: 0:55 is when No. 9 gets there, and No. 93 leaves at 2:00
                if len(c[y])<(2 if met else max(3,len(T)-(len(T)>7))) or len(s.of[y]['at'])<len(T) or s.elsewhere(s.of[y]['halls'],s.of[z]['halls']) or not runs(y)&runs(z): continue
                a,b=s.of[y]['tokens'],s.of[z]['tokens']; f=own(y); two=sorted((v,w) for v in f for w in g if v[0]==w[0]) if not {n for _,n in a}&{n for _,n in b} else (); known=[EXPLAINED[k] for v,w in two if (k:=(v[0],frozenset((v[1],w[1])))) in EXPLAINED]
                if two and not known and all(begins(z,n) for n in g): f,g,two=f,(),(); st['before the train itself']+=1
                if two and not known and any(m in s.no[i] for v,g_ in((y,g),(z,f)) for i in L[v] for _,m in g_): known=[True]
                if two and not any(known):      # No. 1134 on Saturdays, No. 1130 but for Sundays: that one runs from Monday to Friday
                    d,e=runs(y),runs(z); u=y if d!=e and d&e==e else z if d!=e and d&e==d else None; u=u if u is not None and (2*len(T)>=len(s.of[y]['at']) or all(s.keep[i]['d'] is None for i in L[u])) else None
                    if u is None and not known: v,w=two[0]; s.open.append((v[0],v[1],w[1],where(y,v),where(z,w)))
                    st['the days of the other' if u is not None else 'two trains, says explained.txt' if known else 'two numbers']+=1
                    if u is not None:
                        for i in L[u]:
                            b=daybits(s.keep[i]['d'])[1]; rest=b&~(e if u==y else d)
                            if rest and rest!=b and len(s.no[i])==1: s.keep[i]['d']=dayname(rest)
                    continue
                its=a if f or not g and a else b; how='without a number' if not a or not b else 'of one number' if {n for _,n in a}&{n for _,n in b} else 'of two numbers' if f and g else 'the number of another table'; v=s.join(y,z); s.of[v]['tokens']=set(its) if how!='of two numbers' else a|b; L[v]=L[y]+L[z]; st[how]+=1; break
        print('trains inside another',dict(st))
    def end(s):
        "the trains that a column rides in, with what these columns print of them, numbered anew"
        of=[]; new={}
        for i,l in s.legs.items():
            for k,(a,b,z) in enumerate(l):
                z=s.root(z)
                if z not in new: new[z]=len(of); of.append(dict(s.of[z],cols=[],at=defaultdict(list)))
                l[k]=(a,b,new[z]); o=of[new[z]]; o['cols'].append((i,a,b))
                for p,m in s.W[i][a:b+1]:
                    if m%DAY not in o['at'][p]: o['at'][p].append(m%DAY)
        s.of=of
    def connections(s,I):
        """{column: its stops that it is come to by another train}. No. 617 of the Pennsylvania starts in Philadelphia, and its column begins with New York 3:00: that is No. 219. Two trains of one company are not in two towns at the same minutes, and the
        table with more lines between them has the number that runs there. A number keeps a part of each of its columns"""
        at=defaultdict(list); out={}; whole=[]
        for i in I:
            [at[s.keep[i]['op'],p,m%DAY].append((i,k)) for k,(p,m) in enumerate(s.W[i]) if s.no[i]]
        for i in I:
            if len(s.no[i])!=1: continue
            x=s.keep[i]; w=s.W[i]; n=len(w); by=defaultdict(list); best=[None,None]
            for k,(p,m) in enumerate(w):
                for j in {j for j,_ in at[x['op'],p,m%DAY]}:
                    if not set(s.no[j])&set(s.no[i]): by[j].append(k)
            for j,l in by.items():
                if not together(x['d'],s.keep[j]['d']): continue
                for e,L in enumerate((l,[n-1-k for k in reversed(l)])):      # from the first stop on, or up to the last
                    c=max((k for j_,k in enumerate(L) if L[0]<2 and 4*(j_+1)>=3*(k+1)),default=0); a,b=(0,c) if not e else (n-1-c,n-1)
                    if w[a][0]==w[b][0]: continue
                    if c>=n-2:      # all of it: over Carlsbad 7:00 PM, Clovis 12:20 AM an overview has the No. 1 to which No. 26 brings the passengers
                        if len(l)==n and s.K[x['t']]['kind']=='summary' and s.K[s.keep[j]['t']]['kind']=='detailed' and not s.K[s.keep[j]['t']]['foreign'] and s.rows.between(s.keep[j]['t'],w[0][0],w[-1][0])>=1.3*s.rows.between(x['t'],w[0][0],w[-1][0])+1: whole.append((i,j))
                        continue
                    u,v=(b,b+1) if not e else (a-1,a)
                    if len(s.no[j])>1 and not(w[u][0]==w[v][0] and (w[v][1]-w[u][1])%DAY>=60) and (s.W[j][-1] if not e else s.W[j][0])[0]!=w[b if not e else a][0]: continue      # Nos. 91 and 92 of the Fort Worth & Denver wait for hours in Childress: to Dallas goes No. 21-1. Or that column ends there: 26-2 from Carlsbad in Clovis
                    mine,its=(s.rows.between(s.keep[v]['t'],w[a][0],w[b][0]) for v in(i,j))
                    if its>=1.3*mine+1 and (best[e] is None or its>best[e][0]): best[e]=(its,a,b,j)
            if any(best) and not(all(best) and best[0][2]>=best[1][1]-1): out[i]={k:v[3] for v in best if v for k in range(v[1],v[2]+1)}      # the hop to the town of the change is the other's too
        for i,_ in whole: s.no[i]=[]; out.pop(i,None)
        print('all of it another train of the full table',len({i for i,_ in whole}),[(s.keep[i]['op'][:10],s.keep[i]['no'],s.keep[j]['no'],s.W[i][0][0][0],s.W[i][-1][0][0]) for i,j in whole][::max(1,len(whole)//25)])
        return out
    def own(s,i):
        "the stretches of a column on its company's own way, but for its connections"
        w=s.W[i]; op=s.keep[i]['op']; hops=s.K[s.keep[i]['t']]['hops']; out=[]; a=None; lent=s.lent.get(i,())
        for k in range(1,len(w)):
            p,q=w[k-1][0],w[k][0]; o,r=hops.get((p,q) if p<q else (q,p),(op,0)); mine=(p==q or o==op) and k not in lent
            if mine and a is None: a=k-1
            if not mine and a is not None: out.append((a,k-1)); a=None
        if a is not None: out.append((a,len(w)-1))
        return [(a,b) for a,b in out if len({p for p,_ in w[a:b+1]})>1]
    def hits(s,w):
        "{train: [stops of w where it is at that minute]}"
        h=defaultdict(list)
        for k,(p,m) in enumerate(w):
            seen=set()
            for d in range(-s.near,s.near+1): seen|=s.at.get((p,(m+d)%DAY),set())
            for z in seen: h[z].append(k)
        return h
    def forward(s,z,w,l):
        "does train z pass these stops of column w in the same order and at the same pace?"
        a=s.of[z]['at']; out=[]; last=None
        for k in l:
            p,m=w[k]; t=min(a[p],key=lambda t:apart(t,m))
            if last is not None:
                was,b,q=last; gone=(t-b)%DAY
                if gone>DAY-30: gone-=DAY
                if apart(gone,m-was)>12 or gone<-5 and p!=q: continue      # Pennsylvania Station 3:00 stands over Hudson Terminal 2:50
            out.append(k); last=(m,t,p)
        return out
    def clash(s,z,w,l):
        "at how many towns between these the train is at quite another time"
        a=s.of[z]['at']; return sum(1 for k,(p,m) in enumerate(w[l[0]:l[-1]+1],l[0]) if p in a and k not in l and min(apart(t,m) for t in a[p])>max(5,s.near)) if l else 0
    def lay(s,w,no,op,firm=(),runs=(),own=(),strict=None,halls={},aside=False):
        """the column laid along the trains that are known: [[first, last, train or None]]. A stop costs nothing where the train is there at that minute, a little where the train is not said to call, and more where it is there at another
        time; a change of trains costs as much as a stop and a half, and a train whose number is not over the column costs one, as does one that no table has with a number.
        firm: the stops of a company's own detailed line, where the one number over the column holds. runs: who runs the way to each stop, where that is another company; two towns are enough to know its train by, but not New York and Jersey City.
        strict: the one number over the column is from the company's own table with all stops, and a train of its with another number has to be there at the very minutes, and on one of these days: No. 815 of the Jersey Central runs from Monday to Friday, No. 853 on Saturdays.
        own: the stops on the company's own way, where no train of another runs: the Broadway Limited leaves New York, Englewood and comes to Chicago at the minutes of the Twentieth Century,
        and the North Shore Line has a train an hour to Waukegan and Milwaukee, that is there within a few minutes of one of the North Western"""
        heads=list(no); no=set(no); H={}
        for z,l in s.hits(w).items():
            if halls and s.elsewhere(halls,s.of[z]['halls']): continue
            if s.of[z]['aside'] and not aside: continue      # nor is the train that comes to Newark at 10:31 the one of the tubes that waits there
            f=s.forward(z,w,l); mine=any(n in no and (o==op or len(f)>1) for o,n in s.of[z]['tokens'])
            if not no and not s.bus and len(f)<len(w): a=s.of[z]['at']; f=sorted(set(f)|{k for k,(p,m) in enumerate(w) if p in a and any(apart(m,t)<=10 for t in a[p]) and min(abs(k-v) for v in f)<4})      # one table has when it comes to Hamilton, 7:05, the other when it goes on, 7:10
            lone=len(f)==1 and not no and not s.bus and s.of[z]['tokens'] and any(apart(m,t)<2 for p,m in [w[f[0]]] for t in s.of[z]['at'][p])      # No. 6 leaves Jacksonville at the minute, and meets the train that has the next stop of the column
            if len(f)<2 and not mine and not lone or not mine and len(f)<3 and (len(no)==1 or s.bus) and not(runs and all(o and o&{c for c,_ in s.of[z]['tokens']} for o in runs[f[0]+1:f[1]+1]) and miles(w[f[0]][0],w[f[1]][0])>=20): continue
            if 2*s.clash(z,w,f)>len(f): continue
            if strict and not mine and any(c==op for c,_ in s.of[z]['tokens']) and (4*sum(any(m%DAY==t%DAY for t in s.of[z]['at'][p]) for p,m in (w[k] for k in f))<3*len(f) or not any(together(strict,d) for d in s.of[z]['days'])): continue      # two trains of one railroad with a number each: No. 108 of the Lackawanna leaves Newark at 6:10, No. 600 at 6:08, and the passengers of both take the ferry of 6:40
            if not no and not s.bus and not lone and w[f[-1]][1]-w[f[0]][1]<12 and not all(any(apart(w[k][1],t)<1 for t in s.of[z]['at'][w[k][0]]) for k in f): continue      # two trains that pass each other are in two towns within three minutes, too: No. 426 of the Jersey Central, and one the other way without a number
            t={c for c,_ in s.of[z]['tokens']} or s.of[z]['by']; there=lambda k:any(apart(w[k][1],u)<2 for u in s.of[z]['at'].get(w[k][0],())); H[z]=(set(f),f[0],f[-1],mine,op not in t and (len({w[k][0] for k in f})<5 or sum(map(there,f))<.8*len(f)),lone)
        def off(z,k):
            "is a stop far from the way of the train between the stops of the column before and after it? No. 21 of the Missouri Pacific leaves St. Louis and comes to San Antonio with the Texas Special, but not by way of Muskogee"
            f=H[z][0]; p,m=w[k]; a,b=max(v for v in f if v<k),min(v for v in f if v>k); u=w[a][1]; gap=w[b][1]-u; l=sorted(((t-u)%DAY,q) for q,v in s.of[z]['at'].items() for t in v if 0<(t-u)%DAY<gap)
            q=max((v for v in l if v[0]<=m-u),default=(0,w[a][0]))[1]; r=min((v for v in l if v[0]>=m-u),default=(0,w[b][0]))[1]; return miles(q,p)+miles(p,r)>1.3*miles(q,r)+30
        Z=list(H); INF=1e9; n=len(Z); far={} if s.bus else {z:sum(k not in f and w[k][0] not in s.of[z]['at'] and off(z,k) for k in range(a+1,b)) for z,(f,a,b,*_) in H.items()}
        def fuller(z):
            "a train of another company, whose own table has as many towns on this stretch as the column, or more: where it is not said to call, it does not. No. 255 of the Pennsylvania and No. 601 of the Reading leave New York at 6:50, and both are in Philadelphia by 9:05"
            f,a,b,mine,other,_=H[z]; u=w[a][1]; gap=(w[b][1]-u)%DAY; return other and not mine and not s.bus and len({p for p,v in s.of[z]['at'].items() if any((t-u)%DAY<=gap for t in v)})>=len({p for p,_ in w[a:b+1]})
        full={z for z in Z if fuller(z)}
        def here(k,z):
            f,a,b,mine,other,_=H[z]; p,m=w[k]; hard=2 if k in firm and not mine or k in own and other else 0
            if k in f: return hard
            if k<a or k>b: return INF
            if p in s.of[z]['at']: return 2 if s.bus or not mine else .3 if any(v in f and w[v][0]==p for v in (k-1,k+1)) else 1 if min(apart(m,t) for t in s.of[z]['at'][p])<=45 else 2      # under its number a train may come at 23:30 here and leave at 23:59 there
            if other and not s.bus and (not no or z in full): return 2 if no else 4      # a list without numbers, and a train of another company that does not call there: the Mount Vernon leaves New York at 6:00, too, but not by Wayne Junction. So it is sooner a train that no other table has
            return .3 if s.bus or not far[z] or not off(z,k) else 5 if far[z]>1 else 2      # one town off the way can be that of a branch: No. 1 of the Great Northern has Great Falls in a summary
        # the trains of a column come in the order of its heading, read down or up: 217-123 is No. 217 and then 123, never 123 at both ends of 217
        rank=[next((heads.index(v) for _,v in s.of[z]['tokens'] if v in no),None) for z in Z]+[None] if len(heads)==len(no)>1 else []
        def path(way=0):
            cost=[[0]*(n+1) for _ in w]; back=[[0]*(n+1) for _ in w]
            for k in range(len(w)):
                for z in range(n+1):
                    h=1.01 if z==n else here(k,Z[z]); enter=(1 if not no and not s.bus else 0) if z==n else 0 if H[Z[z]][3] else 2 if not s.bus and not s.of[Z[z]]['tokens'] else 1 if no or H[Z[z]][5] else .2
                    if k==0: cost[k][z]=h+enter; back[k][z]=z; continue
                    # a change of trains happens at a town that both serve: the stop counts for both. Where none runs from the one to the other, a train is missing, unless they meet on the way: from Jacksonville to Thomasville with No. 6 to Waycross and No. 11 from there
                    best,frm=cost[k-1][z],z
                    for y in range(n+1):
                        if y==z or way and None not in(rank[y],rank[z]) and (rank[z]-rank[y])*way<0: continue
                        change=cost[k-1][y]+1.5+enter if z==n or y==n else cost[k-1][y]+1.5+enter+(min(v,1) if (v:=min(here(k-1,Z[z]),here(k,Z[y])))<INF else 0 if w[k-1][0]==w[k][0] or s.waits(Z[y],Z[z],w[k-1],w[k]) else .3 if s.meet(Z[y],Z[z],w[k-1],w[k]) else 2.5)      # one comes at 8:30, the other leaves at 9:45
                        if change<best-1e-9: best,frm=change,y
                    cost[k][z]=min(INF,best+h); back[k][z]=frm
            z=min(range(n+1),key=lambda z:cost[-1][z]); c=cost[-1][z]; l=[0]*len(w)
            for k in range(len(w)-1,-1,-1): l[k]=z; z=back[k][z]
            return c,l
        way=path()[1]; seen=[k for k,_ in groupby(rank[z] for z in way if rank and rank[z] is not None)]
        if len(set(seen))<len(seen): way=min(path(1),path(-1),key=lambda v:v[0])[1]
        legs=[]
        for k,z in enumerate(way):
            if legs and legs[-1][2]==(Z[z] if z<n else None): legs[-1][1]=k
            else: legs.append([k,k,Z[z] if z<n else None])
        # the town of the change belongs to both
        for a,b in zip(legs,legs[1:]):
            if b[2] is not None and a[1] in H[b[2]][0]: b[0]=a[1]
            elif a[2] is not None and b[0] in H[a[2]][0]: a[1]=b[0]
            elif a[2] is None or b[2] is None:
                if a[2] is None: a[1]=b[0]
                else: b[0]=a[1]
            else:
                p=s.waits(a[2],b[2],w[a[1]],w[b[0]])
                if p==w[b[0]][0]: a[1]=b[0]
                elif p: b[0]=a[1]
        return sorted(legs+[[a[1],b[0],None] for a,b in zip(legs,legs[1:]) if a[1]<b[0] and w[a[1]][0]!=w[b[0]][0] and not(None not in(a[2],b[2]) and s.meet(a[2],b[2],w[a[1]],w[b[0]]))],key=lambda l:l[:2])
    def waits(s,y,z,u,v):
        "the town, one of these two stops of a column, where train z takes over from y within an hour and a half: No. 1 of the Coast Line comes to Jacksonville at 9:00, and No. 1 of the Florida East Coast leaves at 9:15"
        a,b=s.of[y]['at'],s.of[z]['at']; return v[0] if any((v[1]-t)%DAY<=90 for t in a.get(v[0],())) else u[0] if any((t-u[1])%DAY<=90 for t in b.get(u[0],())) else None
    def meet(s,y,z,u,v):
        "do two trains meet in a town between stops u and v of a column, that it does not name?"
        a,b=s.of[y]['at'],s.of[z]['at']; gap=v[1]-u[1]
        return any((t-u[1])%DAY<=gap and (v[1]-n)%DAY<=gap and (n-t)%DAY<=90 for p in a.keys()&b.keys() if p not in(u[0],v[0]) for t in a[p] for n in b[p])
    def company(s,i,a,b):
        "the company that runs this part of a column"
        t=s.keep[i]['t']; op=s.keep[i]['op']; hops=s.K[t]['hops']; c=Counter(); w=s.W[i]
        if s.K[t]['foreign'] and not all(p[0]=='MX' for p,_ in w[a:b+1]): return s.K[t]['foreign']      # the way to Mexico City is that of the Missouri Pacific as far as Laredo
        for (p,_),(q,_) in zip(w[a:b],w[a+1:b+1]):
            if p!=q: c[hops.get((p,q) if p<q else (q,p),(op,0))[0]]+=1
        return max(c,key=lambda o:(c[o],o==op)) if c else op
    def home(s,i,a,b):
        "is this part of a column on the way of the company whose page it is, and does another table say so? Nobody but the Rutland prints Boston and Bellows Falls side by side, and it does not run there"
        op=s.keep[i]['op']; hops=s.K[s.keep[i]['t']]['hops']; w=s.W[i]; return s.company(i,a,b)==op and any(hops.get((p,q) if p<q else (q,p),(op,0))[1] for (p,_),(q,_) in zip(w[a:b],w[a+1:b+1]) if p!=q)
    def runs(s,i,a0,n):
        "who may run the way to each of these stops, when it is not the company whose page this is: the Union Pacific from Los Angeles to Salt Lake City, though the North Western prints more lines of it"
        t=s.keep[i]['t']; op=s.keep[i]['op']; hops=s.K[t]['hops']; also=s.K[t]['also']; w=s.W[i]; l=[None]*n
        for k in range(1,n):
            p,q=w[a0+k-1][0],w[a0+k][0]; h=(p,q) if p<q else (q,p); o=op if p==q else hops.get(h,(op,0))[0]; l[k]=l[k-1] if p==q else {o}|also.get(h,set()) if o!=op else None
        return l
    def firm(s,i,a0,n,most=1.5):
        "the stops of a column between two hops of its company's own way; most: that no table prints with so many times the lines"
        t=s.keep[i]['t']; op=s.keep[i]['op']; hops=s.K[t]['hops']; w=s.W[i]; good=[]; lent=s.lent.get(i,())
        for k in range(len(w)-1):
            p,q=w[k][0],w[k+1][0]; o,r=hops.get((p,q) if p<q else (q,p),(op,1)); good.append((p==q or o==op and r<most) and k not in lent and k+1 not in lent)
        return {k-a0 for k in range(a0,a0+n) if (k==0 or good[k-1]) and (k==len(w)-1 or good[k])}
    def change_of(s,i,legs,a0):
        "what connections() found at the ends of a column is cut off from its own train, and has no number yet: No. 91 comes from Pampa and waits in Childress for the train to Dallas"
        lent=s.lent.get(i,()); w=s.W[i]; out=[]; towns=lambda a,b:len({p for p,_ in w[a0+a:a0+b+1]})
        for a,b,z,g in legs:
            if z is None and not g and lent:
                if towns(a,b)>1 and all(a0+k in lent for k in range(a,b+1)): out.append((a,b,z,True)); continue
                c=next((k for k in range(b,a-1,-1) if a0+k not in lent),a-1)+1; d=next((k for k in range(a,b+1) if a0+k not in lent),b+1)-1
                if a<d<b and towns(a,d)>1: out.append((a,d,z,True)); a=d+(w[a0+d+1][0]==w[a0+d][0])
                if a<c<b and towns(c,b)>1: e=c-(w[a0+c-1][0]==w[a0+c][0]); out+=[(a,e,z,False)]*(towns(a,e)>1)+[(c,b,z,True)]; continue
                if a==b or towns(a,b)<2: continue
            out.append((a,b,z,g))
        return out
    def guests(s,i,legs,a0):
        """legs that no train explains, cut where they leave the company's own way: there the number need not hold. The page of the local No. 31 from Washington to Fredericksburg has two trains from New York above it, 12:15 and 12:30: these are
        connections, with a wait at the border or another time in another column of that number. A summary says only where one changes. A True stands beside such a stretch"""
        x=s.keep[i]; op=x['op']; hops=s.K[x['t']]['hops']; w=s.W[i]; out=[]
        for a,b,z in legs:
            if z is not None or x.get('line'): out.append((a,b,z,False)); continue
            cut=[]
            for k in range(a0+a+1,a0+b+1):
                p,q=w[k-1][0],w[k][0]; mine=None if p==q else hops.get((p,q) if p<q else (q,p),(op,0))[0]==op
                if mine is None: mine=cut[-1][2] if cut else None
                if cut and (cut[-1][2]==mine or cut[-1][2] is None): cut[-1][1]=k; cut[-1][2]=mine
                else: cut.append([k-1,k,mine])
            if len(cut)<2 and not(cut and len(legs)>1): out.append((a,b,z,False)); continue
            for j,(c,d,mine) in enumerate(cut):
                its=False
                if mine is False:
                    waits=max([w[k+1][1]-w[k][1] for k in (c-1,d) if a0<=k and k+1<len(w) and w[k][0]==w[k+1][0]]+[w[c+1][1]-w[c][1] if w[c][0]==w[c+1][0] else 0,w[d][1]-w[d-1][1] if w[d][0]==w[d-1][0] else 0])
                    at=dict(w[c:d+1]); its=s.K[x['t']]['kind']=='summary' or waits>30 or any(apart(m,at[p])>5 for k in s.same[x['t'],s.no[i][0]] if k!=i for p,m in s.W[k] if p in at and len({v for v,_ in s.W[k]}&set(at))>1)
                if out and out[-1][2] is None and out[-1][3]==its and j: out[-1]=(out[-1][0],d-a0,None,its)
                else: out.append((c-a0,d-a0,None,its))
        return out
    def same_number(s,i,no):
        """the train of that company and number whose way this column of a summary goes, though its times differ a little: an hour on another clock, or a digit misread. The table with all stops is right. One town is enough at the very
        minute: the City of Miami is in North Cairo at 4:22, and all its other stops of the summary are south of where the detailed table begins"""
        x=s.keep[i]; w=s.W[i]; best=None
        for z in {s.root(z) for z in s.numbered.get((x['op'],no),())}:
            a=s.of[z]['at']; d=[]
            for p in dict.fromkeys(p for p,_ in w):
                if p in a: d.append(min(((t-m+720)%1440-720 for q,m in w if q==p for t in a[p]),key=abs))
            if (len(d)>1 and (3*sum(abs(v)<=90 for v in d)>=2*len(d) or 2*sum(abs(v)<=5 for v in d)>=len(d)) or len(d)==1 and abs(d[0])<=5) and (best is None or len(d)>best[0]): c=[k for k,(p,_) in enumerate(w) if p in a]; best=(len(d),z,c[0],c[-1])
        return best and best[1:]
    def leaves(s,z,i,k,back):
        """does train z go on from stop k of column i by another way than the column? back: does it come to it by another way? A summary leaves out the towns on the way: that No. 17 goes on from Aberdeen to Mobridge is no other way to Three Forks"""
        w=s.W[i]; p,t=w[k]; rest={q for q,_ in (w[:k] if back else w[k:])}|{p}; done={q for q,_ in (w[k:] if back else w[:k+1])}
        to=next((q for q,_ in (reversed(w[:k]) if back else w[k+1:]) if q!=p),p); off=lambda q:miles(p,q)+miles(q,to)>1.25*miles(p,to)+15
        return any(q not in rest and q not in done and 0<((t-u) if back else (u-t))%DAY<=300 and off(q) for q,l in s.of[s.root(z)]['at'].items() for u in l)
    def telling(s,i,a,b):
        "the numbers over each other column of the company that has three calls or more of this part of a column at the same minutes"
        if not hasattr(s,'calls_'):
            s.calls_=defaultdict(set); [s.calls_[s.keep[i]['op'],p_,m_%DAY].add(i) for i in s.no if s.no[i] for p_,m_ in s.W[i]]
        return [set(s.no[y]) for y,n in Counter(y for p,m in s.W[i][a:b+1] for y in s.calls_.get((s.keep[i]['op'],p,m%DAY),())).items() if y!=i and n>2]
    def add(s,z,i,a,b):
        z=s.root(z); o=s.of[z]; o['days'].add(s.keep[i]['d'] or 'daily'); [o['halls'][p].update(l) for p,l in (() if s.bus else s.halls(i,a,b).items())]
        for p,m in s.W[i][a:b+1]:
            l=o['at'].setdefault(p,[])
            if m%DAY not in l: l.append(m%DAY); s.at[p,m%DAY].add(z)
        return z
    def new(s,i,a,b,no):
        "the numbers are of the company whose page this is, or of the one whose line it is. Where a table of another company has several over the column nobody knows whose they are: 60-64-1 of the Seaboard goes on from New Orleans to Fort Worth"
        if len(no)>1 and s.K[s.keep[i]['t']]['foreign']: no=()
        z=len(s.of); s.up.append(z); o=s.company(i,a,b) or ''; [s.numbered[o,n].add(z) for n in no]; s.of.append(dict(m=s.keep[i]['m'],tokens={(o,n) for n in no},at={},days=set(),by={o},halls=defaultdict(set),aside=bool(s.keep[i].get('aside')))); return s.add(z,i,a,b)
    def change(s,i,a,b,no):
        """[(first stop, last stop, train or None)] of a part of a column with several numbers that no train explains. No. 3 is in Moncton at 1:05 PM and goes on to Montreal at 1:20; what leaves there at 2:45 for Saint John below "3-13" is No. 13. So where a train of the heading is in the town in which the column
        waits, and leaves it by another way, or comes to it by one, the column has that train up to there, or from there on"""
        w=s.W[i]; o=s.company(i,a,b); best=None
        for k in range(a+1,b):
            if w[k][0]!=w[k+1][0] or w[k+1][1]-w[k][1]<20 or k+1==b: continue
            p,t,u=w[k][0],w[k][1],w[k+1][1]; most=min(90,u-t)
            for n in no:
                for z in {s.root(z) for z in s.numbered.get((o,n),())}:
                    at=s.of[z]['at'].get(p,())
                    for back,first,last,on in ((False,a,k,any((m-t+3)%DAY<=most+3 for m in at)),(True,k+1,b,any((u-m+3)%DAY<=most+3 for m in at))):
                        if not on or not s.leaves(z,i,k+1 if not back else k,back): continue
                        d=[min(apart(m,v) for v in s.of[z]['at'][q]) for q,m in w[first:last+1] if q in s.of[z]['at'] and q!=p]
                        if sum(v>10 for v in d)<=sum(v<=10 for v in d) and (best is None or len(d)>best[0]): best=(len(d),k,z,back)
        if best is None: return [(a,b,None)]
        c,k,z,back=best; its={n for _,n in s.of[z]['tokens']}; say=[] if c else s.telling(i,*((k+1,b) if back else (a,k))); s.changed.append((o,'-'.join(no),w[a][0][0],w[k][0][0],w[b][0][0],sorted(n for _,n in s.of[z]['tokens']),back)); 
        if say and all(not its&l and l&set(no) for l in say): z=None      # No. 119 begins in Kansas City: what comes there before it is No. 116, say other columns
        return [(a,k,None if back else z),(k+1,b,z if back else None)]
    def place(s,i,a0=0,b0=None,keep=True,wait=False):
        """lays a column (or its stops a0 to b0) along the trains, and makes a train of what none of them explains. One number from end to end, or none and all that is known of it is of one train: then the rest is of that train too.
        wait: False comes back, and nothing is done, when only a part is explained and more may be known later"""
        w=s.W[i][a0:] if b0 is None else s.W[i][a0:b0+1]; no=s.no[i]; one=len(no)==1; legs=s.lay(w,no,s.keep[i]['op'],s.firm(i,a0,len(w)) if one else (),() if s.bus else s.runs(i,a0,len(w)),() if s.bus else s.firm(i,a0,len(w),1e9),s.keep[i]['d'] or 'daily' if one and not s.bus and s.K[s.keep[i]['t']]['kind']=='detailed' and not s.K[s.keep[i]['t']]['foreign'] else None,{} if s.bus else s.halls(i,a0,a0+len(w)-1),bool(s.keep[i].get('aside'))); legs=s.change_of(i,s.guests(i,legs,a0),a0) if one and not s.bus else [(*l,False) for l in legs]; out=[]; has=lambda z,n:any(v==n for _,v in s.of[z]['tokens']); towns=lambda a,b:len({p for p,_ in w[a:b+1]}); detailed=s.K[s.keep[i]['t']]['kind']=='detailed'
        if s.keep[i].get('aside') and any(z is not None and s.of[s.root(z)]['tokens'] for _,_,z,_ in legs): legs=[(0,len(w)-1,None,False)]      # in Newark at the minute of the train that it meets, and no part of it
        if not s.bus and len(legs)>1 and not detailed:      # the Southern Pacific has the Pelican leave New York at 6:35, and all others at 6:50: from Chattanooga on it is that train, and so it is before
            def inexact(j):
                a,b,z,_=legs[j]
                if z is not None or towns(a,b)!=2: return False
                return any(any(apart(m,w[c][1])<=30 for m in s.of[s.root(legs[e][2])]['at'].get(w[c][0],())) for e,c in ((j+1,a),(j-1,b)) if 0<=e<len(legs) and legs[e][2] is not None and towns(*legs[e][:2])>1)
            off={j for j in range(len(legs)) if inexact(j)}
            if off: s.inexact.append((i,[(w[legs[j][0]],w[legs[j][1]]) for j in off])); legs=[l for j,l in enumerate(legs) if j not in off]
        if not no and not s.bus and any(z is None for _,_,z,_ in legs) and any(z is not None and towns(a,b)<2 for a,b,z,_ in legs):      # Fox Lake 3:05, Chicago 4:25, 4:35: at 4:33 No. 223 leaves there, and that is all the two have in common
            l=[]
            for j,(a,b,z,g) in enumerate(legs):
                if z is not None and towns(a,b)<2 and (l and l[-1][2] is None or j+1<len(legs) and legs[j+1][2] is None): z=None
                if l and z is None and l[-1][2] is None: l[-1]=(l[-1][0],b,None,l[-1][3])
                else: l.append((a,b,z,g))
            legs=l
        known=[z for _,_,z,_ in legs if z is not None]; mine={s.root(z) for z in known if one and has(z,no[0])}
        if one and not s.bus:      # a train that is only known from the page of another company has no number yet
            for a,b,z,_ in legs:
                if z is not None and not s.of[s.root(z)]['tokens'] and s.company(i,a0+a,a0+b)==s.keep[i]['op']: s.of[s.root(z)]['tokens'].add((s.keep[i]['op'],no[0])); mine.add(s.root(z))
        if one and not mine and not s.bus and not detailed and s.numbered.get((s.keep[i]['op'],no[0])):      # a summary does not make a second train of that number
            z=s.same_number(i,no[0])
            if z is None: no=[]; one=False
            else:
                z,a,b=z; mine={z}; lent=s.lent.get(i,()); L=range(a,b+1); a=next((k for k in L if a0+k+1 not in lent or a0+k not in lent),a); b=next((k for k in reversed(L) if a0+k-1 not in lent or a0+k not in lent),b); legs=s.change_of(i,s.guests(i,[l for l in ((0,a,None),(a,b,z),(b,len(w)-1,None)) if l[0]<l[1]],a0),a0)
        if not no and known:      # Chicago 9 PM to California, without a number: No. 1 to Clovis and No. 1 from Belen
            t=set.intersection(*(s.of[z]['tokens'] for z in known))
            if t and (detailed or len(known)>1 or all(z is not None for _,_,z,_ in legs)): mine=set(known)
        if wait and (one and (any(g for *_,g in legs) or known and any(z is None and towns(a,b)>1 for a,b,z,_ in legs) and any(s.root(z) not in mine for z in known)) or not no and not mine): return False
        if one and len(mine)>1:      # No. 1 of the Great Northern to Spokane and No. 1 of the Spokane, Portland & Seattle from there are two trains
            by=defaultdict(set); [by[o].add(z) for z in mine for o,v in s.of[z]['tokens'] if v==no[0]]; mine=max(by.items(),key=lambda v:(v[0]==s.keep[i]['op'],len(v[1]),str(v[0])))[1]
        if one or mine:
            z0=None
            for z in sorted(mine): z0=z if z0 is None else s.join(z0,z)
            for j,(a,b,z,guest) in enumerate(legs):
                # No. 10 of the Burlington goes on to Chicago from Lincoln, and the column to St. Louis: that is another train, and it has the number only if the table has all stops
                if z is None and not guest and z0 is not None and towns(a,b)>1 and not(0<j<len(legs)-1 and all(v[2] is not None and s.root(v[2])==z0 for v in (legs[j-1],legs[j+1]))) and (j and legs[j-1][2] is not None and s.root(legs[j-1][2])==z0 and s.leaves(z0,i,a0+a,False) or j+1<len(legs) and legs[j+1][2] is not None and s.root(legs[j+1][2])==z0 and s.leaves(z0,i,a0+b,True)):
                    out.append((a0+a,a0+b,s.new(i,a0+a,a0+b,no if detailed else ()))); continue
                # the Florida Sunbeam without its numbers: known as No. 5 of the Southern from Cincinnati, and the New York Central brings it there from Detroit
                if z is None and not one and z0 is not None and not s.bus and j in (0,len(legs)-1) and towns(a,b)>1 and s.of[z0]['tokens'] and s.company(i,a0+a,a0+b) not in {o for o,_ in s.of[z0]['tokens']}:
                    out.append((a0+a,a0+b,s.new(i,a0+a,a0+b,()))); continue
                same=lambda v:not v[3] and (v[2] is None or s.root(v[2])==z0)
                if guest and not(detailed and 0<j<len(legs)-1 and same(legs[j-1]) and same(legs[j+1])):      # between two parts of one train of its own page it is that train, though another company has the line there
                    if towns(a,b)>1: out.append((a0+a,a0+b,s.new(i,a0+a,a0+b,())))
                elif z is None or guest or s.root(z)==z0:
                    if z0 is None:
                        if towns(a,b)<2 and len(legs)>1: continue
                        z0=s.new(i,a0+a,a0+b,no)
                    else: s.add(z0,i,a0+a,a0+b)
                    if out and out[-1][2]==z0: out[-1]=(out[-1][0],a0+b,z0)
                    else: out.append((a0+a,a0+b,z0))
                else: out.append((a0+a,a0+b,s.add(z,i,a0+a,a0+b)))
        else:
            if len(no)>1 and not s.bus: legs=[(x-a0,y-a0,v if z is None else z,False) for a,b,v,_ in legs for x,y,z in (s.change(i,a0+a,a0+b,no) if towns(a,b)>2 and (v is None or not any(has(v,n) for n in no)) else [(a0+a,a0+b,v)])]
            # a number that no train of the column has belongs to a part without a train, between two trains that are known: one each, or all of them to the only part there is (23-27: one train with two numbers)
            seat=[next((n for n in no if z is not None and has(z,n)),None) for _,_,z,_ in legs]; given=[[]]*len(legs); k=0
            while k<len(legs):
                bare=lambda j:legs[j][2] is None or detailed and not s.bus and not s.of[s.root(legs[j][2])]['tokens']      # or only known from an overview, which has no number for it
                if not bare(k) or towns(*legs[k][:2])<2: k+=1; continue
                e=k; gap=[]
                while e<len(legs) and seat[e] is None:
                    if bare(e) and towns(*legs[e][:2])>1: gap.append(e)
                    e+=1
                before=next((no.index(v) for v in reversed(seat[:k]) if v),-1); after=next((no.index(v) for v in seat[e:] if v),len(no)); free=[n for n in no[before+1:after] if n not in seat]
                # 26-2 from Carlsbad to Clovis is No. 26: No. 2 passes Clovis an hour after it has come. No. 15 ends in Klamath Falls where 15-245 begins: that is the same train, which goes on
                goes=lambda z,p,t:all(any(0<(u-t)*v%DAY<=360 for r,l in s.of[z]['at'].items() if r!=p for u in l) for v in (1,-1))
                meets=lambda n,c,back:any(5<=((w[c][1]-t) if back else (t-w[c][1]))%DAY<=180 and goes(s.root(z),w[c][0],t) for z in s.numbered.get((s.keep[i]['op'],n),()) for t in s.of[s.root(z)]['at'].get(w[c][0],()))
                if len(gap)==1: given[gap[0]]=[n for n in free if not(len(free)>1 and not s.bus and (n==no[-1] and gap[0]==len(legs)-1 and meets(n,len(w)-1,False) or n==no[0] and gap[0]==0 and meets(n,0,True)))] or free
                elif len(free)==len(gap):
                    for g,n in zip(gap,free): given[g]=[n]
                elif len(free)==1 and detailed and not s.bus and gap==list(range(gap[0],gap[-1]+1)) and not any(legs[g][3] for g in gap) and all((s.keep[i]['op'],seat[o]) in s.of[s.root(legs[o][2])]['tokens'] for o in (k-1,e) if 0<=o<len(legs) and seat[o]) and all(s.home(i,a0+legs[g][0],a0+legs[g][1]) for g in gap):      # one number for them all, on the company's own way: 21-11 is No. 21 beyond Alexandria, too, though another page has only its way to there
                    for g in gap: given[g]=free
                k=max(e,k+1)
            whole={}
            # but it is still the train before it, or already the one after it, where other columns at these minutes have that one's number and not the free one: 116-119-11 of the Missouri Pacific is No. 116 to Kansas City, for so says 116-20 on another page
            for j,g in enumerate(given):
                if s.bus or len(g)!=1 or legs[j][2] is not None: continue
                say=s.telling(i,a0+legs[j][0],a0+legs[j][1])
                for o,v in ((j-1,j-1),(j+1,j+1)):
                    if say and 0<=o<len(legs) and seat[v] and seat[v]!=g[0] and all(seat[v] in l and g[0] not in l for l in say): whole[j]=s.root(legs[o][2]); given[j+1:j+2]=[g] if o<j<len(legs)-1 and len(given[j+1])==1 and legs[j+1][2] is None else given[j+1:j+2]; break
            # the first number is that of the train the column begins with, the last one that of its last: 509-514-513-509 is No. 509 from Kansas City, though only its way from Wichita is known
            if no and len(legs)>1:
                for j,o,n,back in ((0,1,no[0],True),(len(legs)-1,len(legs)-2,no[-1] if str(s.keep[i]['no']).split('-')[-1]!=no[0] else no[0],False)):
                    a,b,z,_=legs[j]; y=legs[o][2]
                    if z is None and y is not None and not given[j] and towns(a,b)>1 and (s.company(i,a0+a,a0+b),n) in s.of[s.root(y)]['tokens'] and not s.leaves(y,i,a0+(b if back else a),back): whole[j]=s.root(y)
            for j,((a,b,z,_),n) in enumerate(zip(legs,given)):
                z=whole.get(j,z)
                if z is None:
                    if towns(a,b)<2: continue
                    z=s.new(i,a0+a,a0+b,n)
                else:
                    s.add(z,i,a0+a,a0+b); r=s.root(z)
                    if n and detailed and not s.bus and not s.of[r]['tokens']: o=s.company(i,a0+a,a0+b) or ''; s.of[r]['tokens']|={(o,v) for v in n}; [s.numbered[o,v].add(r) for v in n]
                out.append((a0+a,a0+b,z))
        if keep: s.legs[i]=out
        return True

FORKS=defaultdict(list)      # railroad -> [(the towns of its one line to a junction, those of the other)]
for l in open(Path(__file__).with_name('forks.txt'),encoding='utf8'):
    if '=' in l and l[0]!='#': o,r=re.split(' =+ ',l.strip()); o,_,by=o.partition(' ['); FORKS[o].append((*({tuple(t.rsplit(', ',1)) for t in w.split('; ')} for w in r.split(' | ')),tuple(by[:-1].rsplit(', ',1)) if by else None,' == ' in l))      # [town]: only in a column that has this one too
def two_lines(keep):
    "A column with the towns of both lines to a junction (forks.txt) is two: that of the train, with more of them, and one from the junction to the other terminal, or from there"
    town=lambda c:c[1][:2] if isinstance(c[1],tuple) else c[1]; own=max(x['i'] for x in keep); n=0
    for x in list(keep):
        for *sides,by,first in FORKS.get(x['op'],()) if x['m']=='train' else ():
            q=x['q']; on=[[k for k,c in enumerate(q) if town(c) in w] for w in sides]
            if not all(on) or by and by not in [town(c) for c in q]: continue
            if first: on.reverse()      # == in forks.txt: the train always has the first of the two
            else: on.sort(key=len)
            off=set(on[0]); lo,hi=min(on[0]+on[1]),max(on[0]+on[1]); at=hi+1 if len(q)-1-hi>lo else lo-1      # the junction: on the side where the train has more of its way
            if at<0: continue
            way=sorted(off|{at}); own+=1; n+=1; keep.append({**x,'i':own,'q':[list(q[i]) for i in way]})
            if first and at in range(len(q)) and 0<=(k:=at+(1 if at>lo else -1))<len(q) and k not in off and town(q[k])==town(q[at]): off.add(at)      # when the other train comes to the junction is not when this one does
            x['q']=[c for i,c in enumerate(q) if i not in off]
    print('columns with two lines to one junction',n)
def forked(keep):
    """Two ways under one number, printed one below the other: from Jersey City Terminal at 12:12 by Bayonne, and from Jackson Avenue at 11:56 by Newark, to Elizabethport at 12:30. Where a column goes back in time, in a state with one clock, the lines on both sides that it cannot reach in turn are
    the two ways, and those that both can reach are the road they share. The one that has the city, or else the first, stays in the column; the other becomes one of its own, with the town where they meet"""
    town=lambda c:c[1][:2] if isinstance(c[1],tuple) else c[1]; f=lambda l:', '.join(f'{town(c)[0]} {c[0]%DAY//60}:{c[0]%60:02d}' for c in l); own=max(x['i'] for x in keep); show=[]
    fit=lambda c,d:c[0]<d[0] and (not c[1][2] or not d[1][2] or miles(('',*c[1][2]),('',*d[1][2]))<=1.2*(d[0]-c[0]))
    for x in list(keep):
        q=x['q']
        if x['m']!='train' or x['hung'] or not all(isinstance(c[1],tuple) for c in q): continue
        back=[k for k in range(1,len(q)) if q[k][0]<q[k-1][0]]
        if len(back)!=1 or not 5<=q[(k:=back[0])-1][0]-q[k][0]<50 or q[k][1][1]!=q[k-1][1][1] or q[k][1][1] not in ONE: continue
        a=next((i for i in range(k) if not fit(q[i],q[k])),k); z=next((i for i in range(k,len(q)) if fit(q[k-1],q[i])),len(q)); ways=[q[a:k],q[k:z]]; names=[{town(c) for c in w} for w in ways]
        if not a and z==len(q) or names[0]==names[1] or a and z<len(q) and min(map(len,names))<2: continue
        if any(t[0] in CITIES for t in names[1]) and not any(t[0] in CITIES for t in names[0]): ways.reverse()
        way=q[:a][-1:]+ways[1]+q[z:][:1]
        if len({town(c) for c in way})<2: continue
        x['q']=q[:a]+ways[0]+q[z:]; own+=1; keep.append({**x,'i':own,'q':[list(c) for c in way]}); show.append(f"{x['op'][:12]} {x['no']}: {f(way)} beside {f(ways[0])}")
    print('two ways in one column',len(show),show); two_lines(keep)
ONE=set('ME NH VT MA RI CT NY NJ PA DE MD DC VA NC'.split()); CITIES={'New York','Philadelphia'}      # one clock for the whole state; and where the main line goes to
def beside(keep):
    """Towns of which a table gives one or the other to set out from: "lve. St. Louis 5:30, lve. Memphis 9:15, lve. Little Rock 1:50". No train runs from St. Louis by Memphis; one from each of them comes to Little Rock. So too where a train is said to arrive.
    The one in between is taken out where another column has a train that goes past it with stops of its own, it is far off the way, another train sets out there or comes without the first, and no table has a town between those two. A column that has only the two is none"""
    town=lambda c:c[1][:2] if isinstance(c[1],tuple) else c[1]; f=lambda c:f'{town(c)[0]} {c[0]%DAY//60}:{c[0]%60:02d}'; T=[x for x in keep if x['m']=='train' and not x['hung'] and len(x['q'])>1]; at=defaultdict(list); out=[]; gone=set(); show=[]
    far=lambda *p:3959*math.hypot(math.radians(p[0][0]-p[1][0]),math.radians(p[0][1]-p[1][1])*math.cos(math.radians(p[0][0]+p[1][0])/2)); near=lambda c,d:[v for u in range(-d,d+1) for v in at.get((town(c),(c[0]+u)%DAY),())]
    for x in T:
        for k,c in enumerate(x['q']): at[town(c),c[0]%DAY].append((x,k))
    def goes(a,b,late,x,m=None):      # the columns from a to b, or back, with another town in between, and not m
        A={id(y):k for y,k in near(a,5)}; return [y for y,j in near(b,late) if y is not x and id(y) in A and abs(A[id(y)]-j)>1 and (l:={town(c) for c in y['q'][min(A[id(y)],j)+1:max(A[id(y)],j)]}-{town(a),town(b)}) and (not m or town(m) not in l)]
    for x in T:
        for e in(1,-1):
            q=x['q'][::e]; mark=2 if e>0 else 1
            for k,m in enumerate(q[1:],1):
                a=q[k-1]
                if m[2]&3!=mark or k>1 and a[2]&3!=mark or town(a)==town(m) or not all(isinstance(c[1],tuple) and c[1][2] for c in(a,m)): continue
                own=[(y['q'][::e],len(y['q'])-1-j if e<0 else j) for y,j in near(m,3) if y is not x]
                first=any(not j for _,j in own)
                def past(b):
                    d=[far(p[1][2],r[1][2]) for p,r in((a,m),(m,b),(a,b))]; more=d[0]+d[1]
                    return more-d[2]>=50 and more>=(1.15 if first else 1.2)*d[2] and (first or any(town(b) in(l:={town(c) for c in y}) and town(a) not in l for y,_ in own)) and goes(a,b,75,x,m)
                real=lambda c:isinstance(c[1],tuple) and c[1][2] and town(c)!=town(m)
                if k<len(q)-1:
                    if real(q[k+1]) and (l:=past(q[k+1])) and not goes(a,m,5,x): out.append((x,m)); show.append(f"{x['op'][:12]} {x['no']} {f(a)}, {f(m)}, {f(q[k+1])}: {l[0]['no']}")
                elif k==1 and any(town(a) not in {town(c) for c in y[:j]} and any(real(c) and past(c) for c in y[j+1:]) for y,j in own) and not goes(a,m,5,x): gone.add(id(x)); show.append(f"{x['op'][:12]} {x['no']} {f(a)}, {f(m)}")
    for x,m in out: x['q']=[c for c in x['q'] if c is not m]
    keep[:]=[x for x in keep if id(x) not in gone]; print('towns to set out from, or to arrive at, one or the other',len(show),show)
def fetched(keep):
    """The first town of a column can be where another train sets out that brings the passengers: Tacoma 5:20, Seattle 8:30 under No. 6 of the Great Northern is No. 401, which is in Seattle at 6:45, and the full table begins No. 6 there. So too at the end.
    What lies beyond is taken out where another column of the number begins with the town of the change, and a train with another number is at the next town at the minute and takes much less time, unless some table has the number at a town between the two"""
    town=lambda c:c[1][:2] if isinstance(c[1],tuple) else c[1]; f=lambda c:f'{town(c)[0]} {c[0]%DAY//60}:{c[0]%60:02d}'; at=defaultdict(list); ends=defaultdict(list); cut=[]; show=[]
    same=lambda x,y:x['op']==y['op'] or x['tn'] and x['tn']==y['tn']      # the Missouri Pacific prints the Sunshine Special beyond its own rails
    I=[(x,set(n)) for x in keep if x['m']=='train' and not x['hung'] and len(x['q'])>1 and (n:=numbers(x['no']))]
    for x,n in I:
        for k,c in enumerate(x['q']): at[town(c),c[0]%DAY].append((x,n,k))
        for e in (0,-1): ends[e,town(x['q'][e])].append((n,x['q'][e][0],x))
    for x,n in I:
        q=x['q']
        for e in (0,-1) if len(n)==1 else ():
            for k in range(1,len(q)-1)[::1 if e else -1]:      # k: the town of the change
                a,b=q[k+1 if e else k-1],q[k]; hop=abs(b[0]-a[0])
                if town(a)==town(b) or not any(m==n and same(x,y) and apart(t,b[0])<=5 for m,t,y in ends[e,town(b)]): continue
                its=[(abs(c[0]-y['q'][j][0]),y['no']) for y,m,j in at[town(a),a[0]%DAY] if not m&n for c in (y['q'][:j] if e else y['q'][j+1:]) if town(c)==town(b)]
                between=any(m==n and same(x,y) and any(town(c)!=town(b) and 0<abs(c[0]-y['q'][j][0])<hop for c in (y['q'][j+1:] if e else y['q'][:j])) for near in range(-5,6) for y,m,j in at[town(b),(b[0]+near)%DAY])      # a full table has it on the way there
                if its and hop>=45+min(its)[0] and not between: cut.append((x,e,q[:k+1] if e else q[k:])); show.append(f"{x['op'][:12]} {x['no']} without {f(a)} ({f(b)}) and {len(q)-k-2 if e else k-1} more: {min(its)[1]}"); break
    for x,e,q in cut:
        left=[c for c in x['q'] if any(c is o for o in q)]
        if len(left)>1: x['q']=left      # cut at both ends, nothing of the train would be left: then the second end stays
        else: print('not cut at its other end as well',x['op'],x['no'],[f(c) for c in x['q']])
    print('a town that belongs to the train before or after',len(show),show)
def look(keep,page):
    """Finds the kinds of the tables and the trains and buses that the columns ride in -> dict(kinds {t: ...}, train, bus: Trains, home {stop: (column, place in it)})"""
    W=ways(keep); tab=defaultdict(list); [tab[x['t']].append(i) for i,x in enumerate(keep)]; rows=Rows(W,tab); K=kinds(keep,W,tab,rows,page)
    out=dict(kinds=K,home={id(c):(i,k) for i,x in enumerate(keep) for k,c in enumerate(c for c in x['q'] if isinstance(c[1],tuple) and c[1][2])},keep=[x['q'][:] for x in keep])      # keep: the stops themselves, so that no other takes the place of one in memory
    for m,near in(('train',3),('bus',1)): out[m]=Trains(keep,W,tab,K,rows,m,near)
    print('kinds of tables',sorted(Counter((keep[tab[t][0]]['m'],k['kind']+(' of another company' if k['foreign'] else '')) for t,k in K.items()).items())); return out
def legs(seen,x):
    "[(first stop, last stop, train)] of a trip as it is now: stops may have been left out since, and a column cut in two"
    at=[(k,*seen['home'][id(c)]) for k,c in enumerate(x['q']) if id(c) in seen['home']]; i=max(Counter(i for _,i,_ in at).items(),key=lambda v:v[1],default=(None,0))[0]; out=[]
    for a,b,z in seen[x['m']].legs.get(i,()) if x['m'] in('train','bus') else ():
        v=[k for k,j,p in at if j==i and a<=p<=b]
        if len(v)>1: out.append((v[0],v[-1],z))
    return out
def number(seen,keep):
    "writes over the columns the numbers that follow from the other tables, where none is printed"
    st=Counter()
    for x in keep:
        if x['m'] not in('train','bus') or numbers(x['no']) or x['hung'] or x.get('aside') or not (l:=legs(seen,x)): continue
        T=[seen[x['m']].of[z]['tokens'] for *_,z in l]; has=Counter(no for t in T for no in {no for _,no in t}); n=[min(t,key=lambda v:(v[0]!=x['op'],-has[v[1]],v))[1] if t else None for t in T]      # the number that it has the whole way: the Vacationer is 74 beyond Washington as well, where the cars of No. 22 are in the same train
        if all(n): x['no']='-'.join(dict.fromkeys(n)); st[x['m'],'from another table']+=1
        else: st[x['m'],'without']+=1
    print('numbers',sorted(st.items()),'trains and buses',{m:len(seen[m].of) for m in('train','bus')})
def pack(seen,order,keep,page):
    """for join_runs.mjs: order is the columns as network.json has them. legs: for each column [first line, last line, train, ...], of: the companies and numbers of each train, the one that most columns have alone first, parts: the trains that stand above each other in one printed column,
    each with a number of its own: No. 49 to Buffalo and No. 41 from there. For doubts.mjs: open, the pairs of numbers that nobody has explained, with the pages of both"""
    base={'train':0,'bus':len(seen['train'].of)}; by=defaultdict(list)
    for k,i in enumerate(order):
        if (x:=keep[i])['m']=='train' and x.get('col') and not x['hung']: by[x['t'],x['col']].append(k)
    votes=Counter(); prints=defaultdict(Counter)
    for m in base:
        for i,l in seen[m].legs.items():
            nos=list(seen[m].no[i])
            for a,b,z in l:
                for n in nos: votes[m,z,n]+=1/len(nos)      # a column with this number alone says more than 1-3-11
                prints[m,z][keep[i]['op'],nos[0] if len(nos)==1 else '']+=b-a+1
    def names(m,z,has):
        "the companies and numbers of a train. One that has only those of others, which print none of it, is that of the company that does"
        l=prints[m,z]; own=[(c,v) for v,c in l.items() if v[1] and c>5]; first=[max(own)[1]] if own and not {o for o,_ in has}&{o for o,_ in l} else []
        return [list(v) for v in first+sorted(has,key=lambda v:(-votes[m,z,v[1]],v))]
    L=seen['train'].open; pairs={(o,*sorted((n,m))):(o,n,m,*([[page(t),v] for t,v in l] for l in w)) for o,n,m,*w in L}
    return dict(open=[pairs[k] for k in sorted(pairs)],parts=[l for l in by.values() if len(l)>1],legs=[[v for a,b,z in legs(seen,keep[i]) for v in (a,b,z+base[keep[i]['m']])] for i in order],of=[names(m,z,t['tokens']) for m in base for z,t in enumerate(seen[m].of)])

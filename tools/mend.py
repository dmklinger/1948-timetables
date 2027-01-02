"""A single time read wrongly makes everything after it a day late: 18:17, 11:11(?), 8:04 looks like a train that took two nights.
When the stops on either side fit a normal speed without it, the misread stop goes and the rest moves back to its own day."""
import re,math
from collections import Counter,defaultdict,deque
from functools import lru_cache
def halves(k,q):
    """'North Cairo' is not a misread 'North Harbor': the word they share says nothing about the rest"""
    from rapidfuzz import fuzz
    m=re.match('north|south|east|west|fort|mount|port|saint',k); n=len(m[0]) if m else 0
    return bool(m) and q.startswith(m[0]) and min(len(k),len(q))-n>3 and fuzz.ratio(k[n:],q[n:])<70
def strain(q,miles):
    """The hops of a trip that no vehicle can make in the time: (stop, next stop). A correction must not leave a trip with more of them than it had."""
    v=[c for c in q if isinstance(c[1],tuple) and c[1][2]]
    return [(a,b) for a,b in zip(v,v[1:]) if miles(a[1][2],b[1][2])>20+75*max(0,b[0]-a[0])/60]
def lone(q,a,b,miles,extra=0):
    """The one stop to doubt when a hop (a, b) is impossible: the train is at a, and at the stop after b, in good time, or before a and at b. None when the two halves do not belong together."""
    v=[c for c in q if isinstance(c[1],tuple) and c[1][2]]; i=next(k for k,c in enumerate(v) if c is a); j=next(k for k,c in enumerate(v) if c is b)
    ok=lambda x,y:y[0]>=x[0]-extra and miles(x[1][2],y[1][2])<=20+75*max(0,y[0]-x[0]+extra)/60
    after=next((c for c in v[j+1:] if c[1][:2]!=b[1][:2]),None); before=next((c for c in reversed(v[:i]) if c[1][:2]!=a[1][:2]),None)
    return b if after and ok(a,after) else a if before and ok(before,b) else None
def mend(keep,miles):
    st=Counter()
    for x in keep:
        q=x['q']; lo,hi,far=(18,75,250) if x['m']=='train' else (16,48,90)
        if len(q)<4 or x['m'] not in('train','bus'): continue
        at=lambda c:c[1][2] if isinstance(c[1],tuple) else None
        i=0; hit=False
        while i<len(q)-1:
            a=q[i]
            if at(a):
                for j in range(i+1,min(i+5,len(q))):
                    b=q[j]
                    if not at(b): continue
                    d=miles(at(a),at(b)); now=b[0]-a[0]; fit=now%1440
                    if j==i+1 and (d<25 and now<=240 or d>=25 and now<=60*d/6+60): break      # nothing odd here
                    if now-fit<1440 or fit==0 or d>far or not(lo<=d/(fit/60)<=hi if d>=15 else fit<=60): continue
                    if j>i+1 and not any(c[2]&8 for c in q[i+1:j]) and x['cf']=='high': break
                    new=[]; last=a[0]
                    for c in q[i+1:j]:      # a stop between them may stay when its time falls in the gap
                        t=a[0]+(c[0]-a[0])%1440
                        if last<=t<=a[0]+fit: new.append([t,*c[1:]]); last=t
                        else: st['stops dropped']+=1
                    for c in q[j:]: c[0]-=now-fit
                    q[i+1:j]=new; i+=len(new); hit=True; break
            i+=1
        st['trips']+=hit
    print('days put right',dict(st))
def home(keep,key,miles):
    """A town put in the wrong state (Portland, Ohio on the Southern Pacific): the same company calls at its namesake far more often, and the trip runs just as well, or better, through that one.
    Several at once: Charleston, Florence and Richmond in Tennessee are not far apart, and a train would crawl from one to the next; in South Carolina and Virginia it has the speed of a train."""
    by=defaultdict(lambda:defaultdict(Counter)); st=Counter(); all_=defaultdict(lambda:defaultdict(Counter))
    for x in keep:
        for p in {c[1] for c in x['q'] if isinstance(c[1],tuple) and c[1][2]}: by[x['m'],x['op']][key(p[0])][p]+=1; all_[x['m']][key(p[0])][p]+=1
    swap=defaultdict(dict); hint=defaultdict(dict)      # hint: more of the company's, and ten times more of all companies'; that counts only for several towns at once
    for o,D in by.items():
        for k,C in D.items():
            if len(C)<2: continue
            best=max(C,key=C.get); size=lambda p,C=C:sum(n for q,n in C.items() if miles(p[2],q[2])<15); n=size(best); M=all_[o[0]][k]
            for p in C:
                if miles(p[2],best[2])<=90: continue
                if n>=5*size(p): swap[o][p]=best
                elif n>size(p) and size(best,M)>=10*size(p,M): hint[o][p]=best
    show=Counter()
    for x in keep:
        o=(x['m'],x['op']); W=swap[o]; H={**hint[o],**W}
        if not H: continue
        q=x['q']; at=[i for i,c in enumerate(q) if isinstance(c[1],tuple) and c[1][2]]
        if not any(q[i][1] in H for i in at): continue
        way=lambda P:sum(miles(a[2],b[2]) for a,b in zip(P,P[1:]))
        old=[q[i][1] for i in at]; top=1.5 if x['m']=='train' else 1.1      # miles a minute
        # each hop must be possible in its time, and the whole must not become a detour
        fast=lambda P:sum(miles(a[2],b[2])>15+top*max(0,q[j][0]-q[i][0]) for a,b,i,j in zip(P,P[1:],at,at[1:]))
        took=(q[at[-1]][0]-q[at[0]][0])/60; crept=lambda P:sum(a!=b for a,b in zip(old,P))>1 and took>0 and way(old)/took<30 and 30<=way(P)/took<=(70 if x['m']=='train' else 50); right=lambda P:P!=old and fast(P)<=fast(old)
        for new in ([W.get(p,p) for p in old],[H.get(p,p) for p in old]):
            if not right(new) or not(way(new)<=1.15*way(old)+10 and all(a==b or a in W for a,b in zip(old,new)) or way(new)<way(old) and sum(a!=b for a,b in zip(old,new))>1 or crept(new)): continue
            for i,p in zip(at,new):
                if q[i][1]!=p: show[q[i][1][:2],p[1]]+=1; q[i][1]=p; q[i][2]&=~32; st['calls']+=1
            st['trips']+=1; break
    print('moved to the state the company serves',dict(st),show.most_common(25))
def settle(A,G,N,key,miles,BIG):
    """What runs one way only was mostly misread: a town in a state the company never sees, or a garbled spelling that became a town of its own (Canden, Auror).
    Such trips, and stops that were not found at all, are placed anew among the towns the same company serves; the clock decides."""
    from collections import defaultdict
    from rapidfuzz import process,fuzz
    X=[(t['mode'],t['operator'] or '',r[3]) for t,_,T in A for r in T if t['mode'] in('train','bus')]
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; k2=lambda p:(key(p[0]),p[1])
    pairs=defaultdict(int); served=defaultdict(dict); names=defaultdict(Counter); share=defaultdict(Counter); P=[]
    for m,o,q in X:
        p=list(dict.fromkeys(k2(c[1]) for c in q if isinstance(c[1],tuple))); P.append(p)
        for i,a in enumerate(p):
            for b in p[i+1:]: pairs[m,a,b]+=1
        for t in {c[1] for c in q if loc(c)}: names[m,o,k2(t)][t]+=1; share[m,o][t[1]]+=1
    for (m,o,k),C in names.items(): served[m,o][k]=(sum(C.values()),max(C,key=C.get))
    # a stop counts as real for a company when trips call there both ways
    st=Counter(); learnt=defaultdict(Counter); show=[]; byk={}; memo={}
    for mo,D in served.items():
        b=byk[mo]=defaultdict(list)
        for (k,s),(n,t) in D.items(): b[k].append((n,t))
    big_=[k for k in BIG if len(k)>5]
    def place(k):
        g=G.get(BIG[k][1],{}).get(k); return (BIG[k][0],BIG[k][1],g[0][:2]) if g else None
    def options(mo,name,own):
        """[(cost, place)] for a printed name"""
        z=memo.get((mo,name,own))
        if z is not None: return z
        k=key(name); D=byk[mo]; S=share[mo]; tot=sum(S.values()); mine=served[mo].get((k,own[1]),(0,))[0] if own else 0; out={}
        def add(t,c):
            c+=.7*('historical' in t[0])
            if t not in out or out[t]>c: out[t]=c
        for n,t in D.get(k,()):
            if t!=own: add(t,.25+(.5 if n<3*max(1,mine) else 0))
        for s,n in S.items():
            if n>=.015*tot and (k,s) not in served[mo] and G.get(s,{}).get(k): g=G[s][k][0]; add((N.get((k,s),name),s,g[:2]),.7 if n>=.04*tot else .9)
        if len(k)>=5:
            for q,r,_ in process.extract(k,list(D),scorer=fuzz.ratio,score_cutoff=76 if len(k)>6 else 80,limit=5):
                if q==k or halves(k,q): continue
                for n,t in D[q]:
                    if n>=3*max(1,mine) and n>=3: add(t,.35+(100-r)/30)
            for q in D:
                if q!=k and len(q)>len(k) and q.startswith(k) and len(q)-len(k)<=5 or q!=k and len(k)-len(q)<=3 and len(q)>=6 and (k.endswith(q) and not re.match('no|so|n|s|e|w|old|new',k) or k.startswith(q)):
                    for n,t in D[q]:
                        if n>=5*max(1,mine) and n>=5: add(t,.8)
        # a big city, even where every reading in the table is garbled the same way
        bare=re.sub(r'^(?:\W|\d|arr?\b|lv\w?\b|leave\b|l\.? ?ve\b)+','',name,flags=re.I); kb=key(bare)
        for q,r,_ in process.extract(kb,big_,scorer=fuzz.ratio,score_cutoff=80,limit=3) if len(kb)>5 else ():
            t=place(q)
            if t and k2(t)!=(own and k2(own)): add(t,.5+(100-r)/30)
        if kb!=k:
            for n,t in D.get(kb,()):
                if t!=own: add(t,.3)
        if own:      # a city everyone knows is not a hamlet of the same name
            pop=lambda k_,s:max((g[2] for g in G.get(s,{}).get(k_,())),default=0); big=k in BIG and BIG[k][1]==own[1]; w=pop(k,own[1])
            for t in list(out):
                kt=key(t[0])
                if big and (kt,t[1]) not in served[mo]: del out[t]
                elif big: out[t]+=2
                elif pop(kt,t[1])*4<w: out[t]+=1.2
        elif kb in BIG:      # printed as a big city: only that one, unless the clock insists
            for t in list(out):
                if (key(t[0]),t[1])!=(key(BIG[kb][0]),BIG[kb][1]): out[t]+=1.1
        z=memo[mo,name,own]=[(c,t) for t,c in sorted(out.items(),key=lambda a:a[1])[:6]]; return z
    for (m,o,q),p in zip(X,P):
        mo=(m,o); S=share[mo]; tot=sum(S.values())
        oneway=len(p)>1 and not any(pairs[m,b,a] for i,a in enumerate(p) for b in p[i+1:]); foreign=tot>=150 and any(loc(c) and S[c[1][1]]<.015*tot for c in q)
        if not oneway and not foreign: continue
        st['looked at']+=1; top=1.35 if m=='train' else .95
        def hop(a,b,dt):
            d=miles(a[2],b[2]); w=d/250
            if d>6+top*max(0,dt): w+=2+min(2,d/200)
            elif dt>40 and d<dt/60*7: w+=.5
            if a!=b and d<.3: w+=1
            return w
        L=[]
        for c in q:
            own=c[1] if isinstance(c[1],tuple) else None; name=own[0] if own else c[1]; n=served[mo].get(k2(own),(0,))[0] if own and own[2] else 0
            far=own and own[2] and tot>=150 and S[own[1]]<.015*tot
            L.append([(1.4 if not(own and own[2]) else .9*bool(far)+(.45 if oneway and n<=max(12,.01*tot) else 0),own if own and own[2] else None)]+([] if n>40 and not far and not oneway else options(mo,name,own if own and own[2] else None)))
        def best(L):
            S_={(None,None):(0.,())}      # (last placed, its minute) -> cost, choices
            for c,O in zip(q,L):
                new={}
                for (a,ta),(w,h) in S_.items():
                    for z,t in O:
                        v=w+z+(hop(a,t,c[0]-ta) if t and a else 0); kk=(t,c[0]) if t else (a,ta)
                        if kk not in new or new[kk][0]>v: new[kk]=(v,h+(t,))
                S_=dict(sorted(new.items(),key=lambda a:a[1][0])[:40])
            return min(S_.values(),key=lambda a:a[0])
        w0,_=best([o_[:1] for o_ in L]); w1,h=best(L)
        if w1>w0-.3: continue
        ch=[(c,t) for c,t in zip(q,h) if t and t!=c[1]]
        if len({t for t in h if t})<2 or not ch: continue
        if w1>w0-.62 and any(loc(c) for c,_ in ch): continue      # a town that was found needs stronger evidence than one that was not
        show.append((m,o[:18],[(c[1][:2] if isinstance(c[1],tuple) else c[1],t[:2],c[0]) for c,t in ch],[c[1][:2] if isinstance(c[1],tuple) else c[1] for c in q][:5],round(w0-w1,2)))
        for c,t in ch:
            if not loc(c): learnt[m,o,c[1]][t]+=1
        for c,t in ch: c[1]=t; c[2]&=~32; st['stops']+=1
        st['trips']+=1
    # the same garbled name elsewhere in the same company's tables is the same town, if the clock allows
    for m,o,q in X:
        for i,c in enumerate(q):
            if loc(c) or (m,o,c[1]) not in learnt: continue
            C=learnt[m,o,c[1]]; t,n=C.most_common(1)[0]
            if n<.8*sum(C.values()): continue
            near=[next((d for d in reversed(q[:i]) if loc(d)),None),next((d for d in q[i+1:] if loc(d)),None)]
            if any(near) and all(d is None or miles(d[1][2],t[2])<=10+(1.35 if m=='train' else .95)*abs(d[0]-c[0]) for d in near): c[1]=t; c[2]&=~32; st['same name elsewhere']+=1
    print('settled',dict(st)); return show
CHI=('Chicago','IL'); DOWNTOWN=[(re.compile(r'(?i)^\W*van\W*buren'),'Van Buren Street'),(re.compile(r'(?i)^\W*randolph'),'Randolph Street Station'),(re.compile(r'(?i)^\W*roosevelt\W*r'),'Roosevelt Road')]
SOUTH={'hydepark':'Hyde Park','woodlawn':'Woodlawn','kensington':'Kensington','englewood':'Englewood'}      # neighborhoods of Chicago where trains stop
SAME=[(re.compile(r'(?i)^\W*(new york city|manhattan)\W*$'),('New York','NY')),(re.compile(r'(?i)^\W*phila\W*$'),('Philadelphia','PA')),(re.compile(r'(?i)^\W*(pennsylvania|penna?\.?) station\W*$|^\W*new york\W*\(penn'),('New York','NY')),(re.compile(r'(?i)^\W*la ?salle st\w*\.? sta'),CHI)]
def cities(A,G,N,key,miles,BIG):
    """Names still without a town. A repeat of the town beside it (the clock is set back there: 'Louisvhle, Ry.(Cl)k'), a town on the way whose time only
    looks wrong because of a time zone, and the downtown stations of Chicago. Spelling, distance and the towns before and after must agree."""
    from collections import defaultdict
    from rapidfuzz import process,fuzz
    st=Counter(); show=[]; ends=[]; served=defaultdict(dict); loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; spot=lambda n,s:(n,s,tuple(G[s][key(n)][0][:2])); chi=spot(*CHI)
    X=[(t['mode'],t['operator'] or '',r[3]) for t,_,T in A for r in T if t['mode'] in('train','bus')]
    for m,o,q in X:
        for c in q:
            if loc(c): served[m,o].setdefault(key(c[1][0]),{})[c[1]]=1
    def bare(n): return key(re.split(r'[,(]',re.sub(r'(?i)^(?:\W|\d|arr?\b|lv\w?\b|leave\b)+','',n))[0])
    for m,o,q in X:
        for c in q:      # another name of the city itself
            n=c[1][0] if isinstance(c[1],tuple) else c[1]
            for r,p in SAME:
                if r.search(n) and (not isinstance(c[1],tuple) or c[1][1]==p[1] or 'penn' in n.lower()): c[1]=spot(*p); st['another name']+=1
        near=[c for c in q if loc(c) and miles(c[1][2],chi[2])<45]
        if len(near)>1:
            hit=[]; half=lambda x:abs((x+360)%720-360)      # minutes apart, whichever half of the day
            for c in q:
                n=c[1][0] if isinstance(c[1],tuple) else c[1]; k=key(re.sub(r'(?i)\W+(st|sta|street|station)\W*$','',n)); there=loc(c) and miles(c[1][2],chi[2])<45
                if not there and min(half(c[0]-d[0]) for d in near)>60: continue
                label=next((l for r,l in DOWNTOWN if r.search(n)),None); side=None
                if not label and (there or not loc(c) or miles(c[1][2],chi[2])>60): side=SOUTH.get(k) or not there and len(k)>7 and next((SOUTH[z] for z in SOUTH if fuzz.ratio(k,z)>=80),None)
                if label or side: c[1]=chi; c[2]&=~32; c[3]=(label or side,0); hit.append((c,bool(label))); st['downtown Chicago' if label else 'Chicago neighborhood']+=1
            if hit:      # of several stations in the city the one downtown is the terminal, the others are stops on the way in
                T_=[c for c in q if c[1]==chi or isinstance(c[1],tuple) and c[1][:2]==CHI]; own_=[c for c in T_ if not any(c is h for h,_ in hit)]; end=None if own_ else next((h for h,l in (hit if q.index(hit[0][0])<len(q)/2 and hit[0][1] else hit[::-1]) if l),hit[-1][0])
                for h,_ in hit:
                    if h is not end: h[2]|=128
                for x,y in zip(range(len(q)),range(1,len(q))):      # the wrong town had pushed the rest of the trip half a day on
                    if q[y][0]-q[x][0]>=720 and loc(q[x]) and loc(q[y]) and miles(q[x][1][2],q[y][1][2])<45 and any(q[y] is h or q[x] is h for h,_ in hit):
                        for d in q[y:]: d[0]-=720
                        q[y][2]&=~(64|8); st['half a day too late']+=1
        v=1.3 if m=='train' else .95
        for i,c in enumerate(q):
            if loc(c): continue
            n=c[1][0] if isinstance(c[1],tuple) else c[1]; k=bare(n); own=c[1][1] if isinstance(c[1],tuple) else 'OH' if re.search(r'(?i)[a-z]{4},\s*[o0]\W*(\(|$)',n) else None
            if len(k)<4: continue
            a=next((d for d in reversed(q[:i]) if loc(d)),None); b=next((d for d in q[i+1:] if loc(d)),None)
            for d in(q[i-1] if i else None,q[i+1] if i+1<len(q) else None):
                if d and loc(d) and abs(d[0]-c[0])<=75 and len(k)>5 and fuzz.ratio(k,key(d[1][0]))>=80: c[1]=d[1]; c[2]&=~32; st['the town beside it']+=1; break
            if not loc(c) and bool(a)!=bool(b) and len(k)>5:      # the first or last stop: a city everyone knows, or a town the company serves, that the clock allows
                d=a or b; z=max(BIG,key=lambda z:fuzz.ratio(k,z)); O=[]
                if fuzz.ratio(k,z)>=82 and G.get(BIG[z][1],{}).get(z): O=[(BIG[z][0],BIG[z][1],tuple(G[BIG[z][1]][z][0][:2]))]
                elif len(served[m,o].get(k,()))==1: O=list(served[m,o][k])
                for t in O:
                    if (not own or t[1]==own) and miles(d[1][2],t[2])<=8+v*(abs(c[0]-d[0])+5) and (abs(c[0]-d[0])<90 or miles(d[1][2],t[2])>.25*abs(c[0]-d[0])): c[1]=t; c[2]&=~32; st['at the end of the line']+=1; ends.append((n,t[:2],d[1][:2],c[0]-d[0]))
            if loc(c) or not a or not b: continue
            S={a[1][1],b[1][1]}; D=served[m,o]; O={}
            for s in S:
                if G.get(s,{}).get(k): O[(N.get((k,s),n),s,tuple(G[s][k][0][:2]))]=0
            for t in D.get(k,()): O[t]=0
            for q_,r,_ in process.extract(k,[z for z in D if abs(len(z)-len(k))<3],scorer=fuzz.ratio,score_cutoff=84,limit=4) if len(k)>5 else ():
                if not halves(k,q_):
                  for t in D[q_]: O.setdefault(t,(100-r)/20)
            if own: O={t:z for t,z in O.items() if t[1]==own}
            L=miles(a[1][2],b[1][2]); g_=[z for z in BIG if z==k or len(k)>5 and abs(len(k)-len(z))<3 and fuzz.ratio(k,z)>=82]      # a city everyone knows is meant, unless a town of that very name lies on a short stretch
            for z in g_:
                h_=G.get(BIG[z][1],{}).get(z)
                if h_: O.setdefault((BIG[z][0],BIG[z][1],tuple(h_[0][:2])),0 if z==k else .1)
            if g_: O={t:z for t,z in O.items() if (key(t[0]),t[1]) in {(z,BIG[z][1]) for z in g_} or key(t[0])==k and L<150}
            best=None
            for t,z in O.items():
                x,y=miles(a[1][2],t[2]),miles(t[2],b[1][2]); u,w=c[0]-a[0],b[0]-c[0]
                if x+y>1.25*L+12 or x>10+v*(u+62) or y>10+v*(w+62) or u<-62 or w<-62: continue
                z+=(x+y-L)/40
                if best is None or z<best[0]: best=(z,t)
            if best: show.append((m,o[:18],n,best[1][:2],a[1][:2],b[1][:2])); c[1]=best[1]; st['on the way']+=1
    # two tables of one train at the same minute stand in the same town: 'Poru' in one is Peru in the other, and Bangor is not in two states
    by=defaultdict(list); R_=[(t['mode'],t['operator'] or '',set(re.findall(r'\d+',str(r[0] or '')))-{'0'},r[3]) for t,_,T in A for r in T if t['mode'] in('train','bus')]
    for i,(m,o,ns,q) in enumerate(R_):
        for no in ns:
            for c in q: by[m,o,no,c[0]%1440].append((i,c))
    seen=defaultdict(Counter); same=lambda t,u:key(t[0])==key(u[0]) and t[1]==u[1]; txt=lambda c:c[1][0] if isinstance(c[1],tuple) else c[1]
    def detour(q,j,t):
        a=next((d for d in reversed(q[:j]) if loc(d) and d[1]!=q[j][1]),None); b=next((d for d in q[j+1:] if loc(d) and d[1]!=q[j][1]),None); return sum(max(0,miles(d[1][2],t[2])-10-v_*(abs(d[0]-q[j][0])+20)) for d in(a,b) if d)+(miles(a[1][2],t[2])+miles(t[2],b[1][2])-miles(a[1][2],b[1][2]) if a and b else 0)
    todo=[]
    for i,(m,o,ns,q) in enumerate(R_):
        v_=1.3 if m=='train' else .95
        for j,c in enumerate(q):
            k=bare(txt(c)); O=Counter()
            if len(k)<3: continue
            for no in ns:
                for i2,d in by[m,o,no,c[0]%1440]:
                    if i2==i or not loc(d) or loc(c) and same(d[1],c[1]): continue
                    k2=key(d[1][0])
                    if loc(c) and k2==k and d[1][1]!=c[1][1] or not loc(c) and (fuzz.ratio(k,k2)>=(60 if len(k)<7 else 66) or len(k)>3 and k2.startswith(k)): O[d[1]]+=1
            if not O: continue
            t=O.most_common(1)[0][0]; w=detour(q,j,t)
            if loc(c) and w+25>detour(q,j,c[1]) or not loc(c) and w>60: continue
            todo.append((c,t)); seen[m,o,txt(c)][t]+=1
    for c,t in todo: ends.append((txt(c),c[1][1] if isinstance(c[1],tuple) else '',t[:2],'twin')); st['named by its twin' if not loc(c) else 'state from its twin']+=1; c[1]=t; c[2]&=~32
    for m,o,ns,q in R_:      # and the same garbled name elsewhere in that company's tables
        v_=1.3 if m=='train' else .95
        for j,c in enumerate(q):
            if loc(c) or (m,o,txt(c)) not in seen or len(seen[m,o,txt(c)])>1: continue
            t=next(iter(seen[m,o,txt(c)]))
            if detour(q,j,t)<=40: c[1]=t; c[2]&=~32; st['learnt from a twin']+=1
    # the last or first town of a train, reached at a crawl, that lies in another state at a train's pace: White Sulphur Springs is not in Indiana
    real=defaultdict(Counter)
    for m,o,q in X:
        if m=='train':
            for c in q:
                if loc(c): real[o,key(c[1][0])][c[1]]+=1
    for m,o,q in X:
        if m!='train' or len(q)<2: continue
        for c,L_ in((q[-1],q[-2::-1]),(q[0],q[1:])):
            d=next((d for d in L_ if loc(d)),None)
            if not loc(c) or not d or d[1]==c[1] or BIG.get(key(c[1][0]),('',''))[1]==c[1][1]: continue
            h=abs(d[0]-c[0])/60
            if h<2.5 or miles(d[1][2],c[1][2])/h>=22: continue
            O=[(n,t) for t,n in real[o,key(c[1][0])].items() if t[1]!=c[1][1] and 28<=miles(d[1][2],t[2])/h<=60 and 2*n>=real[o,key(c[1][0])][c[1]]]
            if O: t=max(O)[1]; ends.append((c[1][0],c[1][1],t[:2],'twin')); c[1]=t; st['state from its pace']+=1
    print('names settled',dict(st)); print('pace',[e for e in ends if e[3]=='twin'][-12:]); print('twins',[e for e in ends if e[3]=='twin'][::25]); print('ends',ends[::max(1,len(ends)//30)]); return show
INCITY={('pennsylvaniastation','NY'):('New York','Pennsylvania Station'),('wellsstreet','IL'):('Chicago','Wells Street'),('barclavstreet','NY'):('New York','Barclay Street ferry'),('barclaystreet','NY'):('New York','Barclay Street ferry'),('federalstreet','PA'):('Pittsburgh','Federal Street'),('125thstreet','NY'):('New York','125th Street'),('138thstreet','NY'):('New York','138th Street'),('52dstreet','PA'):('Philadelphia','52d Street'),('49thstreet','PA'):('Philadelphia','49th Street'),('northbroadstreet','PA'):('Philadelphia','North Broad Street'),('columbiaavenue','PA'):('Philadelphia','Columbia Avenue'),('springgardenstreet','PA'):('Philadelphia','Spring Garden Street')}
STREETY=re.compile(r"(?i)\b(st|sts|street|streets|ave|aves|avenue|blvd|blv|boulevard|parkway|pkwy|broadway)\b\.?\W*(\([^)]*\))?\W*$|\d(st|nd|rd|d|th)\b\W*(&|and|at)\W|\w\W*&\W*[\w. ]*\b(st|ave?|blvd)\b|\b(st|ave|blvd)\b\W*(&|and|at)\b|city limits?\W*$|^\W*(n|s|no|so|north|south)\b\W*state\W*(st\w*)?\W*$")
HOUSE=re.compile(r"(?i)\b(bus|grey|greyhound|trailways|trlwy\W?s|union|central|capitol)\b.*\b(sta\w*|dep\w*|dpt|ter\w*)\b|\bd(e)?pt\b|^\W*\d{2,5} [nsew]?\W*[a-z]{4,}.*")
ROADY=re.compile(r"(?i)\b(road|rd)\b\.?\W*$")
def oneoff(A,miles,ZONE,rows):
    """Decatur 3:59, Hartselle 4:19, Falkville 4:29: the reader missed the second of two lines for Decatur, and from there on every time of the column stood beside the town below its own. Each hop took another time than in all other tables; one line up, all
    of them agree. So every trip whose hops do not fit is held against its table again with its times moved a line or two up or down, from any line on: rows(id) are the lines as printed. Only where nearly all then fits is it moved."""
    from statistics import median
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; st=Counter(); show=[]; pair=defaultdict(list); hour=lambda p:60*ZONE.get(p[1],1); known_=defaultdict(Counter)
    flat_=lru_cache(None)(lambda s:re.sub(r'[^a-z]','',re.sub(r'\W*\b(Ar|Lv|Arr|Lve?)\W*$','',re.sub(r'^\W*(Ar|Lv|A)(?=[A-Z][a-z])','',s)).lower())); flat=lambda s:flat_(str(s))
    for ti,(t,_,T) in enumerate(A):
        for q in (r[3] for r in T):
            for c in q:
                if loc(c): known_[t['operator'],flat(c[4])][c[1]]+=1
            q=[(c[0]+hour(c[1]),c[1][:2]) for c in q if loc(c)]
            for i,(m,a) in enumerate(q):
                for n,b in q[i+1:i+4]:
                    if a!=b and 0<n-m<300: pair[(t['mode'],a,b) if a<b else (t['mode'],b,a)].append((ti,n-m))
    memo={}
    def usual(m,a,b,ti):
        k=(m,a,b) if a<b else (m,b,a); kk=k,ti
        if kk not in memo: l=[g for t,g in pair.get(k,()) if t!=ti]; memo[kk]=median(l) if len(l)>1 else None
        return memo[kk]
    def fit(m,ti,a,b,g):      # how badly a hop of g minutes from a to b fits, 0 to 3
        if a[:2]==b[:2]: return 0 if 0<=g<=60 else 2
        y=usual(m,a[:2],b[:2],ti)
        if y is not None: return min(3,max(0,abs(g-y)-1)/(2+.12*y))
        d=miles(a[2],b[2]); y=1+d*(1.75 if m=='bus' else 1.6); return min(2,max(0,abs(g-y)-2)/(4+.4*y))
    for ti,(t,_,T) in enumerate(A):
        if t['mode'] not in('train','bus'): continue
        odd=[]
        for z in T:
            q=[c for c in z[3] if loc(c)]; l=[fit(t['mode'],ti,a[1],b[1],b[0]-a[0]+hour(b[1])-hour(a[1])) for a,b in zip(q,q[1:])]
            if len(q)>=5 and sum(l)>5 and sum(l)>.3*len(l): odd.append(z)
        if not odd or not(S:=rows(t['id'])): continue
        cnt=defaultdict(Counter); at={}
        for z in T:      # which line of the table a time stands on
            r=-1; at[id(z)]=R=[]
            for c in z[3]:
                k=next((k for k in range(r+1,len(S)) if S[k]==c[4]),None); R.append(k)
                if k is not None: r=k; loc(c) and cnt[k].update([c[1]])
        town=[(cnt[k] or known_.get((t['operator'],flat(S[k]))) or Counter([None])).most_common(1)[0][0] for k in range(len(S))]; hit=[]; tries=[]
        for z in odd:
            q=z[3]; R=at[id(z)]; I=[i for i,c in enumerate(q) if loc(c) and R[i] is not None]
            if len(I)<5: continue
            def leg(i,s,j,w):
                a,b=R[i]+s,R[j]+w
                if a<0 or b>=len(S) or a>=b: return 99
                if town[a] is None or town[b] is None: return .9
                p,o=(q[i][1] if not s else town[a]),(q[j][1] if not w else town[b]); return fit(t['mode'],ti,p,o,q[j][0]-q[i][0]+hour(o)-hour(p))
            sh=(0,-1,1,-2,2); best={s:(0 if not s else 2+abs(s),(s,)) for s in sh}
            for i,j in zip(I,I[1:]): best={w:min((best[s][0]+leg(i,s,j,w)+(0 if s==w else 2+abs(s-w)),best[s][1]+(w,)) for s in sh) for w in sh}
            path=list(min(best.values())[1]); runs=[]; k=0
            while k<len(I):
                e=k
                while e+1<len(I) and path[e+1]==path[k]: e+=1
                if path[k]:
                    r=range(max(0,k-1),min(len(I)-1,e+1)); was=sum(leg(I[h],0,I[h+1],0) for h in r); now=sum(leg(I[h],path[h],I[h+1],path[h+1]) for h in r)
                    known=sum(bool(a and b and a[:2]!=b[:2] and usual(t['mode'],a[:2],b[:2],ti) is not None) for h in range(k,e) for a,b in [(town[R[I[h]]+path[k]],town[R[I[h+1]]+path[k]])]); runs.append((k,e,path[k],was,now,len(r),known))
                k=e+1
            if runs: tries.append((z,I,R,path,runs))
        good=lambda k,e,s,was,now,n,known:e-k>=3 and known>=max(3,.35*(e-k)) and (was-now>5 and now<.5*was if t['mode']=='bus' else was-now>8 and now<.35*was) and now<.5*n+1 or t['mode']=='bus' and known>3 and was-now>8 and now<.5*was and now<.8*n
        seen=[(R[I[k]],s) for z,I,R,path,runs in tries for k,e,s,*c in runs if good(k,e,s,*c)]
        for z,I,R,path,runs in tries:      # where one column has slipped for certain, less will do for the others
            ok=[r for r in runs if good(*r) or r[3]-r[4]>2.5 and r[4]<.6*r[3] and r[4]<.6*r[5]+1 and r[1]-r[0]>=2 and sum(o==r[2] and abs(l-R[I[r[0]]])<=6 for l,o in seen)>0]
            if not ok: continue
            path=[next((s for a,e,s,*_ in ok if a<=h<=e),0) for h in range(len(I))]; l=[R[i]+s for i,s in zip(I,path)]
            if any(a>=b for a,b in zip(l,l[1:])): continue
            hit.append((sum(r[3]-r[4] for r in ok),z,I,R,path,sum(r[3] for r in ok),sum(r[4] for r in ok)))
        for g,z,I,R,path,was,now in hit:
            q=z[3]; new={i:town[R[i]+s] for i,s in zip(I,path) if s}; st['trips']+=1; st['lines']+=len(new); show.append((t['id'],g,was,now,[(q[i][0],q[i][1][0],s and (town[R[i]+s] or ('?',))[0]) for i,s in zip(I,path)]))
            for i,p in new.items():
                q[i][1]=p; q[i][4]=S[R[i]+path[I.index(i)]]
            far=lambda i,j:0<=j<len(q) and loc(q[i]) and loc(q[j]) and (d:=miles(q[i][1][2],q[j][1][2]))>25 and d/(max(3,abs(q[i][0]+hour(q[i][1])-q[j][0]-hour(q[j][1])))/60)>75
            gone={i for i in new if q[i][1] is None or far(i,i-1) and far(i,i+1)}; q[:]=[c for i,c in enumerate(q) if i not in gone]
        if hit: st['tables']+=1
    print('read a line too high or too low',dict(st),Counter(s[0] for s in show).most_common(8)); return show
# --- after the towns are settled (build_site.py keeps the placed trips until something above this line changes)
def claimed(A,miles,printed):
    """One column read twice: beside the names of its own table and beside those of the table next to it. 'Siegert 8:30, Browns 9:25, West Salem 12:55' has the hours of Cincinnati, Indianapolis and Chicago. Where the print does not tell whose it is (`neighbours` in finalize.py), the map does: it belongs to the table by whose towns the train goes as
    fast as trains go. A column that fits both goes the way of the others of the two tables, or to the one that has clearly more of it. printed: of a table, the columns that another one has as well, and their minutes"""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; page=defaultdict(list); gone=set(); show=[]; both=defaultdict(lambda:([],[]))
    for ti,(t,pg,T) in enumerate(A):
        page[t['id'].split('_')[1],t['id'][0]=='r'].append(ti)
    for l in page.values():
        own={}
        for ti in l:
            C=printed(A[ti][0]['id'])
            for r in A[ti][2] if C else ():
                m={c[0]%720 for c in r[3]}
                for k,M in C:
                    if len(m&M)>=.8*len(m): own.setdefault(k,{}).setdefault(ti,[]).append(r)
        for k,d in own.items():
            if len(d)==2: (a,x),(b,y)=sorted(d.items()); both[a,b][0].append(x); both[a,b][1].append(y)
    def sound(L):      # the share of the hops that a train can run
        h=[(miles(a[1][2],b[1][2]),b[0]-a[0]) for r in L for a,b in zip(r[3],r[3][1:]) if loc(a) and loc(b) and a[1][:2]!=b[1][:2]]; h=[(d,g) for d,g in h if d>1]
        return sum(g>0 and 9<=60*d/(g+2) and 60*d/(g+4)<=80 for d,g in h)/len(h) if h else 0
    for (a,b),(X,Y) in both.items():
        say=[]
        for x,y in zip(X,Y):
            p,q=[{(c[0]%720,c[1][:2]) for r in L for c in r[3] if loc(c)} for L in(x,y)]
            if len(p&q)>.34*min(len(p),len(q)): say.append(None); continue      # beside the same towns: one train that the page prints twice
            u,v=sound(x),sound(y); say.append((v>u)-(u>v) if abs(u-v)>=.4 and max(u,v)>=.6 else 0)
        votes=sum(s or 0 for s in say)
        for x,y,s in zip(X,Y,say):
            if s is None: continue
            p,q=[{c[0]%720 for r in L for c in r[3]} for L in(x,y)]; w=s or votes or (len(q)>=1.3*len(p))-(len(p)>=1.3*len(q))
            why='map' if s else 'others' if votes else 'longer' if w else 'stays'
            show.append((why,A[a if w>=0 else b][0]['id'],A[b if w>=0 else a][0]['id'],round(sound(x),2),round(sound(y),2),'<' if w>0 else '>' if w<0 else '=',*((r[0],r[3][0][4],r[3][0][0]%1440//60,r[3][-1][4],len(r[3])) for r in (x[0],y[0]))))
            if w: gone.update(id(r) for r in (x if w>0 else y) if len({c[0]%720 for c in r[3]}&(q if w>0 else p))>=.7*len({c[0]%720 for c in r[3]}))
    for _,_,T in A: T[:]=[r for r in T if id(r) not in gone]
    print('columns of the table beside, by the map',len(gone),[z[:3]+z[6:] for z in sorted(show)][:40])
def streets(A,G,key,miles,label,NM,BIG):
    """A street, a corner or a depot alone on its line: the reader of 1948 knew the bus was in the city by then. It belongs to the city beside it, or to the
    big one the bus is coming into, if the clock says it is that close. A road in the country stays what it is."""
    from collections import defaultdict
    st=Counter(); show=[]; loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; grid=defaultdict(list)
    for s,g in G.items():
        for k,v in g.items():
            la,lo,p=v[0]
            if p>=100000 and s!='MX': grid[int(la),int(lo)].append((p,s,k,(la,lo)))
    great=lambda k,s:4 if k in BIG and BIG[k][1]==s else 1; plain_=lambda s,k:('New York') if s=='NY' and k in('newyorkcity','manhattan','thebronx','bronx','brooklyn') else NM[k,s]      # a city that was big in 1948, not a suburb of today
    size=lambda t:(G.get(t[1],{}).get(key(t[0])) or [(0,0,0)])[0][2]; R=lambda p:10 if p>=1000000 else 7 if p>=400000 else 5 if p>=100000 else 2.5
    for t,_,T in A:
        for r in T:
            q=r[3]
            for c in q:
                if isinstance(c[1],tuple) and (key(c[1][0]),c[1][1]) in INCITY: n,l=INCITY[key(c[1][0]),c[1][1]]; s=c[1][1]; c[1]=(n,s,tuple(G[s][key(n)][0][:2])); c[3]=(l,0); c[2]|=128*any(isinstance(d[1],tuple) and d[1][:2]==(n,s) for d in q if d is not c); st['city stations']+=1
            if t['mode']!='bus': continue
            got=[]
            for i,c in enumerate(q):
                if loc(c): continue
                n=c[1][0] if isinstance(c[1],tuple) else c[1]; own=c[1][1] if isinstance(c[1],tuple) else None
                kind=1 if STREETY.search(n) else 2 if HOUSE.search(n) else 3 if ROADY.search(n) else 0
                if not kind or re.search(r'(?i)\bj[ceu]?n?t\b|junc|corners?\b|\bstate line|road\W*side|^\W*(route|u\.? ?s)\b',n): continue
                a=next((d for d in reversed(q[:i]) if loc(d) and not any(d is g for g in got)),None); b=next((d for d in q[i+1:] if loc(d)),None); O=[]
                for d,o in((a,b),(b,a)):
                    if not d: continue
                    dt=abs(c[0]-d[0]); p=size(d[1])
                    if p>=25000 and dt<=(5+3*R(p) if kind<3 else 12)*(1 if p>=100000 or kind==2 else .7) and (kind<3 or p>=100000): O.append((p*great(key(d[1][0]),d[1][1]),-dt,('New York','NY',tuple(G['NY']['newyork'][0][:2])) if d[1][1]=='NY' and key(d[1][0]) in('thebronx','newyorkcity','manhattan') else d[1]))
                    if kind<3 and dt<=45:
                        y,x=d[1][2]
                        for u in range(int(y)-1,int(y)+2):
                            for v in range(int(x)-1,int(x)+2):
                                for p2,s,k,pos in grid.get((u,v),()):
                                    m=miles((y,x),pos)
                                    if m>R(p2)+3+.5*dt or m>22 or m+R(p2)<.2*dt-2: continue
                                    if o and miles(o[1][2],(y,x))>1 and miles(pos,o[1][2])+m>1.35*miles((y,x),o[1][2])+R(p2): continue      # not on the way
                                    if not o:      # the end of the line: it must be heading there
                                        w=next((z for z in (q[i::-1] if d is a else q[i:]) if loc(z) and miles(z[1][2],(y,x))>6),None)
                                        if w and miles(w[1][2],pos)<miles(w[1][2],(y,x)): continue
                                    O.append((p2*great(k,s)/(1+(m/R(p2))**2),-dt,(plain_(s,k),s,pos)))
                O=[z for z in O if not own or z[2][1]==own or min(miles(z[2][2],d[1][2]) for d in(a,b) if d)<12 and z[0]>250000]
                h_=key(re.split(r',',n)[0]) if ',' in n else ''; O=next(([z] for z in O if h_ and key(z[2][0])==h_),O if not h_ or not any(h_ in G.get(s_,{}) and G[s_][h_][0][2]>=25000 for s_ in {d[1][1] for d in(a,b) if d}) else [])      # 'Newark, Grey. Ter' says it itself
                if O: got.append(c); c.append(max(O)[2])
            for c in got:
                w=c.pop(); n=c[1][0] if isinstance(c[1],tuple) else c[1]; near=next((d[1] for d in q if loc(d) and key(d[1][0])==key(w[0]) and d[1][1]==w[1]),None); c[1]=near or w; c[3]=(label(n),0); c[2]&=~32; st['streets']+=1; show.append((n,c[1][:2]))
            for city in {c[1][:2] for c in got}:
                mine=[c for c in got if c[1][:2]==city]; other=[c for c in q if loc(c) and c[1][:2]==city and not any(c is g for g in got)]; end=None if other else mine[-1] if mine[-1] is q[-1] or mine[0] is not q[0] else mine[0]
                for c in mine:
                    if c is not end: c[2]|=128
    # one address is one place: where a company's tables disagree, the city most of them come to
    word=lambda n:re.sub(r'(?i)grey\w*|bus|dep\w*|dpt|term\w*|ter\b|sta\w*|union|penn\w*|cap\w*|\W|ar$|^[l1](?=\d{4})','',n).lower(); vote=defaultdict(Counter); calls=[]
    for t,_,T in A:
        if t['mode']!='bus': continue
        for r in T:
            for i,c in enumerate(r[3]):
                if loc(c) and len(c)>3 and c[3] and c[3][1]==0 and len(word(c[3][0]))>4: calls.append((word(c[3][0]),r[3],i,c)); vote[word(c[3][0])][c[1]]+=1
    for w,q,i,c in calls:
        top,n=vote[w].most_common(1)[0]
        if top==c[1] or n<2*vote[w][c[1]]: continue
        near=min((d for d in q if loc(d) and d is not c and d[1]!=c[1]),key=lambda d:abs(d[0]-c[0]),default=None)
        if near and miles(near[1][2],top[2])<=14+.8*abs(near[0]-c[0]): c[1]=top; st['agreed']+=1
    # the same address where the bus has come a long way: known from the other tables
    house=lambda n:''.join(re.search(r'(\d{3,5})\W*(?:[nsew]o?\b\W*)?([a-z]{3})',n,re.I).groups()).lower() if re.search(r'(\d{3,5})\W*(?:[nsew]o?\b\W*)?([a-z]{3})',n,re.I) else None; at=defaultdict(Counter)
    for w,q,i,c in calls:
        if house(c[3][0]): at[house(c[3][0])][c[1]]+=1
    for t,_,T in A:
        if t['mode']!='bus': continue
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if loc(c): continue
                n=c[1][0] if isinstance(c[1],tuple) else c[1]; h=house(n)
                if h not in at or at[h].most_common(1)[0][1]<.7*sum(at[h].values()): continue
                top=at[h].most_common(1)[0][0]; near=[d for d in(next((d for d in reversed(q[:i]) if loc(d)),None),next((d for d in q[i+1:] if loc(d)),None)) if d]
                if near and all(miles(d[1][2],top[2])<=14+.95*abs(d[0]-c[0]) for d in near): c[1]=top; c[3]=(label(n),0); c[2]=c[2]&~32|128*any(loc(d) and d[1]==top for d in q if d is not c); st['known address']+=1
    ny=('New York','NY',tuple(G['NY']['newyork'][0][:2]))
    for t,_,T in A:
        for r in T:
            for c in r[3]:
                if isinstance(c[1],tuple) and c[1][1]=='NY' and key(c[1][0]) in('newyorkcity','manhattan'): c[1]=ny; st['New York']+=1
    print('streets',dict(st)); return show
def garbled(A,G,N,key,miles):
    """'Grnnd anch, MI': a name with a word in it that no town on the map has was misread. It is the town spelled most like it among those the clock allows."""
    from collections import defaultdict
    from rapidfuzz import fuzz
    st=Counter(); show=Counter(); words=Counter(); grid=defaultdict(dict); loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; memo={}
    norm=lambda k:k.replace('rn','m').replace('ii','u').replace('l','i').replace('1','i').replace('0','o').replace('5','s')
    for (k,s),n in N.items():
        for w in set(re.findall(r'[a-z]{3,}',n.lower())): words[w]+=1
        for la,lo,p in G.get(s,{}).get(k,())[:3]:
            if p>=0: grid[int(la*2),int(lo*2)][k,s,la,lo]=(n,p)
    tri=Counter(k[j:j+3] for k,_ in N for j in range(len(k)-2)); served=Counter((c[1][0],c[1][1]) for _,_,T in A for r in T for c in r[3] if loc(c))
    strange=lambda k:any(tri[k[j:j+3]]<12 for j in range(len(k)-2))
    common=set('junction road street avenue station garage store school college corner corners crossing center centre camp field airport hotel hospital plant farm ferry bridge courts inn county line limits post office house shops yard siding terminal depot square gate park club company factory mill base'.split())
    def odd(n):
        w=[x for x in re.findall(r'[A-Za-z]{4,}',n)]
        return bool(w) and any(words[x.lower()]<1 and x.lower() not in common and not x.lower().endswith("s") for x in w)
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        v=1.2 if t['mode']=='train' else .85
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if loc(c): continue
                n,own=(c[1][0],c[1][1]) if isinstance(c[1],tuple) else (re.split(r'[,(]',c[1])[0],None); k=key(n)
                if len(k)<6 or not odd(n) or re.match(r'(St|Ste|Saint)\b',n) or re.search(r'\d|&',n): continue
                a=next((d for d in reversed(q[:i]) if loc(d)),None); b=next((d for d in q[i+1:] if loc(d)),None); D=[d for d in(a,b) if d and abs(d[0]-c[0])<=75]
                if not D: continue
                d=min(D,key=lambda d:abs(d[0]-c[0])); z=(k,own,a and a[1],b and b[1],a and (c[0]-a[0])//5,b and (b[0]-c[0])//5)
                if z not in memo:
                    y,x=d[1][2]; best=[]; m=max(1,int((5+v*abs(d[0]-c[0]))/30)+1)
                    for u in range(int(y*2)-m,int(y*2)+m+1):
                        for w in range(int(x*2)-m,int(x*2)+m+1):
                            for (g,s,la,lo),(nm,p) in grid.get((u,w),{}).items():
                                if own and s!=own or abs(len(g)-len(k))>3: continue
                                if not served[nm,s] and (not own or p<=0): continue
                                f=max(fuzz.ratio(norm(k),norm(g)),fuzz.ratio(k,g))
                                if f<70 or any(miles(e[1][2],(la,lo))>5+v*(abs(e[0]-c[0])+3) for e in(a,b) if e): continue
                                if a and b and miles(a[1][2],(la,lo))+miles((la,lo),b[1][2])>1.35*miles(a[1][2],b[1][2])+8: continue
                                best.append((f+(3 if served[nm,s] else 0)-5*(g[0]!=k[0]),nm,s,(la,lo)))
                    best.sort(reverse=True); memo[z]=best[0] if best and best[0][0]>=(74 if own else 78) and (best[0][0]>=87 or strange(k)) and (len(best)<2 or best[1][1]==best[0][1] or best[0][0]-best[1][0]>=5) else None
                if memo[z]: f,nm,s,pos=memo[z]; show[n,own or '',nm,s,round(f)]+=1; c[1]=(nm,s,pos); c[2]&=~32; st['garbled names']+=1
    print(dict(st),len(show)); return [list(k)+[v] for k,v in show.items()]

def famous(A,G,N,key,miles):
    """'Philadelphia, NY' or 'Havana, FL' between far cities: the village has only lent its name. When no stop beside it is within 60 miles, and the great city of that name is nearer, it is that city."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; big={'havana':('Havana','CU',(23.13,-82.36),900000)}; show=Counter()
    for s,l in G.items():
        for k,v in l.items():
            for la,lo,p in v[:1]:
                if p>=50000 and (k not in big or big[k][3]<p): big[k]=(N.get((k,s),k.title()),s,(la,lo),p)
    for t,_,T in A:
        for r in T:
            q=[c for c in r[3] if loc(c)]
            # San Antonio 12:45 AM, Los Angeles 9:25 AM, San Francisco 8:55 PM: two great cities in a row at the end are not two hamlets in Texas; the train arrives a day later
            twin=lambda c:(b:=big.get(re.sub(r'near.*','',key(c[1][0].split('(')[0])))) and b[3]>=500000 and b[1]!=c[1][1] and b
            if t['mode']=='train' and len(q)>3:
                k=len(q)
                while k and twin(q[k-1]): k-=1
                if k and len({key(c[1][0]) for c in q[k:]})>1:
                    for c in q[k:]: c[1]=twin(c)[:3]; show['far end, '+c[1][0],c[1][1]]+=1
                    a,z=q[k-1],q[k]; w=0
                    while miles(a[1][2],z[1][2])>65*(z[0]+w-a[0])/60: w+=1440
                    for c in r[3][next(i for i,c in enumerate(r[3]) if c is z):]: c[0]+=w
            for i,c in enumerate(q):
                b=big.get(re.sub(r'near.*','',key(c[1][0].split('(')[0]))) if c[1][0]!='Atlant' else big.get('atlanta')
                if not b or b[1]==c[1][1] and '(' not in c[1][0] and c[1][0]!='Atlant': continue
                if c[1][0]=='Atlant': c[1]=b[:3]; show['Atlant',b[1]]+=1; continue
                near=[d for d in (next((d for d in reversed(q[:i]) if d[1][:2]!=c[1][:2]),None),next((d for d in q[i+1:] if d[1][:2]!=c[1][:2]),None)) if d]
                if not near or b[3]<500000 and any(miles(d[1][2],c[1][2])<60 for d in near): continue
                off=lambda pos:sum(miles(d[1][2],pos) for d in near)
                if off(b[2])<(.8 if b[1]!='CU' else 1.6)*off(c[1][2]) and all(miles(d[1][2],b[2])<=40+1.1*(abs(d[0]-c[0])+60) for d in near): show[c[1][0]+', '+c[1][1],b[1]]+=1; c[1]=b[:3]
    print('famous',sum(show.values()),show.most_common(30))

def halfday(A,G,N,key,miles):
    """2:00 PM, 2:10 AM, 2:22 AM, 2:25 PM: some lines read half a day off, so that the clock jumps twelve hours twice within a few stops. Put back, and a town that
    cannot be reached in the time left then is the one of the same name that can."""
    show=[]; moved=Counter(); kept=0; big=lambda c:(G.get(c[1][1],{}).get(key(c[1][0])) or [(0,0,0)])[0][2]; loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; states=list(G)
    def fits(p,q,m): return miles(p,q)<=12+1.15*(max(0,m)+3)
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            q=r[3]
            if len(q)<4: continue
            touched=set(); was=[list(c) for c in q]; before=len(strain(q,miles)); shown=len(show); towns=Counter()
            for _ in range(3):
                g=[(i,q[i][0]-q[i-1][0]) for i in range(1,len(q)) if 600<=q[i][0]-q[i-1][0]<=840]; hit=None
                for (i,a),(j,b) in zip(g,g[1:]):
                    if j-i<=4 and 1440<=a+b<=1440+200 and q[j][0]-q[i-1][0]-1440<=240 and a>=720 and b>=720-5: hit=(i,j); break
                if not hit:      # Hinsdale 11:44, Dalton 1:49, Pittsfield 11:57: one stop with a wrong hour took the rest into the next day. It goes, the others come back
                    k=next((k for k in range(1,len(q)-1) if q[k][0]-q[k-1][0]>=240 and q[k+1][0]-q[k][0]>=240 and 0<=(d:=q[k+1][0]-q[k-1][0]-1440)<=150 and loc(q[k-1]) and loc(q[k+1]) and miles(q[k-1][1][2],q[k+1][1][2])<=8+1.2*d),None)
                    if k is None: break
                    for c in q[k+1:]: c[0]-=1440
                    was=[o for o,c in zip(was,q) if c is not q[k]]; del q[k]; show.append((r[0],None,'one wrong hour','')); continue
                i,j=hit
                for c in q[i:j]: c[0]-=720
                for c in q[j:]: c[0]-=1440
                touched|=set(range(max(0,i-1),j+1)); show.append((r[0],t.get('page'),str(q[i-1][1])[:40],str(q[j][1])[:40]))
            # one jump of twelve hours before the last few stops, or after the first few
            name=lambda c:c[1][0] if isinstance(c[1],tuple) else c[1]
            for i in range(1,len(q)):
                if 720<=q[i][0]-q[i-1][0]<=765 and name(q[i])!=name(q[i-1]) and (len(q)-i<=3 or i<=3) and len(q)>6:
                    for c in q[i:]: c[0]-=720
                    touched|=set(range(i-1,len(q))) if len(q)-i<=3 else set(range(0,i+1)); show.append((r[0],None,str(name(q[i-1])),str(name(q[i])))); break
            if not touched: continue
            for i in sorted(touched,key=lambda i:-i):
                c=q[i]
                if loc(c) and big(c)>=100000: continue      # Washington is the city, whatever its time
                near=[d for d in (next((d for d in q[i+1:] if loc(d) and d[1][:2]!=c[1][:2]),None),next((d for d in reversed(q[:i]) if loc(d) and d[1][:2]!=c[1][:2] and q.index(d) not in touched),None)) if d]
                if not near or loc(c) and all(fits(c[1][2],d[1][2],abs(d[0]-c[0])) for d in near): continue
                n=re.sub(r'\s*\(near.*','',c[1][0] if isinstance(c[1],tuple) else c[1]); k=key(n); best=[]
                ok=[d for d in q if loc(d) and d is not c and d[1][:2]!=c[1][:2]]; far=lambda d:next((e for e in (ok[ok.index(d)+1:] if q.index(d)>i else ok[:ok.index(d)][::-1]) if e[1][:2]!=d[1][:2]),None) if d in ok else None
                for near in [near]+[[e if x is d else x for x in near] for d in near if len(near)>1 and (e:=far(d))]:      # the neighbour may be the one in the wrong place: then the stop beyond it counts
                  if best: break
                  for s in states:
                    for la,lo,p in G[s].get(k,()):
                        if all(fits((la,lo),d[1][2],abs(d[0]-c[0])) for d in near): best.append((sum(miles((la,lo),d[1][2]) for d in near),s,(la,lo)))
                if best: _d,s,pos=min(best); towns[n,s]+=1; c[1]=(N.get((k,s),n),s,pos)
            # Ogden 5:35 PM, Sacramento 5:45 AM is a night on the train, not a misreading: the clock was right if the hop makes sense as printed and cannot be made in what is left
            old={id(c):o for c,o in zip(q,was)}; long=lambda a,b:miles(a[1][2],b[1][2])>=20*(old[id(b)][0]-old[id(a)][0])/60 or min(big(a),big(b))>=50000 or max(big(a),big(b))>=1000000
            if len(z:=strain(q,miles))>before and any(old[id(b)][0]-old[id(a)][0]>=600 and long(a,b) for a,b in z if not lone(q,a,b,miles)):      # one town in the wrong place does not count
                for c,o in zip(q,was): c[:]=o
                del show[shown:]; kept+=1
            else: moved+=towns
    print('half days put back',len(show),'left as printed',kept,show[:8],'towns',moved.most_common(25))

def compensated(A,G,N,key,miles):
    """Memphis 11:45 PM, Fulton 2:05 PM: twelve hours wrong, and so the town was looked for far away, in Illinois. Two mistakes that hold each other up: with the clock put right it is
    Fulton in Kentucky, on the way. The half of the column that moves is the one that then agrees with the railroad's other tables."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; show=[]; at=Counter(); home=defaultdict(Counter)      # home: the state in which this railroad's tables have the town
    big=lambda c:max((p for _,_,p in G.get(c[1][1],{}).get(key(c[1][0]),())),default=0)
    for t,_,T in A:
        if t['mode']=='train':
            for r in T: at.update({(t['operator'],key(c[1][0]),c[0]%1440) for c in r[3] if loc(c)})
            for r in T:
                for k,s in {(key(c[1][0]),c[1][1]) for c in r[3] if loc(c)}: home[t['operator'],k][s]+=1
    glued=0
    for t,pg,T in A:
        if t['mode']!='train': continue
        put=[]
        for r in T:
            q=[c for c in r[3] if loc(c)]
            for i in range(1,len(q)):
                a,b=q[i-1],q[i]; g=b[0]-a[0]-720
                if not 20<=g<=300 or a[1][:2]==b[1][:2]: continue
                fix=None
                for x,y,z in ((b,a,next((c for c in q[i+1:] if c[1][:2]!=b[1][:2]),None)),(a,b,next((c for c in reversed(q[:i-1]) if c[1][:2]!=a[1][:2]),None))):      # the town in the wrong place, and its neighbours
                    if big(x)>=100000 or miles(x[1][2],y[1][2])<=75*g/60: continue
                    k=key(x[1][0].split(' (near')[0]); own=home[t['operator'],k]
                    for s in G:
                        if not z and own[s]<3*max(1,own[x[1][1]]): continue
                        for la,lo,_p in G[s].get(k,()):
                            d=miles((la,lo),y[1][2])
                            if 22<=60*d/g<=70 and (not z or miles((la,lo),z[1][2])<.4*miles(x[1][2],z[1][2]) and d+miles((la,lo),z[1][2])<1.25*miles(y[1][2],z[1][2])+10) and (not fix or d<fix[0]): fix=(d,x,(N.get((k,s),x[1][0]),s,(la,lo)))
                if not fix: continue
                _,x,to=fix; j=next(n for n,c in enumerate(r[3]) if c is b); op=t['operator']
                late=sum(at[op,key(c[1][0]),(c[0]-720)%1440]-at[op,key(c[1][0]),c[0]%1440] for c in r[3][j:] if loc(c)); early=sum(at[op,key(c[1][0]),(c[0]+720)%1440]-at[op,key(c[1][0]),c[0]%1440] for c in r[3][:j] if loc(c))
                was=x[1][:2]
                for c in r[3]:
                    if loc(c) and c[1][:2]==was: c[1]=to
                if late>early or late==early and len(r[3])-j<=j:
                    for c in r[3][j:]: c[0]-=720
                else:
                    for c in r[3][:j]: c[0]+=720
                    day=r[3][0][0]//1440*1440
                    for c in r[3]: c[0]-=day
                show.append((pg,r[0],a[1][0],b[1][0],was,to[1],late,early)); put.append(r); break
        for r in put:      # the wrong hour had also cut the column in two: Fulton 2:52, then Carbondale 4:15 'the next day'
            for o in list(T):
                for u,v in ((r,o),(o,r)):
                    a,b=next((c for c in reversed(u[3]) if loc(c)),None),next((c for c in v[3] if loc(c)),None)
                    if o is r or not r[0] or o[0]!=r[0] or not a or not b or o not in T or a[1][:2]==b[1][:2] or {c[1][:2] for c in u[3] if loc(c)}&{c[1][:2] for c in v[3] if loc(c)}: continue
                    wait=(b[0]-a[0])%1440; d=miles(a[1][2],b[1][2])
                    if wait<=180 and d>5 and 18<=60*d/max(1,wait)<=75:
                        by=a[0]+wait-b[0]; r[3][:]=[list(c) for c in u[3]]+[[c[0]+by,*c[1:]] for c in v[3]]; T.remove(o); glued+=1; break
    print('a wrong half day and a wrong town',len(show),'halves of a column put together',glued,show[:30])

def branches(A,miles):
    """Phoenix 12:10 AM, San Diego 3:15 PM, Los Angeles 9:25 AM: the clock runs back because San Diego lies on a branch. The hour of the next stop had been moved half a day to make it fit; without the branch it was right as printed."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; show=[]; pace=lambda a,b:60*miles(a[1][2],b[1][2])/max(1,b[0]-a[0])
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in list(T):
            q=r[3]; i=2
            while i<len(q):
                p,x,z=q[i-2],q[i-1],q[i]; i+=1
                if not(loc(p) and loc(x) and loc(z)) or not z[2]&64 and not(z[0]-x[0]>420 and pace(x,z)<15) or len({c[1][:2] for c in(p,x,z)})<3 or not p[0]<x[0]<z[0] or not p[0]<z[0]-720: continue
                if z[0]-720>=x[0] and miles(x[1][2],z[1][2])<60+1.25*(z[0]-720-x[0]): continue      # St. Louis 7:15, Chicago 9:30: later, but nobody was that fast
                d=miles(p[1][2],z[1][2])
                if d<25 or not (22 if z[2]&64 else 18)<=60*d/(z[0]-720-p[0])<=70 or miles(p[1][2],x[1][2])+miles(x[1][2],z[1][2])-d<25: continue
                for c in q[i-1:]: c[0]-=720
                z[2]&=~64; q.pop(i-2); i-=1; show.append((p[1][0],x[1][0],z[1][0]))
                leg=next((l for l in([list(p),x],[x,list(z)]) if l[1][0]>l[0][0] and 18<=pace(*l)<=75),None)
                if leg: day=leg[0][0]//1440*1440; T.append([r[0],r[1],r[2],[[c[0]-day,*c[1:]] for c in leg],*r[4:]])
    # Long Beach 5:27, San Pedro 6:42, Redondo Beach 7:22, Long Beach 5:32: the way round by the coast is printed inside the main line, which goes on five minutes after it stopped. It had been read as twelve hours later
    loops=[]
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in list(T):
            q=r[3]; hit=None
            for j in range(3,len(q)):
                if not loc(q[j]) or q[j][0]-q[j-1][0]<240: continue
                i=next((i for i in range(j-3,-1,-1) if loc(q[i]) and q[i][1][:2]==q[j][1][:2] and q[j][0]-q[i][0]>=690 and (q[j][0]-q[i][0])%720<=30),None)
                if i is not None and len({c[1][:2] for c in q[i+1:j] if loc(c)}-{q[i][1][:2]})>0: hit=i,j; break
            if not hit: continue
            i,j=hit; back=(q[j][0]-q[i][0])//720*720; way=[list(c) for c in q[i:j]]; day=way[0][0]//1440*1440
            r[3]=q[:i+1]+[[c[0]-back,*c[1:]] for c in q[j:]]; T.append([r[0],r[1],r[2],[[c[0]-day,*c[1:]] for c in way],*r[4:]]); loops.append((r[0],q[i][1][0],q[j-1][1][0] if loc(q[j-1]) else '?'))
    print('on a branch',len(show),show[:20],'loops inside the line',len(loops),loops[:20])
def slipped(A,key,miles):
    """San Diego 8:00 AM, Los Angeles 10:45 PM: a hop that takes twelve hours too long. Every other train between the two towns says 2:45, so the arrival was in the morning."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; name=lambda c:(key(c[1][0]),c[1][1]); odd=[]; show=[]
    for t,pg,T in A:
        for r in T:
            for i,(a,b) in enumerate(zip(r[3],r[3][1:])):
                g=b[0]-a[0]
                if not(720<g<=1100 and loc(a) and loc(b)): continue
                d=miles(a[1][2],b[1][2]); w=60*d/(g-720)
                if d>=20 and 60*d/g<18 and 18<=w<=(75 if t['mode']=='train' else 52): odd.append((r,i+1,t['mode'],frozenset((name(a),name(b))),g))
    want={(m,p) for _,_,m,p,_ in odd}; towns={n for _,p in want for n in p}; took=defaultdict(list)
    for t,_,T in A:
        for r in T:
            at=[(name(c),c[0]) for c in r[3] if loc(c) and name(c) in towns]
            for i,(n,x) in enumerate(at):
                for m,y in at[i+1:]:
                    if (t['mode'],p:=frozenset((n,m))) in want: took[t['mode'],p].append(y-x)
    met=defaultdict(set)      # which half of the hop was right: the one that other tables show at that minute, the train's own number first
    for t,_,T in A:
        for r in T:
            for c in r[3]:
                if loc(c) and name(c) in towns: met[t['mode'],name(c),c[0]%1440].add((r[0],id(r)))
    def known(r,m,c,by):
        l=[n for n,k in met[m,name(c),(c[0]+by)%1440] if k!=id(r)]; return 3*bool(r[0] and r[0] in l)+bool(l)
    for r,i,m,p,g in odd:
        short=sum(.7*(g-720)-5<=v<=1.4*(g-720)+5 for v in took[m,p]); long=sum(.85*g<=v<=1.15*g for v in took[m,p])      # long counts this trip too
        if short<1 or short<long: continue
        q=r[3]; show.append((r[0],q[i-1][1][0],q[i][1][0],g-720))
        a,b=q[i-1],q[i]; front=known(r,m,a,720)+known(r,m,b,0); rear=known(r,m,b,-720)+known(r,m,a,0)
        if front>rear or front==rear and i<len(q)-i:      # nothing to choose between them: the fewer stops were misread
            for c in q[:i]: c[0]+=720
        else:
            for c in q[i:]: c[0]-=720
        lift=q[0][0]//1440*1440
        for c in q: c[0]-=lift
    print('twelve hours too long',len(show),'of',len(odd),show[:14])
def quick(A,miles,ZONE):
    """Columbus 9:15, Toledo 9:30, or arrive San Diego 11:45, arrive Los Angeles 1:30: two lines of the column that do not belong to one train; the trip is cut there. The Zephyrs and Hiawathas really took half the time of the others, so it needs less than that, or a trip that begins with an arrival."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; took=defaultdict(list); show=[]; pair=lambda a,b:frozenset((a[1][:2],b[1][:2])); doubt=both=side=0; want=set()
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            q=[c for c in r[3] if loc(c)]
            for a,b in zip(q,q[1:]):
                if (d:=miles(a[1][2],b[1][2]))>=40 and 60*d/max(1,b[0]-a[0])>=60: want.add(pair(a,b))
    # Knobel 7:00 PM, Memphis 11:15 PM, Hoxie 7:36 PM: the clock runs on without Memphis, which is a connection printed inside the line
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in list(T):
            for p,x,n in list(zip(r[3],r[3][1:],r[3][2:])):
                if n[0]<x[0]-62 and 0<=n[0]-p[0]<=120 and len(r[3])>4:
                    r[3]=[c for c in r[3] if c is not x]; side+=1
                    if loc(p) and loc(x) and x[0]>p[0] and 18<=60*miles(p[1][2],x[1][2])/(x[0]-p[0])<=75: day=p[0]//1440*1440; T.append([*r[:3],[[c[0]-day,*c[1:]] for c in(p,x)],*r[4:]])
    towns={n for p in want for n in p}
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            q=[c for c in r[3] if loc(c) and c[1][:2] in towns]
            for i,a in enumerate(q):
                for b in q[i+1:]:
                    if b[0]>a[0] and (p:=pair(a,b)) in want: took[p].append(b[0]-a[0])
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in list(T):
            i=1
            while i<len(r[3]):
                a,b=next((c for c in reversed(r[3][:i]) if loc(c)),None),r[3][i]; i+=1      # a name that was not found may stand between them
                if not(a and loc(b)) or pair(a,b) not in want: continue
                g=b[0]-a[0]; o=sorted(v for v in took[pair(a,b)] if v!=g)
                v=60*miles(a[1][2],b[1][2])/max(1,g+60*abs(ZONE.get(a[1][1],1)-ZONE.get(b[1][1],1)))      # Toledo to Elkhart: the clock goes back an hour on the way
                if len(o)<5 or v<60 or not(g<.45*o[2] or v>90 or i==2 and a[2]&3==1 and g<.7*o[2]): continue
                if x:=lone(r[3],a,b,miles,60*(ZONE.get(a[1][1],1)!=ZONE.get(b[1][1],1))): 
                    v=[c for c in r[3] if loc(c)]; k=next(k for k,c in enumerate(v) if c is x); doubt+=1
                    p,n=(v[k-1] if k else None),(v[k+1] if k+1<len(v) else None)
                    if g>=-20 or not p or not n or miles(p[1][2],x[1][2])+miles(x[1][2],n[1][2])-miles(p[1][2],n[1][2])<40: x[2]|=8; continue      # on the way, so one misread time: the train goes on
                    # Knobel 7:00 PM, Memphis 11:15 PM, Little Rock 10:00 PM: Memphis is a connection printed inside the line
                    leg=next((l for l in([p,x] if x is a else None,[x,n] if x is b else None) if l and l[1][0]>l[0][0] and 18<=60*miles(l[0][1][2],l[1][1][2])/(l[1][0]-l[0][0])<=75),None)
                    r[3]=[c for c in r[3] if c is not x]; i=max(1,i-2)
                    if leg: day=leg[0][0]//1440*1440; T.append([*r[:3],[[c[0]-day,*c[1:]] for c in leg],*r[4:]])
                    continue
                rest=r[3][i-1:]; day=rest[0][0]//1440*1440; r[3]=r[3][:i-1]
                # New York to Harrisburg 22:05, Washington 18:50 to Harrisburg 22:00, Harrisburg 22:15 to Chicago: two branches in one column, and the train goes on from both
                on=[k for k,c in enumerate(rest) if k and loc(c) and c[1][:2]==a[1][:2] and 0<=c[0]-a[0]<=180]
                back=[k for k,c in enumerate(r[3][:-1]) if loc(c) and c[1][:2]==b[1][:2] and 0<=b[0]-c[0]<=180]      # and the same way round: Chicago to Harrisburg and Washington, Harrisburg to New York
                if back and back[-1]>0: rest=[list(c) for c in r[3][:back[-1]+1]]+rest; day=rest[0][0]//1440*1440; both+=1
                elif on and len(rest)-on[-1]>1: r[3]=r[3]+[list(c) for c in rest[on[-1]:]]; both+=1
                show.append((r[0],a[1][0],b[1][0],g,o[2]))
                r=[*r[:3],[[c[0]-day,*c[1:]] for c in rest],*r[4:]]; T.append(r); i=1      # r[3] of the first half was set in place
        T[:]=[r for r in T if len({c[1][:2] if isinstance(c[1],tuple) else c[1] for c in r[3]})>1]
    print('quicker than any other train',len(show),'one stop in doubt',doubt,'two branches',both,'connection inside',side,show[:24])
WHOLE=set('ME NH VT MA RI CT NY NJ PA DE MD DC WI IL MN IA MO AR LA MS CA WA'.split())      # states without a zone line through them; the same list in docs/network.js
def hasty(A,miles,ZONE):
    """New York 5:00, Boston 7:20: every other train takes over four hours. A hop that needs less than seven tenths of what the quickest eighth needs between these towns, and is quicker than the Hiawathas and
    Zephyrs over such a distance, is a misread time, or two trains in one column. The time stays in the table, in doubt, and no journey is built on it. An hour less at a zone line is only the clock."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; took=defaultdict(list); want=set(); show=Counter(); some=[]
    pair=lambda m,a,b:(m,a[1][:2],b[1][:2]); hop=lambda q:[(i,a,b) for i,(a,b) in enumerate(zip(q,q[1:])) if a[1][:2]!=b[1][:2] and not (a[2]|b[2])&8]
    # Chicago 7:05, St. Louis 10:45, Carbondale 1:20: no train is that quick over such a distance, but from Chicago to Carbondale it is right. The town between is on another branch (the limits are those of docs/network.js)
    same=lambda x,y:x==y or x in WHOLE and y in WHOLE and ZONE.get(x)==ZONE.get(y); top=lambda m,d:(85 if d<120 else 78 if d<250 else 68) if m=='train' else 58 if d<120 else 50; aside=Counter()
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            q=[c for c in r[3] if loc(c)]
            for _,a,b in hop(q):
                d=miles(a[1][2],b[1][2]); x,y=a[1][1],b[1][1]
                if d>40 and 60*d>top(t['mode'],d)*(max(0,b[0]-a[0]+60*(ZONE.get(y,1)-ZONE.get(x,1)))+(8 if same(x,y) else 62)) and (o:=lone(q,a,b,miles)):
                    aside[t['mode']]+=1
                    for c in q:
                        if c[1][:2]==o[1][:2] and abs(c[0]-o[0])<=60: c[2]|=8
    for t,_,T in A:
        if (m:=t['mode']) not in('train','bus'): continue
        for r in T:
            for _,a,b in hop([c for c in r[3] if loc(c)]):
                if (d:=miles(a[1][2],b[1][2]))>=50 and 60*d>=(45 if m=='train' else 36)*max(1,b[0]-a[0]): want.add(pair(m,a,b))
    towns={(k[0],n) for k in want for n in k[1:]}
    for t,_,T in A:
        for r in T:
            q=[c for c in r[3] if loc(c) and (t['mode'],c[1][:2]) in towns and not c[2]&8]; best={}
            for i,a in enumerate(q):
                for b in q[i+1:]:
                    if (k:=pair(t['mode'],a,b)) in want and b[0]>a[0]: best[k]=min(best.get(k,1e9),b[0]-a[0])
            for k,g in best.items(): took[k].append(g)
    for l in took.values(): l.sort()
    for t,_,T in A:
        for r in T:
            q=[c for c in r[3] if loc(c) and not c[2]&8]
            for i,a,b in hop(q):
                k=pair(t['mode'],a,b); l=took.get(k,()); g=b[0]-a[0]
                if len(l)<6 or k not in want: continue
                ref=l[max(min(3,len(l)//2),len(l)//8)]; x,y=a[1][1],b[1][1]; d=miles(a[1][2],b[1][2])      # in a straight line: the railroad is a tenth longer
                if 60*d<max(1,g)*(45 if t['mode']=='bus' else 62 if len(l)>=40 else 80 if d<120 else 72 if d<250 else 64): continue
                if g>=.7*ref or g+60>=.85*ref and not same(x,y): continue
                # the other line of the same town may be the right one: Milwaukee arrive 10:15, leave 12:05, Chicago 12:35
                p,n=(q[i-1] if i else None),(q[i+2] if i+2<len(q) else None); fit=lambda v:.7*ref<=v<=1.6*ref
                if p and p[1][:2]==a[1][:2] and fit(b[0]-p[0]): bad=[a]
                elif n and n[1][:2]==b[1][:2] and fit(n[0]-a[0]): bad=[b]
                elif x:=lone(q,a,b,miles): bad=[x]
                else: before=len({c[1][:2] for c in q[:i+1]}); after=len({c[1][:2] for c in q[i+1:]}); z=(a if before<after else b)[1][:2]; bad=[c for c in (q[:i+1] if before<after else q[i+1:]) if c[1][:2]==z]
                for c in bad: c[2]|=8
                show[t['mode']]+=1; some.append((r[0],a[1][0],b[1][0],g,ref))
    print('beside the way',dict(aside),'far quicker than all others',dict(show),[v for v in some if v[0]][:40])
def across(A,G,N,key,miles):
    """Allen, West Virginia between two towns in Kentucky, fifteen miles off and four minutes away: the town of that name on this side of the border. Judged for a whole table at once, so that no
    single misread time decides. Without one in the gazetteer (Harrison, New Jersey) it stands beside its neighbours."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; put=Counter(); beside=Counter()
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        seen=defaultdict(list)
        for r in T:
            q=[c for c in r[3] if loc(c)]
            for i,c in enumerate(q):
                near=[d for d in (next((d for d in reversed(q[:i]) if d[1][:2]!=c[1][:2]),None),next((d for d in q[i+1:] if d[1][:2]!=c[1][:2]),None)) if d]
                if near: seen[c[1][:2]].append((c,near))
        for (n,st),l in seen.items():
            if len(l)<3: continue
            by=Counter(d[1][1] for _,near in l for d in near); s,k=by.most_common(1)[0]
            if s==st or k<.9*sum(by.values()): continue
            far=lambda pos:sum(miles(pos or c[1][2],d[1][2]) for c,near in l for d in near)/k; now=far(None)
            quick=sum(any(miles(c[1][2],d[1][2])>5+75*abs(c[0]-d[0])/60 for d in near) for c,near in l)
            if now<12 or quick<.6*len(l): continue
            n_=re.sub(r'\s*\(near.*','',n); best=min(((far((la,lo)),(la,lo)) for la,lo,_p in G.get(s,{}).get(key(n_),())),default=None)
            if best and best[0]>40 and max((p for _la,_lo,p in G.get(st,{}).get(key(n_),())),default=0)>=250000: continue      # a great city stays unless the other town is next door: the branch of a column leads to Los Angeles, not to the hamlet in Texas
            if best and best[0]<=.5*now: name,pos=N.get((key(n_),s),n_),best[1]; put[f'{n}, {st} > {s}']+=len(l)
            else:
                if max((p for _la,_lo,p in G.get(st,{}).get(key(n_),())),default=0)>=1000: continue      # a real town where it is: Philadelphia is not in New Jersey
                spots=[d[1][2] for _,near in l for d in near]; mid=(sorted(a for a,_ in spots)[len(spots)//2],sorted(b for _,b in spots)[len(spots)//2])
                if max(miles(mid,v) for v in spots)>12: continue
                name,pos=n_,mid; beside[f'{n}, {st} > {s}']+=len(l)
            for c,_ in l: c[1]=(name,s,pos)
    print('across the border: moved',sum(put.values()),put.most_common(40),'beside its neighbours',sum(beside.values()),beside.most_common(40))
def outliers(A,G,N,key,miles):
    """Malvern, Iowa 6:23, Chicago 6:40: a town that no train could have reached from the stop before it nor left for the one after it is another of that name, or was misread."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; put=Counter(); gone=Counter()
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        def fits(c,d,pos=None): return miles(pos or c[1][2],d[1][2])<=15+1.15*(abs(c[0]-d[0])+62)
        for r in T:
            q=[c for c in r[3] if loc(c)]
            if len(q)<4: continue
            far=[]
            for i,c in enumerate(q):
                near=[d for d in (next((d for d in reversed(q[:i]) if loc(d) and d[1][:2]!=c[1][:2]),None),next((d for d in q[i+1:] if loc(d) and d[1][:2]!=c[1][:2]),None)) if d]
                if len(near)==2:
                    if fits(c,near[0]) or fits(c,near[1]) or not fits(*near): continue
                    end=False
                else:
                    more=next((d for d in (q[2:] if not i else reversed(q[:i])) if near and loc(d) and d[1][:2] not in(near[0][1][:2],c[1][:2])),None)
                    if not near or fits(c,near[0]) or not more or fits(c,more) or not fits(near[0],more): continue
                    end=not any(loc(d) and d[1][:2]==c[1][:2] for d in q[:max(0,i-1)])
                n=re.sub(r'\s*\(near.*','',c[1][0]); k=key(n); best=[(sum(miles((la,lo),d[1][2]) for d in near),-p,s,(la,lo)) for s in G for la,lo,p in G[s].get(k,()) if all(fits(c,d,(la,lo)) for d in near)]
                if best: b=min(best); put[f'{n}, {c[1][1]} > {b[2]}']+=1; c[1]=(N.get((k,b[2]),n),b[2],b[3])
                elif not end: gone[f'{n}, {c[1][1]}']+=1; far.append(c); c[1]=n
    # a town that only one line in both books has, in a table where most names cannot be read, is a misreading as well
    often=Counter(c[1][:2] for _,_,T in A for r in T for c in r[3] if loc(c))
    for _,_,T in A:
        for r in T:
            q=[c for c in r[3] if loc(c)]
            if len(r[3])>3 and len(q)<.5*len(r[3]):
                for c in q:
                    if often[c[1][:2]]==1: gone[f'alone: {c[1][0]}, {c[1][1]}']+=1; c[1]=c[1][0]
    print('towns out of reach: moved',sum(put.values()),put.most_common(14),'left open',sum(gone.values()),gone.most_common(25))
def agree(A,G,key,miles,BIG):
    """One table lists its towns once for the trains both ways, so a town cannot lie in Kentucky for the one and in Illinois for the other: where the trips of a table differ, the place that fits the clock and the road best holds for all of them."""
    done=Counter(); show=Counter(); kept=0; nm=lambda p:key(p[0]) if isinstance(p,tuple) else key(p)
    for t,_,T in A:
        if t['mode'] not in('train','bus') or len(T)<2: continue
        at=defaultdict(lambda:defaultdict(list))
        for q in (x[3] for x in T):
            for i,c in enumerate(q):
                n=nm(c[1])
                if len(n)>2: at[n][c[1][:3] if isinstance(c[1],tuple) else None].append((q,i))
        split={n:{p for p in v} for n,v in at.items() if len(v)>1 and any(p and p[2] and r and r[2] and miles(p[2],r[2])>30 or (p is None or not p[2])!=(r is None or not r[2]) for p in v for r in v)}
        sure=lambda c:isinstance(c[1],tuple) and c[1][2] and nm(c[1]) not in split
        plan=[]      # one list of (stop, new place) for every name
        for n,ps in split.items():
            occ=[z for v in at[n].values() for z in v]; best=[]
            if len({id(q) for q,_ in occ})<2: continue
            for p in ps:
                if p is None or not p[2]: best.append((1,p)); continue
                bad=m=0
                for q,i in occ:
                    a=next((q[j] for j in range(i-1,-1,-1) if sure(q[j])),None); b=next((q[j] for j in range(i+1,len(q)) if sure(q[j])),None)
                    for z in(a,b):
                        if z: d=miles(z[1][2],p[2]); m+=d; bad+=d>12+75*abs(z[0]-q[i][0])/60
                    if a and b: bad+=miles(a[1][2],p[2])+miles(p[2],b[1][2])>1.6*miles(a[1][2],b[1][2])+40
                best.append((0 if bad==0 else 1.5 if bad<len(occ) else 2,m/len(occ),p))      # only a place that is wrong for nearly every trip is given up
            pop=lambda p:(G.get(p[1],{}).get(key(p[0])) or [(0,0,0)])[0][2] if p and p[2] else 0
            city=[z for z in best if len(z)>2 and pop(z[-1])>=100000 and z[0]<2]; best=sorted(city or best,key=lambda z:(z[0],z[1] if len(z)>2 else 0)); w=best[0]; p=w[-1]      # Los Angeles is the city, not a hamlet in Texas nearer the road
            if city and w[0]>1: continue
            lost=sum(len(v) for r,v in at[n].items() if r is None or not r[2])
            if w[0]>1 or w[0]==1 and (min(z[0] for z in best if len(z)>2)<2 or 2*lost<len(occ)) or w[0]==1 and all(r is None or not r[2] for r in ps): continue
            if t['mode']=='bus' and not(p and p[2]): continue      # the hours of the buses are misread more often than their towns
            home=BIG[n][1] if t['mode']=='bus' and n in BIG else None
            plan.append([(q[i],p) for r,v in at[n].items() if not(home and r and r[1]==home and p[1]!=home) and not(r==p or r and p and r[2] and p[2] and miles(r[2],p[2])<=30) for q,i in v])
        load=lambda:sum(len(strain(x[3],miles)) for x in T)
        def put(l):
            for c,p in l: c[1]=p if p else (c[1][0] if isinstance(c[1],tuple) else c[1])
        plan=[l for l in plan if l]
        if not plan: continue
        # all the names at once, since one wrong neighbour spoils the other; then without the name that does most harm, until the table is no worse than it was
        was={id(c):(c,c[1]) for l in plan for c,_ in l}; before=load(); parts=[(l,[was[id(c)] for c,_ in l]) for l in plan]; put([z for l in plan for z in l]); now=load(); on=list(range(len(plan)))
        while now>before and on:
            tries=[]
            for j in on:
                for c,o in parts[j][1]: c[1]=o
                tries.append((load(),j)); put(plan[j])
            now,j=min(tries); on.remove(j)
            for c,o in parts[j][1]: c[1]=o
            parts[j]=(plan[j],None)
        for l,was in parts:
            if not was: kept+=1; continue
            for (c,p),(_,old) in zip(l,was): c[2]&=~32; done['found' if p and p[2] else 'let go']+=1; show[(old[0]+', '+old[1] if isinstance(old,tuple) else old),(p[0]+', '+p[1] if p else '-')]+=1
    print('one table, one place',dict(done),'left apart',kept,show.most_common(45))
def nearly(A,G,N,key,miles):
    """Evensville, a village, for Evansville: where a city spelled almost alike lies on the road and the village does not, it is the city."""
    show=Counter(); loc=lambda c:isinstance(c[1],tuple) and c[1][2]; by=defaultdict(list)
    for s,l in G.items():
        for k,v in l.items():
            if v[0][2]>=40000 and len(k)>5: by[k[0],len(k)].append((k,s,v[0][:2]))
    one=lambda a,b:a!=b and (len(a)==len(b) and sum(x!=y for x,y in zip(a,b))==1 or abs(len(a)-len(b))==1 and any((a if len(a)>len(b) else b)[:i]+(a if len(a)>len(b) else b)[i+1:]==(b if len(a)>len(b) else a) for i in range(max(len(a),len(b)))))
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            q=[c for c in r[3] if loc(c)]
            for i,c in enumerate(q):
                k=key(c[1][0]); g=G.get(c[1][1],{}).get(k)
                if len(k)<6 or g and g[0][2]>=15000: continue
                a=next((d for d in reversed(q[:i]) if d[1][:2]!=c[1][:2]),None); b=next((d for d in q[i+1:] if d[1][:2]!=c[1][:2]),None)
                if not a or not b: continue
                way=lambda p:miles(a[1][2],p)+miles(p,b[1][2]); base=miles(a[1][2],b[1][2])
                if way(c[1][2])<1.3*base+30: continue
                o=[(way(p),n,s,p) for L in(len(k)-1,len(k),len(k)+1) for n,s,p in by.get((k[0],L),()) if one(k,n) and way(p)<1.15*base+15 and all(miles(d[1][2],p)<=15+75*abs(d[0]-c[0])/60 for d in(a,b))]
                if o: _,n,s,p=min(o); show[c[1][0]+', '+c[1][1],N.get((n,s),n.title())+', '+s]+=1; c[1]=(N.get((n,s),n.title()),s,p)
    print('nearly the city',sum(show.values()),show.most_common(25))
def daylost(A,miles):
    """Danville 10:49 PM, (Richmond 8:15 AM), Lynchburg 12:20 AM: a town off the road that costs a whole day is a connection printed in the column. It goes, and the day with it."""
    n=0; show=Counter(); loc=lambda c:isinstance(c[1],tuple) and c[1][2]
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            q=r[3]; i=1
            while i<len(q)-1:
                hit=None
                for w in(1,2,3):
                    if i+w>=len(q) or not loc(q[i-1]) or not loc(q[i+w]): continue
                    a,b=q[i-1],q[i+w]; mid=q[i:i+w]; dt=b[0]-a[0]; days=(dt-1)//1440
                    if days<1 or not all(loc(c) for c in mid): continue
                    d=miles(a[1][2],b[1][2]); left=dt-1440*days
                    if d<=12+70*left/60 and left<=60+60*d/20 and all(miles(a[1][2],c[1][2])+miles(c[1][2],b[1][2])>1.3*d+40 for c in mid) and len(q)-w>=3: hit=(w,days); break
                if hit:
                    w,days=hit; show[q[i][1][0]+', '+q[i][1][1]]+=1; del q[i:i+w]; n+=1
                    for c in q[i:]: c[0]-=1440*days
                else: i+=1
    print('a day lost to a connection',n,show.most_common(25))
# words that make another place of a town: Potterville Jct. is not Potterville
APART=set('junction junc jn jctn jctr junct jct jet jnct road rd street st avenue ave blvd store school college corner corners cor crossing xing center centre camp field airport hotel hospital plant farm ferry bridge courts inn county line limits yard yards siding spur park club company factory mill mills mine mines base lake river creek beach bay point island springs valley hill hills heights grove falls ridge harbor city town village north south east west no so n s e w new old upper lower mount fort port church hall gap gate ranch tower shops summit landing cove dam pass wye'.split())
def foreign(A,N,key):
    """Akrona, Bostona, Portlando, Kento: what other languages call these cities, listed with them on the map, let a misread name through as if it were right. A second name a letter or two off the first is that first one."""
    from rapidfuzz import fuzz
    show=Counter()
    for _,_,T in A:
        for r in T:
            for c in r[3]:
                if not isinstance(c[1],tuple) or c[1][2] is None or c[1][1] in('MX','QC'): continue
                k=key(c[1][0]); n=N.get((k,c[1][1])); m=n and key(n)
                if n and m!=k and m[:1]==k[:1] and abs(len(m)-len(k))<=2 and fuzz.ratio(m,k)>=85: show[c[1][0]+' > '+n]+=1; c[1]=(n,c[1][1],c[1][2])
    print('foreign names of cities',sum(show.values()),show.most_common(30))
ENDS=set('s y e n a o on ia ton ham dam den ley ly ry er land ing an ie um en us or age ell in is al ett'.split())-{'us'}
SMEAR=re.compile(r'(?i)^[^a-z]*[alrvieoytxkzscujh.\d\W]{1,6}$')
def between(A,G,N,key,miles):
    """'Fultonolve', 'Jopmnoerve', 'Jeiferson': no town on the map. Other trains stop between the same two neighbours, and one of those stops is spelled much like it; or it is a town
    of the map, on the way and in time, with the 'lv' or 'ar' beside it read as letters of its name. Two lines of one stop that are spelled alike are that stop."""
    from rapidfuzz import fuzz
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; beside=defaultdict(Counter); show=Counter(); st=Counter(); level=lambda k:k.replace('rn','m').replace('ii','u').replace('vv','w').translate(str.maketrans('l105qchuv','iiosgebny'))
    for t,_,T in A:
        for r in T:
            q=[c for c in r[3] if loc(c)]; u=[c for i,c in enumerate(q) if not i or c[1][:2]!=q[i-1][1][:2]]
            for i,c in enumerate(u):
                for d in u[max(0,i-3):i]+u[i+1:i+4]: beside[c[1][:2]][d[1]]+=1
    marks=lambda n:{ {'jct':'junction','jet':'junction','jnct':'junction','junc':'junction','jn':'junction','jctn':'junction','jctr':'junction','junct':'junction','rd':'road','centre':'center'}.get(w,w) for w in re.findall(r'[a-z]+',n.lower())}&APART
    def forms(n):      # the name, and what is left of it without letters that a small 'ar', 'lv' or a time beside it can have become
        out=[(n,0)]; w=re.sub(r'^\W*(?:\d[\d\s#.:]*)?(?:[A-Za-z]{1,2}\W+){0,2}(?:(?!Mc|De|La|Le|Du|O)[A-Z][A-Za-z]?)?(?=[A-Z][a-z]{3})','',n,flags=0) if not re.match(r'(?i)\W*(mt|ft|st|la|le|el|de|du|no|so|n|s|e|w|new)\b',n) else n
        if w!=n and len(key(w))>3: out.append((w,1))
        for b in {n,w}:
            b=b.rstrip(' .,*^-')
            for i in range(1,7):
                if re.fullmatch(r'(?i)(vale|ville|ver|very|vly|xie|view|ry|ary|rly)',b[-i:]) or re.search(r' [A-Z][a-z]{3,}$',b) and b[-i-1:-i].isspace() and i>4: continue
                if len(b)-i>3 and SMEAR.match(b[-i:]) and re.search(r'(?i)[vrxz.\d]|^.$',b[-i:]) and b[-i-1].isalpha(): out.append((b[:-i],1))
                elif i<4 and len(b)-i>5 and b[-i:].isalpha() and b[-i:].lower() not in ENDS and key(b) not in real: out.append((b[:-i],1))
        return out
    memo={}; keys={}; states=defaultdict(list); [states[k].append(s) for s,g in G.items() for k in g]; clear=Counter(); real=defaultdict(int)      # names that are right somewhere: Cortland is not a misread Portland
    for (k,s),n in N.items():
        if key(n)==k: real[k]=max(real[k],max((g[2] for g in G.get(s,{}).get(k,())),default=-1)+1)
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        v=1.25 if t['mode']=='train' else .9
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if loc(c): continue
                n,own=(c[1][0],c[1][1]) if isinstance(c[1],tuple) else (re.split(r',\s*[A-Z(]|\(',c[1])[0],None); k=key(n)
                if len(k)<4 or re.search(r'&|\d.*\b(st|ave)\b',n.lower()): continue
                a=next((d for d in reversed(q[:i]) if loc(d)),None); b=next((d for d in q[i+1:] if loc(d)),None)
                if not a and not b: continue
                if 'ditto' in k:
                    if a and c[0]-a[0]<=60: show[n,a[1][0],a[1][1]]+=1; c[1]=a[1]; c[2]&=~32; st['ditto']+=1
                    continue
                z=(n,own,a and a[1],b and b[1],a and (c[0]-a[0])//5,b and (b[0]-c[0])//5,v)
                if z not in memo:
                    F=forms(n); mk=marks(n); can=Counter(); here=[d for d in(a,b) if d]; got=[]
                    if a and b: x,y=beside[a[1][:2]],beside[b[1][:2]]; can=Counter({p:min(x[p],y[p]) for p in x if p in y})
                    else: can=Counter(beside[here[0][1][:2]])
                    ok=lambda p:all(miles(d[1][2],p)<=6+v*(abs(d[0]-c[0])+4) for d in here) and (len(here)<2 or miles(a[1][2],p)+miles(p,b[1][2])<=1.3*miles(a[1][2],b[1][2])+8)
                    for d in here:
                        if abs(d[0]-c[0])<=90: can[d[1]]+=0      # arrives and leaves
                    KF=[(key(w),level(key(w)),e) for w,e in F]; sure=key(n) in real
                    for p in can:
                        if own and p[1]!=own and p[:2] not in((d[1][:2]) for d in here) and can[p]<2 or not ok(p[2]): continue
                        g=keys.get(p[0]) or keys.setdefault(p[0],key(p[0]))
                        if sure and abs(len(g)-len(k))>1 or marks(p[0])!=mk: continue
                        lg=level(g); f=max(max(fuzz.ratio(w,g),fuzz.ratio(l,lg))-4*e for w,l,e in KF)
                        if sure and f<96: continue
                        if halves(k,g): continue      # St. André is not St. Antoine
                        if f<84 and level(g[:1])!=level(k[:1]): continue
                        got.append((f+min(3,can[p]),p,'beside'))
                    if not own or len(F)>1:      # the map itself, for a name that is whole once the smear is off
                        near={d[1][1] for d in here}|({own} if own else set())
                        for w,e in F if key(n) not in real else ():
                            if not e or marks(w)!=mk: continue
                            for s in states.get(key(w),()):
                                if own and s!=own or len(here)<2 and s not in near: continue
                                for g in G[s][key(w)][:4]:
                                    if g[2]>=0 and ok(g[:2]): got.append(((90 if s in near else 84)+min(5,len(key(w))-4)+min(4,g[2]/5000),(N.get((key(w),s),w),s,tuple(g[:2])),'map'))
                    got.sort(key=lambda x:-x[0]); memo[z]=None
                    if got:
                        top=got[0]; other=next((x for x in got if x[1][:2]!=top[1][:2]),None); need=(77 if a and b else 81)+(6 if len(k)<6 else 0)
                        if top[0]>=need and (not other or top[0]-other[0]>=6): memo[z]=top
                    if not memo[z] and k not in real:      # nowhere near: at least its name is put right
                        w=max((w for w,e in F if e and marks(w)==mk and len(key(w))>5 and re.fullmatch(r"[A-Za-z .'-]*[a-z]{3}",w) and re.match(re.escape(w)+r'[A-Za-z.\d]',n) and re.search(r'(?i)(lv|ve|ar|zo|xo|r|oar|tv|xt?v)$',n.strip()) and real.get(key(w),0)>3000),key=len,default=None)
                        if w: memo[z]=(0,(w.strip(' .,*^-'),own,None),'name only')
                if memo[z] and memo[z][2]=='name only': p=memo[z][1]; clear[n,p[0]]+=1; c[1]=p if own else p[0]; st['name only']+=1
                elif memo[z]: f,p,how=memo[z]; show[n,p[0],p[1],round(f)]+=1; c[1]=p; c[2]&=~32; st[how]+=1; c[3]=(n.strip(),0) if t['mode']=='bus' and not c[3] and n.lower().startswith(p[0].lower()) and re.search(r' [A-Z][a-z]{4,}$',n.strip()) else c[3]
    print('between neighbours',dict(st),show.most_common(30),clear.most_common(40)); return show
LABEL=re.compile(r"(?i)\b(sts?|stk|star|street|streetar|ave?s?|avear|aver|avenue|blvd|boulevard|square|plaza|broadway|pkwy|parkway|city limits?)\b|\d(st|nd|rd|d|th)\b|\w\W*&\W*\w|\b(depot|dep|dpt|depotar|terminal|term|termar|ter|sta|station|bus c\w{2,5}|hotel)\b|\b(grey|greyhound|trailways|trlwys)\b")
NOTCITY=re.compile(r"(?i)\b(service|ser|serv|filling|gas|naval|army|air\w*|ordnance|supply|arsenal|inn|key|post|cafe|garage|county|state|industry|j[ceu]?n?t|junc\w*|jet|store|school|checking|san|sanat\w*|road|rd|cor|cors|corners?|camp|fort|ft|park|park\w*|lodge|ranch|farm|rest|restaurant|college|univ\w*|hosp\w*|line|xing|crossing|route|lake|beach|bay|point|springs)\b|\bs\.? ?s\b|^coach & four|^\W*(st|ste|mt)\b\W*(?!.*\b(st|ave?|depot|ter\w*)\b)")
CORNER=re.compile(r"(?i)\b(sts?|stk|street|ave?|avenue|blvd|boulevard|broadway)\b|\d(st|nd|rd|d|th)\b|\w\W*&\W*\w")
def depots(A,G,N,key,miles,label,BIG):
    """What a bus passes before the first town of its table, or after the last, is in the city it comes from or goes to: 'Natl. Trailways Depot, Union Bus Depot, 63rd Street, 79th Street, 92nd Street, Hammond' under the
    heading CHICAGO-... is Chicago to the last. The city is the one the name itself has, or the one every other table gives this address, or the one in the heading of the table that lies in reach."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; name=lambda c:c[1][0] if isinstance(c[1],tuple) else c[1]; st=Counter(); show=Counter(); pop=lambda p:max((g[2] for g in G.get(p[1],{}).get(key(p[0]),())),default=0)
    neat=lambda n:re.sub(r'(?i)\bstk?(ar|r)?\b(?=\W*$)','St',re.sub(r'(?i)\W+(n\.? ?i\.?(ar)?|\([a-z]?\)?|ar|lv)\W*$','',re.sub(r"^\W*(?:(?:[Ll]v?p?|A[rR]?|Tv|T\.c)\b\W+)+(?=\w{2})",'',n)))
    def word(n):
        w=re.sub(r'[^a-z0-9& ]',' ',neat(n).lower()); w=' '.join({'grey':'greyhound','term':'terminal','ter':'terminal','termar':'terminal','penn':'pennsylvania','cap':'capitol','capital':'capitol','natl':'national','nat':'national','dep':'depot','dpt':'depot','sta':'station','street':'st','avenue':'ave','av':'ave','and':'&','sts':'st'}.get(x,x) for x in w.split()); return re.sub(r'\b(\d+)(st|nd|rd|d|th)\b',r'\1',w)
    vote=defaultdict(Counter)
    for t,_,T in A:
        if t['mode']!='bus': continue
        for r in T:
            for c in r[3]:
                if loc(c) and len(c)>3 and c[3]: vote[word(c[3][0])][c[1]]+=1
    known={}; NY=('New York','NY',tuple(G['NY']['newyork'][0][:2]))
    for w,v in vote.items():
        p,n=v.most_common(1)[0]
        if n>=5 and n>=.8*sum(v.values()) and len(re.sub(r'\b(union|bus|depot|terminal|station|greyhound|trailways|central|hotel|st|ave|main|city|limits)\b|\W','',w))>3 and pop(p)>=40000: known[w]=p
    def town(k,S,least=0):      # the towns of that name in these states, or the city everyone knows
        out=[(N.get((k,s),k.title()),s,tuple(G[s][k][0][:2])) for s in S if G.get(s,{}).get(k) and G[s][k][0][2]>=least]
        if k in BIG and BIG[k][1] not in S and G.get(BIG[k][1],{}).get(k): out.append((BIG[k][0],BIG[k][1],tuple(G[BIG[k][1]][k][0][:2])))
        return [NY if p[1]=='NY' and key(p[0]) in('newyorkcity','manhattan','thebronx','bronx') else p for p in out]
    generic=re.compile(r'(?i)\W*\b(union|central|bus|greyhound|grey|trailways|trlwys|coach|terminal|term|ter|depot|dep|dpt|station|sta|hotel)\b.*$'); calls=defaultdict(list)
    def itself(n,S,ds,far=False):      # 'Charlotte Bus Station', 'N. Toronto Term.', 'Cleveland E. 107th St.'
        n=neat(n); w=([] if CORNER.search(n) else [re.sub(r'(?i)^(n|s|e|w|no|so|north|south|east|west|uptown|downtown)\b\W*','',generic.sub('',n))])+([m[1]] if (m:=re.match(r'([A-Z][a-z]{4,}) [EWNS]\. ?\d',n)) else [])
        for v in w:
            if len(key(v))<=4 or re.search(r'\d|&',v) or key(v) in('burlington','rockisland','reading','santafe','erie','wabash','lackawanna','pennsylvania','milwaukee','continental','georgia','seaboard','frisco','union') and not re.search(r'(?i)\bbus\b',n): continue      # the depot of the Burlington, in Sioux City
            for p in town(key(v),S,2500):
                if all(miles(p[2],d[1][2])<=9+.95*abs(d[0]-c_[0]) for c_,d in ds) or far and key(v) in far and pop(p)>=2500: return p
    for t,_,T in A:
        if t['mode']!='bus': continue
        head=[k for k in(key(w) for w in re.split(r'\s*(?:-|–|—|,|/|&|\bto\b|\bvia\b|\band\b)\s*',t.get('title') or '',flags=re.I)) if len(k)>3]
        for r in T:
            q=r[3]; plain=[i for i,c in enumerate(q) if loc(c) and not(len(c)>3 and c[3])]; city=lambda c:LABEL.search(name(c)) and not NOTCITY.search(re.sub(r"(?i)\bpost\W*(?=office)",'',name(c)))
            if not any(not loc(c) and city(c) for c in q): continue
            S={c[1][1] for c in q if loc(c)}; a,b=(plain[0],plain[-1]) if plain else (len(q),-1); got=[]
            ok=lambda p,c,ds:all(miles(p[2],d[1][2])<=9+.95*abs(d[0]-c[0]) and miles(p[2],d[1][2])>=.15*abs(d[0]-c[0])-6 for d in ds)
            for lo,hi,side in((0,a,'start'),(b+1,len(q),'end')) if plain else ((0,len(q),'all'),):
                run=q[lo:hi]; end=[q[a]] if side=='start' else [q[b]] if side=='end' else []; todo=[c for c in run if not loc(c) and city(c)]
                if not todo: continue
                near=min(todo,key=lambda c:abs(c[0]-end[0][0])) if end else todo[0]; best=None
                if end and abs(near[0]-end[0][0])>240: continue
                said=[known[word(name(c))] for c in todo if word(name(c)) in known]; said=[p for p in said if ok(p,near,end)]
                held=[c[1] for c in run if loc(c) and pop(c[1])>=25000 and end and c[1][:2]!=end[0][1][:2]]; first=head[:1] if side=='start' else head[-1:]
                names=[p for c in todo if (p:=itself(name(c),S,[(c,d) for d in end],head))]; inside=[p for c in todo for k in head if len(k)>5 and k in key(name(c)) for p in town(k,S) if ok(p,near,end)]
                if names or inside: best=(names+inside)[0]; why='its name'
                elif said: best=Counter(said).most_common(1)[0][0]; why='address'
                elif held: best=Counter(held).most_common(1)[0][0]; why='beside'
                elif any(word(name(c)) in known for c in todo): continue
                elif not end:
                    O=[p for k in head if k in BIG for p in town(k,())]
                    if O and sum(bool(CORNER.search(name(c))) for c in run)*2>len(run): best=O[0]; why='heading'
                elif end:
                    nxt=next((q[i] for i in(plain if side=='start' else plain[::-1]) if miles(q[i][1][2],end[0][1][2])>4),None); onward=lambda p:not nxt or miles(p[2],nxt[1][2])>miles(p[2],end[0][1][2])-3      # the bus does not turn round
                    O=[(pop(p)*(4 if k in first or k in head[-1:]+head[:1] else 1)*(3 if k in BIG else 1),p) for k in head for p in town(k,S) if (p[:2]!=end[0][1][:2] or abs(near[0]-end[0][0])<=20) and pop(p)>=2500 and ok(p,near,end) and onward(p)]
                    if O: best=max(O)[1]; why='heading'
                if not best: continue
                for c in run:
                    if loc(c) and not(best[:2]!=c[1][:2] and end and c[1][:2]==end[0][1][:2] and len(c)>3 and c[3] and CORNER.search(c[3][0]) and not NOTCITY.search(c[3][0]) and pop(best)>=3*pop(c[1])): continue
                    if not loc(c) and (not city(c) or abs(c[0]-near[0])>75): continue
                    show[why,neat(c[3][0] if loc(c) else name(c)),best[0],best[1]]+=1; st[why]+=1; c[3]=c[3] if loc(c) else (label(neat(name(c))),0); c[1]=best; c[2]&=~32; got.append(c)
            for i,c in enumerate(q):      # on the way: the address is known, the name has the town in it, or a big city is minutes away
                if loc(c) or not city(c): continue
                n=name(c); d=[x for x in(next((x for x in reversed(q[:i]) if loc(x)),None),next((x for x in q[i+1:] if loc(x)),None)) if x]
                if not d: continue
                p=known.get(word(n)); why='address'
                if p and not ok(p,c,d): p=None
                if not p: p=itself(n,{x[1][1] for x in d},[(c,x) for x in d]); why='its name'
                if not p and CORNER.search(n):
                    O=[(pop(x[1]),x[1]) for x in d if abs(x[0]-c[0])<=30 and pop(x[1])>=100000 and all(miles(x[1][2],y[1][2])<=9+.95*(abs(y[0]-c[0])+10) for y in d)]
                    if O: p=max(O)[1]; why='beside'
                if p: show[why,neat(n),p[0],p[1]]+=1; st[why]+=1; c[3]=(label(neat(n)),0); c[1]=p; c[2]&=~32; got.append(c)
            for c in q:
                n=c[3][0] if loc(c) and len(c)>3 and c[3] else name(c) if not loc(c) and city(c) else None
                if n and len(re.sub(r'\b(union|bus|depot|terminal|station|greyhound|trailways|central|hotel|main)\b|\W','',word(n)))>3: calls[t['operator'],word(n)].append((c,q,n,any(c is g for g in got)))
            for town_ in {c[1][:2] for c in got}:
                mine=[c for c in got if c[1][:2]==town_]; other=[c for c in q if loc(c) and c[1][:2]==town_ and not any(c is g for g in got)]; end=None if other else mine[-1] if mine[-1] is q[-1] or mine[0] is not q[0] else mine[0]
                for c in mine:
                    if c is not end: c[2]|=128
    for (op,w),L in calls.items():      # one address of one company is in one city
        v=Counter(c[1] for c,_,_,_ in L if loc(c)); top=v.most_common(1)
        if not top or top[0][1]<3 or top[0][1]<.6*sum(v.values()): continue
        p=top[0][0]
        for c,q,n,mine in L:
            if loc(c) and (not mine or c[1]==p): continue
            i=next(i for i,x in enumerate(q) if x is c); d=[x for x in(next((x for x in reversed(q[:i]) if loc(x)),None),next((x for x in q[i+1:] if loc(x)),None)) if x]
            if all(miles(p[2],x[1][2])<=9+.95*abs(x[0]-c[0]) for x in d): c[1]=p; c[3]=(label(neat(n)),0); c[2]=c[2]&~32|128*any(loc(x) and x[1]==p for x in q if x is not c); st['the same elsewhere']+=1; show['same',n,p[0],p[1]]+=1
    print('depots',dict(st),show.most_common(60)); return show
def around(q,i,loc):
    """the nearest placed stops before and after a stop"""
    return [x for x in(next((x for x in reversed(q[:i]) if loc(x)),None),next((x for x in q[i+1:] if loc(x)),None)) if x]
ABBR={'ala':'AL','ariz':'AZ','ark':'AR','cal':'CA','calif':'CA','colo':'CO','conn':'CT','del':'DE','fla':'FL','ga':'GA','ida':'ID','ill':'IL','ind':'IN','iowa':'IA','ia':'IA','kan':'KS','kans':'KS','ky':'KY','la':'LA','me':'ME','md':'MD','mass':'MA','mich':'MI','minn':'MN','miss':'MS','mo':'MO','mont':'MT','neb':'NE','nebr':'NE','nev':'NV','ohio':'OH','okla':'OK','ore':'OR','oreg':'OR','pa':'PA','penn':'PA','penna':'PA','tenn':'TN','tex':'TX','utah':'UT','vt':'VT','va':'VA','wash':'WA','wis':'WI','wyo':'WY','ont':'ON','que':'QC','nh':'NH','nj':'NJ','nm':'NM','ny':'NY','nc':'NC','nd':'ND','nb':'NB','ns':'NS','sc':'SC','sd':'SD','wva':'WV','ri':'RI','dc':'DC'}
def misread(A,G,N,key,miles,BIG,alike):
    """Names still without a town, held against every town of the map that lies between the two stops beside them, in time: 'Springfleld', 'Manstield'. Or a town with other print around it: 'Archicago, Ill(94)ly', 'Tv Tallahassee, Fla$br'."""
    from rapidfuzz import fuzz
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=Counter(); grid=defaultdict(list); real=set(); memo={}
    for s,g in G.items():
        for k,v in g.items():
            real.add(k)
            for la,lo,p in v[:3]:
                if len(k)>4: grid[int(la*2),int(lo*2)].append((k,s,(la,lo),p))
    STATE=re.compile(r"(?i)\W+(ala|ariz|ark|calif|cal|colo|conn|del|fla|ga|ida|ill|ind|iowa|ia|kans?|ky|la|me|md|mass|mich|minn|miss|mo|mont|nebr?|nev|ohio|okla|ore|oreg|penna?|pa|tenn|tex|utah|vt|va|wash|wis|wyo|ont|que|n\W?[hjmycdbs]|s\W?[cd]|w\W?va|r\W?i|d\W?c|d\W+f)\b.*$")
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        v=1.15 if t['mode']=='train' else .85
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if loc(c): continue
                n,own=(c[1][0],c[1][1]) if isinstance(c[1],tuple) else (c[1],None); n=re.sub(r'(?i)^(no|so)\. ',lambda m:'North ' if m[1].lower()=='no' else 'South ',n); k=key(n); d=around(q,i,loc)
                if not d or len(k)<5: continue
                z=(n,own,tuple((x[1],abs(x[0]-c[0])//4) for x in d))
                if z not in memo:
                    memo[z]=None; got=[]; bare=STATE.sub('',n); m=STATE.search(n); said=ABBR.get(re.sub(r'\W','',m[1]).lower()) if m else None; kb=key(re.sub(r'\(.*?(\)|$)|[^\w .\'-].*$','',bare)); kb=kb if len(kb)>4 else k
                    ok=lambda p,slack=5:all(miles(p,x[1][2])<=slack+v*(abs(x[0]-c[0])+3) for x in d) and (len(d)<2 or miles(p,d[0][1][2])+miles(p,d[1][1][2])<=1.3*miles(d[0][1][2],d[1][1][2])+8)
                    side=NOTCITY.search(n) or CORNER.search(n) or re.search(r'(?i)\b(x|xing|cross\w*|road\w*|bridge|creek|mountain|jct|jn|jun\w*|pont|pk|yards?|barns?|co|county|line|p\.? ?o)\b(?!\w)',bare) and not re.search(r'(?i)\bp\.? ?o\b',bare)
                    if kb not in real and k not in real and not side:
                        la,lo=d[0][1][2]; near={(key(x[1][0]),x[1][1]) for x in d}; R=2 if len(d)>1 and miles(d[0][1][2],d[1][1][2])<90 else 3
                        # no town outside this box can be near enough: far quicker to see than the distance itself
                        far=[(x[1][2],5+v*(abs(x[0]-c[0])+3)) for x in d]; turn=.99*math.cos(math.radians(min(85,max(abs(p[0])+m/69 for p,m in far))))
                        a0,a1=max(p[0]-m/69 for p,m in far),min(p[0]+m/69 for p,m in far); o0,o1=max(p[1]-m/69/turn for p,m in far),min(p[1]+m/69/turn for p,m in far)
                        for a in range(max(int(la*2)-R,int(a0*2)),min(int(la*2)+R,int(a1*2))+1):
                            for o in range(max(int(lo*2)-R,int(o0*2)),min(int(lo*2)+R,int(o1*2))+1):
                                for k2,s,p,pop in grid.get((a,o),()):
                                    if not(a0<=p[0]<=a1 and o0<=p[1]<=o1) or abs(len(k2)-len(kb))>2 or said and s!=said or not ok(p): continue
                                    f=100 if alike(k2)==alike(kb) else max(fuzz.ratio(k2,kb),fuzz.ratio(alike(k2),alike(kb))-2)
                                    if f<80 or halves(kb,k2) or alike(k2[0])!=alike(kb[0]) and f<88: continue
                                    got.append((f+(2 if pop>1000 else 1 if pop>=0 else -2)+(1 if s==own else 0)-(4 if (k2,s) in near else 0),(N.get((k2,s),k2.title()),s,p),'misread letters'))
                        need=(86 if len(kb)>7 else 87 if len(kb)>5 else 90)+(0 if len(d)>1 else 4)
                        got=[g for g in got if g[0]>=need]
                    if not got and not side and (kb not in real or bare!=n or k!=kb):      # a town inside other print
                        w=re.findall(r"[A-Za-z][A-Za-z.'-]*",re.sub(r'(?<=[a-z])(?=[A-Z])',' ',bare)); S={x[1][1] for x in d}|({own} if own else set())
                        for a in range(len(w)):
                            for b in range(a+1,min(len(w),a+3)+1):
                                left=''.join(w[:a]+w[b:]); x=' '.join(w[a:b]); kx=key(x)
                                if len(left)>7 or any(y.lower().strip('.') in('north','south','east','west','new','old','mount','fort','port','no','so') for y in w[:a]+w[b:]) or any(len(y)>4 and y.lower() not in('table','arrive','leave') for y in w[:a]+w[b:]): continue
                                for cut in(0,1,2,3) if a==0 and len(kx)>8 else (0,):
                                    y=kx[cut:]
                                    if len(y)<6: continue
                                    for s in ({said} if said else S|({BIG[y][1]} if y in BIG else set())):
                                        for g in G.get(s,{}).get(y,())[:3]:
                                            if g[2]>=(3000 if cut or left or bare!=n else 0) and ok(g[:2],9): got.append((len(y)*2-cut*2+min(6,max(0,g[2])/20000),(N.get((y,s),x),s,tuple(g[:2])),'other print around it'))
                    if got:
                        got.sort(key=lambda g:-g[0]); o=next((g for g in got if g[1][:2]!=got[0][1][:2] and miles(g[1][2],got[0][1][2])>3),None)
                        if not o or got[0][0]-o[0]>=4: memo[z]=got[0]
                if memo[z]: f,p,how=memo[z]; c[1]=p; c[2]&=~32; st[how]+=1; show[how,n,p[0],p[1],round(f)]+=1
    print('misread names',dict(st),show.most_common(40)); return show
def wide(A,G,N,key,miles,files,CA):
    """Crossings, churches, camps, stores and stations that the map has, but not as towns. Only between two stops, and only where the clock agrees with both; the name must be the same."""
    import pickle,hashlib,os
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=Counter(); W=defaultdict(list); name=lambda c:c[1][0] if isinstance(c[1],tuple) else re.sub(r',\s*[A-Z]{2}$','',c[1])
    def full(n):
        n=re.sub(r'(?i)\b(jct|jet|jnct|junc|jn|junct)\b\.?','Junction',n); n=re.sub(r'(?i)\bcor(s|n?rs)?\b\.?','Corners',n); n=re.sub(r"(?i)\b(x|cross) ?-?(r(oa)?ds?)\b\.?",'Crossroads',n); return re.sub(r'(?i)\b(xing|crsg|crsng)\b\.?','Crossing',n)
    forms=lambda n:{key(n),key(full(n)),key(re.sub(r'(?i)\bcorners\b','Corner',full(n)))}
    ask={}
    for t,_,T in A:
        for r in T:
            for c in r[3]:
                if not loc(c) and t['mode'] in('train','bus'): n=name(c); ask[n]=ask.get(n) or {k for k in forms(n) if len(k)>3}
    need=set().union(*ask.values()) if ask else set(); skip={'ADM1','ADM2','ADM3','ADM4','STM','STMS','WLL','OILF','MN','CNL','RESF','TRL','CMTY'}
    f=files[0].parent/'wide.tsv'; src=[x.stat().st_mtime for x in files]
    if not f.exists() or f.stat().st_mtime<max(src):      # once: the parts of the map files that are asked for here
        o=[]
        for x in files:
            for l in open(x,encoding='utf8'):
                v=l.split('\t'); s=v[10] if x.stem=='US' else CA.get(v[10]) if x.stem=='CA' else 'MX'
                if s and v[7] not in skip and v[6] in 'PLSTRHV' and len(k:=key(v[1]))>3: o.append(f'{k}\t{s}\t{float(v[4]):.3f}\t{float(v[5]):.3f}\t{v[6]}\t{v[1]}\n')
        tmp=f.with_suffix('.tmp'); tmp.write_text(''.join(o),encoding='utf8'); os.replace(tmp,f)
    for l in open(f,encoding='utf8'):
        k=l[:l.index('\t')]
        if k in need: _,s,a,b,cl,nm=l.rstrip('\n').split('\t'); nm=re.sub(r' \(.*','',nm); W[k].append((s,(float(a),float(b)),cl,nm))
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        v=1. if t['mode']=='train' else .75
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if loc(c): continue
                n=name(c); d=around(q,i,loc)
                if len(d)<2 or LABEL.search(n) and not re.search(r'(?i)\b(junction|jct)\b',n) or n not in ask: continue
                own=c[1][1] if isinstance(c[1],tuple) else None; L=miles(d[0][1][2],d[1][1][2]); got=[]
                if L>110 or not -5<=c[0]-d[0][0]<=200 or not -5<=d[1][0]-c[0]<=200: continue
                for k in ask[n]:
                    for s,p,cl,nm in W.get(k,()):
                        x,y=miles(p,d[0][1][2]),miles(p,d[1][1][2])
                        if x<=3+v*(c[0]-d[0][0]+4) and y<=3+v*(d[1][0]-c[0]+4) and x+y<=1.25*L+5: got.append((x+y+('PLSRTVH'.index(cl))*.5+(3 if own and s!=own else 0),s,p,nm))
                if not got: continue
                _,s,p,nm=min(got); k=key(nm); G.setdefault(s,{}).setdefault(k,[(p[0],p[1],-1)]); N.setdefault((k,s),nm); c[1]=(N[k,s],s,p); c[2]&=~32; st['on the map after all']+=1; show[n,nm,s]+=1
    print('wide map',dict(st),show.most_common(30)); return show
def statewide(A,G,key,BIG):
    """A small place no map has, between two stops of one state, is in that state. Not if the state has a town of that name elsewhere: the two would become one."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=Counter()
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if isinstance(c[1],tuple): continue
                n=c[1].strip(); w=re.findall(r'[A-Za-z]+',n)
                if len(n)<4 or not n[0].isupper() or re.search(r'[\d{}\[\]#;:*?&(),"]|\b[A-Z]{2}$',n) or LABEL.search(n) or re.match(r'(Lv|Ar)[a-z.]',n) and not re.match('Ar[a-z]{3}',n) or n.lower().strip('.') in ABBR or not any(len(x)>2 for x in w) or not re.search('[aeiouy]',n[1:]): continue
                d=around(q,i,loc); far=[x for x in d if abs(x[0]-c[0])<=60]
                if len(d)==2 and len(far)==2 and d[0][1][1]==d[1][1][1] or len(d)==1 and far and abs(d[0][0]-c[0])<=25:
                    if key(n) in G.get(d[0][1][1],()) or key(n) in BIG: continue
                    c[1]=(n,d[0][1][1],None); st['in the state of its neighbours']+=1; show[n,c[1][1]]+=1
    print('state',dict(st),show.most_common(25)); return show
def apart(A,key,miles):
    """'Kama, ON' printed between two towns of Idaho is not the Kama of Ontario that another table has: a place is its name and its state, so the two would become one. Where the known place fits the stops beside it, it is that one; if not, the state is left off."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; at=defaultdict(Counter); st=Counter(); show=Counter()
    for t,_,T in A:
        for r in T:
            for c in r[3]:
                if loc(c): at[key(c[1][0]),c[1][1]][c[1]]+=1
    for t,_,T in A:
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if not isinstance(c[1],tuple) or loc(c) or (key(c[1][0]),c[1][1]) not in at: continue
                d=around(q,i,loc)
                fit=[p for p,_ in at[key(c[1][0]),c[1][1]].most_common() if d and all(miles(p[2],x[1][2])<=5+1.1*(abs(x[0]-c[0])+4) for x in d) and (len(d)<2 or miles(p[2],d[0][1][2])+miles(p[2],d[1][1][2])<=1.4*miles(d[0][1][2],d[1][1][2])+8)]
                if fit: c[1]=fit[0]; st['known place']+=1
                elif d and sum(at[key(c[1][0]),c[1][1]].values())<40: show[c[1][:2]]+=1; c[1]=c[1][0]; st['another of that name']+=1
    print('apart',dict(st),show.most_common(20))
def namesake(A,G,key,miles,BIG):
    """Houston 2 AM, San Antonio 10 AM, El Paso 2:35 PM: too late for the city, so the hamlet of that name in New Mexico was taken. With the hour half a day earlier it is the city."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; show=Counter()
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            q=r[3]
            for i in range(1,len(q)-1):
                a,c,b=q[i-1],q[i],q[i+1]
                if not(loc(a) and loc(c) and loc(b)): continue
                k=key(c[1][0]); g=BIG.get(k)
                if not g or g[1]==c[1][1]: continue
                o=(G.get(g[1],{}).get(k) or [None])[0]; own=(G.get(c[1][1],{}).get(k) or [(0,0,0)])[0][2]
                if not o or o[2]<100000 or own>2000: continue
                p=(o[0],o[1]); d,e=miles(a[1][2],p),miles(p,b[1][2])
                if d+e>1.3*miles(a[1][2],b[1][2])+20 or d<60 or e<60: continue
                for h in(0,-720,720):
                    x,y=c[0]+h-a[0],b[0]-c[0]-h
                    if x>0 and y>0 and 13<=60*d/x<=75 and 13<=60*e/y<=75: show[c[1][:2],g[1],h]+=1; c[1]=(c[1][0],g[1],p); c[0]+=h; break
    print('the city, not its namesake',sum(show.values()),show.most_common(20))
def beside(A,G,key,miles):
    """Galesburg 1:05, Jacksonville 3:20, Franklin 3:45: the Jacksonville in Illinois, not the one in Florida. A town that no vehicle reaches from the stops beside it in the time printed, where a town of the same name lies by the line.
    Where it is printed twice, when the bus comes in and when it goes on, the stops beside it are those of the next towns; and both lines are moved. A town of which only the state was known would get the place of the best known one of that name
    in the end, Santa Ana in Sonora for the one near Puebla: it gets that here, so that it is tested like all others, and has no place if no town of the name fits. Jacksonville 12:10, Woodson 12:24: a whole day had been put between the two to make Florida possible. The time counts as printed, and the day goes with the town; but only to a town of some size, since a through bus may well be a day under way from St. Louis."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; show=Counter(); ANY=defaultdict(list)
    for s in G:
        for k in G[s]: ANY[k].append(s)
    use=defaultdict(Counter); bare=set(); open_=Counter()
    for _,_,T in A:
        for r in T:
            for c in r[3]:
                if loc(c): use[key(c[1][0]),c[1][1]][c[1][2]]+=1
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            for c in r[3]:
                if isinstance(c[1],tuple) and c[1][2] is None and (o:=use.get((key(c[1][0]),c[1][1]))): c[1]=(*c[1][:2],o.most_common(1)[0][0]); bare.add(id(c))
        top=1.3 if t['mode']=='train' else .9      # miles a minute, with an hour to spare for a zone
        for r in T:
            q=[c for c in r[3] if loc(c)]
            if len(q)<2: continue
            for i,c in enumerate(q):
                twin=lambda o:not loc(o) or o[1][:2]==c[1][:2]; by=[o for o in(next((o for o in reversed(q[:i]) if not twin(o)),None),next((o for o in q[i+1:] if not twin(o)),None)) if o]; apart_=lambda o:abs(c[0]-o[0])%1440; fits=lambda p:all(miles(p,o[1][2])<=12+top*(apart_(o)+60) for o in by); far=min((miles(c[1][2],o[1][2]) for o in by),default=0)
                if not by or far<100 or fits(c[1][2]): continue
                great=max((g[2] for g in G.get(c[1][1],{}).get(key(c[1][0]),())),default=0)>=250000
                late=any(abs(c[0]-o[0])>=1440 for o in by)
                k=key(c[1][0]); o=min(((sum(miles(g[:2],o[1][2]) for o in by),s,(g[0],g[1]),z) for z in(k,'saint'+k) for s in ANY.get(z,()) for g in G[s][z] if (z!=k or s!=c[1][1] or id(c) in bare) and (not late or g[2]>=5000) and fits(g[:2])),default=None)      # Tampa, Petersburg: the St. was not read
                if not o and id(c) in bare: open_[c[1][:2]]+=1; c[1]=c[1][0]; continue
                if not o or o[0]>min(120,.5*far)+(miles(by[0][1][2],by[1][1][2]) if len(by)>1 else 0) or great and min(miles(o[2],z[1][2]) for z in by)>90: continue      # as in stray(): the cars to Los Angeles
                was=c[1][:2]; show[was,o[1]]+=1; c[1]=(c[1][0] if o[3]==k else 'St. '+c[1][0],o[1],o[2])
                for k in range(1,len(r[3])):
                    x,y=r[3][k-1],r[3][k]
                    if (x is c or y is c) and y[0]-x[0]>=1440:
                        day=(y[0]-x[0])//1440*1440
                        for z in r[3][k:]: z[0]-=day
    print('the town beside the line, not its namesake',sum(show.values()),show.most_common(30),'without a place',sum(open_.values()),open_.most_common(12))
STOOD={}      # the places that stray() found on no map
def stray(A,G,N,key,miles,ZONE):
    """Somerset 9:10, Midway 10:02, Carlisle 11:30: the rest house on the Pennsylvania Turnpike, not the Midway beyond York. A town that nearly every trip of its table would have to race to and away again, off the road between its neighbours, is another of that name:
    one of them that lies on the road, or a place no map has, which then stands on the road where the clock puts it."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; show=Counter(); put=Counter(); road=lambda x,k,m:miles(x[0][1][2],x[1][0][1][2])+miles(x[1][0][1][2],x[2][1][2])>k*miles(x[0][1][2],x[2][1][2])+m
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        v=95 if t['mode']=='train' else 58; seen=defaultdict(list)
        race=lambda a,b:(d:=miles(a[1][2],b[1][2]))>=18 and 60*d>v*(abs(b[0]-a[0])+3+60*(ZONE.get(a[1][1],1)!=ZONE.get(b[1][1],1)))
        for r in T:
            q=[]
            for c in r[3]:
                if not loc(c): continue
                if q and q[-1][0][1]==c[1]: q[-1].append(c)
                else: q.append([c])
            for a,b,c in zip(q,q[1:],q[2:]): seen[b[0][1]].append((a[-1],b,c[0],(race(a[-1],b[0]) or race(b[-1],c[0])) and not race(a[-1],c[0]) and miles(a[-1][1][2],b[0][1][2])+miles(b[0][1][2],c[0][1][2])>1.1*miles(a[-1][1][2],c[0][1][2])+6))
        for p,l in seen.items():
            bad=[x for x in l if x[3]]
            if len(bad)<.75*len(l): continue
            fits=lambda g:all(miles(a[1][2],g)*60<=v*(abs(b[0][0]-a[0])+10) and miles(c[1][2],g)*60<=v*(abs(c[0]-b[-1][0])+10) for a,b,c,_ in bad); a,b,c,_=bad[0]; k=key(re.sub(r'\s*\(near.*','',p[0])); near=[p[1],a[1][1],c[1][1]]
            o=min(((near.index(s),miles(g[:2],a[1][2])+miles(g[:2],c[1][2]),s,(g[0],g[1])) for s in dict.fromkeys(near) for g in [*G.get(s,{}).get(k,()),*STOOD.get((k,s),())] if fits(g[:2])),default=None)
            if o and o[3]==tuple(p[2][:2]) or not o and (max((g[2] for g in G.get(p[1],{}).get(k,())),default=0)>=2500 or not all(road(x,1.3,15) for x in bad)): continue      # a town of some size is where it is: the time was misread
            if o and max((g[2] for g in G.get(p[1],{}).get(k,())),default=0)>=250000 and min(miles(a[1][2],o[3]),miles(c[1][2],o[3]))>90: continue      # nor is a great city the hamlet of that name when that is next to neither: the cars from El Paso to Los Angeles
            if o: new=(N.get((k,o[2]),p[0]),o[2],o[3]); put['another of that name']+=1
            else:
                at=[]
                for a,b,c,_ in bad: f=(b[0][0]-a[0]+1)/max(2,c[0]-a[0]+b[0][0]-b[-1][0]+2); f=min(1,max(0,f)); at.append((a[1][2][0]+f*(c[1][2][0]-a[1][2][0]),a[1][2][1]+f*(c[1][2][1]-a[1][2][1])))
                g=sorted(at)[len(at)//2]; new=(p[0],p[1] if p[1] in near[1:] else near[1],(round(g[0],3),round(g[1],3))); put['by the clock']+=1; STOOD.setdefault((k,new[1]),[]).append((*new[2],0))
            show[f'{t["operator"][:14]}: {p[0]}, {p[1]} {p[2]} > {new[1]} {new[2]}']+=len(l)
            for r in T:
                for c in r[3]:
                    if c[1]==p: c[1]=new
    print('off the road',dict(put),show.most_common(60))
def turns(A,miles):
    """Toledo 5:07 AM, Chicago 8:25, New York 8:43 PM: no train goes to a town sixty miles off and back past where it began. When the stops before and after the town are close to each other by the clock and on the map, the town was put on the wrong
    spot and has none. Otherwise two columns, or a train and its connection, were read as one, and the column is cut there. The larger part keeps the number and the name; it is the number printed on top that both had."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; lost=Counter(); cut=Counter(); some=[]
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        fast=((80,60) if t['mode']=='train' else (60,45)); runs=lambda a,b:(m:=miles(a[1][2],b[1][2]))<=20+(fast[0]*max(0,b[0]-a[0]+60) if m<=300 else fast[1]*max(0,b[0]-a[0]+30-4*(b[1][2][1]-a[1][2][1])))/60      # with an hour to spare for a zone. On a long hop the zone is known, and nobody kept up his best speed
        for r in list(T):
            todo=[r]
            while todo:
                r=todo.pop(); q=r[3]; l=[i for i,c in enumerate(q) if loc(c)]
                if len(l)<3: continue
                a,z=q[l[0]][1][2],q[l[-1]][1][2]; d=miles(a,z); best=None
                for i in l[1:-1]:
                    u,w=miles(a,q[i][1][2]),miles(q[i][1][2],z)
                    if min(u,w)>=60 and u+w-d>120 and (u+w>1.9*d or u+w-d>1.8*min(u,w)) and (not best or u+w>best[0]): best=(u+w,i)
                if not best: continue
                i=best[1]; same=[j for j in l if q[j][1][:2]==q[i][1][:2] and all(not loc(q[k]) or q[k][1][:2]==q[i][1][:2] for k in range(min(i,j),max(i,j)))]; i,j=same[0],same[-1]
                p=next((q[k] for k in reversed(l) if k<i),None); n=next((q[k] for k in l if k>j),None)
                if not p or not n: continue
                if not(runs(p,q[i]) and runs(q[j],n)) and runs(p,n) and 2*miles(p[1][2],n[1][2])<miles(p[1][2],q[i][1][2])+miles(q[i][1][2],n[1][2]):
                    lost[f'{q[i][1][0]}, {q[i][1][1]}']+=1
                    for k in same: q[k][1]=q[k][1][0]
                    todo.append(r); continue
                on=n[0]>=q[j][0] and runs(q[j],n); one,two=q[:j if on and j>i else j+1],q[j if on else j+1:]
                if on and j==i: two=[list(q[j]),*q[j+1:]]
                day=lambda x:[[c[0]-x[0][0]//1440*1440,*c[1:]] for c in x] if x else x; both=[one,day(two)]; cut[t['mode']]+=1
                if len(some)<25: some.append((r[0],p[1][0],q[i][1][0],n[1][0]))
                keep_=len(both[1])>len(both[0]); big,small=both[keep_],both[not keep_]; r[3]=big; todo.append(r)
                if sum(map(loc,small))>1: x=[None,r[1],r[2],small,None,*r[5:]]; T.append(x); todo.append(x)
    print('no train turns back past where it began: towns without a place',sum(lost.values()),lost.most_common(20),'columns cut',dict(cut),some)
def detours(A,miles,ZONE):
    """San Antonio 12:01 PM, Galveston 8:20, Houston 10:15, Waco 4:36: a table over long distances prints the ways that meet in it one below the other, and no bus takes them all. Where two or three hops, the first and the last of forty miles
    and more, are nearly twice as long as the way straight on, the column is cut at the sharpest turn, on the side that fits the clock less well. A town that stands before and after such a trip aside (Cleveland, Detroit, Cleveland) is where the line
    itself goes on, and the trip aside is one of its own. Not in Mexico and Cuba, where the map knows too little."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); some=[]; day=lambda x:[[c[0]-x[0][0]//1440*1440,*c[1:]] for c in x] if x else x
    for t,_,T in A:
        if (m_:=t['mode']) not in('train','bus'): continue
        top=80 if m_=='train' else 60
        for r in list(T):
            todo=[r]
            while todo:
                r=todo.pop(); q=r[3]; g=[]      # the towns, each with its first and its last call
                for i,c in enumerate(q):
                    if not loc(c): continue
                    if g and q[g[-1][0]][1][:2]==c[1][:2]: g[-1][1]=i
                    else: g.append([i,i])
                if len(g)<3 or any(q[i][1][1] in('MX','CU') for i,_ in g): continue
                at=lambda k:q[g[k][0]][1][2]; mi=[miles(at(k),at(k+1)) for k in range(len(g)-1)]; best=None
                for i in range(len(g)-2):
                    for w in(2,3):
                        if i+w<len(g) and mi[i]>=40 and mi[i+w-1]>=40 and (s:=sum(mi[i:i+w]))>1.9*(d:=miles(at(i),at(i+w)))+60 and (not best or (s-d)/w>best[0]): best=((s-d)/w,i,w,d)
                if not best: continue
                _,i,w,d=best
                def speed(k):      # from town k to the next
                    a,b=q[g[k][1]],q[g[k+1][0]]; return 60*mi[k]/max(1,b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)))
                lag=q[g[i+w][0]][0]-q[g[i][1]][0]
                if d<3:
                    one,two=q[:g[i][1]+1],q[g[i+w][0]:]; aside=[[list(c) for c in q[g[k][1]:g[k+1][0]+1]] for k in dict.fromkeys((i,i+w-1)) if 18<=speed(k)<=top]
                    if w==2: aside=aside[:1]
                    parts=[one+[list(c) for c in two]] if 0<=lag<=240 else [one,two]; parts+=aside; st[m_+' there and back']+=1
                else:
                    turn=lambda k:mi[k-1]+mi[k]-miles(at(k-1),at(k+1)); v=max(range(i+1,i+w),key=turn); odd=lambda k:(speed(k)>top,-speed(k)); k=max((v-1,v),key=odd); parts=[q[:g[k][1]+1],q[g[k+1][0]:]]; st[m_+' cut']+=1
                if len(some)<30: some.append((t['source']['pdf_page'] if 'source' in t else '',*[q[g[k][0]][1][0] for k in range(i,i+w+1)]))
                parts=sorted(map(day,parts),key=len,reverse=True); r[3]=parts[0]; todo.append(r)
                for l in parts[1:]:
                    if len({c[1][:2] for c in l if loc(c)})>1: x=[None,r[1],r[2],l,None,*r[5:]]; T.append(x); todo.append(x)
    print('ways that meet in one column, cut',dict(st),some)
TELL_=False
def abroad(A,G,key,miles,BIG):
    """Lafayette, Carlton and McMinnville in Indiana, on a page of the Southern Pacific in Oregon: a trip that touches no other of its page and lies far from all of them, while every town on it has a namesake among theirs.
    It is one of theirs if the company has nothing else where it was put, or if the page itself has one of the names in the other place."""
    from rapidfuzz import fuzz,process
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; name=lambda c:key(c[1][0] if isinstance(c[1],tuple) else c[1]); show=Counter(); ANY=defaultdict(list); pages=defaultdict(list); firm=defaultdict(lambda:defaultdict(set)); lone=0
    for s in G:
        for k in G[s]: ANY[k]+=[(s,(g[0],g[1])) for g in G[s][k]]
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            pages[t['mode'],pg,t['operator'] or ''].append(r)
            for c in r[3]:
                if loc(c): firm[t['mode'],t['operator'] or ''][c[1][:2]].add(pg)
    POS={(t['mode'],t['operator'] or '',c[1][:2]):c[1][2] for t,pg,T in A for r in T for c in r[3] if loc(c)}
    for (mode,pg,op),R in pages.items():
        up={}
        def top(p):
            while up.setdefault(p,p)!=p: p=up[p]
            return p
        where={}
        for r in R:
            q=[c[1] for c in r[3] if loc(c)]
            for p in q: where[p[:2]]=p[2]
            for a,b in zip(q,q[1:]): up[top(a[:2])]=top(b[:2])
        part=defaultdict(list); [part[top(q[0][:2])].append(r) for r in R for q in[[c[1] for c in r[3] if loc(c)]] if q]
        if len(part)<2: continue
        size={k:len(l) for k,l in part.items()}; towns=defaultdict(dict); [towns[top(p)].__setitem__(p,x) for p,x in where.items()]
        for k,l in part.items():
            big={p:x for z,d in towns.items() if z!=k and size[z]>=size[k] for p,x in d.items()}
            if not big or min(miles(x,y) for x in towns[k].values() for y in big.values())<100: continue
            has=defaultdict(list); [has[key(p[0])].append((p[1],x)) for p,x in big.items()]; spelt={key(p[0]):p[0] for p in big}; other=[p for p,g in firm[mode,op].items() if g-{pg}]; there=any(key(p[0]) in has for p in towns[k])
            if not there and len(other)>20:
                near=any(p not in towns[k] and any(miles(x,POS[mode,op,p])<60 for x in towns[k].values()) for p in other)
                if near: continue
            elif not there: continue
            for r in l:
                q=r[3]; names=[name(c) for c in q]; known=[i for i,c in enumerate(q) if loc(c)]; new={}
                for i,w in enumerate(names):
                    o=[(min(miles(x,y) for y in big.values()),s,x,None) for s,x in has.get(w,[])+ANY.get(w,[])] if w else []; o=[v for v in o if v[0]<=40]
                    if not o and len(w)>5:      # McMinnviile, Cortland: a town of the page with one letter misread
                        z=process.extractOne(w,has.keys(),scorer=fuzz.ratio,score_cutoff=86)
                        if z: o=[(0,s,x,spelt[z[0]]) for s,x in has[z[0]]]
                    if not o: continue
                    last=[new[j] for j in sorted(new)][-1:]; new[i]=min(o,key=lambda v:(miles(v[2],last[0][1]) if last else 0)+v[0])[1:]
                if TELL_: print('abroad?',mode,pg,op[:18],[(names[i],q[i][1][1] if loc(q[i]) else '',new.get(i,('-',))[0]) for i in range(len(q))][:9],'there' if there else '')
                miss={names[i] for i in known if i not in new}; got={new[i][2] or names[i] for i in new}
                if len(got)<2 or miss and (len(miss)>1 or len(got)<4) or any(names[i] not in has and names[i] in BIG and BIG[names[i]][1]==q[i][1][1] for i in known if i in new): lone+=1; continue
                z=sorted(new); d=sum(miles(new[a][1],new[b][1]) for a,b in zip(z,z[1:])); m=q[z[-1]][0]-q[z[0]][0]
                if d<2 or not(8<=60*d/max(1,m)<=(65 if mode=='train' else 50)): lone+=1; continue
                show[f'{mode} {pg}',q[known[0]][1][0],q[known[0]][1][1],new.get(known[0],('-',))[0]]+=1      # a town that the page has nowhere else loses its place
                for i,(s,x,w) in new.items(): q[i][1]=(w or (q[i][1][0] if isinstance(q[i][1],tuple) else q[i][1]),s,x)
                for i in known:
                    if i not in new: q[i][1]=q[i][1][0]
    print('trips put with the others of their page',sum(show.values()),'left',lone,show.most_common(60))
def usual(A,G,key):
    """Srioiis, a quarter of an hour before East St. Louis; Tot Lso, six minutes from Tower Grove; Iracy: no such towns. Where the other trains of the company have a town with a name not unlike it, next to the same town and
    as many minutes away, it is that one. Only for a word that is no town anywhere and that few trips have: Silver Lake and North Newark are stations of their own, though no map has them."""
    from rapidfuzz import fuzz
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; by=defaultdict(list); show=Counter(); W=[(t,r) for t,_,T in A if t['mode'] in('train','bus') for r in T]
    for t,r in W:
        q=r[3]
        for a,b in zip(q,q[1:]):
            if loc(a) and loc(b) and a[1]!=b[1]: by[t['mode'],t['operator'],b[1][:2]].append((a[1],b[0]-a[0])); by[t['mode'],t['operator'],a[1][:2]].append((b[1],a[0]-b[0]))
    use={k:Counter(p for p,_ in l) for k,l in by.items()}; memo={}
    word_=lambda c:key(c[1][0] if isinstance(c[1],tuple) else c[1]); towns={k for s in G for k in G[s]}; often=Counter(w for _,r in W for w in {word_(c) for c in r[3] if not loc(c)}); own=re.compile(r'(?i)\b(jct|junction|rd|road|ave|avenue|airport|wharf|landing|lake|park|creek|hill|falls)\b')
    for t,r in W:
        q=r[3]
        for i,c in enumerate(q):
            if loc(c): continue
            word=key(c[1][0] if isinstance(c[1],tuple) else c[1]); votes=Counter()
            if len(word)<4 or word in towns or often[word]>6 or own.search(str(c[1][0] if isinstance(c[1],tuple) else c[1])): continue
            for j in(i-1,i+1):
                if not(0<=j<len(q)) or not loc(q[j]): continue
                k=(t['mode'],t['operator'],q[j][1][:2]); gap=q[j][0]-c[0]
                for p,n in use.get(k,Counter()).items():
                    if n<4 or any(loc(o) and o[1][:2]==p[:2] for o in q): continue
                    if (k,p) not in memo: l=sorted(g for z,g in by[k] if z==p and (g>0)==(j>i)); memo[k,p]=(l[len(l)//2],l[0],l[-1],len(l)) if l else None
                    m=memo[k,p]
                    if j<i and m is None or j>i and m is None: continue
                    if m[3]<3 or abs(gap-m[0])>max(4,.3*abs(m[0])): continue
                    like=fuzz.ratio(word,key(p[0]))
                    if like>=52: votes[p]+=like
            if votes: p,_=votes.most_common(1)[0]; show[str(c[1][0] if isinstance(c[1],tuple) else c[1])[:22],p[0],p[1]]+=1; c[1]=p
    print('unread names that are the usual town there',sum(show.values()),show.most_common(60))
def strayed(A,key,miles,BIG):
    """Montgomery to Waycross by way of Thomasville in Alabama is 410 miles, by way of Thomasville in Georgia 272: a table of through cars has few towns and no states, so the clock alone does not
    tell which it was. The one that is much nearer the way, or that can be reached in the time, and has more trips, first of the company's own, is meant. A great city gives way only where the company has many more trips to the other."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; use=Counter(); own=Counter(); by=defaultdict(dict); show=Counter(); bare=lambda p:re.sub('^(ft|fort)(?=.{4})','',key(p[0]))      # Fort Madison is often printed without its Fort
    for t,_,T in A:
        for r in T:
            for p in {c[1] for c in r[3] if loc(c)}: k=(t['mode'],p[1],key(p[0]),round(p[2][0]),round(p[2][1])); use[k]+=1; own[k,t['operator']]+=1; by[t['mode'],bare(p)].setdefault(k,p)
    for t,_,T in A:
        for r in T:
            q=[c for c in r[3] if loc(c)]; stops=[]
            for c in q:
                if stops and stops[-1][0][1]==c[1]: stops[-1].append(c)
                else: stops.append([c])
            if len(stops)<2: continue
            for i,l in enumerate(stops):
                p=l[0][1]; alt=by[t['mode'],bare(p)]
                if len(alt)<2: continue
                a=stops[i-1][0][1][2] if i else None; b=stops[i+1][0][1][2] if i+1<len(stops) else None; way=lambda z:(miles(a,z) if a else 0)+(miles(z,b) if b else 0); here=way(p[2])
                if here<40: continue
                k=(t['mode'],p[1],key(p[0]),round(p[2][0]),round(p[2][1])); best=None
                for j,z in alt.items():
                    if j==k or z[2] in(a,b): continue
                    w=way(z[2]); f=own[j,t['operator']]; m=own[k,t['operator']]; fast=lambda g:bool(a and miles(a,g)>30+1.3*max(0,l[0][0]-stops[i-1][-1][0]))+bool(b and miles(g,b)>30+1.3*max(0,stops[i+1][0][0]-l[-1][0])) if t['mode']=='train' else 0
                    great=BIG.get(key(p[0]),('',''))[1]==p[1]
                    if (w<min((.4 if great else .67)*here,here-25) or fast(p[2]) and not fast(z[2]) and w<here) and (f>3*m if great else f>m or use[j]>2*use[k] and use[j]>use[k]+2) and (not best or w<best[0]): best=(w,z)
                if best:
                    show[p[:2],best[1][:2]]+=1
                    for c in l: c[1]=best[1]
    print('towns that were another of the same name',sum(show.values()),show.most_common(40))
def crawl(A,miles):
    """Chicago 8:00, St. Louis 9:32, Fulton 2:50: a table that begins in several cities prints them one above the other, and a time read in the wrong half of the day makes twelve hours of two. A train with two
    or three stops that needs three hours more, and nearly twice as long, as the trains between the same two towns do, is no train."""
    def ends(r):
        q=[c for c in r[3] if isinstance(c[1],tuple) and c[1][2] is not None]; return q if len(q)>1 and q[0][1]!=q[-1][1] else None
    few=[]; want=defaultdict(set); took=defaultdict(list); show=Counter()
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            q=ends(r)
            if q and len({c[1] for c in q})<4 and miles(q[0][1][2],q[-1][1][2])>=60: a,b=q[0][1],q[-1][1]; few.append((T,r,a,b,q[-1][0]-q[0][0])); want[a].add(b); want[b].add(a)
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in T:
            at={}
            for c in ends(r) or []:
                for p,m in at.items():
                    if p in want and c[1] in want[p]: took[frozenset((p,c[1]))].append(c[0]-m)
                at[c[1]]=c[0]
    for T,r,a,b,m in few:
        l=sorted(took[frozenset((a,b))]); u=l[(len(l)-1)//2]
        if len(l)>5 and m>1.8*u and m>u+180: T[:]=[o for o in T if o is not r]; show[a[:2],b[:2]]+=1
    print('short trains that crawl, left out',sum(show.values()),show.most_common(12))
def feeder(A,miles,ZONE):
    """Jacksonville 5:25 PM, Montgomery 6:20 AM, Thomasville, Waycross 5:30 PM, Savannah 8:00: the cars from Montgomery are printed in the middle of the Champion's column, and a day was put in to let the clock run on. The column is two trains, one straight from Jacksonville to Savannah and one from Montgomery,
    that run together from there. The same where the branch goes away: Savannah 8:00 AM, Waycross 10:15, Montgomery 8 PM, Jacksonville 9:15 AM."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=[]
    for t,_,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in list(T):
            q=r[3]; at=[i for i,c in enumerate(q) if loc(c)]
            if len(at)<5: continue
            zone=lambda a,b:60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1))
            def runs(a,b,g):      # from a to b in g minutes at the pace of a train that stops
                d=miles(a[1][2],b[1][2]); g+=zone(a,b); return 0<=g<=180 if d<3 else g>0 and 22<=60*d/g<=(75 if t['mode']=='train' else 55)
            for x,(i,k) in enumerate(zip(at,at[1:])):
                a,b=q[i],q[k]; d=miles(a[1][2],b[1][2]); g=b[0]-a[0]
                if not 540<=g<1440 or d<60 or 60*d>(28 if t['mode']=='train' else 20)*g: continue
                off=lambda p,m,s:miles(p,m)+miles(m,s)>1.4*miles(p,s)+30
                j=next((j for j in at[x+3:] if runs(a,q[j],q[j][0]-1440-a[0]) and off(a[1][2],b[1][2],q[j][1][2])),None)      # the branch comes in: from here to j
                if j is not None:
                    new=[c[:] for c in q[:i+1]]+[[c[0]-1440,*c[1:]] for c in q[j:]]; other=[[c[0]-1440,*c[1:]] for c in q[k:]]; st['comes in']+=1; show.append((t['operator'][:12],r[0],a[1][0],b[1][0],q[j][1][0]))
                else:
                    j=next((j for j in reversed(at[:max(0,x-1)]) if runs(q[j],b,b[0]-1440-q[j][0]) and off(q[j][1][2],a[1][2],b[1][2])),None)      # it goes away: from j to here
                    if j is None: continue
                    new=[c[:] for c in q[:j+1]]+[[c[0]-1440,*c[1:]] for c in q[k:]]; other=[c[:] for c in q[:i+1]]; st['goes away']+=1; show.append((t['operator'][:12],r[0],q[j][1][0],a[1][0],b[1][0]))
                day=other[0][0]//1440*1440
                for c in other: c[0]-=day
                r[3][:]=new; T.append(type(r)([*r[:3],other,*r[4:]])); break
    print('a branch in the middle of a column',dict(st),show[::max(1,len(show)//60)])
def twoends(A,miles):
    """New York 1:27, Kew Gardens 1:47 | Brooklyn 1:27, Woodhaven 1:44, Jamaica 1:53, Hempstead 2:20: one train with two starts, that come together at Jamaica. The first has no town with the second; it goes on where the trains of its
    table can, all of them at the same town. The same where a train parts: Hempstead, Jamaica 12:51, Brooklyn 1:13 | Kew Gardens 12:57, New York 1:14."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=[]
    for t,_,T in A:
        if t['mode']!='train': continue
        of=defaultdict(list); pairs=[]
        for r in T:
            if r[0] and sum(map(loc,r[3]))>1: of[r[0],str(r[1])].append(r)
        for l in of.values():
            for u in l:
                for v in l:
                    p,q=u[3],v[3]
                    if u is v or {c[1][:2] for c in p if loc(c)}&{c[1][:2] for c in q if loc(c)} or not loc(p[0]) or not loc(p[-1]): continue
                    def near(end,far,sign):      # the towns of v from which the end of u is reached, or that are reached from it
                        o={}
                        for k,c in enumerate(q):
                            g=sign*(c[0]-end[0])
                            if loc(c) and 0<g<=25 and miles(c[1][2],end[1][2])<=min(15,g) and miles(c[1][2],far[1][2])>miles(end[1][2],far[1][2]): o[c[1][:2]]=min(o.get(c[1][:2],(k,g)),(k,g),key=lambda v:v[1])
                        return o
                    if q[0][0]-10<p[-1][0]<q[-1][0] and (o:=near(p[-1],p[0],1)): pairs.append(('in',u,v,o))
                    elif q[0][0]<p[0][0]<q[-1][0]+10 and (o:=near(p[0],p[-1],-1)): pairs.append(('out',u,v,o))
        for way in('in','out'):
            l=[x for x in pairs if x[0]==way]; n=Counter(k for x in l for k in x[3])
            if not n: continue
            top=max(n.values()); best=min((k for k in n if n[k]>=.85*top),key=lambda k:sum(x[3][k][1] for x in l if k in x[3])/n[k])      # the nearest of the towns that fit nearly all
            if n[best]<2 or n[best]<.6*len(l): continue
            for _,u,v,o in l:
                k=o[best if best in o else min(o,key=lambda k:(-(n[k]>=.5*top),o[k][1]))][0]; more=[c[:] for c in (v[3][k:] if way=='in' else v[3][:k+1])]; u[3][:]=u[3]+more if way=='in' else more+u[3]; st[way]+=1
            show.append((t['operator'][:14],way,best[0],n[best],len(l)))
    print('two starts or two ends',dict(st),show[::max(1,len(show)//60)])
def samecity(A,key,miles):
    """Chicago 11:15, Stony Island Ave 11:35, 92nd & S. Chicago Ave 11:49, Hammond 12:10: a corner between two stops in one city is in that city, whatever town further on has a street of that name."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter()
    for t,_,T in A:
        if t['mode']!='bus': continue
        for r in T:
            q=[c for c in r[3] if loc(c)]; i=1
            while i<len(q)-1:
                a,b=q[i-1],q[i]
                if a[1][:2]==b[1][:2] or not b[3]: i+=1; continue
                k=i
                while k<len(q) and q[k][1][:2]==b[1][:2] and q[k][3]: k+=1
                if k<len(q) and q[k][1][:2]==a[1][:2] and 0<=q[k][0]-a[0]<=60 and miles(a[1][2],b[1][2])<=30 and not any(key(b[1][0]) in key(str(c[3][0])) for c in q[i:k]) and any(key(b[1][0])!=key(str(c[3][0])) for c in q[i:k]):
                    for c in q[i:k]: st[str(c[3][0]),b[1][0],a[1][0]]+=1; c[1]=a[1]
                i=k
    print('a corner between two stops in one city',sum(st.values()),st.most_common(40))
def twelve(A):
    """The morning taken for the evening. The columns of one number of a company are held against each other: two that share towns have them at the same minutes or twelve hours apart, and of two pieces of one column the second goes on where the first
    ends, at once or half a day later. The columns are turned until the fewest are at odds: No. 24 of the Santa Fe leaves Los Angeles at 2:30 PM in three tables, and from Williams on two of these had it half a day off, at odds with the rest of the same
    columns. Where one stands against one it stays as it was printed."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; by=defaultdict(list); show=[]; off=lambda a,b:(a-b+720)%1440-720
    for ti,(t,_,T) in enumerate(A):
        if t['mode']!='train': continue
        for r in T:
            if r[0] and re.fullmatch(r'\d+',str(r[0])) and int(r[0]) and len(r[3])>1: by[t['operator'],str(r[0])].append((ti,r))
    for (op,no),l in by.items():
        if len(l)<2: continue
        at=[{c[1][:2]:c[0] for c in r[3] if loc(c)} for _,r in l]; first=[r[3][0] for _,r in l]; last=[r[3][-1] for _,r in l]; E=defaultdict(list); tie=[0]*len(l); plain=lambda i:all((q[0]-c[0])%1440<480 for c,q in zip(l[i][1][3],l[i][1][3][1:]))      # E: column -> [(other, weight, whether it is half a day off)]
        for i in range(len(l)):
            for j in range(i+1,len(l)):
                D=[abs(off(at[i][p],at[j][p])) for p in at[i].keys()&at[j].keys()] if l[i][0]!=l[j][0] else []; same,half=sum(d<=20 for d in D),sum(d>=700 for d in D); w,odd=0,half>same      # two columns of one table are two trains
                if max(same,half)>1 and min(same,half)*3<=max(same,half) and max(same,half)>=.5*len(D): w=min(6,max(same,half))
                elif same: tie[i]+=1; tie[j]+=1      # one town alone says little
                if l[i][0]==l[j][0]:      # but does one go on where the other ends?
                    for a,b in((i,j),(j,i)):
                        if loc(last[a]) and loc(first[b]) and last[a][1][:2]==first[b][1][:2] and len(at[a].keys()&at[b].keys())==1 and plain(a) and plain(b):      # not there and back
                            g=(first[b][0]-last[a][0])%1440
                            if g<=100 or 720<=g<=820: w=2; odd=g>=720
                if w: E[i].append((j,w,odd)); E[j].append((i,w,odd))
        turned=set(); gain=lambda i:sum(w if odd!=((i in turned)!=(j in turned)) else -w for j,w,odd in E[i])      # what is at odds with it now, less what would be if it were turned
        while E:
            i=max(E,key=lambda i:(gain(i),-tie[i],l[i][1][3][0][0]-l[i][1][3][-1][0])); g=gain(i)
            if g<=0 or i in turned: break
            turned.add(i)
        now=lambda j,t:t+720*(j in turned)
        for i in turned:
            C=l[i][1][3]; vote=[None if not loc(c) else (lambda d:min(d,default=None))([abs(off(now(j,at[j][c[1][:2]]),c[0]))>=700 for j,w,_ in E[i] if c[1][:2] in at[j] and (abs(off(now(j,at[j][c[1][:2]]),c[0]))<=20 or abs(off(now(j,at[j][c[1][:2]]),c[0]))>=700)]) for c in C]
            Y=[k for k,v in enumerate(vote) if v is True]; N=[k for k,v in enumerate(vote) if v is False]; a,b=0,len(C)      # a column that is right at first and wrong further on is turned from there
            if Y and N and max(N)<Y[0]: a=Y[0]
            elif Y and N and min(N)>Y[-1]: b=min(N)
            show.append(f'{op[:12]} {no} {C[a][1][0] if loc(C[a]) else C[a][1]} {C[a][0]//60%24}:{C[a][0]%60:02} (p. {A[l[i][0]][1]})'); back=-720 if a and C[a][0]-720<C[a-1][0] or not a and C[0][0]%1440<720 else 720
            for c in C[a:b]: c[0]-=back
    print('columns turned by half a day, as the other tables of the train have them',len(show),show[:60])
def shuttles(A,miles):
    """Princeton Junction 11:17, Princeton 11:11, in the column of No. 3826: the shuttle that meets the train is no part of it and has neither its number nor its name. Two towns up to twelve miles apart, of which the train calls at one, on its way."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; n=whole=0
    for t,_,T in A:
        if t['mode']!='train': continue
        # New York ... Princeton Junction 6:57 | Princeton 7:06, 6:48, Princeton Junction 6:53, 6:57, Trenton 7:08: the column was cut where the clock goes back, and the second part begins with the shuttle. The first one may have the rest of the train as well
        names=lambda l:{c[1][:2] for c in l if loc(c)}
        for o in list(T):
            q=o[3]; at=[c for c in q if loc(c)]
            if not o[0] or str(o[0])[0]=='~' or len(at)<4: continue      # ~: a mark for the parts of one column without a number
            for r in T:
                p=r[3]
                if r is o or r[0]!=o[0] or r[1]!=o[1] or len(p)<3: continue
                last=p[-1] if loc(p[-1]) else None; mid=next((c for c in p[1:-1] if loc(c) and any(loc(d) and d[1][:2]==c[1][:2] for d in q[1:-1]) and names(q)-names(p) and names(q[next(i for i,d in enumerate(q) if loc(d) and d[1][:2]==c[1][:2]):])<=names(p)),None)
                if not(mid or last): continue
                j,m=(mid or last)[1],(mid or last)[0]
                k=max((i for i,c in enumerate(q) if loc(c) and c[1][:2]==j[:2] and abs((c[0]-m+720)%1440-720)<=5),default=0); back=any(d[0]<c[0] for c,d in zip(q[:k],q[1:k]))      # Princeton 10:07, 9:44, Princeton Junction 9:50: there and back
                if mid and not back and all(miles(c[1][2],j[2])<=12 for c in p[:next(i for i,c in enumerate(p) if c is mid)] if loc(c)): continue      # Aurora and Batavia, a few miles from Warrenville the one and the other: two branches of a train to Chicago, and neither a shuttle
                head=[c for c in q[:k] if loc(c) and c[1][:2]!=j[:2]]; rest=q[k+1:]
                if not head or not rest or len({c[1][:2] for c in head})>2 or any(miles(c[1][2],j[2])>12 for c in head) or {c[1][:2] for c in head}&{c[1][:2] for c in [*p,*rest] if loc(c)}: continue
                day=round((m-q[k][0])/1440)*1440; side=[[]]
                for c in q[:k]:
                    if side[-1] and c[0]<side[-1][-1][0]: side.append([])
                    side[-1].append(c[:])
                mid or p.extend([c[0]+day,*c[1:]] for c in rest); i=next(i for i,x in enumerate(T) if x is o); T[i:i+1]=[type(o)([None,*o[1:3],l,None,*o[5:]]) for l in side if len({c[1][:2] for c in l if loc(c)})>1]; whole+=1; break
        by=defaultdict(list)
        for r in T:
            if r[0]: by[str(r[0])].append((r,{c[1][:2]:c for c in r[3] if loc(c)}))
        for l in by.values():
            r,R=max(l,key=lambda o:len(o[1])); way=list(R)
            for o,O in l:
                if o is r or len(O)!=2 or len(way)<3: continue
                a,b=O; j,k=(a,b) if a in R else (b,a)
                if j not in R or k in R or j in(way[0],way[-1]) or miles(O[a][1][2],O[b][1][2])>12 or abs((O[j][0]-R[j][0]+720)%1440-720)>45: continue
                T[next(i for i,x in enumerate(T) if x is o)]=type(o)([None,*o[1:4],None,*o[5:]]); n+=1
    print('shuttles beside a train, without its number',n,'trains whole again behind one',whole)
def sidetrips(A,miles):
    """Princeton Junction 2:48, 2:52, Princeton 2:57 | Princeton 2:38, Princeton Junction 2:44, 2:48, Trenton 2:59: the train is at the junction at 2:48 and goes on at 2:48. What stands between are the cars of the branch, out and in; they are
    trips of their own. So too with the junction between two lines of the town on the branch: South Plainfield 6:18, Flemington 6:35, Flemington Junction 6:46, Flemington 6:53, Easton 7:21. Trains only, and not where the train itself turns there and waits."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=[]
    def cut(piece):      # one trip for each stretch in which the clock goes forward
        out=[[]]
        for c in piece:
            if out[-1] and c[0]<out[-1][-1][0]: out.append([])
            out[-1].append(c[:])
        return [l for l in out if len({c[1][:2] for c in l if loc(c)})>1]
    for t,_,T in A:
        if t['mode']!='train': continue
        for r in list(T):
            for _ in range(4):
                q=r[3]; at=[i for i,c in enumerate(q) if loc(c)]; done=False
                if len(at)<4: break
                for x,i in enumerate(at):
                    J=q[i][1][:2]
                    for j in at[x+2:x+14]:
                        if q[j][1][:2]!=J or not -1<=q[j][0]-q[i][0]<=8: continue
                        mid=[k for k in at if i<k<j]; way=[q[k] for k in (i,*mid,j)]
                        if all(q[k][1][:2]==J for k in mid): continue
                        far=sum(miles(a[1][2],b[1][2]) for a,b in zip(way,way[1:])); back=any(b[0]<a[0] for a,b in zip(way,way[1:]))
                        if far<1.5 or not back and 60*far<=75*(q[j][0]-q[i][0]+2): continue
                        after=[k for k in at if k>j]; tail={q[k][1][:2] for k in after}; twin=[k for k in mid if q[k][1][:2] in tail and q[k][1][:2]!=J]
                        if len(twin)>=3:      # the rest of the way is there twice: the reading whose clock fits stays
                            slow=lambda ks: sum(max(0,60*miles(q[a][1][2],q[b][1][2])/75-(q[b][0]-q[a][0])-2) if q[b][0]>=q[a][0] else 60 for a,b in zip(ks,ks[1:]))
                            r[3][:]=q[:j] if slow([i,*mid])<=slow([j,*after]) else q[:i+1]+q[j+1:]; st['the rest of the way twice']+=1; done=True; show.append((t['operator'][:14],r[0],J,[])); side=[]; break
                        side=cut(q[i+1:j]); lead=[c[:] for c in q[i+1:j]]
                        for l in side:
                            f,z=next(c for c in l if loc(c)),[c for c in l if loc(c)][-1]
                            if f[1][:2]!=J and z[1][:2]!=J:
                                if f[0]>=q[i][0]: l.insert(0,q[i][:])
                                elif z[0]<=q[j][0]: l.append(q[j][:])
                        if not side:      # one town only: out from the junction, or in to it
                            for c in lead:
                                if loc(c) and c[1][:2]!=J: side.append([q[i][:],c] if c[0]>q[i][0] else [c,q[j][:]])
                        r[3][:]=q[:i+1]+(q[j:] if q[j][0]>q[i][0] or q[j][1]!=q[i][1] else q[j+1:]); st['junction passed once']+=1; done=True; break
                    if done: break
                    n=[i]; k=x+1      # the calls at one town, one after another
                    while k<len(at) and q[at[k]][1][:2]==J: n.append(at[k]); k+=1
                    if not x or q[at[x-1]][1][:2]!=J:      # Flemington Junction 9:05, Flemington 9:12, 8:55, Easton 9:42: out from the junction, and in to it
                        S=[q[z] for z in n]; lo,hi=min(c[0] for c in S),max(c[0] for c in S)
                        for w,nxt in((at[x-1] if x else None,at[k] if k<len(at) else None),(at[k] if k<len(at) else None,at[x-1] if x else None)):
                            if w is None or nxt is None: continue
                            c=q[w]; d=miles(c[1][2],S[0][1][2]); o=q[nxt]
                            if miles(c[1][2],S[0][1][2])+miles(S[0][1][2],o[1][2])-miles(c[1][2],o[1][2])<.4*d: continue      # it lies on the way: the clock is set back there, or misread
                            if .8<d<=12 and (len(S)>1 and 0<c[0]-lo<=45 and 0<hi-c[0]<=45 or len(S)==1 and d<=5 and w>i and 15<=hi-c[0]<=45) and (o[0]-c[0])*(1 if w<i else -1)>0 and 60*miles(c[1][2],o[1][2])<=75*abs(o[0]-c[0])+150:
                                side=[[z[:],c[:]] if z[0]<c[0] else [c[:],z[:]] for z in S]; r[3][:]=[z for y,z in enumerate(q) if y not in n]; st['town beside its junction']+=1; J=c[1][:2]; done=True; break
                        if done: break
                    if x+2<len(at):      # town, junction, town
                        m=[]
                        while k<len(at) and (not m or q[at[k]][1][:2]==q[m[0]][1][:2]): m.append(at[k]); k+=1
                        o=[]
                        while k<len(at) and q[at[k]][1][:2]==J: o.append(at[k]); k+=1
                        if not m or not o or x and q[at[x-1]][1][:2]==J or J[0] in('Niagara Falls','Suspension Bridge'): continue
                        a,b,c,d=q[n[-1]],q[m[0]],q[m[-1]],q[o[0]]
                        if not(0<b[0]-a[0]<=30 and c[0]-b[0]<=6 and 0<d[0]-c[0]<=30 and .8<miles(a[1][2],b[1][2])<=12 and 0<x and k<len(at) and len({q[z][3] for z in n+o if q[z][3]})<2): continue
                        P,Q=q[at[x-1]][1][2],q[at[k]][1][2]
                        if miles(P,b[1][2])+miles(b[1][2],Q)>=miles(P,a[1][2])+miles(a[1][2],Q): continue      # the junction lies on the way, the town beside it
                        side=[[z[:] for z in q[n[-1]:m[0]+1]],[z[:] for z in q[m[-1]:o[0]+1]]]; r[3][:]=q[:n[0]]+q[m[0]:m[-1]+1]+q[o[-1]+1:]; st['town on both sides of its junction']+=1; done=True; break
                if not done: break
                show.append((t['operator'][:14],r[0],J,[c[1][0] for l in side for c in l if loc(c)][:4]))
                for l in side:
                    day=l[0][0]//1440*1440
                    if len({c[1][:2] for c in l if loc(c)})>1: T.append(type(r)([None,*r[1:3],[[c[0]-day,*c[1:]] for c in l],None]))
    print('cars of a branch in the column of the main line',dict(st),Counter((o,J[0]) for o,_,J,_ in show).most_common(40))
def tubes(A,miles):
    """New York 12:30, New York 12:20, Jersey City 12:23, Newark 12:40, 12:45: the train leaves Pennsylvania Station at 12:30, and what leaves Hudson Terminal at 12:20 is the train of the tubes that meets it in Newark. That is a train of its
    own, without the number, and of another company, the Hudson and Manhattan Railroad: so it is never joined to the train. The same at the other end, where the one from Newark is in Jersey City at 7:49 and at Hudson Terminal at 7:58, and the train itself in New York at 7:50. Harrison is a stop of the tubes alone."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; st=Counter(); show=[]
    def tube(q,end):      # the calls that are not the train's, seen from the end where it begins (1) or is to end (-1)
        at=[c for c in q if loc(c)][::end]; A,t=at[0][1][:2],at[0][0]*end; S=[]; two=[c for c in at[:2] if c[1][0]=='New York' and c[0]*end==t]; hud=lambda c:bool(c[3] and re.search('(?i)^hud',str(c[3][0])))
        if len(two)>1 and hud(two[0])!=hud(two[1]):      # both leave New York at 4:40
            k=2
            while k<len(at) and at[k][1][0]=='Jersey City': k+=1
            if k>2 and k+1<len(at): return [c for c in two if hud(c)]+at[2:k+(at[k][1][0]=='Newark'==at[k+1][1][0])]
        for c in at[1:]:
            if c[0]*end>t and c[1][:2]!=A or len(S)>6: break
            S.append(c)
        J=at[len(S)+1:]; h=[c for c in J[:1] if c[1][0]=='Harrison' and S]; S+=h; J=J[len(h):]; S=[c for c in S if not(c[1][:2]==A and c[0]*end==t)]; early=[t-c[0]*end for c in S if c[1][:2]==A or c[1][0]=='Jersey City']      # or only Hudson Terminal 6:41 beside Pennsylvania Station 6:35, or only Jersey City 6:38
        if not early or not J or len(S)>6 or not 2<max(early)<75 or A[0]!='New York' and all(c[1][:2]==A and not hud(c) for c in S) or not all(map(hud,S)) and (not .5<miles(at[0][1][2],J[0][1][2])<=20 or 60*miles(at[0][1][2],J[0][1][2])>75*(J[0][0]*end-t+3)): return None
        if not any(c[1][:2]==J[0][1][:2] for c in S) and len(J)>1 and J[1][1][:2]==J[0][1][:2] and J[1][0]!=J[0][0] and miles(at[0][1][2],J[0][1][2])<=20: S.append(J[0])      # when it is in Newark; the train goes on five minutes later
        return S
    for t,pg,T in list(A):
        if t['mode']!='train': continue
        own=[]
        for r in list(T):
            at={c[1][0]:c[0] for c in r[3] if loc(c)}
            if len(T)>1 and {'Newark','Jersey City','New York'}<=set(at)<={'Newark','Harrison','Jersey City','New York'} and abs(at['Jersey City']-at['New York'])<5: T.remove(r); own.append(type(r)([None,*r[1:]])); st['a column of its own']+=1; continue      # with the number of the train that it meets
            for end in(1,-1):
                if len([c for c in r[3] if loc(c)])<4: break
                side=tube(r[3],end)
                if not side: continue
                out={id(c) for c in side}; new=sorted([c[:] for c in r[3] if id(c) in out],key=lambda c:c[0]); r[3][:]=[c for c in r[3] if id(c) not in out]; st['at the start' if end>0 else 'at the end']+=1; show.append((t['operator'][:14],r[0],[f"{c[1][0]} {c[0]//60%24}:{c[0]%60:02d}" for c in new],[f"{c[1][0]} {c[0]//60%24}:{c[0]%60:02d}" for c in(r[3][:3] if end>0 else r[3][-3:])]))
                if len({c[1][:2] for c in new})>1: day=new[0][0]//1440*1440; own.append(type(r)([None,*r[1:3],[[c[0]-day,*c[1:]] for c in new],None]))
        near=[r for r in own if t['operator']=='Central Railroad of New Jersey' and all(c[1][0]!='New York' for c in r[3] if loc(c))]; own=[r for r in own if all(r is not q for q in near)]      # from Newark to Jackson Avenue in Jersey City the Jersey Central has trains of its own
        if own: A.append(({**t,'id':t['id']+'h','operator':'Hudson and Manhattan Railroad','title':'Hudson Tubes','aside':True},pg,own))
        if near: A.append(({**t,'id':t['id']+'jh','title':'Jersey City, Jackson Avenue, and Newark','aside':True},pg,near))
    print('trains of the tubes in the column of the train that they meet',dict(st)); return show
def whole(A,miles):
    """New York 9:00 PM, Lowell 4:07; Lowell 7:07, Concord 8:40; Lawrence 4:40, Portland 6:50: a branch printed in the middle of a column had cut its train in two. The two parts of one number in one table are
    one train when the second begins where the first can be in time, and another train runs from the one town to the other, or it is the next town straight on."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; at=defaultdict(dict); trips=[]; show=Counter(); some=[]
    for ti,(t,_,T) in enumerate(A):
        for r in T:
            q=[c for c in r[3] if loc(c)]; i=len(trips); trips.append((ti,t['mode'],r,q))
            for c in q: at[c[1][:2],round(c[1][2][0],1)][i]=c[0]
    by=defaultdict(list)
    for i,(ti,m,r,q) in enumerate(trips):
        if r[0] and re.search(r'\d',str(r[0])) and len(q)>1: by[ti,str(r[0]),r[1]].append(i)
    k=lambda c:(c[1][:2],round(c[1][2][0],1)); pairs=[]
    for l in by.values():
        if len(l)<2: continue
        for a in l:
            for b in l:
                if a==b: continue
                _,mode,_,p=trips[a]; q=trips[b][3]; x,y=p[-1],q[0]
                if k(x)==k(y): continue
                m=miles(x[1][2],y[1][2]); d=(y[0]-x[0])%1440
                if not 3<=d<=150 or m<2 or not 12<=60*m/d<=75 or {k(c) for c in p}&{k(c) for c in q}: continue
                air=miles(p[0][1][2],q[-1][1][2]); way=miles(p[0][1][2],x[1][2])+m+miles(y[1][2],q[-1][1][2])
                if way>1.4*air+15: continue
                other=at[k(y)]; seen=any(i not in(a,b) and trips[i][1]==mode and i in other and abs(other[i]-t)<2*d+30 for i,t in at[k(x)].items())
                if seen or d<=45 and way<=1.15*air+8: pairs.append((d,a,b))
    left,right={},{}
    for d,a,b in sorted(pairs):
        if a in left or b in right: continue
        left[a]=b; right[b]=a
    gone=set()
    for a in left:
        if a in right: continue      # the first part of each
        r=trips[a][2]; b=a
        while b in left:
            c=left[b]; q=trips[c][2][3]; end=[x for x in r[3] if loc(x)][-1][0]; first=next(x for x in q if loc(x))[0]; day=(end-first+1439)//1440*1440; r[3]=r[3]+[[x[0]+day,*x[1:]] for x in q]; r[2]=max(r[2],trips[c][2][2]); r[4:]=[r[4] or trips[c][2][4]]
            show[trips[a][1]]+=1; gone.add(id(trips[c][2])); b=c
            if len(some)<12: some.append((r[0],trips[a][3][0][1][0],trips[c][3][-1][1][0]))
    for _,_,T in A: T[:]=[r for r in T if id(r) not in gone]
    print('cut in two by a branch, whole again',dict(show),some)
TELL=False
def astray(A,G,N,key,miles,BIG,alike):
    """Romo 1:05 PM, Forrestville 1:15 PM: the map has a Romo in Mexico, and to let the train get there a whole day was put between the two. A little town that cannot be reached from any stop beside it, or only with
    half a day more than the clock shows, was misread: it is the town with a like name on the way (Rome), and the time comes back. With no such town the name stays as it was read, without a place on the map.
    A town where the company has nothing else for fifty miles, while it calls all the time at one of the same or a like name that is much nearer the way, is that one, whatever the clock says: "Cortland", New York, of the Maine Central is Portland,
    and the New Haven's Norwich is not the one in New York."""
    from rapidfuzz import fuzz
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; spot=lambda p:(key(p[0].split(' (near')[0]),p[1],round(p[2][0]*2),round(p[2][1]*2)); use=Counter(); own=Counter(); beside=Counter(); seen={}; ground=defaultdict(set); show=Counter(); lost=Counter()
    big=lambda p:max((x for la,lo,x in G.get(p[1],{}).get(key(p[0].split(' (near')[0]),()) if miles((la,lo),p[2])<8),default=0)
    for t,_,T in A:
        for r in T:
            q=[c[1] for c in r[3] if loc(c)]; l=[p for i,p in enumerate(q) if not i or p[:2]!=q[i-1][:2]]
            for p in set(l): k=spot(p); use[t['mode'],k]+=1; own[t['operator'],k]+=1; seen.setdefault((t['mode'],k),p); ground[t['operator'],round(p[2][0]),round(p[2][1])].add(k)
            for a,b in zip(l,l[1:]): beside[t['mode'],spot(a),spot(b)]+=1; beside[t['mode'],spot(b),spot(a)]+=1
    names=defaultdict(list)
    for (m,k),p in seen.items(): names[m,alike(k[0])[:1]].append((k,p))
    def folded(m): m=abs(m); return m%720 if m>=600 and m%720<=150 else m
    def alone(op,k,p):      # the company has no other town in the neighbourhood
        return not any(o!=k and miles(seen_[o],p[2])<50 for a in(-1,0,1) for b in(-1,0,1) for o in ground.get((op,round(p[2][0])+a,round(p[2][1])+b),()))
    seen_={k:p[2] for (_,k),p in seen.items()}; sole={}; twin={}; towns=defaultdict(list)
    for (op,o),n in own.items(): towns[op].append((o,n))
    def kin(op,m,k,p):      # the towns of the company with that name, or one like it, that it calls at ten times as often
        if (op,k) not in sole: sole[op,k]=alone(op,k,p)
        if not sole[op,k]: return ()
        if (op,m,k) not in twin: twin[op,m,k]=[(o,seen[m,o]) for o,n in towns[op] if o!=k and n>=10*own[op,k] and (m,o) in seen and (o[0]==k[0] or min(len(o[0]),len(k[0]))>6 and not halves(k[0],o[0]) and max(fuzz.ratio(o[0],k[0]),fuzz.ratio(alike(o[0]),alike(k[0])))>=86)]
        return twin[op,m,k]
    for t,pg,T in A:
        m=t['mode']; v=1.2 if m=='train' else .9
        if m not in('train','bus'): continue
        for r in T:
            q=r[3]; at=[]
            for c in q:
                if not loc(c): continue
                if at and at[-1][0][1][:2]==c[1][:2]: at[-1].append(c)
                else: at.append([c])
            if len(at)<2: continue
            for i in sorted(range(len(at)),key=lambda i:use[m,spot(at[i][0][1])]):
                l=at[i]; p=l[0][1]; k=spot(p)
                same=kin(t['operator'],m,k,p)
                if not same and (use[m,k]>25 or big(p)>=5000): continue
                near=[(at[j][0][1],folded(at[j][-1 if j<i else 0][0]-l[0 if j<i else -1][0])) for j in(i-1,i+1) if 0<=j<len(at) and loc(at[j][0])]
                if not near: continue
                fits=lambda z:all(miles(z,o[2])<=12+v*(d+8) for o,d in near) and (len(near)<2 or miles(near[0][0][2],z)+miles(z,near[1][0][2])<=1.35*miles(near[0][0][2],near[1][0][2])+15); here=sum(miles(p[2],o[2]) for o,_ in near)
                same=max(((own[t['operator'],o],z) for o,z in same if fits(z[2]) and sum(miles(z[2],n[2]) for n,_ in near)<.6*here),default=None)
                if same:
                    show[f'{p[0]}, {p[1]} >> {same[1][0]}, {same[1][1]}'+(f' p{pg} beside '+' & '.join(f'{o[0]}, {o[1]} {d}' for o,d in near) if TELL else '')]+=1
                    for c in l: c[1]=same[1]; c[2]&=~32
                    continue
                if use[m,k]>25 or big(p)>=5000: continue
                lone_=alone(t['operator'],k,p); part=lone_ and len(k[0])>4 and any(b.startswith(k[0]) and 0<len(b)-len(k[0])<6 for b in BIG)      # Louis(ville)
                if not part and not all(miles(p[2],o[2])>25+v*d for o,d in near): continue      # it can be reached from one of them
                if len(near)>1 and miles(near[0][0][2],p[2])+miles(p[2],near[1][0][2])<=1.15*miles(near[0][0][2],near[1][0][2]): continue      # it is on the way: the hour is wrong
                got=[]
                for s in G:
                    if s=='CU' and p[1]!='CU': continue
                    for la,lo,x in G[s].get(k[0],()):
                        if miles((la,lo),p[2])>5 and fits((la,lo)): z=(N.get((k[0],s),p[0]),s,(la,lo)); got.append((100+3*math.log10(use[m,spot(z)]+1)+(3 if s==p[1] else 0)-sum(miles(z[2],o[2]) for o,_ in near)/40,z))
                for o,z in names[m,alike(k[0])[:1]]:
                    if o==k or abs(len(o[0])-len(k[0]))>5 or not fits(z[2]) or halves(k[0],o[0]): continue
                    f=max(fuzz.ratio(o[0],k[0]),fuzz.ratio(alike(o[0]),alike(k[0]))-2); f=max(f,86) if len(k[0])>4 and o[0].startswith(k[0]) and big(z)>=100000 else f; tied=sum(beside[m,o,spot(n)] for n,_ in near)
                    if len(k[0])==len(o[0]) and sum(x!=y for x,y in zip(k[0],o[0]))==1 and big(z)>=15000: f=max(f,82)
                    if f<(75 if tied>2 else 80): continue
                    got.append((f+3*math.log10(use[m,o]+1)+min(6,tied)+(3 if own[t['operator'],o] else 0)-sum(miles(z[2],n[2]) for n,_ in near)/40,z))
                back=lambda a,b:(b-a)//1440*1440 if b-a>=1440 else 0
                if got and not lone_: got=[g for g in got if key(g[1][0])==k[0] and g[1][1]==p[1] or miles(g[1][2],near[0][0][2])<40 and beside[m,spot(g[1]),spot(near[0][0])]>2]      # the company runs there: then the hour was misread, not the town
                if got:
                    f,z=max(got); show[f'{p[0]}, {p[1]} > {z[0]}, {z[1]}'+(f' p{pg} beside '+' & '.join(f'{o[0]}, {o[1]} {d}' for o,d in near) if TELL else '')]+=1
                    for c in l: c[1]=z; c[2]&=~32
                elif lone_ and (len(near)>1 or use[m,k]<4):
                    lost[f'{p[0]}, {p[1]}'+(f' p{pg} beside '+' & '.join(f'{o[0]}, {o[1]} {d}' for o,d in near) if TELL else '')]+=1
                    for c in l: c[1]=p[0].split(' (near')[0]; c[2]|=8
                else: continue
                # the days that were only there to reach it
                for j in(i,i+1):
                    if not 0<j<len(at): continue
                    a,b=at[j-1][-1],at[j][0]; by=back(a[0],b[0])
                    if by:
                        n=next(x for x,c in enumerate(q) if c is b)
                        for c in q[n:]: c[0]-=by
                    elif got and len(near)==1 and 720<=b[0]-a[0]<1440 and loc(a) and loc(b) and miles(at[j-1][0][1][2],at[j][0][1][2])<=12+v*(folded(b[0]-a[0])+8):      # the end of the trip, in the wrong half of the day
                        n=next(x for x,c in enumerate(q) if c is b)
                        for c in q[n:]: c[0]-=720
                        for c in l: c[2]|=8
    print('astray: another town',sum(show.values()),show.most_common(400),'no place',sum(lost.values()),lost.most_common(200))
def connections(A,G,key,miles):
    """Albany to New York, and below that New York 11:15, Philadelphia, Jacksonville, Miami, Key West: a bus table prints above and below its own towns the big cities from where, and to where, other buses go on. The
    company stops nowhere on the way there, and hardly ever comes to any of these cities from a town near by that it serves. The column is cut at the last town of its own; what is above or below is a connection of the bus. -> {id of its stops: (id of the stops of the bus, 'from' or 'to')}"""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2] is not None; spot=lambda p:(key(p[0].split(' (near')[0]),p[1],round(p[2][0])); ground=defaultdict(set); out={}; show=Counter()
    big=lambda p:max((x for la,lo,x in G.get(p[1],{}).get(key(p[0].split(' (near')[0]),()) if miles((la,lo),p[2])<8),default=0)
    def towns(q):      # [[index of its first line, index of its last line, town]]
        at=[]
        for i,c in enumerate(q):
            if not loc(c): continue
            if at and at[-1][2][:2]==c[1][:2]: at[-1][1]=i
            else: at.append([i,i,c[1]])
        return at
    hops=defaultdict(Counter); near=defaultdict(set); size={}
    for t,_,T in A:
        if t['mode']!='bus': continue
        for r in T:
            g=towns(r[3])
            for a,b in zip(g,g[1:]):
                x,y=spot(a[2]),spot(b[2]); o=t['operator']; short=miles(a[2][2],b[2][2])<=40
                for p,q,c in ((x,y,a[2]),(y,x,b[2])):
                    if p not in size: size[p]=big(c)
                    hops[o][p]+=1
                    if short: near[o].add((p,q)); hops[o][p,q]+=1
    for o,l in near.items():      # its own towns: the small ones, and every city that it comes to from one of them, or from a city that is its own, on one of ten of its hops there
        own=ground[o]; own|={p for p,q in l if size[p]<10000}; again=True
        while again:
            again=False; m=Counter()
            for p,q in l:
                if p not in own and q in own: m[p]+=hops[o][p,q]
            for p,k in m.items():
                if 10*k>=hops[o][p]: own.add(p); again=True
    for t,_,T in A:
        if t['mode']!='bus': continue
        own=ground[t['operator']]; more=[]
        for r in T:
            q=r[3]; g=towns(q); m=[miles(a[2][2],b[2][2]) for a,b in zip(g,g[1:])]; a,z=0,len(g)-1; far=lambda i:spot(g[i][2]) not in own and big(g[i][2])>=10000
            while z>0 and far(z): z-=1
            while z<len(g)-1 and m[z]<60: z+=1
            while a<z and far(a): a+=1
            while a>0 and m[a-1]<60: a-=1
            if z-a<2 or a==0 and z==len(g)-1: continue
            for kind,(i,j) in (('to',(g[z][0],len(q))),('from',(0,g[a][1]+1))):
                if kind=='to' and z==len(g)-1 or kind=='from' and a==0: continue
                # the town where they meet has two lines: when the bus comes in, and when the other leaves
                i=g[z][1] if kind=='to' and g[z][1]>g[z][0] else i; j=g[a][0]+1 if kind=='from' and g[a][1]>g[a][0] else j
                l=[list(c) for c in q[i:j]]; more.append([r[0],r[1],'low',l,None]); out[id(l)]=[None,kind]; show[t['operator'],kind]+=1; more[-1].append(r)
            body=q[(g[a][1] if a else 0):(g[z][0]+1 if z<len(g)-1 else len(q))]; r[3]=body
        for l in more: r=l.pop(); out[id(l[3])][0]=id(r[3]); T.append(l)
    print('connections above and below a bus',sum(show.values()),show.most_common(12)); return out
def oneplace(keep,key,miles):
    """'No. Hollywood' of the Pacific Greyhound Lines is North Hollywood in 25 columns and Hollywood in 13: one name in the tables of one company is one place, if the two are neighbours. That which most columns have, or, of two that are nearly as
    frequent, the one that is called so. The same for a station that is known by its street: 'Bronx (138th St.)' and '138th Street' of the New York Central."""
    sign=lambda s:re.sub(r'\W*\b(Ar|Lv|Arr|Lve?)\W*$','',re.sub(r'^(Ar|Lv|A)(?=[A-Z][a-z])','',s)).strip(); W=defaultdict(Counter); street=lambda s:(m:=re.search(r'\b(\d+)(?:th|st|n?d|rd)\b\.? S',s)) and '#'+m[1]; loc=lambda c:isinstance(c[1],tuple) and c[1][2]; st=Counter(); show=Counter()
    plain=lambda s:re.sub(r'^so(?=[a-z])','south',re.sub(r'^no(?=[a-z])','north',key(s))) if re.match(r'(?i)(so|no)\.? ',s) else key(s)
    for x in keep:
        if x['m'] in('train','bus'):
            for c in x['q']:
                if loc(c):
                    W[x['m'],x['op'],plain(sign(c[4]))][c[1]]+=1
                    if s:=street(c[4]): W[x['m'],x['op'],s][c[1]]+=1
    swap={}; own=defaultdict(Counter)      # and a name that is that of a town on the map a few miles on is that town, whatever the one company that prints it seldom calls it: 'North Philadelphia' on the pages of the Louisville & Nashville
    for (_m,_o,k),C in W.items():
        for p,n in C.items():
            if key(p[0])==k: own[k][p]+=n
    for (m_,o_,k),C in W.items():
        if len(k)<8 or k[0]=='#': continue
        for p in list(C):
            if key(p[0])!=k and k!=key(p[0]+' '+p[1]) and (g:=min((o for l in(k,k+'a') for o,n in own.get(re.sub(r'(ph|fh)ila$','philadelphia',l),{}).items() if n>=10 and .3<miles(p[2],o[2])<=17),key=lambda o:miles(p[2],o[2]),default=None)): swap[(m_,o_,k),p]=g; show[f'{k}: {", ".join(p[:2])} > {", ".join(g[:2])}']+=C.pop(p); C[g]+=1
    for k,C in W.items():
        for q in [q for q in C if q[0] in('Bronx','The Bronx')]:      # the borough is New York
            if (o:=next((o for o in C if o[0]=='New York'),None)): swap[k,q]=o; show['Bronx > New York']+=C.pop(q)
        if len(C)<2 or not k[2] or k[2][0]!='#' and (len(k[2])<5 or re.search(r'term|depot|station|hotel|house|\d|junction|bus|union|central|penn|stre|ave',k[2])): continue
        (a,n),*rest=C.most_common(4)
        for b,o in rest:
            if a[:2]==b[:2] and miles(a[2],b[2])<.5 or not .3<miles(a[2],b[2])<=(8 if k[2][0]=='#' else 17) or k[2][0]=='#' and k[0]=='bus' and n<2*o: continue
            named=lambda p:key(p[0]) in(k[2],) or k[2]==key(p[0]+' '+p[1]) or k[2].startswith(key(p[0])) and ((r:=k[2][len(key(p[0])):])[:2]==p[1].lower() or len(key(p[0]))>6 and not re.fullmatch(r'w?va|n[a-z]|s[cd]|pa|ont|que|ill?|ind|[a-z]{2}',r))
            good,bad=(b,a) if named(b) and not named(a) and (n<1.35*o or key(a[0]) not in k[2] or key(b[0])==k[2]) else (a,b); swap[k,bad]=good; show[f'{k[2]}: {", ".join(bad[:2])} > {", ".join(good[:2])}']+=C[bad]
    for x in keep:
        if x['m'] not in('train','bus'): continue
        for c in x['q']:
            if loc(c) and (g:=swap.get(((x['m'],x['op'],plain(sign(c[4]))),c[1])) or swap.get(((x['m'],x['op'],street(c[4])),c[1]))): c[1]=g; st[x['m']]+=1
    print('one name, one place',dict(st),show.most_common(24))
def rightstate(keep,G,key,miles):
    """'Juliff, AL', south of Houston: the list of towns has a few under the wrong state. A town with no other of its own state within some twenty miles is in the state of those that are there. One that is not on the map, 'West Yellowstone, MO', and has neighbours
    in other states only, is in the state where the map has a town of that name beside them. The state also says what time it is there."""
    near_=defaultdict(list); new={}; W=defaultdict(list)
    for s,g in G.items():
        for l in g.values():
            for v in l: near_[round(v[0]*4),round(v[1]*4)].append((v[0],v[1],s))      # squares of a quarter of a degree
    for x in keep:
        if x['m'] not in('train','bus'): continue
        v=[]
        for c in x['q']:
            if isinstance(c[1],tuple) and (not v or v[-1]!=c[1]): v.append(c[1])
        for j,p in enumerate(v): W[p]+=[q for q in v[max(0,j-4):j]+v[j+1:j+5] if q!=p]
    for p,l in W.items():
        n,st,g=p
        if g:
            y,x=round(g[0]*4),round(g[1]*4); S=Counter(v[2] for a in(-1,0,1) for b in(-1,0,1) for v in near_.get((y+a,x+b),()) if miles(g,v[:2])>.5)
            if sum(S.values())>9 and st not in S: new[p]=(n,S.most_common(1)[0][0],g)
        elif st=='LA' and key(n) not in G.get('LA',{}) and not any(q[1]=='LA' and q[2] for q in l) and (h:=G.get('IA',{}).get(key(n))): new[p]=(n,'IA',tuple(h[0][:2]))      # 'Ia.' read as 'La.'
        elif l and not any(q[1]==st for q in l) and (at:=[q[2] for q in l if q[2]]):
            fit=min(((min(miles(a,v[:2]) for a in at),s,v) for s,h in G.items() for v in h.get(key(n),())),key=lambda f:f[:2],default=None)
            if fit and fit[0]<45: new[p]=(n,fit[1],tuple(fit[2][:2]))
    for x in keep:
        for c in x['q']:
            if isinstance(c[1],tuple) and c[1] in new: c[1]=new[c[1]]
    print('in the wrong state',len(new)); print('\n'.join(f'   {a[0]}, {a[1]} > {b[1]}' for a,b in new.items())); return list(new.items())
def offline(keep,G,N,key,miles,ZONE,named):
    """Riverside of the Boston & Albany was put near Billerica, fourteen miles from the line: every train calls there two minutes after Auburndale and four before Wellesley Farms, which are two miles apart. A town that (nearly) all of its trips
    could reach only much faster than they run, and out of their way, has the wrong place on the map, or is another one of that name; it lies between its neighbours, where the map may
    have a town that is called much the same (Norwood, read 'Notwood', was put in Northwood). -> [(old, new)]: those of which every call was moved"""
    import difflib; loc=lambda c:isinstance(c[1],tuple) and c[1][2]; moved=[]; show=[]; done=set()
    for _ in range(2):
        W=defaultdict(list); use=defaultdict(int)
        for x in keep:
            if x['m'] not in('train','bus') or x['hung']: continue
            v=[]
            for c in x['q']:
                if not loc(c): continue
                if v and v[-1][0]==c[1]: v[-1][2]=c[0]
                else: v.append([c[1],c[0],c[0],c])
                use[c[1]]+=1
            for a,b,d in zip(v,v[1:],v[2:]):
                if a[0]==d[0]: continue
                z=lambda p:60*ZONE.get(p[0][1],1); g=d[1]+z(d)-a[2]-z(a)
                if 0<g<300: W[b[0]].append((a,b,d,g,x))
        new={}; some={}
        for p,l in W.items():
            if p in done: continue
            m=1.25 if sum(o[4]['m']=='train' for o in l)*2>len(l) else 1.1; bad=[]
            for a,b,d,g,x in l:
                s=miles(a[0][2],d[0][2]); w=miles(a[0][2],p[2])+miles(p[2],d[0][2])
                if w-s>8 and w>1.6*s and w>m*(g+4): bad.append((a,b,d,g))
            if len(bad)<2 or len(bad)<=.6*len(l): continue
            at=[]
            for a,b,d,g in bad:
                f=min(.8,max(.2,((b[1]+b[2])/2+60*ZONE.get(p[1],1)-a[2]-60*ZONE.get(a[0][1],1))/g)); at.append([u+(v-u)*f for u,v in zip(a[0][2],d[0][2])])
            to=tuple(round(sorted(o[i] for o in at)[len(at)//2],2) for i in(0,1)); states=Counter(o[k][0][1] for o in bad for k in(0,2)); s=p[1] if p[1] in states else states.most_common(1)[0][0]
            said=re.sub(r"\W*(\(.*|\d+|p\.? ?o\.?)$",'',Counter(named(b[3][4]) for a,b,d,g in bad).most_common(1)[0][0],flags=re.I).strip(); fit=re.fullmatch(r"[A-Z][A-Za-z.' -]{3,}",said); n=p[0] if not fit or key(p[0])==key(said) and not(' ' in said and ' ' not in p[0]) else said
            near=[(difflib.SequenceMatcher(None,key(said),k).ratio(),k,v) for z in {s,*states} for k,l_ in G.get(z,{}).items() for v in l_ if abs(v[0]-to[0])<.09 and abs(v[1]-to[1])<.12 and miles(v[:2],to)<5 and k[:1]==key(said)[:1]] if fit else []
            if near and (o:=max(near,key=lambda o:o[0]))[0]>=.85: to=tuple(o[2][:2]); n=n if key(n)==o[1] else N.get((o[1],s),n)
            if use[p]>4*len(l):      # Winnipeg, where three buses of one table call at West Winnipeg, and two hundred trains at the station: only that table was wrong
                T={o[4]['t'] for o in l}; said_={key(named(b[3][4])) for a,b,d,g in bad}; some.update({(p,t,w):(n,s,to) for t in T for w in said_});      # the line of West Winnipeg, not that of Winnipeg where the bus sets out
                show.append(f'  only in {len(T)} table{"s" if len(T)>1 else ""}, of {use[p]} calls:')
            else: new[p]=(n,s,to)
            show.append(f'{p[0]}, {p[1]} > {n}, {s} {miles(p[2],to):.0f} mi ({len(bad)} of {len(l)}, {said}, {"/".join(sorted({a[0][0] for a,*_ in bad})[:2])})')
        if not new and not some: break
        for x in keep:
            if x['m'] in('train','bus'):
                for c in x['q']:
                    if loc(c): c[1]=some and some.get((c[1],x['t'],key(named(c[4])))) or new.get(c[1],c[1])
        moved+=new.items(); done|=set(new.values())|set(some.values())
    print('towns off their line',len(moved)); print('\n'.join('   '+s for s in show)); return moved
STATES={'ala':'AL','ariz':'AZ','ark':'AR','calif':'CA','cal':'CA','colo':'CO','conn':'CT','del':'DE','dc':'DC','fla':'FL','ga':'GA','ill':'IL','ind':'IN','iowa':'IA','kans':'KS','kan':'KS','ky':'KY','me':'ME','md':'MD','mass':'MA','mich':'MI','minn':'MN','miss':'MS','mo':'MO','mont':'MT','nebr':'NE','neb':'NE','nev':'NV','nh':'NH','nj':'NJ','nm':'NM','nmex':'NM','ny':'NY','nc':'NC','nd':'ND','ndak':'ND','ohio':'OH','okla':'OK','ore':'OR','pa':'PA','ri':'RI','sc':'SC','sd':'SD','sdak':'SD','tenn':'TN','tex':'TX','texas':'TX','utah':'UT','vt':'VT','va':'VA','wash':'WA','wva':'WV','wis':'WI','wyo':'WY','ont':'ON','que':'QC','bc':'BC','alta':'AB','man':'MB','sask':'SK','nb':'NB','ns':'NS'}      # not 'la', which is Iowa as often as Louisiana
def asprinted(keep,G,key,miles):
    """'Washington, D.C.' after Boston was put in Massachusetts, because the bus could not be in the capital so soon. But a city that is printed with its state is that city. Where the trip cannot be there in time, the line is one of another trip that
    stands in the same column, and goes."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; st=Counter(); show=Counter(); ok=lambda a,b:miles(a[1][2],b[1][2])<=30+75*max(0,b[0]-a[0]+60)/60
    for x in keep:
        if x['m'] not in('train','bus'): continue
        q=x['q']
        for c in list(q):
            m=loc(c) and re.match(r"^\W*(?:Ar|Lv|A)?\W?([A-Z][A-Za-z .'\-]+?),\s*([A-Za-z][A-Za-z. ]{0,7}?)\W*(?:\(.*|[-_=#\d*].*)?$",c[4]); s=m and STATES.get(re.sub(r'[^a-z]','',m[2].lower()))
            if not s or s==c[1][1]: continue
            g=[v for v in G.get(s,{}).get(key(m[1]),()) if v[2]>=20000]
            if not g or miles(g[0][:2],c[1][2])<60: continue
            was=c[1]; c[1]=(m[1].strip(),s,g[0][:2]); i=next(i for i,d in enumerate(q) if d is c); a=next((d for d in reversed(q[:i]) if loc(d)),None); b=next((d for d in q[i+1:] if loc(d)),None); show[f'{c[4]}: {", ".join(was[:2])}']+=1
            if a and not ok(a,c) or b and not ok(c,b): del q[i]; st['gone']+=1
            else: st['put right']+=1
    print('cities as printed',dict(st),show.most_common(16))
def daytoomany(keep,miles,ZONE):
    """Daggett 7:49, Ludlow 8:19 on the next day, thirty miles on: a line between them had a time that did not fit and was taken out, and the day it had cost stayed. No train or bus waits for a day; what comes after is a day earlier.
    And El Paso 20:05, Houston 21:40, seven hundred miles on, where a summary leaves out San Antonio: that is the next evening. No train of the time went straight on at more than an hour for sixty miles for long."""
    st=Counter()
    for x in keep:
        a=None; less=0
        for c in x['q']:
            c[0]-=less
            if not(isinstance(c[1],tuple) and c[1][2]): continue
            if a:
                d=0 if a[1][:2]==c[1][:2] else miles(a[1][2],c[1][2]); g=c[0]-a[0]+60*(ZONE.get(c[1][1],1)-ZONE.get(a[1][1],1))
                while d<400 and g-1440>=(.7*d if d>60 else 0): g-=1440; c[0]-=1440; less+=1440; st[x['m']]+=1
                if d>150 and d>(1.1 if x['m']=='bus' else 1.05 if d>300 else 1.4)*(g+10) and d>=.3*(g+1440): c[0]+=1440; less-=1440; st[x['m']+' a day too few']+=1
            a=c
    print('a day too many, or too few',dict(st))
def hiddenday(keep,G,key,miles):
    """Southern Eng. Co. 6:16, Charlotte 6:25, and one stop before that 'Gate 3', which had been put at Gate, Oklahoma: a thousand miles in nine minutes cannot be, so the trip had been given a day. It is the town that is wrong, not the day: a small
    one, far from all the others of its table. It becomes the one of its name beside its neighbours, or a stop that has only the state of these; and the day goes."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; size=lambda p:max([v[2] for v in G.get(p[1],{}).get(key(p[0]),[]) if miles(v[:2],p[2])<5] or [0]); wrong=defaultdict(Counter); near=defaultdict(list); st=Counter(); show=Counter(); table=defaultdict(Counter)
    for x in keep:
        if x['m'] in('train','bus'): S={c[1] for c in x['q'] if loc(c)}; table[x['t']].update(S); table[x['m'],x['op']].update(S)
    def alone(x,p,o):      # the table has many towns near o, and none near p but p itself; and where it has hardly any, the company
        for T in(table[x['t']],table[x['m'],x['op']]):
            a,b=(sum(q[:2]!=r[:2] and miles(q[2],r[2])<120 for q in T) for r in(p,o))
            if x['m']=='train' and a>.15*(a+b): return False
            if a+b>2 and x['m']=='bus': break
        return b>a and a<=.15*(a+b)
    def odd(x):
        v=[c for c in x['q'] if loc(c)]
        for a,b in zip(v,v[1:]):
            g=b[0]-a[0]; s=g-1440
            if g<1300 or not -45<=s<=150 or (d:=miles(a[1][2],b[1][2]))<120 or d<=60+80*max(0,s)/60: continue
            yield a,b,s
    for x in keep:
        if x['m'] not in('train','bus'): continue
        for a,b,s in odd(x):
            for p,o in((a,b),(b,a)):
                if p[1][1] not in('MX','CU') and size(p[1])<20000 and size(p[1])<=size(o[1])+5000 and alone(x,p[1],o[1]): wrong[x['t'],p[1]][o[1]]+=1; near[x['t'],p[1]].append(abs(s)); break
    new={}
    for (t,p),O in wrong.items():
        o=O.most_common(1)[0][0]; far=12+.9*min(90,max(near[t,p])); k=key(p[0]); best=min(((miles(v[:2],o[2]),s,v) for s,g in G.items() for v in g.get(k,[]) if miles(v[:2],o[2])<=far),default=None); new[t,p]=(p[0],best[1],best[2][:2]) if best else (p[0],o[1],None); show[', '.join(p[:2])+' > '+', '.join(new[t,p][:2])+('' if best else ' ?')]+=1
    also={(t,p[0]):(v,O.most_common(1)[0][0]) for ((t,p),O),v in zip(wrong.items(),new.values())}      # and wherever else the table had put that name, in other columns
    for t,T in table.items():
        for p in T:
            v=also.get((t,p[0]))
            if v and (t,p) not in new and miles(p[2],v[1][2])>120 and not any(q[:2]!=p[:2] and miles(q[2],p[2])<120 for q in T): new[t,p]=v[0]; show[', '.join(p[:2])+' > '+', '.join(v[0][:2])]+=1
    as_=defaultdict(Counter); [as_[x['t'],c[4]].update([c[1]]) for x in keep for c in x['q'] if loc(c) and (x['t'],c[1]) not in new]
    for x in keep:
        q=x['q']; hit=[i for i,c in enumerate(q) if loc(c) and (x['t'],c[1]) in new]
        if not hit: continue
        o=also.get((x['t'],q[hit[0]][1][0])); o=o and o[1]
        for i in hit: q[i][1]=new[x['t'],q[i][1]]; q[i][2]&=~32; st['stops']+=1
        for c in q:      # those that lay nowhere because the wrong town was all the trip had
            if loc(c) or not o: continue
            n=c[1][0] if isinstance(c[1],tuple) else c[1]; r=[p for p,_ in as_[x['t'],c[4]].most_common(1)] or [(p[0],o[1],p_[:2]) for p in [(re.sub(r'^A(?=[A-Z][a-z])','',n),)] for p_ in G.get(o[1],{}).get(key(p[0]),[])]
            r=[p for p in r if miles(p[2],o[2])<60]
            if r: c[1]=r[0]; st['found beside it']+=1
            elif isinstance(c[1],tuple) and c[1][1]!=o[1] and c[1][2] is None: c[1]=(c[1][0],o[1],None)
        st['trips']+=1
        for i in range(1,len(q)):
            g=q[i][0]-q[i-1][0]
            if g>=1300 and any(i-6<=h<=i+6 for h in hit) and g-1440<=150:
                for c in q[i:]: c[0]-=1440
                st['days']+=1
        for i in range(1,len(q)):      # a stop that then lies before the one above it by a few minutes keeps its place
            if q[i][0]<q[i-1][0]-60: st['back']+=1
    print('towns behind a day too many',dict(st),show.most_common(40))
def daysides(keep,miles,ZONE):
    """Salt Lake City 8:30 PM, Sacramento 3:45 AM, where four other tables print the same train at 8:30 AM: the sign beside the figures was misread, and the trip is twelve hours too short or too long. Of the two halves of the day each line of
    such a column gets the one that other tables show for the same minutes, and that makes the pace of the train an ordinary one."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; far={}; st=Counter(); show=[]; at=defaultdict(list); lines=[]
    def dist(a,b):
        k=(a[1],b[1]) if a[1]<b[1] else (b[1],a[1])
        if k not in far: far[k]=miles(a[1][2],b[1][2])
        return far[k]
    zone=lambda a,b:60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1))
    for n,x in enumerate(keep):
        l=[c for c in x['q'] if loc(c)]; lines.append(l)
        for i,c in enumerate(l): at[x['m'],c[1][:2],c[0]%720].append((n,i))
    def seen(n,m,a,b):      # the other tables with both lines: which halves of the day they show -> number of tables
        out=Counter(); had=set(); A=at[m,a[1][:2],a[0]%720]; B=defaultdict(list)
        for k,j in at[m,b[1][:2],b[0]%720]: B[k].append(j)
        for k,i in A:
            if k==n or k in had: continue
            for j in B.get(k,()):
                p,q=lines[k][i],lines[k][j]
                if j>i and 0<q[0]-p[0]<2880: had.add(k); out[p[0]//720%2,q[0]//720%2]+=1; break
        return out
    for n,x in enumerate(keep):
        m,l=x['m'],lines[n]
        if m not in('train','bus') or x['hung'] or len(l)<2: continue
        v=38 if m=='train' else 30; hop=[]; odd=False
        for a,b in zip(l,l[1:]):
            same=a[1][:2]==b[1][:2]; d=0 if same else dist(a,b); far_=d>=(25 if m=='train' else 40)
            s=seen(n,m,a,b) if far_ else {}; now=(a[0]//720%2,b[0]//720%2); hop.append((a,b,same,d,s))
            if s and any(k>s.get(now,0) and (h[0]^h[1])!=(now[0]^now[1]) for h,k in s.items()): odd=True
        if not odd: continue
        def cost(k,f,h,told=True):
            a,b,same,d,s=hop[k]; g=b[0]-a[0]
            if f!=h: g=g-720 if g>=720 else g+720
            c=-.9*min(3,s.get(((a[0]//720+f)%2,(b[0]//720+h)%2),0)) if s and told else 0
            if same: return c+(0 if -65<=g<=180 else 4 if g<0 else .8*math.log(g/180))
            g+=max(0,zone(a,b)) if g<60 else zone(a,b)
            return c+(4 if g<-65 else 0 if d<6 and g<60 else abs(math.log(max(2,g)/(3+60*d/v)))**1.3)
        best=[[0,[0]],[.35,[1]]]
        for k in range(len(hop)): best=[min(([best[f][0]+cost(k,f,h)+.35*h,best[f][1]+[h]] for f in(0,1)),key=lambda z:z[0]) for h in(0,1)]
        was=sum(cost(k,0,0) for k in range(len(hop))); c,way=min(best,key=lambda z:z[0])
        if not any(way) or c>was-.5 or sum(cost(k,way[k],way[k+1],False) for k in range(len(hop)))>sum(cost(k,0,0,False) for k in range(len(hop)))+.3: continue      # nor may it make the pace worse
        if len(way)==sum(way) : st['whole column']+=1; continue
        st['columns '+m]+=1; st['lines '+m]+=sum(way)
        show.append((x,[(e[0],e[1][0]) for e,w in zip(l,way) if w]))
        new=[l[0][0]+720*way[0]]
        for k in range(len(hop)): g=l[k+1][0]-l[k][0]; new.append(new[-1]+(g if way[k]==way[k+1] else g-720 if g>=720 else g+720))
        lift=new[0]//1440*1440
        # the lines that lie nowhere go with the line before them
        by={id(e):t-lift-e[0] for e,t in zip(l,new)}; last=by[id(l[0])]
        for e in x['q']: last=by.get(id(e),last); e[0]+=last
    print('the other half of the day',dict(st),[(x['no'],[(n,t%1440) for t,n in w][:2]) for x,w in show[:8]])
def halfrow(keep,miles,ZONE):
    """Newberg 7:40 AM, Lafayette 7:53 PM, eight miles on, and so in every column of the table: from one line on the sign beside the figures was read the wrong way round. No train waits for exactly half a day before the next town. Which side of
    the jump is wrong, all columns of the table that have it decide together: by the other tables that print the same train, by how many of its stops would fall into the small hours, and else it is the shorter side. So too where a bus would wait half a day at one town, Midway 9:02 AM and 9:17 PM; from evening to
    morning it may, unless other columns of the table do it by day."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; at=defaultdict(set); st=Counter(); show=[]
    for n,x in enumerate(keep):
        for c in x['q']:
            if loc(c): at[x['m'],c[1][:2],c[0]%1440].add(n)
    def jumps(q,bus):      # [index of the last line before, index of the first line after]
        out=[]; a=None
        for i,c in enumerate(q):
            if not loc(c): continue
            if a is not None and q[a][1][:2]!=c[1][:2]:
                g=c[0]-q[a][0]+60*(ZONE.get(c[1][1],1)-ZONE.get(q[a][1][1],1))-720
                if -4<=g<=75 and .9<(d:=miles(q[a][1][2],c[1][2]))<=45 and d/((max(0,g)+3)/60)<=70 and (g<=20 or d/((g+3)/60)>=9): out.append((a,i))
            elif a is not None and bus and i==a+1 and (-1<=c[0]-q[a][0]-720<=45 or -62<=c[0]-q[a][0]-720<=-50 and len(q)>5): out.append((a,i))
            a=i
        return out
    def told(n,x,part,late):      # the most lines that one trip of another table has at the same minutes
        hit=Counter(); towns=set()
        for c in part:
            if loc(c) and c[1][:2] not in towns: towns.add(c[1][:2]); hit.update(k for k in at[x['m'],c[1][:2],(c[0]+late)%1440] if keep[k]['t']!=x['t'])
        return max(hit.values(),default=0)
    small=lambda part,late:sum(30<=(c[0]+late)%1440<300 for c in part)/max(1,len(part)); groups=defaultdict(list); moved=set()      # two trips may share a line of the print: it is moved once
    for n,x in enumerate(keep):
        if x['m'] not in('train','bus') or x['hung']: continue
        J=jumps(x['q'],x['m']=='bus')
        if not J: continue
        q=x['q']; a,b=J[0]; big=[i for i in range(1,len(q)) if q[i][0]-q[i-1][0]>=690]; lo=max([i for i in big if i<=a] or [0]); hi=min([i for i in big if i>b] or [len(q)])
        groups[x['t'],q[a][1][:2],q[b][1][:2]].append((n,x,lo,a+1,b,hi))
    for g,l in groups.items():
        left=right=0
        if g[1]==g[2] and all(q[a-1][0]%1440>=960 and 270<=q[b][0]%1440<660 for _,x,lo,a,b,hi in l for q in [x['q']]): st['a night at one town']+=len(l); continue
        for n,x,lo,a,b,hi in l:
            q=x['q']; A,B=q[lo:a],q[b:hi]; f=lambda part:(min(6,told(n,x,part,720))-min(6,told(n,x,part,0))) if len({c[1][:2] for c in part if loc(c)})>1 else 0
            left+=f(A)+1.5*(small(A,0)-small(A,720))-.02*len(A)/len(q); right+=f(B)+1.5*(small(B,0)-small(B,720))-.02*len(B)/len(q)
        if max(left,right)<-1 and g[1]!=g[2]: st['a real wait']+=len(l); continue      # other tables have both sides as they are
        for n,x,lo,a,b,hi in l:
            q=x['q']; st[x['m'],'before' if left>right else 'after']+=1
            for c in (q[:a] if left>right else q[b:]):
                if id(c) not in moved: moved.add(id(c)); c[0]+=720 if left>right else -720
            if q[0][0]>=1440:
                for c in q: c[0]-=1440
        show.append((g[1][0],g[2][0],len(l)))
    print('half a day between neighbours',dict(st),sorted(show,key=lambda z:-z[2])[:6])
def outofreach(A,G,key,miles,great):
    """El Reno 11:35, "Calumet City" 11:51, Calumet 11:59: a stop that can be reached neither from the one before nor from the one after, while these two are close to each other, is not the town of that name in Illinois. It is the one of
    that name in reach of both, or has no place for now (located.py finds one). The days that the clock was given for the way there and back come off again. This stands before all else, since a trip with such a jump would be cut in two there."""
    st=Counter(); show=Counter(); loc=lambda c:isinstance(c[1],tuple) and c[1][2]; people=lambda p:max((g[2] for g in G.get(p[1],{}).get(key(p[0]),()) if miles(g[:2],p[2])<3),default=0)
    for t,_,T in A:
        v=1.5 if t['mode']=='train' else 1.1
        for x in T:
            q=x[3]; g=[]      # [first and last line at one town]
            for i,c in enumerate(q):
                if not loc(c): continue
                if g and q[g[-1][1]][1]==c[1]: g[-1][1]=i
                else: g.append([i,i])
            for (a0,a1),(b0,b1),(c0,c1) in zip(g,g[1:],g[2:]):
                if not all(loc(q[i]) and q[i][0] is not None for i in(a1,b0,c0)): continue
                a,b,c=q[a1][1],q[b0][1],q[c0][1]; ab,bc,ac=miles(a[2],b[2]),miles(b[2],c[2]),miles(a[2],c[2]); s,u=(q[b0][0]-q[a1][0])%720,(q[c0][0]-q[b1][0])%720
                if ab<=60 or bc<=60 or ab+bc<=4*ac+60 or ab<=20+2*v*max(5,s) or bc<=20+2*v*max(5,u) or ac>15+v*(s+u) or s+u>240: continue
                k=key(b[0]); l=[(miles(a[2],p[:2])+miles(c[2],p[:2]),z,p[:2]) for z in {a[1],c[1],*G} for p in G.get(z,{}).get(k,()) if miles(a[2],p[:2])<=8+v*max(4,s) and miles(c[2],p[:2])<=8+v*max(4,u)]; o=min(l,default=None); new=(b[0],o[1],tuple(o[2])) if o else b[0]
                d1=(q[b0][0]-q[a1][0])//720*720; d2=(q[c0][0]-q[b1][0])//720*720
                for i in range(b0,len(q)): q[i][0]-=d1+(d2 if i>b1 else 0)
                for i in range(b0,b1+1): q[i][1]=new if q[i][1]==b else q[i][1]
                if not o and people(b)>=20000:      # Chicago between Malvern and Pacific Junction: no village has that name, it is a line of another train
                    for i in range(b0,b1+1): q[i][0]=None
                st['there is one of that name' if o else 'a city, left out' if people(b)>=20000 else 'none known']+=1; show[f"{b[0]}, {b[1]}"+(f" -> {o[1]}" if o else '')+f" ({a[0]} & {c[0]})"]+=1
            if any(c[0] is None for c in q): x[3][:]=[c for c in q if c[0] is not None]
            q=[c for c in x[3] if loc(c)]      # a hamlet a hundred miles and more from the stops beside it that has the name of a great city, where the train could be as well, is that city: Los Angeles after El Paso is not the one in Texas
            for i,c in enumerate(q):
                o=great.get(key(c[1][0])); nb=[(d,abs(c[0]-d[0])) for d in(next((d for d in reversed(q[:i]) if d[1]!=c[1]),None),next((d for d in q[i+1:] if d[1]!=c[1]),None)) if d]
                if not o or miles(o[2],c[1][2])<40 or not nb or any(miles(d[1][2],c[1][2])<100 for d,_ in nb) or people(c[1])>=5000: continue
                if any(15<=miles(d[1][2],o[2])/max(1,w)*60<=(70 if t['mode']=='train' else 45) for d,w in nb): st['a great city']+=1; show[f"{c[1][0]}, {c[1][1]} -> {o[1]} ({' & '.join(d[1][0] for d,_ in nb)})"]+=1; c[1]=o
    print('stops out of reach of both their neighbours',dict(st),show.most_common(12))
def inorder(keep,miles,ZONE):
    """Cataract 7:43 AM, Alton 7:50 PM of the day before: the clock ran back between two towns, and as long as one of them was on no map nothing saw it. A part that is half a day off, or a whole one, is put right; one or two
    times that fit neither the stop before nor the one after are left out."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; st=Counter()
    known=lambda c:loc(c) and c[1][1] in ZONE; took=lambda a,c:c[0]-a[0]+60*(ZONE[c[1][1]]-ZONE[a[1][1]] if known(a) and known(c) else 0); least=lambda a,c:-62 if known(a) and known(c) else -125      # a town on the border keeps the time of either side
    falls=lambda q:[i for i in range(1,len(q)) if took(q[i-1],q[i])<least(q[i-1],q[i])]; far=lambda a,b:miles(a[1][2],b[1][2]) if loc(a) and loc(b) else 0
    for x in keep:
        q=x['q']
        if x['m'] not in('train','bus') or x['hung']: continue
        if x['m']=='bus' and len(q)>2:      # nor does a trip begin, or end, with half a day at its first town: the line belongs to another one
            if loc(q[0]) and q[0][1]==q[1][1] and q[1][0]-q[0][0]>=690: del q[0]; st['half a day before it starts']+=1
            if len(q)>2 and loc(q[-1]) and q[-1][1]==q[-2][1] and q[-1][0]-q[-2][0]>=690: del q[-1]; st['half a day after its end']+=1
        for i in falls(q):
            a,b=q[i-1],q[i]; s=next((s for s in(720,1440) if 0<=took(a,b)+s<=20+4*far(a,b)),0)
            if not s or i>1 and took(q[i-2],a)>60+4*far(q[i-2],a): continue
            st['half a day']+=1; j=next((j for j in range(i+1,len(q)) if took(q[j-1],q[j])>=s-5),len(q))      # as far as the clock springs on again
            for c in q[i:j]: c[0]+=s
        if not falls(q): continue
        best=[1]*len(q); last=[-1]*len(q)      # the most lines whose times go on
        for i in range(len(q)):
            for j in range(i):
                t=took(q[j],q[i]); w=1 if t>=-5 else .5      # a step back of an hour may be a border of the clocks
                if t>=(-5 if known(q[i]) and known(q[j]) and q[i][1][1]==q[j][1][1] else least(q[j],q[i])) and best[j]+w>best[i]: best[i]=best[j]+w; last[i]=j
        i=max(range(len(q)),key=lambda i:(best[i],-took(q[0],q[i]))); keep_=set()
        while i>=0: keep_.add(i); i=last[i]
        out=len(q)-len(keep_)
        if out<=2 and len(keep_)>=2 and 3*out<=len(q)+1: st['left out']+=out; q[:]=[c for i,c in enumerate(q) if i in keep_]
        else: st['left as it is']+=1
    print('times that ran back',dict(st))
MADE=4096      # a line of a train that the Guide does not print (network.js)
def dawdling(keep,first,miles,ZONE):
    """No bus takes nine hours from Chicago to Madison without a stop. Oshkosh 9:15 PM, Milwaukee 11:50, Chicago 3:15 AM and below it Madison 11:55: the last line is no hop from Chicago but the arrival of another bus from Oshkosh, at 11:55 PM. Measured
    against what the others take between the two towns, and against the slowest that a bus or a train goes. What explains such a hop is tried in this order: one misread time (without that stop the trip runs at a normal pace); two or three towns that hang on
    an earlier town, or lead to a later one, and are a trip of their own; and else, when more than three hours are lost, two trips that stood in one column (of trains only those without a number: a numbered one is one train, however long it waits). What is less than that may be a wait that is not printed, and stays; check.mjs counts them.
    -> [trips that came of it, numbered from first; they stand beside those they were cut from]"""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; name=lambda c:c[1][:2]; far={}; st=Counter(); show=[]; more=[]; took=defaultdict(list)
    def dist(a,b):
        k=(a[1],b[1]) if a[1]<b[1] else (b[1],a[1])
        if k not in far: far[k]=miles(a[1][2],b[1][2])
        return far[k]
    go=lambda a,b:b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)); pair=lambda m,a,b:(m,frozenset((name(a),name(b))))
    def spots(q):      # the towns of a trip: [first line, last line], as numbers of its lines
        v=[]
        for i,c in enumerate(q):
            if not loc(c): continue
            if v and name(q[v[-1][1]])==name(c): v[-1][1]=i
            else: v.append([i,i])
        return v
    def least(m,a,b): return dist(a,b)*60/(80 if m=='train' else 55)-3
    for x in keep:
        if x['m'] not in('train','bus') or x['hung'] or x['cf']=='low': continue
        q=x['q']; v=spots(q)
        for i,u in enumerate(v):
            for w in v[i+1:i+4]:
                g=go(q[u[1]],q[w[0]])
                if least(x['m'],q[u[1]],q[w[0]])<=g<1200 and g>0: took[pair(x['m'],q[u[1]],q[w[0]])].append(g)
    for l in took.values(): l.sort()
    def most(m,a,b):
        d=dist(a,b); top=d*60/(22 if m=='train' else 20)*1.2+25; l=took.get(pair(m,a,b),()); g=l[len(l)//4] if len(l)>3 else None
        return top if g is None else max(1.6*g+15,min(top,2.2*g+20))
    fits=lambda m,a,b,g:least(m,a,b)<=g<=most(m,a,b)
    def tight(m,a,b,g):      # no longer than usual, and that is not a town beside it, which fits by chance
        l=took.get(pair(m,a,b),()); return fits(m,a,b,g) and dist(a,b)>=1 and g<=15+1.5*(l[len(l)//4] if len(l)>3 else dist(a,b)*60/(35 if m=='train' else 28))
    EDGE=set('NE KS SD ND TX TN KY IN FL MI ID OR AL GA ON QC NB NV UT AZ'.split())      # where the clocks change inside a state, or did in summer: an hour more is no sign of anything
    def late(m,a,b,sure=True):      # sure: too long whatever explains it. Else: twice what others take, which counts where something does explain it (Madison 10:40, Chicago 7:20, Oshkosh 1:35 is the bus from Madison to Oshkosh)
        g=go(a,b)-60*(m=='train' or a[1][1]!=b[1][1] or a[1][1] in EDGE); h=most(m,a,b); l=took.get(pair(m,a,b),())
        if not sure and m=='bus' and len(l)>3 and g>(u:=1.6*l[len(l)//4]+15)+45 and g>1.15*u: return g-u
        return g>h+45 and g>1.5*h and g-h
    def two(m,a,b,more=0):      # two towns and nothing else, both with Ar. or both with Lv., or at less than half the pace of the others: the last lines of a column, each the time of another bus (Madison 10:40, Chicago 7:20)
        l=took.get(pair(m,a,b),()); u=len(l)>3 and l[len(l)//4]; return m=='bus' and u and dist(a,b)>25 and (go(a,b)>max(2.1*u,u+more) or a[2]&3==b[2]&3 and a[2]&3 and go(a,b)>max(1.5*u,u+150))
    place={id(x):(k,0) for k,x in enumerate(keep)}; todo=deque(x for x in keep if x['m'] in('train','bus') and not x['hung']); n=0; rounds=Counter()
    while todo:
        x=todo.popleft(); m=x['m']; q=x['q']; v=spots(q); rounds[id(x)]+=1
        if len(v)<2 or rounds[id(x)]>8: continue
        slow=[(l,i) for i in range(1,len(v)) if (l:=late(m,q[v[i-1][1]],q[v[i][0]],False))]
        if not slow and len(v)==2 and two(m,q[v[0][1]],q[v[1][0]],150): slow=[(180,1)]
        if not slow: continue
        done=False; one=m=='bus' or not x['tn'] and '-' not in str(x['no'] or '')      # the cars of a train with two numbers or a name do wait for hours between two trains
        for lost,i in sorted(slow,reverse=True):
            a,b=q[v[i-1][1]],q[v[i][0]]; say=lambda k:(st.update([k+' '+m]),show.append((k,f"{str(x['op'])[:14]} {x['no'] or ''} {a[1][0]} {a[0]%1440//60}:{a[0]%60:02} > {b[1][0]} {b[0]%1440//60}:{b[0]%60:02}")))
            # one time misread: without that town all is well, and with it the hop on its other side is wrong too
            if i>1 and v[i-1][0]==v[i-1][1] and fits(m,z:=q[v[i-2][1]],b,go(z,b)) and not fits(m,z,q[v[i-1][0]],go(z,q[v[i-1][0]])): say('one time misread'); del q[v[i-1][0]:v[i-1][1]+1]; done=True; break
            if i+1<len(v) and v[i][0]==v[i][1] and fits(m,a,z:=q[v[i+1][0]],go(a,z)) and not fits(m,q[v[i][1]],z,go(q[v[i][1]],z)): say('one time misread'); del q[v[i][0]:v[i][1]+1]; done=True; break
            tail,head=len(v)-i,i; new=None
            # the last towns are reached from an earlier one, the first ones lead to a later one. A shift of half a day or more: the clock had to go on from the line above
            if one and tail<=3 and tail<=head:
                for k in range(i-2,-1,-1):
                    j=next((j for j in(0,720,1440) if tight(m,z:=q[v[k][1]],b,go(z,b)-j)),None)
                    if j is None or not j and lost<75 or name(q[v[k][1]]) in {name(q[u[0]]) for u in v[i:]}: continue
                    z=q[v[k][1]]; new=[[z[0],z[1],2,*z[3:]]]+[[c[0]-j,*c[1:]] for c in q[v[i][0]:]]; del q[v[i][0]:]; say('another way out'); break
            if one and not new and head<=3 and head<=tail:
                for k in range(i+1,len(v)):
                    j=next((j for j in(0,720,1440) if tight(m,a,z:=q[v[k][0]],go(a,z)-j)),None)
                    if j is None or not j and lost<75 or name(q[v[k][0]]) in {name(q[u[0]]) for u in v[:i]}: continue
                    z=q[v[k][0]]; new=[[c[0]+j,*c[1:]] for c in q[:v[i-1][1]+1]]+[[z[0],z[1],1,*z[3:]]]; del q[:v[i][0]]; say('another way in'); break
            lost=late(m,a,b) or 0
            if len(v)==2 and not lost and two(m,a,b): lost=180
            if not new and (lost>=180 if m=='bus' else lost>=240 and not x['no'] and not x['tn']): new=q[v[i][0]:]; del q[v[i][0]:]; say('two trips in one column')
            if new:
                y={**x,'q':new,'i':first+len(more)}; more.append(y); place[id(y)]=(place[id(x)][0],len(more)); todo.append(y); done=True; break
        if done: todo.append(x)
        else: st['left as it is '+m]+=1; n+=sum(late(m,q[v[i-1][1]],q[v[i][0]])>0 for _,i in slow)
    # A connection printed below a bus: 'Ar. Chicago 3:15, Ar. Madison 11:55' are two of them, each from a town above. The longer part stays; of two towns none does
    odd=set()
    for x in keep:
        if x['m'] not in('train','bus') or not x['hung']: continue
        q=x['q']; v=spots(q); cut=[i for i in range(1,len(v)) if late(x['m'],q[v[i-1][1]],q[v[i][0]])>=180 or x['m']=='bus' and late('bus',q[v[i-1][1]],q[v[i][0]],False)]
        if not cut: continue
        a,b=max(zip([0]+cut,cut+[len(v)]),key=lambda p:p[1]-p[0]); st['connection to two towns']+=1
        if b-a<2: odd.add(id(x))
        else: q[:]=q[v[a][0]:v[b-1][1]+1]
    keep[:]=[x for x in keep if id(x) not in odd]
    keep+=more; keep.sort(key=lambda x:place[id(x)]); lone=[x for x in keep if x['m'] in('train','bus') and not x['hung'] and len({c[1][:2] for c in x['q'] if loc(c)})<2 and len(x['q'])<3 and id(x) in rounds and rounds[id(x)]>1]; gone={id(x) for x in lone}
    keep[:]=[x for x in keep if id(x) not in gone]; print('hops that take far too long',dict(st),'| pieces of one town left out',len(gone),'| hops left',n)
    for k in sorted({k for k,_ in show}): print('  ',k,[t for q,t in show if q==k][::max(1,sum(q==k for q,_ in show)//12)])
    return more
def otherhalf(keep):
    """A train that is printed twice, once of them half a day off: 'Dallas 7.30, Greenville 9.15' is No. 6 of the morning, whose cars from Fort Worth, and whose line in the table on the page before, have the same times twelve hours earlier. Two trains are such doubles where three towns and four in five of the times of one are those of the
    other twelve hours on, and they share a number, or one has none and few trains run there. An hour that stands where the number should, 'No. 425', is none. Trains that run every hour have such doubles by nature. The one that is off is the one that two others are against and none is for; of two alone the one that says less of the train,
    unless the other waits half a day somewhere before."""
    loc=lambda c:isinstance(c[1],tuple); T=[x for x in keep if x['m']=='train' and len({c[1][:2] for c in x['q'] if loc(c)})>=3]; at=defaultdict(set); calls=defaultdict(set); show=[]; figures=[set(re.findall(r'\d+',str(x['no'] or ''))) for x in T]
    clock=[x['d'] is None and bool(re.fullmatch(r'(1[0-2]|[1-9])[0-5]\d',str(x['no'] or ''))) for x in T]; W=[None]*len(T)
    def put(i):
        for k in W[i] or (): at[k].discard(i)
        W[i]={(c[1][:2],c[0]%1440) for c in T[i]['q'] if loc(c)}
        for k in W[i]: at[k].add(i); calls[k[0]].add(i)
    for i in range(len(T)): put(i)
    ends=[[c[1][:2] for c in x['q'] if loc(c)] for x in T]; few=lambda i:len(calls[ends[i][0]]&calls[ends[i][-1]])<24      # both ways, in all the tables that print them
    def like(i,off):      # the others that are this one, at its hours or twelve off
        C=Counter(j for p,m in W[i] for j in {j for d in(-1,0,1) for j in at.get((p,(m+off+d)%1440),())} if j!=i); out=[]
        for j,n in C.items():
            own=figures[i]&figures[j]; a,b=T[i],T[j]
            if n<3 or n<.8*min(len(W[i]),len(W[j])) and not(own and n>=5): continue
            if a['t']==b['t'] and not own or not own and not((clock[i] or clock[j] or not a['no'] or not b['no']) and few(i) and few(j)): continue
            out.append(j)
        return out
    def turn(i,why,back=0,by=720):
        x=T[i]
        for c in x['q'][back:]: c[0]+=by
        put(i); show.append(f"{x['no']} {x['q'][back][4]} {x['q'][back][0]//60%24}:{x['q'][back][0]%60:02} > {x['q'][-1][4]} {why}")
    byno=defaultdict(set)
    for i,x in enumerate(T):
        if len(figures[i])==1: byno[x['op'],int(min(figures[i]))].add(i)
    def fits(i,others):      # is it at its hour among the trains of the next numbers, 326 between 324 and 328? None where there are none
        if len(figures[i])!=1: return None
        n=int(min(figures[i])); p,m=next((c[1][:2],c[0]) for c in T[i]['q'] if loc(c)); l=[(c[0]-m)%1440 for d in(-8,-6,-4,-2,2,4,6,8) for j in byno.get((T[i]['op'],n+d),()) if j not in others for c in T[j]['q'] if loc(c) and c[1][:2]==p]
        return None if len(l)<2 else sum(min(g,1440-g)<=360 for g in l)*2>len(l)
    doubt={i:l for i in range(len(T)) if (l:=like(i,720))}
    for i in sorted(doubt,key=lambda i:-len(doubt[i])):
        l=like(i,720)
        if (len({T[j]['t'] for j in l})>1 or len(l)>1 and any(T[j]['t']==T[i]['t'] for j in l)) and not like(i,0): turn(i,f'as {len(l)} others')
    for i in doubt:
        x=T[i]
        if not (l:=like(i,720)) or like(i,0): continue
        for j in l:
            y=T[j]; q=y['q']; k=next((k for k in range(1,len(q)) if q[k][0]-q[k-1][0]>=720),None)
            if k and not like(j,0) and all((c[1][:2],(c[0]+720)%1440) not in W[i] for c in q[:k-1] if loc(c)): turn(j,'waited half a day',k,-720); break
            if len(W[j])<len(W[i]) or not y['no'] and not y['d']: continue
            own=fits(i,{i,j}); its=fits(j,{i,j})
            if own and not its and figures[i]&figures[j] and not like(j,0): turn(j,f"as {x['no']}"); break
            if own: continue
            if clock[i] and not figures[i]&figures[j]: x['no']=y['no']
            turn(i,f"as {y['no']}"); break
    print('half a day off, like the same train elsewhere',len(show),show[:60])
def suburban(keep,key,miles):
    """The North Shore prints its trains to Milwaukee with their calls in Skokie and Northfield on the page of the locals: Chicago 7:00, Skokie 7:37, and nothing more. It is the train that leaves Chicago at 7:00 on the same days on the next page, and its
    first call there comes later than that. No numbers are printed that would say so. Such a piece gives its calls to the train and is none of its own."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; at=defaultdict(list); gone=set(); show=Counter(); same=defaultdict(list)
    for x in keep:
        if x['m']=='train' and not x['no'] and not x['tn'] and not x['hung'] and x['q'] and loc(x['q'][0]): at[x['op'],x['d'],x['q'][0][1][:2],x['q'][0][0]%1440].append(x)
    for l in at.values():
        for x in l:
            L=[c for c in x['q'] if loc(c)]; towns={c[1][:2] for c in L}; a=L[0]
            if not all(isinstance(c[1],tuple) for c in x['q']) or not loc(x['q'][-1]) or not 2<=len(towns)<=4: continue
            for y in l:
                if y is x or id(y) in gone or y['t']==x['t']: continue
                M=[c for c in y['q'] if loc(c)]; i=next((i for i,c in enumerate(M) if c[1][:2]!=a[1][:2]),None)
                if i is None or len({c[1][:2] for c in M})<=len(towns): continue
                b=M[i]; e=L[-1]; more=[c for c in x['q'] if c[1][:2]!=a[1][:2]]; move=M[0][0]-a[0]
                if not e[0]-a[0]<b[0]-M[0][0] or towns&{c[1][:2] for c in M[i:]} or miles(a[1][2],e[1][2])+miles(e[1][2],b[1][2])>1.25*miles(a[1][2],b[1][2])+3: continue
                k=next(j for j,c in enumerate(y['q']) if c is b); y['q'][k:k]=[[c[0]+move,c[1],0,*c[3:]] for c in more]; gone.add(id(x)); show[f"{x['op'][:24]}: {a[1][0]} > {b[1][0]}"]+=1; same[x['op'],a[1][:2],b[1][:2]].append((M[-1][1][:2],[(c[1],(c[0]-a[0])/(b[0]-M[0][0])) for c in more])); break
    keep[:]=[x for x in keep if id(x) not in gone]; told={}; n=0
    # The page of the locals has only the trains one way, and says that as many run the other. Where nearly every train that goes from here to the next town makes these calls, so do those that come from there: at the same share of the way, and as a guess (MADE)
    for (op,a,b),l in same.items():
        ends={z for z,_ in l}; out=[x for x in keep if x['op']==op and x['m']=='train' and [c[1][:2] for c in x['q'] if loc(c) and c[1][:2]!=a][:1]==[b] and x['q'][0][1][:2]==a and x['q'][-1][1][:2] in ends]; often=Counter(t for _,m in l for t in {c[0] for c in m})
        towns=[t for t,k in often.items() if k>.8*len(l)]; share={t:sorted(p for _,m in l for u,p in m if u==t) for t in towns}
        if len(l)<8 or not towns or len(out)>.25*len(l) or any(t[:2]==c[1][:2] for t in towns for x in keep if x['op']==op and x['q'][-1][1][:2]==a and x['q'][0][1][:2] in ends for c in x['q'] if loc(c)): continue
        for x in keep:
            q=x['q']
            if x['op']!=op or x['m']!='train' or x['q'][-1][1][:2]!=a or q[0][1][:2] not in ends: continue
            j=next(i for i,c in enumerate(q) if loc(c) and c[1][:2]==a)
            if not j or q[j-1][1][:2]!=b: continue
            u,v=q[j-1][0],q[j][0]; q[j:j]=[[round(v-(v-u)*share[t][len(share[t])//2]),t,MADE,None] for t in sorted(towns,key=lambda t:-share[t][len(share[t])//2])]; n+=1
            told[x['t']]=f"The Guide prints the call{'s'*(len(towns)>1)} at {' and '.join(t[0] for t in towns)} only for the trains the other way, and says that as many run this way. That this train calls there too, and when, is our guess."
    print('calls of a train printed on another page',len(gone),show.most_common(12),'and guessed for those the other way',n); return told
def within(keep,A,key):
    """The stations inside a town that only a sentence of the page has, with the minutes that a train takes to them (tools/city_stops.txt): Belmont Avenue, 14 minutes from the Loop."""
    from pathlib import Path
    of=defaultdict(list); n=0
    for l in Path(__file__).with_name('city_stops.txt').read_text(encoding='utf8').splitlines():
        if not l.strip() or l[0]=='#': continue
        head,rest=l.split(' = ',1); book,page,kind=head.split(); town,here,*on=rest.split(' | '); town,_,also=town.partition(' = '); t,st=town.rsplit(', ',1); of[book,int(page),kind].append((key(t),st,also,here,[(w.rsplit(' ',1)[0],int(w.rsplit(' ',1)[1])) for w in on]))
    its={(key(c[1][0]),c[1][1]):c[1] for x in keep for c in x['q'] if isinstance(c[1],tuple)}
    for x in keep:
        t,pg,_=A[x['t']]
        for name,st,also,here,on in of.get((t['id'].split('_')[0],pg,x['m']),()):
            q=x['q']; is_=lambda c:isinstance(c[1],tuple) and (key(c[1][0])==name or also and key(c[1][0])==key(also)) and c[1][1]==st; made=lambda c,s,k:[c[0]+k,c[1],MADE,(s,0),*c[4:]]
            if len(q)<2 or is_(q[0])==is_(q[-1]): continue
            c=q[0] if is_(q[0]) else q[-1]; c[3]=(here if key(c[1][0])==name else also,0); c[1]=its[name,st]; next_=abs(q[1][0]-q[0][0]) if c is q[0] else abs(q[-1][0]-q[-2][0]); fits=[(s,k) for s,k in on if k<next_]; n+=1
            x['q']=[c,*[made(c,s,k) for s,k in fits],*q[1:]] if c is q[0] else [*q[:-1],*[made(c,s,-k) for s,k in fits[::-1]],c]
    print('stations inside a town by a sentence, trips',n)
def guessed(keep,A,first):
    """Trains that the Guide only says to run (tools/guessed.txt). -> [trips to add, numbered from first], {table: what the site says of them}"""
    from pathlib import Path
    new=[]; told={}
    for l in (Path(__file__).with_name('guessed.txt')).read_text(encoding='utf8').splitlines():
        if not l.strip() or l[0]=='#': continue
        head,text=l.split(': ',1); place,ends=head.split(' = '); place,_,by=place.partition(' by '); book,page,*how=place.split(); ends=set(ends.split(' | '))      # how: 'at once', the bus goes back as soon as it has come; by: only the trains that call at this town
        for x in keep:
            t,pg,_=A[x['t']]; q=x['q']
            if pg!=int(page) or (t['mode']=='bus')!=(book=='bus') or not isinstance(q[-1][1],tuple) or ', '.join(q[-1][1][:2]) not in ends or by and not any(isinstance(c[1],tuple) and ', '.join(c[1][:2])==by for c in q): continue
            at=(q[-1][0]-q[0][0])*bool(how); back=[[at+q[0][0]+q[-1][0]-c[0],c[1],(2 if i==len(q)-1 else 1 if i==0 else 0)|MADE,*c[3:]] for i,c in enumerate(q)][::-1]
            new.append({**x,'q':back,'no':None,'tn':None,'hung':None,'i':first+len(new)}); told[x['t']]=text.strip()
    print('guessed from the other way',len(new)); return new,told
DAYS_={'D':'daily','X':'except_sunday','S':'sunday_only','K':'saturday_only','W':'mon_tue_wed_thu_fri','T':'except_saturday','M':'except_monday','E':'saturdays_sundays','F':'friday_only','G':'fri_sat','O':'monday_only'}
def worded(keep,A,first,key,daybits,G,miles):
    """Trains and buses that the Guide gives in a sentence below a table (tools/in_words.txt): "Additional Train - Leaves Salt Lake City 10:30 p.m., arrives Ogden 11:40 p.m." What is printed stands as printed. The stops on the way are those of the trip of
    these tables that is most like it, and their times lie between the printed ones in the proportion in which they do there; the same for a town of which only the name is given. Where no table goes that way, they lie between them by the miles, and past the last printed one a train makes 25 miles an hour. All that is not printed is marked MADE. -> trips to add, numbered from first"""
    from pathlib import Path
    kk=lambda c:(key(c[1][0]),c[1][1]) if isinstance(c[1],tuple) else None; rows=[]; new=[]; alone=[]; twice=[]; tables={}; known={}
    def tell(w,start):
        if w=='?': return None,1
        if w[0] in '+~' and ':' not in w: return start+int(w[1:]),w[0]=='~'
        h,m=map(int,w.lstrip('~')[:-1].split(':')); return h%12*60+m+720*(w[-1]=='p'),w[0]=='~'
    for l in Path(__file__).with_name('in_words.txt').read_text(encoding='utf8').splitlines():
        if m:=re.fullmatch(r'place (.+), (\w\w) = (\S+) (\S+)',l): known[key(m[1]),m[2]]=(m[1],m[2],(float(m[3]),float(m[4]))); continue
        m=re.fullmatch(r'(rail|bus) (\d+) (train|bus|mixed|motor|ferry) (.+?) = (.+?): (.+)',l)
        if not m: assert not l.strip() or l[0]=='#',l; continue
        depots=[(z:=re.fullmatch(r'(.+?) \((.+)\), (\w\w)',t)) and z[2] for t in m[5].split(' > ')]; said=' > '.join(f'{z[1]}, {z[3]}' if (z:=re.fullmatch(r'(.+?) \((.+)\), (\w\w)',t)) else t for t in m[5].split(' > '))      # New York (Rockefeller Center Terminal), NY: the place in the town
        towns=[(key(t.rsplit(', ',1)[0]),t.rsplit(', ',1)[1]) for t in said.split(' > ')]; d='D'
        for w in m[6].split(', '):
            z=re.fullmatch(r'(?:([DXSKWTMEFGO]|\{\w+\})(?:#(\w+))? )?(.*)',w); d=z[1] or d; v=z[3].split(); v+=['?']*(len(towns)-len(v)); assert len(v)==len(towns),(l[:60],w)
            rows.append((m[1],int(m[2]),m[3],m[4],towns,d,z[2],v,said,depots))
    pages={(b,p+i) for b,p,*_ in rows for i in(-1,0,1)}; need={t for r in rows for t in r[4]}; place=defaultdict(Counter); near=defaultdict(list); at=defaultdict(list); seen={}
    for x in keep:
        t,pg,_=A[x['t']]; b=t['id'].split('_')[0]
        if (b,pg) in pages: near[b,pg].append(x)
        for i,c in enumerate(x['q']):
            if c[1] not in seen: seen[c[1]]=kk(c)
            if seen[c[1]] in need: place[seen[c[1]]][c[1]]+=1; at[x['m'],seen[c[1]],c[0]%1440].append((x,i))
    def lies(town,towns):      # where it is; the one nearest to the other towns of the line where no table has it
        if town in known: return known[town]
        if place[town]: return place[town].most_common(1)[0][0]
        L=G.get(town[1],{}).get(town[0],()); near_=[known[t][2] for t in towns if t in known]+[place[t].most_common(1)[0][0][2] for t in towns if place[t] and place[t].most_common(1)[0][0][2]]; name=next(n for n in names if (key(n.rsplit(', ',1)[0]),n.rsplit(', ',1)[1])==town).rsplit(', ',1)[0]
        return (name,town[1],min(L,key=lambda g:(sum(miles(g,o) for o in near_),-g[2]))[:2]) if L else None
    names=[n for r in rows for n in r[8].split(' > ')]
    def along(q,towns):      # the lines at which it calls at them, in that order: it leaves the first, and comes to the others
        k=[kk(c) for c in q]; out=[]; i=-1
        for t in towns:
            i=next((j for j in range(i+1,len(k)) if k[j]==t),None)
            if i is None: return None
            if not out:
                while i+1<len(k) and k[i+1]==t: i+=1
            out.append(i)
        return out
    turned=lambda q:[[q[0][0]+q[-1][0]-c[0],*c[1:]] for c in q][::-1]
    for book,page,how,firm,towns,d,no,v,said,depots in rows:
        mode='bus' if how=='bus' else 'train'; kind=MADE//2 if how=='ferry' else {'mixed':2*MADE,'motor':4*MADE}.get(how,0); d=DAYS_.get(d) or d[1:-1]+'_only'*('_' not in d); T=[]; made=[]; start=tell(v[0].split('/')[-1],0)[0]
        for w in v:
            two=[tell(z,start) for z in w.split('/')]; t=[]
            for z,g in two:
                last=next((y[-1] for y in T[::-1] if y[-1] is not None),None) if not t else t[-1]
                while z is not None and last is not None and z<last and g==0: z+=1440
                t.append(z)
            T.append(t); made.append(two[0][1])
        bits=daybits(d)[1]
        if any(j is not None and daybits(y['d'])[1]&bits and (T[-1][0] is None or made[-1] or abs((y['q'][j][0]-T[-1][0]+720)%1440-720)<=3) for y,i in at[mode,towns[0],start%1440] for j in [next((j for j in range(i+1,len(y['q'])) if kk(y['q'][j])==towns[-1]),None)]): twice.append(f'{page} {said} {v[0]}'); continue
        C=[]
        for pg in(page,page-1,page+1):
            for x in near[book,pg]:
                if mode!=x['m']: continue      # a bus along the line does not stop where the trains do
                for back,q in enumerate((x['q'],turned(x['q']))):
                    k=along(q,towns)
                    if k: C.append((q,k,back,x))
            if C: break
        whole=T[-1][0] is not None; span=(T[-1][0]-start) if whole else 0
        def unlike(c):
            q,k,back,x=c; a,b=q[k[0]],q[k[-1]]; n=len({kk(z) for z in q[k[0]:k[-1]+1]})
            return (back,round(abs(b[0]-a[0]-span)/8),-n) if whole else (back,min((a[0]-start)%1440,(start-a[0])%1440)+300*(not daybits(x['d'])[1]&bits),-n)
        y=min(C,key=unlike) if C else None; q=[]
        P=[lies(t,towns) for t in towns]
        if y is None and None not in P:
            far=[0]
            for a,b in zip(P,P[1:]): far.append(far[-1]+max(.5,miles(a[2],b[2])) if a[2] and b[2] else far[-1]+5)
            for i in range(1,len(T)):
                if T[i][0] is None: j=next((j for j in range(i,len(T)) if T[j][0] is not None),None); a=T[i-1][-1]; T[i]=[a+max(1,round((T[j][0]-a)*(far[i]-far[i-1])/(far[j]-far[i-1]) if j else (far[i]-far[i-1])*(6 if how=='ferry' else 3)))]
        for i,town in enumerate(towns):
            p=P[i]
            if p is None: alone.append(f'{page} no place {town}'); q=[]; break
            if y:
                L,k=y[0],y[1]
                if i:
                    a,b=L[k[i-1]],L[k[i]]
                    while T[i][0] is None and b[0]<a[0]: b=[b[0]+1440,*b[1:]]
                    if T[i][0] is None: T[i]=[T[i-1][-1]+b[0]-a[0]]
                    lo,hi=T[i-1][-1],T[i][0]; way=b[0]-a[0]
                    if way>0 and hi>lo: q+=[[lo+round((c[0]-a[0])*(hi-lo)/way),c[1],MADE|kind,c[3] if y[3]['m']==mode else None,*c[4:]] for c in L[k[i-1]+1:k[i]] if kk(c) not in towns and a[0]<=c[0]<=b[0]]
                p=L[k[i]][1]
            q+=[[t,p,MADE*bool(made[i])|kind,(depots[i],0) if depots[i] else None] for t in T[i]]
        if not q: continue
        q[0][2]|=2; q[-1][2]|=1; own=y and firm=='-'
        if firm=='-' and not y: firm=(Counter(A[x['t']][0]['operator'] for x in near[book,page] if x['m']==mode) or Counter(A[x['t']][0]['operator'] for x in near[book,page]) or Counter([None])).most_common(1)[0][0]
        if not firm: alone.append(f'{page} no company {said}'); continue
        if own: t=y[3]['t']
        else:
            if (page,mode,firm) not in tables: tables[page,mode,firm]=len(A); A.append(({'id':f'{book}_{page:04}_w{len(tables)}','mode':mode,'operator':firm,'table':None,'effective':None,'title':None},page,[]))
            t=tables[page,mode,firm]
        new.append(dict(tn=None,t=t,m=mode,op=A[t][0]['operator'],no=no,d=d,cf='high',q=q,s=frozenset((kk(c),c[0]%1440) for c in q),hung=None,i=first+len(new),worded=True))
    print('given only in words',len(rows),'trips',len(new),'printed in a table as well',len(twice),twice[:12],'no trip to go by',len(alone),sorted(set(alone))[:40]); return new
def surer(keep,miles,ZONE):
    """A column that was hard to read got the mark 'low' from its figures alone, before anything was known of the towns. Since then its towns and times were put right with the help of the others. If now each hop takes as long as the trips that were
    read well take there, it is as good as they are. A column that sat one line off, or had a wrong hour, would not pass: some of its hops would be too long and others too short.
    Misreadings are never alike: a hop that takes the same minutes in three more columns of the table was read rightly, also where the clock goes back an hour in the middle of Kentucky."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; took=defaultdict(list); far={}; out=[]
    def dist(a,b):
        k=(a,b) if a<b else (b,a)
        if k not in far: far[k]=miles(a[2],b[2])
        return far[k]
    def hops(x):
        v=[]; last=None      # one entry a town: [town, there, gone]
        for c in x['q']:
            if not loc(c): continue
            if v and v[-1][0][:2]==c[1][:2]: v[-1][2]=c[0]
            else: v.append([c[1],c[0],c[0]])
        return [(a[0],b[0],b[1]-a[2]+60*(ZONE.get(b[0][1],1)-ZONE.get(a[0][1],1))) for a,b in zip(v,v[1:])]
    H=[hops(x) if x['m'] in('train','bus') and not x['hung'] else [] for x in keep]
    for x,h in zip(keep,H):
        if x['cf']=='low': continue
        for a,b,g in h:
            if 0<=g<1200: k=(x['m'],a[:2],b[:2]) if a[:2]<b[:2] else (x['m'],b[:2],a[:2]); took[k].append(g)
    mid={k:sorted(v)[len(v)//2] for k,v in took.items()}; count={k:len(v) for k,v in took.items()}; mates=defaultdict(list)
    for n,(x,h) in enumerate(zip(keep,H)):
        for a,b,g in h: mates[x['t'],a[:2],b[:2]].append((g,h[0][0][:2],x['q'][0][0]%1440))
    def alike(x,a,b,g): return len({o for w,_,o in mates[x['t'],a[:2],b[:2]] if abs(w-g)<=max(2,.06*abs(g))})      # columns of the table, this one with them, that take as long there
    def verdict(x,h):
        if not h: return 'nothing'
        same=off=0; pace=between_=0
        for a,b,g in h:
            d=dist(a,b); lo,top=(9,75) if x['m']=='train' else (8,60)
            if g<-3 or d>8+top*(max(0,g)+4)/60:
                if g<-65 or d>8+top*(max(0,g+60)+4)/60 or alike(x,a,b,g)<4: return 'too fast'
                same+=1; continue
            k=(x['m'],a[:2],b[:2]) if a[:2]<b[:2] else (x['m'],b[:2],a[:2]); own=0 if x['cf']=='low' else 1
            if count.get(k,0)>own:
                if abs(g-mid[k])<=max(5,.3*mid[k]) or alike(x,a,b,g)>3: same+=1
                elif mid[k]/1.8-4<=g<=1.8*mid[k]+8: between_+=1      # a local beside expresses, or a stop for a meal: neither for it nor against it
                else: off+=1
            elif d>3:
                if g<=25+60*d/lo: pace+=1; same+=alike(x,a,b,g)>3
                else: off+=1
        lost=sum(not loc(c) for c in x['q'])/len(x['q'])
        if lost>.4: return 'towns unknown'
        if off>.2*(same+off+pace+between_) or same+pace<between_ or off and between_ and off>.12*len(h): return 'another pace'
        if same>=2 or same>=1 and len(h)<=2 or pace>=4: return 'good'
        return 'too little'
    for x,h in zip(keep,H):
        if x['m'] not in('train','bus') or x['hung']: continue
        if x['cf']=='low' and verdict(x,h)=='good': out.append(x)
    left=Counter((x['m'],verdict(x,h)) for x,h in zip(keep,H) if x['cf']=='low' and x['m'] in('train','bus') and not x['hung'])
    for x in out: x['cf']='medium'
    print('read badly and right all the same',dict(Counter(x['m'] for x in out)),'all that were read badly',dict(left))
def paced(keep,miles,ZONE):
    """No train makes a hop in half the time that all the others take: Boston 7:00, Springfield 8:12, where the best need two hours. Measured against the third best of the others both ways, so that a streamliner is not called misread.
    An arrival that is the time of the line above goes; so does the one stop without which the trip runs at a normal pace; where neither helps, a railroad's column holds two trains and is cut there, and a bus is marked (32), so that nobody is sent that way."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; name=lambda c:c[1][:2]; far={}; st=Counter(); show=[]; forked=[]
    def dist(a,b):
        k=(a[1],b[1]) if a[1]<b[1] else (b[1],a[1])
        if k not in far: far[k]=miles(a[1][2],b[1][2])
        return far[k]
    zone=lambda a,b:60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)); pair=lambda m,a,b:(m,frozenset((name(a),name(b))))
    LIMIT={'train':((40,60,.62),(12,72,.5),(6,85,.5)),'bus':((48,48,.62),(12,55,.5),(6,62,.4))}
    def hurried(m,a,b,took=None):      # None: only by its speed
        d=dist(a,b); g=b[0]-a[0]+max(0,zone(a,b)); o=None      # a railroad changes its clocks at a division point, not at the state line
        if d<6: return g<-65
        if took is not None: o=took.get(pair(m,a,b)); o=o[max(2,len(o)//12)] if o and len(o)>4 else None
        for D,v,k in LIMIT[m]:
            if d>=D and 60*d>=v*max(1,g):
                if took is None: return True
                if o is None: return 60*d>(95 if m=='train' else 70)*max(1,g)+300
                return g<k*o and not(d<140 and .7*o<=g+60<=1.6*o and (m=='bus' or ZONE.get(a[1][1],1)!=ZONE.get(b[1][1],1)))      # an hour less where the clocks change, or summer time begins
        return False
    def spots(q):      # the towns of a trip: [first line, last line], as numbers of its lines
        v=[]
        for i,c in enumerate(q):
            if not loc(c): continue
            if v and name(q[v[-1][1]])==name(c): v[-1][1]=i
            else: v.append([i,i])
        return v
    todo=[]; want=set()
    for x in keep:
        m=x['m']
        if m not in LIMIT or x['hung']: continue
        q=x['q']; v=spots(q)
        if len(v)>2 and all(q[b[0]][0]<=q[a[1]][0] for a,b in zip(v,v[1:])) and q[v[-1][1]][0]<q[v[0][0]][0]-10: q.reverse(); v=spots(q); st['read from the bottom up']+=1
        if any(hurried(m,q[v[i-1][1]],q[v[i][0]]) for i in range(1,len(v))):
            todo.append(x)
            for i in range(1,len(v)):
                if hurried(m,q[v[i-1][1]],q[v[i][0]]):
                    near=[q[v[j][0]] for j in range(max(0,i-2),min(len(v),i+2))]; want|={pair(m,a,b) for k,a in enumerate(near) for b in near[k+1:]}
    towns={(m,n) for m,p in want for n in p}; took=defaultdict(list)
    for x in keep:
        m=x['m']; q=[c for c in x['q'] if loc(c) and (m,name(c)) in towns]
        for i,a in enumerate(q):
            for b in q[i+1:i+60]:
                if (p:=pair(m,a,b)) in want and name(a)!=name(b) and (g:=b[0]-a[0]+zone(a,b))>0: took[p].append(g)
    for l in took.values(): l.sort()
    more=[]
    for x in todo:
        m,q=x['m'],x['q']; i=1; left=40
        fast=lambda a,b:hurried(m,a,b,took)
        while left:
            left-=1; v=spots(q)
            if i>=len(v): break
            (a0,a1),(b0,b1)=v[i-1],v[i]; a,b=q[a1],q[b0]
            if not fast(a,b): i+=1; continue
            st['found '+m]+=1
            if b1>b0 and q[b1][0]>b[0] and not fast(a,q[b1]): del q[b0:b1]; st['arrival read from the line above']+=1; continue
            if a1>a0 and q[a0][0]<a[0] and not fast(q[a0],b): del q[a0+1:a1+1]; st['departure read from the line below']+=1; continue
            z=q[v[i-2][1]] if i>1 else None; c=q[v[i+1][0]] if i+1<len(v) else None
            slow=lambda p,r:(lambda g,o:abs(math.log(max(1,g)/max(1,o))))(r[0]-p[0]+zone(p,r),(lambda l:l[len(l)//2] if l and len(l)>4 else 2+dist(p,r)*60/(38 if m=='train' else 30))(took.get(pair(m,p,r))))
            noa=(z is None or not fast(z,b)) and not(z is None and len(v)<3); nob=(c is None or not fast(a,c)) and not(c is None and len(v)<3)
            if m=='train' and b[0]<a[0] and i>1 and len(v)-i>1 and all(q[k][0]>b[0] for k,_ in v[:i]):      # Forest Hills 6:57, Jamaica 7:02, Brooklyn 6:46, East New York 6:51: from here on it is the train from the other terminal
                rest=q[b0:]; del q[b0:]; day=rest[0][0]//1440*1440
                for c in rest: c[0]-=day
                more.append({**x,'q':rest,'cut':x}); st['another train from here']+=1; x=more[-1]; q=rest; i=1; continue
            if m=='train' and noa and nob:      # Toledo 3:15, Chicago 7:10, Indianapolis 6:40, St. Louis 11:30: the train parts, and the column has both ends one after the other. A town on the way between the two others was only misread
                p,r,s=(a,b,c) if c is not None else (z,a,b)
                if p is not None and dist(p,r)+dist(r,s)-dist(p,s)>15+.25*dist(p,s):
                    one=[c_[:] for k,c_ in enumerate(q) if not b0<=k<=b1] if z is None else [c_[:] for c_ in q[:a1+1]]
                    if len(show)<4000 and len(forked)<4000: forked.append((x['no'],q[a1][1][0],b[1][0],b[0]-a[0]))
                    more.append({**x,'q':one,'cut':x}); del q[a0:a1+1]; st['parted']+=1; i=max(1,i-1); continue
            # without which of the two does it run at a normal pace? One that lies off the way was printed for another train
            if noa and nob: cost=[(slow(z,b) if z else .8)+(slow(b,c) if c else 0),(slow(a,c) if c else .8)+(slow(z,a) if z else 0)]; noa=cost[0]<=cost[1]; nob=not noa
            if noa or nob:
                k=i-1 if noa else i; s=v[k]; st['stop dropped '+m]+=1
                if len(show)<4000: show.append((m,x['no'],q[a1][1][0],b[1][0],b[0]-a[0],q[s[0]][1][0]))
                del q[s[0]:s[1]+1]; i=max(1,i-1); continue
            if m=='train' and i>1 and len(v)-i>1:
                rest=q[b0:]; del q[b0:]; day=rest[0][0]//1440*1440
                for c in rest: c[0]-=day
                more.append({**x,'q':rest,'cut':x}); st['cut in two']+=1; x=more[-1]; q=rest; i=1; continue
            b[2]|=32; st['marked '+m]+=1; i+=1
    print('hops too quick beside the others',dict(st)); print(show[::max(1,len(show)//24)]); print('two ends of one train',forked[::max(1,len(forked)//24)]); return more
def alsoat(keep,A,key,G,miles):
    """Towns that a table has no line for, though the Guide says that its trains call there (tools/stops_at.txt): the locals between Boston and Braintree. Their times are estimated by the distance, and marked MADE. -> {table: what the page of its trains says of them}"""
    from pathlib import Path
    said={}; n=0; T=0; of=defaultdict(list); cut=lambda t:(key(t.rsplit(', ',1)[0]),t.rsplit(', ',1)[1]); kk=lambda c:(key(c[1][0]),c[1][1]) if isinstance(c[1],tuple) else None
    for l in Path(__file__).with_name('stops_at.txt').read_text(encoding='utf8').splitlines():
        m=re.fullmatch(r'(rail|bus) (\d+) (train|bus) = (.+)',l)
        if not m: assert not l.strip() or l[0]=='#',l; continue
        W=[]; stands=[cut(w) for w in m[4].split(' > ') if w[0] not in '+*(']
        for w in m[4].split(' > '):
            z=re.fullmatch(r'\(([\d.-]+) ([\d.-]+) (\d+)\)',w)
            if z: W.append(('at',(float(z[1]),float(z[2])),int(z[3])))
            elif w=='*': W.append(('any',None,None))
            elif w[0]=='+': W.append(('new',(w[1:].rsplit(', ',1)[0],cut(w[1:])[1],min(G[cut(w[1:])[1]][cut(w[1:])[0]],key=lambda g:min(miles(g,G[b][a][0]) for a,b in stands))[:2]),None))
            else: W.append(('is',cut(w),None))
        of[m[1],int(m[2]),m[3]].append(W)
    for x in keep:
        t,pg,_=A[x['t']]
        for W in of.get((t['id'].split('_')[0],pg,x['m']),()):
            q=x['q']; done=False
            for back in(0,1):
                l=W[::-1] if back else W; I=[i for i,w in enumerate(l) if w[0] in('is','any')]; k=[kk(c) for c in q]
                at=lambda i,j:l[i][0]=='any' or k[j]==l[i][1]
                for s in range(len(q)):      # the printed towns stand one after the other, each once or twice
                    j=s; P=[]
                    for i in I:
                        if j>=len(q) or not at(i,j): break
                        a=j
                        while j+1<len(q) and k[j+1] is not None and k[j+1]==k[j]: j+=1
                        P.append((a,j)); j+=1
                    if len(P)<len(I) or any(k[a] is None for a,_ in P): continue
                    out=list(q[:P[0][0]]); start=q[P[0][1]][0]; end=q[P[-1][0]][0]
                    for (i,p),(i1,p1) in zip(zip(I,P),list(zip(I,P))[1:]):
                        out+=q[p[0]:p[1]+1]; u,v=q[p[1]],q[p1[0]]; spots=[(u[1][2],u[0],None)]
                        for w in l[i+1:i1]: spots.append((w[1],end-w[2] if back else start+w[2],None) if w[0]=='at' else (w[1][2],None,w[1]))
                        spots.append((v[1][2],v[0],None)); L=[0]
                        for a,b in zip(spots,spots[1:]): L.append(L[-1]+miles(a[0],b[0]))
                        F=[y for y,z in enumerate(spots) if z[1] is not None]
                        for y,z in enumerate(spots):
                            if z[2] is None: continue
                            a=max(f for f in F if f<y); b=min(f for f in F if f>y); out.append([round(spots[a][1]+(spots[b][1]-spots[a][1])*(L[y]-L[a])/max(.1,L[b]-L[a])),z[2],MADE,None]); n+=1
                    out+=q[P[-1][0]:]; x['q']=out; done=True; T+=1
                    if x['t'] not in said: N=[w[1][0] for w in W if w[0]=='new']; said[x['t']]=f"The guide gives no times for the stops at {', '.join(N[:-1])} and {N[-1]}. They are our estimate, by the distance."
                    break
                if done: break
            if done: break
    print('towns where the trains of a table stop besides',n,'calls of',T,'trips'); return said
def upended(keep,miles,ZONE):
    """New Castle 10:21, Philadelphia 9:51: two lines that are read from below, and Shreveport 11:45 PM, Longstreet 12:40, Keatchie 12:29, Preston 12:19, Keithville 12:10: a part of a column that is. A stretch whose times fall from line to line, at the pace of a train, is turned round,
    if the way then gets no longer; where the whole trip is only such a stretch, nothing else is needed."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; near=lambda v:(v+720)%1440-720; show=[]; st=Counter()
    zone=lambda a,b:60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)); way=lambda q:sum(miles(a[1][2],b[1][2]) for a,b in zip(q,q[1:]))
    def falls(a,b):
        if not(loc(a) and loc(b)): return False
        g=min(-near(b[0]-a[0]),-near(b[0]-a[0]+zone(a,b))); d=miles(a[1][2],b[1][2]); return (0<=g<=20 if d<1.5 else 0<g<=150 and d<=110 and 60*d<=75*(g+2) and 60*d>=6*g)
    for n,x in enumerate(keep):
        q=x['q']
        if x['m'] not in('train','bus') or x['hung'] or len(q)<2: continue
        if not all(loc(c) for c in q):      # with a town that is on no map: only a whole trip whose clock falls from line to line
            k=[c for c in q if loc(c)]
            if len(q)>2 and len(k)>1 and all(near(b[0]-a[0])<0 for a,b in zip(q,q[1:])) and all(falls(a,b) for a,b in zip(k,k[1:])):
                out=[]
                for c in q[::-1]: out.append([c[0]%1440 if not out else out[-1][0]+(c[0]-out[-1][0])%1440,*c[1:]])
                x['q']=out; st['whole trips']+=1
            continue
        i=0; turned=False
        while i<len(q)-1:
            j=i
            while j<len(q)-1 and falls(q[j],q[j+1]): j+=1
            towns=len({c[1][:2] for c in q[i:j+1]}); all_=i==0 and j==len(q)-1
            if towns>=3 or towns==2 and all_ and any(near(b[0]-a[0]+zone(a,b))<0 for a,b in zip(q,q[1:])):
                p=q[i:j+1][::-1]; new=q[:i]+p+q[j+1:]
                if all_ or way(new)<=way(q)+.5:
                    out=[]
                    for k,c in enumerate(new):      # the minutes stay; the days are counted anew
                        t=c[0]%1440 if not out else out[-1][0]+((c[0]-out[-1][0]+65)%1440-65 if k<=j+1 else c[0]-new[k-1][0]); out.append([t,*c[1:]])
                    if all_ or out[-1][0]-out[0][0]<=q[-1][0]-q[0][0]+1: q=out; turned=True; st['whole trips' if all_ else 'parts of trips']+=1; show.append(' '.join(f'{c[1][0]} {c[0]%1440//60}:{c[0]%60:02}' for c in q[max(0,i-1):j+2][:4]))
            i=max(j,i+1)
        if turned: x['q']=q
    print('read from below and turned round',dict(st),show[::max(1,len(show)//12)])
def eitheror(keep,first,miles,ZONE):
    """Los Angeles 9:39 PM, San Francisco 11:55 AM, Salt Lake City 12:45 PM, Rawlins 4:33 AM: the table of connections gives the times from Los Angeles and those from San Francisco above each other. San Francisco is not on the way from Los Angeles to Salt Lake City: these are two trips. So too at the end of the
    table, and where three cities stand above each other. A day that was not counted between two towns so far apart is counted."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; new=[]; show=[]; st=Counter()
    def towns(q):
        T=[]
        for i,c in enumerate(q):
            if T and (q[T[-1][0]][1]==c[1] or not loc(c)): T[-1].append(i)      # a town that is on no map stays with the one before it
            else: T.append([i])
        return T
    def through(q,T,i,a,b):      # Opelousas 3:07, New Orleans 7:20 and 8:00, Jackson 10:58: it comes in, waits and goes out again, each at the pace of a train. The traveller changes there
        if len(T[i])<2: return False
        u,v,w,x=q[T[i-1][-1]],q[T[i][0]],q[T[i][-1]],q[T[i+1][0]]; g=lambda p,r:(r[0]-p[0]+60*(ZONE.get(r[1][1],1)-ZONE.get(p[1][1],1)))%1440
        return 0<g(v,w)<=720 and 18<=60*a/max(1,g(u,v))<=72 and 18<=60*b/max(1,g(w,x))<=72
    def split(q,depth=0):
        T=towns(q); d=lambda a,b:miles(q[T[a][0]][1][2],q[T[b][0]][1][2])
        if depth<5:
            for i in range(1,len(T)-1):
                a,b=d(i-1,i),d(i,i+1)
                if a>=120 and b>=120 and a+b>1.5*d(i-1,i+1) and not through(q,T,i,a,b):
                    drop=[c for k,g in enumerate(T) if k!=i for c in (q[m] for m in g)]
                    other=[q[m] for g in (T[i:] if i<=(len(T)-1)/2 else T[:i+1]) for m in g]
                    return split(drop,depth+1)+split(other,depth+1)
        return [q]
    have={(x['m'],tuple((c[1][:2] if loc(c) else c[1],c[0]%1440) for c in x['q'])) for x in keep}
    for x in keep:
        q=x['q']
        if x['m'] not in('train','bus') or x['hung'] or not loc(q[0]) or sum(not loc(c) for c in q)>1: continue
        if not all(loc(c) for c in q) and sorted((b[0]-a[0])%1440 for a,b in zip(q,q[1:]) if a[1]!=b[1])[(len(q)-1)//3:][:1]<[120]: continue      # stops an hour apart are one line, whose unknown town may be on the wrong place of the map
        T=towns(q)
        if not 3<=len(T)<=9: continue
        leg=sorted(miles(q[a[0]][1][2],q[b[0]][1][2]) for a,b in zip(T,T[1:]))
        if leg[len(leg)//2]<120: continue
        parts=split(q)
        if len(parts)<2: continue
        st['tables of connections']+=1; good=[]
        for p in parts:
            o=[[p[0][0]%1440,*p[0][1:]]]
            for a,b in zip(p,p[1:]):
                g=(b[0]-a[0])%1440; k=loc(a) and loc(b); d=miles(a[1][2],b[1][2]) if k else 0; z=60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)) if k else 0
                while d>=100 and 60*d>(62 if x['m']=='bus' else 72)*max(1,g+z): g+=1440
                o.append([o[-1][0]+g,*b[1:]])
            k=(x['m'],tuple((c[1][:2] if loc(c) else c[1],c[0]%1440) for c in o))
            if len({c[1] for c in o})>1 and k not in have: have.add(k); good.append(o)
        show.append([[c[1][0] if loc(c) else c[1] for c in o] for o in good])
        if good: x['q']=good[0]
        else: x['q']=x['q'][:1]
        for o in good[1:]: new.append(dict(x,q=o,i=first+len(new))); st['more trips']+=1
    print('one city or the other',dict(st),show[::max(1,len(show)//8)]); return new
def alone(keep):
    """a trip of which only one line has a time goes nowhere"""
    n=len(keep); keep[:]=[x for x in keep if x['hung'] or len({(c[1][:2] if isinstance(c[1],tuple) else c[1]) for c in x['q']})>1 or len(x['q'])>1]; print('trips with one time only, left out',n-len(keep))
def nearstarts(keep,first,miles,ZONE):
    """Jersey City 12:42, Newark 12:10, New York 12:30, Elizabeth 12:51: above the first town where all of them meet stand two starts, the ferry and the train of the main line, and the train from Newark. The main train begins with the first line, and with what goes before it; the other line is a train of its own as
    far as the town where they meet. So too at the end: Elizabethport 9:07, Newark 9:34, Jersey City 9:24. Longer branches build_site.py has taken out before."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; new=[]; show=[]; st=Counter(); near=lambda v:(v+720)%1440-720
    def fits(a,b):
        g=near(b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1))); return 0<=g<=300 and miles(a[1][2],b[1][2])<=3+70*g/60
    turn=lambda q:[[-c[0],(c[1][0],c[1][1],c[1][2]),*c[2:]] for c in q[::-1]]
    def fits_(a,b,end): return fits(b,a) if end else fits(a,b)
    for x in keep:
        q=x['q']
        if x['m']!='train' or x['hung'] or len(q)<4 or not all(loc(c) for c in q[:7]+q[-7:]): continue
        for end in (0,1):
            p=x['q'][::-1] if end else x['q']; k=next((k for k in range(1,len(p)) if p[k][1][:2]!=p[0][1][:2]),None)
            if not k or k>2: continue
            a,b=p[k-1],p[k]; g=near(b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)))*(-1 if end else 1)
            if not -120<=g<-3 or not -120<=near(b[0]-a[0])*(-1 if end else 1)<-3 or miles(a[1][2],b[1][2])<2.5: continue
            w=next((w for w in range(k+1,min(len(p),k+5)) if fits_(a,p[w],end) and p[w][1][:2]!=b[1][:2]),None)
            if not w or miles(a[1][2],b[1][2])+miles(b[1][2],p[w][1][2])<=1.08*miles(a[1][2],p[w][1][2])+.5: continue      # Tioga is on the way from Philadelphia to Wayne Junction: only a minute was misread
            mid=p[k:w]; own=[c for c in mid if fits_(c,p[0],end) and miles(c[1][2],p[0][1][2])<=4 and not fits_(mid[0],c,end)]; other=[c for c in mid if c not in own]
            if any(not fits_(c,e,end) for c,e in zip(other,other[1:]+[p[w]])): other=[]
            main=own+p[:k]+p[w:]; order=lambda s:s[::-1] if end else s; main=order(main); days=[[main[0][0]%1440,*main[0][1:]]]
            for u,v in zip(main,main[1:]): days.append([days[-1][0]+((v[0]-u[0]+65)%1440-65),*v[1:]])
            show.append([c[1][0] for c in order([p[0]]+mid+[p[w]])])
            x['q']=days; st['ends' if end else 'starts']+=1
            if other and len({c[1][:2] for c in other+[p[w]]})>1: o=order(other+[p[w]]); new.append(dict(x,q=[[o[0][0]%1440+(c[0]-o[0][0]+5)%1440-5,*c[1:]] for c in o],i=first+len(new)))
    print('two starts above each other, two ends below each other',dict(st),show[:12]); return new
def restarts(keep,first,miles,ZONE):
    """Punta Gorda 8:25 PM, Fort Myers 9:00 PM, Jacksonville 10:35 AM, Gainesville 1:00 PM: a table of connections goes through Florida branch by branch, and each branch begins with Jacksonville once more. The train does not go back there overnight. Where the clock runs the whole night for a way that
    takes a few hours, and the same table has a trip that begins in that town at that very minute."""
    loc=lambda c:isinstance(c[1],tuple) and c[1][2]; new=[]; show=[]; at=defaultdict(set); spot=lambda c:(c[1][:2],c[0]%1440)
    for x in keep:
        for c in [c for c in x['q'] if loc(c)][:1]: at[x['t'],spot(c)].add(id(x))
    for x in keep:
        q=x['q']
        if x['m']!='train' or x['hung'] or len(q)<3: continue
        cuts=[]
        for k in range(1,len(q)):
            a,b=q[k-1],q[k]
            if not(loc(a) and loc(b)) or a[1][:2]==b[1][:2]: continue
            g=b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)); d=miles(a[1][2],b[1][2])
            if 480<=g<1440 and d>=40 and 60*d<20*g and a[1][1]==b[1][1] and at[x['t'],spot(b)]-{id(x)} and any(d>miles(c[1][2],b[1][2])+20 for c in q[:k-1]+q[k+1:] if loc(c)): cuts.append(k)
        if not cuts: continue
        parts=[q[i:j] for i,j in zip([0]+cuts,cuts+[len(q)])]; good=[[[c[0]-p[0][0]//1440*1440,*c[1:]] for c in p] for p in parts if len({c[1][:2] if isinstance(c[1],tuple) else c[1] for c in p})>1]
        show.append(' | '.join(', '.join(f"{c[1][0] if isinstance(c[1],tuple) else c[1]} {c[0]%1440//60}:{c[0]%60:02d}" for c in p) for p in parts))
        x['q']=good[0] if good else q[:1]
        for o in good[1:]: new.append(dict(x,q=o,i=first+len(new)))
    print('the next branch of a table of connections',len(show),'more trips',len(new),show[:40]); return new

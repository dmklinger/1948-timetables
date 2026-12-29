"""Every line runs both ways, so a stop that trains only leave and another that trains only reach, the same few minutes from the same town, are one place read two ways:
Waukegan 'W kegan' and 'Waukegan', Camden Station and 'Crandon'. These steps come last, when all towns are placed as well as each trip alone allows."""
import re,math
from collections import Counter,defaultdict
from rapidfuzz import fuzz
from mend import APART
LOC=lambda c:isinstance(c[1],tuple) and c[1][2] is not None
NAME=lambda c:c[1][0] if isinstance(c[1],tuple) else c[1]
level=lambda k:re.sub('[l1jt|]','i',k.replace('rn','m').replace('ii','u').replace('vv','w').replace('0','o').replace('5','s').replace('8','b').replace('q','g').replace('c','e').replace('h','b').replace('v','y'))
STREET=re.compile(r"(?i)\b(sts?|street|ave?s?|avenue|blvd|boulevard|square|plaza|broadway|pkwy|depot|dep|dpt|term\w*|ter|sta\w*|house|hotel|greyhound|grey|trailways|trlwys|bus)\b|\d(st|nd|rd|d|th)\b|&")
BARE=re.compile(r"(?i)^\W*(?:\d[\d\s#.:]*)?(?:(?:arr?|lve?|leave|arrive)\b\W*)*|[\W\d_]*(?:\b(?:arr?|lve?|ive)\b\W*)*$")
def bare(n): return BARE.sub('',re.sub(r'\([^)]*\)','',n))
SIDE=APART|{'saint'}; SHORT={'jct':'junction','jet':'junction','jnct':'junction','junc':'junction','jn':'junction','jctn':'junction','jctr':'junction','junct':'junction','rd':'road','centre':'center','n':'north','s':'south','e':'east','w':'west','no':'north','so':'south','mt':'mount','ft':'fort'}
marks=lambda n:{SHORT.get(w,w) for w in re.findall(r'[a-z]+',n.lower())}&(SIDE-{'n','s','e','w','no','so','xing','mt','ft'})      # New York is not East New York
def fits(q,i,p,miles,mode):
    """could the vehicle be at p at that minute, seen from the placed stops on either side?"""
    v=1.25 if mode=='train' else .9; d=[x for x in(next((x for x in reversed(q[:i]) if LOC(x) and x[1][:2]!=q[i][1][:2]),None),next((x for x in q[i+1:] if LOC(x) and x[1][:2]!=q[i][1][:2]),None)) if x]
    return bool(d) and all(miles(p,x[1][2])<=8+v*(abs(x[0]-q[i][0])+4) for x in d)
def off(q,i,p,miles):
    """how much farther the trip is through p than straight on"""
    a=next((x for x in reversed(q[:i]) if LOC(x) and x[1][:2]!=q[i][1][:2]),None); b=next((x for x in q[i+1:] if LOC(x) and x[1][:2]!=q[i][1][:2]),None)
    return miles(a[1][2],p)+miles(p,b[1][2])-miles(a[1][2],b[1][2]) if a and b else miles((a or b)[1][2],p) if a or b else 0
def rows(A,key,miles):
    """One printed line of a table is one place, whichever way the train is going."""
    st=Counter(); show=Counter()
    for t,pg,T in A:
        if t['mode'] not in('train','bus') or len(T)<2: continue
        at=defaultdict(list)
        for r in T:
            for i,c in enumerate(r[3]):
                if len(c)>4 and c[4] and len(key(c[4]))>3: at[c[4]].append((r[3],i,c))
        for raw,l in at.items():
            C=Counter((c[1] if LOC(c) else None) for _,_,c in l)
            if len(C)<2: continue
            own=key(bare(raw)); best=[]
            for p in C:
                if not p: continue
                ok=sum(fits(q,i,p[2],miles,t['mode']) for q,i,_ in l); best.append((ok/len(l),fuzz.ratio(level(key(p[0])),level(own))/100,C[p]/len(l),p))
            top=max(best,key=lambda b:.5*b[0]+b[1]+.3*b[2]); p=top[3]
            for q,i,c in l:
                if LOC(c) and (c[1]==p or miles(c[1][2],p[2])<3 or C[c[1]]>=.5*C[p] and top[1]<.8): continue
                if isinstance(c[1],tuple) and c[1][1] and len(key(c[1][0]))>4 and own.startswith(key(c[1][0])) and not own.startswith(key(p[0])): st['called as printed']+=1; continue      # Shopton, where the Super Chief stops, is not Ashton
                if not fits(q,i,p[2],miles,t['mode']) or off(q,i,p[2],miles)>max(15,off(q,i,c[1][2],miles)+5 if LOC(c) else 15): st['not in time']+=1; continue
                if any(x is not c and LOC(x) and x[1]==p for x in q[max(0,i-1):i+2]) and STREET.search(raw) and not c[3]: c[3]=None
                show[raw,NAME(c),p[0],p[1]]+=1; c[1]=p; c[2]&=~32; st['stops']+=1
    print('one line, one place',dict(st),show.most_common(30))
def together(A,key,miles,BIG):
    """Gastonia, Dallas, High Shoals, Lincolnton: North Carolina going north, Dallas in Texas coming back. One company names a town once on a page, so the list of towns that most of its trips
    there agree on is tried on every trip as a whole: one name at a time, the neighbours that are wrong as well would speak against it. Taken where the trip gets shorter or fuller and no hop faster."""
    st=Counter(); show=Counter(); groups=defaultdict(list); short=lambda s:key(re.sub(r',.*$','',bare(s))); names={}
    def nm(c):
        k=(c[4] if len(c)>4 else None,NAME(c)); n=names.get(k)
        if n is None: n=short(k[0]) if k[0] else ''; n=names[k]=n if len(n)>3 else key(k[1])
        return n
    def like(p,n): return fuzz.ratio(level(key(p[0])),level(n)) if isinstance(p,tuple) else 0
    for t,pg,T in A:
        if t['mode'] in('train','bus'): groups[pg,t['mode'],t['operator']]+=[r[3] for r in T]
    def cost(q):
        v=[(c[1][2],c[0]) for c in q if LOC(c)]; D=[(miles(a,b),t-s) for (a,s),(b,t) in zip(v,v[1:])]; return sum(d+400*(d>20+75*max(0,t)/60) for d,t in D)+15*(len(q)-len(v))
    for (pg,mode,_),Q in groups.items():
        if len(Q)<2: continue
        for _ in range(2):
            C=defaultdict(Counter); moved=0
            for q in Q:
                w=1/(1+len(_strain(q,miles,'bus')))
                for c in q:
                    if isinstance(c[1],tuple): C[nm(c)][c[1]]+=w
            M={n:max(c,key=lambda p:(c[p],p[2] is not None)) for n,c in C.items() if len(n)>3}
            fit=lambda c,p:p!=c[1] and not(LOC(c) and (key(c[1][0])!=key(p[0]) or BIG.get(key(p[0]),('',''))[1]==c[1][1])) and not(LOC(c) and p[2] and miles(c[1][2],p[2])<3) and (like(p,nm(c))>=like(c[1],nm(c)) if isinstance(c[1],tuple) else like(p,nm(c))>=75 or p[2] and STREET.search(c[4] if len(c)>4 and c[4] else NAME(c)))
            for q in Q:
                ch=[(c,M[nm(c)]) for c in q if nm(c) in M and fit(c,M[nm(c)])]
                if not ch: continue
                was=[c[1] for c,_ in ch]; before=cost(q); told=lambda l:show.update((NAME((0,o))+', '+(o[1]+('' if o[2] else '?') if isinstance(o,tuple) else ''),p[0]+', '+p[1]) for o,p in l)
                for c,p in ch: c[1]=p
                if cost(q)<=before-1 or cost(q)<before+1 and sum(isinstance(o,str) for o in was): moved+=1; st['stops']+=len(ch); told(zip(was,(p for _,p in ch))); [c.__setitem__(2,c[2]&~32) for c,_ in ch]; continue
                for (c,_),o in zip(ch,was): c[1]=o
                for c,p in ch:      # not all of them: each by itself
                    b_,o=cost(q),c[1]; c[1]=p
                    if cost(q)<=b_-1: st['one of them']+=1; moved+=1; c[2]&=~32; told([(o,p)])
                    else: c[1]=o; st['left']+=1
            if not moved: break
    print('one page, one list of towns',dict(st),show.most_common(60))
def mirrored(A,G,N,key,miles,BIG):
    """See above. A stop X that one company only ever serves before N (or only after it) is held against every stop it serves on the other side of N in about the same time. The same name spelled
    another way, or a name no map has where the return trip has a town, is that town. Two real names are two places: State College and Lewistown."""
    st=Counter(); show=[]; size=lambda p:max((g[2] for g in G.get(p[1],{}).get(key(p[0]),())),default=-1); words=Counter(w for (k,s_),n in N.items() for w in re.findall(r'[a-z]{3,}',n.lower())); real={k for g in G.values() for k in g}
    node=lambda c:('p',key(c[1][0]),c[1][1],c[1][2]) if LOC(c) else ('t',key(NAME(c)))
    co=defaultdict(list)
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            u=[]
            for i,c in enumerate(r[3]):
                n=node(c)
                if len(n[1])<3: continue
                if u and u[-1][0]==n: u[-1][2]=c[0]; continue
                u.append([n,c[0],c[0],r[3],i,pg])
            if len(u)>1: co[t['mode'],t['operator'] or ''].append(u)
    like_={}
    def like(a,b):
        if (a,b) not in like_:
            x,y=key(a),key(b); f=max(fuzz.ratio(x,y),fuzz.ratio(level(x),level(y)),92 if min(len(x),len(y))>4 and (x.startswith(y) or y.startswith(x) or x.endswith(y) or y.endswith(x)) else 0); like_[a,b]=fuzz.ratio(x,y)-25 if marks(a)!=marks(b) else f
        return like_[a,b]
    for (m,op),L in co.items():
        before=defaultdict(set); label={}; raw=defaultdict(Counter); near=defaultdict(lambda:defaultdict(list)); at=defaultdict(list)      # near[N][X]: minutes from N, less than nothing before it
        for u in L:
            s=[x[0] for x in u]
            for i,x in enumerate(u):
                c=x[3][x[4]]; before[x[0]].update(s[i+1:]); label.setdefault(x[0],NAME(c)); raw[x[0]][bare(c[4]) if len(c)>4 and c[4] else NAME(c)]+=1; at[x[0]].append(x)
                for y in u[i+1:i+4]:
                    d=y[1]-x[2]
                    if -62<=d<=400: near[y[0]][x[0]].append(-max(1,d)); near[x[0]][y[0]].append(max(1,d))
        mid=lambda l:sorted(l)[len(l)//2]
        sure={p:p[0]=='p' and max(like(a,label[p]) for a,_ in raw[p].most_common(4))>=90 for p in at}
        def word(n):      # does it read like a name
            w=[x for x in re.findall(r'[a-z]{3,}',n.lower())]; return sum(words[x]>0 for x in w)/len(w) if w else 0
        cand=defaultdict(lambda:[[],0,0])      # (X, Y) -> how far apart in time from each shared town, stops of X and Y there
        for n,D in near.items():
            one=[(x,l) for x,l in D.items() if not(n in before[x] and x in before[n])]
            if not one: continue
            med={x:(mid([d for d in l if d<0]) if any(d<0 for d in l) else None,mid([d for d in l if d>0]) if any(d>0 for d in l) else None,sum(d<0 for d in l),sum(d>0 for d in l)) for x,l in D.items()}
            for x,l in one:
                a=med[x][0] or med[x][1]; k=1 if a<0 else 0
                for y in D:
                    b=med[y][k]
                    if y==x or b is None or y in before[x] or x in before[y]: continue
                    g=abs(abs(a)-abs(b)); g=min(g,abs(g-720))
                    if g>max(5,.3*min(abs(a),abs(b))): continue
                    e=cand[x,y]; e[0].append((g,min(abs(a),abs(b)),a<0)); e[1]=max(e[1],len(l)); e[2]=max(e[2],med[y][2+k])
        found={}
        for (x,y),(gs,kx,ky) in cand.items():
            f=max(like(a,b) for a in [*[z for z,_ in raw[x].most_common(4)],label[x]] for b in [*[z for z,_ in raw[y].most_common(4)],label[y]]); sx,sy=sure[x],sure[y]; n=len(gs); sides=len({z[2] for z in gs}); close=all(g<=max(2,.15*d) for g,d,_ in gs)
            if f>=74: ok=not(sx and sy and key(label[x])!=key(label[y]) and f<92 and miles(x[3],y[3])>4)
            elif sx and sy: ok=False
            elif f>=52: ok=(sx or sy or x[0]==y[0]=='t') and (n>1 and (sides>1 or close) or min(kx,ky)>1 and close)
            else: ok=close and sides>1 and min(kx,ky)>1 and not sx and x[0]=='t' and sy and word(label[x])<1 and key(label[x]) not in real
            if ok: found[x,y]=(8*min(n,4)+f+3*min(kx,ky,4)+4*close-sum(g for g,_,_ in gs)/n,f,n,kx,ky)
        by=defaultdict(list)
        for (x,y),v in found.items(): by[x].append((v[0],y,v)); by[y].append((v[0],x,v))
        to_={}; life=lambda p:sum(1 for q_ in before[p] if p in before[q_])      # towns it has traffic with both ways
        for (x,y),(sc,f,n,kx,ky) in sorted(found.items(),key=lambda z:-z[1][0]):
            if x in to_ or y in to_: continue
            if f<74 and any(z!=y and s_>sc-6 for s_,z,_ in by[x]): st['more than one']+=1; continue
            own=lambda p:max(like(a,label[p]) for a,_ in raw[p].most_common(2)); worth=lambda p:(3*sure[p]+own(p)/20-5 if p[0]=='p' else -4)+min(3,.3*life(p))+min(2,len(at[p])/6)+(1.5 if p[0]=='p' and size((p[1],p[2]))>=2500 else 0)+2*word(label[p])
            w,l=(x,y) if worth(x)>worth(y) else (y,x)
            if f<74 and sure[l] or f<74 and life(l)>2: st['both are towns']+=1; continue
            if l[0]=='p' and w[0]=='p' and own(l)>=max(like(a,label[w]) for a,_ in raw[l].most_common(2)): st['printed as it stands']+=1; continue
            to_[l]=(w,f,n)
        for l in to_:
            w,f,n=to_[l]; hop=0
            while w in to_ and hop<5: w=to_[w][0]; hop+=1
            c0=at[w][0]; to=c0[3][c0[4]][1]; did=0
            if w==l or w[0]!='p' and l[0]=='p': continue
            if w[0]==l[0]=='p':      # Newport in Vermont, past St. Johnsbury, is not the one in New Hampshire: only a town that lies nearer to the neighbours takes the place of another
                def way(z,p): q,i=z[3],z[4]; return sum(miles(p,x[1][2]) for x in(next((x for x in reversed(q[:i]) if LOC(x)),None),next((x for x in q[i+1:] if LOC(x)),None)) if x)
                if sum(way(z,to[2])>way(z,l[3])+5 for z in at[l])*2>=len(at[l]): st['farther off']+=1; continue
            for z in at[l]:
                q,i=z[3],z[4]; c=q[i]
                if node(c)!=l: continue
                if w[0]=='p' and not fits(q,i,to[2],miles,m):      # an hour of the wrong half of the day at the end of the line
                    u=next((u for u in(-720,720) if (i==0 and u==720 or i==len(q)-1 and u==-720) and len(q)>1 and (0<=q[1][0]-c[0]-u if i==0 else 0<=c[0]+u-q[i-1][0]) and fits([*q[:i],[c[0]+u,*c[1:]],*q[i+1:]],i,to[2],miles,m)),None)
                    if u is None: st['too far']+=1; continue
                    c[0]+=u; st['half a day']+=1; day=q[0][0]//1440*1440
                    for d in q: d[0]-=day
                for d in q:
                    if d is not c and node(d)==l: d[1]=to; d[2]&=~32
                c[1]=to; c[2]&=~32; did+=1
            if did: st['stops']+=did; st['places']+=1; show.append((m,op[:22],l[1]+(', '+l[2] if l[0]=='p' else ''),NAME([0,to])+(', '+w[2] if w[0]=='p' else ''),round(f),n,did,at[l][0][5]))
    print('one place read two ways',dict(st),len(show))
    for z in show[::max(1,len(show)//70)]: print('   ',*z,sep=' | ')
PACE={'train':(12,75),'bus':(8,55)}
def backward(A,miles):
    """Berlin 0:58, Middletown 22:00, Meriden 1:12; Baltimore 8:00, Washington 7:15, Annapolis 8:25: no train waits a day to go ten miles. The stop, or the few stops, that turn the clock back belong to another
    train printed in the same column. They go, with the town they connect at if the clock allows it, on a trip of their own; what is left runs on. Without such stops the column is two trains, and is cut there."""
    st=Counter(); show=[]
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        lo,hi=PACE[t['mode']]; slack=8
        def odd(a,b):      # b comes less than eight hours before a, or a little: the clock runs back
            d=miles(a[1][2],b[1][2]); g=b[0]-a[0]; return d<300 and (g<-62 or 960<=g<1440 and 60*d/g<6)
        def runs(a,b): d=miles(a[1][2],b[1][2]); g=b[0]-a[0]; return 0<=g and d<=slack+hi*g/60 and (g<=45 or 60*d/g>=lo or a[1][:2]==b[1][:2] and g<=180)
        new=[]
        for r in T:
            for _ in range(4):
                q=r[3]; v=[i for i,c in enumerate(q) if LOC(c)]; hit=next(((k,v[k],v[k+1]) for k in range(len(v)-1) if odd(q[v[k]],q[v[k+1]])),None)
                if not hit: break
                k,i,j=hit; best=None; back=1440 if q[j][0]>q[i][0] else 0
                for w in range(1,5):      # w stops to leave out, on either side of the jump
                    for a_,b_ in((k,k+1+w),(k-w,k+1)):
                        if a_<0 or b_>=len(v): continue
                        x,y=q[v[a_]],q[v[b_]]
                        if runs(x,[y[0]-back,*y[1:]]) and (best is None or w<best[0]): best=(w,v[a_],v[b_])
                    if best: break
                if best and len(v)-best[0]>=2:
                    w,a,b=best; out=[list(c) for c in q[a+1:b]]; x,y=list(q[a]),list(q[b])
                    late=[[c[0]-back,*c[1:]] for c in out] if q[j][0]-back<=out[0][0]-back+1 and i==a else out
                    legs=[l for l in([x]+late,[x]+out,out+[y],late+[[y[0]-back,*y[1:]]]) if (z:=[c for c in l if LOC(c)]) and len(z)>1 and all(runs(c,d) for c,d in zip(z,z[1:]))]
                    r[3]=q[:a+1]+[[c[0]-back,*c[1:]] for c in q[b:]]; st['stops of another train taken out']+=len(out)
                    leg=max(legs,key=len,default=None)
                    if leg: new.append([*r[:3],[list(c) for c in leg],*r[4:]]); st['on a trip of their own']+=1
                else:
                    a,b=q[:j],[[c[0]-back,*c[1:]] for c in q[j:]]; parts=[z for z in(a,b) if len({c[1][:2] if LOC(c) else NAME(c) for c in z})>1]; st['cut in two' if len(parts)==2 else 'end taken off']+=1
                    if not parts: r[3]=q[:1]; break
                    parts.sort(key=len); r[3]=parts[-1]      # not max and min: of two halves of one length they give the same one
                    if len(parts)==2: new.append([*r[:3],[list(c) for c in parts[0]],*r[4:]])
                show.append((pg,t['mode'],NAME(q[i]),NAME(q[j])))
        for r in T+new:
            day=r[3][0][0]//1440*1440
            if day:
                for c in r[3]: c[0]-=day
        T[:]=[r for r in T+new if len({c[1][:2] if LOC(c) else NAME(c) for c in r[3]})>1]
    print('the clock ran back',dict(st),show[::max(1,len(show)//40)])
def asread(A,miles):
    """A column read cleanly from top to bottom, but some of its hours were moved by half a day, there and back, to suit towns that were not where they had been put. As printed, it was right."""
    st=Counter(); show=[]
    for t,pg,T in A:
        for r in T: r[3]=[list(c) for c in r[3]]      # two branches of a train had the stops before they part in common: a day taken from one was taken from both
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            q=r[3]
            if len(q)<4 or any(len(c)<6 for c in q): continue
            half=[(c[0]-c[5])%1440 for c in q]; turns=sum(a!=b for a,b in zip(half,half[1:]))
            if turns<2 or not set(half)<={0,720}: continue
            was=[q[0][5]]
            for c in q[1:]: was.append(was[-1]+(c[5]-was[-1])%1440)
            jump=lambda l:sum(b-a>=600 for a,b in zip(l,l[1:])); now=[c[0] for c in q]
            if jump(was)>=jump(now) or was[-1]-was[0]>now[-1]-now[0]+5: continue
            old=len(_strain(q,miles,t['mode']))
            if len(_strain([[w,*c[1:]] for c,w in zip(q,was)],miles,t['mode']))>old: st['the towns say otherwise']+=1; continue
            for c,w in zip(q,was): c[0]=w; c[2]&=~64
            st['trips']+=1; st['hops too fast before']+=old; st['after']+=len(_strain(q,miles,t['mode'])); show.append((pg,r[0],jump(now),jump(was)))
    print('hours as printed',dict(st),show[:30])
def _strain(q,miles,mode):
    v=[c for c in q if LOC(c)]; return [(a,b) for a,b in zip(v,v[1:]) if miles(a[1][2],b[1][2])>20+75*max(0,b[0]-a[0])/60]
def territory(A,G,N,key,miles,place,clean):
    """Fayetteville, St. Pauls and Lumberton are in Minnesota on their own, but the bus company runs in the Carolinas. A trip whose towns all lie in states its company never sees otherwise is placed again among
    the states it does serve, and stays there if as many towns are found and the clock agrees."""
    st=Counter(); show=Counter(); share=defaultdict(Counter); mine=[]
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            S={c[1][1] for c in r[3] if LOC(c)}
            for s in S: share[t['mode'],t['operator'] or ''][s]+=1
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        C=share[t['mode'],t['operator'] or '']; tot=sum(C.values())
        if tot<40: continue
        table=Counter(s for r in T for s in {c[1][1] for c in r[3] if LOC(c)}); home={s for s,n in C.items() if n-table[s]>=max(4,.03*tot)}
        if not home: continue
        for r in T:
            q=r[3]; loc=[c for c in q if LOC(c)]
            if len(loc)<2 or any(c[1][1] in home for c in loc) or any(len(c)<6 for c in q): continue
            sub={s:G[s] for s in home if s in G}; P=place([[c[0],clean(c[4] or NAME(c)),None,None] for c in q],t['mode'],sorted(home)); got=[p for p in P if p and p[2]]
            if len(got)<len(loc) or len({p[:2] for p in got})<2 or any(p[1] not in home for p in got): st['not found at home']+=1; continue
            if any(p and not re.sub(r'(historical)','',key(p[0]))==key(clean(bare(c[4] or NAME(c)))) for c,p in zip(q,P)): st['not the same names']+=1; continue
            new=[[c[0],p or c[1]] for c,p in zip(q,P)]
            def pace(q): v=[c for c in q if LOC(c)]; return 60*sum(miles(a[1][2],b[1][2]) for a,b in zip(v,v[1:]))/max(1,v[-1][0]-v[0][0])
            lo,hi=(16,60) if t['mode']=='train' else (14,45)
            if not lo<=pace(new)<=hi or lo<=pace(q)<=hi and any(C[c[1][1]]-table[c[1][1]] for c in loc): st['pace']+=1; continue
            if len(_strain(new,miles,t['mode']))>len(_strain(q,miles,t['mode'])): st['clock says no']+=1; continue
            for c,p in zip(q,P):
                if p: show[pg,NAME(c),c[1][1] if LOC(c) else '',p[0],p[1]]+=1; c[1]=(p[0],p[1],tuple(p[2])) if p[2] else p; c[2]&=~32
            st['trips moved home']+=1
    print('where the company runs',dict(st),show.most_common(40))
def states(A,key):
    """'Geneva Transfer, IA' and 'Geneva Transfer, IL' on one trolley line: a small place no map has is in the state of the towns beside it, and one company has it once."""
    st=Counter(); show=Counter(); at=defaultdict(list); known=defaultdict(Counter)
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            q=r[3]
            for i,c in enumerate(q):
                if LOC(c): known[t['mode'],t['operator'],key(c[1][0])][c[1]]+=1
                elif isinstance(c[1],tuple): at[t['mode'],t['operator'],key(c[1][0])].append((c,[x[1][1] for x in(next((x for x in reversed(q[:i]) if LOC(x)),None),next((x for x in q[i+1:] if LOC(x)),None)) if x]))
    for k,l in at.items():
        C=Counter(s for _,n in l for s in n)
        if not C: continue
        top,n=C.most_common(1)[0]; own=Counter(c[1][1] for c,_ in l)
        for c,near in l:
            if c[1][1]!=top and c[1][1] not in near and n>=.6*sum(C.values()): show[c[1][:2],top]+=1; c[1]=(c[1][0],top,None); st['stops']+=1
            elif len(own)>1 and c[1][1]!=top and n>=.6*sum(C.values()) and own[top]>=own[c[1][1]]: show[c[1][:2],top]+=1; c[1]=(c[1][0],top,None); st['the same place']+=1
    print('the state of the towns beside it',dict(st),show.most_common(30))
def halves(A,miles):
    """The Champion left Petersburg at 8:59 in the evening and called at Fayetteville, 120 miles on, at 12:04: after midnight, not at noon of the next day. Where a hop of a few hours takes twelve more, the
    part of the trip that other pages print in the other half of the day moves there; if no page says so, the part of one or two stops does. And a piece of a train that another page prints under the same
    number, stop for stop, twelve hours apart, while nothing is printed at its own hours, was read in the wrong half as a whole."""
    st=Counter(); show=[]; at=defaultdict(set); num=lambda r:{int(x) for x in re.findall(r'\d+',r[0] or '')}-{0}; who={}
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            who[id(r)]=(pg,num(r))
            for c in r[3]:
                if LOC(c): at[t['mode'],c[1][:2],c[0]%1440].add(id(r))
    def said(m,r,l,by,same):      # stops of l that other pages print, moved by so many minutes
        pg,no=who[id(r)]; n=Counter(); k=0
        for c in l:
            o={z for d in(-1,0,1) for z in at.get((m,c[1][:2],(c[0]+by+d)%1440),()) if who[z][0]!=pg and(not same or who[z][1]&no)}; k+=bool(o); n.update(o)
        return k,max(n.values(),default=0)
    for t,pg,T in A:
        m=t['mode']
        if m not in('train','bus'): continue
        lo,hi=PACE[m]
        for r in T:
            q=r[3]
            for _ in range(2):
                v=[i for i,c in enumerate(q) if LOC(c)]; hit=None
                for i,j in zip(v,v[1:]):
                    g=q[j][0]-q[i][0]; d=miles(q[i][1][2],q[j][1][2])
                    if g>=760 and 15<d<300 and 60*d/g<lo and lo*1.3<=60*d/(g-720)<=hi: hit=(i,j); break
                if not hit: break
                i,j=hit; h,l=[c for c in q[:j] if LOC(c)],[c for c in q[j:] if LOC(c)]
                H=said(m,r,h,720,0)[0]/len(h)-said(m,r,h,0,0)[0]/len(h); L_=said(m,r,l,-720,0)[0]/len(l)-said(m,r,l,0,0)[0]/len(l)
                if max(H,L_)>=0 and abs(H-L_)>=.2: tail=L_>H; st['another page says so']+=1      # that the one part is wrong, or that the other is right
                elif H==L_==0 and min(len(h),len(l))<=2 and len(h)!=len(l): tail=len(l)<len(h); st['one or two stops']+=1
                else: st['left as printed']+=1; break
                for c in(q[j:] if tail else q[:j]): c[0]+=-720 if tail else 720
                day=q[0][0]//1440*1440
                for c in q: c[0]-=day
                show.append((pg,m,r[0],NAME(q[i]),NAME(q[j]))); end=q
                while tail and r[0]:      # the rest of the train, printed as a piece of its own, goes with it
                    nxt=next((x for x in T if x is not r and x[0]==r[0] and x[3] is not end and LOC(x[3][0]) and LOC(end[-1]) and x[3][0][1][:2]==end[-1][1][:2] and 720<=(x[3][0][0]-end[-1][0])%1440<=760),None)
                    if nxt is None or said(m,nxt,[c for c in nxt[3] if LOC(c)],0,1)[0]: break
                    end=nxt[3]
                    for c in end: c[0]+=720
                    day=end[0][0]//1440*1440
                    for c in end: c[0]-=day
                    st['the piece after it']+=1
            if m!='train' or not who[id(r)][1]: continue
            l=[c for c in q if LOC(c)]
            if len({c[1][:2] for c in l})<3 or said(m,r,l,0,0)[0]: continue
            k,one=said(m,r,l,720,1)
            if one>=3 and one>=.6*len(l):
                for c in q: c[0]+=720
                day=q[0][0]//1440*1440
                for c in q: c[0]-=day
                st['a whole piece']+=1; show.append((pg,m,r[0],NAME(q[0]),NAME(q[-1]),'whole'))
    print('the wrong half of the day',dict(st),show[:60])
def settle(A):
    """Two lines of one town, and the clock goes back a few minutes from the first to the second: the table was read upward and gives the departure before the arrival, or two depots in the order of
    another direction. They change places. An hour exactly is the border of two time zones; an arrival that is printed after the departure it belongs to is left as it is."""
    st=Counter(); edge=Counter()      # towns where the clock changes: it arrives at 12:45 and leaves at 11:59
    pair=lambda a,b:LOC(a) and LOC(b) and a[1][:2]==b[1][:2]
    for t,pg,T in A:
        for r in T:
            for a,b in zip(r[3],r[3][1:]):
                if pair(a,b): edge[a[1][:2]]+=a[2]&1 and b[2]&2 and a[3]==b[3] and 0<a[0]-b[0]<=60 or a[0]-b[0]==60
    tight=lambda q,i:i and q[i-1][0]>q[i+1][0] or i+2<len(q) and q[i+2][0]<q[i][0]      # Pennsylvania Station 3:05, Hudson Terminal 2:50, Jersey City 2:53: the clock would go back all the same
    same=lambda t,a,b:(t['mode'],a[1][:2],a[0]%1440,b[0]%1440); stay={same(t,a,b) for t,_,T in A for r in T for i,(a,b) in enumerate(zip(r[3],r[3][1:])) if pair(a,b) and 0<a[0]-b[0]<60 and tight(r[3],i)}      # as one page has to leave it, so do the others: they are matched by it
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        for r in T:
            q=r[3]
            for _ in range(2):
                for i in range(len(q)-1):
                    a,b=q[i],q[i+1]
                    if not(pair(a,b) and 0<a[0]-b[0]<60): continue
                    if edge[a[1][:2]]>2: st['the clock changes there']+=1; continue
                    if a[2]&1 and b[2]&2 and a[3]==b[3]: st['arrives after it leaves']+=1; continue
                    if tight(q,i) or same(t,a,b) in stay: st['no room']+=1; continue
                    if t['mode']=='train' and i in(0,len(q)-2): st['the ends of a train']+=1; continue      # New York, Hudson Terminal 5:43, then Pennsylvania Station 5:35: the main station stands last, and trains are joined there
                    q[i],q[i+1]=b,a; st['changed places']+=1
    print('two lines of one town',dict(st))
def cleared(A,miles,ZONE):
    """A trip was marked as hard to read when its page was, long before its towns were placed and its clock was put right. Where every town now stands on the map, and every hop between them takes the time
    that such a distance takes, nothing about it is in doubt any more."""
    st=Counter()
    for t,pg,T in A:
        if t['mode'] not in('train','bus'): continue
        hi=PACE[t['mode']][1]
        for r in T:
            if r[2]!='low': continue
            q=r[3]; v=[c for c in q if LOC(c)]; st['marked']+=1
            if len(v)<2 or len(v)<.8*len(q) or sum(bool(c[2]&104) for c in q)>.1*len(q): st['stops in doubt']+=1; continue
            def fair(a,b):
                d=miles(a[1][2],b[1][2]); g=b[0]-a[0]; z=60*(ZONE.get(b[1][1],0)-ZONE.get(a[1][1],0))
                return any(0<=m<=600 and d<=8+hi*m/60 and (m<=75 or 60*d/m>=7) for m in {g,g+z}) or g==-60 and d<12
            if all(fair(a,b) for a,b in zip(v,v[1:])): r[2]='medium'; st['cleared']+=1
            else: st['a hop in doubt']+=1
    print('hard to read, and all in order now',dict(st))

"""The clock a time is printed by. The country kept standard time in four zones, but in 1948 daylight saving time was the choice of a state, a town or a company:
California put its clocks forward on March 14, and the Southern Pacific printed its trains by it while the Santa Fe and the Union Pacific stayed with standard time; many bus
companies of the East printed daylight time from April 25, the Greyhound tables beside them standard time. A town has one clock here: that of most places around it.
A clock is a number: the hours it is behind Eastern standard time (Central 1, Mountain 2, Pacific 3; daylight time is one less)."""
import re
from collections import Counter
ZONES=dict(a=-1,e=0,c=1,m=2,p=3)
CANADA=set('AB BC MB NB NL NS ON PE QC SK'.split())
DAY=r'day\W{0,2}li[gq]?[hn]?[tl]?\W*(?:stand\w*\W*)?(?:s\w{0,3}[ai]v\w*|time)'
DL=re.compile(r'(?i)'+DAY+r'|\bdaylight\b.{0,30}\btim')
ADD=re.compile(r'(?i)\badd\b.{0,12}\bhour|hour\s*(later|earlier)|hour ?for ?day|when observed|to agree on')      # "standard time - add one hour for daylight saving time"
LEGEND=re.compile(r'(?:^\W*(?:[A-Z]\W{0,2}){1,5}\W*|\([A-Z.\s]{2,8}\)\s*)[-—–=]\W*(?=[A-Za-z])')      # "(PDST)-Pacific Daylight Saving Time": what a sign means, not what the table is in
WORD=re.compile(r'(?i)\b(eastern|central|centra|mountain|pacific|atlantic|east|cent|mount|mtn|pac|atl)\b')
STD=re.compile(r'(?i)\b(eastern|central|mountain|pacific|atlantic)\W*(?:stand\w*\W*|std\W*)time\b')
TAG=re.compile(r'(?i)[(\[]\s*(?:([ecmpao0b])\W{0,2}(d\W{0,2})?(s\W{0,2})?(?:[t7]|(?<=\.)\W?[1i])|(east|cent|mount|mtn|pac|pao|atl|cal|oal)[a-z]*\W{0,2}(.{0,18}?)ti[mr][eo]?|(cal|oal)[a-z]*\W{0,2}d\W{0,2}s\W{0,2}t)\W{0,2}(?:[)\]]|$)')
CAL=re.compile(r'(?i)\bcal(if\w*)?\b\W*.{0,14}'+DAY+r'|california times are|[oc]alifornia\W+day')
OWN=re.compile(r'(?i)[(\[]\W*(d)?\W?s\W?t\W{0,2}[)\]]')      # "Boston (DST)", "South Bend (ST)": the zone of the town itself
def of(name):
    """the clock printed behind the name of a stop: "Sparks (Cal. Daylight Sav. time)", "Needles (PDST)", "Ogden (M. T.)" -> (hours, daylight?) or None. 'own': the zone of the town itself"""
    m=None
    for m in TAG.finditer(name or ''): pass
    if not m: m=OWN.search(name or ''); return m and ('own',bool(m[1]))
    if m[6]: return (2,True)
    if m[1]: z=m[1].lower(); d=bool(m[2])
    else: z=m[4][0].lower(); d=bool(re.search('(?i)d.{0,3}y|sav',m[5] or ''))
    if m[1] and not d: z={'o':'c','0':'c','b':'e'}.get(z,z)      # (O.T.), (C.7.), (B.T.): misread
    if m[4] and m[4][:3].lower() in('cal','oal') or z in('o','0','b'): z='p' if d and z!='b' else None      # California's; an O is a misread C
    if m[1] and m[1].lower()=='c' and m[2]: return ('c?',True)      # Central's or California's daylight time: the state tells
    return None if z is None else (ZONES[z]-d,d)
SIGN=re.compile(r'(?i)[\d\W]*[A-Z]?[\d\W]*[(\[]\s*([a-ce-z])?\W?(d)?\W?s\W?t\W{0,2}[)\]][A-Z]?[\d\W]*')      # "4-25-48 (EDST)", "(ST) 6-15-48", beside the number of the table
def heading(lines,signs=True):
    """what the lines over and in a table say about all of it: [the standard time it is of or None for the town's own, daylight time?], or None"""
    for s in lines:
        if ADD.search(s) or LEGEND.search(s) or CAL.search(s): continue
        if DL.search(s): w=WORD.search(s); return [ZONES[w[1][0].lower()] if w else None,True]
        if signs and (m:=SIGN.fullmatch(s.strip())): return [ZONES.get((m[1] or '').lower()),bool(m[2])]
    for s in lines:
        if not LEGEND.search(s) and (m:=STD.search(s)): return [ZONES[m[1][0].lower()],False]
    return None
def told(s):
    """what the clock line of a transcribed bus table says of all of it, in whatever words it was written down: "Eastern (EST)", "Standard; Central and Mountain", "CDST", "Standard time; San Francisco in Daylight Saving Time" -> as heading().
    The first clause is the rule and the others are exceptions, which stand beside the towns too. "Central" alone names no more than the zone: whether that is daylight time the other tables tell"""
    if re.match(r'(?i)\W*(not |as printed|\?)',s) and not re.search(r'(?i)all times shown',s): return None
    l=[c for c in re.split(r'[;.](?=\s)',s) if c.strip() and not ADD.search(c)]; first=l[0] if l else ''
    d=bool(DL.search(first) or re.search(r'(?i)\bdaylight\b|\b[ECMP]?DS?T\b',first)); n=bool(re.search(r'(?i)\bstandard\b|\b[ECMP]?\.?S\.?T\b',first))
    if d==n or d and re.match(r'(?i)\W*cal',first): return None      # both, "as marked beside the stations", or nothing said
    z={w[0].lower() for c in l for w in WORD.findall(c)}|{w.lower() for c in l for w in re.findall(r'\b([ECMPA])D?S?T\b',c)}
    return [ZONES[z.pop()] if len(z)==1 else None,d]
def page(lines):
    """what is said for a whole page: 'CA' (California on daylight time), 'daylight', 'standard'"""
    t=[s for s in lines if len(s)<140]; j=' '.join(t)
    if re.search(r'(?i)april\W*25.{0,40}sept.{0,30}read as',j): return 'daylight'
    if re.search(r'(?i)(atlantic|eastern|central|mountain|pacific) daylight\W*(saving)?\W*time\W*effective|all times shown are\W+(\w+\W+)?daylight',j): return 'daylight'
    if any(CAL.search(s) and not re.search(r'(?i)cal\w*\W*\(',s) for s in t) or re.search(r'(?i)california\W+day-?\W*light|fornia daylight sav',j): return 'CA'
    if re.search(r'(?i)all (times?|schedules)\W*(shown|operated)?\W*(is|are|on)?\W*(in )?standard',j): return 'standard'
HOME={**{s:0 for s in 'ME NH VT MA RI CT NY NJ PA DE MD DC VA WV NC SC GA FL OH MI ON QC'.split()},**{s:1 for s in 'IN KY TN AL MS WI IL MN IA MO AR LA ND SD NE KS OK TX MB SK'.split()},**{s:2 for s in 'MT WY CO NM AZ UT ID AB'.split()},**{s:3 for s in 'WA OR NV CA BC'.split()},**{s:-1 for s in 'NB NS PE NL PR'.split()}}      # standard time, by states
WEST={'CA','NV','OR','AZ'}; LAW={'CA'}      # where the whole state had put its clocks forward: "all local trains operate on the same hourly schedules as before", so that a table which says nothing is in the time everyone there kept
mins=lambda c:int(c['time'][:2])*60+int(c['time'][3:5])
def behind(k,st):
    "what the clock printed behind a town's name (of) says there -> [standard time of or None for the town's own, daylight time?] or None"
    u=None if not k or st not in HOME else [None,k[1]] if k[0]=='own' else [3 if st in WEST else 1,True] if k[0]=='c?' else [k[0]+k[1],k[1]]
    return u if not u or u[0] is None or abs(u[0]-HOME[st])<2 else None      # misread, or the time of another town
def turning(q):
    """'Broadview (Central time) 5:20, Broadview (Mountain time) 4:35, Grenfell 4:57, Regina 7:05': where a town stands twice with two clocks the clock is changed for all that follows, up to the next town that names one, and what comes before goes by the first, whatever the rest of their state keeps. It holds as far as the zone goes: a train that has come through a state which keeps that clock anyway, and on into one that does not, has left it (Los Angeles is not in the Mountain time of North Platte) -> {id of the stop: clock}"""
    out={}; town=lambda c:re.sub(r'\W+','',re.sub(r'\(.*?\)','',c['stop'])).lower(); own=[behind(c.get('clock'),c['state']) if c.get('state') in HOME else (lambda k:[k[0]+k[1],k[1]] if k and k[0] not in('own','c?') else None)(c.get('clock')) for c in q]      # a town that has no state yet says its clock all the same: Caliente
    for i in range(len(q)-1):
        a,b=own[i],own[i+1]
        if not a or not b or a[0] is None or b[0] is None or a[0]==b[0] or a[1]!=b[1] or town(q[i])!=town(q[i+1]): continue
        for way,u,r in((1,b,range(i+2,len(q))),(-1,a,range(i-1,-1,-1))):
            through=False
            for j in r:
                if own[j]: break
                if (st:=q[j].get('state')) not in HOME: continue
                if HOME[st]==u[0]: through=True
                elif through or abs(u[0]-HOME[st])>1: break
                out.setdefault(id(q[j]),tuple(u))
    return out
def printed(tables):
    """Writes down for every stop the clock it is printed by, where the pages say so: c['told']=[standard time of, daylight time?, and 1 where only the heading names the time zone]. Behind the name of a town, which holds for the stops of that state up to the next such
    name; in the heading of the table; on the page. The railroads print standard time where nothing else is said. A bus table that says nothing goes by the clock of those that print the same buses (twins), or else by that
    of the others of its company in that state, if these agree; one that all the others contradict goes with them."""
    said={}; left={}
    for t in tables:
        rail=t['mode']=='train'; h=t.get('clock'); pg=t.get('page_clock'); by=str(t.get('timezone') or '')
        if h is None and by.endswith('Daylight') and t.get('operator_from') in('page','eye'): h=[ZONES[by[0].lower()],True]      # copied out by hand
        for x in t['trips']:
            q=[c for s in x['segments'] for c in s if c.get('state') in HOME and c.get('time')]; own=[]; west=False
            for s in x['segments']:
                for c in s:      # "Elko (P. T.)", "Caliente (P. T.)" and nothing in California: that is Pacific standard time all the way
                    if (k:=c.get('clock')): west=k[0]==3 and not k[1] and c.get('state')!='CA'
                    elif west and c.get('state')=='CA' and pg!='CA' and c.get('time'): c['clock']=(3,False)
            held=turning([c for s in x['segments'] for c in s if c.get('time')])
            for c in q:
                k=c.pop('clock',None); u=behind(k,c['state']); u=u and tuple(u)
                if u is None and pg=='CA' and c['state']=='CA' and not k: u=(3,True)
                own.append(u)
            for i,c in enumerate(q):
                u=own[i] or held.get(id(c)); z=HOME[c['state']]; over=False
                if u is None:
                    a=next((j for j in range(i-1,-1,-1) if own[j]),None); b=next((j for j in range(i+1,len(q)) if own[j]),None)
                    if a is not None and b is not None and own[a]==own[b] and b-a<8 and (mins(q[b])-mins(q[a]))%1440<=240 and c['state'] in(q[a]['state'],q[b]['state']): u=own[a]      # Verdi and Reno, between Truckee and Sparks
                    else:
                        o={own[j] for j in(a,b) if j is not None and q[j]['state']==c['state'] and own[j][0] in(None,z)}
                        if len(o)==1 and (a is None or b is None or own[a]==own[b] or not(q[a]['state']==q[b]['state']==c['state'])): u=o.pop()
                if u is None and h and (h[0] is None or abs(h[0]-z)<2) and not(h[0] is None and not h[1] and c['state'] in LAW and any(o['state'] not in LAW for o in q)): u=tuple(h); over=True      # 'Standard Time' over Cleveland to San Francisco: at the far end stand the minutes that the tables of California print, by their own clock
                if u is None and (v:=t.get('heading_zone')) is not None and abs(v-z)==1: u=(v,False); over=True      # '(Pacific time.)' over Jasper, Geikie and Decoigne in Alberta
                if u is None and pg in('daylight','standard'): u=(None,pg=='daylight')
                if u: c['told']=[*u,1] if over and u[0] is not None else list(u); w=said.setdefault((rail,t['operator'],c['state']),{}); w[u[1]]=w.get(u[1],0)+(not u[1] or u[0] in(None,z))      # Central daylight time over a connection in Florida does not say that Florida Greyhound prints daylight time
                else: left.setdefault(id(t),(t,[]))[1].append(c)
    had={}      # how many tables of buses say standard and daylight time of a state itself: a state where none or next to none says daylight is not put on it because buses of every hour stand in two tables an hour apart
    for t in tables:
        if t['mode']!='train':
            for s,d in {(c['state'],bool(c['told'][1])) for q in trips_(t) for c in q if c.get('told') and c['told'][0] in(None,HOME[c['state']])}: had.setdefault(s,[0,0])[d]+=1
    kept=lambda s:s not in CANADA and 20*had.get(s,(0,0))[1]<=had.get(s,(0,0))[0]
    n=[0,0]
    def most(t,c):
        w=said.get((t['mode']=='train',t['operator'],c['state']),{}); return next((d for d in(True,False) if w.get(d,0)>=3*w.get(not d,0)+1),None)
    alike=twins(tables,[t for t,l in left.values() if t['mode']=='train' and any(c['state'] in LAW for c in l)])
    for t,l in left.values():
        if t['mode']=='train':
            home_=all(c['state'] in LAW for q in trips_(t) for c in q)      # a line that never leaves California
            for c in l:
                d=most(t,c); d=d if d is not None else False if c['state'] not in LAW else alike.get((id(t),c['state']),None if home_ else False)      # and so do the lines from the East: No. 28 leaves San Francisco at 11:00 there, and at noon by the Southern Pacific
                if d is not None: c['told']=[None,d]; n[1]+=1
    alike={k:d for k,d in twins(tables,[t for t,l in left.values() if t['mode']!='train']).items() if not d or not kept(k[1])}
    for t,l in left.values():
        if t['mode']!='train':
            for c in l:
                d=alike.get((id(t),c['state'])); n[d is None]+=d is not None; k=d is None; d=most(t,c) if k else d
                if d is not None: c['told']=[None,d]; n[1]+=k
    return dict(like_the_same_buses=n[0],like_the_company=n[1],tables_with_the_same_buses=len({i for i,_ in alike}),contradicted=contradicted(tables))
def index(tables,out={}):
    "every printed time whose clock is known: (town, state, minute) -> (table, trip, daylight time?)"
    at={}
    for i,t in enumerate(tables):
        for j,q in enumerate(trips_(t)):
            for c in q:
                if c.get('told') and c['told'][0] in(None,HOME[c['state']]) or not c.get('told') and (id(t),c['state']) in out: at.setdefault((*name_(c),mins(c)),[]).append((i,j,c['told'][1] if c.get('told') else out[id(t),c['state']]))
    return at
name_=lambda c:(re.sub('[^a-z]','',c['stop'].lower()),c['state'])
trips_=lambda t:[[c for s in x['segments'] for c in s if c.get('state') in HOME and c.get('time')] for x in t['trips']]
def votes(t,tables,at,use):
    """How many trips of a table speak for standard and how many for daylight time: one that another table prints at the same minutes is in its clock, one that stands an hour later than there, in standard time, is in daylight time. `use`: which stops count."""
    v=[0,0]
    for q in trips_(t):
        k={}
        for c in q:
            if not use(c): continue
            n=name_(c)
            for off in(0,60,-60):
                for i,j,d in at.get((*n,(mins(c)-off)%1440),()):
                    if tables[i] is not t and (not off or d==(off<0)): k.setdefault((i,j,d if not off else off>0),set()).add(n)
        for d in {d for (_,_,d),l in k.items() if len(l)>1}: v[d]+=1
    return v
def twins(tables,silent):
    """The clock of a table that says nothing, from the tables that print the same trips: three of them must say so, and three times as many as say the other. Each state for itself, for Los Angeles to Portland is daylight time as far as the state line and standard time
    beyond it: by what is printed at the same minutes there, or by the sign that the table has at a town of that state, Klamath Falls, Ore. (PST), and only then by the other states of the table. -> {(table, state): daylight time?}"""
    out={}; sure=lambda v:(lambda d:d if v[d]>2 and v[d]>3*v[not d] else None)(v[1]>v[0])
    def signed(t,s):
        w=[0,0]
        for q in trips_(t):
            for c in q:
                if c['state']==s and len(c.get('told') or ())==2: w[bool(c['told'][1])]+=1
        d=w[1]>w[0]; return d if w[d]>3*w[not d] else None
    def tied(t):      # Niles, Mich. 8 30, South Bend, Ind. 7 55, on every trip: a short ride west over the border of the zone goes back on the clock only where both states are printed by the same kind of time
        w={}
        for q in trips_(t):
            for a,b in zip(q,q[1:]):
                r=(mins(b)-mins(a)+720)%1440-720
                if HOME[b['state']]==HOME[a['state']]+1 and -60<r<-15 and not a.get('told') and not b.get('told'): w.setdefault((a['state'],b['state'],a['stop'],b['stop']),[]).append(r)
        return {k[:2] for k,l in w.items() if len(l)>2 and max(l)-min(l)<=15}
    for _ in range(2):
        at=index(tables,out)
        for t in silent:
            S={c['state'] for q in trips_(t) for c in q if not c.get('told')}-{s for i,s in out if i==id(t)}
            if not S: continue
            whole=sure(votes(t,tables,at,lambda c:not c.get('told')))
            for s in sorted(S):
                d=sure(votes(t,tables,at,lambda c:not c.get('told') and c['state']==s)); d=signed(t,s) if d is None else d; d=whole if d is None else d
                if d is not None: out[id(t),s]=d
            for pair in tied(t):
                if pair[0] in S and pair[1] in S and len({out.get((id(t),s)) for s in pair})>1:
                    d=max((max(v),v[1]>v[0]) for v in(votes(t,tables,at,lambda c:not c.get('told') and c['state']==s) for s in pair))[1]
                    for s in pair: out[id(t),s]=d
    return out
def contradicted(tables):
    """A bus table that says it is in daylight time, and prints the same buses at the same minutes as the others do in standard time, or the other way round (Chicago to Wisconsin Rapids beside Milwaukee to Wisconsin Rapids): its buses are those of the others."""
    at=index(tables); out=[]
    for i,t in enumerate(tables):
        l=[c for q in trips_(t) for c in q if c.get('told')]
        if t['mode']=='train' or not l or len({c['told'][1] for c in l})>1: continue
        d=l[0]['told'][1]; v=votes(t,tables,at,lambda c:c.get('told'))
        if v[not d]<5 or v[not d]<=3*v[d] or 2*v[not d]<len(t['trips']): continue
        for c in l: c['told'][1]=not d; e=at.get((*name_(c),mins(c)),[]); e[:]=[(a,j,not d if a==i else x) for a,j,x in e]
        out.append((t['id'],t['operator'],'daylight' if not d else 'standard',*v))
    return out
def one(tables,home,key):
    """One clock for a state: daylight time where more of its places are printed by it than by standard time. A town that is printed in two time zones (Cincinnati, Tucumcari) is in
    the one that most tables give it; Yuma "by Pacific daylight time" is no such sign, for that is the standard time of Arizona.
    `tables`: lists of trips, each a list of [minute, (town, state, place) or name, flags with the clock above bit 12, ...]. Sets every time by that clock, and returns the clocks of the states (hours behind Eastern standard time), the places
    that are printed by standard and by daylight time, and the states whose times were changed in each table: {number of the table: {(state, minutes, printed by daylight time?)}}."""
    seen={}; both={}; there=lambda c:isinstance(c[1],tuple) and c[1][1] in home; own=[ownclock(T,home,there) for T in tables]
    for T in tables: changes(T,home,there,key)
    for i,T in enumerate(tables):
        far=Counter(split(c[2]>>12)[0]!=home[c[1][1]] for q in T for c in q if c[2]>>17 and there(c)); here=far[True]>far[False]      # a heading that names another zone: for all of the table, and then that is the time these towns keep, or for its towns across the line
        for q in T:
            for c in q:
                k=c[2]>>12
                if not k or not there(c): continue
                w,d=split(k,c[1][1] in own[i]); st=c[1][1]; p=(key(c[1][0]),st); seen.setdefault(st,({},{}))[d-1][p]=1
                if w is not None and abs(w-home[st])<2 and (d<2 or w-1!=home[st]) and (e:=1 if k<32 else .5 if w==home[st] else here): both.setdefault(p,{home[st]:{None:.75}}).setdefault(w,{}).setdefault(i,e)
    verdict={s:home[s]-(len(d)>len(n)) for s,(n,d) in seen.items()}; clock={**home,**verdict}; moved={}
    zone={p:max(v,key=lambda z:(sum(v[z].values()),z==home[p[1]])) for p,v in both.items()}
    for i,T in enumerate(tables):
        rows=[]; group={}
        for q in T:
            row=[]; rows.append(row)
            for c in q:
                if not there(c): row.append(None); continue
                k=c[2]>>12 or next((o[2]>>12 for o in sorted((o for o in q if o[2]>>12 and there(o) and o[1][1]==c[1][1]),key=lambda o:abs(o[0]-c[0]))),0)      # read without its state: as the nearest stop of the state
                if not k and c[1][1] not in LAW: k=next((v for v,_ in Counter(o[2]>>12 for o in q if there(o) and 0<o[2]>>12<3).most_common(1)),0)      # and with none of its state, by the clock of the others: "Halifax, N.S zar 8:00" above St. John
                if not k: row.append(()); continue
                w,d=split(k,c[1][1] in own[i]); st=c[1][1]; z=zone.get((key(c[1][0]),st),home[st]); w=None if w is not None and max(abs(w-home[st]),abs(w-z))>1 else w      # two zones away: a sign that was misread, (M. T.) at North Platte as (E. T.)
                row.append((st,w,d,z)); w is not None and group.setdefault((st,w),Counter()).update([z])
        to={k:k[1] if g[k[1]]>.2*sum(g.values()) else g.most_common(1)[0][0] for k,g in group.items()}      # they move together. Towns that a table prints by one time zone stay as printed when some of them keep that time: Knoxville and Maryville, near the border of the zone
        for q,row in zip(T,rows):
            off=[]
            for x in row:
                if not x: off.append(None if x is None else 0); continue
                st,w,d,z=x; w,z=(z,z) if w is None else (w,to[st,w])
                off.append(60*(w-(d==2)-z+home[st]-clock[st]))
                if off[-1]: moved.setdefault(i,Counter())[st,off[-1],d==2]+=1
            for j,o in enumerate(off):      # a stop that has no place on the map goes with the one before it
                if o is None: off[j]=off[j-1] if j else next((o for o in off if o is not None),0)
            q[:]=[[c[0]+o,c[1],c[2]&4095,*c[3:]] for c,o in zip(q,off)]
    return clock,{s:(len(n),len(d)) for s,(n,d) in seen.items()},moved
def changes(T,home,there,key):
    """Where the clock is seen to change on the way, "State Line 3:57, State Line 4:57" or Niles, Michigan 4:08, State Line, Indiana 3:08, a heading "Eastern Standard Time" holds for one side of it only; the towns on the other side keep their own time,
    and so do the towns of their state in all other trips of the table: Chicago, too, on the bus by New Buffalo."""
    keep={}
    for q in T:
        w=next((split(c[2]>>12)[0] for c in q if c[2]>>17 and there(c)),None)
        if w is None: continue
        for i,(a,b) in enumerate(zip(q,q[1:])):
            if not there(a) or not there(b): continue
            t=b[0]-a[0]; same=key(a[1][0])==key(b[1][0]) and a[1][1]==b[1][1]
            if same and abs(t)==60:      # to the east it goes forward. An hour's wait on the way through one time zone is no such change
                if len({home[o[1][1]] for o in(*q[max(i-1,0):i],*q[i+2:i+3]) if there(o)})<2: continue
                east=t>0
            elif -60<=t<-20 and home[b[1][1]]==home[a[1][1]]+1: east=False
            else: continue
            z=(w+1,w) if east else (w,w+1)      # the zone before and after, when the heading is that of the eastern side ...
            if not any(there(c) and home[c[1][1]]==w+1 for c in(q[:i+1] if east else q[i+1:])): z=(w,w-1) if east else (w-1,w)      # ... or of the western one
            for l,v in((q[:i+1],z[0]),(q[i+1:],z[1])):
                if v==w: continue
                for c in l:
                    if there(c) and home[c[1][1]]==v and (c[2]>>17 or not c[2]>>12): d=next(split(o[2]>>12)[1] for o in q if o[2]>>17 and there(o)); c[2]=c[2]&4095|code([None,d==2])<<12; keep[c[1][1]]=d
            break
    for q in T:
        for c in q:
            if there(c) and c[2]>>17 and c[1][1] in keep: c[2]=c[2]&4095|code([None,keep[c[1][1]]==2])<<12
def ownclock(T,home,there):
    """The states whose towns a table prints by their own time although its heading names that of its neighbours: Oxford, Ohio 10:33, College Corner, Indiana 9:46 under "Central Standard Time". The ride across the border tells."""
    v={}; far=lambda c:c[2]>>17 and split(c[2]>>12)[0]!=home[c[1][1]]; S={c[1][1] for q in T for c in q if there(c) and far(c)}; other=lambda c:far(c) or not c[2]>>12 and c[1][1] in S      # and those that were read without their state: "State Line"
    for q in T:
        q=[c for c in q if there(c) and c[1][2]]
        for a,b in zip(q,q[1:]):
            x,y=home[a[1][1]],home[b[1][1]]
            if abs(x-y)!=1 or bool(other(a))==bool(other(b)): continue
            (la,lo),(lb,l2)=a[1][2][:2],b[1][2][:2]; e=((69*(la-lb))**2+(53*(lo-l2))**2)**.5*2+2; t=b[0]-a[0]; n=v.setdefault((a if other(a) else b)[1][1],[0,0]); n[abs(t-e)>abs(t+60*(y-x)-e)]+=1
    return {s for s,(one,two) in v.items() if two>one}
def code(told): return 0 if not told else 3*(0 if told[0] is None else told[0]+2)+1+bool(told[1])+32*(len(told)>2)
def split(k,own=False):
    if k>=32: k-=32; return None if own else k//3-2,k%3
    return k//3-2 if k//3 else None,k%3
DW=['sun','mon','tue','wed','thu','fri','sat']
def daybits(d):
    """'except_sunday', 'mon_wed_fri' ... -> (label, 7 bits, Sunday first)"""
    if d is None: return 'Not given',127
    if d=='daily': return 'Daily',127
    if d=='sundays_holidays': return 'Sun & holidays',1
    if d=='except_holidays': return 'Except holidays',127
    if d=='holidays_only': return 'Holidays only',0      # on no day of an ordinary week
    if d=='saturdays_sundays': return 'Sat & Sun',65
    m=re.match(r'except_(\w{3})',d)
    if m: return 'Except '+m[1].title(),127-(1<<DW.index(m[1]))
    m=re.match(r'(\w{3})\w*_only',d)
    if m: return m[1].title()+' only',1<<DW.index(m[1])
    L=d.split('_'); b=sum(1<<DW.index(x) for x in L); return ('Mon to Fri' if b==62 else 'Mon to Sat' if b==126 else 'Sat & Sun' if b==65 else ', '.join(x.title() for x in L)),b
def dayname(b):
    "7 bits -> 'sat_only', 'except_sun', 'mon_wed_fri'"
    l=[w for i,w in enumerate(DW) if b>>i&1]; return 'daily' if len(l)==7 else l[0]+'_only' if len(l)==1 else 'except_'+next(w for w in DW if w not in l) if len(l)==6 else '_'.join(l)
def rolled(d,n):
    "the days of a trip that now starts n days later: 'sunday_only', -1 -> 'sat_only'"
    b=daybits(d)[1]; return d if b in(0,127) else dayname(sum(1<<i for i in range(7) if b>>(i-n)%7&1))

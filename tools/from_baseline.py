"""The pages that come from the baseline (data/parsed, made by parse.py from baseline/pages), handed to publish.py in the form of a printed column.

They were read by eye, so nothing that repairs a scan is let near them: no junk guard, no corrections.txt, no by_hand.py. What the parser found out is kept:
  - the branches of one train (the same number again from another town) are further segments of that train
  - a bus or a connecting train with two times or more is a trip of its own
  - one with a single time (Jackson Avenue 8:21, change at Jersey City) says when its passengers leave or arrive: it stays in the column of the train that it meets, in the place where it is printed
SINGLES keeps count of these, so that nothing goes unseen."""
import json,re
from collections import Counter
from functools import lru_cache
from pathlib import Path
import clocks,misprint; from printed_names import taken
R=Path(__file__).resolve().parent.parent; IN=R/'data/parsed'
def has(n): return (IN/f'{n}.json').exists() and not (n.startswith('rail') and int(n[5:9])<80)      # the pages of the airlines come with Step 2
def names(): return {p.stem for p in IN.glob('*.json') if has(p.stem) and b'"later":true' not in p.read_bytes()[:400]}      # 'Schedules this page effective April 25; for prior schedules, see page 568.': the same trains at a later date, twice otherwise
def large(P): return lambda n:P.key(n) in P.MAJ or P.key(n) in LARGE
LARGE=set('richmond washington newark baltimore dallas houston cleveland cincinnati detroit indianapolis louisville memphis denver'.split())
def known(P,b): return lambda n:(k:=P.key(P.split_state(P.wide(n))[0])) in P.BY[2]['bus' if b=='bus_' else 'rail'] or k in P.BY[2]['bus'] or k in P.BY[2]['rail']
PLACES={(p,re.sub(r'\W+',' ',n).strip().lower()):to for l in (R/'tools/places_on_page.txt').read_text(encoding='utf8').splitlines() if l.strip() and l[0]!='#' for p,n,to in [l.split(' | ')]}
def placed(page,table,*names):
    """the place that places_on_page.txt has for a town of this page: 'Louisville' on p. 684 is the one in Georgia"""
    return next((to for n in names if n for p in(f'{page}/{table}',page) if (to:=PLACES.get((p,re.sub(r'\W+',' ',re.sub(r'\{[^}]*\}|\([^)]*(?:time|T\.)\)','',n)).strip().lower())))),None)
def one(x,trips):
    """the pieces of a numbered train between rows of dots, in one: Denver 2:00 | . . . | Bond 6:50 | Glenwood Springs 8:30. The parser found that the clock runs on under the same number; a town that stands alone between dots would be lost further on. Not where something else of the column stands between them (a bus, a branch), nor where a town comes twice"""
    if x.get('mode') not in(None,'bus') or x.get('change') or not x.get('number') and not(x.get('mode')=='bus' and 'meets' in x) or len(x['segments'])<2: return x['segments']
    town=lambda c:re.sub(r'\W+',' ',re.sub(r'\{[^}]*\}|\(.*?\)','',c['stop'])).strip().lower(); m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); out=[list(x['segments'][0])]
    lines=[c['line'] for y in trips if y is not x and y.get('column')==x.get('column') for g in y['segments'] for c in g]
    for g in x['segments'][1:]:
        a,b=out[-1][-1],g[0]; lo,hi=sorted((a['line'],b['line'])); before={town(c) for c in out[-1] if town(c)!=town(a)}; again=before&{town(c) for c in g} or town(a) in {town(c) for c in g if town(c)!=town(b)}
        stands=town(a)==town(b) and (m(b)-m(a))%1440<=60      # 'ar Menomonie Junction 10:09 | the bus to Menomonie and back | lv Menomonie Junction 10:09': the Viking stands there, whatever is printed between
        if again or any(lo<l<hi for l in lines) and not stands or (m(b)-m(a))%1440>900: out.append(list(g)); continue
        off=a.get('day_offset',0)+(m(b)<m(a)); g=[dict(c,**({'day_offset':c.get('day_offset',0)+off} if off else {})) for c in g]; out[-1]+=g
    return out
def ride_(c,h):
    """a bus of which only the far end is printed, in the column of the train: 'ar Menomonie Junction 10:09 | ar Menomonie 10:30 | lv Menomonie 9:50 | lv Menomonie Junction 10:09' -> the two stops of it, from the train or to it, or None"""
    m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); C=sorted((q for g in h['segments'] for q in g if q.get('time') and not q.get('by')),key=lambda q:q['line']); up=h['direction']=='up'; out=c.get('type')=='arrive'
    if not c.get('time') or c.get('type') not in('arrive','depart'): return None
    near=[q for q in C if (q['line']<c['line'])==(out!=up)]
    if not near: return None
    q=near[-1] if out!=up else near[0]; wait=(m(c)-m(q) if out else m(q)-m(c))%1440
    if not 0<wait<=90 or abs(q['line']-c['line'])>4: return None      # Petrolia 1:47 is not reached from London at 11:00: the train has no time at Wyoming there
    q={k:v for k,v in q.items() if k not in('stop_type','signs','kind')}; q.update(by='bus',type='depart' if out else 'arrive'); return [q,c] if out else [c,q]
def fork_(c,h):
    """Coquitlam 7:55, New Westminster 8:45 | Port Moody 8:11, Vancouver 8:45: one town that the train reaches at the very minute when it is in another one beyond it. Its cars leave the train at the stop before, and the train does not end there -> [the stop before, the town], or None"""
    m=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); C=sorted((q for g in h['segments'] for q in g if q.get('time') and not q.get('by')),key=lambda q:q['line'],reverse=h['direction']=='up')
    if not c.get('time') or not C: return None
    w=-1 if h['direction']=='up' else 1; on=[q for q in C if (q['line']-c['line'])*w>0]; was=[q for q in C if (q['line']-c['line'])*w<0]
    if not on or not was or not any(m(q)==m(c) and q['stop']!=c['stop'] for q in on[:3]) or any(q['stop']==c['stop'] for q in C): return None
    l=next((q for q in was[::-1] if 0<(m(c)-m(q))%1440<=90 and abs(q['line']-c['line'])<=8),None); return l and [{k:v for k,v in l.items() if k not in('stop_type','signs','kind')},c]
STUBS={'Princeton':'Princeton Junction','Flemington':'Flemington Junction'}
def stub_(x):
    """Princeton Junction 8:11, Princeton 8:20, Trenton 8:22; Flemington 9:52, Flemington Junction 10:01, Easton: the small town is at the end of a short line of its own, from where a shuttle meets the train. Takes it out of the train -> the leg of the shuttle, or None"""
    bare=lambda q:q['stop'].split(',')[0].split(' (')[0]; C=[q for g in x['segments'] for q in g if q.get('time') and not q.get('by')]
    for i,c in enumerate(C):
        if (j:=STUBS.get(bare(c))) and 0<i<len(C)-1 and len(C)>3:
            on=next((q for q in C[i+1:i+3] if bare(q)==j),None); was=next((q for q in C[max(0,i-2):i][::-1] if bare(q)==j),None); o=on or was
            if not o or sum(bare(q)==bare(c) for q in C)>1: continue
            for g in x['segments']:
                if any(q is c for q in g): g[:]=[q for q in g if q is not c]
            o={k:v for k,v in o.items() if k not in('stop_type','signs','kind')}; return [c,o] if on else [o,c]
@lru_cache(None)
def local_roads():
    """the railroads that have a local freight which stops on signal"""
    return {x.get('operator',t.get('operator')) for f in IN.glob('rail_*.json') for t in json.loads(f.read_text(encoding='utf8'))['tables'] for x in t['trips'] for C in [[c for s in x['segments'] for c in s]] if any(c.get('kind')=='local freight' for c in C) and (x.get('flag_stops_untimed') or any(c.get('stop_type')=='flag' for c in C))}
def ridden(tables):
    """freight trains that take passengers. The Guide keeps two things apart: 'Freight Service only', mostly without times, and local freights with their times among the passenger trains, which stop on signal ('f') at small stations. A stop on signal is for somebody who wants to board or alight: where a railroad has local freights with one, its local freights carry passengers; so does any other freight train that has one itself. They are shown as what they are for a traveller, mixed trains; data/parsed keeps the word"""
    X=[(x,[c for s in x['segments'] for c in s],t) for t in tables for x in t['trips']]; flag=lambda C:any(c.get('stop_type')=='flag' for c in C); word=lambda C:next((c['kind'] for c in C if 'freight' in str(c.get('kind'))),None); no=lambda t:re.search(r'(?i)freight (service|schedules?)\b',t['title'] or '')
    for x,C,t in X:
        if (w:=word(C)) and not no(t) and (x.get('operator',t.get('operator')) in local_roads() if w=='local freight' else flag(C) or x.get('flag_stops_untimed')):
            for c in C:
                if c.get('kind')==w: c['kind']='mixed'
            yield x
def freight(x):
    """a train that takes no passengers: it stays in data/parsed, and the site, which is for travellers, does not show it. A mixed train is none"""
    C=[c for s in x['segments'] for c in s]; return bool(C) and all('freight' in str(c.get('kind')) for c in C)      # not by a note 'Freight Service only', which often holds for the end of the line alone (Summit Park to Thiells)
ONLY=re.compile(r'(?i)(eastern|central|mountain|pacific|atlantic)( standard)?( time)?( \([A-Z. ]+\))?')
def clock_heading(t,book):
    """what the heading of the table says of its clock, for clocks.py: 'Eastern Daylight Saving Time' over a table of buses, and '(Pacific time.)' over Jasper to Prince Rupert, where Jasper, Geikie and Decoigne are in Alberta. One that names two zones, 'Eastern to Maumee, Central from Ft. Wayne', leaves each town its own. A railroad table says it with one word, and so it holds only where nothing else in the table names another zone"""
    s=t.get('clock_text') or ''
    if book!='rail': v=clocks.told(s); t.update({'clock':v} if v else {}); return
    m=ONLY.fullmatch(s.strip(' .()')); top=m and m[1].title(); C=[c for x in t['trips'] for g in x['segments'] for c in g]
    if len({(c.get('zone') or top or '').split(' ')[0] for c in C}-{'','?'})>1:      # '(Mountain time.)' on a line of its own between the towns: all that stands below it goes by that clock
        for c in C:
            if (w:=c.get('zone') or top) and w!='?' and not clocks.of(c['stop']): c['line_clock']=(clocks.ZONES[w[0].lower()]-('daylight' in w.lower()),'daylight' in w.lower())
    if not m: return
    z=clocks.ZONES[m[1][0].lower()]
    if all(k is None or k==(z,False) for k in {clocks.of(c['stop']) for c in C}) and all(clocks.ZONES.get(c['zone'][0].lower())==z for c in C if c.get('zone','?')!='?'): t['heading_zone']=z
# tables that stand in blocks, one below the other, of which not each goes on from the one above it: page, words of the title -> the blocks (by a town in each) that are trains of their own, and the others that branch off: a town in each, and where it joins
BLOCKS={('rail_0680','THE FLAMINGO'):(['Savannah'],{'Louisville':'Atlanta','St. Petersburg':'Jacksonville','Miami':'Jacksonville'})}
def blocks_(trips,own,ends):
    """The Flamingo: Atlanta 9:00, Macon 11:25 | Atlanta 6:00 PM, Savannah 11:40 PM | Albany 2:25, Jacksonville 9:40 PM | Tampa | St. Petersburg 7:50 | West Palm Beach 5:47, Miami 8:00. The block of Savannah is the Nancy Hanks II, the last two go on from Jacksonville, as does Tampa, and the cars from Louisville join those from Cincinnati before Atlanta -> the trips of each column, each whole"""
    bare=lambda c:re.split(r' \(| \{|,',c['stop'])[0].strip(); m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); out=[]; group={}
    for x in trips: group.setdefault((x.get('column'),x['direction']),[]).append(x)
    def whole(x,l):      # the days counted anew
        day=0; r=[]; was=None
        for c in l: c={k:v for k,v in c.items() if k!='day_offset'}; day+=was is not None and m(c)<was-60; was=m(c); r.append({**c,**({'day_offset':day} if day else {})})
        return dict({k:v for k,v in x.items() if k not in('meets','branch')},segments=[r])
    for (_,way),l in group.items():
        C=sorted((c for x in l for g in x['segments'] for c in g),key=lambda c:c['line'],reverse=way=='up'); B=[]
        for c in C:
            if B and abs(c['line']-B[-1][-1]['line'])==1: B[-1].append(c)
            else: B.append([c])
        has=lambda b,names:any(bare(c) in names for c in b); side=[b for b in B if has(b,own)]; tail=[b for b in B if b not in side and has(b,ends)]; main=[c for b in B if b not in side and b not in tail for c in b]
        out+=[whole(l[0],main)]+[whole(dict(l[0],train_name=None),b) for b in side if len(b)>1]
        for b in tail:
            at=[i for i,c in enumerate(main) if bare(c)==next(ends[bare(c)] for c in b if bare(c) in ends)]; first=(b[0]['line']<main[at[0]]['line'])!=(way=='up'); out.append(whole(l[0],b+main[at[0]:] if first else main[:at[-1]+1]+b))
    return out
def load(n,P=None):
    d=json.loads((IN/f'{n}.json').read_text(encoding='utf8')); st=Counter()
    F={x['operator'] for t in d['tables'] for x in t['trips'] if x.get('operator')}; full={f:max((g for g in F if g.startswith(f)),key=len) for f in F}      # 'Reading Transportation' and 'Reading Transportation Co.' on one page
    st['freight trains that take passengers']=len(list(ridden(d['tables'])))
    for t in d['tables']:
        if b:=next((v for (p,w),v in BLOCKS.items() if p==n and w in (t.get('title') or '')),None): t['trips']=blocks_(t['trips'],*b)
        clock_heading(t,n[:4]); out=[]; new={}
        for i,x in enumerate(t['trips']):
            if freight(x): st['freight']+=1; continue
            if x.get('mode')=='air': st['air']+=1; continue      # 'Havana (Pan-Am. Airways) 2:00 PM' in the column of a train: it stays in data/parsed, and comes with the timetables of the air (Step 2)
            n_=len(x['segments']); x=dict(x,segments=one(x,t['trips'])); st['pieces of a train in one']+=n_-len(x['segments']); calls=[c for s in x['segments'] for c in s]
            if to:=misprint.NUMBERS.get((f"{n}/{t.get('table')}",x.get('number'),x.get('direction'))): x['number']=to
            w=x.get('meets',x.get('branch')); host=new.get(w) if type(w) is int and w!=i else None
            for c in calls:
                if P:
                    part=taken(c['stop'],large(P),known(P,n[:4]),c.pop('group',None)); k=clocks.of(c['stop']) or c.pop('line_clock',None); full_=c['stop']
                    if k: c['clock']=k
                    if part.get('road'): c['road']=part['road']
                    if part.get('bus'): c['by']='bus'
                    c['stop']=part['town'] or full_
                    if part.get('station'): c['housed']=f"{part['town']} ({part['station']})"
                    if to:=placed(n[5:],t.get('table'),full_,part['town']):
                        m=re.fullmatch(r'(.*?, [A-Z]{2})(?: \((.*)\))?',to); c['stop']=m[1]; st['placed']+=1
                        if m[2]: c['housed']=f"{m[1].split(',')[0]} ({m[2]})"
                if x.get('mode') in('bus','ferry') and not c.get('by'): c['by']=x['mode']
                if x.get('mode')=='ship': c['by']='ferry'      # the site has one word for what goes on water, till the ships get their own (Step 2)
            if x.get('mode')=='bus' and host is not None and host.get('mode') not in('bus','ship') and host.get('number'): x['beside']=host['number']      # the train in whose column it is printed: coaches.py ties it to that one
            x['_i']=i; x['_host']=w if type(w) is int and w!=i else None; new[i]=x; out.append(x)
        for x in out:
            if x.get('mode') is None and (leg:=stub_(x)): x['segments'].append(leg); x['_more']=True; st['shuttles from a junction']+=1
        keep=[]
        for x in out:
            h=new.get(x['_host']); size=sum(map(len,x['segments']))
            if h is not None and size==1 and x.get('mode')=='bus' and 'branch' not in x and (leg:=ride_(x['segments'][0][0],h)): x['segments']=[leg]; size=2; st['buses with the town where they meet the train']+=1
            if h is not None and 'branch' in x and not x.get('feeder') and any(y.get('feeder') and y['_host']==x['_host'] for y in out): keep.append(x); st['branches beside feeders']+=1; continue      # 'New York 7:50, St. Louis 3:40 | St. Louis 5:30 ... San Antonio | lv Denison 7:25, ar Fort Worth 9:55': the cars from New York do not go to Denison without the train
            if h is not None and size==1 and x.get('mode') is None and 'branch' not in x and (leg:=fork_(x['segments'][0][0],h)): x['segments']=[leg]; x.pop('change',None); size=2; st['single towns on a fork']+=1
            if h is not None and ('branch' in x or size<2):
                h['segments']=h['segments']+x['segments']; h['_more']=True; st['branches' if 'branch' in x else 'singles']+=1
            else: keep.append(x)
        for j,x in enumerate(keep):
            for k in('number','beside'):
                if x.get(k): x[k]=re.sub(r'@\d+(?=\W|$)','',str(x[k]))      # '108@2' is the second column headed 108, and no number of a train
            if x.pop('_more',0): x['segments']=sorted(x['segments'],key=lambda s:s[0]['line'],reverse=x['direction']=='up')
            x['column']=j; x.pop('_i',0); x.pop('_host',0)
            if x.get('operator') and x.get('mode') in('bus','ship'): x['line']=full[x['operator']]
        t['trips']=keep; t['baseline']=True
    d['st']=st; return d

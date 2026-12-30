"""The pages that come from the baseline (data/parsed, made by parse.py from baseline/pages), handed to publish.py in the form of a printed column.

They were read by eye, so nothing that repairs a scan is let near them: no junk guard, no corrections.txt, no by_hand.py. What the parser found out is kept:
  - the branches of one train (the same number again from another town) are further segments of that train
  - a bus or a connecting train with two times or more is a trip of its own
  - one with a single time (Jackson Avenue 8:21, change at Jersey City) says when its passengers leave or arrive: it stays in the column of the train that it meets, in the place where it is printed
SINGLES keeps count of these, so that nothing goes unseen."""
import json,re
from collections import Counter
from pathlib import Path
import clocks; from printed_names import taken
R=Path(__file__).resolve().parent.parent; IN=R/'data/parsed'
def has(n): return (IN/f'{n}.json').exists() and not (n.startswith('rail') and int(n[5:9])<80)      # the pages of the airlines come with Step 2
def names(): return {p.stem for p in IN.glob('*.json') if has(p.stem)}
def large(P): return lambda n:P.key(n) in P.MAJ or P.key(n) in LARGE
LARGE=set('richmond washington newark baltimore dallas houston cleveland cincinnati detroit indianapolis louisville memphis denver'.split())
def known(P,b): return lambda n:(k:=P.key(P.split_state(P.wide(n))[0])) in P.BY[2]['bus' if b=='bus_' else 'rail'] or k in P.BY[2]['bus'] or k in P.BY[2]['rail']
PLACES={(p,re.sub(r'\W+',' ',n).strip().lower()):to for l in (R/'tools/places_on_page.txt').read_text(encoding='utf8').splitlines() if l.strip() and l[0]!='#' for p,n,to in [l.split(' | ')]}
def placed(page,table,*names):
    """the place that places_on_page.txt has for a town of this page: 'Louisville' on p. 684 is the one in Georgia"""
    return next((to for n in names if n for p in(f'{page}/{table}',page) if (to:=PLACES.get((p,re.sub(r'\W+',' ',re.sub(r'\{[^}]*\}|\([^)]*(?:time|T\.)\)','',n)).strip().lower())))),None)
def freight(x):
    """a train that takes no passengers: it stays in data/parsed, and the site, which is for travellers, does not show it. A mixed train is none"""
    C=[c for s in x['segments'] for c in s]; return bool(C) and all(c.get('kind')=='freight' for c in C)      # not by a note 'Freight Service only', which often holds for the end of the line alone (Summit Park to Thiells)
def load(n,P=None):
    d=json.loads((IN/f'{n}.json').read_text(encoding='utf8')); st=Counter()
    F={x['operator'] for t in d['tables'] for x in t['trips'] if x.get('operator')}; full={f:max((g for g in F if g.startswith(f)),key=len) for f in F}      # 'Reading Transportation' and 'Reading Transportation Co.' on one page
    for t in d['tables']:
        out=[]; new={}
        for i,x in enumerate(t['trips']):
            if freight(x): st['freight']+=1; continue
            if x.get('mode')=='air': st['air']+=1; continue      # 'Havana (Pan-Am. Airways) 2:00 PM' in the column of a train: it stays in data/parsed, and comes with the timetables of the air (Step 2)
            x=dict(x); calls=[c for s in x['segments'] for c in s]; w=x.get('meets',x.get('branch')); host=new.get(w) if type(w) is int and w!=i else None
            for c in calls:
                if P:
                    part=taken(c['stop'],large(P),known(P,n[:4]),c.pop('group',None)); k=clocks.of(c['stop']); full_=c['stop']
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
            x['_i']=i; x['_host']=w if type(w) is int and w!=i else None; new[i]=x; out.append(x)
        keep=[]
        for x in out:
            h=new.get(x['_host']); size=sum(map(len,x['segments']))
            if h is not None and ('branch' in x or size<2):
                h['segments']=h['segments']+x['segments']; h['_more']=True; st['branches' if 'branch' in x else 'singles']+=1
            else: keep.append(x)
        for j,x in enumerate(keep):
            if x.pop('_more',0): x['segments']=sorted(x['segments'],key=lambda s:s[0]['line'],reverse=x['direction']=='up')
            x['column']=j; x.pop('_i',0); x.pop('_host',0)
            if x.get('operator') and x.get('mode') in('bus','ship'): x['line']=full[x['operator']]
        t['trips']=keep; t['baseline']=True
    d['st']=st; return d

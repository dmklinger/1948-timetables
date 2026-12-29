"""Which company each table belongs to, under one name.

1. One company, one spelling: "Ohio Greyhound Lines" and "Ohio Greyhound Lines, Inc", "Royal Blue Coaches, Inc" and "ROYAL BLUE COACHES, Incorporated".
2. The two directions of a line are one company's. Where the table of the way back stands on the same page or the next, over the same stations, under another name, the heading of one of
   them was misread (Long Island Rail Road, and back with the Pennsylvania): both go to the company that has more trips at these stations. Not a table whose own company has the way
   back beside it (the Reading's trains to New York and back, with those of the Baltimore & Ohio among them), nor one that has its company from the heads of its columns.
3. The names that companies.txt puts right by hand ("name as read > right name")."""
import re
from pathlib import Path
from collections import Counter,defaultdict

RIGHT=dict([s.strip() for s in l.split(' > ')] for l in (Path(__file__).parent/'companies.txt').read_text(encoding='utf8').splitlines() if ' > ' in l and l[0]!='#')

def plain(o):
    o=re.sub(r'\([^)]*\)','',o.lower().replace('&','and')); o=re.sub(r'\b(the|inc|incorporated|co|company|corp|corporation|ltd|limited|of|and)\b','',o)
    return re.sub(r'[^a-z]','',re.sub(r'\b(greyhound|trailways) lines?\W*$',r'\1',re.sub(r'\blines\b','line',o.replace('buslines','bus lines'))))

def tidy(o):
    """A word run into the one before it, or a letter of "Railroad" misread: "Inter-Californiarailwaycompany", "Ratlroad"."""
    o=re.sub(r'(?i)(?<=[a-z]{3})(railroad|railway)(company)?$',lambda m:' '+m[1].capitalize()+(' Company' if m[2] else ''),o)
    return re.sub(r'\bR[a-z]{1,2}[il1]road\b',lambda m:m[0] if m[0]=='Railroad' else 'Railroad',o)

def one_spelling(count):
    """{name: trips} -> {name: the name most of its trips have}"""
    by=defaultdict(list)
    for o in count: by[plain(o)].append(o)
    out={}
    for k,l in by.items():
        best=max(l,key=lambda o:(count[o],o)); long=[o for o in l if count[o]>=.05*count[best]]; best=best if not best.isupper() else max(long,key=lambda o:(not o.isupper(),count[o]))
        for o in l: s=tidy(best) if k else o; out[o]=RIGHT.get(s,s)
    return out

TUBES='Hudson and Manhattan Railroad'      # taken out of the columns of the trains that it meets (mend.tubes), and no part of them
def one_company(tables):
    """tables: {id: dict(train, page, firm, trips: [[town]])}; changes `firm` where the way back is another company's -> [(id, was, is)]"""
    at=defaultdict(Counter); pages=defaultdict(list); changed=[]
    for i,t in tables.items():
        pages[t['train'],t['page']].append(i); ranks=defaultdict(list); t['size']=len(t['trips'])
        for l in t['trips']:
            for k,p in enumerate(l):
                ranks[p].append(k/max(1,len(l)-1)); at[t['train'],p][t['firm']]+=1
        t['rank']={p:sum(v)/len(v) for p,v in ranks.items()}
    def back(a,b):
        both=[p for p in a if p in b]
        if len(both)<3 or len(both)<.7*min(len(a),len(b)): return False
        s=[((a[p]-a[q])*(b[p]-b[q])) for i,p in enumerate(both) for q in both[:i]]; return sum((v>0)-(v<0) for v in s)<-.3*len(s)
    near=lambda t:[j for d in(-1,0,1) for j in pages.get((t['train'],t['page']+d),[])]; whole={i for i,t in tables.items() if t['firm'] and any(tables[j]['firm']==t['firm'] and back(t['rank'],tables[j]['rank']) for j in near(t) if j!=i)}
    for (train,page),l in list(pages.items()):
        for i in l:
            for j in [j for j in l if j>i]+pages.get((train,page+1),[]):
                a,b=tables[i],tables[j]
                if not a['firm'] or not b['firm'] or a['firm']==b['firm'] or TUBES in(a['firm'],b['firm']) or not back(a['rank'],b['rank']): continue
                both=[p for p in a['rank'] if p in b['rank']]; votes=Counter()
                for p in both: votes[a['firm']]+=at[train,p][a['firm']]; votes[b['firm']]+=at[train,p][b['firm']]
                votes[a['firm']]-=a['size']*len(both); votes[b['firm']]-=b['size']*len(both); win=votes.most_common(1)[0][0]
                if votes[a['firm']]==votes[b['firm']]: continue      # nothing else runs there: two companies may well share the road
                t,k=(b,j) if win==a['firm'] else (a,i)
                if k in whole or t.get('sure'): continue
                changed.append((k,t['firm'],win)); t['firm']=win
    return changed

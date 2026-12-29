"""The last part of the audit: of the calls that a stage dropped (work/audit.json, work/audit_site.json) those that the finished site has nowhere, at no town of a like name at that minute.   python tools/audit_gone.py"""
import json,re,sys
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from rapidfuzz import fuzz
R=Path(__file__).resolve().parent.parent; sys.stdout.reconfigure(encoding='utf8')
key=lambda s:re.sub(r'[^a-z]','',re.sub(r'\(.*?\)|\{.*?\}|,.*$','',s.lower()).replace('saint','st')); full=lambda s:re.sub(r'[^a-z]','',s.lower())
NOISE=re.compile(r'(?i)^\W*(?:mo|tu|we|th|fr|sa|su|mon|tue|wed|thu|fri|sat|sun|am|pm|a m|p m|\W|\d)+$|arrive|leave|sleeping|coaches|reclining|lounge|dining|service|sections|compt|breakfast|january|february|march|april|\bjan\b|\bfeb\b')
J=json.loads((R/'work/audit_site.json').read_text(encoding='utf8')); there={int(t):{key(a) for a,_ in l}|{full(s) for _,s in l if s} for t,l in J['there'].items()}
alike=lru_cache(None)(lambda a,b:a==b or len(a)>4 and len(b)>4 and (a in b or b in a) or fuzz.ratio(a,b)>=72)
def elsewhere(stop,t,train):      # at that minute by the same kind of vehicle; an hour away it may be the other clock
    k=key(stop); f=full(stop); m=int(t[:2])*60+int(t[3:])
    return bool(NOISE.search(stop)) or len(k)<3 or any(alike(k,q) or alike(f,q) for d in(0,60,-60) for q in there.get((m+d)%720+720*train,()))
def show(what,L):
    L=[(p,g) for p,g in L if g]; L.sort(key=lambda e:-len(e[1])); print(f'\n{what}: {sum(len(g) for _,g in L)} calls on {len(L)} pages')
    for p,g in L[:70]: print(' ',p,len(g),', '.join(f'{k} x{v}' for k,v in Counter(x[0] for x in g).most_common(7))[:210])
B=[(o['page'],[(c[3],c[4],c[1],c[2]) for c in o['gone'] if not elsewhere(c[3],c[4],o['page'].startswith('rail'))]) for o in json.loads((R/'work/audit.json').read_text(encoding='utf8'))]
C=[(p,[(e[3],e[4],e[5],e[2]) for e in g if e[1]!='air' and not elsewhere(e[3],e[4],e[1]=='train')]) for p,g in J['C']]
show('Dropped before site-data (corrections.txt, publish.py) and nowhere on the site',B); show('Dropped in the build (build_site.py) and nowhere on the site',C)
(R/'work/audit_gone.json').write_text(json.dumps(dict(B=B,C=C,D=J['D']),ensure_ascii=False),encoding='utf8')

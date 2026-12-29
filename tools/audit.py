"""Where printed times get lost on the way from the scan to the site.   python tools/audit.py        writes work/audit.txt and work/audit.json
  A  cells of the software reading (work/raw) that look like a time and are in no table of data/pages
  B  calls of data/pages that are in no table of site-data (publish.py, the by-hand pages and corrections.txt)
A call is lost for good when the site has no call at a town of that name at that minute, on any page: then nothing else shows it."""
import json,re,sys
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
R=Path(__file__).resolve().parent.parent
key=lambda s:re.sub(r'[^a-z]','',re.sub(r'\(.*?\)|\{.*?\}|,.*$','',s.lower()).replace('saint','st'))
def calls(p):
    d=json.loads(p.read_text(encoding='utf8')); out=[]; d=d if isinstance(d,dict) else {'tables':d}
    for t in d['tables']:
        for x in t.get('trips',()):
            for s in x['segments']:
                for c in s:
                    if c.get('time'): out.append((t['id'],x.get('column'),x.get('number'),c['stop'],c['time'],str(c.get('printed') or ''),t.get('mode') or d.get('mode'),t.get('operator')))
    return out
def one(n):
    a=R/f'data/pages/{n}.json'; b=R/f'site-data/t/{n}.json'; A=calls(a) if a.exists() else []; B=calls(b) if b.exists() else []; raw=Counter()
    for f in (R/'work/raw').glob(f'{n}*.json'):
        m=json.loads(f.read_text(encoding='utf8'))
        for c in m['cells']:
            q=re.fullmatch(r'[^\d]{0,2}(1[0-2]|[1-9])[ .:]?([0-5]\d)[^\d]?',c[4])
            if q and c[5]>.9: raw[q[1]+q[2]]+=1
        break
    have=Counter(re.sub(r'\D','',c[5]) for c in A) or Counter()
    have=Counter(str(int(c[4][:2])%12 or 12)+c[4][3:] for c in A)
    atB=Counter((c[1],c[4]) for c in B); lost=[]
    half=lambda t:(int(t[:2])%12,t[3:]); B12=Counter((c[1],half(c[4])) for c in B)
    byhand=bool(B) and all(c[1] is None for c in B)
    for c in A:
        if B12[c[1],half(c[4])]>0: B12[c[1],half(c[4])]-=1
        else: lost.append(c)
    return n,sum(raw.values()),sum((raw-have).values()),len(A),len(B),lost,[(key(c[3]),c[4]) for c in B],byhand
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); N=sorted(p.stem for p in (R/'work/raw').glob('*.json') if re.fullmatch(r'(bus|rail)_\d{4}',p.stem))
    with ProcessPoolExecutor(12) as e: S=list(e.map(one,N,chunksize=16))
    half=lambda t:(int(t[:2])%12,t[3:]); there=defaultdict(set)
    for s in S:
        for k,t in s[6]: there[half(t)].add(k)
    alike=lru_cache(None)(lambda a,b:SequenceMatcher(None,a,b,False).ratio()>=.72)      # 'Sanctl Spiritus.lye' is Sancti Spiritus
    NOISE=re.compile(r'(?i)^\W*(?:mo|tu|we|th|fr|sa|su|mon|tue|wed|thu|fri|sat|sun|am|pm|a m|p m|\W|\d)+$|arrive|leave|sleeping|coaches|reclining|lounge|dining|service|sections|compt|january|february|march|april')
    def elsewhere(c): k=key(c[3]); return bool(NOISE.search(c[3])) or len(k)<3 or any(k==q or len(k)>4 and (k in q or q in k) and len(q)>4 or alike(k,q) for q in there[half(c[4])])
    out=[]; T=Counter()
    for n,raw,miss,a,b,lost,_,hand in S:
        gone=[c for c in lost if not elsewhere(c)]; book=n[:4].strip('_'); T[book,'raw']+=raw; T[book,'A']+=miss; T[book,'pages']+=a; T[book,'site']+=b; T[book,'B']+=len(lost); T[book,'gone']+=len(gone); out.append(dict(page=n,raw=raw,A=miss,calls=a,site=b,B=len(lost),gone=gone,hand=hand))
    print(dict(T)); (R/'work/audit.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
    print('\nA: most cells that no table took'); [print(o['page'],o['A'],'of',o['raw'],'| tables have',o['calls'],'| site',o['site'],'by hand' if o['hand'] else '') for o in sorted(out,key=lambda o:-o['A'] if o['site']<o['raw']*.7 else 0)[:60]]
    print('\nB: most calls lost and found nowhere else'); [print(o['page'],len(o['gone']),'of',o['B'],'lost;',', '.join(f'{k} x{v}' for k,v in Counter(c[3] for c in o['gone']).most_common(9))) for o in sorted(out,key=lambda o:-len(o['gone']))[:90] if o['gone']]

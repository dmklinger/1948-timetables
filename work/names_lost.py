# station names that the software read on the page and the transcript has nowhere: a table written on the station column of another one, or rows left out
import sys,re,json; sys.path.insert(0,'tools'); import transcript as T
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from rapidfuzz import fuzz
def one(n):
    ps=[p for p in (T.RAW/f'{n}_u.json',T.RAW/f'{n}.json') if p.exists()]
    if not ps: return n,None
    m=json.load(open(ps[0],encoding='utf8')); raw=re.sub(r'[^a-z\n]','',Path(f'transcripts/pages/{n}.txt').read_text('utf8').lower()); lost=[]; k=0
    from collections import Counter
    Y=Counter(round((c[1]+c[2])/2/4) for c in m['cells'] if re.fullmatch(r'\W?(1[0-2]|[1-9])\W{0,2}[0-5]\d\w?',str(c[4]).strip()))
    beside=lambda y:sum(Y[round(y/4)+j] for j in(-1,0,1))>=2
    for s in [str(c[4]) for c in m['cells'] if beside((c[1]+c[2])/2)]+[str(t[4]) for t in m['text'] if beside((t[1]+t[3])/2)]:
        if not re.search(r'[A-Za-z]{4}.*(\.{2,}|-{2,}|…|_{2,}| [Aa]r\b| [Ll]v\b|$)',s) or len(s)>60 or len(s.split())>6: continue
        w=re.sub(r'[^a-z]','',re.sub(r'\(.*?\)|\b(Lv|Ar|lv|ar|LV|AR)\b','',re.sub(r'^\W*(Lv|Ar)','',s)).lower())
        if not 5<=len(w)<=22 or len(re.findall('[ilt]',w))<1 or len(re.findall('[iltvpgykfdusbh]',w))<2 or re.search(r'(.)\1\1',w): continue
        k+=1
        if w[:6] in raw or w[1:7] in raw or w[-6:] in raw or fuzz.partial_ratio(w,raw)>=80: continue
        lost.append(s.strip(' .-_')[:22])
    return n,(len(lost),k,lost)
if __name__=='__main__':
    A=sys.argv[1:] or [p.stem for p in sorted(Path('transcripts/pages').glob('*.txt'))]
    with ProcessPoolExecutor(7) as X: R=[r for r in X.map(one,A,chunksize=8) if r[1]]
    for n,r in sorted(R,key=lambda x:-x[1][0]/(x[1][1]+15))[:45]: print(n,f'{r[0]} of {r[1]}',' | '.join(r[2][:9]))

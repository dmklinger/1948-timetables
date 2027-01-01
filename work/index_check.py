"""index_check.py PAGE ... - index pages: lines of the software's reading (work/raw) that the transcript does not seem to have. Mostly the software is wrong; three or more in a row are an entry or a piece of a column that was skipped"""
import sys,json,re; from pathlib import Path; from rapidfuzz import fuzz
R=Path(__file__).resolve().parents[1]; sys.stdout.reconfigure(encoding='utf8'); S=str.maketrans('l1|i0o5s8b','iiiioossbb')
bare=lambda s:re.sub(r'[^a-z0-9]','',s.lower()).translate(S)
OFFICERS=re.compile(r'(?i)manager|president|agent|phone|superintend|owner|treasurer|secretary|traffic|index|see note|figures shown|reclaims|\boffice address')
for n in sys.argv[1:]:
    d=json.load(open(R/f'work/raw/{n}.json',encoding='utf8')); w,h=d['size']; text=bare((R/f'transcripts/pages/{n}.txt').read_text(encoding='utf8')); L=[t for t in d['text'] if len(bare(t[4]))>4 and not OFFICERS.search(t[4])]; X=[]
    for t in sorted(L,key=lambda t:(round(t[0]/w*8),t[1])):
        k=bare(t[4]); s=100 if k in text else fuzz.partial_ratio(k,text)
        if s<78: X.append((t[0]/w,t[1]/h,t[4],round(s)))
    print(f'{n}: {len(L)} lines of the software, {len(X)} not found'); print(*[f'   x {x:.2f} y {y:.2f}  {t}  ({s})' for x,y,t,s in X[:40]],sep='\n')

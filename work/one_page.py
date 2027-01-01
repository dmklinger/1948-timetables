# what the build makes of one page, with the pieces of a train joined where it stands still in a town (variant 1), or as it is (0): work/venv/Scripts/python work/one_page.py rail_0814 17 508
import sys,json,re; sys.path.insert(0,'tools'); from pathlib import Path; import build_site as b
n,tab,no=sys.argv[1:4]; b.init()
T0=json.load(open(f'site-data/t/{n}.json',encoding='utf8')); m=lambda c:int(c['time'][:2])*60+int(c['time'][3:])
def join(T):
    k=0
    for t in T:
        for x in t['trips']:
            S=x['segments']
            for i in range(len(S)-1):
                j=next((j for j in range(i+1,len(S)) if len(S[j])>1),None)
                if j is None or j==i+1 or len(S[i])<2: continue
                a,c=S[i][-1],S[j][0]
                if a['stop']==c['stop'] and (m(c)-m(a))%1440<=60 and all(y.get('by')=='bus' for g in S[i+1:j] for y in g): S[i]=S[i]+S[j]; del S[j]; k+=1; break
    return k
for v in(0,1):
    T=json.loads(json.dumps(T0)); print('variant',v,'joined',join(T) if v else 0); p=Path(f'work/pagelab/{n}.json'); p.write_text(json.dumps(T,ensure_ascii=False),encoding='utf8'); o,st=b.one(p); rows=o if isinstance(o,list) else [o]
    for r in rows:
        r=list(r); t=r[0]
        if isinstance(t,dict) and str(t.get('table'))!=tab: continue
        for x in r[1:]:
            for y in (x if isinstance(x,list) else [x]):
                s=str(y)
                if no in s[:400]: print('  ',s[:260],'…',s[-120:])

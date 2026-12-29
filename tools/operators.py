"""Bus guide 'Index to Motor Coach Lines' -> work/operators.json: table range -> operating company. Personnel lines are ignored."""
import json,re,pathlib,sys
R=pathlib.Path(__file__).resolve().parent.parent
NOT=re.compile(r"(?i)address|president|manager|auditor|agent|secretary|treasurer|superintendent|supervisor|owner|comptroller|controller|director|attorney|counsel|clerk|representative|foreman|partner|proprietor|\bvice\b|^\(see|continued|index|table no|for index|chief|engineer|^owned|traffic|operator:|chairman|receiver|:")
RNG=re.compile(r'(\d{1,4})\s*([a-zA-Z]?)\s*(?:[-–—~]\s*(\d{1,4})\s*([a-zA-Z]?))?')
def page(m,mid=None):
    T=[t for t in m['text'] if t[5]>.5]; heads=[t for t in T if re.search(r'TABLE\s*N',t[4])]
    A=' '.join(t[4].upper() for t in T if t[1]<260)
    if 'MAPS' in A or not('COACH LINES' in A or 'TABLE N' in A): return []
    xs=sorted(t[0] for t in heads); out=[]; split=(xs[0]+90) if xs and 450<xs[0]<760 else 700
    for lo,hi in ((0,split),(split,9999)):
        top=min((t[1] for t in heads),default=200); C=[t for t in T if lo<=t[0]<hi and t[1]>top+4]; right=next((t[2] for t in heads if lo<=t[0]<hi),max((t[2] for t in C),default=0))
        rng=[t for t in C if right-45<t[2]<right+40 and re.search(r'\d{2,4}\s*[a-zA-Z]?\s*$',t[4]) and not re.search(r'[A-Za-z]{4}',re.sub(r'.*[._-]{2,}','',t[4]))]
        for r in rng:
            y=(r[1]+r[3])/2; L=[t for t in C if abs((t[1]+t[3])/2-y)<9 and t[0]<right-150 and re.search('[A-Za-z]{3}',t[4])]
            if not L: continue
            nm=min(L,key=lambda t:t[0]); name=re.split(r'[._]{2,}|-{3,}',nm[4])[0]
            if NOT.search(name): continue
            code=re.findall(r'\(([^)]*)\)',name); name=re.sub(r'\s*\(.*','',name).strip(' .,-_')
            tail=re.split(r'[._]{2,}|-{3,}',r[4])[-1].strip(' .-_')
            for a,_,b,_ in RNG.findall(tail):
                a=int(a); b=int(b) if b else a
                if b<a: b=a
                if b-a<900 and a>0: out.append(dict(name=name,code=next((c for c in code[::-1] if c.lower()!='map'),None),a=a,b=b,page=m['name'][:8]))
    return out
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); O=[]
    for i in range(9,34):
        p=R/f'work/raw/bus_{i:04}.json'
        if p.exists(): O+=page(json.load(open(p,encoding='utf8')))
    (R/'work/operators.json').write_text(json.dumps(O,ensure_ascii=False,indent=0),encoding='utf8')
    cov=set(); [cov.update(range(o['a'],o['b']+1)) for o in O]; print(len(O),'entries, pages',sorted({o['page'] for o in O}),'cover',len(cov)); print(' ; '.join(f"{o['name']} {o['a']}-{o['b']}" for o in O)[:5000])

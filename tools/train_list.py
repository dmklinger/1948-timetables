"""The railroads' own lists of their trains, "No. 16, Ohio State Limited, Daily" with the cars below it, out of the transcribed equipment pages (baseline/pages) into work/names.json.
numbers: company|number -> name. runs: where the cars listed under that name run. other: cars of another train of that number. lexicon: every name that is printed somewhere. trains.py and meaning.py read it."""
import sys,re,json
from pathlib import Path
from collections import Counter,defaultdict
R=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(R/'tools'))
small=lambda w:re.sub('^saint','st',re.sub('[^a-z]','',w.lower()))
bare=lambda n:re.sub('[^a-z0-9]','',re.sub(r'(?i)^(the|new) ','',n.strip()).lower())
NUM=r'\d{1,4}[A-Z]?(?:\s?[-–]\s?\d{1,4})*'; NOS=re.compile(rf'(?:\bTrains?\s*)?\bNo(?:s)?\.?\s*({NUM}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s*&\s*){NUM})*)|\bTrains?\s+({NUM}(?:(?:\s*,\s*|\s+and\s+|\s*&\s*){NUM})*)')
def groups(s):      # 3, 5 and 7 are trains of their own, and 17-18 a train and its return; 33-47-63 is one number, cars that go on with another train
    G=[[str(int(v)) for v in re.findall(r'\d+',g)] for g in re.split(r',|&|and',s)]
    return [k for g in G if g for k in (['-'.join(g)] if len(g)>1 and all(abs(int(a)-int(b))>1 for a,b in zip(g,g[1:])) else g)]
def main():
    roads=[(int(l.split(' ',1)[0]),l.split(' ',1)[1].strip()) for l in open(R/'tools/rail_operators.txt',encoding='utf8') if l[0].isdigit()]
    import names
    lex={bare(n):n.replace(' De ',' de ') for n in names.KNOWN.split('|')}; spots=set(); printed=Counter(); firm={}
    for f in sorted((R/'data/parsed').glob('rail_*.json')):
        d=json.loads(f.read_text(encoding='utf8')); c=Counter()
        for t in d['tables']:
            for x in t['trips']:
                c[x.get('operator') or t.get('operator')]+=1
                if x.get('train_name'): printed[x['train_name']]+=1
                for s in x['segments']:
                    for v in s: spots.add(small(re.sub(r'[({,].*','',v['stop'])))
        if c: firm[d['pdf_page']]=c.most_common(1)[0][0]
    import trains; FIX=trains.names_()
    for n,_ in printed.most_common(): n=FIX.get(n,n).replace(' De ',' de '); n!='-' and lex.setdefault(bare(n),n)
    spots={s for s in spots if len(s)>3}; towns={bare(s) for s in spots}; full=dict(lex); lex={k:n for k,n in lex.items() if k!='extrafare' and len(k)>3 and k not in towns or k in('chief','scout')}
    def town(w,end):      # the town that a cell ends with, or begins with
        w=small(re.sub(r'N\.\s?Y\.(?!\s?C)','New York',re.sub(r'\([^)]*\)','',w))); r=range(len(w)-3) if end else range(len(w),3,-1); return next((v for i in r if (v:=w[i:] if end else w[:i]) in spots),None)
    def twins(l): return [(a,b) for a,b in l for a in (('minneapolis','stpaul') if re.match('m[a-z]*stpaul$',a) else (a,)) for b in (('minneapolis','stpaul') if re.match('m[a-z]*stpaul$',b) else (b,))]
    def ends(s): return twins(ends_(re.sub(r'(?i)winston[-–—]salem','Winston Salem',s)))
    def ends_(s):      # New York to St. Louis; New York-Atlanta; between Cincinnati and New Orleans
        if z:=re.search(r'(?i)between\s+(.+?)\s+and\s+(.+)',s): a,b=town(z[1],False),town(z[2],False); return [(a,b),(b,a)] if a and b and a!=b else []
        z=re.split(r'\s+to\s+',s,maxsplit=1)
        if len(z)==2: a,b=town(z[0],True),town(z[1],False); return [(a,b)] if a and b and a!=b else []
        z=re.split('[-–—]',s); return [(a,b) for l,r in zip(z,z[1:]) if (a:=town(l,True)) and (b:=town(r,False)) and a!=b]
    DULL=re.compile(r"(?i)\b(daily|except|saturdays?|sundays?|sun|sat|holidays?|only|week-?days|(west|east|north|south)(ward|bound)|tables?|via|nos?|trains?|passenger|freight|^mail|^express|locals?|service|cars?|equipment|streamlin\w*|diesel\w*|powered|all|pullmans?|coach(es)?|section|between|from|to|trip|r\. ?r|see|note|night trains|day trains|extra fare|line$|st$)\b")
    def title(t):
        """the name in a heading; a part by itself is one also where it is that of a town or a river: the Kennebec, the Maple Leaf"""
        inner=' | '.join(re.findall(r'\(([^)]*)\)',t)); return title_(re.sub(r'\([^)]*\)',' | ',t)) or inner and title_(inner)
    def title_(t):
        t=NOS.sub(' | ',t); parts=[g.strip(' .-–—') for g in re.split(r'[,;:|★"“”]|[-–—]{1,2}(?=\s|The)|(?<=\|)\s?[-–—]{1,2}|\.(?=\s|$)|\band (?=The )',t)]; w=re.findall(r"[A-Za-z0-9'’.]+",t); best=None
        for g in parts:
            if bare(g) in lex: return lex[bare(g)]
        for i in range(len(w)):
            for j in range(min(len(w),i+7),i,-1):
                if (k:=bare(' '.join(w[i:j]))) in lex and (not best or len(k)>len(best)): best=k
        if best: return lex[best]
        for i,g in enumerate(parts):
            if re.search('(?i)^(great northern|northern pacific|royal york)$',g) or all(small(v) in spots for v in re.split(' and ',g)) and ' and ' in g: continue      # a railroad, a hotel, two towns
            way=re.search(r'[A-Za-z.]\s?[-–—]\s?[A-Z]| to ',g)
            if bare(g) in full and not way: return full[bare(g)]
            if not way and 4<len(g)<40 and not DULL.search(g) and (re.match(r'The [A-Z][a-z]{3}',g) or (' ' in g or not parts[i-1]) and re.fullmatch(r"[A-Z][\w'’.&-]*(?:\s(?:[A-Z][\w'’.&-]*|of|the|and))*",g)): g=re.sub('(?i)^the ','',g); g=g.title() if g.isupper() else g; fresh[g]+=1; return g
    vote=defaultdict(Counter); maybe=defaultdict(Counter); rows=[]; none=Counter(); fresh=Counter()
    for f in sorted((R/'baseline/pages').glob('rail_*.json')):
        d=json.loads(f.read_text(encoding='utf8')); p=int(f.stem[5:9]); o=next((n for q,n in roads[::-1] if q<=p),'-'); o=o if o!='-' else firm.get(p)
        if not o: continue
        more=[]      # on some pages the list stands among the notes: "No. 12-23—Mill Cities Limited—Daily—AC Sleeping Car Kansas City to Minneapolis"
        for v in (v for n in d['notes'] for v in (n.get('text') if isinstance(n.get('text'),list) else [n.get('text')]) if isinstance(v,str)):
            at_=list(re.finditer(rf'\bNo\.\s?{NUM}\s?[-–—]{{1,2}}(?=(?:The )?[A-Z][a-z]+ ?[A-Z]?[^-–—]{{0,40}}[-–—]{{1,2}}\s?Daily)',v))
            for a,z in zip(at_,[*at_[1:],None]): w=re.split(r'[-–—]{1,2}\s?(?=Daily)',v[a.start():z and z.start()],maxsplit=1); more.append(dict(title=w[0],rows=[dict(cells=re.split(r'\.\s|[-–—]\(',w[1]))]))
        for b in [*d['equipment'],*more]:
            t=(b.get('title') or '').replace('F. F. V.','F.F.V.'); ns=[g for m in NOS.finditer(t) for g in groups(m[1] or m[2])]
            if not ns: continue
            n=title(re.sub(r'\band (?:(?!\band\b)[^()])*\((?i:via) [^)]*\)','',t)) or title(t); n='' if n=='New York' else n; both=bool(re.search(r'\d\s*(and|&)\s*\d',t)); e=set()
            if not n and (z:=re.sub(r'(?i)\b(daily|except|saturday|sunday|only|westward|eastward|northbound|southbound|table|no|nos|train|trains|and)\b|\W|\d','',NOS.sub('',t))): none[f.stem[5:],t[:90]]+=1
            for r in b.get('rows') or []:
                for c in r.get('cells') or []:
                    if isinstance(c,str) and not re.match(r'(?i)(from|to|for)\b',c): e|={q for a,z in ends(c) for q in ([(a,z),(z,a)] if both else [(a,z)])}
            rows.append((o,ns,n,e))
            # "No. 42--Phoenix to Ash Fork. No. 20--Ash Fork to Chicago (The Chief)": the name is that of one of them, and of both only where no list says anything else
            parts_=set(re.findall(r'\bNo\.? ?(\d+)\s?[-–—]{1,2}\s?[A-Z][\w. ]+? to [A-Z]',t))
            if n: [(maybe if len(parts_)>1 and g in parts_ else vote)[f'{o}|{g}'].update([n]) for g in ns]
    for k,c in maybe.items():
        if k not in vote and len(c)==1: vote[k]=c
    N={k:c.most_common(1)[0][0] for k,c in vote.items()}; alone=defaultdict(set); with_=defaultdict(set); soft=defaultdict(Counter)
    for o,ns,n,e in rows:
        for g in ns:
            for q in g.split('-') if '-' in g else (): 
                if n: soft[f'{o}|{q}'][n]+=1; with_[f'{o}|{q}']|=e
            if not n and '-' not in g: alone[f'{o}|{g}']|=e
    for k,c in soft.items():
        if k not in N and (not alone.get(k) or alone[k]&with_[k]): N[k]=c.most_common(1)[0][0]
    runs=defaultdict(set); other=defaultdict(set)
    for o,ns,n,e in rows:
        for q in {q for g in ns for q in [g,*g.split('-')]}: (runs if n and N.get(f'{o}|{q}')==n else other)[f'{o}|{q}']|=e
    (R/'work/names.json').write_text(json.dumps(dict(lexicon=sorted({**{k:n for k,n in full.items() if printed[n]>2 or n in printed and ' ' in n},**lex}.values()),entries=[[o,g,n,sorted(e)] for o,ns,n,e in rows for g in ns],numbers=dict(sorted(N.items())),runs={k:sorted(v) for k,v in sorted(runs.items()) if k in N and v},other={k:sorted(v) for k,v in sorted(other.items()) if k in N and v}),ensure_ascii=False,indent=0),encoding='utf8')
    print('lists of trains:',len(rows),'entries',len(N),'numbers with a name; headings without a name that is known',len(none),'names in the lists only',len(fresh),dict(fresh.most_common(40))); print(*none,sep='\n',file=open(R/'work/list_unnamed.txt','w',encoding='utf8'))
if __name__=='__main__': main()

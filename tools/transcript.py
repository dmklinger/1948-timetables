"""The transcripts (transcripts/pages/*.txt, rules in transcripts/FORMAT.md): reading them, and checking them.

    python tools/transcript.py check rail_0203 ...     what is wrong or doubtful on these pages
    python tools/transcript.py status                  how far the transcription is
The check has two halves: the file by itself (cells to columns, signs explained, clock running forward), and the file against the software reading
in work/raw, which was made without it. Where two independent readings agree a figure is right; where they do not, somebody looks at the scan."""
import json,re,sys
from pathlib import Path
from difflib import SequenceMatcher
import os
R=Path(__file__).resolve().parent.parent; T=Path(os.environ.get('TRANSCRIPTS') or R/'transcripts/pages'); RAW=R/'work/raw'
CELL=re.compile(r'^(?P<sign>.*?)(?P<h>1[0-2]|0?[1-9])(?P<m>[0-5]\d)(?P<p>p?)(?P<after>[^\d\s?]*)(?P<q>\??)$')
EMPTY={'-','–','—','...','..','.',''}; HALF={'AM','PM','A.M.','P.M.','Noon','Night','Midnight','NOON','NIGHT'}
WORDS=re.compile(r'^(\[.+\]|[↓↑→←|]+|[A-Za-z][A-Za-z_.&\'’/-]{2,}.*)$')
KEYS={'from','format','at','page','printed','kind','company','text','date','clock','cols','days','reads'}

def cell(t):
    """{'sign','h','m','pm','sure'} for a time; {'sign'} for a sign alone; {'text'} for words; None for nothing"""
    if t in EMPTY or t.lstrip('*†‡§¶') in HALF: return None
    if re.match(r'^\D*\[.*\]\??$',t): return dict(text=t)
    t=re.sub(r'(?<=\d|p|\?)\{[^}]*\}$','',t)
    m=CELL.match(t)
    if m: return dict(sign=m['sign']+m['after'],h=int(m['h']),m=int(m['m']),pm=m['p']=='p',sure=not m['q'])
    if re.search(r'\d{3}',t) and not t.startswith('['): return dict(bad=t)
    t=re.sub(r'^(\S{1,3})[-.]$',r'\1',t) if '/' not in t else t      # f- : a sign with dashes
    return dict(text=t) if WORDS.match(t) else dict(sign=t)
def minute(c): return (c['h']%12+12*c['pm'])*60+c['m']

def station(s):
    m=re.match(r'^\s*(?:(\d+(?:\.\d+)?)\s+)?(?:(lv|ar|arr|lve)\.?\s+)?(.*?)\s*(?:\{(.*)\})?\s*$',s)
    return dict(miles=m[1],at={'arr':'ar','lve':'lv'}.get(m[2],m[2]),name=m[3],signs=m[4])

def load(p):
    """page -> {'page',…,'signs':{},'tables':[…],'notes':[…],'equipment':[…],'fares':[…],'skipped':[…],'errors':[…]}"""
    P=dict(signs={},tables=[],notes=[],equipment=[],fares=[],skipped=[],errors=[]); here='head'; tab=None; order=[]
    for no,raw in enumerate(Path(p).read_text(encoding='utf8').splitlines(),1):
        l=raw.strip()
        if not l: continue
        h=re.match(r'^\[([a-z]+)([^\]]*)\]\s*(.*)$',l)
        if h and h[1] in('signs','table','train','note','equipment','fares','index','skipped'):
            here=h[1]; rest=h[3]
            if here in('table','train'):
                tab=dict(id=h[2].strip(),kind=here,title=rest,signs={},notes={},names={},kinds={},rows=[],line=no,across=h[2].strip().endswith('across'),each=h[2].strip().endswith('departures')); P['tables'].append(tab)
            elif here=='note': P['notes'].append(dict(text=rest,table=len(P['tables'])-1))
            elif here=='equipment': P['equipment'].append(dict(title=rest,rows=[],table=len(P['tables'])-1))
            elif here in('fares','index'): P.setdefault(here,[]).append(dict(title=rest,rows=[]))
            elif here=='skipped' and rest: P['skipped'].append(rest)
            elif here=='signs' and h[2].strip(): P['errors'].append((no,'[signs] takes no name'))
            continue
        if here in('note','signs') and tab and fits(tab,l): here='table'      # a note among the rows of a table: the rows go on under it
        if here=='head':
            k,_,v=l.partition(':')
            if _ and k in KEYS: P[k]=(P[k]+' / '+v.strip()) if k in P else v.strip()
            else: P['errors'].append((no,'not understood: '+l[:60]))
        elif here=='signs':
            k,e,v=l.partition(' = ')
            if e: P['signs'][k.split(' (')[0].strip()]=v.strip()
            elif P['signs']: x=list(P['signs'])[-1]; P['signs'][x]+=' '+l
        elif here=='note': P['notes'][-1]['text']+='\n'+l
        elif here in('equipment','fares','index'): P[here][-1]['rows'].append([x.strip() for x in l.split('|')])
        elif here=='skipped': P['skipped'].append(l)
        else:
            m=re.match(r'^(note|name|kind)\s+(\S+(?:,\s*\S+)*)(\s+rows\s+.*?)?\s*=\s*(.*)$',l)
            k,c,v=l.partition(':')
            if m: tab[{'note':'notes','name':'names','kind':'kinds'}[m[1]]].setdefault(m[2],[]).append((m[3].strip()[5:]+': ' if m[3] else '')+m[4])
            elif c and k in KEYS and not re.match(r'^.*\|.*:',l.split(':')[0]):
                v=v.strip(); tab[k]=(tab[k]+' / '+v) if k in tab and k!='cols' else v
            elif re.match(r'^-{3,}$',l): tab['rows'].append(dict(rule=True))
            elif l.startswith('== '): tab['rows'].append(dict(block=l[3:],line=no))
            elif l.startswith('= '): tab['rows'].append(dict(text=l[2:],line=no))
            elif l.startswith('<<'): tab['rows'].append(dict(open=l[2:].strip(),line=no))
            elif l.startswith('>>'): tab['rows'].append(dict(close=True))
            elif '|' in l: row(tab,l,no,P)
            elif ' = ' in l and len(l.split(' = ')[0].split(' (')[0])<=12: k,_,v=l.partition(' = '); tab['signs'][k.split(' (')[0].strip()]=v.strip()
            else: P['errors'].append((no,'not understood: '+l[:60]))
    return P

def heads(tab):
    c=tab.get('cols')
    if c is None: return ([],[])
    a,s,b=c.partition('|'); return a.split(),b.split()
def fits(tab,l):
    if tab['across'] or l.count('|') not in(1,2): return False
    L,Q=heads(tab); x=l.split('|'); left,right=(x[0],x[2]) if len(x)==3 else ('',x[1]) if not L and Q else (x[0],''); return bool(L or Q) and len(left.split())==len(L) and len(right.split())==len(Q)
def row(tab,l,no,P):
    if tab['across']:
        c=[x.strip() for x in l.split('|')]; n=len([x for x in tab.get('cols','').split('|')])
        if n and len(c)!=n: P['errors'].append((no,f'{len(c)} cells, {n} heads: {l[:70]}'))
        tab['rows'].append(dict(cells=c,line=no)); return
    x=l.split('|'); L,Q=heads(tab)
    if len(x)>3: P['errors'].append((no,'more than two bars: '+l[:70])); return
    left,mid,right=(x[0],x[1],x[2]) if len(x)==3 else (x[0],x[1],'') if not l.startswith('|') else ('',x[0] or x[1],'')
    if len(x)==3 and tab.get('cols') is None: left,mid,right=x
    out=dict(line=no,**station(mid))
    if mid.strip().startswith('^'): out=dict(line=no,half=mid.strip()[1:].strip())      # the marks AM and PM: tools/baseline.py keeps them
    for side,s,h in(('left',left.split(),L),('right',right.split(),Q)):
        if s==['~'] or (not s and not h): s=['-']*len(h)
        n=len(h) if tab.get('cols') is not None else len(s)
        if len(s)!=n: P['errors'].append((no,f'{len(s)} cells on the {side}, {n} columns: {l[:90]}'))
        if 'half' not in out: out[side]=s
    tab['rows'].append(out)

def columns(tab):
    """[(head, 'left'|'right', [(row, cell)] in the order of the page)]"""
    L,Q=heads(tab)
    if tab.get('cols') is None:
        r=next((r for r in tab['rows'] if 'left' in r),None)
        if not r: return []
        L,Q=['-']*len(r['left']),['-']*len(r['right'])
    out=[]
    for side,h in(('left',L),('right',Q)):
        for i,x in enumerate(h): out.append((x,side,[(r,cell(r[side][i])) for r in tab['rows'] if side in r and i<len(r[side])]))
    return out

def alone(P):
    """what is wrong with a transcript by itself"""
    E=[f'line {n}: {t}' for n,t in P['errors']]
    if 'kind' not in P: E.append('no kind')
    for t in P['tables']:
        nm=f"[{t['kind']} {t['id']}] line {t['line']}"
        known=set(P['signs'])|set(t['signs']); used={}
        if t['across']:
            for r in t['rows']:
                for c in r.get('cells',[])[1:]:
                    k=cell(c.replace(' ',''))
                    if k and 'bad' in k: E.append(f"line {r['line']}: no time: {c}")
            continue
        for h,side,C in columns(t):
            if t['each']: continue      # every figure is a trip of its own
            up=t.get('reads','')=='up' or side=='right' and t.get('reads','')!='down'; seq=[]
            for r,c in C:
                if not c: continue
                if 'bad' in c: E.append(f"line {r['line']}: no time: {c['bad']} ({r['name']}, column {h})"); continue
                if c.get('sign'):
                    for s in ([c['sign']] if c['sign'] in known else c['sign']):
                        if s not in known: used.setdefault(s,(r['line'],r['name'],h))
                if 'h' in c: seq.append((r,c))
                else: continue
            S=seq[::-1] if up else seq; brk={id(r) for r in t['rows'] if not 'name' in r}
            for (r,a),(s,b) in zip(S,S[1:]):
                d=(minute(b)-minute(a))%1440
                i,j=sorted((t['rows'].index(r),t['rows'].index(s)))
                if any(id(x) in brk for x in t['rows'][i:j]): continue      # another block, clock or day may begin here
                if d>720 and not (P.get('kind','').startswith('air') and d>900) and not (d>=1315 and re.search(r'(?i)time\b|\b[ECMP]\. ?T\.',r['name']+s['name'])): E.append(f"line {s['line']}: column {h} ({side}) goes back from {r['name']} {show(a)} to {s['name']} {show(b)}")
        for s,(n,a,h) in used.items(): E.append(f'line {n}: sign {s} is not explained ({a}, column {h})')
    return E
def show(c): return f"{c['sign']}{c['h']}{c['m']:02}{'p' if c['pm'] else ''}"

# ---- against the software reading
FIX=str.maketrans({'o':'0','O':'0','l':'1','I':'1','i':'1','x':'1'})
def scanned(n):
    """the columns of the software reading: [(x, [(y, digits)])]"""
    p=RAW/f'{n}_u.json'; p=p if p.exists() else RAW/f'{n}.json'
    if not p.exists(): return []
    out=[]
    for q in [p]+[RAW/f'{n}{s}.json' for s in('_r','_s','_s2') if (RAW/f'{n}{s}.json').exists()]:
        m=json.load(open(q,encoding='utf8')); C={}
        for c in m['cells']:
            d=re.sub(r'\D','',c[4].translate(FIX) if re.search(r'\d',c[4]) else c[4])
            if 3<=len(d)<=5: C.setdefault(c[0],[]).append(((c[1]+c[2])/2,d,c[5]))
        # lines of text are read too: single-column lists have no ruled columns
        for x,L in C.items(): out.append((sum(m['cols'][x][:2])/2,sorted(L)))
        W=[]
        for t in m['text']:
            for g in re.finditer(r'(?<!\d)(1[0-2]|[1-9])[ .:]?([0-5]\d)(?!\d)',t[4]): W.append(((t[1]+t[3])/2,g[1]+g[2],t[5]))
        out.append((None,sorted(W)))
    return out
def against(n,P):
    """times of the transcript that the software read otherwise, or not at all"""
    seen_={f"{c['h']}{c['m']:02}" for t in P['tables'] if not t['across'] for _,_,C in columns(t) for _,c in C if c and 'h' in c}; S=scanned(n); diff=[]; same=total=0; loose={d for x,L in S if x is None for _,d,_ in L}; S=[(x,L) for x,L in S if x is not None]
    G=[[(''.join(d)) for _,d,_ in L] for _,L in S]; loose|={d for g in G for d in g}      # what stands anywhere on the page: the software often puts a figure into the wrong column
    hit=lambda a,b: a==b or (len(b)>len(a) and b.endswith(a))
    for t in P['tables']:
        if t['across']: cols=[]
        else: cols=columns(t)
        for h,side,C in cols:
            A=[(r,c,f"{c['h']}{c['m']:02}") for r,c in C if c and 'h' in c]
            if not A: continue
            a=[x[2] for x in A]; total+=len(a); best=[]
            for (x,L),g in zip(S,G):
                if len(set(a)&set(g))<max(1,len(a)*.25) : continue
                sm=SequenceMatcher(None,a,[next((k for k in a if hit(k,d)),d) for d in g],False); k=sum(b.size for b in sm.get_matching_blocks()); best.append((k,x,L,sm))
            if not best:
                miss=[x for x in A if x[2] not in loose]; same+=len(A)-len(miss)
                if miss and len(miss)<len(A): diff+=[(r['line'],h,r['name'],show(c),None) for r,c,d in miss]
                elif miss: diff.append((A[0][0]['line'],h,A[0][0]['name'],f'whole column of {len(A)}',None))
                continue
            k,x,L,sm=max(best,key=lambda b:b[0]); same+=k
            for op,i,j,u,v in sm.get_opcodes():
                if op=='equal': continue
                got=[d for _,d,_ in L[u:v]]
                for z in range(i,j):
                    r,c,d=A[z]
                    if op=='replace' and z-i<len(got) and d not in loose: diff.append((r['line'],h,r['name'],show(c),got[z-i] if j-i==v-u else ' '.join(got)))
                    elif d in loose: same+=1
                    else: diff.append((r['line'],h,r['name'],show(c),None))
                if op=='insert':
                    for y,d,q in L[u:v]:
                        if q>.9 and d not in seen_ and re.fullmatch(r'(1[0-2]|[1-9])[0-5]\d',d): diff.append((A[min(i,len(A)-1)][0]['line'],h,f'near {A[min(i,len(A)-1)][0]["name"]}','nothing',f'{d} at y={y:.0f}, x={x:.0f}'))
    seen={f"{c['h']}{c['m']:02}" for t in P['tables'] if not t['across'] for _,_,C in columns(t) for _,c in C if c and 'h' in c}|{f"{c['h']}{c['m']:02}" for t in P['tables'] if t['across'] for r in t['rows'] for c in [cell(x.replace(' ','')) for x in r.get('cells',[])] if c and 'h' in c}
    lost=[(x,L,[z for z in L if z[1] not in seen and z[2]>.85 and re.fullmatch(r'(1[0-2]|[1-9])[0-5]\d',z[1])]) for x,L in S]
    lost=[(x,len(z),len(L),z[0][0],z[-1][0]) for x,L,z in lost if len(z)>=3 and len(z)>.5*len(L)]
    return total,same,diff,lost

def check(n):
    p=T/f'{n}.txt'
    if not p.exists(): return print(n,'has no transcript')
    P=load(p); E=alone(P); total,same,diff,lost=against(n,P)
    print(f"{n}: {len(P['tables'])} tables, {total} times, {same} confirmed by the software reading, {len(diff)} to look at, {len(E)} faults")
    for e in E[:60]: print('  ',e)
    if len(E)>60: print(f'   … {len(E)-60} more')
    for l,h,s,a,b in diff[:80]: print(f"   line {l}: column {h}, {s}: transcript {a}, software {b or 'nothing'}")
    if len(diff)>80: print(f'   … {len(diff)-80} more')
    for x,k,m,a,b in lost: print(f'   a column at x={x:.0f}, y={a:.0f} to {b:.0f} with {m} figures seems to be missing ({k} of its times are nowhere in the transcript)')

def pages(): return sorted(p.stem for p in (R/'work/pages').glob('*.jpeg') if re.fullmatch(r'(bus|rail)_\d{4}',p.stem))
def status():
    D={p.stem for p in T.glob('*.txt')}; bad=times=signs=notes=tabs=equip=0
    for n in sorted(D):
        P=load(T/f'{n}.txt'); bad+=len(P['errors']); tabs+=len(P['tables']); signs+=len(P['signs'])+sum(len(t['signs']) for t in P['tables']); notes+=len(P['notes'])+sum(len(t['notes'])+len(t['names'])+len(t['kinds']) for t in P['tables']); equip+=sum(len(e['rows']) for e in P['equipment'])
        times+=sum(1 for t in P['tables'] if not t['across'] for _,_,C in columns(t) for _,c in C if c and 'h' in c)
    N=pages(); print(f'{len(D)} of {len(N)} pages; {tabs} tables, {times} times, {signs} signs, {notes} notes and names, {equip} lines of equipment; {bad} lines not understood')
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    if sys.argv[1:2]==['status']: status()
    elif sys.argv[1:2]==['check'] and sys.argv[2:]: [check(n) for n in sys.argv[2:]]
    else: sys.exit(__doc__)

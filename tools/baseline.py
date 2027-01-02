"""The guides as data: transcripts/pages/NAME.txt -> baseline/pages/NAME.json (what is in it: baseline/README.md).

    python tools/baseline.py                 every page that has a transcript
    python tools/baseline.py rail_0203 ...   these
Only the form changes here. Nothing is interpreted, corrected or left out: each page is written back from its JSON and must give the transcript again, line for line. Trips, days and places are found later, from
these files alone (never from the scans): so what is not in here does not exist for the site."""
import json,os,re,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(os.environ.get('TRANSCRIPTS') or R/'transcripts/pages'); OUT=Path(os.environ.get('BASELINE') or R/'baseline/pages'); SCHEMA=1
TIME=re.compile(r'^(?P<sign>.*?)(?P<h>1[0-2]|0?[1-9])(?P<m>[0-5]\d)(?P<p>p?)(?P<after>[^\d\s?]*)(?P<q>\??)$')
WORD=re.compile(r'^[A-Za-z][A-Za-z_.,&\'’/-]{2,}.*$'); MARKS={'AM','PM','Noon','Night','Midnight','A.M.','P.M.','NOON','NIGHT'}
HEAD={'format','page','printed','kind','company','text'}; TABLE={'from','at','date','clock','company','reads','cols','days','text','kind'}
BLOCKS={'signs','table','train','note','equipment','fares','index','skipped'}
norm=lambda s:re.sub(r'\s+',' ',s).strip()

def split(s,known):
    """'*f' -> ['*','f']: the signs in front of a time, the longest that the page explains first"""
    out=[]
    while s:
        k=next((k for k in known if s.startswith(k)),None) or (m[0] if (m:=re.match(r'\{[^}]*\}',s)) else s[0]); out.append(k); s=s[len(k):]
    return out
def cell(raw,known,fmt):
    """one cell -> its token; 'raw' is always what the transcript has"""
    c=dict(raw=raw)
    if raw=='-' and fmt<2: return c|dict(t='nothing')      # the first transcripts did not tell dots from dashes
    if raw in('-','–','—'): return c|dict(t='dash')
    if raw in('.','..','...',''): return c|dict(t='dots')
    if raw=='?': return c|dict(t='illegible')
    if '/' in raw and all(TIME.match(x) or x in('-','.') for x in raw.split('/')) and any(TIME.match(x) for x in raw.split('/')):      # k530/y536: the column is split in two there; 375/- : one half has dashes
        l=[cell(x,known,fmt) for x in raw.split('/')]; first=next(x for x in l if x['t']=='time'); b=[x for x in l if x is not first and x['t']=='time']; return first|c|dict(split=[x['t'] for x in l],**({'also':b} if b else {}))
    if raw not in known and (m:=re.match(r'^((?:[^\w\s\-.{}\[\]]|[\u0370-\u03ff])+|[A-Za-z]{1,2})([-.])$',raw)) and all(z in known for z in split(m[1],known)): return c|dict(t='sign',signs=split(m[1],known),over='dash' if m[2]=='-' else 'dots')      # a sign with dashes: said of the train that passes
    b=re.sub(r'^[^A-Za-z0-9\[{]+(?=[A-Z])','',raw)      # *AM, ♯AM: a sign of the days above the marks
    if b in MARKS: return c|dict(t='half',half=b.replace('.','').lower(),**({'signs':split(raw[:-len(b)],known)} if b!=raw else {}))
    if m:=re.match(r'^(.*?)\[(.+)\]\??$',raw): return c|dict(t='head',text=m[2],**({'signs':split(m[1],known)} if m[1] else {}))
    raw_=raw; beside=re.findall(r'\{=?([^}]*)\}$',raw) if re.search(r'\d',raw) else []; raw=re.sub(r'(?<=.)\{[^}]*\}$','',raw) if beside else raw      # 1205{PM}: printed beside the figure
    if beside: c['beside']=beside[0]
    m=TIME.match(raw)
    if m: 
        s=split(m['sign'],known)+split(m['after'],known); h=int(m['h']); return c|dict(t='time',h=h,m=int(m['m']),pm=m['p']=='p',min=(h%12+12*(m['p']=='p'))*60+int(m['m']),**({'signs':s} if s else {}),**({'sure':False} if m['q'] else {}))
    if re.fullmatch(r'[↓↑→←|]+',raw): return c|dict(t='arrow')
    if raw not in known and (WORD.match(raw) or re.search(r'\d',raw) or ' ' in raw): return c|dict(t='text',text=raw.replace('_',' '),**({'doubt':'looks like a time'} if re.fullmatch(r'\D{0,3}\d{3,4}\D{0,2}',raw) else {}))
    return c|dict(t='sign',signs=split(raw.rstrip('?'),known),**({'sure':False} if raw.endswith('?') else {}))
def stop(s):
    s=re.sub(r'^(?:\.(\d+)|(\d+)\.|\.{2,}|[↓↑])\s+(?=(?:lve?|arr?)\b)',lambda m:(m[1] or m[2] or '')+(' ' if m[1] or m[2] else ''),s,flags=re.I)      # '.0 lv Denver', '1024. Lv. Cheyenne'
    s=re.sub(r'^(Lv|Ar)(▲)\s*(.*)$',r'\1 \3 {\2}',s)      # 'Ar▲Akron, Ohio'
    # 'Houston arr. (Grand Central Sta.)', 'Canton lv {▲} A': what stands behind the sign belongs to the town. Not 'Fayetteville, Ar. (CCo)'
    if z:=re.match(r'^(.*?[a-z.)}]),?:? (lve?|arr?)\.? ((?:\{[^}]*\}|\([^)]*\)|[A-Z★◊‡](?= |$)|[EW]S|[A-Z][\w.]+| )+)$',s,re.I) if not re.search(r', Ar\. \(',s) else None:
        rest=z[3]; marks=''.join(' '+b for b in re.findall(r'\{[^}]*\}',rest)+[f'{{{x}}}' for x in re.findall(r'(?<![^ ])[A-Z★◊‡](?![^ ])',re.sub(r'\{[^}]*\}|\([^)]*\)','',rest))]); in_=' '.join(re.findall(r'\([^)]*\)',rest)); name_=' '.join(w for w in re.sub(r'\{[^}]*\}|\([^)]*\)','',rest).split() if len(w)>1)
        if len(re.sub(r'\{[^}]*\}','',z[1]).strip())>2 and not re.fullmatch(r'(?i)[\d. ]*(?:lve?|arr?)',z[1]): s=' '.join(x for x in (re.sub(r'\s*\{[^}]*\}','',z[1]),in_,f'({name_})' if name_ else '',z[2]) if x)+''.join(' '+b for b in re.findall(r'\{[^}]*\}',z[1]))+marks
    m=re.match(r'^(?:(?P<miles>\d+(?:\.\d+)?)\s+)?(?:(?P<at>lv|ar|arr|lve|Lv|Ar|Lve|Arr|LV|AR|LVE|ARR|leave|arrive|Leave|Arrive|due|arrives)\.?\]?\s+(?:(?P<miles_>\d+(?:\.\d+)?)\s+(?=[A-Z]))?)?(?P<name>.*?)(?P<braces>(?:\s*\{[^}]*\})*)$',s); o={}
    if z:=m['miles'] or m['miles_']: o['miles']=z      # 'arr 237.6 Sparta' too
    if m['at']: o['at']='ar' if m['at'].lower()[0] in 'ad' else 'lv'      # 'due Oak Bluffs due'
    o['name']=re.sub(r'^bay (?=City)','Bay ',m['name'].strip())
    if z:=re.match(r'^(.+?),? \[?(lv|ar|lve|arr|leave|arrive|(?-i:due))\.?$',o['name'],re.I): o['name']=z[1]; o['at_right']='ar' if z[2].lower()[0] in 'ad' else 'lv'      # 'arr. Trinidad lve.': the second is for the columns on the right
    for b in re.findall(r'\{([^}]*)\}',m['braces']):
        if b.startswith('='): o['means']=b[1:].strip()
        elif b=='ditto': o['ditto']=True
        elif g:=re.fullmatch(r'([a-z]+) (-?[\d.,]+)',b): o.setdefault('more',{})[g[1]]=g[2]
        else: o['marks']=o.get('marks',[])+b.split()
    return o

def read(text,name):
    """transcript -> (page, faults)"""
    P=dict(schema=SCHEMA,page=name,scan=f'work/pages/{name}.jpeg',book={'rail':'Official Guide of the Railways, April 1948','bus':'Official Motor Coach Guide, July 1948'}[name.split('_')[0]],head=[],signs=[],tables=[],notes=[],equipment=[],fares=[],skipped=[])
    bad=[]; here='head'; tab=None; last=None; fmt=1; L=[(i,norm(l)) for i,l in enumerate(text.splitlines(),1)]
    for n,l in L:      # the signs first: which letters are signs is known only when all are read
        if m:=re.match(r'^format:\s*(\d+)',l): fmt=int(m[1])
    P['format']=fmt; mine=lambda: sorted({s['sign'] for s in P['signs']+(tab['signs'] if tab else [])},key=len,reverse=True)
    def fits(l):      # as many cells as the table has columns on that side
        p=(' '+re.sub(r'\{[^}]*\}','',l)+' ').split(' | '); k=[sum(c['side']==d for c in tab['columns']) for d in('left','right')]; return bool(tab['columns']) and 1<len(p)<=3 and not re.search(r'[A-Za-z]{3}',p[0]+' '+(p[2] if len(p)>2 else '')) and len(p[0].split())==k[0] and (len(p[2].split()) if len(p)>2 else 0)==k[1]
    def sign(l,to):
        k,_,v=l.partition(' = '); m=re.match(r'^(\S+?)(?: \((.*)\))?$',k)
        to.append(dict(line=0,sign=m[1] if m else k,**({'looks':m[2]} if m and m[2] else {}),text=v)); return to[-1]
    for n,l in L:
        if not l: continue
        h=re.match(r'^\[([a-z]+)([^\]]*)\] ?(.*)$',l)
        if h and h[1] in BLOCKS:
            here=h[1]; q=h[2].strip(); rest=h[3]
            if here in('table','train'):
                how=next((w for w in('across','departures') if q.split()[-1:]==[w]),None); tab=last=dict(line=n,type=here,id=q[:-len(how)].strip() if how else q,layout=how or 'columns',title=rest,head=[],signs=[],columns=[],about=[],rows=[]); P['tables'].append(tab)
            elif here=='note': last=dict(line=n,text=[rest],table=len(P['tables'])-1); P['notes'].append(last)
            elif here in('equipment','fares','index'): last=dict(line=n,title=rest,rows=[],table=len(P['tables'])-1); P.setdefault(here,[]).append(last)
            elif here=='skipped': last=dict(line=n,text=[rest] if rest else []); P['skipped'].append(last)
            elif here=='signs': P.setdefault('signs_at',[]).append(n)
            if here!='signs' and h[2] and here not in('table','train'): bad.append((n,f'[{here}] takes no name'))
            continue
        if here in('note','signs') and tab and (fits(l) or re.match(r'^(---|==)',l)): here=tab['type']      # a note or the signs stood in the middle of the table, and here it goes on
        if here=='head':
            k,c,v=l.partition(':')
            if c and k in HEAD: P['head'].append(dict(line=n,key=k,text=v.strip()))
            else: bad.append((n,'not understood: '+l[:70]))
        elif here=='signs':
            if ' = ' in l: sign(l,P['signs'])['line']=n
            elif P['signs']: P['signs'][-1].setdefault('more',[]).append(l)
            else: bad.append((n,'not understood: '+l[:70]))
        elif here in('note','skipped'): last['text'].append(l)
        elif here in('equipment','fares','index'): last['rows'].append(dict(line=n,cells=[x.strip() for x in l.split('|')]))
        else: line(tab,n,l,bad,sign)
    for t in P['tables']:
        if not t['rows'] and t['columns'] and any(c['head']!='-' for c in t['columns']): bad.append((t['line'],'a table with columns and no rows: '+(t['title'] or t['id'])[:60]))
        tab=t; k=mine(); 
        for r in t['rows']:
            for c in r.get('cells',[]):
                if 't' not in c: c.update(cell(c['raw'],k,fmt))
        used={s for r in t['rows'] for c in r.get('cells',[]) for s in c.get('signs',[])}|{s for r in t['rows'] for s in r.get('stop',{}).get('marks',[])}; own={s['sign']:s['text'] for s in P['signs']}|{s['sign']:s['text'] for s in t['signs']}
        t['uses']={s:own.get(s) for s in sorted(used)}
        for s,v in t['uses'].items():
            if v is None and not s.startswith('{') and not re.search(r'[A-Za-z]{2}',s): bad.append((t['line'],f"sign {s} is used in [{t['type']} {t['id']}] and explained nowhere"))
        for r in t['rows']:
            for i,c in enumerate(r.get('cells',[])):
                if c.get('doubt') and t['layout']!='across': bad.append((r['line'],f"no time: {c['raw']}"))
    return P,bad

def line(tab,n,l,bad,sign):
    if re.match(r'^(note|name|kind) = ',l): bad.append((n,'no column named; what is said of the whole table is a line "text: ..."'))
    m=re.match(r'^(note|name|kind) (\S+(?:, ?\S+)*?)( rows .*?)? = (.*)$',l); k,c,v=l.partition(':')
    if m: tab['about'].append(dict(line=n,what=m[1],columns=re.split(r', ?',m[2]),**({'rows':m[3].strip()[5:]} if m[3] else {}),text=m[4]))
    elif c and k in TABLE and '|' not in k:
        v=v.strip()
        if k=='cols':
            if tab['layout']=='across': tab['columns']=[dict(head=x.strip(),side='left') for x in v.split('|')]
            else: a,_,b=v.partition('|'); tab['columns']=[dict(head=x,side=s) for s,y in(('left',a),('right',b)) for x in y.split()]; tab['sides']=2 if _ else 1
            tab['cols_line']=n
        elif k=='days':
            a,_,b=v.partition('|'); d=a.split()+b.split()
            if len(d)!=len(tab['columns']) or tab['layout']=='across': tab['head'].append(dict(line=n,key='days',text=v)); len(d)>1 and bad.append((n,f"{len(d)} days, {len(tab['columns'])} columns"))
            else:
                for x,y in zip(tab['columns'],d): x['days']=y
                tab['days_line']=n; tab['days_bar']=int(bool(_))
        else: tab['head'].append(dict(line=n,key=k,text=v))
    elif re.match(r'^-{3,}$',l): tab['rows'].append(dict(line=n,type='rule'))
    elif l.startswith('== '): tab['rows'].append(dict(line=n,type='block',text=l[3:]))
    elif l.startswith('= '): tab['rows'].append(dict(line=n,type='text',text=l[2:]))
    elif l.startswith('<<'): tab['rows'].append(dict(line=n,type='open',text=l[2:].strip()))
    elif l.startswith('>>'): tab['rows'].append(dict(line=n,type='close',**({'text':l[2:].strip()} if l[2:].strip() else {})))
    elif '|' in l: row(tab,n,l,bad)
    elif ' = ' in l and len(l.split(' = ')[0].split(' (')[0])<=12: sign(l,tab['signs'])['line']=n
    else: bad.append((n,'not understood: '+l[:70]))
def row(tab,n,l,bad):
    x=[y.strip() for y in l.split('|')]; C=tab['columns']
    if tab['layout']=='across':
        if C and len(x)!=len(C): bad.append((n,f'{len(x)} cells, {len(C)} heads: {l[:70]}'))
        tab['rows'].append(dict(line=n,type='trip',cells=[dict(raw=y) for y in x])); return
    if len(x)>3: bad.append((n,'more than two bars: '+l[:70])); return
    left,mid,right=x if len(x)==3 else (x[0],x[1],None); o=dict(line=n,type='stop')
    if mid.startswith('^'): o['type']='marks'; mid=mid[1:].strip(); o['text']=mid
    else: o['stop']=stop(mid)
    o['middle']=mid; cells=[]; o['bars']=len(x)-1
    for side,s in(('left',left),('right',right)):
        h=[i for i,c in enumerate(C) if c['side']==side]; s=(s or '').split()
        if s==['~']: o['blank']=o.get('blank',[])+[side]; s=['.']*len(h)
        elif not s and h: s=['.']*len(h); o['blank_']=o.get('blank_',[])+[side]
        if C and len(s)!=len(h): bad.append((n,f'{len(s)} cells on the {side}, {len(h)} columns: {l[:80]}'))
        cells+=[dict(c=h[i] if i<len(h) else len(C)+i,raw=y,**({} if C else {'side':side})) for i,y in enumerate(s)]
    o['cells']=cells; tab['rows'].append(o)

def write(P):
    """page -> the lines of its transcript: {line number: text}"""
    O={}
    def put(n,s): O[n]=norm(s)
    def signs(S):
        for s in S:
            put(s['line'],s['sign']+(f" ({s['looks']})" if 'looks' in s else '')+' = '+s['text'])
            for i,m in enumerate(s.get('more',[]),1): more.append(m)
    more=[]
    for h in P['head']: put(h['line'],f"{h['key']}: {h['text']}")
    for n in P.get('signs_at',[]): put(n,'[signs]')
    signs(P['signs'])
    for k in('notes','skipped'):
        for x in P[k]:
            t=x['text']; put(x['line'],f"[{k.rstrip('s') if k=='notes' else k}] "+(t[0] if t else '')); more+=t[1:]
    for k in('equipment','fares','index'):
        for x in P.get(k,[]):
            put(x['line'],f"[{k}] {x['title']}")
            for r in x['rows']: put(r['line'],' | '.join(r['cells']))
    for t in P['tables']:
        put(t['line'],f"[{t['type']}{' '+t['id'] if t['id'] else ''}{' '+t['layout'] if t['layout']!='columns' else ''}] {t['title']}"); signs(t['signs']); C=t['columns']; side=lambda s,f:' '.join(f(c) for c in C if c['side']==s)
        for h in t['head']: put(h['line'],f"{h['key']}: {h['text']}")
        if 'cols_line' in t: put(t['cols_line'],'cols: '+(' | '.join(c['head'] for c in C) if t['layout']=='across' else side('left',lambda c:c['head'])+(' | '+side('right',lambda c:c['head']) if t['sides']==2 else '')))
        if 'days_line' in t: put(t['days_line'],'days: '+side('left',lambda c:c['days'])+(' | '+side('right',lambda c:c['days']) if t.get('days_bar',1) else ''))
        for a in t['about']: put(a['line'],f"{a['what']} {','.join(a['columns'])}{' rows '+a['rows'] if 'rows' in a else ''} = {a['text']}")
        for r in t['rows']:
            y=r['type']
            if y=='rule': s='---'
            elif y in('block','text','open','close'): s={'block':'== ','text':'= ','open':'<< ','close':'>> '}[y]+r.get('text','')
            elif y=='trip': s=' | '.join(c['raw'] for c in r['cells'])
            else:
                half=lambda s:'~' if s in r.get('blank',[]) else '' if s in r.get('blank_',[]) else ' '.join(c['raw'] for c in r['cells'] if (C[c['c']]['side'] if c['c']<len(C) else c.get('side'))==s)
                s=half('left')+' | '+('^ ' if y=='marks' else '')+r['middle']+(' | '+half('right') if r['bars']==2 else '')
            put(r['line'],s)
    return O,more
def same(a): return re.sub(r'\s*\|\s*','|',re.sub(r'(?<=\S),\s+(?=\S+ (?:rows .*)?= )',',',re.sub(r'^-{3,}$','---',norm(a)))) 
def lost(P,text):
    """the lines of the transcript that do not come back out of the page"""
    O,more=write(P); L={n:l for n,l in enumerate(text.splitlines(),1) if l.strip()}; more=[same(m) for m in more]; out=[]
    for n,l in L.items():
        if n in O:
            if same(O[n])!=same(l): out.append((n,f'comes back as "{O[n][:80]}": {norm(l)[:80]}'))
        elif same(l) in more: more.remove(same(l))
        else: out.append((n,'is lost: '+norm(l)[:80]))
    return out
def one(name):
    text=(T/f'{name}.txt').read_text(encoding='utf8'); P,bad=read(text,name); known={n for n,_ in bad}; gone=[g for g in lost(P,text) if g[0] not in known]
    OUT.mkdir(parents=True,exist_ok=True); rows=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
    (OUT/f'{name}.json').write_text(rows(P).replace('{"line":','\n{"line":')+'\n',encoding='utf8')      # one thing per line: to be read, searched and compared
    return name,P['format'],[f'line {n}: {t}' for n,t in sorted(bad)],[f'line {n} {t}' for n,t in gone],sum(1 for t in P['tables'] for r in t['rows'] for c in r.get('cells',[]) if c['t']=='time'),sum(len(r.get('cells',[])) for t in P['tables'] for r in t['rows'])
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); N=sys.argv[1:] or sorted(p.stem for p in T.glob('*.txt'))
    with ProcessPoolExecutor(min(6,len(N))) if len(N)>20 else __import__('contextlib').nullcontext() as ex:
        Q=list(ex.map(one,N,chunksize=8) if ex else map(one,N))
    astray=0
    for n,f,b,g,k,c in Q:
        if b or g or len(N)<20: print(f'{n}: {k} times in {c} cells'+(', nothing lost' if not g else f', {len(g)} LINES LOST')+(f', {len(b)} not understood' if b else '')+('' if f>=2 else ' (format 1: dots and dashes not told apart)'))
        for x in (g+b)[:40]: print('  ',x)
        if len(N)<20 and f>=2:      # does every time get into a trip? Where one does not, a column has no head, or 'cols:' and the rows are not of one form
            sys.path.insert(0,str(Path(__file__).resolve().parent)); import parse; l=parse.page(n)[1]
            if l: astray+=1; print(f'   {sum(l.values())} TIMES GET INTO NO TRIP (lines '+', '.join(map(str,sorted({z[1] for z in l})[:12]))+'): see whether "cols:" has as many heads as the rows have times, with | where the stations stand')
    print(f'{len(Q)} pages, {sum(q[4] for q in Q)} times in {sum(q[5] for q in Q)} cells; {sum(len(q[3]) for q in Q)} lines lost, {sum(len(q[2]) for q in Q)} not understood; {sum(q[1]<2 for q in Q)} pages still in format 1')
    sys.exit(any(q[3] for q in Q) or bool(astray))

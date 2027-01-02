"""Trips from the tokens: baseline/pages/NAME.json -> data/parsed/NAME.json, in the form that publish.py and the later steps know (that of data/pages).

    python tools/parse.py [NAME ...]
Rules only. No page has a line of its own here and no figure is changed: what is wrong in the result is wrong in the transcript (correct it there) or in a rule (here, or in meaning.py for words).
A printed column is not always one train. It is cut where the print says so, and nothing of it is thrown away:
  - another number stands in the middle of it                                -> another train
  - rows held by a brace "Motor Coach", signs that mean a bus, "(Bus)"       -> a bus of its own, 'meets' the train of the column
  - the ferry                                                                -> stays with the train, by=ferry
  - "change at ...", a stretch whose clock does not go on from the last one  -> a connecting train of its own, 'meets'
  - dots between two stretches                                               -> two segments of one train
Every trip says where it stands ('at': table, columns, lines of the transcript), and every time of a page has to be in exactly one trip."""
import json,os,re,sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import clocks,misprint; from meaning import meaning,train,firm as firm_of,days as days_in,SHORT,STAR
R=Path(__file__).resolve().parent.parent; IN=Path(os.environ.get('BASELINE') or R/'baseline/pages'); OUT=Path(os.environ.get('PARSED') or R/'data/parsed')
MON={m:i+1 for i,m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}; CLOCK=re.compile(r'(?i)\b(eastern|central|mountain|pacific|atlantic)\b\.?\s*(standard|daylight)?'); BUSROW=re.compile(r'(?i)[({](?:\+ ditto )?(?:motor )?(?:[A-Z]\. ?[A-Z]\. ?[A-Z]\. )?(?:bus|coach|motor coach|via bus|by bus)\.?(?: only| connection| service|,? \{?ditto\}?)?[)};]|\(by bus from ')      # 'Laurel (Fort Meade Bus)' is a station of the train
ROAD=re.compile(r'(?i)\bR\. ?R\b|\bR(?:ail)?wa?ys?\b|\bRy\b|\bRail(?:road|way)\b|\bLines?\b|\b[A-Z]\. ?(?:& ?)?[A-Z]\. ?&? ?[A-Z]\.')
KIND={'local freight':'local freight','loc. fht':'local freight','mixed':'mixed','motor car':'motor','motor train':'motor','motor':'motor','rail car':'motor','freight':'freight','mix':'mixed','mixed train':'mixed'}
OVER=re.compile(r'\(([^()]*(?:\bS\. ?S\.|\bSteamships?\b|\bAirways\b|\bAir ?lines\b)[^()]*)\)',re.I)      # 'Miami (P. & O. S.S. Co.)', 'Havana (Pan-Am. Airways)'; the Seaboard Air Line is a railroad
SEA={'p&oss':'Peninsular & Occidental Steamship Co.','cpss':'Canadian Pacific Steamships','panamairways':'Pan American World Airways'}
def over_sea(rows):
    """{line: (ship|air, company)}: the lines of a train's column that say when a ship or a plane goes on from it. 'lve Miami (P. & O. S.S. Co.) | arr Havana': the arrival below that names no company is of the same ship"""
    out={}; prev=None
    for r in rows:
        if r['type']!='stop': prev=None; continue
        n=r['stop']['name']; m=OVER.search(n)
        if m: w=('air' if re.search('(?i)air',m[1]) else 'ship',SEA.get(re.sub(r'[^a-z&]|co\.?$','',m[1].lower()).removesuffix('co'),m[1])); out[r['line']]=w
        elif prev and prev[1].get('at')=='lv' and r['stop'].get('at')=='ar' and '(' not in n: out[r['line']]=w=prev[0]
        else: w=None
        prev=(w,r['stop']) if w else None
    return out
ROADS=re.compile(r'\(((?!.*(?:Sta\b|St\.|Station|Depot|Term|time|Bus))(?=.*(?:[A-Z]\. ?(?:&|of|[A-Z])|Penna|Pac\.|R\. ?R|Ry))[^()]+)\)(?!.*\([^()]*[A-Z]\.)')
def feeders(rows):
    """blocks of other railroads one under the other, all to the same town or all from it: 'New York (N.Y.C.) 7:30, St. Louis (N.Y.C.) 3:55 | Washington (B.&O.) 8:20, St. Louis (B.&O.) 3:30 | New York (P.R.R.) ...', and then the train itself from St. Louis. Each is a train of its own that brings or takes the cars -> line: (which block, whose)"""
    blocks=[[]]; of={}
    for r in rows:
        if r['type'] in('rule','block','close','open'): blocks.append([])
        elif r['type']=='stop': blocks[-1].append(r)
    road=lambda r:(m[1] if (m:=ROADS.search(r['stop']['name'])) and not clocks.of(f'({m[1]})') else None); town=lambda r:plain_town(r['stop']['name'])
    B=[(b,road(b[0])) if len(b)>1 and all(map(road,b)) else (b,None) for b in blocks if b]
    for end in(-1,0):      # the train itself, below or above them, has no company behind its towns: in a condensed table where all have one the blocks may be the train
        i=0
        while i<len(B):
            j=i
            while j+1<len(B) and B[j][1] and B[j+1][1] and B[j][1]!=B[j+1][1] and town(B[i][0][end])==town(B[j+1][0][end]): j+=1
            k=j+1 if end else i-1
            if j>i and 0<=k<len(B) and not any(map(road,B[k][0])) and town(B[k][0][0 if end else -1])==town(B[i][0][end]): of|={r['line']:(n,B[n][1]) for n in range(i,j+1) for r in B[n][0]}
            i=j+1
    # 'Princeton Junc. 6:13, Princeton 6:19, Princeton 5:59, Princeton Junc. 6:05' between two lines, and the train from Princeton Jn. 6:11 to Trenton 6:22: the shuttle to the town beside its junction
    short=lambda r:re.sub(r'(junction|junct?|jn|jc|jct)$','',town(r)); at_jn=lambda r:short(r)!=town(r)
    for n in range(1,len(B)-1):
        b=B[n][0]; own={short(r) for r in b}
        if len(own)==1 and not B[n][1] and sum(not at_jn(r) for r in b)>1 and at_jn(B[n-1][0][-1] if short(B[n-1][0][-1]) in own else B[n+1][0][0]) and {short(B[n-1][0][-1]),short(B[n+1][0][0])}&own: of|={r['line']:(n,None,next(o['line'] for o in (B[n-1][0][-1],B[n+1][0][0]) if short(o) in own)) for r in b if r['line'] not in of}
    return of
TRAIN=re.compile(r'(?i)\bby connecting train')
def aside_rows(L,info,means=lambda s:{}):
    """a town by itself between two lines, off the way of the train: Excelsior Springs 6:45 | St. Joseph 10:15 | Kansas City 7:50. The train runs on from the row above it to the row below it, and the time between does not fit there: it is a connection. A town that stands in the column twice is where a branch begins (Navajas 4:30 | Cardenas 6:00 | Navajas 4:38 | Jaguey 6:00)"""
    def out_of(signed,halves):
        T=[(r['line'],info[r['line']]['stretch'],x['min'],r['stop']['name'],bool(x.get('split'))) for r,x in L if x and x['t']=='time' and r['type']=='stop' and not(x.get('split') and (not halves or 'dots' in x['split'])) and (signed or not any(m.get('change') or m.get('connection') for m in map(means,x.get('signs',[]))))]; out={}
        a=T[0] if T else None
        for b,c in zip(T[1:],T[2:]):
            if a[1]!=b[1]!=c[1] and not any(plain_town(z[3])==plain_town(b[3]) for z in T if z is not b and not z[4]) and 0<(c[2]-a[2])%1440<=180 and (b[2]-a[2])%1440>(c[2]-a[2])%1440: out[b[0]]=(c[2]-a[2])%1440
            else: a=b
        return out
    every,own=({**out_of(k,True),**out_of(k,False)} for k in(True,False))      # a time whose sign says 'change at Elizabethport' is none of the train's own, and says nothing of the stops beside it
    return {l for l,gap in own.items() if l in every or gap>20}      # within a few minutes of New York it may as well be the other time that is not the train's: New York 9:40 | Jersey City 9:53 | Newark 9:51
def date(s):
    if m:=re.search(r'(19\d\d)-(\d\d)(?:-(\d\d))?',s): return m[0]
    if m:=re.search(r'(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*(\d{1,2})?\s*,?\s*(19[34]\d)',s): return f'{m[3]}-{MON[m[1].lower()]:02}'+(f'-{int(m[2]):02}' if m[2] else '')
    if m:=re.search(r'\b(\d{1,2})-(\d{1,2})-(4\d)\b',s): return f'19{m[3]}-{int(m[1]):02}-{int(m[2]):02}'
def busrow(r): return BUSROW.search(r['stop']['name']) or BUSROW.search(r.get('middle') or '')      # 'Rockefeller Center Term. {Motor Coach}': what stands in braces behind the name is kept with the signs of the stop
def clock(s): return (m[1].title()+(' '+m[2].title() if m[2] else '')) if (m:=CLOCK.search(s or '')) else None
ZLINE=re.compile(r'(?i)\b(east|cent|mount|pac|atl)[a-z]*\b\.?\W*((?:stand|std|day)\w*\.?\W*(?:sav\w*\.?\W*)?)?time\b')
def zone_line(s): return next(iter([dict(e='Eastern',c='Central',m='Mountain',p='Pacific',a='Atlantic')[m[1][0].lower()]+(' Daylight' if re.match('(?i)day',m[2] or '') else '') for m in ZLINE.finditer(s or '') if not re.search('[—–-]',s[:m.start()][-3:])][::-1]),None)      # '(Mountain time.)', but not '(Central Station.)' or '(Central Vermont.)'; '(Eastern time.) (Central time.)' on one line: the last one is that of the rows below
def zone_after(zone,r,before):
    """the zone below a stop that names its own: 'North Platte (C. T.)' and under it 'North Platte (M. T.)' turn the clock for what follows, against the line '(Central time.)' far above; a town that says it once may stand alone with it, and then nothing is known ('?')"""
    k=clocks.of(r['stop']['name']); w=k and not k[1] and next((n for n in('Eastern','Central','Mountain','Pacific','Atlantic') if clocks.ZONES[n[0].lower()]==k[0]),None)
    if not k or w and w==zone: return zone
    return w if w and before and before[0]==plain_town(r['stop']['name']) and before[1] and before[1]!=k else '?'
def group(text,P,t):
    """what a brace or a line between the rows says of the rows in it"""
    m=meaning(text); by=m.get('by')
    for s in re.findall(r'(?i)note\W*([^\w\s])|^([^\w\s])$',text) if not by else ():      # "See Note ◆": what the note with that sign says
        z=s[0] or s[1]; m=next((m for x in [t['uses'].get(z) or '',*(x['text'] for x in P['signs']+t['signs'] if x['sign']==z),*(' '.join(n['text']) for Q in (P,*beside(P,(t['uses'].get(z) or '')+text+' '.join(x['text'] for x in P['signs']+t['signs'] if x['sign']==z)+' '.join(' '.join(n['text']) for n in P['notes'] if z in n['text'][0][:12]))) for n in Q['notes'] if re.match(rf'(?i)\W*(?:note\W*)?{re.escape(z)}',n['text'][0]))] if (m:=meaning(re.sub(r'(?i)^note\W*','',x))).get('by')),{}); by=m.get('by')
    return by,(m.get('firm') or re.sub(r'(?i)^via ','',text)) if by else None
CORNER=re.compile(r"(?i)^(?:([A-Z][a-z]+(?: [A-Z][a-z]+)?), )?(?:\S+ ave(?:nue)?\b\.? ?(?:at|and|&) ?(?:w\S*|e\S*)? ?\d+\w* st(?:reet)?\b|[\w ]+ center term|[\w ]+ st\.? ferry\b)")      # '8th Ave.& W. 41st St.', 'New York, Rockefeller Center Terminal', 'Chambers St. Ferry': a place in a town, not a town
DEPOT=re.compile(r"(?i)^\W*(?=.*\b(?:dep\w{0,2}|dpt|term|terminal|sta|station|house)\b)(?:(?:grey(?:hound)?|gray|trlwy\W?s|trailways|nat\W?l|natl|national|union|un|bus|central|cent|penna?|pennsylvania|cap|capitol|railroad|r\.? ?r|m\. ?c|post|public|serv?(?:ice)?|campus)\b[\s.']*)*(?:dep\w{0,2}|dpt|term|terminal|sta|station|house)\b\.?\W*(?:\W\d+ .*)?$")
CITY_LINE=re.compile(r"^\W*([A-Z][A-Za-z.' ]{2,}?), ?((?:[A-Z]\. ?){2,}|[A-Z][A-Za-z ]{1,12}\.?)\W*(?:\(?\d*\)?)\W*$")
HOUSED=[]
def depots(rows,page=''):
    """'Hammond, Ind.' on a line without times and below it 'Grey. Depot' and 'Trlwy's Depot': each is a station in that town, 'Hammond, Ind. (Grey. Depot)', not one in the town of the next row."""
    now=None; out=[]
    for r in rows:
        if r['type'] in('text','block'): m=CITY_LINE.match(re.sub(r'\{[^}]*\}','',r['text'] or '')); now=f'{m[1].strip()}, {m[2].strip()}' if m else None
        elif r['type']=='stop':
            n=re.sub(r'\{[^}]*\}','',r['stop']['name']).strip()
            if DEPOT.match(n) and now: HOUSED.append((page,now,n)); r=dict(r,stop=dict(r['stop'],name=f"{now} ({re.sub(r' *[(]([^()]*)[)]',r', \1',n).strip(' ()')})"))
            elif not DEPOT.match(n): now=None
        elif r['type']!='marks': now=None
        out.append(r)
    return out
STREET_STA=re.compile(r'(?i)^(?:[A-Z][a-z]+|\d+\w*) (?:street|st\.?) sta(?:tion|\.)?(?= *(?:\(|$))')
def cities(rows):
    """the town whose stations these rows are: 'NEW YORK' heads the hotels and stations of Route 1 to Route 5. Within a brace it holds for all of it, wherever it stands; elsewhere for what follows, up to the next line across"""
    name=lambda s:(m[0].strip(' .').title() if (m:=re.match(r'(?:[A-Z][A-Za-z]+[. ]*){1,3}$',re.sub(r'(?i)\{[^}]*\}|\([^)]*\)|\broute \d+|^\W*(?:lve?|arr?)\b\.?|\b(?:lve?|arr?|arrive|leave)\b\W*$','',s).strip(' .').replace('  ',' '))) and not re.search(r'(?i)\b(arrive|leave|via|service|only|daily|line|branch|time|route|division|rail|bus)\b',s.replace('rail-auto','')) or m and 'oute' in s else None)
    o={}; brace=[]; now=None; soft=False; last=None
    def over(t):      # 'LVE.] (East. time.) [ARR. + Pittsburgh', and under it '(P. & L. E. Station)', '(B. & O. Station)'
        w=re.sub(r'\{[^}]*\}|\([^)]*\)|(?i:\b(?:leave|arrive|lve?|arr?)\b)|[^A-Za-z .]',' ',t).strip(' .'); return re.sub(r'\s+',' ',w) if re.fullmatch(r'[A-Z][a-z]+\.?(?:\s+[A-Z][a-z]+){0,2}',w) else None
    for k,r in enumerate(rows):
        if r['type'] in('marks','text') and not brace and (b:=next((x['stop']['name'] for x in rows[k+1:k+3] if x['type']=='stop'),'')) and re.fullmatch(r'\W*\([^()]*\)\W*',re.sub(r'\{[^}]*\}','',b)) and over(r.get('text') or '') and not name(r['text']): now=over(r['text']); soft=True; continue
        if soft and not(r['type']=='stop' and re.match(r'\W*\(',re.sub(r'\{[^}]*\}','',r['stop']['name']))): soft=False; now=None      # only for the stations in brackets right below it
        if r['type']=='stop':
            w=re.sub(r'\{[^}]*\}','',r['stop']['name']).strip(); m=re.match(r'([A-Z][a-z]+(?: [A-Z][a-z]+)?) \([^()]*(?:\b(?:ferry|sta|station|term|terminal)\b)[^()]*\)',w,re.I)
            if (h:=re.fullmatch(r'([A-Z][A-Za-z. ]+?) ?[-–—]+',w)) and not any(x['t']=='time' for x in r.get('cells',[])): last=h[1]
            elif (c:=CORNER.match(w)): last=c[1] or last
            elif last and STREET_STA.match(w): pass      # 'Richmond-- LEAVE', and under it Main St. Sta. and Broad Street Station
            else: last=m[1] if m else None      # 'New York (Chambers St. Ferry)', and under it the corners where the coach stops
        elif r['type'] in('block','text') and (h:=name(re.sub(r'[—–-]+',' ',r['text']))): last=h
        if r['type']=='open': brace.append([None,[]])
        elif r['type']=='close' and brace:
            n,l=brace.pop(); o.update({x:n for x in l if n})
        elif r['type']=='rule' and not brace: now=None
        elif r['type'] in('block','text'):
            n=name(r['text'])
            if brace: brace[-1][0]=brace[-1][0] or n
            elif n or r['type']=='block': now=n
        elif r['type']=='stop': o[r['line']]=now or (last if (z:=re.sub(r'\{[^}]*\}','',r['stop']['name']).strip()) and (CORNER.match(z) or STREET_STA.match(z)) else None); brace and brace[-1][1].append(r['line'])
    return o
plain_town=lambda n:re.sub(r'[^a-z]','',re.sub(r'\([^)]*\)|\{[^}]*\}','',n.lower()))
def over_train(s):
    """'The Lake Cities | No. 6 | Daily | Chicago-Akron-Cleveland-Jamestown-New York | Diesel Powered', over the one column of a train: its number, its name and what draws it"""
    l=[z.strip(' "') for z in s.split('|')]; no=next((m[1] for z in l if (m:=re.fullmatch(r'(?:Trains?\b)? ?(?:Nos?\b\.?)? ?(\d+(?:-\d+)*)',z))),None); rest=[z for z in l[:2] if not re.match(r'(?i)(?:trains? |no\b|daily|runs|via|\(|★|(?:east|west|north|south)bound)',z) and not re.search(r'(?i) (?:to|and) |-[A-Z].*-| service\b',re.sub(r' - .*','',z))]
    name=re.sub(r' ?--? ?(?:streamlined|north woods.*)$','',rest[0],flags=re.I) if rest else None; return no,name,[w for w,r_ in (('diesel',r'(?i)\bdiesel'),('streamliner',r'(?i)\bstreamline')) if re.search(r_,s)]
def in_title(s):
    m=re.search(r"(?i)\b(daily(?!\w)|(?:sundays?|saturdays?|mondays?|holidays?|week-?days?)(?:(?:,? (?:and|except|only)|,)? *(?:sundays?|saturdays?|holidays?|only))*)",s or ''); return days_in(re.sub(r'(?i)week-?day\b','week-days',m[0])) if m and not re.search(r'(?i)\b(sunday|saturday|week-?day|holiday)s?\b',s[m.end():]) else None      # 'week-days and (continued) Sunday': the columns say which
def beside(P,said):
    """'See explanation on following page'"""
    b,n=P['page'].split('_'); d=1 if re.search(r'(?i)(following|next) page',said) else -1 if re.search(r'(?i)(preceding|previous) page',said) else 0; f=IN/f'{b}_{int(n)+d:04}.json'
    return [json.loads(f.read_text(encoding='utf8'))] if d and f.exists() else []
ASSOCIATION=re.compile(r'(?i)^national trailways(?: bus)?(?: system)?$')
SAME={'American Buslines':{'Burlington Trailways'},'Adirondack Trailways':{'Adirondack Transit Lines, Inc.'}}      # a sign in the heading, the full name of the same firm: not a second carrier
MISPRINTED={'Colorado Sprinigs-Limon Transportaton Co.':'Colorado Springs-Limon Transportation Co.'}      # so in the guide's own heading
def member(c):
    """'National Trailways System - Dixie Trailways', 'National Trailways Bus System, Smoky Mountain Trailways', 'Pacific Trailways (National Trailways System)': the association printed with its member, whose table it is"""
    return re.sub(r'(?i)^national trailways(?: bus)? system(?: - |, )(?=\S)|\s*\(national trailways(?: bus)? system\)|(?<=trailways) and connections$','',c) if c else c
def carrier(P,H): return MISPRINTED.get(c:=member(carrier_printed(P,H)),c)
def carrier_printed(P,H):
    """Whose table it is. The heading of a bus page may name several: 'Swanson Bus Lines; The Black Hills Lines'. Those whose own tables name them are not meant where a table names none; National Trailways is the association of many, no carrier. What is left over stands for both: 'Hines Coach Lines; Muncie-Kokomo Coach Lines'"""
    page=next(iter(headed(P,'company')),None); own=H.get('company'); split=lambda c: [x.strip() for x in re.split(r';(?![^()]*\))| / ',c or '') if x.strip()]
    if P['book'].startswith('Official Guide'): return own or page
    if own and (m:=re.match(r'\(\d+\)\s*-?\s*Via (.+?)(?:, unless .*|\.?\s*\(\d+\).*)?\.?$',own)): return m[1]      # '(14)-Via West Ridge Transportation Co. (10)-Via Harmony Short Line': the first has the table, the others the towns with their number
    if re.fullmatch(r'American Buslines \(Burlington Trailways\)',own or page or ''): return 'American Buslines'
    if not split(own or page)[1:]: return own or page
    if own: return split(own)[0]
    same=lambda a,b: re.sub(r'(?i)\bthe\b|\W','',a).lower()[:14]==re.sub(r'(?i)\bthe\b|\W','',b).lower()[:14]
    named=[h['text'] for t in P['tables'] for h in t['head'] if h['key']=='company']; L=split(page); K=[x for x in L if not ASSOCIATION.match(x)] or L
    K=[x for x in K if not any(same(x,n) for n in named)] or K; K=[x for x in K if not any(x in SAME.get(y,()) for y in K)]
    return '; '.join(K)
def headed(P,k): return [h['text'] for h in P['head'] if h['key']==k]

def beside_rows(rows,text,tight=False):
    """'East Newport to Northern Maine Jn.': the lines of the transcript a name or a note is printed beside, or None"""
    S=[(plain_town(r['stop']['name']),r['line']) for r in rows if r['type']=='stop']
    bare=lambda z:re.sub(r'\s+','',re.sub(r'\s*\{[^{}]*\}|[.,\s]+$','',z)).lower(); E=[(bare(r['stop']['name']),r['stop'].get('at'),r['line']) for r in rows if r['type']=='stop']
    span=lambda x,y:(min(x[0],y[0]),max(x[-1],y[-1])) if x==y or not tight else (lambda v:(min(v),max(v)))(min(((i,j) for i in x for j in y),key=lambda v:(v[0]>v[1],abs(v[0]-v[1]))))      # tight: Millen 9:21 | Millen 9:45, Augusta: what runs from Millen begins at the line nearest to Augusta, and the one above it is of the train that comes in
    def just(z):      # the very line that is named: 'Providence (Bus Terminal)' and not 'Providence' of the train above it, 'lv Norristown' and not where it comes in
        m=re.match(r'(?i)\s*(?:(lve?|leave|arr?|arrive)\b\.?\s+)?(.*)$',z,re.S); at={'l':'lv','a':'ar'}[m[1][0].lower()] if m[1] else None; n=bare(m[2]); short=lambda v:re.sub(r'\s*\([^()]*\)','',v)
        return [l for v,a,l in E if v==n and (not at or a==at)] or [l for v,a,l in E if v==n] or [l for v,a,l in E if short(v)==short(n) and (not at or a==at)]
    for m in re.finditer(r'(?i)\s+to\s+',text or ''):
        if (x:=just(text[:m.start()])) and (y:=just(text[m.end():])): return span(x,y)
    for m in re.finditer(r'(?i)\s+(?:to|and|-)\s+',text or ''):
        a,b=plain_town(text[:m.start()]),plain_town(text[m.end():]); f=lambda z:[l for n,l in S if n==z] or [l for n,l in S if z and (n.startswith(z) or z.startswith(n) and n)]
        if (x:=f(a)) and (y:=f(b)): return span(x,y)
    return None
TWELVE=Counter(); UNFOUND=Counter()
def twelve(L):
    """Noon in light figures and midnight in bold ones: the guides are not of one mind about 12 00. The transcript keeps what is printed; here the times before and after it in the column decide, where one of the two would take the train twelve hours longer."""
    at=[i for i,(r,x) in enumerate(L) if x and x['t']=='time' and r['type']=='stop']; out=list(L)
    for j,i in enumerate(at):
        x=L[i][1]
        if x['min'] not in(0,720): continue
        way=lambda v:sum((b-a)%1440 for a,b in ([(out[at[j-1]][1]['min'],v)] if j else [])+([(v,L[at[j+1]][1]['min'])] if j+1<len(at) else []))
        if way((x['min']+720)%1440)<=way(x['min'])-720: out[i]=(L[i][0],dict(x,min=(x['min']+720)%1440,twelve=True)); TWELVE[x['raw']]+=1
    return out
EVERY=re.compile(r'(?i)\bevery (?:(half) hour|(other) hour|(\w+) (minutes|hours)|hour)\b.*\buntil'); COUNT=dict(two=2,three=3,four=4,ten=10,fifteen=15,twenty=20,thirty=30,forty=40)
def between(trips,of):
    """'Then every half hour until', printed between two columns: the buses that are not printed one by one. Each is the one before the words, moved on by so many minutes, till the one behind them. Marked 'every', for its times stand nowhere on the page."""
    at=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); first={}; new=[]
    for x in trips:
        if not x.get('change'): first.setdefault(x['column'],x)
    for c,x in first.items():
        m=next((m for a in of(c,'note') if (m:=EVERY.search(a['text']))),None); y=first.get(c+1)
        if not m or not y: continue
        n=m[3] and (int(m[3]) if m[3].isdigit() else COUNT.get(m[3].lower())); step=30 if m[1] else 120 if m[2] else (n*(60 if m[4].lower()=='hours' else 1) if n else None) if m[3] else 60
        X={q['stop']:at(q) for s in x['segments'] for q in s}; gap=next(((at(q)-X[q['stop']])%1440 for s in y['segments'] for q in s if q['stop'] in X),None)
        if not step or not gap: continue
        for k in range(1,(gap-1)//step+1):
            z=dict(x,number=None,every=m[0],segments=[]); prev=None; off=0
            for s in x['segments']:
                z['segments'].append([])
                for q in s:
                    v=(at(q)+k*step)%1440; off+=prev is not None and v<prev; prev=v; z['segments'][-1].append({**{a:b for a,b in q.items() if a!='day_offset'},'time':f'{v//60:02}:{v%60:02}',**({'day_offset':off} if off else {})})
            new.append(z)
    return new
FERRY=re.compile(r"(?i)\bf(?:erry|'?ry)\b|\bchambers st")
def relay(trips,rows):
    """A table of one train whose column is a list of journeys between two lines each: 'lv Chicago, ar Omaha | lv St. Louis, ar Omaha | lv Omaha, ar Ogden | lv Kansas City (No. 37), ar Ogden | lv Ogden, ar San Francisco', the Gold Coast of the Southern
    Pacific. The train is the chain from the first journey on, each going on where the one before came in; the others bring its cars, and are trains of their own, with the number that stands beside the town"""
    if not trips or len({x['number'] for x in trips})!=1 or len({x['column'] for x in trips})!=1 or any(x.get('mode') or x.get('meets') for x in trips): return
    B=[[]]
    for r in rows:
        if r['type']=='stop': B[-1].append(r)
        elif r['type']=='rule': B.append([])
    B=[b for b in B if b]; at={q['line']:q for x in trips for s in x['segments'] for q in s}; times=lambda r:[z for z in r['cells'] if z['t']=='time']
    if len(B)<3 or not all(len(b)>1 and b[0]['stop'].get('at')=='lv' and b[-1]['stop'].get('at')=='ar' and all(len(times(r))==1 and r['line'] in at for r in b) for b in B): return
    a,z=(lambda b:plain_town(b[0]['stop']['name'])),(lambda b:plain_town(b[-1]['stop']['name'])); left=list(B)
    def chain():
        l=[left.pop(0)]
        while len(n:=[b for b in left if a(b)==z(l[-1])])==1: left.remove(n[0]); l.append(n[0])      # where more than one goes on from a town, as from Ogden to Denver and to Omaha, no one can tell here which is the train itself
        return l
    up=next((i for i,b in enumerate(B) if i and a(b)!=z(B[i-1])),None)
    if up is None: return
    main=chain(); own=[main]
    while left: own.append(chain())
    head=trips[0]; out=[]
    for l in own:
        calls=[at[r['line']] for b in l for r in b]; off=0; prev=None
        for q in calls:
            v=int(q['time'][:2])*60+int(q['time'][3:]); off+=prev is not None and v<prev; prev=v; q.pop('day_offset',None)
            if off: q['day_offset']=off
        x={k:v for k,v in head.items() if k!='branch'}; x['segments']=[calls]; x['at']=dict(head['at'],lines=[calls[0]['line'],calls[-1]['line']])
        if l is not main:
            m=re.search(r'\bNo\. (\d+)',calls[0]['stop']); x['number']=m[1] if m else None; x['branch']=0
            for k in('train_name','about'): x.pop(k,None)
        out.append(x)
    trips[:]=out
def to_the_train(trips,rows):
    """Rockefeller Center 8:30, 8th Avenue 8:35 and 8:37: a coach whose stops all lie in one town is printed without its other end, for that is the train in whose column it stands. It gets the town that the words over it name ("direct to trainside, Jersey City"), or else the first town of the train after it, or the last one before it, with the time printed there ('joint'), if that is within an hour and a half, or three hours where one sleeps in the train before it leaves. Never the ferry: the coach is the other way to the train.
    Fort Meade, arrive 7:45, leave 6:30: that is a coach that comes and another that goes, each with its one time."""
    stops=[r['stop']['name'] for r in rows]; order=[r['line'] for r in rows]; mile={r['line']:v for r in rows if (v:=re.fullmatch(r'\d+(\.\d+)?',str(r['stop'].get('miles') or '')) and float(r['stop']['miles'])) is not None}
    at=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); town=lambda q:q.get('group') or plain_town(q['stop']); more=[]
    base=lambda y:str(y['number'] or '').split('@')[0]; words=lambda n:re.sub(r'[^a-z]+',' ',re.sub(r'\([^)]*\)|\{[^}]*\}','',n.lower())).strip(); short=lambda n:re.sub(r' (?:term|terminal|sta|station|n j|n y|pa|conn|mass|md|ill|cal|calif|tex)$','',words(n))
    def told(q,said):      # how far into the words the town is named, as whole words: Miami is not in 'Tamiami Trail'
        z=re.sub(r'^([ewns]) (?=\w{3})',lambda k:dict(e='east ',w='west ',n='north ',s='south ')[k[1]],short(q['stop'])); m=re.search(rf'(?<!east )(?<!west )(?<!north )(?<!south )\b{z}\b',re.sub(r'[^a-z]+',' ',said.lower())) if len(z)>3 else None; return m and m.start()+1
    keep=lambda q:{k:v for k,v in q.items() if k in('stop','printed','time','line','group','zone')}
    def ends(x,c,said,sure=False):
        kinds={q.get('type') for q in c}; way=-1 if x['direction']=='up' else 1; here={plain_town(q['stop']) for q in c}; h=trips[x['meets']]
        T=[q for y in trips if y.get('mode')!='bus' and not y.get('change') and (y['column']==x['column'] or base(y) and base(y)==base(h) and y['direction']==x['direction']) for s in y['segments'] for q in s if plain_town(q['stop']) not in here and not q.get('by') and not FERRY.search(q['stop'])]
        if len(c)==1:      # one time alone gets its other end only where a sign or the words over it name the town: 'by connecting bus to or from Meriden'
            near=[q for q in T if abs(order.index(q['line'])-order.index(c[0]['line']))<=3 and (q['line'] in mile and c[0]['line'] in mile and abs(mile[q['line']]-mile[c[0]['line']])<=6 and beside_(c[0]['line']) or bool(kin(q['stop'])&kin(c[0]['stop'])))]; T=[q for q in T if told(q,said)]; first=min((v for n in stops if plain_town(n) not in here and (v:=told(dict(stop=n),said))),default=0); T=[q for q in T if told(q,said)==first]      # 'between Welland and Niagara Falls ... handled via Buffalo': the town named first
            if not T and not first and len(kinds)==1 and None not in kinds: T=[q for q in near if 4<=(at(q)-at(c[0]) if kinds=={'depart'} else at(c[0])-at(q))%1440<=45]      # lv New Castle (Wash. Street) (Bus) 9:06, beside New Castle 9:21 three miles away: the bus between the town and its station
            on=min(T,key=lambda q:(at(q)-at(c[0]))%1440,default=None) if kinds!={'arrive'} else None; off=min(T,key=lambda q:(at(c[0])-at(q))%1440,default=None) if kinds!={'depart'} else None
            if on and off and (at(on)-at(c[0]))%1440>(at(c[0])-at(off))%1440: on=None
            most=190 if 'trainside' in said else 120      # one sleeps in the train before it leaves
            if on and (at(on)-at(c[0]))%1440<=most: x['segments']=[[c[0],dict(keep(on),type='arrive',joint=True)]]
            elif off and (at(c[0])-at(off))%1440<=most: x['segments']=[[dict(keep(off),type='depart',joint=True),c[0]]]
            return
        after=sorted((q for q in T if (q['line']-c[-1]['line'])*way>0),key=lambda q:(q['line']-c[-1]['line'])*way); before=sorted((q for q in T if (q['line']-c[0]['line'])*way<0),key=lambda q:-(q['line']-c[0]['line'])*way)
        named=lambda l:next((q for q in l if told(q,said)),l[0] if l and not sure else None); on,off=named(after),named(before)
        if on and (kinds!={'arrive'} or not off) and (at(on)-at(c[-1]))%1440<=180: x['segments'][-1].append(dict(keep(on),type='arrive',joint=True))
        elif off and (at(c[0])-at(off))%1440<=180: x['segments'][0].insert(0,dict(keep(off),type='depart',joint=True))
    def beside_(l):      # the miles of both the rows around it are near its own, and not those of another branch that happen to be: Ithaca 247.4 between Owego 213.4 and Elmira 249.1
        i=order.index(l); z=[next((mile[k] for k in side if k in mile and mile[k]!=mile[l]),None) for side in(order[:i][::-1],order[i+1:])]; return all(v is None or abs(v-mile[l])<=6 for v in z) and any(v is not None for v in z)
    kin=lambda n:{w for w in re.sub(r'[^a-z]+',' ',re.sub(r'\([^)]*\)|\{[^}]*\}','',n.lower())).split() if len(w)>4 and w not in('junction','north','south','springs','center','station')}
    for x in trips:
        w=x.get('meets'); c=[q for s in x['segments'] for q in s]; said=x.pop('said',None) or ''
        if x.get('mode')=='bus':
            for q in c:      # the corners in New York are in one town, though no line over them says so
                if not q.get('group') and re.search(r'(?i)rockefeller cent|^\W*8th ave.{0,16}\b(?:3[24]|4[12])\w* st|^wanamaker.?s|^columbus circle sta|^hotels? (?:governor clinton|lincoln|new yorker|taft)|^(?:mcalpin|pennsylvania|vanderbilt) hotel \(',q['stop']): q['group']='New York'
        if x.get('mode')!='bus' or type(w) is not int: continue
        kinds={q.get('type') for q in c}
        if len({town(q) for q in c})>1:      # arrive Long Beach 9:35, arrive San Pedro 10:05, 'motor bus connections with main line trains at East Los Angeles': only where the town is named, and only for a coach that is all coming or all going
            if kinds in({'arrive'},{'depart'}) and len(x['segments'])==1 and said and len({q['time'] for q in c})==len(c): ends(x,c,said,True)
            continue
        if len({plain_town(q['stop']) for q in c})==1 and len(c)==2:
            if kinds=={'arrive','depart'}: x['segments']=[[c[0]]]; y=dict(x,segments=[[c[1]]]); more.append(y); ends(y,[c[1]],said)
            else: continue
            c=[c[0]]
        ends(x,c,said)
    trips+=more
def aside(pieces,info,title=''):
    """a branch printed between two lines in the middle of a train: Fostoria 3:02, Deshler 3:32 | Deshler 4:40, Toledo 5:30, Detroit 7:20 | Defiance 4:00, Chicago 7:00. The train goes on from 3:32 to 4:00, and the cars to Detroit are its connection; the same upwards, where the branch comes in"""
    at=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); town=lambda q:plain_town(q['stop'])
    own=[p for p in pieces if not p['by'] and not p['link'] and any(p['segs'])]
    rank=lambda q:i if (i:=(title or '').lower().find(town(q).lower()))>=0 else 999      # of a single far town and a whole line the title names first where the train goes: 'Macon, Jesup, Jacksonville and Brunswick'
    alive=own[:1]
    for b in own[1:]:
        into=[q for s in b['segs'] for q in s]; k=info[into[0]['line']]['stretch'] if into else 0; after=[q for q in into if info[q['line']]['stretch']!=k]      # St. Louis 1:30, Cincinnati 9:40 | N. Vernon, Louisville | Louisville 5:15, Cincinnati 9:40 | Cincinnati 10:00, New York: what ends where the cars come in goes on
        near=lambda p:(z:=p['segs'][-1][-1]) and town(z)==town(after[0])==town(into[-len(after)-1]) and at(z)==at(into[-len(after)-1])
        a=alive[-1]
        if after and not near(a): a=next((p for p in reversed(alive) if near(p)),a)
        if a.get('comes') and b.get('went_back') and into and not any(town(q)==town(into[0]) for s in a['segs'] for q in s): a=next((p for p in alive if p['number']==b['number'] and any(town(q)==town(into[0]) for s in p['segs'] for q in s)),a)      # the last one only brought cars
        A=[q for s in a['segs'] for q in s]; B=[q for s in b['segs'] for q in s]; S=None
        if b.get('went_back') and A and B and a['number'] and a['number']==b['number']:
            last=info[A[-1]['line']]['stretch']; first=info[B[0]['line']]['stretch']
            out=[q for q in A if info[q['line']]['stretch']==last]; before=A[:-len(out)]
            into=[q for q in B if info[q['line']]['stretch']==first]; after=B[len(into):]
            j=next((j for j in range(len(A)-2,-1,-1) if town(A[j])==town(B[0]) and (at(B[0])-at(A[j]))%1440<=60),None)      # Akron 10:05, Akron (Howard St.) 10:42, Cleveland 11:50 | Akron 10:05, Willard 11:23
            if j is not None:
                while j and town(A[j-1])==town(A[j]): j-=1
                e=j
                while e<len(A)-2 and town(A[e+1])==town(A[j]): e+=1
                wait,wait_=(at(B[0])-at(A[j]))%1440,(at(A[e])-at(A[j]))%1440      # the train goes on with what leaves first; the other is its branch
                cut=j+1 if wait<wait_ else e+1
                if wait+10<wait_ or wait<=wait_+10 and len(B)>len(A)-cut or len(A)-cut==1 and len(B)>1 and rank(B[-1])<=rank(A[-1]): S=out=A[cut:]
            if S: pass
            elif before and not(before[-1].get('type')=='arrive' and B[0].get('type')=='depart' and town(B[0])!=town(before[-1])) and 1<len(out)<=len(B) and town(out[0])==town(before[-1]) and (at(out[0])-at(before[-1]))%1440<=180 and (at(B[0])-at(before[-1]))%1440<=180: S=out
            elif after and 1<len(into)<=len(A) and town(into[-1])==town(after[0]) and (at(after[0])-at(into[-1]))%1440<=180 and (at(after[0])-at(A[-1]))%1440<=180: S=into
        if S is None: alive.append(b); continue
        ids={id(q) for q in S}; keep=lambda p,yes:[z for s in p['segs'] if (z:=[q for q in s if (id(q) in ids)==yes])]
        src=a if S is out else b
        near=[q for q in (A if S is out else B) if id(q) not in ids and town(q)==town(S[0] if S is out else S[-1])]; apart_=min(((at(S[0])-at(q))%1440 if S is out else (at(q)-at(S[-1]))%1440 for q in near),default=0)      # over 45 minutes at the junction: another train
        pieces.insert(next(i for i,p in enumerate(pieces) if p is b)+1,dict(src,segs=keep(src,True),link='?' if apart_>45 else None,back=apart_<=45,went_back=False,waits=None,days=next((q['days_here'] for q in S if q.get('days_here')),src['days'])))
        a['segs']=keep(a,False)+keep(b,False); a['days']=a['days'] or b['days']; del pieces[next(i for i,p in enumerate(pieces) if p is b)]
def apart(rows,means,right=()):
    """The printed lines that stand between two trains: "lve Toronto *9:15 | lve Ottawa *4:30 | lve Montreal *8:40". Where the town changes at the line, both are leaving times, so that nobody is said to arrive from the one in the other, and the second is given its days anew, three hours later or more,
    another train begins there, in every column of the table. A bus between the two does not count: Boston is reached from Lowell, whatever is printed between them."""
    out=set(); at=lambda r,c:next((x for x in r.get('cells',[]) if x['c']==c and x['t']=='time'),None); signed=lambda x:any(means(s).get('days') for s in x.get('signs',[])); bus=lambda r,x:busrow(r) or any(means(s).get('by') for s in x.get('signs',[]))
    for i in range(1,len(rows)-1):
        r,a,b=rows[i],rows[i-1],rows[i+1]
        if r['type']!='rule' or a['type']!='stop' or b['type']!='stop' or plain_town(a['stop']['name'])==plain_town(b['stop']['name']) or not(a['stop'].get('at')==b['stop'].get('at')=='lv'): continue
        two=[(x,y) for x in a.get('cells',[]) if x['t']=='time' and x['c'] not in right and (y:=at(b,x['c'])) and not bus(a,x) and not bus(b,y)]
        if two and all(signed(y) for x,y in two) and 180<=sorted((y['min']-x['min'])%1440 for x,y in two)[len(two)//2]<=900: out.add(r['line'])
    return out
WORD_KIND=[(r'(?i)^(loc\b.*(fht|freight)|fht|freight)','local freight'),(r'(?i)^mix','mixed'),(r'(?i)^motor(?!.?(bus|coach))','motor')]
def number__(n):
    """the head of a column -> (the number of the train, the signs beside it, what a word beside it says of the train, a name that stands there for the number). '●4', '3-Ψ69', 'No._103', '29_Mix.', 'Bus@2', 'Royal_Palm': what is no number is not shown as one"""
    if not n: return n,[],None,None
    raw=n; n=re.sub(r'@\d+$','',n); signs=re.findall(r"[^\w\-/@&,.'? ()+]",n); n=re.sub(r"[^\w\-/@&,.'? ()+]",'',n).strip('_ '); n=re.sub(r'(?i)^No\.?_*(?=\d)','',n)
    word=re.sub(r'^\W*\d[\w-]*?_(?=[A-Z])','',n) if re.match(r'\d',n) else n; kind=next((k for p,k in WORD_KIND if re.match(p,word)),None)
    n=re.sub(r'(?i)(?<=\d)_(daily|mix(ed)?|motor|bus)\.?$','',n)
    if re.search(r'\d',n) and not re.match(r'(?i)(via|note|see)_',n): return (raw if n==re.sub(r'@\d+$','',raw) else n),signs,kind,None
    name=n.replace('_',' ') if re.fullmatch(r"(?!Via|See|Note|Thru|Loc|Motor)[A-Z][a-z]+(?:[_-][A-Z][A-Za-z]+)+",n) else None
    return None,signs,kind,name
def miles(r): return r['type']=='stop' and r['stop'].get('miles') is not None
def beyond(L,right,means,kind,head):
    """A table of a branch that has the trains of the main line above its own first mile: 'lv Minneapolis 11:20 PM, lv St. Paul 11:59 PM | 0 lve Rush City 5:00 AM, Grantsburg 5:40', the mixed train No. 736. Its passengers come by them, but they are no part of it. The rows before the first that has miles are theirs
    where the train leaves from there on days of its own and is a mixed one, or where the days are others: two numbers alone say nothing, the trains of the Pennsylvania change theirs on the way -> (line of the row where the train itself begins, the lines before it)"""
    at=lambda r:(r['stop'].get('at_right') if right and 'at_right' in r['stop'] else r['stop'].get('at')); days=lambda x:next((d for z in x.get('signs',[]) if (d:=means(z).get('days'))),None); T=[(r,x) for r,x in L if x and x['t']=='time' and r['type']=='stop']
    if not any(miles(r) for r,x in T): return None
    k=next(i for i,(r,x) in enumerate(T) if miles(r)); out=T[:k]
    if not out or k+1>=len(T): return None
    r,x=T[k]; a,y=out[-1]
    if not days(x) or at(r)=='ar' or at(a)=='ar' or plain_town(a['stop']['name'])==plain_town(r['stop']['name']) or (x['min']-y['min'])%1440<120: return None
    if kind=='mixed' or all(days(o) and days(o)!=days(x) for _,o in out): return r['line'],[q['line'] for q,_ in out]
    return None
def table(P,t,i,far):
    H={h['key']:h['text'] for h in t['head']}; own={s['sign']:s for s in P['signs']+t['signs']}; M={}
    def means(s):
        if s not in M:
            x=t['uses'].get(s) or (own.get(s) or {}).get('text') or ''
            if m:=re.search(r'(?i)explained on (?:the )?page (\d+)',x): x=far(P,m[1],s) or ''
            M[s]=meaning(x) if x else {'days':STAR[s]} if s in STAR else {}
        return M[s]
    def inside(x):
        """what stands in the column itself: 'bar', or (days,) for a new heading, (None,) for AM or PM alone"""
        if not P['page'].startswith('bus') or x['t']=='time': return None
        w=x.get('raw','').strip(); w=re.sub(r'^\[(.*)\]$',r'\1',w)
        if w=='▬': return 'bar'
        l=[z for z in re.split(r'[_ ]+',w) if z]; l_=[z for z in l if z.upper() not in('AM','PM')]
        if not l or len(l_)>1: return None
        if not l_: return (None,)
        d=SHORT.get(re.sub(r'[^a-z]','',l_[0].lower())) or (means(l_[0]).get('days') if x['t']=='head' and len(l)>1 else None); return (d,) if d else None
    base=dict(id=f"{P['page']}_{i}",table=t['id'] or None,title=t['title'] or None,effective=date(H.get('date','')),timezone=clock(H.get('clock')),timezone_from='table' if clock(H.get('clock')) else None,clock_text=H.get('clock'),operator=carrier(P,H),operator_from='table' if 'company' in H else 'masthead',local_heading=None,box=H.get('at'))
    trips=[]; names={}; turned=[]
    about=defaultdict(list)
    for a in t['about']:
        for c in a['columns']: about[c].append(a)
    def of(c,k):
        h=t['columns'][c]['head'] if c<len(t['columns']) else '-'; n=[j for j,x in enumerate(t['columns']) if x['head']==h].index(c)+1 if c<len(t['columns']) else 1
        return [a for key in ('all',f'#{c+1}',h if n==1 else None,f'{h}@{n}') if key and key!='-' for a in about.get(key,()) if a['what']==k]
    def liner(q):
        "the star before the first time of a train: '★ = Electroliners'"
        return next((m[1].title() for z in q.get('mark') or '' if (m:=LINER.match(t['uses'].get(z) or (own.get(z) or {}).get('text') or ''))),None)
    if t['layout']=='across': return base|dict(trips=[x|({'train_name':w} if not x.get('train_name') and (w:=liner(x['segments'][0][0])) else {}) for x in across(t,means,of)],stops=[c['head'] for c in t['columns'][1:]])
    if t['layout']=='departures': base['departures']=True
    beside_note=next((z for n in [*t.get('notes',[]),*P['notes']] for z in [n if isinstance(n,str) else ' '.join(n['text']) if isinstance(n.get('text'),list) else n.get('text') or ''] if re.search(r'(?i)motor coach service direct (to|from) trainside',z)),None)      # printed upwards beside the rows of New York: 'Baltimore & Ohio Motor Coach Service direct to trainside, Jersey City': all that has no miles there, but the ferry's own station
    midtown=re.compile(r'(?i)42n?d St\w*\W*(?:Sta\b|Station)|Eagle B\w*dg|^New York \(\?\)')      # the same coaches in the other tables of the Baltimore & Ohio, which say nothing of them: 42d Street Station, Brooklyn (Eagle Bldg)
    if not beside_note and sum(bool(r['type']=='stop' and midtown.search(r['stop']['name'])) for r in t['rows'])>0 and any(r['type']=='stop' and 'Liberty St' in r['stop']['name'] for r in t['rows']): beside_note='trainside, Jersey City'; only_=midtown
    else: only_=None
    for r in t['rows'] if beside_note else ():
        if r['type']=='stop' and (only_.search(r['stop']['name']) if only_ else not miles(r) and not re.search(r'(?i)ferry|^\W*Liberty St',r['stop']['name'])):
            if not busrow(r): r['stop']['name']+=' {Motor Coach}'
            if only_: r['another']=True      # the one to Brooklyn is another one
            r['coach_to']=re.sub(r'(?i)^.*?(?=(?:to |from )?trainside)','',beside_note)
    coach=False      # 'Motor Coach (see Note ◆)' on a line of its own, without a time: the street corners below it, down to the next rule or to the station, are where the bus stops
    for r in t['rows']:
        if r['type']!='stop':
            own_=r['type']=='marks' and bool(re.search(r'(?i)motor coach\W*$',r.get('text') or r.get('middle') or '')); coach=own_ or coach and r['type'] not in('rule','head')
            if own_: r['another']=True
            continue
        n_=r['stop']['name'].lstrip('^ ')
        if re.match(r'(?i)motor coach(es)?\b',n_) and not any(x['t']=='time' for x in r.get('cells',[])): coach=True
        elif coach and re.search(r'(?i)ferry|^Jersey City',n_): coach=False
        elif coach and not busrow(r): r['stop']['name']+=' {Motor Coach}'
    rows=t['rows']=depots(t['rows'],P['page']); [r['stop'].setdefault('at',r['stop']['at_right']) for r in rows if (r.get('stop') or {}).get('at_right') and all(c['side']=='left' for c in t['columns'])]; city=cities(rows); by=None; info={}; stack=[]; words=[]; route=stretch=0; block=None; zone=before=None
    two_=len(set(re.findall(r'\b([ECMPA])(?:entral|astern|ountain|acific|tlantic|\.?T\b)',H.get('clock') or '')))>1      # 'Eastern (ET); Central (CT) where marked': Wartburg (ET) 9:49, Sunbright 9:12
    turns=[r['line'] for r in rows if r.get('stop') and (w:=re.sub(r'^\W+|\W+$','',re.split(r'[,({▲]',r['stop']['name'].lstrip('▲ '))[0])) and re.search(rf"(?i)(?<!\w){re.escape(w)}(?!\w)",H['clock'])] if len(set(re.findall(r'Eastern|Central|Mountain|Pacific|Atlantic',H.get('clock') or '')))>1 else []      # 'Eastern to Edgerton; Central from Butler': the towns where the clock is turned
    for r in rows:      # what holds for each row: the brace it is in, the block it belongs to, the clock
        stretch+=r['type'] in('rule','block','close')
        if r['type']=='open': by=group(r['text'],P,t); stack.append(by); words.append(r['text']); route+=not re.match(r'(?i)\W*(?:narrow gauge|through|main) ',r['text'] or '')
        elif r['type']=='close': stack and stack.pop(); words and words.pop(); by=stack[-1] if stack else None
        elif r['type']=='block': block=re.sub(r'(?i)^via ','',r['text'])
        if r['type'] in('text','marks','block') and (z:=zone_line(r.get('text'))): zone=z
        if r.get('stop'): zone=zone_after(zone,r,before); before=(plain_town(r['stop']['name']),clocks.of(r['stop']['name']))
        if r.get('another') or r['type']=='text' and re.search(r'(?i)\broute \d',r['text']): route+=1      # 'Route 2.': another coach than the one of Route 1 above it
        info[r['line']]=dict(said=r.get('coach_to') or (words[-1] if words else None),route=route,by=by,block=block,zone=zone,stretch=stretch,group=city.get(r['line']))
    sea=over_sea(rows); feed=feeders(rows)
    other=apart(rows,means,{c for c,x in enumerate(t['columns']) if x.get('side')=='right'})
    n=len(t['columns']) or 1+max((c['c'] for r in rows for c in r.get('cells',[])),default=-1)
    for c in range(n):
        col=t['columns'][c] if c<len(t['columns']) else dict(head='-',side=next((x.get('side') for r in rows for x in r.get('cells',[]) if x['c']==c),'left')); up=H.get('reads','').startswith('up') or col['side']=='right' and not H.get('reads','').startswith('down')
        if t['layout']!='departures' and len(v:=[x['min'] for r in rows if r['type']=='stop' for x in r.get('cells',[]) if x['c']==c and x['t']=='time'])>5:      # which way it is read shows in its own times: hardly one of them may go back
            down_=sum((b-a)%1440>720 for a,b in zip(v,v[1:])); up_=sum((a-b)%1440>720 for a,b in zip(v,v[1:]))
            if (up_ if up else down_)>.6*len(v) and (down_ if up else up_)<.25*len(v): up=not up; turned.append(c)
        L=[(r,next((x for x in r['cells'] if x['c']==c),None)) if 'cells' in r else (r,None) for r in rows]; L=L[::-1] if up else L; L=misprint.amend(L,f"{P['page']}/{t['id'] or ''}",col['head'],c); L=twelve(L) if t['layout']!='departures' else L
        part=[(l,a['text']) for a in of(c,'kind') if a.get('rows') and (l:=beside_rows(rows,a['rows'],True))]; UNFOUND.update((P['page'],t['id'],a['rows']) for a in of(c,'kind') if a.get('rows') and not beside_rows(rows,a['rows'],True))      # 'rows Niagara Falls to Welland = Motor Bus' says nothing of the rest of the column
        kinds=' '.join(a['text'] for a in of(c,'kind') if not (a.get('rows') and beside_rows(rows,a['rows'],True))); said=meaning(kinds); kind=next((v for k,v in KIND.items() if k in kinds.lower()),None); col_by='bus' if re.search(r'(?i)\b(bus|motor coach)\b',kinds+' '+col['head']) else 'ship' if re.search(r'(?i)\b(ship|steamer|steamship)\b',kinds) else None
        both=bool(col_by=='bus' and re.search(r'(?i)\d-\d|\d-bus|bus-\d',col['head']) and any(means(z).get('by')=='bus' for r,x in L if x and x['t']=='time' and r['type']=='stop' for z in x.get('signs',[])))      # '9-231 Bus.', '99-Bus': train 9, then 231, then a bus, and the hours of the bus have its sign
        if both: col_by=None
        worded={}; w_=None      # the word 'Bus.' in the column, Hoxie: from there down it is one, till the next word or number
        for r in rows:
            x=next((x for x in r.get('cells',()) if x['c']==c),None)
            if x and x['t']=='head': w_=None
            elif x and x['t']=='text' and re.fullmatch(r'(?i)\W*(bus|motor coach|mix(ed)?|train|rail|motor|loc|fht|freight)\W*',x['text']): w_='bus' if re.search(r'(?i)bus|coach',x['text']) else None
            worded[r['line']]=w_
        pieces=[]; cur=None; again=comes=False; over=None; number=None if col['head']=='-' else re.sub(r'(?i)-?bus\.?-?','',col['head']) if both else col['head']; num=number; gap=True; last=prior=None; lasts={}; fresh=ruled=road=over_road=False; flags=[]; spare=[]; barred=headed_=False; cut_=0
        halves=sum('dots' in x['split'] for r,x in L if x and x['t']=='time' and x.get('split'))>=3; pair=re.match(r'([^\W_]+)/([^\W_]+)(-.*)?$',num or '') if halves else None      # '119/173-375-3': two trains side by side in one column, New York 3:20 in its left half and Boston 11:00 PM in its right half, till both come together
        if pair: number=num=pair[1]+(pair[3] or '')
        # upwards the number of a lower train stands above its times: it is met after them
        whole=lambda n:number if number and '-' in number and n!=number and set(n.split('-'))<=set(number.split('@')[0].split('-')) else n      # a column headed 55-53, and [53] where the train takes its second number: one train, not two
        ahead=[whole(x['text']) for r,x in L if x and x['t']=='head' and not(r['type']=='stop' and inside(x))] if up else []
        if up and ahead: num=ahead.pop(0)
        lines_=[(r['line'],x['min']) for r,x in L if x and x['t']=='time' and r['type']=='stop']; runs_=lambda k:(z:=[i for i,(l,_) in enumerate(lines_) if len(feed.get(l,()))>2 and feed[l][0]==k]) and all((b[1]-a_[1])%1440<=900 for a_,b in zip(lines_[max(0,z[0]-1):z[-1]+1],lines_[max(0,z[0]-1)+1:z[-1]+2])); through_={v[0] for v in feed.values() if len(v)>2 and runs_(v[0])}      # Beckley Junction 3:33, Beckley 3:45 and 4:10, Mabscott 4:18: the train itself goes into the town and out again
        off_way=aside_rows(L,info,means) if t['layout']!='departures' and not col_by and not('rail_0'<=P['page']<'rail_0080') else set()      # not in the timetables of the air
        first_=beyond(L,col['side']=='right',means,kind,number__(col['head'])[0]) if t['layout']!='departures' and not col_by else None; parts_=(number__(col['head'])[0] or '').split('-'); parts_=parts_ if len(parts_)==2 and all(map(str.isdigit,parts_)) and abs(int(parts_[0])-int(parts_[1]))>1 else []      # 351-352 is one train with two numbers
        for r,x in L:
            if r['line'] in other or first_ and (r['line']==first_[0] or r['type']=='rule' and any(l in first_[1] for l in(q['line'] for z in pieces for g in z['segs'] for q in g)) and not any(q['line']==first_[0] for z in pieces for g in z['segs'] for q in g)): fresh=True
            if r['type'] in('rule','block','close'): ruled=True
            if r['type']=='block': over_road=True
            if r['type'] in('block','marks','text') and ROAD.search(r.get('text') or ''): road=True
            if x is None: 
                if r['type'] in('rule','block') and cur is not None: cur['soft']=True
                continue
            if (w_:=inside(x)) and (r['type']=='stop' or w_=='bar'):      # the bus guide: a heavy bar ends one bus, and another begins below it, on days of its own ('Dly AM', 'ExS PM')
                if w_=='bar' or w_[0]: cur=None; gap=barred=True
                if w_=='bar': cut_=len(pieces); over=None if not up else over
                elif w_[0] and up:      # upwards the heading is met after its times
                    for p in pieces[cut_:]: p['days']=p['days'] or w_[0]
                    cut_=len(pieces); headed_=True
                elif w_[0]: over=w_[0]; headed_=True
                continue
            if x['t']=='head':
                if up: num=ahead.pop(0) if ahead else number
                else: num=whole(x['text'])
                gap=True; cur=None; continue
            if x['t'] in('dots',): gap=True; continue
            if x['t']=='sign' and r['type']=='stop' and any(means(s).get('stop') for s in x['signs']): flags.append(dict(stop=r['stop']['name'],stop_type='flag',time=None)); continue
            if r['type']=='marks' and x.get('signs'):      # '*PM' over a column, or a line of signs above it: said of all that follows
                over=next((m['days'] for s in x['signs'] if (m:=means(s)).get('days')),over); continue
            if x['t']!='time' or r['type']!='stop': continue
            ms=[means(s) for s in x.get('signs',[])]; ib=info[r['line']]['by']; firm=None; way=None; mark=None
            if ib and ib[0]: way,firm=ib
            elif w:=next((m for m in ms if m.get('by')),None): way,firm=w['by'],w.get('firm'); mark=next(z for z,m in zip(x['signs'],ms) if m is w)      # another sign is another bus
            elif busrow(r): way='bus'
            elif r['line'] in sea: way,firm=sea[r['line']]
            elif col_by=='bus' and any(m.get('connection') and not m.get('by') for m in ms) and any(TRAIN.search(t['uses'].get(z) or (own.get(z) or {}).get('text') or '') for z in x['signs']): pass      # 'By connecting train': the way to the bus is no part of it
            elif col_by: way=col_by
            elif num and not both and re.search(r'(?i)(?<![a-z])(?:bus|motor[_ ]?coach|coach[_ ]line)(?![a-z])',num): way='bus'      # '[Bus]' or '[Motor_Bus]' inside the column of a train: from here on it is one
            here_=' '.join(k for (a,b),k in part if a<=r['line']<=b)
            if here_ and not way: way='bus' if re.search(r'(?i)\b(bus|motor coach)\b',here_) else 'ship' if re.search(r'(?i)\b(ship|steamer|steamship|yacht|boat)\b',here_) else 'ferry' if re.search(r'(?i)\bferry\b',here_) else None
            if not way and not here_ and not any(m.get('change') or m.get('connection') for m in ms): way=worded[r['line']]
            link=next((m['change'] for m in ms if m.get('change')),None) or ('?' if any(m.get('connection') for m in ms) or r['line'] in off_way and not way else None)
            q=dict(stop=r['stop']['name'],printed=x['raw'],time=f"{x['min']//60:02}:{x['min']%60:02}",line=r['line'],**({'misprint':x['misprint']} if 'misprint' in x else {}))
            if info[r['line']]['group']: q['group']=info[r['line']]['group']
            if r['stop'].get('means'): q['means']=r['stop']['means']
            at=r['stop'].get('at_right') if col['side']=='right' and 'at_right' in r['stop'] else r['stop'].get('at')
            if at: q['type']={'ar':'arrive','lv':'depart'}[at]
            if x.get('signs'): q['mark']=''.join(x['signs'])
            for m in ms:
                if m.get('stop'): q['stop_type']=m['stop']
                for k in('only','varies','station','kind'):
                    if m.get(k): q[k]=m[k]
            if x.get('sure') is False: q['uncertain']=True
            if k_:=next((v for k,v in KIND.items() if k in here_.lower()),None) if way is None else None: q.setdefault('kind',k_)
            if kind: q.setdefault('kind',kind)
            if info[r['line']]['zone']: q['zone']=info[r['line']]['zone']
            if way: q['by']=way
            if halves and x.get('split') and x['split'][0]=='dots': spare.append((q,next(iter(ms),{}))); continue
            own_=next((m['days'] for m in ms if m.get('days')),None); start=cur is None
            fd=None if way or feed.get(r['line'],(None,))[0] in through_ else feed.get(r['line']); k_=link or ('bus' if way in('bus','ship','air') else None) or fd; last=lasts.get(k_)      # the bus from Lowell to Worcester stands between Lowell and Boston, and its times say nothing of the train
            back=last is not None and (x['min']-last)%1440>900 and t['layout']!='departures'
            # a block of its own, lv Ogden 10:15, arr San Francisco 8:50: nearly a day on the way, and one train. So are Atlanta 1:15 PM and Washington 4:30 AM, which are as far apart as a train goes in that time
            if back and way is None and not(link or fd) and P['page'].startswith('rail') and cur and not cur['by'] and not cur['link'] and cur['number']==num and cur['segs'] and cur['segs'][-1] and prior and prior[0]==plain_town((z_:=cur['segs'][-1][-1])['stop'])!=plain_town(q['stop']) and (q.get('type')=='arrive' and z_.get('type')=='depart' and not ruled and len(cur['segs'][-1])==1 or q.get('type')!='depart' and not P['page']<'rail_0080' and days_ride(z_['stop'],q['stop'],(x['min']-last)%1440,[q_['stop'] for g_ in cur['segs'] for q_ in g_])): back=False
            # lv New Orleans 10:45, ar Jacksonville 6:00 PM | lv New Orleans 10:45, ar Washington 8:00: no train leaves again where it began
            if cur is not None and ruled and not back and way is None and not(link or fd) and P['page'].startswith('rail') and q.get('type')=='depart' and prior and prior[0]!=here[0] and t['layout']!='departures' and any(p['number']==num and not(p['by'] or p['link'] or p['feed']) and p['segs'][0] and plain_town(p['segs'][0][0]['stop'])==here[0] for p in pieces): fresh=again=True
            here=(plain_town(r['stop']['name']),clocks.of(r['stop']['name']) or next((z for m in r['stop'].get('marks') or () if re.fullmatch(r'[ECMPA]\.?[SD]?\.?T\.?',m) and (z:=clocks.of(f'({m})'))),None) or clocks.of(f"({info[r['line']]['zone'] or ''} time)"),r['line'])
            if back and (last-x['min'])%1440<=125 and prior and (prior[0]==here[0] or here[1] and prior[1]!=here[1] and (prior[1] or not over_road) or (last-x['min'])%1440<60 and (any(min(prior[2],r['line'])<=l<=max(prior[2],r['line']) for l in turns) or two_ and prior[1]!=here[1])): back=False      # North Platte (C. T.) 7:01, North Platte (M. T.) 6:02, or a line '(Central time.)' between Lima 4:24 and Decatur 4:15: the clock is set back, not the train
            # Denver 9:25 | (D. & R. G. W. R.R.) Denver 2:00: who waits three hours for what stands behind a line has another train before them
            if cur is not None and ruled and way=='bus'==cur['by'] and any(cur['segs']) and here[0]==plain_town(cur['segs'][0][0]['stop']) and len({plain_town(q_['stop']) for g_ in cur['segs'] for q_ in g_})>1: fresh=True      # Salinas 5:50, Pacific Grove 6:50 | Salinas 7:00, Santa Cruz 8:50: two buses
            # Birmingham 2:15, Atlanta 7:45, Jacksonville 8:19 | Birmingham 2:15 PM, Montgomery 5:15: the block begins again in a town that the bus has passed, and the one that came to Jacksonville does not go on from there, though the clock would allow it
            if cur is not None and ruled and not back and (way=='bus' or way is None and P['page'].startswith('bus')) and cur['by']==way and q.get('type')=='depart' and prior and prior[0]!=here[0] and any(plain_town(q_['stop'])==here[0] for o_ in pieces if o_['by']==way and o_['number']==num for g_ in o_['segs'] for q_ in g_) and not out_and_back(cur,here[0],last,x['min']): fresh=again=True
            # ar St. Louis 8:30 | lv Chicago 9:35, lv Indianapolis 1:45 PM: the table says that the one comes in and that the other leaves, in another town, and has 'lv St. Louis 9:10' further on. Great Notch 11:17 | Little Falls 11:22 is one train
            if cur is not None and ruled and not back and not(link or fd) and cur['by']==way and cur['link']==link and q.get('type')=='depart' and prior and prior[0]!=here[0] and cur['segs'] and cur['segs'][-1] and (z_:=cur['segs'][-1][-1]).get('type')=='arrive' and not('rail_0026'<P['page']<'rail_0040') and t['layout']!='departures' and goes_on(L,r,prior[0],int(z_['time'][:2])*60+int(z_['time'][3:]),col['side']=='right'): fresh=again=comes=True
            waits=cur is not None and last is not None and ruled and (road or own_) and num and not(way or link or cur['by'] or cur['link']) and prior and prior[0]==here[0] and 180<=(x['min']-last)%1440<=900 and t['layout']!='departures'
            if fd: back=len(fd)>2 and last is not None and (x['min']-last)%1440>900      # New York 7:30 PM, St. Louis 3:55 PM: twenty hours, and one train
            prior=here; road=over_road=False
            same=cur is not None and cur['by'] in(way,None if way=='ferry' else way) and cur['link']==link and cur['number']==num and cur['feed']==fd and (cur['mark']==mark or way=='ferry') and not back and not fresh and not waits and not(way=='bus' and cur['route']!=info[r['line']]['route'])
            # a block between two lines is over, and the train goes on from the town where it had come in: Bethlehem 9:58 | Philadelphia 8:05, Jenkintown 8:25 | Bethlehem 10:07
            both=cur and cur.get('comes') and cur.get('end',('',0))[0]==here[0] and q.get('type')=='depart' and not fresh      # Chicago 8:10, Omaha 8:00 | Minneapolis 9:15, Omaha 7:45 | Omaha 8:30: it is the first that goes on, the others bring cars to it
            L_=[p for p in (pieces if both else reversed(pieces)) if (both or p is not cur) and p['number']==num and p['by']==way and not p['link'] and not p['feed'] and p['segs'][-1] and p['end'][0]==here[0] and 0<=x['min']-p['end'][1]<=(300 if cur and q.get('type')=='depart' and sum(map(len,cur['segs']))==1 and cur['segs'][-1] and cur['segs'][-1][-1].get('type')=='depart' else 180)] if (ruled or both) and cur and way in(None,'bus') and not(link or fd) and (both or cur.get('end',('',0))[0]!=here[0]) and t['layout']!='departures' else []
            old=next((p for p in L_ if not both or p['end'][1]>=max(p['end'][1] for p in L_)-45),None); old=None if old is cur else old; ruled=False      # Boston 9:00, Washington 6:40 | New York 4:40, Washington 8:35 | Washington 8:50: who has come in two hours before the others only brought cars
            # Seattle 11:30, Portland 8:15, Black Butte 9:18 PM | Spokane 9:30, Portland 7:30 | Sacramento 7:35: the cars from Spokane are in the train already
            if not old and cur and not comes and P['page'].startswith('rail')|bool(cur.get('comes')) and (m_:=cur if cur['by']==way else next((p for p in reversed(pieces) if p['number']==num and p['by']==way and not p['link'] and not p['feed']),cur)) and (m_.get('comes') or P['page'].startswith('rail') and (m_['back'] or m_['went_back'])) and m_['number']==num and m_['by']==way and not m_['link'] and not(link or fd) and way in(None,'bus') and q.get('type')=='depart' and m_['segs'][-1] and m_['segs'][-1][-1].get('type')=='arrive' and m_['end'][0]!=here[0]:
                old=next((p for p in pieces if p is not m_ and p['number']==num and p['by']==way and not p['link'] and not p['feed'] and p.get('end') and p['end'][0]!=m_['end'][0] and any(plain_town(q_['stop'])==m_['end'][0] and q_.get('type')!='arrive' and (int(q_['time'][:2])*60+int(q_['time'][3:])-m_['end'][1])%1440<=180 for g_ in p['segs'] for q_ in g_ if q_.get('time')) and (x['min']-p['end'][1])%1440<=720 and not {plain_town(q_['stop']) for g_ in p['segs'] for q_ in g_}&till_line(L,r)),None)
            if old and cur and cur is not old and not cur['by'] and q.get('type')=='depart' and sum(map(len,cur['segs']))==1 and cur['segs'][-1] and cur['segs'][-1][-1].get('type')=='depart': cur['barred']=True      # Houston ar 7:50 | Galveston lv 5:45 | Houston lv 11:40: what leaves Galveston meets the train, and is none of it
            if old: cur=old; gap=True; fresh=again=comes=False; same=True
            if not same or t['layout']=='departures':
                cur=dict(number=num,by=None if way=='ferry' else way,firm=firm,link=link,mark=None if way=='ferry' else mark,days=over,segs=[],back=back or fresh or waits,went_back=again or back and not fresh and not waits,waits=cur if waits else None,dp=None,feed=fd,barred=barred,again=again,comes=comes); barred=again=comes=False; pieces.append(cur); cur['route']=info[r['line']]['route']; cur['said']=' '.join([info[r['line']]['said'] or '',*(t['uses'].get(z) or (own.get(z) or {}).get('text') or '' for z in [*x.get('signs',[]),*r['stop'].get('marks',[])])]).strip(); gap=True; fresh=False
            if gap: cur['segs'].append([]); gap=False
            if own_ and (cur['days'] in(None,over)): cur['days']=own_; cur['dp']=''.join(x['signs'])
            elif own_ and own_!=cur['days'] and cur['segs'][-1]: q['days_here']=own_
            for y in x.get('also',()): spare.append((dict(q,printed=x['raw'],time=f"{y['min']//60:02}:{y['min']%60:02}",mark=''.join(y.get('signs',[])),also=True),next((m for s in y.get('signs',[]) if (m:=means(s))),{})))      # the other half of a column split in two
            cur['segs'][-1].append(q); cur['end']=(here[0],x['min']); lasts[k_]=x['min']; cur['block']=info[r['line']]['block']
        if spare:
            m_=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); run,alone=[],[]
            for z,(q,m) in enumerate(spare):      # New London 11:29 PM, Springfield 8:55 PM, New Haven 2:20 AM: Springfield is a connection of its own
                after=next((o for o,_ in spare[z+1:]),None); (alone if halves and run and (m_(q)-m_(run[-1][0]))%1440>900 and after and (m_(after)-m_(run[-1][0]))%1440<=900 else run).append((q,m))
            for n_,l in [(pair and pair[2],run),*((None,[a]) for a in alone)]: pieces.append(dict(number=n_,by=None,firm=None,link=next((m['change'] for _,m in l if m.get('change')),'?'),mark=None,days=next((m['days'] for _,m in l if m.get('days')),None),segs=[[q for q,_ in l]],back=False,dp=None,feed=None))
        d=col.get('days'); d=None if d in(None,'-') else means(d).get('days') or SHORT.get(re.sub(r'[^a-z]','',d.lower())) or days_in(d.replace('_',' ')); names_=[(a['text'],beside_rows(rows,a.get('rows'))) for a in of(c,'name')]; numbers=len({p['number'] for p in pieces if not p['by']})
        for p in pieces:      # of the two the shorter one is the connection, whichever comes first
            if o:=p.get('waits'):
                a,b=(sum(map(len,z['segs'])) for z in (o,p))
                if b<=a: p['link']='?'
                elif not o['link']: o['link']='?'; p['back']=o['back']
        for p in pieces:
            if not p['by'] and re.fullmatch(r'(?i)\W*(thru[ _])?bus\W*(@\d+)?',p['number'] or ''): p['number']=None      # the train to a bus is not called Bus
        if first_:
            for p in pieces:
                L_=[q['line'] for g in p['segs'] for q in g]
                if L_ and all(l in first_[1] for l in L_):
                    if len(parts_)==2: p['number']=parts_[0]; p['back']=False
                    else: p['number']=None; p['link']=p['link'] or '?'
                elif L_ and first_[0] in L_:
                    p['back']=False
                    if len(parts_)==2: p['number']=parts_[1]
        for p in pieces:      # Flemington Junction 9:05 | Flemington 9:12, Flemington 8:55 |: two shuttles, each from or to the junction, whose hour stands in the row of the train
            if not(p['feed'] and len(p['feed'])>2) or sum(map(len,p['segs']))!=1: continue
            q=next(q for g in p['segs'] for q in g); k=next((dict(k) for o in pieces if o is not p for g in o['segs'] for k in g if k['line']==p['feed'][2]),None)
            if k: k['joint']=True; k.pop('type',None); m_=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); p['segs']=[[q,k] if (m_(k)-m_(q))%1440<=(m_(q)-m_(k))%1440 else [k,q]]
        for i_,p in enumerate(pieces):      # Duluth 8:20, Wilpen 11:18, and from Wilpen the rows are a bus: the one time at Wilpen is that of the train too
            if not P['book'].startswith('Official Guide') or len([o for o in pieces if o['number']==p['number']])!=2 or not p['number'] or p['by'] or p['link'] or p['feed'] or sum(map(len,p['segs']))!=1: continue
            for o,e in((pieces[i_+1] if i_+1<len(pieces) else None,0),(pieces[i_-1] if i_ else None,-1)):
                if o and o['by']=='bus' and col_by!='bus' and not o['feed'] and o['number']==p['number'] and sum(map(len,o['segs']))>1:
                    q=next(q for g in p['segs'] for q in g); k=dict([q_ for g in o['segs'] for q_ in g][e]); k['joint']=True; k.pop('type',None); k.pop('by',None); p['segs']=[[q,k] if e==0 else [k,q]]; break
        for p in pieces:      # '◆ = Motor coach between New York (Times Square Bus Term.) and Susquehanna Transfer.', beside both of them: the one time at Times Square is that of a bus to the train, not of the train
            if p['by'] or sum(map(len,p['segs']))!=1: continue
            q=next(q for g in p['segs'] for q in g); r_=next((r for r in rows if r['line']==q['line']),None)
            for z in (r_ and r_.get('stop') or {}).get('marks') or ():
                if not any(x['sign']==z and re.match(r'(?i)(?:motor ?)?(?:coach|bus)\b[^.;]* between .+ and ',x['text']) for x in P['signs']+t['signs']): continue
                far=[o for o in rows if o['line']!=q['line'] and z in ((o.get('stop') or {}).get('marks') or ())]; to=[dict(k) for o in pieces if o is not p for g in o['segs'] for k in g if any(k['line']==f['line'] for f in far)]
                if len(far)==1 and to:
                    for k in to[:1]: k['joint']=True; k.pop('type',None); p['segs']=[[q,k] if (k['line']>q['line'])!=bool(up) else [k,q]]; p['by']='bus'; p['number']=None
                    break
        for i_,p in enumerate(pieces):      # Hoboken 4:40, Newark 4:54 | k4:25 Passaic, k4:34, k5:03, k5:23 Rockaway | 5:43 Dover: on Saturdays a train from Passaic meets the Chicagoan at Dover, and that is no Saturday train itself
            if p['by'] or p['link'] or p['feed'] or not p['back'] or not p['number']: continue
            l_=[(g,q) for g in p['segs'] for q in g]; day_=lambda q:means(q['mark']).get('days') if q.get('mark') else None; n_=next((i for i,(_,q) in enumerate(l_) if not day_(q) or day_(q)!=p['days']),len(l_)); m_=lambda q:int(q['time'][:2])*60+int(q['time'][3:])
            if 2<n_<=len(l_) and plain_town(l_[n_-1][1]['stop'])==plain_town(l_[n_-2][1]['stop']): n_-=1      # in Portland at 6:32, and out of it at 7:20: that is the train already
            if n_<2 or n_==len(l_) or any(day_(q)==p['days'] for _,q in l_[n_+1:]): continue
            o=next((o for o in reversed(pieces[:i_]) if o['number']==p['number'] and not(o['by'] or o['link'] or o['feed']) and o['segs'] and o['segs'][-1] and (m_(l_[n_][1])-m_(o['segs'][-1][-1]))%1440<=180 and o['days']!=p['days']),None)
            if not o: continue
            k=dict(l_[n_][1],joint=True); k.pop('type',None); ids={id(q) for _,q in l_[:n_]}; rest=[g for g in ([q for q in g if id(q) not in ids] for g in p['segs']) if g]
            pieces.insert(i_+1,dict(p,segs=rest,back=False,went_back=False,waits=None,days=o['days'],dp=None)); p['segs']=[g for g in ([q for q in g if id(q) in ids] for g in p['segs']) if g]; p['link']='?'; plain_town(k['stop'])==plain_town(p['segs'][-1][-1]['stop']) or p['segs'][-1].append(k)
        for i_ in range(len(pieces)-1,0,-1):      # a block with one time in this column is no bus of its own: it stays with what stands above it
            if pieces[i_].get('again') and sum(map(len,pieces[i_]['segs']))==1: pieces[i_-1]['segs']+=pieces[i_]['segs']; del pieces[i_]
        aside(pieces,info,t['title'])
        guest=lambda p:p['by'] in('bus','ship','air') and p['by']!=col_by      # what stands in the column of a train for its passengers
        main=[p for p in pieces if not p['by'] or p['by']==col_by]; first=None if headed_ else next((p for p in main if p['days']),None)
        # a piece that goes on where another ended (same number, no bus, clock runs on) is the same train
        def carried(o,p):
            """does the train itself go from where the one bus came in to where the other leaves? Los Angeles to Bakersfield, and in the morning Oakland to San Francisco: two buses"""
            if o['by']==col_by: return False
            a,b=plain_town(o['calls'][-1]['stop']),plain_town(p['calls'][0]['stop']); at=lambda l,n:next((i for i,z in enumerate(l) if z==n),None)
            z,v=sorted((o['calls'][-1]['line'],p['calls'][0]['line'])); return a!=b and (o['by']=='bus' and P['book'].startswith('Official Guide') and any(sum(z<q['line']<v for g in m_['segs'] for q in g)>1 for m_ in main) and (min(len(o['calls']),len(p['calls']))>1 or gap_(o)>=180) or any((l:=[plain_town(q['stop']) for s in m_['segs'] for q in s]) and None not in(at(l,a),at(l,b)) and at(l,a)<at(l,b) for m_ in main))      # or Denver to La Junta, and behind the whole way of El Capitan to Los Angeles the bus to Long Beach
        done=[]
        for p in pieces:
            p['calls']=[q for s in p['segs'] for q in s]
            start=int(p['calls'][0]['time'][:2])*60+int(p['calls'][0]['time'][3:]) if p['calls'] else 0; gap_=lambda o:(start-int(o['calls'][-1]['time'][:2])*60-int(o['calls'][-1]['time'][3:]))%1440
            l=[o for o in reversed(done) if o['number']==p['number'] and o['by']==p['by'] and o['mark']==p['mark'] and (p['by']!='bus' or o['route']==p['route'] and not carried(o,p)) and not o['link'] and not p['link'] and not o['feed'] and not p['feed'] and not p['back'] and not p.get('barred') and o['calls'] and gap_(o)<900] if t['layout']!='departures' and p['calls'] else []
            far_off={id(o) for o in l if P['page']>='rail_0080' and flies(o['calls'],p['calls'],gap_(o))}; o=min(l,key=lambda o:(id(o) in far_off,gap_(o)),default=None)      # of several, the one that came in last: No. 25 goes on from Slatington 10:52, not from Jenkintown 8:25, where its passengers from Philadelphia were
            if o and id(o) in far_off and any(v['calls'] and v not in l and v['number']==p['number'] and v['by']==p['by'] and not v['link'] and not v['feed'] and not flies(v['calls'],p['calls'],gap_(v)) for v in done): o=None      # 'Atlanta 7:15 PM, Providence 7:56 PM' is the next day at best, and the cars from New York 4:00 PM are there before
            if o: o['segs']+=p['segs']; o['calls']+=p['calls']; o['days']=o['days'] or p['days']
            else: done.append(p)
        head=None
        def named(p):
            """the name of the column; where it holds several numbers, or several names stand in it, the one beside the times of this train"""
            at=[(max((min(l[1],max(q['line'] for q in o['calls']))-max(l[0],min(q['line'] for q in o['calls']))+1 for o in done if o['calls'] and (o is p or p['number'] and o['number']==p['number'])),default=0) if l else 0,n) for n,l in names_]
            if not at: return None
            if numbers>1 or len(at)>1:
                if best:=max(at,key=lambda z:z[0]) if max(z[0] for z in at)>0 else None: return best[1]
                return next((n for (n,l) in names_ if not l),None)
            return at[0][1]
        def heir(p):
            """does a train with another number than the head of the column have its name as well? If it takes over in the town where the one above it came in, within the hour. No. 643 leaves Toledo at 7:05 below the Cleveland Limited, No. 57, which is in Cleveland at 7:40; and 421 to Columbus is not the Southwestern Limited"""
            if p['by'] or not number or not p['number'] or not p['calls'] or set(re.split(r'[-/@]',p['number']))&set(re.split(r'[-/@]',number)): return True
            if any(l and l[0]<=p['calls'][0]['line']<=l[1] for _,l in names_): return True
            m=lambda q:int(q['time'][:2])*60+int(q['time'][3:]); i=next(k for k,o in enumerate(done) if o is p); meet=lambda a,b:a['calls'] and b['calls'] and plain_town(a['calls'][-1]['stop'])==plain_town(b['calls'][0]['stop']) and (m(b['calls'][0])-m(a['calls'][-1]))%1440<=60
            return any(not o['by'] and o['number']!=p['number'] and (meet(o,p) if k<i else meet(p,o)) for k,o in enumerate(done) if k!=i)
        for p in done:
            name=named(p); over_it=None
            if name and not heir(p): name,over_it=None,name
            for s in p['segs']:
                off=0; prev=None; 
                for q in s:
                    v=int(q['time'][:2])*60+int(q['time'][3:]); off+=prev is not None and v<prev; prev=v
                    if off: q['day_offset']=off
            no_,sg_,kd_,nm_=number__(p['number']); mg_=[means(z) for z in sg_]
            x=dict(number=None if guest(p) else no_,days=p['days'] or d or (first or {}).get('days') or next((m['days'] for m in mg_ if m.get('days')),None),days_printed=p['dp'] or col.get('days'),direction='up' if up else 'down',confidence='high' if sum(bool(q.get('uncertain')) for q in p['calls'])<=.1*len(p['calls']) else 'medium',segments=p['segs'],column=c,at=dict(table=i,column=c,lines=[p['calls'][0]['line'],p['calls'][-1]['line']]))
            if no_!=p['number'] and p['number']: x['head']=p['number']
            if (kd_:=kd_ or next((m['kind'] for m in mg_ if m.get('kind')),None)) and not p['by']:
                for q in p['calls']: q.setdefault('kind',kd_)
            if (tr_:=next((m['traction'] for m in mg_ if m.get('traction')),None)) and not p['by']: x['traction']=tr_
            name=name or nm_ or (None if p['by'] else liner(p['calls'][0]))
            if name and not guest(p): x.update({k:v for k,v in zip(('train_name','about'),train(name)) if v})
            if over_it: x['name_of_column']=over_it
            if p['by']: x['mode']=p['by']
            if p['by']=='bus' and p.get('said'): x['said']=p['said']
            if p['firm'] and (w:=firm_of(p['firm'],base['operator'] or '')): x['operator']=w
            if p['feed']: x['feeder']=p['feed'][1]
            elif p.get('block'): x['line_name']=p['block']
            if p['link']: x['change']=p['link']
            for a in of(c,'note'):
                x.setdefault('notes',[]).append(a['text'])
                if ro_:=re.match(r'(B\. ?& ?O\.|[A-Z][\w.& ]+?) Route \d+\. Through Train',a['text']): x['line']={'B. & O.':'Baltimore & Ohio Railroad'}.get(ro_[1],ro_[1])      # the Reading prints the National Limited in its own table, and says whose it is
                if x['days'] is None and not p['by'] and re.match(r'(?i)(?:runs|operates|(?:will|does) not (?:run|operate)|daily|week.?days?|holidays?|(?:sun|mon|tues|wednes|thurs|fri|satur)days?)\b',a['text']) and not re.search(r'(?i)\b(between|car|sleeper|coach|diner)\b',a['text'].split('.')[0]) and (v:=meaning(a['text']).get('days')): x['days']=v; x['days_from']='note'
            if said.get('traction'): x['traction']=said['traction']
            if (p['back'] or p['feed']) and not p['by'] and not p['link']: x['branch']=True      # the same number again from an earlier town: the other branch of the train, or its connection
            if guest(p) or p['link']: x['meets']=True      # printed inside the column of a train, for its passengers
            elif head is None and not x.get('branch'):
                head=x
                if flags: x['flag_stops_untimed']=flags
            trips.append(x)
        if head: 
            for x in trips[-len(done):]:
                if x.get('meets') or x.get('branch'): x['meets' if 'meets' in x else 'branch']=next(i for i,y in enumerate(trips) if y is head)
    if turned: base['turned']=turned      # columns read against what the file says of the table
    if (said:=in_title(t['title'])):      # 'Week-days, except Holidays. Bus Service.' stands over the whole table
        for x in trips:
            if x['days'] is None: x['days']=said; x['days_from']='title'
    if t['type']=='train' and t['title']:
        no_,nm_,tr_=over_train(t['title']); bare=not any(x['number'] and not x.get('mode') for x in trips)
        for x in trips:
            if x.get('mode') or x.get('change') or not bare and x['number']!=no_: continue
            if no_: x['number']=no_
            if nm_ and not x.get('train_name'): x.update({k:v for k,v in zip(('train_name','about'),train(nm_)) if v})
            if tr_ and not x.get('traction'): x['traction']=tr_
    relay(trips,rows); to_the_train(trips,[r for r in rows if r['type']=='stop']); trips+=between(trips,of)
    counted(trips,rows)
    return base|dict(stops=list(dict.fromkeys(r['stop']['name'] for r in rows if r['type']=='stop')),trips=trips)
def counted(trips,rows):
    """every call with the miles printed beside its town, and by which count: where they begin again with 0, or with less than the first line had, that is another count (forks.py)"""
    at={}; k=0; first=last=None
    for r in rows:
        if r['type']!='stop' or not re.fullmatch(r'\d+(\.\d+)?',m:=str(r['stop'].get('miles') or '')): continue
        m=float(m)
        if first is None: first=m
        elif m<last and m<=first: k+=1; first=m
        at[r['line']]=[k,m]; last=m
    if sum(b[0]==a[0] and b[1]<a[1] for a,b in zip(list(at.values()),list(at.values())[1:])):      # only where they go back is there anything to find out
        for c in (c for x in trips for s in x['segments'] for c in s):
            if c.get('line') in at: c['mi']=at[c['line']]
def begins_(t):
    """the first column of a table with one trip per line is no number, but the town where it begins: the trains of the North Shore Line leave 223 South Wabash at 5:30"""
    l=[r for r in t['rows'] if r['type']=='trip']; return t['layout']=='across' and not re.match(r'(?i)(trip|run|days|steamer|no\b|train|bus|code)',t['columns'][0]['head'].strip()) and sum(r['cells'][0]['t']=='time' for r in l)>.5*len(l)
def across(t,means,of):
    """one trip per line, the towns on top. 'Trip' counts the lines and is no number of a train; 'Trip No.' is one.
    LEAVE NEW YORK Penn. Sta. 3:20 | Hudson Term. 3:00 | Jersey City, H.&M. Sta. 3:03 | Newark 3:36: the tubes are another way to the train, that meets it in Newark; so is what has the sign 'change at Haddonfield' where the train itself leaves from another station of the town. Each is a connection of its own ('change'), with the time of the train where they meet ('joint').
    't500/h530' is one time on Sundays and another on week-days: a trip for each, and what both have in common is not counted twice ('again')."""
    out=[]; H=[]
    for c in t['columns']:
        m=re.match(r'^(?:(leave|arrive|lve|lv|arr|ar)\b\.? *)?(.*)$',c['head'],re.I); n=m[2]; g=re.match(r"((?:[A-Z]{3,}[ -]?)+)(?: (?=[A-Z0-9][\w.]*[a-z.])(.+))?$",n); group=None
        if g:
            group=g[1].strip().title(); n=group if not g[2] else f"{group} ({re.sub(r' *[()]+ *',', ',g[2]).strip(', ')})" if re.search(r'(?i)\b(sta|term|street|st|wharf|broadway)\b',g[2]) and not re.match(r'(?:North|South|East|West) [A-Z]',g[2]) else re.sub(r'\.? Sta\.?$','',g[2]).replace('Phila.','Philadelphia').replace('Phila','Philadelphia').replace('Philadelphiadelphia','Philadelphia')
        H.append(dict(kind=m[1] and ('arrive' if m[1].lower()[0]=='a' else 'depart'),stop=n,group=group if g and g[2] else None,tube=bool(re.search(r'H\. ?& ?M\b|Hudson Term',c['head'])),head=c['head']))
    counted=bool(re.fullmatch(r'(?i)trip',H[0]['head'].strip())); by_days=bool(re.fullmatch(r'(?i)days',H[0]['head'].strip()))      # its first column says on which days
    begins=begins_(t)
    for r in t['rows']:
        if r['type']!='trip': continue
        C=[(h,c,[means(s) for s in c.get('signs',[])]) for h,c in zip(H,r['cells'])][0 if begins else 1:]; runs_=next((m['days'] for g in r['cells'][0].get('signs',[]) if (m:=means(g)).get('days')),None) or days_in(r['cells'][0].get('text') or r['cells'][0]['raw']) if by_days else None; times=[z for z in C if z[1]['t']=='time']; words=[c.get('text') or c['raw'] for h,c,_ in C if c['t'] not in('time','dash','dots','nothing')]
        if not times: continue
        turn=lambda z:next((m['change'] for m in z[2] if m.get('change')),None); side=[z for z in times if turn(z)]; rest=[z for z in times if not turn(z)]
        if side and not any(z[0]['kind']==side[0][0]['kind'] and (z[0]['kind']=='depart' or times.index(z)>=min(map(times.index,side))-1) for z in rest): side,rest=[],times      # the whole trip is by way of that change
        tube=[z for z in rest if z[0]['tube']]
        if tube and len(tube)<len(rest) and any(z[0]['group'] and not z[0]['tube'] and 'York' in z[0]['group'] for z in rest): rest=[z for z in rest if not z[0]['tube']]
        else: tube=[]
        def trips_of(Z,link=None,joint=None):
            """one trip for each half of the divided times"""
            for k in range(max(1+len(z[1].get('also',())) for z in Z)):
                calls=[]; d=None
                for h,c,ms in Z:
                    y=c if not k or k>len(c.get('also',())) else c['also'][k-1]; own=[means(s) for s in y.get('signs',[])] if y is not c else ms; divided=bool(c.get('also'))
                    v=next((m['days'] for m in own if m.get('days')),None); d=v if v and (divided or d is None) else d
                    calls.append(dict(stop=h['stop'],printed=c['raw'],time=f"{y['min']//60:02}:{y['min']%60:02}",line=r['line'],**({'group':h['group']} if h['group'] else {}),**({'type':h['kind']} if h['kind'] else {}),**({'mark':''.join(y['signs'])} if y.get('signs') else {}),**({'also':True} if y is not c else {'again':True} if k else {})))
                if joint:
                    h,c,_=joint[1]; q=dict(stop=h['stop'],printed=c['raw'],time=f"{c['min']//60:02}:{c['min']%60:02}",line=r['line'],type='arrive' if joint[0] else 'depart',joint=True,**({'group':h['group']} if h['group'] else {})); calls=calls+[q] if joint[0] else [q]+calls
                off=0; prev=None; T=[int(q['time'][:2])*60+int(q['time'][3:]) for q in calls]
                for i,q in enumerate(calls):      # 11:50, 12:00 is noon, though 12 stands in the light figures of the morning; so is 12:01 before 1:10 PM
                    if T[i]<60 and (i and 600<=T[i-1]<780 or i+1<len(T) and 720<=T[i+1]<840 and not(i and T[i-1]>1200)): T[i]+=720; q['time']=f"{T[i]//60:02}:{T[i]%60:02}"
                for q in calls:
                    v=int(q['time'][:2])*60+int(q['time'][3:]); off+=prev is not None and v<prev; prev=v
                    if off: q['day_offset']=off
                yield dict(number=None if link or counted or begins or by_days else r['cells'][0]['raw'],days=d or runs_,days_printed=None,direction='down',confidence='high',segments=[calls],column=0,at=dict(table=None,column=None,lines=[r['line']]*2),**({'change':link} if link else {}))
        way=next(filter(None,map(turn,rest)),None) if not side else None; head=len(out); order=[id(z[0]) for z in C]
        for x in trips_of(rest):
            if words: x['about']=' · '.join(words)
            if re.match(r'B ?& ?O\b',x.get('about') or ''): x['line']='Baltimore & Ohio Railroad'      # the Jersey Central's list of all trains to Philadelphia says whose each is
            if way: x['by_change']=way
            out.append(x)
        for Z,link in((side,side and turn(side[0])),(tube,'?')):
            if not Z: continue
            first,last=order.index(id(Z[0][0])),order.index(id(Z[-1][0])); on=next((z for z in rest if order.index(id(z[0]))>last and (z[0]['group']!=Z[0][0]['group'] or not z[0]['group'])),None); off=next((z for z in reversed(rest) if order.index(id(z[0]))<first and (z[0]['group']!=Z[-1][0]['group'] or not z[0]['group'])),None)
            joint=(True,on) if Z[0][0]['kind']=='depart' and on else (False,off) if off else None
            for x in trips_of(Z,link,joint): x['meets']=head; x['days']=x['days'] or out[head]['days']; out.append(x)
    return out
def goes_on(L,row,town,t,right):
    "does the column say further on, below another town, when the train leaves the town it came to? Within twelve hours"
    i=next(i for i,(r,_) in enumerate(L) if r is row)
    return any(x and x['t']=='time' and r['type']=='stop' and plain_town(r['stop']['name'])==town and (r['stop'].get('at_right') if right and 'at_right' in r['stop'] else r['stop'].get('at'))=='lv' and (x['min']-t)%1440<=720 for r,x in L[i+1:])
def till_line(L,row):
    "the towns with a time from here to the next line"
    i=next(i for i,(r,_) in enumerate(L) if r is row); out=set()
    for r,x in L[i:]:
        if r['type']=='stop' and x and x['t']=='time': out.add(plain_town(r['stop']['name']))
        elif r['type']!='stop' and len(out)>1: break
    return out
def out_and_back(cur,town,last,now):
    "Rockland 6:30, Ontonagon 6:55 | Rockland 7:15, Ironwood: the bus goes to Ontonagon and comes back, and the time is right for it"
    l=[(plain_town(q['stop']),int(q['time'][:2])*60+int(q['time'][3:])) for g in cur['segs'] for q in g if q.get('time')]; i=max((i for i,(p,_) in enumerate(l) if p==town),default=None)
    if i is None or last is None: return False
    out=sum((b-a)%1440 for (_,a),(_,b) in zip(l[i:],l[i+1:]))      # San Diego at 9:32 is a day and two minutes after Salt Lake City at 9:30
    return 0<out<=90 and .6*out<=(now-last)%1440<=out+45
TOWNS={}
def places_(n):
    "the large towns of that name (big_towns.txt), of the printed state if there is one"
    if not TOWNS:
        for l in open(Path(__file__).resolve().parent/'big_towns.txt',encoding='utf8'):
            if l[0]!='#': n_,st,*v=l.split(); TOWNS.setdefault(n_,[]).append((int(v[0]),st,float(v[1]),float(v[2])))
    k=re.sub('^st(?=louis|paul|joseph|petersburg)','saint',plain_town(n.split(',')[0])); l=TOWNS.get(k) or TOWNS.get(re.sub('^saint','st',k)) or (); m=re.search(r',\s*([A-Z])[a-z]*\.? ?([A-Z]?)',n); z=[v for v in l if m and m[2] and v[1]==m[1]+m[2]]; return z or l
far_=lambda P,Q:min(1.2*69*((p[2]-q[2])**2+(.78*(p[3]-q[3]))**2)**.5 for p in P for q in Q)
ALIKE={}
def alike_(n):
    "the other towns of that name, small ones (namesakes.txt): Trenton in Missouri, Salamanca in New York"
    if not ALIKE:
        for l in open(Path(__file__).resolve().parent/'namesakes.txt',encoding='utf8'):
            if l[0]!='#' and l.strip(): n_,st,*v=l.split(); ALIKE.setdefault(n_,[]).append((int(v[0]),st,float(v[1]),float(v[2])))
    return ALIKE.get(plain_town(n.split(',')[0])) or []
def which_(l,i):
    "which town of that name the i-th stop of a piece is: the one nearest to its neighbours; of a stop that stands alone the large city, or else any"
    c=[*places_(n:=l[i]['stop']),*(() if re.search(r',\s*[A-Z][a-z]*\.? ?[A-Z]?',n) else alike_(n))]
    if len(c)<2: return c
    k=[w for q in l[max(0,i-3):i+4] if plain_town(q['stop'])!=plain_town(n) for w in [[*places_(q['stop']),*alike_(q['stop'])]] if w]
    if k: return [min(c,key=lambda v:sum(far_([v],w) for w in k))]
    return [max(c)] if max(c)[0]>=300000 else c
def flies(l,m,gap):
    "Longview 7:35, Brownsville 8:30: no train gets there in that time, whatever the clocks of the two towns are. Of the stops that one piece ends with and the other begins with"
    a,b=l[-1]['stop'],m[0]['stop']; P,Q=places_(a),places_(b)
    if plain_town(a)==plain_town(b) or not P or not Q or min(max(P),max(Q))[0]<50000: return False
    return all((way:=far_(*w)/1.2)>250 and way>80*(gap+90)/60 for w in ((P,Q),(which_(l,len(l)-1),which_(m,0))))
def days_ride(a,b,gap,way_=()):
    """are two towns as far apart as a train goes in these minutes, 20 or 22 to 75 miles an hour? Only large towns are known (big_towns.txt), by their state where it is printed, or else whichever two of the names are nearest (Springfield and New London are not Missouri and Connecticut)"""
    P,Q=places_(a),places_(b)
    if not P or not Q or min(max(P),max(Q))[0]<50000: return False
    way=far_(P,Q)
    # Buffalo 12:59, New York 9:05, Boston 11:20, Cleveland 7:15: these are towns in two directions, and who is in Boston does not go on to Cleveland
    if (S:=next((l for n in way_ if (l:=places_(n)) and max(l)[0]>=50000),None)) and far_(S,Q)<far_(S,P)+.5*way: return False
    return (20 if way>400 else 22)*(gap-60)/60<=way<=75*(gap+60)/60      # Denver - Salt Lake City is a day with a long wait; from Galveston nobody rides back through Houston to Brownsville
def steady(f):
    "Windows at times refuses a file for a moment (Errno 22): again, and not a page less"
    for i in range(8):
        try: return f()
        except OSError:
            if i==7: raise
            __import__('time').sleep(.2*(i+1))
LINER=re.compile(r'(?i)(?:the )?(electroliner)s?\b')
class Far:
    """signs that another page of the guide explains"""
    def __init__(s): s.by=None
    def __call__(s,P,page,sign):
        if s.by is None:
            s.by={}
            for f in IN.glob('*.json'):
                Q=json.loads(steady(lambda:f.read_text(encoding='utf8')))
                for n in headed(Q,'printed'): s.by[f.stem.split('_')[0],n]=Q
        Q=s.by.get((P['page'].split('_')[0],page)); return next((x['text'] for x in (Q['signs']+[y for t in Q['tables'] for y in t['signs']] if Q else []) if x['sign']==sign),None)
def said_of_clock(P):
    """'Train times in California are "California Daylight Saving" time', over the page or in a note on it -> {'clock': 'CA'} (clocks.page)"""
    L=[h['text'] for h in P['head'] if h['key']=='text']+[s for n in P['notes'] for s in n['text'] if not s.startswith('MISPRINT')]
    return {'clock':k} if (k:=clocks.page(L)) else {}
def page(name,far=Far()):
    P=json.loads(steady(lambda:(IN/f'{name}.json').read_text(encoding='utf8'))); book=name.split('_')[0]; T=[table(P,t,i,far) for i,t in enumerate(P['tables'])]
    for t,b in zip(P['tables'],T):      # 'All Trains Daily except as otherwise noted' over a table, or over the page: what has no sign runs daily
        if any(re.search(r'(?i)\bdaily,? (?:except|unless)(?: as| where)?(?: otherwise)? (?:noted|shown|indicated|specified)',v or '') for v in [t.get('title'),*(h['text'] for h in t['head']),*(a['text'] for a in t['about']),*(h['text'] for h in P['head'])]):
            for x in b['trips']:
                if x['days'] is None: x['days']='daily'; x['days_from']='table'
    for t in T:      # Williams 7:05 PM, Grand Canyon 9:05 | Grand Canyon 8:00 AM, Williams 10:00: in the column of a train that is the bus it leaves with and the one it waits for, and not one that turns round
        for x in t['trips'][:]:
            if x.get('mode')!='bus' or 'meets' not in x: continue
            out=[]
            for g in x['segments']:
                w=[plain_town(q['stop']) for q in g]; cut=next((i for i in range(1,len(w)) if w[i]==w[i-1] and i+1<len(w) and w[i+1] in w[:i-1]),None)
                out.append(g[:cut]); cut and t['trips'].append(dict(x,segments=[g[cut:]]))
            x['segments']=out
    doc=dict(mode='train' if book=='rail' else 'bus',guide='Official Guide of the Railways' if book=='rail' else 'Official Motor Coach Guide',issue='1948-04' if book=='rail' else '1948-07',pdf_page=int(name.split('_')[1]),**({'later':True} if any(re.search(r'(?i)for prior schedules?,? see page',h['text']) for h in P['head']) else {}),sideways=False,masthead=' / '.join(headed(P,'company')),source='baseline',kinds=headed(P,'kind'),**said_of_clock(P),tables=[t for t in T if t['trips']])
    have=Counter((t['line'],r['line'],c['raw']) for t in P['tables'] for r in t['rows'] if r['type'] in('stop','trip') for j,c in enumerate(r.get('cells',[])) if c['t']=='time' and not(r['type']=='trip' and j==0 and not begins_(t)) for _ in range(1+len(c.get('also',())))); got=Counter((P['tables'][int(t['id'].rsplit('_',1)[1])]['line'],q['line'],q['printed']) for t in T for x in t['trips'] if not x.get('every') for s in x['segments'] for q in s if not q.get('again') and not q.get('joint'))
    return doc,have-got,got-have
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); N=sys.argv[1:] or sorted(p.stem for p in IN.glob('*.json')); OUT.mkdir(parents=True,exist_ok=True); C=Counter()
    if len(N)>200:      # all pages: eight parts side by side, 5 seconds instead of 18
        import subprocess,ast; P=[subprocess.Popen([sys.executable,__file__,*N[i::8]],stdout=subprocess.PIPE,stderr=subprocess.STDOUT) for i in range(8)]; bad=0
        for p in P:
            *say,sums=p.communicate()[0].decode('utf8','replace').strip().splitlines(); bad|=p.returncode; print(*say,sep='\n',end='\n' if say else '')
            if sums.startswith('{'): C.update(ast.literal_eval(sums))
            else: print(sums); bad=1
        print(dict(C)); sys.exit(bool(bad))
    for n in N:
        d,lost,more=page(n); steady(lambda:(OUT/f'{n}.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8'))
        X=[x for t in d['tables'] for x in t['trips']]; C.update(pages=1,tables=len(d['tables']),trips=len(X),times=sum(len(s) for x in X for s in x['segments']),buses_beside_trains=sum(x.get('mode')=='bus' and 'meets' in x for x in X),connections=sum('change' in x for x in X),no_days=sum(x['days'] is None for x in X),lost=sum(lost.values()),twice=sum(more.values()))
        if lost or more: print(n,'LOST',dict(list(lost.items())[:5]),'TWICE',dict(list(more.items())[:5]))
        if len(N)<4:
            for t in d['tables']:
                print('\n',t['table'],t['title'],t['effective'],t['timezone'],t['operator'])
                for x in t['trips']: print('  ',x['number'],x.get('mode','train'),x['days'],x['direction'],x.get('operator',''),f"meets {x['meets']}" if 'meets' in x else '',x.get('change',''),' || '.join(' '.join(f"{q['stop'][:14]} {q['time']}{'~' if q.get('by')=='ferry' else ''}" for q in (s if len(s)<5 else s[:2]+s[-2:])) for s in x['segments'])[:230])
    if UNFOUND: print('rows that a kind names and the table has not:',*list(UNFOUND)[:20])
    if left:=[k for k in misprint.UNUSED if k[0].split('/')[0] in N]: print('misprints that no page has:',*left)
    print(dict(C)); sys.exit(bool(C['lost'] or C['twice']))

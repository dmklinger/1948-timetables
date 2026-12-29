"""Whose bus it is. A timetable of the Motor Coach Guide shows the connections of other companies among its own buses: 'Madison, Wis. (3)' in the
names, and below the table '(3) or x-Northland Greyhound Lines'. The rides between such rows are that company's, not the one's whose timetable it is."""
import json,re
from rapidfuzz import fuzz,process
import gazetteer as Z
LEGEND=re.compile(r"\((\d{1,2})\)[^()]{0,14}?[-—–= .:]+\W*((?:(?:Operated by|Via|By)\W+)?[A-Z][\w.&' ,]{2,40}?(?:Lines?|Greyhound|Trailways|Coach(?:es)?|Stages?|Transit|Co|Bus)\b)")
MARK=re.compile(r'\((\d{1,2})\)')
SHORT=[(r'\bTrlwys\b\.?','Trailways '),(r'\bGrey\.\s*','Greyhound '),(r'\bPenn\.\s*','Pennsylvania '),(r'\bW\.\s*Coast\s*','West Coast ')]
bare=lambda s:re.sub(r'[^a-z0-9]','',re.sub(r'(?i)\b(inc|ltd|co|company|corporation|lines?|the|of indiana)\b','',re.sub(r'(?i)^\W*(operated by|via|by|lv|ar|run numbers)\b','',s)).lower())
def legends(page):
    """[(y, mark, company)] of a page, and where its tables begin {number: y}"""
    f=Z.R/f'work/raw/{page}.json'
    if not f.exists(): return [],{}
    text=json.load(open(f,encoding='utf8'))['text']; l=[]
    for x,y,x2,y2,s,*_ in text:
        if re.search(r'\(\d{1,2}\)\W{0,4}[A-Z]',s) and (on:=min((v for v in text if y<v[1]-.4*(y2-y)<y2 and v[0]<x2 and v[2]>x and v[0]<x+40),key=lambda v:v[1],default=None)): s=re.sub(r'-$','',s)+' '*(s[-1]!='-')+on[4]      # a name that goes on in the next line
        for a,b in SHORT: s=re.sub(a,b,s)
        for m in LEGEND.finditer(s):
            b=process.extractOne(bare(m[2]),names(),scorer=fuzz.ratio,score_cutoff=86)
            if b: l.append((y,m[1],b[2]))
    return sorted(l),{re.sub(r'\W','',v[4]):v[1] for v in sorted(text,key=lambda v:v[3]-v[1]) if re.fullmatch(r'\W*\d{1,4}[A-Z]?\W*',v[4])}      # the largest figures are the number of the table
# --- the heading above a timetable -------------------------------------------------------------------------------------------------------
# Several small companies share a page, each with its name in large letters over its own timetables. The list of companies in front of the guide gives only the
# number, without the letter behind it (914A, 916A), and so several companies for one number: the heading decides between them.
FIRM=re.compile(r"(?i)coach|\w*lines?\b|stages?\b|trailways|greyhound|bus|transit|transp|railw|railroad|\bco\b|company|motor|taxi|\bcab\b|trails\b|\br\. ?r\b|\bs\. ?de\b")
NOFIRM=re.compile(r"(?i)^\W*buses\W*$|\b(via|connect\w*|tickets?|fares?|address|daily|between|through|thru|terminals?|de ?luxe|air.?condition\w*|time ?tables?|tables?|leave|arrive|manager|president|routes?|route of|serving|passengers?|baggage|reservations?|see|for|your|travel|call|phone|ride|no change|station|depot|hotel|cafe|note|holidays?|sunday|express|operated|operate|read|part of|affiliated|connecting|bus routes|member|trailways system|frequent|schedules?|now|points?|modern|fast|information|agents?|charter\w*|system)\b|\d{2}|—.*—")
word=lambda s:re.sub(r'[^a-z0-9]','',(s or '').lower())
def headings(text,W):
    """[(y, x0, x1, name)] of the companies printed large, a name on two or three lines joined"""
    h=sorted(v[3]-v[1] for v in text); base=h[len(h)//2]; used=set(); out=[]
    L=sorted(([v[1],v[0],v[2],v[3],re.sub(r'\s+',' ',v[4]).strip()] for v in text if v[3]-v[1]>=1.4*base and v[2]-v[0]>1.2*(v[3]-v[1]) and re.search('[A-Za-z]{2}',v[4]) and not re.fullmatch(r'\W*\d{1,4}\W?[A-Z]?\W*',v[4])),key=lambda v:v[0])
    for a in sorted(L,key=lambda v:v[1]):      # one line read in two pieces: 'INTERNATIONAL' 'TRANSIT, LIMITED'
        b=next((b for b in L if b is not a and b[4] and a[4] and abs(a[0]-b[0])<.35*(a[3]-a[0]) and .75<(b[3]-b[0])/(a[3]-a[0])<1.33 and -.3*(a[3]-a[0])<b[1]-a[2]<.9*(a[3]-a[0])),None)
        if b: b[:]=[min(a[0],b[0]),a[1],b[2],max(a[3],b[3]),a[4]+' '+b[4]]; a[4]=''
    L=sorted((v for v in L if v[4]),key=lambda v:v[0])
    for i,a in enumerate(L):
        if i in used: continue
        n=[a]; used.add(i)
        for j in range(i+1,len(L)):
            b,c=L[j],n[-1]; tall=c[3]-c[0]
            if j not in used and .6*tall<=b[0]-c[0] and b[0]-c[3]<=.35*tall and abs(b[1]+b[2]-c[1]-c[2])<.18*W and .6<(b[3]-b[0])/tall<1.7: n.append(b); used.add(j)
        s=re.sub(r'^\W+|[^\w.)]+$','',re.sub(r'(?<=\w)- (?=[a-z])','',' '.join(v[4] for v in n)))
        if FIRM.search(s) and not NOFIRM.search(s) and len(re.sub('trailways|coach|motor|stages?|bus|service','',core(s)))>1: out.append((n[0][0],min(v[1] for v in n),max(v[2] for v in n),s))
    return out
def spot(t,text):
    """where a table stands: (x of its middle, y), by its title, by its number, or by the first of its towns; and whether number and title stand together"""
    k=word(t.get('title'))[:40]; a=b=None
    if len(k)>8:
        l=max(((fuzz.partial_ratio(k,word(v[4])[:60]) if len(k)>18 else fuzz.ratio(k,word(v[4])[:60]),v) for v in text if len(word(v[4]))>max(8,.6*len(k))),key=lambda z:z[0],default=None)
        if l and l[0]>=88: a=((l[1][0]+l[1][2])/2,l[1][1])
    if t.get('table'):
        l=[v for v in text if word(v[4])==word(t['table']) and v[3]-v[1]>=24]
        if l: v=min(l,key=lambda v:abs((v[0]+v[2])/2-a[0])+abs(v[1]-a[1])) if a else max(l,key=lambda v:v[3]-v[1]); b=((v[0]+v[2])/2,v[1])
    if a or b: return a or b,bool(b and (not a or abs(a[1]-b[1])<160 and abs(a[0]-b[0])<330))
    n=[word(MARK.sub('',c['stop'])) for x in t['trips'][:3] for s in x['segments'] for c in s[:4]]
    l=[v for v in text for s in n if len(s)>5 and s in word(v[4]) and len(word(v[4]))<len(s)+14]
    if l: v=min(l,key=lambda v:v[1]); return ((v[0]+v[2])/2,v[1]),False
def core(s):
    s=bare(s or ''); t=None
    while s!=t: t,s=s,re.sub(r'(?<=...)(inc|ltd|limited|company|corporation|lines?|bus|of indiana)$','',s)
    return s
def like(a,b): a,b=core(a),core(b); return max(fuzz.partial_ratio(a,b) if min(len(a),len(b))>4 else 0,fuzz.ratio(a,b))
def owned(tables,page,st,ops,used=()):
    """a bus table belongs to the company whose name stands above it"""
    f=Z.R/f'work/raw/{page}.json'
    if not f.exists() or not tables: return
    text=json.load(open(f,encoding='utf8'))['text']; W=max(v[2] for v in text); H=headings(text,W); small=300<int(page[4:8])<668; first=lambda s:word((s or '').split()[0]) if s else ''      # in the part of the big systems every page has a heading of its own kind
    for t in tables:
        if t['operator_from']=='eye' or not H or not (a:=spot(t,text)): continue
        (x,y),sure=a; l=[h for h in H if h[0]<=y+12 and (h[1]-.07*W<x<h[2]+.07*W or abs(h[1]+h[2]-W)<.16*W)]
        if not l: continue
        name=l[-1][3]; m=int(re.match(r'\d+',t['table'])[0]) if re.match(r'\d+',t.get('table') or '') else None; was=t['operator'] or ''
        listed=[o['name'] for o in ops if m and o.get('a') and o['a']<=m<=(o['b'] or o['a']) and (o['b'] or o['a'])-o['a']<300]
        if like(name,was)>=80 or first(name)==first(was) and not small: st['as in the list']+=1; continue
        b=next((o for o in listed if like(name,o)>=80),None) or small and (process.extractOne(core(name),{n:core(n) for n in names()},scorer=fuzz.ratio,score_cutoff=86) or process.extractOne(core(name),{n:core(n) for n in used},scorer=fuzz.ratio,score_cutoff=86) or (0,0,None))[2]
        towns=lambda o:sum(len(w)>4 and not FIRM.search(w) and w in word(t.get('title')) for w in map(word,re.split(r'\W+',o)))
        own=next((o for o in [was,*listed] if towns(o)>towns(name)),None)      # Colville-Republic Stage Line: Colville-Republic
        if own: b=own
        elif b and not FIRM.search(b): b=name
        if own: pass
        elif not b and small and not any(like(was,o)>=80 for o in listed) and re.fullmatch(r"(?i)(?!bus|coach|line|motor|stage)[A-Z][\w.']+ (?:[A-Z&][\w.,']* )*(?:Lines?|Stages?|Railroad|Co\.|Company)(?: Co\.)?(?:, inc\.)?",name): b=name      # not in the list, but plain to read
        elif not b:
            st['heading without a listed company']+=1; small and print('  heading not in the list',t['id'],t.get('table'),was[:30],'|',name[:60],'|',(t['title'] or '')[:40]); continue
        elif sure and listed and not any(like(b,o)>=80 for o in listed): st['the number says otherwise']+=1; print('  heading against number',t['id'],t.get('table'),was[:30],'|',b,'|',(t['title'] or '')[:40]); continue
        if like(b,was)>=95: continue
        print('  whose',t['id'],t.get('table'),was[:30],'=>',b,'|',(t['title'] or '')[:40]); t['operator'],t['operator_from']=b,'heading'; st['given to the company above it']+=1
_names={}
def names():
    if not _names: _names.update({o['name']:bare(o['name']) for o in json.load(open(Z.R/'work/operators.json',encoding='utf8')) if len(bare(o['name']))>3})
    return _names
def meaning(tables,page):
    """{table id: {mark: company}}: what stands between a table and the next one counts for it; what the whole page agrees on counts for all"""
    l,at=legends(page); ys=sorted(at[t['table']] for t in tables if t['table'] in at); out={}
    for t in tables:
        of={}; y=at.get(t['table']); end=next((v for v in ys if y is not None and v>y),1e9)
        for k in {k for _,k,_ in l}:
            near=[c for v,q,c in l if q==k and y is not None and y<v<end]; every={c for _,q,c in l if q==k}
            if near: of[k]=near[0]
            elif len(every)==1: of[k]=next(iter(every))
        out[t['id']]=of
    return out
MIN=lambda c:int(c['time'][:2])*60+int(c['time'][3:]) if c.get('time') else None
SYSTEM=lambda c:next((k for k in('greyhound','trailways') if k in (c or '').lower()),None)
def rides(x):
    """the stops of a column, cut where a town stands twice (it arrives and leaves) and where the clock goes back"""
    out=[]
    for s in x['segments']:
        for i,c in enumerate(s):
            p=s[i-1] if i else None; a,b=p and MIN(p),MIN(c)
            if p is None or p['stop']==c['stop'] or (a is not None and b is not None and (b-a)%1440>900): out.append([])
            out[-1].append(c)
    return out
def split(t,of,st):
    """the trips of a table, each with the rides of its own company; those of another one are trips of their own ('line')"""
    out=[]
    for x in t['trips']:
        l=[]
        for r in rides(x):
            k=[of.get(m[1]) for c in (r[0],r[-1]) if (m:=MARK.search(c.get('printed_stop') or c['stop']))]; k=[c for c in k if c]
            who=k[0] if k and len(set(k))==1 and len(r)>1 and bare(k[0])!=bare(t['operator'] or '') else None
            if not k and len(r)==1 and l: who=l[-1][0]      # a stop by itself goes with what stands before it
            wait=(MIN(r[0])-MIN(l[-1][1][-1]))%1440 if l and MIN(r[0]) is not None and MIN(l[-1][1][-1]) is not None else None; on=l and l[-1][1][-1]['stop']==r[0]['stop'] and wait is not None and wait<=30
            # two companies of one system hand their buses over: with half an hour at the most it is the same bus
            if l and (l[-1][0]==who and (who is None and not l[-1][2] or on) or on and SYSTEM(l[-1][0] or t['operator']) and SYSTEM(l[-1][0] or t['operator'])==SYSTEM(who or t['operator'])): l[-1][1]+=r; l[-1][3].append(r)
            else: l.append([who,list(r),False,[r]])
            if who: l[-1][2]=True
        if not any(w for w,*_ in l): out.append(x); continue
        own=[]
        for who,c,_,parts in l:
            if who: out.append({**x,'number':None,'line':who,'segments':parts}); st['rides of another company']+=1; continue
            # its own bus goes on behind the rides of another one only from where it stopped
            if own and own[-1][-1][-1]['stop']==parts[0][0]['stop']: own[-1]+=parts
            else: own.append(parts)
        for p in own:
            if sum(map(len,p))>1: out.append({**x,'segments':p})
        st['columns with rides of others']+=1
    return out

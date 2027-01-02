"""What the wording of a sign or note means. One place for all rules on words; nothing here knows a page.   python tools/meaning.py       lists every wording of the baseline with what was understood

meaning(text) -> {'days': ..., 'stop': flag|receive_only|discharge_only, 'only': days on which the train calls here, 'by': bus|ferry|ship|air, 'firm': ..., 'kind': mixed|motor|diesel|electric|streamliner|freight, 'change': town, 'ignore': True}"""
from datetime import date; import re
W=dict(sun='sun',mon='mon',tue='tue',wed='wed',thu='thu',fri='fri',sat='sat'); ORDER=list(W)[1:]+['sun']; ONE=dict(sun='sunday_only',mon='monday_only',tue='tuesday_only',wed='wednesday_only',thu='thursday_only',fri='friday_only',sat='saturday_only')
DAYW=re.compile(r'(?i)\b(sun|mon|tues?|wed(?:nes)?|thur?s?|fri|sat(?:ur)?)(?:day)?s?\b\.?'); IGNORE=re.compile(r'(?i)^(coupon|telegraph|agency|non-agency|meals?\b|rail.?auto|no checked|does not carry baggage|baggage|\? not explained|complimentary)')
def named(s): return [x for x in ORDER if x in {m[1][:3].lower() for m in DAYW.finditer(s)}]
LONG=[(re.compile(r'(?i)(?<![a-z])'+a+r'(?![a-z])\.?'),b) for a,b in (('sats?','Saturday'),('suns?','Sunday'),('mons?','Monday'),('tues?','Tuesday'),('weds?','Wednesday'),('thu(?:rs?)?','Thursday'),('fri','Friday'),('hols?','holidays'),(r'exc?(?=\.? (?:mon|tue|wed|thu|fri|sat|sun|hol))','except'),('incl?','inclusive'))]
def spell(t):
    """'daily, ex. Sat. and Sun.': the days in full, so that the full stop of "Sat." is not taken for the end of the sentence"""
    for a,b in LONG: t=a.sub(b,t)
    return t
def days(s):
    if re.match(r'(?i)\W*example\b',s or ''): return None      # 'Example Monday': a sample trip told by its days, and no train of Mondays: the Texas Special
    s=spell(s)
    """'Daily, except Saturday and Sunday' -> 'mon_tue_wed_thu_fri'"""
    s=re.sub(r'\s+',' ',re.sub(r'(?i)\(except as (?:noted|shown)\.?\)\.?','',s)).strip(' .').lower(); hol='holiday' in s
    if m:=re.search(r'\bexcept(?:ing)?\b(.*)',s):
        d=named(m[1].split(';')[0]); 
        if not d and (w:=s[:m.start()].strip(' ,')) and (named(w) or re.search(r'week.?day',w)) and not hol: return days(w)      # 'Week-days, except February 23'
        if not d: return 'daily' if not hol else 'except_sunday_holidays' if re.search(r'week.?day',s) else 'except_holidays'
        if d==['sun']: return 'except_sunday_holidays' if hol else 'except_sunday'
        if re.search(r'week.?days?\b.*except',s) and 'sun' not in d: d=[*d,'sun']      # week-days are Monday to Saturday
        return 'except_'+dict(sat='saturday',mon='monday',tue='tuesday',wed='wednesday',thu='thursday',fri='friday')[d[0]] if len(d)==1 else '_'.join(x for x in ORDER if x not in d)
    if re.match(r'daily\b',s) or s=='dly': return 'daily'
    if re.match(r'(holidays?)( only)?$',s): return 'holidays_only'
    if m:=re.search(r'(mon\w*)\.? (?:to|thru|through|-) (fri|sat)\w*',s): return 'mon_tue_wed_thu_fri' if m[2]=='fri' else 'except_sunday'
    if re.search(r'week.?days?\b',s): return 'mon_tue_wed_thu_fri' if re.search(r'except sat',s) else 'except_sunday'
    d=named(s)
    if d==['sun']: return 'sundays_holidays' if hol else 'sunday_only'
    if len(d)==1: return ONE[d[0]]
    if d==['sat','sun']: return 'saturdays_sundays'
    return '_'.join(d) or None
SHORT={'dly':'daily','daily':'daily','exs':'except_sunday','exsu':'except_sunday','exsun':'except_sunday','exsh':'except_sunday_holidays','so':'sunday_only','sun':'sunday_only','su':'sunday_only','wk':'except_sunday','sat':'saturday_only','sato':'saturday_only','sh':'sundays_holidays','ssh':'sundays_holidays','ss':'saturdays_sundays','exsat':'except_saturday','exss':'mon_tue_wed_thu_fri','mon':'monday_only','fri':'friday_only'}
STAR={'*':'daily','†':'except_sunday','‡':'except_saturday','§':'sunday_only','¶':'except_monday'}
HOLY=re.compile(r"(?i)\b(new year|washington's birth|memorial|independence|labor day|thanksgiving|christmas)"); DATED=re.compile(r'(?i)\b(sun|mon|tues|wednes|thurs|fri|satur)day,? (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d+)')
def dated(m):
    day=['mon','tues','wednes','thurs','fri','satur','sun'].index(m[1].lower()); mon='jan feb mar apr may jun jul aug sep oct nov dec'.split().index(m[2].lower())+1
    return '' if any(date(y,mon,min(int(m[3]),[31,28,31,30,31,30,31,31,30,31,30,31][mon-1])).weekday()==day for y in(1947,1948)) else m[0]      # 'Friday, November 28' is one day of the year, not every Friday
STOPS=r'(?:stops?|flag|will not stop|do(?:es)? not stop|denotes train stops)'
KNOWN=None
SHORTS={r'\bLtd\b\.?':'Limited',r'\bSan Fran\b\.?':'San Francisco',r'\bLos Ang\b\.?':'Los Angeles',r'\bExp\b\.?(?=$|[.,-]|\s)':'Express',r'\bSpl\b\.?':'Special',r'\bAdv\.':'Advance',r'\bComm?\. (?=Vanderbilt)':'Commodore ',r'\bNew Orl\b\.?':'New Orleans',r'\bPan\. ':'Panama ',r'\bColo\. ':'Colorado ',r'\bFla\. ':'Florida ',r'^Nos?\. [\d-]+, ':'',r'\bK\. ?C\.(?=-| )':'Kansas City',r'(?<=Eagle) Streamliner(?=\.?$|\. )':'. Streamliner'}
SAYS=re.compile(r"(?i)^(?:the )?(?:diesel|all[- ]coach|all[- ]pullman|all seats|reclining|stream-?lined|motor-?powered|last trip|coach streamliner|buffet|dining car|sleeping car|see note|steam to|streamliner beyond|daily)\b")      # 'Diesel-Powered between Valdosta and Cincinnati. Florida Sunbeam.': words about the train may stand before its name
NOTRAIN=re.compile(r"(?i)^(st'?mliner|stream ?liner?(?:d)?( train)?( (?:from|to) .*)?|(pas\w*|mail|express|exp|baggage|and|mixed|motor|local|coach\w*|sleep\w*|daily|train|car|cars|only|limited|accommodation|freight|fht|[,.& ])+|[^a-z]*)$")
def train(text):
    """The name printed over a column or beside it -> (name, what else stands there): 'The Tennessean. Streamlined Train. Diesel-Powered' -> ('Tennessean', 'Streamlined Train. Diesel-Powered'). One spelling for each train: no article, no capitals throughout, no full stop.
    'Streamliner, City of San Francisco No. 102. Extra Fare' is the City of San Francisco, and 'Passenger, Mail and Express' is no name."""
    global KNOWN
    if KNOWN is None:
        import json; from pathlib import Path; f=Path(__file__).resolve().parents[1]/'work/names.json'; KNOWN={letters(n):n for n in json.load(open(f,encoding='utf8'))['lexicon']} if f.exists() else {}; KNOWN.update(sanfranciscooverland='San Francisco Overland',fortysecondstexpress='Forty-Second Street Express',greenmountain=KNOWN.get('greenmountainflyer','Green Mountain Flyer'))
    s=re.sub(r'\(printed(?:[^()]|\([^()]*\))*\)','',text or ''); s=re.sub(r'\s*—\s*(?=(?:Coach|Stream|Diesel|All[- ]|Pullman|Motor))','. ',s); s=re.sub(r'(?<=[a-z])(?<!\bNo)(?<!\bNon)(?<!\bSeat)[\s—–-]+(?=(?:(?:Non?[ -])?Extra[ -]Fare|(?:Seat )?Reservations?(?! [a-z])|Reserved Seats)\b)','. ',s); s=re.sub(r'\s*—\s*','-',s); s=re.sub(r'[^\w\s.,;:\'’&()/-]','',s); s=re.sub(r'\s+',' ',s).strip(' .,-'); whole=s; more=[]
    for a,b in SHORTS.items(): s=re.sub(a,b,s)
    s=re.sub(r'\b(St|Ste|Mt|Ft)\.',r'\1~',s); s=re.sub(r'\b([A-Z])\. ?(?=[A-Z]\b)',r'\1~',s); s=re.sub(r'(?<=~[A-Z])\.','~',s); s=re.sub(r'\bE\. (?=Lee)|(?<=^)J\. (?=Pinck)',lambda m:m[0][0]+'~ ',s)
    if (m:=re.match(r'(?i)(?:the )?(stream ?liner?s?)\b[.,]?\s+(?!from|train)(?=\S)',s)): more.append(m[1]); s=s[m.end():]
    if (m:=re.search(r'\s*\(([^)]*)\)?',s)) : more.append(m[1]); s=s[:m.start()]+s[m.end():]
    a,*b=re.split(r'\.(?:\s+|$)|,\s+(?=Extra|Daily|Non|All|Streamliner)|,?\s+(?=(?:Motor|Diesel)-Powered)|\s+(?=See Note\b)',s)
    if SAYS.match(a): i=next((i for i,x in enumerate(b) if x and x.strip() and not SAYS.match(x)),None); a,b=(b[i],[a,*b[:i],*b[i+1:]]) if i is not None else ('',[a,*b])
    more+=[x.strip() for x in b if x and x.strip()]
    if (m:=re.search(r'\s+(?:No\.?\s*)?\d{1,3}$|\s+Nos?$',a)) and not re.search(r'\b400$',a): more.append(m[0].strip()); a=a[:m.start()]
    a=a.replace('~','.').strip(' ,-;'); a=re.sub(r'(?i)^the\s+(?=[a-z]{3})','',a)
    if (m:=re.match(r'(?:The )?((?:[A-Z]\. ?){2,}[A-Z])\b\.?(?:[,.]* +(.*))?$',a)): more+=[m[2]] if m[2] else []; a=' '.join(c+'.' for c in re.findall('[A-Z]',m[1]))      # 'The F.F.V. Washington Section' is the F. F. V.
    if (m:=re.match(r'(.+?)(?:,| from| to) ',a)) and letters(m[1]) in KNOWN: more.append(a[m.end():]); a=m[1]      # 'The Ambassador to Washington, D.C., and Baltimore'
    if re.search(r'\w to [A-Z]',a) or NOTRAIN.match(a) or re.match(r'(?i)(?:coach |reserved )?seats? (?:reserved|coaches)|reserved seat|no coaches|pool train|extra fare|reservations',a) or len(letters(a))<3: return None,whole
    if a.isupper() and not re.match(r'(?:[A-Z]\.){2}',a): a=' '.join(w[:1]+w[1:].lower() for w in a.split()); a=re.sub(r'(?<=.)\b(Of|The|De|And)\b',lambda m:m[0].lower(),a)
    if re.fullmatch(r'(?:[A-Z]\.? ?){2,}',a): a=' '.join(c+'.' for c in re.findall('[A-Z]',a))
    return KNOWN.get(letters(a),a),'. '.join(more).replace('~','.')
def letters(s): return re.sub(r'[^a-z0-9]','',re.sub(r'(?i)^the\s+','',s).lower())
def meaning(text):
    t=spell(re.sub(r'\s+',' ',text or '').strip()); o={}
    t=re.sub(r'(?i),? except runs \w+day,? [a-z]+\.? \d+,? instead of .*$','',t)      # 'Sunday only, except runs Monday, Feb. 23, instead of Sunday, Feb. 22': one week of the year
    if m:=re.match(r"(?is)(.*?\w.*?)\s*(?:[—–]|;)\s*(?:but )?(?:on )?((?:(?:sun|mon|tues|wednes|thurs|fri|satur)days?(?: nights?)?|holidays?|week-?days?|and|,| )+?),? (?:(?:hudson division |the )?connection )?(arrives?|leaves?|runs)\b(?! only)(.*)$",t):      # 'change at Wayne Junction—Sun. and holidays leaves 6 minutes earlier': another time on some days, no word on which days it runs
        o['varies']=dict(days=days(m[2]) or m[2],how=m[3]+m[4]); t=m[1]
    l=t.lower()
    if not l or IGNORE.match(l): return {'ignore':True}
    if re.search(r'temporarily suspended|discontinued',l): o['suspended']=True      # only recorded: the site shows the normal schedule, no trip is dropped or marked for it (a strike, an airport closed for a while)
    if re.search(r'\bferry\b(?! (?:st|terminal|station))',l) and not re.search(r'no ferry|see ferry',l): o['by']='ferry'
    if re.search(r'\b(motor ?coach(?:es)?|bus(?:es)?|motor stage|greyhound|trailways|transit)\b',l) and not re.search(r'no (bus|motor)|\bbus (and taxi )?(service )?(is )?available|buses? leave|coaches leave|from bus|change buses|express buses|time shown|(?<!york \(times square )bus (term|depot|stat)',l): o['by']='bus'      # 'Flag stop; bus available Nahunta to Brunswick': the time is the train's, and the bus goes on from it
    if re.search(r'\bmixed\b',l): o['kind']='mixed'
    elif re.search(r'\b(motor (?:car|train)|rail ?(?:motor|car)|gas.?electric|rail diesel)\b',l): o['kind']='motor'
    elif re.search(r'\bfreight\b',l) and not o.get('by'): o['kind']='local freight' if re.search(r'\bloc(al|\.) (freight|fht)',l) else 'freight'      # not of a bus whose 'checked baggage is handled by local freight train' (Tyler, p. 754)
    for k in('streamline','diesel','electric'):
        if re.search(rf'\b{k}',l) and 'kind' not in o: o.setdefault('traction',[]).append(k.replace('streamline','streamliner'))
    if m:=re.search(r'\b[Cc]hange (?:cars |trains )?at ([A-Z][\w.\' ]+?)(?=[,;.(]| and | to |$)',t): o['change']=m[1].strip()
    elif 'varies' in o and (m:=re.search(r'\. (?:Passengers )?[Cc]hange at ([A-Z][\w\' ]+?)\.',o['varies']['how'])): o['change']=m[1].strip()
    if m:=re.search(r'(?i)time shown (?:is )?(?:for|at) (?:the )?(.+?)(?: station)?\.?$',t): o['station']=m[1]
    if re.match(r'(by |direct |week-day |\w+bound )?(train )?connect(ion|ing)',l): o['connection']=True
    # a time that is another on some days: the trip runs on the others too
    if m:=re.match(r'(?:on |daily,? (?:but )?(?:on )?)?((?:sundays?|saturdays?|week-?days?|mondays?|holidays?|and|only|,| )+?),? ?(arrives?|leav(?:es?|ing)|runs)\b(?! only)(.*)',l):
        o['varies']=dict(days=days(m[1]) or m[1],how=m[2]+m[3]); 
        if re.match(r'daily',l): o['days']='daily'
        elif 'only' in m[1]: o['days']=days(m[1])
        return o
    if re.match(STOPS,l):
        d=days(l.split(' only')[0] if re.search(r' only(?! to)',l) else re.sub(r'.*passengers','',l) if re.search(r'passengers daily',l) else re.sub(r'(signal|notice|to (?:leave|dis|rec|take)).*','',l)) if re.search(r'\bonly\b',l) or 'except' in l else None; no=re.match(r'(will|do(es)?) not',l)
        if m:=re.search(r'(will|do(?:es)?) not stop on (\w+)',l): o['only']='except_'+m[2] if m[2] in('sunday','saturday','monday') else None
        elif d and (DAYW.search(l) or 'holiday' in l): o['only']=d
        on=re.search(r'\b(receive|take|entrain|pick ?up)',l); off=re.search(r'\b(discharge|leave|let off|detrain)',l); o['stop']='receive_only' if on and not off else 'discharge_only' if off and not on else 'flag' if re.search(r'signal|notice|flag',l) else 'limited' if on and off else o.get('stop')
        if not o['stop']: del o['stop']
    elif (m:=re.match(r'(?:(?:will|do|does|is|are) not (?:run|operate|operated|be run|be operated)|not (?:run|operated)|runs not)\b(?: on)?,? ([^.;]*)',DATED.sub(dated,l))) and (named(m[1]) or HOLY.search(m[1])) and not re.search(r'\b(between|to|from|beyond|via|(?:east|west|north|south) of)\b',m[1]): o['days']='except_holidays' if (h:=HOLY.search(m[1])) and not named(m[1][:h.start()]) else days('daily, except '+(m[1][:h.start()] if h else m[1]))
    elif not re.match(r'(on|arrives?|leaves?|runs|also|will not|via|connect)',l):
        d=days(re.split(r'[;.](?= )',t)[0])
        if d and (DAYW.search(l) or 'daily' in l or 'holiday' in l or 'week' in l): o['days']=d
    elif (m:=re.match(r'(?:runs|operates) (.*)',l)) and (d:=days(m[1])): o['days']=d
    if o.get('by')=='bus' and (m:=re.search(r'\b(?:via|by|on) (?:the )?((?:[A-Z][\w.&\'’-]*\.? ?|and |of )+(?:Co\.|Company|Lines?|Coach(?:es)?|Greyhound|Trailways|Transit|Bus|Stages?)(?: (?:Lines?|Co\.|Company))?)|^((?:[A-Z][\w.&\'’-]*\.? ?|and |of )+?)(?: ?(?:motor coach|bus))\b',t)): o['firm']=(m[1] or m[2]).strip()
    return {k:v for k,v in o.items() if v is not None}
def firm(text,owner=''):
    """The company in the words over a bus: 'Via Tamiami Trail Tours' -> 'Tamiami Trail Tours'. None where they name none ('Motor Coach (see Note)') or only the railroad itself ('Reading' on a page of the Reading Railway System)"""
    t=re.sub(r'\s*\((?:see|note)[^)]*\)|^\W*(?:via|by|on)\b\s*(?:the )?|^\(\d+\) *','',text or '',flags=re.I).strip(); t=re.sub(r'(?i)\s+(?:motor ?coach(?:es)?|bus) service\b.*|\s+direct (?:to|from)\b.*','',t).strip(' ,;:')
    if re.fullmatch(r'(?i)\W*(?:(?:motor|coach(?:es)?|bus(?:es)?|daily|via|by|on|service|connection|connecting|sundays?|only|except|and|holidays?|see|note|week-?days?|through|change|co|company|lines?)\b\W*)*',t): return None      # nor 'Bus Co.', a scrap of 'Pittsburgh-Weirton Bus Co.'
    k=lambda v:re.sub(r'^the|[^a-z]','',v.lower().replace('&','and')); return None if owner and k(owner).startswith(k(t)) else t
if __name__=='__main__':
    import glob,json,sys; from collections import Counter; from pathlib import Path
    sys.stdout.reconfigure(encoding='utf8'); C=Counter()
    for f in glob.glob(str(Path(__file__).resolve().parent.parent/'baseline/pages/*.json')):
        for t in json.load(open(f,encoding='utf8'))['tables']: C.update(v for v in t['uses'].values() if v)
    for v,n in C.most_common():
        m=meaning(v)
        if m!={'ignore':True}: print(f'{n:3} {"      " if m else "??    "}{v[:120]}  ->  '+', '.join(f'{k}={x}' for k,x in m.items()))

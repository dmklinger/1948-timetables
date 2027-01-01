"""Stations inside the big cities: read from the printed name when it is there, otherwise the one the railroad normally used in 1948.
The second kind comes from general railroad history, not from the Guide, and the site marks it with an asterisk."""
import re
from pathlib import Path
from rapidfuzz import fuzz
# city: [(pattern in the printed name, station)]; railroad initials printed after the city count too
P={
('Chicago','IL'):[(r'la ?sal',"LaSalle Street Station"),(r'dearb',"Dearborn Station"),(r'gr\w*d?\W*cent|\bgd\W*cent|\bg\W*c\W',"Grand Central Station"),(r'randol',"Randolph Street Station"),(r'van ?bur',"Van Buren Street"),(r'roose?v',"Central Station"),(r'hyde ?p',"Hyde Park – 53rd Street"),(r'kensing',"Kensington"),(r'63\w* ?s',"63rd Street – Woodlawn"),(r'\bun\w*\W*(s|dep)|\bu\W*sta',"Union Station"),(r'north?\W*we?s|c\W*&?\W*n\W*w|no\W*west',"North Western Station"),(r'(?<!d )(?<!d\.)(?<!grand )cent\w*\W*st|i\W*c\W*r|ill\w*\W*cent',"Central Station"),(r'englew',"Englewood"),(r'r\W*i\W*(p|l)|rock i|n\W*y\W*c',"LaSalle Street Station"),(r'a\W*t\W*(&\W*)?s\W*f|santa|c\W*&?\W*e\W*i|erie|monon|wab|g\W*t\W*w',"Dearborn Station"),(r'burl|c\W*b\W*&?\W*q|p\W*r\W*r|penn|milw|c\W*m\W*st|alton|g\W*m',"Union Station"),(r'b\W*&\W*o\b|soo',"Grand Central Station")],
('New York','NY'):[(r'25th\W*st',"125th Street"),(r'138th',"138th Street"),(r'oc[rk]\w*el\w*r\W*cen\w*\W*term',"Rockefeller Center Terminal"),(r'oc[rk]\w*el\w*r\W*cen',"Rockefeller Center"),(r'^\W*\wth a\w+.*\b42\w{0,2} st',"8th Avenue & West 42nd Street"),(r'^\W*\wth a\w+.*\b4\w{1,3} st',"8th Avenue & West 41st Street"),(r'^\W*\wth a\w+.*\b32\w{0,2} st',"8th Avenue & West 32nd Street"),(r'^\W*\wth a\w+.*\b3\w{1,3} st',"8th Avenue & West 34th Street"),(r'33d st',"Hudson Tubes, 33rd Street & 6th Avenue"),(r'g(ran)?d?\W*\w*\W*c[eo]n',"Grand Central Terminal"),(r'p\w*a\W*(\w+\W+)?(st|t)|penn',"Pennsylvania Station"),(r'hud\w*\W*t|^\W*h\W*ter',"Hudson Terminal"),(r'libert|libort|cort[l1]|oortl',"Liberty & Cortlandt Street ferries"),(r'chamb',"Chambers Street ferry"),(r'barcl',"Barclay Street ferry"),(r'christ',"Christopher Street ferry"),(r'times sq',"Times Square Bus Terminal"),(r'42',"42nd Street Station",'Baltimore'),(r'42|4zd',"West 42nd Street ferry"),(r'23d',"West 23rd Street ferry")],
('Boston','MA'):[(r'trinity',"Trinity Place"),(r'hunt\w*ton\W*av',"Huntington Avenue"),(r'back ?b',"Back Bay Station"),(r'\bso\w*\W*st|n\W*y\W*n\W*h|b\W*&\W*a',"South Station"),(r'\b[nh]o\w*\W*st|b\W*&\W*m',"North Station")],
('Philadelphia','PA'):[(r'read\w*\W*t|p\W*&\W*r',"Reading Terminal"),(r'n\w*\W*broad',"North Broad Street"),(r'broad',"Broad Street / Suburban Station"),(r'3[0o]th|penn\w*\W*st',"30th Street Station"),(r'24',"24th & Chestnut Streets"),(r'market|wh[ar]?r?f|whf',"Market Street Wharf"),(r'n\w*\W*phil',"North Philadelphia")],
('Baltimore','MD'):[(r'p\w*a\W*st|penn',"Pennsylvania Station"),(r'[cü]am|camd|cand',"Camden Station"),(r'royal',"Mount Royal Station"),(r'hillen',"Hillen Station"),(r'walb',"Walbrook")],
('Cleveland','OH'):[(r'harvard',"Harvard Avenue"),(r'euclid',"Euclid Avenue"),(r'\bu\w*\W*t',"Union Terminal"),(r'erie',"Erie Station"),(r'p\w*a\W*st|penn|p\W*r\W*r',"Pennsylvania Station")],
('Pittsburgh','PA'):[(r'duquesne',"South Duquesne"),(r'p\W*&?\W*l\W*&?\W*e',"P&LE Station"),(r'penn|p\W*r\W*r',"Pennsylvania Station"),(r'b\W*&?\W*[o0]\b',"B&O Station")],
('Detroit','MI'):[(r'mich\w*\W*cent|n\W*y\W*c',"Michigan Central Station"),(r'fort|wab|c\W*&\W*o',"Fort Street Station"),(r'brush|g\W*t',"Brush Street Station")],
('Montreal','QC'):[(r'bonavent',"Bonaventure Station"),(r'park av',"Park Avenue Station"),(r'wind?\w*\W*st|c\W*p\b|can\w*\W*pac',"Windsor Station"),(r'viger',"Place Viger"),(r'cent\w*\W*st|c\W*n\b',"Central Station")],
('Atlanta','GA'):[(r't[eo]rm',"Terminal Station"),(r'\bun\w*\W*(s|dep)|l\W*&\W*n|n\W*c\W*&?\W*st|a\W*c\W*l',"Union Station"),(r'so\w*\W*ry|a\W*&?\W*w\W*p|c\w*\W*of\W*g|s\W*a\W*l',"Terminal Station")],
('San Francisco','CA'):[(r'm(ar)?k\w*t|ferry|fy\b',"Market Street ferry"),(r'3d|third|3 st|3ost',"Third & Townsend Streets")],
('Buffalo','NY'):[(r'terrace',"Terrace Station"),(r'\bc\w*\W*t|n\W*y\W*c',"Central Terminal"),(r'l\W*v\b|lehigh',"Lehigh Valley Terminal"),(r'd\W*l\W*&?\W*w|lack',"Lackawanna Terminal")],
('Richmond','VA'):[(r'broad|a\W*c\W*l|r\W*f',"Broad Street Station"),(r'mai|s\W*a\W*l|c\W*&\W*o',"Main Street Station"),(r'hull',"Hull Street Station")],
('Seattle','WA'):[(r'king',"King Street Station"),(r'\bun\w*\W*st',"Union Station")],
('Memphis','TN'):[(r'\bun\w*\W*st|l\W*&\W*n|n\W*c\W*&?\W*st|mo\W*pac',"Union Station"),(r'cent\w*\W*st|frisco|c\W*r\W*i',"Central Station")],
('New Orleans','LA'):[(r'\bu\w*\W*st|so\W*pac|s\W*p\b|i\W*c\b',"Union Station"),(r'l\W*&\W*n',"Canal Street (L&N) Station"),(r'so\W*ry|\bterm',"Terminal Station")],
('Houston','TX'):[(r'gr\w*\W*cent|s\W*p\b',"Grand Central Station"),(r'\bun\w*\W*st|i\W*g\W*n|b\W*r\W*i|g\W*c\W*s|g\W*[c0]\W*l',"Union Station")],
('Birmingham','AL'):[(r'l\W*&\W*n',"L&N Station"),(r'\bter',"Terminal Station")],
('Jersey City','NJ'):[(r'jackson',"Jackson Avenue"),(r'exch|p\W*r\W*r|h\W*&\W*m',"Exchange Place"),(r'erie|pavon',"Erie Terminal")],
('Minneapolis','MN'):[(r'milw|c\W*m\W*s',"Milwaukee Road Station"),(r'g\w*t\w*\W*nor|g\W*n\b',"Great Northern Station")],
('Louisville','KY'):[(r'\b[uü]n\w*\W*st',"Union Station"),(r'cent\w*\W*st|7th',"Central Station")],
}
P={k:[(re.compile(a,re.I),b,re.compile(o[0]) if o else None) for a,b,*o in v] for k,v in P.items()}
SOUTH='Atlantic Coast|Seaboard|Southern Railway|Richmond, Fred|Norfolk and W|Chesapeake'
# city: [(railroad, station, a town that must be on the way or '')]: first that fits
U={
('Chicago','IL'):[('North Shore','223 South Wabash Avenue',''),('New York Central','Central Station','Niles|Kalamazoo|Jackson|Ann Arbor|Kankakee|Lafayette|Indianapolis'),('New York Central|Rock Island|New York, Chicago and St','LaSalle Street Station',''),('Santa Fe|Erie Rail|Louisville$|Louisville & N|Indianapolis & Louis|Wabash|Grand Trunk|Eastern Illinois|Lehigh|Canadian Nat','Dearborn Station',''),('Pennsylvania R|Burlington L|Milwaukee|Gulf, Mobile|Northern Pacific|Great Northern','Union Station',''),('Baltimore|Great Western|Sault','Grand Central Station',''),('Chesapeake','Grand Central Station','Grand Rapids|Holland|Benton Harbor'),('Illinois Central','Central Station',''),('South Shore','Randolph Street Station',''),('Aurora','Wells Street Terminal',''),('North Western|Union Pacific','North Western Station','')],
('New York','NY'):[('New Haven|Boston and Maine|Maine Central|Central Vermont|Canadian Nat|Rutland|Bangor','Pennsylvania Station','Newark|Philadelphia|Washington'),('New York Central','West 42nd Street ferry','Weehawken'),('New York Central|New Haven|Delaware and Hudson|Canadian Pac|Boston and Maine|Maine Central|Central Vermont|Canadian Nat|Rutland|Bangor','Grand Central Terminal',''),('Pennsylvania R|Long Island|Lehigh|Louisville & N|of Georgia|Florida East|'+SOUTH,'Pennsylvania Station',''),('Erie Rail','Chambers Street ferry',''),('Lackawanna','Barclay Street ferry',''),('of New Jersey|Reading','Liberty & Cortlandt Street ferries','')],
('Boston','MA'):[('New Haven|New York Central|Pennsylvania R|'+SOUTH,'South Station',''),('Boston and Maine|Maine Central|Central Vermont|Canadian','North Station','')],
('Philadelphia','PA'):[('Pennsylvania-Read','Market Street Wharf',''),('Reading|of New Jersey','Reading Terminal',''),('Baltimore','24th & Chestnut Streets','')],
('Baltimore','MD'):[('Pennsylvania R|'+SOUTH,'Pennsylvania Station',''),('Western Maryland','Hillen Station','')],
('Cleveland','OH'):[('New York Central|New York, Chicago|Baltimore','Union Terminal',''),('Erie Rail','Erie Station',''),('Pennsylvania R','Pennsylvania Station','')],
('Pittsburgh','PA'):[('Pennsylvania R','Pennsylvania Station',''),('New York Central|Lake Erie','P&LE Station','')],
('Detroit','MI'):[('New York Central','Michigan Central Station',''),('Wabash|Pennsylvania R|Chesapeake','Fort Street Station',''),('Canadian Nat|Grand Trunk','Brush Street Station','')],
('Montreal','QC'):[('Canadian Nat|Central Vermont','Central Station',''),('Canadian Pac|New York Central|Delaware and|Napierville','Windsor Station','')],
('Atlanta','GA'):[('Louisville & N|Atlantic Coast|Nashville, Chat|Georgia Railroad','Union Station',''),('Southern Railway|Seaboard|of Georgia|West Point','Terminal Station','')],
('San Francisco','CA'):[('Southern Pac','Third & Townsend Streets','San Jose|Palo Alto|San Mateo|Burlingame|Redwood City'),('Southern Pac|Western Pac','Market Street ferry','Oakland|Berkeley|Richmond|Oakland Pier|Sacramento')],
('Buffalo','NY'):[('New York Central|Pennsylvania R|Hamilton and B','Central Terminal',''),('Lehigh','Lehigh Valley Terminal',''),('Lackawanna','Lackawanna Terminal','')],
('Richmond','VA'):[('Atlantic Coast|Fredericksburg','Broad Street Station',''),('Seaboard|Chesapeake','Main Street Station',''),('Southern Railway','Hull Street Station','')],
('Seattle','WA'):[('Great Northern|Northern Pac','King Street Station',''),('Union Pac|Milwaukee','Union Station','')],
('Memphis','TN'):[('Illinois Central|San Francisco R|Rock Island','Central Station',''),('Louisville & N|Missouri Pac|Southern Railway','Union Station','')],
('New Orleans','LA'):[('Illinois Central|Southern Pac','Union Station',''),('Louisville & N','Canal Street (L&N) Station',''),('Southern Railway','Terminal Station','')],
('Houston','TX'):[('Southern Pac','Grand Central Station',''),('Missouri Pac|Santa Fe|Burlington L|Rock Island','Union Station','')],
('Birmingham','AL'):[('Louisville & N','L&N Station',''),('Southern Railway|San Francisco R|of Georgia|Seaboard|Illinois Central','Terminal Station','')],
('Jersey City','NJ'):[('Pennsylvania R','Exchange Place',''),('Erie Rail','Erie Terminal',''),('of New Jersey|Reading|Baltimore','Central Railroad Terminal','')],
('Minneapolis','MN'):[('Great Northern|Northern Pac|Burlington L|North Western','Great Northern Station',''),('Milwaukee|Rock Island|Sault','Milwaukee Road Station','')],
('Louisville','KY'):[('Louisville & N|Pennsylvania R','Union Station',''),('Illinois Central|Chesapeake|Baltimore|Southern Railway','Central Station','')],
}
U={k:[(re.compile(a),b,re.compile(f'^({c})$') if c else None) for a,b,c in v] for k,v in U.items()}
# stations.txt: town -> [(station, railroads whose trains begin and end there, those whose other trains call there)], and the short names of the railroads
LINES=lambda n:[l for l in Path(__file__).with_name(n).read_text(encoding='utf8').splitlines() if l and l[0]!='#']
NICK={a:b.split(';')[0].strip() for a,b in (l.split(' = ',1) for l in LINES('companies.txt') if ' = ' in l)}
LABEL={}
APART={}      # town -> the stations from which no cars go over to another one there, () for all of them
TWO=set()      # those of the towns where trains at the same minutes in two stations are two trains
for l in LINES('stations.txt'):
    if l[0]=='=': t_,*s_=[z.strip() for z in l.lstrip('=').split('|')]; t_=tuple(t_.rsplit(', ',1)); APART[t_]=[z for z in s_ if z]; TWO|={t_} if l[1]=='=' else set(); continue
    t_,s_,a_,b_=[*(z.strip() for z in l.lstrip('! ').split('|')),''][:4]; b_='' if l[0]=='!' else b_; L_=LABEL.setdefault(tuple(t_.rsplit(', ',1)),[]); o_=next((x for x in L_ if x[0]==s_),None) or L_.append((s_,[],[])) or L_[-1]; o_[1].extend(a_.split()); o_[2].extend(b_.split())
def usual(city,op,end):
    """The station that this railroad has in a town of stations.txt, for a line that prints none: where its trains begin and end, or where the others call"""
    L=LABEL.get(city,()); k=NICK.get(op,op); a,b=(1,2) if end else (2,1)
    return next((s[0] for w in (k,'*') for i in (a,b) for s in L if w in s[i]),None)
def theirs(city,ops,end,now=None,own=None):
    """The station of a train that these railroads run there, one handing it to the other: the one that they share, for the Seaboard takes its trains over from the Richmond, Fredericksburg & Potomac in Main Street, and else that of own, the one whose table it is, or of the last. now: the one it has, which stays if it can, or if stations.txt has nothing about it: North Philadelphia"""
    L=LABEL.get(city,()); at=lambda s,k:k in s[1]+s[2] or '*' in s[1]+s[2] and not any(k in o[1]+o[2] for o in L); all_=[s[0] for s in L if all(at(s,NICK.get(o,o)) for o in ops)]
    return now if now and (now in all_ or not any(now==s[0] for s in L) and not now.startswith('station')) else all_[0] if all_ and len(ops)>1 else usual(city,own if own in ops else ops[-1],end)
FULL=[(re.compile(r'(?i)\b(?:'+a+r')\b\.?'),b) for a,b in (('sta?t?n?|station','station'),('un?|union','union'),('ter?m?|terminal','terminal'),('penna?|pa','pennsylvania'),('av?e?','avenue'),('dep?|d','depot'))]
def plain_(s):
    s=re.sub(r'(?i)\bst\b\.?\W*$','street',s); s=re.sub(r'(?i)\b[a-zá]([1-9á]?)th\b',lambda m:'16th' if m[1] in('á','') else '1'+m[1]+'th',s)
    for r,b in FULL: s=r.sub(b,s)
    return re.sub(r'\W+',' ',s).strip().lower()
def told(city,printed,op):
    """Paterson (Straight St.), Dallas (U.T.): the station of stations.txt that stands in brackets behind the town, or a street there that is none of these"""
    m=re.search(r'\(([^()]{3,})',printed)
    if city not in LABEL or not m or re.fullmatch(r'(?i)\W*(?:[ecmpao0]\W*(?:[sd]\W*)?t|east\w*|cent\w*|mount\w*|pac\w*)\W*(?:time)?\W*',m[1]): return None
    g=plain_(m[1]); k=NICK.get(op,op); near=lambda s:max(fuzz.ratio(g,re.sub(e,'',plain_(re.sub(r' \(.*','',s[0])))) for e in ('$',' (?:terminal|station)$'))
    best=max(LABEL[city],key=lambda s:(near(s),k in s[1]+s[2]))
    if near(best)>=82: return best[0]
    part=[s[0] for s in LABEL[city] if len(g.split())>1 and set(g.split())<=set(re.sub('streets','street',plain_(s[0])).split())]      # San Francisco (Third St.) is Third & Townsend Streets
    if len(part)==1: return part[0]
    return m[1].strip() if re.search(r'(?i)[a-z]{4,}\W+(?:st|street|ave?|avenue|road|rd)\W*$',m[1]) else None
def station(city,printed,op,others):
    """-> (station, usual?) or None. others: names of the towns the train calls at"""
    if city in P and printed:
        s=re.sub(r'(?i)^\W*(?:'+re.escape(city[0]).replace(r'\ ',r'\W*')+r'|phil?l?a\.?(?=\W))\b','',printed)
        if s!=printed or not re.match(r'(?i)\W*'+city[0][:3],printed):
            for r,n,o in P[city]:
                if r.search(s) and (o is None or o.search(op or '')): return n,0
    if printed and (s:=told(city,printed,op)): return s,0
    for r,n,t in U.get(city,()):
        if op and r.search(op) and (t is None or any(t.match(o) for o in others)): return n,1
# where the coaches of the Erie and the Baltimore & Ohio stop in New York, between Jersey City and Midtown. Those of the Erie stop at street corners: by these they are called, both ways, and not by the hotel that one table of page 442 names at one of them
STOPS=[(re.compile('(?i)'+a),b) for a,b in (*((rf'^\W*(?:new york\W*)?8th ave.*\b{n}\w\w? st',f"8th Avenue & West {s} Street") for n,s in ((32,'32nd'),(34,'34th'),(41,'41st'),(42,'42nd'))),(r'rockefeller c\w*\W*term',"Rockefeller Center Terminal"),(r'rockefeller c',"Rockefeller Center"),(r'columbus c',"Columbus Circle"),(r'taft',"Hotels Taft & Victoria"),(r'vanderbilt',"Vanderbilt Hotel"),(r'wanamaker',"Wanamaker's"),(r'hotel lincoln',"Hotel Lincoln"),(r'new yorker',"Hotel New Yorker"),(r'mcalpin',"McAlpin Hotel"),(r'pennsylvania hotel',"Pennsylvania Hotel"),(r'governor clinton',"Hotel Governor Clinton"),(r'42n?d st',"42nd Street Station"))]
def corner(city,printed,op):
    """The stop of a railroad's own coach: what is printed, or at the other end the station where its trains are"""
    if city==NY: return next(((b,0) for r,b in STOPS if r.search(printed or '')),None)
    if city==('Brooklyn','NY'): return ("Washington & Johnson Streets",0) if re.search('(?i)washington',printed or '') else ("Eagle Building",0) if 'Eagle' in (printed or '') else None
    return (s_,1) if (s_:=usual(city,op,True)) else None
# a station printed without its city: (its name, the railroads whose table it is, a state or '', a town that must be near or '', the city)
NY=('New York','NY'); ALONE=[(re.compile(r'(?i)^\W*(?:(?:n[eo]w|arr?|lv)\W+(?:\w{1,5}\W+)?)?(?:'+a+')'),re.compile(b),c,re.compile('(?i)'+d) if d else None,e) for a,b,c,d,e in [
(r'gr(?:an)?d?\W*c[eo]nt','New York Central|New Haven|Delaware and Hudson','NY','',NY),(r'gr(?:an)?d?\W*c[eo]nt','New York Central|New Haven|Delaware and Hudson','','',NY),(r'penn\w*\W*stat','.','NY','',NY),
(r'chambers\W*st|(?:rock|kock)e[ft]e?ll?|ocrejell|[8b]th a[vq]\w*|west (?:42|4[a-z])\w* st|west 23\w* st|[ha]udson\W*(?:term|\()|tubes|(?:foot of )?liberty st|cort[l1]and\w*\W*st|umbus circle|columbus circle|van\w*bil?l?t hotel|van\w*b[il]+t hotel|hotel (?:gov|lincoln|new ?yor|mew yor)|pennsylvania hotel|m[co]\W*alpin hotel|wanamaker|\(?[s5][o0]th st\w* and rock','Erie|Baltimore|Lackawanna|Pennsylvania R|Lehigh|of New Jersey|Reading|Susquehanna|New York Central','','',NY),
(r'.{0,24}?(?:christ\w{0,3}pher|barc[l1]a[yv]|cort[l1]andt)\W*s','Lackawanna|of New Jersey|Reading|Baltimore|Erie|Lehigh','','',NY),
(r'south stat','New Haven|New York Central|Pennsylvania R','','',('Boston','MA')),(r'north stat','Boston and M|Maine Central|Central Vermont','','',('Boston','MA')),
(r'windsor st|place viger|park avenue st','Canadian Pac','','',('Montreal','QC')),(r'bonaventure','Canadian Nat','',r'^(?:sain?t\.?\W*henri|lachine|dorval|turcot)',('Montreal','QC')),
(r'wells st','Chicago Aurora|Aurora & Elgin','','',('Chicago','IL')),(r'penn\w*\W*stat|calvert st','Pennsylvania R','MD','',('Baltimore','MD')),(r'calvert st','Pennsylvania R','','',('Baltimore','MD')),
(r'phila\W*(?:\(|$)|phila\.','.','','',('Philadelphia','PA')),(r'market st\w*\W*(?:wharf|ferry)','Reading|Pennsylvania-R','','',('Philadelphia','PA'))]]
def alone(name,state,op,others):
    """Grand Central Terminal, South Station, Windsor Station: the city, when a railroad prints only the name of its station there. -> (city, state) or None"""
    return next((city for r,o,st,near,city in ALONE if r.match(name) and o.search(op or '') and (not st or st==state) and (state in(None,city[1]) or st) and (not near or any(near.match(n) for n in others))),None)

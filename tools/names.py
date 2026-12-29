"""Named trains. `names.py` collects "No. 19-Lake Shore Limited-Daily." lines from the rail guide's equipment pages into work/names.json;
`names.py vertical` reads lettering printed sideways in the time columns into work/vertical.json. finalize.py matches both against its columns."""
import json,re,glob,sys,os,pathlib
from collections import Counter,defaultdict
from rapidfuzz import fuzz,process
R=pathlib.Path(__file__).resolve().parent.parent; RAW=R/'work/raw'
NUM=r"\d[\dOoIlr]{0,3}[A-Z]?(?:\s*(?:[-–,/&]|and)\s*\d[\dOoIlr]{0,3})*"
A=re.compile(rf"^\W*(?:(?:Trains?[\s.]*)?No[s5]?[.,]?|Trains?)\s*({NUM})\s*[-—–.:,_ ]*\s*[\"“]?((?:The|THE)?\s*[A-Z][A-Za-z.'’&~ ]{{2,44}}?)[\"”]?\W*(?:(?:[-—–.:,;(].*)|$)")
B=re.compile(rf"^\W*[\"“]?((?:The|THE)?\s*[A-Z][A-Za-z.'’&~ ]{{2,44}}?)[\"”]?\W*(?:Trains?\s*)?\bNo[s5]?[.,]?\s*({NUM})\W*(?:$|[-—–(].*)")
JUNK=re.compile(r"(?i)\b(da[il1]+y|sunday|saturday|monday|friday|week|except|only|sleep\w*|coach\w*|cars?|parlor|dining|diner|buffet|cafe|lounge|tables?|tab[a-z]*e?|trains?|tra[il1]n|pool|lock|\w*bound|lv|ar|arr|lve|ry|via|see|from|to|in|on|at|for|with|and|or|runs?|carries|page|stops?|mail route|mine|section|equipment|bedrooms?|compt\w*|d\.? ?r|r\. ?r|branch|division|local\w*|passenger|motor|mixed|street|avenue|office\w*|building|streamlined|returns|central time|connecting|connection|service|first|second|ferry|rail\w*|system|lines?|nickel plate|lackawanna|frisco|erie|northern pacific|great northern|new york central|burlington|air mail)\b(?! (limited|express|special|flyer|zephyr|rocket))|&|\d|\b[A-Z]\.|^\W*(mail|week|coach|north|south|east|west|the|pan|grand|hell)\W*$")
TAIL=r'(EXPRESS|LIMITED|SPECIAL|FLYER|ROCKET|ZEPHYR|EAGLE|HIAWATHA|DAYLIGHT|CHIEF|OWL|MERCURY|COMET|METEOR)'
key=lambda s:re.sub(r'^the','',re.sub('[^a-z]','',s.lower()))
# names of the time that head columns even where the equipment pages do not list them
KNOWN="""Broadway Limited|Twentieth Century Limited|Super Chief|El Capitan|Chief|California Limited|Grand Canyon Limited|Scout|Texas Chief|Oil Flyer|Ranger|Kansas Cityan|Chicagoan|Golden Gate|San Diegan|Navajo|Antelope|City of Los Angeles|City of San Francisco|City of Denver|City of Portland|City of St. Louis|Challenger|Overland Limited|Los Angeles Limited|Pacific Limited|Portland Rose|Empire Builder|Oriental Limited|Western Star|North Coast Limited|Alaskan|Olympian Hiawatha|Morning Hiawatha|Afternoon Hiawatha|Midwest Hiawatha|Pioneer Limited|Columbian|Denver Zephyr|Twin Zephyr|Nebraska Zephyr|Ak-Sar-Ben|Exposition Flyer|Texas Zephyr|Sam Houston Zephyr|Ozark State Zephyr|Mark Twain Zephyr|Zephyr Rocket|Golden State|Imperial|Rocky Mountain Rocket|Corn Belt Rocket|Peoria Rocket|Des Moines Rocket|Twin Star Rocket|Choctaw Rocket|Panama Limited|City of New Orleans|City of Miami|Green Diamond|Louisiane|Seminole|Illini|Daylight|Abraham Lincoln|Ann Rutledge|Alton Limited|Hummer|Rebel|Gulf Coast Rebel|Blue Bird|Banner Blue|Wabash Cannon Ball|Capitol Limited|National Limited|Diplomat|Metropolitan Special|Royal Blue|Shenandoah|Ambassador|Cincinnatian|Fort Pitt|General|Admiral|Trail Blazer|Jeffersonian|Spirit of St. Louis|American|St. Louisan|Penn Texas|Liberty Limited|Red Arrow|Union|South Wind|Congressional|Afternoon Congressional|Morning Congressional|Senator|Colonial|Federal|Patriot|Pilgrim|Quaker|William Penn|Merchants Limited|Yankee Clipper|Gilt Edge|Puritan|Knickerbocker|Commodore Vanderbilt|Lake Shore Limited|Wolverine|Detroiter|Empire State Express|Mohawk|Water Level|Mercury|Twilight Limited|Southwestern Limited|Ohio State Limited|James Whitcomb Riley|Michigan|Chicago Mercury|New England States|Pacemaker|Laurentian|Montreal Limited|Maple Leaf|Black Diamond|John Wilkes|Asa Packer|Star|Phoebe Snow|Lackawanna Limited|Erie Limited|Pacific Express|Atlantic Express|Lake Cities|George Washington|Sportsman|Fast Flying Virginian|Pere Marquette|Powhatan Arrow|Pocahontas|Cavalier|Tennessean|Pelican|Birmingham Special|Crescent|Southerner|Piedmont Limited|Royal Palm|Ponce de Leon|Queen and Crescent|Florida Sunbeam|Kansas City-Florida Special|Silver Meteor|Silver Star|Silver Comet|Orange Blossom Special|Palmland|Camellia|Sunland|Champion|East Coast Champion|West Coast Champion|Havana Special|Florida Special|Miamian|Vacationer|Everglades|Palmetto|Palmetto Limited|Dixie Flagler|Dixie Flyer|Dixie Limited|Dixieland|Southland|Flamingo|Humming Bird|Pan-American|Azalean|Georgian|Sunset Limited|Argonaut|Lark|Morning Daylight|Noon Daylight|San Joaquin Daylight|Coaster|Del Monte|Cascade|Beaver|Klamath|Shasta Daylight|Rogue River|West Coast|Owl|Texas Special|Katy Flyer|Bluebonnet|Katy Limited|Texas Eagle|Colorado Eagle|Missouri River Eagle|Delta Eagle|Louisiana Eagle|Sunshine Special|Scenic Limited|Royal Gorge|Prospector|Mountaineer|Texan|Southerner|Firefly|Meteor|Will Rogers|Kansas Limited|Sunnyland|Memphian|Bluebonnet|Southern Belle|Flying Crow|Mainstreeter|Dominion|Trans-Canada Limited|Continental Limited|Maritime Express|Ocean Limited|Scotian|International Limited|Inter-City Limited|Flying Yankee|Pine Tree|State of Maine|Gull|Kennebec|Bar Harbor Express|East Wind|Minute Man|Montrealer|Washingtonian|Green Mountain Flyer|Mount Royal|Ambassador|Alouette|Red Wing|Connecticut Yankee|North Wind|Sun Queen|Cotton Blossom|Robert E. Lee|Nickel Plate Limited|Thoroughbred|Tippecanoe|Hoosier|Danville Flyer|Whippoorwill|Meadowlark|Laker|Winnipeger|Soo-Dominion|North Western Limited|Viking|Victory|Ashland Limited|Flambeau|Peninsula 400|Twin Cities 400|Capitol 400|Shoreland 400|Valley 400|Kate Shelley 400|Dakota 400|Duluth-Superior Limited|North Shore Limited|San Francisco Challenger|Los Angeles Challenger|Gold Coast|Fast Mail|Badger|Gopher|Internationale|Cascadian|Mohawk Valley|Constitution|Potomac|Arlington|Representative|Executive|Embassy|Gateway|Texas Rocket|Frontenac|Aroostook Flyer|General Pershing Zephyr|Hell Gate Express|General|Forty-Second Street Express|New York Mail|Advance Knickerbocker|Canadian-Niagara|Del-Mar-Va Express|Ohioan|Kentuckian|Peconic Bay Express|Shinnecock Express|Bay Shore Special|Tuxedo|Mountain Express|Southern Tier Express|Aiken-Augusta Special|Advance Midnight Special|Night Diamond|Nancy Hanks|Oklahoman|Texas Triangle|Louisiana Limited|Dixiana|National Parks Special|Centennial State|Tulsan|California Special|Sioux|Marquette|Silver Streak|Pioneer Zephyr|Black Hawk|Afternoon Zephyr|Morning Zephyr|Night Hawk|Ontario Limited|La Salle|Pershing Square|Murray Hill|Paul Revere|Cayuga|Fort Hayes|Legislator"""
# scraps and misreadings seen in the collected list
DROP=set(map(lambda s:re.sub('[^a-z]','',s.lower()),"Passeng|Through Air|Aberdeen|Berth|Bolivar|Bostonto White River Junction|Buffa|Bureau|Bureau Hospital|C Eveland|Campbellton|Central|Charlottetownto Montreal|Chatham|Chicag|Chicagoto Ash Fork|Chicagoto Newton|Chipi|Cleve|Clevelant|Crossing|Dailv|Denver C|Denverto Pueblo|Detroitto Toronto|Diesel|Dixie Terminal|East B|Edisonand the Tennessean|Edmundston|Es Moines|Executiveand Florida Special|Express|Forty|Ft.worth|Great West|Halifax|Harrisburg New|He Hiawatha|Inter|Jackson Hill|Jasper|Kelowna|Knick'bocker Mines|La Juntato Albuquerque|La Salle St|Longlac|Los An|Ly.Janesville|Ly.Savanna|MIAMIANvia A|Manly|Marmarth|Marquette|Mexico City|Midnight|Minne|Mlaml|Mo. Pac|Nekoosa Branc|Newyork Andwashington Express|Nor. Pao. Dock|North Esplanade|Note A|Omahato Belleville|Pacific|Pictou|Pitsburgh|Pittsburgh Night|Plate|Plaza de La Republica|Potomac Andorangeblossom|Rapid City|Reclining|Royal York|San Franciscooverland|Sault Ste|Sherbrooke|Southbqund|Spirit of St|St. Law.Div|Sundayonly|Sundaysandholidays|Sycamore|Ttble|Upstate S|Washingtonandphiladelphia|West B|Winnfield|Alexandrian|Cayuga|Genesee Div|Streamliner|Sundaysonly|Will|Sioux|Star|Union|Michigan|Express".split('|')))
FIX={'newempirebuilder':'Empire Builder','meshreveporter':'Shreveporter','fiwngtrow':'Flying Crow','fiyngcrdw':'Flying Crow','imperii':'Imperial','streamlinergoldenstate':'Golden State','chamjion':'Champion','clicagonightexpress':'Chicago Night Express','cinoinnatilimited':'Cincinnati Limited','colonlal':'Colonial','dayllghtexpress':'Daylight Express','detroitarrow':'Detroit Arrow','goorgian':'Georgian','gultstream':'Gulf Stream','imperia':'Imperial','landocorn':"Land O'Corn",'louislanasunshinespecial':'Louisiana Sunshine Special','memphlan':'Memphian','miamlan':'Miamian','nightdiamond':'Night Diamond','patrlot':'Patriot','philadelphianightexpress':'Philadelphia Night Express','royalpolnciana':'Royal Poinciana','sonator':'Senator','southernsoenio':'Southern Scenic','valleyspeclal':'Valley Special','vellowstonespecial':'Yellowstone Special','westvirginianightexpress':'West Virginia Night Express','westvirginian':'West Virginian','nightdlamond':'Night Diamond'}
def tidy(n):
    n=re.sub(r"\s+",' ',n.replace('~','.')).strip(" .-'"); n=re.sub(r'(?i)^the(?=[A-Z ])\s*','',n) if not re.match(r'(?i)the [a-z]{1,2}$',n) else n
    if n.isupper() or ' ' not in n: n=re.sub(rf'(?i)(?<=[a-z]{{3}}){TAIL}$',lambda m:' '+m[0],n)
    n=re.sub(r"(?<=[a-z])(?=[A-Z])",' ',n); n=re.sub(r'(?i)\blim\.?$','Limited',n)
    n=' '.join(w[:1].upper()+w[1:].lower() if w.isupper() or w.islower() else w for w in n.split()); return re.sub(r'(?<=.)\b(Of|The|De|And)\b',lambda m:m[0].lower(),n)
def digits(s): return [str(int(re.sub('[OoIlr]',lambda m:{'O':'0','o':'0'}.get(m[0],'1'),x))) for x in re.findall(r'\d[\dOoIlr]*',s)]
def groups(s):      # 3, 5 and 7 are trains of their own, and 17-18 a train and its return; 33-47-63 is one number, cars that go on with another train
    G=[digits(g) for g in re.split(r'[,/&]|and',s)]; return [k for g in G if g for k in (['-'.join(g)] if len(g)>1 and all(abs(int(a)-int(b))>1 for a,b in zip(g,g[1:])) else g)]
C=re.compile(rf"^\W*(?:(?:Trains?[\s.]*)?No[s5]?[.,]?|Trains?)\s*({NUM})\s*\((?:(?:The|THE)\s*)?([A-Z][A-Za-z.'’&~ ]{{2,44}})\)")      # Nos. 60, 61, 62 and 63 (Golden Gate) are ...
ALSO={'grandcanyon':'Grand Canyon'}      # also the name of a town: believed in the list only, not over a column
def collect():
    op=defaultdict(Counter)
    for f in glob.glob(str(R/'site-data/t/rail_*.json')):
        for t in json.load(open(f,encoding='utf8')):
            if t['mode']=='train': op[t['source']['pdf_page']][t['operator']]+=len(t['trips'])
    op={p:c.most_common(1)[0][0] for p,c in op.items()}; towns={key(p[0]):p[2] for p in json.load(open(R/'docs/data/places.json',encoding='utf8'))[:900]}
    roads=[(int(l.split(' ',1)[0]),l.split(' ',1)[1].strip()) for l in open(R/'tools/rail_operators.txt',encoding='utf8') if l[0].isdigit()]
    spots={key(p[0]) for p in json.load(open(R/'docs/data/places.json',encoding='utf8')) if len(key(p[0]))>3}; lists=[]
    HEADLINE=re.compile(rf'(?i)^\W*(?:(?:Trains?[\s.]*)?No[s5]?[.,]?|Trains?)\s*({NUM})(?!\w)(?!\s*[.,)]?\s*(?:at|from|to|for|and|in|via|with|on)\b)')
    def ends(s):
        """where the cars of a train run: 'Sleeping Cars..New York toSt.Louis-r2-Section' -> newyork, stlouis; also 'New York-Atlanta-Two' and 'between Cincinnati and New Orleans', which goes both ways"""
        small=lambda w:re.sub('^saint','st',re.sub('[^a-z]','',w.lower())); last=lambda l:max((t for i in range(len(l)-3) if (t:=l[i:]) in spots),key=len,default=None); first=lambda r:max((t for i in range(4,len(r)+1) if (t:=r[:i]) in spots),key=len,default=None)
        if z:=re.search(r'(?i)between\s*(.+?)\s*and\s*(?=[A-Z])(.+)',s): a,b=first(small(z[1])),first(small(z[2])); return [(a,b),(b,a)] if a and b and a!=b else []
        z=re.split(r'\s*to\s*(?=[A-Z])',s,maxsplit=1)
        if len(z)==2: a,b=last(small(z[0])),first(small(z[1])); return [(a,b)] if a and b and a!=b else []
        z=[small(w) for w in re.split('[-–—]',s)]; return [(a,b) for l,r in zip(z,z[1:]) if (a:=last(l)) and (b:=first(r)) and a!=b]
    def title(s):
        s=re.sub(r'\bSt\.\s*','St~ ',s); s=re.sub(r'(?i)\bPan-','Pan~',s); z=A.match(s); nu,n=(z[1],z[2]) if z else (None,None)
        if not z:
            z=B.match(s)
            if z: nu,n=z[2],z[1]
        if not z:
            z=C.match(s)
            if z and key(z[2]) not in know: z=None
            if z: nu,n=z[1],z[2]
        if not z: return None
        n=tidy(n).replace('Pan.','Pan-'); k=key(n); n=FIX.get(k,n); k=key(n)
        return (groups(nu),know.get(k,n),k) if k not in DROP and (k in know or (4<len(k)<34 and not JUNK.search(n) and not towns.get(k,0)>45)) else None
    raw=[]; know={**{key(n):n for n in KNOWN.split('|') if key(n) not in DROP},**ALSO}
    for f in sorted(RAW.glob('rail_*.json')):
        m=re.fullmatch(r'rail_(\d+)(_r)?',f.stem)
        if not m: continue
        p=int(m[1]); o=next((n for q,n in roads[::-1] if q<=p),'-'); o=o if o!='-' else op.get(p) or next((op[q] for q in range(p-1,p-14,-1) if q in op),None)      # the list of a railroad stands before its first timetable: that of the New York Central had been taken for the Rutland's
        d=json.load(open(f,encoding='utf8')); W_=d['size'][0]; H=[]
        for x in sorted(d['text'],key=lambda x:x[1]):
            cx=(x[0]+x[2])/2; h=HEADLINE.match(x[4]) if '..' not in x[4] else None; z=title(x[4])
            if h and (not z or z[2] not in know) and (y:=min((y for y in d['text'] if 0<y[1]-x[1]<=26 and abs((y[0]+y[2])/2-cx)<60),key=lambda y:y[1],default=None)):      # No. 24-The Grand / Canyon-Non Extra Fare
                t=title(re.sub(r'\W+$','',x[4])+' '+re.sub(r'^\W+','',y[4])); z=t if t and t[2] in know and key(re.split(r'[-–—(]',re.sub(r'^\W+','',y[4]))[0]) and not HEADLINE.match(y[4]) else z
                if t and z is t: print('in two lines',o,t[:2])
            if z: raw.append((o,*z))
            if h or z: H.append((cx,x[1],[*(z[0] if z else groups(h[1]))],z and z[2],bool(re.search(r'\d\s*and\s*\d',x[4])),o,set())); lists.append(H[-1])
            else:
                h=next((h for h in H[::-1] if abs(h[0]-cx)<.2*W_ and x[1]-h[1]<.4*W_),None)
                if h: h[6].update(q for a,b in ends(x[4]) for q in ([(a,b),(b,a)] if h[4] else [(a,b)]))
    use=Counter(k for *_,k in raw); lex=dict(know)
    for o,ns,n,k in sorted(raw,key=lambda r:-use[r[3]]):
        if k in lex: continue
        b=process.extractOne(k,lex.keys(),scorer=fuzz.ratio,score_cutoff=90) if len(k)>7 else None
        lex[k]=lex[b[0]] if b else n
    vote=defaultdict(Counter); soft=defaultdict(Counter); alone=defaultdict(set); with_=defaultdict(set)
    for _,_,ns,k,_,o,e in lists:
        for n in ns:
            for d in n.split('-'): (with_ if k and '-' in n else alone if not k and '-' not in n else defaultdict(set))[f'{o}|{d}'].update(e)
    for o,ns,n,k in raw:
        for d in ns:
            vote[f'{o}|{d}'][lex[k]]+=1      # No. 304-400, the Indian Head: these cars, that go on with another train; No. 400 by itself is not the Indian Head
            for q in d.split('-') if '-' in d else (): soft[f'{o}|{q}'][lex[k]]+=1
    for a,c in soft.items():
        if a not in vote and (not alone.get(a) or alone[a]&with_[a]): vote[a]=c      # No. 25 is listed by itself too, to Pittsburgh: it is not the Buffalo Day Express, 25-571
    N={a:c.most_common(1)[0][0] for a,c in vote.items()}
    runs=defaultdict(set); other=defaultdict(set)      # the cars listed under the name, and those of another train of that number: No. 4 is the James Whitcomb Riley, and also a train from Toledo to Charleston
    for _,_,ns,k,_,o,e in lists:
        for d in {q for n in ns for q in [n,*n.split('-')]}: (runs if k and N.get(f'{o}|{d}')==lex.get(k) else other)[f'{o}|{d}'].update(e)
    json.dump(dict(lexicon=sorted(set(lex.values())-set(ALSO.values())),numbers=N,runs={k:sorted(v) for k,v in sorted(runs.items()) if k in N and v},other={k:sorted(v) for k,v in sorted(other.items()) if k in N and v}),open(R/'work/names.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print(len(raw),'lines',len(set(lex.values())),'names',len(N),'numbers'); print(sorted(set(lex.values())-set(know.values())))
# short or everyday words are believed only as the whole heading, never inside other lettering
WEAK={'star','union','general','american','federal','imperial','admiral','commander','senator','owl','arrow','rocket','president','executive','meteor','chief','scout','beaver','rebel','texan','ranger','navajo','pioneer','canadian','central','michigan','mercury','victory','dakota','streamliner','cascade','seneca','niagara','pocahontas','piedmont','seminole','arlington','columbian','dominion','continental'}
def pick(text,lex,whole):
    """the train name in a scrap of lettering"""
    k=key(re.sub(r'(?i)\b(no|nos|train|daily|ex\w*|see|note)\b\W*|\d','',text))
    if len(k)<3: return None
    b=process.extractOne(k,lex.keys(),scorer=fuzz.ratio,score_cutoff=86 if len(k)>5 else 95)
    if b: return lex[b[0]]
    if whole or len(k)<6: return None
    c=[(len(n),r,n) for n,r,_ in process.extract(k,[n for n in lex if len(n)>5 and n not in WEAK and len(n)<=len(k)+1],scorer=fuzz.partial_ratio,score_cutoff=90,limit=6)]
    return lex[max(c)[2]] if c else None
def gaps(stem):
    """(columns with a heading, crops of tall stretches without figures) of one page"""
    sys.path.insert(0,str(R/'tools')); import assemble as A, cv2, numpy as np
    lex={key(n):n for n in json.load(open(R/'work/names.json',encoding='utf8'))['lexicon']}
    m=A.load(stem); T=A.tables(m); P=m['pitch']; head=[]; crops=[]; g=None
    for t in T:
        for c in t['cols']:
            w=c['x']; fig=sorted((x[1]+x[2])/2 for x in c['cells'] if len(x)>6 and x[6]['kind']==0 and x[6]['p']>.6)
            if len(fig)<2: continue
            top=[x for x in m['text'] if w[0]-5<(x[0]+x[2])/2<w[1]+5 and x[2]-x[0]<(w[1]-w[0])+30 and t['y0']-75<(x[1]+x[3])/2<fig[0]-P*.6 and re.search('[A-Za-z]{2}',x[4]) and not re.fullmatch(r'(?i)\W*[ap]\W*m\W*',x[4])]
            top+=[[w[0],x[1],w[1],x[2],x[4]] for x in c['cells'] if (x[1]+x[2])/2<fig[0]-P*.6 and re.search('[A-Za-z]{3}',x[4]) and all(abs((x[1]+x[2]-z[1]-z[3])/2)>P*.5 for z in top)]
            top.sort(key=lambda x:x[1]); words=[x[4] for x in top]
            for a in range(len(words)):      # any run of lines may be the name
                hit=next((n for b in range(len(words),a,-1) if (n:=pick(' '.join(words[a:b]),lex,True))),None)
                if hit: head.append([round(w[0]),round(t['y0']),round(t['y1']),hit,'heading']); break
            ys=[t['y0']]+fig+[t['y1']]
            for a,b in zip(ys,ys[1:]):
                if b-a<P*5.5: continue
                if g is None:
                    f=R/f'work/pages/{stem}.jpeg'
                    if not f.exists(): return head,crops
                    g=cv2.imread(str(f),0)
                y0,y1=int(a+P*.7),int(b-P*.7); im=g[y0:y1,int(w[0])+4:int(w[1])-3]
                if im.size==0 or im.shape[1]<14: continue
                _,b_=cv2.threshold(im,0,1,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU); n,_,st,_=cv2.connectedComponentsWithStats(b_)
                big=[s for s in st[1:] if 7<=max(s[2],s[3])<=30 and s[4]>12]      # letters; leader dots are smaller
                if len(big)<6 or len(big)*9<.2*(y1-y0): continue
                lo,hi=min(s[1] for s in big)-3,max(s[1]+s[3] for s in big)+3; im=im[max(0,lo):hi]
                # one or two lines of lettering side by side
                ink=np.zeros(im.shape[1]); 
                for s in big: ink[s[0]:s[0]+s[2]]+=1
                cut=[(0,im.shape[1])]; mid=[i for i in range(8,len(ink)-8) if ink[i]==0]
                if mid: i=min(mid,key=lambda i:abs(i-len(ink)/2)); cut=[(0,i+1),(i,im.shape[1])]
                for q0,q1 in cut: crops.append((y0,[round(w[0]),round(t['y0']),round(t['y1'])],np.ascontiguousarray(np.rot90(im[:,q0:q1],1))))
    return head,crops
def rundays(lines):
    """The days in a note printed sideways in a train's column: 'Runs Saturday only', 'Will not run Saturday or Sunday', 'Will not run Sunday or May 31 and July 5'. 'No baggage carried Sunday' says nothing of the train."""
    best=(0,None)
    for t in [' '.join(lines),' '.join(lines[::-1]),*lines]:
        t=re.sub(r'[^A-Za-z0-9 ]+',' ',t); t=re.sub(r'\s+',' ',t)
        if len(t)>75 or re.search(r'(?i)baggage|passenger|connect|leaves|receives|motor|steam|stop|table|service|agent|change',t) and not re.search(r'(?i)run',t): continue
        m=re.search(r'(?i)\bn[o0]t? ?r[uo][nec]\b(.*)|daily,? exc?e?p?t(.*)',t); no=bool(m); u=(m[1] or m[2] or '') if m else ''
        if not m: m=re.search(r'(?i)(?<![a-z])r?uns? (?!daily|via).*?\bo[nm]\w*ly|(?<![a-z])s[ua]\w*day ?only|(?<![a-z])r?uns s[ua]\w*day.* and\b.*',t); u=m[0] if m else ''
        w=frozenset(k for k,x in(('sat',r's[ao]t[uo]r'),('sun',r's[uo]nda|sanday|july 5'),('fri','frid')) if re.search('(?i)'+x,u))
        d={(True,frozenset(['sat','sun'])):'mon_tue_wed_thu_fri',(True,frozenset(['sat'])):'except_saturday',(True,frozenset(['sun'])):'except_sunday',(False,frozenset(['sat','sun'])):'saturdays_sundays',(False,frozenset(['sat'])):'saturday_only',(False,frozenset(['sun'])):'sunday_only',(False,frozenset(['fri'])):'friday_only'}.get((no,w))
        if d and len(w)>best[0]: best=(len(w),d)      # of a note in two lines the order is not sure: the one that names more days
    return best[1]
def kindof(lines):
    """'Mixed.', 'Motor to Oelwein', 'Motor / Coach', 'Freight service only' printed sideways in a train's column. A sentence about something else ('Motor bus connection leaves Swastika 10 35') says nothing of the train"""
    t=re.sub(r'[^A-Za-z ]+',' ',' '.join(lines)); t=re.sub(r'\s+',' ',t).strip()
    if len(t)>48 or re.search(r'(?i)connect|convey|honor|depot|city|passenger',t): return
    if re.search(r'(?i)motor coach|coach motor|\bvia .*\bbus\b|bus lines|through bus',t): return 'bus'
    return 'mixed' if re.search(r'(?i)\bmixed',t) else 'motor' if re.search(r'(?i)\bmotor',t) else 'freight' if re.search(r'(?i)freight\w* (service )?on(ly|t)\b',t) else None
def vertical():
    from concurrent.futures import ProcessPoolExecutor; import cv2,time; from read_page import OCR
    N=[f.stem for f in sorted(RAW.glob('rail_*.json'))]; T0=time.time(); lex={key(n):n for n in json.load(open(R/'work/names.json',encoding='utf8'))['lexicon']}
    with ProcessPoolExecutor(14) as e: G=list(e.map(gaps,N,chunksize=8))
    J=[(n,k,im,y) for n,(h,c) in zip(N,G) for y,k,im in c]; print('headings',sum(len(h) for h,_ in G),'crops',len(J),round(time.time()-T0),'s',flush=True)
    ims=[cv2.cvtColor(im,cv2.COLOR_GRAY2BGR) for _,_,im,_ in J]; o=OCR(); X=o.rec(ims+[cv2.rotate(i,cv2.ROTATE_180) for i in ims]); out=defaultdict(list); seen=Counter(); miss=Counter()
    for n,(h,_) in zip(N,G): out[n]+=h
    side={}      # lettering in two lines side by side: the pair may hold one name
    for i,(n,k,_,yy) in enumerate(J):
        a,b=X[i],X[i+len(J)]; d=b[1]>a[1]; t=b if d else a; side.setdefault((n,*k,yy),[]).append((t,d))
    if os.environ.get('SIDE'): json.dump([[n,x,y0,y1,y,[z[0] for z in L]] for (n,x,y0,y1,y),L in side.items()],open(os.environ['SIDE'],'w',encoding='utf8'),ensure_ascii=False,default=float)
    notes=defaultdict(list); [notes[n].append([x,y0,y1,y,d]) for (n,x,y0,y1,y),L in side.items() if (d:=rundays([z[0][0] for z in L]))]; json.dump(notes,open(R/'work/coldays.json','w',encoding='utf8'))      # finalize.py gives them to trains whose days stand nowhere else
    kinds=defaultdict(list); [kinds[n].append([x,y0,y1,y,k]) for (n,x,y0,y1,y),L in side.items() if (k:=kindof([z[0][0] for z in L]))]; json.dump(kinds,open(R/'work/colkinds.json','w',encoding='utf8'))
    for (n,x,y0,y1,_),L in side.items():
        t=[z[0][0] for z in L if z[0][1]>.5]; hit=None
        if len(L)==2 and len(t)==2: hit=pick(' '.join(t[::-1]),lex,True) or pick(' '.join(t),lex,True)
        hit=hit or next((h for z in t if (h:=pick(z,lex,False))),None)
        if hit: out[n].append([x,y0,y1,hit,'sideways']); seen[hit]+=1
        else: miss[' / '.join(t)]+=1
    json.dump({n:v for n,v in out.items() if v},open(R/'work/colnames.json','w',encoding='utf8'),ensure_ascii=False); print('sideways',sum(seen.values()),seen.most_common(60)); print('unmatched',[(a,b) for a,b in miss.most_common(1500) if re.search('[A-Za-z]{4}',a) and not re.search('(?i)run|via|note|baggage|coach|sunday|train|mixed|motor|stop|diesel|daily|seat',a)][:110]); print(round(time.time()-T0),'s')
    print('headings',Counter(x[3] for h,_ in G for x in h).most_common(90))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); sys.path.insert(0,str(R/'tools')); vertical() if sys.argv[1:]==['vertical'] else collect()

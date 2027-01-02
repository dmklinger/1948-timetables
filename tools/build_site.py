"""site-data/ -> docs/data/{places,network}.json for the static website.
Each trip's stops are checked against real coordinates (GeoNames dumps in work/geo): a stop no vehicle could have reached in the printed
time is moved to a same-named town that fits, or left as plain text. Then through segments are joined and repeated printings merged."""
import json,re,sys,math,os
import firms,clocks,misprint,coaches,forks
from functools import lru_cache
from pathlib import Path
from difflib import SequenceMatcher
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from rapidfuzz import fuzz,process
from mend import halves
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stations import station,alone,corner
R=Path(__file__).resolve().parent.parent; OUT=R/os.environ.get('DATA','docs/data')
LANDS=('US','CA','MX','CU','PR')
CA={'01':'AB','02':'BC','03':'MB','04':'NB','07':'NS','08':'ON','09':'PE','10':'QC','11':'SK','05':'NL','12':'YT','13':'NT'}
@lru_cache(None)      # asked for 13 million times, for some 100,000 names
def key(s):
    s=re.sub(r"\(.*?\)|[’'`´]",'',s.lower()); s=re.sub(r'\bste?\b\.?(?=\W*[a-z])','saint ',s); s=re.sub(r'\bft\b\.?','fort',s); s=re.sub(r'\bmt\b\.?','mount',s); s=re.sub(r'\bju?nct?\b\.?|\bjn\b\.?|\bjct\b\.?|\bjet\b\.?','junction',s)
    for a,b in('n','north'),('s','south'),('e','east'),('w','west'): s=re.sub(rf'^{a}\.\s*',b,s)
    for a,b in(r'ave?','avenue'),('rd','road'),('st','street'): s=re.sub(rf'(?<=\w\W)\b{a}\b\W*$',b,s)
    import unicodedata; s=unicodedata.normalize('NFKD',s); return re.sub(r'[^a-z0-9]','',s)
# stops the maps lack
EXTRA=[('Cantic','QC',45.066,-73.349),('Lloydminster','SK',53.28,-109.99,1),('Porquis','ON',48.7,-80.783),('Suspension Bridge','NY',43.108,-79.056),('Macleod','AB',49.717,-113.419,1),('Hanmer','ON',46.65,-80.933),('Rouyn','QC',48.237,-79.023),('Noranda','QC',48.253,-79.03),('Aldermac','QC',48.21,-79.23),('Fort William','ON',48.382,-89.246,1),('Port Arthur','ON',48.434,-89.219,1),('Waterways','AB',56.692,-111.356),('Lac Remi','QC',46.017,-74.767),('Metis Beach','QC',48.669,-68.004),('Bagotville','QC',48.349,-70.888),('Port Alfred','QC',48.333,-70.883),('Isle Maligne','QC',48.58,-71.633),('Montague Junction','PE',46.225,-62.68),('Peakes','PE',46.3,-62.74),('Luzon','NY',41.735,-74.674),('Larrabees Point','VT',43.853,-73.376),('Edmondson','MD',39.294,-76.656),('Frederick Road','MD',39.28,-76.665),('Tennessee Pass','CO',39.364,-106.311),('Balsas','MX',17.998,-99.775,1),('Zitacuaro','MX',19.437,-100.357),('Maravatio','MX',19.892,-100.444),('San Antonio la Junta','MX',19.62,-100.36),('High Bridge','MD',38.988,-76.773),('Angusville','MB',50.736,-101.021),('Jimenez','MX',27.131,-104.924),('Rodriguez Clara','MX',17.993,-95.401),('San Lorenzo','MX',19.47,-98.45),('San Martin','MX',19.284,-98.438),('Los Reyes','MX',19.36,-98.98),('Ozumba','MX',19.039,-98.794),('Cananea','MX',30.982,-110.30),('Del Rio','MX',31.10,-110.17),('Santa Rosalia','MX',27.68,-105.17),('Los Arcos','MX',19.073,-98.256),('San Bartolo','MX',22.304,-100.044),('Valles','MX',21.99,-99.01),('Monterrey','MX',25.67,-100.31),('Tapachula','MX',14.90,-92.27),('Durango','MX',24.02,-104.67),('San Blas','MX',26.08,-108.77),('Moctezuma','MX',30.198,-106.436,'too'),('Mason','KY',38.585,-84.578),('Croton Lake','NY',41.234,-73.802),('Wright Field','OH',39.779,-84.104),('Patterson Field','OH',39.822,-84.040),('White City','NM',32.176,-104.376),('East Paterson','NJ',40.904,-74.119),('Kamp Washington','VA',38.854,-77.324),('Atlantic','MA',42.2755,-71.0300),('Norfolk Downs','MA',42.2703,-71.0245),('Quincy Adams','MA',42.2333,-71.0072),('California Avenue','CA',37.429,-122.142),('Gibson','NY',40.649,-73.701),('North Cairo','IL',37.03,-89.19),('Queen Lane','PA',40.023,-75.178),('Chelten Ave','PA',40.030,-75.181),('125th Street','NY',40.805,-73.939),('138th Street','NY',40.813,-73.930),('52d Street','PA',39.977,-75.226),('49th Street','PA',39.944,-75.217),('North Broad Street','PA',39.992,-75.154),('Columbia Avenue','PA',39.979,-75.150),('Spring Garden Street','PA',39.962,-75.155),('Chestnut Hill','PA',40.081,-75.207),('Van Buren Street','IL',41.877,-87.623),('Roosevelt Road','IL',41.867,-87.619),('Kensington','IL',41.685,-87.612),('Stony Island','IL',41.766,-87.586),('Bridge Junction','LA',29.947,-90.170),('Cameron Junction','MO',39.74,-94.24),('Sandy Point','MD',39.01,-76.40),('Queretaro','MX',20.59,-100.39),('San Antonio','CA',37.41,-122.11)]
land=lambda st:'CA' if st in CA.values() else st if st in('MX','CU','PR') else 'US'
def gaz():
    G=defaultdict(lambda:defaultdict(list)); N={}; old={}; real=defaultdict(dict)
    for c in LANDS:
        for l in open(R/f'work/geo/{c}.txt',encoding='utf8'):
            f=l.split('\t')
            if not(f[6]=='P' or f[7] in('RSTN','RSTP','RSD','RSTNQ') or f[7] in('LCTY','ISL') and c!='CU'): continue
            st=f[10] if c=='US' else CA.get(f[10]) if c=='CA' else c
            if not st: continue
            pop=int(f[14] or 0)
            if c=='MX' and f[7]=='PPLX' and not pop: continue      # the Colonia México in Monterrey has no station, and is not Mexico City
            v=(round(float(f[4]),3),round(float(f[5]),3),pop if f[6]=='P' and f[7]!='PPLX' else 0 if f[6]=='P' else -1)
            real[key(f[1])][st]=max(pop,real[key(f[1])].get(st,0))
            for i,n in enumerate([f[1]]+(f[3].split(',') if c!='US' or pop>50000 else [])):
                k=key(n)
                if len(k)>2 and not(i and k in G[st]): G[st][k].append(v); N.setdefault((k,st),f[1]); i and c=='US' and old.setdefault((k,st),key(f[1]))
    # an old name of a big city is no reason to look for the town there, if a town elsewhere has it to this day: Campbellton is in New Brunswick, and was Fayetteville, North Carolina
    for (k,st),n in old.items():
        if st not in real[k] and max(real[k].values(),default=0)>=2000 and SequenceMatcher(None,k,n).ratio()<.8: G[st].pop(k,None); N.pop((k,st),None)
    for n,st,a,b,*too in EXTRA: G[st][key(n)]=[(a,b,5000)]+G[st][key(n)] if too else [(a,b,0)]; N[key(n),st]=n
    G['ON'].pop(key('Suspension Bridge'),None)      # the station of that name is on the American side
    for st,s in G.items():
        for k,v in s.items():
            v.sort(key=lambda x:-x[2]); s[k]=v[:40]      # nineteen Midways in Tennessee, and the train calls at the last of them
            if v[0][2]>=(1e5 if st=='MX' else 5e5): s[k]=[x for x in v if x[2]>=v[0][2]/100]      # who says Houston means the city, not a hamlet of that name in the same state
    return {a:dict(b) for a,b in G.items()},N
W=r'AL ala|AZ ariz|AR ark|CA calif|CO colo|CT conn|DE del|DC d.?c|FL fla|GA ga|ID ida|IL [il1][l1i]{2}|IN ind|IA [il1]owa|KS kans?|KY ky|LA la|ME me|MD md|MA mass|MI mich|MN minn|MS miss|MO mo|MT mont|NE nebr?|NV nev|NH n\W?h|NJ n\W?j|NM n\W?m|NY n\W?y|NC n\W?c|ND n\W?d|OH [o0](hi[o0].*)?\W*$|OK okla|OR ore|PA pa|RI r\W?i|SC s\W?c|SD s\W?d|TN tenn|TX tex|UT utah|VT vt|VA va(?!l)|WA wash|WV w\W?va|WI wis|WY wyo|ON ont|QC que|MB man|SK sask|AB alta|BC b\W?c|NB n\W?b|NS n\W?s'
look=lambda s:re.sub('[l1|]','i',s).replace('0','o')      # letters the reader mixes up: Okia, lll., 0hio
STX=[(x.split(' ',1)[0],re.compile(look(x.split(' ',1)[1]))) for x in W.split('|')]
STW={look(w):s for s,l in {'OK':'okla','OH':'ohio','TX':'texas','TN':'tenn','PA':'penna','CA':'calif','CO':'colo','MA':'mass','MI':'mich','MN':'minn','MS':'miss','NE':'nebr','AR':'ark','AZ':'ariz','WI':'wisc','WA':'wash','IA':'iowa','CT':'conn','KS':'kans','UT':'utah'}.items() for w in[l]}
ALIAS=[(re.compile(a,re.I),b) for a,b in((r'\be[lit1] ?[rp]a[su][o0]\b',('El Paso','TX')),(r'^\W*phila|broad st.{0,12}sta|30th st|3oth st|reading term',('Philadelphia','PA')),(r"^wash'?t|^washington, ?d",('Washington','DC')),(r'^balto|^baltimore',('Baltimore','MD')),(r'^new york|^now york|grand cent.*term|hud\w*\W*t(erm)?\b.*h|foot (west|cortl|liberty)|penna?\W.*sta.*n\W?y',('New York','NY')),(r"^b'?klyn|^brook-|flatbush av|nostrand av",('Brooklyn','NY')),(r'^o?0maha|^omaha',('Omaha','NE')),(r'^east st\W+lou|^e\W+st\W+lou',('East St. Louis','IL')),(r'^st\W*louis\b',('St. Louis','MO')),(r'^new orleans',('New Orleans','LA')),(r'^\W*washing\W',('Washington','DC')),(r'^\W*lyn\b.*(flat|matb|nostr)|^brook\W',('Brooklyn','NY')))]
RICHMOND=re.compile(r'(?i)^\W*richm')      # has a Broad Street Station too
NYS=('New York','NY'); PH=('Philadelphia','PA')
# stops printed as a bare street or station name in the railroad guide: where they can be. The clock and the map decide between them
BARE=[(re.compile(a,re.I),b) for a,b in((r'^(?!.*chic).*\bgran?d\W*cent(?!er|re|rali|ury)',[NYS,('Houston','TX')]),(r'^\W*terminal\W+sta',[('Atlanta','GA'),('Birmingham','AL'),('Chattanooga','TN'),('Macon','GA'),('Mobile','AL')]),(r'^\W*union\W+sta(tion|\.)?\W*$',[('St. Louis','MO'),('Kansas City','MO'),('Washington','DC'),('Memphis','TN'),('Nashville','TN'),('Chicago','IL'),('Denver','CO'),('Portland','OR'),('Dallas','TX'),('Houston','TX'),('Indianapolis','IN'),('Louisville','KY'),('Little Rock','AR'),('Omaha','NE'),('Columbus','OH'),('Toronto','ON'),('Ogden','UT'),('New Orleans','LA')]),(r'^\W*windsor sta',[('Montreal','QC')]),(r'^\W*central\W+sta(tion|\.)?\W*$',[('Montreal','QC'),('Chicago','IL'),('Havana','CU')]),(r'^\W*calvert sta',[('Baltimore','MD')]),(r'^\W*ton sta',[('Washington','DC')]),(r'^\W*[vy]ork penn',[NYS]),(r"^\W*[br]r?(oa|')d st\W+su",[PH]),(r'\b.{0,3}[2z][5gs]?\w?th\W*(st|street)|^12.{0,3}th s',[('125th Street','NY')]),(r'138 ?th',[('138th Street','NY')]),(r'^\W*(52d|fifty.second)',[('52d Street','PA')]),(r'^\W*49th s',[('49th Street','PA')]),(r'^\W*n\w*\W*broad',[('North Broad Street','PA')]),(r'^\W*columbia .v',[('Columbia Avenue','PA')]),(r'spring gard',[('Spring Garden Street','PA')]),(r'^\W*van buren s',[('Van Buren Street','IL')]),(r'^\W*roosev\w*\W*r',[('Roosevelt Road','IL')]),(r'^\W*randolph\W*(st.*)?$',[('Chicago','IL')]),
 (r'chambers|^\W*lib[eo]rt.*(c|o)ort|barclay s|christoph|hud\w*\W+t|^\W*g(ran)?d\W*cen|42d\W*s|^\W*new.?[vy]?ork',[NYS]),(r'^\W*penn?\w*\W*st|^\W*pa\W+st',[NYS,PH,('Baltimore','MD'),('Pittsburgh','PA'),('Newark','NJ')]),(r'^\W*broad\W*s',[PH,('Richmond','VA')]),(r'^\W*(east )?ferry s|market s\w*\W*(wh|f)|reading t',[PH]),(r'^\W*(so\w*\W*sta|back bay)|^\W*no\w*\W*sta',[('Boston','MA')]),(r'^\W*windsor s',[('Montreal','QC')]))]
JUNK=re.compile(r'(?i)^\W*$|stations?\b\W*$(?<!\w station)|\[|\]|arrive|leave(?!n)|continued on|\btime\b|run n|19[34]\d|^\W*(jan|febr)uary\W*$|^\W*(march|april|june|july|august|(septem|octo|novem|decem)ber)\W*$|^\W*\d*\W*$|^.{0,2}$|except|daily|holiday|passengers')
def digits(s):
    """Numbers read into a name: 'A8kin' -> Askin, '40akland' -> Oakland, 'Ada4' -> Ada. Streets, corners and highway numbers keep theirs."""
    if not re.search(r'\d',s) or re.search(r'(?i)&|\b(street|sts?\W*$|ave|blvd|jct|j[eo]t|junc|highway|hwy|roads?|route|u\.? ?s\.?|wabash)\b',s): return s
    s=re.sub(r'(?i)^\W*\d*[1il]v\b\W+(?=[a-z]{3})|(?<=[a-z]{2})\d*(lv|1v)\W*\d*$','',s)
    if re.match(r'4([a-z]|[01][a-z]{3})',s) and not re.match(r'4(1st|th)\b',s): s=s[1:]      # a reference mark
    s=re.sub(r'^0(?=[a-z]{2})','O',s); s=re.sub(r'^1(?=[nmst][a-z]{3})','I',s)
    for d,l in(('8','s'),('5','s'),('0','o'),('1','l')): s=re.sub(rf'(?<=[A-Za-z]){d}(?=[a-z]{{2}})',l,s)
    return re.sub(r'(?<=[a-z]{2})\d{1,4}\W*$','',re.sub(r'\bE1 ?(?=[A-Z][a-z])','El ',s))
@lru_cache(None)
def plain(s):
    import unicodedata; s=re.sub(r'^\W*(I|l|E|EI|Fl|Il) ?Paso\b','El Paso',digits(s)); s=''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))
    s=re.sub(r'(?i)^\W*(l[ij]+ve?|[1il]v|[1il]ve)\s*\.\s*(?=[a-z]{3})|(?<=[a-z])\s*\([PMCE]\. ?T\.\)\W*$','',s); s=re.sub(r'\bColo\. ?Sp(gs|rings)\b\.?','Colorado Springs',s); s=re.sub(r'\bNew ?[YyVv][aeo]rk(?![a-z])','New York',s)      # 'Live. San Francisco (P. T.)'
    s=re.sub(r"(?i)\bgov'?t\b\.?",'Government',s.replace('’',"'")); s=re.sub(r'(?<=[a-z]),\s*[a-z]\s+(?=(Tenn|Okla|Ala|Ark|Miss|Tex|Ind|Ill|Ky|Va|Ga|Fla|Pa|Mo|Wis|Minn|Mich|Colo|Kan|Neb|Cal|Ore|Wash|Mont|Wyo|Ohio|Iowa|Ia|La|N|S)\b)',', ',s)      # 'Columbia, t Tenn'
    s=re.sub(r'(?i)(?<=\bjn)\W*z?a{1,2}r?\W*$','',s)      # 'White River Jn.zaar'
    s=re.sub(r'(?i)(?<=\d(?:st|nd|rd|th) )(st|ave?)\W*(ar|lv)\W*$',r'\1',re.sub(r'(?i)\b(ave|avenue|street)(ar|lv)\W*$',r'\1',s))      # '203 w. 41st star', 'Amsterdam Avear'
    return re.sub(r'(?i)^\W*\d*\W*(ar|lv|br|tv|kr|iv)\s*[\^*_|]+\W*(?=[a-z]{2})|^\W*[\w.]{1,3}\W*\^\W*(?=[a-z]{3})|^\W*\d+\W*(ar|lv)\b\W*(?=[a-z]{3})','',s)      # 'Br^Dubuque', '745lv Augusta'
@lru_cache(None)
def unglued(s):
    """'Ast. Elmo', 'Lyst. Louis', 'Aramt. Holly', 'AVisalia Airport', 'Jet. Hy. 194': "Ar" or "Lv" has run into the name, or an e stands for the c of Jct."""
    s=re.sub(r'^(?i:ar?a?|l[vy]?|t)(?=(?i:st|mt|ft)\. ?[A-Za-z][a-z]{2})|^A(?=[A-Z][a-z]{2})|^(?:Ar|Lv)(?=the [A-Za-z])','',re.sub(r'^8(?=[Tt]\. )','S',s)); s=re.sub(r'^(st|mt|ft|ST|the)(?=\. ?[A-Za-z][a-z]|(?<=the) [A-Za-z])',lambda m:m[1].title(),s)
    return re.sub(r"(?<=\w )'?J[eo]t\b[.,]?(?=\W*\w)|^J[eo]t\b[.,]? (?=\w)",'Jct. ',s).replace('Jct.  ','Jct. ')
@lru_cache(None)
def clean(s): return unglued(re.sub(r'\bSpgs?\b\.?','Springs',re.sub(r'\s+',' ',re.sub(r'(?i)^\W*\d*\W*(l\.?v|ar)[e*_.\W]+(?=[a-z])|(?<=\w)[\W_]+(lv|ar|arr|lve|ive|iv)\W*$|[*+»_]+|^[^\w(]+','',s))).strip(' .,-'))
GLUED=re.compile(r"(?<=[a-z'’])(?=[A-Z][a-z])")
@lru_cache(None)
def spaced(n):
    """'LancasterJunction', 'St.Martins' -> with the space the OCR lost; McLean, DeKalb and the like stay"""
    n=re.sub(r"\b(Mc|Mac|De|La|Le|Du|Di|Da|Fitz|O'|D'|L'|Van|Des|Del)\s?(?=[A-Z])",lambda m:m[0].replace(' ','\x01')+'\0',n)
    n=re.sub(r'(?<=[a-z])I(?=[a-z]|[A-Z][a-z])','l',n); n=re.sub(r'\bJ[eo]t\b\.?(?=\W*$)','Jct.',n)
    n=re.sub(r"(?<=[a-z]{2}['’]s)(?=[A-Z])",' ',n); n=re.sub(r"(?<!\0)(?<=[a-z])(?=[A-Z][a-z])",' ',n); n=re.sub(r"(?<=[a-z]\.)(?=[A-Z])|(?<=[a-z],)(?=[A-Za-z])|(?<=[A-Za-z0-9])(?=\([A-Za-z])|(?<=[a-z0-9])(?=& ?[A-Z])|(?<=[a-z0-9]&)(?=[A-Z][a-z])|(?<= &)(?=[A-Z][a-z])",' ',n)
    return re.sub(r'\s+',' ',n.replace('\0','').replace('\x01',' '))
def unstick(n,st):
    """'8 00Lvraton', '4#55Aruniontown', 'Araoakron', 'Geneva Alve': a time and the small words for leave and arrive have run into the name. -> the town, or None"""
    town=lambda w:len(key(w))>3 and (key(w) in G.get(st,()) if st else key(w) in ANY)
    if town(n): return None
    n=re.sub(r'(?i),\s*[0o]\W*(?=(?:lve?|ive|arr?)\W*$)',', Ohio ',n)      # 'Mansfield, 0Ar'
    if m:=re.match(r'(.*, Ohio) \w+\W*$',n): return m[1]
    nice=lambda w:(lambda w:w.title() if w.islower() else w[:1].upper()+w[1:])(w.strip(' .,-*+^'))
    m=re.match(r'(?i)^\W*[\dloi]{0,2}\d[\s#.:,]*\d\d?[\W_]*[a-z]?(?=(?:lve?|ive?|arr?)[\W_]*[a-z]{2})',n)
    if m:
        whole=n[m.end():]; rest=re.sub(r'(?i)^(?:lve?|ive?|arr?)[\W_]*','',whole)
        return nice(next((w for w in(rest,whole) if town(w)),rest)) if len(key(rest))>3 else None
    for p in(r'(?i)^\W*(?:ar[ao]{1,2}|arr?|lve?)[\W_]*(?=[a-z]{4})',r'(?i)[\W\d_]+[a-z]?(?:lve?|ive|arr?)\W*$'):
        w=re.sub(p,'',n)
        if w!=n and town(w) and (st or len(key(w))>5): return nice(w)
def parse(s):
    """'Dubuque, lowa' -> Dubuque, IA"""
    for r,v in ALIAS:
        if(m:=r.search(s)) and not(v==PH and RICHMOND.match(s)): return v
    m=re.match(r"^(.*?[a-zA-Z]{3,}[.']?),\s*([^(,]+)",s) or re.match(r"^(.*?[a-zA-Z]{4,})\.\s*([^(,]+)",s)
    m=m or re.match(r'(?i)^([a-z][a-z .]{3,}?)\s+((?:w\W?va|okla|tenn|calif|colo|ohio|mass|mich|minn|ariz|penna|wash|conn)\W.*)$',s+' ')
    if m:
        t=re.sub(r'(?i)[\s.]*(kr|lv|ly|lx|tv|ar|tr)$','',m[2].lower().strip())
        for st,r in STX:
            if r.match(look(t)) and len(t)<12: return clean(m[1]).title(),st
        b=process.extractOne(look(re.sub(r'[^a-z01]','',t)),STW.keys(),scorer=fuzz.ratio,score_cutoff=74) if 3<len(t)<8 else None
        if b: return clean(m[1]).title(),STW[b[0]]
    return None
BIGS={'IL':'Chicago','NY':'New York,Buffalo,Syracuse,Brooklyn,Schenectady','PA':'Philadelphia,Pittsburgh,Pittsburg,Harrisburg,Altoona,Scranton','MA':'Boston,Worcester','MD':'Baltimore','DC':'Washington','MO':'St. Louis,Kansas City','OH':'Cincinnati,Cleveland,Toledo','IN':'Indianapolis,Fort Wayne,Evansville,Terre Haute','MI':'Detroit','WI':'Milwaukee','MN':'Minneapolis,St. Paul,Duluth','NE':'Omaha','CO':'Denver,Pueblo','UT':'Salt Lake City,Ogden','CA':'Los Angeles,San Francisco,Oakland,Sacramento,San Diego,Fresno','WA':'Seattle,Tacoma,Spokane','LA':'New Orleans,Shreveport,Baton Rouge','TX':'Dallas,Houston,San Antonio,Fort Worth,El Paso,Amarillo','OK':'Oklahoma City,Tulsa','TN':'Memphis,Nashville,Chattanooga,Knoxville','GA':'Atlanta,Savannah','FL':'Jacksonville,Miami,Tampa','AL':'Birmingham,Montgomery','IA':'Des Moines,Sioux City,Cedar Rapids,Council Bluffs','NM':'Albuquerque','AZ':'Phoenix,Tucson','ON':'Toronto,Ottawa','QC':'Montreal','MB':'Winnipeg','BC':'Vancouver','AB':'Calgary,Edmonton','KY':'Louisville','WY':'Cheyenne'}
BIG={key(n):(n if n!='Pittsburg' else 'Pittsburgh',st) for st,v in BIGS.items() for n in v.split(',')}
GENERIC=re.compile(r"(?i)^\W*(\w+\W+)?(union|bus|greyhound|grey|trailways|central|capitol|air ?line'?s?)\W+(\w+\W+)?(sta|dep|dpt|term|house)|post house|^\W*(\w+\W+)?(term|depot|station)\w*\W*$|air serv|terminal$|depot$|^\W*\d+\w* (st|ave)|&|\bferry\b.*\bst|^the bronx")
def variants(n):
    """'Ardallas', 'Chicagoaar', 'Chicago Ive' -> the name without a glued-on lv/ar"""
    n=re.sub(r'^\W*([A-Z])\W+(?=\1[a-z]{3})','',n)      # 'M Marquette'
    out=[]
    if (z:=re.sub(r'(?i)\s+sta(tion|\.)?\W*$','',n))!=n and len(key(z))>3 and not GENERIC.search(z): out+=[z,z+'s']      # 'Stark Station' is Starks
    for v in(re.sub(r'(?i)^\W*(\w\W+)?(ar|lv|iv|lve|lr|kr)[\s._^]*(?=[a-z]{2})','',n),re.sub(r'(?i)(?<=[a-z]{4})[\W_o]*(aar|ar|arr|lv|lve|ive|iv|a|o|zo|zar|kr|ly|lx|tly|tv|bkr|j)[\W\d_]*$','',n),re.sub(r'(?<=[a-z]{4})(a?ar|arr|[lI]?ve|lv|[oa]|zo|on)$','',n),re.sub(r'(?i)^0','O',n),re.sub(r'(?i)\bj[eo]t\b\W*$','Junction',n),re.sub(r'(?i)^nowark','Newark',n),re.sub(r'(?i)^\W*(now|mew|ncw)\W*(?=[a-z])','New ',n),re.sub(r'[\s({<]*[({<#\d].*$','',n),re.sub(r'(?i)^\W*(\d+\W+)+((ar|lv)\b\W*)?|^\W*\w?\W*(ar|lv)\W+','',n),re.sub(r'^\W*[A4](?=[A-Z])','',n),re.sub(r'^\W*[04](?=[a-z])','O',n),re.split(r'(?i) (?:and|&) |(?<=[a-z]{4})-(?=[A-Z])',n)[0]):
        v=v.strip(' .-,_')
        if v!=n and len(key(v))>3: out.append(v[:1].upper()+v[1:])
    return out
ZONE=dict(clocks.HOME)      # standard time; once the clocks are one, the clock each state goes by
ONLY=None      # the one country a table can be in
TITLE=()       # the big cities in the heading of a table, in order: their stations stand in it without their names
CUBA=re.compile(r'(?i)havana|\bcuba|hershey')
CORNERS=re.compile(r"(?i)\b(sts?|street|ave?s?|avenue|blvd|boulevard)\b\.?\W*$|\d(st|nd|rd|d|th)?\b.*&|\w\W*&\W*\w")
RAD=math.pi/180
def miles(a,b,cos=math.cos,hypot=math.hypot):      # asked for 70 million times
    p,q=a[0],b[0]; return 3959*hypot((b[1]-a[1])*RAD*cos((p+q)/2*RAD),(q-p)*RAD)
SPEED={'train':(78,12),'bus':(50,12)}      # most a 1948 vehicle could average, mph, plus slack in miles
def cap(mode,d): return 78-13*(d>400)-7*(d>800)-9*(d>1200) if mode=='train' else 50-8*(d>150)      # over a long way nobody kept up the best pace; the Denver Zephyr made 57 to Chicago
FIRM=None; MEMO={}; VOTE=None; PRIOR={}; SERVES={}      # SERVES: the great cities that the tables of a company name
same_=lambda a,b:a[1]==b[1] and (a[2] is None)==(b[2] is None) and (key(a[0])==key(b[0]) if a[2] is None else miles(a[2],b[2])<3)
def place(calls,mode,more=()):
    """the towns of a trip, looked up once; the first reading of a page also keeps them for agreed()"""
    k=(FIRM,ONLY,TITLE,mode,tuple(map(tuple,calls)),tuple(more))
    if k not in MEMO: MEMO[k]=place_(calls,mode,more)
    if VOTE is not None: VOTE[k]=MEMO[k]
    return list(MEMO[k])
def agreed(V):
    """One company names a town once on a page: Waterloo, Denver and Waverly are in Iowa for the buses going north, so they are for those coming back, and not in Indiana. What most of the trips
    agree on, those whose clock fits before those whose clock does not, is told to all of them. A town that no trip could have reached in the time is another one of its name.
    -> {(company, name): (its place or None, places it cannot be)}"""
    G_=defaultdict(list); out={}
    for (firm,_,_,mode,calls,_),P in V.items():
        if firm: G_[firm].append((calls,P,mode))
    for firm,T in G_.items():
        C=defaultdict(Counter); good=Counter(); bad=Counter(); hops=Counter(); nb=defaultdict(set)
        for calls,P,mode in T:
            v=[(i,(key(plain(calls[i][1])),p)) for i,p in enumerate(P) if p and p[2]]; n=0
            for (i,a),(j,b) in zip(v,v[1:]):
                d=miles(a[1][2],b[1][2]); dt=calls[j][0]-calls[i][0]
                if d<3: continue
                if d<=SPEED[mode][1]+cap(mode,d)*(max(0,dt)+60*abs(ZONE.get(a[1][1],1)-ZONE.get(b[1][1],1)))/60: good[a]+=1; good[b]+=1; nb[a].add(b); nb[b].add(a)
                else: bad[a]+=1; bad[b]+=1; n+=1; hops[a,b]+=1; hops[b,a]+=1
            alone=len({p[2] for _,(_,p) in v})<2      # a town by itself has nothing that speaks against it
            for c,p in zip(calls,P): C[key(plain(c[1]))][p]+=(.05 if alone else 1)/(1+n)
        pop=lambda z:max((g[2] for g in G.get(z[1][1],{}).get(key(z[1][0]),()) if miles(g[:2],z[1][2])<3),default=0); no=defaultdict(list); part={}
        for z in {z for h in hops for z in h}:      # the towns that hang together, and the largest of them
            if z in part: continue
            S={z}; todo=[z]
            while todo:
                for w in nb[todo.pop()]-S: S.add(w); todo.append(w)
            S=(S,max(map(pop,S))); part.update({w:S for w in S[0]})
        for (u,w),n in hops.items():
            if n>1 and w not in part[u][0] and part[u][1]<min(25000,part[w][1]) and (not good[u] and good[w]>=bad[w] or part[w][1]>=25000):
                for z in part[u][0]:
                    if z[1] not in no[z[0]]: no[z[0]].append(z[1])
        for n,c in C.items():
            o=[(k,p) for p,k in c.items() if p and p not in no[n]]; best=max(o,key=lambda z:(z[0],z[1][2] is not None))[1] if o and len(n)>3 else None
            if best and c[best]<.5*c[None]: best=None      # one trip's guess, where the others know of none
            if no[n] or best and len(c)>1: out[firm,n]=(best,no[n])
    return out
def place_(calls,mode,more=()):
    """calls: [minute, name, state|None, inferred] -> best (name,state,(lat,lon)|None) or None for each. more: states the rest of the trip runs through"""
    sts=Counter(c[2] for c in calls if c[2]); C=[]
    if ONLY: sts=Counter({ONLY:1}); calls=[(a,b,None,d) for a,b,_,d in calls]; more=()
    for s in more: sts.setdefault(s,0)
    anch=[G[c[2]][key(c[1])][0][:2] for c in calls if c[2] and key(c[1]) in G.get(c[2],())]+[HB[key(c[1])] for c in calls if key(c[1]) in HB]
    for t,n,st,inf in calls:
        if st=='PA' and key(n)=='pittsburg': n='Pittsburgh'
        n=plain(n); n='Mexico City' if re.match(r'(?i)\W*m[eé]xico(?! city)',n) and (st=='MX' or ONLY=='MX' or 'MX' in sts or re.search('Mexic|Ferrocarril',str(FIRM))) else n; L=[]; k=key(n); n0=n      # as the city is called there
        if st and mode=='train' and re.match(r'(?i)\W*(terminal|union|central|windsor|calvert|ton)\W+sta(tion|\.)?\w?\W*$',n): st=None      # a station, not a town
        if st and k not in BIG and k not in G.get(st,()):      # 'Columbia o', 'Miaml Ive': the name inside the scraps
            v=next((v for v in variants(n) if key(v) in BIG or key(v) in G.get(st,())),None) or next((v for v in variants(n) if key(v) in ANY),None)
            if v and k not in ANY: n=v; k=key(v)
        ad=mode=='bus' and bool(CORNERS.search(n)) and not RURAL.search(n)      # 'Chester Ave' is not a misread Chesterland
        def add(nm,s,cost,kk=None):
            if s!=ONLY and(s in('CU','PR') or ONLY in('CU','PR')): return
            q=G.get(s,{}).get(kk or key(nm),())
            for i,g in enumerate(q): L.append((nm,s,g[:2],cost+(0 if not i else .7 if q[0][2]>8000 else .15)+(.1 if g[2]<0 else 0)))
        if k.endswith('boro'):      # Jonesboro, Tenn. is Jonesborough on the map
            for s in ([st] if st else sts): add(n,s,.15 if st else .75,k+'ugh')
        if st:
            if re.search(r'(?i)\w{4}\W+sta(tion|\.)?\W*$',n0) and not GENERIC.search(re.sub(r'(?i)\W+sta(tion|\.)?\W*$','',n0)):      # 'Stark Station' may be Stark or Starks: the clock knows
                for v in variants(n0)[:2]: add(v,st,.1)
            top=max((g[2] for s in ANY.get(k,()) if s!=st for g in G[s][k]),default=0); tiny=inf and max((g[2] for g in G.get(st,{}).get(k,())),default=0)<1000 and top>=25000      # Erie, 'OH': a hamlet there, a city in the next state
            if not GENERIC.search(n): add(n,st,1.3 if k in BIG and BIG[k][1]!=st else .8 if tiny else 0)
            here=max((g[2] for g in G.get(st,{}).get(k,())),default=-1); off=lambda s:(.5 if inf else 0)+(.6 if here<0 else 0)+(.6 if max((g[2] for g in G.get(s,{}).get(k,())),default=0)>=max(25000,20*here) else 0)      # a guessed state, a name this state lacks, a well-known town elsewhere
            if k in BIG and BIG[k][1]!=st: add(*BIG[k],.2 if k!='pittsburg' else 1.2)
            if not L and not GENERIC.search(n) and not ad:
                for v in variants(n):
                    kv=key(v)
                    if kv in BIG: add(*BIG[kv],.2)
                    add(v,st,.25)
                if st=='LA': add(n,'IA',.3)
                b=FZ(k,st) or next((b for v in variants(n) if (b:=FZ(key(v),st))),None)
                if b: add(N[b,st],st,.4,b)
                b2=bigone([key(v) for v in [n]+variants(n)])      # 'Chlcagoaar': a big city, garbled
                if b2: add(*BIG[b2[0]],b2[1])
                if not b:
                    for q,r in loose(k,st): add(N[q,st],st,.55+(100-r)/40,q)
                L.append((n,st,None,2.6))
            lock=k in BIG and BIG[k][1]==st
            for s in sts:
                if s!=st and not lock: add(n,s,1.5-.8*off(s)-(.3 if tiny else 0))
            for s in ANY.get(k,()):
                if s not in sts and not lock: add(n,s,2.4-off(s)-(.8 if tiny else 0))
        else:
            n=plain(n); k=key(n); V=[n]+variants(n); hit=None
            if re.search(r'(?i)\w{4}\W+sta(tion|\.)?\W*$',n) and not DEPOT.search(n):      # 'Stark Station'
                for v in V[1:3]:
                    for s in sts: add(v,s,.6)
            if mode=='train':
                for r,o in BARE:
                    if r.search(n):
                        named=SERVES.get(FIRM,()); home=[c_ for c_ in o if c_ in named]      # the Penna. Station of a company that names New York and never Newark is in New York
                        for c_ in TITLE if len(o)>5 else (): add(*c_,.15)      # Union Station in the table 'St. Paul, Minneapolis, Duluth' is not the one of St. Louis
                        for c_ in o:
                            if c_ not in TITLE: add(*c_,(.9 if TITLE and len(o)>5 else .3)+(.6 if home and c_ not in home else 0))
                        break
            for v in V:      # 'Miaml'
                if not L and len(key(v))>4 and key(v) not in ANY and alike(key(v)) in BLK: add(*BIG[BLK[alike(key(v))]],.4)
            if k in BIG:      # a smaller town of the same name along this very road
                for s in sts:
                    if s!=BIG[k][1]: add(n,s,.6)
                if L: add(*BIG[k],.1); hit=BIG[k]
            if not L and ((z:=parse(n)) and key(z[0])!=k or any(key(v) in BIG for v in V[1:])):      # St. Louis du Ha! Ha! in Quebec is a town of its own
                for s in sts: add(n,s,.1)
            for v in V if not L else ():
                p=parse(v) or BIG.get(key(v))
                if p:
                    if not p[1]: continue
                    hit=hit or p; add(p[0],p[1],.1)
                    if not L:
                        for v2 in variants(p[0]): add(v2,p[1],.2)
                    if L: break
            if hit and not L:
                b=FZ(key(hit[0]),hit[1]) or FZ(key(hit[0]),hit[1],80)
                if b: add(N[b,hit[1]],hit[1],.4,b)
            if hit and not L and not JUNK.search(hit[0]) and not GENERIC.search(hit[0]): L.append((hit[0],hit[1],None,1.5))      # not on the map, but its state is printed
            if not L and len(k)>3 and not JUNK.search(n) and not GENERIC.search(n) and not ad:
                for v,c_ in [(clean(n),.7)]+[(v,.9) for v in V[1:]]:
                    for s in sts:
                        if not any(l[1]==s for l in L): add(v,s,c_)
                home=bool(L)
                if len(k)>4 and not ONLY:      # the next state over, if it lies beside the rest of the trip
                    for v in V:
                        kv=key(v); near=[]
                        for s in ANY.get(kv,()):
                            if s not in sts:
                                for g in G[s][kv][:3]:
                                    d=min((miles(a,g[:2]) for a in anch),default=999)
                                    if d<(100 if home or len(ANY[kv])>3 else 220): L.append((v,s,g[:2],.9+d/(120 if home or len(ANY[kv])>3 else 250)+(.1 if g[2]<0 else 0)))
                        if len(L)>40 or near: break
                if not L and len(k)>5:
                    for s in sts:
                        b=FZ(k,s)
                        if b: add(N[b,s],s,1.,b)
                    if not L and not re.search(r'(?i)\b(st|street|ave?|avenue|road|rd|airport|park|and|sts|co)\b|&|\d(st|d|nd|th)\b',n):      # a garbled big town
                        for v in V:
                            # a like name alone is no proof: "Wal d'Or" of the Ontario Northland is Val d'Or down the line, not Waldorf in Maryland. Only a great city may be far from all the rest
                            b=[(*o,.9+min(.2,min((miles(a,g[0]) for a in anch),default=0)/1100)) for q,*_ in process.extract(key(v),HUB.keys(),scorer=fuzz.ratio,score_cutoff=82,limit=5) for o in HUB[q] if (g:=[z[:2] for z in G.get(o[1],{}).get(key(o[0]),())[:1]]) and (not anch or BIG.get(q,('',''))[1]==o[1] or min(miles(a,g[0]) for a in anch)<220)] if len(key(v))>5 else ()
                            if b:
                                for o in b: add(*o)
                                break
                    home=home or bool(L)
            else: home=False
            L.append((None,None,None,9. if hit and L and key(hit[0]) in BIG else 7. if hit and L and hit[1] and key(hit[0]) in G.get(hit[1],()) else 3.5 if home and L else 2.)); C.append(L); continue
        L.append((None,None,None,9. if any(key(l[0])in BIG and BIG[key(l[0])][1]==l[1] for l in L) else 3. if st else 2.)); C.append(L)
    for i,c in enumerate(calls if PRIOR else ()):      # what the page agrees on
        pr=PRIOR.get((FIRM,key(plain(c[1]))))
        if pr and pr[0] and c[2] and pr[0][1]!=c[2] and (not c[3] or BIG.get(key(plain(c[1])),('',''))[1]==c[2]): pr=(None,pr[1])      # Philadelphia, N.Y. and Philadelphia, Pa. on one page
        if pr:
            w,no=pr; L=C[i]=[(*l[:3],l[3]+2.5*bool(w)) if not l[0] else (*l[:3],l[3]+3) if no and (not w or any(same_(l,z) for z in no)) else (*l[:3],max(0,l[3]-1)) if w and same_(l,w) else (*l[:3],l[3]+.6*bool(w)) for l in C[i]]
            if w and not any(l[0] and same_(l,w) for l in L): L.insert(0,(*w,.3))
    v,w0=SPEED[mode]; B=[]
    def hop(d,dt):      # price of a hop too far for the clock: little if a wrong half of the day or a lost night explains it
        if d<=w0+cap(mode,d)*dt/60: return 0
        if d>=60 and any((18 if mode=='train' else 14)<=d/((dt+u)/60)<=(68 if mode=='train' else 46) for u in(720,1440)): return 1.8
        return 5
    for i,L in enumerate(C):
        r=[]
        for n,s,g,c in L:
            best=(c if i==0 else 1e9,None)
            if i:
                # last located stop may lie a few rows back
                for bi,(bc,_,bg,bt,bs) in enumerate(B[-1]):
                    q=bc+c
                    if g and bg:
                        d=miles(bg,g); dt=max(0,calls[i][0]-bt); dt+=60*abs(ZONE.get(s,1)-ZONE.get(bs,1)) if s!=bs else 0; q+=d/400+hop(d,dt)
                    if q<best[0]: best=(q,bi)
            if g: r.append((best[0],best[1],g,calls[i][0],s))
            else:
                p=B[-1][best[1]] if best[1] is not None else None; r.append((best[0],best[1],p[2] if p else None,p[3] if p else 0,p[4] if p else None))
        # keep every candidate: lists are short
        B.append(r)
    j=min(range(len(B[-1])),key=lambda j:B[-1][j][0]); out=[]
    for i in range(len(C)-1,-1,-1): out.append(C[i][j][:3] if C[i][j][0] else None); j=B[i][j][1]
    return out[::-1]
_f={}
def loose(k,st):
    """looser matches, for the clock and the map to choose from"""
    if (k,st,'n') not in _f:
        _f[k,st,'n']=[b[:2] for b in process.extract(k,KEYS.get(st,()),scorer=fuzz.ratio,limit=4,score_cutoff=91 if len(k)>7 and k in ANY else 76) if not halves(k,b[0])] if len(k)>5 else []
    return _f[k,st,'n']
def FZ(k,st,cut=0):
    if (k,st,cut) not in _f and not cut and len(k)>3 and LK.get(st,{}).get(alike(k)): _f[k,st,cut]=LK[st][alike(k)]
    if (k,st,cut) not in _f:
        b=process.extract(k,KEYS.get(st,()),scorer=fuzz.ratio,limit=2,score_cutoff=max(cut,91) if len(k)>7 and k in ANY else cut or (86 if len(k)>6 else 90)) if len(k)>4 else ()
        b=[z for z in b if not halves(k,z[0])]; _f[k,st,cut]=b[0][0] if b and not(cut and len(b)>1 and b[1][1]>b[0][1]-4) else None
    return _f[k,st,cut]
def official():
    """(name, state) -> (people, the official spelling) of the largest town of each name"""
    import pickle,inspect,hashlib
    f=R/'work/geo/official.pkl'; sig=hashlib.md5((inspect.getsource(official)+inspect.getsource(key)+repr([os.stat(R/f'work/geo/{c}.txt')[6:9:2] for c in LANDS])).encode()).hexdigest()
    try:
        s,d=pickle.loads(f.read_bytes())
        if s==sig: return d
    except(OSError,EOFError,pickle.UnpicklingError,ValueError): pass
    d={}
    for c in LANDS:
        for l in open(R/f'work/geo/{c}.txt',encoding='utf8'):
            f_=l.split('\t')
            if f_[6]!='P' or f_[7]=='PPLH': continue
            k=(key(f_[1]),f_[10] if c=='US' else CA.get(f_[10]) if c=='CA' else c); v=int(f_[14] or 0)
            if k not in d or v>d[k][0]: d[k]=(v,f_[1])
    f.write_bytes(pickle.dumps((sig,d),5)); return d
def serves(F):
    """(mode, company) -> the great cities it names, in three trips or more; and the companies of each page"""
    n=defaultdict(Counter); of={}
    for f in F:
        for t in json.loads(f.read_bytes()):
            of.setdefault(f,set()).add((t['mode'],t['operator']))
            for x in t['trips']:
                for c in {BIG[k] for g in x['segments'] for c in g if (k:=key(c['stop'])) in BIG}: n[t['mode'],t['operator']][c]+=1
    return {o:{c for c,k in v.items() if k>2} for o,v in n.items()},of
def init(served=None):
    """the gazetteer and its indexes, read from a cache unless the maps or this part of the code changed"""
    global G,N,KEYS,ANY,HUB,HB,LK,SERVES; import pickle,inspect,hashlib
    if served is not None: SERVES=served
    f=R/'work/geo/cache.pkl'; sig=hashlib.md5((inspect.getsource(gaz)+inspect.getsource(key)+inspect.getsource(index)+inspect.getsource(alike)+repr(EXTRA)+repr(BIG)+'named'+repr([os.stat(R/f'work/geo/{c}.txt')[6:9:2] for c in LANDS])).encode()).hexdigest()
    try:
        s,d=pickle.loads(f.read_bytes())
        if s==sig: G,N,KEYS,ANY,HUB,HB,LK=d; return
    except(OSError,EOFError,pickle.UnpicklingError,ValueError): pass
    G,N=gaz(); N.update({(k,v[1]):v[0] for k,v in BIG.items() if (k,v[1]) in N and key(N[k,v[1]])!=k and key(v[0])==k}); KEYS,ANY,HUB,HB,LK=index(G,N); t=f.with_suffix(f'.{os.getpid()}'); t.write_bytes(pickle.dumps((sig,(G,N,KEYS,ANY,HUB,HB,LK)),5)); os.replace(t,f)
def index(G,N):
    KEYS={s:list(g) for s,g in G.items()}; ANY=defaultdict(list); [ANY[k].append(s) for s,g in G.items() if s not in('CU','PR') for k in g if len(k)>3]      # Cuba only for the tables of Cuba
    HUB=defaultdict(list); [HUB[k].append((N[k,s],s)) for s,g in G.items() if s not in('CU','PR') for k,v in g.items() if v[0][2]>=40000 and len(k)>5]
    HB={k:G[s][k][0][:2] for k,(n,s) in BIG.items() if k in G.get(s,())}
    LK={}      # state -> spelling with lookalike letters levelled -> the one town it can be
    for s,g in G.items():
        d=LK[s]={}
        for k in g:
            a=alike(k); d[a]=None if a in d and d[a]!=k else k
    return KEYS,ANY,HUB,HB,LK
@lru_cache(None)
def alike(k): return re.sub('[l1j]','i',k.replace('rn','m').replace('0','o').replace('vv','w')).replace('q','g').replace('c','e').replace('h','b').replace('u','n').replace('v','y').replace('5','s').replace('8','b')
BLK={alike(k):k for k in BIG}
def bigone(ks):
    """the big city a garbled name stands for: (key, how sure)"""
    for k in ks:
        if len(k)>4 and alike(k) in BLK: return BLK[alike(k)],.25
        if len(k)>3 and k not in BIG:
            z=[b for b in BIG if b[:-1]==k or len(k)>5 and b[1:]==k]
            if len(z)==1: return z[0],.4
    b=max((b for k in ks if len(k)>5 and (b:=process.extractOne(k,BIG.keys(),scorer=fuzz.ratio,score_cutoff=84))),key=lambda b:b[1],default=None)
    return (b[0],.3 if b[1]>=90 else .6) if b else None
def mins(c): return c.get('day_offset',0)*1440+int(c['time'][:2])*60+int(c['time'][3:])
def stub(n):
    k=re.sub(r'[^A-Za-z]','',re.sub(r'(?i)(?<=[a-z\W])\W*(arr?|lve?|ive)\W*$','',n)).lower(); return len(k)<3 or all(len(w)<3 for w in re.findall('[A-Za-z]+',re.sub(r'(?i)\W*(lve|arr)\W*$|(?<=[A-Z])(lve|arr)$','',n))) or len(k)==3 and not any(k in g for g in G.values())
# a street corner or a depot printed on a line of its own: part of the town beside it
BUSROW=re.compile(r"(?i)\((?!f[^()]*meade)[^()]*\bbus\b(?![^()]*\b(?:st|dep|term))[^()]*(?:\)|$)|\([^()]*motor coach|\bvia bus\b|^\W*bus\W*$"); BOATROW=re.compile(r"(?i)\([^()]*\b(?:ferry|f'?ry|fy|steamer|stmr|boat|dock)\b(?!\.? ?st)[^()]*(?:\)|$)|(?:\(|\W)(?:[a-z0]\W{0,3}){1,3}s\. ?s\.?(?: ?co)?\W*$|\bst(?:reet)?\W+(?:ferry|f'?ry|fy)\b|\bst(?:reet)?\W*(?:wharf|whf)|\bmarket st\w*\W*wh")
def aside(q,op):
    """What stands in the column of a train and is no stop on its way: a town that is reached from it by bus (Lamy, Santa Fe by motor coach, Albuquerque), and on Long Island the second of the two terminals from which trains came together
    at Jamaica. The train goes on without it, and beside it stands one that has it: a branch. -> the trips"""
    at=lambda c:c[1] if isinstance(c[1],tuple) and c[1][2] else None; nm=lambda c:c[1][:2] if at(c) else None; marked=lambda c:bool(BUSROW.search(c[4]) or BOATROW.search(c[4])); out=[]; l=list(q)
    if (op or '').upper().startswith('LONG ISLAND') and {('New York','NY'),('Brooklyn','NY')}<=(s_:={nm(c) for c in l}) and len(s_-{None})>2:
        k=[i for i,c in enumerate(l) if nm(c) in(('New York','NY'),('Brooklyn','NY'))]
        if k==list(range(k[0],k[-1]+1)) and (all(nm(c) is None for c in l[:k[0]]) or all(nm(c) is None for c in l[k[-1]+1:])): return [[c for c in l if nm(c)!=t] for t in(('Brooklyn','NY'),('New York','NY'))]
    i=0
    while i<len(l):
        if not marked(l[i]) or not at(l[i]): i+=1; continue
        j=i
        while j+1<len(l) and marked(l[j+1]) and nm(l[j+1])==nm(l[i]): j+=1
        u,v=(next((c for c in r if at(c)),None) for r in(l[:i][::-1],l[j+1:]))
        if u and v and not marked(u) and not marked(v) and nm(l[i]) not in(nm(u),nm(v)) and miles(at(u)[2],at(l[i])[2])+miles(at(l[i])[2],at(v)[2])>1.25*miles(at(u)[2],at(v)[2])+3:
            on=[c for c in l[i:j+1] if (c[0]-u[0]+720)%1440-720>=0]; off=[c for c in l[i:j+1] if (v[0]-c[0]+720)%1440-720>=0]
            if on: out.append(l[:i]+on[:1])
            if off: out.append(off[-1:]+l[j+1:])
            del l[i:j+1]; continue
        i=j+1
    return [l,*[o for o in out if len({nm(c) for c in o}-{None})>1]]
POOL=(set('5 6 9 10 14 15 16 17 21 22 23 24 33 34 353 354 355 356 357 358 362 559 560'.split()),{('Montreal','QC'),('Quebec','QC'),('Ottawa','ON'),('Brockville','ON'),('Toronto','ON')})      # pages 1117-1120, 1127, 1166 and 1172: 'No. 5 is a Pool Train between Montreal and Toronto only'
KINDS=('mixed','motor','freight','taxi','pool','plane')      # as assemble.py finds them in the headings, and corrections.txt has them from the footnotes
def BY(c,mode):
    "1024: this line of the timetable is served by a bus, 2048: by a ferry. Marked in the column, or beside the name of the town. And from 8192 on what kind of train it is: 1 mixed, 2 motor car, 3 freight, 4 taxi, 6 plane; until the clocks are one the clock of the stop stands there, and the kind far above it"
    k=(1+KINDS.index(c['kind']) if c.get('kind') in KINDS else 0)<<40
    if mode!='train': return k if c.get('kind') in('taxi','plane') else 0
    n=c.get('printed_stop') or c['stop']; return k|1024 if c.get('by')=='bus' or BUSROW.search(n) else k|2048 if c.get('by')=='ferry' or BOATROW.search(n) else k
ALONE=re.compile(r"(?i)^\W*(terminal|union|central|windsor|calvert|south|north|back bay|greyhound|grey\.?|continental|trailways|trlwys|bus|public service|capitol)\W+(bus |greyhound )?(sta\w*|dep\w*|dpt|ter(m\w*)?)\W*(ar|lv|kr|[a-z])?\W*$")      # a depot on a line of its own: its state was only a guess
DEPOT=re.compile(r"(?i)\b(bus|grey|greyhound|trailways|union|central|post|p\.?s\.?|public serv\w*|continental|capitol|tr[al]*w\w*'?s?|coach)\b.*\b(sta\w*|dep\w*|dpt|ter\w*|house|center)\b|^\W*(sta(tion)?|depot|terminal|bus sta\w*|u\.?\W*b\.?\W*d)\b|\bdepot\W*$")
STREET=re.compile(r"(?i)\b(st|sts|street|streets|ave?|avenue|blvd|boulevard|square|plaza)\b|^\W*\d{2,5} ?[nsew]?\W*[a-z]{4}|\d(st|d|nd|rd|th)\b.*&|^\W*&")
RURAL=re.compile(r"(?i)\b(road|rd|jct|jet|park|line|farm|school|corners?|cor|state)\b\W*$|^\W*(st|ste)\W|line\b")
def k_n(k): return N.get((k,BIG[k][1])) or BIG[k][0]
def address(n):
    n=re.sub(r'\s*=\s*\w*\W*$','',n); n=re.sub(r'(?i)(\b(?:st|ave?|sts)\b\.?)\s+[a-z]$',r'\1',n); n=re.sub(r'^\W*N[oO]\.\s*(?=[A-Za-z])','N. ',n); n=re.sub(r'(?i)\bso\.\s*(?=[a-z])','S. ',n)
    if re.search(r'(?i)u\W*b\W*d\b',n): return 'Union Bus Depot'
    n=re.sub(r'[{}#^\]\[]',' ',re.sub(r'[{(][^)}]*(?<=\w)$','',n) if re.match(r'\w{4,}.*[{(]',n) and not DEPOT.search(n) else n); n=re.sub(r'(?i)\bj[eo]t\b\.?','Jct. ',n); n=re.sub(r'(?<=[a-z]{4})\d+$|^\W*\d(?=\W*[A-Za-z]{4}.*(house|sta))','',n)
    n=spaced(clean(re.sub(r'(?i)^\W*(ar|lv)\W+|\W*\(\d+\)|\W(ar|lv|tr|kr|tv|a)\W*$','',n))); n=re.sub(r'\b([nsew])\.? ?(?=[A-Z\d])',lambda m:m[1].upper()+'. ',n); n=re.sub(r'(?i)\bgrey\b\.? ?','Greyhound ',n); n=re.sub(r'(?i)\btr[al]*wy\W?s\b\.?','Trailways',n); n=re.sub(r'\s*&\s*',' & ',n); n=re.sub(r'(?i)\bter(m)?\b\.?','Terminal',n); n=re.sub(r'(?i)\bd(e?)pt\b\.?','Depot',n)
    return ' '.join(w if w.isupper() or w[:1].isupper() or w in('and','of','at') or not w[:1].isalpha() else w[:1].upper()+w[1:] for w in n.split())
TAIL=re.compile(r"(?i)(\b(?:station|terminal|depot|house|trailways|sts?|ave)|\d)(?:x|kr|ar|lv|arlv|a?tv|t)$|(\b(?:station|depot|house))e$")
def tidy(n):
    """'N.state Stx' is N. State St: the rule of the column or the 'ar' and 'lv' beside it were read as letters of the name."""
    n=re.sub(r'\s+([,.)])',r'\1',n).strip(' ,-'); n=TAIL.sub(lambda m:m[1] or m[2],n) if not re.search(r'(?i)\bstar$',n) else n; n=re.sub(r'(?i)(square|ave|avenue)[iìl]?(ar|lv)$',r'\1',n)
    n=re.sub(r"(?<=[a-z])'(?=[A-Z])",' ',n); n=re.sub(r'\bPenn,','Penn.',n); n=re.sub(r'(?<=[a-z]{2})([.,])(?=[A-Za-z\d])',r'\1 ',n); n=re.sub(r'(Greyhound|Trailways)\W+(?=(Bus |Terminal|Depot))',r'\1 ',n); n=re.sub(r'(Depot|Terminal),? ?(?=\d)',r'\1, ',n); n=re.sub(r'(\d)(?=[NSEW]\. )',r'\1 ',n)
    n=re.sub(r'(?<![A-Za-z.&])([NSEWnsew])\. ?(?=[A-Za-z][a-z]{2})',lambda m:m[1].upper()+'. ',n); n=re.sub(r'(?i)^\W*(?:\d|(?![nsew]\b)[a-z])\s+(?=(greyhound|post h|bus |union|trailways|terminal)\w*)','',n)
    return re.sub(r'(?<=^[NSEW]\. )[a-z]',lambda m:m[0].upper(),n)
def notime(no):
    """'10 07' above a column is when the train leaves, not its number."""
    return re.sub(r'(?<![\d ])\d{1,2} [0-5]\d ?[aApP]?(?![\d ])','',no).strip(' -') if no else no
def samestation(cities):
    """One station has one name in its city: a rare spelling a letter or two off a common one is a misreading of it. {city: Counter(names)} -> {(city, name): name}"""
    from rapidfuzz import fuzz
    out={}; short=lambda n:re.sub(r'(?i)\bstreet\b','St',re.sub(r'(?i)\bavenue\b','Ave',re.sub(r'(?i)\bsta\b\.?','Station',re.sub(r'\b(\d+)n\b',r'\1 N',n)))); tight=lambda n:re.sub(r'[^a-z0-9]','',short(n).lower())
    marks=lambda n:(sorted(re.findall(r'\d+',n)),sorted(x.upper() for x in re.findall(r'(?<![A-Za-z])([NSEWnsew])(?![A-Za-z])|\b(?:North|South|East|West)(?=\b)',short(n)) if x),sorted(re.findall(r'(?i)\b(north|south|east|west|upper|lower)\b',n)))
    for city,c in cities.items():
        kept=[]
        for n,k in sorted(c.items(),key=lambda x:(-x[1],x[0])):
            t=tight(n); m=next((o for o,ko in kept if tight(o)==t or ko>=4*k and len(t)>6 and marks(o)==marks(n) and fuzz.ratio(tight(o),t)>=86),None)
            if m: out[city,n]=m
            else: kept.append((n,k))
    return out
SEEN=Counter()
COACH=re.compile(r'(?i)^\W*(grand be|new buf|union p|lakes|sawy|bridgm|steven|st\W*\s*jos|[br]?[eo]nton)')
INSIDE={('Englewood','IL'):('Chicago','IL'),('Chicago Loop','IL'):('Chicago','IL'),('North Philadelphia','PA'):('Philadelphia','PA'),('Wayne Junction','PA'):('Philadelphia','PA'),('Kemper St. Sta.','VA'):('Lynchburg','VA'),('Main St. Sta.','VA'):('Richmond','VA'),('Hotels Taft and Victoria','NY'):('New York','NY'),('Seventh Street Station','DC'):('Washington','DC')}      # a stop of the trains inside a city, not a town beside it
CITYSTOPS=[(r'(?i)randol','Randolph Street'),(r'(?i)van ?bur','Van Buren Street'),(r'(?i)roose?v','Roosevelt Road'),(r'(?i)hyde ?p','Hyde Park – 53rd Street'),(r'(?i)woodl','63rd Street – Woodlawn'),(r'(?i)kensin','Kensington')]
def shore(page):
    """The South Shore Line prints its motor coaches, Michigan City to Benton Harbor, in the middle of the columns of its trains, and a rule between the stops in Chicago and the rest: the train is one run, the coach another."""
    for t in list(page):
        if t['mode']!='train' or 'South Shore' not in str(t['operator']): continue
        trips=[]; coach=[]; mc=lambda c:bool(re.match(r'(?i)^\W*mic\w+ .?[co]n?i?t',c['stop']))
        for x in t['trips']:
            for g in ([[c for s in x['segments'] for c in s]]):
                b=[COACH.match(c['stop']) is not None for c in g]
                for i,c in enumerate(g):      # Michigan City once more, for the coach
                    if mc(c) and not b[i] and (i+1<len(g) and b[i+1] and i and mc(g[i-1]) and c['time']!=g[i-1]['time'] or i and b[i-1] and i+1<len(g) and mc(g[i+1]) and c['time']!=g[i+1]['time']): b[i]=True
                c_=[{**c,**({'stop':'Michigan City','state':'IN'} if mc(c) else {'stop':'Benton Harbor','state':'MI'} if re.match(r'(?i)^\W*[br]?[eo]nton',c['stop']) else {'stop':'St. Joseph','state':'MI'} if re.match(r'(?i)^st\W*\s*jos',c['stop']) else {'state':'MI'})} for c,z in zip(g,b) if z]; r=[]
                for c,z in zip(g,b):
                    if z or re.match('STATIONS',c['stop']): continue
                    c=dict(c); hit=next((n for p,n in CITYSTOPS if re.search(p,c['stop'])),None)
                    if re.match(r'(?i)chicag o',c['stop']): continue
                    if hit: c.update(stop='Chicago',state='IL',printed_stop=hit)
                    elif mc(c): c.update(stop='Michigan City',state='IN')
                    if r and r[-1]['stop']==c['stop'] and r[-1]['time']==c['time'] and r[-1].get('printed_stop')==c.get('printed_stop'): continue
                    r.append(c)
                # the clock only goes back where a second train stands below the first in the same column
                runs=[[]]
                for c in r:
                    if runs[-1] and (mins(c)-mins(runs[-1][-1]))%1440>240: runs.append([])
                    runs[-1].append(c)
                trips+=[{**x,'segments':[v]} for v in runs if len(v)>2]
                if len(c_)>3: coach.append({**x,'segments':[c_],'number':None,'train_name':None})
        t['trips']=trips
        if coach: page.append({**t,'mode':'bus','title':'Motor Coach Division','trips':coach})
def upright(x):
    """A column read from the wrong end: nearly every hop then takes more than twelve hours, and few would if it is turned round. Los Angeles 9:50 PM, 9:30 PM; Tucson 11:20, Yuma 4:30"""
    D=[(mins(q)-mins(p))%1440 for s in x['segments'] for l in [[c for c in s if c['time']]] for p,q in zip(l,l[1:])]; D=[d for d in D if d]; far=sum(d>720 for d in D)
    if len(D)<3 or sum(D)<=1.5*sum(1440-d for d in D) or far<(.6 if len(D)>9 else .8)*len(D): return False
    x['segments']=[s[::-1] for s in x['segments'][::-1]]; x['direction']='down' if x['direction']=='up' else 'up'
    for s in x['segments']:
        day=0; last=None
        for c in s:
            if not c['time']: continue
            a=mins(c)%1440; day+=last is not None and a<last; last=a; c.pop('day_offset',None)
            if day: c['day_offset']=day
    return True
FIRM_BO=re.compile(r'(?i)baltimore\W+(&|and)\W+ohio')
def depots(page,st):
    """A depot that the page names with its city elsewhere is there without it: 'Canden' and 'Mt. Revalos' beside Baltimore (Camden), Baltimore (Mt.Royal). And a name on two lines is one:
    'Long Lake (Longwood' | 'Beach)'"""
    size=lambda n,s:max((g[2] for a in ([s] if s else ANY.get(key(n),())) for g in G[a].get(key(n),())),default=0); D={}; nm=lambda c:c.get('printed_stop') or c['stop']; base=lambda c:re.sub(r'\W*\(.*','',c['stop'])
    cells=lambda t:(c for x in t['trips'] for s in x['segments'] for c in s)
    def put(c,to,why): c['printed_stop']=nm(c); c['stop']=to[0]; c.pop('state',None); c.pop('state_inferred',None); c.update({'state':to[1]} if to[1] else {}); st[why]+=1
    for t in page:
        if t['mode']=='air': continue
        half=[c for c in cells(t) if '(' in nm(c) and ')' not in nm(c) and len(base(c))>3]
        if half and len({key(base(c)) for c in half})==1:
            for c in cells(t):
                if re.fullmatch(r'[A-Z][a-z]{3,}\)\W*',nm(c)): put(c,(base(half[0]),half[0].get('state')),'name on two lines')
        for c in cells(t):
            m=re.match(r'([^(]{4,}?),?\s*\(([^)]{4,})',nm(c))
            if m and '(' not in c['stop'] and size(c['stop'],c.get('state'))>=100000:
                d=key(re.sub(r'(?i)\W(sta\w*|ter\w*|depot|dep)\W*$','',m[2]))
                if len(d)>4 and d not in G.get(c.get('state'),ANY) and not re.search(r'(?i)note|daily|except|see |via|time|train|r\. ?r|railroad|railway| only|\d',m[2]): D[t['mode'],d]=(c['stop'],c.get('state'))
                if key(c['stop'])=='baltimore' and FIRM_BO.search(str(t['operator'])): D[t['mode'],'camden']=D[t['mode'],'mountroyal']=(c['stop'],c.get('state'))
    for t in page if D else ():
        for c in cells(t):
            k=key(c['stop'])
            if t['mode']!='air' and len(k)>4 and '(' not in nm(c) and (k not in ANY or FIRM_BO.search(str(t['operator'])) and k not in G.get(c.get('state'),ANY)) and len(k)>5:
                w=max((d for m,d in D if m==t['mode'] and d[:2]==k[:2]),key=lambda d:fuzz.ratio(d,k),default=None)
                if w and fuzz.ratio(w,k)>=72: SEEN['DEPOT '+c['stop'],D[t['mode'],w][0],'']+=1; put(c,D[t['mode'],w],'depot with its city')
def looped(x,st):
    """bus guide: a connection printed in the middle of a column. Long Beach 9:06 | Santa Monica 7:09, Redondo Beach 7:56, Long Beach 8:48 | Long Beach 9:11, Laguna Beach 10:04. Read as one bus
    it is back in Long Beach twelve hours later; the middle is a bus of its own, and what comes after it is half a day too late"""
    out=[]; nos=[]; own=[]; late=0
    def move(s,d):
        o=[]
        for c in s:
            c=dict(c)
            if c['time']: m=mins(c)+d; c['time']=f'{m%1440//60:02}:{m%60:02}'; c.pop('day_offset',None); c.update({'day_offset':m//1440} if m//1440 else {})
            o.append(c)
        return o
    for no,s in zip(x['nos'],x['segments']):
        if late: s=move(s,-late)
        i=0
        while i<len(s):
            a=s[i]; k=next((k for k in range(i+2,len(s)) if s[k]['time'] and key(s[k]['stop'])==key(a['stop']) and 720<=mins(s[k])-mins(a)<=810),None) if a['time'] else None
            if k is not None and (b:=[c for c in s[i+1:k] if c['time']]) and mins(b[-1])-mins(b[0])<=360 and max(g:=mins(b[0])-mins(a),mins(s[k])-mins(b[-1]))>=300:
                if len({key(c['stop']) for c in b})>1: own.append((None,move(b,-720 if g>=300 else 0)))
                s=s[:i+1]+move(s[k:],-720); late+=720; st['connection in the middle']+=1
            i+=1
        out.append(s); nos.append(no)
    x['segments']=out+[s for _,s in own]; x['nos']=nos+[n for n,_ in own]
def ownstate(s):
    """rail: Berlin, Connecticut 7:17, Middletown, New York 6:50, Meriden, Connecticut 7:28: the name was read badly and taken for the larger town. Where the towns before and after are in one state and near each other, and that state has the town beside them, that is the one."""
    v=[c for c in s if c.get('state')]; n=0
    for a,c,b in zip(v,v[1:],v[2:]):
        if a['state']!=b['state'] or c['state']==a['state']: continue
        at=lambda x,st:[g[:2] for g in G.get(st,{}).get(key(x['stop']),())]; A,B,own,other=at(a,a['state']),at(b,b['state']),at(c,a['state']),at(c,c['state'])
        if len(A)!=1 or len(B)!=1 or not own or not other: continue
        far=min(miles(g,A[0])+miles(g,B[0]) for g in other); near=min(own,key=lambda g:miles(g,A[0])+miles(g,B[0])); d=miles(near,A[0])+miles(near,B[0])
        if d<=1.5*miles(A[0],B[0])+25 and far>=d+60: SEEN['STATE '+c['stop'],c['state'],a['state']]+=1; c['state']=a['state']; n+=1
    return n
INTOWN=re.compile(r"(?i).{2,}\b(?:st|street|ave|avenue|rd|road|blvd)\b\.?\W{0,3}\(([a-z][a-z.' ]{3,}?)\)\W*"); ASIDE_=re.compile(r'(?i)^(north|south|east|west|note|cent\b|penn|both|via|flag|bus|main|line|branch|daily)')
def feeders(s,st):
    """rail: a line that feeds the train, or a branch, stands inside its column. Boston 7:00, Providence 7:55, Springfield 7:40, New Haven 10:08; or Meriden 8:12, Middletown 9:00, Berlin 8:22, Hartford 8:35: the clock goes back
    because the town lies on another line. Read as one train, everything from there on was half a day too late. After a branch the main line goes on from the town where it left (Meriden).
    Not for a clock that goes back at a time zone, or for one time read wrongly in a town on the way"""
    pos=lambda c:(next(iter(G.get(c.get('state'),{}).get(k:=key(c['stop']),())),None) or (k in BIG and next(iter(G[BIG[k][1]].get(k,())),None)) or (None,))[:2] if c.get('state') else (None,); v=[c for c in s if c['time']]
    def fits(a,b,lo=12,by=0):      # a train can go from a to b as printed
        p,q=pos(a),pos(b); g=mins(b)-mins(a)+by
        return p[0] is not None and q[0] is not None and g>0 and (d:=miles(p,q))<=8+70*g/60 and g<=30+60*d/lo
    for i in range(1,len(v)):
        g=mins(v[i])-mins(v[i-1]); p,q=pos(v[i-1]),pos(v[i])
        if g>=540 and p[0] is not None and q[0] is not None and miles(p,q)>=10 and not fits(v[i-1],v[i]):      # Lynchburg 10:25 PM, Richmond 3:00 PM, Danville 11:43 PM, already put on the next day
            w=next((w for w in range(i+1,min(len(v),i+6)) if fits(v[i-1],v[w],by=-1440) and all(mins(a)<=mins(b) for a,b in zip(v[i:w],v[i+1:w+1]))),None)
            if w:
                def back(c): m=mins(c)-1440; c={k:z for k,z in c.items() if k!='day_offset'}; c.update({'day_offset':m//1440} if m//1440 else {}); return c
                if all(mins(c)>=1440 for c in v[w:]): st['feeder of the day before']+=1; SEEN['FEEDER '+v[i-1]['stop'],v[i]['stop'],'a day late']+=1; o=[{k:z for k,z in c.items() if k!='day_offset'} for c in v[i:w]]; return ([o+[{k:z for k,z in v[w].items() if k!='day_offset'}]] if fits(v[w-1],v[w]) and v[w]['time']>v[w-1]['time'] else [o] if w-i>1 else [])+feeders(v[:i]+[back(c) for c in v[w:]],st)
        if p[0] is None or q[0] is None: continue
        d=miles(p,q); far=60*abs(ZONE.get(v[i-1]['state'],1)-ZONE.get(v[i]['state'],1)); fast=g>-3 and d>=25 and d>12+80*(max(0,g)+far)/60      # Springfield 7:15, Providence 7:56: the same two lines, and the clock did not go back
        if fast:      # only between cities that are where they seem to be: a namesake of one of them in another state would make it an ordinary hop
            all_=lambda c:[g_ for s_ in ANY.get(key(c['stop']),()) for g_ in G[s_][key(c['stop'])]]; A_,B_=all_(v[i-1]),all_(v[i]); size=lambda c:max((g_[2] for g_ in G.get(c['state'],{}).get(key(c['stop']),())),default=0)
            fast=min(size(v[i-1]),size(v[i]))>=20000 and not any(miles(a_[:2],b_[:2])<=12+80*(max(0,g)+60)/60 for a_ in A_ for b_ in B_)
        if not(-900<=g<=-3 or fast): continue
        n=v[i+1] if i+1<len(v) else None
        if ZONE.get(v[i-1]['state'],1)!=ZONE.get(v[i]['state'],1) and g>=-60 and d<=75*(g+60)/60+5 or n and fits(v[i-1],n) and d+miles(q,pos(n))<=1.15*miles(p,pos(n))+4: continue
        if n and any((r:=pos(c))[0] is not None and not fits(c,v[i-1]) and fits(c,n) and miles(r,q)+miles(q,pos(n))<=1.15*miles(r,pos(n))+4 for c in v[max(0,i-5):i-1]): continue      # Oshkosh 7:09, "Mapleton" 7:42 (Appleton), De Pere 7:15, Green Bay 8:15: the town before was misread, and one minute
        if i>1 and not(n and fits(v[i],n)) and (r:=pos(v[i-2]))[0] is not None and miles(r,p)+d<=1.12*miles(r,q)+3: continue      # Syracuse 8:55, Rochester 10:28, Buffalo 10:20: one straight line, and a wrong minute
        y=next((y for y in range(i-2,max(-1,i-5),-1) if fits(v[y],v[i]) and miles(pos(v[y]),q)<=1.3*d+10),None) if len(v)-i>1 and g>=-360 else None
        # Lynchburg 6:20, Richmond 3:00, Danville 8:05: the feeder ends where the main line is met, and the main line never saw it
        w=next((w for w in range(i+1,min(len(v),i+6)) if fits(v[i-1],v[w]) and all(mins(a)<=mins(b) for a,b in zip(v[i:w],v[i+1:w+1]))),None) if y is None else None
        aside=w and d>=4 and -90<=g<=-10 and d+miles(q,pos(v[w]))>=1.5*miles(p,pos(v[w])) and fits(v[w-1],v[w])      # Berlin 7:17, Middletown 6:50, Meriden 7:28: close by, but well off the line
        if w and (d>=10 or aside): SEEN['FEEDER '+v[i-1]['stop'],v[i]['stop'],'into '+v[w]['stop']]+=1; st['feeder from close by' if d<10 else 'feeder taken out']+=1; return ([v[i:w+1]] if fits(v[w-1],v[w]) else [v[i:w]] if w-i>1 else [])+feeders(v[:i]+v[w:],st)
        if (d<20 or g<-360 or fast) and y is None: continue
        SEEN['FEEDER '+v[i-1]['stop'],v[i]['stop'],'']+=1
        if y is None: st['another line printed below']+=1; return [v[:i]]+feeders(v[i:],st)
        st['branch printed inside']+=1; return [v[y:i]]+feeders(v[:y+1]+v[i:],st)
    return [s]
def onebus(a,b): return not a or not b or a==b or len(min(a,b,key=len))>1 and (a.endswith(b) or b.endswith(a))      # a sign in front of a run number is often read as a figure: 1369 is 369
def onward(x,thru,st):
    """bus guide: a thin line across the table, or the times of a connection, cut one bus in two: Fairfield 1:09, Cordelia Jct. 1:19 | Vallejo 1:40. Pieces of a column belong
    together when the bus could just have driven on from the one to the other, in the same direction, and no town comes twice. -> [(run number, stops)]"""
    say=lambda c:key(c['stop']); pl=lambda s:place([(mins(c),c['stop'],c.get('state'),c.get('state_inferred')) for c in s],'bus',thru); at=lambda P,r:next((i for i in r if P[i] and P[i][2]),None); M=[]
    for no,s in zip(x['nos'],x['segments']):
        s=[c for c in s if c['time'] and not JUNK.search(c['stop'])]
        if not s: continue
        if M and say(M[-1][1][-1])==say(s[0]) and (mins(s[0])-mins(M[-1][1][-1]))%1440<=90: M.append((no,s)); continue      # Livermore 7:28 | Livermore 7:29, Tracy 8:00 | Tracy 8:11: each goes on from the one above it, and none from the first to the third
        for i in range(len(M)-1,max(-1,len(M)-4),-1):
            a=M[i][1]; dt=(mins(s[0])-mins(a[-1]))%1440
            if dt>90 or not onebus(no,M[i][0]) or say(a[-1])==say(s[0]) or {say(c) for c in a}&{say(c) for c in s}: continue
            k=(mins(a[-1])+dt-mins(s[0]))//1440; b=[{**c,'day_offset':c.get('day_offset',0)+k} for c in s] if k else s; q=a+b; P=pl(q); u,v=at(P,range(len(a)-1,-1,-1)),at(P,range(len(a),len(q)))
            if u is None or v is None or len(a)-u>3 or v-len(a)>2: continue
            D=miles(P[u][2],P[v][2]); T=mins(q[v])-mins(q[u])+60*(ZONE.get(P[v][1],1)-ZONE.get(P[u][1],1)); o,e=P[at(P,range(len(q)))][2],P[at(P,range(len(q)-1,-1,-1))][2]
            if not D<=8+46*T/60 or T>30+3.5*D or D>=6 and (miles(o,P[v][2])<miles(o,P[u][2])+.3*D or miles(P[u][2],e)<miles(P[v][2],e)+.3*D) or sum(map(bool,P))<sum(map(bool,pl(a)))+sum(map(bool,pl(s))): continue
            mid=[c for _,z in M[i+1:] for c in z]      # stops between them that no map knows: Ste. Agathe 6:15 | Prefontaine Road 6:22, Val David Jct. 6:27 | Ste. Adele 6:42
            c_=[(mins(c)-mins(a[-1]))%1440 for c in [a[-1],*mid,s[0]]]
            if mid and all(onebus(n_,M[i][0]) for n_,z in M[i+1:]) and all(0<=v_-u_<=90 for u_,v_ in zip(c_,c_[1:])) and not {say(c) for c in mid}&{say(c) for c in q}:
                w=a+[{**c,'day_offset':(mins(a[-1])+(mins(c)-mins(a[-1]))%1440)//1440} for c in mid]+b; loc=[(mins(c),p_) for c,p_ in zip(w,pl(w)) if p_ and p_[2]]
                if all(miles(f_[2],g_[2])<=8+46*(n_-m_+60*(ZONE.get(g_[1],1)-ZONE.get(f_[1],1)))/60 for (m_,f_),(n_,g_) in zip(loc,loc[1:])): q=w; del M[i+1:]; st['stops on no map']+=1
            M[i]=(M[i][0] or no,q); st['driven on']+=1; break
        else: M.append((no,s))
    for k in range(len(M)-1,0,-1):      # and into the depot at the end: Snowdon 8:03 | Central Terminal 8:15
        no,s=M[k]; (n_,a),P=M[k-1],pl(M[k-1][1]+s)
        if (mins(s[0])-mins(a[-1]))%1440<=30 and onebus(no,n_) and not {say(c) for c in a}&{say(c) for c in s} and any(p_ and p_[2] for p_ in P[max(0,len(a)-2):len(a)]) and all(not P[len(a)+i_] and say(c) not in ANY and (DEPOT.search(z:=c.get('printed_stop') or c['stop']) or GENERIC.search(z) or STREET.search(z)) for i_,c in enumerate(s)): M[k-1:k+1]=[(n_ or no,a+[{**c,'day_offset':(mins(a[-1])+(mins(c)-mins(a[-1]))%1440)//1440} for c in s])]; st['driven on to the depot']+=1
    return M
def one(f):
    """a page, read twice: the second time every trip knows what the page as a whole agrees on"""
    global VOTE,PRIOR; VOTE={}; PRIOR={}; MEMO.clear(); one_(f); PRIOR=agreed(VOTE); VOTE=None; told={k for k in PRIOR}
    for k in [k for k in MEMO if any((k[0],key(plain(c[1]))) in told for c in k[4])]: del MEMO[k]
    o,st=one_(f); st['names the page agrees on']+=len(PRIOR); MEMO.clear(); PRIOR={}; return o,st
def stacked(page,st):
    """A line across a table, or the head of the next page, cut it in two, and the lower half was read as a table without a name: Findlay 6:43, Portage 7:27 | Green Gables 7:31, Toledo 8:37. Its columns stand under those of the upper one, and most of them go on within three
    quarters of an hour. The pieces go into the table above, each behind its own column, to be joined there like others that a line cuts."""
    name=lambda s:re.sub(r'\W+(?:ar|lv|ark?)\W*$','',key(s)); out=[]
    for t in page:
        a=out[-1] if out else None; go=[]; pairs={}
        if a and a['mode']==t['mode']!='air' and not t['title'] and (not t['table'] or t['table']==a['table']) and a['operator']==t['operator'] and a['trips'] and t['trips']:
            col=sorted({x['column'] for x in a['trips'] if x.get('column') is not None}); clock=lambda c:int(c['time'][:2])*60+int(c['time'][3:5]) if c['time'] else None
            for i,y in enumerate(t['trips']):
                if y.get('column') is None or not col: continue
                c=min(col,key=lambda c:abs(c-y['column']))
                if abs(c-y['column'])>7: continue
                k=next((k for k in range(len(a['trips'])-1,-1,-1) if a['trips'][k].get('column')==c and a['trips'][k]['direction']==y['direction']=='down'),None)
                if k is None or y['number'] and a['trips'][k]['number'] and t['mode']=='train' and y['number']!=a['trips'][k]['number']: continue
                pairs[i]=k; u,v=[c for s in a['trips'][k]['segments'] for c in s],[c for s in y['segments'] for c in s]
                if u and v and None not in (p:=(clock(u[-1]),clock(v[0]))): go.append((p[1]-p[0])%1440<=45)
            ends=lambda t,last:[c['stop'] for x in t['trips'] for s in x['segments'] for c in s][-1 if last else 0]; meet=any(name(s['stop'])==name(ends(t,False)) for x in a['trips'] for g in x['segments'][-1:] for s in g[-2:])
        if len(pairs)>=3 and len(pairs)>=.5*min(len(a['trips']),len(t['trips'])) and go and sum(go)>=(.4 if meet else .6)*len(go):
            low={}
            for i,k in pairs.items(): low.setdefault(k,[]).append({**t['trips'][i],'column':a['trips'][k]['column'],**({'number':t['trips'][i]['number'] or a['trips'][k]['number']} if t['mode']=='train' else {})})
            a['trips']=[z for k,x in enumerate(a['trips']) for z in (x,*low.get(k,()))]+[y for i,y in enumerate(t['trips']) if i not in pairs]; st['lower half of a table']+=1; st['its columns']+=len(pairs); SEEN['HALVES',str(a['table']),len(pairs)]+=1
        else: out.append(t)
    page[:]=out
def one_(f):
    global FIRM,METRO,ONLY,TITLE; METRO={k:(k_n(k),BIG[k][1],HB[k]) for k in HB if G[BIG[k][1]][k][0][2]>=250000}; SEEN.clear()
    out=[]; st=Counter(); page=json.load(open(f,encoding='utf8')); stacked(page,st); cuba=any(CUBA.search(str(t['operator'])) for t in page); shore(page); depots(page,st)
    for x in (x for t in page if t['mode']!='air' for x in t['trips']): st['column turned round']+=upright(x)
    for x in (x for t in page if t['mode']=='bus' for x in t['trips'] if not x['number']):      # 'Run Numbers 115' between two lines of times
        if (n:=next((m[1] for s in x['segments'] for c in s if re.match(r'(?i)run n',c['stop']) and (m:=re.fullmatch(r'\W*(\d{1,4})\W*',str(c['printed'])))),None)): x['number']=n; st['number inside the column']+=1
    # two tables side by side: the column between them was read with both lists of towns. Times to be read down stand left of their list, those to be read up right of it
    cols=lambda t:{(x['column'],x['direction']) for x in t['trips'] if x.get('column') is not None}
    for i,a in enumerate(page):
        for b in page[i+1:]:
            if a['mode']!='train' or b['mode']!='train': continue
            both=cols(a)&cols(b); A_=[c for c,_ in cols(a)-both]; B_=[c for c,_ in cols(b)-both]
            if not both or not A_ or not B_: continue
            l,r=(a,b) if sum(A_)/len(A_)<sum(B_)/len(B_) else (b,a)
            for c,w in both:
                lose=l if w=='down' else r; keep_=r if lose is l else l; ts=lambda t:{z['time'] for x in t['trips'] if (x['column'],x['direction'])==(c,w) for s in x['segments'] for z in s if z['time']}; p,q=ts(lose),ts(keep_)
                if len(p&q)>=.8*min(len(p),len(q))>=3: lose['trips']=[x for x in lose['trips'] if (x.get('column'),x['direction'])!=(c,w)]; st['column of the table beside']+=1
    for t in page:
        if t['mode']=='air': continue
        T=[]; ONLY='PR' if {'arecibo','ponce'}<={key(c['stop']) for x in t['trips'] for g in x['segments'] for c in g} else 'CU' if cuba else None; FIRM=(t['mode'],t['operator'])      # the one railroad of Puerto Rico
        TITLE=tuple(dict.fromkeys(BIG[k] for z in re.split(r'(?i)\W+(?:and|to|via)\W+|[,;/()–—-]',str(t['title'] or '')) if (k:=key(z)) in BIG)) if t['mode']=='train' else ()
        # one printed column cut in two because its list of towns starts over: offer the pieces for joining again
        X=[]
        for x in t['trips']:
            p=X[-1] if X else None
            if t['mode']=='train' and p and x.get('column') is not None and p['column']==x['column'] and p['direction']==x['direction'] and p['number']==x['number'] and (p['days'] is None or x['days'] is None or p['days']==x['days']):
                p['cut'].add(len(p['segments'])); p['segments']=p['segments']+x['segments']; p['days']=p['days'] or x['days']; p['train_name']=p.get('train_name') or x.get('train_name'); p['confidence']=max(p['confidence'],x['confidence'],key=['high','medium','low'].index); st['column rejoined']+=1
            elif t['mode']=='bus' and p and x.get('column') is not None and p['column']==x['column'] and p['direction']==x['direction'] and (p['days'] is None or x['days'] is None or p['days']==x['days']):      # a row of run numbers part of the way down: the bus of the upper part may go on below it
                p['nos']+=[x['number']]*len(x['segments']); p['segments']=p['segments']+x['segments']; p['days']=p['days'] or x['days']; p['confidence']=max(p['confidence'],x['confidence'],key=['high','medium','low'].index); st['column rejoined']+=1
            else: X.append({**x,'cut':set(),'nos':[x['number']]*len(x['segments'])})
        if t['mode']=='train': st['a part has its own number']+=ownno(X,SEEN)
        for c in (c for x in X for s in x['segments'] for c in s):
            if w:=re.fullmatch(r'(.*[A-Za-z]{4})\W*(LEAVE|ARRIVE)\W*',c['stop']): c['printed_stop']=c.get('printed_stop') or c['stop']; c['stop']=w[1]; st['arrive/leave taken off a name']+=1      # 'Kingston [LEAVE'
            if t['mode']=='bus' and (w:=re.fullmatch(r"(?i)\W*(.{4,}?)\W+(?:union |new )?(?:bus|greyhound|trailways|motor) (?:bus )?(?:sta(?:tion)?|term(?:inal)?|depot|dpt|dep)\W*",c['stop'])) and any(g[2]>=40000 for s in ([c['state']] if c.get('state') else ANY.get(key(w[1]),())) for g in G[s].get(key(w[1]),())): c['printed_stop']=c.get('printed_stop') or c['stop']; c['stop']=w[1]; st['depot with its city']+=1      # 'Charlotte Bus Station'
            if (w:=INTOWN.fullmatch(c.get('printed_stop') or c['stop'])) and not ASIDE_.search(w[1]) and (z:=[c['state']] if c.get('state') else list(ANY.get(key(w[1]),()))) and len(z)==1 and key(w[1]) in G[z[0]]: c['printed_stop']=c.get('printed_stop') or c['stop']; c['stop'],c['state']=w[1],z[0]; st['street with its town']+=1; continue      # Franklin Street (Reading)
            if w:=unstick(c['stop'],c.get('state')): c['printed_stop']=c.get('printed_stop') or c['stop']; c['stop']=w; st['time and lv/ar taken off a name']+=1; SEEN['STUCK '+c['printed_stop'],w,c.get('state') or '']+=1
        for x in X if t['mode']=='train' else []:
            on=[c['stop'] for g in x['segments'] for c in g]
            for c in (c for g in x['segments'] for c in g):
                if w:=alone(c['stop'],c.get('state'),t['operator'],on): c['printed_stop']=c.get('printed_stop') or c['stop']; c['stop'],c['state']=w; c.pop('state_inferred',None); st['a station without its city']+=1; SEEN['STATION '+c['printed_stop'],w[0],w[1]]+=1
        for x in X if t['mode']=='train' else []:      # 'Varr.+Three Forkslye', 'Averyarr': the small words for arrive and leave have grown onto the name
            for c in (c for s in x['segments'] for c in s):
                if not c.get('state') and re.search(r'(?i), ?la\W*$',c['stop']): c['state']='LA'; c['stop']=re.sub(r'(?i), ?la\W*$','',c['stop'])
                if c.get('state')=='LA' and key(c['stop']) not in G['LA']:      # 'Ia.' read as 'La.'
                    w=next((w for w in (c['stop'],re.sub(r'^Ft\.? ?','Fort ',c['stop']),re.sub(r'^Fort ','Ft. ',c['stop'])) if key(w) in G['IA']),None)
                    if w: c['stop']=w; c['state']='IA'; c.pop('printed_stop',None); st['Iowa, not Louisiana']+=1; continue
                if c.get('state') or key(plain(c['stop'])) in ANY: continue
                z=re.sub(r'(?i)^\W*(v?arr?t?|lve?|ar)\W+(?=[a-z]{3})','',c['stop']); o=[re.sub(p,'',z).strip(' .,)-') for p in(r'$',r'(?i)[\W\d_]*(lye|lve|.?ive|zar|arr|ar|lv)\W*$')]
                w=next((w for w in o if w!=c['stop'] and len(key(w))>3 and key(w) in ANY),None)
                if w: c['printed_stop']=c.get('printed_stop') or c['stop']; c['stop']=w; st['arrive/leave taken off a name']+=1; SEEN['OFF '+c['printed_stop'],w,'']+=1
        TREE=t['mode']=='train' and forks.tree([c for x in X for s in x['segments'] for c in s],lambda c:(g:=G.get(c.get('state'),{}).get(key(c['stop']))) and g[0][:2],miles)
        for x in X:
            if t['mode']=='train':      # Kansas City 9:00 ... Minneapolis, Kansas City 1:20, St. Louis: a part that comes back to where it began is two
                S_=[]; cut=set()
                for s in x['segments']: st['town of the state around it']+=ownstate(s)
                for i,s in enumerate(x['segments']):
                    if i in x['cut']: cut.add(len(S_))
                    j=next((j for j in range(3,len(s)-1) if s[0]['stop'][:4]!='' and s[j].get('state')==s[0].get('state') and key(s[j]['stop'])==key(s[0]['stop']) and len({key(c['stop']) for c in s[:j]})>2),None)
                    S_+=[z for w in ([s] if j is None else [s[:j],s[j:]]) for z in feeders(w,st)]; st['came back']+=j is not None
                x['segments']=S_; x['cut']=cut
                if TREE: forks.cut(x,TREE,miles,st,mins)
            segs=[]; part=[]
            # a town bracketed over an "arr." and a "lve." row is printed once: the other row holds only scraps ("T S lve")
            flat=[(i,c) for i,s in enumerate(x['segments']) for c in s if c['time']]
            for a_,(i,c) in enumerate(flat):
                if 'state' in c or not stub(c['stop']): continue
                o=[(d,b) for b in(a_+1,a_-1) if 0<=b<len(flat) and not stub(flat[b][1]['stop']) for d in [((mins(flat[b][1])-mins(c))*(b-a_))%1440] if d<=45]
                near=min(o,key=lambda z:(z[0],z[1]<a_)) if o else None
                arr=re.search(r'(?i)(ar|arr|lv|lve)\W*$',c.get('printed_stop') or c['stop']); c['time']=c['time'] if near and (arr or near[0]==0) else None
                if c['time']: c.update({k:v for k,v in flat[near[1]][1].items() if k in('stop','state','printed_stop','state_inferred')}); st['bracketed']+=1
                else: st['scrap dropped']+=1
            thru=list(dict.fromkeys(c['state'] for s in x['segments'] for c in s if c.get('state')))
            if t['mode']=='bus': looped(x,st)
            if t['mode']=='bus' and len(x['segments'])>1: M_=onward(x,thru,st); x['nos']=[n for n,_ in M_]; x['segments']=[s for _,s in M_]
            num=[]      # the run number of each piece kept
            for si,s in enumerate(x['segments']):
                s=[c for c in s if c['time'] and not JUNK.search(c['stop']) and not re.fullmatch(r'(?i)\W*\([^)]*(railroad|railway|r\. ?r\.|ry\.?|lines)\W*\)\W*',c['stop'])]
                for k_,c in enumerate(s):      # 'Ames, Ia' had been put down as James
                    z=parse(plain(c['printed_stop'])) if c.get('printed_stop') else None
                    if z and z[1]=='LA' and key(z[0]) not in G['LA'] and key(z[0]) in G['IA']: z=(z[0],'IA')
                    if z and z[1] and len(key(z[0]))>3 and key(z[0]) in G.get(z[1],()) and key(z[0])!=key(c['stop']) and key(c['stop']) not in BIG and key(c['stop'])[:4]!=key(z[0])[:4]: s[k_]={**c,'stop':z[0],'state':z[1]}; st['printed name kept']+=1; SEEN[c['stop'],c.get('state'),c['printed_stop']]+=1
                for k_,c in enumerate(s):
                    w=c.get('printed_stop') or c['stop']
                    if c.get('state') and ALONE.match(w) and (t['mode']=='bus' or key(c['stop']) not in BIG): s[k_]=c={k:v for k,v in c.items() if k not in('state','state_inferred','printed_stop')}; c['stop']=w; st['a depot, not a town']+=1
                    elif c.get('state') and c.get('printed_stop') and key(c['stop'])!=(z:=key(clean(plain(w)))) and z in G.get(c['state'],()) and key(c['stop']) not in G[c['state']]: s[k_]={**c,'stop':N.get((z,c['state']),clean(plain(w)))}; st['the town as printed']+=1; SEEN['AS PRINTED '+c['stop'],w,c['state']]+=1      # St. Pauls, N. C. is not St. Paul
                if not s: continue
                m=[mins(c) for c in s]; read=[x_%1440 for x_ in m]; P=place([(a,c['stop'],c.get('state'),c.get('state_inferred')) for a,c in zip(m,s)],t['mode'],thru); q=[]
                for i,c in enumerate(s):      # 'Esperanza (near Puebla)', 'East End (Longueuil)': the one of that name beside the town in brackets, or no town of the map at all, never a namesake far away
                    z=re.fullmatch(r'(.+?) \((?:near )?([^)]+)\)',c['stop']); st_=c.get('state')
                    by=z and G.get(st_,{}).get(key(z[2]))
                    if by and P[i] and P[i][2] and miles(P[i][2],by[0][:2])>60:
                        o=[g[:2] for g in G[st_].get(key(z[1]),()) if miles(g[:2],by[0][:2])<=60]; P[i]=(P[i][0],st_,min(o,key=lambda g:miles(g,by[0][:2]))) if o else None; st['the one beside the town in brackets']+=1
                if t['mode']=='bus':      # 'Madison' between two city depots is the street, not the town
                    nm_=[c.get('printed_stop') or c['stop'] for c in s]; ad=[bool(DEPOT.search(z) or STREET.search(z) and not RURAL.search(z)) and not P[j] for j,z in enumerate(nm_)]
                    for rng in(range(len(s)),range(len(s)-1,-1,-1)):
                        for i in list(rng)[:6]:
                            if P[i] and P[i][2] and any(ad[j] for j in range(max(0,i-2),min(len(s),i+3))) and ',' not in nm_[i]:
                                j=next((j for j in rng if (j>i)==(rng.step>0) and j!=i and P[j] and P[j][2]),None)
                                if j is not None and abs(m[j]-m[i])<=60 and miles(P[i][2],P[j][2])>25+50*abs(m[j]-m[i])/60: P[i]=None; st['street, not town']+=1
                # a namesake far off the road (Oakland, Cal. for Oakland, Ore.): the towns before and after fit together, this one fits neither the way nor the clock
                loc=[i for i,p in enumerate(P) if p and p[2]]; ok_=lambda a,b:miles(P[a][2],P[b][2])<=SPEED[t['mode']][1]+cap(t['mode'],miles(P[a][2],P[b][2]))*(max(0,m[b]-m[a])+60*abs(ZONE.get(P[a][1],1)-ZONE.get(P[b][1],1)))/60
                both=lambda a,i,b:miles(P[a][2],P[i][2])+miles(P[i][2],P[b][2])<=2*SPEED[t['mode']][1]+cap(t['mode'],miles(P[a][2],P[i][2]))*(max(0,m[b]-m[a])+60*abs(ZONE.get(P[a][1],1)-ZONE.get(P[b][1],1)))/60      # there and back, with no hour gained in a state of another time: Rader 7:45, Midway 7:52, Mohawk 8:00 are all in Tennessee
                for a_,i,b_ in zip(loc,loc[1:],loc[2:]):
                    if P[a_] and P[i] and P[a_][2] and not(ok_(a_,i) and ok_(i,b_) and both(a_,i,b_)) and ok_(a_,b_) and miles(P[a_][2],P[i][2])+miles(P[i][2],P[b_][2])>1.6*miles(P[a_][2],P[b_][2])+30:
                        n_=key(P[i][0]); o=[(miles(P[a_][2],g[:2])+miles(g[:2],P[b_][2]),s_,g[:2]) for s_ in ANY.get(n_,()) for g in G[s_][n_]]; o=min(o,key=lambda o:(o[0]>1.4*miles(P[a_][2],P[b_][2])+15 or o[1]!=s[i].get('state'),o)) if o else None; P[i]=(P[i][0],o[1],o[2]) if o and o[0]<=1.4*miles(P[a_][2],P[b_][2])+15 and all(miles(o[2],P[j][2])<=12+SPEED[t['mode']][0]*(abs(m[j]-m[i])+60*abs(ZONE.get(o[1],1)-ZONE.get(P[j][1],1)))/60 for j in(a_,b_)) else None; st['namesake'+(' found' if P[i] else '')]+=1
                # check every hop against the clock: a long hop that lost its overnight gets the day back, any other impossible hop is a break
                last=None; guess=set(); brk=set(); add=0; hop={}; m2=[]
                for i,(a,p) in enumerate(zip(m,P)):
                    a+=add
                    if p and p[2]:
                        if last is not None:
                            la,lp=m2[last],P[last]; d=miles(lp[2],p[2]); z=60*abs(ZONE.get(p[1],1)-ZONE.get(lp[1],1)); v,w0=SPEED[t['mode']]; v=cap(t['mode'],d)
                            if d>w0+v*(max(0,a-la)+z)/60 and t['mode']=='train' and (m[i]//60)%12 in(11,0) and d<=w0+v*(a+120-la+z)/60:      # "i2 10": the letter of a note before 2:10 read as the one of 12:10
                                nx=next((j for j in range(i+1,len(P)) if P[j] and P[j][2]),None)
                                if nx is None or m[nx]+add>=a+120 and miles(p[2],P[nx][2])<=w0+cap(t['mode'],miles(p[2],P[nx][2]))*(m[nx]+add-a-120+60*abs(ZONE.get(p[1],1)-ZONE.get(P[nx][1],1)))/60: a+=120; st['a letter read as the first figure']+=1
                            if d>w0+v*(max(0,a-la)+z)/60:
                                # the wrong half of the day, or a lost night: whichever gives the more ordinary speed
                                typ=20 if p[1]==lp[1]=='BC' else 40 if t['mode']=='train' else 28; o=[(abs(math.log(d/((a-la+u)/60)/typ))+c_,u) for u,c_ in((720,.25 if d<400 else .6),(1440,0)) if a-la+u>0 and d<=w0+v*(a-la+u+z)/60]
                                o=min(o,key=lambda o:o[0]+(o[1]==720)*.12*min(6,len(P)-i-1)) if o and d>=60 else (9,0)      # half a day more turns AM and PM of all that follows, too: from Vancouver to Field it is eighteen hours over the mountains, and twenty from there to Vancouver, and the ten lines below were not all misread
                                if o[0]<1.1: a+=o[1]; add+=o[1]; st['half day restored' if o[1]==720 else 'overnight restored']+=1; guess.add(i) if o[1]==720 else None
                                else: brk.add(i); st['too fast']+=1
                            hop[last]=i
                        last=i
                    m2.append(a)
                for i in [i for i,p in enumerate(P) if p and p[2]]:      # cannot be reached from either neighbour: wrong town
                    prv=[a for a,b in hop.items() if b==i]
                    if (i in brk or hop.get(i) in brk) and (i in brk or not prv) and (hop.get(i) in brk or i not in hop): 
                        if key(P[i][0]) in BIG or ',' in (s[i].get('printed_stop') or s[i]['stop']) and i in(0,len(s)-1): continue      # a city everyone knows: then it is the time that is wrong
                        P[i]=None; st['isolated']+=1; brk.discard(i)
                m=m2; spot={}
                size=lambda p:(G.get(p[1],{}).get(key(p[0])) or [(0,0,0)])[0][2]
                for i,(c,p) in enumerate(zip(s,P)):
                    if p or 'state' in c: continue
                    n=c.get('printed_stop') or c['stop']; dep=DEPOT.search(n) or t['mode']=='bus' and GENERIC.search(n) and not re.search('ferry|bronx',n,re.I)
                    if not dep and (t['mode']!='bus' or not STREET.search(n) or RURAL.search(n)): continue
                    o=[]
                    for r in(range(i-1,-1,-1),range(i+1,len(s))):
                        j=next((j for j in r if P[j] and P[j][2] and j not in spot),None)
                        if j is not None and abs(m[j]-m[i])<=(200 if dep and t['mode']=='train' and abs(i-j)==1 else 45 if dep and abs(i-j)==1 and size(P[j])>=250000 else 20 if dep else 40): o.append((size(P[j]),-abs(m[j]-m[i]),j))
                    o=[x for x in o if x[0]>=(0 if dep else 25000)]
                    if o: j=max(o)[2]; spot[i]=(P[j],address(n)); st['depots and corners']+=1
                for i,(p,a_) in spot.items(): P[i]=p
                inner=set()
                if t['mode']=='bus':      # depots and corners beyond the last suburb belong to the city the bus is heading into (or out of)
                    for ends in(range(len(s)),range(len(s)-1,-1,-1)):
                        run=[]
                        for i in ends:
                            if P[i] and P[i][2] and i not in spot: break
                            run.append(i)
                        else: continue
                        if not run or len(run)>7: continue
                        o=P[i]; ev=[(STREET.search(z) and not re.search(r'(?i)\bj[ce]t',z),DEPOT.search(z)) for z in((s[j].get('printed_stop') or s[j]['stop']) for j in run)]; near=run[-1]; gap=abs(m[near]-m[i])
                        c_=min(METRO,key=lambda b:miles(METRO[b][2],o[2])); D=miles(METRO[c_][2],o[2]); B_=METRO[c_]
                        if D>16 or size(o)>=250000 or any(p and p[:2]==B_[:2] for p in P) or abs(m[run[0]]-m[i])>80 or D>6+50*abs(m[run[0]]-m[i])/60: continue
                        nx=next((P[j] for j in ends if j not in run and j!=i and P[j] and P[j][2] and P[j]!=o),None)
                        if nx and miles(nx[2],B_[2])<D: continue      # it is leaving the city, not entering it
                        if not(any(a for a,_ in ev) and gap>=4 or any(b for _,b in ev) and gap>=8 and size(o)<60000): continue
                        for j in run: spot[j]=(B_,address(s[j].get('printed_stop') or s[j]['stop'])); P[j]=B_; st['city depots']+=1
                        inner|=set(run[1:])
                def signof(i,c,p):      # Oakland between Roseburg and Eugene is not the one in California: it goes by the clock of Oregon
                    v=c.get('told') or p and clocks.behind(c.get('clock'),p[1]); near=min((j for j,(o,r) in enumerate(zip(s,P)) if r and r[1]==p[1]==o.get('state') and o.get('told')),key=lambda j:abs(j-i),default=None) if p and v and v[0] is None and p[1]!=c.get('state') else None
                    return v if near is None else s[near]['told']
                for i,(a,c,p) in enumerate(zip(m,s,P)):
                    far=i in brk
                    st['calls']+=1; st['given']+='state' in c; st['placed']+=p is not None; st['located']+=bool(p and p[2]); st['dropped']+='state' in c and p is None; st['moved']+=bool(p and c.get('state') and p[1]!=c['state']); st['gained']+='state' not in c and p is not None
                    fl=(1 if c.get('type')=='arrive' else 2 if c.get('type')=='depart' else 0)+4*(c.get('stop_type')=='flag')+8*bool(c.get('uncertain'))+16*bool(c.get('rest_or_meal_stop'))+32*far+64*(i in guess)+256*(c.get('stop_type')=='receive_only')+512*(c.get('stop_type')=='discharge_only')+BY(c,t['mode'])+(clocks.code(signof(i,c,p))<<12)+128*(i in inner or i in spot and any(P[j]==P[i] and j not in spot for j in(i-1,i+1,i-2,i+2,i-3,i+3) if 0<=j<len(P)))
                    q.append([a,p or spaced(clean(c['stop'] if t['mode']=='bus' and 'Québec' in str(t['title']) else plain(c['stop']))),fl,(spot[i][1],0) if i in spot else ('Union Bus Depot',0) if p and t['mode']=='bus' and re.search(r'(?i)\bu\W?b\W?d\b',c.get('printed_stop') or c['stop']) else station(p[:2],c.get('printed_stop') or c['stop'],t['operator'],[o[0] for o in P if o]) if p and t['mode']=='train' else corner(p[:2],c.get('printed_stop') or c['stop'],t['operator']) if p and re.match(r'(?:Erie|Baltimore (?:&|and) Ohio) R',t['operator'] or '') else None,c.get('printed_stop') or c['stop'],read[i]])
                segs.append(q); part.append(sum(k<=si for k in x['cut'])); num.append(x['nos'][si] if si<len(x['nos']) else x['number'])
            # a leg that starts where the last one ended, within two hours, is the same journey carrying on
            if t['mode']=='train':      # a rule stands between the stops inside a great city and the rest of the way: the piece in the city belongs to the run
                for i in range(len(segs)-1):
                    u,v=segs[i],segs[i+1]; w_=lambda c:c[1][:2] if isinstance(c[1],tuple) and c[1][2] else None
                    if not u or not v or part[i]!=part[i+1] or len(u)+len(v)<4 or not 0<(v[0][0]-u[-1][0])%1440<=25: continue
                    for city,inn,z in((w_(v[0]),u,1),(w_(u[-1]),v,0)):
                        if city and key(city[0]) in METRO and all(w_(c) in(None,city) for c in inn) and any(w_(c)==city for c in inn) and (inn[-1][0]-inn[0][0])%1440<=60 and len({w_(c) for c in (v if z else u)}-{None})>1:
                            d=(v[0][0]-u[-1][0])%1440+u[-1][0]-v[0][0]; segs[i+1]=u+[[a+d,*r] for a,*r in v]; segs[i]=[]; st['stops in the city rejoined']+=1; break
                keep_=[i for i,q in enumerate(segs) if q]; segs=[segs[i] for i in keep_]; part=[part[i] for i in keep_]
            J=[]; at=[]; old=[]; oldx=[]; JN=[]; two=lambda l:len({nm(c) for c in l}-{None})>1      # at: the printed part each piece ends with; old: pieces as they were before something was added
            nm=lambda c:c[1][:2] if isinstance(c[1],tuple) else None
            # from one piece to the next: Troy 9:15 PM Mountain time, 8:15 PM Pacific time, and Lima 4:24, Decatur 4:15, where Central time begins: the clock goes back and the train goes on
            back=lambda a,b:t['mode']=='train' and (b[0]-a[0])%1440>=1380 and (nm(a)==nm(b) or (ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1))*60+(b[0]-a[0])%1440-1440>0)
            gap_=lambda a,b:(b[0]-a[0])%1440-1440*back(a,b)
            far_=lambda l:(lambda g:sum(miles(u,v) for u,v in zip(g,g[1:]))/(len(g)-1) if len(g)>1 else 0)([c[1][2] for c,d_ in zip(l,[None,*l]) if nm(c) and c[1][2] and (d_ is None or nm(d_)!=nm(c))])      # miles from stop to stop
            pt__=lambda l:next((c[1][2] for c in l if nm(c) and c[1][2]),None)
            onward_=lambda o,q:(g:=o[-1][1][2]) and (h:=q[0][1][2]) and (f:=pt__(o)) and (e:=pt__(q[::-1])) and (miles(f,h)>miles(f,g) or miles(g,h)<3 and miles(f,e)>miles(f,g) and miles(g,e)>miles(h,e)-3)      # hardly a mile apart, which of the two lies farther out cannot be told from the map; where the train is going can
            wait_=lambda a,b:(b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)))%1440      # by one clock: Columbus, Georgia 7:50 Eastern time, Phenix City, Alabama 6:59 Central time
            near_=lambda o,q:len(o)>1 and len(q)>1 and nm(o[-1]) and nm(q[0]) and o[-1][1][2] and q[0][1][2] and 0<wait_(o[-1],q[0])<=(20 if miles(o[-1][1][2],q[0][1][2])<3 else 12) and miles(o[-1][1][2],q[0][1][2])<=min(10,wait_(o[-1],q[0])) and not {nm(c) for c in q if nm(c)}&{nm(c) for c in o} and onward_(o,q)
            lone=t['mode']=='train' and len(segs)>1 and all(len(q)==1 for q in segs)      # an express that calls at Atlanta, Anniston and Birmingham only, far apart in the column: No. 47, the Southerner
            for qi,q in enumerate(segs):
                for ji in range(len(J)-1,-1,-1):
                    b=J[ji]
                    if nm(q[0]) and nm(q[0])==nm(b[-1]) and gap_(b[-1],q[0])<=(150 if part[qi]!=part[at[ji]] or t['mode']=='train' else 120) and not {nm(c) for c in q[1:] if nm(c)}&{nm(c) for c in b[:-1]}:
                        if t['mode']=='bus' and (not onebus(num[qi],JN[ji]) or any(v and nm(v[0])==nm(q[0]) and onebus(num[z],JN[ji]) and (v[0][0]-b[-1][0])%1440<(q[0][0]-b[-1][0])%1440 for z,v in enumerate(segs[qi+1:qi+4],qi+1))): continue      # Vallejo 7:35: 8:05 to Napa is another bus, the one of 7:45 to San Francisco printed below it goes on
                        if t['mode']=='train' and len(b)>1 and gap_(b[-1],q[0])>20 and any(part[z]==part[qi] and len(v)>1 and two(v) and nm(v[0])==nm(q[0]) and 0<=gap_(b[-1],v[0])<gap_(b[-1],q[0])-20 for z,v in enumerate(segs[qi+1:qi+5],qi+1)): st['the part that leaves first goes on']+=1; continue      # Powhatan Arrow: it does not wait for hours when the column goes on at once further down
                        if t['mode']=='bus' and gap_(b[-1],q[0])>=20 and any(far_(u)>=100 and len({nm(c) for c in u}-{None})>=5 and far_(v)<=15 for u,v in((b,q),(q,b))): st['a connection, not the bus']+=1; continue      # Key West, Miami, Jacksonville, Washington, New York 10:42 | New York 12:05, Hackensack, Suffern ...: the buses that meet this one
                        if t['mode']=='train':      # sections from several cities feed one train: each of them carries on
                            for jo in range(ji):
                                o=J[jo]
                                if len(o)>1 and (at[jo]>=at[ji]-6 and nm(o[-1])==nm(q[0]) and (q[0][0]-o[-1][0])%1440<=150 or at[jo]==qi-2 and part[at[jo]]==part[qi] and near_(o,q)) and not {nm(c) for c in q[1:] if nm(c)}&{nm(c) for c in o[:-1]}: d=o[-1][0]+gap_(o[-1],q[0])-q[0][0]; J[jo]=o+[[a+d,*r] for a,*r in q]; at[jo]=qi; st['section joined']+=1
                        old.append((list(b),at[ji])); d=b[-1][0]+gap_(b[-1],q[0])-q[0][0]; b+=[[a+d,*r] for a,*r in q]; at[ji]=qi; st['joined']+=1
                        if t['mode']=='bus': JN[ji]=JN[ji] or num[qi]
                        break
                else:
                    # a long run without a printed stop (an overnight express) was cut in two: rejoin when the gap fits a normal speed
                    ji=next((i for i,k_ in enumerate(at) if k_==qi-1),None); b=None if ji is None else J[ji]; ok=False      # only the part printed right before
                    if b and ((one_:=part[qi]==part[at[ji]]) or t['mode']=='train' and num[qi] and num[qi]==num[at[ji]]) and (t['mode']!='bus' or onebus(num[qi],JN[ji])) and (len(b)>1 or len(q)>1 or lone and num[qi]) and nm(q[0]) and nm(b[-1]) and q[0][1][2] and b[-1][1][2] and not {nm(c) for c in q if nm(c)}&{nm(c) for c in b}:
                        dt=gap_(b[-1],q[0]); D=miles(b[-1][1][2],q[0][1][2]); z_=60*(ZONE.get(q[0][1][1],1)-ZONE.get(b[-1][1][1],1)); lo,hi=(24 if D>100 else 20 if lone or (D<=60 and dt<=110 or dt<=240) and len(q)>1 and len(b)>1 and part[qi]==part[at[ji]] else 28,72) if t['mode']=='train' else (24,46); o=next((c[1][2] for c in b if nm(c) and c[1][2]),None)
                        ok=D>=(3 if lone else 25) and dt>-60 and dt+z_>0 and (dt>0 and lo<=D/(dt/60)<=hi or lo<=D/((dt+z_)/60)<=hi) and (len(b)<2 or miles(o,q[0][1][2])>miles(o,b[-1][1][2])+.5*D) and (one_ or qi not in x.get('forks',()) and D>=100 and 0<dt+z_<=900 and 32<=D/((dt+z_)/60)<=62)      # the Cleveland Limited, No. 58: East Cleveland 8:39 PM, and further down the page Harmon 6:52 AM
                        st['a night without a stop']+=ok and not one_
                        if ok and t['mode']=='train' and not two(b) and two(q) and qi>1 and part[qi-2]==part[qi]:      # New York 1:30, Trenton 2:33, (Atlantic City 1:40), Philadelphia 3:12: one small city between them, off the line. The train goes on from the line above, and the city feeds it. A big city has cars of its own, Norfolk for Florida. Not a town on the way with a wrong minute: Savanna 1:13, Dubuque 1:55, La Crosse 4:26
                            for i_,o_ in enumerate(J):
                                if at[i_]!=qi-2 or not two(o_) or not nm(o_[-1]) or not o_[-1][1][2] or {nm(c) for c in q if nm(c)}&{nm(c) for c in o_}: continue
                                e_=(q[0][0]-o_[-1][0])%1440; f_=miles(o_[-1][1][2],q[0][1][2]); h_=pt__(o_)
                                if 8<=f_<=80 and 0<e_<=600 and max((g[2] for g in G.get(b[0][1][1],{}).get(key(b[0][1][0]),())),default=0)<100000 and 24<=60*f_/e_<=72 and miles(o_[-1][1][2],b[-1][1][2])+D>=1.2*f_+4 and miles(h_,q[0][1][2])>miles(h_,o_[-1][1][2])+.5*f_: SEEN['FEEDS '+nm(b[0])[0],nm(q[0])[0],'after '+nm(o_[-1])[0]]+=1; b.append([b[-1][0]+dt,*q[0][1:]]); ji=i_; b=o_; dt=e_; st['past a city that feeds the train']+=1; break
                        if not ok and t['mode']=='train' and len(b)>1 and len(q)>1: ok=0<dt+z_<=(120 if D<3 and land(b[-1][1][1])!=land(q[0][1][1]) else 20 if D<3 else 12) and D<=10 and D<=dt+z_ and onward_(b,q); st['joined across a rule']+=ok      # Floral Park 1:17, a line across the page, Stewart Manor 1:20; North Portal 1:30, Portal 3:20, with the customs and another clock between them
                    if not ok and b and t['mode']=='train' and (len(b)>1 and len(q)>1):      # the last town before the gap could not be read: Trinidad 5:45, "Clavton" 8:23, Texline 8:37
                        u,v=(next((c for c in l[:3] if nm(c) and c[1][2]),None) for l in (b[::-1],q))
                        if u and v and (u is not b[-1] or v is not q[0]) and 0<(q[0][0]-b[-1][0])%1440<=240 and not {nm(c) for c in q if nm(c)}&{nm(c) for c in b}:
                            dt=(q[0][0]-b[-1][0])%1440; w_=dt+b[-1][0]-u[0]+v[0]-q[0][0]; D=miles(u[1][2],v[1][2]); o=next(c[1][2] for c in b if nm(c) and c[1][2])
                            ok=D>=8 and w_>0 and 20<=D/(w_/60)<=72 and miles(o,v[1][2])>miles(o,u[1][2])+.5*D; st['joined past an unread town']+=ok
                    if not ok and t['mode']=='train' and qi>1 and part[qi]==part[qi-2]:      # a branch printed in the middle of the column: Great Notch 6:03, (Great Notch 6:04, Essex Fells 6:20), Little Falls 6:08
                        o_=next((o for o,k in reversed(old) if two(segs[qi-1]) and k==qi-2 and nm(o[-1])==nm(segs[qi-1][0]) and near_(o,q)),None); i_=next((i for i,k in enumerate(at) if k==qi-2 and not two(segs[qi-1]) and near_(J[i],q)),None)
                        if o_: J.append(list(o_)); at.append(qi-2); i_=len(J)-1
                        if i_ is not None: ji=i_; b=J[ji]; dt=gap_(b[-1],q[0]); ok=True; st['joined past a branch']+=1
                    if not ok and t['mode']=='train' and nm(q[0]) and q[0][1][2]:      # the same over a connection printed in between: a bus to Peoria, or a train that leaves from where this one stopped
                        for o_,k_,ji_ in sorted([(J[i],at[i],i) for i in range(len(J))]+[(o,k,None) for o,k in old+oldx],key=lambda z:-z[1]):
                            if not 2<=qi-k_<=3 or part[qi]!=part[k_] or len(o_)<2 and len(q)<2 or not nm(o_[-1]) or not o_[-1][1][2] or {nm(c) for c in q if nm(c)}&{nm(c) for c in o_}: continue
                            # New Haven 8:35 | Hartford 9:52, Springfield 10:38 | Providence 10:52, Boston 11:50: two lines side by side. No train is in Springfield and fourteen minutes later in Providence
                            beside=lambda g:two(o_) and two(q) and nm(g[0]) and g[0][1][2] and (-900<=(g[0][0]-o_[-1][0]+720)%1440-720<=-3 or (h_:=miles(o_[-1][1][2],g[0][1][2]))>=25 and h_>12+80*max(0,(g[0][0]-o_[-1][0]+720)%1440-720)/60 or nm(g[-1]) and g[-1][1][2] and (h_:=miles(g[-1][1][2],q[0][1][2]))>=25 and h_>12+80*max(0,(q[0][0]-g[-1][0]+720)%1440-720)/60)
                            if not all(len({nm(c) or c[1] for c in segs[z]})<2 or nm(segs[z][0])==nm(o_[-1]) or nm(segs[z][-1])==nm(q[0]) or beside(segs[z]) for z in range(k_+1,qi)) or ji_ is None and any(o is o_ for o,_ in oldx) and not all(beside(segs[z]) or not two(segs[z]) and nm(segs[z][0]) and any(nm(segs[y][0])==nm(segs[z][0]) for y in range(z+1,qi)) for z in range(k_+1,qi)) or any(nm(u) and nm(u)==nm(w) and (w[0]-u[0])%1440>=240 for u,w in zip([o_[-1],*q],q)): continue      # San Antonio 2:15 PM, 7:55 PM, Little Rock, St. Louis: a connection that waits
                            dt=(q[0][0]-o_[-1][0])%1440; D=miles(o_[-1][1][2],q[0][1][2]); o=next(c[1][2] for c in o_ if nm(c) and c[1][2])
                            if not(D>=25 and 0<dt<=1000 and 28<=D/(dt/60)<=72 and miles(o,q[0][1][2])>miles(o,o_[-1][1][2])+.5*D): continue
                            # not from Cincinnati when the train has already come to Grafton: a winding line is slow as the crow flies. Nor from St. Paul when it has come to Butte, and only a town on a branch (Helena) stands between
                            nearer=next((i for i in range(len(J)-1,-1,-1) if J[i] is not o_ and k_<at[i]<qi and all(len({nm(c) or c[1] for c in segs[z]})<2 for z in range(at[i]+1,qi)) and part[at[i]]==part[qi] and len(J[i])>len(o_) and nm(J[i][-1]) and J[i][-1][1][2] and [nm(c) for c in J[i][:len(o_)]]==[nm(c) for c in o_] and not {nm(c) for c in q if nm(c)}&{nm(c) for c in J[i]} and 25<=(h_:=miles(J[i][-1][1][2],q[0][1][2]))<.6*D and 16<=h_/max(1,(q[0][0]-J[i][-1][0])%1440/60)<=72),None)
                            if nearer is not None: ok=True; ji=nearer; b=J[ji]; dt=(q[0][0]-b[-1][0])%1440; st['joined on a slow line']+=1; break
                            # Washington 8:40 | Washington 10:00, New Haven 3:35 | Springfield 6:17 | New London 4:38: from the town where the branch left, and not from Washington
                            left=next((l[:w+1] for l in reversed(J) if l is not o_ and len(l)>len(o_)+1 and [nm(c) for c in l[:len(o_)]]==[nm(c) for c in o_] for w in range(len(l)-1,len(o_)-1,-1) if nm(l[w]) and l[w][1][2] and 8<=(h_:=miles(l[w][1][2],q[0][1][2]))<.6*D and 28<=60*h_/max(1,(q[0][0]-l[w][0])%1440)<=72 and not {nm(c) for c in q if nm(c)}&{nm(c) for c in l[:w+1]}),None)
                            if left: J.append(list(left)); at.append(k_); ji=len(J)-1; b=J[ji]; dt=(q[0][0]-b[-1][0])%1440; ok=True; st['joined where the branch left']+=1; break
                            ok=True; st['joined over a connection']+=1
                            for z in range(k_+1,qi):      # the other line feeds the train too: Springfield, Hartford, New Haven
                                jz=next((i for i,k in enumerate(at) if k==z and J[i] is not o_ and len(J[i])>1 and nm(J[i][-1]) and J[i][-1][1][2]),None)
                                if jz is None or not beside(segs[z]) or {nm(c) for c in q if nm(c)}&{nm(c) for c in J[jz]}: continue
                                l_=J[jz][-1]; e_=(q[0][0]-l_[0])%1440; f_=miles(l_[1][2],q[0][1][2])
                                if 8<=f_<=150 and 18<=60*f_/max(1,e_)<=72: d=l_[0]+e_-q[0][0]; J[jz]=J[jz]+[[a+d,*r] for a,*r in q]; at[jz]=qi; st['the other line joined too']+=1
                            if ji_ is None: J.append(list(o_)); at.append(k_); ji_=len(J)-1
                            ji=ji_; b=J[ji]; break
                    if not ok and t['mode']=='train' and nm(q[0]) and q[0][1][2]:      # a city that stands alone above or below the rest: Los Angeles 8:00, (Long Beach 6:40), Pasadena 8:28
                        pt_=lambda c:c[1][2] if nm(c) else None
                        lone=lambda l:len({nm(c) or c[1] for c in l})<2
                        for i in sorted(range(len(J)),key=lambda i:-at[i]):
                            o_=J[i]
                            if not 1<=qi-at[i]<=3 or part[qi]!=part[at[i]] or lone(o_) and lone(q) or not lone(o_) and not lone(q) and at[i]!=qi-1 or not nm(o_[-1]) or not o_[-1][1][2] or {nm(c) for c in q if nm(c)}&{nm(c) for c in o_} or not all(lone(segs[z]) for z in range(at[i]+1,qi)): continue
                            dt=(q[0][0]-o_[-1][0])%1440; D=miles(o_[-1][1][2],q[0][1][2]); e=next((c[1][2] for c in (reversed(q) if lone(o_) else o_) if nm(c) and c[1][2]),None)
                            if not(1<=D<25 and 0<dt<=20+3*D and D/(dt/60)<=(65 if lone(o_) or lone(q) else 75) and e and (miles(o_[-1][1][2],e)>miles(q[0][1][2],e) if lone(o_) else (miles(q[0][1][2],e)>miles(o_[-1][1][2],e) or not lone(q) and D<15 and dt<=45) and (lone(q) or pt_(q[-1]) and (miles(pt_(q[-1]),o_[-1][1][2])>miles(pt_(q[-1]),q[0][1][2]) or D<15 and dt<=45)))): continue
                            ok=True; ji=i; b=J[i]; st['lone city rejoined']+=1; st['express rejoined']-=1; break
                    # 'Arrive San Diego 3:15', 'Leave Los Angeles 6:55': the column has reached Los Angeles by another branch, and goes on from there. Not when that branch came through the first town too: Atlanta, Chattanooga, Nashville
                    if ok and b[-1][2]&3==1 and q[0][2]&3==2 and nm(b[-1])!=nm(q[0]) and (via:=[g for z,g in enumerate(segs) if z!=qi and part[z]==part[qi] and any(nm(c)==nm(q[0]) and 0<=(q[0][0]-c[0])%1440<=720 for c in g[1:])]) and not any(nm(c)==nm(b[-1]) for g in via for c in g): ok=False; st['goes on from another branch']+=1
                    # the train and a connection run together in the reading: Chicago 7:30, Cedar Rapids 10:55, (Des Moines 9:30), Ames 12:31, Omaha. The clock goes back at the connection and on after it
                    if not ok and t['mode']=='train' and ji is not None and part[qi]==part[at[ji]]:
                        b=J[ji]; pt=lambda c:c[1][2] if nm(c) else None; hit=None
                        if pt(b[0]) and pt(b[-1]) and pt(q[0]) and pt(q[-1]):
                            for k_ in [(0,j) for j in range(1,min(4,len(q)-2))]+[(j,0) for j in range(1,min(4,len(b)-2))]:
                                b_=b[:len(b)-k_[0]]; q_=q[k_[1]:]; x_,y_=b_[-1],q_[0]
                                if len(b_)<2 or len(q_)<3 or not pt(x_) or not pt(y_) or {nm(c) for c in q_ if nm(c)}&{nm(c) for c in b_} or (q[0][0]-b[-1][0])%1440<=720: continue
                                dt=(y_[0]-x_[0])%1440; D=miles(pt(x_),pt(y_)); w_=miles(pt(b_[0]),pt(q_[-1]))
                                if D>=25 and 0<dt<=300 and 32<=D/(dt/60)<=70 and miles(pt(b_[0]),pt(y_))>miles(pt(b_[0]),pt(x_))+.75*D and miles(pt(x_),pt(q_[-1]))>miles(pt(y_),pt(q_[-1]))+.75*D and miles(pt(b_[0]),pt(x_))+D+miles(pt(y_),pt(q_[-1]))<1.2*w_: hit=(b_,q_,dt,k_); break
                        if hit:
                            b_,q_,dt,k_=hit; d=b_[-1][0]+dt-q_[0][0]; J[ji]=b_+[[a+d,*r] for a,*r in q_]; at[ji]=qi; st['joined round a connection']+=1
                            J.append(q[:k_[1]+1] if k_[1] else b[len(b)-k_[0]-1:]); at.append(qi-1 if k_[0] else qi); continue
                    if ok and t['mode']=='train' and ji is not None:
                        oldx.append((list(b),at[ji])); g_=segs[at[ji]]      # Boston 9:00, Providence 10:00 | Springfield 10:30, Hartford 11:13 | New Haven 12:30: the line above feeds the train as well
                        for i in range(len(J)):
                            o_=J[i]
                            if i==ji or not two(q) or not two(J[i]) or not two(g_) or not 0<at[ji]-at[i]<=2 or part[at[i]]!=part[qi] or len(o_)<2 or not nm(o_[-1]) or not o_[-1][1][2] or not nm(q[0]) or not q[0][1][2] or not nm(g_[0]) or not g_[0][1][2] or {nm(c) for c in q if nm(c)}&{nm(c) for c in o_}: continue
                            u_=(g_[0][0]-o_[-1][0]+720)%1440-720; h_=miles(o_[-1][1][2],g_[0][1][2]); e_=(q[0][0]-o_[-1][0])%1440; f_=miles(o_[-1][1][2],q[0][1][2])
                            if (h_>=25 and (u_<=-3 or h_>12+80*max(0,u_)/60) or nm(g_[0])==nm(o_[-1]) and u_<=-3) and f_>=25 and e_<=1000 and 28<=60*f_/max(1,e_)<=72: d=o_[-1][0]+e_-q[0][0]; J[i]=o_+[[a+d,*r] for a,*r in q]; at[i]=qi; st['the line above joined too']+=1
                    if ok and t['mode']=='train' and ji is not None and two(q) and not two(b) and at[ji]==qi-1:      # Chicago 8:10 | St. Louis 9:32 | North Cairo 14:15: two starts, one above the other, and no train is in both
                        for i,o_ in enumerate(J):
                            if two(o_) or at[i]!=qi-2 or part[qi-2]!=part[qi] or not nm(o_[-1]) or not o_[-1][1][2] or not nm(b[-1]) or not b[-1][1][2] or nm(o_[-1]) in {nm(c) for c in q}: continue
                            u_=(b[-1][0]-o_[-1][0]+720)%1440-720; h_=miles(o_[-1][1][2],b[-1][1][2]); e_=(q[0][0]-o_[-1][0])%1440; f_=miles(o_[-1][1][2],q[0][1][2])
                            if h_>=60 and h_>12+80*max(0,u_)/60 and f_>=60 and 24<=60*f_/max(1,e_)<=72: d=o_[-1][0]+e_-q[0][0]; J[i]=o_+[[a+d,*r] for a,*r in q]; at[i]=qi; st['the start above joined too']+=1; break
                    if ok and t['mode']=='train' and nm(b[-1]) and len(b)>1:      # lines that came together before go on together: from New Orleans, St. Louis and Memphis to El Paso, 8:50, and on to Tucson
                        same_=lambda o_,k: o_ is not b and len(o_)>1 and nm(o_[-1])==nm(b[-1]) and (o_[-1][0]-b[-1][0])%1440==0 and k>=at[ji]-1 and part[k]==part[at[ji]] and not {nm(c) for c in q if nm(c)}&{nm(c) for c in o_}
                        have_={(nm(b[0]),b[0][0]%1440)}
                        for i,o_ in [*enumerate(J),*((None,o) for o,k in oldx if two(q) and same_(o,k))]:
                            if i is not None and not same_(o_,at[i]) or (h_:=(nm(o_[0]),o_[0][0]%1440)) in have_: continue
                            have_.add(h_); d=o_[-1][0]+dt-q[0][0]; o_=o_+[[a+d,*r] for a,*r in q]; st['went on together']+=1
                            if i is None: J.append(o_); at.append(qi)
                            else: J[i]=o_; at[i]=qi
                    if ok: d=b[-1][0]+dt-q[0][0]; b+=[[a+d,*r] for a,*r in q]; at[ji]=qi; st['express rejoined']+=1
                    else: J.append(q); at.append(qi); JN.append(num[qi] if t['mode']=='bus' else None)
            if t['mode']=='train': st['a city above or below the rest']+=cities(J,at,segs); st['past a side trip']+=sidetrips(J)
            for j_,q in enumerate(J):
                if len({c[1][:2] if isinstance(c[1],tuple) else c[1] for c in q})<2: st['single']+=1; continue
                no=JN[j_] if t['mode']=='bus' else x['number']; no=re.sub(r'\b(\w+)-\1\b',r'\1',no) if no else None; T.extend([no if no and len(no)<16 and re.search(r'\w',no) else None,x['days'],x['confidence'],o_,x.get('train_name'),(x['column'],x['direction'],x['beside']) if x.get('beside') and x.get('column') is not None else x.get('column') and (x['column'],x['direction'])] for o_ in(aside(q,t['operator']) if t['mode']=='train' else [q]))
        if t['mode']=='train':      # the same where the column was read as two trips of one number
            by=defaultdict(list)
            for r in T: by[r[0]].append(r)
            for no,rows in by.items():
                if no is None or not 2<=len(rows)<=12: continue
                J=[r[3] for r in rows]; k=sidetrips(J)
                if k: st['past a side trip']+=k; T[:]=[r for r in T if not any(r is o for o in rows)]+[[no,*rows[0][1:3],q,*rows[0][4:]] for q in J]
        if T: out.append(({k:t.get(k) for k in('id','mode','operator','operator_from','table','title','effective')},t['source']['pdf_page'],T))
    for k,v in SEEN.items(): st['KEPT '+' / '.join(map(str,k))]+=v
    return out,st
def ownno(X,SEEN):
    """The heading at the top of a column names all its trains, and one further down the train of that part: 5-37 from Montreal and 37 below it, from Toronto, are the trains 5 and 37. X: the parts of the columns in the order in which the trains
    go, those that are read upwards from the foot of the page -> how many"""
    n=0; no=lambda x:re.findall(r'\d+[A-Za-z]?',x['number'] or ''); by=defaultdict(list)
    for x in X:
        if x.get('column') is not None: by[x['column'],x['direction']].append(x)
    for (c,way),l in by.items():
        top=l[0] if way=='down' else l[-1]; its=no(top); low={v for x in l if x is not top for v in no(x)}; rest=[v for v in its if v not in low]
        if len(its)>1 and low&set(its) and rest: SEEN['OWN NUMBER '+top['number'],'-'.join(rest),'/'.join(x['number'] or '-' for x in l)]+=1; top['number']='-'.join(rest); top['nos']=[top['number']]*len(top['nos']); n+=1
    return n
def cities(J,at,segs):
    """Chicago 8:10, St. Louis 9:32, North Cairo 2:15 ...: two cities at the head of a column, one above the other, from where the train and its cars start; a rule or an arrow stands between them and the rest. Each of them goes to the first town below at the pace of a train.
    The outermost is the start of the train, the others are ways of their own as far as that town. So too at the foot. J: the pieces of the column, at: the part of it that each ends with, segs: these parts -> how many"""
    nm=lambda c:c[1][:2] if isinstance(c[1],tuple) and c[1][2] else None; two=lambda l:len({nm(c) for c in l}-{None})>1; lone=lambda l:bool(l) and nm(l[0]) is not None and len({nm(c) for c in l})==1; n=0; big=[z for z,q in enumerate(segs) if two(q)]
    real=lambda a,b:(b[0]-a[0]+60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1)))%1440; pace=lambda a,b:(d:=miles(a[1][2],b[1][2]))>=8 and 22<=60*d/max(1,real(a,b))<=72
    move=lambda l,d:[[c[0]+d,*c[1:]] for c in l]; printed=lambda a,b:real(a,b)-60*(ZONE.get(b[1][1],1)-ZONE.get(a[1][1],1))
    for i,o in list(enumerate(J)):
        if not lone(o): continue
        k=at[i]
        if not big:
            if i==0 and len(J)==2 and lone(J[1]) and nm(o[0])!=nm(J[1][0]) and pace(o[-1],J[1][0]): J[0]=o+move(J[1],o[-1][0]+printed(o[-1],J[1][0])-J[1][0][0]); J[1]=[]; n+=1
            break
        for end,z in ((0,big[0]),(1,big[-1])):
            if (k>z) if not end else (k<z): continue
            q=[c for c in segs[z] if nm(c)]; v,e=(q[-1],q[0]) if end else (q[0],q[-1]); u=o[0] if end else o[-1]
            if any(nm(c)==nm(u) for c in q) or not pace(*((v,u) if end else (u,v))) or miles(u[1][2],e[1][2])<.75*miles(u[1][2],v[1][2]): continue
            P=[(len(p),w,x) for w,p in enumerate(J) if len(p)>1 for x,c in enumerate(p) if nm(c)==nm(v) and (c[0]-v[0])%1440==0]
            if not P or any(nm(c)==nm(u) for _,w,_ in P for c in J[w]): continue
            _,w,x=max(P); p=J[w]; v=p[x]; own=move(o,v[0]+printed(v,u)-u[0] if end else v[0]-printed(u,v)-u[0]); rest=p[x+1:] if end else p[:x]; its=next((y for y,s in enumerate(segs) if lone(s) and rest and lone(rest) and nm(s[0])==nm(rest[0]) and (s[0][0]-rest[0][0])%1440==0),None)
            if not rest or its is not None and (its<k if end else its>k):      # it stands farther out than the one that has been joined
                J[w]=p[:x+1]+own if end else own+p[x:]
                if rest: J.append([list(v)]+[list(c) for c in rest] if end else [list(c) for c in rest]+[list(v)]); at.append(at[w])
            else: J.append([list(v)]+own if end else own+[list(v)]); at.append(at[w])
            J[i]=[]; n+=1; break
    return n
def sidetrips(J):
    """A trip aside, printed out and back inside the column of a train: El Reno 4:00, (Oklahoma City 4:40), (Oklahoma City 2:55, El Reno 3:40), El Reno 4:00, Chickasha 4:35. The Texas Rocket goes from Kansas City to Dallas,
    and Oklahoma City has a train of its own from El Reno and one to it. The junction stands twice at the same minute, in one piece or in two; J is changed in place -> how many"""
    nm=lambda c:(re.sub(r'\W*\(.*','',c[1][0]),c[1][1]) if isinstance(c[1],tuple) else None; pt=lambda c:c[1][2] if nm(c) else None; towns=lambda l:{nm(c) for c in l}-{None}; n=0
    def through(a,mid,z,at):      # before, aside, after: does the train go on past the junction?
        S=nm(at); A,Z,M=towns(a)-{S},towns(z)-{S},towns(mid)-{S}
        if not A or not Z or not M or A&(Z|M) or Z&M: return False
        u,v=next((pt(c) for c in a if pt(c)),None),next((pt(c) for c in z[::-1] if pt(c)),None)
        return bool(u and v and miles(u,at[1][2])+miles(at[1][2],v)<=1.4*miles(u,v)+5)      # Aurora, Wheaton, Elgin: two trains that meet, and none turns round there
    def turns(out,inn,S): u,v=next((nm(c) for c in out[::-1] if nm(c)),None),next((nm(c) for c in inn if nm(c)),None); return bool(u and u==v!=S)      # it comes back from the town it went to. The cars of the Texas Special for Fort Worth go on from there
    fresh=lambda l:[list(c) for c in l]      # the junction stands in both, and later steps move times where they are
    def go_on(a,i,z,m): d=a[i][0]-m; return a[:i+1]+[[c[0]+d,*c[1:]] for c in z]
    def one():
        for x,a in enumerate(J):
            for i in range(1,len(a)-3):      # in one piece
                if not nm(a[i]) or not a[i][1][2]: continue
                for j in range(len(a)-2,i+2,-1):
                    if nm(a[j])!=nm(a[i]) or (a[j][0]-a[i][0])%1440: continue
                    k=next((k for k in range(i+1,j+1) if (a[k][0]-a[k-1][0])%1440>720),None)
                    if k is None or not through(a[:i],a[i+1:j],a[j+1:],a[i]) or not turns(a[i+1:k],a[k:j],nm(a[i])): continue
                    J[x]=go_on(a,i,a[j+1:],a[j][0]); J.append(fresh(a[i:k])); J.append(fresh(a[k:j] if nm(a[j-1])==nm(a[i]) else a[k:j+1])); return True
            for y,b in enumerate(J):      # in two
                if x==y: continue
                for i in range(1,len(a)-1):
                    if not nm(a[i]) or not a[i][1][2]: continue
                    j=next((j for j in range(len(b)-2,0,-1) if nm(b[j])==nm(a[i]) and (b[j][0]-a[i][0])%1440==0),None)
                    if j is None: continue
                    if not through(a[:i],a[i+1:]+b[:j],b[j+1:],a[i]) or not turns(a[i+1:],b[:j],nm(a[i])): break
                    J[x]=go_on(a,i,b[j+1:],b[j][0]); J[y]=fresh(b[:j] if nm(b[j-1])==nm(a[i]) else b[:j+1]); J.append(fresh(a[i:])); return True
    while n<6 and one(): n+=1
    J[:]=[q for q in J if len(towns(q))>1] if n else J
    return n
def placed_():
    """what the placing of the trips depends on, but for the pages: the maps, and the code from here up and in mend.py down to its first later step"""
    import hashlib; h=hashlib.md5(); mine=(R/'tools/build_site.py').read_text(encoding='utf8').split('\ndef settled(')[0]; its=(R/'tools/mend.py').read_text(encoding='utf8').split('\n# --- after the towns are settled')
    assert len(its)==2
    for x in(mine,its[0],(R/'tools/stations.py').read_text(encoding='utf8'),(R/'tools/forks.py').read_text(encoding='utf8'),repr(clocks.HOME),repr([os.stat(R/f'work/geo/{c}.txt')[6:9:2] for c in LANDS])): h.update(x.encode())
    return h.hexdigest()
def pages(F):
    """the trips of every page with their towns, and what was counted. A page is done again only when it, the great cities of its companies, the maps or the code are not the same as the last time (FRESH=1: all of them)"""
    global SERVES; import hashlib,pickle; keep=R/'work/placed.pkl'; SERVES,of=serves(F); code=placed_(); had={}
    if keep.exists() and not os.environ.get('FRESH'):
        with open(keep,'rb') as f_: had=pickle.load(f_)
        if not isinstance(had,dict): had={}
    said={f:hashlib.md5(code.encode()+repr(sorted((*map(str,o),sorted(SERVES[o])) for o in of.get(f,()) if o in SERVES)).encode()+f.read_bytes()).hexdigest() for f in F}; todo=[f for f in F if had.get(f.name,('',))[0]!=said[f]]
    if len(todo)<9: new=[one(f) for f in todo]
    else:
        with ProcessPoolExecutor(14,initializer=init,initargs=(SERVES,)) as e: new=list(e.map(one,todo,chunksize=6))
    if todo:
        had={f.name:had.get(f.name) for f in F}|{f.name:(said[f],*o) for f,o in zip(todo,new)}; t_=keep.with_suffix(f'.{os.getpid()}')
        with open(t_,'wb') as f_: pickle.dump(had,f_,5)
        os.replace(t_,keep)
    st=Counter(); A=[]
    for f in F: _,o,k=had[f.name]; A+=o; st+=k
    return A,st,len(todo)
def stations_with_ends(PL,sl,ops):
    """stations.txt as [place, station, companies whose trains begin and end there, companies whose other trains call there], null for every other one"""
    import stations; at={(p[0],p[1]):i for i,p in reversed(list(enumerate(PL)))}; nick=defaultdict(list); out=[]
    for o,i in ops.items(): nick[stations.NICK.get(o,o)].append(i)
    for t,L in stations.LABEL.items():
        for s,a,b in L:
            if t in at and s in sl: out.append([at[t],sl[s],*(None if '*' in w else sorted(i for k in w for i in nick[k]) for w in (a,b))])
    return dict(ends=out,split=[[at[t],*(sl[s] for s in L if s in sl)] for t,L in stations.APART.items() if t in at])
def crossings(PL,ops):
    "crossings.txt as [place, place, 1 bus / 2 ferry / 3 connection, companies, 1 when it is all but these, the minutes it takes at most]"
    at={}; out=[]
    for i,p in enumerate(PL): at.setdefault(f'{p[0]}, {p[1]}',i)
    for a,b,kind,most,of in coaches.crossings(R/'tools/crossings.txt'):
        if a not in at or b not in at: print('no such town in crossings.txt:',b if a in at else a); continue
        yes,no=([i for i,o in enumerate(ops) if of(o)==w] for w in(True,False)); out.append([at[a],at[b],kind,*((no,1) if len(no)<len(yes) else (yes,0)),most])
    return out
def settled(lap):
    """every trip with its days, minutes and places, before anything is made of them"""
    import mend, mirror; A,st,k=pages(sorted((R/'site-data/t').glob('*.json'))); P_={}
    print({k:v for k,v in st.items() if not k.startswith('KEPT')}); print('KEPT',[(k[5:],v) for k,v in st.most_common() if k.startswith('KEPT')][:45]); lap(f'trips placed, {k} pages anew')
    def lines(i):      # the lines of a table as they are printed, those without a time as well
        p=i.rsplit('_',1)[0]
        if p not in P_: f=R/f'data/pages/{p}.json'; P_[p]={t['id']:t['stops'] for t in json.load(open(f,encoding='utf8'))['tables']} if f.exists() else {}
        return P_[p].get(i)
    mend.settle(A,G,N,key,miles,BIG); CT=mend.cities(A,G,N,key,miles,BIG); mend.oneoff(A,miles,ZONE,lines); lap('towns settled')
    twice={}
    def printed(i):      # the columns of a table that the one beside it has as well (`neighbours` in finalize.py), with their minutes
        p=i.rsplit('_',1)[0]
        if p not in twice: f=R/f'site-data/t/{p}.json'; twice[p]=[(t['id'],k,{(int(c['time'][:2])*60+int(c['time'][3:5]))%720 for s in x['segments'] for c in s if c.get('time')}) for t in json.load(open(f,encoding='utf8')) for x in t['trips'] for k in x.get('twice',())] if f.exists() else []
        return [(k,m) for n,k,m in twice[p] if n==i]
    mend.outofreach(A,G,key,miles,{k:(k_n(k),BIG[k][1],tuple(HB[k])) for k in HB if G[BIG[k][1]][k][0][2]>=250000}); mend.claimed(A,miles,printed)
    mirror.territory(A,G,N,key,miles,place,lambda n:clean(plain(n))); mend.halfday(A,G,N,key,miles); mend.compensated(A,G,N,key,miles); mend.branches(A,miles); mend.namesake(A,G,key,miles,BIG); mend.outliers(A,G,N,key,miles); mend.across(A,G,N,key,miles); mend.famous(A,G,N,key,miles); GB=mend.garbled(A,G,N,key,miles); ST=mend.streets(A,G,key,miles,address,N,BIG); mend.nearly(A,G,N,key,miles); mend.foreign(A,N,key); mend.between(A,G,N,key,miles); mend.misread(A,G,N,key,miles,BIG,alike); mend.depots(A,G,N,key,miles,address,BIG); mend.wide(A,G,N,key,miles,[R/f'work/geo/{c}.txt' for c in('US','CA','MX')],CA); mend.statewide(A,G,key,BIG); mend.agree(A,G,key,miles,BIG); mend.apart(A,key,miles); mend.stray(A,G,N,key,miles,ZONE); mend.slipped(A,key,miles); mend.daylost(A,miles); mend.quick(A,miles,ZONE); mirror.asread(A,miles); mirror.states(A,key); mirror.rows(A,key,miles); mirror.together(A,key,miles,BIG); mirror.mirrored(A,G,N,key,miles,BIG); mirror.backward(A,miles); mirror.halves(A,miles); mirror.settle(A); mirror.cleared(A,miles,ZONE); mend.strayed(A,key,miles,BIG); mend.astray(A,G,N,key,miles,BIG,alike); mend.beside(A,G,key,miles); mend.abroad(A,G,key,miles,BIG); mend.usual(A,G,key); mend.branches(A,miles); mend.feeder(A,miles,ZONE); mend.twoends(A,miles); os.environ.get('SAVE3') and (pickle.dump(A,open(os.environ['SAVE3'],'wb')),sys.exit()); mend.sidetrips(A,miles); mend.whole(A,miles); mend.crawl(A,miles); mend.streets(A,G,key,miles,address,N,BIG); mend.samecity(A,key,miles); mend.turns(A,miles); mend.detours(A,miles,ZONE); mend.stray(A,G,N,key,miles,ZONE); mend.hasty(A,miles,ZONE); HUNG=mend.connections(A,G,key,miles); os.environ.get('SHOW_CITIES') and json.dump([CT,ST,GB],open(os.environ['SHOW_CITIES'],'w',encoding='utf-8')); lap('one-way trips settled')
    day=[[x[3][0][0]//1440 for x in T] for *_,T in A]
    kinds=[(x[3],[c[2]>>40 for c in x[3]]) for *_,T in A for x in T if any(c[2]>>40 for c in x[3])]
    for q,_ in kinds:
        for c in q: c[2]&=(1<<40)-1
    said,votes,moved=clocks.one([[x[3] for x in T] for *_,T in A],clocks.HOME,key); ZONE.update(said); print('clocks: places by standard and by daylight time',{k:v for k,v in sorted(votes.items()) if v[1]}); print('states on daylight time',[k for k in clocks.HOME if ZONE[k]!=clocks.HOME[k]],'times moved',sum((z for z in moved.values()),Counter()).most_common(60),'in',len(moved),'tables')
    for q,l in kinds:
        for c,k in zip(q,l,strict=True): c[2]|=8192*k
    lap('one clock')
    for (*_,T),l in zip(A,day):
        for x,n in zip(T,l):
            if n!=x[3][0][0]//1440: x[1]=clocks.rolled(x[1],x[3][0][0]//1440-n)      # Sundays at 12:30 AM by daylight time is Saturdays at 11:30 PM by standard time
    OFF=official()
    # spelling and position of every place: the most used
    sp=defaultdict(Counter); pos=defaultdict(Counter); use=Counter()
    for t,_,T in A:
        for q in (r[3] for r in T):
            for p in {c[1] for c in q if isinstance(c[1],tuple)}: k=(key(p[0]),p[1]); sp[k][p[0]]+=1; pos[k][p[2]]+=1; use[k]+=1
    grp={}; twin={}
    for k,c in pos.items():
        C=[]
        for p,n in c.most_common():
            if p is None: grp[k,p]=0; continue
            i=next((i for i,q in enumerate(C) if miles(p,q)<15),None)
            if i is None: i=len(C); C.append(p)
            grp[k,p]=i
        for i,p in enumerate(C): twin[k[0],k[1],i]=p
    kk=lambda p:(key(p[0]),p[1],grp[(key(p[0]),p[1]),p[2]])
    lap('spellings')
    mend.shuttles(A,miles); mend.tubes(A,miles); mend.twelve(A)
    # merge repeated printings
    L=[]; road={}     # 'Crockett (Bus.) 3:05, Vallejo (Bus.) 3:22' between the stops of a train: the bus that meets it, and no train without a number. They get a table of their own, one of buses
    byroad=lambda q:(h:=[a[2]|b[2] for a,b in zip(q,q[1:]) if a[1][:2]!=b[1][:2]]) and all(k&1024 for k in h)
    st_=Counter(); town=lambda e:e[1][:2]; page_=lambda t:t['id'].rsplit('_',1)[0]; alone_=defaultdict(set)
    for t,_,T in A:
        if t['mode']=='train': alone_[page_(t)]|={(town(q[0]),town(q[-1])) for _,_,_,q,*_ in T if byroad(q)}
    for t,pg,T in A:      # Meriden 8:38, Middletown 9:53 by bus, at the end of a piece whose column goes on by rail: the bus alone, where the page has it alone the other way
        if t['mode']!='train': continue
        alone=alone_[page_(t)]
        for k,r in enumerate(T[:] if alone else ()):
            q=r[3]; h=[(town(a)!=town(b) and bool((a[2]|b[2])&1024)) for a,b in zip(q,q[1:])]
            if all(h) or not(h[-1] or h[0]): continue
            i=len(q)-1
            while i and (h[i-1] or town(q[i-1])==town(q[i])): i-=1
            j=0
            while j<len(q)-1 and (h[j] or town(q[j])==town(q[j+1])): j+=1
            for bus,rest in ((q[i:],q[:i+1]),(q[:j+1],q[j:])):
                if 1<len(bus)<len(q) and (town(bus[-1]),town(bus[0])) in alone and (on:=[{(e[0],town(e)) for e in o[3]} for o in T if o is not r and o[5:6]==r[5:6] and not byroad(o[3])]) and any((w:=rest[-1 if rest[0] is q[0] else 0]) and (w[0],town(w)) in s_ for s_ in on):
                    T[k]=[*r[:3],bus,*r[4:]]
                    if not any({(e[0],town(e)) for e in rest}<=s_ for s_ in on): T.append([*r[:3],rest,*r[4:]])      # New York 4:45 and 4:55, Meriden: what the rest of the column has not got stays a piece of the train
                    st_['the bus beyond a train alone']+=1; break
    print(dict(st_))
    for ti,(t,pg,T) in enumerate(A):
        for no,d,cf,q,tn,*c in T:
            if m_:=t['mode']=='train' and byroad(q): no=tn=None
            L.append(dict(col=c[0] if c else None,tn=tn,t=road.setdefault(ti,len(A)+len(road)) if m_ else ti,m='bus' if m_ else t['mode'],op=t['operator'],no=no,d=d,cf=cf,q=q,s=frozenset((kk(c[1]),c[0]%1440) for c in q if isinstance(c[1],tuple))))
    A+=[(dict(A[i][0],mode='bus'),A[i][1],[]) for i in road]; print('buses among the stops of a train: tables',len(road)); at_={id(x['q']):i for i,x in enumerate(L)}; fate={}
    for x in L: h=HUNG.get(id(x['q'])); x['hung']=h and (at_[h[0]],h[1])      # what is printed above or below a bus and is not its own
    ix=defaultdict(list)
    for i,x in enumerate(L):
        if x['hung']: continue
        for a in x['s']: ix[x['m'],a].append(i)
    st_=Counter(); RK={'high':0,'medium':1,'low':2}; order=sorted(range(len(L)),key=lambda i:(len(L[i]['s']),-RK[L[i]['cf']],-i)); dead=set()
    nn=lambda s:set(re.findall(r'\d+',s or ''))
    compat=lambda a,b:a is None or b is None or a==b or {a,b}<={'sunday_only','sundays_holidays'}
    for i in order:
        x=L[i]; n=len(x['s'])
        if n<2 or x['hung']: continue
        # of the trains only the pieces of one printed column: agree.py finds out which columns are one train, and needs them all. The table with all stops of the New York Central has No. 22 with eight of the sixteen stops that the summary gives it
        c=Counter(j for a in x['s'] for j in ix[x['m'],a] if j!=i and j not in dead and (x['m']!='train' or x['col'] and (x['t'],x['col'])==(L[j]['t'],L[j]['col'])))
        for j,k in c.most_common(12):
            y=L[j]
            if k<2 or k<.8*n: break
            ends={(kk(c[1]),c[0]%1440) for c in [[c for c in x['q'] if isinstance(c[1],tuple)][i] for i in (0,-1)]}
            if not ends<=y['s']: continue      # it leaves the other train part of the way: through cars, not a repeat
            if x['op']!=y['op']: continue      # kept: the page shows the one printed by the line itself
            if nn(x['no']) and nn(y['no']) and not nn(x['no'])&nn(y['no']): st_['other numbers']+=1; continue      # No. 3 and No. 5 of the Florida East Coast leave Jacksonville at 9:10, and are in Miami at 3:45
            if not compat(x['d'],y['d']): continue
            if y['d'] is None: y['d']=x['d']
            if not y['no']: y['no']=x['no']
            y['tn']=y['tn'] or x['tn']
            dead.add(i); fate[i]=j; break
    for i,x in enumerate(L): x['i']=i
    keep=[x for i,x in enumerate(L) if i not in dead]; print('trips',len(L),'after merging',len(keep),dict(st_))
    cnt=Counter(k for x in keep for k in {a for a,_ in x['s']}); pid={k:i for i,(k,_) in enumerate(cnt.most_common())}; best=lambda c:c.most_common(1)[0][0]
    lap('merged')
    import mend; mend.home(keep,key,miles); mend.oneplace(keep,key,miles); MOVED=mend.offline(keep,G,N,key,miles,ZONE,lambda n:clean(plain(n))); MOVED+=mend.rightstate(keep,G,key,miles); mend.asprinted(keep,G,key,miles); mend.mend(keep,miles)
    mend.daytoomany(keep,miles,ZONE); mend.hiddenday(keep,G,key,miles); mend.daysides(keep,miles,ZONE); mend.halfrow(keep,miles,ZONE); mend.halfrow(keep,miles,ZONE)
    for x in mend.paced(keep,miles,ZONE): was=x.pop('cut'); x['i']=len(L); L.append(x); keep.insert(next(k for k,y in enumerate(keep) if y is was)+1,x)
    if os.environ.get('SAVE2'): import pickle; pickle.dump((keep,len(L),ZONE),open(os.environ['SAVE2'],'wb')); sys.exit()
    mend.upended(keep,miles,ZONE)
    for more in (mend.eitheror,mend.nearstarts,mend.restarts): new=more(keep,len(L),miles,ZONE); L+=new; keep+=new
    mend.surer(keep,miles,ZONE); L+=mend.dawdling(keep,len(L),miles,ZONE); mend.halfrow(keep,miles,ZONE); mend.otherhalf(keep)
    CALLS_=mend.suburban(keep,key,miles); mend.within(keep,A,key); MADE_,TOLD=mend.guessed(keep,A,len(L)); L+=MADE_; keep+=MADE_; W_=mend.worded(keep,A,len(L),key,clocks.daybits,G,miles); L+=W_; keep+=W_; TOLD={**mend.alsoat(keep,A,key,G,miles),**CALLS_,**TOLD}
    mend.alone(keep); import located; TOLD_=located.locate(keep,R,sys.modules[__name__],miles); mend.halfrow(keep,miles,ZONE); mend.inorder(keep,miles,ZONE); lap('stops located')
    for old,new in MOVED:      # a town that was on the wrong place of the map is still the same town
        k=(key(old[0]),old[1]); i=grp.get((k,old[2]))
        if i is not None and k==(key(new[0]),new[1]): twin[(*k,i)]=new[2]; grp[k,new[2]]=i
    for x in keep:      # the towns that these rules put somewhere else
        for c in x['q']:
            if not isinstance(c[1],tuple): continue
            n,st,p=c[1]; k=(key(n),st)
            if (k,p) not in grp:
                i=0 if p is None else next(i for i in range(99) if (*k,i) not in twin or miles(p,twin[(*k,i)])<15); grp[k,p]=i
                if p is not None: twin.setdefault((*k,i),p)
            if kk(c[1]) not in pid: pid[kk(c[1])]=len(pid)
            if not sp[k]: sp[k][n]+=1
    cnt=Counter(k for x in keep for k in {kk(c[1]) for c in x['q'] if isinstance(c[1],tuple)}); pid={k:i for i,k in enumerate(sorted(pid,key=lambda k:-cnt[k]))}
    n_=len(keep); keep[:]=[x for x in keep if x['hung'] or len({kk(c[1]) if isinstance(c[1],tuple) else c[1] for c in x['q']})>1]; print('trips between depots of one town, left out',n_-len(keep))
    called={kk(c[1]) for x in keep for c in x['q'] if isinstance(c[1],tuple)}; of=defaultdict(Counter); [of[kk(c[1])].update([c[1][0]]) for x in keep for c in x['q'] if isinstance(c[1],tuple) and c[1][0] in located.OUTER]; pid={k:i for i,k in enumerate(k for k in pid if k in called)}      # Juliff, Alabama: all that stopped there has been put into Texas
    return dict(keep=keep,grp=grp,twin=twin,pid=pid,cnt=cnt,sp=sp,of=of,moved=moved,TOLD=TOLD,TOLD_=TOLD_,fate=fate,ZONE=dict(ZONE),N=dict(N),A=[(t,p,None) for t,p,_ in A])
def main():
    import gzip,gc,time,pickle,hashlib,trains,agree,located,stations; gc.disable()      # millions of small lists and no cycles: looking for garbage only takes time
    T0=time.time(); lap=lambda n:print(f'[{time.time()-T0:.0f}s] {n}',flush=True); init(); lap('gazetteer'); f=R/'work/settled.pkl'; h=hashlib.md5(placed_().encode()); [h.update(p.name.encode()+p.read_bytes()) for p in sorted((R/'site-data/t').glob('*.json'))]; mine=(R/'tools/build_site.py').read_text(encoding='utf8').split('\ndef main():')[0]
    for x in(mine,*((R/'tools'/n).read_text(encoding='utf8') for n in('mend.py','mirror.py','located.py','clocks.py','stations.py')),*(p.read_text(encoding='utf8') for p in sorted((R/'tools').glob('*.txt')) if p.stem not in('companies','terminals','crossings','named','printed','checked','explained'))): h.update(x.encode())
    sig=h.hexdigest(); Z=None
    if not os.environ.get('FRESH') and f.exists():      # the same tables, maps and code: the trips of the last run are used again, which saves four fifths of the time
        with open(f,'rb') as f_: Z=pickle.load(f_)==sig and pickle.load(f_)
    if not Z:
        Z=settled(lap); t_=f.with_suffix(f'.{os.getpid()}')
        with open(t_,'wb') as f_: pickle.dump(sig,f_); pickle.dump(Z,f_,5)
        os.replace(t_,f)
    keep,grp,twin,pid,cnt,sp,of,moved,TOLD,TOLD_,fate,A=(Z[k] for k in('keep','grp','twin','pid','cnt','sp','of','moved','TOLD','TOLD_','fate','A')); ZONE.update(Z['ZONE']); N.update(Z['N']); OFF=official(); located.learn(R,sys.modules[__name__]); RK={'high':0,'medium':1,'low':2}; best=lambda c:c.most_common(1)[0][0]; kk=lambda p:(key(p[0]),p[1],grp[(key(p[0]),p[1]),p[2]]); lap('trips settled')
    small=set('and of the at on in by to near via or de du des la le les sur au aux et en und von van y el del los las da do dos'.split())
    def capitals(n):      # "o'Fallons", 'North weirton', 'Post office': a name begins with a capital, and so does every word of it but the small ones
        return ' '.join(w[:1].upper()+w[1:] if not i or len(re.sub('[^a-z]','',w))>2 and w not in small and w[:1].islower() else w for i,w in enumerate(n.split(' ')))
    stopped=[Counter(),Counter()]      # words before another word, without and with a full stop: 'New. Haven', 'State. Line' beside the hundreds of New and State
    for c in sp.values():
        for w,d in re.findall(r'\b([A-Z][a-z]{2,})(\.?) (?=[A-Z])',best(c)): stopped[bool(d)][w]+=1
    def show(k):
        n=re.sub(r'\b([A-Z][a-z]{2,})\. (?=[A-Z])',lambda m:m[1]+' ' if stopped[0][m[1]]>=20*stopped[1][m[1]] else m[0],best(sp[k[:2]])); g=N.get(k[:2]); flat=lambda z:re.sub(r'[^a-z]','',z.lower())
        o=OFF.get(k[:2]); n=re.sub(r'\bSt, ?(?=[A-Z])','St. ',n)
        if o and o[1].endswith(' Junction') and re.search(r'(?i)\bj(ct|et|n|nct|unc)\b\W*$',n): return o[1]      # 'White River Jct'
        if o and o[1]!=n and flat(o[1])==flat(n) and (o[0]>=500 or re.search(r'[^\w .\'’()-]|\b[A-Z] [a-z]|(St\.|-) ?[a-z]{3}',n)) and "'" not in o[1] and (re.sub(r"[.'’]",'',o[1])!=re.sub(r"[.'’]",'',n.replace('-',' ')).strip() and o[1].replace('-',' ')!=n): return re.sub(r'\bSt (?=[A-Z])','St. ',o[1])      # 'La Fayette', 'Columbus #', 'A vondale'
        if g and flat(g)==flat(n) and re.search(r'[ -]',g) and not re.search(r'[ -]',n): n=g      # printed without its space
        elif not g or GLUED.search(n) and n!=g: n=spaced(n)
        n=re.sub(r'(?<=[a-z]\.)(?=[A-Z])',' ',n); n=re.sub(r'\b(Ma?c)l(?=[bcdfghjklmnpqrstvwxz])',r'\1I',re.sub(r'(?<=[a-z])(?<!\bMc)(?<!\bMac)I(?=[a-z]|[A-Z][a-z])','l',n)); n=re.sub(r'\bJ[eo]t\b\.?$','Jct.',n); n=located.label(n); return re.sub(r"(?<=[ -])(Of|The|On|And|Du)\b",lambda m:m[0].lower(),n.title()).replace("'S","'s") if n.isupper() or n.islower() else capitals(n)
    def opn(o):
        o=o or ''; m=re.search(r'\(via (.*?)\)',o,re.I); o=m[1] if m else o
        if '—' in o or re.search(r'(?i)^thru| to$',o): return ''
        o=re.sub(r'(?<=[a-z])I(?=[a-z\b ])','l',re.sub(r'\bLI(?=nes)','Li',o)); b=process.extractOne(o,ON.keys(),scorer=fuzz.ratio,score_cutoff=94) if o else None; o=b[0] if b else o; ON[o]=1; return o
    ON={x['name']:1 for x in json.load(open(R/'site-data/operators.json',encoding='utf8')) if x['tables']>4}
    tubes_={}      # what located.tubes found to be a train of the Hudson Tubes is in a table of theirs: the company is that of a table
    for x in keep:
        t,pg,_=A[x['t']]
        if x['op']!=firms.TUBES or t['operator']==firms.TUBES: continue
        if x['t'] not in tubes_: tubes_[x['t']]=len(A); A.append(({**t,'id':t['id']+'t','operator':firms.TUBES,'title':'Hudson Tubes','aside':True},pg,[]))
        x['t']=tubes_[x['t']]
    trips_of=Counter(); firm_of={}
    for x in keep:
        t,pg,_=A[x['t']]; o=opn(t['operator']); trips_of[o]+=1; e=firm_of.setdefault(x['t'],dict(train=t['mode']=='train',page=pg,firm=o,sure=t.get('operator_from')=='heading',trips=[])); e['trips'].append([kk(c[1]) for i,c in enumerate(x['q']) if isinstance(c[1],tuple) and (not i or x['q'][i-1][1]!=c[1])])
    spelt=firms.one_spelling(trips_of)
    for e in firm_of.values(): e['firm']=spelt[e['firm']]
    given=firms.one_company(firm_of); print('companies',len(trips_of),'under one name',len(trips_of)-len(set(spelt.values())),'tables given to the company of the way back',len(given),given[:12])
    for x in keep: x['op']=firm_of[x['t']]['firm']
    for x in keep: x['aside']=x['op']==firms.TUBES or bool(A[x['t']][0].get('aside')); x['line']=x['aside'] or A[x['t']][0]['id'].endswith('l')      # what only meets the train in whose column it stands (mend.tubes); the railroad is printed over these columns
    firm_of.update({t:dict(firm=o) for t,o in coaches.apart(keep,A,key,kk,miles,R/'tools/crossings.txt').items()}); cnt=Counter(k for x in keep for k in {kk(c[1]) for c in x['q'] if isinstance(c[1],tuple)}); pid={k:i for i,k in enumerate(k for k in pid if k in cnt)}; lap('buses of the trains'); agree.forked(keep); agree.beside(keep); agree.fetched(keep); SEEN=agree.look(keep,{t:int(a[1]) for t,a in (A.items() if isinstance(A,dict) else enumerate(A))}); lap('tables compared')
    if os.environ.get('SAVE3'): pickle.dump((keep,grp),open(os.environ['SAVE3'],'wb'),5); sys.exit()      # work/name_try.py tries the naming by itself
    trains.name(keep,kk,miles,R/'work/names.json'); agree.number(SEEN,keep)
    for x in keep:      # the kind of a train that is a part of the column
        if (k:=A[x['t']][0].get('kinds')) and x['m']=='train':
            for a,b,z in agree.legs(SEEN,x):
                if (w:=next((k[n] for _,n in SEEN['train'].of[z]['tokens'] if n in k),None)):
                    for c in x['q'][a:b+1]: c[2]|=8192*(1+KINDS.index(w))
        if x['m']=='train' and re.match('Canadian (Nat|Pac)',x['op']):      # the two companies run these together, and each prints them
            for a,b,z in agree.legs(SEEN,x):
                l=[k for k in range(a,b+1) if isinstance(x['q'][k][1],tuple) and x['q'][k][1][:2] in POOL[1]]
                if len({x['q'][k][1][:2] for k in l})>1 and any(n in POOL[0] for _,n in SEEN['train'].of[z]['tokens']):
                    for c in x['q'][l[0]:l[-1]+1]: c[2]=c[2]&8191|8192*(1+KINDS.index('pool'))
    lap('named'); PL=[]; hubs=[k for k in list(pid)[:900] if k in twin and not k[2]]; hubs_={s:[k for k in pid if k[1]==s and k in twin and not k[2]][:25] for s in('MX','CU')}
    for k in pid:
        g=twin.get(k); nm=best(of[k]) if 2*of[k].total()>cnt[k] else show(k)
        if k[2] and nm[-1]!=')':      # second town of that name: say where it is
            b=min((q for q in hubs_.get(k[1],hubs) if q[:2]!=k[:2]),key=lambda q:miles(twin[q],g)); nm+=f' (near {show(b)})'
        PL.append([nm,k[1],cnt[k]]+([round(g[0],2),round(g[1],2),max((v[2] for v in G.get(k[1],{}).get(k[0],()) if miles(v,g)<5 and v[2]>0),default=0)//1000] if g else []))
    place_={}
    ops={};dl={};tab={};TB=[];names={};E=dict(no=[],tb=[],dy=[],cf=[],n=[],t0=[],p=[],dt=[],si=[],sv=[],nt=[]);nl={None:0};fl=[];sl={};ls=0
    dl[clocks.daybits(None)]=0
    towns_={}      # a stop inside a town that the guide prints like one of its own is a station of that town: Englewood, and "Western Avenue (Chicago)"
    for x in keep:
        for c in x['q']:
            if isinstance(c[1],tuple): towns_.setdefault((PL[pid[kk(c[1])]][0],c[1][1]),c[1])
    for x in keep:
        for c in x['q']:
            if not isinstance(c[1],tuple): continue
            n_=PL[pid[kk(c[1])]][0]; m_=re.fullmatch(r'(.+) \((Chicago|Richmond|Montreal|Toronto|Kansas City|Dallas|Jersey City|Elizabeth)\)',n_); to=INSIDE.get((n_,c[1][1])) or m_ and (m_[2],c[1][1])
            if to in towns_: PL[pid[kk(c[1])]][2]-=1; c[1]=towns_[to]; PL[pid[kk(c[1])]][2]+=1; c[3]=(m_[1] if m_ else n_,0)
    cities={}
    for x in keep:
        for c in x['q']:
            if c[3] and isinstance(c[1],tuple) and A[x['t']][0]['mode']=='bus':
                c[3]=(tidy(c[3][0]),c[3][1]) if tidy(c[3][0]) else None
                if c[3] and isinstance(c[1],tuple): cities.setdefault(c[1][:2],Counter())[c[3][0]]+=1
    for x in keep:
        for c in x['q']:
            if c[3] and isinstance(c[1],tuple) and not c[3][1]: z=located.corner(c[3][0]); c[3]=(z,0) if z else None      # a corner of which only scraps are left
    one_=samestation(cities); print('stations under one name',len(one_),list(one_.items())[::max(1,len(one_)//40)])
    for x in keep:
        for c in x['q']:
            if c[3] and isinstance(c[1],tuple) and A[x['t']][0]['mode']=='bus' and (c[1][:2],c[3][0]) in one_: c[3]=(one_[c[1][:2],c[3][0]],c[3][1])
    names_=located.names(R); there={}; used_=set()      # the names in full, and those that are written down; a station beside the wrong town goes to its own
    for x in keep:
        for c in x['q']:
            if isinstance(c[1],tuple): there.setdefault((PL[pid[kk(c[1])]][0],c[1][1]),c[1])
    for x in keep:
        for c in x['q']:
            if not c[3] or not isinstance(c[1],tuple): continue
            t=PL[pid[kk(c[1])]][0]; z=located.infull(c[3][0],t); k=(t,c[1][1],z); z,to=names_.get(k,(z,None)); used_.add(k); c[3]=(z,c[3][1]) if z else None
            if to in there: c[1]=there[to]
    print('station names that fit nothing',[k for k in names_ if k not in used_])
    main_={}; n_=0      # "Leave New York for Far Rockaway 8:05, 8:59 ..." says a note, and all columns of the railroad begin at Pennsylvania Station: where a company has one station in a town, and its trains or buses begin and end there, a call without a name is there too
    for x in keep:
        l=[c for c in x['q'] if isinstance(c[1],tuple)]; has={}
        for i,c in enumerate(l):
            k=(x['m'],x['op'],pid[kk(c[1])]); e=main_.setdefault(k,[Counter(),0,0]); has.setdefault(k,set()).add(c[3] and c[3][0])
            if c[3]: e[0][c[3][0]]+=1; e[1]+=i in(0,len(l)-1)
        for k,s in has.items(): main_[k][2]+=len(s)>1 and None in s
    main_={k:next(iter(s)) for k,(s,tip,both) in main_.items() if len(s)==1 and not both and sum(s.values())>4 and 2*tip>=sum(s.values()) and re.search(r'\b(Station|Depot|Terminal)\b',next(iter(s)))}
    for x in keep:
        for c in x['q']:
            if not c[3] and isinstance(c[1],tuple) and (k:=(x['m'],x['op'],pid[kk(c[1])])) in main_: c[3]=(main_[k],1); n_+=1
    print('calls at the only station of the company in the town',n_,[(PL[p][0],s) for (_,_,p),s in main_.items()])
    for c,m,p in TOLD_: c[3]=(('station' if m=='train' else 'bus stop')+(' near '+PL[pid[kk(p)]][0] if p and kk(p) in pid else ''),0)      # a stop that no map has says where it is
    order=sorted(range(len(keep)),key=lambda i:keep[i]['t']); T_=agree.pack(SEEN,order,keep,lambda t:f"p. {A[t][1]}"+f" table {A[t][0]['table']}"*bool(A[t][0]['table'])); (R/'work/trains.json').write_text(json.dumps(T_,separators=(',',':')),encoding='utf8')
    # the station is that of the railroad whose train it is there, whoever prints it: in the Santa Fe's table of the Chief the cars from New York come with the New York Central, from Grand Central
    n_=0
    for i,g in zip(order,T_['legs']):
        x=keep[i]; g=g if x['m']=='train' else None; on=[c[1][0] for c in x['q'] if isinstance(c[1],tuple)] if g else []      # the coach of the Erie goes to Rockefeller Center and not to the ferry of its trains
        for a,b,z in zip(*[iter(g or ())]*3):
            for c in x['q'][a:b+1]:
                if isinstance(c[1],tuple) and not (c[3] and not c[3][1]) and (s_:=next((s for o in [x['op']]*(not T_['of'][z])+[o for o,_ in T_['of'][z]] if (s:=stations.station((PL[pid[kk(c[1])]][0],c[1][1]),None,o,on))),None)) and s_!=c[3]: c[3]=s_; n_+=1
    print('stations by the railroad that runs the train there',n_); n_=0
    for i,g in zip(order,T_['legs']):      # a town of stations.txt has no line without a station, and where the table prints none it is one that the railroad of the train has there, whoever prints it
        x=keep[i]; l=x['q'] if x['m']=='train' else []; of_=[[] for _ in l]; at=[j for j,c in enumerate(l) if isinstance(c[1],tuple)]
        for a,b,z in zip(*[iter(g or ())]*3):
            for j in range(a,min(b+1,len(l))): of_[j]+=[o for o,_ in T_['of'][z] if o not in of_[j]]
        for j in at:
            c=l[j]; t_=(PL[pid[kk(c[1])]][0],c[1][1])
            if not c[3] and len(c)>4 and (s_:=stations.station(t_,c[4],None,())) and not s_[1]: c[3]=s_; n_+=1; continue      # its name has the station: The Bronx (138th St.)
            beside=next((o[3][0] for o in (l[k] for k in (j-1,j+1) if k in at and set(of_[k])&set(of_[j])) if o[1]==c[1] and o[3] and not o[3][1] and any(o[3][0]==s[0] and {stations.NICK.get(f,f) for f in of_[j]}&set(s[1]) for s in stations.LABEL.get(t_,()))),None) if stations.APART.get(t_)==[] and (not c[3] or c[3][1]) else None      # no train goes from Main Street in Richmond to Broad Street: the line without a station is of the same one as that beside it
            if beside:
                if beside!=(c[3] or ('',))[0]: n_+=1
                c[3]=(beside,1); continue
            if (not c[3] or c[3][1] or c[3][0].startswith('station')) and not c[2]&2048 and (s_:=stations.theirs((PL[pid[kk(c[1])]][0],c[1][1]),of_[j] or [x['op']],c[1]==l[at[0]][1] or c[1]==l[at[-1]][1],c[3] and c[3][0],x['op'])) and s_!=(c[3] or ('',))[0]: c[3]=(s_,1); n_+=1
    print('stations by stations.txt',n_)
    # where a railroad is only a guest in the town, the station is that of the train, as the other tables have it under its number at that minute: the Overland leaves Chicago from the North Western Station, and not, like the Golden State of the Southern Pacific, from LaSalle Street
    told_={}; own_=lambda k,L:{s[0] for s in L if k in s[1]} or {s[0] for s in L if '*' in s[1]}; home_=lambda x,c:c[3][0] in own_(stations.NICK.get(x['op'],x['op']),stations.LABEL.get((PL[pid[kk(c[1])]][0],c[1][1]),())); met_=lambda x:{(pid[kk(c[1])],c[0]%1440) for c in x['q'] if isinstance(c[1],tuple)}; ids_=lambda x:set(re.findall(r'\d+',str(x['no'] or ''))); n_=Counter()
    for x in keep:
        for c in x['q'] if x['m']=='train' else ():
            if isinstance(c[1],tuple) and c[3] and (not c[3][1] or home_(x,c)):
                for no in ids_(x): told_.setdefault((pid[kk(c[1])],c[0]%1440,no),[]).append((c[3][0],1+2*(not c[3][1]),x))
    for x in keep:
        for c in x['q'] if x['m']=='train' else ():
            if not(isinstance(c[1],tuple) and c[3] and c[3][1] and (PL[pid[kk(c[1])]][0],c[1][1]) in stations.LABEL) or home_(x,c): continue
            p_=pid[kk(c[1])]; its=met_(x); v=Counter()
            for no in ids_(x):
                for z_,w_,y in told_.get((p_,c[0]%1440,no),()):
                    if any(q_!=p_ for q_,_ in its&met_(y)): v[z_]+=w_      # the two are one train only if they have another town in common
            v=v.most_common(2)
            if v and v[0][0]!=c[3][0] and (len(v)<2 or v[0][1]>v[1][1]): n_[f"{PL[pid[kk(c[1])]][0]}, {x['op'][:16]}: {c[3][0]} > {v[0][0]}"]+=1; c[3]=(v[0][0],1)
    print('guests at the station of their train',n_.total(),n_.most_common(40))
    if none:=[(A[x['t']][1],x['op'],x['no'],x['tn']) for x in keep if not x['q']]: raise SystemExit(f'trips that lost all their stops: {none}')
    for x in (keep[i] for i in order):
        if x['t'] not in tab: t,pg,_=A[x['t']]; k_=SEEN['kinds'][x['t']]; tab[x['t']]=len(TB); TB.append([int(t['mode']=='train'),ops.setdefault(firm_of[x['t']]['firm'],len(ops)),t['table'],t['effective'],pg,int(k_['kind']=='summary')+2*bool(k_['foreign'])])
        place_[x['i']]=(len(E['n']),x['q'][0][0]//1440)
        q=x['q']; E['tb'].append(tab[x['t']]); E['no'].append(notime(x['no']) or 0); E['nt'].append(nl.setdefault(x['tn'],len(nl))); E['dy'].append(dl.setdefault(clocks.daybits(x['d']),len(dl))); E['cf'].append(RK[x['cf']]); E['n'].append(len(q)); b=q[0][0]//1440*1440; E['t0'].append(q[0][0]-b); pv=q[0][0]
        for a,p,f,w,*_ in q:
            if w: E['si'].append(len(fl)-ls); ls=len(fl); E['sv'].append(sl.setdefault(w[0],len(sl))*2+w[1])
            E['p'].append(pid[kk(p)] if isinstance(p,tuple) else -1-names.setdefault(p,len(names))); E['dt'].append(a-pv); pv=a; fl.append(chr(48+f))
    tl=[]
    for x in keep:
        if not x['hung']: continue
        i,kind=x['hung']
        while i in fate: i=fate[i]
        if i in place_: a,b=place_[x['i']],place_[i]; tl.append([a[0],b[0],int(kind=='to'),a[1]-b[1]])
    def still(i):      # a trip that another one has all of is that one
        while i in fate: i=fate[i]
        return place_.get(i,(None,))[0]
    meets=sorted({(a,b) for x in keep for y in x.get('coaches',()) for a,b in [(still(x['i']),still(y['i']))] if None not in(a,b)})      # the trains whose passengers a bus of the railroad takes on, where the train itself goes on another way
    print('connections kept',len(tl),'of',sum(1 for x in keep if x['hung'])); lap('packed'); OUT.mkdir(parents=True,exist_ok=True)
    for n,o in(('places',PL),('network',dict(ops=list(ops),days=[list(k) for k in dl],tables=TB,names=list(names),st=list(sl),nm=[n or 0 for n in nl],tl=sorted(tl),bus=meets,x=crossings(PL,list(ops)),**stations_with_ends(PL,sl,ops),made=[[tab[t],s] for t,s in TOLD.items()],zone={k:z for k,z in ZONE.items() if z!=clocks.HOME[k]},moved=[[tab[t],*k] for t,l in moved.items() if t in tab for k in sorted(l)],wrong=[[i,*n] for b,pg,*n in misprint.notes() for i,t in enumerate(TB) if t[4]==pg and t[0]<=(b=='rail')],f=''.join(fl),**E))):
        s=json.dumps(o,ensure_ascii=False,separators=(',',':')).encode(); (OUT/f'{n}.json').write_bytes(s); print(n,len(o),'MB',round(len(s)/1e6,2),'gz',round(len(gzip.compress(s))/1e6,2))
    print(PL[:12]); print('places without position',sum(len(p)<4 for p in PL),'of',len(PL),'; used once',sum(p[2]==1 for p in PL))
if __name__=='__main__':
    if os.environ.get('PYTHONHASHSEED')!='0':      # Python shuffles its sets anew in every run, and a tie between two spellings would fall now this way, now that
        import subprocess; sys.exit(subprocess.run([sys.executable,*sys.argv],env={**os.environ,'PYTHONHASHSEED':'0'}).returncode)
    sys.stdout.reconfigure(encoding='utf8'); main()

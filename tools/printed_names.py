"""What a printed line of a station says: town, the station in that town, the railroad, the clock.   python tools/printed_names.py    lists every name of data/parsed that is taken apart

taken('New York (Penna. Sta.) (P. R.R.)') -> {'town': 'New York', 'station': 'Penna. Sta.', 'road': 'P. R.R.'}
taken('+ Evanston {ditto}') -> {'town': 'Evanston'}          signs and words about the print are no part of a name
taken('Richmond, Broad Street Station') -> {'town': 'Richmond', 'station': 'Broad Street Station'}      where the town is a large one ('large' is a test for that)
The print itself stays in the baseline; nothing here knows a page."""
import re
ROAD=re.compile(r"(?i)\bR\W{0,3}R\b|\bRys?\b|\bRwy|\bLines?$|^(?:[A-Z]{1,3}\s?[.&\-–]\W*){1,}(?:[A-Z][a-z]{0,2}\.?)*$|^(?:Penna|Frisco|Wab(?:ash)?|Seab|So|Mo|Un|Tex|Ill|Cent|Chic|Georgia|Rut|Santa Fe|Soo Line|Reading Co|Katy|Milw|Rock Island)\b\.?(?:\W*(?:&|of)?\W*(?:Pac|Ga|Cent|Ry|Central|No|West|Co|N\.J)\b\.?)*$|^(?:C|N|S|G)\. ?(?:&|and|of) (?:S|N\. ?J|Ga|C)\.?$|^(?:P\. ?R\. ?R|S\. ?P|I\. ?C|U\. ?P|M\. ?P|B\.? ?& ?O|N\. ?Y\. ?C(?:entral)?|A\. ?C\. ?L|S\. ?A\. ?L|F\. ?E\. ?C|N\. ?Y\. Central)\b\.?(?:\W*[-–]\W*[\w.& ]+)?$")
HALL=re.compile(r"(?i)\b(sta(?:tion)?|term(?:inal)?|depot|dep|street|st|sts|ave|avenue|square|sq|pl(?:ace)?|plaza|wharf|pier|dock|ferry|bldg|hotel|circle|market|riverway|camden|mt\. royal|broadway)\b\.?"); CLOCK=re.compile(r"(?i)^(?:[ECMPA]\W{0,2}(?:[SD]\W{0,2})?T\W{0,2}|(?:east|cent|mount|mt|pac|atl)[a-z]*\W{0,2}(?:standard |daylight )?time\W*)$"); NOTE=re.compile(r"(?i)^(?:note\W*)?\W*\d{0,2}\W*$|^(?:via )?bus(?: connection)?$|^steamer$|^ferry$|^cont")
def taken(s,large=lambda n:False,known=lambda n:False,group=None):
    o={}; t=s
    if re.search(r'\{[^}]*\bbus\b[^}]*\}|\((?:via )?bus(?: connection)?\)',t,re.I): o['bus']=True
    t=re.sub(r'\{[^}]*\}',' ',t); t=re.sub(r'(?i)^\W*(?:(?:lv|lve|ar|arr)\W+)?(?:down|up)\W+(?:ar|arr|lv|lve)\W+(?:up|down)\W+','',t); t=re.sub(r'^\d+\.[\d?]+\s+(?=[A-Z])','',t)
    t=re.sub(r'[♁●▲■◆‖Ψ⊙⊡▪‡†+*?]',' ',t); t=re.sub(r'(?i)[\s.,"]+(?:l?ve|lv|arr?|Ive)\b\.?(?=\s*(?:\(|$))',' ',t); part=[]
    def out(m):
        w=m[1].strip(' .') if not re.search(r'[A-Z]\.$',m[1].strip()) else m[1].strip()
        if CLOCK.match(m[1].strip()): o['clock']=m[1].strip()
        elif NOTE.match(w) or re.search(r'(?i)\b(flyer|limited|special|express|table \d+|line \d+)$|^via\b|^for\b|^except|^read(?!(?:ing|\.)? term)|^see',w): pass
        elif re.match(r'(?i)[½¼¾\d]+\W*mi',w): return m[0]
        elif ROAD.search(w) and not re.search(r'(?i)\b(sta|station|term|terminal|depot)\b',w): o['road']=w
        else: part.append(w)
        return ' '
    t=re.sub(r'\(([^()]*)\)',out,t); t=re.sub(r'\s+',' ',t).strip(' ,;')
    if not re.search(r'(?i)\b(?:st|jn|jct|sta|term|ave?|[A-Z]|[a-z]{1,5})\.$',t): t=t.strip('.')
    if re.match(r"(?i)read(?:ing|\.)? term(?:inal|'l|\.)?(?=\W|$)",t) and (group or 'Philadelphia').lower()!='reading': part.insert(0,'Reading Terminal'); t='Philadelphia'      # the station of the Reading in Philadelphia, not one in Reading
    m=re.match(r"([A-Z][\w.']+(?: [A-Z][\w.']+){0,2}?)[, ]+(?:(?:Pa|N\.? ?Y|N\.? ?J|Va|Md)\W+)?(.+)$",t)
    while m and HALL.search(m[2]):      # 'New York Penna. Station', 'New York, 8th Avenue at W. 32d St.', 'Phila., Pa. Sta.'
        w=re.sub(r'^Phila\.?$','Philadelphia',re.sub(r'[ ,.]+(?:Pa|N\.? ?Y|N\.? ?J|Va|Md)\.?$','',m[1].strip(' ,')))
        if large(w.rstrip('.')) and not (w=='New York' and m[2].startswith('Central Sta')) and not re.fullmatch(r'(?i)(ave(nue)?|st(reet)?|pl(ace)?|sq(uare)?)\.?',m[2].strip()): part.insert(0,t[m.end(1):].strip(' ,.') if t[m.end(1):].count('.')<2 else t[m.end(1):].strip(' ,')); t=w.rstrip('.'); break
        k=len(m[1].split()); m=re.match(r"((?:[A-Z][\w.']+[, ]+){%d})(.+)$"%(k+1),t) if k<3 else None
    t=re.sub(r'^Phila\.?(?=$|,)','Philadelphia',t)
    if group and large(group) and t and t!=group and not known(t) and (HALL.search(t) or HALL.search(' '.join(part))): part.insert(0,t); t=group      # 42d Street Station among the rows headed NEW YORK
    if (m:=re.match(r"(.{4,}?)(?:\s*[-–]\s*| and )(?=[A-Z])(.+)$",t)) and not HALL.search(m[2]):      # 'Asbury Park-Ocean Grove', one station for two towns; Winston-Salem is one town
        a,b=m[1],m[2]; base=re.sub(r'^(North|South|East|West|N\.|S\.|E\.|W\.) ','',a)
        if (known(a) or known(base)) and (not known(t) or ' ' in a and known(b) or a in b): part.insert(0,b); t=a; o['two']=True
    t=re.sub(r'^(Philadelphia|New York) (?=Reading Terminal|Hudson Terminal)(.+)$',lambda m:(part.insert(0,m[2]),m[1])[1],t)
    if HALL.search(t) and (m:=re.match(r"(.+), ([A-Z][\w.' ]+)$",t)) and known(m[2]) and not HALL.search(m[2]) and ' ' in m[1]: part.insert(0,m[1]); t=m[2]      # 'I.R.C. Terminal, Niagara Falls'
    if not t and part: t=group or part[0]      # '(Rockefeller Center Terminal, 11 Rockefeller Plaza)' on a line of its own
    o['town']=re.sub(r' +,',',',t)
    if part and part[0].startswith('Sta') and re.search(r'\bPa\. Sta',s): part[0]='Pa. '+part[0]
    if part: o['station']='; '.join(part)
    return o
if __name__=='__main__':
    import json,sys; from collections import Counter; from pathlib import Path
    sys.stdout.reconfigure(encoding='utf8'); sys.path.insert(0,str(Path(__file__).resolve().parent)); import publish as P; P.init(); import from_baseline as B
    C=Counter()
    for f in sorted((Path(__file__).resolve().parent.parent/'data/parsed').glob('*.json')):
        for t in json.load(open(f,encoding='utf8'))['tables']:
            for x in t['trips']:
                for s in x['segments']:
                    for c in s: C[c['stop'],c.get('group'),f.stem[:4]]+=1
    for (n,g,b),k in sorted(C.items(),key=str):
        o=taken(n,B.large(P),B.known(P,b),g)
        if o!={'town':n}: print(f'{n}  ->  '+', '.join(f'{a}={v}' for a,v in o.items()))

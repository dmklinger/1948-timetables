"""busdays.py : on which days a bus runs, when the column is headed by a printed sign or letter that is explained at the foot of the page."""
import re, collections
import signs
D_=r'(?:mon|tues?|wed(?:nes)?|thurs?|fri|satu?r?|sun)(?:day)?s?'
PH=re.compile(rf"(?i)(?:operates?|runs?|denotes|trips?)?\s*((?:daily|week ?-?days?)?[ ,]*(?:except|exc\.?)?[ ,]*(?:{D_}|holidays?|hol\b)?(?:[ ,.&]*(?:and|or|except)?[ ,&]*(?:{D_}|(?:national |legal )?holidays?|hol\b)\.?)*)(?:[ ,]*only)?")
DN=('sun','mon','tue','wed','thu','fri','sat')
ODD={'0','','。','口','o','O','6','8','9','Q','日','目','中','主','δ','&','°','D','a','@','◇','□','○','●','■','*','十','T','I','1','8=','心','全','白','田','国','回','四','巴','8.','•','①','⊕','+','‡','幸','本','未','半'}
STD={'FSS':'fri_sat_sun','FS':'fri_sat','XSH':'except_sunday_holidays','EXSH':'except_sunday_holidays','SSH':'sat_sun'}
def mean(s,dayname):
    """'Daily except Sundays and Holidays' -> the name of that set of days"""
    s=re.sub(r'[^a-z]','',re.sub(r'(?i)national|legal|\bor\b|only','',s).lower()); s=re.sub(r'week-?days?','weekdays',s); hol='hol' in s; on=lambda q:[i for i,d in enumerate(DN) if d in q]; names=on(s)
    if s=='daily': return 'daily'
    if not names and not hol and 'weekdays' not in s: return None
    if s.startswith('weekdays') and not names: return 'except_sunday'+('_holidays' if hol else '')
    if 'exc' in s:
        names=on(s[s.index('exc'):])
        if names==[0]: return 'except_sunday'+('_holidays' if hol else '')
        return dayname(set(range(7))-set(names)) if names else None
    if s.startswith('daily'): return None
    if names==[0]: return 'sundays_holidays' if hol else 'sunday_only'
    return 'saturdays_sundays' if set(names)=={0,6} else dayname(set(names)) if names else None
def notes(m,n,dayname):
    """explanations on the page: [(sign or None, letters or '', meaning)]"""
    out=[]
    for t in m['text']:
        if not re.search(r'(?i)daily|except|[a-z]{3}day|holid|\bsat\b|\bsun\b',t[4]): continue
        for q in PH.finditer(t[4]):
            if len(q[1])<5: continue
            s=q[1]
            if re.search(r'(?i)(and|&|,)\s*$',s) and q.end()>=len(t[4])-2:      # goes on in the next line
                z=[u for u in m['text'] if 4<u[1]-t[1]<26 and abs(u[0]-t[0])<60]
                h=re.match(rf'(?i)\W*((?:(?:{D_}|holidays?)[ ,]*(?:and)?[ ,]*)+)',min(z,key=lambda u:u[1])[4]) if z else None; s+=' '+h[1] if h else ''
            v=mean(s,dayname)
            if not v: continue
            w=(t[2]-t[0])/max(1,len(t[4])); x=t[0]+q.start()*w; pre=re.split(r'[.;,]\s',t[4][:q.start()])[-1].strip(' —–-=.:'); pre=pre.split()[-1] if pre.split() else ''; a,b=(t[0]-26,t[0]+3*w+8) if q.start()<4 else (x-5*w,x+1.5*w)
            f=signs.before_dash(n,a,t[1]-1,b,t[3]+1) if len(re.sub(r'[^A-Za-z]','',pre))<2 else None; out.append((f[0] if f else None,pre,v))
    return out
def reader(m,n,dayname,known):
    """function that says for a printed column (its heading cells) on which days it runs, or None"""
    N=None
    def look(cells,pitch):
        nonlocal N
        top=[]
        for c in cells:
            s=c[4].strip()
            if re.match(r'(?i)^\W*[ap]\W?m\W*$|noon',s) or re.search(r'\d\D?\d{2}',s) and top and c[1]-top[0][1]>2.6*pitch: break
            top.append(c)
            if len(top)>5: break
        for c in top[::-1]:
            s=c[4].strip(); u=re.sub(r'[^A-Za-z]','',s).upper()
            if u in STD and len(u)>1: return STD[u],s
            if s in ODD or re.fullmatch(r'\(?[A-Z]\)?|[a-z]',s):
                if N is None: N=notes(m,n,dayname)
                x0,x1=m['cols'][c[0]][:2]; V={v for f,p,v in N if p.strip('()')==s.strip('()') and s and not s.isdigit() and s not in('o','O')}
                if len(V)==1 and re.fullmatch(r'\(?[A-Za-z&]\)?',s) and s!='&': return V.pop(),s
                if s not in ODD: continue
                F=signs.find(n,x0+1,c[1]-3,x1-1,c[2]+2,.62,True)
                if not F: continue
                k=F[0][0]; V={v for f,p,v in N if f==k and v!='daily' and len(re.sub('[^A-Za-z]','',p))<2}
                if k=='diamond': return 'except_sunday' if V=={'except_sunday'} else 'except_sunday_holidays',k      # the same all through the book
                if len(V)==1: return V.pop(),k
                free={v for f,p,v in N if f is None and not re.search('[A-Za-z]',p) and v!='daily'}
                if not V and len(free)==1: return free.pop(),k
        return None
    return look

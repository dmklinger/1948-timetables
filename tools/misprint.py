"""tools/misprints.txt: what the Guide itself has wrong beyond doubt. The transcript keeps what is printed; parse.py takes the time that is meant, from_baseline.py the number, and build_site.py hands the site a sentence that says so."""
import re
from pathlib import Path
ROWS=[(f[0] if '_' in f[0] else 'rail_'+f[0],*f[1:]) for l in (Path(__file__).resolve().parent/'misprints.txt').read_text(encoding='utf8').splitlines() if l.strip() and l[0]!='#' and len(f:=[x.strip() for x in l.split(' | ')])==5]
NUMBERS={(k,no,way):to for k,no,way,to,why in ROWS if ' > ' not in to}; UNUSED={r[:4] for r in ROWS if ' > ' in r[3]}
def minute(s):
    """'955p' of a transcript, in minutes"""
    h,m=divmod(int(re.sub(r'\D','',s)),100); return h%12*60+m+720*s.endswith('p')
def said(m): return f"{m//60%12 or 12}:{m%60:02} {'PM' if m>=720 else 'AM'}"
def amend(L,key,head,c):
    """The column with the time that is meant in place of the one printed, which stays in 'printed'."""
    out=list(L)
    for k,train,at,what,why in ROWS:
        if k!=key or ' > ' not in what or train not in(head,f'#{c+1}'): continue
        old,to=what.split(' > '); hit=lambda r,x:x and x['t']=='time' and r['type']=='stop' and re.sub(r'^[^\w(]+','',r['stop']['name']).startswith(at.lstrip('*')) and x['min']==minute(old)
        if not any(hit(r,x) for r,x in L): continue      # another column: then the entry is reported as found on no page
        for i,(r,x) in enumerate(out):
            if not x or x['t']!='time' or r['type']!='stop': continue
            if at[0]=='*': v=x['min']+720 if 60<=x['min']<720 else None
            else: v=minute(to) if hit(r,x) else None
            if v is not None: out[i]=(r,dict(x,min=v,misprint=why)); UNUSED.discard((k,train,at,what))
    return out
def notes():
    """-> of each time: guide, page, train ('' where the column has no number), the town as it begins, the minute meant, and the sentence for the site"""
    for k,train,at,what,why in ROWS:
        if ' > ' not in what: continue
        old,to=what.split(' > '); book,page=k.split('/')[0].split('_'); town=re.split(r' No\. | ?\(|,',at.lstrip('*'))[0]; no='' if train[0]=='#' or train.startswith('Sun') else train.split('@')[0]
        yield book,int(page),no,town,minute(to),f"The guide has a misprint here: it prints {said(minute(old))} at {town}{' and all other times of this column in the same way' if at[0]=='*' else ''}. {said(minute(to))} is meant, for {why}."

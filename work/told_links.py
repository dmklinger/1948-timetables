"""what the lists of cars say of two trains: 'Jacksonville to Detroit, from So. Ry. No. 4 at Cincinnati' under No. 302 of the New York Central -> work/told.json: [page, company, numbers over the list, other company or '' for the same, its number, town, how, the line]"""
import json,re,glob,sys; from collections import Counter; from pathlib import Path
R=Path(__file__).resolve().parents[1]; E=json.load(open(R/'work/names.json',encoding='utf8'))['entries']
sys.path.insert(0,str(R/'tools')); import train_list; from meaning import firm
roads=[(int(l.split(' ',1)[0]),l.split(' ',1)[1].strip()) for l in open(R/'tools/rail_operators.txt',encoding='utf8') if l[0].isdigit()]
def other(s):
    l=[z.strip() for z in re.split(r'(?<=[.\w])-(?=[A-Z])|\bto\b|\band\b|No\. \d+',s) if z.strip()]
    if re.search(r'(?i)div',s) or not l: return ''
    return next((v for z in l[::-1] if (v:=firm(z,''))),'?'+s)
SAY=re.compile(r"(?i)\b(from|in|on|to|with|by)\s+((?:[A-Z][\w.&' ]{0,40}?(?:-[A-Z][\w.&' ]{0,24})? )?)(?:trains? )?(?:Nos?\.?|Trains?|#) ?(\d{1,4}(?:-\d{1,4})*),?\s+(at|from|to|beyond)\s+([A-Z][A-Za-z.' ]+?)(?=\W*(?:[,;|()\[\]]|$|\band\b|\bthence\b|\. [A-Z]|arriv|leav|open|daily|No\.))")
out=[]; C=Counter()
for f in sorted(glob.glob(str(R/'baseline/pages/rail_*.json'))):
    d=json.load(open(f,encoding='utf8')); p=int(f[-9:-5])
    if p<80: continue
    for b in d['equipment']:
        t=b.get('title') or ''; ns=[g for m in train_list.NOS.finditer(t) for g in train_list.groups(m[1] or m[2])]
        if not ns: continue
        for r in b.get('rows') or []:
            s=' | '.join(c for c in r.get('cells') or [] if isinstance(c,str))
            for m in SAY.finditer(s): out.append([p,next((n for q,n in roads[::-1] if q<=p),'-'),ns,other(m[2].strip()),m[3],m[5].strip(),f"{m[1].lower()} {m[4].lower()}",s[:160],t[:60]]); C[m[1].lower(),m[4].lower()]+=1
json.dump(out,open(R/'work/told.json','w',encoding='utf8'),ensure_ascii=False,indent=0); print(len(out),C.most_common(14)); print(Counter(o[3] for o in out).most_common(70))

"""Does each row of a transcribed table stand beside the town that is printed on its line?   town_rows.py [--dir FOLDER] [-v] [PAGES]
The times that transcript and software reading share tell at what height of the page a row is printed (tilt taken out); the name that the software read at that height must be that of the row.
ok = same name, SHIFTED = the software has another town of the same table there, FOREIGN = a readable name that the table has nowhere, unchecked = no times in common or no readable name"""
import sys,re,json,statistics as st; sys.path.insert(0,'tools'); import transcript as T
from pathlib import Path
from difflib import SequenceMatcher
from concurrent.futures import ProcessPoolExecutor
from rapidfuzz import fuzz
DIR=Path('transcripts/pages')
def norm(s):
    s=re.sub(r'\{.*?\}|\(.*?\)|\[.*?\]','',str(s)); s=re.sub(r'^\W*(Lv|Ar|lv|ar|LV|AR|Lve|lve|Ive|arr)(?=[\W A-Z])','',s); s=re.sub(r'(?<=[\W_a-z])(Lv|Ar|lv|ar|LV|AR|lve|Ive|arr)\W*$','',s)
    return re.sub(r'[^a-z]','',s.lower())
def like(a,b):
    if not a or not b: return 0
    n=min(len(a),len(b)); return max(fuzz.ratio(a,b),fuzz.partial_ratio(a,b) if n>=5 else 0,fuzz.ratio(a[:n],b[:n]) if n>=4 else 0)
def wordy(w): return 4<=len(w)<=26 and re.search('[aeiouy]',w) and not re.search(r'(.)\1\1|[bcdfghjklmnpqrstvwxz]{5}|[aeiou]{4}',w) and len(set(w))>=4 and len(re.findall('[mcnro]',w))<.75*len(w)
def size(n):
    from PIL import Image
    return Image.open(f'work/pages/{n}.jpeg').size
def raw(n):
    p=T.RAW/f'{n}_u.json'; p=p if p.exists() else T.RAW/f'{n}.json'
    if not p.exists(): return None
    m=json.load(open(p,encoding='utf8')); C={}; N=[]
    for c in m['cells']:
        s=str(c[4]); y=(c[1]+c[2])/2; a,b=m['cols'][c[0]][:2]; d=re.sub(r'\D','',s.translate(T.FIX) if re.search(r'\d',s) else s)
        if 3<=len(d)<=5 and len(re.findall('[A-Za-z]',s))<4: C.setdefault(c[0],[]).append((y,d,(a+b)/2))
        elif len(re.findall('[A-Za-z]',s))>=4: N.append(((a+b)/2,y,s))
    for t in m['text']:
        if len(re.findall('[A-Za-z]',t[4]))>=4 and len(t[4])<70: N.append(((t[0]+t[2])/2,(t[1]+t[3])/2,t[4]))
    return {k:sorted(v) for k,v in C.items()},N
def one(n):
    try: P=T.load(DIR/f'{n}.txt'); R=raw(n)
    except Exception as e: return n,[('error',repr(e)[:80])]
    if not R: return n,[]
    C,N=R; out=[]
    for t in P['tables']:
        rows=[r for r in t['rows'] if r.get('name') and ('left' in r or 'right' in r)]
        if t['across'] or len(rows)<4: continue
        box=None      # the table's own part of the page
        try: a_,b_,c_,d_=map(float,t['at'].split()[:4]); W_,H_=size(n); box=((a_-.03)*W_,(b_-.03)*H_,(c_+.03)*W_,(d_+.03)*H_)
        except Exception: pass
        at={}      # row -> [(x,y)]
        for h,side,col in T.columns(t):
            A=[(r,f"{c['h']}{c['m']:02}") for r,c in col if c and 'h' in c]
            if len(A)<2: continue
            a=[x[1] for x in A]; best=None
            for L in [[z for z in L if box[0]<z[2]<box[2] and box[1]<z[0]<box[3]] for L in C.values()] if box else C.values():
                if not L: continue
                g=[d for _,d,_ in L]
                if len(set(a)&set(g))<max(2,len(a)*.3): continue
                B=[b for b in SequenceMatcher(None,a,g,False).get_matching_blocks() if b.size>1 or len(a)<4]; k=sum(b.size for b in B)
                if best is None or k>best[0]: best=(k,B,L)
            if best and best[0]>=max(2,.3*len(a)):
                for b in best[1]:
                    for z in range(b.size): y,_,x=best[2][b.b+z]; at.setdefault(A[b.a+z][0]['line'],[]).append((x,y))
        num=den=0      # tilt
        for v in at.values():
            if len(v)>1:
                mx=sum(x for x,_ in v)/len(v); my=st.median(y for _,y in v)
                for x,y in v:
                    if abs(y-my)<25: num+=(x-mx)*(y-my); den+=(x-mx)**2
        k=num/den if den else 0; k=k if abs(k)<.03 else 0
        Y={l:st.median(y-k*x for x,y in v) for l,v in at.items()}; xs=[x for v in at.values() for x,_ in v]
        if len(Y)<4: out.append((t['line'],t['id'],len(rows),0,[],[])); continue
        o=sorted(Y.values()); gaps=[b-a for a,b in zip(o,o[1:]) if b-a>3]; pitch=st.median(gaps) if gaps else 20; lo,hi=min(xs),max(xs)
        names=[(x,y-k*x,norm(s),s) for x,y,s in N if lo-350<x<hi+350]; names=[z for z in names if wordy(z[2])]
        T_={r['line']:norm(r['name']) for r in rows}; ok=0; sh=[]; fo=[]
        for r in rows:
            if r['line'] not in Y or len(T_[r['line']])<3: continue
            y=Y[r['line']]; near=[z for z in names if abs(z[1]-y)<.45*pitch]
            if not near: continue
            me=T_[r['line']]
            if max(like(me,z[2]) for z in near)>=62: ok+=1; continue
            # another town of this table, in the column of the names
            q=max(((like(w,z[2]),w,z,l) for z in near for l,w in T_.items() if w!=me and len(w)>3),default=(0,))
            if q[0]>=84: sh.append((r['line'],r['name'][:22],q[2][3].strip(' .-_')[:24]))
            else:
                z=[z for z in near if lo-60<z[0]<hi+60 and re.search(r'(\.{2,}|-{2,}|_{2,}|\b[LAla][vre]+\W*$|^\W*([LlI]ve?|[Aa]rr?)\b|^[A-Z][a-z]+(\W|$))',z[3])]
                if z: fo.append((r['line'],r['name'][:22],z[0][3].strip(' .-_')[:24]))
        out.append((t['line'],t['id'],len(rows),ok,sh,fo))
    return n,out
if __name__=='__main__':
    a=sys.argv[1:]; v='-v' in a; a=[x for x in a if x!='-v']
    if '--dir' in a: i=a.index('--dir'); DIR=Path(a[i+1]); a=a[:i]+a[i+2:]
    A=a or [p.stem for p in sorted(DIR.glob('*.txt'))]
    R=[one(n) for n in A] if len(A)<9 else list(ProcessPoolExecutor(7).map(one,A,chunksize=8))
    tot=[0,0,0,0]; F=[]
    for n,o in R:
        for t in o:
            if t[0]=='error': print(n,t); continue
            tot[0]+=t[2]; tot[1]+=t[3]; tot[2]+=len(t[4]); tot[3]+=len(t[5]); b=len(t[4])+.6*len(t[5])
            if len(t[4])>=2 or b>=3 and b>.25*(t[3]+b) or v: F.append((b/(t[3]+b+2)*min(b,12),n,t))
    print(f'{tot[0]} rows: {tot[1]} beside their town, {tot[2]} SHIFTED, {tot[3]} FOREIGN, {tot[0]-sum(tot[1:])} unchecked')
    for _,n,t in sorted(F,key=lambda x:-x[0])[:70 if len(A)>8 else 200]:
        print(f'{n} line {t[0]} table {t[1]}: {t[2]} rows, ok {t[3]}, shifted {len(t[4])}, foreign {len(t[5])}: '+'; '.join(f'{l} {a} <- {b}' for l,a,b in (t[4][:3]+t[5][:3])))

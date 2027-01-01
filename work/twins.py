# stations of one town under two names, in the data of the site: work/twins.py [dir]
import sys,json,collections,re
from rapidfuzz import fuzz
D=sys.argv[1] if len(sys.argv)>1 else 'docs/data'; n=json.load(open(D+'/network.json',encoding='utf-8')); P=json.load(open(D+'/places.json',encoding='utf-8')); st=n['st']; at=collections.defaultdict(collections.Counter); k=0
for d,v in zip(n['si'],n['sv']):
    k+=d
    if n['p'][k]>=0 and v>>1<len(st): at[n['p'][k]][st[v>>1]]+=1
W={'terminal':'','term':'','station':'','sta':'','depot':'','dep':'','street':'st','avenue':'ave','av':'ave','penna':'pennsylvania','and':'','the':'','bus':'','first':'1st','second':'2nd','third':'3rd','fourth':'4th','fifth':'5th'}
def key(s): return ' '.join(w for w in (W.get(x,x) for x in re.sub(r'[^a-z0-9]+',' ',s.lower()).split()) if w)
out=[]
for p,c in at.items():
    l=list(c)
    for i,a in enumerate(l):
        for b in l[i+1:]:
            x,y=key(a),key(b)
            if x and y and re.findall(r'\d+',x)==re.findall(r'\d+',y) and (x==y or fuzz.ratio(x,y)>=88): out.append((c[a]+c[b],P[p][0]+', '+P[p][1],a,c[a],b,c[b]))
out.sort(reverse=True); print(len(out),'pairs')
for o in out[:int(sys.argv[2]) if len(sys.argv)>2 else 60]: print(*o[1:],sep=' | ')

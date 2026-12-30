"""Station indexes at the back of both guides -> work/gazetteer.json : [{name,state,mode,tables}]"""
import json,re,pathlib,sys
from collections import defaultdict,Counter
R=pathlib.Path(__file__).resolve().parent.parent
ST={'AL':'ala alabama','AZ':'ariz arizona','AR':'ark arkansas','CA':'cal calif california','CO':'colo colorado','CT':'conn ct connecticut','DE':'del delaware','DC':'dc','FL':'fla florida','GA':'ga georgia','ID':'ida idaho','IL':'ill iii lll il1 i11 1ll l11 illinois iil','IN':'ind indiana','IA':'ia la1 iowa','KS':'kan kans kansas','KY':'ky kentucky','LA':'la louisiana','ME':'me maine','MD':'md maryland','MA':'mass massachusetts','MI':'mich michigan','MN':'minn minnesota','MS':'miss mississippi','MO':'mo missouri','MT':'mont montana','NE':'neb nebr nebraska','NV':'nev nevada','NH':'nh','NJ':'nj','NM':'nm nmex newmexico','NY':'ny newyork','NC':'nc northcarolina','ND':'nd ndak northdakota','OH':'o ohio 0','OK':'okla oklahoma','OR':'ore oreg oregon','PA':'pa penna pennsylvania','RI':'ri rhodeisland','SC':'sc southcarolina','SD':'sd sdak southdakota','TN':'tenn tennessee','TX':'tex texas','UT':'utah ut','VT':'vt vermont','VA':'va virginia','WA':'wash washington','WV':'wva westvirginia','WI':'wis wisconsin','WY':'wyo wyoming',
 'ON':'ont ontario oont','QC':'que quebec pq','MB':'man manitoba','SK':'sask saskatchewan','AB':'alta alberta','BC':'bc britishcolumbia','NB':'nb newbrunswick','NS':'ns novascotia','PE':'pei','NL':'nf nfld newfoundland','YT':'yukon'}
ABB={a:k for k,v in ST.items() for a in v.split()}
MEX={**{k:'MX' for k in 'verc pue micho oax hgo chis mor yuc tlax'.split()},'mex':'MX','mexico':'MX','nay':'MX','son':'MX','chih':'MX','tam':'MX','tamps':'MX','coah':'MX','nl':'MX','slp':'MX','jal':'MX','sin':'MX','dgo':'MX','zac':'MX','ags':'MX','gto':'MX','mich.mex':'MX','cuba':'CU'}
MISREAD=dict(il='IL',ili='IL',fia='FL',aiberta='AB',okia='OK')
def state(s):
    k=re.sub(r'[^a-z0-9]','',s.lower()); return ABB.get(k) or MISREAD.get(k) or MEX.get(k)
ENT=re.compile(r"^\W*([A-Z][A-Za-z.'’&\- ()0-9]{1,38}?)\s*(?:\([^)]*\)\s*)?,\s*([A-Z0][A-Za-z]{0,13}\.?\s?(?:[A-Z][a-z]{0,8}\.?)?(?:\s?I\.)?)(?=[\s._,\-=~—]|\d|$)(.*)$")
def nums(s):
    out=[]; s=re.sub(r'^[^\d]*','',s)
    for x in re.findall(r'\d{1,4}[a-z]?',s):
        n=int(re.match(r'\d+',x)[0]); out.append(n)
    return out
def pages(book,rng):
    G=defaultdict(set)
    for i in rng:
        p=R/f'work/raw/{book}_{i:04}.json'
        if not p.exists(): continue
        m=json.load(open(p,encoding='utf8')); T=[t for t in m['text'] if t[3]-t[1]<36]
        E=[(t,ENT.match(t[4])) for t in T]; X=sorted(t[0] for t,e in E if e and state(e[2])); cl=[]
        for x in X:
            if cl and x-cl[-1][-1]<28: cl[-1].append(x)
            else: cl.append([x])
        L=[min(c) for c in cl if len(c)>=8]
        for k,x0 in enumerate(L):
            x1=L[k+1] if k+1<len(L) else 9999; cur=None; pend=None
            for t,e in sorted([(t,e) for t,e in E if x0-6<=t[0]<x1-6],key=lambda z:z[0][1]):
                w=re.match(r"^\W*([A-Z][A-Za-z.'’&\- ]{2,38}),\s*$",t[4])
                if pend and not e:       # name wrapped: 'Colorado Springs,' / 'Colo....'
                    q=re.match(r'^\W*([A-Z][A-Za-z]{0,8}\.?\s?(?:[A-Z][a-z]{0,6}\.?)?)(?=[\s._,\-=~—]|\d|$)(.*)$',t[4])
                    if q and state(q[1]): cur=(pend,state(q[1])); G[cur]|=set(nums(q[2])) if book=='bus' else set(); pend=None; continue
                pend=w[1].strip() if w else None
                if e and state(e[2]): cur=(re.sub(r'\s*\(\d+\)\s*$','',e[1]).strip(' .-'),state(e[2])); G[cur]|=set(nums(e[3])) if book=='bus' else set(); G[cur]
                elif cur and book=='bus':
                    s=t[4]; s=re.sub(r'^\W*[A-Za-z][A-Za-z .&\'\-]*?(?=[._\-]{2,}|\d)','',s); G[cur]|=set(nums(s))
    return G
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8'); out=[]
    for b,r in (('bus',range(956,1042)),('rail',range(1278,1503))):
        G=pages(b,r); out+=[dict(name=n,state=s,mode=b,tables=sorted(t)) for (n,s),t in sorted(G.items())]; print(b,len(G),'places',Counter(s for _,s in G).most_common(12))
    (R/'work/gazetteer.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
    for q in ('Little Falls','Litchfield','Boise','Chicago','Albany'): print([ (x['name'],x['state'],x['mode'],x['tables'][:8]) for x in out if x['name']==q][:9])

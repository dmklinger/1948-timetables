import json,collections,sys
A={x[0]:x for x in json.load(open('work/nt_old.json',encoding='utf8')) if x[7]}; B={x[0]:x for x in json.load(open('work/nt_new.json',encoding='utf8')) if x[7]}
w=lambda x:f"{x[1]} {x[6][0]} {x[6][1]//60%24}:{x[6][1]%60:02} - {x[6][2]}"
for title,f in (('PRINTED, old took it away, new keeps',lambda x,y:x[3] and not x[4] and y[4]),('PRINTED, new takes away',lambda x,y:x[3] and not y[4]),('old gave, new does not',lambda x,y:not x[3] and x[4] and not y[4]),('new gives, old did not',lambda x,y:not x[3] and not x[4] and y[4]),('given: another name',lambda x,y:not x[3] and x[4] and y[4] and x[4]!=y[4])):
    G=collections.defaultdict(list); [G[x[3] or '',x[4],y[4],x[2][:10]].append(w(x)) for i,x in A.items() if (y:=B.get(i)) and f(x,y)]
    print('##',title,sum(map(len,G.values())))
    for k,v in sorted(G.items(),key=lambda e:-len(e[1]))[:int(sys.argv[1])]: print('  ',len(v),*[str(z) for z in k],'|',' ; '.join(v[:2]))

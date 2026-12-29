def edit(p,L):
    s=open(p,encoding='utf8',newline='').read()
    for a,b in L: assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
    open(p,'w',encoding='utf8',newline='').write(s)
edit('tools/mend.py',[
 ("        towns=[(key(t.rsplit(', ',1)[0]),t.rsplit(', ',1)[1]) for t in m[5].split(' > ')]; d='D'\n",
  "        depots=[(z:=re.fullmatch(r'(.+?) \\((.+)\\), (\\w\\w)',t)) and z[2] for t in m[5].split(' > ')]; said=' > '.join(f'{z[1]}, {z[3]}' if (z:=re.fullmatch(r'(.+?) \\((.+)\\), (\\w\\w)',t)) else t for t in m[5].split(' > '))      # New York (Rockefeller Center Terminal), NY: the place in the town\n        towns=[(key(t.rsplit(', ',1)[0]),t.rsplit(', ',1)[1]) for t in said.split(' > ')]; d='D'\n"),
 ("d,z[2],v,m[5]))","d,z[2],v,said,depots))"),
 ("    for book,page,how,firm,towns,d,no,v,said in rows:","    for book,page,how,firm,towns,d,no,v,said,depots in rows:"),
 ("q+=[[t,p,MADE*bool(made[i])|kind,None] for t in T[i]]","q+=[[t,p,MADE*bool(made[i])|kind,(depots[i],0) if depots[i] else None] for t in T[i]]"),
 ("s=frozenset((kk(c),c[0]%1440) for c in q),hung=None,i=first+len(new)))\n    print('given only in words'","s=frozenset((kk(c),c[0]%1440) for c in q),hung=None,i=first+len(new),worded=True))\n    print('given only in words'"),
])
edit('tools/coaches.py',[
 ("    print('buses in the tables of trains',dict(st)","""    # the coach that the railroad prints in a block of its own above or below its trains, from Rockefeller Center to the train at Jersey City (tools/in_words.txt): the train that is there at that minute is the one it meets
    meet=defaultdict(list)
    for x in trains:
        if x['m']=='train':
            for c in stops(x): meet[(x['op'],*at(c))].append(x)
    for y in keep:
        if y['m']!='bus' or not y.get('worded') or y['op'] not in rail: continue
        b=stops(y)
        for c in (b[0],b[-1]):
            for x in meet.get((y['op'],*at(c)),()):
                if town(b[0]) in {town(z) for z in stops(x)} and town(b[-1]) in {town(z) for z in stops(x)} and not any(z is y for z in x.get('coaches',())): x.setdefault('coaches',[]).append(y); st['printed beside its train']+=1
    print('buses in the tables of trains',dict(st)"""),
])
s=open('tools/in_words.txt',encoding='utf8',newline='').read()
s=s.replace("# 'What is printed","# 'What is printed").rstrip('\n')+"""

# The motor coaches of the Erie between Manhattan and its trains at Jersey City, printed in a block above and below the trains (pages 443 to 447). They were another way to the train than the ferry from Chambers Street, not a way to the ferry.
# At Jersey City stands the time of the train; that the coach for those who slept in No. 10 leaves about 7:30 follows from "Sleeper may be occupied at Jersey City until 7 30 a.m."
rail 445 bus Erie Railroad = New York (Rockefeller Center Terminal), NY > New York (8th Avenue and West 41st Street), NY > New York (8th Avenue and West 34th Street), NY > Jersey City, NJ: D 8:30a 8:35a 8:37a 9:15a, 3:50p 3:58p 4:02p 4:35p, 7:50p 7:55p 7:57p 8:30p, 11:30p 11:38p 11:41p 12:30a
rail 445 bus Erie Railroad = Jersey City, NJ > New York (8th Avenue at West 32d Street), NY > New York (8th Avenue at West 42d Street), NY > New York (Rockefeller Center Terminal), NY: D ~7:30a 7:46a 7:48a 7:55a, 7:55a 8:21a 8:23a 8:30a, 7:00p 7:21p 7:23p 7:30p, 11:10p 11:31p 11:33p 11:40p
"""
open('tools/in_words.txt','w',encoding='utf8',newline='').write(s)

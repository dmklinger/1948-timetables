"""Pages the software cannot read, copied out by eye (and a few it skipped, because they look like advertisements). publish.py puts these tables in place of its own reading.

Page 617 of the bus guide is torn, crumpled and was scanned askew, so the software mixed up the tables printed side by side.
A column lists one time per row of its section, from the top of the page down; '-' is a blank. The first time of the journey carries a (AM) or p (PM),
and each later one is the next time the clock shows it. '?' marks a figure that is doubtful on the page."""
import os, re, clocks, stations
def column(rows,times,up):
    t=times.split(); assert len(t)==len(rows),(rows[0],rows[-1],len(rows),len(t)); L=list(zip(rows,t)); L=L[::-1] if up else L; out=[]; now=None
    for (r,x) in L:
        if x=='-': continue
        q='?' in x; x=x.replace('?',''); half=x[-1] if x[-1] in 'ap' else None; h,m=map(int,x.rstrip('ap').split(':')); m+=h%12*60
        if now is None: assert half,(rows,times); now=m+720*(half=='p')
        else:
            n=m+720*(half=='p'); step=1440 if half else 720
            while n<now: n+=step
            now=n
        name,st=r.split('|'); out.append({'stop':name,'printed':x,'time':f'{now//60%24:02d}:{now%60:02d}',**({'day_offset':now//1440} if now>=1440 else {}),'state':st,**({'uncertain':True} if q else {})})
    if out: out[0]['type']='depart'; out[-1]['type']='arrive'
    return out
def table(i,no,op,title,eff,sections,down,up,days={}):
    trips=[]
    for up_,cols in((False,down),(True,up)):
        for k,c in enumerate(cols):
            seg=[(n,column(sections[n],t,up_)) for n,t in c.items()]; seg=seg[::-1] if up_ else seg; base=[s for n,s in seg if (up_,k,n) not in days]
            for d,s in [(days.get((up_,k),'daily'),base)]+[(days[up_,k,n],[s]) for n,s in seg if (up_,k,n) in days]:
                if s: trips.append(dict(number=None,days=d,days_printed=None,direction='up' if up_ else 'down',confidence='high',column=None,segments=s))
    return dict(id=f'bus_0617_{i}',mode='bus',operator=op,operator_from='page',table=no,title=title,effective=eff,timezone='Central Standard',timezone_from='page',source={'guide':'Official Motor Coach Guide','issue':'1948-07','pdf_page':617},copied_by='eye',trips=trips)
W=lambda s,st:[n.strip()+'|'+st for n in s.split(',')]
OK4=W('Shawnee,Seminole,Wewoka,Holdenville,McAlester','OK')+['Ft. Smith|AR']
T=[
table(0,'4074','Baum Bus Line','OKLAHOMA CITY-WILBURTON-TALIHINA-BETHEL-BROKEN BOW-IDABEL-HAWORTH-TEXARKANA-HOUSTON','1948-07-01',
 {1:W('Oklahoma City,Shawnee,Seminole,McAlester,Wilburton','OK'),
  2:W("Wilburton,Ward's Grocery,War Vet. Colony,Jct. No. 2,Buffalo Valley,Laura,Coleman's Station,Talihina,Honobia,Bethel,Mt. Herman,Carter Mt.,Cedar Creek,Jones Station,Thompson's Station,Beaver Bend Road,Broken Bow,Spencer Store,Little River,Idabel",'OK'),
  3:W("Idabel,Welch's Store,Haworth,Bokhoma,Moon,America",'OK')+W('Arkinda,Tom Junction,Foreman,Wallace,Walthrop Jct.,Arden Jct.,Calloway,Richmond,Ashdown,Ogden,Index,Texarkana','AR'),
  4:['Texarkana|AR','Shreveport|LA','Shreveport|LA','Houston|TX']},
 [{2:'- '*16+'4:50p 4:55 5:00 5:15',3:'5:15p 5:30 5:35 5:45 5:50 5:55 6:00 6:10 6:30 6:35 6:40 6:45 6:50 6:55 7:05 7:20 7:25 7:45',4:'5:50p 7:45 10:15 4:35'},
  {1:'12:15a 1:25 1:34 3:45 4:31',2:'6:30a 6:55 7:05 7:10 7:15 7:20 7:25 7:30 8:30 9:15 9:25 9:35 9:40 9:45 9:55 10:05 10:30 10:40 10:45 10:55',3:'12:31p 12:46 1:01 1:11 1:16 1:21 1:26 1:36 1:46 1:51 1:56 2:01 2:06 2:11 2:21 2:36 2:41 3:00',4:'2:40p 5:00 5:00 12:15'},
  {2:'- '*16+'8:15a 8:20 8:25 8:40',3:'8:50a 9:10 9:15 9:23 9:25 9:28 9:38 9:43 9:58 10:08 10:13 10:18 10:23 10:28 10:40 10:55 11:00 11:15',4:'12:15p - - 11:22p'},
  {3:'- '*8+'7:55a 8:05 8:10 8:15 8:20 8:25 8:37 8:52 8:57 9:15',4:'12:15p - - 9:10p'}],
 [{2:'- '*16+'9:20 9:15 9:10 9:00a',3:'9:00 8:35 8:30 8:10 8:05 8:00 7:55 7:50 7:40 7:30 7:25 7:20 7:17 7:15 7:05 6:50 6:45 6:30a',4:'6:15a - - 3:40p'},
  {3:'- '*8+'11:45 11:35 11:30 11:25 11:20 11:15 11:05 10:50 10:45 10:30a',4:'9:30a 7:10 4:55 10:00p'},
  {1:'12:55 11:51 11:23 9:09 8:20p',2:'7:45 7:20 7:10 7:05 7:00 6:55 6:50 6:45 5:40 4:55 4:50 4:40 4:35 4:30 4:20 4:10 3:45 3:35 3:30 3:15p',3:'3:00 2:35 2:30 2:25 2:20 2:15 2:05 1:55 1:45 1:35 1:30 1:25 1:20 1:15 1:05 12:50 12:45 12:30p',4:'10:30a 9:30 8:49 1:35a'},
  {2:'- '*16+'6:25 6:15 6:10 6:00p',3:'7:45 7:20 7:15 7:10 7:05 7:00 6:50 6:40 6:30 6:20 6:15 6:10 6:05 6:00 5:50 5:35 5:30 5:15p',4:'1:20p 11:00 8:40 1:35a'}]),
table(1,'4076','Hiskey Stages','RENO-FALLON-AUSTIN-EUREKA-ELY','1947-12-13',{1:W('Reno,Hazen,Fallon','NV'),2:W('Fallon,Austin,Eureka,Ely','NV')},
 [{1:'8:00p 9:09 9:30'},{1:'4:30p 6:10 6:30'},{1:'8:00a 9:09 9:30'},{1:'7:50a 8:59 9:20',2:'9:35a 12:00 2:07 4:15'}],
 [{1:'10:30 8:55 8:30a'},{1:'11:30 10:21 10:00a'},{1:'4:40 3:31 3:10p',2:'2:55 12:30 10:08 8:15a'},{1:'6:30 5:21 5:00p'}],
 {(False,0):'sunday_only',(False,1):'except_sunday',(False,2):'sunday_only',(False,3):'except_sunday',(True,0):'except_sunday',(True,1):'sunday_only',(True,2):'except_sunday',(True,3):'sunday_only'}),
table(2,'4077','Turner Transportation Co','WICHITA-PONCA CITY-STILLWATER-CUSHING-CHANDLER-MEEKER-SHAWNEE-ADA-ATOKA-DALLAS-McALESTER-FT. SMITH','1948-06-15',
 {1:W('Wichita,Arkansas City','KS')+['Ponca City|OK'],2:W('Ponca City,Bills Corner,Stillwater,Perkins Corner,Cushing,Cushing,Agra,Chandler,Meeker,Shawnee','OK'),3:W('Shawnee,Ada,Atoka,Durant','OK')+['Dallas|TX'],4:OK4},
 [{1:'6:00p 8:05 8:50',2:'9:05p 9:52 10:10 10:25 10:55 10:55 11:20 11:45 12:10 12:40',4:'1:25a 1:54 2:11 2:25 3:34 6:30'},
  {1:'12:15p 2:26 3:15',2:'4:15p 5:15 5:30 5:40 6:15 6:25 6:45 7:15 7:30 8:15',3:'9:00p 10:30 - - -',4:'8:45p 9:14 9:39 9:57 11:13 -'},
  {1:'7:00a 9:11 10:00',2:'11:55a 12:45 1:05 1:15 1:45 1:45 2:10 2:35 3:20 4:00',3:'5:00p 6:30 8:00 9:44 12:15',4:'4:30p 4:59 5:18 5:43 6:59 -'},
  {1:'12:40a 2:49 3:40',2:'7:50a 8:30 9:00 9:10 9:45 9:45 9:55 10:20 10:55 11:25',3:'11:30a 1:00 2:35 3:55 6:45',4:'11:25a 11:54 12:19 12:37 1:50 5:20'}],
 [{1:'1:15 11:04 10:15a',2:'10:15 9:26 8:55 8:40 8:10 8:10 7:50 7:30 7:00 6:35a',4:'5:45 5:15 4:54 4:35 3:30 12:45a'},
  {1:'6:40 4:26 3:35p',2:'3:00 2:00 1:45 1:30 1:00 12:45 12:25 12:05 11:30 11:00a',3:'8:45 7:15 6:00 4:14 1:30a',4:'10:29 10:00 9:33 9:15 7:55a -'},
  {1:'8:45 - 6:00p',2:'5:30 4:30 4:10 3:50 3:20 3:20 3:00 2:40 2:10 1:45p',3:'1:30 12:05 10:20 8:39 5:45a',4:'1:45 1:14 12:55 12:26 11:10 7:30a'},
  {1:'11:59 9:52 9:05p',2:'9:05 8:10 7:50 7:35 7:10 7:10 6:50 6:35 6:05 5:40p',3:'5:40 4:05 2:45 1:47 10:30a',4:'5:39 5:10 4:43 4:25 2:55 11:15a'}],
 {(False,1,3):'fri_sat_sun'}),
table(3,'4078','Turner Transportation Co','SEMINOLE-STROUD-DRUMRIGHT-TULSA','1948-06-15',
 {1:W('Tulsa,Sapulpa,Bristow,Stroud','OK'),2:W('Drumright,Stroud,Prague,Seminole','OK'),3:W('Seminole,Ada,Atoka','OK'),4:W('Seminole,Holdenville,McAlester','OK')+['Ft. Smith|AR']},
 [{1:'6:00p 6:30 7:14 7:46',2:'- 7:46p 8:07 8:50',4:'9:25p 9:57 11:13 -'},{1:'12:15p 12:45 1:29 2:01',2:'- 2:10p 2:40 3:15',3:'3:45p 4:55 6:10',4:'3:29p 4:13 5:29 8:30'},{1:'8:00a 8:30 9:14 9:46',2:'9:10a 9:46 10:15 10:50',4:'12:00p 12:37 1:50 5:20'}],
 [{1:'9:40 9:10 8:26 7:54a',2:'8:14 7:39? 7:10 6:45a',4:'6:37 6:00 3:30 12:45a'},{1:'3:56 3:26 2:42 2:10p',2:'- 2:10 1:35 1:00p',3:'11:45 10:35 9:00a'},{1:'8:45 8:15 7:31 6:59p',2:'- 6:55 6:20 5:45p',4:'5:02 4:25 2:55 11:15a'}]),
table(4,'4079','Turner Transportation Co','SHAWNEE-CHANDLER-TULSA','1948-06-15',{1:W('Shawnee,Chandler','OK'),2:W('Chandler,Stroud,Bristow,Sapulpa,Tulsa','OK')},
 [{1:'5:40p 6:35',2:'6:35p 6:59 7:31 8:15 8:45'},{1:'1:45p 2:40',2:'2:40p - - - 5:14'},{1:'11:00a 12:05',2:'12:30p 12:54 1:26 2:10 2:40'},{1:'6:35a 7:30',2:'7:30a 7:54 8:26 9:10 9:40'}],
 [{1:'11:25 10:20a',2:'10:10 9:46 9:14 8:30 8:00a'},{1:'4:00 2:50p',2:'2:25 2:01 1:29 12:45 12:15p'},{1:'8:15 7:15p',2:'7:10 6:46 6:14 5:30 5:00p'},{1:'12:40 11:45p',2:'10:10 9:46 9:14 8:30 8:00p'}]),
]

# Through cars, printed in boxes as an advertisement would be. Each journey is a list of 'town ST time' (or 'town ST time station'); a + before the time means a whole day more
# than the next time the clock shows it. Cars that part on the way are written out from a few stops before they do.
def through(page,k,op,title,trips):
    out=[]
    for name,up,text in trips:
        now=None; seg=[]
        for r in text.split(','):
            m=re.fullmatch(r'\s*(.+?) ([A-Z]{2}) (\+?)(\d+):(\d\d)([ap])(?: (.+))?',r); assert m,r; n,st,more,h,mi,half,sta=m.groups(); t=int(h)%12*60+int(mi)+720*(half=='p')
            if now is not None:
                while t<now: t+=1440
                t+=1440*bool(more)
            now=t; seg.append({'stop':n,'printed':f'{h}:{mi}','time':f'{t//60%24:02d}:{t%60:02d}',**({'day_offset':t//1440} if t>=1440 else {}),'state':st,**({'printed_stop':f'{n} ({sta})'} if sta else {})})
        seg[0]['type']='depart'; seg[-1]['type']='arrive'
        trips_=dict(number=None,days='daily',days_printed=None,direction='up' if up else 'down',confidence='high',column=None,train_name=name,segments=[seg]); out.append(trips_)
    return dict(id=f'rail_{page:04}_{k}',mode='train',operator=op,operator_from='page',table=None,title=title,effective='1948-04-01',timezone='Eastern',timezone_from='page',source={'guide':'Official Guide of the Railways','issue':'1948-04','pdf_page':page},copied_by='eye',trips=out)
GC='Grand Central Terminal'; LS='LaSalle Street Station'; NY='New York NY '
NYC,BO='New York Central System','Baltimore & Ohio Railroad'
R184=[through(184,0,NYC,'20th Century Limited - The Chief',[
 ('Chief',0,f'{NY}6:00p {GC},Harmon NY 6:46p,Albany NY 8:37p,Syracuse NY 10:55p,Chicago IL 9:00a {LS},Chicago IL 1:30p Dearborn Station,Ash Fork AZ +10:05p,Barstow CA 4:15a,San Bernardino CA 6:30a,Pasadena CA 7:55a,Los Angeles CA 8:30a'),
 ('Chief',1,f'Los Angeles CA 12:30p,Pasadena CA 1:00p,San Bernardino CA 2:18p,Barstow CA 4:35p,Ash Fork AZ 12:42a,Chicago IL +11:30a Dearborn Station,Chicago IL 5:00p {LS},Albany NY 6:38a,Harmon NY 8:32a,{NY}9:30a {GC}')]),
through(184,1,NYC,'The Chicagoan, Lake Shore Limited - San Francisco Overland',[
 ('San Francisco Overland',0,f'{NY}11:30p {GC},Harmon NY 12:18a,Buffalo NY 7:30a,Toledo OH 12:23p,Chicago IL 3:30p {LS},Chicago IL 8:00p North Western Station,Reno NV +11:11a,Sacramento CA 4:10p,Oakland CA 6:12p,San Francisco CA 6:50p'),
 ('San Francisco Overland',1,f'San Francisco CA 11:00a,Oakland CA 11:38a,Sacramento CA 1:40p,Reno NV 6:40p,Chicago IL +1:00p North Western Station,Chicago IL 6:30p {LS},Toledo OH 11:15p,Buffalo NY 4:15a,Syracuse NY 6:53a,Utica NY 7:45a,Schenectady NY 8:55a,Albany NY 9:23a,Harmon NY 11:32a,{NY}12:30p {GC}')]),
through(184,2,NYC,'Advance Commodore Vanderbilt, Lake Shore Limited - Los Angeles Limited',[
 ('Los Angeles Limited',0,f'{NY}4:15p {GC},Harmon NY 5:01p,Chicago IL 8:25a {LS},Chicago IL 12:01p North Western Station,Salt Lake City UT +5:50p,Las Vegas NV 2:15a,San Bernardino CA 8:35a,Riverside CA 8:59a,Los Angeles CA 10:40a'),      # as the Union Pacific has it: here it says 6:00, 3:00, 9:15, 9:43 and 11:10
 ('Los Angeles Limited',1,f'Los Angeles CA 12:01p,Riverside CA 1:30p,San Bernardino CA 1:55p,Las Vegas NV 8:05p,Salt Lake City UT 7:15a,Chicago IL +2:35p North Western Station,Chicago IL 6:30p {LS},Harmon NY 11:32a,{NY}12:30p {GC}')]),
through(184,3,NYC,'Commodore Vanderbilt, Advance Commodore Vanderbilt - Exposition Flyer. Every other day',[
 ('Exposition Flyer',0,f'{NY}4:45p {GC},Harmon NY 5:31p,Chicago IL 8:40a {LS},Chicago IL 1:30p Union Station,Denver CO 8:20a,Salt Lake City UT 7:25a,Sacramento CA 3:45a,Stockton CA 4:50a,Oakland CA 7:50a,San Francisco CA 8:50a'),
 ('Exposition Flyer',1,f'San Francisco CA 6:00p,Oakland CA 6:45p,Stockton CA 9:20p,Sacramento CA 10:30p,Salt Lake City UT 8:00p,Denver CO 1:00p,Chicago IL 9:45a Union Station,Chicago IL 2:35p {LS},Harmon NY 7:19a,{NY}8:20a {GC}')]),
through(184,4,NYC,'The Chicagoan, Commodore Vanderbilt - Golden State. Every other day',[
 ('Golden State',0,f'{NY}11:30p {GC},Harmon NY 12:18a,Buffalo NY 7:30a,Chicago IL 3:30p {LS},Chicago IL 10:15p {LS},Kansas City MO 8:25a,Tucson AZ 7:00a,Phoenix AZ 9:29a,Palm Springs CA 2:36p,Los Angeles CA 5:15p'),
 ('Golden State',1,f'Los Angeles CA 12:30p,Palm Springs CA 3:00p,Phoenix AZ 10:03p,Tucson AZ 12:28a,Kansas City MO +1:10a,Chicago IL 11:30a {LS},Chicago IL 4:00p {LS},Harmon NY 8:24a,{NY}9:25a {GC}')])]
SW=f'{NY}7:30p {GC},Harmon NY 8:16p,Albany NY 10:21p,Syracuse NY 12:45a,Buffalo NY 3:20a,Cleveland OH 6:37a,Indianapolis IN 10:35a,St. Louis MO 3:55p,'; ES=f',St. Louis MO 9:45a,Indianapolis IN 2:20p,Cleveland OH 9:20p,Buffalo NY 12:25a,Syracuse NY 3:00a,Albany NY 5:35a,Harmon NY 7:48a,{NY}8:45a {GC}'
S1='St. Louis MO 5:30p,Little Rock AR 1:15a,Texarkana AR 5:00a,Marshall TX 6:34a,Longview TX 7:10a,'; S2='Texarkana AR 5:00a,Marshall TX 6:34a,Longview TX 7:10a,Palestine TX 9:55a,'; S3=',Longview TX 6:47p,Marshall TX 7:20p,Texarkana AR 8:25p'; S4=',Palestine TX 3:40p'+S3
S5='Cincinnati OH 9:10a,Lexington KY 10:00a,Chattanooga TN 4:20p,Atlanta GA 9:35p,Macon GA 12:05a,Valdosta GA 4:30a,Jacksonville FL 7:30a'; S6='Cincinnati OH 9:15p,Lexington KY 10:10p,Chattanooga TN 5:20a,Atlanta GA 10:40a,Macon GA 1:10p,Valdosta GA 5:01p,Jacksonville FL 7:55p'
N5='Jacksonville FL 10:00p,Valdosta GA 12:55a,Macon GA 5:50a,Atlanta GA 8:40a,Chattanooga TN 12:01p,Lexington KY 6:55p,Cincinnati OH 9:55p,'; N6='Jacksonville FL 9:00a,Valdosta GA 11:55a,Macon GA 4:25p,Atlanta GA 6:55p,Chattanooga TN 10:15p,Lexington KY 4:57a,Cincinnati OH 7:55a,'
CS='Central Station'
R185=[through(185,0,NYC,'Southwestern Limited - Sunshine Special',[
 ('Sunshine Special',0,SW+S1+'Dallas TX 9:50a,Ft. Worth TX 10:45a'),('Sunshine Special',0,S2+'Houston TX 2:00p,Galveston TX 4:10p'),
 ('Sunshine Special',0,S2+'Austin TX 3:20p,San Antonio TX 5:35p,Laredo TX 10:00p,Monterrey MX 6:50a,San Luis Potosi MX 7:50p,Mexico City MX 8:50a'),
 ('Sunshine Special',1,'Ft. Worth TX 3:15p,Dallas TX 4:15p'+S3+',Little Rock AR 12:40a,St. Louis MO 8:30a'+ES),('Sunshine Special',1,'Galveston TX 9:40a,Houston TX 11:45a'+S4),
 ('Sunshine Special',1,'Laredo TX 3:40a,San Antonio TX 8:40a,Austin TX 10:50a'+S4)]),
through(185,1,NYC,'Southwestern Limited - Texas Special',[
 ('Texas Special',0,SW+'St. Louis MO 5:30p,Muskogee OK 3:30a,McAlester OK 5:05a,Denison TX 7:10a,Greenville TX 8:42a,Highland Park TX 9:47a,Dallas TX 9:55a,Waco TX 12:30p,Temple TX 1:35p,Austin TX 3:20p,San Antonio TX 5:35p'),
 ('Texas Special',0,'Muskogee OK 3:30a,McAlester OK 5:05a,Denison TX 7:10a,Denton TX 9:02a,Ft. Worth TX 9:55a'),('Meteor',0,SW+'St. Louis MO 6:17p,Tulsa OK 5:25a,Oklahoma City OK 8:30a'),
 ('Texas Special',1,'San Antonio TX 8:45a,Austin TX 10:45a,Temple TX 12:35p,Waco TX 1:35p,Dallas TX 4:15p,Highland Park TX 4:25p,Greenville TX 5:35p,Denison TX 6:55p,McAlester OK 8:48p,Muskogee OK 10:20p,St. Louis MO 8:30a'+ES),
 ('Texas Special',1,'Ft. Worth TX 4:00p,Denton TX 4:50p,Denison TX 6:55p,McAlester OK 8:48p,Muskogee OK 10:20p'),('Meteor',1,'Oklahoma City OK 5:00p,Tulsa OK 8:00p,St. Louis MO 7:59a'+ES)]),
through(185,2,NYC,'Royal Palm - Ponce de Leon',[
 ('Royal Palm',0,f'Chicago IL 11:45p {CS},Chicago IL 11:56p 63rd Street,Kankakee IL 1:05a,Lafayette IN 2:40a,Indianapolis IN 4:20a,Cincinnati OH 7:50a,'+S5),
 ('Royal Palm',0,'Detroit MI 11:20p,Toledo OH 1:08a,Bellefontaine OH 3:45a,Springfield OH 4:35a,Dayton OH 5:20a,Middletown OH 5:52a,Cincinnati OH 6:50a,'+S5),
 ('Royal Palm',0,'Buffalo NY 8:27p,Erie PA 10:22p,Cleveland OH 12:30a,Cleveland OH 12:50a,Linndale OH 1:00a,Crestline OH 2:22a,Galion OH 2:40a,Columbus OH 4:00a,Springfield OH 4:55a,Dayton OH 5:35a,Middletown OH 6:05a,Cincinnati OH 7:05a,'+S5),
 ('Ponce de Leon',0,f'Chicago IL 1:00p {CS},Chicago IL 1:11p 63rd Street,Kankakee IL 2:10p,Lafayette IN 3:40p,Indianapolis IN 5:20p,Cincinnati OH 9:05p,'+S6),
 ('Ponce de Leon',0,'Detroit MI 11:00a,Toledo OH 12:33p,Bellefontaine OH 3:05p,Springfield OH 3:55p,Dayton OH 4:30p,Middletown OH 4:58p,Cincinnati OH 5:45p,'+S6),
 ('Ponce de Leon',0,'Buffalo NY 8:10a,Erie PA 9:56a,Cleveland OH 12:10p,Cleveland OH 2:50p,Linndale OH 3:00p,Crestline OH 4:19p,Galion OH 4:30p,Columbus OH 5:50p,Springfield OH 7:00p,Dayton OH 7:35p,Middletown OH 8:03p,Cincinnati OH 8:55p,'+S6),
 ('Royal Palm',1,N5+f'Cincinnati OH 11:55p,Indianapolis IN 1:45a,Lafayette IN 3:46a,Kankakee IL 6:10a,Chicago IL 7:20a 63rd Street,Chicago IL 7:35a {CS}'),
 ('Royal Palm',1,N5+'Cincinnati OH 11:30p,Middletown OH 12:15a,Dayton OH 12:48a,Springfield OH 1:20a,Bellefontaine OH 2:15a,Toledo OH 5:00a,Detroit MI 7:00a'),
 ('Royal Palm',1,N5+'Cincinnati OH 11:50p,Middletown OH 12:38a,Dayton OH 1:20a,Springfield OH 1:58a,Columbus OH 3:15a,Galion OH 4:50a,Linndale OH 6:37a,Cleveland OH 6:55a,Cleveland OH 7:55a,Erie PA 10:15a,Buffalo NY 12:05p'),
 ('Ponce de Leon',1,N6+f'Cincinnati OH 9:00a,Indianapolis IN 10:10a,Lafayette IN 11:40a,Kankakee IL 1:15p,Chicago IL 2:24p 63rd Street,Chicago IL 2:40p {CS}'),
 ('Ponce de Leon',1,N6+'Cincinnati OH 9:00a,Middletown OH 9:45a,Dayton OH 10:15a,Springfield OH 10:55a,Bellefontaine OH 11:40a,Toledo OH 2:20p,Detroit MI 4:05p'),
 ('Ponce de Leon',1,N6+'Cincinnati OH 9:15a,Middletown OH 10:00a,Dayton OH 10:30a,Springfield OH 11:10a,Columbus OH 12:05p,Galion OH 1:40p,Crestline OH 1:50p,Linndale OH 3:12p,Cleveland OH 3:30p,Cleveland OH 4:10p,Erie PA 7:00p,Buffalo NY 9:25p')])]
GS_='Grand Central Station'
R408=[through(408,0,BO,'Capitol Limited - The Chief',[
 ('Chief',0,f'Washington DC 5:30p,Silver Spring MD 5:44p,Pittsburgh PA 12:20a P&LE Station,Chicago IL 8:15a {GS_},Chicago IL 1:30p Dearborn Station,Albuquerque NM +2:20p,Williams AZ 9:15p,Barstow CA 4:15a,Pasadena CA 7:55a,Los Angeles CA 8:30a'),
 ('Chief',1,f'Los Angeles CA 12:30p,Pasadena CA 1:00p,Barstow CA 4:35p,Williams AZ 1:41a,Albuquerque NM 8:50a,Chicago IL +11:30a Dearborn Station,Chicago IL 4:30p {GS_},Pittsburgh PA 2:03a P&LE Station,Silver Spring MD 8:35a,Washington DC 8:55a')]),
through(408,1,BO,'Shenandoah, Chicago-Washington Express - Gold Coast',[
 ('Gold Coast',0,f'Washington DC 11:40p,Silver Spring MD 11:54p,Pittsburgh PA 7:30a P&LE Station,Chicago IL 3:45p {GS_},Chicago IL 8:30p North Western Station,Ogden UT +9:30a,Reno NV 10:50p,Sacramento CA 5:05a,Oakland CA 7:58a,San Francisco CA 8:50a'),
 ('Gold Coast',1,f'San Francisco CA 7:00p,Oakland CA 7:44p,Sacramento CA 10:40p,Reno NV 4:45a,Ogden UT 7:00p,Chicago IL +7:30a North Western Station,Chicago IL 10:40a {GS_},Pittsburgh PA 10:25p P&LE Station,Silver Spring MD 7:10a,Washington DC 7:30a')])]
def insert(r,new):
    """Puts a stop into a column where its time says, before the first one or after the last where it lies outside; not one that is there already."""
    at=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); c=[(g,x) for g in r['segments'] for x in g if x.get('time')]
    if not c or any(x['stop']==new['stop'] and x['time']==new['time'] for _,x in c): return 0
    v=at(new)
    for (_,a),(g,b) in zip(c,c[1:]):
        if (at(b)-at(a))%1440<720 and (v-at(a))%1440<=(at(b)-at(a))%1440: k=next(i for i,x in enumerate(g) if x is b); g.insert(k,new); return 1
    if (at(c[0][1])-v)%1440<=(v-at(c[-1][1]))%1440: c[0][0].insert(0,new)
    else: c[-1][0].append(new)
    return 1
def onday(r,c):
    """The day on which a time put in by hand falls: that of the line above it, or the next one where the clock has passed midnight since; of the line below where it is the first."""
    of=lambda x:x.get('day_offset',0)*1440+int(x['time'][:2])*60+int(x['time'][3:]); g=next((g for g in r['segments'] if any(x is c for x in g)),[]); L=[x for x in g if x.get('time')]; i=next((i for i,x in enumerate(L) if x is c),None); c.pop('day_offset',None)
    if i is None or len(L)<2: return
    v=of(c); o=-((v-of(L[i-1])+120)//1440) if i else (of(L[1])-v)//1440      # two hours back may be a time zone
    if o>0: c['day_offset']=o
    for x,y in zip(L[i:],L[i+1:]):      # the lines below had counted their days from the wrong time
        if y.get('day_offset') and of(y)-of(x)>=1440: y['day_offset']-=1; y['day_offset'] or y.pop('day_offset')
        else: break
def midnight(r):
    """The figures of noon and midnight differ only in their weight: 8:57 PM, "12:20 PM", 11:22 PM in the next time zone. Where the stops before and after are half a day from the one and beside the other, it is the other. -> how many"""
    at=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); c=[x for g in r['segments'] for x in g if x.get('time')]; n=0
    for noon in (True,False):
        for a,b,d in zip(c,c[1:],c[2:]):
            v=at(b); w=(v+720)%1440
            if (v>=720)==noon and v%720<60 and (v-at(a))%1440>660 and (at(d)-v)%1440>660 and (w-at(a))%1440<=300 and ((at(d)-w)%1440<=300 or (at(d)-w)%1440>=1375): b['time']=f'{w//60:02}:{w%60:02}'; onday(r,b); n+=1
    return n
def smudged(r):
    """A cell of which fewer than three figures can be read, and that does not fit between the times above and below it, is no time: a letter of the name that runs down the column. -> how many"""
    at=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); c=[x for g in r['segments'] for x in g if x.get('time')]; bad=[len(re.findall(r'\d',re.sub('[oOlI一]','0',str(x.get('printed') or ''))))<3 and not x.get('by') for x in c]; gone=set(); i=1
    while i<len(c):
        j=i
        while j<len(c) and bad[j]: j+=1
        if i<j<len(c) and not bad[i-1] and (at(c[j])-at(c[i-1]))%1440<=240 and sum((at(q)-at(p))%1440 for p,q in zip(c[i-1:j],c[i:j+1]))>(at(c[j])-at(c[i-1]))%1440: gone|={id(x) for x in c[i:j]}
        i=j+1
    if gone: r['segments']=[l for g in r['segments'] if (l:=[x for x in g if id(x) not in gone])]
    return len(gone)
def blotted(r):
    """A sign before the figures, or a line through them, was read as one more figure: "i6 38" as 2638. Where the time made of it does not fit between those above and below it, and it does without one of its figures, that is the time. -> how many"""
    at=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); c=[x for g in r['segments'] for x in g if x.get('time')]; n=0
    for a,b,d in zip([None,*c],c,[*c[1:],None]):
        p=re.sub(r'\D','',str(b.get('printed') or '')); v=at(b)
        if len(p) not in(4,5) or len(p)==4 and 0<int(p[:2])<=12 and int(p[2:])<60 or a is d or 'M' in str(b['printed']).upper() or not(a is None or d is None) and v==at(d): continue
        far=lambda w:(at(d)-w)%1440 if a is None else (w-at(a))%1440      # the first and the last time have a neighbour on one side only
        span=90 if a is None or d is None else (at(d)-at(a))%1440
        if far(v)<=max(span,120)*(a is None or d is None) or a and d and (far(v)<=span or span>900): continue
        fit={}
        for i in range(len(p)):
            q=p[:i]+p[i+1:]; h,m=int(q[:-2]),int(q[-2:])
            if q[0]!='0' and 0<h<=12 and m<60:
                for w in (h%12*60+m,h%12*60+m+720):
                    if far(w)<=span: fit.setdefault(w,i)
        w=[w for w,i in fit.items() if not i] or (list(fit) if a and d else [])
        if len(w)==1: b['time']=f'{w[0]//60:02}:{w[0]%60:02}'; onday(r,b); n+=1
    return n
def bare(s): return re.sub(r'(lve?|lye|ive|arr?|zar)$|^(lve?|arr?|ive)(?=[a-z]{4})','',re.sub('[^a-z]','',re.sub(r'[^\x00-\x7f]','',re.sub(r'(?i)[\W_]+[a-z]\W*$','',s)).lower()))
def corrected(A):
    """Single figures and names that were read wrongly, set right by eye: corrections.txt has a line for each, "page column stop: what is printed"."""
    from pathlib import Path
    from rapidfuzz import fuzz
    by={n:o for n,o in A}; done=0; wide=[]; at=lambda h:int(h[:2])*60+int(h[3:]); every=lambda r:[c for g in r['segments'] for c in g]; said=lambda c,S:c['stop'] in S or c.get('printed_stop') in S      # a station is found by its line on the page too: 'W. 42d St' is New York by now
    for l in Path(__file__).with_name('corrections.txt').read_text(encoding='utf8').splitlines():
        m=re.fullmatch(r'((?:rail|bus)_\d{4}(?:_[a-z]\w*)?)(_\d\w*)? (\d+|\*) (.*?)(?:@(\d\d:\d\d))?: (.+?)(?: *#.*)?',l)
        if not m: assert not l.strip() or l[0]=='#',l; continue
        page,part,col,stop,when,val=m[1],m[2],m[3],m[4],m[5],m[6]; hit=0; again=set()
        S={stop}; loose=set(); tables=set()
        if stop not in('numbers','mode','number','name','column','kind','line','days','bus','sign') and stop[:1]!='+':      # the line is found again when it is read better than when the correction was written: 'Chicagoar' and 'Chicago arr'
            names={c['stop'] for t in by.get(page,()) if not part or t['id']==page+part for r in t['trips'] for c in every(r)}; loose={n for n in names-{stop} if bare(n)==bare(stop)}
            if col=='*' and stop not in names: S|=loose      # all lines of the name, not only the one that is spelt like this
            names-={stop}
            if not loose and len(bare(stop))>5: like=sorted(((fuzz.ratio(bare(n),bare(stop)),n) for n in names),reverse=True); loose={like[0][1]} if like and like[0][0]>=88 and (len(like)<2 or like[1][0]<like[0][0]-3) else set()
        for S in(S,loose):
          if hit or not S: break
          if S is loose and col!='*' and sum(said(c,S) and when in(None,c['time']) for t in by.get(page,()) if not part or t['id']==page+part for r in t['trips'] if r.get('column') is not None and abs(r['column']-int(col))<=4 for c in every(r))!=1: break      # Kansas City stands four times in the column: which one was meant is not known
          for t in list(by.get(page,())):
            if part and t['id']!=page+part: continue
            if stop=='numbers': hit+=1; continue      # for finalize.py
            if stop=='mode':      # a whole table of buses, or the column headed 'Bus' in one of trains, which then stands in a table of its own
                if col=='*': t['motor']=val=='bus'; hit+=1; continue
                part_=[r for r in t['trips'] if r.get('column') is not None and abs(r['column']-int(col))<=4 and when in(None,every(r)[0]['time'])]; hit+=len(part_)
                if part_: t['trips']=[r for r in t['trips'] if r not in part_]; own=next((o for o in by[page] if o['id']==t['id']+'b'),None); own['trips'].extend(part_) if own else by[page].append({**t,'id':t['id']+'b','trips':part_,'motor':True})
                continue
            if stop=='number' and when is None and col!='*':      # of several trains in one column those without a number, where the others have theirs
                own=[r for r in t['trips'] if r.get('column') is not None and abs(r['column']-int(col))<=4]; hit+=len(own); has=any(r['number']==val for r in own); void=[r for r in own if not r['number']]
                for r in void if has or void else own: r['number']=None if val=='-' else val
                continue
            if stop=='number' and when and col!='*':      # a train that begins further down in the column of another
                own=[r for r in t['trips'] if r.get('column') is not None and abs(r['column']-int(col))<=4]; r,k=next(((r,k) for r in own for k,c in enumerate(every(r)) if k and c['time']==when),(None,0))
                if r and not any(every(o)[0]['time']==when for o in own):
                    one,two=[],[]
                    for g in r['segments']: one.append(g[:max(0,k)]); two.append(g[max(0,k):]); k-=len(g)
                    r['segments']=[g for g in one if g]; t['trips'].insert(t['trips'].index(r)+1,{**r,'segments':[g for g in two if g],'_cut':1})
            for r in t['trips'][:]:
                if col!='*' and (r.get('column') is None or abs(r['column']-int(col))>4): continue
                own=next((g for g in r['segments'] if g and g[0]['time']==when),None) if stop=='kind' and when!=every(r)[0]['time'] else None
                if own:      # kind@16:15: only the part that starts then, the plane at the foot of the column of a bus
                    for c in own: c['kind']=val
                    hit+=1; continue
                if (stop in('number','name','kind','days','bus','line','column') or stop[:1]=='+') and when not in(None,every(r)[0]['time']): continue      # name@20:00: of two trains in one column the one that starts then
                if stop=='number': r['number']=None if val=='-' else val; hit+=1; continue
                if stop=='kind' and val[0].isdigit(): n_,w=val.split(); t.setdefault('kinds',{})[n_]=w; hit+=1; continue      # 28-606: only the part that runs as 606 is a mixed train
                if stop=='kind':      # mixed, motor, freight, taxi or plane, by a sign that a note at the foot of the page explains; steamer
                    for c in every(r): c.update({'by':'ferry'} if val=='steamer' else {'kind':val})
                    hit+=1; continue
                if stop=='name': r['train_name']=val; hit+=1; tables.add(t['id']); continue
                if stop=='line':      # the railroad whose train it is; numbers behind the name: these trains of the page
                    n_=val.split(); w=[n_.pop() for _ in val.split() if n_[-1].isdigit()]
                    if not w or r['number'] in w: r['line']=' '.join(n_); hit+=1
                    continue
                if stop=='days': r['days']=val; hit+=1; continue
                if stop=='sign':      # "y bus": what the foot of the page says of a little letter beside the times
                    n_,w=val.split()
                    for c in every(r):
                        if (c.get('mark') or ' ')[0] in n_: c['by']=w; hit+=1
                    continue
                if stop=='bus' and val=='-':      # a word beside the column was taken for one over it
                    for c in every(r): c.pop('by',None)
                    hit+=1; continue
                if stop=='bus':      # "from 05:50", "to 10:16": this part of a column headed "75-Bus" goes by road, the rest is train 75
                    E=[c for c in every(r)]; w=val.split(); line=lambda k,d:next((i for i,c in enumerate(E) if c['time']==w[w.index(k)+1]),None) if k in w else d; j=line('to',len(E)-1); i=line('from',0)
                    if 'from' in w and 'to' in w: i,j=next(((max(k for k in range(j) if E[k]['time']==w[1]),j) for j,c in enumerate(E) if c['time']==w[3] and any(x['time']==w[1] for x in E[:j])),(None,None))      # the last one before its end: Chicago 18:00, Sun Valley 18:00, Shoshone 20:00
                    if i is None or j is None: continue
                    for k,c in enumerate(E):
                        if not('from' in w and 'to' in w): c.pop('by',None)      # both: a ride by bus in the middle of the column
                        if i<=k<=j: c['by']='bus'
                    hit+=1; continue
                if stop=='column': t['trips'].remove(r); hit+=1; continue      # no train at all
                if stop[:1]=='+':      # a stop that was not read; '+<' before the first and '+>' after the last one, for a bus that is under way for more than a day; 11:20 by bus: on a line of its own, not of the train
                    above,_,n=stop[1:].rpartition('|'); n,st=n.lstrip('<>').rsplit(', ',1); at_,_,by_=val.partition(' by '); new=dict(stop=n.split(' (')[0],state=st,printed=at_,time=at_,**({'printed_stop':n} if ' (' in n else {}),**({'by':by_} if by_ else {})); end={'<':0,'>':-1}.get(stop[1])
                    if above:      # right above the line of this name
                        for g in r['segments']:
                            k=next((k for k,c in enumerate(g) if c['stop'].startswith(above)),None)
                            if k is not None: g.insert(k,new); hit+=1; break
                    elif end is None: hit+=insert(r,new)
                    else: r['segments'][end].insert(0 if not end else len(r['segments'][end]),new); hit+=1
                    onday(r,new); continue
                for g in r['segments']:
                    for c in [c for c in g if said(c,S) and when in(None,c['time'])]:
                        if val=='-': g.remove(c)
                        elif re.fullmatch(r'\(.*T\.\)',val): c['clock']=clocks.of(val)      # (P.D.T.): the clock that this table prints the town by, as if it stood behind the name
                        elif re.fullmatch(r'\d\d:\d\d',val): c['time']=val; c.pop('uncertain',None); onday(r,c); again|={id(r)}
                        else:
                            c['stop'],c['state']=val.rsplit(', ',1); c.pop('printed_stop',None); c.pop('state_inferred',None)
                            if ' (' in c['stop'] and t['mode']=='train' and stations.station((c['stop'].split(' (')[0],c.get('state')),c['stop'],t['operator'],()): c['printed_stop']=c['stop']; c['stop']=c['stop'].split(' (')[0]      # Richmond (Main Street Station), VA: the town, and which of its stations
                        hit+=1
                r['segments']=[g for g in r['segments'] if g]
                if not r['segments']: t['trips'].remove(r)
        if len(tables)>1 and col!='*' and val!='-': wide.append(f'{page} {col} {val}')      # one below the other on the page: meant for one of them, as a rule
        if not hit and loose and not any(c['stop']==stop for t in by.get(page,()) for r in t['trips'] for c in every(r)): stop=min(loose)
        if not hit and col!='*' and re.fullmatch(r'\d\d:\d\d',val):      # nor was this one: its state is that of the same line in the columns beside it
            for t in by.get(page,()):
                st=next((c.get('state') for r in t['trips'] for c in every(r) if c['stop']==stop),None); rows=any(c['stop']==stop for r in t['trips'] for c in every(r))
                for r in t['trips'] if rows else ():
                    if r.get('column') is None or abs(r['column']-int(col))>4: continue
                    new=dict(stop=stop,printed=val,time=val,**({'state':st} if st else {})); beside=next((l for l in map(every,t['trips']) if any(c['stop']==stop for c in l)),[]); i=next((i for i,c in enumerate(beside) if c['stop']==stop),0)
                    n=beside[i+1]['stop'] if i+1<len(beside) else None; g,k=next(((g,k) for g in r['segments'][::-1] for k in range(len(g)-1,0,-1) if g[k]['stop']==n and n!=g[k-1]['stop']!=stop or g[k]['stop']==g[k-1]['stop']==n),(None,0))
                    if g and (at(g[k]['time'])-at(val))%1440<600 and (at(val)-at(g[k-1]['time']))%1440>=720: j=next(j for j,x in enumerate(r['segments']) if x is g); r['segments'][j:j+1]=[g[:k],[new]+g[k:]]; hit+=1; onday(r,new)      # a branch that starts here: the line beside it says before which town
                    else: hit+=insert(r,new); onday(r,new)
        if not hit and os.environ.get('WHY'): print('  ',sorted({(c['stop'],c['time']) for t in by.get(page,()) for r in t['trips'] if r.get('column') is not None and col!='*' and abs(r['column']-int(col))<=4 for c in every(r)},key=lambda v:v[1])[:60])
        if len(again)>1: print('a time that was given to several trains of one column:',l)
        done+=hit; hit or print('correction that fits nothing any more:',l)
    for o in by.values():      # cut for its number by a line written when the upper part had none: both have the same by now, and are one train
        for t in o:
            for a,b in list(zip(t['trips'],t['trips'][1:]))[::-1]:
                if b.pop('_cut',0) and a['number']==b['number'] and all(a.get(k)==b.get(k) for k in ('column','days','line','train_name')) and not any(c.get('by') for r in (a,b) for c in every(r)): a['segments']+=b['segments']; t['trips']=[r for r in t['trips'] if r is not b]
    print('figures and names set right by eye',done); wide and print('names that fit a column in several tables of their page',len(wide),wide); return [(n,[t for t in o if t['trips']]) for n,o in A]
import by_hand_rows
# Table 2428: two rows and 24 buses, which the software took for a heading. "Buses return to Utica immediately upon arrival in Little Falls": tools/guessed.txt lets them.
def shuttle(page,i,no,op,title,eff,a,b,ride,buses,book='bus'):
    out=[]
    for r in buses.split(','):
        d,x=r.split(); h,m=map(int,x[:-1].split(':')); t=h%12*60+m+720*(x[-1]=='p'); u=t+ride
        out.append(dict(number=None,days={'D':'daily','X':'except_sunday','W':'saturdays_sundays','M':'mon_tue_wed_thu_fri','S':'saturday_only','U':'sunday_only'}[d],days_printed=None,direction='down',confidence='high',column=None,segments=[[dict(stop=a[0],state=a[1],time=f'{t//60:02}:{t%60:02}',type='depart'),dict(stop=b[0],state=b[1],time=f'{u//60%24:02}:{u%60:02}',type='arrive',**({'day_offset':1} if u>=1440 else {}))]]))
    return dict(id=f'{book}_{page:04}_{i}',mode='bus',operator=op,operator_from='page',table=no,title=title,effective=eff,timezone='Eastern Standard',timezone_from='page',source={'guide':'Official Motor Coach Guide','issue':'1948-07','pdf_page':page} if book=='bus' else {'guide':'Official Guide of the Railways','issue':'1948-04','pdf_page':page},copied_by='eye',trips=out)
# Page 1197, the Chicago, Aurora & Elgin: one column prints all that comes and goes at that hour. The cars to Aurora, Batavia and Elgin run together as far as Wheaton, and a motor coach meets them at Lakewood for St. Charles and Geneva; the table going
# back stands below the one going out, at the same edge of the page. Each column is taken apart into those. The railway printed no numbers; '~' and a number says that parts are one train, and the site does not show it.
def aurora(o):
    WAY=['wells','elmhurst','villapark','lombard','glenellyn','wheaton','warrenville','aurora','batavia','lakewood','stcharles','geneva','wayne','elgin']; BACK=['elgin','wayne','geneva','stcharles','lakewood','batavia','aurora','warrenville','wheaton','glenellyn','lombard','villapark','elmhurst','wells']
    NAME=dict(zip(WAY,['Chicago','Elmhurst','Villa Park','Lombard','Glen Ellyn','Wheaton','Warrenville','Aurora','Batavia','Lakewood','St. Charles','Geneva','Wayne','Elgin'])); DAY={'*':'daily','†':'except_sunday','g':'mon_tue_wed_thu_fri','k':'saturday_only','■':'saturdays_sundays'}
    def who(c):
        s=re.sub('[^a-z]','',(c.get('printed_stop') or c['stop']).lower()); s='lakewood' if re.match('genevatr|lakewood',s) else 'wells' if s.startswith('chicago') else s
        return next((w for w in WAY if s.startswith(w[:5])),None)
    def sign(c):      # the dagger is often read as a t or, before 5:49, as the 1 of 1549
        s=re.sub(r'\s','',str(c.get('printed') or '')); h=int(c['time'][:2])%12 or 12
        return s[0] if s[:1] in tuple('*†gk■') else '†' if re.match(r'[tT]\d',s) or s==f"1{h}{c['time'][3:]}" and h!=1 and len(s)==4 else None
    mins=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); near=lambda a,b:(a-b+720)%1440-720; out=[]; coach=[]; k=0; P=[]
    for x in o[0]['trips']:
        parts=[]
        for c in (c for s in x['segments'] for c in s if c.get('time')):
            w=who(c); g=parts[-1] if parts else None
            if not w: continue
            if g and w==g[1][-1][0] and abs(near(mins(c),mins(g[1][-1][1])))<=5: g[1][-1]=(w,c); continue      # printed on two lines, 'Chicago' and 'Wells Street'; not Elgin 8:21, the end of one train, and Elgin 5:17 below it, the start of another
            order=WAY if g and g[0] else BACK; late=g and not re.search(r'(lve|ive)$',(c.get('printed_stop') or '').lower()) if g and g[0] else g
            if g and late and order.index(w)>order.index(g[1][-1][0]) and abs(near(mins(c),mins(g[1][-1][1])))<=75: g[1].append((w,c))
            else: parts.append([w=='wells',[(w,c)]])
        P+=[(x,*p) for p in parts]
    for q in [q for q in P if not q[1] and BACK.index(q[2][-1][0])<BACK.index('wheaton')]:      # Elgin, Wayne, Geneva and St. Charles were read as one piece of the column, Lakewood to Chicago as another
        r=next((r for r in P if r is not q and not r[1] and abs((r[0].get('column') or 0)-(q[0].get('column') or 0))<9 and BACK.index(r[2][0][0])>BACK.index(q[2][-1][0]) and 0<near(mins(r[2][0][1]),mins(q[2][0][1]))<=60),None)
        if r: r[2][:0]=q[2]; P=[p for p in P if p is not q]
    for x,out_,l in P:
        if l:
            at=dict(l); mark=next((m for _,c in l if (m:=sign(c))),None); days=DAY[mark] if mark else x['days']; k+=1
            def trip(towns,no,to):
                t=[w for w in (WAY if out_ else BACK) if w in towns and w in at]
                if len(t)<2: return
                now=None; seg=[]
                for w in t:
                    m=mins(at[w]); now=m if now is None else now+max(0,near(m,now%1440)); c={i:v for i,v in at[w].items() if i not in('day_offset','type','printed_stop','stop','state','state_inferred')}
                    seg.append({**c,'stop':NAME[w],'state':'IL','time':f'{now%1440//60:02}:{now%60:02}',**({'day_offset':now//1440} if now>=1440 else {}),**({'printed_stop':'Chicago (Wells Street)'} if w=='wells' else {})})
                seg[0]['type']='depart'; seg[-1]['type']='arrive'; to.append(dict(number=no,days=days,days_printed=x.get('days_printed'),direction='down' if out_ else 'up',confidence='high',column=x.get('column'),segments=[seg]))
            trunk=set(WAY[:6]); no=f'~{90000+k}'; ends=[e for e in('aurora','batavia','elgin') if e in at]
            for e in ends: trip(trunk|({'warrenville',e} if e!='elgin' else {'lakewood','wayne','elgin'}),no,out)
            if not ends: trip(trunk|{'warrenville'},no,out)
            trip({'lakewood','stcharles','geneva'},None,coach)
    return [{**o[0],'trips':out},{**o[0],'id':o[0]['id']+'b','mode':'bus','trips':coach}]+o[1:]
FALLS=[shuttle(469,'h1','2428','Central New York Coach Lines, Inc','UTICA-FRANKFORT-ILION-MOHAWK-HERKIMER-LITTLE FALLS','1947-12-10',('Utica','NY'),('Little Falls','NY'),60,
 'X 5:40a,D 6:00a,X 6:40a,D 7:10a,D 8:10a,X 9:10a,D 10:10a,D 11:30a,D 12:10p,D 1:10p,D 2:10p,W 3:10p,M 3:30p,D 4:10p,M 4:40p,D 5:10p,M 5:40p,D 6:10p,D 7:10p,D 8:10p,W 9:10p,D 10:10p,S 11:10p,D 12:10a')]
def dixie():      # Dallas, Mesquite and Terrell, across the top of page 754: 25 buses out and 23 back in columns too narrow to be told apart
    R=['Dallas|TX','Timberlawn|TX','Buckner Home|TX','Truman|TX','Pleasant Mound|TX','Mesquite|TX','Forney|TX','Lawrence|TX','Terrell|TX']
    OUT="""144 D 11:00p - - - 11:20 11:30 11:43 11:53 12:01/136 D 8:00p 8:17 8:20 8:28 - - 8:42 8:52 9:00/136 D 8:00p - - - 8:18 8:27 8:43 8:53 9:01/132 D 7:30p 7:47 7:50 7:58 - - 8:12 8:22 8:30/130 D 6:30p - - - 6:50 7:00 7:19 7:30 7:40
186 X 6:00p 6:17 6:20 6:28 - 6:35 - - -/160 X 5:15p - - - 5:35 5:45 6:05 6:18 6:25/126 D 5:00p 5:17 5:20 5:28 - - 5:42 5:52 6:00/158 X 5:00p - - - 5:18 5:26 5:45 5:56 6:05/128 D 5:00p - - - 5:18 5:26 5:42 5:52 6:00
184 X 4:45p - - - 5:05 5:15 - - -/192 D 2:30p - - - 2:48 2:58 3:12 3:22 3:30/124 D 2:30p 2:47 2:50 2:58 - - 3:11 3:20 3:28/104 D 2:00p 2:17 2:20 2:28 - - 2:42 2:52 3:00/120 D 1:15p 1:32 1:35 1:43 - - 1:57 2:07 2:15
116 D 11:30a 11:47 11:50 12:00 - - 12:12 12:22 12:30/116 D 11:30a - - - 11:48 11:56 12:12 12:22 12:30/190 D 10:45a - - - 11:05 11:14 11:26 11:36 11:45/114 D 9:25a 9:42 9:45 9:53 - - 10:07 10:17 10:25/114 X 9:25a - - - 9:45 9:55 10:07 10:17 10:25
108 X 8:00a - - - - - 8:20 8:30 8:40/108 D 7:20a - - - 7:38 7:47 8:03 8:13 8:21/110 D 7:20a 7:37 7:40 7:48 - - 8:02 8:12 8:20/106 D 4:45a 5:02 5:05 5:13 - - 5:25 5:34 5:40/102 D 1:45a - - - 2:03 2:12 2:28 2:36 2:42"""
    BACK="""141 D 4:00 - - - 3:42 3:34 3:21 3:12 3:05a/181 X 6:50 - - - 6:30 6:20a - - -/171 X 7:30 - - - 7:12 7:02 6:45 6:35 6:25a/101 D 7:30 7:07 7:04 6:58 - - 6:45 6:35 6:25a/171 X 7:35 7:18 7:15 7:07 - 7:02 6:45 6:35 6:25a
157 X 8:15 - - - 7:57 7:47 7:30 7:20 7:10a/105 D 9:25 - - - 9:08 9:00 8:43 8:33 8:25a/105 X 9:30 - - - 9:10 9:02 8:45a - -/107 D 11:30 11:12 11:09 11:03 - - 10:50 10:40 10:30a/125 D 11:30 - - - 11:10 11:02 10:50 10:40 10:30a
195 D 1:05 - - - 12:48 12:40 12:23 12:13 12:05p/111 D 1:05 12:48 12:46 12:40 - - 12:27 12:17 12:10p/113 D 1:35 1:14 1:11 1:05 - - 12:52 12:42 12:35p/119 D 3:30 3:15 3:12 3:05 - - 2:52 2:42 2:35p/119 D 3:31 - - - 3:13 3:05 2:52 2:42 2:35p
121 D 4:45 - - - 4:27 4:19 4:07 3:57 3:50p/103 D 4:45 4:30 4:27 4:20 - - 4:07 3:57 3:50p/191 D 5:15 4:55 4:52 4:44 - - 4:32 4:23 4:15p/187 X 5:50 - - - 5:30 5:20p - - -/123 D 6:55 - - - 6:37 6:29 6:17 6:07 6:00p
129 D 7:15 7:00 6:57 6:50 - - 6:37 6:27 6:20p/131 D 9:35 9:20 9:17 9:10 - - 8:57 8:47 8:40p/133 D 10:15 - - - 9:57 9:50 9:37 9:27 9:20p/137 D 12:25 - - - 12:08 12:00 11:47 11:37 11:30p/117 D 1:38 1:22 1:19 1:12 - - 12:59 12:50 12:43a"""
    trips=[]
    for up,rows in((False,OUT),(True,BACK)):
        for r in rows.replace('\n','/').split('/'):
            n,d,x=r.split(' ',2); trips.append(dict(number=n,days={'D':'daily','X':'except_sunday'}[d],days_printed=None,direction='up' if up else 'down',confidence='high',column=None,segments=[column(R,x,up)]))
    return [dict(id='bus_0754_h1',mode='bus',operator='Dixie Trailways',operator_from='page',table='6955',title='Dallas-Mesquite-Buckner Orphan Home-Terrell',effective='1948-05-25',timezone='Central Standard',timezone_from='page',source={'guide':'Official Motor Coach Guide','issue':'1948-07','pdf_page':754},copied_by='eye',trips=trips)]
def numbered(page,k,op,title,trips):      # the same for a table whose columns have numbers: (number, up, journey[, name])
    t=through(page,k,op,title,[(name[0] if name else None,up,text) for _,up,text,*name in trips])
    for r,(no,*_) in zip(t['trips'],trips): r['number']=no
    return t
# Condensed schedules by way of Pittsburgh: ends that lie on different lines (Toronto and Boston, Chicago and St. Louis) stand one below the other in the same column, so each is written out from the junction.
PG='Pittsburgh PA '; YO='Youngstown OH '; WR='Warren OH '; CL='Cleveland OH '; TL='Toledo OH '; BF='Buffalo NY '; SY='Syracuse NY '; IN='Indianapolis IN '; SL='St. Louis MO '; CH='Chicago IL '
R234=[numbered(234,0,NYC,'CONDENSED SCHEDULE BETWEEN PITTSBURGH, BUFFALO, TORONTO AND BOSTON',[
 ('7',0,f'{PG}11:30p,{YO}1:15a,Ashtabula OH 2:45a,Erie PA 3:50a,{BF}6:00a,Rochester NY 9:26a,{SY}10:47a,Utica NY 11:47a,Schenectady NY 1:03p,Albany NY 1:30p,Springfield MA 6:47p,Worcester MA 8:11p,Boston MA 9:25p'),
 ('7',0,f'{BF}6:00a,Toronto ON 11:55a'),
 ('33',0,f'{PG}5:00p,{YO}6:25p,Ashtabula OH 8:05p,Erie PA 8:58p,{BF}10:40p,Rochester NY 12:05a,{SY}1:26a,Springfield MA 7:35a,Worcester MA 8:47a,Boston MA 9:55a'),
 ('33',0,f'{SY}1:26a,Watertown NY 6:20a,Massena NY 9:40a'),
 ('5',0,f'{PG}10:30a,{YO}11:59a,Ashtabula OH 1:30p,Erie PA 2:50p,{BF}5:20p,Rochester NY 6:57p,{SY}8:40p,Utica NY 9:56p,Schenectady NY 11:48p,Albany NY 12:15a,Springfield MA 4:00a,Worcester MA 5:53a,Boston MA 7:20a'),
 ('5',0,f'{BF}5:20p,Toronto ON 9:10p'),
 ('38',1,f'Boston MA 3:00p,Worcester MA 4:02p,Springfield MA 5:06p,Albany NY 7:50p,Schenectady NY 8:17p,Utica NY 9:35p,{SY}10:30p,Rochester NY 11:56p,{BF}2:30a,Erie PA 3:57a,Ashtabula OH 4:45a,{YO}6:37a,{PG}8:15a'),
 ('38',1,f'Massena NY 2:30p,Watertown NY 5:35p,{SY}10:30p'),('38',1,f'Toronto ON 9:30p,{BF}2:30a'),
 ('10',1,f'Boston MA 7:50p,Worcester MA 8:56p,Springfield MA 10:12p,Albany NY 1:40a,Utica NY 3:33a,{SY}4:40a,Rochester NY 6:20a,{BF}8:10a,Erie PA 9:56a,Ashtabula OH 11:00a,{YO}12:45p,{PG}2:15p'),
 ('34',1,f'Albany NY 11:10a,Schenectady NY 11:40a,Utica NY 12:59p,{SY}2:15p,Rochester NY 3:39p,{BF}5:20p,Erie PA 7:08p,Ashtabula OH 8:15p,{YO}9:45p,{PG}11:15p'),('34',1,f'Toronto ON 1:20p,{BF}5:20p')]),
numbered(234,1,NYC,'CONDENSED SCHEDULE BETWEEN PITTSBURGH, CLEVELAND, DETROIT, CHICAGO AND ST. LOUIS',[
 ('17',0,f'{PG}8:15a,{YO}9:51a,{WR}10:25a,{CL}11:32a,{TL}2:58p,{CH}7:30p'),('17',0,f'{CL}11:32a,{IN}5:15p,{SL}10:45p'),
 ('85',0,f'{PG}12:15p,{YO}1:50p,{WR}2:22p,{CL}3:34p,{TL}6:15p,{CH}9:30p'),('85',0,f'{TL}6:15p,Detroit MI 8:00p'),('85',0,f'{CL}3:34p,{IN}12:05a,{SL}7:10a'),
 ('23',0,f'{PG}6:00p,{YO}7:40p,{WR}8:15p,{CL}9:25p,{TL}1:15a,{CH}5:55a'),('23',0,f'{CL}9:25p,{IN}2:20a,{SL}7:25a'),
 ('79',0,f'{PG}9:00p,{YO}10:30p,{WR}10:56p,{CL}12:03a,{TL}3:15a,{CH}7:10a'),('79',0,f'{CL}12:03a,{IN}6:40a,{SL}11:30a'),
 ('87',0,f'{PG}12:40a,{YO}1:55a,{WR}2:18a,{CL}3:23a,{TL}5:22a,Detroit MI 7:30a'),
 ('88',1,f'{CH}8:00p,{TL}2:00a,{CL}4:20a,{WR}5:40a,{YO}6:15a,{PG}7:50a'),('88',1,f'Detroit MI 11:25p,{TL}2:00a'),
 ('24',1,f'{CH}11:10p,{TL}4:20a,{CL}8:00a,{WR}9:11a,{YO}9:40a,{PG}11:15a'),('24',1,f'{SL}6:00p,{IN}11:00p,{CL}8:00a'),
 ('26',1,f'{CH}1:00a,{TL}9:45a,{CL}1:00p,{WR}2:12p,{YO}2:40p,{PG}4:10p'),('26',1,f'Detroit MI 8:00a,{TL}9:45a'),('26',1,f'{SL}11:32p,{IN}4:35a,{CL}1:00p'),
 ('86',1,f'{CH}9:35a,{TL}3:05p,{CL}6:00p,{WR}7:05p,{YO}7:35p,{PG}9:05p'),('86',1,f'Detroit MI 1:20p,{TL}3:05p')])]
# Table 15 of the Reading, buses between Mt. Carmel Junction and Mt. Carmel: its lines had been read into the towns of the table to the left. The sign for holidays only is left out.
CARMEL=[shuttle(382,f'h{k}','15','Reading Company','MT. CARMEL BRANCH','1948-01-01',*(e if k else e[::-1]),12,l,'rail') for e in [(('Mt. Carmel','PA'),('Mt. Carmel Junction','PA'))] for k,l in
 ((0,'X 2:55a,X 9:43a,X 11:30a,X 5:53p,X 9:00p,U 9:53a,U 12:32p,U 6:12p,U 8:54p,U 11:42p'),(1,'X 2:35a,X 9:19a,X 11:00a,X 5:29p,X 8:39p,U 9:33a,U 12:13p,U 5:52p,U 8:33p,U 11:23p'))]
FLAGLER=[dict(numbered(553,'h1','Louisville & Nashville Railroad','ST. LOUIS, EVANSVILLE AND NASHVILLE',[('12',True,'Nashville TN 2:30p,Evansville IN 5:35p','Dixie Flagler')]),timezone='Central Standard')]      # the last column of the page, two times beside its name
# The Cuba Railroad: its branches stand in the columns of the main line, between one half of a train and the other, and carry their numbers on into it. So the page is written out train by train.
CUBA=[numbered(81,0,'The Cuba Railroad Company','HAVANA, SANTA CLARA, CAMAGUEY AND SANTIAGO DE CUBA',[
 ('1',0,'Havana CU 10:15p,Santa Clara CU 5:50a,Santa Clara CU 6:15a,Cumbre CU 6:57a,Cumbre CU 7:03a,Cabaiguan CU 7:43a,Guayos CU 7:51a,Zaza Del Medio CU 8:06a,Zaza Del Medio CU 8:14a,Jatibonico CU 8:50a,Majagua CU 9:10a,Ciego De Avila CU 9:37a,Ciego De Avila CU 9:43a,Baragua CU 10:03a,Piedrecitas CU 10:46a,Florida CU 11:07a,Camaguey CU 11:45a,Camaguey CU 12:05p,Marti CU 1:14p,Marti CU 1:24p,Las Tunas CU 2:34p,Cacocum CU 4:02p,Cacocum CU 4:10p,Alto Cedro CU 5:01p,Alto Cedro CU 5:10p,Miranda CU 5:41p,San Luis CU 6:25p,Cristo CU 6:46p,Santiago de Cuba CU 7:10p'),
 ('3',0,'Havana CU 8:10a,Santa Clara CU 2:58p,Santa Clara CU 3:25p,Cumbre CU 4:10p,Cumbre CU 4:15p,Cabaiguan CU 5:03p,Guayos CU 5:12p,Zaza Del Medio CU 5:27p,Zaza Del Medio CU 5:34p,Jatibonico CU 6:15p,Majagua CU 6:39p,Ciego De Avila CU 7:10p,Ciego De Avila CU 7:18p,Baragua CU 7:40p,Piedrecitas CU 8:32p,Florida CU 8:55p,Camaguey CU 9:40p'),
 ('21',0,'Santa Clara CU 10:05a,Cumbre CU 10:54a,Cumbre CU 11:00a,Cabaiguan CU 11:51a,Guayos CU 12:01p,Zaza Del Medio CU 12:18p,Zaza Del Medio CU 12:28p,Jatibonico CU 1:07p,Majagua CU 1:31p,Ciego De Avila CU 2:06p,Ciego De Avila CU 2:16p,Baragua CU 2:39p,Piedrecitas CU 3:28p,Florida CU 3:54p,Camaguey CU 4:40p'),
 (None,0,'Ciego De Avila CU 5:30a,Baragua CU 5:52a,Piedrecitas CU 6:38a,Florida CU 7:03a,Camaguey CU 7:55a'),
 ('19',0,'Santa Clara CU 11:55a,Cumbre CU 12:44p,Cumbre CU 12:50p,Trinidad CU 3:30p,Casilda CU 3:50p'),
 ('115',0,'Cumbre CU 4:50p,Trinidad CU 7:20p'),
 ('23',0,'Cumbre CU 7:18a,Trinidad CU 9:40a,Casilda CU 10:00a'),
 ('68',0,'Zaza Del Medio CU 10:14p,Sancti Spiritus CU 10:44p'),
 (None,0,'Zaza Del Medio CU 5:40p,Sancti Spiritus CU 6:09p,Tunas DeZaza CU 7:20p'),
 ('64',0,'Zaza Del Medio CU 3:45p,Sancti Spiritus CU 4:14p,Tunas DeZaza CU 5:35p'),
 (None,0,'Zaza Del Medio CU 12:35p,Sancti Spiritus CU 1:05p,Tunas DeZaza CU 2:20p'),
 ('62',0,'Zaza Del Medio CU 10:31a,Sancti Spiritus CU 11:00a,Tunas DeZaza CU 12:10p'),
 (None,0,'Zaza Del Medio CU 8:16a,Sancti Spiritus CU 8:45a,Tunas DeZaza CU 9:55a'),
 ('49',0,'Jucaro CU 7:20p,Ciego De Avila CU 8:47p,Moron CU 9:40p'),
 (None,0,'Jucaro CU 5:00p,Ciego De Avila CU 5:45p,Moron CU 6:40p'),
 ('37',0,'Jucaro CU 12:50p,Ciego De Avila CU 1:40p,Moron CU 2:40p'),
 ('84',0,'Camaguey CU 4:05p,Vertientes CU 5:10p,Litoral Santa Cruz CU 7:20p'),
 ('162',0,'Camaguey CU 9:15p,Vertientes CU 10:10p'),
 ('80',0,'Camaguey CU 8:00a,Vertientes CU 8:54a,Litoral Santa Cruz CU 11:00a'),
 ('166',0,'Camaguey CU 5:10p,Vertientes CU 6:03p,Litoral Santa Cruz CU 8:00p'),
 ('128',0,'Camaguey CU 12:20p,Vertientes CU 1:12p'),
 (None,0,'Camaguey CU 12:35p,Vertientes CU 1:35p,Litoral Santa Cruz CU 3:45p'),
 ('159',0,'Camaguey CU 3:10p,Minas CU 4:05p,Lugareno CU 4:29p,Nuevitas CU 5:05p,Pastelillo CU 5:15p'),
 ('97',0,'Camaguey CU 9:50p,Minas CU 10:46p,Lugareno CU 11:06p,Nuevitas CU 11:45p,Pastelillo CU 11:55p'),
 ('87',0,'Camaguey CU 6:25a,Minas CU 7:20a,Lugareno CU 7:40a,Nuevitas CU 8:17a,Pastelillo CU 8:27a'),
 ('85',0,'Camaguey CU 5:18p,Minas CU 6:14p,Lugareno CU 6:34p,Nuevitas CU 7:15p,Pastelillo CU 7:25p'),
 ('109',0,'Camaguey CU 9:50a,Minas CU 10:47a,Lugareno CU 11:07a,Nuevitas CU 11:46a,Pastelillo CU 11:55a'),
 ('89',0,'Camaguey CU 12:40p,Minas CU 1:34p,Lugareno CU 1:54p,Nuevitas CU 2:35p,Pastelillo CU 2:45p'),
 ('107',0,'Camaguey CU 3:20p,Marti CU 4:47p,Marti CU 4:55p,Las Tunas CU 6:30p,Cacocum CU 8:06p,Cacocum CU 8:45p,Alto Cedro CU 9:45p,Alto Cedro CU 9:48p,Miranda CU 10:23p,San Luis CU 11:07p,Cristo CU 11:35p,Santiago de Cuba CU 12:05a'),
 ('5',0,'Camaguey CU 5:45a,Marti CU 7:04a,Marti CU 7:10a,Las Tunas CU 8:38a,Cacocum CU 10:37a,Cacocum CU 10:47a,Alto Cedro CU 11:45a,Alto Cedro CU 12:10p,Miranda CU 12:50p,San Luis CU 1:40p,Cristo CU 2:05p,Santiago de Cuba CU 2:35p'),
 (None,0,'Camaguey CU 4:00a,Marti CU 5:13a,Marti CU 5:18a,Jobabo CU 6:23a,Bayamo CU 8:45a'),
 (None,0,'Camaguey CU 5:00p,Marti CU 6:25p,Marti CU 6:33p,Jobabo CU 7:40p,Bayamo CU 9:45p'),
 ('15',0,'Marti CU 1:35p,Jobabo CU 2:34p,Bayamo CU 4:50p'),
 ('106',0,'Bayamo CU 2:55p,Manzanillo CU 4:15p'),
 ('26',0,'Bayamo CU 12:45p,Manzanillo CU 2:05p'),
 ('90',0,'Bayamo CU 9:15a,Manzanillo CU 10:30a'),
 ('16',0,'Bayamo CU 10:00p,Manzanillo CU 11:15p'),
 ('92',0,'Bayamo CU 5:40a,Manzanillo CU 6:55a'),
 ('96',0,'Bayamo CU 5:20p,Manzanillo CU 6:35p'),
 (None,0,'Bayamo CU 6:40p,Palma Soriano CU 8:34p,San Luis CU 9:06p'),
 (None,0,'Bayamo CU 12:40p,Palma Soriano CU 2:42p,San Luis CU 3:17p'),
 (None,0,'Bayamo CU 9:10a,Palma Soriano CU 11:07a,San Luis CU 11:40a'),
 (None,0,'Bayamo CU 7:15a,Palma Soriano CU 9:19a,San Luis CU 9:52a'),
 (None,0,'Bayamo CU 5:06p,Palma Soriano CU 6:52p,San Luis CU 7:30p'),
 ('117',0,'Las Tunas CU 5:10a,Cacocum CU 6:50a,Holguin CU 7:25a'),
 ('78-11',0,'Holguin CU 6:15a,Cacocum CU 6:58a,Alto Cedro CU 7:58a,Alto Cedro CU 8:11a,Miranda CU 8:44a,San Luis CU 9:27a,Cristo CU 9:51a,Santiago de Cuba CU 10:20a'),
 ('17',0,'San Luis CU 10:00a,Cristo CU 10:25a,Santiago de Cuba CU 10:54a'),
 ('29',0,'Palma Soriano CU 5:13a,San Luis CU 5:45a,San Luis CU 5:48a,Cristo CU 6:25a,Santiago de Cuba CU 6:55a'),
 (None,0,'Cacocum CU 8:06p,Holguin CU 8:45p'),
 (None,0,'Cacocum CU 10:37a,Holguin CU 11:25a'),
 (None,0,'Cacocum CU 4:02p,Holguin CU 4:45p'),
 (None,0,'Holguin CU 8:15p,Cacocum CU 8:45p'),
 (None,0,'Holguin CU 10:10a,Cacocum CU 10:47a'),
 (None,0,'Holguin CU 3:25p,Cacocum CU 4:10p'),
 (None,0,'Alto Cedro CU 11:45a,Antilla CU 1:30p'),
 (None,0,'Alto Cedro CU 7:58a,Antilla CU 9:30a'),
 (None,0,'Alto Cedro CU 5:01p,Antilla CU 6:42p'),
 (None,0,'Antilla CU 10:15a,Alto Cedro CU 12:10p'),
 (None,0,'Antilla CU 6:40a,Alto Cedro CU 8:11a'),
 (None,0,'Antilla CU 3:35p,Alto Cedro CU 5:10p'),
 (None,0,'San Luis CU 1:40p,Guantanamo CU 7:00p'),
 (None,0,'San Luis CU 10:00a,Guantanamo CU 1:30p'),
 (None,0,'San Luis CU 5:48a,Guantanamo CU 9:15a'),
 (None,0,'San Luis CU 9:27a,Guantanamo CU 1:30p'),
 (None,0,'San Luis CU 6:25p,Guantanamo CU 9:55p'),
 ('2',1,'Santiago de Cuba CU 11:00a,Cristo CU 11:27a,San Luis CU 11:59a,Miranda CU 12:35p,Alto Cedro CU 1:07p,Alto Cedro CU 1:17p,Cacocum CU 2:06p,Cacocum CU 2:16p,Las Tunas CU 3:46p,Marti CU 4:52p,Marti CU 4:54p,Camaguey CU 6:05p,Camaguey CU 6:25p,Florida CU 7:06p,Piedrecitas CU 7:24p,Baragua CU 8:05p,Ciego De Avila CU 8:23p,Ciego De Avila CU 8:30p,Majagua CU 8:58p,Jatibonico CU 9:20p,Zaza Del Medio CU 9:54p,Zaza Del Medio CU 10:04p,Guayos CU 10:21p,Cabaiguan CU 10:29p,Cumbre CU 11:05p,Cumbre CU 11:08p,Santa Clara CU 11:50p,Santa Clara CU 12:10a,Havana CU 8:00a'),
 ('4',1,'Camaguey CU 6:00a,Florida CU 6:58a,Piedrecitas CU 7:18a,Baragua CU 8:05a,Ciego De Avila CU 8:25a,Ciego De Avila CU 8:35a,Majagua CU 9:13a,Jatibonico CU 9:38a,Zaza Del Medio CU 10:15a,Zaza Del Medio CU 10:21a,Guayos CU 10:39a,Cabaiguan CU 10:47a,Cumbre CU 11:27a,Cumbre CU 11:31a,Santa Clara CU 12:15p,Santa Clara CU 12:40p,Havana CU 7:50p'),
 ('20',1,'Camaguey CU 10:58a,Florida CU 11:56a,Piedrecitas CU 12:19p,Baragua CU 1:11p,Ciego De Avila CU 1:32p,Ciego De Avila CU 1:42p,Majagua CU 2:18p,Jatibonico CU 2:46p,Zaza Del Medio CU 3:25p,Zaza Del Medio CU 3:35p,Guayos CU 3:52p,Cabaiguan CU 4:00p,Cumbre CU 4:41p,Cumbre CU 4:46p,Santa Clara CU 5:33p'),
 (None,1,'Camaguey CU 3:00p,Florida CU 3:57p,Piedrecitas CU 4:17p,Baragua CU 5:04p,Ciego De Avila CU 5:25p'),
 ('18',1,'Casilda CU 6:50a,Trinidad CU 7:08a,Cumbre CU 9:30a,Cumbre CU 9:38a,Santa Clara CU 10:25a'),
 ('116',1,'Trinidad CU 8:20p,Cumbre CU 10:45p'),
 ('22',1,'Casilda CU 1:05p,Trinidad CU 1:25p,Cumbre CU 4:00p'),
 (None,1,'Tunas DeZaza CU 8:00p,Sancti Spiritus CU 9:10p,Zaza Del Medio CU 9:40p'),
 ('61',1,'Tunas DeZaza CU 6:15a,Sancti Spiritus CU 7:25a,Zaza Del Medio CU 7:53a'),
 (None,1,'Sancti Spiritus CU 9:35a,Zaza Del Medio CU 10:05a'),
 ('65',1,'Tunas DeZaza CU 10:25a,Sancti Spiritus CU 11:38a,Zaza Del Medio CU 12:08p'),
 (None,1,'Sancti Spiritus CU 2:45p,Zaza Del Medio CU 3:15p'),
 ('67',1,'Tunas DeZaza CU 3:25p,Sancti Spiritus CU 4:40p,Zaza Del Medio CU 5:10p'),
 ('36',1,'Moron CU 6:50p,Ciego De Avila CU 7:45p'),
 ('42',1,'Moron CU 4:15a,Ciego De Avila CU 5:45a,Jucaro CU 6:25a'),
 ('40',1,'Moron CU 1:10p,Ciego De Avila CU 2:16p,Jucaro CU 2:56p'),
 ('81',1,'Litoral Santa Cruz CU 1:45p,Vertientes CU 3:54p,Camaguey CU 4:50p'),
 ('129',1,'Vertientes CU 1:55p,Camaguey CU 2:50p'),
 ('163',1,'Vertientes CU 6:20a,Camaguey CU 7:15a'),
 ('165',1,'Litoral Santa Cruz CU 8:25a,Vertientes CU 10:32a,Camaguey CU 11:25a'),
 ('83',1,'Litoral Santa Cruz CU 6:10a,Vertientes CU 8:14a,Camaguey CU 9:10a'),
 (None,1,'Litoral Santa Cruz CU 6:00p,Vertientes CU 8:09p,Camaguey CU 9:10p'),
 ('88',1,'Pastelillo CU 3:35p,Nuevitas CU 3:52p,Lugareno CU 4:31p,Minas CU 4:55p,Camaguey CU 5:48p'),
 ('160',1,'Pastelillo CU 5:45p,Nuevitas CU 5:58p,Lugareno CU 6:38p,Minas CU 7:00p,Camaguey CU 7:55p'),
 ('110',1,'Pastelillo CU 12:45p,Nuevitas CU 1:00p,Lugareno CU 1:34p,Minas CU 2:02p,Camaguey CU 2:53p'),
 ('82',1,'Pastelillo CU 5:25a,Nuevitas CU 5:40a,Lugareno CU 6:14a,Minas CU 6:36a,Camaguey CU 7:25a'),
 ('86',1,'Pastelillo CU 8:52a,Nuevitas CU 9:07a,Lugareno CU 9:40a,Minas CU 10:00a,Camaguey CU 10:50a'),
 ('98',1,'Pastelillo CU 8:15p,Nuevitas CU 8:32p,Lugareno CU 9:07p,Minas CU 9:30p,Camaguey CU 10:20p'),
 ('6',1,'Santiago de Cuba CU 5:45a,Cristo CU 6:17a,San Luis CU 6:48a,Miranda CU 7:31a,Alto Cedro CU 8:05a,Alto Cedro CU 8:17a,Cacocum CU 9:16a,Cacocum CU 9:26a,Las Tunas CU 11:35a,Marti CU 12:56p,Marti CU 1:14p,Camaguey CU 2:30p'),
 ('108',1,'Santiago de Cuba CU 4:50p,Cristo CU 5:19p,San Luis CU 5:46p,Miranda CU 6:29p,Alto Cedro CU 7:02p,Alto Cedro CU 7:12p,Cacocum CU 8:15p,Holguin CU 9:10p'),
 (None,1,'Holguin CU 5:25p,Cacocum CU 5:58p,Las Tunas CU 7:33p,Marti CU 8:56p,Marti CU 8:59p,Camaguey CU 10:20p'),
 ('118',1,'Holguin CU 7:40p,Cacocum CU 8:20p,Las Tunas CU 9:55p'),
 ('27',1,'Santiago de Cuba CU 2:40p,Cristo CU 3:13p,San Luis CU 3:47p,Miranda CU 4:31p,Alto Cedro CU 5:07p,Alto Cedro CU 5:18p,Cacocum CU 6:20p,Holguin CU 6:55p'),
 (None,1,'Santiago de Cuba CU 8:25a,Cristo CU 8:54a,San Luis CU 9:24a'),
 (None,1,'Santiago de Cuba CU 5:10a,Cristo CU 5:42a,San Luis CU 6:11a,San Luis CU 6:11a,Palma Soriano CU 6:50a,Bayamo CU 8:50a'),
 (None,1,'San Luis CU 12:15p,Palma Soriano CU 12:50p,Bayamo CU 2:40p'),
 (None,1,'San Luis CU 2:33a,Palma Soriano CU 3:10a,Bayamo CU 5:05a'),
 (None,1,'San Luis CU 9:24a,Palma Soriano CU 10:07a,Bayamo CU 12:10p'),
 (None,1,'San Luis CU 6:57p,Palma Soriano CU 7:34p,Bayamo CU 9:32p'),
 (None,1,'San Luis CU 11:30p,Palma Soriano CU 12:03a'),
 ('105',1,'Manzanillo CU 3:00p,Bayamo CU 4:25p'),
 ('91',1,'Manzanillo CU 10:45a,Bayamo CU 12:01p'),
 ('93',1,'Manzanillo CU 7:45a,Bayamo CU 9:00a'),
 ('17',1,'Manzanillo CU 5:50a,Bayamo CU 7:09a'),
 (None,1,'Manzanillo CU 7:15p,Bayamo CU 8:30p'),
 ('27',1,'Manzanillo CU 4:50p,Bayamo CU 6:15p'),
 (None,1,'Bayamo CU 12:35p,Jobabo CU 3:05p,Marti CU 4:10p,Marti CU 4:15p,Camaguey CU 5:30p'),
 ('14',1,'Bayamo CU 9:30a,Jobabo CU 11:46a,Marti CU 12:45p'),
 (None,1,'Bayamo CU 4:50a,Jobabo CU 7:05a,Marti CU 8:03a,Marti CU 8:08a,Camaguey CU 9:25a'),
 (None,1,'Holguin CU 1:30p,Cacocum CU 2:16p'),
 (None,1,'Holguin CU 8:40a,Cacocum CU 9:26a'),
 (None,1,'Cacocum CU 2:06p,Holguin CU 2:50p'),
 (None,1,'Cacocum CU 9:16a,Holguin CU 9:50a'),
 (None,1,'Antilla CU 11:40a,Alto Cedro CU 1:17p'),
 (None,1,'Antilla CU 6:40a,Alto Cedro CU 8:17a'),
 (None,1,'Antilla CU 5:45p,Alto Cedro CU 7:12p'),
 (None,1,'Alto Cedro CU 1:07p,Antilla CU 2:47p'),
 (None,1,'Alto Cedro CU 8:05a,Antilla CU 9:30a'),
 (None,1,'Alto Cedro CU 7:02p,Antilla CU 8:25p'),
 (None,1,'Guantanamo CU 8:15a,San Luis CU 11:59a'),
 (None,1,'Guantanamo CU 2:30p,San Luis CU 5:46p'),
 (None,1,'Guantanamo CU 6:10a,San Luis CU 9:24a'),
 (None,1,'Guantanamo CU 12:00p,San Luis CU 3:47p')])]
INSTEAD={'rail_0081_0'}      # tables that ADD has in full
PAGES={'bus_0754':dixie(),'bus_0617':T,'rail_0184':R184,'rail_0185':R185,'rail_0234':R234,'rail_0408':R408,**by_hand_rows.ROWS}; ADD={**by_hand_rows.ADD,'rail_0081':CUBA,'bus_0469':by_hand_rows.ADD.get('bus_0469',[])+FALLS,'rail_0382':by_hand_rows.ADD.get('rail_0382',[])+CARMEL,'rail_0553':by_hand_rows.ADD.get('rail_0553',[])+FLAGLER}
if __name__=='__main__':
    for t in T: print(t['table'],len(t['trips']),[[f"{s[0]['stop']} {s[0]['time']}-{s[-1]['stop']} {s[-1]['time']}" for s in x['segments']] for x in t['trips']][-2:])

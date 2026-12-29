"""Tables whose frame the assembler cannot make out: a note printed sideways between the trains, one train to a line, no rules.
Only the frame is given here - where the table stands, its stations, its heading. Every time, a.m./p.m. and day mark still comes from the scan.

down(...)    a train to a column. names: [(y,'Station')] or None to take the station names printed between x0 and x1 of `sx`.

             skip: left edges of columns the notes have spoilt; those are copied by eye in by_hand_rows.py
across(...)  a train to a line.   names: [(x,'Station')], x = middle of that column
box = x0,y0,x1,y1 in the page's own units (as in work/raw)."""
BOX={}
def down(page,sx,box,names=None,skip=(),**meta): BOX.setdefault(page,[]).append(dict(way='down',sx=sx,box=box,names=names,skip=skip,meta=meta))
def across(page,box,names,**meta): BOX.setdefault(page,[]).append(dict(way='across',box=box,names=names,meta=meta))

# Pennsylvania R. R.: notes such as "The Silver Meteor. Reserved seats" run down between the trains
for i,(y0,y1) in enumerate([(299,734),(735,1168)]):
    down('rail_0298',(134,544),(134,y0,1784 if i==0 else 1183,y1),skip=(585,650,729,816,878,956,1018,1097,1329,1407,1485,1688) if i==0 else (544,),table='20',title='RICHMOND, WASHINGTON, BALTIMORE, WILMINGTON, PHILADELPHIA AND NEW YORK',effective='1948-04-01',timezone='Eastern Standard')

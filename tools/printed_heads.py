"""printed_heads.py : headings read by eye, for tables whose heading the reader got wrong or that go on from the page before. Used by finalize.py."""
# table id -> what is printed; days = [(from column, to column, days)] where one line heads several columns;
# names = {how the reading begins: the station, or None to leave the line out}
HEAD={
 'bus_0053_s_0':dict(table='31A',title='DETROIT-MEMPHIS',effective='1948-03-15',timezone=None),
 'bus_0071_s_0':dict(table='62',title='BOSTON-PORTLAND-BANGOR-CALAIS-SAINT JOHN',operator='NEW ENGLAND GREYHOUND LINES, INC'),
 'bus_0099_s_0':dict(table='111',title='DETROIT-MICHIGAN CITY-CHICAGO',operator='CENTRAL GREYHOUND LINES',timezone=None,names={'92nd':None,'Stony':None,'Grey':None,'Union Bus':'Chicago, Ill.','Junetion':None,'Porter City':'Porter, Ind.','Indiana Police':None,'Michigan':'Michigan City, Ind.','Gary':'Gary, Ind.'}),
 'bus_0116_s_0':dict(title='PORT HURON-SARNIA-WALLACEBURG-CHATHAM'),
 'bus_0141_s_0':dict(table='176',title='NEW YORK-ST. LOUIS',operator='CAPITOL GREYHOUND LINES',effective='1948-06-15',timezone=None),
 'bus_0181_s_0':dict(title='ELIZABETHTOWN-FORT KNOX-LOUISVILLE'),'bus_0181_s_1':dict(title='LOUISVILLE-FORT KNOX-ELIZABETHTOWN'),
 'bus_0185_s_0':dict(title='LOUISVILLE-BARDSTOWN-COLUMBIA-BURKESVILLE',operator='SOUTHEASTERN GREYHOUND LINES'),
 'bus_0186_s_0':dict(title='HOPKINSVILLE-CAMP CAMPBELL-CLARKSVILLE'),'bus_0186_s_1':dict(title='CLARKSVILLE-CAMP CAMPBELL-HOPKINSVILLE'),
 'bus_0191_s_0':dict(table='305A',operator='PACIFIC GREYHOUND LINES'),'bus_0215_s_0':dict(operator='PACIFIC GREYHOUND LINES'),'bus_0231_s_1':dict(title='DULUTH-GRAND MARAIS-PORT ARTHUR'),
 'bus_0279_s_1':dict(title='ST. PETERSBURG-TAMPA-PLANT CITY-LAKELAND VIA GANDY BRIDGE'),'bus_0285_s_0':dict(table='616',operator='OHIO GREYHOUND LINES, INC',days=[(0,992,'except_sunday_holidays'),(992,2000,'sundays_holidays')]),
 'bus_0433_s_0':dict(table='2014',title='UNIONTOWN-MORGANTOWN-FAIRMONT-CLARKSBURG',operator='BLUE RIDGE LINES'),
 'bus_0524_s_1':dict(title='ROCKWOOD-HARRIMAN-OLIVER SPRINGS-OAK RIDGE-CLINTON-KNOXVILLE'),
 'bus_0586_s_0':dict(table='3775',operator='MISSOURI TRANSIT LINES'),
 'bus_0718_s_0':dict(operator='CAROLINA TRAILWAYS'),'bus_0718_s2_0':dict(title='FAYETTEVILLE-GREENVILLE-WASHINGTON',operator='CAROLINA TRAILWAYS'),
 'bus_0719_s_0':dict(title='GOLDSBORO-KINSTON-GREENVILLE-WASHINGTON',operator='CAROLINA TRAILWAYS'),'bus_0722_s_0':dict(operator='CAROLINA TRAILWAYS'),
 'bus_0723_s_0':dict(title='NORFOLK-RALEIGH-SALISBURY-ASHEVILLE',operator='CAROLINA TRAILWAYS'),'bus_0723_s2_0':dict(title='CAMP LEJEUNE-RALEIGH-CHARLESTON-CINCINNATI-CHICAGO-CLEVELAND-DETROIT',operator='CAROLINA TRAILWAYS'),
 'bus_0858_s_0':dict(operator='SMOKY MOUNTAIN TRAILWAYS'),'bus_0890_s_0':dict(title='NEW YORK-WASHINGTON-RICHMOND-FAYETTEVILLE',operator='VIRGINIA TRAILWAYS'),'bus_0890_s_1':dict(title='NEW YORK-WASHINGTON-CHARLOTTE',operator='VIRGINIA TRAILWAYS'),
}

"""A table that goes on along one line after another: from Texarkana to Shreveport, to Dallas, Fort Worth, El Paso and Los Angeles, to Houston and Galveston, all in one column, one below the other. Each time the next line begins the miles printed beside the
towns go back. They also say where it leaves: Houston, 815.8, cannot be 73 miles from Fort Worth, 742.4, for these are 237 miles apart on the map, but it can be 322 from Texarkana. No train goes from the end of one line to the beginning of the next."""
WAY=1.02; SLACK=6      # a railroad is never shorter than the map has it, but for the rounding, and the town's middle that is not its station
def tree(calls,where,miles):
    """calls: all calls of a table that have a line and its miles ('mi': [which count, miles]); where(call) -> its place on the map or None. -> {line: the line above it that it is reached from, None for the first}, of the lines that fit, or None where the table has one line only"""
    rows={}
    for c in calls:
        if c.get('mi') and c.get('line') is not None and c['line'] not in rows and (p:=where(c)): rows[c['line']]=(*c['mi'],p)
    up={}; last=None; forks=0; order=sorted(rows)
    fits=lambda a,b:rows[a][0]!=rows[b][0] or miles(rows[a][2],rows[b][2])<=WAY*abs(rows[b][1]-rows[a][1])+SLACK      # two counts cannot be compared
    for i,l in enumerate(order):
        a=last
        while a is not None and not(fits(a,l) and (rows[a][0]!=rows[l][0] or rows[a][1]<=rows[l][1]+.5)): a=up[a]
        if last is not None and a is None: del rows[l]; continue      # fits nowhere: the town or its miles are misread
        if a!=last:      # one line that is out of its place is no branch, where the next one goes on from the line before it
            n=next((m for m in order[i+1:] if m in rows),None)
            if n is not None and rows[l][0]==rows[last][0]==rows[n][0] and rows[last][1]<=rows[n][1] and fits(last,n) and not fits(l,n): del rows[l]; continue
            forks+=1
        up[l]=a; last=l
    return (up,{l:rows[l][2] for l in up}) if forks else None
at_mi=lambda c:c['mi'][1]
def cut(x,T,miles,st,mins,seen=None):
    """The column of a train, cut where it goes from the end of one line to another; each piece begins (or ends, read upwards) with the town where its line leaves the rest, if the train calls there. Changes x['segments'], x['cut'] and sets x['forks']: the pieces that no longer join what stands beside them"""
    up,at=T
    def line_up(l):
        o=[]
        while (l:=up.get(l)) is not None: o.append(l)
        return o
    def fits(j,q):
        gap=((mins(q)-mins(j)) if down else (mins(j)-mins(q)))%1440; far=miles(at[j['line']],at[q['line']]); return 0<gap<=1200 and far>3 and 12<=60*far/gap<=75
    flat=[(i,c) for i,s in enumerate(x['segments']) for c in s]; known=[(i,c) for i,c in flat if c.get('time') and c.get('line') in up]; down=x['direction']!='up'; bad={}; byline={c['line']:c for _,c in known}
    for (i,a),(j,b) in zip(known,known[1:]):
        p,q=(a,b) if down else (b,a)      # p is printed above q
        if p['line']>=q['line'] or p['line'] in line_up(q['line']): continue
        anc=line_up(q['line']); j_=next((l for l in anc if l<p['line']),None)
        if j_ is None or miles(at[j_],at[p['line']])+miles(at[p['line']],at[q['line']])<1.3*miles(at[j_],at[q['line']])+10: continue      # it lies on the way
        gap=(mins(b)-mins(a))%1440; off=abs(at_mi(b)-at_mi(a)); far=miles(at[p['line']],at[q['line']])
        if gap>720 or b['mi'][0]==a['mi'][0] and (b['mi'][1]>=a['mi'][1])==down and (24<=60*off/max(gap,1)<=80 or gap<=30 or far-off<25): continue      # the clock goes back: that is cut anyway; the clock goes with the miles: only the map has the town elsewhere
        j=next((byline[l] for l in anc if l in byline),None)      # and only where the train is known to have been at the town where that line leaves: a branch may be printed from its end to the junction, Columbia 4:00, Centralia 4:45
        if j is None or not fits(j,q): continue
        if far<40 and ((mins(q)-mins(j)) if down else (mins(j)-mins(q)))%1440>120: continue      # close together, and the junction hours away: a town is misread
        bad[id(b)]=(b,q,j,a)
    if not bad: return
    out=[]; cut_=set(); forks=set()
    for i,s in enumerate(x['segments']):
        if i in x['cut']: cut_.add(len(out))
        g=[]
        for c in s:
            if id(c) in bad:
                b,q,j,a=bad[id(c)]
                if g: out.append(g)
                g=[dict(j)] if down else []
                cut_.add(len(out)); forks.add(len(out)); st['another line in the same column']+=1
                if seen is not None: seen.append((x.get('number'),a['stop'],a['time'],b['stop'],b['time'],j['stop'],j['time']))
            g.append(c)
        if g: out.append(g)
    if not down:      # read upwards: Galveston 9:40, Houston 11:45 | El Paso 9:00, Fort Worth 3:15, Dallas | Texarkana 8:43: each line comes in where it leaves the one above
        for k in sorted(forks):
            g=out[k-1] if k else None
            if not g or not(l:=[c for c in g if c.get('line') in up and c.get('time')]): continue
            e=l[-1]; j=next((byline[z] for z in line_up(e['line']) if z in byline and byline[z] is not e),None)
            if j is None or any(c is j for c in g): continue
            if fits(j,e): g.append(dict(j))
    x['segments']=out; x['cut']=cut_; x['forks']=forks

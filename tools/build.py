"""transcripts/*.txt -> data/tables/*.json + data/index.json. Printed values are never altered; oddities go in `warnings`."""
import json,re,pathlib
R=pathlib.Path(__file__).resolve().parent.parent
BOOKS={'rail':('train','Official Guide of the Railways','1948-04','USA - Official Guide to the Railways - 1948 April.pdf'),
       'bus':('bus','Official Motor Coach Guide','1948-07','USA - Official Motor Coach Guide - 1948 July.pdf')}
A=['mon','tue','wed','thu','fri','sat','sun']
ex=lambda *d:[x for x in A if x not in d]
DAYS={'*':A,'Dly':A,'†':ex('sun'),'ExS':ex('sun'),'‡':ex('sat'),'¶':ex('mon'),'§':['sun'],'h':['sat'],'♮':['mon'],'□':ex('sat','sun')}
STOP={'f':'flag','e':'discharge_only'}
CELL=re.compile(r'^([*†‡¶§h♮fe]*)(\d{3,4})?(p?)$')
def cell(c):
    m=CELL.match(c)
    if not m: raise ValueError(f'bad cell {c!r}')
    marks,t,p=m.groups(); mins=None
    if t:
        h,mi=int(t[:-2]),int(t[-2:])
        if not(1<=h<=12 and mi<60): raise ValueError(f'bad time {c!r}')
        mins=h%12*60+mi+(720 if p else 0)
    elif not marks: raise ValueError(f'bad cell {c!r}')
    return marks,mins
def build(path):
    head={'notes':[]}; blocks=[]; warn=[]
    for ln,l in enumerate(path.read_text(encoding='utf8').splitlines(),1):
        if not l.strip() or l.startswith('#'): continue
        if l.startswith('== '): blocks.append({'dir':l[3:].strip(),'sections':[]}); continue
        if l.startswith('-- '):
            p=[x.strip() for x in l[3:].split('|')]
            blocks[-1]['sections'].append({'kind':p[0],'name':p[1] if len(p)>1 else None,'operator':p[2] if len(p)>2 else None,'rows':[]}); continue
        if '|' in l:
            role,name,miles,cells=[x.strip() for x in l.split('|')]; cells=cells.split(); n=len(blocks[-1]['trains'])
            if len(cells)!=n: raise ValueError(f'{path.name}:{ln}: {len(cells)} cells, expected {n}')
            blocks[-1]['sections'][-1]['rows'].append((role,name,float(miles) if miles else None,cells)); continue
        k,v=[x.strip() for x in l.split(':',1)]; tgt=blocks[-1] if blocks else head
        if k=='note': head['notes'].append(v)
        else: tgt[k]=v.split() if k in('trains','days') else v
    mode,guide,issue,pdf=BOOKS[head['book']]; trips=[]
    for b in blocks:
        for i,num in enumerate(b['trains']):
            trip={'number':num,'title':b.get('title',head['title']),'days':None,'days_printed':None,'calls':[],'connections':[]}
            if 'days' in b: trip['days_printed']=b['days'][i]; trip['days']=DAYS[b['days'][i]]
            for s in b['sections']:
                rows=s['rows'][::-1] if b['dir']=='up' else s['rows']; calls=[]; prev=None; day=0; sd=None
                for role,name,miles,cells in rows:
                    if cells[i]=='-': continue
                    marks,m=cell(cells[i]); c={'stop':name,'printed':cells[i]}
                    if role: c['type']={'lv':'depart','ar':'arrive'}[role]
                    if miles is not None: c['miles']=miles
                    for k in marks:
                        if k in STOP: c['stop_type']=STOP[k]
                        elif sd is None: sd=k
                    c['time']=None
                    if m is not None:
                        if prev is not None and m<prev:
                            if prev-m>180: day+=1
                            else: warn.append(f"{num}: {name} {cells[i]} is earlier than the previous stop; kept as printed")
                        c['time']=f'{m//60:02}:{m%60:02}'; prev=m
                        if day: c['day_offset']=day
                    calls.append(c)
                if not calls: continue
                if s['kind']=='main':
                    trip['calls']=calls
                    if sd: trip['days_printed']=sd; trip['days']=DAYS[sd]
                else: trip['connections'].append({'name':s['name'],'operator':s['operator'],'days_printed':sd,'days':DAYS.get(sd),'calls':calls})
            if '□' == trip['days_printed']: trip['except_holidays']=True
            trips.append(trip)
    return {'id':path.stem,'mode':mode,'operator':head['operator'],'operator_detail':head.get('operator_detail'),'table':head['table'],'title':head['title'],
      'effective':head['effective'],'timezone':head['timezone'],'timezone_basis':head['timezone_basis'],
      'source':{'guide':guide,'issue':issue,'file':pdf,'pdf_page':int(head['pdf_page']),'printed_page':head['printed_page']},'notes':head['notes'],'warnings':warn,'trips':trips}
if __name__=='__main__':
    out=R/'data/tables'; out.mkdir(parents=True,exist_ok=True); idx=[]; stops={}
    for p in sorted((R/'transcripts').glob('*.txt')):
        t=build(p); (out/f'{p.stem}.json').write_text(json.dumps(t,ensure_ascii=False,indent=1),encoding='utf8')
        idx.append({k:t[k] for k in('id','mode','operator','table','title','effective')})
        for tr in t['trips']:
            for c in tr['calls']: stops.setdefault(c['stop'],set()).add(t['id'])
        print(p.stem,len(t['trips']),'trips',sum(len(x['calls']) for x in t['trips']),'calls',*['\n  ! '+w for w in t['warnings']])
    (R/'data/index.json').write_text(json.dumps({'tables':idx,'stops':{k:sorted(v) for k,v in sorted(stops.items())}},ensure_ascii=False,indent=1),encoding='utf8')

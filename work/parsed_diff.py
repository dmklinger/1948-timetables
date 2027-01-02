# what a change of the parser did, page by page: work/parsed_diff.py [pages shown]   (work/parsed_was against data/parsed)
import json,os,sys
n=int(sys.argv[1]) if len(sys.argv)>1 else 12; shown=0; l=[]
def line(x): return f"{x.get('number')} {x.get('mode') or ''} {x.get('days')} {'branch ' if x.get('branch') is not None else ''}{'meets ' if x.get('meets') is not None else ''}{'change ' if x.get('change') else ''}"+' | '.join(', '.join(q['stop'][:14]+' '+q['time'] for q in (s if len(s)<5 else [*s[:3],s[-1]])) for s in x['segments'])
for f in sorted(os.listdir('data/parsed')):
    a,b=(open(f'{d}/{f}',encoding='utf-8').read() for d in('work/parsed_was','data/parsed'))
    if a==b: continue
    l.append(f); 
    if len(l)>n: continue
    a,b=([line(x) for t in json.loads(z)['tables'] for x in t['trips']] for z in(a,b))
    print('##',f); [print('  -',x[:260]) for x in a if x not in b][:0]; [print('  -',x[:260]) for x in [x for x in a if x not in b][:3]]; [print('  +',x[:260]) for x in [x for x in b if x not in a][:5]]
print(len(l),'pages')

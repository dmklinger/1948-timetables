# what a change of tools/parse.py did to one page: python work/page_diff.py rail_0696 [words that must appear]
import json,sys
S=lambda x:x.get('no','')and str(x.get('no',''))+': '
def s(x):
    return str(x.get('number') or x.get('train') or x.get('no') or '')+' '+' | '.join(' '.join(c['stop'][:12]+' '+str(c['time']) for c in (g if len(g)<4 else [g[0],g[1],g[-1]])) for g in x['segments'])
a,c=(json.load(open('D:/timetables/'+d+'/'+sys.argv[1]+'.json',encoding='utf8')) for d in('data/parsed','work/parsed_was'))
for t,u in zip(a['tables'],c['tables']):
    if t['trips']==u['trips']: continue
    now=[s(x) for x in t['trips']]; old=[s(x) for x in u['trips']]
    print('##',t['id'],t['table'])
    for x in old:
        if x not in now and all(w in x for w in sys.argv[2:]): print('  -',x[:230])
    for x in now:
        if x not in old and all(w in x for w in sys.argv[2:]): print('  +',x[:230])

# pages whose tables differ between data/parsed and a copy: python work/all_diff.py work/parsed_a [how many to show]
import json,glob,sys,os
def s(x): return str(x.get('number') or '')+' '+' | '.join(' '.join(c['stop'][:12]+' '+str(c['time']) for c in (g if len(g)<4 else [g[0],g[1],g[-1]])) for g in x['segments'])
n=0; k=int(sys.argv[2]) if len(sys.argv)>2 else 15
for f in sorted(glob.glob('D:/timetables/data/parsed/*.json')):
    a=json.load(open(f,encoding='utf8')); c=json.load(open('D:/timetables/'+sys.argv[1]+'/'+os.path.basename(f),encoding='utf8'))
    for t,u in zip(a['tables'],c['tables']):
        if t['trips']==u['trips']: continue
        n+=1
        if n<=k:
            A=[s(x) for x in t['trips']]; B=[s(x) for x in u['trips']]; print('##',t['id'],t['table'])
            for x in [x for x in B if x not in A][:5]: print('  -',x[:260])
            for x in [x for x in A if x not in B][:5]: print('  +',x[:260])
print(n,'tables differ')

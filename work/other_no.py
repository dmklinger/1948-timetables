# pieces in a column that have another number than its train: what joining them costs or gains
import json,os,re,collections
D=lambda s:set(re.findall(r'\d+',re.sub(r'@\d+','',str(s or ''))))
k=collections.Counter(); ex=collections.defaultdict(list)
for f in sorted(os.listdir('data/parsed')):
    if f[0]!='r': continue
    for ti,t in enumerate(json.load(open('data/parsed/'+f,encoding='utf-8'))['tables']):
        for x in t['trips']:
            h=x.get('branch')
            if type(h) is not int or x.get('mode') or h>=len(t['trips']): continue
            h=t['trips'][h]
            if not D(x['number']) or not D(h['number']) or D(x['number'])&D(h['number']) or h is x: continue
            a=[q for s in h['segments'] for q in s]; b=[q for s in x['segments'] for q in s]
            if not a or not b: continue
            kind='goes on' if b[0]['stop']==a[-1]['stop'] else 'comes before' if a[0]['stop']==b[-1]['stop'] else 'apart'
            k[kind,min(len(b),3)]+=1; ex[kind].append(f"{f[5:9]}/{ti} host {h['number']} {a[0]['stop'][:16]} {a[0]['time']}>{a[-1]['stop'][:16]} {a[-1]['time']} ({len(a)}) | {x['number']} {b[0]['stop'][:16]} {b[0]['time']}>{b[-1]['stop'][:16]} {b[-1]['time']} ({len(b)})")
print(k)
for q,l in ex.items(): print('##',q,len(l)); print('\n'.join(l[::max(1,len(l)//22)][:24]))

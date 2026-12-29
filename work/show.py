import json,sys
for a in sys.argv[1:]:
    p,k=a.split(':')
    for t in json.load(open(f'site-data/t/{p}.json',encoding='utf8')):
        if k in str(t['title'])+str(t['table']):
            print('\n==',p,t['table'],t['title'],t['timezone'])
            for x in t['trips']: print(' ',x['number'],x['direction'],x['confidence'],' // '.join(' '.join(c['stop'][:4]+c['time'] for c in s if c['time']) for s in x['segments']))

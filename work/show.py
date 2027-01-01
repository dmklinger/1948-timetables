"""show.py PAGE [TABLE-INDEX] - the parsed trains of a page in short: number, way, first and last stops, how many"""
import json,sys
d=json.load(open(f'data/parsed/{sys.argv[1]}.json',encoding='utf8'))
for i,t in enumerate(d['tables']):
    if len(sys.argv)>2 and i!=int(sys.argv[2]): continue
    print('##',i,t['table'],t['title'])
    for x in t['trips']:
        q=[c for s in x['segments'] for c in s]; print(' ',x['number'],x['direction'],x.get('mode') or '','meets' if 'meets' in x else '',x.get('change',''),len(q),' '.join(f"{c['stop'][:10]} {c['time']}" for c in (q[:3]+q[-3:] if len(q)>6 else q)))

# which pages parse.py now reads otherwise than in the copy work/parsed_was: python work/parsed_diff.py
import json,pathlib
A,B=pathlib.Path('D:/timetables/work/parsed_was'),pathlib.Path('D:/timetables/data/parsed')
for p in sorted(B.glob('*.json')):
    q=A/p.name
    if q.exists() and q.read_bytes()!=p.read_bytes():
        a,b=[json.loads(x.read_text(encoding='utf8')) for x in(q,p)]; print(p.stem)
        for t,u in zip(a.get('tables',[]),b.get('tables',[])):
            if t!=u:
                for n,y in(('-',t),('+',u)):
                    for x in y.get('trips',[])[:8]: print('  ',n,y.get('table'),x['number'],x.get('branch'),' | '.join(', '.join(f"{c['stop'].split(' (')[0]} {c['time']}" for c in s) for s in x['segments'])[:230])

# trains whose name differs between the parser now and PARSED (or data/parsed): PYTHONUTF8=1 python work/names_diff.py
import sys,json; sys.path.insert(0,'tools'); import parse
n=0
for f in sorted(parse.IN.glob('*.json')):
    o=parse.OUT/f.name
    if not o.exists(): continue
    g=lambda d:{(t['id'],x['column'],x['number'],x['segments'][0][0]['line'],x.get('mode')):x.get('train_name') for t in d['tables'] for x in t['trips']}
    a,b=g(json.loads(o.read_text(encoding='utf8'))),g(parse.page(f.stem)[0])
    for k in b:
        if k in a and a[k]!=b[k]: n+=1; print(k,a[k],'->',b[k])
print(n)

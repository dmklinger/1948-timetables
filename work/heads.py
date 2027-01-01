"""Headings of the lists of trains with a pattern: heads.py 'regex' [company pages from-to]"""
import json,glob,re,sys
a,b=(int(v) for v in (sys.argv[2] if len(sys.argv)>2 else '0-9999').split('-'))
for f in sorted(glob.glob('baseline/pages/rail_*.json')):
    if a<=int(f[-9:-5])<=b:
        for e in json.load(open(f,encoding='utf8'))['equipment']:
            if re.search(sys.argv[1],e.get('title') or ''): print(f[-9:-5],e['title'][:110])

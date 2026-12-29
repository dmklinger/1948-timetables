# where parse.twelve() takes 12:00 for the other one: PYTHONUTF8=1 python work/twelve.py
import sys; sys.path.insert(0,'tools'); import parse
lost=twice=0
for f in sorted(parse.IN.glob('*.json')):
    parse.TWELVE.clear(); d,l,m=parse.page(f.stem); lost+=sum(l.values()); twice+=sum(m.values())
    if parse.TWELVE: print(f.stem,dict(parse.TWELVE))
print('lost',lost,'twice',twice)

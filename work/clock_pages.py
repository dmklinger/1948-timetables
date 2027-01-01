# which pages say what clock they are in, by the parser: work/venv/Scripts/python work/clock_pages.py
import sys,json,glob,os,collections; sys.path.insert(0,'tools'); import parse
C=collections.defaultdict(list)
for p in sorted(glob.glob('baseline/pages/*.json')):
    P=json.load(open(p,encoding='utf8')); k=parse.said_of_clock(P).get('clock')
    if k: C[os.path.basename(p)[:4],k].append(os.path.basename(p)[5:9])
for k,v in C.items(): print(k,len(v),' '.join(v[:60]))

# what a change of parse.py does to all pages, without writing: PYTHONUTF8=1 python work/parse_diff.py
import sys,json,collections; sys.path.insert(0,'tools'); import parse
C=collections.Counter(); show=[]
def cut(d): return [(t['id'],x['number'],x.get('mode'),tuple((s[0]['stop'][:16]+' '+s[0]['time'],s[-1]['stop'][:16]+' '+s[-1]['time'],len(s)) for s in x['segments'])) for t in d['tables'] for x in t['trips']]
for f in sorted(parse.IN.glob('*.json')):
    d,lost,more=parse.page(f.stem); o=parse.OUT/f.name; C['lost']+=sum(lost.values()); C['twice']+=sum(more.values())
    if not o.exists(): continue
    a,b=collections.Counter(cut(json.loads(o.read_text(encoding='utf8')))),collections.Counter(cut(d)); g,n=a-b,b-a; C['gone']+=sum(g.values()); C['new']+=sum(n.values())
    if g or n: C['pages']+=1; show.append((f.stem,list(g)[:3],list(n)[:3]))
print(dict(C)); [print(s,'\n    WAS',*g,'\n    NOW',*n) for s,g,n in show[:int(sys.argv[1]) if len(sys.argv)>1 else 12]]

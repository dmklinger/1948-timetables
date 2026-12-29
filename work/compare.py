import sys; sys.path.insert(0,'D:/timetables/tools'); sys.stdout.reconfigure(encoding='utf8')
import transcript as T, re
from pathlib import Path
from difflib import SequenceMatcher
A,B=Path('D:/timetables/work/pilot/opus'),Path('D:/timetables/work/pilot/sonnet')
def seqs(P):
    out=[]
    for t in P['tables']:
        if t['across']: out.append([f"{c['h']}{c['m']:02}{'p' if c['pm'] else ''}" for r in t['rows'] for x in r.get('cells',[]) for c in [T.cell(x.replace(' ',''))] if c and 'h' in c])
        else: out+=[[f"{c['h']}{c['m']:02}{'p' if c['pm'] else ''}" for _,c in C if c and 'h' in c] for _,_,C in T.columns(t)]
    return [s for s in out if s]
for p in sorted(A.glob('*.txt')):
    if not (B/p.name).exists(): print(p.stem,'only opus'); continue
    a,b=T.load(p),T.load(B/p.name); x,y=sum(seqs(a),[]),sum(seqs(b),[]); m=SequenceMatcher(None,x,y,False); same=sum(k.size for k in m.get_matching_blocks()); nop=SequenceMatcher(None,[v.rstrip('p') for v in x],[v.rstrip('p') for v in y],False); s2=sum(k.size for k in nop.get_matching_blocks())
    sg=lambda P:len(P['signs'])+sum(len(t['signs']) for t in P['tables']); nt=lambda P:sum(len(n['text']) for n in P['notes'])+sum(len(v) for t in P['tables'] for l in t['notes'].values() for v in l)
    print(p.stem,'times',len(x),len(y),'agree',same,'without am/pm',s2,'| signs',sg(a),sg(b),'| note letters',nt(a),nt(b),'| equipment',sum(len(e['rows']) for e in a['equipment']),sum(len(e['rows']) for e in b['equipment']),'| errors',len(a['errors']),len(b['errors']))
    d=[(x[i:j],y[u:v]) for op,i,j,u,v in m.get_opcodes() if op!='equal'][:6]; print('    ',d)

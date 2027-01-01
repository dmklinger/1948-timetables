"""new conditions for checks of tools/check.mjs: python work/set_check.py FILE, where FILE has blocks 'beginning of the name\\n=> expression' divided by blank lines"""
import sys
p='tools/check.mjs'; s=open(p,newline='',encoding='utf-8').read(); n=0
for b in open(sys.argv[1],encoding='utf-8').read().strip().split('\n\n'):
    name,expr=b.split('\n=> ',1); name=name.strip(); expr=expr.strip(); new=None
    if '\n>> ' in expr: expr,new=expr.split('\n>> ')      # a new name as well
    i=s.find(name)
    if i<0 or s.count(name)!=1: print('NOT ONCE',s.count(name),name); continue
    j=s.index(', () => ',i)+8; k=j; depth=0; q=None
    while True:
        c=s[k]
        if q:
            if c=='\\': k+=1
            elif c==q: q=None
        elif c in '\'"`': q=c
        elif c in '([{': depth+=1
        elif c in ')]}':
            if depth==0: break
            depth-=1
        k+=1
    s=s[:j]+expr+s[k:]; n+=1
    if new: e=s.index("', () => ",i); s=s[:i]+new.strip()+s[e:]
open(p,'w',newline='',encoding='utf-8').write(s); print(n,'set')

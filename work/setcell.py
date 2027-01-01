"""setcell.py PAGE LINE:SIDE:COL=VALUE ...  (SIDE l or r, COL from 1) - put single cells right, showing old and new"""
import sys,re
p=f'D:/timetables/transcripts/pages/{sys.argv[1]}.txt'; L=open(p,encoding='utf8',newline='').read().split('\n')
for a in sys.argv[2:]:
    k,v=a.split('=',1); n,s,c=k.split(':'); n=int(n)-1; c=int(c)-1; cr=L[n].endswith('\r'); m=L[n].rstrip('\r').split(' | ')
    if len(m)==2 and m[0].startswith('| '): m=['']+m
    i=0 if s=='l' else len(m)-1
    t=re.findall(r'\[[^\]]*\]|\S+',m[i]); print(n+1,m[1][:30] if len(m)>2 else '',s,c+1,t[c],'->',v); t[c]=v; m[i]=' '.join(t); L[n]=' | '.join(m)+('\r' if cr else '')
open(p,'w',encoding='utf8',newline='').write('\n'.join(L))

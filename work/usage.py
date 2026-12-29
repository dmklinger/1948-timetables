"""Tokens per model and per 5-hour stretch, from the session's own logs (read only)."""
import json,glob,os,sys
from collections import Counter,defaultdict
from datetime import datetime,timezone
base=os.path.expanduser('~/.claude/projects'); seen=set(); H=defaultdict(Counter); A=defaultdict(Counter); first={}
for f in glob.glob(base+'/**/*.jsonl',recursive=True):
    if os.path.getmtime(f)<datetime.now().timestamp()-3*86400: continue
    for l in open(f,encoding='utf8',errors='replace'):
        if '"usage"' not in l: continue
        try: d=json.loads(l)
        except: continue
        m=d.get('message') or {}; u=m.get('usage'); i=m.get('id')
        if not u or not i: continue
        k=(i,); 
        t=datetime.fromisoformat(d['timestamp'].replace('Z','+00:00')).astimezone(); w=dict(inp=u.get('input_tokens',0),wr=u.get('cache_creation_input_tokens',0),rd=u.get('cache_read_input_tokens',0),out=u.get('output_tokens',0))
        first[i]=(t,m.get('model'),w,os.path.basename(f),f)      # the last line of a message has the final count
for i,(t,mo,w,n,f) in first.items():
    H[t.strftime('%m-%d %H'),mo].update({**w,'n':1}); A[n[:28],mo].update({**w,'n':1})
P={'opus':(5,25),'sonnet':(3,15),'haiku':(1,5)}
def c(mo,w):
    a,b=next((v for k,v in P.items() if k in str(mo)),(0,0)); return (w['inp']*a+w['wr']*a*1.25+w['rd']*a*.1+w['out']*b)/1e6
for k in sorted(H,key=str): print(*k,dict(H[k]),'weight',round(c(k[1],H[k]),2))
print()
for k in sorted(A,key=str): print(*k,dict(A[k]),'weight',round(c(k[1],A[k]),2))

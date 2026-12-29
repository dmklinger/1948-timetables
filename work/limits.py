"""Weight (list-price units) used since a moment, by model and agent:  python work/limits.py 2026-12-29T15:10"""
import json,glob,os,sys; from collections import Counter,defaultdict; from datetime import datetime
t0=datetime.fromisoformat(sys.argv[1]).astimezone(); base=os.path.expanduser('~/.claude/projects'); L={}
for f in glob.glob(base+'/**/*.jsonl',recursive=True):
    if os.path.getmtime(f)<t0.timestamp(): continue
    for l in open(f,encoding='utf8',errors='replace'):
        if '"usage"' not in l: continue
        try: d=json.loads(l)
        except: continue
        m=d.get('message') or {}; u=m.get('usage')
        if u and m.get('id') and (t:=datetime.fromisoformat(d['timestamp'].replace('Z','+00:00')).astimezone())>=t0: L[m['id']]=(m.get('model'),os.path.basename(f)[:14],u)
W=defaultdict(float); N=Counter()
for mo,f,u in L.values():
    a,b=(5,25) if 'opus' in str(mo) else (3,15); w=(u.get('input_tokens',0)*a+u.get('cache_creation_input_tokens',0)*a*1.25+u.get('cache_read_input_tokens',0)*a*.1+u.get('output_tokens',0)*b)/1e6
    W[mo]+=w; W[f]+=w; W['all']+=w; N[mo]+=u.get('output_tokens',0)+u.get('cache_creation_input_tokens',0)+u.get('input_tokens',0)
for k,v in W.items(): print(k,round(v,2),N.get(k,''))

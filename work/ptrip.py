"""the trips of a number on a page, as parsed: work/ptrip.py rail_1168 3"""
import json,sys
d=json.load(open(f'data/parsed/{sys.argv[1]}.json',encoding='utf8'))
for t in d['tables']:
    for x in t['trips']:
        if str(x['number'] or '').split('@')[0] in sys.argv[2].split(','): print(t['id'],x['number'],{k:x[k] for k in('mode','branch','meets','change','direction','column','days','train_name','number_was') if x.get(k) is not None},'|',' || '.join(', '.join(f"{q['stop'][:20]} {q['time']}{'+'+str(q['day_offset']) if q.get('day_offset') else ''}{'~'+q['zone'] if q.get('zone') else ''}" for q in (s if len(s)<7 else s[:4]+s[-3:]))+f' ({len(s)})' for s in x['segments']))

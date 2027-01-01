# tables of one train whose column is a list of lines "lv A .. ar B" between rules, more than one way: python work/relay_find.py
import json,glob,re,os
for f in sorted(glob.glob('D:/timetables/baseline/pages/rail_*.json')):
    d=json.load(open(f,encoding='utf8'))
    for t in d.get('tables',[]):
        rows=t.get('rows',[]); B=[[]]
        for r in rows:
            if r.get('type')=='stop': B[-1].append(r)
            elif B[-1] and r.get('type') in('rule','break'): B.append([])
        B=[b for b in B if b]
        if len(B)<3: continue
        n=lambda r:(r['stop']['name'] if isinstance(r['stop'],dict) else r['stop'])
        if all(len(b)>1 for b in B) and len([1 for a,b in zip(B,B[1:]) if n(a[-1]).split(' (')[0]!=n(b[0]).split(' (')[0]])>0: print(os.path.basename(f),t.get('id'),t.get('title'),len(t.get('columns',t.get('cols',[]))),[f"{n(b[0])[:16]}>{n(b[-1])[:16]}" for b in B][:7])

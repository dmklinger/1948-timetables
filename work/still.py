# trains cut in two in a town by a bus that is printed between, over all pages of the site data: work/venv/Scripts/python work/still.py
import json,glob,os; m=lambda c:int(c['time'][:2])*60+int(c['time'][3:]); k=0; kinds={}
for p in sorted(glob.glob('site-data/t/rail_*.json')):
    for t in json.load(open(p,encoding='utf8')):
        if t['mode']!='train': continue
        for x in t['trips']:
            S=x['segments']
            for i in range(len(S)-1):
                j=next((j for j in range(i+1,len(S)) if not all(y.get('by') for y in S[j])),None)
                if j is None or j==i+1 or len(S[i])<2 or len(S[j])<2 or any(y.get('by') for y in(S[i][-1],S[j][0])): continue
                a,c=S[i][-1],S[j][0]
                if a['stop']!=c['stop'] or not a.get('time') or not c.get('time'): continue
                w=(m(c)-m(a))%1440; k+=1; mid=[(y['stop'],y['time'],y.get('by')) for g in S[i+1:j] for y in g]; kinds[w<=60]=kinds.get(w<=60,0)+1
                if k%9==1 or w>60: print(os.path.basename(p)[5:9],t['table'],x['number'],a['stop'],a['time'],c['time'],'wait',w,mid[:4])
print(k,kinds)

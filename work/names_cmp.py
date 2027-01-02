# the names by number, as they were and as they would be now (work/names_was.json, names_try.json), railroad by railroad
import json,sys; from collections import defaultdict
a,b=[json.load(open(f'D:/timetables/work/{f}.json',encoding='utf-8'))['numbers'] for f in('names_was','names_try')]; short=lambda k:''.join(w[0] for w in k.split('|')[0].replace('&','').split())
def say(t,l):
    g=defaultdict(list)
    for k,v in l: g[short(k)+' '+v].append(k.split('|')[1])
    print(t,len(l)); print('; '.join(f"{k}: {','.join(v[:5])}" for k,v in g.items())[:int(sys.argv[1]) if len(sys.argv)>1 else 3500])
say('LOST',[(k,a[k]) for k in a if k not in b]); say('CHANGED',[(k,a[k]+' -> '+b[k]) for k in a if k in b and a[k]!=b[k]]); say('NEW',[(k,b[k]) for k in b if k not in a])

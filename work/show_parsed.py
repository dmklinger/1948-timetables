# the trains of one parsed page: python work/show_parsed.py rail_0880 [word]
import json,sys
d=json.load(open(f'D:/timetables/data/parsed/{sys.argv[1]}.json',encoding='utf8')); w=sys.argv[2] if len(sys.argv)>2 else ''
def walk(x,path=''):
    if isinstance(x,dict):
        if 'stops' in x or 'calls' in x or 'rows' in x:
            s=json.dumps(x,ensure_ascii=False)
            if w in s: print(path, s[:3000]); print()
            return
        for k,v in x.items(): walk(v,path+'/'+str(k))
    elif isinstance(x,list):
        for i,v in enumerate(x): walk(v,f'{path}[{i}]')
walk(d)

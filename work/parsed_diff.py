"""which trips of data/parsed are others than in a copy: python work/parsed_diff.py work/parsed_was [lines]"""
import json,sys,glob,os
was=sys.argv[1]; k=int(sys.argv[2]) if len(sys.argv)>2 else 40; n=0; out=[]
def trips(p):
    d=json.load(open(p,encoding='utf-8')); l=[]
    for t in d['tables']:
        for x in t.get('trips',[]):
            q=[c for s in x['segments'] for c in s]
            if q: l.append(f"{x.get('number')}: {q[0]['stop'][:22]} {q[0]['time']} > {q[-1]['stop'][:22]} {q[-1]['time']} ({len(q)})")
    return l
for p in sorted(glob.glob('data/parsed/*.json')):
    o=f'{was}/{os.path.basename(p)}'
    if open(p,'rb').read()==open(o,'rb').read(): continue
    a,b=trips(o),trips(p); m=[x for x in a if x not in b]; q=[x for x in b if x not in a]; n+=1
    out+=[os.path.basename(p)[:-5]]+['  - '+x for x in m]+['  + '+x for x in q]
print(n,'pages'); print('\n'.join(out[:k]))

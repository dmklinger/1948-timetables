# what the last change of tools/parse.py did: data/parsed against work/parsed_was (a copy made before), some of the new pieces.  python work/parse_diff.py [how many [bus|rail]]
import json,glob,random,sys
S=lambda x:'|'.join(' '.join(c['stop'][:13]+' '+str(c['time']) for c in (s if len(s)<4 else [s[0],s[-1]])) for s in x['segments'])
one=lambda d:{(t['id'],S(x)) for t in d['tables'] for x in t['trips'] if sum(map(len,x['segments']))==1}
new=[];n=m=0;ex=[]
for f in sorted(glob.glob('D:/timetables/data/parsed/'+(sys.argv[2] if len(sys.argv)>2 else '')+'*.json')):
    a=json.load(open(f,encoding='utf8')); c=json.load(open(f.replace('data/parsed','work/parsed_was'),encoding='utf8'))
    if a==c: continue
    new+=sorted(one(a)-one(c))
    for t,u in zip(a['tables'],c['tables']):
        if t['trips']!=u['trips']: n+=1; m+=len(t['trips'])-len(u['trips']); old={S(x) for x in u['trips']}; now={S(x) for x in t['trips']}; ex+=[(t['id'],t['table'],['- '+S(x)[:190] for x in u['trips'] if S(x) not in now][:1]+['+ '+S(x)[:150] for x in t['trips'] if S(x) not in old][:3])]
print('single',len(new),'tables',n,'pieces',m); random.seed(int(sys.argv[3]) if len(sys.argv)>3 else 5)
for e in random.sample(ex,min(int(sys.argv[1]) if len(sys.argv)>1 else 12,len(ex))): print(e[0],e[1],*e[2],sep='\n    ')

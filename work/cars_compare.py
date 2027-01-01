"""cars_compare.py - the ways of cars of the transcribed lists (tools/cars.py, in memory) beside those of the software's reading (work/cars_old_reading.json): what only one of them has, by page"""
import sys,json,collections; sys.path[:0]=['tools']; sys.stdout.reconfigure(encoding='utf8'); import cars as K
T,names=K.Towns(K.towns()),K.titles(); new=[x for f in sorted((K.R/'baseline/pages').glob('rail_????.json')) if int(f.stem[-4:])>95 for x in K.typed(f,T,names)]; old=json.load(open('work/cars_old_reading.json',encoding='utf8'))
def S(L): return {(x[0],n,x[3],x[4]) for x in L for n in (x[1] or x[2] or ['-'])}
a,b=S(old),S(new); print('old',len(old),'new',len(new),'| with a train: old',len([1 for x in a if x[1]!='-']),'new',len([1 for x in b if x[1]!='-']),'both',len({x for x in a&b if x[1]!='-'}),'| without a train: old',sum(not x[1] and not x[2] for x in old),'new',sum(not x[1] and not x[2] for x in new))
lost=sorted(x for x in a-b if x[1]!='-'); C=collections.Counter(x[0] for x in lost); print('only old',len(lost),C.most_common(25)); import random; random.seed(1); D={}
for x in old:
    for n in x[1] or x[2]: D[x[0],n,x[3],x[4]]=x
for x in random.sample(lost,min(30,len(lost))): print(D[x])
print('--- new without a train'); print(*[x for x in random.sample([x for x in new if not x[1] and not x[2]],12)],sep='\n')

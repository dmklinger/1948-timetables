# python work/compare_fails.py OLD NEW : what cleared, what is new (key = text without brackets and digits)
import re,sys
def key(s): return re.sub(r'\s+',' ',re.sub(r'\([^)]*\)|\d','',s)).strip()[:70]
rd=lambda f:{key(l):l.strip() for l in open(f,encoding='utf8') if l.strip()}
a,b=rd(sys.argv[1]),rd(sys.argv[2])
print('CLEARED');[print('  -',v[:170]) for k,v in a.items() if k not in b]
print('NEW');[print('  +',v[:260]) for k,v in b.items() if k not in a]
print('STAYS',sum(k in a for k in b))

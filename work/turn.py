"""Turn AM and PM round in one column of a table: turn.py PAGE FIRSTLINE LASTLINE l|r COLUMN(from 0)
(only after the picture has shown that the whole column was typed the wrong way round)"""
import re, sys
page, a, b, side, col = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5])
p = f'transcripts/pages/{page}.txt'
L = open(p, encoding='utf8', newline='').read().split('\n')
n = 0; seen = []
for i in range(a - 1, b):
    parts = L[i].split(' | ')
    if len(parts) != 3: continue
    k = 0 if side == 'l' else 2
    cells = parts[k].split(' ')
    c = cells[col]
    m = re.fullmatch(r'([^\d\[]*)(\d{3,4})(p?)(\D*)', c)
    if not m: continue
    cells[col] = m[1] + m[2] + ('' if m[3] else 'p') + m[4]
    parts[k] = ' '.join(cells); L[i] = ' | '.join(parts); n += 1; seen.append(cells[col])
open(p, 'w', encoding='utf8', newline='').write('\n'.join(L))
print(page, n, 'turned:', *seen)

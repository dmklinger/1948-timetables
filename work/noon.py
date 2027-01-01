"""Places in a column where the day turns round without passing noon or midnight, or passes it without turning: noon.py [PAGE ...]
Two times that follow each other within four hours must lie in the same half of the day, unless 12 o'clock is between them.
(halfday.py needs the print weight and a longer journey; typed "12 34 PM" before "1 05 AM" escapes it: it only looks like twelve hours' rest)"""
import sys, json; sys.path[:0] = ['tools', 'work']; import transcript as T, weight
from concurrent.futures import ProcessPoolExecutor
def job(n):
    P = T.load(T.T/f'{n}.txt'); out = []; r = weight.job(n)[1]; bad = {}
    for l, h, s, c in (r or {}).get('bad', []): bad.setdefault((l, h), set()).add(c)
    for t in P['tables']:
        if t['across']: continue
        for i, (h, side, C) in enumerate(T.columns(t)):
            A = [(q, c) for q, c in C if c and 'h' in c]; m = [T.minute(c) for q, c in A]
            if len(m) < 3: continue
            def cost(d): return sum(min(((b-a)*d) % 720, 300) for a, b in zip(m, m[1:]))
            d = 1 if cost(1) <= cost(-1) else -1; V = []
            for k, (a, b) in enumerate(zip(m, m[1:])):
                s = ((b-a)*d) % 720
                if s > 660: s -= 720          # a clock an hour back, or leaving before arriving
                if s > 240: continue
                x = a*d % 720 + s; cross = (x >= 720 or x < 0) if d == 1 else None
                if d == -1: cross = (b//720 != a//720) if ((a-b) == s) else (((a-s) % 1440)//720 != a//720)
                turn = a//720 != b//720
                if cross != turn: V.append(k)
            if not V: continue
            # the stretch between two such places (or up to the end of the column) that is shorter is the doubtful one
            V = [-1]+V+[len(m)-1]; par = [0]*len(m); f = 0
            for a, b in zip(V, V[1:]):
                for k in range(a+1, b+1): par[k] = f
                f ^= 1
            if sum(par)*2 > len(m): par = [1-x for x in par]
            w = [k for k in range(len(m)) if par[k]]
            e = sum(T.show(A[k][1]) in bad.get((A[k][0]['line'], h), ()) for k in w)
            e0 = sum(T.show(A[k][1]) in bad.get((A[k][0]['line'], h), ()) for k in range(len(m)) if not par[k])
            out.append((n, t['line'], i+1, h, side, len(m), len(w), e, e0, ' '.join(('>' if par[k] else '')+T.show(c) for k, (q, c) in enumerate(A) if par[k] or (k and par[k-1]) or (k+1 < len(m) and par[k+1])), [A[k][0]['line'] for k in w]))
    return out
if __name__ == '__main__':
    N = sys.argv[1:] or sorted(p.stem for p in T.T.glob('*.txt'))
    with ProcessPoolExecutor(14) as x: O = [o for y in x.map(job, N, chunksize=4) for o in y]
    O.sort(key=lambda o: (-o[7]/o[6], -o[6]) if not sys.argv[1:] else (o[0], o[1], o[2]))
    if not sys.argv[1:]: json.dump(O, open('work/noon.json', 'w'))
    for n, l, c, h, s, a, w, e, e0, x, L in O: print(f"{n} l.{l} col {c} {h[:12]} {s}: {w} of {a} doubtful, print weight against {e} (others {e0}): {x}")
    print(len(O), 'columns,', sum(o[6] for o in O), 'times on', len({o[0] for o in O}), 'pages')

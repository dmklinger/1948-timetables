// The hour of a trip at the town where it leaves another one, or joins it, is the one of its own column. A drawing has one stop there for both, with the minutes of the other: No. 155 leaves Pittsburgh at 18:05, and not at 19:04 with No. 45.
import { mod, DAY } from '../docs/network.js';
const near = (a, b) => mod(a - b + DAY / 2) - DAY / 2;
/** n: a Network of the finished trips -> [[trip, 0 for its first stop or 1 for its last, the printed line, the minutes to add to the arrival and to the departure there]] */
export function hours(n) {
  const at = new Map(), out = []; for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) { const k = n.P[c] * DAY + mod(n.T[c]); (at.get(k) || at.set(k, []).get(k)).push(c); }
  const calls = (p, ...ts) => new Map(ts.flatMap(t => (at.get(p * DAY + mod(t)) || []).map(c => [n.tripOf[c], c]))), nos = s => String(s).match(/\d+/g) || [];
  for (const v of n.trips) {
    if (!n.isTrain(v.runs[0])) continue; const l = n.diagram(v).stem; if (l.length < 2) continue;
    for (const e of [0, 1]) {
      const [a, b] = e ? [l.at(-1), l.at(-2)] : [l[0], l[1]]; if (a.p === b.p || !n.places[a.p] || !n.places[b.p] || a.by || b.by) continue; const A = calls(a.p, a.arr, a.dep), B = calls(b.p, b.arr, b.dep); if (!B.size || [...B.keys()].some(x => A.has(x))) continue;      // a column has both
      const by = new Map(), own = new Set(nos(n.numberOf(v))), firm = n.ownerOf(v); for (const [x, c] of B) {
        const d = e ? 1 : -1, in_ = k => k >= n.start[x] && k < n.start[x + 1]; let k = c; while (in_(k) && (n.P[k] < 0 || n.P[k] === b.p)) k += d; if (!in_(k) || n.P[k] !== a.p) continue; let far = k; while (in_(far + d) && n.P[far + d] === a.p) far += d;
        const ride = e ? mod(n.T[k] - n.T[c]) : mod(n.T[c] - n.T[k]); if (ride > 600) continue; const no = nos(n.numberAt(x, c)).some(f => own.has(f)), worth = 4 * no + 2 * (n.operator(x) === firm) + v.tables.includes(x), key = mod(n.T[k]), o = by.get(key) || by.set(key, { k, far, worth: 0, n: 0 }).get(key); o.n++; if (worth > o.worth) Object.assign(o, { k, far, worth });
      }
      const [o] = [...by.values()].sort((a, b) => b.worth - a.worth || b.n - a.n); if (!o || o.worth < 2) continue;
      // the train stands there from the time of arrival in its column; where that has none the two times are one
      let arr = near(n.T[e ? o.k : o.far], e ? a.arr : a.dep), dep = near(n.T[e ? o.far : o.k], e ? a.arr : a.dep); if (e) { arr += a.arr; dep += a.arr; } else { arr += a.dep; dep += a.dep; } if (arr > dep) arr = dep; out.push([v.id, e, n.F[o.k] & (e ? 260 : 516) ? a.c : o.k, arr - a.arr, dep - a.dep]);      // not by a line that says it only stops there on signal
    }
  } return out;
}

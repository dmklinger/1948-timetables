// Where two trains were put together between two towns that no printed column has one after the other: before the stretches are given to the trips (share_runs.mjs). The Flamingo was at Richmond in Kentucky at 22:08 and at Livingston at 22:40, but what leaves Richmond then goes to Berea,
// and what comes to Livingston then is from Mt. Vernon. There the one ends and the other begins. And where cars stand in a town until their next train goes, and the drawing has them leave as soon as they have come, or come when that one comes, the times of the two columns are both given.
import { DAY, mod, strip } from '../docs/network.js';
const LONG = 720, OFF = 30, HOUR = [50, 70], ALONG = 1.3;      // minutes that cars may stand; those by which two times differ; an hour is a matter of two clocks; how much longer a way by the town between may be

/** site: what join_runs.mjs writes; n: a Network of it. Changes site.s and site.w -> how many of each kind */
export function unseam(site, n) {
  const tally = { cut: 0, waits: 0, new_trains: 0, left_out: 0 }, at = new Map(), on = new Map(), key = (p, t) => p * DAY + mod(t); for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) { const k = key(n.P[c], n.T[c]); (at.get(k) || at.set(k, []).get(k)).push(c); }
  const cols = (p, ...ts) => on.get([p, ...ts].join()) || on.set([p, ...ts].join(), new Map(ts.flatMap(t => (at.get(key(p, t)) || []).map(c => [n.tripOf[c], c])))).get([p, ...ts].join());
  /** The line of the next other town of a column after line c (d: 1), or of the one before it (-1); -1 where there is none. */
  const beside = (c, d) => { const x = n.tripOf[c], p = n.P[c]; let k = c; while (k >= n.start[x] && k < n.start[x + 1] && (n.P[k] < 0 || n.P[k] === p)) k += d; return k >= n.start[x] && k < n.start[x + 1] ? k : -1; };
  const common = l => { const m = new Map(); for (const v of l) m.set(v, (m.get(v) || 0) + 1); return [...m].sort((a, b) => b[1] - a[1])[0]?.[0]; }, miles = (p, q) => n.miles(p, q) ?? 0;
  /** What is wrong between two stops: 'cut', { dep } or { arr }: the time that is right there; null where a column has both, or may have. */
  const wrong = (a, b) => {
    if (a.p < 0 || b.p < 0 || a.p === b.p) return null; const A = cols(a.p, a.arr, a.dep), B = cols(b.p, b.arr, b.dep); if (!A.size || !B.size) return null; for (const x of A.keys()) if (B.has(x)) return null;
    const next = [...A.values()].map(c => beside(c, 1)).filter(c => c >= 0), prev = [...B.values()].map(c => beside(c, -1)).filter(c => c >= 0); if (!next.length || !prev.length) return null;
    const from = prev.filter(c => n.P[c] === a.p), to = next.filter(c => n.P[c] === b.p); if (!from.length && !to.length) {
      const way = miles(a.p, b.p), by = (c, o, far) => miles(n.P[c], o.p) + way < ALONG * miles(n.P[c], far.p) + 10; return prev.some(c => by(c, a, b)) || next.some(c => by(c, b, a)) ? null : 'cut'; }      // a town on the way, that the other has left out
    const hour = (t, u) => { const w = mod(t - u), d = Math.min(w, DAY - w); return d <= OFF || d >= HOUR[0] && d <= HOUR[1]; }; if (from.some(c => [a.arr, a.dep].some(t => hour(n.T[c], t))) || to.some(c => [b.arr, b.dep].some(t => hour(n.T[c], t)))) return null;
    const left = common(from.map(c => mod(n.T[c] - a.arr)).filter(w => w <= LONG && a.arr + w < b.arr)); if (left !== undefined) return { dep: a.arr + left }; const came = common(to.map(c => mod(b.dep - n.T[c])).filter(w => w <= LONG && b.dep - w > a.dep)); return came !== undefined ? { arr: b.dep - came } : from.length && to.length ? 'cut' : null;
  };
  const drawn = new Map(site.w), steps = l => l.map((v, i) => i ? v - l[i - 1] : v), parts = [], hops = new Set(), hop = (a, b) => `${a.p} ${mod(a.dep)} ${b.p} ${mod(b.arr)}`;
  for (const v of n.services.slice()) {
    if (!v?.runs.length || !n.isTrain(v.runs[0])) continue; const raw = drawn.get(v.id), web = raw ? n.drawn(raw, v, web => web.stem = web.lanes[0].nodes) : n.sheet(v); let cuts = 0, waits = 0;
    const lanes = web.lanes.map((l, i) => ({ kind: raw?.[i][0] ?? 0, day: raw?.[i][7] ?? -1, go: raw?.[i][8], from: l.from, to: l.to, nodes: l.nodes, was: l })), out = [];
    for (const l of lanes) {
      if (l.was.coach) { out.push(l); continue; } let run = { ...l, nodes: [] }; const all = [l.from, ...l.nodes, l.to];
      for (let i = 0; i < all.length - 1; i++) { const [a, b] = [all[i], all[i + 1]]; if (b && i < l.nodes.length) run.nodes.push(b); if (!a || !b || a.by || b.by) continue; const no = wrong(a, b); if (!no) continue;
        if (no !== 'cut') { if (no.dep !== undefined ? a === l.from : b === l.to) continue; waits++; if (no.dep !== undefined) a.dep = no.dep; else b.arr = no.arr; continue; }      // at a junction the stop is that of another line, with its times: hours.mjs
        cuts++; if (!i) { run.from = null; continue; } if (i === l.nodes.length) { run.to = null; continue; } run.nodes.pop(); const rest = { ...run, from: null, to: l.to, nodes: [b], go: undefined }, k = l.nodes.indexOf(b); if (!b.op) { b.op = b.firm; b.no ||= l.nodes.slice(0, k).findLast(q => q.op)?.no || ''; } run.to = null; if (run.nodes.length + !!run.from > 1) out.push(run); run = rest; }
      if (run.nodes.length + !!run.from + !!run.to > 1) out.push(run);
    }
    if (!cuts && !waits) { for (const l of web.lanes) if (!l.beyond) { const s = strip(l); s.forEach((q, i) => i && hops.add(hop(s[i - 1], q))); } continue; } tally.cut += cuts; tally.waits += waits;
    // what still hangs together is one train
    const home = new Map(); for (const l of out) for (const q of l.nodes) home.set(q, l); const group = new Map(out.map(l => [l, l])), top = l => { while (group.get(l) !== l) l = group.get(l); return l; }; for (const l of out) for (const q of [l.from, l.to]) if (q && home.has(q)) group.set(top(l), top(home.get(q)));
    const way = l => strip(l).reduce((k, q, i, s) => k + (i ? miles(s[i - 1].p, q.p) : 0), 0), all = [...Map.groupBy(out, top).values()].map(g => ({ g, far: g.reduce((k, l) => k + (l.kind & 1 ? 0 : way(l)), 0) })).sort((a, b) => b.far - a.far); parts.push([v, all.map(o => o.g)]);
  }
  const written = g => { const nodes = g.flatMap(l => l.nodes), at = new Map(nodes.map((q, i) => [q, i])), of = q => at.get(q) ?? -1; return g.map(l => { const o = [l.kind, of(l.from), of(l.to), steps(l.nodes.map(q => q.c)), steps(l.nodes.map(q => q.arr)), l.nodes.map(q => q.dep - q.arr), l.nodes.flatMap((q, j) => q.op || !j && q.firm ? [j, n.ops.indexOf(q.op || q.firm), q.no || ''] : []), l.day]; if (l.go) o.push(l.go); return o; }); };
  const names = new Map(n.titles.map((t, i) => [t, i])), put = (id, g) => { const w = written(g); drawn.has(id) ? site.w.find(d => d[0] === id)[1] = w : site.w.push([id, w]); drawn.set(id, w); };
  for (const [v, [first]] of parts) for (const l of first) if (!(l.kind & 1)) strip(l).forEach((q, i, s) => i && hops.add(hop(s[i - 1], q)));
  for (const [v, [first, ...rest]] of parts) {
    // the longest keeps the place of the train; its main line comes first
    first.sort((a, b) => (a.kind & 1) - (b.kind & 1) || (strip(b).length - strip(a).length)); put(v.id, first); const calls = g => new Set(g.flatMap(strip).flatMap(q => [key(q.p, q.arr), key(q.p, q.dep)])), own = calls(first);
    for (const g of rest) {
      const s = g.flatMap(strip), all = g.flatMap(l => strip(l).slice(1).map((q, i) => hop(strip(l)[i], q))); if (all.every(h => hops.has(h)) || g.every(l => l.kind & 1) && all.filter(h => hops.has(h)).length > .5 * all.length) { tally.left_out++; continue; }      // it is another train's already
      const its = calls(g), fits = new Map(); for (const q of s) for (const x of cols(q.p, q.arr, q.dep).keys()) fits.set(x, (fits.get(x) || 0) + 1); const x = [...fits].sort((a, b) => b[1] - a[1])[0]?.[0]; if (x === undefined) { tally.left_out++; continue; } for (const h of all) hops.add(h); for (const l of g) { l.kind &= ~1; }
      g.sort((a, b) => strip(b).length - strip(a).length); const count = (y, set) => { let k = 0; for (let c = n.start[y]; c < n.start[y + 1]; c++) k += set.has(key(n.P[c], n.T[c])); return k; }, theirs = v.tables.filter(y => count(y, its) > count(y, own)), id = site.s.length, mine = site.s[v.id]; mine[3] = mine[3].filter(y => !theirs.includes(y));
      site.s.push([names.get(n.title(x)) || 0, '', [x], theirs, -1, [0], []]); put(id, g); tally.new_trains++; if (process.env.LOOK) console.log('CUT', v.id, n.numberOf(v), v.title || '-', '|', n.places[s[0].p]?.label, '>', n.places[s.at(-1).p]?.label, n.no[x], n.title(x) || '-', theirs.length);
    }
  } return tally;
}

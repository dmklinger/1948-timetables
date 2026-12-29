// What the timetables should not say, and do. Every case counts as a mistake until somebody has looked at the scan.
import fs from 'fs';
/** Tables that print one way only, and say so: explained.txt, 'company | one way | p. 705 table 30: why', or 'p. 542 from New Orleans: why' where the table has no number. */
const PROVEN = fs.readFileSync(new URL('explained.txt', import.meta.url), 'utf8').split(/\r?\n/).filter(l => l[0] !== '#' && l.includes('| one way |')).map(l => l.split('|')[2].match(/p\. (\d+)(?: table (\S+?))?(?: from ([^:]+))?:/).slice(1));
const proven = (n, x) => { const s = n.source(x); return PROVEN.some(([page, table, from]) => +page === s.page && (table ? table === String(s.table) : n.stopName(n.start[x]).startsWith(from))); };
/** Trains of one company at the same towns at the same minutes on the same days, under two numbers, as agree.py found them; explained.txt has those that are printed so, and why. And numbers of five figures: two that stand side by side. */
export const conflicts = open => open.map(([firm, a, b, ...where]) => `${firm}, ${a} and ${b}: ${where.map(l => [...new Set(l.map(([page, no]) => `${page} (${no})`))].slice(0, 3).join(', ')).join(' | ')}`);
export function long(n) { const out = []; for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && String(n.no[x]).split(/\D+/).some(f => f.length > 4)) { const s = n.source(x); out.push(`p. ${s.page}: ${n.no[x]}`); } return out; }

/** The columns of every table of trains, and the ways that its trains go: pairs of towns, one before the other and at most three stops apart, as p * 1e6 + q. */
function ways(n) {
  const W = new Map(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) {
    const k = n.tableOf[x], w = W.get(k) || W.set(k, { cols: [], hops: new Set() }).get(k), l = []; w.cols.push(x); for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && l.at(-1) !== n.P[c]) l.push(n.P[c]);
    for (let i = 0; i < l.length; i++) for (let j = i + 1; j < Math.min(l.length, i + 4); j++) w.hops.add(l[i] * 1e6 + l[j]);
  } return W;
}
const name = (n, k, W) => { const s = n.source(W.get(k).cols[0]); return `p. ${s.page}${s.table ? ' table ' + s.table : ''}, ${n.ops[n.tables[k][1]]}`; };
/** How much of the way of table k do these tables print the other way round? */
const back = (W, k, on) => { const h = W.get(k).hops; let s = 0; for (const v of h) { const r = v % 1e6 * 1e6 + Math.floor(v / 1e6); if (on.some(o => W.get(o)?.hops.has(r))) s++; } return s / Math.max(1, h.size); };

/** Tables whose trains run one way only: no train of the company goes back from the last town to the first, or between the towns, of most of them, and nobody has seen in the scan that it is printed so. -> [words] */
export function oneway(n, bare) {
  const W = ways(n), all = new Map(), towns = x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && l.at(-1) !== n.P[c]) l.push(n.P[c]); return l; };
  for (const [k, { cols }] of W) { const s = all.get(n.tables[k][1]) || all.set(n.tables[k][1], new Set()).get(n.tables[k][1]); for (const x of cols) { const l = towns(x); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) s.add(l[i] * 1e6 + l[j]); } }
  const returns = (k, x) => { const l = towns(x), s = all.get(n.tables[k][1]); if (s.has(l.at(-1) * 1e6 + l[0])) return true; let m = 0; for (let i = 1; i < l.length; i++) if (s.has(l[i] * 1e6 + l[i - 1])) m++; return m >= .5 * (l.length - 1); };
  return [...W.keys()].filter(k => W.get(k).hops.size && !W.get(k).cols.some(x => proven(n, x)) && W.get(k).cols.filter(x => returns(k, x)).length < .4 * W.get(k).cols.length).map(k => bare ? k : `${name(n, k, W)}: ${W.get(k).cols.length} trains`);
}
/** Even one way and odd the other: trains whose number is not like those of the others that go their way in a table of five or more. explained.txt: 'company | even and odd | p. 320 Nos. 571 533: why'. -> [words] */
const LIKE = fs.readFileSync(new URL('explained.txt', import.meta.url), 'utf8').split(/\r?\n/).filter(l => l[0] !== '#' && l.includes('| even and odd |')).flatMap(l => { const [, page, nos] = l.split('|')[2].match(/p\. (\d+) Nos?\. ([\d -]+?):/); return nos.split(' ').map(no => `${page} ${no}`); });
export function parity(n) {
  const W = ways(n), out = []; for (const [k, { cols }] of W) {
    const towns = x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && l.at(-1) !== n.P[c]) l.push(n.P[c]); return l; }, line = new Map(), sides = [new Map(), new Map()];
    for (const x of cols.filter(x => !n.worded(x)).sort((a, b) => n.start[b + 1] - n.start[b] - n.start[a + 1] + n.start[a])) {
      const l = towns(x), at = l.filter(p => line.has(p)).map(p => line.get(p)); let up = 0; at.forEach((v, i) => { if (i) up += Math.sign(v - at[i - 1]); }); if (!line.size) l.forEach((p, i) => line.set(p, i)), up = 1; else if (Math.abs(up) < .6 * (at.length - 1)) continue;
      const f = n.figures(x).map(v => +String(v).replace(/\D/g, '') % 2); if (up && f.length && new Set(f).size === 1) sides[up > 0 ? 0 : 1].set(n.no[x], [x, f[0]]);
    }
    for (const s of sides) { const odd = [...s.values()].filter(v => v[1]).length, most = odd * 2 > s.size ? 1 : 0; if (s.size < 5 || (most ? odd : s.size - odd) < .8 * s.size) continue; for (const [no, [x, v]] of s) if (v !== most && !LIKE.includes(`${n.source(x).page} ${no}`)) out.push(`${name(n, k, W)}: No. ${no}`); }
  } return out;
}
/** Trains without a number in a table that prints all stops, where most of the others have one. Those that the guide gives only in a sentence have none; explained.txt has the pages where the column has none either: 'company | no number | p. 388 389: why'. -> [words] */
const NONE = new Set(fs.readFileSync(new URL('explained.txt', import.meta.url), 'utf8').split(/\r?\n/).filter(l => l[0] !== '#' && l.includes('| no number |')).flatMap(l => l.split('|')[2].match(/pp?\. ([\d ]+?):/)[1].split(' ').map(Number)));
export function nameless(n) {
  const W = ways(n), out = []; for (const [k, { cols }] of W) { if (n.tables[k][5] || NONE.has(n.source(cols[0]).page)) continue; const l = cols.filter(x => !n.figures(x).length && n.start[x + 1] - n.start[x] > 2 && !n.worded(x)); if (l.length < .4 * cols.length) for (const x of l) out.push(`${name(n, k, W)}: ${n.stopName(n.start[x])} to ${n.stopName(n.start[x + 1] - 1)}`); } return out;
}
/** Tables that have no town in common with the other tables of their company, or near one of theirs: most were another company's, printed on its page, or their towns were looked for in the wrong state. explained.txt: 'company | a line apart | p. 505: why'. -> [words] */
const APART = new Set(fs.readFileSync(new URL('explained.txt', import.meta.url), 'utf8').split(/\r?\n/).filter(l => l[0] !== '#' && l.includes('| a line apart |')).flatMap(l => l.split('|').slice(0, 1).flatMap(o => l.split('|')[2].match(/pp?\. ([\d ]+?):/)[1].split(' ').map(p => `${o.trim()} ${p}`))));
export function apart(n) {
  const T = new Map(), at = new Map(); for (let x = 0; x < n.printed; x++) { const k = n.tableOf[x], w = T.get(k) || T.set(k, { x, s: new Set() }).get(k); for (let c = n.start[x]; c < n.start[x + 1]; c++) { const p = n.places[n.P[c]]; if (p?.lat !== undefined) w.s.add(Math.round(p.lat * 20) * 1e5 + Math.round(p.lon * 20)); } }
  const firm = k => `${n.isTrain(T.get(k).x)}${n.tables[k][1]}`; for (const [k, { s }] of T) for (const c of s) { const q = `${firm(k)}|${c}`; (at.get(q) || at.set(q, new Set()).get(q)).add(k); }
  const size = new Map(); for (const k of T.keys()) size.set(firm(k), (size.get(firm(k)) || 0) + 1);
  return [...T].filter(([k, { x, s }]) => s.size && size.get(firm(k)) > 1 && !APART.has(`${n.operator(x)} ${n.source(x).page}`) && ![...s].some(c => [-1, 0, 1].some(i => [-1, 0, 1].some(j => { const o = at.get(`${firm(k)}|${c + i * 1e5 + j}`); return o && (o.size > 1 || !o.has(k)); })))).map(([k, { x }]) => `p. ${n.source(x).page}${n.source(x).table ? ' table ' + n.source(x).table : ''}, ${n.isTrain(x) ? 'train' : 'bus'}, ${n.operator(x)}: ${n.stopName(n.start[x])} to ${n.stopName(n.start[x + 1] - 1)}`);
}
/** Tables that a train is in, and that its return is not in, nor in one that prints the same way back. -> { all: tables of trains with a return, alone: [words] } */
export function lopsided(n) {
  const W = ways(n), out = []; let all = 0; for (const v of n.services) {
    if (!v || v.back <= v.id || !n.isTrain(v.runs[0] ?? v.tables[0])) continue; const w = n.services[v.back]; if (!w) continue; const [A, B] = [v, w].map(o => [...new Set(o.tables.map(x => n.tableOf[x]))]); all += A.length + B.length;
    for (const [X, Y] of [[A, B], [B, A]]) { const l = X.filter(k => !Y.includes(k) && back(W, k, Y) < .4); if (l.length) out.push([l.length, `${v.title || n.no[v.runs[0]] || '-'}: ${l.map(k => name(n, k, W)).join('; ')}`]); }
  } return { all, alone: out.reduce((s, [k]) => s + k, 0), seen: out.sort((a, b) => b[0] - a[0]).map(o => o[1]) };
}
/** Two trains of one company under one number that are in three towns or more at the same minutes on the same days: one train that was put together twice. -> [words] */
export function doubled(n) {
  const mod = t => ((t % 1440) + 1440) % 1440, by = new Map(), out = [], where = v => `${n.stopName(n.start[v.runs[0]])} to ${n.stopName(n.start[v.runs[0] + 1] - 1)}`;
  const at = v => { const m = new Map(), x = v.runs[0]; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) (m.get(n.P[c]) || m.set(n.P[c], []).get(n.P[c])).push(mod(n.T[c])); return m; };
  for (const v of n.services) if (v && v.tables.length && n.isTrain(v.tables[0])) for (const k of new Set(v.tables.filter(x => n.figures(x).length === 1).map(x => `${n.operator(x)}, No. ${n.figures(x)[0]}`))) (by.get(k) || by.set(k, []).get(k)).push([v, at(v)]);
  for (const [k, l] of by) for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) {
    const [[a, A], [b, B]] = [l[i], l[j]]; if (!(n.dayList[n.days[a.runs[0]]][1] & n.dayList[n.days[b.runs[0]]][1])) continue; const both = [...A.keys()].filter(p => B.has(p)); if (both.length < 3) continue;
    const same = both.filter(p => A.get(p).some(t => B.get(p).some(u => Math.min(mod(t - u), mod(u - t)) <= 5))).length; if (2 * same >= both.length && same > 2) out.push([same, `${k}: ${where(a)}, and ${where(b)}: ${same} towns at the same minutes`]);
  } return out.sort((x, y) => y[0] - x[0]).map(o => o[1]);
}
/** Trains that only summaries print, or only the tables of other companies. */
export function secondhand(n) {
  const out = { summary: [], foreign: [] }; for (const v of n.services) { if (!v || !v.tables.length || !n.isTrain(v.tables[0])) continue; const k = v.tables.map(x => n.tables[n.tableOf[x]][5]), x = v.tables[0], s = n.source(x), say = `${v.title || n.no[x] || '-'}, p. ${s.page}: ${n.stopName(n.start[x])} to ${n.stopName(n.start[x + 1] - 1)}`; if (k.every(v => v & 1)) out.summary.push(say); else if (k.every(v => v & 2)) out.foreign.push(say); } return out;
}
/** Stretches of two stops, with the minutes, that two trips have as their own: each section of a trip belongs to one of them. Two locals that only cross at one stretch are left out */
export function shared(n) {
  const mod = m => ((m % 1440) + 1440) % 1440, trains = n.trips.filter(v => n.isTrain(v.runs[0])), days = v => n.dayList[n.days[v.runs[0]]][1], nos = v => String(n.numberOf(v)).match(/\d+/g) || [], at = new Map(), own = new Map(trains.map(v => [v, n.mine(v).map(l => l.nodes)])), pairs = new Map();
  for (const [v, l] of own) for (const s of l) s.forEach((q, i) => { const r = s[i + 1]; if (r && q.p >= 0 && r.p >= 0) { const k = `${q.p} ${mod(q.dep)} ${r.p}`; (at.get(k) || at.set(k, []).get(k)).push([v, q, r]); } });
  for (const [k, l] of at) { const [p, t, r] = k.split(' '); for (const d of [0, 1]) for (const [v, q, w] of l) for (const [o, , u] of at.get(`${p} ${mod(+t + d)} ${r}`) || []) if (v !== o && (d || v.id < o.id) && Math.abs(mod(w.arr - u.arr + 720) - 720) <= 1 && days(v) & days(o)) { const e = `${Math.min(v.id, o.id)} ${Math.max(v.id, o.id)}`; (pairs.get(e) || pairs.set(e, { v, o, hops: 0, miles: 0, q }).get(e)).hops++; pairs.get(e).miles += n.miles(q.p, w.p) || 0; } }
  return [...pairs.values()].filter(({ v, o, hops, miles }) => hops > 2 || miles >= 25 || nos(v).some(f => nos(o).includes(f))).sort((a, b) => b.miles - a.miles).map(({ v, o, hops, q }) => `${n.address(v)} and ${n.address(o)}, ${hops} from ${n.places[q.p].label}`);
}
/** Drawings that have the same way at the same minutes on two lines beside each other */
export function parallel(n) {
  const mod = m => ((m % 1440) + 1440) % 1440, near = (a, b) => [a.arr, a.dep].some(t => [b.arr, b.dep].some(u => Math.abs(mod(t - u + 720) - 720) <= 2)), out = [];
  for (const v of n.services) if (n.isTrain(v.runs[0])) { const L = n.diagram(v).lanes; if (L.some((l, i) => L.slice(i + 1).some(m => new Set(m.nodes.filter(q => l.nodes.some(o => o.p === q.p && o !== q && near(o, q))).map(q => q.p)).size > 1))) out.push(n.address(v)); }
  return out;
}

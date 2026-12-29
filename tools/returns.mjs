// What goes one way comes back. Every train and bus is paired with the one that runs the same line the other way: the one with its name or the number next to its own, that has its ends, its
// towns, its company, its tables and its pace. Each is the return of one other only, the likeliest pairs first; what is left over takes the likeliest there is, and is listed.
const DAY = 1440;
/**
 * whole: the Network with its services; before: what this gave for an earlier state of them, so that only the services that changed are weighed anew.
 * -> { back: [service that comes back, or -1], own: [true where the two are each other's], pairs, signs }
 */
export function returns(whole, before = null) {
  const n = whole, V = n.services, known = p => p >= 0 && n.places[p].lat !== undefined, mi = (a, b) => n.miles(a, b);
  const info = V.map((v, k) => {
    const l = n.stopsOf(v), at = new Map(); l.forEach((q, i) => { if (!at.has(q.p)) at.set(q.p, i); }); const firms = new Set(l.map(q => q.firm)), x = v.runs[0]; let way = 0; const share = new Map(); l.forEach((q, i) => { if (!i) return; const d = mi(l[i - 1].p, q.p); way += d; for (const o of [l[i - 1].firm, q.firm]) share.set(o, (share.get(o) || 0) + d / 2); }); for (const [o, d] of share) share.set(o, d / Math.max(way, .1));
    const nos = new Set(v.runs.flatMap(x => (x < n.printed ? [x] : n.partsOf(x))).flatMap(y => n.figures(y).length === 1 ? [n.operator(y) + ' ' + n.figures(y)[0]] : [])); if (!nos.size) for (const f of n.figures(x)) nos.add(n.operator(x) + ' ' + f);
    return { k, l, at, firms, share, way, nos, train: n.isTrain(x), days: n.dayList[n.days[x]][1], mins: l.length > 1 ? n.minutes(l[0].p, l[0].dep, l.at(-1).p, l.at(-1).arr) : 0, title: v.title, poor: v.runs.every(x => n.conf[x] === 2), tables: new Set(v.tables.map(x => n.tableOf[x])), dep: l[0]?.dep ?? 0, arr: l.at(-1)?.arr ?? 0 };
  });
  const by = new Map(); for (const i of info) for (const p of i.at.keys()) (by.get(p) || by.set(p, []).get(p)).push(i.k);
  const beside = (a, b) => { for (const s of a.nos) { const z = s.lastIndexOf(' '), firm = s.slice(0, z), f = +s.slice(z + 1); if (b.nos.has(`${firm} ${f % 2 ? f + 1 : f - 1}`)) return 1; if (b.nos.has(`${firm} ${f % 2 ? f - 1 : f + 1}`)) return .8; } return 0; };
  const score = (a, b) => {
    const la = a.l, lb = b.l, both = [...a.at.keys()].filter(p => b.at.has(p)); if (both.length < 2) return 0; let up = 0, down = 0, last = -1; for (const p of both) { const z = b.at.get(p); if (last >= 0) z > last ? up++ : down++; last = z; } if (up >= down) return 0;
    const len = Math.max(a.way, b.way, 1), off = mi(la[0].p, lb.at(-1).p) + mi(la.at(-1).p, lb[0].p), ends = 1 - Math.min(1, off / Math.max(20, len)), name = a.title && a.title === b.title ? 1 : a.title && b.title ? -.05 : 0, next = beside(a, b); if (ends < (name > 0 ? .3 : next ? .5 : .6)) return 0;
    const inner = Math.min(la.length, lb.length), firm = [...a.firms].filter(o => b.firms.has(o)).length / Math.min(a.firms.size, b.firms.size), pace = Math.min(a.mins, b.mins) / Math.max(a.mins, b.mins, 1), days = a.days === b.days ? 1 : a.days & b.days ? .5 : 0, turn = 1 - (((b.dep - a.arr) % DAY + DAY) % DAY) / DAY; if (!firm && !(name > 0)) return 0; let line = 0; for (const [o, d] of a.share) line += Math.min(d, b.share.get(o) || 0);      // how much of the way they are trains of the same companies
    let same = 0; for (const t of a.tables) if (b.tables.has(t)) same++;      // a table that prints a train prints its return
    return 4 * ends + 3 * name + 2 * next + both.length / inner + both.length / Math.max(la.length, lb.length) + 1.5 * same / Math.max(a.tables.size, b.tables.size, 1) + Math.max(0, pace) + firm + 1.5 * line + .6 * days + .1 * turn + .3 * (Math.min(la.length, lb.length) / Math.max(la.length, lb.length));
  };
  const signs = V.map(v => `${v.title || ''} ${v.runs}`), pairs = [], known_ = new Set(before?.signs), ids = new Map(signs.map((s, k) => [s, k])); if (before) for (const [s, a, b] of before.pairs) { const x = ids.get(before.signs[a]), y = ids.get(before.signs[b]); if (x !== undefined && y !== undefined) pairs.push([s, x, y]); }
  for (const a of info) {
    if (a.l.length < 2 || a.way < 1 || known_.has(signs[a.k])) continue; const keys = [...new Set([0, .15, .3, .5, .7, .85, 1].map(f => a.l[Math.round(f * (a.l.length - 1))].p))], hit = new Map(); for (const p of keys) for (const k of by.get(p)) if (k !== a.k && info[k].train === a.train) hit.set(k, (hit.get(k) || 0) + 1);
    const l = []; for (const [k, c] of hit) { if (c < 2) continue; const b = info[k], u = b.at.get(a.l[0].p), w = b.at.get(a.l.at(-1).p); if (u !== undefined && w !== undefined && w > u) continue; const s = score(a, b); if (s > 0) l.push([s - (a.poor !== b.poor ? .5 : 0), a.k, k]); }
    l.sort((x, y) => y[0] - x[0]); pairs.push(...l.slice(0, 16)); if (before) for (const [s, x, y] of l.slice(0, 16)) if (known_.has(signs[y])) pairs.push([s, y, x]);
  }
  pairs.sort((x, y) => y[0] - x[0]); const back = V.map(() => -1), own = V.map(() => false);
  for (const [s, a, b] of pairs) if (back[a] < 0 && back[b] < 0) { back[a] = b; back[b] = a; own[a] = own[b] = true; }
  for (const [s, a, b] of pairs) if (back[a] < 0) back[a] = b;
  return { back, own, pairs, signs, info };
}
/**
 * A local to Rumford goes back in the bus that runs on to Lewiston: for each service that nothing else is the return of, the one that goes its way back as part of a longer trip. It passes both ends the other
 * way round, or comes within eight miles of them, or goes back over most of the towns. The company's own before others, and the one that goes the least way farther. -> [service or -1]
 */
export function within(n, { info, back }) {
  const by = new Map(), near = new Map(), mi = (a, b) => n.miles(a, b) ?? 999, known = p => n.places[p].lat !== undefined; for (const i of info) for (const p of i.at.keys()) (by.get(p) || by.set(p, []).get(p)).push(i);
  const around = p => { if (!near.has(p)) near.set(p, known(p) ? [...by.keys()].filter(q => q !== p && known(q) && mi(p, q) < 8) : []); return near.get(p); };
  // stops that no map has, a terminal or a factory gate, are known by their names only
  let all = null; const names = a => {
    if (!all) { all = new Map(); for (const v of n.services) { const at = new Map(); for (const { c } of n.sections(v)[0]?.calls || []) if (n.P[c] >= 0) at.has(n.P[c]) ? 0 : at.set(n.P[c], at.size); for (const p of at.keys()) if (!known(p)) (all.get(p) || all.set(p, []).get(p)).push([v.id, at]); } }
    const l = (n.sections(n.services[a.k])[0]?.calls || []).map(q => n.P[q.c]).filter(p => p >= 0), A = l[0], B = l.at(-1); if (A === undefined || A === B) return -1; let best = null;
    for (const [k, at] of all.get(known(A) ? B : A) || []) if (k !== a.k && info[k].train === a.train && at.get(B) < at.get(A)) { const s = ([...a.firms].some(f => info[k].firms.has(f)) || n.operator(n.services[k].runs[0]) === n.operator(n.services[a.k].runs[0]) ? 3 : 0) - Math.abs(at.size - l.length) / 10; if (s >= 2 && (!best || s > best.s)) best = { s, k }; } return best ? best.k : -1;
  };
  return info.map(a => {
    if (back[a.k] >= 0) return -1; const A = a.l[0]?.p, B = a.l.at(-1)?.p; let best = null; if (a.l.length < 2) return names(a);
    const weigh = (o, i, j, less) => { if (o.train !== a.train || o.k === a.k || i <= j) return; const firm = [...a.firms].some(f => o.firms.has(f)), more = Math.max(0, o.way - a.way), s = (firm ? 3 : 0) - less - more / (a.way + 40) / 3 + (a.days === o.days ? .5 : a.days & o.days ? .3 : 0) - (o.poor && !a.poor ? .5 : 0); if (!best || s > best.s) best = { s, k: o.k }; };
    for (const o of by.get(A) || []) if (o.at.has(B)) weigh(o, o.at.get(A), o.at.get(B), 0);
    if (!best) for (const [p, q] of [...around(B).map(q => [A, q]), ...around(A).map(p => [p, B])]) for (const o of by.get(p) || []) if (o.at.has(q)) weigh(o, o.at.get(p), o.at.get(q), .5);
    if (!best) { const hit = new Map(); for (const q of a.l) for (const o of by.get(q.p) || []) if (o.train === a.train && o.k !== a.k) (hit.get(o) || hit.set(o, []).get(o)).push(q.p); for (const [o, l] of hit) if (l.length > 1 && l.length >= .6 * a.l.length) weigh(o, o.at.get(l[0]), o.at.get(l.at(-1)), 2 - l.length / a.l.length); }
    return best ? best.k : -1;
  });
}

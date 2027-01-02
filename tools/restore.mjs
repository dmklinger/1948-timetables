// What a railroad's own table prints of a train, and no drawing shows: after fill.mjs, before the stretches are given to the trips (share_runs.mjs). The joiner leaves out a run that it cannot fit in, and keeps its column as a source of the train.
// No. 3 of the Southern had Norfolk 7:00 PM and Danville, and none of the 24 towns between; the cars from Coleraine to Duluth were on no page at all.
import { DAY, mod, strip } from '../docs/network.js';
const LEAST = 3, NEAR = 5, WAIT = 180;      // towns in a row that are missing; the minutes by which two tables may differ; those that cars stand where they change trains

/** site: what join_runs.mjs writes; n: a Network of it. Changes site.s and site.w -> how many of each kind */
export function restore(site, n) {
  const tally = { put_between: 0, made_longer: 0, branches_back: 0, trains_back: 0, other_minutes: 0, no_way: 0, stops_back: 0 }, key = (p, t) => p * DAY + mod(t), gap = (a, b) => Math.abs(mod(a - b + DAY / 2) - DAY / 2), miles = (p, q) => n.miles(p, q) ?? 0;
  const drawn = new Map(site.w), steps = l => l.map((v, i) => i ? v - l[i - 1] : v), webs = new Map(), source = new Map(), by = new Map(), back = new Set();
  for (const v of n.services) {
    if (!v?.runs.length || !n.isTrain(v.runs[0])) continue; const raw = drawn.get(v.id), web = raw ? n.drawn(raw, v, web => web.stem = web.lanes[0].nodes) : n.sheet(v);
    const lanes = web.lanes.map((l, i) => ({ kind: raw?.[i][0] ?? 0, day: raw?.[i][7] ?? -1, go: raw?.[i][8], from: l.from, to: l.to, nodes: l.nodes })); webs.set(v.id, { v, lanes, new: false }); for (const x of v.tables) source.set(x, v.id);
    for (const l of lanes) for (const q of l.nodes) for (const t of new Set([q.arr, q.dep])) { const k = key(q.p, t); (by.get(k) || by.set(k, new Set()).get(k)).add(v.id); }
  }
  const calls = x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && n.places[n.P[c]].lat !== undefined) l.push({ c, p: n.P[c], t: n.T[c] }); return l; }, towns = l => new Set(l.map(k => k.p)).size;
  /** The stop of a drawing where a column is at that minute. */
  const stop = (id, k) => { let best = null; for (const l of webs.get(id).lanes) if (!(l.kind & 4)) for (const q of l.nodes) if (q.p === k.p) for (const t of [q.arr, q.dep]) { const d = gap(t, k.t); if (d <= NEAR && !(best && best.d <= d)) best = { q, l, d, t }; } return best; };
  const nodes_ = (part, t0, x, no = '') => { const out = []; for (const k of part) { const t = k.t + t0, o = out.at(-1); if (o?.p === k.p) o.dep = t; else out.push({ c: k.c, p: k.p, arr: t, dep: t }); } out[0].op = out[0].firm = n.operator(x); out[0].no = no || String(n.no[x] || ''); return out; };
  const say = (what, x, l, more = '') => { if (process.env.LOOK) console.log('BACK', what, x, 'p.', n.source(x).page, n.operator(x).slice(0, 14), n.no[x] || '-', n.places[l[0].p].label, '>', n.places[l.at(-1).p].label, l.length, more); };
  const mine_ = (id, nos) => nos.length && String(n.numberOf(webs.get(id).v) || '').match(/\d+/g)?.some(v => nos.includes(v)), ids = k => { const s = new Set(); for (let d = -NEAR; d <= NEAR; d++) for (const id of by.get(key(k.p, k.t + d)) || []) s.add(id); return s; };
  /** Which stops of a column are there: in the train that it is a source of, in one with its number, in one that has most of it, or the next one as well: the cars for New York from Chester on are those of the Pennsylvania. Another train that is in Suffolk at that minute is not this one. */
  const there = (x, l) => { const nos = n.figures(x).map(String), at = l.map(ids), hits = new Map(); for (const s of at) for (const id of s) hits.set(id, (hits.get(id) || 0) + 1); const ok = new Set([...hits].filter(([id, k]) => id === source.get(x) || mine_(id, nos) || k >= .5 * l.length || !nos.length && k > 2).map(([id]) => id)); return at.map((s, i) => [...s].some(id => ok.has(id) || at[i - 1]?.has(id) && l[i - 1].p !== l[i].p || at[i + 1]?.has(id) && l[i + 1].p !== l[i].p)); };
  /** The same town in the drawing, where the train is later than the column says, or has come earlier: it stands there. */
  const stands = (id, k, d) => { let best = null; for (const l of webs.get(id).lanes) if (!(l.kind & 4)) for (const q of l.nodes) if (q.p === k.p) { const w = d > 0 ? mod(q.dep - k.t) : mod(k.t - q.arr); if (w <= WAIT && !(best && best.w <= w)) best = { q, l, w, t: d > 0 ? q.dep - w : q.arr + w }; } return best; };
  const todo = []; for (let x = 0; x < n.printed; x++) {
    if (!n.isTrain(x) || n.conf[x] === 2 || n.tables[n.tableOf[x]][5] & 3 || n.apart_.has(x)) continue; const l = calls(x); if (towns(l) < 2) continue;
    const is = there(x, l); for (let i = 0; i < l.length; i++) { if (is[i]) continue; let j = i; while (j + 1 < l.length && !is[j + 1]) j++; todo.push({ x, l, i, j, size: towns(l.slice(i, j + 1)) }); i = j; } }
  for (const { x, l, i, j, size } of todo.sort((a, b) => b.size - a.size || a.x - b.x)) {
    let part = l.slice(i, j + 1); const ends = !i || j === l.length - 1; if (part.some(k => back.has(key(k.p, k.t) + '|' + n.operator(x))) || size < LEAST && !ends) continue;      // another column has brought it back since
    const nos = n.figures(x).map(String), mine = id => nos.length && String(n.numberOf(webs.get(id).v) || '').match(/\d+/g)?.some(v => nos.includes(v)), before = i ? l[i - 1] : null, after = l[j + 1] || null, own = source.get(x), near = [source.get(x), ...[before, after].flatMap(k => k ? [...by.get(key(k.p, k.t)) || []] : [])].filter(id => id !== undefined && webs.has(id));
    const found = [...new Set(near)].map(id => { const o = { id, a: before && stop(id, before), b: after && stop(id, after), from: before, to: after, part }; if (size < LEAST + 1 || id !== own && !mine(id)) return o; const no = String(n.numberOf(webs.get(id).v) || '');
      if (nos.length > 1 && i <= 1 && after && no !== nos[0] && nos.slice(1).includes(no)) return { ...o, a: null, b: o.b || stands(id, after, 1), part: l.slice(0, j + 1) }; if (nos.length > 1 && j >= l.length - 2 && before && no !== nos.at(-1) && nos.slice(0, -1).includes(no)) return { ...o, b: null, a: o.a || stands(id, before, -1), part: l.slice(i) }; const e = part.at(-1), f = part[0], z = stands(id, e, 1); if (z) { o.b = z; o.to = e; o.part = part.filter(k => k.p !== e.p); } else if (!o.a || !o.b) { const y = stands(id, f, -1); if (y) { o.a = y; o.from = f; o.part = part.filter(k => k.p !== f.p); } } return o; }).filter(o => o.a || o.b).sort((o, u) => (!!u.a + !!u.b) - (!!o.a + !!o.b) || !!mine(u.id) - !!mine(o.id) || (u.id === source.get(x)) - (o.id === source.get(x)))[0];
    if (size < LEAST && !(found && mine(found.id))) continue; if (!found || !mine(found.id) && nos.length && size >= LEAST && (!before || !after) && source.get(x) !== found.id) {
      // it meets nothing here: a train of its own, with its whole column where that is most of it
      if (size < LEAST) continue; const go = 2 * (j - i + 1) > l.length ? l : l.slice(Math.max(0, i - 1), j + 2), id = site.s.length, s = source.get(x); if (s !== undefined) site.s[s][3] = site.s[s][3].filter(y => y !== x);
      site.s.push([n.titleOf[x] || 0, '', [x], [x], -1, [0], []]); const g = [{ kind: 0, day: -1, from: null, to: null, nodes: nodes_(go, 0, x) }]; webs.set(id, { v: { id, runs: [x] }, lanes: g, new: true }); tally.trains_back++; tally.stops_back += part.length; for (const k of part) back.add(key(k.p, k.t) + '|' + n.operator(x)); say('train', x, go); continue; }
    const { id, a, b, from, to } = found; part = found.part; if (!part.length) continue; const web = webs.get(id), has = new Map(); for (const o of web.lanes) for (const q of o.nodes) has.set(q.p, q); const twice = part.filter(k => has.has(k.p)).length;
    // No. 12-10: No. 12 leaves Green Bay at 7:25 and its cars are in No. 10 from Milwaukee, which has the same towns from 7:00 on
    const other = nos.length > 1 && size >= LEAST && (b && !a && String(n.numberOf(web.v)) !== nos[0] || a && !b && String(n.numberOf(web.v)) !== nos.at(-1)) ? a ? nos.at(-1) : nos[0] : '';
    if (2 * twice >= part.length && !other) { tally.other_minutes++; say('minutes', x, part, 'in ' + id); continue; }      // the train has these towns, by another table: doubts
    const base = a ? a.t - from.t : b.t - to.t, t0 = a && b && Math.abs(b.t - to.t - base) > 70 ? null : base; if (t0 === null) { tally.no_way++; say('days', x, part, 'in ' + id); continue; } const put = nodes_(part, t0, x, other), line = o => [o.from, ...o.nodes, o.to];
    // what would be a flight, or a day's wait, is no part of this train
    const fits = (p, t, q, u) => { const m = miles(p, q), w = u - t; return w >= -65 && m <= 85 * (Math.max(w, 0) + 65) / 60 && w <= (size < LEAST ? 90 : 200) + 3 * m; }, leap = Math.max(a ? miles(a.q.p, put[0].p) : 0, b ? miles(put.at(-1).p, b.q.p) : 0); if (a && !fits(a.q.p, a.q.arr, put[0].p, put[0].arr) || b && !fits(put.at(-1).p, put.at(-1).dep, b.q.p, b.q.dep)) { tally.no_way++; say('flight', x, part, 'in ' + id); continue; }
    if (size < LEAST && leap > 100) { tally.no_way++; say('leap', x, part, 'in ' + id); continue; }      // San Francisco below Los Angeles in the column of the Scout, by another line
    if (size < LEAST && !/^[\d-]+[A-Z]?$/.test(String(n.no[x] || ''))) continue;
    const hop = a && b && web.lanes.find(o => { const s = line(o), k = s.indexOf(a.q); return k >= 0 && s[k + 1] === b.q; });
    if (hop) { const k = hop.nodes.indexOf(a.q); delete put[0].op; if (hop.nodes[k + 1]?.op === undefined && k < 0) put[0].op = put[0].firm; hop.nodes.splice(k + 1, 0, ...put); tally.put_between++; say('between', x, put, 'in ' + id); }
    else if (!other && a && !b && !a.l.to && a.l.nodes.at(-1) === a.q && !(a.l.kind & 1) && mine(id)) { if (put[0].firm === a.q.firm) delete put[0].op; a.l.nodes.push(...put); tally.made_longer++; say('longer', x, put, 'in ' + id); }
    else if (!other && b && !a && !b.l.from && b.l.nodes[0] === b.q && !(b.l.kind & 1) && mine(id)) { b.q.op ||= b.q.firm; b.l.nodes.unshift(...put); tally.made_longer++; say('longer', x, put, 'in ' + id); }
    else if (size >= LEAST || mine(id)) { web.lanes.push({ kind: 0, day: -1, from: a?.q || null, to: b?.q || null, nodes: put }); tally.branches_back++; say('branch', x, put, 'in ' + id); } else continue;
    web.changed = true; tally.stops_back += part.length; for (const k of part) back.add(key(k.p, k.t) + '|' + n.operator(x));
  }
  const written = g => { const nodes = g.flatMap(l => l.nodes), at = new Map(nodes.map((q, i) => [q, i])), of = q => at.get(q) ?? -1; return g.map(l => { const o = [l.kind, of(l.from), of(l.to), steps(l.nodes.map(q => q.c)), steps(l.nodes.map(q => q.arr)), l.nodes.map(q => q.dep - q.arr), l.nodes.flatMap((q, j) => q.op || !j && q.firm ? [j, n.ops.indexOf(q.op || q.firm), q.no || ''] : []), l.day]; if (l.go) o.push(l.go); return o; }); };
  for (const [id, { lanes, changed, new: fresh }] of webs) if (changed || fresh) { const w = written(lanes), had = site.w.find(d => d[0] === id); if (had) had[1] = w; else site.w.push([id, w]); }
  return tally;
}

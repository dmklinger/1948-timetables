// The drawing of every train and bus that has branches, the same both ways. What joins on the way out splits off on the way back, at the same town. The two of a pair (returns.mjs) are drawn
// along the same main line. A branch that only one of them has is looked for in the timetables: a train that brings it back, at the junction within a few hours. Where there is none, it is drawn
// neither way, and what runs there is a train of its own. Each of those is listed in work/branches.txt with the reason.
import fs from 'node:fs';
import { DAY, mod, zone } from '../docs/network.js';
import { weave } from '../docs/timetables.js';
/** Where the trains with a name begin and end (terminals.txt): name -> two lists of towns. */
export const TERMINALS = new Map(fs.readFileSync(new URL('terminals.txt', import.meta.url), 'utf8').split(/\r?\n/).filter(l => l && l[0] !== '#').map(l => { const i = l.indexOf(': '); return [l.slice(0, i), l.slice(i + 2).split(' - ').map(s => s.split(' | '))]; }));
const FLIP = { to: 'from', from: 'to', by: 'by', x: 'x' };
/** The arms of a drawing: every lane but the main one, with the way it goes, the town it goes to and the junction. */
export const arms = w => w.lanes.slice(1).filter(l => l.nodes.length).map(l => ({ l, kind: l.from && l.to ? 'by' : l.from ? 'to' : l.to ? 'from' : 'x', far: (l.from && l.to ? l.nodes[l.nodes.length >> 1] : l.from ? l.nodes.at(-1) : l.nodes[0]).p, at: l.from || l.to }));

/**
 * "1-17" from New Orleans to Dallas: the passenger, or his car, rides in No. 1 as far as Houston and in No. 17 from there. The Guide says so by the number. Each of the two trains gets the other
 * as a branch beyond its own line. -> Map of service -> links as Joiner.linksOf() gives them
 */
export function handed(whole) {
  const n = whole, out = new Map(), by = new Map(), m0 = n.start[n.printed];
  for (const v of n.services) if (n.isTrain(v.runs[0])) for (const x of v.runs) for (const y of x < n.printed ? [x] : n.partsOf(x)) for (const f of n.figures(y)) { const k = n.operator(y) + ' ' + f, m = by.get(k) || by.set(k, new Map()).get(k); m.set(x, [v.id, Math.min(m.get(x)?.[1] ?? 9, n.figures(y).length)]); }
  for (let x = 0; x < n.printed; x++) {
    const nos = n.figures(x); if (nos.length < 2 || nos.length > 4 || !n.isTrain(x) || n.conf[x] === 2) continue;
    const stops = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && n.places[n.P[c]].lat !== undefined) stops.push(c);
    const met = (no, not) => [...by.get(n.operator(x) + ' ' + no) || []].filter(([, [k]]) => k !== n.serviceOf[x] && k !== not).map(([r, [k, many]]) => {
      const hits = []; for (const c of stops) for (let q = n.start[r]; q < n.start[r + 1]; q++) if (n.P[q] === n.P[c] && Math.abs((mod(n.T[q]) - mod(n.T[c]) + DAY * 1.5) % DAY - DAY / 2) <= 5) { hits.push([c, q]); break; } return { r, k, many, hits };
    }).filter(o => new Set(o.hits.map(h => n.P[h[0]])).size > 1).sort((a, b) => a.many - b.many || b.hits.length - a.hits.length)[0];      // a train that has the number alone, before one that has it with others
    for (let i = 1; i < nos.length; i++) {
      const B = met(nos[i]), A = B && met(nos[i - 1], B.k); if (!A) continue; const end = A.hits.at(-1)[1], at = n.P[end];
      const on = B.hits.find(h => n.P[h[0]] === at) || (() => { for (let q = n.start[B.r]; q < n.start[B.r + 1]; q++) if (n.P[q] === at) return [0, q]; })(); if (!on) continue;
      const add = (k, link) => { const l = out.get(k) || out.set(k, []).get(k); if (n.miles(link.place, at) > 30 && !l.some(o => o.kind === link.kind && o.place === link.place && o.where === link.where)) l.push(link); };
      const take = (a, b, move) => { const l = []; for (let q = a; q <= b; q++) if (n.P[q] >= 0 && n.P[q] !== at) l.push({ c: q < m0 ? q : n.from[q - m0], t: n.T[q] + move }); return l; }, day = o => n.sections(n.services[o.k]).find(s => s.run === o.r)?.shift || 0;
      const wait = mod(n.T[on[1]] - n.T[end]), tA = n.T[end] + day(A), tB = n.T[on[1]] + day(B); if (wait > 480) continue; const before = take(A.hits[0][1], end, tB - wait - n.T[end]), after = take(on[1], B.hits.at(-1)[1], tA + wait - n.T[on[1]]);
      if (before.length) add(B.k, { kind: 'from', place: n.P[before[0].c], where: at, t: before[0].t, no: nos[i - 1], cars: false, calls: before }); if (after.length) add(A.k, { kind: 'to', place: n.P[after.at(-1).c], where: at, t: after.at(-1).t, no: nos[i], cars: false, calls: after });
    }
  }
  return out;
}

export class Mirrors {
  /** whole: the Joiner with its services; pairs: what returns() made of them; colours: whether to find out whose line each part is, which only the finished drawings need */
  constructor(whole, pairs, colours = false) {
    this.n = whole; this.colours = colours; this.back = pairs.back; this.own = pairs.own; this.webs = new Map(); this.notes = []; this.gone = new Map(); this.longer = new Map(); this.count = {}; this.more = handed(whole);
    this.lines = [new Map(), new Map()]; for (const v of whole.services) for (const x of v.runs) if (whole.conf[x] < 2) { const m = this.lines[+whole.isTrain(x)]; for (let c = whole.start[x]; c < whole.start[x + 1]; c++) if (whole.P[c] >= 0) (m.get(whole.P[c]) || m.set(whole.P[c], []).get(whole.P[c])).push(c); }
  }
  tally(k) { this.count[k] = (this.count[k] || 0) + 1; }
  near(p, q, most = 14) { return p === q || p >= 0 && q >= 0 && (this.n.miles(p, q) ?? 99) < most; }
  label(p) { return this.n.places[p]?.label || '?'; }
  called(k) { const n = this.n, v = n.services[k], m = this.webs.get(k)?.lanes[0].nodes || n.stopsOf(v); return `${v.title || (n.isTrain(v.runs[0]) ? 'Train ' : 'Bus ') + (n.no[v.runs[0]] || '-')} ${this.label(m[0].p)} > ${this.label(m.at(-1).p)}`; }
  /** No train covers 190 miles in an hour and three quarters: a link read from such a table is two trains side by side. A lost day is another matter. */
  real(l) {
    const n = this.n, own = new Set(l.calls.map(k => k.c)), on = p => p >= 0 && n.places[p].lat !== undefined; return ![...new Set(l.calls.map(k => n.tripOf[k.c]))].some(x => {
      const v = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (on(n.P[c]) && (own.has(c) || n.P[c] === l.where)) v.push(c);
      return v.some((c, i) => { if (!i) return false; const a = v[i - 1], m = n.miles(n.P[a], n.P[c]), t = n.minutes(n.P[a], n.T[a], n.P[c], n.T[c]); return m > 20 + 75 * Math.max(0, t) / 60 && (m > 20 + 75 * (t + DAY) / 60 || m / ((t + DAY) / 60) < 20); });
    });
  }
  /** The drawing of service k as its own tables have it. */
  web(k) {
    if (this.webs.has(k)) return this.webs.get(k); const n = this.n, v = n.services[k], own = n.sections(v), links = [...n.linksOf(v).filter(l => l.calls && (this.real(l) || !this.tally('too fast to be one train'))), ...(this.more.get(k) || [])];
    for (const l of links) { const r = this.train(l, k, own); if (r) Object.assign(l, r); } for (const l of links) { const f = n.filled(l.calls.map(q => ({ ...q }))).filter(q => n.P[q.c] !== l.where && n.places[n.P[q.c]]?.lat !== undefined); if (f.length > l.calls.length) l.calls = f; } const w = n.web(own, this.colours, links); for (const l of w.lanes) { let no = ''; for (const q of l.nodes) { q.firm ??= n.operator(q.x); if (q.op) no = q.no; q.own = no; } }
    this.webs.set(k, w); return w;
  }
  /**
   * "Ar. Dallas 6:55 AM", under a train that stands in Houston at 7:55 PM: the table gives only where the cars or the connection end up. The train that takes them leaves the junction within eight hours, and is
   * there at the same minute. It lends the branch its stops, and its last ones if it ends just beyond (Fort Worth). -> what changes in the link, or null
   */
  train(l, k, own) {
    const n = this.n, m0 = n.start[n.printed], onward = l.kind === 'to', towns = new Set(l.calls.map(q => n.P[q.c])); if (l.kind !== 'to' && l.kind !== 'from' || towns.size > 2 || !(n.miles(l.where, l.place) > 60)) return null;
    const here = own.flatMap(s => s.calls).filter(q => n.P[q.c] === l.where).map(q => q.t); if (!here.length) return null; const t0 = onward ? Math.min(...here) : Math.max(...here); let best = null;
    for (const c of this.lines[1].get(l.where) || []) {
      const x = n.tripOf[c]; if (n.serviceOf[x] === k || !n.isRun[x]) continue; const wait = mod(onward ? n.T[c] - t0 : t0 - n.T[c]); if (wait > 480) continue;
      let j = -1; if (onward) { for (let i = c + 1; i < n.start[x + 1] && j < 0; i++) if (n.P[i] === l.place) j = i; } else for (let i = c - 1; i >= n.start[x] && j < 0; i--) if (n.P[i] === l.place) j = i;
      if (j < 0 || Math.min(mod(n.T[j] - l.t), mod(l.t - n.T[j])) > 3) continue; const stops = new Set(n.P.subarray(Math.min(c, j), Math.max(c, j) + 1)).size; if (stops > 3 && (!best || stops > best.stops)) best = { stops, c, j, x };
    }
    if (!best) return this.numbered(l, k, t0); const { c, j, x } = best, end = onward ? n.start[x + 1] - 1 : n.start[x]; let last = j; if (Math.abs(end - j) <= 4 && n.miles(n.P[j], n.P[end]) <= 60) last = end;
    const calls = []; for (let i = Math.min(c, last); i <= Math.max(c, last); i++) if (n.P[i] >= 0 && n.P[i] !== l.where) calls.push({ c: i < m0 ? i : n.from[i - m0], t: n.T[i] + l.t - n.T[j] }); this.tally('stops of the train that takes the cars');
    // what its own table has beyond the end of that train: from Olympia by the branch to East Olympia, where the train to Portland takes the cars
    const got = new Set(calls.map(q => n.P[q.c])), edge = calls.length ? onward ? calls.at(-1).t : calls[0].t : 0, rest = l.calls.filter(q => n.P[q.c] !== l.where && !got.has(n.P[q.c]) && (onward ? q.t >= edge : q.t <= edge)); if (calls.length && rest.length) { const all = onward ? [...calls, ...rest] : [...rest, ...calls], e = onward ? all.at(-1) : all[0]; return { calls: all, place: n.P[e.c], t: e.t }; }
    return { calls, place: n.P[last], t: n.T[last] + l.t - n.T[j] };
  }
  /** The same by the number, when the table of that train leaves out the town itself, because its main part goes elsewhere: the Owl to Fort Worth, with cars for Dallas from Ennis. */
  numbered(l, k, t0) {
    const n = this.n, m0 = n.start[n.printed], onward = l.kind === 'to'; if (!l.no) return null; let best = null;
    for (const c of this.lines[1].get(l.where) || []) {
      const x = n.tripOf[c]; if (n.serviceOf[x] === k || !n.isRun[x] || !n.figures(x).includes(String(l.no))) continue; const wait = mod(onward ? n.T[c] - t0 : t0 - n.T[c]); if (wait > 480) continue;
      const move = (onward ? t0 + wait : t0 - wait) - n.T[c], stops = []; for (let i = onward ? c + 1 : c - 1; onward ? i < n.start[x + 1] : i >= n.start[x]; i += onward ? 1 : -1) { const t = n.T[i] + move; if (onward ? t >= l.t : t <= l.t) break; if (n.P[i] >= 0 && n.P[i] !== l.where) stops.push({ c: i < m0 ? i : n.from[i - m0], t }); }
      if (new Set(stops.map(q => n.P[q.c])).size < 3) continue; const last = stops.at(-1), m = n.miles(n.P[last.c], l.place); if (m > .5 * n.miles(l.where, l.place) || m > 10 + 70 * Math.abs(l.t - last.t) / 60) continue; if (!best || stops.length > best.length) best = stops;
    }
    if (!best) return null; this.tally('stops of the train with the number'); return { calls: onward ? [...best, ...l.calls] : [...l.calls, ...best.reverse()] };
  }
  move(lane, nodes) { lane.nodes = nodes; for (const q of nodes) q.lane = lane; }
  /** Branches that only repeat a part of another branch of the same train, at the same times: from East Olympia to Portland, where the cars from Seattle call at East Olympia too. They go, and with them what the way back has in their place. */
  repeated() {
    const n = this.n, off = (t, u) => Math.abs(mod(t - u + 720) - 720);
    const twin = (w, l) => { const o = l && w && arms(w).filter(b => b.kind === FLIP[l.kind] && this.near(b.far, l.far, 14)), here = o && o.filter(b => this.near(b.at?.p ?? -1, l.at?.p ?? -1)); if (here?.length) return here.sort((a, b) => a.l.nodes.length - b.l.nodes.length)[0].l; return o?.length ? o.sort((a, b) => a.l.nodes.length - b.l.nodes.length)[0].l : null; }, own = l => [...(l.from ? [l.from] : []), ...l.nodes, ...(l.to ? [l.to] : [])], dead = new Set();
    const within = (w, l) => w.lanes.slice(1).find(o => { if (o === l || dead.has(o) || !l.nodes.length || own(o).length < own(l).length) return false; const at = new Map(own(o).map(q => [q.p, q])), there = q => { const r = at.get(q.p); return r && (off(r.arr, q.arr) <= 5 || off(r.dep, q.dep) <= 5); }; return there(l.nodes[0]) && there(l.nodes.at(-1)) && l.nodes.filter(q => !there(q)).length <= .1 * l.nodes.length && [l.from, l.to].filter(q => q && !at.has(q.p)).length <= +!!(l.from && l.to); });      // one that begins and ends on the train may leave it a town farther on
    // one or two stops that are the ends of fuller branches: "San Francisco 10:30" of a summary, straight to Los Angeles, beside the cars of 10:30 by Bakersfield
    const same = (q, r) => q.p === r.p && (mod(r.arr) === mod(q.arr) || mod(r.dep) === mod(q.dep)), bit = (w, l) => l.nodes.length < 3 && l.nodes.every(q => w.lanes.some(o => o !== l && !dead.has(o) && o.nodes.length > 2 && (same(q, o.nodes[0]) || same(q, o.nodes.at(-1)))));
    for (const w of this.webs.values()) for (const l of w.lanes.slice(1)) { const q = [l.from, l.to].find(q => q && l.nodes.length && l.nodes.every(o => o.p === q.p)); if (!q) continue; dead.add(l); this.tally('no way at all'); for (const o of w.lanes) for (const e of ['from', 'to']) if (l.nodes.includes(o[e])) o[e] = q; }      // from San Antonio to San Antonio, half an hour later: the other station
    for (const w of this.webs.values()) for (const { l } of arms(w)) if (bit(w, l) && !w.lanes.some(o => l.nodes.includes(o.from) || l.nodes.includes(o.to))) { dead.add(l); this.tally('ends of other branches'); }
    // the same cars twice, as two companies print them: from Seattle at 12:01 and at 12:25. The tables of the train's own company are right; and what they print in two parts, Seattle and Tacoma here and the towns from East Olympia there, is one line
    const op = q => n.operator(n.source_(q.cs[0])), hung = (w, l) => w.lanes.some(o => l.nodes.includes(o.from) || l.nodes.includes(o.to));
    for (const w of this.webs.values()) {
      if (!w.lanes[0]?.nodes.length) continue; const by = new Map(); for (const q of w.lanes[0].nodes) by.set(op(q), (by.get(op(q)) || 0) + 1); const beside = a => arms(w).filter(b => b.l !== a.l && !dead.has(b.l) && b.kind === a.kind && b.kind !== 'by' && a.at && b.at && b.at.p === a.at.p && b.l.beyond === a.l.beyond);
      for (const a of arms(w)) { if (dead.has(a.l) || a.l.nodes.length > 3 || hung(w, a.l)) continue; const there = b => a.l.nodes.every(q => b.l.nodes.some(r => r.p === q.p && off(q.dep, r.dep) <= 30)), o = arms(w).find(b => b.l !== a.l && !dead.has(b.l) && b.kind === a.kind && a.at && b.l.nodes.length > a.l.nodes.length && b.l.nodes.some(r => r.p === a.at.p && off(r.dep, a.at.dep) <= 30) && there(b)) || beside(a).find(b => there(b) && (b.l.nodes.length > a.l.nodes.length || (by.get(op(b.l.nodes[0])) || 0) > (by.get(op(a.l.nodes[0])) || 0))); if (o) { dead.add(a.l); this.tally('the same cars in another table'); } }
      for (const a of arms(w)) {
        if (dead.has(a.l) || a.l.nodes.length > 3 || hung(w, a.l)) continue; const to = a.kind === 'from', tip = l => to ? l[0] : l.at(-1), end = a.l.nodes[to ? a.l.nodes.length - 1 : 0];
        const o = beside(a).find(b => { const f = tip(b.l.nodes), d = n.miles(end.p, f.p), g = to ? n.minutes(end.p, end.dep, f.p, f.arr) : n.minutes(f.p, f.dep, end.p, end.arr); return !b.l.nodes.some(q => a.l.nodes.some(r => r.p === q.p)) && d > 0 && g > 0 && g < 6 * d + 30 && 60 * d <= 85 * g && d + n.miles(f.p, a.at.p) <= 1.2 * n.miles(end.p, a.at.p); }); if (!o) continue;
        this.move(o.l, to ? [...a.l.nodes, ...o.l.nodes] : [...o.l.nodes, ...a.l.nodes]); dead.add(a.l); this.tally('one line in two tables');
      }
    }
    for (const [k, w] of this.webs) for (const a of arms(w)) {
      if (dead.has(a.l) || w.lanes.some(l => l.nodes.some(q => q.lane === a.l && w.lanes.some(o => o.from === q || o.to === q))) || !within(w, a.l)) continue; const r = this.own[k] ? this.webs.get(this.back[k]) : null, b = twin(r, a); if (b && !within(r, b) && b.nodes.length > 3) continue;
      dead.add(a.l); if (b) dead.add(b); this.tally('repeats another branch');
    }
    for (const w of this.webs.values()) w.lanes = w.lanes.filter(l => !dead.has(l));
    // a short one whose partner went here has nothing left that comes back: the local from Hempstead to Houston, beside the cars from Austin
    for (const [k, w] of this.webs) if (this.own[k]) for (const a of arms(w)) if (a.l.beyond && a.at && a.kind !== 'by' && !hung(w, a.l) && n.miles(a.far, a.at.p) < 60 && !arms(this.webs.get(this.back[k])).some(b => b.kind === FLIP[a.kind] && this.near(b.far, a.far))) { w.lanes = w.lanes.filter(l => l !== a.l); this.tally('nothing is left that comes back'); }
    for (const w of this.webs.values()) { this.once(w); this.clock(w); }
  }
  /**
   * A way is drawn once. Two lines of a drawing that call at the same towns at the same minutes are the same cars from the first of these towns to the last: the Pullmans from Memphis and those from Kansas City are in one train from Birmingham on.
   * The lesser line goes there only as far as it is alone, and joins the other or leaves it where they meet.
   */
  once(w) {
    const off = (t, u) => Math.abs(mod(t - u + 720) - 720), same = (q, r) => q.p === r.p && (off(q.arr, r.arr) <= 2 || off(q.dep, r.dep) <= 2), rank = l => !!l.beyond * 1000 - l.nodes.length, done = [w.lanes[0]]; if (!w.lanes[0]?.nodes.length) return;
    for (const todo = w.lanes.slice(1).sort((a, b) => rank(a) - rank(b)); todo.length;) {
      const l = todo.shift(), N = l.nodes; let best = []; for (const m of done) for (let i = 0; i < N.length; i++) {      // [a stop of this line, the same one of the other], one after the other on both
        const run = []; for (let k = i, j = 0; k < N.length; k++) { const z = m.nodes.findIndex((r, z) => z >= j && same(N[k], r)); if (z >= 0) { run.push([N[k], m.nodes[z]]); j = z + 1; } else if (m.nodes.some(r => r.p === N[k].p)) break; } if (run.length > best.length) best = run; if (run.length > 1) i = N.indexOf(run.at(-1)[0]);
      }
      const at = new Map(best), [a, b] = [N.indexOf(best[0]?.[0]), N.indexOf(best.at(-1)?.[0])], only = N.slice(a, b + 1).filter(q => !at.has(q)); if (new Set(best.map(([q]) => q.p)).size < 2 || only.length > best.length) { done.push(l); continue; }
      let had = null; for (const q of N.slice(a, b + 1)) {      // a stop that only this line has: the other one has it too, if it has none of its own there
        if (at.has(q)) { had = at.get(q); continue; } const m = had.lane, i = m.nodes.indexOf(had), next = at.get(N.slice(N.indexOf(q)).find(o => best.some(([r]) => r === o))); if (m.nodes[i + 1] !== next) { at.set(q, had); continue; } m.nodes.splice(i + 1, 0, q); q.lane = m; at.set(q, q); had = q;
      }
      const parts = [{ ...l, nodes: N.slice(0, a), to: best[0][1] }, { ...l, nodes: N.slice(b + 1), from: best.at(-1)[1] }].filter(o => o.nodes.length); for (const o of parts) this.move(o, o.nodes);
      w.lanes.splice(w.lanes.indexOf(l), 1, ...parts); todo.unshift(...parts); for (const o of [...w.lanes, ...todo]) for (const e of ['from', 'to']) if (at.has(o[e])) o[e] = at.get(o[e]); this.tally('drawn once');
    }
  }
  /** One clock for a drawing: every line goes on from the one it hangs on within a day, unless it is a leap over half the country. The tables give hours and not days, and what was put together of several may be a day late, or early. */
  clock(w) {
    const n = this.n, shift = (l, k) => { for (const q of l) for (const e of ['arr', 'dep', 'u', 'v']) if (q[e] !== undefined) q[e] += k; }, days = (lo, hi, p, q) => lo < -240 ? DAY * Math.ceil((-62 - lo) / DAY) : hi >= DAY && (n.miles(p, q) ?? 0) < 500 ? -DAY * Math.floor(hi / DAY) : 0;
    for (const { nodes: N } of w.lanes) N.forEach((q, i) => { const a = N[i - 1], k = a ? days(q.arr - a.dep, q.arr - a.dep, a.p, q.p) : 0; if (k) shift(N.slice(i), k); if (q.dep - q.arr >= DAY) { const k = -DAY * Math.floor((q.dep - q.arr) / DAY); q.dep += k; if (q.v !== undefined) q.v += k; shift(N.slice(i + 1), k); } });
    const tied = new Set(w.lanes.slice(0, 1)); for (let more = true; more;) { more = false; for (const l of w.lanes) { if (tied.has(l) || !l.nodes.length) continue; const [a, z, f, t] = [l.nodes[0], l.nodes.at(-1), tied.has(l.from?.lane) ? l.from : null, tied.has(l.to?.lane) ? l.to : null]; if (!f && !t) continue;
      const k = f ? days(a.arr - f.arr, a.arr - f.dep, f.p, a.p) : -days(t.dep - z.dep, t.arr - z.arr, z.p, t.p); if (k) shift(l.nodes, k); tied.add(l); more = true; } }
  }
  /** Another way through the drawing as its main line: from the start of the lane `a` (or of the main line) to the end of the lane `b`. */
  turn(w, a, b) {
    const main = w.lanes[0]; if (b) { const i = main.nodes.indexOf(b.from), rest = main.nodes.slice(i + 1), own = b.nodes; this.move(main, [...main.nodes.slice(0, i + 1), ...own]); this.move(b, rest); }
    if (a) { const i = main.nodes.indexOf(a.to), rest = main.nodes.slice(0, i), own = a.nodes; this.move(main, [...own, ...main.nodes.slice(i)]); this.move(a, rest); } w.lanes = w.lanes.filter(l => l.nodes.length);
  }
  /** Of two ways round, the main line is the one that the train takes when it comes back: the Viking from Dakota to Camp Douglas by Minneapolis, and not by Lewiston, where the table has more stations. */
  round(w, o) {
    const has = new Set(o.lanes[0].nodes.map(q => q.p)), share = l => l.length ? l.filter(q => has.has(q.p)).length / l.length : 0, m = w.lanes[0];
    for (const l of w.lanes.slice(1)) {
      if (l.beyond || l.nodes.length < 3 || l.from?.lane !== m || l.to?.lane !== m) continue; const i = m.nodes.indexOf(l.from), j = m.nodes.indexOf(l.to), mid = m.nodes.slice(i + 1, j), own = l.nodes; if (j <= i || share(own) < share(mid) + .4) continue;
      this.move(m, [...m.nodes.slice(0, i + 1), ...own, ...m.nodes.slice(j)]); this.move(l, mid); this.tally('the way round that comes back');
    }
    w.lanes = w.lanes.filter(l => l.nodes.length);
  }
  /**
   * The main lines of a pair: of all the ways through the two drawings that are each other's mirror, the longest. grow: only what goes on from the ends of the main line. In the finished drawing a branch
   * that was brought back may do so: Chicago to Portland instead of Cheyenne to Portland.
   */
  align(v, r, grow = false) {
    if (!grow && this.own[v] && this.back[v] === r) { this.round(this.web(v), this.web(r)); this.round(this.web(r), this.web(v)); } const n = this.n, ways = w => {
      const m = w.lanes[0], hung = f => w.lanes.slice(1).filter(l => !l.beyond && f(l)); const ins = [[null, m.nodes[0], 0], ...hung(l => !l.from && l.to?.lane === m).map(l => [l, l.nodes[0], m.nodes.indexOf(l.to)])], outs = [[null, m.nodes.at(-1), m.nodes.length - 1], ...hung(l => !l.to && l.from?.lane === m).map(l => [l, l.nodes.at(-1), m.nodes.indexOf(l.from)])];
      return ins.filter(a => !grow || !a[2]).flatMap(a => outs.filter(b => b[2] >= a[2] && (!grow || b[2] === m.nodes.length - 1)).map(b => ({ a: a[0], b: b[0], p: a[1].p, q: b[1].p })));
    }, A = this.web(v), B = this.web(r); let best = null;
    const its = ways(B).filter(y => this.own[v] && this.back[v] === r || !y.a && !y.b);      // a train that only borrows the return of another leaves that one's drawing as it is
    for (const x of ways(A)) for (const y of its) if (this.near(x.p, y.q, 20) && this.near(x.q, y.p, 20)) { const s = n.miles(x.p, x.q) + (x.a || x.b ? 0 : 25) + (y.a || y.b ? 0 : 25); if (!best || s > best.s) best = { s, x, y }; }
    // but no branch takes the place of a longer way that both have already: the Sunnyland from Birmingham to St. Louis, not from Caruthersville
    if (!best) return; if (best.x.a || best.x.b || best.y.a || best.y.b) { const M = new Set(B.lanes[0].nodes.map(q => q.p)), on = A.lanes[0].nodes.filter(q => M.has(q.p)); if (on.length > 5 && n.miles(on[0].p, on.at(-1).p) > n.miles(best.x.p, best.x.q) + 25) return; }
    // nor the cars of another train the place of the train's own line: No. 187 goes to Sarasota, and its cars for St. Petersburg go there with No. 91
    const its_ = (w, { a, b }) => [a && [a, w.lanes[0].nodes.slice(0, w.lanes[0].nodes.indexOf(a.to))], b && [b, w.lanes[0].nodes.slice(w.lanes[0].nodes.indexOf(b.from) + 1)]].some(l => l && l[1].length > 1 && this.own_way(w, l[1]) && !this.own_way(w, l[0].nodes, l[1])); if (its_(A, best.x) || its_(B, best.y)) return;
    if (best.x.a || best.x.b) this.turn(A, best.x.a, best.x.b); if (best.y.a || best.y.b) this.turn(B, best.y.a, best.y.b);
  }
  /** A ride between the towns near `far` and the junction `at` (a node of a drawing), coming in before the train leaves there, or going out after it arrives. took: how long it may be expected to take. No train of another name: the Southland does not come from Chicago as the Seminole. */
  ride(far, at, coming, took, like, not, most = 120) {
    const n = this.n, t = coming ? at.dep : at.arr, days = x => n.dayName(x) === 'Not given' ? 127 : n.dayList[n.days[x]][1], own = days(at.x); let best = null; for (const c of this.lines[+n.isTrain(at.x)].get(at.p) || []) {
      const x = n.tripOf[c]; if (n.serviceOf[x] === not || !(days(x) & own)) continue; const wait = mod(coming ? t - n.T[c] : n.T[c] - t); if (wait > most) continue;
      let j = -1; if (coming) { for (let i = n.start[x]; i < c && j < 0; i++) if (this.near(n.P[i], far)) j = i; } else for (let i = n.start[x + 1] - 1; i > c && j < 0; i--) if (this.near(n.P[i], far)) j = i; if (j < 0) continue;
      const ride = coming ? n.minutes(n.P[j], n.T[j], at.p, n.T[c]) : n.minutes(at.p, n.T[c], n.P[j], n.T[j]); if (ride > 1.6 * took + 60 || ride < .5 * took - 45 || ride <= 0) continue; const firm = n.companies(x).some(o => like.firms.has(o)), on = y => like.pages.has(n.source(y).page), has = (y, f) => { for (let i = n.start[y]; i < n.start[y + 1]; i++) if (f(n.P[i])) return true; return false; };
      // a train of several sections does not say which of them a table shows: the one that has both towns
      const listed = n.tablesOf(x).some(on) || (n.service(x)?.tables || []).some(y => on(y) && has(y, p => p === at.p) && has(y, p => this.near(p, far))); if (!listed && !firm) continue;      // the same minutes alone make no train: No. 24 of the Gulf, Mobile and Ohio begins in Springfield, and does not come there as one of the Illinois Terminal
      const next = n.figures(x).some(f => like.nos.has(+f % 2 ? +f + 1 : f - 1)), kin = this.kin(x, like) || !this.apart(x, at); if (!kin || n.title(x) && like.names.size && !like.names.has(n.title(x))) continue; const bare = n.miles(at.p, far) > 80 && new Set(n.P.subarray(Math.min(c, j), Math.max(c, j) + 1)).size < 4, score = wait + Math.abs(ride - took) / 2 + (bare ? 240 : 0) - (firm ? 60 : 0) - (next ? 60 : 0) - (listed ? 30 : 0) + (own & ~days(x) ? 40 : 0); if (!best || score < best.score) best = { score, wait, c, j, x };
    } return best;
  }
  /**
   * Whether the train of a column can be the way back of the trains `like`: it has their name, the number beside theirs or the same one, or it is their return, or a table that gives no number at all. If not, it may only
   * be a train that another railroad hands over (`apart`): the Daylight, No. 19, does not begin with the first miles of No. 7.
   */
  kin(x, like) {
    const n = this.n, nos = [...new Set(n.tablesOf(x).concat(x).flatMap(y => n.figures(y)))]; return !nos.length || nos.some(f => like.nos.has(+f) || like.nos.has(+f % 2 ? +f + 1 : f - 1)) || !!n.title(x) && like.names.has(n.title(x)) || like.its.some(k => this.back[k] === n.serviceOf[x]);
  }
  /** Whether a run and the train at the node `at` are two trains of one railroad: some company gives both a number in that town, and no company gives them the same. Where another railroad takes a train over, it may have any number. */
  apart(x, at) {
    const n = this.n, m0 = n.start[n.printed], of = cs => { const m = new Map(); for (const c of cs) { const q = c < m0 ? c : n.from[c - m0], y = n.tripOf[q], o = n.operator(y), no = n.legNo(q); for (const f of no ? [no] : n.figures(y)) (m.get(o) || m.set(o, new Set()).get(o)).add(String(f)); } return m; };
    const there = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] === at.p) there.push(c); for (const y of n.tablesOf(x)) for (let c = n.start[y]; c < n.start[y + 1]; c++) if (n.P[c] === at.p) there.push(c);
    const a = of(there), b = of(at.cs), both = [...a.keys()].filter(o => b.has(o)); return both.length > 0 && !both.some(o => [...a.get(o)].some(f => b.get(o).has(f)));
  }
  /** The stops of a ride on the clock of a drawing that has it at the junction `wait` minutes before or after t: as calls of a run, without the junction itself. */
  calls({ c, j, x, wait }, t, coming) {
    const n = this.n, m0 = n.start[n.printed], move = (coming ? t - wait : t + wait) - n.T[c], l = []; for (let k = Math.min(c, j); k <= Math.max(c, j); k++) if (n.P[k] !== n.P[c]) { const q = k < m0 ? k : n.from[k - m0]; l.push({ c: q, t: n.T[k] + move, x: n.tripOf[q] }); } return l;
  }
  nodes(calls, lane) {
    if (!calls.length) return []; const n = this.n, out = []; for (const { c, t } of n.filled(calls)) { const p = n.P[c]; if (p < 0 || n.places[p].lat === undefined) continue; const u = t + 60 * (zone[n.places[p].state] ?? 1), last = out.at(-1); if (last?.p === p) { last.cs.push(c); last.dep = t; last.v = u; continue; } const x = n.tripOf[c]; out.push({ p, c, cs: [c], u, v: u, arr: t, dep: t, x, firm: n.operator(x), own: n.figures(x).length === 1 ? n.figures(x)[0] : '', lane }); } return out;
  }
  like(nodes) { const n = this.n, xs = [...new Set(nodes.flatMap(q => [q.x, ...q.cs.map(c => n.tripOf[c])]))]; return { firms: new Set(nodes.map(q => q.firm)), nos: new Set(xs.flatMap(x => n.figures(x)).map(Number)), names: new Set(xs.map(x => n.title(x)).filter(Boolean)), its: [...new Set(xs.map(x => n.serviceOf[x]))].filter(k => k >= 0), pages: new Set(xs.map(x => n.source(x).page)) }; }
  /**
   * Is this stretch of the main line the train itself, by the columns that have its number there? Then it is not cut to the measure of the return, which lacks it for a fault of its own: No. 407 runs from Cleveland to St. Louis, though the
   * train back is put together from Bellefontaine only.
   */
  own_way(w, part, less = part) {
    const n = this.n, m0 = n.start[n.printed], at = q => new Set((q.cs.length ? q.cs : [q.c]).map(c => n.trainAt?.[c < m0 ? c : n.from[c - m0]] || 0).filter(Boolean)), rest = w.lanes[0].nodes.filter(q => !less.includes(q)), by = new Map(); for (const q of rest) for (const z of at(q)) by.set(z, (by.get(z) || 0) + 1);
    const [z, k] = [...by].sort((a, b) => b[1] - a[1])[0] || [0, 0]; return k >= .5 * rest.length && part.filter(q => at(q).has(z)).length >= .8 * part.length;
  }
  /**
   * Main lines that do not end in the same towns. Where one only goes on from the end of the other, the train on from there belongs to the other as well, if there is one within two hours. Where both go on
   * from a town they share, to different places, what is beyond that town is a branch of each.
   */
  extend(v, r) {
    const A = this.web(v), B = this.web(r), n = this.n; for (const [long, short, kl, ks] of [[A, B, v, r], [B, A, r, v]]) for (const head of [true, false]) {      // head: long begins farther out than short ends
      const L = long.lanes[0].nodes, S = short.lanes[0].nodes, far = head ? L[0] : L.at(-1), end = head ? S.at(-1) : S[0]; if (this.near(far.p, end.p, 20) || S.some(q => this.near(q.p, far.p))) continue; const i = L.findIndex(q => q.p === end.p);
      if (i < 0) {      // both go on: at the last town they share, the line parts
        const has = new Set(S.map(q => q.p)), z = head ? L.findIndex(q => has.has(q.p)) : L.findLastIndex(q => has.has(q.p)); if (z < 0) continue; const cut = (w, k, from) => { const m = w.lanes[0], at = m.nodes.findIndex(q => q.p === L[z].p), on = from ? m.nodes.slice(0, at) : m.nodes.slice(at + 1); if (!on.length || m.nodes.length - on.length < 2 || this.own_way(w, on)) return; const lane = { from: from ? null : m.nodes[at], to: from ? m.nodes[at] : null }; this.move(m, from ? m.nodes.slice(at) : m.nodes.slice(0, at + 1)); this.move(lane, on); w.lanes.push(lane); };
        cut(short, ks, !head); cut(long, kl, head); this.tally('ends that part'); continue;
      }
      const part = head ? L.slice(0, i + 1) : L.slice(i); if (part.length < 2) continue;
      const back = p => { const l = head ? part.slice(part.findIndex(q => q.p === p)) : part.slice(0, part.findIndex(q => q.p === p) + 1); if (l.length < 2) return null; const r = this.ride(p, end, !head, n.minutes(l[0].p, l[0].dep, l.at(-1).p, l.at(-1).arr), this.like(l), ks); return r && r.wait <= 120 ? r : null; };
      const out = head ? part.slice().reverse() : part, trim = own => { const z = L.indexOf(own), lane = { from: head ? null : own, to: head ? own : null, beyond: false }, on = head ? L.slice(0, z) : L.slice(z + 1); if (this.own_way(long, on)) return; this.move(long.lanes[0], head ? L.slice(z) : L.slice(0, z + 1)); this.move(lane, on); this.lose(kl, lane); this.tally('end cut off'); this.notes.push(`${this.called(kl)}: ${head ? 'from' : 'to'} ${this.label(far.p)} it is another train`); };
      const own_ = this.printed(ks, [far.p], !head); if (own_) { this.lengthen(ks, own_, !head, 'column of the train itself that goes on'); continue; }      // the table of the other way prints it too
      const known = this.terminals(kl), city = known?.[head ? 0 : 1].some(p => this.near(p, far.p, 6)) ? null : this.connection(out, kl); if (city) { trim(city); if (city.p === end.p) continue; } let ride = back((city || far).p);
      if (!ride) { const own = city || (known?.[head ? 0 : 1].some(p => this.near(p, far.p, 6)) ? far : this.reaches(out, L, n.services[kl].title)); if (!city && own !== far) { trim(own); if (own.p === end.p) continue; ride = back(own.p); }
        if (!ride) { this.tally('end not brought back'); this.notes.push(`${this.called(kl)}: ${head ? 'comes from' : 'goes on to'} ${this.label(own.p)}, the way back ${head ? 'ends' : 'begins'} at ${this.label(end.p)}`); continue; } }
      const more = this.calls(ride, head ? end.arr : end.dep, !head); if (!more.length) continue; const l = this.longer.get(ks) || this.longer.set(ks, { before: [], after: [], rides: [] }).get(ks); l[head ? 'after' : 'before'] = more; l.rides.push(ride.x); this.tally('end brought back');
    }
  }
  /** Where the train k begins and ends, as terminals.txt has it: [[towns], [towns]] in the order it runs, or null. */
  terminals(k) {
    const n = this.n, v = n.services[k], t = v.title && TERMINALS.get(v.title); if (!t || !n.isTrain(v.runs[0])) return null; this.ids ??= new Map(n.places.map(p => [p.label, p.id])); const [a, b] = t.map(l => l.map(x => this.ids.get(x)).filter(p => p !== undefined)); if (!a.length || !b.length) return null;
    const m = this.web(k).lanes[0].nodes, far = (p, l) => Math.min(...l.map(q => n.miles(p, q) ?? 1e4)), s = far(m[0].p, a) + far(m.at(-1).p, b), o = far(m[0].p, b) + far(m.at(-1).p, a); return s <= o ? [a, b] : [b, a];
  }
  /** Where a line of stops has the first it can of the towns l, or -1. Norwood and Covington, a few miles from Cincinnati, stand for it only where the train does not call at Cincinnati itself. */
  stands(nodes, l, last) { for (const p of l) { const is = f => last ? nodes.findLastIndex(f) : nodes.findIndex(f), i = is(q => q.p === p); if (i >= 0) return i; const j = is(q => this.near(q.p, p, 6)); if (j >= 0) return j; } return -1; }
  /** The way through a drawing that has both terminals, those named first before the others: { s: how good, a, b: the branches it comes in and goes out by, by: the branches that these are on where they are not on the main line, as Laredo is on that of San Antonio }. cars: by its through cars as well. */
  through(w, ends, cars = false) {
    const m = w.lanes[0], arms_ = w.lanes.slice(1).filter(l => l.nodes.length && (cars || !l.beyond)), to_ = l => !l.from && l.to?.lane, from_ = l => !l.to && l.from?.lane, reach = side => { const one = arms_.filter(l => side(l) === m); return [[null], ...one.map(l => [l]), ...arms_.filter(l => one.includes(side(l))).map(l => [l, side(l)])]; }; let best = null;
    for (const [a, a_] of reach(to_)) for (const [b, b_] of reach(from_)) { const i = a ? m.nodes.indexOf((a_ || a).to) : 0, j = b ? m.nodes.indexOf((b_ || b).from) : m.nodes.length - 1; if (j < i) continue; const way = [...(a?.nodes || []), ...(a_ ? a_.nodes.slice(a_.nodes.indexOf(a.to)) : []), ...m.nodes.slice(i, j + 1), ...(b_ ? b_.nodes.slice(0, b_.nodes.indexOf(b.from) + 1) : []), ...(b?.nodes || [])], x = this.stands(way, ends[0], false), y = this.stands(way, ends[1], true), which = (i, l) => .3 * Math.max(0, l.findIndex(p => this.near(way[i].p, p, 6))) + (l.includes(way[i].p) ? 0 : .4), s = (x >= 0 ? 2 - which(x, ends[0]) : 0) + (y >= 0 ? 2 - which(y, ends[1]) : 0) + (x >= 0 && y >= 0 && y <= x ? -3 : 0) - (a ? .25 : 0) - (b ? .25 : 0) - (a_ ? .1 : 0) - (b_ ? .1 : 0); if (!best || s > best.s) best = { s, a, b, by: [a_, b_] }; }
    return best;
  }
  /** Both trains of a pair, between the same two terminals: Seattle, Tacoma and Portland are all the end of the North Coast Limited, but not one of them out and another back. */
  terminateBoth(k, r) {
    const [e, f] = [this.terminals(k), this.terminals(r)]; let best = null;
    if (e && f && e[0].length + e[1].length > 2) for (const cars of [false, true]) { const A = this.web(k), B = this.web(r); if (!best) e[0].forEach((p, i) => e[1].forEach((q, j) => { const x = this.through(A, [[p], [q]], cars)?.s ?? 0, y = this.through(B, [[q], [p]], cars)?.s ?? 0, on = [[A, p, q], [B, q, p]].filter(([w, a, b]) => { const l = w.lanes[0].nodes; return this.near(l[0].p, a, 6) && this.near(l.at(-1).p, b, 6); }).length, s = x + y - .3 * (i + j) + on; if (x >= 3 && y >= 3 && (!best || s > best.s)) best = { s, p, q }; })); }
    this.terminate(k, best ? [[best.p], [best.q]] : e); this.terminate(r, best ? [[best.q], [best.p]] : f);
  }
  /**
   * The main line of a train with a name goes from its one terminal to the other. What is beyond is the way of its through cars; where the drawing stops short, a column of the train itself that has both towns
   * goes on to the terminal. New York 5:00, New Haven 6:28, Boston 9:15 is the Merchants Limited all the way, whatever the table of the other direction lacks.
   */
  terminate(k, ends = this.terminals(k)) {
    if (!ends) return; const n = this.n, w = this.web(k), at = (nodes, l, last) => this.stands(nodes, l, last), best = this.through(w, ends);
    if (best && (best.a || best.b)) { this.turn(w, ...best.by); this.turn(w, best.a, best.b); this.tally('main line between the terminals'); }
    const m = w.lanes[0], i = at(m.nodes, ends[0], false), j = at(m.nodes, ends[1], true), hang = (nodes, from, to) => { if (!nodes.length) return; const lane = { from, to, beyond: true, cars: true, past: true }; this.move(lane, nodes); w.lanes.push(lane); this.tally('through cars beyond the terminal'); };
    if (i >= 0 && j >= 0 && j <= i) return; if (j >= 0 && j < m.nodes.length - 1) { const on = m.nodes.slice(j + 1); this.move(m, m.nodes.slice(0, j + 1)); hang(on, m.nodes[j], null); } if (i > 0) { const on = m.nodes.slice(0, i); this.move(m, m.nodes.slice(i)); hang(on, null, m.nodes[0]); }
    for (const first of [true, false]) { if ((first ? i : j) >= 0) continue; const more = this.printed(k, ends[first ? 0 : 1], first, 6); if (more) this.lengthen(k, more, first, 'column that goes on to the terminal'); else this.carried(k, ends[first ? 0 : 1], first); }
  }
  /** Cars that come to the train from its own terminal, or go on there: they are the train, and what the drawing had in their place is the branch. The Oakland Lark comes from Los Angeles with the Lark as far as San Jose, not from Santa Cruz. */
  carried(k, to, first) {
    if (this.colours) return; const n = this.n, w = this.web(k), m = w.lanes[0], m0 = n.start[n.printed], printed = c => c < m0 ? c : n.from[c - m0]; let best = null;
    for (const l of w.lanes.slice(1)) {
      const q = first ? l.to : l.from; if (!l.beyond || !l.nodes.length || q?.lane !== m || (first ? l.from : l.to)) continue; const i = this.stands(l.nodes, to, !first), wait = first ? q.dep - l.nodes.at(-1).arr : l.nodes[0].dep - q.arr; if (i < 0 || wait < 0 || wait > 600) continue;
      const nodes = first ? l.nodes.slice(i) : l.nodes.slice(0, i + 1), left = first ? m.nodes.indexOf(q) : m.nodes.length - 1 - m.nodes.indexOf(q); if (!best || left < best.left || left === best.left && nodes.length > best.nodes.length) best = { l, q, nodes, left };      // where the least of the train is left over: the Crescent goes to New York from Washington, and not in the train that it meets in Greensboro
    }
    if (!best) return; const { l, q, nodes } = best, z = m.nodes.indexOf(q), rest = first ? m.nodes.slice(0, z) : m.nodes.slice(z + 1), calls = nodes.flatMap(o => (o.cs.length > 1 && o.arr !== o.dep ? [[o.cs[0], o.arr], [o.cs.at(-1), o.dep]] : [[o.cs[0] ?? o.c, o.dep]]).map(([c, t]) => ({ c: printed(c), t, x: n.tripOf[printed(c)] })));
    if (!this.lengthen(k, { l: calls }, first, 'cars from its own terminal or to it')) return; w.lanes = w.lanes.filter(o => o !== l); if (!rest.length) return;
    this.longer.get(k).keep = true; this.move(m, first ? m.nodes.slice(z) : m.nodes.slice(0, z + 1)); const lane = { from: first ? null : q, to: first ? q : null, beyond: false }; this.move(lane, rest); w.lanes.push(lane);
  }
  /** The stops with which a column of the train itself goes on from the end of the drawing to one of the towns `to` (or comes from there: first). It has the last town of the drawing, or one of the four before it, at the same minute. */
  printed(k, to, first, most = 20) {
    const n = this.n, v = n.services[k], N = this.web(k).lanes[0].nodes, near = first ? N.slice(0, 5) : N.slice(-5).reverse(), nos = new Set(v.tables.flatMap(x => n.figures(x))); let best = null;
    for (const x of v.tables) for (let c = n.start[x]; x < n.printed && c < n.start[x + 1]; c++) {
      const z = near.findIndex(q => q.p === n.P[c] && Math.min(mod(n.T[c] - q.arr), mod(q.arr - n.T[c]), mod(n.T[c] - q.dep), mod(q.dep - n.T[c])) <= 3); if (z < 0) continue; const q = near[z], move = Math.abs(mod(n.T[c] - q.dep + 720) - 720) <= 3 ? q.dep - n.T[c] : q.arr - n.T[c]; let j = -1;
      for (let i = c; first ? i >= n.start[x] : i < n.start[x + 1]; i += first ? -1 : 1) if (n.P[i] >= 0 && to.some(p => this.near(n.P[i], p, most))) { j = i; break; } if (j < 0) continue;
      // Jersey City is close enough to New York for a train that ends there, but this column goes on to New York itself
      if (!to.includes(n.P[j]) || n.P[j] !== to[0]) for (let i = j; (first ? i >= n.start[x] : i < n.start[x + 1]) && Math.abs(n.T[i] - n.T[j]) <= 60; i += first ? -1 : 1) if (n.P[i] === to[0]) { j = i; break; }
      const edge = first ? N[0] : N.at(-1), l = []; for (let i = first ? j : c + 1; first ? i < c : i <= j; i++) { const t = n.T[i] + move; if (n.P[i] < 0 || n.places[n.P[i]].lat === undefined || n.P[i] === edge.p || (first ? t > edge.dep : t < edge.arr) || N.some(o => o.p === n.P[i])) continue; l.push({ c: i, t, x }); }
      if (!l.length) continue; const way = first ? [...l.map(o => [n.P[o.c], o.t]), [edge.p, edge.dep]] : [[edge.p, edge.arr], ...l.map(o => [n.P[o.c], o.t])]; if (way.some(([p, t], i) => i && (t < way[i - 1][1] - 62 || n.miles(way[i - 1][0], p) > 20 + 80 * (t - way[i - 1][1] + 62) / 60))) continue;
      // the column of this train is at more than one of its stops at that minute; one that is there only once may be another train's: No. 21 of the Seaboard leaves Washington when the cars of the Camellia come in
      let fit = 0; for (let i = n.start[x]; i < n.start[x + 1]; i++) fit += N.some(q => q.p === n.P[i] && Math.min(mod(n.T[i] - q.arr), mod(q.arr - n.T[i]), mod(n.T[i] - q.dep), mod(q.dep - n.T[i])) <= 3); const s = l.length - z, own = fit > 1; if (!best || own > best.own || own === best.own && s > best.s) best = { s, l, x, own };
    } return best;
  }
  lengthen(k, { l, x }, first, why) { const o = this.longer.get(k) || this.longer.set(k, { before: [], after: [], rides: [] }).get(k); if (o[first ? 'before' : 'after'].length) return false; o[first ? 'before' : 'after'] = l; this.tally(why); return true; }
  /** Whether both trains of a pair are drawn from terminal to terminal, between the same two of them: Seattle and Portland may both be the end of a train, but not the one out and the other back. */
  between(k, r) { const [a, b] = [k, r].map(z => this.web(z).lanes[0].nodes); return this.near(a[0].p, b.at(-1).p, 6) && this.near(a.at(-1).p, b[0].p, 6) && [k, r].every(z => { const t = this.terminals(z), m = this.web(z).lanes[0].nodes; return t && t[0].some(p => this.near(m[0].p, p, 6)) && t[1].some(p => this.near(m.at(-1).p, p, 6)); }); }
  /** How far from the town where the other way ends a train is still itself: the last stop that a table with its name, or for a train without one with its number, has. out: the stops from there on outwards. */
  reaches(out, main, title) {
    const n = this.n, tables = q => [q.x, ...q.cs.map(c => n.tripOf[c])], beyond = new Set(out.slice(1)), nos = new Set(main.filter(q => !beyond.has(q)).flatMap(tables).filter(x => !title || n.title(x) === title).flatMap(x => n.figures(x)));
    // a column that runs on into the train is that train, whatever number the tables farther on give it: No. 6 from Pottsville to Philadelphia, and with another number to New York
    const inside = new Map(main.filter(q => !beyond.has(q)).map(q => [q.p, q])), into = new Map(), runs = x => { if (!into.has(x)) { let k = 0; const has = new Set(); for (let c = n.start[x]; c < n.start[x + 1]; c++) { const q = inside.get(n.P[c]); if (q && !has.has(q) && [q.arr, q.dep].some(t => Math.abs((n.T[c] - t + DAY * 1.5) % DAY - DAY / 2) <= 2)) { has.add(q); k++; } } into.set(x, k > 1); } return into.get(x); };
    const j = out.findLastIndex((q, i) => i && tables(q).some(x => title ? n.title(x) === title || n.figures(x).some(f => nos.has(f)) : n.figures(x).some(f => nos.has(f)) || runs(x))), last = out[Math.max(0, j)];
    return last;
  }
  /** Montreal and then Quebec, Denver and then Salt Lake City: beyond a city three towns at most, far apart, are a connection that the table prints below the train. The city, or null. */
  connection(out, k) {
    const n = this.n, m0 = n.start[n.printed], own = new Set(); for (const x of n.services[k].runs) for (let c = n.start[x]; c < n.start[x + 1]; c++) own.add(c < m0 ? c : n.from[c - m0]);
    const l = out.filter((q, i) => !i || q.cs.some(c => own.has(c))), z = l.length - 1; return l.findLast((q, i) => i < z && (n.places[q.p].pop || 0) >= (i ? 100 : 20) && z - i <= 3 && n.miles(q.p, l[z].p) / (z - i) > 25 && !this.runsOn(q, l[i + 1]) && !this.oneTrain(q, l[i + 1])) || null;
  }
  /** Whether a full table of the railroad has a and b in one column under one number: No. 155 of the Pennsylvania rests for 18 minutes in Dayton and is still No. 155 in Indianapolis. */
  oneTrain(a, b) {
    const n = this.n, key = (p, t) => p * DAY + mod(t); if (!this.columnsAt) { this.columnsAt = new Map(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && !(n.tables[n.tableOf[x]][5] & 3) && n.figures(x).length === 1) for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) { const k = key(n.P[c], n.T[c]); (this.columnsAt.get(k) || this.columnsAt.set(k, new Set()).get(k)).add(x); } }
    const on = q => new Set([q.arr, q.dep].flatMap(t => [...this.columnsAt.get(key(q.p, t)) || []])), s = on(a); return [...on(b)].some(x => s.has(x));
  }
  /** Whether the train goes on at once from a to b, two stops of a drawing in either order: less than ten minutes in the town, and then as fast as trains go. */
  runsOn(a, b) { const n = this.n, [p, q] = a.dep <= b.arr ? [a, b] : [b, a], t = n.minutes(p.p, p.dep, q.p, q.arr), m = n.miles(p.p, q.p); return a.dep - a.arr < 10 && t > 0 && m / (t / 60) >= 32; }
  /** How long the ride over a branch takes, without the wait at the junction where its stops tell that. */
  took({ l, at, far }, onward) {
    const n = this.n, [a, b] = [l.nodes[0], l.nodes.at(-1)]; if (l.nodes.length > 3) return n.minutes(a.p, a.dep, b.p, b.arr) + 1.4 * n.miles(at.p, onward ? a.p : b.p);
    return onward ? n.minutes(at.p, at.dep, far, b.arr) : n.minutes(far, a.dep, at.p, at.arr);
  }
  lose(k, lane) { (this.gone.get(k) || this.gone.set(k, []).get(k)).push(lane); }
  /** A branch that parts once more hangs the same way both ways: from Florence to Atlanta with the cars for Macon leaving it in Augusta, and not from Macon with those from Atlanta. */
  hung(w, o) {
    for (const a of arms(o)) {
      if (!a.at || a.kind !== 'to' && a.kind !== 'from') continue; const like = arms(w).filter(b => b.kind === FLIP[a.kind] && b.at && this.near(a.at.p, b.at.p)); if (!like.length || like.some(b => this.near(a.far, b.far))) continue;
      for (const { l, kind, far } of like) {
        if (arms(o).some(b => b.kind === a.kind && b.at && this.near(b.at.p, a.at.p) && this.near(b.far, far))) continue;      // it has its own return: Seattle to Portland, beside the cars for Olympia
        const out = kind === 'to', c = w.lanes.find(c => c !== l && !c.beyond === !l.beyond && c.nodes.length && (out ? c.from && !c.to : c.to && !c.from) && (out ? c.from : c.to).lane === l && this.near((out ? c.nodes.at(-1) : c.nodes[0]).p, a.far)); if (!c) continue;
        const i = l.nodes.indexOf(out ? c.from : c.to), own = c.nodes, rest = out ? l.nodes.slice(i + 1) : l.nodes.slice(0, i); this.move(l, out ? [...l.nodes.slice(0, i + 1), ...own] : [...own, ...l.nodes.slice(i)]); this.move(c, rest); w.lanes = w.lanes.filter(l => l.nodes.length); this.tally('hung the same way'); break;
      }
    }
  }
  /** Every branch of one in the other one, or in none. */
  even(v, r) {
    const n = this.n, A = this.web(v), B = this.web(r), mutual = this.own[v] && this.back[v] === r, taken = new Set(), find = (a, w, exact) => arms(w).find(b => !taken.has(b.l) && b.kind === FLIP[a.kind] && this.near(a.far, b.far, Math.max(14, .08 * (n.miles(a.far, a.at?.p ?? a.far) || 0))) && (!exact || a.at && b.at && this.near(a.at.p, b.at.p))),
      longer = (a, w) => a.at && this.itself(w === B ? A : B, a) ? arms(w).find(b => !taken.has(b.l) && b.kind === FLIP[a.kind] && b.at && this.near(a.at.p, b.at.p) && (a.l.nodes.some(q => q.p === b.far) || b.l.nodes.some(q => q.p === a.far)) && this.itself(w, b)) : null;      // No. 9-209 goes to St. John, No. 210-10 comes from Devils Lake on the way there
    if (mutual) { this.hung(A, B); this.hung(B, A); this.half(A, B); this.half(B, A); this.asfar(A, B, v); this.asfar(B, A, r); }
    for (const exact of [true, false, null]) for (const a of arms(A)) if (!taken.has(a.l)) { const b = exact === null ? longer(a, B) : find(a, B, exact); if (b) { taken.add(a.l); taken.add(b.l); if (mutual) b.l.beyond = a.l.beyond && b.l.beyond; a.l.beyond &&= b.l.beyond; if (a.l.beyond) { a.l.cars ||= b.l.cars; if (mutual) b.l.cars = a.l.cars; } this.tally(exact ? 'the same both ways' : 'the same but for the junction'); } }
    for (const [mine, other, ks, ko] of mutual ? [[A, B, v, r], [B, A, r, v]] : [[A, B, v, r]]) for (const a of arms(mine)) {
      if (taken.has(a.l) || !mine.lanes.includes(a.l)) continue; let done = false; const coming = a.kind === 'to';
      const back = other.lanes[0].nodes; if (mutual && a.at && a.kind !== 'by' && back.length && this.near((coming ? back[0] : back.at(-1)).p, a.far, 6) && back.some(q => q.p === a.at.p) && !mine.lanes[0].nodes.some(q => this.near(q.p, a.far, 6))) { this.tally('the main line of the return'); continue; }      // the cars from Los Angeles, where the train back goes to Los Angeles itself
      if (mutual && a.at && (coming || a.kind === 'from') && (a.l.nodes.length > 1 || n.miles(a.far, a.at.p) > 14)) {
        const spots = other.lanes.flatMap(l => l.beyond ? [] : l.nodes), here = spots.filter(q => q.p === a.at.p), close = here.length ? [] : other.lanes[0].nodes.filter(q => n.miles(q.p, a.at.p) < Math.min(120, .5 * n.miles(a.at.p, a.far))).sort((p, q) => n.miles(p.p, a.at.p) - n.miles(q.p, a.at.p)).slice(0, 4), its = this.itself(mine, a) ? a.l.nodes.slice(...(coming ? [1 + (a.l.nodes.length >> 1)] : [0, a.l.nodes.length >> 1])).map(q => q.p) : [], fars = new Set([a.far, ...(coming ? its.reverse() : its)]);
        if (!spots.some(q => this.near(q.p, a.far))) for (const far of fars) for (const at of done ? [] : [...here, ...close]) {
          const z = a.l.nodes.findIndex(q => q.p === far), took = this.took(far === a.far ? a : { ...a, far, l: { nodes: coming ? a.l.nodes.slice(0, z + 1) : a.l.nodes.slice(z) } }, coming), ride = this.ride(far, at, coming, took, this.like(a.l.nodes), ko, a.l.beyond && !a.l.cars ? 240 : 120); if (!ride) continue; const lane = { nodes: [], from: coming ? null : at, to: coming ? at : null, beyond: a.l.beyond, cars: a.l.cars }; lane.nodes = this.nodes(this.calls(ride, coming ? at.dep : at.arr, coming), lane); if (!lane.nodes.length) continue;
          if (other.lanes.some(l => l.from === lane.from && l.to === lane.to && l.nodes.length === lane.nodes.length && l.nodes.every((q, i) => q.p === lane.nodes[i].p && q.arr === lane.nodes[i].arr))) { taken.add(a.l); done = true; break; }      // it is there already: the five towns in Florida that the cars of the Constitution go to have one way to Richmond
          other.lanes.push(lane); taken.add(lane); taken.add(a.l); this.tally('brought back'); done = true; break;
        }
      }
      if (done) continue; if (this.itself(mine, a)) { this.tally('kept for its number'); this.notes.push(`${this.called(ks)}: ${a.kind} ${this.label(a.far)} at ${this.label(a.at.p)}, page ${[...new Set(a.l.nodes.map(q => n.source(q.x).page))].join(' ')}: kept for its number`); continue; } const whole = this.alone(mine, a, n.isTrain(n.services[ks].runs[0])); a.l.whole = whole;
      this.drop(ks, a, whole ? 'the way back is a train of its own' : mutual ? 'nothing comes back' : 'the train that comes back has no such part');
    }
  }
  /** A branch that goes on beyond where that of the return ends, ends there too: Pittston to Philadelphia and two hours later to Washington, and back from Philadelphia. */
  asfar(w, o, k) {
    for (const a of arms(w)) {
      const out = a.kind === 'to', alike = b => b.kind === FLIP[a.kind] && b.at && this.near(a.at.p, b.at.p); if (!a.at || a.kind === 'by' || arms(o).some(b => alike(b) && this.near(a.far, b.far))) continue; const L = a.l.nodes;
      for (const b of arms(o).filter(alike)) {
        const i = L.findIndex(q => q.p === b.far), next = L[out ? i + 1 : i - 1]; if (i < 0 || !next) continue; const gone = out ? L.slice(i + 1) : L.slice(0, i); if (w.lanes.some(m => gone.includes(m.from) || gone.includes(m.to)) || this.itself(w, { ...a, l: { nodes: gone } })) continue;
        const lane = { from: out ? L[i] : null, to: out ? null : L[i], beyond: false }; this.move(a.l, out ? L.slice(0, i + 1) : L.slice(i)); this.move(lane, gone); lane.ends = true; this.lose(k, lane); this.tally('goes on beyond the end of its return'); break;
      }
    }
  }
  /** A way of its own that leaves the main line and comes back to it, while the return knows only its first or last part: the Texas Special from Denison by Fort Worth to Waco, and back from Fort Worth to Denison. That part is the branch, both ways. */
  half(w, o) {
    const by = arms(o).filter(b => b.kind === 'by'); for (const { l } of arms(w).filter(a => a.kind === 'by')) for (const b of arms(o)) {
      if (b.kind !== 'from' && b.kind !== 'to' || !b.at || !this.near((b.kind === 'from' ? l.from : l.to).p, b.at.p) || by.some(c => this.near(c.l.from.p, l.to.p) && this.near(c.l.to.p, l.from.p))) continue; const i = l.nodes.findIndex(q => this.near(q.p, b.far)); if (i < 0) continue;
      const gone = b.kind === 'from' ? l.nodes.slice(i + 1) : l.nodes.slice(0, i); if (w.lanes.some(m => gone.includes(m.from) || gone.includes(m.to))) continue; if (b.kind === 'from') { l.nodes = l.nodes.slice(0, i + 1); l.to = null; } else { l.nodes = l.nodes.slice(i); l.from = null; } this.tally('a way round, of which the return has one part'); break;
    }
  }
  /** Whether the other direction of a branch and the main line beyond its junction is one train of its own, which has no return yet: No. 511 from Chicago to Duluth, for the cars that No. 514 brings from Duluth. */
  alone(w, a, train) {
    const m = w.lanes[0].nodes; if (!a.at || a.at.lane !== w.lanes[0] || a.kind !== 'to' && a.kind !== 'from') return false; const coming = a.kind === 'to', end = (coming ? m.at(-1) : m[0]).p, [from, to] = coming ? [end, a.far] : [a.far, end];
    this.single ??= this.n.services.filter(v => !this.own[v.id] && this.n.conf[v.runs[0]] < 2).map(v => { const l = this.n.stopsOf(v); return { train: this.n.isTrain(v.runs[0]), from: l[0]?.p ?? -1, to: l.at(-1)?.p ?? -1 }; });
    return this.single.some(o => o.train === train && this.near(o.from, from, 20) && this.near(o.to, to, 20));
  }
  /**
   * Whether the number says that a branch is the train itself: No. 49 leaves Boston and New York, and is one train from Albany on. Or a column of the company prints the two as one, 9-209 for No. 209 to Devils Lake with
   * No. 9 as far as Fargo. Then it stays, although nothing like it comes back.
   */
  itself(w, { l, at, kind }) {
    const n = this.n; if (!at || kind === 'by' || l.nodes.length < 3 || !n.isTrain(l.nodes[0].x)) return false;
    const of = q => new Set(q.cs.filter(c => n.figures(n.tripOf[c]).length === 1).map(c => `${n.operator(n.tripOf[c])}|${n.figures(n.tripOf[c])[0]}`)), firms = q => q.cs.map(c => n.operator(n.source_(c))), by = new Map(), m = w.lanes[0].nodes; for (const q of m) for (const k of of(q)) by.set(k, (by.get(k) || 0) + 1);
    const [no] = [...by].sort((a, b) => b[1] - a[1]); const own = new Set(m.flatMap(firms));      // and it is on the lines of the same companies: the cars of the Sunset Limited to Memphis are not
    if (!no || no[1] < .5 * m.length) return false;
    const all = new Set([no[0], ...this.withDash(no[0])]); if (this.another(l, at, all)) return false; const its = q => q.cs.some(c => { const x = n.tripOf[c], o = n.operator(x); return own.has(o) && n.figures(x).some(f => all.has(o + '|' + f)); }); return l.nodes.filter(its).length >= .8 * l.nodes.length;
  }
  /** Whether a full table of the company has a train with a number of its own just for this branch: No. 56 from Staples to Duluth, whose times the column of No. 2 has for those who change there. */
  another(l, at, all) {
    const n = this.n, N = l.nodes, on = !!l.from, far = on ? N.at(-1) : N[0], t = on ? far.arr : far.dep, near = (a, b, m) => Math.abs((a - b + DAY * 1.5) % DAY - DAY / 2) <= m, firms = new Set(N.map(q => q.firm));
    for (let i = n.at[far.p]; i < n.at[far.p + 1]; i++) {
      const c = n.calls[i], x = n.tripOf[c]; if (x >= n.printed || !n.isTrain(x)) continue; const f = n.figures(x); if (f.length !== 1 || n.tables[n.tableOf[x]][5] & 3 || !near(n.T[c], t, 5) || !firms.has(n.operator(x)) || all.has(n.operator(x) + '|' + f[0])) continue;
      const e = on ? n.start[x] : n.start[x + 1] - 1; if ([e, on ? e + 1 : e - 1].some(e => n.P[e] === at.p && near(n.T[e], on ? N[0].arr : N.at(-1).dep, 90 + 1.5 * n.miles(at.p, (on ? N[0] : N.at(-1)).p)))) return true;
    } return false;
  }
  /** The numbers that the full tables of a company print with that of a train in one heading: 209 with 9. */
  withDash(no) {
    if (!this.dashes) { const n = this.n; this.dashes = new Map(); for (let x = 0; x < n.printed; x++) { const l = n.isTrain(x) && !(n.tables[n.tableOf[x]][5] & 3) ? n.figures(x) : []; if (l.length > 1) for (const a of l) for (const b of l) if (a !== b) { const k = n.operator(x) + '|' + a; (this.dashes.get(k) || this.dashes.set(k, new Set()).get(k)).add(n.operator(x) + '|' + b); } } }
    return this.dashes.get(no) || [];
  }
  drop(k, a, why) {
    const w = this.web(k), n = this.n, out = new Set([a.l]); for (let more = true; more;) { more = false; for (const l of w.lanes.slice(1)) if (!out.has(l) && (out.has(l.from?.lane) || out.has(l.to?.lane))) { out.add(l); more = true; } } w.lanes = w.lanes.filter(l => !out.has(l));
    const lost = this.gone.get(k) || this.gone.set(k, []).get(k); for (const l of out) lost.push(l); this.tally('on its own'); this.notes.push(`${this.called(k)}: ${a.kind} ${this.label(a.far)}${a.at ? ' at ' + this.label(a.at.p) : ''}${a.l.beyond ? ' (beyond)' : ''}, page ${[...new Set(a.l.nodes.map(q => n.source(q.x).page))].join(' ')}: ${why}`);
  }
  /**
   * Two lanes that run over the same towns at the same minutes are one train there: from Kansas City and from Hugo, both through Denver at 7:55 AM. What only the one has comes before the other, or is put
   * among its stops where it lies on its way (Hugo 5:42), or stays a lane of its own that joins it (at Denver).
   */
  tidy(w) {
    const n = this.n, same = (q, o) => q.p === o.p && Math.abs((o.dep - q.dep + DAY * 1.5) % DAY - DAY / 2) <= 3, days = l => n.dayName(l.nodes[0].x), alike = (a, b) => a === b || [a, b].every(d => d === 'Daily' || d === 'Not given'), later = q => [...q.lane.nodes.slice(q.lane.nodes.indexOf(q)), ...(q.lane.to ? later(q.lane.to) : [])], before = q => [...(q.lane.from ? before(q.lane.from) : []), ...q.lane.nodes.slice(0, q.lane.nodes.indexOf(q) + 1)];
    const lies = (l, a, b) => { const way = [a, ...l, b]; let m = 0; for (let i = 1; i < way.length; i++) { if (way[i].arr < way[i - 1].dep) return false; m += n.miles(way[i - 1].p, way[i].p); } return m < 1.25 * n.miles(a.p, b.p) + 15; };
    const under = (l, o, k = 0) => k < 20 && [l.from, l.to].some(q => q && (q.lane === o || under(q.lane, o, k + 1)));      // l hangs on o, or on what hangs on it: o cannot go into it, or the two would hang on each other
    const one = whole => {      // whole: only those that go into another altogether
      for (const X of w.lanes.slice(1)) {
        if (X.beyond || !X.from === !X.to || !X.nodes.length) continue; const coming = !!X.to;
        for (const Y of w.lanes) {
          if (Y === X || Y.beyond || under(Y, X) || !alike(days(X), days(Y))) continue; const twin = q => Y.nodes.find(o => same(q, o)), i = coming ? X.nodes.findIndex(twin) : X.nodes.findLastIndex(twin); if (i < 0) continue; const x = X.nodes[i], y = twin(x);
          if (!(coming ? later(y).includes(X.to) : before(y).includes(X.from))) continue; const j = Y.nodes.indexOf(y), move = Math.round((y.dep - x.dep) / DAY) * DAY, gone = coming ? X.nodes.slice(i) : X.nodes.slice(0, i + 1), rest = coming ? X.nodes.slice(0, i) : X.nodes.slice(i + 1), hung = w.lanes.filter(l => l !== X && (gone.includes(l.from) || gone.includes(l.to)));
          const next = coming ? Y.nodes[j - 1] : Y.nodes[j + 1], end = !next && Y !== w.lanes[0] && !(coming ? Y.from : Y.to), on = rest.map(q => ({ p: q.p, arr: q.arr + move, dep: q.dep + move })), into = !rest.length || end || next && (coming ? lies(on, next, y) : lies(on, y, next)); if (whole && !into) continue;
          if (hung.some(l => [l.from, l.to].some(q => gone.includes(q) && !twin(q)))) continue; for (const l of hung) { if (gone.includes(l.from)) l.from = twin(l.from); if (gone.includes(l.to)) l.to = twin(l.to); }
          for (const q of gone) { const o = twin(q); if (o) o.cs.push(...q.cs); } for (const q of rest) for (const f of ['arr', 'dep', 'u', 'v']) q[f] += move;
          this.tally('lanes that were one train'); if (into) { Y.nodes.splice(coming ? j : j + 1, 0, ...rest); for (const q of rest) q.lane = Y; w.lanes.splice(w.lanes.indexOf(X), 1); } else { X.nodes = rest; if (coming) X.to = y; else X.from = y; } return true;
        }
      } return false;
    }; for (let k = 0; k < 40 && (one(true) || one(false)); k++);
  }
  /** That, for both ways of a train, unless only one of them would change by it. */
  tidied() {
    const seen = new Set(), keep = w => w.lanes.map(l => [l, l.nodes.slice(), l.from, l.to, l.nodes.map(q => [q.arr, q.dep, q.u, q.v, q.cs.slice()])]), back = (w, kept) => { w.lanes = kept.map(([l, nodes, from, to, was]) => { Object.assign(l, { nodes, from, to }); nodes.forEach((q, i) => { [q.arr, q.dep, q.u, q.v, q.cs] = was[i]; q.lane = l; }); return l; }); };
    const alike = (A, B) => { const [a, b] = [arms(A), arms(B)], has = (l, m) => l.every(x => m.some(y => y.kind === FLIP[x.kind] && this.near(x.far, y.far, 40))); return has(a, b) && has(b, a); };
    for (const [k, A] of [...this.webs]) {
      if (seen.has(k)) continue; const r = this.own[k] ? this.back[k] : -1, B = r >= 0 ? this.webs.get(r) : null; seen.add(k); seen.add(r); const both = B && alike(A, B), was = both ? [keep(A), keep(B)] : null; if (A.lanes.length > 1) this.tidy(A); if (B && B.lanes.length > 1) this.tidy(B);
      if (both && !alike(A, B)) { back(A, was[0]); back(B, was[1]); this.tally('lanes that were one train, one way only'); }
    }
  }
  /**
   * A branch that joins in two places is one branch: the cars from San Francisco leave there on one train and reach the Scout at Barstow, or by the bus from Bakersfield at Los Angeles. What two lanes have in common from their
   * far end on, at the same minutes, stands once; what only the second has goes on from there, and may be nothing but the way over to the other junction.
   */
  twice(w) {
    const same = (q, o) => q.p === o.p && Math.min(Math.abs(q.dep - o.dep), Math.abs(q.arr - o.arr)) <= 3;
    for (const coming of [true, false]) for (let again = true; again;) {
      again = false; const l = w.lanes.slice(1).filter(l => l.nodes.length > 1 && (coming ? l.to && !l.from : l.from && !l.to)); for (const Y of l) for (const X of l) {
        if (again || X === Y || Y.nodes.length < X.nodes.length || Y.nodes.length === X.nodes.length && w.lanes.indexOf(X) < w.lanes.indexOf(Y)) continue; const at = (l, i) => l.nodes.at(coming ? i : -1 - i); let k = 0; while (k < X.nodes.length && same(at(X, k), at(Y, k))) k++; if (k < 2) continue;
        const gone = coming ? X.nodes.slice(0, k) : X.nodes.slice(-k), last = at(Y, k - 1), rest = coming ? X.nodes.slice(k) : X.nodes.slice(0, -k); if (!rest.length && (coming ? X.to === Y.to : X.from === Y.from)) { w.lanes.splice(w.lanes.indexOf(X), 1); again = true; break; }
        gone.forEach((q, i) => { const o = at(Y, coming ? i : k - 1 - i); o.cs.push(...q.cs); for (const z of w.lanes) { if (z.from === q) z.from = o; if (z.to === q) z.to = o; } }); X.nodes = rest; if (coming) X.from = last; else X.to = last; Y.beyond &&= X.beyond; this.tally('branches that join in two places'); again = true;
      }
    }
  }
  /** Is there a column in the Guide that has a stop of each of the two stretches, at the same minutes? */
  one_column(one, two) {
    const n = this.n, ready = this.columns; if (!ready) { this.columns = new Map(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) for (let c = n.start[x]; c < n.start[x + 1]; c++) { const k = n.P[c] * DAY + mod(n.T[c]); (this.columns.get(k) || this.columns.set(k, []).get(k)).push(x); } }
    const of = l => new Set(l.flatMap(q => [q.arr, q.dep].flatMap(t => this.columns.get(q.p * DAY + mod(t)) || []))), xs = of(one); return [...of(two)].some(x => xs.has(x));
  }
  /** What the train itself does with the cars of a branch: the stops of the lane it hangs on that lie beyond the town where they meet. */
  past({ l }) { const q = l.to || l.from, m = q.lane, i = m.nodes.indexOf(q); return l.to ? m.nodes.slice(i + 1) : m.nodes.slice(0, i); }
  /**
   * Nobody sits in a car on a siding from morning to night. What comes in more than four hours before the train leaves, or leaves that long after it, is a connection and not a car of the train; unless it has the train's own number with the same company, as the
   * Sioux, which rests five hours in Sioux Falls, or it goes over to another railroad and one printed column
   * goes through, as those of the sleeping cars from New York to California, which stood in Chicago from morning to noon. This comes before the two ways are balanced, so that such a car is not made up for the way back as well; and once more afterwards, for what the balancing has hung on, both ways.
   */
  patient(k, back = -1) {
    const n = this.n, w = this.web(k); if (w.lanes.length < 2 || !n.isTrain(n.services[k].runs[0])) return; const nos = l => new Set(l.nodes.flatMap(q => n.figures(q.x).map(x => `${n.operator(q.x)} ${x}`))), own = nos(w.lanes[0]), other = (l, a) => { const on = this.past(a), o = l.to ? on[0] : on.at(-1), q = l.to ? l.nodes.at(-1) : l.nodes[0]; return o && n.operator(o.x) !== n.operator(q.x); };
    for (const a of arms(w)) { const { l } = a; if (!w.lanes.includes(l) || !a.at || a.kind === 'by') continue; const [p, q] = l.to ? [l.nodes.at(-1), l.to] : [l.from, l.nodes[0]], wait = mod((l.to ? q.dep - p.arr : q.arr - p.dep)); if (wait > 240 + 1.5 * (n.miles(p.p, q.p) || 0) && ![...nos(l)].some(x => own.has(x)) && !(other(l, a) && this.one_column(l.nodes, this.past(a)))) { this.drop(k, a, 'waits too long'); const o = back >= 0 && this.webs.has(back) && arms(this.web(back)).find(b => b.kind === FLIP[a.kind] && this.near(b.far, a.far, 40)); if (o) this.drop(back, o, 'waits too long the other way'); } }
  }
  run() {
    const n = this.n, forks = k => this.web(k).lanes.length > 1, V = n.services.filter(v => v.runs.length > 1 || v.links.length || this.more.has(v.id)).map(v => v.id), sure = k => n.conf[n.services[k].runs[0]] < 2, done = new Set();
    for (const k of V) for (const a of arms(this.web(k))) if (a.kind === 'x') this.drop(k, a, 'hangs on nothing');
    for (const k of V) this.patient(k);
    for (const v of n.services) { const k = v.id, r = this.back[k]; if (done.has(k) || !this.own[k] || !sure(k) || !sure(r) || !this.web(k).lanes.length || !this.web(r).lanes.length) continue; done.add(k); done.add(r); const train = n.isTrain(v.runs[0]); if (train) this.terminateBoth(k, r); if (!train && v.runs.length < 2 && n.services[r].runs.length < 2 && !v.links.length && !n.services[r].links.length) continue; if ((forks(k) || forks(r)) && !this.between(k, r)) this.align(k, r); this.extend(k, r); if (forks(k) || forks(r)) { this.patient(k); this.patient(r); this.even(k, r); if (train && !this.between(k, r)) this.terminateBoth(k, r); if (this.colours && !this.between(k, r)) this.align(k, r, true); } }
    for (const v of n.services) if (v.title && !done.has(v.id) && sure(v.id) && n.isTrain(v.runs[0]) && this.web(v.id).lanes.length) this.terminate(v.id);
    for (const k of V) if (!done.has(k) && forks(k)) { const r = this.back[k]; if (r >= 0 && this.web(r).lanes.length) { this.align(k, r); this.even(k, r); } else for (const a of arms(this.web(k))) if (this.web(k).lanes.includes(a.l)) this.drop(k, a, 'the train itself has no way back'); }
    for (const [k, w] of this.webs) if (w.lanes.length > 1) { const tied = new Set([w.lanes[0]]); for (let more = true; more;) { more = false; for (const l of w.lanes) if (!tied.has(l) && (tied.has(l.from?.lane) || tied.has(l.to?.lane))) { tied.add(l); more = true; } } for (const a of arms(w)) if (!tied.has(a.l) && w.lanes.includes(a.l)) this.drop(k, a, 'hangs on nothing'); }
    for (const k of [...this.webs.keys()]) this.patient(k, this.back[k] ?? -1);
    if (this.colours) { this.tidied(); for (const v of n.services) if (n.isTrain(v.runs[0])) { const w = this.web(v.id), printers = new Set(w.lanes.flatMap(l => l.nodes.map(q => n.operator(n.source_(q.c))))); for (const l of w.lanes) if (l.nodes.length) n.runsAs(l.nodes, n.owned(l.nodes, printers, [l.from, l.to])); } for (const k of this.webs.keys()) if (this.own[k] && k < this.back[k] && this.webs.has(this.back[k])) this.agree(k, this.back[k]); for (const w of this.webs.values()) if (w.lanes.length > 2) this.twice(w); }
    for (const w of this.webs.values()) n.untied(w.lanes); return this;
  }
  /**
   * One line, one company, whichever way the train goes. Both trains of a pair are laid side by side, main line on main line and every branch on the one it is the mirror of; what the tables of either say of the way counts for both, and
   * the two get the same companies. Without this one of them ran over the Great Northern and the other over the Union Pacific, because another table had one more station of it.
   */
  agree(k, r) {
    const n = this.n, [a, b] = [this.web(k), this.web(r)], left = arms(b), pairs = [[a.lanes[0], b.lanes[0]]]; for (const x of arms(a)) { const i = left.findIndex(o => o.kind === FLIP[x.kind] && this.near(o.far, x.far, 40)); if (i >= 0) pairs.push([x.l, left.splice(i, 1)[0].l]); }
    const printers = new Set([a, b].flatMap(w => w.lanes.flatMap(l => l.nodes.map(q => n.operator(n.source_(q.c))))));
    for (const [l, m] of pairs) {
      if (!l?.nodes.length || !m?.nodes.length || l.beyond || m.beyond) continue; const back = m.nodes.slice().reverse(), rows = weave([l.nodes.map(q => q.p), back.map(q => q.p)]); if (rows.filter(r => r.on.length > 1).length < 2) continue;
      const at = [[], []]; rows.forEach((r, i) => r.on.forEach(o => at[o].push(i))); let i = 0, j = 0; const all = rows.map(r => { const q = r.on.includes(0) ? l.nodes[i] : back[j]; if (r.on.includes(0)) i++; if (r.on.includes(1)) j++; return q; }), own = n.owned(all, printers, [l.from, l.to]);
      const most = (x, y) => { const s = new Map(); for (let z = x; z < y; z++) s.set(own[z], (s.get(own[z]) || 0) + (n.miles(all[z].p, all[z + 1].p) || 0) + .1); return [...s].sort((p, q) => q[1] - p[1])[0]?.[0]; };
      const firms = pos => { const o = pos.map((x, z) => most(x, pos[z + 1] ?? x)); o[o.length - 1] = o.at(-2) ?? own[pos.at(-1)]; return o; }; n.runsAs(l.nodes, firms(at[0]));
      const up = at[1].slice().reverse(), o = up.map((x, z) => up[z + 1] === undefined ? null : most(up[z + 1], x)); o[o.length - 1] = o.at(-2) ?? own[up.at(-1)]; n.runsAs(m.nodes, o); this.tally('pairs on the same lines');
    }
  }
  /**
   * (Cars beyond a terminal whose stops are nearly all those of another train take nothing of the run with them: the Royal Palm still comes from Miami, though the way over the East Coast line is not drawn.)
   * What the drawings change in the services: runs that go with a branch no longer drawn, and are services of their own; runs that end where the main line does now; runs that go on.
   * -> { apart: [run], cut: [[run, calls that stay, calls that go]], longer: { before, after, rides } } of service k, or null
   */
  changes(k) {
    const n = this.n, v = n.services[k], more = this.longer.get(k), gone = (this.gone.get(k) || []).filter(l => !l.beyond || l.past); if (!more && !gone.length) return null;
    const S = n.sections(v), has = S.map(s => new Set(s.calls.map(q => q.c))), lost = gone.map(l => Object.assign(new Set(l.nodes.flatMap(q => q.cs).filter(c => has.some(h => h.has(c)))), { whole: l.whole, ends: l.ends, lent: l.beyond && l.nodes.length > 4 })).filter((s, i) => !(s.lent && s.size <= .2 * gone[i].nodes.length)), main = this.web(k).lanes[0].nodes, over = (l, i) => { let m = 0; for (const c of l) if (has[i].has(c)) m++; return m > 0 && m >= .5 * l.size; }, goes = S.map((_, i) => i).filter(i => lost.some(l => over(l, i))), left = S.map((_, i) => i).filter(i => !goes.includes(i));
    const covered = l => l.length ? main.filter(q => q.cs.some(c => l.some(i => has[i].has(c)))).length : 0, all = covered(S.map((_, i) => i)), stay = goes.filter(i => lost.every(l => l.ends || !over(l, i))); for (const i of stay) goes.splice(goes.indexOf(i), 1); while (goes.length && covered([...left, ...stay]) < .85 * all) { const i = goes.reduce((a, b) => covered([...left, ...stay, b]) > covered([...left, ...stay, a]) ? b : a); goes.splice(goes.indexOf(i), 1); stay.push(i); }
    // a run that is the train itself but for one town, 400 miles or more off with no stop between, is the train and a connection to it: the table of the Argonaut begins with St. Louis, whose passengers wait at San Antonio from the morning on
    const met = []; if (v.title) for (const i of goes.slice()) { const at = q => main.some(o => o.p === n.P[q.c] && Math.min(...[o.arr, o.dep].map(t => Math.abs((t - n.T[q.c] + DAY * 1.5) % DAY - DAY / 2))) <= 5), l = S[i].calls.filter(q => n.P[q.c] >= 0 && n.places[n.P[q.c]].lat !== undefined), a = l.findIndex(at), b = l.findLastIndex(at), alone = (x, y, m) => x && y && new Set(m.map(q => n.P[q.c])).size === 1 && n.miles(n.P[x.c], n.P[y.c]) >= 400; if (a < 0 || l.filter(at).length < .8 * l.length) continue;
      const head = alone(l[a - 1], l[a], l.slice(0, a)), tail = alone(l[b], l[b + 1], l.slice(b + 1)); if (!head && !tail) continue; const c = S[i].calls, x = head ? c.indexOf(l[a]) : 0, y = tail ? c.indexOf(l[b]) : c.length - 1; goes.splice(goes.indexOf(i), 1); if (head) met.push([S[i].run, c.slice(x, y + 1), c.slice(0, x + 1)]); if (tail) met.push([S[i].run, c.slice(x, y + 1), c.slice(y)]); }
    const cut = met; for (const i of stay) { const l = S[i].calls, off = l.map(q => lost.some(o => o.has(q.c) && over(o, i))), a = off.indexOf(false), b = off.lastIndexOf(false); if (a < 0 || off.slice(a, b + 1).some(Boolean)) continue; const all = lost.some(o => o.whole && over(o, i)); if (all) cut.push([S[i].run, l.slice(a, b + 1), l]); else { if (a > 0) cut.push([S[i].run, l.slice(a, b + 1), l.slice(0, a + 1)]); if (b < l.length - 1) cut.push([S[i].run, l.slice(a, b + 1), l.slice(b)]); } }
    return goes.length || cut.length || more ? { apart: goes.map(i => S[i].run), cut, longer: more } : null;
  }
}

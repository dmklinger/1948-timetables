// The timetables: docs/data/sections.json. Run after join_runs.mjs:  node tools/sections.mjs            node tools/sections.mjs "Suffern, NY"   shows those of a town and writes nothing
//
// A timetable shows a section of line: a row of stations that share their trains. It ends where the line forks, or where many of the trains end. A train that runs over several sections stands in
// the timetable of each. A section is found from the trains alone:
//   1. The ground of each company: from stop to stop, the short hops of its locals. The hop of an express is the way over them. A hop that a company prints only for its cars on another
//      company's train (Seaboard, New York to Newark) is on the ground of the other.
//   2. How many trains run over each hop, and how many of them go on from one hop to the next.
//   3. Hops are strung together where most trains go on.
//   4. Where many of its trains turn back on the way, that part of the line is a timetable of its own (inner), and the long one has the trains that go farther: Stamford - New York of Springfield - New York.
// Where the passengers of a train change to a bus or a boat (Network.by) its line ends; only the ferry of a harbour, at the very end of a trip, belongs to the line: New York, Jersey City. What is all ferry is no timetable.
// As many trains go one way as the other. Where they do not, one way was misread or is missing: listed in work/sections.txt.
import fs from 'fs';
import { Network } from '../docs/network.js';
import { DAYS, Timetables } from '../docs/timetables.js';
import { colours } from './colours.mjs'; import { write } from './companies.mjs';

const GO_ON = .5, GO_ON_BUSY = .5, GO_ON_SHORT = .3, BUSY = 30;      // the share of the trains that go on over a station, below which the line is cut there
const NONSTOP = 40;                                 // miles; as far may two stations be from each other that are tied to the line between them
const HARBOUR = 5;                                  // miles; a longer way by boat is not part of a line
const TURN = 4, HALF = .55;                         // so many trains must turn back at one station, not much beyond the middle of the line, for the locals to have a timetable of their own
const LONGEST = 70;                                 // stations; a longer section is cut in two
const pair = (a, b) => a < b ? a * 1e6 + b : b * 1e6 + a, ends = k => [Math.floor(k / 1e6), k % 1e6];
const split = g => [g.slice(0, g.lastIndexOf('|')), +g.slice(g.lastIndexOf('|') + 1)];
const into = (map, key, make) => { if (!map.has(key)) map.set(key, make()); return map.get(key); }, more = (map, key, by = 1) => map.set(key, (map.get(key) || 0) + by);

/** The lines of all companies as a net of short hops. */
class Ground {
  constructor(n) { this.n = n; this.nets = new Map(); this.miles = (a, b) => n.miles(a, b); }
  add(firm, a, b) { const d = this.miles(a, b), net = into(this.nets, firm, () => new Map()); into(net, a, () => new Map()).set(b, d); into(net, b, () => new Map()).set(a, d); }
  /** The shortest way over the ground of a company from a to b, no longer than `most` miles and by none of the towns in `not`: [towns], or null. */
  path(firm, a, b, most, not = null) {
    const net = this.nets.get(firm); if (!net?.has(a) || !net.has(b)) return null;
    const best = new Map([[a, [0, -1]]]), open = [[this.miles(a, b), a]], shut = new Set();
    while (open.length) {
      let k = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[k][0]) k = i;
      const [, u] = open.splice(k, 1)[0]; if (shut.has(u)) continue; shut.add(u);
      if (u === b) { const l = [b]; while (l[0] !== a) l.unshift(best.get(l[0])[1]); return l; }
      for (const [v, d] of net.get(u)) { const way = best.get(u)[0] + d; if (shut.has(v) || not?.has(v) || way + this.miles(v, b) > most || best.has(v) && best.get(v)[0] <= way) continue; best.set(v, [way, u]); open.push([way + this.miles(v, b), v]); }
    }
    return null;
  }
  drop(firm, a, b) { const net = this.nets.get(firm); net.get(a).delete(b); net.get(b).delete(a); }
  /** The nearest station to a from which the line goes on to b: a train that runs from Wellesley Farms to Boston without a stop comes past Newtonville. That it is one line, and not one that runs beside it, other trains
   *  show: they run past a to that station, from Wellesley to Newtonville. */
  onto(firm, a, b, most) {
    const net = this.nets.get(firm), near = [...net.keys()].filter(c => c !== a && c !== b && !this.n.beyond(a, c, most)).map(c => [this.miles(a, c), c, this.miles(c, b)]).filter(([d, , e]) => d + e <= most && e < this.miles(a, b)).sort((p, q) => p[0] - q[0]);
    const past = c => [...net.get(c)].some(([x, e]) => x !== a && this.miles(x, a) + this.miles(a, c) <= 1.08 * e + .6 && this.miles(x, b) > this.miles(a, b) && (l => l && !l.includes(c))(this.path(firm, x, a, 1.2 * this.miles(x, a) + 2)));
    for (const [d, c] of near) { if (!past(c)) continue; const l = this.path(firm, c, b, most - d); if (l && l.length > 2 && !l.includes(a)) return c; } return -1;
  }
}

/** The sections of the trains, or of the buses. -> [{ firm, train, stops: [place], services: [id] }] */
export function sectionsOf(n, train) {
  const known = p => p >= 0 && n.places[p].lat !== undefined, miles = (a, b) => n.miles(a, b), runs = [];
  for (const v of n.services) for (const x of v.runs) if (n.isTrain(x) === train && n.conf[x] < 2) {
    const l = []; let was = -1; for (let c = n.start[x]; c < n.start[x + 1]; c++) { const p = n.P[c]; if (!known(p)) continue; if (l.at(-1)?.p !== p) l.push({ p, firm: n.operator(n.source_(c)), by: was < 0 ? '' : n.by(was, c) }); was = c; }
    const ferry = (a, b) => b.by === 'ferry' && miles(a.p, b.p) <= HARBOUR, cut = i => l[i].by && !((i === 1 || i === l.length - 1) && ferry(l[i - 1], l[i])); let from = 0;
    for (let i = 1; i <= l.length; i++) if (i === l.length || cut(i)) { const part = l.slice(from, i); if (part.length > 1 && part.some((q, k) => k && !q.by)) runs.push({ v: v.id, l: part }); from = i; }
  }

  // 1. the ground
  const hops = new Map();      // hop -> company -> trips that have it
  for (const { l } of runs) for (let i = 1; i < l.length; i++) for (const firm of new Set([l[i - 1].firm, l[i].firm])) if (firm) more(into(hops, pair(l[i - 1].p, l[i].p), () => new Map()), firm);
  // the order of the stations is that in which the trains call: Scarsdale comes after White Plains and Hartsdale, whatever the map says, so the way from the one to the other does not go by it
  const trios = new Map(), beyond = new Map(), seen_ = new Map(), fresh_ = (k, v) => seen_.get(k) !== v && seen_.set(k, v); for (const { v, l } of runs) for (let i = 2; i < l.length; i++) for (const [k, p] of [[pair(l[i - 2].p, l[i - 1].p), l[i].p], [pair(l[i - 1].p, l[i].p), l[i - 2].p]]) if (known(p) && fresh_(k + '|' + p, v)) { more(trios, k + '|' + p); if (trios.get(k + '|' + p) === 2) into(beyond, k, () => new Set()).add(p); }
  seen_.clear(); const mid = new Map(); for (const { v, l } of runs) for (let i = 0; i < l.length; i++) for (let j = i + 2; j < l.length && j < i + 9; j++) { const k = pair(l[i].p, l[j].p), s = beyond.get(k); if (s) for (let z = i + 1; z < j; z++) if (s.has(l[z].p) && fresh_(k + '|' + l[z].p, v)) more(mid, k + '|' + l[z].p); }
  for (const [k, s] of beyond) { for (const p of s) if ((mid.get(k + '|' + p) || 0) >= .25 * trios.get(k + '|' + p)) s.delete(p); if (!s.size) beyond.delete(k); }      // unless some call there on the way
  const joint = partners(n), guests = guestHops(n, runs, hops, joint), ground = new Ground(n), way = new Map(), key = (firm, k) => firm + '|' + k;
  const all = [...hops].map(([k, firms]) => { const [a, b] = ends(k); return { k, a, b, d: miles(a, b), firms: [...firms].sort((u, v) => v[1] - u[1]) }; }).sort((u, v) => u.d - v.d);
  const reach = d => d < 15 ? 1.2 * d + 2 : 1.5 * d + 3, over = (firm, l) => l.slice(1).map((p, i) => [firm, l[i], p]);
  /** The same over the lines of two others that meet, or its own and that of another: the Southern prints Boston right above Washington for its cars that come by the New Haven and the Pennsylvania, and Lynchburg below Knoxville for those that the Norfolk and Western takes on from Bristol. */
  const over_ = (firm, a, b, d) => {
    let best = null; for (const [p, q] of [[a, b], [b, a]]) for (const o of joint.get(firm) || []) { const N = ground.nets.get(o); if (!N?.has(p)) continue; for (const u of [firm, ...joint.get(o) || []]) { const M = ground.nets.get(u); if (u === o || !M?.has(q)) continue;
      for (const c of [...N.keys()].filter(c => c !== p && c !== q && M.has(c) && miles(p, c) + miles(c, q) <= 1.15 * d + 5).sort((x, y) => (n.places[y].pop || 0) - (n.places[x].pop || 0)).slice(0, 3)) {
        const x = ground.path(o, p, c, 1.3 * miles(p, c) + 5), y = x && x.length > 3 && ground.path(u, c, q, 1.3 * miles(c, q) + 5); if (y && y.length > 3 && x.length + y.length > (best?.n || 0)) best = { n: x.length + y.length, l: [...over(o, x), ...over(u, y)] };
      } } }
    return best?.l;
  };
  for (const { k, a, b, d, firms } of all) for (const [firm] of firms) {
    if (guests.has(key(firm, k))) continue; const l = ground.path(firm, a, b, reach(d), beyond.get(k)); if (l && l.length > 2) { way.set(key(firm, k), over(firm, l)); continue; }
    const other = d > 25 && [...joint.get(firm) || []].map(o => [o, ground.path(o, a, b, 1.2 * d + 2)]).filter(([, l]) => l && l.length > 3).sort((u, v) => v[1].length - u[1].length)[0]; if (other) { way.set(key(firm, k), over(...other)); continue; }      // another company's line, printed by this one for its through trains
    const both = train && d > 100 && over_(firm, a, b, d); if (both) { way.set(key(firm, k), both); continue; }
    if (train && d > 125 && firms.every(([, trips]) => trips < 3)) continue;      // Mobile and then El Paso, in a list of connections: that is no line of anybody
    ground.add(firm, a, b); way.set(key(firm, k), [[firm, a, b]]);
  }
  // two stations whose trains run on without a stop are tied to the stations between, and a hop that was the shortest before may then be the way over others
  const direct = l => l.length === 1, short = d => 1.1 * d + 1.8; for (const [firm, net] of ground.nets) {
    const hop = [...net].flatMap(([a, m]) => [...m].filter(([b]) => a < b).map(([b, d]) => [a, b, d])).filter(([, , d]) => d > 1 && d <= NONSTOP).sort((p, q) => p[2] - q[2]), fresh = [];
    for (const [a, b, d] of hop) { ground.drop(firm, a, b); let c = -1; if (!ground.path(firm, a, b, short(d), beyond.get(pair(a, b)))) for (const [p, q] of [[a, b], [b, a]]) if ((c = ground.onto(firm, p, q, short(d))) >= 0) { fresh.push([p, c]); break; } ground.add(firm, a, b); }
    for (const [p, c] of fresh) { ground.add(firm, p, c); if (!way.has(key(firm, pair(p, c)))) way.set(key(firm, pair(p, c)), [[firm, p, c]]); }
    for (const [a, b, d] of hop.reverse()) { const g = key(firm, pair(a, b)); if (!way.has(g) || !direct(way.get(g))) continue; ground.drop(firm, a, b); const l = ground.path(firm, a, b, short(d), beyond.get(pair(a, b))); if (l) way.set(g, over(firm, l)); else ground.add(firm, a, b); }
  }
  const whole = (l, deep = 0) => l.flatMap(s => { const w = way.get(key(s[0], pair(s[1], s[2]))); if (!w || direct(w) || deep > 6) return [s]; return whole(w[0][1] === s[1] ? w : w.slice().reverse().map(([f, a, b]) => [f, b, a]), deep + 1); }); for (const [g, l] of way) if (!direct(l)) way.set(g, whole(l));
  for (const [g, host] of guests) { const [, k] = split(g), [a, b] = ends(k), l = ground.path(host, a, b, reach(miles(a, b)) + 5); way.set(g, l ? over(host, l) : [[host, a, b]]); }

  // 2. who runs over it, and who goes on
  const other = (e, p) => e.a === p ? e.b : e.a;
  const edges = new Map(), turns = new Map(), edge = (firm, a, b) => into(edges, key(firm, pair(a, b)), () => ({ firm, a: Math.min(a, b), b: Math.max(a, b), who: new Set() }));
  for (const { v, l } of runs) {
    let last = null; for (let i = 1; i < l.length; i++) {
      const k = pair(l[i - 1].p, l[i].p), firm = [l[i].firm, l[i - 1].firm].find(o => o && way.has(key(o, k))); if (!firm) { last = null; continue; }
      let steps = way.get(key(firm, k)); if (steps[0][1] !== l[i - 1].p) steps = steps.slice().reverse().map(([f, a, b]) => [f, b, a]);
      for (const [f, a, b] of steps) { const e = edge(f, a, b); e.who.add(v); if (!l[i].by) e.land = true; if (last && last !== e && last.firm === e.firm && (last.a === a || last.b === a)) { const [g, h] = [last, e].sort((p, q) => p.a - q.a || p.b - q.b); into(turns, `${key(g.firm, pair(g.a, g.b))}>${pair(h.a, h.b)}@${a}`, () => ({ at: a, g, h, who: new Set() })).who.add(v); } last = e; }
    }
  }

  if (process.env.EDGES) for (const t of turns.values()) if (n.places[t.at].label === process.env.EDGES) console.log(n.places[t.at].label, t.g.firm.slice(0, 20), [t.g, t.h].map(e => n.places[other(e, t.at)].label + ' ' + e.who.size).join(' | '), 'on', t.who.size);
  // 3. strung together, the surest joints first
  const next = new Map(), joints = [...turns.values()].map(t => { const most = Math.max(t.g.who.size, t.h.who.size); return { ...t, share: t.who.size / most, least: most >= BUSY ? GO_ON_BUSY : GO_ON }; }).filter(t => t.share >= GO_ON_SHORT).sort((p, q) => q.share - p.share || q.who.size - p.who.size);
  const tie = (g, at, h, share) => into(next, g, () => new Map()).set(at, [h, share]);
  const brief = e => { let n_ = 1; for (const p of [e.a, e.b]) { let at = p, z = next.get(e)?.get(at), was = e; for (; z && z[0] !== e && n_ < 4; n_++) { at = other(z[0], at); was = z[0]; z = next.get(was)?.get(at); } } return n_ < 4; };
  for (const few of [false, true]) for (const { at, g, h, share, least } of joints) if ((few ? brief(g) || brief(h) : share >= least) && !next.get(g)?.has(at) && !next.get(h)?.has(at)) { tie(g, at, h, share); tie(h, at, g, share); }      // a stretch of a few towns between two lines is no line: Bethlehem and Allentown, where half of the trains turn off to Philadelphia
  const seen = new Set(), out = [];
  for (const first of edges.values()) {
    if (seen.has(first)) continue; let e = first, at = first.a; const round = new Set([e]); for (let z; (z = next.get(e)?.get(at)) && !round.has(z[0]);) { e = z[0]; at = other(e, at); round.add(e); }      // to one end, and from there to the other
    const stops = [at], line = [], shares = []; for (;;) { line.push(e); seen.add(e); at = other(e, at); stops.push(at); const z = next.get(e)?.get(at); if (!z || seen.has(z[0])) break; shares.push(z[1]); e = z[0]; }
    const ring = (i, j) => { for (let b = i + 1; b <= j + 1; b++) for (let a = i; a < b; a++) if (stops[a] === stops[b]) { let z = a + 1; for (let k = z; k < b; k++) if (miles(stops[a], stops[k]) > miles(stops[a], stops[z])) z = k; return z; } return -1; };      // a line that comes back to a town it has: Ann Arbor, Ypsilanti, Pittsfield, Ann Arbor. It is opened at the town farthest off
    const cut = (i, j) => {      // the hops i to j; a line with too many stations is cut where the fewest trains go on, the likeliest at a city and not far from its middle
      const o = ring(i, j); if (o > i && o <= j) { cut(i, o - 1); cut(o, j); return; }
      if (j - i > LONGEST) { let low = 9, z = -1; for (let k = i + 8; k < j - 8; k++) { const s = shares[k] - .1 * Math.log10(1 + (n.places[stops[k + 1]].pop || 0)) + .3 * Math.abs((k - i) / (j - i) - .5); if (s < low) [low, z] = [s, k]; } if (z >= 0) { cut(i, z); cut(z + 1, j); return; } }
      if (!line.slice(i, j + 1).some(e => e.land)) return; const who = new Set(); for (let k = i; k <= j; k++) for (const v of line[k].who) who.add(v); out.push({ firm: first.firm, train, stops: stops.slice(i, j + 2), who });
    }; cut(0, line.length - 1);
  }
  return turning(n, calling(n, onward(n, folded(n, out)), train));
}

/** The towns a train calls at, one list for each of its runs. */
const callsOf = (n, v) => n.services[v].runs.map(x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && n.places[n.P[c]].lat !== undefined && n.P[c] !== l.at(-1)) l.push(n.P[c]); return l; });
/** The stretches of a line that a train runs over: [the numbers of the stations where it calls, two or more]. Where it calls at towns off the line between two that are not neighbours, it goes there another way. */
function along_(n, stops, at, miles, v) {
  const out = []; for (const l of callsOf(n, v)) {
    let met = new Set(), was = -1, off = []; const put = () => { if (met.size > 1) out.push([...met]); };
    for (const p of l) {
      const i = at.get(p); if (i === undefined) { if (was >= 0) off.push(p); continue; }
      if (off.length && Math.abs(i - was) > 1) { const [a, b] = [Math.min(i, was), Math.max(i, was)], far = off.filter(q => { for (let k = a; k < b; k++) { const m = n.miles(stops[k], stops[k + 1]); if (n.miles(stops[k], q) + n.miles(q, stops[k + 1]) - m < Math.max(6, .3 * m)) return false; } return true; }); if (2 * far.length >= off.length) { put(); met = new Set(); } }
      met.add(i); was = i; off = [];
    } put();
  } return out;
}
/**
 * Where two lines share the last miles into a city, those belong to the one with more trains, and the other would end at the fork: Rockford - Melrose Park, Burlington - Centerville. A line goes on to the city where most of its trains end,
 * when that is near and a line of the company leads there.
 */
function onward(n, list) {
  const by = new Map(), more_ = []; for (const s of list) for (const p of s.stops) into(by, s.firm + '|' + p, () => []).push(s);
  for (const s of list) {
    const at = new Map(s.stops.map((p, i) => [p, i])), length = s.stops.reduce((m, p, i) => i ? m + n.miles(s.stops[i - 1], p) : 0, 0), calls = [...s.who].flatMap(v => callsOf(n, v)).map(l => { const i = l.findIndex(p => at.has(p)), k = l.findLastIndex(p => at.has(p)); return i < k ? { l, i, k, up: at.get(l[i]) < at.get(l[k]) } : null; }).filter(Boolean);
    for (const last of [false, true]) {
      const e = last ? s.stops.at(-1) : s.stops[0], goal = new Map(); let reach = 0;
      for (const { l, i, k, up } of calls) { const out = up === last, p = out ? l.at(-1) : l[0], z = at.get(out ? l[k] : l[i]); if (at.has(p) ? p !== e : Math.abs(z - (last ? s.stops.length - 1 : 0)) > .4 * s.stops.length) continue; reach++; more(goal, p); }
      const [to, k] = [...goal].sort((p, q) => q[1] - p[1])[0] || []; if (reach < BUSY || to === e || at.has(to) || k < .6 * reach) continue; const d = n.miles(e, to); if (d > 25 || d > Math.max(8, .5 * length)) continue;
      const host = (by.get(s.firm + '|' + e) || []).filter(o => o !== s && o.stops.includes(to)).sort((p, q) => q.who.size - p.who.size)[0]; if (!host) continue; const [i, j] = [host.stops.indexOf(e), host.stops.indexOf(to)], way = i < j ? host.stops.slice(i + 1, j + 1) : host.stops.slice(j, i).reverse(); if (way.length > Math.max(6, .6 * s.stops.length) || way.some(p => at.has(p))) continue;
      more_.push([s, last, way]);
    }
  }
  for (const [s, last, way] of more_) s.stops = last ? [...s.stops, ...way] : [...way.slice().reverse(), ...s.stops]; return list;
}

/** Hops that a company prints for cars on another company's train: most of the trains that have them stand, for both towns, in a table of the other company too. -> Map of company|hop -> the other company */
function guestHops(n, runs, hops, joint) {
  const towns = new Map(), called = x => into(towns, x, () => { const s = new Set(); for (let c = n.start[x]; c < n.start[x + 1]; c++) s.add(n.P[c]); return s; }), hosts = new Map(), all = new Map(), out = new Map(), done = new Set();
  for (const { v, l } of runs) {
    const tables = n.services[v].tables; for (let i = 1; i < l.length; i++) { const k = pair(l[i - 1].p, l[i].p); for (const firm of new Set([l[i - 1].firm, l[i].firm])) {
      const g = firm + '|' + k; if (!firm || done.has(g + '|' + v)) continue; done.add(g + '|' + v); more(all, g);
      for (const o of new Set(tables.filter(y => n.operator(y) !== firm && called(y).has(l[i].p) && called(y).has(l[i - 1].p)).map(y => n.operator(y)))) if (o) more(into(hosts, g, () => new Map()), o);
    } }
  }
  // the calls of each company at each town
  const calls = new Map(); for (const [k, m] of hops) for (const [o, c] of m) for (const p of ends(k)) more(into(calls, o, () => new Map()), p, c);
  const busy = (o, k) => Math.min(...ends(k).map(p => calls.get(o)?.get(p) || 0));
  for (const [g, m] of hosts) { const [firm, k] = split(g), [host, count] = [...m].sort((u, v) => v[1] - u[1] || busy(v[0], k) - busy(u[0], k))[0]; if (count >= .5 * all.get(g) && busy(host, k) > busy(firm, k)) out.set(g, host); }
  const there = new Map(); for (const [o, m] of calls) for (const p of m.keys()) into(there, p, () => []).push(o);
  const alone = (firm, host, near) => { for (const [p, c] of calls.get(firm)) if (c > 1 && !calls.get(host).has(p) && near(p)) return false; return true; };
  for (const [k, m] of hops) for (const firm of m.keys()) {
    const g = firm + '|' + k, [a, b] = ends(k), d = n.miles(a, b); if (out.has(g)) continue; const with_ = joint.get(firm), hosts = there.get(a).filter(o => o !== firm && with_?.has(o) && calls.get(o).has(b));
    // the other company has three times as many trains there, and this one has no station of its own in the neighbourhood
    let host = hosts.filter(o => busy(o, k) >= (d < 60 ? 3 : 1.5) * busy(firm, k) && alone(firm, o, p => d < 60 ? Math.min(n.miles(p, a), n.miles(p, b)) < 15 : n.miles(p, a) + n.miles(p, b) < 1.1 * d)).sort((u, v) => busy(v, k) - busy(u, k))[0];
    // or the other one has stations all along the way, and this one none that the other has not: Birmingham, Columbus, Albany, for the City of Miami
    if ((!host || d > 100) && d > 8 && n.isTrain(n.services[runs[0].v].runs[0])) { const between = p => !n.beyond(a, p, 1.15 * d + 2) && n.miles(a, p) + n.miles(p, b) < 1.15 * d + 2 && p !== a && p !== b, along = o => { let c = 0; for (const p of calls.get(o).keys()) if (between(p)) c++; return c; }, mine = [...calls.get(firm)].filter(([p, c]) => c > 1 && between(p)).map(([p]) => p); host = hosts.filter(o => mine.every(p => calls.get(o).has(p))).map(o => [along(o), o]).filter(([c]) => c > 1 + d / 25 && c > 3 * mine.length).sort((u, v) => v[0] - u[0])[0]?.[1] || host; }
    if (host) out.set(g, host);
  }
  // Washington to Alexandria, when all that the company prints beyond Alexandria is on the other's line: this hop is as well
  const at = new Map(); for (const [k, m] of hops) for (const firm of m.keys()) for (const p of ends(k)) into(at, firm + '|' + p, () => []).push(k);
  for (let again = true; again;) { again = false; for (const [k, m] of hops) for (const firm of m.keys()) {
    if (out.has(firm + '|' + k)) continue; for (const p of ends(k)) { const l = at.get(firm + '|' + p).filter(o => o !== k), host = l.length && out.get(firm + '|' + l[0]); if (host && ends(k).every(q => calls.get(host).has(q)) && l.every(o => out.get(firm + '|' + o) === host)) { out.set(firm + '|' + k, host); again = true; break; } }
  } }
  // Shoshone to Ketchum, a few hops far from all the company's own lines and tied to nothing but the other's: they are the other's too
  const own = new Map(); for (const [k, m] of hops) for (const firm of m.keys()) if (!out.has(firm + '|' + k)) into(own, firm, () => new Set()).add(k);
  for (const [firm, set] of own) {
    const by = new Map(), left = new Set(set), groups = []; for (const k of set) for (const p of ends(k)) into(by, p, () => []).push(k);
    for (const k of left) { const l = [k]; left.delete(k); for (let i = 0; i < l.length; i++) for (const p of ends(l[i])) for (const o of by.get(p)) if (left.delete(o)) l.push(o); groups.push(l); }
    const most = Math.max(...groups.map(l => l.length)); for (const l of groups) { if (l.length > 6 || l.length * 8 > most) continue; const near = new Map(); for (const k of l) for (const p of ends(k)) for (const o of at.get(firm + '|' + p)) if (out.has(firm + '|' + o)) more(near, out.get(firm + '|' + o)); const host = [...near].sort((u, v) => v[1] - u[1])[0]?.[0]; if (host) for (const k of l) out.set(firm + '|' + k, host); }
  }
  return out;
}

/** The companies that run trains together. -> Map of company -> the others */
function partners(n) { const out = new Map(); for (const v of n.services) { const l = [...new Set(v.runs.flatMap(x => n.companies(x)))].filter(Boolean); if (l.length > 1) for (const a of l) for (const b of l) if (a !== b) into(out, a, () => new Set()).add(b); } return out; }

/** Two or three towns that all lie on a longer section of the same company, in order, are only expresses on it. */
function folded(n, list) {
  const by = new Map(); for (const s of list) for (const p of s.stops) into(by, s.firm + '|' + p, () => []).push(s);
  const length = (l) => l.reduce((m, p, i) => i ? m + n.miles(l[i - 1], p) : 0, 0), gone = new Set();
  for (const s of list.slice().sort((a, b) => a.stops.length - b.stops.length)) {
    if (s.stops.length > 4) continue; const host = (by.get(s.firm + '|' + s.stops[0]) || []).filter(o => {
      if (o === s || gone.has(o) || o.stops.length <= s.stops.length) return false; const at = s.stops.map(p => o.stops.indexOf(p)); if (at.includes(-1) || !at.every((v, i) => i < 2 || (v > at[i - 1]) === (at[1] > at[0]))) return false;
      return length(o.stops.slice(Math.min(...at), Math.max(...at) + 1)) < 1.8 * length(s.stops) + 6;
    }).sort((a, b) => b.who.size - a.who.size)[0]; if (host) { for (const v of s.who) host.who.add(v); gone.add(s); }
  }
  return list.filter(s => !gone.has(s));
}

/**
 * Who stands in the timetable: every train that calls at two of the stations. One that only shares the last mile, and runs over more of another section, stands there alone:
 * the trains from Newark that come into the terminal of the line from Suffern are in the timetable of Newark. And one that goes from one station of the line to another by other towns does not run on the line there: Madison to Chicago
 * by Rockford, when the line is that by Whitewater.
 */
function calling(n, list, train) {
  const along = s => { let m = 0; return s.stops.map((p, i) => m += i ? n.miles(s.stops[i - 1], p) : 0); }, rides = new Map();      // service -> [[section, miles it runs there, hops, share of the section]]
  for (const s of list) {
    const at = new Map(s.stops.map((p, i) => [p, i])), miles = along(s); for (const v of s.who) {
      let first = 1e9, last = -1; for (const met of along_(n, s.stops, at, miles, v)) { const [i, j] = [Math.min(...met), Math.max(...met)]; if (last < first || miles[j] - miles[i] > miles[last] - miles[first]) [first, last] = [i, j]; }
      if (last > first) into(rides, v, () => []).push([s, miles[last] - miles[first], last - first, (miles[last] - miles[first]) / (miles.at(-1) || 1), first === 0 || last === s.stops.length - 1 ? [s.stops[first], s.stops[last]] : null]);
    }
  }
  const on = new Map(); for (const [v, l] of rides) { const most = Math.max(...l.map(o => o[1])); for (const [s, m, hops, share, tail] of l) if (!(hops <= 2 && share < .12 && m < .5 * most) && !(tail && share < .3 && l.some(o => o[1] >= 2 * m && o[0] !== s && tail.every(p => o[0].stops.includes(p))))) into(on, s, () => []).push(v); }
  return list.filter(s => on.has(s)).map(s => ({ firm: s.firm, train, stops: s.stops, services: on.get(s).sort((a, b) => a - b) }));
}

/**
 * Taylorsville and Garden City, where only the buses to the south call, on the line from Indianapolis to Louisville: a short timetable with trains one way, though both of its ends lie on a line of the company that has trains both ways. It is no line of
 * its own. Its stations and trains go to that line. So does a line of two or three towns that all lie on a longer one of the same company (after the lines have got their owners).
 */
function taken(n, list) {
  const by = new Map(), length = l => l.reduce((m, p, i) => i ? m + n.miles(l[i - 1], p) : 0, 0), key = (s, p) => `${s.firm}|${s.train}|${p}`, gone = new Set(); for (const s of list) for (const p of s.stops) into(by, key(s, p), () => []).push(s);
  // the trains of one way, and of the other
  const ways = s => { const at = new Map(s.stops.map((p, i) => [p, i])), out = [0, 0]; for (const v of s.services) { let up = 0; for (const x of n.services[v].runs) { let was = -1; for (let c = n.start[x]; c < n.start[x + 1]; c++) { const i = at.get(n.P[c]); if (i === undefined) continue; if (was >= 0 && i !== was) up += i > was ? 1 : -1; was = i; } } if (up) out[up > 0 ? 0 : 1]++; } return out; };
  for (const s of list.filter(s => !s.inner && s.stops.length <= 9).sort((a, b) => a.stops.length - b.stops.length)) {
    const [a, b] = [s.stops[0], s.stops.at(-1)], [x, y] = ways(s), one = Math.min(x, y) <= .25 * Math.max(x, y), d = length(s.stops); if (s.stops.length > 4 && !one) continue;
    const hosts = (by.get(key(s, a)) || []).filter(o => {
      if (o === s || gone.has(o) || o.services.length < s.services.length || o.stops.length < 3) return false; const at = s.stops.map(p => o.stops.indexOf(p)), [i, j] = [at[0], at.at(-1)]; if (i < 0 || j < 0 || i === j) return false; const m = length(o.stops.slice(Math.min(i, j), Math.max(i, j) + 1)); if (m > 1.5 * d + 4 || d > 1.5 * m + 4) return false;
      const on = at.filter(v => v >= 0); return on.every((v, k) => !k || (v > on[k - 1]) === (j > i)) && (on.length === at.length || one);
    }).sort((p, q) => (p.inner || 0) - (q.inner || 0) || q.services.length - p.services.length); if (!hosts.length) continue; gone.add(s);
    for (const o of hosts) {
      for (const p of s.stops) if (!o.stops.includes(p)) { const [i, j] = [o.stops.indexOf(a), o.stops.indexOf(b)].sort((p, q) => p - q); let best = null; for (let k = i; k < j; k++) { const more = n.miles(o.stops[k], p) + n.miles(p, o.stops[k + 1]) - n.miles(o.stops[k], o.stops[k + 1]); if (!best || more < best[0]) best = [more, k]; } o.stops.splice(best[1] + 1, 0, p); into(by, key(o, p), () => []).push(o); }
      if (!o.inner || o === hosts[0]) o.services = [...new Set([...o.services, ...s.services])].sort((p, q) => p - q);
    }
  }
  return list.filter(s => !gone.has(s));
}

/** The locals of a long section in a section of their own: those that run between one of its ends and the farthest station, up to about its middle, where TURN of them turn back. The long one keeps what goes beyond it. */
function turning(n, list) {
  const queue = list.slice(), out = [], lines = new Map(); for (const s of list) for (const v of s.services) into(lines, v, () => []).push(s); while (queue.length) {
    const s = queue.shift(), z = s.stops.length - 1, at = new Map(s.stops.map((p, i) => [p, i])); out.push(s); let m = 0; const miles = s.stops.map((p, i) => m += i ? n.miles(s.stops[i - 1], p) : 0); if (z < 7 || m < 40 || s.services.length < 4 * TURN) continue;
    const found = new Map(), calls = v => into(found, v, () => along_(n, s.stops, at, miles, v)), spans = new Map(s.services.map(v => { const l = calls(v).flat(); return [v, l.length ? [Math.min(...l), Math.max(...l)] : [0, z]]; }));
    for (const top of [true, false]) {
      const reach = v => { const [i, j] = spans.get(v); return top ? j : z - i; }, far = k => top ? miles[k] : m - miles[z - k], turns = new Map(); for (const v of s.services) more(turns, reach(v)); let cut = 0;
      for (const [k, c] of turns) if (c >= TURN && k > cut && k > 2 && far(k) <= HALF * m) cut = k; if (!cut) continue; const local = new Set(s.services.filter(v => reach(v) <= cut)); if (local.size < 2 * TURN || s.services.length - local.size < 2 * TURN) continue;
      const [a, b] = top ? [0, cut] : [z - cut, z]; queue.push({ firm: s.firm, train: s.train, inner: true, stops: s.stops.slice(a, b + 1), services: s.services.filter(v => local.has(v) || calls(v).some(l => { const on = l.filter(i => i >= a && i <= b), [i, j] = [Math.min(...on), Math.max(...on)]; return on.length > 1 && (miles[j] - miles[i] >= .3 * (miles[b] - miles[a]) || !lines.get(v).some(o => o !== s && o.stops.includes(s.stops[i]) && o.stops.includes(s.stops[j]))); })) }); s.services = s.services.filter(v => !local.has(v));
    }
  } return out;
}

/** Who stands beside whom: the companies of one section, and those that run a train together. -> Map of company -> Map of company -> how often */
function neighbours(n, tables) {
  const meet = new Map(), met = (l, by) => { for (const a of l) for (const b of l) if (a !== b) more(into(meet, a, () => new Map()), b, by); };
  for (const s of tables.sections) { const l = new Map(); for (const id of s.services) more(l, tables.firmIn(n.services[id], s)); const firms = [...l.keys()].filter(Boolean); if (firms.length > 1) met(firms, Math.min(...l.values())); }
  for (const v of n.services) { const firms = [...new Set(v.runs.flatMap(x => n.companies(x)))].filter(Boolean); if (firms.length > 1) met(firms, 1); } return meet;
}

/** tools/checked.txt: what was looked up in the scans, "address: what is printed there". */
export const notes = () => Object.fromEntries(fs.readFileSync(new URL('checked.txt', import.meta.url), 'utf8').split('\n').filter(l => /^[a-z0-9][^ ]*: /.test(l)).map(l => { const i = l.indexOf(': '); return [l.slice(0, i), l.slice(i + 2).trim()]; }));

/** The timetables of a network, as the site has them: { list: the sections, tables: the Timetables of them, file: what is written }. A section belongs to the company whose stations are along it. trains: only those of the trains */
export function listed(n, trains = false) {
  const ops = new Map(n.ops.map((o, i) => [o, i])), steps = l => l.map((v, i) => i ? v - l[i - 1] : v);
  const written = () => ({ sections: list.map(s => [ops.get(s.firm), +s.train, s.stops, steps(s.services), undefined, +!!s.inner]), colours: [] }); let list = (trains ? [true] : [true, false]).flatMap(train => sectionsOf(n, train)).filter(s => s.firm), file = written(), tables = new Timetables(n, file);
  // none of its trains is in a table of that company: it is the line of those that print them, unless that company has stations of its own all along the way (Jacksonville to Albany, for the City of Miami)
  // and more of them than theirs: from Atlanta to Augusta runs the Georgia Railroad, which has them all, though the Southern has some not far off
  const stations = new Map(); for (const s of tables.sections) if (s.train) for (const p of s.stops) into(stations, s.firm, () => new Set()).add(p);
  const along = (o, s) => { const [a, b] = tables.ends(s), d = n.miles(a, b); let k = 0; for (const p of stations.get(o) || []) if (!s.at.has(p) && n.miles(a, p) + n.miles(p, b) < 1.15 * d + 2) k++; return k; };
  const better = (l, s) => l.map(([o]) => [along(o, s), o]).sort((p, q) => q[0] - p[0])[0], lined = (l, s) => { const [a, b] = tables.ends(s), d = n.miles(a, b), k = along(s.firm, s); return s.train && d > 25 && k > 1 + d / 25 && k >= better(l, s)[0]; };
  // a line whose trains all belong to other companies goes to the one of them that has a line there, not to one that only prints the train
  const near = (o, s) => { const [a, b] = tables.ends(s), d = n.miles(a, b); let k = 0; for (const p of stations.get(o) || []) if (n.miles(a, p) + n.miles(p, b) < d + 80) k++; return k; };
  for (let again = true, pass = 0; again && pass < 4; pass++) { again = false; tables.sections.forEach((s, i) => {
    const l = tables.firmsOf(s); if (!l.length || l.some(([o]) => o === s.firm) || lined(l, s)) return; const [k, best] = better(l, s), o = !s.train ? l[0][0] : k > along(s.firm, s) ? best : l.find(([o]) => near(o, s) > 2)?.[0]; if (!o) return;
    s.firm = o; file.sections[i][0] = ops.get(s.firm); again = true; if (s.train) for (const p of s.stops) into(stations, s.firm, () => new Set()).add(p);
  }); }
  tables.sections.forEach((s, i) => { list[i].firm = s.firm; }); list = taken(n, list); file = written(); tables = new Timetables(n, file);
  return { list, tables, file };
}
if (process.argv[1]?.endsWith('sections.mjs')) {
  const data = new URL(`../${process.env.DATA || 'docs/data'}/`, import.meta.url), read = f => JSON.parse(fs.readFileSync(new URL(f, data), 'utf8')), n = new Network(read('places.json'), read('network.json'), read('runs.json')), started = Date.now(), label = p => n.places[p].label;
  const towns = process.argv.slice(2), { list, tables, file } = listed(n), ops = new Map(n.ops.map((o, i) => [o, i]));
  const title = s => `${s.train ? 'train' : 'bus'} ${label(s.stops[0])} - ${label(s.stops.at(-1))}, ${s.stops.length} stations, ${s.firm}`, days = s => ['weekday', 'saturday', 'sunday'].map(d => tables.count(s, d));
  for (const t of towns) { console.log('##', t); for (const s of tables.sections) if (s.stops.some(p => label(p) === t)) console.log('  ', title(s), days(s).map(v => v.join('/')).join(' ')); }
  if (!towns.length) {
    const flags = []; let there = 0, off = 0; for (const s of tables.sections) { if (!tables.has(s)) continue; const w = days(s), worst = Math.max(...w.map(([a, b]) => Math.abs(a - b) - Math.max(1, .2 * Math.max(a, b)))); there += w[0][0] + w[0][1]; off += Math.abs(w[0][0] - w[0][1]); if (worst > 0) flags.push([worst, `${title(s)}: weekdays ${w[0].join(' and ')}, Saturdays ${w[1].join(' and ')}, Sundays ${w[2].join(' and ')}`]); }
    fs.writeFileSync(new URL('../work/sections.txt', import.meta.url), flags.sort((a, b) => b[0] - a[0]).map(f => f[1]).join('\n') + '\n');
    const trips = new Map(); for (const v of n.services) for (const o of new Set(v.runs.flatMap(x => n.companies(x)))) if (o) more(trips, o); file.colours = [...colours(trips, neighbours(n, tables))].map(([o, c]) => [ops.get(o), c]);
    tables.sections.forEach((s, i) => { file.sections[i][4] = DAYS.flatMap(([d]) => tables.count(s, d)); }); file.checked = notes(); write(file, n.ops, n.places.map(p => p.name)); file.via = Object.fromEntries(new Timetables(n, file).list().filter(s => s.via.length).map(s => [s.id, s.via])); fs.writeFileSync(new URL('sections.json', data), JSON.stringify(file)); console.log({ sections: list.length, trains: list.filter(s => s.train).length, with_timetable: tables.sections.filter(s => tables.has(s)).length, trips: there, uneven: flags.length, more_one_way: off, seconds: (Date.now() - started) / 1000 });
  }
}

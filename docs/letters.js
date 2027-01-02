// The letters on the page of a train: one for the train itself, one for each of its branches, and one for each way that through cars go, the same wherever they are.
// Every letter begins at one stop and ends at another, and never both in the branch: what does so is a train of its own. No letter goes on by ferry or bus: that is a connection, with a line but no letter, and a train or a car ends at the stop before it.
import { order, proper, railed } from './network.js?v=9e45d37f';

/** -> { theirs, aside, ends, parts, told, passing, names, holds, marks, still }; ends: the first and the last stop of a line where the train is */
export function lettered(net, web) {
  const { lanes } = web, main = lanes[0], bus = !net.isTrain(net.tripOf[web.nodes[0].c]), itself = proper(web);
  const theirs = l => bus ? l.beyond : l.whose?.length > 1 && l.others.reduce((k, o) => k + o.z - o.a + 1, 0) === l.whose.length - 1;      // all of this line is another trip
  const aside = l => { const by = l === main || bus || !l.from === !l.to ? '' : l.from ? l.nodes[0].by : l.by; return by && l.nodes.slice(l.from ? 0 : 1).every(q => q.by) ? by : ''; };      // no line of the train: a bus from one of its stops, or a ferry
  const ends = l => { const s = l === main && !bus ? itself : bus ? l.nodes : railed(l.nodes); return [s[0], s.at(-1)]; };
  // on the lines of through trains each way that the cars go: C from Columbus to Norfolk, D from Cleveland to Roanoke, both on the line that comes in at Portsmouth. The same cars on the line that comes in and on the one that goes out have one letter, those of two lines that come in, one over the Pennsylvania and one over the New York Central, have two
  const ways = new Map(lanes.map(l => [l, bus ? [] : (l.go || []).map(([a, b, sure]) => ({ a, b, sure, far: net.miles(a, b) || 0 })).sort((a, b) => b.far - a.far)])), side = l => l === main ? 0 : l.to ? 1 : 2, sides = new Map(), next = l => (l.to || l.from)?.lane;
  // the cars from Wichita to Denver begin on the branch that the Colorado Eagle has from Wichita, though only its main line goes on in another train: they are on the branch too
  for (const [l, r] of [...ways]) for (const o of [...r]) for (const end of [false, true]) {
    if (itself.some(q => q.p === (end ? o.b : o.a))) continue;      // the train itself is there, and no other line is asked
    const p = end ? o.b : o.a, has = t => t.nodes.some(q => q.p === p), way = t => { const l_ = []; for (let n = 9; t && t !== l && t !== main; t = next(t)) { if (!n-- || !(end ? t.from && !t.to : t.to && !t.from)) return []; l_.push(t); } return t ? l_ : []; };
    if (!lanes.some(t => has(t) && ways.get(t).some(e => e.a === o.a && e.b === o.b))) for (const t of lanes.filter(t => t !== l && has(t) && !aside(t)).map(way).find(w => w.length) || []) if (!ways.get(t).some(e => e.a === o.a && e.b === o.b)) ways.get(t).push(o);
  }
  // cars that go only a part of the way of others, over the same lines, have no letter: those to Pasco are in the train to Portland with the ones that go there. short: these, [from, to, whether a list says so]
  const all_ = new Map(), short = []; for (const [l, r] of ways) for (const o of r) { const k = `${o.a} ${o.b}`, e = all_.get(k) || all_.set(k, { o, k, on: new Set() }).get(k); e.on.add(l); }
  // the towns that the cars of one way go by, in their order: on the main line only from where they come to it, and as far as where they leave it
  const path = e => e.path ??= (() => { const ins = [...e.on].filter(l => l !== main && l.to?.lane === main && !l.from), outs = [...e.on].filter(l => l !== main && l.from?.lane === main && !l.to), at = (p, d) => d > 0 ? main.nodes.findIndex(q => q.p === p) : main.nodes.findLastIndex(q => q.p === p), a = ins.length ? main.nodes.indexOf(ins[0].to) : Math.max(0, at(e.o.a, 1)), z = outs.length ? main.nodes.indexOf(outs[0].from) : (k => k < 0 ? main.nodes.length - 1 : k)(at(e.o.b, -1));
    return [...[...e.on].filter(l => l !== main && !outs.includes(l)).flatMap(l => l.nodes), ...main.nodes.slice(a, z + 1), ...outs.flatMap(l => l.nodes)].map(q => q.p); })();
  const part_of = (o, w) => { const t = path(w), i = t.indexOf(o.a); return i >= 0 && t.indexOf(o.b, i + 1) > i; };
  for (const e of [...all_.values()].sort((a, b) => a.o.far - b.o.far)) {
    if (![...all_.values()].some(w => w !== e && w.o.far >= e.o.far && part_of(e.o, w))) continue; all_.delete(e.k); short.push([e.o.a, e.o.b, e.o.sure]); for (const [l, r] of ways) ways.set(l, r.filter(o => `${o.a} ${o.b}` !== e.k));
  }
  for (const [l, r] of ways) for (const o of r) { const k = `${o.a} ${o.b}`; (sides.get(k) || sides.set(k, [[], [], []]).get(k))[side(l)].push(l); }
  // a line that another one of the cars runs into on the same side, that from Sarasota for those of Fort Myers, is no way of its own, unless they begin there too: only the outermost lines tell cars apart
  const outer = (own, o) => own.filter(l => !own.some(k => k !== l && next(k) === l) || l.nodes.some(q => q.p === (l.to ? o.a : o.b))), leads = (t, l, own) => { for (let n = 9; n-- && own.includes(t); t = next(t)) if (t === l) return true; };
  const keys = (l, o) => { const k = `${o.a} ${o.b}`, m = sides.get(k), own = m[side(l)], tips = outer(own, o); return tips.length > 1 ? tips.flatMap((t, i) => leads(t, l, own) ? [`${k} ${i}`] : []) : Array.from({ length: Math.max(1, ...m.map(s => outer(s, o).length)) }, (_, i) => `${k} ${i}`); };
  // the letters of a line: its own, where it is not all another train, and those of the cars
  const parts = new Map(lanes.map(l => { const r = ways.get(l).flatMap(o => keys(l, o).map(key => ({ ...o, key }))); return [l, [...(theirs(l) && r.length ? [] : [{ key: l }]), ...r]]; })), holds = (l, k) => parts.get(l).some(o => o.key === k), names = new Map();
  // the head of a line describes the letters that begin on it, and names those that come from another line and go on over this one; what joins farther down is described on its own line
  const far_ = l => { let n = 0; for (let t = next(l); t && n < 9; t = next(t)) n++; return n; };      // over how many other lines a line comes to the train
  // cars begin on the line that brings them in and end on the one that takes them away, though the train itself may be at both places too
  const on = (k, end) => { const l_ = lanes.filter(l => holds(l, k)); return [...l_.filter(l => end ? l.from && !l.to : l.to && !l.from).sort((a, b) => far_(b) - far_(a)), ...l_, main]; }, stop = (k, p, end) => on(k, end).flatMap(l => l.nodes).find(q => q.p === p), headed = order(web).filter(r => r.head && !r.again && !aside(r.lane) && (lanes.length > 1 || r.lane.go && !bus)).map(r => r.lane).sort((a, b) => (b === main) - (a === main));
  const home = o => { const l_ = on(o.key).filter(l => headed.includes(l) && holds(l, o.key)), l = stop(o.key, o.a)?.lane; return l_.includes(l) ? l : l_[0]; };
  const told = new Map(headed.map(l => [l, parts.get(l).filter(o => o.key === l || home(o) === l)])), further = l => l.from || !told.get(l).length ? parts.get(l).filter(o => !told.get(l).includes(o)) : [];
  for (const list of [told, parts]) for (const l of headed) for (const { key } of list.get(l)) if (!names.has(key)) names.set(key, names.size < 26 ? String.fromCharCode(65 + names.size) : String(names.size + 1));
  // where each begins and ends: stop -> [{ key, does: 'start' | 'end' | 'from' | 'to', place }]; from and to: a town that is not on the page
  const marks = new Map(), nth = k => [...names.keys()].indexOf(k), put = (q, key, does, place = null) => { const m = marks.get(q) || marks.set(q, []).get(q); m.push({ key, does, place }); };
  const first = l => l !== main && l.from && !l.nodes[0]?.by ? first(l.from.lane) : ends(l)[0], last = l => l !== main && l.to && !l.by ? last(l.to.lane) : ends(l)[1];
  // a branch that leaves the line of through cars before the train itself begins has come from the start of that line
  const before = (a, q) => a.lane !== q.lane || a.lane.nodes.indexOf(a) <= a.lane.nodes.indexOf(q);
  if (!bus) for (const l of lanes) if (names.has(l) && l.nodes.length) {
    let a = first(l), b = last(l); if (l.from?.lane === main && !before(a, l.from)) a = main.nodes[0]; if (l.to?.lane === main && !before(l.to, b)) b = main.nodes.at(-1);
    put(a, l, 'start'); put(b, l, 'end');
  }
  const done = new Set(); for (const [l, own] of parts) for (const r of own) if (r.key !== l && names.has(r.key) && !done.has(r.key)) { done.add(r.key); for (const [p, start] of [[r.a, true], [r.b, false]]) {
    const q = stop(r.key, p, !start), l_ = on(r.key, !start); if (q) { put(q, r.key, start ? 'start' : 'end'); continue; }
    const o = (start ? l_.find(l => !l.from) : l_.find(l => l !== main && !l.to) || main)?.nodes.at(start ? 0 : -1); if (o) put(o, r.key, start ? 'from' : 'to', p);
  } }
  for (const m of [...marks.values(), ...parts.values()]) m.sort((a, b) => nth(a.key) - nth(b.key));
  // the letters that are on a line behind stop q, and the stop they all go to: the cars that have come in by then, without those that have left
  const still = (l, q) => {
    const at = q => q && q.lane === l ? l.nodes.indexOf(q) : -1, i = at(q), on = (k, does) => [...marks].filter(([, m]) => m.some(e => e.key === k && e.does === does)).map(([s]) => at(s)).filter(n => n >= 0), by = (k, end) => lanes.filter(o => o !== l && holds(o, k)).map(o => at(o[end])).filter(n => n >= 0);
    const all = [...names.keys()].filter(k => { const came = on(k, 'start'), left = [...on(k, 'end'), ...on(k, 'to'), ...by(k, 'from')], here = holds(l, k); return ([...came, ...on(k, 'from'), ...by(k, 'to')].some(n => n <= i) || here && l.from && !came.length) && !left.some(n => n <= i) && (left.length || here && l.to); });
    return { keys: all, to: all.every(k => on(k, 'end').includes(l.nodes.length - 1)) ? l.nodes.at(-1) : null };
  };
  const passing = l => { const keys = further(l).map(o => o.key), z = l.nodes.at(-1); return { keys, to: keys.every(k => marks.get(z)?.some(e => e.key === k && e.does === 'end')) ? z : null }; };
  return { short, bus, theirs, aside, ends, parts, told, passing, names, holds, marks, still };
}

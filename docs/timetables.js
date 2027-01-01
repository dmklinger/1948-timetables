// The timetables: sections of line (tools/sections.mjs), all ways between two towns, who runs over them, what joins them, the ways out of a town, and the companies with their lines. No page code in here; the build uses it for its counts too.
import { DAY, mod, word, over, strip } from './network.js?v=54dc5309';

const LEAST = 3;      // a section with fewer trains than this in both directions together has no timetable: whoever wants to go there is sent to the train itself
const FAR = 100, FEW = 4;      // miles, and trains each way on a weekday: a train that goes farther, or has no more than so many beside it, is shown with its return
const UNEVEN = .25;   // as many trains go one way as the other. When the difference is a bigger share than this, some were probably misread
const into = (map, key, make) => { if (!map.has(key)) map.set(key, make()); return map.get(key); };
/** The kinds of day to choose from: the key, the name, the day of the week that a search for it takes, and its days as bits, Sunday first. */
export const DAYS = [['', 'Any day', null, 127], ['weekday', 'Weekday', 2, 62], ['saturday', 'Saturday', 6, 64], ['sunday', 'Sunday', 0, 1]];
const kind = day => DAYS.find(d => d[0] === day) || DAYS[0];
/** Whether something that runs on the days of `mask` runs on a day of that kind ('' for any). */
export const runsOn = (mask, day) => !day || (mask & kind(day)[3]) > 0;
/** The day of the week, 0-6, to search on; null for any. */
export const dayOf = day => kind(day)[2];

/** Numbers in their order, each moved as little as can be (those of more weight the least) until number i is gap(i) beyond the one before it. */
const apart = (list, gap, weight = []) => {
  let sum = 0; const off = list.map((_, i) => sum += i ? gap(i) : 0), blocks = [], mean = b => b.s / b.w;
  list.forEach((x, i) => { const w = weight[i] || 1; let b = { s: w * (x - off[i]), w, n: 1 }; while (blocks.length && mean(blocks.at(-1)) >= mean(b)) { const a = blocks.pop(); b = { s: a.s + b.s, w: a.w + b.w, n: a.n + b.n }; } blocks.push(b); });
  return blocks.flatMap(b => Array(b.n).fill(mean(b))).map((x, i) => x + off[i]);
};

/** What several of a kind are called (Network.modeOf). */
export const MANY = { train: 'trains', bus: 'buses', boat: 'boats', plane: 'planes' };
/** Does one of these trains stand five minutes or more at station k? Then both of its times are given there. */
const waits = (trips, k) => trips.some(t => t.cells[k] && t.cells[k].dep - t.cells[k].arr >= 5);

/** The trips without a name that have more than a few beside them: of the same company, by train or by bus, between the same two towns. The build writes them down (tools/share_runs.mjs), for it takes a drawing of every trip to know: four seconds, each time a page was opened. */
export function crowded(net) {
  const groups = new Map(); for (const v of net.trips) if (!v.title) { const l = net.mine(v)[0]?.nodes; if (!l?.length) continue; const k = `${net.modeOf(v.runs[0])}|${net.ownerOf(v)}|${l[0].p}|${l.at(-1).p}`; (groups.get(k) || groups.set(k, []).get(k)).push(v.id); }
  return [...groups.values()].filter(l => l.length > FEW).flat().sort((a, b) => a - b);
}
export class Timetables {
  /** net: Network; data: sections.json, { sections: [[company, train?, places, services, trains each way on any day, a weekday, a Saturday, a Sunday], inner: a part of a longer one, for the trains that turn back there], colours: [[company, colour]], shorts: [the short name of every company], called: { company: [other names it goes by] }, via: { section: [the towns by which it is known from others with the same two ends] }, checked: { address: what the scan shows } } */
  constructor(net, data) {
    this.net = net; const sum = l => { let k = 0; return l.map(d => k += d); };
    this.sections = data.sections.map(([firm, train, stops, services, counts, inner], id) => ({ id, inner: !!inner, firm: net.ops[firm], train: !!train, stops, services: sum(services), counts, at: placed(stops) }));
    this.inks = new Map(data.colours.map(([firm, ink]) => [net.ops[firm], ink])); this.shorts = new Map((data.shorts || []).map((s, i) => [net.ops[i], s])); this.called = data.called || {}; this.told = data.via; this.notes = data.checked || {};
    this.byService = new Map(); for (const s of this.sections) for (const v of s.services) into(this.byService, v, () => []).push(s);
    this.byPlace = new Map(); for (const s of this.sections) for (const p of s.stops) into(this.byPlace, p, () => []).push(s);
    const known = new Map(); net.track = (a, b, firm) => { const key = `${a},${b},${firm}`; if (!known.has(key)) known.set(key, this.track(a, b, firm)); return known.get(key); };
  }
  /**
   * Whose line a train is on between two towns, when a table of `firm` prints it. The Atlantic Coast Line printed its trains from New York on, but they ran there over the Pennsylvania: a company without
   * a line of its own at both towns gives way to the one with the most trains over both.
   */
  track(a, b, firm) {
    const at = p => (this.byPlace.get(p) || []).filter(s => s.train), x = at(a), y = at(b), has = (l, o) => l.some(s => s.firm === o); if (!x.length || !y.length || has(x, firm) && has(y, firm)) return firm; const m = new Map();
    for (const s of x) if (has(y, s.firm)) m.set(s.firm, Math.max(m.get(s.firm) || 0, s.services.length * (s.at.has(b) ? 4 : 1))); const [host, trains] = [...m].sort((p, q) => q[1] - p[1])[0] || [firm, 0]; return trains >= LEAST ? host : firm;
  }
  /** What somebody found who looked a train, or the one that comes back, up in the scan because the two are not alike, or a timetable where more go one way than the other (tools/checked.txt). '' when nobody has. */
  checked(v) { const { net, notes } = this; return notes[net.address(v)] || (w => w?.turn === v.id && notes[net.address(w)])(net.returnOf(v)) || ''; }
  /** What is said of the trains of a way that are a guess. */
  guess(way) { const { net } = this; for (const v of way.services) for (const x of net.services[v].runs) { const t = net.guess(x); if (t) return t; } return ''; }
  checkedLine(pair) { return this.notes[pair.slug] || pair.ways.flatMap(w => w.of).map(q => this.notes[this.address(q)]).find(Boolean) || ''; }
  /** The companies with a line of their own at both towns: Map of company -> how many trains it has over it, half of them where the two towns are on different lines of it. */
  claims(a, b) {
    this.claimed ??= new Map(); const key = a < b ? `${a},${b}` : `${b},${a}`; if (this.claimed.has(key)) return this.claimed.get(key); const at = p => (this.byPlace.get(p) || []).filter(s => s.train), y = at(b), out = new Map();
    for (const s of at(a)) { const near = s.at.has(b) ? s.services.length : Math.min(s.services.length, Math.max(0, ...y.filter(o => o.firm === s.firm).map(o => o.services.length))) / 2; if (near) out.set(s.firm, Math.max(out.get(s.firm) || 0, near)); } this.claimed.set(key, out); return out;
  }
  /** How many trains of a company go from one town to the other on one of its lines. */
  covering(a, b, firm) {
    const { net } = this, spans = s => s.spans ??= s.services.map(v => { let lo = Infinity, hi = -1; for (const x of net.services[v].runs) for (let c = net.start[x]; c < net.start[x + 1]; c++) { const i = s.at.get(net.P[c]); if (i !== undefined) { if (i < lo) lo = i; if (i > hi) hi = i; } } return [lo, hi]; });
    return Math.max(0, ...(this.byPlace.get(a) || []).filter(s => s.train && s.firm === firm && s.at.has(b)).map(s => { const [i, j] = [s.at.get(a), s.at.get(b)].sort((x, y) => x - y); return spans(s).filter(([lo, hi]) => lo <= i && j <= hi).length; }));
  }
  /** The companies one rides with from line a of a run to line b, in that order: not those that bring the train to a. */
  firmsBetween(a, b) { const l = new Set(); for (let c = a; c < b; c++) l.add(this.firmAt(c)); return [...l].filter(Boolean); }
  /** The company on whose line a train leaves at line c: as its drawing has it, which the build made out for the train and its return together. */
  firmAt(c) {
    const { net } = this, v = net.service(net.tripOf[c]), p = net.P[c], t = mod(net.T[c]), firm = v ? net.firmOn(v, p, t) : undefined; if (firm !== undefined) return firm;
    const own = net.operator(net.source_(c)), q = this.nextStop(c); return q < 0 || p < 0 || !net.isTrain(net.tripOf[c]) ? own : net.track(p, q, own);
  }
  /** The colour of a company, the same everywhere on the site. */
  ink(firm) { return this.inks.get(firm) || '#6b6b6b'; }
  /** What a company is called on the pages: Milw, Burl, IGL (tools/companies.txt). */
  short(firm) { return this.shorts.get(firm) || this.fullName(firm); }
  /** All that a company goes by beside its full name, the short name first: Burl, Burlington, CB&Q. */
  names(firm) { return [this.short(firm), ...this.called[this.net.ops.indexOf(firm)] || []]; }
  /** Its name in full, as the keys give it: Milwaukee Road, New York Central System; of a name with another in brackets the one that says more than the short one, or is not as long. */
  fullName(firm) { const m = /^(.*?) \((.*)\)$/.exec(firm), s = !m ? firm : m[2] === this.shorts.get(firm) || m[1].length < m[2].length || /^[A-Z][a-z]+$/.test(m[2]) && /Railway Company/.test(m[1]) ? m[1] : m[2]; return s.replace(/,? (Co\., )?(Inc|Ltd)\.?$/, ''); }
  /** Has it a timetable? */
  has(s) { const [a, b] = this.count(s); return a + b >= LEAST; }
  /** Where there is none: the train that runs there, the one with most of its stations. */
  trip(s) { return s.services.map(id => this.net.services[id]).reduce((a, b) => b.runs.length > a.runs.length ? b : a); }
  /** The sections that have a timetable, those with the most trains first. via: the towns by which each is known from others with the same two ends. */
  list() {
    if (this.all) return this.all; const m = new Map(); for (const s of this.sections) if (this.has(s)) into(m, this.endsKey(...this.ends(s), s.train), () => []).push(s);
    for (const l of m.values()) for (const s of l) s.via = this.told ? this.told[s.id] || [] : l.length > 1 ? this.via(s, l.filter(o => o !== s)) : [];      // found once, by sections.mjs: it takes a second, and the search needs it at the first letter
    return this.all = [...m.values()].flat().sort((a, b) => total(b) - total(a));
  }
  endsKey(a, b, train) { return `${Math.min(a, b)},${Math.max(a, b)},${train}`; }
  /** How many trains run each way on such a day. */
  count(s, day = '') { if (!s.counts) return this.grid(s).map(w => w.trips.filter(t => runsOn(t.days, day)).length); const k = 2 * DAYS.findIndex(d => d[0] === day); return [s.counts[k], s.counts[k + 1]]; }
  /** Many more trains one way than the other on a weekday: the difference, or 0. */
  uneven(s) { return this.apart(...this.count(s, 'weekday')); }
  /** The same for two numbers. */
  apart(a, b) { const off = Math.abs(a - b); return off > Math.max(1, UNEVEN * Math.max(a, b)) ? off : 0; }

  /* ---------- addresses ---------- */
  /** 'suffern-ny-and-new-york-ny': the two ends. Where several sections have the same ends, the one with the most trains has the plain address and the others their company's name behind it. */
  address(s) { this.addresses(); return s.slug; }
  addresses() {
    if (this.slugs) return this.slugs; const m = this.slugs = new Map(), name = p => word(this.net.places[p].label);
    for (const s of this.sections.slice().sort((a, b) => b.services.length - a.services.length)) {
      const plain = `${name(s.stops[0])}-and-${name(s.stops.at(-1))}`, back = `${name(s.stops.at(-1))}-and-${name(s.stops[0])}`, kind = s.train ? '' : '-bus'; let slug = plain + kind;
      if (m.has(slug) || m.has(back + kind)) slug = `${plain}-${word(s.firm)}${kind}`; for (let k = 2, own = slug; m.has(slug); k++) slug = `${own}-${k}`; s.slug = slug; m.set(slug, s);
    }
    return m;
  }
  /**
   * The timetable with this address -> { pair, way: the one of its ways that is meant }, or null; no way where nothing runs all the way. 'madison-wi-and-chicago-il' has the two towns, the first one on top, whether or not they are the ends of a
   * section; an address with a company behind the towns is that of one section. key: the way that the address names besides.
   */
  find(slug, key = '') {
    const own = this.addresses().get(slug); let l = this.towns(slug); if (l && own && this.endsKey(...l) !== this.endsKey(...this.ends(own))) l = [own.stops[0], own.stops.at(-1)];      // two towns of one name: those of the timetable
    if (!l && !own) return null; const pair = this.pair(...(l || this.ends(own)), l ? !slug.endsWith('-bus') : own.train); return { pair, way: pair.ways.find(w => w.key === key) || !l && pair.ways.find(w => w.of.includes(own)) || pair.main };
  }
  /** The two towns of an address, or null. */
  towns(slug) {
    if (!this.places) { this.places = new Map(); for (const p of this.net.places) if (!this.places.has(word(p.label))) this.places.set(word(p.label), p.id); }
    for (let i = slug.indexOf('-and-'); i > 0; i = slug.indexOf('-and-', i + 1)) { const [a, b] = [slug.slice(0, i), slug.slice(i + 5).replace(/-bus$/, '')].map(t => this.places.get(t)); if (a !== undefined && b !== undefined && a !== b) return [a, b]; } return null;
  }
  /** The two ends of a section, for its name. */
  ends(s) { return [s.stops[0], s.stops.at(-1)]; }

  /* ---------- a train and its sections ---------- */
  /** The sections a train or bus runs over, in the order of its main line, then those of its branches. */
  of(v) {
    if (v.over) return v.over; const order = new Map(), l = this.net.diagram(v).nodes; l.forEach((q, i) => { if (!order.has(q.p)) order.set(q.p, i); });
    const rank = s => { const on = s.stops.filter(p => order.has(p)).map(p => order.get(p)); return on.length ? Math.min(...on) + Math.max(...on) : 1e9; }; return v.over = (this.byService.get(v.web) || []).slice().sort((a, b) => rank(a) - rank(b));
  }
  /**
   * The timetables beside the stops of a drawing of v: [{ line: a section, or the timetable of two towns, from, to: where it begins and ends among the stops, counted from 0, before, after: the town where it ends beyond them, or -1 where they
   * are its ends }]. First that of the whole way, then the sections, those with the most stations first. They overlap. nodes: [{ p, c }].
   *
   * A timetable goes both ways, and so a train and its return stand in the same ones. What both call at is laid side by side, one list of towns for the two, and a section stands beside it that has both trains; one that has only one of
   * the two, where no other covers the way. So both pages show the same. An end at a station that only the other calls at lies between two stops: 3.5. Where an express runs past every section stands the timetable of the two stops on either side, and one for the whole stretch where no section is beside several stops in a row.
   */
  along(nodes, v) {
    const { net } = this, on = nodes.map((q, i) => [q.p, i]).filter(([p]) => p >= 0); if (on.length < 2) return []; const train = net.isTrain(net.tripOf[nodes[0].c]), w = v && this.twin(v), own = on.map(([p]) => p), other = w ? this.likest(w, own) : [];
    const rows = weave(other.length > 1 ? [own, other] : [own]), here = [], both = []; let k = 0; rows.forEach((r, i) => { if (r.on.includes(0)) { here.push(i); r.i = on[k++][1]; } if (r.on.length > 1 || other.length < 2) both.push(i); });
    const spot = i => { if (rows[i].i !== undefined) return rows[i].i; let a = i, b = i; while (a >= 0 && rows[a].i === undefined) a--; while (b < rows.length && rows[b].i === undefined) b++; return a < 0 ? 0 : b >= rows.length ? nodes.length - 1 : (rows[a].i + rows[b].i) / 2; };
    const has = (line, v) => v && (line.ways ? line.ways.some(w => w.services.includes(v.web)) : this.byService.get(v.web)?.includes(line)), out = [], covered = new Set(), take = o => { out.push(o); for (let i = o.a; i < o.z; i++) covered.add(i); };
    const two = (a, z) => { const [p, q] = [rows[a].p, rows[z].p], line = p !== q ? this.pair(p, q, train) : null; return line && (has(line, v) || has(line, w)) ? { line, a, z, before: -1, after: -1 } : null; };
    const all = [...new Set([v, w].flatMap(o => o && this.byService.get(o.web) || []))].filter(s => this.has(s)).map(line => {
      const l = rows.map((r, i) => i).filter(i => line.at.has(rows[i].p)), [a, z] = [l[0], l.at(-1)]; if (l.length < 2 || rows[a].p === rows[z].p) return null; const [i, j] = [line.at.get(rows[a].p), line.at.get(rows[z].p)], [first, last] = i < j ? this.ends(line) : this.ends(line).reverse();
      return { line, a, z, before: first === rows[a].p ? -1 : first, after: last === rows[z].p ? -1 : last, size: l.length, one: line.inner || other.length > 1 && !(has(line, v) && has(line, w)) };
    }).filter(Boolean).sort((a, b) => a.one - b.one || b.size - a.size);
    for (const o of all) { let free = !o.one; for (let i = o.a; i < o.z && !free; i++) free = !covered.has(i); if (free) take(o); }
    out.sort((a, b) => b.size - a.size); const [a, z] = [both[0], both.at(-1)]; if (both.length > 1 && !out.some(o => o.a === a && o.z === z && o.before < 0 && o.after < 0)) { const o = two(a, z); if (o) out.unshift(o); }
    // what no section covers has one timetable, that of its first and its last town, not one for every two stops
    const open = i => { for (let k = both[i - 1]; k < both[i]; k++) if (covered.has(k)) return false; return both.length > 2; }, glue = (i, j) => { const o = two(both[i], both[j]); if (o) out.push(o); else if (j - i > 1) { const m = i + j >> 1; glue(i, m); glue(m, j); } };
    for (let i = 1; i < both.length; i++) if (open(i)) { const from = i - 1; while (i + 1 < both.length && open(i + 1)) i++; if (from || i < both.length - 1 || !out.length) glue(from, i); }
    const [head, foot] = [here[0], here.at(-1)];      // a town that only the other one calls at, before the first of these stops or after the last, is beyond them
    return out.map(({ line, a, z, before, after }) => ({ line, from: spot(a), to: spot(z), before: before < 0 && a < head ? rows[a].p : before, after: after < 0 && z > foot ? rows[z].p : after })).filter(o => o.to > o.from);
  }
  /**
   * The timetables beside one lane of a drawing of v, for the stops that are shown: those of the whole lane as far as they reach there, and first the one from the first of these stops to the last. -> [{ line, nodes: the stops shown, from, to, before,
   * after as in along(), first, last: the towns that the timetable has at its ends, the way this train goes }]
   */
  beside(v, lane, shown = () => true) {
    const l = strip(lane), own = l.filter(shown); if (own.length < 2) return []; const a = l.indexOf(own[0]), z = l.indexOf(own.at(-1)), all = this.along(l, v), part = own.length < l.length, out = [];
    if (part) out.push(...this.along(own, v).slice(0, 1).filter(o => !o.from && o.to === own.length - 1 && o.before < 0 && o.after < 0)); const whole = o => (o.line.ends || this.ends(o.line)).join();
    for (const o of all) { const from = Math.max(o.from, a), to = Math.min(o.to, z); if (to - from < .5 || part && o.line.ways && o.from < a || out.some(q => whole(q) === whole(o))) continue; out.push({ line: o.line, from: from - a, to: to - a, before: o.before >= 0 ? o.before : o.from < a ? l[Math.floor(o.from)].p : -1, after: o.after >= 0 ? o.after : o.to > z ? l[Math.ceil(o.to)].p : -1 }); }
    return out.map(o => { const [p, q] = o.line.ends || this.ends(o.line), turned = o.after >= 0 ? o.after === p : o.before >= 0 ? o.before === q : own[Math.round(o.to)].p === p || own[Math.round(o.from)].p === q; return { ...o, nodes: own, first: turned ? q : p, last: turned ? p : q }; });
  }
  /**
   * Of the timetables beside a lane only the largest: the one that has most of it, the one between the towns farthest apart where several do, and then others only for what is left. One that was found beside a part of the lane, where the cars are in one train,
   * goes on along it as far as the lane has its stops, whatever they are in there: from Washington to Petersburg, though in Richmond the train of another company takes them over.
   */
  largest(list, lane, shown = () => true) {
    const l = strip(lane).filter(shown), left = new Set(l.keys()), out = []; left.delete(0); const on = (o, p, i, d) => { if (p < 0) return i; let k = i + d; while (l[k] && l[k].p !== p) k += d; const between = l.slice(Math.min(i, k) + 1, Math.max(i, k)); return l[k] && (!o.line.at || between.filter(q => o.line.at.has(q.p)).length >= between.length / 2) ? k : i; };
    const all = list.map(o => { let [a, z] = [o.nodes[Math.floor(o.from)], o.nodes[Math.ceil(o.to)]].map(q => l.indexOf(q)); const b = on(o, o.before, a, -1), e = on(o, o.after, z, 1); o = { ...o, nodes: l, from: b < a ? b : a + o.from % 1, to: e > z ? e : z - (Math.ceil(o.to) - o.to), before: b < a ? -1 : o.before, after: e > z ? -1 : o.after }; a = b; z = e; return { o, hops: Array.from({ length: Math.max(0, z - a) }, (_, i) => a + 1 + i), far: this.net.miles(o.first, o.last) || 0 }; });
    for (;;) { const new_ = s => s.hops.filter(h => left.has(h)).length, best = all.map(s => [new_(s), s]).sort(([m, s], [n, t]) => n - m || t.far - s.far)[0]; if (!best?.[0]) return out; out.push(best[1].o); for (const h of best[1].hops) left.delete(h); }
  }
  /** The train or bus that comes back, where the two are each other's return, or null. */
  twin(v) { const w = this.net.returnOf(v); return w?.turn === v.id ? w : null; }
  /** How a train or bus comes back: { trip, kind }. 'pair': in one that is its own return, or is as good as that. 'longer': in one that goes farther. null: nothing is known to. */
  wayBack(v) {
    const w = this.net.returnOf(v); if (!w) return null; if (w.turn === v.id) return { trip: w, kind: 'pair' }; const [here, there] = this.unlike(v, w); return { trip: w, kind: !here.length && there.length ? 'longer' : 'pair' };
  }
  /** The towns of the line or way of w that has most of the towns of a list, turned to go the way of the list. */
  likest(w, list) {
    const web = this.net.diagram(w), at = new Map(list.map((p, i) => [p, i])); let best = null; for (const l of [...web.lanes.filter(l => !l.beyond).map(l => l.nodes), ...(web.lanes.length > 1 ? web.ways : [])]) {
      const towns = l.map(q => q.p).filter(p => p >= 0), n = new Set(towns.filter(p => at.has(p))).size; if (!best || n > best.n || n === best.n && towns.length < best.towns.length) best = { n, towns };
    }
    if (!best || best.n < 2) return []; const on = best.towns.filter(p => at.has(p)); return at.get(on[0]) > at.get(on.at(-1)) ? best.towns.slice().reverse() : best.towns;
  }
  /**
   * Must a train be shown with its way back? One with a name, with branches or with a long way has a return of its own, and the two are mirrors. The trains of a busy local line are all alike:
   * there only as many must go as come back, and the timetable shows that. One that ends where it began has come back by itself.
   */
  returns(v) { const { net } = this, { first, last } = net.headOf(v); if (net.P[first] === net.P[last] && net.P[first] >= 0) return false; return !!v.title || net.forks(v) || (net.miles(net.P[first], net.P[last]) ?? 0) > FAR || Math.max(0, ...this.of(v).map(s => Math.min(...this.count(s, 'weekday')))) <= FEW; }
  /**
   * Is the return of a train or bus one of its own? That of one with a name is, and of one that has few beside it, or whose number is the next one: No. 155 and No. 156. In a big group of the same company between the same towns any other would do as well, and the timetable shows how often they go.
   */
  specific(v) {
    const { net } = this, w = net.returnOf(v); if (!w || v.title || w.title) return !!w; this.crowd ??= new Set(net.crowd || crowded(net));
    return !this.crowd.has(v.id) && !this.crowd.has(w.id) || w.turn === v.id && net.miles(...net.mine(v)[0].nodes.filter((_, i, l) => !i || i === l.length - 1).map(q => q.p)) > FAR && Math.abs(parseInt(net.numberOf(v)) - parseInt(net.numberOf(w))) === 1;
  }
  /** Where a train and its return go by different lines: [the towns of the one, those of the other], the biggest one or two of each, in the order of the ride. null: they go the same way, or one has no town that would tell. */
  lines(v, w) {
    const { net } = this, [a, b] = [v, w].map(v => net.mine(v)[0].nodes.map(q => q.p)), off = (l, o) => l.filter((p, i) => { if (!i || i === l.length - 1 || o.includes(p)) return false; const k = l.slice(0, i).findLast(p => o.includes(p)), m = l.slice(i + 1).find(p => o.includes(p)); if (k === undefined || m === undefined) return false; const s = [o.indexOf(k), o.indexOf(m)].sort((a, b) => a - b), on = o.slice(s[0], s[1] + 1); return on.length > 1 && on.slice(1).every((q, j) => { const d = net.miles(on[j], q); return net.miles(on[j], p) + net.miles(p, q) - d > Math.max(12, .15 * d); }); });
    const two = [off(a, b), off(b, a)]; return two.every(l => l.length) ? two.map(l => { const big = l.slice().sort((p, q) => net.places[q].pop - net.places[p].pop || net.places[q].count - net.places[p].count).slice(0, 2); return l.filter((p, i) => big.includes(p) && l.indexOf(p) === i); }) : null;
  }
  /** The towns where one of two trains begins or ends that the other does not call at: [those of v, those of w]. Two mirrors have none. */
  unlike(v, w) {
    const { net } = this, ends = o => [...new Set(net.mine(o).flatMap(l => [!l.from && l.nodes[0].p, !l.to && l.nodes.at(-1).p]).filter(p => p >= 0 && p !== false))], only = (o, q) => { const on = net.mine(q).flatMap(l => l.nodes.map(q => q.p)); return ends(o).filter(p => !on.some(r => r === p || (net.miles(p, r) ?? 99) < 8)); };
    return [only(v, w), only(w, v)];
  }
  /** Is the way back the mirror of the way out? Its main line has the same ends, and every branch of one is a branch of the other, turned round. -> { same, ends, branches: the towns that only one of them has } */
  mirrors(v, w) {
    const { net } = this, near = (p, q, m) => p === q || (net.miles(p, q) ?? 99) < m, turn = { to: 'from', from: 'to', by: 'by' }, all = [v, w].map(o => net.mine(o)), arms = l => l.slice(1).map(({ from, to, nodes }) => ({ kind: from && to ? 'by' : from ? 'to' : 'from', p: (from && to ? nodes[nodes.length >> 1] : from ? nodes.at(-1) : nodes[0]).p }));
    const [a, b] = all.map(l => l[0]?.nodes || []); if (!a.length || !b.length) return { same: false, ends: [], branches: [] }; const ends = [[a[0], b.at(-1)], [a.at(-1), b[0]]].filter(([x, y]) => !near(x.p, y.p, 20)).flatMap(l => l.map(q => q.p)), [x, y] = all.map(arms), only = (l, m) => l.filter(q => !m.some(o => o.kind === turn[q.kind] && near(o.p, q.p, 40))).map(q => q.p), branches = [...only(x, y), ...only(y, x)];
    return { same: !ends.length && !branches.length, ends, branches };
  }
  /** Where a trip goes from line c on: the first section it runs over from there, the one that has the most of its stops, and which way. -> { section, to: the end it runs towards } or null */
  onward(c) {
    const { net } = this, x = net.tripOf[c], e = net.start[x + 1]; let best = null; for (const s of this.byService.get(net.serviceOf[x]) || []) {
      let i, k = c; while (k < e && (i = s.at.get(net.P[k])) === undefined) k++; let to = -1, on = 0; for (let z = k + 1; z < e; z++) { const j = s.at.get(net.P[z]); if (j === undefined || j === i) continue; on++; if (to < 0) to = j > i ? s.stops.at(-1) : s.stops[0]; }
      if (on && (!best || k < best.k || k === best.k && on > best.on)) best = { section: s, to, k, on };
    } return best;
  }
  /**
   * The ways out of a place, for the departures of a board: { train, to: the farthest town that at least half of them call at, pair: the timetable to there, or null, way: the one of its ways, or null where it has only one, count, via: the
   * towns by which it is known, on: [[place, trains]] where those go that go on from there, firms: [[company, trains]], ends: [[place, trains]] where they go, angle: 0 north, 90 east, trip: one of them }. The busiest first. Departures are together that run over the same section of line first;
   * an express that runs past its stations goes that way too. Two ways to the same town are the two ways of its timetable: what is drawn here can be looked up there.
   */
  directions(place, rows) {
    const { net } = this, out = new Map(), more = (m, k, n = 1) => m.set(k, (m.get(k) || 0) + n), most = m => [...m].sort((a, b) => b[1] - a[1]), known = p => p >= 0 && net.places[p].lat !== undefined;
    const fresh = d => ({ ...d, count: 0, firms: new Map(), ends: new Map(), next: [], paths: [], rows: [] }), take = (d, r, path) => { d.count++; d.rows.push(r); d.paths.push(path); d.next.push(this.nextStop(r.call)); more(d.firms, this.firmAt(r.call)); for (const c of r.ends) if (net.P[c] >= 0 && net.P[c] !== place) more(d.ends, net.P[c]); };
    for (const r of rows) {
      const path = this.path(r, place); if (!path.length) continue; const on = this.onward(r.call), train = net.isTrain(r.trip), mode = net.modeOf(r.trip);
      take(into(out, mode + (on ? `${on.section.id}>${on.to}` : `>${path[0]}`), () => fresh({ section: on?.section || null, to: on ? on.to : path.at(-1), train, mode })), r, path);
    }
    const join = (host, d) => { d.rows.forEach((r, i) => take(host, r, d.paths[i])); for (const [k, o] of out) if (o === d) out.delete(k); };
    // a few that follow a busier line, or run past its stations
    const list = [...out.values()].sort((a, b) => a.count - b.count), along = (d, o) => { const on = new Set(o.paths.flat()); return d.paths.filter(l => { const first = l.slice(0, 6); return first.filter(p => on.has(p)).length >= .6 * first.length; }).length; };
    list.forEach((d, i) => {
      if (d.count > FEW && d.section) return; const main = most(d.firms)[0][0], later = list.slice(i + 1).filter(o => o.mode === d.mode && o.section && (o.count > d.count || !d.section)); const host = d.section ? null : later.map(o => [along(d, o), o]).filter(([k]) => 2 * k > d.count).sort((a, b) => b[0] - a[0] || b[1].count - a[1].count)[0]?.[1];
      const h = host || d.count <= FEW && later.filter(o => o.firms.has(main) && 2 * d.next.filter(p => this.past(place, o, p)).length > d.count).at(-1); if (h) join(h, d);
    });
    // where they go: the farthest town that half of them call at, and to which a timetable has most of them; without one, just the farthest
    const goals = new Map(); for (const d of out.values()) {
      const m = new Map(); for (const l of d.paths) for (const p of l) more(m, p); const least = d.count < 3 ? d.count : d.count / 2, far = [...m].filter(([, n]) => n >= least).map(([p]) => p).sort((p, q) => (net.miles(place, q) ?? 0) - (net.miles(place, p) ?? 0)); d.to = far[0] ?? d.to; d.pair = null;
      for (const p of far.slice(0, 12)) { const pair = this.pair(place, p, d.train), on = new Set(pair.ways.flatMap(w => w.services)); if (2 * d.rows.filter(r => on.has(net.serviceOf[r.trip])).length >= d.count) { d.to = p; d.pair = pair; break; } }
      const key = `${d.mode}>${d.to}`, host = goals.get(key); if (host) { host.pair ||= d.pair; d.rows.forEach((r, i) => take(host, r, d.paths[i])); } else goals.set(key, d);
    }
    // the ways of that timetable; one that is not in it, because it ends before that town, takes the way it has the most stations of
    const all = []; for (const d of goals.values()) {
      const ways = d.pair?.ways || []; if (ways.length < 2) { all.push({ ...d, way: null }); continue; } const on = ways.map(w => new Set(w.services)), l = ways.map(way => fresh({ ...d, way }));
      d.rows.forEach((r, i) => { let k = on.findIndex(s => s.has(net.serviceOf[r.trip])); if (k < 0) { const own = this.firmAt(r.call), fit = ways.map(w => d.paths[i].filter(p => w.at.has(p) && p !== d.to).length + (w.firms.some(([o]) => o === own) ? .5 : 0)); k = fit.indexOf(Math.max(...fit)); } take(l[k], r, d.paths[i]); }); all.push(...l.filter(o => o.count));
    }
    for (const d of all) {
      const past = d.paths.filter(l => l.includes(d.to)), m = new Map(); for (const l of past) for (const p of l.slice(0, l.indexOf(d.to))) more(m, p); d.via = d.way ? d.way.via : this.telling([...m].filter(([, n]) => 2 * n >= past.length).map(([p]) => p), [], [place, d.to]);
      const on = new Map(); d.rows.forEach((r, i) => { const e = net.P[r.ends[0]], z = d.paths[i].indexOf(d.to); if (z >= 0 && d.paths[i].indexOf(e) > z) more(on, e); }); d.on = most(on); d.angle = this.heading(place, d); d.trip = net.tripOn(d.rows[0].trip, d.rows[0].call); d.firms = most(d.firms); d.ends = most(d.ends);
    } return all.sort((a, b) => b.count - a.count);
  }
  /**
   * The ways out of a town as a compass: the town in the middle, and each way going out to its name in the direction it really takes, moved only as far as the ways beside it need room. The names stand in a circle around the town, those
   * east of it on the right and those west of it on the left; a way that goes almost straight up or down may have its name on the other side when that side has more room, all ways to one town together.
   * list: the ways; wide: width of the page; name: the least width of a name; tall, low: height of a name in full and on one line; thick: how wide a way is drawn.
   * -> { high: height of it all, middle: how far down the town stands in it, line: height of a name, brief: names on one line, ways: [{ d, east: name on the right, x, y: the name, from the middle, curve: the way from the town to its name, four points of a curve }] }
   */
  compass(list, { wide, name, tall, low, thick }) {
    const rad = Math.PI / 180, gap = 8, turn = a => (a % 360 + 360) % 360, north = d => Math.cos(d.angle * rad), sides = [[], []]; for (const d of list) sides[+(turn(d.angle) < 180)].push(d);
    for (const v of [1, -1]) for (let again = true; again;) {      // above and below the town each side by side
      const room = l => l.filter(d => v * north(d) > .7).length, a = +(room(sides[1]) > room(sides[0])), b = 1 - a, steep = sides[a].filter(d => v * north(d) > .95).sort((p, q) => v * (north(q) - north(p))); again = false;
      for (const { to } of steep) { const l = steep.filter(d => d.to === to); if (room(sides[b]) + l.length < room(sides[a])) { sides[a] = sides[a].filter(d => !l.includes(d)); sides[b].push(...l); again = true; break; } }
    }
    const rows = Math.max(...sides.map(l => l.length)), large = name => Math.max(44, wide / 2 - name - gap), brief = rows * tall > Math.max(420, 2 * (large(name) + gap + tall)), high = brief ? low : tall, most = large(brief ? 1.35 * name : name), r = Math.min(most, Math.max(64 + 3 * list.length, (rows - 2) * high / 2)), out = r + gap, edge = out + high / 2 - 6;
    // around the town: in the order of the compass, begun after the widest gap
    const l = list.slice().sort((p, q) => turn(p.angle) - turn(q.angle) || p.to - q.to || q.count - p.count), n = l.length, step = l.map((d, i) => turn(d.angle - l[(i || n) - 1].angle) || (n > 1 ? 0 : 360)), first = step.indexOf(Math.max(...step)), round = [...l.slice(first), ...l.slice(0, first)];
    const at = []; round.forEach((d, i) => at.push(i ? at[i - 1] + turn(d.angle - round[i - 1].angle) : turn(d.angle))); const room = round.map((d, i) => ((thick(d) + thick(round[(i || n) - 1])) / 2 + 5) / r / rad), full = room.reduce((a, b) => a + b, 0), tight = Math.min(1, 330 / full);
    const rim = apart(at, i => room[i] * tight, round.map(d => d.count)), ways = round.map((d, i) => ({ d, rim: rim[i], east: sides[1].includes(d) }));
    const from = w => { const a = turn(w.east ? w.rim : -w.rim); return a > 270 ? a - 360 : a; }, halves = [false, true].map(east => ways.filter(w => w.east === east).sort((p, q) => from(p) - from(q)));
    for (const side of halves) {      // the names, each at the end of its way, or as near to that as the others let it be
      const k = side.length, end = Math.max(edge + high, (k - 1) * high / 2), y = apart(side.map(w => -edge * Math.cos(from(w) * rad)), () => high);
      for (let i = 0; i < k; i++) y[i] = Math.max(y[i], -end + i * high); for (let i = k; i--;) y[i] = Math.min(y[i], end - (k - 1 - i) * high); side.forEach((w, i) => { w.y = y[i]; });
    }
    const [a, b] = halves; if (a.length && b.length) for (const [p, q, v] of [[a[0], b[0], -1], [a.at(-1), b.at(-1), 1]]) for (const [w, o] of [[p, q], [q, p]]) if (-v * Math.cos(from(w) * rad) > .92 && v * o.y > v * w.y) w.y = o.y;      // what goes straight up or down has its name as high or low as the one across
    for (const side of halves) {
      const k = side.length;
      const beside = (k - 1) * high <= 2 * edge; side.forEach(w => {
        const a = from(w) * rad; w.x = beside ? Math.max(16, .7 * out * Math.sin(a), Math.sqrt(Math.max(0, out ** 2 - Math.max(0, Math.abs(w.y) - high / 2) ** 2))) : out; const [ux, uy] = [Math.sin(a), -Math.cos(a)], [x, z] = [w.x - 5, w.y], far = Math.hypot(x, z);
        const off = Math.min(1, Math.abs(Math.atan2(x, -z) - a) / rad / 30), back = .4 * far, [hx, hy] = [x - Math.min(back, .6 * x) * (ux + (1 - ux) * off), z - back * uy * (1 - .7 * off)]; w.curve = [[0, 0], [ux * .55 * far, uy * .55 * far], [hx, hy], [x, z]].map(([x, y]) => [w.east ? x : -x, y]);      // straight where the name lies in its direction, else it bends and comes to the name from the side
      });
    }
    const over = Math.max(8, ...ways.map(w => high / 2 - w.y)), under = Math.max(8, ...ways.map(w => high / 2 + w.y)); return { brief, line: high, middle: over, high: over + under, ways };
  }
  /** The towns a departure goes on to, in their order; where none of them is known, the town where it ends. Empty where it leads nowhere that is known. */
  path({ trip, call, ends }, place) { const { net } = this, l = []; for (let c = call + 1; c < net.start[trip + 1]; c++) { const p = net.P[c]; if (p >= 0 && p !== place && net.places[p].lat !== undefined && !l.includes(p)) l.push(p); } if (l.length) return l; const end = net.P[ends[0]]; return end >= 0 && end !== place ? [end] : []; }
  /**
   * The towns by which one way is known from the others, in their order, at most `most` of them and not close together: the most important, but none that every other way has as well. The bigger a town is, the more trains and buses call there and the more of this way's own do, the more
   * important it is; and the fewer of the other ways have it, the more it tells. Where another way has the first one too, the second is one that tells these two apart: by Milwaukee go the North Western and the Milwaukee Road. Not one near an end, which is a suburb, nor one that lies
   * behind it. others: for each other way the Set of its towns; calls: how many trains of this way call at a town.
   */
  telling(towns, others, ends, { calls = () => 1, most = 2 } = {}) {
    const { net } = this, off = (p, q) => net.miles(p, q) ?? 0, all = off(...ends), near = Math.max(8, Math.min(40, .18 * all)), without = (p, ways) => ways.length ? ways.filter(o => !o.has(p)).length / ways.length : 1, own = towns.filter(p => without(p, others)), on = own.filter(p => !ends.some(e => off(p, e) < near || off(p, e) > 1.1 * all)), l = on.length ? on : own.filter(p => !ends.some(e => off(p, e) < 8));
    const worth = p => (net.places[p].pop || .3) * Math.sqrt(net.places[p].count) * calls(p), out = []; let left = others; while (out.length < most) {
      const free = l.filter(p => !out.some(q => p === q || off(p, q) <= .12 * all)), best = (ways, among = free) => among.map(p => [worth(p) * without(p, ways) ** 2, p]).filter(([w]) => w > 0).sort((a, b) => b[0] - a[0])[0]?.[1], p = left.length ? best(left) ?? best(others) : best(others, free.filter(p => without(p, others) === 1)) ?? best(others); if (p === undefined) break; out.push(p); left = left.filter(o => o.has(p));
    } return l.filter(p => out.includes(p));
  }
  /** The same for a section or a way w and all others between the same two towns. A town where hardly a train of a timetable calls does not count for it: a train or two may come by another way. */
  via(w, others, most = 2) {
    const calls = w => { if (w.calls) return w.calls; const m = new Map(); for (const g of this.grid(w)) g.stops.forEach((q, k) => { const n = g.trips.filter(t => t.cells[k]).length; if (n) m.set(q.p, (m.get(q.p) || 0) + n); }); return w.calls = m; };
    const inner = w => w.stops.slice(1, -1), main = w => { const m = calls(w), l = inner(w), top = Math.max(0, ...l.map(p => m.get(p) || 0)); return l.filter(p => (m.get(p) || 0) >= .1 * top); }, ends = [w.stops[0], w.stops.at(-1)], o = { calls: p => calls(w).get(p) || .1, most };
    const l = this.telling(main(w), others.map(o => new Set(main(o))), ends, o); return l.length ? l : this.telling(inner(w), others.map(o => new Set(inner(o))), ends, o);
  }
  /** The next town a train calls at after line c. */
  nextStop(c) { const { net } = this, e = net.start[net.tripOf[c] + 1]; for (let k = c + 1; k < e; k++) if (net.P[k] !== net.P[c] && net.places[net.P[k]]?.lat !== undefined) return net.P[k]; return -1; }
  /** Does the way from a place to the town q lead over the line of the direction o? q is a station of it, or lies behind one. */
  past(place, { section, to }, q) {
    const { net } = this, i = section.at.get(place), z = section.at.get(to), all = net.miles(place, q); if (q < 0 || all == null) return false; if (section.at.has(q)) return i === undefined || (section.at.get(q) > i) === (z > i);
    return section.stops.some((p, k) => { if (p === place || i !== undefined && (k > i) !== (z > i)) return false; const d = net.miles(place, p); return (d > 12 || d > .25 * all) && d + net.miles(p, q) < 1.06 * all + 1; });
  }
  /** The direction of a way out of a town: the one in which its trains leave, turned a little to where they go in the end. By Seattle to Chicago is north, and right of the trains that end at Seattle. */
  heading(place, { paths, to }) {
    const rad = Math.PI / 180; let x = 0, y = 0; for (const l of paths) { const a = this.angle(place, l) * rad; x += Math.sin(a); y += Math.cos(a); }
    const first = Math.atan2(x, y) / rad, on = (this.angle(place, [to]) - first + 900) % 360 - 180; return (first + Math.max(-15, Math.min(15, on / 6)) + 360) % 360;
  }
  /** Which way a trip leaves a town: towards the first of its towns more than twenty miles out, or the last if that is nearer. */
  angle(p, path) {
    const { net } = this, a = net.places[p], b = net.places[path.find(q => net.miles(p, q) > 20) ?? path.at(-1)]; return b?.lat === undefined || a.lat === undefined ? 90 : (Math.atan2((b.lon - a.lon) * Math.cos(a.lat * Math.PI / 180), b.lat - a.lat) * 180 / Math.PI + 360) % 360;
  }

  /* ---------- the grid ---------- */
  /**
   * The timetable of a section: each way { stops: [{ p, waits }], trips }. A trip is one train between these stations: { service: its drawing, trip: whose it is there, run, cells, from, to, days, firm }. cells: for every station null, or the lines
   * where it calls (c, out) and when it gets there and leaves (arr, dep). from, to: where it comes from and goes on to beyond the section, all its branches. Two printings of one train are one trip.
   */
  grid(s) {
    if (s.grid) return s.grid; const n = s.stops.length, ways = [[], []];
    for (const id of s.services) for (const t of this.tripsOf(this.net.services[id], s)) ways[t.back].push(t);
    return s.grid = this.rows(s.stops, ways.map(l => this.ordered(this.once(l, s.firm), n)));
  }
  /** The two ways of a timetable, as grid() has them, with a row for every station where one of their trains stops, and for no other. all: the stations the way the first list goes. */
  rows(all, lists) {
    const n = all.length, used = all.map((_, i) => lists.some((l, back) => l.some(t => t.cells[back ? n - 1 - i : i])));
    return lists.map((l, back) => {
      const rows = all.map((_, k) => k).filter(k => used[back ? n - 1 - k : k]), trips = rows.length < n ? l.map(t => ({ ...t, cells: rows.map(k => t.cells[k]) })) : l;
      return { back, stops: rows.map((k, r) => ({ p: all[back ? n - 1 - k : k], waits: waits(trips, r) })), trips };
    });
  }
  /**
   * What stands on the page of a timetable: each way of grid() with the trains of one day, and a row only for the stations where one of these stops. A station where none does that way, but some do on the way back, has no row there,
   * and the other table says so (only).
   * Where the trains use more than one station of a town each has a row of its own, s: its name, '' where the tables do not say: Chicago (Central Station) 11:00, Chicago (63rd Street) 11:10.
   * -> [{ back, a, b: the towns from which and to which this way goes, stops: [{ p, s, waits, only }], trips }]
   */
  sheet(w, day = '') {
    const ways = this.grid(w).map(g => ({ ...g, trips: g.trips.filter(t => runsOn(t.days, day)) })), names = this.stationRows(ways), key = q => `${q.p},${q.s}`;
    const both = ways.map(({ back, stops, trips }) => {
      const rows = stops.flatMap((q, k) => trips.some(t => t.cells[k]) ? (l => back ? l.slice().reverse() : l)(names.get(q.p)).map(s => ({ k, p: q.p, s })) : []), split = (v, q) => v && names.get(q.p).length > 1 ? this.at(v, q.s) : v;
      const l = trips.map(t => ({ ...t, cells: rows.map(q => split(t.cells[q.k], q)) })), used = rows.map((_, r) => r).filter(r => l.some(t => t.cells[r])); if (used.length < rows.length) for (const t of l) t.cells = used.map(r => t.cells[r]);
      return { back, a: stops[0].p, b: stops.at(-1).p, stops: used.map((r, i) => ({ p: rows[r].p, s: rows[r].s, waits: waits(l, i), only: false })), trips: l };
    }), at = both.map(g => new Set(g.stops.map(key))); both.forEach((g, i) => { if (both[1 - i]?.trips.length) for (const q of g.stops) q.only = !at[1 - i].has(key(q)); }); return both;
  }
  /** What a train does at one station of a town: a cell with the lines for it alone, or null. */
  at(v, s) { const l = v.calls.filter(([c]) => this.net.stationOf(c) === s); return l.length ? { c: l[0][0], out: l.at(-1)[0], arr: l[0][1], dep: l.at(-1)[1], calls: l } : null; }
  /** The stations of every town of a timetable in the order in which the trains of the first way come to them: Map of town -> [name]. Of two that no train has both of, the one with more trains stands first. */
  stationRows(ways) {
    const { net } = this, out = new Map(), all = new Map(); for (const { back, stops, trips } of ways) stops.forEach((q, k) => { for (const t of trips) if (t.cells[k]) { const l = [...new Set(t.cells[k].calls.map(([c]) => net.stationOf(c)))]; into(all, q.p, () => []).push(back ? l.reverse() : l); } else into(all, q.p, () => []); });
    for (const [p, seen] of all) {
      const many = new Map(), first = new Map(); for (const l of seen) l.forEach((s, i) => { many.set(s, (many.get(s) || 0) + 1); for (const o of l.slice(i + 1)) first.set(`${s}>${o}`, (first.get(`${s}>${o}`) || 0) + 1); }); if (many.size < 2) { out.set(p, [...many.keys(), ''].slice(0, 1)); continue; }
      const rest = [...many.keys()].sort((a, b) => many.get(b) - many.get(a)), l = [], n = (a, b) => first.get(`${a}>${b}`) || 0; while (rest.length) { const i = Math.max(0, rest.findIndex(s => rest.every(o => o === s || n(o, s) <= n(s, o)))); l.push(...rest.splice(i, 1)); } out.set(p, l);
    } return out;
  }
  /**
   * The next timetable of a train beyond one of its towns (here), on the way to the towns where it ends or began (ends): { to: the town to which it leads, line: the timetable of these two towns, way: the one of its ways that has the train }. Where it
   * ends or begins says another row; this is the next stretch of line: of the sections it runs over from here the one that takes it farthest, up to where the train leaves it. Where none begins here it is the one that begins nearest. Never the timetable it is
   * asked from (than). Where its ways part it is one of them, the larger timetable, for the smaller can be had from it by a filter. null where none is known.
   */
  leadsTo(v, here, ends, than = null) {
    const { net } = this, train = net.isTrain(v.runs[0]), from = (a, b) => than && this.endsKey(a, b, train) === this.endsKey(...than, train), out = new Map();
    const with_ = (a, b) => { if (a === b || from(a, b)) return null; const line = this.pair(a, b, train), way = line.ways.find(w => w.services.includes(v.web)); return way ? { to: b, line, way } : null; };
    for (const far of ends) {
      let best = null; for (const w of net.diagram(v).ways) {
        const i = w.findIndex(q => q.p === here), j = w.findIndex(q => q.p === far); if (i < 0 || j < 0) continue; const towns = w.slice(Math.min(i, j), Math.max(i, j) + 1).map(q => q.p); if (j < i) towns.reverse();
        for (const s of this.of(v)) { if (!this.has(s)) continue; const on = towns.flatMap((p, k) => s.at.has(p) ? [k] : []), a = on[0], z = on.at(-1); if (z > a && (!best || a < best.a || a === best.a && z > best.z)) { const o = with_(here, towns[z]) || with_(towns[a], towns[z]); if (o) best = { ...o, a, z }; } } if (best) break;
      }
      best ||= with_(here, far); if (best && !out.has(best.to)) out.set(best.to, { to: best.to, line: best.line, way: best.way });
    } const l = [...out.values()]; return l.length > 1 ? l.map(o => [this.size(o.way), o]).sort((a, b) => b[0] - a[0])[0][1] : l[0] || null;
  }
  /** How large a timetable is: the times that it gives. */
  size(w) { let n = 0; for (const g of this.grid(w)) for (const t of g.trips) for (const q of t.cells) if (q) n++; return n; }
  /** The companies whose trains stand in a timetable, as its columns name them, the one with the most first. */
  runBy(w) { return this.tripsBy(w).map(([f]) => f); }
  /** How many trains each has on a day, one way and the other, 0 where it has none that day: [[company, [trains, trains back]]] */
  tripsBy(w, day = '') { const m = new Map(); this.grid(w).forEach((g, i) => { for (const t of g.trips) if (t.firm) into(m, t.firm, () => [0, 0])[i] += runsOn(t.days, day); }); return [...m].sort(([, a], [, b]) => b[0] + b[1] - a[0] - a[1]); }
  /** The timetable w with the trains of one company alone, and only the stations where they stop. slug: the address of the company; w itself where that has no train in it, or has all. */
  only(w, slug) {
    const l = this.runBy(w), by = l.length > 1 && slug ? l.find(f => this.firmSlug(f) === slug) : ''; if (!by) return w; const g = this.grid(w), lists = g.map(o => o.trips.filter(t => t.firm === by));
    return { ...w, by, firm: by, firms: [[by, lists.flat().length]], who: null, counts: null, services: [...new Set(lists.flat().map(t => t.service.id))], grid: this.rows(g[0].stops.map(q => q.p), lists) };
  }
  /** The columns by the hour at which each would leave the first station. For a train that starts on the way that is found from how long the others take to there. */
  ordered(trips, n) {
    const late = Array(n).fill(null); late[trips.reduce((k, t) => Math.min(k, t.cells.findIndex(Boolean)), n - 1)] = 0;
    for (let k = 0; k < n; k++) { if (late[k] !== null) continue; const l = []; for (const t of trips) if (t.cells[k]) for (let j = k - 1; j >= 0; j--) if (t.cells[j] && late[j] !== null) { l.push(late[j] + t.cells[k].arr - t.cells[j].dep); break; } if (l.length) late[k] = l.sort((a, b) => a - b)[l.length >> 1]; }
    const at = new Map(trips.map(t => { const k = t.cells.findIndex(Boolean); return [t, early(t.dep - (late[k] ?? 0))]; })); return trips.sort((a, b) => at.get(a) - at.get(b) || early(a.dep) - early(b.dep));
  }
  /**
   * The lines of a run of a train in the pieces in which it is that train. Des Moines 1:40, Ames 2:40, Clinton 9:30: the City of Portland is at Ames at 6:18, and what a table prints before that is another train that brings its passengers there.
   * So a run is cut between a town where it calls at another hour than the train does in its drawing, and one where it calls with it.
   */
  pieces(v, run, calls) {
    if (run === v.runs[0] || !this.net.isTrain(run)) return [calls]; const { net } = this, at = new Map(), out = [[]]; for (const q of net.diagram(v).nodes) into(at, q.p, () => []).push(q.arr, q.dep); let was = null;
    for (const q of calls) { const l = at.get(net.P[q.c]), now = l ? l.some(t => Math.abs(away(q.t, t)) <= 30) : null; if (now !== null) { if (was !== null && now !== was) out.push([]); was = now; } out.at(-1).push(q); } return out;
  }
  /** One train in a section. Its runs are one trip, unless one of them has other times there. */
  tripsOf(v, s) {
    const { net } = this, n = s.stops.length, out = [];
    for (const { run, calls: all } of net.sections(v)) for (const calls of this.pieces(v, run, all)) {
      const on = calls.filter(q => s.at.has(net.P[q.c])); if (on.length < 2) continue; const first = s.at.get(net.P[on[0].c]), last = s.at.get(net.P[on.at(-1).c]); if (first === last) continue; const back = +(last < first), cells = Array(n).fill(null); let seen = -1;
      for (const { c, t } of on) { const i = s.at.get(net.P[c]), k = back ? n - 1 - i : i; if (k < seen) continue; seen = k; if (!cells[k]) cells[k] = { c, out: c, arr: t, dep: t, calls: [[c, t]] }; else if (t >= cells[k].arr && t - cells[k].arr < DAY / 2) { cells[k].dep = t; cells[k].out = c; cells[k].calls.push([c, t]); } }
      if (cells.filter(Boolean).length < 2) continue; const twin = out.find(o => o.back === back && (agree(o.cells, cells, 5) !== false || oneTrain(o.cells, cells)));
      if (twin && byOtherClock(twin.cells, cells)) { twin.days |= net.dayList[net.days[run]][1]; continue; }
      if (twin) { cells.forEach((q, k) => { if (q && !twin.cells[k] && fits(twin.cells, k, q)) twin.cells[k] = q; }); twin.days |= net.dayList[net.days[run]][1]; continue; }
      out.push({ service: v, run, back, cells, days: net.dayList[net.days[run]][1] });
    }
    for (const t of out) this.finish(t, s); return out;
  }
  finish(t, s) {
    const { net } = this, own = t.cells.filter(Boolean), [a, b] = [own[0], own.at(-1)], { from, to } = this.beyond(t.service, t.run, net.P[a.c], net.P[b.c]); const f = net.F;
    Object.assign(t, { dep: mod(a.dep), trip: net.tripAlong(t.service, own.map(q => [net.P[q.c], q.dep])), from, to, firm: this.firmIn(t.service, s) || s.firm, minutes: Math.max(0, net.lasts(t.service, net.P[a.c], a.dep, net.P[b.c], b.arr)), barred: f[a.out] === undefined ? '' : net.barred(a.out, b.c) });
  }
  /** Where a train comes from before a, and where it goes on to after b, with all that joined it or will part: [places] each, the main line first. */
  beyond(v, run, a, b) {
    const { net } = this, web = net.diagram(v), from = [], to = [], put = (l, p) => { if (p >= 0 && !l.includes(p)) l.push(p); };
    const lanes = over(web); web.ways.forEach((way, i) => { if (lanes[i].beyond) return; const z = way.findIndex(q => q.p === a), y = way.findLastIndex(q => q.p === b); if (z > 0) put(from, way[0].p); if (y >= 0 && y < way.length - 1) put(to, way.at(-1).p); });
    if (!web.nodes.some(q => q.p === a) && !web.nodes.some(q => q.p === b)) { const x = net.P[net.start[run]], y = net.P[net.destination(run)]; if (x !== a) put(from, x); if (y !== b) put(to, y); } return { from: from.filter(p => p !== b), to: to.filter(p => p !== a) };
  }
  /** A train that two companies print, or that the Guide prints twice, once: where it comes from and goes on to is that of the one whose name it has: the train of the company that runs this line, before one that only sends its cars along. Where one table has the minute at which it comes to its first town here, and the other the minute at which it leaves, it has both. */
  once(trips, firm) {
    const kept = [], at = new Map(), called = t => t.cells.filter(Boolean).length; for (const t of trips.sort((a, b) => called(b) - called(a))) {
      const keys = t.cells.flatMap((q, k) => q ? [k * DAY + mod(q.dep), k * DAY + mod(q.arr)] : []), near = new Set(keys.flatMap(k => at.get(k) || [])), twin = [...near].find(o => twins(o, t));
      if (!twin) { kept.push(t); for (const k of new Set(keys)) into(at, k, () => []).push(t); continue; }
      const named = o => (o.service.title ? 2 : this.net.no[o.run] ? 1 : 0) + (o.firm === firm ? .5 : 0);
      t.cells.forEach((q, k) => { const o = twin.cells[k]; if (!q || !o) return; const d = away(q.dep, o.dep), e = away(q.arr, o.arr); if (d > 1 && d <= WAIT) { o.dep += d; o.out = q.out; o.calls = [...o.calls, [o.out, o.dep]]; } if (e < -1 && e >= -WAIT) { o.arr += e; o.c = q.c; o.calls = [[o.c, o.arr], ...o.calls]; } });
      if (this.net.figures(t.run).some(f => this.net.figures(twin.run).includes(f))) for (const k of ['from', 'to']) t[k] = twin[k] = [...new Set([...twin[k], ...t[k]])];      // one number: No. 514 comes from Omaha, Duluth and Rapid City
      if (named(t) > named(twin)) for (const k of ['service', 'trip', 'run', 'from', 'to', 'firm']) twin[k] = t[k]; twin.days |= t.days; twin.dep = mod(twin.cells.find(Boolean).dep); if (!t.barred) twin.barred = '';
    }
    return kept.length < trips.length ? this.once(kept, firm) : kept;      // two that took the times of others may be one now
  }

  /* ---------- two towns ---------- */
  /** The ways from a to b for direct trains, the one with the most trains first. The sections on the way are put together (parts), and only trains that call at both towns stand in it. */
  between(a, b, train = true) {
    const key = [Math.min(a, b), Math.max(a, b), train].join(), { net } = this; this.joined ??= new Map(); if (this.joined.has(key)) return this.joined.get(key);
    const chains = new Map(); for (const [from, to] of [[a, b], [b, a]]) for (let k = net.at[from]; k < net.at[from + 1]; k++) {
      const c = net.calls[k], x = net.tripOf[c]; if (net.isTrain(x) !== train || net.conf[x] === 2) continue; let e = -1; for (let i = c + 1; i < net.start[x + 1]; i++) if (net.P[i] === to) { e = i; break; } if (e < 0 || !net.rides(c, e)) continue;
      const on = new Map(); for (let i = c; i <= e; i++) if (!on.has(net.P[i])) on.set(net.P[i], i); const first = s => Math.min(...s.stops.map(p => on.get(p) ?? 1e9)), last = s => Math.max(...s.stops.map(p => on.get(p) ?? -1));
      const l = (this.byService.get(net.serviceOf[x]) || []).filter(s => s.stops.filter(p => on.has(p)).length > 1).sort((s, t) => first(s) - first(t) || last(t) - last(s)), list = []; let far = -1; for (const s of l) if (last(s) > far) { list.push(s); far = last(s); }      // each takes the train farther than those before it
      if (from === b) list.reverse(); if (list.length) into(chains, list.map(s => s.id).join(), () => ({ list, services: new Set() })).services.add(net.serviceOf[x]);
    }
    // an express that calls at none of the stations of a section is not found in it: its way is part of a fuller one
    const all = [...chains.values()].sort((p, q) => q.list.length - p.list.length || q.services.size - p.services.size), full = []; for (const o of all) { const host = full.find(f => o.list.every(s => f.list.includes(s))); if (host) for (const v of o.services) host.services.add(v); else full.push(o); }
    const out = full.filter(o => o.list[0].at.has(a) && o.list.at(-1).at.has(b)).sort((p, q) => q.services.size - p.services.size).map(({ list, services }) => this.put(a, b, list, [...services], train)).filter(s => s.stops.length > 1); this.joined.set(key, out); return out;
  }
  /**
   * The timetable of two towns: { a, b, ends: both, train, slug, ways, main: the way that is shown where none is named }. A way is a line from the one to the other with stations of its own: { key, stops, services, firm, firms, via: the towns that tell it from the others, of: the sections it was
   * made of, whole: it has the locals too }. The sections that end at both towns, a stretch of a longer one, or several one after another. Two that share most of their stations are one way, and so is an express that stops
   * nowhere between, with the line of its company. a is the town on top; the other way round it is the same, turned. The busiest first. Every train that calls at both towns stands in one of them; no ways where there are fewer than LEAST such trains.
   */
  pair(a, b, train = true) {
    this.pairs ??= new Map(); const key = `${a},${b},${train}`, { net } = this; if (this.pairs.has(key)) return this.pairs.get(key);
    const own = (this.byPlace.get(a) || []).filter(s => s.train === train && this.has(s) && this.endsKey(...this.ends(s), train) === this.endsKey(a, b, train)).sort((x, y) => total(y) - total(x));
    const turned = (stops, from) => stops[0] === from ? stops : stops.slice().reverse(), view = (l, services, firm, of, whole) => { const stops = this.inside(l, services); return { id: -1, firm, train, stops, at: placed(stops), services, of, whole, parts: of }; };
    const seen = new Set(own.flatMap(s => s.services)), ways = own.map(s => view(turned(s.stops, a), s.services, s.firm, [s], true));
    for (const o of this.between(a, b, train)) {
      if (own.includes(o.whole)) continue; const stops = turned(o.stops, a); let services = o.services; if (o.whole) services = o.whole.services.filter(v => { const on = new Set(net.services[v].runs.flatMap(x => { const l = []; for (let c = net.start[x]; c < net.start[x + 1]; c++) if (o.at.has(net.P[c])) l.push(net.P[c]); return l; })); return on.size > 1; });      // a stretch of one section has its locals as well
      services = services.filter(v => !seen.has(v)); for (const v of services) seen.add(v); if (services.length) ways.push(view(stops, services, o.firm, o.parts || [o.whole], !!o.whole));
    }
    // those that follow no section all the way: with the way that has their stations, or by one of their own
    for (const [v, stops] of [...this.direct(a, b, train)].sort((p, q) => q[1].length - p[1].length)) if (!seen.has(v)) ways.push(view(stops, [v], net.ownerOf(net.services[v]), [], false));
    const inner = w => w.stops.slice(1, -1), same = (u, w) => { const [x, y] = [inner(u), inner(w)].sort((p, q) => p.length - q.length), on = new Set(y); return x.length ? x.filter(p => on.has(p)).length >= .6 * x.length : u.firm === w.firm || !y.length || u.services.length < LEAST || w.services.length < LEAST; };
    for (let i = 0; i < ways.length; i++) for (let j = ways.length - 1; j > i; j--) if (same(ways[i], ways[j])) { const [u, w] = [ways[i], ways[j]], more = inner(w).some(p => !u.at.has(p)); ways[i] = view(more ? weave([u.stops, w.stops]).map(r => r.p).filter((p, k, l) => l.indexOf(p) === k) : u.stops, [...new Set([...u.services, ...w.services])], u.firm, [...new Set([...u.of, ...w.of])], u.whole && (w.whole || !w.of.length)); ways.splice(j, 1); j = ways.length; }      // it has more stations now: the others once more
    // one or two trains that only go out, or only come back, are no way of their own: they stand with those that have the most of their stations, of their company if there are any. One that goes a way of its own (Buffalo to Chicago by Indianapolis) stands in no timetable
    const oneway = w => new Set(w.services.flatMap(v => this.tripsOf(net.services[v], w)).map(r => r.back)).size < 2;
    for (let j = ways.length - 1; j >= 0 && ways.length > 1; j--) { const w = ways[j]; if (w.whole || w.services.length >= LEAST || !oneway(w)) continue; const share = u => { const l = inner(w); return l.length ? Math.round(5 * l.filter(p => u.at.has(p)).length / l.length) : 5; }, l = ways.filter(u => u !== w).sort((x, y) => share(y) - share(x) || (y.firm === w.firm) - (x.firm === w.firm) || y.services.length - x.services.length), u = l[0], i = ways.indexOf(u); if (share(u) < 2) { ways.splice(j, 1); continue; } ways[i] = view(weave([u.stops, w.stops]).map(r => r.p).filter((p, k, l) => l.indexOf(p) === k), [...new Set([...u.services, ...w.services])], u.firm, [...new Set([...u.of, ...w.of])], u.whole); ways.splice(j, 1); }
    if (!own.length && ways.reduce((k, w) => k + w.services.length, 0) < LEAST) ways.length = 0;      // a section of its own has been counted by has(): two trains, one of them in two parts
    ways.sort((x, y) => y.services.length - x.services.length); const used = new Set(), name = p => word(net.places[p].label), slug = `${name(a)}-and-${name(b)}${train ? '' : '-bus'}`;
    ways.forEach((w, i) => { w.firms = this.firmsOf(w); w.via = ways.length > 1 ? this.via(w, ways.filter(o => o !== w)) : []; const own = this.firmSlug(w.firms[0]?.[0] || w.firm) || 'way'; w.key = own; for (let k = 2; used.has(w.key); k++) w.key = `${own}-${k}`; used.add(w.key); });
    const plain = this.addresses().get(slug) || this.addresses().get(`${name(b)}-and-${name(a)}${train ? '' : '-bus'}`), pair = { a, b, ends: [a, b], train, slug, ways, main: ways.find(w => w.of.includes(plain)) || ways[0] || null }; this.pairs.set(key, pair); return pair;
  }
  /** The stations of a way without those that its trains reach only before they come to the one end or after they have left the other: the buses to Quantico go by Triangle, and on to Boswells Store. */
  inside(stops, services) {
    const { net } = this, [a, b] = [stops[0], stops.at(-1)], on = new Set([a, b]), out = new Set(); for (const v of services) for (const x of net.services[v].runs) {
      const l = []; for (let c = net.start[x]; c < net.start[x + 1]; c++) l.push(net.P[c]); const ends = [l.indexOf(a), l.indexOf(b)]; if (ends.includes(-1)) continue; const [i, k] = ends[0] < ends[1] ? [l.lastIndexOf(a, ends[1]), ends[1]] : [l.lastIndexOf(b, ends[0]), ends[0]]; l.forEach((p, j) => (j > i && j < k ? on : out).add(p));
    } return stops.filter(p => on.has(p) || !out.has(p));
  }
  /** The timetables of the same two towns by rail and by bus, in this order whichever of them is asked, so that the drawing of all ways between the two is one and the same on both pages. */
  modes(pair) { return [true, false].map(train => this.pair(pair.a, pair.b, train)); }
  /** The trains that call at both towns, one after the other: Map of service -> the towns it calls at from a to b, by the run that has the most. */
  direct(a, b, train) {
    const { net } = this, out = new Map(); for (const [from, to] of [[a, b], [b, a]]) for (let k = net.at[from]; k < net.at[from + 1]; k++) {
      const c = net.calls[k], x = net.tripOf[c], v = net.serviceOf[x]; if (net.isTrain(x) !== train || !(v >= 0)) continue; const l = [from]; let i = c + 1; for (const e = net.start[x + 1]; i < e && net.P[i] !== to; i++) { const p = net.P[i]; if (p >= 0 && !l.includes(p)) l.push(p); } if (i >= net.start[x + 1] || !net.rides(c, i)) continue;
      l.push(to); if (from === b) l.reverse(); if (!(out.get(v)?.length >= l.length)) out.set(v, l);
    } return out;
  }
  /** The companies of a timetable, the one with the most trains first: [[company, trains]] */
  firmsAll(ways) { const m = new Map(); for (const w of ways) for (const [o, n] of w.firms || this.firmsOf(w)) m.set(o, (m.get(o) || 0) + n); return [...m].sort((a, b) => b[1] - a[1]); }
  /** The shortest time all the way in a section or a way, one for each direction as in grid(), in minutes; null where none goes all the way. One faster than anything on rails or roads then was misread and does not count, nor does one that prints no stop between and is far quicker than all that do. */
  quickest(w) {
    const { net } = this; return this.grid(w).map(g => { const l = g.trips.filter(t => t.cells[0] && t.cells.at(-1)).map(t => { const [a, b] = [t.cells[0], t.cells.at(-1)]; return [net.lasts(t.service, net.P[a.c], a.dep, net.P[b.c], b.arr), net.miles(net.P[a.c], net.P[b.c]) ?? 0, t.cells.filter(Boolean).length > 2]; }).filter(([m, miles]) => m > 0 && 60 * miles / (m + 2) <= (w.train ? 68 : 46)), least = l => l.length ? Math.min(...l.map(([m]) => m)) : null, timed = least(l.filter(o => o[2])); return least(l.filter(([m, , mid]) => mid || !(m < .9 * timed))); });
  }
  /**
   * The timetables for a part of the way of this one that have more trains there, such as the locals out of a city which an express timetable leaves out. -> [{ line: a section, from, to: where it begins and ends among the rows, counted from 0, 3.5
   * between two of them, before, after: the town where it ends beyond that, or -1, first, last: its ends the way the rows go, more: how many trains it has there that are not here }], the longest first. stops: the rows of grid(), either way. Of a timetable
   * with the trains of one company (only) those where that company has more.
   */
  within(w, stops) {
    const { net } = this, rows = stops.map(q => q.p), on = placed(rows), top = new Map(rows.map((p, i) => [p, i]).reverse()), own = new Set(w.services), at = new Map(), turned = w.at.get(rows[0]) > w.at.get(rows.at(-1)), all = turned ? w.stops.slice().reverse() : w.stops; let k = -1;
    for (const p of all) { if (on.has(p)) { k = on.get(p); at.set(p, k); } else at.set(p, k + .5); }      // a station where none of these trains stops has no row
    const out = []; for (const s of new Set(w.stops.flatMap(p => this.byPlace.get(p) || []))) {
      if (s.train !== w.train || !this.has(s)) continue; const l = s.stops.filter(p => at.has(p)), i = l.map(p => at.get(p)), from = Math.min(...l.map(p => top.get(p) ?? at.get(p))), to = Math.max(...i); if (to - from < 1 || l.length < .6 * s.stops.length || from <= 0 && to >= rows.length - 1) continue;
      const more = s.services.filter(v => !own.has(v) && (!w.by || this.firmIn(net.services[v], s) === w.by) && net.services[v].runs.some(x => { let n = 0, was = -1; for (let c = net.start[x]; c < net.start[x + 1]; c++) if (at.has(net.P[c]) && s.at.has(net.P[c]) && net.P[c] !== was) { n++; was = net.P[c]; } return n > 1; })).length; if (more < LEAST) continue;
      const ends = this.ends(s), back = at.get(l[0]) > at.get(l.at(-1)), [first, last] = back ? ends.slice().reverse() : ends; out.push({ line: s, from: Math.max(0, from), to: Math.min(rows.length - 1, to), before: at.has(first) ? -1 : first, after: at.has(last) ? -1 : last, first, last, more });
    } return out.sort((a, b) => (b.to - b.from) - (a.to - a.from) || b.more - a.more);
  }
  /** Sections one after another as one, from a to b. */
  put(a, b, parts, services, train) {
    const stops = []; parts.forEach((s, i) => {
      const meet = (s, t) => { const l = s.stops.filter(p => t.at.has(p)); return l.find(p => p === t.stops[0] || p === t.stops.at(-1)) ?? l[0]; }, from = i ? meet(s, parts[i - 1]) : a, to = parts[i + 1] ? meet(s, parts[i + 1]) : b, k = s.at.get(from) ?? 0, z = s.at.get(to) ?? s.stops.length - 1;
      for (const p of k <= z ? s.stops.slice(k, z + 1) : s.stops.slice(z, k + 1).reverse()) if (!stops.includes(p)) stops.push(p);
    }); return { id: -1, firm: parts[0].firm, train, stops, services, at: placed(stops), parts: parts.length > 1 ? parts : null, whole: parts.length > 1 ? null : parts[0], slug: `${word(this.net.places[a].label)}-and-${word(this.net.places[b].label)}${train ? '' : '-bus'}` };
  }

  /* ---------- companies ---------- */
  /**
   * The company a train belongs to in a section: the one over whose line it goes there, as its drawing has it. Where the train borrows the stretch from another, the one that prints it, if any train there is drawn as one of that company; else
   * it is the company of the line: a table of the Western Canadian Greyhound that goes on to San Francisco has a bus of the Pacific Greyhound there.
   */
  firmIn(v, s) {
    const o = this.drawnIn(v, s); if (o) return o; const { net } = this; s.drawn ??= new Set(s.services.map(id => this.drawnIn(net.services[id], s)).filter(Boolean));
    for (const x of v.runs) for (let c = net.start[x]; c < net.start[x + 1]; c++) if (s.at.has(net.P[c])) { const o = net.operator(net.source_(c)); return !s.drawn.size || s.drawn.has(o) ? o : s.firm; } return s.firm;
  }
  /** The company over whose line the drawing of a train has it in a section, or ''. */
  drawnIn(v, s) {
    const { net } = this, m = new Map(); for (const l of net.diagram(v).lanes) l.nodes.forEach((q, i) => { if (s.at.has(q.p)) m.set(q.firm, (m.get(q.firm) || 0) + (l.nodes[i + 1] && s.at.has(l.nodes[i + 1].p) ? 1 : .01)); }); return m.size ? [...m].sort((a, b) => b[1] - a[1])[0][0] : '';
  }
  /** 'train' or 'bus', of a section, of two towns or of one way between them; 'boat' or 'plane' where nothing else goes there. */
  modeOf(o) { if (o.mode) return o.mode; const l = new Set((o.services || o.ways?.flatMap(w => w.services) || []).map(id => { const v = this.net.services[id] || id; return this.net.modeOf(v.runs[0]); })); return o.mode = l.size === 1 ? [...l][0] : o.train ? 'train' : 'bus'; }
  /** The companies in a section, the one with the most trains first: [[company, trains]] */
  firmsOf(s) { if (s.who) return s.who; const m = new Map(); for (const id of s.services) { const o = this.firmIn(this.net.services[id], s); if (o) m.set(o, (m.get(o) || 0) + 1); } return s.who = [...m].sort((a, b) => b[1] - a[1]); }
  /** The address of a company. */
  firmSlug(name) { if (!this.firmSlugs) { this.firmSlugs = new Map(); const used = new Set(); for (const o of this.net.ops) if (o) { const own = word(o); let slug = own; for (let k = 2; used.has(slug); k++) slug = `${own}-${k}`; used.add(slug); this.firmSlugs.set(o, slug); } } return this.firmSlugs.get(name) || ''; }
  /** All companies by address, the biggest first: { name, slug, trains, buses, boats, planes: how many run, lines: [{ section, count }], partners: [[company, trains they run together]], named: [trip] }. A train is that of one company, whose trip it is; a bus can be that of several. */
  companies() {
    if (this.firms) return this.firms; const { net } = this, all = new Map(), get = name => into(all, name, () => ({ name, slug: this.firmSlug(name), trains: 0, buses: 0, boats: 0, planes: 0, sections: new Map(), partners: new Map(), named: [] }));
    const with_ = new Map(); for (const v of net.trips) if (v.part) into(with_, v.web, () => new Set()).add(net.ownerOf(v)); for (const [web, l] of net.whose) for (const [, , , id] of l) into(with_, web, () => new Set()).add(net.ownerOf(net.all[id]));
    for (const v of net.trips) {
      const train = net.isTrain(v.runs[0]), firms = train ? [net.ownerOf(v)] : [...new Set(v.runs.flatMap(x => net.companies(x)))].filter(Boolean); for (const o of firms) { const f = get(o); f[MANY[net.modeOf(v.runs[0])]]++; if (v.title) f.named.push(v); for (const q of train ? with_.get(v.web) || [] : firms) if (q !== o) f.partners.set(q, (f.partners.get(q) || 0) + 1); }
    }
    for (const s of this.sections) get(s.firm).sections.set(s, s.services.length);
    this.firms = new Map(); for (const f of [...all.values()].sort((a, b) => b.trains + b.buses - a.trains - a.buses)) { f.lines = [...f.sections].map(([section, count]) => ({ section, count })).sort((a, b) => b.count - a.count); f.partners = [...f.partners].sort((a, b) => b[1] - a[1]); this.firms.set(f.slug, f); } return this.firms;
  }
  company(slug) { return this.companies().get(slug) || null; }
  /** The towns on the way where many trains of a line begin or end: six, and one in eight. Portland, between Pocatello and Tacoma. */
  turning(s) {
    if (!this.turned) this.turned = new Map(); if (this.turned.has(s)) return this.turned.get(s); const { net } = this, m = new Map(); for (const o of s.services) { const x = (net.services[o] || o).runs[0]; for (const p of new Set([net.P[net.start[x]], net.P[net.start[x + 1] - 1]])) m.set(p, (m.get(p) || 0) + 1); }
    const l = new Set([...m].filter(([, k]) => k >= 6 && 8 * k >= s.services.length).map(([p]) => p)); this.turned.set(s, l); return l;
  }
  /**
   * The lines of a company as one system: [{ lanes, rows }], one for each part of it that does not touch the others, the biggest first. A lane is a stretch of line down the page: { nodes: [{ p, lane, joint: other lines meet here }], from, to: the
   * nodes of other lanes where it leaves and where it runs in, or null, legs: [{ section, count: trains each way on a weekday, a, b: the nodes at its two ends, first: is it the first leg of its section in this lane }], trains }. The first lane is
   * the main line, every other hangs on one drawn before it, the busier ones first: the first few of them are a system as well. rows: the nodes from top to bottom. A town stands in it once. Only sections with trains both ways: a single train one
   * way is no line. Between the towns drawn lie those where nothing meets. A lane goes through a town only where trains do.
   *
   * The page has the lie of the land, loosely: its main line runs from west to east, or from north to south, and the others stand where the order of the towns down the page is least at odds with where they lie that way. So the lines from Seattle and
   * from Los Angeles stand above Ogden, where they come from the west, and not below it.
   */
  system(f, train) {
    const { net } = this, far = (a, b) => net.miles(a, b) ?? 0, near = (s, i) => far(s.stops[i - 1], s.stops[i]) <= (this.has(s) ? 120 : 60), whole = s => { let [on, off] = [0, 0]; s.stops.forEach((p, i) => { if (i) { const d = far(s.stops[i - 1], p); if (near(s, i)) on += d + 1; else off += d; } }); return on > off; },      // a hop too long to draw is left out, and the line only where it is mostly such hops
      own = f.lines.map(l => l.section).filter(s => s.train === train && !s.inner && this.count(s).every(Boolean) && whole(s)), hops = new Map(), key = (a, b) => a < b ? a + ',' + b : b + ',' + a;
    for (const s of own.slice().sort((a, b) => total(b) - total(a))) s.stops.forEach((p, i) => { if (i && near(s, i) && !hops.has(key(s.stops[i - 1], p))) hops.set(key(s.stops[i - 1], p), s); });      // where two run side by side the busier one has the hop
    const through = this.through(own, hops), left = this.strung(hops, through).map(l => ({ towns: l, worth: l.reduce((k, p, i) => i ? k + total(hops.get(key(l[i - 1], p))) * (far(l[i - 1], p) + 1) : k, 0) })).sort((a, b) => b.worth - a.worth), done = new Set(), parts = [], at = new Map();
    const cut = towns => { const out = []; let l = [towns[0]]; for (let i = 1; i < towns.length; i++) { const k = key(towns[i - 1], towns[i]); if (done.has(k)) { if (l.length > 1) out.push(l); l = [towns[i]]; continue; } if (l.includes(towns[i])) { if (l.length > 1) out.push(l); out.push([towns[i - 1], towns[i]]); l = [towns[i]]; continue; } l.push(towns[i]); if (at.has(towns[i])) { out.push(l); l = [towns[i]]; } } if (l.length > 1) out.push(l); return out; };      // what is not drawn yet, up to the towns that are. The last hop of a loop is a piece of its own
    const lay = (part, towns, up, low) => {
      const lane = { from: up, to: low, nodes: [], legs: [], trains: 0 }, inner = towns.slice(up ? 1 : 0, low ? -1 : undefined); lane.nodes = inner.map(p => { const q = { p, lane, joint: false }; at.set(p, q); return q; }); for (let i = 1; i < towns.length; i++) done.add(key(towns[i - 1], towns[i])); lane.towns = towns; part.lanes.push(lane);
      part.rows.splice(place(part, lane), 0, ...lane.nodes);
    };
    // how far down the page a town lies on the map, in miles along the main line
    const spot = (p, { axis }) => { const o = net.places[p]; return o.lat === undefined ? 0 : 69 * (o.lon * .78 * axis[0] + o.lat * axis[1]); }, course = (x, y) => { const [m, n] = [net.places[x], net.places[y]], d = [(n.lon - m.lon) * .78, n.lat - m.lat], l = Math.hypot(...d) || 1; return d.map(v => v / l); };
    // the row before which a line stands: below the town where it leaves another and above that where it runs in, in one piece, and not within a line that it does not hang on. Farther from where it meets the other only if the map gains by it
    const place = (part, lane) => {
      const { rows } = part, { from, to } = lane; if (!from && !to) return rows.length; const lo = from ? rows.indexOf(from) + 1 : 0, hi = to ? rows.indexOf(to) : rows.length, near = from ? lo : hi, step = Math.ceil(lane.nodes.length / 12), own = lane.nodes.filter((_, i) => i % step === 0).map(q => spot(q.p, part)); if (!own.length) return near;
      const kin = new Set(), add = q => { if (q && !kin.has(q.lane)) { kin.add(q.lane); add(q.lane.from); add(q.lane.to); } }; add(from); add(to);
      const cost = r => { const x = spot(r.p, part); let up = 0, down = 0; for (const y of own) y > x ? down += y - x : up += x - y; return [up, down]; };      // up: what it costs that the row stands above, down: that it stands below
      const all = rows.slice(lo, hi).map(cost); let sum = all.reduce((k, [, d]) => k + d, 0), best = null; for (let k = lo; k <= hi; k++) { if (k > lo) sum += all[k - lo - 1][0] - all[k - lo - 1][1]; if (k > lo && k < hi && rows[k - 1].lane === rows[k].lane && !kin.has(rows[k].lane)) continue; const c = sum + (240 + 60 * own.length) * Math.abs(k - near); if (!best || c < best.c - 1e-6 || c < best.c + 1e-6 && Math.abs(k - near) < Math.abs(best.k - near)) best = { c, k }; } return best.k;
    };
    while (left.length) {
      // the first line of a part has north at its top, or west where it runs across
      let i = left.findIndex(o => o.towns.some(p => at.has(p))); if (i < 0) { const [o] = left.splice(0, 1), l = cut(o.towns)[0]; if (!l) continue; const [m, z] = [net.places[l[0]], net.places[l.at(-1)]], [north, east] = [z.lat - m.lat, (z.lon - m.lon) * .78]; const down = Math.abs(north) * 1.5 > Math.abs(east) ? north > 0 ? l.slice().reverse() : l : east < 0 ? l.slice().reverse() : l; parts.push({ lanes: [], rows: [], axis: course(down[0], down.at(-1)) }); lay(parts.at(-1), down, null, null); left.unshift({ towns: o.towns, worth: 0 }); continue; }
      const { towns } = left.splice(i, 1)[0], pieces = cut(towns); for (let more = true; more;) {
        more = false; for (const l of pieces) {
          const [p, q] = [at.get(l[0]), at.get(l.at(-1))]; if (!p && !q) continue; pieces.splice(pieces.indexOf(l), 1); more = true; const fresh = cut(l); if (fresh.length !== 1) { pieces.push(...fresh); break; } const part = parts.find(o => o.rows.includes(p || q)), i = p ? part.rows.indexOf(p) : -1, j = q && q !== p ? part.rows.indexOf(q) : -1;
          if (p && q && p !== q && j >= 0) { i < j ? lay(part, l, p, q) : lay(part, l.slice().reverse(), q, p); break; }
          // a line that ends by itself goes up or down the page: toward where it ends on the map. Where that is across the page, on from where its trains come. At the end of the line it hangs on, where no train goes on from one to the other, both come in from the same side. Else as the map has it
          const hook = p || q, way = p ? l : l.slice().reverse(), v = hook.lane.nodes, k = v.indexOf(hook), [a, z] = [(v[k - 1] || hook.lane.from || hook).p, (v[k + 1] || hook.lane.to || hook).p], w = (x, y) => { const [m, n] = [net.places[x], net.places[y]]; return [n.lat - m.lat, (n.lon - m.lon) * .78]; }, [u, t] = [w(a, z), w(hook.p, way.at(-1))], from = a === hook.p ? 0 : through(hook.p, a, way[1]), to = z === hook.p ? 0 : through(hook.p, z, way[1]), c = course(hook.p, way.at(-1)), lie = c[0] * part.axis[0] + c[1] * part.axis[1], up = Math.abs(lie) > .35 ? lie < 0 : from !== to && a !== hook.p && z !== hook.p ? to > from : !from && !to && (a === hook.p) !== (z === hook.p) ? z === hook.p : u[0] * t[0] + u[1] * t[1] < 0;
          up ? lay(part, way.slice().reverse(), null, hook) : lay(part, way, hook, null); break;
        }
      }
      if (pieces.length) left.push(...pieces.map(towns => ({ towns, worth: 0 })));
    }
    for (const part of parts) {
      const used = new Map(); for (const l of part.lanes) for (const q of [l.from, l.to]) if (q) used.set(q, true); const cross = new Map(); for (const [k] of hops) for (const p of k.split(',')) cross.set(+p, (cross.get(+p) || 0) + 1);
      for (const l of part.lanes) {      // only the towns where something meets, another timetable begins, or many trains of the line do
        const all = [l.from, ...l.nodes, l.to].filter(Boolean), sec = all.map((q, i) => i ? hops.get(key(all[i - 1].p, q.p)) : null); let from = 0, was = null; const kept = new Set([all[0], all.at(-1)]);
        for (let i = 1; i < all.length; i++) { const end = i === all.length - 1 || sec[i + 1] !== sec[i] || used.has(all[i]) || this.turning(sec[i]).has(all[i].p); if (!end) continue; l.legs.push({ section: sec[i], count: this.count(sec[i], 'weekday'), a: all[from], b: all[i], first: sec[i] !== was }); was = sec[i]; from = i; kept.add(all[i]); }
        l.nodes = l.nodes.filter(q => kept.has(q)); l.trains = Math.max(...l.legs.map(g => total(g.section))); for (const q of l.nodes) q.joint = used.has(q);
      }
      const kept = new Set(part.lanes.flatMap(l => l.nodes)); part.rows = part.rows.filter(q => kept.has(q)); part.worth = part.lanes.reduce((k, l) => k + l.legs.reduce((k, g) => k + far(g.a.p, g.b.p), 0), 0);
    }
    // a short branch stands right beside its junction, with what hangs on it, whatever the map says
    for (const { lanes, rows } of parts) {
      const all = l => { const m = new Set([l]); for (const o of lanes) if (m.has(o.from?.lane) || m.has(o.to?.lane)) { if (o.from && o.to && !(m.has(o.from.lane) && m.has(o.to.lane))) return null; m.add(o); } return m; };
      for (const l of lanes) {
        const m = !l.from !== !l.to && l.nodes.length ? all(l) : null, own = m && rows.filter(q => m.has(q.lane)); if (!own || own.length > 8) continue;
        for (const q of own) rows.splice(rows.indexOf(q), 1); rows.splice(l.from ? rows.indexOf(l.from) + 1 : rows.indexOf(l.to), 0, ...own);
      }
    }
    const same = new Map(); for (const g of parts.flatMap(p => p.lanes.flatMap(l => l.legs))) into(same, key(...this.ends(g.section)), () => new Map()).set(g.section, g.section);      // two lines between the same towns are told apart by a town on the way
    const ways = new Map(); for (const [, all] of same) if (all.size > 1) for (const s of all.keys()) ways.set(s, this.via(s, [...all.keys()].filter(o => o !== s), 1));
    for (const g of parts.flatMap(p => p.lanes.flatMap(l => l.legs))) g.via = ways.get(g.section) || [];
    return parts.sort((a, b) => b.worth - a.worth);
  }
  /**
   * How many trains run through a town from one neighbour to another on these sections: (town, neighbour, neighbour) => trains. What counts is the way of each car: a train with cars from Milwaukee and cars from Chicago does not run through Chicago. Cars with one number, or that are at a town in the same minute, are one train.
   */
  through(own, hops) {
    const { net } = this, mine = new Set(own), n = new Map(), beside = new Map(), ways = new Map(), far = (a, b) => net.miles(a, b) ?? 0; for (const k of hops.keys()) { const [a, b] = k.split(',').map(Number); into(beside, a, () => []).push(b); into(beside, b, () => []).push(a); }
    const shortest = (a, b) => into(ways, a + ',' + b, () => {      // for an express that passes several junctions: the shortest way over the lines, unless that is a long way round
      const most = 1.4 * far(a, b) + 10, best = new Map([[a, 0]]), from = new Map(), open = new Set([a]); while (open.size) {
        let p = -1; for (const q of open) if (p < 0 || best.get(q) < best.get(p)) p = q; open.delete(p); if (p === b) { const l = [b]; while (l[0] !== a) l.unshift(from.get(l[0])); return l; }
        for (const q of beside.get(p) || []) { const d = best.get(p) + far(p, q); if (d + far(q, b) <= most && d < (best.get(q) ?? Infinity)) { best.set(q, d); from.set(q, p); open.add(q); } }
      } return null;
    });
    const  name = (p, a, b) => a < b ? `${p},${a},${b}` : `${p},${b},${a}`, cut = (s, a, b) => { const i = s.at.get(a), j = s.at.get(b); return i < j ? s.stops.slice(i, j + 1) : s.stops.slice(j, i + 1).reverse(); };
    for (const id of new Set(own.flatMap(s => s.services))) {
      const on = this.byService.get(id).filter(s => mine.has(s)).sort((a, b) => total(b) - total(a));
      const leg = (a, b) => { const s = on.find(s => s.at.has(a) && s.at.has(b)); return s ? cut(s, a, b) : shortest(a, b); };      // from one call to the next along the busiest section that has both
      for (const x of net.services[id].runs) { let way = [], when = [], was = -1; const read = () => { for (let i = 1; i < way.length - 1; i++) if (way[i - 1] !== way[i + 1]) into(n, name(way[i], way[i - 1], way[i + 1]), () => new Set()).add(when[i] + (way[i - 1] < way[i + 1] ? '>' : '<')); }, call = c => net.no[net.source_(c)] || mod(net.T[c]) + ' m'; for (let c = net.start[x]; c < net.start[x + 1]; c++) { const p = net.P[c]; if (p < 0 || p === was || !on.some(s => s.at.has(p)) && net.places[p].lat === undefined) continue; const l = was >= 0 && leg(was, p); if (l) for (const q of l.slice(way.length ? 1 : 0)) { way.push(q); when.push(q === p ? call(c) : when.at(-1) ?? call(c - 1)); } else { read(); way = []; when = []; } was = p; } read(); }
    } return (p, a, b) => n.get(name(p, a, b))?.size || 0;
  }
  /** The hops of the sections strung together to lines, as lists of towns: at each town a line goes on where the most trains run through, those that go far before locals, and ends where none does. hops: 'town,town' -> section */
  strung(hops, through) {
    const { net } = this, at = new Map(), next = new Map(), joints = [], other = (k, p) => { const [a, b] = k.split(',').map(Number); return a === p ? b : a; }; for (const k of hops.keys()) for (const p of k.split(',')) into(at, +p, () => []).push(k);
    for (const [p, l] of at) for (let i = 0; i < l.length; i++) for (let j = 0; j < i; j++) {
      const [a, b] = [other(l[i], p), other(l[j], p)], n = through(p, a, b); if (!n) continue; const [s, t] = [hops.get(l[i]), hops.get(l[j])], end = (s, q) => s.stops.at(s.at.get(q) < s.at.get(p) ? 0 : -1);
      const [x, y] = [end(s, a), end(t, b)], long = (net.miles(x, p) ?? 0) + (net.miles(p, y) ?? 0); if (s !== t && (net.miles(x, y) ?? 0) <= .5 * long) continue;      // trains that turn back in a town do not go on there
      joints.push([n * (long + 1) ** .25, p, l[i], l[j]]);      // the line to Milwaukee and St. Paul goes on at Deerfield, though a few more locals turn off to Fox Lake
    }
    for (const [, p, k, m] of joints.sort((a, b) => b[0] - a[0])) { const a = into(next, k, () => new Map()), b = into(next, m, () => new Map()); if (!a.has(p) && !b.has(p)) { a.set(p, m); b.set(p, k); } }
    const seen = new Set(), out = []; for (const k of hops.keys()) {
      if (seen.has(k)) continue; let e = k, p = +k.split(',')[0]; const round = new Set([k]); for (let z; (z = next.get(e)?.get(p)) && !round.has(z);) { e = z; p = other(e, p); round.add(e); }
      const towns = [p]; for (;;) { seen.add(e); p = other(e, p); towns.push(p); const z = next.get(e)?.get(p); if (!z || seen.has(z)) break; e = z; } out.push(towns);
    } return out;
  }
  /** Sections of other companies that the trains of this one go on to, or that send cars to them: [{ section, count: trains on both }] */
  linksOf(f) {
    if (f.links) return f.links; const own = new Set(f.lines.map(l => l.section)), on = new Map(), done = new Set(); for (const s of own) for (const id of s.services) { if (done.has(id) || !this.net.services[id].runs.some(x => this.net.companies(x).includes(f.name))) continue; done.add(id); for (const o of this.byService.get(id)) if (!own.has(o)) on.set(o, (on.get(o) || 0) + 1); }
    return f.links = [...on].map(([section, count]) => ({ section, count })).sort((a, b) => b.count - a.count);
  }
}
/**
 * Several lists of towns from one end to the other as one: [{ p, on: [the lists that have it] }]. What they share in the same order stands once; between two such towns the towns of each list stand together.
 */
export function weave(lists) {
  let rows = lists[0].map(p => ({ p, on: [0] })); for (let i = 1; i < lists.length; i++) {
    const l = lists[i], n = rows.length, m = l.length, best = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1)); for (let x = n - 1; x >= 0; x--) for (let y = m - 1; y >= 0; y--) best[x][y] = rows[x].p === l[y] ? best[x + 1][y + 1] + 1 : Math.max(best[x + 1][y], best[x][y + 1]);
    const out = []; let x = 0, y = 0; while (x < n || y < m) { if (x < n && y < m && rows[x].p === l[y]) { out.push({ p: l[y], on: [...rows[x].on, i] }); x++; y++; } else if (x < n && (y >= m || best[x + 1][y] >= best[x][y + 1])) out.push(rows[x++]); else out.push({ p: l[y++], on: [i] }); } rows = out;
  } return rows;
}
const placed = stops => new Map(stops.map((p, i) => [p, i])), total = s => s.counts ? s.counts[0] + s.counts[1] : s.services.length;
const WAIT = 45;      // minutes between the two times that two tables give for one train at one town
/** Minutes from b to a on the clock, -720 to 720. */
const away = (a, b) => mod(a - b + DAY / 2) - DAY / 2;
/** Are these one train? They call at the same minutes at two stations or more. At the first or the last one that both have they may differ by a wait. */
function twins(a, b) {
  const both = []; for (let k = 0; k < a.cells.length; k++) if (a.cells[k] && b.cells[k]) both.push(Math.min(Math.abs(away(a.cells[k].dep, b.cells[k].dep)), Math.abs(away(a.cells[k].arr, b.cells[k].arr))));
  const off = both.filter(d => d > 1); return both.length - off.length > 1 && (!off.length || off.length === 1 && off[0] <= WAIT && (both[0] > 1 || both.at(-1) > 1));
}
const early = t => mod(t - 240);      // a day begins at four in the morning
/** At how many stations two trips call at the same minutes, `slack` minutes more or less. false: at one of them they do not, or they share none. */
/** How many of the towns that two columns share have the same minutes, how many are an hour apart, and how many are otherwise. */
const alike = (a, b) => { const k = [0, 0, 0]; a.forEach((q, i) => { const o = b[i]; if (!q || !o) return; const d = Math.min(Math.abs(away(q.dep, o.dep)), Math.abs(away(q.arr, o.arr))); k[d <= 5 ? 0 : Math.abs(d - 60) <= 5 ? 1 : 2]++; }); return k; };
/** The same train by the clock of the other side of a zone line: Clinton, Tennessee 8:25 in the table of one bus company and 9:25 in that of the other. */
const byOtherClock = (a, b) => { const [same, hour, other] = alike(a, b); return hour > 1 && !same && !other; };
/** One train from two tables stands once in a timetable, also where a minute of one of them was misread or belongs to another station. */
const oneTrain = (a, b) => { const [same, hour, other] = alike(a, b); return same > 1 && same >= 2 * (hour + other) || byOtherClock(a, b); };
function agree(a, b, slack) { let n = 0; for (let k = 0; k < a.length; k++) { const p = a[k], q = b[k]; if (!p || !q) continue; if (Math.min(Math.abs(away(p.dep, q.dep)), Math.abs(away(p.arr, q.arr))) > slack) return false; n++; } return n || false; }
/** Does this call fit in time between the ones the trip has? */
function fits(cells, k, q) { let a = k - 1, b = k + 1; while (a >= 0 && !cells[a]) a--; while (b < cells.length && !cells[b]) b++; return (a < 0 || cells[a].dep <= q.arr + 62) && (b >= cells.length || q.dep <= cells[b].arr + 62); }

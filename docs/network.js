// Timetable data and journey search. No page code in here, so it can also be run under Node.
export const DAY = 1440;
export const mod = t => ((t % DAY) + DAY) % DAY;      // minutes since midnight
const RAD = Math.PI / 180;
export const zone = {};      // the hours a state's clocks are behind Eastern standard time
[['NB NS PE NL PR', -1], ['ME NH VT MA RI CT NY NJ PA DE MD DC VA WV NC SC GA FL OH MI ON QC', 0], ['IN KY TN AL MS WI IL MN IA MO AR LA ND SD NE KS OK TX MB SK MX', 1], ['MT WY CO NM AZ UT ID AB', 2], ['WA OR NV CA BC', 3]]
  .forEach(([s, z]) => s.split(' ').forEach(x => { zone[x] = z; }));
const home = { ...zone };      // by standard time
export const stateName = Object.fromEntries('AL Alabama|AK Alaska|AZ Arizona|AR Arkansas|CA California|CO Colorado|CT Connecticut|DE Delaware|DC District of Columbia|FL Florida|GA Georgia|ID Idaho|IL Illinois|IN Indiana|IA Iowa|KS Kansas|KY Kentucky|LA Louisiana|ME Maine|MD Maryland|MA Massachusetts|MI Michigan|MN Minnesota|MS Mississippi|MO Missouri|MT Montana|NE Nebraska|NV Nevada|NH New Hampshire|NJ New Jersey|NM New Mexico|NY New York|NC North Carolina|ND North Dakota|OH Ohio|OK Oklahoma|OR Oregon|PA Pennsylvania|PR Puerto Rico|RI Rhode Island|SC South Carolina|SD South Dakota|TN Tennessee|TX Texas|UT Utah|VT Vermont|VA Virginia|WA Washington|WV West Virginia|WI Wisconsin|WY Wyoming|YT Yukon|ON Ontario|QC Quebec|MB Manitoba|SK Saskatchewan|AB Alberta|BC British Columbia|NB New Brunswick|NS Nova Scotia|PE Prince Edward Island|NL Newfoundland|MX Mexico|CU Cuba|PR Puerto Rico'.split('|').map(x => [x.slice(0, 2), x.slice(3)]));
/** The directions a trip can take, clockwise from the top. */
export const COMPASS = ['North', 'Northeast', 'East', 'Southeast', 'South', 'Southwest', 'West', 'Northwest'];
/** A name as part of an address. */
export const word = s => s.normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f'’.]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'unknown';
export const topSpeed = (train, miles) => train ? miles < 120 ? 85 : miles < 250 ? 78 : miles < 500 ? 68 : miles < 800 ? 62 : miles < 1200 ? 57 : 50 : miles < 120 ? 58 : 50;      // miles an hour in a straight line, more than any train or bus kept up over such a distance
export const WHOLE = new Set('ME NH VT MA RI CT NY NJ PA DE MD DC WI IL MN IA MO AR LA MS CO WY CA WA'.split(' ')), sameClock = (a, b, miles = 0) => a === b && (WHOLE.has(a) || miles <= 60) || WHOLE.has(a) && WHOLE.has(b) && zone[a] === zone[b];      // states without a zone line through them
export const ARR = 1, DEP = 2, FLAG = 4, UNSURE = 8, MEAL = 16, BREAK = 32, GUESS = 64, CORNER = 128, BOARD = 256, LEAVE = 512, BUS = 1024, BOAT = 2048, MADE = 4096, KINDS = ['', 'mixed', 'motor', 'freight', 'taxi', 'pool', 'plane'];      // the last three bits: what kind of train it is there (Network.kindAt)
// MADE: a train that the guide only says to run, guessed from the one the other way (tools/guessed.txt). BREAK: the hop to this line is impossible in the printed time. GUESS: AM/PM corrected to make the hop possible. CORNER: a street corner or depot of a town that also has a line of its own in this trip. BUS, BOAT: this line of a train's table is served by a bus or a boat. BOARD, LEAVE: the Guide says that the train stops there only to take passengers on, or only to let them off.

/** The rows of a drawing (Network.diagram) from top to bottom: a branch stands in one piece, right before the stop where it joins or right after the one where it leaves. */
export function order({ lanes }) {
  const rows = [], begun = new Set(), done = new Set(), waits = l => lanes.some(z => z.to?.lane === l && z.from && z.from.lane !== l && begun.has(z.from.lane) && !done.has(z.from));      // waits: something that leaves farther down joins it
  const lay = lane => {
    if (begun.has(lane)) return; if (lane.from && !done.has(lane.from) && !begun.has(lane.from.lane)) { lay(lane.from.lane); if (begun.has(lane)) return; } begun.add(lane);
    for (const q of lane.nodes) {
      for (const l of lanes) if (l.to === q && !begun.has(l) && !(l.from && begun.has(l.from.lane) && !done.has(l.from))) lay(l);
      if (q === lane.nodes[0]) rows.push({ lane, head: true }); rows.push({ lane, q }); done.add(q);
      const m = rows.length; for (const l of lanes) if (l.from === q && !begun.has(l) && !waits(l)) lay(l); for (const l of lanes) if (l.from === q && l.to && !begun.has(l.to.lane) && !waits(l.to.lane)) lay(l.to.lane);
      if (rows.length > m && q !== lane.nodes.at(-1)) rows.push({ lane, head: true, again: q });
    }
  };
  lanes.forEach(lay); return rows;
}

/** The stops of a lane with those where it leaves another and joins one. Its hops are counted along these: hop 1 is the one from the first to the second. */
export const strip = l => [...(l.from ? [l.from] : []), ...l.nodes, ...(l.to ? [l.to] : [])];
/** The hop of a drawing that ends at stop b and comes from stop a: { lane, h }. Between the two others may have been left out. */
export const hop = (a, b) => { const lane = a.lane === b.lane ? a.lane : b.lane.from === a ? b.lane : a.lane; return { lane, h: strip(lane).indexOf(b) }; };
/** The trip that runs over the hop from a to b, where that is not the one that is drawn; null where it is. */
export const other = (a, b) => { const { lane, h } = hop(a, b); return lane.others?.find(o => h >= o.a && h <= o.z)?.v || null; };
/** How long a train has been on its way at each stop of its drawing: until it gets there, or where it comes from there or only its departure is given until it leaves. start: the stop it is counted from; before that it is less than nothing. -> stop => minutes, by the clock of one place */
export const elapsed = start => { const at = q => q.clock || 0; return q => q === start ? 0 : q.u + at(q) - start.v - at(start); };

/** The stops of a train without those that passengers come from, or go on to, by ferry or bus: there it begins and ends itself. by: whether that is so between two stops */
const itself = (l, by) => { let a = 0, z = l.length - 1; const same = (x, y) => x && y && x.p === y.p; while (a < z && (by(l[a], l[a + 1]) || same(l[a], l[a + 1]) && l[a + 2] && by(l[a + 1], l[a + 2]))) a++; while (z > a && (by(l[z - 1], l[z]) || same(l[z - 1], l[z]) && l[z - 2] && by(l[z - 2], l[z - 1]))) z--; return z > a ? l.slice(a, z + 1) : l; };
/** The stops of a line of a drawing where the train itself is, and the main line of the whole one: no train and no car of it goes on by ferry or bus. */
export const railed = l => itself(l, (a, b) => !!b.by), proper = web => railed(web.stem);
/** Where a line ends, it does so as the one that comes there, and not as what goes on from there. */
const tails = web => { for (const l of web.lanes) { const [a, z] = l.nodes.slice(-2); if (z && !l.to && z.firm !== a.firm) Object.assign(z, { firm: a.firm, op: '', no: '' }); } return web; };
/** The lanes of a drawing that are a way through it, one for each of its ways: a lane may have no stops of its own, and be only the way over from one line to another. */
export const over = web => web.lanes.filter(l => l.nodes.length || l.from && l.to);
/** A Map of place * 1440 + minute that is asked mostly for minutes at which nothing calls: one bit for each tells that at once. */
class Minutes extends Map {
  constructor(places) { super(); this.bits = new Uint8Array(places * DAY / 8 + 1); }
  set(k, v) { this.bits[k >> 3] |= 1 << (k & 7); return super.set(k, v); }
  get(k) { return this.bits[k >> 3] & 1 << (k & 7) ? super.get(k) : undefined; }
}
export class Network {
  /** runs: whole trains joined from several printed tables (tools/join_runs.mjs). They are added behind the printed trips, numbered from `printed` on. */
  constructor(places, raw, runs = null) {
    Object.assign(zone, raw.zone);      // the states whose places mostly went by daylight saving time (tools/clocks.py)
    this.printed = raw.n.length; this.parts = runs ? runs.of : [];
    this.places = places.map(([name, state, count, lat, lon, pop = 0], id) => ({ id, name, state, count, lat, lon, pop, label: `${name}, ${state}` }));
    this.lats = Float64Array.from(this.places, p => p.lat ?? NaN); this.lons = Float64Array.from(this.places, p => p.lon ?? NaN); this.cos_ = this.lats.map(v => Math.cos(v / 2 * RAD)); this.sin_ = this.lats.map(v => Math.sin(v / 2 * RAD));      // the cosine of the mean of two latitudes, without working it out each time: miles() is called a billion times in a rebuild
    this.tables = raw.tables; this.ops = raw.ops; this.names = raw.names; if (runs) raw = { ...raw, nt: raw.nt.concat(runs.nt), no: raw.no.concat(runs.no), dy: raw.dy.concat(runs.dy), cf: raw.cf.concat(runs.cf), tb: raw.tb.concat(runs.tb) }; this.titles = runs?.nm ? raw.nm.concat(runs.nm) : raw.nm; this.titleOf = raw.nt; for (const x of runs?.nn || []) this.titleOf[x] = 0; this.unsaid = new Map(); this.no = raw.no.map((v, x) => String(v).startsWith('~') ? (this.unsaid.set(x, v), 0) : v); this.days = raw.dy; this.dayList = raw.days; this.conf = raw.cf; this.tableOf = raw.tb;
    this.crowd = runs?.crowd; this.hung = new Map(); this.apart_ = new Set(runs?.o || []); for (const [x, y, to, days] of raw.tl || []) { (this.hung.get(y) || this.hung.set(y, []).get(y)).push({ x, to: !!to, days }); this.apart_.add(x); }      // connections printed above or below a bus in its column: lines of their own, not part of its way
    this.made = new Map(raw.made || []); this.shifted = new Map(); for (const [t, ...s] of raw.moved || []) (this.shifted.get(t) || this.shifted.set(t, []).get(t)).push(s); this.wrong = raw.wrong || []; this.meets = raw.bus || []; this.crossings = new Map(); for (const [a, b, kind, firms, not, most = DAY] of raw.x || []) for (const k of [`${a},${b}`, `${b},${a}`]) (this.crossings.get(k) || this.crossings.set(k, []).get(k)).push({ kind, firms: new Set(firms), not: !!not, most });
    const n0 = raw.n.length, m0 = raw.p.length, n = n0 + (runs ? runs.c.length : 0), m = m0 + (runs ? runs.c.reduce((k, l) => k + l.length, 0) : 0);
    this.start = new Int32Array(n + 1); this.P = new Int32Array(m); this.P.set(raw.p); this.T = new Int32Array(m); this.F = new Uint16Array(m); this.tripOf = new Int32Array(m); this.board = new Uint8Array(m);
    let c = 0;
    for (let x = 0; x < n0; x++) {
      let t = raw.t0[x];
      for (let i = 0; i < raw.n[x]; i++, c++) { t += raw.dt[c]; this.T[c] = t; this.F[c] = raw.f.charCodeAt(c) - 48; this.tripOf[c] = x; }
      this.start[x + 1] = c;
    }
    const from = this.from = new Int32Array(m - m0);      // the printed line each line of a joined run was taken from
    for (let x = n0; x < n; x++) {
      let i = 0; runs.c[x - n0].forEach((d, k) => { i += d; const t = this.T[i] + DAY * runs.d[x - n0][k]; from[c - m0] = i; this.P[c] = this.P[i]; this.T[c] = t; this.F[c] = this.F[i] & ~BREAK; this.tripOf[c++] = x; });
      this.start[x + 1] = c;
    }
    (runs?.b || []).forEach((l, e) => { for (const c of l) this.F[c] &= ~(FLAG | (e ? BOARD : LEAVE)); });      // where a trip begins, and where one ends (tools/parallel.mjs)
    // stations within a city: -1 not known. usual: not printed, the one this railroad normally used
    this.split = new Map((raw.split || []).map(([p, ...l]) => [p, new Set(l)]));      // towns where no cars go over from one station to another, or only not from these
    this.ends = new Map(); for (const [p, s, l] of raw.ends || []) (this.ends.get(p) || this.ends.set(p, new Map()).get(p)).set(s, l && new Set(l));      // town -> station -> the railroads whose trains begin and end there, null: all others
    this.stations = raw.st; this.stn = new Int16Array(m).fill(-1); this.usual = new Uint8Array(m);
    for (let i = 0, k = 0; i < raw.si.length; i++) { k += raw.si[i]; this.stn[k] = raw.sv[i] >> 1; this.usual[k] = raw.sv[i] & 1; }
    for (let i = m0; i < m; i++) { this.stn[i] = this.stn[from[i - m0]]; this.usual[i] = this.usual[from[i - m0]]; }
    this.breaks();
    // what is searched: the runs of the services. A printed table is only what a run was read from, unless it is a run by itself
    this.services = (runs?.s || []).map(([t, way, own, tables, back = -1, meets = [], links = []], id) => ({ id, web: id, title: this.titles[t] || '', way, runs: own, tables, back: back < -1 ? -2 - back : back, mutual: back >= 0, turn: back < -1 ? -2 - back : back, links, meets })); this.drawings = new Map(runs?.w || []); this.pages = new Map((runs?.pages || []).map(([id, ...page]) => [id, page])); this.firsts = new Set(runs?.f || []); this.divide(runs?.p || [], runs?.m); this.hours = new Map(); for (const [id, ...h] of runs?.hr || []) (this.hours.get(id) || this.hours.set(id, []).get(id)).push(h); this.legs = new Map(runs?.g || []); this.serviceOf = new Int32Array(n).fill(-1);
    this.services.forEach((v, k) => { for (const x of v.tables) this.serviceOf[x] = k; }); this.services.forEach((v, k) => { for (const x of v.runs) this.serviceOf[x] = k; });
    this.isRun = new Uint8Array(n).fill(this.services.length ? 0 : 1); for (const v of this.services) for (const x of v.runs) this.isRun[x] = 1;
    // a place can be boarded at the latest of its consecutive lines (arrive / leave, or two stations), unless the trip ends there
    const cnt = new Int32Array(places.length + 1);
    for (let i = 0; i < m;) {
      const p = this.P[i], e = this.start[this.tripOf[i] + 1]; let j = i, last = i; const first = i === this.start[this.tripOf[i]];      // it starts in this city: at the first station it leaves from
      while (j < e && this.P[j] === p) { const cj = this.F[j] & CORNER, cl = this.F[last] & CORNER; if (first && this.stn[j] !== this.stn[i] && this.stn[i] >= 0) { j++; continue; } if (cl && !cj || cj === cl && this.T[j] >= this.T[last]) last = j; j++; }
      if (p >= 0 && j < e && this.isRun[this.tripOf[i]]) { this.board[last] = 1; cnt[p + 1]++; }
      i = j;
    }
    for (let i = 0; i < places.length; i++) cnt[i + 1] += cnt[i];
    this.at = cnt; this.calls = new Int32Array(cnt[places.length]); const w = cnt.slice();
    for (let i = 0; i < m; i++) if (this.board[i]) this.calls[w[this.P[i]]++] = i;
  }
  /** Which part of a city a line belongs to: a station number, -2 for buses, -1 when not known. */
  part(i) { return this.isTrain(this.tripOf[i]) ? this.stn[i] : -2; }
  /** Minutes needed to change from line i to line j in the same place: an hour when a city with several stations may have to be crossed. */
  gap(i, j, least = 15) {
    this.clockwise(); if (!this.multi[this.P[i]]) return least; const a = this.part(i), b = this.part(j);
    return a !== b || a === -1 ? Math.max(60, least) : a === -2 ? Math.max(30, least) : least;
  }
  /** The numbers of a trip, as printed: '25-125' -> ['25', '125']. Zeros are not numbers. A number that the build gave to parts of one train ('~90001', where the railroad prints none) counts here, and is shown nowhere. */
  figures(x) { return (this.figures_ ??= [])[x] ??= String(this.unsaid.get(x) || this.no[x] || '').match(/(?:\b[BDN])?\d+/g)?.filter(v => /[1-9]/.test(v)) || []; }
  /**
   * Two columns side by side in one table are two trains or buses when most of the towns they share have other minutes: no table prints one train twice. The George Washington from Washington is No. 1, that from Newport News No. 41,
   * half an hour ahead of it all the way to Cincinnati. times: how many towns with other minutes there must be for one with the same; five for trains of one name, for what leaves together
   * is one train that parts later (1, 21 and 31 of the Sunshine Special, from St. Louis at 5:30 PM).
   */
  sideBySide(x, y, times = 1) {
    if (x === y || this.tableOf[x] !== this.tableOf[y] || this.source(x).page !== this.source(y).page) return false; const at = x => { const m = new Map(); for (let c = this.start[x]; c < this.start[x + 1]; c++) if (this.P[c] >= 0) (m.get(this.P[c]) || m.set(this.P[c], new Set()).get(this.P[c])).add(mod(this.T[c])); return m; };
    const a = at(x), b = at(y); let same = 0, other = 0; for (const [p, l] of a) if (b.has(p)) [...l].some(t => b.get(p).has(t)) ? same++ : other++; return other > 2 && other > times * same;
  }
  isTrain(x) { return this.tables[this.tableOf[x]][0] === 1; }
  /** The printed trip line c was taken from. */
  source_(c) { const m = this.start[this.printed]; return this.tripOf[c < m ? c : this.from[c - m]]; }
  /**
   * By what the passengers of a train go from line a to line b, the next town of its table: '' in the train itself, or 'bus', 'ferry', 'steamer' or 'connection' (another train, or the subway). The Guide marks many of these; the others
   * are in tools/crossings.txt. Where a train is drawn, looked up or counted, this says whether it is one there.
   */
  by(a, b) {
    const p = this.P[a], q = this.P[b]; if (p === q || !this.isTrain(this.tripOf[a])) return ''; const x = this.tripOf[a], f = this.F[a] | this.F[b];
    // to a town that is marked it goes by bus, and from there too; where the bus has a way of its own beyond that, from Iron Ridge to Fond du Lac, the train goes as far as its first town. And to one that it has a line of its own for: the bus from Stone Harbor is in Cape May Court House at 6:19, the train at 6:23
    const beyond = (c, d) => { let i = c; while (this.tripOf[i] === x && this.P[i] === this.P[c]) { if (!(this.F[i] & BUS)) return true; i += d; } return this.tripOf[i] === x && this.F[i - d] & this.F[i] & BUS; }, bus = this.F[a] & this.F[b] & BUS || (this.F[a] & BUS ? !beyond(a, -1) : this.F[b] & BUS && !beyond(b, 1)); let kind = bus ? 1 : f & BOAT ? 2 : 0;
    if (!kind && p >= 0 && q >= 0) { const l = this.crossings.get(`${p},${q}`), o = l && this.tables[this.tableOf[this.source_(a)]][1]; kind = l?.find(c => c.firms.has(o) !== c.not && mod(this.T[b] - this.T[a] + 60) - 60 <= c.most)?.kind || 0; }
    if (kind === 1 && [a, b].some(c => /ferr(y|ies)$/.test(this.stations[this.stn[c]] || ''))) kind = 2;      // the coaches of the Baltimore & Ohio go to 42d Street, and its ferry to Liberty Street
    return kind === 2 && this.miles(p, q) > 60 ? 'steamer' : ['', 'bus', 'ferry', 'connection'][kind];
  }
  service(x) { return this.services[this.serviceOf[x]] || null; }
  /**
   * A drawing shows all that a train is a part of, the cars it hands on and takes over too. A trip is what one company runs of that in one piece, its main line with its branches, and every stretch belongs to one trip and no other (tools/trips.mjs). Most
   * drawings are of one trip: a service. Of the others p says whose each stretch is, and which trips have their own there: the first is the service itself, and the others look like one, with its runs. web: the service whose drawing it is, part: the lane and
   * the first and last hop of its main line, turn: the trip that comes back. all: by their numbers; trips: all of them, each a page.
   */
  divide(p, met = []) {
    this.met = new Map(met);
    this.all = this.services.slice(); this.whose = new Map(); for (const [web, hops, own] of p) { this.whose.set(web, hops); for (const [id, title, way, turn, tables, ...part] of own) this.all[id] = Object.assign(id === web ? this.services[web] : { ...this.services[web], links: [] }, { id, web, title: this.titles[title] || '', way, turn, tables, part }); } this.trips = this.all.filter(Boolean);
  }
  /** The trip that comes back, or null. */
  returnOf(v) { return this.all[v.turn] || null; }
  /** Puts into the lanes of a drawing which trip has each hop (whose), and the stretches that are not those of the trip it is drawn for (others): [{ a, z: the first and the last hop, v }] */
  shared(web, whose) {
    const { of } = web; for (const [i, lane] of web.lanes.entries()) {
      const n = strip(lane).length; lane.whose = Array.from({ length: n }, (_, h) => h ? whose(i, h) : null); const l = lane.others = []; for (let h = 1; h < n; h++) { const v = lane.whose[h]; if (v === of) continue; if (l.at(-1)?.v === v && l.at(-1).z === h - 1) l.at(-1).z = h; else l.push({ a: h, z: h, v }); }
    } return web;
  }
  /** The stretches of its drawing that a trip has to itself, its main line first: [{ lane, nodes: the stops, from, to: whether it leaves or joins another of them there }] */
  mine(v) {
    const web = this.diagram(v), out = []; for (const lane of web.lanes) { const s = strip(lane); let last = null; for (let h = 1; h < s.length; h++) if (lane.whose[h] !== v || lane.beyond && !this.whose.has(v.web)) last = null; else if (last) last.nodes.push(s[h]); else out.push(last = { lane, nodes: [s[h - 1], s[h]] }); }
    if (this.pieces(v).length > 1 && !out.some(l => l.nodes.includes(web.stem[0]) && l.nodes.includes(web.stem.at(-1)))) { const { lane } = out[0], all = new Set(web.stem); out.splice(0, out.length, { lane, nodes: web.stem }, ...out.filter(l => !l.nodes.every(q => all.has(q)))); }      // the two meet on the line of a third
    const on = (q, l) => out.some(o => o !== l && o.nodes.includes(q)); for (const l of out) { l.from = on(l.nodes[0], l); l.to = on(l.nodes.at(-1), l); } const main = out.find(l => web.stem.length > 1 && l.nodes.includes(web.stem[0]) && l.nodes.includes(web.stem.at(-1))); return main ? [main, ...out.filter(l => l !== main)] : out;
  }
  /**
   * The stops of a line to show before all are asked for: its ends and those that must be there (key), and then the towns where the most trains and buses call, until there are `most`, but `least` of them however many must be there: the junctions of the Chief
   * are no reason to leave out Albuquerque. None of them stands close to another one, so that the suburbs of Los Angeles do not take the places of the towns on the way.
   */
  mainStops(l, key, most, least) {
    const weight = q => this.places[q.p]?.count || 0, out = l.filter((q, i) => !i || i === l.length - 1 || key(q)), all = this.miles(l[0]?.p, l.at(-1)?.p) || 0, had = new Set(out.map(q => q.p)); let left = Math.max(most - out.length, least);
    for (const q of l.filter(q => !had.has(q.p)).sort((a, b) => weight(b) - weight(a))) { if (!left) break; if (had.has(q.p) || [...had].some(p => this.miles(p, q.p) < all / 40)) continue; had.add(q.p); out.push(q); left--; } return out;
  }
  /** The stops of a drawing by their town. */
  placed(web) { return web.at ??= web.nodes.reduce((m, q) => (m.get(q.p) || m.set(q.p, []).get(q.p)).push(q) && m, new Map()); }
  /** Gives every hop of the drawing of v to its trip, and finds the main line of v itself in it (stem). */
  allot(web, v) {
    const hops = this.whose.get(v.web) || []; web.stem ??= v.part ? strip(web.lanes[v.part[0]]).slice(v.part[1] - 1, v.part[2] + 1) : web.lanes[0].nodes;
    return this.shared(web, (i, h) => { const [j, k] = web.lanes[i].was?.[h] || [i, h], o = hops.find(([l, a, z]) => l === j && k >= a && k <= z); return this.all[o ? o[3] : v.web]; });
  }
  /** The pieces of the main line of a trip, in their order: [[lane, the first hop, the last one]]. The Columbine of the Union Pacific has its own way from Omaha to North Platte, where it joins the line of another train from Chicago, and that one from there to Denver. */
  pieces(v) { const [i, a, z, , ...more] = v.part || [0]; return [[i, a, z], ...Array.from({ length: more.length / 3 }, (_, k) => more.slice(3 * k, 3 * k + 3))]; }
  /** Draws the main line of a trip as one line where it goes over from one lane into another: what is left of the two is a lane that joins it there, or leaves it. was: the lane and the hop that each hop had. */
  straighten(web, v) {
    const l = this.pieces(v), { lanes } = web; if (l.length < 2) return web; const had = new Map(); lanes.forEach((l, i) => strip(l).forEach((q, h, s) => { if (h) (had.get(q) || had.set(q, []).get(q)).push([s[h - 1], i, h]); }));
    web.stem = l.flatMap(([i, a, z], k) => strip(lanes[i]).slice(a - 1, k < l.length - 1 ? z : z + 1)); let main = lanes[l[0][0]];
    for (const [i] of l.slice(1)) {
      const next = lanes[i]; if (next === main) continue; const [on, off] = main.to?.lane === next ? [next, next.nodes.indexOf(main.to)] : [main, main.nodes.indexOf(next.from)], first = on === next; if (off < 0) continue; const rest = { ...on }, line = { ...main, beyond: false, cars: false };
      if (first) { rest.nodes = next.nodes.slice(0, off); rest.to = main.to; line.nodes = [...main.nodes, ...next.nodes.slice(off)]; line.to = next.to; } else { rest.nodes = main.nodes.slice(off + 1); rest.from = next.from; line.nodes = [...main.nodes.slice(0, off + 1), ...next.nodes]; line.to = next.to; }
      // whose the line is from the junction on, and by which number, is said at the junction for the one that goes on there, and at the first stop beyond it for the other
      const at = on.nodes[off], was = first ? main.nodes.at(-1) : main.nodes[off - 1], far = first ? null : next.nodes[0]; if (far && rest.nodes[0]) Object.assign(rest.nodes[0], at.op && !rest.nodes[0].op ? { op: at.op, no: at.no } : {}); if (far) { at.firm = far.firm; at.no = far.no; } at.op = was && was.firm === at.firm && !at.no ? '' : at.firm;
      for (const o of [line, rest]) for (const q of o.nodes) q.lane = o; const [p, q] = [lanes.indexOf(main), lanes.indexOf(next)].sort((a, b) => a - b); lanes[p] = line; lanes[q] = rest; main = line;
    }
    web.lanes = lanes.filter(l => l.nodes.length || l.from && l.to); for (const l of web.lanes) { const s = strip(l); l.was = s.map((q, h) => h ? had.get(q)?.find(([a]) => a === s[h - 1])?.slice(1) : null); } return web;
  }
  /** The trip that a run belongs to between two of its lines, or on the hop that begins at line a: the one that has the longest part of the way. */
  tripOn(x, a = this.start[x], b = -1) {
    const v = this.service(x), l = []; if (!v || !this.whose.has(v.web)) return v; if (b < 0) { b = a + 1; while (b < this.start[x + 1] - 1 && (this.P[b] < 0 || this.P[b] === this.P[a])) b++; } if (b >= this.start[x + 1]) { b = this.start[x + 1] - 1; a = Math.max(this.start[x], b - 1); }
    for (let c = a; c <= b; c++) l.push([this.P[c], this.T[c]]); return this.tripAlong(v, l);
  }
  /** The trips that a run is between two of its lines, one after the other, as its through cars go from train to train: [{ v, from, to: the lines }]. A hop that is on no page counts to the one before, and so does a ferry: the boat of 8:30 from Oakland Pier took the passengers of two trains, and is neither's. */
  tripsOn(x, a, b) {
    const v = this.service(x), out = []; if (!v) return out; if (!this.whose.has(v.web)) return [{ v, from: a, to: b }]; const web = this.sheet(v); let was = a, first = a;
    for (let c = a + 1; c <= b; c++) { if (this.P[c] < 0) continue; if (this.P[was] >= 0 && this.P[was] !== this.P[c]) { const o = out.length && this.by(was, c) === 'ferry' ? null : this.ownerAt(web, this.P[was], this.T[was], this.P[c], this.T[c], out.at(-1)?.v); if (o && o !== out.at(-1)?.v) { out.push({ v: o, from: first, to: c }); } else if (out.length) out.at(-1).to = c; if (out.length) first = c; } was = c; }
    return out.length ? out : [{ v, from: a, to: b }];
  }
  /** Whether cars go over between two trips: the page of one has the other. */
  linked(v, w) { const on = (v, w) => this.diagram(v).lanes.some(l => l.whose?.includes(w)); return on(v, w) || on(w, v); }
  /** A ride in one line of the guide, in parts where its trains only meet and passengers change: a summary has New York to Richmond in one column, though no cars go through. */
  changing(l) {
    if (!this.isTrain(l.trip)) return [l]; const at = this.tripsOn(l.trip, l.from, l.to), out = [{ ...l }], when = c => l.dep + this.T[c] - this.T[l.from];
    for (let i = 1; i < at.length; i++) if (at[i].v !== at[i - 1].v && !this.linked(at[i - 1].v, at[i].v)) { let c = at[i].from; const last = out.at(-1); if (c <= last.from) continue; const z = c; while (c + 1 < l.to && this.P[c + 1] === this.P[z]) c++; out.push({ ...last, from: c, dep: when(c) }); last.to = z; last.arr = when(z); }
    return out;
  }
  /** The trip of the drawing of v that has the longest part of a way, [[town, minute]]. */
  tripAlong(v, l) {
    if (!this.whose.has(v.web)) return v; const by = new Map(), web = this.sheet(v); let was = null; for (const now of l) { if (now[0] < 0) continue; if (was && was[0] !== now[0]) { const o = this.ownerAt(web, ...was, ...now); if (o) by.set(o, (by.get(o) || 0) + (this.miles(was[0], now[0]) || 0) + .1); } was = now; }
    return [...by].sort((a, b) => b[1] - a[1])[0]?.[0] || v;
  }
  /** The trip that has the hop from town p at minute t to q at u in a drawing: where two trains are in a town at that hour, the one whose line has both stops. stay: the one that it is as long as that has the hop too. */
  ownerAt(web, p, t, q, u, stay = null) {
    const at = this.placed(web), near = (p, t) => (at.get(p) || []).map(q => [q, Math.min(...[q.arr, q.dep].map(v => Math.abs(mod(v - t + DAY / 2) - DAY / 2)))]).filter(k => k[1] < 20).sort((a, b) => a[1] - b[1]), from = near(p, t), to = near(q, u);
    const hop = (a, b) => { for (const l of new Set([b.lane, a.lane])) { const s = strip(l), i = s.indexOf(a), j = s.lastIndexOf(b); if (i >= 0 && j > i) return l.whose[j]; } return null; }; let best = null, off = 1e9;
    if (stay) for (const [a, d] of from) for (const [b, e] of to) if (d + e <= from[0][1] + to[0][1] + 5 && hop(a, b) === stay) return stay;
    for (const [a, d] of from) for (const [b, e] of to) if (d + e < off) { const v = hop(a, b); if (v) { best = v; off = d + e; } } if (best) return best;
    const [a, b] = [from[0]?.[0], to[0]?.[0]]; return b && b.lane.whose[strip(b.lane).indexOf(b)] || a && a.lane.whose[strip(a.lane).indexOf(a) + 1] || null;
  }
  /** The stops of the main line of a trip, the stretch it is called after, as the data has them: [{ c: the printed line, arr, dep, firm: who runs it from there on }] */
  stem(v) {
    const raw = this.drawings.get(v.web); if (!raw) return this.sections(v)[0].calls.map(k => ({ c: k.c, arr: k.t, dep: k.t, firm: this.operator(k.x) }));
    const lane = i => { const [, , , cs, ts, stays, firms] = raw[i]; let c = 0, t = 0, f = 0, firm = ''; return cs.map((d, j) => { c += d; t += ts[j]; if (firms[f] === j) { firm = this.ops[firms[f + 1]] || ''; f += 3; } return { c, arr: t, dep: t + stays[j], firm }; }); }, node = k => { let i = 0; while (k >= raw[i][3].length) k -= raw[i++][3].length; return lane(i)[k]; };
    if (!v.part) return lane(0); const pieces = this.pieces(v); return pieces.flatMap(([i, a, z], k) => { const l = lane(i), [, from, to] = raw[i]; if (from >= 0) l.unshift({ ...node(from), firm: l[0]?.firm }); if (to >= 0) l.push(node(to)); return l.slice(a - 1, k < pieces.length - 1 ? z : z + 1); });
  }
  /** The runs of a service, main run first, as fold() gives them. */
  sections(v) {
    if (v.calls) return v.calls; const m0 = this.start[this.printed], out = [], clock = new Map();      // clock: when the runs already placed call at each town
    v.runs.forEach((x, k) => {
      const calls = []; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const q = c < m0 ? c : this.from[c - m0]; calls.push({ c: q, t: this.T[c], x: this.tripOf[q] }); }
      // every run is stored from its own first day: put it on the calendar of the main one
      let shift = null; const near = t => Math.abs(t - Math.round(t / DAY) * DAY); if (k) { const m = new Map(); for (const q of calls) for (const t of clock.get(this.P[q.c]) || []) if (near(t - q.t) <= 25) { const d = Math.round((t - q.t) / DAY) * DAY; m.set(d, (m.get(d) || 0) + 1); } shift = [...m].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null; }
      if (k && shift === null) for (const [q, late] of [[calls.at(-1), false], [calls[0], true]]) { const t = clock.get(this.P[q.c])?.[0]; if (t !== undefined) { shift = late ? Math.ceil((t - 30 - q.t) / DAY) * DAY : Math.floor((t + 30 - q.t) / DAY) * DAY; break; } }
      shift ??= 0; if (shift) for (const q of calls) q.t += shift; for (const q of calls) if (this.P[q.c] >= 0) (clock.get(this.P[q.c]) || clock.set(this.P[q.c], []).get(this.P[q.c])).push(q.t);
      out.push({ run: x, shift, calls, trips: x < this.printed ? [x] : this.partsOf(x), first: calls[0].c, last: calls.at(-1).c, dep: calls[0].t, arr: calls.at(-1).t, stops: new Set(calls.map(k => this.P[k.c])).size, meet: v.meets[k] ? { place: v.meets[k][0], end: !!v.meets[k][1] } : null });
    });
    return v.calls = out;
  }
  /** The towns of a train or bus along its main run, each once: when it gets there and leaves, and whose line it is. */
  stopsOf(v) {
    const out = []; for (const { c, t, x } of this.sections(v)[0].calls) { const p = this.P[c], last = out.at(-1); if (p < 0 || this.places[p].lat === undefined) continue; if (last?.p === p) { last.dep = t; continue; } out.push({ p, arr: t, dep: t, firm: this.operator(x) }); } return out;
  }
  /** Lines in order, [{ c, t, x }], as the stops of a drawing: with what other tables print of the same train between far cities. u, v: when it gets there and leaves by Eastern time. i, e: the first and the last line it stands for; c, o: the printed lines where it comes and leaves */
  line(calls, fill = true) {
    const out = []; let z = 1; for (const { c, t, x, i = c } of fill ? this.filled(calls) : calls) {
      const p = this.P[c], own = x ?? this.source_(c), last = out.at(-1); z = p >= 0 ? zone[this.places[p].state] ?? z : z; const u = t + 60 * z;
      if (last?.p === p) { last.dep = t; last.v = u; last.e = i; last.o = c; } else out.push({ p, c, o: c, i, e: i, arr: t, dep: t, u, v: u, firm: this.operator(own), own });
    } return out;
  }
  /** One line of stops as a drawing: what it runs as is said where the company or the number changes. print: these are the lines of one run or table of the train `print`, whose page says whose line they are on; true: of none, and nobody has looked yet. */
  single(stops, print = true) {
    const lane = { from: null, to: null, beyond: false, cars: false, days: '', nodes: stops }; let was = null, no = null;
    const count = new Map(), said = stops.map(q => String(this.no[q.own] || '')); for (const v of said) if (v) count.set(v, (count.get(v) || 0) + 1); const nos = stops.length ? this.steady(stops, said, [...count].sort((a, b) => b[1] - a[1])[0]?.[0]) : said;
    for (const [i, q] of stops.entries()) { const now = nos[i]; q.lane = lane; const new_ = !was || q.firm !== was.firm || now && no && now !== no && !(now.match(/\d+/g) || []).some(f => no.includes(f)); q.op = new_ ? q.firm : ''; q.no = new_ ? now : ''; if (now) no = now; was = q; } if (print) this.hosted(stops, print);
    return this.clocked(this.carried(this.terminals(tails({ nodes: stops, lanes: [lane], ways: [stops] }))));
  }
  /**
   * The number a train has at each stop of a lane, [no], from the one that the column its stop was read from has (say): it keeps the one it has as long as a column of the company with that number goes on to the next stop, and has its usual one wherever that
   * does. The Ohio State Limited was No. 16, 24, 16 and 24 from Cincinnati to Cleveland, as two columns give the same minutes. No. 5 of the Katy is No. 25 from Parsons to Waco: only that is printed there.
   */
  steady(nodes, say, usual = '') {
    if (new Set(usual ? [usual, ...say] : say).size < 2 || !this.isTrain(this.tripOf[nodes[0].c])) return say; const index = this.minuteIndex(this.tripOf[nodes[0].c]).printed, at = (q, no, firm) => { const s = new Map(), f = no.match(/\d+/g) || []; for (const t of new Set([mod(q.arr), mod(q.dep)])) for (const c of index.get(q.p * DAY + t) || []) { const x = this.tripOf[c]; if (this.operator(x) === firm && this.figures(x).some(v => f.includes(v))) s.set(x, c); } return s; };
    const goes = (no, i) => { if (!no || !nodes[i + 1]) return false; const firm = this.operator(this.source_(nodes[i].c)), a = at(nodes[i], no, firm); return a.size > 0 && [...at(nodes[i + 1], no, firm)].some(([x, c]) => a.get(x) < c); };
    const all = say.map((_, i) => !!usual && goes(usual, i)); let no = ''; return say.map((now, i) => no = now === no || i === nodes.length - 1 && no ? no : usual && now !== usual && (all[i] || all[i - 1] && all[i + 1]) ? usual : no && nodes[i].firm === nodes[i - 1].firm && goes(no, i) ? no : now);
  }
  /** The stops of a lane with the company whose line begins there (op), and the number the train has from there (no). track, set by Timetables: whose line it is between two towns. */
  hosted(nodes, v) {
    if (v !== true) {      // on every hop the page of the trip that has it says so: the Lehigh Valley prints a ride from New York to Washington that is the Pennsylvania's to Philadelphia and the Baltimore & Ohio's from there
      const all = this.whose.has(v.web) && this.sheet(v); let of = v; const l = nodes.map((q, i) => { const r = nodes[i + 1]; if (r) of = all && this.ownerAt(all, q.p, q.dep, r.p, r.arr) || v; return this.firmOn(of, q.p, q.dep) ?? this.firmOn(v, q.p, q.dep) ?? q.firm; }); let firm = null, no = ''; nodes.forEach((q, i) => { const was = no; if (q.no) no = q.no; const new_ = !i || l[i] !== firm || q.no && q.no !== was; q.firm = firm = l[i]; q.op = new_ ? firm : ''; q.no = new_ ? no : ''; }); return; }
    if (!this.track || !nodes.length || !this.isTrain(this.tripOf[nodes[0].c])) return; let firm = null, no = ''; const count = new Map(); for (const q of nodes) count.set(q.firm, (count.get(q.firm) || 0) + 1);
    // where the company that prints it has no line, it is the line of one that the train is on anyway, if that has one there
    const near = [...count].sort((a, b) => b[1] - a[1]).map(([f]) => f), own = nodes.map((q, i) => { if (!nodes[i + 1]) return null; const p = nodes[i + 1].p, host = this.track(q.p, p, q.firm); return host === q.firm ? host : near.find(f => f !== q.firm && this.track(q.p, p, f) === f) ?? host; });
    // a few miles of another company between two parts of its own line are no change of company
    for (let i = 1, j; i < own.length - 1; i = j) { j = i + 1; const mine = own[i - 1]; if (own[i] === mine || mine !== nodes[i].firm && this.track(nodes[i].p, nodes[i + 1].p, mine) !== mine) continue; let way = this.miles(nodes[i].p, nodes[i + 1].p) || 0; while (j < own.length - 1 && own[j] !== mine) { way += this.miles(nodes[j].p, nodes[j + 1].p) || 0; j++; } if (j < own.length - 1 && way < 60) own.fill(mine, i, j); }
    nodes.forEach((q, i) => { const now = own[i] ?? own[i - 1] ?? q.firm, was = no, changed = !i || now !== firm; if (q.no) no = q.no; const renumbered = q.no && q.no !== was; q.firm = firm = now; q.op = changed || renumbered ? now : ''; q.no = changed || renumbered ? no : ''; });
  }
  /** The company on whose line train v leaves town p at that minute, as its page has it; undefined where it does not call there. */
  firmOn(v, p, t) { let best, off = 1e9; if (p >= 0) for (const q of this.diagram(v).nodes) if (q.p === p) { const d = Math.abs(mod(q.dep - t + DAY / 2) - DAY / 2); if (d < off) { off = d; best = q.firm; } } return best; }
  /** One run, or one printed table, as a drawing. of: the trip it belongs to, or where only the way between two of its lines counts the one that has that. */
  drawRun(x, a = this.start[x], b = this.start[x + 1] - 1) {
    const v = this.service(x), calls = Array.from({ length: this.start[x + 1] - this.start[x] }, (_, k) => ({ c: this.start[x] + k, t: this.T[this.start[x] + k], x: this.source_(this.start[x] + k) })), of = v && this.tripOn(x, a, b), draw = fill => ({ of, ...this.single(this.line(calls, fill), v || true) }), run = v && this.isRun[x]; let web = draw(true);
    if (run && this.isTrain(x)) { const own = new Set(this.diagram(v).nodes.map(q => q.firm)); if (web.nodes.some(q => !own.has(q.firm))) web = draw(false); }      // what the page of the train does not say was lent by another one, at both ends at the same minutes: No. 511 of the Baltimore & Ohio leaves Philadelphia at 3:30, too
    const l = web.nodes, all = run && this.whose.has(v.web) && this.sheet(v); this.shared(web, (_, h) => all && this.ownerAt(all, l[h - 1].p, l[h - 1].dep, l[h].p, l[h].arr) || of); web.stem = l; return web;
  }
  /**
   * A train or bus as a drawing: its lanes, the main line first, each a list of stops, and from where it leaves another lane and to where it joins one. beyond: past the train itself, by through cars. go: where those come from and go to, [from, to, whether a list of the railroad says so]. stem: the stops of the main line of the trip it is drawn for.
   * A stop where another company's line begins has that company (op) and the number the train has there (no). ways: the stops of each way through the drawing. The build finds out all of this (tools/mirrors.mjs).
   */
  diagram(v) {
    const page = !v.drawing && this.pages.get(v.id); if (!page) return v.drawing ??= this.hours.has(v.id) ? this.timed(v, this.sheet(v, true)) : this.sheet(v); const [raw, hops, stem] = page, web = this.drawn(raw, v, web => web.stem = stem.flatMap(([a, z]) => web.nodes.slice(a, z + 1))); v.drawing = web;
    return this.shared(web, (i, h) => { const o = hops.find(([l, a, z]) => l === i && h >= a && h <= z); return o ? this.all[o[3]] : v; });      // it was written with the hours of its own column already
  }
  /** Where a trip leaves another one or joins it, its own drawing has the times of its own column: No. 155 leaves Pittsburgh at 18:05, and not with No. 45 (tools/hours.mjs). */
  timed(v, web) { for (const [e, c, arr, dep] of this.hours.get(v.id) || []) { const q = web.stem.at(-e); q.c = c; q.arr += arr; q.u += arr; q.dep += dep; q.v += dep; } return web; }
  /**
   * The drawing for the page of a trip. That of a bus has the trains it meets as well, each only as the one trip that it is, from the town where they meet on, or as far as that: met, { bus: [[train, the town, whether the bus leaves from it]] }, which share_runs.mjs
   * has found out: those on whose page the bus is.
   */
  shown(v) {
    const l = (this.met.get(v.id) || []).map(([id, p, out]) => ({ t: this.all[id], p, out })).filter(o => o.t), base = this.diagram(v); if (!l.length || v.shown) return v.shown ??= base;
    const copy = new Map(base.nodes.map(q => [q, { ...q }])), lanes = base.lanes.map(l => ({ ...l, nodes: l.nodes.map(q => copy.get(q)) })); base.lanes.forEach((l, i) => { for (const q of lanes[i].nodes) q.lane = lanes[i]; lanes[i].from = copy.get(l.from) || null; lanes[i].to = copy.get(l.to) || null; });
    const stem = base.stem.map(q => copy.get(q)); for (const { t, p, out } of l) {
      const q = stem.find(q => q.p === p), s = this.mine(t).find(l => l.nodes.some(k => k.p === p))?.nodes, i = s ? s.findIndex(k => k.p === p) : -1, part = i < 0 ? [] : out ? s.slice(0, i + 1) : s.slice(i); if (!q || part.length < 2) continue;
      const at = part[out ? part.length - 1 : 0], off = out ? DAY * Math.floor((q.v + 15 - at.u) / DAY) : DAY * Math.ceil((q.u - 15 - at.v) / DAY), lane = { from: out ? null : q, to: out ? q : null, beyond: true, cars: false, train: t, days: '', nodes: [] };
      lane.nodes = part.map((k, j) => ({ ...k, lane, by: '', coach: null, arr: k.arr + off, dep: k.dep + off, u: k.u + off, v: k.v + off, ...(!j && { op: k.firm }) })); lane.whose = [null, ...lane.nodes.map(() => t)].slice(0, strip(lane).length); lane.others = [{ a: 1, z: strip(lane).length - 1, v: t }]; lanes.push(lane);
    }
    return v.shown = this.waysIn({ ...base, at: undefined, stem, lanes, nodes: lanes.flatMap(l => l.nodes) });
  }
  /** Finds the ways through a drawing: each lane from the start of the main line, or of its own, to an end. */
  waysIn(web) {
    const until = q => q ? [...(q.lane.from ? until(q.lane.from) : []), ...q.lane.nodes.slice(0, q.lane.nodes.indexOf(q) + 1)] : [], after = q => q ? [...q.lane.nodes.slice(q.lane.nodes.indexOf(q)), ...(q.lane.to ? after(q.lane.to) : [])] : [];
    web.ways = over(web).map(l => [...until(l.from), ...l.nodes, ...after(l.to)]); return web;
  }
  /** The drawing of a trip without its through trains: only the stretches that it has to itself. The same as diagram() where it has no others. */
  alone(v) {
    const web = this.diagram(v), copy = new Map(); if (v.alone || !web.lanes.some(l => l.others?.length)) return v.alone ??= web;
    const lanes = this.mine(v).map(s => { const lane = { from: null, to: null, beyond: false, cars: false, days: s.lane.days, nodes: [] }; for (const q of s.nodes) if (!copy.has(q)) { const c = { ...q, lane }; copy.set(q, c); lane.nodes.push(c); } const [a, z] = [s.nodes[0], s.nodes.at(-1)].map(q => copy.get(q)); if (a.lane !== lane) lane.from = a; if (z.lane !== lane) { lane.to = z; if (s.lane.to === s.nodes.at(-1)) Object.assign(lane, { by: s.lane.by, coach: s.lane.coach }); } return lane; });
    for (const { nodes, firm, no, train } of this.runsAs(web)) { const [a, b] = nodes.map(q => copy.get(q)); if (!train && a && b && a.lane === b.lane) Object.assign(a, { firm, op: firm, no }); }
    return v.alone = this.shared(this.waysIn(tails({ of: v, lanes, nodes: lanes.flatMap(l => l.nodes), stem: lanes[0].nodes })), () => v);      // what runs on from its last stop is not on this drawing
  }
  /** By which numbers a trip runs on the stretches that it has to itself, its main line first: [[company, [number]]] */
  numbersOf(v) {
    const by = new Map(), web = this.alone(v), main = new Set(web.stem); for (const o of this.runsAs(web).sort((a, b) => main.has(b.nodes[1]) - main.has(a.nodes[1]))) { const l = by.get(o.firm) || by.set(o.firm, []).get(o.firm); if (o.no && !l.includes(o.no)) l.push(o.no); }
    return [...by];
  }
  /** The drawing that a trip was found in, with every trip that has a stretch of it. Its page is this one, or was made of it by tools/parallel.mjs. */
  sheet(v, anew) {
    if (v.sheet && !anew) return v.sheet; const raw = this.drawings.get(v.web), web = this.allot(raw ? this.drawn(raw, v, web => this.straighten(web, v)) : { of: v, ...this.single(this.line(this.sections(v)[0].calls), false) }, v); if (!anew) v.sheet = web; return web;
  }
  /** Lanes as the data has them, as a drawing. line: finds the main line in it. */
  drawn(raw, v, line) {
    const nodes = [], sum = l => { let k = 0; return l.map(d => k += d); }, lanes = raw.map(([kind, , , cs, ts, stays, firms, day, go]) => {
      const lane = { from: null, to: null, beyond: !!(kind & 1), cars: !!(kind & 2), ...(kind & 4 && { coach: this.service(this.tripOf[sum(cs)[0]]) }), days: day < 0 ? '' : this.dayList[day][0], nodes: [], ...(go && { go }) }, c = sum(cs), t = sum(ts); let f = -3, firm = '', at = 1;
      c.forEach((c, i) => { const p = this.P[c], z = 60 * (at = p >= 0 ? zone[this.places[p].state] ?? at : at), q = { p, c, arr: t[i], dep: t[i] + stays[i], u: t[i] + z, v: t[i] + stays[i] + z, lane, op: '', no: '' }; if (firms[f + 3] === i) { f += 3; firm = q.op = this.ops[firms[f + 1]] || ''; q.no = firms[f + 2]; } q.firm = firm; lane.nodes.push(q); nodes.push(q); }); return lane;
    }); raw.forEach(([, a, b], i) => { lanes[i].from = nodes[a] || null; lanes[i].to = nodes[b] || null; });
    const web = { of: v, nodes, lanes }; line(web); this.waysIn(web); return this.plain ? web : this.clocked(this.carried(this.terminals(tails(web))));      // plain: with the times as they are stored, for the build
  }
  /**
   * By whose clock each stop is printed. That of its state is not always right: the Chesapeake and Ohio runs through Kentucky by the time of Cincinnati, and other tables have Cincinnati by that of Kentucky. A train that would arrive before it left keeps, for as
   * many towns as it takes, the clock of another state on its way, so that no hop is impossible: q.clock, the minutes to add to u and v.
   */
  clocked(web) {
    if (!web.nodes.length) return web; this.clocks(web); for (const lane of web.lanes) this.misfits(strip(lane)); return web;
  }
  /** How many minutes the clock by which a train is printed at p at t is off that of the state. */
  clockAt(v, p, t) { return v && this.diagram(v).nodes.find(q => q.p === p && (mod(q.arr) === mod(t) || mod(q.dep) === mod(t)))?.clock || 0; }
  /** The minutes that a train takes from p at t to q at u, by one clock. */
  lasts(v, p, t, q, u) { return this.minutes(p, t, q, u) + this.clockAt(v, q, u) - this.clockAt(v, p, t); }
  clocks(web) {
    const train = this.isTrain(this.tripOf[web.nodes[0].c]), place = q => this.places[q.p], of = q => q.p >= 0 ? zone[place(q).state] : undefined;
    for (const lane of web.lanes) {
      const l = strip(lane).filter(q => of(q) !== undefined && place(q).lat !== undefined), here = [...new Set(l.map(of))]; if (l.length < 2 || here.length < 2) continue;
      const odd = (i, t) => t < -2 || (m => m > 3 && m > 1.1 * topSpeed(train, m) * (t + 4) / 60 + 1)(this.miles(l[i - 1].p, l[i].p)) ? 8 : t > this.miles(l[i - 1].p, l[i].p) / (train ? 22 : 18) * 60 + 60 ? 2 : 0, at = q => q.clock || 0;
      if (!l.some((q, i) => i && odd(i, q.u + at(q) - l[i - 1].v - at(l[i - 1])) === 8)) continue;
      const may = l.map(q => q.lane !== lane ? [at(q)] : WHOLE.has(place(q).state) ? [0] : here.map(z => 60 * (z - of(q))).filter(m => Math.abs(m) <= 60)), from = []; let best = may[0].map(m => m && .15);      // the stops of another lane have theirs
      for (let i = 1; i < l.length; i++) { const step = may[i].map(m => { let w = 1e9, k = 0; may[i - 1].forEach((o, j) => { const c = best[j] + odd(i, l[i].u + m - l[i - 1].v - o) + (m && o !== m || o && o !== m ? 1 : 0); if (c < w) { w = c; k = j; } }); return [w + (m && .15), k]; }); best = step.map(s => s[0]); from.push(step.map(s => s[1])); }
      let k = best.indexOf(Math.min(...best)); for (let i = l.length - 1; i >= 0; i--) { const m = may[i][k]; if (m && l[i].lane === lane) l[i].clock = m; if (i) k = from[i - 1][k]; }
    }
  }
  /**
   * Barre 9:25, between a stop at 8:35 and one at 8:50, was misread. Of two stops that are out of order the one that does not fit between those beside it, or that is farther from where the time of these would have it, is doubtful: q.odd.
   */
  misfits(l) {
    const u = q => q.u + (q.clock || 0), v = q => q.v + (q.clock || 0), fits = (a, b) => !a || !b || u(b) - v(a) >= -2, off = i => { const a = l[i - 1], b = l[i + 1], q = l[i]; if (!a || !b) return 0; const m = this.miles(a.p, q.p) ?? 1, k = this.miles(q.p, b.p) ?? 1; return Math.abs(u(q) - v(a) - (u(b) - v(a)) * (m + k ? m / (m + k) : .5)); };
    for (let i = 1; i < l.length; i++) {
      const a = l[i - 1], b = l[i]; if (fits(a, b) || a.odd || b.odd) continue; const one = fits(l[i - 2], b) && !(l[i - 2]?.odd), two = fits(a, l[i + 1]); (one && two ? off(i - 1) > off(i) ? a : b : one ? a : b).odd = true;
    }
  }
  /** Whether the trains of a railroad begin and end at the station of a printed line, as tools/stations.txt has it; undefined where that does not know the town, or the line has no station. */
  isEnd(c, firm) { const m = this.ends.get(this.P[c]), own = l => !!l?.has(this.ops.indexOf(firm)); if (!m || this.stn[c] < 0) return undefined; if (own(m.get(this.stn[c]))) return true; return m.get(this.stn[c]) === null && ![...m.values()].some(own); }
  /**
   * One train can have two stations in a city: it leaves New York from Grand Central at 10:30 and from 125th Street at 10:40, and the way back ends the other way round. It sets out at the first of them and has arrived at the last, but only at one where the
   * trains of its railroad begin and end: a coach to the ferry before it is not the train yet, nor the Hudson Tubes behind it. -> { c: the line, t: the minute, also: the line of another station }, or null where it waits there. q: its first or last stop
   */
  tip(q, first, firm, free = () => true) {
    const lines = [], e = this.leaving(q), at = c => q.arr + mod(this.T[c] - this.T[q.c] + DAY / 2) - DAY / 2, near = (g, a, b) => Math.abs(g) <= (this.stn[a] === this.stn[b] ? 20 : 90), two = (a, b) => this.stn[a] !== this.stn[b] ? b : undefined; for (let c = q.c; this.P[c] === q.p && this.tripOf[c] === this.tripOf[q.c]; c++) lines.push(c); for (let c = e; !lines.includes(c) && this.P[c] === q.p; c--) lines.splice(lines.findLastIndex(b => this.tripOf[b] === this.tripOf[q.c]) + 1, 0, c);
    const real = lines.filter(c => this.isEnd(c, firm)), c = first ? real[0] : real.at(-1); if (first) {
      if (c !== undefined && at(c) < q.dep - 90) return { c: e, t: q.dep };      // cars from elsewhere come in at that station, long before
      if (c !== undefined && this.isEnd(q.c, firm) === false) return { c, t: at(c), also: two(c, e) }; const begun = this.P[this.start[this.tripOf[q.c]]] === q.p || this.start[this.tripOf[q.c]] === q.c - 1 || this.by(this.start[this.tripOf[q.c]], q.c); return q.dep !== q.arr && begun && near(q.dep - q.arr, q.c, e) && !(this.F[q.c] & ARR) && !(this.stn[q.c] === this.stn[e] && (this.stn[e] >= 0 || !this.ends.has(q.p))) && free(e) ? { c: q.c, t: q.arr, also: two(q.c, e) } : null;      // twice at one station: another train comes there at the first of the two times, and this one leaves at the second. So where the column comes from another town
    }
    if (c !== undefined && c !== e && this.isEnd(e, firm) === false) return { c, t: at(c), also: two(c, c === q.c ? e : q.c) }; if (c !== undefined && this.isEnd(q.c, firm) === false) return { c, t: at(c), also: two(c, q.c) };
    if (!(q.dep > q.arr && near(q.dep - q.arr, q.c, e) && !(this.F[e] & DEP) && free(e))) return null; return /ferry|Hudson Terminal/.test(this.stations[this.stn[e]] || '') ? { c: q.c, t: q.arr, also: e, stays: true } : { c: e, t: q.dep, also: two(e, q.c) };      // from Newark on by another train, or by one of two ferries
  }
  /** Where one railroad hands a train to the next it has come to the station where one of the two has its end: 125th Street 9:54, Grand Central 10:05, and from there on by the New York Central at 11:30. from: the one that brings it. -> { c: the line, t: minutes later }, or null if q is there already */
  handed(q, from) {
    const real = c => [from, q.firm].some(o => this.isEnd(c, o)); if (q.p < 0 || from === q.firm || real(q.c)) return null; let c = q.c + 1; while (this.P[c] === q.p && this.tripOf[c] === this.tripOf[q.c] && !real(c)) c++;
    const t = mod(this.T[c] - this.T[q.c]); return this.P[c] === q.p && this.tripOf[c] === this.tripOf[q.c] && t <= 20 ? { c, t } : null;
  }
  /** Whether one column prints both lines, and at two stations. */
  elsewhere(b, c) { return b !== c && this.tripOf[b] === this.tripOf[c] && this.stn[b] >= 0 && this.stn[c] >= 0 && this.stn[b] !== this.stn[c]; }
  /** The first and the last stop of each line of a drawing, as tip() has them. The other station is noted at the stop, also: the printed line. Not where a branch hangs on the stop, unless one column prints both stations. */
  terminals(web) {
    for (const l of web.lanes) {
      const a = l.nodes[0], z = l.nodes.at(-1); if (!a || a === z || a.p < 0 || z.p < 0) continue; const free = q => c => !web.lanes.some(o => o.from === q || o.to === q) || this.elsewhere(q.c, c);
      for (const [q, first, firm] of [[a, true, a.firm], [z, false, l.nodes.at(-2).firm]]) {
        const e = (first ? l.from : l.to) ? null : this.tip(q, first, firm, free(q)); if (!e) continue; const z = q.u - q.arr; q.also = e.also; if (e.stays) continue; q.c = q.o = e.c; q.arr = q.dep = e.t; q.u = q.v = e.t + z;
      }
      l.nodes.forEach((q, i) => { const e = i && q !== z ? this.handed(q, l.nodes[i - 1].firm) : null; if (e) { q.also = q.c; q.o ??= q.c; q.c = e.c; q.arr += e.t; q.u += e.t; } });
    } return web;
  }
  /** The name of the station at a printed line, '' where the table gives none, or says only that it is one near some town. */
  stationOf(c) { const s = this.stn[c] < 0 ? '' : this.stations[this.stn[c]]; return /^(station|bus stop)( near |$)/.test(s) ? '' : s; }
  /**
   * The stations of a stop of a drawing in the order in which the train is there, mostly one: [{ c, arr, dep }], null where it only leaves or only arrives. The Daylight leaves Central Station at 11:00 and 63rd Street at 11:10. With those between the first
   * and the last: the coach of the Erie is at Rockefeller Center at 8:30, at 41st Street at 8:35 and at 34th Street at 8:37.
   */
  halts(q) {
    if (q.lane?.coach && q.p >= 0) {      // the coach on the page of its train: all the corners at which it stops in the town
      let a = q.c, b = q.c; const x = this.tripOf[q.c], had = new Set([this.stationOf(q.c)]); while (a > this.start[x] && this.P[a - 1] === q.p) a--; while (b + 1 < this.start[x + 1] && this.P[b + 1] === q.p) b++; const l = [];
      for (let c = a; c <= b; c++) { const name = this.stationOf(c), t = q.arr + (c < q.c ? -mod(this.T[q.c] - this.T[c]) : mod(this.T[c] - this.T[q.c])); if (c === q.c) l.push({ c, arr: q.arr, dep: q.dep }); else if (name && !had.has(name)) { had.add(name); l.push({ c, arr: t, dep: t }); } }
      return l;
    }
    const l = this.twoHalts(q), [a, b] = l; if (!b || this.tripOf[a.c] !== this.tripOf[b.c] || b.c - a.c < 2) return l; const from = a.arr ?? a.dep, to = b.dep ?? b.arr, had = new Set([a, b].map(o => this.stationOf(o.c))), more = []; let was = from;
    for (let c = a.c + 1; c < b.c; c++) { const name = this.stationOf(c), t = from + mod(this.T[c] - this.T[a.c]); if (!name || had.has(name) || this.P[c] !== q.p || t < was || t > to) continue; had.add(name); more.push({ c, arr: t, dep: t }); was = t; }
    return [a, ...more, b];
  }
  /** The first and the last of them. */
  twoHalts(q) {
    const own = { c: q.c, arr: q.arr, dep: q.dep }, name = c => this.stationOf(c); if (q.also !== undefined) { if (!name(q.also) || name(q.also) === name(q.c)) return [own]; const by = mod(this.T[q.also] - q.dep + DAY / 2) - DAY / 2, o = { c: q.also, arr: q.dep + by, dep: q.dep + by }; return by < 0 ? [o, own] : [own, o]; }
    const z = q.dep > q.arr ? this.leaving(q) : q.c; return z !== q.c && name(z) && name(q.c) && name(z) !== name(q.c) ? [{ ...own, dep: null }, { c: z, arr: null, dep: q.dep }] : [own];
  }
  /**
   * What the train of a drawing runs as, stretch by stretch: [{ lane, nodes: the stops from the one where the stretch begins to the one where it ends, no, firm, train }], the main line first. Its own stretches have its number there (no) and
   * the company; where it is part of another trip there is only that one (train). One stretch ends where the next begins.
   */
  runsAs(web) {
    const out = [], usual = web.of ? this.numberOf(web.of) : ''; for (const lane of web.lanes) {
      const s = strip(lane); let last = null, no = ''; if (!lane.nodes.length) continue;
      for (let h = 1; h < s.length; h++) {
        if ((s[h].lane === lane ? s[h] : lane).by) { last = null; continue; }      // the ferry has no number
        const q = s[h - 1].lane === lane ? s[h - 1] : lane.nodes[0], train = lane.others?.find(o => h >= o.a && h <= o.z)?.v; if (q.op) no = q.no; const own = train ? '' : no || usual;
        if (last && last.train === train && (train || last.no === own && last.firm === q.firm)) last.nodes.push(s[h]); else out.push(last = { lane, nodes: [s[h - 1], s[h]], no: own, firm: q.firm, train });
      }
    } return out;
  }
  /** The stretches of a drawing that a bus with a page of its own does: [{ lane, nodes, firm, coach }], in the way of runsAs. */
  coaches(web) {
    const out = []; for (const lane of web.lanes) {
      const s = strip(lane); let last = null; for (let h = 1; h < s.length; h++) { const { by, coach } = s[h].lane === lane ? s[h] : lane; if (by !== 'bus' || !coach) last = null; else if (last?.coach === coach) last.nodes.push(s[h]); else out.push(last = { lane, nodes: [s[h - 1], s[h]], firm: this.ownerOf(coach), coach }); }
    } return out;
  }
  /** The printed line at which it leaves a stop: the ferry comes to Oakland at 6:20, and the train leaves at 6:43. */
  leaving(q) { let c = q.o ?? q.c; const end = this.start[this.tripOf[c] + 1]; while (c + 1 < end && this.P[c + 1] === q.p) c++; return c; }
  /** Notes in a drawing what its passengers go by where that is not the train: by, at the stop they come to, and at a lane for the way over to the line it joins. -> of each lane its hops, [where that is noted, from, to] */
  afoot(web) {
    return web.lanes.map(l => { const hops = [...l.nodes.map((q, i) => [q, l.nodes[i - 1] || l.from, q]), [l, l.nodes.at(-1) || l.from, l.to]]; for (const [o, a, b] of hops) o.by = l.coach ? a || o === l ? 'bus' : '' : a && b ? this.by(this.leaving(a), b.c) : ''; return hops; });      // coach: one that its railroad runs from its trains
  }
  /** And the bus in the bus guide that does it: coach. */
  carried(web) {
    if (!web.nodes.length || !this.isTrain(this.tripOf[web.nodes[0].c])) return web; const x = this.tripOf[web.nodes[0].c], ways = this.afoot(web);
    for (const [i, l] of web.lanes.entries()) {
      if (l.coach) { for (const o of l.nodes.slice(l.from ? 0 : 1)) o.coach = l.coach; continue; } const hops = ways[i]; let part = []; const done = () => { const coach = part.length ? this.coach(x, [part[0][1], ...part.map(h => h[2])]) : null; for (const [o] of part) o.coach = coach; part = []; };
      for (const h of hops) { const [o] = h; o.coach = null; if (o.by === 'bus') part.push(h); else done(); } done();
    } return web;
  }
  /**
   * The bus with a page of its own that is the coach of train x on this way, stops of { p, arr, dep }, or null: it leaves and comes to the minute the train's table says, and not before the train is there. That is the railroad's own, or one of the
   * bus guide. The railroads had coaches of their own for their trains with a name: there it is the bus of the guide only if that agrees at every stop the train's table has, three or more. A local train just says when the bus goes that anyone may take.
   * One of its own railroad may be some minutes off, for a table can have the train's time where they meet: San Francisco 9:00, Oakland 9:20 or 9:22.
   */
  coach(x, way) {
    way = way.filter(q => q?.p >= 0); const a = way[0], z = way.at(-1), LATE = 5, apart = (t, u) => Math.min(mod(t - u), mod(u - t)); let near; if (way.length < 2 || a.p === z.p || mod(a.dep - a.arr) > DAY / 2) return null;
    const own = !!this.service(x)?.title, need = own ? way.slice(1) : [z], firm = this.operator(x); let best = null;
    for (const c of this.calls.subarray(this.at[a.p], this.at[a.p + 1])) { const y = this.tripOf[c], off = apart(this.T[c], a.dep), its = this.operator(y) === firm; if (this.isTrain(y) || this.conf[y] === 2 || off > (its ? LATE : 0)) continue; let k = 0, late = off; for (let i = c + 1; i < this.start[y + 1] && k < need.length; i++) { const m = this.P[i] === need[k].p ? Math.min(apart(this.T[i], need[k].arr), apart(this.T[i], need[k].dep)) : DAY; if (m <= (its ? LATE : 0)) { late += m; k++; } } if (k === need.length) { if (its && !late) return this.service(y); if (its ? !(near <= late) : !best && (!own || way.length > 2)) { best = this.service(y); if (its) near = late; } } } return best;
  }
  /** The stops of the lines from one to another, for that. */
  callsAt(from, to) { const l = []; for (let c = from; c <= to; c++) if (this.P[c] >= 0) { if (l.at(-1)?.p === this.P[c]) l.at(-1).dep = this.T[c]; else l.push({ p: this.P[c], arr: this.T[c], dep: this.T[c] }); } return l; }
  /** Where the passengers of a trip do not go by the train between two of its lines: [{ a, b: the lines before and after, by, coach }] */
  carriedOn(from, to) {
    const out = []; if (!this.isTrain(this.tripOf[from])) return out; let a = from; for (let i = from + 1; i <= to; i++) { if (this.P[i] < 0) continue; const by = this.P[i] !== this.P[a] && this.by(a, i); if (by) { const last = out.at(-1); if (last?.by === by && last.b === a) last.b = i; else out.push({ a, b: i, by }); } a = i; }
    for (const o of out) o.coach = o.by === 'bus' ? this.coach(this.tripOf[from], this.callsAt(o.a, o.b)) : null; return out;
  }
  /** Does a trip go from one of its lines to a later one: is there a part of the way on which it runs itself, and is it not on a loop? From Brooklyn to New York the passengers of the Long Island change, or go round by Far Rockaway. */
  rides(from, to) { let a = from, itself = false, way = 0; for (let i = from + 1; i <= to; i++) { if (this.P[i] < 0) continue; if (this.P[i] !== this.P[a]) { itself ||= !this.by(a, i); way += this.miles(this.P[a], this.P[i]) || 0; } a = i; } return itself && !(way > 3 * this.miles(this.P[from], this.P[to]) + 15); }
  /** Whether line c is only the first of two stations of the town where its run ends: it has arrived at the last one, as its page says (terminals). */
  before(c) {
    const e = this.start[this.tripOf[c] + 1] - 1; if (e === c || this.P[e] !== this.P[c] || this.F[e] & DEP || this.isEnd(e, this.operator(this.tripOf[e])) === false || /ferry|Hudson Terminal/.test(this.stations[this.stn[e]] || '') || this.T[e] - this.T[c] > (this.stn[c] === this.stn[e] ? 20 : 90)) return false; for (let i = c; i < e; i++) if (this.P[i] !== this.P[e]) return false; return true;
  }
  /** How many branches it has of its own. */
  branches(v) { const raw = this.drawings.get(v.web), l = this.whose.get(v.web) || []; if (!raw) return 0; return raw.filter(([, from, to, cs], i) => { const on = l.filter(o => o[0] === i), size = f => on.filter(f).reduce((k, [, a, z]) => k + z - a + 1, 0); return v.id === v.web ? cs.length - 1 + (from >= 0) + (to >= 0) > size(() => true) : size(o => o[3] === v.id) > 0; }).length - 1; }
  /** Has its drawing more than one line? */
  forks(v) { return (this.drawings.get(v.web)?.length || 1) > 1; }
  /** The hops of its main line: [{ c: the line it leaves by, firm: who runs it there, took: the minutes }] */
  stretches(v) { const l = this.stem(v); return l.slice(1).map((k, i) => ({ c: l[i].c, firm: l[i].firm, took: Math.max(0, k.arr - l[i].arr) })); }
  /** The company whose trip it is. A bus can be that of several: the one that has it for the longest time, there and back. */
  ownerOf(v) {
    if (v.owner !== undefined) return v.owner; const by = new Map(), w = this.returnOf(v), pair = [v, ...(w?.turn === v.id ? [w] : [])]; for (const o of pair) for (const { firm, took } of this.stretches(o)) if (firm) by.set(firm, (by.get(firm) || 0) + took + .1);
    const owner = [...by].sort((a, b) => b[1] - a[1])[0]?.[0] || this.companies(v.runs[0])[0] || ''; for (const o of pair) if (o === v || !v.part && !o.part) o.owner = owner; return owner;
  }
  /** The number of a train or bus: the one it has for the longest time where the company runs it whose train it is, or that it sets out with if that is for nearly as long: the Sunflower is No. 19 to Kansas City, and No. 119 beyond. The trains that bring it cars have their own: the Sunshine Special is 1, and its cars from New York come to St. Louis with 3. */
  numberOf(v) {
    if (v.number !== undefined) return v.number; if (v.part?.[3]) return v.number = v.part[3]; const x = v.runs[0], usual = this.no[x] || '', own = this.figures(x), owner = this.ownerOf(v), by = new Map();
    for (const { c, firm, took } of this.stretches(v)) if (firm === owner) { const no = this.numberAt(x, c); for (const f of no === usual ? own : new Set((no.match(/\d+/g) || []).filter(f => +f))) by.set(f, (by.get(f) || 0) + took); }
    const long = .3 * Math.max(...by.values()), [first] = by.keys(); if (first) by.set(first, by.get(first) + long); const [most] = [...by].sort((a, b) => b[1] - a[1] || own.includes(b[0]) - own.includes(a[0])); return v.number = !most || !v.part && own.includes(most[0]) ? usual : most[0];
  }
  /** The number of the train at printed line q, where the column has several: 155 in the middle of 25-155-33. At the town where one ends it is that of the next. '' where the column does not tell. */
  legNo(q) { const x = this.tripOf[q], l = this.legs.get(x), i = q - this.start[x]; if (!l) return ''; let no = ''; for (let k = 0; k < l.length; k += 3) if (i >= l[k] && i <= l[k + 1]) no = l[k + 2]; return no; }
  /** The number a run has where it calls at line c: that of the table which prints the call, unless another table of the train has its usual number there. */
  numberAt(x, c) {
    const usual = this.no[x] || '', q = c < this.start[this.printed] ? c : this.from[c - this.start[this.printed]], y = this.tripOf[q], leg = this.legNo(q), here = leg || this.no[y] || '', own = this.figures(x); if (leg && own.includes(leg)) return leg; if (!here || !usual || y === x && !leg) return usual || here;
    const is = (y, c) => { const no = c === undefined ? '' : this.legNo(c); return no ? own.includes(no) : this.figures(y).some(f => own.includes(f)); }; if (!leg && is(y)) return usual;
    const p = this.P[c], m = mod(this.T[c]); return (this.service(x)?.tables || []).some(y => { if (is(y)) for (let i = this.start[y]; i < this.start[y + 1]; i++) if (this.P[i] === p && mod(this.T[i]) === m && is(y, i)) return true; return false; }) ? usual : here;
  }
  /** What kind of train or bus it is where it calls at line c, one of KINDS or 'boat'; '' is an ordinary one. */
  kindAt(c) { return KINDS[this.F[c] >> 13] || (this.sails(this.tripOf[c]) ? 'boat' : ''); }
  /** It is a ship all the way, printed among the trains: Vancouver to Prince Rupert. */
  sails(x) { for (let c = this.start[x]; c < this.start[x + 1] - 1; c++) if (!(this.F[c] & BOAT)) return false; return this.start[x + 1] - this.start[x] > 1; }
  /** What a run is: 'train', 'bus', 'boat' or 'plane'. Ships and planes stand in the tables of trains and buses, and are neither. */
  modeOf(x) { const k = this.kindOf(x); return k === 'boat' || k === 'plane' ? k : this.isTrain(x) ? 'train' : 'bus'; }
  /** The kinds a run is on its way, each with its first and last line. */
  kindsOf(x) { const l = []; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const k = this.kindAt(c); if (l.at(-1)?.kind === k) l.at(-1).to = c; else l.push({ kind: k, from: c, to: c }); } return l; }
  /** The kind it is at most of its lines. */
  kindOf(x) { const by = new Map(); for (const { kind, from, to } of this.kindsOf(x)) by.set(kind, (by.get(kind) || 0) + to - from + 1); return [...by].sort((a, b) => b[1] - a[1])[0]?.[0] || ''; }
  /** The number it has at most of these lines. */
  numberIn(x, lines) { const by = new Map(); for (const c of lines) { const no = this.numberAt(x, c); by.set(no, (by.get(no) || 0) + 1); } return [...by].sort((a, b) => b[1] - a[1])[0]?.[0] || ''; }
  /** Where and when a trip sets out and ends: the printed lines, and the minute. As its page has it, where that is not the start or the end of what is printed as one. */
  headOf(v) {
    const x = v.runs[0], own = this.pages.get(v.id), page = own && (own[3] || this.pieces(v)[0][1] > 1), l = itself(page ? this.diagram(v).stem : v.part || this.drawings.has(v.web) || this.ferried(x) ? this.stem(v).map(q => ({ ...q, p: this.P[q.c] })) : this.stopsAt(x), (a, b) => !!(b.by || this.by(this.leaving(a), b.c))), [a, z] = [l[0], l.at(-1)].map(q => ({ ...q, p: this.P[q.c] })), at = this.hours.get(v.id) || [], own_ = at.find(h => !h[0]), its = at.find(h => h[0]); if (own_) Object.assign(a, { c: own_[1], dep: page ? a.dep : a.dep + own_[3] }); if (its) z.c = its[1];
    const raw = this.drawings.get(v.web), [i, one] = this.pieces(v)[0], [j, , end] = this.pieces(v).at(-1), sets = !raw || (one ?? 1) === 1 && raw[i][1] < 0, ends = !raw || raw[j][2] < 0 && (end ?? 1e9) >= raw[j][3].length - (raw[j][1] < 0);      // whether its line begins and ends there, too, and does not only go over to another train
    const free = (q, lane, last) => c => { let k = 0; for (let g = 0; g < lane; g++) k += raw[g][3].length; if (last) k += raw[lane][3].length - 1; return !raw || !raw.some(l => l[1] === k || l[2] === k) || this.elsewhere(q.c, c); };      // where cars of another train come in, it leaves at the second of the two times
    const from = own_ || a.p < 0 || page || !sets ? null : this.tip(a, true, a.firm, raw && free(a, i)), to = its || z.p < 0 || page ? null : ends ? this.tip(z, false, l.at(-2)?.firm, raw && free(z, j, true)) : this.handed(z, l.at(-2)?.firm); return { first: from?.c ?? a.c, last: to?.c ?? z.c, dep: mod(from?.t ?? a.dep) };
  }
  /** Whether a run begins or ends with a way by ferry or bus. */
  ferried(x) { const a = this.start[x], z = this.start[x + 1] - 1; let i = a, j = z; while (i < z && this.P[i + 1] === this.P[a]) i++; while (j > a && this.P[j - 1] === this.P[z]) j--; return i < j && !!(this.by(i, i + 1) || this.by(j - 1, j)); }
  /** The first and the last stop of a run that has no drawing, for that. */
  stopsAt(x) {
    const s = this.start[x], z = this.destination(x), firm = this.operator(x); let a = s, b = z; while (a < z && this.P[a + 1] === this.P[s]) a++; while (b > s && this.P[b - 1] === this.P[z]) b--;
    return [{ c: s, o: a, arr: this.T[s], dep: this.T[a], firm }, { c: b, o: z, arr: this.T[b], dep: this.T[z], firm }];
  }
  /**
   * Every train and bus has one address: its name, or the ends and the minute of its main line. Of several with one name the train between its terminals (`first` in join_runs.mjs), or else the longest that has a way back, has the plain address, and the others the way they go behind it, and the company where it is another one:
   * 'empire-builder' and 'empire-builder-eastbound'.
   */
  addresses() {
    if (this.slugs) return this.slugs; const m = this.slugs = new Map(), named = new Map(), put = (v, s) => { let k = 1; const own = s; while (m.has(s)) s = `${own}-${++k}`; m.set(s, v); v.slug = s; };
    for (const v of this.trips) if (v.title) named.set(v.title, [...named.get(v.title) || [], v]); const long = v => { const { first, last } = this.headOf(v); return this.miles(this.P[first], this.P[last]) ?? 0; };
    for (const [title, l] of named) { const main = l.find(v => this.firsts.has(v.id)) || l.reduce((a, b) => ((b.turn >= 0) - (a.turn >= 0) || long(b) - long(a) - 1) > 0 ? b : a); put(main, word(title)); for (const v of l) if (v !== main) put(v, `${word(title)}-${this.wayOf(v).toLowerCase() || 'other'}${this.wayOf(v) && 'bound'}${this.ownerOf(v) === this.ownerOf(main) ? '' : '-' + word(this.ownerOf(v))}`); named.set(title, [main, ...l.filter(v => v !== main)]); }
    this.namesakes = named; for (const v of this.trips) if (!v.title) { const { first, last, dep: t } = this.headOf(v); put(v, `${word(this.stopName(first))}-to-${word(this.stopName(last))}-${Math.floor(t / 60) * 100 + t % 60}${this.isTrain(v.runs[0]) ? '' : '-bus'}`); } return m;
  }
  address(v) { this.addresses(); return v.slug; }
  /** The train or bus with this address. An address from before a train was put together anew still says from where, to where and when: the train that leaves there at that minute and goes there, or nearest to it. */
  find(slug) { return this.addresses().get(slug) || this.formerly(slug); }
  formerly(slug) {
    const [, ends, time, bus] = /^(.+?)-(\d{1,4})(-bus)?(?:-\d+)?$/.exec(slug) || []; if (!ends || !ends.includes('-to-')) return null; const at = Math.floor(time / 100) * 60 + time % 100, names = new Map(this.places.map((p, i) => [word(p.label), i])); let from = -1, to = -1, best = null;
    for (let i = ends.indexOf('-to-'); i > 0; i = ends.indexOf('-to-', i + 1)) { const a = names.get(ends.slice(0, i)), b = names.get(ends.slice(i + 4)); if (a !== undefined && b !== undefined) [from, to] = [a, b]; } if (from < 0) return null; const far = this.miles(from, to) ?? Infinity;
    for (const v of this.services) if (this.isTrain(v.runs[0]) === !bus) for (const way of this.waysOf(v)) { const i = way.findIndex(q => q.p === from && mod(q.dep) === at); if (i < 0) continue; const left = Math.min(...way.slice(i).map(q => this.miles(q.p, to) ?? Infinity)); if (left < .5 * far && (!best || left < best.left - 1 || left < best.left + 1 && way.length > best.stops)) best = { v, left, stops: way.length }; } return best?.v || null;
  }
  /** The stops of each way through a train or bus, without the drawing of one that has no branches. */
  waysOf(v) { return this.forks(v) ? this.sheet(v).ways : v.runs.map(x => Array.from({ length: this.start[x + 1] - this.start[x] }, (_, i) => ({ p: this.P[this.start[x] + i], dep: this.T[this.start[x] + i] }))); }
  /** All with this name, the longest first. */
  named(title) { this.addresses(); return this.namesakes.get(title) || []; }
  /** The way a train or bus goes, as the railroads said it: 'West'. */
  wayOf(v) { if (v.way) return v.way; const { first, last } = this.headOf(v); return this.P[first] >= 0 && this.P[last] >= 0 ? this.bound(this.P[first], this.P[last]) : ''; }
  /** The tables a run was read from, and those that print it again. */
  tablesOf(x) { const own = x < this.printed ? [x] : this.partsOf(x), v = this.service(x); return v ? [...new Set([...own, ...(v.runs.length > 1 ? [] : v.tables)])] : own; }
  /** The printed tables a joined run was put together from, and the companies whose lines it gives, in order. */
  partsOf(x) { return x < this.printed ? [] : this.parts[x - this.printed]; }
  companies(x) { if (x < this.printed) return [this.operator(x)]; const m = new Map(), m0 = this.start[this.printed]; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const o = this.operator(this.tripOf[this.from[c - m0]]); m.set(o, (m.get(o) || 0) + 1); } return [...m].filter(([, k]) => k > 1 || m.size === 1).map(([o]) => o); }
  operator(x) { return this.ops[this.tables[this.tableOf[x]][1]]; }
  source(x) { const t = this.tables[this.tableOf[x]]; return { train: t[0] === 1, table: t[2], effective: t[3], page: t[4] }; }
  /** Is a station the usual one of some railroad? If not it is a stop on the way in, like Englewood. */
  terminal(k) { if (!this.usuals) { this.usuals = new Set(); this.usual.forEach((u, c) => u && this.usuals.add(this.stn[c])); } return this.usuals.has(k); }

  /** Do two lines at one city stand for different stations? A station that is only the usual one counts where the trip starts or ends. The Broadway Limited and the 20th Century Limited left New York at the same minute. */
  apart(a, b) {
    const sure = c => this.stn[c] >= 0 && (!this.usual[c] || c === this.start[this.tripOf[c]] || c === this.start[this.tripOf[c] + 1] - 1);
    return this.stn[a] !== this.stn[b] && sure(a) && sure(b);
  }
  /** Every well read stop of the trains, or of the buses, whichever x is, by place and minute: place * 1440 + minute -> lines. */
  minuteIndex(x) {
    if (!this.minuteOf) {
      this.minuteOf = [0, 1].map(() => ({ printed: new Minutes(this.places.length), joined: new Minutes(this.places.length) }));      // buses, trains
      for (let y = 0; y < this.no.length; y++) if (this.conf[y] < 2) { const m = this.minuteOf[+this.isTrain(y)][y < this.printed ? 'printed' : 'joined']; for (let c = this.start[y]; c < this.start[y + 1]; c++) if (this.P[c] >= 0 && this.places[this.P[c]].lat !== undefined && !(this.F[c] & (UNSURE | BREAK))) { const k = this.P[c] * DAY + mod(this.T[c]); (m.get(k) || m.set(k, []).get(k)).push(c); } }
    }
    return this.minuteOf[+this.isTrain(x)];
  }
  /** Town and minute of every line as one number; below zero where the town is not known. */
  minuteKeys() { if (!this.keys_) { this.keys_ = new Int32Array(this.P.length); for (let c = 0; c < this.P.length; c++) this.keys_[c] = this.P[c] < 0 ? -1 : this.P[c] * DAY + mod(this.T[c]); } return this.keys_; }
  /** Two lists of stops between a and b, one by Toledo and one by Detroit: put together in order of time they would go back and forth between the two lines. Not so when both are on one line. */
  oneWay(a, mine, other, b) {
    if (!mine.length || !other.length) return true; const long = l => [a, ...l, b].reduce((m, k, i, v) => i ? m + this.miles(this.P[v[i - 1].c], this.P[k.c]) : 0, 0), has = new Set(other.map(k => this.P[k.c]));
    return long([...mine.filter(k => !has.has(this.P[k.c])), ...other].sort((p, q) => p.t - q.t)) <= 1.25 * Math.max(long(mine), long(other)) + 8;
  }
  /** Whether a joined run comes to a town before it has left the last one: Townsend 5:24, Middletown 5:16. Two trains were put together there, and what lies between is not to be lent to a third: the Champion does not go by Middletown. */
  backward(e, z) {
    for (let d = e + 1, a = e; d <= z; d++) { const p = this.P[a], q = this.P[d]; if (q < 0 || this.places[q].lat === undefined) continue; const [x, y] = [p, q].map(o => this.places[o].state), t = this.minutes(p, this.T[a], q, this.T[d]); if (p !== q && t < -3 && (WHOLE.has(x) && WHOLE.has(y) || t < -63 || t + 60 > 15 + 3 * this.miles(p, q))) return true; a = d; }      // a line between two zones can run through a state: then it is an hour, less the time of the ride
    return false;
  }
  /** Two numbers of one company are two trains, whatever the minutes say: Nos. 1 and 15 of the Newfoundland Railway go by turns, and are in twenty towns at the same time. */
  others(x, y) { const [a, b] = [x, y].map(x => this.figures(x)); return a.length > 0 && b.length > 0 && this.isTrain(x) && this.operator(x) === this.operator(y) && !a.some(f => b.includes(f)); }
  /** Is the train that has the calls e to z another one, though it is at both ends at the same minutes? The Champion for Tampa and the Silver Meteor share Springfield 10:30 and Jacksonville 10:35, and are an hour apart at New York, Washington and Richmond. mine: the stops between that this train has itself. */
  rival(k, mine, e, z) {
    const [x, y] = [k.c, e].map(c => this.source_(c)), here = new Set(mine.map(q => this.P[q.c])), full = x => this.isTrain(x) && this.figures(x).length && !(this.tables[this.tableOf[x]][5] & 3);
    // two companies' full tables that have not one of these stops in common: No. 26 of the Texas & Pacific and the Southern Belle leave Shreveport together, are in Alexandria together, and are on both sides of the Red River in between
    if (mine.length && this.operator(x) !== this.operator(y) && full(x) && full(y) && !this.figures(x).some(f => this.figures(y).includes(f))) { const l = this.P.slice(e + 1, z).filter(p => p >= 0 && this.places[p].lat !== undefined && p !== this.P[e] && p !== this.P[z]); if (l.length && !l.some(p => here.has(p))) return true; }
    if (mine.length < 2) return false; const own = new Map(), off = new Map(); for (const q of mine) own.set(this.P[q.c], [...own.get(this.P[q.c]) || [], q.t]);
    for (let d = e + 1; d < z; d++) for (const t of own.get(this.P[d]) || []) { const g = Math.abs(this.T[d] - this.T[e] + k.t - t), p = this.P[d]; if (!(off.get(p) <= g)) off.set(p, g); } const far = [...off.values()].filter(d => d > 15 && Math.abs(d - 60) > 2).length; const same = [...off.values()].filter(d => d < 3 || Math.abs(d - 60) < 3).length;
    return far > 1 && 3 * far >= off.size || off.size > 2 && 2 * same < off.size;      // sixty minutes: the clock of the other side of a zone line. All companies print a train at the same minutes: one that is always five minutes behind is the next train, the Colonial behind the Champion
  }
  /** Does the train of line c not stop where another one does between two towns, though its own full table has a row for it? The Texas Special and No. 21 of the Missouri Pacific are both in Austin at 3:20 PM and in San Antonio at 5:35 PM, and only the latter in San Marcos. */
  blank(k, lines, mine, e, z) {
    const x = this.source_(k.c), y = this.source_(e), firm = this.operator(x), has = (x, l) => this.figures(x).some(f => l.includes(f)); if (firm === this.operator(y) || !this.isTrain(x) || !this.figures(y).length || has(x, this.figures(y))) return false;
    const full = (lines.get(this.P[k.c] * DAY + mod(k.t)) || []).map(c => this.tripOf[c]).filter(o => !(this.tables[this.tableOf[o]][5] & 3) && this.operator(o) === firm && has(o, this.figures(x))); if (!full.length) return false;
    if (!this.rows_) { this.rows_ = new Map(); for (let x = 0; x < this.printed; x++) { const k = this.tableOf[x], s = this.rows_.get(k) || this.rows_.set(k, new Set()).get(k); for (let c = this.start[x]; c < this.start[x + 1]; c++) s.add(this.P[c]); } }
    const at = new Set(mine.map(q => this.P[q.c])), between = new Set(this.P.slice(e + 1, z)); let on = 0, off = 0; for (const p of between) if (p >= 0 && full.some(o => this.rows_.get(this.tableOf[o]).has(p))) at.has(p) ? on++ : off++; return off > on;
  }
  /**
   * A train with all its stops. Where its table gives only far cities, another train that is there at exactly the same minutes at two of them is the train
   * it runs with, and lends the stops between. calls: [{ c, t }] in order. Returns the same with those stops added ({ from: trip }), i being the place in line.
   */
  filled(calls) {
    const index = this.minuteIndex(this.tripOf[calls[0].c]), out = [], known = k => this.P[k.c] >= 0 && this.places[this.P[k.c]].lat !== undefined, K = this.minuteKeys(), mine = new Map();      // where this train is at each minute
    calls.forEach((k, b) => { if (!known(k)) return; const v = this.P[k.c] * DAY + mod(k.t); (mine.get(v) || mine.set(v, []).get(v)).push(b); });
    const met = this.lenders?.(calls);      // what the printed tables lend is the same in every round of the join
    for (let a = 0; a < calls.length; a++) {
      const k = calls[a]; out.push({ ...k, i: k.i ?? k.c }); if (!known(k) || this.P[calls[a + 1]?.c] === this.P[k.c]) continue;
      let best = met?.[a] ?? null; const at = this.P[k.c] * DAY + mod(k.t); for (const m of met?.[a] === undefined ? [index.printed, index.joined] : [index.joined]) { for (const e of m.get(at) || []) {
        const y = this.tripOf[e]; if (this.figures(y).length > 1 || y === this.tripOf[k.c] || this.apart(e, k.c) || this.others(y, this.tripOf[k.c])) continue;
        let end = null, n = 0, hit = null, b0 = calls.length; for (let d = e + 1, z = this.start[y + 1]; d < z; d++) { if (this.F[d] & BREAK) break; const l = mine.get(K[d]); if (l) for (const b of l) if (b > a && !hit?.has(b)) { (hit ??= new Map()).set(b, d); if (b < b0) b0 = b; } } if (!hit) continue;
        for (let b = b0; b < calls.length; b++) { const d = hit.get(b); if (d !== undefined && !this.apart(d, calls[b].c) && Math.abs(this.T[d] - this.T[e] - calls[b].t + k.t) <= 60) end = [b, d]; else if (end && known(calls[b])) break; }
        if (!end) continue;
        const own = calls.slice(a + 1, end[0]).filter(known); if (this.rival(k, own, e, end[1]) || this.blank(k, index.printed, calls.slice(a, end[0] + 1), e, end[1])) continue;
        if (own.length && !this.oneWay(k, own, Array.from({ length: end[1] - e - 1 }, (_, i) => ({ c: e + 1 + i, t: this.T[e + 1 + i] - this.T[e] + k.t })).filter(known), calls[end[0]])) continue;
        if (y >= this.printed && this.backward(e, end[1])) continue;
        // a train that goes out of the way first (Philadelphia, Trenton, Camden, Baltimore) only happens to pass both towns at these minutes
        const pa = this.P[k.c], pb = this.P[end[1]], far = this.miles(pa, pb); let astray = false; for (let d = e + 1; d < end[1] && !astray; d++) if (K[d] >= 0 && this.places[this.P[d]].lat !== undefined) { const m1 = this.miles(pa, this.P[d]), m2 = this.miles(this.P[d], pb); astray = m1 + m2 > 1.35 * far + 15 && Math.max(m1, m2) > far + 10; } if (astray) continue;
        for (let d = e + 1; d < end[1]; d++) if (this.P[d] >= 0 && this.P[d] !== this.P[d - 1]) n++;
        const gain = n - new Set(own.map(q => this.P[q.c])).size; if (gain > 0 && (!best || gain > best.gain)) best = { y, e, end, gain };
      } if (met && m === index.printed) met[a] = best; }
      if (!best) continue;
      const { y, e, end } = best, stay = calls.slice(a + 1, end[0]), base = k.t - this.T[e]; let i = k.c;      // its own stops stay unless the other table has them
      const more = []; for (let d = e + 1; d < end[1]; d++) if (!(this.P[d] === this.P[k.c] && this.T[d] === this.T[e]) && !(this.P[d] === this.P[end[1]] )) more.push({ c: d, t: this.T[d] + base, from: y });
      // the other table may begin, or go on, between two cities of this one. Minneapolis 6:30 and St. Paul 7:15 alone do not make the Soo-Dominion the Empire Builder
      const fits = (p, q, t0, t1) => t1 >= t0 && this.miles(this.P[p], this.P[q]) <= 20 + 1.2 * (t1 - t0), before = out.findLast((q, z) => z < out.length - 1 && known(q) && this.P[q.c] !== this.P[k.c]), at0 = this.start[y];
      if (before && out.at(-2) === before && before.with === undefined && known({ c: at0 }) && (this.miles(this.P[k.c], this.P[end[1]]) >= 40 || this.figures(y).some(f => this.figures(this.tripOf[k.c]).includes(f)))) {
        const lead = []; for (let d = at0; d < e; d++) if (known({ c: d }) && this.P[d] !== this.P[k.c]) lead.push({ c: d, t: this.T[d] + base, from: y });
        const from = lead.findIndex(q => q.t > before.t && this.P[q.c] !== this.P[before.c]), use = from < 0 ? [] : lead.slice(from);
        const there = lead.filter(q => this.P[q.c] === this.P[before.c]); if (use.length && (!there.length || there.some(q => Math.abs(q.t - before.t) <= 10)) && !there.some(q => Math.abs(q.t - before.t) > 20) && fits(before.c, use[0].c, before.t, use[0].t) && use.every((q, z) => !z || q.t >= use[z - 1].t)) { const me = out.pop(); use.forEach((q, z) => out.push({ ...q, i: before.i + (z + 1) / 1000 })); out.push(me); before.with = y; }
      }
      // in the order of that table, for at North Platte the clocks go back: it gets there at 3:25 and leaves at 2:35
      const places = new Set(more.map(q => this.P[q.c])), all = [...more]; for (const q of stay) if (!places.has(this.P[q.c])) { const z = all.findIndex(o => o.t > q.t); all.splice(z < 0 ? all.length : z, 0, q); } if (!out.some(q => q.with === y)) out.at(-1).with = y;
      for (const [z, q] of all.entries()) out.push({ ...q, i: q.from === undefined ? q.c : stay.filter(o => this.P[o.c] === this.P[q.c]).sort((a, b) => Math.abs(a.t - q.t) - Math.abs(b.t - q.t))[0]?.c ?? (stay.filter(o => o.t <= q.t).at(-1)?.c ?? k.c) + (z + 1) / 1000 });      // a stop that it has itself keeps its place in line
      a = end[0] - 1; if (end[0] === calls.length - 1) out.last = y;
    }
    if (out.some((k, i) => i && (k.from ?? out[i - 1].from) !== undefined && k.t < out[i - 1].t - 62)) return calls.map(k => ({ ...k, i: k.i ?? k.c }));      // does not fit together
    return out;
  }
  /** What is said of a train that the guide does not print, and that is a guess; '' for all others. */
  guess(x) { return this.F[this.start[x]] & MADE ? this.made.get(this.tableOf[x]) || '' : ''; }
  /** What is said of one that the guide gives only in a sentence below a table, or without the times of some stops, so that part of its times are an estimate; '' for all others. */
  worded(x) {
    const a = this.start[x], z = this.start[x + 1] - 1; if (this.F[a] & MADE) return ''; let some = -1, firm = false; for (let c = a + 1; c <= z; c++) if (this.F[c] & MADE) some = c; else firm ||= c < z; if (some < 0) return '';
    const stops = firm && this.made.get(this.tableOf[this.source_(some)]); if (stops) return stops;      // its table leaves out some towns, and says so: tools/stops_at.txt
    const kind = this.modeOf(x); return `The guide gives this ${kind} only in a sentence below the table, ${this.F[z] & MADE ? 'with the hour at which it leaves. The later times are our estimate' : 'with the first and the last time. The times between are our estimate'}, in proportion to the others of the table.`;
  }
  /** What is said of one that its table prints by another clock than the one most places of a state went by in 1948 (tools/clocks.py), so that its times there stand an hour earlier or later here; '' for all others. */
  shiftedBy(x) {
    const by = new Map(), kind = this.modeOf(x);
    for (const r of this.tablesOf(x)) { const at = new Set(); for (let c = this.start[r]; c < this.start[r + 1]; c++) if (this.P[c] >= 0) at.add(this.places[this.P[c]].state); for (const [state, off, day] of this.shifted.get(this.tableOf[r]) || []) if (at.has(state)) { const k = (day ? 'day ' : off > 0 && zone[state] < home[state] ? 'standard ' : 'zone ') + off; (by.get(k) || by.set(k, new Set()).get(k)).add(stateName[state]); } }
    return [...by].map(([k, l]) => { const [how, off] = k.split(' '), names = [...l].sort(), where = names.length > 1 ? names.slice(0, -1).join(', ') + ' and ' + names.at(-1) : names[0];
      return `The guide prints this ${kind} by ${{ day: 'daylight', standard: 'standard' }[how] || 'the next zone\u2019s'} time in ${where}. Most places there are printed by ${{ day: 'standard', standard: 'daylight' }[how] || 'their own'} time, so its times there are ${Math.abs(off) > 60 ? 'two hours' : 'an hour'} ${off < 0 ? 'earlier' : 'later'} here.`; }).join(' ');
  }
  /** What is said of one for which the guide has a time that is a misprint beyond doubt (tools/misprints.txt), so that another stands here; '' for all others. */
  misprint(x) {
    const out = new Set(); for (const r of this.wrong.length ? this.tablesOf(x) : []) for (const [t, no, town, at, says] of this.wrong) if (t === this.tableOf[r] && (!no || String(this.no[r]).split('@')[0] === no)) {
      let here = !town; for (let c = this.start[r]; c < this.start[r + 1] && !here; c++) here = this.stopName(c).startsWith(town) && (no ? [0, 60, DAY - 60] : [0]).includes(mod(this.T[c] - at));      // an hour off where the state went by another clock; a train without a number is known by its minute alone
      if (here) out.add(says);
    }
    return [...out].join(' ');
  }
  /** 'Broadway Limited', or '' */
  title(x) { return this.titles[this.titleOf[x]] || ''; }
  /**
   * What the printed column has between two stops of a drawing that is on no map: Honey Creek, the junction of two roads, a post house. The buses stopped there, and the runs and drawings are made of towns with a place only, so it is looked up where it is
   * printed. -> [{ c, t }], in the minutes of the drawing
   */
  unplaced(a, b) {
    const m0 = this.start[this.printed], read = c => c < m0 ? c : this.from[c - m0], out = new Map(), wait = mod(b.arr - a.dep); if (a.p < 0 && b.p < 0) return [];
    for (const [q, r, d] of [[a, b, 1], [b, a, -1]]) {
      const i = read(q.c), x = this.tripOf[i], l = []; let c = i; while (c >= this.start[x] && c < this.start[x + 1] && this.P[c] === q.p) c += d; for (; c >= this.start[x] && c < this.start[x + 1] && this.P[c] < 0; c += d) l.push(c);
      if (!l.length || c < this.start[x] || c >= this.start[x + 1] || this.P[c] !== r.p) continue; const late = d > 0 ? a.dep - this.T[i] : b.arr - this.T[i];
      for (const c of l) { const t = a.dep + mod(this.T[c] + late - a.dep); if (t - a.dep <= wait) out.set(this.stopName(c) + t, { c, t }); }
      if (out.size) break;      // the one column has them all
    }
    return [...out.values()].sort((a, b) => a.t - b.t);
  }
  stopName(c) { const p = this.P[c]; return p >= 0 ? this.places[p].label : this.names[-1 - p]; }
  dayName(x) { return this.dayList[this.days[x]][0]; }
  runs(x, dow) { return (this.dayList[this.days[x]][1] >> (((dow % 7) + 7) % 7) & 1) === 1; }
  minutes(a, ta, b, tb) { return tb - ta + 60 * ((zone[this.places[b].state] ?? 1) - (zone[this.places[a].state] ?? 1)); }

  /**
   * Departures with every train or bus once. One that leaves from two stations of the same town stands at the first of them, and `again` has its other calls.
   */
  once(rows) {
    const by = new Map(), out = [];
    for (const r of [...rows].sort((a, b) => this.T[a.call] - this.T[b.call])) {
      const g = (by.get(r.trip) || []).find(g => (!this.barred(g.call) || this.barred(r.call)) && r.runs.every(o => g.runs.some(q => q.trip === o.trip && this.T[o.call] > this.T[q.call] && this.T[o.call] - this.T[q.call] <= 120)));
      if (g) { g.again.push(r.call); continue; }
      r.again = []; out.push(r); for (const o of r.runs) (by.get(o.trip) || by.set(o.trip, []).get(o.trip)).push(r);
    }
    return out;
  }
  /**
   * Departures from a place, one row per train or bus: every run of a service that leaves here at that minute. dow: 0-6 or null for any day.
   * Two services that leave as one (the same name or number, one platform, one way) share a row.
   */
  departures(p, { mode = '', dow = null } = {}) {
    const rows = [], by = new Map(), town = c => this.P[c];
    for (const c of this.calls.subarray(this.at[p], this.at[p + 1])) {
      const x = this.tripOf[c], t = this.T[c], min = mod(t); if (mode && mode !== this.modeOf(x) || dow !== null && !this.runs(x, dow - Math.floor(t / DAY))) continue;
      const k = this.serviceOf[x] + ':' + min, r = by.get(k); if (r) r.runs.push({ trip: x, call: c }); else { by.set(k, { min, runs: [{ trip: x, call: c }] }); rows.push(by.get(k)); }
    }
    const size = o => this.start[o.trip + 1] - this.start[o.trip], rank = o => this.service(o.trip)?.runs.indexOf(o.trip) ?? 0, groups = new Map(); for (const r of rows) { r.runs.sort((a, b) => rank(a) - rank(b)); r.later = new Set(r.runs.flatMap(o => [...this.later(o.call)])); Object.assign(r, r.runs[0]); r.x = r.trip; }
    // one table has when a train comes, another when it goes on: it leaves at the later minute
    const gone = new Set(); for (const r of rows) if (this.isTrain(r.trip)) for (const o of rows) if (o !== r && !gone.has(o) && this.serviceOf[o.trip] === this.serviceOf[r.trip] && mod(o.min - r.min) <= 45 && o.min !== r.min && [...r.later].some(k => o.later.has(k))) { o.runs.push(...r.runs); for (const k of r.later) o.later.add(k); gone.add(r); break; }
    const out = []; for (const r of rows.filter(r => !gone.has(r)).sort((a, b) => (this.conf[a.trip] === 2) - (this.conf[b.trip] === 2) || b.runs.length - a.runs.length || size(b) - size(a))) {
      const k = r.min + (this.isTrain(r.trip) ? 't' : 'b'), g = groups.get(k) || groups.set(k, []).get(k), twin = g.find(o => this.same(o, r.trip, r.later, p) || this.coupled(o.trip, r.trip, o.call, r.call));
      if (twin) { twin.runs.push(...r.runs); if (this.isTrain(r.trip)) for (const v of r.later) twin.later.add(v); } else { g.push(r); out.push(r); }
    }
    for (const r of out) {
      // each end once, and none that another run only passes
      const add = (l, c, on) => { const q = town(c); if (l.some(e => e === c || q >= 0 && town(e) === q) || q >= 0 && r.runs.some(o => on(o, q))) return; l.push(c); }, inside = (o, a, b, q) => { for (let i = a; i < b; i++) if (town(i) === q) return true; return false; };
      r.ends = []; r.starts = []; r.days = this.together(r.runs.map(o => o.trip)); r.also = r.runs.slice(1);
      for (const o of r.runs) {
        const e = this.destination(o.trip), s = this.start[o.trip]; if (o === r.runs[0] || town(e) >= 0) add(r.ends, e, (z, q) => z !== o && town(this.destination(z.trip)) !== q && inside(z, z.call + 1, this.destination(z.trip), q));
        if (o === r.runs[0] || town(s) >= 0) add(r.starts, s, (z, q) => z !== o && town(this.start[z.trip]) !== q && inside(z, this.start[z.trip] + 1, z.call, q));
      }
      if (!r.ends.length) r.ends.push(this.destination(r.trip)); if (!r.starts.length) r.starts.push(this.start[r.trip]);
      if (r.starts.length > 1 && r.starts.some(c => town(c) !== p)) r.starts = r.starts.filter(c => town(c) !== p);      // it is under way already
      // the run that opens is the one with the first of these ends
      // a bus cannot be split: the row is the one that goes farthest, and the others leave with it
      if (!this.isTrain(r.trip) && r.runs.length > 1) {
        const from = c => r.starts.some(e => e === c || town(e) >= 0 && town(e) === town(c)), far = o => this.miles(p, town(this.destination(o.trip))) ?? 0, o = r.runs.filter(o => from(this.start[o.trip])).reduce((a, b) => !a || far(b) > far(a) ? b : a, null) || r.runs[0];
        r.trip = o.trip; r.call = o.call; r.also = r.runs.filter(v => v !== o); r.ends = [this.destination(o.trip)]; r.starts = [this.start[o.trip]]; continue;
      }
      const o = r.runs.find(o => this.destination(o.trip) === r.ends[0] && r.starts.includes(this.start[o.trip])) || r.runs.find(o => r.starts.includes(this.start[o.trip]) && r.ends.some(e => e === this.destination(o.trip))) || r.runs.find(o => r.starts.includes(this.start[o.trip])) || r.runs.find(o => this.destination(o.trip) === r.ends[0]) || r.runs[0]; { const e = this.destination(o.trip), i = r.ends.findIndex(v => v === e || town(v) >= 0 && town(v) === town(e)); if (i >= 0) r.ends.splice(i, 1); r.ends.unshift(e); } r.trip = o.trip; r.call = o.call; r.also = r.runs.filter(v => v !== o); const s = this.start[r.trip]; r.starts = [...new Set([...(town(s) === p && r.starts.some(c => town(c) !== p) ? [] : [s]), ...r.starts])].filter((c, i, l) => l.findIndex(v => town(v) >= 0 ? town(v) === town(c) : v === c) === i);
    }
    // a train ends where its cars do, by the drawing of its page: all places that cars going through this town end at, its own end first
    const last = []; for (const r of out) {
      if (!this.isTrain(r.trip)) { last.push(r); continue; } const ends = [], starts = [], add = (l, e) => { const k = l.findIndex(o => o.c === e.c || town(e.c) >= 0 && town(o.c) === town(e.c)); if (k < 0) l.push(e); else if (!e.by) l[k].by = ''; };
      let over = 0; for (const o of r.runs) { const f = [this.tripOn(o.trip, o.call), this.service(o.trip)].filter(Boolean).map(v => this.finals(v, p, mod(this.T[o.call]))).find(Boolean); if (!f) continue; if (f.over) over++; f.starts.forEach(e => add(starts, e)); f.ends.forEach(e => add(ends, e)); }
      if (over && !ends.length) continue;      // here it ends itself, and only the ferry goes on: that is no train from here
      last.push(r); if (!ends.length) continue; const by = ends.filter(e => e.by); if (by.length && by.length < ends.length) ends.sort((a, b) => !!a.by - !!b.by || 0);
      r.ends = ends.map(e => e.c); r.by = ends.map(e => e.by); r.way = ends[0].way; if (starts.length) { const l = starts.map(e => e.c); r.starts = l.length > 1 ? l.filter(c => town(c) !== p) : l; } const o = r.runs.find(o => town(this.destination(o.trip)) === town(ends[0].c)); if (o && o.trip !== r.trip) { r.trip = o.trip; r.call = o.call; r.also = r.runs.filter(v => v !== o); }
    }
    if (mode !== 'bus') last.push(...this.fed(p, dow)); return last.sort((a, b) => a.min - b.min || a.trip - b.trip);
  }
  /** The trains that a bus from this town goes to: each as a row of its own, by the minute of the bus. feed: { trip, call: the train where it is met, bus: the run of the bus } */
  fed(p, dow = null) {
    const out = []; for (const c of this.calls.subarray(this.at[p], this.at[p + 1])) {
      const x = this.tripOf[c], v = this.isTrain(x) ? null : this.service(x), l = v && this.isRun[x] && this.met.get(v.id); if (!l || dow !== null && !this.runs(x, dow - Math.floor(this.T[c] / DAY))) continue; const min = mod(this.T[c]);
      for (const [id, q, leaves] of l) {
        const t = this.all[id]; let e = -1; for (let i = c + 1; i < this.start[x + 1]; i++) if (this.P[i] === q) e = i; if (leaves || !t || q === p || e < 0) continue; const k = this.mine(t).flatMap(l => l.nodes).find(k => k.p === q); if (!k) continue;
        const f = this.finals(t, q, mod(k.dep)); if (!f?.ends.length || f.ends.every(e => this.P[e.c] === p) || out.some(r => r.min === min && r.feed.v === t)) continue; let run = this.tripOf[k.c], call = k.c; if (!t.runs.includes(run)) { let off = Infinity; for (const y of t.runs) for (let i = this.start[y]; i < this.start[y + 1]; i++) { const d = Math.abs(mod(this.T[i] - k.dep + DAY / 2) - DAY / 2); if (this.P[i] === q && d < off) { off = d; run = y; call = i; } } if (off === Infinity) continue; }      // the stop of its own run, not of the table it was read from
        out.push({ min, trip: run, call, runs: [{ trip: run, call }], also: [], again: [], later: new Set(), x: run, days: this.together([x]), starts: [c], ends: f.ends.map(e => e.c), by: f.ends.map(() => 'bus'), way: f.ends[0].way, feed: { v: t, bus: x, from: c, to: e } });
      }
    }
    return out;
  }
  /**
   * Where the cars of train v end that go through town p at that minute, and where they began: { ends: [{ c: the line, by: 'ferry' or 'bus' where the first way from here is one, or the last to there }], starts: [{ c }], over: whether only a ferry or bus goes on }.
   * Buses that only meet it count nowhere, and cars that come to it farther on do not go from here. Where the train goes on under another number, its end is where that one ends.
   */
  finals(v, p, min) {
    const g = this.reach(v, p, min); if (!g) return null; const { here, mine, lanes, before, after, ok } = g;
    const tips = back => {
      const m = back ? before : after, far = back ? 'from' : 'to', near = back ? 'to' : 'from', l = [...m.keys()].filter(ok(back));
      const goes = q => l.some(o => o[near] === q && o.nodes.length && !mine.has(o) && (w => w && this.onward(v, w, q, o, back))(back ? o.whose?.at(-1) : o.whose?.[1]));      // the same train under its next number
      return l.filter(o => o.nodes.length && !o[far]).sort((a, b) => mine.has(b) - mine.has(a)).map(o => o.nodes.at(back ? 0 : -1)).filter(q => q.p !== p && !goes(q));
    };
    const rest = [...after].flatMap(([l, i]) => [...l.nodes.slice(i + 1), ...(l.from && after.has(l.from.lane) && !i ? [l.nodes[0]] : [])]).filter(q => q && q.p !== p), over = rest.length > 0 && rest.every(q => q.by), next = here.lane.nodes.slice(here.lane.nodes.indexOf(here) + 1).find(q => q.p !== p)?.by || '';
    const by = q => { const l = q.lane.nodes; let i = l.indexOf(q); while (i > 0 && l[i - 1].p === q.p && !l[i].by) i--; return l[i].by || ''; };
    const way = q => { const out = []; for (let l = q.lane, i = l.nodes.indexOf(q); ;) { const a = after.get(l) ?? 0; out.unshift(...l.nodes.slice(a, i + 1).map(q => q.p)); if (l === here.lane || a || !l.from) return out.slice(1, -1); i = l.from.lane.nodes.indexOf(l.from); l = l.from.lane; } };
    const once = l => { const m = new Map(); for (const o of l) { const k = this.P[o.c] >= 0 ? this.P[o.c] : 'c' + o.c, had = m.get(k); if (!had) m.set(k, o); else if (!o.by) had.by = ''; } return [...m.values()]; };
    return { over, ends: over ? [] : once(tips(false).map(q => ({ c: q.c, by: next || by(q), way: () => way(q) }))), starts: once(tips(true).map(q => ({ c: q.c }))) };
  }
  /**
   * What of the drawing of train v its cars can come from and go on to that are in town p at that minute: { here: the stop, mine: its own lanes, lanes: all but the buses that only meet it, before: Map of lane -> up to which of its stops, after: Map of lane ->
   * from which of its stops on, ok(back): whether the cars of a lane are in the train at that town }; null where it does not call there.
   */
  reach(v, p, min) {
    const web = this.diagram(v), here_ = q => q.p === p && [q.arr, q.dep].some(t => Math.abs(mod(t - min + DAY / 2) - DAY / 2) < 6), own = this.mine(v), lines = own.map(l => l.nodes), line = lines.find(l => l.some((q, i) => here_(q) && i < l.length - 1)) || lines.find(l => l.some(here_)) || web.lanes.filter(l => !l.coach).map(l => l.nodes).find(l => l.some(here_)); if (!line) return null;
    const here = line.filter(here_).at(-1), lanes = web.lanes.filter(l => !l.coach), mine = new Set([...own.map(l => l.lane), ...web.stem.map(q => q.lane)]);
    // the lanes that can be reached from here, each from which of its stops on; or back from here, each up to which
    const walk = back => {
      const seen = new Map(), go = (lane, i) => {
        const had = seen.get(lane); if (had !== undefined && (back ? had >= i : had <= i)) return; seen.set(lane, i); const part = back ? lane.nodes.slice(0, i + 1) : lane.nodes.slice(i), on = back ? lane.from : lane.to; if (on) go(on.lane, on.lane.nodes.indexOf(on));
        for (const o of lanes) if (o !== lane && part.includes(back ? o.to : o.from)) { if (o.nodes.length) go(o, back ? o.nodes.length - 1 : 0); else { const q = back ? o.from : o.to; if (q) go(q.lane, q.lane.nodes.indexOf(q)); } }
      }; go(here.lane, here.lane.nodes.indexOf(here)); return seen;
    }, before = walk(true), after = walk(false), towns = (m, back) => new Set([...m].flatMap(([l, i]) => back ? l.nodes.slice(0, i + 1) : l.nodes.slice(i)).map(q => q.p)), up = towns(before, true), down = towns(after, false);
    return { here, mine, lanes, before, after, ok: back => l => mine.has(l) || !l.go || l.go.some(([a, z]) => back ? down.has(z) : up.has(a)) };
  }
  /**
   * The drawing of train v for the board of town p, where it is at that minute: only the ways that lead through that town, those of other trains that its cars go on in or come from as well. What never comes to the town is left out: of the Clevelander at Pittsburgh the cars
   * from Lancaster to Columbia. -> { web, part: { on: the stops from the town on, start: the stop there } }, or null where it does not call there. The stops before the town are in the web, but not in the part.
   */
  passing(v, p, min) {
    const g = this.reach(v, p, min); if (!g) return null; const { here, before, after, ok } = g, whole = this.diagram(v), copy = new Map(), now = new Set(), range = new Map(), web = { of: v, lanes: [], board: true };
    for (const l of [here.lane, ...g.lanes.filter(l => l !== here.lane)]) { const back = before.has(l) && ok(true)(l), on = after.has(l) && ok(false)(l); if (back || on) range.set(l, [back ? 0 : after.get(l), on ? l.nodes.length - 1 : before.get(l), on ? after.get(l) : Infinity]); }
    const held = q => q && range.has(q.lane) && (([a, z], i) => i >= a && i <= z)(range.get(q.lane), q.lane.nodes.indexOf(q)) ? q : null;
    for (const [l, [a, z, first]] of range) {
      const lane = { ...l, from: a ? null : held(l.from), to: z < l.nodes.length - 1 ? null : held(l.to) }, cut = a + (l.from && !lane.from ? 1 : 0), size = !!lane.from + z - a + 1 + !!lane.to; if (size < 2) continue;      // cut: so many of its stops are left out before it
      lane.nodes = l.nodes.slice(a, z + 1).map(q => { const k = { ...q, lane }; copy.set(q, k); return k; }); l.nodes.forEach((q, i) => { if (i >= first) now.add(q); }); if (a) { const o = l.nodes.slice(0, a + 1).findLast(q => q.op); if (o) Object.assign(lane.nodes[0], { op: o.op, no: o.no }); }
      lane.whose = (l.whose || []).slice(cut, cut + size); if (cut && lane.whose.length) lane.whose[0] = null; lane.others = (l.others || []).map(o => ({ ...o, a: Math.max(1, o.a - cut), z: Math.min(size - 1, o.z - cut) })).filter(o => o.z >= o.a); web.lanes.push(lane);
    }
    for (const l of web.lanes) for (const k of ['from', 'to']) l[k] = copy.get(l[k]) || null; web.nodes = web.lanes.flatMap(l => l.nodes);
    const stem = whole.stem.filter(q => copy.has(q)).map(q => copy.get(q)); web.stem = stem.includes(copy.get(here)) ? stem : web.lanes[0].nodes; this.waysIn(web); return { web, part: { on: new Set([...now].map(q => copy.get(q))), start: copy.get(here) } };
  }
  /** Is w, whose lane begins where v ends, v itself under another number? The Empire Builder of the Burlington goes on as that of the Great Northern. */
  onward(v, w, q, lane, back) { return v.title ? v.title === w.title : !w.title && this.ownerOf(v) === this.ownerOf(w) && (this.numberOf(v) === this.numberOf(w)); }
  /** The ways of a train that lead over a town where it calls at that minute: [{ from: the first stop, to: the last one, i: which way }]. Through cars and connections beyond the train itself are left out. */
  through(v, p, min = null) {
    const web = this.diagram(v), lanes = over(web), near = q => min === null || [q.arr, q.dep].some(t => Math.abs(mod(t - min + DAY / 2) - DAY / 2) < 6), find = near => web.ways.flatMap((way, i) => { if (lanes[i].beyond) return []; const z = way.findIndex(q => q.p === p && near(q)); return z < 0 || z === way.length - 1 ? [] : [{ from: way[0], to: way.at(-1), i }]; });
    const l = find(near); return l.length || min === null ? l : [];
  }
  /** Jacksonville 12:55, Miami 1:20: nobody rides that. The hop is marked, in printed tables and in joined runs, and no journey is offered over it. An hour is allowed where the clocks may differ: not between two states that lie whole in one zone, but within one that does not, as from Grand Island 5:10 to North Platte 6:02. */
  breaks() {
    const known = i => this.P[i] >= 0 && this.places[this.P[i]].lat !== undefined && !(this.F[i] & UNSURE);
    for (let x = 0; x < this.no.length; x++) for (let p = -1, i = this.start[x]; i < this.start[x + 1]; i++) if (known(i)) {
      if (p >= 0 && this.P[p] !== this.P[i]) { const a = this.P[p], b = this.P[i], m = this.miles(a, b); if (m > 40 && m > topSpeed(this.isTrain(x), m) * (Math.max(0, this.minutes(a, this.T[p], b, this.T[i])) + (sameClock(this.places[a].state, this.places[b].state, m) ? 8 : 62)) / 60) this.F[i] |= BREAK; }
      p = i;
    }
  }
  /** Two trains at the platform at the same minute that are one: the same name, or a number in common on one railroad, and the same way out. */
  coupled(a, b, ca, cb) {
    if (this.isTrain(a) !== this.isTrain(b)) return false;
    const n = x => this.figures(x), t = this.title(a);
    const way = c => { const p = this.places[this.P[c]], e = this.start[this.tripOf[c] + 1]; for (let i = e - 1; i > c; i--) { const q = this.places[this.P[i]]; if (this.miles(this.P[c], this.P[i]) > 1) return [q.lat - p.lat, (q.lon - p.lon) * .78]; } return null; };
    const u = way(ca), v = way(cb), lean = u && v ? (u[0] * v[0] + u[1] * v[1]) / (Math.hypot(...u) * Math.hypot(...v)) : 1, one = this.operator(a) === this.operator(b);
    if (t && t === this.title(b) || one && n(a).some(v => n(b).includes(v))) return lean > 0;
    // other numbers: one railroad, one platform, one minute and one way is one train that parts later, unless it is timed differently at the next stop both make
    if (lean < .5 || this.isTrain(a) && this.stn[ca] >= 0 && this.stn[cb] >= 0 && this.stn[ca] !== this.stn[cb] || !(this.dayList[this.days[a]][1] & this.dayList[this.days[b]][1])) return false;
    const first = new Map(); for (let i = cb + 1; i < this.start[b + 1]; i++) if (this.P[i] >= 0 && this.P[i] !== this.P[cb] && !first.has(this.P[i])) first.set(this.P[i], this.T[i] - this.T[cb]);
    for (let i = ca + 1; i < this.start[a + 1]; i++) if (first.has(this.P[i])) return Math.abs(this.T[i] - this.T[ca] - first.get(this.P[i])) <= (one ? 5 : 2);
    return one;
  }
  /** The days on which at least one of these trips runs, as printed where one label says it. */
  together(trips) {
    const given = trips.filter(x => this.days[x] && this.dayName(x) !== 'Not given'), mask = given.reduce((m, x) => m | this.dayList[this.days[x]][1], 0);
    if (!given.length) return this.dayName(trips[0]); if (given.every(x => this.days[x] === this.days[given[0]])) return this.dayName(given[0]);
    return mask === 127 ? 'Daily' : this.dayList.find(d => d[1] === mask)?.[0] || this.dayName(given[0]);
  }
  later(c) { const s = new Set(), e = this.start[this.tripOf[c] + 1]; for (let i = c + 1; i < e; i++) if (this.P[i] >= 0) s.add(this.P[i] * DAY + ((this.T[i] % DAY) + DAY) % DAY); return s; }
  same(o, x, later, p) {
    let k = 0; for (const a of later) if (o.later.has(a)) k++;
    const da = this.days[o.x], db = this.days[x]; if (da && db && this.dayList[da][1] !== this.dayList[db][1]) return false;
    const n = s => (String(s || '').match(/\d+/g) || []), num = n(this.no[o.x]).some(a => n(this.no[x]).includes(a));
    if (this.isTrain(x) === this.isTrain(o.x) && (k >= (this.isTrain(x) || this.operator(x) === this.operator(o.x) ? 1 : 2)) && (k >= 2 || k && [...later].some(a => o.later.has(a) && this.miles(Math.floor(a / DAY), p) > 5))) return true;      // two towns at the same minutes, this one and another: one train, wherever its cars go on to
    if (k < .8 * Math.min(o.later.size, later.size)) return false;      // they part company: two trains, not one
    return k >= 2 || (k >= 1 && (num || later.size === 1 || this.operator(o.x) === this.operator(x)));
  }
  destination(x) {
    const end = this.start[x + 1] - 1;      // a bare "Bus Depot" says nothing: name the town before it
    for (let i = end, s = this.start[x]; i > s; i--) if (this.P[i] >= 0 || !/\b(sta(tion)?|term(inal)?|depot|house|dpt|st|street|ave(nue)?|ferry|f'ry)\b\W*$/i.test(this.names[-1 - this.P[i]])) return i;
    return end;
  }

  miles(a, b) {
    const la = this.lats, p = la[a], q = la[b]; if (!(p > -999 && q > -999)) return null;      // not a place, or one without a position
    const x = (this.lons[b] - this.lons[a]) * RAD * (this.cos_[a] * this.cos_[b] - this.sin_[a] * this.sin_[b]), y = (q - p) * RAD; return 3959 * Math.sqrt(x * x + y * y);
  }
  /** Farther apart than that many miles by their latitudes alone: quicker to see than the miles. */
  beyond(a, b, most) { return Math.abs(this.lats[a] - this.lats[b]) * 69.0975 > most + .1; }
  heading(a, b) {
    const p = this.places[a], q = this.places[b]; if (!(this.miles(a, b) > 1)) return '';
    const w = Math.atan2((q.lon - p.lon) * Math.cos(p.lat * Math.PI / 180), q.lat - p.lat) * 180 / Math.PI;
    return COMPASS[Math.round(((w + 360) % 360) / 45) % 8];
  }
  /** The same as the railroads said it: north, south, east or west, whichever the line runs most. */
  bound(a, b) {
    const p = this.places[a], q = this.places[b]; if (!(this.miles(a, b) > 1)) return ''; const x = (q.lon - p.lon) * Math.cos((p.lat + q.lat) / 2 * RAD), y = q.lat - p.lat;
    return Math.abs(x) >= Math.abs(y) ? x > 0 ? 'East' : 'West' : y > 0 ? 'North' : 'South';
  }
  /** Compass direction of the trip after line c. When the last stop is not on the map, use the farthest one that is, or turn round the way it came. */
  bearing(c) {
    const x = this.tripOf[c], here = this.P[c], s = this.start[x], e = this.start[x + 1];
    for (let i = e - 1; i > c; i--) if (this.P[i] >= 0) { const h = this.heading(here, this.P[i]); if (h) return h; }
    for (let i = s; i < c; i++) if (this.P[i] >= 0) { const h = this.heading(this.P[i], here); if (h) return h; }
    const on = []; for (let i = s; i < e; i++) if (this.P[i] >= 0 && this.places[this.P[i]].lat !== undefined) on.push(this.P[i]);      // this stop is not on the map: the way the whole trip goes
    return on.length > 1 ? this.heading(on[0], on.at(-1)) : '';
  }
  /** The biggest cities passed between two lines of a trip, in travel order. fixed: places that must be named. */
  pick(ids, ends, max, fixed = []) {
    const total = this.miles(ends[0], ends[1]) || 0, gap = Math.max(12, Math.min(60, total * .08)), got = [...fixed];
    const far = p => [...ends, ...got].every(q => q !== p && !(this.miles(p, q) < gap));
    for (const p of [...new Set(ids)].filter(p => p >= 0 && this.places[p].pop >= 20).sort((x, y) => this.places[y].pop - this.places[x].pop)) { if (got.length >= max) break; if (far(p)) got.push(p); }
    return got.sort((x, y) => ids.indexOf(x) - ids.indexOf(y));
  }
  /** The towns by way of which a departure goes to the first of its ends. */
  byWay(r, max = 3) { const z = this.P[r.ends[0]]; return r.way && z >= 0 ? this.pick(r.way(), [this.P[r.call], z], max) : this.via(r.call, this.destination(r.trip), max); }
  via(from, to, max = 3) { return this.P[from] < 0 || this.P[to] < 0 ? [] : this.pick([...this.P.subarray(from + 1, to)], [this.P[from], this.P[to]], max); }
  journeyVia(j) {
    const ids = [], fixed = []; for (const l of j.legs) { ids.push(...this.P.subarray(l.from + 1, l.to + 1)); if (l !== j.legs.at(-1)) fixed.push(this.P[l.to]); }
    return this.pick(ids, [this.P[j.legs[0].from], this.P[j.legs.at(-1).to]], Math.max(4, fixed.length), fixed);
  }

  /**
   * Boardings of every place in order of the clock, made once. Behind the places come extra lists for each station of the cities that have several:
   * list n runs from node[n] to node[n + 1] in the result, and spot[i] is the list of the station line i is at (-1: no such list).
   */
  clockwise() {
    if (!this.byClock) {
      const NP = this.places.length, n = this.T.length; this.min = new Int16Array(n); for (let i = 0; i < n; i++) this.min[i] = ((this.T[i] % DAY) + DAY) % DAY;
      const m = this.min, c = this.calls.slice(); this.multi = new Uint8Array(NP); this.spot = new Int32Array(n).fill(-1);
      const seen = new Map(); for (let i = 0; i < n; i++) if (this.stn[i] >= 0 && this.isTrain(this.tripOf[i])) { const o = seen.get(this.P[i]) || seen.set(this.P[i], new Map()).get(this.P[i]); o.set(this.stn[i], (o.get(this.stn[i]) || 0) + 1); }
      for (const [p, o] of seen) if ([...o.values()].filter(v => v > 4).length > 1) this.multi[p] = 1;
      const all = [], node = [...this.at], id = new Map();
      for (let p = 0; p < NP; p++) {
        const l = c.subarray(this.at[p], this.at[p + 1]); if (l.length > 1) l.sort((a, b) => m[a] - m[b]); if (!this.multi[p]) continue;
        const g = new Map(); for (const i of l) { const k = this.part(i); if (k !== -1) (g.get(k) || g.set(k, []).get(k)).push(i); }
        for (const [k, v] of g) { id.set(p * 1e5 + k, node.length - 1); all.push(...v); node.push(node.at(-1) + v.length); }
      }
      for (let i = 0; i < n; i++) if (this.P[i] >= 0 && this.multi[this.P[i]]) this.spot[i] = id.get(this.P[i] * 1e5 + this.part(i)) ?? -1;
      this.byClock = new Int32Array(c.length + all.length); this.byClock.set(c); this.byClock.set(all, c.length); this.node = Int32Array.from(node);
    }
    return this.byClock;
  }

  /**
   * Journeys from a to b with at most `changes` changes. Slow ones are kept. What is listed:
   *   direct      every trip
   *   one change  every pair of trips that connect, once each, at the biggest town where they meet
   *   more        for every first trip and every town it reaches, the quickest way on from there
   * A journey is left out only if it uses a trip for nothing (the later trip already called at a, or the earlier one goes on to b),
   * or takes far longer than the quickest (more than double, and over six hours more).
   */
  routes(a, b, options = {}) {
    // a train that only takes passengers on where they want to get off, or lets them off where they want to get on, is no way between the two: No. 3 of the Pennsylvania from Pittsburgh to Indianapolis
    const find = o => this.journeys(a, b, o).filter(j => !j.legs.some(l => this.barred(l.from, l.to))); let l = find(options); if (options.changes !== undefined) return l;
    // a third change where there is little choice, or the quickest way takes over a day at less than 35 miles an hour. A fourth where there is no other way, or none better than 15 miles an hour
    const slow = speed => { const q = Math.min(...l.map(j => j.duration)); return q > DAY && this.miles(a, b) < speed * q / 60; };
    if (l.length < 10 || slow(35)) l = find({ ...options, changes: 3 });
    return l.length && !slow(15) ? l : find({ ...options, changes: 4 });
  }
  journeys(a, b, { mode = '', dow = null, changes = 2, minChange = 15, limit = 2000 } = {}) {
    const { P, T, F, start, tripOf } = this, C = this.clockwise(), at = this.node, spot = this.spot, multi = this.multi, min = this.min, INF = 1e9, m = P.length, X = this.no.length, NP = at.length - 1;
    // a weekday search takes any trip that runs on some weekday; the days are printed beside each leg
    const runs = (x, day) => dow === null ? (this.dayList[this.days[x]][1] & 62) > 0 : this.runs(x, dow + day);
    const ok = new Uint8Array(X), hasA = new Uint8Array(X), endB = new Int32Array(m).fill(-1);      // endB: where this trip, from this line on, reaches b
    for (let x = 0; x < X; x++) {
      if (!this.isRun[x] || mode && (mode === 'train') !== this.isTrain(x)) continue;
      if (dow === null && !runs(x, 0)) continue;
      ok[x] = this.conf[x] < 2 ? 1 : 2;      // 2: poorly read, trusted only for a direct ride
      let e = -1; for (let i = start[x + 1] - 1; i >= start[x]; i--) { endB[i] = e; if (P[i] === a) hasA[x] = 1; if (P[i] === b && !(F[i] & UNSURE) && !(F[i] & CORNER && e >= 0 && P[e] === b) && !(e >= 0 && this.before(i))) e = i; if (F[i] & BREAK) e = -1; }
    }
    const later = c => ok[tripOf[c]] === 1 && !hasA[tripOf[c]] && !(F[c] & (UNSURE | LEAVE));
    if (!this.trainRun) { this.trainRun = Uint8Array.from({ length: X }, (_, x) => +this.isTrain(x)); this.minC = Int32Array.from(C, c => min[c]); this.goodStop = Uint8Array.from({ length: m }, (_, i) => +(P[i] >= 0 && !(F[i] & (UNSURE | BOARD)) && this.places[P[i]].lat !== undefined)); }      // asked for by every search, worked out by the first
    const { trainRun, minC, goodStop } = this, change = i => goodStop[i] === 1 && P[i] !== a && P[i] !== b;
    const far = Math.max(60, minChange), near = i => trainRun[tripOf[i]] ? minChange : Math.max(30, minChange);
    // R[r][c]: soonest arrival at b (in the trip's own time) when sitting on it at line c with r changes left; off/on: where to change
    // W[r][c]: the same on the clock of the town of c, for those who board there; none where nobody may
    const R = [], W = [], off = [], on = [], suf = [], pre = [], room = this.room ??= [], take = (r, k, size) => r > 1 ? new Int32Array(size) : room[8 * r + k] ??= new Int32Array(size);      // the room for two changes is used again by the next search
    const best = (r, p, t) => {      // soonest way on from p at clock time t: the boarding line, or -1
      let lo = at[p], hi = at[p + 1]; const e = hi, s0 = lo, S = suf[r]; if (lo === hi || S[lo] < 0) return -1; while (lo < hi) { const q = (lo + hi) >> 1; if (minC[q] < t) lo = q + 1; else hi = q; }
      const u = lo < e ? S[lo] : -1, v = lo > s0 ? pre[r][lo - 1] : -1; return (u < 0 ? INF : W[r][u]) <= (v < 0 ? INF : W[r][v]) + DAY ? u : v;
    };
    for (let r = 0; r < changes; r++) {
      const Rr = R[r] = take(r, 0, m).fill(INF), Wr = W[r] = take(r, 1, m).fill(INF), off_ = off[r] = take(r, 2, m), on_ = on[r] = take(r, 3, m);
      for (let x = 0; x < X; x++) {
        if (ok[x] !== 1 || hasA[x]) continue; let v = INF, o = -1, n = -1;
        for (let i = start[x + 1] - 1; i >= start[x]; i--) {
          if (v < INF) { Rr[i] = v; off_[i] = o; on_[i] = n; if (!(F[i] & (UNSURE | LEAVE))) Wr[i] = min[i] + v - T[i]; }
          if (P[i] === b && !(F[i] & (UNSURE | BOARD)) && !(F[i] & CORNER && o >= 0 && P[o] === b) && !(o >= 0 && n < 0 && this.before(i))) { v = T[i]; o = i; n = -1; }
          else if (r && change(i)) for (let s = 0; s < 2; s++) {      // from anywhere in the city, then from the same station
            const l = s ? spot[i] : P[i]; if (l < 0) break; const g = s ? near(i) : multi[l] ? far : minChange;
            const c = best(r - 1, l, (min[i] + g) % DAY); if (c >= 0) { const q = T[i] + g + (((min[c] - min[i] - g) % DAY) + DAY) % DAY + R[r - 1][c] - T[c]; if (q < v) { v = q; o = i; n = c; } }
          }
          if (F[i] & BREAK) { v = INF; o = n = -1; }
        }
      }
      suf[r] = take(r, 4, C.length); pre[r] = take(r, 5, C.length); const Sr = suf[r], Pr = pre[r];
      for (let p = 0; p < NP; p++) {
        let k = -1, w = INF; for (let q = at[p + 1] - 1; q >= at[p]; q--) { const c = C[q]; if (Wr[c] < w) { k = c; w = Wr[c]; } Sr[q] = k; }
        if (k < 0) continue;      // nobody gets on from here, and best() asks no further
        k = -1; w = INF; for (let q = at[p]; q < at[p + 1]; q++) { const c = C[q]; if (Wr[c] < w) { k = c; w = Wr[c]; } Pr[q] = k; }
      }
    }
    const out = [], wait = (t, i, c) => { const g = this.gap(i, c, minChange); return t + g + (((min[c] - t - g) % DAY) + DAY) % DAY; }, leg = (c, i, dep) => ({ from: c, to: i, trip: tripOf[c], dep, arr: dep + T[i] - T[c] });
    const add = legs => { if (legs.every(l => l.arr >= l.dep - 180 && runs(l.trip, Math.floor((l.dep - T[l.from]) / DAY)))) out.push({ legs, dep: legs[0].dep, arr: legs.at(-1).arr }); };
    const big = p => this.places[p].pop + this.places[p].count / 100;
    for (let q = at[a]; q < at[a + 1]; q++) {
      const c = C[q], x = tripOf[c]; if (!ok[x] || F[c] & UNSURE) continue;
      if (endB[c] >= 0) { add([leg(c, endB[c], min[c])]); continue; }
      if (ok[x] !== 1 || F[c] & (UNSURE | LEAVE) || !changes) continue;
      const pair = new Map();
      for (let i = c + 1; i < start[x + 1] && !(F[i] & BREAK); i++) {
        if (P[i] === a && !(F[i] & CORNER)) break; if (!change(i)) continue; const p = P[i], t = min[c] + T[i] - T[c];
        for (let k = at[p]; k < at[p + 1]; k++) { const d = C[k]; if (endB[d] < 0 || F[endB[d]] & BOARD || !later(d) || tripOf[d] === x) continue; const o = pair.get(tripOf[d]); if (!o || big(p) > big(P[o[0]])) pair.set(tripOf[d], [i, d]); }
        for (let r = 1; r < changes; r++) {
          let d = best(r, p, (((t + (multi[p] ? far : minChange)) % DAY) + DAY) % DAY);
          if (spot[i] >= 0) { const e = best(r, spot[i], (((t + near(i)) % DAY) + DAY) % DAY), w = c => c < 0 ? INF : wait(t, i, c) + R[r][c] - T[c]; if (w(e) < w(d)) d = e; }
          if (d < 0) continue;
          const legs = [leg(c, i, min[c])]; for (let g = r; d >= 0; g--) { const dep = wait(legs.at(-1).arr, legs.at(-1).to, d), o = off[g][d], n = on[g][d]; legs.push(leg(d, o, dep)); d = n; if (n >= 0 && g === 0) break; }
          if (legs.length > 2) add(legs);
        }
      }
      for (const [i, d] of pair.values()) { const l = leg(c, i, min[c]); add([l, leg(d, endB[d], wait(l.arr, i, d))]); }
    }
    for (const j of out) { j.legs = j.legs.map((l, i) => this.own(l, i === j.legs.length - 1)); const [y, z] = [j.legs[0], j.legs.at(-1)].map(l => this.service(l.trip)); j.duration = this.minutes(a, j.dep, b, j.arr) + this.clockAt(z, b, j.arr) - this.clockAt(y, a, j.dep); }
    // the same first and last vehicle is one journey: keep the one with fewer changes, then the bigger town to change in
    const seen = new Map(), v = l => this.isTrain(l.trip) ? 't' : 'b';
    for (const j of out.filter(j => j.duration > 0).sort((x, y) => x.legs.length - y.legs.length || big(P[y.legs[0].to]) - big(P[x.legs[0].to]))) { const k = [j.dep, v(j.legs[0]), j.arr, v(j.legs.at(-1))].join(); if (!seen.has(k)) seen.set(k, j); }
    let list = [...seen.values()]; const quick = list.reduce((n, j) => Math.min(n, j.duration), INF);
    list = list.filter(j => j.legs.length === 1 || j.duration <= Math.max(2 * quick, quick + 360)).sort((x, y) => (x.legs.length > 1) - (y.legs.length > 1) || x.duration - y.duration);
    // one journey told twice, a minute or so apart: by a whole run and by one of the tables it was joined from
    const kin = (x, y) => x === y || this.services.length && this.serviceOf[x] === this.serviceOf[y] || this.partsOf(x).includes(y) || this.partsOf(y).includes(x) || this.partsOf(x).some(v => this.partsOf(y).includes(v)), byDep = new Map();
    list = list.filter(j => { const d = Math.floor(j.dep / 5); for (let k = d - 1; k <= d + 1; k++) for (const o of byDep.get(k) || []) if (o.legs.length === j.legs.length && Math.abs(o.dep - j.dep) <= 5 && Math.abs(o.arr - j.arr) <= 5 && j.legs.every((l, i) => kin(l.trip, o.legs[i].trip))) return false; (byDep.get(d) || byDep.set(d, []).get(d)).push(j); return true; });
    const total = list.length; list = list.slice(0, limit).sort((x, y) => x.dep - y.dep || x.arr - y.arr); for (const j of list) j.legs = j.legs.flatMap(l => this.changing(l)); list.total = total; return list;
  }
  /** From train to bus, or from bus to train, where neither guide says that the one waits for the other: a table of that train would have the bus. */
  loose(a, b) {
    const s = this.isTrain(a.trip), t = this.isTrain(b.trip); if (s === t) return false; const [train, bus, c] = s ? [a, b, a.to] : [b, a, b.from], v = this.service(bus.trip), x = train.trip, p = this.P[c];
    return !this.carriedOn(this.start[x], this.start[x + 1] - 1).some(o => o.coach === v && this.P[s ? o.a : o.b] === p);
  }
  /**
   * The journeys worth listing: all that are direct, and with them the best of those with a change, MANY in all, or FEW where the direct ones are that many already. A change counts as an hour under way. One from train to bus or back that no guide
   * arranges is left out as long as there is any other way. A journey is not listed that a direct ride beats, leaving no earlier and arriving no later, nor more than three that begin with the same train, nor, once there are TEN, one that takes a day longer than the quickest, though it be direct: Boston to San Francisco by New Orleans. A train that itself runs from the one town to the other is always listed: the Exposition Flyer, which waits in Denver for the daylight.
   */
  best(js) {
    const MANY = 18, TEN = 10, FEW = 4, least = Math.min(...js.map(j => j.duration)), soon = js.filter(j => j.duration <= least + DAY), whole = l => this.isTrain(l.trip) && l.from === this.start[l.trip] && this.P[this.start[l.trip + 1] - 1] === this.P[l.to], direct = js.filter(j => j.legs.length === 1 && (soon.length < TEN || j.duration <= least + DAY || whole(j.legs[0]))), beaten = j => direct.some(o => [-DAY, 0, DAY].some(d => o.dep + d >= j.dep && o.arr + d <= j.arr)), cost = j => j.duration + 60 * j.legs.length, left = js.filter(j => j.legs.length > 1 && !beaten(j)), sure = left.filter(j => !j.legs.some((l, i) => i && this.loose(j.legs[i - 1], l)));
    const out = new Set(direct), first = new Map(), last = new Map(), more = (m, k) => { const n = m.get(k) || 0; m.set(k, n + 1); return n; }, quick = Math.min(...direct.map(j => j.duration)); let room = Math.max(FEW, MANY - direct.length);
    for (const j of (sure.length || direct.length ? sure : left).sort((a, b) => cost(a) - cost(b) || a.dep - b.dep)) { if (!room) break; if (direct.length >= MANY && j.duration >= quick || out.size >= TEN && j.duration > least + DAY) continue; const a = j.dep + ',' + this.serviceOf[j.legs[0].trip], b = j.arr % DAY + ',' + this.serviceOf[j.legs.at(-1).trip]; if ((first.get(a) || 0) > 2 || (last.get(b) || 0) > 3) continue; more(first, a); more(last, b); out.add(j); room--; }
    return out;
  }
  /** Why this ride is not sold: it begins where the train only lets passengers off, or ends where it only takes them on. */
  barred(from, to) { return this.F[from] & LEAVE ? 'leave' : to >= 0 && this.F[to] & BOARD ? 'board' : ''; }
  /** Several companies printed the same train. Take the fullest listing between the two stops: that is the line that ran it. last: the ride ends there, where that listing does */
  own(l, last) {
    const p = this.P[l.from], q = this.P[l.to], m = ((l.dep % DAY) + DAY) % DAY; let best = l, score = (this.conf[l.trip] === 2 ? 0 : 1000) + l.to - l.from;
    let by = (this.leave_ ??= new Map()).get(p); if (!by) { this.leave_.set(p, by = new Map()); for (let j = this.at[p]; j < this.at[p + 1]; j++) { const c = this.calls[j], k = mod(this.T[c]); (by.get(k) || by.set(k, []).get(k)).push(c); } }
    for (const c of by.get(m) || []) {
      const x = this.tripOf[c]; if (x === l.trip || this.isTrain(x) !== this.isTrain(l.trip)) continue;
      for (let i = c + 1; i < this.start[x + 1] && !(this.F[i] & BREAK); i++) if (this.P[i] === q && this.T[i] - this.T[c] === l.arr - l.dep && this.part(i) === this.part(l.to) && this.part(c) === this.part(l.from)) { const s = (this.conf[x] === 2 ? 0 : 1000) + i - c; if (s > score) { score = s; best = { ...l, from: c, to: i, trip: x }; } break; }
    }
    if (last && this.before(best.to)) { const e = this.start[best.trip + 1] - 1; return { ...best, to: e, arr: best.dep + this.T[e] - this.T[best.from] }; }
    return best;
  }
}

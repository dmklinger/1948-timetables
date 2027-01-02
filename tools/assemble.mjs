// Puts the trains and buses together from the printed columns. agree.py has found out which trains every column rides in (work/trains.json); nothing here compares minutes to find that out again.
//   line       all stops of one train, from every table that prints it
//   chains     trains that go on as another without a change: the same name or the same number on the next railroad, and for buses what a longer table shows as one ride
//   services   a chain with its branches (a train of the same company that begins or ends where it meets this one, and has no other to meet: 1 and 1-101), and what goes on by other trains as links
import { readFileSync } from 'fs'; import { DAY, mod, zone, sameClock, railed } from '../docs/network.js'; import { TERMINALS } from './mirrors.mjs'; import { POOLS } from './trips.mjs';

/** Two lines of a railroad to one junction, and no train goes by both (forks.txt): [the railroad, the towns of the one, those of the other]. */
const FORKS = readFileSync(new URL('forks.txt', import.meta.url), 'utf8').split('\n').filter(l => l.includes('=') && l[0] !== '#' && !l.includes(' [')).map(l => { const [firm, rest] = l.trim().split(/ =+ /); return Object.assign([firm, ...rest.split(' | ').map(t => t.split('; '))], { first: l.includes(' == ') }); });
/** What the railroads call their trains in the lists of their cars (tools/names.py): 'Pennsylvania Railroad|173' is the Federal. */
const LISTED = (() => { try { return JSON.parse(readFileSync(new URL('../work/names.json', import.meta.url), 'utf8')).numbers || {}; } catch { return {}; } })();
const THROUGH = new Set([184, 185, 275, 408]);      // the pages of the railway guide that list through cars

export class Assembly {
  constructor(n, { legs, of, parts = [] }) {
    this.n = n; this.of = of.slice(); this.cols = of.map(() => []); this.lines = new Map();
    this.legs = legs.map((l, x) => { const out = []; for (let i = 0; i < l.length; i += 3) out.push({ x, a: n.start[x] + l[i], b: n.start[x] + l[i + 1], z: l[i + 2] }); return out; });
    // who takes a ferry to the train is in none of another company that leaves the city itself: at 8 PM go No. 229 of the Pennsylvania and No. 2627 of the Reading from New York, and both are in Philadelphia at 9:58
    const start = new Map(), by = g => n.by(g.a, g.a + 1); for (const l of this.legs) for (const g of l) { const k = `${g.z} ${n.P[g.a]}`; (start.get(k) || start.set(k, []).get(k)).push(g); }
    for (const l of this.legs) { const [g, h] = l; if (h && n.isTrain(g.x) && by(g) === 'ferry' && this.of[g.z][0] && this.of[g.z][0][0] !== n.operator(g.x) && (o => o.length && !o.some(by))(start.get(`${g.z} ${n.P[g.a]}`).filter(o => o !== g))) { h.a = g.a; l.shift(); } }
    for (const l of this.legs) for (const g of l) this.cols[g.z].push(g);
    this.handOver(); this.border(); this.split(); this.sift(); this.titles = this.of.map((_, z) => this.titleOf(z)); this.handOn(); this.ends(); this.ways = [...this.legs, ...this.goOn(parts)]; this.chains();
  }
  /**
   * What a printed column says that has several trains one above the other: No. 49 to Buffalo, and from there No. 41. -> the same as legs, one after the other. The train above has come to the town where the one below begins in the last three hours,
   * be it in a table of its own: the column has Toronto 6:10 and Hamilton 7:10 over Buffalo 10:55, and the train of the Canadian Pacific is in Buffalo at 9:15.
   */
  goOn(parts) {
    const n = this.n, out = []; for (const l of parts) for (let j = 1; j < l.length; j++) {
      const h = this.legs[l[j]][0]; if (!h || !this.known(h.a)) continue; const p = n.P[h.a];
      for (let i = j - 1; i >= 0; i--) {
        const g = this.legs[l[i]].at(-1); if (!g || g.z === h.z) continue; const k = this.line(g.z).findLast(k => n.P[k.c] === p && mod(n.T[h.a] - k.t) <= 180), s = this.line(g.z).find(k => n.P[k.c] === n.P[g.a]); if (!k || !s || k.t <= s.t) continue;
        out.push([{ ...g, a: s.c, b: k.c }, h]); if (i === j - 1 || n.P[g.b] === p) break;
      }
    } return out;
  }
  /**
   * The table of a train may go on below its last town, or begin above its first one, with a single line for a town far away: the North Coast Limited of the Northern Pacific is in St. Paul at 10:00, and in Chicago at 7:50. That is a train of another railroad,
   * of the same name, that is there at the same minute and calls between the two, on a main line of its own (lines.mjs): No. 50 of the Burlington.
   */
  handOver() {
    const n = this.n, at = new Map(), name = this.cols.map(l => new Set(l.map(g => n.title(g.x)).filter(Boolean))); this.taken = [];
    this.cols.forEach((l, z) => { if (name[z].size && this.of[z].length && l.length && n.isTrain(l[0].x)) for (const g of l) for (let c = g.a; c <= g.b; c++) if (n.P[c] >= 0) { const k = n.P[c] * DAY + mod(n.T[c]); (at.get(k) || at.set(k, new Set()).get(k)).add(z); } });
    const own = new Map(this.cols.map((l, z) => [z, l.filter(g => !(n.tables[n.tableOf[g.x]][5] & 3) && this.of[z].some(([f]) => f === n.operator(g.x)))]));      // in the full tables of its own company
    this.cols.map(l => l.slice()).forEach((l, z) => { if (this.of[z].length && l.length && n.isTrain(l[0].x)) for (const g of l) for (const e of [1, -1]) {
      const far = e > 0 ? g.b : g.a, near = far - e, t = n.title(g.x); if (!t || g.a === g.b || !this.known(near) || !this.known(far) || !(n.miles(n.P[near], n.P[far]) > 100)) continue; const main = n.owners(n.P[near], n.P[far]); if (this.of[z].some(([f]) => main.has(f))) continue;
      const next = [...at.get(n.P[far] * DAY + mod(n.T[far])) || []].find(o => o !== z && name[o].has(t) && (!main.size || this.of[o].some(([f]) => main.has(f))) && !this.of[o].some(([f]) => this.of[z].some(([k]) => k === f)) && !POOLS.some(([, nos, all]) => [z, o].every(z => this.of[z].some(([f, k]) => all.has(f) && nos.has(String(k))))) && own.get(o)?.some(h => { for (let c = h.a; c <= h.b; c++) if (n.P[c] === n.P[near] && mod(e * (n.T[c] - n.T[near])) <= 180) { let d = c; while (d >= h.a && d <= h.b && n.P[d] !== n.P[far]) d += e; return d >= h.a && d <= h.b && Math.abs(d - c) > 3; } return false; }));
      if (next === undefined) continue; const legs = this.legs[g.x], h = { x: g.x, a: Math.min(near, far), b: Math.max(near, far), z: next }; if (e > 0) g.b = near; else g.a = near; legs.splice(legs.indexOf(g) + (e > 0), 0, h); this.cols[next].push(h); this.taken.push([z, next, g.x, near, far]);
    } });
  }
  /**
   * A train ends where its railroad does. No. 74 of the Richmond, Fredericksburg and Potomac is printed on to New York, and the Pennsylvania prints it as well, only in a summary: from Washington it is that one's No. 190. The stretch is on a main line of
   * the other railroad and on none of its own (lines.mjs), and the columns of the other one say the number. -> the part beyond is a train of its own
   */
  border() {
    this.cut_ = []; for (let z = 0, m = this.of.length; z < m; z++) for (let turn = 0; turn < 4 && this.parted(z); turn++);
  }
  parted(z) {
    const n = this.n, firms = this.of[z].map(([f]) => f), cols = this.cols[z], votes = new Map(), known = g => { const s = []; for (let c = g.a; c <= g.b; c++) if (this.known(c)) s.push(c); return s; }; if (!firms.length || !cols.length || !n.isTrain(cols[0].x)) return false;
    for (const g of cols) { const f = n.operator(g.x), l = n.figures(g.x).map(String); if (firms.includes(f) || l.length !== 1) continue;
      for (const e of [1, -1]) {      // from its last stop back, or from the first one on
        const s = known(g); if (e > 0) s.reverse(); const on = new Set(s.length ? [n.P[s[0]]] : []); let way = 0, J = -1; for (let i = 1; i < s.length; i++) { const [p, q] = [n.P[s[i - 1]], n.P[s[i]]]; if (p === q) continue; const o = n.owners(p, q); if (!o.has(f) || firms.some(f => o.has(f))) break; way += n.miles(p, q) || 0; on.add(J = q); }
        if (way < 60) continue; const k = [f, l[0], e, J].join('|'), v = votes.get(k) || votes.set(k, { f, no: l[0], e, J, way, on: new Set(), k: 0 }).get(k); v.k++; for (const p of on) v.on.add(p); } }
    // the train has nothing beyond that stretch, and something before it; and its own full table has less of it than the other one's: else it is a train of both
    const side = (g, { e, on }) => { const s = known(g); if (e < 0) s.reverse(); const i = s.findIndex(c => on.has(n.P[c])), j = s.findLastIndex(c => on.has(n.P[c])); return { s, i, past: j >= 0 && s.slice(j + 1).some(c => n.miles(n.P[c], n.P[s[j]]) > 30), before: i > 0 || i < 0 && s.length > 1 }; };
    const best = [...votes.values()].filter(v => !cols.some(g => side(g, v).past) && cols.some(g => side(g, v).before) && !cols.some(g => firms.includes(n.operator(g.x)) && !(n.tables[n.tableOf[g.x]][5] & 3) && new Set(known(g).map(c => n.P[c]).filter(p => v.on.has(p))).size >= v.on.size)).sort((a, b) => b.k - a.k || b.way - a.way)[0]; if (!best) return false;
    const { f, no, e } = best, anew = this.of.length; this.of.push([[f, no]]); this.cols.push([]); this.cut_.push([z, anew, best.J, e]);
    for (const g of cols.slice()) { const { s, i } = side(g, best); if (i < 0 || i === s.length - 1) continue; if (!i) { cols.splice(cols.indexOf(g), 1); g.z = anew; this.cols[anew].push(g); continue; }
      const h = e > 0 ? { x: g.x, a: s[i], b: g.b, z: anew } : { x: g.x, a: g.a, b: s[i], z: anew }, l = this.legs[g.x]; if (e > 0) g.b = s[i]; else g.a = s[i]; l.splice(l.indexOf(g) + (e > 0), 0, h); this.cols[anew].push(h); }
    return true;
  }
  known(c) { return this.n.P[c] >= 0 && this.n.places[this.n.P[c]].lat !== undefined; }
  /**
   * The number of each part of a column that has several over it: 25-155-33 is No. 25, then 155, and then 33. -> [[column, [first stop, last stop, number, ...]]], the stops counted from its first. What a train has that is found there tells; of two that may
   * be, the one that no other part has.
   */
  legNumbers() {
    const n = this.n, out = []; this.ways.slice(0, this.legs.length).forEach((l, x) => {
      const heads = [...new Set(n.figures(x))]; if (heads.length < 2 || !l.length || !n.isTrain(x)) return; const may = l.map(g => { const own = this.numbers(g.z).map(String), m = heads.filter(f => own.includes(f)); return m.length ? m : heads.slice(); });
      for (let more = true; more;) { more = false; for (const m of may) if (m.length === 1) for (const o of may) if (o !== m && o.length > 1 && o.includes(m[0])) { o.splice(o.indexOf(m[0]), 1); more = true; } }
      const parts = []; l.forEach((g, i) => { if (may[i].length !== 1) return; const [a, b] = [g.a - n.start[x], g.b - n.start[x]], last = parts.at(-1); if (last && last[2] === may[i][0] && l[i - 1] && may[i - 1][0] === may[i][0]) last[1] = b; else parts.push([a, b, may[i][0]]); }); if (parts.length) out.push([x, parts.flat()]);
    }); return out;
  }
  /** Minutes on one clock for the whole country, to put stops in their order. */
  clock(c, t) { return t + 60 * (zone[this.n.places[this.n.P[c]]?.state] ?? 1); }
  /** 0: the company's own table with all stops, 1: a summary, 2: printed by another company, 4: hard to read. */
  rank(x) { const n = this.n; return (n.conf[x] === 2 ? 4 : 0) + (n.tables[n.tableOf[x]][5] ^ 0 ? n.tables[n.tableOf[x]][5] : 0); }
  /** The numbers of a train that its own columns bear out: 231-232-11 of the Missouri Pacific is No. 11 only from Kansas City on, and Nos. 231 and 232 as far as there. */
  sift() {
    const n = this.n; this.of = this.of.map((l, z) => {
      if (l.length < 2 || !this.cols[z].length || !n.isTrain(this.cols[z][0].x)) return l; const xs = [...new Set(this.cols[z].map(g => g.x))], w = l.map(([o, no]) => xs.reduce((s, x) => { const f = n.operator(x) === o ? n.figures(x) : []; return s + (f.includes(no) ? 1 / f.length : 0); }, 0)), most = Math.max(...w);
      return l.filter((_, i) => w[i] >= .45 * most);
    });
  }
  numbers(z) { return this.of[z].map(([, no]) => no); }
  /** The number of the train that a column shows at this stop; '' where nothing tells. A table of the Seaboard prints four over the Palmland, and 171 is only that of the cars from Boston. */
  numberAt(x, c) { const g = this.legs[x]?.find(g => c >= g.a && c <= g.b); if (!g) return ''; const own = this.numbers(g.z).map(String); return this.n.figures(x).find(f => own.includes(f)) || own[0] || ''; }
  /** For every printed line the train that is there, as a number: trains of one company and number are one, 0 where there is none. */
  trains() { const at = new Int32Array(this.n.start[this.n.printed]), ids = new Map(); for (const l of this.legs) for (const g of l) { const [t] = this.of[g.z], k = t ? t.join('|') : 'z' + g.z, id = ids.get(k) || ids.set(k, ids.size + 1).get(k); for (let c = g.a; c <= g.b; c++) at[c] = id; } return at; }
  /** The days on which all columns of a train have it. */
  days(z) { const n = this.n; return this.cols[z].reduce((m, g) => m & (n.dayName(g.x) === 'Not given' ? 127 : n.dayList[n.days[g.x]][1]), 127); }
  companies(z) { return this.of[z].map(([o]) => o); }
  /** Is place p one of these towns, or next to it? */
  near(p, towns) { this.ids ??= new Map(this.n.places.map(q => [q.label, q.id])); return towns.some(t => { const q = this.ids.get(t); return q !== undefined && (q === p || (this.n.miles(p, q) ?? 99) <= 8); }); }
  /** 2: the name is that of a train between the ends of z, 0: its cars come from elsewhere, for the Piedmont Limited does not go to Los Angeles, 1: we can't tell. */
  suits(name, z) {
    const T = TERMINALS.get(name), [a, b] = this.tips(z); if (T?.length !== 2 || a < 0) return 1; if (this.near(a, T[0]) && this.near(b, T[1]) || this.near(a, T[1]) && this.near(b, T[0])) return 2;
    const [u, v] = T.map(e => this.ids.get(e[0])), n = this.n, far = (p, q) => n.miles(p, q) ?? 0; if (u === undefined || v === undefined) return 1; let all = 0, on = 0;
    this.line(z).filter(k => this.known(k.c)).map(k => n.P[k.c]).forEach((p, i, l) => { if (!i) return; const m = far(l[i - 1], p); all += m; if ([l[i - 1], p].every(q => far(q, u) + far(q, v) <= 1.35 * far(u, v) + 30)) on += m; }); this.along_ = all ? on / all : 1; return on >= .1 * all ? 1 : 0;
  }
  /**
   * The name most columns give this train; one of them at least must ride in it for the most part: "California Limited" stands over 141, 14 and 3. A column with other numbers over it says less than one that has this train's alone: the cars of the
   * Portland Rose, 18-22, go to Salt Lake City with No. 34, which is the Northwest Special.
   */
  titleOf(z) {      // not one that only columns with other numbers give it, where its own table prints it alone and without: 364-512 is the Duluth-Superior Limited, and No. 514 brings the cars from Rapid City as well
    const nos = this.numbers(z).map(String), says = x => { const l = nos.length ? this.n.figures(x) : [], k = l.filter(f => nos.includes(f)).length; return k === l.length ? 1 : k ? .5 : .2; }, all = this.line(z).length || 1, votes = new Map(); let plain = 0; for (const { x, a, b } of this.cols[z]) { const t = this.n.title(x), w = (b - a + 1) / (this.n.start[x + 1] - this.n.start[x]); if (!t) { if (nos.length && !this.rank(x) && (l => l.length === 1 && nos.includes(l[0]))(this.n.figures(x))) plain++; continue; } const v = votes.get(t) || votes.set(t, [0, 0, 0]).get(t); v[2] = Math.max(v[2], says(x)); v[0] += w * says(x) * (.4 + .6 * Math.min(1, (b - a + 1) / all)); v[1] = Math.max(v[1], w); }
    const l = [...votes].filter(([t, v]) => { this.along_ = 1; const s = v[1] >= .5 && !(plain && v[2] < .5) && this.suits(t, z); v[0] *= .5 + .5 * this.along_; return s; }).sort((p, q) => (this.suits(q[0], z) === 2 && q[1][0] > .4 * p[1][0]) - (this.suits(p[0], z) === 2 && p[1][0] > .4 * q[1][0]) || q[1][0] - p[1][0]); 
    // the company's own list of its trains decides between them: No. 173 of the Pennsylvania is the Federal, though it has the Everglades' cars from Boston and a column of hers. Not in Florida, where the lists are by the road and a train has the number of two: No. 7 of the Seaboard is the Camellia, and the Cross Florida Day Service as well; nor Nos. 302 and 325 of the Boston & Maine, which are the Red Wing and the New Englander, by two ways to Montreal
    const own = new Set(this.of[z].filter(([f]) => !/^(Seaboard|Florida East|Boston and M)/.test(f)).map(([f, no]) => LISTED[f + '|' + no]).filter(Boolean)), two = l.length > 1 && own.size === 1 && !own.has(l[0][0]) && l.find(([t]) => own.has(t)); if (two) { if (process.env.LOOK) console.log('LISTED', JSON.stringify(this.of[z]).slice(0, 60), two[0], 'not', l[0][0]); return two[0]; }
    return l[0]?.[0] || '';
  }
  /** Under one name another company goes on with the same number: No. 39 of the Burlington is the Exposition Flyer, and so is No. 39 of the Western Pacific from Salt Lake City, though its own table does not say so. And what lies between two parts of the Montrealer is the Montrealer: No. 733 of the Boston & Maine. */
  handOn() {
    for (let more = true; more;) { more = false; for (const l of this.legs) { const t = l.length > 1 && this.n.title(l[0].x); if (t) l.forEach((g, i) => { if (!this.titles[g.z] && this.suits(t, g.z) && (l.some(h => this.titles[h.z] === t && this.numbers(h.z).some(k => this.numbers(g.z).includes(k))) || this.titles[l[i - 1]?.z] === t && this.titles[l[i + 1]?.z] === t)) { this.titles[g.z] = t; more = true; } }); } }
  }
  /** The name of a train put together of several: the one whose terminals it has, else the one it bears the longest. No. 125 of the Pennsylvania is the Executive, but with No. 87 of the Coast Line it is the Florida Special, New York to Miami. */
  nameOf(l) {
    const all = [...new Set(l.map(z => this.titles[z]).filter(Boolean))]; if (all.length < 2) return all[0] || ''; const tips = [this.tips(l[0])[0], this.tips(l.at(-1))[1]], whole = t => { const T = TERMINALS.get(t); return +(T?.length === 2 && tips.every(p => p >= 0) && [T, T.slice().reverse()].some(([a, b]) => this.near(tips[0], a) && this.near(tips[1], b))); };
    const time = t => l.filter(z => this.titles[z] === t).reduce((m, z) => m + this.line(z).filter(k => this.known(k.c)).reduce((s, k, i, l) => s + (i && mod(k.t - l[i - 1].t)), 0), 0); return all.map(t => [t, whole(t), time(t)]).sort((p, q) => q[1] - p[1] || q[2] - p[2])[0][0];
  }
  /** A name ends where its train does: what another company runs under another number from the one terminal on, away from the other, is a train of its own that takes the cars. No. 457 of the Northern Pacific goes to Seattle, the City of Portland to Portland.
   * So with one of the same company that has a full table with a number of its own: No. 201 from Minneapolis to Omaha takes cars of the Viking, and is not the Viking. */
  ends() {
    const n = this.n, by = new Map(), stops = z => this.line(z).filter(k => this.known(k.c)).map(k => n.P[k.c]), gone = []; this.titles.forEach((t, z) => { const l = t && this.of[z].length && TERMINALS.get(t)?.length === 2 && this.cols[z].length && n.isTrain(this.cols[z][0].x) ? stops(z) : []; if (l.length > 1) (by.get(t) || by.set(t, []).get(t)).push({ z, l, nos: this.numbers(z), firms: this.companies(z) }); });
    for (const [t, g] of by) for (const { z, l, nos, firms } of g) for (const head of [true, false]) {
      const own = nos.length === 1 && this.cols[z].some(k => !(n.tables[n.tableOf[k.x]][5] & 3) && n.figures(k.x).length === 1) && !g.some(o => o.z !== z && o.nos.includes(nos[0])), T = TERMINALS.get(t), p = l.at(head ? 0 : -1), e = T.findIndex(x => this.near(p, x)), other = T[1 - e]; if (e < 0 || l.some(q => this.near(q, other) || q !== p && this.near(q, T[e]) && !this.near(q, [n.places[p].label]))) continue; const q = this.ids.get(other[0]), inside = o => n.miles(o, q) < .9 * n.miles(p, q);
      if (inside(l.at(head ? -1 : 0))) continue; const main = g.some(o => { const same = firms.every(f => o.firms.includes(f)); if (o.z === z || !this.near(o.l.at(head ? -1 : 0), T[e]) || !inside(o.l.at(head ? 0 : -1)) || same && !own || o.nos.some(v => nos.includes(v))) return false; const past = v => v !== o && this.near(v.l.at(head ? 0 : -1), T[e]) && !inside(v.l.at(head ? -1 : 0)), on = new Set(g.filter(v => same ? v === o : v.nos.some(w => o.nos.includes(w)) && !past(v)).flatMap(v => v.l)); return [...on].some(q => this.near(q, other)) && l.every(q => !on.has(q) || this.near(q, T[e]) || same && n.miles(p, q) < 15); });
      if (main) { gone.push(z); break; }
    }
    for (const z of gone) this.titles[z] = '';
  }
  /** Two towns side by side: does a company call often at each, and by no column at both? */
  never(p, q, x) {
    if (!(this.n.miles(p, q) <= 30)) return false; const [a, b] = this.calling([p, q], x); return a?.size >= 10 && b?.size >= 10 && !this.runs(p, q, x);
  }
  /** The columns of the company of x that call at each of these towns. */
  calling(towns, x) {
    const n = this.n; if (!this.at_) { this.at_ = new Map(); this.legs.forEach((l, x) => { if (!n.isTrain(x)) return; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) { const k = `${n.operator(x)}|${n.P[c]}`; (this.at_.get(k) || this.at_.set(k, new Set()).get(k)).add(x); } }); }
    return towns.map(p => this.at_.get(`${n.operator(x)}|${p}`));
  }
  /** Is a town none of the company's? The cars from Los Angeles are in Atlanta next, says the Southern, and its No. 36 begins there and not in Los Angeles. */
  strange(z, p) {
    const n = this.n; if (!this.home_) { this.home_ = new Map(); this.legs.forEach((l, x) => { if (!n.isTrain(x) || this.rank(x) & 3) return; const k = n.operator(x), s = this.home_.get(k) || this.home_.set(k, new Set()).get(k); for (let c = n.start[x]; c < n.start[x + 1]; c++) s.add(n.P[c]); }); }
    const own = this.of[z].map(([f]) => this.home_.get(f)); return own.length > 0 && own.every(s => s?.size > 20 && !s.has(p));
  }
  /** Has the company a column with both towns (full: in a table of its own with all stops)? No. 33 of the Louisville & Nashville ends in Atlanta, and the No. 33 that leaves Montgomery four hours later is another one. */
  runs(p, q, x, full) { const [a, b] = this.calling([p, q], x); if (a && b) for (const x of a) if (b.has(x) && !(full && this.rank(x) & 3)) return true; return false; }
  /** Two towns some way apart that no column has together, or none that a train could keep to: between them there is another train, or none. Swain and Salamanca are on two lines of the Erie, though No. 5 is in the one at 5:37 and in the other at 6:05. */
  strangers(p, q) {
    if (!(this.n.miles(p, q) > 25)) return false; const n = this.n, [a, b] = [p, q].map(k => this.having(k)), far = n.miles(p, q); for (const x of a) if (b.has(x)) { const cs = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] === p || n.P[c] === q) cs.push(c); const [c, d] = [cs[0], cs.at(-1)]; if (!sameClock(n.places[p].state, n.places[q].state, far) || far <= 1.2 * (mod(n.T[d] - n.T[c]) + 5)) return false; } return true;
  }
  /** All columns of trains with a town. */
  having(p) {
    const n = this.n; if (!this.all_) { this.all_ = new Map(); this.legs.forEach((l, x) => { if (n.isTrain(x)) for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) (this.all_.get(n.P[c]) || this.all_.set(n.P[c], new Set()).get(n.P[c])).add(x); }); } return this.all_.get(p) || new Set();
  }
  /** Too fast for a train or bus? Dallas 10:05, Fort Worth 10:10. Over a short way it may be the clock that changes. */
  quick(p, t, q, u, train) {
    const m = this.n.miles(p, q), late = m > 60 && !sameClock(this.n.places[p].state, this.n.places[q].state, m) ? 60 : 0, w = Math.max(this.n.minutes(p, t, q, u) + late, sameClock(this.n.places[p].state, this.n.places[q].state, m) ? -Infinity : u - t);      // Grand Island 5:10, North Platte 6:02: from there Nebraska goes by Mountain time
    return m > (w > -15 ? 20 : 40) && m > (train ? 1.35 : .95) * (w + 10); }
  /**
   * Puts the stops of one column into the list of calls that are there already, if its times fit; null when it has nothing in common with them and does not go on from them either.
   * -> whether each stop is in the list now, or its town is there at about that time. shut: the terminals the list begins and ends at, beyond which there is nothing of this train: the Oriental Limited from Seattle does not begin in Portland, though its cars do
   */
  into(L, cs, x, shut = []) {
    const n = this.n, train = n.isTrain(x), over = (c, e) => { if (!shut[e]) return false; const k = e ? L.findLast(k => this.known(k.c)) : L.find(k => this.known(k.c)); return !this.near(n.P[c], shut[e]) || !!k && this.near(n.P[k.c], shut[e]) && n.miles(n.P[k.c], n.P[c]) > 40 + 1.2 * mod(e ? n.T[c] - k.t : k.t - n.T[c]); }; if (!L.length) { for (const c of cs) L.push({ c, t: n.T[c], x }); return cs.map(() => true); }
    const near = (u, v) => Math.abs(mod(u - v + DAY / 2) - DAY / 2), day = most => { const same = new Map(); for (const c of cs) for (const k of L) if (n.P[k.c] === n.P[c] && near(k.t, n.T[c]) <= most) { const d = Math.round((k.t - n.T[c]) / DAY) * DAY; same.set(d, (same.get(d) || 0) + 1); } return [...same].sort((p, q) => q[1] - p[1])[0]?.[0]; };
    let d = day(5) ?? day(60);      // in Moncton at 2:00, says the one table, and the other: from Moncton at 2:20
    if (d === undefined) {      // its next part, or the one before
      const first = L.find(k => this.known(k.c)), last = L.findLast(k => this.known(k.c)); if (!first) return null; const s = cs[0], e = cs.at(-1), after = mod(this.clock(s, n.T[s]) - this.clock(last.c, last.t) + 5) - 5, before = mod(this.clock(first.c, first.t) - this.clock(e, n.T[e]) + 5) - 5;
      const fits = (p, t, q, u, w) => w <= 360 && !(train && this.strangers(p, q)) && n.miles(p, q) <= 1.4 * (w + 15) && (!train || n.miles(p, q) <= 75 || this.runs(p, q, x, true)); if (after <= before && !over(s, 1) && fits(n.P[last.c], last.t, n.P[s], n.T[s], after)) d = Math.round((this.clock(last.c, last.t) + after - this.clock(s, n.T[s])) / DAY) * DAY; else if (before < after && !over(e, 0) && fits(n.P[e], n.T[e], n.P[first.c], first.t, before)) d = Math.round((this.clock(first.c, first.t) - before - this.clock(e, n.T[e])) / DAY) * DAY; else return null;
    }
    const met = c => L.some(k => n.P[k.c] === n.P[c] && Math.abs(k.t - n.T[c] - d) <= 60), i0 = cs.findIndex(met), i1 = cs.findLastIndex(met), other = (c, i, k) => i >= 0 && k && n.P[cs[i]] !== n.P[c] && !cs.some(o => n.P[o] === n.P[k.c]) && this.never(n.P[c], n.P[k.c], x);
    // two stops or more between two that it shares with the train, and most of them elsewhere than those of the train: another way, and no part of this one (besides)
    const other_ = new Set(), at_ = c => L.findIndex(k => n.P[k.c] === n.P[c] && Math.abs(k.t - n.T[c] - d) <= 60); if (train && !(this.rank(x) & 3)) for (let a = i0, b; a >= 0 && a < cs.length - 1; a = b) {
      b = a + 1; while (b < cs.length && !met(cs[b])) b++; if (b < cs.length && b - a > 1 && this.crossed(L, at_(cs[a]), at_(cs[b]), cs, a, b)) { for (let j = a + 1; j < b; j++) other_.add(j); continue; } if (b - a < 3) continue; const own = cs.slice(a + 1, b), u = at_(cs[a]), open = b === cs.length, v = open ? L.findIndex((k, i) => i > u && this.known(k.c) && k.t > n.T[own.at(-1)] + d) : at_(cs[b]); if (open) { const w = L[v], way = l => l.slice(1).reduce((m, c, i) => m + n.miles(n.P[l[i]], n.P[c]), 0); if (v < u + 2 || !this.starts?.some(c => n.P[c] === n.P[own.at(-1)] && near(n.T[c], n.T[own.at(-1)]) <= 60) || this.strangers(n.P[own.at(-1)], n.P[w.c]) || way([cs[a], ...own, w.c]) > 1.1 * way([...L.slice(u, v + 1).filter(k => this.known(k.c)).map(k => k.c)])) continue; } else if (this.aside(L, u, v, own) && !L.slice(u + 1, v).every((k, _, l) => !this.known(k.c) || this.rank(k.x) & 3 && l.length < own.length)) { for (let j = a + 1; j < b; j++) other_.add(j); continue; }
      // a column with fewer stops there has one that is not on its way: Fort Smith, for which one changes in Spiro, where the full table has Watts, Sallisaw and Spiro
      const less = L.slice(u + 1, v).filter(k => this.known(k.c)); if (less.length < own.length) for (const k of less) if (!own.some(c => n.P[c] === n.P[k.c])) { const j = own.findIndex(c => n.T[c] + d > k.t), next = [own[j < 0 ? own.length - 1 : j - 1], j < 0 ? undefined : own[j]].filter(c => c !== undefined); const [e, f] = [next[0] === own.at(-1) || j > 0 ? next[0] : cs[a], j < 0 ? cs[b] : own[j]], far = (c, d) => n.miles(n.P[c], n.P[d]);
        // and an overview has one that lies off the way of the full table: the Grand Canyon, between Williams and Kingman
        if (next.some(c => this.strangers(n.P[c], n.P[k.c])) || this.rank(k.x) & 3 && less.length < own.length - 1 && f !== undefined && far(e, k.c) + far(k.c, f) > 1.4 * far(e, f) + 15) { L.splice(L.indexOf(k), 1); if (n.P[k.c] !== n.P[cs[a]] && n.P[k.c] !== n.P[cs[b]]) (this.away ??= []).push(k); } }
    }
    const known = L.filter(k => this.known(k.c)), in_ = other(cs[0], i0, known[0]), out = other(cs.at(-1), i1, known.at(-1));      // New York 1:33, Brooklyn 1:34, Jamaica 1:58: no column of the Long Island is in both, so the one is no stop of the other
    // beyond the last town it shares with the train a column may go another way, and is taken for the same one with more care: from Newport by Sherbrooke to Quebec, when the train goes from there to Montreal
    // the column has its stops in their order, whatever the clocks say: the Chesapeake & Ohio has one from Cincinnati to Virginia, Kentucky another, and Kenova, WV 3:51 comes after Ashland, KY 3:30
    const there = (l, way) => { for (let i = 0; i < l.length; i++) { const c = l.at(way === 'find' ? i : -1 - i), k = L[way + 'Index'](k => n.P[k.c] === n.P[c] && Math.abs(k.t - n.T[c] - d) <= 30); if (k >= 0) return k; } return -1; };
    const round = (p, q, r, off) => n.miles(p, q) + n.miles(q, r) > (off ? 1.2 : 1.4) * n.miles(p, r) + (off ? 5 : 15); const done = cs.map((c, j) => {
      if (in_ && j < i0 || out && j > i1 || other_.has(j)) return false; const p = n.P[c], t = n.T[c] + d, u = this.clock(c, t), at = L.filter(k => n.P[k.c] === p); const e = cs.slice(0, j).findLast(o => n.P[o] !== p), f = cs.slice(j + 1).find(o => n.P[o] !== p);
      if (at.length === 1 && Math.abs(at[0].t - t) === 60 && !(this.rank(x) & 3) && this.rank(at[0].x) & 3 && (e !== undefined && this.quick(n.P[e], n.T[e] + d, p, at[0].t, train) || f !== undefined && this.quick(p, at[0].t, n.P[f], n.T[f] + d, train))) { Object.assign(at[0], { c, t, x }); return true; }      // the overview has Clovis at 2:20 by the other clock, and Melrose is at 2:27
      if (at.some(k => Math.abs(k.t - t) <= 5) || at.length > 1 || at.length && Math.abs(at[0].t - t) > 30) return at.length > 0;
      if (at.length && (!j && at[0] === known[0] || j === cs.length - 1 && at[0] === known.at(-1))) return true;      // where it ends it does not leave again ten minutes later: one of the tables was misread
      let i = 0; while (i < L.length && (!this.known(L[i].c) || this.clock(L[i].c, L[i].t) <= u)) i++; const lo = there(cs.slice(0, j), 'findLast'), hi = there(cs.slice(j + 1), 'find'); if (hi < 0 || lo < hi) { if (i <= lo) i = lo + 1; if (hi >= 0 && i > hi) i = hi; } const v = L.slice(0, i).findLast(k => this.known(k.c)), w = L.slice(i).find(k => this.known(k.c)), q = v && n.P[v.c], r = w && n.P[w.c];
      if (at.length && q !== p && r !== p) return true; if (!v && over(c, 0) || !w && over(c, 1)) return at.length > 0; if (v && q !== p && this.quick(q, v.t, p, t, train) || w && r !== p && this.quick(p, t, r, w.t, train)) return at.length > 0; if (v && w && q !== p && r !== p && round(q, p, r, i1 >= 0 && (j > i1 || j < i0))) return false;
      if (!v !== !w) { const o = v ? cs.slice(0, j).findLast(met) : cs.slice(j + 1).find(met), e = v ? q : r; if (o !== undefined && n.P[o] !== e && e !== p && round(p, e, n.P[o])) return false; }      // Niagara Falls 5:05, Welland 6:16: the cars that meet the train from Buffalo there do not come by Buffalo
      L.splice(i, 0, { c, t, x }); return true;
    });
    return done;
  }
  /**
   * The way of a train with a name between its terminals, or as near to them as it comes: along the columns that print it, and from the end of one to the stop that another has soon after. No. 3 of the Lackawanna is printed from New York to Blairstown,
   * from Philadelphia to Utica and from Waverly to Buffalo, and none of these is the Lackawanna Limited. Where it goes on as another train (gates: [column, stop], those where it comes from one and those where it goes to one) its way ends there:
   * the Utahn leaves No. 13 of the North Western in Omaha, though that one goes to Rapid City. Where there are two ways it takes the one of the train the other way (like: its towns): the Texas Special goes by Dallas and by Fort Worth. -> its stops, or null; ends: its terminals
   */
  way(parts, gates, like) {
    if (!parts.length) return null; const n = this.n, votes = new Map(); for (const { x, cs } of parts) if (n.title(x)) votes.set(n.title(x), (votes.get(n.title(x)) || 0) + cs.length); const names = [...votes].sort((p, q) => q[1] - p[1]), name = names.find(([t, k]) => TERMINALS.get(t)?.length === 2 && k > .5 * names[0][1])?.[0]; if (!name || !n.isTrain(parts[0].x)) return null;      // the Metropolitan is not the Buffalo Day Express, whose cars it has to Harrisburg
    const ends = TERMINALS.get(name), far = (p, e) => this.near(p, ends[e]) ? 0 : Math.min(...ends[e].map(t => n.miles(p, this.ids.get(t)) ?? 9999)), all = parts.flatMap(({ x, cs }) => cs.map((c, i) => ({ c, x, p: n.P[c], t: this.clock(c, n.T[c]), i, last: i === cs.length - 1, cost: Infinity })));
    const sum = [0, 0]; for (const { cs: l } of parts) for (const e of [0, 1]) sum[e] += far(n.P[l[0]], e) + far(n.P[l.at(-1)], 1 - e); const from = sum[0] <= sum[1] ? 0 : 1;
    const nearest = (e, gate) => { const d = all.map(k => far(k.p, e)), m = Math.min(...d), g = m && all.filter(k => gate.some(([x, c]) => c === k.c && n.title(x) === name)); return g?.length ? g : all.filter((_, i) => d[i] <= m + 1); }, goals = new Set(nearest(1 - from, gates[1])), todo = new Set(nearest(from, gates[0])); for (const k of todo) k.cost = 0;
    while (todo.size) {
      let k = null; for (const o of todo) if (!k || o.cost < k.cost) k = o; todo.delete(k); k.done = true;
      if (goals.has(k)) {
        const l = []; for (let o = k; o; o = o.by) l.unshift(o); let at = l[0].t; return new Set(l.map(o => o.p)).size < 2 ? null : Object.assign(l.map((o, i) => { if (i) at += o.same && o.w > 5 ? o.w - DAY : o.w; return { c: o.c, t: at - this.clock(o.c, 0), x: o.x }; }).filter((o, i, m) => !i || n.P[o.c] !== n.P[m[i - 1].c] || o.t > m[i - 1].t), { ends });
      }
      all.forEach((o, j) => {
        if (o.done) return; const on = o.x === k.x && o.i === k.i + 1, w = on && o.t >= k.t ? o.t - k.t : mod(o.t - k.t), same = o.p === k.p && (w <= 5 || w >= DAY - 5); let cost = Infinity;
        if (same) cost = 1; else if (on && (w < DAY - 65 || o.t >= k.t)) cost = w;      // from Minneapolis to Spokane with nothing between them it is a day and three hours
         else if (o.p === k.p) cost = w <= 180 ? w + 5 : Infinity; else if (w <= 360 && (k.last || !o.i) && n.miles(k.p, o.p) <= 1.2 * (w + 10) && !this.strangers(k.p, o.p)) cost = 1.5 * w + 60;      // to a town that no column has with this one it is another train: Providence 6:55, Springfield 7:40
        if (like && !like.has(o.p)) cost += 10; if (k.cost + cost < o.cost) { o.cost = k.cost + cost; o.by = k; o.w = w; o.same = same && !on; todo.add(o); }
      });
    } return null;
  }
  /**
   * The stops of one train, [{ c, t, x }], from the parts of columns that print it: first the way between its terminals, or the part that goes farthest, be it a summary, then those of the tables that print more. -> { L, rest: [[column, its first stops or its last ones that lie on another way]] }
   */
  weave(parts, gates, whole, like) {
    const lone = this.feeders(parts); if (lone) { const { L, rest } = this.weave(lone.parts, gates, whole, like); return { L, rest: rest.concat(lone.rest) }; }
    const n = this.n, far = ({ x, cs }) => (n.miles(n.P[cs[0]], n.P[cs.at(-1)]) || 0) * [1, .95, .8, .8][this.rank(x) & 3] * (this.rank(x) & 4 ? .5 : 1), base = parts.reduce((p, q) => far(q) > far(p) * 1.02 || far(q) > far(p) * .98 && q.cs.length > p.cs.length ? q : p), all = this.way(parts, gates, like), full = all && this.way(parts.filter(g => !(this.rank(g.x) & 3)), gates, like), rest = [];
    const lacks = full && all.filter(k => this.rank(k.x) & 3 && !full.some(o => n.P[o.c] === n.P[k.c])).length, way = full && lacks <= 1 && [0, -1].every(i => n.P[full.at(i).c] === n.P[all.at(i).c]) ? full : all, L = way || [];      // the full tables know the way better than a summary, which has Great Falls in the middle of the Empire Builder; but where they lack more of its stops they lack a part of the way
    const shut = way && whole ? [way[0], way.at(-1)].map(k => way.ends.find(e => this.near(n.P[k.c], e))) : [];      // the Midnight Limited begins in Kansas City, though a summary prints its cars from Los Angeles in one column
    if (!way) this.into(L, base.cs, base.x); const on = new Set(L.map(k => n.P[k.c])), apart = g => new Set(g.cs.map(c => n.P[c]).filter(p => on.has(p))).size < 2;      // those that share a way with it before the others: by Dallas is in it, and by Fort Worth beside it
    const off = g => +(!!like && g.cs.filter(c => !like.has(n.P[c])).length > 1);      // and those of its own way before those that leave it
    let left = parts.filter(g => way || g !== base).sort((p, q) => this.rank(p.x) - this.rank(q.x) || apart(p) - apart(q) || off(p) - off(q) || q.cs.length - p.cs.length || p.x - q.x);
    const put = []; this.starts = parts.map(g => g.cs[0]); for (let some = true; some && left.length;) {
      some = false; left = left.filter(g => {
        this.away = []; const ok = this.into(L, g.cs, g.x, shut); for (const k of this.away) { const o = parts.find(o => o.x === k.x), i = o.cs.indexOf(k.c), far = c => c === undefined ? Infinity : n.miles(n.P[c], n.P[k.c]), [p, q] = [o.cs[i - 1], o.cs[i + 1]]; if (Math.min(far(p), far(q)) < 100) rest.push(far(q) <= far(p) ? [o, [k.c, q], 'from'] : [o, [p, k.c], 'to']); }
        if (!ok) return true; some = true; this.leaves(L, g, ok, put); put.push([g, ok]); return false;
      });
    }
    if (n.isTrain(parts[0].x)) { const tips = way ? way.ends.map(l => this.ids.get(l[0])) : [], was = put.map(([, ok]) => ok.slice()), all = L.length; const cut = () => { this.spurs(L, put, false, tips); this.spurs(L, put, true, tips); this.apart(L, put); this.ashore(L, put, base); }; cut();
      // where a branch stood in the way the stops of the line go in now: Ash Fork and Seligman, when the Scout no longer goes from Williams to the Grand Canyon first
      if (L.length < all) put.forEach(([g, ok], j) => { if (this.rank(g.x) & 3 || !was[j].includes(false)) return; const l = g.cs.map((_, i) => i).filter(i => was[j][i] === false || ok[i] && L.some(k => n.P[k.c] === n.P[g.cs[i]] && Math.abs(mod(k.t - n.T[g.cs[i]] + DAY / 2) - DAY / 2) <= 60)); this.away = []; this.into(L, l.map(i => g.cs[i]), g.x, shut)?.forEach((v, k) => { if (v) ok[l[k]] = true; }); }); if (L.length < all) cut();
      // what a full table has between two stops of the train, and did not get in while the line was still short of them or went another way, goes in now; and what was taken out again is not there
      const there = c => L.some(k => n.P[k.c] === n.P[c] && Math.abs(mod(k.t - n.T[c] + DAY / 2) - DAY / 2) <= 60), size = L.length; for (const [{ x, cs }, ok] of put) {
        if (this.rank(x) & 3) continue; cs.forEach((c, i) => { if (ok[i] && !there(c)) ok[i] = false; }); for (let a = ok.indexOf(true), b; a >= 0 && a < cs.length - 1; a = b) { b = a + 1; while (b < cs.length && ok[b] === false) b++; if (b === cs.length) break; if (b > a + 1 && ok[b]) { this.away = []; this.into(L, cs.slice(a, b + 1), x, shut)?.forEach((v, k) => { if (v && there(cs[a + k])) ok[a + k] = true; }); } }
      } if (L.length > size) cut(); for (const [g, ok] of put) this.leaves(L, g, ok, put); this.stray(L, put); this.forked(L, put);
    } for (const [g, ok] of put) {
        const i = ok.indexOf(true), j = ok.lastIndexOf(true); if (i < 0) { rest.push([g, g.cs]); continue; }
        for (const [l, kind] of [[i && g.cs.slice(0, i + 1), 'from'], [j < ok.length - 1 && g.cs.slice(j), 'to']]) if (l && new Set(l.map(c => n.P[c])).size > 1) rest.push([g, l, kind]); for (let a = i; a < j; a++) if (ok[a] == null) { let b = a; while (ok[b + 1] === ok[a]) b++; rest.push(ok[a] === null ? [g, g.cs.slice(a - 1, b + 1), 'to'] : [g, g.cs.slice(a, b + 2), 'from']); a = b; } if (!(this.rank(g.x) & 3)) for (const l of this.besides(L, g, ok)) rest.push([g, ...l]);
    }
    // the first town is where the train starts, not where other cars have come in long before: Los Angeles 8:00 AM from San Francisco, and the Argonaut leaves at 9:30 PM; and so at the last
    if (L.length > 3 && n.isTrain(parts[0].x)) for (const e of [0, L.length - 1]) { const k = L[e], o = L[e ? e - 1 : 1], wait = Math.abs(o.t - k.t); if (!this.known(k.c) || !this.known(o.c) || n.P[k.c] === n.P[o.c] || wait < 360 || wait < 6 * (n.miles(n.P[k.c], n.P[o.c]) ?? 999)) continue;
      const near = parts.flatMap(({ x, cs }) => cs.map(c => ({ c, x }))).filter(q => n.P[q.c] === n.P[k.c]).map(q => ({ ...q, d: e ? mod(n.T[q.c] - o.t) : mod(o.t - n.T[q.c]) })).sort((a, b) => a.d - b.d)[0]; if (near && near.d < wait / 3) L[e] = { ...k, c: near.c, x: near.x, t: e ? o.t + near.d : o.t - near.d }; }
    return { L, rest: rest.concat(left.map(g => [g, g.cs])) };
  }
  /** When all columns are together no two strangers may stand side by side: the way of one goes on from a junction, and the stops of the other as far as that are taken out again, whichever are fewer. put: the columns in the order in which they came, each with whether its stops are in the train. */
  apart(L, put) {
    const n = this.n, take = k => { L.splice(L.indexOf(k), 1); for (const [g, ok] of put) if (g.x === k.x) ok[g.cs.indexOf(k.c)] = false; }, at = new Map(put.map(([g], i) => [g.x, i])), far = (u, v) => u && v && this.strangers(n.P[u.c], n.P[v.c]); for (let more = true; more;) {
      more = false; const K = L.filter(k => this.known(k.c)); for (let i = 1; i < K.length && !more; i++) {
        if (K[i - 1].x === K[i].x || !far(K[i - 1], K[i])) continue; const up = [], down = []; for (let j = i - 1; j >= 0 && far(K[j], K[i]); j--) up.push(K[j]); for (let j = i; j < K.length && far(K[i - 1], K[j]); j++) down.push(K[j]);
        // Keyser lies on the way from Grafton to Martinsburg, and only the tables end there; Fairmont does not
        const off = (p, l, q) => !p || !q || n.miles(n.P[p.c], n.P[l[0].c]) + l.slice(1).reduce((m, k, j) => m + n.miles(n.P[l[j].c], n.P[k.c]), 0) + n.miles(n.P[l.at(-1).c], n.P[q.c]) > 1.1 * n.miles(n.P[p.c], n.P[q.c]) + 3; const on = (p, [k, ...l], q) => !!l.length && !off(p, [k], q) && off(k, l, q); if (on(K[i - 1], down, K[i + down.length]) || on(K[i], up, K[i - 1 - up.length])) continue; const [a, b] = [K[i - 1].x, K[i].x].map(x => at.get(x) ?? -1), out = [[up, off(K[i - 1 - up.length], up.slice().reverse(), K[i]), a > b], [down, off(K[i - 1], down, K[i + down.length]), b > a]].filter(([l, o]) => o && l.length <= Math.min(5, 2 * Math.min(up.length, down.length)) || o && l.length <= Math.min(up.length, down.length)).sort((p, q) => p[0].length - q[0].length || q[2] - p[2])[0]?.[0];
        // two trains of one number: No. 3 of the Burlington is in St. Joseph at 6:55 PM, and in Sutton, 170 miles on, at 7:51
        if (!out) { if (this.quick(n.P[K[i - 1].c], K[i - 1].t, n.P[K[i].c], K[i].t, true)) { const half = 2 * i < K.length ? K.slice(0, i) : K.slice(i); for (const k of half) take(k); more = true; } continue; } const x = out[0].x; for (const k of out) { if (k.x !== x) break; take(k); } more = true;
      }
    }
  }
  /** A ferry or a bus is no part of the way of a train, and leaves it or comes to it from the side: the Ocean Limited calls at Levis, from where one crosses to Quebec, and not at Quebec too. And where one comes to its first stop that way, a stop before that is where other cars start: Newark, above New York by ferry and Jersey City. */
  ashore(L, put, base) {
    const n = this.n, town = k => n.P[k.c], next = (p, q) => has(p, q) || base.cs.some((c, i, l) => i && n.P[c] === town(q) && n.P[l[i - 1]] === town(p)), hops = new Map(); for (const [g] of put) g.cs.forEach((c, i, l) => i && (hops.get(n.P[l[i - 1]]) || hops.set(n.P[l[i - 1]], new Set()).get(n.P[l[i - 1]])).add(n.P[c]));
    const has = (p, q) => !!hops.get(town(p))?.has(town(q)), beside = (p, q) => { const own = n.operator(L[0].x); let k = 0; for (const x of this.having(town(p))) if (n.operator(x) === own) for (let c = n.start[x] + 1; c < n.start[x + 1]; c++) k += n.P[c] === town(q) && n.P[c - 1] === town(p) || n.P[c] === town(p) && n.P[c - 1] === town(q); return k; };
    const take = l => { for (const k of l) { L.splice(L.indexOf(k), 1); for (const [g, ok] of put) g.cs.forEach((c, i) => { if (ok[i] && n.P[c] === town(k) && Math.abs(mod(n.T[c] - k.t + DAY / 2) - DAY / 2) <= 60) ok[i] = false; }); } };
    // nor is a town on the way that another column has while the ferry is on the water, or what that has on from there: New York 12:00, Jersey City 12:12, Bayonne; Newark 12:10, Elizabeth. But a train that has a ferry of its own from there, and a bus from the stop before, is at both
    const cols = put.map(([g]) => new Set(g.cs.map(c => n.P[c]))); { const K = L.filter(k => this.known(k.c)); for (let u = 0; u < K.length - 2; u++) for (let j = u + 2; j < Math.min(u + 5, K.length); j++) {
      if (!has(K[u], K[j]) || n.by(K[u].c, K[j].c) !== 'ferry' || n.miles(town(K[u]), town(K[j])) > 10) continue; const with_ = cols.filter((_, i) => put[i][0].cs.some((c, h, l) => h && n.P[c] === town(K[j]) && n.P[l[h - 1]] === town(K[u]))), out = K.slice(u + 1, j).filter(k => !with_.some(s => s.has(town(k)))); if (!out.length || [[K[u], out[0]], [out.at(-1), K[j]]].some(([p, q]) => next(p, q) && n.miles(town(p), town(q)) < n.miles(town(K[u]), town(K[j])))) break; const its = cols.filter(s => out.some(k => s.has(town(k))));
      for (let h = j + 1; h < K.length && !(its.some(s => s.has(town(K[h]))) && with_.some(s => s.has(town(K[h])))); h++) if (!with_.some(s => s.has(town(K[h])))) out.push(K[h]); const twice = put.some(([g]) => out.some(k => g.cs.some(c => n.P[c] === town(k))) && [u, j].some(e => g.cs.some(c => n.P[c] === town(K[e]) && Math.abs(mod(n.T[c] - K[e].t + DAY / 2) - DAY / 2) <= 10) && !g.cs.some(c => n.P[c] === town(K[u + j - e])))); if (3 * out.length > K.length || twice) break; (this.dry ??= []).push([L[0].x, out.map(k => k.c)]); take(out); break;
    } }
    for (let more = true; more;) {
      more = false; const K = L.filter(k => this.known(k.c)), by = K.map((k, i) => i && n.by(K[i - 1].c, k.c)), r = railed(K.map((k, i) => ({ k, i, p: town(k), by: by[i] }))), [from, to] = [r[0].i, r.at(-1).i];
      for (let i = from + 1; i <= to && !more; i++) {
        if (!by[i]) continue; const same = (k, d) => { const l = [K[k]]; while (K[k + d] && town(K[k + d]) === town(K[k])) l.push(K[k += d]); return l; }, a = same(i - 1, -1), b = same(i, 1), u = i - 1 - a.length, v = i + b.length, prev = K[u], next = K[v]; if (!prev || !next) continue;
        const [first, last] = [K.slice(0, u + 1), K.slice(v)], wet = by[i] !== 'bus'; const out = has(prev, b[0]) ? a : has(a[0], next) ? b : last.some(k => has(prev, k)) && 2 * first.length < K.length ? first : first.some(k => has(k, next)) && 2 * last.length < K.length ? last : wet && beside(a[0], next) > beside(b[0], next) ? b : wet && beside(prev, b[0]) > beside(prev, a[0]) ? a : null;
        if (out) { (this.dry ??= []).push([L[0].x, out.map(k => k.c)]); take(out); more = true; }
      }
    }
    // and a boat that no table has is none: the Lark stands in Oakland at 8:42 with the cars of the one column, and leaves San Francisco at 9:00 with those of the other
    { const K = L.filter(k => this.known(k.c)), near = (a, b) => mod(a - b) === 0, sails = (p, q) => [...this.having(town(q))].some(x => { for (let c = n.start[x] + 1; c < n.start[x + 1]; c++) if (n.P[c] === town(q) && n.P[c - 1] === town(p) && (near(n.T[c], q.t) || near(n.T[c - 1], p.t))) return true; return false; });
      for (let i = 1; i < K.length; i++) if (town(K[i]) !== town(K[i - 1]) && n.by(K[i - 1].c, K[i].c) === 'ferry' && !sails(K[i - 1], K[i])) { take(2 * i <= K.length ? K.slice(0, i) : K.slice(i)); break; } }
  }
  /** The end of a branch is no stop on the way: from Louisville the trains go back by North Vernon to Cincinnati, and that is where the cars for Louisville left this one. Such stops are taken out, or the next ones if they are fewer: Montreal 11:15 below Quebec 9:30. from: the same for a branch that comes in, Fairmont above Grafton. Where every train there is turns back it need not be far off the way: the cars from Pacific Grove meet the Daylight in Salinas. tips: the terminals of its name, which are no branch */
  spurs(L, put, from, tips) {
    const n = this.n, all = () => { const l = L.filter(k => this.known(k.c)); return from ? l.reverse() : l; }, town = k => n.P[k.c]; let K = all(); for (let i = 2; i < K.length; i++) {
      const x = town(K[i - 1]), q = town(K[i]); if (x === q || n.miles(x, q) < 12) continue; let j = i - 1, z = i + 1; for (let o = x; j && (town(K[j - 1]) === o || this.back(town(K[j - 1]), x, q) && (o === x || this.back(town(K[j - 1]), o, q))); j--) o = town(K[j - 1]);
      const p = town(K[j]); if (p === x || n.miles(p, x) < 12 || n.miles(p, x) + n.miles(x, q) < (this.sure_?.has([p, x, q].join()) ? n.miles(p, q) + 10 : 1.25 * n.miles(p, q))) continue; while (z < K.length && this.back(p, x, town(K[z]))) z++;
      const spur = K.slice(j + 1, i).filter(k => town(k) !== p), next = K.slice(i, z), tip = l => l.some(k => tips.includes(town(k))); for (const k of tip(next) === tip(spur) ? next.length < spur.length ? next : spur : tip(spur) ? next : spur) { L.splice(L.indexOf(k), 1); for (const [g, ok] of put) g.cs.forEach((c, i) => { if (ok[i] && n.P[c] === town(k)) ok[i] = from ? undefined : null; }); } K = all(); i = Math.max(1, j - 1);
    }
  }
  /** Do nearly all trains that go from x to q, or back, pass p between the two? sure_: all of them, and there are many */
  back(p, x, q) {
    const n = this.n, key = [p, x, q].join(), at = (this.back_ ||= new Map()); if (at.has(key)) return at.get(key); let a = 0, b = 0; const s = this.having(q), o = this.having(p);
    for (const y of this.having(x)) if (s.has(y) && o.has(y)) { const [i, j, k] = [x, p, q].map(r => { for (let c = n.start[y]; c < n.start[y + 1]; c++) if (n.P[c] === r) return c; }); if (i < j && j < k || k < j && j < i) a++; else if (j < i && i < k || k < i && i < j) b++; } const v = a > 1 && a >= 2 * b; at.set(key, v); if (a > 5 && !b) (this.sure_ ||= new Set()).add(key); return v;
  }
  /** Where a column leaves the train and is back in it later: No. 1 of the Katy goes from Denison to Waco by Fort Worth, and by Dallas as well. Most of its towns there must lie off the way of the train, which has others between the two: what is on it was misread. A leap of a hundred miles is none of its way: the cars of the Texan from Memphis come into Little Rock, and not from St. Louis. */
  besides(L, { x, cs }, ok) {
    const n = this.n, out = [], at = c => L.findIndex(k => n.P[k.c] === n.P[c] && Math.abs(mod(k.t - n.T[c] + DAY / 2) - DAY / 2) <= 30); for (let i = 1; i < cs.length; i++) {
      if (ok[i] ?? true) continue; let j = i; while (j < cs.length && !ok[j]) j++; const [a, b] = [i - 1, j], [u, v] = [at(cs[a]), j < cs.length ? at(cs[b]) : -1]; i = j; if (!ok[a] || u < 0 || v <= u) continue;
      const own = cs.slice(a + 1, b), on = new Set(L.map(k => n.P[k.c])); if (!(v > 0 && this.crossed(L, u, v, cs, a, b)) && !this.aside(L, u, v, own) && !(v > 0 && !(this.rank(x) & 3) && new Set(own.map(c => n.P[c]).filter(p => !on.has(p))).size > 2)) continue;      // or three that the train has nowhere: from Punta Gorda by Arcadia to Lakeland, and from Sarasota by Tampa
      let l = cs.slice(a, b + 1), kind = 'beside'; const leap = (c, d) => n.miles(n.P[c], n.P[d]) > 100; if (leap(l[0], l[1])) { l = l.slice(1); kind = 'from'; } if (l.length > 1 && leap(l.at(-2), l.at(-1))) { l = l.slice(0, -1); kind = kind === 'from' ? '' : 'to'; } if (kind && l.length > 1) out.push([l, kind]);
    } return out;
  }
  /** Is a column, between two stops that it shares with the train (a and b, its u and v), somewhere before the train has left the first, or still on its way when it is in the second? No. 3307 of the Jersey Central leaves Jersey City at 12:12 by Bayonne, and its cars at 11:56 by Newark, 12:10. An hour may be the clock. */
  crossed(L, u, v, cs, a, b) { const T = this.n.T, off = (s, t) => mod(s - t + DAY / 2) - DAY / 2, late = off(L[u].t, T[cs[a]]), over = off(T[cs[b]], L[v].t); return late > 5 && late < 50 && off(T[cs[a + 1]], T[cs[a]]) < late || over > 5 && over < 50 && off(T[cs[b]], T[cs[b - 1]]) < over; }
  /** Do the stops cs of a column, between two that it shares with the train (its u and v), lie on another way than the train has there: most of them, or three with those of the train off theirs? By Fort Worth, and not by Dallas. */
  aside(L, u, v, cs) {
    const n = this.n, line = l => l.filter((p, i) => p !== l[i - 1]), on = line(L.slice(u, v + 1).filter(k => this.known(k.c)).map(k => n.P[k.c])), own = line(cs.map(c => n.P[c])), off = (ps, way) => ps.filter(p => way.slice(1).every((r, i) => n.miles(way[i], p) + n.miles(p, r) > 1.2 * n.miles(way[i], r) + 10)).length, k = off(own, on);
    return on.length > 2 && (k > .5 * own.length || k > 2 && off(on.slice(1, -1), [on[0], ...own, on.at(-1)]) > .5 * (on.length - 2));
  }
  /** Has a column the towns of two lines, c and d? full: one of a full table, no overview; but: and not the town of this line */
  /** Does a full table of the train go from a to b with three towns or more on the way, and none of them m? Then it does not go by there: the Iroquois comes to Albany along the Hudson, and Chatham is where its cars from Boston call. */
  passes(put, a, m, b) {
    const n = this.n, [p, o, q] = [a, m, b].map(c => n.P[c]), at = this.towns_ ??= new Map(); if (!at.size) for (let x = 0; x < n.printed; x++) { const s = at.get(n.tableOf[x]) || at.set(n.tableOf[x], new Set()).get(n.tableOf[x]); for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) s.add(n.P[c]); }
    return put.some(([{ x }]) => { const s = at.get(n.tableOf[x]); return !(this.rank(x) & 3) && this.having(p).has(x) && this.having(q).has(x) && !s.has(o) && [...s].filter(k => k !== p && k !== q && n.miles(p, k) + n.miles(k, q) < 1.15 * n.miles(p, q)).length > 2; });
  }
  meet(c, d, full, but) {
    const n = this.n, l = this.having(n.P[d]), not = but && this.having(n.P[but]); for (const y of this.having(n.P[c])) if (l.has(y) && !not?.has(y) && !(full && this.rank(y) & 3)) return true; return false;
  }
  /** The first town of a branch is none of the train's, though there is time for it: Meriden 10:15 lies between New Haven and Hartford, and not on the way to New London. Takes it out again. */
  leaves(L, { x, cs }, ok, put) {
    const n = this.n, off = (a, m, b) => (n.miles(n.P[a], n.P[m]) + n.miles(n.P[m], n.P[b])) / Math.max(1, n.miles(n.P[a], n.P[b])), behind = (j, d) => cs.filter((_, k) => ok[k] && (j - k) * d > 0).sort((a, b) => (b - a) * d).filter((c, k, l) => n.P[c] !== n.P[cs[j]] && n.P[c] !== n.P[l[k - 1]]).slice(0, 2); for (const d of [1, -1]) for (;;) {      // behind: the two towns before it in the column, or after it, that the train has
      const j = d > 0 ? ok.lastIndexOf(true) : ok.indexOf(true), c = cs[j], b = cs[j + d], i = j < 0 || b === undefined ? -1 : L.findIndex(k => k.c === c && k.x === x), v = L[i - d], w = L[i + d]; if (i < 0 || !v || !w || [c, b, v.c, w.c].some(c => !this.known(c)) || new Set([c, b, v.c, w.c].map(c => n.P[c])).size < 4) break; const alone = !this.meet(c, w.c) && !!L[i + 2 * d] && behind(j, d).some(o => this.meet(o, w.c)); if (!(alone && this.passes(put, v.c, c, w.c)) && off(v.c, c, b) > off(v.c, c, w.c) - (alone ? 0 : .1)) break; L.splice(i, 1); ok[j] = false;
    }
  }
  /** A town far off the way between two stops of the train, from a column that has nothing near it: Memphis 9:15 between Bismarck and Newport is where other cars of the Sunshine Special begin, and the list of its cars has the two starts in one column. The full tables go without it. */
  stray(L, put) {
    const n = this.n, leap = (c, d) => c < n.start[n.tripOf[c]] || c >= n.start[n.tripOf[c] + 1] || n.miles(n.P[c], n.P[d]) > 100, bare = k => this.rank(k.x) & 3 || leap(k.c - 1, k.c) && leap(k.c + 1, k.c);
    for (let i = 1; i < L.length - 1; i++) {
      const [v, k, w] = [L[i - 1], L[i], L[i + 1]], [a, m, b] = [v, k, w].map(k => n.P[k.c]); if (!bare(k) || ![v, k, w].every(k => this.known(k.c)) || a === m || m === b || n.miles(a, m) + n.miles(m, b) < 1.3 * n.miles(a, b) + 20 || !this.meet(v.c, w.c, true, k.c) || this.meet(v.c, k.c, true) && this.meet(k.c, w.c, true) && n.miles(a, m) + n.miles(m, b) < 1.6 * n.miles(a, b) + 10) continue;
      L.splice(i--, 1); for (const [g, ok] of put) g.cs.forEach((c, j) => { if (c === k.c) ok[j] = false; });
    }
  }
  /** Is the one town only on the one of two lines to a junction, and the other only on the other? New York is a few miles from Brooklyn, but the trains of the Long Island to these meet in Jamaica. */
  other_line(p, q) { this.ids ??= new Map(this.n.places.map(q => [q.label, q.id])); this.forks ??= FORKS.map(([, ...l]) => l.map(t => new Set(t.map(t => this.ids.get(t))))); return this.forks.some(([a, b]) => a.has(p) && b.has(q) || b.has(p) && a.has(q)); }
  /** Of two lines to one junction, where the train always has the first (FORKS with ==), the other is taken out of its columns before they are put together: the train from Portsmouth meets the Camellia at Norlina. -> null, or { parts: the columns without it, rest: what is beside them } */
  feeders(parts) {
    const n = this.n; this.ids ??= new Map(n.places.map(q => [q.label, q.id])); for (const fork of FORKS) {
      if (!fork.first || !parts.some(g => n.operator(g.x) === fork[0])) continue; const [a, b] = fork.slice(1).map(l => new Set(l.map(t => this.ids.get(t)))), on = s => parts.some(g => g.cs.some(c => s.has(n.P[c]))); const both = on(a), amid = g => { const at = g.cs.map(c => b.has(n.P[c])); return at.includes(true) && !at[0] && !at.at(-1); }; if (!on(b) || !both && !parts.some(amid)) continue;      // Norfolk is the end of its line: between Raleigh and Wilmington a list has it for those who change
      const rest = [], left = []; for (const g of parts) {
        const at = g.cs.map(c => b.has(n.P[c])), i = at.indexOf(true), j = at.lastIndexOf(true), cs = g.cs; if (i < 0 || !both && !amid(g)) { left.push(g); continue; } const first = amid(g) ? n.miles(n.P[cs[j]], n.P[cs[j + 1]]) < n.miles(n.P[cs[i - 1]], n.P[cs[i]]) : i < cs.length - 1 - j; let l = first ? cs.slice(0, j + 2) : cs.slice(i && i - 1);      // with the junction; what is not on either line before it stays where it is
        const own = first ? cs.slice(0, i) : cs.slice(j + 1), main = first ? cs.slice(n.P[cs[j + 1]] === n.P[cs[j + 2]] ? j + 2 : j + 1) : cs.slice(0, i > 1 && n.P[cs[i - 1]] === n.P[cs[i - 2]] ? i - 1 : i), stay = both && own.length < 2 ? main : first ? own.concat(main) : main.concat(own); l = first ? l.slice(i) : l.slice(0, j - (i && i - 1) + 1);
        if (stay.length > 1) left.push({ ...g, cs: stay }); if (new Set(l.map(c => n.P[c])).size > 1) rest.push([g, l, stay.length > 1 ? first ? 'from' : 'to' : undefined]);
      } return left.length ? { parts: left, rest } : null;
    } return null;
  }
  /** Of two lines to one junction (FORKS) the train keeps the one where it has more stops; the other is a branch that comes in there, or leaves. */
  forked(L, put) {
    const n = this.n, own = new Set([...L.map(k => k.x), put[0]?.[0].x].filter(x => x !== undefined).map(x => n.operator(x))); for (const fork of FORKS) { const [firm, ...sides] = fork; if (fork.first || !own.has(firm)) continue;
      const [a, b] = sides.map(l => { const at = new Set(l.map(t => this.ids.get(t))); return L.filter(k => at.has(n.P[k.c])); }); if (!a.length || !b.length) continue; const out = new Set(b.length > a.length ? a : b), towns = new Set([...out].map(k => n.P[k.c])), i = L.findIndex(k => out.has(k)), first = i < L.length - 1 - L.findLastIndex(k => out.has(k));
      L.splice(0, L.length, ...L.filter(k => !out.has(k))); for (const [g, ok] of put) g.cs.forEach((c, j) => { if (ok[j] && towns.has(n.P[c])) ok[j] = first ? undefined : null; });
    }
  }
  /**
   * A column may print two starts one above the other: Chicago 1:00, Milwaukee 2:15, Madison 2:00, Portage 3:47. Where the clock goes back, or no train could be so fast and hardly any goes that way (Providence 6:55, Springfield 7:40), one of the two is the train, and the other the cars that join it, or leave it, at the nearest town where that can be.
   * -> [the stops of the train, and then [stops, 'from' or 'to'] for each part beside it]
   */
  strands(cs, x) {
    const n = this.n, side = [], both = (a, b) => { const [p, q] = this.calling([n.P[cs[a]], n.P[cs[b]]], x); const m = new Set(); for (const o of p || []) if (q?.has(o)) m.add(n.tableOf[o]); return m.size; }; for (let i = 1; i < cs.length; i++) {
      const t = [0]; for (let k = 1; k < cs.length; k++) t.push(t[k - 1] + mod(this.clock(cs[k], n.T[cs[k]]) - this.clock(cs[k - 1], n.T[cs[k - 1]]) + 180) - 180); const far = n.miles(n.P[cs[i - 1]], n.P[cs[i]]), slack = n.P[cs[i]] !== n.P[cs[i - 1]] && sameClock(n.places[n.P[cs[i]]].state, n.places[n.P[cs[i - 1]]].state, far) ? 5 : 65, d = t[i] - t[i - 1]; if (d >= -slack && !(d >= 0 && far > 40 && far > 1.2 * (d + slack) && both(i - 1, i) < 4 && Math.max(i + 1 < cs.length ? both(i - 1, i + 1) : 0, i > 1 ? both(i - 2, i) : 0) > 3 * both(i - 1, i))) continue;
      const runs = (a, b) => n.P[cs[a]] === n.P[cs[b]] ? t[b] >= t[a] : t[b] > t[a] && n.miles(n.P[cs[a]], n.P[cs[b]]) <= 1.25 * (t[b] - t[a] + 5); let j = i, k = i - 1; while (j < cs.length && !runs(i - 1, j)) j++; while (k >= 0 && !runs(k, i)) k--;
      if (j < cs.length && (k < 0 || j - i < i - 1 - k || j - i === i - 1 - k && (d < 0 || both(i - 1, j) >= both(k, i)))) { if (j > i) side.push([cs.slice(i, j + 1), 'from']); cs = [...cs.slice(0, i), ...cs.slice(j)]; } else if (k >= 0) { if (k < i - 1) side.push([cs.slice(k, i), 'to']); cs = [...cs.slice(0, k + 1), ...cs.slice(i)]; i = k + 1; }
    } return [cs, side];
  }
  /** The parts that lie beside a train, those together that are one: they have a town at the same minute besides the one where they leave the train. New York to Hoboken and Waverly to Buffalo are two. */
  bundles(rest) {
    const n = this.n, near = (a, b) => n.P[a] === n.P[b] && Math.abs(mod(n.T[a] - n.T[b] + DAY / 2) - DAY / 2) <= 5, out = []; for (const r of rest) {
      const own = r[2] === 'from' ? r[1].slice(0, -1) : r[2] === 'to' ? r[1].slice(1) : r[2] ? r[1].slice(1, -1) : r[1], hit = out.filter(b => b.kind === r[2] && (!r[2] || own.some(c => b.own.some(d => near(c, d))))); const b = { kind: r[2], own: own.concat(...hit.map(h => h.own)), all: [r].concat(...hit.map(h => h.all)) }; for (const h of hit) out.splice(out.indexOf(h), 1); out.push(b);
    }
    // what has no town with the train goes on from a part that has: the Idahoan leaves the Utahn in Green River, and the next page has it from Mountain Home
    const loose = out.find(b => !b.kind); if (loose) for (const b of out.slice()) if (b.kind && b.own.some(c => loose.own.some(d => near(c, d)))) { loose.all.push(...b.all); out.splice(out.indexOf(b), 1); } return out.map(b => b.all);
  }
  /** What is printed as one train and does not go one way is several that share its number: the cars of No. 18 for Lewistown leave it in Harlowton. Each gets the stretches of the columns that go its way. */
  /** The parts of the columns that print train z, each with its stops, what stands beside them, and the stops where a column goes over to another train. */
  partsOf(z) {
    const n = this.n; const by = new Map(); for (const g of this.cols[z]) {
      const cs = by.get(g.x) || by.set(g.x, []).get(g.x), l = this.legs[g.x], i = l.indexOf(g), far = [l[i - 1], l[i + 1]].map((h, e) => h && h.z !== z && g.b - g.a > 1 && n.miles(...(e ? [g.b - 1, g.b] : [g.a, g.a + 1]).map(c => n.P[c])) > 250 && this.strange(z, n.P[e ? g.b : g.a]) && h[e ? 'a' : 'b'] === g[e ? 'b' : 'a']);
      for (let c = g.a; c <= g.b; c++) if (this.known(c) && cs.at(-1) !== c && !(far[0] && c === g.a) && !(far[1] && c === g.b)) cs.push(c);
    }
    const side = [], parts = [...by].filter(([, cs]) => cs.length).map(([x, l]) => { const [cs, beside] = n.isTrain(x) ? this.strands(l, x) : [l, []]; for (const [s, kind] of beside) side.push([{ x }, s, kind]); return { x, cs }; }); if (!parts.length) return { by };
    const gates = [[], []]; for (const x of by.keys()) this.legs[x].forEach((g, i, l) => { if (g.z === z) for (const [k, h, c] of [[0, l[i - 1], g.a], [1, l[i + 1], g.b]]) if (h && this.of[h.z] !== this.of[z]) gates[k].push([x, c]); });
    // a column that leaves out Pittsburgh, where 25 becomes 363, says so in Harrisburg: the train begins where the others have its start
    for (const g of parts) for (const [e, d] of [[0, 1], [-1, -2]]) {
      const c = g.cs.at(e), b = g.cs.at(d), long = o => e ? mod(n.T[o] - n.T[b]) : mod(n.T[b] - n.T[o]); if (g.cs.length < 3 || !gates[-e].some(([x, k]) => x === g.x && k === c)) continue; const others = parts.filter(q => q !== g && q.cs.some(k => n.P[k] === n.P[b]));
      if (others.length && !others.some(q => q.cs.some(k => n.P[k] === n.P[c])) && others.some(q => long(q.cs.at(e)) < long(c))) e ? g.cs.pop() : g.cs.shift();
    } return { by, side, parts, gates };
  }
  /** The train of the same company and name with the number beside its own, which is the one the other way. */
  mate(z) {
    const name = z => { const m = new Map(); for (const { x } of this.cols[z]) if (this.n.title(x)) m.set(this.n.title(x), (m.get(this.n.title(x)) || 0) + 1); return [...m].sort((a, b) => b[1] - a[1])[0]?.[0]; }, own = name(z); if (!own) return -1;
    this.byNumber ??= this.of.reduce((m, l, z) => { for (const [o, no] of l) { const k = `${o} ${no}`; (m.get(k) || m.set(k, []).get(k)).push(z); } return m; }, new Map());
    return this.of[z].flatMap(([o, no]) => /^\d+$/.test(no) ? [+no + (no % 2 ? 1 : -1), +no + (no % 2 ? -1 : 1)].flatMap(k => this.byNumber.get(`${o} ${k}`) || []) : []).find(y => y !== z && this.cols[y].length && name(y) === own) ?? -1;
  }
  /** The towns of a train of several numbers without those that the full tables have only under more than one, if there is one that it has alone: No. 10 of the Central of Georgia goes to Albany, and 10-4 are its cars for Savannah. */
  clean(z, parts) {
    if (this.of[z].length < 2 || !this.n.isTrain(parts[0].x)) return; const all = new Set(parts.flatMap(g => g.cs.map(c => this.n.P[c]))), full = parts.filter(g => !(this.rank(g.x) & 3) && this.n.figures(g.x).length), alone = full.filter(g => this.n.figures(g.x).length === 1);
    if (new Set(alone.map(g => this.n.figures(g.x)[0])).size !== 1) return; const own = new Set(alone.flatMap(g => g.cs.map(c => this.n.P[c]))); // what comes before its first town or after its last goes on from there, and is no other way: 1-3-11 from Cheyenne to Mountain Home, and 11 beyond
    const P = this.n.P, more = full.filter(g => !alone.includes(g)).map(g => g.cs), kept = new Set(own), goes = (c, d) => alone.some(({ cs }) => { const i = cs.findIndex(k => P[k] === P[c]); return i >= 0 && cs[i + d] !== undefined; });
    for (const cs of more) for (const l of [cs, cs.slice().reverse()]) { const i = l.findLastIndex(c => own.has(P[c])); if (i >= 0 && !goes(l[i], l === cs ? 1 : -1)) for (const c of l.slice(i + 1)) kept.add(P[c]); }
    for (let k = -1; k < kept.size;) { k = kept.size; for (const cs of more) if (!cs.some(c => own.has(P[c])) && cs.some(c => kept.has(P[c]))) for (const c of cs) kept.add(P[c]); }
    for (const c of more.flat()) if (!kept.has(P[c])) all.delete(P[c]); return all;
  }
  /** The towns to go by where a train has two ways: those under its own number alone, there or back, or those of the one the other way, if that is put together already, or if it would have to go another way than it does for this one. */
  along(z, parts, gates) {
    const y = this.mate(z), towns = l => l && new Set(l.map(k => this.n.P[k.c])), o = y < 0 ? {} : this.partsOf(y), own = this.clean(z, parts) || o.parts && this.clean(y, o.parts); if (own || !o.parts) return own; if (this.lines.has(y)) return towns(this.lines.get(y));
    const off = (a, b) => [...a].filter(p => !b.has(p)).length + [...b].filter(p => !a.has(p)).length, one = towns(this.way(parts, gates)), two = towns(this.way(o.parts, o.gates)); if (!one || !two || off(one, two) < 2) return;
    return off(towns(this.way(parts, gates, two)), two) < off(one, towns(this.way(o.parts, o.gates, one))) ? two : undefined;
  }
  split() {
    const n = this.n, trains = this.cols.length; for (let z = 0; z < this.cols.length; z++) {
      if (!this.cols[z].length) continue; const { by, side, parts, gates } = this.partsOf(z); if (!parts) { this.lines.set(z, this.cols[z].flatMap(g => { const l = []; for (let c = g.a; c <= g.b; c++) l.push({ c, t: n.T[c], x: g.x }); return l; })); continue; }
      let { L, rest } = this.weave(parts, gates, z < trains, this.along(z, parts, gates)); if (L.length < 2 && z >= trains && parts.length < 2) { L = parts[0].cs.map(c => ({ c, t: n.T[c], x: parts[0].x })); rest = []; }      // one column by itself, that was taken apart already, is its own line, or it would be split off as itself without end: 146-46 from Lexington to Cincinnati
      this.lines.set(z, this.stations(L, z)); const more = this.bundles(rest.concat(side)); if (!more.length) continue; const first = this.of.length;
      for (const bundle of more) {
        const y = this.of.length; this.of.push(this.of[z]); this.cols.push([]);      // it is taken apart in its turn, if it goes several ways itself
        for (const [{ x }, cs] of bundle) {
          const l = this.legs[x], out = []; for (const g of l) { const a = Math.max(g.a, cs[0]), b = Math.min(g.b, cs.at(-1)); if (g.z !== z || a >= b && !(g.a === g.b && a === b)) { out.push(g); continue; } if (g.a < a) out.push({ ...g, b: a }); out.push({ ...g, a, b, z: y }); if (g.b > b) out.push({ ...g, a: b }); }
          this.legs[x] = out;
        }
      }
      this.cols[z] = []; for (const x of by.keys()) for (const g of this.legs[x]) if (g.z === z || g.z >= first) this.cols[g.z].push(g);
    }
  }
  /** The line L of train z from the first of the stations that its column has in the city where it sets out, to the last one in that where it ends: the City of New Orleans leaves Central Station at 8:00, and 63rd Street at 8:10. */
  stations(L, z) {
    const n = this.n; for (const e of [-1, 1]) for (let k; (k = L.at(e < 0 ? 0 : -1)); ) {
      const c = k.c + e, w = n.T[c] - n.T[k.c]; if (n.P[c] !== n.P[k.c] || !(w * e > 0 && w * e <= 30) || !this.cols[z].some(g => g.x === k.x && g.a <= c && c <= g.b)) break; L[e < 0 ? 'unshift' : 'push']({ c, t: k.t + w, x: k.x });
    } return L;
  }
  line(z) { return this.lines.get(z) || []; }
  tips(z) { const l = this.line(z).filter(k => this.known(k.c)); return l.length ? [this.n.P[l[0].c], this.n.P[l.at(-1).c]] : [-1, -1]; }
  /** Where a column changes from one train to the next: { p, wait } when both are in the same town. */
  change(g, h) {
    const n = this.n, p = n.P[g.b]; if (p < 0 || n.P[h.a] !== p || g.z !== h.z && this.across(g.z, h.z, p)) return null; let a = g.b, b = h.a; while (a > g.a && n.P[a - 1] === p) a--; while (b < h.b && n.P[b + 1] === p) b++; return { p, wait: g.x === h.x ? n.T[b] - n.T[a] : mod(n.T[b] - n.T[a]) };
  }
  /** Are the two in a town at stations that no cars go between (stations.txt)? No. 75 of the New Haven comes to Grand Central at 2:00 PM, and what a table has below it from New York at 2:10 is the Colonial, in Pennsylvania Station. */
  across(y, z, p) {
    const n = this.n, only = n.split.get(p); if (!only) return false; const [A, B] = [y, z].map(t => new Set(this.line(t).filter(k => n.P[k.c] === p && n.stn[k.c] >= 0).map(k => n.stn[k.c])));
    return A.size > 0 && B.size > 0 && ![...A].some(s => B.has(s)) && (!only.size || [A, B].some(l => [...l].some(s => only.has(s))));
  }
  /** Does train z go back to where y has come from? Then it is the return, though it has the name. */
  turns(y, z) {
    const n = this.n, on = v => new Set(this.line(v).map(k => n.P[k.c])), [[a, p], [q, b]] = [this.tips(y), this.tips(z)]; if (on(y).has(b) || on(z).has(a)) return true;
    // No. 21 from Louisville to Corbin, and No. 24 that goes back from there by the same towns
    const at = new Map(); this.line(y).forEach((k, i) => at.set(n.P[k.c], i)); const back = [...on(z)].filter(p => p !== q && at.has(p)).map(p => at.get(p)); if (back.length > 1 && back.every((i, j) => !j || i < back[j - 1])) return true;
    // a list of cars has nothing between Jacksonville and Tampa, where No. 107 comes at 1:40, and No. 108 goes back by Wildwood at 2:00: that is nearer to New York by most of its way
    return n.miles(q, b) > 40 && n.miles(a, b) < n.miles(a, p) - .6 * n.miles(q, b) || n.miles(a, p) + n.miles(q, b) > 2.5 * n.miles(a, b) + 60;      // from Pittsburgh to St. Louis, and on to New York
  }
  /** Do y and z share a stop or two around town p, one to its end and the other from its start? No. 44 of the Burlington begins in Minneapolis, and takes the cars of No. 2 of the Great Northern in St. Paul, where that one ends. */
  overlap(y, z, p) {
    const n = this.n, [l, m] = [y, z].map(v => this.line(v).filter(k => this.known(k.c))), i = l.findLastIndex(k => n.P[k.c] === p), j = m.findIndex(k => n.P[k.c] === p); if (i < 0 || j < 0) return false;
    const has = (l, q) => l.some(k => n.P[k.c] === n.P[q.c]), near = (q, k) => Math.abs(q.t - k.t) <= 60 && (n.miles(p, n.P[q.c]) ?? 99) <= 30; return near(l.at(-1), l[i]) && near(m[0], m[j]) && l.slice(i + 1).every(q => has(m, q)) && m.slice(0, j).every(q => has(l, q));
  }
  /** What goes on without a change: next[z] and prev[z]; at[z]: the town where it does, when z begins before it or the other goes on beyond. */
  chains() {
    const n = this.n, edges = new Map(); this.next = new Map(); this.prev = new Map(); this.at = new Map(); this.tails = [];
    // the minutes between coming and going; where the clock changes a train may leave before it comes: the Colorado Eagle is in Hoisington at 2:07, and goes at 1:15
    const pause = (b, a) => { const w = mod(this.clock(a.c, n.T[a.c]) - this.clock(b.c, n.T[b.c])); return n.P[b.c] === n.P[a.c] && w >= DAY - 60 ? w - DAY + 60 : w; };
    // a full table prints the two in one heading: No. 3 of the Union Pacific goes on from Cheyenne as 13-3
    const dash = (x, y, z) => { const o = n.operator(x), f = n.figures(x), has = z => this.of[z].some(([p, v]) => p === o && f.includes(v)); return f.length > 1 && n.isTrain(x) && !this.rank(x) && has(y) && has(z); };
    for (const l of this.ways) for (let i = 1; i < l.length; i++) { const y = l[i - 1].z, z = l[i].z, e = this.change(l[i - 1], l[i]); if (!e || y === z) continue; const k = y + ' ' + z + ' ' + e.p, o = edges.get(k) || edges.set(k, { y, z, p: e.p, wait: e.wait, k: 0, one: false, dash: false }).get(k); o.k++; o.dash ||= dash(l[i].x, y, z); o.wait = Math.min(o.wait, e.wait); o.one ||= !this.rank(l[i].x) && (!this.of[y].length || !this.of[z].length); }
    // two trains one below the other, and nothing but the gap between them: the day train is in St. Petersburg at 7:50, the next one leaves Jacksonville at 11
    const gap = new Set(), like_ = (k, q) => n.P[k.c] === n.P[q.c] && !mod(n.T[k.c] - n.T[q.c]); for (const l of this.ways) for (let i = 1; i < l.length - 1; i++) { const [g, { z, x }, h] = l.slice(i - 1, i + 2), m = this.line(z); if (n.isTrain(x) && !this.of[z].length && m.length === 2 && g.z !== h.z && this.of[g.z].length && this.of[h.z].length && like_(this.line(g.z).at(-1), m[0]) && like_(this.line(h.z)[0], m[1])) gap.add(z); }
    // a column shows both as one train with one name, but neither has a stop where it is handed over: the Texas Special is the Frisco's to Monett and the Katy's from Muskogee. Or a summary has printed the one on over the way of the other: the Katy's from San Antonio to St. Louis. It ends where the other begins
    for (const l of this.ways) for (let i = 1; i < l.length; i++) {
      const [g, h] = [l[i - 1], l[i]], y = g.z, z = h.z, t = this.titles[y]; if (y === z || !t || t !== this.titles[z] || !n.isTrain(h.x) || this.companies(y).some(o => this.companies(z).includes(o))) continue; const [u, v] = [y, z].map(w => this.line(w).filter(k => this.known(k.c))), like = (k, q) => n.P[k.c] === n.P[q.c] && Math.abs(mod(k.t - q.t + DAY / 2) - DAY / 2) <= 5;
      const b = u.findLast(q => !v.some(k => like(k, q))), a = v[0]; if (!a || !b || n.P[a.c] === n.P[b.c] || v.some(k => n.P[k.c] === n.P[u[0].c]) || TERMINALS.get(t)?.some(T => this.near(n.P[a.c], T))) continue; const day = (m, from, to, d) => { for (let c = from; c !== to + d; c += d) { const k = m.find(k => like(k, { c, t: n.T[c] })); if (k) return n.T[c] - k.t; } }, [e, f] = [day(u, g.b, g.a, -1), day(v, h.a, h.b, 1)]; if (e === undefined || f === undefined) continue;
      const p = n.P[b.c], q = n.P[a.c], far = n.miles(p, q) ?? 999, wait = this.clock(a.c, a.t + f) - this.clock(b.c, b.t + e), k = y + ' ' + z + ' ' + p; if (wait >= far * .8 && wait <= 2 * far + 60 && !edges.has(k)) edges.set(k, { y, z, p, q, wait, k: 0, far, cut: b !== u.at(-1) });
    }
    const one = e => { const [l, m] = [this.of[e.y], this.of[e.z]], like = ([o, v], [p, w]) => o === p && v === w; return l.length && m.length && like(l[0], m[0]) ? 2 : +l.some(a => m.some(b => like(a, b))); };      // 2: it is the first number of both. No. 60 to Halifax is the train from Montreal; No. 14 from St. John only joins it
    // the same name on the next railroad, though no table shows both: the Seminole comes to Fulton at 7:16, and goes on from there at 7:26
    const named = new Map(); this.titles.forEach((t, z) => { const l = t && this.cols[z].length && n.isTrain(this.cols[z][0].x) ? this.line(z).filter(k => this.known(k.c)) : []; if (l.length) (named.get(t) || named.set(t, []).get(t)).push({ z, a: l[0], b: l.at(-1) }); });
    // be it that the tables of the two railroads end some towns apart: the Carolina Special is No. 28 to Oak Dale at 3:50 and No. 27 from Harriman at 5:05. Farther where it has one number, and no longer train has a part in either, whose branches they are: the Empire Builder leaves Spokane at 11:30 in one table and Troy at 2:55 in the next
    const meet = (u, v) => this.line(u).some(k => this.known(k.c) && this.line(v).some(q => n.P[q.c] === n.P[k.c]));
    const straight = (y, z, far) => { const [[a, p], [q, b]] = [this.tips(y), this.tips(z)]; return n.miles(a, b) > .7 * (n.miles(a, p) + far + n.miles(q, b)); };
    // a summary may have the train whole, and no company: the Flamingo of the Central of Georgia waits in Albany from 2:25 to 4:20 for the cars from Chicago, and goes on with them
    const whole = (l, p, q, ...zs) => l.filter(({ z: o }) => !this.of[o].length && !zs.includes(o) && zs.every(z => this.line(o).some(k => n.P[k.c] !== p && n.P[k.c] !== q && this.line(z).some(m => n.P[m.c] === n.P[k.c] && Math.abs(mod(m.t - k.t + DAY / 2) - DAY / 2) <= 5)))).length;
    for (const l of named.values()) for (const { z: y, b } of l) for (const { z, a } of l) {
      const p = n.P[b.c], q = n.P[a.c], far = p === q ? 0 : n.miles(p, q) ?? 999, wait = pause(b, a), k = y + ' ' + z + ' ' + p, s = y !== z && far <= 200 && wait <= 240 + 1.5 * far ? whole(l, p, q, y, z) : 0; if (y !== z && far <= 200 && wait <= (s ? 240 : 90) + 1.5 * far && wait >= far * .8 && !edges.has(k) && (far <= 30 || one({ y, z }) && wait <= 30 + 1.8 * far && straight(y, z, far) && !l.some(({ z: o }) => o !== y && o !== z && one({ y: o, z }) && this.line(o).length > Math.min(this.line(y).length, this.line(z).length) && (meet(o, y) || meet(o, z))))) edges.set(k, { y, z, p, q, wait, k: s, far });
    }
    // and the same company and number, whatever the tables call it: No. 11 of the Missouri Pacific is printed from St. Louis to Kansas City, from there to Hoisington, and on to Pueblo
    const same = new Map(); this.of.forEach((l, z) => { const m = this.cols[z].length && n.isTrain(this.cols[z][0].x) ? this.line(z).filter(k => this.known(k.c)) : []; if (m.length) for (const t of l) { const k = t.join('|'); (same.get(k) || same.set(k, []).get(k)).push({ z, a: m[0], b: m.at(-1) }); } });
    for (const l of same.values()) if (l.length < 13) for (const { z: y, b } of l) for (const { z, a } of l) { const p = n.P[b.c], wait = pause(b, a), k = y + ' ' + z + ' ' + p; if (y !== z && p === n.P[a.c] && wait <= 240 && !edges.has(k)) edges.set(k, { y, z, p, wait, k: 0 }); }
    // be it that another table goes on for a town or two with what connects there: a column shows No. 60 of the Canadian National from Montreal and on to Halifax, a second one has St. John under Moncton, 7:15
    for (const e of edges.values()) {
      const [s, t] = [this.titles[e.y], this.titles[e.z]]; if (!e.k || one(e) < 2 || !(s || t) || s && t && s !== t) continue; const [u, v] = [e.y, e.z].map(w => this.line(w).filter(k => this.known(k.c))), towns = l => new Set(l.map(k => n.P[k.c])), on = towns(v), i = u.findLastIndex(k => n.P[k.c] === e.p), j = v.findIndex(k => n.P[k.c] === e.p); if (i < 0 || j < 0 || [...towns(u)].some(p => p !== e.p && on.has(p))) continue;
      const past = towns(u.slice(i + 1)).size, ahead = towns(v.slice(0, j)).size; if (!past !== !ahead && past + ahead < 3 && (past ? v.length - 1 - j : i) > 6 * (past + ahead) && pause(u[i], v[j]) <= 90) e.cut = e.tails = true;
    }
    // No. 22 from Los Angeles goes on as No. 22 from Williams before it is No. 21 to Phoenix, which has the same name
    // cars that no table gives a company do not take the place of the train itself, which has the number and passes there: the Havana Special of the Florida East Coast comes from New York as No. 75, though a table shows it with cars from Atlanta
    // nor does the piece of a summary take the place of the train that has all its stops, and more: No. 408 brings the cars of the City of Portland from Seattle
    const inside = (u, o, p) => { const [l, m] = [u, o].map(z => this.line(z).filter(k => this.known(k.c))); return this.titles[u] === this.titles[o] && l.length < m.length && l.every(k => n.P[k.c] === p || m.some(q => n.P[q.c] === n.P[k.c] && Math.abs(mod(q.t - k.t + DAY / 2) - DAY / 2) <= 5)); };
    const itself = (u, v, p, back) => this.titles[v] && (named.get(this.titles[v]) || []).some(({ z: o }) => o !== u && o !== v && this.of[o].length && (this.of[u].length ? inside(u, o, p) || !one({ y: u, z: v }) && one({ y: o, z: v }) && this.companies(u).some(f => this.companies(v).includes(f)) : this.numbers(o).some(k => this.numbers(v).includes(k))) && this.line(o).some(k => n.P[k.c] === p && (l => (back ? pause(l, k) : pause(k, l)) <= 120)(this.line(v).at(back ? -1 : 0))));
    // nor does No. 5 of the Katy, which meets No. 25 in Parsons, go on as the part of that one for Oklahoma City
    const both = e => [...edges.values()].some(o => o !== e && o.k && o.p === e.p && this.titles[o.y] === this.titles[e.y] && this.titles[o.z] === this.titles[e.y]);      // a column shows the other way through: the Alamo waits in Houston both ways, the Mercuries of Cleveland and of Chicago only meet in Detroit
    for (const e of [...edges.values()].sort((a, b) => (a.far > 30) - (b.far > 30) || one(b) - one(a) || b.k - a.k || (a.far || 0) - (b.far || 0) || a.wait - b.wait)) {
      if (this.next.has(e.y) || this.prev.has(e.z) || gap.has(e.y) || gap.has(e.z) || itself(e.y, e.z, e.q ?? e.p, 0) || itself(e.z, e.y, e.p, 1)) continue; const ends = this.tips(e.y)[1] === e.p && this.tips(e.z)[0] === (e.q ?? e.p) || e.cut; if (!ends && !(e.k && this.overlap(e.y, e.z, e.p))) continue; const train = n.isTrain(this.cols[e.y][0].x), [s, t] = [this.titles[e.y], this.titles[e.z]]; if (train && !(this.days(e.y) & this.days(e.z)) && this.days(e.y) && this.days(e.z)) continue;
      const on_ = s ? e.z : e.y, own_ = !s !== !t && one(e) && new Set(this.line(on_).filter(k => this.known(k.c)).map(k => n.P[k.c])).size > 4 && n.places[e.p].label !== 'Chicago, IL' && this.cols[on_].some(g => !this.rank(g.x) && n.figures(g.x).length === 1 && g.b - g.a > 3), past = !s !== !t && !own_ && TERMINALS.get(s || t)?.some(T => this.near(s ? e.p : e.q ?? e.p, T)) && TERMINALS.get(s || t).length === 2;      // the Midnight Limited begins in Kansas City, wherever its cars come from; but No. 21 of the Missouri Pacific is the Sunshine Special to San Antonio, and goes on to Laredo as No. 21
      const T = s && s === t && e.k && TERMINALS.get(s), rests = T?.length === 2 && [T, T.slice().reverse()].some(([a, b]) => this.near(this.tips(e.y)[0], a) && this.near(this.tips(e.z)[1], b));      // the Sioux from Rapid City is in Sioux Falls from 10:45 to 4:05
      const odd = z => new Set(this.of[z].map(([o, no]) => o + ' ' + parseInt(no) % 2)), out = odd(e.y), on = odd(e.z), back = !e.k && !one(e) && this.companies(e.y).some(o => this.companies(e.z).includes(o)) && ![...out].some(k => on.has(k));      // No. 1 of the Bangor & Aroostook is in Fort Kent at 2:35, and No. 8, the Potatoland Special back, leaves there at 3:15
      const goes = train ? !back && !past && (e.cut || rests || !this.turns(e.y, e.z)) && e.wait <= ((rests ? 420 : e.dash || s && s === t && (e.k || one(e) && both(e)) ? 240 : 90) + 1.5 * (e.far || 0)) && (s && s === t || ends && !(s && t) && (e.one || e.dash || one(e)) || !(s && t) && n.places[e.p].label !== 'Chicago, IL' && this.numbers(e.y).some(v => this.numbers(e.z).includes(v))) : e.wait <= 45 && this.companies(e.y).every(o => !this.of[e.z].length || this.companies(e.z).includes(o)); if (!goes) continue;
      let z = e.y; while (this.prev.has(z)) z = this.prev.get(z); if (z === e.z || !train && !ends) continue; this.next.set(e.y, e.z); this.prev.set(e.z, e.y); if (!ends || e.cut) this.at.set(e.z, e.p); if (e.tails) this.tails.push(e);
    }
  }
  chain(z) { while (this.prev.has(z)) z = this.prev.get(z); const l = [z]; while (this.next.has(z)) l.push(z = this.next.get(z)); return l; }
  /** Calls of `more` behind those of L, on the same calendar; the town where they meet is there with both its times, though the one table may print when the train leaves it and the other when it comes. */
  behind(L, more) {
    const n = this.n, u = L.filter(k => this.known(k.c)), v = more.filter(k => this.known(k.c)), late = (b, a) => mod(this.clock(b.c, b.t) - this.clock(a.c, a.t)); let a = u.at(-1), b = v[0]; if (!a || !b) return L.concat(more);
    // in Burnsville Junction from 12:38 to 1:10, and the part for Charleston is in Hyers at 12:54: it does not wait for the train
    if (n.P[a.c] !== n.P[b.c]) { const o = u.at(-2); if (o && n.P[o.c] === n.P[a.c] && late(b, a) > late(b, o) + DAY / 2) { L = L.slice(0, L.indexOf(o) + 1); a = o; } }
    const p = n.P[a.c], one = p === n.P[b.c], early = one ? 180 : 5, gap = mod(this.clock(b.c, b.t) - this.clock(a.c, a.t) + early) - early, d = Math.round((this.clock(a.c, a.t) + gap - this.clock(b.c, b.t)) / DAY) * DAY, l = more.map(k => ({ ...k, t: k.t + d }));
    if (!one) return L.concat(l); let i = L.indexOf(a), j = more.indexOf(b); while (i > 0 && n.P[L[i - 1].c] === p) i--; while (j < l.length - 1 && n.P[l[j + 1].c] === p) j++;
    const here = [...L.slice(i), ...l.slice(0, j + 1)].filter(k => n.P[k.c] === p).sort((u, v) => u.t - v.t), at = []; for (const k of here) { const s = n.stn[k.c], g = at.at(-1); if (g && (s < 0 || g.s < 0 || g.s === s)) { g.l.push(k); if (s >= 0) g.s = s; } else at.push({ s, l: [k] }); }      // at each of its stations there: 125th Street, and Grand Central until the cars go on
    // but where no cars go from one station to another (stations.txt) it is only at its own: the Silver Star is at Main Street in Richmond at 10:55, and the Vacationer, which goes to Washington as well, at Broad Street from 10:50 to 11:00
    const own = n.stn[a.c], only = n.split.get(p), away = g => g.s >= 0 && g.s !== own && (!only.size || only.has(own) || only.has(g.s)); if (only && own >= 0 && at.some(g => away(g) && g.l.some(k => l.includes(k) && k.t < a.t))) at.splice(0, at.length, ...at.filter(g => !away(g)));
    return [...L.slice(0, i), ...at.flatMap(({ l }) => l[0].t === l.at(-1).t ? l.slice(0, 1) : [l[0], l.at(-1)]), ...l.slice(j + 1)];
  }
  /** The stops of a train from town p to town q (-1: from its start, or to its end). */
  part(z, p, q) { const l = this.line(z), n = this.n, i = p < 0 ? 0 : l.findIndex(k => n.P[k.c] === p), j = q < 0 ? l.length - 1 : l.findLastIndex(k => n.P[k.c] === q); return i < 0 || j <= i ? null : l.slice(i, j + 1); }
  /** The ride of a column over these legs, with every stop its trains make. */
  ride(legs) { const n = this.n; return legs.reduce((L, g) => { const own = []; for (let c = g.a; c <= g.b; c++) own.push({ c, t: n.T[c], x: g.x }); return L.length ? this.behind(L, this.part(g.z, n.P[g.a], n.P[g.b]) || own) : this.part(g.z, n.P[g.a], n.P[g.b]) || own; }, []); }
  /**
   * One train that was put together twice: of two with one name, or of one company and number, that are in most of the towns they share at the same minutes, the smaller is a part of the other (s.same), and so are its tables. What it has beyond the other is a
   * branch of that one. Where another company takes it on, only that part is left of it, a train of its own, and either has the other as through cars: the Empire Builder of the Spokane, Portland & Seattle. -> the runs of the branches: [{ o, run }]
   */
  fold(S, root, main, full) {
    const n = this.n, by = new Map(), out = [], keys = s => new Set([s.title, ...s.zs.flatMap(z => this.of[z].map(t => t.join('|')))]), days = s => s.zs.flatMap(z => this.cols[z]).reduce((m, g) => m | (n.dayName(g.x) === 'Not given' ? 127 : n.dayList[n.days[g.x]][1]), 0);
    const firms = (s, p) => new Set(s.zs.filter(z => p === undefined || this.line(z).some(k => n.P[k.c] === p)).flatMap(z => this.companies(z))), nos = s => new Set(s.zs.flatMap(z => this.numbers(z))), at = l => { const m = new Map(); for (const k of l) if (this.known(k.c)) (m.get(n.P[k.c]) || m.set(n.P[k.c], []).get(n.P[k.c])).push(k.t); return m; };
    const off = (t, u) => mod(t - u + DAY / 2) - DAY / 2, whole = s => { const T = TERMINALS.get(s.title), l = T?.length === 2 && this.tips(s.zs[0])[0] >= 0 ? [this.tips(s.zs[0])[0], this.tips(s.zs.at(-1))[1]] : null; return +!!(l && [T, T.slice().reverse()].some(([a, b]) => this.near(l[0], a) && this.near(l[1], b))); };
    const list = S.filter(s => s.train).sort((a, b) => whole(a) - whole(b) || a.size - b.size); list.forEach((s, i) => { s.at = i; for (const k of keys(s)) if (k) (by.get(k) || by.set(k, new Set()).get(k)).add(s); });
    for (const s of list) {
      if (s.into) continue; const L = main(s), A = at(L), mine = nos(s), own = days(s), xs = s.zs.flatMap(z => this.cols[z]).map(g => g.x); let best = null; if (A.size < 2) continue;
      for (const o of new Set([...keys(s)].flatMap(k => k ? [...by.get(k)] : []))) {
        if (o.at <= s.at || root(o) === s || s.title && o.title && s.title !== o.title || !(days(o) & own)) continue; const l = full(o), B = at(l), both = [...A.keys()].filter(p => B.has(p)), same = both.filter(p => A.get(p).some(t => B.get(p).some(u => Math.abs(off(t, u)) <= 5))), one = [...nos(o)].some(k => mine.has(k));
        if (same.length < 2 || same.length < (one ? .5 : .75) * both.length || !one && same.length < Math.min(3, A.size) || best && best.same.length >= same.length) continue;
        const d = p => { const t = A.get(p)[0], u = B.get(p).reduce((a, b) => Math.abs(off(t, b)) < Math.abs(off(t, a)) ? b : a); return u - t; }; if (Math.abs(d(same[0]) - d(same.at(-1))) > 720) continue;      // the way back
        // alike all the way, but the railroad gives it another number: it is the train of another day, as 33 and on Sundays 43 of the Pershing Square. Or the one that has all the stops of a part where the other is only passing by in a summary: No. 458 of the pool brings the cars of the Portland Rose from Seattle
        const part = () => { const [i, j] = [l.findIndex(k => n.P[k.c] === same[0]), l.findLastIndex(k => n.P[k.c] === same.at(-1))]; const on = new Set(l.slice(Math.max(0, i), j + 1).filter(k => this.known(k.c)).map(k => n.P[k.c])); return j > i && A.size >= on.size + 3 && [...on].every(p => same.includes(p)); };
        if (!one && mine.size && nos(o).size && [...firms(s)].some(c => firms(o).has(c)) && (same.length >= .7 * Math.max(A.size, B.size) || part())) continue;
        if (o.zs.flatMap(z => this.cols[z]).some(g => xs.some(x => x !== g.x && n.sideBySide(x, g.x, 5)))) continue;      // no table prints one train twice
        best = { o, l, B, same, move: Math.round(d(same[0]) / DAY) * DAY };
      }
      if (!best) continue; const { o, l, B, same, move } = best, has = new Set(same), known = L.filter(k => this.known(k.c)), here = known.map(k => has.has(n.P[k.c])), a = here.indexOf(true), z = here.lastIndexOf(true), ends = [];
      for (const back of [1, 0]) {      // what it has before the first town of both, and behind the last
        // and the town where it leaves the other, though that is there at another hour: the Texan is in Longview at 4:10, and leaves for Fort Worth before the cars for Houston go on at 4:40
        const p = n.P[known[back ? a : z].c], beyond = back ? known.slice(0, a) : known.slice(z + 1); let part = beyond.filter((k, i) => !B.has(n.P[k.c]) || n.P[k.c] !== p && beyond[back ? i - 1 : i + 1] && !B.has(n.P[beyond[back ? i - 1 : i + 1].c])); if (!part.length) continue;
        // and its own hour in the last town that both have: No. 3 of the Pennsylvania is in St. Louis at 4:00, and its cars go on with the Sunshine Special at 5:30
        const its = []; for (let k = back ? a : z; n.P[known[k]?.c] === p; k += back ? 1 : -1) if (B.get(p).every(t => Math.abs(off(known[k].t, t)) > 5)) its.push(known[k]); part = (back ? [...part, ...its] : [...its.reverse(), ...part]).map(k => ({ ...k, t: k.t + move })); const j = back ? l.findIndex(k => n.P[k.c] === p) : l.findLastIndex(k => n.P[k.c] === p), f = firms(s, n.P[part.at(back ? 0 : -1).c]), g = firms(o), kin = !f.size || !g.size || [...f].some(c => g.has(c)); ends.push({ back, part, p, j, kin });
      }
      const apart = ends.filter(e => !e.kin); if (apart.length > 1 || apart.length && ends.length > 1) continue;
      main(o); this.thicken(o, s, L, move);
      const cars = (to, back, l, p, from) => { const k = l.at(back ? 0 : -1); if (k) to.links.push({ kind: back ? 'from' : 'to', place: n.P[k.c], where: p, t: k.t, no: [...nos(from)].slice(0, 1).join(), cars: true, calls: l.map(({ c, t }) => ({ c, t })) }); };
      if (apart.length) { const [{ back, part, p, j }] = apart; cars(root(o), back, part, p, s); cars(s, !back, (back ? l.slice(j) : l.slice(0, j + 1)).filter(k => this.known(k.c) && n.P[k.c] !== p), p, o); s.main = back ? this.behind(part, l.slice(j, j + 1)) : this.behind(l.slice(j, j + 1), part); continue; }
      s.same = o; o.title ||= s.title; for (const { back, part, p, j } of ends) out.push({ o, run: { calls: back ? this.behind(part, l.slice(j)) : this.behind(l.slice(0, j + 1), part), meet: { place: p, end: !back } } });
    }
    // One that ends where another of its company and number begins within two hours is the same train: No. 5 of the Milwaukee Road, the Morning Hiawatha, is in Minneapolis from 6:45 to 9:30 PM, and has a table on either side of it; so long only by one name and over long ways. Without a common name both have to be long. And with stops of its own: what an overview has as 'Chicago 12:00, Cincinnati 8:35' above the Pocahontas is the train of another railroad
    const long = l => l.reduce((m, k, i) => m + (i && this.known(k.c) && this.known(l[i - 1].c) ? n.miles(n.P[l[i - 1].c], n.P[k.c]) || 0 : 0), 0), tip_ = (s, e) => main(s).filter(k => this.known(k.c)).at(e), free = list.filter(s => root(s) === s && new Set(main(s).map(k => n.P[k.c])).size > 5), starts_ = new Map(); for (const s of free) { const k = n.P[tip_(s, 0)?.c]; (starts_.get(k) || starts_.set(k, []).get(k)).push(s); }
    const alike_ = (t, u) => t === u || t.split('-').includes(u) || u.split('-').includes(t), back_ = (s, o) => { const [p, q, r] = [tip_(s, 0), tip_(s, -1), tip_(o, -1)].map(k => n.P[k.c]); return !((n.miles(p, r) ?? 0) > .9 * (n.miles(p, q) ?? 0)); };      // not one that only goes home: No. 61 from Pittsburgh to Harrisburg is not the Pittsburgher from New York
    for (const s of [...free, ...free]) {
      if (root(s) !== s) continue; for (let more = true; more;) {
        more = false; const a = tip_(s, -1); if (!a) break; const F = firms(s), N = nos(s), l = (starts_.get(n.P[a.c]) || []).filter(o => { if (o === s || root(o) !== o || !(days(o) & days(s)) || ![...nos(o)].some(k => N.has(k)) || ![...firms(o)].some(f => F.has(f))) return false; const b = tip_(o, 0), w = mod(b.t - a.t), z = tip_(o, -1); if (w > (s.title && s.title === o.title && Math.min(long(main(s)), long(main(o))) > 200 ? 240 : 120) || n.P[z.c] === n.P[tip_(s, 0).c] || back_(s, o)) return false; return s.title && o.title ? alike_(s.title, o.title) : Math.min(long(main(s)), long(main(o))) > 100; });
        if (!l.length && s.title && long(main(s)) > 100) {      // or is printed with what brings its passengers above it: No. 101-5, the Afternoon Hiawatha to Minneapolis and the Morning one from there
          const over_ = new Set(s.zs.flatMap(z => this.cols[z]).flatMap(g => n.figures(g.x)).map(String)), on = free.map(o => { if (o === s || root(o) !== o || !o.title || !alike_(s.title, o.title) || !(days(o) & days(s)) || ![...nos(o)].some(k => N.has(k) || over_.has(String(k))) || ![...firms(o)].some(f => F.has(f)) || back_(s, o)) return null; const m = main(o), j = m.findLastIndex(k => n.P[k.c] === n.P[a.c] && mod(k.t - a.t) <= (s.title === o.title ? 240 : 120)); // or another table has the last of it again: 1-3-11 as far as Boise, and No. 11 from Mountain Home
            const first = j > 0 && Math.ceil((a.t - m[j].t) / DAY) * DAY + m[0].t, early = j > 0 && main(s).filter(k => k.t < first), again = j > 0 && !!early.length && main(s).slice(early.length).every(k => !this.known(k.c) || m.some(q => n.P[q.c] === n.P[k.c] && Math.abs(mod(q.t - k.t + DAY / 2) - DAY / 2) <= 30)) && (([p, q, r]) => n.miles(p, q) + n.miles(q, r) < 1.2 * n.miles(p, r) + 20)([early.at(-1), m[0], a].map(k => n.P[k.c])); if (!again && (nos(o).size < 2 || ![...nos(o)].some(k => N.has(k)))) return null; return j > 0 && m.length - j > 3 && !m.slice(j + 1).some(k => main(s).some(q => n.P[q.c] === n.P[k.c])) ? { o, m, j, again } : null; }).filter(Boolean);
          if (on.length === 1) { const [{ o, m, j, again }] = on, move = Math.ceil((a.t - m[j].t) / DAY) * DAY, all = m.map(k => ({ ...k, t: k.t + move })); if (process.env.WHY) console.log('GOES ON in', s.title, '|', o.title, [...N].join(), '|', [...nos(o)].join(), n.stopName(tip_(s, 0).c), '>', n.stopName(a.c), '>', n.stopName(tip_(o, -1).c)); s.main = again ? [...main(s).filter(k => k.t < all[0].t), ...all] : [...main(s), ...all.slice(j)]; o.same = s; if (again && s.title.split('-').includes(o.title)) s.title = o.title; if (!again) out.push({ o: s, run: { calls: all, meet: { place: n.P[a.c], end: false } } }); more = true; continue; }
        }
        if (l.length !== 1) break; const [o] = l, b = tip_(o, 0), move = Math.ceil((a.t - b.t) / DAY) * DAY;
        if (process.env.WHY) console.log('GOES ON', s.title, '|', o.title, [...N].join(), [...F].map(f => f.slice(0, 15)).join(), n.stopName(tip_(s, 0).c), '>', n.stopName(a.c), mod(b.t - a.t), '>', n.stopName(tip_(o, -1).c));
        s.main = [...main(s), ...main(o).map(k => ({ ...k, t: k.t + move }))]; o.same = s; s.title ||= o.title; more = true;
      }
    }
    // one that leaps: the Southern Pacific prints the Overland with Chicago 8:00 PM and then Ogden; what lies between is in the tables of the North Western and the Union Pacific, a train of the same name and number
    // Nor is the Gold Coast by Denver, as the overview of the Southern Pacific has it with no other town between Chicago and Ogden: the line of its own tables goes by Cheyenne, and what comes from Denver is a part of it that meets it in Ogden
    for (const o of list) if (o.title && !o.same) {
      const l = main(o), no = nos(o), is = (k, q, most = 10) => this.known(k.c) && n.P[k.c] === n.P[q.c] && Math.abs(off(k.t, q.t)) <= most;
      const fill = (i, j) => {
        const [u, v] = [l[i], l[j]]; if (!this.known(u.c) || !this.known(v.c) || !(n.miles(n.P[u.c], n.P[v.c]) > 300)) return false; const between = l.slice(i + 1, j);
        for (const s of list) {
          const its = root(s) === root(o); if (s === o && !out.some(e => root(e.o) === o) || s !== o && its && !s.into && s !== root(o) || o.into && !its || !its && (between.length || root(s) !== s || s.title !== o.title || !(days(o) & days(s)) || ![...nos(s)].some(k => no.has(k)))) continue;
          for (const t of s === o ? out.filter(e => root(e.o) === o) : its ? [s] : [s, ...list.filter(t => t !== s && root(t) === s)]) {
            const m = t.run ? t.run.calls : full(t); let [a, b] = [m.findLastIndex(k => is(k, u)), m.findIndex(k => is(k, v))]; if (a < 0 && b > 0 && is(m[0], u, 60)) a = 0; if (b < 0 && a >= 0 && is(m.at(-1), v, 60)) b = m.length - 1;      // and the one table may have an end at another minute than the other
            if (a < 0 || b < a + 4 + 3 * between.length || between.some(k => m.slice(a, b).some(q => n.P[q.c] === n.P[k.c])) || !its && (m.slice(0, a).some(k => this.known(k.c) && n.P[k.c] !== n.P[u.c]) || m.slice(b + 1).some(k => this.known(k.c) && n.P[k.c] !== n.P[v.c]))) continue;
            const move = Math.round((u.t - m[a].t) / DAY) * DAY; if (Math.abs(m[b].t + move - v.t) > 60) continue; const way = m.slice(a + 1, b).map(k => ({ ...k, t: k.t + move }));
            if (process.env.WHY) console.log('LEAP', o.title, [...no].join(), n.stopName(u.c), '>', n.stopName(v.c), between.length, '->', way.length, its ? 'its own' : '');
            for (const c of between.length ? list : []) if (c.into?.o === o && between.some(k => n.P[k.c] === c.into.p)) { const q = between.findIndex(k => n.P[k.c] === c.into.p); main(c); if (c.into.back) { c.main = this.behind(c.main, l.slice(i + 1 + q, j + 1)); c.into.p = n.P[v.c]; } else { c.main = this.behind(l.slice(i, i + 2 + q), c.main); c.into.p = n.P[u.c]; } }
            l.splice(i + 1, j - i - 1, ...way); if (!its) s.same = o; if (t.run && t.run.calls.every(k => l.some(q => n.P[q.c] === n.P[k.c] && Math.abs(off(q.t, k.t)) <= 10))) out.splice(out.indexOf(t), 1); return true;
          }
        }
      };
      for (let i = 0; i + 1 < l.length; i++) fill(i, i + 1) || i + 2 < l.length && n.miles(n.P[l[i].c], n.P[l[i + 1].c]) > 300 && n.miles(n.P[l[i + 1].c], n.P[l[i + 2].c]) > 300 && fill(i, i + 2);
    }
    return out;
  }
  /**
   * What train s has between two towns that it shares with o goes into o, which stands for both from now on: the overview has No. 3 of the Great Northern with 22 stops, and its own table with 60. Where its own table has more stops than o there,
   * the way is that of the table too, and not by Great Falls, where only the cars for Butte go. m: the line of s, move: the minutes between the days of the two
   */
  thicken(o, s, m, move) {
    const n = this.n, near = (t, u) => Math.abs(mod(t - u + DAY / 2) - DAY / 2) <= 5, was = this.starts, on = (l, k) => l.some(q => n.P[q.c] === n.P[k.c] && near(q.t, k.t)), size = o.main.length, towns = l => new Set(l.filter(k => this.known(k.c)).map(k => n.P[k.c])).size; this.starts = undefined; let from = s;
    const [a, b, c, d] = [o.main.findIndex(k => on(m, k)), o.main.findLastIndex(k => on(m, k)), m.findIndex(k => on(o.main, k)), m.findLastIndex(k => on(o.main, k))], mine = m.slice(c, d + 1);
    if (a >= 0 && b > a && d > c && towns(mine) > towns(o.main.slice(a, b + 1)) && mine.filter(k => !(this.rank(k.x) & 3)).length >= .8 * mine.length) { o.main = [...o.main.slice(0, a), ...mine.map(k => ({ ...k, t: k.t + move })), ...o.main.slice(b + 1)]; from = o; }
    for (const g of from.zs.flatMap(z => this.cols[z]).sort((a, b) => (this.rank(a.x) & 3) - (this.rank(b.x) & 3))) {
      const cs = Array.from({ length: g.b - g.a + 1 }, (_, i) => g.a + i).filter(c => this.known(c)), met = c => o.main.some(k => n.P[k.c] === n.P[c] && near(k.t, n.T[c])), i = cs.findIndex(met), j = cs.findLastIndex(met); if (j > i + 1) this.into(o.main, cs.slice(i, j + 1), g.x);
    }
    this.starts = was; if (o.main.length !== size && process.env.WHY) console.log('THICKER', o.title, this.numbers(o.zs[0]).join(), size, '>', o.main.length, from === o ? 'by its table' : '');
  }
  /** -> [{ title, runs: [{ calls, meet }], links, tables }], every train in exactly one of them. */
  services() {
    const n = this.n, S = [], where = new Map(), heads = this.of.map((_, z) => z).filter(z => this.cols[z].length && !this.prev.has(z)), size = z => this.chain(z).reduce((m, v) => m + this.line(v).length, 0);
    for (const z of heads) { const l = this.chain(z), s = { zs: l, title: this.nameOf(l), train: n.isTrain(this.cols[z][0].x), runs: [], links: [], size: size(z), into: null }; S.push(s); for (const v of l) where.set(v, s); }
    // what every train meets, before and behind, as the columns show it
    const meets = new Map(); this.ways.forEach((l, x) => { for (let i = 1; i < l.length; i++) { const e = this.change(l[i - 1], l[i]), [s, t] = [where.get(l[i - 1].z), where.get(l[i].z)]; if (!e || s === t) continue; for (const [u, v, back] of [[s, t, 1], [t, s, 0]]) (meets.get(u) || meets.set(u, []).get(u)).push({ other: v, back, x, ...e }); } });
    // two of one company and number that meet, though no column shows both: No. 9 from New York, and No. 9 from Philadelphia, which goes on from Bethlehem
    const same = new Map(); for (const s of S) if (s.train) for (const z of s.zs) for (const t of this.of[z]) { const k = t.join('|'); (same.get(k) || same.set(k, new Set()).get(k)).add(s); }
    const onto = (u, v) => { const l = u.zs.flatMap(z => this.line(z)).filter(k => this.known(k.c)), m = v.zs.flatMap(z => this.line(z)); return l.length && [l[0], l.at(-1)].some(k => m.some(q => n.P[q.c] === n.P[k.c] && Math.abs(mod(q.t - k.t + DAY / 2) - DAY / 2) <= 60)); };
    // but not where both are in one town an hour or more apart: No. 19 of the Harlem Division leaves New York at 4:50, and the Lake Shore Limited at 6:30, which is No. 19 as well
    const two = (s, v, p) => { const [l, m] = [s, v].map(o => o.zs.flatMap(z => this.line(z)).filter(k => this.known(k.c) && !(n.miles(n.P[k.c], p) <= 40))), off = l.flatMap(k => m.filter(q => n.P[q.c] === n.P[k.c]).map(q => Math.abs(mod(q.t - k.t + DAY / 2) - DAY / 2))); return off.length > 0 && off.every(d => d > (off.length > 1 ? 80 : 120)); };
    const ends_ = (s, v, back) => { const [k, q] = [s, v].map(o => o.zs.flatMap(z => this.line(z)).filter(k => this.known(k.c)).at(back ? 0 : -1)); return !!k && !!q && n.P[k.c] === n.P[q.c] && Math.abs(mod(k.t - q.t + DAY / 2) - DAY / 2) > 30; };
    for (const g of same.values()) if (g.size > 1 && g.size < 12) for (const s of g) for (const back of [0, 1]) {
      const l = this.line(s.zs.at(back ? -1 : 0)).filter(k => this.known(k.c)), tip = l.at(back ? -1 : 0); if (!tip) continue; const p = n.P[tip.c];
      for (const v of g) if (v !== s && !(meets.get(s) || []).some(e => e.other === v && e.back === back)) {
        // be it a few towns away: No. 26 of the Lehigh Valley is in Bethlehem at 4:11 PM, and its part for New York begins in Easton at 4:41
        const at = v.zs.flatMap(z => this.line(z)).filter(k => this.known(k.c)).map(k => { const far = n.P[k.c] === p ? 0 : n.miles(n.P[k.c], p) ?? 999, w = mod(back ? this.clock(k.c, k.t) - this.clock(tip.c, tip.t) : this.clock(tip.c, tip.t) - this.clock(k.c, k.t)); return { p: n.P[k.c], far, w }; }).filter(({ p: q, far, w }) => far ? far < 40 && !this.other_line(p, q) && w >= .75 * far - 5 && w <= 3 * far + 15 : w <= 60).sort((a, b) => a.far - b.far || a.w - b.w)[0];
        // the train from Shamokin comes to that from Pottsville in Port Clinton; that one does not come from Mahanoy City, near as it is. Nor does the Ohio State Limited, on its way from Harmon to New York, meet No. 16 of the Harlem Division in Brewster, which is there an hour and three quarters later
        if (at && !(at.far && (onto(v, s) || ends_(s, v, back))) && !two(s, v, at.p)) for (const [u, o, b] of [[s, v, back], [v, s, 1 - back]]) (meets.get(u) || meets.set(u, []).get(u)).push({ other: o, back: b, x: -1, p: at.p, wait: at.w, tip: u === s });
      }
    }
    // another part of the same train that begins or ends in the same town, as the one from Port Arthur and the one from Lake Charles both end in Shreveport, where the train from New Orleans takes them
    const beside = (s, o, back) => { const [z, y] = [s, o].map(v => v.zs.at(back ? -1 : 0)); return this.tips(z)[back] === this.tips(y)[back] && this.of[z].some(([c, v]) => this.of[y].some(([d, w]) => c === d && v === w)); };
    // two trains by their numbers: neither has a number of the other, no column stands under both (1-101), and they have no name in common. No. 101 that waits for No. 7 is a connection
    const apart_ = (s, o) => { const [a, b] = [s, o].map(v => new Set(v.zs.flatMap(z => this.numbers(z)))); return a.size > 0 && b.size > 0 && !(s.title && s.title === o.title) && ![...a].some(k => b.has(k)) && ![...s.zs, ...o.zs].some(z => this.cols[z].some(g => { const f = n.figures(g.x); return f.some(k => a.has(k)) && f.some(k => b.has(k)); })); };
    // a branch: it begins (or ends) where it meets the train, meets no other there, and is of the same company. Where another company takes the cars on, that is a train of its own, whatever its name and number, and either has the other as through cars;
    // where no table says whose train it is, the name or the number tells. One that has both and stays on the line of the other, or has the terminal of the train, is that train, handed over: No. 101 of the North Western to Omaha, and of the Union Pacific from there
    for (const s of S.filter(s => s.train).sort((a, b) => a.size - b.size)) {
      const l = meets.get(s) || [], tips = [this.tips(s.zs[0])[0], this.tips(s.zs.at(-1))[1]]; let best = null;
      for (const back of [0, 1]) {      // 0: it comes from the other train, 1: it goes into it
        const soon = most => l.filter(e => e.back === back && (e.p === tips[back] || e.tip) && e.wait <= most && !beside(s, e.other, back)); const nos_ = v => v.zs.flatMap(z => this.numbers(z)); let at = s.title ? soon(120).filter(e => e.other.title === s.title && (e.x >= 0 && n.title(e.x) === s.title || nos_(e.other).some(k => nos_(s).includes(k)))) : []; if (!at.length) at = soon(60); if (!at.length) at = soon(90).filter(e => e.x >= 0); if (at.some(e => e.p === tips[back])) at = at.filter(e => e.p === tips[back]); if (!at.length) continue; const count = new Map(); for (const e of at) count.set(e.other, (count.get(e.other) || 0) + 1); const [o, k] = [...count].sort((a, b) => b[1] - a[1])[0]; if (k < .8 * at.length || o.into || o.size < s.size && o.title === s.title && onto(o, s)) continue;
        const own = o.zs.concat(s.zs), [firms, theirs] = [s, o].map(v => new Set(v.zs.flatMap(z => this.companies(z)))), alike = s.title && s.title === o.title || s.zs.some(z => this.numbers(z).some(v => o.zs.some(y => this.numbers(y).includes(v)))), on = (u, v) => { const e = back ? 0 : -1, k = this.line(u.zs.at(e)).filter(k => this.known(k.c)).at(e); return k && v.zs.some(y => this.line(y).some(q => this.known(q.c) && (n.P[q.c] === n.P[k.c] || n.miles(n.P[q.c], n.P[k.c]) <= 20) && Math.abs(mod(q.t - k.t + DAY / 2) - DAY / 2) <= 90)); };
        const kin = firms.size && theirs.size ? [...firms].some(c => theirs.has(c)) || alike && (on(s, o) || on(o, s) || s.title && s.title === o.title && (TERMINALS.get(s.title) || []).some(T => [s, o].map(v => v.zs.some(z => this.line(z).some(k => this.known(k.c) && this.near(n.P[k.c], T)))).join() === 'true,false')) : alike; // it may bear the name of the train it joins further on, where the three stand in one heading: 155 is no St. Louisan before Indianapolis
        const nos = v => v.zs.flatMap(z => this.numbers(z)), joins = !back && s.title && s.size < o.size && !(TERMINALS.get(s.title) || []).some(T => tips.some(p => this.near(p, T))) && at.some(f => { const h = f.x < 0 ? [] : String(n.no[f.x]).split('-'), i = h.findIndex(k => nos(s).includes(k)); return i > 0 && new Set(h).size === h.length && nos(o).includes(h[i - 1]) && l.some(e => e.other !== o && e.other.title === s.title && nos(e.other).includes(h[i + 1])); }); if (!kin || apart_(s, o) || s.title && s.title !== o.title && !joins) continue;
        const ends = o.zs.map(z => this.tips(z)), through = back ? at[0].p !== ends[0][0] : at[0].p !== ends.at(-1)[1]; if (!through) continue;      // where the one ends and the other begins there is a change of trains, not a branch
        best ??= { o, k, back, p: at[0].p };      // 25-155-33 leaves with 25, runs alone as 155 and joins 33: it could belong to both, and belongs to the train it comes from
      }
      if (best) s.into = best;
    }
    const root = s => { const seen = new Set(); while ((s.into || s.same) && !seen.has(s)) { seen.add(s); s = s.same || s.into.o; } return s; };
    for (const s of S) if (s.into && root(s) === s) s.into = null;
    const main = s => s.main ??= s.zs.reduce((L, z) => { const p = this.at.get(z), l = this.line(z); return !L.length ? l.slice() : p === undefined ? this.behind(L, l) : this.behind(L.slice(0, L.findLastIndex(k => n.P[k.c] === p) + 1), l.slice(Math.max(0, l.findIndex(k => n.P[k.c] === p)))); }, []);
    const full = s => { if (!s.into) return main(s); const { o, back, p } = s.into, l = o.same && full(root(o)).some(k => n.P[k.c] === p) ? full(root(o)) : full(o), i = back ? l.findIndex(k => n.P[k.c] === p) : l.findLastIndex(k => n.P[k.c] === p); const m = main(s), j = back ? m.findLastIndex(k => n.P[k.c] === p) : m.findIndex(k => n.P[k.c] === p), past = j >= 0 && (back ? m.slice(j + 1) : m.slice(0, j)).some(k => n.P[k.c] !== p); return i < 0 || past ? m : back ? this.behind(m, l.slice(i)) : this.behind(l.slice(0, i + 1), m); };      // past: it goes on by itself beyond that town. The train from West Hempstead calls in Jamaica with the one for Brooklyn, and ends in New York
    // An overview of another railroad has the train and the one that takes its passengers on in one line: Boston, Pittsburgh 5:00 PM, Chicago 6:00. Where the last hop, or the first, is far and another train has both towns, the far one at that minute, and calls between them, it is that one's, and its cars are in it
    const far_at = new Map(), long = []; const one_no = (s, o) => { const v = new Set(s.zs.flatMap(z => this.numbers(z))); return o.zs.some(z => this.numbers(z).some(k => v.has(k))); }, one_firm = (s, o) => { const v = new Set(s.zs.flatMap(z => this.companies(z))); return o.zs.some(z => this.companies(z).some(k => v.has(k))); };      // one name over two railroads, or one number, is one train
    for (const s of S) if (s.train) { const l = main(s).filter(k => this.known(k.c)); for (const k of l) { const m = n.P[k.c] * DAY + mod(k.t); (far_at.get(m) || far_at.set(m, new Set()).get(m)).add(s); } }
    for (const s of S) if (s.train) for (const back of [0, 1]) {
      const m = main(s), at = back ? m.findIndex(k => this.known(k.c)) : m.findLastIndex(k => this.known(k.c)); if (at < 0) continue; const tip = n.P[m[at].c], step = back ? 1 : -1; let i = at; while (m[i] && (!this.known(m[i].c) || n.P[m[i].c] === tip)) i += step; const k = m[i], z = m[i - step]; if (!k || !(n.miles(n.P[k.c], tip) > 100) || m.slice(back ? i : 0, back ? undefined : i + 1).filter(q => this.known(q.c)).length < 4) continue;
      const these = m.filter(q => n.P[q.c] === tip); if (!these.every(q => this.rank(q.x ?? n.tripOf[q.c]) & 3)) continue; let best = null;
      for (const q of these) for (const o of far_at.get(tip * DAY + mod(q.t)) || []) if (o !== s && root(o) !== root(s) && !(one_firm(s, o) ? one_no(s, o) : s.title && s.title === o.title)) {
        const l = main(o).filter(k => this.known(k.c)), j = back ? l.findLastIndex(e => n.P[e.c] === n.P[k.c]) : l.findIndex(e => n.P[e.c] === n.P[k.c]), h = l.findIndex(e => n.P[e.c] === tip); if (j < 0 || (back ? j - h : h - j) < 4) continue; const wait = back ? mod(k.t - l[j].t) : mod(l[j].t - k.t); if (wait > 240 || best && best.size >= Math.abs(h - j)) continue; best = { o, wait, size: Math.abs(h - j), p: n.P[k.c], l: back ? l.slice(h, j) : l.slice(j + 1) };
      }
      if (best) long.push({ s, back, i, k, ...best });
    }
    for (const { s, o, back, i, k, p, l, wait } of long) {
      const m = main(s); s.main = back ? m.slice(i) : m.slice(0, i + 1); const near = l.at(back ? -1 : 0), d = Math.round((back ? k.t - wait - near.t : k.t - near.t + DAY / 3) / DAY) * DAY, out = l.filter(q => n.P[q.c] !== p).map(({ c, t }) => ({ c, t: t + d })); if (process.env.WHY) console.log('LAST HOP', s.title, s.zs.flatMap(z => this.numbers(z)).join(), n.places[p].label, back ? '<' : '>', n.stopName(l.at(back ? 0 : -1).c), '=', o.title, o.zs.flatMap(z => this.numbers(z)).join(), wait);
      if (out.length) s.links.push({ kind: back ? 'from' : 'to', place: n.P[out.at(back ? 0 : -1).c], where: p, t: out.at(back ? 0 : -1).t, no: o.zs.flatMap(z => this.numbers(z)[0] || [])[0] || '', cars: wait <= 120, calls: out, firms: this.companies(o.zs.at(back ? -1 : 0)) });
    }
    const extra = this.fold(S, root, main, full); for (const { y, z, p } of this.tails) {      // what the table has beyond the town where the train goes on is a branch of it
      const o = where.get(y), l = main(o), [u, v] = [y, z].map(w => this.line(w)), i = l.findIndex(k => n.P[k.c] === p), j = l.findLastIndex(k => n.P[k.c] === p), past = u.slice(u.findLastIndex(k => n.P[k.c] === p) + 1), ahead = v.slice(0, Math.max(0, v.findIndex(k => n.P[k.c] === p))); if (i < 0) continue;
      if (past.length) extra.push({ o, run: { calls: this.behind(l.slice(0, j + 1), past), meet: { place: p, end: true } } }); if (ahead.length) extra.push({ o, run: { calls: this.behind(ahead, l.slice(i)), meet: { place: p, end: false } } });
    }
    // a train with a name goes on to its terminal over the line of another one, where the Guide prints it so: the South Wind, the Dixie Flagler and the City of Miami ran every third day, and are all No. 5 from Waycross. The longer part has to be its own; else it is cars of the other train
    // No. 5 of the Katy goes from St. Louis to Parsons, and from Waco to San Antonio; between them it is in No. 25 from Kansas City, which is the Katy Flyer too
    const known_ = s => main(s).filter(k => this.known(k.c)), firm_ = s => new Set(s.zs.flatMap(z => this.companies(z))), towns_ = l => new Set(l.map(k => n.P[k.c])).size; for (const g of same.values()) for (const u of g) for (const v of g) {
      if (u === v || [u, v].some(s => s.into || s.same || !s.train || s.zs.some(z => this.numbers(z).length !== 1)) || !u.title && !v.title || u.title && v.title && u.title !== v.title) continue; const [l, m] = [known_(u), known_(v)]; if (Math.min(towns_(l), towns_(m)) < 4) continue; const [a, b] = [l.at(-1), m[0]], [p, q] = [n.P[a.c], n.P[b.c]], on = new Set(l.map(k => n.P[k.c])); if (p === q || m.some(k => on.has(n.P[k.c]))) continue;
      const w = S.find(w => { if (w === u || w === v || w.into || w.same || w.title !== (u.title || v.title) || ![...firm_(w)].some(o => firm_(u).has(o))) return false; const r = known_(w), i = r.findLastIndex(k => n.P[k.c] === p), j = r.findIndex(k => n.P[k.c] === q); return i >= 0 && j > i && mod(r[i].t - a.t) <= 90 && mod(b.t - r[j].t) <= 90; }); if (!w) continue;
      const r = main(w); u.main = this.behind(this.behind(main(u), r.slice(r.findLastIndex(k => n.P[k.c] === p), r.findIndex(k => n.P[k.c] === q) + 1)), main(v)); u.title ||= v.title; v.same = u; if (process.env.WHY) console.log('BETWEEN', u.title, [...g][0].zs.map(z => this.numbers(z)).join(), n.places[p].label, '>', n.places[q].label, u.main.length);
    }
    // two parts of one train with a name, and another train takes its cars from the one to the other: the Dixie Flagler comes to Evansville with No. 99 and leaves Nashville as No. 11, and goes with No. 81 of the Louisville & Nashville between them
    const tip_ = (s, e) => { const T = TERMINALS.get(s.title), l = main(s).filter(k => this.known(k.c)); return T?.length === 2 && l.length ? T.findIndex(t => this.near(n.P[l.at(e).c], t)) : -1; };
    this.ways.forEach(l => {
      const t = l.length > 2 && n.isTrain(l[0].x) && n.title(l[0].x); if (!t || TERMINALS.get(t)?.length !== 2) return; const of_ = l.map(g => where.get(g.z)); for (let i = 0; i + 2 < l.length; i++) {
        const u = of_[i], j = of_.findIndex((v, j) => j > i + 1 && v !== u && v.title === t), v = of_[j]; if (j < 0 || u.title !== t || [u, v].some(s => s.into || s.same) || of_.slice(i + 1, j).some(o => o.title === t)) continue; const [a, b] = [tip_(u, 0), tip_(v, -1)]; if (a < 0 || b < 0 || a === b || tip_(u, -1) >= 0 || tip_(v, 0) >= 0) continue;
        const from = this.change(l[i], l[i + 1]), to = this.change(l[j - 1], l[j]), at = from && main(u).findLastIndex(k => n.P[k.c] === from.p), on = to && main(v).findIndex(k => n.P[k.c] === to.p); if (!from || !to || at < 0 || on < 0 || from.wait > 120 || to.wait > 120) continue;
        u.main = this.behind(this.behind(main(u).slice(0, at + 1), this.ride(l.slice(i + 1, j))), main(v).slice(on)); v.same = u; if (process.env.WHY) console.log('BRIDGE', t, n.places[from.p].label, '>', n.places[to.p].label, u.main.length);
      }
    });
    const far_ = l => l.filter(k => this.known(k.c)).reduce((m, k, i, a) => m + (i ? n.miles(n.P[a[i - 1].c], n.P[k.c]) || 0 : 0), 0), over = []; for (const s of S) {
      const T = !s.into && !s.same && s.train && TERMINALS.get(s.title); if (T?.length !== 2) continue; const l = main(s).filter(k => this.known(k.c)); if (l.length < 2) continue; const [a, b] = [l[0], l.at(-1)].map(k => T.findIndex(t => this.near(n.P[k.c], t))); if ((a < 0) === (b < 0)) continue;
      const back = +(b < 0), goal = T[1 - (back ? a : b)]; if (l.some(k => this.near(n.P[k.c], goal))) continue; let best = null; const votes = o => new Set((meets.get(s) || []).filter(e => e.back === back && root(e.other) === o && n.title(e.x) === s.title).map(e => e.x)).size; for (const e of meets.get(s) || []) {      // back: it goes into the other
        if (e.back !== back || e.x < 0 || e.wait > 120 || !votes(root(e.other))) continue; const o = root(e.other); if (o === s || o.title === s.title || best?.o === o) continue; const m = main(o), i = back ? m.findIndex(k => n.P[k.c] === e.p) : m.findLastIndex(k => n.P[k.c] === e.p); if (i < 0) continue;
        const j = back ? m.findIndex((k, q) => q > i && this.near(n.P[k.c], goal)) : m.findLastIndex((k, q) => q < i && this.near(n.P[k.c], goal)); if (j < 0) continue; const part = back ? m.slice(i, j + 1) : m.slice(j, i + 1), all = main(s), at = back ? all.findLastIndex(k => n.P[k.c] === e.p) : all.findIndex(k => n.P[k.c] === e.p); const more = far_(part); if (at < 0 || more < 25 || more > far_(back ? all.slice(0, at + 1) : all.slice(at)) || best && best.k >= votes(o)) continue;
        best = { o, part, at, k: votes(o) };
      }
      if (best) over.push([s, best, back]);
    }
    for (const [s, { o, part, at }, back] of over) { s.main = back ? this.behind(main(s).slice(0, at + 1), part) : this.behind(part, main(s).slice(at)); for (const [u, v] of [[s, o], [o, s]]) (u.over ??= new Set()).add(v); if (process.env.WHY) console.log('OVER', s.title, back ? 'goes on as' : 'comes as', o.title, 'at', n.places[n.P[part.at(back ? 0 : -1).c]].label, part.length, 'of', s.main.length); }
    for (const s of S) if (!s.into && !s.same) s.runs.push({ calls: main(s), meet: null });
    for (const s of S.filter(s => s.into).sort((a, b) => b.size - a.size)) root(s).runs.push({ calls: full(s), meet: { place: s.into.p, end: !s.into.back } });
    for (const { o, run } of extra) root(o).runs.push(run);
    // the main run of a train with a name goes between its terminals: the Black Diamond from Buffalo to New York, though its cars for Philadelphia are printed with more stops. Or it comes much closer to them than the others: the Florida Arrow from Jacksonville, and not from New Orleans
    for (const s of S) {
      const ends = !s.into && s.runs.length > 1 && TERMINALS.get(s.title); if (ends?.length !== 2) continue; const far = (p, e) => this.near(p, ends[e]) ? 0 : Math.min(...ends[e].map(t => n.miles(p, this.ids.get(t)) ?? 9999)), off = r => { const l = r.calls.filter(k => this.known(k.c)).map(k => n.P[k.c]), tip = (i, e) => (l.some(p => !far(p, e)) ? .1 : 1) * far(l.at(i), e); return Math.min(tip(0, 0) + tip(-1, 1), tip(0, 1) + tip(-1, 0)); };      // one that goes through the terminal has it, whatever lies beyond
      const d = s.runs.map(r => Math.round(off(r))), least = Math.min(...d), size_ = i => s.runs[i].calls.length, i = d.reduce((a, v, j) => v === least && (d[a] > least || size_(j) > size_(a)) ? j : a, 0); if (i > 0 && (d[0] > 5 && d[i] < .6 * d[0] || size_(i) > 1.5 * size_(0))) { const [r] = s.runs.splice(i, 1); s.runs[0].meet = r.meet; r.meet = null; s.runs.unshift(r); }
    }
    // what goes on by other trains
    // the ride over these legs, with all stops of the train as it was put together: the Royal Gorge from St. Louis goes on in another column at Hoisington, where the clock goes back an hour, and its own line has nothing from there to Pueblo
    const whole_ = legs => { const r = this.ride(legs), s = root(where.get(legs[0].z)); if (!s.train || legs.some(g => root(where.get(g.z)) !== s)) return r; const m = main(s), a = m.findIndex(k => n.P[k.c] === n.P[legs[0].a]), b = m.findLastIndex(k => n.P[k.c] === n.P[legs.at(-1).b]), w = a < 0 || b <= a ? [] : m.slice(a, b + 1); if (w.length <= r.length || Math.abs(w.at(-1).t - w[0].t - r.at(-1).t + r[0].t) > 90) return r; const move = Math.round((r[0].t - w[0].t) / DAY) * DAY; return w.map(k => ({ ...k, t: k.t + move })); };
    const tables = new Map(S.map(s => [s, []])), alone = []; this.ways.forEach((l, x) => {
      const own = x < this.legs.length; if (!l.length) { alone.push(x); return; } const by = new Map(); for (const g of l) { const s = root(where.get(g.z)); by.set(s, (by.get(s) || 0) + Math.max(1, n.T[g.b] - n.T[g.a])); }      // the one it is for the longest time
      const lead = [...by].sort((a, b) => b[1] - a[1] || a[0].size - b[0].size)[0][0]; if (by.size < 2) { if (own) tables.get(lead).push(x); return; }
      if (!n.isTrain(l[0].x)) { S.push({ title: n.title(x), train: false, runs: [{ calls: this.ride(l), meet: null }], links: [], own: x }); return; }      // a bus of its own that shares the road with others for a while
      if (own) tables.get(lead).push(x);
      for (const s of by.keys()) {
        if (s.title && s.over && [...by.keys()].some(o => s.over.has(o) && (n.title(x) === s.title || o.title && n.title(x) === o.title))) continue; const on = l.map(g => root(where.get(g.z)) === s), i = on.indexOf(true), j = on.lastIndexOf(true);
        for (const [kind, g, h, rest] of [['from', l[i - 1], l[i], l.slice(0, i)], ['to', l[j], l[j + 1], l.slice(j + 1)]]) {
          if (!g || !h) continue; const e = this.change(g, h); if (!e || e.wait > 360) continue; const calls = whole_(rest).filter(k => this.known(k.c) && n.P[k.c] !== e.p); if (!calls.length) continue;
          const run = s.runs[0].calls, k = run.find(k => n.P[k.c] === e.p) || run[0], c = kind === 'to' ? h.a : g.b, d = Math.round((k.t - n.T[c]) / DAY) * DAY, near = kind === 'to' ? calls.find(k => this.known(k.c)) : calls.findLast(k => this.known(k.c)), off = Math.round((n.T[c] + d - near.t) / DAY) * DAY, tip = calls.at(kind === 'to' ? -1 : 0);
          const near_ = kind === 'to' ? h : g, shift = kind === 'to' ? (near.t + off < k.t - 65 ? off + DAY : off) : near.t + off > k.t + 65 ? off - DAY : off, out = calls.map(k => ({ c: k.c, t: k.t + shift }));
          const f = out[kind === 'to' ? out.length - 1 : 0], one = { kind, place: n.P[tip.c], where: e.p, t: f.t, no: [...new Set(rest.flatMap(g => this.numbers(g.z)[0] || []))].join('-'), cars: e.wait <= 120 || THROUGH.has(n.source(l[0].x).page), calls: out, firms: this.companies(near_.z) }, had = s.links.findIndex(o => o.kind === kind && o.place === one.place && o.where === one.where && !(o.cars && one.cars && o.no !== one.no && o.firms && !o.firms.some(f => one.firms.includes(f)))); if (one.place < 0 || one.place === one.where) continue;      // the Chief has cars of the Twentieth Century Limited and of the Broadway Limited, which leave New York and reach Chicago at the same minutes
          if (had < 0) s.links.push(one); else if (s.links[had].calls.length < out.length) s.links[had] = one;
        }
      }
    });
    for (const s of S) s.tables = s.own !== undefined ? [s.own] : tables.get(s) || [];
    // a name is that of a train between two towns that are known: what is left of a column at Fort Meade is no Washingtonian
    const named = (title, cs) => title && new Set(cs.filter(c => this.known(c)).map(c => n.P[c])).size > 1 ? title : ''; for (const s of S) if (s.runs.length) s.title = named(s.title, s.runs.flatMap(r => r.calls.map(k => k.c)));
    // a stretch that several buses have in common is no bus: each of them has its own column, and goes over it
    return [...S.filter(s => !s.into && !s.same && (s.train || s.tables.length)), ...alone.map(x => ({ title: named(n.title(x), Array.from({ length: n.start[x + 1] - n.start[x] }, (_, i) => n.start[x] + i)), train: n.isTrain(x), runs: [], links: [], tables: [x] }))];
  }
}

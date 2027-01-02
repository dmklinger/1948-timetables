// What the build still has to work out about a whole train or bus: stops that make it turn back, whose line it is on, the drawing of its stops. Only join_runs.mjs and mirrors.mjs use this: the site reads the result.
import { Network, DAY, mod, zone, WHOLE, sameClock, topSpeed } from '../docs/network.js'; import { LINES } from './lines.mjs';

const CENTRAL = { NE: -99, KS: -99, SD: -99, ND: -99, TX: -103 };      // states with two zones: east of this all towns go by Central time, and Omaha and Sioux City have one clock

export class Joiner extends Network {
  /** A named train: its services, one for each way, as [{ heading, dep, trips }, { sections, links }]. */
  named(name) { return this.services.filter(v => v.title === name).map(v => { const sections = this.sections(v).slice(); return [{ heading: v.way, dep: sections[0].dep, trips: v.tables }, { sections, links: this.linksOf(v) }]; }); }
  /** Where the train is met by others or its cars go on: { kind, place, where, t, no, cars, calls }. */
  linksOf(v) { return v.links.map(([kind, place, where, t, no, cars, c, d]) => ({ kind, place, where, t, no, cars: !!cars, calls: c ? c.map((c, i) => ({ c, t: d[i] })) : null })); }
  /**
   * Philadelphia 9:24, North Philadelphia 9:24, Philadelphia 9:34: a train does not come back to a town within the hour, unless one table prints it so. Two tables were put together, and one of the three does not belong:
   * what lies between when the train only waits in the town, or the first or the second call there, whichever leaves the straightest way.
   * Nor does it go from Northampton at 12:55 to Worcester at 1:19: there a stop of a branch stands among those of the main line (`race`). l: calls ({ c, t }) or stops of a drawing ({ p, u, v, cs }).
   * Returns { l: what is left, gone: [stop, the call at that town that stays], ...] }.
   */
  unloop(l) {
    const s0 = this.start[this.printed], tab = c => this.tripOf[c < s0 ? c : this.from[c - s0]], q = [], gone = []; let cut = false;
    // of a run each stop knows the one table it was taken from: with it goes every other table of the run that prints the same minute there
    const same = new Map(), tables = o => o.cs ? o.cs.map(tab) : [tab(o.c), ...same.get(this.P[o.c] * DAY + mod(this.T[o.c])) || []]; if (l.length && !l[0].cs) for (const x of new Set(l.map(o => tab(o.c)))) for (let c = this.start[x]; c < this.start[x + 1]; c++) if (this.P[c] >= 0) { const k = this.P[c] * DAY + mod(this.T[c]); (same.get(k) || same.set(k, []).get(k)).push(x); }
    for (const o of l) { const p = o.cs ? o.p : this.P[o.c], known = this.places[p]?.lat !== undefined, u = o.cs ? o.u : o.t + 60 * (zone[this.places[p]?.state] ?? 1), last = q.at(-1); if (last && known && last.p === p) { last.v = Math.max(last.v, o.cs ? o.v : u); last.of.push(o); for (const c of o.cs || [o.c]) last.xs.add(tab(c)); for (const x of tables(o)) last.all.add(x); } else q.push({ p: known ? p : -1, u, v: o.cs ? o.v : u, of: [o], xs: new Set((o.cs || [o.c]).map(tab)), all: new Set(tables(o)) }); }
    const path = v => { const k = v.filter(o => o && o.p >= 0); let d = 0; for (let i = 1; i < k.length; i++) d += this.miles(k[i - 1].p, k[i].p); return d; };
    // over an hour only where one table has the train wait there: the owl from Boston stands in Springfield from 10:12 to 11:59, and Holyoke 11:24 is of the cars it waits for
    // or where two railroads have it there: the Baltimore & Ohio prints Charleston 4:15 by the New York Central above the cars for Hinton, and the F. F. V. of the Chesapeake & Ohio is there at 5:30, after St. Albans
    const firms = o => [...o.all].map(x => this.operator(x));
    // or where a table has the train from its first minute there right to the town behind the second, and nothing of what lies between: the cars for Akron stand in Hudson from 7:41, when the Clevelander goes on to Cleveland, until No. 362 takes them at 8:48
    const clockOf = (o, t) => mod(t - 60 * (zone[this.places[o.p]?.state] ?? 1)), straightOn = (a, b, mid, next) => { if (!next || a.p < 0 || a.p !== b.p) return false; const index = this.minuteIndex(tab((a.of[0].cs || [a.of[0].c])[0])).printed, x = [a.u, a.v].flatMap(t => index.get(a.p * DAY + clockOf(a, t)) || []), far = new Set([next.u, next.v].flatMap(t => index.get(next.p * DAY + clockOf(next, t)) || []).map(c => this.tripOf[c])), towns = new Set(mid.map(o => o.p)); return x.some(c => { const y = this.tripOf[c]; if (!far.has(y)) return false; let met = false; for (let k = c + 1; k < this.start[y + 1] && this.P[k] !== next.p; k++) if (towns.has(this.P[k])) met = true; return !met; }); };
    for (let i = 0; i < q.length; i++) for (let j = i + 2; j < q.length && q[j].u - q[i].v <= 240; j++) {
      const a = q[i], b = q[j], on = a.p === b.p && b.u - a.v > 60 && straightOn(a, b, q.slice(i + 1, j), q.slice(j + 1).find(o => o.p >= 0)); if (b.u - a.v > 60 && !on && !(a.p === b.p && ([...a.all].some(x => b.all.has(x)) || b.u - a.v <= 120 && a.p >= 0 && !firms(a).some(f => firms(b).includes(f))))) continue;
      const mid = q.slice(i + 1, j), known = mid.filter(o => o.p >= 0); if (a.p < 0 || a.p !== b.p || !known.length || known.some(o => this.miles(a.p, o.p) > 40) || [...a.xs].some(x => b.xs.has(x) && known.some(o => o.xs.has(x)))) continue;
      const before = q.slice(0, i).findLast(o => o.p >= 0), after = q.slice(j + 1).find(o => o.p >= 0), d = { a: path([before, ...known, b, after]), mid: path([before, a, after]), b: path([before, a, ...known, after]) }, least = Math.min(d.a, d.mid, d.b), can = k => d[k] <= least + 3;
      const waits = [...a.all].some(x => b.all.has(x)), pick = on ? 'mid' : waits && !(known[0].u === a.u && can('a')) && !(known.at(-1).u === b.u && can('b')) && can('mid') ? 'mid' : ['a', 'b', 'mid'].filter(can).sort((x, y) => (x === 'mid') - (y === 'mid') || d[x] - d[y])[0]; cut = true;
      if (pick === 'mid') { for (const o of mid) for (const k of o.of) gone.push([k, a.of[0]]); q.splice(i, j - i + 1, { ...a, v: b.v, of: [...a.of, ...b.of], xs: new Set([...a.xs, ...b.xs]), all: new Set([...a.all, ...b.all]) }); } else { const out = pick === 'a' ? a : b, stay = pick === 'a' ? b : a; for (const k of out.of) gone.push([k, stay.of[0]]); q.splice(pick === 'a' ? i : j, 1); }
      i = Math.max(-1, i - 3); break;
    }
    if (this.race(q, gone)) cut = true; if (this.astray(q, gone)) cut = true;
    return { l: cut ? q.flatMap(o => o.of) : l, gone };
  }
  /** Whether a table of trains prints these two towns one after the other. */
  nextTo(p, q) {
    if (!this.hops) { this.hops = new Set(); for (let x = 0; x < this.printed; x++) if (this.isTrain(x)) { let w = -1; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const v = this.P[c]; if (v < 0 || this.places[v].lat === undefined) continue; if (w >= 0 && w !== v) this.hops.add(Math.min(v, w) * 1e6 + Math.max(v, w)); w = v; } } }
    return this.hops.has(Math.min(p, q) * 1e6 + Math.max(p, q));
  }
  /** Whether a table of trains has these two towns no more than three stops apart. */
  close(p, q) {
    if (!this.closer) { this.closer = new Set(); for (let x = 0; x < this.printed; x++) if (this.isTrain(x)) { const l = []; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const v = this.P[c]; if (v < 0 || v === l.at(-1) || this.places[v].lat === undefined) continue; for (const w of l.slice(-3)) this.closer.add(Math.min(v, w) * 1e6 + Math.max(v, w)); l.push(v); } } }
    return this.closer.has(Math.min(p, q) * 1e6 + Math.max(p, q));
  }
  /**
   * One stop of another railroad among those of a train: Hamlet, of the Silver Meteor, between Rocky Mount and Florence of the Champion, which another table has at the same minutes at Savannah. No table has it near either neighbour, one has these two
   * together, and it lies off the way between them. The same with a stop of another company or number that is only a little off the way.
   */
  astray(q, gone) {
    if (!q.length || !this.isTrain([...q[0].xs][0])) return false; const both = (a, b) => [...a.all].some(x => b.all.has(x)), kin = (a, b) => [...a.xs].some(x => [...b.xs].some(y => this.operator(x) === this.operator(y) || this.figures(x).some(f => this.figures(y).includes(f)))); let done = false;
    for (let i = 1; i + 1 < q.length; i++) {
      const [a, o, b] = [q[i - 1], q[i], q[i + 1]]; if (a.p < 0 || o.p < 0 || b.p < 0 || both(a, o) || both(o, b) || this.close(a.p, o.p) || this.close(o.p, b.p) || !both(a, b) && !this.close(a.p, b.p)) continue;
      const far = this.miles(a.p, o.p) + this.miles(o.p, b.p), way = this.miles(a.p, b.p); if (far <= 1.25 * way + 1 && (far <= 1.04 * way || kin(a, o) || kin(o, b))) continue; for (const k of o.of) gone.push([k, a.of[0]]); q.splice(i, 1); i--; done = true;
    } return done;
  }
  /** Takes out of a run the stops of one table that no train could make between those of another: those of the branch when a table prints both sides of them, else the fewest, and not the ends of the run when it can be helped. q: stops ({ p, u, v, of, xs: the tables they were taken from, all: every table that prints them }), gone: as above. */
  race(q, gone) {
    const state = o => this.places[o.p].state, rail = q.length && this.isTrain([...q[0].xs][0]), one = o => WHOLE.has(state(o)) || this.places[o.p].lon > CENTRAL[state(o)];
    // from the arrival, for the time printed when it leaves may be that of a branch an hour later, as at Havre
    const can = (a, b) => {
      const m = this.miles(a.p, b.p), t = (b.xs.size > 1 ? b.v : b.u) - a.u, x = state(a), y = state(b), whole = one(a) && one(b); if (m < 12) return t > -10 || !whole;
      if (rail && whole && m > 40 && m < 200 && !this.nextTo(a.p, b.p) && m > 62 * (Math.max(0, t) + 2) / 60) return false;      // no table prints one after the other, and only the fastest trains could: Rocky Mount 11:50 of the Coast Line, Raleigh 12:31 of the Seaboard
      return m <= (Math.min(topSpeed(rail, m), rail ? 80 : 62) * (Math.max(0, t) + 2)) / 60 || !whole && (x !== y || t < -2 || !sameClock(x, y, m)) && m <= (topSpeed(rail, m) * (Math.max(0, t + 60) + 2)) / 60;      // an hour, where a line between two zones runs through the state
    };
    const on = (o, m) => [...o.all].some(x => m.all.has(x));      // a table prints both: it is that of the main line
    let done = false; for (let i = 0; i + 1 < q.length; i++) {
      const a = q[i], known = o => o.p >= 0; if (!known(a)) continue; let n = i + 1; while (n < q.length && !known(q[n])) n++; const b = q[n]; if (!b || [...a.xs].some(x => b.xs.has(x)) || can(a, b)) continue;
      // St. Augustine 7:03, Jacksonville 7:03 and 7:50, from a column that slipped by a line: only the time that cannot be goes, not the town
      if (!b.of[0].cs && b.of.length > 1 && b.v > b.u && can(a, { ...b, u: b.v })) { const z = b.of.at(-1); for (const k of b.of.slice(0, -1)) gone.push([k, z]); b.of = [z]; b.u = b.v; done = true; continue; }
      let back = null, ahead = null; for (let j = i - 1; j >= -1 && i - j <= 14; j--) if (j < 0 || known(q[j]) && can(q[j], b)) { back = [j + 1, n - 1, i - j + (j < 0 ? 8 : on(q[j], b) ? -20 : 0)]; break; } else if (on(q[j], b)) break;
      for (let j = n + 1; j <= q.length && j - n <= 14; j++) if (j === q.length || known(q[j]) && can(a, q[j])) { ahead = [i + 1, j - 1, j - n + (j === q.length ? 8 : on(q[j], a) ? -20 : 0)]; break; } else if (on(q[j], a)) break;
      const best = [back, ahead].filter(Boolean).sort((x, y) => x[2] - y[2])[0]; if (!best || best[1] - best[0] + 1 > q.length / 2) continue;
      // the rest of that branch goes too, back to where the table of the main line was left, or on to where it is taken up: Brightwood, Chicopee and Holyoke with Northampton
      const out = new Set(q.slice(best[0], best[1] + 1).flatMap(o => [...o.all])), seen = new Set((best === back ? q.slice(n) : q.slice(0, i + 1)).flatMap(o => [...o.all])), only = o => [...o.all].every(x => out.has(x) || !seen.has(x));      // none of its tables comes back to the main line
      if (best === back) { let j = best[0] - 1; while (j > 0 && best[0] - j < 12 && only(q[j]) && !on(q[j], b)) j--; if (j >= 0 && on(q[j], b)) best[0] = j + 1; } else { let j = best[1] + 1; while (j < q.length - 1 && j - best[1] < 12 && only(q[j]) && !on(q[j], a)) j++; if (q[j] && on(q[j], a)) best[1] = j - 1; }
      const stay = q[best[0] - 1] || q[best[1] + 1]; for (const o of q.splice(best[0], best[1] - best[0] + 1)) for (const k of o.of) gone.push([k, stay.of[0]]); done = true; i = Math.max(-1, best[0] - 3);
    }
    return done;
  }
  /** The same for two lists of lines, some of them without a station. */
  parted(A, B) { return A.some(a => B.some(b => this.apart(a, b))) && !A.some(a => B.some(b => this.stn[a] >= 0 && this.stn[a] === this.stn[b])); }
  /**
   * The same tables with other runs: what was worked out from the tables alone is handed on, for every round of the join asks for it again. What they lend to a list of stops (filled) depends on nothing but the printed lines of the stops, their minutes, where their
   * runs begin and end, and whose they are.
   */
  after(last) {
    for (const f of ['trunk', 'trunkLost', 'main', 'railsOf', 'tracks', 'servedBy', 'rows_']) if (last?.[f]) this[f] = last[f]; this.lent_ = last?.lent_ || new Map(); const m0 = this.start[this.printed];
    this.lenders = calls => { let key = '', run = -1; for (const { c, t } of calls) { const x = this.tripOf[c]; if (x !== run) { run = x; key += `;${c < m0 ? x : ''}:${this.no[x]}:${this.unsaid.get(x) || ''}:${this.tables[this.tableOf[x]][1]}:${+this.isTrain(x)}`; } key += `,${c < m0 ? c : this.from[c - m0]}${c === this.start[x] ? 'a' : c === this.start[x + 1] - 1 ? 'z' : ''} ${t}`; } return this.lent_.get(key) || this.lent_.set(key, []).get(key); };
    return this;
  }
  /** The railroads whose main line, as written down in lines.mjs, runs from p to q, and not by a long way round: that of the Northern Pacific from Spokane to Portland goes by Seattle. */
  owners(p, q) {
    if (!this.trunk) {
      const by = new Map(this.places.map(v => [v.name + ' ' + v.state, v.id])), spell = (t, st) => [t, t.replace('Ft.', 'Fort'), t.replace('Fort', 'Ft.'), t.replace('St.', 'Saint'), t.replace('Mt.', 'Mount'), t.replace('Saint', 'St.')].map(v => by.get(v + ' ' + st)).find(v => v !== undefined && this.places[v].lat !== undefined);
      this.trunkLost = []; this.trunk = new Map(); const names = new Map(); for (let x = 0; x < this.printed; x++) if (this.isTrain(x)) { const o = this.operator(x); names.set(o, (names.get(o) || 0) + 1); } const ranked = [...names].sort((a, b) => b[1] - a[1]).map(v => v[0]);
      this.main = LINES.map(([firm, towns]) => { const l = towns.map(([t, st]) => { const v = spell(t, st); if (v === undefined) this.trunkLost.push(`${t}, ${st}`); return v; }).filter(v => v !== undefined); return { firm: ranked.find(o => o.includes(firm)), l }; }).filter(v => v.firm || !this.trunkLost.push(v));
    }
    const near = r => { if (this.trunk.has(r)) return this.trunk.get(r); const out = new Set(); this.main.forEach(({ l }, k) => { for (let i = 1; i < l.length; i++) { const d = this.miles(l[i - 1], l[i]); if (this.miles(l[i - 1], r) + this.miles(r, l[i]) <= d + Math.min(6, .06 * d + 1.5)) { out.add(k); break; } } }); this.trunk.set(r, out); return out; };
    const way = k => { const { l } = this.main[k], at = r => { let b = 0, d = Infinity; l.forEach((t, i) => { const m = this.miles(t, r); if (m < d) [b, d] = [i, m]; }); return b; }, i = at(p), j = at(q), s = l.slice(Math.min(i, j), Math.max(i, j) + 1); return s.reduce((m, t, h) => m + (h ? this.miles(s[h - 1], t) : 0), 0) <= 1.4 * this.miles(p, q) + 10; };
    const a = near(p), b = near(q); return new Set([...a].filter(k => b.has(k) && way(k)).map(k => this.main[k].firm));
  }
  /** The lines on the ground as the local tables show them: town -> next town -> how many trains of each company; a train counts once, however many tables repeat it */
  rails(train) {
    if (this.railsOf?.[+train]) return this.railsOf[+train]; const m = new Map(), put = (p, q, o, no) => { const t = m.get(p) || m.set(p, new Map()).get(p), e = t.get(q) || t.set(q, new Map()).get(q); (e.get(o) || e.set(o, new Set()).get(o)).add(no); };
    for (let x = 0; x < this.printed; x++) { const o = this.operator(x), no = this.figures(x)[0] || this.T[this.start[x]] % DAY; if (!o || this.isTrain(x) !== train || this.conf[x] === 2) continue; let p = -1; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const q = this.P[c]; if (q < 0 || q === p || this.places[q].lat === undefined) continue; if (p >= 0 && this.miles(p, q) <= 110) { put(p, q, o, no); put(q, p, o, no); } p = q; } }
    for (const t of m.values()) for (const e of t.values()) for (const [o, l] of e) e.set(o, l.size); (this.railsOf ||= [])[+train] = m; return m;
  }
  /** Whose line a train takes from p to q: each company's share of the shortest way along the rails, those that print the train being likelier; null when there is none. */
  track(p, q, train, printers) {
    const key = [p, q, train, ...[...printers].sort()].join('|'); this.tracks ||= new Map(); if (this.tracks.has(key)) return this.tracks.get(key);
    const m = this.rails(train), far = this.miles(p, q), most = 1.5 * far + 12, best = new Map([[p, [0, null, null, 0]]]), open = [[far, p]], shut = new Set(); let out = null;
    while (open.length) {
      let k = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[k][0]) k = i; const [, a] = open.splice(k, 1)[0]; if (shut.has(a)) continue; shut.add(a); if (a === q) break;
      const [cost, , , ground] = best.get(a); for (const [b, firms] of m.get(a) || []) {
        if (shut.has(b)) continue; const d = this.miles(a, b), g = ground + d; if (g + this.miles(b, q) > most) continue;
        let own = false, top = 0; for (const n of firms.values()) if (n > top) top = n; for (const [o, n] of firms) if (n >= .6 * top && printers.has(o)) { own = true; break; } const c = cost + d * (1 + d / 15) * (own ? 1 : 1.3); if (!best.has(b) || c < best.get(b)[0]) { best.set(b, [c, a, firms, g]); open.push([c + this.miles(b, q), b]); }
      }
    }
    if (shut.has(q)) { out = new Map(); let sum = 0; for (let b = q; b !== p;) { const [, a, firms] = best.get(b), d = this.miles(a, b) + .1, top = Math.max(...firms.values()); sum += d; for (const [o, n] of firms) out.set(o, (out.get(o) || 0) + d * n / top); b = a; } for (const [o, n] of out) out.set(o, n / sum); }
    this.tracks.set(key, out); return out;
  }
  /** A line that ends where another begins is no branch but the same line going on, perhaps under another railroad: the two become one. Of several, the longest. */
  straighten(lanes) {
    const long = l => this.miles(l.nodes[0].p, l.nodes.at(-1).p) || 0, one = (a, b) => { for (const q of b.nodes) { q.lane = a; a.nodes.push(q); } a.nodes.sort((p, q) => p.u - q.u || p.v - q.v); lanes.splice(lanes.indexOf(b), 1); };
    for (let again = true; again;) {
      again = false; for (const a of lanes) {
        const first = a.nodes[0], last = a.nodes.at(-1), pick = l => l.sort((p, q) => long(q) - long(p))[0], b = !a.from && pick(lanes.filter(l => l !== a && l.to === first && l.from?.lane !== a)), c = !a.to && pick(lanes.filter(l => l !== a && l.from === last && l.to?.lane !== a));
        if (b) { a.from = b.from; one(a, b); again = true; break; } if (c) { a.to = c.to; one(a, c); again = true; break; }
      }
    }
  }
  /** No train leaves a town after it has come to the next one, by the clock of the table and by that of the states: a later minute there is that of a train that one changes to. The Federal leaves Newark at 2:41, and only those for other places go on from there at 3:30. */
  leaves(nodes) { nodes.forEach((q, i) => { const next = nodes[i + 1]; const late = d => q.u + d > next.u + 2 && q.arr + d > next.arr + 2; if (!next || q.v <= q.u || !late(q.v - q.u)) return; const stay = Math.max(0, ...q.cs.filter(c => c >= 0).map(c => mod(this.T[c] - q.arr)).filter(d => d < DAY / 2 && !late(d))); q.dep = q.arr + stay; q.v = q.u + stay; }); }
  /** No branch hangs on itself, straight or by way of another. */
  untied(lanes) { for (const l of lanes) for (const end of ['from', 'to']) { const seen = new Set([l]); for (let z = l[end]?.lane; z; z = z[end]?.lane) { if (seen.has(z)) { l[end] = null; break; } seen.add(z); } } }
  /** How much each company is at home at a place, trains and buses apart: a stop counts in full when the same table has the next town a few miles away, hardly at all when it goes from city to city. */
  served(p, train) {
    if (!this.servedBy) {
      this.servedBy = [0, 1].map(() => new Map());
      for (let x = 0; x < this.printed; x++) {
        const m = this.servedBy[+this.isTrain(x)], o = this.operator(x); if (!o) continue; const v = []; for (let c = this.start[x]; c < this.start[x + 1]; c++) { const p = this.P[c]; if (p >= 0 && p !== v.at(-1) && this.places[p].lat !== undefined) v.push(p); }
        v.forEach((p, i) => { const near = Math.min(i ? this.miles(v[i - 1], p) : 1e9, i < v.length - 1 ? this.miles(p, v[i + 1]) : 1e9), w = Math.min(1, (10 / Math.max(near, 1)) ** 2), t = m.get(p) || m.set(p, new Map()).get(p); t.set(o, (t.get(o) || 0) + w); });
      }
    }
    return this.servedBy[+train].get(p) || new Map();
  }
  /**
   * Whose line a train is on: for every stop the company whose line it leaves over, the last one with that of the line it comes in on. Every railroad prints the through trains, only its own tables have the small towns: of
   * several that claim a line, it is the one that has most of the local trains between the two towns, the owner written down in lines.mjs, or, of two side by side, the one that lists this train. The likeliest sequence of companies
   * is taken, a change being worth it only for more than a stop or two. printers: the companies whose tables have the train; ends: the stops of another lane where this one leaves it and joins it.
   */
  owned(v, printers, [from, to] = []) {
    if (!this.isTrain(v[0].x)) return this.driven(v, printers); if (this.sails(v[0].x)) return v.map(q => this.operator(q.x));      // no railroad has a line across the bay: the steamer from Baltimore to Norfolk is not the Pennsylvania's
    // The owner whose own table has this very train, minute by minute, prints it too, though the lane was read from the table of another company: 457 of the Northern Pacific in the timetable of the Union Pacific
    if (v.length > 2 && this.isTrain(v[0].x)) {
      const index = this.minuteIndex(v[0].x).printed, met = new Map(), here = new Set(v.slice(1).flatMap((q, i) => q.p !== v[i].p ? [...this.owners(v[i].p, q.p)] : [])); for (const o of printers) here.delete(o);
      if (here.size) for (const q of v) for (const c of index.get(q.p * DAY + mod(q.dep)) || []) { const y = this.tripOf[c]; if (here.has(this.operator(y))) (met.get(y) || met.set(y, new Set()).get(y)).add(q.p); }
      const on = new Set(v.map(q => q.p)), shared = y => { const s = new Set(); for (let c = this.start[y]; c < this.start[y + 1]; c++) if (on.has(this.P[c])) s.add(this.P[c]); return s.size; }, also = [...met].filter(([y, s]) => s.size > 2 && s.size >= .8 * shared(y)).map(([y]) => this.operator(y)); if (also.length) printers = new Set([...printers, ...also]);
    }
    // the North Shore Line beside the North Western: a train that one company alone prints, and that has others of the company beside it most of the way, is on the company's own line
    if (this.lines && printers.size === 1 && v.length > 1 && this.isTrain(v[0].x)) { const [o] = printers; let own = 0, all = 0; v.slice(1).forEach((q, i) => { const d = this.miles(v[i].p, q.p) || 0; all += d; if ((this.lines.claims(v[i].p, q.p).get(o) || 0) > 2) own += d; }); if (all && own >= .6 * all) return v.map(() => o); }
    const far = (a, b) => this.miles(a.p, b.p), train = this.isTrain(v[0].x), claim = (a, b) => { const A = this.served(a.p, train), B = this.served(b.p, train), out = new Map(); for (const [o, n] of A) if (B.has(o)) out.set(o, Math.min(n, B.get(o))); return out; };
    const hops = v.map((q, i) => {
      const a = i < v.length - 1 ? q : v[i - 1] || from || q, b = i < v.length - 1 ? v[i + 1] : v[i - 1] ? q : to || q, way = a.p !== b.p && this.track(a.p, b.p, train, printers), m = way || claim(a, b), most = way ? 1 / 3 : Math.max(1, ...m.values()), out = new Map([...m].map(([o, n]) => [o, n / most]));
      if (train) {      // the owners written down settle it, where the tables know them there too or the hop is long
        const long = far(a, b) > 40, all_ = [...this.owners(a.p, b.p)].filter(o => long || out.has(o) || printers.has(o)), sure = all_.some(o => printers.has(o)) ? all_.filter(o => printers.has(o)) : all_, known = [...out].some(([o, n]) => printers.has(o) && n > 2 && !sure.some(o => out.has(o))); if (sure.length && (sure.some(o => printers.has(o)) || !known)) { for (const o of out.keys()) if (!sure.includes(o)) out.set(o, out.get(o) * .2); for (const o of sure) out.set(o, (out.get(o) || 0) + (long ? 4 : 1)); }
        for (const o of out.keys()) if (sure.length !== 1 && !printers.has(o)) out.set(o, out.get(o) * .35);      // of two side by side, the one that lists this train
      }
      // the lines as the timetables have them (this.lines): of those that print the train the ones that have trains of their own between the two towns, more than a few beside what others have there; where none of them has, the company with the most. One owner that is written down and prints the train settles it: from Portland to Seattle three companies run trains, all on the Northern Pacific
      if (train && this.lines && a.p !== b.p) {
        const claims = this.lines.claims(a.p, b.p), top = Math.max(0, ...claims.values()), sure = [...this.owners(a.p, b.p)].filter(o => printers.has(o)), home = sure.length === 1 ? sure.map(o => [o]) : [...claims].filter(([o, n]) => printers.has(o) && n >= .25 * top), host = home.length ? home.map(([o]) => o) : [...claims].filter(([, n]) => n === top && top > 2).map(([o]) => o).slice(0, 1);
        if (host.length) { for (const o of out.keys()) if (!host.includes(o)) out.set(o, out.get(o) * .1); for (const o of host) out.set(o, (out.get(o) || 0) + 1); }
      }
      // who has a line of its own from here to there. A company that does not print the train does not run it where one that prints it has a line: the Champion is never the Seaboard's
      const top_ = Math.max(...m.values()), able = new Set([...m].filter(([, n]) => n >= .5 * top_).map(([o]) => o)); if (train && a.p !== b.p) { for (const o of this.owners(a.p, b.p)) able.add(o); for (const [o, n] of this.lines?.claims(a.p, b.p) || []) if (n >= 3) able.add(o); } out.able = able;
      if (train && [...able].some(o => printers.has(o))) for (const o of out.keys()) if (!printers.has(o)) out.set(o, out.get(o) * .05);
      const w = 1 + Math.min(3, far(a, b) / 60); for (const [o, n] of out) out.set(o, n * w); return out;
    });
    // the likeliest sequence of companies, a change being worth it only for more than a stop or two
    const firms = [...new Set(hops.flatMap(m => [...m.keys()]).concat(v.map(q => this.operator(q.x))))], back = []; let sum = firms.map(o => hops[0].get(o) || 0);
    for (const m of hops.slice(1)) { const top = sum.indexOf(Math.max(...sum)); back.push(firms.map((_, k) => sum[k] >= sum[top] - 5 ? k : top)); sum = firms.map((o, k) => Math.max(sum[k], sum[top] - 5) + (m.get(o) || 0)); }
    const own = []; for (let k = sum.indexOf(Math.max(...sum)), i = v.length - 1; i >= 0; i--) { own[i] = firms[k]; if (i) k = back[i - 1][k]; }
    // a train does not leave a company for another one and come back to it where the first has a line all the way: of two that take turns the one stays that is the likelier over the whole of it
    if (train) for (let k = 0; k < 40; k++) {
      let best = null; const worth = (o, i, j) => { let s = 0; for (let z = i; z < j; z++) s += hops[z].get(o) || 0; return s; };
      for (let i = 1; i < own.length; i++) { if (own[i] === own[i - 1]) continue; const o = own[i - 1], j = own.indexOf(o, i); if (j < 0) continue; let can = true, loss = -worth(o, i, j); const short = v.slice(i, j + 1).reduce((m, q, z, l) => m + (z && this.miles(l[z - 1].p, q.p) || 0), 0) < 80; for (let z = i; z < j; z++) { can &&= hops[z].able.has(o) || short && hops[z].get(o) > 0; loss += hops[z].get(own[z]) || 0; } if (can && (!best || loss < best.loss)) best = { i, j, o, loss }; }
      if (!best) break; own.fill(best.o, best.i, best.j);
    }
    // a few miles at an end where two companies run side by side belong to the one that goes on: Miami, Hollywood, Fort Lauderdale, then the Seaboard inland. So does the way into a city over the tracks of another one: St. Louis, Tower Grove, then the Frisco
    for (const e of [0, 1]) { const n = v.length, z = e ? own.findLastIndex(o => o !== own[n - 1]) : own.findIndex(o => o !== own[0]); if (z < 0) continue; const [a, b] = e ? [z, n - 1] : [0, z - 1], o = own[z]; if (this.miles(v[a].p, v[b].p) < 60 && hops.slice(a, e ? b : b + 1).every(m => m.get(o) > 0) || train && printers.has(o) && this.miles(v[a + e].p, v[b].p) < 15 && b - a < 4) for (let i = a; i <= b; i++) own[i] = o; }
    // One train, one company (the user's rule): over the tracks of another one that has the train in none of its tables it is still a train of the company beside it that prints it there, in a full table: the National Limited of the Baltimore & Ohio over the Jersey Central and the Reading, the Santa Fe over the hill to Bakersfield
    if (train && !this.by_tracks && new Set(own).size > 1) {
      const index = this.minuteIndex(v[0].x).printed, cols = v.map(q => new Set([q.arr, q.dep].filter(t => t !== undefined).flatMap(t => index.get(q.p * DAY + mod(t)) || []).map(c => this.tripOf[c]))), says = v.map((q, i) => { const out = new Map(); if (i) for (const x of cols[i]) if (cols[i - 1].has(x)) { const o = this.operator(x), full = !(this.tables[this.tableOf[x]][5] & 3) && this.conf[x] < 2; out.set(o, out.get(o) || full); } return out; });
      for (let k = 0; k < 20; k++) {
        const runs = []; own.forEach((o, i) => runs.length && runs.at(-1).o === o ? runs.at(-1).z = i : runs.push({ o, a: i, z: i })); let done = true; for (const [j, r] of runs.entries()) {
          // the hops from its first stop to the first of the next company
          const hops = Array.from({ length: Math.min(r.z + 1, v.length - 1) - r.a }, (_, i) => r.a + i + 1), mi = i => (this.miles(v[i - 1].p, v[i].p) || 0) + .1, way = l => l.reduce((m, i) => m + mi(i), 0), all = way(hops); if (!hops.length || all > 250 || way(hops.filter(i => says[i].has(r.o))) > .1 * all) continue;
          // it has it under the same number or name, be it some minutes beside it: the Miamian of the Coast Line is a train of the Richmond, Fredericksburg & Potomac north of Richmond
          const near = q => [q.arr, q.dep].filter(t => t !== undefined).flatMap(t => Array.from({ length: 25 }, (_, d) => index.get(q.p * DAY + mod(t + d - 12)) || []).flat()).map(c => this.tripOf[c]).filter(x => this.operator(x) === r.o), known = new Set([...cols[r.a], ...hops.flatMap(i => [...cols[i]])].flatMap(x => [...this.figures(x).map(String), this.title(x)]).filter(Boolean)), on = new Map(); for (const i of [r.a, ...hops]) for (const x of new Set(near(v[i]))) on.set(x, (on.get(x) || 0) + 1);
          if ([...on].some(([x, k]) => k > 1 && [...this.figures(x).map(String), this.title(x)].some(f => f && known.has(f)))) continue;
          if (/^(Richmond, Fred|Nashville, Chatt)/.test(r.o) && all > 50) continue;      // a railroad between two others, which print its trains as far as they go: nobody runs over it but with its engines
          const to = [runs[j - 1], runs[j + 1]].filter(Boolean).map(b => [way(hops.filter(i => says[i].get(b.o))), b.o]).sort((a, b) => b[0] - a[0])[0]; if (to && to[0] >= .6 * all) { for (let i = r.a; i <= r.z; i++) own[i] = to[1]; done = false; break; }
        }
        if (done) break;
      }
    }
    return own;
  }
  /**
   * Whose bus it is, stop by stop. A road belongs to nobody: the Santa Fe Trailways and the Pacific Greyhound both drive from Los Angeles to San Francisco, and a bus is of the company whose table has it. Of several that print it, it is the one that serves the towns there; and
   * where none of them does, because its table only follows the bus on into another company's country, the one of the same system that does: Pittsburgh to New York in a table of the Northland Greyhound is the Pennsylvania Greyhound. A bus that a railroad prints beside a bus company is that company's.
   */
  driven(v, printers) {
    if (!this.railroads) { this.railroads = new Set(); for (let x = 0; x < this.printed; x++) if (this.isTrain(x)) this.railroads.add(this.operator(x)); } const road = [...printers].filter(o => o && !this.railroads.has(o)); if (road.length) printers = new Set(road);
    const system = o => /Greyhound/.test(o) ? 1 : /Trailways|^Carolina Coach|^Continental Bus/.test(o) ? 2 : 0, kin = new Set([...printers].map(system).filter(Boolean)), home = (a, b) => { const A = this.served(a.p, false), B = this.served(b.p, false), out = new Map(); for (const [o, n] of A) if (B.has(o)) out.set(o, Math.min(n, B.get(o))); return out; };
    const hops = v.map((q, i) => {
      const [a, b] = i < v.length - 1 ? [q, v[i + 1]] : [v[i - 1] || q, q], print = this.operator(q.x), out = new Map([[printers.has(print) ? print : road[0], .5]]), all = home(a, b), most = Math.max(0, ...all.values()), at = [...all].filter(([, n]) => n >= 1 && n >= .03 * most), mine = at.filter(([o]) => printers.has(o)), l = mine.length ? mine : at.filter(([o]) => kin.has(system(o))), top = Math.max(1, ...l.map(([, n]) => n));
      for (const [o, n] of l) out.set(o, (out.get(o) || 0) + 1 + n / top); return out;
    });
    const firms = [...new Set(hops.flatMap(m => [...m.keys()]))], back = [], change = 4; let sum = firms.map(o => hops[0].get(o) || 0);      // a change of company is worth it only for more than a stop or two
    for (const m of hops.slice(1)) { const top = sum.indexOf(Math.max(...sum)); back.push(firms.map((_, k) => sum[k] >= sum[top] - change ? k : top)); sum = firms.map((o, k) => Math.max(sum[k], sum[top] - change) + (m.get(o) || 0)); }
    const own = []; for (let k = sum.indexOf(Math.max(...sum)), i = v.length - 1; i >= 0; i--) { own[i] = firms[k]; if (i) k = back[i - 1][k]; } return own;
  }
  /** Puts down for the stops of a lane whose line the train is on (own), and where that changes the number it has there. */
  runsAs(v, own) {
    v.forEach((q, i) => {
      q.firm = own[i]; q.op = q.no = ''; if (i && own[i] === own[i - 1]) return; q.op = own[i];
      const index = this.minuteIndex(q.x).printed, part = [], met = new Map(); for (const r of v.slice(i, i + 12)) if (own[v.indexOf(r)] === own[i]) for (const c of index.get(r.p * DAY + mod(r.dep)) || []) { const y = this.tripOf[c]; if (this.operator(y) !== own[i] || this.figures(y).length !== 1 && !this.legNo(c)) continue; const at = met.get(y) || []; if (!at.length || c > at.at(-1) && this.P[c] !== this.P[at.at(-1)]) at.push(c); met.set(y, at); }
      for (const [y, at] of met) if (at.length > 1 || v.length < 3) part.push(...at.map(c => this.legNo(c) || this.figures(y)[0]));      // one table must meet it twice, in the same order: two trains can pass a town at the same minute
      const m = new Map(); part.forEach(n => m.set(n, (m.get(n) || 0) + 1)); const best = [...m].sort((a, b) => b[1] - a[1])[0]; q.no = best && (best[1] > 1 || v.length < 3) ? best[0] : '';
    });
  }
  /**
   * A train as a drawing: lanes of stops in order of time, the main run first, each hung on the stop where it leaves another lane or joins one.
   * Returns { nodes, lanes: [{ nodes, from, to }], links: [[a, b]], ways: [the nodes of each section in order], start, end }; u is minutes in Eastern time.
   */
  web(sections, colours = true, beyond = []) {
    const nodes = [], lanes = [], links = [], ways = [], placed = k => this.P[k.c] >= 0 && this.places[this.P[k.c]].lat !== undefined, far = (a, b) => this.miles(a.p, b.p);
    const lists = [];      // the zone is that of the whole state, and wrong at its edge: Covington 8:13 and Cincinnati 8:25 are in one, though most of Kentucky is an hour behind. What the printed clock puts later is later
    for (const s of sections) {
      const stops = []; for (const k of this.filled(s.calls)) if (placed(k)) {
        const p = this.P[k.c], u = k.t + 60 * (zone[this.places[p].state] ?? 1), x = k.from ?? k.x ?? this.tripOf[k.c], last = stops.at(-1);
        if (last?.p === p) { last.cs.push(k.c); last.dep = Math.max(last.dep, k.t); last.v = Math.max(last.v, u); } else if (!last || u >= last.v - 5 || k.t >= last.dep) stops.push({ p, c: k.c, cs: [k.c], u: Math.max(u, last?.v ?? u), v: Math.max(u, last?.v ?? u), arr: k.t, dep: k.t, x });
      }
      // a stop or two half a day before the rest, or after it, was misread. A bus may need six hours from Boston to Albany
      const slow = stops.length && this.isTrain(stops[0].x) ? 28 : 20, idle = i => i > 0 && i < stops.length && stops[i].u - stops[i - 1].v > 300 && far(stops[i - 1], stops[i]) / ((stops[i].u - stops[i - 1].v) / 60) < slow;
      for (const i of [3, 2, 1]) if (stops.length > 2 * i + 2 && idle(i)) { stops.splice(0, i); break; } for (const i of [3, 2, 1]) if (stops.length > 2 * i + 2 && idle(stops.length - i)) { stops.splice(-i); break; }
      if (stops.length > 1) lists.push(stops);
    }
    // Gary 6:45 PM, Reno 11:11 AM: a table that only says where the cars go. The train that has them in between is one of the others here
    for (const l of lists) for (let i = 1; i < l.length; i++) {
      const a = l[i - 1], b = l[i], D = far(a, b); if (!(D >= 200)) continue; let best = null;
      for (const o of lists) if (o !== l) {
        const v = o.filter(q => q.u > a.v && q.v < b.u && q.p !== a.p && q.p !== b.p && far(a, q) + far(q, b) < 1.3 * D + 30); if (v.length < 2 || best && v.length <= best.length) continue;
        let way = far(a, v[0]) + far(v.at(-1), b), ok = true; v.forEach((q, j) => { if (j) { const m = far(v[j - 1], q); way += m; if (m > 85 * Math.max(20, q.u - v[j - 1].v) / 60) ok = false; } }); if (ok && way < 1.3 * D + 30 && far(a, v[0]) + far(v.at(-1), b) < .75 * D) best = v;
      }
      if (best) { l.splice(i, 0, ...best.map(q => ({ ...q, cs: [...q.cs] }))); i += best.length; }
    }
    for (const stops of lists) {
      const way = stops.map((q, i) => { const n = nodes.filter(n => n.p === q.p && !((!i || i === stops.length - 1) && this.parted(n.cs, q.cs)) && n.u - q.v <= 25 && q.u - n.v <= 25).sort((a, b) => Math.abs(a.u - q.u) - Math.abs(b.u - q.u))[0]; if (n) { n.cs.push(...q.cs); n.v = Math.max(n.v, q.v); n.dep = Math.max(n.dep, q.dep); } return n || q; });
      let side = null; for (let i = 0; i < way.length;) {
        if (way[i].lane) { const a = way[i - 1], b = way[i]; if (a && a.lane !== b.lane && !links.some(l => l[0] === a && l[1] === b) && !(b.lane.from === a && b.lane.nodes[0] === b) && !(a.lane.to === b && a.lane.nodes.at(-1) === a)) links.push([a, b]); i++; continue; }
        let j = i; while (j < way.length && !way[j].lane) j++; const fresh = way.slice(i, j), a = way[i - 1], b = way[j]; i = j;
        // stops on the way of a lane that is there already belong in it
        const long = l => l.reduce((m, q, k) => m + (k ? far(l[k - 1], q) : 0), 0), run = [a, ...fresh, b]; let on = a && b && a.lane === b.lane && b.u >= a.u && !fresh.some(q => a.lane.nodes.some(o => o.p === q.p)) && long(run) < 1.25 * far(a, b) + 8;
        // not if the lane has stops of another way in between: the Texas Special goes by Dallas, and by Denton and Fort Worth, from Denison to Waco
        if (on) { const v = a.lane.nodes, there = v.slice(v.indexOf(a), v.indexOf(b) + 1); const both = Math.max(long(there), long(run));
          // nor if the one is at a town of its own while the other is on the way there: by Newark and Elizabeth, and by ferry and Bayonne, to Elizabethport
          if (there.length > 2 && (fresh[0].u < a.u || long([a, ...[...there.slice(1, -1), ...fresh].sort((p, q) => p.u - q.u || p.v - q.v), b]) > both + Math.min(12 + .15 * both, .45 * both))) on = false; }
        // a column that prints two branches turn by turn: one branch beside the line, not many loops
        if (!on && a && side && side.from?.lane === a.lane && (!b || b.lane === a.lane) && side.to && a.u >= side.nodes[0].u && a.u - side.to.u <= 150) { side.to = b || null; for (const q of fresh) { q.lane = side; q.id = nodes.length; nodes.push(q); side.nodes.push(q); } side.nodes.sort((p, q) => p.u - q.u); continue; }
        // what is at its first town before the line is where it would leave it, or too soon after, begins there itself: Newark 12:10, Jersey City 12:12
        const lane = on ? a.lane : side = { nodes: [], from: a && !(b && far(a, fresh[0]) > 1.7 * (fresh[0].u - a.u + 1)) ? a : null, to: b || null }; if (!on) lanes.push(lane);
        for (const q of fresh) { q.lane = lane; q.id = nodes.length; nodes.push(q); lane.nodes.push(q); } lane.nodes.sort((p, q) => p.u - q.u || p.v - q.v);
      }
      ways.push(way);
    }
    // out of a stop and back to it while the train waits there: a train that only leaves from it, or only comes to it. The nearer end is the true one
    for (const l of lanes) if (l.from && l.from === l.to && l.nodes.length > 1) { if (far(l.from, l.nodes[0]) <= far(l.nodes.at(-1), l.to)) l.to = null; else l.from = null; }
    // one stop out and back again is a misread time; what hangs on nothing is another train
    const lost = new Set(), drop = l => { lost.add(l); l.nodes.forEach(q => { q.lost = true; }); };
    for (const l of lanes) if (l.from && l.to && l.from.lane === l.to.lane && l.nodes.length < 2) drop(l);
    for (const l of lanes) if (!lost.has(l)) {
      const v = this.unloop(l.nodes); if (!v.gone.length) continue; const tie = (q, n) => { q.lost = true; const i = l.nodes.indexOf(q), next = l.nodes.slice(i + 1).find(o => !o.lost), last = l.nodes.slice(0, i).findLast(o => !o.lost); for (const o of lanes) { if (o.from === q) o.from = o.nodes.length && n.u > o.nodes[0].u + 5 ? last || null : n; if (o.to === q) o.to = o.nodes.length && n.v < o.nodes.at(-1).v - 5 ? next || null : n; } }; for (const [q, stay] of v.gone) tie(q, stay);
      l.nodes = v.l.filter((q, i, w) => { const last = i ? w[i - 1] : null; if (last?.p !== q.p) return true; let a = i - 1; while (a && w[a - 1].p === q.p) a--; const n = w[a]; n.cs.push(...q.cs); n.v = Math.max(n.v, q.v); n.dep = Math.max(n.dep, q.dep); tie(q, n); for (const w of ways) { const k = w.indexOf(q); if (k >= 0) { if (w.includes(n)) w.splice(k, 1); else w[k] = n; } } return false; });
    }
    const tied = new Set(lanes.slice(0, 1)); for (let more = true; more;) { more = false; for (const l of lanes) if (!tied.has(l) && !lost.has(l) && ([l.from, l.to].some(q => q && !q.lost && tied.has(q.lane)) || lanes.some(o => tied.has(o) && (o.from?.lane === l || o.to?.lane === l)) || links.some(([a, b]) => !a.lost && !b.lost && (a.lane === l && tied.has(b.lane) || b.lane === l && tied.has(a.lane))))) { tied.add(l); more = true; } }
    for (const l of lanes) { if (!tied.has(l) && !lost.has(l)) drop(l); } for (const l of lanes) { if (l.from?.lost) l.from = null; if (l.to?.lost) l.to = null; }
    const keep = l => l.filter(q => !q.lost), clean = keep(nodes), some = lanes.filter(l => !lost.has(l)); for (const l of some) this.leaves(l.nodes); this.straighten(some); this.untied(some); const pairs = links.filter(l => keep(l).length === 2 && l[0].lane.to !== l[1] && l[1].lane.from !== l[0]), seen = new Set(), runs = ways.filter(w => w.filter(q => q.lost).length < .3 * w.length).map(keep).filter(w => { const k = w[0].id + '>' + w.at(-1).id; return w.length > 1 && !seen.has(k) && seen.add(k); });
    if (colours) for (const l of some) this.runsAs(l.nodes, this.owned(l.nodes, new Set(clean.map(q => this.operator(q.x))), [l.from, l.to]));
    // beyond the train itself: through cars, or a connection
    for (const l of beyond) if (l.calls) {
      const to = l.kind === 'to', found = clean.filter(q => q.p === l.where && !q.lane.beyond).map(q => [q, to ? l.calls[0].t - q.arr : q.dep - l.calls.at(-1).t]).filter(v => v[1] > -30).sort((a, b) => a[1] - b[1])[0]?.[0]; if (!found) continue;
      // as long as the car is at the towns of the train at the same minutes, it runs in it: the one from Dallas joins at Houston, not at New Orleans
      const i = found.lane.nodes.indexOf(found), on = to ? found.lane.nodes.slice(i) : found.lane.nodes.slice(0, i + 1), same = k => on.find(q => q.p === this.P[k.c] && Math.min(Math.abs(q.arr - k.t), Math.abs(q.dep - k.t)) <= 5), z = to ? l.calls.findLastIndex(same) : l.calls.findIndex(same), at = z < 0 ? found : same(l.calls[z]), calls = z < 0 ? l.calls : to ? l.calls.slice(z + 1) : l.calls.slice(0, z); if (!calls.length) continue;
      // Fort Worth 8:40 PM, Dallas 8:45 PM: no train is that fast, those are two ends of the way, each hangs on the stop before. Seen from the train outward
      const hang = a => ({ nodes: [], from: to ? a : null, to: to ? null : a, beyond: true, cars: l.cars }), own = [hang(at)]; let lane = own[0], tip = null;
      for (const k of to ? calls : calls.slice().reverse()) {
        const p = this.P[k.c], u = k.t + 60 * (zone[this.places[p].state] ?? 1); if (tip?.p === p) { tip.cs.push(k.c); tip.dep = Math.max(tip.dep, k.t); tip.arr = Math.min(tip.arr, k.t); tip.v = Math.max(tip.v, u); tip.u = Math.min(tip.u, u); continue; }
        const x = this.tripOf[k.c], q = { p, c: k.c, cs: [k.c], u, v: u, arr: k.t, dep: k.t, x, firm: this.operator(x), op: '', no: '', id: clean.length }, gone = tip && (to ? q.u - tip.v : tip.u - q.v); if (tip && k === (to ? calls.at(-1) : calls[0]) && gone < 20 && far(tip, q) > 15 && far(tip, q) > 100 * Math.max(gone, 0) / 60) own.push(lane = hang((to ? lane.nodes.at(-2) : lane.nodes[1]) || lane.from || lane.to));
        q.lane = lane; lane.nodes[to ? 'push' : 'unshift'](q); clean.push(q); tip = q;
      }
      for (const v of own) { v.nodes.forEach((q, i) => { if (!i || v.nodes[i - 1].firm !== q.firm) q.op = q.firm; }); some.push(v); runs.push(to ? [v.from, ...v.nodes] : [...v.nodes, v.to]); }
    }
    return { nodes: clean, lanes: some, links: pairs, ways: runs, start: Math.min(...clean.map(q => q.u)), end: Math.max(...clean.map(q => q.v)) };
  }
}

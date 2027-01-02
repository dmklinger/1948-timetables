// Where the cars of the trains go, by what the railroads say of their equipment (work/cars.json, tools/cars.py): "No. 19-The Chief. Sleeping Cars, Chicago to Phoenix". Used by parallel.mjs.
const plain = s => s.toLowerCase().replace(/^saint /, 'st. ').replace(/[^a-z]/g, ''), NEAR = 14, SHORT = 30, CITY = 100;      // pages, for the lists of a company stand before or behind its tables; minutes; thousands of people
const initials = o => ((o.match(/\((.+)\)/)?.[1] || o).match(/\b[A-Z](?=[a-z])(?!ail|ines|ompany|ystem)/g) || []);      // C B Q
const theirs = (line, no, o) => { const m = line.match(new RegExp(`((?:[A-Z]\\W{1,4}){2,}|Santa Fe )No\\W{0,3}${no}\\b`)); return !!m && !m[1].replace(/\W/g, '').endsWith(initials(o).join('')); };      // "from C. B. & Q. No. 40", in the list of another company
// "from So. Ry. No. 4 at Cincinnati", "in N. Y. C. No. 306 from Toledo", "on Penna. No. 79 to Chicago", "(No. 31 from Little Rock.)": another train has the same cars, before or after
const SAY = /(?:\b(from|in|on|to|by)\s+|\()((?:[A-Z][\w.&' ]{0,40}?(?:-[A-Z][\w.&' ]{0,24})? )?)(?:[Tt]rains? )?(?:Nos?\.?|Trains?|#) ?(\d{1,4}(?:-\d{1,4})*),?\s+(at|from|to|beyond)\s+([A-Z][A-Za-z.' ]+?)(?=\W*(?:[,;|()[\]]|$|\band\b|\bthence\b|\. [A-Z]|arriv|leav|open|daily|No\.))/gi;
const SHORTS = { so: /^Southern R/, southern: /^Southern R/, penna: /^Pennsylvania R/, pennsylvania: /^Pennsylvania R/, erie: /^Erie/, rutland: /^Rutland/, newhaven: /^New York, New H/, frisco: /^St. Louis-San/, ri: /^Chicago, Rock/, rockisland: /^Chicago, Rock/, mopac: /^Missouri Pac/, santafe: /^Atchison/, milwaukee: /^Chicago, Milw/, burlington: /^Chicago, Burl/, alton: /^(Alton|Gulf, M)/, mkt: /^Missouri-K/, lv: /^Lehigh V/, bm: /^Boston and M/, cv: /^Central V/, cn: /^Canadian N/, cp: /^Canadian P/, rfp: /^Richmond, F/, lackawanna: /^Delaware, L/, wabash: /^Wabash/, cofga: /^Central of G/, cngw: /^Chicago Great/, ple: /^(Pittsburgh (&|and) L|New York C)/ };
const push = (m, k, v) => (m.get(k) || m.set(k, []).get(k)).push(v);

export class Cars {
  /** n: a Network; list: [page, numbers over the list, names over it, from, to, kind, numbers in the line: (on No. 47 from Ash Fork), line] */
  constructor(n, list) {
    Object.assign(this, { n, of_: new Map(), lists: new Map(), towns: [], dropped: new Map(), named: new Map(), served: new Map(), calls: new Map() }); const firms = new Map(), { calls } = this, trains = n.trips.filter(v => n.isTrain(v.runs[0]));
    for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) { const { page } = n.source(x); (firms.get(page) || firms.set(page, new Set()).get(page)).add(n.operator(x)); }
    for (const v of trains) for (const no of this.numbers(v)) { const k = `${n.ownerOf(v)}|${no}`, s = calls.get(k) || calls.set(k, new Set()).get(k); for (const q of n.stopsOf(v)) s.add(this.town(q.p)); }
    n.places.forEach((q, p) => push(this.named, this.town(p), p)); for (const v of trains) { const o = n.ownerOf(v), m = this.served.get(o) || this.served.set(o, new Map()).get(o); for (const p of new Set(n.stopsOf(v).map(q => q.p))) m.set(p, (m.get(p) || 0) + 1); }
    const pages = [...firms.keys()].sort((a, b) => a - b), near = page => { const l = new Set(firms.get(page) || []); for (const p of [pages.findLast(p => p < page), pages.find(p => p > page)]) if (p && Math.abs(p - page) <= NEAR) for (const o of firms.get(p)) l.add(o); return [...l]; };
    const all = this.all = list.map(([page, nos, names, from, to, kind, also, line]) => ({ page, from: plain(from), to: plain(to), kind, line: line.replace(/(?<=\d)o\b/g, '0'), names, joined: nos.some(k => k.includes('-')), block: [page, ...nos, ...names].join(), nos: [...new Set(nos.flatMap(k => k.split('-')))], also: also.flatMap(k => k.split('-')) })), by = new Map(); for (const e of all) push(by, e.page, e);
    // whose list it is: the company whose trains with these numbers are in these towns
    for (const [page, l] of by) {
      const worth = near(page).map(o => [o, l.reduce((k, e) => k + (e.nos.some(no => { const s = calls.get(`${o}|${no}`); return s && s.has(e.from) + s.has(e.to); }) ? 1 : 0), 0)]), most = Math.max(...worth.map(w => w[1]), 0), own = worth.filter(w => w[1] >= .6 * most).map(w => w[0]);
      for (const e of l) { const pull = (p, q) => ((n.places[p]?.pop || 0) + 1) * ((n.places[q]?.pop || 0) + 1) / ((n.miles(p, q) ?? 1e4) + 1) ** 1.5, [p, q] = this.meant(e.from, own).flatMap(p => this.meant(e.to, own).map(q => [p, q])).reduce((x, y) => pull(...y) > pull(...x) ? y : x); e.firms = own; e.at = { [e.from]: p, [e.to]: q };      // big and near: Rocky Mount to Wilmington is in North Carolina, New York to Portland in Maine
        for (const t of e.names) push(this.lists, t, e); for (const o of own) { for (const no of new Set([...e.nos, ...e.also.filter(no => !theirs(e.line, no, o))])) push(this.lists, `${o}|${no}`, e); if (!e.nos.length && !e.names.length && (e.kind === 'sleep' || /through (car|pullman|sleep|coach)/i.test(e.line))) push(this.lists, `${o}|`, e); } }
    }
  }
  /** Is a company meant by these letters in a list: "S. P.-C. R. I. & P.", "New Haven", "Adk. Div." (then it is the one whose list it is)? */
  meansIt(s, o, firms) {
    if (!s.trim() || /\bdiv/i.test(s)) return firms.includes(o); const own = initials(o).join('').toLowerCase();
    return s.split(/-(?=[A-Z])|\bto\b/).some(t => { const k = t.replace(/\b(Ry|R\. ?R|Rwy|Lines?|train)\b\.?/gi, '').toLowerCase().replace(/\band\b|[^a-z]/g, ''); return !!k && (k.length > 1 && k === own || !!SHORTS[k]?.test(o)); });
  }
  /** What the lists say in so many words of two trains: [{ one: the trains that bring the cars, two: those that take them on, towns: the places that are meant, from, to: where the cars go, e }] */
  spoken() {
    const { n } = this, by = new Map(), out = []; for (const v of n.trips) if (n.isTrain(v.runs[0])) for (const no of this.numbers(v)) push(by, no, v); const of_ = (nos, ok) => [...new Set(nos.flatMap(no => by.get(no) || []))].filter(v => ok(n.ownerOf(v)));
    for (const e of this.all) if (e.nos.length && e.firms) for (const m of e.line.matchAll(SAY)) {
      const t = plain(m[5].trim()), towns = this.named.get(t) || this.named.get(t.replace(/^ft\. ?/, 'fort')) || this.named.get(t.replace(/^fort/, 'ft')); if (!towns) continue;
      const own = of_(e.nos, o => e.firms.includes(o)), other = of_(m[3].split('-'), o => this.meansIt(m[2], o, e.firms)).filter(v => !own.includes(v)), before = m[1]?.toLowerCase() === 'from' || m[4].toLowerCase() === 'to'; if (!own.length || !other.length) continue;
      out.push({ one: before ? other : own, two: before ? own : other, its: own, towns, from: e.at[e.from], to: e.at[e.to], e });
    } return out;
  }
  /** The sleepers, parlor cars and coaches that stand in the list over the number of a train: [{ v, e }]. */
  carried() {
    const { n } = this, out = [], seen = new Set(); for (const v of n.trips) if (n.isTrain(v.runs[0])) { const o = n.ownerOf(v), nos = this.numbers(v); for (const e of this.all) if (/sleep|coach|parlor/.test(e.kind) && e.firms?.includes(o) && e.nos.some(k => nos.includes(k))) { const k = `${v.id} ${e.from} ${e.to}`; if (!seen.has(k)) { seen.add(k); out.push({ v, e }); } } } return out;
  }
  numbers(v) { return this.n.numberOf(v).split(/\W+/).filter(Boolean); }
  /** The places that companies may mean by a name: those that their trains come to often, and a city that is much bigger. The Miami of the Frisco is the one in Florida, though it has a station in that in Oklahoma. */
  meant(t, firms) {
    const { places } = this.n, all = this.named.get(t) || [-1], calls = p => firms.reduce((k, o) => k + (this.served.get(o)?.get(p) || 0), 0), most = Math.max(...all.map(calls)), size = p => places[p]?.pop || 0, big = all.reduce((a, b) => size(b) > size(a) ? b : a);
    const l = all.filter(p => most && calls(p) > .2 * most); return !l.length ? [big] : l.includes(big) || size(big) < CITY || size(big) < 5 * Math.max(...l.map(size)) ? l : [...l, big];
  }
  town(p) { return p < 0 ? '' : this.towns[p] ??= plain(this.n.places[p].name); }
  /** What the lists say of a train: { ways: its cars, by '<from> <to>', under: the names of trains over these, listed: whether there is one of it, full: whether that says all of it, being over its number, or by its own company or without numbers over its name: that of No. 115 of the Pennsylvania, Vacationer, does not for the Vacationer of another railroad, own: the towns of its lines }. Those over its number, with all that stand there (else_: neither of the two towns is on its line: Washington to Dallas, in No. 3 from Harrisburg to St. Louis; it takes a second train that says so), those over its name, and those of its company that name no train (any), which say something only of cars whose whole way is here; and those of its return the other way, for the cars come back. */
  of(v) {
    let l = this.of_.get(v); if (l) return l; l = this.alone(v); const w = this.n.returnOf(v), ways = new Map(l.ways), under = new Map(l.under); if (w?.turn === v.id) { const back = this.alone(w); for (const e of back.ways.values()) { const k = `${e.to} ${e.from}`; const own = ways.get(k); ways.set(k, own ? { ...own, also: [...own.also, ...e.also] } : { ...e, from: e.to, to: e.from }); under.set(k, [...under.get(k) || [], ...back.under.get(`${e.from} ${e.to}`) || []]); } } l = { ...l, ways, under }; this.of_.set(v, l); return l;
  }
  alone(v) {
    const { n } = this, title = v.title?.replace(/ \([^()]*\)$/, ''), o = n.ownerOf(v), called = new Set(n.stopsOf(v).map(q => q.p)), its = e => [e.from, e.to].some(t => called.has(e.at[t])) || e.names.includes(title) && this.numbers(v).some(no => e.nos.includes(no)), all = k => { const l = this.lists.get(k) || [], has = new Set(l.filter(its).map(e => e.block)); return [...l.filter(its), ...(k.endsWith('|') ? [] : l.filter(e => !its(e) && has.has(e.block)).map(e => ({ ...e, else_: true })))]; }, own = [...this.numbers(v).flatMap(no => all(`${o}|${no}`)), ...(v.title ? all(title) : [])];
    const under = new Map(); for (const e of own) for (const s of e.names) push(under, `${e.from} ${e.to}`, s); return { under, own: n.mine(v).map(l => l.nodes.map(q => q.p)), listed: own.some(e => /sleep|coach|parlor/.test(e.kind)), full: own.some(e => /sleep|coach|parlor/.test(e.kind) && (e.names.includes(title) && (!e.nos.length || e.firms.includes(o)) || this.numbers(v).some(no => e.nos.includes(no)))), ways: new Map([...all(`${o}|`).map(e => ({ ...e, any: true })), ...own].map(e => [`${e.from} ${e.to}`, e])) };
  }
  /** The trains that are said to have the same cars, by '<from> <to>': [[the train, its list, the names over that, the numbers over it where there are no names, the company that says so]]. The last are those that such a list has only by a number, as it goes on: 332, 74-59 from Montreal to New York, in the list of the Central Vermont */
  sharing() {
    const { n } = this, trains = n.trips.filter(v => n.isTrain(v.runs[0])), m = new Map(), by = new Map(); for (const v of trains) { for (const no of this.numbers(v)) push(by, no, v); for (const [k, e] of this.of(v).ways) if (!e.any && /sleep|coach|parlor/.test(e.kind)) push(m, k, [v, e, this.of(v).under.get(k) || [], e.names.length ? [] : e.nos, n.ownerOf(v)]); }
    for (const l of m.values()) { const had = new Set(l.map(([v]) => v)); for (const [, e, , nos, firm] of l.slice()) if (e.joined) for (const w of nos.flatMap(no => by.get(no) || [])) if (!had.has(w)) { had.add(w); l.push([w, e, [], nos, firm]); } } return m;
  }
  /** Does a line in a list of a company (firm) name this train, "from C. B. & Q. No. 40"? Or its return, for that has the same cars back. */
  told(e, v, firm) {
    const o = this.n.ownerOf(v), short = initials(o); return [v, this.n.returnOf(v)].some(w => w && this.numbers(w).some(k => e.also.includes(k))) && (o === firm || short.length > 1 && new RegExp(`\\b${short.join('\\W{1,4}')}\\b`).test(e.line));
  }
  /** Does a list with these numbers over it say that the one train goes on as the other? Of one company, or under the same number, or under one that the company whose list it is has not itself. */
  onto(v, w, nos, firm) {
    const { n } = this, [a, b] = [v, w].map(q => this.numbers(q).filter(k => nos.includes(k))); return a.length > 0 && b.length > 0 && (n.ownerOf(v) === n.ownerOf(w) || a.some(k => b.includes(k)) || [...a, ...b].some(k => !this.calls.has(`${firm}|${k}`)));
  }
  /**
   * What of the ways over several trains cars really go: [{ vs, ws, go: [the town they come from, the town they go to, whether a list says so] }], each from the first of the two to the last. all: [{ vs: the trains one after the other, ws: the stops of each, from where it takes the cars over }].
   * No list has them where they only meet: passengers change there. Where there is none of either train it is one that goes on under its name or its number, or is there within half an hour, and does not only come back. The way home is the same: they do both ways or neither.
   */
  ways(all) {
    // where one page has the first part of a way and another one the rest, the two are one: from Washington with No. 539 to No. 3 of the Pennsylvania, and with that to the Sunshine Special
    const { n } = this, found = all.map(({ vs, ws }) => this.said(vs, ws)), ids = vs => vs.map(v => v.id).join('>'), had_ = new Set(all.map(c => ids(c.vs))), rest = new Map(); all = all.slice(); all.forEach(({ vs, ws }, i) => { for (const r of found[i]) if (r.ends && !r.begins && !r.a[0]) push(rest, `${r.key} ${vs[0].id}`, { vs, ws }); });
    for (const [i, { vs, ws }] of [...all.entries()]) for (const r of found[i]) if (r.begins && !r.ends && r.z[0] === vs.length - 1) for (const o of rest.get(`${r.key} ${vs.at(-1).id}`) || []) { const w = ws.at(-1), k = w.findIndex(q => q.p === o.ws[0].at(-1).p), l = [...vs, ...o.vs.slice(1)]; if (k < 1 || new Set(l).size < l.length || had_.has(ids(l))) continue; had_.add(ids(l)); const c = { vs: l, ws: [...ws.slice(0, -1), w.slice(0, k + 1), ...o.ws.slice(1)] }; all.push(c); found.push(this.said(c.vs, c.ws)); }
    const best = new Map(), out = [], sure = all.map(() => new Set()), known = new Map(); for (const l of found) for (const r of l) for (const v of r.by) { const k = `${v.id} ${r.key}`; best.set(k, Math.max(best.get(k) ?? -9, r.worth)); }
    const joint = (x, y) => `${x.id}>${y.id}`, set = (k, s) => known.set(k, Math.max(known.get(k) || 0, s)), apart = ({ vs, ws }, i) => this.across(vs[i - 1], vs[i], ws[i][0].p), back = ({ ws }, i) => ws[i - 1].slice(0, -1).some(q => q.p === ws[i].at(-1).p) || ws[i].slice(1).some(q => q.p === ws[i - 1][0].p);      // known: 2 by a list, 1 by its name, its number or the time, 0 they only meet
    const put = ({ vs, ws }, had, [i, k], [j, m], go) => { const key = [i, k, j, m, ...go].join(); if (had.has(key)) return; had.add(key); const w = ws.slice(i, j + 1); w[0] = w[0].slice(k); w[w.length - 1] = ws[j].slice(j === i ? k : 0, m + 1); out.push({ vs: vs.slice(i, j + 1), ws: w, go }); };
    for (const c of all) if (c.told) { const [f, t] = c.told, a = Math.max(0, c.ws[0].findIndex(q => q.p === f)), k = c.ws.at(-1).findLastIndex(q => q.p === t), z = k > 0 ? k : c.ws.at(-1).length - 1; set(joint(...c.vs), 2); put(c, new Set(), [0, a < c.ws[0].length - 1 ? a : 0], [1, z], [c.ws[0][a].p, c.ws[1][z].p, true]); out.at(-1).told = true; }      // a list names the other train by its number
    all.forEach((c, h) => {
      // what the tables print as one train, with a branch or under two numbers (units.mjs), is one all the way, though the lists have its sleeping cars only for a part: No. 703 of the Will Rogers goes to Paris, and the sleeper to Fort Smith
      if (c.vs.length > 1 && c.vs.every((v, i) => !i || this.kin(c.vs[i - 1], v) && !back(c, i))) put(c, new Set(), [0, 0], [c.vs.length - 1, c.ws.at(-1).length - 1], [c.ws[0][0].p, c.ws.at(-1).at(-1).p, false]);
      const had = new Set(), cut = c.vs.map((v, i) => i > 0 && apart(c, i)); found[h] = found[h].filter(r => !(r.worth < 1 && r.by.every(v => this.of(v).ways.get(r.key).else_)) && !cut.some((k, i) => k && i > r.a[0] && i <= r.z[0])); for (const r of found[h]) if (r.by[r.worth < 1 ? 'every' : 'some'](v => best.get(`${v.id} ${r.key}`) === r.worth)) { for (let i = r.a[0] + 1; i <= r.z[0]; i++) { sure[h].add(i); set(joint(c.vs[i - 1], c.vs[i]), 2); } put(c, had, r.a, r.z, [r.from, r.to, true]); }
      for (let i = 1; i < c.vs.length; i++) set(joint(c.vs[i - 1], c.vs[i]), !cut[i] && !back(c, i) && this.same(c.vs[i - 1], c.vs[i], c.ws[i][0].p, ((c.ws[i][0].dep - c.ws[i - 1].at(-1).arr) % 1440 + 1440) % 1440) ? 1 : 0);
    });
    const home = v => { const w = n.returnOf(v); return w?.turn === v.id && w; }, goes = (x, y) => { const s = known.get(joint(x, y)), [a, b] = [home(y), home(x)], m = s < 2 && a && b ? known.get(joint(a, b)) ?? s : s; return m === 2 || s && m ? s || 1 : 0; };
    all.forEach((c, h) => { const { vs, ws } = c, had = new Set(), on = i => !sure[h].has(i) && !apart(c, i) && !back(c, i) && goes(vs[i - 1], vs[i]); for (let i = 1; i < vs.length; i++) {
      if (sure[h].has(i)) continue; if (!on(i)) { if (!goes(vs[i - 1], vs[i])) this.dropped.set(joint(vs[i - 1], vs[i]), [vs[i - 1], vs[i], ws[i][0].p]); continue; }
      const a = i - 1; while (i < vs.length - 1 && on(i + 1)) i++; if (vs.slice(a + 1, i + 1).some((v, k) => known.get(joint(vs[a + k], v)) < 2)) put(c, had, [a, 0], [i, ws[i].length - 1], [ws[a][0].p, ws[i].at(-1).p, false]);      // else the lists have where its cars go, and it is not here
    } }); return out;
  }
  /** Were two trips one until units.mjs cut them? */
  kin(x, y) { const k = this.n.kin?.get(x.id); return k !== undefined && k === this.n.kin.get(y.id); }
  /** Are two trains each other's way back? An odd number beside an even one does not say so: the cars from Louisville to New York come with No. 327 of the St. Louisan and go on with No. 32. */
  home(x, y) { return this.n.returnOf(x) === y && this.n.returnOf(y) === x; }
  /** Do two trains use stations in a town that no cars go between (stations.txt)? Those of the New Haven that come to Grand Central hand nothing over to the Pennsylvania. */
  across(x, y, p) {
    const { n } = this, only = n.split.get(p); if (!only) return false; const [a, b] = [x, y].map(v => new Set(n.mine(v).flatMap(l => l.nodes).filter(q => q.p === p).flatMap(q => n.halts(q)).map(q => n.stn[q.c]).filter(s => s >= 0)));
    return a.size > 0 && b.size > 0 && ![...a].some(s => b.has(s)) && (!only.size || [...a, ...b].some(s => only.has(s)));
  }
  /** The ways of cars, by the lists, that lead over more than one train of a chain: [{ key: '<from> <to>', from, to, a, z: where they begin and end in it, begins and ends: whether they do so there, in a train that has the town itself, or farther on, by: the trains that list them, worth: how many of the chain do, less those that have a list without them; one that names no train counts half for a train that has a list of its own, and does not say that it is this one: the coaches of the Pennsylvania to Miami go with the Champion, not with the Colonial }] */
  said(vs, ws) {
    const { n } = this, out = new Map(), last = ws.map(w => w.length - 1), first = p => { for (let i = 0; i < ws.length; i++) { const k = ws[i].findIndex(q => q.p === p); if (k >= 0) return k === last[i] && i < ws.length - 1 ? [i + 1, 0] : [i, k]; } }, end = p => { for (let i = ws.length - 1; i >= 0; i--) { const k = ws[i].findLastIndex(q => q.p === p); if (k >= 0) return !k && i ? [i - 1, last[i - 1]] : [i, k]; } };
    const whole = ({ from, to, at }) => vs.some(v => this.of(v).own.some(l => { const i = l.indexOf(at[from]); return i >= 0 && l.indexOf(at[to], i) > i; })), far = (p, q) => n.miles(p, q.p) ?? 1e4, beyond = (p, near, off, o, rest) => p >= 0 && far(p, off) - far(p, near) > .3 * n.miles(off.p, near.p) && !rest.some(v => this.of(v).own.some(l => l.some(q => (n.miles(p, q) ?? 1e4) < far(p, near) - 5))) && far(p, near) + n.miles(near.p, o) < 1.2 * (n.miles(p, o) || 0) + 30;
    vs.forEach((v, h) => { for (const [key, e] of this.of(v).ways) {
      if (whole(e)) continue; const at = [e.from, e.to].map(t => e.at[t]); let a = first(at[0]), z = end(at[1]), from = a && ws[a[0]][a[1]].p, to = z && ws[z[0]][z[1]].p;      // cars that stay in one train do not say that it hands any over
      // from beyond what is here of their train, or on from there: at the town that is the nearest to it, if none of the others comes nearer. Cars to Houston leave the Texas and Pacific at Longview, not at Dallas, and those of the Chief to San Diego do not go by Phoenix
      const on_ = (i, p) => this.of(vs[i]).own.some(l => l.includes(p)), size = q => n.places[q.p]?.pop || 0, nearest = p => { const k = ws[h].reduce((k, q, i) => far(p, q) < far(p, ws[h][k]) ? i : k, 0), most = 1.08 * far(p, ws[h][k]) + 10; return size(ws[h][k]) >= 10 ? k : ws[h].reduce((k, q, i) => far(p, q) <= most && size(q) >= 20 && size(q) > size(ws[h][k]) ? i : k, k); };      // about as near and a city: the cars to Corpus Christi leave at Houston, not at Texas City Junction
      if (!a && !e.any && z?.[0] > h) { const p = at[0], k = nearest(p); if (k < last[h] && beyond(p, ws[h][k], ws[h].at(-1), to, vs.slice(h + 1))) { a = [h, k]; from = p; } } else if (!z && !e.any && a?.[0] < h) { const p = at[1], k = nearest(p); if (k && beyond(p, ws[h][k], ws[h][0], from, vs.slice(0, h))) { z = [h, k]; to = p; } }
      if (!a || !z || a[0] >= z[0] || h < a[0] || h > z[0]) continue; const on = vs.slice(a[0], z[0] + 1), by = on.filter(v => this.of(v).ways.has(key)), firms = new Set(by.map(v => n.ownerOf(v))), without = on.filter(v => !by.includes(v) && this.of(v).full && !by.some(w => (g => g.joined && this.numbers(v).some(k => g.nos.includes(k)) || this.told(g, v, n.ownerOf(w)))(this.of(w).ways.get(key)))); if (without.some(v => firms.has(n.ownerOf(v))) || without.length && by.every(v => this.of(v).ways.get(key).any)) continue;      // a company says of each of its trains the same, and a list without a train nothing against one that has a list, nor does that of a train that the other list has by its number, or names: from C. B. & Q. No. 40
      const loose = by.filter(v => this.of(v).full && this.of(v).ways.get(key).any), sure = by.filter(v => !loose.includes(v)), worth = by.length - loose.length / 2 - without.length, o = out.get(key); if (worth >= 0 && !(o && o.z[0] - o.a[0] >= z[0] - a[0])) out.set(key, { key, from, to, a, z, by: sure.length ? sure : by, begins: from === at[0] && on_(a[0], from), ends: to === at[1] && on_(z[0], to), worth: worth - (ws[a[0]][a[1]].p !== from) - (ws[z[0]][z[1]].p !== to) });      // the whole way rather than a part of it
    } });
    // no car goes back over the towns where it has been: one from Dallas to St. Louis does not go south to Waco with No. 1, to come by Dallas again with No. 2. One town twice may be a station where the train turns. Nor does any train hand its cars to the one that is its own way back
    const again = ({ a, z }) => { if (vs.slice(a[0] + 1, z[0] + 1).some((v, i) => this.home(vs[a[0] + i], v))) return true; const l = ws.slice(a[0], z[0] + 1).map((w, i, m) => w.slice(i ? 1 : a[1], i === m.length - 1 ? z[1] + 1 : undefined).map(q => q.p)), been = new Set(), twice = new Set(); for (const w of l) { for (const p of w) if (been.has(p)) twice.add(p); for (const p of w) been.add(p); } return twice.size > 1 || twice.has(l[0][0]) || twice.has(l.at(-1).at(-1)); };
    return [...out.values()].filter(r => { if (!again(r)) return true; if (process.env.SAY) console.log('BACK', vs.slice(r.a[0], r.z[0] + 1).map((v, i) => `${v.title || '-'} ${n.numberOf(v)} from ${n.places[(i ? ws[r.a[0] + i][0] : ws[r.a[0]][r.a[1]]).p].label}`).join(' | '), '>', n.places[r.to].label); return false; });
  }
  /** Whether a train goes on as the next one though no list has its cars: under its name or its number, unless the lists of one of them have cars only as far as the town where they meet. The City of Portland goes to Portland, whatever its table says of Seattle. */
  same(x, y, p, wait) {
    if (this.kin(x, y)) return true;      // one train that was cut where its number changes, or where a branch leaves it (units.mjs)
    const { n } = this, l = [x, y].map(v => this.of(v).listed), only = (v, a, k) => {      // a: the end of its cars that is there, k: the stop at the other end of its line
      const ways = [...this.of(v).ways.values()].filter(e => !e.any).map(e => e.at[e[a]]), { own } = this.of(v), far = own[0].at(k); return ways.includes(p) && !ways.some(q => !own.some(o => o.includes(q)) && (n.miles(q, p) ?? 1e4) < (n.miles(q, far) ?? 1e4));
    }; if (only(x, 'to', 0) || only(y, 'from', -1)) return false;
    const nos = [x, y].map(v => this.numbers(v)), firm = n.ownerOf(x) === n.ownerOf(y);
    return !!x.title && x.title === y.title && !(firm && nos[0].some(a => nos[1].some(b => (a - b) % 2))) || nos[0].some(a => nos[1].includes(a)) || !l[0] && !l[1] && wait <= SHORT;      // an even number goes one way and an odd one the other
  }
}

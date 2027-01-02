// The last step of the trains: from work/runs0.json (tools/join_runs.mjs) to docs/data/runs.json. Every stretch goes to the one train whose it is (trips.mjs), what was printed for other days or with other minutes gets a page of its own (variants.mjs), and the
// pages of two trains that share cars show the same (parallel.mjs).  node tools/share_runs.mjs
import fs from 'fs'; import { Joiner } from './joining.mjs'; import { listed } from './sections.mjs'; import { Network, DAY, mod, strip } from '../docs/network.js'; import { TERMINALS } from './mirrors.mjs'; import { share } from './trips.mjs'; import { parallel } from './parallel.mjs'; import { units } from './units.mjs'; import { fill } from './fill.mjs'; import { hours } from './hours.mjs'; import { unseam } from './unseam.mjs'; const plain_ = site => Object.assign(net(site), { plain: true });
import { Cars } from './through.mjs'; import { Assembly } from './assemble.mjs'; import { restore } from './restore.mjs'; import { variants } from './variants.mjs'; import { crowded } from '../docs/timetables.js';
const data = new URL(`../${process.env.DATA || 'docs/data'}/`, import.meta.url), work = new URL('../work/', import.meta.url), json = (f, d = data) => JSON.parse(fs.readFileSync(new URL(f, d), 'utf8')), net = site => new Network(json('places.json'), json('network.json'), site), tally = {}, t_ = Date.now(), lap = what => console.log(what, Math.round((Date.now() - t_) / 1000), 's');
const assembly = new Assembly(new Joiner(json('places.json'), json('network.json')), json('trains.json', work)); assembly.legNumbers(); const atLine = new Map(); for (const l of assembly.legs) for (const g of l) for (let c = g.a; c <= g.b; c++) (atLine.get(c) || atLine.set(c, []).get(c)).push(g.z);
/** Of several trains with one name the plain address goes to the one between its terminals (terminals.txt), of these to one that has its way back: 'san-joaquin-daylight' is not the train from Portland that meets it. */
function first(w) {
  const label = c => w.places[w.P[c]]?.label;
  return [...TERMINALS].flatMap(([name, ends]) => {
    const l = w.named(name); if (l.length < 2) return [];
    const worth = v => { const h = w.headOf(v), at = [label(h.first), label(h.last)], tips = ends.filter(e => at.some(p => e.includes(p))).length; return 1e6 * tips + 5e5 * (w.returnOf(v)?.turn === v.id) + 1e4 * Math.min(40, v.tables.length) + (w.miles(w.P[h.first], w.P[h.last]) ?? 0); };
    return [l.reduce((a, b) => worth(b) > worth(a) ? b : a).id];
  });
}
const sharing = (site, kept) => share(site, Object.assign(net(site), { kept }), c => atLine.get(c) || [], z => assembly.of[z], z => assembly.titles[z], listed(net(site), true).tables);
// once to see what the trips have, and then with what they leave out
/** The trains that each bus meets, as the pages of the trains have it: [[bus, [[train, the town, whether the bus leaves from it]]]], the one with the shortest wait first. Of a train that is several trips in a line it is the one that has the town. */
function meetings(w) {
  const m = new Map(), gap = t => Math.abs(mod(t + DAY / 2) - DAY / 2); for (const v of w.trips) if (w.isTrain(v.runs[0])) { const web = w.diagram(v), own = new Map(w.mine(v).flatMap(l => l.nodes).map(q => [q.p, q])); for (const { lane, nodes, coach } of w.coaches(web)) {
    const [a, z] = [nodes[0], nodes.at(-1)], both = own.has(a.p) && own.has(z.p), s = strip(lane), begins = !lane.from && s[0] === a, ends = !lane.to && s.at(-1) === z, out = both && begins !== ends ? ends : own.has(a.p), q = own.get(out ? a.p : z.p), end = w.stem(coach).at(out ? 0 : -1); if (!q || both && w.miles(a.p, z.p) > 60) continue;      // the Erie Limited is in New York, by its ferry, and in Jersey City: it meets the coach where that joins its line, and not where both set out
     if (!w.diagram(coach).stem.some(k => k.p === q.p) || w.mine(v).every(l => !l.nodes.includes(q) || (out ? !l.from && l.nodes[0] === q : !l.to && l.nodes.at(-1) === q))) continue;      // from Edgemont both go at 10:45, each its own way: nobody changes from one to the other
    const l = m.get(coach.id) || m.set(coach.id, new Map()).get(coach.id), wait = gap(out ? end.dep - q.arr : q.dep - end.arr); if (!(l.get(v.id)?.[1] <= wait)) l.set(v.id, [[v.id, q.p, +out], wait]);
  } }
  return [...m].map(([id, l]) => [id, [...l.values()].sort((a, b) => a[1] - b[1]).slice(0, 3).map(o => o[0])]);
}
const ONLY = process.env.ONLY, trial = ONLY ? null : json('runs0.json', work); if (trial) { unseam(trial, plain_(trial)); fill(trial, net(trial)); restore(trial, net(trial)); sharing(trial, new Set()); } lap('trips, first time'); const site = json(ONLY ? 'runs1.json' : 'runs0.json', work), more = { count: {}, kept: new Set() /* the versions for other days come from the baseline (tools/parse.py), not from guesses here: variants.mjs */ }; Object.assign(tally, more.count); if (!ONLY) Object.assign(tally, unseam(site, plain_(site)), fill(site, net(site))), Object.assign(tally, restore(site, net(site))); lap('variants'); if (!ONLY) Object.assign(tally, sharing(site, more.made)); lap('trips');
if (process.env.KEEP) fs.writeFileSync(new URL('runs1.json', work), JSON.stringify(site));      // to try the next step alone: node tools/share_runs.mjs then begins with it, ONLY=1
const { kin, ...units_ } = units(site, Object.assign(net(site), { plain: true })); Object.assign(tally, units_); lap('units');
if (process.env.SAY) globalThis.SAY = true; site.hr = hours(net(site)); const plain = Object.assign(net(site), { plain: true, kin }); Object.assign(tally, parallel(site, plain, new Cars(plain, json('cars.json', work)))); tally.own_hours = site.hr.length; site.m = meetings(net(site)); site.f = first(net(site)); site.crowd = crowded(net(site)); fs.writeFileSync(new URL('runs.json', data), JSON.stringify(site)); lap('parallel'); console.log(tally);

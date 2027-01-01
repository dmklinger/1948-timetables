// The last step of the trains: from work/runs0.json (tools/join_runs.mjs) to docs/data/runs.json. Every stretch goes to the one train whose it is (trips.mjs), what was printed for other days or with other minutes gets a page of its own (variants.mjs), and the
// pages of two trains that share cars show the same (parallel.mjs).  node tools/share_runs.mjs
import fs from 'fs'; import { Joiner } from './joining.mjs'; import { listed } from './sections.mjs'; import { Network } from '../docs/network.js'; import { TERMINALS } from './mirrors.mjs'; import { share } from './trips.mjs'; import { parallel } from './parallel.mjs'; import { units } from './units.mjs';
import { Cars } from './through.mjs'; import { Assembly } from './assemble.mjs'; import { variants } from './variants.mjs';
const data = new URL('../docs/data/', import.meta.url), work = new URL('../work/', import.meta.url), json = (f, d = data) => JSON.parse(fs.readFileSync(new URL(f, d), 'utf8')), net = site => new Network(json('places.json'), json('network.json'), site), tally = {}, t_ = Date.now(), lap = what => console.log(what, Math.round((Date.now() - t_) / 1000), 's');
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
const ONLY = process.env.ONLY, trial = ONLY ? null : json('runs0.json', work); if (trial) sharing(trial, new Set()); lap('trips, first time'); const site = json(ONLY ? 'runs1.json' : 'runs0.json', work), more = { count: {}, kept: new Set() /* the versions for other days come from the baseline (tools/parse.py), not from guesses here: variants.mjs */ }; Object.assign(tally, more.count); lap('variants'); if (!ONLY) Object.assign(tally, sharing(site, more.made)); lap('trips');
if (process.env.KEEP) fs.writeFileSync(new URL('runs1.json', work), JSON.stringify(site));      // to try the next step alone: node tools/share_runs.mjs then begins with it, ONLY=1
const { kin, ...units_ } = units(site, Object.assign(net(site), { plain: true })); Object.assign(tally, units_); lap('units');
const plain = Object.assign(net(site), { plain: true, kin }); Object.assign(tally, parallel(site, plain, new Cars(plain, json('cars.json', work)))); site.f = first(net(site)); fs.writeFileSync(new URL('runs.json', data), JSON.stringify(site)); lap('parallel'); console.log(tally);

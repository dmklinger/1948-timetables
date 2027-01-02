// The departures of a town as its page shows them, worked out in the build (tools/split.mjs) and put into a small file for each town, so that the page need not load and read all trains for it. No page code in here.
import { mod, word, UNSURE, BREAK, GUESS, COMPASS, DAY } from './network.js?v=9e45d37f';

const HARD = UNSURE | BREAK | GUESS;
/** An object without what is empty in it: nothing, '', 0, no list. */
const lean = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v && !(Array.isArray(v) && !v.length)));

/**
 * All that the page of place p shows: { id, name, known, rows, ways }, the rows by the minute.
 * A row: min, kind (Network.modeOf), train, what (Network.kindAt), no, title and slug of its name, from: where it began, here: the stop as the guide names it, to: [[where its cars end, by ferry or bus]], via, way: 1-8 of the compass, firm: number of the company, station and usual: where it leaves here,
 * halt: the station its page is found under, days: in words, mask: as bits, Sunday first, barred, doubt, guess, said: in what it is an estimate, feed: { town, slug, t } of the train that a bus goes to, late: number of the row that it is a second call of, dir: 1 + number of its way, open: [trip, line, [other trips and lines], [the bus, its lines]].
 * What is the most usual is left out, and filled() puts it in again: a bus, from the town itself, daily.
 * A way out of the town (Timetables.directions): kind, train, to, label, angle, via, on: the towns, go: the fields of its address, one: of a single train.
 */
export function board(net, tables, p) {
  const all = net.departures(p), at = new Map(all.map((r, i) => [r, i])), label = c => net.stopName(c), once = net.once(all), late = new Map(); for (const r of once) for (const c of r.again) { const o = all.find(o => o !== r && o.call === c); if (o) late.set(o, at.get(r)); }
  const halt = r => [r, ...r.also].filter(o => net.isTrain(o.trip)).map(o => net.stn[o.call]).find(k => k >= 0) ?? -1, origin = r => r.starts.filter(c => net.P[c] < 0 || net.P[c] !== net.P[r.call]).map(label).join(' / ');
  const firm = c => net.ops.indexOf(tables.firmAt(c)), mask = r => { let m = 0; for (let d = 0; d < 7; d++) if ((r.feed ? [{ trip: r.feed.bus, call: r.feed.from }] : r.runs).some(o => net.runs(o.trip, d - Math.floor(net.T[o.call] / DAY)))) m |= 1 << d; return m; };
  const rows = all.map(r => {
    const x = r.trip, c = r.call, named = [r, ...r.also].map(o => net.tripOn(o.trip, o.call)).find(v => v?.title), h = halt(r), made = net.guess(x);
    return lean({
      min: r.min, kind: (k => k === (net.isTrain(x) ? 'train' : 'bus') ? '' : k)(net.modeOf(x)), train: +net.isTrain(x), what: net.kindAt(c), no: net.numberAt(x, c), title: named?.title, slug: named && net.address(named), from: origin(r), here: (l => l === net.places[p].label ? '' : l)(label(r.feed ? r.feed.from : c)), to: r.ends.map((e, i) => r.by?.[i] ? [label(e), r.by[i]] : [label(e)]), via: net.byWay(r).map(q => net.places[q].name),
      way: COMPASS.indexOf(net.bearing(c)) + 1, firm: firm(c) + 1, station: net.stn[c] >= 0 ? net.stations[net.stn[c]] : '', usual: net.stn[c] >= 0 && net.usual[c] ? 1 : 0, halt: h >= 0 ? net.stations[h] : '', days: r.days === 'Daily' ? '' : r.days, mask: (m => m === 127 ? 0 : m)(mask(r)), barred: net.barred(c) ? 1 : 0, doubt: net.conf[x] === 2 || net.F[c] & HARD ? 1 : 0, guess: made ? 1 : 0, said: made ? '' : net.worded(x),
      feed: r.feed && { town: net.places[net.P[c]].label, slug: slugOf(net, net.P[c]), t: mod(net.T[c]) }, late: late.has(r) ? late.get(r) + 1 : 0, open: [x, c, ...(r.also.length || r.feed ? [r.also.flatMap(o => [o.trip, o.call])] : []), ...(r.feed ? [[r.feed.bus, r.feed.from, r.feed.to]] : [])],
    });
  });
  const found = tables.directions(p, once.filter(r => !r.feed)), ways = found.map(d => lean({ kind: d.mode, train: +d.train, to: d.to, label: net.places[d.to]?.label || '', angle: Math.round(10 * d.angle) / 10, via: d.via.map(q => net.places[q].label), on: d.on.slice(0, 2).map(([q]) => net.places[q].label), go: d.pair?.ways.length ? { timetable: d.pair.slug, way: d.way && d.way !== d.pair.main ? d.way.key : '' } : { from: slugOf(net, p), to: net.places[d.to] ? slugOf(net, d.to) : '', mode: d.train ? 'train' : 'bus', max: 1 }, one: !d.pair?.ways.length && d.count === 1 ? net.address(d.trip) : '' }));
  found.forEach((d, i) => { for (const r of d.rows) rows[at.get(r)].dir = i + 1; }); const q = net.places[p]; return { id: p, label: q.label, slug: slugOf(net, p), known: +(q.lat !== undefined), rows, ways };
}
/** The same with all its fields, as the page takes it. */
export function filled(b) {
  b.rows = b.rows.map((r, i) => ({ i, no: '', title: '', from: '', via: [], way: 0, firm: 0, station: '', halt: '', ...r, kind: r.kind || (r.train ? 'train' : 'bus'), here: r.here || b.label, days: r.days || 'Daily', mask: r.mask || 127, late: (r.late || 0) - 1, dir: (r.dir || 0) - 1, train: !!r.train }));
  b.ways = b.ways.map(d => ({ via: [], on: [], angle: 0, ...d, train: !!d.train })); return b;
}
/** The address of a town. */
export const slugOf = (net, p) => word(net.places[p].label);
/** In which of the files for small towns an address stands. */
export const shelf = (slug, many) => { let h = 2166136261; for (let i = 0; i < slug.length; i++) h = Math.imul(h ^ slug.charCodeAt(i), 16777619); return (h >>> 0) % many; };
/** So many of them there are; a town with more rows than LARGE has a file of its own. */
export const SHELVES = 1024, LARGE = 150;

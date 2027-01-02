// The small files that a page needs instead of all trains: what the companies are called (docs/data/head.json) and the departures of every town, ready to be shown (docs/data/towns/, docs/rows.js). After sections.mjs, before stamp.mjs.  [OUT=folder DATA=folder] node tools/split.mjs
// The town files are made anew by every build and are not in git.
import fs from 'fs'; import os from 'os'; import { Worker, isMainThread, parentPort, workerData } from 'worker_threads'; import { fileURLToPath } from 'url';
import { Network } from '../docs/network.js'; import { Timetables } from '../docs/timetables.js'; import { board, shelf, slugOf, SHELVES, LARGE } from '../docs/rows.js';
const root = new URL('../', import.meta.url), data = new URL((process.env.DATA || 'docs/data') + '/', root), out = new URL((process.env.OUT || process.env.DATA || 'docs/data') + '/', root), json = f => JSON.parse(fs.readFileSync(new URL(f + '.json', data), 'utf8'));
const load = () => { const n = new Network(json('places'), json('network'), json('runs')), t = new Timetables(n, json('sections')); n.addresses(); return { n, t }; };
/** The towns with departures, each address once: that of the first town that has it, as the page finds it (bySlug in docs/ui.js). */
const towns = n => { const seen = new Set(), l = []; for (const p of n.places) { const s = slugOf(n, p.id); if (seen.has(s)) continue; seen.add(s); if (n.at[p.id + 1] > n.at[p.id]) l.push([s, p.id]); } return l; };
if (isMainThread) {
  const start = Date.now(), places = json('places'), sections = json('sections'), ops = json('network').ops, many = Math.max(1, Math.min(6, (os.cpus().length >> 1), Math.floor(os.freemem() / 2.5e9))), dir = new URL('towns/', out); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const parts = await Promise.all(Array.from({ length: many }, (_, part) => new Promise((ok, no) => { const w = new Worker(fileURLToPath(import.meta.url), { workerData: { part, many } }); w.on('message', ok); w.on('error', no); w.on('exit', c => c && no(new Error('stopped'))); })));
  const large = parts.flatMap(p => p.large).sort(), sum = k => parts.reduce((s, p) => s + p[k], 0);
  fs.writeFileSync(new URL('head.json', out), JSON.stringify({ ops, colours: sections.colours, shorts: sections.shorts, called: sections.called, large }));
  console.log(`towns ${sum('towns')} of ${places.length}, rows ${sum('rows')}, ${large.length} in files of their own, ${Math.round(sum('bytes') / 1e6)} MB, ${Math.round((Date.now() - start) / 1000)} s with ${many} at once`);
} else {
  const { part, many } = workerData, { n, t } = load(), shelves = new Map(), made = { large: [], towns: 0, rows: 0, bytes: 0 }, dir = new URL('towns/', out), write = (f, o) => { const s = JSON.stringify(o); made.bytes += s.length; fs.writeFileSync(new URL(f + '.json', dir), s); };
  for (const [slug, p] of towns(n)) { const k = shelf(slug, SHELVES); if (k % many !== part) continue; const b = board(n, t, p); made.towns++; made.rows += b.rows.length; if (b.rows.length > LARGE) { made.large.push(slug); write(slug, b); } else (shelves.get(k) || shelves.set(k, {}).get(k))[slug] = b; }
  for (const [k, o] of shelves) write(k, o); parentPort.postMessage(made);
}

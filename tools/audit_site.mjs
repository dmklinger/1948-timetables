// The second half of tools/audit.py: calls of site-data that are not in the site's own data (C), and printed calls of the site that are on no trip (D).   node tools/audit_site.mjs
import fs from 'fs'; import { fileURLToPath } from 'url';
const root = new URL('..', import.meta.url), json = f => JSON.parse(fs.readFileSync(new URL(f, root), 'utf8')), { Network } = await import(new URL('docs/network.js', root));
const D = f => json(`docs/data/${f}.json`), n = new Network(D('places'), D('network'), D('runs')), mod = t => ((t % 1440) + 1440) % 1440;
const by = new Map(), used = new Set(); for (let c = n.start[n.printed]; c < n.T.length; c++) used.add(n.from[c - n.start[n.printed]]);
const on = new Map();
for (const v of n.services) for (const x of v.runs) for (let c = n.start[x]; c < n.start[x + 1]; c++) { const k = n.P[c] + '@' + mod(n.T[c]); on.set(k, 1); }
let D_ = 0, all = 0; const lostD = new Map();
for (let x = 0; x < n.printed; x++) { const s = n.source(x), page = `${s.train ? 'rail' : 'bus'}_${String(s.page).padStart(4, '0')}`; if (!by.has(page)) by.set(page, new Map()); const m = by.get(page);
  for (let c = n.start[x]; c < n.start[x + 1]; c++) { const t = mod(n.T[c]); m.set(t, (m.get(t) || 0) + 1); all++; if (!used.has(c) && !on.has(n.P[c] + '@' + t)) { D_++; const l = lostD.get(page) || lostD.set(page, []).get(page); l.push([n.no[x] || '', n.stopName(c), t]); } } }
const C = [], mins = s => +s.slice(0, 2) * 60 + +s.slice(3); let total = 0, lostC = 0;
for (const f of fs.readdirSync(new URL('site-data/t/', root))) { const page = f.slice(0, -5).replace(/^(\w+?_\d{4}).*/, '$1'), d = json(`site-data/t/${f}`), m = by.get(page) || new Map(), gone = [];      // a page read twice (_r, _s, _u) is one page
  for (const t of Array.isArray(d) ? d : d.tables) for (const x of t.trips) for (const s of x.segments) for (const c of s) if (c.time) { total++; const k = mins(c.time), q = [k, k + 60, k - 60, k + 720, k - 720].map(mod).find(q => m.get(q) > 0); if (q === undefined) gone.push([t.id, t.mode, x.number || '', c.stop, c.time, x.column]); else m.set(q, m.get(q) - 1); }
  if (gone.length) { lostC += gone.length; C.push([page, gone]); } }
const there = {}, train = new Uint8Array(n.T.length); for (let x = 0; x < n.start.length - 1; x++) if (n.isTrain(x)) train.fill(1, n.start[x], n.start[x + 1]);
for (let c = 0; c < n.T.length; c++) { const t = mod(n.T[c]) % 720; (there[t + 720 * train[c]] ||= new Set()).add(n.P[c] + (n.stn[c] >= 0 ? '|' + n.stations[n.stn[c]] : '')); }      // what the site has at each minute: places, with their stations; those of trains 720 further on
const say = k => { const [p, s] = k.split('|'); return [+p >= 0 ? n.places[p].name : n.names[-1 - p], s || '']; };
fs.writeFileSync(new URL('work/audit_site.json', root), JSON.stringify({ C, D: [...lostD], there: Object.fromEntries(Object.entries(there).map(([t, l]) => [t, [...l].map(say)])) }));
const top = (l, f) => l.sort((a, b) => b[1].length - a[1].length).slice(0, 45).forEach(([p, g]) => { const c = new Map(); for (const e of g) c.set(f(e), (c.get(f(e)) || 0) + 1); console.log(' ', p, g.length, [...c].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, v]) => `${k} x${v}`).join(', ')); });
const air = C.filter(([, g]) => g.every(e => e[1] === 'air')); console.log(`C: ${lostC} of ${total} calls of site-data are not in the site (${air.reduce((s, [, g]) => s + g.length, 0)} of them on ${air.length} air pages)`); top(C.filter(c => !air.includes(c)), e => e[3]);
console.log(`D: ${D_} of ${all} printed calls are at a town and minute that no trip has`); top([...lostD], e => e[1]);

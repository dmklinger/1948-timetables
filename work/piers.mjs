// the New York stations of each train of a company, as its page shows them: DATA=dir node work/piers.mjs "^Delaware, Lack"
import fs from 'fs'; const root = new URL('../', import.meta.url), D = f => JSON.parse(fs.readFileSync(new URL(`${process.env.DATA || 'docs/data'}/${f}.json`, root), 'utf8')), { Network } = await import(new URL('docs/network.js', root)), n = new Network(D('places'), D('network'), D('runs'), D('connections'));
const h = t => `${Math.floor(((t % 1440) + 1440) % 1440 / 60)}:${String(((t % 60) + 60) % 60).padStart(2, '0')}`, r = new RegExp(process.argv[2]), by = new Map();
for (const v of n.trips) if (r.test(n.ownerOf(v))) for (const l of n.mine(v)) for (const q of l.nodes) if (n.places[q.p]?.label === 'New York, NY') { const k = n.halts(q).map(x => n.stationOf(x.c)).join(' + '); (by.get(k) || by.set(k, []).get(k)).push(`${n.numberOf(v)} ${h(q.dep)}`); }
for (const [k, l] of by) console.log(l.length, k || '(none)', '|', [...new Set(l)].slice(0, 8).join(', '));

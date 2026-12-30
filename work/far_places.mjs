// stops that a train could not reach in the time it has: a town of the same name in another state, or a misread time. node work/far_places.mjs [all]
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(f)); const { Network } = await import('../docs/network.js');
const n = new Network(J('docs/data/places.json'), J('docs/data/network.json'), J('docs/data/runs.json')), cl = t => `${Math.floor((((t % 1440) + 1440) % 1440) / 60)}:${String(((t % 60) + 60) % 60).padStart(2, '0')}`;
const mi = (a, b) => { const r = Math.PI / 180, A = n.places[a], B = n.places[b], q = Math.sin((B.lat - A.lat) * r / 2) ** 2 + Math.cos(A.lat * r) * Math.cos(B.lat * r) * Math.sin((B.lon - A.lon) * r / 2) ** 2; return 7918 * Math.asin(Math.sqrt(q)); };
const P0 = n.places[0]; if (P0.lat === undefined) { console.log(P0); process.exit(); }
const by = {};
for (let x = 0; x < n.printed; x++) { const pg = n.source(x).page, train = n.isTrain(x); const done = train && fs.existsSync(`transcripts/pages/rail_${String(pg).padStart(4, 0)}.txt`); if (!done && process.argv[2] !== 'all') continue; if (!train) continue;
  const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && n.places[n.P[c]].lat) l.push(c);
  const fast = (a, b) => { const d = mi(n.P[a], n.P[b]), t = Math.abs(n.T[b] - n.T[a]); return d > 25 && d / Math.max(t + 15, 15) * 60 > 100; };
  l.forEach((c, i) => { const p = l[i - 1], q = l[i + 1]; if ((p === undefined || fast(p, c)) && (q === undefined || fast(c, q)) && !(p === undefined && q === undefined) && (p === undefined || q === undefined || !fast(p, q))) (by[`${pg} ${n.stopName(c)}`] ||= []).push(`${n.no[x]} ${p === undefined ? '' : n.stopName(p) + ' ' + cl(n.T[p]) + ' > '}${cl(n.T[c])}${q === undefined ? '' : ' > ' + n.stopName(q) + ' ' + cl(n.T[q])}`); }); }
for (const [k, v] of Object.entries(by)) console.log(k, '|', v.length, '|', v[0]); console.log(Object.keys(by).length);

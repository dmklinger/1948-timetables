// trips whose drawing runs in a ring: a lane that joins one that joins it.   node work/cycle.mjs
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(new URL('../docs/data/' + f + '.json', import.meta.url))); const { Network } = await import('../docs/network.js');
const n = new Network(J('places'), J('network'), J('runs')), cl = t => `${Math.floor(((t % 1440) + 1440) % 1440 / 60)}:${String(((t % 60) + 60) % 60).padStart(2, '0')}`; let k = 0;
for (const v of n.all || n.services) { let web; try { n.diagram(v); continue; } catch (e) { if (!/stack/.test(e.message)) { console.log('other', v.id, e.message); continue; } }
  k++; const raw = n.raw?.(v); console.log('RING', v.id, v.title || '', v.no || '', v.firm || '', 'runs', v.runs.length); const page = n.pages.get(v.id); console.log('   raw', JSON.stringify(page?.[0]).slice(0, 700));
  for (const x of v.runs.slice(0, 12)) { const c = []; for (let i = n.start[x]; i < n.start[x + 1]; i++) c.push(n.P[i] < 0 ? '?' : `${n.places[n.P[i]].name} ${cl(n.T[i])}`); const t = n.tables[n.tableOf[x]]; console.log('  ', x, n.figures?.(x), n.operator(x).slice(0, 25), JSON.stringify(t).slice(0, 90), c.length, c.slice(0, 5).join(', '), '...', c.slice(-3).join(', ')); } }
console.log(k, 'rings');

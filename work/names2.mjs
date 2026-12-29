// names of trains that differ only in small ways.   node work/names2.mjs
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(new URL('../docs/data/' + f + '.json', import.meta.url))); const { Network } = await import('../docs/network.js'); const n = new Network(J('places'), J('network'), J('runs'));
const key = s => s.toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g, '').replace(/^(the|le|la|el) /, '').replace(/ (train|limited|express|streamliner|special)$/, '').replace(/\s+/g, ' '), m = new Map();
const cnt = new Map(); for (const v of n.services) if (v.title) cnt.set(v.title, (cnt.get(v.title) || 0) + 1);
for (const [t] of cnt) (m.get(key(t)) || m.set(key(t), []).get(key(t))).push(t); let the = 0; for (const [t] of cnt) if (/^the /i.test(t)) the++;
console.log(cnt.size, 'names', the, 'with The'); for (const l of m.values()) if (l.length > 1) console.log(l.map(t => t + ' ' + cnt.get(t)).join(' | '));

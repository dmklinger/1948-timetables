// trips whose company cannot be told: node work/ownerless.mjs
import fs from 'fs'; import { Network } from '../docs/network.js'; const read = f => JSON.parse(fs.readFileSync(new URL('../docs/data/' + f, import.meta.url), 'utf8'));
const n = new Network(read('places.json'), read('network.json'), read('runs.json')); let k = 0;
for (const v of n.services) { let bad = ''; try { n.ownerOf(v); } catch (e) { bad = e.message; } if (bad && k++ < 8) { const x = v.runs[0]; console.log(v.id, v.title, v.runs.length, 'run', x, 'printed', n.printed, bad, JSON.stringify(Object.keys(v))); } } console.log(k, 'without a company');

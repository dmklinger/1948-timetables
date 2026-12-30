// drawings that name a trip which does not exist: node work/ghosts.mjs
import fs from 'fs'; import { Network } from '../docs/network.js'; const D = f => JSON.parse(fs.readFileSync(new URL('../docs/data/' + f + '.json', import.meta.url), 'utf8'));
const n = new Network(D('places'), D('network'), D('runs')); let x = 0; console.log('all', n.all.length, 'holes', [...n.all].filter(v => !v).length);
for (const [k, w] of n.whose) for (const o of w) if (!n.all[o[3]] && x++ < 6) { const v = n.services[k]; console.log('web', k, v?.title, v && n.numberOf(v), v && n.stopName(n.headOf(v).first), '>', v && n.stopName(n.headOf(v).last), 'entry', JSON.stringify(o), 'lanes', n.drawings.get(k)?.length); }
console.log('without a trip', x);

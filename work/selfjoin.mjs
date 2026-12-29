// lanes of the stored drawings that leave a stop and come back to the same one.   node work/selfjoin.mjs
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(new URL('../docs/data/' + f + '.json', import.meta.url))); const r = J('runs'); let k = 0, all = 0;
for (const [id, w] of r.w) w.forEach((l, i) => { all++; if (l[1] >= 0 && l[1] === l[2]) { k++; console.log('w', id, 'lane', i, 'of', w.length, 'stops', l[3].length); } });
for (const [id, w] of r.pages) w.forEach((l, i) => { all++; if (l[1] >= 0 && l[1] === l[2]) { k++; console.log('page', id, 'lane', i, 'of', w.length, 'stops', l[3].length); } });
console.log(k, 'of', all);

// drawings of pages (docs/data) with a lane that joins its own lane, or in a circle.   node work/ring.mjs
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(new URL('../docs/data/' + f + '.json', import.meta.url))); const r = J('runs'); let k = 0;
console.log(Object.keys(r).map(k => k + ':' + (r[k]?.length ?? typeof r[k])).join(' '));
for (const key of Object.keys(r)) { if (!Array.isArray(r[key])) continue; for (const e of r[key]) { if (!Array.isArray(e)) continue; for (const w of e) { if (!Array.isArray(w) || !Array.isArray(w[0]) || w[0].length < 7 || !Array.isArray(w[0][3])) continue; const ends = []; let n = 0; for (const l of w) ends.push([n, n += l[3].length]); w.forEach((l, i) => { const inn = x => x >= ends[i][0] && x < ends[i][1]; if (inn(l[1]) || inn(l[2]) || !i && l[0] & 1) { k++; console.log(key, e[0], 'lane', i, 'of', w.length, JSON.stringify(l).slice(0, 300)); } }); } } }
console.log(k);

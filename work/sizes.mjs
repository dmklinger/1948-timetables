// What the data files are made of, in KB plain / packed: node work/sizes.mjs [DATA]
import fs from 'fs'; import z from 'zlib'; const D = process.env.DATA || 'docs/data';
for (const f of ['places', 'network', 'runs', 'sections', 'connections']) { const s = fs.readFileSync(`${D}/${f}.json`), o = JSON.parse(s); const kb = b => `${Math.round(b.length / 1024)}/${Math.round(z.gzipSync(b).length / 1024)}`;
  console.log(f, kb(s), Array.isArray(o) ? o.length + ' entries' : Object.entries(o).map(([k, v]) => `${k}:${v?.length ?? Object.keys(v || {}).length}=${kb(Buffer.from(JSON.stringify(v)))}`).join('  ')); }

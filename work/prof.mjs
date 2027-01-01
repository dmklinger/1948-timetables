// what a cpu profile says: node work/prof.mjs file [n]
import fs from 'fs'; const p = JSON.parse(fs.readFileSync(process.argv[2])), by = new Map(p.nodes.map(n => [n.id, n])), self = new Map(), par = new Map(); for (const n of p.nodes) for (const c of n.children || []) par.set(c, n.id);
p.samples.forEach((s, i) => self.set(s, (self.get(s) || 0) + p.timeDeltas[i] / 1000)); const nm = n => `${n.callFrame.functionName || '(anon)'}:${n.callFrame.url.split('/').pop()}:${n.callFrame.lineNumber + 1}`, S = {}, A = {};
for (const [id, t] of self) { const seen = new Set(); for (let i = id, first = 1; i !== undefined; i = par.get(i)) { const k = nm(by.get(i)); if (first) S[k] = (S[k] || 0) + t; first = 0; if (!seen.has(k)) { seen.add(k); A[k] = (A[k] || 0) + t; } } }
for (const [w, o] of [['self', S], ['with all below', A]]) { console.log('==', w); for (const [k, t] of Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, +process.argv[3] || 14)) console.log(Math.round(t), k); }

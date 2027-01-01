// which part of two checks of trial 28 fails (Firefly / Gulf Coast Rebel / Venice; Phoenix bus at Tracy): node work/three.mjs
import fs from 'fs'; let s = fs.readFileSync(new URL('../tools/check.mjs', import.meta.url), 'utf8').split('\n');
let k = s.findIndex(l => l.includes("ok('The Firefly of the Frisco")), i = s.findIndex(l => l.includes("ok('Tracy to San Francisco: a bus from Phoenix"));
s[k] = `console.error('FF', ['Firefly','Gulf Coast Rebel'].map(name => [name, n.named(name).map(v => [v.title, n.isTrain(v.runs[0]), n.no[v.runs[0]], n.source(v.runs[0]).page]), bus_.filter(v => v.title === name).map(v => [n.no[v.runs[0]], n.source(v.runs[0]).page, n.operator(v.runs[0])])]).map(x => JSON.stringify(x)).join('\\n'), rides(rail_, 'Venice, FL', 'Ft. Myers, FL'), rides(rail_, 'Ft. Myers, FL', 'Venice, FL'));\n` + s[k];
i = s.findIndex(l => l.includes("ok('Tracy to San Francisco: a bus from Phoenix"));
s[i] = `console.error('TR', rows.length, JSON.stringify([...new Set(rows.map(o => o.r.from.map(label).join('/') + ' -> ' + label(up(o))))].slice(0, 30)));\n` + s[i];
fs.writeFileSync(new URL('../tools/_three.mjs', import.meta.url), s.join('\n'));

// which part of the check on Firefly / Gulf Coast Rebel / Venice fails: node work/three.mjs, then node tools/_three.mjs reported --all
import fs from 'fs'; const s = fs.readFileSync(new URL('../tools/check.mjs', import.meta.url), 'utf8').split('\n');
const k = s.findIndex(l => l.includes("ok('The Firefly of the Frisco"));
s[k] = `const say = (...a) => (process.getBuiltinModule('fs')).appendFileSync('work/three.txt', a.map(x => JSON.stringify(x)).join(' ') + String.fromCharCode(10)); try { for (const name of ['Firefly', 'Gulf Coast Rebel']) { say('FF', name, n.named(name).map(v => [n.isTrain(v.runs[0]), n.ownerOf(v), String(n.numberOf(v)), n.address(v)].join(' ')), 'bus:', bus_.filter(v => v.title === name).map(v => [n.ownerOf(v), String(n.numberOf(v)), n.address(v)].join(' '))); }
for (const [a, b] of [['Venice, FL', 'Ft. Myers, FL'], ['Ft. Myers, FL', 'Venice, FL']]) say('FF', a, rail_.filter(v => rides([v], a, b)).map(v => [n.ownerOf(v), String(n.numberOf(v)), v.title, n.address(v)].join(' '))); } catch (e) { say('FF error', e); }\n` + s[k];
fs.writeFileSync(new URL('../tools/_three.mjs', import.meta.url), s.join('\n'));

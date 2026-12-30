// which old place corrections (corrections.txt) are still needed on pages read by eye: node work/place_fixes.mjs
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(f)); const { Network } = await import('../docs/network.js');
const n = new Network(J('docs/data/places.json'), J('docs/data/network.json'), J('docs/data/runs.json')), on = {};
for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) for (let c = n.start[x]; c < n.start[x + 1]; c++) (on[n.source(x).page] ||= new Set()).add(n.stopName(c));
for (const l of fs.readFileSync('tools/corrections.txt', 'utf8').split(/\r?\n/)) { const m = l.match(/^rail_(\d+)_\d+ \* ([^:]+): ([^:]+, [A-Z]{2})$/); if (!m || !fs.existsSync(`transcripts/pages/rail_${m[1]}.txt`)) continue;
  const s = on[+m[1]]; if (!s) continue; const t = m[3].replace(/ \([^)]*\)/, ''), town = t.split(',')[0]; if ([...s].some(v => v.replace(/ \([^)]*\)/, '') === t)) continue;
  console.log(m[1], '|', m[2], '|', m[3], '| site has:', [...s].filter(v => v.startsWith(town.slice(0, 6)) || v.startsWith(m[2].slice(0, 6))).join('; ')); }
const odd = {}; for (const [p, s] of Object.entries(on)) if (fs.existsSync(`transcripts/pages/rail_${p.padStart(4, 0)}.txt`)) for (const v of s) if (!/, [A-Z]{2}$/.test(v)) (odd[v] ||= []).push(p);
console.log('\nwithout a state:', Object.keys(odd).length); console.log(Object.entries(odd).map(([v, p]) => `${v} (${p.slice(0, 3)})`).join('; '));

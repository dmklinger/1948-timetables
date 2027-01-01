// companies whose short name is missing, doubled or too long: node work/short.mjs
import fs from 'fs'; const J = f => JSON.parse(fs.readFileSync(f)); const o = J('docs/data/network.json').ops, s = J('docs/data/sections.json').shorts, by = {};
s.forEach((q, i) => { (by[q.toLowerCase()] ||= []).push(o[i]); if (!q || q.length > 10 || /[.\s]/.test(q)) console.log('bad', q, '|', o[i]); }); for (const [q, l] of Object.entries(by)) if (l.length > 1) console.log('twice', q, '|', l.join(' ; ')); console.log(o.length, s.length);

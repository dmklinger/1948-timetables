// places whose name has a word: node work/pl.mjs Lloydminster
import fs from 'fs'; const p = JSON.parse(fs.readFileSync((process.env.DATA || 'docs/data') + '/places.json', 'utf8')), l = Array.isArray(p) ? p : p.places || Object.values(p)[0]; l.forEach((q, i) => { if (JSON.stringify(q).includes(process.argv[2])) console.log(i, JSON.stringify(q).slice(0, 300)); });

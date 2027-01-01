// operators of the built site that the check "No company goes by two names" counts as the same, and glued or several names
import fs from 'fs'; const d=JSON.parse(fs.readFileSync('docs/data/network.json','utf8')); const ops=(d.ops||d.operators||[]).map(o=>typeof o==='string'?o:o&&o.name).filter(Boolean);
console.log(Object.keys(d).join(' ').slice(0,300)); const M={}; for(const o of ops){const k=o.toLowerCase().replace(/&/g,'and').replace(/\b(the|company|co|inc)\b|[^a-z]/g,''); (M[k]??=[]).push(o)}
console.log(ops.length); for(const k in M) if(M[k].length>1) console.log('TWICE',M[k].join(' | '));
for(const o of ops) if(/[;\/]/.test(o)||o.length>55) console.log('GLUED',o);
for(const r of [/^Pennsylvania Railroad/,/Milwaukee Road/,/^Chicago and North Western/,/^Atchison/,/^Burlington Lines/,/^Maryland and Penn/,/^Illinois Greyhound/,/^American Buslines/,/^West Coast Trailways/]) console.log(r.source,'->',ops.filter(o=>r.test(o)).join(' | '));

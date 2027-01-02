// tools/namesakes.txt: the other towns that have the name of a large one (big_towns.txt), from the places of a finished build:  node work/namesakes.cjs work/data_t52
const fs=require('fs'),P=JSON.parse(fs.readFileSync(process.argv[2]+'/places.json')),a=Array.isArray(P)?P:P.places||Object.values(P)[0];
const plain=s=>s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[^a-z]/g,''),big=new Map();
for(const l of fs.readFileSync('tools/big_towns.txt','utf8').split(/\r?\n/))if(l&&l[0]!=='#'){const [n,st,pop,la,lo]=l.split(/\s+/);(big.get(n)||big.set(n,[]).get(n)).push([st,+pop,+la,+lo]);}
const out=[];for(const [name,st,,la,lo] of a){if(la==null||!st)continue;const k=plain(name),b=big.get(k);if(b&&!b.some(v=>Math.hypot(v[2]-la,v[3]-lo)<.3))out.push([k,String(st).replace(/\s/g,''),1,(+la).toFixed(2),(+lo).toFixed(2)].join(' '));}
fs.writeFileSync('tools/namesakes.txt','# other towns that have the name of a large one, made by work/namesakes.cjs\n'+[...new Set(out)].sort().join('\n')+'\n');console.log(out.length);

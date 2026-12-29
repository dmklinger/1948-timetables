// node work/at.mjs "Bisbee, AZ" "Bisbee Junction, AZ": every run of the finished site that calls at all of these
import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync('docs/data/'+f+'.json')); const {Network}=await import('../docs/network.js'); const n=new Network(J('places'),J('network'),J('runs'));
const cl=t=>{t=((t%1440)+1440)%1440;return `${Math.floor(t/60)}:${String(t%60).padStart(2,'0')}`};
for(const arg of process.argv.slice(2)){ const ids=arg.split('/').map(a=>n.places.findIndex(p=>p.label===a)); if(ids.includes(-1)){console.log(arg,'no such place',ids);continue;} const out=new Set();
 for(const v of n.services)for(const x of v.runs){const at=ids.map(i=>{for(let c=n.start[x];c<n.start[x+1];c++)if(n.P[c]===i)return c;return -1}); if(at.includes(-1))continue; out.add(`${n.isTrain(x)?'train':'bus'} ${n.operator(x).slice(0,28)} ${n.dayName(x)} ${at.map(c=>cl(n.T[c])).join(' ')}`);}
 console.log('\n'+arg,out.size); console.log([...out].sort().slice(0,+process.env.N||40).join('\n')); }

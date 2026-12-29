import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync('docs/data/'+f+'.json')); const {Network}=await import('../docs/network.js'); const n=new Network(J('places'),J('network'),J('runs'));
const mod=t=>((t%1440)+1440)%1440, cl=t=>`${Math.floor(mod(t)/60)}:${String(mod(t)%60).padStart(2,'0')}`;
const owner=new Map(); for(const v of n.services)for(const x of v.tables||[])owner.set(x,v);
let k=0,tot=0,whole=0; const S=y=>{const o=[];for(let c=n.start[y];c<n.start[y+1];c++)o.push((n.P[c]<0?'~':'')+n.stopName(c)+' '+cl(n.T[c]));return o.join('; ')};
for(let x=0;x<n.printed;x++){if(n.isTrain(x))continue;const v=owner.get(x);if(!v)continue;let miss=0;const names=new Set(v.runs.flatMap(y=>{const o=[];for(let c=n.start[y];c<n.start[y+1];c++)if(n.P[c]<0)o.push(n.P[c]);return o;}));for(let c=n.start[x];c<n.start[x+1];c++)if(n.P[c]<0&&!names.has(n.P[c]))miss++; if(miss){tot+=miss;whole++; if(k++%1500===0)console.log('p',n.source(x).page,n.no[x],'missing',miss,'\n  printed',S(x).slice(0,420),'\n  trip',v.id,v.runs.length,S(v.runs[0]).slice(0,420));}}
console.log('bus columns that lose roadside stops',whole,'stops',tot);

import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync('docs/data/'+f+'.json')); const {Network}=await import('../docs/network.js'); const n=new Network(J('places'),J('network'),J('runs'));
const mod=t=>((t%1440)+1440)%1440, cl=t=>`${Math.floor(mod(t)/60)}:${String(mod(t)%60).padStart(2,'0')}`;
const used=new Set(); for(let c=n.start[n.printed];c<n.T.length;c++) used.add(n.from[c-n.start[n.printed]]);
const inTrip=new Set(n.services.flatMap(v=>[...v.tables||[]])); let whole=0,part=0,wc=0,pc=0,un=0; const kinds={};
for(let x=0;x<n.printed;x++){let miss=0,tot=0,nop=0;for(let c=n.start[x];c<n.start[x+1];c++){tot++;if(!used.has(c)){miss++;if(n.P[c]<0)nop++;}}
 if(!miss)continue; const k=(n.isTrain(x)?'rail ':'bus ')+(inTrip.has(x)?'table belongs to a trip':'table in NO trip')+(miss===tot?', all calls':', some calls'); (kinds[k]??=[0,0,0]); kinds[k][0]++; kinds[k][1]+=miss; kinds[k][2]+=nop;}
console.log('runs, calls not taken, of them with no place',kinds);
let shown=0; for(let x=0;x<n.printed&&shown<8;x++) if(n.isTrain(x)&&!inTrip.has(x)){shown++;console.log(n.source(x).page,n.no[x],[...Array(n.start[x+1]-n.start[x]).keys()].map(i=>n.start[x]+i).map(c=>n.stopName(c)+' '+cl(n.T[c])).slice(0,8).join('; '));}
shown=0; for(let x=0;x<n.printed&&shown<6;x++) if(n.source(x).page===359&&n.isTrain(x)){const l=[];for(let c=n.start[x];c<n.start[x+1];c++)l.push((used.has(c)?'':'!')+n.stopName(c)+' '+cl(n.T[c])); if(l.some(s=>s[0]==='!')){shown++;console.log('359',n.no[x],n.operator(x),inTrip.has(x),l.join('; '));}}
const on=new Set();for(const v of n.services)for(const x of v.runs)for(let c=n.start[x];c<n.start[x+1];c++)on.add(n.P[c]+'@'+mod(n.T[c]));
const K={};for(let x=0;x<n.printed;x++)for(let c=n.start[x];c<n.start[x+1];c++)if(!used.has(c)&&!on.has(n.P[c]+'@'+mod(n.T[c]))){const k=(n.isTrain(x)?'rail':'bus')+(n.P[c]<0?' roadside stop on no map':' town')+' conf'+n.conf[x];K[k]=(K[k]||0)+1;} console.log('D by kind',K);

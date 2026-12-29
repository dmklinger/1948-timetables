// for lost-day rail columns: was a piece made (work/runs0.json, before trips.mjs), and is it gone on the site
import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync(f)); const {Network}=await import('../docs/network.js'); const P='docs/data/';
const mod=t=>((t%1440)+1440)%1440;
const cover=n=>{const on=new Map();for(const v of n.services)for(const x of v.runs){const m=n.dayList[n.days[x]][1];for(let c=n.start[x];c<n.start[x+1];c++)if(n.P[c]>=0)for(let d=-3;d<=3;d++){const k=n.P[c]*1440+mod(n.T[c]+d);on.set(k,(on.get(k)||0)|m);}}return on;};
const a=new Network(J(P+'places.json'),J(P+'network.json'),J('work/runs0.json')),b=new Network(J(P+'places.json'),J(P+'network.json'),J(P+'runs.json')); const A=cover(a),B=cover(b); const n=b; let R={},ex=[];
for(let x=0;x<n.printed;x++){if(n.conf[x]===2||!n.isTrain(x)||n.dayName(x)==='Not given'||n.tables[n.tableOf[x]][5]&3||n.apart_.has(x))continue;const m=n.dayList[n.days[x]][1];let la=0,lb=0,k=0;for(let c=n.start[x];c<n.start[x+1];c++)if(n.P[c]>=0){k++;const q=n.P[c]*1440+mod(n.T[c]);if(m&~(A.get(q)||0))la++;if(m&~(B.get(q)||0))lb++;}
 if(lb<3)continue;const t=la<3?'lost after runs0':'lost before';(R[t]??=0);R[t]++;if(ex.length<14&&(R[t]<8))ex.push([t,'p'+n.source(x).page,n.no[x],n.dayName(x),k,la,lb,n.stopName(n.start[x]),mod(n.T[n.start[x]])].join(' '));}
console.log(R,ex);

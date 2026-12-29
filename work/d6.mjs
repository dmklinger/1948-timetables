// how many runs of the finished site have stops without a place, and what the page shows of them
import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync('docs/data/'+f+'.json')); const {Network}=await import('../docs/network.js'); const n=new Network(J('places'),J('network'),J('runs'));
let has=0,calls=0,made=0,madec=0,left=0; const used=new Set(n.services.flatMap(v=>v.runs)); let ex=[];
for(const x of used){let k=0;for(let c=n.start[x];c<n.start[x+1];c++)if(n.P[c]<0)k++; if(k){has++;calls+=k;if(x>=n.printed){made++;madec+=k;}else if(ex.length<3)ex.push(x);}}
console.log({runs:used.size,has,calls,made,madec});
// weaving: for consecutive calls of a made run, stops without a place that the column has between them
let put=0,runs=0; for(const x of used){ if(x<n.printed)continue; let k=0; const l=[];for(let c=n.start[x];c<n.start[x+1];c++)l.push(n.from[c-n.start[n.printed]]); for(let i=1;i<l.length;i++){const a=l[i-1],b=l[i];if(n.tripOf[a]!==n.tripOf[b]||b<=a+1)continue;let ok=true;for(let c=a+1;c<b;c++)if(n.P[c]>=0){ok=false;break;} if(ok)k+=b-a-1;} if(k){put+=k;runs++;}} console.log({put,runs});
console.log(ex.map(x=>n.source(x).page+' '+[...Array(n.start[x+1]-n.start[x])].map((_,i)=>n.stopName(n.start[x]+i)).join('; ').slice(0,300)));

import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync('docs/data/'+f+'.json')); const {Network}=await import('../docs/network.js'); const n=new Network(J('places'),J('network'),J('runs'));
const mod=t=>((t%1440)+1440)%1440, cl=t=>`${Math.floor(mod(t)/60)}:${String(mod(t)%60).padStart(2,'0')}`, D=(a,b)=>Math.abs((mod(a)-mod(b)+2160)%1440-720);
const at=new Map();for(const v of n.services)for(const x of v.runs)for(let c=n.start[x];c<n.start[x+1];c++){const p=n.P[c];(at.get(p)||at.set(p,[]).get(p)).push([mod(n.T[c]),x,v]);}
const K={},ex={},pg={};
for(let x=0;x<n.printed;x++){ const cs=[];for(let c=n.start[x];c<n.start[x+1];c++)cs.push(c); const T=n.isTrain(x)?'rail':'bus', nop=cs.filter(c=>n.P[c]<0); const lost=cs.filter(c=>n.P[c]>=0&&!(at.get(n.P[c])||[]).some(e=>e[0]===mod(n.T[c]))); if(!lost.length)continue;
 // best trip: same operator & number or most calls within 6 minutes
 const m=new Map();for(const c of cs)if(n.P[c]>=0)for(const e of at.get(n.P[c])||[])if(D(e[0],n.T[c])<=6&&n.isTrain(e[1])===n.isTrain(x))m.set(e[1],(m.get(e[1])||0)+1);
 const best=[...m].sort((a,b)=>b[1]-a[1]||(n.no[b[0]]===n.no[x])-(n.no[a[0]]===n.no[x]))[0], pl=cs.filter(c=>n.P[c]>=0).length, dx=n.dayList[n.days[x]][1]; let k;
 if(best&&best[1]>=.7*pl){const dy=n.dayList[n.days[best[0]]][1]; k=!(dx&dy)?'other days, trip shown runs on none of them':(dx&~dy)?'other days, trip shown misses some':lost.length>=.5*pl?'same days, most minutes differ a little':'same days, single minutes differ';}
 else k=n.conf[x]===2?'badly read column, no such trip':'NO such trip on the site';
 k=T+': '+k; (K[k]??=[0,0]); K[k][0]++;K[k][1]+=lost.length; (ex[k]??=[]).push([x,lost.length,best&&best[0]]); (pg[k]??={})[n.source(x).page]=((pg[k]||{})[n.source(x).page]||0)+1;}
for(const [k,v] of Object.entries(K).sort()){console.log('\n'+k,v[0],'columns',v[1],'calls | pages',Object.entries(pg[k]).sort((a,b)=>b[1]-a[1]).slice(0,14).map(e=>e.join(':')).join(' ')); if(/NO such|other days/.test(k)) for(const [x,l,b] of ex[k].sort((a,b)=>b[1]-a[1]).filter((e,i,a)=>i%Math.ceil(a.length/4)===0)){const s=y=>{const o=[];for(let c=n.start[y];c<n.start[y+1];c++)o.push(n.stopName(c)+' '+cl(n.T[c]));return `${n.no[y]} [${n.dayName(y)}] ${o.slice(0,7).join('; ')}`;};console.log('   p',n.source(x).page,s(x));if(b)console.log('        trip:',s(b));}}

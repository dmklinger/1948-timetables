// trips that are nothing but a ferry: DATA=dir node work/boats.mjs
import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync(f,'utf8')),d=process.env.DATA||'docs/data',{Network}=await import('../docs/network.js?v=x');
const n=new Network(J(d+'/places.json'),J(d+'/network.json'),J(d+'/runs.json')),hm=m=>`${m/60%24|0}:${String(m%60).padStart(2,'0')}`;
for(const v of n.trips){ if(!n.isTrain(v.runs[0])) continue; const l=n.alone(v).lanes, h=l.flatMap(l=>l.nodes.slice(1).map(q=>q.by||'')); if(!h.length||!h.every(b=>b==='ferry'))continue; const a=l[0].nodes;
  if(n.miles(a[0].p,a.at(-1).p)>60)continue; const s=n.source(v.runs[0]); console.log(v.id,n.address(v),n.ownerOf(v),n.numberOf?.(v),v.title||'','web',v.web,'p',s.page,s.table,'|',l.map(l=>l.nodes.map(q=>n.places[q.p].label+' '+hm(q.arr??q.dep??0)).join(' > ')).join(' ; '),'| runs',v.runs.length); }

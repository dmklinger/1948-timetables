// ferry hops of made runs that no column has (same towns, same times): DATA=dir RUNS=file node work/false_boats.mjs
import fs from 'fs'; const J=f=>JSON.parse(fs.readFileSync(f,'utf8')),d=process.env.DATA||'docs/data',{Network}=await import('../docs/network.js?v=x'),n=new Network(J(d+'/places.json'),J(d+'/network.json'),J(process.env.RUNS||d+'/runs.json')),hm=m=>`${m/60%24|0}:${String(m%60).padStart(2,'0')}`;
const has=new Set,key=c=>`${n.P[c-1]} ${n.T[c-1]%1440} ${n.P[c]} ${n.T[c]%1440}`,key2=c=>`${n.P[c-1]} ${n.P[c]} ${n.T[c]%1440}`,key3=c=>`${n.P[c-1]} ${n.T[c-1]%1440} ${n.P[c]}`;
const each=(a,b,f)=>{for(let x=a;x<b;x++)if(n.isTrain(x))for(let c=n.start[x]+1;c<n.start[x+1];c++)if(n.P[c]!==n.P[c-1]&&n.by(c-1,c)==='ferry')f(c,x)};
each(0,n.printed,c=>{has.add(key(c));has.add('b'+key2(c));has.add('a'+key3(c))}); let k=0,m=0; const C=new Map;
each(n.printed,n.start.length-1,(c,x)=>{k++; if(has.has(key(c)))return; const half=has.has('b'+key2(c))||has.has('a'+key3(c)); if(half)return; m++; const s=n.source(x),l=`${n.stopName(c-1)} ${hm(n.T[c-1])} ~ ${n.stopName(c)} ${hm(n.T[c])} | ${n.operator(x).slice(0,16)} ${n.no[x]} p${s.page}`; C.set(l,(C.get(l)||0)+1)});
console.log(k,'ferry hops in made runs,',m,'in no column,',C.size,'different'); for(const[l,q]of[...C].slice(0,+process.argv[2]||40))console.log(q,l);

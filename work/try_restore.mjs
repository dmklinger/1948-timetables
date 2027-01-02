// the step that brings back lost stretches, alone: LOOK=1 node work/try_restore.mjs runs0.json data_dir
import fs from 'fs'; import { Network } from '../docs/network.js'; import { restore } from '../tools/restore.mjs'; import { fill } from '../tools/fill.mjs'; import { unseam } from '../tools/unseam.mjs';
const J=f=>JSON.parse(fs.readFileSync(f,'utf8')),[r,d]=process.argv.slice(2),site=J(r),net=()=>new Network(J(d+'/places.json'),J(d+'/network.json'),site); console.log(unseam(site,Object.assign(net(),{plain:true})),fill(site,net())); console.log(restore(site,net()));

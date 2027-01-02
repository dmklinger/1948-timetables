// what tools/hours.mjs finds in finished data, written back: DATA=dir node work/hours_try.mjs
import fs from 'fs'; import { hours } from '../tools/hours.mjs'; import { Network } from '../docs/network.js'; const d = process.env.DATA, J = f => JSON.parse(fs.readFileSync(`${d}/${f}.json`, 'utf8')), site = J('runs'); delete site.hr;
const t = Date.now(); site.hr = hours(new Network(J('places'), J('network'), site, J('connections'))); console.log(site.hr.length, 'hours', Date.now() - t, 'ms'); fs.writeFileSync(`${d}/runs.json`, JSON.stringify(site));

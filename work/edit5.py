import re
cur='tools/join_runs.mjs'; old=open('work/snapshot-2026-12-29/tools/join_runs.mjs',encoding='utf8',newline='').read(); s=old
def sub(a,b):
    global s; assert s.count(a)==1,(s.count(a),a[:70]); s=s.replace(a,b)
i=s.index("/** Of several trains with one name the plain address goes to the one between its terminals"); j=s.index("// what the site needs of the services: name, way, runs"); first=s[i:j]; s=s[:i]+s[j:]
a=s.index("fs.writeFileSync(new URL('../work/runs0.json'"); b=s.index("fs.writeFileSync(new URL('connections.json', data)")
s=s[:a]+"fs.writeFileSync(new URL('../work/runs0.json', import.meta.url), JSON.stringify(site));      // tools/share_runs.mjs goes on from here\n"+s[b:]
sub("// then every stretch goes to the one train whose it is (trips.mjs; whose line it is on, the timetables tell as the site will have them)\n","")
sub("import { sectionsOf, listed } from './sections.mjs';","import { sectionsOf } from './sections.mjs';")
sub("import { share } from './trips.mjs'; import { parallel } from './parallel.mjs'; import { Cars } from './through.mjs'; import { Assembly }","import { Assembly }")
sound=s[s.index("/** Can one vehicle do this?"):s.index("/**\n * A slow local that comes in hours before")]
s=s.replace(sound,""); s=s.replace("const tally = {","const sound = sound_(n), tally = {",1); s=s.replace("import { Assembly } from './assemble.mjs';","import { Assembly } from './assemble.mjs'; import { sound_ } from './variants.mjs';",1)
s=s.replace("const marks = new Map(), at_ = x => {","const marks = new Map(), at_ = x => {",1)
open(cur,'w',encoding='utf8',newline='').write(s)
m=re.search(r"const marks = new Map\(\), at_ = .*?;\n",s); marks=m[0]
print(marks[:300]); print(s.count('loose('),s.count('at_('))
body=sound.replace("function sound(calls","const sound = (calls").replace("round = false) {","round = false) => {",1)
open('tools/variants.mjs','w',encoding='utf8',newline='\n').write("""// Nothing that was read gets lost. What tools/join_runs.mjs and tools/trips.mjs make of the printed columns is a train or bus for all days that it runs; a column for other days, or with other minutes, is then no part of any. Here it gets a page of its own.
const DAY = 1440, mod = t => ((t % DAY) + DAY) % DAY, key = (p, t) => p * DAY + mod(t);
"""+sound.split('function sound')[0]+"""export function sound_(n) {
  const placed = x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) l.push(c); return l; };
  """+marks.strip()+"\n  return "+'\n  '.join(('function sound'+sound.split('function sound',1)[1]).rstrip().split('\n'))+""";
}
/**
 * Three towns or more in a row of a printed column at which nothing on the site is at that minute on one of its days are a train or bus of their own, and the whole column where that is most of it; so is a column of two towns. It runs on the days that were missing:
 * No. 627 of the New Haven has other minutes on Sundays, No. 105 of the North Western goes only half its way then. The overviews and the tables of other companies are no sources for this. The train that it is a variant of gives it its name and its way back.
 * site: runs.json before trips.mjs; n: the network with it; seen: that with the trips as they come out of trips.mjs. -> how many there were, and which services they are
 */
export function variants(site, n, seen) {
  const ALL = 127, on = new Map(), who = new Map(), sound = sound_(n), mask = x => n.dayList[n.days[x]][1], put = (p, t, m, v) => { for (let d = -3; d <= 3; d++) { const k = key(p, t + d); on.set(k, (on.get(k) || 0) | m); } if (v !== undefined) { const k = key(p, t); (who.get(k) || who.set(k, new Set()).get(k)).add(v); } };
  for (const v of seen.services) for (const x of v.runs) for (let c = seen.start[x]; c < seen.start[x + 1]; c++) if (seen.P[c] >= 0) put(seen.P[c], seen.T[c], seen.dayList[seen.days[x]][1]);
  for (const v of n.services) for (const x of v.runs) for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) { const k = key(n.P[c], n.T[c]); (who.get(k) || who.set(k, new Set()).get(k)).add(v.id); }
  const calls = x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0 && n.places[n.P[c]].lat !== undefined) l.push({ c, t: n.T[c], x }); return l; }, towns = l => new Set(l.map(k => n.P[k.c])).size, given = x => n.dayName(x) !== 'Not given';
  const miss = k => { const m = on.get(key(n.P[k.c], k.t)); return m === undefined ? mask(k.x) || ALL : given(k.x) ? mask(k.x) & ~m : 0; };      // the days on which nothing is there
  const gaps = x => { const l = calls(x), least = Math.min(2, towns(l) - 1), out = []; for (let i = 0; i < l.length; i++) { if (!miss(l[i])) continue; let j = i; for (let k = i + 1; k < l.length && towns(l.slice(j + 1, k + 1).filter(k => !miss(k))) < 2; k++) if (miss(l[k])) j = k; const part = l.slice(i, j + 1), bad = part.filter(miss); if (towns(bad) > least) out.push([part, 2 * (j - i + 1) > l.length ? l : l.slice(Math.max(0, i - 1), j + 2), bad.reduce((m, k) => m & miss(k), ALL) || bad.reduce((m, k) => m | miss(k), 0)]); i = j; } return out; };
  const left = []; for (let x = 0; x < n.printed; x++) if (n.conf[x] < 2 && !n.apart_.has(x) && !(n.tables[n.tableOf[x]][5] & 3)) for (const [part] of gaps(x)) left.push([part.length, x]);
  const made = [], count = { variants_of_trains: 0, variants_of_buses: 0, unsound: 0 }, base = (l, x) => { const m = new Map(); for (const k of l) for (const d of [0, ...Array.from({ length: 15 }, (_, i) => i + 1).flatMap(d => [d, -d])]) { let hit = false; for (const v of who.get(key(n.P[k.c], k.t + d)) || []) if (n.isTrain(n.services[v].runs[0]) === n.isTrain(x)) { m.set(v, (m.get(v) || 0) + 1 - Math.abs(d) / 50); hit = true; } if (hit) break; } const nos = new Set(n.figures(x)), worth = ([v, k]) => k + (nos.size && n.figures(n.services[v].runs[0]).some(f => nos.has(f)) ? l.length : 0); const best = [...m].sort((a, b) => worth(b) - worth(a) || a[0] - b[0])[0]; return best && worth(best) >= .5 * l.length ? n.services[best[0]] : null; };
  for (const x of new Set(left.sort((a, b) => b[0] - a[0] || a[1] - b[1]).map(([, x]) => x))) for (const [part, go, days] of gaps(x)) {
    const l = [go, part].find(l => towns(l) > 1 && sound(l)); if (!l) { count.unsound++; continue; } const whole = l.length === calls(x).length, label = days === mask(x) ? n.days[x] : n.dayList.findIndex(d => d[1] === days), of = base(l, x); let id = x;
    if (!whole || label !== n.days[x]) {
      const a = l[0].c, z = l.at(-1).c, cs = Array.from({ length: z - a + 1 }, (_, i) => a + i), first = Math.floor(n.T[a] / DAY); id = n.printed + site.c.length;
      site.c.push(cs.map((c, i) => i ? 1 : c)); site.d.push(cs.map(() => -first)); site.no.push(n.unsaid.get(x) ?? n.no[x]); site.tb.push(n.tableOf[x]); site.cf.push(n.conf[x]); site.nt.push(n.titleOf[x]); site.dy.push(label < 0 ? n.days[x] : label); site.of.push([x]);
    }
    const title = of?.title && n.title(x) === of.title ? n.titles.indexOf(of.title) : 0; site.s.push([title, title ? of.way : '', [id], [], -1]); made.push({ v: site.s.length - 1, of, days: label < 0 ? mask(x) : days, l, x }); for (const k of l) put(n.P[k.c], k.t, label < 0 ? mask(x) : days); count[n.isTrain(x) ? 'variants_of_trains' : 'variants_of_buses']++;
  }
  // the way back: the variant of the train that comes back, for the same days, and else that train itself
  const by = new Map(); for (const m of made) if (m.of) { const k = m.of.id; (by.get(k) || by.set(k, []).get(k)).push(m); } const done = new Set();
  for (const m of made) { if (!m.of || m.of.back < 0 || done.has(m.v)) continue; const ends = l => [n.P[l[0].c], n.P[l.at(-1).c]], [a, b] = ends(m.l), o = (by.get(m.of.back) || []).filter(o => !done.has(o.v) && o.days & m.days).sort((p, q) => { const near = o => { const [c, d] = ends(o.l); return (n.miles(a, d) || 0) + (n.miles(b, c) || 0); }; return near(p) - near(q); })[0]; if (o) { site.s[m.v][4] = o.v; site.s[o.v][4] = m.v; done.add(m.v).add(o.v); } else site.s[m.v][4] = -2 - m.of.back; }
  return { count, made: new Set(made.map(m => m.v)) };
}
""")
open('tools/share_runs.mjs','w',encoding='utf8',newline='\n').write("""// The last step of the trains: from work/runs0.json (tools/join_runs.mjs) to docs/data/runs.json. Every stretch goes to the one train whose it is (trips.mjs), what was printed for other days or with other minutes gets a page of its own (variants.mjs), and the
// pages of two trains that share cars show the same (parallel.mjs).  node tools/share_runs.mjs
import fs from 'fs'; import { Joiner } from './joining.mjs'; import { listed } from './sections.mjs'; import { Network } from '../docs/network.js'; import { TERMINALS } from './mirrors.mjs'; import { share } from './trips.mjs'; import { parallel } from './parallel.mjs';
import { Cars } from './through.mjs'; import { Assembly } from './assemble.mjs'; import { variants } from './variants.mjs';
const data = new URL('../docs/data/', import.meta.url), work = new URL('../work/', import.meta.url), json = (f, d = data) => JSON.parse(fs.readFileSync(new URL(f, d), 'utf8')), net = site => new Network(json('places.json'), json('network.json'), site), tally = {}, t_ = Date.now(), lap = what => console.log(what, Math.round((Date.now() - t_) / 1000), 's');
const assembly = new Assembly(new Joiner(json('places.json'), json('network.json')), json('trains.json', work)); assembly.legNumbers(); const atLine = new Map(); for (const l of assembly.legs) for (const g of l) for (let c = g.a; c <= g.b; c++) (atLine.get(c) || atLine.set(c, []).get(c)).push(g.z);
"""+first+"""const sharing = (site, kept) => share(site, Object.assign(net(site), { kept }), c => atLine.get(c) || [], z => assembly.of[z], z => assembly.titles[z], listed(net(site), true).tables);
// once to see what the trips have, and then with what they leave out
const trial = json('runs0.json', work); sharing(trial, new Set()); lap('trips, first time'); const site = json('runs0.json', work), more = variants(site, net(site), net(trial)); Object.assign(tally, more.count); lap('variants'); Object.assign(tally, sharing(site, more.made)); lap('trips');
const plain = Object.assign(net(site), { plain: true }); Object.assign(tally, parallel(site, plain, new Cars(plain, json('cars.json', work)))); site.f = first(net(site)); fs.writeFileSync(new URL('runs.json', data), JSON.stringify(site)); lap('parallel'); console.log(tally);
""")
p='tools/trips.mjs'; t=open(p,encoding='utf8',newline='').read(); a="const rail = n.services.filter(v => n.isTrain(v.runs[0])), webs"; assert t.count(a)==1
t=t.replace(a,"const rail = n.services.filter(v => n.isTrain(v.runs[0]) && !n.kept?.has(v.id)), webs"); open(p,'w',encoding='utf8',newline='').write(t)
p='tools/rebuild.py'; t=open(p,encoding='utf8',newline='').read(); t=t.replace("('sections',['node'","('trips',['node','--max-semi-space-size=128','tools/share_runs.mjs']),('sections',['node'").replace("build, cars, join, sections","build, cars, join, trips, sections"); open(p,'w',encoding='utf8',newline='').write(t)

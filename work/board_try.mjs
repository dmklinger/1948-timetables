// the departure board of a place on a copy of the data: DATA=work/data_u1 node work/board_try.mjs "Town, ST" [h:mm [h:mm]]  LANES=1 shows the drawing of each row
import fs from 'fs'; const root = new URL('../', import.meta.url), dir = (process.env.DATA || 'docs/data') + '/', D = f => JSON.parse(fs.readFileSync(new URL(dir + f + '.json', root), 'utf8'));
const { Network } = await import(new URL('docs/network.js', root)), places = D('places'), n = new Network(places, D('network'), D('runs')), name = c => n.stopName(c), cl = m => { m = ((m % 1440) + 1440) % 1440; return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`; };
for (const spec of process.argv.slice(2)) {
  const [town, a = '0:00', b = '24:00'] = spec.split('|'), min = s => s.split(':').reduce((h, m) => h * 60 + +m, 0), p = places.findIndex(q => `${q[0]}, ${q[1]}` === town); if (p < 0) { console.log('no', town); continue; }
  const t = Date.now(), rows = n.once(n.departures(p, { mode: process.env.MODE || 'train' })); console.log(`== ${town}: ${rows.length} rows, ${Date.now() - t} ms`);
  for (const r of rows) if (r.min >= min(a) && r.min <= min(b)) { console.log(cl(r.min).padStart(5), (n.title(r.trip) || '').slice(0, 24), n.numberAt(r.trip, r.call), '|', r.starts.map(name).join(' / '), '>', r.ends.map(name).join(' / '), (r.by || []).join(), r.feed ? 'FEED' : '');
    if (process.env.LANES) for (const v of new Set(r.runs.map(o => n.service(o.trip)))) for (const l of n.shown(v).lanes) console.log('      ', n.numberOf(v), name(l.nodes[0].c), '>', name(l.nodes.at(-1).c), 'from', l.from && name(l.from.c), 'to', l.to && name(l.to.c), 'beyond', l.beyond, 'cars', l.cars, 'by', l.by, l.nodes.filter(q => q.by).map(q => q.by + ':' + name(q.c)).join(), 'go', JSON.stringify(l.go)?.slice(0, 200)); }
}

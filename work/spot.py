"""which statement of the trips step takes a stretch away: work/spot.py DIR "Tacoma, WA 9:35|Winston-Salem, NC 14:45"   puts a print after each statement of trips.mjs in the trial copy DIR, and one around units and parallel"""
import sys,re,json
d,t=sys.argv[1:3]; S=json.dumps([[a.rsplit(' ',1)[0],(lambda h,m:int(h)*60+int(m))(*a.rsplit(' ',1)[1].split(':'))] for a in t.split('|')])
p=d+'/tools/trips.mjs'; s=open(p,encoding='utf-8',newline='').read(); L=s.split('\n'); o=[]; fn=None
SAY="const spot_ = (w, hops, list) => { for (const [pl, m] of %s) { const r = []; for (const [id, l] of hops) for (const e of l) if (n.places[e.a.p]?.label === pl && (((e.a.dep ?? e.a.arr) %% 1440) + 1440) %% 1440 === m) r.push(id + ':' + e.li + '>' + (e.trip ? e.trip.web + (list.includes(e.trip) ? '' : ' dead') : '-')); const say = r.join(' '), k = pl + m; if ((globalThis.spots_ ??= new Map()).get(k) !== say) { globalThis.spots_.set(k, say); console.log('SPOT', w, pl, m, say || 'NOBODY'); } } };"%S
for i,l in enumerate(L):
    if fn and re.match(r'^}',l): fn=None
    if fn and re.match(r'^  (const|for|if|let|[a-z_]+\()',l) and live: o.append("  spot_('%s %d', %s);"%(fn,i+1,hop))
    if fn=='trips' and not live and re.match(r'^  const refs = new Map\(\), name_ = ',l): o.append('  '+SAY); live=True
    o.append(l)
    if re.match(r'^(export )?function trips\(',l): fn,hop,live='trips','hops, list',False
    if l.startswith('export function share('): fn,hop,live='share','T.hops, T.list',False
    if fn=='trips' and not live and re.search(r'\bhops = new Map|\bhops\b.*=.*new Map',l): mark=i
    if fn=='share' and 'T = trips(n, at, of, name)' in l: o.append('  '+SAY); live=True
open(p,'w',encoding='utf-8',newline='').write('\n'.join(o))
p=d+'/tools/share_runs.mjs'; s=open(p,encoding='utf-8',newline='').read()
f="const spots2_ = w => { const q = net(site); for (const [pl, m] of %s) { const r = []; for (const v of q.trips) for (const l of q.mine(v)) if (l.nodes.some(k => q.places[k.p]?.label === pl && mod(k.dep ?? k.arr) === m)) r.push(v.id + ':' + q.numberOf(v)); console.log('SPOT', w, pl, m, r.join(' ') || 'NOBODY'); } };\n"%S
s=s.replace("const { kin, ...units_ }",f+"spots2_('before units'); const { kin, ...units_ }",1).replace("lap('units');","lap('units'); spots2_('after units');",1).replace("console.log(tally);","console.log(tally); spots2_('at the end');",1)
open(p,'w',encoding='utf-8',newline='').write(s)

"puts a print after each step of tools/trips.mjs in the trial copy: which trip has the hops of a drawing. work/trace.py DIR 'Title|Title'"
import sys,re
p=sys.argv[1]+'/tools/trips.mjs'; s=open(p,encoding='utf-8',newline='').read(); t=sys.argv[2]
f="const dbg_ = w => { for (const [id, l] of hops) if (/^(%s)$/.test(n.services[id].title)) { const r = []; for (const e of l) { const k = (e.trip ? list.indexOf(e.trip) + '/' + e.trip.web + '/' + [...new Set(own2_(e.trip))].slice(0, 3).join('.') : '-'), c = n.places[e.a.p]?.label.split(',')[0]; if (e.li === 0 && r.at(-1)?.[0] !== k) r.push([k, c, [...nos(e)].join('+')]); } const say = r.map(v => v.slice(0, 3).join(' ').replace(/^\\d+/, '')).join(' | '); if ((globalThis.was_ ??= new Map()).get(id) !== say) { globalThis.was_.set(id, say); console.log('DBG', w, id, n.services[id].title, say); } } }, own2_ = t => (hops.get(t.web) || []).filter(e => e.trip === t).map(e => [...nos(e)][0]);\n"%t
lines=s.split('\n'); out=[]; put=False
for i,l in enumerate(lines):
    m=re.match(r'^  straight\(\); through\(\); numbered\(true\);',l)
    if re.match(r'^  const turned = new Set\(\), whole = ',l) and not put: out.append('  '+f); out.append("  dbg_('before sharing');"); put=True
    if m: out.append("  dbg_('after sharing');"); l=l.replace("through(); ","dbg_('straight'); through(); dbg_('through'); ",1)
    out.append(l)
    if 'settle(); ' in l+' ' and l.startswith('  const settle = '): out.append("  dbg_('numbered');")
# and before every statement of the function after that, to see which one changes it: only what differs from the last print is shown
z=next(i for i,l in enumerate(out) if "dbg_('numbered')" in l); o=[]; live=True
for i,l in enumerate(out):
    if i>z and live and re.match(r'^  (const|for|if|let|straight|through|numbered|settle|list)\b',l): o.append("  dbg_('line %d');"%(i+1))
    if i>z and re.match(r'^}',l): live=False
    o.append(l)
out=o
s='\n'.join(out); i=s.index('export function share('); k=s.index('T = trips(n, at, of, name)')
open(p,'w',encoding='utf-8',newline='').write(s)
# the same in share(): who has the stretches after each of its statements
s=open(p,encoding='utf-8',newline='').read(); L=s.split('\n'); z=next(i for i,l in enumerate(L) if l.startswith('export function share(')); o=[]; live=False
for i,l in enumerate(L):
    if i>z and live and re.match(r'^  (const|for|if|let|dress|settle|apart|pairing)\b',l) and not l.startswith("  const dbg"): o.append("  dbs_('share %d');"%(i+1))
    if i>z and re.match(r'^}',l): live=False
    o.append(l)
    if i>z and 'T = trips(n, at, of, name)' in l:
        live=True; o.append("  const dbs_ = w => { for (const [id, l] of T.hops) if (/^(%s)$/.test(n.services[id].title)) { const r = []; for (const e of l) { const k = (e.trip ? e.trip.web + '/' + [...new Set(e.trip.hops.map(e => [...T.nos(e)].join('+')))].slice(0, 3).join('.') : '-'); if (e.li === 0 && r.at(-1)?.[0] !== k) r.push([k, n.places[e.a.p]?.label.split(',')[0]]); } const say = r.map(v => v.join(' ')).join(' | '); if ((globalThis.was2_ ??= new Map()).get(id) !== say) { globalThis.was2_.set(id, say); console.log('DBG', w, id, n.services[id].title, say); } } };"%t)
open(p,'w',encoding='utf-8',newline='').write('\n'.join(o))

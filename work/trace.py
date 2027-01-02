"puts a print after each step of tools/trips.mjs in the trial copy: which trip has the hops of a drawing. work/trace.py DIR 'Title|Title'"
import sys,re
p=sys.argv[1]+'/tools/trips.mjs'; s=open(p,encoding='utf-8',newline='').read(); t=sys.argv[2]
f="const dbg_ = w => { for (const [id, l] of hops) if (/^(%s)$/.test(n.services[id].title)) { const r = []; for (const e of l) { const k = (e.trip ? list.indexOf(e.trip) + '/' + e.trip.web + '/' + [...new Set(own2_(e.trip))].slice(0, 3).join('.') : '-'), c = n.places[e.a.p]?.label.split(',')[0]; if (e.li === 0 && r.at(-1)?.[0] !== k) r.push([k, c, [...nos(e)].join('+')]); } console.log('DBG', w, id, n.services[id].title, r.map(v => v.join(' ')).join(' | ')); } }, own2_ = t => (hops.get(t.web) || []).filter(e => e.trip === t).map(e => [...nos(e)][0]);\n"%t
lines=s.split('\n'); out=[]; put=False
for i,l in enumerate(lines):
    m=re.match(r'^  straight\(\); through\(\); numbered\(true\);',l)
    if re.match(r'^  const turned = new Set\(\), whole = ',l) and not put: out.append('  '+f); out.append("  dbg_('before sharing');"); put=True
    if m: out.append("  dbg_('after sharing');"); l=l.replace("through(); ","dbg_('straight'); through(); dbg_('through'); ",1)
    out.append(l)
    if 'settle(); ' in l+' ' and l.startswith('  const settle = '): out.append("  dbg_('numbered');")
s='\n'.join(out); i=s.index('export function share('); k=s.index('T = trips(n, at, of, name)')
open(p,'w',encoding='utf-8',newline='').write(s)

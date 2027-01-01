// One train, one way, one company, one number between two stations is one trip (the user's rule of 2026-12-30, .claude/redesign-plan.md): run by share_runs.mjs, after trips.mjs, before parallel.mjs.
// trips.mjs has found out whose every stretch of a drawing is, and gives a trip its branches, and what it goes on as under another number. Here such a trip is cut up: where the number changes the next one begins, and every branch is one of its own. The drawing
// stays as it is, and so does what hangs together in it: on the page of each of them all the others are there, as through cars (parallel.mjs).
import { DAY, mod, strip } from '../docs/network.js';

const SHORT = 15;      // miles of a hop at the end of a way that are no trip, whatever number stands there
const digits = v => String(v || '').match(/\d+/g)?.filter(v => +v) || [], steps = l => l.map((v, i) => i ? v - l[i - 1] : v);

/** site: what share() has made; n: a Network of it, plain. Changes site.p, site.w -> how many there were of each kind */
export function units(site, n) {
  const tally = { cut_by_number: 0, branches: 0, units: 0, without_return: 0 }, mi = e => (n.miles(e.a.p, e.b.p) || 0) + .1, way = l => l.reduce((m, e) => m + mi(e), 0), per = Map.groupBy(n.trips.filter(v => n.isTrain(v.runs[0])), v => v.web), made = new Map(), all = [], gone = new Map();
  for (const [web, trips] of per) {
    const s = n.services[web], raw = n.drawings.get(web), w = raw ? n.drawn(raw, s, web => web.stem = web.lanes[0].nodes) : n.sheet(s), usual = new Map(trips.map(v => [v, n.numberOf(v)])), given = n.whose.get(web) || [], of = (i, h) => { const o = given.find(([l, a, z]) => l === i && h >= a && h <= z); return n.all[o ? o[3] : web]; }, parts = new Map(); n.afoot(w);
    // every hop with its trip and its number, and these in pieces along each line, of one number each
    w.lanes.forEach((lane, li) => {
      const s = strip(lane); let no = '', last = null; for (let h = 1; h < s.length; h++) {
        const q = s[h - 1].lane === lane ? s[h - 1] : lane.nodes[0], v = of(li, h); if (q?.op) no = q.no; if (!v || v.web !== web) { last = null; continue; } const by = (s[h].lane === lane ? s[h] : lane).by, e = { li, h, a: s[h - 1], b: s[h], no: by ? '' : no || usual.get(v) }, nos = digits(e.no);
        const on = last && last.v === v && last.l.at(-1).h === h - 1, both = on && (nos.length && last.nos.length ? last.nos.filter(k => nos.includes(k)) : [...last.nos, ...nos]);
        if (on && (both.length || !nos.length || !last.nos.length)) { last.l.push(e); last.nos = both; } else { last = { v, li, l: [e], nos }; (parts.get(v) || parts.set(v, []).get(v)).push(last); }
      }
    });
    for (const [v, l] of parts) {
      const same = (p, q) => p.nos.length && q.nos.length ? p.nos.some(k => q.nos.includes(k)) : p.nos.length === q.nos.length, next = (p, q) => q && q.li === p.li && q.l[0].h === p.l.at(-1).h + 1, melt = (p, q) => { p.l.push(...q.l); if (!p.nos.length || same(p, q)) p.nos = p.nos.length ? p.nos.filter(k => q.nos.includes(k)) : q.nos; l.splice(l.indexOf(q), 1); };
      // one that has its number again farther on has kept it, and a hop into a city by another one is no trip
      for (let i = 0; i < l.length; i++) for (let k = l.length - 1; k > i; k--) if (l.slice(i, k).every((p, j) => next(p, l[i + j + 1])) && same(l[i], l[k]) && l[i].nos.length) { const nos = l[i].nos.filter(v => l[k].nos.includes(v)); while (k-- > i) melt(l[i], l[i + 1]); l[i].nos = nos; break; }
      for (let i = 0; i < l.length; i++) for (const k of [i - 1, i + 1]) if (l[k] && l[i].l.length === 1 && way(l[i].l) < SHORT && (k < i ? next(l[k], l[i]) : next(l[i], l[k]))) { const nos = l[k].nos; if (k < i) melt(l[k], l[i]); else { l[k].l.unshift(...l[i].l); l.splice(i, 1); } (k < i ? l[k] : l[i]).nos = nos; i = Math.max(-1, i - 2); break; }
      tally.cut_by_number += l.length - new Set(l.map(p => p.li)).size;
      // where one piece ends and another begins with the same number, on another line, they are one: first those of the main line as it was, then the longest. At a junction where the train goes on, what leaves it is another one
      const stem = new Set(n.pieces(v).flatMap(([i, a, z]) => l.filter(p => p.li === i && (a === undefined || p.l.some(e => e.h >= a && e.h <= z))))), up = new Map(), down = new Map(), able = []; for (const p of l) for (const q of l) if (p !== q && p.l.at(-1).b === q.l[0].a && same(p, q)) able.push([(stem.has(p) && stem.has(q)) * 1e5 + way(p.l) + way(q.l), p, q]);
      for (const [, p, q] of able.sort((a, b) => b[0] - a[0])) { let z = q; while (down.has(z)) z = down.get(z); if (up.has(q) || down.has(p) || z === p) continue; down.set(p, q); up.set(q, p); }
      const list = l.filter(p => !up.has(p)).map(p => { const ps = [p]; while (down.has(ps.at(-1))) ps.push(down.get(ps.at(-1))); const hops = ps.flatMap(p => p.l), on = new Map(); for (const e of hops) for (const k of digits(e.no)) on.set(k, (on.get(k) || 0) + mi(e)); return { v, web, w, ps, hops, main: way(ps.filter(p => stem.has(p)).flatMap(p => p.l)), nos: [...on].sort((a, b) => b[1] - a[1]).map(([k]) => k), stem: ps.some(p => stem.has(p)) }; }).sort((a, b) => b.main - a.main || way(b.hops) - way(a.hops));
      // a branch without a town of its own, at the minutes of the line or an hour beside them, is the same train out of a short table, or by the clock of the next zone: No. 11 of the Colorado Eagle leaves Hoisington at 2:07 and at 1:15
      for (const u of list.slice(1)) { if (u.stem || !u.ps.every(p => p.li && p.l.length === strip(w.lanes[p.li]).length - 1 && !w.lanes.some(l => [l.from, l.to].some(q => q?.lane === w.lanes[p.li])))) continue; const o = list[0], at = new Map(o.hops.flatMap(e => [[e.a.p, e.a], [e.b.p, e.b]])), q = [u.hops[0].a, ...u.hops.map(e => e.b)], off = (t, s) => { const d = mod(t - s + DAY / 2) - DAY / 2; return Math.abs(d) < 16 || Math.abs(Math.abs(d) - 60) < 16; };
        if (same({ nos: u.nos }, { nos: o.nos }) && q.every(q => at.has(q.p) && (e => off(q.arr, e.arr) || off(q.dep, e.dep))(at.get(q.p)))) { u.again = true; for (const p of u.ps) (gone.get(web) || gone.set(web, []).get(web)).push(p.li); tally.again = (tally.again || 0) + 1; } }
      for (let i = list.length; i--;) if (list[i].again) list.splice(i, 1);
      tally.branches += list.filter(u => !u.stem).length; made.set(v, list); all.push(...list);
    }
  }
  // its name: of the first that of the trip, of what goes on from it by another number too. A branch by the same number has it, and else the one that the tables of the company print over that number there
  const index = n.minuteIndex(n.trips.find(v => n.isTrain(v.runs[0])).runs[0]).printed, cols = (u, e) => { const at = q => new Set([q.arr, q.dep].flatMap(t => index.get(q.p * DAY + mod(t)) || []).map(c => n.tripOf[c])), x = at(e.a); return [...at(e.b)].filter(o => x.has(o) && n.operator(o) === n.ownerOf(u.v) && n.figures(o).some(f => digits(f).some(k => u.nos.includes(k)))); };
  const printed = u => { const m = new Map(); for (const e of u.hops) for (const t of new Set(cols(u, e).map(x => n.title(x)))) m.set(t, (m.get(t) || 0) + mi(e)); return [...m].filter(([t]) => t).sort((a, b) => b[1] - a[1])[0]?.[0] || ''; };
  for (const [v, l] of made) l.forEach((u, i) => { u.first = !i; u.title = !i || u.stem || u.nos.some(k => l[0].nos.includes(k)) ? v.title : printed(u); u.towns = new Set(u.hops.flatMap(e => [e.a.p, e.b.p])); u.ends = [u.hops[0].a.p, u.hops.at(-1).b.p]; });
  // what comes back: of the trip that came back the part that has most of its towns the other way round
  const near = (p, q) => p === q || (n.miles(p, q) ?? 99) < 20, worth = (u, o) => { const both = [...u.towns].filter(p => o.towns.has(p)); if (both.length < 2) return 0; const at = u => { const m = new Map(); u.hops.forEach((e, i) => { if (!m.has(e.a.p)) m.set(e.a.p, i); m.set(e.b.p, i + 1); }); return m; }, [x, y] = [u, o].map(at), [a, z] = [both[0], both.at(-1)]; if ((x.get(z) - x.get(a)) * (y.get(z) - y.get(a)) >= 0) return 0;
    const part = both.length / Math.max(u.towns.size, o.towns.size), ends = near(u.ends[0], o.ends[1]) + near(u.ends[1], o.ends[0]); return part < .5 && ends < 2 && !(u.first && o.first) ? 0 : part + .3 * ends + .3 * (!!u.title && u.title === o.title) + .1 * (Math.abs(u.nos[0] - o.nos[0]) === 1); };
  const pairs = []; for (const u of all) { const w = n.returnOf(u.v), l = w && made.get(w) || []; for (const o of l) { const k = worth(u, o); if (k) pairs.push([k + (w.turn === u.v.id), u, o]); } }
  pairs.sort((a, b) => b[0] - a[0]); for (const [, u, o] of pairs) if (!u.turn && !o.turn && o.v.turn === u.v.id) { u.turn = o; o.turn = u; } for (const [, u, o] of pairs) u.turn ??= o;
  // where the tables name only one of the two, as No. 420 of the Sunflower, the other has that name too
  for (const u of all) if (!u.title && u.turn?.turn === u && u.turn.title && Math.abs(u.nos[0] - u.turn.nos[0]) === 1 && !(u.first && u.turn.first)) { u.title = u.turn.title; tally.named_as_the_return = (tally.named_as_the_return || 0) + 1; }
  // written down as trips.mjs does it: the first of a trip keeps its number in the list, the others come behind all
  let next_ = n.all.length; for (const u of all) u.id = u.first ? u.v.id : next_++; const drawn = new Map(site.w), had = new Map(site.p.map(p => [p[0], p])), names = new Map(n.titles.map((t, i) => [t, i])); tally.units = all.length; tally.without_return = all.filter(u => !u.turn).length;
  for (const [web, trips] of per) {
    const l = trips.flatMap(v => made.get(v) || []), p = had.get(web); if (!gone.has(web) && l.length === trips.length && !p && l.every(u => u.turn?.id === u.v.turn || !u.turn && u.v.turn < 0)) continue;
    if (!drawn.has(web)) { const q = l[0].w.lanes[0].nodes, out = [[0, -1, -1, steps(q.map(q => q.c)), steps(q.map(q => q.arr)), q.map(q => q.dep - q.arr), q.flatMap((o, j) => !j || o.op ? [j, n.ops.indexOf(o.firm), o.no || (j ? '' : n.numberOf(n.services[web]))] : []), -1]]; site.w.push([web, out]); }
    const hops = []; for (const [i, a, z, id] of n.whose.get(web) || []) if (n.all[id].web !== web) hops.push([i, a, z, id]); for (const u of l) if (u.id !== web) for (const q of u.ps) hops.push([q.li, q.l[0].h, q.l.at(-1).h, u.id]);
    const tables = new Map(); for (const v of trips) for (const x of v.tables) { const s = new Set(); for (let c = n.start[x]; c < n.start[x + 1]; c++) s.add(n.P[c] * DAY + mod(n.T[c])); const on = u => u.hops.reduce((k, e) => k + [e.a, e.b].some(q => [q.arr, q.dep].some(t => s.has(q.p * DAY + mod(t)))), 0), u = made.get(v)?.reduce((a, b) => on(b) > on(a) ? b : a); if (u) (tables.get(u) || tables.set(u, []).get(u)).push(x); }
    const own = l.map(u => { const [one, ...more] = u.ps.map(q => [q.li, q.l[0].h, q.l.at(-1).h]), no = digits(u.v.number).some(k => u.nos.includes(k)) ? u.v.number : u.nos[0] || ''; return [u.id, names.get(u.title) || 0, u.title && u.title === u.v.title ? u.v.way : '', u.turn?.id ?? -1, tables.get(u) || [], ...one, no, ...more.flat()]; });
    own.sort((a, b) => (b[0] === web) - (a[0] === web)); hops.sort((a, b) => a[0] - b[0] || a[1] - b[1]); if (p) { p[1] = hops; p[2] = own; } else site.p.push([web, hops, own]);
  }
  // a hop on another drawing that was a trip's now is that one's of its parts which has both towns at that minute, or else the nearest
  const when = u => u.when ??= new Set(u.hops.flatMap(e => [e.a, e.b]).flatMap(q => [q.arr, q.dep].map(t => q.p * DAY + mod(t)))), by = new Map(made), lanes = new Map();
  for (const p of site.p) { const out = []; for (const o of p[1]) { const v = n.all[o[3]], l = v && by.get(v); if (!l || l.length < 2 || v.web === p[0]) { out.push(o); continue; } const s = n.services[p[0]], w = lanes.get(p[0]) || lanes.set(p[0], n.drawings.get(p[0]) ? n.drawn(n.drawings.get(p[0]), s, web => web.stem = web.lanes[0].nodes) : n.sheet(s)).get(p[0]), q = strip(w.lanes[o[0]]); let last = null;
    for (let h = o[1]; h <= o[2]; h++) { const fit = u => [q[h - 1], q[h]].reduce((k, q) => k + 2 * [q.arr, q.dep].some(t => when(u).has(q.p * DAY + mod(t))) + u.towns.has(q.p), 0) + .5 * (last?.[3] === u.id) + .1 * u.first, u = l.reduce((a, b) => fit(b) > fit(a) ? b : a); if (last?.[3] === u.id) last[2] = h; else out.push(last = [o[0], h, h, u.id]); } } p[1] = out; }
  // and the lines that only said again what another one says go off the drawing
  for (const [web, out] of gone) { const d = site.w.find(d => d[0] === web), p = site.p.find(p => p[0] === web); if (!d || !p) continue; const lanes = d[1], from = []; let k = 0; for (const l of lanes) { from.push(k); k += l[3].length; } const keep = lanes.map((_, i) => !out.includes(i)), at = i => keep.slice(0, i).filter(Boolean).length, node = q => q < 0 ? q : q - lanes.reduce((m, l, i) => m + (!keep[i] && from[i] + l[3].length <= q ? l[3].length : 0), 0);
    d[1] = lanes.filter((_, i) => keep[i]).map(([f, a, z, ...l]) => [f, node(a), node(z), ...l]); p[1] = p[1].filter(h => keep[h[0]]).map(([i, ...h]) => [at(i), ...h]); for (const o of p[2]) for (let i = 5; i < o.length; i += i === 5 ? 4 : 3) o[i] = at(o[i]); }
  tally.kin = new Map(all.map(u => [u.id, u.v.id])); return tally;      // kin: the trip that each was a part of, for what was one train goes on as the next one (through.mjs)
}

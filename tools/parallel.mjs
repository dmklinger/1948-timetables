// The pages of two trains that hand cars to each other say the same: run by join_runs.mjs, after trips.mjs.
import { DAY, FLAG, BOARD, LEAVE, mod, strip, railed } from '../docs/network.js'; import { lettered } from '../docs/letters.js';

const MEETS = 20, TOLD = 240, ASIDE = 60, WAIT = 120, NAMED = 480, HELD = 720, SOON = 40, NEAR = 15;      // minutes, those of a coach that is printed with the train, miles, the minutes that cars may stand where their next train is only known by the lists, those where a list names it, those where it names both trains by number and town, miles in and about a city
const same = (q, t) => mod(q.arr) === t || mod(q.dep) === t, sum = l => { const m = new Map(); for (const k of l) m.set(k, (m.get(k) || 0) + 1); return m; };

/**
 * A page is drawn from the tables that have its train, and they need not say what those of the other train say: PRR 129 had the Sunshine Special as far as Memphis, and that goes on to Laredo. So every way that cars go is read off all pages first, a chain: the trips in
 * their order, and the town where each hands on to the next. Then the page of every trip in a chain gets the chain, from it to the end of the last trip, and back to the start of the first.
 * But only as far as the cars go (through.mjs, lists): those of the Chief for Phoenix come from Chicago, and not from New York with the others.
 * site: what join_runs.mjs writes; n: a Network of it, plain. site.pages: those that are not the drawing they come from. -> how many of each kind there were
 */
export function parallel(site, n, lists) {
  const tally = { chains: 0, further: 0, pages: 0, lanes: 0, no_way: 0, coaches: 0 }, trains = n.trips.filter(v => n.isTrain(v.runs[0])), pages = new Map(trains.map(v => [v, n.diagram(v)])); for (const web of pages.values()) n.afoot(web);
  for (const web of pages.values()) for (const l of web.lanes) { let no = '', by = null; const s = strip(l), nos = v => String(n.numberOf(v)).match(/\d+/g) || []; for (const q of l.nodes) { const v = l.whose[s.indexOf(q) + 1] || by; if (q.no || q.op) { no = q.no; by = v; } else if (v && by && v !== by && nos(v).length && !(String(no).match(/\d+/g) || []).some(k => nos(v).includes(k))) { no = n.numberOf(v); by = v; } q.said = no; } }      // where another train begins and no number stands, it has its own, and not that of the one before it
  const print = web => web.lanes.map(l => [l.nodes.map(q => `${q.c} ${q.arr} ${q.dep}`), l.whose.map(o => o?.id)].join()).join(';'), was = new Map(trains.map(v => [v, print(pages.get(v))]));
  const grown = new Set(trains.filter(v => whole(pages.get(v), v, n)));
  const owner = (web, l, h) => l.beyond && !n.whose.has(web.of.web) && l.whose[h] === web.of ? null : l.whose[h] || null;      // null: cars, and nobody knows in which train

  /* ---------- the lines of a trip ---------- */
  const lines = new Map(trains.map(v => [v, n.mine(v)])), at = new Map();
  /** Where a trip is at a town: [its line, the stop on it], at that minute if it has one, and on the main line if that is there. */
  const place = (v, p, t) => { const l = at.get(v)?.get(p) || []; return l.find(([j, i]) => same(lines.get(v)[j].nodes[i], t)) || l[0]; };
  /** The stop of a trip that is this one of another page, or null. */
  const twin = (v, q) => { const e = place(v, q.p, mod(q.arr)), o = e && lines.get(v)[e[0]].nodes[e[1]]; return o && [q.arr, q.dep].some(t => [o.arr, o.dep].some(u => Math.abs(mod(t - u + DAY / 2) - DAY / 2) < 75)) ? o : null; };
  const until = (v, [j, i], seen = new Set([j])) => { const ls = lines.get(v), l = ls[j].nodes, k = ls.findIndex((o, k) => !seen.has(k) && o.nodes.indexOf(l[0]) > 0); return [...(k < 0 ? [] : until(v, [k, ls[k].nodes.indexOf(l[0])], seen.add(k)).slice(0, -1)), ...l.slice(0, i + 1)]; };
  const after = (v, [j, i], seen = new Set([j])) => { const ls = lines.get(v), l = ls[j].nodes, k = ls.findIndex((o, k) => !seen.has(k) && (m => m >= 0 && m < o.nodes.length - 1)(o.nodes.indexOf(l.at(-1)))); return [...l.slice(i), ...(k < 0 ? [] : after(v, [k, ls[k].nodes.indexOf(l.at(-1))], seen.add(k)).slice(1))]; };
  const between = (v, a, b) => { const from = lines.get(v)[a[0]].nodes[a[1]], to = lines.get(v)[b[0]].nodes[b[1]], x = after(v, a), y = until(v, b); return x.includes(to) ? x.slice(0, x.indexOf(to) + 1) : y.includes(from) ? y.slice(y.indexOf(from)) : null; };

  /* ---------- whose each hop is ---------- */
  const minutes = q => [...new Set([mod(q.arr), mod(q.dep)])], when = new Map(), put = v => { const m = new Map(); lines.get(v).forEach((l, j) => l.nodes.forEach((q, i) => { if (q.p < 0) return; (m.get(q.p) || m.set(q.p, []).get(q.p)).push([j, i]); for (const t of minutes(q)) (when.get(`${q.p} ${t}`) || when.set(`${q.p} ${t}`, new Set()).get(`${q.p} ${t}`)).add(v); })); at.set(v, m); }; for (const v of trains) put(v);
  const there = q => new Set(minutes(q).flatMap(t => [...when.get(`${q.p} ${t}`) || []])), of_ = (v, q) => place(v, q.p, minutes(q).find(t => when.get(`${q.p} ${t}`)?.has(v))), goes = (v, a, z) => there(a).has(v) && there(z).has(v) && between(v, of_(v, a), of_(v, z))?.length || 0;
  /** A hop is that train's which has both its towns at those minutes, that before or after it if it may be, and not one's that only stands in one of them then: from Washington to New York the cars of the Vacationer are not in the St. Louisan. gs: [{ v, l: the stops }] */
  const settle = (gs, page) => gs.forEach((g, i) => {
    const [a, z] = [g.l[0], g.l.at(-1)], firm = g.firm || g.v && n.ownerOf(g.v); if (!g.v || g.v === page) return; const near = [gs[i - 1]?.v, gs[i + 1]?.v].find(v => v && v !== g.v && n.ownerOf(v) === firm && goes(v, a, z)); if (near) { g.v = near; return; } if (goes(g.v, a, z) && n.ownerOf(g.v) === firm) return;
    g.v = [...there(a)].filter(v => n.ownerOf(v) === firm).map(v => [v, goes(v, a, z)]).filter(([, k]) => k > 1).sort((a, b) => b[1] - a[1] || a[0].id - b[0].id)[0]?.[0] || g.v;
  });
  for (const [v, web] of pages) for (const l of web.lanes) { const s = strip(l), gs = []; for (let h = 1; h < s.length; h++) { const o = owner(web, l, h); if (gs.length && gs.at(-1).v === o) { gs.at(-1).l.push(s[h]); gs.at(-1).z = h; } else gs.push({ v: o, l: [s[h - 1], s[h]], a: h, z: h, firm: (s[h - 1].lane === l ? s[h - 1] : l.nodes[0])?.firm }); } const had = gs.map(g => g.v); settle(gs, v); gs.forEach((g, i) => { if (!g.v) return; l.whose.fill(g.v, g.a, g.z + 1); if (g.v !== had[i]) for (let h = g.a; h <= g.z; h++) { const q = s[h - 1].lane === l ? s[h - 1] : s[h]; if (q.lane === l) q.firm = n.ownerOf(g.v); } }); }

  /* ---------- the chains of all pages ---------- */
  const joints = new Map(), chains = new Map(), found = [];
  /** The trips along a way through a drawing, from the hop h of a lane to where it begins (d: -1) or ends (1): [{ v, l: the stops }], in the order of the ride. */
  const ride = (web, l, h, d) => {
    const out = [], had = new Set(); for (;;) {
      const s = strip(l), v = owner(web, l, h), k = `${web.lanes.indexOf(l)}|${h}`; if (had.has(k)) break; had.add(k); const g = d < 0 ? out[0] : out.at(-1); if (g && g.v === v) g.l[d < 0 ? 'unshift' : 'push'](s[d < 0 ? h - 1 : h]); else out[d < 0 ? 'unshift' : 'push']({ v, l: [s[h - 1], s[h]] });
      h += d; if (h >= 1 && h < s.length) continue; const q = d < 0 ? l.from : l.to; if (!q) break; l = q.lane; h = strip(l).indexOf(q) + (d < 0 ? 0 : 1); if (h < 1 || h >= strip(l).length) break;
    } return out;
  };
  for (const [v, web] of pages) for (const l of web.lanes) for (const d of [-1, 1]) {
    const n_ = strip(l).length; if (n_ < 2 || (d < 0 ? l.to : l.from)) continue; const all = ride(web, l, d < 0 ? n_ - 1 : 1, d); let part = []; const done = () => { if (part.length > 1) found.push({ l: part }); part = []; };
    for (const g of all) { if (!g.v) { done(); continue; } part.push(g); if (g.v === v && part.length > 1) { done(); part = [g]; } } done();
  }
  for (const v of trains) { const web = pages.get(v); bare(web, v); const on = new Set(web.lanes.flatMap(l => l.nodes)); lines.set(v, lines.get(v).map(l => l.nodes.every(q => on.has(q)) ? l : { ...l, nodes: l.nodes.filter(q => on.has(q)) }).filter((l, i) => l.nodes.length > 1 || !i && l.nodes.length)); }
  when.clear(); for (const v of trains) put(v);
  // where other pages have a train from further away, or on to there, by a hop that is no other one's, its own has that too: the Federal begins in Washington, and not in Baltimore
  const hops_ = new Set([...lines.values()].flatMap(ls => ls.flatMap(l => l.nodes.slice(1).map((q, i) => `${l.nodes[i].p} ${mod(l.nodes[i].dep)} ${q.p} ${mod(q.arr)}`)))), further = new Map(), longer = new Set();
  for (const { l } of found) for (const g of l) for (const d of [-1, 1]) {
    const s = d > 0 ? g.l : g.l.slice().reverse(), own = lines.get(g.v)[0]?.nodes.at(d > 0 ? -1 : 0), i = s.findLastIndex(q => twin(g.v, q)), rest = s.slice(i + 1), [a, b] = d > 0 ? [s[i], rest[0]] : [rest[0], s[i]]; if (i < 0 || !rest.length || (a.lane === b.lane || b.lane.from !== a ? a : b).firm !== n.ownerOf(g.v) || twin(g.v, s[i]) !== own || rest[0].p === own.p || hops_.has(`${a.p} ${mod(a.dep)} ${b.p} ${mod(b.arr)}`)) continue;
    const k = `${g.v.id} ${d}`; if (!(further.get(k)?.rest.length >= rest.length)) further.set(k, { v: g.v, d, own, rest, off: DAY * Math.round((own.arr - s[i].arr) / DAY) });
  }
  for (const { v, d, own, rest, off } of further.values()) {
    const { lane } = own, web = pages.get(v), l = lines.get(v)[0].nodes; if (d > 0 ? lane.to || lane.nodes.at(-1) !== own : lane.from || lane.nodes[0] !== own) continue; const new_ = rest.map(q => ({ ...q, arr: q.arr + off, dep: q.dep + off, lane, firm: own.firm, said: own.said })), whose = new_.map(() => v); longer.add(v);
    const main = web.stem.at(d > 0 ? -1 : 0) === own; if (d > 0) { lane.whose.push(...whose); for (const m of new Set([lane.nodes, l, ...(main ? [web.stem] : [])])) m.push(...new_); } else { lane.whose.splice(1, 0, ...whose); new_.reverse(); for (const m of new Set([lane.nodes, l, ...(main ? [web.stem] : [])])) m.unshift(...new_); } put(v);
  }
  // and the ways that only the lists of the cars have, for no table prints the trains together: No. 3 of the Pennsylvania has some for San Antonio, under the name of the Sunshine Special, and that leaves St. Louis with them after it has come there. A train that has
  // the town where they come from itself does not take them over, nor one that has them from the same railroad already, and none goes back by towns where they have been
  const pairs = l => l.slice(1).map((g, i) => `${l[i].v.id}>${g.v.id}`), had = new Set(found.flatMap(({ l }) => pairs(l))), chain = new Map(), note = l => { for (const g of l.slice(1)) (chain.get(g.v) || chain.set(g.v, []).get(g.v)).push(l); }; for (const { l } of found) note(l);
  // where the list has the trains by their numbers alone, those are all of them that go this way, one after the other: 332, 74-59, and back 60-75, 307. And where one ends and the other one begins, each may have them in its own list: Day White Mountains and Ambassador, New York to Montreal
  const called = (v, names, w, its) => !!w.title && names.includes(w.title) || !!v.title && its.includes(v.title), row = (path, l) => { const by = path.map(g => l.find(t => t[0] === g.v)), nos = by[0][3], its = path.flatMap(g => lists.numbers(g.v).filter(k => nos.includes(k))).filter((k, i, a) => k !== a[i - 1]), z = its.length; return !path.some(g => g.no) || [nos.slice(0, z), nos.slice(-z)].some(k => k.join() === its.join()) && [z, 2 * z].includes(nos.length) && (z > 1 || new Set(path.map(g => n.ownerOf(g.v))).size < 2); };
  for (const l of lists.sharing().values()) {
    const comes = ([v, e]) => at.get(v)?.get(e.at[e.from]), goes_ = ([v, e]) => at.get(v)?.has(e.at[e.to]), fed = (path, p) => { const [v, u, w] = [path[0], ...path.slice(-2)].map(g => g.v); return (chain.get(w) || []).some(l => (j => n.ownerOf(l[j - 1].v) === n.ownerOf(u) && l.slice(0, j).some(g => n.ownerOf(g.v) === n.ownerOf(v) && at.get(g.v)?.has(p)))(l.findIndex((g, i) => i && g.v === w))); }, all = []; let goal = null;
    const on = (t, pos, path, nos = t[3], firm = t[4], no = false) => {
      const [v, e, names] = t, been = new Set(path.flatMap(g => g.l.map(q => q.p))), way = after(v, pos), z = path.length ? way.findLastIndex(q => q.p === e.at[e.to]) : 0, far = q => n.miles(q.p, e.at[e.to]) ?? 0, part = i => ({ v, l: way.slice(0, i + 1), no }), back = i => way.slice(1, i + 1).some(q => been.has(q.p) && q.p !== way[0].p); if (z > 0) return back(z) || goal && v !== goal ? null : { path: [...path, part(z)], wait: 0 }; if (goes_(t) || path.length > 2) return null; let best = null;
      for (const o of l) {
        const [w, , its] = o; if (w === v || comes(o) || path.some(g => g.v === w)) continue; const says = lists.told(o[1], v, o[4]) || lists.told(t[1], w, t[4]), name = says || called(v, names, w, its), number = !name && lists.onto(v, w, nos, firm), both = !name && !number && n.ownerOf(v) === t[4] && n.ownerOf(w) === o[4]; if (!name && !number && !both || w === goal && !says) continue; let hub = null; way.forEach((q, i) => { const k = i && far(q) < far(way[0]) + ASIDE && place(w, q.p, mod(q.dep)); if (!k) return; const { nodes } = lines.get(w)[k[0]], wait = mod(nodes[k[1]].dep - q.arr); const ends = i === way.length - 1; if ((both ? wait <= SOON && ends && !k[1] : wait <= (says ? NAMED : WAIT) && (name || ends || !k[1] || n.ownerOf(v) === n.ownerOf(w))) && k[1] < nodes.length - 1 && (!hub || wait <= hub.wait)) hub = { i, k, wait }; });
        const r = hub && !back(hub.i) && on(o, hub.k, [...path, part(hub.i)], nos, firm, number), wait = r && r.wait + hub.wait; if (r && (!best || r.path.length < best.path.length || r.path.length === best.path.length && wait < best.wait)) best = { path: r.path, wait };
      } return best;
    };
    const from_ = t => { const s = comes(t), r = s && on(t, s[0], []); return r ? [[r, t]] : []; }, soon = (a, b) => a[0].wait - b[0].wait;
    if (l.length > 1) { all.push(...l.flatMap(from_)); for (const z of l.filter(t => goes_(t) && t[1].also.length && (!t[1].nos.length || [t[0], n.returnOf(t[0])].some(v => v && lists.numbers(v).some(k => t[1].nos.includes(k)))))) if (!all.some(([r]) => r.path.at(-1).v === z[0])) { goal = z[0]; all.push(...l.flatMap(from_).sort(soon).slice(0, 1)); } }      // the next train for each that has them where they come from, and the one before for each whose list names that: from C. B. & Q. No. 40, by the New York Central one day and the Pennsylvania the next
    for (const [{ path, wait }, [, e]] of all.sort(soon)) { if (pairs(path).every(k => had.has(k)) || !row(path, l) || fed(path, e.at[e.from])) continue; found.push({ l: path }); note(path); tally.listed = (tally.listed || 0) + 1; if (globalThis.SAY) console.log('LIST', path.map(g => `${g.v.title || '-'} ${n.ownerOf(g.v).slice(0, 10)} ${n.numberOf(g.v)} ${n.places[g.l[0].p].label}`).join(' > '), '|', e.from, e.to, wait); for (const k of pairs(path)) had.add(k); }
  }
  // and those of two trains of which a list names the one by its number, for the cars of the other: "Jacksonville to Detroit, from So. Ry. No. 4 at Cincinnati", over No. 302 of the New York Central. Each train of the list with the one that fits it best
  const spoken = [], sworn = new Set(); for (const { one, two, its, towns, from, to, e } of lists.spoken()) {
    const fits = []; for (const v of its) {
      let best = null; for (const w of its === one ? two : one) for (const p of towns) {
        const [x, y] = its === one ? [v, w] : [w, v]; for (const a of at.get(x)?.get(p) || []) for (const b of at.get(y)?.get(p) || []) { const q = lines.get(x)[a[0]].nodes[a[1]], r = lines.get(y)[b[0]].nodes[b[1]], wait = mod(r.dep - q.arr); if (wait > HELD || best && best.wait <= wait) continue; const l = until(x, a), m = after(y, b); if (l.length > 1 && m.length > 1 && !m.slice(1).some(q => l.slice(0, -1).some(o => o.p === q.p))) best = { wait, l: [{ v: x, l }, { v: y, l: m }] }; }
      } if (best) fits.push({ ...best, has: best.l[its === one ? 0 : 1].l.some(q => q.p === (its === one ? from : to)) });
    }
    // of several trains with the number those that have the town where the cars come from, or go to: from Columbus to Chicago that is No. 35 of the Chesapeake and Ohio, and not the Iroquois of the New York Central
    const own = fits.some(f => f.has) ? fits.filter(f => f.has) : fits, least = Math.min(...own.map(f => f.wait)); if (!own.length) { tally.spoken_not = (tally.spoken_not || 0) + 1; if (globalThis.SAY) console.log('SPOKEN NOT', its.map(v => v.id).join(), '|', (its === one ? two : one).map(v => v.id).join(), '|', towns.map(p => n.places[p].label).join(), e.nos.join(), e.line.slice(0, 140)); }
    for (const { l, wait } of own) { const k = pairs(l)[0]; if (wait > least + WAIT || sworn.has(k)) continue; had.add(k); sworn.add(k); spoken.push({ l, told: [from, to] }); tally.spoken = (tally.spoken || 0) + 1; if (globalThis.SAY) console.log('SPOKEN', l.map(g => `${g.v.title || '-'} ${n.ownerOf(g.v).slice(0, 10)} ${n.numberOf(g.v)} ${n.places[g.l[0].p].label}`).join(' > '), wait, e.line.slice(0, 120)); }
  }
  // and those that a table has in one column, where the lists of both have the cars too: New York 9:10, White River Junction 15:50 and 16:20, Montreal 21:30. The page of each train has only its own part of such a column
  for (const v of trains) for (const x of v.tables) {
    const gs = []; let was = null; for (let c = n.start[x]; c < n.start[x + 1]; c++) {
      const q = { p: n.P[c], arr: n.T[c], dep: n.T[c] }, a = was; if (q.p < 0) continue; was = q; if (!a || a.p === q.p) continue; const g = gs.at(-1), w = g && goes(g.v, a, q) ? g.v : [...there(a)].map(w => [w, goes(w, a, q)]).filter(([, k]) => k > 1 && n.miles(a.p, q.p) > NEAR).sort((x, y) => y[1] - x[1] || x[0].id - y[0].id)[0]?.[0]; if (!w) continue;
      const l = between(w, of_(w, a), of_(w, q)); if (w === g?.v) g.l.push(...l.slice(1)); else gs.push({ v: w, l });
    }
    if (gs.length < 2 || pairs(gs).every(k => had.has(k)) || new Set(gs.map(g => g.v)).size < gs.length || gs.some((g, i) => i && g.l[0].p !== gs[i - 1].l.at(-1).p)) continue; const [f, z] = [gs[0], gs.at(-1)]; f.l = [...until(f.v, of_(f.v, f.l[0])).slice(0, -1), ...f.l]; z.l.push(...after(z.v, of_(z.v, z.l.at(-1))).slice(1)); const said = lists.said(gs.map(g => g.v), gs.map(g => g.l)); const head = String(n.no[x] || '').match(/\d+/g) || [], in_ = g => (String(n.numberOf(g.v)).match(/\d+/g) || []).map(k => head.indexOf(k)).find(k => k >= 0) ?? -1, both = i => head.length > 1 && in_(gs[i]) >= 0 && in_(gs[i + 1]) > in_(gs[i]);      // a column headed 25-155-33 says itself that the cars of No. 25 go on in No. 155, and then in No. 33
    if (!pairs(gs).every((k, i) => had.has(k) || both(i) || said.some(r => r.a[0] <= i && r.z[0] > i && [i, i + 1].every(j => r.by.includes(gs[j].v))))) continue;
    found.push({ l: gs }); tally.columns = (tally.columns || 0) + 1; if (globalThis.SAY) console.log('COLUMN', x, gs.map(g => `${g.v.title || '-'} ${n.ownerOf(g.v).slice(0, 10)} ${n.numberOf(g.v)} ${n.places[g.l[0].p].label}`).join(' > '), '|', said.map(r => r.key).join(', ')); for (const k of pairs(gs)) had.add(k);
  }
  // and the whole way of the cars of a train, over all the trains that are known to hand cars on, one to the next, where each of them has these cars in its list: No. 3 of the Pennsylvania has one for Houston, that goes on in No. 1 of the Missouri Pacific, from Little Rock in No. 31, from
  // Texarkana in No. 21 and from Palestine in No. 31 again
  const next_ = new Map(), road = ({ l }) => l.slice(1).forEach((g, i) => { const { p, arr, dep } = g.l[0], m = next_.get(l[i].v) || next_.set(l[i].v, new Map()).get(l[i].v); m.set(`${g.v.id} ${p}`, { w: g.v, p, arr: l[i].l.at(-1).arr, dep: g.l.length > 1 ? dep : arr }); }); [...found, ...spoken].forEach(road);
  for (const { v, e } of lists.carried()) {
    const start = at.get(v)?.get(e.at[e.from]), goal = e.at[e.to]; if (!start || at.get(v)?.has(goal)) continue; const key = `${e.from} ${e.to}`, has = w => lists.of(w).ways.has(key); let best = null;
    const go = (v, pos, path, wait) => {
      const way = after(v, pos), z = way.findIndex((q, i) => i && q.p === goal), been = new Set(path.flatMap(g => g.l.map(q => q.p))), clean = i => !way.slice(1, i + 1).some(q => been.has(q.p)); if (z > 0) { if (clean(z) && (!best || path.length + 1 < best.path.length || path.length + 1 === best.path.length && wait < best.wait)) best = { path: [...path, { v, l: way.slice(0, z + 1) }], wait }; return; } if (path.length > 4) return;
      for (const { w, p, arr, dep } of next_.get(v)?.values() || []) { if (!has(w) || path.some(g => g.v === w && g.l.at(-1).p !== p && path.at(-1).v === w)) continue; const i = way.findIndex((q, i) => i && q.p === p && [q.arr, q.dep].some(t => mod(t) === mod(arr))), k = place(w, p, mod(dep)); if (i < 1 || !k || !clean(i)) continue; const { nodes } = lines.get(w)[k[0]]; if (k[1] >= nodes.length - 1 || path.length && path.some(g => g.v === w) && nodes.slice(k[1]).some(q => been.has(q.p) && q.p !== p)) continue; go(w, k, [...path, { v, l: way.slice(0, i + 1) }], wait + mod(nodes[k[1]].dep - way[i].arr)); }
    }; go(v, start[0], [], 0); if (!best || best.path.length < 3) continue; const k = best.path.map(g => g.v.id).join('>'); if (had.has(k)) continue; had.add(k); found.push({ l: best.path }); tally.carried = (tally.carried || 0) + 1; if (globalThis.SAY) console.log('CARRIED', best.path.map(g => `${g.v.title || '-'} ${n.ownerOf(g.v).slice(0, 10)} ${n.numberOf(g.v)} ${n.places[g.l[0].p].label}`).join(' > '), '|', key, best.wait, e.line.slice(0, 90));
  }
  for (const c of found) { settle(c.l); c.l = c.l.reduce((l, g) => { if (l.at(-1)?.v === g.v) l.at(-1).l.push(...g.l.slice(1)); else l.push({ ...g, l: g.l.slice() }); return l; }, []); }
  for (const { l } of found) l.slice(1).forEach((g, i) => { const k = `${l[i].v.id}>${g.v.id}`, t = `${g.l[0].p}|${mod(g.l[0].arr)}|${mod(g.l[0].dep)}`; (joints.get(k) || joints.set(k, []).get(k)).push(t); });
  // two trips meet in one town, whatever the pages say: where one of them ends or begins, or else where most pages have it
  const joint = new Map([...joints].map(([k, l]) => { const [x, y] = k.split('>').map(i => n.all[i]), end = lines.get(x)[0]?.nodes.at(-1)?.p, start = lines.get(y)[0]?.nodes[0]?.p, worth = ([t, c]) => { const [p, a, b] = t.split('|').map(Number); return 1e4 * !!(place(x, p, a) && place(y, p, b)) + 1e3 * ((p === end) + (p === start)) + c; }; return [k, [...sum(l)].sort((a, b) => worth(b) - worth(a) || (a[0] < b[0] ? -1 : 1))[0][0].split('|').map(Number)]; }));
  /**
   * The stops of each trip of a chain: on its own line where that goes by the towns where it meets the ones before and after, and else as the page has them; the first one from where it begins, and the last one to where it ends.
   * A trip that the page has only before it begins, or after it ends, is not in the chain: { bad: which one }.
   */
  const way = gs => {
    const last = gs.length - 1, here = gs.slice(1).map(({ l: [q] }) => [q.p, mod(q.arr), mod(q.dep)]), j = gs.slice(1).map((g, i) => joint.get(`${gs[i].v.id}>${g.v.id}`)), node = (v, [k, h]) => lines.get(v)[k].nodes[h];
    const own = ({ v }, i) => { const a = i && place(v, j[i - 1][0], j[i - 1][2]), z = i < last && place(v, j[i][0], j[i][1]), w = a !== undefined && z !== undefined && (i && i < last ? between(v, a, z) : i ? after(v, a) : until(v, z)); return w?.length > 1 ? { w, a, z } : null; };
    let ws; for (let more = true; more;) { more = false; ws = gs.map(own); ws.forEach((w, i) => { if (!w) for (const k of [i - 1, i]) if (j[k] && j[k] !== here[k]) { j[k] = here[k]; more = true; } }); }      // where one of them does not come to that town, they meet where the page says
    // cars that go on to a town that is not on the line of the last train leave it before: with them it does not go to its end
    const by = (l, q) => l.some((a, i) => i && n.miles(l[i - 1].p, q.p) + n.miles(q.p, a.p) <= 1.25 * n.miles(l[i - 1].p, a.p) + 15);
    const out = gs.map(({ v, l }, i) => {
      const o = ws[i], known = l.map(q => twin(v, q) && place(v, q.p, mod(q.arr))), f = known.findIndex(Boolean), e = known.findLastIndex(Boolean); if (e < 0) return o?.w || null; const head = until(v, known[f]), tail = after(v, known[e]);
      if (!o && f === e && !(e < l.length - 1 && tail.length > 1 || f && head.length > 1)) return null; const start = i ? null : !f || by(head, l[0]) ? head : [...l.slice(0, f), head.at(-1)], end = i < last ? null : e === l.length - 1 || by(tail, l.at(-1)) ? tail : [tail[0], ...l.slice(e + 1)];
      if (!o) return [...(start ? start.slice(0, -1) : l.slice(0, f)), ...l.slice(f, e + 1), ...(end ? end.slice(1) : l.slice(e + 1))];
      const on = !i ? known[f] : known[e], w = !i ? between(v, on, o.z) : i === last ? between(v, o.a, on) : null; return !w ? o.w : i ? [...w, ...end.slice(1)] : [...start.slice(0, -1), ...w];      // by the branch that the page has
    }), bad = out.findIndex(w => !(w?.length > 1)); return bad < 0 ? { ws: out } : { bad };
  };
  const ways = [], add = gs => { if (gs.length < 2) return; const { ws, bad } = way(gs); if (!ws) { tally.no_way++; add(gs.slice(0, bad)); add(gs.slice(bad + 1)); return; }
    // no car goes on by ferry or bus: where that is between two trains, the way of the cars ends with the one, or begins with the other
    const wet = ws.findIndex((w, i) => i && (railed(w)[0] !== w[0] || railed(ws[i - 1]).at(-1) !== ws[i - 1].at(-1))); if (wet > 0) { tally.wet = (tally.wet || 0) + 1; add(gs.slice(0, wet)); add(gs.slice(wet)); return; }
    ways.push({ vs: gs.map(g => g.v), ws }); };
  /** One of the trains goes all the way by itself, and over every town where cars are handed on: a list that has these cars means that train, and nobody takes the Dakotan from Minneapolis to the Morning Hiawatha in St. Paul, which has been there. */
  const alone = (v, c) => { const on = [c.go[0], ...c.ws.slice(1).map(w => w[0].p), c.go[1]]; return lines.get(v).some(l => { let i = -1; return on.every(p => (i = l.nodes.findIndex((q, k) => k > i && q.p === p)) >= 0); }); };
  for (const { l } of found) add(l); for (const { l, told } of spoken) ways.push({ vs: l.map(g => g.v), ws: l.map(g => g.l), told }); for (const c of lists.ways(ways)) { c.go = [railed(c.ws[0])[0].p, railed(c.ws.at(-1)).at(-1).p, c.go[2]]; if (c.vs.length > 1 && !c.told && c.vs.some(v => alone(v, c))) { tally.own_cars = (tally.own_cars || 0) + 1; if (process.env.OWN) console.log(c.vs.map((v, i) => `${n.address(v)} ${n.numberOf(v)}: ${n.places[c.ws[i][0].p].label} > ${n.places[c.ws[i].at(-1).p].label}`).join(' | '), c.go[2]); continue; } const k = c.vs.map((v, i) => `${v.id}:${c.ws[i][0].p}:${c.ws[i].at(-1).p}`).join('>'), o = chains.get(k); if (o) o.go.push(c.go); else chains.set(k, { ...c, go: [c.go] }); }
  // a train of three stops or less that comes to the other one, or leaves it, with one that has all its towns and more is that one, out of a summary
  const beside = new Map(); for (const [k, { vs, ws }] of chains) for (const [i, o] of [[0, 1], [vs.length - 1, vs.length - 2]]) { const w = ws[i], q = i ? w[0] : w.at(-1), key = `${vs[o].id} ${!!i} ${q.p} ${mod(i ? q.dep : q.arr)}`; (beside.get(key) || beside.set(key, []).get(key)).push({ k, v: vs[i], w, two: vs.length === 2 }); }
  for (const l of beside.values()) for (const a of l) if (a.two && a.w.length < 4 && l.some(b => b.v !== a.v && b.w.length > a.w.length && a.w.every(q => b.w.some(o => o.p === q.p)))) { chains.delete(a.k); tally.repeats = (tally.repeats || 0) + 1; }
  tally.chains = chains.size; tally.further = longer.size;

  /* ---------- each page with all chains of its trip ---------- */
  const of = new Map(); for (const c of chains.values()) c.vs.forEach((v, i) => { const l = of.get(v) || of.set(v, []).get(v); if (i < c.vs.length - 1) l.push({ ...c, i, d: 1 }); if (i) l.push({ ...c, i, d: -1 }); });
  const steps = l => l.map((v, i) => i ? v - l[i - 1] : v), coaches = met(n, trains, lines); site.pages = [];
  for (const [v, web] of pages) {
    const own = new Set(lines.get(v).flatMap(l => l.nodes));
    /** The stops from this trip outward: with the trip that has the hop between it and the one before, and with the times of this page. back: where they come to this trip again. */
    const outward = ({ vs, ws, i, d }) => {
      const s = ws[i].map(q => own.has(q) ? q : twin(v, q)), hub = d > 0 ? s.findLast(Boolean) : s.find(Boolean), l = []; let now = hub, back = null; if (!hub) return {};
      for (let k = i + d; vs[k]; k += d) {
        const s = d > 0 ? ws[k] : ws[k].slice().reverse(); if (vs[k] === v) { back = s.find(q => own.has(q)); if (back && back.p === l.at(-1).q.p) l.pop(); break; }
        const gap = d > 0 ? s[0].dep - now.arr : now.dep - s[0].arr, off = d * (DAY * Math.ceil((-15 - gap) / DAY)); s.slice(s[0].p === (now.q || now).p ? 1 : 0).forEach(q => l.push({ q, v: vs[k], arr: q.arr + off, dep: q.dep + off })); now = l.at(-1);
      } return l.length ? { hub, l, back } : {};
    };
    // in one line with it goes what had been so, or has its name
    const end = (l, q, d) => d > 0 ? !l.to && l.nodes.at(-1) === q : !l.from && l.nodes[0] === q, with_ = (l, d, o) => !l.whose.includes(v) || l.next?.[d]?.has(o) || !!v.title && o.title === v.title;
    const todo = (of.get(v) || []).map(c => ({ ...outward(c), d: c.d, go: c.go })).filter(c => c.hub).map(c => ({ ...c, on: end(c.hub.lane, c.hub, c.d) && with_(c.hub.lane, c.d, c.l[0].v) })).sort((a, b) => b.on - a.on || b.on && web.stem.includes(b.hub) - web.stem.includes(a.hub) || b.l.length - a.l.length);
    for (const { hub, l, d, go, back } of todo) {
      const on = new Set();      // the lines that its cars go along
      // how far the page has it already
      const has = new Map(); for (const lane of web.lanes) { const s = strip(lane); for (let h = 1; h < s.length; h++) { const q = d > 0 ? s[h] : s[h - 1], o = owner(web, lane, h); if (o && o !== v && q.p >= 0) (has.get(`${o.id}|${q.p}`) || has.set(`${o.id}|${q.p}`, []).get(`${o.id}|${q.p}`)).push(q); } }
      const here = l.map(e => (has.get(`${e.v.id}|${e.q.p}`) || []).find(q => [q.arr, q.dep].some(t => [e.arr, e.dep].some(u => Math.abs(mod(t - u + DAY / 2) - DAY / 2) <= 10)))), next = i => { while (i < l.length && !here[i]) i++; return i; };
      for (let i = 0, from = hub; i < l.length;) {
        if (here[i]) { from = here[i++]; on.add(from.lane); continue; } const j = next(i); if (l[j]?.v === l[i].v) { i = j; continue; }      // a train that is there already, from another stop on
        const off = i ? DAY * Math.round((from.arr - l[i - 1].arr) / DAY) : 0; let rest = l.slice(i, j), join = null; if (j < l.length) { const s = strip(here[j].lane); join = s[s.indexOf(here[j]) - d]; if (!join || join.p !== rest.at(-1).q.p || join.lane === from.lane) { i = j; continue; } rest.pop(); } else join = back; i = j;
        do {
          const old = !!rest.length && end(from.lane, from, d) && with_(from.lane, d, rest[0].v), to = old ? from.lane : { from: d > 0 ? from : null, to: d > 0 ? null : from, beyond: true, cars: true, days: '', nodes: [], whose: [null], others: [] }, z = old ? rest.findIndex(e => !with_(to, d, e.v)) : -1, part = z < 0 ? rest : rest.slice(0, z);
          const new_ = part.map(({ q, arr, dep }) => ({ ...q, arr: arr + off, dep: dep + off, lane: to })), whose = part.map(e => e.v); from = new_.at(-1) || from; rest = rest.slice(part.length); on.add(to);
          if (d > 0) { to.nodes.push(...new_); to.whose.push(...whose); } else { to.nodes.unshift(...new_.reverse()); to.whose.splice(1, 0, ...whose.reverse()); } if (!old) { web.lanes.push(to); tally.lanes++; }
          if (join && !rest.length && !(d > 0 ? to.to : to.from)) { to[d > 0 ? 'to' : 'from'] = join; to.whose.splice(d > 0 ? to.whose.length : 1, 0, l[j - 1].v); }
        } while (rest.length);
      }
      for (const lane of on) for (const one of go) if (one[0] !== one[1] && !(lane.go ??= []).some(g => g[0] === one[0] && g[1] === one[1])) lane.go.push(one);
    }
    for (const { q, way, out, v: o } of coaches.get(v) || []) {      // the hub, the stops of the coach beyond it
      const off = DAY * Math.round((q.arr - way.at(out ? 0 : -1).arr) / DAY), lane = { from: out ? q : null, to: out ? null : q, beyond: true, coach: true, days: '', others: [] }; lane.nodes = way.slice(+out, out ? undefined : -1).map(s => ({ ...s, arr: s.arr + off, dep: s.dep + off, lane, firm: n.ownerOf(o), said: '' })); lane.whose = [null, ...lane.nodes.map(() => o)]; web.lanes.push(lane); tally.coaches++;
    }
    // cars that begin and end on one and the same branch are no branch of this train, but another train's: from Cincinnati to Roanoke, on the page of the one from Winston-Salem to Roanoke. A line that only they go along is not on the page
    // no line of another train hangs on a stop across the water from the train's own rails: nothing goes over from Montreal in New York to one that leaves from Weehawken. And none is beside another with the same hops at the same minutes
    { const main = web.lanes[0], cut = new Set(), hops_ = l => strip(l).map((q, i, s) => i ? `${s[i - 1].p} ${s[i - 1].dep} ${q.p} ${q.arr}` : '').slice(1); n.afoot(web); const land = new Set(railed(web.stem)), wet = new Set(web.stem.filter(q => !land.has(q)));
      const drop = l => { cut.add(l); for (const k of web.lanes) if (!cut.has(k) && k !== main && [k.from, k.to].some(q => q?.lane === l)) drop(k); };
      if (wet.size) for (const l of web.lanes) if (l !== main && !l.whose.includes(v) && !cut.has(l) && [l.from, l.to].some(q => wet.has(q))) drop(l);
      for (const l of web.lanes) { if (l === main || cut.has(l) || l.whose.includes(v) || web.lanes.some(k => k !== l && [k.from, k.to].some(q => q?.lane === l))) continue; const h = hops_(l), k = h.length && web.lanes.find(k => k !== l && !cut.has(k) && (o => h.every(x => o.has(x)))(new Set(hops_(k)))); if (k) { cut.add(l); if (k !== main) for (const g of l.go || []) if (!(k.go ??= []).some(o => o[0] === g[0] && o[1] === g[1])) k.go.push(g); } }
      if (cut.size) { web.lanes = web.lanes.filter(l => !cut.has(l)); tally.wet_lines = (tally.wet_lines || 0) + cut.size; } }
    // a car goes as far as the last stop before the ferry or the bus, whatever town its list calls it after: those "to San Francisco" stay in Oakland
    const rides = n.afoot(web), on_ = ([a, b]) => web.lanes.flatMap((l, i) => l === web.lanes[0] || l.go?.some(g => g[0] === a && g[1] === b) ? rides[i] : []), ashore = (g, d) => { let p = g[d > 0 ? 1 : 0]; for (let k = 9; k--;) { const l = on_(g).filter(([, a, b]) => a && b && a.p !== b.p && (d > 0 ? b : a).p === p); if (!l.length || !l.every(([o]) => o.by) || !l.some(([o]) => o.by !== 'steamer')) return p; p = l[0][d > 0 ? 1 : 2].p; } return p; };
    const ends_ = new Map(web.lanes.flatMap(l => l.go || []).map(g => [g[0] + ' ' + g[1], [ashore(g, -1), ashore(g, 1)]])); for (const l of web.lanes) if (l.go) { const had = new Set(); l.go = l.go.map(([a, b, ...sure]) => [...ends_.get(a + ' ' + b), ...sure]).filter(([a, b]) => a !== b && !had.has(a + ' ' + b) && had.add(a + ' ' + b)); }
    if (web.lanes.some(l => l.go)) for (let again = true; again;) {
      again = false; const { marks, parts, aside } = lettered(n, web), at = new Map(); for (const [q, m] of marks) for (const { key } of m) (at.get(key) || at.set(key, []).get(key)).push(q.lane);
      for (const [lane, own] of parts) for (const o of own) { const [a, b] = at.get(o.key) || []; if (o.key === lane || a !== b || a === web.lanes[0] || !a || aside(a)) continue; const left = lane.go.filter(g => g[0] !== o.a || g[1] !== o.b); if (left.length === lane.go.length) { (tally.alone_and_stays ??= []).push(`${v.id} ${n.places[o.a]?.label} > ${n.places[o.b]?.label}`); continue; } /* nothing to take away: once more would find the same for ever */ lane.go = left; tally.alone = (tally.alone || 0) + 1; again = true; }
      if (!again) break; web.lanes = web.lanes.filter(l => l === web.lanes[0] || !l.cars || l.go?.length || web.lanes.some(o => o !== l && (o.from?.lane === l || o.to?.lane === l)));
    }
    within(web, v); if (print(web) === was.get(v) && !web.lanes.some(l => l.go)) continue; tally.pages++; for (const l of web.lanes) { const s = strip(l); for (let h = 1; h < s.length; h++) { const q = s[h - 1].lane === l ? s[h - 1] : s[h]; if (l.whose[h] && q.lane === l) q.firm = n.ownerOf(l.whose[h]); } }      // a hop is on the line of the company whose train it is
    const all = web.lanes.flatMap(l => l.nodes), hops = [], stem = []; for (const q of web.stem) { const i = all.indexOf(q); if (stem.at(-1)?.[1] === i - 1) stem.at(-1)[1] = i; else stem.push([i, i]); }
    web.lanes.forEach((l, i) => l.whose.forEach((o, h) => { const e = hops.at(-1); if (!h || !o || o === v) return; if (e?.[0] === i && e[3] === o.id && e[2] === h - 1) e[2] = h; else hops.push([i, h, h, o.id]); }));
    site.pages.push([v.id, web.lanes.map(l => [(l.beyond ? 1 : 0) + (l.cars ? 2 : 0) + (l.coach ? 4 : 0), all.indexOf(l.from), all.indexOf(l.to), steps(l.nodes.map(q => q.c)), steps(l.nodes.map(q => q.arr)), l.nodes.map(q => q.dep - q.arr), l.nodes.flatMap((q, k, m) => !k || q.firm !== m[k - 1].firm || q.said !== m[k - 1].said ? [k, n.ops.indexOf(q.firm), q.said] : []), l.days ? n.dayList.findIndex(d => d[0] === l.days) : -1, ...(l.go ? [l.go.map(([a, b, sure]) => [a, b, +sure])] : [])]), hops, stem, +(longer.has(v) || grown.has(v))]);
  }
  // where a train, a bus or a car begins it does not stop on signal, nor only to let people off, and where it ends not only to take them on, whatever its column says there: an f before the first time is mostly a †
  const edge = [new Set(), new Set()], never = (q, e, flags) => { for (const c of q ? n.halts(q).map(h => h.c) : []) if (n.F[c] & flags) edge[e].add(c); };
  for (const v of n.trips) { const c = n.sections(v)[0].calls, web = pages.get(v), s = web?.stem || []; for (const [e, i, side, flags] of [[0, 0, 'from', FLAG | LEAVE], [1, -1, 'to', FLAG | BOARD]]) { const o = c.at(i); if (o && n.F[o.c] & flags) edge[e].add(o.c); never(s.at(i), e, flags); for (const l of web?.lanes || []) if (!l[side] && l.go?.some(g => g[e] === l.nodes.at(i)?.p)) never(l.nodes.at(i), e, flags); } }
  site.b = edge.map(l => [...l]);
  tally.met_only = lists.dropped.size; return tally;
}

/**
 * The coaches that a railroad runs from its trains to a town beside the line, and to them from there: from Lamy to Santa Fe, from Harriman to Newburgh. Those that a table prints in the column of the train (Network.meets), and for a train with a name each one that leaves within MEETS minutes, or comes in within them,
 * on its way and not where it begins or ends, and there and back or not at all: what a table prints one way is looked for the other way as well, and may wait as long, whoever runs it: from La Junta to Denver at 6 PM for the Chief from Los Angeles, and from Denver just after midnight for the one from Chicago.
 * -> Map(trip -> [{ q: its stop where they meet, way: the stops of the coach, out: whether it goes on from there, v: the trip of the coach }])
 */
function met(n, trains, lines) {
  const list = (m, k) => m.get(k) || m.set(k, []).get(k), way_ = v => { const way = n.mine(v)[0]?.nodes || []; return { v, way, a: way[0], z: way.at(-1) }; }, figures = s => String(s).match(/\d+/g) || [], own = new Map(), told = new Map(), ends = new Map(), out = new Map(), here = new Map();
  for (const v of n.trips) if (!n.isTrain(v.runs[0])) { const o = way_(v); if (o.way.length < 2) continue; list(ends, `${o.a.p} ${o.z.p}`).push(o); if (n.miles(o.a.p, o.z.p) <= ASIDE) list(own, n.ownerOf(v)).push(o); }
  for (const [x, y] of n.meets) { const o = way_(n.service(y)); if (o.way.length > 1) for (const no of figures(n.no[x])) list(told, `${n.operator(x)} ${no}`).push(o); }
  const said = v => figures(n.numberOf(v)).flatMap(no => told.get(`${n.ownerOf(v)} ${no}`) || []);
  for (const v of trains) {
    const printed = new Set(said(v)), w = n.returnOf(v), all = [...printed, ...v.title && own.get(n.ownerOf(v)) || [], ...w?.turn === v.id ? said(w).flatMap(o => ends.get(`${o.z.p} ${o.a.p}`) || []) : []]; if (!all.length) continue;
    const at = new Map(lines.get(v).flatMap(l => l.nodes).reverse().map(q => [q.p, q])), best = new Map(), main = lines.get(v)[0]?.nodes || [], drawn = new Set(n.diagram(v).lanes.flatMap(l => l.nodes).map(q => q.p));
    const boats = new Set(n.afoot(n.diagram(v)).flat().filter(([o, a, b]) => o.by === 'ferry' && a && b).flatMap(([, a, b]) => [`${a.p} ${b.p}`, `${b.p} ${a.p}`]));      // from Jersey City to New York there is the ferry, and beside it the coach of the Erie to Rockefeller Center
    for (const o of all) for (const [p, far, wait, goes] of [[o.a.p, o.z.p, q => Math.min(mod(o.a.dep - q.arr), mod(o.a.dep - q.dep)), true], [o.z.p, o.a.p, q => Math.min(mod(q.dep - o.z.arr), mod(q.arr - o.z.arr)), false]]) {
      const q = at.get(p), sure = printed.has(o); if (!q || drawn.has(far) && !(sure && boats.has(`${p} ${far}`)) || !sure && (p === main[0]?.p || p === main.at(-1)?.p)) continue; const w = wait(q), k = `${p} ${far} ${goes}`; const e = best.get(k); if (w <= TOLD && !(e && (e.sure > sure || e.sure === sure && e.w <= w))) best.set(k, { w, q, way: o.way, out: goes, v: o.v, sure });
    }
    if (best.size) out.set(v, best);
  }
  const near = o => o.sure || o.w <= MEETS, pair = k => k.split(' ').slice(0, 2).join(' ');
  for (const [v, l] of out) { const w = n.returnOf(v), back = [...w && w.turn === v.id && out.get(w) || []]; here.set(v, [...l].filter(([k, o]) => o.sure || back.some(([b, r]) => pair(b) === pair(k) && (r.sure || near(o) && near(r)))).map(([, o]) => o)); }
  return here;
}

/**
 * Leaves of a page the lines of its own train, and those of others that join two of them. Cars that never ride on it do not come back either: those from Miami to Kansas City go by the Florida Special of the Florida East Coast, and leave Jacksonville another way
 * than that of the Atlantic Coast Line to New York. -> the page as it was, for comparison
 */
function bare(web, v) {
  const own = l => l.whose.includes(v), joined = () => { const keep = new Set(web.lanes.filter(own)); for (const l of keep) for (const q of [l.from, l.to]) if (q) keep.add(q.lane); web.lanes = web.lanes.filter(l => keep.has(l)); }; joined(); const held = q => web.lanes.some(l => l.from === q || l.to === q);
  for (const l of web.lanes) for (const d of [1, -1]) for (;;) {      // what is another train's at either end of a line goes too
    const h = d > 0 ? l.whose.length - 1 : 1, q = d > 0 ? l.to || l.nodes.at(-1) : l.from || l.nodes[0]; if (h < 1 || l.whose[h] === v || !own(l) || q.lane === l && held(q)) break; ((l.next ??= {})[d] ??= new Set()).add(l.whose[h]); l.whose.splice(h, 1); if (q.lane !== l) l[d > 0 ? 'to' : 'from'] = null; else if (d > 0) l.nodes.pop(); else l.nodes.shift();
  } joined();
  // of a line without a hop of the train only what is between two of its own stays: nobody rides on it who is ever in the train
  for (let more = true; more;) { more = false; for (const l of web.lanes) {
    if (own(l)) continue; const s = strip(l), on = s.map((q, i) => (i === 0 && l.from || i === s.length - 1 && l.to || web.lanes.some(k => k !== l && (k.from === q || k.to === q))) ? i : -1).filter(i => i >= 0), [a, z] = [on[0], on.at(-1)]; if (on.length > 1 && !a && z === s.length - 1) continue; more = true;
    if (on.length > 1) { const f = l.from ? 1 : 0; l.nodes = l.nodes.slice(Math.max(0, a - f), z - f + 1); l.whose = [null, ...l.whose.slice(a + 1, z + 1)]; if (a) l.from = null; if (z < s.length - 1) l.to = null; break; }
    const q = s[a], k = q?.lane === l && web.lanes.find(k => k !== l && (k.from === q || k.to === q)); if (k) { const by = k.nodes.at(k.from === q ? 0 : -1); q.lane = k; if (by) { q.firm = by.firm; q.said = by.said; } if (k.from === q) { k.from = null; k.nodes.unshift(q); } else { k.to = null; k.nodes.push(q); } } web.lanes.splice(web.lanes.indexOf(l), 1); break;
  } }
  // and a piece that hangs on nothing, with no town that the rest has not got, is what another table says of it: No. 22 is in Petersburg at 9:30 in one and at 10:21 in the other
  const on = new Set([web.stem[0]?.lane || web.lanes[0]]); for (let k = 0; k < on.size;) { k = on.size; for (const l of web.lanes) if (on.has(l) || [l.from, l.to].some(q => q && on.has(q.lane))) { on.add(l); for (const q of [l.from, l.to]) if (q) on.add(q.lane); } }
  const at = new Set([...on].flatMap(l => l.nodes.map(q => q.p))); web.lanes = web.lanes.filter(l => on.has(l) || l.nodes.some(q => !at.has(q.p)));
  within(web, v);
}

/**
 * A line of the train itself that ends where its main line begins, or begins where that ends, is more of the main line if one column has both under the same number, and the train that goes back has that town as well: No. 6 of the Milwaukee Road comes from
 * Marmarth, and not only from Minneapolis. And one that leaves the main line and has only stops of it, at the same minutes, is the main line once more. -> whether the main line has grown
 */
function whole(web, v, n) {
  const main = web.stem[0]?.lane, back = n.returnOf(v), on = new Set(main?.nodes.map(q => `${q.p} ${q.arr} ${q.dep}`)), stops = l => new Set(l.flatMap(q => [`${q.p} ${mod(q.arr)}`, `${q.p} ${mod(q.dep)}`])); let grew = false; if (!main) return grew;
  for (const l of web.lanes.slice()) {
    if (l === main || !l.nodes.length || l.whose.some((o, h) => h && o !== v)) continue; const before = l.to === main.nodes[0] && !l.from && !main.from, after = l.from === main.nodes.at(-1) && !l.to && !main.to, [a, b] = before ? [l.nodes.at(-1), l.to] : [l.from, l.nodes[0]], far = l.nodes.at(before ? 0 : -1);
    const more = (before || after) && a.firm === b.firm && (!a.said || !b.said || a.said === b.said) && back && n.diagram(back).lanes.some(o => strip(o).some((q, h) => q.p === far.p && (o.whose[h] === back || o.whose[h + 1] === back))) && n.sections(v).some(r => { const has = stops(l.nodes), its = stops(main.nodes), at = r.calls.map(k => `${n.P[k.c]} ${mod(k.t)}`); return at.some(k => its.has(k)) && at.includes(`${far.p} ${mod(far.arr)}`) && at.filter(k => has.has(k)).length >= l.nodes.length; });
    const again = !more && l.nodes.length > 1 && l.from?.lane === main && !web.lanes.some(k => k.from?.lane === l || k.to?.lane === l) && l.nodes.every(q => on.has(`${q.p} ${q.arr} ${q.dep}`)); if (!more && !again) continue;
    web.lanes.splice(web.lanes.indexOf(l), 1); if (again) continue; grew = true;
    for (const q of l.nodes) q.lane = main; main.nodes = before ? [...l.nodes, ...main.nodes] : [...main.nodes, ...l.nodes]; main.whose = before ? [...l.whose, ...main.whose.slice(1)] : [...main.whose, ...l.whose.slice(1)]; web.stem = before ? [...l.nodes, ...web.stem] : [...web.stem, ...l.nodes];
  } return grew;
}

/** A hop from one station of a town to another there is no branch: 687 of the Baltimore & Ohio in Pittsburgh. What hangs on it hangs on the train itself, and is not drawn where it goes past the stops of a line that is there already, from one end of it to the other. */
function within(web, v) {
  for (const l of web.lanes.slice()) {
    const q = l.from || l.to; if (!q || l.from && l.to || !l.nodes.length || l.nodes.some(o => o.p !== q.p) || !web.lanes.some(k => k !== l && k.whose.includes(v))) continue;
    if (l === web.stem[0]?.lane) {      // the train is in Nashville at 2:20, and leaves at 2:30 with the line that calls everywhere
      const on = web.stem.find(o => o.lane !== l), s = q.lane.nodes, i = s.indexOf(q), j = s.indexOf(on); if (i < 0 || j <= i) continue; web.stem = [...s.slice(i, j), ...web.stem.slice(web.stem.indexOf(on))];
    } web.lanes.splice(web.lanes.indexOf(l), 1);
    for (const k of web.lanes.slice()) { let hung = false; for (const e of ['from', 'to']) if (k[e]?.lane === l) { k[e] = q; hung = true; } if (hung && !k.nodes.length && k.from?.lane === k.to?.lane) web.lanes.splice(web.lanes.indexOf(k), 1); }
  }
}

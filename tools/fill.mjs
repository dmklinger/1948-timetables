// The stops that a train has in the full table of its company, and not in what was made of it: before the stretches are given to the trips (share_runs.mjs). A summary has El Paso 8:30, Yuma 1:15, the table of the Southern Pacific has No. 43 in 28 towns between.
import { DAY, mod } from '../docs/network.js';
const STAND = 60, MIN = 1;      // the minutes that a train may stand where one table has when it comes, and the other when it leaves

/** site: what join_runs.mjs writes; n: a Network of it. Changes its runs (c, d, of, g) and its drawings (w). -> how many hops, and how many stops */
export function fill(site, n) {
  const figures = s => String(s ?? '').match(/\d+/g) || [], tally = { filled: 0, filled_stops: 0 }, at = new Map(), days = x => n.dayList[n.days[x]][1];
  for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && !(n.tables[n.tableOf[x]][5] & 3) && n.figures(x).length && n.start[x + 1] - n.start[x] > 2) for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) { const k = n.operator(x) + '|' + n.P[c]; (at.get(k) || at.set(k, []).get(k)).push(c); }
  const memo = new Map();
  /** The lines of the column between two stops, [{ c, t }]: a, b: { p, arr, dep } by the clock of the tables; not: the towns that it has already. */
  const between = (a, b, firm, nos, day, not) => {
    if (a.p < 0 || b.p < 0 || a.p === b.p) return null; const key = [a.p, a.arr, a.dep, b.p, b.arr, b.dep, firm, nos.join(), day].join(); let best = memo.get(key);
    if (best === undefined) { best = null; for (const c of at.get(firm + '|' + a.p) || []) {
      const x = n.tripOf[c], wait = mod(n.T[c] - a.arr); if (wait > a.dep - a.arr + STAND || !(nos.length ? n.figures(x).some(v => nos.includes(String(v))) : wait === a.dep - a.arr) || (days(x) & day) !== day) continue; if (n.P[c + 1] === a.p && n.tripOf[c + 1] === x) continue;      // the line where it leaves
      for (let d = c + 1; d < n.start[x + 1]; d++) if (n.P[d] === b.p) { const t = a.arr + wait + n.T[d] - n.T[c]; if (t <= b.dep + 1 && t >= b.arr - (nos.length ? STAND : 0) && d - c - 1 >= MIN && (!best || d - c > best.z - best.c)) best = { c, z: d, t0: a.arr + wait - n.T[c] }; break; }
    } memo.set(key, best); }
    if (!best) return null; const l = []; for (let c = best.c; c <= best.z; c++) if (n.P[c] >= 0) l.push({ c, p: n.P[c], t: n.T[c] + best.t0 }); const mid = l.filter(q => q.p !== a.p && q.p !== b.p); if (!mid.length || mid.some(q => not.has(q.p)) || l.some((q, i) => i && q.t < l[i - 1].t)) return null; return l;
  };
  // the terminal behind the first or the last station of a town: No. 116 of the Pennsylvania leaves Chicago from Union Station at 9:30 and calls at Englewood at 9:45, and what was made of it began at Englewood
  const tips = [new Map(), new Map()], min = t => mod(t), TOWN = 60; for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && n.figures(x).length) for (const e of [0, 1]) {
    const a = n.start[x], z = n.start[x + 1] - 1, [s, v] = e ? [z, -1] : [a, 1]; for (let c = s + v; c >= a && c <= z && n.P[c] >= 0 && n.P[c] === n.P[s]; c += v) for (const no of n.figures(x)) { const k = `${no}|${n.P[c]}|${min(n.T[c])}`; (tips[e].get(k) || tips[e].set(k, []).get(k)).push(c); }
  }
  /** The lines of a printed column of this train beyond line q, with which the run begins or ends, [{ c, p, t }]: l: the stops of the run, e: 1 at its end. Only to a station where the trains of the railroad begin and end, and of a column that has another town of the run at the same minute. */
  const beyond = (l, e, x) => {
    const q = l.at(-e), day = days(x), met = new Set(l.filter(o => o.p !== q.p).map(o => o.p + '|' + min(o.t))), had = new Set(l.filter(o => o.p === q.p).map(o => n.stationOf(o.c))), here = n.stationOf(q.c); if (q.p < 0 || !here) return []; let best = [];
    for (const no of n.figures(x)) for (const c of tips[e].get(`${no}|${q.p}|${min(q.t)}`) || []) {
      const y = n.tripOf[c], s = e ? n.start[y + 1] - 1 : n.start[y], v = e ? 1 : -1, m = []; if ((days(y) & day) !== day || n.stationOf(c) !== here || n.isEnd(s, n.operator(y)) !== true || had.has(n.stationOf(s))) continue; let other = false; for (let k = n.start[y]; k < n.start[y + 1] && !other; k++) other = n.P[k] !== q.p && met.has(n.P[k] + '|' + min(n.T[k])); if (!other) continue;
      for (let k = c + v; e ? k <= s : k >= s; k += v) { const t = q.t + n.T[k] - n.T[c]; if (v * (t - q.t) < 0 || Math.abs(t - q.t) > TOWN) { m.length = 0; break; } if (n.stationOf(k)) m.push({ c: k, p: q.p, t }); } if (m.length > best.length) best = m;
    } return best;
  };
  const m0 = n.start[n.printed], to = new Int32Array(n.start.at(-1) - m0); let base = m0;      // where the lines of the runs are afterwards: the drawings refer to them
  for (let i = 0; i < site.c.length; i++) {      // the runs
    const x = n.printed + i, size = n.start[x + 1] - n.start[x], stays = () => { for (let k = 0; k < size; k++) to[n.start[x] - m0 + k] = base + k; base += size; }; if (!n.isTrain(x)) { stays(); continue; } const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) l.push({ c: n.from[c - n.start[n.printed]], p: n.P[c], t: n.T[c], x: n.source_(c), old: c - n.start[x] }); const has = new Set(l.map(q => q.p)), out = []; let more = 0;
    for (const [j, q] of l.entries()) { out.push(q); const b = l[j + 1]; if (!b || b.p === q.p) continue; const first = l[j - 1]?.p === q.p ? l[j - 1] : q, last = l[j + 2]?.p === b.p ? l[j + 2] : b;
      for (const s of new Set([b.x, q.x])) { if (s >= n.printed) continue; const m = between({ p: q.p, arr: first.t, dep: q.t }, { p: b.p, arr: b.t, dep: last.t }, n.operator(s), n.figures(s).map(String), days(x), has); if (!m) continue; for (const k of m) { if (k.p === q.p ? k.t <= q.t : k.p === b.p && k.t >= b.t) continue; out.push({ ...k, x: n.tripOf[k.c] }); has.add(k.p); more++; } tally.filled++; break; } }
    for (const e of [0, 1]) { const m = l.length > 1 ? beyond(l, e, x) : []; if (!m.length) continue; for (const k of m) { const o = { ...k, x: n.tripOf[k.c] }; if (e) out.push(o); else out.unshift(o); more++; } tally.terminals = (tally.terminals || 0) + 1; if (process.env.LOOK) console.log('TERMINAL', e, n.operator(x).slice(0, 20), n.figures(x).join('-'), m.map(k => n.stationOf(k.c)).join(', ')); }
    if (!more) { stays(); continue; } tally.filled_stops += more; out.forEach((q, j) => { if (q.old !== undefined) to[n.start[x] - m0 + q.old] = base + j; }); base += out.length; site.c[i] = out.map((q, j) => j ? q.c - out[j - 1].c : q.c); site.d[i] = out.map(q => Math.round((q.t - n.T[q.c]) / DAY)); site.of[i] = [...new Set([...site.of[i], ...out.filter(q => q.old === undefined).map(q => q.x)])];
    const now = new Map(out.flatMap((q, j) => q.old === undefined ? [] : [[q.old, j]])), g = site.g?.find(g => g[0] === x); if (g) g[1] = g[1].map((v, j) => j % 3 === 2 ? v : now.get(v) ?? v);
  }
  const steps = l => l.map((v, i) => i ? v - l[i - 1] : v);
  for (const [web, raw] of site.w) {      // the drawings
    const lanes = raw.map(l => { let c = 0, t = 0; return l[3].map((d, i) => { c += d; t += l[4][i]; return { c: c < m0 ? c : to[c - m0], p: n.P[c], arr: t, dep: t + l[5][i] }; }); }); for (const [i, l] of raw.entries()) l[3] = steps(lanes[i].map(q => q.c));
    const v = n.services[web]; if (!v || !n.isTrain(v.runs[0])) continue; const day = days(v.runs[0]), flat = lanes.flat(), from = raw.map(l => [1, 2].map(k => flat[l[k]])); let more = 0;
    for (const [i, l] of lanes.entries()) { const firms = raw[i][6], has = new Set(l.map(q => q.p)), out = []; let firm = '', no = ''; if (raw[i][0] & 4) continue;      // a coach
      for (const [j, q] of l.entries()) { const f = firms.findIndex((v, k) => k % 3 === 0 && v === j); if (f >= 0) { firm = n.ops[firms[f + 1]] || ''; no = firms[f + 2]; } if (f >= 0) q.op = [firms[f + 1], firms[f + 2]]; out.push(q); const b = l[j + 1]; if (!b) continue; const m = between(q, b, firm, figures(no), day, has); if (!m) continue;
        for (const k of m) { if (k.p === q.p) { if (k.t > q.dep) q.dep = k.t; continue; } if (k.p === b.p) { if (k.t < b.arr) b.arr = k.t; continue; } const o = out.at(-1); if (o.p === k.p) { o.dep = k.t; continue; } out.push({ c: k.c, p: k.p, arr: k.t, dep: k.t }); has.add(k.p); more++; } tally.filled++; }
      lanes[i] = out; }
    tally.filled_stops += more; const now = new Map(lanes.flat().map((q, i) => [q, i]));
    raw.forEach((l, i) => { const o = lanes[i]; l[1] = from[i][0] ? now.get(from[i][0]) : l[1]; l[2] = from[i][1] ? now.get(from[i][1]) : l[2]; l[3] = steps(o.map(q => q.c)); l[4] = steps(o.map(q => q.arr)); l[5] = o.map(q => q.dep - q.arr); l[6] = raw[i][0] & 4 ? l[6] : o.flatMap((q, j) => q.op ? [j, ...q.op] : []); });
  }
  return tally;
}

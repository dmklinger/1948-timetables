// The list of all trains and buses: docs/data/runs.json. Run after build_site.py:  node tools/join_runs.mjs
// A service is one train or bus in one direction. It has runs, each from where some of its cars start to where they end, the main run first, and the printed tables it was read
// from. The site searches and shows services; the tables are only its sources. Every printed table belongs to exactly one service.
globalThis.SHOWCUT = !!process.env.SHOWCUT; import fs from 'fs'; import { Joiner } from './joining.mjs'; import { returns, within } from './returns.mjs'; import { sectionsOf } from './sections.mjs';
import { Timetables } from '../docs/timetables.js'; import { Network, BUS } from '../docs/network.js';
import { Mirrors, TERMINALS } from './mirrors.mjs';
import { Assembly } from './assemble.mjs'; import { sound_ } from './variants.mjs';
const data = new URL(`../${process.env.DATA || 'docs/data'}/`, import.meta.url), read = f => JSON.parse(fs.readFileSync(new URL(f, data), 'utf8')), n = new Joiner(read('places.json'), read('network.json')), DAY = 1440, t_ = Date.now();
const out = { no: [], tb: [], dy: [], nt: [], cf: [], c: [], d: [], of: [], s: [] }, figures = x => n.figures(x), count = (l, f) => { const m = new Map(); for (const x of l) { const k = f(x); if (k !== null) m.set(k, (m.get(k) || 0) + 1); } return [...m].sort((a, b) => b[1] - a[1])[0]?.[0]; };
const mod = t => ((t % DAY) + DAY) % DAY, key = (p, t) => p * DAY + mod(t), lines = x => Array.from({ length: n.start[x + 1] - n.start[x] }, (_, i) => n.start[x] + i), placed = x => lines(x).filter(c => n.P[c] >= 0), mask = x => n.dayList[n.days[x]][1];
const marks = new Map(), at_ = x => { if (!marks.has(x)) marks.set(x, new Set(placed(x).map(c => key(n.P[c], n.T[c])))); return marks.get(x); }, loose = (x, y) => x !== y && n.operator(x) !== n.operator(y) && ![...at_(x)].some(k => at_(y).has(k));
const sound = sound_(n), tally = { named: 0, branches: 0, single: 0, again: 0, unsound: 0 }, owner = new Int32Array(n.printed).fill(-1);

/**
 * A slow local that comes in hours before a fast train leaves is printed in one column with it: Elroy 5:15, Madison 7:35, Evansville 11:10, Chicago 2:00 PM. The fast train is one of its own: a table begins with it at
 * that town and minute (Madison 10:45), and none ends there when the local comes in. Cuts such a column in two. The wait may be hidden in the hop to the next town.
 */
const begin = new Map(), finish = new Map(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && n.conf[x] < 2) { const l = placed(x); if (l.length < 2) continue; for (const [m, c] of [[begin, l[0]], [finish, l.at(-1)]]) { const k = key(n.P[c], n.T[c]); (m.get(k) || m.set(k, []).get(k)).push(x); } }
const notes_ = [], waited = [], slow = l => { let m = 0; l.forEach((k, i) => { if (i) m += n.miles(n.P[l[i - 1].c], n.P[k.c]); }); return m < 200 && m / Math.max(1, new Set(l.map(k => n.P[k.c])).size - 1) <= 12; };
function stands(calls) {
  const l = calls.filter(k => n.P[k.c] >= 0 && n.places[n.P[k.c]].lat !== undefined); if (!l.length || !n.isTrain(l[0].x)) return [calls]; const about = (m, p, t) => [-3, -2, -1, 0, 1, 2, 3].flatMap(d => m.get(key(p, t + d)) || []), nos = l => new Set(l.flatMap(k => figures(k.x).length === 1 ? figures(k.x) : []));
  for (let i = 2; i < l.length - 1; i++) {
    const a = l[i - 1], b = l[i], p = n.P[a.c], q = n.P[b.c]; let go = null;
    if (p === q) { if (b.t - a.t >= 90) go = { t: b.t, from: about(begin, p, b.t) }; }
    else if (n.minutes(p, a.t, q, b.t) >= 90 + n.miles(p, q) / 25 * 60) {      // who else is at the next town at that minute, and began here since?
      for (let t = b.t; t > a.t + 60 && !go; t--) { const from = about(begin, p, t).filter(y => y !== a.x && placed(y).some(c => n.P[c] === q && Math.abs((n.T[c] - n.T[n.start[y]]) - (b.t - t)) <= 4)); if (from.length) go = { t, from }; } }
    if (!go || !go.from.length || go.from.includes(a.x)) continue; const L = nos(l.slice(Math.max(0, i - 8), i)), wait = go.t - a.t, one = go.from.some(y => figures(y).some(v => L.has(v))), ends = about(finish, p, a.t).some(y => y !== a.x); if (one && (ends || wait < 120) || !one && !L.size && ends && wait < 120) continue;
    // a part that another table of the same number brings in, or takes on, is no local: 514 comes from Rapid City, though the column begins at Tracy
    const far = (m, k, sign) => { const mine = new Set(figures(k.x)); for (let d = 0; d <= 40; d++) for (const y of m.get(key(n.P[k.c], k.t - sign * d)) || []) if (y !== k.x && figures(y).some(v => mine.has(v))) return true; return false; };
    if ((!slow(l.slice(0, i)) || far(finish, l[0], 1)) && (!slow(p === q ? l.slice(i) : [a, ...l.slice(i)]) || far(begin, l.at(-1), -1))) continue;      // through cars of two fast trains do wait
    const z = calls.indexOf(p === q ? b : a) + (p === q ? 0 : 1), left = calls.slice(0, z), right = calls.slice(z); if (new Set(left.map(k => n.P[k.c])).size < 2 || new Set(right.map(k => n.P[k.c])).size < 2) continue;
    if (p !== q) { const c = n.start[go.from[0]]; right.unshift({ c, t: go.t, x: go.from[0] }); } tally.waited = (tally.waited || 0) + 1; waited.push(`${n.stopName(calls[0].c)} > ${n.stopName(calls.at(-1).c)}, page ${n.source(a.x).page}: two trains, ${Math.floor(wait / 60)}:${String(wait % 60).padStart(2, '0')} apart at ${n.places[p].label}, where ${n.no[go.from[0]] || 'the second'} begins`); return [left, ...stands(right)];
  }
  return [calls];
}
/**
 * Two terminals printed one below the other, the second at an earlier minute, or so soon after that no train that calls between the two does it: New Haven 4:40, Springfield 8:42, Boston 8:10. The train parts, and some of its
 * cars go to the one and some to the other. Only at the end of the column, or at its beginning, and where both are cities; elsewhere it is a misread time.
 */
const through = new Map(), rides = (p, q) => {      // the printed trains from p to q: [minutes, the towns between]
  const k = p + ',' + q; if (!through.has(k)) { const out = []; for (let i = n.at[p]; i < n.at[p + 1]; i++) { const c = n.calls[i], x = n.tripOf[c]; if (!n.isTrain(x) || n.conf[x] === 2) continue; const on = new Set(); for (let e = c + 1; e < n.start[x + 1]; e++) { if (n.P[e] === q) { out.push([n.minutes(p, n.T[c], q, n.T[e]), on]); break; } if (n.P[e] >= 0 && n.P[e] !== p) on.add(n.P[e]); } } through.set(k, out); } return through.get(k);
};
/** How long the quick ones take that call between two towns, and do two or more trains go from the one to the other without a call at a third? */
const fastest = (p, q) => { const l = rides(p, q).filter(([m, on]) => m > 0 && on.size).map(([m]) => m).sort((a, b) => a - b); return l.length < 3 ? 0 : l[Math.floor(l.length / 10)]; }, past = (p, q, x) => rides(p, q).filter(([, on]) => !on.has(x)).length > 1;
/** Trains without a stop between the two take about that long, and it is a speed a train can go: New York 4:00, New Haven 5:30. */
const express = (p, q, m) => m >= .75 * n.miles(p, q) && rides(p, q).filter(([v, on]) => !on.size && v <= 1.1 * m + 3).length > 2;
function fork(calls) {
  const l = calls.filter(k => n.P[k.c] >= 0 && n.places[n.P[k.c]].lat !== undefined), city = p => (n.places[p].pop || 0) >= 20; if (l.length < 4 || !n.isTrain(l[0].x)) return [calls]; let i = l.length - 1; while (i > 0 && n.P[l[i - 1].c] === n.P[l.at(-1).c]) i--;
  const before = (a, b) => { const [p, q] = [n.P[a.c], n.P[b.c]], m = n.minutes(p, a.t, q, b.t); return p !== q && city(p) && city(q) && n.miles(p, q) > 20 && (m < -5 || m < .9 * (fastest(p, q) || n.miles(p, q) * .75) && !express(p, q, m)); }, too = (a, b) => { const [p, q] = [n.P[a.c], n.P[b.c]], m = n.minutes(p, a.t, q, b.t), d = n.miles(p, q); return m < .67 * d || d > 60 && m > 1.05 * d && m < .7 * fastest(p, q); }, off = (a, m, b) => n.miles(a, m) + n.miles(m, b) > 1.2 * n.miles(a, b) + 5;
  // two that begin the column: Boston 9:05, Springfield 10:08, Hartford
  let j = 0; while (j < l.length - 1 && n.P[l[j + 1].c] === n.P[l[0].c]) j++; const h = j + 1, on = l.slice(h).find(k => n.P[k.c] !== n.P[l[h].c]); if (h < l.length - 3 && before(l[j], l[h]) && (too(l[j], l[h]) || off(n.P[l[0].c], n.P[l[h].c], n.P[on?.c ?? l[h].c]))) {      // Louisville, Elizabethtown, Bowling Green are on one line, whatever the hurry; but Boston 7:00, Hartford 8:52, New Haven 10:00 are not, by the time the others take
    let k = h + 1; const [a, q] = [n.P[l[0].c], n.P[l[h].c]]; while (k < l.length && (n.P[l[k].c] === q || !past(a, n.P[l[k].c], q))) k++; if (k < l.length - 1 && k - h <= 9) { tally.forked = (tally.forked || 0) + 1; return [...fork(calls.slice(calls.indexOf(l[h]))), [...calls.slice(0, calls.indexOf(l[j]) + 1), ...calls.slice(calls.indexOf(l[k]))]]; }
  }
  // or not at the very end: Springfield 7:15, Providence 7:56, Boston 8:55. Then the first town must lie off the way to the second
  const last = i; let inner = false; for (let z = i; z > 2 && l.length - z <= 7 && new Set(l.slice(z).map(k => n.P[k.c])).size < 5; z--) if (n.P[l[z - 1].c] !== n.P[l[z].c] && before(l[z - 1], l[z])) { i = z; inner = z < last; break; }
  if (i < 3 || !before(l[i - 1], l[i])) return [calls]; const p = n.P[l[i].c], prior = l.slice(0, i).findLast(k => n.P[k.c] !== n.P[l[i - 1].c]); if (!inner && !too(l[i - 1], l[i]) && !(prior && off(n.P[prior.c], n.P[l[i - 1].c], p))) return [calls];
  let k = i - 1; const q = n.P[l[k].c]; while (k >= 0 && (n.P[l[k].c] === q || n.minutes(n.P[l[k].c], l[k].t, p, l[i].t) < 0 || quick(n.P[l[k].c], l[k].t, p, l[i].t) || (inner ? !off(n.P[l[k].c], q, p) : !past(n.P[l[k].c], p, q)))) k--; if (k < 1 || i - k > 9) return [calls];
  tally.forked = (tally.forked || 0) + 1; return [calls.slice(0, calls.indexOf(l[i])), [...calls.slice(0, calls.indexOf(l[k]) + 1), ...calls.slice(calls.indexOf(l[i]))]];
}
/**
 * A run that no train can do as it stands is not thrown away for it. A day too many between two of its towns is taken out, and a stop that the clock reaches an hour before the one above it. One train by one number may go a long way round, as the
 * Mexico North-Western does from Ciudad Juarez to Chihuahua, or be slow, as the one across Newfoundland. Else it is taken apart: where the number changes, where it stands for hours, or where it is in a town for the second time. -> [runs, the main one first]
 */
function mended(l) {
  if (sound(l)) return [l]; if (!n.isTrain(l[0].x)) return []; const known = k => n.P[k.c] >= 0, far = (a, b) => n.miles(n.P[a.c], n.P[b.c]) || 0;
  let off = 0, last = null; l = l.map(k => { if (!known(k)) return { ...k, t: k.t - off }; if (last) { const g = k.t - off - last.t; if (g >= DAY && g - DAY >= .67 * far(last, k)) off += DAY; } return last = { ...k, t: k.t - off }; }); if (sound(l)) { tally.day_less = (tally.day_less || 0) + 1; return [l]; }
  const v = l.filter(known); if (v.length < 2) return [];
  if (v.some((k, i) => i && k.t < v[i - 1].t - 62)) {      // the longest part whose clock runs on
    const best = v.map(() => 1), from = v.map(() => -1); v.forEach((k, i) => { for (let j = 0; j < i; j++) if (k.t >= v[j].t - 62 && best[j] + 1 > best[i]) { best[i] = best[j] + 1; from[i] = j; } }); const on = new Set(); for (let i = best.indexOf(Math.max(...best)); i >= 0; i = from[i]) on.add(v[i]);
    if (on.size >= .75 * v.length) { const m = l.filter(k => !known(k) || on.has(k)); tally.back_out = (tally.back_out || 0) + 1; return mended(m); }
  }
  const nos = k => figures(k.x), groups = []; for (const k of l) { const f = nos(k), i = groups.findLastIndex(g => !f.length || !g.nos.size || f.some(w => g.nos.has(w))); if (i < 0) { groups.push({ l: [k], nos: new Set(f) }); continue; } const g = groups[i]; for (const o of groups.splice(i + 1)) { g.l.push(...o.l); for (const w of o.nos) g.nos.add(w); } g.l.push(k); for (const w of f) g.nos.add(w); }
  if (groups.length === 1) { let way = 0; v.forEach((k, i) => { if (i) way += far(v[i - 1], k); }); const line = far(v[0], v.at(-1)), hours = (v.at(-1).t - v[0].t) / 60; if (line && way <= 3.2 * line + 60 && way / hours >= 5 && way / hours <= 55 && sound(l, true)) { tally.round_about = (tally.round_about || 0) + 1; return [l]; } }
  const cut = at => at.map((i, j) => l.slice(i, at[j + 1])).filter(q => new Set(q.filter(known).map(k => n.P[k.c])).size > 1); let q = groups.length > 1 ? groups.map(g => g.l).filter(q => new Set(q.filter(known).map(k => n.P[k.c])).size > 1) : [];
  if (!q.length || groups.length === 1) {
    const e = new Map(); let z = -1; for (let i = 1; i < v.length && z < 0; i++) { const o = v[i - 1], k = v[i], p = n.P[o.c]; if (p !== n.P[k.c] && k.x !== o.x && n.minutes(p, o.t, n.P[k.c], k.t) > 180 + 60 * far(o, k) / 14) z = i; e.set(p, i - 1); const was = e.get(n.P[k.c]); if (z < 0 && was !== undefined && v.slice(was, i).some(o => far(o, k) > 25)) z = v.indexOf(v.slice(was, i).reduce((a, b) => far(b, k) > far(a, k) ? b : a)) + 1; }
    if (z < 1) return []; const i = l.indexOf(v[z]); q = cut([0, i]); if (q.length && q[0].length === l.length) return [];
  }
  tally.apart = (tally.apart || 0) + 1; return q.flatMap(mended).sort((a, b) => b.length - a.length);
}
/** The columns of a run whose days have none in common are those of two trains, that of the week and that of the Sunday. -> [runs, the one with the most stops first] */
function byDays(l) {
  if (!n.isTrain(l[0].x)) return [l]; const xs = [...new Set(l.map(k => k.x))], given = xs.filter(x => n.dayName(x) !== 'Not given'); if (!given.length || common(given)) return [l]; const size = x => l.filter(k => k.x === x).length, sets = [];
  for (const x of given.sort((a, b) => size(b) - size(a))) (sets.find(g => common([...g, x])) || sets[sets.push([]) - 1]).push(x); tally.by_days = (tally.by_days || 0) + 1;
  return sets.map(g => l.filter(k => g.includes(k.x) || !given.includes(k.x))).filter(q => new Set(q.filter(k => n.P[k.c] >= 0).map(k => n.P[k.c])).size > 1 && q.some(k => given.includes(k.x))).sort((a, b) => b.length - a.length);
}
/** Two runs of a named train between the same towns at the same time are one: what the second has on the way and the first has not is put into the first. */
function thick(given) {
  const known = k => n.P[k.c] >= 0, far = (p, q) => n.miles(p, q) || 0, ends = l => { const v = l.filter(known); return [v[0], v.at(-1)]; }, near = (t, u) => Math.abs(mod(t - u + DAY / 2) - DAY / 2) <= 20, out = [];
  for (const r of given) {
    const [a, b] = ends(r.calls), o = a && n.isTrain(a.x) && out.find(o => { const [c, d] = ends(o.calls); return c && n.P[c.c] === n.P[a.c] && n.P[d.c] === n.P[b.c] && near(c.t, a.t) && near(d.t, b.t) && !besides(times(r.calls), times(o.calls)); }); if (!o) { out.push({ ...r, calls: r.calls.slice() }); continue; }
    const L = o.calls, d = Math.round((ends(L)[0].t - a.t) / DAY) * DAY, on = new Set(L.filter(known).map(k => n.P[k.c])); let more = 0, left = 0; for (const k of r.calls) {
      if (!known(k) || on.has(n.P[k.c])) continue; const t = k.t + d, i = L.findIndex(o => known(o) && o.t > t); if (i < 1) { left++; continue; } const [p, q, m] = [n.P[L.slice(0, i).findLast(known).c], n.P[L[i].c], n.P[k.c]], u = L.slice(0, i).findLast(known).t, w = L[i].t;
      if (far(p, m) + far(m, q) > 1.25 * far(p, q) + 12 || far(p, m) > 85 * (t - u + 3) / 60 || far(m, q) > 85 * (w - t + 3) / 60) { left++; continue; } L.splice(i, 0, { ...k, t }); more++;
    }
    if (more) tally.thicker = (tally.thicker || 0) + 1; if (left > 1) out.push({ ...r, calls: r.calls.slice(), sure: true });
  }
  return out;
}
// every run so far: place and minute -> runs there then
const made = [], here = new Map();
const times = calls => { const m = new Map(); for (const k of calls) if (n.P[k.c] >= 0) (m.get(n.P[k.c]) || m.set(n.P[k.c], []).get(n.P[k.c])).push(mod(k.t)); return m; }, has = (r, p, t) => (r.times.get(p) || []).some(v => Math.abs((v - mod(t) + DAY * 1.5) % DAY - DAY / 2) <= 5);      // mod: a stop on the third day is the same stop
/** New Haven 4:40 and 6:55, New London 5:53: the second time is that of cars or passengers who wait there for another train, printed in a table of their own. A train does not leave a town after it has come to the next one.
    a: when it comes, d: when it leaves, b: when it is at the next town. Where the clocks change, the later time may be by the other clock (Detroit 7:30 and 8:40, Ypsilanti 8:34) */
const waits = (p, a, d, q, b) => { if (d <= a || p < 0 || q < 0 || p === q) return false; const m = n.miles(p, q); if (m === null || m === undefined) return false; const go = t => n.minutes(p, t, q, b), pace = g => 60 * m <= 85 * (g + 3), [s, z] = [n.places[p].state, n.places[q].state];
  if (d - a >= 15 && 60 * m > 100 * (Math.max(go(d), b - d) + 1) && b >= d && pace(go(a))) return true;      // Lynchburg 11:40 and Farmville 12:43: at 12:35 the train to Durham leaves there
  return b < d - 1 && go(d) < -1 && go(a) >= 0 && pace(go(a)) && !((s !== z || s === 'MI') && b + 60 > d && pace(b + 60 - d) && 60 * m >= 10 * (b + 60 - d)); };
/** Do two runs with the same ends go two ways? Each has a town well beside the line of the other: the Texas Special by Dallas, and by Denton and Fort Worth. A table with fewer stops on the same line is no way of its own. */
function besides(u, w) {
  const path = m => [...m.keys()].filter(p => n.places[p].lat !== undefined), own = (a, b) => { const l = path(b); return path(a).some(p => !b.has(p) && l.length > 1 && l.every((q, i) => !i || n.miles(l[i - 1], p) + n.miles(p, q) - n.miles(l[i - 1], q) > 15)); };
  return own(u, w) && own(w, u);
}
/**
 * Where a train goes on in another column, that one has when it leaves the town, or when the cars from elsewhere come in, and the first has when the train itself does: Pittsburgh 3:10 and 5:00, not only 5:00. The arrival is that of the
 * column with the stop before, and the time it leaves that of the column with the stop after.
 */
function changes(calls) {
  const l = calls.slice(), other = (k, d) => { const p = n.P[k.c]; let c = k.c + d; while (c >= n.start[k.x] && c < n.start[k.x + 1] && n.P[c] === p) c += d; return c >= n.start[k.x] && c < n.start[k.x + 1] ? c : -1; }, put = (i, gone, k) => { l.splice(i, gone, k); tally.times_at_a_change = (tally.times_at_a_change || 0) + 1; };
  for (let i = 1; i < l.length; i++) {
    const a = l[i - 1], b = l[i], [p, q] = [n.P[a.c], n.P[b.c]]; if (p < 0 || q < 0 || p === q || a.x === b.x || a.x >= n.printed || b.x >= n.printed) continue; const c = other(a, 1), d = other(b, -1);
    if (d >= 0 && n.P[d] === p) { const t = b.t - mod(n.T[b.c] - n.T[d]), two = l[i - 2] && n.P[l[i - 2].c] === p, from = two ? l[i - 2].t : a.t; if (t !== a.t && t >= from && t < b.t && t - from <= 240) { put(two ? i - 1 : i, two ? 1 : 0, { ...b, c: d, t }); if (!two) i++; } }
    if (c >= 0 && n.P[c] === q) { const t = a.t + mod(n.T[c] - n.T[a.c]), two = l[i + 1] && n.P[l[i + 1].c] === q, till = two ? l[i + 1].t : b.t; if (t !== b.t && t > a.t && t <= till && till - t <= 240) put(i, two ? 1 : 0, { ...a, c, t }); }
  }
  return l;
}
function make(calls, trips, title, meet, mates = [], sure = false) {
  // where two tables meet in a town, the arrival comes first: the Inter-City Limited is in Toronto from 7:15 to 8:20 (up to an hour back is a change of clock)
  calls = [...calls]; for (let i = 1; i < calls.length; i++) { const [a, b] = [calls[i - 1], calls[i]]; if (n.P[a.c] >= 0 && n.P[a.c] === n.P[b.c] && a.t - b.t > 62 && a.t - b.t < 240) { [calls[i - 1], calls[i]] = [b, a]; tally.arrival_first = (tally.arrival_first || 0) + 1; } }
  make.twin = null; const straight = n.unloop(changes(calls)); if (straight.gone.length) { calls = straight.l; tally.came_back = (tally.came_back || 0) + 1; } if (calls.length < 2) return null;
  calls = calls.filter((k, i) => { const a = calls[i - 1], b = calls.slice(i + 1, i + 6).find(o => n.P[o.c] >= 0 && n.P[o.c] !== n.P[k.c]); if (!a || !b || n.P[a.c] !== n.P[k.c] || !waits(n.P[k.c], a.t, k.t, n.P[b.c], b.t)) return true; tally.waited = (tally.waited || 0) + 1; return false; });
  // a line that is the same in a column for more days is taken from that: the cars of No. 560, on Sundays from York, are in No. 2 from Lancaster on, and that is daily
  const mask = x => n.dayList[n.days[x]][1], size = m => m.toString(2).replaceAll('0', '').length, of_ = [...new Set(calls.map(k => k.x))].filter(x => x < n.printed); if (of_.length > 1 && new Set(of_.map(mask)).size > 1) { const firms = Map.groupBy(calls.filter(k => k.x < n.printed), k => n.operator(k.x)), most = [...firms].sort((a, b) => b[1].length - a[1].length)[0]; const main = most[1].length > .6 * calls.length ? most[0] : null; calls = calls.map(k => {
    if (k.x >= n.printed || n.P[k.c] < 0) return k; for (const y of of_) if (size(mask(y)) > size(mask(k.x)) && (n.operator(y) === n.operator(k.x) || n.operator(y) === main)) for (let c = n.start[y]; c < n.start[y + 1]; c++) if (n.P[c] === n.P[k.c] && mod(n.T[c] - k.t) === 0) { tally.more_days = (tally.more_days || 0) + 1; return { ...k, x: y, c }; } return k; }); }      // or of the railroad whose train it is: the F. F. V. is daily, though the Baltimore & Ohio has its cars for Hinton except on Sundays
  const v = calls.filter(k => n.P[k.c] >= 0); if (new Set(v.map(k => n.P[k.c])).size < 2) { tally.one_town = (tally.one_town || 0) + 1; return null; } if (v.length < 4 && v.some((k, i) => { if (!i) return false; const a = v[i - 1], g = n.minutes(n.P[a.c], a.t, n.P[k.c], k.t); return (g < 0 || g > 720) && n.miles(n.P[a.c], n.P[k.c]) < 200; })) return null;      // Hammond 2:00, Chicago 2:32 the other way round, a day less half an hour: nobody rides that
  const used = [...new Set(calls.map(k => k.x))], a = n.P[v[0].c], b = n.P[v.at(-1).c], close = (u, w) => Math.abs((u - w + DAY * 1.5) % DAY - DAY / 2) <= 20, given = used.filter(x => n.dayName(x) !== 'Not given'), days = common(given); if (!days) return null;
  const r = { a, b, t0: mod(v[0].t), t1: mod(v.at(-1).t), days, times: times(calls), meet: meet ? [meet.place, +!!meet.end] : 0, train: n.isTrain(used[0]), nos: new Set(used.flatMap(x => figures(x))) };
  // there already: within a train that has a name a run between the same towns at about the same time. Else only one that has all these stops at the same minutes, and no other number if it is a train: a local that leaves a quarter of an hour before the express is no copy of it
  const all = o => v.every(k => has(o, n.P[k.c], k.t)) && !(r.train && r.nos.size && o.nos.size && ![...r.nos].some(f => o.nos.has(f)));
  const twins = sure ? [] : (title ? mates : here.get(a) || []).filter(o => o.a === a && o.b === b && o.train === r.train && o.days & days && close(o.t0, r.t0) && close(o.t1, r.t1) && (title ? v.filter(k => has(o, n.P[k.c], k.t)).length > 1 && !(r.train && besides(r.times, o.times)) : all(o))); if (twins.length) { make.twin = twins.length > 1 && twins.find(o => in_use(o)) || twins[0]; return null; }
  if (used.length === 1 && calls.every(k => k.x === used[0]) && calls.length === n.start[used[0] + 1] - n.start[used[0]]) r.id = used[0];
  else {
    let last = 0; const c = [], d = [], base = Math.floor(calls[0].t / DAY), lead = count(calls.map(k => k.x), x => x); for (const k of calls) { c.push(k.c - last); last = k.c; d.push(Math.round((k.t - n.T[k.c]) / DAY) - base); }
    r.id = n.printed + out.c.length; out.c.push(c); out.d.push(d); out.no.push(count(calls, k => assembly.numberAt(k.x, k.c) || null) ?? count(calls.map(k => k.x), x => figures(x).length === 1 ? n.no[x] : null) ?? n.no[lead]); out.tb.push(n.tableOf[lead]); out.cf.push(Math.min(...used.map(x => n.conf[x]))); out.nt.push(title ? n.titles.indexOf(title) : 0);
    const label = given.length ? given.map(x => n.days[x]).find(v => n.dayList[v][1] === days) ?? n.dayList.findIndex(v => v[1] === days) : n.days[lead]; out.dy.push(label < 0 ? n.days[given[0]] : label); out.of.push([...new Set([...used, ...trips])]);
  }
  (here.get(a) || here.set(a, []).get(a)).push(r); for (const p of r.times.keys()) for (const t of new Set(r.times.get(p))) { const k = key(p, t); (at.get(k) || at.set(k, []).get(k)).push(r); } made.push(r); return r;
}
const at = new Map(), in_use = r => out.s.some(s => s[2].includes(r.id));
/** What is taken out of a train is a train of its own, unless a run that a service still has is the same. What an earlier pass made and gave up again counts no more: so the bus from Boston to Buffalo lost its way to Albany. */
function piece(l, tables = []) {
  const known = l => l.filter(k => n.P[k.c] >= 0), like = (a, b) => a && b && n.P[a.c] === n.P[b.c] && Math.abs(mod(a.t - b.t + DAY / 2) - DAY / 2) <= 5, column = y => Array.from({ length: n.start[y + 1] - n.start[y] }, (_, i) => ({ c: n.start[y] + i, t: n.T[n.start[y] + i], x: y })), at = known(l);
  const own = tables.map(column).filter(q => { const k = known(q); return k.length > at.length && like(k[0], at[0]) && like(k.at(-1), at.at(-1)); }).sort((a, b) => b.length - a.length)[0]; if (own) { l = own; tally.as_printed = (tally.as_printed || 0) + 1; }      // No. 458 as its own column has it, with all its stops
  if (new Set(l.map(k => n.P[k.c])).size < 2) return null; let r = make(l, [], '', null); if (!r && make.twin && !in_use(make.twin)) { r = make.twin; tally.taken_up_again = (tally.taken_up_again || 0) + 1; }
  if (r && r.id >= n.printed && tables.length) out.no[r.id - n.printed] = count(tables, y => n.figures(y).length === 1 ? n.no[y] : null) ?? out.no[r.id - n.printed];
  if (r) out.s.push([0, '', [r.id], tables, -1, [0], []]); return r;
}
/** The days a train runs that these tables print: those they have in common. When one number has a column for weekdays and one for Sundays, it runs on all of these days. */
function common(xs) {
  const days = xs.reduce((m, x) => m & mask(x), 127); if (days || !n.isTrain(xs[0])) return days; const by = new Map(); for (const x of xs) for (const f of figures(x)) (by.get(f) || by.set(f, []).get(f)).push(mask(x));
  return [...by.values()].reduce((m, l) => m & (l.reduce((a, b) => a & b, 127) || l.reduce((a, b) => a | b, 0)), by.size ? 127 : 0);
}
/** Too far for the time between them, when no table prints the one after the other: Boston 9:05, Springfield 10:08. */
const quick = (p, t, q, u) => { const m = n.miles(p, q); return m > 50 && m > 1.03 * n.minutes(p, t, q, u) + 8; };
/** What the guide prints above and below a bus in its column, and what is another bus: links as Joiner.beyond() leaves them, the longest of each way. The days count as in the runs of f. */
function connections(tables, f) {
  const best = new Map(); for (const y of tables) for (const { x, to, days } of n.hung.get(y) || []) {
    const day = f ? f.sections.flatMap(s => s.calls).filter(k => k.c >= n.start[y] && k.c < n.start[y + 1]).map(k => k.t - n.T[k.c])[0] : 0; if (day === undefined) continue;
    const l = placed(x).filter(c => n.places[n.P[c]].lat !== undefined), where = n.P[l[to ? 0 : l.length - 1]], calls = l.filter(c => n.P[c] !== where).map(c => ({ c, t: n.T[c] + days * DAY + day })); if (!calls.length) continue;
    const k = calls.at(to ? -1 : 0), one = { kind: to ? 'to' : 'from', place: n.P[k.c], where, t: k.t, no: '', cars: false, calls }, had = best.get(to); if (!had || had.calls.length < calls.length) best.set(to, one);
  } return [...best.values()];
}
/** One service for each train or bus: assemble.mjs has its runs, the main one first. A run that no vehicle can do is left out, and what waited in the column for a faster train is a service of its own. */
const assembly = new Assembly(n, JSON.parse(fs.readFileSync(new URL('../work/trains.json', import.meta.url), 'utf8'))); out.g = assembly.legNumbers(); n.legs = new Map(out.g);
for (const { title, train, runs: given, links, tables } of assembly.services()) {
  if (tables.every(x => n.apart_.has(x)) && !given.length) continue; const id = out.s.length, runs = [], later = []; let twin = null;
  for (const { calls, meet, sure } of title ? thick(given) : given) for (const [i, part] of stands(calls).entries()) for (const f of fork(part)) {
    const good = mended(f); if (!good.length) { tally.unsound++; if (runs.length || given.length > 1 || i) continue; good.push(f); } const said = l => title ? l.filter(k => n.title(k.x) === title).length : 0; if (good.length > 1) good.sort((a, b) => said(b) - said(a) || b.length - a.length);
    // what a run was taken apart into is the train itself, or its branch, only where it is the main part; the others are trains of their own
    for (const [j, l] of good.flatMap(byDays).entries()) { const at = meet && l.some(k => n.P[k.c] === meet.place), own = i || j && !at; const r = make(l, [], own ? '' : title, at ? meet : null, own ? [] : runs, sure && !own && !j); if (!r) { if (!j) twin ??= make.twin; continue; } if (own) later.push(r); else { r.s = id; runs.push(r); } }
  }
  // the first miles of a line that is there whole are no second one: Fort Myers to Lake Alfred beside Fort Myers to New York
  for (const a of runs.length > 1 ? [...runs] : []) if (runs.some(b => b !== a && b.times.size > a.times.size && !(a.days & ~b.days) && [...a.times].every(([p, l]) => l.every(t => has(b, p, t))))) { runs.splice(runs.indexOf(a), 1); tally.within = (tally.within || 0) + 1; } if (runs.length) runs[0].meet = 0;
  const mine = tables.filter(x => !n.apart_.has(x)); for (const x of mine) owner[x] = id;
  if (!runs.length && twin && !later.length) { out.s[twin.s][3].push(...mine); for (const x of mine) owner[x] = twin.s; tally.again++; continue; }
  if (!runs.length && !mine.length) continue; if (!runs.length) runs.push({ id: mine[0], meet: 0 }); const first = given[0]?.calls || [], day = Math.floor((first[0]?.t || 0) / DAY) * DAY, all = [...links, ...(train ? [] : connections(mine, first.length ? { sections: [{ calls: first }] } : null))];
  out.s.push([title ? n.titles.indexOf(title) : 0, '', runs.map(r => r.id), mine, -1, runs.map(r => r.meet), all.map(l => [l.kind, l.place, l.where, l.t - day, l.no, +!!l.cars, l.calls.map(k => k.c), l.calls.map(k => k.t - day)])]); tally[title ? 'named' : runs.length > 1 ? 'branches' : 'single']++;
  for (const r of later) { r.s = out.s.length; out.s.push([0, '', [r.id], [], -1, [0], []]); }
}
// What goes one way comes back: every train and bus has a return, and the two have the same main line and the same branches (returns.mjs, mirrors.mjs). What a train turns out not to have is a service of its
// own, which has a return of its own; so this is done again until nothing moves.
const byLabel = new Map(n.places.map(p => [p.label, p.id])), trains_ = assembly.trains(), load = last => Object.assign(new Joiner(read('places.json'), read('network.json'), out), { trainAt: trains_ }).after(last), notes = new Set([...waited, ...notes_]), unnamed = out.nn = []; let whole = load(), pairs = null, drawn = null;
for (const v of whole.services) if (v.title) out.s[v.id][1] = v.way = whole.wayOf(v);
/** The New York part of the Advance Knickerbocker, when the way back has only the one from Boston: a run as long as the train itself, of its number, from or to a town no other of the name has, and most of its tables say the name. Not the cars that go along for a while. */
const kept_ = new Set();
function bears(v, x, again = false) {
  if (!v.title || !whole.isTrain(x)) return false; const parts = x < n.printed ? [x] : out.of[x - n.printed], ends = r => [whole.P[whole.start[r]], whole.P[whole.start[r + 1] - 1]], far = r => whole.miles(...ends(r)) || 0, main = new Set(whole.P.subarray(whole.start[v.runs[0]], whole.start[v.runs[0] + 1])), nos = new Set(whole.figures(v.runs[0])), on = new Set(whole.services.filter(o => o.title === v.title && o.way === v.way).flatMap(o => o.runs.filter(y => y !== x)).flatMap(y => [...whole.P.subarray(whole.start[y], whole.start[y + 1])]));
  let way = 0, alone = 0; for (let c = whole.start[x] + 1; c < whole.start[x + 1]; c++) { const [a, b] = [whole.P[c - 1], whole.P[c]], d = whole.miles(a, b) || 0; way += d; if (!main.has(a) || !main.has(b)) alone += d; } if (alone < .25 * way) return false; const k = `${v.title} ${v.way} ${ends(x)}`; if (kept_.has(k) && !again) return false;
  return 2 * parts.filter(y => n.title(y) === v.title).length > parts.length && whole.figures(x).some(f => nos.has(f)) && far(x) >= .7 * far(v.runs[0]) && [whole.start[x], whole.start[x + 1] - 1].some(c => whole.P[c] >= 0 && !on.has(whole.P[c])) &&
    ends(x).every((p, i) => p === ends(v.runs[0])[i] || !main.has(p) || (whole.places[p]?.pop || 0) >= 50) && !!kept_.add(k);      // cars that leave the train at Hinton, W. Va., in the middle of its way, are no F. F. V.
}
/** The services whose main line is in town p at minute t, or within five of it. */
const lines_ = new WeakMap();
function riding(p, t) {
  if (!lines_.has(whole)) { const m = new Map(); for (const v of whole.services) { const x = v.runs[0]; for (let c = whole.start[x]; c < whole.start[x + 1]; c++) if (whole.P[c] >= 0) (m.get(whole.P[c]) || m.set(whole.P[c], []).get(whole.P[c])).push([mod(whole.T[c]), v.id]); } lines_.set(whole, m); }
  return new Set((lines_.get(whole).get(p) || []).filter(([u]) => Math.min(mod(u - t), mod(t - u)) <= 5).map(([, id]) => id));
}
/** Applies what the drawings change in service k (Mirrors.changes) to the lists: out.s and the runs. */
function change(v, { apart, cut, longer }, dead) {
  const own = out.s[v.id], title = v.title, S = whole.sections(v), parts = x => x < n.printed ? [x] : out.of[x - n.printed], fresh = (calls, title) => make(calls, [], title, null, [], true);
  const at_ = x => Array.from({ length: whole.start[x + 1] - whole.start[x] }, (_, i) => whole.start[x] + i).filter(c => whole.P[c] >= 0), near_ = (y, c) => y < whole.start.length - 1 && at_(y).some(d => whole.P[d] === whole.P[c] && Math.abs((whole.T[d] - whole.T[c] + DAY * 1.5) % DAY - DAY / 2) <= 5);
  const swap = (x, y) => { const i = own[2].indexOf(x); if (i >= 0) own[2][i] = y; };
  if (longer) {      // the run that has the most of the main line, up to the towns where the rides beyond its ends begin
    const main = drawn.webs.get(v.id)?.lanes[0].nodes || [], known = k => n.P[k.c] >= 0 && n.places[n.P[k.c]].lat !== undefined, trim = l => { const i = longer.before.length ? l.findIndex(k => n.P[k.c] === main[0]?.p) : 0, j = longer.after.length ? l.findLastIndex(k => n.P[k.c] === main.at(-1)?.p) : l.length - 1; return i >= 0 && j > i ? l.slice(i, j + 1) : []; };
    const list = S.map(s => ({ run: s.run, calls: trim(s.calls) })).filter(s => s.calls.length > 1); if (!list.length && main.length > 1) list.push({ run: -1, calls: main.flatMap(q => (q.cs.length > 1 ? [[q.cs[0], q.arr], [q.cs.at(-1), q.dep]] : [[q.c, q.dep]]).map(([c, t]) => { const p = c < whole.start[whole.printed] ? c : whole.from[c - whole.start[whole.printed]]; return { c: p, t, x: n.tripOf[p] }; })) });      // no run has all of it: the drawing does
    const s = list.length ? list.reduce((a, b) => { const f = s => main.filter(q => s.calls.some(k => q.cs.includes(k.c))).length; return f(b) > f(a) ? b : a; }) : null, fresh_ = l => l.filter(k => !s.calls.some(q => n.P[q.c] === n.P[k.c] && Math.abs(q.t - k.t) <= 5)), ends = s && [fresh_(longer.before), fresh_(longer.after)], all = s && (ends[0].length || ends[1].length) ? [...ends[0], ...s.calls, ...ends[1]] : null, l = all?.filter(known) || [];      // one of its runs may go there already
    const runs = all && !l.some((k, i) => i && k.x !== l[i - 1].x && (k.t < l[i - 1].t - 62 || n.miles(n.P[l[i - 1].c], n.P[k.c]) > 30 + 80 * (k.t - l[i - 1].t + 60) / 60)), r = runs ? fresh(all, title) : null; if (process.env.WHY && !r && all) { const g = l.findIndex((k, i) => i && k.x !== l[i - 1].x && (k.t < l[i - 1].t - 62 || n.miles(n.P[l[i - 1].c], n.P[k.c]) > 30 + 80 * (k.t - l[i - 1].t + 60) / 60)); console.log('WHY', drawn.called(v.id), !s ? 'no run holds the main line' : g >= 0 ? `jump ${n.stopName(l[g - 1].c)} ${l[g - 1].t} ${n.stopName(l[g].c)} ${l[g].t}` : 'make failed', longer.before.length, longer.after.length); } if (r) { if (s.run < 0 || longer.keep) own[2].unshift(r.id); else swap(s.run, r.id); tally.longer = (tally.longer || 0) + 1;
      for (const x of longer.rides) { const o = whole.service(x); if (!o || o === v || o.runs.length > 1 || dead.has(o.id) || o.title && o.title !== title) continue; const had = whole.sections(o)[0].calls; if (had.every(k => n.P[k.c] < 0 || r.times.has(n.P[k.c]) && has(r, n.P[k.c], k.t))) { dead.add(o.id); own[3].push(...out.s[o.id][3]); tally.absorbed = (tally.absorbed || 0) + 1; } } }
  }
  const done = new Set(); for (const [x, stay, go] of cut) { if (!own[2].includes(x) && !done.has(x)) continue; if (!done.has(x)) { const r = fresh(stay, title); if (!r) continue; swap(x, r.id); done.add(x); }
    const tables = own[3].filter(y => { const l = at_(y); return l.length > 1 && l.every(c => go.some(k => n.P[k.c] === whole.P[c] && Math.abs((k.t - whole.T[c] + DAY * 1.5) % DAY - DAY / 2) <= 5)); }), more = own[3].filter(y => tables.length && !tables.includes(y) && (l => l.length > 1 && [l[0], l.at(-1)].every(c => go.some(k => n.P[k.c] === whole.P[c] && Math.abs((k.t - whole.T[c] + DAY * 1.5) % DAY - DAY / 2) <= 5)))(at_(y)));      // the columns that print nothing but this part
    if (piece(go, [...tables, ...more])) { tally.cut = (tally.cut || 0) + 1; for (const y of [...tables, ...more]) own[3].splice(own[3].indexOf(y), 1); }
  }
  // what several of these runs have in common goes with the last of them, and that is the one that keeps its number: No. 514 from Rapid City to Kendall, not the way with a change to No. 418 in Mankato
  const nos = new Map(apart.map(x => [x, new Set((S.find(s => s.run === x)?.calls || []).map(k => called_(k).join()).filter(Boolean)).size])); apart = apart.slice().sort((a, b) => nos.get(b) - nos.get(a));
  const rest = new Set(own[2].filter(x => !apart.includes(x)).flatMap(parts)); for (const x of apart) { const i = own[2].indexOf(x); if (i < 0 || own[2].length < 2) continue; own[2].splice(i, 1); if (title && (l => own[2].some(y => { const tips = [l[0], l.at(-1)].map(c => whole.P[c]), on = new Set(at_(y).map(c => whole.P[c])), far = l.filter(c => !near_(y, c)); return l.length - far.length > 3 && far.every(c => tips.includes(whole.P[c]) && on.has(whole.P[c])); }))(at_(x))) { tally.stays_within = (tally.stays_within || 0) + 1; continue; }      // the F. F. V. to the east is one train, 6, and comes back as two, 3 and 43
    const l = S.find(s => s.run === x)?.calls.filter(k => n.P[k.c] >= 0), same = bears(v, x); if (l && !same) {      // what it shares with the train is the train's: the rest is a train of its own, or part of one that is there already
      const shared = l.map(k => own[2].some(y => near_(y, k.c))); for (let i = 0; i < l.length; i++) {
        if (shared[i]) continue; let j = i; while (j + 1 < l.length && !shared[j + 1]) j++; const far = l.slice(i, j + 1), all = far.map(k => riding(n.P[k.c], k.t)), go = l.slice(Math.max(0, i - 1), j + 2); i = j;
        if ([...all[0]].some(o => o !== v.id && all.every(s => s.has(o)))) { tally.rides_there = (tally.rides_there || 0) + 1; continue; }
        const tables = parts(x).filter(y => own[3].includes(y) && !rest.has(y) && go.some(k => k.c >= n.start[y] && k.c < n.start[y + 1])); if (!piece(go, tables)) continue; for (const y of tables) own[3].splice(own[3].indexOf(y), 1); tally.apart = (tally.apart || 0) + 1;
      } continue;
    }
    const tables = parts(x).filter(y => own[3].includes(y) && !rest.has(y)); for (const y of tables) own[3].splice(own[3].indexOf(y), 1); out.s.push([same ? own[0] : 0, same ? own[1] : '', [x], tables, -1, [0], []]); if (same) tally.keeps_its_name = (tally.keeps_its_name || 0) + 1; tally.apart = (tally.apart || 0) + 1; }
  own[5] = own[2].map(() => 0);
}
/** The numbers of a train, each with its company, as it was assembled: those it has at half of the stops of its main line or more. What stands over the column may be the number of another train, which this one meets. */
const called_ = k => { const g = assembly.legs[k.x]?.find(g => g.a <= k.c && k.c <= g.b); return g ? assembly.of[g.z].map(t => t.join('|')) : []; };
const numbers_ = v => {
  const l = whole.sections(v)[0].calls, by = new Map(); for (const k of l) for (const no of new Set(called_(k))) by.set(no, (by.get(no) || 0) + 1);
  return new Set([...by].filter(([, m]) => 2 * m >= l.length).map(([no]) => no));
};
/**
 * One train is there once: of two trains with one name, or with one number of one company, that are in most of the towns they share at the same minutes, the smaller is a part of the other. Its tables go to that one; what it has beyond is a
 * train of its own, unless another one rides there. Not a part that goes elsewhere and keeps the name (bears), and not two columns side by side. The number is that of the part of the column, not all that stands over it. Where one of the two has
 * another name or none, they are the same only if they are together all the way, and the train is called as most of its copies are: No. 21 of the Norfolk & Western stands in the tables of three trains it connects with. Of buses, that may well leave together,
 * those that begin and end at the same minutes, when all that the one stops at is on the way of the other at the same minutes too: Knoxville - Nashville, two lines of the Tennessee Coach Company, is the bus of the Dixie Greyhound. A coach of a railroad
 * may be a part of the other: what the New Haven prints from Montpelier to Barre is the coach of the Central Vermont from Montpelier Junction. -> the services that are gone
 */
function once() {
  const V = whole.services, gone = new Set(), by = new Map(), at = V.map(() => null), nos_ = new Map(), nos = v => nos_.get(v) || nos_.set(v, numbers_(v)).get(v), other = (v, o) => [...nos(v)].some(z => { const l = [...nos(o)].filter(y => y.split('|')[0] === z.split('|')[0]); return l.length && !l.some(y => nos(v).has(y)); }), votes = new Map();
  const stops = v => at[v.id] ??= (m => { for (const { calls } of whole.sections(v)) for (const { c, t } of calls) { const p = n.P[c]; if (p >= 0 && n.places[p].lat !== undefined) (m.get(p) || m.set(p, []).get(p)).push(t); } return m; })(new Map()), off = (t, u) => mod(t - u + DAY / 2) - DAY / 2;
  const whole_ = v => { const T = TERMINALS.get(v.title), l = whole.stopsOf(v); return +!!(T?.length === 2 && l.length && [T, T.slice().reverse()].some(([a, b]) => a.includes(whole.places[l[0].p].label) && b.includes(whole.places[l.at(-1).p].label))); }, size = v => stops(v).size;
  const tips = v => { const l = whole.stopsOf(v); return [l[0]?.p, l.at(-1)?.p]; }, returned = v => { const [a, b] = tips(v); return V.some(o => { if (o === v || o.title !== v.title) return false; const [c, d] = tips(o); return n.miles(a, d) < 30 && n.miles(b, c) < 30; }); };      // a part that keeps the name comes back under it
  const rails = new Set(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x)) rails.add(n.operator(x)); const coach = v => !whole.isTrain(v.runs[0]) && rails.has(whole.ownerOf(v));
  const keys_ = new Map(), keys = v => { if (keys_.has(v)) return keys_.get(v); const l = whole.isTrain(v.runs[0]) ? null : whole.stopsOf(v), k = l ? l.length > 1 ? [[l[0].p, l.at(-1).p, mod(l[0].dep), mod(l.at(-1).arr)].join(), ...(coach(v) ? l.map(q => q.p + ' ' + mod(q.dep)) : [])] : [] : [...(v.title ? [v.title] : []), ...nos(v)]; keys_.set(v, k); return k; };
  for (const v of V) for (const k of keys(v)) (by.get(k) || by.set(k, new Set()).get(k)).add(v);
  const small = [...new Set([...by.values()].filter(g => g.size > 1).flatMap(g => [...g]))].sort((a, b) => whole_(a) - whole_(b) || size(a) - size(b)), rank = new Map(small.map((v, i) => [v, i]));
  for (const v of small) {
    const bus = !whole.isTrain(v.runs[0]), A = stops(v), l = whole.stopsOf(v), days = whole.dayList[whole.days[v.runs[0]]][1]; let best = null; if (l.length < 2) continue;
    for (const o of new Set(keys(v).flatMap(k => [...by.get(k)]))) {
      if (gone.has(o.id) || rank.get(o) <= rank.get(v) || !(whole.dayList[whole.days[o.runs[0]]][1] & days)) continue; const B = stops(o), both = l.map(q => q.p).filter(p => B.has(p)), near = p => { const t = A.get(p)[0]; return B.get(p).reduce((a, b) => Math.abs(off(b, t)) < Math.abs(off(a, t)) ? b : a) - t; }, at_ = both.map(p => Math.abs(off(near(p), 0))), same = both.filter((p, i) => at_[i] <= 5 || at_[i] <= 20 && at_.findIndex(m => m <= 5) < i && at_.findLastIndex(m => m <= 5) > i);      // St. Johnsbury 3:23, says the one table, and the other, that has when it goes on, 3:38
     
      const all = same.length >= .9 * Math.max(size(v), size(o)); if (v.title && o.title && v.title !== o.title && !all) continue;
      if (process.env.SHOW?.split(',').includes(v.title) && same.length > 8) console.log('TWO', v.title, v.id, l.length, 'and', o.id, 'share', both.length, 'same', same.length, 'numbers', [...nos(v)].join(' '), '/', [...nos(o)].join(' '));
      if (bus && same.length < .9 * size(v) || !all && other(v, o)) continue;      // Nos. 5 and 25 of the Katy are both the Katy Flyer, and one train from Parsons to Waco: two trains all the same
      if (same.length < 2 || same.length < .75 * both.length || best && best.n >= same.length || Math.abs(near(same[0]) - near(same.at(-1))) > 720 || v.title && same.length < .8 * size(v) && returned(v) && bears(o, v.runs[0], true)) continue; if (!([...nos(v)].some(z => nos(o).has(z)) && same.length >= .9 * Math.min(size(v), size(o))) && v.tables.some(x => o.tables.some(y => n.sideBySide(x, y, 5)))) continue; best = { o, n: same.length, all };      // but No. 2 of the Baltimore & Ohio stands there twice, once for Louisville
    }
    if (!best) continue; const own = out.s[best.o.id], S = whole.sections(v); own[3].push(...v.tables); out.s[v.id][2] = []; out.s[v.id][3] = []; gone.add(v.id); tally.once = (tally.once || 0) + 1;
    if (best.all) { const m = votes.get(best.o) || votes.set(best.o, new Map([[best.o.title, best.o.tables.length]])).get(best.o); for (const [t, k] of votes.get(v) || [[v.title, v.tables.length]]) m.set(t, (m.get(t) || 0) + k); } if (process.env.SHOW?.split(',').includes(v.title)) console.log('ONCE', v.title, v.id, 'in', best.o.id);
    if (!bus) for (const { calls } of S) {
      const k_ = calls.filter(k => n.P[k.c] >= 0), there = k => (stops(best.o).get(n.P[k.c]) || []).some(t => Math.abs(off(t, k.t)) <= 5); for (let i = 0; i < k_.length; i++) {
        if (there(k_[i])) continue; let j = i; while (j + 1 < k_.length && !there(k_[j + 1])) j++; const all = k_.slice(i, j + 1).map(k => riding(n.P[k.c], k.t)), go = k_.slice(Math.max(0, i - 1), j + 2); i = j; if ([...all[0]].some(o => o !== v.id && !gone.has(o) && all.every(s => s.has(o)))) continue;
        piece(go);
      }
    }
  }
  for (const [o, m] of votes) {
    const title = [...m].sort((a, b) => b[1] - a[1] || b[0].length - a[0].length)[0][0], own = out.s[o.id], said = own[3].filter(x => n.title(x) === o.title).length; if (gone.has(o.id) || title === o.title || !title && said > 1 && 4 * said >= own[3].length) continue; own[0] = title ? whole.titles.indexOf(title) : 0; own[1] = title && whole.wayOf(o);
    if (!title) unnamed.push(...own[3].filter(x => n.title(x) === o.title), ...own[2].filter(x => x >= n.printed)); tally.called_as_most = (tally.called_as_most || 0) + 1;
  }
  return gone;
}
/** Do these columns together print half of the way of train v, from the first to the last town each has of it? */
function prints(xs, v) {
  const l = whole.stopsOf(v), on = new Set(); for (const x of xs) { const at = l.flatMap((q, i) => { for (let c = whole.start[x]; c < whole.start[x + 1]; c++) if (whole.P[c] === q.p && [q.arr, q.dep].some(t => Math.min(mod(whole.T[c] - t), mod(t - whole.T[c])) <= 5)) return [i]; return []; }); for (let i = at[0]; i < at.at(-1); i++) on.add(i); }
  const way = f => l.reduce((m, q, i) => m + (l[i + 1] && f(i) ? n.miles(q.p, l[i + 1].p) || 0 : 0), 0); return 2 * way(i => on.has(i)) >= way(() => true);
}
const alone = () => { const gone = once(); if (gone.size) { out.s = out.s.filter((_, k) => !gone.has(k)); whole = load(whole); } };
/** For finding faults: SHOW="Red Wing" prints what every pass makes of the trains of that name, and how it draws them. */
function show(pass, web) {
  if (!process.env.SHOW) return; const { back, own } = pairs, V = whole.services.filter(v => process.env.SHOW.split(',').includes(v.title));
  if (!web) for (const v of V) console.log('SHOW', pass, v.title, v.id, 'back', back[v.id], own[v.id], v.runs.map(x => `${whole.stopName(whole.start[x])}>${whole.stopName(whole.start[x + 1] - 1)}(${whole.start[x + 1] - whole.start[x]})`).join(' '));
  else for (const v of V) console.log('  WEB', v.id, (drawn.webs.get(v.id)?.lanes || []).map(l => `${l.from ? '(' + whole.places[l.from.p].name + ')' : ''}${l.nodes.length ? whole.places[l.nodes[0].p].name + '>' + whole.places[l.nodes.at(-1).p].name + '(' + l.nodes.length + ')' : '-'}${l.to ? '(' + whole.places[l.to.p].name + ')' : ''}${l.beyond ? '~' : ''}`).join(' | '), 'CHANGES', JSON.stringify((c => c && { apart: c.apart, cut: c.cut.map(([x, a, b]) => [x, a.length, b.length]), longer: c.longer && [c.longer.before.length, c.longer.after.length] })(drawn.changes(v.id))));
}
const dump = k => { if (process.env.DUMP) fs.writeFileSync(process.env.DUMP + k + '.json', JSON.stringify({ out, pairs })); };      // the state to look at with Mirrors, step by step
for (let pass = 0; ; pass++) {
  alone();
  pairs = returns(whole, pairs); let moved = 0; const { back, own } = pairs, V = whole.services, dead = new Set();
  // the cars that go on with another train do so both ways, or it is a connection both ways where it is a short one: from San Diego to the Super Chief
  // where the table of the way back knows nothing of them at all, short ones are a connection as well
  if (!pass) for (const v of V) for (const l of out.s[v.id][6] || []) {
    if (!l[5]) continue; const r = V[back[v.id]], o = (out.s[r?.id]?.[6] || []).find(o => o[0] !== l[0] && o[1] === l[1] && o[2] === l[2]), far = n.miles(l[1], l[2]) > 150; if (o ? o[5] : far || !r || !own[v.id] || !v.title || r.title !== v.title || r.runs.some(x => whole.P.subarray(whole.start[x], whole.start[x + 1]).includes(l[1]))) continue;
    if (far) o[5] = 1; else l[5] = 0; tally.cars_both_ways = (tally.cars_both_ways || 0) + 1; if (process.env.WHY) console.log('CARS', v.title, n.places[l[1]].label, '-', n.places[l[2]].label, o ? '' : 'only one way');
  }
  dump(`p${pass}`);
  // A train keeps a name that its own columns give it, by the same company and with no other number: No. 152 from Milwaukee is the Commuter 400, as No. 149 is.
  // whose own columns say it on three pages and more, each with its number alone, is that train, whoever else has the name and runs beside it: No. 1 is the Sunshine Special to Dallas and Fort Worth, like Nos. 21 and 201 to Houston and Mexico
  const sworn = v => { const l = v.tables.filter(x => x < n.printed && n.title(x) === v.title && figures(x).length === 1), of = [...numbers_(v)].map(k => k.split('|')), by = l.filter(x => of.some(([, no]) => no === String(n.no[x]))); return new Set(by.map(x => n.source(x).page)).size > 2 && by.length > 4 && 5 * by.length >= 3 * v.tables.length && (process.env.LOOK && console.log('SWORN', v.id, v.title, [...numbers_(v)].join(' '), by.length, v.tables.length), true); };
  const firms_ = no => [...no].map(k => k.split('|')[0]), its = (v, no, kin) => sworn(v) || (m => m > 0 && 5 * m >= 4 * v.tables.filter(x => n.title(x)).length && (3 * m >= v.tables.length || m > 4))(v.tables.filter(x => n.title(x) === v.title && figures(x).length === 1 && [...no].some(k => k.split('|')[1] === n.no[x])).length) && !kin.some(o => [...numbers_(o)].some(f => no.has(f))) && kin.some(o => firms_(numbers_(o)).some(f => firms_(no).includes(f)));
  // a name on a train that has nothing in common with the others of that name, or is printed beside one of them, and whose return does not bear it, was put there by mistake: No. 1 of the Seaboard is a local to Florida, the Palmland is 9
  if (!pass) for (const v of V) { if (!v.title || own[v.id] && V[back[v.id]].title) continue; const kin = V.filter(o => o !== v && o.title === v.title && own[o.id] && V[back[o.id]].title === v.title); if (!kin.length || its(v, numbers_(v), kin)) continue; const at = new Set(whole.stopsOf(v).map(q => q.p)), shares = kin.some(o => whole.stopsOf(o).filter(q => at.has(q.p)).length > 1); if (shares && (V[back[v.id]]?.title === v.title || !kin.some(o => v.tables.some(x => o.tables.some(y => n.sideBySide(x, y, 5)))))) continue; notes.add(`${v.title}: ${whole.stopName(whole.start[v.runs[0]])} > ${whole.stopName(whole.destination(v.runs[0]))} is another train`); unnamed.push(...v.tables, ...v.runs.filter(x => x >= n.printed)); out.s[v.id][0] = 0; out.s[v.id][1] = ''; v.title = ''; tally.unnamed = (tally.unnamed || 0) + 1; }
  // Nor is a piece without a way back of that name the train whose name stands over the column, where that train goes there and back: it must run between the same towns, or have its number and half its way. No. 182 from Key West is no Crescent, and what goes from New York to Odenton no Washingtonian.
  for (const v of V) {
    if (!v.title || !whole.isTrain(v.runs[0]) || own[v.id] && V[back[v.id]].title === v.title) continue; const kin = V.filter(o => o !== v && o.title === v.title && own[o.id] && V[back[o.id]].title), l = whole.stopsOf(v), far = q => n.miles(q[0]?.p, q.at(-1)?.p) || 0, no = numbers_(v); if (!kin.length || !l.length || its(v, no, kin)) continue;
    if (own[v.id] && V[back[v.id]].title && !kin.some(o => far(whole.stopsOf(o)) > 1.5 * far(l))) continue;      // the Washingtonian comes back as the Montrealer
    if (kin.some(o => { const q = whole.stopsOf(o), tip = ([a, b]) => n.miles(l[0].p, a.p) < 30 && n.miles(l.at(-1).p, b.p) < 30; return tip([q[0], q.at(-1)]) || tip([q.at(-1), q[0]]) || far(l) >= .5 * far(q) && [...numbers_(o)].some(f => no.has(f)); })) continue;
    notes.add(`${v.title}: ${n.places[l[0].p].label} > ${n.places[l.at(-1).p].label} is another train`); unnamed.push(...v.tables, ...v.runs.filter(x => x >= n.printed)); out.s[v.id][0] = 0; out.s[v.id][1] = ''; v.title = ''; tally.unnamed = (tally.unnamed || 0) + 1;
  }
  // Nor a train that comes near neither end of it, where another reaches both (terminals.txt): a shuttle between two towns, or one with another number. The passengers of the National Limited for French Lick change at Mitchell. Or that has not a third of the way:
  // No. 38 of the Canadian Pacific goes from Detroit to Toronto, and has nothing of the Missourian of the New York Central, St. Louis to New York, but the number
  for (const v of V) {
    const T = v.title && whole.isTrain(v.runs[0]) && TERMINALS.get(v.title); if (T?.length !== 2) continue; const l = whole.stopsOf(v), no = numbers_(v), ends = l => T.filter(e => l.some(q => e.some(p => n.miles(q.p, byLabel.get(p)) < 20))).length; if (!l.length || ends(l)) continue;
    const [p, q] = T.map(e => byLabel.get(e[0])); if (!(n.miles(l[0].p, l.at(-1).p) < .35 * n.miles(p, q)) && !V.some(o => o !== v && o.title === v.title && (l.length < 3 || ![...numbers_(o)].some(f => no.has(f))) && ends(whole.stopsOf(o)) > 1)) continue; notes.add(`${v.title}: ${n.places[l[0].p].label} > ${n.places[l.at(-1).p].label} is another train`); unnamed.push(...v.tables, ...v.runs.filter(x => x >= n.printed)); out.s[v.id][0] = 0; out.s[v.id][1] = ''; v.title = ''; tally.unnamed_piece = (tally.unnamed_piece || 0) + 1;
  }
  // and the way back of a train with a name bears it too, where a column with its own number alone does, or most of its columns do and they print half of its way or more: it was cut out of the train of that name. No. 35 from New York is no Crescent, though the columns of 37 stand for its last part, from Atlanta
  for (const v of V) { if (!v.title || !own[v.id] || !whole.isTrain(v.runs[0])) continue; const r = V[back[v.id]]; if (r.title || V.some(o => o !== v && o.title === v.title && !own[o.id])) continue; const xs = [...new Set(r.runs.flatMap(x => x < whole.printed ? [x] : out.of[x - whole.printed]))]; const say = xs.filter(x => whole.title(x) === v.title), no = new Set([...numbers_(r)].map(k => k.split('|')[1])); const its_ = x => { const l = figures(x); if (l.length < 2) return l.every(f => no.has(f)) && l.length > 0; let k = 0; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (no.has(String(n.legNo(c)))) k++; return 2 * k >= n.start[x + 1] - n.start[x]; };      // 28-24 over a column that is No. 28 for most of its way
    if (!say.some(its_) && (!say.length || 2 * say.length < xs.length || !prints(say, r))) continue; const way = whole.wayOf(v), turned = { East: 'West', West: 'East', North: 'South', South: 'North' }[way] || ''; r.title = v.title; r.way = turned; out.s[r.id][0] = whole.titles.indexOf(v.title); out.s[r.id][1] = turned; tally.renamed = (tally.renamed || 0) + 1; }
  show(pass);
  drawn = new Mirrors(whole, pairs).run(); show(pass, true);
  for (const t of drawn.notes) notes.add(t); if (pass > 4) { if (process.env.WHY) for (const [k] of drawn.longer) console.log('LEFT', drawn.called(k)); break; } for (const v of V) { if (dead.has(v.id)) continue; const c = drawn.changes(v.id); if (c) { change(v, c, dead); moved++; } }
  console.log({ pass, moved, ...drawn.count, seconds: (Date.now() - t_) / 1000 }); if (!moved) break; out.s = out.s.filter((_, k) => !dead.has(k)); whole = load(whole);
}
// The drawings, for the services that have branches, several runs, or the lines of several companies: for each lane whether it is beyond the train itself (1) and by through cars (2), the stops where it leaves another lane
// and where it joins one (numbered through all lanes, -1: none), the printed line of each stop, when it gets there and how long it stays, and where another company's line begins: [stop, company, number].
/** A run is what its page shows: stops that the drawing has not are taken out of it, and two towns or more in a row are a train or bus of their own, unless another one rides there. So a search finds no trip that its page does not have. -> how many runs changed */
function paged() {
  let n_ = 0; for (const v of whole.services) {
    const lanes = drawn.webs.get(v.id)?.lanes, own = out.s[v.id]; if (!lanes?.some(l => l.nodes.length)) continue; const on = new Set(lanes.flatMap(l => [...l.nodes, l.from, l.to]).filter(Boolean).map(q => q.p)), off = k => n.P[k.c] >= 0 && !on.has(n.P[k.c]), towns = l => new Set(l.map(k => n.P[k.c]).filter(p => p >= 0)).size; let changed = false;
    for (const { run, calls } of whole.sections(v)) {
      if (!own[2].includes(run) || !calls.some(off)) continue; const stay = calls.filter(k => !off(k)), i = own[2].indexOf(run), r = towns(stay) > 1 ? make(stay, [], own[0] ? n.titles[own[0]] : '', null, [], true) : null; if (!r && own[2].length < 2) continue; if (r) own[2][i] = r.id; else own[2].splice(i, 1); changed = true; n_++;
      for (let a = 0; a < calls.length; a++) if (off(calls[a])) {
        let z = a; for (let i = a + 1; i < calls.length && towns(calls.slice(z + 1, i + 1).filter(k => !off(k))) < 2; i++) if (off(calls[i])) z = i;      // one town in between that the drawing has makes no two trains of it: 501 from Elroy to Mankato, though Winona and Rochester are there
        const part = calls.slice(a, z + 1), go = calls.slice(Math.max(0, a - 1), z + 2); a = z; if (towns(part.filter(off)) < 2) continue; const all = part.filter(off).map(k => riding(n.P[k.c], k.t)); if ([...all[0]].some(o => o !== v.id && all.every(s => s.has(o)))) continue;
        for (const l of sound(go) ? [go] : sound(part) ? [part] : []) piece(l);
      }
    }
    if (changed) own[5] = own[2].map(() => 0);
  }
  return n_;
}
/** What is dotted on the page of one train is another train, and that one has a page: No. 458 from Seattle to Portland, whose cars go on in the Portland Rose. A dotted stretch of three towns or more that no train has as its own line becomes one, with the columns that lie in it. -> how many there were */
function borrowed() {
  const on = new Set(), put = l => { for (const q of l) for (const t of [q.arr, q.dep]) for (let d = -3; d <= 3; d++) on.add(key(q.p, t + d)); }, own = q => [q.arr, q.dep].some(t => on.has(key(q.p, t))), web = v => drawn.webs.get(v.id)?.lanes || [], rail = whole.services.filter(v => whole.isTrain(v.runs[0])), left = []; let n_ = 0;
  for (const v of rail) { const l = web(v); if (!l.some(l => l.nodes.length)) put(whole.stopsOf(v)); for (const { beyond, from, nodes, to } of l) if (!beyond) put([from, ...nodes, to].filter(Boolean)); }
  for (const v of rail) for (const { beyond, from, nodes, to } of web(v)) if (beyond && nodes.length > 2) left.push({ v, from, nodes, to });
  for (const { v, from, nodes, to } of left.sort((a, b) => b.nodes.length - a.nodes.length || a.v.id - b.v.id)) {
    const off = nodes.filter(q => !own(q)); if (off.length < 3 || 2 * off.length < nodes.length || nodes.some(q => !q.cs.some(c => c >= 0))) continue; const at_ = new Map([from, ...nodes, to].filter(Boolean).map(q => [q.p, q])), lies = c => { const q = at_.get(n.P[c]); return !!q && [q.arr, q.dep].some(t => Math.abs(mod(n.T[c] - t + DAY / 2) - DAY / 2) <= 5); };
    const xs = [...new Set(nodes.flatMap(q => q.cs.map(c => whole.source_(c))))].filter(x => x < n.printed).map(x => { const l = placed(x), k = l.filter(lies).length; return { x, l, k }; }).filter(o => o.k > 2 && o.k >= .8 * o.l.length).sort((a, b) => b.k - a.k), m0 = whole.start[whole.printed], call = (q, t) => { const c = [q.c, ...q.cs].map(c => c < m0 ? c : whole.from[c - m0]).find(c => c >= 0); return { c, t, x: n.tripOf[c] }; }, stops = nodes.flatMap(q => q.arr === q.dep ? [call(q, q.arr)] : [call(q, q.arr), call(q, q.dep)]);
    const go = [[...(from ? [call(from, from.dep)] : []), ...stops, ...(to ? [call(to, to.arr)] : [])], stops, ...xs.slice(0, 1).map(o => o.l.map(c => ({ c, t: n.T[c], x: o.x })))]; for (const l of go) if (sound(l) && piece(l, xs.map(o => o.x))) { put(nodes); n_++; break; }
  }
  tally.only_borrowed = (tally.only_borrowed || 0) + n_; return n_;
}
/** Nothing that was read gets lost: three towns or more in a row of a printed column that no page has at those minutes are a train or bus of their own, and so is the whole column where that is most of it: 512-514 from Duluth to Chicago comes back as 511. -> how many there were */
function unseen() {
  const on = new Set(), put = (p, ...ts) => { for (const t of ts) for (let d = -3; d <= 3; d++) on.add(key(p, t + d)); }, towns = l => new Set(l.map(k => n.P[k.c])).size, left = []; let n_ = 0;
  for (const v of whole.services) { const lanes = drawn.webs.get(v.id)?.lanes; for (const q of lanes?.some(l => l.nodes.length) ? lanes.flatMap(l => [l.from, ...l.nodes, l.to]).filter(Boolean) : whole.stopsOf(v)) put(q.p, q.arr, q.dep); }
  const gaps = x => { const l = placed(x).filter(c => n.places[n.P[c]].lat !== undefined).map(c => ({ c, t: n.T[c], x })), out = []; for (let i = 0; i < l.length; i++) { if (on.has(key(n.P[l[i].c], l[i].t))) continue; let j = i; for (let k = i + 1; k < l.length && towns(l.slice(j + 1, k + 1).filter(k => on.has(key(n.P[k.c], k.t)))) < 2; k++) if (!on.has(key(n.P[l[k].c], l[k].t))) j = k; if (towns(l.slice(i, j + 1).filter(k => !on.has(key(n.P[k.c], k.t)))) > 2) out.push([l.slice(i, j + 1), 2 * (j - i + 1) > l.length ? l : l.slice(Math.max(0, i - 1), j + 2)]); i = j; } return out; };
  for (let x = 0; x < n.printed; x++) if (n.conf[x] < 2 && !n.apart_.has(x)) for (const [part] of gaps(x)) left.push([part.length, x]);
  for (const x of new Set(left.sort((a, b) => b[0] - a[0]).map(([, x]) => x))) for (const [part, go] of gaps(x)) for (const l of sound(go) ? [go] : sound(part) ? [part] : []) { if (!piece(l)) continue; for (const k of l) put(n.P[k.c], k.t); n_++; }
  tally.on_no_page = (tally.on_no_page || 0) + n_; return n_;
}
/**
 * A line that lies within that of another train of the company, minute for minute, is that train: what a summary has of No. 21 of the Norfolk & Western, No. 485 of the Reading that is 2485 beyond Lansdale. No railroad has two trains at twenty stations at the same minutes.
 * Nor is it one of its own where it is nothing but two or three others one after the other, by the numbers they have: 504 from Ottawa and then 8 of the Delaware & Hudson to New York.
 * And what stands only in summaries, or in the tables of other companies, is a picture of trains: it is none of its own where others have each of its rides, or where a train with its number is in the company's full tables and at two of its stops, and others at half of them: No. 57 of
 * the Northern Pacific from Duluth to Butte is No. 57 to Staples and No. 3 from there. -> how many there were
 */
function twice() {
  const at = new Map(), gone = new Set(), web = v => drawn.webs.get(v.id)?.lanes || [], line = v => web(v)[0]?.nodes || [], mask_ = v => whole.dayList[whole.days[v.runs[0]]][1], nos_ = v => new Set([...numbers_(v)].map(k => k.split('|')[1])), trains = whole.services.filter(v => whole.isTrain(v.runs[0])), rail = trains.filter(v => line(v).length > 2), own_ = v => { const l = web(v).filter(l => !l.beyond && l.nodes.length); return l.length ? l.map(l => l.nodes) : [whole.stopsOf(v)]; };
  const kind = x => n.tables[n.tableOf[x]][5] & 3, full = new Set(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && !kind(x)) for (const f of figures(x)) full.add(n.operator(x) + '|' + f); const pictured = new Set(trains.filter(v => v.tables.length && v.tables.every(kind)));
  for (const v of trains) for (const q of own_(v).flat()) for (const t of new Set([mod(q.arr), mod(q.dep)])) for (let d = -4; d <= 4; d++) { const k = key(q.p, t + d); (at.get(k) || at.set(k, new Map()).get(k)).set(v.id, q); }
  const there = (q, v) => new Map([q.arr, q.dep].flatMap(t => [...at.get(key(q.p, t)) || []]).filter(([o]) => o !== v.id && !gone.has(o))), into = (v, o) => { const s = out.s[o.id]; s[3].push(...v.tables); if (v.title && !s[0]) { [s[0], s[1]] = out.s[v.id]; o.title = v.title; } gone.add(v.id); };
  for (const v of pictured) {
    const lanes = own_(v).map(l => l.map(q => new Set([...there(q, v).keys()].filter(o => !pictured.has(whole.services[o]))))), on = lanes.flat(), n_ = new Map(); for (const s of on) for (const o of s) n_.set(o, (n_.get(o) || 0) + 1); if (!n_.size) continue; const no = nos_(v), same = o => [...nos_(whole.services[o])].some(f => no.has(f));
    if (!lanes.every(l => l.every((s, i) => !i || [...s].some(o => l[i - 1].has(o)))) && !([...numbers_(v)].some(f => full.has(f)) && [...n_].some(([o, k]) => k > 1 && same(o)) && 2 * on.filter(s => s.size).length >= on.length)) continue;
    const o = [...n_].sort((a, b) => same(b[0]) - same(a[0]) || b[1] - a[1])[0][0]; if (!same(o)) v.title = ''; into(v, whole.services[o]); tally.only_pictured = (tally.only_pictured || 0) + 1;
  }
  for (const v of rail.filter(v => !gone.has(v.id)).sort((a, b) => line(a).length - line(b).length || !!a.title - !!b.title || b.id - a.id)) {
    if (web(v).filter(l => !l.beyond && l.nodes.length).length > 1) continue; const l = line(v), on = l.map(q => there(q, v)), n_ = new Map(), no = nos_(v); for (const [i, m] of on.entries()) for (const [o, q] of m) if (q.firm === l[i].firm) n_.set(o, (n_.get(o) || 0) + 1);
    const named_ = [...numbers_(v)].some(f => full.has(f)) && String(whole.numberOf(v) || '');      // what only has the way of a branch of another one, under a number of its own in the full tables, is a train whose cars that one takes on: No. 539 of the Pennsylvania from Washington, for No. 3 at Harrisburg
    const best = [...n_].filter(([o, k]) => k >= .9 * l.length && line(whole.services[o]).length >= l.length).sort((a, b) => b[1] - a[1] || a[0] - b[0]).map(([o]) => whole.services[o]).find(o => {
      const m = line(o); if (named_ && !String(whole.numberOf(o)).split('-').includes(named_) && l.filter(q => m.some(p => p.p === q.p)).length < 2) return false; const other = nos_(o), known = no.size && other.size, shared = [...no].some(f => other.has(f)) || l.slice(0, -1).every(q => other.has(String(q.own ?? ''))); if (mask_(v) & ~mask_(o) || v.title && (o.title ? v.title !== o.title && l.length >= .5 * m.length : m[0].p !== l[0].p || m.at(-1).p !== l.at(-1).p)) return false;
      return known && !shared ? l.length > 7 : shared || l.length > 4 || m[0].p === l[0].p && m.at(-1).p === l.at(-1).p; });
    if (best) { into(v, best); continue; } if (v.title) continue;
    const parts = []; for (let i = 0; i < l.length - 1 && parts.length < 4;) { let end = i, by = null; for (const o of on[i].keys()) { let j = i; while (j + 1 < l.length && on[j + 1].has(o)) j++; const s = nos_(whole.services[o]); if (j > end && (!v.tables.length || l.slice(i + 1, j + 1).some(q => s.has(String(q.own ?? ''))))) { end = j; by = o; } } parts.push(by); i = by === null ? l.length : end; }
    if (parts.length > 1 && parts.length < 4 && !parts.includes(null) && !parts.some(o => mask_(v) & ~mask_(whole.services[o]))) into(v, whole.services[parts.sort((a, b) => line(whole.services[b]).length - line(whole.services[a]).length)[0]]);
  }
  if (gone.size) out.s = out.s.filter((_, k) => !gone.has(k)); tally.drawn_twice = (tally.drawn_twice || 0) + gone.size; return gone.size;
}
/** The trains of the drawings with the lanes that are their own, and each column of a company's full tables with the trains that are at its stops at these minutes: [the column, its stops, trains -> the stop of each] */
const owned = () => new Map(whole.services.filter(v => whole.isTrain(v.runs[0])).map(v => { const l = (drawn.webs.get(v.id)?.lanes || []).filter(l => !l.beyond && l.nodes.length); return [v.id, l.length ? l : [{ nodes: whole.stopsOf(v) }]]; }));
function* columns(own) {
  const at = new Map(), bears = (c, o, f) => { const l = trainsAt(c).map(z => assembly.of[z]).filter(l => l.length); return !l.length || l.some(l => l.some(([p, no]) => p === o && f.includes(no))); };
  for (const [v, L] of own) for (const l of L) for (const q of l.nodes) for (const t of new Set([mod(q.arr), mod(q.dep)])) for (let d = -2; d <= 2; d++) { const k = key(q.p, t + d); (at.get(k) || at.set(k, new Map()).get(k)).set(v, q); }
  for (let x = 0; x < n.printed; x++) {
    const f = figures(x), o = n.operator(x); if (!f.length || !n.isTrain(x) || n.conf[x] === 2 || n.tables[n.tableOf[x]][5] & 3 || n.apart_.has(x)) continue; const l = placed(x).filter(c => n.places[n.P[c]].lat !== undefined);
    yield [x, l, l.map(c => bears(c, o, f) ? at.get(key(n.P[c], n.T[c])) || new Map() : new Map())];
  }
}
/**
 * A train that goes from Birmingham to Columbus without a stop, and one of the company that has only the stops between the two, in one column of its full table: that is one train, once as the summary has it and once as it runs. Its stops are
 * put between the others. -> how many there were
 */
function woven() {
  const own = owned(), gone = new Set(), busy = new Set(), seen = new Set(), days_ = v => whole.dayList[whole.days[v.runs[0]]][1], since = (a, b) => mod(b - a + 2) - 2, why = {};
  for (const [x, , has] of columns(own)) {
    const here = new Map(); for (const m of has) for (const [v, q] of m) (here.get(v) || here.set(v, new Set()).get(v)).add(q);
    for (const [o, on] of here) for (const v of here.keys()) {
      const L = own.get(o), w = L[0].nodes, k = o + ' ' + v; if (o === v || L.length > 1 || w.length < 2 || on.size < .8 * w.length || seen.has(k)) continue; const [a, b] = [v, o].map(i => whole.services[i]), had = here.get(v); if (a.title && b.title && a.title !== b.title || days_(a) & ~days_(b)) continue;
      const hop = own.get(v).flatMap(l => l.nodes.slice(1).map((q, i) => [l.nodes[i], q])).find(([p, q]) => { if (!(had.has(p) && had.has(q)) && !((had.has(p) || had.has(q)) && [...numbers_(a)].some(f => numbers_(b).has(f)))) return false; const s = since(p.dep, w[0].dep), e = since(p.dep, w.at(-1).arr); if (s < -2 || e < s || e > mod(q.arr - p.dep) + 2) return false; const way = [p.p, ...w.map(q => q.p), q.p], far = n.miles(p.p, q.p); return way.slice(1).reduce((m, r, i) => m + (n.miles(way[i], r) || 0), 0) <= 1.3 * far + 5; }); if (!hop) continue;
      seen.add(k); const no = k => { why[k] = (why[k] || 0) + 1; if (process.env.WHY) console.log('WOVEN', k, whole.numberOf(a), a.title, 'at', n.places[hop[0].p].label, '+', whole.numberOf(b), b.title, n.places[w[0].p].label, '>', n.places[w.at(-1).p].label, w.length, 'page', n.source(x).page); }; if (busy.has(o) || busy.has(v)) { no('later'); continue; }
      const inner = whole.sections(b)[0].calls.filter(c => n.P[c.c] !== hop[0].p && n.P[c.c] !== hop[1].p), runs = new Map(); if (!inner.length) { no('nothing'); continue; }
      for (const { run, calls } of whole.sections(a)) { const i = calls.findLastIndex(c => n.P[c.c] === hop[0].p && Math.abs(mod(c.t - hop[0].dep + DAY / 2) - DAY / 2) <= 3), j = calls.findIndex((c, j) => j > i && n.P[c.c] >= 0 && n.P[c.c] !== hop[0].p); if (i < 0 || j < 0 || n.P[calls[j].c] !== hop[1].p) continue; const late = calls[i].t + since(calls[i].t, inner[0].t) - inner[0].t, l = [...calls.slice(0, i + 1), ...inner.map(c => ({ ...c, t: c.t + late })), ...calls.slice(j)], r = sound(l) && make(l, [], a.title || b.title, null, [], true); if (r) runs.set(run, r.id); }
      if (!runs.size) { no('unsound'); continue; } const s = out.s[v], u = out.s[o]; s[2] = s[2].map(r => runs.get(r) ?? r); s[3].push(...u[3]); if (!s[0]) [s[0], s[1]] = u; gone.add(o); busy.add(o).add(v); no('one train');
    }
  }
  if (gone.size) out.s = out.s.filter((_, k) => !gone.has(k)); tally.woven = (tally.woven || 0) + gone.size; console.log('stops between two of a train', why); return gone.size;
}
/**
 * A train comes to a town by one clock and leaves it by another, up to an hour earlier: the Royal Gorge is in Hoisington at 4:00 Central and goes on at 3:22 Mountain time. Where one run of it ends there and another goes on, they are one.
 * -> how many there were
 */
function across() {
  let k = 0; for (const [id, v] of whole.services.entries()) {
    if (!whole.isTrain(v.runs[0]) || v.runs.length < 2) continue; const S = whole.sections(v), s = out.s[id];
    for (const A of S) for (const B of S) {
      const e = A.calls.findLast(c => n.P[c.c] >= 0), i = A === B || !e ? -1 : B.calls.findIndex(c => n.P[c.c] === n.P[e.c]); if (i < 1 || i > B.calls.length - 2 || !s[2].includes(A.run) || !s[2].includes(B.run)) continue; const d = mod(e.t - B.calls[i].t), on = new Set(A.calls.map(c => n.P[c.c]));
      if (!d || d > 62 || !B.calls.slice(0, i).every(c => n.P[c.c] < 0 || on.has(n.P[c.c])) || on.has(n.P[B.calls.at(-1).c]) && n.P[B.calls.at(-1).c] !== n.P[e.c]) continue; const late = e.t - d - B.calls[i].t, l = [...A.calls, ...B.calls.slice(i).map(c => ({ ...c, t: c.t + late }))], r = sound(l) && make(l, [], v.title, null, [], true); if (!r) continue;
      s[2] = s[2].filter(r => r !== B.run).map(o => o === A.run ? r.id : o); k++;
    }
  }
  tally.across_a_clock = (tally.across_a_clock || 0) + k; return k;
}
/**
 * An overview gives a few stops of a train and is only a guide: where a column of its company's full table, with its number, has both ends of a hop at these minutes, the stops that it prints between them are the train's as well.
 * The Seminole goes from North Cairo to Birmingham by Fulton, Jackson and Corinth. -> how many trains got stops
 */
function filled() {
  const own = owned(), titled = Map.groupBy(assembly.of.map((_, z) => z), z => assembly.titles[z] || ''), more = new Map(), digits = no => String(no || '').match(/[1-9]\d*/g) || [], since = (a, b) => mod(b - a + 2) - 2, near = (a, b) => Math.abs(mod(a - b + DAY / 2) - DAY / 2) <= 2, days_ = v => whole.dayList[whole.days[v.runs[0]]][1], read_ = c => c < n.start[n.printed] ? c : whole.from[c - n.start[n.printed]], cols = new Map();
  for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && n.conf[x] !== 2 && !(n.tables[n.tableOf[x]][5] & 3) && !n.apart_.has(x)) { const l = placed(x).filter(c => n.places[n.P[c]].lat !== undefined); for (const f of figures(x)) { const k = n.operator(x) + '|' + f; (cols.get(k) || cols.set(k, []).get(k)).push([x, l]); } }
  // the cars that go on with another railroad are filled in like the rest: the Seminole's from Birmingham to Chicago
  for (const [v, L] of own) for (const l of drawn.webs.get(v)?.lanes || []) if (l.beyond) L.push({ nodes: [l.from, ...l.nodes, l.to].filter(q => q?.p >= 0) });
  for (const [v, L] of own) for (const { nodes } of L) nodes.forEach((q, k) => {
    const r = nodes[k + 1], s = whole.services[v]; if (!r || q.p < 0 || r.p < 0 || q.p === r.p) return; const said = [q.own, r.own, r.no].flatMap(digits), nos = said.length ? said : digits(whole.numberOf(s));
    // the columns with its number, and the train as all full tables together have it. By its name as well: the Seminole is No. 9 of the Central of Georgia where it is No. 10 of the Illinois Central
    const [on, at] = [q, r].map(q => new Set((q.cs || [q.c]).flatMap(c => trainsAt(c)))), zs = [...new Set([...on, ...at, ...s.title && titled.get(s.title) || []])].filter(z => on.has(z) && at.has(z) || s.title && assembly.titles[z] === s.title || assembly.of[z].some(([, no]) => nos.includes(String(no)))).map(z => assembly.line(z).map(k => k.c).filter(c => n.P[c] >= 0 && n.places[n.P[c]].lat !== undefined && n.conf[n.tripOf[c]] !== 2 && !(n.tables[n.tableOf[n.tripOf[c]]][5] & 3) && !(days_(s) & ~n.dayList[n.days[n.tripOf[c]]][1])));
    // a column has more than one train: No. 238 from Great Falls by Big Sandy to Havre is not No. 2, that takes its cars there
    const its = c => { const l = trainsAt(c); return !l.length || l.some(z => on.has(z) || at.has(z) || assembly.of[z].some(([, no]) => nos.includes(String(no)))); };
    for (const l of [...[...new Set([q.firm, r.firm].flatMap(o => nos.map(f => o + '|' + f)))].flatMap(k => (cols.get(k) || []).filter(([x]) => !(days_(s) & ~n.dayList[n.days[x]][1])).map(([, l]) => l)), ...zs]) {
      const i = l.findLastIndex(c => n.P[c] === q.p); let j = l.findIndex((c, j) => j > i && n.P[c] === r.p); while (j >= 0 && n.P[l[j + 1]] === r.p && !near(n.T[l[j]], r.arr)) j++;      // in Chicago at 7:02, and at the terminal at 7:15
      if (i < 0 && j < 1 || j >= 0 && j < i + 2 || j < 0 && i > l.length - 2) continue;
      // a column that is cut in two at a river or where the clock changes has only the one end: Birmingham to Phenix City, and Columbus on the other bank
      const [t, u] = [i < 0 ? mod(q.dep) : n.T[l[i]], j < 0 ? mod(r.arr) : n.T[l[j]]], waits = (a, b) => { const w = since(a, b); return w > 0 && w <= 120; };
      // the times are those of the drawing; or the one table ends in the town and the drawing only knows when the train leaves there: No. 10 of the Central of Georgia is in Columbus at 20:50, and goes on at 22:15
      const from = near(t, q.dep), to = near(u, r.arr); if (!(from && to || from && r.arr === r.dep && waits(u, r.arr) || to && q.arr === q.dep && waits(q.dep, t))) continue;
      const cs = l.slice(i + 1, j < 0 ? l.length : j).filter(c => n.P[c] !== q.p && n.P[c] !== r.p); while (i < 0 && cs.length && (since(t, n.T[cs[0]]) > since(t, u) || !its(cs[0]))) cs.shift();      // Albany stands above Hodges in the column of the cars that come from there
      if (!cs.every(its) || cs.some(c => nodes.some(k => assembly.other_line(n.P[c], k.p)))) continue;
      const way = [q.p, ...cs.map(c => n.P[c]), r.p], late = cs.map(c => since(t, n.T[c])), end = since(t, u); if (!cs.length || new Set(cs.map(c => n.P[c])).size + 2 !== new Set(way).size || late.some((w, k) => w < (late[k - 1] ?? 0) || w > end)) continue;
      if (way.slice(1).reduce((m, p, k) => m + (n.miles(way[k], p) || 0), 0) > (i < 0 || j < 0 ? 1.08 : 1.3) * n.miles(q.p, r.p) + 5) continue;      // the column that begins in Albuquerque does not say that the train from Vaughn to Belen goes there
      const m = more.get(v) || more.set(v, new Map()).get(v), was = m.get(q); if (!was || was.cs.length < cs.length) m.set(q, { q, r, cs, late, a: l[i] ?? read_(q.c), b: l[j] ?? read_(r.c), t, u, from, to, line: new Set(nodes.map(q => q.p)) });
    }
  });
  let n_ = 0, stops = 0; for (const [v, m] of more) {
    const a = whole.services[v], runs = new Map(); for (const { run, calls } of whole.sections(a)) {
      let l = calls, k = 0; for (const { q, r, cs, late, a: a_, b: b_, t, u, from, to: till, line } of m.values()) {
        // a town that the drawing has from another table is no stop of the run yet: it goes in with the others, where the clock has it
        const is = (c, q, t) => n.P[c.c] === q.p && Math.abs(mod(c.t - t + DAY / 2) - DAY / 2) <= 3, has = l.findLastIndex(c => is(c, q, q.dep)), when = has < 0 ? l[0].t + mod(t - l[0].t) : l[has].t + (from ? 0 : since(l[has].t, t)), i = has < 0 ? l.findLastIndex(c => c.t <= when) : has, j = l.findIndex((c, j) => j > i && n.P[c.c] >= 0 && n.P[c.c] !== q.p); if (i < 0 || j < 0 || !line.has(n.P[l[i].c]) || !line.has(n.P[l[j].c])) continue;      // the cars that leave it at Dallas for San Antonio are not in Austin between Fort Worth and El Paso
        const end = when + since(t, u), to = is(l[j], r, r.arr), more = [...has < 0 || !from ? [{ c: a_, t: when }] : [], ...cs.map((c, k) => ({ c, t: when + late[k] })), ...to && till ? [] : [{ c: b_, t: end }]].map(k => ({ ...k, x: n.tripOf[k.c] })); if (more.at(-1).t > l[j].t + 2 || l.some(c => has < 0 && n.P[c.c] === q.p || !to && n.P[c.c] === r.p)) continue;
        l = [...l.slice(0, i + 1), ...more, ...l.slice(j)]; k += cs.length; }
      const r = k && sound(l) && make(l, [], a.title, null, [], true); if (r) { runs.set(run, r.id); stops += k; }
    }
    if (!runs.size) continue; const s = out.s[v]; s[2] = s[2].map(r => runs.get(r) ?? r); for (const { cs } of m.values()) for (const c of cs) if (!s[3].includes(n.tripOf[c])) s[3].push(n.tripOf[c]); n_++;
  }
  tally.filled = (tally.filled || 0) + n_; console.log('stops that only an overview left out:', stops, 'in', n_, 'trains'); return n_;
}
/**
 * A column of a company's full table is one train, by the number over it. Where two trains have it, one after the other, they are one: No. 11 of the Rock Island comes to Dallas from Fort Worth at 11:45, and No. 11 goes on to Houston at
 * 12:01. Where the one goes on from there otherwise, or the other comes from elsewhere, the part that ends or begins there is its branch: 9-209 of the Great Northern. Two that both go on are two trains, and so are two with
 * different names, and one with a name that is at its terminal there. -> how many there were
 */
function glued() {
  const own = owned(), edges = new Map(), busy = new Set(), gone = new Set(), days_ = v => whole.dayList[whole.days[v.runs[0]]][1], lane = (v, q) => own.get(v).find(l => l.nodes.includes(q)), on = (v, q) => lane(v, q).nodes.at(-1) !== q || lane(v, q).to || own.get(v).some(l => l.from === q), came = (v, q) => lane(v, q).nodes[0] !== q || lane(v, q).from || own.get(v).some(l => l.to === q);
  for (const [x, l, has] of columns(own)) {
    const far = (i, not) => { let best = null; for (const v of has[i].keys()) { if (v === not) continue; let j = i; while (has[j + 1]?.has(v)) j++; if (n.P[l[j]] !== n.P[l[i]] && (!best || j > best.j)) best = { v, j }; } return best; };
    for (let i = 0, had = null; i < l.length - 1;) {
      const one = far(i, had?.v); if (!one) { had = null; i++; continue; } if (had && n.P[l[had.j]] === n.P[l[i]]) { const [q, r] = [has[had.j].get(had.v), has[i].get(one.v)], k = `${had.v} ${one.v} ${q.p}`; (edges.get(k) || edges.set(k, { v: had.v, o: one.v, q, r, x, wait: mod(r.dep - q.arr), k: 0 }).get(k)).k++; }
      had = one; i = one.j; if (n.P[l[i + 1]] === n.P[l[i]]) i++;
    }
  }
  // no column has the whole of some, and still a company has a number once a day: No. 515 of the North Western is in Tracy from Chicago at 14:45, and No. 515 leaves for Huron at 15:10. What turns back there is another run of a shuttle
  const from = new Map(), ends = v => { const l = own.get(v)?.[0]?.nodes; return l?.length > 1 ? [l[0], l.at(-1)] : null; }, called = v => `${whole.ownerOf(whole.services[v])}|${String(whole.numberOf(whole.services[v])).match(/[1-9]\d*/)?.[0] || ''}`; for (const v of own.keys()) { const e = ends(v), k = called(v); if (e && !k.endsWith('|')) (from.get(k + e[0].p) || from.set(k + e[0].p, []).get(k + e[0].p)).push(v); }
  for (const v of own.keys()) { const e = ends(v); if (!e) continue; const towns = new Set(own.get(v).flatMap(l => l.nodes.slice(0, -1).map(q => q.p))), l = (from.get(called(v) + e[1].p) || []).filter(o => o !== v && days_(whole.services[o]) & days_(whole.services[v]) && mod(ends(o)[0].dep - e[1].arr) <= 90 && !own.get(o).some(l => l.nodes.slice(1).some(q => towns.has(q.p)))); if (l.length === 1) { const o = l[0], r = ends(o)[0], k = `${v} ${o} ${r.p}`; if (!edges.has(k) && !on(v, e[1]) && !came(o, r)) edges.set(k, { v, o, q: e[1], r, x: [...out.s[v][3], ...out.s[o][3], 0][0], wait: mod(r.dep - e[1].arr), k: 0 }); } }
  // what the printed columns together have as one train of one number (assemble.mjs) goes first, and may rest for hours on its way: No. 514 of the North Western, from Rapid City to Chicago, is in Mankato from 11:45 to 17:30
  const kin = ({ q, r }) => { const on = q => (q.cs || [q.c]).flatMap(c => trainsAt(c)), s = new Set(on(q)); return +on(r).some(z => s.has(z) && new Set(assembly.of[z].map(([, no]) => no)).size === 1); }; for (const e of edges.values()) e.kin = kin(e);
  const why = {}; for (const { v: a, o: b, q, r, wait, x, kin } of [...edges.values()].sort((a, b) => b.kin - a.kin || b.k - a.k || a.wait - b.wait)) {
    // (a branch that ends or begins there where the other one passes makes them no one train: No. 514 has a part that joins the Twin Cities 400 at Wyeville, and rests in Mankato itself)
    const [v, o] = [whole.services[a], whole.services[b]], goes_ = on(a, q), comes = came(b, r) || goes_ && lane(b, r) !== own.get(b)[0], goes = goes_ || comes && lane(a, q) !== own.get(a)[0], T = TERMINALS.get(v.title || o.title), way = v => whole.stopsOf(v).map(q => n.places[q.p].label).filter((_, i, l) => !i || i === l.length - 1).join(' > '), no = k => { why[k] = (why[k] || 0) + 1; if (process.env.WHY) console.log('GLUED', k, whole.numberOf(v), v.title, way(v), '+', whole.numberOf(o), o.title, way(o), 'at', n.places[q.p].label, wait, 'page', n.source(x).page, n.no[x]); }; if (busy.has(a) || busy.has(b)) { no('later'); continue; } if (goes && comes) { no('both pass'); continue; } if (v.title && o.title && v.title !== o.title) { no('two names'); continue; }
    if (wait > (kin ? 420 : 240)) { no('wait'); continue; } if (!goes && !comes && !v.title !== !o.title && T?.length === 2 && T.some(t => assembly.near(q.p, t))) { no('terminal'); continue; }
    const S = [v, o].map(v => whole.sections(v)), place = (l, t) => l.findIndex(k => n.P[k.c] === q.p && Math.abs(mod(k.t - t + DAY / 2) - DAY / 2) <= 3), last = l => { const i = l.findLastIndex(k => n.P[k.c] === q.p && Math.abs(mod(k.t - q.arr + DAY / 2) - DAY / 2) <= 3); return i < 1 ? null : l.slice(0, i + 1); }, first = l => { const i = place(l, r.dep); return i < 0 || i > l.length - 2 ? null : l.slice(i); };
    const heads = S[0].map(s => last(s.calls)).filter(Boolean), tails = S[1].map(s => first(s.calls)).filter(Boolean); if (!heads.length || !tails.length) { no('no run'); continue; } if (goes) heads.length = 1; if (comes) tails.length = 1;
    const title = v.title || o.title, runs = [], shift = (a, b) => DAY * Math.ceil((a.at(-1).t - b[0].t) / DAY), join = (a, b) => { const late = shift(a, b), l = [...a, ...b.map(k => ({ ...k, t: k.t + late }))], r = sound(l) && make(l, [], title, null, [], true); if (r) runs.push(r.id); }; for (const [i, a] of heads.entries()) for (const [j, b] of tails.entries()) if (!i || !j) join(a, b); if (!runs.length) { no('unsound'); continue; }
    // the train itself stays whole, with the new way beside it; of two that end and begin there nothing stays but what has no part in it, and the days that only the one has
    const stay = (S, cut, keep) => S.filter(s => keep || !cut(s.calls)).map(s => s.run), s = out.s[comes ? b : a], w = out.s[comes ? a : b], day = l => Math.floor(l[0].t / DAY) * DAY, d = comes ? day(heads[0]) - day(tails[0]) - shift(heads[0], tails[0]) : day(tails[0]) + shift(heads[0], tails[0]) - day(heads[0]), odd = !goes && !comes && days_(v) !== days_(o);
    const rest = [...stay(S[0], last, goes || odd && days_(v) & ~days_(o)), ...stay(S[1], first, comes || odd && days_(o) & ~days_(v))]; s[2] = [...new Set(goes ? [...rest.slice(0, S[0].length), ...runs, ...rest.slice(S[0].length)] : comes ? [...rest.slice(-S[1].length), ...runs, ...rest.slice(0, -S[1].length)] : [...runs, ...rest])]; s[5] = s[2].map(() => 0); s[3].push(...w[3]); if (!s[0]) [s[0], s[1]] = w;
    s[6].push(...w[6].map(l => [...l.slice(0, 3), l[3] + d, ...l.slice(4, 7), l[7].map(t => t + d)])); gone.add(comes ? a : b); busy.add(a).add(b); no(goes ? 'parts' : comes ? 'joins' : 'goes on'); notes.add(`No. ${whole.numberOf(v)} and ${whole.numberOf(o)}: one train at ${n.places[q.p].label}`);
  }
  if (gone.size) out.s = out.s.filter((_, k) => !gone.has(k)); tally.glued = (tally.glued || 0) + gone.size; console.log('one column, two trains', why); return gone.size;
}
/** A printed column is one of the timetables of one train: of those that have it, the one on whose own line most of it lies. */
function oneEach() {
  const has = new Map(); out.s.forEach((s, k) => { s[3] = [...new Set(s[3])]; for (const x of s[3]) (has.get(x) || has.set(x, []).get(x)).push(k); });
  const own = k => { const l = (drawn.webs.get(k)?.lanes || []).filter(l => !l.beyond).flatMap(l => l.nodes); return new Set((l.length ? l : whole.stopsOf(whole.services[k])).flatMap(q => [q.arr, q.dep].flatMap(t => [-3, -2, -1, 0, 1, 2, 3].map(d => key(q.p, t + d))))); };
  for (const [x, ks] of has) if (ks.length > 1) { const l = placed(x), worth = new Map(ks.map(k => { const at = own(k); return [k, l.filter(c => at.has(key(n.P[c], n.T[c]))).length + (out.s[k][3].length < 2 ? .5 : 0)]; })), best = ks.reduce((a, b) => worth.get(b) > worth.get(a) ? b : a); for (const k of ks) if (k !== best) out.s[k][3] = out.s[k][3].filter(y => y !== x); tally.shared_columns = (tally.shared_columns || 0) + 1; }
}
const atLine = new Map(); for (const l of assembly.legs) for (const g of l) for (let c = g.a; c <= g.b; c++) (atLine.get(c) || atLine.set(c, []).get(c)).push(g.z);      // the trains of every printed line, and the towns that a company has in tables of its own
const trainsAt = c => atLine.get(c < n.start[n.printed] ? c : whole.from[c - n.start[n.printed]]) || [], stationsOf = new Map();      // a summary has the towns that its cars go to as well, so it counts for a company without other tables only
for (const kind of [0, 1]) { const had = new Set(stationsOf.keys()); for (let x = 0; x < n.printed; x++) { const o = n.operator(x); if (!n.isTrain(x) || had.has(o) || (n.tables[n.tableOf[x]][5] & 3) !== kind) continue; const s = stationsOf.get(o) || stationsOf.set(o, new Set()).get(o); for (const c of placed(x)) s.add(n.P[c]); } }
// but not where it has the two cities one below the other in its table, and the other company has all the towns between them: the Atlanta & West Point does not run from Washington to Atlanta, the Southern does
const callsAt = new Map(); for (let x = 0; x < n.printed; x++) if (n.isTrain(x) && !(n.tables[n.tableOf[x]][5] & 3)) for (const c of placed(x)) { const k = n.operator(x) + '|' + n.P[c]; (callsAt.get(k) || callsAt.set(k, new Map()).get(k)).set(x, c); }
const guest = (f, host, a, b) => { if (n.miles(a, b) < 100) return false; const between = o => { const s = new Set(), at = callsAt.get(o + '|' + b); if (at) for (const [x, c] of callsAt.get(o + '|' + a) || []) if (at.has(x)) for (let i = Math.min(c, at.get(x)) + 1; i < Math.max(c, at.get(x)); i++) if (n.P[i] >= 0 && n.P[i] !== a && n.P[i] !== b) s.add(n.P[i]); return s.size; }; return !between(f) && between(host) >= 8; };
for (let turn = 0, todo = [borrowed, paged, unseen, twice, woven, across, filled, paged, glued, glued, paged]; ; turn++) {
  const list = sectionsOf(whole, true).filter(s => s.firm); whole.lines = new Timetables(whole, { sections: list.map(s => [whole.ops.indexOf(s.firm), 1, s.stops, s.services.map((v, i) => i ? v - s.services[i - 1] : v)]), colours: [] }); delete whole.track;      // whose line it is, the timetables know: each company's own stations
  dump(turn);
  show('page ' + turn); drawn = new Mirrors(whole, pairs, true).run(); drawn.repeated(); show('page ' + turn, true); let moved = 0; while (todo.length && !moved) moved = todo.shift()(); if (moved) { tally.by_the_page = (tally.by_the_page || 0) + moved; whole = load(whole); alone(); pairs = returns(whole, pairs); continue; } oneEach(); for (const t of drawn.notes) notes.add(t); out.w = []; const steps = l => l.map((v, i) => i ? v - l[i - 1] : v);
  // where two companies have both towns, it is the one whose train it is: the Capitol Limited goes from Pittsburgh to Chicago by the Baltimore & Ohio, not by the Pennsylvania
  for (const [k, w] of drawn.webs) if (whole.isTrain(whole.services[k].runs[0])) for (const l of w.lanes) { const most = new Map(); for (const q of l.nodes) most.set(q.firm, (most.get(q.firm) || 0) + 1); l.nodes.forEach((q, i) => {
    const o = l.nodes[i + 1] || l.to; if (!o || q.p < 0 || o.p < 0) return; const [a, b] = [q, o].map(q => new Set((q.cs || [q.c]).flatMap(c => trainsAt(c)))), by = [...a].filter(z => b.has(z)).flatMap(z => assembly.of[z].map(([f]) => f)); if (!by.length || by.includes(q.firm)) return;
    const f = by.sort((a, b) => (most.get(b) || 0) - (most.get(a) || 0)).find(f => stationsOf.get(f)?.has(q.p) && stationsOf.get(f).has(o.p) && !guest(f, q.firm, q.p, o.p)); if (f) { q.firm = f; tally.of_the_train = (tally.of_the_train || 0) + 1; }
  }); }
  // the number it has with the company whose line it is found to be on: the train to Seattle is 457 of the Northern Pacific, and 17 in the tables of the Union Pacific
  for (const w of drawn.webs.values()) for (const l of w.lanes) { let no = ''; for (const q of l.nodes) { if (q.op) no = q.no; if (no) q.own = no; } }
  // a branch by which another company takes the cars on is no part of the train: it is drawn as through cars
  for (const [k, w] of drawn.webs) if (whole.isTrain(whole.services[k].runs[0])) { const own = new Set(w.lanes[0]?.nodes.map(q => q.firm)); for (const l of w.lanes.slice(1)) if (!l.beyond && l.nodes.length && !l.nodes.some(q => own.has(q.firm))) { l.beyond = l.cars = true; tally.of_another_company = (tally.of_another_company || 0) + 1; } }
  // cars leave with the train they came in on the same day, and wait half a day at most: what the drawing has a day too late is put right, and what stands about longer is another train. So is a hop or two by a train of another number, hours later: from Bureau to Peoria behind the Golden State
  // What is a train of its own there for that is one on the way back as well, though the wait is shorter: from San Diego to the Super Chief
  const nos = l => new Set(l.nodes.flatMap(q => String(q.own || q.no || '').match(/[1-9]\d*/g) || [])), short = (l, main) => l.beyond && l.nodes.length < 4 && !l.nodes.some(q => whole.F[q.c] & BUS) && (l.nodes.length < 2 || nos(l).size && ![...nos(l)].some(v => main.has(v))), waited = new Set(), ends = l => l.from ? [l.from.p, l.nodes.at(-1).p] : [l.nodes[0].p, l.to.p];
  for (const back of [false, true]) for (const [k, w] of drawn.webs) if (whole.isTrain(whole.services[k].runs[0])) {
    const main = w.lanes[0] && nos(w.lanes[0]), gone = new Set(), after = l => [l, ...w.lanes.filter(o => o !== l && (o.from?.lane === l || o.to?.lane === l)).flatMap(after)];
    for (const l of w.lanes.slice(1)) {
      if (!l.nodes.length || !l.from === !l.to || gone.has(l)) continue; if (back) { if (short(l, main) && waited.has([pairs.back[k], ...ends(l).reverse()].join())) { for (const o of after(l)) gone.add(o); tally.waits_on_the_way_back = (tally.waits_on_the_way_back || 0) + 1; if (process.env.WHY) console.log('WAITS back', whole.numberOf(whole.services[k]), whole.services[k].title, ends(l).map(p => n.places[p].label).join(' > ')); } continue; }
      const [a, b] = l.from ? [l.from, l.nodes[0]] : [l.nodes.at(-1), l.to], hop = n.minutes(a.p, l.from ? a.arr : a.dep, b.p, l.from ? b.arr : b.dep), days = Math.floor((hop + 60) / DAY);
      if (days) { for (const o of after(l)) for (const q of o.nodes) { const by = l.from ? -days * DAY : days * DAY; q.arr += by; q.dep += by; } tally.another_day = (tally.another_day || 0) + 1; }
      const wait = hop - days * DAY - 1.6 * (n.miles(a.p, b.p) || 0); if (l.beyond && (wait > 420 || wait > 120 && short(l, main))) { waited.add([k, ...ends(l)].join()); for (const o of after(l)) gone.add(o); tally.waits_too_long = (tally.waits_too_long || 0) + 1; if (process.env.WHY) console.log('WAITS', Math.round(wait), whole.numberOf(whole.services[k]), whole.services[k].title, n.places[a.p].label, '>', n.places[b.p].label, l.nodes.length); }
    }
    if (gone.size) w.lanes = w.lanes.filter(l => !gone.has(l));
  }
  // a line that leaves a stop and comes back to the same one is none: a town that was read out of the heading of a table, at the minute of the one beside it
  for (const w of drawn.webs.values()) for (let l; l = w.lanes.find(l => l.from && l.from === l.to);) { const gone = new Set([l]); for (let more = true; more;) { more = false; for (const o of w.lanes) if (!gone.has(o) && (gone.has(o.from?.lane) || gone.has(o.to?.lane))) { gone.add(o); more = true; } } w.lanes = w.lanes.filter(o => !gone.has(o)); tally.back_to_the_same_stop = (tally.back_to_the_same_stop || 0) + gone.size; }
  for (const [k, w] of drawn.webs) {
    for (const { beyond, nodes: [a, b, d] } of w.lanes) if (beyond && d && a.firm !== b.firm && b.firm === d.firm) { a.firm = b.firm; a.own = b.own; }      // the table of a train that brings the passengers to the town where the branch begins
    const v = whole.services[k]; if (!w.lanes.length || w.lanes.length < 2 && v.runs.length < 2 && w.lanes[0].nodes.every(q => q.firm === whole.operator(whole.source_(q.c)))) continue; const at = new Map(), S = whole.sections(v), day = whole.days[v.runs[0]]; let c = 0; for (const l of w.lanes) for (const q of l.nodes) at.set(q, c++);
    out.w.push([k, w.lanes.map((l, i) => { const far = l.from && !l.to ? l.nodes.at(-1) : l.nodes[0], s = i && far && S.find(s => s.calls.some(q => far.cs.includes(q.c))), own = s ? whole.days[s.run] : day, firms = []; l.nodes.forEach((q, j) => { if (!j || q.firm !== l.nodes[j - 1].firm) firms.push(j, n.ops.indexOf(q.firm), q.own || ''); });
      return [(l.beyond ? 1 : 0) + (l.cars ? 2 : 0), at.get(l.from) ?? -1, at.get(l.to) ?? -1, steps(l.nodes.map(q => q.c)), steps(l.nodes.map(q => q.arr)), l.nodes.map((q, j) => l.nodes[j + 1] && waits(q.p, q.arr, q.dep, l.nodes[j + 1].p, l.nodes[j + 1].arr) ? 0 : q.dep - q.arr), firms, own === day ? -1 : own]; })]);
  }
  // what the drawing gives to another train at the one end or the other is no part of a run either, or a search would find a ride that no page shows: No. 87 of the New Haven begins in Springfield, where a train of the Boston and Maine has come in
  for (const [k, w] of drawn.webs) {
    const v = whole.services[k]; if (!whole.isTrain(v.runs[0])) continue; const on = new Set(w.lanes.flatMap(l => l.nodes.map(q => q.p))), runs = new Map(); for (const { run, calls } of whole.sections(v)) {
      const has = calls.map(c => on.has(n.P[c.c])), l = calls.slice(has.indexOf(true), has.lastIndexOf(true) + 1); if (!has.includes(true) || l.length === calls.length || !calls.some(c => n.P[c.c] >= 0 && !on.has(n.P[c.c]) && !l.includes(c))) continue; const r = sound(l) && make(l, [], v.title, null, [], true); if (r) runs.set(run, r.id); }
    if (runs.size) { out.s[k][2] = out.s[k][2].map(r => runs.get(r) ?? r); tally.shortened = (tally.shortened || 0) + runs.size; }
  }
  break;
}
fs.writeFileSync(new URL('../work/branches.txt', import.meta.url), [...notes].join('\n') + '\n');

// connections: listed on the page of the train that makes them, not on that of the train it meets
const meets = new Map(), told = (name, way, other, p) => { const l = meets.get(name) || meets.set(name, []).get(name); if (name !== other && !l.some(v => v[0] === way && v[1] === other && v[2] === p)) l.push([way, other, p]); };
{
  const folds = whole.titles.filter(Boolean).map(name => [name, whole.named(name).map(([, f]) => f)]), then = new Map();
  for (const [name, fs_] of folds) for (const f of fs_) for (const s of f.sections) s.calls.forEach((k, i) => { const v = key(n.P[k.c], k.t); (then.get(v) || then.set(v, []).get(v)).push([name, s, i]); });
  for (const [name, fs_] of folds) for (const f of fs_) for (const l of f.links) for (const [other, s, i] of then.get(key(l.place, l.t)) || []) if (other !== name && s.calls.some((k, j) => n.P[k.c] === l.where && (l.kind === 'to' ? j < i : j > i))) told(other, l.kind === 'to' ? 'from' : 'for', name, l.where);
  const file = new URL('../work/connections.json', import.meta.url), id = new Map(n.places.map(p => [p.label, p.id])); if (fs.existsSync(file)) for (const [name, way, other, town] of JSON.parse(fs.readFileSync(file))) if (id.has(town)) told(name, way, other, id.get(town));
}
// what the site needs of the services: name, way, runs, printed tables, and the one that comes back (-1: none, and below that one that is the return of another as well)
const longer = within(whole, pairs), site = { ...out, s: out.s.map(([title, way, runs, tables], k) => { const b = pairs.own[k] ? pairs.back[k] : longer[k] >= 0 ? longer[k] : pairs.back[k]; return [title, way, runs, tables, b < 0 ? -1 : pairs.own[k] ? b : -2 - b]; }) }; tally.back_in_a_longer_trip = longer.filter(k => k >= 0).length;
fs.writeFileSync(new URL('../work/runs0.json', import.meta.url), JSON.stringify(site));      // tools/share_runs.mjs goes on from here
fs.writeFileSync(new URL('connections.json', data), JSON.stringify(Object.fromEntries(meets)));
console.log({ services: out.s.length, runs: out.s.reduce((k, v) => k + v[2].length, 0), read_from_one_table: out.s.filter(v => v[2].length === 1 && v[2][0] < n.printed).length, tables: n.printed, without: [...owner].filter((v, x) => v < 0 && !n.apart_.has(x)).length, connections_of_buses: n.apart_.size, ...tally, connections: [...meets.values()].flat().length, seconds: (Date.now() - t_) / 1000 });

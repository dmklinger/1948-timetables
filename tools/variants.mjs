// Nothing that was read gets lost. What tools/join_runs.mjs and tools/trips.mjs make of the printed columns is a train or bus for all days that it runs; a column for other days, or with other minutes, is then no part of any. Here it gets a page of its own.
const DAY = 1440, mod = t => ((t % DAY) + DAY) % DAY, key = (p, t) => p * DAY + mod(t);
/** Can one vehicle do this? Not out and back, not at a crawl, no town twice, no change of bus companies, no more than three hours lost from one table to the next. */
export function sound_(n) {
  const placed = x => { const l = []; for (let c = n.start[x]; c < n.start[x + 1]; c++) if (n.P[c] >= 0) l.push(c); return l; };
  const marks = new Map(), at_ = x => { if (!marks.has(x)) marks.set(x, new Set(placed(x).map(c => key(n.P[c], n.T[c])))); return marks.get(x); }, loose = (x, y) => x !== y && n.operator(x) !== n.operator(y) && ![...at_(x)].some(k => at_(y).has(k));
  return function sound(calls, round = false) {
    const v = calls.filter(k => n.P[k.c] >= 0), a = n.P[v[0]?.c], b = n.P[v.at(-1)?.c]; if (v.length < 2 || a === b) return false;
    let way = 0; v.forEach((k, i) => { if (i) way += n.miles(n.P[v[i - 1].c], n.P[k.c]) || 0; }); const far = n.miles(a, b), hours = (v.at(-1).t - v[0].t) / 60; if (!round && (way > 2.1 * far + 30 || hours > 20 && far / hours < 12)) return false;
    if (v.some((k, i) => i && k.t < v[i - 1].t - 62)) return false;      // the clock runs back
    const at = new Map(); if (v.some((k, i) => { const p = n.P[k.c], e = at.get(p); at.set(p, i); return e !== undefined && v.slice(e, i).some(o => n.miles(n.P[o.c], p) > 25); })) return false;
    if (!n.isTrain(v[0].x) && v.some((k, i) => i && loose(v[i - 1].x, k.x))) return false;
    return !v.some((k, i) => { if (!i || k.x === v[i - 1].x) return false; const o = v[i - 1], p = n.P[o.c], q = n.P[k.c], t = n.minutes(p, o.t, q, k.t); return p !== q && t > 180 + 60 * n.miles(p, q) / 14; });
  };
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
  // and the train of the week does not run on the Sundays that have one of their own: it had these days from a stop or two that only the column of the Sunday has
  for (const { of, days, l, x } of made) if (of && l.length === calls(x).length) for (const r of of.runs) {
    const i = r - n.printed; if (i < 0 || !(n.dayList[site.dy[i]][1] & days)) continue; let c = 0, own = 0; for (const d of site.c[i]) { c += d; if (mask(n.tripOf[c]) & days) own++; } const rest = n.dayList[site.dy[i]][1] & ~days, label = n.dayList.findIndex(d => d[1] === rest); if (rest && label >= 0 && 2 * own < site.c[i].length) { site.dy[i] = label; count.days_of_the_week = (count.days_of_the_week || 0) + 1; }
  }
  // the way back: the variant of the train that comes back, for the same days, and else that train itself
  const by = new Map(); for (const m of made) if (m.of) { const k = m.of.id; (by.get(k) || by.set(k, []).get(k)).push(m); } const done = new Set();
  for (const m of made) { if (!m.of || m.of.back < 0 || done.has(m.v)) continue; const ends = l => [n.P[l[0].c], n.P[l.at(-1).c]], [a, b] = ends(m.l), o = (by.get(m.of.back) || []).filter(o => !done.has(o.v) && o.days & m.days).sort((p, q) => { const near = o => { const [c, d] = ends(o.l); return (n.miles(a, d) || 0) + (n.miles(b, c) || 0); }; return near(p) - near(q); })[0]; if (o) { site.s[m.v][4] = o.v; site.s[o.v][4] = m.v; done.add(m.v).add(o.v); } else site.s[m.v][4] = -2 - m.of.back; }
  return { count, made: new Set(made.map(m => m.v)) };
}

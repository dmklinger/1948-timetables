p='tools/join_runs.mjs'; s=open(p,encoding='utf8',newline='').read()
def sub(a,b):
    global s; assert s.count(a)==1,(s.count(a),a[:60]); s=s.replace(a,b)
sub("function make(calls, trips, title, meet, mates = [], sure = false) {","function make(calls, trips, title, meet, mates = [], sure = false, only = 0) {      // only: the days (a mask) that it is for, where that is not what its tables say together")
sub("days = common(given); if (!days) return null;\n  const r","days = only || common(given); if (!days) return null;\n  const r")
sub("  if (used.length === 1 && calls.every(k => k.x === used[0])","  if (!only && used.length === 1 && calls.every(k => k.x === used[0])")
sub("const label = given.length ?","const label = only ? n.dayList.findIndex(v => v[1] === only) : given.length ?")
sub("function piece(l, tables = []) {","function piece(l, tables = [], only = 0) {")
sub("let r = make(l, [], '', null); if (!r","let r = make(l, [], '', null, [], false, only); if (!r")
a=s.index("/** Nothing that was read gets lost: three towns"); b=s.index("/**\n * A line that lies within that of another train of the company, minute for minute")
s=s[:a]+r'''/**
 * Nothing that was read gets lost: three towns or more in a row of a printed column that no page has at those minutes are a train or bus of their own, and so is the whole column where that is most of it: 512-514 from Duluth to Chicago comes back as 511.
 * So are those that a page has, but not on all days that the column is for: a train of the week that leaves eight minutes later on Sundays, or that goes only half its way then, is on Sundays a train of its own. A column with nothing but two towns counts as well. -> how many there were
 */
function unseen() {
  const on = new Map(), ALL = 127, put = (p, m, ...ts) => { for (const t of ts) for (let d = -3; d <= 3; d++) { const k = key(p, t + d); on.set(k, (on.get(k) || 0) | m); } }, towns = l => new Set(l.map(k => n.P[k.c])).size, left = []; let n_ = 0, days_ = 0; const mask_ = x => whole.dayList[whole.days[x]][1];
  // the days of a stop are those of the runs that have it; what only the drawing has goes by the days of the train
  for (const v of whole.services) { for (const x of v.runs) for (let c = whole.start[x]; c < whole.start[x + 1]; c++) if (whole.P[c] >= 0) put(whole.P[c], mask_(x), whole.T[c]); const lanes = drawn.webs.get(v.id)?.lanes; if (lanes?.some(l => l.nodes.length)) for (const q of lanes.flatMap(l => [l.from, ...l.nodes, l.to]).filter(Boolean)) put(q.p, mask_(v.runs[0]), q.arr, q.dep); }
  const miss = (x, c, any) => { const m = on.get(key(n.P[c], n.T[c])); return m === undefined ? ALL : any ? 0 : mask(x) & ~m; };      // the days on which nothing has this stop
  const gaps = (x, any) => { const l = placed(x).filter(c => n.places[n.P[c]].lat !== undefined).map(c => ({ c, t: n.T[c], x })), off = k => miss(x, k.c, any), least = Math.min(2, towns(l) - 1), out = []; for (let i = 0; i < l.length; i++) { if (!off(l[i])) continue; let j = i; for (let k = i + 1; k < l.length && towns(l.slice(j + 1, k + 1).filter(k => !off(k))) < 2; k++) if (off(l[k])) j = k; const part = l.slice(i, j + 1), bad = part.filter(off); if (towns(bad) > least) out.push([part, 2 * (j - i + 1) > l.length ? l : l.slice(Math.max(0, i - 1), j + 2), bad.reduce((m, k) => m & off(k), ALL)]); i = j; } return out; };
  for (const any of [true, false]) {      // first what no page has at all, then what is there on other days only
    left.length = 0; for (let x = 0; x < n.printed; x++) if (n.conf[x] < 2 && !n.apart_.has(x) && (any || n.dayName(x) !== 'Not given' && !(n.tables[n.tableOf[x]][5] & 3))) for (const [part] of gaps(x, any)) left.push([part.length, x]);
    for (const x of new Set(left.sort((a, b) => b[0] - a[0]).map(([, x]) => x))) for (const [part, go, days] of gaps(x, any)) for (const l of sound(go) ? [go] : sound(part) ? [part] : []) { const only = any || !days || days === mask(x) || !n.dayList.some(d => d[1] === days) ? 0 : days; if (!piece(l, [], only)) continue; for (const k of l) put(n.P[k.c], only || mask(x) || ALL, k.t); any ? n_++ : days_++; }
  }
  tally.on_no_page = (tally.on_no_page || 0) + n_; tally.on_other_days = (tally.on_other_days || 0) + days_; return n_ + days_;
}
'''+s[b:]
sub("filled, paged, glued, glued, paged]","filled, paged, glued, glued, paged, unseen, paged]")
open(p,'w',encoding='utf8',newline='').write(s)

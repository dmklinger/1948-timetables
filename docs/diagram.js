// Draws a train or bus with D3 as a line with its stops: the lines on the left, one timetable for all of it on the right, each branch under a heading of its own. One that does not branch is one line.
// Left of the line stand the timetables it is in, as brackets, and right of it, before the names of the stops, what it runs as: its own numbers, the other trips its cars are a part of, and the buses that take its passengers on. The same drawing is used everywhere: on the page of a train, in an opened row of a board, for a leg of a route, and for a printed table.
import { order, hop, other, elapsed, strip, proper, railed } from './network.js?v=9e45d37f';
import { net, tables, places, esc, href, clock, dayMark, doubtAt, stopLink, station, stopNotes, brief, swatch, byNote, coachName, lineHref, callName, span, drawing, onWidth, firmKey, keyLight, fullName } from './ui.js?v=9e45d37f';
import { brackets } from './brackets.js?v=9e45d37f';
import { lettered } from './letters.js?v=9e45d37f';

const STOPS = 184, TABLE = 510;      // the room that the list of stops needs on a phone, and on a wide screen
const GAP = 20, LEFT = 9;      // between two columns of the lines, and before the first
const FERRY = '#5bb4e5';        // light blue, for a ferry is no railroad's
const FEW = 24;                // a drawing with more stops than this shows the main ones first
const UNLISTED = ' <abbr title="The guide has no list of the cars of this train">?</abbr>';

const waiting = new Map(); let count = 0;
/** A place in the page for a drawing; draw() fills it. web: Network.diagram, passing or drawRun. part: { from, to } shows only the stops between two lines of a run, { on } only those stops, and the days count from there. That of a board (web.board) has headings without letters, and what it runs as leads to the page of the train too. */
export const canvas = (web, part = null) => { const k = String(++count); waiting.set(k, [web, part]); return `<div class="web" data-web="${k}"></div>`; };
export function draw(root) {
  for (const el of root.querySelectorAll('[data-web]:empty')) { const [web, part] = waiting.get(el.dataset.web) || []; waiting.delete(el.dataset.web); if (web) drawing().then(d3 => paint(d3, el, web, part)).catch(e => { console.error(e); el.innerHTML = '<p class="sub">The diagram could not be loaded. Reload the page to try again.</p>'; }); }
}

function paint(d3, el, web, part) {
  const { lanes, ways, nodes } = web, forked = lanes.length > 1, bare_ = lanes.filter(l => !l.nodes.length), { short, bus, theirs, aside, ends, parts: parts_, told: begun, passing, names: letters, holds, marks, still } = lettered(net, web), name = q => q.p >= 0 ? places[q.p].name : net.stopName(q.c), label = q => net.stopName(q.c), all = order(web).filter(r => forked || !r.head || r.lane.go && !bus).flatMap(r => r.q ? net.halts(r.q).map(h => ({ ...r, h, more: h.c !== r.q.c })) : [r]).flatMap((r, i, l) => { if (!r.q || l[i + 1]?.q === r.q) return [r]; const s = r.lane.nodes, b = s[s.indexOf(r.q) + 1]; return b && !b.by ? [r, ...net.unplaced(r.q, b).map(v => ({ lane: r.lane, off: v, a: r.q, b }))] : [r]; }), ink = o => tables.ink(o);
  const simple = !!web.board, inside = q => !part || (part.on ? part.on.has(q) : q.e >= part.from && q.i <= part.to), itself = proper(web), base = (part ? nodes.find(inside) : itself[0]).arr, joint = new Set(lanes.flatMap(l => [l.from, l.to]).filter(Boolean));
  const has = ways.map(w => { const s = new Set(w), m = new Map(); for (const q of w) { const v = m.get(q.lane) || [q.u, q.v]; m.set(q.lane, [Math.min(v[0], q.u), Math.max(v[1], q.v)]); } return q => s.has(q) || m.has(q.lane) && q.u >= m.get(q.lane)[0] && q.v <= m.get(q.lane)[1]; });
  // the timetables along each line, and the stops where one begins or ends
  const spans = lanes.flatMap(l => { const s = strip(l), all = l.others || [], own = s.filter((q, h) => [h, h + 1].some(h => h > 0 && h < s.length && !all.some(o => h >= o.a && h <= o.z))); return tables.largest([...(!all.length || own.length > 1 ? tables.beside(web.of, l, q => inside(q) && (!all.length || own.includes(q))) : []), ...all.flatMap(o => tables.beside(o.v, l, q => inside(q) && s.slice(o.a - 1, o.z + 1).includes(q)))], l, inside); }), starts = new Set(spans.flatMap(o => [o.nodes[Math.floor(o.from)], o.nodes[Math.ceil(o.to)]]));
  // what it runs as, stretch by stretch
  const runs = [...net.runsAs(web), ...net.coaches(web)], begin = new Set(), end = new Set(); for (const o of runs) { begin.add(o.nodes[0]); end.add(o.nodes.at(-1)); } for (const o of runs) for (const q of [o.nodes[0], o.nodes.at(-1)]) starts.add(q);
  for (const l of lanes) strip(l).forEach((q, i, s) => { const by = k => !!(s[k] && (s[k].lane === l ? s[k].by : l.by)); if (i && i < s.length - 1 && by(i) !== by(i + 1)) starts.add(q); });      // where a ferry comes in or leaves
  // a letter has one colour wherever it stands: of the train itself, or of the branch
  const tint = k => ink((lanes.find(l => l !== lanes[0] && holds(l, k))?.nodes || itself)[0].firm);
  const tags = (l, keys = parts_.get(l).map(o => o.key)) => keys.map(k => `<b class="tag" style="background:${tint(k)}">${letters.get(k)}</b>`), tag = (l, keys) => tags(l, keys).join(' '), onward = (l, { keys, to }) => `${tag(l, keys)} <span class="opt">${keys.length > 1 ? 'continue' : 'continues'}${to ? ' to ' + esc(label(to)) : ''}</span>`;
  // [letters, what they do, how], all that do the same in one: B C join, D E start here
  const DO = { join: ['joins', 'join'], split: ['splits off', 'split off'], on: ['goes on from here', 'go on from here'], start: ['starts here', 'start here'], end: ['ends here', 'end here'], from: ['comes from', 'come from'], to: ['goes on to', 'go on to'] };
  const told = l => { const m = new Map(); for (const [t, does, by = ''] of l) { const k = does + by, o = m.get(k) || m.set(k, [[], does, by]).get(k); o[0].push(...t); } return [...m.values()].map(([t, does, by]) => `${t.join(' ')} ${DO[does][+(t.length > 1)]}${by && (does === 'from' || does === 'to' ? ' ' : ', ') + by}`); };
  const noted = q => (marks.get(q) || []).map(m => [tags(null, [m.key]), m.does, m.place === null ? '' : esc(places[m.place].label)]); for (const q of marks.keys()) starts.add(q);
  // at first the ends, the junctions, the changes of company and of timetable, and the bigger towns between
  const own = nodes.filter(inside), main = own.length <= FEW ? new Set(own) : new Set(lanes.flatMap(l => net.mainStops(l.nodes.filter(inside), q => joint.has(q) || q.op || starts.has(q), ...(!forked ? [14, 8] : theirs(l) ? [4, 0] : web.stem.some(q => q.lane === l) ? [12, 7] : [4, 2]))));
  // a bus cannot be split: where lines meet, passengers change
  const also = q => bare_.flatMap(l => l.from === q ? [`${l.to.lane === lanes[0] ? 'also joins' : 'goes on'} at ${esc(name(l.to))}${l.by ? ', ' + byNote(l) : ''}`] : l.to === q ? [`${l.from.lane === lanes[0] ? 'also splits off' : 'comes'} at ${esc(name(l.from))}${l.by ? ', ' + byNote(l) : ''}`] : []), full_ = lanes.filter(l => l.nodes.length);
  const events = q => simple ? also(q) : bus ? [...full_.filter(l => l.to === q).map(l => `${tag(l)} connects here`), ...full_.filter(l => l.from === q).map(l => `change here for ${tag(l)}`)] : [...told([...full_.filter(l => l.to === q && !l.by).map(l => [tags(l, still(l, l.nodes.at(-1)).keys), 'join']), ...full_.filter(l => l.from === q && !l.nodes[0].by).map(l => [tags(l), theirs(l) ? 'on' : 'split'])]), ...also(q), ...told(noted(q))];
  const title = l => {
    if (simple && l === lanes[0]) return `${label(whole ? l.nodes[0] : l.nodes.find(inside))} to ${label(l.nodes.at(-1))}`;
    if (aside(l)) return `${{ bus: 'Bus', ferry: 'Ferry', steamer: 'Steamer', connection: 'Connection' }[aside(l)]} from ${l.from ? name(l.from) : label(l.nodes[0])} to ${l.to ? name(l.to) : label(l.nodes.at(-1))}`; const [a, b] = ends(l); if (!bus && theirs(l) && (l.from || l.to)) return l.from ? `On from ${name(l.from)} to ${label(b)}` : `From ${label(a)} to ${name(l.to)}`;
    return l.from && l.to ? `${name(l.from)} to ${name(l.to)} by way of ${name(l.nodes[l.nodes.length >> 1])}` : l.from ? bus ? `Change at ${name(l.from)} for ${label(b)}` : `Splits off at ${name(l.from)} for ${label(b)}` : l.to ? `From ${label(a)}, ${bus ? 'connects' : 'joins'} at ${name(l.to)}` : `${label(a)} to ${label(b)}`;
  };
  const whose = ([a, b]) => a.lane === b.lane || b.lane.from !== a ? a.firm : b.firm, wet = by => by === 'ferry' || by === 'steamer', tone = e => wet(e[2]) ? FERRY : ink(whose(e)), thick = ([a, b, off]) => !off && !other(a, b) && !(bus && hop(a, b).lane.beyond), mine = new Set(lanes.flatMap(l => d3.pairs(strip(l)).filter(([a, b]) => thick([a, b, b.lane === l ? b.by : l.by])).flat()));

  /* the frame: what to follow, how much to show, and the companies, the one with the longest way first */
  const root = d3.select(el).html(''), bar = root.append('div').attr('class', 'bar'); let way = -1, again = false, full = main.size === own.length, whole = !part || own.length === nodes.length;
  const rides = ways.flatMap((w, i) => { const r = bus ? w : railed(w); return !bus && w.some(q => aside(q.lane)) ? [] : [[i, `${label(r[0])} to ${label(r.at(-1))}`]]; }); if (forked && !simple && rides.length > 1) { const sel = bar.append('label').text('Follow ').append('select').on('change', e => { way = +e.target.value; show(); }); sel.selectAll('option').data([['-1', bus ? 'All buses' : 'The whole train'], ...rides]).join('option').attr('value', d => d[0]).text(d => d[1]); }
  const button = (words, flip) => { const b = bar.append('button').attr('type', 'button').attr('class', 'more').text(words()).on('click', () => { flip(); if (again) return; b.text(words()); show(); }); };
  if (!full) button(() => full ? 'Show the main stops' : `Show all ${own.length} stops`, () => { full = !full; }); if (!whole) button(() => whole ? 'Show only this part' : 'Show the whole trip', () => { whole = !whole; });
  // the trip by itself is another drawing, with main stops of its own
  const v = !part && web.of, by_itself = v && web === net.alone(v); if (v && (by_itself ? net.shown(v) !== web : web === net.shown(v) && web !== net.alone(v))) button(() => `${by_itself ? 'Show' : 'Hide'} ${bus ? 'connections' : 'through trains'}`, () => { again = true; paint(d3, el, by_itself ? net.shown(v) : net.alone(v), part); el.querySelector('.bar button:last-of-type')?.focus(); });
  if (!bar.node().childNodes.length) bar.remove();
  const miles = new Map(); for (const l of lanes) l.nodes.forEach((q, i) => inside(q) && miles.set(q.firm, (miles.get(q.firm) || 0) + 1 + (i ? net.miles(l.nodes[i - 1].p, q.p) || 0 : 0))); const firms = [...miles].sort((a, b) => b[1] - a[1]).map(d => d[0]);
  if (firms.length > 1) keyLight(root.append('div').html(firmKey(firms)).node(), only);
  const box = root.append('div').attr('class', 'sheet'), index = box.append('nav').attr('class', 'index').attr('aria-label', 'Timetables of this train'), svg = box.append('svg').attr('aria-hidden', 'true'), table = box.append('table'), says = box.append('b').attr('class', 'as').attr('aria-hidden', 'true').text('Runs as'), parts = box.append('nav').attr('class', 'index right').attr('aria-label', 'What it runs as'), rest = root.append('div');
  table.append('thead').html('<tr><th scope="col">Stop</th><th scope="col" class="tm">Arrives</th><th scope="col" class="tm">Departs</th><th scope="col" class="el">Elapsed</th></tr>'); const body = table.append('tbody');
  const way_ = ([, , off]) => off, meets_ = ([a, b]) => bus && a.lane !== b.lane, dotted = e => !!way_(e) || meets_(e) || bus && hop(e[0], e[1]).lane.beyond && !hop(e[0], e[1]).lane.train;      // what is not the train or the bus itself: a ferry, a bus from a train, the way to another bus
  // the key: only what goes by ferry or bus is dotted, every train is a full line, that of this page the thick one
  const kinds = new Set(lanes.flatMap(l => [...l.nodes.map(q => q.by), l.by]).filter(Boolean)), more_ = lanes.some(l => l.others?.length), stroke = (w, ink, dots) => `<svg width="34" height="10" aria-hidden="true"><path d="M3 5H31" fill="none" stroke="${ink}" stroke-width="${w}"${dots ? ' stroke-dasharray=".1 7" stroke-linecap="round"' : ''}/></svg>`;
  const key = [more_ && [stroke(6, '#000'), bus ? 'This bus' : 'This train'], more_ && [stroke(2.5, '#000'), bus ? lanes.some(l => l.train) ? 'The train it meets' : 'Another bus' : 'Goes on as, or has through cars of'], kinds.has('ferry') && [stroke(4, FERRY, true), 'Ferry'], kinds.has('steamer') && [stroke(4, FERRY, true), 'Steamer'], bus && forked && [stroke(4, '#000', true), 'Change here'], !bus && kinds.has('bus') && [stroke(4, '#000', true), 'Connecting bus'], kinds.has('connection') && [stroke(4, '#000', true), 'Another train or the subway']].filter(Boolean);
  if (key.length) root.insert('ul', '.sheet').attr('class', 'strokes').attr('aria-label', 'Key').html(key.map(([a, b]) => `<li>${a} ${b}</li>`).join(''));
  if (lanes.some(l => l.go?.some(g => !g[2]))) root.append('p').attr('class', 'sub').html(`${UNLISTED} The guide has no list of the cars of this train: only its timetable shows that they go through.`);
  if (short.length) root.append('p').attr('class', 'sub').text(`Also had cars for a part of the way: ${short.sort((a, b) => places[a[0]].label < places[b[0]].label ? -1 : 1).map(([a, b]) => `${places[a].label} to ${places[b].label}`).join('; ')}.`);
  if (bus && lanes.some(l => l.beyond && !l.train)) root.append('p').attr('class', 'sub').text('A dotted line is a timed transfer to another bus. The guide does not say whether the bus waited for it.');

  // a long way without a stop is drawn longer
  const bare = new Map(); for (const l of lanes) d3.pairs(l.nodes).forEach(([a, b]) => { const m = net.miles(a.p, b.p); if (m >= 60) bare.set(b, Math.min(72, Math.round((m - 40) / 5))); });
  const extra = r => full && r.q && !r.more && way < 0 && bare.get(r.q) || 0, middle = (r, el) => el.offsetTop + extra(r) + (el.offsetHeight - extra(r)) / 2;      // the room above a stop is none of its line: whatever stands beside a stop, a dot or a bracket, is measured by this
  let since = null; const cells = r => {
    if (r.off) return `<td>${esc(net.stopName(r.off.c))}${stopNotes(net.F[r.off.c])}</td><td class="tm"></td><td class="tm">${clock(r.off.t)}${dayMark(r.off.t, base)}</td><td class="el"></td>`;      // a stop on no map, between two towns: without a dot of its own
    if (r.head && simple) return `<td colspan="4"><span class="opt">${esc(r.again ? `On to ${label(r.lane.nodes.at(-1))}` : title(r.lane))}</span></td>`;
    if (r.head) return `<td colspan="4">${r.again ? onward(r.lane, still(r.lane, r.again)) : aside(r.lane) ? `<span class="opt">${esc(title(r.lane))}</span>` : d3.groups(begun.get(r.lane), o => o.key === r.lane || `${o.a} ${o.b}`).map(([, [o, ...more]]) => `<div>${tag(r.lane, [o, ...more].map(o => o.key))} ${o.key === r.lane ? esc(title(r.lane)) : `${esc(places[o.a].label)} to ${esc(places[o.b].label)}${o.sure ? '' : UNLISTED} <span class="opt">through cars</span>`}</div>`).join('') + (p => p.keys.length ? `<div class="on">${onward(r.lane, p)}</div>` : '')(passing(r.lane))}</td>`;
    const { q, h, more } = r, last = q === q.lane.nodes.at(-1) && !q.lane.to && !(more && h.dep > q.dep), where = station(h.c), here = way < 0 && !more ? events(q) : [], took = more ? 0 : since(q), odd = q.odd && !more;
    const comes = h.arr !== null && (last || h.dep !== h.arr), goes = h.dep !== null && !last, time = (t, shown) => `<td class="tm${last || h.dep === null ? ' end' : ''}">${shown ? clock(t) + dayMark(t, base) + (last || goes && t === h.dep ? doubtAt(h.c, odd) : '') : ''}</td>`;      // a station of its own in the same town has a line of its own
    return `<td>${stopLink(h.c)}${where ? ' ' + where : ''}${stopNotes(net.F[h.c])}${more ? '' : q.by && !q.coach && !aside(q.lane) ? ` <span class="opt">${byNote(q)}</span>` : ''}${here.length ? ` <span class="opt here">${here.join(', ')}</span>` : ''}</td>${time(h.arr, comes)}${time(h.dep, goes)}<td class="el">${took && !q.odd ? span(took) : ''}</td>`;
  };

  function show() {
    since = elapsed(part && !whole ? nodes.find(inside) : itself[0]);
    const see = q => (whole || inside(q)) && (full || main.has(q) || !inside(q)) && (way < 0 || has[way](q)), list = all.filter(r => r.q ? see(r.q) : r.off ? full && see(r.a) && see(r.b) : way < 0 && (whole || (r.again ? inside(r.again) : r.lane.nodes.some(inside)))), shown = new Set(list.filter(r => r.q).map(r => r.q));
    const rows = body.selectAll('tr').data(list).join('tr').attr('class', r => r.off ? 'small_' : r.head ? r.again ? 'again' : 'head' : [joint.has(r.q) && 'joint_', !inside(r.q) && 'off'].filter(Boolean).join(' ') || null).html(cells);
    // each lane goes into the first column that is free beside its rows
    rows.each(function (r) { const e = extra(r); for (const td of this.cells) td.style.paddingTop = e ? e + 1 + 'px' : ''; });
    const at = new Map(); rows.each(function (r) { if (r.q && !r.more) at.set(r.q, middle(r, this)); });
    const edges = [], put = (a, b, off) => { if (at.has(a) && at.has(b)) edges.push([a, b, off]); }, free = [];
    for (const l of lanes) {
      const v = l.nodes.filter(q => shown.has(q)), ys = [...v, l.from, l.to].filter(q => at.has(q)).map(q => at.get(q)); if (!v.length) { if (!l.nodes.length) put(l.from, l.to, l.by || 'bus'); continue; }
      const top = Math.min(...ys), foot = Math.max(...ys); l.col = l === lanes[0] ? 0 : 1; while ((free[l.col] || []).some(([a, b]) => top < b && foot > a)) l.col++; (free[l.col] ||= []).push([top, foot]);
      if (l.from) put(l.from, v[0], v[0].by); d3.pairs(v).forEach(([a, b]) => put(a, b, b.by)); if (l.to) put(v.at(-1), l.to, l.by);
    }
    const cols = Math.max(0, ...lanes.map(l => l.col || 0)), wide = LEFT * 2 + cols * GAP, x = q => LEFT + q.lane.col * GAP; const put_ = () => { table.style('margin-left', room + wide + more + 8 + 'px'); svg.style('left', room + 'px'); for (const s of [says, parts]) s.style('left', room + wide + 4 + 'px'); };
    room = more = 0; put_(); for (let k = 0; k < 9; k++) { const m = Math.max(more, as(wide + 8)), r = Math.max(room, beside(wide + 8 + m)); if (m === more && r === room) break; more = m; room = r; put_(); }      // names wrap in the room that is left and move the stops, so that the brackets are drawn anew until nothing moves: the room only grows, or it would go back and forth
    left();
    const y = lines(), dots = list.filter(r => r.q), goes_on = new Set(edges.filter(([a, b]) => a.lane === b.lane).map(([a]) => a));      // again: the names may have wrapped
    svg.attr('width', wide).attr('height', table.node().offsetHeight);
    const bend = (x0, y0, x1, y1) => `C${x0},${(y0 + y1) / 2} ${x1},${(y0 + y1) / 2} ${x1},${y1}`, path = ([a, b]) => {
      const xa = x(a), xb = x(b), [first, , ya] = y.get(a), [yb, , last] = y.get(b), down = yb >= ya ? 1 : -1, h = Math.min(30, Math.abs(yb - ya)) * down; if (xa === xb) return `M${xa},${first}V${goes_on.has(b) || a.lane !== b.lane ? yb : last}`;
      return xb > xa ? `M${xa},${ya}${bend(xa, ya, xb, ya + h)}V${yb}` : `M${xa},${ya}V${yb - h}${bend(xa, yb - h, xb, yb)}`;      // the branch keeps to its own column
    };
    const stub = ({ lane: { nodes: [a, b], to, by } }) => !bus && (b ? dotted([a, b, b.by]) : !!to && dotted([a, to, by])), heads = []; rows.each(function (r) { if (r.head && !r.again && r.lane.nodes.some(q => shown.has(q))) this.querySelectorAll('div:not(.on) > .tag:first-child').forEach((t, i) => { const o = t.getBoundingClientRect(); heads.push({ lane: r.lane, first: !i, name: t.textContent, ink: t.style.backgroundColor, y: o.top + o.height / 2 - table.node().getBoundingClientRect().top }); }); });
    svg.selectAll('line').data(heads.filter(h => h.first && !h.lane.from)).join('line').attr('x1', x).attr('x2', x).attr('y1', h => h.y).attr('y2', h => y.get(h.lane.nodes.find(q => shown.has(q)))[0]).attr('stroke', h => wet((h.lane.nodes[1] || h.lane).by) ? FERRY : ink(h.lane.nodes[0].firm)).attr('stroke-width', h => stub(h) ? 4 : mine.has(h.lane.nodes[0]) ? 6 : 2.5).attr('stroke-dasharray', h => stub(h) ? '.1 7' : null).attr('stroke-linecap', h => stub(h) ? 'round' : null);
    const within = [...new Set(dots.filter(r => r.more && r.lane.coach).map(r => r.q))]; svg.selectAll('path.within').data(within).join('path').attr('class', 'within').attr('d', q => `M${x(q)},${y.get(q)[0]}V${y.get(q)[2]}`).attr('fill', 'none').attr('stroke', q => ink(q.firm)).attr('stroke-width', 4).attr('stroke-dasharray', '.1 7').attr('stroke-linecap', 'round');
    const line = svg.selectAll('path:not(.within)').data(edges).join('path').attr('d', path).attr('fill', 'none').attr('stroke-dasharray', e => dotted(e) ? '.1 7' : null).attr('stroke-linecap', e => dotted(e) ? 'round' : null).attr('stroke', tone).attr('stroke-width', e => thick(e) ? 6 : dotted(e) ? 4 : 2.5);
    const ashore = new Set(lanes.flatMap(l => l.nodes.length + !!l.from + !!l.to < 2 ? l.nodes : d3.pairs(strip(l)).filter(([, b]) => !wet(b.lane === l ? b.by : l.by)).flat()));      // the stops that a train or bus calls at; those that only the ferry goes to are blue as it is
    const meets = r => !r.more && joint.has(r.q), dot = svg.selectAll('circle.stop').data(dots).join('circle').attr('class', 'stop').attr('cx', r => x(r.q)).attr('cy', r => y.get(r).at(0)).attr('r', r => meets(r) ? 5.5 : 4).attr('fill', r => meets(r) ? '#fff' : ashore.has(r.q) ? ink(r.q.firm) : FERRY).attr('stroke', '#000').attr('stroke-width', r => meets(r) ? 2 : 0).raise();
    svg.selectAll('g').data(heads).join(e => { const g = e.append('g'); g.append('circle').attr('class', 'letter').attr('r', 8); g.append('text').attr('text-anchor', 'middle').attr('dy', '.36em').attr('fill', '#fff').attr('font-size', 11).attr('font-weight', 700); return g; }).attr('transform', h => `translate(${x(h)},${h.y})`).raise().each(function (h) { const g = d3.select(this); g.select('circle').attr('fill', h.ink); g.select('text').text(h.name); });
    // pointing at a stop shows what runs through it, pointing at a bracket the stops it stands for: the others fade. on: one or more groups of stops, each a test; own: which of the lines between two stops keep their colour, where that is not all those between two such stops
    light = (on, own = e => on.some(f => f(e[0]) && f(e[1]))) => {
      const near = q => !on || on.some(f => f(q)), part = l => l.nodes.some(q => shown.has(q) && near(q)), faint = h => part(h.lane) ? 1 : .2;
      line.attr('stroke', e => !on || own(e) ? tone(e) : '#ddd'); dot.attr('opacity', r => near(r.q) ? 1 : .25); svg.selectAll('line').attr('opacity', faint); svg.selectAll('g').attr('opacity', faint); rows.classed('dim', r => r.q ? !near(r.q) : !part(r.lane));
    };
    if (forked) rows.on('pointerenter', (e, r) => { if (!r.q || way >= 0) return; const on = has.filter(f => f(r.q)); if (on.length) light(on); }).on('pointerleave', () => light(null));
  }
  const lit = o => light(o && [q => o.on.has(q)]);
  /** Fades all but the stretches of one company, for the key: its lines, the stops on them and the brackets that stand beside them. null: nothing is faded any more. */
  function only(firm) {
    const on = new Set(); if (firm) for (const l of lanes) d3.pairs([l.from, ...l.nodes, l.to].filter(Boolean)).forEach(e => { if (whose(e) === firm) for (const q of e) on.add(q); });
    light(firm && [q => on.has(q)], e => whose(e) === firm); for (const e of [index, parts]) e.node().fade(firm && (o => o.firm ? o.firm === firm : [...o.on].filter(q => on.has(q)).length > 1));
  }
  /** The heights at which each stop stands: its first line, the one of the station that has its name, and its last, for the train may call at more than one in a town. By a line itself: its own. */
  function lines() {
    const at = new Map(); body.selectAll('tr').each(function (r) { if (!r.q) return; const y = middle(r, this), l = at.get(r.q) || at.set(r.q, [y, y, y]).get(r.q); at.set(r, [y]); l[2] = y; if (!r.more) l[1] = y; }); return at;
  }
  /** The brackets of what it runs as; where one ends the next begins, a little apart. The same on the main line and on a branch is one bracket for both. Nothing where it has one number all the way: the heading says that. Returns the room they take. */
  function as(used) {
    const at = lines(), list = [], small = el.clientWidth < 640; for (const o of runs) {
      const l = o.nodes.filter(q => at.has(q)); if (l.length < 2) continue; const [a, z] = [l[0], l.at(-1)], cut = [o.nodes[0] !== a, o.nodes.at(-1) !== z], high = l.map(q => at.get(q)[end.has(q) ? 1 : 0]), low = l.map(q => at.get(q)[begin.has(q) ? 1 : 2]);
      const top = Math.min(...high) + (cut[0] ? -9 : end.has(a) ? 3 : -4), foot = Math.max(...low) + (cut[1] ? 9 : begin.has(z) ? -3 : 4), key = o.train || o.coach ? 'trip ' + (o.train || o.coach).id : [o.no, o.firm].join(), had = list.find(s => s.key === key && top <= s.foot + 6 && foot >= s.top - 6), ends = { before: cut[0] ? o.nodes[0].p : -1, after: cut[1] ? o.nodes.at(-1).p : -1 };
      if (had) { for (const q of o.nodes) had.on.add(q); if (top < had.top) Object.assign(had, { top, before: ends.before }); if (foot > had.foot) Object.assign(had, { foot, after: ends.after }); } else list.push({ ...called(o), ...ends, key, top, foot, on: new Set(o.nodes) });
    }
    const one = list.length === 1 && !list[0].href, took = brackets(parts.node(), one ? [] : list, { lit, low: table.node().offsetHeight, narrow: small, most: small ? 80 : Math.max(112, el.clientWidth - used - room - TABLE) }); says.style('display', took > 50 || took && !small ? null : 'none'); return took && Math.max(took, small ? 0 : 58);
  }
  /** A stretch of what it runs as: what stands at its bracket, and what the box beside that says. It has the name of the train, the company and the number it has there; one of another trip leads to its page, as that of a bus does. */
  function called({ nodes, no, firm, train, coach }) {
    const bus_ = web.nodes[0] === nodes[0] && !net.isTrain(net.tripOf[nodes[0].c]), way = `${esc(name(nodes[0]))} to ${esc(name(nodes.at(-1)))}`, bus = coach && coachName(coach); if (coach) return { names: [bus], less: [bus], firm, sep: ', ', href: href({ trip: net.address(coach) }), ink: ink(firm), dotted: true, words: `${esc(bus)}, ${way}`, say: `<b>${esc(bus)}</b><br>${swatch(firm)}${esc(fullName(firm))}<br>${way}` }; if (train) { firm = net.ownerOf(train); no = net.numberOf(train); }
    const own = [firm ? brief(firm) : 'Unknown operator', no].filter(Boolean).join(' '), title = (train || web.of)?.title, names = title ? [title, `(${own})`] : [own], said = names.map(esc).join(' ');
    return { names, less: [own], firm, sep: ' ', href: train || simple ? href({ trip: net.address(train || web.of) }) : '', ink: ink(firm), dotted: false, own: !train, words: `${said}, ${way}`, say: `<b>${said}</b><br>${firm ? `${swatch(firm)}${esc(fullName(firm))}<br>` : ''}${way}<br>${train || simple ? 'To its page' : `This ${bus_ ? 'bus' : 'train'}`}` };
  }
  /** Below the drawing: what found no room beside it. */
  function left() {
    const l = parts.node().rest || []; rest.html(!l.length ? '' : l.length < 5 ? `<p class="sub">Also runs as ${l.map(s => s.words).join('; ')}.</p>` : `<details class="sub"><summary>It also runs as ${l.length} others</summary><ul class="cars">${l.map(s => `<li>${s.words}</li>`).join('')}</ul></details>`);
  }
  /** The brackets of the timetables; one of the main line and of a branch is one bracket for both. Returns the room they take. */
  function beside(used) {
    const at = lines(), begins = new Set(spans.map(o => o.nodes[o.from])), stops = new Set(spans.map(o => o.nodes[o.to]));
    const y = (o, f, foot) => { let a = Math.floor(f), b = Math.ceil(f); while (a >= 0 && !at.has(o.nodes[a])) a--; while (b < o.nodes.length && !at.has(o.nodes[b])) b++; const [p, q] = [a, b].map(k => at.get(o.nodes[k])?.[foot ? begins.has(o.nodes[k]) ? 1 : 2 : stops.has(o.nodes[k]) ? 1 : 0]); return a < 0 ? q : b >= o.nodes.length ? p : a === b ? p : p + (q - p) * (f - a) / (b - a); };
    const one = new Map(); for (const o of way >= 0 ? [] : spans) { const top = y(o, o.from) - (o.before < 0 ? 4 : 9), foot = y(o, o.to, true) + (o.after < 0 ? 4 : 9), k = lineHref(o.line), had = one.get(k), on = o.nodes.slice(Math.ceil(o.from), Math.floor(o.to) + 1); if (had) { for (const q of on) had.on.add(q); if (top < had.top) { had.top = top; had.before = o.before; } if (foot > had.foot) { had.foot = foot; had.after = o.after; } } else one.set(k, { ...o, top, foot, on: new Set(on) }); }
    return brackets(index.node(), [...one.values()], { lit, low: table.node().offsetHeight, narrow: el.clientWidth < 640, most: el.clientWidth < 640 ? el.clientWidth - used - STOPS : undefined });
  }
  let room = 0, more = 0, light = () => {};
  show(); onWidth(el, show);
}

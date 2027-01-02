// The page of a company: its lines as one system, each stretch leading to its timetable or to the one train that runs there, and what joins them.
import { net, $, tables, esc, swatch, brief, mode, townLink, tripLink, viaText, many, sortBy, bar, modeChoice, listTable, fillList, drawing, fullName, companyFull, plainly } from './ui.js?v=9e45d37f';
import { MANY } from './timetables.js?v=9e45d37f';
import { brackets, least } from './brackets.js?v=9e45d37f';
import { LINES } from './lists.js?v=9e45d37f';

const OWN = LINES.filter(c => c[0] !== 'op'), MOST = 45, HIGH = 32, GAP = 22, OFF = 16, TURN = 8, BEND = OFF + TURN;      // towns that are drawn at first; the least height of a town, the room between a line and the next, how far below a town a line leaves for another column, and how wide it turns

/** o: { mode, sort } */
export function operatorPage(f, o) {
  plans.length = 0; const out = $('#results'), both = f.trains + f.boats && f.buses + f.planes, wanted = l => !o.mode || l.section.train === (o.mode === 'train'), lines = f.lines.filter(wanted), links = tables.linksOf(f).filter(wanted); document.title = `${fullName(f.name)}, 1948`;
  const sort = o.sort || '-trips', rows = sortBy(lines.map(l => l.section), OWN, sort), shared = links.filter(l => l.count > 1 && tables.has(l.section)), partners = f.partners.filter(([, n]) => n > 1), named = [...new Map(f.named.map(v => [v.title, v])).keys()].sort((a, b) => a.localeCompare(b)).map(t => net.named(t).find(v => net.ownerOf(v) === f.name || f.named.includes(v)));
  const over = [LINES[0], LINES[1], ['both', 'Shared', () => 0, s => many(shared.find(l => l.section === s).count, tables.modeOf(s))]];
  out.innerHTML = `<h1>${swatch(f.name)}${esc(fullName(f.name))}</h1><p class="sub">${fullName(f.name) === f.name ? '' : `${esc(f.name)}. `}${plainly(f.name) ? '' : `${esc(brief(f.name))} for short. `}${Object.keys(MANY).filter(k => f[MANY[k]]).map(k => many(f[MANY[k]], k)).join(' and ')} on ${f.lines.length.toLocaleString('en')} section${f.lines.length === 1 ? '' : 's'} of line.</p>${both ? bar(o, [modeChoice]) : ''}
    ${[true, false].filter(train => !o.mode || train === (o.mode === 'train')).map(train => system(f, train)).join('')}
    ${partners.length ? `<section class="consist"><h2>Runs together with</h2><ul class="key">${partners.slice(0, 24).map(([o, n]) => `<li>${companyFull(o)} <span class="opt">${n}</span></li>`).join('')}</ul></section>` : ''}
    ${named.length ? `<section class="consist"><h2>Trains with a name</h2><p class="lines">${named.map(v => tripLink(v)).join(', ')}</p></section>` : ''}
    <section class="consist"><h2>Timetables</h2>${rows.length ? listTable(OWN, sort, 'list own') : '<p class="sub">None of its own.</p>'}</section>
    ${shared.length ? `<section class="consist"><h2>Goes on over the lines of others</h2>${listTable(over, null, 'list over')}</section>` : ''}`;
  if (plans.length) drawing().then(d3 => { for (const el of out.querySelectorAll('[data-plan]')) { const set = plans[el.dataset.plan]; plan(d3, el, set); } });
  fillList($('.own'), OWN, rows); fillList($('.over'), over, shared.map(l => l.section), 12);
}

const plans = [];      // the systems on this page, for the drawing below
/** The lines of the company as one system, from top to bottom: joined where they meet, as thick as they have trains, a bracket beside each stretch for its timetable. */
function system(f, train) {
  const parts = tables.system(f, train); if (!parts.length) return ''; const id = plans.push({ f, train, parts, all: false }) - 1, count = parts.reduce((k, p) => k + p.lanes.length, 0);
  return `<section class="consist"><h2>${mode(f.trains || !train ? train : 'boat')} ${count === 1 ? 'Its line' : 'Its lines'}</h2><p class="sub">The thicker the line, the more ${train ? 'trains' : 'buses'}. A bracket is a timetable, an arrow on it shows that it goes on along another line; a dotted one is a single ${train ? 'train' : 'bus'}.</p><div class="system" data-plan="${id}"></div></section>`;
}
/** The main line and as many others as fit in MOST rows, and with that already a system; the rest at a click. */
function plan(d3, el, set) {
  const { f, train, parts } = set, ink = tables.ink(f.name), top = d3.max(parts, p => d3.max(p.lanes, l => l.trains)), thick = n => 2.5 + 9.5 * Math.sqrt(n / top), root = d3.select(el).html(''); let hidden = 0;
  parts.forEach((part, k) => {
    let lanes = part.lanes, rows = 0; if (!set.all) { if (k && part.lanes.length < 3) { hidden += part.lanes.length; return; } lanes = []; for (const l of part.lanes) { if (rows > MOST) break; rows += l.legs.filter(g => g.first).length + (l.from ? 0 : 1) + (l.to ? 1 : 0); lanes.push(l); } hidden += part.lanes.length - lanes.length; }
    const hangs = new Set(lanes.flatMap(l => [l.from, l.to]).filter(Boolean)), main = new Set(lanes.flatMap(l => l.legs.flatMap((g, i) => [g.first && g.a, (!l.legs[i + 1] || l.legs[i + 1].first) && g.b]))), on = new Set(lanes);      // a town where only lines meet that are not drawn yet waits for them
    const list = part.rows.filter(q => on.has(q.lane) && (set.all || hangs.has(q) || main.has(q))), at = new Map(list.map((q, i) => [q, i]));
    // each line in the first column right of the one it hangs on that is free beside its towns, the short ones first
    const taken = [], span = l => { const y = [...l.nodes, l.from, l.to].filter(Boolean).map(q => at.get(q)).filter(i => i !== undefined); return [Math.min(...y), Math.max(...y)]; }, spans = new Map(lanes.map(l => [l, span(l)])), col = new Map(), hook = l => l.from && l.to ? (col.get(l.from.lane) ?? 0) > (col.get(l.to.lane) ?? 0) ? l.from : l.to : l.from || l.to;
    const depth = l => l.from || l.to ? 1 + Math.max(...[l.from, l.to].filter(Boolean).map(q => q.lane === l ? 0 : depth(q.lane))) : 0; for (const l of lanes.slice().sort((a, b) => depth(a) - depth(b) || (spans.get(a)[1] - spans.get(a)[0]) - (spans.get(b)[1] - spans.get(b)[0]))) { const [a, b] = spans.get(l); let c = hook(l) ? col.get(hook(l).lane) + 1 : 0; while ((taken[c] || []).some(([p, q]) => a < q && b > p)) c++; col.set(l, c); (taken[c] ||= []).push([a, b]); }
    const legs = lanes.flatMap(l => { const out = []; for (const g of l.legs) { const last = out.at(-1); if (last && !at.has(last.b)) last.b = g.b; else out.push({ ...g, l }); } return out; });
    // the timetables along each line: one bracket for the legs that belong to one, named for the stretch it stands beside, with an arrow where the timetable goes on along another line: Calmar to Austin, of Calmar to St. Paul. Every town stands so far below the one before it that the names of the brackets have their room
    const marks = new Map(lanes.map(l => { const out = []; for (const g of legs) if (g.l === l) { const last = out.at(-1); if (last && last.line === g.section) last.b = g.b; else out.push({ line: g.section, a: g.a, b: g.b }); } for (const o of out) { const s = o.line.stops, [p, q] = tables.ends(o.line), i = s.indexOf(o.a.p), j = s.indexOf(o.b.p); const [top, foot] = i <= j ? [p, q] : [q, p]; [o.first, o.last, o.before, o.after] = [o.a.p, o.b.p, o.a.p === top ? -1 : top, o.b.p === foot ? -1 : foot]; o.in = [o.a.lane === l ? 3 : BEND, o.b.lane === l ? 3 : BEND]; o.via = g_via(legs, o); } return [l, out]; }));
    const y = []; list.forEach((q, i) => { y[i] = i ? y[i - 1] + HIGH : HIGH / 2; for (const out of marks.values()) for (const o of out) if (o.b === q && at.has(o.a)) y[i] = Math.max(y[i], y[at.get(o.a)] + least(o) + o.in[0] + o.in[1]); }); const tall = y.at(-1) + HIGH / 2, Y = q => y[at.get(q)];
    const box = root.append('div').attr('class', 'plan').append('div').style('height', tall + 'px'), svg = box.append('svg').attr('aria-hidden', 'true').attr('height', tall), most = Math.max(...col.values()), room = Array(most + 1).fill(0), navs = [];
    const lit = o => { const near = q => !o || (o.line.ways || [o.line]).some(w => w.at.has(q.p)); svg.selectAll('path').attr('stroke', g => !o || g.section === o.line ? ink : '#ddd'); svg.selectAll('circle').attr('opacity', q => near(q) ? 1 : .25); box.selectAll('li').classed('dim', q => !near(q)); };      // pointing at a bracket fades all that is not in its timetable
    for (const [l, out] of marks) { const nav = box.append('nav').attr('class', 'index').attr('aria-label', 'Timetables').node(), c = col.get(l); room[c] = Math.max(room[c], brackets(nav, out.map(o => ({ ...o, top: Y(o.a) + o.in[0], foot: Y(o.b) - o.in[1], more: o.via })), { low: tall, lit })); navs.push([nav, c]); }
    const gap = room.map(() => GAP), start = c => d3.sum(room.slice(0, c)) + d3.sum(gap.slice(0, c)), x_ = c => start(c) + room[c] + 7, x = q => x_(col.get(q.lane));
    // a name stands beside its town, or right of the next line where that leaves it the room. The lines stand farther apart for that as long as the page is wide enough, first where it helps the most names
    const names = box.append('ol').selectAll('li').data(list).join('li').attr('class', q => hangs.has(q) ? 'hub_' : null).style('top', (q, i) => y[i] - 11 + 'px').html(q => townLink(q.p)).nodes().map(li => li.offsetWidth), walls = lanes.map(l => { const [a, b] = spans.get(l); return { c: col.get(l), l, top: y[a] + (l.from ? BEND : 0) - 8, foot: y[b] - (l.to ? BEND : 0) + 8 }; }), past = list.map((q, i) => walls.filter(w => w.c > col.get(q.lane) && w.top < y[i] + 9 && w.foot > y[i] - 9).sort((a, b) => a.c - b.c));
    const spot = i => { let at_ = x(list[i]) + 12; for (const w of past[i]) { if (at_ + names[i] <= start(w.c)) break; at_ = x_(w.c) + 12; } return at_; }, wide = () => d3.max(list, (q, i) => spot(i) + names[i]);
    for (const c of room.map((_, c) => [c, list.filter((q, i) => col.get(q.lane) === c && spot(i) > x(q) + 12).length]).filter(([, n]) => n).sort((a, b) => b[1] - a[1]).map(([c]) => c)) { const was = gap[c]; gap[c] += Math.max(0, ...list.map((q, i) => col.get(q.lane) === c && spot(i) > x(q) + 12 ? x(q) + 16 + names[i] - start(past[i][0].c) : 0)); if (wide() > el.clientWidth) gap[c] = was; }
    for (const [nav, c] of navs) nav.style.left = `${start(c) + room[c] - nav.offsetWidth - 4}px`; box.selectAll('li').style('left', (q, i) => spot(i) + 'px'); box.style('width', wide() + 'px'); svg.attr('width', x_(most) + 12);
    // a line that leaves another runs across below the name of the town where it does, one that comes to another above it
    const path = ({ a, b, l }) => {
      const c = x_(col.get(l)), xa = x(a), xb = x(b), ya = Y(a), yb = Y(b), s = Math.sign(c - xa) * TURN, t = Math.sign(xb - c) * TURN;
      return `M${xa},${ya}${s ? `V${ya + OFF - TURN}Q${xa},${ya + OFF} ${xa + s},${ya + OFF}H${c - s}Q${c},${ya + OFF} ${c},${ya + OFF + TURN}` : ''}V${t ? `${yb - OFF - TURN}Q${c},${yb - OFF} ${c + t},${yb - OFF}H${xb - t}Q${xb},${yb - OFF} ${xb},${yb - OFF + TURN}V` : ''}${yb}`;
    }, size = g => tables.count(g.section).reduce((a, b) => a + b, 0);
    svg.selectAll('path').data(legs).join('path').attr('d', path).attr('fill', 'none').attr('stroke', ink).attr('stroke-width', g => thick(size(g))).attr('opacity', g => tables.has(g.section) ? 1 : .45);
    svg.selectAll('circle').data(list).join('circle').attr('cx', x).attr('cy', Y).attr('r', q => hangs.has(q) ? 5.5 : 4).attr('fill', '#fff').attr('stroke', '#000').attr('stroke-width', q => hangs.has(q) ? 2 : 1.5);
  });
  if (hidden || set.all) root.append('button').attr('type', 'button').attr('class', 'more').text(set.all ? 'Show the main lines' : `Show all ${d3.sum(parts, p => p.lanes.length).toLocaleString('en')} lines`).on('click', () => { set.all = !set.all; plan(d3, el, set); if (!set.all) el.scrollIntoView({ block: 'nearest' }); });
}
/** What tells a timetable from another between the same two towns. */
const g_via = (legs, o) => { const g = legs.find(g => g.section === o.line && g.via.length); return g ? viaText(g.via) : ''; };

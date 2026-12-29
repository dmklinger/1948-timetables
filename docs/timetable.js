// The timetable of two towns by one way: on top all the ways between them, by rail and by bus, to choose from; then each direction as a table with the stations down the side and a column for every train. Left of the stations brackets for the
// timetables of a part of the way that have more trains there. Brackets and stations stay where they are, only the times scroll.
import { DAY } from './network.js?v=54dc5309';
import { DAYS, MANY, runsOn } from './timetables.js?v=54dc5309';
import { net, tables, places, $, esc, href, clock, span, limits, town, townLink, guess, tripLink, numbered, kindOf, swatch, brief, mode, lineName, lineLink, wayHref, lineHref, viaText, firmsIn, many, bar, dayChoice, firmChoice, letters, hard, meal, tips, drawing, NOTE, onWidth, fullName, firmKey, keyLight, bothWays, MARKS } from './ui.js?v=54dc5309';
import { brackets } from './brackets.js?v=54dc5309';

let shown = [];      // the grids on the page, for the box beside the pointer

const firstOf = t => t.cells.find(Boolean), lastOf = t => t.cells.findLast(Boolean), begins = t => t.cells.findIndex(Boolean), ends = t => t.cells.findLastIndex(Boolean);
/** How many midnights after its first station here a train is at another. */
const later = (t, m) => Math.max(0, Math.floor(m / DAY) - Math.floor(firstOf(t).arr / DAY));
/** Minutes under way from the first station here, whatever the clocks of the two towns say. */
const underWay = (t, v) => { const o = firstOf(t); return Math.max(0, net.lasts(t.service, net.P[o.c], o.dep, net.P[v.c], v.arr)); };
/** Are the two times at a station arrival and departure? Where a train starts it only leaves, from one station of the city and then the next; where it ends it only arrives. */
const waysOf = (t, k) => k === begins(t) && !t.from.length ? ['lv', 'lv'] : k === ends(t) && !t.to.length ? ['ar', 'ar'] : ['ar', 'lv'];

/** What the box beside a time says: the station, the train, the times in full and what is printed beside them. */
function about(n, k, i) {
  const { stops, trips } = shown[n], t = trips[i], v = t.cells[k], x = t.run, day = m => { const d = later(t, m); return `${clock(m)}${d === 1 ? ' the next day' : d > 1 ? `, ${d} days later` : ''}`; };
  const who = `${numbered(x, v ? net.numberAt(x, v.c) : net.no[x], v?.c)}${t.trip.title ? `, ${esc(t.trip.title)}` : ''}<br>${swatch(t.firm)}${esc(fullName(t.firm))}`; if (!v) return `<b>${esc(town(stops[k].p))}</b>${stops[k].s ? `<br>${esc(stops[k].s)}` : ''}<br>${who}<br>Does not stop here.`;
  const f = net.F[v.c] | net.F[v.out], [first, last] = waysOf(t, k), at = c => net.stn[c] < 0 ? '' : esc(net.stations[net.stn[c]]), one = at(v.c), other = at(v.out), apart = one && other && one !== other, words = { ar: 'Arrives', lv: 'Leaves' }, notes = letters(f).map(([, l, means]) => `${l}: ${means}.`);
  if (meal(f)) notes.push('Meal stop.'); if (hard(f)) notes.push('?: hard to read on the 1948 scan.'); if (net.usual[v.c] || net.usual[v.out]) notes.push('The table does not name the station. This is the one the railroad normally used.');
  return `<b>${esc(net.stopName(v.c))}</b>${apart || !(one || other) ? '' : `<br>${one || other}`}<br>${who}<br>${v.dep > v.arr ? `${words[first]} ${apart ? one + ' ' : ''}${day(v.arr)}, ${words[last].toLowerCase()} ${apart ? other + ' ' : ''}${day(v.dep)}.` : `${first === last ? words[first] : 'Stops here at'} ${day(v.dep)}.`}${v === firstOf(t) ? '' : `<br>${span(underWay(t, v))} from ${esc(net.stopName(firstOf(t).c))}.`}${notes.map(w => `<br>${w}`).join('')}`;
}
tips($('#results'), '[data-at],[data-by]', el => el.dataset.at ? about(...el.dataset.at.split(' ').map(Number)) : el.dataset.by);

/** Up to four of the towns where a train began or ends, if it does so beyond this timetable. Its next timetable stands beside the stations (onward), and so these are no links. */
const beyond = (l, stops) => (l = l.filter(p => !stops.some(q => q.p === p)).map(p => esc(town(p))), l.length > 4 ? [...l.slice(0, 3), `and ${l.length - 3} more`] : l).join('<br>');
/** The timetable by which a train came here, or by which it goes on, called by the town to which it leads; where there is none, only that it does. here: where it is first or last on this one; ends: the towns where it began or ends; than: the two towns of this one. */
const onward = (t, here, ends, than, arrow, more) => { const o = ends.length ? tables.leadsTo(t.service, here, ends, than) : null; return o ? `<a href="${esc(o.way ? wayHref(o.line, o.way, more) : lineHref(o.line, more))}" title="Timetable ${esc(lineName(o.line))}">${arrow}\u00a0${esc(town(o.to))}</a>` : ends.length ? `${arrow}\u00a0continues` : ''; };
/** The brackets left of the stations, once the rows have their heights. On a phone only as many as leave room for two trains beside the stations; the others are told below the timetable. */
function inner(el, { stops, list, trips, by }) {
  const cell = el.querySelector('.index').parentElement, rows = [...el.querySelectorAll('tr[data-k]')], off = cell.getBoundingClientRect().top, y = i => { const mid = r => (b => b.top + b.height / 2 - off)(r.getBoundingClientRect()), a = mid(rows[Math.floor(i)]), b = mid(rows[Math.ceil(i)]); return (a + b) / 2; };
  const wide = el.parentElement.clientWidth, narrow = wide < 640, index = cell.firstElementChild, room = brackets(index, list.map(o => ({ ...o, top: y(o.from) - (o.before < 0 ? 5 : 9), foot: y(o.to) + (o.after < 0 ? 5 : 9), by, more: `${many(o.more, tables.modeOf(o.line))} that ${o.more === 1 ? 'is' : 'are'} not in this one` })), { low: cell.offsetHeight, narrow, most: narrow ? Math.max(24, wide - el.querySelector('tbody th').offsetWidth - 170) : 150, lit: o => rows.forEach((r, k) => r.classList.toggle('dim', !!o && (k < Math.ceil(o.from) || k > Math.floor(o.to)))) }); cell.style.width = cell.style.minWidth = `${room + 4}px`; el.style.setProperty('--out', `${room + 4}px`);
  const l = index.rest; if (l.length) el.insertAdjacentHTML('afterend', `<details class="sub"><summary>${l.length} more ${l.length === 1 ? 'timetable' : 'timetables'} of a part of the way</summary><ul class="cars">${l.map(o => `<li><a href="${esc(lineHref(o.line, { by }))}">${esc(o.names.join(' \u2013 '))}</a></li>`).join('')}</ul></details>`);
}

/** One direction of a timetable. Every time in a column has the same three slots, so that the figures stand under each other: ar or lv, the time, and what is printed after it. list: the timetables of a part of it; used: collects the letters that need a word below. */
function table({ a, b, stops, trips, list }, n, { day, train, used, quick, kind }) {
  const after = (t, m, f) => { const k = letters(f).map(([, l]) => (used.add(l), l)).join('') + (hard(f) ? '?' : ''), d = later(t, m); if (d) used.add('+1'); return { wide: (d ? 16 : 0) + 6 * k.length, html: `${d ? `<span class="plus">+${d}</span>` : ''}${k ? `<sup>${k}</sup>` : ''}` }; };
  const slots = (way, mid, end, room) => `<span class="slots">${room.way ? `<span class="way_">${way}</span>` : ''}<span class="hm">${mid}</span>${room.end ? `<span class="end" style="width:${room.end}px">${end}</span>` : ''}</span>`;
  const rooms = new Map(trips.map(t => { let way = false, end = 0; t.cells.forEach((v, k) => { if (!v) return; way ||= stops[k].waits; end = Math.max(end, after(t, v.arr, net.F[v.c]).wide, after(t, v.dep, net.F[v.out] | net.F[v.c]).wide); }); return [t, { way, end }]; }));
  const time = (t, m, f, way) => slots(way, clock(m).replace(/ (.M)/, '<span class="half">$1</span>'), after(t, m, f).html, rooms.get(t)), under = (t, k) => k > begins(t) && k < ends(t);
  const cell = (t, k, waits) => {      // a station with a wait has two lines in one row: when it arrives, and when it leaves
    const v = t.cells[k]; if (!v) return under(t, k) ? slots('', '<span class="pass">|</span>', '', rooms.get(t)) : ''; const f = net.F[v.c], g = net.F[v.out]; if (!waits) return time(t, v.dep, f | g, '');
    const two = v.dep > v.arr, [first, last] = waysOf(t, k); return `<div>${two || last === 'ar' ? time(t, v.arr, two ? f : f | g, two ? first : 'ar') : ''}</div><div>${two || last === 'lv' ? time(t, v.dep, two ? g : f | g, last) : ''}</div>`;
  };
  const of = t => ` data-firm="${net.ops.indexOf(t.firm)}"${t === trips.at(-1) ? ' data-last' : ''}`;      // between two trains stands a line, from the top to the bottom
  const row = (head, say, kind = 'say') => { const l = trips.map(say); return l.some(Boolean) ? [`<tr class="${kind}">`, `<th scope="row">${head}</th>${l.map((v, i) => `<td${of(trips[i])}>${v}</td>`).join('')}</tr>`] : []; };
  // beside the stations where a train does not run yet, or no more, stands one grey cell; right above its first station, or right below its last one, it has the timetable by which the train came or goes on. A row more above or below all stations, where one needs it
  const last = stops.length - 1, over = trips.some(t => t.from.length && begins(t) < 3) ? 1 : 0, below = trips.some(t => t.to.length && ends(t) > last - 3) ? 1 : 0;
  const rest = (kind, rows, t, l, c) => { if (!rows) return ''; const links = onward(t, net.P[c], l, [a, b], kind === 'from' ? '\u2191' : '\u2193', { day }); return `<td class="rest ${kind}${rows === (kind === 'from' ? over : below) && links ? ' all' : ''}" rowspan="${rows}"${of(t)}>${links && `<div class="edge">${links}</div>`}</td>`; }, from = t => rest('from', begins(t) + over, t, t.from, firstOf(t).c), to = t => rest('to', last - ends(t) + below, t, t.to, lastOf(t).c);
  const beside = (t, k, i) => k < begins(t) ? k || over ? '' : from(t) : k > ends(t) ? k === ends(t) + 1 ? to(t) : '' : `<td data-at="${n} ${k} ${i}"${of(t)}>${cell(t, k, stops[k].waits)}</td>`, more = (l, kind) => [`<tr class="bound ${kind}">`, `<th></th>${l.join('')}</tr>`];
  const lines = stops.flatMap((q, k) => [`<tr data-k="${k}"${q.waits ? ' class="two"' : ''}>`, `<th scope="row"><div>${townLink(q.p)}${q.s ? ` <span class="opt">(${esc(q.s)})</span>` : ''}${q.only ? ' <span class="only">one direction only</span>' : ''}</div></th>${trips.map((t, i) => beside(t, k, i)).join('')}</tr>`]);
  // who runs it and when, with a line below; then its way, from where it begins to where it ends, without one
  const head = [row('Operator', t => `<span data-by="${esc(swatch(t.firm) + esc(fullName(t.firm)))}">${esc(brief(t.firm))}</span>`), row('Runs', t => esc(limits(net.dayName(t.run)))), row('Kind', t => net.kindOf(t.run) && kindOf(t.run)), row('', t => t.barred ? 'Not for this trip' : '')].flat(); head[head.length - 2] = '<tr class="say head">';
  const rows = [head, row('Origin', t => beyond(t.from, stops), 'say far'), over ? more(trips.map(from), 'above') : [], lines, below ? more(trips.map(t => ends(t) === last ? to(t) : ''), 'below') : [], row('Dest.', t => beyond(t.to, stops), 'say far')].flat();
  if (list.length) rows.splice(head.length + 1, 0, `<td class="out" rowspan="${(rows.length - head.length) / 2}"><nav class="index" aria-label="Timetables of a part of the way"></nav></td>`); if (list.length) rows.splice(1, 0, `<td class="out head" rowspan="${head.length / 2}"></td>`);
  return `<section class="consist"><h2>${esc(town(a))} to ${esc(town(b))}</h2><p class="sub">${many(trips.length, kind)}${day ? ` on a ${DAYS.find(d => d[0] === day)[1]}` : ''}${quick ? `, the fastest in ${span(quick)}` : ''}</p>${trips.length ? `<div class="grid" tabindex="0" role="region" aria-label="Timetable, scrolls"><table><thead><tr>${list.length ? '<td class="out"></td>' : ''}<th scope="col">${train ? 'Train' : 'Bus'}<div>Total time</div></th>${trips.map(t => `<th scope="col"${of(t)} style="--ink:${tables.ink(t.firm)}">${tripLink(t.trip, esc(net.numberIn(t.run, t.cells.filter(Boolean).map(v => v.c)) || clock(t.dep)))}<div>${span(underWay(t, lastOf(t)))}</div>${guess(t.run) && `<div>${guess(t.run)}</div>`}${t.trip.title ? `<div class="name">${esc(t.trip.title)}</div>` : ''}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>` : ''}</section>`;
}

/* ---------- the ways between the two towns ---------- */
const ROWS = { wide: [58, 47], narrow: [90, 77] }, SIDE = 84;      // height of a way in the drawing, the same with more than eight of them, where all it says stands on one line and where it does not; and room for the curves at the sides
/**
 * All ways between the two towns: a line for each from the one to the other, as thick as it has trains, in the colours of its companies, with the towns that tell it from the others, and for each direction how many trains go and how long the fastest takes. The drawing is the same on every page of the two towns, rail above bus,
 * so that nothing moves when another way is chosen; the one whose timetable stands below has its colours, or that of the one company that is shown (by), the rest is grey. Returns what the key calls: with a company only that has its colour, with null all have it again.
 */
function choice(el, pair, chosen, day, by) {
  const list = tables.modes(pair).flatMap(of => of.ways.map(w => ({ of, w }))), tight = list.length > 8, here = o => o.of === pair && o.w === chosen;
  const ways = [[pair.b, '\u2192'], [pair.a, '\u2190']].map(([p, arrow]) => `<b role="img" aria-label="to ${esc(town(p))}">${arrow}</b>`);      // as the drawing goes, from the left to the right and back
  const row = o => {
    const { of, w } = o, fast = tables.quickest(w), firms = firmsIn(w), parts = [viaText(w.via), ...tables.grid(w).map((g, i) => (n => `${ways[i]} ${many(n, tables.modeOf(of))}${n && fast[i] ? `, fastest ${span(fast[i])}` : ''}`)(g.trips.filter(t => runsOn(t.days, day)).length))].filter(Boolean);
    return `<li><a href="${esc(wayHref(of, w, { day }))}"${here(o) ? ' aria-current="true"' : ''}><span class="who">${mode(tables.modeOf(of))} ${firms.slice(0, 3).map(f => `<span>${swatch(f)}${firms.length > 1 ? `<span class="full">${esc(fullName(f))}</span><span class="brief">${esc(brief(f))}</span>` : esc(fullName(f))}</span>`).join(' ')}${firms.length > 3 ? ` +${firms.length - 3}` : ''}</span><span class="how">${parts.map(s => `<span>${s}</span>`).join('')}</span></a></li>`;
  };
  el.innerHTML = `<div class="hubs"><b>${esc(places[pair.a].name)}</b><b>${esc(places[pair.b].name)}</b></div><div class="lines_"><svg aria-hidden="true"></svg><ul${tight ? ' class="tight"' : ''}>${list.map(row).join('')}</ul></div>`;
  let one = by; const box = el.querySelector('.lines_'), draw = () => drawing().then(d3 => {
    const wide = box.clientWidth, narrow = wide < 720, side = narrow ? 34 : SIDE, tall = ROWS[narrow ? 'narrow' : 'wide'][+tight], high = list.length * tall, mid = high / 2 + 6, most = Math.max(...list.map(o => o.w.services.length)), strands = []; box.style.setProperty('--side', side + 'px'); box.style.setProperty('--tall', tall + 'px'); box.classList.toggle('narrow', narrow); list.forEach((o, i) => { o.y = (i + 1) * tall - (tight ? 6 : 9); });
    list.forEach(o => { const all = 1.5 + 9 * Math.sqrt(o.w.services.length / most), sum = o.w.firms.reduce((k, [, n]) => k + n, 0); let at = -all / 2; for (const [firm, n] of o.w.firms) { const h = all * n / sum; strands.push({ o, firm, h, y: o.y + at + h / 2 }); at += h; } });
    const svg = d3.select(box).select('svg').attr('width', wide).attr('height', high + 8), x0 = 9, x1 = wide - 9; svg.selectAll('path').data(strands).join('path').attr('fill', 'none').attr('stroke-width', s => s.h).attr('stroke', s => here(s.o) && (!one || s.firm === one) ? tables.ink(s.firm) : '#dcdcdc')
      .attr('d', s => { const m = side / 2; return `M${x0},${mid}C${m},${mid} ${m},${s.y} ${side},${s.y}H${wide - side}C${wide - m},${s.y} ${wide - m},${mid} ${x1},${mid}`; });
    svg.selectAll('circle').data([x0, x1]).join('circle').attr('cx', x => x).attr('cy', mid).attr('r', 7).attr('class', 'hub').raise();
  }).catch(e => { console.error(e); });
  draw(); onWidth(el, draw); return firm => { one = firm || by; draw(); };
}

/** pair: the timetable of two towns; way: the one of its ways that is shown. o: { day, by: the address of the one company whose trains are shown } */
export function timetablePage({ pair, way: whole }, o) {
  const { train } = pair, other = tables.modes(pair)[+train], out = $('#results'), used = new Set(), kind = tables.modeOf(pair); document.title = `${lineName(pair)}, ${kind === 'train' ? '' : kind + ' '}timetable, 1948`;
  const top = `<h1>${esc(lineName(pair))} ${mode(kind)}</h1>`, links = `<a href="${esc(href({ from: places[pair.a].slug, to: places[pair.b].slug }))}">Routes with a change</a>`; if (!whole) { out.innerHTML = `${top}<p class="msg">No ${kind} runs all the way between the two. ${other.ways.length ? `There is a ${lineLink(other, `${train ? 'bus' : 'train'} timetable`)}. ` : ''}${links}</p>`; return; }
  const way = tables.only(whole, o.by), by = way.by ? o.by : '', grids = tables.grid(way), quick = tables.quickest(way), several = pair.ways.length + other.ways.length > 1; shown = tables.sheet(way, o.day).map(w => ({ ...w, list: w.trips.length ? tables.within(way, w.stops) : [], by })); const body = shown.map((w, n) => table(w, n, { day: o.day, train, used, quick: quick[n], kind })).join('');
  const key = ['ar: arrives, lv: leaves.', '|: passes without a stop.', used.has('+1') && '+1: the next day.', ...MARKS.map(([, l, words]) => used.has(l) && `${l}: ${words}.`), shown.some(w => w.trips.some(t => t.barred)) && 'Not for this trip: may not be used just between these two ends.', shown.some(w => w.list.length) && `A bracket: another timetable for a part of the way, with ${MANY[kind]} that are not here.`].filter(Boolean).join(' ');
  const runs = new Map(tables.tripsBy(way, o.day).filter(([, [n, m]]) => n + m)), made = tables.guess(way), told = tables.checkedLine(pair), uneven = tables.apart(...grids.map(w => w.trips.filter(t => runsOn(t.days, 'weekday')).length));
  out.innerHTML = `${top}${several ? '<div class="choice"></div>' : ''}<div class="firms">${firmKey([...runs.keys()], f => bothWays(runs.get(f)))}</div>${uneven || told ? `<p class="flag">${uneven ? `On a weekday ${uneven} more go one way than the other. ` : ''}${told ? `Checked against the scan: ${esc(told)}` : 'As many should go as come back, so some were probably misread.'}</p>` : ''}${made ? `<p class="flag">${esc(made)}</p>` : ''}${bar(o, [dayChoice, firmChoice(whole, o.day)])}<p class="sub">${key}</p>${body}${NOTE}`;
  const colour = several ? choice($('.choice'), pair, whole, o.day, way.by) : () => {}, cells = out.querySelectorAll('.grid [data-firm]'); keyLight(out.querySelector('.firms'), firm => { const k = String(net.ops.indexOf(firm)); colour(firm); cells.forEach(e => e.classList.toggle('dim', !!firm && e.dataset.firm !== k)); });
  const boxes = [...out.querySelectorAll('.grid')]; shown.filter(w => w.trips.length).forEach((w, i) => { if (w.list.length) inner(boxes[i], w); });
}

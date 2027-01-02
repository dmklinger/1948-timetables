// The page of a train or bus, and what an opened row of a board or a route shows of it.
import { net, $, tables, joins, esc, clock, span, limits, callName, runName, tripLink, ridden, townLink, town, company, numbered, kindOf, kindNote, station, NOTE, fullName, companyName, companyFull } from './ui.js?v=54dc5309';
import { canvas, draw } from './diagram.js?v=54dc5309';
import { proper, elapsed } from './network.js?v=54dc5309';

/** Where in the two guides it was read. Several tables stand in a list that is closed at first, each a button that draws it. */
const pageOf = x => { const s = net.source(x); return `scan page ${s.page}${s.table ? `, table ${esc(s.table)}` : ''}`; };
function sources(x, l = net.tablesOf(x)) {
  const name = r => `${net.no[r] ? esc(net.no[r]) : 'No number'}, ${esc(fullName(net.operator(r)))}, ${esc(net.stopName(net.start[r]))} to ${esc(net.stopName(net.start[r + 1] - 1))}`; if (l.length < 2) return `<span class="opt">Source: ${pageOf(l[0] ?? x)}</span>`;
  return `<details><summary>Source: ${l.length} printed tables</summary><ul class="cars">${l.map(r => `<li><button type="button" class="more" data-table="${r}" aria-expanded="false">${name(r)}</button> <span class="opt">${pageOf(r)}</span></li>`).join('')}</ul></details>`;
}

/** One way of a train: what it is, where else it stands, and its drawing. top: the company that stands at the top of the page already. */
function section(v, head, top) {
  const web = net.shown(v), x = v.runs[0], [a, b] = [0, -1].map(i => proper(web).at(i)), way = net.wayOf(v), took = a && b && a.p >= 0 && b.p >= 0 ? elapsed(a)(b) : 0, firm = net.ownerOf(v), facts = [way && way + 'bound', firm !== top && companyFull(firm), took > 0 && span(took), esc(limits(net.dayName(x)))].filter(Boolean).join(', ');
  return `<section class="consist">${head}<p class="sub">${numbered(x, '')} ${facts}</p>${[kindNote(x), net.guess(x), net.worded(x), net.misprint(x), net.shiftedBy(x)].filter(Boolean).map(w => `<p class="flag">${esc(w)}</p>`).join('')}<div class="acts">${sources(x, v.tables.length ? v.tables : undefined)}</div>${canvas(web)}</section>`;
}
const route = v => { const h = net.headOf(v); return `${clock(h.dep)}, ${esc(net.stopName(h.first))} to ${esc(net.stopName(h.last))}`; }, full = v => { const n = runName(v); return `${n ? `${esc(n)}: ` : ''}${route(v)}`; }, whose = v => `${numbered(v.runs[0], net.numberOf(v))}, ${company(net.ownerOf(v))}`;

export function tripPage(v) {
  const out = $('#results'), firm = net.ownerOf(v), train = net.isTrain(v.runs[0]), kind = net.modeOf(v.runs[0]), way = tables.wayBack(v), back = tables.specific(v) ? way?.trip : null, longer = way?.kind === 'longer', pair = tables.returns(v) && (!way || !!back), others = v.title ? net.named(v.title).filter(o => o !== v && o !== back) : []; document.title = `${v.title || !runName(v) ? '' : runName(v) + ': '}${callName(v)}, 1948`;
  const seen = tables.checked(v), told = seen && `Checked against the scan: ${esc(seen)}`; let turn = ''; if (back && pair && !longer) {
    const [here, there] = tables.unlike(v, back), list = l => l.map(p => esc(town(p))).join(' and '), odd = [here.length && `${list(here)} only on the way out`, there.length && `${list(there)} only on the way back`].filter(Boolean).join(', '), two = tables.lines(v, back);
    turn = section(back, `<h2><span class="opt">Return</span> ${full(back)}</h2><p class="sub">${tripLink(back, `Page of the return ${kind}`)}${two ? `. Goes out by ${list(two[0])} and comes back by ${list(two[1])}.` : odd ? `. Not the same both ways: the guide shows ${odd}.` : ''}${told && (odd || two || back.title !== v.title) ? `${odd || two ? ' ' : '. '}${told}` : ''}</p>`, firm);
  } else if (back) turn = `<p class="each">${longer ? `Goes back as part of a longer trip` : 'One that goes back the same way'}: ${tripLink(back, route(back))}${told ? `. ${told}` : ''}</p>`; else if (pair) turn = `<p class="each">No ${kind} that goes back the same way was found.${told ? ` ${told}` : ''}</p>`;
  const meets = v.title ? joins[v.title] || [] : [];
  out.innerHTML = `<h1 class="whose"><span>${v.title ? esc(v.title) : full(v)}</span>${companyName(firm)}</h1>${section(v, v.title ? `<h2>${full(v)}</h2>` : '', firm)}${turn}` +
    (others.length ? `<section class="consist"><h2>Others called ${esc(v.title)}</h2><ul class="cars">${others.map(o => `<li>${tripLink(o, route(o))}, ${whose(o)}</li>`).join('')}</ul></section>` : '') +
    (meets.length ? `<section class="consist"><h2>Connections</h2><ul class="cars">${meets.map(([way, name, p]) => `<li>Connection at ${townLink(p)} ${way} the ${net.named(name)[0] ? tripLink(net.named(name)[0]) : esc(name)}</li>`).join('')}</ul></section>` : '') + NOTE;
  draw(out);
}
/** A printed table is drawn under its name in the list of sources. */
$('#results').addEventListener('click', e => {
  const b = e.target.closest('[data-table]'); if (!b) return; const li = b.closest('li'), open = b.getAttribute('aria-expanded') === 'true'; b.setAttribute('aria-expanded', !open); if (open) { li.querySelector('.car').remove(); return; }
  li.insertAdjacentHTML('beforeend', `<div class="car">${canvas(net.drawRun(+b.dataset.table))}</div>`); draw(li);
});

/* ---------- an opened row ---------- */
const about = ({ trip: x, from, to }) => [ridden(x, from, to), esc(limits(net.dayName(x)))].filter(Boolean).join(', ');
/** The page of the train that a run is between two of its lines, the timetables it stands in and its source. leaves: other runs that leave with it. */
function links(x, a, b, leaves = []) {
  const v = net.tripOn(x, a, b); if (!v) return ''; const kind = kindOf(x).toLowerCase(), ends = [...new Set(leaves.filter(o => o.trip !== x).map(o => net.stopName(net.destination(o.trip))))].filter(l => l !== net.stopName(net.destination(x))), branches = net.branches(v);
  return `<div class="acts">${b && net.tripsOn(x, a, b).length > 1 ? '' : tripLink(v, `Page of ${v.title ? 'the ' + esc(v.title) : 'this ' + kind}`)}${branches ? `<span class="opt">${branches} branch${branches > 1 ? 'es' : ''}</span>` : ''}${sources(x)}</div>${ends.length ? `<p class="sub">Leaves together with ${net.isTrain(x) ? 'cars' : 'buses'} to ${ends.slice(0, 8).map(esc).join(', ')}</p>` : ''}`;
}
/** The drawings of a departure: all ways of its train that lead through the town, and where several trains leave as one those of the others too, until every place that the row names is in one of them. */
function departing({ trip, call, runs, ends }) {      // ends: what the row names
  const p = net.P[call], out = [], has = e => out.some(({ web }) => web.nodes.some(q => net.stopName(q.c) === e));
  for (const o of [{ trip, call }, ...runs.filter(o => o.trip !== trip)]) { if (out.length && ends.every(has)) break; const seen = new Set(out.map(d => d.web.of)); for (const v of [net.tripOn(o.trip, o.call), net.service(o.trip)]) { const d = v && !seen.has(v) && net.passing(v, p, net.T[o.call]); if (d && d.part.on.size > 1) { out.push(d); break; } } }
  return out;
}
/** One departure: the train from here on with all that its cars go on to; where a bus goes to it, the bus before it. What it runs as leads to the pages of the trains. */
export function openDeparture(el, { to, open: [trip, call, others = [], bus] }) {
  const also = others.flatMap((t, i) => i % 2 ? [] : [{ trip: t, call: others[i + 1] }]), feed = bus && { bus: bus[0], from: bus[1], to: bus[2] }, all = departing({ trip, call, runs: [{ trip, call }, ...also], ends: to.map(([l]) => l) }), far = [...new Set(also.filter(o => o.trip !== trip).map(o => net.stopName(net.destination(o.trip))))].filter(l => !all.some(({ web }) => web.nodes.some(q => net.stopName(q.c) === l)));
  el.innerHTML = (feed ? `<h2>${about({ trip: feed.bus, from: feed.from, to: feed.to })}</h2>${links(feed.bus, feed.from, feed.to)}${canvas(net.drawRun(feed.bus, feed.from, feed.to), { from: feed.from, to: feed.to })}<h2>${kindOf(trip, call)} ${net.numberAt(trip, call)} from ${townLink(net.P[call])}, ${clock(net.T[call])}</h2>` : '')
    + (all.length ? `<div class="acts">${sources(trip)}</div>${far.length ? `<p class="sub">Leaves together with ${net.isTrain(trip) ? 'cars' : 'buses'} to ${far.slice(0, 8).map(esc).join(', ')}</p>` : ''}${all.map(({ web, part }) => canvas(web, part)).join('')}` : links(trip, call, undefined, also) + canvas(net.drawRun(trip, call), { from: call, to: net.start[trip + 1] - 1 })); draw(el);
}
/** One journey: every ride, and the changes between them. */
export function openJourney(el, j) {
  const at = (a, b) => { const p = station(a), q = station(b); return !p && !q ? '' : net.stn[a] === net.stn[b] ? ` Both use ${p}.` : `${p ? ` Arrives at ${p}.` : ''}${q ? ` Leaves from ${q}.` : ''}`; };
  el.innerHTML = j.legs.map((l, i) => { const prev = j.legs[i - 1]; return `${prev ? `<p class="chg">Change at ${townLink(net.P[l.from])}, ${span(l.dep - prev.arr)}.${at(prev.to, l.from)}</p>` : ''}${j.legs.length > 1 ? `<h2>${about(l)}</h2>` : ''}${links(l.trip, l.from, l.to)}${canvas(net.drawRun(l.trip, l.from, l.to), { from: l.from, to: l.to })}`; }).join(''); draw(el);
}

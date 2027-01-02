// The ways from one place to another.
import { net, $, tables, places, esc, clock, span, early, dayMark, doubt, guess, href, ridden, swatch, mode, firmsIn, brief, lineHref, viaText, byNote, sortBy, heads, bar, fill, dayChoice, modeChoice, afterChoice, orderChoice, NOTE, firmKey } from './ui.js?v=9e45d37f';
import { dayOf, MANY } from './timetables.js?v=9e45d37f';
import { openJourney } from './trip.js?v=9e45d37f';

const COLUMNS = [['dep', 'Departs', j => early(j.dep)], ['arr', 'Arrives', j => early(j.arr)], ['time', 'Time', j => j.duration], ['chg', 'Changes', j => j.legs.length], ['route', 'Route', j => net.journeyVia(j).map(p => places[p].name).join() || '\uffff']];
/** The towns where one changes, and what is not the train itself: 'by ferry Oakland to San Francisco' */
const changes = j => j.legs.slice(0, -1).map(l => net.P[l.to]), aside = l => net.carriedOn(l.from, l.to).map(o => `${byNote(o)} ${esc(places[net.P[o.a]].name)} to ${esc(places[net.P[o.b]].name)}`);
let found = {};      // sorting must not search again

/** o: { mode, day, after, max: rides at most, sort, all, from, to: the stations of the cities that were asked for } */
export function routesPage(a, b, o) {
  const out = $('#results'), names = [o.from?.label || a.label, o.to?.label || b.label]; document.title = `${a.label} to ${b.label}, 1948`;
  const find = changes => { const key = [a.id, b.id, o.mode, o.day, changes].join(); if (found.key !== key) found = { key, list: net.routes(a.id, b.id, { mode: o.mode, dow: o.day === 'weekday' ? null : dayOf(o.day), changes }) }; return [...found.list]; };
  let js = find(o.max ? +o.max - 1 : undefined);
  if (o.from) js = js.filter(j => net.stn[j.legs[0].from] === o.from.station); if (o.to) js = js.filter(j => net.stn[j.legs.at(-1).to] === o.to.station); if (o.after) js = js.filter(j => early(j.dep) >= early(o.after * 60));
  const sort = o.sort || 'dep'; sortBy(js, COLUMNS, sort); const total = js.length, top = net.best(js), whole = o.all || top.size === total; const missed = !whole && js.some(j => j.legs.length === 1 && !top.has(j)); if (!whole) js = js.filter(j => top.has(j)); const quick = Math.min(...js.map(j => j.duration));
  const row = i => {
    const j = js[i], n = j.legs.length - 1, low = j.legs.some(l => net.conf[l.trip] === 2);
    return `<tr class="trip" data-i="${i}"><td class="t"><button class="exp" aria-expanded="false">${clock(j.dep)}</button>${low ? ' ' + doubt : ''}${j.legs.map(l => guess(l.trip)).find(Boolean) || ''}</td><td class="t">${clock(j.arr)}${dayMark(j.arr)}</td><td class="meta">${span(j.duration)}${j.duration === quick && js.length > 1 ? ' <span class="opt">fastest</span>' : ''}</td><td class="meta">${n ? `${n} change${n > 1 ? 's' : ''}<div class="sub">${changes(j).map(p => esc(places[p].name)).join(', ')}</div>` : 'Direct'}</td><td class="wide">${j.legs.map(l => `<span class="legs">${[ridden(l.trip, l.from, l.to), ...aside(l)].join(', ')}</span>`).join('')}<div class="sub">${viaText(net.journeyVia(j).filter(p => !changes(j).includes(p)))}</div></td></tr>`;
  };
  const other = all => { const q = new URLSearchParams(location.search); if (all) q.set('all', '1'); else q.delete('all'); return esc('?' + q); }, n_ = total.toLocaleString('en');
  const count = top.size === total ? `${n_} option${total > 1 ? 's' : ''}` : whole ? `All ${n_} options. <a href="${other(false)}">Show only the best ${top.size}</a>` : `The best ${top.size} of ${n_} options${js.some(j => j.legs.length === 1) ? missed ? ', with the direct ones that are not a day slower' : ', with every direct one' : ''}. <a href="${other(true)}">Show all ${n_}</a>`;
  const lines = [true, false].filter(train => !o.mode || train === (o.mode === 'train')).map(train => tables.pair(a.id, b.id, train)).filter(p => p.ways.length), listed = lines.length ? `<ul class="direct">${lines.map(p => { const l = firmsIn(p); return `<li>${mode(tables.modeOf(p))} ${swatch(...l)}<a href="${esc(lineHref(p, { day: o.day }))}">Timetable of all direct ${MANY[tables.modeOf(p)]}</a> <span class="opt">${p.ways.length > 1 ? `${p.ways.length} ways, ` : ''}${l.slice(0, 3).map(f => esc(brief(f))).join(', ')}${l.length > 3 ? ` +${l.length - 3}` : ''}</span></li>`; }).join('')}</ul>` : '';
  out.innerHTML = `<h1>${esc(names[0])} to ${esc(names[1])}</h1>${o.from || o.to ? `<p class="sub"><a href="${esc(href({ from: a.slug, to: b.slug }))}">Use any station</a></p>` : ''}${bar({ ...o, day: o.day === 'weekday' ? '' : o.day, sort: sort.replace('-', '') }, [modeChoice, ['day', 'Day', dayChoice[2].filter(d => d[0]).map(([v, t]) => [v === 'weekday' ? '' : v, t])], afterChoice, ['max', 'Changes', [['', 'As needed'], ['3', 'Up to 2'], ['2', 'Up to 1'], ['1', 'Direct only']]], orderChoice(COLUMNS)])}` +
    (js.length ? `${listed}${firmKey([...lines.flatMap(p => firmsIn(p).slice(0, 3)), ...js.flatMap(j => j.legs.flatMap(l => tables.firmsBetween(l.from, l.to).slice(0, 3)))])}<p class="sub count">${count}</p><table class="board routes">${heads(COLUMNS, sort)}<tbody></tbody></table>${NOTE}`
      : `<p class="msg">${['No direct service', 'No route with one change', 'No route with two changes'][o.max - 1] || 'No route with up to four changes'} was found${o.mode || o.day || o.after || o.from || o.to ? ' with these settings. Widen the choices above.' : `. See <a href="${esc(href({ from: a.slug }))}">all departures from ${esc(a.label)}</a>.`}</p>`);
  fill($('.routes'), js.length, row, (i, el) => openJourney(el, js[i]));
}

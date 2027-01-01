// The departures of a place: which ways it can be left, and every train and bus.
import { net, $, esc, clock, early, limits, doubt, doubtAt, guess, heading, href, kindOf, numbered, nameLink, townLink, company, firmAt, station, viaText, sortBy, heads, bar, fill, dayChoice, modeChoice, afterChoice, orderChoice, NOTE, firmKey } from './ui.js?v=54dc5309';
import { word } from './network.js?v=54dc5309';
import { dayOf } from './timetables.js?v=54dc5309';
import { directions } from './directions.js?v=54dc5309';
import { openDeparture } from './trip.js?v=54dc5309';

/** Where the train or bus began; nothing if it begins here. */
const originOf = r => r.starts.filter(c => net.P[c] < 0 || net.P[c] !== net.P[r.call]).map(c => net.stopName(c)).join(' / ');
const endsOf = r => r.ends.map(c => net.stopName(c)).join(' / ');
/** The same with the ferry or bus that the last way goes by, or the first one from here: said once for all that stand before it. */
const endsBy = r => r.ends.map((c, i) => esc(net.stopName(c)) + (r.by?.[i] && r.by[i + 1] !== r.by[i] ? ` <span class="opt">via ${r.by[i]}</span>` : '')).join(' / ');
const RUN = { Daily: 9, 'Not given': 9 };
const COLUMNS = [['dep', 'Departs', r => early(r.min)], ['orig', 'Origin', r => originOf(r) || net.stopName(r.call)], ['dest', 'Destination', r => endsOf(r)], ['dir', 'Direction', r => net.bearing(r.call) || '\uffff'], ['svc', 'Service', r => kindOf(r.trip, r.call) + ' ' + (net.numberAt(r.trip, r.call) || '\uffff')], ['op', 'Operator', r => firmAt(r.call) || '\uffff'], ['runs', 'Restriction', r => (RUN[r.days] ?? 5) + r.days]];
/** The station a train leaves from, or -1. The number may stand in only one of the tables. */
const halt = r => [r, ...r.also].filter(o => net.isTrain(o.trip)).map(o => net.stn[o.call]).find(k => k >= 0) ?? -1;

/** o: { mode, day, after, sort, station: its address, halt: the station of the city that was asked for } */
export function boardPage(place, o) {
  const title = o.halt?.label || place.label, out = $('#results'); document.title = `${title} departures, 1948`;
  let rows = net.departures(place.id, { mode: o.mode, dow: dayOf(o.day) }); if (o.after) rows = rows.filter(r => early(r.min) >= early(o.after * 60));
  // the stations of a city, to choose from
  const at = new Map(); for (const r of rows) if (net.isTrain(r.trip) && !r.feed) at.set(halt(r), (at.get(halt(r)) || 0) + 1);
  const stations = at.size > 1 || o.station ? [...at].filter(([k]) => k >= 0).sort((x, y) => y[1] - x[1]) : [], pick = (v, name, n) => `<span><a href="${esc(href({ from: place.slug, station: v, mode: v ? '' : o.mode, day: o.day, after: o.after }))}"${o.station === v ? ' aria-current="true"' : ''}>${esc(name)}</a>${n ? ` <span class="opt">${n}</span>` : ''}</span>`;
  const menu = stations.length > 1 || o.station ? `<nav class="stations" aria-label="Stations"><span>Station</span> ${[pick('', 'All'), ...stations.map(([k, n]) => pick(word(net.stations[k]), net.stations[k], n)), ...(at.get(-1) ? [pick('none', 'Not known', at.get(-1))] : [])].join(' ')}</nav>` : '';
  rows = o.station ? rows.filter(r => net.isTrain(r.trip) && !r.feed && (o.station === 'none' ? halt(r) < 0 : halt(r) >= 0 && word(net.stations[halt(r)]) === o.station)) : net.once(rows);
  const sort = o.sort || 'dep'; sortBy(rows, COLUMNS, sort);

  const where = r => { if (r.feed) return ''; const named = (stations.length || !net.isTrain(r.trip)) && net.stn[r.call] >= 0 ? station(r.call) : '', more = (r.again || []).map(c => `${named && net.stn[c] >= 0 ? `then ${esc(net.stations[net.stn[c]])}` : 'again at'} ${clock(net.T[c])}`); return named || more.length ? `<div class="sub">${[named, ...more].filter(Boolean).join(', ')}</div>` : ''; };
  const row = i => {
    const r = rows[i], x = r.trip, via = net.byWay(r), name = [r, ...r.also].map(o => nameLink(o.trip, o.call)).find(Boolean), from = originOf(r);      // the name may stand in only one of the tables
    return `<tr class="trip" data-i="${i}"><td class="t"><button class="exp" aria-expanded="false">${clock(r.min)}</button>${net.conf[x] === 2 ? ' ' + doubt : doubtAt(r.call)}${guess(x)}</td><td class="meta" data-l="From">${from && !r.feed ? esc(from) : `<b>${esc(net.stopName(r.feed ? r.feed.from : r.call))}</b>`}${r.feed ? `<div class="sub">bus to ${townLink(net.P[r.call])}, train at ${clock(net.T[r.call])}</div>` : ''}</td><td class="to">${endsBy(r)}${via.length ? `<div class="sub">${viaText(via)}</div>` : ''}</td><td class="meta dir">${heading(net.bearing(r.call), net.isTrain(x))}</td><td class="meta">${numbered(x, net.numberAt(x, r.call), r.call)}${net.barred(r.call) ? '<div class="sub">stops here only to let passengers off</div>' : ''}${name ? `<div class="sub">${name}</div>` : ''}</td><td class="meta">${company(firmAt(r.call))}${where(r)}</td><td class="meta">${limits(r.days)}</td></tr>`;
  };
  out.innerHTML = `<h1>Departures from ${esc(title)}</h1>${bar({ ...o, sort: sort.replace('-', '') }, [modeChoice, dayChoice, afterChoice, orderChoice(COLUMNS)])}${menu}` +
    (rows.length ? `<div id="ways"></div>${firmKey(rows.map(r => firmAt(r.call)))}<p class="sub count">${rows.length.toLocaleString('en')} departure${rows.length > 1 ? 's' : ''}</p><table class="board">${heads(COLUMNS, sort)}<tbody></tbody></table>${NOTE}`
      : `<p class="msg">${o.mode || o.day || o.after || o.station ? 'Nothing leaves with these settings. Widen the choices above.' : 'No departures are listed here. Services may only end at this place.'}</p>`);
  if (rows.length) directions($('#ways'), place.id, rows.filter(r => !r.feed), o); fill($('.board'), rows.length, row, (i, el) => openDeparture(el, rows[i]));
}

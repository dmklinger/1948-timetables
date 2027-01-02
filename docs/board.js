// The departures of a place: which ways it can be left, and every train and bus. All of it stands ready in the file of the town (rows.js); the trains themselves are loaded when a row is opened.
import { $, esc, who, ready, clock, early, limits, doubt, guessed, heading, href, kindWord, mode, company, stationName, sortBy, heads, bar, fill, dayChoice, modeChoice, afterChoice, orderChoice, NOTE, firmKey } from './ui.js?v=54dc5309';
import { word, COMPASS } from './network.js?v=54dc5309';
import { runsOn } from './timetables.js?v=54dc5309';
import { directions } from './directions.js?v=54dc5309';
import { openDeparture } from './trip.js?v=54dc5309';

const firmOf = r => who.ops[r.firm - 1], endsOf = r => r.to.map(([l]) => l).join(' / ');
/** The same with the ferry or bus that the last way goes by, or the first one from here: said once for all that stand before it. */
const endsBy = r => r.to.map(([l, by], i) => esc(l) + (by && r.to[i + 1]?.[1] !== by ? ` <span class="opt">via ${by}</span>` : '')).join(' / ');
const RUN = { Daily: 9, 'Not given': 9 };
const COLUMNS = [['dep', 'Departs', r => early(r.min)], ['orig', 'Origin', r => r.from || r.here], ['dest', 'Destination', endsOf], ['dir', 'Direction', r => COMPASS[r.way - 1] || '\uffff'], ['svc', 'Service', r => kindWord(r.what, r.train) + ' ' + (r.no || '\uffff')], ['op', 'Operator', r => firmOf(r) || '\uffff'], ['runs', 'Restriction', r => (RUN[r.days] ?? 5) + r.days]];

/** board: the town (rows.js); o: { mode, day, after, sort, station: its address } */
export function boardPage(board, o) {
  const out = $('#results'), shown = board.rows.filter(r => (!o.mode || r.kind === o.mode) && runsOn(r.mask, o.day) && (!o.after || early(r.min) >= early(o.after * 60)));
  // the stations of a city, to choose from
  const at = new Map(); for (const r of shown) if (r.train && !r.feed) at.set(r.halt, (at.get(r.halt) || 0) + 1);
  const stations = at.size > 1 || o.station ? [...at].filter(([k]) => k).sort((x, y) => y[1] - x[1]) : [], halt = o.station && o.station !== 'none' ? board.rows.find(r => word(r.halt) === o.station)?.halt : '', title = halt ? `${halt}, ${board.label}` : board.label; document.title = `${title} departures, 1948`;
  const pick = (v, name, n) => `<span><a href="${esc(href({ from: board.slug, station: v, mode: v ? '' : o.mode, day: o.day, after: o.after }))}"${o.station === v ? ' aria-current="true"' : ''}>${esc(name)}</a>${n ? ` <span class="opt">${n}</span>` : ''}</span>`;
  const menu = stations.length > 1 || o.station ? `<nav class="stations" aria-label="Stations"><span>Station</span> ${[pick('', 'All'), ...stations.map(([k, n]) => pick(word(k), k, n)), ...(at.get('') ? [pick('none', 'Not known', at.get(''))] : [])].join(' ')}</nav>` : '';
  // a train that calls twice in a city stands there once, with its other times; at a station of its own each call is a departure
  const there = new Set(shown.map(r => r.i)), again = r => o.station ? [] : shown.filter(q => q.late === r.i), rows = shown.filter(r => o.station ? r.train && !r.feed && (o.station === 'none' ? !r.halt : word(r.halt) === o.station) : !there.has(r.late));
  const sort = o.sort || 'dep'; sortBy(rows, COLUMNS, sort);

  const where = r => { if (r.feed) return ''; const named = (stations.length || !r.train) && r.station ? stationName(r.station, r.usual) : '', more = again(r).map(q => `${named && q.station ? `then ${esc(q.station)}` : 'again at'} ${clock(q.min)}`); return named || more.length ? `<div class="sub">${[named, ...more].filter(Boolean).join(', ')}</div>` : ''; };
  const row = i => {
    const r = rows[i], link = (o, words) => `<a href="${esc(href(o))}">${esc(words)}</a>`;
    return `<tr class="trip" data-i="${i}"><td class="t"><button class="exp" aria-expanded="false">${clock(r.min)}</button>${r.doubt ? ' ' + doubt : ''}${guessed(r.guess, r.said)}</td><td class="meta" data-l="From">${r.from && !r.feed ? esc(r.from) : `<b>${esc(r.here)}</b>`}${r.feed ? `<div class="sub">bus to ${link({ from: r.feed.slug }, r.feed.town)}, train at ${clock(r.feed.t)}</div>` : ''}</td><td class="to">${endsBy(r)}${r.via.length ? `<div class="sub">via ${r.via.map(esc).join(', ')}</div>` : ''}</td><td class="meta dir">${heading(COMPASS[r.way - 1], r.train)}</td><td class="meta">${mode(r.train, `${kindWord(r.what, r.train)}${r.no ? ' ' + esc(r.no) : ''}`)}${r.barred ? '<div class="sub">stops here only to let passengers off</div>' : ''}${r.title ? `<div class="sub">${link({ trip: r.slug }, r.title)}</div>` : ''}</td><td class="meta">${company(firmOf(r))}${where(r)}</td><td class="meta">${limits(r.days)}</td></tr>`;
  };
  out.innerHTML = `<h1>Departures from ${esc(title)}</h1>${bar({ ...o, sort: sort.replace('-', '') }, [modeChoice, dayChoice, afterChoice, orderChoice(COLUMNS)])}${menu}` +
    (rows.length ? `<div id="ways"></div>${firmKey(rows.map(firmOf))}<p class="sub count">${rows.length.toLocaleString('en')} departure${rows.length > 1 ? 's' : ''}</p><table class="board">${heads(COLUMNS, sort)}<tbody></tbody></table>${NOTE}`
      : `<p class="msg">${o.mode || o.day || o.after || o.station ? 'Nothing leaves with these settings. Widen the choices above.' : 'No departures are listed here. Services may only end at this place.'}</p>`);
  const open = (i, el) => { el.innerHTML = '<p class="sub">Loading the train\u2026</p>'; ready().then(() => { if (el.isConnected) openDeparture(el, rows[i]); }).catch(e => { console.error(e); el.innerHTML = '<p class="sub">This train could not be loaded. Close it and try again.</p>'; }); };
  if (rows.length) directions($('#ways'), board, rows.filter(r => !r.feed), o); fill($('.board'), rows.length, row, open);
}

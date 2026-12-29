// Lists to browse: the operators, the timetables, and the trains that join and split.
import { net, $, tables, esc, many, clock, early, company, brief, mode, swatch, firmsIn, lineName, lineLink, viaText, tripLink, numbered, sortBy, bar, listTable, fillList, fullName, companyFull, firmKey } from './ui.js?v=54dc5309';

const kind = o => ['mode', 'Show', [['', 'Trains'], ['bus', 'Buses']]], bus = o => o.mode === 'bus';
/** One list: its title, what it holds, its columns (listTable), how it is sorted at first, and what stands above it. */
const page = (title, what, list, cols, sort, o, lead = '') => {
  document.title = `${title}, 1948`; const rows = sortBy(list.slice(), cols, sort); $('#results').innerHTML = `<h1>${title} ${mode(!bus(o))}</h1>${bar(o, [kind(o)])}${lead}<p class="sub count">${rows.length.toLocaleString('en')} ${what}</p>${listTable(cols, sort)}`; fillList($('.list'), cols, rows);
};
/** The key of a list, the companies in the order of their short names. */
const keyOf = firms => firmKey([...new Set(firms)].filter(Boolean).sort((a, b) => brief(a).localeCompare(brief(b))));
const week = s => tables.count(s, 'weekday');
/** What is said of a section of line wherever several are listed: its towns, by what way where there are several between them, its operator. */
export const LINES = [['line', 'Timetable', s => lineName(s), s => swatch(...firmsIn(s)) + lineLink(s) + (tables.has(s) ? '' : ` <span class="opt">one ${tables.modeOf(s)}</span>`) + (s.via?.length ? ` <span class="opt">${viaText(s.via)}</span>` : '')], ['op', 'Operator', s => firmsIn(s)[0] || '\uffff', s => { const l = firmsIn(s); return esc(brief(l[0] || 'Unknown operator')) + (l.length > 1 ? ` <span class="opt">+${l.length - 1}</span>` : ''); }],
  ['stops', 'Stations', s => s.stops.length, s => s.stops.length], ['trips', 'On a weekday', s => week(s)[0] + week(s)[1], s => week(s).some(Boolean) ? week(s).join(' and ') : 'none']];

/** What an operator runs: its buses, or its trains; one that has no trains is listed for its boats. */
const ran = (f, o) => bus(o) ? f.buses : f.trains || f.boats;
export const operatorsPage = o => page('Operators', 'operators', [...tables.companies().values()].filter(f => ran(f, o)), [
  ['name', 'Operator', f => fullName(f.name), f => companyFull(f.name)], ['trips', bus(o) ? 'Buses' : 'Trains', f => ran(f, o), f => !bus(o) && !f.trains ? many(f.boats, 'boat') : ran(f, o).toLocaleString('en')], ['lines', 'Sections of line', f => f.lines.length, f => f.lines.length], ['named', 'Trains with a name', f => new Set(f.named.map(v => v.title)).size, f => new Set(f.named.map(v => v.title)).size || ''],
], o.sort || '-trips', o);

export const timetablesPage = o => page('Timetables', 'timetables', tables.list().filter(s => s.train !== bus(o)), LINES, o.sort || '-trips', o, keyOf(tables.list().filter(s => s.train !== bus(o)).map(s => firmsIn(s)[0])));

export function trainsPage(o) {
  const all = net.trips.filter(v => net.forks(v) && net.isTrain(v.runs[0]) !== bus(o)).map(v => ({ v, ...net.headOf(v), lanes: net.branches(v), firm: net.ownerOf(v) })).filter(s => s.lanes);
  const names = net.titles.filter(Boolean).filter(t => net.named(t).length).sort((a, b) => a.localeCompare(b)), lead = bus(o) ? '' : `<details class="names_"><summary>All trains with a name (${names.length})</summary><p class="lines">${names.map(t => tripLink(net.named(t)[0])).join(', ')}</p></details>`;
  page(bus(o) ? 'Buses with timed connections' : 'Trains that join and split', bus(o) ? 'buses' : 'trains', all, [
    ['dep', 'Departs', s => early(s.dep), s => tripLink(s.v, s.v.title ? esc(s.v.title) + ', ' + clock(s.dep) : clock(s.dep))], ['from', 'From', s => net.stopName(s.first), s => esc(net.stopName(s.first))], ['dest', 'To', s => net.stopName(s.last), s => esc(net.stopName(s.last))], ['svc', 'Service', s => net.numberOf(s.v) || '\uffff', s => numbered(s.v.runs[0], net.numberOf(s.v))], ['op', 'Operator', s => s.firm, s => company(s.firm)], ['lanes', 'Branches', s => s.lanes, s => s.lanes],
  ], o.sort || '-lanes', o, lead + keyOf(all.map(s => s.firm)));
}

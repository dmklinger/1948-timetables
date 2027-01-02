// The two search fields: places, stations, trains, timetables and operators.
import { word, stateName } from './network.js?v=9e45d37f';
import { places, $, net, tables, placesReady, ready, esc, href, brief, callName, lineName, lineHref, wayHref, viaText, firmsIn, mode, swatch, fullName, plainly } from './ui.js?v=9e45d37f';

const plain = s => s.normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f'’.]/g, '').replace(/\bsaint\b/g, 'st').replace(/\bmount\b/g, 'mt').replace(/\bfort\b/g, 'ft').replace(/[^a-z0-9]+/g, ' ').trim();
const STATES = Object.fromEntries(Object.entries(stateName).map(([k, v]) => [k, plain(v)]));
const plains = new Map(), nameOf = p => plains.get(p) ?? plains.set(p, plain(p.name)).get(p);

function near(a, b, max) {      // edit distance, given up beyond max
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const next = [i]; let low = i;
    for (let j = 1; j <= b.length; j++) { next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] !== b[j - 1])); low = Math.min(low, next[j]); }
    if (low > max) return max + 1; row = next;
  }
  return row[b.length];
}
/** The places that fit a text, the likeliest first. */
export function match(text, limit = 8) {
  const q = plain(text); if (!q) return [];
  const forms = [[q, null]], w = q.split(' ');      // "portland me", "portland maine"
  for (let i = 1; i < w.length; i++) {
    const tail = w.slice(i).join(' '), st = Object.keys(STATES).filter(s => s.toLowerCase() === tail || STATES[s].startsWith(tail));
    if (st.length) forms.push([w.slice(0, i).join(' '), st]);
  }
  const out = [];
  for (const p of places) if (p.count > 0) {
    let s = 0;
    for (const [f, st] of forms) {
      if (st && !st.includes(p.state)) continue;
      const k = nameOf(p) === f ? 4 : nameOf(p).startsWith(f) ? 2 : nameOf(p).includes(' ' + f) ? 1 : 0; if (k) s = Math.max(s, k + (st ? 3 : 0));
    }
    if (s) out.push([s * 1.2 + Math.log10(p.count) * 2 - (p.known ? 0 : 2.5), p]);
  }
  if (!out.length && q.length > 3) for (const p of places) if (p.known && p.count > 2) { const most = q.length > 6 ? 2 : 1, d = near(q, nameOf(p), most); if (d <= most) out.push([Math.log10(p.count) - 2 * d, p]); }
  return out.sort((a, b) => b[0] - a[0]).slice(0, limit).map(x => x[1]);
}

/** Is a text the name of this place with its state, written out or not: 'fayetteville ar', 'portland maine', 'fayetteville a'? */
const whole = (p, q) => { const rest = q.startsWith(nameOf(p) + ' ') && q.slice(nameOf(p).length + 1); return !!rest && (p.state.toLowerCase() === rest || !!STATES[p.state]?.startsWith(rest)); };
/** An item of a list: { label, rail: what it is, for mode(), by: whose it is, kind: the word behind that, go: its address }; an operator has firms, and a place slug, count and id instead. */
const starts = (l, w) => w.every(v => l.some(x => x.startsWith(v)));
/** Does a town, as wordsOf() has it, fit these words? The first one belongs to its name: 'al' is Albany, not every town in Alabama. */
const fits = ({ name, all }, w) => name.some(x => x.startsWith(w[0])) && starts(all, w);
/** Two places in a text, wherever it is divided: 'chicago seattle', 'chicago to seattle' */
const halves = w => Array.from({ length: Math.max(0, w.length - 1) }, (_, k) => [w.slice(0, k + 1), w.slice(k + 1)]);
const wordsOf = p => { const name = p >= 0 ? nameOf(places[p]).split(' ') : []; return { name, all: p >= 0 ? [...name, places[p].state.toLowerCase(), ...(STATES[places[p].state] || '').split(' ')] : [] }; };
/** A number that a train has in its name, in figures as well: the Twentieth Century Limited is found as 20th Century, the Forty-Second Street Express as 42nd Street. */
const ONES = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth'.split(' '), TENS = ['twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const inFigures = t => { const w = plain(t).split(' '), out = []; for (let i = 0; i < w.length; i++) { const ten = TENS.indexOf(w[i]) + 2, one = ONES.indexOf(w[ten > 1 ? i + 1 : i]) + 1; if (!one || ten > 1 && one > 9) { out.push(w[i]); continue; } const n = (ten > 1 ? 10 * ten : 0) + one, k = n % 10, teen = n > 10 && n < 14; out.push(n + (teen ? 'th' : ['th', 'st', 'nd', 'rd'][k] || 'th')); if (ten > 1) i++; } const s = out.join(' '); return s === plain(t) ? '' : ' ' + s; };
let index = null;
/** Everything but places, made ready once. */
function known() {
  if (index || !net) return index; const pick = v => { const h = net.headOf(v); return { v, bus: !net.isTrain(v.runs[0]), no: v.part ? [net.numberOf(v)] : net.figures(v.runs[0]), from: wordsOf(net.P[h.first]), to: wordsOf(net.P[h.last]) }; };
  return index = { names: net.titles.filter(t => t && net.named(t).length).map(t => { const v = net.named(t)[0]; return { label: t, rail: net.modeOf(v.runs[0]), v, words: ` ${plain(t)}${inFigures(t)}`, go: href({ trip: net.address(v) }) }; }), trips: net.trips.filter(v => !v.title && (net.forks(v) || net.isTrain(v.runs[0]))).map(pick), firms: [...new Set(net.ops.filter(o => tables.byService && o))].map(o => ({ label: fullName(o), names: tables.names(o).map(plain), kind: plainly(o) ? 'operator' : `operator, ${brief(o)}`, firms: [o], words: ` ${plain(o)} ${tables.names(o).map(plain).flatMap(s => [s, s.replace(/ /g, '')]).join(' ')}`, go: href({ operator: tables.firmSlug(o) }) })), lines: tables.list().map(s => ({ s, ends: tables.ends(s).map(wordsOf) })) };
}
// made ready while nobody waits, so that the first letter has its list at once
const idle = f => (window.requestIdleCallback || setTimeout)(f);
/** Fetches what the search needs: the towns at once, and then the rest. */
let asked = false; export const wanted = () => { if (asked) return; asked = true; placesReady().then(() => idle(() => match('a'))).catch(() => { asked = false; }); ready().then(() => { idle(() => known()); idle(() => stationsOf()); idle(() => offers('chicago', true)); }).catch(() => { asked = false; }); };
/** A timetable, of a section or of one way between two towns: which way it goes where there are several, and who runs it. rail: of trains, not of buses */
/** Whether a company goes by just this name: Burl, Burlington, CB&Q. */
const goesBy = (o, q) => !!o.names?.some(s => s.replace(/ /g, '') === q.replace(/ /g, ''));
const lineItem = (o, w = o) => ({ label: lineName(o), kind: viaText(w.via || []), rail: tables.modeOf(o), by: firmsIn(w)[0], go: o.ways ? wayHref(o, w) : lineHref(o) });
/** Timetables, trains with a name, operators and other trains, in this order. Two towns are offered only where they have a timetable. top: the likeliest place, whose timetables are offered with it; alone: the text is the name of a place, and not two towns. */
function others(text, top, alone) {
  const q = plain(text), all = known(); if (!all || q.length < 2) return []; if (q.length < 3) return all.firms.filter(o => goesBy(o, q)); const w = q.split(' ').filter(v => v !== 'to' && v !== 'and'), kind = ['train', 'bus', 'timetable'].includes(w[0]) ? w.shift() : '', rest = w.join(' '); if (!w.length) return []; const has = o => o.words.includes(' ' + rest), short = (a, b) => a.label.length - b.label.length, out = [], tables_ = [];
  if (kind !== 'timetable') out.push(...all.names.filter(has).sort(short).slice(0, 4)); if (!kind) out.push(...all.firms.filter(o => has(o) || goesBy(o, rest)).sort((a, b) => goesBy(b, rest) - goesBy(a, rest) || a.words.indexOf(rest) - b.words.indexOf(rest) || short(a, b)).slice(0, 3));
  // two towns: all that runs between them, by rail and by bus, whether or not a section of line ends there
  const two = alone ? [] : halves(w), towns = two.map(([a, b]) => [match(a.join(' '), 1)[0], match(b.join(' '), 1)[0]]).filter(([a, b]) => a?.known && b?.known && a !== b && nameOf(a).startsWith(w[0]) && two.some(([, l]) => nameOf(b).startsWith(l[0]))), found = towns.map(([a, b]) => [true, false].filter(train => train ? kind !== 'bus' : kind !== 'train').map(train => tables.pair(a.id, b.id, train)).filter(p => p.ways.length)).find(l => l.length) || [];
  if (found.length) tables_.push(...found.flatMap(p => p.ways.filter((w, i) => !i || w.services.length > 2).slice(0, 4).map(w => lineItem(p, w))));
  tables_.push(...all.lines.filter(({ s, ends }) => (kind !== 'bus' || !s.train) && !found.length && two.some(([a, b]) => fits(ends[0], a) && fits(ends[1], b) || fits(ends[1], a) && fits(ends[0], b))).slice(0, 4).map(o => lineItem(o.s)));
  const trip = v => ({ label: callName(v), kind: net.numberOf(v), v, rail: net.modeOf(v.runs[0]), go: href({ trip: net.address(v) }) }), fit = o => (kind !== 'train' || !o.bus) && (kind !== 'bus' || o.bus);
  if (w.length === 1 && /^\d+$/.test(w[0])) out.push(...all.trips.filter(o => fit(o) && o.no.includes(w[0])).slice(0, 8).map(o => trip(o.v))); else if (two.length && kind !== 'timetable') out.push(...all.trips.filter(o => fit(o) && net.forks(o.v) && two.some(([a, b]) => fits(o.from, a) && fits(o.to, b))).slice(0, 4).map(o => trip(o.v)));
  // the timetables of a town: those that end there, or where none does those that pass
  if (top && !out.length && !tables_.length && nameOf(top).startsWith(rest.split(' ')[0])) { const pass = (tables.byPlace.get(top.id) || []).filter(s => tables.has(s)), end = pass.filter(s => tables.ends(s).includes(top.id)), l = end.length ? end : pass, size = s => tables.count(s).reduce((a, b) => a + b, 0); l.sort((a, b) => size(b) - size(a)); const rail = l.filter(s => s.train).slice(0, 3); tables_.push(...[...rail, ...l.filter(s => !s.train).slice(0, 5 - rail.length)].map(s => lineItem(s))); }
  return [...tables_, ...out];
}
/** Railroad stations of the cities that have more than one, busiest first: 'chicago union', 'union station chicago', 'grand central' */
let halts = null;
export function stationsOf() {
  if (halts || !net) return halts || [];
  const m = new Map(); for (let c = 0; c < net.start[net.printed]; c++) if (net.stn[c] >= 0 && net.P[c] >= 0 && net.isTrain(net.tripOf[c])) { const k = net.P[c] * 1e5 + net.stn[c]; m.set(k, (m.get(k) || 0) + 1); }
  const all = [...m].map(([k, count]) => { const p = places[Math.floor(k / 1e5)], name = net.stations[k % 1e5]; return { ...p, count, station: k % 1e5, sslug: word(name), sname: name, label: `${name}, ${p.label}`, words: plain(`${name} ${p.name} ${p.state} ${STATES[p.state] || ''}`).split(' ') }; });
  const per = new Map(); for (const h of all) per.set(h.id, (per.get(h.id) || 0) + 1); return halts = all.filter(h => per.get(h.id) > 1).sort((a, b) => b.count - a.count);
}
function stationsLike(text, top) {
  const q = plain(text); if (q.length < 3) return []; const w = q.split(' '), all = stationsOf(), full = all.filter(h => starts(h.words, w) && w.some(v => plain(h.sname).split(' ').some(x => x.startsWith(v)))), city = top && top.count > 20 && nameOf(top).startsWith(q) ? all.filter(h => h.id === top.id) : [];
  const rank = h => h.count * (plain(h.sname).startsWith(w[0]) || plain(h.name).startsWith(w[0]) ? 3 : 1); return full.length && !city.length ? full.sort((a, b) => rank(b) - rank(a)).slice(0, 6) : city.slice(0, 5);
}
const FIRST = 4;      // so many places stand before the timetables and trains
/** What fits a text, in the order of the list. any: timetables, trains and operators as well as places. What has just that name comes first, and of what fits as well a place always before a train: the places with that name, the timetables, trains and operators with it, the places that begin with it, all else. */
function offers(text, any) {
  const q = plain(text), found = match(text), top = found[0], just = o => plain(o.label) === q || goesBy(o, q), alone = found.some(p => whole(p, q) || nameOf(p) === q), more = any ? others(text, top, alone) : [], halts = stationsLike(text, top), sure = top && top.count > 20 && (alone || nameOf(top).startsWith(q));
  const same = found.filter(p => whole(p, q) || nameOf(p) === q).slice(0, more.length ? FIRST : 9), begin = found.filter(p => !same.includes(p) && nameOf(p).startsWith(q)).slice(0, Math.max(0, (more.length ? FIRST : 9) - same.length)), own = sure ? halts.filter(h => h.id === top.id) : [], under = l => l.flatMap(p => p === top ? [p, ...own] : [p]);
  const lead = [...under(same), ...more.filter(just), ...under(begin)], rest = found.filter(p => !same.includes(p) && !begin.includes(p) && (!alone || nameOf(p).includes(q))); return [...lead, ...halts.filter(h => !own.includes(h) && !alone), ...more.filter(o => !just(o)), ...rest].slice(0, 12);
}

/** A search field with its list. */
export function field(input, list, any) {
  let items = [], at = -1; const state = { place: null, set(p) { state.place = p; input.value = p ? p.label : ''; close(); } };
  function close() { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); at = -1; }
  function move(i) { at = i; [...list.children].forEach((li, j) => li.setAttribute('aria-selected', j === i)); if (i >= 0) { input.setAttribute('aria-activedescendant', `${list.id}-${i}`); list.children[i].scrollIntoView({ block: 'nearest' }); } }
  async function open() {
    await placesReady(); if (document.activeElement !== input) return; if (!plain(input.value)) return close(); items = offers(input.value, any);
    const whose = p => { const o = p.by || p.v && net.ownerOf(p.v); return o ? ` <span class="whose_">${swatch(o)}${esc(brief(o))}</span>` : ''; };
    list.innerHTML = items.length ? items.map((p, i) => `<li role="option" id="${list.id}-${i}" aria-selected="false"${p.station !== undefined && i && items[i - 1].id === p.id ? ' class="in"' : ''}>${p.firms ? swatch(...p.firms) : ''}${esc(p.label)}${p.rail === undefined ? '' : ` ${mode(p.rail)}`}${whose(p)}${p.kind ? ` <span class="opt">${esc(p.kind)}</span>` : ''}</li>`).join('') : `<li class="none">${any ? 'Nothing' : 'No place'} has that name</li>`;
    list.hidden = false; input.setAttribute('aria-expanded', 'true'); if (items.length) move(0); else at = -1;
  }
  input.addEventListener('input', () => { state.place = null; $('#form-error').textContent = ''; open().catch(() => {}); });
  input.addEventListener('focus', () => { input.select(); wanted(); });
  input.addEventListener('keydown', e => {
    if (list.hidden) { if (e.key === 'ArrowDown') { e.preventDefault(); open(); } return; }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (items.length) move((at + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length); }
    else if (e.key === 'Escape') { e.preventDefault(); close(); } else if ((e.key === 'Enter' || e.key === 'Tab') && items[at]) state.set(items[at]);
  });
  list.addEventListener('mousedown', e => { e.preventDefault(); const i = [...list.children].indexOf(e.target.closest('[role=option]')); if (items[i]) state.set(items[i]); });
  input.addEventListener('blur', close);
  /** What was chosen, or else what fits the text best. */
  state.resolve = () => state.place || (plain(input.value) ? offers(input.value, any)[0] || null : null); return state;
}

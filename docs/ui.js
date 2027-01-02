// What all pages share: the data once it is loaded, how a time, a town, a train, a company and a timetable are written and linked, tables that sort, fill and open, and the notes.
// A page has no version of its own of any of these. What is true of the trains themselves is in network.js and timetables.js.
import { Network, COMPASS, DAY, mod, word, FLAG, UNSURE, MEAL, BREAK, GUESS, BOARD, LEAVE } from './network.js?v=9e45d37f';
import { Timetables, DAYS, MANY } from './timetables.js?v=9e45d37f';
import { Companies } from './companies.js?v=9e45d37f';
import { shelf, filled, SHELVES } from './rows.js?v=9e45d37f';

export const $ = s => document.querySelector(s);
export const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* ---------- data ---------- */
export let places = [], net = null, tables = null, who = null, joins = {};      // joins: name of a train -> [[way, name of the train it connects with, place]]
export const bySlug = new Map();
const edition = new URL(import.meta.url).search;      // '?v=…', set by tools/stamp.mjs, so that a browser never mixes files of two editions
const json = async f => { const r = await fetch(`data/${f}.json${edition}`); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); };
/** The same of a large file, which the browser keeps in its store until there is a new edition, so that it is fetched once and not at every visit. Not on localhost, where the data may change within an edition. A browser without a store, or a full one, fetches it every time. */
const kept = async f => {
  const store = 'timetables' + edition, url = `data/${f}.json${edition}`; if (!self.caches || location.hostname === 'localhost') return json(f); let box;
  try { for (const k of await caches.keys()) if (k.startsWith('timetables') && k !== store) caches.delete(k); box = await caches.open(store); const hit = await box.match(url); if (hit) return await hit.json(); } catch { return json(f); }
  const r = await fetch(url); if (!r.ok) throw new Error(`${f}: ${r.status}`); const copy = r.clone(), o = await r.json(); box.put(url, copy).catch(() => {}); return o;
};
const once = f => { let p = null; return () => p ??= f().catch(e => { p = null; throw e; }); };      // asked for by the first page that needs it; what failed is asked for again
/** The companies, and which towns have a file of their own: every page needs these. */
export const headReady = once(() => json('head').then(h => { who = new Companies(h.ops, h); who.large = new Set(h.large); }));
/** The names of all towns. */
export const placesReady = once(() => kept('places').then(raw => {
  places = raw.map(([name, state, count, lat], id) => ({ id, name, state, count, known: lat !== undefined, label: `${name}, ${state}`, slug: word(`${name} ${state}`) }));
  for (const p of places) if (!bySlug.has(p.slug)) bySlug.set(p.slug, p); return raw;
}));
/** All trains and timetables: 5 MB at the first visit. What only shows the departures of a town does without. */
export const ready = once(() => Promise.all([placesReady(), headReady(), ...['network', 'runs', 'sections', 'connections'].map(kept)]).then(([p, , n, r, s, c]) => { net = new Network(p, n, r); tables = new Timetables(net, s); joins = c; }));
/** The departures of a town by its address (rows.js); null where nothing leaves there, or the address is of no town. */
export const townBoard = async slug => { await headReady(); const own = who.large.has(slug), f = await json(`towns/${own ? slug : shelf(slug, SHELVES)}`), b = own ? f : f[slug]; return b ? filled(b) : null; };
headReady().catch(() => {});      // reported by the page that waits for it
const libraries = {};
/** A library of others, fetched by the first page that needs it: D3 for the drawings, marked for the text about the site. */
export const library = name => libraries[name] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = `lib/${name}.min.js${edition}`; s.onload = () => ok(window[name]); s.onerror = () => { delete libraries[name]; no(new Error(name)); }; document.head.append(s); }), drawing = () => library('d3');
/** Draws again whenever the place of a drawing gets wider or narrower. */
export function onWidth(el, draw) { let was = el.clientWidth; new ResizeObserver(() => { if (el.isConnected && el.clientWidth && el.clientWidth !== was) { was = el.clientWidth; draw(); } }).observe(el); }

/* ---------- times ---------- */
export const clock = t => { const m = mod(t), h = Math.floor(m / 60); return `${h % 12 || 12}:${String(m % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
export const span = m => m < 0 ? '\u2212' + span(-m) : `${m >= 1440 ? Math.floor(m / 1440) + 'd ' : ''}${Math.floor(m % 1440 / 60)}h ${String(m % 60).padStart(2, '0')}m`;
/** '+1' when t is on a later day than base. */
export const dayMark = (t, base = 0) => { const d = Math.floor(t / DAY) - Math.floor(base / DAY); return d ? ` <span class="opt" title="${Math.abs(d)} day${Math.abs(d) > 1 ? 's' : ''} ${d > 0 ? 'later' : 'earlier'}">${d > 0 ? '+' : '\u2212'}${Math.abs(d)}</span>` : ''; };
export const early = t => mod(t - 240);      // a day begins at four in the morning: what leaves after midnight comes last
/** The days on which it runs; nothing where it runs daily, or where the days were not read. */
export const limits = d => d === 'Daily' || d === 'Not given' ? '' : d;
const HARD = UNSURE | BREAK | GUESS;
export const doubt = '<abbr title="Hard to read on the 1948 scan">?</abbr>';
/** The word beside a train that the guide does not print. */
export const guess = x => guessed(net.guess(x), net.worded(x));
export const guessed = (made, w) => { return made ? ' <abbr class="opt" title="The 1948 guide does not print this train: its times are our guess">guess</abbr>' : w ? ` <abbr class="opt" title="${w}">est.</abbr>` : ''; };
export const doubtAt = (c, odd = false) => odd || net.F[c] & HARD ? ' ' + doubt : '';
/** What is printed beside a time: the bit, the letter it has in a timetable, and what it means. */
export const MARKS = [[BOARD, 'r', 'only to take passengers on'], [LEAVE, 'd', 'only to let passengers off'], [FLAG, 'f', 'stops on signal']];
export const letters = f => MARKS.filter(([b]) => f & b), hard = f => !!(f & HARD), meal = f => !!(f & MEAL);

/* ---------- names and links ---------- */
/** An address of this site: the fields that have a value. */
export const href = o => { const q = new URLSearchParams(); for (const k in o) if (o[k]) q.set(k, o[k]); const s = String(q); return s ? '?' + s : './'; };
const a = (o, words, more = '') => `<a href="${esc(href(o))}"${more}>${words}</a>`;
export const town = p => places[p]?.label ?? '';
export const townLink = p => a({ from: places[p].slug }, esc(town(p)));
export const stopLink = c => net.P[c] >= 0 ? townLink(net.P[c]) : esc(net.stopName(c));
const inferred = '<abbr title="The table does not name the station. This is the one the railroad normally used.">*</abbr>';
export const stationName = (name, usual) => name ? `<span class="opt">${esc(name)}</span>${usual ? inferred : ''}` : '';
export const station = c => net.stn[c] < 0 ? '' : stationName(net.stations[net.stn[c]], net.usual[c]);
/** What the guide says of a stop, in words. */
export const stopNotes = f => [f & FLAG && 'flag stop', f & BOARD && 'boarding only', f & LEAVE && 'leaving only', f & MEAL && 'meal stop'].filter(Boolean).map(w => ` <span class="opt">${w}</span>`).join('');
/** By what the passengers of a train go on where that is not the train: the words, or the bus with a page of its own: SantaFe Bus. */
export const byWords = { bus: 'by bus', ferry: 'by ferry', steamer: 'by steamer', connection: 'by a connecting train' };
export const coachName = o => `${brief(net.ownerOf(o))} Bus`;
export const byNote = o => !o.by ? '' : o.coach ? tripLink(o.coach, esc(coachName(o.coach))) : byWords[o.by];
/** The trains that were no ordinary ones, as the guide marks them, and what they were. */
const KIND = { mixed: ['Mixed train', 'freight cars with a coach for passengers behind them, slow and without comforts'], motor: ['Motor car', 'a rail car that runs under its own power, without an engine'], freight: ['Freight train', 'takes passengers too'], taxi: ['Taxi', 'runs in place of the bus'], pool: ['Pool train', 'run together by Canadian National and Canadian Pacific'], plane: ['Plane', 'flown in connection with the bus'], boat: ['Boat', 'a ship whose times the Guide prints among those of the trains'] };
/** What it is: at line c, or along most of its way. */
export const kindOf = (x, c) => KIND[c === undefined ? net.kindOf(x) : net.kindAt(c)]?.[0] || (net.isTrain(x) ? 'Train' : 'Bus');
/** The same of a row whose train is not loaded: what, as Network.kindAt has it. */
export const kindWord = (what, train) => KIND[what]?.[0] || (train ? 'Train' : 'Bus');
/** What the page of a train says of its kind: the word explained, and where it is only one for a part of the way. */
export const kindNote = x => { const all = net.kindsOf(x); return all.filter((o, i) => o.kind && all.findIndex(q => q.kind === o.kind) === i).map(o => { const l = all.filter(q => q.kind === o.kind), [name, words] = KIND[o.kind]; return `${name}${all.length > 1 ? ` ${l.map(q => `${net.stopName(q.from)} to ${net.stopName(q.to)}`).join(' and ')}` : ''}: ${words}.`; }).join(' '); };
/** The mark of rail or bus: the same two colours on every page. Without words it says which of the two. kind: 'train', 'bus', 'boat' or 'plane' (Network.modeOf, Timetables.modeOf), or whether it is a train; the ships have the colour of the trains, among which they stand, the planes that of the buses. */
const MARK = { train: ['rail', 'Rail'], bus: ['bus', 'Bus'], boat: ['rail', 'Boat'], plane: ['bus', 'Plane'] }, kindIn = k => typeof k === 'string' ? k : k ? 'train' : 'bus';
export const mode = (kind, words = MARK[kindIn(kind)][1]) => `<span class="mode ${MARK[kindIn(kind)][0]}">${words}</span>`;
/** A direction (one of COMPASS) as an arrow that points there, in the colour of rail or bus. */
export const heading = (way, train) => !way ? '' : `<span class="heading" role="img" aria-label="${way}" title="${way}"><svg class="${train ? 'rail' : 'bus'}" viewBox="0 0 16 16" aria-hidden="true" style="transform:rotate(${45 * COMPASS.indexOf(way)}deg)"><path d="M8 14.5V2M3 7l5-5 5 5"/></svg></span>`;
/** '81 trains', '1 bus'; kind as for mode() */
export const many = (n, kind) => `${n.toLocaleString('en')} ${n === 1 ? kindIn(kind) : MANY[kindIn(kind)]}`;
/** 'Train 27', in the colour of rail or bus: the number a run usually has, or another one given (net.numberOf, net.numberAt); c: what it is at this line */
export const numbered = (x, no = net.no[x], c) => mode(net.isTrain(x), `${kindOf(x, c)}${no ? ' ' + esc(no) : ''}`);
/** What a train or bus is called: its name, or when it leaves and where it goes. */
export const callName = v => { const h = net.headOf(v); return v.title || `${clock(h.dep)}, ${net.stopName(h.first)} to ${net.stopName(h.last)}`; };
/** The company and the numbers of a trip, its branches and all, as they stand at the top of its page: NYC 575, or PRR 43 and NH 170; nothing where the guide gives none. */
export const runName = v => { const l = net.numbersOf(v).filter(([, n]) => n.length).map(([f, n]) => `${f ? brief(f) + ' ' : ''}${n.join(', ')}`); return l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} and ${l.at(-1)}`; };
export const tripLink = (v, words = esc(callName(v))) => a({ trip: net.address(v) }, words);
/** The name of the train that a run is from its line a to b, or on the hop from a, as a link; nothing where it has none. */
export const nameLink = (x, a, b) => { const v = net.tripOn(x, a, b); return v?.title ? tripLink(v, esc(v.title)) : ''; };
/** What one rides between two lines of a run, the colour of its company first: its name, company and number; where its cars go on in other trains each of those in turn, by its own number and with its own page, those of one name together. */
export const ridden = (x, a, b) => {
  const l = net.tripsOn(x, a, b); if (l.length < 2) { const no = net.numberAt(x, a), named = nameLink(x, a, b), all = tables.firmsBetween(a, b).slice(0, 3), firms = all.map(f => linked(f, esc(brief(f)), same(f) ? '' : ` title="${esc(fullName(f))}"`, false)).join(', '), sign = all.filter(Boolean).map(f => swatch(f)).join(''), whose = [firms, esc(no || '')].filter(Boolean).join(' '); return `${numbered(x, '', a)} ${sign}${named ? `${named} (${whose})` : whose}`; }
  const by = []; for (const v of new Set(l.map(o => o.v))) { const f = net.ownerOf(v), no = net.numberOf(v), sign = swatch(f), one = tripLink(v, esc([f ? brief(f) : 'Unknown operator', no].filter(Boolean).join(' '))); if (by.length && by.at(-1).title === v.title) { const o = by.at(-1), said = s => s.replace(/<[^>]*>/g, ''); if (said(o.l.at(-1)) !== said(one)) o.l.push(one); if (!o.signs.includes(sign)) o.signs.push(sign); } else by.push({ title: v.title, l: [one], signs: [sign] }); }
  return `${numbered(x, '', a)} ${by.map(o => o.signs.join('') + (o.title ? `${esc(o.title)} (${o.l.join(', ')})` : o.l.join(', '))).join(', ')}`;
};
/** The short name of a company, for wherever it stands beside a train or a timetable: Milw, Burl, IGL. The key of the page (firmKey) says what it means. */
export const brief = o => who.short(o);
/** Its name in full: in the keys, on its own page, and in the boxes that tell more. */
export const fullName = o => who.fullName(o);
/** A square in the colour of a company. Several companies share one square, up to four of them, so that the names behind it always stand in line. */
export const swatch = (...firms) => {
  const l = [...new Set(firms.map(o => who.ink(o)))].slice(0, 4), n = l.length, share = i => `${Math.round(100 * i / n)}%`; if (n < 2) return `<span class="ink" style="background:${l[0]}"></span>`;
  return `<span class="ink" style="background:${n === 4 ? `conic-gradient(${l.map((c, i) => `${c} ${25 * i}% ${25 * i + 25}%`).join(',')})` : `linear-gradient(90deg,${l.map((c, i) => `${c} ${share(i)} ${share(i + 1)}`).join(',')})`}"></span>`;
};
/** A company with its colour, linked to its page: by its short name, by its full name alone or with the short one behind it, or, in a key, the short one first. */
const linked = (firm, words, more = '', sign = true) => firm ? a({ operator: who.slug(firm) }, (sign ? swatch(firm) : '') + words, ` class="co"${more}`) : 'Unknown operator', same = firm => brief(firm) === fullName(firm);
/** How many letters of the full name spell the short one, spaces aside: the first nine of Gold Star Line are GoldStar. 0: it does not begin with it. */
const spelt = firm => { const s = brief(firm), f = fullName(firm); let i = 0, k = 0; for (; k < s.length && i < f.length; i++) if (f[i] === s[k]) k++; else if (f[i] !== ' ') return 0; return k === s.length ? i : 0; };
/** Whether the full name begins with the short one, so that it need not be said twice: Erie Railroad, Reading Company, Gold Star Line. */
export const plainly = firm => { const i = spelt(firm); return i > 0 && !/^\S/.test(fullName(firm).slice(i)); };
export const company = firm => linked(firm, esc(brief(firm)), same(firm) ? '' : ` title="${esc(fullName(firm))}"`);
export const companyName = firm => linked(firm, esc(fullName(firm)));
export const companyFull = firm => linked(firm, esc(fullName(firm)) + (plainly(firm) ? '' : ` <span class="opt">(${esc(brief(firm))})</span>`));
/** The key of a page: the companies on it with their short names, those first that stand most often in the list; where the short one is how the full one begins, only that is bold. more: what to say behind each. Closed where there are many. */
export const firmKey = (firms, more = null) => {
  const n = new Map(); for (const f of firms) if (f) n.set(f, (n.get(f) || 0) + 1); const l = [...n].sort((x, y) => y[1] - x[1]).map(([f]) => f), list = `<ul class="key" aria-label="Operators">${l.map(f => `<li data-firm="${who.ops.indexOf(f)}">${linked(f, (i => i ? `<b>${esc(fullName(f).slice(0, i))}</b>${esc(fullName(f).slice(i))}` : `<b>${esc(brief(f))}</b> ${esc(fullName(f))}`)(spelt(f)))}${more ? ` <span class="opt">${more(f)}</span>` : ''}</li>`).join('')}</ul>`;
  return !l.length ? '' : l.length <= 8 ? list : `<details class="names_"><summary>Short names of the ${l.length} operators</summary>${list}</details>`;
};
/** Pointing at a company in the key that stands in el: lit is called with it, and with null when none is pointed at any more, so that the page can fade all that is not its own. */
export const keyLight = (el, lit) => {
  const key = el.querySelector('.key'); if (!key) return; let now = null; const point = e => { const li = e.target.closest('[data-firm]'), f = li ? who.ops[li.dataset.firm] : null; if (f !== now) lit(now = f); }, none = () => { if (now) lit(now = null); };
  for (const [kind, f] of [['pointerover', point], ['focusin', point], ['pointerleave', none], ['focusout', none]]) key.addEventListener(kind, f);
};
/** The company whose line it leaves on. */
export const firmAt = c => tables.firmAt(c);
/** The two ends of a timetable, whether it is a section or the timetable of two towns. */
export const lineName = o => (o.ends || tables.ends(o)).map(town).join(' \u2013 ');
/** Its companies, the one with the most trains first; not one that has a train or two among many. */
export const firmsIn = o => { const l = tables.firmsAll(o.ways || [o]), all = l.reduce((k, [, n]) => k + n, 0); return l.filter(([, n]) => 16 * n >= all).map(([f]) => f); };
/** Its address; for a section without a timetable the page of the train that runs there. more: other fields of the address, such as the day */
export const lineHref = (o, more = {}) => o.ways || tables.has(o) ? href({ timetable: o.ways ? o.slug : tables.address(o), ...more }) : href({ trip: net.address(tables.trip(o)) });
export const lineLink = (o, words = esc(lineName(o)), more) => `<a href="${esc(lineHref(o, more))}">${words}</a>`;
/** The address of one way of the timetable of two towns. */
export const wayHref = (pair, w, more) => lineHref(pair, { way: w && w !== pair.main ? w.key : '', ...more });
export const viaText = l => l.length ? 'via ' + l.map(p => esc(places[p].name)).join(', ') : '';

/* ---------- tables that sort and fill ---------- */
const text = (a, b) => a.localeCompare(b, 'en', { numeric: true });
/** cols: [[key, heading, value to sort by]]; sort: a key, with '-' before it for the other way round. */
export function sortBy(rows, cols, sort) {
  const down = sort[0] === '-', get = (cols.find(c => c[0] === sort.replace('-', '')) || cols[0])[2], v = new Map(rows.map(r => [r, get(r)])), first = cols[0][2], cmp = (x, y) => typeof x === 'number' ? x - y : text(x, y);
  return rows.sort((a, b) => { const c = cmp(v.get(a), v.get(b)); return (down ? -c : c) || (a.duration ?? 0) - (b.duration ?? 0) || cmp(first(a), first(b)); });
}
/** sort null: a table that keeps its order. */
export const heads = (cols, sort) => `<thead><tr>${cols.map(([k, h]) => { if (sort === null) return `<th scope="col">${h}</th>`; const on = sort.replace('-', '') === k, down = on && sort[0] === '-'; return `<th scope="col"${on ? ` aria-sort="${down ? 'descending' : 'ascending'}"` : ''}><button type="button" data-sort="${on && !down ? '-' + k : k}">${h}</button></th>`; }).join('')}</tr></thead>`;
/** A table that only lists: cols [[key, heading, value to sort by, what stands in the cell]], the first column wide. fillList puts the rows in, already sorted. */
export const listTable = (cols, sort, kind = 'list') => `<table class="board ${kind}">${heads(cols, sort)}<tbody></tbody></table>`;
export const fillList = (table, cols, rows, page) => fill(table, rows.length, i => `<tr class="run">${cols.map(([, h, , cell], k) => `<td class="${k ? 'meta' : cols[0][0] === 'dep' ? 't' : 't wide'}"${k ? ` data-l="${h}:"` : ''}>${cell(rows[i])}</td>`).join('')}</tr>`, null, page);
/** A row of choices: [key in the address, label, [[value, words]], class]. What is chosen now is in o. */
export const bar = (o, choices) => `<div class="bar">${choices.filter(Boolean).map(([k, label, options, kind]) => `<label${kind ? ` class="${kind}"` : ''}>${label} <select data-q="${k}">${options.map(([v, t]) => `<option value="${v}"${(o[k] || '') === v ? ' selected' : ''}>${t}</option>`).join('')}</select></label>`).join('')}</div>`;
export const dayChoice = ['day', 'Day', DAYS.map(([v, t]) => [v, t])];
/** How many trains go each way, with the arrows of the drawing of all ways above the timetable. */
export const bothWays = ([out, back]) => `[\u2192 ${out} | \u2190 ${back}]`;
/** The companies of one way of a timetable, to choose one from, each with how many trains it has on that day; nothing where there is but one. */
export const firmChoice = (w, day) => { const l = tables.tripsBy(w, day); return l.length > 1 ? ['by', 'Operator', [['', 'All operators'], ...l.map(([f, n]) => [tables.firmSlug(f), `${esc(brief(f))} ${bothWays(n)}`]).sort((a, b) => a[1].localeCompare(b[1]))]] : null; };
export const modeChoice = ['mode', 'Show', [['', 'Trains and buses'], ['train', 'Trains'], ['bus', 'Buses']]];
export const afterChoice = ['after', 'Leaving after', [['', 'Any time'], ...Array.from({ length: 23 }, (_, i) => (i + 5) % 24 || 24).map(h => [String(h), clock(h * 60)])]];
export const orderChoice = cols => ['sort', 'Order by', cols.map(([k, h]) => [k, h]), 'narrow'];      // for narrow screens, where the headings are hidden
/** Fills a table a hundred rows at a time, with a button under it for the next. open(i): what a row shows when it is clicked. */
export function fill(table, n, row, open = null, page = 100) {
  if (!table) return; const body = table.tBodies[0], more = Object.assign(document.createElement('button'), { type: 'button', id: 'next' }); let at = 0;
  const add = () => { const was = at, end = Math.min(n, at + page); let s = ''; for (; at < end; at++) s += row(at); body.insertAdjacentHTML('beforeend', s); if (at < n) more.textContent = `Show more (${(n - at).toLocaleString('en')} left)`; else more.remove(); return was; };
  add(); if (at < n) { table.after(more); more.addEventListener('click', () => { const i = add(); body.querySelectorAll('.exp, .run a')[i]?.focus({ preventScroll: true }); }); }
  if (open) body.addEventListener('click', e => {
    const tr = e.target.closest('tr.trip'); if (!tr || tr.parentElement !== body || e.target.closest('a') || String(getSelection())) return; const btn = tr.querySelector('.exp'), shut = btn.getAttribute('aria-expanded') === 'true';
    btn.setAttribute('aria-expanded', !shut); tr.classList.toggle('open', !shut); if (shut) { tr.nextElementSibling.remove(); return; }
    tr.insertAdjacentHTML('afterend', `<tr class="d"><td class="detail" colspan="${tr.cells.length}"></td></tr>`); open(+tr.dataset.i, tr.nextElementSibling.firstElementChild);
  });
}

/* ---------- the box beside the pointer ---------- */
const box = Object.assign(document.createElement('div'), { id: 'tip', hidden: true }); box.setAttribute('role', 'tooltip'); document.body.append(box);
addEventListener('scroll', () => { box.hidden = true; }, { capture: true, passive: true });
/** Shows say(element) beside every element under root that fits the selector. */
export function tips(root, selector, say) {
  root.addEventListener('mouseover', e => {
    const el = e.target.closest(selector); box.hidden = !el; if (!el) return; box.innerHTML = say(el);
    const a = el.getBoundingClientRect(), b = box.getBoundingClientRect(), wide = document.documentElement.clientWidth, x = a.width > 200 ? e.clientX : a.left + a.width / 2, [top, foot] = a.height > 60 ? [e.clientY - 10, e.clientY + 14] : [a.top, a.bottom]; box.style.left = `${Math.max(8, Math.min(wide - b.width - 8, x - b.width / 2))}px`; box.style.top = `${foot + b.height + 8 > innerHeight ? top - b.height - 4 : foot + 4}px`;
  });
  root.addEventListener('mouseleave', () => { box.hidden = true; });
}
export const hideTip = () => { box.hidden = true; };

export const NOTE = `<details class="note"><summary>Local times, read from 1948 scans by software. ${doubt} marks the doubtful ones</summary><p>The scans are of the Official Guide of the Railways (April 1948) and the Official Motor Coach Guide (July 1948). A time without a mark can be wrong too. Where no restriction is given, a train or bus runs daily, or its days could not be read. ${inferred} marks a station that the table does not name: it is the one that railroad normally used. Routes allow at least 15 minutes to change, and an hour where a big city may have to be crossed between stations. Positions of towns are from <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0), those of stations also from <a href="https://www.wikidata.org/">Wikidata</a>. A stop that is on no map says what it is and which town it is near.</p></details>`;

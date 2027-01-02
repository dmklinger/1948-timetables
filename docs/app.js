// The frame of the site: the search form, the address in the browser, and which page it stands for. The pages are in files of their own; what they share is in ui.js.
import { $, esc, href, placesReady, headReady, ready, townBoard, bySlug, net, tables, callName, lineName, fullName, hideTip } from './ui.js?v=54dc5309';
import { field, match, stationsOf } from './search.js?v=54dc5309';
import { word } from './network.js?v=54dc5309';
import { boardPage } from './board.js?v=54dc5309';
import { routesPage } from './routes.js?v=54dc5309';
import { tripPage } from './trip.js?v=54dc5309';
import { timetablePage } from './timetable.js?v=54dc5309';
import { operatorPage } from './operator.js?v=54dc5309';
import { aboutPage } from './about.js?v=54dc5309';
import { trainsPage, operatorsPage, timetablesPage } from './lists.js?v=54dc5309';

const from = field($('#from'), $('#from-list'), true), to = field($('#to'), $('#to-list'), false), LATE = 'The timetable data could not be loaded. Check your connection and reload the page.';
/** To another page, from its top. again: where the same thing is on the next page, a choice in a drawing that stays where it is. */
const go = (u, again) => { history.pushState(null, '', u); const done = show(); if (again) done.then(() => $(again)?.focus({ preventScroll: true })); else scrollTo(0, 0); };
addEventListener('popstate', show);
document.addEventListener('click', e => {
  const a = e.target.closest('a'); if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return; const to = a.getAttribute('href');
  if (a.id === 'home' || to?.startsWith('?')) { e.preventDefault(); go(to, a.closest('.choice') && '.choice [aria-current]'); }
});

/* ---------- the form ---------- */
$('#search').addEventListener('submit', async e => {
  e.preventDefault(); const err = $('#form-error'), no = (text, field) => { err.textContent = text; $(field).focus(); }; try { await placesReady(); if (/\S/.test($('#from').value) && !from.resolve()) await ready(); } catch { err.textContent = LATE; return; }
  const a = from.resolve(), b = to.resolve(), said = f => $(f).value.trim(); err.textContent = '';
  if (!a) return no(said('#from') ? `Nothing matches “${said('#from')}”.` : 'Enter a town, train or bus, timetable, or operator.', '#from');
  if (a.go) return go(a.go); if (!b && said('#to')) return no(`No place matches “${said('#to')}”.`, '#to'); if (b && a.id === b.id) return no('The place and the destination are the same.', '#to');
  go(href({ from: a.slug, station: a.sslug, to: b?.slug, tostation: b?.sslug }));
});
$('#swap').addEventListener('click', async () => {
  try { await placesReady(); } catch { return; } const a = from.resolve(), b = to.resolve(), q = new URLSearchParams(location.search); if (a?.go) return; from.set(b || null); to.set(a || null); $('#form-error').textContent = '';
  if (a && b) { q.set('from', b.slug); q.set('to', a.slug); for (const [k, v] of [['station', b.sslug], ['tostation', a.sslug]]) if (v) q.set(k, v); else q.delete(k); q.delete('after'); go('?' + q); } else (b ? $('#to') : $('#from')).focus();
});

/* ---------- the pages ---------- */
/** The page for each field of the address: the value it has, the other fields -> what stands in the search field, or a word to say when there is no such thing. */
const PAGES = {
  trip(slug) { const v = net.find(slug); if (!v) return 'There is no such train or bus in the timetables. Search for another above.'; tripPage(v); return { label: callName(v), go: href({ trip: slug }) }; },
  timetable(slug, o) { const f = tables.find(slug, o.way); if (!f) return 'There is no such timetable. Search for a place above.'; timetablePage(f, o); return { label: lineName(f.pair), go: href({ timetable: slug, way: o.way }) }; },
  operator(slug, o) { if (slug === 'all') { operatorsPage(o); return null; } const f = tables.company(slug); if (!f) return 'There is no such operator in the timetables. Search for another above.'; operatorPage(f, o); return { label: fullName(f.name), go: href({ operator: slug }) }; },
  timetables(all, o) { timetablesPage(o); return null; },
  trains(all, o) { trainsPage(o); return null; },
  about() { document.title = 'About 1948 Timetables'; return aboutPage(); },
};
const placeOf = slug => slug ? bySlug.get(slug) || match(slug.replace(/-/g, ' '), 1)[0] || null : null;
async function places(o, out) {
  const a = placeOf(o.from), b = placeOf(o.to), halt = (p, slug) => p && slug && stationsOf().find(h => h.id === p.id && h.sslug === slug) || null, sa = halt(a, o.station), sb = halt(b, o.tostation); from.set(sa || a); to.set(sb || b);
  if (!a || o.to && !b) { out.innerHTML = `<p class="msg">There is no place called “${esc((!a ? o.from : o.to).replace(/-/g, ' '))}” in the timetables. Search for another above.</p>`; return; }
  const key = location.search; out.innerHTML = `<p class="msg">${b ? 'Searching for routes…' : 'Loading departures…'}</p>`; await new Promise(r => setTimeout(r)); if (key !== location.search) return;      // never leave the last search on screen
  if (b) routesPage(a, b, { ...o, from: sa, to: sb }); else { const t = await townBoard(a.slug); if (key === location.search) boardPage(t || { ...a, rows: [], ways: [] }, o); }
}
/** The departures of a town by its address alone, from its own small file; false where no town with departures has that address. */
async function departures(o) {
  const key = location.search, board = await townBoard(o.from); if (key !== location.search) return true; if (!board) return false;
  boardPage(board, o); const halt = o.station && o.station !== 'none' && board.rows.find(r => word(r.halt) === o.station)?.halt; from.set({ ...board, label: halt ? `${halt}, ${board.label}` : board.label, sslug: halt ? o.station : undefined }); to.set(null); return true;
}
async function show() {
  const o = Object.fromEntries(new URLSearchParams(location.search)), out = $('#results'), kind = Object.keys(PAGES).find(k => o[k]), key = location.search, broken = '<p class="msg">Something went wrong with this page, which is a fault in this site. Search for something else above.</p>'; hideTip();
  document.body.classList.toggle('start', !kind && !o.from); if (!kind && !o.from) { out.innerHTML = ''; from.set(null); to.set(null); document.title = '1948 Timetables'; return; }
  const small = kind === 'about' || !kind && !o.to; if (!net) out.innerHTML = `<p class="msg">Loading${kind === 'about' ? '' : small ? ' departures' : ' timetables'}…</p>`;
  try { if (small && !kind && await departures(o)) return; if (kind !== 'about') await ready(); } catch { out.innerHTML = `<p class="msg">${LATE}</p>`; return; } if (key !== location.search) return;
  try {
    if (!kind) { await places(o, out); return; } const said = await PAGES[kind](o[kind], o); if (key !== location.search) return; if (typeof said === 'string') out.innerHTML = `<p class="msg">${said}</p>`; from.set(said?.label ? said : null); to.set(null);
  } catch (e) { console.error(e); out.innerHTML = broken; }
}

/* a choice above a list, or a heading that sorts it: kept in the address */
const change = (k, v, focus) => { const q = new URLSearchParams(location.search); if (v) q.set(k, v); else q.delete(k); history.replaceState(null, '', '?' + q); show().then(() => $(focus)?.focus({ preventScroll: true })); };
$('#results').addEventListener('change', e => { const k = e.target.dataset.q; if (k) change(k, e.target.value, `[data-q=${k}]`); });
$('#results').addEventListener('click', e => { const th = e.target.closest('[data-sort]'); if (th) change('sort', th.dataset.sort, `th button[data-sort$="${th.dataset.sort.replace('-', '')}"]`); });
show(); if (document.body.classList.contains('start')) $('#from').focus();

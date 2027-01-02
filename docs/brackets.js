// Timetables as brackets along a line, each from its first station to its last, with the name written upward: beside the stops of a train (diagram.js), the stations of a timetable (timetable.js) and the lines of an operator (operator.js).
// On the other side of the line of a train stand, drawn the same way, the numbers and companies it runs by.
import { MANY } from './timetables.js?v=9e45d37f';
import { net, tables, places, esc, swatch, numbered, tripLink, lineName, lineHref, firmsIn, town, tips, fullName } from './ui.js?v=9e45d37f';

const pen = document.createElement('canvas').getContext('2d'), LINE = 22, TWO = 35, THREE = 49;      // the room of a bracket whose name stands on one line, on two, and on three
const wide = t => { pen.font = `12px ${getComputedStyle(document.body).fontFamily}`; return pen.measureText(t).width; };
/** The two halves of a name: the towns at the lower and the upper end. A stretch without a timetable has the name of the train or bus that runs there. */
const named = o => { if (o.line.ways || tables.has(o.line)) return [o.last, o.first].map(p => places[p].name); const v = tables.trip(o.line), x = v.runs[0]; return [v.title || `${net.isTrain(x) ? 'Train' : 'Bus'} ${net.numberOf(v) || 'without a number'}`]; };
/** How long the name of a bracket is when it stands on two lines: a line that is drawn at least so long has it beside it. */
export const least = o => { const l = named(o).map(wide); return l.length < 2 ? l[0] + 28 : Math.max(l[0] + 11, l[1]) + 14; };

/**
 * Draws the brackets in as many columns as overlap, the longest outside, in the colour of the company that has most of its trains, or black. A foot at an end of the timetable, an arrow where it goes on beyond what is drawn.
 * A name that is longer than its bracket stands on two lines, and where that is not enough beyond both ends of it: the next one is then a column further in. Returns the room they take.
 * index: the element for them; list: [{ line: a section or the timetable of two towns, first, last: the towns at its ends from top to bottom, top, foot: where it begins and ends, before, after: the town where it ends beyond that, or -1, more: what
 * else to say of it, by: the address of the one company that is shown }]; what is no timetable has instead of a line { names: one or two parts of its name, less: its name where that is much longer than the bracket, on three lines too, sep: what stands between them, href: where it leads, '' to nowhere, ink: its colour, say: what the box beside it says, dotted, rank: those of a lower one take the
 * first columns }. low: the height of what they stand beside; most: how wide they may be together: on a phone only as many columns as leave the stops their room, which are those of the longest; index.rest: those that found no room. lit: called with the one
 * that is pointed at, and with null when none is any more, so that the page can fade all that lies outside it. index.fade: fades those for which the test it is given is not true, or with null none.
 */
export function brackets(index, list, { low, most = Infinity, narrow = false, lit = () => {} }) {
  const all = list.filter(o => o.foot - o.top > 12).map(o => {
    const high = o.foot - o.top, size = names => { const long = names.map(wide), single = names.length < 2 || long[0] + long[1] + 24 <= high; return { names, single, need: names.length < 2 ? long[0] + 4 : (single ? long[0] + long[1] + 14 : Math.max(long[0] + 11, long[1])) + 10 }; }, fold = ([name, no]) => { const w = name.split(' '), cuts = w.slice(1).map((_, i) => [w.slice(0, i + 1).join(' '), w.slice(i + 1).join(' ')]), long = l => Math.max(...l.map(wide)); return cuts.length ? [...cuts.reduce((a, b) => long(b) < long(a) ? b : a), no] : null; },      // the name of a train on two lines, its number below
      first = size(o.names || named(o)), three = first.need > high && o.less && first.names.length > 1 ? fold(first.names) : null, folded = three && { names: three, single: false, need: Math.max(...three.map(wide)) + 14 }, { names, single, need } = first.need <= high || !o.less ? first : folded && folded.need <= high + 50 ? folded : first.need <= high + 30 ? first : size(o.less), over = need > high, from = Math.max(0, Math.min((o.top + o.foot - need) / 2, low - need));
    return { ...o, names, lines: single ? 1 : Math.max(2, names.length), need: over ? need : high, may: over ? [from, ...[o.foot - need, o.top].filter(f => f >= 0 && f + need <= low)] : [o.top] };
  }).sort((a, b) => (a.rank || 0) - (b.rank || 0) || (b.foot - b.top) - (a.foot - a.top)), free = [], sum = l => l.reduce((a, b) => a + b, 0);
  for (const s of all) {      // a name that is too long stands in the middle, or where that is not free ends or begins with its bracket
    let c = 0, at; const reach = f => [Math.min(f, s.top), Math.max(f + s.need, s.foot)], open = f => { const [x, y] = reach(f); return !(free[c] || []).some(([a, b]) => x < b + 3 && y > a - 3); }; while ((at = s.may.find(open)) === undefined) c++;
    s.col = c; s.mid = at + s.need / 2; (free[c] ||= []).push(reach(at));
  }
  const room = free.map((_, c) => [LINE, LINE, TWO, THREE][Math.max(...all.filter(s => s.col === c).map(s => s.lines))] - (narrow ? 4 : 0) + (all.some(s => s.col === c && s.own) ? 6 : 0)); while (room.length > 1 && sum(room) + 6 > most) room.pop(); const shown = all.filter(s => s.col < room.length); index.rest = all.filter(s => s.col >= room.length);
  if (!index.shown) { tips(index, 'a', a => about(index.shown[a.dataset.k])); const point = e => { const a = e.target.closest('a'); index.lit(a ? index.shown[a.dataset.k] : null); }, none = () => index.lit(null); for (const [kind, f] of [['pointerover', point], ['focusin', point], ['pointerleave', none], ['focusout', none]]) index.addEventListener(kind, f); }
  index.lit = lit; index.shown = shown; index.fade = test => index.querySelectorAll('a').forEach(a => a.classList.toggle('dim', !!test && !test(shown[a.dataset.k]))); index.style.width = `${sum(room)}px`;
  index.innerHTML = shown.map((s, k) => `<a${s.href === '' ? '' : ` href="${esc(s.href || lineHref(s.line, { by: s.by }))}"`} aria-label="${esc(aloud(s))}" data-k="${k}" class="${s.before < 0 ? 'top' : 'up'} ${s.after < 0 ? 'foot' : 'down'}${s.dotted ?? s.names.length < 2 ? ' lone' : ''}${s.own ? ' own' : ''}"${s.own ? ' aria-current="page"' : ''} style="left:${sum(room.slice(0, s.col))}px;top:${s.top}px;width:${room[s.col]}px;height:${s.foot - s.top}px;--ink:${s.ink || colour(s.line)}"><span style="top:${s.mid - s.top}px">${s.names.map(esc).join((s.sep || ' \u2013 ').replace(/ $/, s.lines > 1 ? '<br>' : ' '))}</span><i></i></a>`).join('');
  return shown.length ? sum(room) + 6 : 0;
}
const colour = line => { const l = tables.firmsAll(line.ways || [line]); return !l.length || l[0][1] < .6 * l.reduce((k, [, n]) => k + n, 0) ? '#000' : tables.ink(l[0][0]); };
const aloud = ({ line, names }) => !line ? names.join(' ') : names.length < 2 ? names[0] : `Timetable ${lineName(line)}`;
/** What the box beside a bracket says. */
function about({ line, before, after, more, names, say }) {
  if (say) return say;
  const firm = firmsIn(line), n = (line.ways || [line]).map(w => tables.count(w, 'weekday')).reduce(([a, b], [c, d]) => [a + c, b + d], [0, 0]), on = [before, after].filter(p => p >= 0).map(p => esc(town(p))), v = names.length < 2 && tables.trip(line);
  return `<b>${esc(lineName(line))}</b><br>${swatch(...firm)}${esc(fullName(firm[0] || 'Unknown operator'))}<br>${v ? `Only ${numbered(v.runs[0], net.numberOf(v))} ${v.title ? tripLink(v) : ''}` : `${n.join(' and ')} ${MANY[tables.modeOf(line)]} on a weekday`}${more ? `<br>${more}` : ''}${on.length ? `<br>Goes on to ${on.join(' and ')}` : ''}`;
}

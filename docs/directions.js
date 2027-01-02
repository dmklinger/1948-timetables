// The ways out of a place, one drawing for the trains, one for the buses, and one for the boats or planes if there are any: the place in the middle, and a line for each way going out to its name in the direction it really takes, north on top, as thick as it has departures, in the colours of the companies.
// Each leads to the timetable of the two towns, with that way chosen where there are several; to the train itself where only one goes there.
import { MANY } from './timetables.js?v=54dc5309';
import { who, esc, href, swatch, brief, mode, many, drawing, onWidth } from './ui.js?v=54dc5309';
import { compass } from './compass.js?v=54dc5309';

const SHOWN = 12, FEW = 6;      // ways at first, on a wide page and on a phone

/** board: the town with its ways (rows.js); rows: the departures of it that are shown; o: { day } goes on to the timetables. */
export function directions(el, board, rows, o = {}) {
  const tally = l => { const m = new Map(); for (const k of l) m.set(k, (m.get(k) || 0) + 1); return [...m].sort((a, b) => b[1] - a[1]); };
  const all = board.ways.map((d, i) => { const l = rows.filter(r => r.dir === i); return { ...d, count: l.length, firms: tally(l.map(r => who.ops[r.firm - 1])), ends: tally(l.flatMap(r => r.to.map(([t]) => t).filter(t => t !== board.label))) }; }).filter(d => d.count).sort((a, b) => b.count - a.count); el.className = 'ways';
  for (const kind of Object.keys(MANY)) { const list = all.filter(d => d.kind === kind); if (list.length) fan(el.appendChild(document.createElement('section')), list, kind, o); }
}

const name = l => l.replace(/, [^,]*$/, '');
function fan(el, list, kind, o) {
  const total = list.reduce((s, d) => s + d.count, 0); let full = false;
  el.innerHTML = `<div class="bar"><h2>${mode(kind)} ${many(total, kind)}</h2><button type="button" class="more"></button></div><div class="fan"></div>`; const box = el.querySelector('.fan'), more = el.querySelector('.more');
  const to = d => d.one ? href({ trip: d.one }) : href({ ...d.go, day: o.day });
  const names = l => l.slice(0, 2).map(t => esc(name(t))).join(', '), firms = d => d.firms.slice(0, 2).map(([f]) => f ? swatch(f) + esc(brief(f)) : 'Unknown operator').join(' ') + (d.firms.length > 2 ? ` +${d.firms.length - 2}` : '');
  const label = (d, brief, narrow) => { const how = [d.via.length && `via ${names(d.via)}`, d.on.length && `on to ${names(d.on)}`].filter(Boolean).join('; '), top = `<a href="${esc(to(d))}">${esc(d.label || 'Not known')}</a> <span class="opt">${brief && narrow ? d.count : many(d.count, kind)}</span>`; return brief ? `${top}<span class="sub">${[how, firms(d)].filter(Boolean).join(' ')}</span>` : `<div class="far">${top}</div>${how ? `<div class="sub">${how}</div>` : ''}<div class="sub">${firms(d)}</div>`; };
  const title = d => esc(`${d.via.length ? `By way of ${d.via.join(', ')}. ` : ''}They end at ${d.ends.slice(0, 12).map(([t, n]) => `${t} (${n})`).join(', ')}`);
  const show = () => drawing().then(d3 => {
    const wide = el.clientWidth, narrow = wide < 640, few = narrow ? FEW : SHOWN, shown = full ? list : list.slice(0, few), most = Math.max(...list.map(d => d.count)), thick = d => 1.5 + 5.5 * Math.sqrt(d.count / most);
    more.hidden = list.length <= few; more.textContent = full ? 'Show fewer directions' : `Show all ${list.length} directions`;
    const { high, middle, line, brief, ways } = compass(shown, { wide, name: narrow ? 104 : 200, tall: narrow ? 66 : 54, low: 22, thick }), x0 = wide / 2, y0 = middle; box.style.height = `${high}px`;
    box.innerHTML = '<svg aria-hidden="true"></svg>' + ways.slice().sort((a, b) => a.east - b.east || a.y - b.y).map(({ d, east, x, y }) => `<div class="way${east ? '' : ' west'}${brief ? ' brief' : ''}" title="${title(d)}" style="top:${y0 + y - line / 2}px;height:${line}px;width:${x0 - x}px;${east ? 'left' : 'right'}:${x0 + x}px">${label(d, brief, narrow)}</div>`).join('');
    // each way goes from the town to its name, narrower in the town, so that those beside each other do not cover one another; every company has its share of the width
    const svg = d3.select(box).select('svg').attr('width', wide).attr('height', high).append('g').attr('transform', `translate(${x0},${y0})`), point = ([p, q, r, s], t) => [0, 1].map(i => p[i] * (1 - t) ** 3 + 3 * q[i] * t * (1 - t) ** 2 + 3 * r[i] * t * t * (1 - t) + s[i] * t ** 3);
    const edge = (curve, side) => d3.range(0, 1.001, 1 / 24).map(t => { const [x, y] = point(curve, t), [a, b] = [point(curve, Math.max(0, t - .02)), point(curve, Math.min(1, t + .02))], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, w = side * Math.min(1, .45 + 1.6 * t); return [x - w * (b[1] - a[1]) / l, y + w * (b[0] - a[0]) / l]; });
    const strands = ways.flatMap(({ d, curve }) => { const all = thick(d); let at = -all / 2; return d.firms.map(([firm, n]) => { const a = at; at += all * n / d.count; return { firm, curve, a, b: at }; }); });
    svg.selectAll('path').data(strands).join('path').attr('fill', s => who.ink(s.firm)).attr('d', s => d3.line()([...edge(s.curve, s.a), ...edge(s.curve, s.b).reverse()]) + 'Z');
    svg.append('circle').attr('r', 6).attr('class', `hub ${list[0].train ? 'rail' : 'bus'}`);
  }).catch(e => { console.error(e); box.innerHTML = ''; });
  more.addEventListener('click', () => { full = !full; show(); });
  show(); onWidth(el, show);
}

// Where the names and the lines of the ways out of a town stand around it. No page code in here; directions.js draws them.
/** Numbers in their order, each moved as little as can be (those of more weight the least) until number i is gap(i) beyond the one before it. */
export const apart = (list, gap, weight = []) => {
  let sum = 0; const off = list.map((_, i) => sum += i ? gap(i) : 0), blocks = [], mean = b => b.s / b.w;
  list.forEach((x, i) => { const w = weight[i] || 1; let b = { s: w * (x - off[i]), w, n: 1 }; while (blocks.length && mean(blocks.at(-1)) >= mean(b)) { const a = blocks.pop(); b = { s: a.s + b.s, w: a.w + b.w, n: a.n + b.n }; } blocks.push(b); });
  return blocks.flatMap(b => Array(b.n).fill(mean(b))).map((x, i) => x + off[i]);
};

/**
 * The ways out of a town as a compass: the town in the middle, and each way going out to its name in the direction it really takes, moved only as far as the ways beside it need room. The names stand in a circle around the town, those
 * east of it on the right and those west of it on the left; a way that goes almost straight up or down may have its name on the other side when that side has more room, all ways to one town together.
 * list: the ways; wide: width of the page; name: the least width of a name; tall, low: height of a name in full and on one line; thick: how wide a way is drawn.
 * -> { high: height of it all, middle: how far down the town stands in it, line: height of a name, brief: names on one line, ways: [{ d, east: name on the right, x, y: the name, from the middle, curve: the way from the town to its name, four points of a curve }] }
 */
export function compass(list, { wide, name, tall, low, thick }) {
  const rad = Math.PI / 180, gap = 8, turn = a => (a % 360 + 360) % 360, north = d => Math.cos(d.angle * rad), sides = [[], []]; for (const d of list) sides[+(turn(d.angle) < 180)].push(d);
  for (const v of [1, -1]) for (let again = true; again;) {      // above and below the town each side by side
    const room = l => l.filter(d => v * north(d) > .7).length, a = +(room(sides[1]) > room(sides[0])), b = 1 - a, steep = sides[a].filter(d => v * north(d) > .95).sort((p, q) => v * (north(q) - north(p))); again = false;
    for (const { to } of steep) { const l = steep.filter(d => d.to === to); if (room(sides[b]) + l.length < room(sides[a])) { sides[a] = sides[a].filter(d => !l.includes(d)); sides[b].push(...l); again = true; break; } }
  }
  const rows = Math.max(...sides.map(l => l.length)), large = name => Math.max(44, wide / 2 - name - gap), brief = rows * tall > Math.max(420, 2 * (large(name) + gap + tall)), high = brief ? low : tall, most = large(brief ? 1.35 * name : name), r = Math.min(most, Math.max(64 + 3 * list.length, (rows - 2) * high / 2)), out = r + gap, edge = out + high / 2 - 6;
  // around the town: in the order of the compass, begun after the widest gap
  const l = list.slice().sort((p, q) => turn(p.angle) - turn(q.angle) || p.to - q.to || q.count - p.count), n = l.length, step = l.map((d, i) => turn(d.angle - l[(i || n) - 1].angle) || (n > 1 ? 0 : 360)), first = step.indexOf(Math.max(...step)), round = [...l.slice(first), ...l.slice(0, first)];
  const at = []; round.forEach((d, i) => at.push(i ? at[i - 1] + turn(d.angle - round[i - 1].angle) : turn(d.angle))); const room = round.map((d, i) => ((thick(d) + thick(round[(i || n) - 1])) / 2 + 5) / r / rad), full = room.reduce((a, b) => a + b, 0), tight = Math.min(1, 330 / full);
  const rim = apart(at, i => room[i] * tight, round.map(d => d.count)), ways = round.map((d, i) => ({ d, rim: rim[i], east: sides[1].includes(d) }));
  const from = w => { const a = turn(w.east ? w.rim : -w.rim); return a > 270 ? a - 360 : a; }, halves = [false, true].map(east => ways.filter(w => w.east === east).sort((p, q) => from(p) - from(q)));
  for (const side of halves) {      // the names, each at the end of its way, or as near to that as the others let it be
    const k = side.length, end = Math.max(edge + high, (k - 1) * high / 2), y = apart(side.map(w => -edge * Math.cos(from(w) * rad)), () => high);
    for (let i = 0; i < k; i++) y[i] = Math.max(y[i], -end + i * high); for (let i = k; i--;) y[i] = Math.min(y[i], end - (k - 1 - i) * high); side.forEach((w, i) => { w.y = y[i]; });
  }
  const [a, b] = halves; if (a.length && b.length) for (const [p, q, v] of [[a[0], b[0], -1], [a.at(-1), b.at(-1), 1]]) for (const [w, o] of [[p, q], [q, p]]) if (-v * Math.cos(from(w) * rad) > .92 && v * o.y > v * w.y) w.y = o.y;      // what goes straight up or down has its name as high or low as the one across
  for (const side of halves) {
    const k = side.length;
    const beside = (k - 1) * high <= 2 * edge; side.forEach(w => {
      const a = from(w) * rad; w.x = beside ? Math.max(16, .7 * out * Math.sin(a), Math.sqrt(Math.max(0, out ** 2 - Math.max(0, Math.abs(w.y) - high / 2) ** 2))) : out; const [ux, uy] = [Math.sin(a), -Math.cos(a)], [x, z] = [w.x - 5, w.y], far = Math.hypot(x, z);
      const off = Math.min(1, Math.abs(Math.atan2(x, -z) - a) / rad / 30), back = .4 * far, [hx, hy] = [x - Math.min(back, .6 * x) * (ux + (1 - ux) * off), z - back * uy * (1 - .7 * off)]; w.curve = [[0, 0], [ux * .55 * far, uy * .55 * far], [hx, hy], [x, z]].map(([x, y]) => [w.east ? x : -x, y]);      // straight where the name lies in its direction, else it bends and comes to the name from the side
    });
  }
  const over = Math.max(8, ...ways.map(w => high / 2 - w.y)), under = Math.max(8, ...ways.map(w => high / 2 + w.y)); return { brief, line: high, middle: over, high: over + under, ways };
}

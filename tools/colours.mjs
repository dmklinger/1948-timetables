// One colour for every company, the same on every page. The big railroads have the colour their trains were painted in, or known by. The others get one that is far from those of the companies
// they share a timetable or a train with. The name always stands beside the colour.
const LIVERY = [
  [/^Pennsylvania Railroad/, '#8f2233'], [/^New York Central/, '#5f6b76'], [/^Atchison, Topeka/, '#d3222a'], [/^Union Pacific/, '#c08a00'], [/^Southern Pacific/, '#e0561c'], [/^Southern Railway/, '#1d7f3f'],
  [/^Atlantic Coast Line/, '#7a3fb0'], [/^Seaboard Air/, '#d9730d'], [/^Missouri Pacific/, '#1b74c5'], [/^Great Northern/, '#d2650f'], [/^Northern Pacific/, '#1f7a5c'], [/Milwaukee Road/, '#cc4b14'], [/^Chicago and North Western/, '#2f7d32'],
  [/^Chicago, Rock Island/, '#b3243f'], [/^Illinois Central/, '#8a4b20'], [/^Baltimore & Ohio/, '#1f55a5'], [/^Chesapeake and Ohio/, '#a37a00'], [/^New York, New Haven/, '#1a6b4b'], [/^Boston and Maine/, '#a02c3c'], [/^Erie Railroad/, '#94700a'],
  [/^Delaware, Lackawanna/, '#a2395a'], [/^Lehigh Valley/, '#c02436'], [/^Reading Company/, '#3d7a35'], [/^Central Railroad of New Jersey/, '#c9601a'], [/^Wabash/, '#2a4fae'], [/^Louisville & Nashville/, '#4a5fa8'], [/^Canadian National/, '#4b7a1f'],
  [/^Canadian Pacific/, '#8c2a44'], [/^Denver and Rio Grande/, '#a87b00'], [/^Missouri-Kansas-Texas/, '#c8322d'], [/Burlington/, '#8f2f5f'], [/^Richmond, Fredericksburg/, '#2f3f8f'], [/^Long Island/, '#c8601a'], [/^Delaware and Hudson/, '#2b6cb0'], [/^Norfolk and Western/, '#7d2430'],
  [/^Gulf, Mobile/, '#b5302f'], [/^St\. Louis-San Francisco/, '#a83232'], [/Nickel Plate/, '#36659c'], [/Greyhound/, '#1f63b0'], [/Trailways/, '#c23a2e'],
];
const HUES = ['#1f63b0', '#d0561b', '#1d7f3f', '#7a3fb0', '#c8262c', '#0f7f86', '#a87400', '#c22a7a', '#7b4a2b', '#667a12', '#2f3f8f', '#2b8fc9', '#8f2f5f', '#0d5c46', '#e0701a', '#9a5bd0', '#4f8f2e', '#d04a6e', '#5a5ad6', '#b04a1a'];

const lab = hex => {      // OKLab
  const [r, g, b] = [1, 3, 5].map(i => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
  const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b);
  return [.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s];
};
const LABS = new Map(), apart = (a, b) => { for (const c of [a, b]) if (!LABS.has(c)) LABS.set(c, lab(c)); const [p, q] = [LABS.get(a), LABS.get(b)]; return 100 * Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };

/** firms: Map of company -> trips; meet: Map of company -> Map of company -> how often the two stand side by side. -> Map of company -> colour */
export function colours(firms, meet) {
  const out = new Map();
  for (const [firm] of [...firms].sort((a, b) => b[1] - a[1])) {
    const wish = LIVERY.find(([name]) => name.test(firm))?.[1], beside = [...meet.get(firm) || []].filter(([o]) => out.has(o)).map(([o, n]) => [out.get(o), Math.min(1, n / Math.min(firms.get(o), firms.get(firm)))]);      // how much of the smaller one stands beside the other
    const cost = (c, i) => beside.reduce((s, [o, share]) => { const d = apart(c, o); return s + (d < 18 ? (18 - d) * 6 * share : 0); }, 0) + (wish ? apart(c, wish) * .6 : ((i + firm.length) % HUES.length) * .01);
    out.set(firm, [...wish ? [wish] : [], ...HUES].map((c, i) => [cost(c, i), c]).sort((a, b) => a[0] - b[0])[0][1]);
  }
  return out;
}

// The short name of every company, as it stands on the pages: those of tools/companies.txt, and for the others, mostly small bus lines, what is left of the name when all that says "bus company" is taken off.
// Used by sections.mjs, which writes them beside the colours of the companies. After a change of companies.txt alone, without a rebuild:  node tools/companies.mjs            To read them:  node tools/companies.mjs --list
import fs from 'fs'; import { fileURLToPath } from 'url';
const file = f => new URL(`../${f}`, import.meta.url), LONG = 9;
const given = new Map(fs.readFileSync(file('tools/companies.txt'), 'utf8').split(/\r?\n/).filter(l => l && l[0] !== '#' && l.includes(' = ')).map(l => l.split(' = ')).map(([o, s]) => [o.trim(), s.split(';').map(v => v.trim())]));

const KIND = /^(Bus(es|ses)?|Buslines|Busline|Coach(es)?|Motorcoach|Motors?|Auto|Stages?|Lines?|Transit|Transitlines|Transp\.|Transportation|Transport|Transporte|Service|System|Company|Co\.?|Corp\.?|Corporation|Inc\.?|Incorporated|Ltd\.?|Limited|Route|Highway|Passenger|Railroad|Railway|Ry\.|R\.R\.|Highway|Rapid|Cab|S\.de P)$/;
const VAGUE = /^(American|Atlantic|Pacific|Capitol|Capital|Central|Coastal|Colonial|Continental|Consolidated|Delta|Dixie|Eastern|Interstate|Inter|Intercity|International|Interurban|Midland|Modern|Northern|Northland|Overland|Peoples|Provincial|Service|Southern|Southeastern|Southwestern|Northwestern|Northeastern|Southwest|Suburban|Texas|Triangle|Union|United|Valley|Western|Tri-State|South|North|East|West|Star|White|Blue|Red|The|City|County|Country|Club|Way|Center|River|New|\S\.?)$/;
/** How a word is written where the name is too long. MORE: only if that is not enough. */
const WORDS = { American: 'Am', Atlantic: 'Atl', Pacific: 'Pac', Central: 'Cen', Continental: 'Cont', Eastern: 'E', Western: 'W', Northern: 'N', Southern: 'So', East: 'E', West: 'W', North: 'N', South: 'S', Southwestern: 'SW', Southeastern: 'SE', Northwestern: 'NW', Northeastern: 'NE', Southwest: 'SW', Southeast: 'SE', Northwest: 'NW', Northeast: 'NE', Interstate: 'Intst', International: 'Intl', Service: 'Svc', Stage: 'Stg', Stages: 'Stg', Motor: 'Mot', Mountain: 'Mtn', Springs: 'Spgs', Brothers: 'Bros', Metropolitan: 'Metro', 'New England': 'NE', 'New York': 'NY', 'New Mexico': 'NM', 'North Carolina': 'NC',
  Alabama: 'Ala', Arizona: 'Ariz', Arkansas: 'Ark', California: 'Cal', Carolina: 'Car', Colorado: 'Colo', Florida: 'Fla', Georgia: 'Ga', Illinois: 'Ill', Indiana: 'Ind', Indianapolis: 'Indy', Kansas: 'Kan', Kentucky: 'Ky', Louisiana: 'La', Michigan: 'Mich', Minnesota: 'Minn', Mississippi: 'Miss', Missouri: 'Mo', Montana: 'Mont', Nebraska: 'Neb', Oklahoma: 'Okla', Oregon: 'Ore', Pennsylvania: 'Penn', Saskatchewan: 'Sask', Tennessee: 'Tenn', Texas: 'Tex', Virginia: 'Va', Washington: 'Wash', Wyoming: 'Wyo' };
const MORE = { Valley: 'Vly', River: 'Riv', Coaches: 'Cch', Coach: 'Cch', Transit: 'Tr', Trails: 'Trl', Trail: 'Trl', Coast: 'Cst', City: 'Cy', Island: 'Isl', Diamond: 'Diam', Lines: 'Ln', Line: 'Ln', Short: 'Sh', Scenic: 'Scen', and: '&' };
const swap = (s, table) => Object.keys(table).sort((a, b) => b.length - a.length).reduce((s, w) => s.replace(new RegExp(`(^|[ -])${w}(?=$|[ -])`, 'g'), `$1${table[w]}`), s);
/** The first n letters of a word, or fewer, so that they end like a syllable: Burl, not Burli. */
const cut = (w, n) => { if (w.length <= n) return w; let s = w.slice(0, n); while (s.length > 3 && /[aeiouy.]$/i.test(s)) s = s.slice(0, -1); return s; };
/** A short name is one word, a capital for each it was made of: AmBus, WhiteStar. */
const one = s => s.replace(/ +(.)/g, (_, c) => c.toUpperCase()), long = s => s.replace(/ /g, '').length;
/** A name in at most n letters, not counting the spaces, which go in the end: Kan Bus, Indy-Clin. Trailways that begin with a point of the compass or the like go by their initials: WCTW, the West Coast Trailways. free: whether a name is still to be had; then a town or a family is written out without the word after it (Harrison, Wallowa), and only the second of the name is cut (Rutl Bus). */
function fit(s, n, free = () => false) {
  s = s.replace(/\b(St|Bros)\./g, '$1').trim(); const tw = s.split(' '); if (tw.length > 2 && tw.at(-1) === 'TW' && VAGUE.test(tw[0]) && long(s) > n) return tw.slice(0, -1).map(v => v[0]).join('') + 'TW';
  if (long(s) <= n + 1 && !/ (Bus|Bros|Coach)$/.test(s)) return s; if (long(swap(s, WORDS)) > n) s = s.replace(/( \S+) (Bus|Coach)$/, '$1');
  for (const table of [WORDS, MORE]) if (long(s) > n) s = swap(s, table);
  if (long(s) <= n) return s; const plain = s.match(/^(\S{4,}) (Bus|Bros|Vly|Cch|Stg|Tr)$/)?.[1]; if (plain && plain.length <= n && !VAGUE.test(plain) && !/^(Black|Green|Gray|Grand|Great|Royal|Silver|Lake|Port)$/.test(plain) && free(plain)) return plain;
  const pair = s.split('-').map(v => v.split(' ').filter(w => !/^(St\.?|Bus)$/.test(w)).join(' '));
  if (pair.length > 1) { const [a, b] = [pair[0], pair.at(-1)].map(v => v.split(' ')[0]), k = Math.floor((n - 1) / 2); return `${cut(a, Math.max(k, n - 1 - b.length))}-${cut(b, k)}`; }
  const w = s.split(' '); if (w.length === 1) return cut(s, n - 1); const last = w.at(-1); return last.length <= 5 ? `${cut(w[0], n - last.length)} ${last}` : w[0].length > 3 ? cut(w[0], n) : `${w[0]} ${cut(w[1], n - w[0].length)}`;
}
const STATES = 'Alabama,Arizona,Arkansas,California,Colorado,Florida,Georgia,Illinois,Indiana,Iowa,Kansas,Kentucky,Minnesota,Missouri,Nevada,New Mexico,Ohio,Oklahoma,Oregon,Pennsylvania,Saskatchewan,Tennessee,Texas,Vermont,Virginia,West Virginia,Wyoming'.split(',');
/** towns: the names of all towns, for a company that is called like one, or like a state, stays "… Bus" */
function made(name, towns) {
  let w = name.replace(/\s*\(.*\)$/, '').replace(/^The /, '').replace(/, (R\. ?S\.|L\. D\.|H\. P\.|G\. ?R\.|Troy H\.),?/, '').replace(/,? (Inc|Ltd|Incorporated|Limited)\.?$/, '').replace(/,/g, '').replace(/\bCoach Lines\b/, 'Coach').replace(/^(\w\. ?)+(& \w\.)?/, v => v.length > 3 ? v.replace(/[. ]/g, '') + ' ' : v).split(' ');
  if (w.at(-1) === 'Lines' && w.includes('Greyhound')) w = [...w.slice(0, -2), 'GL']; w = w.map(v => v === 'Trailways' ? 'TW' : v).filter((v, i, l) => v !== 'Lines' || l[i - 1] !== 'Greyhound');
  const last = []; while (w.length > 1 && KIND.test(w.at(-1)) && !(w.slice(0, -1).every(v => VAGUE.test(v) || KIND.test(v)))) last.unshift(w.pop());
  while (w.length > 2 && /^(Inc\.?|Co\.?|Ltd|Company|Corp|Corporation|Limited|Incorporated)$/.test(w.at(-1))) w.pop();
  let s = w.join(' '); if (last.length && !w.includes('TW') && towns.has(s)) s += ' Bus';
  return s;
}
/** names: the companies; towns: the names of the places. -> Map of company -> short name, no two the same */
export function shorts(names, towns) {
  const out = new Map(), used = new Set([...given.values()].map(l => l[0])), at = new Set([...towns, ...STATES]); for (const o of names) if (given.has(o)) out.set(o, given.get(o)[0]);
  for (const o of names) if (o && !out.has(o)) { let s = made(o, at), free = v => !used.has(v), t = one(fit(s, LONG, free)); if (used.has(t)) s = made(o.replace(/^The /, ''), new Set([s])); for (let n = LONG; used.has(t) && n < LONG + 2; n++) t = one(fit(s, n)); for (let k = 2, u = one(fit(s, LONG - 2)); used.has(t); k++) t = u + k; used.add(t); out.set(o, t); }
  return out;
}
/** Writes them into sections.json: shorts, the short name of every company, and called, the other names by which the search finds it. */
export function write(sections, ops, towns) {
  const of = shorts(ops, towns); sections.shorts = ops.map(o => of.get(o) || ''); sections.called = Object.fromEntries(ops.flatMap((o, i) => given.get(o)?.length > 1 ? [[i, given.get(o).slice(1)]] : [])); return of;
}
/** What companies.txt names and no company has. */
export const unused = names => [...given.keys()].filter(o => !names.includes(o));

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const read = f => JSON.parse(fs.readFileSync(file(`${process.env.DATA || 'docs/data'}/${f}.json`), 'utf8')), { ops } = read('network'), towns = read('places').map(p => p[0]), s = read('sections'), of = write(s, ops, towns);
  if (process.argv.includes('--list')) { for (const [o, s] of of) console.log(`${s.padEnd(18)}${given.has(o) ? '  ' : ' *'} ${o}`); console.log('not used:', unused(ops).join('; ')); }
  else { fs.writeFileSync(file(`${process.env.DATA || 'docs/data'}/sections.json`), JSON.stringify(s)); console.log(`${of.size} companies, ${[...of.values()].filter(v => v.length > LONG).length} names longer than ${LONG} letters`); }
}

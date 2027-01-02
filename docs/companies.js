// The companies: their colours and what each of them is called. All pages need this, and only this small part of the data. No page code in here.
import { word } from './network.js?v=9e45d37f';

export class Companies {
  /** ops: the name of every company, as the tables have it; data: { colours: [[company, colour]], shorts: [the short name of every company], called: { company: [other names it goes by] } } */
  constructor(ops, data) { this.ops = ops; this.inks = new Map(data.colours.map(([firm, ink]) => [ops[firm], ink])); this.shorts = new Map((data.shorts || []).map((s, i) => [ops[i], s])); this.called = data.called || {}; }
  /** The colour of a company, the same everywhere on the site. */
  ink(firm) { return this.inks.get(firm) || '#6b6b6b'; }
  /** What a company is called on the pages: Milw, Burl, IGL (tools/companies.txt). */
  short(firm) { return this.shorts.get(firm) || this.fullName(firm); }
  /** All that a company goes by beside its full name, the short name first: Burl, Burlington, CB&Q. */
  names(firm) { return [this.short(firm), ...this.called[this.ops.indexOf(firm)] || []]; }
  /** Its name in full, as the keys give it: Milwaukee Road, New York Central System; of a name with another in brackets the one that says more than the short one, or is not as long. */
  fullName(firm) { const m = /^(.*?) \((.*)\)$/.exec(firm), s = !m ? firm : m[2] === this.shorts.get(firm) || m[1].length < m[2].length || /^[A-Z][a-z]+$/.test(m[2]) && /Railway Company/.test(m[1]) ? m[1] : m[2]; return s.replace(/,? (Co\., )?(Inc|Ltd)\.?$/, ''); }
  /** Its address. */
  slug(name) { if (!this.slugs) { this.slugs = new Map(); const used = new Set(); for (const o of this.ops) if (o) { const own = word(o); let slug = own; for (let k = 2; used.has(slug); k++) slug = `${own}-${k}`; used.add(slug); this.slugs.set(o, slug); } } return this.slugs.get(name) || ''; }
}

// Marks every file of the site with one edition number, so that browsers fetch new ones together. Run last, before publishing:  node tools/stamp.mjs
import fs from 'fs'; import { createHash } from 'crypto';
const docs = new URL('../docs/', import.meta.url), read = f => fs.readFileSync(new URL(f, docs), 'utf8'), list = (dir, end) => fs.readdirSync(new URL(dir, docs)).filter(f => f.endsWith(end)).sort().map(f => dir + f);
fs.copyFileSync(new URL('../site-data/about.md', docs), new URL('about.md', docs));      // the page "About" of the published site, which has only docs/
const plain = t => t.replace(/\?v=\w+/g, ''), pages = ['index.html', ...list('./', '.js')], hash = createHash('sha1'); for (const f of [...pages, 'style.css', ...list('lib/', '.js'), ...list('data/', '.json')]) hash.update(plain(read(f)));
const v = hash.digest('hex').slice(0, 8); for (const f of pages) { const was = read(f), now = plain(was).replace(/((?:from '\.\/|href="|src=")[\w/.-]+\.(?:js|css|json))(['"])/g, `$1?v=${v}$2`); if (now !== was) fs.writeFileSync(new URL(f, docs), now); }
console.log('edition', v);

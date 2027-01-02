// The page "About". Its text is site-data/about.md and nothing else: it is read anew each time, so a change in that file is a change of the page.
import { $, library } from './ui.js?v=9e45d37f';

export async function aboutPage() {
  const out = $('#results'), page = location.search, [text, marked] = await Promise.all([fetch('about.md', { cache: 'no-cache' }).then(r => { if (!r.ok) throw Error(`about.md: ${r.status}`); return r.text(); }), library('marked')]);
  if (page === location.search) out.innerHTML = `<article class="text">${/^\s*# /.test(text) ? '' : '<h1>About</h1>'}${marked.parse(text)}</article>`;      // a title in the file stands for this one
}

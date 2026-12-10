import { readFileSync } from 'node:fs';
const p = JSON.parse(readFileSync(0, 'utf8'));
const escape = value => String(value).replace(/[&<>"']/g, c =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const rows = [['Width', p.width + ' mm'], ['Depth', p.depth + ' mm'],
              ['Height', p.height + ' mm'], ['Material', p.material], ['Period', p.date]];
process.stdout.write(`
<header><a href="../index.html">BENCH INDEX</a><span>Object specifications</span></header>
<main><aside><b>Product record</b><a href="#measure">Dimensions</a><a href="#photos">Photographs</a><a href="../index.html">All records ↗</a></aside>
<article><p class="code">${escape(p.sku)} / ${escape(p.category)}</p><h1>${escape(p.name)}</h1>
<div class="spread"><section id="measure"><h2>Specifications</h2><table><tbody>${rows.map(([k,v]) => `<tr><th scope="row">${k}</th><td>${escape(v)}</td></tr>`).join('')}</tbody></table>
<p>${escape(p.description)}</p></section><section id="photos"><figure>${p.hero}</figure>${p.gallery}</section></div>
<nav class="pager"><a href="${escape(p.previous)}">← Previous record</a><a href="${escape(p.next)}">Next record →</a></nav></article></main>`);

'use strict';
/* 既存ページの先頭に出す、採点ページへの案内。中身は catalog.js の links で決める。
   ページ側には目印（MARK）を入れておき、register.js がその間を書き直す。 */
const { nameOf } = require('./build.js');
const CAT = require('./catalog.js');
const MARK = ['<!-- スコア案内：ここから（_src/scales/register.js が作る。直接直さない） -->', '<!-- スコア案内：ここまで -->'];
const LEAD = { T: '一緒に使うスコア・計算', R: '1回分の採点はこちら', N: '計算は新しいページに移しました' };
const CSS = `<style id="ics-scales-style">
#ics-scales{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:0 20px;box-sizing:border-box;margin:0;padding:6px 16px;background:#f2f6fb;border:0;border-bottom:1px solid #d7e2ef;color:#475569;font-size:14px;line-height:1.5;text-align:start}
#ics-scales b{color:inherit;font-weight:600}
#ics-scales a{display:inline-flex;align-items:center;min-height:40px;padding:0;color:#1a5276;background:none;border:0;font-weight:600;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
#ics-scales a:hover{color:#15324e;text-decoration-thickness:2px}
#ics-scales a:focus-visible{outline:3px solid #1f6fd1;outline-offset:2px}
#ics-scales a:target{background:#edf4fd}
#ics-scales.in{justify-content:flex-start;padding:4px 0;margin:0 0 14px;background:none}
@media(max-width:600px){#ics-scales{justify-content:flex-start}#ics-scales b{flex-basis:100%;margin-top:4px}}
@media print{#ics-scales{display:none}}
</style>`;
/* 本文の枠の中に置くページ。ほかの本文と左端をそろえる（それ以外は見出しの帯のすぐ下で、画面幅いっぱい） */
const INNER = new Set(['facial_palsy_assessment', 'periop_antithrombotic_consult', 'stroke_ic_note']);
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/* usable にあるページだけを案内に出す。以前の #tool-N で開いた人は、同じ役目のリンクの位置に着く */
module.exports = (html, slug, usable) => {
  const from = html.indexOf(MARK[0]), to = html.indexOf(MARK[1]);
  if (from < 0 || to < from) return null;
  const [kind, list, old] = CAT.links[slug];
  const ids = Object.fromEntries(Object.entries(old || {}).map(([n, s]) => [s, 'tool-' + n]));
  const items = list.split(' ').filter(s => usable.has(s)).map(s => `<a${ids[s] ? ` id="${ids[s]}"` : ''} href="${s}.html">${esc(nameOf[s][0])}</a>`);
  const nav = items.length ? `<div id="ics-scales"${kind !== 'T' || INNER.has(slug) ? ' class="in"' : ''} role="navigation" aria-label="${LEAD[kind]}"><b>${LEAD[kind]}</b>${items.join('')}</div>` : '';
  const out = html.slice(0, from) + MARK[0] + nav + html.slice(to), style = /<style id="ics-scales-style">[\s\S]*?<\/style>/;
  if (style.test(out)) return out.replace(style, () => CSS);
  // </head> を省いて書かれたページ（周術期抗血栓薬など）では、本文の最初の要素の直前に置く
  const at = out.includes('</head>') ? '</head>' : '<nav id="ics-globalnav"';
  if (!out.includes(at)) return null;
  return out.replace(at, () => CSS + '\n' + at);
};
module.exports.MARK = MARK;

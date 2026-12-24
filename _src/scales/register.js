#!/usr/bin/env node
'use strict';
/* 作ったページを、トップページ・オフライン用の一覧（sw.js）・サイトマップに登録し、
   既存ページの先頭に採点ページへの案内を出す（catalog.js の links）。
   使い方: node _src/scales/register.js           登録し直す（何度実行しても同じ結果になる）
           node _src/scales/register.js --check   書き込まずに、登録もれがないかだけ調べる
   sw.js の版番号（CACHE_NAME）は変えない。公開するときに手で1つ上げる。 */
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../..');
const { DEFS, EXISTING, GROUPS } = require('./build.js');
const links = require('./links.js');
const CAT = require('./catalog.js');
const CHECK = process.argv.includes('--check');
const THEMES = 'stroke acute epilepsy headache neuro dementia renal metabolic cardioresp digestive general nutrition medication'.split(' ');
const PURPOSES = 'calculation diagnosis treatment communication learning'.split(' ');
const esc = s => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const problems = [];
const file = f => path.join(ROOT, f), read = f => fs.readFileSync(file(f), 'utf8');
const save = (f, before, after) => { if (before === after) return; if (CHECK) problems.push(f + ' が最新ではありません'); else { fs.writeFileSync(file(f), after); console.log('更新：' + f); } };

/* 切り替え一覧と同じ順（分野順、その中は定義の順） */
const pages = GROUPS.flatMap((g, i) => DEFS.filter(d => d.g === i)).filter(d => !d.draft);
pages.forEach(d => {
  const c = CAT.pages[d.slug];
  if (!c) return problems.push(d.slug + '：catalog.js に置き場所がありません');
  c[0].split(' ').forEach(t => { if (!THEMES.includes(t)) problems.push(d.slug + '：知らないテーマ ' + t); });
  c[1].split(' ').forEach(t => { if (!PURPOSES.includes(t)) problems.push(d.slug + '：知らない用途 ' + t); });
  if (!fs.existsSync(file(d.slug + '.html'))) problems.push(d.slug + '.html がありません');
});
const ready = pages.filter(d => CAT.pages[d.slug]);

/* ---- トップページのカード ---- */
const card = d => {
  const c = CAT.pages[d.slug], tags = String(d.meta || '').split('・').map(s => s.trim()).filter(Boolean).slice(0, 3);
  return `<a class="tool-card" href="${d.slug}.html" data-scale data-name="${esc(d.name)}" data-sub="${esc(d.sub)}" data-themes="${c[0]}" data-purposes="${c[1]}" data-keywords="${esc([d.kw, c[2]].filter(Boolean).join(' '))}">
  <div class="tool-name">${esc(d.name)}｜${esc(d.sub)}</div>
  <div class="tool-desc">${esc(d.desc)}</div>
  ${tags.map(t => `<span class="tool-tag">${esc(t)}</span>`).join('')}
</a>`;
};
const START = '<!-- スコア・計算のカード：ここから（_src/scales/register.js が作る。直接直さない） -->', END = '<!-- スコア・計算のカード：ここまで -->';
let html = read('index.html');
const before = html, a = html.indexOf(START), b = html.indexOf(END);
if (a < 0 || b < a) problems.push('index.html に「スコア・計算のカード」の目印がありません');
else html = html.slice(0, a) + START + '\n' + ready.map(card).join('\n') + '\n' + html.slice(b);
const known = Object.fromEntries(EXISTING.map(e => [e[0], e]));
CAT.others.forEach(slug => {
  const e = known[slug], re = new RegExp('<a class="tool-card" href="' + slug + '\\.html"( data-scale data-name="[^"]*" data-sub="[^"]*")?');
  if (!e) return problems.push(slug + '：existing.js にありません');
  if (!re.test(html)) return problems.push(slug + '：トップページにカードがありません');
  html = html.replace(re, () => `<a class="tool-card" href="${slug}.html" data-scale data-name="${esc(e[1])}" data-sub="${esc(e[2])}"`);
});
const movedJs = 'var moved = ' + JSON.stringify(Object.fromEntries(Object.entries(CAT.moved).filter(m => ready.some(d => d.slug === m[1])).map(m => [m[0] + '.html', m[1] + '.html']))) + ';';
if (!/var moved = \{.*?\};/.test(html)) problems.push('index.html に moved の行がありません');
else html = html.replace(/var moved = \{.*?\};/, () => movedJs);
save('index.html', before, html);

/* ---- オフライン用の一覧 ---- */
const sw = read('sw.js'), missing = ready.filter(d => !sw.includes(`'./${d.slug}.html'`));
if (missing.length) {
  const anchor = "  './nihss_score.html',\n";
  if (!sw.includes(anchor)) problems.push('sw.js に差し込む位置がありません');
  else save('sw.js', sw, sw.replace(anchor, () => anchor + missing.map(d => `  './${d.slug}.html',\n`).join('')));
}

/* ---- サイトマップ ---- */
const map = read('sitemap.xml'), loc = s => `  <url><loc>https://tools.ichisouzo-lab.com/${s}</loc></url>\n`;
const lack = ready.filter(d => !map.includes(loc(d.slug).trim()));
if (lack.length) {
  const anchor = loc('');
  if (!map.includes(anchor)) problems.push('sitemap.xml に差し込む位置がありません');
  else save('sitemap.xml', map, map.replace(anchor, () => anchor + lack.map(d => loc(d.slug)).join('')));
}

/* ---- 既存ページの先頭に出す案内 ---- */
const usable = new Set(ready.map(d => d.slug).concat(CAT.others));
Object.keys(CAT.links).forEach(slug => {
  const f = slug + '.html', src = read(f), out = links(src, slug, usable);
  if (out == null) problems.push(f + '：採点ページへの案内を出す目印がありません');
  else save(f, src, out);
});

const later = Object.keys(CAT.pages).filter(s => !DEFS.some(d => d.slug === s));
if (later.length) console.log('まだ定義がないページ ' + later.length + '：' + later.join(' '));
if (problems.length) { console.error('要対応 ' + problems.length + '件\n  ' + problems.join('\n  ')); process.exit(1); }
console.log('登録 ' + ready.length + 'ページ、既存の計算 ' + CAT.others.length + 'ページ');

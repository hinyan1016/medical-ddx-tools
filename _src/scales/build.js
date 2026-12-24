#!/usr/bin/env node
'use strict';
/* 評価スケールのページを defs/*.js から作る。
   使い方: node _src/scales/build.js [slug ...]   引数なしは全ページ。
           node _src/scales/build.js --examples   定義に書いた採点例（ex）をJSONで出す。tests/test_scales.py が使う。
           node _src/scales/build.js --check      ファイルを書かずに、公開中のHTMLと一致するかだけ調べる。 */
const fs = require('fs'), path = require('path');
const HERE = __dirname, ROOT = path.resolve(HERE, '../..');
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
const GROUPS = require('./defs/groups.js'), EXISTING = require('./defs/existing.js'), PLANNED = require('./defs/planned.js');
const BROKEN = [];
const DEFS = [].concat(...fs.readdirSync(path.join(HERE, 'defs')).filter(f => !/^(groups|existing|planned)\.js$/.test(f) && f.endsWith('.js')).sort().map(f => { try { return require('./defs/' + f); } catch (e) { BROKEN.push(f + '：' + String(e.message).split('\n')[0]); return []; } }));
const SITE = 'https://tools.ichisouzo-lab.com/';
const bySlug = Object.fromEntries(DEFS.map(d => [d.slug, d]));
const nameOf = Object.fromEntries([...PLANNED.concat(EXISTING).map(e => [e[0], [e[1], e[2]]]), ...DEFS.map(d => [d.slug, [d.name, d.sub]])]);

/* ---- 文字の整形 ---- */
const esc = s => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/* 文献番号は句読点の前にそろえる（定義で「。[[1]]」と書いても「[1]。」になる） */
const rich = s => esc(s)
  .replace(/([。、])[ \t]*((?:\[\[[\d,]+\]\])+)/g, '$2$1')
  .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  .replace(/\[\[([\d,]+)\]\]/g, (m, n) => '&#8288;' + n.split(',').map(x => `<a class="c" href="#ref${x}" aria-label="文献${x}">${x}</a>`).join(''))
  .replace(/\{\{([a-z0-9_-]+)\|(.+?)\}\}/g, (m, s2, t) => { if (!nameOf[s2] && !fs.existsSync(path.join(ROOT, s2 + '.html'))) throw new Error('リンク先がありません: ' + s2); return `<a href="${s2}.html">${t}</a>`; })
  .replace(/\n/g, '<br>');
/* 式の中の x^-1.094 や 0.996^年齢 を上付きにする */
const pow = s => rich(s).replace(/\^(-?[\d.]+|年齢)/g, '<sup>$1</sup>').replace(/<sup>-/g, '<sup>−');
const js = v => {
  if (typeof v === 'function') return v.toString();
  if (Array.isArray(v)) return '[' + v.map(x => x === undefined ? 'null' : js(x)).join(',') + ']';
  if (v && typeof v === 'object') return '{' + Object.keys(v).filter(k => v[k] !== undefined).map(k => (/^[A-Za-z_$][\w$]*$/.test(k) ? k : JSON.stringify(k)) + ':' + js(v[k])).join(',') + '}';
  return JSON.stringify(v).replace(/</g, '\\u003c');
};

/* ---- 画面部品 ---- */
const CK = '<svg class="ck" viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const SW = '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const AR = '<svg width="10" height="14" viewBox="0 0 10 14" aria-hidden="true"><path d="M2 2l5 5-5 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const fieldHtml = (f, same) => {
  const unit = f.units ? `<select id="u-${f.id}" aria-label="${esc(f.label)}の単位">${f.units.map(u => `<option value="${u[1]}">${esc(u[0])}</option>`).join('')}</select>` : f.unit ? `<span class="u">${esc(f.unit)}</span>` : '';
  const type = f.type === 'date' ? 'type="date"' : `type="text" inputmode="${f.neg ? 'text' : 'decimal'}" autocomplete="off" enterkeyhint="next"${f.ph ? ` placeholder="${esc(f.ph)}"` : ''}`;
  return `<div><label for="f-${f.id}"${same ? ' class="sr"' : ''}>${esc(f.label)}${f.opt ? '<small>（任意）</small>' : ''}</label><div class="inp"><input id="f-${f.id}" ${type} aria-describedby="e-${f.id}${f.help ? ' h-' + f.id : ''}">${unit}</div>${f.help ? `<p class="hp" id="h-${f.id}">${rich(f.help)}</p>` : ''}<p class="er" id="e-${f.id}" hidden></p></div>`;
};
const tipHtml = t => t ? `<details class="tip"><summary>迷ったとき</summary>${Array.isArray(t) ? '<ul>' + t.map(x => `<li>${rich(x)}</li>`).join('') + '</ul>' : `<p>${rich(t)}</p>`}</details>` : '';
const optBtn = (o, i) => {
  const s = esc(o[1]), h = s.replace(/（[^（）]+）$/, m => `<span class="nb">${m}</span>`);
  return `<button type="button"${h !== s ? ' class="hb"' : ''} data-o="${i}" aria-pressed="false">${h}</button>`;
};
function itemHtml(it, k, D, H) {
  const head = it.g ? `<h3 class="gh">${esc(it.g)}</h3>` : '', id = `i-${it.id}`;
  const fx = it.f ? `<div class="fx">${it.f.map(f => fieldHtml(f, it.opts && it.f.length === 1 && !f.opt && (it.label + ' ' + (it.sub || '')).includes(f.label))).join('')}</div>` : '';
  if (!it.opts) return head + `<div class="row wide" data-k="${k}" id="${id}">${it.label && it.f.length > 1 ? `<p class="q">${esc(it.label)}${it.how ? `<small>${rich(it.how)}</small>` : ''}</p>` : ''}${fx}</div>`;
  if (it.yn || it.seg) {
    const wide = it.v || it.wide || (it.seg && it.opts.length > 3), pt = it.yn && !it.nopt ? `<span class="pt">${it.opts[1][0] > 0 ? '+' : ''}${it.opts[1][0]}点</span>` : '';
    return head + `<div class="row${wide ? ' wide' : fx ? ' rf' : ''}" data-k="${k}" id="${id}"><p class="q" id="q-${it.id}">${it.code ? esc(it.code) + ' ' : ''}${esc(it.label)}${pt}${it.how ? `<small>${rich(it.how)}</small>` : ''}</p>${fx}<div class="bs${it.v ? ' v"' : it.opts.length > 6 ? ` m" style="--n:${Math.ceil(it.opts.length / 2)}"` : '"'} role="group" aria-labelledby="q-${it.id}">${it.opts.map(optBtn).join('')}</div>${it.auto ? '<p class="auto" hidden></p>' : ''}</div>`;
  }
  const opts = `<div class="opts${it.opts.length === 7 ? ' n7' : ''}" role="group" aria-label="${esc((it.code ? it.code + ' ' : '') + it.label)}">${it.opts.map((o, i) => `<button type="button" class="op" data-o="${i}" aria-pressed="false"><b${String(o[0]).length > 2 ? ' class="w"' : ''}>${esc(o[0])}</b><span class="tx">${esc(o[1])}${o[2] ? `<small>${rich(o[2])}</small>` : ''}</span>${CK}</button>`).join('')}</div>`;
  if (D.solo) return `<div class="it open solo" data-k="${k}" id="${id}"><div class="it-b">${it.how ? `<p class="how">${rich(it.how)}</p>` : ''}${opts}${tipHtml(it.tip)}</div></div>`;
  return head + `<section class="it${it.f ? ' vf' : ''}" data-k="${k}" id="${id}"><${H}><button type="button" class="it-t${it.code ? '' : ' nc'}" aria-expanded="false" aria-controls="b-${it.id}">${it.code ? `<span class="code">${esc(it.code)}</span>` : ''}<span class="lb">${esc(it.label)}${it.sub ? `<small>${esc(it.sub)}</small>` : ''}</span><span class="ans"></span><span class="sc" aria-hidden="true">–</span></button></${H}><div class="it-b" id="b-${it.id}">${it.how ? `<p class="how">${rich(it.how)}</p>` : ''}${fx}${it.auto ? '<p class="auto" hidden></p>' : ''}${opts}${tipHtml(it.tip)}${it.f ? '<button type="button" class="fill nx" hidden style="margin-top:10px">次の項目へ</button>' : ''}<button type="button" class="lnk clr" hidden>この項目を未選択に戻す</button></div></section>`;
}
/* 表の1列に要る幅を文字数で見積もる（全角を1とする）。短い語と数値は途中で折らず（.w）、
   スマートフォンの幅に収まらない表と、文章の長い3列以上の表は、狭い画面だけ1行ずつ縦に並べる（.stk）。
   t.stack で true / false を指定できる。 */
const plain = s => String(s == null ? '' : s).replace(/\*\*|\[\[[\d,]+\]\]/g, '').replace(/\{\{[^|}]+\|(.+?)\}\}/g, '$1');
const emOf = s => Math.max(...plain(s).split('\n').map(x => [...x].reduce((a, c) => a + (c.codePointAt(0) < 0x2000 ? 0.56 : 1), 0)));
function tableHtml(t) {
  const n = Math.max(...t.rows.map(r => r.length)), cols = Array.from({ length: n }, (_, i) => i);
  const cap = n < 3 ? 9 : n === 3 ? 6 : 5, long = Math.max(...t.rows.map(r => Math.max(...r.map(emOf))));
  const body = cols.map(i => Math.max(...t.rows.map(r => emOf(r[i]) <= (i ? cap : 6) ? emOf(r[i]) : 5.6)));
  const need = cols.map(i => Math.max(body[i], Math.min(emOf((t.head || [])[i]), body[i] > 5 ? 5.6 : Math.max(3.2, body[i]))));
  const stack = t.stack !== undefined ? t.stack : !!t.head && n > 2 && (long > 33 || need.reduce((a, x) => a + x * 15 + 20, 0) > 340);
  const w = (c, max) => emOf(c) <= max ? ' class="w"' : '', role = (r, x) => stack ? ` role="${r}"` : '';
  const td = (c, i) => stack ? `<td role="cell"><span class="hl">${rich((t.head || [])[i] || '')}</span><div${w(c, cap)}>${rich(c)}</div></td>` : `<td${w(c, cap)}>${rich(c)}</td>`;
  return `<div class="tb${stack ? ' stk' : ''}"><table${role('table')}>${t.cap ? `<caption>${rich(t.cap)}</caption>` : ''}${t.head ? `<thead${role('rowgroup')}><tr${role('row')}>${t.head.map((h, i) => `<th scope="col"${role('columnheader')} style="min-width:${Math.round(need[i] * 15 + 20)}px">${rich(h)}</th>`).join('')}</tr></thead>` : ''}<tbody${role('rowgroup')}>${t.rows.map(r => `<tr${role('row')}>` + r.map((c, i) => i === 0 ? `<th scope="row"${role('rowheader')}${w(c, 6)}>${rich(c)}</th>` : td(c, i)).join('') + '</tr>').join('')}</tbody></table></div>`;
}
const blocks = a => (Array.isArray(a) ? a : [a]).map(b => typeof b === 'string' ? `<p>${rich(b)}</p>` : b.ul ? `<ul>${b.ul.map(x => `<li>${rich(x)}</li>`).join('')}</ul>` : b.h ? `<h3>${rich(b.h)}</h3>` : b.raw ? `<figure class="fig">${b.raw}${b.cap ? `<figcaption>${rich(b.cap)}</figcaption>` : ''}</figure>` : tableHtml(b)).join('');
function sheetHtml(D) {
  if (D.type === 'calc' && !D.items.some(i => i.opts && !i.seg && !i.nosheet)) return '';
  const rows = D.items.filter(it => it.opts && !it.nosheet).map(it => `<tr><th scope="row">${esc((it.code ? it.code + ' ' : '') + it.label)}</th><td>${it.seg ? it.opts.map(o => esc(o[1])).join(' ／ ') : it.opts.map(o => `<div><b>${esc(o[0])}</b><span>${esc(o[1])}${o[2] ? '（' + rich(o[2]) + '）' : ''}</span></div>`).join('')}</td></tr>`).join('');
  return rows;
}

/* ---- 定義の点検 ---- */
function validate(D) {
  const bad = m => { throw new Error(D.slug + ': ' + m); };
  ['slug', 'name', 'sub', 'desc', 'type', 'items', 'refs', 'about', 'checked'].forEach(k => { if (!D[k]) bad(k + ' がありません'); });
  if (!/^(sum|pick|calc)$/.test(D.type)) bad('type ' + D.type);
  if (!(D.g >= 0 && D.g < GROUPS.length)) bad('g');
  const ids = D.items.map(i => i.id).concat(...D.items.map(i => (i.f || []).map(f => f.id)));
  ids.forEach((x, i) => { if (!/^[a-z0-9_]+$/i.test(x)) bad('id ' + x); if (ids.indexOf(x) !== i) bad('id重複 ' + x); });
  D.refs.forEach((r, i) => { if (!/^https:\/\//.test(r[1] || '') && !r[3]) bad('文献' + (i + 1) + 'のURL'); });
  if (D.type === 'sum' && D.range !== false) {
    let hi = 0, lo = 0;
    D.items.filter(i => i.opts && !i.seg && !i.nc).forEach(i => { const n = i.opts.map(o => o[0]).filter(x => typeof x === 'number'); hi += Math.max(...n); lo += Math.min(...n); });
    if (Math.abs(hi - D.max) > 1e-9 || Math.abs(lo - (D.min || 0)) > 1e-9) bad(`点数の範囲 ${lo}-${hi} と定義 ${D.min || 0}-${D.max} が違います`);
  }
  if (D.bands && !D.bandGap) { const s = D.step || 1; D.bands.forEach((b, i) => { if (i && Math.abs(b[0] - D.bands[i - 1][1] - s) > 1e-9) bad('区分が連続していません ' + b[0]); }); if (D.bands[0][0] !== (D.min || 0) || D.bands[D.bands.length - 1][1] !== D.max) bad('区分の端'); }
  const all = JSON.stringify(D); (all.match(/\[\[([\d,]+)\]\]/g) || []).forEach(m => m.replace(/[\[\]]/g, '').split(',').forEach(n => { if (+n < 1 || +n > D.refs.length) bad('文献番号 ' + n); }));
  if (/[～〜]/.test(js(D))) bad('波ダッシュが入っています');
  (D.next || []).concat(D.related || []).forEach(n => { const s = Array.isArray(n) ? n[0] : n; if (!nameOf[s]) bad('関連先 ' + s); });
  (js(D).match(/=>|\blet\s|\bconst\s|`/g) || []).forEach(m => bad('古いブラウザーで動かない書き方 ' + m));
}
const keysIn = D => [].concat(...D.items.map(i => [i.key, ...(i.f || []).filter(f => f.type !== 'date').map(f => f.key)])).filter(Boolean);

/* 採点項目の半分以上に数値の欄があるページは、欄が最初から並んだ画面で始める */
const accOf = D => D.items.filter(i => i.opts && !i.yn && !i.seg);
const isEntry = D => D.entry !== undefined ? D.entry : !D.solo && accOf(D).length > 2 && D.quick !== false && accOf(D).filter(i => i.f).length * 2 >= accOf(D).length;

/* ---- 1ページ分 ---- */
const shell = read('stroke_followup.html');
const cut = (a, b) => { const i = shell.indexOf(a), j = shell.indexOf(b, i); if (i < 0 || j < 0) throw new Error('共通部品がありません: ' + a); return shell.slice(i, j + b.length); };
const SHARED = { cs: cut('<style id="ics-copymode-style">', '</style>'), cj: cut('<script id="ics-copymode">', '</script>'), base: cut('<style id="ics-base">', '</style>'), fit: cut('<style id="ics-nav-fit"', '</style>'), nav: cut('<nav id="ics-globalnav"', '</nav>'), foot: cut('<footer id="ics-footer"', '</footer>') };
const HEAD_JS = "<script>if('serviceWorker' in navigator&&location.protocol!=='file:'){navigator.serviceWorker.getRegistrations().then(function(rs){rs.forEach(function(reg){reg.update().catch(function(){})})}).catch(function(){});navigator.serviceWorker.addEventListener('message',function(e){if(e.data&&e.data.type==='SW_UPDATED'){if(document.documentElement.hasAttribute('data-dirty')){var tip=document.getElementById('updateNotice');if(tip){tip.hidden=false;tip.setAttribute('aria-live','polite')}return}window.location.reload()}})}</script>";
const LIST = { g: GROUPS, s: [...DEFS.filter(d => !d.draft).map(d => [d.slug, d.name, d.sub, d.g, d.kw || '']), ...EXISTING.map(e => [e[0], e[1], e[2], e[3], e[4] || ''])] };
const css = fs.readFileSync(path.join(HERE, 'style.css'), 'utf8').replace(/\n/g, ''), engine = fs.readFileSync(path.join(HERE, 'engine.js'), 'utf8').trim();
function strip(D) {
  const o = {};
  Object.keys(D).forEach(k => { if (['about', 'tips', 'read', 'notes', 'extra', 'refs', 'desc', 'kw', 'formula', 'next', 'related', 'checked', 'lead', 'meta', 'en', 'outKeys', 'bandNote', 'index', 'draft', 'g', 'sheetNote', 'ex', 'aboutTitle', 'tipsTitle'].includes(k)) return; o[k] = D[k]; });
  o.items = D.items.map(it => { const x = Object.assign({}, it); ['how', 'tip', 'g', 'sub'].forEach(k => delete x[k]); if (x.opts && D.type !== 'pick') x.opts = x.opts.map(v => v[3] ? [v[0], v[1], '', v[3]] : [v[0], v[1]]); if (x.f) x.f = x.f.map(f => { const y = Object.assign({}, f); delete y.help; delete y.ph; return y; }); return x; });
  return o;
}
function page(D) {
  validate(D);
  const entry = isEntry(D); if (entry) D = Object.assign({}, D, { entry: true });
  const title = `${D.name}｜${D.sub}`, H = D.items.some(i => i.g) ? 'h4' : 'h3';
  const accs = accOf(D), hasMode = !D.solo && accs.length > 2 && D.quick !== false;
  const meta = D.meta || (D.type === 'sum' ? `${D.items.filter(i => i.opts && !i.seg && !i.nc).length}項目・${(D.min || 0) < 0 ? `${D.min}${D.unit || '点'}から${D.max}` : `${D.min || 0}-${D.max}`}${D.unit || '点'}` : '');
  const nxt = (D.next || []).map(n => Array.isArray(n) ? n : [n]).map(n => { const T = bySlug[n[0]], mine = keysIn(D).concat(D.outKeys || []), ks = T ? keysIn(T).filter((k, i, a) => mine.includes(k) && a.indexOf(k) === i) : []; return `<li><a href="${n[0]}.html" data-to="${n[0]}.html"${ks.length ? ` data-keys="${ks.join(',')}"` : ''}><span>${esc(nameOf[n[0]][0])}<small>${esc(n[1] || nameOf[n[0]][1])}</small>${ks.length ? '<small class="kw"></small>' : ''}</span>${AR}</a></li>`; }).join('');
  const N = D.bands ? D.bands.map(b => (b[1] - b[0]) / (D.step || 1) + 1) : [];
  const rng = b => b[0] === b[1] ? `${b[0]}` : b[1] === D.max && D.openTop ? `${b[0]}以上` : b[0] < 0 ? `${b[0]}${D.unit || '点'}から${b[1]}` : `${b[0]}-${b[1]}`;
  const bands = D.bands ? `${D.ruler === false ? '' : `<div class="rul" aria-hidden="true"><div class="bar0">${D.bands.map((b, i) => `<i class="t${b[3]}" style="flex:${N[i]} 1 0"></i>`).join('')}</div><span class="mk" id="mk" hidden></span></div>`}<ul class="bands" id="bands">${D.bands.map(b => `<li><i class="t${b[3]}"></i><b>${rng(b)}${D.unit || '点'}</b><span>${esc(b[2])}</span></li>`).join('')}</ul>${D.bandNote ? `<p class="bnote">${rich(D.bandNote)}</p>` : ''}` : '';
  const sheet = sheetHtml(D);
  const doc = [
    `<section><h2>${esc(D.aboutTitle || (D.type === 'calc' ? 'この計算でわかること' : 'この尺度でわかること'))}</h2>${blocks(D.about)}</section>`,
    D.tips ? `<section><h2>${esc(D.tipsTitle || (D.type === 'calc' ? '迷いやすいところ' : '採点で迷いやすいところ'))}</h2><dl>${D.tips.map(t => `<div><dt>${rich(t[0])}</dt><dd>${rich(t[1])}</dd></div>`).join('')}</dl></section>` : '',
    D.read ? `<section><h2>結果の読み方</h2>${blocks(D.read)}</section>` : '',
    ...(D.extra || []).map(x => `<section><h2>${rich(x[0])}</h2>${blocks(x[1])}</section>`),
    D.formula ? `<section><h2>計算式</h2><dl class="fm">${D.formula.map(f => `<div><dt>${rich(f[0])}</dt><dd>${pow(f[1])}${f[2] ? `<small>${rich(f[2])}</small>` : ''}</dd></div>`).join('')}</dl></section>` : '',
    D.notes ? `<section><h2>使うときの注意</h2><ul>${D.notes.map(x => `<li>${rich(x)}</li>`).join('')}</ul></section>` : '',
    sheet && !D.solo ? `<section id="sheet"><h2>採点基準の一覧</h2><details><summary>一覧を開く</summary>${D.sheetNote ? `<p>${rich(D.sheetNote)}</p>` : ''}<div class="tb sheet"><table><caption>${esc(title)}（${esc(meta)}）</caption><tbody>${sheet}</tbody></table></div></details></section>` : '',
    D.related ? `<section><h2>あわせて使うもの</h2><ul class="rel">${D.related.map(s => `<li><a href="${s}.html">${esc(nameOf[s][0])}<small>${esc(nameOf[s][1])}</small></a></li>`).join('')}</ul></section>` : '',
    `<section><h2>参考文献</h2><ol class="refs">${D.refs.map((r, i) => `<li id="ref${i + 1}">${r[1] ? `<a href="${esc(r[1])}" target="_blank" rel="noopener noreferrer">${esc(r[0])}</a>` : esc(r[0])}${r[2] ? `<small>${rich(r[2])}</small>` : ''}</li>`).join('')}</ol></section>`,
    `<p class="fine">${D.type === 'calc' ? '内容' : '採点基準'}と出典の最終確認日：${esc(D.checked)}。医療者向けの採点・計算の補助です。診断や治療方針は、診察所見、最新のガイドライン・電子添文、各施設の基準とあわせて決めてください。</p>`
  ].join('');
  const flow = D.flow ? `<div class="tools"><div class="seg" id="fm" role="group" aria-label="選び方"><button type="button" data-m="list" aria-pressed="true">一覧から選ぶ</button><button type="button" data-m="flow" aria-pressed="false">質問で選ぶ</button></div></div>` : '';
  const tools = hasMode ? `<div class="tools"><div class="seg" id="md" role="group" aria-label="表示のしかた">${entry ? '<button type="button" data-m="quick" aria-pressed="true">値を入れる</button><button type="button" data-m="detail" aria-pressed="false">基準を読みながら</button>' : '<button type="button" data-m="detail" aria-pressed="true">基準を読みながら</button><button type="button" data-m="quick" aria-pressed="false">点数だけ</button>'}</div><span class="prog" id="prog"></span></div>` : D.type === 'sum' && D.items.length > 3 ? `<div class="tools"><span class="prog" id="prog" style="margin-left:0"></span></div>` : '';
  return `<!doctype html>
<html lang="ja"><head><meta charset="UTF-8">
${HEAD_JS}
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="referrer" content="no-referrer"><meta name="theme-color" content="#15324e">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="manifest.json"><link rel="apple-touch-icon" href="icons/icon-192.png">
<title>${esc(title)}｜医知創造ラボ</title>
<meta name="description" content="${esc(D.desc)}">
<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(D.desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="${SITE}${D.slug}">
<meta property="og:image" content="${SITE}assets/og-tools.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:site_name" content="医知創造ラボ"><meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<style>
${css}
</style>
${SHARED.cs}
${SHARED.cj}
${SHARED.base}
${SHARED.fit}
</head>
<body>
${SHARED.nav}
<main>
<div class="wrap">
<div class="hd">
<p id="updateNotice" class="notice" hidden>新しい版があります。入力した結果をコピーしてから、再読み込みしてください。</p>
<div class="top"><a href="index.html">← ツール一覧へ</a><button type="button" class="swb" id="swb" aria-expanded="false" aria-controls="sw">別の尺度を開く${SW}</button></div>
<div class="sw" id="sw" hidden><label class="sr" for="swq">尺度・計算を探す</label><input id="swq" type="search" placeholder="名前や病名で探す" autocomplete="off"><div id="swl"></div></div>
<header><h1>${esc(D.name)}<span>${esc(D.sub)}</span></h1>${D.lead ? `<p class="lead">${rich(D.lead)}</p>` : ''}${meta ? `<p class="meta">${esc(meta)}</p>` : ''}</header>
<div class="carry" id="carry" hidden><span id="carryT"></span> <button type="button" id="carryX">引き継ぎを取り消す</button></div>
<noscript><p class="notice">${sheet && !D.solo ? '採点にはJavaScriptが必要です。採点基準は、このページの下にある一覧で読めます。' : '使うにはJavaScriptが必要です。'}</p></noscript>
</div>
<section class="panel" id="form" aria-label="入力">${tools}${flow}${D.flow ? '<div class="flow" id="flow" hidden></div>' : ''}<div class="its" id="its">${D.items.map((it, k) => itemHtml(it, k, D, H)).join('\n')}</div>${D.fill ? `<div class="fillbox" id="fillbox"><button type="button" class="fill" id="fill">${esc(D.fill.label)}</button></div>` : ''}</section>
<section class="panel res" id="result" tabindex="-1" aria-labelledby="rh"><h2 id="rh">${esc(D.resTitle || '結果')}</h2>
<p class="big"><strong id="rv">–</strong><span id="ru"></span></p><p><span class="st" id="rs" hidden></span></p><p class="mean" id="rm"></p><p class="left" id="left" hidden></p>
${bands}<dl class="rows" id="rows" hidden></dl><ul class="warn" id="warn" hidden></ul>
<div class="outb" id="outb" hidden><div class="ics-copymode"></div><div class="txt" id="txt" tabindex="0" aria-label="カルテ用の文"></div><label class="ch"><input type="checkbox" id="ts">今の日時を入れる</label><button type="button" class="pri" id="copy">カルテ用にコピー</button><p class="say" id="say" role="status"></p></div>
${D.cmp ? '<details class="cmp"><summary>前回の点数と比べる</summary><label for="prev">前回このページでコピーした文を貼り付けると、差と変わった項目が出ます。</label><textarea id="prev" autocomplete="off"></textarea><div class="dif" id="dif"></div></details>' : ''}
${nxt ? `<div class="go" id="go"><h3>${esc(D.nextTitle || '続けて使う')}</h3><ul>${nxt}</ul></div>` : ''}
<div class="end"><button type="button" class="lnk" id="prt">この結果を印刷</button>${sheet && !D.solo ? '<button type="button" class="lnk" id="prs">採点表を印刷</button>' : ''}<button type="button" class="lnk" id="reset">入力を消す</button></div>
<p class="fine">入力した内容は保存も送信もされません。</p></section>
</div>
<div class="doc" id="doc">${doc}</div>
</main>
<div class="dock" id="dock"><div class="v" id="dvb"><b id="dv"></b><small id="du"></small><div id="ds"></div></div><button type="button" id="db" class="sub">結果へ</button></div>
<div class="toast" id="toast" role="status" hidden><span></span><button type="button">元に戻す</button></div>
<p class="sr" id="live" aria-live="polite"></p>
<script id="scale-def">window.SCALE=${js(strip(D))};
window.SCALE_LIST=${js(LIST)};</script>
<script id="scale-engine">${engine}</script>
${SHARED.foot}
</body></html>
`;
}
module.exports = { DEFS, EXISTING, GROUPS, page, validate, nameOf };
if (require.main === module) {
  const a = process.argv.slice(2), check = a.includes('--check');
  if (a.includes('--examples')) { console.log(JSON.stringify(DEFS.filter(d => !d.draft).map(d => ({ slug: d.slug, type: d.type, min: d.min || 0, max: d.max, name: d.name, range: d.range !== false && !d.compute, ex: d.ex || [] })))); process.exit(0); }
  const only = a.filter(x => !x.startsWith('--'));
  if (BROKEN.length) { console.error('読み込めない定義：' + BROKEN.join(' / ')); if (!only.length) process.exit(1); }
  only.filter(s => !bySlug[s]).forEach(s => { console.error('定義がありません：' + s); process.exitCode = 1; });
  let n = 0, diff = [];
  DEFS.filter(d => (!d.draft || only.includes(d.slug)) && (!only.length || only.includes(d.slug))).forEach(d => {
    const html = page(d), f = path.join(ROOT, d.slug + '.html');
    if (check) { if (!fs.existsSync(f) || fs.readFileSync(f, 'utf8') !== html) diff.push(d.slug); } else fs.writeFileSync(f, html, 'utf8');
    n++;
  });
  console.log((check ? '照合 ' : '作成 ') + n + 'ページ' + (check ? '・不一致 ' + diff.length + (diff.length ? '：' + diff.join(', ') : '') : ''));
  if (diff.length) process.exit(1);
}

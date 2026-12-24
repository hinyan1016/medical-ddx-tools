"""評価スケール（_src/scales/ から作るページ）をまとめて確かめる。

- 生成したHTMLが定義と一致していること（手で直した跡や、作り直し忘れがないこと）
- 360・390・1280px で横にはみ出さず、JS の例外が出ないこと
- 最小と最大の点が定義どおりで、コピー文に undefined や波ダッシュが混ざらないこと
- 入力を消す・元に戻す・コピーが動くこと、ページ内のリンク先があること
- 定義に書いた採点例（ex）のとおりに、点数・区分・計算値・注意文が出ること

単独でも使える：  python tests/test_scales.py gcs_score sofa_score
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "_src" / "scales" / "build.js"
PARALLEL = 6
MIN_EXAMPLES = {"sum": 3, "calc": 3, "pick": 1}


def node(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["node", str(BUILD), *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)


def load_defs() -> list[dict]:
    r = node("--examples")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


DEFS = load_defs()

# 同時に開いたページどうしで「簡潔版」の設定が伝わらないように、検査中は保存だけ止める
INIT = """Object.defineProperty(navigator,'clipboard',{value:{writeText:function(t){window.__copied=t;return Promise.resolve()}}});
(function(){var f=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k!=='ics-copy-mode')f.call(this,k,v)}})();"""

# 1ページ分の点検。問題があれば文の配列を返す。
CHECK = r"""
async (def) => {
  const bad = [], S = window.SCALE, api = window.ICSScale, $ = q => document.querySelector(q), $$ = q => [...document.querySelectorAll(q)];
  if (!api || !S) return ['採点の部品が読み込まれていない'];
  const dirtyText = (t, w) => { const m = /undefined|NaN|\bnull\b|\[object|Infinity|[～〜]|\*\*|\[\[|\{\{/.exec(t); if (m) bad.push(w + 'に「' + m[0] + '」がある：' + t.slice(Math.max(0, m.index - 30), m.index + 30)); };
  // 幅が足りず、文字が縦に1つずつ並んだところ
  const squeezed = (q, w) => $$(q).forEach(e => { const s = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data.trim()).join(''); if (s.length < 4) return; const r = e.getBoundingClientRect(), f = parseFloat(getComputedStyle(e).fontSize); if (r.height > f * 3.5 && r.width < f * 2.4) bad.push(w + 'で文字が縦に並ぶ：' + s.slice(0, 20)); });
  dirtyText($('main').innerText, '本文'); squeezed('main *', '本文');
  if (ICSCopy.mode() !== 'full') bad.push('コピーの初期値が詳細版ではない');
  // 画面部品
  $$('.it-t,.op,.bs button,.pri,.dock button,.seg button,.inp input').forEach(e => { const r = e.getBoundingClientRect(); if (r.width && r.height < 34) bad.push('小さいボタン ' + (e.textContent || e.id).trim().slice(0, 20) + ' ' + Math.round(r.height) + 'px'); });
  $$('main a[href^="#ref"]').forEach(a => { if (!$(a.getAttribute('href'))) bad.push('文献の行き先がない ' + a.getAttribute('href')); });
  const both = w => { ['full', 'brief'].forEach(m => { ICSCopy.setMode(m); const t = api.text(); if (!t.trim()) bad.push(w + '：コピー文（' + m + '）が空'); dirtyText(t, w + 'のコピー文（' + m + '）'); }); ICSCopy.setMode('full'); };
  const wipe = async () => { $('#reset').click(); await new Promise(r => setTimeout(r, 0)); };
  // 最小と最大
  const pickAll = f => { const o = {}; S.items.forEach(it => { if (!it.opts) return; let j = 0; it.opts.forEach((p, i) => { if (typeof p[0] === 'number' && f(p[0], typeof it.opts[j][0] === 'number' ? it.opts[j][0] : null)) j = i; }); o[it.id] = '#' + j; }); return o; };
  const setSafe = o => { try { api.set(o); return true; } catch (e) { return false; } };
  if (S.type !== 'calc') {
    for (const [nm, f, want] of [['最小', (a, b) => b === null || a < b, def.min], ['最大', (a, b) => b === null || a > b, def.max]]) {
      const all = pickAll(f), o = {}; Object.keys(all).forEach(k => { const t = Object.assign({}, o, { [k]: all[k] }); if (setSafe(t)) Object.assign(o, t); });
      api.set(o); both(nm);
      if (S.type === 'sum' && def.range && api.result().total !== want) bad.push(nm + 'の点が ' + api.result().total + '（定義は ' + want + '）');
      dirtyText($('#result').innerText, nm + 'の結果');
    }
    // コピー、消す、元に戻す
    const before = JSON.stringify(api.state().sel);
    $('#copy').click(); await new Promise(r => setTimeout(r, 10));
    if (window.__copied !== api.text()) bad.push('コピーした文と画面の文が違う');
    if (!/コピーしました/.test($('#say').textContent)) bad.push('コピー後の表示がない');
    await wipe();
    if (api.state().sel.some(x => x >= 0)) bad.push('入力を消しても選択が残る');
    if (!$('#outb').hidden) bad.push('入力を消してもコピー欄が残る');
    $('#toast button').click();
    if (JSON.stringify(api.state().sel) !== before) bad.push('元に戻すで入力が戻らない');
    await wipe();
  }
  // 採点例
  const has = (t, w) => (Array.isArray(w) ? w : [w]).every(x => t.indexOf(x) >= 0);
  def.ex.forEach(([input, want, note], n) => {
    const w = '例' + (n + 1) + (note ? '（' + note + '）' : '');
    try { api.set(input); } catch (e) { bad.push(w + '：' + e.message); return; }
    const R = api.result(), g = q => $(q).hidden ? '' : $(q).textContent, say = (k, a) => bad.push(w + '：' + k + ' は「' + a + '」、期待は「' + JSON.stringify(want[k]) + '」');
    if ('v' in want && g('#rv') !== String(want.v)) say('v', g('#rv'));
    if ('unit' in want && g('#ru') !== want.unit) say('unit', g('#ru'));
    if ('band' in want && g('#rs') !== (want.band || '')) say('band', g('#rs'));
    if ('mean' in want && !has(g('#rm'), want.mean)) say('mean', g('#rm'));
    if ('warn' in want && (want.warn === '' ? g('#warn') !== '' : !has(g('#warn'), want.warn))) say('warn', g('#warn'));
    if (want.rows) Object.keys(want.rows).forEach(k => { const r = R.rows.find(x => x[0] === k); if (!r || String(r[1]) !== String(want.rows[k])) bad.push(w + '：行「' + k + '」は「' + (r ? r[1] : 'なし') + '」、期待は「' + want.rows[k] + '」'); });
    ['full', 'brief'].forEach(m => { if (!(m in want)) return; ICSCopy.setMode(m); if (!has(api.text(), want[m])) say(m, api.text()); ICSCopy.setMode('full'); });
    if (want.go) { Object.keys(want.go).filter(s => !(def.later || []).includes(s)).forEach(s => { const a = $('#go a[data-to="' + s + '.html"]'), h = a ? a.getAttribute('href') : ''; if (!a || !has(h, want.go[s])) bad.push(w + '：' + s + 'への引き継ぎは「' + h + '」、期待は「' + want.go[s] + '」'); }); }
    if ($('#outb').hidden === false) both(w);
    dirtyText($('#result').innerText, w + 'の結果'); squeezed('#result *', w);
  });
  // どの選択肢を選んでも、結果とコピー文がおかしくならないこと
  const base = def.ex.length ? def.ex[0][0] : {};
  S.items.forEach(it => {
    if (!it.opts) return;
    if (!setSafe(base) || document.getElementById('i-' + it.id).hidden) return;
    it.opts.forEach((o, i) => {
      api.pick(it.id, i); const w = (it.label || it.id) + '「' + o[0] + '」';
      dirtyText($('#result').innerText, w + 'の結果'); if (!$('#outb').hidden) both(w);
      if (S.type !== 'sum' && /合計に含めていません/.test($('#warn').textContent)) bad.push(w + 'で、合計のないページに合計の注意が出る');
    });
  });
  await wipe();
  return [...new Set(bad)];
}
"""


async def check_one(ctxs, sem, d: dict, base: str, later: set[str]) -> list[str]:
    out: list[str] = []
    async with sem:
        for name, ctx in ctxs.items():
            page = await ctx.new_page()
            page.on("pageerror", lambda e: out.append("JSの例外：" + str(e)[:200]))
            try:
                await page.goto(base + d["slug"] + ".html", wait_until="load", timeout=20000)
                widths = [390, 360] if name == "phone" else [1280]
                for w in widths:
                    await page.set_viewport_size({"width": w, "height": 844 if name == "phone" else 900})
                    over = await page.evaluate("document.documentElement.scrollWidth-innerWidth")
                    if over > 0:
                        who = await page.evaluate("""()=>[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1&&!e.closest('.tb')).slice(0,3).map(e=>e.tagName+'.'+e.className+' '+(e.textContent||'').trim().slice(0,20)).join(' / ')""")
                        out.append(f"{w}pxで横に{over}pxはみ出す：{who}")
                if name == "phone":
                    out += await page.evaluate(CHECK, {**d, "later": sorted(later)})
                    links = await page.evaluate("[...new Set([...document.querySelectorAll('main a[href]')].map(a=>a.getAttribute('href').split('#')[0]).filter(h=>/^[^:]+\\.html$/.test(h)))]")
                    out += ["リンク先がない：" + x for x in links if not (ROOT / x).exists() and x[:-5] not in later]
            except Exception as e:  # noqa: BLE001 検査を続けて、まとめて報告する
                out.append("検査が止まった：" + str(e)[:300])
            await page.close()
    if len(d["ex"]) < MIN_EXAMPLES[d["type"]]:
        out.append(f"採点例（ex）が{len(d['ex'])}件しかない（{MIN_EXAMPLES[d['type']]}件以上）")
    return out


async def run(defs: list[dict], later: set[str] = frozenset()) -> dict[str, list[str]]:
    exe = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(**({"executable_path": exe} if exe else {}))
        except Exception:  # noqa: BLE001 同梱のChromiumがないPCでは、入っているChromeを使う
            browser = await p.chromium.launch(channel="chrome")
        phone = await browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")
        desk = await browser.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
        for c in (phone, desk):
            await c.add_init_script(INIT)
        sem = asyncio.Semaphore(PARALLEL)
        base = ROOT.as_uri() + "/"
        res = await asyncio.gather(*(check_one({"phone": phone, "desk": desk}, sem, d, base, later) for d in defs))
        await browser.close()
    return {d["slug"]: r for d, r in zip(defs, res)}


@pytest.fixture(scope="session")
def results() -> dict[str, list[str]]:
    return asyncio.run(run(DEFS))


def test_pages_match_definitions():
    r = node("--check")
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("slug", [d["slug"] for d in DEFS])
def test_scale_page(slug, results):
    assert not results[slug], "\n".join(results[slug])


if __name__ == "__main__":
    want = sys.argv[1:]
    todo = [d for d in DEFS if not want or d["slug"] in want]
    gone = sorted(set(want) - {d["slug"] for d in DEFS})
    for s in gone:
        print("NG", s, "定義がありません")
    # これから作るページ（defs/planned.js）へのリンクは、単独で使うときだけ見逃す
    later = set(re.findall(r"\['([a-z0-9_]+)'", (BUILD.parent / "defs" / "planned.js").read_text(encoding="utf-8")))
    found = asyncio.run(run(todo, later))
    ng = {k: v for k, v in found.items() if v}
    for k, v in ng.items():
        print("NG", k)
        for x in v:
            print("   -", x)
    print(f"{len(found)}ページを検査、問題あり{len(ng)}ページ")
    sys.exit(1 if ng or gone else 0)

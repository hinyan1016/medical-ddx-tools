#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""配布資料を A4・原則1枚（長いものは2枚）に収め、QRの大きさをそろえる。

印刷用CSSを <style> の末尾に1ブロックだけ入れる（画面表示は変えない）。字の大きさは
倍率 --k で決め、1枚に収まる最大の --k を実測で選ぶ。--k が下限を下回る資料は2枚とし、
2枚の中で読みやすい大きさにする。

使い方（playwright が必要）:
    python -X utf8 fit_a4.py                 # 検査だけ（枚数・QR・字の大きさ）
    python -X utf8 fit_a4.py --apply [slug …] # 入れ直す

exit: 0=全件が条件内 ／ 1=要対処
"""
import argparse, asyncio, io, re, sys
from pathlib import Path
from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
BEGIN, END = "/* handout-a4-fit:begin */", "/* handout-a4-fit:end */"
PAGE_W, PAGE_H = 190, 281        # @page margin 8mm 10mm の内側（mm）
SLACK = 0.97                     # 端末ごとの字体差のための余裕
K_MIN, K_MAX = 0.86, 1.15         # 主文 9.8pt・補足 8.6pt に掛ける倍率（下限 8.4pt／7.4pt）
K_TWO = {"flu-covid-home-care-guidance": 1.05}   # 2枚の資料で、項目が次の紙へこぼれないように決めた上限
QR_MM = 17
PX = 96 / 25.4

CSS = """
  @page{size:A4 portrait;margin:8mm 10mm;}
  @media print{
    :root{--k:%(k)s;}
    html body{background:#fff;padding:0;margin:0;}
    html body .sheet{zoom:var(--k);box-shadow:none;margin:0;max-width:none;padding:0;line-height:1.42;}
    html body .head{gap:10px;padding-bottom:4px;margin-bottom:5px;border-bottom-width:2px;}
    html body .kicker{padding:1px 9px;margin-bottom:3px;}
    html body h1{line-height:1.25;}
    html body h1 br{display:none;}
    html body .sub,html body .lead{margin-top:2px;line-height:1.42;}
    html body .qr{width:calc(23mm/var(--k));flex:0 0 calc(23mm/var(--k));padding:3px 2px 2px;}
    html body .qr svg{width:calc(%(qr)smm/var(--k));height:calc(%(qr)smm/var(--k));}
    html body .qr .qr-cap,html body .qr .qr-cap *{white-space:normal;line-height:1.25;margin-top:1px;}
    html body .qr .qr-cap{font-size:calc(6.6pt/var(--k));}
    html body .qr-links{display:flex;flex-direction:row;gap:5px;flex:0 0 auto;}
    html body .cols{gap:12px;break-inside:auto;page-break-inside:auto;}
    html body h2{line-height:1.3;margin:6px 0 3px;padding:2px 10px;break-before:auto;page-break-before:auto;break-after:avoid;}
    html body ul.checks{margin-top:0;}
    html body ul.checks li{line-height:1.4;padding:2px 1px;}
    html body .fh,html body .alert,html body .alert2{padding:5px 10px;margin-top:5px;break-before:auto;page-break-before:auto;}
    html body .alert[style]{margin-bottom:5px !important;}
    html body .fh .ft,html body .alert .at,html body .alert2 .at{line-height:1.35;margin-bottom:3px;}
    html body .fh .fitems,html body .fast,html body .fast2{gap:4px 6px;margin-top:0;}
    html body .fh .fitems div,html body .fast div,html body .fast2 div{padding:3px 8px;line-height:1.38;}
    html body .fh .fitems .l,html body .fast .l,html body .fast2 .l{margin-bottom:0;}
    html body .fh .fnote,html body .alert .daily,html body .alert2 .daily{margin-top:3px;padding-top:3px;line-height:1.4;}
    html body .alert .call{margin-top:2px;}
    html body .compare,html body .ba,html body .ring,html body .judge,html body .tbl,html body .stathero,html body .week,html body .stage{margin-top:4px;}
    html body .compare div,html body .ba div,html body .judge div,html body .tbl div,html body .start div,html body .formula{padding:4px 9px;line-height:1.4;}
    html body .compare .l,html body .ba .l,html body .judge .l{margin-bottom:1px;}
    html body .bothnote{margin-top:4px;padding:3px 10px;line-height:1.4;}
    html body .tblnote,html body .stagenote,html body .weeknote{margin-top:3px;line-height:1.35;}
    html body .stage th,html body .stage td{padding:3px 7px;line-height:1.35;}
    html body .week td{padding-top:7px;padding-bottom:7px;height:calc(7mm/var(--k));}
    html body .memo{margin-top:6px !important;padding:3px 10px 6px;}
    html body .memo .mtitle,html body .memo .mtext{margin:0;line-height:1.35;}
    html body .memo .mrow{padding:0;min-height:calc(6.4mm/var(--k));align-items:flex-end;}
    html body .memo .mlabel{line-height:1.25;}
    html body .foot{margin-top:5px;padding-top:3px;line-height:1.35;}
    html body .foot br{display:none;}
    html body .fh,html body .alert,html body .alert2,html body .memo,html body ul.checks li,html body .foot,html body .compare,html body .ba,html body table{break-inside:avoid;page-break-inside:avoid;}
%(extra)s  }
"""
# 1枚に収まらないときだけ、順に詰める
FLOW = """    html body ul.checks li br{display:none;}
    html body ul.checks .why{margin-left:.5em;}
"""
TWO = """    html body .sheet>ul.checks{display:grid;grid-template-columns:1fr 1fr;column-gap:14px;}
    html body .memo{display:grid;grid-template-columns:1fr 1fr;column-gap:16px;}
    html body .memo>:not(.mrow){grid-column:1/-1;}
"""
LEVELS = ["", FLOW, FLOW + TWO, TWO]
K_GOOD = 0.96
# 部品の名前や元の字の大きさが違う資料。もとの字が小さい分だけ、倍率の上限を上げる
SMALL = """    html body .qr-box{width:calc(23mm/var(--k));flex:0 0 calc(23mm/var(--k));padding:0;}
    html body .qr-box svg{width:calc(17mm/var(--k));height:calc(17mm/var(--k));}
    html body .qr-box .qr-label{font-size:calc(6.6pt/var(--k));line-height:1.25;margin-top:2px;}
    html body .head-main{padding-right:0;}
    html body .sheet>a>span:first-child{width:calc(17mm/var(--k)) !important;flex:0 0 calc(17mm/var(--k)) !important;}
    html body .qr-box ~ *{min-width:0;}
    html body .sheet:has(.qr-box)>a{display:none !important;}
    html body .alert p,html body .lead{line-height:1.45;}
"""
SMALL_SLUGS = {"dementia-ckd", "dementia-sleep-apnea", "dementia-multiple-risk-factors"}
# 表と出典が中心の資料（アンチエイジング・帯状疱疹）。余白と倍率、QRだけをそろえる
LITE = """
  @page{size:A4 portrait;margin:8mm 10mm;}
  @media print{
    :root{--k:%(k)s;}
    html body{background:#fff;padding:0;margin:0;}
    html body .sheet{zoom:var(--k);box-shadow:none;margin:0;max-width:none;padding:0;}
    html body .qr{width:calc(23mm/var(--k));flex:0 0 calc(23mm/var(--k));padding:3px 2px 2px;}
    html body .qr svg{width:calc(%(qr)smm/var(--k));height:calc(%(qr)smm/var(--k));}
    html body .qr .qr-cap{font-size:calc(6.6pt/var(--k));line-height:1.25;margin-top:1px;}
%(extra)s  }
"""


def is_lite(slug):
    return slug.startswith("anti-aging-") or slug == "shingles-adult-vaccines-guidance"


def with_block(html, css):
    """印刷用ブロックを入れ替える（無ければ最初の </style> の直前に入れる）。"""
    html = re.sub(r"\n?  " + re.escape(BEGIN) + r".*?" + re.escape(END), "", html, flags=re.S)
    if css is None:
        return html
    nl = "\r\n" if "\r\n" in html else "\n"
    block = ("\n  " + BEGIN + css.rstrip() + "\n  " + END + "\n").replace("\n", nl)
    i = html.index("</style>")
    return html[:i].rstrip() + block + html[i:]


def css(k, extra="", base=CSS):
    return base % {"k": ("%.3f" % k).rstrip("0").rstrip("."), "qr": QR_MM, "extra": extra}


def read(p):
    return io.open(p, encoding="utf-8", newline="").read()


async def measure(page, html, path, ks):
    """各 k での .sheet の高さを、印刷領域の高さに対する比で返す。"""
    await page.goto(path.as_uri())
    await page.set_content(html, wait_until="load")
    await page.emulate_media(media="print")
    out = []
    for k in ks:
        out.append(await page.evaluate(
            "k=>{document.documentElement.style.setProperty('--k',k);"
            "return document.querySelector('.sheet').getBoundingClientRect().height}", k) / (PAGE_H * PX))
    return out


async def fit(br, slug, dry):
    """収まる最大の倍率を選ぶ。詰め方は、読みやすいものから順に試す。"""
    p = HERE / slug / "index.html"
    src = read(p)
    pg = await br.new_page(viewport={"width": round(PAGE_W * PX), "height": 1060})
    lite, small = is_lite(slug), slug in SMALL_SLUGS
    base, kmax = LITE if lite else CSS, 1.45 if small else 1.25 if lite else K_MAX
    levels = [""] if lite else [SMALL] if small else LEVELS
    ks = [round(kmax - .01 * i, 3) for i in range(int(round((kmax - .70) / .01)) + 1)]
    best, first = (0, 0), None
    for lv, extra in enumerate(levels):
        hs = await measure(pg, with_block(src, css(1, extra, base)), p, ks)
        first = first or hs
        one = next((k for k, h in zip(ks, hs) if h <= SLACK), 0)
        if one > best[0] + .015:
            best = (one, lv)
        if best[0] >= K_GOOD:
            break
    if best[0] >= K_MIN:
        k, lv, n = best[0], best[1], 1
    else:
        k, lv, n = next((k for k, h in zip(ks, first) if h <= 1.80), K_MIN), 0, 2
        k = min(k, K_TWO.get(slug, k))
    while True:  # 改ページの位置は実際に印刷して確かめる
        out = with_block(src, css(k, levels[lv], base))
        await pg.set_content(out, wait_until="load")
        pdf = await pg.pdf(prefer_css_page_size=True, print_background=True)
        pages = len(re.findall(rb"/Type\s*/Page\b", pdf))
        if pages <= n or k <= .8:
            break
        k = round(k - .01, 3)
    n = pages
    await pg.close()
    if not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(out)
    return slug, n, k, lv, best[0], first[ks.index(1.0)]


async def audit(br, slug):
    """印刷したときの枚数と、QRの大きさを確かめる。"""
    p = HERE / slug / "index.html"
    pg = await br.new_page(viewport={"width": round(PAGE_W * PX), "height": 1060})
    await pg.goto(p.as_uri())
    await pg.emulate_media(media="print")
    qr = await pg.evaluate(
        "()=>[...document.querySelectorAll('svg')].map(s=>s.getBoundingClientRect())"
        ".filter(r=>r.width>30&&Math.abs(r.width-r.height)<2).map(r=>r.width*25.4/96)")
    pdf = await pg.pdf(prefer_css_page_size=True, print_background=True)
    await pg.close()
    pages = len(re.findall(rb"/Type\s*/Page\b", pdf))
    bad = ["%d枚" % pages] if pages > 2 else []
    bad += ["QR %.1fmm" % w for w in qr if w > 20]
    return slug, pages, bad


async def main(slugs, apply):
    async with async_playwright() as pw:
        br, sem = await pw.chromium.launch(), asyncio.Semaphore(6)

        async def run(f, *a):
            async with sem:
                return await f(br, *a)
        if apply:
            for r in await asyncio.gather(*[run(fit, s, False) for s in slugs]):
                print("%-36s %d枚 k=%.2f 詰め%d (1枚なら%.2f, k=1で%.2f)" % r)
        res = await asyncio.gather(*[run(audit, s) for s in slugs])
        await br.close()
    bad = [r for r in res if r[2]]
    for s, _, b in bad:
        print("要対処:", s, "／".join(b))
    print("検査 %d件：1枚 %d・2枚 %d・要対処 %d" % (
        len(res), sum(r[1] == 1 for r in res), sum(r[1] == 2 for r in res), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--apply", action="store_true", help="印刷用CSSを入れ直してから検査する")
    a = ap.parse_args()
    if a.apply and not a.slugs:
        ap.error("--apply は対象の資料名を指定してください")
    slugs = a.slugs or sorted(d.name for d in HERE.iterdir() if (d / "index.html").exists())
    sys.exit(asyncio.run(main(slugs, a.apply)))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""オフライン版の全HTMLを、ネットワークを遮断した Chromium で開いて確かめる（v1.5〜）。

見るもの: JavaScript の例外・console.error／http(s) への要求（遮断して記録）／読み込みに失敗した画像。
目次の検索・種類の絞り込みと、ツール一覧の配布資料表示も操作して確かめる。

使い方:
    PYTHONIOENCODING=utf-8 python browser_check.py <展開済みフォルダ> [--json 結果.json]
exit: 0=問題なし / 1=問題あり / 2=未検査（HTMLが無い等）
"""

import argparse
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    pages = sorted(p for p in root.rglob("*.html"))
    if not pages:
        print("未検査: HTML がありません")
        return 2

    problems = []
    with sync_playwright() as pw:
        # 既定は playwright install で入れた Chromium。別の Chromium を使うときは PW_CHROMIUM_PATH で指定する。
        exe = os.environ.get("PW_CHROMIUM_PATH") or None
        browser = pw.chromium.launch(executable_path=exe)
        ctx = browser.new_context(offline=True)
        external = []

        def on_route(route):
            external.append(route.request.url)
            route.abort()

        ctx.route("http://**/*", on_route)
        ctx.route("https://**/*", on_route)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
        page.on("console", lambda m: errors.append("console.error: %s" % m.text) if m.type == "error" else None)

        for p in pages:
            rel = p.relative_to(root).as_posix()
            errors.clear()
            external.clear()
            try:
                page.goto(p.as_uri(), wait_until="load", timeout=30000)
                # 遅延読み込みの画像も読ませる
                page.evaluate("""() => { document.querySelectorAll('img[loading="lazy"]').forEach(i => i.loading = 'eager');
                                          window.scrollTo(0, document.body ? document.body.scrollHeight : 0); }""")
                page.wait_for_timeout(300)
                broken = page.evaluate("""() => Array.from(document.images)
                    .filter(i => i.getAttribute('src') && i.complete && i.naturalWidth === 0)
                    .map(i => i.getAttribute('src'))""")
            except Exception as e:  # noqa: BLE001
                problems.append({"page": rel, "kind": "load", "detail": str(e)[:200]})
                continue
            for e in errors:
                # 利用者が置く任意ファイル「紹介状単語データ.js」が無いときの読込失敗（公開版でも同じ・内蔵プリセットで動く）
                if rel == "tools/referral_helper.html" and "ERR_FILE_NOT_FOUND" in e:
                    continue
                # 公開版でも assets/NotoSansJP-VF.ttf が 404（2026-11-01 確認）。代替フォントで表示される
                if rel == "infographics/orforglipron/index.html" and "ERR_FILE_NOT_FOUND" in e:
                    continue
                problems.append({"page": rel, "kind": "js", "detail": e[:300]})
            for u in external:
                problems.append({"page": rel, "kind": "external", "detail": u[:200]})
            for s in broken:
                problems.append({"page": rel, "kind": "image", "detail": s[:200]})

        # 操作の確認
        ops = {}
        page.goto((root / "index.html").as_uri())
        total = page.evaluate("DATA.length")
        page.fill("#q", "てんかん 重積")
        ops["search_epilepticus"] = page.locator("#list a").all_inner_texts()
        page.fill("#q", "")
        page.select_option("#section", "症状チェッカー")
        ops["section_checkers"] = page.locator("#list a").count()
        page.select_option("#section", "")
        page.fill("#q", "非運動症状")
        ops["search_handout_desc"] = page.locator("#list a").all_inner_texts()
        ops["toc_total"] = total
        page.goto((root / "tools" / "index.html").as_uri())
        page.wait_for_timeout(800)
        hrefs = page.evaluate("""() => Array.from(document.querySelectorAll('a[href*="handouts/"]'))
            .map(a => a.getAttribute('href')).filter(h => h.indexOf('/index.html') > 0 && h.indexOf('../handouts/') === 0)""")
        ops["tools_index_handout_links"] = len(hrefs)
        missing = [h for h in hrefs if not (root / "tools" / h).resolve().exists()]
        ops["tools_index_handout_links_missing"] = missing
        if not ops["search_epilepticus"]:
            problems.append({"page": "index.html", "kind": "op", "detail": "「てんかん 重積」で0件"})
        if not ops["search_handout_desc"]:
            problems.append({"page": "index.html", "kind": "op", "detail": "説明文検索「非運動症状」で0件"})
        if not hrefs or missing:
            problems.append({"page": "tools/index.html", "kind": "op",
                             "detail": "配布資料リンク %d 件・欠落 %d 件" % (len(hrefs), len(missing))})
        browser.close()

    print("HTML %d ファイルを開きました。" % len(pages))
    print("操作確認: %s" % json.dumps(ops, ensure_ascii=False))
    if problems:
        print("問題 %d 件:" % len(problems))
        for x in problems[:60]:
            print("  [%s] %s  %s" % (x["kind"], x["page"], x["detail"]))
    else:
        print("問題 0 件（JSエラー・外部要求・画像失敗・操作確認）")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"pages": len(pages), "ops": ops, "problems": problems}, f, ensure_ascii=False, indent=1)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

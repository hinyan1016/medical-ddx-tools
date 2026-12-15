#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""オフライン版バンドルの検証。

医療情報課への申請根拠と、現場でのリンク切れ防止を兼ねる。

  検査1  相対リンクの実在確認（file:// で 404 にならないか）
  検査2  外部リソース参照の残存（外部通信の有無）
  検査3  生きた外部リンク・埋め込みの残存
  検査4  Service Worker / 通信 / 保存 API の残存
  検査5  各ページの <title> 有無（目次に載らないページの検出）

exit 0=全合格 / 1=FAIL あり
"""

import os
import re
import sys
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))

RE_LINK = re.compile(r'(?:href|src)="([^"]+)"', re.I)
RE_RES_EXT = re.compile(
    r'<(?:script|link|img|iframe|source)\b[^>]*\b(?:src|href)="(https?://[^"]*)"'
    r"|@import\s+url\(\s*['\"]?(https?://[^'\")]*)", re.I)
RE_LIVE_ANCHOR = re.compile(r'<a\b[^>]*\bhref="https?://[^"]*"', re.I)
RE_IFRAME = re.compile(r'<iframe\b', re.I)
RE_TITLE = re.compile(r'<title>\s*(\S.*?)</title>', re.S | re.I)
RE_NET_API = re.compile(r'\bserviceWorker\b|\bfetch\s*\(|\bXMLHttpRequest\b|'
                        r'\blocalStorage\b|\bsessionStorage\b|\bindexedDB\b|\bnavigator\.sendBeacon\b')

# 意図して置いている参照・API（2026-11-01 v1.5 で追加）。
# referral_helper の「紹介状単語データ.js」は利用者が自分のフォルダに置く任意ファイルで、無ければ内蔵プリセットで動く。
OPTIONAL_LINKS = {("tools/referral_helper.html", "./紹介状単語データ.js")}
# neuro_exam_helper は自分で登録したマイ診察セット・定型フレーズだけを localStorage に保存する
# （トップと README に明記）。serviceWorker は保存HTMLから SW 登録を取り除く処理の文字列。
# referral_helper は 2026-12-10 から、登録した単語・定型文だけを localStorage に自動保存する
# （本文・紹介目的・患者名は保存しない。トップと README に明記）。
ALLOWED_API = {
    "tools/neuro_exam_helper.html": {"localStorage", "serviceWorker"},
    "tools/referral_helper.html": {"localStorage"},
    # 2026-12 追加（自動作成の開始時に確認）。いずれもブラウザー内だけの保存で、外部へは送らない。
    # ツール一覧: お気に入り・最近使ったもの・表示の切り替え
    "tools/index.html": {"localStorage"},
    # NeuroFind: 表示の切り替え・お気に入り。serviceWorker は http(s) のときだけ動く登録文
    "tools/neuro_test_navigator.html": {"localStorage", "serviceWorker"},
    # 神経伝導検査 所見作成: protocol !== 'file:' のときだけ動く SW 更新確認
    "tools/ncs_report_writer.html": {"serviceWorker"},
    # 成人の複視: 入力中の所見をこのブラウザーに保存（リセットで消去）。トップ・README に明記
    "tools/diplopia-differential.html": {"localStorage"},
    # 2026-12-10 追加（内容を確認）。
    # 一般診察所見 記載補助: location.protocol === 'https:' のときだけ動く、古い SW の登録解除
    "tools/general_exam_helper.html": {"serviceWorker"},
    # 周術期抗血栓薬コンサルト返書: 入力中の内容を sessionStorage に保持（タブを閉じると消える）。
    # トップ・README に明記
    "tools/periop_antithrombotic_consult.html": {"sessionStorage"},
    # 2026-12-15 追加（内容を確認）。どちらも保存HTML（file:）では動かない SW 更新確認で、外部へは送らない。
    # 神経局在: location.protocol !== 'file:' のときだけ動く
    "tools/nerve_localization.html": {"serviceWorker"},
    # 脳梗塞IC記録: location.protocol === 'https:' のときだけ動く
    "tools/stroke_ic_note.html": {"serviceWorker"},
    # 必要エネルギー・タンパク質・水分量計算: 登録した自施設の食種（食種名・エネルギー・蛋白など）と
    # コピー文の詳細版／簡潔版の選択だけを保存。患者の入力は保存しない。トップ・README に明記
    "tools/calorie_protein_calculator.html": {"localStorage"},
}
# ここに無いページで保存・通信APIが見つかると、自動リリースは止まる。内容を確かめてから足すこと。

SKIP_SCHEMES = ("http:", "https:", "//", "mailto:", "tel:", "javascript:", "data:", "#")

RE_COMMENT = re.compile(r"<!--.*?-->", re.S)
# file:// では発火しないようプロトコルで自己ガードしている Service Worker 登録。
# 文字列 serviceWorker は残るが、閉域網で通信することはないので FAIL にしない。
RE_SW_PROTOCOL_GUARDED = re.compile(
    r"<script>\s*if\s*\(\s*window\.location\.protocol(?:\.startsWith\('http'\)|\.indexOf\('http'\)\s*===\s*0)"
    r"\s*&&\s*'serviceWorker'\s*in\s*navigator\s*\).*?</script>", re.S)


# 全ツール共通のカルテ用コピー文「詳細版／簡潔版」切り替え（2026-12〜）。選んだ版だけを
# localStorage の ics-copy-mode に保存する。入力内容は保存しない。トップ・README に明記。
RE_COPYMODE = re.compile(r'<script id="ics-copymode">.*?</script>', re.S)


def strip_noise(text):
    """検査対象を「ブラウザが実際に解釈する実体」だけにする。

    HTMLコメントの中の手順メモ（例: href="記事URL" という書き方の説明）を
    実リンクとして数えてしまい、偽FAILになっていた。
    プロトコル自己ガード付きの SW 登録も同様に実害が無いので除く。
    """
    text = RE_COMMENT.sub("", text)
    text = RE_SW_PROTOCOL_GUARDED.sub("", text)
    text = RE_COPYMODE.sub("", text)
    return text


def html_files(root):
    for base, _dirs, files in os.walk(root):
        for name in sorted(files):
            if name.lower().endswith(".html"):
                yield os.path.join(base, name)


def check(root):
    broken, ext_res, live_ext, net_api, no_title = [], [], [], [], []
    total = 0

    for path in html_files(root):
        total += 1
        rel = os.path.relpath(path, root)
        with open(path, encoding="utf-8") as f:
            text = strip_noise(f.read())

        for url in RE_LINK.findall(text):
            if url.startswith(SKIP_SCHEMES) or not url.strip():
                continue
            # JavaScript が実行時に組み立てる href（例: href="' + item.u + '"）は静的には解決できない。
            # 外部URLになる場合はページ側のクリックガードで止めるため、ここでは対象外にする。
            if "'" in url or "+" in url or "${" in url:
                continue
            target = unquote(url.split("#")[0].split("?")[0])
            if not target:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if not os.path.exists(resolved):
                if (rel.replace(os.sep, "/"), url) in OPTIONAL_LINKS:
                    continue
                broken.append((rel, url))

        for m in RE_RES_EXT.finditer(text):
            ext_res.append((rel, m.group(1) or m.group(2)))
        if RE_LIVE_ANCHOR.search(text):
            live_ext.append((rel, RE_LIVE_ANCHOR.search(text).group(0)[:80]))
        if RE_IFRAME.search(text):
            live_ext.append((rel, "<iframe>"))
        for m in RE_NET_API.finditer(text):
            if m.group(0) in ALLOWED_API.get(rel.replace(os.sep, "/"), ()):
                continue
            net_api.append((rel, m.group(0)))
        if not RE_TITLE.search(text):
            no_title.append((rel, "<title> なし"))

    return total, broken, ext_res, live_ext, net_api, no_title


def report(label, items, limit=25):
    if not items:
        print("  [PASS] %s : 0 件" % label)
        return 0
    print("  [FAIL] %s : %d 件" % (label, len(items)))
    for rel, detail in items[:limit]:
        print("         %s  ->  %s" % (rel, detail))
    if len(items) > limit:
        print("         … 他 %d 件" % (len(items) - limit))
    return 1


SEARCH_BASES = [
    os.path.join(os.path.expanduser("~"), "ichisouzo-offline-build"),
    HERE,
]


def find_bundles():
    """バンドル候補をすべて返す。

    通常版と軽量版の両方を作るため、1つだけ選ぶと片方が未検査のまま
    「PASS」と記録される。見つかったものは全部検査する。
    """
    found = []
    for base in SEARCH_BASES:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name)
            if os.path.isdir(path) and name.startswith("ichisouzo-offline-"):
                found.append(path)
    return found


def main():
    if len(sys.argv) > 1:
        roots = [os.path.abspath(sys.argv[1])]
    else:
        roots = find_bundles()
    if not roots:
        print("バンドルが見つかりません。先に build_offline_bundle.py を実行してください。")
        return 2

    print("検査対象 %d 件: %s\n" % (len(roots), ", ".join(os.path.basename(r) for r in roots)))
    worst = 0
    for root in roots:
        code = check_one(root)
        worst = max(worst, code)
    return worst


def check_one(root):
    print("=" * 60)
    print("検証対象: %s\n" % root)
    total, broken, ext_res, live_ext, net_api, no_title = check(root)
    print("HTML %d ファイルを検査しました。\n" % total)

    # 0 件は「合格」ではなく「未検査」。空フォルダを掴んだときに PASS を返さない。
    if total == 0:
        print("判定: 未検査 — HTML が 1 件もありません。検証対象の指定を確認してください。")
        return 2

    fails = 0
    fails += report("検査1 リンク切れ（相対リンクの実在）", broken)
    fails += report("検査2 外部リソース参照の残存", ext_res)
    fails += report("検査3 生きた外部リンク・埋め込みの残存", live_ext)
    fails += report("検査4 通信・保存APIの残存", net_api)
    fails += report("検査5 <title> の無いページ", no_title)

    print("\n" + ("=" * 56))
    if fails:
        print("判定: FAIL — %d 項目に問題があります。" % fails)
    else:
        print("判定: PASS — このバンドルは外部通信を行わず、リンク切れもありません。")
    print("=" * 56)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

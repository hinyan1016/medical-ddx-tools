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
# 外へ通信する API。許可リストに無いページで見つかれば FAIL（自動リリースを止める）。
RE_NET_API = re.compile(r'\bfetch\s*\(|\bXMLHttpRequest\b|\bnavigator\.sendBeacon\b|'
                        r'\bnew\s+WebSocket\b|\bnew\s+EventSource\b')
# 端末の中だけで完結する API（2026-12-15 から止めない）。保存はこのブラウザー内だけで、外へは出ない。
# serviceWorker は file:// では登録できない（Chromium も Edge も http(s) 限定）ので、閉域網で通信は起きない。
# 許可リストに無いページで見つかったら「情報」として表示し、題名をトップ・README・リリースノートに自動で載せる。
RE_LOCAL_API = re.compile(r'\bserviceWorker\b|\blocalStorage\b|\bsessionStorage\b|\bindexedDB\b')
STORAGE_APIS = {"localStorage", "sessionStorage", "indexedDB"}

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
# ここにあるページは、保存する内容をトップ・README・リリースノートに手で書いてある（確認済み）。
# ここに無いページで通信API（RE_NET_API）が見つかると、自動リリースは止まる。
# 端末内保存（RE_LOCAL_API）だけなら止めず、題名を「自動検出」として案内に載せる。
# 中身を確かめたら、ここと release.py・build_offline_bundle.py の案内文に足すと「自動検出」から外れる。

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

# スコア・計算ページ共通の採点処理（_src/scales/engine.js、2026-12〜）。表示方法（基準を読みながら／点数だけ）だけを
# localStorage の ics-scale-mode に保存する。入力した値や点数は保存しない。トップ・README に明記。
# 次の2つの呼び出しだけを除くので、同じ処理に別の保存が加わったときは今までどおり検出される。
RE_SCALE_MODE = re.compile(r"\blocalStorage\.(?:setItem\('ics-scale-mode',|getItem\('ics-scale-mode'\))")


def strip_noise(text):
    """検査対象を「ブラウザが実際に解釈する実体」だけにする。

    HTMLコメントの中の手順メモ（例: href="記事URL" という書き方の説明）を
    実リンクとして数えてしまい、偽FAILになっていた。
    プロトコル自己ガード付きの SW 登録も同様に実害が無いので除く。
    """
    text = RE_COMMENT.sub("", text)
    text = RE_SW_PROTOCOL_GUARDED.sub("", text)
    text = RE_COPYMODE.sub("", text)
    text = RE_SCALE_MODE.sub("", text)
    return text


def html_files(root):
    for base, _dirs, files in os.walk(root):
        for name in sorted(files):
            if name.lower().endswith(".html"):
                yield os.path.join(base, name)


def unlisted_local_api(rel, text):
    """許可リストに無い、端末内で完結する API の名前（ソート済み）。text は strip_noise 済み。"""
    allowed = ALLOWED_API.get(rel.replace(os.sep, "/"), ())
    return sorted({m.group(0) for m in RE_LOCAL_API.finditer(text)} - set(allowed))


def page_title(text, fallback):
    m = RE_TITLE.search(text)
    if not m:
        return fallback
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    # 末尾のサイト名（「｜医知創造ラボ」等）だけを落とす。「紹介状（診療情報提供書）…」のような題名は切らない。
    for sep in ("｜", "|", " - "):
        head, _s, tail = title.rpartition(sep)
        if head and re.search(r"医知創造|ichisouzo", tail, re.I):
            title = head.strip()
    return title or fallback


def unlisted_storage_titles(root):
    """許可リストに無く、端末内に保存する処理（localStorage 等）を含むページの題名。

    トップ・README・リリースノートの「ブラウザー内に保存するページ」に自動で書き足すために使う。
    serviceWorker だけのページは入力を保存しないので含めない。
    """
    titles = []
    for path in html_files(root):
        rel = os.path.relpath(path, root)
        with open(path, encoding="utf-8") as f:
            text = strip_noise(f.read())
        if STORAGE_APIS & set(unlisted_local_api(rel, text)):
            titles.append(page_title(text, os.path.basename(path)[:-5]))
    return list(dict.fromkeys(titles))


def auto_storage_sentence(titles):
    """許可リストに無い端末内保存ページを案内に足す一文（無ければ空）。build・release の両方が使う。"""
    if not titles:
        return ""
    return ("このほか、次のページもブラウザー内に保存する処理を含みます（自動で検出したもので、"
            "保存する内容は個別に確認していません。外部には送信しません）："
            + "、".join("「%s」" % t for t in titles) + "。")


def check(root):
    broken, ext_res, live_ext, net_api, no_title, local_api = [], [], [], [], [], []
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
        found = unlisted_local_api(rel, text)
        if found:
            local_api.append((rel, "・".join(found)))
        if not RE_TITLE.search(text):
            no_title.append((rel, "<title> なし"))

    return total, broken, ext_res, live_ext, net_api, no_title, local_api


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
    total, broken, ext_res, live_ext, net_api, no_title, local_api = check(root)
    print("HTML %d ファイルを検査しました。\n" % total)

    # 0 件は「合格」ではなく「未検査」。空フォルダを掴んだときに PASS を返さない。
    if total == 0:
        print("判定: 未検査 — HTML が 1 件もありません。検証対象の指定を確認してください。")
        return 2

    fails = 0
    fails += report("検査1 リンク切れ（相対リンクの実在）", broken)
    fails += report("検査2 外部リソース参照の残存", ext_res)
    fails += report("検査3 生きた外部リンク・埋め込みの残存", live_ext)
    fails += report("検査4 通信APIの残存", net_api)
    fails += report("検査5 <title> の無いページ", no_title)
    if local_api:
        # 止めない。保存する内容を確かめたら ALLOWED_API と案内文に足す（足すまでは「自動検出」として案内に載る）。
        print("  [情報] 許可リストに無い端末内保存・SW 登録（止めない・案内に自動で載せる） : %d 件" % len(local_api))
        for rel, detail in local_api[:25]:
            print("         %s  ->  %s" % (rel, detail))
        if os.environ.get("GITHUB_ACTIONS"):
            print("::warning title=オフライン版::許可リストに無い端末内保存・SW 登録 %d 件: %s"
                  % (len(local_api), ", ".join(rel.replace(os.sep, "/") for rel, _d in local_api[:10])))

    print("\n" + ("=" * 56))
    if fails:
        print("判定: FAIL — %d 項目に問題があります。" % fails)
    else:
        print("判定: PASS — このバンドルは外部通信を行わず、リンク切れもありません。")
    print("=" * 56)
    return 1 if fails else 0


if __name__ == "__main__":
    # Windows のコンソール（cp932）で「—」等が書けず落ちるのを防ぐ
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())

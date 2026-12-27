#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""院内スタンドアローンPC（電子カルテ端末）向け オフライン版バンドル ビルドスクリプト。

公開版の HTML 資産を file:// で動く形に変換して 1 フォルダにまとめる。

変換内容:
  1. Service Worker 登録コードを除去（file:// では登録できずコンソールにエラーが出る）
  2. manifest / apple-touch-icon リンクを除去
  3. Google Fonts の <link> を除去し、font-family に Windows 同梱フォントの代替を追加
     （閉域網では外部フォント取得がタイムアウトするまで描画が待たされる）
  4. href="foo/" 形式のディレクトリリンクを href="foo/index.html" に書き換え
     （file:// にはインデックス解決が無く、フォルダ一覧が表示されてしまう）
  5. 自サイト内リンク（tools/check.ichisouzo-lab.com）はバンドル内の相対パスへ張り替え
  6. 残る外部リンク・iframe は無効化（クリックしても何も起きないテキストにする）
  7. オフライン用トップページ（全件インクリメンタル検索つき）を生成

使い方:
    PYTHONIOENCODING=utf-8 python build_offline_bundle.py            # ビルドのみ
    PYTHONIOENCODING=utf-8 python build_offline_bundle.py --pdf      # ハンドアウトPDFも生成

2026-12 から medical-ddx-tools/_offline/ に置き、GitHub Actions（.github/workflows/offline-release.yml）が
毎晩、ツールに変更があれば版を上げて作り直してリリースする。版・日付・症状チェッカーの場所は引数で渡す。
"""

import argparse
import html
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

VERSION = "1.5"            # 既定値。--version で上書きする
RELEASE_DATE = "20261101"  # 配布ZIP名・表示に付ける作成日（v1.4〜の命名）。--release-date で上書きする
BUILD_LABEL = "v" + VERSION + "-" + RELEASE_DATE

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify_offline_bundle  # noqa: E402  端末内保存ページの自動検出（案内文に載せる）
from verify_offline_bundle import auto_storage_sentence  # noqa: E402
# このスクリプトは medical-ddx-tools/_offline/ にある。ツール本体はその親フォルダ。
SRC_TOOLS = os.path.dirname(HERE)
# 症状チェッカーは別リポジトリ。既定は兄弟フォルダ（PC の Claude_task_new/ 配置）。--checkers で指定できる。
SRC_CHECKERS = os.path.join(os.path.dirname(SRC_TOOLS), "symptom-checker")
# 院内専用ページ（公開サイトに出さない）。--inhouse で指定したフォルダ直下の .html だけを収録する。
# 公開リポジトリには置かないため、既定では収録しない。
SRC_INHOUSE = ""

# 出力先は OneDrive の外に置く。OneDrive 配下だと (1) 同期がフォルダを掴んで再ビルド時の削除が
# PermissionError で落ちる (2) 115MB の生成物が毎回アップロードされ、もう1台のPCにも降ってくる。
DEFAULT_OUT_BASE = os.path.join(os.path.expanduser("~"), "ichisouzo-offline-build")
DST = os.path.join(DEFAULT_OUT_BASE, "ichisouzo-offline-" + BUILD_LABEL)

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

# ---------------------------------------------------------------- 正規表現

RE_SW_INLINE = re.compile(r"<script>if\('serviceWorker'in navigator\).*?</script>\s*", re.S)
# 'serviceWorker'in（空白なし）や二重引用符の書き方も拾う（2026-12-15。新ツールの書き方の揺れで残らないように）
RE_SW_BLOCK = re.compile(r"if\s*\(\s*(['\"])serviceWorker\1\s*in\s+navigator\s*\)\s*\{")
RE_MANIFEST = re.compile(r'<link[^>]+rel="manifest"[^>]*>\s*', re.I)
RE_APPLE_ICON = re.compile(r'<link[^>]+rel="apple-touch-icon"[^>]*>\s*', re.I)
RE_GFONT = re.compile(r'<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*', re.I)
RE_DIR_LINK = re.compile(r'(href|src)="((?!https?:|//|/|#|mailto:|tel:|javascript:)[^":?#]*?/)"')
RE_EXT_ANCHOR = re.compile(r'<a\b[^>]*\bhref="https?://[^"]*"[^>]*>(.*?)</a>', re.S)
RE_EXT_IMG = re.compile(r'<img\b[^>]*\bsrc="https?://[^"]*"[^>]*>', re.I)
# 外部(はてなフォトライフ)画像 -> 同フォルダのローカル画像（alt 照合で確認済みの対応）
LOCAL_IMG_MAP = {
    "20260920094647.png": "infographic.png",
    "20260920094657.png": "practice.png",
}
RE_ROOT_ABS = re.compile(r'(href|src)="/(?!/)')
RE_GFONT_IMPORT = re.compile(r"@import\s+url\(\s*['\"]?https://fonts\.googleapis\.com/[^)]*\)\s*;?", re.I)
RE_REPLACE_DIR = re.compile(r"(location\.replace\('(?!https?:)[^']*/)'(?=\))")
RE_REFRESH_DIR = re.compile(r'(<meta[^>]+http-equiv="refresh"[^>]+content="\d+;\s*url=(?!https?:)[^"]*/)"', re.I)
RE_IFRAME = re.compile(r'<iframe\b[^>]*>.*?</iframe>', re.S | re.I)
RE_TITLE = re.compile(r'<title>(.*?)</title>', re.S | re.I)
# バンドルに含めないフォルダ。ここへのリンクは無効化する。
# slides は容量が GB 級、downloads は原データ配布ZIP（約8.5MB）のため常に除外。軽量版では infographics も加わる。
EXCLUDED_DIRS = ["slides", "downloads"]
RE_MISSING_ANCHOR = None  # main() で EXCLUDED_DIRS から組み立てる


def compile_missing_anchor_re():
    global RE_MISSING_ANCHOR
    alts = "|".join(re.escape(d) for d in EXCLUDED_DIRS)
    RE_MISSING_ANCHOR = re.compile(
        r'<a\b[^>]*\bhref="(?:\.\./)*(?:' + alts + r')/[^"]*"[^>]*>(.*?)</a>', re.S)
# medical-ddx-tools 直下から tools/ に移したファイルの、兄弟フォルダ向け相対リンク
RE_ROOT_SIBLING = re.compile(r'(href|src)="((?:handouts|infographics)/)')
RE_HEADING = re.compile(r'<h[12][^>]*>(.*?)</h[12]>', re.S | re.I)
RE_TAGS = re.compile(r'<[^>]+>')
# インフォグラフィックの原寸PNG（合計98MB）へのリンク。ページ本体はHTML/CSSで描画されており
# PNG は「画像で開く」リンク先としてしか使われていないため、既定では同梱しない。
# 個別ページの href="infographic.png" と、ギャラリー一覧の href="<slug>/infographic.png" の両方を消す
RE_FULL_PNG_ANCHOR = re.compile(r'<a\b[^>]*\bhref="[^"]*infographic\.png"[^>]*>.*?</a>', re.S | re.I)

INCLUDE_FULL_PNG = False
VALIDATION_SRC = ""
# 軽量版は元フォルダにある PDF（handouts/*/handout.pdf など）を同梱しない（「HTMLのみ」の説明に合わせる）
SKIP_SOURCE_PDF = False
RE_PDF_ANCHOR = re.compile(r'<a\b[^>]*\bhref="[^"#?]*\.pdf"[^>]*>(.*?)</a>', re.S | re.I)


def _disable_pdf_anchor(m):
    return ('<span class="offline-ext" title="このオフライン版には含まれていません">'
            + m.group(1) + "</span>")


RE_RESIDUAL = re.compile(
    r'<(?:script|link|img|iframe|source)\b[^>]*\b(?:src|href)="(https?://[^"]*)"', re.I)

FONT_FALLBACK = {
    "BIZ UDPGothic": ["BIZ UDPゴシック", "Meiryo", "MS PGothic"],
    "BIZ UDGothic": ["BIZ UDゴシック", "Meiryo", "MS PGothic"],
    "Noto Sans JP": ["Yu Gothic", "Meiryo", "MS PGothic"],
}

OFFLINE_CSS = (
    '<style>/* offline-bundle */'
    '.offline-ext{color:#777;text-decoration:none;border-bottom:1px dotted #bbb;cursor:default}'
    '.offline-ext-box{background:#f0f0f0;border:1px dashed #bbb;color:#777;'
    'padding:16px;text-align:center;border-radius:6px;font-size:14px;margin:12px 0}'
    '</style>'
)

# JavaScript が実行時に組み立てる外部リンク（例: ivig_calculator の PMDA 添付文書リンク）は
# HTML の静的置換では捕まえられないため、クリック時に捕捉して止める。IE11 でも動く書き方にする。
OFFLINE_GUARD = (
    '<script>/* offline-bundle: 外部サイトへの遷移を止める */'
    '(function(){function h(e){var t=e.target||e.srcElement;'
    'while(t&&t.nodeName!=="A"){t=t.parentNode;}'
    'if(!t||!t.getAttribute){return;}'
    'var u=t.getAttribute("href")||"";'
    'if(u.indexOf("http://")===0||u.indexOf("https://")===0){'
    'if(e.preventDefault){e.preventDefault();}else{e.returnValue=false;}'
    'alert("オフライン版のため、外部サイトは開けません。");return false;}}'
    'if(document.addEventListener){document.addEventListener("click",h,true);}'
    'else if(document.attachEvent){document.attachEvent("onclick",h);}})();'
    '</script>'
)

stats = {
    "img_disabled": 0,
    "files": 0, "sw_removed": 0, "gfont_removed": 0, "dirlink_fixed": 0,
    "local_relinked": 0, "ext_disabled": 0, "iframe_disabled": 0,
    "slides_disabled": 0, "sibling_fixed": 0, "title_added": 0,
    "png_link_removed": 0, "png_skipped": 0,
}


# ---------------------------------------------------------------- 変換本体

def strip_sw_register(text):
    """`if ('serviceWorker' in navigator) { ... }` を波括弧対応で丸ごと除去する。"""
    out = text
    while True:
        m = RE_SW_BLOCK.search(out)
        if not m:
            return out
        open_idx = out.rindex("{", m.start(), m.end())
        depth, j = 0, open_idx
        while j < len(out):
            if out[j] == "{":
                depth += 1
            elif out[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if depth != 0:                      # 閉じ括弧が見つからない = 想定外の形。触らない
            return out
        stats["sw_removed"] += 1
        out = out[:m.start()] + out[j + 1:]


def add_font_fallbacks(text):
    for name, fallbacks in FONT_FALLBACK.items():
        for quote in ("'", '"'):
            target = quote + name + quote
            if target not in text:
                continue
            repl = target + "," + ",".join(quote + f + quote for f in fallbacks)
            text = text.replace(target, repl)
    return text


def build_local_map(prefix):
    """自サイトの絶対URL -> バンドル内相対パス。prefix はバンドル直下への相対パス。"""
    # フォルダ内の個別ファイル（assessment.html・infographic.png など）は、フォルダ規則より先に当てる。
    # 先にフォルダ規則が当たると「…/index.html」+「assessment.html」と連結して壊れる（v1.5 で修正）。
    rules = [
        (re.compile(r'https://tools\.ichisouzo-lab\.com/handouts/([a-z0-9-]+)/([A-Za-z0-9_.-]+\.[a-z]+)'),
         lambda m: prefix + "handouts/" + m.group(1) + "/" + m.group(2)),
        (re.compile(r'https://tools\.ichisouzo-lab\.com/handouts/([a-z0-9-]+)/?(?=["\s#?])'),
         lambda m: prefix + "handouts/" + m.group(1) + "/index.html"),
    ]
    # 同梱しないフォルダへは張り替えない（張り替えるとリンク切れになる）。
    # 張り替えなければ外部リンクとして無効化される。
    if "infographics" not in EXCLUDED_DIRS:
        rules += [
            (re.compile(r'https://tools\.ichisouzo-lab\.com/infographics/([a-z0-9-]+)/([A-Za-z0-9_.-]+\.[a-z]+)'),
             lambda m: prefix + "infographics/" + m.group(1) + "/" + m.group(2)),
            (re.compile(r'https://tools\.ichisouzo-lab\.com/infographics/([a-z0-9-]+)/?(?=["\s#?])'),
             lambda m: prefix + "infographics/" + m.group(1) + "/index.html"),
            (re.compile(r'https://tools\.ichisouzo-lab\.com/infographics/?(?=["\s#?])'),
             lambda m: prefix + "infographics/index.html"),
        ]
    return rules + [
        (re.compile(r'https://tools\.ichisouzo-lab\.com/([a-z0-9_]+\.html)'),
         lambda m: prefix + "tools/" + m.group(1)),
        (re.compile(r'https://tools\.ichisouzo-lab\.com/?(?=["\s])'),
         lambda m: prefix + "tools/index.html"),
        (re.compile(r'https://check\.ichisouzo-lab\.com/([a-z0-9-]+\.html)'),
         lambda m: prefix + "checkers/" + m.group(1)),
        (re.compile(r'https://check\.ichisouzo-lab\.com/?(?=["\s])'),
         lambda m: prefix + "checkers/index.html"),
    ]


def relink_local(text, prefix):
    for pattern, repl in build_local_map(prefix):
        text, n = pattern.subn(repl, text)
        stats["local_relinked"] += n
    return text


def disable_externals(text):
    def _anchor(m):
        stats["ext_disabled"] += 1
        return '<span class="offline-ext">' + m.group(1) + "</span>"

    def _iframe(m):
        stats["iframe_disabled"] += 1
        return ('<div class="offline-ext-box">'
                'この埋め込みコンテンツはオフライン版では表示できません</div>')

    def _img(m):
        stats["img_disabled"] += 1
        return ('<div class="offline-ext-box">'
                'この画像はオフライン版では表示できません</div>')

    text = RE_IFRAME.sub(_iframe, text)
    text = RE_EXT_IMG.sub(_img, text)
    text = RE_EXT_ANCHOR.sub(_anchor, text)
    return text


def disable_missing_links(text):
    """同梱しないフォルダ（slides / 軽量版では infographics）へのリンクを無効化する。"""
    def _repl(m):
        stats["slides_disabled"] += 1
        return ('<span class="offline-ext" title="このオフライン版には含まれていません">'
                + m.group(1) + "</span>")
    return RE_MISSING_ANCHOR.sub(_repl, text)


def ensure_title(text, fallback):
    """<title> の無いページに見出しから生成した <title> を補う（目次に載せるため）。"""
    if RE_TITLE.search(text):
        return text
    title = ""
    m = RE_HEADING.search(text)
    if m:
        title = re.sub(r"\s+", " ", html.unescape(RE_TAGS.sub("", m.group(1)))).strip()
    if not title:
        title = fallback
    # <head> の直後に入れる。</head> 直前だと巨大なインラインCSSの後ろになり、
    # 目次生成側が先頭だけを読んで見つけられない。
    m = re.search(r"<head\b[^>]*>", text, re.I)
    if m:
        stats["title_added"] += 1
        tag = "<title>" + html.escape(title[:60]) + "</title>"
        return text[:m.end()] + tag + text[m.end():]
    m = re.search(r"<html\b[^>]*>", text, re.I)
    if m:
        stats["title_added"] += 1
        return text[:m.end()] + "<title>" + html.escape(title[:60]) + "</title>" + text[m.end():]
    return text


def transform_html(text, depth, root_moved=False, fallback_title=""):
    """depth = バンドル直下から見た階層の深さ（tools/foo.html なら 1）。

    root_moved=True は medical-ddx-tools 直下から tools/ に移したファイル。
    元は同階層にあった handouts/・infographics/ への相対リンクが 1 階層ずれるので直す。
    """
    prefix = "../" * depth

    # インライン形式（1行圧縮）とブロック形式の両方を数える。片方だけ数えると
    # 「Service Worker 除去 1 箇所」のような実態とかけ離れた申請資料になる。
    text, n = RE_SW_INLINE.subn("", text)
    stats["sw_removed"] += n
    text = strip_sw_register(text)
    text = RE_MANIFEST.sub("", text)
    text = RE_APPLE_ICON.sub("", text)

    text, n = RE_GFONT.subn("", text)
    stats["gfont_removed"] += n
    # インラインCSSの @import で読む Google Fonts（v1.5〜。閉域網では読込待ちと外部要求になる）
    text, n = RE_GFONT_IMPORT.subn("", text)
    stats["gfont_removed"] += n
    # 移転ページの meta refresh がフォルダURLを指すと、file:// ではフォルダ一覧が開く（v1.5〜）
    text, n = RE_REFRESH_DIR.subn(r'\1index.html"', text)
    stats["dirlink_fixed"] += n
    text, n = RE_REPLACE_DIR.subn(r"\1index.html'", text)
    stats["dirlink_fixed"] += n
    text = add_font_fallbacks(text)

    if not INCLUDE_FULL_PNG:
        text, n = RE_FULL_PNG_ANCHOR.subn("", text)
        stats["png_link_removed"] += n

    text = disable_missing_links(text)
    if root_moved:
        text, n = RE_ROOT_SIBLING.subn(r'\1="../\2', text)
        stats["sibling_fixed"] += n

    text, n = RE_DIR_LINK.subn(r'\1="\2index.html"', text)
    stats["dirlink_fixed"] += n

    if root_moved:
        # サイト直下のツールに書かれた絶対パス（href="/slides/…" など）も公開URLとして扱い、
        # 下の張り替え・無効化に回す（2026-12〜。diplopia-differential のスライドリンク）。
        text = RE_ROOT_ABS.sub(r'\1="https://tools.ichisouzo-lab.com/', text)

    if depth >= 2 and not root_moved:
        # handouts/・infographics/ の各フォルダ（tools サイト内）から見た、サイト直下のツールへのリンク。
        # 直下のツールはバンドルでは tools/ に移るので張り替える（v1.5〜）。
        def _root_tool(m):
            if os.path.isfile(os.path.join(SRC_TOOLS, m.group(2))):
                stats["sibling_fixed"] += 1
                return m.group(1) + '="' + prefix + "tools/" + m.group(2)
            return m.group(0)
        text = re.sub(r'(href|src)="' + re.escape(prefix) + r'([a-z0-9_]+\.html)', _root_tool, text)
        # サイト直下からの絶対パス（href="/infographics/" など）は公開URLとして扱い、下の張り替え・無効化に回す。
        text = RE_ROOT_ABS.sub(r'\1="https://tools.ichisouzo-lab.com/', text)

    text = relink_local(text, prefix)
    text = disable_externals(text)
    text = ensure_title(text, fallback_title)

    if "</head>" in text:
        text = text.replace("</head>", OFFLINE_CSS + OFFLINE_GUARD + "</head>", 1)
    stats["files"] += 1
    return text


# ---------------------------------------------------------------- コピー

# embed.html はブログ貼り付け用の断片（公開URLの画像を読むだけで単独では開かない）。2026-12 から除外。
SKIP_NAMES = {"sw.js", "manifest.json", "CNAME", "__pycache__", ".git", "page.html", "embed.html", "404.html"}


def should_skip(name):
    return name in SKIP_NAMES or name.endswith(".py") or name.startswith("_")


def png_needed(src):
    """index.html が infographic.png を <img> 本体として使うフォルダは PNG を同梱する。"""
    try:
        with open(os.path.join(src, "index.html"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False
    # キャッシュ回避のクエリ（infographic.png?v=…）や自フォルダの絶対URLで書かれた場合も拾う（v1.5〜）。
    slug = re.escape(os.path.basename(os.path.normpath(src)))
    own = (r'src="(?:https://tools\.ichisouzo-lab\.com/infographics/' + slug +
           r'/|\./)?infographic\.png(?:\?[^"]*)?"')
    return bool(re.search(own, text)) or "20260920094647.png" in text


def copy_tree(src, dst, depth_base):
    """src 配下を dst へ再帰コピーし、HTML は変換する。"""
    if not os.path.isdir(src):
        return
    for name in sorted(os.listdir(src)):
        if should_skip(name):
            continue
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s):
            copy_tree(s, d, depth_base + 1)
        elif name.lower().endswith(".html"):
            os.makedirs(dst, exist_ok=True)
            with open(s, encoding="utf-8") as f:
                text = f.read()
            for ext_name, local in LOCAL_IMG_MAP.items():
                text = re.sub(r'https://[^"]*/' + re.escape(ext_name), local, text)
            if SKIP_SOURCE_PDF:
                text = RE_PDF_ANCHOR.sub(_disable_pdf_anchor, text)
            fallback = os.path.basename(src) if name == "index.html" else os.path.splitext(name)[0]
            with open(d, "w", encoding="utf-8") as f:
                f.write(transform_html(text, depth_base, fallback_title=fallback))
        elif SKIP_SOURCE_PDF and name.lower().endswith(".pdf"):
            continue
        elif name == "infographic.png" and not INCLUDE_FULL_PNG and not png_needed(src):
            stats["png_skipped"] += 1
        else:
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(s, d)


def copy_flat_html(src, dst, depth, root_moved=False):
    os.makedirs(dst, exist_ok=True)
    for name in sorted(os.listdir(src)):
        if not name.lower().endswith(".html") or should_skip(name):
            continue
        with open(os.path.join(src, name), encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(dst, name), "w", encoding="utf-8") as f:
            f.write(transform_html(text, depth, root_moved=root_moved,
                                   fallback_title=os.path.splitext(name)[0]))


RE_HANDOUT_FETCH = re.compile(
    r"fetch\('handouts/manifest\.json',\s*\{cache:'no-cache'\}\)\.then\(function \(response\) \{\s*"
    r"if \(!response\.ok\) throw new Error\('manifest'\);\s*return response\.json\(\);\s*\}\)\.then\(")
# 公開側の書き方は版で変わる（v1.5: a.href = 'handouts/' + it.slug + '/'; ／ 2026-12: var href = 'handouts/' + h.slug + '/';）
RE_HANDOUT_HREF = re.compile(r"'handouts/' \+ (\w+)\.slug \+ '/'")
HANDOUT_HREF_NEW = r"'../handouts/' + \1.slug + '/index.html'"


def patch_tools_index():
    """tools/index.html の配布資料一覧を file:// で動かす（v1.4〜）。

    公開版は handouts/manifest.json を fetch するが file:// では失敗するため、
    manifest を Promise.resolve(...) で埋め込む。カードのリンクも tools/ から見た位置に直す。
    公開側の書き方が変わって置換できなければ、黙って壊れた版を出さないよう止める。
    """
    path = os.path.join(DST, "tools", "index.html")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    with open(os.path.join(SRC_TOOLS, "handouts", "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    payload = json.dumps(manifest, ensure_ascii=False).replace("</", "<\\/")
    text, n_fetch = RE_HANDOUT_FETCH.subn(lambda m: "Promise.resolve(" + payload + ").then(", text)
    text, n_href = RE_HANDOUT_HREF.subn(HANDOUT_HREF_NEW, text)
    if n_fetch != 1 or n_href != 1:
        raise RuntimeError("tools/index.html の配布資料一覧を置換できません（fetch %d / href %d）。"
                           "公開側の書き方を確認して RE_HANDOUT_FETCH / RE_HANDOUT_HREF を直してください。" % (n_fetch, n_href))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def copy_extras():
    """MNIアトラスの配布条件と検証記録を同梱する（v1.4〜）。

    licenses/ はアトラスの原データ・ソース・ライセンス。アトラスを更新したら作り直す。
    VALIDATION.md は版ごとに offline-bundle/VALIDATION.md を書き換えてから作る。
    """
    lic = os.path.join(HERE, "licenses")
    if not os.path.isdir(lic):
        raise RuntimeError("_offline/licenses/ がありません（MNIアトラスの配布条件）。")
    shutil.copytree(lic, os.path.join(DST, "licenses"))
    # VALIDATION.md は検査の後に release.py が結果から書き込む（自動化以降）。
    # 手で書いた検証記録を使うときは --validation で渡す。
    if VALIDATION_SRC:
        shutil.copy2(VALIDATION_SRC, os.path.join(DST, "VALIDATION.md"))
    else:
        with open(os.path.join(DST, "VALIDATION.md"), "w", encoding="utf-8") as f:
            f.write("# 検証記録\n\n検査の後に release.py が書き込みます。\n")


# ---------------------------------------------------------------- 目次生成

def page_title(path):
    try:
        with open(path, encoding="utf-8") as f:
            m = RE_TITLE.search(f.read(65536))
    except OSError:
        return None
    if not m:
        return None
    title = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()
    for sep in ("｜", "|", " - "):
        if sep in title:
            title = title.split(sep)[0].strip()
    return title


def handout_keywords():
    """配布資料の説明文も目次から検索できるよう、manifest からシリーズ名・説明・対象者を引く（v1.4〜）。"""
    path = os.path.join(SRC_TOOLS, "handouts", "manifest.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        items = json.load(f).get("items", [])
    return {it["slug"]: " ".join(x for x in (it.get("series", ""), it.get("desc", ""),
                                            it.get("audience", "")) if x)
            for it in items if it.get("slug")}


def collect_entries():
    entries = []
    keywords = handout_keywords()

    def add(section, rel_path):
        full = os.path.join(DST, rel_path)
        title = page_title(full)
        if title:
            entry = {"s": section, "t": title, "u": rel_path.replace("\\", "/")}
            parts = rel_path.replace("\\", "/").split("/")
            if parts[0] == "handouts" and keywords.get(parts[1]):
                entry["keywords"] = keywords[parts[1]]
            entries.append(entry)

    if os.path.isdir(os.path.join(DST, "inhouse")):
        for name in sorted(os.listdir(os.path.join(DST, "inhouse"))):
            if name.endswith(".html") and name != "index.html":
                add("院内専用ツール", os.path.join("inhouse", name))
    for name in sorted(os.listdir(os.path.join(DST, "tools"))):
        if name.endswith(".html") and name != "index.html":
            add("診断ツール", os.path.join("tools", name))
    for name in sorted(os.listdir(os.path.join(DST, "checkers"))):
        if name.endswith(".html") and name != "index.html":
            add("症状チェッカー", os.path.join("checkers", name))
    for section, folder in (("患者ハンドアウト", "handouts"), ("インフォグラフィック", "infographics")):
        base = os.path.join(DST, folder)
        if not os.path.isdir(base):        # 軽量版では infographics が存在しない
            continue
        for name in sorted(os.listdir(base)):
            sub = os.path.join(base, name)
            if os.path.isdir(sub) and os.path.isfile(os.path.join(sub, "index.html")):
                add(section, os.path.join(folder, name, "index.html"))
    return entries


VARIANT_NOTE_LITE = (
    '<p class="sub" style="color:#9a5b00">'
    'この軽量版にはインフォグラフィックは含まれていません（診断ツール・症状チェッカー・'
    '患者ハンドアウトのみ）。インフォグラフィックが要る場合は通常版をご利用ください。</p>'
)

TOP_TEMPLATE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>医知創造ラボ 院内オフライン版__VARIANT__ __VER__</title>
<style>
* { box-sizing: border-box; }
body { font-family: "BIZ UDPGothic","BIZ UDPゴシック","Meiryo","Yu Gothic",sans-serif;
       margin: 0; padding: 24px; background: #f5f3f6; color: #222; line-height: 1.7; }
.wrap { max-width: 1000px; margin: 0 auto; }
h1 { font-size: 24px; color: #6B1D5E; margin: 0 0 4px; }
.sub { font-size: 13px; color: #666; margin: 0 0 20px; }
.notice { background: #fffdf5; border-left: 4px solid #d4a017; padding: 12px 16px;
          font-size: 13px; margin-bottom: 20px; }
#q { width: 100%; padding: 14px 16px; font-size: 17px; font-family: inherit;
     border: 2px solid #6B1D5E; border-radius: 8px; }
.count { font-size: 13px; color: #666; margin: 10px 2px; }
.sec { background: #fff; border: 1px solid #ddd; border-radius: 8px;
       padding: 14px 18px; margin-bottom: 14px; }
.sec h2 { font-size: 15px; color: #6B1D5E; margin: 0 0 10px;
          border-bottom: 1px solid #eee; padding-bottom: 6px; }
ul { list-style: none; margin: 0; padding: 0; }
li { padding: 3px 0; }
li a { color: #23527c; text-decoration: none; font-size: 14px; }
li a:hover { text-decoration: underline; }
.empty { color: #999; font-size: 14px; padding: 20px; text-align: center; }
.foot { font-size: 12px; color: #777; margin-top: 24px; border-top: 1px solid #ddd; padding-top: 14px; }
</style>
</head>
<body>
<div class="wrap">
<h1>医知創造ラボ 院内オフライン版__VARIANT__</h1>
<p class="sub">__VER__ ／ 収録 __TOTAL__ 件 ／ 監修: 今村久司</p>
__VARIANT_NOTE__

<div class="notice">
<b>ネット接続なしで利用するための公開資料セットです。</b>
入力した内容が外部へ送信されることはありません。<br>
例外として、次のページは入力内容や表示設定をこのブラウザー内だけに保存します：「神経学的診察所見 記載補助」（マイ診察セット・定型フレーズ）、「紹介状・返書の入力補助」（登録した単語・定型文。本文と患者名は保存しない）、「成人の複視 初診時の鑑別支援」（入力中の所見。リセットで消去）、「周術期抗血栓薬コンサルト返書ツール」（入力中の内容。タブを閉じると消去）、「必要エネルギー・タンパク質・水分量計算ツール」（登録した自施設の食種。患者の入力は保存しない）、ツール一覧・NeuroFind（表示の切り替え・お気に入り）、スコア・計算ページの表示方法（基準を読みながら／点数だけ。入力した値や点数は保存しない）、各ツールのコピー文の詳細版／簡潔版の選択。__AUTO_STORAGE__<br>
掲載内容は診療の補助を目的とした参考情報であり、診断そのものではありません。
最終的な判断は必ず診療にあたる医師が行ってください。
</div>

<p><a href="tools/index.html">診療テーマ・用途から探す（最新のツール・配布資料一覧）</a></p><label for="section">種類で絞る </label><select id="section"><option value="">すべて</option>__SECTION_OPTIONS__</select><br><br><input type="text" id="q" placeholder="キーワードで探す（例: 低ナトリウム、頭痛、高血圧）" autocomplete="off">
<div class="count" id="count"></div>
<div id="list"></div>

<p><a href="VALIDATION.md">検証結果と利用上の制限</a> ／ <a href="licenses/vascular-territory-atlas/atlas-source.zip">MNIアトラスの原データ・ソース・配布条件</a></p><div class="foot">
医知創造ラボ 院内オフライン版__VARIANT__ __VER__（作成日 __DATE__）<br>
不具合・内容の修正依頼は作成者まで。更新版は共有フォルダに別バージョンとして追加されます。
</div>
</div>

<script>
var DATA = __DATA__;
var SECTIONS = __SECTIONS__;

function render(kw) {
  var listEl = document.getElementById('list');
  var countEl = document.getElementById('count');
  var i, j, item, hit = [];
  kw = kw.replace(/^\\s+|\\s+$/g, '');
  for (i = 0; i < DATA.length; i++) {
    item = DATA[i];
    if ((!document.getElementById('section').value || item.s === document.getElementById('section').value) && kw.toLowerCase().split(/\\s+/).every(function(w){return (item.t+' '+item.s+' '+(item.keywords||'')).toLowerCase().indexOf(w)!==-1;})) { hit.push(item); }
  }
  countEl.innerHTML = kw ? (hit.length + ' 件が該当') : ('全 ' + DATA.length + ' 件');
  if (!hit.length) {
    listEl.innerHTML = '<div class="empty">該当するものがありませんでした</div>';
    return;
  }
  var out = [];
  for (j = 0; j < SECTIONS.length; j++) {
    var sec = SECTIONS[j], rows = [];
    for (i = 0; i < hit.length; i++) {
      if (hit[i].s === sec) {
        rows.push('<li><a href="' + hit[i].u + '">' + hit[i].t + '</a></li>');
      }
    }
    if (rows.length) {
      out.push('<div class="sec"><h2>' + sec + '（' + rows.length + '）</h2><ul>' +
               rows.join('') + '</ul></div>');
    }
  }
  listEl.innerHTML = out.join('');
}

var box = document.getElementById('q');
document.getElementById('section').onchange=function(){render(box.value);};
box.oninput = function () { render(box.value); };
box.onsearch = function () { render(box.value); };
render('');
</script>
</body>
</html>
"""


_AUTO_TITLES = None


def auto_storage_titles():
    """出力済みバンドル（DST）から、許可リストに無い端末内保存ページの題名を拾う（1回だけ走査）。"""
    global _AUTO_TITLES
    if _AUTO_TITLES is None:
        _AUTO_TITLES = verify_offline_bundle.unlisted_storage_titles(DST)
        if _AUTO_TITLES:
            print("  端末内保存の自動検出（案内に追記）: %s" % "、".join(_AUTO_TITLES))
    return _AUTO_TITLES


def write_top_index(entries, date_str, variant_label=""):
    order = ["院内専用ツール", "診断ツール", "症状チェッカー", "患者ハンドアウト", "インフォグラフィック"]
    present = {e["s"] for e in entries}
    sections = [s for s in order if s in present]
    page = (TOP_TEMPLATE
            .replace("__DATA__", json.dumps(entries, ensure_ascii=False))
            .replace("__SECTIONS__", json.dumps(sections, ensure_ascii=False))
            .replace("__SECTION_OPTIONS__", "".join("<option>%s</option>" % s for s in sections))
            .replace("__TOTAL__", str(len(entries)))
            .replace("__VARIANT__", variant_label)
            .replace("__VARIANT_NOTE__", VARIANT_NOTE_LITE if variant_label else "")
            .replace("__VER__", BUILD_LABEL)
            .replace("__DATE__", date_str)
            .replace("__AUTO_STORAGE__", auto_storage_sentence(auto_storage_titles())))
    with open(os.path.join(DST, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)


# ---------------------------------------------------------------- 検証・PDF

def audit_residual_externals():
    """出力物に残った外部リソース参照を洗い出す（申請資料の根拠になる）。"""
    found = []
    for base, dirs, files in os.walk(DST):
        for name in files:
            if not name.lower().endswith(".html"):
                continue
            path = os.path.join(base, name)
            with open(path, encoding="utf-8") as f:
                for url in RE_RESIDUAL.findall(f.read()):
                    found.append((os.path.relpath(path, DST), url))
    return found


def find_chrome():
    env = os.environ.get("CHROME_PATH", "")
    if env and os.path.isfile(env):
        return env
    for path in CHROME_CANDIDATES:
        if os.path.isfile(path):
            return path
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def build_handout_pdfs():
    chrome = find_chrome()
    if not chrome:
        print("  Chrome/Edge が見つかりません。PDF生成をスキップします。")
        return 0
    src_dir = os.path.join(DST, "handouts")
    out_dir = os.path.join(DST, "handouts-pdf")
    os.makedirs(out_dir, exist_ok=True)
    made = 0
    for name in sorted(os.listdir(src_dir)):
        page = os.path.join(src_dir, name, "index.html")
        if not os.path.isfile(page):
            continue
        pdf = os.path.join(out_dir, name + ".pdf")
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
               "--no-pdf-header-footer", "--print-to-pdf=" + pdf,
               pathlib.Path(page).resolve().as_uri()]
        try:
            subprocess.run(cmd, check=True, timeout=120,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            print("  PDF生成に失敗: " + name)
            continue
        if os.path.isfile(pdf):
            made += 1
    return made


# ---------------------------------------------------------------- main

def robust_rmtree(path, attempts=6):
    """OneDrive の同期がフォルダを掴んでいると rmtree が PermissionError で落ちるため再試行する。"""
    import stat
    import time

    def on_error(func, target, _exc):
        try:
            os.chmod(target, stat.S_IWRITE)
            func(target)
        except OSError:
            pass

    for i in range(attempts):
        try:
            shutil.rmtree(path, onexc=on_error)
        except (OSError, PermissionError):
            pass
        if not os.path.isdir(path):
            return
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(
        "出力先を削除できませんでした: %s\n"
        "OneDrive の同期が終わるのを待つか、エクスプローラでフォルダを閉じてから再実行してください。" % path)



README_TEMPLATE = u"""医知創造ラボ 院内オフライン版__VARIANT__ __VER__（__DATE__）
==================================================

■ 使い方
  1. このZIPを任意のフォルダに展開します。
  2. できたフォルダの中の index.html をダブルクリックします。
  3. 一覧から使いたいツール・ハンドアウトを開きます。
     （一覧の検索窓に「電解質」「めまい」などと打つと絞り込めます）

■ 収録内容（合計 __TOTAL__ 件）
__CONTENTS__

■ 動作条件
  - インターネット接続は不要です。
  - Chromiumで検証。Edge / Chromeの最新系を推奨します。Firefoxは未検証です。
    Internet Explorer 11 では表示が崩れます。
  - サーバは不要です。ファイルをダブルクリックするだけで開きます。

■ 外部通信について
  外部フォント・埋め込みを除去し、検索データを同梱しています。
  入力した内容が外部へ送信されることはありません。
  ページ内の外部リンクは無効化してあります。
  例外として、次のページは入力内容や表示設定をこのブラウザー内
  だけに保存します。「神経学的診察所見 記載補助」（マイ診察セット・
  定型フレーズ）、「紹介状・返書の入力補助」（登録した単語・定型文。
  本文と患者名は保存しない）、「成人の複視 初診時の鑑別支援」（入力中の所見。
  リセットで消去）、「周術期抗血栓薬コンサルト返書ツール」（入力中の内容。
  タブを閉じると消去）、「必要エネルギー・タンパク質・水分量計算ツール」
  （登録した自施設の食種。患者の入力は保存しない）、
  ツール一覧・NeuroFind（表示の切り替え・お気に入り）、
  スコア・計算ページの表示方法（基準を読みながら／点数だけ。
  入力した値や点数は保存しない）、
  各ツールのコピー文の詳細版／簡潔版の選択。__AUTO_STORAGE__
  静的検査に加え、ネットワークを遮断したブラウザで確認しています。
  電子カルテ端末での動作・印刷・持込み可否は未確認です。
  検証環境・残る制約は VALIDATION.md を参照してください。

■ 検証結果・ライセンス
  VALIDATION.mdをお読みください。MNIの原データ・ソース・条件は
  licenses/vascular-territory-atlas/atlas-source.zipに同梱しています。

■ 免責
  掲載内容は診療の補助を目的とした参考情報であり、診断そのもの
  ではありません。最終的な判断は必ず診療にあたる医師が行って
  ください。本資料の利用によって生じた不利益について、作成者は
  責任を負いません。

■ 出典・更新版
  https://tools.ichisouzo-lab.com/
  https://github.com/hinyan1016/medical-ddx-tools
"""

SECTION_DESC = [
    (u"院内専用ツール", u"inhouse/", u"院内専用（公開サイトには無いページ）"),
    (u"診断ツール", u"tools/", u"鑑別診断ツール・スコア計算"),
    (u"症状チェッカー", u"checkers/", u"症状からの絞り込み"),
    (u"患者ハンドアウト", u"handouts/", u"患者配布用A4資料（HTML）"),
    (u"インフォグラフィック", u"infographics/", u"1枚図解"),
]


def write_readme(entries, date_str, variant_label, with_pdf):
    """README.txt をバンドル内に生成する。

    v1.0 では手書きの README を zip 化のときだけ手で入れており、
    ビルド成果物には残っていなかった（＝作り直すと消える手順だった）。
    収録件数までここで数えて焼き込む。
    """
    counts = {}
    for e in entries:
        counts[e["s"]] = counts.get(e["s"], 0) + 1
    lines = []
    for name, folder, desc in SECTION_DESC:
        n = counts.get(name, 0)
        if not n:
            continue
        lines.append(u"  %-16s %s（%d 件）" % (folder, desc, n))
    if with_pdf:
        lines.append(u"  %-16s %s" % (u"handouts-pdf/", u"患者ハンドアウトの印刷用PDF"))
    text = (README_TEMPLATE
            .replace(u"__VARIANT__", variant_label)
            .replace(u"__VER__", BUILD_LABEL)
            .replace(u"__DATE__", date_str)
            .replace(u"__TOTAL__", str(len(entries)))
            .replace(u"__CONTENTS__", u"\n".join(lines)))
    auto = html.unescape(auto_storage_sentence(auto_storage_titles()))
    text = text.replace(u"__AUTO_STORAGE__", (u"\n  " + auto) if auto else u"")
    with io.open(os.path.join(DST, "README.txt"), "w",
                 encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    return len(entries)


def write_zip():
    """配布用 zip を _release/ に作る。展開すると1フォルダになる形。"""
    release_dir = os.path.join(os.path.dirname(DST), "_release")
    os.makedirs(release_dir, exist_ok=True)
    base = os.path.join(release_dir, os.path.basename(DST))
    path = shutil.make_archive(base, "zip",
                               root_dir=os.path.dirname(DST),
                               base_dir=os.path.basename(DST))
    return path, os.path.getsize(path)


def main():
    global DST, INCLUDE_FULL_PNG, SKIP_SOURCE_PDF, VERSION, RELEASE_DATE, BUILD_LABEL
    global SRC_CHECKERS, SRC_INHOUSE, VALIDATION_SRC
    parser = argparse.ArgumentParser(description="院内オフライン版バンドルをビルドする")
    parser.add_argument("--pdf", action="store_true", help="ハンドアウトのPDF版も生成する")
    parser.add_argument("--date", default="", help="トップページに刻む作成日（既定=今日）")
    parser.add_argument("--out", default="", help="出力先の親フォルダ（既定=%s）" % DEFAULT_OUT_BASE)
    parser.add_argument("--with-png", action="store_true",
                        help="インフォグラフィックの原寸PNG（約98MB）も同梱する")
    parser.add_argument("--zip", action="store_true",
                        help="配布用 zip を _release/ に作る")
    parser.add_argument("--lite", action="store_true",
                        help="インフォグラフィックを含まない軽量版を作る")
    parser.add_argument("--version", default="", help="版（例 1.6）。既定=%s" % VERSION)
    parser.add_argument("--release-date", default="", help="ZIP名に付ける作成日 YYYYMMDD。既定=%s" % RELEASE_DATE)
    parser.add_argument("--checkers", default="", help="symptom-checker の場所（既定=兄弟フォルダ）")
    parser.add_argument("--inhouse", default="", help="院内専用ページのフォルダ（直下の .html だけ収録）")
    parser.add_argument("--validation", default="", help="同梱する VALIDATION.md（既定=後で release.py が書く）")
    args = parser.parse_args()

    if args.version:
        VERSION = args.version
    if args.release_date:
        RELEASE_DATE = args.release_date
    BUILD_LABEL = "v" + VERSION + "-" + RELEASE_DATE
    if args.checkers:
        SRC_CHECKERS = os.path.abspath(args.checkers)
    if not os.path.isfile(os.path.join(SRC_CHECKERS, "index.html")):
        raise RuntimeError("症状チェッカーが見つかりません: %s（--checkers で指定）" % SRC_CHECKERS)
    if args.inhouse:
        SRC_INHOUSE = os.path.abspath(args.inhouse)
    VALIDATION_SRC = os.path.abspath(args.validation) if args.validation else ""
    INCLUDE_FULL_PNG = args.with_png
    SKIP_SOURCE_PDF = args.lite
    variant_label = "（軽量版）" if args.lite else ""
    variant_slug = "lite-" if args.lite else ""
    if args.lite:
        EXCLUDED_DIRS.append("infographics")
    compile_missing_anchor_re()
    DST = os.path.join(os.path.dirname(DST),
                       "ichisouzo-offline-" + variant_slug + BUILD_LABEL)
    if args.out:
        DST = os.path.join(os.path.abspath(args.out), "ichisouzo-offline-" + variant_slug + BUILD_LABEL)
    os.makedirs(os.path.dirname(DST), exist_ok=True)

    date_str = args.date
    if not date_str:
        import datetime
        date_str = datetime.date.today().isoformat()

    if os.path.isdir(DST):
        robust_rmtree(DST)
    os.makedirs(DST)

    print("[1/5] 診断ツールを変換中…")
    copy_flat_html(SRC_TOOLS, os.path.join(DST, "tools"), depth=1, root_moved=True)
    copy_tree(os.path.join(SRC_TOOLS, "assets"), os.path.join(DST, "tools", "assets"), 2)

    print("[2/5] 症状チェッカーを変換中…")
    copy_flat_html(SRC_CHECKERS, os.path.join(DST, "checkers"), depth=1)

    if SRC_INHOUSE and os.path.isdir(SRC_INHOUSE):
        print("[2b]  院内専用ページを変換中…")
        copy_flat_html(SRC_INHOUSE, os.path.join(DST, "inhouse"), depth=1)

    print("[3/5] 患者ハンドアウトを変換中…")
    copy_tree(os.path.join(SRC_TOOLS, "handouts"), os.path.join(DST, "handouts"), 1)

    if "infographics" in EXCLUDED_DIRS:
        print("[4/5] インフォグラフィック … 軽量版のため除外")
    else:
        print("[4/5] インフォグラフィックを変換中…")
        copy_tree(os.path.join(SRC_TOOLS, "infographics"), os.path.join(DST, "infographics"), 1)

    patch_tools_index()
    copy_extras()

    print("[5/5] トップページを生成中…")
    entries = collect_entries()
    write_top_index(entries, date_str, variant_label)

    if args.pdf:
        print("[追加] ハンドアウトPDFを生成中…（数分かかります）")
        made = build_handout_pdfs()
        print("  PDF生成: %d 件" % made)

    write_readme(entries, date_str, variant_label, args.pdf)

    print("\n--- 変換結果 ---")
    print("  HTML 変換               : %d ファイル" % stats["files"])
    print("  Service Worker 除去      : %d 箇所" % stats["sw_removed"])
    print("  Google Fonts 除去        : %d 箇所" % stats["gfont_removed"])
    print("  ディレクトリリンク修正   : %d 箇所" % stats["dirlink_fixed"])
    print("  自サイトリンクを内部化   : %d 箇所" % stats["local_relinked"])
    print("  外部リンク無効化         : %d 箇所" % stats["ext_disabled"])
    print("  埋め込み無効化           : %d 箇所" % stats["iframe_disabled"])
    print("  スライドリンク無効化     : %d 箇所" % stats["slides_disabled"])
    print("  兄弟フォルダの相対パス   : %d 箇所" % stats["sibling_fixed"])
    print("  <title> 補完             : %d 件" % stats["title_added"])
    print("  原寸PNG 除外             : %d 件（リンク %d 箇所を削除）"
          % (stats["png_skipped"], stats["png_link_removed"]))
    print("  目次の収録件数           : %d 件" % len(entries))

    residual = audit_residual_externals()
    print("\n--- 外部リソース参照の残存チェック ---")
    if residual:
        print("  残存: %d 件（要対応）" % len(residual))
        for path, url in residual[:20]:
            print("    %s  ->  %s" % (path, url))
    else:
        print("  残存 0 件 — 外部リソースを読み込む記述はありません")

    total = sum(os.path.getsize(os.path.join(b, n))
                for b, _, fs in os.walk(DST) for n in fs)
    print("\n出力先: %s" % DST)
    print("合計サイズ: %.1f MB" % (total / 1024 / 1024))
    if args.zip:
        zpath, zsize = write_zip()
        print("配布zip  : %s (%.1f MB)" % (zpath, zsize / 1024 / 1024))
    return 1 if residual else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""オフライン版の自動リリース（GitHub Actions の offline-release.yml から呼ぶ）。

  plan      … 最新の offline-v* リリースのソースから、ツール・症状チェッカーに変更があるか調べ、
               次の版番号と作成日を GITHUB_OUTPUT に書く。変更が無ければ build=false。
  finalize  … ビルド・検査が済んだ通常版と軽量版に VALIDATION.md を書き込み、ZIP とリリースノートを作る。

トップページ（hinyan1016/portal の scripts/refresh_home.py）は、最新の offline-v* リリースの
ichisouzo-offline-v*.zip と ichisouzo-offline-lite-*.zip、本文の件数表記
「N件（ツールa・症状チェッカーb・ハンドアウトc・図解d）」「軽量版 M件」を読んで案内を更新する。
この書き方を変えるときは portal 側も合わせて直すこと。
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.request import Request, urlopen

TOOLS_REPO = "hinyan1016/medical-ddx-tools"
JST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS_ROOT = os.path.dirname(HERE)
RE_TITLE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
sys.path.insert(0, HERE)
from verify_offline_bundle import auto_storage_sentence, unlisted_storage_titles  # noqa: E402

# ツール側でオフライン版に入るもの（build_offline_bundle.py の収録範囲と合わせる）
TOOL_PATH = re.compile(r"^(?:[^/]+\.html|handouts/.+|infographics/.+|assets/.+)$")
CHECKER_PATH = re.compile(r"^[^/]+\.html$")


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ichisouzo-offline-release"}
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request("https://api.github.com/" + path, headers=headers), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def git(repo_dir, *args):
    return subprocess.run(["git", "-C", repo_dir] + list(args), check=True,
                          capture_output=True, text=True).stdout.strip()


def version_key(tag):
    return tuple(int(x) for x in tag[len("offline-v"):].split("."))


def latest_release():
    # API の並びは版の順ではない（2026-12-11 に v1.9 が v1.10 より先に返り、次版が v1.10 と重複した）。
    # 版番号を数として比べ、いちばん大きいものを前回とする。
    rels = [rel for rel in api("repos/%s/releases?per_page=30" % TOOLS_REPO)
            if not rel.get("draft") and not rel.get("prerelease")
            and re.fullmatch(r"offline-v\d+(?:\.\d+)*", rel.get("tag_name", ""))]
    return max(rels, key=lambda rel: version_key(rel["tag_name"])) if rels else None


def source_sha(body, name):
    m = re.search(re.escape(name) + r":\s*([0-9a-f]{7,40})", body or "")
    return m.group(1) if m else ""


def changed_files(repo_dir, base):
    """base..HEAD で変わったファイル。チェックアウトに全履歴（blob:none で可）が要る。"""
    if not base:
        return None
    try:
        out = git(repo_dir, "diff", "--no-renames", "--name-status", base, "HEAD")
    except subprocess.CalledProcessError:
        return None
    status = {"A": "added", "M": "modified", "D": "removed"}
    rows = []
    for line in out.splitlines():
        code, _, name = line.partition("\t")
        rows.append((name, status.get(code[:1], "modified")))
    return rows


def next_version(tag):
    nums = [int(x) for x in tag[len("offline-v"):].split(".")]
    if len(nums) == 1:
        nums.append(0)
    nums[-1] += 1
    return ".".join(str(n) for n in nums)


def write_outputs(**kw):
    out = os.environ.get("GITHUB_OUTPUT", "")
    lines = ["%s=%s" % (k, v) for k, v in kw.items()]
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def cmd_plan(args):
    rel = latest_release()
    prev_tag = rel["tag_name"] if rel else "offline-v1.0"
    body = rel.get("body", "") if rel else ""
    tools_base, checker_base = source_sha(body, "medical-ddx-tools"), source_sha(body, "symptom-checker")

    tools_files = changed_files(TOOLS_ROOT, tools_base)
    checker_files = changed_files(args.checkers, checker_base)
    tools_rel = [f for f in (tools_files or []) if TOOL_PATH.match(f[0])]
    checker_rel = [f for f in (checker_files or []) if CHECKER_PATH.match(f[0])]
    unknown = tools_files is None or checker_files is None
    changed = bool(tools_rel or checker_rel or unknown)

    print("前回: %s（tools %s / checker %s）" % (prev_tag, tools_base or "?", checker_base or "?"))
    print("変更: ツール側 %d 件・症状チェッカー %d 件%s" % (len(tools_rel), len(checker_rel),
                                                   "（前回のソースが読めないため変更ありとみなす）" if unknown else ""))
    build = changed or args.force
    version = next_version(prev_tag)
    today = dt.datetime.now(JST).date()
    with open(args.changes, "w", encoding="utf-8") as f:
        json.dump({"prev_tag": prev_tag, "tools": tools_rel, "checkers": checker_rel,
                   "tools_base": tools_base, "checker_base": checker_base}, f, ensure_ascii=False, indent=1)
    write_outputs(build=str(build).lower(), version=version, date=today.strftime("%Y%m%d"),
                  date_iso=today.isoformat(), label="v%s-%s" % (version, today.strftime("%Y%m%d")))


# ---------------------------------------------------------------- finalize

def title_of(path, fallback):
    try:
        with open(path, encoding="utf-8") as f:
            m = RE_TITLE.search(f.read(65536))
    except OSError:
        return fallback
    if not m:
        return fallback
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    for sep in ("｜", "|", " - "):
        if sep in title:
            title = title.split(sep)[0].strip()
    return title or fallback


def bundle_entries(bundle):
    with open(os.path.join(bundle, "index.html"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"var DATA = (\[.*?\]);\n", text, re.S)
    return json.loads(m.group(1)) if m else []


def counts(entries):
    c = {}
    for e in entries:
        c[e["s"]] = c.get(e["s"], 0) + 1
    return c


def summarize(changes, checkers_dir):
    """前回からの追加・更新を、ページの題名で箇条書きにする。"""
    groups = {"tool_new": [], "tool_upd": [], "ho_new": [], "ho_upd": [], "ig_new": set(), "ig_upd": set(),
              "ck_new": [], "ck_upd": []}
    seen_ho = set()
    for name, status in changes["tools"]:
        if status == "removed":
            continue
        new = status == "added"
        if "/" not in name:
            if name == "index.html":
                groups["tool_upd"].append("ツール一覧")
                continue
            groups["tool_new" if new else "tool_upd"].append(
                title_of(os.path.join(TOOLS_ROOT, name), name[:-5]))
        elif name.startswith("handouts/"):
            parts = name.split("/")
            if len(parts) == 3 and parts[2] == "index.html" and parts[1] not in seen_ho:
                seen_ho.add(parts[1])
                groups["ho_new" if new else "ho_upd"].append(
                    title_of(os.path.join(TOOLS_ROOT, name), parts[1]))
        elif name.startswith("infographics/"):
            parts = name.split("/")
            if len(parts) >= 3:
                groups["ig_new" if new and parts[2] == "index.html" else "ig_upd"].add(parts[1])
    groups["ig_upd"] -= groups["ig_new"]
    for name, status in changes["checkers"]:
        if status == "removed" or name == "index.html":
            continue
        groups["ck_new" if status == "added" else "ck_upd"].append(
            title_of(os.path.join(checkers_dir, name), name[:-5]))

    def join(items, limit=15):
        items = list(dict.fromkeys(items))
        text = "、".join(items[:limit])
        return text + ("ほか%d件" % (len(items) - limit) if len(items) > limit else "")

    lines = []
    if groups["tool_new"]:
        lines.append("- 新しいツール%d件：%s" % (len(set(groups["tool_new"])), join(groups["tool_new"])))
    if groups["tool_upd"]:
        lines.append("- 更新したツール：%s" % join(groups["tool_upd"]))
    if groups["ck_new"]:
        lines.append("- 新しい症状チェッカー：%s" % join(groups["ck_new"]))
    if groups["ck_upd"]:
        lines.append("- 更新した症状チェッカー：%s" % join(groups["ck_upd"]))
    if groups["ho_new"]:
        lines.append("- 新しい配布資料：%s" % join(groups["ho_new"]))
    if groups["ho_upd"]:
        lines.append("- 更新した配布資料：%s" % join(groups["ho_upd"]))
    if groups["ig_new"] or groups["ig_upd"]:
        lines.append("- 図解：新規%d件・更新%d件" % (len(groups["ig_new"]), len(groups["ig_upd"])))
    return lines or ["- 収録内容の変更はありません（作り直しのみ）。"]


LIMITS = """## 例外・制限

- 公開サイトの内容を自動で変換して作った版です。医学内容を再審査・改変した更新ではありません。掲載の出典・注意事項・免責は公開版のままです。
- 次のページは、入力内容や表示設定をブラウザー内（localStorage・sessionStorage）だけに保存します。外部には送信しません。「神経学的診察所見 記載補助」（マイ診察セット・定型フレーズ。所見の文章は保存しない）、「紹介状・返書の入力補助」（登録した単語・定型文。本文と患者名は保存しない）、「成人の複視 初診時の鑑別支援」（入力中の所見。リセットで消去）、「周術期抗血栓薬コンサルト返書ツール」（入力中の内容。タブを閉じると消去）、「必要エネルギー・タンパク質・水分量計算ツール」（登録した自施設の食種。患者の入力は保存しない）、ツール一覧・NeuroFind（表示の切り替え・お気に入り）、スコア・計算ページの表示方法（基準を読みながら／点数だけ。入力した値や点数は保存しない）、各ツールのカルテ用コピー文の詳細版／簡潔版の選択。__AUTO_STORAGE__
- 「紹介状・返書の入力補助」は、利用者が同じフォルダに置いた「紹介状単語データ.js」を、ブラウザー内に保存した単語が無いときに読み込みます。無くても内蔵の単語で動きます。
- 電子カルテ端末・院内プリンタ、Firefox・Safari・IE11では未検証です。端末の設定によってコピー・印刷・保存が制限される場合があります。
- 外部の文献・ブログ・YouTubeへのリンクは無効化しています。動画・スライド全体・原寸図解PNGの一部は収録していません。
- 印刷用PDFはLinux上のChromiumで作成しています。Windowsで印刷した場合と改ページ位置が異なることがあります。
- MNIのHarvard–OxfordデータはCC BY-SA 4.0、JHUはFSL非商用条件です。条件の全文、出典・変更記録、採用原データとソースを licenses/vascular-territory-atlas/atlas-source.zip に同梱しています。HTMLだけを切り離して再配布しないでください。
- 通信遮断による検証は自動検査の範囲の確認です。全操作・全ブラウザでの完全なオフライン動作を保証するものではありません。
"""


def html_count(bundle):
    return sum(1 for _b, _d, fs in os.walk(bundle) for n in fs if n.lower().endswith(".html"))


def browser_ops(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def cmd_finalize(args):
    with open(args.changes, encoding="utf-8") as f:
        changes = json.load(f)
    full_e, lite_e = bundle_entries(args.full), bundle_entries(args.lite)
    fc, lc = counts(full_e), counts(lite_e)
    tools, checkers, handouts, figures = (fc.get("診断ツール", 0), fc.get("症状チェッカー", 0),
                                          fc.get("患者ハンドアウト", 0), fc.get("インフォグラフィック", 0))
    pdf_dir = os.path.join(args.full, "handouts-pdf")
    pdfs = len([n for n in os.listdir(pdf_dir) if n.endswith(".pdf")]) if os.path.isdir(pdf_dir) else 0
    if pdfs < handouts:
        raise SystemExit("印刷用PDFが足りません（%d / %d）。" % (pdfs, handouts))

    day = dt.date.fromisoformat(args.date_iso)
    jp_day = "%d月%d日" % (day.month, day.day)
    tools_sha, checker_sha = git(TOOLS_ROOT, "rev-parse", "--short=7", "HEAD"), git(args.checkers, "rev-parse", "--short=7", "HEAD")
    tools_day, checker_day = git(TOOLS_ROOT, "log", "-1", "--format=%cs"), git(args.checkers, "log", "-1", "--format=%cs")
    full_b, lite_b = browser_ops(args.full_browser), browser_ops(args.lite_browser)

    head = "# オフライン版 v%s — %s（日本時間）\n\n" % (args.version, args.date_iso)
    intro = ("公開サイトの%s時点の版をもとに自動で作成しました。通常版%d件（ツール%d・症状チェッカー%d・ハンドアウト%d・図解%d）、"
             "軽量版%d件（図解とPDFなし）。\n\n" % (jp_day, len(full_e), tools, checkers, handouts, figures, len(lite_e)))
    diff = "## %s からの追加・更新\n\n%s\n\n" % (changes["prev_tag"][len("offline-"):], "\n".join(summarize(changes, args.checkers)))
    checks = ("## 検証（自動）\n\n"
              "- 相対リンク・外部リソース・外部リンク・通信API・titleの5項目を、全HTML（通常版%d・軽量版%d）で静的に検査し、すべて合格。\n"
              "- 同じ全HTMLを、ネットワークを遮断したChromiumで開き、JavaScriptエラー・外部への要求・読み込みに失敗した画像がゼロであることを確認（通常版%s・軽量版%sページ）。\n"
              "- 目次の複数語検索・説明文検索・種類の絞り込みと、ツール一覧から配布資料へのリンク（%s件）を操作して確認。\n"
              "- 印刷用PDF %d件を作成。\n\n"
              % (html_count(args.full), html_count(args.lite), full_b.get("pages", "?"), lite_b.get("pages", "?"),
                 full_b.get("ops", {}).get("tools_index_handout_links", "?"), pdfs))
    source = ("## ソース\n\n- medical-ddx-tools: %s（%s）\n- symptom-checker: %s（%s）\n"
              % (tools_sha, tools_day, checker_sha, checker_day))
    # 許可リストに無い端末内保存ページ（自動検出）を「例外・制限」に書き足す。軽量版は通常版の部分集合だが念のため両方見る。
    auto = list(dict.fromkeys(unlisted_storage_titles(args.full) + unlisted_storage_titles(args.lite)))
    limits = LIMITS.replace("__AUTO_STORAGE__", auto_storage_sentence(auto))
    notes = head + intro + diff + checks + limits + "\n" + source

    validation = notes.replace("## ソース", "## 収録件数\n\n- 通常版：%s\n- 軽量版：%s\n\n## ソース" % (
        "・".join("%s %d" % kv for kv in fc.items()), "・".join("%s %d" % kv for kv in lc.items())))
    for bundle in (args.full, args.lite):
        with open(os.path.join(bundle, "VALIDATION.md"), "w", encoding="utf-8") as f:
            f.write(validation)

    os.makedirs(args.dist, exist_ok=True)
    for bundle in (args.full, args.lite):
        base = os.path.join(args.dist, os.path.basename(os.path.normpath(bundle)))
        path = shutil.make_archive(base, "zip", root_dir=os.path.dirname(os.path.abspath(bundle)),
                                   base_dir=os.path.basename(os.path.normpath(bundle)))
        print("ZIP: %s (%.1f MB)" % (path, os.path.getsize(path) / 1048576))
    with open(os.path.join(args.dist, "RELEASE_NOTES.md"), "w", encoding="utf-8") as f:
        f.write(notes)
    print(notes)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--checkers", required=True)
    p.add_argument("--changes", required=True)
    p.add_argument("--force", action="store_true")
    f = sub.add_parser("finalize")
    for name in ("--checkers", "--changes", "--full", "--lite", "--dist", "--version", "--date-iso",
                 "--full-browser", "--lite-browser"):
        f.add_argument(name, required=True)
    args = ap.parse_args()
    return cmd_plan(args) if args.cmd == "plan" else cmd_finalize(args)


if __name__ == "__main__":
    sys.exit(main())

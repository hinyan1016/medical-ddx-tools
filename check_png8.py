#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""デプロイ前ゲート: 公開PNGにフルカラー（PNG-24）が新規に混ざっていないか。

画像生成の図解はフルカラーPNGで出てくる（1枚 1〜3MB）。256色化すると 4割ほどの
大きさになり、見た目はほぼ変わらない。**書き出しスクリプトを通さずに置いたPNG**が
混ざると、リポジトリ・配信・院内オフライン版ZIPが静かに膨らむので、ここで止める。
check_sw_cache.py からも呼ばれる（2026-12-10〜。push 前に必ず通る）。

対象（画像生成の図解と、その派生。ファイル名の許可リスト方式）:
  infographics/**/infographic.png・original.png・completed.png・eyecatch-square.png・
                  overview.png・thumb.png と、その版違い（-v2・-b2・-1 など）
  slides/<slug>/infographic.png
  slides/<slug>/slide-01.png     ← 表紙。本文スライドは WebP なので対象外

対象にしないもの: 論文原図・CT/MRI・個別の図（fig*・著者名-figure* など）。
名前が許可リストに無いので触らない（原図は無改変で載せる決まり）。

免除:
  - 透明画素が実在するもの（量子化すると背景が壊れる）
  - png8_exempt.txt に載っているもの（写真調・水彩調で、減色前後の差が大きい。
    --fix が自動で追記する。目視で残すと決めたものを手で足してもよい）

exit 0=全部256色（または正当な免除）／1=フルカラーあり（要対処）／2=未検査

  python check_png8.py            # 検査のみ
  python check_png8.py --fix      # その場で256色化して直す（差が大きいものは免除に追記）
"""
import argparse
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# infographics/ 配下は階層を問わず、この名前のPNGを対象にする
INFOGRAPHIC_NAMES = re.compile(
    r"^(infographic(-v\d+)?|original(-\d+|-flat-\d+)?|completed(-\d+)?|eyecatch-square|"
    r"overview(-b\d+)?(-v\d+)?|infographic-eyecatch(-square)?|article-infographic-v\d+|"
    r"article-overview|thumb)\.png$",
    re.I,
)
SLIDE_NAMES = ("infographic.png", "slide-01.png")
LIMIT_MB = 1.0      # これを超えるフルカラーは「大物」として先に出す
EXEMPT_FILE = os.path.join(HERE, "png8_exempt.txt")


def load_exempt():
    """png8_exempt.txt を {相対パス: 理由} で返す。"""
    out = {}
    if os.path.isfile(EXEMPT_FILE):
        with open(EXEMPT_FILE, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                rel, _, why = line.partition("#")
                out[rel.strip()] = why.strip() or "意図的にフルカラー"
    return out


def add_exempt(entries):
    """(相対パス, 理由) を png8_exempt.txt に追記する。"""
    if not entries:
        return
    new = not os.path.isfile(EXEMPT_FILE)
    with open(EXEMPT_FILE, "a", encoding="utf-8", newline="\n") as f:
        if new:
            f.write("# 256色化しないでフルカラーのまま残すPNG（check_png8.py が読む）。\n"
                    "# 書式: 相対パス  # 理由（日付）\n")
        for rel, why in entries:
            f.write(f"{rel}  # {why}\n")


def targets():
    d = os.path.join(HERE, "infographics")
    for base, _, names in os.walk(d):
        for name in sorted(names):
            if INFOGRAPHIC_NAMES.match(name):
                yield os.path.join(base, name)
    d = os.path.join(HERE, "slides")
    if os.path.isdir(d):
        for slug in sorted(os.listdir(d)):
            for name in SLIDE_NAMES:
                p = os.path.join(d, slug, name)
                if os.path.isfile(p):
                    yield p


def main():
    ap = argparse.ArgumentParser(description="公開PNGのPNG-24混入チェック")
    ap.add_argument("--fix", action="store_true", help="見つかったら その場で256色化する")
    ap.add_argument("--quiet", action="store_true", help="合格のときは1行だけ出す（check_sw_cache.py 用）")
    args = ap.parse_args()

    try:
        from PIL import Image
        import png8
    except Exception as e:
        print(f"未検査: Pillow / png8.py を読み込めません: {e}")
        return 2
    Image.MAX_IMAGE_PIXELS = None

    files = sorted(set(targets()))
    if not files:
        print("未検査: 対象PNGが1枚も見つかりません（パス構成が変わった可能性）")
        return 2

    listed = load_exempt()
    bad, exempt, fixed, newly_exempt = [], [], [], []
    no_engine = False
    for p in files:
        if png8.is_png8(p):
            continue
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        if rel in listed:
            exempt.append((rel, listed[rel]))
            continue
        with Image.open(p) as im:
            im.load()
            alpha = png8.has_real_alpha(im)
        if alpha:
            exempt.append((rel, "透明あり"))
            continue
        if args.fix:
            st = png8.quantize_status(p)
            if st == png8.DONE:
                fixed.append(rel)
                continue
            if st in (png8.SKIP_DIFF, png8.SKIP_GAIN):
                import datetime
                why = ("減色前後の差が大きい" if st == png8.SKIP_DIFF else "減色しても1割以上減らない") \
                    + f"（{datetime.date.today():%Y-%m-%d} 自動）"
                newly_exempt.append((rel, why))
                exempt.append((rel, why))
                continue
            if st == png8.NO_ENGINE:
                no_engine = True
        bad.append((os.path.getsize(p) / 1048576, rel))
    add_exempt(newly_exempt)

    ok = len(files) - len(bad) - len(exempt) - len(fixed)
    summary = (f"対象 {len(files)} 枚 / 256色 {ok} 枚 / 免除 {len(exempt)} 枚"
               + (f" / 今回修正 {len(fixed)} 枚" if args.fix else ""))
    if not bad and args.quiet and not fixed and not newly_exempt:
        print("PNGの256色化: OK（" + summary + "）")
        return 0
    print(summary)
    if not args.quiet:
        for rel, why in exempt:
            print(f"  [免除] {why}: {rel}")
    for rel in fixed:
        print(f"  [修正] 256色化: {rel}")
    for rel, why in newly_exempt:
        print(f"  [免除に追記] {why}: {rel}")

    if not bad:
        print("OK: フルカラーPNGの新規混入なし")
        return 0

    bad.sort(reverse=True)
    total = sum(mb for mb, _ in bad)
    print(f"\nNG: フルカラー(PNG-24)が {len(bad)} 枚 / 合計 {total:.1f}MB")
    for mb, rel in bad:
        mark = " ★大物" if mb >= LIMIT_MB else ""
        print(f"  {mb:7.2f}MB  {rel}{mark}")
    if no_engine:
        print("\n対処: 減色エンジンがありません。python -m pip install imagequant を実行してから、"
              "\n      python check_png8.py --fix をやり直してください。")
    else:
        print("\n対処: python check_png8.py --fix  で256色化する"
              "（URL・拡張子・画素数は変わらないのでホットリンクは壊れない）。"
              "\n      差が大きい写真調・水彩調は自動で png8_exempt.txt に載り、フルカラーのまま残る。"
              "\n      書き出し側は png8.quantize_png() を通す。")
    return 1


if __name__ == "__main__":
    sys.exit(main())

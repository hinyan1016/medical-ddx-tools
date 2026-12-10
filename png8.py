#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公開用PNGの256色化（PNG-8）ユーティリティ。

インフォグラフィック・サムネ・表紙スライドは、256色に量子化しても見た目は
ほぼ変わらないまま 60% 前後小さくなる（2026-09-10 に既存558枚、2026-12-10 に
図解829枚へ適用）。**拡張子・Content-Type・URL・画素数は変わらない**ので、
公開済みブログからのホットリンク（img src / preload / JSON-LD image）は壊れない。

新規書き出しでも同じ状態を保つため、**保存直後にこの関数を1行呼ぶ**。
デプロイ前の見張りは check_png8.py（check_sw_cache.py からも呼ばれる）。

減色エンジン（2026-12-10 変更）:
  libimagequant（pngquant の中身）を使う。入っていない端末では
      python -m pip install imagequant
  Pillow の MEDIANCUT は、イラストの肌・口元の色がずれ、グラデーションに
  むらが出たので使わない（2026-12-10 に14枚で見比べて確認）。

安全策:
  - 実際に透明画素があるものは触らない（量子化で背景が壊れるため）
  - 量子化して1割以上小さくならないものは元のまま残す
  - 減色前後の差（RMS）が RMS_MAX を超えるもの（写真調・水彩調）は元のまま残す
"""
import io
import os

from PIL import Image, ImageChops, ImageStat

Image.MAX_IMAGE_PIXELS = None   # 縦長インフォ（2160x11038 等）で誤検知させない

MAX_COLORS = 256
RMS_MAX = 3.0       # これを超える差は目視で粒状感が目立った（2026-12-10）
MIN_GAIN = 0.9      # 元の 90% 以上にしかならないなら置き換えない

# quantize_status() の戻り値
DONE = "done"
ALREADY = "already-png8"
SKIP_ALPHA = "skip-alpha"
SKIP_GAIN = "skip-small-gain"
SKIP_DIFF = "skip-high-diff"
NO_ENGINE = "no-engine"


def has_real_alpha(im):
    """透明画素が実在するか（アルファチャンネルがあるだけの不透明画像は False）。"""
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        return im.convert("RGBA").getchannel("A").getextrema()[0] < 255
    return False


def quantize_status(path, colors=MAX_COLORS, rms_max=RMS_MAX):
    """path のPNGを 256色PNG に置き換え、結果を文字列で返す（DONE など）。"""
    path = str(path)
    before = os.path.getsize(path)
    with Image.open(path) as im:
        im.load()
        if im.mode == "P":
            return ALREADY
        if has_real_alpha(im):
            return SKIP_ALPHA           # 本当に透明。触らない
        src = im.convert("RGBA")
    try:
        import imagequant
    except ImportError:
        return NO_ENGINE
    q = imagequant.quantize_pil_image(src, dithering_level=1.0, max_colors=colors)
    q.info.pop("transparency", None)    # 不透明なので透明情報は書かない
    buf = io.BytesIO()
    q.save(buf, "PNG", optimize=True)
    if buf.tell() >= before * MIN_GAIN:
        return SKIP_GAIN
    diff = ImageChops.difference(src.convert("RGB"), q.convert("RGB"))
    rms = (sum(v ** 2 for v in ImageStat.Stat(diff).rms) / 3) ** 0.5
    if rms > rms_max:
        return SKIP_DIFF
    tmp = path + ".png8.tmp"
    with open(tmp, "wb") as f:
        f.write(buf.getvalue())
    os.replace(tmp, path)
    return DONE


def quantize_png(path, colors=MAX_COLORS):
    """path のPNGを 256色PNG に置き換える。実施したら True。

    透明画素があるもの・ほとんど減らないもの・差が大きいものは元のまま残して False。
    減色エンジンが無い端末では、書き出しを止めずに警告を出して False を返す
    （フルカラーのまま残るので、デプロイ前の check_png8.py が止める）。
    """
    st = quantize_status(path, colors)
    if st == NO_ENGINE:
        print("[png8] 減色エンジンが無いためフルカラーのままです: " + str(path)
              + "\n       python -m pip install imagequant を実行し、python check_png8.py --fix で直してください")
    return st == DONE


def is_png8(path):
    """path が 256色以下のPNGなら True（未検査ではなく実測）。"""
    with Image.open(path) as im:
        if im.mode != "P":
            return False
        pal = im.getpalette() or []
        return len(pal) // 3 <= MAX_COLORS

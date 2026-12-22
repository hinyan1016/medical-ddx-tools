# -*- coding: utf-8 -*-
"""infographics/ に 処方日数と頓服の回数の地域差（医師・薬剤師向け）を追加する（既存なら更新）。

2026-12-22 先生の指示・公開承認による記事の書き直しに合わせた図。
infographic.png は medical-content/blog/reference-repair/simple/ の該当案件 publishing/infographic.png を256色化したもの。
続けて add_nav_and_image.py --no-png --only prescription-days-regional・build_index.py --no-thumb・
sw.js の ASSETS と CACHE_NAME・check_sw_cache.py。動画は作らない記事なので youtube_id は持たない。
"""
from __future__ import annotations
import html
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
MANIFEST = HERE / "manifest.json"
SLUG = "prescription-days-regional"
BLOG = "https://blog.ichisouzo-lab.com/entry/2025/04/26/092856"

ITEM = {
    "slug": SLUG,
    "title": "処方日数と頓服の回数の地域差",
    "desc": "90日を超える処方と頓服の回数は、地域や資料でどう違うか。大阪90日・鳥取91日・長野は理由の詳記・神奈川の大学病院99日、頓服は東京10回分から三重の大学病院30回分までを1枚に整理（医師・薬剤師向け）",
    "audience": "医療従事者向け",
    "blog_url": BLOG,
    "date": "2026-12-22",
}

ALT = (
    "処方日数と頓服の回数の地域差。90日を超える処方は、大阪府眼科医会の資料が90日まで、鳥取の支払基金の回答が91日まで、"
    "長野の社保審査会が90日を目安に超えるなら理由を詳しく、神奈川の大学病院の院内ルールが99日まで。"
    "頓服の回数は、東京都医師会が10回分、鳥取の国保の回答が15回程度、福井の病院の院内ルールが20回、"
    "山口の審査委員の協議が28回分、三重の大学病院の院内ルールが30回分。"
    "どの地域でも同じなのは、告示で決まった薬の上限14日・30日・90日。院内ルールは県の審査基準ではなく、資料の年は2008年から2026年。"
)

PAGE = """<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>処方日数と頓服の回数の地域差｜図で読むポイント</title><style>body{margin:0;background:#eef6f8;color:#0d3f7a;font-family:Meiryo,sans-serif;line-height:1.8}main{max-width:1080px;width:100%;margin:auto}header,footer{padding:24px;text-align:center}section{margin:0 0 28px}img{display:block;width:100%;height:auto}a{color:#0e7c86}</style>
</head><body>
<main><header class="hd"><h1>処方日数と頓服の回数の地域差</h1><p>公開資料に書かれた各地の実例（医師・薬剤師向け）</p></header><section><a href="infographic.png" title="画像のみを原寸で開く"><img src="infographic.png" width="1024" height="1536" alt="@@ALT@@"></a></section><footer><p>医知創造ラボ</p><p>2026年12月22日時点で見つかった医師会報、審査側の回答、病院の院内ルールをまとめた図です。47都道府県を網羅したものではなく、院内ルールは県の審査基準ではありません。古い資料も含むため、今の扱いは審査支払機関などで確かめてください。図はAI画像生成を用いて制作し、文言を解説記事と照合しています。</p><p><a href="@@BLOG@@">解説記事を読む（出典は記事の参考文献へ）</a></p></footer></main>
</body></html>
"""


def main() -> None:
    page = PAGE.replace("@@ALT@@", html.escape(ALT, quote=True)).replace("@@BLOG@@", BLOG)
    (HERE / SLUG).mkdir(exist_ok=True)
    (HERE / SLUG / "index.html").write_text(page, encoding="utf-8", newline="\n")
    raw = MANIFEST.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    m = json.loads(raw)
    items = m["items"]
    idx = next((i for i, it in enumerate(items) if it["slug"] == SLUG), None)
    if idx is None:
        items.insert(0, ITEM)
    else:
        items[idx] = ITEM
    out = json.dumps(m, ensure_ascii=False, indent=2) + "\n"
    MANIFEST.write_bytes(out.replace("\n", newline).encode("utf-8"))
    print("items:", len(items))


if __name__ == "__main__":
    main()

"""aspects_calculator.html を ASPECTS / pc-ASPECTS の原著と照合する。

原典:
- ASPECTS: Barber PA, et al. Lancet 2000;355:1670-4.
  MCA 領域10区域（C, L, IC, I, M1–M6）から、早期虚血変化のある区域ごとに1点減点。
- pc-ASPECTS: Puetz V, et al. Stroke 2008;39:2485-90.
  中脳・橋 各2点、左右の視床・小脳・PCA 領域 各1点を減点（10点満点）。
区分の境界（ASPECTS 6以上 / 3–5 / 3未満、pc-ASPECTS 6以上 / 6未満）は
ページが引用する国内ガイドラインの区切りに合わせている。

2026-12-24 改訂箇所の照合（画面は 2026-12-21 の 29c42764 で変更。配点・減点は変更なし）
- 変化のある領域を選んだだけでは点数を出さず、「全領域を確認し、所見を確定」で確定する。
- pc-ASPECTS は使用画像を選ぶまで確定できない。評価の種類を変えると使用画像は未指定に戻る。
- 点数の横の区分名（6点以上など）はなくなった。区分の境界は、点数ごとに変わる指針の説明で照合する。
  pc-ASPECTS 8点の区切り（原著の転帰の比較）は画面で使われなくなったため、照合の対象から外した。
- 減点の配点と、単純CTの感度がCTA元画像より低いこと（46% 対 65%）は PMID 18617663 の抄録で再確認。
"""
from __future__ import annotations

import random
import re

from calc_browser import open_tool, seg_click, text

A_REGIONS = ["C", "L", "IC", "I", "M1", "M2", "M3", "M4", "M5", "M6"]
P_WEIGHTS = {"mid": 2, "pons": 2, "thR": 1, "thL": 1, "cbR": 1, "cbL": 1, "pcaR": 1, "pcaL": 1}


def score(page):
    """確定した点数。確定前（「—」）は None。"""
    m = re.match(r"(-?\d+)", text(page, "#scoreBig"))
    return int(m.group(1)) if m else None


def select(page, box, wanted, current):
    for rid in set(wanted) ^ set(current):
        page.locator(f'#{box} .chip[data-id="{rid}"]').click()


def a_band(s):
    return "6点以上" if s >= 6 else ("3〜5点" if s >= 3 else "3点未満")


# 区分ごとの説明にだけ出る語。3点未満はDWIに限った推奨なので、CTでは適用できない旨を出す。
A_NOTES = {
    "6点以上": "ASPECTS 6 点以上をすべて満たせば",
    "3〜5点": "ASPECTS 3〜5 点は「広範囲虚血領域」",
    "3点未満": "ASPECTS 3 点未満かつ発症から 6.5 時間以内",
}
CT_ONLY = "CTの点数に直接適用できません"
P_LOW = "現在の点数は 6 点未満です"


def assert_final(page):
    assert text(page, "#scoreBand") == "全領域確認済み"
    assert page.is_enabled("#copyBtn")
    assert "点数だけで再灌流療法の適応や除外は決まりません" in text(page, "#notes")
    summary = text(page, "#summaryBox")
    assert f" {score(page)}/10（" in summary
    assert "全領域確認済み" in summary
    assert "点数だけで治療適応を判断しない" in summary


def check_a_notes(page, mode, s):
    notes = text(page, "#notes")
    for band, phrase in A_NOTES.items():
        assert (phrase in notes) == (band == a_band(s)), (mode, s, band, notes)
    assert (CT_ONLY in notes) == (mode == "ct" and s < 3), (mode, s, notes)


def assert_unconfirmed(page, band="未確定"):
    """領域を選んだだけの状態。点数・説明・所見文を出さず、コピーもできない。"""
    assert score(page) is None
    assert text(page, "#scoreBand") == band
    assert not text(page, "#notes")
    assert not text(page, "#summaryBox")
    assert page.is_disabled("#copyBtn")
    assert page.is_hidden("#noChanges")
    assert page.is_visible("#reviewAll")


def confirm(page):
    """全領域の確認を済ませて点数を確定する。確定前に点数が出ていないことも確かめる。"""
    if page.get_attribute("#reviewAll", "aria-pressed") == "true":
        return   # 直前と同じ所見で、確定したまま
    assert_unconfirmed(page)
    page.click("#reviewAll")
    assert page.get_attribute("#reviewAll", "aria-pressed") == "true"


def test_aspects_anterior():
    rng = random.Random(2000)
    with open_tool("aspects_calculator.html") as page:
        for mode in ("ct", "dwi"):
            seg_click(page, "modeSeg", mode, attr="data-v")
            page.locator("#resetBtn").click()
            current: set[str] = set()
            assert_pending(page)
            page.click("#noChanges")
            assert score(page) == 10
            cases = [set(A_REGIONS[:k]) for k in range(11)]
            cases += [set(rng.sample(A_REGIONS, rng.randint(0, 10))) for _ in range(25)]
            for wanted in cases:
                select(page, "chipsA", wanted, current)
                current = set(wanted)
                if wanted:
                    confirm(page)
                elif page.is_disabled("#copyBtn"):
                    page.click("#noChanges")
                expected = 10 - len(wanted)
                assert score(page) == expected, (mode, sorted(wanted))
                assert_final(page)
                check_a_notes(page, mode, expected)


def test_pc_aspects():
    rng = random.Random(2008)
    regions = list(P_WEIGHTS)
    with open_tool("aspects_calculator.html") as page:
        seg_click(page, "modeSeg", "pc", attr="data-v")
        current: set[str] = set()
        assert_image_required(page)
        seg_click(page, "pcImageSeg", "cta", attr="data-v")
        assert_pending(page)
        page.click("#noChanges")
        assert score(page) == 10
        cases = [{"mid"}, {"pons"}, {"mid", "pons"}, {"thR", "thL"}, {"cbR", "pcaL"}, set(regions)]
        cases += [set(rng.sample(regions, rng.randint(0, 8))) for _ in range(30)]
        for wanted in cases:
            select(page, "chipsP", wanted, current)
            current = set(wanted)
            if wanted:
                confirm(page)
            elif page.is_disabled("#copyBtn"):
                page.click("#noChanges")
            expected = 10 - sum(P_WEIGHTS[r] for r in wanted)
            assert score(page) == expected, sorted(wanted)
            assert_final(page)
            assert (P_LOW in text(page, "#notes")) == (expected < 6), (expected, text(page, "#notes"))
        assert score(page) == expected
        # 全区域で 0 点
        select(page, "chipsP", set(regions), current)
        confirm(page)
        assert score(page) == 0


def assert_pending(page, band="未評価"):
    assert text(page, "#scoreBig").startswith("—")
    assert text(page, "#scoreBand") == band
    assert page.is_visible("#noChanges")
    assert page.is_hidden("#reviewAll")
    assert not text(page, "#notes")
    assert "早期虚血変化なし" not in text(page, "#summaryBox")
    assert page.is_disabled("#copyBtn")


def assert_image_required(page):
    """pc-ASPECTS で使用画像が未指定の状態。所見の有無にかかわらず確定できない。"""
    assert page.get_attribute('#pcImageSeg [data-v="unknown"]', "aria-pressed") == "true"
    assert_pending(page, band="画像種別未指定")
    assert page.is_disabled("#noChanges")
    assert "先に使用画像を選択" in text(page, "#deducted")


def test_aspects_pending_and_context_switch():
    with open_tool("aspects_calculator.html") as page:
        assert_pending(page)
        page.click("#noChanges")
        assert score(page) == 10
        assert "早期虚血変化なし" in text(page, "#summaryBox")
        assert "24 時間" in text(page, "#notes")
        page.click('#chipsA [data-id="M2"]')
        assert_unconfirmed(page)
        assert "M2" in text(page, "#deducted")
        confirm(page)
        assert score(page) == 9
        # 確認を取り消すと保留に戻り、確定後に領域を足しても保留に戻る
        page.click("#reviewAll")
        assert_unconfirmed(page)
        confirm(page)
        page.click('#chipsA [data-id="M3"]')
        assert_unconfirmed(page)
        page.click('#chipsA [data-id="M3"]')
        confirm(page)
        assert score(page) == 9
        assert "右中大脳動脈領域" in text(page, "#summaryBox")
        assert "変化なし" not in text(page, "#summaryBox")
        seg_click(page, "sideSeg", "L", attr="data-v")
        assert_pending(page)
        page.click('#chipsA [data-id="I"]')
        assert "左中大脳動脈領域" in text(page, "#reviewAll")
        confirm(page)
        assert "左中大脳動脈領域" in text(page, "#summaryBox")
        seg_click(page, "modeSeg", "dwi", attr="data-v")
        assert_pending(page)
        page.click('#chipsA [data-id="IC"]')
        confirm(page)
        seg_click(page, "modeSeg", "dwi", attr="data-v")
        assert "DWI-ASPECTS 9/10" in text(page, "#summaryBox")
        page.click('#chipsA [data-id="IC"]')
        assert_pending(page)
        seg_click(page, "modeSeg", "pc", attr="data-v")
        assert_image_required(page)
        page.click('#chipsP [data-id="mid"]')
        assert_unconfirmed(page, band="画像種別未指定")
        assert page.is_disabled("#reviewAll")
        # 使用画像を選ぶと、先に選んだ所見は解除される
        seg_click(page, "pcImageSeg", "cta", attr="data-v")
        assert_pending(page)
        assert page.locator('#chipsP [aria-pressed="true"]').count() == 0
        page.click('#chipsP [data-id="pons"]')
        confirm(page)
        assert score(page) == 8
        assert "CTA元画像" in text(page, "#summaryBox")
        # 転帰の症例数（23例中12例）は 29c42764 で画面から外れ、画像法の違いと陰性時の注意に替わった
        assert "単純CTは早期虚血変化の検出感度が低い" in text(page, "#notes")
        assert "陰性でも脳底動脈閉塞を除外しません" in text(page, "#notes")
        assert "橋（−2）" in text(page, "#summaryBox")
        seg_click(page, "pcImageSeg", "ct", attr="data-v")
        assert_pending(page)
        page.click("#noChanges")
        assert "単純CT" in text(page, "#summaryBox")
        assert score(page) == 10
        seg_click(page, "modeSeg", "ct", attr="data-v")
        assert_pending(page)
        # 評価の種類を変えて戻ると、使用画像は選び直しになる
        seg_click(page, "modeSeg", "pc", attr="data-v")
        assert_image_required(page)


def test_aspects_keyboard_and_copy():
    with open_tool("aspects_calculator.html") as page:
        region = page.locator('#svgLow [aria-label^="M2 "]')
        region.press("Space")
        assert region.evaluate("e => e === document.activeElement")
        assert page.locator('#chipsA [data-id="M2"]').get_attribute("aria-pressed") == "true"
        assert page.is_disabled("#noChanges")
        assert page.is_hidden("#noChanges")
        region.press("Enter")
        assert_pending(page)
        chip = page.locator('#chipsA [data-id="M5"]')
        chip.press("Enter")
        assert chip.evaluate("e => e === document.activeElement")
        assert_unconfirmed(page)
        page.locator("#reviewAll").press("Enter")
        assert score(page) == 9
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy = t}
        }})""")
        page.click("#copyBtn")
        assert page.evaluate("window.lastCopy") == text(page, "#summaryBox")
        assert "コピーしました" in text(page, "#copyStatus")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click("#resetBtn")
        assert_pending(page)
        assert not text(page, "#copyStatus")


def test_all_region_combinations():
    # Gray-code order changes only one region at a time, using actual DOM handlers.
    with open_tool("aspects_calculator.html") as page:
        for mode in ("ct", "dwi", "pc"):
            seg_click(page, "modeSeg", mode, attr="data-v")
            weights = P_WEIGHTS if mode == "pc" else dict.fromkeys(A_REGIONS, 1)
            if mode == "pc":
                seg_click(page, "pcImageSeg", "ct", attr="data-v")
            before, values = page.evaluate("""ids => {
                const buttons = ids.map(id => document.querySelector('.chip[data-id="' + id + '"]'));
                const big = document.querySelector('#scoreBig');
                const before = [], result = [];
                document.querySelector('#noChanges').click();
                for (let i = 0; i < 2 ** ids.length; i++) {
                    if (i) {
                        buttons[Math.log2(i & -i)].click();
                        before.push(big.textContent.trim()[0]);
                        document.querySelector('#reviewAll').click();
                    }
                    result.push(parseInt(big.textContent));
                }
                return [before, result];
            }""", list(weights))
            # どの組み合わせでも、確定するまでは点数を出さない
            assert len(before) == 2 ** len(weights) - 1 and set(before) == {"—"}, mode
            assert len(values) == 2 ** len(weights)
            for i, value in enumerate(values):
                mask = i ^ (i >> 1)
                expected = 10 - sum(w for bit, w in enumerate(weights.values()) if mask & (1 << bit))
                assert value == expected, (mode, mask)


if __name__ == "__main__":
    test_aspects_anterior()
    test_pc_aspects()
    test_aspects_pending_and_context_switch()
    test_aspects_keyboard_and_copy()
    test_all_region_combinations()
    print("PASS: ASPECTS / pc-ASPECTS")

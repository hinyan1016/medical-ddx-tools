"""aspects_calculator.html を ASPECTS / pc-ASPECTS の原著と照合する。

原典:
- ASPECTS: Barber PA, et al. Lancet 2000;355:1670-4.
  MCA 領域10区域（C, L, IC, I, M1–M6）から、早期虚血変化のある区域ごとに1点減点。
- pc-ASPECTS: Puetz V, et al. Stroke 2008;39:2485-90.
  中脳・橋 各2点、左右の視床・小脳・PCA 領域 各1点を減点（10点満点）。
区分の境界（ASPECTS 6以上 / 3–5 / 3未満、pc-ASPECTS 8以上 / 6–7 / 6未満）は
ページが引用する国内ガイドライン・原著の区切りに合わせている。
"""
from __future__ import annotations

import random
import re

from calc_browser import open_tool, seg_click, text

A_REGIONS = ["C", "L", "IC", "I", "M1", "M2", "M3", "M4", "M5", "M6"]
P_WEIGHTS = {"mid": 2, "pons": 2, "thR": 1, "thL": 1, "cbR": 1, "cbL": 1, "pcaR": 1, "pcaL": 1}


def score(page):
    m = re.match(r"(-?\d+)", text(page, "#scoreBig"))
    return int(m.group(1))


def select(page, box, wanted, current):
    for rid in set(wanted) ^ set(current):
        page.locator(f'#{box} .chip[data-id="{rid}"]').click()


def a_band(s):
    return "6点以上" if s >= 6 else ("3〜5点" if s >= 3 else "3点未満")


def p_band(s):
    return "8点以上" if s >= 8 else ("6〜7点" if s >= 6 else "6点未満")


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
                if not wanted and page.is_disabled("#copyBtn"):
                    page.click("#noChanges")
                expected = 10 - len(wanted)
                assert score(page) == expected, (mode, sorted(wanted))
                assert a_band(expected) in text(page, "#scoreBand"), (mode, expected, text(page, "#scoreBand"))


def test_pc_aspects():
    rng = random.Random(2008)
    regions = list(P_WEIGHTS)
    with open_tool("aspects_calculator.html") as page:
        seg_click(page, "modeSeg", "pc", attr="data-v")
        current: set[str] = set()
        assert_pending(page)
        page.click("#noChanges")
        assert score(page) == 10
        cases = [{"mid"}, {"pons"}, {"mid", "pons"}, {"thR", "thL"}, {"cbR", "pcaL"}, set(regions)]
        cases += [set(rng.sample(regions, rng.randint(0, 8))) for _ in range(30)]
        for wanted in cases:
            select(page, "chipsP", wanted, current)
            current = set(wanted)
            if not wanted and page.is_disabled("#copyBtn"):
                page.click("#noChanges")
            expected = 10 - sum(P_WEIGHTS[r] for r in wanted)
            assert score(page) == expected, sorted(wanted)
            assert p_band(expected) in text(page, "#scoreBand"), (expected, text(page, "#scoreBand"))
        assert score(page) == expected
        # 全区域で 0 点
        select(page, "chipsP", set(regions), current)
        assert score(page) == 0


def assert_pending(page):
    assert text(page, "#scoreBig").startswith("—")
    assert "未評価" in text(page, "#scoreBand")
    assert page.is_visible("#noChanges")
    assert not text(page, "#notes")
    assert "早期虚血変化なし" not in text(page, "#summaryBox")
    assert page.is_disabled("#copyBtn")


def test_aspects_pending_and_context_switch():
    with open_tool("aspects_calculator.html") as page:
        assert_pending(page)
        page.click("#noChanges")
        assert score(page) == 10
        assert "早期虚血変化なし" in text(page, "#summaryBox")
        assert "24 時間" in text(page, "#notes")
        page.click('#chipsA [data-id="M2"]')
        assert score(page) == 9
        assert "右中大脳動脈領域" in text(page, "#summaryBox")
        assert "変化なし" not in text(page, "#summaryBox")
        seg_click(page, "sideSeg", "L", attr="data-v")
        assert_pending(page)
        page.click('#chipsA [data-id="I"]')
        assert "左中大脳動脈領域" in text(page, "#summaryBox")
        seg_click(page, "modeSeg", "dwi", attr="data-v")
        assert_pending(page)
        page.click('#chipsA [data-id="IC"]')
        seg_click(page, "modeSeg", "dwi", attr="data-v")
        assert "DWI-ASPECTS 9/10" in text(page, "#summaryBox")
        page.click('#chipsA [data-id="IC"]')
        assert_pending(page)
        seg_click(page, "modeSeg", "pc", attr="data-v")
        assert_pending(page)
        seg_click(page, "pcImageSeg", "cta", attr="data-v")
        page.click('#chipsP [data-id="pons"]')
        assert "CTA元画像" in text(page, "#summaryBox")
        assert "23 例中 12 例" in text(page, "#notes")
        assert "橋（−2）" in text(page, "#summaryBox")
        seg_click(page, "pcImageSeg", "ct", attr="data-v")
        assert_pending(page)
        page.click("#noChanges")
        assert "単純CT" in text(page, "#summaryBox")
        assert score(page) == 10
        seg_click(page, "modeSeg", "ct", attr="data-v")
        assert_pending(page)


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
            values = page.evaluate("""ids => {
                const buttons = ids.map(id => document.querySelector('.chip[data-id="' + id + '"]'));
                const result = [];
                document.querySelector('#noChanges').click();
                for (let i = 0; i < 2 ** ids.length; i++) {
                    if (i) buttons[Math.log2(i & -i)].click();
                    result.push(parseInt(document.querySelector('#scoreBig').textContent));
                }
                return result;
            }""", list(weights))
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

"""bfcrs_calculator.html を Bush-Francis Catatonia Rating Scale の原著と照合する。

原典: Bush G, et al. Catatonia. I. Rating scale and standardized examination.
Acta Psychiatr Scand 1996;93:129-36.
- 23項目。多くは 0–3 点、蝋屈症・ミットゲーエン・ゲーゲンハルテン・両価運動・
  把握反射・保続の6項目は「なし0／あり3」。最大69点。
- スクリーニング（BFCSI）は項目1–14で、2項目以上が陽性ならカタトニア疑い。
"""
from __future__ import annotations

import random

from calc_browser import int_text, open_tool, text

BINARY_ITEMS = {13, 17, 18, 19, 20, 21}   # 項目番号（1始まり）


def allowed(n):
    return [0, 3] if n in BINARY_ITEMS else [0, 1, 2, 3]


def click(page, idx, val):
    page.locator(f'#itemBody .seg[data-idx="{idx}"] button[data-val="{val}"]').click()


def enter_zeros(page):
    for idx in range(23):
        click(page, idx, 0)
    return [0] * 23


def ref(scores):
    total = sum(scores)
    screen = sum(1 for n, s in enumerate(scores, 1) if n <= 14 and s >= 1)
    pos = sum(1 for s in scores if s > 0)
    return total, screen, pos, screen >= 2


def check(page, scores):
    total, screen, pos, positive = ref(scores)
    assert int_text(page, "#totalScore") == total, scores
    assert int_text(page, "#screenCount") == screen, scores
    assert int_text(page, "#posCount") == pos, scores
    pill = text(page, "#screenPill")
    assert ("陽性" in pill) == positive, (scores, pill)


def test_bfcrs_item_options_match_original():
    with open_tool("bfcrs_calculator.html") as page:
        for n in range(1, 24):
            vals = page.locator(f'#itemBody .seg[data-idx="{n-1}"] button').evaluate_all(
                "(bs) => bs.map(b => parseInt(b.getAttribute('data-val'), 10))")
            assert vals == allowed(n), (n, vals)


def test_bfcrs_screening_and_total():
    with open_tool("bfcrs_calculator.html") as page:
        scores = enter_zeros(page)
        check(page, scores)
        # 項目1–14の1項目だけ → 陰性、2項目 → 陽性
        click(page, 0, 1); scores[0] = 1
        check(page, scores)
        click(page, 12, 3); scores[12] = 3   # 蝋屈症（項目13）
        check(page, scores)
        # 項目15以降はスクリーニングに数えない
        page.locator("#resetBtn").click()
        scores = enter_zeros(page)
        for idx in range(14, 23):
            v = allowed(idx + 1)[-1]
            click(page, idx, v); scores[idx] = v
        check(page, scores)
        # 全項目最大 → 69点
        for idx in range(14):
            v = allowed(idx + 1)[-1]
            click(page, idx, v); scores[idx] = v
        check(page, scores)
        assert int_text(page, "#totalScore") == 69


def test_bfcrs_random_states():
    rng = random.Random(1996)
    with open_tool("bfcrs_calculator.html") as page:
        scores = enter_zeros(page)
        for _ in range(40):
            for idx in rng.sample(range(23), 5):
                v = rng.choice(allowed(idx + 1))
                if scores[idx] != v:
                    click(page, idx, v)
                    scores[idx] = v
            check(page, scores)


def test_bfcrs_incomplete_and_screen_only():
    with open_tool("bfcrs_calculator.html") as page:
        for key in ("#totalScore", "#screenCount", "#posCount"):
            assert text(page, key) == "—"
        assert page.is_disabled("#copyBtn")
        assert "陰性" not in text(page, "#screenPill")
        assert "陰性" not in text(page, "#summaryBox")
        assert page.locator(".seg .active").count() == 0
        click(page, 12, 3)
        click(page, 0, 1)
        assert "未評価" in text(page, "#screenPill")
        assert "2項目" in text(page, "#warningArea")
        assert page.is_disabled("#copyBtn")
        for idx in range(1, 12):
            click(page, idx, 0)
        click(page, 13, 0)
        assert text(page, "#screenCount") == "2"
        assert "陽性" in text(page, "#screenPill")
        assert text(page, "#totalScore") == text(page, "#posCount") == "—"
        assert "BFCSI" in text(page, "#summaryBox")
        assert "総得点" not in text(page, "#summaryBox")
        assert page.is_enabled("#copyBtn")
        click(page, 14, 3)
        assert "衝動性" not in text(page, "#summaryBox")
        assert "14項目のみ" in text(page, "#copyBtn")
        page.click("#nextMissing")
        assert page.evaluate("document.activeElement.closest('.seg').dataset.idx") == "15"
        click(page, 0, 0)
        assert "陰性" in text(page, "#screenPill")
        assert text(page, "#screenCount") == "1"
        click(page, 12, 3)
        assert page.is_disabled("#copyBtn")
        assert text(page, "#screenCount") == "—"
        assert "陰性" not in text(page, "#summaryBox")


def test_bfcrs_copy_clear_and_reset():
    with open_tool("bfcrs_calculator.html") as page:
        page.select_option("#assessmentPeriod", "24")
        enter_zeros(page)
        assert text(page, "#totalScore") == "0"
        assert "陰性" in text(page, "#screenPill")
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        saved = page.evaluate("window.lastCopy")
        assert "24時間" in saved and "0 / 69" in saved
        assert "コピーしました" in text(page, "#copyStatus")
        last = page.locator('.seg[data-idx="22"] [data-val="0"]')
        last.press("Space")
        assert last.get_attribute("aria-pressed") == "false"
        assert not text(page, "#copyStatus")
        assert text(page, "#totalScore") == "—"
        assert "陰性" in text(page, "#screenPill")
        page.click("#copyBtn")
        assert "総得点" not in page.evaluate("window.lastCopy")
        assert "自律神経異常" not in page.evaluate("window.lastCopy")
        last.press("Enter")
        assert text(page, "#totalScore") == "0"
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click("#resetBtn")
        assert not text(page, "#copyStatus")
        assert page.input_value("#assessmentPeriod") == ""
        assert page.is_disabled("#copyBtn")
        assert page.locator(".seg .active").count() == 0
        assert text(page, "#totalScore") == "—"
        assert "陰性" not in text(page, "#screenPill")


if __name__ == "__main__":
    test_bfcrs_item_options_match_original()
    test_bfcrs_screening_and_total()
    test_bfcrs_random_states()
    test_bfcrs_incomplete_and_screen_only()
    test_bfcrs_copy_clear_and_reset()
    print("PASS: BFCRS")

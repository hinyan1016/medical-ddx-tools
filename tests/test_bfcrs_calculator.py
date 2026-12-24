"""bfcrs_calculator.html を Bush-Francis Catatonia Rating Scale の原著と照合する。

原典: Bush G, et al. Catatonia. I. Rating scale and standardized examination.
Acta Psychiatr Scand 1996;93:129-36.
- 23項目。多くは 0–3 点、蝋屈症・ミットゲーエン・ゲーゲンハルテン・両価運動・
  把握反射・保続の6項目は「なし0／あり3」。最大69点。
- スクリーニング（BFCSI）は項目1–14で、2項目以上が陽性ならカタトニア疑い。

2026-12-24 改訂箇所の照合（画面は 2026-12-17 の be8fe050 と 2026-12-21 の 24d9ff00 で変更。
配点・陽性の基準は変更なし）
- 基準を満たさないときの表示が「スクリーニング陰性」から
  「通常の陽性条件を満たしません（緊急性は別に評価）」に替わった。文中に「陽性」の字が入るため、
  判定の文は全文で照合する。
- 点数とは別に、緊急性のある所見の注意が出る（原著の配点ではなく、画面の安全上の案内）。
- ロチェスター大学の原票と評価マニュアル（2022年2月版）で、0/3の項目、蝋屈症・引きこもり・
  自律神経異常の説明を再確認。
"""
from __future__ import annotations

import random

from calc_browser import int_text, open_tool, text

BINARY_ITEMS = {13, 17, 18, 19, 20, 21}   # 項目番号（1始まり）


def allowed(n):
    return [0, 3] if n in BINARY_ITEMS else [0, 1, 2, 3]


POSITIVE = "BFCSI　スクリーニング陽性"
NOT_MET = "BFCSI　通常の陽性条件を満たしません（緊急性は別に評価）"

# 注意を出す所見：項目番号 → その点数以上で出る文
URGENT = [
    ({2: 3}, "疼痛刺激にも無反応です。直ちに救急対応"),
    ({23: 1}, "自律神経異常があります。直ちにバイタル"),
    ({11: 3}, "高度の筋強剛があります"),
    ({1: 3, 22: 3}, "著しい興奮・他害の危険に注意"),
    ({14: 1}, "経口摂取または視線を合わせることが減っています"),
]
STUPOR_2 = "反応が極めて乏しいため、直ちに意識・呼吸・循環・血糖を評価"   # 項目2が2点のときだけ
URGENT_FROM = {1: 3, 2: 2, 11: 3, 14: 1, 22: 3, 23: 1}   # 項目のすぐ下に注意を出す点数


def assert_no_verdict(page):
    """判定を保留している状態。陽性とも、基準を満たさないとも書かない。"""
    for where in ("#screenPill", "#summaryBox"):
        shown = text(page, where)
        for word in ("陰性", "陽性", "満たしません"):
            assert word not in shown, (where, shown)


def check_urgent(page, scores):
    box = page.locator("#urgent26")
    shown = box.inner_text() if box.is_visible() else ""
    for rule, phrase in URGENT:
        expected = any((scores[n - 1] or 0) >= least for n, least in rule.items())
        assert (phrase in shown) == expected, (scores, phrase, shown)
    assert (STUPOR_2 in shown) == (scores[1] == 2), (scores, shown)
    under = page.locator(".bf-urgent:visible").evaluate_all("es => es.map(e => Number(e.dataset.for) + 1)")
    assert under == [n for n, least in URGENT_FROM.items() if (scores[n - 1] or 0) >= least], scores
    assert bool(shown) == bool(under), (scores, shown)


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
    assert pill == (POSITIVE if positive else NOT_MET), (scores, pill)
    assert text(page, "#score-state") == f"合計 {total}点"
    check_urgent(page, scores)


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
        assert_no_verdict(page)
        assert page.locator(".seg .active").count() == 0
        click(page, 12, 3)
        click(page, 0, 1)
        assert text(page, "#screenPill") == "BFCSI　未評価 12 項目（判定保留）"
        assert_no_verdict(page)
        assert "2項目" in text(page, "#warningArea")
        assert page.is_disabled("#copyBtn")
        for idx in range(1, 12):
            click(page, idx, 0)
        click(page, 13, 0)
        assert text(page, "#screenCount") == "2"
        assert text(page, "#screenPill") == POSITIVE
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
        assert text(page, "#screenPill") == NOT_MET
        assert text(page, "#screenCount") == "1"
        click(page, 12, 3)
        assert page.is_disabled("#copyBtn")
        assert text(page, "#screenCount") == "—"
        assert_no_verdict(page)


def test_bfcrs_urgent_findings():
    with open_tool("bfcrs_calculator.html") as page:
        check_urgent(page, [None] * 23)
        # 項目1–14が途中でも、入力した時点で注意が出る
        click(page, 1, 3)
        check_urgent(page, [None, 3] + [None] * 21)
        assert_no_verdict(page)
        page.locator("#resetBtn").click()
        scores = enter_zeros(page)
        # 該当項目の全段階を1項目ずつ。スクリーニングの基準を満たさなくても注意は出る
        for n in URGENT_FROM:
            for v in (1, 2, 3, 0):
                click(page, n - 1, v); scores[n - 1] = v
                check(page, scores)
                assert text(page, "#screenPill") == NOT_MET
                assert ("優先評価" in text(page, "#summaryBox")) == (v >= URGENT_FROM[n])
        # 14項目だけの記録にも、項目15以降の注意所見は反映する（点数は載せない）
        page.locator("#resetBtn").click()
        for idx in range(14):
            click(page, idx, 0)
        click(page, 22, 2)
        summary = text(page, "#summaryBox")
        assert summary.startswith("【優先評価・全入力からの注意】自律神経異常があります")
        assert "BFCSI スクリーニング14項目のみ" in summary
        assert "（Autonomic Abnormality）" not in summary and "総得点" not in summary
        # 過去の期間の評価なら、現在の状態の再確認を先に促す
        again = "評価期間内の所見です。現在の状態を直ちに再確認"
        assert again not in summary
        for hours in ("8", "12", "24"):
            page.select_option("#assessmentPeriod", hours)
            assert text(page, "#urgent26").startswith(again)
            assert text(page, "#summaryBox").startswith("【優先評価・全入力からの注意】" + again)


def test_bfcrs_copy_clear_and_reset():
    with open_tool("bfcrs_calculator.html") as page:
        page.select_option("#assessmentPeriod", "24")
        enter_zeros(page)
        assert text(page, "#totalScore") == "0"
        assert text(page, "#screenPill") == NOT_MET
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        saved = page.evaluate("window.lastCopy")
        assert "24時間" in saved and "0 / 69" in saved
        assert "通常の陽性条件を満たしません（緊急性は別に評価）" in saved
        assert "スクリーニングだけで診断や除外はできません" in saved
        assert "優先評価" not in saved
        assert "コピーしました" in text(page, "#copyStatus")
        last = page.locator('.seg[data-idx="22"] [data-val="0"]')
        last.press("Space")
        assert last.get_attribute("aria-pressed") == "false"
        assert not text(page, "#copyStatus")
        assert text(page, "#totalScore") == "—"
        assert text(page, "#screenPill") == NOT_MET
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
        assert_no_verdict(page)


if __name__ == "__main__":
    test_bfcrs_item_options_match_original()
    test_bfcrs_screening_and_total()
    test_bfcrs_random_states()
    test_bfcrs_incomplete_and_screen_only()
    test_bfcrs_urgent_findings()
    test_bfcrs_copy_clear_and_reset()
    print("PASS: BFCRS")

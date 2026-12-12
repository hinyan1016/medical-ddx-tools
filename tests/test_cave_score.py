"""cave_score.html を CAVE スコア原著と照合する。

原典: Haapaniemi E, et al. The CAVE score for predicting late seizures after
intracerebral hemorrhage. Stroke 2014;45:1971-6.
皮質進展・65歳未満・血腫量>10 mL・発症7日以内の早期発作が各1点（0–4点）。
点数別の遅発発作リスク（導出コホート）：0.6%, 3.6%, 9.8%, 34.8%, 46.2%。
血腫量の ABC/2 法: Kothari RU, et al. Stroke 1996;27:1304-5.
"""
from __future__ import annotations

import itertools

from calc_browser import fill, int_text, open_tool, text

RISK = ["0.6", "3.6", "9.8", "34.8", "46.2"]


def click(page, idx, val):
    page.locator(f'#itemBody .seg[data-idx="{idx}"] button[data-val="{val}"]').click()


def test_cave_all_16_combinations():
    with open_tool("cave_score.html") as page:
        assert text(page, "#totalScore") == "—"
        for combo in itertools.product((0, 1), repeat=4):
            for idx, val in enumerate(combo):
                click(page, idx, val)
            total = sum(combo)
            assert int_text(page, "#totalScore") == total, combo
            assert f"{RISK[total]}%" in text(page, "#riskPill"), (combo, text(page, "#riskPill"))
            assert f"合計：{total} / 4 点" in text(page, "#summaryBox")


def test_cave_incomplete_is_not_scored():
    with open_tool("cave_score.html") as page:
        for idx in range(3):
            click(page, idx, 1)
        assert text(page, "#totalScore") == "—"
        assert "あと1項目" in text(page, "#riskPill")
        page.locator("#resetBtn").click()
        assert text(page, "#totalScore") == "—"


def test_cave_abc2_helper():
    """ABC/2：A×B×C÷2。10 mL ちょうどは「>10 mL」に当たらない。"""
    with open_tool("cave_score.html") as page:
        page.locator("details.helper summary").click()
        for a, b, c, volume, v_point in ((3, 2, 4, 12.0, 1), (2, 2, 5, 10.0, 0), (2.5, 2, 4.2, 10.5, 1), (1, 1, 1, 0.5, 0)):
            fill(page, "#abcA", a)
            fill(page, "#abcB", b)
            fill(page, "#abcC", c)
            assert f"推定血腫量 {volume:.1f} mL" in text(page, "#abcResult"), (a, b, c)
            page.locator("#abcApply").click()
            assert text(page, "#b_2") == f"{v_point} 点", (a, b, c)
        fill(page, "#abcC", "")
        assert page.locator("#abcApply").is_disabled()


def enter_abc(page, a, b, c):
    page.locator("details.helper summary").click()
    for key, value in zip("ABC", (a, b, c)):
        fill(page, "#abc" + key, value)


def test_cave_volume_boundary_and_invalid_values():
    with open_tool("cave_score.html") as page:
        enter_abc(page, 3.1, 1.9, 3.4)
        assert "10.013 mL" in text(page, "#abcResult")
        page.click("#abcApply")
        assert text(page, "#b_2") == "1 点"
        for value in ("", "0", "-1", "1e1", "1e308", "100", "2.5001"):
            fill(page, "#abcC", value)
            assert page.is_disabled("#abcApply")
            assert "V＝" not in text(page, "#abcResult")
        fill(page, "#abcA", 4)
        fill(page, "#abcB", 2)
        for value, display, score in [(2.499, "9.996", 0), (2.5, "10.0", 0), (2.501, "10.004", 1)]:
            fill(page, "#abcC", value)
            assert f"{display} mL" in text(page, "#abcResult")
            page.click("#abcApply")
            assert text(page, "#b_2") == f"{score} 点"


def test_cave_volume_change_requires_reapplication():
    with open_tool("cave_score.html") as page:
        for idx in (0, 1, 3):
            click(page, idx, 1)
        enter_abc(page, 3, 2, 4)
        page.click("#abcApply")
        assert int_text(page, "#totalScore") == 4
        assert "12.0 mL" in text(page, "#summaryBox")
        fill(page, "#abcC", 2)
        assert text(page, "#b_2") == "未入力"
        assert page.is_disabled("#copyBtn")
        assert text(page, "#totalScore") == "—"
        assert "46.2%" not in text(page, "#summaryBox")
        assert page.locator("#riskBody .current").count() == 0
        page.click("#abcApply")
        assert int_text(page, "#totalScore") == 3
        assert "6.0 mL" in text(page, "#summaryBox")
        click(page, 2, 1)
        fill(page, "#abcC", "")
        assert int_text(page, "#totalScore") == 4
        assert "6.0 mL" not in text(page, "#summaryBox")
        assert "手動" in text(page, "#summaryBox")


def test_cave_clear_copy_reset():
    with open_tool("cave_score.html") as page:
        assert page.is_disabled("#copyBtn")
        for idx in range(4):
            click(page, idx, 0)
        assert "追跡期間中" in text(page, "#riskPill")
        assert "AHA/ASA" in text(page, "#summaryBox")
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert "0.6%" in page.evaluate("window.lastCopy")
        page.evaluate("ICSCopy.setMode('brief')")
        assert "追跡期間中" in text(page, "#summaryBox")
        assert "継続判断" in text(page, "#summaryBox")
        assert "AHA/ASA" not in text(page, "#summaryBox")
        assert text(page, "#copyStatus") == ""
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error('blocked')};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click('[data-clear-item="3"]')
        assert "早期発作" in text(page, "#riskPill")
        assert page.is_disabled("#copyBtn")
        assert page.locator('#itemBody [aria-pressed="true"]').count() == 3
        enter_abc(page, 3, 2, 4)
        page.click("#abcApply")
        page.click("#resetBtn")
        assert page.is_disabled("#abcApply")
        assert page.input_value("#abcA") == ""
        assert "12.0 mL" not in text(page, "#summaryBox")
        assert page.locator('#itemBody [aria-pressed="true"]').count() == 0


if __name__ == "__main__":
    test_cave_all_16_combinations()
    test_cave_incomplete_is_not_scored()
    test_cave_abc2_helper()
    test_cave_volume_boundary_and_invalid_values()
    test_cave_volume_change_requires_reapplication()
    test_cave_clear_copy_reset()
    print("PASS: CAVE score")

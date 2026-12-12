"""select_score.html を SeLECT / SeLECT 2.0 の原著配点と照合する。

原典:
- SeLECT: Galovic M, et al. Lancet Neurol 2018;17:143-52.
  重症度（NIHSS ≤3: 0, 4–10: 1, ≥11: 2）、大血管アテローム硬化 1、早期発作 3、
  皮質病変 2、MCA 領域 1。0–9点。
- SeLECT 2.0: Sinka L, et al. JAMA Neurol 2023;80:605-13.
  早期発作を「短い発作 3／てんかん重積状態 7」に分けた。0–13点。
  2026-12-13に表3の配点・図2の予測値と95%信頼区間を確認。
- 若年成人での検証はVerburgt 2025（PMID 40227717、図3）、早期発作がある場合の
  過小評価はSchubert 2025（PMID 40270248、図3と考察）を参照。
"""
from __future__ import annotations

import itertools

from calc_browser import int_text, open_tool, text

# 項目ごとの選択肢（data-opt の順）→ (SeLECT 2.0 の点, 旧 SeLECT の点)
OPTIONS = [
    [(0, 0), (1, 1), (2, 2)],   # S: NIHSS ≤3 / 4–10 / ≥11
    [(0, 0), (1, 1)],           # L
    [(0, 0), (3, 3), (7, 3)],   # E: なし / 短い発作 / 重積
    [(0, 0), (2, 2)],           # C
    [(0, 0), (1, 1)],           # T
]


def click(page, idx, opt):
    page.locator(f'#itemBody .seg[data-idx="{idx}"] button[data-opt="{opt}"]').click()


def test_select_all_72_combinations():
    with open_tool("select_score.html") as page:
        assert text(page, "#totalScore") == "—"
        prev = [None] * 5
        for combo in itertools.product(*[range(len(o)) for o in OPTIONS]):
            for idx, opt in enumerate(combo):
                if prev[idx] != opt:
                    click(page, idx, opt)
            prev = list(combo)
            v2 = sum(OPTIONS[i][o][0] for i, o in enumerate(combo))
            v1 = sum(OPTIONS[i][o][1] for i, o in enumerate(combo))
            assert int_text(page, "#totalScore") == v2, combo
            assert f"{v1} / 9 点" in text(page, "#origScore"), combo
            status_epilepticus = combo[2] == 2
            assert ("てんかん重積状態だった場合" in text(page, "#warningArea")) == status_epilepticus
        # 最大値
        assert v2 == 13 and v1 == 9


def test_select_incomplete_is_not_scored():
    with open_tool("select_score.html") as page:
        for idx in range(4):
            click(page, idx, 1)
        assert text(page, "#totalScore") == "—"
        assert "あと1項目" in text(page, "#riskPill")


# Sinka et al. (2023), Figure 2B/Cを原図から照合。各列は予測値、95%信頼区間の下限・上限（%）。
FIGURE2 = [
    ((0.6, 0.4, 0.8), (2, 1, 3)),
    ((1, 1, 1), (3, 2, 4)),
    ((2, 1, 2), (5, 4, 6)),
    ((2, 2, 3), (8, 6, 9)),
    ((4, 3, 4), (12, 10, 14)),
    ((6, 5, 7), (18, 15, 21)),
    ((9, 8, 11), (27, 23, 31)),
    ((14, 12, 17), (39, 32, 46)),
    ((22, 17, 26), (55, 44, 63)),
    ((32, 24, 40), (72, 58, 81)),
    ((46, 34, 56), (86, 73, 93)),
    ((62, 45, 74), (96, 85, 99)),
    ((79, 58, 89), (99, 94, 100)),
    ((91, 72, 97), (100, 98, 100)),
]


def test_figure2_and_result():
    with open_tool("select_score.html") as page:
        rows = page.locator("#riskBody tr")
        assert rows.count() == 14
        for score, pair in enumerate(FIGURE2):
            for col, (risk, lo, hi) in enumerate(pair, start=1):
                cell = rows.nth(score).locator("td").nth(col).text_content()
                assert cell == f"{risk}%({lo}–{hi})"
        for idx, opt in enumerate([1, 0, 2, 1, 0]):
            click(page, idx, opt)
        assert int_text(page, "#totalScore") == 10
        assert "6 / 9 点" in text(page, "#origScore")
        assert "46%" in text(page, "#riskPill")
        assert "86%" in text(page, "#riskPill")
        assert "73–93%" in text(page, "#riskPill")
        assert "過小評価" in text(page, "#warningArea")
        assert "出典：" in text(page, "#summaryBox")
        assert "Schubert 2025" in text(page, "#summaryBox")
        assert page.locator('#riskPill .estimate').evaluate_all(
            'nodes => nodes.length === 2 && nodes[0].offsetTop === nodes[1].offsetTop'
        )
        page.evaluate("ICSCopy.setMode('brief')")
        assert "過小評価" in text(page, "#summaryBox")
        assert "出典：" not in text(page, "#summaryBox")
        assert "Schubert 2025" not in text(page, "#summaryBox")


def test_clear_one_and_copy():
    with open_tool("select_score.html") as page:
        assert page.is_disabled("#copyBtn")
        for idx, opt in enumerate([2, 1, 2, 1, 1]):
            click(page, idx, opt)
        assert "100%" in text(page, "#riskPill")
        assert "必ず" in text(page, "#summaryBox")
        assert "98–100%" in text(page, "#summaryBox")
        page.click('[data-clear-item="2"]')
        assert page.is_disabled("#copyBtn")
        assert text(page, "#totalScore") == "—"
        assert "早期発作" in text(page, "#riskPill")
        assert page.locator("#riskBody .current").count() == 0
        assert page.locator('#itemBody [aria-pressed="true"]').count() == 4
        click(page, 2, 0)
        assert int_text(page, "#totalScore") == 6
        assert "過小評価" not in text(page, "#summaryBox")
        assert "100%" not in text(page, "#summaryBox")
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert page.evaluate("window.lastCopy") == text(page, "#summaryBox").replace("–", "-").replace("〜", "-")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error('blocked')};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click("#resetBtn")
        assert page.is_disabled("#copyBtn")
        assert text(page, "#copyStatus") == ""
        assert page.locator('#itemBody [aria-pressed="true"]').count() == 0


if __name__ == "__main__":
    test_select_all_72_combinations()
    test_select_incomplete_is_not_scored()
    test_figure2_and_result()
    test_clear_one_and_copy()
    print("PASS: SeLECT 2.0 score, risk and copy")

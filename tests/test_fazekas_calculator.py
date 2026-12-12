"""fazekas_calculator.html の合計点と区分を原典と照合する。

原典:
- Fazekas F, et al. AJR 1987;149:351-6.  PVH 0–3、DWMH 0–3、合計0–6点。
- Chan M, et al. Radiat Oncol 2020;15:271.
  治療前 Fazekas 合計 0–2点（白質病変なし〜疑わしい）と 3–6点（確実な白質病変）で比較。
  6/6点の3例は全例が WBRT 後に CTCAE Grade 3 の認知毒性。
- LADIS: Inzitari D, et al. BMJ 2009;339:b2477.  病変径や融合を含む基準。DWMH単独で分類しない。
"""
from __future__ import annotations

import itertools

from calc_browser import int_text, open_tool, text


def click(page, kind, grade):
    page.locator(f'.grade-btn[data-kind="{kind}"][data-grade="{grade}"]').click()


def rt_keyword(total):
    if total == 6:
        return "6/6点"
    return "3〜6点区分" if total >= 3 else "0〜2点区分"


def test_fazekas_total_and_rt_band():
    with open_tool("fazekas_calculator.html") as page:
        scene(page, "pre_rt")
        page.check("#chkWbrt")
        for pvh, dwmh in itertools.product(range(4), repeat=2):
            click(page, "pvh", pvh)
            click(page, "dwmh", dwmh)
            total = pvh + dwmh
            assert int_text(page, "#totalScore") == total, (pvh, dwmh)
            assert rt_keyword(total) in text(page, "#rtRiskPill"), (pvh, dwmh, text(page, "#rtRiskPill"))


def scene(page, value):
    page.click(f'#segScene [data-val="{value}"]')


def test_general_morphology_and_record():
    with open_tool("fazekas_calculator.html") as page:
        for pvh, dwmh in itertools.product(range(4), repeat=2):
            click(page, "pvh", pvh)
            click(page, "dwmh", dwmh)
            assert int_text(page, "#totalScore") == pvh + dwmh
            assert ["なし", "点状", "癒合", "融合"][dwmh] in text(page, "#metricDwmhSub")
            assert not page.is_visible("#rtRiskPill")
            for mode in ("brief", "full"):
                page.evaluate("m => ICSCopy.setMode(m)", mode)
                summary = text(page, "#summaryBox")
                assert f"PVH {pvh} + DWMH {dwmh}" in summary
                for claim in ("WBRT", "LADIS", "照射前", "60歳未満", "特記なし", "浮腫を除外", "組織学的"):
                    assert claim not in summary


def test_pending_zero_clear_and_copy():
    with open_tool("fazekas_calculator.html") as page:
        assert text(page, "#totalScore") == "—"
        assert page.is_disabled("#copyBtn") and page.is_disabled("#printBtn")
        page.locator('[data-kind="pvh"][data-grade="0"]').press("Enter")
        assert page.evaluate("document.activeElement.dataset.kind") == "pvh"
        assert "DWMH" in text(page, "#subFormula")
        assert page.is_disabled("#copyBtn")
        click(page, "dwmh", 0)
        assert int_text(page, "#totalScore") == 0
        assert page.is_enabled("#printBtn")
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert "PVH 0 + DWMH 0" in page.evaluate("window.lastCopy")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click("#clearPvh")
        assert text(page, "#totalScore") == "—"
        assert not text(page, "#copyStatus")
        assert "PVH 0" not in text(page, "#summaryBox")
        assert page.is_disabled("#copyBtn")
        assert page.locator('.grade-btn[aria-pressed="true"]').count() == 1


def test_wbrt_context_and_presets():
    with open_tool("fazekas_calculator.html") as page:
        click(page, "pvh", 3)
        click(page, "dwmh", 3)
        scene(page, "pre_rt")
        assert not page.is_visible("#rtRiskPill")
        page.check("#chkWbrt")
        assert "3例" in text(page, "#metricRtSub")
        assert "相対的禁忌水準" not in text(page, "#summaryBox")
        assert "年齢" in text(page, "#alertArea")
        page.check("#chkSmoking")
        scene(page, "followup_rt")
        assert not page.is_visible("#rtRiskPill")
        assert "Chan" not in text(page, "#summaryBox")
        page.select_option("#basePvh", "2")
        page.locator(".preset-btn").first.click()
        assert not page.is_checked("#chkSmoking")
        assert page.input_value("#basePvh") == "none"
        assert "入力例" in text(page, "#summaryBox")
        page.click("#endSample")
        assert "入力例" not in text(page, "#summaryBox")
        assert page.is_disabled("#copyBtn")


def test_followup_deltas():
    with open_tool("fazekas_calculator.html") as page:
        scene(page, "followup_rt")
        click(page, "pvh", 1)
        click(page, "dwmh", 3)
        page.select_option("#basePvh", "1")
        assert "ΔPVH 0" in text(page, "#summaryBox")
        assert "ΔDWMH" not in text(page, "#summaryBox")
        assert "合計の変化" not in text(page, "#summaryBox")
        page.select_option("#baseDwmh", "1")
        assert "合計の変化 +2" in text(page, "#summaryBox")
        assert "ΔDWMH +2" in text(page, "#summaryBox")
        assert "PVHの上昇はありません" in text(page, "#alertArea")
        click(page, "pvh", 2)
        click(page, "dwmh", 0)
        assert "合計の変化 0" in text(page, "#summaryBox")
        assert "ΔPVH +1" in text(page, "#summaryBox")
        assert "PVHが上昇" in text(page, "#alertArea")
        scene(page, "general")
        assert "ΔPVH" not in text(page, "#summaryBox")
        assert page.input_value("#basePvh") == "none"


def test_followup_all_baselines():
    # 4 × 4 current grades, with 5 × 5 baseline states including missing data.
    with open_tool("fazekas_calculator.html") as page:
        scene(page, "followup_rt")
        page.check("#chkWbrt")
        entries = page.evaluate("""() => {
            const rows = [];
            const select = (id, value) => {
                const el = document.getElementById(id);
                el.value = value;
                el.dispatchEvent(new Event("change"));
            };
            const grades = [0, 1, 2, 3];
            const prior = ["none", ...grades];
            for (const p of grades) for (const d of grades) {
                document.querySelector('[data-kind="pvh"][data-grade="' + p + '"]').click();
                document.querySelector('[data-kind="dwmh"][data-grade="' + d + '"]').click();
                for (const bp of prior) for (const bd of prior) {
                    select("basePvh", bp);
                    select("baseDwmh", bd);
                    rows.push([p, d, bp, bd, document.querySelector("#summaryBox").textContent,
                               document.querySelector("#alertArea").textContent]);
                }
            }
            return rows;
        }""")
        assert len(entries) == 400
        for p, d, bp, bd, summary, alerts in entries:
            assert f"合計 {p + d} / 6 点" in summary
            assert "Chan" not in summary
            assert ("PVHが上昇" in alerts) == (bp != "none" and p > bp)
            for label, current, baseline in [("ΔPVH", p, bp), ("ΔDWMH", d, bd)]:
                if baseline == "none":
                    assert label not in summary
                else:
                    delta = current - baseline
                    assert f"{label} {delta:+d}".replace("+0", "0") in summary
            if bp == "none" or bd == "none":
                assert "合計の変化" not in summary
            else:
                delta = p + d - bp - bd
                assert f"合計の変化 {delta:+d} 点".replace("+0", "0") in summary


if __name__ == "__main__":
    test_fazekas_total_and_rt_band()
    test_general_morphology_and_record()
    test_pending_zero_clear_and_copy()
    test_wbrt_context_and_presets()
    test_followup_deltas()
    test_followup_all_baselines()
    print("PASS: Fazekas")

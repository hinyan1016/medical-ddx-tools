"""news2_calculator.html の配点を RCP NEWS2（2017）の採点表と照合する。

原典: Royal College of Physicians. National Early Warning Score (NEWS) 2, 2017.
2026-12-13にRCP報告書の推奨1・2（対象）、25〜27（Scale 2）、Chart 1（配点）、
Chart 2（リスク区分）・Chart 4（観察頻度・対応）を確認。合計の上限はChart 1から
呼吸数3 + SpO2 3 + 酸素2 + 収縮期血圧3 + 脈拍3 + 意識3 + 体温3（35.0℃以下） = 20点。
体温39.1℃以上は2点なので、ほかの項目がすべて最高点なら合計19点。
https://www.rcp.ac.uk/media/a4ibkkbf/news2-final-report_0_0.pdf
https://www.rcp.ac.uk/media/alxev00t/news2-chart-1_the-news-scoring-system_0_0.pdf
院内の起動基準は日本集中治療医学会RRS運用指針（2025、起動基準の節）を参照。
https://www.jsicm.org/publication/pdf/JSICM_RRS_20250315.pdf
既存引用の書誌照合は pubmed_verify.py --file news2_calculator.html で1件確認。
Smith 2013は旧NEWSの資料で、NEWS2の配点には使用しない。
"""
from __future__ import annotations

from calc_browser import fill, int_text, open_tool, text


def seg_click(page, seg_id, value):
    """選択肢（ラジオボタン）を、利用者と同じくラベルを押して選ぶ。"""
    page.locator(f'#{seg_id} label:has(input[value="{value}"])').click()


# ---- RCP NEWS2 Chart 1 をそのまま書き下した参照実装 ----

def ref_resp(v):
    if v <= 8: return 3
    if v <= 11: return 1
    if v <= 20: return 0
    if v <= 24: return 2
    return 3


def ref_spo2_scale1(v):
    if v <= 91: return 3
    if v <= 93: return 2
    if v <= 95: return 1
    return 0


def ref_spo2_scale2(v, on_o2):
    if v <= 83: return 3
    if v <= 85: return 2
    if v <= 87: return 1
    if v <= 92: return 0
    if not on_o2: return 0          # ≥93 on air
    if v <= 94: return 1
    if v <= 96: return 2
    return 3


def ref_sbp(v):
    if v <= 90: return 3
    if v <= 100: return 2
    if v <= 110: return 1
    if v <= 219: return 0
    return 3


def ref_hr(v):
    if v <= 40: return 3
    if v <= 50: return 1
    if v <= 90: return 0
    if v <= 110: return 1
    if v <= 130: return 2
    return 3


def ref_temp(v):
    if v <= 35.0: return 3
    if v <= 36.0: return 1
    if v <= 38.0: return 0
    if v <= 39.0: return 1
    return 2


NORMAL = dict(resp=16, spo2=98, sbp=120, hr=70, temp=37.0)


def set_vitals(page, **v):
    seg_click(page, "segO2", "air")
    seg_click(page, "segAcvpu", "A")
    for key in ("resp", "spo2", "sbp", "hr", "temp"):
        fill(page, "#" + key, v[key])


def test_news2_chart_boundaries():
    with open_tool("news2_calculator.html") as page:
        set_vitals(page, **NORMAL)
        assert int_text(page, "#totalScore") == 0
        assert "低リスク（0）" in text(page, "#riskPill")

        sweeps = {
            "resp": ([8, 9, 11, 12, 20, 21, 24, 25], ref_resp),
            "spo2": ([91, 92, 93, 94, 95, 96], ref_spo2_scale1),
            "sbp": ([90, 91, 100, 101, 110, 111, 219, 220], ref_sbp),
            "hr": ([40, 41, 50, 51, 90, 91, 110, 111, 130, 131], ref_hr),
            "temp": ([35.0, 35.1, 36.0, 36.1, 38.0, 38.1, 39.0, 39.1], ref_temp),
        }
        for key, (values, ref) in sweeps.items():
            for v in values:
                set_vitals(page, **dict(NORMAL, **{key: v}))
                got = int_text(page, "#totalScore")
                assert got == ref(v), f"{key}={v}: expected {ref(v)}, got {got}"
            set_vitals(page, **NORMAL)

        # 意識：Alert 以外（新たな混乱を含む）は3点
        for level, pts in (("A", 0), ("C", 3), ("V", 3), ("P", 3), ("U", 3)):
            seg_click(page, "segAcvpu", level)
            assert int_text(page, "#totalScore") == pts, level
        seg_click(page, "segAcvpu", "A")

        # 酸素投与は2点（Scale 1）
        seg_click(page, "segO2", "o2")
        assert int_text(page, "#totalScore") == 2
        seg_click(page, "segO2", "air")


def test_news2_spo2_scale2():
    with open_tool("news2_calculator.html") as page:
        set_vitals(page, **NORMAL)
        seg_click(page, "segScale", "2")
        page.check("#scaleConfirmed")
        for on_o2 in (False, True):
            seg_click(page, "segO2", "o2" if on_o2 else "air")
            for v in (83, 84, 85, 86, 87, 88, 92, 93, 94, 95, 96, 97, 100):
                fill(page, "#spo2", v)
                expected = ref_spo2_scale2(v, on_o2) + (2 if on_o2 else 0)
                got = int_text(page, "#totalScore")
                assert got == expected, f"scale2 spo2={v} o2={on_o2}: expected {expected}, got {got}"


def test_news2_risk_bands():
    """RCP の臨床リスク区分：0–4 低、単項目3点は低〜中、5–6 中、7以上 高。"""
    with open_tool("news2_calculator.html") as page:
        cases = [
            # (vitals, expected total, pill keyword)
            (dict(NORMAL, resp=22), 2, "低リスク（1〜4）"),
            (dict(NORMAL, resp=22, hr=105, temp=38.5), 4, "低リスク（1〜4）"),
            (dict(NORMAL, resp=26), 3, "単項目3点"),
            (dict(NORMAL, resp=22, hr=115, temp=38.5), 5, "中リスク"),
            (dict(NORMAL, resp=22, hr=115, temp=39.5), 6, "中リスク"),
            (dict(NORMAL, resp=26, hr=115, temp=39.5), 7, "高リスク"),
            (dict(NORMAL, resp=26, hr=115, temp=39.5, sbp=85), 10, "高リスク"),
        ]
        for vitals, total, keyword in cases:
            set_vitals(page, **vitals)
            assert int_text(page, "#totalScore") == total, vitals
            assert keyword in text(page, "#riskPill"), (vitals, text(page, "#riskPill"))
        # 入力が欠けたら合計・判定・記録を保留する
        fill(page, "#resp", "")
        assert_pending(page)
        assert "未入力" in text(page, "#riskPill")


def assert_pending(page):
    assert text(page, "#totalScore") == "—"
    assert page.locator("#copyBtn").is_disabled()
    assert "NEWS2 合計" not in text(page, "#summaryBox")
    assert page.locator("#escTable tr.current").count() == 0


def test_blank_and_missing_choices():
    with open_tool("news2_calculator.html") as page:
        assert_pending(page)
        assert not page.locator("input[type=number]").evaluate_all("els=>els.some(e=>e.value)")
        assert page.locator("#segO2 input:checked, #segAcvpu input:checked").count() == 0
        for key, value in NORMAL.items():
            fill(page, "#" + key, value)
        assert_pending(page)
        seg_click(page, "segO2", "air")
        assert_pending(page)
        seg_click(page, "segAcvpu", "A")
        assert int_text(page, "#totalScore") == 0
        seg_click(page, "segScale", "2")
        assert_pending(page)
        assert "確認" in text(page, "#warningArea")
        page.check("#scaleConfirmed")
        assert int_text(page, "#totalScore") == 0
        seg_click(page, "segScale", "1")
        seg_click(page, "segScale", "2")
        assert_pending(page)
        page.check("#scaleConfirmed")
        page.click("#resetNews")
        assert int_text(page, "#totalScore") == 0  # 画面内の確認に答えるまでは消えない
        page.click("#resetYes")
        assert_pending(page)
        assert not page.is_checked("#scaleConfirmed")
        assert page.locator("#segScale input:checked").get_attribute("value") == "1"


def test_invalid_input_and_partial_warning():
    with open_tool("news2_calculator.html") as page:
        set_vitals(page, **NORMAL)
        for key, value in [("spo2", 101), ("sbp", -1), ("resp", 9.5),
                           ("hr", 251), ("temp", 38.01), ("hr", "1e2")]:
            fill(page, "#" + key, value)
            assert_pending(page)
            assert page.get_attribute("#" + key, "aria-invalid") == "true"
            assert text(page, "#b_" + key) == "— 点"
            fill(page, "#" + key, NORMAL[key])
            assert int_text(page, "#totalScore") == 0
        fill(page, "#resp", 8)
        fill(page, "#hr", "")
        assert_pending(page)
        assert "呼吸数" in text(page, "#warningArea .red")
        assert "脈拍" in text(page, "#warningArea")


def test_partial_score_and_scale_2_requirements():
    with open_tool("news2_calculator.html") as page:
        fill(page, "#spo2", 98)
        seg_click(page, "segScale", "2")
        page.check("#scaleConfirmed")
        assert text(page, "#b_spo2") == "— 点"
        seg_click(page, "segO2", "o2")
        assert text(page, "#b_spo2") == "3 点"
        assert_pending(page)
        assert "5点以上" in text(page, "#warningArea")
        fill(page, "#resp", 22)
        assert "7点以上" in text(page, "#warningArea")
        page.uncheck("#scaleConfirmed")
        assert text(page, "#b_spo2") == "— 点"
        assert "7点以上" not in text(page, "#warningArea")
        assert_pending(page)


def test_max_score_and_copy():
    with open_tool("news2_calculator.html") as page:
        set_vitals(page, resp=25, spo2=89, sbp=90, hr=131, temp=39.1)
        seg_click(page, "segO2", "o2")
        seg_click(page, "segAcvpu", "C")
        for temp, points, total in [(39.1, 2, 19), (35.0, 3, 20)]:
            fill(page, "#temp", temp)
            assert text(page, "#b_temp") == f"{points} 点"
            assert int_text(page, "#totalScore") == total
            assert f"{total} / 20 点" in text(page, "#summaryBox")
            assert text(page, ".result-hero .value") == f"{total} / 20 点"
            assert "高リスク" in text(page, "#riskPill")
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async value => {window.savedText=value}
        },configurable:true})""")
        page.click("#copyBtn")
        assert page.evaluate("window.savedText") == text(page, "#summaryBox")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error('blocked')};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        fill(page, "#hr", "")
        assert_pending(page)
        assert not text(page, "#copyStatus")


if __name__ == "__main__":
    test_news2_chart_boundaries()
    test_news2_spo2_scale2()
    test_news2_risk_bands()
    test_blank_and_missing_choices()
    test_invalid_input_and_partial_warning()
    test_partial_score_and_scale_2_requirements()
    test_max_score_and_copy()
    print("PASS: NEWS2 scoring, input validation, reset and copy")

"""栄養系2ツール（GLIM 低栄養診断・リフィーディング症候群リスク）を原典と照合する。

原典:
- GLIM: Cederholm T, et al. Clin Nutr 2019;38:1-9.
  表現型（体重減少・低BMI・筋肉量減少）1つ以上 ＋ 病因（摂取量減少/吸収不良・疾患負荷/炎症）1つ以上で低栄養。
  体重減少 6か月以内>10% / 6か月超>20%、施設の低BMI・筋肉量の重度基準のいずれかでステージ2。
  GLIM 5-year update (Jensen 2025) と JSPEN「重症度判定に関するQ＆A」を参照。
  アジア人の低BMI: 70歳未満 <18.5、70歳以上 <20 kg/m2。
- NICE CG32（2006, 2017更新）Box 1 / 1.4.8:
  高リスク＝大基準（BMI<16、3–6か月で>15%の体重減少、摂取ほぼ無し>10日、投与前の K/P/Mg 低値）1つ以上、
  または小基準（BMI<18.5、>10%の体重減少、摂取ほぼ無し>5日、アルコール多飲・該当薬剤）2つ以上。
  開始量は最大 10 kcal/kg/日、極端な例（BMI<14 または摂取ほぼ無し>15日）は 5 kcal/kg/日。
  補充: K 2–4、P 0.3–0.6、Mg 静注0.2・経口0.4 mmol/kg/日。
- ASPEN 2020: da Silva JSV, et al. Nutr Clin Pract 2020;35:178-95.
  栄養再開5日以内に P・K・Mg のいずれかが 10–20%低下＝軽症、20–30%＝中等症、>30% または臓器障害＝重症。
"""
from __future__ import annotations

from calc_browser import fill, open_tool, seg_click, text


# ---------------- GLIM ----------------

def glim_ref(age, bmi, wl, mus, intake, dis):
    low_bmi = bmi < (20 if age >= 70 else 18.5)
    pheno = (wl != "none") + low_bmi + (mus != "none")
    etio = intake + dis
    if pheno >= 1 and etio >= 1:
        if wl == "sev" or mus == "sev":
            return True, "重度"
        return True, "保留" if low_bmi else "中等度"
    return False, None


GLIM_CASES = [
    # age, BMI, 体重減少, 筋肉量, 摂取減少, 疾患負荷
    (75, 19.9, "none", "none", True, False),    # 70歳以上は BMI<20 で表現型
    (75, 20.0, "none", "none", True, False),    # 20.0 は該当しない
    (69, 19.9, "none", "none", True, False),    # 70歳未満は BMI<18.5
    (69, 18.4, "none", "none", False, True),
    (69, 18.5, "none", "none", False, True),
    (50, 22.0, "mod", "none", False, False),    # 表現型のみ → 診断しない
    (50, 17.0, "sev", "mild", False, False),
    (50, 22.0, "none", "none", True, True),     # 病因のみ → 診断しない
    (50, 22.0, "mod", "none", True, False),     # 中等度
    (80, 22.0, "sev", "none", False, True),     # 重度（体重減少で判定）
    (80, 17.0, "mod", "sev", True, True),       # 施設基準で筋肉量が重度
]


def test_glim_diagnosis_and_severity():
    with open_tool("glim_nutrition.html") as page:
        seg_click(page, "segScreen", "risk")
        seg_click(page, "segBmiMode", "direct")
        for age, bmi, wl, mus, intake, dis in GLIM_CASES:
            fill(page, "#age", age)
            fill(page, "#bmiVal", bmi)
            seg_click(page, "segWL", wl)
            seg_click(page, "segMus", mus)
            seg_click(page, "segIntake", "yes" if intake else "no")
            seg_click(page, "segDis", "yes" if dis else "no")
            diagnosed, severity = glim_ref(age, bmi, wl, mus, intake, dis)
            result = text(page, "#resultValue")
            case = (age, bmi, wl, mus, intake, dis)
            if diagnosed:
                assert "GLIM基準を満たす" in result, (case, result)
                assert severity in text(page, "#severityPill"), (case, text(page, "#severityPill"))
            else:
                assert "満たしません" in result, (case, result)


def test_glim_bmi_from_height_weight():
    with open_tool("glim_nutrition.html") as page:
        seg_click(page, "segScreen", "risk")
        seg_click(page, "segWL", "none")
        seg_click(page, "segMus", "none")
        seg_click(page, "segDis", "no")
        seg_click(page, "segBmiMode", "hw")
        seg_click(page, "segIntake", "yes")
        fill(page, "#age", 75)
        # 160 cm・51 kg → 19.9（70歳以上で該当）、52 kg → 20.3（非該当）
        for weight, bmi, hit in ((51, "19.9", True), (52, "20.3", False)):
            fill(page, "#height", 160)
            fill(page, "#weight", weight)
            assert f"BMI {bmi}" in text(page, "#bmiReadout")
            assert ("GLIM基準を満たす" in text(page, "#resultValue")) == hit, weight


def test_glim_partial_and_screening():
    with open_tool("glim_nutrition.html") as page:
        assert page.is_disabled("#copyBtn")
        assert not page.input_value("#age")
        assert "満たしません" not in text(page, "#resultValue")
        seg_click(page, "segWL", "mod")
        seg_click(page, "segIntake", "yes")
        assert "スクリーニング" in text(page, "#resultValue")
        assert page.is_disabled("#copyBtn")
        seg_click(page, "segScreen", "risk")
        assert "GLIM基準を満たす" in text(page, "#resultValue")
        assert "保留" in text(page, "#severityPill")
        assert "未評価" in text(page, "#summaryBox")
        seg_click(page, "segWL", "sev")
        assert "重度" in text(page, "#severityPill")
        seg_click(page, "segIntake", "no")
        assert "判定保留" in text(page, "#resultValue")
        assert page.is_disabled("#copyBtn")
        seg_click(page, "segDis", "no")
        assert "満たしません" not in text(page, "#resultValue")
        seg_click(page, "segMus", "none")
        seg_click(page, "segBmiMode", "direct")
        fill(page, "#age", 70)
        fill(page, "#bmiVal", 20)
        assert "満たしません" in text(page, "#resultValue")
        seg_click(page, "segScreen", "no")
        assert page.is_disabled("#copyBtn")
        assert "満たしません" not in text(page, "#resultValue")


def test_glim_precision_and_local_severity():
    with open_tool("glim_nutrition.html") as page:
        for key, val in (("Screen", "risk"), ("WL", "none"), ("Mus", "none"),
                         ("Intake", "yes"), ("Dis", "no")):
            seg_click(page, "seg" + key, val)
        fill(page, "#age", 70)
        fill(page, "#height", 160)
        fill(page, "#weight", 51.1)
        assert "19.96" in text(page, "#bmiReadout")
        assert "該当" == text(page, "#b_bmi")
        assert "保留" in text(page, "#severityPill")
        seg_click(page, "segBmiSeverity", "sev")
        assert "重度" in text(page, "#severityPill")
        assert "施設基準" in text(page, "#summaryBox")
        fill(page, "#weight", 51.2)
        assert "非該当" == text(page, "#b_bmi")
        assert page.is_hidden("#bmiSeverity")
        fill(page, "#weight", 51.1)
        assert "保留" in text(page, "#severityPill")
        seg_click(page, "segBmiSeverity", "no")
        assert "中等度" in text(page, "#severityPill")
        seg_click(page, "segBmiMode", "direct")
        fill(page, "#age", 69)
        fill(page, "#bmiVal", 18.49)
        assert text(page, "#b_bmi") == "該当"
        fill(page, "#bmiVal", 18.5)
        assert text(page, "#b_bmi") == "非該当"
        seg_click(page, "segMus", "yes")
        assert "保留" in text(page, "#severityPill")
        seg_click(page, "segMus", "mild")
        assert "中等度" in text(page, "#severityPill")
        seg_click(page, "segMus", "sev")
        assert "重度" in text(page, "#severityPill")


def test_glim_invalid_and_reset():
    with open_tool("glim_nutrition.html") as page:
        seg_click(page, "segScreen", "risk")
        seg_click(page, "segWL", "sev")
        seg_click(page, "segDis", "yes")
        for key, value in (("age", 17), ("age", 70.5), ("age", 121), ("height", 0),
                           ("weight", -1), ("weight", "5e1"), ("weight", 201)):
            fill(page, "#" + key, value)
            assert page.get_attribute("#" + key, "aria-invalid") == "true"
            assert page.is_disabled("#copyBtn")
            assert "GLIM基準を満たす" not in text(page, "#summaryBox")
            fill(page, "#" + key, "")
        seg_click(page, "segBmiMode", "direct")
        fill(page, "#bmiVal", 51)
        assert page.is_disabled("#copyBtn")
        fill(page, "#bmiVal", "")
        assert page.is_enabled("#copyBtn")
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert "未評価" in page.evaluate("window.lastCopy")
        assert "コピーしました" in text(page, "#copyStatus")
        seg_click(page, "segMus", "none")
        assert not text(page, "#copyStatus")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click("#resetBtn")
        assert not text(page, "#copyStatus")
        assert page.is_disabled("#copyBtn")
        assert page.is_visible("#bmiHW")
        assert "未評価" in text(page, "#b_wl")
        assert "スクリーニング" in text(page, "#resultValue")


# ---------------- リフィーディング ----------------

def nice_ref(bmi=None, wl=None, days=None, lyte=False, drug=False):
    major = [bmi is not None and bmi < 16, wl is not None and wl > 15, days is not None and days > 10, lyte]
    minor = [bmi is not None and bmi < 18.5, wl is not None and wl > 10, days is not None and days > 5, drug]
    high = any(major) or sum(minor) >= 2
    extreme = (bmi is not None and bmi < 14) or (days is not None and days > 15)
    return high, (5 if extreme else 10)


def set_refeeding(page, bmi=None, weight=None, wl=None, days=None, lyte=False, drug=False):
    fill(page, "#bmiVal", bmi)
    fill(page, "#weight2", weight)
    fill(page, "#wloss", 0 if wl is None else wl)
    fill(page, "#days", 0 if days is None else days)
    if days is not None and days > 15:
        seg_click(page, "segNegligible", "yes")
    seg_click(page, "segLyte", "yes" if lyte else "no")
    seg_click(page, "segDrug", "yes" if drug else "no")


REFEEDING_CASES = [
    dict(bmi=22),
    dict(bmi=15.9),                       # 大基準 BMI<16
    dict(bmi=16.0),                       # 小基準1つのみ
    dict(bmi=18.4, drug=True),            # 小基準2つ
    dict(bmi=20, wl=15),                  # 15% ちょうどは大基準でない（小基準1つ）
    dict(bmi=20, wl=15.1),
    dict(bmi=20, wl=10.1, days=6),        # 小基準2つ
    dict(bmi=20, wl=10, days=5),          # 境界ちょうどはどちらも非該当
    dict(bmi=20, days=10),                # 小基準1つ
    dict(bmi=20, days=11),                # 大基準
    dict(bmi=20, lyte=True),              # 大基準（投与前の電解質低値）
    dict(bmi=13.9),                       # 極端：5 kcal/kg
    dict(bmi=14.0),                       # 10 kcal/kg
    dict(bmi=20, days=16),                # 極端：5 kcal/kg
    dict(bmi=20, days=15),
]


def test_refeeding_nice_high_risk_and_start_rate():
    with open_tool("refeeding_risk.html") as page:
        seg_click(page, "segBmiMode", "direct")
        for case in REFEEDING_CASES:
            set_refeeding(page, weight=40, **case)
            high, rate = nice_ref(**case)
            summary = text(page, "#summaryBox")
            assert ("判定: 高リスク" in summary) == high, (case, summary)
            if high:
                assert f"最大 {rate} kcal/kg/日（約 {40 * rate} kcal/日）" in summary, (case, summary)
                # 40 kg: K 80–160、P 12–24、Mg 静注8・経口16 mmol/日
                assert "K 約80〜160 ／ P 約12〜24 ／ Mg 静注約8・経口約16 mmol/日" in summary, summary


def aspen_ref(max_drop, organ):
    if organ: return "重症"
    if max_drop > 30: return "重症"
    if max_drop >= 20: return "中等症"
    if max_drop >= 10: return "軽症"
    return "基準未満"


ASPEN_IDS = (("pBase", "pCur"), ("kBase", "kCur"), ("mgBase", "mgCur"))


def check_aspen(page, p, k, mg, organ, drop):
    for (b_id, c_id), pair in zip(ASPEN_IDS, (p, k, mg)):
        fill(page, "#" + b_id, None if pair is None else pair[0])
        fill(page, "#" + c_id, None if pair is None else pair[1])
    seg_click(page, "segWindow", "yes")
    seg_click(page, "segOrgan", "yes" if organ else "no")
    expected = aspen_ref(drop, organ)
    summary = text(page, "#summaryBox")
    assert f"−{drop:.1f}%" in summary, (drop, summary)
    assert ("→ " + expected) in summary, (p, k, mg, organ, summary.splitlines()[-1])


def test_refeeding_aspen_severity():
    # 区分の境界から離れた値（浮動小数の丸めに左右されない値）で照合する
    cases = [
        ((1.0, 0.95), None, None, False, 5),
        ((1.0, 0.88), None, None, False, 12),
        ((1.0, 0.85), (4.0, 3.9), None, False, 15),   # 大きいほう（P 15%）で判定
        ((1.0, 0.75), None, None, False, 25),
        (None, (4.0, 2.6), None, False, 35),
        (None, None, (2.0, 1.38), False, 31),
        ((1.0, 0.88), None, None, True, 12),          # 臓器障害ありは重症
        ((1.0, 0.95), None, None, True, 5),           # 原因の確認された臓器障害は低下率10%未満でも重症
    ]
    with open_tool("refeeding_risk.html") as page:
        for case in cases:
            check_aspen(page, *case)


# 1.0→0.9 のような値は浮動小数では 9.999…% になる。元の値で境界を正しく判定する。
def test_refeeding_aspen_exact_boundaries():
    with open_tool("refeeding_risk.html") as page:
        check_aspen(page, (1.0, 0.9), None, None, False, 10)    # 10% ちょうど → 軽症
        check_aspen(page, (1.0, 0.8), None, None, False, 20)    # 20% ちょうど → 中等症
        check_aspen(page, None, (4.0, 2.8), None, False, 30)    # 30% ちょうど → 中等症（重症は30%超）


def test_refeeding_pending_and_reset():
    with open_tool("refeeding_risk.html") as page:
        assert "保留" in text(page, "#verdictBox")
        assert "kcal" not in text(page, "#planBody")
        assert page.is_disabled("#copyBtn")
        fill(page, "#days", 6)
        assert "50%以下" not in text(page, "#planBody")
        fill(page, "#days", None)
        seg_click(page, "segLyte", "yes")
        assert "判定: 高リスク" in text(page, "#summaryBox")
        assert "未評価" in text(page, "#summaryBox")
        assert "kcal" not in text(page, "#planBody")
        fill(page, "#height", 160)
        fill(page, "#weight", 40.9)  # 15.976… を16.0扱いしない
        seg_click(page, "segLyte", "no")
        assert "判定: 高リスク" in text(page, "#summaryBox")
        assert "kcal" not in text(page, "#planBody")
        fill(page, "#days", 0)
        assert "最大 10 kcal" in text(page, "#summaryBox")
        fill(page, "#days", 16)
        assert "kcal" not in text(page, "#planBody")
        seg_click(page, "segNegligible", "yes")
        assert "最大 5 kcal" in text(page, "#summaryBox")
        seg_click(page, "segNegligible", "no")
        assert "最大 10 kcal" in text(page, "#summaryBox")
        fill(page, "#weight", 35.8)  # 13.984… は14未満
        assert "最大 5 kcal" in text(page, "#summaryBox")
        page.click("#resetBtn")
        assert page.is_disabled("#copyBtn")
        assert not page.input_value("#weight")
        assert "保留" in text(page, "#verdictBox")


def test_refeeding_invalid_and_caution():
    with open_tool("refeeding_risk.html") as page:
        seg_click(page, "segBmiMode", "direct")
        set_refeeding(page, bmi=22, weight=45, wl=0, days=6)
        assert "慎重開始" in text(page, "#verdictBox")
        assert "50%以下" in text(page, "#summaryBox")
        seg_click(page, "segLyte", "yes")
        assert "50%以下" not in text(page, "#summaryBox")
        for field, bad, valid in [
            ("weight2", -1, 45), ("days", 1.5, 6), ("bmiVal", 0, 22),
            ("wloss", 100, 0), ("pBase", 0, None), ("kCur", -2, None),
        ]:
            fill(page, "#" + field, bad)
            assert page.is_disabled("#copyBtn"), field
            assert "kcal" not in text(page, "#summaryBox")
            assert page.get_attribute("#" + field, "aria-invalid") == "true"
            fill(page, "#" + field, valid)
            assert not page.is_disabled("#copyBtn")


def test_refeeding_aspen_timing_and_precision():
    with open_tool("refeeding_risk.html") as page:
        fill(page, "#pBase", 3.01)
        fill(page, "#pCur", 2.71)  # 9.966…%
        assert "保留" in text(page, "#aspenResult")
        seg_click(page, "segWindow", "yes")
        seg_click(page, "segOrgan", "no")
        assert "基準未満" in text(page, "#summaryBox")
        assert "未評価" in text(page, "#aspenResult")
        fill(page, "#pBase", 2.99)
        fill(page, "#pCur", 2.09)  # 30.10…%
        assert "重症" in text(page, "#aspenResult")
        fill(page, "#pBase", 6.03)
        fill(page, "#pCur", 4.22)  # 30.016…%
        assert "→ 重症（30%超の低下）" in text(page, "#summaryBox")
        seg_click(page, "segWindow", "no")
        for box in ["#aspenResult", "#summaryBox"]:
            assert "時間枠外" in text(page, box)
            assert "重症" not in text(page, box).split("【再開後の評価（ASPEN 2020）】")[-1]
        seg_click(page, "segWindow", "yes")
        fill(page, "#pCur", 6.5)
        assert "上昇" in text(page, "#summaryBox")
        assert "−-" not in text(page, "#summaryBox")
        for start, current, expected in [
            (1, 1.1, "上昇 10.0%"), (5.99, 7.19, "上昇 20%超"),
            (3.01, 3.31, "上昇 10%未満"), (1, 1.3, "上昇 30.0%"),
        ]:
            fill(page, "#pBase", start)
            fill(page, "#pCur", current)
            assert text(page, "#b_p") == expected
            assert expected in text(page, "#aspenResult")
            assert expected in text(page, "#summaryBox")
            assert "→ 基準未満" in text(page, "#summaryBox")
        fill(page, "#pCur", None)
        fill(page, "#pBase", None)
        seg_click(page, "segOrgan", "yes")
        assert "重症" in text(page, "#aspenResult")
        assert "→ 重症（関連する臓器障害あり）" in text(page, "#summaryBox")


if __name__ == "__main__":
    test_refeeding_pending_and_reset()
    test_refeeding_invalid_and_caution()
    test_refeeding_aspen_timing_and_precision()
    test_glim_diagnosis_and_severity()
    test_glim_bmi_from_height_weight()
    test_glim_partial_and_screening()
    test_glim_precision_and_local_severity()
    test_glim_invalid_and_reset()
    test_refeeding_nice_high_risk_and_start_rate()
    test_refeeding_aspen_severity()
    test_refeeding_aspen_exact_boundaries()
    print("PASS: GLIM / refeeding")

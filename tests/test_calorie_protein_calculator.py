"""栄養必要量の実画面で、未入力・疾患の切替・記録と表示の一致を検査する。"""
import json

from calc_browser import fill, open_tool, seg_click, text

TOOL = "calorie_protein_calculator.html"


def patient(page, age=68, height=165, weight=55):
    seg_click(page, "segSex", "male")
    for field, value in [("age", age), ("height", height), ("weight", weight)]:
        fill(page, "#" + field, value)


def mode(page, name):
    page.click(f'#modeTabs [data-mode="{name}"]')


def check_blocked(page):
    assert page.is_disabled("#copyBtn")
    assert page.is_disabled("#printBtn")
    assert not page.is_visible("#resultCard")
    for key in ("sr_energy", "sr_protein", "sr_water", "m_bmi"):
        assert page.text_content("#" + key) == "—"
    assert page.text_content("#summaryBox") == ""
    assert not page.get_attribute("#summaryBox", "data-plain")


def test_no_sample_or_stale_plan():
    with open_tool(TOOL) as page:
        assert not page.input_value("#age")
        check_blocked(page)
        patient(page)
        assert text(page, "#sr_energy") == "1,426 kcal/日"
        assert text(page, "#sr_protein") == "74.3 g/日"
        assert text(page, "#sr_water") == "1,650 mL/日"
        for field, bad, valid in [
            ("weight", None, 55), ("weight", -1, 55), ("weight", 210, 55),
            ("age", 17, 68), ("age", 68.5, 68), ("height", 99, 165),
            ("usualWeight", 0, None), ("height", 165.01, 165),
        ]:
            fill(page, "#" + field, bad)
            check_blocked(page)
            assert page.get_attribute("#" + field, "aria-invalid") == "true"
            fill(page, "#" + field, valid)
            assert page.is_enabled("#copyBtn")
        assert "複数栄養剤の組み合わせ試算" not in text(page, "#summaryBox")


def test_als_score_and_modes():
    with open_tool(TOOL) as page:
        patient(page)
        mode(page, "als")
        check_blocked(page)
        assert not page.input_value("#alsfrsr")
        fill(page, "#alsfrsr", 0)
        assert page.is_enabled("#copyBtn")
        fill(page, "#alsfrsr", 49)
        check_blocked(page)
        fill(page, "#alsfrsr", 38)
        assert "ALSFRS-R 38" in text(page, "#summaryBox")
        fill(page, "#alsFvc", 151)
        check_blocked(page)
        # TPPV は一律の必要量を出さず保留する（2026-12-22 の見直しまでは 800〜1000 kcal を自動計算していた）
        fill(page, "#alsFvc", None)
        assert page.is_enabled("#copyBtn")
        seg_click(page, "segAlsVent", "tppv")
        check_blocked(page)
        assert "自動算出を保留" in text(page, "#assessmentState")
        # NIV は 25〜30 kcal/kg の中点：27.5 × 55 = 1512.5
        seg_click(page, "segAlsVent", "niv")
        assert text(page, "#sr_energy") == "1,513 kcal/日"
        fill(page, "#alsFvc", 151)
        check_blocked(page)
        for name in ("general", "pd", "stroke", "dementia"):
            mode(page, name)
            if name == "pd":
                # 1,853 kcal を 1 kcal/mL の製剤 5 パックでとると、製剤中の水分 1,695 mL だけで
                # 目標 1,650 mL を超える。白湯 0 mL とはせず、内服水 60 mL を含む超過分を示して保留する
                assert page.is_disabled("#copyBtn")
                assert "超過 105 mL" in text(page, "#summaryBox")
                page.locator('#tubeProdSelectorWrap [data-prod-id="inoras"]').evaluate("e => e.click()")
            assert page.is_enabled("#copyBtn")
            assert "NaN" not in text(page, "#summaryBox")
            assert "ALSFRS-R 38" not in text(page, "#summaryBox")
            page.locator('#tubeProdSelectorWrap [data-prod-id="ma_lacfia"]').evaluate("e => e.click()")


def test_unsafe_values_are_held_not_clamped():
    """下限値での置き換えや「白湯 0 mL」の表示をせず、保留にする。"""
    with open_tool(TOOL) as page:
        # 40 kg：目標 1,200 mL − 製剤 1,017 mL（3 パック）− 内服水 60 mL ＝ 123 mL。
        # フラッシュ水 60 mL×3 回に足りない
        patient(page, weight=40)
        assert text(page, "#sr_water") == "1,200 mL/日"
        assert "180 mL/日を確保できません" in text(page, "#summaryBox")
        assert text(page, "#sm_water") == "保留"
        assert page.is_disabled("#copyBtn") and page.is_disabled("#printBtn")
        # 基礎代謝の比較値が 400 kcal/日 を下回る：Mifflin 女性 10×20 + 6.25×100 − 5×110 − 161 = 114
        seg_click(page, "segSex", "female")
        for field, value in (("age", 110), ("height", 100), ("weight", 20)):
            fill(page, "#" + field, value)
        check_blocked(page)
        assert "計算範囲外" in text(page, "#assessmentState")


def test_low_bmi_and_refeeding():
    with open_tool(TOOL) as page:
        patient(page, 70, 160, 51.1)
        assert "19.96" in text(page, "#m_bmi")
        assert "GLIM低BMI基準：該当" in text(page, "#summaryBox")
        fill(page, "#weight", 51.2)
        assert "GLIM低BMI基準：非該当" in text(page, "#summaryBox")
        page.click("#rampDetails summary")
        assert "未評価" in text(page, "#rampTableBody")
        seg_click(page, "segRampRisk", "high")
        # 開始前の評価（K・P・Mg に低値がないことなど）を確認するまで開始量を出さない
        for box in ("#rampTableBody", "#summaryBox"):
            assert "開始量は保留です" in text(page, box)
            assert "512 kcal" not in text(page, box)
        page.check("#rampReady")
        assert "512 kcal" in text(page, "#rampTableBody")
        assert "512 kcal" in text(page, "#summaryBox")
        fill(page, "#weight", 35.8)
        # 体重を変えると、リスク区分も確認のチェックも外れる
        assert "未評価" in text(page, "#rampTableBody")
        assert not page.is_checked("#rampReady")
        # BMI 13.98：確認済みでも「通常」「高リスク」の区分では出さない
        page.check("#rampReady")
        for risk in ("low", "high"):
            seg_click(page, "segRampRisk", risk)
            assert "保留" in text(page, "#rampTableBody")
            assert "14未満" in text(page, "#rampTableBody")
            assert "kcal" not in text(page, "#rampTableBody")
        page.uncheck("#rampReady")
        seg_click(page, "segRampRisk", "extreme")
        assert "179 kcal" not in text(page, "#rampTableBody")
        page.check("#rampReady")
        assert "179 kcal" in text(page, "#rampTableBody")
        assert "179 kcal" in text(page, "#summaryBox")


def ckd_protein(height_cm):
    """保存期CKDのタンパク質（下限・中央・上限）。

    日本腎臓学会「慢性腎臓病に対する食事療法基準」2026年版 表3：G3b〜G5 は 0.6〜0.8 g/kg体重/日、
    体重は標準体重（BMI 22）を用いる。実体重では計算しない。
    """
    ideal = 22 * (height_cm / 100) ** 2
    return [f"{factor * ideal:.1f}" for factor in (0.6, 0.7, 0.8)]


def test_dialysis_protein_uses_ideal_weight():
    """維持透析のタンパク質は、選んだ体重にかかわらず標準体重で計算する。

    日本透析医学会「慢性透析患者の食事療法基準」（透析会誌47(5):287, 2014）：
    0.9〜1.2 g/kg/日、体重は基本的に標準体重（BMI 22）。
    """
    with open_tool(TOOL) as page:
        patient(page)
        page.locator('#comorbGrid input[value="hd"]').evaluate("e => e.click()")
        ideal = 22 * 1.65 ** 2
        low, mid, high = [f"{factor * ideal:.1f}" for factor in (0.9, 1.05, 1.2)]
        for weight in (42, 55, 95):
            fill(page, "#weight", weight)
            assert text(page, "#sr_protein") == f"{mid} g/日", weight
            assert f"{low} - {high} g/日" in text(page, "#proteinRangeVal"), weight
            assert "透析の標準体重 59.9 kg（BMI 22）" in text(page, "#proteinSubText")
        assert "タンパク質は標準体重 59.9 kg による比較です" in page.inner_text("body")
        # 比較用の値であり、記録の作成は保留のまま
        assert page.is_disabled("#copyBtn") and page.is_disabled("#printBtn")


def test_renal_auto_settings_and_reset():
    with open_tool(TOOL) as page:
        patient(page)
        seg_click(page, "segProtPreset", "1.0-1.2")
        page.locator('#comorbGrid input[value="hd"]').evaluate("e => e.click()")
        assert "1,100" in text(page, "#sr_water")
        # 透析・CKD では個別の制限を優先し、白湯・製剤の試算と記録の作成を保留する
        assert page.is_disabled("#copyBtn") and page.is_disabled("#printBtn")
        assert text(page, "#sm_water") == "保留"
        assert "記録の作成を保留" in text(page, "#summaryBox")
        page.locator('#comorbGrid input[value="ckd"]').evaluate("e => e.click()")
        assert "1,650" in text(page, "#sr_water")
        # 165 cm の標準体重 59.9 kg で計算する。実体重が変わっても同じ値になる
        low, mid, high = ckd_protein(165)
        for weight in (55, 42, 95):
            fill(page, "#weight", weight)
            assert text(page, "#sr_protein") == f"{mid} g/日", weight
            assert f"{low} - {high} g/日" in text(page, "#proteinRangeVal"), weight
            assert "標準体重 59.9 kg" in text(page, "#proteinSubText")
        fill(page, "#weight", 55)
        assert page.is_disabled("#copyBtn") and page.is_disabled("#printBtn")
        assert text(page, "#sm_water") == "保留"
        page.locator('#comorbGrid input[value="ckd"]').evaluate("e => e.click()")
        assert "60.5" in text(page, "#sr_protein")
        assert page.is_enabled("#copyBtn")
        mode(page, "pd")
        page.click("#resetBtn")
        check_blocked(page)
        assert not page.input_value("#age")
        assert page.is_visible("#cardGeneral")
        assert not page.locator("#segSex .active").count()
        patient(page)
        assert "74.3" in text(page, "#sr_protein")


def test_copy_failure_and_success():
    with open_tool(TOOL) as page:
        patient(page)
        page.evaluate("""() => {
            Object.defineProperty(navigator,'clipboard',{value:{
                writeText:async () => {throw Error('denied')}
            }});
            document.execCommand = () => false;
        }""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.evaluate("navigator.clipboard.writeText=async t=>window.copied=t")
        page.click("#copyBtn")
        assert "コピーしました" in text(page, "#copyStatus")
        assert "1426 kcal" in page.evaluate("window.copied")
        fill(page, "#age", None)
        check_blocked(page)
        assert not page.text_content("#copyStatus")


def test_pfc_and_tube_water_source():
    with open_tool(TOOL) as page:
        patient(page, 70, 160, 51.1)
        page.locator("#comboSimBox").evaluate('e => e.closest("details").open=true')
        fill(page, "#comboQty1", 3)
        seg_click(page, "segWaterPlanSrc", "combo")
        assert text(page, "#sm_water") == "計 1,074 mL"
        summary = text(page, "#summaryBox")
        assert "組み合わせ時の追加白湯　計 1074 mL/日" in summary
        assert "単剤" not in summary
        for qty in [None, 0, -1, 0.1, 21]:
            fill(page, "#comboQty1", qty)
            assert page.is_disabled("#copyBtn")
            assert text(page, "#sm_water") == "保留"
            assert "保留" in text(page, "#waterSubText")
            assert "mL" not in text(page, "#waterSubText")
        dialysis = page.locator('#comorbGrid input[value="hd"]')
        dialysis.evaluate("e => e.click()")
        assert "個別制限" in text(page, "#waterSubText")
        assert "保留" in text(page, "#waterSubText")
        dialysis.evaluate("e => e.click()")
        fill(page, "#comboQty1", 2.5)
        assert "組み合わせ処方基準" in text(page, "#waterSubText")
        assert "保留" not in text(page, "#waterSubText")
        assert page.is_enabled("#copyBtn")
        seg_click(page, "segWaterPlanSrc", "single")
        assert "維持期の単剤換算例" in text(page, "#summaryBox")
        assert "組み合わせ時の追加白湯" not in text(page, "#summaryBox")


def test_pfc_over_100_percent_is_blocked():
    """タンパク質と脂質だけで目標エネルギーに達する設定は、保留にする。

    以前は TPPV の低い必要量で確かめていた。TPPV は自動算出しなくなったので、
    低体重・標準体重基準・減量の組み合わせで同じ境界を確かめる。
    """
    # 90歳男性 160 cm・30 kg。Harris-Benedict × 活動 1.2 − 250 kcal
    energy = round((66.47 + 13.75 * 30 + 5.0 * 160 - 6.76 * 90) * 1.2 - 250)
    protein = round(1.75 * 22 * 1.6 ** 2, 1)     # 標準体重あたり 1.5〜2.0 g の中央
    share = protein * 4 * 100 / energy
    assert share + 25 < 100 < share + 30
    with open_tool(TOOL) as page:
        patient(page, 90, 160, 30)
        page.locator("#segWtBasis").evaluate('e => e.closest("details").open=true')
        page.locator("#segFatPct").evaluate('e => e.closest("details").open=true')
        seg_click(page, "segWtBasis", "ibw")
        seg_click(page, "segWtGoal", "-250")
        seg_click(page, "segProtPreset", "1.5-2.0")
        assert text(page, "#sr_energy") == f"{energy} kcal/日"
        assert f"{protein}g ({share:.1f}%E)" in text(page, "#summaryBox")
        assert "炭水化物の比率が低い" in text(page, "#planStatus")
        seg_click(page, "segFatPct", "30")
        check_blocked(page)
        assert "タンパク質と脂質" in text(page, "#planStatus")


def test_result_panel_and_input_flow():
    """結果の枠の位置と入力の流れ（2026-12-14 使い勝手の修正）。"""
    with open_tool("calorie_protein_calculator.html") as page:
        # 未入力：広い画面では右の枠に案内だけを出す
        assert page.is_visible("#resultSide .side-wait")
        assert not page.is_visible("#resultSide .hero-grid")
        # Enter で年齢→身長→体重へ進む
        page.focus("#age")
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id") == "height"
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id") == "weight"
        patient(page)
        assert not page.is_visible("#resultSide .side-wait")
        side = page.locator("#resultSide").bounding_box()
        inputs = page.locator(".calc-inputs").bounding_box()
        assert side["x"] >= inputs["x"] + inputs["width"]
        assert text(page, "#energyMainVal") == "1,426 kcal/日"
        # 条件の欄まで送っても、結果の枠は画面内に残る
        page.evaluate("window.scrollTo({top: 900, behavior: 'instant'})")
        assert page.evaluate("window.scrollY") == 900
        box = page.locator("#energyMainVal").bounding_box()
        assert 0 <= box["y"] < 900
        # 入力欄は欄の幅に収まり、案内の文字が欠けない
        assert page.evaluate(
            "['age','height','weight','usualWeight'].every(function(id){"
            "var e=document.getElementById(id);return e.scrollWidth<=e.clientWidth;})")
        # スマホ幅：横にはみ出さず、結果は入力の下に並ぶ
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        side = page.locator("#resultSide").bounding_box()
        inputs = page.locator(".calc-inputs").bounding_box()
        assert side["y"] >= inputs["y"] + inputs["height"]
        assert page.is_visible("#stickyResult")


def test_mobile_selects_mirror_buttons():
    """スマホ幅のプルダウンは、PC幅のボタンと同じ設定を動かす（2026-12-15）。"""
    with open_tool("calorie_protein_calculator.html") as page:
        patient(page)
        # PC幅：ボタンを出し、プルダウンは出さない
        assert page.is_visible('#segGenAct button[data-val="1.2"]')
        assert not page.is_visible("#segGenActSelect")
        seg_click(page, "segGenAct", "1.5")
        by_button = text(page, "#energyMainVal")
        seg_click(page, "segGenAct", "1.2")

        page.set_viewport_size({"width": 375, "height": 812})
        assert page.is_visible("#segGenActSelect")
        assert not page.is_visible('#segGenAct button[data-val="1.2"]')
        assert page.input_value("#segGenActSelect") == "1.2"
        page.select_option("#segGenActSelect", "1.5")
        assert text(page, "#energyMainVal") == by_button
        assert page.locator("#segGenAct button.active").get_attribute("data-val") == "1.5"
        # 自動で切り替わる設定もプルダウンに出る（維持透析：タンパク質と水分制限）
        page.locator('#comorbGrid input[value="hd"]').evaluate("e => e.click()")
        assert page.input_value("#segProtPresetSelect") == "0.9-1.2"
        assert page.input_value("#segWaterBasisSelect") == "restrict"
        # 透析のあいだは製剤を替えても白湯の試算を出さない
        page.select_option("#tubeProdSelect", "inoras")
        assert text(page, "#b_tube_sayu_badge") == "追加白湯は保留"
        page.select_option("#tubeProdSelect", "ma_lacfia")
        page.locator('#comorbGrid input[value="hd"]').evaluate("e => e.click()")
        # 透析を外せば、製剤を替えると白湯の試算が変わる
        before = text(page, "#b_tube_sayu_badge")
        assert page.input_value("#tubeProdSelect") == "ma_lacfia"
        page.select_option("#tubeProdSelect", "inoras")
        assert text(page, "#b_tube_sayu_badge") != before
        assert "保留" not in before + text(page, "#b_tube_sayu_badge")
        assert "イノラス" in text(page, "#summaryBox")
        # リセットでプルダウンも初期値に戻る
        page.click("#resetBtn")
        assert page.input_value("#segGenActSelect") == "1.2"
        assert page.input_value("#segProtPresetSelect") == "1.2-1.5"
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def check_meal_pending(page):
    """食事の入力が途中・範囲外のとき、全量を補う値を出さずに保留する。"""
    hint = text(page, "#supplementTargetHint")
    assert "補充計画を保留" in hint and "kcal" not in hint
    assert text(page, "#sm_water") == "保留"
    assert "記録の作成を保留" in text(page, "#summaryBox")
    assert "経管栄養：" not in text(page, "#summaryBox")
    assert page.is_disabled("#copyBtn") and page.is_disabled("#printBtn")


def test_meal_entry_gives_remaining_need():
    """今の食事（提供量と食べられた割合）から、補うべき残りを計算する。"""
    with open_tool(TOOL) as page:
        patient(page)   # 目標 1,426 kcal / 蛋白 74.3 g
        assert page.is_visible("#segOralShare")
        assert not page.is_visible("#mealEntry")
        seg_click(page, "segOralMode", "meal")
        assert page.is_visible("#mealEntry")
        assert not page.is_visible("#segOralShare")
        # 入力がそろうまでは補充量も白湯も出さず、記録も作らない
        assert "未入力" in text(page, "#b_oral_intake")
        check_meal_pending(page)

        fill(page, "#mealKcal", 1600)
        fill(page, "#mealProt", 65)
        page.select_option("#mealFrac", "5")
        hint = text(page, "#supplementTargetHint")
        assert "800 kcal/日" in hint and "32.5 g/日" in hint      # 摂取
        assert "626 kcal/日" in hint and "41.8 g/日" in hint      # 残り
        assert "食事で 800 kcal" in text(page, "#b_oral_intake")
        assert not page.is_visible("#tubeWaterSection")
        assert page.is_visible("#oralWaterBanner")
        assert page.is_visible("#choiTashiSection")
        summary = text(page, "#summaryBox")
        assert "提供 1600 kcal / 蛋白 65.0 g を 5割摂取" in summary
        assert "追加 626 kcal / 蛋白 41.8 g" in summary

        # エネルギーだけ届く：タンパク質の残りは別に出る
        page.select_option("#mealFrac", "10")
        hint = text(page, "#supplementTargetHint")
        assert "エネルギー 0 kcal/日" in hint and "9.3 g/日" in hint
        assert "タンパク質の不足分" in hint
        # 両方届く：補う案は出さない
        fill(page, "#mealKcal", 2000)
        fill(page, "#mealProt", 80)
        assert "目標量に届いています" in text(page, "#supplementTargetHint")
        assert not page.is_visible("#choiTashiSection")
        assert "届いている" in text(page, "#summaryBox")

        # 食べられない（0割）は全量を経管で補う扱い
        page.select_option("#mealFrac", "0")
        assert "補充すべき残り：エネルギー 1,426 kcal/日" in text(page, "#supplementTargetHint")
        assert page.is_visible("#tubeWaterSection")
        # 範囲外の数値は計算に使わない
        fill(page, "#mealKcal", 9000)
        assert "確認" in text(page, "#b_oral_intake")
        assert page.get_attribute("#mealKcal", "aria-invalid") == "true"
        check_meal_pending(page)

        # 割合で選ぶ方式に戻せば従来の計算
        seg_click(page, "segOralMode", "share")
        assert page.is_visible("#segOralShare")
        seg_click(page, "segOralShare", "50")
        assert "不足分 50%（713 kcal" in text(page, "#b_oral_intake")

        # リセットで食事の入力も消える
        seg_click(page, "segOralMode", "meal")
        page.click("#resetBtn")
        assert page.input_value("#mealKcal") == ""
        assert page.input_value("#mealFrac") == ""
        patient(page)
        assert page.is_visible("#segOralShare")
        assert not page.is_visible("#mealEntry")

        # スマホ幅でも横にはみ出さない
        page.set_viewport_size({"width": 375, "height": 812})
        seg_click(page, "segOralMode", "meal")
        assert page.is_visible("#mealFrac")
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def test_meal_presets_saved_on_device():
    """自施設の食種を端末内（ブラウザ）に保存し、食事の入力で選べる。"""
    key = "calorieTool.mealPresets.v1"
    with open_tool(TOOL) as page:
        page.evaluate("k => localStorage.removeItem(k)", key)
        page.reload(wait_until="load")
        patient(page)   # 目標 1,426 kcal / 蛋白 74.3 g
        seg_click(page, "segOralMode", "meal")
        assert page.locator('#mealPreset option[data-src="device"]').count() == 0
        page.click("#mealPresetPanel summary")
        # 何も入れずに保存しても登録しない
        page.click("#mealPresetSave")
        assert "保存していません" in text(page, "#mealPresetStatus")
        # 見出し行・Excel貼り付け（タブ、桁区切り、単位）・全角・範囲外・重複・水分と主食・知らない主食
        page.fill("#mealPresetText", "\n".join([
            "食種\tエネルギー\tたんぱく質",
            "試験食A\t1,600 kcal\t65g",
            "試験食B， １２００， ５０",
            "試験食C, 9000, 50",
            "試験食A, 1000, 40",
            "試験食D, 1500, 60, 1300mL, 全粥, 300g",
            "試験食E, 1500, 60, , パン, 300",
            "試験食F, 1400, 55, 1500, ７分粥, 300",
            "試験食G, 1700, 70, , 軟めし, 200",
        ]))
        page.click("#mealPresetSave")
        status = text(page, "#mealPresetStatus")
        assert "5 件の食種をこの端末に保存しました" in status
        assert "4、5、7 行目" in status
        assert page.is_visible("#mealPresetBox")
        assert page.locator('#mealPreset option[data-src="device"]').count() == 5
        assert json.loads(page.evaluate("k => localStorage.getItem(k)", key)) == [
            {"name": "試験食A", "kcal": 1600, "prot": 65},
            {"name": "試験食B", "kcal": 1200, "prot": 50},
            {"name": "試験食D", "kcal": 1500, "prot": 60, "water": 1300, "staple": "zenkayu", "stapleG": 300},
            {"name": "試験食F", "kcal": 1400, "prot": 55, "water": 1500, "staple": "shichibukayu", "stapleG": 300},
            {"name": "試験食G", "kcal": 1700, "prot": 70, "staple": "nanhan", "stapleG": 200},
        ]

        # 水分と主食を登録した食種は、その欄にも入る。持たない食種に替えると空に戻る
        page.select_option("#mealPreset", "2")
        assert page.input_value("#mealWater") == "1300"
        assert page.input_value("#stapleType") == "zenkayu"
        assert page.input_value("#stapleGram") == "300"

        # 選ぶと数値が入り、残りが計算され、記録に食種名が出る
        page.select_option("#mealPreset", "0")
        assert page.input_value("#mealKcal") == "1600"
        assert page.input_value("#mealProt") == "65"
        assert page.input_value("#mealWater") == ""
        assert page.input_value("#stapleType") == ""
        page.select_option("#mealFrac", "5")
        assert "626 kcal/日" in text(page, "#supplementTargetHint")
        assert "試験食A（1600 kcal / 蛋白 65.0 g）を 5割摂取" in text(page, "#summaryBox")
        # 数値を手で直すと、食種の選択は外れる
        fill(page, "#mealKcal", 1500)
        assert page.input_value("#mealPreset") == ""
        assert "提供 1500 kcal / 蛋白 65.0 g を 5割摂取" in text(page, "#summaryBox")

        # 全項目リセットでも、開き直しても登録は残る
        page.click("#resetBtn")
        assert page.locator('#mealPreset option[data-src="device"]').count() == 5
        page.reload(wait_until="load")
        assert page.locator('#mealPreset option[data-src="device"]').count() == 5
        assert page.input_value("#mealPresetText") == (
            "試験食A, 1600, 65\n試験食B, 1200, 50\n試験食D, 1500, 60, 1300, 全粥, 300\n"
            "試験食F, 1400, 55, 1500, 七分粥, 300\n試験食G, 1700, 70, , 軟飯, 200")

        # 消すときは確認を出す。取り消せば残り、承認すれば端末からも消える
        patient(page)
        seg_click(page, "segOralMode", "meal")
        assert page.is_visible("#mealPresetBox")
        page.click("#mealPresetPanel summary")
        page.once("dialog", lambda d: d.dismiss())
        page.click("#mealPresetClear")
        assert page.locator('#mealPreset option[data-src="device"]').count() == 5
        page.once("dialog", lambda d: d.accept())
        page.click("#mealPresetClear")
        assert page.evaluate("k => localStorage.getItem(k)", key) is None
        assert page.locator('#mealPreset option[data-src="device"]').count() == 0
        assert page.input_value("#mealPresetText") == ""

        # スマホ幅でも横にはみ出さない
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.is_visible("#mealPresetText")
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")


# 簡易出力の先頭2行。維持期の値を開始量と取り違えないための断りが付く
SIMPLE_RAMP = "栄養再開時　リフィーディングリスク未評価。開始量は未算出です。"
SIMPLE_NEED = ("維持期の試算（開始量・処方指示には使えません）　"
               "エネルギー 1426 kcal/日、タンパク質 74.3 g/日、水分 1650 mL/日")


def test_meal_water_split_and_simple_summary():
    """食事の水分、主食・副食別の入力、簡易出力。"""
    with open_tool(TOOL) as page:
        patient(page)   # 目標 1,426 kcal / 蛋白 74.3 g / 水分 1,650 mL
        seg_click(page, "segOralMode", "meal")
        fill(page, "#mealKcal", 1600)
        fill(page, "#mealProt", 65)
        fill(page, "#mealWater", 1200)
        page.select_option("#mealFrac", "5")
        hint = text(page, "#supplementTargetHint")
        assert "水分 600 mL/日" in hint
        assert "食事以外でとる水分 1,050 mL/日" in hint
        summary = text(page, "#summaryBox")
        assert "提供 1600 kcal / 蛋白 65.0 g / 水分 1200 mL を 5割摂取" in summary
        assert "摂取 800 kcal / 蛋白 32.5 g / 水分 600 mL" in summary
        assert "追加 626 kcal / 蛋白 41.8 g / 食事以外でとる水分 1050 mL" in summary
        assert "今の食事からの水分：約 600 mL/日" in text(page, "#oralWaterBanner")

        # 主食と副食を分ける：全粥 300 g×3食 = 585 kcal・蛋白 9.9 g・水分 747 mL（食品成分表の値）
        seg_click(page, "segMealSplit", "split")
        assert page.is_visible("#mealSplitBox")
        assert not page.is_visible("#mealWholeBox")
        assert "未入力" in text(page, "#b_oral_intake")
        page.select_option("#stapleType", "zenkayu")
        fill(page, "#stapleGram", 300)
        note = text(page, "#stapleNote")
        assert "全粥 300 g×3食" in note
        assert "585 kcal・蛋白 9.9 g・水分 747 mL" in note
        assert "1,015 kcal・蛋白 55.1 g・水分 453 mL" in note
        page.select_option("#mealFracS", "10")
        page.select_option("#mealFracF", "4")
        hint = text(page, "#supplementTargetHint")
        assert "主食10割・副食4割" in hint
        assert "991 kcal/日" in hint and "31.9 g/日" in hint and "928 mL/日" in hint
        assert "435 kcal/日" in hint and "42.4 g/日" in hint and "722 mL/日" in hint
        summary = text(page, "#summaryBox")
        assert "を 主食10割・副食4割摂取" in summary
        assert "主食の内訳：全粥 300 g×3食（585 kcal / 蛋白 9.9 g / 水分 747 mL）" in summary
        assert "追加 435 kcal / 蛋白 42.4 g / 食事以外でとる水分 722 mL" in summary

        # 主食が食事全体を超える値は計算に使わない
        fill(page, "#stapleGram", 1000)
        assert "確認" in text(page, "#b_oral_intake")
        assert "超えています" in text(page, "#stapleNote")
        fill(page, "#stapleGram", 300)

        # 簡易出力：結論だけの数行になる
        seg_click(page, "segSummaryMode", "simple")
        assert text(page, "#summaryBox").split("\n") == [
            SIMPLE_RAMP,
            SIMPLE_NEED,
            "現在の摂取（主食10割・副食4割）：エネルギー 991 kcal、タンパク質 31.9 g、水分 928 mL",
            "不足：エネルギー 435 kcal、タンパク質 42.4 g",
            "食事以外の総水分（飲水を含む） 722 mL/日",
        ]

        # 主食を数値で入れる。主食の水分が空なら、水分は計算しない
        page.select_option("#stapleType", "other")
        assert page.is_visible("#stapleManualBox")
        assert not page.is_visible("#stapleGramBox")
        fill(page, "#stapleKcal", 600)
        fill(page, "#stapleProt", 10)
        assert "水分は計算していません" in text(page, "#supplementTargetHint")
        assert text(page, "#summaryBox").split("\n") == [
            SIMPLE_RAMP,
            SIMPLE_NEED,
            "現在の摂取（主食10割・副食4割）：エネルギー 1000 kcal、タンパク質 32.0 g",
            "不足：エネルギー 426 kcal、タンパク質 42.3 g",
        ]

        # 選んだ形式は端末に残り、全項目リセットや開き直しでも変わらない。経管の簡易出力も数行
        page.click("#resetBtn")
        assert page.locator("#segSummaryMode button.active").get_attribute("data-val") == "simple"
        assert page.input_value("#mealWater") == ""
        page.reload(wait_until="load")
        patient(page)
        lines = text(page, "#summaryBox").split("\n")
        assert len(lines) == 5
        assert lines[:2] == [SIMPLE_RAMP, SIMPLE_NEED]
        assert lines[2].startswith("経管栄養：")
        assert lines[3].startswith("製剤中水分 ") and "製剤以外の水分　計 " in lines[3]
        assert "禁忌" in lines[4]
        assert page.is_visible("#mealWholeBox") is False   # 割合で選ぶ方式に戻っている
        seg_click(page, "segSummaryMode", "full")
        assert text(page, "#summaryBox").startswith("【必要エネルギー")
        assert page.evaluate("localStorage.getItem('calorieTool.summaryMode.v1')") == "full"

        # スマホ幅でも横にはみ出さない
        page.set_viewport_size({"width": 375, "height": 812})
        seg_click(page, "segOralMode", "meal")
        seg_click(page, "segMealSplit", "split")
        assert page.is_visible("#mealFracF")
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def test_staple_nanhan_shichibu_sanbu():
    """主食の種類：軟飯（成分表の値）と、七分粥・三分粥（全粥からの換算値）。"""
    with open_tool(TOOL) as page:
        patient(page)
        seg_click(page, "segOralMode", "meal")
        fill(page, "#mealKcal", 1600)
        fill(page, "#mealProt", 65)
        fill(page, "#mealWater", 1500)
        seg_click(page, "segMealSplit", "split")
        assert page.locator("#stapleType option").count() == 9

        # 軟飯 200 g×3食 = 678 kcal・蛋白 10.8 g・水分 429 mL（成分表の値。換算の注記は出ない）
        page.select_option("#stapleType", "nanhan")
        fill(page, "#stapleGram", 200)
        note = text(page, "#stapleNote")
        assert "軟飯 200 g×3食" in note
        assert "678 kcal・蛋白 10.8 g・水分 429 mL" in note
        assert "換算" not in note

        # 七分粥 300 g×3食 = 414 kcal・蛋白 7.2 g・水分 791 mL（全粥×5/7）
        page.select_option("#stapleType", "shichibukayu")
        fill(page, "#stapleGram", 300)
        note = text(page, "#stapleNote")
        assert "七分粥 300 g×3食" in note
        assert "414 kcal・蛋白 7.2 g・水分 791 mL" in note
        assert "七分粥は成分表に無いため" in note and "米1：水7" in note

        # 三分粥 300 g×3食 = 144 kcal・蛋白 2.7 g・水分 862 mL（全粥×5/20）
        page.select_option("#stapleType", "sanbukayu")
        note = text(page, "#stapleNote")
        assert "三分粥 300 g×3食" in note
        assert "144 kcal・蛋白 2.7 g・水分 862 mL" in note
        assert "三分粥は成分表に無いため" in note and "米1：水20" in note

        # 記録にも主食の内訳が出る
        page.select_option("#mealFracS", "10")
        page.select_option("#mealFracF", "5")
        assert "主食の内訳：三分粥 300 g×3食（144 kcal / 蛋白 2.7 g / 水分 862 mL）" in text(page, "#summaryBox")

        # スマホ幅でも横にはみ出さない（換算の注記が出ている状態）
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def test_meal_presets_many_with_daily_staple_and_filter():
    """100件を超える登録、主食の1日分を数値で持つ食種、食種名の絞り込み。"""
    key = "calorieTool.mealPresets.v1"
    with open_tool(TOOL) as page:
        page.evaluate("k => localStorage.removeItem(k)", key)
        page.reload(wait_until="load")
        patient(page)
        seg_click(page, "segOralMode", "meal")
        page.click("#mealPresetPanel summary")
        rows = ["試験食%03d, 1500, 60" % n for n in range(1, 131)]
        rows += [
            "朝パン食, 1950, 68, 1280, 847, 14.7, 275, 朝パン90g・昼夕米飯200g",
            "粥のみ食, 1650, 63, 1875, 684, 9.6",
            "主食の蛋白なし, 1500, 60, , 500",
        ]
        page.fill("#mealPresetText", "\n".join(rows))
        page.click("#mealPresetSave")
        status = text(page, "#mealPresetStatus")
        assert "132 件の食種をこの端末に保存しました" in status
        assert "133 行目" in status
        saved = json.loads(page.evaluate("k => localStorage.getItem(k)", key))
        assert saved[130] == {"name": "朝パン食", "kcal": 1950, "prot": 68, "water": 1280,
                              "stapleK": 847, "stapleP": 14.7, "stapleW": 275,
                              "stapleLabel": "朝パン90g・昼夕米飯200g"}
        assert saved[131] == {"name": "粥のみ食", "kcal": 1650, "prot": 63, "water": 1875,
                              "stapleK": 684, "stapleP": 9.6}

        # 件数が多いときは絞り込みの欄が出て、食種名の一部で絞れる
        assert page.is_visible("#mealPresetFilter")
        assert page.locator('#mealPreset option[data-src="device"]').count() == 132
        page.fill("#mealPresetFilter", "朝パン")
        assert page.locator("#mealPreset option").count() == 2
        assert "1 件が当てはまります" in text(page, "#mealPresetCount")
        page.fill("#mealPresetFilter", "試験食 12")
        assert page.locator("#mealPreset option").count() == 13   # 試験食012・112・120〜129
        page.fill("#mealPresetFilter", "どれにもない名前")
        assert "当てはまる食種がありません" in text(page, "#mealPresetCount")
        page.fill("#mealPresetFilter", "朝パン")

        # 選ぶと主食の1日分の数値が入り、内訳に主食の内容が出る
        page.select_option("#mealPreset", "130")
        assert page.input_value("#stapleType") == "other"
        assert page.input_value("#stapleKcal") == "847"
        assert page.input_value("#stapleProt") == "14.7"
        assert page.input_value("#stapleWater") == "275"
        # 絞り込みを消しても、選んだ食種はそのまま
        page.fill("#mealPresetFilter", "")
        assert page.input_value("#mealPreset") == "130"
        assert page.locator('#mealPreset option[data-src="device"]').count() == 132
        seg_click(page, "segMealSplit", "split")
        note = text(page, "#stapleNote")
        assert "主食（朝パン90g・昼夕米飯200g）：847 kcal・蛋白 14.7 g・水分 275 mL" in note
        assert "1,103 kcal・蛋白 53.3 g・水分 1,005 mL" in note
        page.select_option("#mealFracS", "10")
        page.select_option("#mealFracF", "5")
        summary = text(page, "#summaryBox")
        assert "朝パン食（1950 kcal / 蛋白 68.0 g" in summary
        assert "を 主食10割・副食5割摂取" in summary
        assert "主食の内訳：朝パン90g・昼夕米飯200g（847 kcal / 蛋白 14.7 g / 水分 275 mL）" in summary
        # 主食の数値を手で直すと、主食の内容の表示は外れる
        fill(page, "#stapleKcal", 800)
        assert "主食（主食）：800 kcal" in text(page, "#stapleNote")

        # 開き直しても、書いた形のまま残る
        page.reload(wait_until="load")
        listed = page.input_value("#mealPresetText").split("\n")
        assert len(listed) == 132
        assert listed[130] == "朝パン食, 1950, 68, 1280, 847, 14.7, 275, 朝パン90g・昼夕米飯200g"
        assert listed[131] == "粥のみ食, 1650, 63, 1875, 684, 9.6"

        # スマホ幅でも横にはみ出さない
        patient(page)
        seg_click(page, "segOralMode", "meal")
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.is_visible("#mealPresetFilter")
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        page.evaluate("k => localStorage.removeItem(k)", key)


def test_builtin_meals_choose_and_fraction():
    """はじめから入っている食種を選び、食べられている量を選ぶと、残りの必要量が出る。"""
    with open_tool(TOOL) as page:
        patient(page)   # 目標 1,426 kcal / 蛋白 74.3 g / 水分 1,650 mL
        seg_click(page, "segOralMode", "meal")
        assert page.is_visible("#mealPreset")
        assert page.is_visible("#mealPresetFilter")
        assert page.locator('#mealPreset option[data-src="builtin"]').count() == 154
        assert page.locator("#mealPreset optgroup").count() == 29
        assert "院内食事基準" in text(page, "#mealBuiltinNote")

        # 食種名で絞り込む（表の名前でも当たる）
        page.fill("#mealPresetFilter", "並菜2")
        assert page.locator("#mealPreset option").count() == 3   # 空欄・並菜2・貧血 並菜2
        page.fill("#mealPresetFilter", "腎不全食2")
        assert "5 件が当てはまります" in text(page, "#mealPresetCount")
        page.fill("#mealPresetFilter", "")

        # 並菜2 を5割：摂取 975 kcal・蛋白 34.0 g・水分 640 mL、残り 451 kcal・40.3 g
        page.select_option("#mealPreset", label="並菜2（1950 kcal・蛋白 68 g）")
        assert page.input_value("#mealKcal") == "1950"
        assert page.input_value("#mealProt") == "68"
        assert page.input_value("#mealWater") == "1280"
        # 食べられている量を選ぶまでは、記録の先頭に注意書きが出る
        assert "食事の入力が完了していない" in text(page, "#summaryBox")
        page.select_option("#mealFrac", "5")
        assert "食事の入力が完了していない" not in text(page, "#summaryBox")
        hint = text(page, "#supplementTargetHint")
        assert "975 kcal/日" in hint and "34.0 g/日" in hint and "水分 640 mL/日" in hint
        assert "451 kcal/日" in hint and "40.3 g/日" in hint
        assert "食事以外でとる水分 1,010 mL/日" in hint
        summary = text(page, "#summaryBox")
        assert "並菜2（1950 kcal / 蛋白 68.0 g" in summary and "を 5割摂取" in summary

        # 主食と副食を分けると、食事基準の主食の値が入っている
        seg_click(page, "segMealSplit", "split")
        assert page.input_value("#stapleType") == "other"
        note = text(page, "#stapleNote")
        assert "主食（朝パン90g・昼夕米飯200g）：847 kcal・蛋白 14.7 g・水分 275 mL" in note
        assert "副食（残り）：1,103 kcal・蛋白 53.3 g・水分 1,005 mL" in note

        # 粥の食種：軟菜は全粥350g×3食（684 kcal・蛋白 9.6 g・水分 872 mL）
        page.select_option("#mealPreset", label="軟菜（1650 kcal・蛋白 63 g）")
        assert "主食（全粥350g×3食）：684 kcal・蛋白 9.6 g・水分 872 mL" in text(page, "#stapleNote")
        # 主食の量が示されていない食種は、主食の欄が空になる
        page.select_option("#mealPreset", label="並菜1（1700 kcal・蛋白 64 g）")
        assert page.input_value("#stapleType") == ""
        # 水分の値が無い食種
        page.select_option("#mealPreset", label="嚥下食1（110 kcal・蛋白 0 g）")
        assert page.input_value("#mealWater") == ""

        # スマホ幅でも横にはみ出さない
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")

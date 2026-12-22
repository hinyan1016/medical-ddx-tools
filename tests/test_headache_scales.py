"""頭痛の支障度3尺度（HIT-6・MIBS-4・MIDAS）の採点を原典と照合する。

原典:
- HIT-6: Kosinski M, et al. Qual Life Res 2003;12:963-74.
  回答の重み 6/8/10/11/13、合計36–78点。区分は 49以下・50–55・56–59・60以上。
  変化量の目安: Smelt AF, et al. Cephalalgia 2014;34:29-36（-2.5〜-6）。
  慢性片頭痛での6点低下: Houts CR, et al. Headache 2020;60:2003-2013。
- MIBS-4: Buse DC, et al. Mayo Clin Proc 2009;84:422-435（図2の外来版）。
  まったくない0・めったにない1・ときどき2・しばしば3・ほとんど/いつも3、わからない/該当なし0。
  区分は 0 負担なし・1–2 軽度・3–4 中等度・5以上 重度。
- MIDAS: Stewart WF, et al. Neurology 2001;56(6 Suppl 1):S20-8.
  設問1–5の日数の合計。Grade I 0–5・II 6–10・III 11–20・IV 21以上。設問A・Bは採点外。
  改善基準: American Headache Society. Headache 2021;61:1021-39（Table 8）
  治療前11–20 → 5点以上の低下、治療前20超 → 30%以上の低下。
"""
from __future__ import annotations

import itertools
import random

from calc_browser import fill, int_text, open_tool, text

HIT6_WEIGHTS = [6, 8, 10, 11, 13]
MIBS4_POINTS = [0, 0, 1, 2, 3, 3]   # data-opt 0=わからない/該当なし, 1=まったくない, … 5=ほとんど/いつも


def click_opt(page, idx, opt):
    page.locator(f'#itemBody .seg[data-idx="{idx}"] button[data-opt="{opt}"]').click()


def answer(page, combo, prev):
    """前の回答と違う項目だけ押す（同じボタンを再度押すと未回答に戻る仕様のため）。"""
    for idx, opt in enumerate(combo):
        if prev is None or prev[idx] != opt:
            click_opt(page, idx, opt)
    return combo


# ---------------- HIT-6 ----------------

def hit6_grade(total):
    if total <= 49: return "ほとんど／まったく支障なし"
    if total <= 55: return "いくらか支障あり"
    if total <= 59: return "かなり支障あり"
    return "重度の支障あり"


def hit6_answers_for(total):
    """合計が total になる回答の組を1つ探す（境界値の検査用）。"""
    for combo in itertools.product(range(5), repeat=6):
        if sum(HIT6_WEIGHTS[o] for o in combo) == total:
            return combo
    raise AssertionError(total)


def test_hit6_scoring_and_grades():
    rng = random.Random(2003)
    with open_tool("hit6_calculator.html") as page:
        assert text(page, "#totalScore") == "—"
        cases = [hit6_answers_for(t) for t in (36, 49, 50, 55, 56, 59, 60, 78)]
        cases += [tuple(rng.randrange(5) for _ in range(6)) for _ in range(30)]
        prev = None
        for combo in cases:
            prev = answer(page, combo, prev)
            total = sum(HIT6_WEIGHTS[o] for o in combo)
            assert int_text(page, "#totalScore") == total, combo
            assert hit6_grade(total) in text(page, "#gradePill"), (total, text(page, "#gradePill"))
        # 同じ回答をもう一度押すと未回答に戻り、合計は出さない
        click_opt(page, 0, prev[0])
        assert text(page, "#totalScore") == "—"


def test_hit6_change_from_previous():
    with open_tool("hit6_calculator.html") as page:
        answer(page, hit6_answers_for(56), None)
        for prev in (62, 61, 59, 58, 56, 54, 53):
            fill(page, "#prevScore", prev)
            delta = 56 - prev
            assert text(page, "#deltaVal") == (f"+{delta}" if delta > 0 else str(delta))
            assert "前回" in text(page, "#summaryBox")
            assert "改善" not in text(page, "#summaryBox")
            assert "改善" not in text(page, "#warningArea")
        for prev, expected in ((62, "目安に達しています"), (61, "目安に達していません"),
                               (63, "目安に達しています"), (54, "目安に達していません")):
            fill(page, "#prevScore", prev)
            page.check("#chronicComparison")
            assert text(page, "#comparisonLabel") == "治療開始時"
            assert expected in text(page, "#warningArea")
            for mode in ("brief", "full"):
                page.evaluate("m => ICSCopy.setMode(m)", mode)
                summary = text(page, "#summaryBox")
                assert "慢性片頭痛" in summary and "12週" in summary and expected in summary
            page.uncheck("#chronicComparison")
            assert text(page, "#comparisonLabel") == "前回"
            assert "慢性片頭痛" not in text(page, "#summaryBox")


def test_hit6_reachable_scores():
    totals = {sum(answers) for answers in itertools.product(HIT6_WEIGHTS, repeat=6)}
    assert set(range(36, 79)) - totals == {37, 39, 77}
    with open_tool("hit6_calculator.html") as page:
        answer(page, hit6_answers_for(56), None)
        for prev in (*range(35, 80), 50.5, "6e1"):
            fill(page, "#prevScore", prev)
            assert int_text(page, "#totalScore") == 56
            if prev in totals:
                assert int(text(page, "#deltaVal")) == 56 - prev
                assert page.is_enabled("#copyBtn")
                assert page.get_attribute("#prevScore", "aria-invalid") == "false"
            else:
                assert text(page, "#deltaVal") == "—"
                assert "前回の合計点を確認" in text(page, "#warningArea")
                assert page.get_attribute("#prevScore", "aria-invalid") == "true"
                assert page.is_disabled("#copyBtn")
                assert "56 / 78" not in text(page, "#summaryBox")
        fill(page, "#prevScore", 62)
        page.check("#chronicComparison")
        fill(page, "#prevScore", "")
        assert not page.is_checked("#chronicComparison")
        assert page.is_disabled("#chronicComparison")
        assert page.is_enabled("#copyBtn")
        assert "前回" not in text(page, "#summaryBox")


def test_hit6_copy_and_clear():
    with open_tool("hit6_calculator.html") as page:
        assert page.is_disabled("#copyBtn")
        combo = (0,) * 6
        answer(page, combo, None)
        first = page.locator('#p_0 [data-opt="0"]')
        assert first.get_attribute("aria-pressed") == "true"
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert "36 / 78" in page.evaluate("window.lastCopy")
        assert "コピーしました" in text(page, "#copyStatus")
        page.evaluate("ICSCopy.setMode('brief')")
        assert not text(page, "#copyStatus")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        first.press("Space")
        assert first.get_attribute("aria-pressed") == "false"
        assert page.is_disabled("#copyBtn")
        assert "36 / 78" not in text(page, "#summaryBox")
        assert not text(page, "#copyStatus")
        first.press("Enter")
        assert page.is_enabled("#copyBtn")
        fill(page, "#prevScore", 42)
        page.check("#chronicComparison")
        page.click("#resetBtn")
        assert not page.is_checked("#chronicComparison")
        assert page.is_disabled("#copyBtn")
        assert text(page, "#deltaVal") == "—"
        assert text(page, "#totalScore") == "—"


# ---------------- MIBS-4 ----------------

def mibs4_grade(total):
    if total == 0: return "負担なし"
    if total <= 2: return "軽度の負担"
    if total <= 4: return "中等度の負担"
    return "重度の負担"


def test_mibs4_scoring_and_grades():
    rng = random.Random(2007)
    with open_tool("mibs4_calculator.html") as page:
        assert text(page, "#totalScore") == "—"
        cases = [(0, 0, 0, 0), (1, 1, 1, 1), (2, 1, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1),
                 (3, 3, 1, 0), (5, 5, 5, 5), (4, 4, 4, 4)]
        cases += [tuple(rng.randrange(6) for _ in range(4)) for _ in range(30)]
        prev = None
        for combo in cases:
            prev = answer(page, combo, prev)
            total = sum(MIBS4_POINTS[o] for o in combo)
            assert int_text(page, "#totalScore") == total, combo
            expected = "要確認" if total == 0 and 0 in combo else mibs4_grade(total)
            assert expected in text(page, "#gradePill"), (combo, text(page, "#gradePill"))
        # 「しばしば」と「ほとんど/いつも」はどちらも3点、最大12点
        assert int_text(page, "#totalScore") == sum(MIBS4_POINTS[o] for o in cases[-1])


def test_mibs4_incomplete_is_not_scored():
    with open_tool("mibs4_calculator.html") as page:
        for idx in range(3):
            click_opt(page, idx, 5)
        assert text(page, "#totalScore") == "—"
        assert "未回答 1 項目" in text(page, "#gradePill")


def test_mibs4_unknown_vs_never():
    with open_tool("mibs4_calculator.html") as page:
        assert page.is_disabled("#copyBtn")
        prev = None
        for combo in ((0, 0, 0, 0), (1, 1, 1, 0), (1, 1, 1, 1)):
            prev = answer(page, combo, prev)
            assert int_text(page, "#totalScore") == 0
            assert page.is_enabled("#copyBtn")
            for mode in ("brief", "full"):
                page.evaluate("m => ICSCopy.setMode(m)", mode)
                summary = text(page, "#summaryBox")
                if 0 in combo:
                    assert "要確認" in summary and f"{combo.count(0)}項目" in summary
                    assert "負担なし" not in summary and "対応不要" not in summary
                    assert page.is_hidden("#keyTable")
                    assert page.locator("#keyTable tr.hit").count() == 0
                else:
                    assert page.is_visible("#keyTable")
                    assert "負担なし" in summary and "要確認" not in summary
                    assert page.locator('#keyTable tr.hit[data-g="0"]').count() == 1
        answer(page, (0, 2, 4, 5), prev)
        assert int_text(page, "#totalScore") == 7
        assert "重度" in text(page, "#gradePill")
        assert "要確認" in text(page, "#summaryBox")
        assert "予防薬を提案" not in text(page, "#summaryBox")


def test_mibs4_previous_scale():
    with open_tool("mibs4_calculator.html") as page:
        prev = answer(page, (1, 2, 3, 4), None)
        fill(page, "#prevScore", 8)
        assert text(page, "#deltaVal") == "—"
        assert "0〜16点版" in text(page, "#warningArea")
        assert page.is_disabled("#copyBtn")
        page.check("#sameScale")
        assert text(page, "#deltaVal") == "-2"
        assert page.is_enabled("#copyBtn")
        assert "前回" in text(page, "#summaryBox")
        page.uncheck("#sameScale")
        assert text(page, "#deltaVal") == "—"
        assert page.is_disabled("#copyBtn")
        for score in (0, 12):
            fill(page, "#prevScore", score)
            page.check("#sameScale")
            assert int(text(page, "#deltaVal")) == 6 - score
        prev = answer(page, (0, 0, 0, 0), prev)
        assert text(page, "#deltaVal") == "—"
        assert "変化 -12" not in text(page, "#summaryBox")
        assert page.is_enabled("#copyBtn")
        answer(page, (1, 2, 3, 4), prev)
        for invalid in (13, 16, -1, 2.5, "1e1"):
            fill(page, "#prevScore", invalid)
            assert int_text(page, "#totalScore") == 6
            assert text(page, "#deltaVal") == "—"
            assert page.get_attribute("#prevScore", "aria-invalid") == "true"
            assert page.is_disabled("#copyBtn")
            assert not page.is_checked("#sameScale")
        fill(page, "#prevScore", "")
        assert page.is_enabled("#copyBtn")
        assert "前回" not in text(page, "#summaryBox")


def test_mibs4_copy_and_reset():
    with open_tool("mibs4_calculator.html") as page:
        answer(page, (0, 1, 1, 1), None)
        first = page.locator('#p_0 [data-opt="0"]')
        assert first.get_attribute("aria-pressed") == "true"
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert "要確認" in page.evaluate("window.lastCopy")
        assert "コピーしました" in text(page, "#copyStatus")
        page.evaluate("ICSCopy.setMode('brief')")
        assert not text(page, "#copyStatus")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        first.press("Space")
        assert first.get_attribute("aria-pressed") == "false"
        assert not text(page, "#copyStatus")
        assert page.is_disabled("#copyBtn")
        assert "/ 12" not in text(page, "#summaryBox")
        click_opt(page, 0, 5)
        fill(page, "#prevScore", 3)
        page.check("#sameScale")
        page.click("#resetBtn")
        assert page.is_disabled("#copyBtn")
        assert not page.is_checked("#sameScale")
        assert text(page, "#totalScore") == text(page, "#deltaVal") == "—"


# ---------------- MIDAS ----------------

def midas_grade(total):
    if total <= 5: return "Grade I："
    if total <= 10: return "Grade II："
    if total <= 20: return "Grade III："
    return "Grade IV："


def set_midas(page, q, qa=None, qb=None):
    for key, v in zip(("q1", "q2", "q3", "q4", "q5"), q):
        fill(page, f"#in_{key}", v)
    fill(page, "#in_qa", qa)
    fill(page, "#in_qb", qb)


def test_midas_sum_and_grades():
    with open_tool("midas_calculator.html") as page:
        assert text(page, "#totalScore") == "—"
        for q in ((0, 0, 0, 0, 0), (1, 1, 1, 1, 1), (2, 1, 1, 1, 1), (2, 2, 2, 2, 2), (3, 2, 2, 2, 2),
                  (4, 4, 4, 4, 4), (5, 4, 4, 4, 4), (10, 10, 10, 10, 10)):
            # 設問A・B（採点外）を入れても合計は変わらない
            set_midas(page, q, qa=60, qb=8)
            total = sum(q)
            assert int_text(page, "#totalScore") == total, q
            assert midas_grade(total) in text(page, "#gradePill"), (q, text(page, "#gradePill"))
        # 1問でも空欄なら採点しない
        set_midas(page, (1, 1, 1, 1, None))
        assert text(page, "#totalScore") == "—"
        # 範囲外（91日以上・小数）は採点しない
        set_midas(page, (1, 1, 1, 1, 93))
        assert text(page, "#totalScore") == "—"
        set_midas(page, (1, 1, 1, 1, 1.5))
        assert text(page, "#totalScore") == "—"


def test_midas_ahs_2021_improvement():
    cases = [
        # (治療前, 今回, 判定キーワード)
        (15, 10, "MIDAS変化量の目安に該当"),     # 11–20: 5点低下
        (15, 11, "MIDAS変化量の目安に未達"),
        (11, 6, "MIDAS変化量の目安に該当"),
        (20, 16, "MIDAS変化量の目安に未達"),
        (30, 21, "MIDAS変化量の目安に該当"),     # >20: 30%低下
        (30, 22, "MIDAS変化量の目安に未達"),
        (21, 15, "MIDAS変化量の目安に未達"),   # -28.6%
        (21, 14, "MIDAS変化量の目安に該当"),     # -33.3%
        (10, 2, "当てはまりません"),          # 10以下は対象外
    ]
    with open_tool("midas_calculator.html") as page:
        for prev, cur, keyword in cases:
            q = (cur, 0, 0, 0, 0)
            set_midas(page, q)
            fill(page, "#prevScore", prev)
            page.check("#isBaseline")
            d = cur - prev
            assert keyword in text(page, "#warningArea"), (prev, cur, text(page, "#warningArea"))
            assert text(page, "#deltaVal") == (f"+{d}" if d > 0 else str(d))


def test_midas_days_and_record_safety():
    with open_tool("midas_calculator.html") as page:
        assert page.is_disabled("#copyBtn")
        set_midas(page, (0, 0, 0, 0, 0))
        assert int_text(page, "#totalScore") == 0
        assert page.is_enabled("#copyBtn")
        set_midas(page, (50, 40, 80, 10, 90), qa=90, qb=10)
        assert int_text(page, "#totalScore") == 270
        assert page.is_enabled("#copyBtn")
        for key in ("q1", "q3", "q5"):
            original = int(page.input_value("#in_" + key))
            fill(page, "#in_" + key, original + 1)
            assert text(page, "#totalScore") == "—"
            assert page.is_disabled("#copyBtn")
            assert page.get_attribute("#in_" + key, "aria-invalid") == "true"
            assert "270 点" not in text(page, "#summaryBox")
            assert "未入力 0" not in text(page, "#gradePill")
            fill(page, "#in_" + key, original)
            assert int_text(page, "#totalScore") == 270
        set_midas(page, (7, 1, 0, 0, 0), qa=5, qb=6)
        assert int_text(page, "#totalScore") == 8
        for mode in ("brief", "full"):
            page.evaluate("m => ICSCopy.setMode(m)", mode)
            assert "設問A" in text(page, "#summaryBox")
            assert "要確認" in text(page, "#summaryBox")
        fill(page, "#in_qa", 8)
        assert "要確認" not in text(page, "#summaryBox")
        for key, value in (("qa", 91), ("qb", 11), ("qb", -1), ("qb", 2.5)):
            fill(page, "#in_" + key, value)
            assert int_text(page, "#totalScore") == 8
            assert page.is_disabled("#copyBtn")
            fill(page, "#in_" + key, "")
            assert page.is_enabled("#copyBtn")


def test_midas_baseline_and_rounding():
    with open_tool("midas_calculator.html") as page:
        set_midas(page, (70, 0, 75, 0, 0))
        fill(page, "#prevScore", 207)
        assert text(page, "#deltaVal") == "-62"
        assert "-29.95%" in text(page, "#deltaPct")
        assert "AHS" not in text(page, "#warningArea")
        assert "前回" in text(page, "#summaryBox")
        page.check("#isBaseline")
        assert "MIDAS変化量の目安に未達" in text(page, "#warningArea")
        assert "治療前" in text(page, "#summaryBox")
        fill(page, "#in_q3", 74)
        assert "MIDAS変化量の目安に該当" in text(page, "#warningArea")
        fill(page, "#prevScore", 270)
        fill(page, "#in_q5", 45)
        assert "-30%" in text(page, "#deltaPct")
        assert "MIDAS変化量の目安に該当" in text(page, "#warningArea")
        for invalid in ("271", "1e2", "-1", "2.5"):
            fill(page, "#prevScore", invalid)
            assert text(page, "#deltaVal") == "—"
            assert page.is_disabled("#copyBtn")
            assert page.get_attribute("#prevScore", "aria-invalid") == "true"
            assert "改善基準を満たす" not in text(page, "#summaryBox")
        fill(page, "#prevScore", "")
        assert not page.is_checked("#isBaseline")
        assert page.is_enabled("#copyBtn")
        fill(page, "#prevScore", 0)
        assert "%" not in text(page, "#deltaPct")
        assert "AHS" not in text(page, "#summaryBox")


def test_midas_copy_reset():
    with open_tool("midas_calculator.html") as page:
        set_midas(page, (2, 1, 1, 0, 1))
        fill(page, "#prevScore", 11)
        page.check("#isBaseline")
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: async t => {window.lastCopy=t}
        }})""")
        page.click("#copyBtn")
        assert "治療前" in page.evaluate("window.lastCopy")
        assert "コピーしました" in text(page, "#copyStatus")
        page.evaluate("ICSCopy.setMode('brief')")
        assert not text(page, "#copyStatus")
        page.evaluate("""navigator.clipboard.writeText = async () => {throw Error()};
                         document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        page.click("#resetBtn")
        assert not text(page, "#copyStatus")
        assert not page.is_checked("#isBaseline")
        assert page.is_disabled("#copyBtn")
        assert text(page, "#deltaVal") == "—"


if __name__ == "__main__":
    test_hit6_scoring_and_grades()
    test_hit6_change_from_previous()
    test_hit6_reachable_scores()
    test_hit6_copy_and_clear()
    test_mibs4_scoring_and_grades()
    test_mibs4_incomplete_is_not_scored()
    test_mibs4_unknown_vs_never()
    test_mibs4_previous_scale()
    test_mibs4_copy_and_reset()
    test_midas_sum_and_grades()
    test_midas_ahs_2021_improvement()
    test_midas_days_and_record_safety()
    test_midas_baseline_and_rounding()
    test_midas_copy_reset()
    print("PASS: HIT-6 / MIBS-4 / MIDAS")

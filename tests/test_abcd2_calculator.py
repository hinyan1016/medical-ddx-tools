"""abcd2_calculator.html の5つのスコアを各原著の配点と照合する。

2026-12-13 改訂箇所の照合
- Ildstad F, et al. 2021, Table 1（PMID 33708373、全文）で同側内頸動脈狭窄と急性期DWIの配点を確認。
- Kelly PJ, et al. 2016（PMID 27751555、抄録 Findings）で同側の狭窄と7日以内の脳卒中との関連を確認。
- NICE NG128 1.1.5–1.1.6 で紹介時期とスコア使用の制限を確認。
- pubmed_verify.py --file abcd2_calculator.html で12件のPMIDの実在を確認。
- 血圧の入力範囲と上下の整合性チェックは画面上の入力規則。ABCDとABCD2の閾値は従来どおり。

2026-12-24 改訂箇所の照合（画面は 2026-12-21 の 29c42764 で変更。配点・閾値は変更なし）
- 患者の点数に「低・中・高リスク」の区分を付けなくなった（NICE NG128：スコアで緊急度を判断しない）。
  区分は研究集団の成績表としてだけ残るので、区分の境界はその表で照合する。
- 点数の横には、点数にかかわらず直ちに紹介する案内と、急性期梗塞・同側狭窄・反復の注意が出る。
- 脳画像に「判定が不明・読影待ち」が加わった。画像を使う ABCD2-I と ABCD3-I は計算しない。
- 配点と区分の成績は PubMed の抄録で再確認（PMID 15993230、17258668、20634480、20934388）。

原典:
- ABCD: Rothwell PM, et al. Lancet 2005;366:29-36.
  年齢60以上1、血圧（収縮期>140 または 拡張期≥90）1、片側脱力2／脱力なしの言語障害1、
  持続60分以上2／10–59分1。最大6点。
- ABCD2: Johnston SC, et al. Lancet 2007;369:283-92.
  ABCD の血圧を ≥140/90 とし、糖尿病1を加える。最大7点。
  区分：0–3 低（2日1.0%）、4–5 中（4.1%）、6–7 高（8.1%）。
- ABCD2-I: Giles MF, et al. Stroke 2010;41:1907-13. CT または DWI の梗塞に3点。最大10点。
- ABCD3 / ABCD3-I: Merwick A, et al. Lancet Neurol 2010;9:1060-9.
  dual TIA 2点（ABCD3、最大9点）。さらに同側頸動脈狭窄≥50% 2点・DWI異常 2点（ABCD3-I、最大13点）。
"""
from __future__ import annotations

import random
import re

from calc_browser import fill, open_tool, text

# 画面のボタン位置（data-idx）と、患者の所見との対応
AGE = {"lt60": 0, "ge60": 1}
CLIN = {"weakness": 0, "speech": 1, "other": 2}
DUR = {"ge60": 0, "10to59": 1, "lt10": 2}
DM = {False: 0, True: 1}
DUAL = {False: 0, True: 1}
IMG = {"dwi_pos": 0, "dwi_neg": 1, "ct_pos": 2, "ct_neg": 3, "none": 4, "unknown": 5}
CAR = {False: 0, True: 1, "none": 2, "unknown": 3}


def ref_scores(f):
    """原著どおりの配点で5つのスコアを計算する。計算できないものは None。"""
    age = 1 if f["age"] == "ge60" else 0
    clin = {"weakness": 2, "speech": 1, "other": 0}[f["clin"]]
    dur = {"ge60": 2, "10to59": 1, "lt10": 0}[f["dur"]]
    sbp, dbp = f["bp"]
    bp_abcd = 1 if (sbp > 140 or dbp >= 90) else 0
    bp_abcd2 = 1 if (sbp >= 140 or dbp >= 90) else 0
    abcd = age + bp_abcd + clin + dur
    abcd2 = age + bp_abcd2 + clin + dur + (1 if f["dm"] else 0)
    infarct = {"dwi_pos": 3, "ct_pos": 3, "dwi_neg": 0, "ct_neg": 0}.get(f["img"])
    abcd2i = None if infarct is None else abcd2 + infarct
    abcd3 = abcd2 + (2 if f["dual"] else 0)
    dwi = {"dwi_pos": 2, "dwi_neg": 0}.get(f["img"])
    car = None if f["car"] in ("none", "unknown") else (2 if f["car"] else 0)
    abcd3i = None if (dwi is None or car is None) else abcd3 + dwi + car
    return dict(abcd=abcd, abcd2=abcd2, abcd2i=abcd2i, abcd3=abcd3, abcd3i=abcd3i)


def ref_band(abcd2):
    if abcd2 <= 3: return "低リスク"
    if abcd2 <= 5: return "中リスク"
    return "高リスク"


# 原著の抄録にある成績。ABCD2：2日以内（Johnston 2007）、ABCD：7日以内（Rothwell 2005）
ABCD2_RISK = {"低リスク": ("1.0%", "34%"), "中リスク": ("4.1%", "45%"), "高リスク": ("8.1%", "21%")}
ABCD_RISK = [["5点未満", "0.4%", "274人（73%）"], ["5点", "12.1%", "66人（18%）"], ["6点", "31.4%", "35人（9%）"]]

REFER = "点数にかかわらず直ちに専門医に紹介"


def check_guidance(page, f, where):
    """点数の高低によらない紹介の案内と、所見に応じた注意が過不足なく出ることを確かめる。"""
    shown = text(page, where)
    assert "持続・再発したら直ちに脳卒中の救急対応" in shown, (where, shown)
    assert REFER in shown, (where, shown)
    assert ("急性期梗塞あり。脳梗塞として直ちに専門評価" in shown) == (f["img"] == "dwi_pos"), (f, shown)
    assert ("同側内頸動脈の50%以上の狭窄を確認" in shown) == (f["car"] is True), (f, shown)
    assert ("7日以内の反復あり" in shown) == f["dual"], (f, shown)
    for band in ABCD2_RISK:
        assert band not in shown, (where, shown)


def click(page, item, idx):
    page.locator(f'#itemBody button[data-item="{item}"][data-idx="{idx}"]').click()


def apply(page, f):
    click(page, "age", AGE[f["age"]])
    click(page, "clin", CLIN[f["clin"]])
    click(page, "dur", DUR[f["dur"]])
    click(page, "dm", DM[f["dm"]])
    click(page, "dual", DUAL[f["dual"]])
    click(page, "img", IMG[f["img"]])
    click(page, "car", CAR[f["car"]])
    fill(page, "#sbp", f["bp"][0])
    fill(page, "#dbp", f["bp"][1])


def read_table(page):
    """スコア表（ABCD, ABCD2, ABCD2-I, ABCD3, ABCD3-I の順）を読む。"""
    out = {}
    keys = ["abcd", "abcd2", "abcd2i", "abcd3", "abcd3i"]
    cells = page.locator("#scoreBody td.num").all_inner_texts()
    assert len(cells) == 5, cells
    for key, cell in zip(keys, cells):
        m = re.match(r"\s*(\d+)\s*/", cell)
        out[key] = int(m.group(1)) if m else None
    return out


BP_CASES = [(120, 70), (139, 89), (140, 80), (141, 80), (130, 90), (150, 95)]


def check(page, f):
    apply(page, f)
    exp = ref_scores(f)
    got = read_table(page)
    assert got == exp, f"{f}: expected {exp}, got {got}"
    assert text(page, "#heroScore") == str(exp["abcd2"])
    # 区分名は患者の点数に付けない（29c42764）。代わりに出る案内を照合する。
    check_guidance(page, f, "#heroPill")
    check_guidance(page, f, "#summaryBox")
    assert f"ABCD2: {exp['abcd2']}/7" in text(page, "#summaryBox")
    done = sum(v is not None for v in exp.values())
    assert text(page, "#abc-done") == f"5種類のうち{done}種類を算出済み"


def test_abcd_family_boundaries():
    with open_tool("abcd2_calculator.html") as page:
        # 入力前はどのスコアも計算しない
        assert read_table(page) == dict(abcd=None, abcd2=None, abcd2i=None, abcd3=None, abcd3i=None)
        base = dict(age="lt60", clin="other", dur="lt10", dm=False, dual=False, img="dwi_neg", car=False, bp=(120, 70))
        check(page, base)
        # ABCD と ABCD2 で血圧基準が違うところ（140/≤89 は ABCD 0点・ABCD2 1点）
        for bp in BP_CASES:
            check(page, dict(base, bp=bp))
        # 最大値：ABCD 6、ABCD2 7、ABCD2-I 10、ABCD3 9、ABCD3-I 13
        worst = dict(age="ge60", clin="weakness", dur="ge60", dm=True, dual=True, img="dwi_pos", car=True, bp=(160, 95))
        check(page, worst)
        assert read_table(page) == dict(abcd=6, abcd2=7, abcd2i=10, abcd3=9, abcd3i=13)
        # CT のみ：ABCD2-I は計算、ABCD3-I は計算しない
        check(page, dict(worst, img="ct_pos"))
        check(page, dict(worst, img="ct_neg"))
        # 画像なし・頸動脈未評価
        check(page, dict(worst, img="none"))
        check(page, dict(worst, car="none"))
        # 脳画像・頸動脈の判定保留：画像を使うスコアだけを止め、未施行とは書き分ける
        check(page, dict(worst, img="unknown"))
        assert read_table(page) == dict(abcd=6, abcd2=7, abcd2i=None, abcd3=9, abcd3i=None)
        assert "脳画像（判定保留）" in text(page, "#scoreBody")
        assert "DWI（判定保留）" in text(page, "#scoreBody")
        assert "未施行" not in text(page, "#scoreBody")
        check(page, dict(worst, car="unknown"))
        # 区分の境界 3/4 と 5/6
        for clin, dur, dm in (("speech", "10to59", False), ("speech", "10to59", True), ("weakness", "10to59", True), ("weakness", "ge60", True)):
            check(page, dict(base, age="ge60", clin=clin, dur=dur, dm=dm))


def test_published_risk_tables():
    """研究集団の成績表。区分の境界と値を原著の抄録と照合し、患者の点数で行を強調しないことも確かめる。"""
    with open_tool("abcd2_calculator.html") as page:
        def rows(body):
            return [r.locator("td").all_inner_texts() for r in page.locator(f"{body} tr").all()]

        def check_tables():
            table = rows("#abcd2Body")
            assert [r[0] for r in table] == list(ABCD2_RISK)
            covered = []
            for name, points, risk, share in table:
                lo, hi = map(int, re.fullmatch(r"(\d)〜(\d)点", points).groups())
                for s in range(lo, hi + 1):
                    assert ref_band(s) == name, (s, name)
                    covered.append(s)
                assert (risk, share) == ABCD2_RISK[name]
            assert covered == list(range(8))
            assert rows("#abcdBody") == ABCD_RISK
            assert page.locator("tr.current").count() == 0

        check_tables()
        apply(page, dict(age="ge60", clin="weakness", dur="ge60", dm=True, dual=True, img="dwi_pos", car=True, bp=(160, 95)))
        check_tables()


def test_abcd_family_random_combinations():
    rng = random.Random(20261125)
    with open_tool("abcd2_calculator.html") as page:
        for _ in range(60):
            f = dict(
                age=rng.choice(list(AGE)), clin=rng.choice(list(CLIN)), dur=rng.choice(list(DUR)),
                dm=rng.choice([False, True]), dual=rng.choice([False, True]),
                img=rng.choice(list(IMG)), car=rng.choice(list(CAR)), bp=rng.choice(BP_CASES),
            )
            check(page, f)


def test_bp_input_safety():
    with open_tool("abcd2_calculator.html") as page:
        assert page.is_disabled("#copyBtn")
        apply(page, dict(age="ge60", clin="speech", dur="10to59", dm=True,
                         dual=False, img="dwi_neg", car=False, bp=(140, 80)))
        for systolic, diastolic in [(80, 140), (90, 90), (140.5, 80), (130, 89.5),
                                     (301, 85), (120, 19), ("1e2", 75)]:
            fill(page, "#sbp", systolic)
            fill(page, "#dbp", diastolic)
            assert all(v is None for v in read_table(page).values())
            assert text(page, "#badge_bp") == "要確認"
            assert text(page, "#bpError")
            assert page.is_disabled("#copyBtn")
            assert "要確認" in text(page, "#summaryBox")
            assert text(page, "#heroScore") == "—"
            assert "血圧を確認してください" in text(page, "#heroPill")
            assert REFER in text(page, "#heroPill")
            assert not page.locator("tr.current").count()
        fill(page, "#sbp", 140)
        fill(page, "#dbp", 89)
        assert read_table(page)["abcd2"] == 5
        assert page.is_enabled("#copyBtn")
        assert not text(page, "#bpError")
        page.click("#resetBtn")
        assert not page.locator('#itemBody [aria-pressed="true"]').count()
        assert text(page, "#badge_bp") == "未入力"
        assert page.is_disabled("#copyBtn")


def test_carotid_territory_and_record():
    with open_tool("abcd2_calculator.html") as page:
        apply(page, dict(age="lt60", clin="other", dur="lt10", dm=False,
                         dual=False, img="dwi_neg", car=True, bp=(120, 70)))
        assert read_table(page)["abcd3i"] == 2
        assert "虚血領域と同側に50%以上の狭窄あり" in text(page, "#summaryBox")
        click(page, "car", 3)
        selected = page.locator('button[data-item="car"][aria-pressed="true"]')
        assert selected.count() == 1 and selected.get_attribute("data-idx") == "3"
        assert read_table(page) == dict(abcd=0, abcd2=0, abcd2i=0, abcd3=0, abcd3i=None)
        assert "判定保留" in text(page, "#summaryBox")
        assert "オッズ比4.7" not in text(page, "#warningArea")
        assert page.is_enabled("#copyBtn")
        page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value:{
          writeText: async () => {throw Error('blocked')}
        }}); document.execCommand = () => false""")
        page.click("#copyBtn")
        assert "コピーできません" in text(page, "#copyStatus")
        click(page, "car", 0)
        assert read_table(page)["abcd3i"] == 0
        assert not text(page, "#copyStatus")
        # 「点数で緊急度を判断しない」は、記録文では紹介の案内に、画面では注意欄に移った（29c42764）
        assert REFER in text(page, "#summaryBox")
        assert "点数だけで緊急度を決めない" in text(page, "#warningArea")


if __name__ == "__main__":
    test_abcd_family_boundaries()
    test_published_risk_tables()
    test_abcd_family_random_combinations()
    test_bp_input_safety()
    test_carotid_territory_and_record()
    print("PASS: ABCD / ABCD2 / ABCD2-I / ABCD3 / ABCD3-I")

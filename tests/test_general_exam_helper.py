"""一般診察所見 記載補助ツールの主訴パック・34疾患・一括入力・基準値アシスト・略語出力・検索を検証する。"""
from __future__ import annotations

import re

from playwright.sync_api import expect, sync_playwright

from calc_browser import ROOT, open_tool


def answer_dialog(page, selector, accept):
    """確認ダイアログを1回だけ受諾または取消し、表示された文面を返す。"""
    messages = []

    def handle(dialog):
        messages.append(dialog.message)
        if accept:
            dialog.accept()
        else:
            dialog.dismiss()

    page.once("dialog", handle)
    page.locator(selector).click()
    assert len(messages) == 1, f"{selector}: 確認ダイアログが出ていない"
    return messages[0]


def qsofa(rr, sbp, altered=False):
    """参照実装。Singer 2016（JAMA 315:801）：呼吸数22以上、収縮期血圧100以下、意識変容（GCS 15未満）に各1点。"""
    return int(rr >= 22) + int(sbp <= 100) + int(altered)


def news2_spo2_scale1(spo2):
    """参照実装。NEWS2 Chart 1 の SpO₂ スケール1（RCP 2017）。"""
    if spo2 <= 91:
        return 3
    if spo2 <= 93:
        return 2
    if spo2 <= 95:
        return 1
    return 0


def test_es5_syntax_compatibility():
    html = (ROOT / "general_exam_helper.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert len(scripts) >= 2
    main_js = scripts[-1]
    assert not re.search(r"\b(const|let)\b", main_js), "ES6 const/let found in script"
    assert "=>" not in main_js, "Arrow function found in script"
    assert "`" not in main_js, "Template literal found in script"


def test_guides_syndromes_and_links_valid():
    with open_tool("general_exam_helper.html") as page:
        g_buttons = page.locator("#guide-nav button[data-guide-index]")
        g_count = g_buttons.count()
        assert g_count == 34, f"Expected 34 guides, got {g_count}"

        s_buttons = page.locator("#syndrome-grid button[data-syndrome-index]")
        s_count = s_buttons.count()
        assert s_count == 6, f"Expected 6 syndromes, got {s_count}"

        # Initial clean state: nothing selected, zero highlight classes
        assert page.locator(".field-hl, .vital-hl, .hl-primary, .hl-secondary").count() == 0
        assert page.locator("#focus-bar").is_hidden()

        # Verify every syndrome pack resolves highlights & sister tool hrefs
        for s in range(s_count):
            page.locator(f"#syndrome-choice-{s}").click()
            expect(page.locator("#focus-bar")).to_be_visible()
            assert page.locator("#syndrome-members .syndrome-member-chip").count() >= 5
            rel = page.locator("#guide-body .related-tool-box a")
            if rel.count():
                href = rel.first.get_attribute("href")
                assert (ROOT / href).exists(), f"Missing related tool: {href}"
            chips = page.locator("#focus-sys-chips .sys-jump-btn")
            for c in range(chips.count()):
                chips.nth(c).click()
                assert page.locator(".vital-hl, .field-hl").count() >= 1

        # Verify all 34 diseases resolve card jumps, highlights, and related tool hrefs
        for i in range(g_count):
            page.locator(f"#guide-choice-{i}").click()
            expect(page.locator("#focus-bar")).to_be_visible()
            rel = page.locator("#guide-body .related-tool-box a")
            if rel.count():
                href = rel.first.get_attribute("href")
                assert (ROOT / href).exists(), f"Missing related tool: {href}"
            card_links = page.locator("#guide-body .guide-links button")
            for k in range(card_links.count()):
                card_links.nth(k).click()
            chips = page.locator("#focus-sys-chips .sys-jump-btn")
            for c in range(chips.count()):
                chips.nth(c).click()
                assert page.locator(".vital-hl, .field-hl").count() >= 1, f"Guide {i} chip {c} had 0 highlights"


def test_syndrome_pack_overlap_and_member_switch():
    with open_tool("general_exam_helper.html") as page:
        # Select 急性胸痛パック
        page.locator("#syndrome-grid").get_by_role("button", name="急性胸痛パック").click()
        expect(page.locator("#focus-disease-name")).to_have_text("急性胸痛パック")
        # Overlap badge ("N疾患共通") should appear on shared vital/exam items
        assert page.locator(".hl-overlap-badge").count() >= 1
        # Clicking a constituent member chip switches to single disease view with EBPD cards
        page.locator("#syndrome-members").get_by_role("button", name="急性大動脈解離 の根拠を見る").click()
        expect(page.locator("#focus-disease-name")).to_have_text("急性大動脈解離")
        assert page.locator("#guide-body .guide-card").count() == 2


def test_bulk_normal_fill_and_undo():
    with open_tool("general_exam_helper.html") as page:
        page.locator("#guide-nav").get_by_role("button", name="急性腎盂腎炎").click()
        page.locator("#tab-limbs").click()

        # Record 1 abnormal finding manually first
        cva = page.locator(".field-hl-primary", has_text="肋骨脊柱角")
        cva.get_by_role("button", name="肋骨脊柱角叩打痛あり").click()

        # 診察済みかの確認を取り消せば、何も記録しない（未診察の正常化を防ぐ）
        message = answer_dialog(page, "#fill-hl-normal", accept=False)
        assert "診察して確認しましたか" in message
        assert "脊椎叩打痛なし" in message
        assert "肋骨脊柱角" not in message  # 記録済みの項目は対象にしない
        assert "脊椎叩打痛なし" not in page.locator("#preview").inner_text()
        expect(page.locator("#undo-bulk")).to_be_hidden()

        # Bulk fill highlighted unrecorded items (should fill 脊椎の叩打痛, NOT overwrite CVA)
        answer_dialog(page, "#fill-hl-normal", accept=True)
        expect(page.locator("#undo-bulk")).to_be_visible()
        preview = page.locator("#preview").inner_text()
        assert "肋骨脊柱角叩打痛あり" in preview
        assert "脊椎叩打痛なし" in preview

        # Undo should revert 脊椎叩打痛なし while keeping 肋骨脊柱角叩打痛あり
        page.locator("#undo-bulk").click()
        preview_after = page.locator("#preview").inner_text()
        assert "肋骨脊柱角叩打痛あり" in preview_after
        assert "脊椎叩打痛なし" not in preview_after

        # Bulk fill all unrecorded in limbs
        answer_dialog(page, "#fill-sys-normal", accept=True)
        expect(page.locator("#fill-sys-normal")).to_be_disabled()
        assert "肋骨脊柱角叩打痛あり" in page.locator("#preview").inner_text()

        # 問診で確かめる項目（悪寒戦慄など）は、診察の一括入力では「なし」にしない
        page.locator("#tab-general").click()
        rigor = page.locator(".field", has_text="悪寒戦慄（問診）")
        assert rigor.count() == 1
        message = answer_dialog(page, "#fill-sys-normal", accept=True)
        assert "悪寒戦慄" not in message
        assert "悪寒戦慄" not in page.locator("#preview").inner_text()


def test_vital_assist_compact_output_and_safety():
    with open_tool("general_exam_helper.html") as page:
        page.locator("#guide-nav").get_by_role("button", name="敗血症・菌血症").click()

        # Type vitals and ensure #value-temp keeps focus and triggers in-screen alerts
        page.locator("#value-sbp").fill("92")
        page.locator("#value-pulse").fill("110")
        page.locator("#value-rr").fill("24")
        temp = page.locator("#value-temp")
        temp.click()
        temp.type("38.8")
        assert page.evaluate("document.activeElement && document.activeElement.id") == "value-temp"
        page.locator("#value-spo2").fill("93")
        page.locator("#oxygen-0").click()

        assist_text = page.locator("#vital-assist").inner_text()
        # 意識変容を評価しないまま「2/3」と表示せず、2項目の該当数と未評価を分けて示す
        assert f"{qsofa(24, 92)}項目該当、未評価：意識変容" in assist_text
        assert "2/3" not in assist_text
        assert "単独で敗血症を診断・除外しません" in assist_text
        assert f"ショック指数 {110 / 92:.2f}" in assist_text
        assert "SpO₂・個別目標を確認（93%）" in assist_text

        # Ensure neither disease name nor alert strings leak into chart preview
        preview = page.locator("#preview").inner_text()
        assert "血圧 92/" not in preview  # dbp empty -> 収縮期血圧 92 mmHg
        assert "収縮期血圧 92 mmHg" in preview
        assert "敗血症・菌血症" not in preview
        assert "qSOFA" not in preview
        assert "ショック指数" not in preview

        # Switch to compact formats
        page.locator("#value-dbp").fill("60")
        page.locator("#format").select_option("compact-sections")
        compact_sec = page.locator("#preview").inner_text()
        assert "VS: BP 92/60, HR 110, BT 38.8, RR 24, SpO2 93%(RA)" in compact_sec

        page.locator("#tab-general").click()
        page.locator(".field-hl-primary", has_text="意識").get_by_role("button", name="呼びかけで開眼").click()
        page.locator("#format").select_option("compact-line")
        compact_line = page.locator("#preview").inner_text()
        assert "VS: BP 92/60" in compact_line
        assert " / Gen: 呼びかけで開眼" in compact_line
        assert "qSOFA" not in compact_line


def test_vital_alert_boundaries():
    """qSOFA の3項目、NEWS2 の SpO₂ 区分、意識異常の注意を境界値で確かめる。"""
    with open_tool("general_exam_helper.html") as page:
        page.locator("#guide-nav").get_by_role("button", name="敗血症・菌血症").click()
        assist = page.locator("#vital-assist")

        # 未入力を0点として数えない
        page.locator("#value-rr").fill("22")
        assert "1項目該当、未評価：収縮期血圧・意識変容" in assist.inner_text()

        for rr, sbp in [(21, 101), (22, 101), (21, 100), (22, 100)]:
            page.locator("#value-rr").fill(str(rr))
            page.locator("#value-sbp").fill(str(sbp))
            count = qsofa(rr, sbp)
            assert f"：{count}項目該当、未評価：意識変容" in assist.inner_text(), (rr, sbp)
            pill = assist.locator(".danger", has_text="qSOFA")
            assert pill.count() == (1 if count >= 2 else 0), (rr, sbp)

        for spo2 in (91, 92, 95, 96):
            page.locator("#value-spo2").fill(str(spo2))
            text = assist.inner_text()
            points = news2_spo2_scale1(spo2)
            assert ("SpO₂低値・直ちに" in text) == (points == 3), spo2
            assert ("SpO₂・個別目標を確認" in text) == (points in (1, 2)), spo2

        # 意識の異常は、qSOFA の該当数とは別に緊急の注意を出す
        assert "意識・気道・呼吸に関する異常所見" not in assist.inner_text()
        page.locator("#tab-general").click()
        page.locator(".field-hl-primary", has_text="意識").get_by_role("button", name="呼びかけで開眼").click()
        expect(page.locator("#safety-now")).to_contain_text("意識・気道・呼吸に関する異常所見")

        # 意識変容（GCS 15未満）を1項目として数える。0は「正常」、Noneは未入力
        cases = [(None, None, False, True), (0, None, False, True), (None, 0, False, True), (0, 0, False, False),
                 (0, 1, False, False), (1, None, True, False), (2, 3, True, False), (3, None, True, False),
                 (0, 2, True, False), (None, 3, True, False)]
        for eye, verbal, altered, pending in cases:
            page.locator("#tab-general").click()
            for group, want in (("general-1", eye), ("general-2", verbal)):
                # 選択済みのボタンは押すと外れるので、いったん全部外してから選ぶ
                chosen = page.locator(f"[id^='choice-{group}-'][aria-pressed='true']")
                while chosen.count():
                    chosen.first.click()
                if want is not None:
                    page.locator(f"#choice-{group}-{want}").click()
            page.locator("#tab-vitals").click()
            for rr, sbp in [(21, 101), (22, 101), (22, 100)]:
                page.locator("#value-rr").fill(str(rr))
                page.locator("#value-sbp").fill(str(sbp))
                count = qsofa(rr, sbp, altered)
                shown = assist.inner_text()
                assert f"：{count}項目該当" in shown, (eye, verbal, rr, sbp, shown)
                assert ("未評価：意識変容" in shown) == pending, (eye, verbal, shown)
                assert ("（意識変容を含む）" in shown) == altered, (eye, verbal, shown)
                assert "単独で敗血症を診断・除外しません" in shown
                pill = assist.locator(".danger", has_text="qSOFA")
                assert pill.count() == (1 if count >= 2 else 0), (eye, verbal, rr, sbp)


def test_search_tier_filter_and_mobile_ux():
    with open_tool("general_exam_helper.html") as page:
        # 1-second search
        page.locator("#guide-search").fill("肺塞栓")
        expect(page.locator("#guide-search-count")).to_contain_text("疾患 1件")
        expect(page.locator("#guide-nav").get_by_role("button", name="肺血栓塞栓症（PE）")).to_be_visible()
        expect(page.locator("#guide-nav").get_by_role("button", name="髄膜炎")).to_be_hidden()
        page.locator("#guide-search-clear").click()
        expect(page.locator("#guide-search")).to_have_value("")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.route(re.compile(r"^https?://"), lambda route: route.abort())
        page.goto((ROOT / "general_exam_helper.html").as_uri(), wait_until="load")

        expect(page.locator("#guide-nav")).to_be_hidden()
        # Mobile 1-second search renders clickable result chips
        page.locator("#guide-search").fill("きょうつう")
        expect(page.locator("#mobile-search-results")).to_be_visible()
        page.locator("#mobile-search-results").get_by_role("button", name="[パック] 急性胸痛パック").click()
        expect(page.locator("#focus-disease-name")).to_have_text("急性胸痛パック")

        # Mobile next-highlighted system button navigates cleanly with zero overflow
        expect(page.locator("#mobile-next-hl")).to_be_visible()
        before_title = page.locator("#section-title").inner_text()
        page.locator("#mobile-next-hl").click()
        after_title = page.locator("#section-title").inner_text()
        assert before_title != after_title
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

        # Reset clears everything cleanly
        page.locator("#mobile-system").select_option("5")
        answer_dialog(page, "#fill-sys-normal", accept=True)
        page.once("dialog", lambda d: d.accept())
        page.locator("#clear").click()
        expect(page.locator("#focus-bar")).to_be_hidden()
        expect(page.locator("#mobile-next-hl")).to_be_hidden()
        browser.close()


def test_mutual_improvements_abn_contradictions_search_and_emr_safe():
    with open_tool("general_exam_helper.html") as page:
        # Mutual header link & standard ICS base/footer present
        assert page.locator('a[href="neuro_exam_helper.html"]').count() >= 1
        assert page.locator("#ics-base").count() == 1
        assert page.locator("#ics-footer").count() == 1

        # 1-second direct exam search jumps directly to Murphy sign in abdomen
        page.locator("#guide-search").fill("Murphy")
        expect(page.locator("#exam-search-results")).to_be_visible()
        page.locator("#exam-search-results button").first.click()
        expect(page.locator("#section-title")).to_have_text("腹部")

        # Escape clears search
        page.locator("#guide-search").press("Escape")
        expect(page.locator("#guide-search")).to_have_value("")
        expect(page.locator("#exam-search-results")).to_be_hidden()

        # Select abdominal board-like rigidity + guarding normal -> triggers contradiction alert
        page.locator(".field", has_text="腹壁の緊張").get_by_role("button", name="板状硬あり").click()
        page.locator(".field", has_text="筋性防御").get_by_role("button", name="筋性防御なし").click()
        expect(page.locator("#contradiction-box")).to_be_visible()
        expect(page.locator("#abn-summary-box")).to_be_visible()
        assert "板状硬あり" in page.locator("#abn-summary-text").inner_text()
        assert "所見の組み合わせ確認" not in page.locator("#preview").inner_text()

        # Auto-resolve conflicting normal baseline
        page.locator("#resolve-contradictions").click()
        expect(page.locator("#contradiction-box")).to_be_hidden()

        # Prepending 【陽性所見まとめ】 puts positive summary at top of chart text
        page.locator("#chk-abn-header").check()
        assert page.locator("#preview").inner_text().startswith("【陽性所見まとめ】板状硬あり")

        # Check SpO2 subscript normalization & Ctrl+Enter copy interception
        page.locator("#tab-vitals").click()
        page.locator("#value-spo2").fill("96")
        page.locator("#section-note").fill("経過〜観察")
        page.evaluate("""() => {
            window.__copiedTexts = [];
            Object.defineProperty(navigator, 'clipboard', {
                value: {
                    writeText: function (t) {
                        window.__copiedTexts.push(t);
                        return Promise.resolve();
                    }
                },
                configurable: true
            });
        }""")
        page.locator("#copy").click()
        page.locator("#copy-abnormal").click()
        page.locator("#copy-one-line").click()
        page.keyboard.press("Control+Enter")

        copied = page.evaluate("window.__copiedTexts")
        assert len(copied) == 4
        assert "SpO2 96%" in copied[0]
        assert "SpO₂" not in copied[0]
        assert "経過-観察" in copied[0]
        assert copied[1] == "板状硬あり"
        assert " / " in copied[2]
        assert "SpO2 96%" in copied[3]

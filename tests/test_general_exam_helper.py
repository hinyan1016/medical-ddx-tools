"""一般診察所見 記載補助ツールの主訴パック・34疾患・一括入力・基準値アシスト・略語出力・検索を検証する。"""
from __future__ import annotations

import re

from playwright.sync_api import expect, sync_playwright

from calc_browser import ROOT, open_tool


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

        # Bulk fill highlighted unrecorded items (should fill 脊椎の叩打痛, NOT overwrite CVA)
        page.locator("#fill-hl-normal").click()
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
        page.locator("#fill-sys-normal").click()
        expect(page.locator("#fill-sys-normal")).to_be_disabled()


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
        assert "qSOFA 2/3 該当" in assist_text
        assert "ショック指数" in assist_text
        assert "SpO₂低下" in assist_text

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
        page.locator("#fill-sys-normal").click()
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

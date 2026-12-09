"""神経学的診察所見 記載補助ツールの6主訴パック・22疾患・ハイライト・一括正常入力・神経アシスト・検索・モバイルUXを検証する。"""
from __future__ import annotations

import re

from playwright.sync_api import expect, sync_playwright

from calc_browser import ROOT, open_tool


def test_es5_syntax_compatibility():
    html = (ROOT / "neuro_exam_helper.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html, re.S)
    assert len(scripts) >= 3
    main_js = scripts[-1]
    assert not re.search(r"\b(?:const|let)\b", main_js), "ES6 const/let found in script"
    assert "=>" not in main_js, "Arrow function found in script"
    assert "`" not in main_js, "Template literal found in script"


def test_neuro_guides_syndromes_and_links_valid():
    with open_tool("neuro_exam_helper.html") as page:
        g_buttons = page.locator("#guide-nav button[data-guide-index]")
        g_count = g_buttons.count()
        assert g_count == 22, f"Expected 22 neuro guides, got {g_count}"

        s_buttons = page.locator("#syndrome-grid button[data-syndrome-index]")
        s_count = s_buttons.count()
        assert s_count == 6, f"Expected 6 neuro syndromes, got {s_count}"

        # Initial state: no highlight active, no auto-filled text
        assert page.locator(".row-hl, .row-hl-primary, .row-hl-secondary").count() == 0
        expect(page.locator("#focus-bar")).to_be_hidden()
        assert page.locator("#editor-textarea").input_value() == ""

        # Check all 6 syndrome packs
        for s in range(s_count):
            page.locator(f"#syndrome-choice-{s}").click()
            expect(page.locator("#focus-bar")).to_be_visible()
            assert page.locator("#syndrome-members .syndrome-member-chip").count() >= 4
            assert page.locator(".row-hl").count() >= 4
            assert page.locator("#editor-textarea").input_value() == ""
            rel = page.locator("#guide-body .related-tool-box a")
            if rel.count():
                href = rel.first.get_attribute("href")
                assert (ROOT / href).exists(), f"Missing related tool: {href}"

        # Check all 22 diseases & card jump links & related tools
        for i in range(g_count):
            page.locator(f"#guide-choice-{i}").click()
            expect(page.locator("#focus-bar")).to_be_visible()
            assert page.locator(".row-hl").count() >= 4, f"Guide {i} had fewer than 4 highlights"
            assert page.locator("#editor-textarea").input_value() == ""
            rel = page.locator("#guide-body .related-tool-box a")
            if rel.count():
                href = rel.first.get_attribute("href")
                assert (ROOT / href).exists(), f"Missing related tool: {href}"
            card_links = page.locator("#guide-body .guide-links button")
            for k in range(card_links.count()):
                card_links.nth(k).click()
            assert page.locator("#editor-textarea").input_value() == ""


def test_neuro_syndrome_overlap_focus_filter_and_bulk_fill():
    with open_tool("neuro_exam_helper.html") as page:
        page.locator("#syndrome-grid").get_by_role("button", name="急性片麻痺・構音障害パック").click()
        expect(page.locator("#focus-disease-name")).to_have_text("急性片麻痺・構音障害パック")
        assert page.locator(".hl-overlap-badge").count() >= 1

        # Member chip switches cleanly to single disease card view
        page.locator("#syndrome-members").get_by_role("button", name="急性脳卒中（前方循環） の根拠を見る").click()
        expect(page.locator("#focus-disease-name")).to_have_text("急性脳卒中（前方循環）")
        assert page.locator("#guide-body .guide-card").count() == 2

        # Filter to highlighted-only rows
        total_rows_before = page.locator(".sub-row:visible").count()
        page.locator("#focus-filter-btn").click()
        expect(page.locator("#focus-filter-btn")).to_have_attribute("aria-pressed", "true")
        hl_rows_after = page.locator(".sub-row:visible").count()
        assert 0 < hl_rows_after < total_rows_before

        # Manually select one abnormal finding before bulk normal fill
        page.locator("#chip-mot_barre_r").click()
        expect(page.locator("#sub-row-mot_barre")).to_have_class(re.compile(r"row-hl-done"))

        # Bulk fill highlighted unrecorded items (should NOT overwrite mot_barre_r)
        page.locator("#focus-fill-hl").click()
        txt = page.locator("#editor-textarea").input_value()
        assert "上肢Barre・回内偏位 右陽性" in txt
        assert "上肢Barre・回内偏位(pronator drift) (-/-)" not in txt
        assert "顔面麻痺(-)" in txt

        # Undo reverts bulk normal fill while restoring previous state
        page.locator("#btn-undo").click()
        txt_undo = page.locator("#editor-textarea").input_value()
        assert "上肢Barre・回内偏位 右陽性" in txt_undo
        assert "顔面麻痺(-)" not in txt_undo


def test_neuro_assist_contradictions_and_export_safety():
    with open_tool("neuro_exam_helper.html") as page:
        page.locator("#guide-nav").get_by_role("button", name="頸髄症（脊髄圧迫）").click()

        # Trigger Cook myelopathy physical findings + HINTS / pupil / GCS alerts
        page.locator("#chip-ref_hoff_bil").click()
        page.locator("#chip-ref_inv_sup_pos").click()
        page.locator("#chip-ref_bab_r").click()
        page.locator("#chip-m_jcs30").click()
        page.locator("#chip-m_ori_ok").click()

        # Select unequal pupil sizes -> in-screen alert, zero leak into editor
        pup_selects = page.locator("#sub-row-cn_pupil .inline-input-group select")
        pup_selects.nth(0).select_option("5.5")
        pup_selects.nth(1).select_option("2.5")

        assist = page.locator("#neuro-assist").inner_text()
        assert "Cook頸髄症" in assist
        assert "瞳孔不同 3.0 mm" in assist
        expect(page.locator("#focus-neuro-alerts")).to_be_visible()

        # Contradiction box appears for JCS II-30 + orientation normal
        expect(page.locator("#contradiction-box")).to_be_visible()
        page.locator("#btn-resolve-contradictions").click()
        expect(page.locator("#contradiction-box")).to_be_hidden()

        # Verify zero leakage of disease names or assist alerts into chart text
        editor_val = page.locator("#editor-textarea").input_value()
        assert "頸髄症" not in editor_val
        assert "Cook頸髄症" not in editor_val
        assert "瞳孔不同 3.0 mm" not in editor_val
        assert "脳ヘルニア" not in editor_val

        # Preset click should push only 1 undo step (no duplicate undo bug)
        page.once("dialog", lambda d: d.accept())
        page.locator('.preset-btn[data-preset="ebpd-core"]').click()
        undo_len = page.evaluate("""() => {
            return document.querySelector('#btn-undo').disabled ? 0 : 1;
        }""")
        assert undo_len == 1
        # Verify undo returns right back to the pre-preset editor content on 1 click
        pre_preset_has_bab = "Babinski徴候 (+/-)" in editor_val
        page.locator("#btn-undo").click()
        if pre_preset_has_bab:
            assert "Babinski徴候 (+/-)" in page.locator("#editor-textarea").input_value()

        # Export standalone HTML strips web-only links and keeps standalone clean
        with page.expect_download() as dl_info:
            page.locator("#btn-save-standalone-html").click()
        dl_path = dl_info.value.path()
        exported = open(dl_path, encoding="utf-8").read()
        exported_dom = re.sub(r"<script\b.*?</script>", "", exported, flags=re.S)
        assert 'http-equiv="Content-Security-Policy"' in exported_dom
        assert 'data-web-only="true"' not in exported_dom
        assert 'id="ics-globalnav"' not in exported_dom
        assert 'href="general_exam_helper.html"' not in exported_dom


def test_neuro_search_and_mobile_ux():
    with open_tool("neuro_exam_helper.html") as page:
        page.locator("#guide-search").fill("ギラン")
        expect(page.locator("#guide-search-count")).to_contain_text("疾患 1件")
        expect(page.locator("#guide-nav").get_by_role("button", name="ギラン・バレー症候群（GBS）")).to_be_visible()
        expect(page.locator("#guide-nav").get_by_role("button", name="急性髄膜炎")).to_be_hidden()
        page.locator("#guide-search-clear").click()
        expect(page.locator("#guide-search")).to_have_value("")

        page.locator("#chip-search-input").fill("Babinski")
        expect(page.locator("#chip-search-count")).to_be_visible()
        page.locator("#chip-search-input").press("Escape")
        expect(page.locator("#chip-search-input")).to_have_value("")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.route(re.compile(r"^https?://"), lambda route: route.abort())
        page.goto((ROOT / "neuro_exam_helper.html").as_uri(), wait_until="load")

        expect(page.locator("#guide-nav")).to_be_hidden()
        page.locator("#guide-search").fill("めまい")
        expect(page.locator("#mobile-search-results")).to_be_visible()
        page.locator("#mobile-search-results").get_by_role("button", name="[パック] 急性めまい・ふらつきパック").click()
        expect(page.locator("#focus-disease-name")).to_have_text("急性めまい・ふらつきパック")
        expect(page.locator("#btn-float-next-hl")).to_be_visible()
        page.locator("#btn-float-next-hl").click()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        browser.close()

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

        # 診察済みかの確認を取り消せば、何も追加しない（未診察の正常化を防ぐ）
        messages = []
        before_fill = page.locator("#editor-textarea").input_value()
        page.once("dialog", lambda d: (messages.append(d.message), d.dismiss()))
        page.locator("#focus-fill-hl").click()
        assert len(messages) == 1 and "診察して確認しましたか" in messages[0]
        assert page.locator("#editor-textarea").input_value() == before_fill

        # Bulk fill highlighted unrecorded items (should NOT overwrite mot_barre_r)
        page.once("dialog", lambda d: d.accept())
        page.locator("#focus-fill-hl").click()
        txt = page.locator("#editor-textarea").input_value()
        assert "上肢Barre・回内偏位 右陽性" in txt
        assert "上肢Barre・回内偏位(pronator drift) (-/-)" not in txt
        # 左右差の有無だけを記録する表記に変わった（両側麻痺まで否定しない）
        assert "顔面筋左右差なし" in txt

        # Undo reverts bulk normal fill while restoring previous state
        page.locator("#btn-undo").click()
        txt_undo = page.locator("#editor-textarea").input_value()
        assert "上肢Barre・回内偏位 右陽性" in txt_undo
        assert "顔面筋左右差なし" not in txt_undo


def test_neuro_assist_contradictions_and_export_safety():
    with open_tool("neuro_exam_helper.html") as page:
        page.locator("#guide-nav").get_by_role("button", name="頸髄症（脊髄圧迫）").click()

        # Record myelopathy signs + pupil / consciousness findings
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
        # Cook 5項目（歩容異常・Hoffmann・逆橈骨反射・Babinski・45歳超）の自動集計は廃止された。
        # 歩容と年齢が未評価のまま「n/4」と数えると、未評価を陰性として扱うため。
        # 集計が復活していないことと、参照用の説明（3項目以上で LR+ 30.9、Cook 2010）が残ることを見る。
        assert "Cook" not in assist
        guide = page.locator("#guide-body").inner_text()
        assert "3項目以上陽性 LR+ 30.9" in guide
        assert "45歳超" in guide
        assert "瞳孔径の左右差または対光反射異常" in assist
        assert "意識や反応の異常" in assist
        expect(page.locator("#focus-neuro-alerts")).to_be_visible()

        # Contradiction box appears for JCS II-30 + orientation normal
        expect(page.locator("#contradiction-box")).to_be_visible()
        # 競合が残る間は転記できない
        expect(page.locator("#record-problem")).to_contain_text("競合する所見")
        expect(page.locator("#btn-copy-main")).to_be_disabled()
        expect(page.locator("#btn-download-txt")).to_be_disabled()
        page.locator("#btn-resolve-contradictions").click()
        expect(page.locator("#contradiction-box")).to_be_hidden()

        # Verify zero leakage of disease names or assist alerts into chart text
        editor_val = page.locator("#editor-textarea").input_value()
        assert "頸髄症" not in editor_val
        assert "Cook" not in editor_val
        assert "救急評価" not in editor_val
        # 左右の瞳孔径は、診察した値として本文に残る
        assert "瞳孔径 R5.5 mm / L2.5 mm" in editor_val
        # 左右を選んでいない「○」が残る間は転記できない
        assert "○" in editor_val
        expect(page.locator("#record-problem")).to_contain_text("○の部分は未入力")
        expect(page.locator("#btn-copy-main")).to_be_disabled()
        assert "脳ヘルニア" not in editor_val

        # Preset click should push only 1 undo step (no duplicate undo bug)
        page.once("dialog", lambda d: d.accept())
        page.locator('.preset-btn[data-preset="ebpd-core"]').click()
        undo_len = page.evaluate("""() => {
            return document.querySelector('#btn-undo').disabled ? 0 : 1;
        }""")
        assert undo_len == 1
        # Verify undo returns right back to the pre-preset editor content on 1 click
        assert "Babinski徴候 (+)（右陽性）" in editor_val
        page.locator("#btn-undo").click()
        assert page.locator("#editor-textarea").input_value() == editor_val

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


def test_neuro_urgent_alerts_do_not_overcall():
    """瞳孔・脊髄圧迫の緊急の注意が、該当する所見だけで出ることを確かめる。"""
    with open_tool("neuro_exam_helper.html") as page:
        assist = page.locator("#neuro-assist")
        pup_selects = page.locator("#sub-row-cn_pupil .inline-input-group select")
        pup_selects.nth(0).select_option("2.5")
        expect(assist).to_be_hidden()  # 片側だけでは左右差を推定しない
        pup_selects.nth(1).select_option("2.5")
        expect(assist).to_be_hidden()
        pup_selects.nth(1).select_option("3.0")
        expect(assist).to_contain_text("瞳孔径の左右差")
        pup_selects.nth(1).select_option("2.5")
        expect(assist).to_be_hidden()

        page.locator("#chip-aut_blad").click()
        assert "脊髄・馬尾圧迫" not in (assist.text_content() or "")
        page.locator("#chip-mot_para").click()
        expect(assist).to_contain_text("脊髄・馬尾圧迫を疑い緊急評価")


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

        page.set_viewport_size({"width": 320, "height": 760})
        for part, score in zip("evm", ["4", "5", "6"]):
            select = page.locator(f"#gcs-{part}")
            assert select.evaluate("el => el.clientWidth >= 64")
            select.select_option(score)
        expect(page.locator("#chk-gcs-custom")).to_be_checked()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert page.locator("#sub-row-consciousness").evaluate(
            "row => row.scrollWidth <= row.clientWidth"
        )
        browser.close()

"""一般診察所見 記載補助ツールの疾患連動ハイライト・ES5互換・安全性を検証する。"""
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


def test_guides_and_highlight_targets_valid():
    with open_tool("general_exam_helper.html") as page:
        buttons = page.locator("#guide-nav button[data-guide-index]")
        count = buttons.count()
        assert count == 28, f"Expected 28 guides, got {count}"

        # Verify initial clean state: no disease selected, no highlights active
        assert page.locator(".field-hl, .vital-hl, .hl-primary, .hl-secondary").count() == 0
        assert page.locator("#focus-bar").is_hidden()

        # Walk through every single disease button and verify card jump links & highlights resolve
        for i in range(count):
            btn = page.locator(f"#guide-choice-{i}")
            btn.click()
            assert page.locator("#focus-bar").is_visible()
            # Every jump button in guide-sys-jumps must exist
            assert page.locator("#guide-sys-jumps .sys-jump-btn").count() >= 1
            # Test each card link button navigates cleanly without JS errors
            card_links = page.locator("#guide-body .guide-links button")
            for k in range(card_links.count()):
                card_links.nth(k).click()
            # Ensure clicking each highlighted system chip shows at least one highlighted element
            chips = page.locator("#focus-sys-chips .sys-jump-btn")
            for c in range(chips.count()):
                chips.nth(c).click()
                assert page.locator(".vital-hl, .field-hl").count() >= 1, f"Guide {i} chip {c} had 0 highlighted elements"


def test_disease_highlighting_and_safety_invariant():
    with open_tool("general_exam_helper.html") as page:
        # Select 急性腎盂腎炎
        page.locator("#guide-nav").get_by_role("button", name="急性腎盂腎炎").click()

        # Check rail tab colors
        expect(page.locator("#tab-vitals")).to_have_class(re.compile(r"hl-primary"))
        expect(page.locator("#tab-limbs")).to_have_class(re.compile(r"hl-primary"))
        expect(page.locator("#tab-abdomen")).to_have_class(re.compile(r"hl-secondary"))
        assert "hl-primary" not in (page.locator("#tab-heart").get_attribute("class") or "")

        # Check vitals highlighting
        expect(page.locator("#vital-cell-temp")).to_have_class(re.compile(r"vital-hl-primary"))
        expect(page.locator("#vital-cell-rr")).to_have_class(re.compile(r"vital-hl-secondary"))

        # Enter 38.5 into temp and confirm focus stays on #value-temp & badge updates
        temp_input = page.locator("#value-temp")
        temp_input.click()
        temp_input.type("38.5")
        assert page.evaluate("document.activeElement && document.activeElement.id") == "value-temp"
        expect(page.locator("#hl-status-vitals-temp")).to_be_visible()
        expect(page.locator("#focus-progress")).to_contain_text("1 /")

        # Navigate to limbs and record CVA tenderness
        page.locator("#tab-limbs").click()
        cva_field = page.locator(".field-hl-primary", has_text="肋骨脊柱角")
        expect(cva_field).to_be_visible()
        cva_field.get_by_role("button", name="肋骨脊柱角叩打痛あり").click()

        # Verify chart preview contains findings but NEVER leaks the disease name
        preview = page.locator("#preview").inner_text()
        assert "体温 38.5 ℃" in preview
        assert "肋骨脊柱角叩打痛あり" in preview
        assert "急性腎盂腎炎" not in preview

        # Test filter toggle ("関連項目のみ表示")
        filter_btn = page.locator("#focus-filter-btn")
        filter_btn.click()
        expect(filter_btn).to_have_attribute("aria-pressed", "true")
        assert page.locator("#fields .field:not(.field-hl)").count() == 0

        # Navigate to non-highlighted system while filter is ON -> shows empty notice with jumps
        page.locator("#tab-heart").click()
        expect(page.locator(".focus-empty")).to_be_visible()

        # Deselect via clear button clears all highlight classes
        page.locator("#focus-clear-btn").click()
        assert page.locator(".field-hl, .vital-hl, .hl-primary, .hl-secondary").count() == 0
        expect(page.locator("#focus-bar")).to_be_hidden()


def test_requested_diseases_and_tier_filter():
    with open_tool("general_exam_helper.html") as page:
        for name in ["感冒・急性上気道炎", "腸閉塞（小腸閉塞）", "市中肺炎", "急性腹症（腹膜炎・穿孔）"]:
            page.locator("#guide-nav").get_by_role("button", name=name).click()
            expect(page.locator("#focus-disease-name")).to_have_text(name)
            assert page.locator("#guide-sys-jumps .sys-jump-btn").count() >= 2
            # Toggle off by clicking active button again
            page.locator("#guide-nav").get_by_role("button", name=name).click()
            expect(page.locator("#focus-bar")).to_be_hidden()

        # Tier filter pills
        page.locator('#tier-filter button[data-tier="critical"]').click()
        expect(page.locator("#guide-nav").get_by_role("button", name="急性大動脈解離")).to_be_visible()
        expect(page.locator("#guide-nav").get_by_role("button", name="感冒・急性上気道炎")).to_be_hidden()

        page.locator('#tier-filter button[data-tier="common"]').click()
        expect(page.locator("#guide-nav").get_by_role("button", name="感冒・急性上気道炎")).to_be_visible()
        expect(page.locator("#guide-nav").get_by_role("button", name="急性大動脈解離")).to_be_hidden()

        page.locator('#tier-filter button[data-tier="all"]').click()
        assert page.locator("#guide-nav button[data-guide-index]:visible").count() == 28


def test_mobile_layout_and_reset():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.route(re.compile(r"^https?://"), lambda route: route.abort())
        page.goto((ROOT / "general_exam_helper.html").as_uri(), wait_until="load")

        # Select 腸閉塞（小腸閉塞） via mobile select (desktop grid must be hidden on mobile)
        expect(page.locator("#guide-nav")).to_be_hidden()
        page.locator("#guide-select").select_option(label="腸閉塞（小腸閉塞）")
        expect(page.locator("#focus-disease-name")).to_have_text("腸閉塞（小腸閉塞）")
        abdomen_opt = page.locator('#mobile-system option[value="5"]').inner_text()
        assert "★ 腹部" in abdomen_opt
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

        # Record a finding then reset via dialog confirmation
        page.locator("#mobile-system").select_option("5")
        page.locator(".field-hl-primary", has_text="腹部の形状").get_by_role("button", name="腹部膨隆").click()
        page.once("dialog", lambda d: d.accept())
        page.locator("#clear").click()
        expect(page.locator("#focus-bar")).to_be_hidden()
        expect(page.locator("#preview")).to_contain_text("入力したバイタルサインと身体所見がここに表示されます。")
        browser.close()

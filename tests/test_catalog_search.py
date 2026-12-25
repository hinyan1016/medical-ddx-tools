"""診療ツール一覧の操作。ページと配布資料はローカルから応答する。"""
import os
from urllib.parse import urlparse

import pytest
from playwright.sync_api import sync_playwright

from calc_browser import ROOT


@pytest.fixture
def catalog():
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE"))
        page = browser.new_page(service_workers="block")
        page.set_default_timeout(3000)
        page.on("pageerror", lambda error: errors.append(str(error)))

        def serve(route):
            path = urlparse(route.request.url).path
            if path == "/":
                route.fulfill(path=ROOT / "index.html", content_type="text/html; charset=utf-8")
            elif path == "/handouts/manifest.json":
                route.fulfill(path=ROOT / "handouts/manifest.json", content_type="application/json")
            else:
                route.abort()

        page.route("**/*", serve)
        try:
            yield page
        finally:
            browser.close()
    assert not errors


def open_list(page, query=""):
    page.goto("http://localhost/" + query, wait_until="networkidle")
    assert page.locator("#loadStatus").is_hidden()


def test_directory(catalog):
    p = catalog
    open_list(p)
    # 先頭はテーマの入口。「すべて」から全件の一覧へ進む
    assert p.locator("#tileGrid [data-theme]").count() == 13
    assert p.locator("#catalog .card a[data-id]").count() == 0
    p.locator('[data-kind="all"]:visible').first.click()
    links = p.locator("#catalog .card a[data-id]").evaluate_all(
        "links => links.map(el => el.dataset.id)"
    )
    assert len(links) == len(set(links)) == int(p.locator("#count b").inner_text())
    assert any(link.startswith("handouts/") for link in links)
    assert all((ROOT / link / "index.html" if link.endswith("/") else ROOT / link).is_file()
               for link in links)


def test_search_sort_and_restore(catalog):
    p = catalog
    open_list(p)
    p.fill("#searchInput", "脳梗塞")
    assert p.locator("#sort option:checked").inner_text() == "関連の高い順"
    p.select_option("#sort", "name")
    assert p.locator(".section-head .n").inner_text() == "名前順"
    titles = p.locator("#catalog h3").all_text_contents()
    assert len(titles) > 1
    assert p.evaluate("""names => {
        const c = new Intl.Collator('ja', {numeric:true, sensitivity:'base'});
        return names.every((v,i) => !i || c.compare(names[i-1],v) <= 0);
    }""", titles)
    p.reload(wait_until="networkidle")
    assert p.locator("#catalog h3").all_text_contents() == titles
    p.select_option("#sort", "theme")
    p.click("#clearQ")
    assert p.locator("#sort option:checked").inner_text() == "テーマ別"


def test_japanese_input(catalog):
    p = catalog
    open_list(p)
    field = p.locator("#searchInput")
    field.focus()
    field.evaluate("""el => {
        el.dispatchEvent(new CompositionEvent('compositionstart'));
        el.value = 'めまい';
        el.dispatchEvent(new InputEvent('input', {isComposing:true}));
        el.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', isComposing:true}));
        el.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', isComposing:true}));
    }""")
    assert field.evaluate("el => document.activeElement === el && el.value === 'めまい'")
    field.dispatch_event("compositionend")
    assert "めまい" in p.locator("#chips").inner_text()
    field.press("Enter")
    # Enterのあとは結果の見出しへ移る
    heading = p.locator("#catalog .section-head h2").first
    assert "めまい" in heading.inner_text()
    assert heading.evaluate("el => document.activeElement === el")


def test_retry(catalog):
    p = catalog
    p.route("**/handouts/manifest.json", lambda route: route.fulfill(status=503))
    p.goto("http://localhost/?kind=handout", wait_until="networkidle")
    assert p.locator("#retryHandouts").is_visible()
    assert p.locator("#empty").is_hidden()
    p.unroute("**/handouts/manifest.json")
    p.click("#retryHandouts")
    p.wait_for_selector("#loadStatus", state="hidden")
    assert int(p.locator("#count b").inner_text()) > 0
    assert p.locator('[data-kind="handout"]').get_attribute("aria-pressed") == "true"


@pytest.mark.parametrize("width", [320, 390, 768, 1280])
def test_find_again(catalog, width):
    p = catalog
    p.set_viewport_size({"width": width, "height": 800})
    open_list(p, "?sort=name")
    assert p.locator("#jumpSearch").is_hidden()
    p.evaluate("window.scrollTo(0, 2000)")
    p.wait_for_function("window.scrollY > 1000")
    if width <= 640:
        # スマホ幅では検索欄が上に残るので、移動ボタンは出さない
        assert p.locator("#jumpSearch").is_hidden()
        assert p.locator("#searchInput").evaluate("""el => {
            const r = el.getBoundingClientRect();
            return r.top >= 0 && r.bottom <= innerHeight &&
                document.elementFromPoint(r.left + r.width / 3, r.top + r.height / 2) === el;
        }""")
        p.click("#searchInput")
    else:
        p.click("#jumpSearch")
    assert p.locator("#searchInput").evaluate("el => el === document.activeElement")
    p.fill("#searchInput", "頭痛　低Na")
    assert p.locator("#empty").is_visible()
    p.locator("#alternatives button").first.click()
    assert int(p.locator("#count b").inner_text()) > 0
    p.fill("#searchInput", "Z" * 100)
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if width < 640:
        p.click("#filterToggle")
        assert p.locator("#purposeFilter").is_visible()
        p.keyboard.press("Escape")
        assert p.locator("#purposeFilter").is_hidden()


def test_filters_and_pins(catalog):
    p = catalog
    open_list(p)
    p.fill("#searchInput", "ＡＢＣＤ２")
    pin = p.locator('[data-pin="abcd2_calculator.html"]')
    pin.click()
    p.click("#clearQ")
    assert p.locator('#pinGrid [data-id="abcd2_calculator.html"]').is_visible()
    p.locator('[data-kind="all"]:visible').first.click()
    p.click('[data-view="compact"]')
    p.reload(wait_until="networkidle")
    assert pin.get_attribute("aria-pressed") == "true"
    assert p.locator("#catalog.compact").count() == 1
    p.locator('[data-kind="handout"]:visible').first.click()
    p.fill("#searchInput", "ＡＢＣＤ２")
    p.click("#searchEverywhere")
    assert pin.is_visible()
    assert p.input_value("#searchInput") == "ＡＢＣＤ２"
    p.fill("#searchInput", "<b>用語</b>")
    assert p.locator("#chips b").count() == 0
    assert "<b>用語</b>" in p.locator("#chips").inner_text()

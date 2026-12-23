import os
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML_PATH = Path(__file__).resolve().parent / "bilateral_facial_palsy.html"
SHOT_DIR = (
    Path(os.environ["BFP_SHOT_DIR"])
    if os.environ.get("BFP_SHOT_DIR")
    else None
)

# 疾患カードの固定順。2026-12-21 の安全性見直し（SW v762）で独自の点数と順位は廃止され、
# 画面にも「鑑別は固定順」「順位や確率は示しません」と明記された。先頭＝最有力ではない。
EXPECTED_DISEASE_ORDER = [
    "gbs",
    "lyme",
    "sarcoid",
    "meningeal_ca",
    "pcnsl",
    "infection_other",
    "pons",
    "mg",
    "trauma",
    "congenital",
    "bell_bilateral",
]


def launch_browser(p):
    try:
        return p.chromium.launch(channel="msedge")
    except Exception:
        return p.chromium.launch()


def assert_no_horizontal_overflow(page, label):
    metrics = page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
    )
    assert metrics["sw"] <= metrics["iw"], (
        f"[{label}] horizontal overflow detected: scrollWidth={metrics['sw']} > innerWidth={metrics['iw']}"
    )


def disease_order(page):
    return page.evaluate(
        "() => Array.from(document.querySelectorAll('.ddx-card')).map(el => el.getAttribute('data-disease-id'))"
    )


def matched_tag_counts(page):
    return page.evaluate(
        "() => { var r = {}; document.querySelectorAll('.ddx-card').forEach(function(el){ r[el.getAttribute('data-disease-id')] = el.querySelectorAll('.match-tag').length; }); return r; }"
    )


def save_shot(page, filename):
    if SHOT_DIR is None:
        return
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOT_DIR / filename), full_page=False)


def test_bilateral_facial_palsy_tool():
    url = HTML_PATH.as_uri()

    with sync_playwright() as p:
        browser = launch_browser(p)
        try:
            # 1. Desktop 1280x800 full interactive & screenshot suite
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                permissions=["clipboard-read", "clipboard-write"],
            )
            page = context.new_page()
            console_errors = []
            page_errors = []
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(url, wait_until="load")
            assert_no_horizontal_overflow(page, "desktop_initial")
            save_shot(page, "desktop_top_1280.png")

            # Verify all 11 disease IDs exist in DOM
            assert disease_order(page) == EXPECTED_DISEASE_ORDER
            assert "鑑別は固定順で" in page.locator("body").inner_text()
            assert "順位や確率は示しません" in page.locator("body").inner_text()

            # Verify <details> explicit text & toggle (click + Space)
            details = page.locator("details.anat-details")
            summary = details.locator("summary")
            assert "クリック／タップで開閉" in summary.inner_text()
            assert not details.evaluate("el => el.open")

            summary.click()
            assert details.evaluate("el => el.open")
            svgs = details.locator("svg")
            assert svgs.count() == 2
            details.scroll_into_view_if_needed()
            save_shot(page, "anatomy_svgs_1280.png")

            summary.focus()
            page.keyboard.press("Space")
            assert not details.evaluate("el => el.open")
            page.keyboard.press("Enter")
            assert details.evaluate("el => el.open")
            summary.click()  # close before preset tests

            # 6プリセット：順序が入力で変わらないこと、想定疾患に決め手の所見が付くこと、
            # 個別の注意と危険警告（画面・サマリー）が出ることを確かめる。
            # 順位は検査しない。例えばライム病の例でも、固定順のためGBSのカードが先に並ぶ。
            preset_expectations = [
                ("gbs", "gbs", "髄液の蛋白細胞解離", "気道・球麻痺・呼吸予備能のアラート", "至急、気道・嚥下と呼吸・換気を評価"),
                ("lyme", "lyme", "血清ライム抗体/ペアCSF抗体指数陽性", "髄液細胞数 10〜50 /μL", "GBSや重症筋無力症なども考え"),
                ("sarcoid", "sarcoid", "前部ぶどう膜炎・耳下腺腫脹・微熱", "髄液細胞数 10〜50 /μL", "感染性髄膜炎などを速やかに鑑別"),
                ("pontine", "pons", "脳MRI 橋下部/脳幹病変", "脳幹病変を含む脳卒中の緊急評価", "直ちに脳卒中を含む救急評価へ"),
                ("mg", "mg", "MG関連検査のいずれかが陽性・異常", "気道・球麻痺・呼吸予備能のアラート", "至急、気道・嚥下と呼吸・換気を評価"),
                ("meningeal", "meningeal_ca", "悪性腫瘍既往・体重減少", "原因確定前の経験的全身ステロイド投与に関する注意", "感染性髄膜炎などを速やかに鑑別"),
            ]
            for preset_key, target_id, key_finding, expected_banner_substr, expected_warning in preset_expectations:
                page.click(f'.preset-btn[data-preset="{preset_key}"]')
                assert disease_order(page) == EXPECTED_DISEASE_ORDER, (
                    f"Preset {preset_key}: 固定順が崩れています"
                )
                target_text = page.locator(f'.ddx-card[data-disease-id="{target_id}"]').inner_text()
                assert "関連する所見あり" in target_text and key_finding in target_text, (
                    f"Preset {preset_key}: {target_id} に所見 '{key_finding}' が付いていません"
                )
                # 想定疾患に付く所見数は最多（髄膜播種とPCNSLのような同数は可）
                counts = matched_tag_counts(page)
                assert counts[target_id] == max(counts.values()), f"Preset {preset_key}: {counts}"
                assert expected_warning in page.locator("#step1-feedback").inner_text()
                assert expected_warning in page.locator("#later75").inner_text()
                preset_summary = page.locator("#summary-text").input_value()
                assert "【優先評価】" in preset_summary and expected_warning in preset_summary
                assert "固定順。優先度や確率を示さず" in preset_summary
                body_text = page.locator("body").inner_text()
                assert expected_banner_substr in body_text, (
                    f"Preset {preset_key}: missing banner '{expected_banner_substr}'"
                )
                if preset_key == "gbs":
                    page.locator("#sec-step1").scroll_into_view_if_needed()
                    save_shot(page, "preset_gbs_1280.png")
                if preset_key == "pontine":
                    page.locator(".ddx-card").first.scroll_into_view_if_needed()
                    save_shot(page, "preset_pontine_1280.png")

            # Direct interaction: reset then click checkboxes & radios directly
            page.click("#btn-reset")
            assert page.locator("#selected-count-pill").inner_text() == "選択中の所見：0項目"
            assert "陰性または安全を意味するものではありません" in page.locator("#step1-feedback").inner_text()

            page.click('input[name="triage"][value="corneal_danger"]')
            page.click('input[name="triage"][value="high_trauma"]')
            page.click('input[name="onset"][value="congenital"]')
            page.click('input[name="finding"][value="csf_pleo_gt50"]')
            assert "角膜潰瘍・穿孔" in page.locator("#step1-feedback").inner_text()
            assert "ATLSに基づく外傷初期診療" in page.locator("#step1-feedback").inner_text()
            assert "髄液細胞数 > 50 /μL" in page.locator("#step5-feedback").inner_text()
            assert page.locator("#selected-count-pill").inner_text() == "選択中の所見：4項目"

            # Verify summary text has no 〜 / ～ and copy normalizes tilde
            summary_val = page.locator("#summary-text").input_value()
            assert "～" not in summary_val and "〜" not in summary_val
            assert "眼痛・充血・角膜リスクあり" in summary_val

            page.evaluate(
                "() => { window.__copiedText = ''; navigator.clipboard.writeText = function(t){ window.__copiedText = t; return Promise.resolve(); }; document.getElementById('summary-text').value += '\\nテスト〜～範囲'; }"
            )
            page.click("#btn-copy")
            copied = page.evaluate("() => window.__copiedText")
            assert "〜" not in copied and "～" not in copied and "テスト--範囲" in copied, (
                f"Clipboard tilde normalization failed: {copied!r}"
            )

            # Final reset check
            page.click("#btn-reset")
            assert page.locator("#selected-count-pill").inner_text() == "選択中の所見：0項目"

            assert not console_errors, f"Console errors: {console_errors}"
            assert not page_errors, f"Page errors: {page_errors}"
            context.close()

            # 2. Mobile 390x844 and narrow 360x800 checks
            for w, h, shot_name in [(390, 844, "mobile_390.png"), (360, 800, None)]:
                mctx = browser.new_context(viewport={"width": w, "height": h})
                mpage = mctx.new_page()
                m_errors = []
                mpage.on("pageerror", lambda err: m_errors.append(str(err)))
                mpage.goto(url, wait_until="load")
                mpage.click("details.anat-details summary")
                assert mpage.locator("details.anat-details").evaluate("el => el.open")
                mpage.click('.preset-btn[data-preset="gbs"]')
                assert_no_horizontal_overflow(mpage, f"mobile_{w}x{h}")
                if shot_name:
                    mpage.evaluate("window.scrollTo(0, 0)")
                    save_shot(mpage, shot_name)
                assert not m_errors, f"Mobile {w}x{h} errors: {m_errors}"
                mctx.close()
        finally:
            browser.close()


if __name__ == "__main__":
    test_bilateral_facial_palsy_tool()
    print("ALL PLAYWRIGHT CHECKS PASSED")

"""カルテ用コピー文の「詳細版／簡潔版」切り替え（共通スクリプト #ics-copymode）を確かめる。

- 共通スクリプトは全ツールで同一の内容であること
- 各ツールが JS の例外なく開け、ICSCopy が使えること
- 整形の規則（\\u0001 の行は詳細版だけ、\\u0002 の行は簡潔版だけ）
- 実際のツールで切り替えると表示とコピー文が変わり、選択が保存されること
"""
from __future__ import annotations

import re

import pytest

from calc_browser import ROOT, open_tool, text

SNIP = re.compile(r'<style id="ics-copymode-style">.*?</script>', re.S)
TOOLS = sorted(p.name for p in ROOT.glob("*.html") if 'id="ics-copymode"' in p.read_text(encoding="utf-8"))


def test_snippet_is_identical_everywhere():
    assert len(TOOLS) >= 10
    snippets = {name: SNIP.search((ROOT / name).read_text(encoding="utf-8")).group(0) for name in TOOLS}
    first = snippets[TOOLS[0]]
    diff = [name for name, s in snippets.items() if s != first]
    assert not diff, f"共通スクリプトが他と違う: {diff}"


@pytest.mark.parametrize("name", TOOLS)
def test_tool_loads_with_copymode(name):
    with open_tool(name) as page:
        assert page.evaluate("typeof window.ICSCopy") == "object"
        assert page.evaluate("ICSCopy.mode()") == "full"


def test_format_rules():
    with open_tool(TOOLS[0]) as page:
        raw = page.evaluate(r"""() => ['見出し', ICSCopy.full('出典：A\n文献：B'), '', '', ICSCopy.brief('短い注'), '結果'].join('\n')""")
        full = page.evaluate("r => ICSCopy.format(r, 'full')", raw)
        brief = page.evaluate("r => ICSCopy.format(r, 'brief')", raw)
        assert full == "見出し\n出典：A\n文献：B\n\n\n結果"
        assert brief == "見出し\n\n短い注\n結果"
        assert "\u0001" not in full + brief and "\u0002" not in full + brief


def test_select_score_toggle_and_persist():
    with open_tool("select_score.html") as page:
        for idx in range(5):
            page.locator(f'#itemBody .seg[data-idx="{idx}"] button[data-opt="1"]').click()
        assert "出典：" in text(page, "#summaryBox")
        page.locator('.ics-copymode button[data-mode="brief"]').first.click()
        brief = text(page, "#summaryBox")
        assert "出典：" not in brief and "合計：" in brief
        assert page.locator('.ics-copymode button[data-mode="brief"]').first.get_attribute("aria-pressed") == "true"
        # 選択は localStorage に保存される（全ツール共通のキー）
        assert page.evaluate("localStorage.getItem('ics-copy-mode')") == "brief"
        page.locator('.ics-copymode button[data-mode="full"]').first.click()
        assert page.evaluate("ICSCopy.mode()") == "full"
        assert "出典：" in text(page, "#summaryBox")


def test_cave_brief_drops_citation():
    with open_tool("cave_score.html") as page:
        page.evaluate("ICSCopy.setMode('brief')")
        assert "AHA/ASA" not in text(page, "#summaryBox")
        page.evaluate("ICSCopy.setMode('full')")
        assert "AHA/ASA" in text(page, "#summaryBox")

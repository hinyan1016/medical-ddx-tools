"""評価スケールの共通部品（_src/scales/engine.js）の操作を、代表のページで確かめる。

引き継ぎ・前回との比較・数字キー・Enter・一括入力と取り消し・手で選んだ点とのずれ・印刷の見え方。
点数そのものの検査は test_scales.py。
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def browser():
    exe = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(**({"executable_path": exe} if exe else {}))
        except Exception:  # noqa: BLE001 同梱のChromiumがないPCでは、入っているChromeを使う
            b = p.chromium.launch(channel="chrome")
        yield b
        b.close()


@pytest.fixture()
def opened(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
    page = ctx.new_page()
    page.set_default_timeout(3000)
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def go(slug: str):
        page.goto((ROOT / f"{slug}.html").as_uri())
        return page

    yield go
    ctx.close()
    assert not errors, errors


def sel(page):
    return page.evaluate("ICSScale.state().sel")


def test_carry_over_reaches_target(opened):
    page = opened("gcs_score")
    page.evaluate("ICSScale.set({e:3,v:4,m:5})")
    page.click('#go a[data-to="sofa_score.html"]')
    page.wait_for_url("**/sofa_score.html*")
    assert page.input_value("#f-gcs") == "12"
    assert "前の画面から引き継ぎました：" in page.inner_text("#carry")
    assert "#" not in page.url
    assert page.evaluate("ICSScale.result().total") == 2
    page.click("#carryX")
    assert page.input_value("#f-gcs") == ""
    assert page.is_hidden("#carry")


def test_compare_with_pasted_record(opened):
    page = opened("nihss_score")
    page.evaluate("ICSScale.set({i1a:2,i1b:1})")
    page.click("#fill")
    before = page.evaluate("ICSScale.text()")
    page.evaluate("ICSScale.set({i1a:1,i1b:1})")
    page.click("#fill")
    page.click(".cmp summary")
    page.fill("#prev", before)
    out = page.inner_text("#dif")
    assert "前回 3点 → 今回 2点" in out and "-1点" in out
    assert "1a 意識水準：2 → 1" in out and "1b" not in out
    assert "前回比：3点 → 2点（-1；1a 2→1）" in page.evaluate("ICSScale.text()")
    page.fill("#prev", "関係のない文")
    assert "読み取れませんでした" in page.inner_text("#dif")
    assert "前回比" not in page.evaluate("ICSScale.text()")


@pytest.mark.parametrize("pasted", ["GCS：14点（E4V4M6）", "E4V4M6", "GCS 14（E4V4M6）"])
def test_compare_gcs_notations(opened, pasted):
    page = opened("gcs_score")
    page.evaluate("ICSScale.set({e:3,v:4,m:5})")
    page.click(".cmp summary")
    page.fill("#prev", pasted)
    out = page.inner_text("#dif")
    assert "前回 14点 → 今回 12点" in out and "-2点" in out


def test_digit_keys(opened):
    page = opened("nihss_score")
    page.keyboard.press("1")
    page.wait_for_timeout(300)
    page.keyboard.press("2")
    page.wait_for_timeout(300)
    assert sel(page)[:3] == [1, 2, -1]
    page.click('#md [data-m="quick"]')
    page.keyboard.press("0")
    page.keyboard.press("1")
    assert sel(page)[:5] == [1, 2, 0, 1, -1]


def test_enter_moves_between_fields(opened):
    page = opened("sofa_score")
    page.click("#f-pao2")
    page.keyboard.type("80")
    page.keyboard.press("Enter")
    assert page.evaluate("document.activeElement.id") == "f-fio2"
    page.keyboard.type("50")
    page.keyboard.press("Enter")
    assert page.evaluate("document.activeElement.id") == "f-pltn"


def test_fill_rest_and_undo(opened):
    page = opened("nihss_score")
    page.evaluate("ICSScale.set({i1a:1})")
    page.click("#fill")
    assert -1 not in sel(page) and page.inner_text("#rv") == "1"
    assert page.is_hidden("#fillbox")
    page.click("#toast button")
    assert sel(page)[0] == 1 and set(sel(page)[1:]) == {-1}
    assert page.is_visible("#fillbox")


def in_view(page, css):
    """下の帯（#dock）に隠れずに全体が見えているか"""
    top, bottom, dock = page.evaluate(
        "q=>{const r=document.querySelector(q).getBoundingClientRect();return [r.top,r.bottom,document.querySelector('#dock').getBoundingClientRect().top]}", css)
    return top >= 0 and bottom <= dock + 1


def test_dock_button_leads_to_missing_item(opened):
    page = opened("nihss_score")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.inner_text("#db") == "結果へ"
    page.click('#md [data-m="quick"]')
    page.evaluate("ICSScale.set({i1a:0,i1b:0,i1c:0,i2:0,i3:0,i5a:0,i5b:0,i6a:0,i6b:0,i7:0,i8:0,i9:0,i10:0,i11:0})")
    page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
    assert page.inner_text("#db") == "未入力へ" and not in_view(page, "#i-i4")
    page.click("#db")
    assert in_view(page, "#i-i4")
    page.click("#i-i4 [data-o='0']")
    assert page.inner_text("#db") == "コピー"


def test_dock_button_leads_to_empty_field(opened):
    page = opened("renal_function")
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#i-sex [data-o='0']")
    page.fill("#f-age", "70")
    page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
    page.click("#db")
    assert page.evaluate("document.activeElement.id") == "f-cr" and in_view(page, "#f-cr")


def test_revealed_question_comes_into_view(opened):
    page = opened("cam_icu")
    page.set_viewport_size({"width": 390, "height": 664})
    page.click("#i-rass [data-o='4']")
    page.wait_for_timeout(100)
    k = page.evaluate("ICSScale.result().missK[0]")
    assert in_view(page, f'[data-k="{k}"]')


def test_group_heading_waits_for_its_questions(opened):
    page = opened("hbv_reactivation_flow")
    shown = lambda: page.locator("#its .gh").evaluate_all("a=>a.filter(x=>x.offsetParent).length")  # noqa: E731
    assert shown() == 1
    page.click("#i-ag [data-o='0']")
    assert shown() == 2


def test_hand_pick_shows_mismatch_and_bad_values(opened):
    page = opened("sofa_score")
    page.fill("#f-pltn", "8")
    assert page.evaluate("ICSScale.result().total") == 2
    page.click("#i-coag [data-o='0']")
    assert "入力した値からの判定は 2点、選んだのは 0点です。" in page.inner_text("#i-coag .auto")
    page.fill("#f-gcs", "12.5")
    page.keyboard.press("Tab")
    assert page.inner_text("#e-gcs") == "整数で入力してください。"
    page.fill("#f-gcs", "18")
    page.keyboard.press("Tab")
    assert "入力できる範囲は 3-15" in page.inner_text("#e-gcs")


def test_question_flow_sets_answer(opened):
    page = opened("mrs_score")
    page.click('#fm [data-m="flow"]')
    for _ in range(6):
        if not page.locator("#flow [data-a]").count():
            break
        page.click("#flow [data-a] >> nth=0")
    assert sel(page)[0] >= 0 and page.is_visible("#flow .fr")
    page.click("#flow [data-back]")
    assert sel(page)[0] == -1


def test_update_notice_does_not_reload_while_entering(opened):
    page = opened("nihss_score")
    assert page.evaluate("document.documentElement.hasAttribute('data-dirty')") is False
    page.evaluate("ICSScale.pick('i1a',1)")
    assert page.evaluate("document.documentElement.hasAttribute('data-dirty')") is True


def test_print_views(opened):
    page = opened("nihss_score")
    page.evaluate("ICSScale.set({i1a:1,i1b:2})")
    page.emulate_media(media="print")
    assert page.is_visible("#rv") and page.is_visible("#i-i1a .ans") and page.is_visible("#i-i1a .sc")
    for hidden in ("#ics-globalnav", "#dock", "#outb", "#doc", "#prs", ".swb"):
        assert page.is_hidden(hidden), hidden
    page.evaluate("document.querySelector('#sheet details').open=true;document.body.classList.add('sheetonly')")
    assert page.is_visible("#sheet table") and page.is_hidden("#rv")
    assert page.is_hidden("#doc > section:first-child")


def test_switcher_search(opened):
    page = opened("nihss_score")
    page.click("#swb")
    page.fill("#swq", "ＳＯＦＡ")
    names = page.locator("#swl a").evaluate_all("a=>a.map(x=>x.getAttribute('href'))")
    assert "sofa_score.html" in names and "nihss_score.html" not in names
    page.fill("#swq", "ありえない言葉")
    assert "見つかりませんでした" in page.inner_text("#swl")
    page.keyboard.press("Escape")
    assert page.is_hidden("#sw")


@pytest.mark.parametrize("width,height", [(1366, 650), (1280, 720), (960, 600)])
def test_copy_button_stays_in_sight(opened, width, height):
    """PCの2列の配置では、画面が低くても、どこまで送っても、コピーのボタンが見えている。"""
    page = opened("nihss_score")
    page.set_viewport_size({"width": width, "height": height})
    page.evaluate("SCALE.items.forEach(function(i){ICSScale.pick(i.id,0)})")
    for y in (0, 260, 900):
        page.evaluate("y=>window.scrollTo(0,y)", y)
        page.wait_for_timeout(60)
        seen = page.evaluate("""()=>{var r=document.querySelector('#copy').getBoundingClientRect();
          return [r.top>=0&&r.bottom<=innerHeight, [r.top+4,r.bottom-4].every(function(y){return document.elementFromPoint(r.left+r.width/2,y)===document.querySelector('#copy')})]}""")
        assert seen == [True, True], (y, seen)


def test_copy_failure_is_told(opened):
    """コピーできない環境では、画面の下の知らせに出し、文を選んだ状態にする。"""
    page = opened("mrs_score")
    page.evaluate("ICSScale.pick(SCALE.items[0].id,1)")
    page.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true});document.execCommand=function(){return false}")
    page.click("#copy")
    page.wait_for_function("!document.querySelector('#toast').hidden")
    assert "コピーできませんでした" in page.inner_text("#toast")
    assert page.evaluate("String(getSelection()).trim()===document.querySelector('#txt').textContent.trim()")


@pytest.mark.parametrize("slug", ["gamma_calculator", "nihss_score"])
def test_reset_returns_to_first_view(opened, slug):
    """入力を消した後の開き方は、読み込み直後と同じ。任意の長い一覧（γ計算の薬）が開いたままにならない。"""
    page = opened(slug)
    look = "Array.from(document.querySelectorAll('.it.open')).map(function(e){return e.id}).join()"
    first = page.evaluate(look)
    if slug == "gamma_calculator":
        assert first == ""
        page.click("#i-drug .it-t")
        assert page.evaluate(look) == "i-drug"
    page.click("#reset")
    assert page.evaluate(look) == first


@pytest.mark.parametrize("width", [390, 360])
def test_reset_seven_choices_in_one_line(opened, width):
    """0-5とNTの7択は、点数だけの表示のとき、スマートフォンでも1段に並ぶ。"""
    page = opened("mrc_sum_score")
    page.set_viewport_size({"width": width, "height": 800})
    if not page.evaluate("ICSScale.state().quick"):
        page.click('#md button[data-m="quick"]')
    tops = page.evaluate(
        "Array.from(document.querySelectorAll('#i-sr .op')).map(function(b){var r=b.getBoundingClientRect();return [Math.round(r.top),Math.round(r.width)]})"
    )
    assert len(tops) == 7 and len({t for t, _ in tops}) == 1, tops
    assert min(w for _, w in tops) >= 34, tops


def test_mismatch_between_value_and_choice_is_told(opened):
    """値を入れたあとに違う答えを選ぶと、項目・結果・コピー文で知らせ、直せば消える。"""
    page = opened("sf_syncope_rule")
    page.evaluate("ICSScale.set({chf:0,ht_v:40,ecg:0,dys:0,sbp:80})")
    row = page.locator("#i-low")
    row.locator(".bs button").nth(0).click()
    note = row.locator(".auto")
    assert note.is_visible() and "ng" in (note.get_attribute("class") or "").split()
    assert "入力した値からの判定は 「あり」、選んだのは 「なし」です。" in note.inner_text()
    assert "値と選んだ答えが違います。" in page.inner_text("#warn")
    assert "S 収縮期血圧90 mmHg未満（値からは「あり」、選択は「なし」）" in page.inner_text("#warn")
    assert "値と選んだ答えが違う項目：S 収縮期血圧90 mmHg未満（値からは「あり」、選択は「なし」）" in page.evaluate("ICSScale.text()")
    assert page.evaluate("ICSScale.result().value") == "判定を保留"
    assert page.inner_text("#rv") != "低リスク"
    row.locator(".bs button").nth(1).click()
    assert note.is_hidden()
    assert "値と選んだ答えが違います" not in page.inner_text("#warn")
    assert "値と選んだ答えが違う項目：" not in page.evaluate("ICSScale.text()")


def test_say_and_sayb_copy_modes(opened):
    """詳細版の say と簡潔版の sayB が、sum・calc・pick のすべてで切り替わり、** も消える。"""
    # sum（SOFAの前回点数からの変化）
    page = opened("sofa_score")
    page.evaluate("ICSScale.set({base:1,resp:0,pltn:8,liver:0,cardio:0,cns:0,renal:0})")
    full_t = page.evaluate("ICSScale.text()")
    assert "もとの点数 1点からの変化 +1点" in full_t and "もとの点数 1から+1" not in full_t
    page.click('.ics-copymode button[data-mode="brief"]')
    brief_t = page.evaluate("ICSScale.text()")
    assert "もとの点数 1から+1" in brief_t and "もとの点数 1点からの変化" not in brief_t
    page.click('.ics-copymode button[data-mode="full"]')

    # calc（R.copy を使わない計算ページ）
    page = opened("renal_function")
    page.evaluate("""() => {
      var orig = SCALE.compute;
      SCALE.compute = function(C, R) {
        var o = orig.call(this, C, R);
        if (o && o.value) { o.say = '**詳細版の補足**'; o.sayB = '簡潔版の補足'; }
        return o;
      };
    }""")
    page.evaluate("ICSScale.set({sex:'m',age:60,cr:1})")
    full_t = page.evaluate("ICSScale.text()")
    assert "詳細版の補足" in full_t and "**" not in full_t and "簡潔版の補足" not in full_t
    page.click('.ics-copymode button[data-mode="brief"]')
    brief_t = page.evaluate("ICSScale.text()")
    assert "簡潔版の補足" in brief_t and "詳細版の補足" not in brief_t
    page.click('.ics-copymode button[data-mode="full"]')

    # pick（1つ選ぶ分類ページ）
    page = opened("mrs_score")
    page.evaluate("SCALE.compute = function(){ return { say: '**詳細の追記**', sayB: '簡潔の追記' }; }")
    page.evaluate("ICSScale.pick(SCALE.items[0].id, 1)")
    full_t = page.evaluate("ICSScale.text()")
    assert "詳細の追記" in full_t and "**" not in full_t and "簡潔の追記" not in full_t
    page.click('.ics-copymode button[data-mode="brief"]')
    brief_t = page.evaluate("ICSScale.text()")
    assert "簡潔の追記" in brief_t and "詳細の追記" not in brief_t

    # sayB が「、」や「（」で始まるときは余分な半角空白を入れない（sum・calc）
    page = opened("cha2ds2vasc_score")
    page.evaluate("ICSScale.set({chf:0,htn:0,dm:0,stroke:0,vasc:0,sex:'f',age:64})")
    page.click('.ics-copymode button[data-mode="brief"]')
    brief_t = page.evaluate("ICSScale.text()")
    assert " 、" not in brief_t and "、CHA2DS2-VA 0点" in brief_t
    page.click('.ics-copymode button[data-mode="full"]')

    page = opened("lipid_target")
    page.evaluate("ICSScale.set({st:'n',cad:0,fh:1,tc:310,hdl:50,tg:120,fa:0})")
    page.click('.ics-copymode button[data-mode="brief"]')
    brief_t = page.evaluate("ICSScale.text()")
    assert " 、" not in brief_t and "、紹介を考える値：" in brief_t
    page.click('.ics-copymode button[data-mode="full"]')

    page = opened("fena_calculator")
    page.evaluate("ICSScale.set({diu:0,cr:2.0,ucr:100,sna:140,una:100,bun:50,uun:500})")
    page.click('.ics-copymode button[data-mode="brief"]')
    brief_t = page.evaluate("ICSScale.text()")
    assert " （FENa：" not in brief_t and "（FENa：" in brief_t
    page.click('.ics-copymode button[data-mode="full"]')


def test_red_note_clears_when_condition_gone(opened):
    """食い違いが解消される（合う答えを選ぶ・未選択に戻す・値を消す）と、赤い注意も消える。"""
    page = opened("sofa_score")
    page.fill("#f-pltn", "8")
    page.click("#i-coag [data-o='0']")
    note = page.locator("#i-coag .auto")
    assert note.is_visible() and "ng" in (note.get_attribute("class") or "").split()
    assert "値と選んだ答えが違います" in page.inner_text("#warn")

    # 1. 「値を入れる」表示で値に合う答えを選ぶと、赤い注意は隠れ結果の注意も消える
    page.click("#i-coag [data-o='2']")
    assert note.is_hidden() and "ng" not in (note.get_attribute("class") or "").split()
    assert "値と選んだ答えが違います" not in page.inner_text("#warn")

    # 2. 「基準を読みながら」表示で食い違い→合う答えを選ぶと、赤が外れて通常案内に変わる
    page.click('#md [data-m="detail"]')
    page.click("#i-coag .it-t")
    page.click("#i-coag [data-o='0']")
    page.wait_for_timeout(300)
    page.click("#i-coag .it-t")
    assert note.is_visible() and "ng" in (note.get_attribute("class") or "").split()
    page.click("#i-coag [data-o='2']")
    page.wait_for_timeout(300)
    page.click("#i-coag .it-t")
    assert note.is_visible() and "ng" not in (note.get_attribute("class") or "").split()
    assert "入力した値から 2点 と判定しました。" in note.inner_text()
    assert "値と選んだ答えが違います" not in page.inner_text("#warn")

    # 3. 未選択に戻す（.clr）と注意自体が隠れる
    page.click("#i-coag [data-o='0']")
    page.wait_for_timeout(300)
    page.click("#i-coag .it-t")
    assert note.is_visible() and "ng" in (note.get_attribute("class") or "").split()
    page.click("#i-coag .clr")
    assert note.is_hidden()
    assert "値と選んだ答えが違います" not in page.inner_text("#warn")

    # 4. 入力欄を空にすると注意が隠れる
    page.fill("#f-pltn", "8")
    page.click("#i-coag [data-o='0']")
    page.wait_for_timeout(300)
    page.click("#i-coag .it-t")
    assert note.is_visible() and "ng" in (note.get_attribute("class") or "").split()
    page.fill("#f-pltn", "")
    assert note.is_hidden()
    assert "値と選んだ答えが違います" not in page.inner_text("#warn")

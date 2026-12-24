"""脳波所見作成ツール：Noteの sharp transients（鋭一過性波）と局在入力を実ブラウザで検査する。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def reset_ui(page):
    page.evaluate("(function(){ S = defaults(); syncStatic(); renderStItems(); renderFindings(); update(); })()")


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1280, 'height': 800})
        # file:// では Service Worker を登録できないので、その通知だけは数えない
        page.on('pageerror', lambda e: None if 'ServiceWorkerRegistration' in str(e) else errors.append(str(e)))
        page.goto((ROOT / 'eeg_report_writer.html').as_uri())

        # Clipboard mock
        page.evaluate("""() => {
            window.writes = [];
            Object.defineProperty(navigator, 'clipboard', {
                value: { writeText: function (t) { window.writes.push(t); return Promise.resolve(); } }
            });
        }""")

        # 1) 既定では未チェック・#stPanel非表示・出力に出ない
        assert not page.is_checked('#s_nt_st')
        assert not page.is_visible('#stPanel')
        assert page.text_content('#output').strip() == ''

        # 2) #s_nt_st をチェックすると既定は空欄＋equivocal、normal判定でも警告なし
        page.check('#s_nt_st')
        assert page.is_visible('#stPanel')
        for k in ['side', 'loc', 'max', 'state', 'count']:
            assert page.input_value('#st_0_' + k) == '', k
        assert page.input_value('#st_0_interp') == 'equivocal'
        page.select_option('#s_cls', 'normal')
        assert page.evaluate("warnings()") == []

        out_ja = page.text_content('#output')
        assert 'Note：\n1) 鋭一過性波（sharp transients）' in out_ja, out_ja
        assert '鋭一過性波（sharp transients）は、現時点では確定的な鋭波・棘波とは判断しないが、再現性があれば鋭波と解釈しうる。' in out_ja, out_ja
        # 放電の有無は入力していないので「てんかん性放電を認めない」を補わない（53ad90e0）
        assert '正常脳波である。' in out_ja and 'てんかん性放電' not in out_ja, out_ja

        page.click('#lang_en')
        out_en = page.text_content('#output')
        assert 'Note:\n1) Sharp transients' in out_en, out_en
        assert 'This is a normal EEG.' in out_en and 'epileptiform' not in out_en, out_en
        assert 'The sharp transients are not considered definite sharp waves or spikes, but may be interpreted as sharp waves if reproducible.' in out_en, out_en

        page.click('#lang_mix')
        out_mix = page.text_content('#output')
        assert 'Note:\n1) Sharp transients' in out_mix, out_mix
        assert '鋭一過性波（sharp transients）は、現時点では確定的な鋭波・棘波とは判断しないが、再現性があれば鋭波と解釈しうる。' in out_mix, out_mix

        # 3) 局在の組み合わせ
        # 3a) L + temporal + max=F7 + sleep + count=2
        reset_ui(page)
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'L')
        page.select_option('#st_0_loc', 'temporal')
        page.fill('#st_0_max', 'F7')
        page.select_option('#st_0_state', 'sleep')
        page.fill('#st_0_count', '2')

        page.click('#lang_ja')
        ja_a = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、左側頭部（F7最大）、記録中2回、睡眠期' in ja_a, ja_a
        assert '睡眠期に左側頭部でみられた鋭一過性波（sharp transients）は、現時点では確定的な鋭波・棘波とは判断しないが、再現性があれば鋭波と解釈しうる。' in ja_a, ja_a
        assert 'のの' not in ja_a, ja_a
        # 回数が1以上の整数でなければ転記を保留し、直せば元の文に戻る
        page.fill('#st_0_count', '0')
        assert page.text_content('#output') == '転記保留\n鋭一過性波の回数を確認してください。', page.text_content('#output')
        assert all(page.is_disabled(b) for b in ['#copy-all', '#copy-findings', '#copy-interp'])
        page.fill('#st_0_count', '2')
        assert page.text_content('#output') == ja_a and not page.is_disabled('#copy-all')

        page.click('#lang_en')
        en_a = page.text_content('#output')
        assert '1) Sharp transients, L temporal (max. F7), twice, during sleep' in en_a, en_a
        assert 'The sharp transients over the left temporal region during sleep are not considered definite sharp waves or spikes, but may be interpreted as sharp waves if reproducible.' in en_a, en_a

        page.click('#lang_mix')
        mix_a = page.text_content('#output')
        assert '1) Sharp transients, L temporal (max. F7), twice, during sleep' in mix_a, mix_a
        assert '睡眠期に左側頭部でみられた鋭一過性波（sharp transients）は、現時点では確定的な鋭波・棘波とは判断しないが、再現性があれば鋭波と解釈しうる。' in mix_a, mix_a

        # 3b) RL + frontal + drowsy
        reset_ui(page)
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'RL')
        page.select_option('#st_0_loc', 'frontal')
        page.select_option('#st_0_state', 'drowsy')
        page.click('#lang_ja')
        ja_b = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、右優位の両側前頭部、傾眠期' in ja_b, ja_b
        assert '傾眠期に右優位の両側前頭部でみられた鋭一過性波（sharp transients）' in ja_b, ja_b
        page.click('#lang_en')
        en_b = page.text_content('#output')
        assert '1) Sharp transients, bilateral (R>L) frontal, during drowsiness' in en_b, en_b
        assert 'The sharp transients over the frontal regions bilaterally (right-predominant) during drowsiness' in en_b, en_b

        # 3c) BI + temporal + sleep
        reset_ui(page)
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'BI')
        page.select_option('#st_0_loc', 'temporal')
        page.select_option('#st_0_state', 'sleep')
        page.click('#lang_ja')
        ja_c = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、両側独立性、両側側頭部、睡眠期' in ja_c, ja_c
        assert '睡眠期に両側側頭部で独立してみられた鋭一過性波（sharp transients）' in ja_c, ja_c
        page.click('#lang_en')
        en_c = page.text_content('#output')
        assert '1) Sharp transients, bilateral independent temporal, during sleep' in en_c, en_c
        assert 'bilateral bilateral' not in en_c, en_c
        assert 'The bilateral independent sharp transients over the temporal regions during sleep' in en_c, en_c

        # 3d) vertex + side=L -> side ignored
        reset_ui(page)
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'L')
        page.select_option('#st_0_loc', 'vertex')
        page.click('#lang_ja')
        ja_d = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、頭蓋頂部' in ja_d, ja_d
        assert '左頭蓋頂部' not in ja_d, ja_d
        page.click('#lang_en')
        en_d = page.text_content('#output')
        assert '1) Sharp transients, vertex' in en_d, en_d
        assert 'The sharp transients over the vertex' in en_d, en_d

        # 3e) max=F7 alone (no side/loc)
        reset_ui(page)
        page.check('#s_nt_st')
        page.fill('#st_0_max', 'F7')
        page.click('#lang_ja')
        ja_e = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、F7最大' in ja_e, ja_e
        assert 'F7最大の鋭一過性波（sharp transients）' in ja_e, ja_e
        page.click('#lang_en')
        en_e = page.text_content('#output')
        assert '1) Sharp transients, max. F7' in en_e, en_e
        assert 'The sharp transients (max. F7)' in en_e, en_e

        # 4) 判読欄の扱い（equivocal / nonepi / none）
        reset_ui(page)
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'R')
        page.select_option('#st_0_loc', 'temporal')
        page.select_option('#st_0_interp', 'nonepi')
        page.click('#lang_ja')
        assert '右側頭部の鋭一過性波（sharp transients）は、てんかん性放電とは判断しない。' in page.text_content('#output')
        page.click('#lang_en')
        assert 'The sharp transients over the right temporal region are not considered epileptiform.' in page.text_content('#output')

        page.select_option('#st_0_interp', 'none')
        page.click('#lang_ja')
        out_none = page.text_content('#output')
        assert '【脳波所見】' in out_none and '【判読と推奨】' not in out_none, out_none
        assert not page.is_disabled('#copy-findings')
        assert page.is_disabled('#copy-interp')

        # 5) 複数部位の追加・削除・チェック解除/再チェック・loadSample('focal')
        reset_ui(page)
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'L')
        page.select_option('#st_0_loc', 'temporal')
        page.click("button:has-text('＋ 別の部位を追加')")
        assert page.locator('#sti1').count() == 1
        page.select_option('#st_1_side', 'R')
        page.select_option('#st_1_loc', 'frontal')
        page.select_option('#st_1_interp', 'nonepi')

        page.click('#lang_ja')
        multi_out = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、左側頭部' in multi_out, multi_out
        assert '2) 鋭一過性波（sharp transients）、右前頭部' in multi_out, multi_out
        assert '左側頭部の鋭一過性波（sharp transients）は、現時点では確定的な鋭波・棘波とは判断しないが、再現性があれば鋭波と解釈しうる。' in multi_out, multi_out
        assert '右前頭部の鋭一過性波（sharp transients）は、てんかん性放電とは判断しない。' in multi_out, multi_out

        # 削除で1件に戻る
        page.click('#sti1 button:has-text("削除")')
        assert page.locator('#sti1').count() == 0
        assert '右前頭部' not in page.text_content('#output')

        # チェック解除で非表示・出力消去、再チェックで復元
        page.uncheck('#s_nt_st')
        assert not page.is_visible('#stPanel')
        assert page.text_content('#output').strip() == ''
        page.check('#s_nt_st')
        assert page.is_visible('#stPanel')
        assert page.input_value('#st_0_side') == 'L' and page.input_value('#st_0_loc') == 'temporal'

        # loadSample('focal')
        page.evaluate("loadSample('focal')")
        assert page.evaluate("warnings()") == []
        focal_out = page.text_content('#output')
        assert '睡眠期の鋭一過性波（sharp transients）' in focal_out, focal_out
        assert '睡眠期の鋭一過性波（sharp transients）は、てんかん性放電とは判断しない。' in focal_out, focal_out

        # 6) ACNS 2021 体系でも Note・判読に出力される
        reset_ui(page)
        page.select_option('#s_school', 'acns')
        page.check('#s_nt_st')
        page.select_option('#st_0_side', 'L')
        page.select_option('#st_0_loc', 'anteriortemporal')
        page.click('#lang_ja')
        acns_out = page.text_content('#output')
        assert '1) 鋭一過性波（sharp transients）、左前側頭部' in acns_out, acns_out
        assert '左前側頭部の鋭一過性波（sharp transients）は、現時点では確定的な鋭波・棘波とは判断しないが、再現性があれば鋭波と解釈しうる。' in acns_out, acns_out

        # 7) コピー範囲とチルダ不使用の確認
        page.click('#copy-all')
        copied = page.evaluate("writes[writes.length - 1]")
        assert copied == acns_out, (copied, acns_out)
        assert '～' not in copied and '〜' not in copied

        # 8) レスポンシブ表示とアクセシビリティ（1280x800 & 390x844、2項目展開時）
        page.click("button:has-text('＋ 別の部位を追加')")
        for vw, vh in [(1280, 800), (390, 844)]:
            page.set_viewport_size({'width': vw, 'height': vh})
            check = page.evaluate("""() => {
                var overflow = document.documentElement.scrollWidth > window.innerWidth;
                var badTouch = [];
                var els = document.querySelectorAll('#stPanel select, #stPanel input, #stPanel button');
                for (var i = 0; i < els.length; i++) {
                    var r = els[i].getBoundingClientRect();
                    if (r.height < 44) badTouch.push(els[i].tagName + '#' + els[i].id + ':' + r.height);
                }
                var missingLbl = [];
                var inputs = document.querySelectorAll('#stPanel select, #stPanel input');
                for (var j = 0; j < inputs.length; j++) {
                    var id = inputs[j].id;
                    if (!id || !document.querySelector('label[for="' + id + '"]')) missingLbl.push(id || inputs[j].outerHTML);
                }
                return { overflow: overflow, badTouch: badTouch, missingLbl: missingLbl };
            }""")
            assert not check['overflow'], (vw, check)
            assert check['badTouch'] == [], (vw, check)
            assert check['missingLbl'] == [], (vw, check)

        browser.close()
    assert errors == [], errors
    print('OK: eeg_report_writer sharp transients 8項目')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

"""脳波所見作成ツール：判読の体系（Lüders 門下／ACNS 2021）の切り替えを実ブラウザで検査する。

2026-12-10：後頭部優位律動の組織化の段階と、持続的／間欠的徐波の読み分けは Lüders 門下の読み方で、
ACNS 2021（PMC8135051）にはない。ACNS 2021 を選んだときは Section A の項目で背景活動を書き、
組織化・徐波の持続性から脳症の程度や器質的異常を導く文を出さないことを確かめる。

2026-12-24：53ad90e0 で、Lüders 門下でも脳症の程度・器質的異常・発作型を自動では書かなくなった。
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

RUN = """(spec) => {
  S = defaults();
  var st = spec.S || {};
  for (var k in st) setPath(S, k, st[k]);
  var fs = spec.findings || [];
  for (var i = 0; i < fs.length; i++) {
    var f = newFinding(fs[i].cat);
    for (var q in fs[i]) f[q] = fs[i][q];
    S.findings.push(f);
  }
  var o = {};
  S.lang = 'ja'; o.findJa = buildText('findings'); o.interpJa = buildText('interp');
  S.lang = 'en'; o.findEn = buildText('findings'); o.interpEn = buildText('interp');
  S.lang = 'ja'; o.warn = warnings();
  return o;
}"""


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1280, 'height': 900})
        # file:// では Service Worker を登録できないので、その通知だけは数えない
        page.on('pageerror', lambda e: None if 'ServiceWorkerRegistration' in str(e) else errors.append(str(e)))
        page.goto((ROOT / 'eeg_report_writer.html').as_uri())

        def run(findings=None, **s):
            return page.evaluate(RUN, dict(findings=findings or [], S=s))

        slow = dict(cat='slow', cont='continuous', morph='irregular', band='delta', dist='regional', side='L', loc='temporal')
        sharp = dict(cat='epi', type='sharp', dist='regional', side='L', loc='temporal')

        # 1) 既定は Lüders 門下：組織化と持続性は所見に出る。判読は選んだ程度と、同じ部位の放電だけを書く
        r = run([slow, sharp], cls='moderate', pdrOrg='poor', pdrF1='8')
        assert '背景活動：後頭部優位律動 8 Hz、組織化軽度不良。' in r['findJa'], r
        assert '1) 持続的不規則デルタ波、局在性、左側頭部' in r['findJa'], r
        focal = '左側頭部に局在性の機能異常の可能性がある。同部位にてんかん性放電を認める。'
        assert r['interpJa'] == focal, r
        assert r['interpEn'] == 'Focal dysfunction is possible over the left temporal region, with epileptiform discharges in this region.', r
        assert 'EEG because of: poorly organized posterior dominant rhythm (8 Hz).' in r['findEn'], r
        r = run([slow, sharp], cls='moderate', pdrOrg='poor', pdrF1='8', diffDeg='mild')
        assert r['interpJa'] == '軽度のびまん性脳症を示唆する。\n' + focal, r

        # 2) 同じ入力で ACNS 2021：組織化・持続性・程度・器質的異常・発作型を書かない
        r = run([slow, sharp], school='acns', cls='moderate', pdrOrg='poor', pdrF1='8')
        both = r['findJa'] + r['interpJa']
        for w in ['組織化', '持続的', 'びまん性脳症', '器質的異常', '機能異常', '焦点発作']:
            assert w not in both, (w, r)
        assert '1) 不規則デルタ波、局在性、左側頭部' in r['findJa'], r
        assert '左側頭部にてんかん性放電を認める。' in r['interpJa'], r
        assert 'Epileptiform discharges are present over the left temporal region.' in r['interpEn'], r
        assert 'because of' not in r['findEn'] and 'organized' not in r['findEn'], r

        # 3) ACNS 2021 の背景活動：選んだ項目だけを Section A の順に書く
        r = run(school='acns', **{'ac.sym': 'sym', 'ac.theta': True, 'ac.delta': True, 'ac.pdr': 'present', 'ac.f1': '8.5',
                                    'ac.cont': 'cont', 'ac.react': 'reactive', 'ac.state': 'normal', 'ac.volt': 'normal', 'ac.ap': 'present'})
        assert r['findJa'] == ('背景活動：対称、優位周波数はシータ・デルタ帯域、後頭部優位律動あり（8.5 Hz）、連続（continuous）、反応性あり、'
                               '状態変化あり（正常なN2睡眠のK複合・紡錘波を伴う）、電位は正常、前後勾配（AP gradient）あり。'), r
        assert r['findEn'] == ('Background: symmetric; predominant background frequency theta/delta; posterior dominant rhythm present (8.5 Hz); '
                               'continuous; reactive; state changes present with normal stage N2 sleep transients; normal voltage; AP gradient present.'), r
        assert r['interpJa'] == '' and r['warn'] == [], r
        r = run(school='acns', **{'ac.pdr': 'absent'})
        assert r['findJa'] == '背景活動：後頭部優位律動なし。' and r['interpJa'] == '', r
        r = run(school='acns', **{'ac.breach': 'present', 'ac.breachLoc': '左前頭側頭部', 'ac.cape': 'absent'})
        assert r['findJa'] == '背景活動：CAPEなし、breach effectあり（左前頭側頭部）。', r
        # 何も選ばなければ背景活動の行を書かない
        r = run(school='acns')
        assert r['findJa'] == '' and r['interpJa'] == '', r

        # 4) burst-suppression の文は ACNS 2021 でも出る。程度は自動では書かず、手で選べば書く
        r = run(school='acns', **{'ac.cont': 'bs'})
        assert r['findJa'] == '背景活動：burst-suppression。', r
        assert r['interpJa'].startswith('burst-suppression（群発と平坦化の交互出現）を認め') and 'びまん性' not in r['interpJa'], r
        r = run(school='acns', diffDeg='marked', **{'ac.cont': 'bs'})
        assert '高度のびまん性脳症を示唆する。' in r['interpJa'], r
        r = run(school='acns', cls='normal', **{'ac.cont': 'bs'})
        assert any('判定が「正常」ですが' in w for w in r['warn']), r

        # 5) 周期性放電・発作の文は体系によらず同じ
        pd = dict(cat='epi', type='pd', dist='lateralized', side='R', loc='hemisphere', f1='1')
        sz = dict(cat='seiz', kind='eeg', dist='generalized', dur='20', count='1')
        a = run([pd, sz], cls='marked')
        b = run([pd, sz], cls='marked', school='acns')
        assert a['interpJa'] == b['interpJa'] and '周期性放電（LPDs）は' in a['interpJa'], (a, b)
        # 全般性・多焦点性のてんかん性放電：ACNS 2021 では存在だけを書く
        r = run([dict(cat='epi', type='swc', dist='generalized'), dict(cat='epi', type='spike', dist='multifocal')], school='acns')
        assert r['interpJa'] == '多焦点性のてんかん性放電を認める。\n全般性のてんかん性放電を認める。', r

        # 6) 出現率：ACNS 2021 では新しいカードが ACNS の区分になり、選ぶまで書かない
        page.evaluate("(function(){ S = defaults(); syncStatic(); renderFindings(); update(); })()")
        assert page.is_visible('#bgLuders') and not page.is_visible('#bgAcns')
        page.select_option('#s_school', 'acns')
        assert page.is_visible('#bgAcns') and not page.is_visible('#bgLuders')
        assert 'ACNS 2021：' in page.text_content('#schoolHint')
        page.click("button:has-text('＋ 徐波')")
        assert page.locator('#fc0 select[data-k="cont"]').count() == 0
        assert page.input_value('#fc0 select[data-k="prevT"]') == 'acns'
        assert page.locator('#fc0 select[data-k="prevT"] option[value="p"]').count() == 0
        assert page.input_value('#fc0 select[data-k="acat"]') == ''
        # 空のカードは転記を保留し、所見を選ぶと書く
        assert page.text_content('#pv0') == '確認待ち'
        assert page.text_content('#output').startswith('転記保留\n') and page.is_disabled('#copy-all')
        page.select_option('#fc0 select[data-k="morph"]', 'irregular')
        assert page.text_content('#pv0') == '不規則徐波'
        page.select_option('#fc0 select[data-k="acat"]', 'abundant')
        assert page.text_content('#pv0') == '不規則徐波、多発（abundant）'
        page.select_option('#ac_pdr', 'present')
        page.fill('#ac_f1', '9')
        page.check('input[data-s="ac.alpha"]')
        assert '背景活動：優位周波数はアルファ帯域、後頭部優位律動あり（9 Hz）。' in page.text_content('#output')
        # Lüders 門下に戻すと、持続性の選択と組織化の入力欄が戻る
        page.select_option('#s_school', 'luders')
        assert page.locator('#fc0 select[data-k="cont"]').count() == 1
        assert page.is_visible('#s_pdrOrg') and 'Lüders 門下の読み方：' in page.text_content('#schoolHint')
        assert '後頭部優位律動あり' not in page.text_content('#output')

        # 7) 記入例は Lüders 門下で読み込まれる（選択欄も戻る）
        page.select_option('#s_school', 'acns')
        page.evaluate("loadSample('focal')")
        assert page.input_value('#s_school') == 'luders' and page.is_visible('#bgLuders')
        assert '組織化軽度不良' in page.text_content('#output')

        # 8) 出現率だけを選んだ徐波は、その所見を書く。
        page.evaluate("(function(){ S = defaults(); syncStatic(); renderFindings(); update(); })()")
        page.select_option('#s_school', 'acns')
        page.click("button:has-text('＋ 徐波')")
        page.select_option('#fc0 select[data-k="acat"]', 'abundant')
        assert page.text_content('#pv0') == '徐波、多発（abundant）', page.text_content('#output')

        browser.close()
    assert errors == [], errors
    print('OK: eeg_report_writer 判読の体系 8項目')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

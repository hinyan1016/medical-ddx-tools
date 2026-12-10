"""脳波所見作成ツール：一部の項目だけを入力したときの出力を実ブラウザで検査する。

2026-12-10：未入力の項目が初期値（正常・覚醒・組織化良好・右側頭部・鋭波など）のまま
文になっていた不具合の再発防止。入力した項目だけが文になることを確かめる。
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

# 初期値のまま出てはいけない語（どの部分入力でも、選んでいなければ出ない）
NEVER_JA = ['正常', '覚醒', '組織化良好', '右', '側頭部', '鋭波', '間欠的', '不規則', 'デルタ', '焦点意識減損', 'ビデオ', '1回']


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

        def clean(r):
            both = r['findJa'] + r['interpJa']
            hit = [w for w in NEVER_JA if w in both]
            assert not hit, (hit, r)
            assert r['warn'] == [], r

        # 1) 何も入力しない：判定・背景活動・判読のどれも書かない
        r = run()
        assert r['findJa'] == '' and r['interpJa'] == '' and r['findEn'] == '' and r['interpEn'] == '', r
        clean(r)

        # 2) 空の所見カードを足しただけ：カードの種類だけを書く
        for cat, ja, en in [('slow', '1) 徐波', '1) Slow waves'), ('epi', '1) てんかん性放電', '1) Epileptiform discharges'),
                            ('asym', '1) 非対称性', '1) Asymmetry'), ('seiz', '1) 発作', '1) Seizure')]:
            r = run([dict(cat=cat)])
            assert r['findJa'] == ja and r['findEn'] == en, r
            clean(r)
        r = run([dict(cat='epi')])
        assert r['interpJa'] == 'てんかん性放電を認める。', r
        r = run([dict(cat='slow')])
        assert r['interpJa'] == '', r

        # 3) 背景活動：入力した項目だけ
        r = run(pdrF1='9')
        assert r['findJa'] == '背景活動：後頭部優位律動 9 Hz。' and r['findEn'] == 'Background: posterior dominant rhythm (9 Hz).', r
        r = run(pdrReact='good')
        assert r['findJa'] == '背景活動：後頭部優位律動、開眼で抑制される。', r
        r = run(pdrOrg='poor', pdrF1='8', pdrF2='9')
        assert r['findJa'] == '背景活動：後頭部優位律動 8-9 Hz、組織化軽度不良。', r
        assert '軽度のびまん性脳症を示唆する。' in r['interpJa'] and 'てんかん性放電を認めない' not in r['interpJa'], r
        r = run(special='bs')
        assert r['findJa'] == '背景活動：burst-suppression pattern。', r

        # 4) 記録状態だけ・判定だけ
        r = run(**{'st.awake': True, 'st.sleep': True})
        assert r['findJa'] == '記録中の状態：覚醒・睡眠' and r['findEn'] == 'State: Awake & Sleep' and r['interpJa'] == '', r
        r = run(cls='normal')
        assert r['findJa'] == '判定：正常' and r['interpJa'] == '正常脳波である。\n記録中に明らかなてんかん性放電を認めない。', r

        # 5) 徐波：部位・分布の一部だけ
        r = run([dict(cat='slow', side='L', loc='temporal')])
        assert r['findJa'] == '1) 徐波、左側頭部' and r['interpJa'] == '左側頭部の局在性の機能異常を示唆する。', r
        r = run([dict(cat='slow', dist='regional')])
        assert r['findJa'] == '1) 徐波、局在性' and r['interpJa'] == '局在性の機能異常を示唆する。', r
        r = run([dict(cat='slow', loc='temporal')])
        assert r['findJa'] == '1) 徐波、側頭部', r
        r = run([dict(cat='slow', cont='continuous', band='delta', side='R', loc='frontal')])
        assert r['findJa'] == '1) 持続的デルタ波、右前頭部' and r['interpJa'] == '右前頭部の器質的異常を示唆する。', r
        r = run([dict(cat='slow', max='T3')])
        assert r['findJa'] == '1) 徐波、T3最大' and r['interpJa'] == '', r

        # 6) てんかん性放電：部位がなければ「焦点発作」の部位を書かない
        r = run([dict(cat='epi', type='sharp', side='L', loc='temporal')])
        assert r['findJa'] == '1) 鋭波、左側頭部' and r['interpJa'] == '左側頭部から出現する焦点発作を示唆する。', r
        r = run([dict(cat='epi', type='spike', dist='regional')])
        assert r['findJa'] == '1) 棘波、局在性' and r['interpJa'] == '焦点発作を示唆する。', r
        r = run([dict(cat='epi', type='swc', dist='generalized')])
        assert r['interpJa'] == '全般性のてんかん性放電は、全般発作を示唆する。', r

        # 7) 周期性放電・律動性デルタ：分布がなければ L・G を付けない
        r = run([dict(cat='epi', type='pd', f1='1')])
        assert r['findJa'] == '1) 周期性放電（PDs、1 Hz）' and r['findEn'] == '1) Periodic discharges (PDs, 1 Hz)', r
        assert r['interpJa'] == '周期性放電（PDs）を認める。臨床的相関の検討を要する。', r
        r = run([dict(cat='slow', morph='rhythmic', band='delta')])
        assert r['findJa'] == '1) 律動性デルタ活動（RDA）' and 'LRDA' not in r['interpJa'] and 'GRDA' not in r['interpJa'], r
        r = run([dict(cat='epi', type='pd', dist='lateralized')])
        assert r['findJa'] == '1) 一側性周期性放電（LPDs）' and r['interpJa'].startswith('一側性周期性放電（LPDs）は、'), r

        # 8) 非対称：選んだ項目だけ
        r = run([dict(cat='asym', side='R', loc='frontotemporal')])
        assert r['findJa'] == '1) 非対称性：右前頭側頭部' and '皮質を含む' not in r['interpJa'], r
        r = run([dict(cat='asym', what='beta')])
        assert r['findJa'] == '1) 非対称性：速波の振幅低下' and r['interpJa'] == '', r
        r = run([dict(cat='asym', what='beta', side='R', loc='frontotemporal')])
        assert r['findJa'] == '1) 非対称性：右前頭側頭部の速波の振幅低下' and r['interpJa'] == '右前頭側頭部の皮質を含む器質的異常を示唆する。', r

        # 9) 発作時記録：種類・発作型・部位・回数・ビデオを決めつけない
        r = run([dict(cat='seiz', dur='60')])
        assert r['findJa'] == '1) 発作：持続60秒' and r['interpJa'] == '記録中に、発作が記録されている。', r
        clean(r)
        r = run([dict(cat='seiz', side='L', loc='temporal', count='2')])
        assert r['findJa'] == '1) 発作（2回）：左側頭部に起始' and r['interpJa'] == '記録中に、左側頭部から出現する発作が2回、記録されている。', r
        assert r['interpEn'] == 'Seizures (x2) arising from the left temporal region were recorded.', r
        r = run([dict(cat='seiz', kind='clin', sem_ja='動作停止')])
        assert r['findJa'] == '1) 臨床症状を伴う発作（electroclinical seizure）。臨床症状：動作停止', r
        assert r['interpJa'] == '記録中に、臨床症状を伴う発作が記録されている。' and r['interpEn'] == 'An electroclinical seizure was recorded.', r
        r = run([dict(cat='seiz', kind='noeeg')])
        assert r['interpJa'] == '臨床的イベントを記録したが、脳波変化を認めない。臨床的相関の検討を要する。', r

        # 10) 判定が未選択なら「てんかん性放電を認めない」を書かない。判定を選べば添える
        r = run([dict(cat='slow', side='R', loc='temporal')])
        assert 'てんかん性放電' not in r['interpJa'], r
        r = run([dict(cat='slow', side='R', loc='temporal')], cls='moderate')
        assert r['interpJa'].endswith('記録中に明らかなてんかん性放電を認めない。') and r['findJa'].startswith('判定：中等度異常\n'), r
        # 判定「正常」のまま異常所見を入れたら、従来どおり警告する
        r = run([dict(cat='epi', type='sharp')], cls='normal')
        assert any('判定が「正常」ですが' in w for w in r['warn']), r

        # 11) 画面：新しいカードの選択肢は「（未選択）」から始まり、選ぶと文に反映される
        page.evaluate("(function(){ S = defaults(); syncStatic(); renderFindings(); update(); })()")
        assert page.input_value('#s_cls') == '' and page.input_value('#s_pdrOrg') == '', 'static defaults'
        assert not page.is_checked('input[data-s="st.awake"]')
        page.click("button:has-text('＋ てんかん性放電')")
        for k in ['type', 'dist', 'side', 'loc']:
            assert page.input_value('#fc0 select[data-k="%s"]' % k) == '', k
        assert page.text_content('#pv0') == 'てんかん性放電'
        page.select_option('#fc0 select[data-k="side"]', 'L')
        page.select_option('#fc0 select[data-k="loc"]', 'temporal')
        assert page.text_content('#pv0') == 'てんかん性放電、左側頭部'
        assert '左側頭部から出現する焦点発作を示唆する。' in page.text_content('#output')
        page.click("button:has-text('＋ 発作時記録')")
        assert page.input_value('#fc1 select[data-k="kind"]') == ''
        assert not page.is_checked('#fc1 input[data-k="video"]')
        assert page.locator('#fc1 input[data-k="ese"]').count() == 0
        page.select_option('#fc1 select[data-k="kind"]', 'clin')
        assert page.input_value('#fc1 select[data-k="stype"]') == ''
        assert page.locator('#fc1 input[data-k="ese"]').count() == 1
        assert page.locator('#warnings .warn').count() == 0

        # 12) 記入例は5種とも警告なしで読み込める
        for k in ['normal', 'focal', 'diffuse', 'gen', 'ictal']:
            page.evaluate("loadSample('%s')" % k)
            assert page.evaluate("warnings()") == [], k

        browser.close()
    assert errors == [], errors
    print('OK: eeg_report_writer 部分入力 12項目')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

"""脳波所見作成ツール：一部の項目だけを入力したときの出力を実ブラウザで検査する。

2026-12-10：未入力の項目が初期値（正常・覚醒・組織化良好・右側頭部・鋭波など）のまま
文になっていた不具合の再発防止。入力した項目だけが文になることを確かめる。

2026-12-24：53ad90e0 で、種類・内容のない所見カードは転記保留になり、放電なし・脳症の程度・器質的異常・
発作型を入力から補う文がなくなった。余分な断定に気づけるよう、判読文は全文で照合する。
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
  S.lang = 'ja'; o.warn = warnings(); o.holds = reportHolds();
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

        def held(r, *messages):
            """転記保留：所見・判読とも一文字も出さず、理由を示す。"""
            assert all(r[k] == '' for k in ['findJa', 'interpJa', 'findEn', 'interpEn']), r
            assert len(r['holds']) == len(messages), r
            for got, want in zip(r['holds'], messages):
                assert want in got, (want, r)
            assert r['warn'][:len(messages)] == r['holds'], r

        # 1) 何も入力しない：判定・背景活動・判読のどれも書かない
        r = run()
        assert r['findJa'] == '' and r['interpJa'] == '' and r['findEn'] == '' and r['interpEn'] == '', r
        clean(r)

        # 2) 空の所見カードを足しただけ：所見があるとは書かず、転記を保留する
        for cat, why in [('slow', '1) 徐波の所見を入力してください。'), ('epi', '1) 放電の種類を選んでください。'),
                         ('asym', '1) 非対称の内容を選んでください。'), ('seiz', '1) イベントの種類を選んでください。')]:
            held(run([dict(cat=cat)]), why)
        # 空のカードが1枚でも混ざれば、入力済みの所見も含めて全体を保留する
        held(run([dict(cat='epi', type='spike'), dict(cat='slow')], pdrF1='9'), '2) 徐波の所見を入力してください。')
        # 種類だけ選べば、その種類だけを書く
        r = run([dict(cat='epi', type='spike')])
        assert r['findJa'] == '1) 棘波' and r['interpJa'] == 'てんかん性放電を認める。', r
        clean(r)

        # 3) 背景活動：入力した項目だけ
        r = run(pdrF1='9')
        assert r['findJa'] == '背景活動：後頭部優位律動 9 Hz。' and r['findEn'] == 'Background: posterior dominant rhythm (9 Hz).', r
        r = run(pdrReact='good')
        assert r['findJa'] == '背景活動：後頭部優位律動、開眼で抑制される。', r
        r = run(pdrOrg='poor', pdrF1='8', pdrF2='9')
        assert r['findJa'] == '背景活動：後頭部優位律動 8-9 Hz、組織化軽度不良。', r
        assert r['interpJa'] == '' and r['interpEn'] == '', r
        # びまん性脳症の程度は、選んだときだけ書く
        r = run(pdrOrg='poor', pdrF1='8', pdrF2='9', diffDeg='mild')
        assert r['interpJa'] == '軽度のびまん性脳症を示唆する。' and r['interpEn'] == 'This EEG suggests mild diffuse encephalopathy.', r
        r = run(special='bs')
        assert r['findJa'] == '背景活動：burst-suppression pattern。', r

        # 4) 記録状態だけ・判定だけ
        r = run(**{'st.awake': True, 'st.sleep': True})
        assert r['findJa'] == '記録中の状態：覚醒・睡眠' and r['findEn'] == 'State: Awake & Sleep' and r['interpJa'] == '', r
        r = run(cls='normal')
        assert r['findJa'] == '判定：正常' and r['interpJa'] == '正常脳波である。' and r['interpEn'] == 'This is a normal EEG.', r

        # 5) 徐波：部位・分布の一部だけ
        r = run([dict(cat='slow', side='L', loc='temporal')])
        assert r['findJa'] == '1) 徐波、左側頭部' and r['interpJa'] == '左側頭部に局在性の機能異常の可能性がある。', r
        r = run([dict(cat='slow', dist='regional')])
        assert r['findJa'] == '1) 徐波、局在性' and r['interpJa'] == '局在性の機能異常の可能性がある。', r
        r = run([dict(cat='slow', loc='temporal')])
        assert r['findJa'] == '1) 徐波、側頭部', r
        r = run([dict(cat='slow', cont='continuous', band='delta', side='R', loc='frontal')])
        assert r['findJa'] == '1) 持続的デルタ波、右前頭部' and r['interpJa'] == '右前頭部に局在性の機能異常の可能性がある。', r

        # 6) てんかん性放電：放電だけから発作型・発作起始を書かない
        r = run([dict(cat='epi', type='sharp', side='L', loc='temporal')])
        assert r['findJa'] == '1) 鋭波、左側頭部' and r['interpJa'] == '左側頭部にてんかん性放電を認める。', r
        r = run([dict(cat='epi', type='spike', dist='regional')])
        assert r['findJa'] == '1) 棘波、局在性' and r['interpJa'] == 'てんかん性放電を認める。', r
        r = run([dict(cat='epi', type='swc', dist='generalized')])
        assert r['interpJa'] == '全般性のてんかん性放電を認める。', r

        # 7) 周期性放電・律動性デルタ：分布がなければ L・G を付けない
        r = run([dict(cat='epi', type='pd', f1='1')])
        assert r['findJa'] == '1) 周期性放電（PDs、1 Hz）' and r['findEn'] == '1) Periodic discharges (PDs, 1 Hz)', r
        assert r['interpJa'] == '周期性放電（PDs）を認める。臨床的相関の検討を要する。', r
        r = run([dict(cat='slow', morph='rhythmic', band='delta')])
        assert r['findJa'] == '1) 律動性デルタ活動（RDA）' and 'LRDA' not in r['interpJa'] and 'GRDA' not in r['interpJa'], r
        r = run([dict(cat='epi', type='pd', dist='lateralized')])
        assert r['findJa'] == '1) 一側性周期性放電（LPDs）' and r['interpJa'].startswith('一側性周期性放電（LPDs）は、'), r

        # 8) 非対称：選んだ項目だけ
        held(run([dict(cat='asym', side='R', loc='frontotemporal')]), '1) 非対称の内容を選んでください。')
        r = run([dict(cat='asym', what='beta')])
        assert r['findJa'] == '1) 非対称性：速波の振幅低下' and r['interpJa'] == '', r
        r = run([dict(cat='asym', what='beta', side='R', loc='frontotemporal')])
        assert r['findJa'] == '1) 非対称性：右前頭側頭部の速波の振幅低下' and r['interpJa'] == '右前頭側頭部に局在性の機能異常の可能性がある。', r

        # 9) 発作時記録：種類・発作型・部位・回数・ビデオを決めつけない
        held(run([dict(cat='seiz', dur='60', count='1')]), '1) イベントの種類を選んでください。')
        held(run([dict(cat='seiz', kind='clin', dur='60')]), '1) 観察した回数を1以上の整数で入力してください。')
        held(run([dict(cat='seiz', kind='clin', count='2')]), '1) 持続時間・単位・回数と最短から最長の順序を確認してください。')
        r = run([dict(cat='seiz', kind='clin', dur='60', count='2')])
        assert r['findJa'] == '1) 臨床症状を伴う発作（electroclinical seizure）（2回）：持続60秒', r
        assert r['interpJa'] == '記録中に、臨床症状を伴う発作が2回、記録されている。', r
        clean(r)
        r = run([dict(cat='seiz', kind='clin', side='L', loc='temporal', count='2', dur='60')])
        assert r['findJa'] == '1) 臨床症状を伴う発作（electroclinical seizure）（2回）：左側頭部に起始、持続60秒', r
        assert r['interpJa'] == '記録中に、左側頭部から出現する臨床症状を伴う発作が2回、記録されている。', r
        assert r['interpEn'] == 'Electroclinical seizures (x2) arising from the left temporal region were recorded.', r
        r = run([dict(cat='seiz', kind='clin', sem_ja='動作停止', count='1', dur='60')])
        assert r['findJa'] == '1) 臨床症状を伴う発作（electroclinical seizure）（1回）：持続60秒。臨床症状：動作停止', r
        assert r['interpJa'] == '記録中に、臨床症状を伴う発作が記録されている。' and r['interpEn'] == 'An electroclinical seizure was recorded.', r
        held(run([dict(cat='seiz', kind='noeeg')]), '1) 観察した回数を1以上の整数で入力してください。')
        r = run([dict(cat='seiz', kind='noeeg', count='1')])
        assert r['interpJa'] == '臨床的イベントを記録したが、脳波変化を認めない。臨床的相関の検討を要する。', r

        # 10) 放電を入力していないとき、判定を選んでも「てんかん性放電を認めない」を補わない
        r = run([dict(cat='slow', side='R', loc='temporal')])
        assert 'てんかん性放電' not in r['interpJa'], r
        r = run([dict(cat='slow', side='R', loc='temporal')], cls='moderate')
        assert r['interpJa'] == '右側頭部に局在性の機能異常の可能性がある。' and r['findJa'].startswith('判定：中等度異常\n'), r
        assert 'epileptiform' not in r['interpEn'], r
        # 判定「正常」のまま異常所見を入れたら、警告に加えて転記も保留する
        r = run([dict(cat='epi', type='sharp')], cls='normal')
        assert any('判定が「正常」ですが' in w for w in r['warn']), r
        held(r, '正常判定と異常所見が併存しています。')

        # 11) 画面：新しいカードの選択肢は「（未選択）」から始まり、選ぶと文に反映される
        def screen_held():
            assert page.text_content('#output').startswith('転記保留\n'), page.text_content('#output')
            assert all(page.is_disabled(b) for b in ['#copy-all', '#copy-findings', '#copy-interp'])
            assert '入力の確認が必要です。' in page.text_content('#copyState')

        page.evaluate("(function(){ S = defaults(); syncStatic(); renderFindings(); update(); })()")
        assert page.input_value('#s_cls') == '' and page.input_value('#s_pdrOrg') == '', 'static defaults'
        assert not page.is_checked('input[data-s="st.awake"]')
        page.click("button:has-text('＋ てんかん性放電')")
        for k in ['type', 'dist', 'side', 'loc']:
            assert page.input_value('#fc0 select[data-k="%s"]' % k) == '', k
        assert page.text_content('#pv0') == '確認待ち'
        screen_held()
        page.select_option('#fc0 select[data-k="side"]', 'L')
        page.select_option('#fc0 select[data-k="loc"]', 'temporal')
        assert page.text_content('#pv0') == '確認待ち'
        screen_held()
        page.select_option('#fc0 select[data-k="type"]', 'sharp')
        assert page.text_content('#pv0') == '鋭波、左側頭部'
        assert '左側頭部にてんかん性放電を認める。' in page.text_content('#output')
        assert not page.is_disabled('#copy-all')
        page.click("button:has-text('＋ 発作時記録')")
        assert page.input_value('#fc1 select[data-k="kind"]') == ''
        assert not page.is_checked('#fc1 input[data-k="video"]')
        assert page.locator('#fc1 input[data-k="ese"]').count() == 0
        page.select_option('#fc1 select[data-k="kind"]', 'clin')
        assert page.input_value('#fc1 select[data-k="stype"]') == ''
        assert page.locator('#fc1 input[data-k="ese"]').count() == 1
        screen_held()
        page.fill('#fc1 input[data-k="count"]', '1')
        page.fill('#fc1 input[data-k="dur"]', '60')
        assert page.locator('#warnings .warn').count() == 0
        out = page.text_content('#output')
        assert '左側頭部にてんかん性放電を認める。' in out and '臨床症状を伴う発作（electroclinical seizure）（1回）：持続60秒' in out, out
        assert not page.is_disabled('#copy-all')

        # 12) 記入例は5種とも警告なしで読み込める
        for k in ['normal', 'focal', 'diffuse', 'gen', 'ictal']:
            page.evaluate("loadSample('%s')" % k)
            assert page.evaluate("warnings()") == [], k
            assert page.evaluate("buildText('interp')"), k

        # 13) 最大電極だけを入力した徐波は、その所見を書く。
        r = run([dict(cat='slow', max='T3')])
        assert r['findJa'] == '1) 徐波、T3最大' and r['interpJa'] == '', r
        # 出現状況だけ・回数だけも入力として扱い、何も入れていないカードは保留のまま
        r = run([dict(cat='slow', mods={'sleep': True})])
        assert r['findJa'].startswith('1) 徐波、') and r['holds'] == [], r
        r = run([dict(cat='slow', prevT='c', n='3')])
        assert r['findJa'] == '1) 徐波、記録中3回' and r['holds'] == [], r
        r = run([dict(cat='slow')])
        assert r['findJa'] == '' and len(r['holds']) == 1, r

        # 14) 発作の起始：分布だけの入力も、日英の所見と判読に書く
        sz = dict(cat='seiz', kind='clin', count='1', dur='60')
        head = '1) 臨床症状を伴う発作（electroclinical seizure）（1回）：'
        r = run([dict(sz, dist='regional')])
        assert r['findJa'] == head + '局在性に起始、持続60秒', r
        assert r['interpJa'] == '記録中に、局在性に起始する臨床症状を伴う発作が記録されている。', r
        assert r['interpEn'] == 'An electroclinical seizure with regional onset was recorded.', r
        r = run([dict(sz, dist='regional', side='L', loc='temporal', max='T3')])
        assert r['findJa'] == head + '局在性、左側頭部（T3最大）に起始、持続60秒', r
        # 全般性・特定できないを選ぶと左右・部位の欄は隠れる。残った値は文にも保留にも使わない
        for dist, ja in [('generalized', '全般性に起始'), ('unclear', '起始部位は特定できない')]:
            r = run([dict(sz, dist=dist, side='L', loc='temporal', max='T3')])
            assert r['findJa'] == head + ja + '、持続60秒' and r['holds'] == [], r
        r = run([dict(sz, max='T3')])
        assert r['findJa'] == head + 'T3最大、持続60秒', r

        # 15) 左右：分布と矛盾する片側指定は保留し、両側の左右差は日英とも書く
        for base in [dict(cat='epi', type='spike'), dict(cat='epi', type='pd'), dict(cat='slow')]:
            for side in 'LR':
                held(run([dict(base, dist='generalized', side=side, loc='frontal')]), '全般性と片側指定')
                held(run([dict(base, dist='multifocal', side=side)]), '多焦点性と片側指定')
                held(run([dict(base, dist='bilatind', side=side)]), '両側独立性と片側指定')
        spike = dict(cat='epi', type='spike')
        for f, ja, en in [
            (dict(spike, dist='bilatind', side='RL', loc='temporal'), '棘波、両側独立性、両側側頭部（右優位）', 'Spike, bilateral independent temporal (R>L)'),
            (dict(spike, dist='bilatind', side='LR', max='T3'), '棘波、両側独立性（左優位、T3最大）', 'Spike, bilateral independent (L>R, max. T3)'),
            (dict(spike, dist='bilatind', side='B', loc='temporal'), '棘波、両側独立性、両側側頭部', 'Spike, bilateral independent temporal'),
            (dict(spike, dist='multifocal', side='RL'), '棘波、多焦点性（右優位）', 'Spike, multifocal (R>L)'),
            (dict(spike, dist='generalized', side='LR', loc='frontal'), '棘波、全般性（左優位、前頭部優位）', 'Spike, generalized (L>R), frontally predominant'),
            (dict(cat='epi', type='pd', dist='bilatind', side='RL'), '両側独立性周期性放電（BIPDs）、右優位', 'Bilateral independent periodic discharges (BIPDs), (R>L)'),
            (dict(cat='epi', type='pd', dist='generalized', side='RL', loc='frontal'), '全般性周期性放電（GPDs）、右優位、前頭部優位', 'Generalized periodic discharges (GPDs), (R>L), frontally predominant'),
        ]:
            r = run([f])
            assert (r['findJa'], r['findEn']) == ('1) ' + ja, '1) ' + en), r

        # 16) 「1回のみ」の注意は、周期性放電・BIRDsが併存しても消えない
        once = dict(spike, prevT='c', n='1')
        assert run([once])['interpJa'].endswith('ただし、てんかん性放電は記録中1回のみで、発作の有無との相関の検討を要する。')
        r = run([once, dict(cat='epi', type='pd')])
        assert 'ただし、散発性のてんかん性放電は記録中1回のみで' in r['interpJa'], r
        assert 'the sporadic epileptiform discharge was recorded only once' in r['interpEn'], r
        assert '1回のみで' not in run([once, dict(once)])['interpJa']
        assert '1回のみで' not in run([dict(cat='epi', type='pd', prevT='c', n='1')])['interpJa']

        # 17) 異常と判定したのに判読文ができないとき、正常判定と昏睡が重なるときは警告する
        slow = dict(cat='slow', cont='continuous', band='delta', dist='generalized')
        r = run([slow], cls='marked', pdrOrg='absent', **{'st.coma': True})
        assert r['interpJa'] == '' and any('判読の文がありません' in w for w in r['warn']), r
        r = run([slow], cls='marked', pdrOrg='absent', diffDeg='marked')
        assert r['interpJa'] == '高度のびまん性脳症を示唆する。' and r['warn'] == [], r
        r = run(cls='normal', **{'st.coma': True})
        assert any('「昏睡」ですが、判定が「正常」' in w for w in r['warn']), r

        # 18) 時間だけの入力は、黙って捨てずに保留する
        for extra in [dict(postDur='40'), dict(postDur='40', post='none')]:
            held(run([dict(sz, **extra)]), '発作後変化の持続時間だけ')
        for extra in [dict(leadSec='10'), dict(leadSec='10', lead='same')]:
            held(run([dict(sz, **extra)]), '時間差だけ')
        r = run([dict(sz, postDur='40', post='gslow', leadSec='10', lead='eeg')])
        assert '発作後：全般性の徐波化、約40秒持続' in r['findJa'] and '約10秒先行' in r['findJa'], r

        # 19) アーチファクトの原因は、入力していないので書かない
        r = run([dict(cat='seiz', kind='noeeg', evt='artifact', count='1')])
        both = ''.join(r[k] for k in ['findJa', 'interpJa', 'findEn', 'interpEn'])
        assert 'アーチファクトのため' in both and 'obscured by artifacts' in both, r
        assert not any(w in both for w in ['筋電図', '体動', 'muscle', 'movement']), r

        # 20) 正常な背景活動を「異常の理由（because of）」に入れない
        for s, reason in [(dict(pdrOrg='well', pdrF1='10'), False), (dict(pdrF1='10'), False),
                          (dict(pdrOrg='well', pdrF1='10', special='lowv'), False), (dict(special='lowv'), True),
                          (dict(pdrOrg='mild', pdrF1='8'), True), (dict(pdrOrg='well', pdrAsym='poorR'), True)]:
            r = run([spike], cls='mild', **s)
            assert ('EEG because of: ' in r['findEn']) == reason and ('Background: ' in r['findEn']) != reason, (s, r)

        browser.close()
    assert errors == [], errors
    print('OK: eeg_report_writer 部分入力 20項目')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

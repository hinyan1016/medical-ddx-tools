"""脳波所見作成ツールの発作時記録を実ブラウザで検査する。

2026-11-17：臨床症状を伴う発作・脳波上の発作の判読文に
「臨床的イベントを記録したが、脳波変化を認めない」が必ず付く不具合の再発防止。

2026-12-24：53ad90e0 の転記保留（種類・回数・持続・重積の根拠がそろうまで文を出さない）に合わせた。
ESz・ESE・ECSE の境界は ACNS 2021（Hirsch ら、J Clin Neurophysiol 2021;38:1-29）の Section D による。
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
NOEEG_JA = '脳波変化を認めない'
NOEEG_EN = 'without an EEG change'

RUN = """(spec) => {
  S = defaults();
  // 2026-12-10: the tool's defaults became empty, so the former defaults are set here explicitly
  S.cls = spec.cls || 'normal'; S.st.awake = true; S.pdrOrg = 'well';
  if (spec.term) S.term = spec.term;
  var base = { kind: 'clin', video: true, count: '1', dist: 'regional', side: 'R', loc: 'temporal', pat: 'delta', stype: 'fias', evt: 'fas', dur: '60' };
  for (var i = 0; i < spec.findings.length; i++) {
    var f = newFinding('seiz');
    for (var b in base) f[b] = base[b];
    for (var k in spec.findings[i]) f[k] = spec.findings[i][k];
    S.findings.push(f);
  }
  var o = {};
  S.lang = 'ja'; o.ja = buildText('all'); o.interpJa = buildText('interp'); o.findJa = buildText('findings');
  S.lang = 'en'; o.en = buildText('all'); o.interpEn = buildText('interp');
  S.lang = 'ja'; o.warn = warnings(); o.holds = reportHolds();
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

        def run(findings, **kw):
            return page.evaluate(RUN, dict(findings=findings, **kw))

        def held(r, *messages):
            """転記保留：所見・判読とも一文字も出さず、理由を示す。"""
            assert all(r[k] == '' for k in ['ja', 'findJa', 'interpJa', 'en', 'interpEn']), r
            assert len(r['holds']) == len(messages), r
            for got, want in zip(r['holds'], messages):
                assert want in got, (want, r)
            assert r['warn'][:len(messages)] == r['holds'], r

        # 1) 臨床症状を伴う発作：脳波変化なしの文が混ざらない
        r = run([dict(side='L', dur='90')], cls='moderate')
        assert '左側頭部から出現する焦点意識減損発作がビデオと脳波で記録されている。' in r['interpJa'], r
        assert NOEEG_JA not in r['interpJa'] and NOEEG_EN not in r['interpEn'], r
        assert '左側頭部に起始、律動性デルタ活動、持続90秒' in r['findJa'], r
        assert r['warn'] == [], r

        # 2) 脳波上の発作：同じく混ざらない。回数と持続の範囲が出る
        r = run([dict(kind='eeg', count='3', dist='generalized', pat='gsw', f1='3', dur='15', dur2='40')], cls='moderate')
        assert NOEEG_JA not in r['interpJa'] and NOEEG_EN not in r['interpEn'], r
        assert '3 Hzの全般性棘徐波、持続15-40秒' in r['findJa'], r
        assert 'が3回記録されている。' in r['interpJa'], r

        # 3) 脳波変化を伴わない臨床的イベント：正常判定のまま警告が出ない
        r = run([dict(kind='noeeg')])
        assert r['warn'] == [], r
        # 放電の有無は入力していないので「てんかん性放電を認めない」を補わない
        assert r['interpJa'] == ('正常脳波である。\n臨床的イベントを記録したが、脳波変化を認めない。'
                                 '焦点意識保持発作は頭皮脳波に変化が出ないことが多く、発作は否定できない。臨床的相関の検討を要する。'), r
        assert 'epileptiform' not in r['interpEn'], r
        r = run([dict(kind='noeeg')], term='classic')
        assert '単純部分発作は頭皮脳波に変化が出ないことが多く' in r['interpJa'], r

        # 4) 事実だけを書く・アーチファクト
        r = run([dict(kind='noeeg', evt='plain', pdrKept=True, count='2')])
        assert '2回記録したが、いずれもイベント中の脳波変化を認めず、後頭部優位律動が保たれている。臨床的相関の検討を要する。' in r['interpJa'], r
        assert '頭皮脳波に変化が出ない' not in r['interpJa'], r
        r = run([dict(kind='noeeg', evt='artifact')])
        assert 'アーチファクトのため評価が困難である' in r['interpJa'] and NOEEG_JA not in r['ja'], r

        # 5) 重積：臨床症状を伴う発作は ECSE、脳波上の発作は ESE
        gtc = dict(stype='gtc', dist='generalized', durU='m', ese=True)
        r = run([dict(gtc, dur='6', statusBasis='motor')], cls='marked')
        assert 'ECSE' in r['interpJa'] and '5分以上連続' in r['interpJa'] and 'ESE：' not in r['interpJa'], r
        assert '判読者が確認した。' in r['interpJa'] and '（ECSE）を判読者が確認' in r['findJa'], r
        assert r['warn'] == [], r
        # 10分未満は、運動症状の持続か60分内の合計かを選ぶまで重積と書かない
        held(run([dict(gtc, dur='6')], cls='marked'), '1) 重積を確認した根拠を選んでください。')
        r = run([dict(kind='eeg', dur='12', durU='m', ese=True)], cls='marked')
        assert 'ESE：10分以上連続' in r['interpJa'] and 'ECSE' not in r['interpJa'], r
        assert '判読者が確認した。' in r['interpJa'] and r['warn'] == [], r

        # 5b) 重積の境界（ACNS 2021）：10分以上連続、60分の20%＝12分以上、両側強直間代の運動症状は5分以上
        for kind, stype, minutes, count, basis in [
                ('eeg', '', 10, 1, ''), ('eeg', '', 9, 1, 'burden'), ('eeg', '', 3, 4, 'burden'), ('eeg', '', 3, 3, 'burden'),
                ('eeg', '', 6, 1, 'motor'), ('clin', 'gtc', 5, 1, 'motor'), ('clin', 'gtc', 4, 1, 'motor'),
                ('clin', 'gtc', 4, 3, 'burden'), ('clin', 'abs', 5, 1, 'motor'), ('clin', 'abs', 10, 1, '')]:
            motor = kind == 'clin' and stype == 'gtc'
            ok = (minutes >= 10 or (basis == 'motor' and motor and minutes >= 5)
                  or (basis == 'burden' and minutes * count >= 60 * 0.20))
            r = run([dict(kind=kind, stype=stype, dist='generalized', dur=str(minutes), durU='m', count=str(count),
                          ese=True, statusBasis=basis)], cls='marked')
            case = (kind, stype, minutes, count, basis, r)
            if ok:
                assert r['holds'] == [] and '判読者が確認した。' in r['interpJa'], case
            else:
                assert len(r['holds']) == 1 and '重積' in r['holds'][0] and r['ja'] == '' and r['en'] == '', case

        # 6) 警告：重積の基準と持続の食い違い、起始と発作型の食い違い
        r = run([dict(kind='eeg', dur='12', durU='m'), dict(kind='eeg', dur='3', durU='m', ese=True),
                 dict(dist='generalized', stype='fias'), dict(stype='abs'), dict(kind='eeg', count='2', dur='5', dur2='8')], cls='marked')
        w = '\n'.join(r['warn'])
        held(r, '2) 記載された時間・回数では重積の条件を満たせません。', '3) 発作型と起始の分布が矛盾します。',
             '4) 発作型と起始の分布が矛盾します。', '5) ESzは10秒以上です。')
        assert '1) 重積の可能性を直ちに評価してください。' in w, r['warn']
        assert '3) 起始の分布が全般性ですが' in w and '4) 起始の分布が局在性・一側性ですが' in w, r['warn']
        # 重積を選んでいない長い発作：両側強直間代は5分、それ以外は10分から知らせる（記載は止めない）
        for f, urgent in [(dict(stype='fbtc', dur='5', durU='m'), True), (dict(stype='fbtc', dur='299'), False),
                          (dict(stype='fias', dur='10', durU='m'), True), (dict(stype='fias', dur='9', durU='m'), False),
                          (dict(kind='eeg', dur='600'), True), (dict(kind='eeg', dur='599'), False)]:
            r = run([f], cls='marked')
            assert r['holds'] == [] and r['interpJa'] != '', (f, r)
            assert any('重積の可能性を直ちに評価してください。' in x for x in r['warn']) == urgent, (f, r['warn'])
            assert '重積' not in r['ja'] and 'status epilepticus' not in r['en'], (f, r)

        # 6b) 必要な項目がそろうまで保留する。ESz は10秒ちょうどから
        held(run([dict(kind='')], cls='marked'), '1) イベントの種類を選んでください。')
        for bad in ['', '0', '1.5', '-1']:
            held(run([dict(count=bad)], cls='marked'), '1) 観察した回数を1以上の整数で入力してください。')
        for bad in [dict(dur=''), dict(dur='0'), dict(count='2', dur='40', dur2='15'), dict(count='1', dur='15', dur2='40')]:
            held(run([bad], cls='marked'), '1) 持続時間・単位・回数と最短から最長の順序を確認してください。')
        held(run([dict(kind='eeg', dur='9')], cls='marked'), '1) ESzは10秒以上です。')
        r = run([dict(kind='eeg', dur='10')], cls='marked')
        assert r['holds'] == [] and '持続10秒' in r['findJa'], r
        # 臨床症状を伴う発作（ECSz）には最短時間の定めがない
        r = run([dict(dur='5')], cls='marked')
        assert r['holds'] == [] and '持続5秒' in r['findJa'], r
        held(run([dict(kind='eeg', sem_ja='右上肢の間代')], cls='marked'), '1) 臨床症状の記載があります。')

        # 7) 起始を特定できない発作
        r = run([dict(dist='unclear', count='2')], cls='moderate')
        assert '起始部位は特定できない' in r['findJa'], r
        assert '焦点意識減損発作が2回、ビデオと脳波で記録されている。' in r['interpJa'] and '発作時脳波の起始部位は特定できない。' in r['interpJa'], r
        assert 'Focal impaired awareness seizures (x2) were recorded on video-EEG.' in r['interpEn'], r

        # 8) 記入例（発作時記録）が警告なしで読み込める
        page.evaluate("loadSample('ictal')")
        s = page.evaluate("(function(){ S.lang='ja'; return { t: buildText('all'), w: warnings(), cards: document.querySelectorAll('.finding').length }; })()")
        assert s['w'] == [] and s['cards'] == 2, s
        assert '睡眠時に出現、局在性、左前側頭部（F7最大）に起始、5-7 Hzの律動性シータ活動、同側半球へ伝播、持続60-90秒。脳波変化は臨床症状に約10秒先行。' in s['t'], s
        assert '発作後：左側優位の徐波化' in s['t'], s
        # ビデオ記録の注記は発作の記載に付き、発作後の脳波はその後に続く
        assert '右上肢のジストニア肢位（ビデオ脳波で記録）。発作後：左側優位の徐波化' in s['t'], s

        # 8b) 発作後変化の持続：括弧を重ねず、秒と分を選べる
        r = run([dict(stype='gtc', dist='generalized', post='supp', postDur='40')], cls='marked')
        assert '（ビデオ脳波で記録）。発作後：全般性の抑制（postictal generalized EEG suppression）、約40秒持続' in r['findJa'], r
        assert '）（' not in r['findJa'].split('発作後：')[1], r
        assert '(recorded on video-EEG). Postictal: generalized EEG suppression (PGES) for about 40 sec' in r['en'], r
        r = run([dict(side='L', post='lslow', postDur='3', postDurU='m', video=False)], cls='moderate')
        assert '発作後：左側優位の徐波化、約3分持続' in r['findJa'] and 'ビデオ脳波で記録' not in r['findJa'], r
        assert 'Postictal: left-predominant slowing for about 3 min' in r['en'], r

        # 9) 種類を切り替えると入力欄が入れ替わる（8b で状態を作り替えたので記入例を読み直す）
        page.evaluate("loadSample('ictal')")
        page.select_option('#fc1 select[data-k="kind"]', 'noeeg')
        assert page.locator('#fc1 select[data-k="evt"]').count() == 1
        assert page.locator('#fc1 select[data-k="dist"]').count() == 0
        page.select_option('#fc1 select[data-k="kind"]', 'clin')
        page.select_option('#fc1 select[data-k="dist"]', 'unclear')
        assert page.locator('#fc1 select[data-k="loc"]').count() == 0
        assert page.locator('#fc1 select[data-k="lead"]').count() == 1
        assert page.locator('#fc1 select[data-k="postDurU"]').count() == 1

        browser.close()
    assert errors == [], errors
    print('OK: eeg_report_writer 発作時記録 12項目')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

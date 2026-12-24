'use strict';
/* 意識・救急・集中治療（GCS、SOFA、SOFA-2、qSOFA） */
const PAO2 = { id: 'pao2', key: 'pao2', label: 'PaO₂', units: [['mmHg', 1], ['kPa', 7.50062]], min: 10, max: 760 };
const FIO2 = { id: 'fio2', key: 'fio2', label: 'FiO₂', units: [['%', 1], ['割合', 100]], min: 21, max: 100 };
const GCSF = { id: 'gcs', key: 'gcs', label: 'GCSの合計', unit: '点', min: 3, max: 15, int: true };
const PLT = { id: 'pltn', key: 'plt', label: '血小板数', units: [['万/µL', 1], ['×10³/µL', 0.1]], min: 0, max: 300 };
/* 総ビリルビンとクレアチニンはmg/dLだけにする。原典のµmol/Lの境目は、mg/dLを換算した値と少しずつ違うため */
const BIL = { id: 'bil', key: 'bil', label: '総ビリルビン', unit: 'mg/dL', min: 0, max: 80 };
const CR = { id: 'cr', key: 'cr', label: 'クレアチニン', unit: 'mg/dL', min: 0.1, max: 30 };
const MAP = { id: 'map', key: 'map', label: '平均動脈圧', unit: 'mmHg', min: 10, max: 200 };
const gamma = (id, label) => ({ id: id, key: id, label: label, unit: 'µg/kg/分', min: 0, max: 100 });
const DRUGS = [gamma('nad', 'ノルアドレナリン'), gamma('adr', 'アドレナリン'), gamma('dopa', 'ドパミン'), gamma('dobu', 'ドブタミン')];

module.exports = [
{
  slug: 'gcs_score', name: 'GCS', sub: '意識レベル', g: 1, type: 'sum', min: 3, max: 15, cmp: true, dock: 'GCS',
  kw: 'Glasgow Coma Scale グラスゴー コーマスケール 意識障害 頭部外傷 E4V5M6 切迫するD 挿管',
  desc: 'GCS（Glasgow Coma Scale）のE・V・Mを、判定の目安を読みながら3タップで採点します。挿管中や失語の書き方、瞳孔を加えたGCS-P、前回からの低下にも対応しています。',
  lead: '開眼、言語、運動の3つを別々に採点し、**必ず内訳も書きます**。',
  meta: '3項目・3-15点',
  cite: 'Glasgow Coma Scale 公式評価ガイド（glasgowcomascale.org）',
  items: [
    { id: 'e', code: 'E', label: '開眼', how: 'まず見る。次に声をかける。開かなければ、指先の爪のあたりを圧迫する。', opts: [[4, '自発的に開けている'], [3, '呼びかけで開ける', '話しかける、または大きな声'], [2, '圧刺激で開ける', '指先への圧迫'], [1, '開けない', '妨げる要因がないのに開かない'], ['NT', '評価できない', '眼瞼の腫れなどで開けられない']], tip: '目が開いていることと、意識があることは別です。開眼していても、VとMを必ず調べます。' },
    { id: 'v', code: 'V', label: '言語', how: '名前、いる場所、今の年月を聞く。', opts: [[5, '見当識がある', '名前、場所、年月を正しく答える'], [4, '会話はできるが、混乱している', '文で話せるが、正しく答えられない'], [3, '単語だけ', '聞き取れる単語は出るが、会話にならない'], [2, '声だけ', 'うめき声など、言葉にならない'], [1, '声が出ない', '妨げる要因がないのに声が出ない'], ['T', '挿管・気管切開', 'E4VTM6のように書く'], ['NT', 'ほかの理由で評価できない', '失語、難聴、言葉の違いなど']], tip: ['**評価できないときに1点を付けません。** 1点は「反応がない」という意味になります。', '失語では言語の点が低く出ます。失語があることを書き添え、EとMの変化で追います。'] },
    { id: 'm', code: 'M', label: '最良運動反応', how: '「手を握って、離して」のように2つの動作を頼む。従わなければ、僧帽筋をつまむか眼窩上縁を圧迫する。**左右で良いほうの反応**を採る。', opts: [[6, '指示に従う', '2つの動作の指示に応じる'], [5, '刺激の場所に手を持ってくる', '頭や頸への刺激で、手が鎖骨より上に上がる'], [4, '速やかに腕を曲げて逃げる', '正常屈曲。動きが速く、毎回少しずつ違う'], [3, '異常な屈曲', 'ゆっくり、決まった形。前腕が内に回り、親指を握り込む'], [2, '伸展', '肘を伸ばす'], [1, '動かない', '妨げる要因がないのに、手足とも動かない'], ['NT', '評価できない', '筋弛緩薬、頸髄損傷、四肢の麻痺など']], tip: ['手を握るだけでは、反射による把握と区別できません。離す動作まで頼みます。', '四肢麻痺や頸髄損傷では、舌を出す、眼を動かすなどの指示で確かめます。', '4と3で迷ったら、異常な特徴がはっきり目立つときだけ3にします。'] },
    { id: 'pupil', label: '光に反応しない瞳孔', seg: true, opt: true, nosheet: true, how: 'GCS-Pも出すときに選びます（任意）。', opts: [[0, 'なし'], [1, '片方'], [2, '両方']] }
  ],
  bands: [[3, 8, '頭部外傷なら重症', 4, ''], [9, 12, '頭部外傷なら中等症', 3, ''], [13, 13, '頭部外傷なら軽症か中等症', 2, ''], [14, 15, '頭部外傷なら軽症', 1, '']],
  bandNote: '頭部外傷で使われる区分です。**13点は、軽症とする分類と中等症とする分類があります**[[4,5]]。ほかの病気の重さには当てはめません。',
  compute: function (C, R) {
    var e = C.s('e'), v = C.s('v'), m = C.s('m'), p = C.s('pupil'), a = [e, v, m], f = function (x) { return x === null ? '-' : x === 'NT' ? '(NT)' : x; },
      code = 'E' + f(e) + 'V' + f(v) + 'M' + f(m), nt = a.some(function (x) { return typeof x === 'string'; }), full = R.done && !nt, o = { un: [], warn: [], rows: [] }, L, nm = ['E 開眼', 'V 言語', 'M 最良運動反応'], id = ['e', 'v', 'm'];
    if (!R.any) return o;
    L = id.map(function (x, i) { return a[i] === null ? '' : nm[i] + '：' + a[i] + '（' + C.t(x) + '）'; });
    if (full) {
      o.unit = '点（' + code + '）';
      if (p !== null) o.rows.push(['GCS-P', (R.total - p) + '点', { note: 'GCSから、光に反応しない瞳孔の数（' + p + '）を引いた点。1-15点。' }]);
      if (R.total <= 8) o.warn.push(['d', '**8点以下です。** 気道を守れるかをすぐに確かめ、気管挿管の要否を判断してください。']);
      o.copy = { full: ['GCS：' + R.total + '点（' + code + '）'].concat(L, p !== null ? ['GCS-P：' + (R.total - p) + '点（光に反応しない瞳孔 ' + p + '）'] : []), brief: 'GCS ' + R.total + '（' + code + '）' + (p !== null ? ' GCS-P ' + (R.total - p) : '') };
      o.dockSub = code;
    } else {
      o.value = code; o.big = 't'; o.unit = ''; o.band = null; o.pos = false; o.cur = null;
      if (R.done) o.mean = '評価できない項目があるので、**合計点は出しません**。3つを並べて記録し、評価できる項目の変化を追います。';
      o.copy = { full: ['GCS：' + (R.done ? '' : '途中 ') + code + (R.done ? '（評価できない項目があるため、合計なし）' : '')].concat(L), brief: 'GCS ' + (R.done ? '' : '途中 ') + code };
      o.dockSub = R.done ? '合計なし' : '';
    }
    if (m === 6 && v === 1) o.warn.push('指示に従えるのに声が出ません。失語、閉じ込め症候群、発声できない理由がないかを確かめてください。');
    if (e === 1 && m === 6) o.warn.push('指示に従えるのに開眼しません。眼瞼の腫れや開眼失行などを確かめ、妨げる要因があればNTにします。');
    return o;
  },
  prev: function (t) {
    var m = /E\s*\(?([1-4]|NT|T)\)?\s*V\s*\(?([1-5]|NT|T)\)?\s*M\s*\(?([1-6]|NT|T)\)?/i.exec(t), o = {}, s;
    if (!m) return null;
    o.it = { e: m[1].toUpperCase(), v: m[2].toUpperCase(), m: m[3].toUpperCase() };
    s = Number(m[1]) + Number(m[2]) + Number(m[3]); if (!isNaN(s)) o.pt = s;
    return o;
  },
  change: function (d) {
    if (d <= -2) return '**2点以上の低下**です。脳ヘルニアが迫る徴候（切迫するD）の一つです。瞳孔、麻痺、血圧と脈をすぐに確かめ、画像と脳外科への連絡を検討してください。';
    if (d === -1) return '1点の低下です。頭部外傷では、30分以上続けば急いで再評価する対象です。とくに運動の低下を重くみます。';
    return '';
  },
  out: function (C, R) {
    var a = [C.s('e'), C.s('v'), C.s('m')], ok = a.every(function (x) { return typeof x === 'number'; });
    return { gcs: ok ? R.total : null, gcs_m: typeof a[2] === 'number' ? a[2] : null, ams: ok ? (R.total < 15 ? 1 : 0) : null };
  },
  outKeys: ['gcs', 'gcs_m', 'ams'],
  ex: [
    [{ e: 4, v: 5, m: 6 }, { v: 15, unit: '点（E4V5M6）', band: '頭部外傷なら軽症', warn: '', full: ['GCS：15点（E4V5M6）', 'V 言語：5（見当識がある）'], brief: 'GCS 15（E4V5M6）' }],
    [{ e: 4, v: 4, m: 5 }, { v: 13, band: '頭部外傷なら軽症か中等症' }, '13点は文献で分かれる'],
    [{ e: 3, v: 4, m: 5 }, { v: 12, band: '頭部外傷なら中等症' }],
    [{ e: 2, v: 2, m: 4 }, { v: 8, band: '頭部外傷なら重症', warn: '8点以下' }],
    [{ e: 1, v: 1, m: 1, pupil: 2 }, { v: 3, rows: { 'GCS-P': '1点' } }],
    [{ e: 4, v: 'T', m: 6 }, { v: 'E4VTM6', band: '', mean: '合計点は出しません', brief: 'GCS E4VTM6', full: '合計なし' }, '挿管中は合計を出さない'],
    [{ e: 'NT', v: 4, m: 6 }, { v: 'E(NT)V4M6', band: '', brief: 'GCS E(NT)V4M6' }, '眼瞼の腫れで開けられない'],
    [{ e: 4, v: 1, m: 6 }, { v: 11, warn: '失語、閉じ込め症候群' }],
    [{ e: 3, v: 4, m: 5 }, { go: { sofa_score: 'gcs=12', qsofa_score: 'ams=1' } }, '引き継ぎ']
  ],
  about: [
    '意識の状態を、開眼（E）、言語（V）、運動（M）の3つに分けて記録します。合計は3-15点で、低いほど意識障害が重くなります[[1,2]]。',
    '同じ合計点でも内訳で意味が変わります。公式の手引きも、3つの反応を必ず並べて書くよう求めています[[3]]。'
  ],
  tips: [
    ['刺激はどこに加えますか', '開眼は指先の圧迫で調べます。運動は、指先、僧帽筋をつまむ、眼窩上縁の圧迫の順に確かめます。5点と判定できるのは、頭や頸への刺激に手が上がってきたときです[[2]]。'],
    ['左右で反応が違うときは', '良いほうを採点し、悪い側は麻痺として別に記録します[[2]]。'],
    ['挿管中や鎮静中は', '合計は出さず、評価できない項目はNTとします[[3]]。挿管や気管切開では、E4VTM6のようにT（tube）と書く習慣もあるので、このページではTも選べます。鎮静薬や筋弛緩薬を使っているときは、薬の名前と量も書き添えてください。'],
    ['失語や難聴がある人は', '妨げる要因があるときはNTとし、理由を書きます。1点を入れて合計すると、実際より重く見えます[[3]]。'],
    ['4（正常屈曲）と3（異常屈曲）の違い', '4は速く、毎回動きが違い、腕が体から離れます。3はゆっくりで毎回同じ形になり、腕が胸の前に来て、前腕が内に回り、親指を握り込みます[[2]]。']
  ],
  read: [
    { cap: '頭部外傷の重症度区分は、文献で分かれています', head: ['区分', '軽症', '中等症', '重症'], rows: [['MSDマニュアル[[4]]', '13-15', '9-12', '3-8'], ['北欧のガイドライン[[5]]', '14-15', '9-13', '3-8'], ['国内の外傷初期診療（JATEC改訂第6版）[[8]]', '14-15', '9-13', '3-8']] },
    '**GCS-P**は、GCSから光に反応しない瞳孔の数（0、1、2）を引いた点です。頭部外傷15,900人の解析では、6か月後の死亡はGCS 3点で51%、GCS-P 1点で74%でした[[6]]。',
    { cap: '頭部外傷で、急いで再評価する変化（英国NICE）[[7]]', rows: [['興奮や異常な行動', '新しく出てきたとき'], ['GCS 1点の低下', '30分以上続くとき。運動の低下は、とくに重くみる'], ['EまたはVが3点以上、Mが2点以上低下', '時間の条件はない'], ['頭痛の増強、くり返す嘔吐', '強い、または悪化する頭痛'], ['新しい神経所見', '瞳孔の左右差、手足や顔の動きの左右差など']] }
  ],
  notes: [
    '頭部外傷のために作られた尺度です。脳卒中や代謝性脳症では、同じ点数でも見通しは変わります。',
    '認知症や言語障害がある人では、普段の点数と比べてください。',
    '低血糖、低血圧、低酸素、薬物でも点は下がります。採点と並行して、まず全身を立て直します。',
    '国内の外傷初期診療では、GCS 8点以下、2点以上の低下、瞳孔不同、片麻痺、クッシング徴候などを「切迫するD」と呼び、対応を急ぎます[[8]]。'
  ],
  next: [['jcs_score', '日本式の意識レベル'], ['aiueotips', '原因の見落とし防止'], ['canadian_ct_head', '軽症頭部外傷のCT適応'], ['wfns_grade', 'くも膜下出血の重症度'], ['sofa_score', '臓器障害の点数へ引き継ぐ'], ['qsofa_score', '感染が疑われるとき']],
  related: ['nihss_score', 'rcast_score', 'gos_scale'],
  refs: [
    ['Teasdale G, Jennett B. Lancet. 1974;2:81-84', 'https://pubmed.ncbi.nlm.nih.gov/4136544/', '原著'],
    ['Glasgow Coma Scale：公式の評価ガイド（英語、1ページ）', 'https://www.glasgowcomascale.org/downloads/GCS-Assessment-Aid-English.pdf?v=3', '刺激の部位と順序、各点の基準、正常屈曲と異常屈曲の見分け方'],
    ['Glasgow Coma Scale：公式のよくある質問', 'https://www.glasgowcomascale.org/faq/', '評価できないときの書き方、合計点の扱い'],
    ['MSDマニュアル プロフェッショナル版：頭部外傷の重症度と管理', 'https://www.msdmanuals.com/professional/multimedia/table/management-of-traumatic-brain-injury-based-on-severity-of-injury', '軽症13-15、中等症9-12、重症3-8'],
    ['Undén J, et al. BMC Med. 2013;11:50', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3621842/', '軽症を14-15点、中等症を9-13点とする北欧のガイドライン'],
    ['Brennan PM, et al. J Neurosurg. 2018;128:1612-1620', 'https://pubmed.ncbi.nlm.nih.gov/29631516/', 'GCS-Pの計算と6か月後の転帰'],
    ['NICE guideline NG232：Head injury', 'https://www.nice.org.uk/guidance/ng232/chapter/Recommendations', '急いで再評価する変化（1.9.13）'],
    ['和歌山県立医科大学 救急・集中治療医学講座：ベッドサイド資料（JATEC改訂第6版に基づく）', 'https://www.wakayama-med.ac.jp/med/eccm/assets/images/library/bed_side/96.pdf#page=6', '切迫するD（GCS 8点以下、2点以上の低下など）、頭部外傷の重症度区分']
  ],
  checked: '2026-12-25'
},
{
  slug: 'sofa_score', name: 'SOFA', sub: '臓器障害の重さ', g: 1, type: 'sum', max: 24, cmp: true,
  kw: 'Sequential Organ Failure Assessment 敗血症 Sepsis-3 臓器障害 ICU 集中治療 P/F比',
  desc: 'SOFAスコアを、検査値と薬の量を入れるだけで自動判定します。もとの点数からの上昇、P/F比、前回との差も出ます。同じ値のままSOFA-2（2025年改訂）でも採点できます。',
  lead: '検査値を入れると点が決まります。24時間の**最も悪い値**を使います。',
  meta: '6臓器・0-24点',
  cite: 'SOFA（Vincent 1996）、Sepsis-3 表1（Singer 2016）',
  fn: { pf: function () { var a = this.n('pao2'), b = this.n('fio2'); return a !== null && b ? a / b * 100 : null; } },
  items: [
    { id: 'resp', label: '呼吸', sub: 'PaO₂ / FiO₂', link: true, how: '動脈血ガスのPaO₂と、そのときの吸入酸素濃度を入れる。', f: [PAO2, FIO2],
      opts: [[0, 'P/F 400以上'], [1, 'P/F 400未満'], [2, 'P/F 300未満', '200未満でも、呼吸補助がなければ2点'], [3, 'P/F 200未満で、呼吸補助あり'], [4, 'P/F 100未満で、呼吸補助あり']],
      auto: function (C) { var x = C.pf(), s = C.s('support'); if (x === null) return -1; if (x < 200) { if (s === null) return 'P/F比は' + C.fix(x, 0) + 'です。呼吸補助の有無で点が変わるので、下で選んでください。'; if (s) return x < 100 ? 4 : 3; return 2; } return x < 300 ? 2 : x < 400 ? 1 : 0; },
      why: function (C) { var x = C.pf(); return x !== null && x < 200 && C.s('support') === 0 ? 'P/F 200未満、呼吸補助なし・2点まで' : ''; },
      say: function (C) { var x = C.pf(); return x === null ? '' : 'P/F ' + C.fix(x, 0); },
      tip: ['単位がkPaの値は、右の欄で切り替えられます。', '鼻カニュラなどでは、実際の吸入酸素濃度は推定になります。推定に使った流量も記録してください。'] },
    { id: 'support', key: 'support', label: '呼吸補助', seg: true, opt: true, brief: false, show: function (C) { var x = C.pf(); return x !== null && x < 200; }, how: '人工呼吸器など。元の表に範囲の定義はないので、施設の取り決めに合わせます。', opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'coag', label: '凝固', sub: '血小板数', f: [PLT], opts: [[0, '15万以上'], [1, '15万未満'], [2, '10万未満'], [3, '5万未満'], [4, '2万未満']],
      auto: function (C) { var x = C.n('pltn'); return x === null ? -1 : x < 2 ? 4 : x < 5 ? 3 : x < 10 ? 2 : x < 15 ? 1 : 0; } },
    { id: 'liver', label: '肝', sub: '総ビリルビン', f: [BIL], opts: [[0, '1.2 mg/dL未満'], [1, '1.2-1.9'], [2, '2.0-5.9'], [3, '6.0-11.9'], [4, '12.0以上']],
      auto: function (C) { var x = C.n('bil'); if (x === null) return -1; x = C.round(x, 2); return x >= 12 ? 4 : x >= 6 ? 3 : x >= 2 ? 2 : x >= 1.2 ? 1 : 0; } },
    { id: 'cardio', label: '循環', sub: '平均動脈圧と昇圧薬', how: '1時間以上続けて使った薬だけを、µg/kg/分（γ）で入れる。使っていない薬は空欄のまま。', f: [MAP].concat(DRUGS),
      opts: [[0, '平均動脈圧 70 mmHg以上', '薬なし'], [1, '平均動脈圧 70 mmHg未満', '薬なし'], [2, 'ドパミン 5以下、またはドブタミン', 'ドブタミンは量を問わない'], [3, 'ドパミン 5超、またはノルアドレナリンかアドレナリン 0.1以下'], [4, 'ドパミン 15超、またはノルアドレナリンかアドレナリン 0.1超']],
      auto: function (C) { var m = C.n('map'), d = C.n('dopa') || 0, b = C.n('dobu') || 0, a = C.n('adr') || 0, n = C.n('nad') || 0; if (d > 15 || a > 0.1 || n > 0.1) return 4; if (d > 5 || a > 0 || n > 0) return 3; if (d > 0 || b > 0) return 2; return m === null ? -1 : m < 70 ? 1 : 0; },
      tip: ['平均動脈圧は、（収縮期血圧＋2×拡張期血圧）÷3 でも求められます。', '流量（mL/時）からの換算は、{{gamma_calculator|γ計算}}でできます。'] },
    { id: 'cns', label: '中枢神経', sub: 'GCS', how: '鎮静中の扱いは元の表に書かれていません。鎮静前の値を使うなど、決めた方法を記録します。', f: [GCSF], opts: [[0, 'GCS 15'], [1, 'GCS 13-14'], [2, 'GCS 10-12'], [3, 'GCS 6-9'], [4, 'GCS 6未満']],
      auto: function (C) { var x = C.n('gcs'); return x === null ? -1 : x >= 15 ? 0 : x >= 13 ? 1 : x >= 10 ? 2 : x >= 6 ? 3 : 4; } },
    { id: 'renal', label: '腎', sub: 'クレアチニンか尿量', how: 'クレアチニンと尿量の、悪いほうの点になる。', f: [CR, { id: 'uo', key: 'uo', label: '尿量', unit: 'mL/日', min: 0, max: 20000, opt: true }],
      opts: [[0, 'クレアチニン 1.2 mg/dL未満'], [1, '1.2-1.9'], [2, '2.0-3.4'], [3, '3.5-4.9、または尿量 500 mL/日未満'], [4, '5.0以上、または尿量 200 mL/日未満']],
      auto: function (C) { var c = C.n('cr'), u = C.n('uo'), a = -1, b = u === null ? -1 : u < 200 ? 4 : u < 500 ? 3 : 0; if (c !== null) { c = C.round(c, 2); a = c >= 5 ? 4 : c >= 3.5 ? 3 : c >= 2 ? 2 : c >= 1.2 ? 1 : 0; } if (a < 0) return b === 4 ? 4 : b < 0 ? -1 : 'クレアチニンも入れてください。'; return Math.max(a, b); } },
    { id: 'base_i', opt: true, f: [{ id: 'base', label: 'もとのSOFA', unit: '点', min: 0, max: 24, int: true, opt: true, help: '今回の病気の前の点数。もとの臓器障害が分からなければ0点とみなします。' }] }
  ],
  compute: function (C, R) {
    var o = { rows: [], warn: [] }, b = C.n('base'), d, x = C.pf(), a = [], u = C.n('nad') || 0, v = C.n('adr') || 0;
    if (x !== null) o.rows.push(['P/F比', C.fix(x, 0)]);
    if (R.done) {
      d = R.total - (b || 0);
      if (b !== null) o.rows.push(['もとの点数からの変化', (d > 0 ? '+' : '') + d + '点', { lg: 1 }]);
      if (d >= 2) o.mean = '感染症が疑われる人なら、**敗血症の基準（SOFA 2点以上の急な上昇）に当たります**。' + (b === null ? 'もとの点数は0点とみなしています。' : '');
      else o.mean = '敗血症の基準（2点以上の急な上昇）には届きません。**届かなくても、感染症の検査や治療を遅らせる理由にはなりません。**';
      if (b !== null) o.say = 'もとの点数 ' + b + '点からの変化 ' + (d > 0 ? '+' : '') + d + '点';
      if (b !== null) o.sayB = 'もとの点数 ' + b + 'から' + (d > 0 ? '+' : '') + d;
    }
    if (u > 5 || v > 5) a.push('ノルアドレナリンまたはアドレナリンの量が5 µg/kg/分を超えています。流量（mL/時）を入れていないか確かめてください。');
    if (C.n('map') !== null && C.n('map') < 50 && !u && !v && !C.n('dopa')) a.push(['d', '平均動脈圧が50 mmHg未満です。採点より先に、循環の立て直しを。']);
    o.warn = a;
    return o;
  },
  out: function (C) { var s = C.s('support'); return { support: s ? 1 : null }; },
  outKeys: ['support'],
  change: function (d) { return d >= 2 ? '2点以上の上昇です。新しい臓器障害や、感染の悪化がないかを確かめてください。' : ''; },
  ex: [
    [{ pao2: 400, fio2: 100 }, { v: 0 }, 'P/F 400'],
    [{ pao2: 399, fio2: 100 }, { v: 1 }],
    [{ pao2: 299, fio2: 100 }, { v: 2 }],
    [{ pao2: 80, fio2: 50 }, { v: '–', rows: { 'P/F比': '160' } }, '呼吸補助を答えるまで点を出さない'],
    [{ pao2: 80, fio2: 50, support: 0 }, { v: 2, full: '呼吸：2（P/F 200未満、呼吸補助なし・2点まで；' }],
    [{ pao2: 80, fio2: 50, support: 1 }, { v: 3 }],
    [{ pao2: 99, fio2: 100, support: 1 }, { v: 4 }],
    [{ pao2: 10.6658, pao2_u: 1, fio2: 0.5, fio2_u: 1, support: 1 }, { v: 3, rows: { 'P/F比': '160' } }, 'kPaと割合'],
    [{ pltn: 15 }, { v: 0 }], [{ pltn: 14.9 }, { v: 1 }], [{ pltn: 9.9 }, { v: 2 }], [{ pltn: 4.9 }, { v: 3 }], [{ pltn: 1.9 }, { v: 4 }], [{ pltn: 99, pltn_u: 1 }, { v: 2 }, '99×10³/µL'],
    [{ bil: 1.1 }, { v: 0 }], [{ bil: 1.2 }, { v: 1 }], [{ bil: 2 }, { v: 2 }], [{ bil: 6 }, { v: 3 }], [{ bil: 12 }, { v: 4 }],
    [{ map: 70 }, { v: 0 }], [{ map: 69 }, { v: 1 }], [{ dopa: 5 }, { v: 2 }], [{ dobu: 3 }, { v: 2 }], [{ dopa: 5.1 }, { v: 3 }], [{ nad: 0.1 }, { v: 3 }], [{ adr: 0.11 }, { v: 4 }], [{ dopa: 15.1 }, { v: 4 }],
    [{ gcs: 15 }, { v: 0 }], [{ gcs: 13 }, { v: 1 }], [{ gcs: 10 }, { v: 2 }], [{ gcs: 6 }, { v: 3 }], [{ gcs: 5 }, { v: 4 }],
    [{ cr: 1.1 }, { v: 0 }], [{ cr: 1.2 }, { v: 1 }], [{ cr: 2 }, { v: 2 }], [{ cr: 3.5 }, { v: 3 }], [{ cr: 5 }, { v: 4 }], [{ cr: 1, uo: 499 }, { v: 3 }], [{ cr: 1, uo: 199 }, { v: 4 }], [{ cr: 1, uo: 500 }, { v: 0 }],
    [{ pao2: 80, fio2: 50, support: 1, pltn: 9, bil: 1, map: 65, gcs: 13, cr: 2.2, base: 1 }, { v: 9, rows: { 'もとの点数からの変化': '+8点' }, mean: '敗血症の基準', full: ['SOFA：9点（0-24点）', 'もとの点数 1点からの変化 +8点'], brief: 'SOFA 9/24' }, '6臓器'],
    [{ pao2: 400, fio2: 100, pltn: 20, bil: 0.8, map: 80, gcs: 14, cr: 0.8 }, { v: 1, mean: '届きません' }, '2点未満']
  ],
  about: [
    '呼吸、凝固、肝、循環、中枢神経、腎の6つを0-4点で採点し、臓器障害の重さを0-24点で表します。集中治療室での経過をみるために作られました[[1]]。',
    '敗血症の国際的な定義（Sepsis-3）と日本版ガイドラインでは、**感染症があり、SOFAが2点以上急に上がったとき**を敗血症とします。もとの臓器障害が分からない人は、もとの点数を0点とみなします[[2,3]]。'
  ],
  tips: [
    ['いつの値を使いますか', '24時間の中で最も悪い値を使います。毎日同じ時刻に採点すると、変化を読みやすくなります[[1]]。'],
    ['呼吸補助がない人のP/F 200未満は', '元の表では、3点と4点は「呼吸補助あり」が条件です。補助がなければ2点になります[[2]]。'],
    ['ちょうど境目の値は', '元の表には、ビリルビン12.0とクレアチニン5.0がどちらの点にも入っていません。このページでは4点としています[[2]]。ドパミンちょうど5 µg/kg/分は、原著に合わせて2点としました[[1]]。'],
    ['バソプレシンなど、表にない薬は', '元の表に決まりがありません。SOFA-2では、種類や量を問わず2点以上として数えます[[4]]。使った薬の名前を記録に残してください。'],
    ['透析中の人は', '元の表に透析の決まりはありません。扱いを施設で決め、記録に残してください。{{sofa2_score|SOFA-2}}では、腎代替療法を受けていれば4点と決められています[[4]]。']
  ],
  read: [
    '感染が疑われる入院患者では、SOFA 2点以上で院内死亡がおよそ10%と報告されています[[2]]。',
    { cap: 'ICUの352人での死亡率（1999年、ベルギーの1施設）[[5]]', head: ['点数や変化', '死亡率'], rows: [['最初、または最高が12点以上', '80%を超える'], ['48時間で低下', '6%未満（最初が11点以下の人）'], ['48時間で不変・上昇、最初が8-11点', '60%'], ['48時間で不変・上昇、最初が2-7点', '37%']] },
    '古い1施設の成績です。今の患者さんの死亡率として、そのまま説明には使えません。'
  ],
  notes: [
    '敗血症性ショックは、輸液をしても平均動脈圧65 mmHg以上を保つのに昇圧薬が必要で、かつ乳酸値が2 mmol/L（18 mg/dL）を超える状態です[[2]]。SOFAの点だけでは判定できません。',
    '2025年に改訂版の{{sofa2_score|SOFA-2}}が発表されました。境目の値も薬の数え方も違うので、**点数を混ぜて比べないでください**[[4]]。Sepsis-3の敗血症の定義は、元のSOFAで作られています。',
    '慢性の肝疾患、腎不全、血小板減少がある人は、普段から点が付きます。もとの点数との差で判断します。',
    '日ごとの点数を並べて残すときは、{{sofa_handoff|SOFAの経過記録}}が使えます。'
  ],
  next: [['sofa2_score', '同じ値のまま、2025年改訂版で採点'], ['qsofa_score', '病棟や救急外来での目安'], ['gcs_score', 'E・V・Mから採点'], ['gamma_calculator', '流量をµg/kg/分に換算'], ['renal_function', 'eGFRとCCr']],
  related: ['news2_calculator', 'cam_icu', 'rass_score'],
  refs: [
    ['Vincent JL, et al. Intensive Care Med. 1996;22:707-710', 'https://pubmed.ncbi.nlm.nih.gov/8844239/', '原著'],
    ['Singer M, et al. JAMA. 2016;315:801-810（Sepsis-3）', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4968574/', '採点表、敗血症と敗血症性ショックの定義'],
    ['Shime N, et al. J Intensive Care. 2025;13:15', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11907869/', '日本版敗血症診療ガイドライン2024（英語版）'],
    ['Ranzani OT, et al. JAMA. 2025;334:2090-2103', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12573119/', 'SOFA-2の採点表と検証'],
    ['Ferreira FL, et al. JAMA. 2001;286:1754-1758', 'https://pubmed.ncbi.nlm.nih.gov/11594901/', '点数の推移と死亡率']
  ],
  checked: '2026-12-25'
},
{
  slug: 'sofa2_score', name: 'SOFA-2', sub: '臓器障害の重さ（2025年改訂）', g: 1, type: 'sum', max: 24, cmp: true,
  kw: 'SOFA2 改訂SOFA 敗血症 臓器障害 ICU 集中治療 ECMO 補助循環 腎代替療法',
  desc: '2025年に発表されたSOFA-2を、検査値と治療内容から自動判定します。ECMO、せん妄の薬、ノルアドレナリンとアドレナリンの合計量、尿量の条件まで反映します。',
  lead: '2025年に改訂された採点法です。高流量鼻カニュラ、ECMO、腎代替療法の数え方が決まりました。',
  meta: '6臓器・0-24点',
  cite: 'SOFA-2（Ranzani ら. JAMA 2025;334:2090-2103）',
  fn: {
    pf: function () { var a = this.n('pao2'), b = this.n('fio2'); return a !== null && b ? a / b * 100 : null; },
    sf: function () { var a = this.n('spo2'), b = this.n('fio2'); return this.pf() === null && a !== null && a < 98 && b ? a / b * 100 : null; },
    rt: function () { var x = this.pf(), c = [300, 225, 150, 75], i, n = 0; if (x === null) { x = this.sf(); c = [300, 250, 200, 120]; } if (x === null) return -1; for (i = 0; i < 4; i++) if (x <= c[i]) n++; return n; }
  },
  items: [
    { id: 'brain', label: '脳', sub: 'GCS', link: true, how: '鎮静中は、鎮静前の最後のGCSを使う。分からなければ0点。', f: [GCSF],
      opts: [[0, 'GCS 15', '親指を立てる、握る、ピースができる'], [1, 'GCS 13-14、またはせん妄の薬を使用', '痛み刺激の場所に手を持ってくる'], [2, 'GCS 9-12', '痛み刺激から手を引っ込める'], [3, 'GCS 6-8', '痛み刺激で腕を曲げる'], [4, 'GCS 3-5', '痛み刺激で腕を伸ばす、反応なし、全身のミオクローヌス']],
      auto: function (C) { var x = C.n('gcs'); return x === null ? -1 : x >= 15 ? (C.s('delir') ? 1 : 0) : x >= 13 ? 1 : x >= 9 ? 2 : x >= 6 ? 3 : 4; },
      why: function (C) { var x = C.n('gcs'); return x === null ? '' : x >= 15 && C.s('delir') ? 'GCS 15、せん妄の薬を使用' : x === 13 || x === 14 ? 'GCS 13-14' : ''; },
      tip: '3つの要素をすべては評価できないとき（挿管中など）は、運動の反応で選びます。' },
    { id: 'delir', label: 'せん妄の治療薬', seg: true, brief: false, how: 'GCS 15でも、使っていれば1点。短期・長期を問わない。', show: function (C) { return C.n('gcs') === 15; }, opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'resp', label: '呼吸', sub: 'PaO₂ / FiO₂', link: true, how: '血液ガスがなければ、SpO₂が98%未満のときだけSpO₂ / FiO₂で代用する。', f: [PAO2, FIO2, { id: 'spo2', key: 'spo2', label: 'SpO₂', unit: '%', min: 40, max: 100, opt: true }],
      opts: [[0, 'P/F 300超'], [1, 'P/F 300以下'], [2, 'P/F 225以下', '150以下でも、高度な呼吸補助がなければ2点まで'], [3, 'P/F 150以下で、高度な呼吸補助あり'], [4, 'P/F 75以下で、高度な呼吸補助あり', 'またはECMO']],
      auto: function (C) { var t = C.rt(), a = C.s('adv'), m = C.s('mech'); if (m === 'er' || m === 'ec') return 4; if (t < 0) return C.n('pao2') === null && C.n('spo2') !== null && C.n('spo2') >= 98 ? 'SpO₂が98%以上のときは、SpO₂では判定できません。PaO₂を入れてください。' : -1; if (t < 3) return t; if (a === null) return '呼吸補助の有無で点が変わります。下で選んでください。'; return a === 0 ? 2 : t; },
      why: function (C) {
        var m = C.s('mech'), t = C.rt(), a = C.s('adv'), p = C.pf() !== null, c = p ? [300, 225, 150, 75] : [300, 250, 200, 120], n = p ? 'P/F ' : 'S/F ', z;
        if (m === 'er') return '呼吸のためのECMO';
        if (m === 'ec') return '循環のためのECMO・呼吸も4点';
        if (t < 0) return '';
        z = t ? n + c[t - 1] + '以下' : n + '300超';
        return t < 3 ? z : z + (a === 1 ? '、高度な呼吸補助あり' : a === 2 ? '、機器がないか使わない方針' : '、高度な呼吸補助なし・2点まで');
      },
      say: function (C) { var x = C.pf(), y = C.sf(); return x !== null ? 'P/F ' + C.fix(x, 0) : y !== null ? 'S/F ' + C.fix(y, 0) : ''; },
      tip: ['吸引の直後など、1時間以内の一時的な変化は数えません。', 'SpO₂ / FiO₂の境目は、300、250、200、120です。'] },
    { id: 'adv', key: 'support', label: '高度な呼吸補助', seg: true, v: true, opt: true, brief: false, how: '高流量鼻カニュラ、CPAP、BiPAP、NIV、人工呼吸器、在宅人工呼吸のどれか。', show: function (C) { return C.rt() >= 3; }, opts: [[0, 'なし'], [1, 'あり'], [2, '機器がない、または使わない方針']] },
    { id: 'cardio', label: '循環', sub: '平均動脈圧と昇圧薬', link: true, how: '1時間以上続けて点滴した薬だけを、µg/kg/分で入れる。ノルアドレナリンとアドレナリンは**合計**で判定する。', f: [MAP].concat(DRUGS),
      opts: [[0, '平均動脈圧 70 mmHg以上', '薬なし'], [1, '平均動脈圧 70 mmHg未満', '薬なし'], [2, 'NA＋Ad 0.2以下', 'またはほかの昇圧薬・強心薬だけ（量を問わない）'], [3, 'NA＋Ad 0.2超-0.4', 'または0.2以下に、ほかの薬を併用'], [4, 'NA＋Ad 0.4超', 'または0.2超-0.4に、ほかの薬を併用。または補助循環']],
      auto: function (C) {
        var m = C.n('map'), s = C.round((C.n('nad') || 0) + (C.n('adr') || 0), 4), d = C.n('dopa') || 0, b = C.n('dobu') || 0, o = C.s('oth'), x = C.s('mech'), p;
        if (x === 'ec' || x === 'mc') return 4;
        if (s > 0.4) return 4;
        p = o === 1 || b > 0 || (d > 0 && s > 0);
        if (s > 0.2) return p ? 4 : 3;
        if (s > 0) return p ? 3 : 2;
        if (d > 0) return d > 40 ? 4 : d > 20 ? 3 : 2;
        if (p) return 2;
        if (m === null) return -1;
        if (o === 2) return m >= 70 ? 0 : m >= 60 ? 1 : m >= 50 ? 2 : m >= 40 ? 3 : 4;
        return m < 70 ? 1 : 0;
      },
      why: function (C) {
        var m = C.n('map'), s = C.round((C.n('nad') || 0) + (C.n('adr') || 0), 4), d = C.n('dopa') || 0, b = C.n('dobu') || 0, o = C.s('oth'), x = C.s('mech'), p = o === 1 || b > 0 || (d > 0 && s > 0);
        if (x === 'ec') return '循環のためのECMO';
        if (x === 'mc') return '補助循環：IABP・補助人工心臓など';
        if (s > 0.4) return 'NA＋Ad 0.4超';
        if (s > 0) return 'NA＋Ad ' + (s > 0.2 ? '0.2超-0.4' : '0.2以下') + (p ? '、ほかの昇圧薬・強心薬を併用' : '');
        if (d > 0) return 'ドパミン ' + (d > 40 ? '40超' : d > 20 ? '20超-40' : '20以下');
        if (p) return 'ほかの昇圧薬・強心薬だけ・NAとAdなし';
        if (m !== null && o === 2) return '昇圧薬を使わない方針、平均動脈圧 ' + (m >= 70 ? '70以上' : m >= 60 ? '60-69' : m >= 50 ? '50-59' : m >= 40 ? '40-49' : '40未満');
        return '';
      },
      say: function (C) { var a = C.n('nad'), b = C.n('adr'); return a !== null && b !== null ? 'NA＋Ad ' + C.round(a + b, 3) : ''; },
      tip: ['ノルアドレナリンの量は、塩を除いた量（base）で数えます。国内の注射剤（1アンプル1 mg）は塩を除いた量で表示されているので、換算はいりません[[4]]。', 'ドパミンだけを使っているときは、20以下で2点、20超-40で3点、40超で4点です。'] },
    { id: 'oth', label: 'ほかの昇圧薬・強心薬', seg: true, v: true, brief: false, how: 'バソプレシン、フェニレフリン、ミルリノンなど。ドパミンとドブタミンは上の欄へ。', opts: [[0, 'なし'], [1, 'あり'], [2, '昇圧薬がない、または使わない方針']] },
    { id: 'mech', label: '補助循環・ECMO', seg: true, v: true, brief: false, opts: [[0, 'なし'], ['er', '呼吸のためのECMO'], ['ec', '循環のためのECMO'], ['mc', 'IABP、補助人工心臓、Impellaなど']] },
    { id: 'liver', label: '肝', sub: '総ビリルビン', f: [BIL], opts: [[0, '1.2 mg/dL以下'], [1, '1.2超-3.0'], [2, '3.0超-6.0'], [3, '6.0超-12.0'], [4, '12.0超']],
      auto: function (C) { var x = C.n('bil'); if (x === null) return -1; x = C.round(x, 2); return x > 12 ? 4 : x > 6 ? 3 : x > 3 ? 2 : x > 1.2 ? 1 : 0; } },
    { id: 'renal', label: '腎', sub: 'クレアチニン・尿量・腎代替療法', link: true, f: [CR],
      opts: [[0, 'クレアチニン 1.2 mg/dL以下'], [1, '1.2超-2.0', 'または尿量0.5 mL/kg/時未満が6-12時間'], [2, '2.0超-3.5', 'または尿量0.5 mL/kg/時未満が12時間以上'], [3, '3.5超', 'または尿量0.3 mL/kg/時未満が24時間以上、無尿が12時間以上'], [4, '腎代替療法を受けている', 'または受けていないが、基準を満たす']],
      auto: function (C) { var c = C.n('cr'), u = C.s('uo2'), r = C.s('rrt'), a; if (r) return 4; if (c === null) return u === 3 ? 3 : u === null ? -1 : 'クレアチニンも入れてください。'; c = C.round(c, 2); a = c > 3.5 ? 3 : c > 2 ? 2 : c > 1.2 ? 1 : 0; return Math.max(a, u || 0); },
      why: function (C) {
        var c = C.n('cr'), u = C.s('uo2') || 0, r = C.s('rrt'), a;
        if (r === 1) return '腎代替療法を受けている';
        if (r === 2) return '腎代替療法は受けていないが、基準を満たす';
        if (c !== null) c = C.round(c, 2);
        a = c === null ? -1 : c > 3.5 ? 3 : c > 2 ? 2 : c > 1.2 ? 1 : 0;
        return u > a ? '尿量 ' + C.t('uo2') : '';
      } },
    { id: 'uo2', label: '尿量の低下', seg: true, v: true, brief: false, opts: [[0, 'なし'], [1, '0.5 mL/kg/時未満が、6-12時間'], [2, '0.5 mL/kg/時未満が、12時間以上'], [3, '0.3 mL/kg/時未満が24時間以上、または無尿が12時間以上']] },
    { id: 'rrt', label: '腎代替療法', seg: true, v: true, brief: false, how: '維持透析を含む。間欠的な透析では、透析をしない日も4点。中毒物質の除去など、腎臓以外の理由だけのときは「なし」。', opts: [[0, 'なし'], [1, '受けている'], [2, '受けていないが、下の基準を満たす']] },
    { id: 'plt', label: '止血', sub: '血小板数', f: [PLT], opts: [[0, '15万超'], [1, '15万以下'], [2, '10万以下'], [3, '8万以下'], [4, '5万以下']],
      auto: function (C) { var x = C.n('pltn'); return x === null ? -1 : x <= 5 ? 4 : x <= 8 ? 3 : x <= 10 ? 2 : x <= 15 ? 1 : 0; } }
  ],
  fill: { label: '答えていない薬・補助循環・尿量・透析をすべて「なし」にする', only: ['delir', 'oth', 'mech', 'uo2', 'rrt'], done: '残りの治療を「なし」にしました' },
  compute: function (C, R) {
    var o = { rows: [], warn: [] }, x = C.pf(), y = C.sf(), a = C.n('nad'), b = C.n('adr'), d = C.n('dopa') || 0, s = (a || 0) + (b || 0);
    if (x !== null) o.rows.push(['P/F比', C.fix(x, 0)]); else if (y !== null) o.rows.push(['SpO₂ / FiO₂', C.fix(y, 0)]);
    if (s > 0) o.rows.push(['ノルアドレナリン＋アドレナリン', C.round(s, 3) + ' µg/kg/分']);
    if (s > 5) o.warn.push('ノルアドレナリンとアドレナリンの合計が5 µg/kg/分を超えています。流量（mL/時）を入れていないか確かめてください。');
    if (d > 0 && s === 0 && (C.n('dobu') > 0 || C.s('oth') === 1)) o.warn.push('ドパミンと、ノルアドレナリン・アドレナリン以外の薬の併用は、原著に点の決まりがありません。ドパミンの量で判定しています。');
    if (C.s('oth') === 2 && (s > 0 || d > 0)) o.warn.push('昇圧薬の量が入っています。「使わない方針」は、薬を使っていない人のための選択肢です。');
    if (C.s('mech') === 'ec') o.warn.push('循環のためのECMOは、循環と呼吸の両方が4点です。');
    if (R.done) o.mean = '6臓器の合計です。**元のSOFAとは境目が違うので、混ぜて比べません。** 敗血症の定義（2点以上の上昇）は、元のSOFAで作られています。';
    return o;
  },
  change: function (d) { return d ? '同じSOFA-2どうしの比較です。元のSOFAの点数とは比べられません。' : ''; },
  ex: [
    [{ gcs: 15, delir: 0 }, { v: 0 }], [{ gcs: 15, delir: 1 }, { v: 1 }, 'せん妄の薬'], [{ gcs: 13 }, { v: 1 }], [{ gcs: 12 }, { v: 2 }], [{ gcs: 9 }, { v: 2 }], [{ gcs: 8 }, { v: 3 }], [{ gcs: 5 }, { v: 4 }],
    [{ pao2: 301, fio2: 100 }, { v: 0 }], [{ pao2: 300, fio2: 100 }, { v: 1 }], [{ pao2: 225, fio2: 100 }, { v: 2 }], [{ pao2: 150, fio2: 100, adv: 0 }, { v: 2 }], [{ pao2: 150, fio2: 100, adv: 1 }, { v: 3 }], [{ pao2: 75, fio2: 100, adv: 1 }, { v: 4 }], [{ pao2: 75, fio2: 100, adv: 2 }, { v: 4 }, '機器がない'],
    [{ spo2: 97, fio2: 32 }, { v: 0, rows: { 'SpO₂ / FiO₂': '303' } }], [{ spo2: 90, fio2: 36 }, { v: 2 }, 'S/F 250'], [{ spo2: 98, fio2: 50 }, { v: '–' }, 'SpO₂ 98%以上は使えない'],
    [{ map: 70 }, { v: 0 }], [{ map: 69 }, { v: 1 }], [{ nad: 0.2 }, { v: 2 }], [{ nad: 0.15, adr: 0.1 }, { v: 3, rows: { 'ノルアドレナリン＋アドレナリン': '0.25 µg/kg/分' } }, 'NAとAdを足す'], [{ nad: 0.4 }, { v: 3 }], [{ nad: 0.41 }, { v: 4 }], [{ nad: 0.1, dobu: 3 }, { v: 3 }, '低用量＋併用'], [{ nad: 0.3, oth: 1 }, { v: 4 }], [{ oth: 1 }, { v: 2 }], [{ dopa: 20 }, { v: 2 }], [{ dopa: 40 }, { v: 3 }], [{ dopa: 41 }, { v: 4 }],
    [{ mech: 'mc' }, { v: 4 }], [{ mech: 'er' }, { v: 4 }, '呼吸のECMOは呼吸だけ4点'], [{ mech: 'ec' }, { v: 8, warn: '循環と呼吸の両方' }], [{ map: 55, oth: 2 }, { v: 2 }, '昇圧薬を使わない方針'],
    [{ bil: 1.2 }, { v: 0 }], [{ bil: 3 }, { v: 1 }], [{ bil: 6 }, { v: 2 }], [{ bil: 12 }, { v: 3 }], [{ bil: 12.1 }, { v: 4 }],
    [{ cr: 1.2 }, { v: 0 }], [{ cr: 2 }, { v: 1 }], [{ cr: 3.5 }, { v: 2 }], [{ cr: 3.6 }, { v: 3 }], [{ cr: 1, uo2: 2 }, { v: 2 }], [{ rrt: 1 }, { v: 4 }], [{ cr: 5, rrt: 2 }, { v: 4 }],
    [{ pltn: 15.1 }, { v: 0 }], [{ pltn: 15 }, { v: 1 }], [{ pltn: 10 }, { v: 2 }], [{ pltn: 8 }, { v: 3 }], [{ pltn: 5 }, { v: 4 }],
    /* カルテ用の文に、点が決まった理由が入力どおりに出るか */
    [{ gcs: 15, delir: 1 }, { full: '脳：1（GCS 15、せん妄の薬を使用' }, '理由：せん妄の薬'], [{ gcs: 14 }, { full: '脳：1（GCS 13-14' }],
    [{ pao2: 150, fio2: 100, adv: 0 }, { v: 2, full: '呼吸：2（P/F 150以下、高度な呼吸補助なし・2点まで' }], [{ pao2: 75, fio2: 100, adv: 2 }, { v: 4, full: 'P/F 75以下、機器がないか使わない方針' }], [{ spo2: 90, fio2: 75, adv: 1 }, { v: 4, full: 'S/F 120以下、高度な呼吸補助あり' }, 'S/F 120'], [{ mech: 'er' }, { full: '呼吸：4（呼吸のためのECMO' }],
    [{ map: 55, oth: 2 }, { full: '循環：2（昇圧薬を使わない方針、平均動脈圧 50-59' }], [{ map: 35, oth: 2 }, { v: 4, full: '平均動脈圧 40未満' }], [{ mech: 'mc' }, { full: '循環：4（補助循環' }], [{ mech: 'ec' }, { full: ['循環：4（循環のためのECMO', '呼吸：4（循環のためのECMO'] }],
    [{ dopa: 41 }, { full: '循環：4（ドパミン 40超' }], [{ dobu: 3 }, { v: 2, full: '循環：2（ほかの昇圧薬・強心薬だけ' }], [{ nad: 0.1, dobu: 3 }, { full: '循環：3（NA＋Ad 0.2以下、ほかの昇圧薬・強心薬を併用' }], [{ nad: 0.3, oth: 1 }, { full: '循環：4（NA＋Ad 0.2超-0.4、ほかの昇圧薬・強心薬を併用' }],
    [{ uo2: 3 }, { v: 3, full: '腎：3（尿量 0.3 mL/kg/時未満が24時間以上' }], [{ cr: 1, uo2: 1 }, { v: 1, full: '腎：1（尿量 0.5 mL/kg/時未満が、6-12時間' }], [{ cr: 3, uo2: 1 }, { v: 2, full: '腎：2（2.0超-3.5' }], [{ rrt: 1 }, { full: '腎：4（腎代替療法を受けている' }],
    [{ gcs: 14, pao2: 140, fio2: 100, adv: 1, nad: 0.1, oth: 0, mech: 0, bil: 1.5, cr: 1.5, uo2: 0, rrt: 0, pltn: 12 }, { v: 9, brief: 'SOFA-2 9/24', mean: '混ぜて比べません' }, '6臓器']
  ],
  about: [
    'SOFAの改訂版です。1996年の作成後に広まった高流量鼻カニュラ、ECMO、ノルアドレナリンを中心とした昇圧療法に合わせ、採点の決まりが作り直されました。9か国の約334万件のICU入室データで検証され、日本も含まれています[[1]]。',
    '6つの臓器を0-4点、合計0-24点で表すところは同じです。境目の値と、薬や機器の数え方が変わりました。'
  ],
  tips: [
    ['測っていない項目は', '初日は0点とみなします。2日目からは、最後に測った値をそのまま使います[[1]]。'],
    ['鎮静中のGCSは', '鎮静を始める前の最後の値を使います。分からなければ0点です[[1]]。'],
    ['呼吸補助を使えないときは', '高度な呼吸補助がなければ、P/Fがどれほど低くても2点までです。ただし、機器がない場合や治療の上限として使わない場合は、P/Fの値だけで3点、4点を付けます[[1]]。'],
    ['ECMOは', '呼吸のためなら呼吸だけ4点。循環のためなら、呼吸と循環の両方が4点です[[1]]。'],
    ['腎代替療法の基準とは', '受けていない人では、「クレアチニン1.2 mg/dL超、または尿量0.3 mL/kg/時未満が6時間を超える」に加え、「カリウム6.0 mmol/L以上」か「pH 7.20以下かつ重炭酸イオン12 mmol/L以下」があれば4点です[[1]]。'],
    ['昇圧薬を使わない方針のときは', '平均動脈圧だけで判定します。70以上0点、60-69で1点、50-59で2点、40-49で3点、40未満で4点です[[1]]。']
  ],
  read: [
    { cap: '元のSOFAとの主な違い[[1,2]]', head: ['臓器', '元のSOFA', 'SOFA-2'], rows: [
      ['脳', 'GCS 10-12で2点、6-9で3点', 'GCS 9-12で2点、6-8で3点。せん妄の薬で1点'],
      ['呼吸', 'P/F 400、300、200、100未満', 'P/F 300、225、150、75以下。呼吸補助の範囲を明記'],
      ['循環', 'ドパミンの量が中心。NA・Adは0.1で分ける', 'NA＋Adの合計を0.2と0.4で分ける。補助循環は4点'],
      ['肝', '1.2、2.0、6.0、12.0 mg/dL', '1.2、3.0、6.0、12.0 mg/dL'],
      ['腎', 'クレアチニン5.0以上で4点', '腎代替療法で4点。尿量は体重あたりで判定'],
      ['止血', '15万、10万、5万、2万未満', '15万、10万、8万、5万以下']] },
    'ICUでの死亡の見分けやすさ（AUROC）は、SOFA-2が0.79、元のSOFAが0.77でした。米国の約28万9千人を両方で採点すると、49%は同じ点、40%はSOFA-2が低く、11%は高くなりました[[1]]。'
  ],
  notes: [
    '検証は成人のICU患者で行われています。一般病棟や救急外来、小児での使い方は決まっていません。',
    '**敗血症の診断には、いまのところ元の{{sofa_score|SOFA}}を使います。** Sepsis-3の定義はSOFA-2では作り直されていません[[1,2]]。',
    '論文の表では、循環4点の欄の下限が「.02」と印刷されています。前後の区分と合わないため、0.2の誤植と判断しました[[1]]。'
  ],
  next: [['sofa_score', '同じ値のまま、元のSOFAで採点'], ['gcs_score', 'E・V・Mから採点'], ['gamma_calculator', '流量をµg/kg/分に換算']],
  related: ['qsofa_score', 'news2_calculator', 'cam_icu', 'rass_score'],
  refs: [
    ['Ranzani OT, et al. JAMA. 2025;334:2090-2103', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12573119/', 'SOFA-2の採点表と注記、検証の成績'],
    ['Singer M, et al. JAMA. 2016;315:801-810（Sepsis-3）', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4968574/', '元のSOFAの採点表と敗血症の定義'],
    ['Moreno R, et al. JAMA Netw Open. 2025;8:e2545040', 'https://pubmed.ncbi.nlm.nih.gov/41159829/', 'SOFA-2の作成過程（抄録）'],
    ['ノルアドリナリン注1mg 電子添文 2026年4月改訂（第2版）', 'https://www.pmda.go.jp/PmdaSearch/iyakuDetail/ResultDataSetPDF/530258_2451401A1034_2_04', '組成（ノルアドレナリンとして1 mg）']
  ],
  checked: '2026-12-25'
},
{
  slug: 'qsofa_score', name: 'qSOFA', sub: '感染が疑われる人の重症化', g: 1, type: 'sum', max: 3, type2: 'yn', cmp: true,
  kw: 'quick SOFA 敗血症 感染症 スクリーニング 救急外来 病棟 呼吸数',
  desc: 'qSOFAの3項目を確かめ、次に何をするかまで示します。スクリーニングに単独で使わないという最新のガイドラインの位置づけも載せています。',
  lead: '検査なしで確かめられます。**2点以上なら、臓器障害を調べます。**',
  meta: '3項目・0-3点',
  cite: 'Sepsis-3（Singer 2016）',
  items: [
    { id: 'rr', label: '呼吸数 22回/分以上', yn: true, short: '呼吸数22以上', opts: [[0, 'なし'], [1, 'あり']], how: '安静にして、1分間数える。' },
    { id: 'ams_i', label: '意識の変容', yn: true, short: '意識の変容', key: 'ams', opts: [[0, 'なし'], [1, 'あり']], how: 'GCS 15未満。普段と違う、という家族の言葉も手がかりになります。' },
    { id: 'sbp', label: '収縮期血圧 100 mmHg以下', yn: true, short: '収縮期血圧100以下', opts: [[0, 'なし'], [1, 'あり']] }
  ],
  fill: { label: '残りをすべて「なし」にする' },
  bands: [[0, 1, '陰性', 0, '陰性でも敗血症は否定できません。心配な所見があれば、NEWS2やSOFAで評価します。'], [2, 3, '陽性', 3, '**臓器障害を調べ、SOFAを採点してください。** 乳酸値、血液培養、抗菌薬の開始も並行して検討します。']],
  compute: function (C, R) {
    if (!R.done && R.total >= 2) {
      return {
        band: { label: 'すでに陽性（2点以上）。残り' + R.miss.length + '項目', tone: 3, i: 1 },
        mean: '**すでに2点以上のため陽性です。臓器障害を調べ、SOFAを採点してください。** 乳酸値、血液培養、抗菌薬の開始も並行して検討します。残りの項目も確かめて記録します。'
      };
    }
    return {};
  },
  ex: [
    [{ rr: 0, ams_i: 0, sbp: 0 }, { v: 0, band: '陰性' }],
    [{ rr: 1, ams_i: 0, sbp: 0 }, { v: 1, band: '陰性' }],
    [{ rr: 1, sbp: 1 }, { v: 2, band: 'すでに陽性（2点以上）。残り1項目', mean: 'すでに2点以上のため陽性' }, '2項目が「あり」なら残り1項目を待たずに陽性'],
    [{ rr: 1, ams_i: 0, sbp: 1 }, { v: 2, band: '陽性' }],
    [{ rr: 1, ams_i: 1, sbp: 1 }, { v: 3, band: '陽性' }]
  ],
  about: [
    '感染が疑われる**成人**のうち、重症化しやすい人をベッドサイドで見つける目安です。3項目のうち2つ以上で陽性とします[[1]]。',
    '救急外来や一般病棟など、**ICUの外で使います**。ICUでは、SOFAのほうが死亡をよく見分けます[[1]]。',
    '敗血症の診断には使いません。診断は、感染症があり、SOFAが2点以上急に上がったかで決めます[[1,2]]。'
  ],
  read: [
    { cap: '死亡の予測での比較（26研究のメタ解析）[[3]]', head: ['', '感度', '特異度'], rows: [['qSOFA 2点以上', '46%', '82%'], ['SIRS 2項目以上', '82%', '24%'], ['NEWS（境目は研究により2-8点）', '73%', '52%']] },
    '特異度は高めですが、見逃しが多い尺度です。陽性なら臓器障害を調べる合図とし、陰性でも安心はできません。',
    { cap: 'ガイドラインの位置づけ', rows: [
      ['国際ガイドライン2021[[4]]', 'SIRS、NEWS、MEWSと比べ、qSOFAを**単独の**スクリーニングに使わないことを強く推奨'],
      ['国際ガイドライン2026[[5]]', '入院中の急性期患者では、単独のスクリーニングとして、qSOFAよりNEWS、NEWS2、MEWS、SIRSを使うことを強く推奨'],
      ['日本版ガイドライン2024[[2]]', '感度が低く、単独でのスクリーニングには疑問がある。qSOFAで疑ったらSOFAを評価する']] }
  ],
  notes: [
    '高齢者では、血流感染があっても熱が出ないことがあります。75歳を超える人の、尿路感染に伴う菌血症105例では、44例（41.9%）に初診時の発熱がありませんでした[[6]]。',
    'もとから意識障害や低血圧がある人では、普段との違いで判断します。',
    'オピオイドは、呼吸の抑制と鎮静の両方を起こします[[7]]。使用中は、呼吸数と意識の2項目を薬の影響と分けて考えます。'
  ],
  next: [['sofa_score', '臓器障害を採点'], ['news2_calculator', '7項目での早期警告'], ['gcs_score', '意識をE・V・Mで採点']],
  related: ['sofa2_score', 'aiueotips'],
  refs: [
    ['Singer M, et al. JAMA. 2016;315:801-810（Sepsis-3）', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4968574/', '3項目の基準と位置づけ'],
    ['Shime N, et al. J Intensive Care. 2025;13:15', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11907869/', '日本版敗血症診療ガイドライン2024（英語版）'],
    ['Wang C, et al. PLoS One. 2022;17:e0266755', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9012380/', '26研究のメタ解析'],
    ['Evans L, et al. Intensive Care Med. 2021;47:1181-1247', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8486643/', 'Surviving Sepsis Campaign 2021、推奨2'],
    ['Prescott HC, et al. Intensive Care Med. 2026;52:863-936', 'https://pubmed.ncbi.nlm.nih.gov/41870560/', 'Surviving Sepsis Campaign 2026。本文は有料のため、この推奨は引用した論文2本（PMC13801574、PMC13666278）で確かめました'],
    ['Laborde C, et al. Diagnostics (Basel). 2021;11:523', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8001488/', '発熱のない菌血症の割合。1施設の後ろ向き研究'],
    ['Enache AJ, et al. Clin Pharmacol. 2026;18:575330', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12812263/', 'オピオイドによる呼吸の抑制と鎮静']
  ],
  checked: '2026-12-25'
}
];

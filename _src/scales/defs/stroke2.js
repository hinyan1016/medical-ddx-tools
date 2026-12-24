'use strict';
/* 脳卒中の追加分：くも膜下出血の重症度とCT分類、再開通、病型、PFO、未破裂瘤、rt-PA
 * 出典の確認記録は作業フォルダの research/verify/stroke2.md */

const JSS_SAH = 'https://www.jstage.jst.go.jp/article/nmc/52/6/52_G3/_pdf/-char/en#page=11';
const R = {
  jss: use => ['Evidence-based guidelines for the management of aneurysmal subarachnoid hemorrhage, English edition. Neurol Med Chir (Tokyo). 2012;52:355-429', JSS_SAH, use],
  nguyen: use => ['Nguyen TA, et al. PLoS One. 2023;18:e0289267', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10443875/', use],
  degen: use => ['Degen LA, et al. Stroke. 2011;42:1546-1549', 'https://pubmed.ncbi.nlm.nih.gov/21527761/', use],
  aggarwal: use => ['Aggarwal A, et al. Neurosurg Rev. 2018;41:241-247', 'https://pubmed.ncbi.nlm.nih.gov/28299469/', use],
  lindsay: use => ['Lindsay KW, et al. J Neurosurg. 1983;58:57-62', 'https://pubmed.ncbi.nlm.nih.gov/6847910/', use],
  jung: use => ['Jung JY, et al. Korean J Anesthesiol. 2013;64:246-250', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3611075/', use],
  rosen: use => ['Rosen DS, Macdonald RL. Neurocrit Care. 2005;2:110-118', 'https://pubmed.ncbi.nlm.nih.gov/16159052/', use],
  litfl: use => ['LITFL: Hunt-Hess Scale', 'https://litfl.com/hunt-hess-scale/', use]
};

/* ───────── WFNS分類 ───────── */
const wfns = {
  slug: 'wfns_grade', aboutTitle: 'この分類でわかること', tipsTitle: '判定で迷いやすいところ', name: 'WFNS分類', sub: 'くも膜下出血の重症度', g: 0, type: 'calc',
  kw: 'WFNS 世界脳神経外科連合 くも膜下出血 SAH 重症度 グレード modified WFNS 改変WFNS GCS',
  desc: 'くも膜下出血の重症度（WFNS分類）を、GCSの合計と局所神経症状から判定します。13点と14点の扱いが違うmodified WFNSも並べ、Gradeごとの転帰とカルテ用の文を出します。',
  lead: 'GCSの合計を入れると決まります。**局所神経症状を選ぶのは、13点と14点のときだけです。**',
  meta: 'GCSと局所神経症状・Grade I-V',
  dock: 'WFNS', copyName: 'WFNS分類', valueLabel: 'WFNS分類',
  empty: 'GCSの合計を入れると、Gradeが出ます。',
  cite: 'WFNS分類（Neurol Med Chir 2012;52:355-429の表8）、modified WFNS（World Neurosurg 2015;83:801-807）',
  items: [
    { id: 'r_gcs', f: [{ id: 'gcs', key: 'gcs', label: 'GCSの合計', short: 'GCS', abbr: 'GCS', unit: '点', min: 3, max: 15, int: true, help: 'E・V・Mの合計（3-15点）。{{gcs_score|GCSを項目ごとに採点する}}' }] },
    { id: 'def', label: '局所神経症状', seg: true, how: '麻痺など（失語も含める資料があります）。13点と14点は、この有無でGradeが分かれます。', opts: [[0, 'なし'], [1, 'あり']], show: function (C) { var g = C.n('gcs'); return g === 13 || g === 14; } }
  ],
  compute: function (C) {
    var o = { rows: [], warn: [] }, g = C.n('gcs'), d = C.s('def'), mid, m, w, s,
      N = ['', 'I', 'II', 'III', 'IV', 'V'], T = [0, 0, 1, 2, 3, 4],
      W = ['', '204人中18人（9%）', '48人中10人（21%）', '14人中4人（29%）', '99人中58人（59%）', '50人中43人（86%）'],
      M = ['', '204人中18人（9%）', '38人中5人（13%）', '24人中9人（38%）', '99人中58人（59%）', '50人中43人（86%）'];
    if (g === null) return o;
    mid = g === 13 || g === 14;
    m = g === 15 ? 1 : g === 14 ? 2 : g === 13 ? 3 : g >= 7 ? 4 : 5;
    w = mid ? (d === null ? 0 : d === 1 ? 3 : 2) : m;
    o.rows.push(['modified WFNS', 'Grade ' + N[m], { lg: true, note: 'GCSだけで決まる版です。同じ研究では、' + M[m] + 'がmRS 4-6でした。' }]);
    if (!w) return o;
    s = 'GCS ' + g + '点' + (mid ? '、局所神経症状' + (d === 1 ? 'あり' : 'なし') : '');
    o.big = 't'; o.value = 'Grade ' + N[w]; o.dock = 'WFNS ' + N[w];
    o.band = { label: s, tone: T[w] };
    o.mean = 'ベトナムの3病院の研究（415人）では、入院時にGrade ' + N[w] + 'だった' + W[w] + 'が、90日後にmRS 4-6（歩行や身の回りに介助がいる状態から、死亡まで）でした。\n' +
      (g === 15 ? '**15点でも局所神経症状があるときは、表に区分がありません。**症状をそのまま書き添えます。' : '次に、評価した時刻と、鎮静・挿管・けいれんの有無を書き添えます。') + '出血の量は、Fisher分類で別に記録します。';
    if (m !== w) o.warn.push('**版によってGradeが変わる組み合わせです。**記録には、どちらの版かを書いてください。');
    o.copy = { full: ['WFNS分類：Grade ' + N[w] + '（' + s + '）', 'modified WFNS：Grade ' + N[m]], brief: 'WFNS Grade ' + N[w] + '（' + s + '）' + (m !== w ? '、modified WFNSではGrade ' + N[m] : '') };
    return o;
  },
  ex: [
    [{ gcs: 15 }, { v: 'Grade I', band: 'GCS 15点', mean: ['204人中18人（9%）', '表に区分がありません'], warn: '', rows: { 'modified WFNS': 'Grade I' }, brief: 'WFNS Grade I（GCS 15点）' }, '最も軽い段階'],
    [{ gcs: 14 }, { v: '–', rows: { 'modified WFNS': 'Grade II' } }, '局所神経症状が未入力なら、元の版は決めない'],
    [{ gcs: 14, def: 0 }, { v: 'Grade II', warn: '', rows: { 'modified WFNS': 'Grade II' } }, 'JSSガイドライン 表8'],
    [{ gcs: 14, def: 1 }, { v: 'Grade III', warn: '版によってGradeが変わる', rows: { 'modified WFNS': 'Grade II' }, brief: 'modified WFNSではGrade II' }, '2つの版で食い違う'],
    [{ gcs: 13, def: 0 }, { v: 'Grade II', warn: '版によってGradeが変わる', rows: { 'modified WFNS': 'Grade III' } }, '2つの版で逆に食い違う'],
    [{ gcs: 13, def: 1 }, { v: 'Grade III', warn: '', rows: { 'modified WFNS': 'Grade III' } }],
    [{ gcs: 12 }, { v: 'Grade IV', rows: { 'modified WFNS': 'Grade IV' } }, '境目'],
    [{ gcs: 7 }, { v: 'Grade IV' }, '境目'],
    [{ gcs: 6 }, { v: 'Grade V', mean: '50人中43人（86%）' }, '境目'],
    [{ gcs: 3 }, { v: 'Grade V', full: ['WFNS分類：Grade V（GCS 3点）', 'modified WFNS：Grade V'] }, '最も重い段階']
  ],
  about: [
    'くも膜下出血の重症度を、GCSの合計と局所神経症状で5段階に分けます[[1]][[2]]。あとから、GCSだけで決めるmodified WFNSも提案されました[[3]]。',
    { cap: '2つの版のGrade', head: ['Grade', 'WFNSのGCS', '局所神経症状', 'modified WFNSのGCS'], rows: [['I', '15', 'なし', '15'], ['II', '14-13', 'なし', '14'], ['III', '14-13', 'あり', '13'], ['IV', '12-7', '問わない', '12-7'], ['V', '6-3', '問わない', '6-3']], stack: false }
  ],
  tips: [
    ['13点と14点で、何が違いますか', '元の版は、局所神経症状の有無でIIとIIIに分けます[[1]]。modified WFNSは症状を見ず、**14点をII、13点をIII**とします[[3]]。「13点で症状なし」と「14点で症状あり」では、2つの版のGradeが入れ替わります。'],
    ['局所神経症状には、何を入れますか', '定義の表の見出しは「motor deficit（運動麻痺）」です[[1]]。一方で、失語も運動麻痺と同じに数える資料があります[[9]][[10]]。脳神経麻痺の扱いは書かれていません。どう数えたかと、迷う症状の名前をそのまま書き添えます。この迷いで評価者の差が出るため、modified WFNSが作られました[[4]]。'],
    ['15点で麻痺があるとき', '表にあるのは「15点・症状なし」だけです[[1]]。この組み合わせの扱いがはっきりしないことは、論文でも指摘されています[[7]]。Gradeだけにせず、麻痺の部位と程度を書いてください。'],
    ['挿管、鎮静、失語があるとき', 'GCSの合計が正しく出ないので、Gradeも確かなものになりません。転帰の研究でも、受診前に挿管や鎮静をされて採点できない人は除かれ、失語の10人は目と動きの点から言葉の点を推定しています[[5]]。評価不能の書き方は、{{gcs_score|GCSのページ}}にあります。'],
    ['いつのGCSを使いますか', '転帰の研究は、入院時の点を使っています[[5]]。採点した時刻も書いておくと、あとの変化と比べられます。'],
    ['Hunt & Hess分類と、どちらを使いますか', '50人を、のべ103回、2人1組で採点した研究では、一致度（重みづけκ）はWFNSが0.60（95%信頼区間 0.48-0.73）、Hunt & Hessが0.48（0.36-0.59）でした[[6]]。施設で使う分類に合わせ、どちらの場合もGCSの内訳を残します。']
  ],
  read: [
    { cap: '入院時のGradeごとの、90日後にmRS 4-6だった人（ベトナムの3病院、415人）[[5]]', head: ['Grade', 'WFNS', 'modified WFNS'], rows: [['I', '18/204人（9%）', '18/204人（9%）'], ['II', '10/48人（21%）', '5/38人（13%）'], ['III', '4/14人（29%）', '9/24人（38%）'], ['IV', '58/99人（59%）', '58/99人（59%）'], ['V', '43/50人（86%）', '43/50人（86%）']], stack: false },
    'Grade IIIは人数が少なく、割合は大きく動きます。modified WFNSの割合は、論文の人数からこのページで計算しました。',
    { ul: [
      '予測の当てはまり（AUROC）は、この研究ではWFNSが0.837、modified WFNSが0.839で、差はありませんでした[[5]]。',
      '日本の38施設の研究（1,656人）では、modified WFNSのほうが、隣り合うGradeの転帰の差がはっきりしました。ただし、90日後ではIIIとIVの間に差がありません（退院時は隣り合うすべてのGradeで差がありました）[[3]][[4]]。',
      '日本の登録データ（6,607人）では、退院時mRS 3以上の予測のAUCが0.781と0.783で、差はわずかでした（統計的には差あり、P=0.01）[[8]]。'
    ] }
  ],
  notes: [
    '動脈瘤の破裂によるくも膜下出血の分類です。外傷性のものに、上の転帰の数字を当てはめません。',
    '出血の量や、血管攣縮の起こりやすさは含みません。',
    'Gradeだけで、治療するかどうかや時期を決めるものではありません。',
    '発症時刻やCT所見もまとめて書くときは、{{sah_initial|くも膜下出血の初療記録}}が使えます。'
  ],
  next: [['fisher_score', 'CTの血腫量と血管攣縮'], ['hunt_kosnik_grade', '頭痛・意識・麻痺で分ける']],
  related: ['hunt_hess_grade', 'gcs_score', 'mrs_score'],
  refs: [
    R.jss('日本脳卒中の外科学会のガイドライン（2008年改訂）の英語版。表8がWFNS分類の定義'),
    ['Report of World Federation of Neurological Surgeons Committee on a Universal Subarachnoid Hemorrhage Grading Scale. J Neurosurg. 1988;68:985-986', 'https://pubmed.ncbi.nlm.nih.gov/3131498/', 'WFNS分類の委員会報告（原典）。このページの定義は1の表による'],
    ['Sano H, et al. World Neurosurg. 2015;83:801-807', 'https://pubmed.ncbi.nlm.nih.gov/25535068/', 'modified WFNSの定義と、日本の1,656人での検討（抄録）'],
    ['Sano H, et al. Surg Neurol Int. 2016;7(Suppl 18):S502-S503', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4982344/', 'modified WFNSを提案した理由と、参加した施設'],
    R.nguyen('Gradeごとの90日後の転帰と、AUROC。失語や挿管の扱い'),
    R.degen('評価者どうしの一致度（抄録）'),
    R.aggarwal('15点で神経症状がある例の扱いがはっきりしないこと（抄録）'),
    ['Tabata S, et al. Neurosurg Rev. 2025;48:537', 'https://pubmed.ncbi.nlm.nih.gov/40591008/', '日本の登録データ6,607人での、2つの版の比較（抄録）'],
    R.rosen('WFNSの根拠になった解析で、失語も障害の予測因子とされたこと（p.114-115）'),
    ['Onur OA, et al. Neurol Res Pract. 2019;1:15', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7650083/', '表1でWFNSの局所神経症状を片麻痺・失語としている標準手順']
  ],
  checked: '2026-12-25'
};

/* ───────── Hunt & Hess／Hunt and Kosnik ───────── */
const hkCompute = function (C) {
  var c = C.cfg(), i = C.o('grade'), up = C.s('up'), o = { rows: [], warn: [] }, j, base, note;
  if (i < 0) return o;
  j = up === 1 && c.next[i] !== null ? c.next[i] : i;
  base = 'Grade ' + c.code[i];
  o.big = 't'; o.value = 'Grade ' + c.code[j]; o.dock = 'Grade ' + c.code[j];
  if (j !== i) {
    o.band = { label: '症状は' + base + '、1段階上げた値', tone: c.band[j][1] };
    o.mean = '症状だけなら' + base + '（' + C.t('grade') + '）です。重い全身疾患か、脳血管撮影での強い血管攣縮があるため、1段階上げました。\n**転帰の研究と比べるときは、上げる前のGradeも書きます。**';
    o.rows.push(['症状だけのGrade', base]);
  } else {
    o.band = { label: c.band[i][0], tone: c.band[i][1] };
    o.mean = c.out(i);
  }
  note = up === null ? '重い全身疾患や強い血管攣縮があれば、1段階上げます。一覧のいちばん下で選べます。' : up === 0 ? '' : j !== i ? '上げたことを、記録にも書きます。' : c.why[i];
  o.rows.push(['1段階上げる規定', up === null ? '未確認' : up === 0 ? '当てはまらない' : j !== i ? '適用した' : '上げていない', note ? { note: note } : {}]);
  o.copy = {
    full: [c.name + '：' + o.value + (j !== i ? '（症状だけなら' + base + '。' : '（') + C.t('grade') + '）', '重い全身疾患・強い血管攣縮で1段階上げる規定：' + (up === null ? '未確認' : up === 0 ? '当てはまらない' : j !== i ? '適用した' : '該当するが、上げていない')],
    brief: c.name + ' ' + o.value + (j !== i ? '（症状だけなら' + c.code[i] + '、全身疾患などで1段階上げた）' : '')
  };
  return o;
};
const HK_UP = { id: 'up', label: '重い全身疾患、または脳血管撮影での強い血管攣縮', short: '全身疾患・血管攣縮', how: '高血圧や糖尿病などの重い全身疾患、高度の動脈硬化、慢性肺疾患を含みます。「あり」を選ぶと、1段階上げた値を出します。', seg: true, opt: true, opts: [[0, 'なし'], [1, 'あり']] };
const HK_TXT = {
  I: ['無症状、または軽い頭痛と、わずかな項部硬直', ''],
  Ia: ['急性の症状はなく、固定した神経症状がある', '急性の髄膜刺激症状や、脳の症状がない'],
  II: ['中等度から重度の頭痛、項部硬直', '神経の異常は、あっても脳神経麻痺だけ'],
  III: ['傾眠、錯乱、または軽い局所神経症状', ''],
  IV: ['昏迷、中等度から重度の片麻痺', '早期の除脳硬直や、自律神経の異常を伴うことがある'],
  V: ['深い昏睡、除脳硬直、瀕死の状態', '']
};
const hkOpt = (k, band) => [k, HK_TXT[k][0], HK_TXT[k][1], '', band];
/* 質問の順番は、表の内容をこのページで並べたもの。base は「深い昏睡」の質問の番号、p は選択肢の番号 */
const hkFlow = (b, p) => [
  { q: '昏睡（刺激しても目を覚まさない）、除脳硬直、瀕死の状態のどれかがありますか', h: '強い刺激で目を覚ます昏迷に、早期の除脳硬直だけを伴うときは「いいえ」にして、次の質問（IV）で選びます。', a: [['はい', { p: p.V }], ['いいえ', b + 1]] },
  { q: '昏迷か、中等度から重度の片麻痺がありますか', h: '昏迷は、強い刺激をくり返している間だけ目を覚ます状態です。早期の除脳硬直や自律神経の異常を伴うことがあります。', a: [['はい', { p: p.IV }], ['いいえ', b + 2]] },
  { q: '傾眠、錯乱、または軽い局所神経症状がありますか', h: '傾眠は、声や軽い刺激で目を覚ます状態です。神経症状が脳神経麻痺だけなら「いいえ」を選びます。', a: [['はい', { p: p.III }], ['いいえ', b + 3]] },
  { q: '中等度以上の頭痛、はっきりした項部硬直、脳神経麻痺のどれかがありますか', h: '', a: [['はい', { p: p.II }], ['いいえ', { p: p.I }]] }
];
const HK_COMPARE = n => ['3つの分類の違い', [
  { head: ['', 'Hunt & Hess', 'Hunt and Kosnik', 'WFNS'], rows: [
    ['発表された年', '1968年', '1974年', '1988年'],
    ['見るもの', '頭痛、意識、麻痺', '頭痛、意識、麻痺', 'GCSの合計と局所神経症状'],
    ['区分', 'I-V', '0、I、Ia、II-V', 'I-V'],
    ['未破裂の動脈瘤', '区分なし', 'Grade 0', '区分なし'],
    ['重い全身疾患、強い血管攣縮', '資料によって扱いが違う', '1段階上げる', '数えない'],
    ['評価者の一致度（κ）[[' + n + ']]', '0.48', '確かめられた数字なし', '0.60']
  ] },
  'どれを使うかは、施設でそろえます。どの分類を選んでも、GCSの内訳と麻痺の程度を書いておくと、あとから別の分類に直せます。'
]];
const HK_TIP = {
  head: (a, b) => ['IとIIの境目は、どこですか', 'Iは無症状か軽い頭痛、IIは中等度から重度の頭痛です[[' + a + ']]。頭痛の強さに決まった基準はなく、評価者の間でいちばんばらついた所見でした[[' + b + ']]。どのくらいの痛みかを、患者さんの言葉で書き添えます。'],
  cons: (a, b) => ['傾眠、昏迷、昏睡は、どう見分けますか', '声や軽い刺激で目を覚ますなら傾眠、強い刺激をくり返している間だけ目を覚ますなら昏迷、刺激しても目を覚まさなければ昏睡です[[' + a + ']]。意識を言葉で分けると、GCSより評価者の差が大きくなります[[' + b + ']]。GCSの内訳も書いてください。']
};

const huntHess = {
  slug: 'hunt_hess_grade', aboutTitle: 'この分類でわかること', tipsTitle: '判定で迷いやすいところ', name: 'Hunt & Hess分類', sub: 'くも膜下出血の重症度', g: 0, type: 'pick', solo: true, pre: 'Grade ',
  kw: 'Hunt and Hess ハントアンドヘス ハント・ヘス くも膜下出血 SAH 重症度 グレード',
  desc: 'くも膜下出血の重症度（Hunt & Hess分類）を、一覧か、最大4つの質問で選べます。全身疾患などで1段階上げる規定の扱い、Gradeごとの院内死亡、WFNS分類との使い分けもまとめました。',
  lead: 'いちばん重い所見から順に見ます。迷うときは「質問で選ぶ」が使えます。',
  meta: 'Grade I-V',
  copyName: 'Hunt & Hess分類', valueLabel: 'Hunt & Hess分類',
  cite: 'Hunt & Hess分類（J Neurosurg 1968;28:14-20、Neurol Med Chir 2012;52:355-429の表6）',
  items: [
    { id: 'grade', label: 'Hunt & Hess分類', short: 'Grade', nc: true, opts: [hkOpt('I', ['無症状・軽い頭痛', 0]), hkOpt('II', ['頭痛・脳神経麻痺まで', 1]), hkOpt('III', ['傾眠・錯乱・軽い局所症状', 2]), hkOpt('IV', ['昏迷・中等度以上の片麻痺', 3]), hkOpt('V', ['深い昏睡', 4])] },
    HK_UP
  ],
  flow: hkFlow(0, { I: 0, II: 1, III: 2, IV: 3, V: 4 }),
  fn: {
    cfg: function () {
      return {
        name: 'Hunt & Hess分類', code: ['I', 'II', 'III', 'IV', 'V'], next: [1, 2, 3, 4, null],
        band: [['無症状・軽い頭痛', 0], ['頭痛・脳神経麻痺まで', 1], ['傾眠・錯乱・軽い局所症状', 2], ['昏迷・中等度以上の片麻痺', 3], ['深い昏睡', 4]],
        why: ['', '', '', '', 'Vより上のGradeはありません。'],
        out: function (i) {
          var d = ['342人のうち12人（4%）', '186人のうち6人（3%）', '319人のうち30人（9%）', '173人のうち41人（24%）', '180人のうち127人（71%）'][i];
          return '米国の1施設の研究（動脈瘤が見つからない人も含む1,200人）では、入院時にこのGradeだった' + d + 'が、入院中に亡くなりました。\n次に、GCSの合計も記録します。WFNS分類は、そこから決まります。';
        }
      };
    }
  },
  compute: hkCompute,
  ex: [
    [{ grade: 'I' }, { v: 'Grade I', band: '無症状・軽い頭痛', mean: '342人のうち12人（4%）', rows: { '1段階上げる規定': '未確認' }, full: ['Hunt & Hess分類：Grade I', '未確認'] }, '最も軽い段階'],
    [{ grade: 'II', up: 0 }, { v: 'Grade II', rows: { '1段階上げる規定': '当てはまらない' }, brief: 'Hunt & Hess分類 Grade II' }],
    [{ grade: 'II', up: 1 }, { v: 'Grade III', band: '症状はGrade II、1段階上げた値', mean: '症状だけならGrade II', rows: { '症状だけのGrade': 'Grade II', '1段階上げる規定': '適用した' }, brief: ['Grade III', '症状だけならII'] }, '表7の脚注の規定'],
    [{ grade: 'III' }, { v: 'Grade III', mean: '319人のうち30人（9%）' }],
    [{ grade: 'IV' }, { v: 'Grade IV', mean: '173人のうち41人（24%）' }],
    [{ grade: 'V', up: 1 }, { v: 'Grade V', band: '深い昏睡', mean: '180人のうち127人（71%）', rows: { '1段階上げる規定': '上げていない' } }, '最も重い段階。これ以上は上がらない']
  ],
  about: [
    'くも膜下出血の重症度を、頭痛、意識、麻痺から5段階に分けます。動脈瘤の手術の時期と危険を考えるために、1968年に示された分類です[[2]]。',
    { cap: 'Hunt & Hess分類[[1]]', head: ['Grade', '内容'], rows: ['I', 'II', 'III', 'IV', 'V'].map(k => [k, HK_TXT[k][0] + (HK_TXT[k][1] ? '。' + HK_TXT[k][1] : '')]) }
  ],
  tips: [
    HK_TIP.head(1, 6),
    ['動眼神経麻痺だけのとき', 'IIです。IIの定義は「脳神経麻痺のほかに、神経の異常がない」です[[1]]。'],
    HK_TIP.cons(7, 6),
    ['意識は清明なのに、重い片麻痺があるとき', '1つのGradeに収まらない組み合わせです。論文でも、この分類の弱点として挙げられています[[4]]。このページの質問では、麻痺を重く見てIVになります。意識と麻痺の程度を、そのまま書き添えてください。'],
    ['全身疾患があると、1段階上げますか', '1968年の原著の表に付いた規定とする総説があります[[8]][[10]]。日本のガイドライン英語版では、1974年のHunt and Kosnik分類の表だけに書かれています[[1]]。全身疾患を含めないほうが、3か月後の転帰とよく相関したという報告（1,016人）もあります[[5]]。**上げたかどうかを、必ず書いてください。**']
  ],
  read: [
    { cap: '入院時のGradeごとの転帰', head: ['Grade', '院内死亡[[3]]', '90日後にmRS 4-6[[4]]'], rows: [['I', '12/342人（4%）', '5/45人（11%）'], ['II', '6/186人（3%）', '14/168人（8%）'], ['III', '30/319人（9%）', '18/62人（29%）'], ['IV', '41/173人（24%）', '22/48人（46%）'], ['V', '127/180人（71%）', '74/92人（80%）']], stack: false },
    '院内死亡は米国の1施設（1996-2009年、動脈瘤が見つからない人も含む非外傷性くも膜下出血1,200人）、90日後の転帰はベトナムの3病院（2019-2021年、415人）の結果です。どちらの研究でも、IとIIの差はほとんどなく、IVから大きく上がります。'
  ],
  extra: [HK_COMPARE(9)],
  notes: [
    '動脈瘤の破裂によるくも膜下出血の分類です。外傷性のものに、上の転帰の数字を当てはめません。',
    '出血の量や、血管攣縮の起こりやすさは含みません。Fisher分類を別に記録します。',
    'Gradeだけで、治療するかどうかや時期を決めるものではありません。',
    '日本語の内容は、日本のガイドラインの英語版の表を、このページで訳したものです。質問の順番も、このページで並べました。'
  ],
  next: [['wfns_grade', 'GCSの合計で分ける'], ['fisher_score', 'CTの血腫量と血管攣縮']],
  related: ['hunt_kosnik_grade', 'gcs_score', 'mrs_score'],
  refs: [
    R.jss('日本脳卒中の外科学会のガイドライン（2008年改訂）の英語版。表6が定義、表7の脚注が1段階上げる規定'),
    ['Hunt WE, Hess RM. J Neurosurg. 1968;28:14-20', 'https://pubmed.ncbi.nlm.nih.gov/5635959/', 'Hunt & Hess分類の原典。このページの定義は1の表による'],
    ['Lantigua H, et al. Crit Care. 2015;19:309', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4556224/', '米国の1施設、1,200人の、Gradeごとの院内死亡'],
    R.nguyen('ベトナムの3病院、415人の、Gradeごとの90日後の転帰。1つのGradeに収まらない例'),
    R.aggarwal('全身疾患を含める採点と、含めない採点の比較（抄録）'),
    R.lindsay('所見ごとの、評価者の間のばらつき（抄録）'),
    R.jung('傾眠・昏迷・昏睡の見分け方'),
    R.rosen('1968年のHunt & Hess分類の表の脚注として1段階上げる規定を記載（表1、p.112）'),
    R.degen('Hunt & HessとWFNSの、評価者どうしの一致度（抄録）'),
    ['Park H, et al. Neurointervention. 2009;4:67-73', 'https://neurointervention.org/upload/pdf/ni-4-67.pdf', '1968年のHunt & Hess分類の規定として1段階上げる扱いを記載（p.71）']
  ],
  checked: '2026-12-25'
};

const huntKosnik = {
  slug: 'hunt_kosnik_grade', aboutTitle: 'この分類でわかること', tipsTitle: '判定で迷いやすいところ', name: 'Hunt and Kosnik分類', sub: 'くも膜下出血の重症度', g: 0, type: 'pick', solo: true, pre: 'Grade ',
  kw: 'Hunt Kosnik ハントアンドコスニック ハント・コスニック くも膜下出血 SAH 重症度 グレード 未破裂 Ia',
  desc: 'くも膜下出血の重症度（Hunt and Kosnik分類）を、一覧か、最大6つの質問で選べます。未破裂の0、固定した症状のIa、全身疾患や血管攣縮で1段階上げる規定まで、1974年の表に沿って判定します。',
  lead: 'Hunt & Hess分類に、**未破裂の0**と、**固定した神経症状だけのIa**を加えた分類です。',
  meta: 'Grade 0・I・Ia・II-V',
  copyName: 'Hunt and Kosnik分類', valueLabel: 'Hunt and Kosnik分類',
  cite: 'Hunt and Kosnik分類（Clin Neurosurg 1974;21:79-89、Neurol Med Chir 2012;52:355-429の表7）',
  items: [
    { id: 'grade', label: 'Hunt and Kosnik分類', short: 'Grade', nc: true, opts: [['0', '破裂していない動脈瘤', '', '', ['未破裂', 0]], hkOpt('I', ['無症状・軽い頭痛', 0]), hkOpt('Ia', ['固定した神経症状だけ', 1]), hkOpt('II', ['頭痛・脳神経麻痺まで', 1]), hkOpt('III', ['傾眠・錯乱・軽い局所症状', 2]), hkOpt('IV', ['昏迷・中等度以上の片麻痺', 3]), hkOpt('V', ['深い昏睡', 4])] },
    HK_UP
  ],
  flow: [
    { q: '動脈瘤は破裂していますか', h: '破裂していない動脈瘤は、Grade 0です。', a: [['はい', 1], ['いいえ', { p: 0 }]] },
    { q: '急性の症状はなく、固定した神経症状だけがありますか', h: '急性の頭痛、項部硬直、意識障害があれば「いいえ」です。', a: [['はい', { p: 2 }], ['いいえ', 2]] }
  ].concat(hkFlow(2, { I: 1, II: 3, III: 4, IV: 5, V: 6 })),
  fn: {
    cfg: function () {
      return {
        name: 'Hunt and Kosnik分類', code: ['0', 'I', 'Ia', 'II', 'III', 'IV', 'V'], next: [null, 3, null, 4, 5, 6, null],
        band: [['未破裂', 0], ['無症状・軽い頭痛', 0], ['固定した神経症状だけ', 1], ['頭痛・脳神経麻痺まで', 1], ['傾眠・錯乱・軽い局所症状', 2], ['昏迷・中等度以上の片麻痺', 3], ['深い昏睡', 4]],
        why: ['0をどう上げるかは、表に書かれていません。', '', 'Iaをどう上げるかは、表に書かれていません。', '', '', '', 'Vより上のGradeはありません。'],
        out: function (i) {
          if (i === 0) return '破裂していない動脈瘤です。\n次に、破裂しやすさをUCASスコアで見積もれます。';
          return (i === 2 ? '1974年の改訂で加わった段階です。固定した神経症状の内容も書き添えます。' : 'Hunt & Hess分類の同じGradeと、ほぼ同じ段階です。Gradeごとの院内死亡は、そちらのページにあります。') + '\n次に、GCSの合計も記録します。WFNS分類は、そこから決まります。';
        }
      };
    }
  },
  compute: hkCompute,
  ex: [
    [{ grade: '0' }, { v: 'Grade 0', band: '未破裂', mean: 'UCASスコア', full: 'Hunt and Kosnik分類：Grade 0（破裂していない動脈瘤）' }, '未破裂'],
    [{ grade: '0', up: 1 }, { v: 'Grade 0', rows: { '1段階上げる規定': '上げていない' }, full: '該当するが、上げていない' }, '0の上げ方は表にない'],
    [{ grade: 'I', up: 1 }, { v: 'Grade II', band: '症状はGrade I、1段階上げた値', rows: { '症状だけのGrade': 'Grade I' } }, 'Iの次はII（Iaではない）'],
    [{ grade: 'Ia' }, { v: 'Grade Ia', band: '固定した神経症状だけ', mean: '1974年の改訂' }],
    [{ grade: 'III', up: 1 }, { v: 'Grade IV', brief: '症状だけならIII' }, '表7の脚注の規定'],
    [{ grade: 'V', up: 0 }, { v: 'Grade V', band: '深い昏睡', rows: { '1段階上げる規定': '当てはまらない' } }, '最も重い段階']
  ],
  about: [
    'Hunt & Hess分類（1968年）に、未破裂の0と、固定した神経症状だけのIaを加えた、1974年の改訂版です[[1]][[2]]。重い全身疾患や強い血管攣縮があれば、1段階上げる規定も付いています。',
    { cap: 'Hunt and Kosnik分類[[1]]', head: ['Grade', '内容'], rows: [['0', '破裂していない動脈瘤']].concat(['I', 'Ia', 'II', 'III', 'IV', 'V'].map(k => [k, HK_TXT[k][0] + (HK_TXT[k][1] ? '。' + HK_TXT[k][1] : '')])) }
  ],
  tips: [
    ['1段階上げるのは、どんなときですか', '高血圧や糖尿病などの重い全身疾患、高度の動脈硬化、慢性肺疾患、脳血管撮影での強い血管攣縮があるときです[[1]]。どこからを「重い」とするかは、表に書かれていません。上げた理由を書いておきます。'],
    ['0、Ia、Vは、どう上げますか', 'Vより上はないので、そのままです。0とIaの上げ方は表に書かれていないため、このページでは上げません。Iを1段階上げるときは、IaではなくIIとして数えます。'],
    HK_TIP.head(1, 4),
    ['動眼神経麻痺だけのとき', 'IIです。IIの定義は「脳神経麻痺のほかに、神経の異常がない」です[[1]]。破裂していない動脈瘤による動眼神経麻痺なら、0です。'],
    HK_TIP.cons(5, 4),
    ['IIIにも「昏迷」と書いた表があります', '日本のガイドラインの英語版では、IIIとIVの両方にstupor（昏迷）の語があります[[1]]。このページは、同じガイドラインのHunt & Hess分類の表に合わせ、IIIを傾眠・錯乱、IVを昏迷としました。']
  ],
  read: [
    'この分類だけでGradeごとの転帰を調べた研究は、確かめられませんでした。I-VはHunt & Hess分類とほぼ同じ内容なので、院内死亡などの数字は{{hunt_hess_grade|Hunt & Hess分類のページ}}を見てください。1段階上げたときは、上げる前のGradeで比べます。',
    '全身疾患を含めない採点のほうが、3か月後の転帰とよく相関したという報告もあります（1,016人）。著者は、全身疾患は大切な予後因子だが、重症度とは分けて考えるべきだとしています[[3]]。'
  ],
  extra: [HK_COMPARE(6)],
  notes: [
    '動脈瘤のための分類です。外傷性くも膜下出血には使いません。',
    '出血の量は含みません。Fisher分類を別に記録します。',
    'Gradeだけで、治療するかどうかや時期を決めるものではありません。',
    '日本語の内容は、日本のガイドラインの英語版の表を、このページで訳したものです。質問の順番も、このページで並べました。'
  ],
  next: [['wfns_grade', 'GCSの合計で分ける'], ['fisher_score', 'CTの血腫量と血管攣縮'], ['ucas_risk', '未破裂なら、3年破裂率']],
  related: ['hunt_hess_grade', 'gcs_score', 'mrs_score'],
  refs: [
    R.jss('日本脳卒中の外科学会のガイドライン（2008年改訂）の英語版。表7が定義と、1段階上げる規定'),
    ['Hunt WE, Kosnik EJ. Clin Neurosurg. 1974;21:79-89', 'https://pubmed.ncbi.nlm.nih.gov/4608645/', 'Hunt and Kosnik分類の原典。このページの定義は1の表による'],
    R.aggarwal('全身疾患を含める採点と、含めない採点の比較（抄録）'),
    R.lindsay('所見ごとの、評価者の間のばらつき（抄録）'),
    R.jung('傾眠・昏迷・昏睡の見分け方'),
    R.degen('Hunt & HessとWFNSの、評価者どうしの一致度（抄録）')
  ],
  checked: '2026-12-25'
};

/* ───────── mTICI ───────── */
const mtici = {
  slug: 'mtici_grade', aboutTitle: 'この分類でわかること', tipsTitle: '判定で迷いやすいところ', name: 'mTICI', sub: '血栓回収後の再開通', g: 0, type: 'calc',
  kw: 'mTICI modified TICI eTICI TICI 2b 2c 3 血栓回収 機械的血栓回収療法 再開通 再灌流 thrombectomy',
  desc: '血栓回収後の再灌流の程度を、流れた割合から選ぶだけで、mTICI、eTICI、原法のTICIに直して並べます。版によって2aと2bの境目が違うことによる取り違えを防ぎ、カルテ用の文も出します。',
  lead: '最後の撮影で、目標の領域のどれだけに流れたかを選びます。**mTICI、eTICI、原法のTICIが並んで出ます。**',
  meta: '7段階の割合から選択・mTICI 0-3',
  dock: 'mTICI', valueLabel: 'mTICI',
  cite: 'mTICI（Zaidat OO, et al. Stroke 2013;44:2650-2663）、eTICI（Liebeskind DS, et al. J Neurointerv Surg 2019;11:433-438）',
  items: [
    { id: 'per', label: '目標の領域のうち、末梢まで流れた割合', short: '再灌流の割合', seg: true, v: true, how: '側副血行で写っていた領域も分母（100%）に入れます。流れたと数えるのは、詰まっていた場所を通って順行性に流れた分だけです。', opts: [
      ['none', '0%　閉塞部より先へ流れない'],
      ['trace', 'わずか　閉塞部は越えるが、末梢の枝はほとんど写らない'],
      ['lt50', '50%未満　半分に届かない'],
      ['p50', '50-66%　半分以上、3分の2まで'],
      ['p67', '67-89%　3分の2を超える'],
      ['p90', '90-99%　末梢の数本だけ遅いか、小さな塞栓がある'],
      ['full', '100%　末梢まですべて写り、見える閉塞がない']
    ] }
  ],
  compute: function (C) {
    var o = { rows: [], warn: [] }, i = C.o('per'), p = ['0%', 'わずか', '50%未満', '50-66%', '67-89%', '90-99%', '100%'][C.o('per')],
      M = ['0', '1', '2a', '2b', '2b', '2b', '3'], E = ['0', '1', '2a', '2b50', '2b67', '2c', '3'], O = ['0', '1', '2a', '2a', '2b', '2b', '3'], T = [3, 3, 2, 1, 1, 0, 0], ok, how, out;
    if (i < 0) return o;
    ok = i >= 3; o.big = 't'; o.value = 'mTICI ' + M[i]; o.dock = 'mTICI ' + M[i];
    o.band = { label: ok ? '2b以上（技術的に成功とされる範囲）' : '2b未満', tone: T[i] };
    out = { '2a': '19%', '2b': '46%', '3': '80%' }[M[i]];
    o.mean = (out ? 'IMS III試験の解析では、mTICI ' + M[i] + 'だった人の' + out + 'が、90日後にmRS 2以下（身の回りのことは自分でできる）でした。' : '再灌流は、ほとんど得られていません。') +
      '\n次に、目標の領域の外に新しい塞栓がないかを見て、あれば別に書きます。';
    o.rows.push(['eTICI', E[i], { lg: true, note: ['再灌流なし', '末梢までは流れない', '50%未満', '50-66%の区分', '67-89%の区分', '90-99%の区分。mTICIの2bに含まれます', '100%'][i] }]);
    o.rows.push(['原法のTICI', O[i], { lg: true, note: i === 3 ? '原法の2aは「3分の2未満」です' : i === 4 || i === 5 ? '3分の2を超えるものを2bと数えたとき' : '' }]);
    if (i === 3) o.warn.push('**版によって、2aか2bかが変わる範囲です。**使った版の名前と、再灌流の割合を必ず書いてください。');
    how = i === 0 ? '閉塞部より先へ流れない' : i === 1 ? '閉塞部は越えるが、末梢はほとんど写らない' : '目標の領域の' + p + 'に再灌流';
    o.copy = { full: ['再灌流の評価：mTICI ' + M[i] + '（' + how + '）', 'ほかの版：eTICI ' + E[i] + '、原法のTICI ' + O[i]], brief: 'mTICI ' + M[i] + '（eTICI ' + E[i] + '、' + (i < 2 ? how : '再灌流' + p) + '）' };
    return o;
  },
  ex: [
    [{ per: 'none' }, { v: 'mTICI 0', band: '2b未満', rows: { 'eTICI': '0', '原法のTICI': '0' } }, '最も低い段階'],
    [{ per: 'trace' }, { v: 'mTICI 1', rows: { 'eTICI': '1' } }],
    [{ per: 'lt50' }, { v: 'mTICI 2a', band: '2b未満', mean: '19%', warn: '', rows: { 'eTICI': '2a', '原法のTICI': '2a' } }],
    [{ per: 'p50' }, { v: 'mTICI 2b', band: '2b以上（技術的に成功とされる範囲）', warn: '版によって、2aか2bかが変わる', rows: { 'eTICI': '2b50', '原法のTICI': '2a' }, brief: 'mTICI 2b（eTICI 2b50、再灌流50-66%）' }, '版で食い違う範囲'],
    [{ per: 'p67' }, { v: 'mTICI 2b', mean: '46%', warn: '', rows: { 'eTICI': '2b67', '原法のTICI': '2b' } }],
    [{ per: 'p90' }, { v: 'mTICI 2b', rows: { 'eTICI': '2c', '原法のTICI': '2b' }, full: 'eTICI 2c' }, '2cのある版とない版'],
    [{ per: 'full' }, { v: 'mTICI 3', mean: '80%', rows: { 'eTICI': '3', '原法のTICI': '3' } }, '最も高い段階']
  ],
  about: [
    '血栓回収のあと、脳の血流がどこまで戻ったかを、血管造影で段階に分けます。詰まっていた場所を通って、末梢まで順行性に流れた範囲を見ます[[1]]。',
    { cap: '再灌流の割合と、3つの版の対応', head: ['割合', 'mTICI[[1]]', 'eTICI[[7]]', '原法のTICI'], rows: [['流れない', '0', '0', '0'], ['わずか', '1', '1', '1'], ['50%未満', '2a', '2a', '2a'], ['50-66%', '**2b**', '2b50', '**2a**'], ['67-89%', '2b', '2b67', '2b'], ['90-99%', '2b', '2c', '2b'], ['100%', '3', '3', '3']], stack: false },
    '原法の2bの定義は「全体が写るが、正常より遅い」です。3分の2を超えて全体には届かないものは、原法に書かれていません[[3]]。上の表は、あとの論文での数え方に合わせました[[1]][[4]]。'
  ],
  tips: [
    ['2aと2bの境目は、どこですか', '**版によって違います。**mTICIは半分、原法のTICIは3分の2が境目です[[1]][[3]]。5人が読んだのべ365回の判定のうち、69回（19%）がこの間の50-66%でした。同じ画像でも、2b以上の割合は原法で33%、mTICIで52%になりました[[4]]。'],
    ['割合の分母は、何ですか', '詰まっていた血管より先の領域全体です[[1]]。\n**内頚動脈の頭蓋内の閉塞**：同じ側の前大脳動脈と中大脳動脈の領域。前大脳動脈が反対側から写るときは、中大脳動脈の領域だけ。\n**脳底動脈の閉塞**：閉塞より先の脳底動脈の枝と、両側の後大脳動脈の領域。'],
    ['「mTICI 2c」と書いてある報告は', '2013年の合意文書のmTICIに、2cはありません[[1]]。2cは2005年にNoserらが使い、2014年の論文が、末梢の数本だけ流れが遅いか小さな塞栓が残るだけの段階と定義し直しました[[3]]。eTICIの2c（90-99%）に当たるものとして、割合も一緒に書くと伝わります。'],
    ['治療中に、別の領域へ血栓が飛んだとき', 'mTICIの段階は変えず、新しい領域の塞栓として別に書きます[[1]]。IMS III試験では、M1か内頚動脈の閉塞だった200人のうち、28人（14%）にありました。'],
    ['撮影で気をつけることは', '最初と最後の撮影は、造影剤が抜けるまで、静脈相の終わりまで撮ります。2方向とも、目標の領域がすべて入るようにします[[1]]。'],
    ['自分で付けた段階は、合っていますか', '術者の判定は、高くなりがちです。脳血管内治療医4人が67人の画像を読み直した研究では、術者と食い違った例の79.6%で、術者のほうが高く付けていました[[6]]。迷う例は、別の人にも見てもらいます。'],
    ['血管が開いたことと、再灌流は同じですか', '別のものです。詰まっていた場所そのものが開いたかどうかは、AOL（0-3）で表します。合意文書は、mTICIとAOLの両方を書くよう勧めています[[1]]。']
  ],
  read: [
    { cap: 'mTICIごとの、90日後にmRS 2以下だった割合（IMS III試験）[[1]]', head: ['mTICI', 'mRS 2以下'], rows: [['3', '80%'], ['2b', '46%'], ['2a', '19%']], stack: false },
    'それぞれの人数は、論文に書かれていません。mTICI 3でも、5人に1人は90日後にmRS 3以上だったことになります。',
    { h: '同じ2bでも、割合で転帰が違います' },
    '血栓回収の試験をまとめた解析（HERMES、729人）では、2b50（50-66%）より2b67（67-89%）のほうが、90日後のmRSがよい結果でした[[5]]。2bと書くときも、割合を添えておくと、あとの比較に役立ちます。'
  ],
  notes: [
    'mTICIは、治療した血管の再灌流だけを表します。梗塞の広がりや、出血の有無は含みません。',
    '論文と比べるときは、どの版かを確かめます。TICIを使った74論文のうち、原法どおりの定義は11%だけでした[[8]]。',
    '評価者の間の一致は、高くありません。段階ごとの一致度κは0.374、2b以上かどうかの2つに分けても0.582でした[[6]]。'
  ],
  next: [['nihss_score', '治療後の神経症状'], ['mrs_score', '90日後などの転帰'], ['aspects_calculator', '治療前の早期虚血変化']],
  related: ['rtpa_checklist'],
  refs: [
    ['Zaidat OO, et al. Stroke. 2013;44:2650-2663', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4160883/', 'mTICIを定めた合意文書。分母、撮影、新しい領域の塞栓、IMS III試験の転帰'],
    ['Higashida RT, et al. Stroke. 2003;34:e109-e137', 'https://pubmed.ncbi.nlm.nih.gov/12869717/', '原法のTICIの原典。このページの定義は3の引用による'],
    ['Goyal M, et al. J Neurointerv Surg. 2014;6:83-86', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4156591/', '原法の2a・2bの定義と、2cの提案'],
    ['Suh SH, et al. Stroke. 2013;44:1166-1168', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4156596/', '原法とmTICIで、2b以上の割合が変わること'],
    ['Liebeskind DS, et al. J Neurointerv Surg. 2019;11:433-438', 'https://pubmed.ncbi.nlm.nih.gov/30194109/', 'eTICIの区分と、729人の転帰（抄録）'],
    ['Heiferman DM, et al. AJNR Am J Neuroradiol. 2020;41:1441-1446', 'https://pubmed.ncbi.nlm.nih.gov/32719092/', '評価者の一致度と、術者の判定が高めになること（抄録）'],
    ['Kurmann CC, et al. Clin Neuroradiol. 2022;32:817-827', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9424153/', 'eTICIの0-3の定義'],
    ['Fugate JE, et al. AJNR Am J Neuroradiol. 2013;34:1792-1797', 'https://pubmed.ncbi.nlm.nih.gov/23578670/', '論文ごとに、TICIの定義がばらばらなこと（抄録）']
  ],
  checked: '2026-12-25'
};

/* ───────── Fisher分類 ───────── */
const fisher = {
  slug: 'fisher_score', aboutTitle: 'この分類でわかること', tipsTitle: '判定で迷いやすいところ', name: 'Fisher分類', sub: 'くも膜下出血の血腫量と血管攣縮', g: 0, type: 'calc',
  kw: 'Fisher フィッシャー modified Fisher 改訂Fisher 改変Fisher Claassen くも膜下出血 SAH 血管攣縮 スパズム 遅発性脳虚血 DCI CT 脳室内出血',
  desc: 'くも膜下出血のCT所見を一度入れると、Fisher分類の原法（Group 1-4）と改訂版（Grade 0-4）を並べて出します。原法で決められない組み合わせもはっきり示し、血管攣縮の頻度とカルテ用の文を付けます。',
  lead: 'CTの所見を一度入れると、**原法と改訂Fisherが並んで出ます。**同じ番号でも、中身は違います。',
  meta: 'CT所見3つ・原法Group 1-4、改訂版Grade 0-4',
  dock: 'Fisher', copyName: 'Fisher分類', valueLabel: 'Fisher分類（原法）',
  empty: 'CTの所見を3つ選ぶと、番号が出ます。',
  cite: '原法（Fisher CM, et al. Neurosurgery 1980;6:1-9）、改訂Fisher（Frontera JA, et al. Neurosurgery 2006;59:21-27）、Claassenの尺度（Stroke 2001;32:2012-2020）',
  items: [
    { id: 'sah', label: 'くも膜下腔の血腫', short: 'くも膜下腔', seg: true, v: true, how: '大脳縦裂、島槽、迂回槽で、縦に写る層の厚さを見ます。', opts: [
      ['n', '写っていない'],
      ['t', '薄い　縦の層はどれも1 mm未満で、塊がない'],
      ['k', '厚い　1 mm以上の層か、塊がある']
    ] },
    { id: 'full', label: '1つ以上の脳槽か脳裂を、完全に埋めている', short: '脳槽の充満', seg: true, opt: true, how: 'Claassenの尺度だけで使います。', opts: [[0, 'いいえ'], [1, 'はい']], show: function (C) { return C.s('sah') === 'k'; } },
    { id: 'ivh', label: '脳室内出血', seg: true, v: true, opts: [
      ['n', 'なし'],
      ['u', 'ある　両側の側脳室にはそろっていない'],
      ['b', 'ある　両側の側脳室にある']
    ] },
    { id: 'ich', label: '脳実質内の血腫', seg: true, how: '原法だけで使います。', opts: [[0, 'なし'], [1, 'あり']] }
  ],
  compute: function (C) {
    var o = { rows: [], warn: [] }, s = C.s('sah'), v = C.s('ivh'), h = C.s('ich'), f = C.s('full'), g, m, c, note, ct,
      OR = { '0': '', '1': '', '2': '1.6', '3': '1.6', '4': '2.2' },
      B = { '1': ['CTで出血が写っていない', 0], '2': ['薄い出血だけ', 1], '3': ['厚い層か塊がある', 3], '4': ['脳室内か脳内に出血がある', 2], '3か4': ['原法では決められない', 3] };
    if (s === null || v === null) return o;
    /* 改訂Fisher：どの脳室の出血でも「あり」として2・4にする（両側の側脳室に限るのはClaassenの尺度） */
    m = s === 'n' ? (v === 'n' ? '0' : '') : v === 'n' ? (s === 't' ? '1' : '3') : (s === 't' ? '2' : '4');
    note = !m ? 'くも膜下腔に血腫がなく、脳室内出血だけがある形は、表に載っていません。'
      : (OR[m] ? '症状の出る血管攣縮のオッズ比は、Grade 0-1と比べて' + OR[m] + 'でした。' : 'Grade 0と1は、オッズ比を比べるときの基準です。')
        + (v === 'u' ? '脳室内出血は、どの脳室にあっても「あり」とします（両側の側脳室に限る表ではGrade ' + (s === 't' ? '1' : '3') + '）。' : '');
    o.rows.push(['改訂Fisher', m ? 'Grade ' + m : '区分がない', { lg: true, note: note + (h === 1 ? '脳実質内の血腫は数えません。' : '') }]);
    c = s === 'n' ? (v === 'n' ? '0' : '') : s === 'k' && f === null ? null : (s === 'k' && f === 1 ? (v === 'b' ? '4' : '3') : (v === 'b' ? '2' : '1'));
    o.rows.push(['Claassenの尺度', c === null ? '未確認' : c === '' ? '区分がない' : 'Grade ' + c, c === null ? { note: '血腫が脳槽か脳裂を完全に埋めているかを選ぶと、出ます。' } : {}]);
    if (h === null) return o;
    g = s === 'k' ? (v !== 'n' || h === 1 ? '3か4' : '3') : v !== 'n' || h === 1 ? '4' : s === 't' ? '2' : '1';
    o.big = 't'; o.value = 'Group ' + g; o.dock = 'Group ' + g;
    o.band = { label: B[g][0], tone: B[g][1] };
    o.mean = (g === '1' || g === '2' ? '47人の原著では、血腫が写らないか、薄く広がるだけだった18人のうち、重い血管攣縮が起きたのは1人でした。\n**番号が小さくても、血管攣縮は否定できません。**'
      : g === '3' ? '47人の原著では、厚い層か塊があった24人のうち23人に、重い血管攣縮が起きました。'
      : g === '4' ? '**4は、3より重いという意味ではありません。**1,355人の解析で、症状の出る血管攣縮のオッズ比（Group 1と比べた値）は、Group 3が2.2、Group 4が1.7でした。'
      : '原法のGroup 4は、くも膜下出血が「びまん性か、なし」のときの番号です。厚い血腫に、脳室内や脳内の出血が重なったときの決まりはありません。\n**番号だけにせず、CTの所見をそのまま書きます。**') +
      '\n次に、症状の重さをWFNS分類などで別に記録します。';
    if (g === '1') o.warn.push('**CTで写らなくても、くも膜下出血は否定できません。**強く疑うときは、腰椎穿刺が勧められています（日本の2008年改訂ガイドライン）。');
    ct = 'くも膜下腔の血腫は' + (s === 'n' ? '写っていない' : s === 't' ? '薄い（縦の層は1 mm未満、塊なし）' : '厚い（1 mm以上の層か塊' + (f === 1 ? '、脳槽か脳裂を完全に埋める' : '') + '）') +
      '、脳室内出血' + (v === 'n' ? 'なし' : v === 'b' ? 'あり（両側の側脳室）' : 'あり（両側の側脳室にはそろわない）') + '、脳実質内の血腫' + (h === 1 ? 'あり' : 'なし');
    o.copy = {
      full: ['Fisher分類（原法）：Group ' + g + (g === '3か4' ? '（原法では決められない）' : ''), '改訂Fisher：' + (m ? 'Grade ' + m : '当てはまる区分がない')].concat(c ? ['Claassenの尺度：Grade ' + c] : [], ['CT所見：' + ct]),
      brief: 'Fisher Group ' + g + '、改訂Fisher ' + (m ? 'Grade ' + m : '区分なし') + '（' + ct + '）', miss: false
    };
    return o;
  },
  ex: [
    [{ sah: 'n', ivh: 'n', ich: 0 }, { v: 'Group 1', band: 'CTで出血が写っていない', warn: '腰椎穿刺が勧められています', mean: '18人のうち', rows: { '改訂Fisher': 'Grade 0', 'Claassenの尺度': 'Grade 0' } }, '最も低い番号'],
    [{ sah: 't', ivh: 'n', ich: 0 }, { v: 'Group 2', band: '薄い出血だけ', warn: '', rows: { '改訂Fisher': 'Grade 1', 'Claassenの尺度': 'Grade 1' } }, '同じ所見でも、番号がずれる'],
    [{ sah: 'k', ivh: 'n' }, { v: '–', rows: { '改訂Fisher': 'Grade 3', 'Claassenの尺度': '未確認' } }, '脳内の血腫が未入力なら、原法は決めない'],
    [{ sah: 'k', ivh: 'n', ich: 0 }, { v: 'Group 3', band: '厚い層か塊がある', mean: '24人のうち23人', rows: { '改訂Fisher': 'Grade 3' }, full: 'CT所見：くも膜下腔の血腫は厚い' }],
    [{ sah: 'k', full: 0, ivh: 'n', ich: 0 }, { v: 'Group 3', rows: { 'Claassenの尺度': 'Grade 1' } }, '1 mm以上でも、脳槽を埋めなければClaassenでは薄い'],
    [{ sah: 'k', full: 1, ivh: 'b', ich: 0 }, { v: 'Group 3か4', band: '原法では決められない', mean: '決まりはありません', rows: { '改訂Fisher': 'Grade 4', 'Claassenの尺度': 'Grade 4' }, full: 'Fisher分類（原法）：Group 3か4（原法では決められない）' }, '原法で決められない組み合わせ'],
    [{ sah: 'k', full: 1, ivh: 'n', ich: 1 }, { v: 'Group 3か4', rows: { '改訂Fisher': 'Grade 3', 'Claassenの尺度': 'Grade 3' } }, '脳内血腫は、原法だけで数える'],
    [{ sah: 't', ivh: 'b', ich: 0 }, { v: 'Group 4', mean: '3より重いという意味ではありません', rows: { '改訂Fisher': 'Grade 2', 'Claassenの尺度': 'Grade 2' } }],
    [{ sah: 't', ivh: 'u', ich: 0 }, { v: 'Group 4', rows: { '改訂Fisher': 'Grade 2', 'Claassenの尺度': 'Grade 1' }, full: '改訂Fisher：Grade 2' }, '脳室内出血が片側だけ（薄い血腫）'],
    [{ sah: 'k', full: 0, ivh: 'u', ich: 0 }, { v: 'Group 3か4', rows: { '改訂Fisher': 'Grade 4', 'Claassenの尺度': 'Grade 1' }, full: '改訂Fisher：Grade 4' }, '脳室内出血が片側だけ（厚い血腫・脳槽は埋めない）'],
    [{ sah: 'k', full: 1, ivh: 'u', ich: 0 }, { v: 'Group 3か4', rows: { '改訂Fisher': 'Grade 4', 'Claassenの尺度': 'Grade 3' }, full: '改訂Fisher：Grade 4' }, '脳室内出血が片側だけ（厚い血腫・脳槽を埋める）'],
    [{ sah: 'n', ivh: 'n', ich: 1 }, { v: 'Group 4', warn: '', rows: { '改訂Fisher': 'Grade 0' } }],
    [{ sah: 'n', ivh: 'b', ich: 0 }, { v: 'Group 4', rows: { '改訂Fisher': '区分がない', 'Claassenの尺度': '区分がない' }, brief: '改訂Fisher 区分なし' }, '表に載っていない組み合わせ']
  ],
  about: [
    'くも膜下出血のCTで、血腫の厚さと、脳室内・脳内の出血を分けます。1980年の原著は、47人でCTの血腫と血管攣縮の関係を調べました[[1]]。2006年に、脳室内出血の有無を別に数える改訂版が出ています[[3]]。',
    { cap: '同じ番号でも、中身が違います', head: ['番号', '原法のGroup[[2]]', '改訂FisherのGrade[[4]]'], rows: [
      ['0', '番号なし', '出血が写らない'],
      ['1', '血腫が写らない', '薄い血腫、脳室内出血なし'],
      ['2', '広がるだけか薄い層。縦の層はどれも1 mm未満', '薄い血腫、脳室内出血あり'],
      ['3', '塊があるか、縦の層が1 mm以上', '厚い血腫、脳室内出血なし'],
      ['4', '脳内か脳室内の血腫があり、くも膜下出血はびまん性か、なし', '厚い血腫、脳室内出血あり']
    ] }
  ],
  tips: [
    ['厚い血腫に、脳室内出血や脳内の血腫が重なっているとき', '原法のGroup 4は、くも膜下出血が「びまん性か、なし」のときの番号です[[2]]。厚い血腫と重なったときの番号は、書かれていません。今の論文には、厚さを問わず4とする表もあります[[4]]。このページは「3か4」と出すので、CTの所見も一緒に書いてください。'],
    ['Group 4は、Group 3より血管攣縮が起こりやすいのですか', 'いいえ。原法の番号は、起こりやすさの順ではありません。オッズ比は、Group 3が2.2、Group 4が1.7でした[[3]]。原法の4は、脳室内や脳内の出血がある印と考えます。'],
    ['1 mmは、どこで測りますか', '大脳縦裂、島槽、迂回槽で、縦に写る層の厚さを見ます[[2]]。ちょうど1 mmは、原法の文言では「厚い」に入ります。1 mmを超えるものだけを3とする表もあります[[4]]。\n1 mmも、塊の目安の5×3 mmも、印刷したCT画像の上で測った長さで、実際の血腫の厚さではないとされています[[1]][[10]]。'],
    ['改訂Fisherの「薄い・厚い」も、1 mmで分けますか', '改訂Fisherの基準には、薄い血腫と厚い血腫を分ける明確な長さの決まりがありません[[4]][[5]][[11]]。このページは、原法と同じ1 mmで分けています。'],
    ['脳室内出血が、片側の側脳室だけのとき', '改訂Fisherでは、どの脳室の出血でも「あり」と数えるのが基準です（片側だけでもGrade 2・4）[[4]][[11]]。両側の側脳室にあることだけを条件にするのはClaassenの尺度です[[6]]。改訂Fisherでも両側の側脳室と書く表があるため[[5]]、片側だけのときは注記を添えます。'],
    ['いつのCTで付けますか', 'Claassenらの研究は、72時間以内のCTを使っています[[7]]。撮影した日時も書いておくと、あとで比べられます。'],
    ['採点する人によって、変わりますか', '一致度κは、原法で0.45-0.9、改訂Fisherで0.42-0.59と、報告によって差があります[[4]]。原著も、分け方の一部は主観的だと断っています[[1]]。']
  ],
  read: [
    { cap: '症状の出る血管攣縮のオッズ比（1,355人のうち451人、33%に発生）[[3]]', head: ['番号', '原法', '改訂Fisher'], rows: [
      ['0', '番号なし', '基準'], ['1', '基準', '基準'], ['2', '1.3（0.7-2.2）', '1.6（1.0-2.5）'], ['3', '2.2（1.4-3.5）', '1.6（1.1-2.2）'], ['4', '1.7（1.0-3.0）', '2.2（1.6-3.1）']
    ], stack: false },
    'かっこ内は95%信頼区間です。チリラザドの試験で、偽薬を使った人の成績です。ほかの危険因子で補正すると、改訂Fisherだけに関連が残りました（1段階ごとのオッズ比 1.28、1.06-1.54）[[3]]。',
    { ul: [
      '原著の47人では、重い血管攣縮が起きたのは、血腫が写らないか薄く広がるだけの18人のうち1人、厚い層か塊があった24人のうち23人でした[[1]]。',
      'フランスの1施設の研究（7日を超えて生存した200人）では、78人（39%）に遅発性脳虚血が起きました。改訂Fisherには関連があり、原法にはありませんでした[[8]]。',
      'ドイツの1施設の479人で、12か月後のmRS 4-6を予測する力（AUROC）は、改訂Fisherが0.713、WFNS分類が0.782でした[[5]]。転帰を考えるときは、症状の重さも合わせて見ます。'
    ] }
  ],
  extra: [
    ['Claassenの尺度との違い', [
      '脳槽の血腫と、両側の側脳室の出血を、別々の危険因子として足し合わせる尺度です[[7]]。「厚い」は、1つ以上の脳槽か脳裂を完全に埋めることを指し、原法の1 mmとは基準が違います[[6]]。',
      { cap: 'Claassenの尺度[[6]]', head: ['Grade', '脳槽の血腫', '両側の側脳室の出血'], rows: [['0', 'なし', 'なし'], ['1', '薄い', 'なし'], ['2', '薄い', 'あり'], ['3', '厚い', 'なし'], ['4', '厚い', 'あり']], stack: false },
      '276人の研究では、54人（20%）に遅発性脳虚血が起きました。オッズ比は、脳槽か脳裂を完全に埋める血腫が2.3、両側の側脳室の出血が4.1でした[[7]]。0-4ではなく、1-5と番号を振る論文もあります[[5]]。'
    ]]
  ],
  notes: [
    '動脈瘤の破裂によるくも膜下出血で使います。',
    'CTの血腫量だけの分類です。意識や麻痺の重さは含みません。',
    '番号だけで、血管攣縮や遅発性脳虚血を否定しません。神経症状の変化を続けて見ます。',
    '発症時刻や初療の記録をまとめて書くときは、{{sah_initial|くも膜下出血の初療記録}}が使えます。'
  ],
  next: [['wfns_grade', 'GCSと局所神経症状で重症度をみる'], ['hunt_kosnik_grade', '頭痛・意識・麻痺で分ける']],
  related: ['hunt_hess_grade', 'gcs_score'],
  refs: [
    ['Fisher CM, et al. Neurosurgery. 1980;6:1-9', 'https://pubmed.ncbi.nlm.nih.gov/7354892/', '原法の47人の結果と、塊と層の大きさの目安（抄録）'],
    ['Naum R, et al. Cureus. 2020. doi:10.7759/cureus.7746', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7241227/', '原法の4つのGroupの文言（表2に引用されたもの）'],
    ['Frontera JA, et al. Neurosurgery. 2006;59:21-27', 'https://pubmed.ncbi.nlm.nih.gov/16823296/', '改訂Fisherの提案と、1,355人のオッズ比（抄録）'],
    ['Dolotova DD, et al. J Clin Med. 2026;15:2899', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13116611/', '原法と改訂Fisherの定義の表、評価者の一致度のまとめ'],
    ['Biburger L, et al. Brain Sci. 2026;16:28', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12839113/', '「両側の側脳室」と書く改訂Fisherの定義と、479人の転帰'],
    ['Haedo MG, et al. Crit Care Sci. 2023;35:311-319', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10734814/', 'Claassenの尺度の定義'],
    ['Claassen J, et al. Stroke. 2001;32:2012-2020', 'https://pubmed.ncbi.nlm.nih.gov/11546890/', '276人の遅発性脳虚血と、2つの危険因子（抄録）'],
    ['Couret D, et al. Eur Radiol. 2024;34:7526-7536', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11519170/', '200人の遅発性脳虚血と、原法・改訂Fisherの比較'],
    [R.jss('')[0], JSS_SAH.replace('page=11', 'page=10'), 'CTで出血が写らないときの腰椎穿刺（2008年改訂の英語版）'],
    R.rosen('原法の1 mmや塊の測定値が印刷CT画像上の長さであること（p.113）'),
    ['Melinosky C, et al. Neurocrit Care. 2021;35:72-78', 'https://pubmed.ncbi.nlm.nih.gov/33200331/', '改訂Fisherでは薄い・厚いの長さの決まりがなく、どの脳室の出血も「あり」と数えること（抄録）']
  ],
  checked: '2026-12-25'
};

/* ───────── UCASスコア ───────── */
const ucas = {
  slug: 'ucas_risk', aboutTitle: 'このスコアでわかること', tipsTitle: '採点で迷いやすいところ', name: 'UCASスコア', sub: '未破裂脳動脈瘤の3年破裂率', g: 0, type: 'calc',
  kw: 'UCAS ユーキャス 未破裂脳動脈瘤 破裂率 破裂リスク PHASES 動脈瘤 くも膜下出血 予防 ブレブ',
  desc: '未破裂脳動脈瘤の3年間の破裂率を、年齢・性別・高血圧・大きさ・部位・形から見積もります（UCASスコア、0-15点）。同じ部位と大きさの年間破裂率、PHASESスコアも並べて出します。',
  lead: '年齢、大きさ、部位、形などの6項目から、3年間の破裂率を見積もります。**動脈瘤ごとに計算します。**',
  meta: '6項目・0-15点・3年破裂率と年間破裂率',
  dock: 'UCAS', copyName: 'UCASスコア', valueLabel: 'UCASスコア',
  empty: '大きさと部位を入れると、年間破裂率が先に出ます。',
  cite: 'UCASスコア（Tominari S, et al. Ann Neurol 2015;77:1050-1059）、年間破裂率（N Engl J Med 2012;366:2474-2482）',
  items: [
    { id: 'r_num', f: [
      { id: 'age', key: 'age', label: '年齢', unit: '歳', min: 20, max: 110, int: true, abbr: '' },
      { id: 'sz', label: '動脈瘤の最大径', short: '最大径', unit: 'mm', min: 0.5, max: 80, abbr: '最大径' }
    ] },
    { id: 'sex', key: 'sex', label: '性別', seg: true, opts: [['m', '男性'], ['f', '女性']] },
    { id: 'htn', key: 'htn', label: '高血圧', seg: true, opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'loc', label: '動脈瘤の部位', short: '部位', seg: true, v: true, opts: [
      ['acom', '前交通動脈'],
      ['icpc', '内頚動脈と後交通動脈の分岐部'],
      ['ica', '内頚動脈（後交通動脈の分岐部以外）'],
      ['mca', '中大脳動脈'],
      ['aca', '前大脳動脈（前交通動脈以外）'],
      ['ba', '脳底動脈（先端部、上小脳動脈の分岐部）'],
      ['va', '椎骨動脈（後下小脳動脈の分岐部など）']
    ] },
    { id: 'ds', label: '不整な突出（ブレブ）', short: 'ブレブ', seg: true, how: '瘤の壁から、不規則にふくらんだ部分があるか。', opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'psah', label: '別の動脈瘤による、くも膜下出血の既往', short: 'くも膜下出血の既往', seg: true, opt: true, how: 'PHASESスコアだけで使います。', opts: [[0, 'なし'], [1, 'あり']] }
  ],
  fn: {
    LOC: function () {
      /* 部位：名前、UCASの点、PHASESの点、年間破裂率（3-4、5-6、7-9、10-24 mm。nullは表に値なし） */
      return {
        acom: ['前交通動脈', 3, 4, [0.90, 0.75, 1.97, 5.24]],
        icpc: ['内頚動脈-後交通動脈分岐部', 3, 4, [0.41, 1.00, 3.19, 6.12]],
        ica: ['内頚動脈', 0, 0, [0.14, 0.00, 1.19, 1.07]],
        mca: ['中大脳動脈', 2, 2, [0.23, 0.31, 1.56, 4.11]],
        aca: ['前大脳動脈', 1, 4, [0.78, 1.37, null, 2.81]],
        ba: ['脳底動脈', 2, 4, [0.23, 0.46, 0.97, 6.94]],
        va: ['椎骨動脈', 1, 4, [null, null, null, 3.49]]
      };
    }
  },
  compute: function (C) {
    var o = { rows: [], warn: [] }, a = C.n('age'), z = C.n('sz'), x = C.s('sex'), h = C.s('htn'), l = C.s('loc'), d = C.s('ds'), p = C.s('psah'),
      ALL = [0.36, 0.50, 1.69, 4.37, 33.40], SZ = ['3-4 mm', '5-6 mm', '7-9 mm', '10-24 mm', '25 mm以上'], L, k, r, t, zp, parts, g, ph, pr, G, full;
    if (z !== null && z < 3) {
      o.warn.push(['d', '**3 mm未満の動脈瘤は、このスコアの対象ではありません。**もとの調査が追跡したのは、最大径3 mm以上の動脈瘤です。']);
      return o;
    }
    L = l === null ? null : C.LOC()[l];
    k = z === null ? -1 : z < 5 ? 0 : z < 7 ? 1 : z < 10 ? 2 : z < 25 ? 3 : 4;
    if (L && k >= 0) {
      r = k === 4 ? null : L[3][k];
      o.rows.push(['年間破裂率', r === null ? C.fix(ALL[k], 2) + '%' : C.fix(r, 2) + '%', { lg: true, note: r === null
        ? (k === 4 ? '25 mm以上は、部位別の値が大きくばらつくため、全部位の値です。' : 'この部位の' + SZ[k] + 'は、表に値がありません。全部位の値です。')
        : (l === 'aca' ? 'UCASの「その他の部位」' : L[0]) + '、' + SZ[k] + 'の実測値です。' + (r === 0 ? '調査の期間中に破裂した例がありませんでしたが、危険がないという意味ではありません。' : '') }]);
    }
    if (a === null || z === null || x === null || h === null || d === null || !L) return o;
    zp = z >= 20 ? 8 : z >= 10 ? 5 : z >= 7 ? 2 : 0;
    parts = [[a >= 70 ? 1 : 0, '70歳以上'], [x === 'f' ? 1 : 0, '女性'], [h, '高血圧'], [zp, '大きさ'], [L[1], '部位'], [d, 'ブレブ']];
    t = 0; parts.forEach(function (q) { t += q[0]; });
    G = t >= 9 ? ['IV', '9%を超える', 4] : t >= 6 ? ['III', '3-9%', 3] : t >= 4 ? ['II', '1-3%', 1] : ['I', '1%未満', 0];
    o.value = String(t); o.unit = '/ 15点'; o.dock = t + ' / 15点';
    o.band = { label: '3年破裂率 ' + G[1] + '（Grade ' + G[0] + '）', tone: G[2] };
    o.mean = '同じ点の動脈瘤では、3年の間に破裂する割合が、**' + G[1] + '**と予測されます。\n**点だけで、治療するかどうかは決まりません。**治療の危険、年齢、全身の状態、本人の希望と合わせて考えます。大きさや形が変わったら、付け直します。';
    parts = parts.filter(function (q) { return q[0] > 0; }).map(function (q) { return q[1] + q[0]; });
    o.rows.push(['点の内訳', parts.length ? parts.length + '項目' : 'すべて0点', { note: parts.join('、') }]);
    full = ['UCASスコア：' + t + ' / 15点（3年破裂率の予測 ' + G[1] + '、Grade ' + G[0] + '）', '動脈瘤：' + L[0] + '、最大径' + z + ' mm、ブレブ' + (d ? 'あり' : 'なし'), '点の内訳：' + (parts.length ? parts.join('、') : 'すべて0点')];
    if (p !== null) {
      ph = 3 + h + (a >= 70 ? 1 : 0) + (z >= 20 ? 10 : z >= 10 ? 6 : z >= 7 ? 3 : 0) + p + L[2];
      pr = ph >= 12 ? 17.8 : [0.4, 0.4, 0.4, 0.7, 0.9, 1.3, 1.7, 2.4, 3.2, 4.3, 5.3, 7.2][ph];
      o.rows.push(['PHASESスコア', ph + '点', { note: '5年破裂率の予測は' + C.fix(pr, 1) + '%です。日本人として3点を加えています。' }]);
      full.push('PHASESスコア：' + ph + '点（5年破裂率の予測 ' + C.fix(pr, 1) + '%、日本人として計算）');
    }
    o.copy = { full: full, brief: 'UCASスコア ' + t + '点（3年破裂率の予測 ' + G[1] + '）、' + L[0] + '、最大径' + z + ' mm', miss: false };
    return o;
  },
  ex: [
    [{ age: 60, sz: 3, sex: 'm', htn: 0, loc: 'ica', ds: 0 }, { v: '0', unit: '/ 15点', band: '3年破裂率 1%未満（Grade I）', rows: { '点の内訳': 'すべて0点', '年間破裂率': '0.14%' } }, '最低点'],
    [{ age: 70, sz: 6.9, sex: 'f', htn: 0, loc: 'va', ds: 0 }, { v: '3', band: '3年破裂率 1%未満（Grade I）', rows: { '年間破裂率': '0.50%' } }, '区分の境目。部位別の値がない組み合わせ'],
    [{ age: 70, sz: 6.9, sex: 'f', htn: 1, loc: 'va', ds: 0 }, { v: '4', band: '3年破裂率 1-3%（Grade II）' }, '区分の境目'],
    [{ age: 69, sz: 7, sex: 'm', htn: 0, loc: 'acom', ds: 0 }, { v: '5', band: '3年破裂率 1-3%（Grade II）', rows: { '点の内訳': '2項目', '年間破裂率': '1.97%' }, full: '点の内訳：大きさ2、部位3' }, '7 mmちょうど'],
    [{ age: 69, sz: 7, sex: 'm', htn: 0, loc: 'acom', ds: 1 }, { v: '6', band: '3年破裂率 3-9%（Grade III）' }, '区分の境目'],
    [{ age: 69, sz: 10, sex: 'f', htn: 0, loc: 'mca', ds: 0 }, { v: '8', band: '3年破裂率 3-9%（Grade III）', rows: { '年間破裂率': '4.11%' } }, '10 mmちょうど'],
    [{ age: 69, sz: 10, sex: 'f', htn: 1, loc: 'mca', ds: 0 }, { v: '9', band: '3年破裂率 9%を超える（Grade IV）' }, '区分の境目'],
    [{ age: 80, sz: 20, sex: 'f', htn: 1, loc: 'icpc', ds: 1 }, { v: '15', band: '3年破裂率 9%を超える（Grade IV）', rows: { '年間破裂率': '6.12%' } }, '最高点'],
    [{ age: 72, sz: 8, sex: 'f', htn: 1, loc: 'acom', ds: 0, psah: 0 }, { v: '8', rows: { 'PHASESスコア': '12点' }, full: '5年破裂率の予測 17.8%', brief: 'UCASスコア 8点（3年破裂率の予測 3-9%）、前交通動脈、最大径8 mm' }, '2つのスコアで見え方が違う'],
    [{ age: 50, sz: 4, sex: 'm', htn: 0, loc: 'ica', ds: 0, psah: 0 }, { v: '0', rows: { 'PHASESスコア': '3点' }, full: '5年破裂率の予測 0.7%' }, 'PHASESの日本人での最低点'],
    [{ sz: 5, loc: 'ica' }, { v: '–', rows: { '年間破裂率': '0.00%' } }, '大きさと部位だけでも、年間破裂率は出る'],
    [{ sz: 25, loc: 'ba' }, { v: '–', rows: { '年間破裂率': '33.40%' } }, '25 mm以上は全部位の値'],
    [{ age: 60, sz: 2.9, sex: 'm', htn: 0, loc: 'mca', ds: 0 }, { v: '–', warn: '3 mm未満の動脈瘤は' }, '対象外の大きさ']
  ],
  about: [
    '未破裂の嚢状動脈瘤が、3年の間に破裂する割合を見積もるスコアです。日本の追跡調査（UCAS Japan）の5,651人、6,606個から作られ、日本の別の3つの集団で確かめられています[[1]]。',
    { cap: '配点（合計0-15点）[[2]]', head: ['当てはまるもの', '点'], rows: [
      ['年齢が70歳以上', '1'], ['女性', '1'], ['高血圧がある', '1'],
      ['最大径 3 mm以上7 mm未満', '0'], ['最大径 7 mm以上10 mm未満', '2'], ['最大径 10 mm以上20 mm未満', '5'], ['最大径 20 mm以上', '8'],
      ['内頚動脈（後交通動脈の分岐部以外）', '0'], ['前大脳動脈、椎骨動脈', '1'], ['中大脳動脈、脳底動脈', '2'], ['前交通動脈、内頚動脈と後交通動脈の分岐部', '3'],
      ['不整な突出（ブレブ）がある', '1']
    ], stack: false },
    { cap: '合計点と3年破裂率[[2]]', head: ['合計', 'Grade', '3年破裂率'], rows: [['0-3', 'I', '1%未満'], ['4-5', 'II', '1-3%'], ['6-8', 'III', '3-9%'], ['9-15', 'IV', '9%を超える']], stack: false }
  ],
  tips: [
    ['大きさは、どこを測りますか', 'いちばん長い径です。UCASは、最大径が3 mm以上の動脈瘤を追跡しました[[3]]。年間破裂率の表は、4.5 mmのような小数の扱いを書いていないので、このページは次の区分に届くまで下の区分に入れます。'],
    ['ブレブは、どこまでを「あり」としますか', 'UCASの定義は、瘤の壁の不規則な突出です[[3]]。画像で迷うときは「疑い」と書き、ありとなしの両方で計算して、区分が変わるかを見ます。'],
    ['内頚動脈の動脈瘤は、どちらを選びますか', '後交通動脈の分岐部は3点、それ以外の内頚動脈は0点で、差が大きいところです[[2]]。「それ以外」には、傍鞍部、前脈絡叢動脈の分岐部、内頚動脈の先端部が入ります。海綿静脈洞の中の動脈瘤は、調査の対象外でした[[4]]。'],
    ['脳底動脈と椎骨動脈は、どう分けますか', '脳底動脈は先端部と上小脳動脈の分岐部、椎骨動脈は後下小脳動脈の分岐部と椎骨動脈の合流部です[[4]]。後大脳動脈などは、配点の表に載っていません。'],
    ['動脈瘤が、いくつもあるとき', '1つずつ計算します。もとの解析は、患者ごとではなく動脈瘤ごとです[[4]]。'],
    ['喫煙、家族歴、多発は、数えないのですか', 'UCASでは、喫煙、くも膜下出血の既往、家族歴、多発は、破裂の危険因子になりませんでした。3年の観察では短すぎた可能性も、書かれています[[4]]。'],
    ['小さければ、破裂しませんか', '3-4 mmでも、年0.36%が破裂しています。前交通動脈では年0.90%でした[[4]]。']
  ],
  read: [
    { cap: '最大径（mm）と部位ごとの年間破裂率（%/年、UCAS Japan）[[4]]', head: ['動脈', '3-4', '5-6', '7-9', '10-24', '≥25'], rows: [
      ['前交通', '0.90', '0.75', '1.97', '5.24', '39.8'],
      ['後交通', '0.41', '1.00', '3.19', '6.12', '127.0'],
      ['内頚', '0.14', '0.00', '1.19', '1.07', '10.6'],
      ['中大脳', '0.23', '0.31', '1.56', '4.11', '16.9'],
      ['脳底', '0.23', '0.46', '0.97', '6.94', '117.8'],
      ['椎骨', '-', '-', '-', '3.49', '-'],
      ['その他', '0.78', '1.37', '-', '2.81', '-'],
      ['全部位', '0.36', '0.50', '1.69', '4.37', '33.4']
    ], stack: false },
    '「-」は、表に値がないところです。100%を超える値は、短い観察のうちに破裂した動脈瘤が多いことを表します。「後交通」は内頚動脈と後交通動脈の分岐部です。前大脳動脈は「その他」に入ります。',
    { ul: [
      '対象は5,720人、6,697個です。全体の年間破裂率は0.95%（95%信頼区間 0.79-1.15）でした[[3]]。',
      '大きさ別のハザード比（3-4 mmと比べた値）は、5-6 mmが1.13（0.58-2.22）、7-9 mmが3.35（1.87-6.00）、10-24 mmが9.09（5.25-15.74）、25 mm以上が76.26（32.76-177.54）です[[3]]。',
      '中大脳動脈と比べたハザード比は、後交通動脈の分岐部が1.90、前交通動脈が2.02でした。ブレブがあると1.63です[[3]]。'
    ] }
  ],
  extra: [
    ['PHASESスコアとの違い', [
      { cap: '2つのスコア', head: ['', 'UCASスコア[[2]]', 'PHASESスコア[[6]][[7]]'], rows: [
        ['もとの集団', '日本\n5,651人', '6つの研究\n8,382人'],
        ['予測する期間', '3年', '5年'],
        ['70歳以上', '1点', '1点'],
        ['女性', '1点', '数えない'],
        ['高血圧', '1点', '1点'],
        ['くも膜下出血の既往', '数えない', '1点'],
        ['ブレブ', '1点', '数えない'],
        ['大きさ', '0・2・5・8点', '0・3・6・10点'],
        ['部位', '0-3点', '内頚動脈0点、中大脳動脈2点、それ以外4点'],
        ['人種・地域', '数えない', '日本人3点、フィンランド人5点']
      ] },
      { cap: 'PHASESの合計点と5年破裂率（%）[[7]]', head: ['合計', '5年破裂率'], rows: [['2以下', '0.4'], ['3', '0.7'], ['4', '0.9'], ['5', '1.3'], ['6', '1.7'], ['7', '2.4'], ['8', '3.2'], ['9', '4.3'], ['10', '5.3'], ['11', '7.2'], ['12以上', '17.8']], stack: false },
      'UCASは日本人だけの成績なので、日本人にはそのまま当てはめやすいスコアです。PHASESは、フィンランド以外の欧米と比べて日本人の破裂が2.8倍多いことを、点に入れています[[6]]。期間が3年と5年で違うので、割合をそのまま比べません。'
    ]]
  ],
  notes: [
    '**3年より先まで、延ばして計算しません。**UCASの平均の追跡は1.7年で、48%は途中で治療を受けています[[5]]。10年後や一生の破裂率は、このスコアでは分かりません。',
    '対象は、最大径3 mm以上の嚢状動脈瘤です。紡錘状、解離性、海綿静脈洞の中の動脈瘤には使えません[[4]]。',
    '調査に入ったのは、日常生活に大きな支障のない人（mRS 0-2）です[[4]]。寝たきりの人には、そのまま当てはめられません。',
    '治療の合併症の確率は、別に見積もります。',
    '画像の経過と説明の記録には、{{aneurysm_record|未破裂脳動脈瘤の画像・説明記録}}が使えます。'
  ],
  next: [['mrs_score', '治療前のもともとの状態']],
  related: ['fisher_score', 'wfns_grade', 'hunt_kosnik_grade'],
  refs: [
    ['Tominari S, et al. Ann Neurol. 2015;77:1050-1059', 'https://pubmed.ncbi.nlm.nih.gov/25753954/', 'スコアの原著。対象、4つの区分、外部での検証（抄録）'],
    ['菱川朋人ほか. 脳神経外科ジャーナル. 2019;28(3):120', 'https://www.jstage.jst.go.jp/article/jcns/28/3/28_120/_article/-char/ja/', '配点と、合計点ごとの3年破裂率（表2）'],
    ['UCAS Japan Investigators. N Engl J Med. 2012;366:2474-2482', 'https://pubmed.ncbi.nlm.nih.gov/22738097/', '対象、全体の破裂率、ハザード比、ブレブの定義（抄録）'],
    ['森田明夫ほか. 脳卒中の外科. 2015;43:110-117', 'https://www.jstage.jst.go.jp/article/scs/43/2/43_110/_article/-char/ja', '大きさと部位ごとの年間破裂率（表2）、部位の決め方、対象になった人と、対象外の動脈瘤'],
    ['Hall S, et al. Stroke. 2026. doi:10.1161/STROKEAHA.125.054863', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13196851/', 'UCASの追跡期間と、治療を受けた割合'],
    ['Greving JP, et al. Lancet Neurol. 2014;13:59-66', 'https://pubmed.ncbi.nlm.nih.gov/24290159/', 'PHASESスコアの原著（抄録）'],
    ['Sanchez S, et al. Stroke Vasc Interv Neurol. doi:10.1161/SVIN.123.000625', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12778449/', 'PHASESスコアの配点と、5年破裂率の表']
  ],
  checked: '2026-12-25'
};

/* ───────── RoPEスコア・PASCAL ───────── */
const rope = {
  slug: 'rope_score', aboutTitle: 'このスコアでわかること', tipsTitle: '採点で迷いやすいところ', name: 'RoPEスコア・PASCAL', sub: '卵円孔開存と脳梗塞の関連', g: 0, type: 'sum', max: 10,
  kw: 'RoPE PASCAL 卵円孔開存 PFO 奇異性脳塞栓症 潜因性脳梗塞 若年性脳梗塞 閉鎖術 心房中隔瘤 シャント Risk of Paradoxical Embolism',
  desc: '脳梗塞の人に見つかった卵円孔開存（PFO）が、原因だった見込みを表すRoPEスコアです。シャントの大きさと心房中隔瘤を足すと、PASCAL分類も出ます。点ごとのPFO関連割合と再発率、日本の手引きの条件つき。',
  lead: '年齢と、5つの有無で決まります。**危険因子は「なし」のほうに点が付きます。**',
  dock: 'RoPE', copyName: 'RoPEスコア',
  empty: '年齢と5つの有無を選ぶと、合計とPFO関連割合が出ます。',
  cite: 'RoPEスコア（Neurology 2013;81:619-625）、PASCAL分類（経皮的卵円孔開存閉鎖術の手引き 第2版、2023年6月）',
  bands: [[0, 6, '6点以下（PASCALの低い側）', 0, 'PASCAL分類では、低い側の列を使います。'], [7, 10, '7点以上（PASCALの高い側）', 2, 'PASCAL分類では、高い側の列を使います。']],
  fill: { label: '高血圧・糖尿病・既往・喫煙をすべて「なし」にする', score: 1, only: ['noht', 'nodm', 'nost', 'nosm'], done: '4つを「なし」にしました。当てはまるものがあれば直してください。' },
  items: [
    { id: 'ageg', label: '年齢', sub: '若いほど点が高い', f: [{ id: 'age', key: 'age', label: '年齢', unit: '歳', min: 18, max: 110, int: true, abbr: '' }],
      opts: [[5, '18-29歳'], [4, '30-39歳'], [3, '40-49歳'], [2, '50-59歳'], [1, '60-69歳'], [0, '70歳以上']],
      auto: function (C) { var a = C.n('age'); return a === null ? -1 : a < 30 ? 0 : a < 40 ? 1 : a < 50 ? 2 : a < 60 ? 3 : a < 70 ? 4 : 5; } },
    { id: 'noht', label: '高血圧', yn: true, nopt: true, how: 'なしで1点。', opts: [[1, 'なし'], [0, 'あり']] },
    { id: 'nodm', label: '糖尿病', yn: true, nopt: true, how: 'なしで1点。', opts: [[1, 'なし'], [0, 'あり']] },
    { id: 'nost', label: '今回より前の脳梗塞・TIA', yn: true, nopt: true, how: 'なしで1点。今回の脳梗塞は数えません。', opts: [[1, 'なし'], [0, 'あり']] },
    { id: 'nosm', label: '喫煙', yn: true, nopt: true, how: 'なしで1点。', opts: [[1, 'なし'], [0, 'あり']] },
    { id: 'cort', label: '画像で見える皮質の梗塞', yn: true, nopt: true, how: 'ありで1点。症状ではなく、CTかMRIで決めます。', opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'shunt', g: 'PASCAL分類も出すとき（任意）', label: 'シャントが大きい', seg: true, opt: true, how: 'マイクロバブルテストで、左心系に出る気泡が20個以上（Grade 3以上）。', opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'asa', label: '心房中隔瘤', seg: true, opt: true, how: '中隔の振れが、片側10 mm以上か、両側の合計15 mm以上。', opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'vte', label: '肺塞栓症か深部静脈血栓症', seg: true, opt: true, how: '発症の早い時期に確認できたもの。', opts: [[0, 'なし'], [1, 'あり']] },
    { id: 'thr', label: 'PFOにはまった血栓', seg: true, opt: true, how: '心エコーで、血栓がPFOにまたがって見える。', opts: [[0, 'なし'], [1, 'あり']] }
  ],
  compute: function (C, R) {
    var o = { rows: [], warn: [] }, t = R.total, a = C.n('age'), ag = C.o('ageg'), sh = C.s('shunt'), as = C.s('asa'), v = C.s('vte'), th = C.s('thr'), hi = t >= 7, big = sh === 1 || as === 1, p = '', nt = '', x = null, d = [], q = [], i, s,
      T = [['0', '0-4', '20', '12-28'], ['38', '25-48', '12', '6-18'], ['34', '21-45', '7', '3-11'], ['62', '54-68', '8', '4-12'], ['72', '66-76', '6', '2-10'], ['84', '79-87', '6', '2-10'], ['88', '83-91', '2', '0-4']],
      J = { 'Unlikely': '関連は考えにくい', 'Possible': '関連の可能性がある', 'Probable': '関連の可能性が高い', 'Highly probable': '関連の可能性がとても高い', 'Definite': '確実' },
      H = { 'Unlikely': '1.14（0.53-2.46）', 'Possible': '0.38（0.22-0.65）', 'Probable': '0.10（0.03-0.35）' },
      AF = { 'Unlikely': '4.41%（1.02-7.80%）', 'Possible': '1.53%（0.33-2.72%）', 'Probable': '0.65%（-0.41から1.71%）' },
      N = [['noht', '高血圧'], ['nodm', '糖尿病'], ['nost', '今回より前の脳梗塞・TIA'], ['nosm', '喫煙']],
      Q = [[sh, '大きなシャント'], [as, '心房中隔瘤'], [v, '肺塞栓症か深部静脈血栓症'], [th, 'PFOにはまった血栓']];
    if (th === 1) { p = 'Definite'; nt = 'RoPEの点によらず、この区分です。'; }
    else if (R.done && big) {
      if (v === 1) p = hi ? 'Highly probable' : 'Probable';
      else { p = hi ? 'Probable' : 'Possible'; if (v === null) nt = '発症の早い時期に肺塞栓症か深部静脈血栓症が見つかっていれば、' + (hi ? 'Highly probable' : 'Probable') + 'に上がります。'; }
    } else if (R.done && sh === 0 && as === 0) {
      p = hi ? 'Possible' : 'Unlikely';
      if (v === 1) nt = '静脈血栓症だけでは上がりません。大きなシャントか心房中隔瘤と重なったときに上がります。';
    }
    if (R.done) {
      x = T[t < 4 ? 0 : t > 8 ? 6 : t - 3];
      o.rows.push(['PFO関連割合', x[0] + '%', { lg: true, note: '同じ点の人のうち、PFOが原因だったと見積もられた割合です（95%信頼区間 ' + x[1] + '%）。' }]);
      o.rows.push(['2年以内の脳卒中・TIAの再発', x[2] + '%', { note: '95%信頼区間 ' + x[3] + '%。' }]);
    }
    if (p) {
      if (H[p] && v !== 1) nt += (nt ? '\n' : '') + '閉鎖術の試験6件（18-60歳、3,740人）では、再発のハザード比は' + H[p] + '、45日より後の心房細動の増加は' + AF[p] + 'でした。';
      o.rows.push(['PASCAL分類', p, { lg: true, note: '「' + J[p] + '」にあたります。' + nt }]);
    } else if (R.done && (sh !== null || as !== null || v !== null)) o.rows.push(['PASCAL分類', '未判定', { note: 'シャントの大きさと心房中隔瘤の、両方を入れると決まります。' }]);
    if (R.done) {
      o.mean = (t < 4 ? '**見つかったPFOは、偶然だった見込みが高い点です。**' : t < 7 ? '**この点だけでは、PFOが原因か、偶然かを分けにくいところです。**' : '**PFOが原因だった見込みが、高い側です。**') + '再発のしやすさを表す点ではありません。点が高い人ほど、再発は少なめでした。\n' +
        (p ? '' : '次に、PASCAL分類の欄へシャントの大きさと心房中隔瘤を入れると、見込みがさらに分かれます。') + '心房細動、動脈の狭窄、動脈解離など、**ほかの原因がないことの確認が前提です。**';
    }
    if (ag >= 4) o.warn.push('**60歳以上です。**日本の手引きでは、閉鎖術の対象は原則として60歳未満です。60歳以上での有効性は確立していません。');
    if (ag >= 0) d.push('年齢 ' + (a !== null ? a + '歳' : C.t('ageg')) + '（' + C.s('ageg') + '点）');
    for (i = 0; i < 4; i++) { s = C.s(N[i][0]); if (s !== null) d.push(N[i][1] + (s === 1 ? 'なし（1点）' : 'あり（0点）')); }
    s = C.s('cort'); if (s !== null) d.push('画像で見える皮質の梗塞' + (s === 1 ? 'あり（1点）' : 'なし（0点）'));
    for (i = 0; i < 4; i++) if (Q[i][0] !== null) q.push(Q[i][1] + (Q[i][0] === 1 ? 'あり' : 'なし'));
    o.copy = {
      full: ['RoPEスコア：' + (R.done ? '' : '途中 ') + t + '点（0-10点）', x ? 'PFO関連割合 ' + x[0] + '%（95%信頼区間 ' + x[1] + '%）' : '', p ? 'PASCAL分類：' + p : '', d.join('、'), q.join('、')],
      brief: 'RoPE ' + (R.done ? '' : '途中 ') + t + '/10' + (p ? '、PASCAL ' + p : '') + (q.length ? '（' + q.join('、') + '）' : '')
    };
    return o;
  },
  ex: [
    [{ age: 18, noht: 1, nodm: 1, nost: 1, nosm: 1, cort: 1 }, { v: 10, band: '7点以上（PASCALの高い側）', warn: '', mean: ['PFOが原因だった見込みが、高い側', 'PASCAL分類の欄へ'], rows: { 'PFO関連割合': '88%', '2年以内の脳卒中・TIAの再発': '2%' } }, '最高点。手引き 表4'],
    [{ age: 70, noht: 0, nodm: 0, nost: 0, nosm: 0, cort: 0 }, { v: 0, band: '6点以下（PASCALの低い側）', warn: '60歳以上です', mean: '偶然だった見込みが高い', rows: { 'PFO関連割合': '0%', '2年以内の脳卒中・TIAの再発': '20%' } }, '最低点'],
    [{ age: 29 }, { v: 5, band: '途中（残り5項目）' }, '年齢の境目'], [{ age: 30 }, { v: 4 }], [{ age: 39 }, { v: 4 }], [{ age: 40 }, { v: 3 }], [{ age: 49 }, { v: 3 }], [{ age: 50 }, { v: 2 }],
    [{ age: 59 }, { v: 2, warn: '' }], [{ age: 60 }, { v: 1, warn: '60歳以上です' }], [{ age: 69 }, { v: 1 }],
    [{ age: 45, noht: 1, nodm: 1, nost: 1, nosm: 0, cort: 0 }, { v: 6, band: '6点以下（PASCALの低い側）', rows: { 'PFO関連割合': '62%', '2年以内の脳卒中・TIAの再発': '8%' } }, '区分の境目'],
    [{ age: 45, noht: 1, nodm: 1, nost: 1, nosm: 0, cort: 1 }, { v: 7, band: '7点以上（PASCALの高い側）', rows: { 'PFO関連割合': '72%', '2年以内の脳卒中・TIAの再発': '6%' } }, '区分の境目'],
    [{ age: 45, noht: 1, nodm: 1, nost: 1, nosm: 0, cort: 1, shunt: 1 }, { v: 7, rows: { 'PASCAL分類': 'Probable' }, brief: 'RoPE 7/10、PASCAL Probable（大きなシャントあり）' }, 'PASCAL：7点以上と大きなシャント'],
    [{ age: 45, noht: 1, nodm: 1, nost: 1, nosm: 0, cort: 1, shunt: 0 }, { v: 7, rows: { 'PASCAL分類': '未判定' } }, 'もう片方が未入力なら決めない'],
    [{ age: 45, noht: 1, nodm: 1, nost: 1, nosm: 0, cort: 1, shunt: 0, asa: 0 }, { v: 7, rows: { 'PASCAL分類': 'Possible' } }, 'PASCAL：7点以上で、どちらもない'],
    [{ age: 45, noht: 1, nodm: 1, nost: 1, nosm: 0, cort: 1, shunt: 0, asa: 1, vte: 1 }, { v: 7, rows: { 'PASCAL分類': 'Highly probable' } }, 'PASCAL：静脈血栓症と心房中隔瘤'],
    [{ age: 65, noht: 0, nodm: 1, nost: 1, nosm: 1, cort: 1, shunt: 1, asa: 0, vte: 0 }, { v: 5, rows: { 'PFO関連割合': '34%', 'PASCAL分類': 'Possible' } }, 'PASCAL：6点以下と大きなシャント'],
    [{ age: 65, noht: 0, nodm: 1, nost: 1, nosm: 1, cort: 0, shunt: 1, asa: 0, vte: 1 }, { v: 4, rows: { 'PFO関連割合': '38%', 'PASCAL分類': 'Probable' } }, 'PASCAL：6点以下でも、静脈血栓症があれば上がる'],
    [{ age: 65, noht: 0, nodm: 1, nost: 1, nosm: 1, cort: 0, shunt: 0, asa: 0, vte: 1 }, { v: 4, rows: { 'PASCAL分類': 'Unlikely' } }, '静脈血栓症だけでは上がらない'],
    [{ thr: 1 }, { v: '–', rows: { 'PASCAL分類': 'Definite' } }, 'はまった血栓は、点によらない'],
    [{ age: 35, noht: 1, nodm: 1, nost: 1, nosm: 1, cort: 0 }, { v: 8, rows: { 'PFO関連割合': '84%', '2年以内の脳卒中・TIAの再発': '6%' }, full: ['RoPEスコア：8点（0-10点）', '年齢 35歳（4点）、高血圧なし（1点）', '画像で見える皮質の梗塞なし（0点）'] }]
  ],
  about: [
    '脳梗塞の人に卵円孔開存（PFO）が見つかったとき、それが原因だった見込みを0-10点で表します。ほかに原因が見つからない脳梗塞に使います[[1]]。',
    'PFOは、脳梗塞と関係なく、偶然見つかることもあります。動脈硬化の危険因子が少ない人、若い人、皮質に梗塞がある人ほど、点が高くなります。',
    '**PASCAL分類**は、RoPEの点に、シャントの大きさや心房中隔瘤などを足して、関連の強さを5段階に分けたものです[[1]]。'
  ],
  tips: [
    ['点が高いほど、再発しやすいのですか', '逆です。0-3点の再発は2年で20%、9-10点では2%でした[[2]]。点が表すのは「PFOが原因だった見込み」で、再発の危険ではありません。'],
    ['既往には、今回の脳梗塞も入れますか', '入れません。今回の脳梗塞より前に起きた、脳梗塞とTIAだけで決めます[[1]]。'],
    ['やめた喫煙は、どうしますか', '配点の表には「非喫煙者」とだけあり、過去の喫煙の扱いは書かれていません[[1]]。どう数えたかを、記録に残します。'],
    ['皮質の梗塞は、症状で決めてもよいですか', '画像で決めます[[1]]。失語や半側空間無視があっても、CTやMRIで皮質に梗塞が見えなければ、点は付きません。'],
    ['シャントが大きい、の数え方は', '日本の手引きは、経胸壁と経食道の心エコーのどちらでも、左心系に20個以上をGrade 3とし、シャント量が多いとしています。バルサルバ負荷を解いて3心拍以内に出れば、PFOを疑います。4心拍以降に続けて出るときは、肺動静脈瘻などを考えます[[1]]。海外の表では「20個を超える」と書くものもあります[[5]]。'],
    ['心房中隔瘤の基準は', '日本の手引きは、振れが片側10 mm以上か、両側の合計15 mm以上としています[[1]]。資料によっては、片側10 mm以上だけです[[3]]。'],
    ['バブルテストで出なければ、PFOはありませんか', '深い鎮静をかけた経食道心エコーでは、バルサルバ負荷が足りず、見逃すことがあります。手引きは、経頭蓋超音波ドプラか経胸壁心エコーでのスクリーニングを勧めています[[1]]。']
  ],
  read: [
    { cap: '合計点ごとのPFO関連割合と再発（%、かっこ内は95%信頼区間）[[3]]', head: ['合計点', 'PFO関連割合', '2年以内の再発'], rows: [['0-3', '0（0-4）', '20（12-28）'], ['4', '38（25-48）', '12（6-18）'], ['5', '34（21-45）', '7（3-11）'], ['6', '62（54-68）', '8（4-12）'], ['7', '72（66-76）', '6（2-10）'], ['8', '84（79-87）', '6（2-10）'], ['9-10', '88（83-91）', '2（0-4）']], stack: false },
    '12の研究を合わせた解析の値です。再発は、脳卒中とTIAを合わせています。PFOが見つかった割合は、0-3点で23%、9-10点で73%でした[[2]]。',
    '**資料の食い違い：**日本の手引きの本文は、9-10点の再発を「2%/年」と書いています[[1]]。原著の抄録では、2年間で2%です[[2]]。このページは原著に合わせました。',
    { h: 'PASCAL分類' },
    { cap: 'PFOの特徴とRoPEの組み合わせ[[1]]', head: ['PFOの特徴', 'RoPE\n6点以下', 'RoPE\n7点以上'], rows: [
      ['血栓がはまっている', 'Definite', 'Definite'],
      ['大きなシャントか心房中隔瘤があり、発症の早い時期に肺塞栓症か深部静脈血栓症を確認', 'Probable', 'Highly probable'],
      ['大きなシャントか心房中隔瘤がある', 'Possible', 'Probable'],
      ['どちらもない', 'Unlikely', 'Possible']
    ], stack: false },
    '手引きも、区分の名前は英語のまま載せています。結果に添えた日本語は、このページでの言い換えです。',
    { cap: '閉鎖術の効果と主な害（区分別、かっこ内は95%信頼区間）[[4]]', head: ['区分', '再発のハザード比', '2年間で減った再発（%）', '45日より後の心房細動の増加（%）'], rows: [
      ['Unlikely', '1.14（0.53-2.46）', '-0.7（-4.0から2.6）', '4.41（1.02-7.80）'],
      ['Possible', '0.38（0.22-0.65）', '2.1（0.6から3.6）', '1.53（0.33-2.72）'],
      ['Probable', '0.10（0.03-0.35）', '2.1（0.9から3.4）', '0.65（-0.41から1.71）']
    ] },
    '6つの無作為化試験、18-60歳の3,740人をまとめた解析です。閉鎖術と薬だけの治療を比べました。年間の脳梗塞は、薬だけで1.09%、閉鎖術で0.47%でした[[4]]。デバイスに伴う有害事象はUnlikely群で多く、日本の手引きでも術後の心房細動の増加が課題とされています[[1]][[4]]。この解析の区分は3つで、静脈血栓症とはまった血栓は使っていません[[3]]。'
  ],
  extra: [
    ['日本の手引きでの閉鎖術の対象', [
      '2023年6月の「潜因性脳梗塞に対する経皮的卵円孔開存閉鎖術の手引き 第2版」は、次の**すべて**を必須の条件にしています[[1]]。',
      { ul: [
        'PFOの関与がありうる潜因性脳梗塞の診断基準に合う。塞栓性の機序が考えられ、単一の穿通枝領域の梗塞ではなく、下の「ほかの原因」がない。',
        '閉鎖術のあと、一定の期間、抗血栓療法ができる。',
        '原則として60歳未満。',
        '女性では、妊娠しておらず、1年以内の妊娠を希望しない。'
      ] },
      '「ほかの原因」は、梗塞に関連する頚部・脳動脈の閉塞か50%以上の狭窄、高リスクの塞栓源となる心疾患、確診の大動脈原性塞栓症、特殊な原因（血管炎、動脈解離、可逆性脳血管攣縮症候群、血栓性素因、悪性腫瘍など）です[[1]]。',
      { cap: '脳卒中治療ガイドライン2021の推奨（手引きの表7）[[1]]', head: ['対象', '推奨（エビデンスの強さ）'], rows: [['60歳未満', 'B 妥当である（高）'], ['再発リスクの高いPFO（大きなシャント、心房中隔瘤など）', 'A 勧められる（高）'], ['60歳以上', 'C 有効性は確立していない（低）']], stack: false },
      '適切な抗血栓療法を受けていて発症した人も、手引きでは勧められる対象です。脳梗塞を起こしていない人への一次予防は、勧められていません[[1]]。実施できる施設と医師にも条件があり、最新の版を確かめてください。'
    ]]
  ],
  notes: [
    '**ほかの原因がないことを確かめてから使います。**24時間以上の心電図モニター、頚部と頭蓋内の動脈、経胸壁と経食道の心エコー、大動脈の画像などです。60歳より高齢なら、1週間以上の心電図モニターか植込み型の記録計が勧められています[[1]]。',
    'RoPEの点だけで、閉鎖術を決めません。6つの試験をまとめた解析では、RoPEが低い群のハザード比0.61（0.37-1.00）、高い群0.21（0.11-0.42）と、点だけでも差がありました（交互作用P=0.02）[[4]]。一方で、オーストラリアとニュージーランドの合意文書（2026年）は、点の高さだけでは閉鎖術の効果を予測できないとし、PASCAL分類を使うよう勧めています[[5]]。',
    '画像に新しい梗塞がないTIAは、日本の手引きの対象外です。症状が24時間以内に消えても、画像に新しい梗塞があれば対象になりえます[[1]]。',
    '複数の原因が考えられるときは、このスコアで1つに絞りません。病型は{{toast_classification|TOAST分類}}で整理し、脳卒中と循環器の診療チームで決めます[[1]]。'
  ],
  next: [['toast_classification', 'ほかの原因がないかを整理する'], ['wells_dvt_score', '静脈血栓を疑うとき']],
  related: ['wells_pe_score', 'cha2ds2vasc_score', 'nihss_score'],
  refs: [
    ['日本脳卒中学会、日本循環器学会、日本心血管インターベンション治療学会. 潜因性脳梗塞に対する経皮的卵円孔開存閉鎖術の手引き 第2版. 2023年6月', 'https://www.jsts.gr.jp/img/tebiki_seninsei_noukousoku_ver4_202306.pdf', 'RoPEとPASCALの表（表4、表5）、シャントと心房中隔瘤の基準、閉鎖術の対象（表2、表6、表7）、必要な検査（表8）'],
    ['Kent DM, et al. Neurology. 2013;81:619-625', 'https://pubmed.ncbi.nlm.nih.gov/23864310/', 'RoPEスコアの原著。12の研究での、PFOの割合と再発率（抄録）'],
    ['Lee OH, Kim JS. Korean Circ J. 2022;52:801-807', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9643566/', '点ごとのPFO関連割合と再発率（原著からの引用、表1）、PASCALの試験での定義'],
    ['Kent DM, et al. JAMA. 2021;326:2277-2286', 'https://pubmed.ncbi.nlm.nih.gov/34905030/', '6つの試験、3,740人での、区分ごとの閉鎖術の効果（抄録）'],
    ['Chambers BR, et al. Med J Aust. 2026;224:e70199', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13172030/', 'オーストラリアとニュージーランドの合意文書。RoPEだけで決めないこと、シャントの基準の違い']
  ],
  checked: '2026-12-25'
};

/* ───────── TOAST分類 ───────── */
const toast = {
  slug: 'toast_classification', aboutTitle: 'この分類でわかること', tipsTitle: '判定で迷いやすいところ', name: 'TOAST分類', sub: '脳梗塞の病型', g: 0, type: 'calc', quick: false,
  kw: 'TOAST 脳梗塞 病型 アテローム血栓性脳梗塞 心原性脳塞栓症 ラクナ梗塞 小血管閉塞 分類不能 原因不明 潜因性脳梗塞 高リスク塞栓源 中リスク塞栓源 LAA SVO CE',
  desc: '脳梗塞の病型を、TOAST分類の原著の決まりに沿って整理します。症状、病巣、動脈、心臓、ほかの原因の5つから、病型の候補と確度を出し、分類不能の3つの理由を分けて示します。日本の手引きとの塞栓源の違いつき。',
  lead: '症状、病巣、動脈、心臓、ほかの原因の5つを選びます。**調べていないものは「未検査」にします。**',
  meta: '5項目から病型と確度', dock: 'TOAST', copyName: 'TOAST分類', valueLabel: 'TOAST分類',
  empty: '5つとも選ぶと、病型と確度が出ます。',
  cite: 'TOAST分類（Stroke 1993;24:35-41）',
  items: [
    { id: 'clin', label: '症状', nc: true, opts: [
      ['皮', '皮質、脳幹、小脳の症状がある', '失語、半側空間無視、一部の手足に限った麻痺、脳幹や小脳の症状', '皮質・脳幹・小脳'],
      ['ラ', 'ラクナ症候群', '皮質の症状がなく、次のどれか。片麻痺だけ、半身の感覚障害だけ、片麻痺と感覚障害、失調性片麻痺、構音障害と手の不器用さ', 'ラクナ症候群'],
      ['他', 'どちらともいえない', '', 'どちらともいえない']] },
    { id: 'les', label: 'CTかMRIの病巣', nc: true, opts: [
      ['大', '皮質か小脳の梗塞、または1.5 cmを超える梗塞', '1.5 cmは、皮質下と脳幹の梗塞で測ります', '皮質・小脳か、1.5 cm超'],
      ['小', '皮質下か脳幹の、1.5 cm未満の梗塞', '', '1.5 cm未満'],
      ['無', '梗塞が見えない', '', '見えない']] },
    { id: 'ves', label: '病巣を養う動脈', nc: true, how: '動脈解離や血管炎による狭窄は「ない」にして、下の「ほかの原因」で選びます。', opts: [
      ['狭', '50%を超える狭窄か、閉塞がある', '動脈硬化によると考えられるもの', '狭窄か閉塞あり'],
      ['無', 'ない', '頚部と頭蓋内の動脈を調べた', 'なし'],
      ['未', '未検査', '評価が終わっていないときも、これを選びます', '未検査']] },
    { id: 'car', label: '心臓の塞栓源', nc: true, opts: [
      ['高', '高リスクの塞栓源がある', '心房細動、機械弁、左房・左心耳・左室の血栓、洞不全症候群、4週以内の心筋梗塞、拡張型心筋症、左室の無収縮、感染性心内膜炎、心房粘液腫', '高リスク'],
      ['中', '中リスクの塞栓源だけがある', 'PFO、心房中隔瘤、心房粗動、孤立性心房細動、心房細動のない僧帽弁狭窄、僧帽弁逸脱、僧帽弁輪石灰化、生体弁、左房のもやもやエコー、心不全、左室の低収縮、4週を過ぎ6か月未満の心筋梗塞、非感染性血栓性心内膜炎', '中リスクだけ'],
      ['無', 'ない', '心電図、モニター、心エコーで調べた', 'なし'],
      ['未', '未検査', '評価が終わっていないときも、これを選びます', '未検査']] },
    { id: 'oth', label: 'ほかの原因', nc: true, opts: [
      ['有', 'ある', '動脈硬化によらない血管の病気（動脈解離、血管炎など）、凝固が進みやすい状態、血液の病気', 'あり'],
      ['無', 'ない', '画像と血液検査で調べた', 'なし'],
      ['未', '未検査', '疑っていて、まだ確かめていないときも、これを選びます', '未検査']] }
  ],
  compute: function (C, R) {
    var o = { rows: [], warn: [] }, c = C.s('clin'), l = C.s('les'), v = C.s('ves'), h = C.s('car'), x = C.s('oth'), st = {}, cand = [], un = [], fit, k, i, B, m,
      N = { L: '大血管アテローム硬化', C: '心原性脳塞栓症', S: '小血管閉塞（ラクナ）', O: 'その他の原因' }, K = ['L', 'C', 'S', 'O'];
    if (v !== null) st.L = v === '狭' ? ['候補', '病巣を養う動脈に、50%を超える狭窄か閉塞があります。'] : v === '無' ? ['合わない', '動脈に、50%を超える狭窄も閉塞もありません。'] : ['未検査', '動脈を調べると決まります。'];
    if (h !== null) st.C = h === '高' ? ['候補', '高リスクの塞栓源があります。'] : h === '中' ? ['候補', '中リスクの塞栓源だけがあります。'] : h === '無' ? ['合わない', '心臓の塞栓源がありません。'] : ['未検査', '心臓を調べると決まります。'];
    if (c !== null && c !== 'ラ') st.S = ['合わない', 'ラクナ症候群ではありません。'];
    else if (l === '大') st.S = ['合わない', '梗塞が皮質か小脳にあるか、1.5 cmを超えています。'];
    else if (x === '有') st.S = ['合わない', 'ほかの原因があります。'];
    else if (c === 'ラ' && l !== null) st.S = ['候補', 'ラクナ症候群で、' + (l === '小' ? '梗塞は1.5 cm未満です。' : '梗塞は見えません。')];
    if (x !== null) st.O = x === '有' ? ['候補', '動脈硬化や心臓以外の原因があります。'] : x === '無' ? ['合わない', 'ほかの原因は見つかっていません。'] : ['未検査', '血管の画像と血液検査で確かめます。'];
    for (i = 0; i < 4; i++) { k = K[i]; if (st[k]) { if (st[k][0] === '候補') cand.push(k); o.rows.push([N[k], st[k][0], { tag: true, tone: st[k][0] === '候補' ? 2 : 0, note: st[k][1] }]); } }
    if (v === '未') un.push('動脈'); if (h === '未') un.push('心臓'); if (x === '未') un.push('ほかの原因');
    if (h === '中') o.warn.push('中リスクの塞栓源のうち、**持続性の心房粗動、孤立性心房細動、非感染性血栓性心内膜炎**などは、日本の手引きでは高リスクに入ります。下の表で確かめてください。');
    if (!R.done) return o;
    o.big = 't';
    if (cand.length > 1) {
      o.value = '分類不能'; o.dock = '分類不能'; B = ['2つ以上の原因', 2];
      for (i = 0, m = []; i < cand.length; i++) m.push(N[cand[i]]);
      o.mean = '**原因になりうるものが' + cand.length + 'つあり、1つに決められません。**' + m.join('と、') + 'です。\n病型には「分類不能」と書き、見つかった原因の名前もすべて残します。';
    } else if (!cand.length) {
      o.value = '分類不能'; o.dock = '分類不能';
      if (un.length) { B = ['検査が不十分', 2]; o.mean = '**まだ調べていないものがあるので、原因が決まりません。**「原因なし」とは違います。\n次に、未検査のもの（' + un.join('、') + '）を調べて、もう一度分類します。'; }
      else { B = ['検査をしても原因なし', 2]; o.mean = '**ひととおり調べても、原因が見つからない状態です。**\n' + (c === 'ラ' && l === '大' ? '穿通枝1本の領域の梗塞なら、塞栓とは限りません。\n' : '') + 'どの検査を、どこまで行ったか（心電図モニターの長さ、経食道心エコーの有無など）も残します。'; }
    } else {
      k = cand[0]; o.value = N[k]; o.dock = { L: '大血管', C: '心原性', S: '小血管', O: 'その他' }[k];
      fit = k === 'S' || k === 'O' || (c !== 'ラ' && l !== '小' && (c === '皮' || l === '大'));
      if (!fit) {
        B = ['確度は決められない', 2];
        o.mean = '**' + (k === 'L' ? '狭窄か閉塞' : '塞栓源') + 'はありますが、症状か病巣が、この病型の典型と合いません。**原著には、このときの確度の決めかたが書かれていません。\n' + (k === 'L' ? '狭窄か閉塞が、今回の病巣を養う動脈のものかを確かめます。' : '塞栓源が偶然見つかったものではないか、ほかの原因がないかを確かめます。');
      } else if (k === 'C' && h === '中') {
        B = ['possible', 1];
        o.mean = '**中リスクの塞栓源だけのときは、ほかに原因がなくても「possible」までです。**\n' + (un.length ? '未検査のもの（' + un.join('、') + '）が残っています。調べてから、もう一度分類します。' : '見つかった塞栓源の名前も残します。PFOのときは、RoPEスコアで関連の強さを見積もれます。');
      } else if (un.length) {
        B = ['possible', 1];
        o.mean = '**症状と画像はこの病型に合いますが、ほかの原因をまだ除けていません。**\n次に、未検査のもの（' + un.join('、') + '）を調べて、もう一度分類します。';
      } else {
        B = ['probable', 0];
        o.mean = '**' + (k === 'O' ? '原因が見つかり、動脈硬化による狭窄と心臓の塞栓源は除けています。' : '症状、画像、検査がこの病型に合い、ほかの原因は除けています。') + '**\n新しい検査結果が出たら、もう一度分類します。';
      }
    }
    o.band = { label: B[0], tone: B[1] };
    o.copy = {
      full: ['TOAST分類：' + o.value + '（' + B[0] + '）', '症状：' + C.t('clin'), '病巣：' + C.t('les'), '動脈：' + { '狭': '50%を超える狭窄か閉塞あり', '無': '50%を超える狭窄なし', '未': '未検査' }[v], '心臓の塞栓源：' + { '高': '高リスクあり', '中': '中リスクだけあり', '無': 'なし', '未': '未検査' }[h], 'ほかの原因：' + { '有': 'あり', '無': 'なし', '未': '未検査' }[x]],
      brief: 'TOAST ' + o.value + '（' + B[0] + '）'
    };
    return o;
  },
  ex: [
    [{ clin: '皮', les: '大', ves: '狭', car: '無', oth: '無' }, { v: '大血管アテローム硬化', band: 'probable', warn: '', rows: { '大血管アテローム硬化': '候補', '心原性脳塞栓症': '合わない', '小血管閉塞（ラクナ）': '合わない', 'その他の原因': '合わない' } }, '原著の定義'],
    [{ clin: '皮', les: '大', ves: '狭', car: '未', oth: '無' }, { v: '大血管アテローム硬化', band: 'possible', mean: '未検査のもの（心臓）' }, 'ほかの検査が済んでいなければpossible'],
    [{ clin: '皮', les: '大', ves: '無', car: '高', oth: '無' }, { v: '心原性脳塞栓症', band: 'probable' }],
    [{ clin: '皮', les: '大', ves: '無', car: '中', oth: '無' }, { v: '心原性脳塞栓症', band: 'possible', warn: '持続性の心房粗動', mean: '「possible」までです' }, '原著：中リスクだけで、ほかに原因がない'],
    [{ clin: '皮', les: '大', ves: '狭', car: '高', oth: '無' }, { v: '分類不能', band: '2つ以上の原因', mean: '大血管アテローム硬化と、心原性脳塞栓症です' }, '原著の例：心房細動と同じ側の狭窄'],
    [{ clin: 'ラ', les: '小', ves: '狭', car: '無', oth: '無' }, { v: '分類不能', band: '2つ以上の原因' }, '原著の例：ラクナ症候群と同じ側の頚動脈狭窄'],
    [{ clin: 'ラ', les: '小', ves: '無', car: '高', oth: '無' }, { v: '分類不能', band: '2つ以上の原因', brief: 'TOAST 分類不能（2つ以上の原因）' }, '原著の例：内包の小さい梗塞と左室血栓'],
    [{ clin: '皮', les: '大', ves: '狭', car: '中', oth: '無' }, { v: '分類不能', band: '2つ以上の原因' }, '原著の例：中リスクの塞栓源と、もう1つの原因'],
    [{ clin: 'ラ', les: '小', ves: '無', car: '無', oth: '無' }, { v: '小血管閉塞（ラクナ）', band: 'probable' }],
    [{ clin: 'ラ', les: '無', ves: '無', car: '未', oth: '無' }, { v: '小血管閉塞（ラクナ）', band: 'possible' }, '原著：CTやMRIが正常でもよい'],
    [{ clin: '他', les: '小', ves: '無', car: '無', oth: '無' }, { v: '分類不能', band: '検査をしても原因なし' }, '小さい梗塞でも、ラクナ症候群でなければ合わない'],
    [{ clin: 'ラ', les: '小', ves: '無', car: '無', oth: '有' }, { v: 'その他の原因', band: 'probable' }],
    [{ clin: '皮', les: '大', ves: '未', car: '未', oth: '有' }, { v: 'その他の原因', band: 'possible', mean: '未検査のもの（動脈、心臓）' }],
    [{ clin: '皮', les: '大', ves: '無', car: '無', oth: '無' }, { v: '分類不能', band: '検査をしても原因なし' }],
    [{ clin: 'ラ', les: '大', ves: '無', car: '無', oth: '無' }, { v: '分類不能', band: '検査をしても原因なし', mean: '穿通枝1本の領域の梗塞なら、塞栓とは限りません' }, 'ラクナ症候群で1.5 cm超の梗塞'],
    [{ clin: '皮', les: '大', ves: '無', car: '未', oth: '未' }, { v: '分類不能', band: '検査が不十分', mean: '未検査のもの（心臓、ほかの原因）' }],
    [{ clin: '皮', les: '小', ves: '狭', car: '無', oth: '無' }, { v: '大血管アテローム硬化', band: '確度は決められない' }, '表2で「合わない」所見が残るとき'],
    [{ ves: '狭' }, { v: '–', rows: { '大血管アテローム硬化': '候補' } }, '途中']
  ],
  about: [
    '脳梗塞を、原因によって5つの病型に分けます。1993年に、急性期の治療試験で患者を分けるために作られました[[1]]。',
    { cap: '病型と、決め手になる所見[[1]]', head: ['病型', '決め手'], rows: [
      ['大血管アテローム硬化', '病巣を養う動脈に、動脈硬化による50%を超える狭窄か閉塞がある。心臓の塞栓源がない'],
      ['心原性脳塞栓症', '心臓に塞栓源がある。動脈の狭窄がない'],
      ['小血管閉塞（ラクナ）', 'ラクナ症候群があり、梗塞は1.5 cm未満か、見えない。塞栓源も狭窄もない'],
      ['その他の原因', '動脈硬化によらない血管の病気、凝固や血液の異常などがある'],
      ['分類不能', '原因が2つ以上ある、調べても見つからない、検査が足りない、のどれか']
    ], stack: false },
    '確度は2段階です。症状、画像、検査が1つの病型に合い、ほかの原因を除けていれば**probable**です。症状と画像は合うが、ほかの検査が済んでいなければ**possible**です[[1]]。',
    '日本では、1990年のNINDS III分類に基づく臨床病型（アテローム血栓性脳梗塞、心原性脳塞栓症、ラクナ梗塞、その他）も使われます。TOAST分類は、基本3病型の診断基準を厳密にし、分類不能を分けたものです[[2]]。'
  ],
  tips: [
    ['分類不能の理由は、書いたほうがよいですか', '書きます。「原因が2つ以上」「調べても見つからない」「検査が足りない」では、次にすることが違うからです。原著も、この3つを分けています[[1]]。'],
    ['狭窄がちょうど50%のときは', '原著の定義は「50%を超える」ですが、同じ原著の例には「50%の狭窄」と書かれています[[1]]。日本のPFOの手引きは「50%以上」です[[2]]。どちらで判定したかを残します。'],
    ['梗塞がちょうど1.5 cmのときは', '原著は「1.5 cm未満」と「1.5 cmを超える」だけで、ちょうどの扱いを決めていません[[1]]。拡散強調画像を使った研究では、2 cm未満に変えたものがあります[[3]]。あとから作られたSSS-TOASTは、1.5-2.0 cm未満と幅を持たせています[[2]]。1.5 cmを超える皮質下梗塞でも、穿通枝1本の領域の梗塞なら塞栓とは限りません（日本の手引きも、PFOが関わる潜因性脳梗塞の条件から単一穿通枝領域の梗塞を除いています[[2]]）。'],
    ['深いところの小さい梗塞なら、小血管閉塞ですか', '梗塞の大きさだけでは決まりません。ラクナ症候群があり、皮質の症状がなく、塞栓源も狭窄もないことが条件です[[1]]。'],
    ['心房細動と、頚動脈の狭窄が両方あるときは', '「分類不能（2つ以上の原因）」です。どちらかに寄せません[[1]]。'],
    ['PFOだけが見つかったときは', 'PFOは中リスクの塞栓源です。ほかに原因がなければ「心原性脳塞栓症、possible」になります[[1]]。PFOがどれくらい関わっていそうかは、{{rope_score|RoPEスコア・PASCAL}}で見積もれます。'],
    ['疑っているが、確かめられていない原因は', '原著の研究では、出産の1週間以内に発症し、凝固の異常が疑われたが検査で示せなかった人を、分類不能にしています[[1]]。疑いだけでは「その他の原因」にしません。']
  ],
  read: [
    { cap: '所見と病型の合いかた（原著の表2をもとに作成）[[1]]', head: ['所見', '大血管', '心原性', '小血管', '他の\n原因'], rows: [
      ['皮質か小脳の症状', '+', '+', '-', '±'],
      ['ラクナ症候群', '-', '-', '+', '±'],
      ['1.5 cmを超える梗塞', '+', '+', '-', '±'],
      ['皮質下か脳幹の1.5 cm未満の梗塞', '-', '-', '±', '±'],
      ['頭蓋外の内頚動脈の狭窄', '+', '-', '-', '-'],
      ['心臓の塞栓源', '-', '+', '-', '-'],
      ['ほかの検査異常', '-', '-', '-', '+']
    ], stack: false },
    '「+」はその病型に合う所見、「-」は合わない所見、「±」はあってもなくてもよい所見です。',
    '**分類不能の割合は、検査の範囲で変わります。**拡散強調画像と原因の検査をそろえた韓国の2,702人では16.2%でした（大血管37.3%、小血管22.9%、心原性20.6%）[[3]]。タンザニアの130人では34.6%で、その6割は検査が足りないためでした[[4]]。',
    '**判定のそろいかた：**原著では、2人の医師が決まりを厳密に守って20人を分類し、19人で一致しました。2人とも、検査の結果を見て7人の診断を変えています[[1]]。ただし総説では、判定者間の一致は中等度とされています[[5]]。'
  ],
  extra: [
    ['塞栓源の扱いは、日本の手引きと違う', [
      '日本のPFO閉鎖術の手引き（2023年）にも、高リスクの塞栓源の一覧があります。TOASTより新しく、心不全などの基準が数字で決まっています[[2]]。',
      { cap: 'TOASTと日本の手引きの主な違い[[1,2]]', head: ['塞栓源', 'TOAST', '日本の手引き'], rows: [
        ['孤立性心房細動', '中リスク', '高リスク（心房細動として）'],
        ['心房粗動', '中リスク', '高リスク（持続性）'],
        ['心房細動のない僧帽弁狭窄', '中リスク', '高リスク（リウマチ性）'],
        ['非感染性血栓性心内膜炎', '中リスク', '高リスク'],
        ['心不全', '中リスク', '高リスク（駆出率30%未満）'],
        ['心筋梗塞', '4週以内は高リスク、6か月未満は中リスク', '1か月以内は高リスク。古くても駆出率28%未満なら高リスク'],
        ['左室の無収縮', '高リスク', '記載なし'],
        ['リウマチ性大動脈弁疾患', '記載なし', '高リスク'],
        ['乳頭状線維弾性腫', '記載なし', '高リスク']
      ] },
      '孤立性心房細動は、調べても心臓の病気が見つからない心房細動をさす、昔からの呼び名です。文献ごとに定義が違い、この言葉を使わないよう勧める意見もあります[[7]]。'
    ]]
  ],
  notes: [
    '症状と画像だけで決めず、検査の結果がそろうたびに分類し直します。',
    '原因を分けるための分類で、重症度や治療の適応を示すものではありません。重症度は{{nihss_score|NIHSS}}で記録します。',
    '脳出血とくも膜下出血には使いません。',
    '**古い分類です。**検査の進歩に合わせて、SSS-TOAST（2005年）やCCS（2007年）が作られました[[5]]。TOASTは分類不能が増えやすい、という欠点も指摘されています[[2]]。論文や登録で使うときは、どの版で、どの基準を使ったかを書きます。'
  ],
  next: [['rope_score', 'PFOが見つかったとき'], ['cha2ds2vasc_score', '心房細動があるとき'], ['nihss_score', '重症度を記録する']],
  related: ['abcd2_calculator', 'fazekas_calculator', 'mrs_score'],
  refs: [
    ['Adams HP Jr, et al. Stroke. 1993;24:35-41', 'https://doi.org/10.1161/01.str.24.1.35', 'TOAST分類の原著。5つの病型の定義、所見の表、塞栓源の表、確度の決めかた、2人の判定の一致'],
    ['日本脳卒中学会、日本循環器学会、日本心血管インターベンション治療学会. 潜因性脳梗塞に対する経皮的卵円孔開存閉鎖術の手引き 第2版. 2023年6月', 'https://www.jsts.gr.jp/img/tebiki_seninsei_noukousoku_ver4_202306.pdf', '高リスクの塞栓源の一覧（表3）、50%以上の狭窄、TOASTとSSS-TOASTの違い'],
    ['Chung JW, et al. J Am Heart Assoc. 2014;3:e001119', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4310410/', '韓国の2,702人での病型の割合。小血管閉塞を2 cm未満とした例'],
    ['Mohammed M, et al. Front Stroke. 2025', 'https://doi.org/10.3389/fstro.2025.1598711', 'タンザニアの130人での、分類不能の割合と理由'],
    ['Tan BYQ, et al. Singapore Med J. 2026;67:138-148', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13132559/', '原因の分類の移り変わり（SSS-TOAST、CCS）と、判定の一致'],
    ['Caso V, et al. Vasc Health Risk Manag. 2007;3:749-754', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2291319/', 'ラクナ症候群の5つの型、「その他の原因」に入る病気の例'],
    ['Wyse DG, et al. J Am Coll Cardiol. 2014;63:1715-1723', 'https://pubmed.ncbi.nlm.nih.gov/24530673/', '孤立性心房細動という言葉の意味と問題点（抄録）']
  ],
  checked: '2026-12-25'
};

/* ───────── rt-PA 適応と投与量 ───────── */
const RT_YN = [[0, 'なし'], [1, 'あり']];
const rtq = (id, short, label, how) => Object.assign({ id, short, label, yn: true, nc: true, nopt: true, nosheet: true, opts: RT_YN }, how ? { how } : {});
/* 作例の土台：発症2時間10分、70歳、60 kg、適応外・慎重投与の項目なし */
const RT0 = Object.assign({ t_on: 'k', hh: 2, mm: 10, age: 70, wt: 60, sbp: 160, dbp: 90, glu: 110, pltn: 20, nihss: 10, ac: 'n', ap: 0, defib: 0, ab: 'n' },
  ...['ich0', 'inf', 'trau', 'gib', 'surg', 'alg', 'sah', 'dis', 'bleed', 'liver', 'panc', 'ie', 'eic', 'shift', 'mild', 'seiz', 'biop', 'deliv', 'prot', 'anv', 'moya', 'taa', 'ulcer', 'tb', 'eye', 'mens', 'renal', 'dmx'].map(k => ({ [k]: 0 })));
const rt = o => Object.assign({}, RT0, o);
/* 0.6 mg/kg = 34.8万IU/kg = 0.58 mL/kg（60万IU/mL）。上限は60 mg = 3,480万IU = 58 mL。mLは指針の換算表（表12）と同じ丸め方。画面の計算と、下の早見表の両方で使う */
const rtDose = function (w) {
  var q = Math.min(w, 100), t = w >= 100 ? 580 : Math.round(Math.round(w * 580) / 100), b = Math.floor((t + 5) / 10), U = Math.round(34.8 * q), B = Math.round(3.48 * q);
  return { t: t / 10, b: b / 10, r: (t - b) / 10, U: U, B: B, S: U - B, g: Math.round(6 * q) / 10 };
};
const rtRow = w => { const d = rtDose(w); return [w === 100 ? '100以上' : String(w), String(d.U).replace(/\B(?=(\d{3})+$)/g, ','), d.t.toFixed(1), d.b.toFixed(1), d.r.toFixed(1)]; };
const rtpa = {
  slug: 'rtpa_checklist', aboutTitle: 'このチェックでわかること', tipsTitle: '判定で迷いやすいところ', name: 'rt-PA 適応と投与量', sub: 'アルテプラーゼ静注療法', g: 0, type: 'calc',
  kw: 'rt-PA rtPA t-PA tPA アルテプラーゼ グルトパ アクチバシン 血栓溶解療法 脳梗塞 超急性期 適応外 禁忌 慎重投与 チェックリスト 投与量 4.5時間 DWI FLAIR ミスマッチ',
  desc: '脳梗塞のアルテプラーゼ静注療法（rt-PA）の前に確かめる項目を、日本脳卒中学会の指針のチェックリストに沿って並べました。時間、血圧、血糖、血小板数、NIHSSは値から判定し、適応外、慎重投与、未確認を名前で分けて示します。体重から、総量、急速投与、1時間の点滴の量も計算します。',
  lead: '時間と数値を入れると、しきい値と比べます。**まだ確かめていない項目は、名前で残ります。**',
  meta: '指針のチェックリスト・電子添文の禁忌・体重から投与量', dock: 'rt-PA', copyName: 'rt-PA静注療法の確認', valueLabel: '確認の結果',
  empty: '分かっている値から入れてください。体重を入れると、投与量が出ます。',
  cite: '日本脳卒中学会 rt-PA静注療法 適正治療指針 第三版（2023年9月追補）、アルテプラーゼ電子添文（2026年11月改訂）',
  items: [
    { g: '発症からの時間', id: 't_on', label: '発症した時刻', seg: true, how: '起きたときに気づいた、誰も見ていなかった、などのときは「分からない」です。', opts: [['k', '分かる'], ['u', '分からない']] },
    { id: 'r_on', label: '発症から、投与を始めるまで', how: '発症した時刻が分からないときは、**最後に元気だったと分かる時刻**から数えます。今ではなく、投与を始める見込みの時刻までです。', f: [
      { id: 'hh', label: '発症からの時間', unit: '時間', min: 0, max: 99, int: true },
      { id: 'mm', label: '発症からの分', unit: '分', min: 0, max: 59, int: true }] },
    { id: 'r_fd', label: '発見から、投与を始めるまで', how: '症状に気づいた時刻から数えます。', show: function (C) { return C.late(); }, f: [
      { id: 'fh', label: '発見からの時間', unit: '時間', min: 0, max: 99, int: true },
      { id: 'fm', label: '発見からの分', unit: '分', min: 0, max: 59, int: true }] },
    { id: 'mis', label: 'DWI/FLAIRミスマッチ', seg: true, wide: true, how: '拡散強調画像では白く、FLAIRでははっきりしない梗塞です。', show: function (C) { return C.late(); }, opts: [['y', 'あり'], ['n', 'なし'], ['q', '未評価']] },
    { g: '測った値', id: 'r_pt', f: [
      { id: 'age', key: 'age', label: '年齢', unit: '歳', min: 18, max: 110, int: true },
      { id: 'wt', key: 'wt', label: '体重', unit: 'kg', min: 20, max: 250 }] },
    { id: 'r_bp', label: '血圧', how: '下げる治療をしたときは、そのあとの値を入れます。', f: [
      { id: 'sbp', key: 'sbp', label: '収縮期血圧', unit: 'mmHg', min: 30, max: 300, int: true },
      { id: 'dbp', key: 'dbp', label: '拡張期血圧', unit: 'mmHg', min: 10, max: 200, int: true }] },
    { id: 'r_lab', label: '血糖と血小板数', how: '投与の前に、必ず測ります。血糖を直したときは、そのあとの値を入れます。', f: [
      { id: 'glu', key: 'glu', label: '血糖', unit: 'mg/dL', min: 5, max: 2000 },
      { id: 'pltn', key: 'plt', label: '血小板数', units: [['万/µL', 1], ['×10³/µL', 0.1]], min: 0, max: 300 }] },
    { id: 'r_nih', f: [{ id: 'nihss', key: 'nihss', label: 'NIHSSの合計', unit: '点', min: 0, max: 42, int: true }] },
    { g: '使っている薬', id: 'ac', label: '抗凝固薬', seg: true, v: true, how: '抗Xa薬は、アピキサバン、エドキサバン、リバーロキサバンです。', opts: [['n', '使っていない'], ['w', 'ワルファリン'], ['x', '抗Xa薬'], ['t', 'ダビガトラン'], ['h', 'ヘパリンなどの注射薬'], ['c', '使っていないが、凝固の異常がある']] },
    Object.assign(rtq('idar', 'イダルシズマブでの中和', 'イダルシズマブでの中和'), { show: function (C) { return C.s('ac') === 't'; } }),
    { id: 'dt', short: '最後の服用からの時間', label: '最後の服用から', seg: true, wide: true, show: function (C) { var a = C.s('ac'); return a === 'x' || (a === 't' && !C.yes('idar')); }, opts: [['4', '4時間以内'], ['5', '4時間を過ぎた'], ['q', '分からない']] },
    { id: 'r_inr', show: function (C) { var a = C.s('ac'); return a === 'w' || a === 'x' || a === 'c'; }, f: [{ id: 'inr', label: 'PT-INR', min: 0.5, max: 20, help: '1.7を超えると、適応外です。' }] },
    { id: 'r_aptt', show: function (C) { var a = C.s('ac'); return a === 'x' || a === 'h' || a === 'c' || (a === 't' && !C.yes('idar')); }, f: [{ id: 'aptt', label: 'aPTT', unit: '秒', min: 10, max: 400, help: '前の値の1.5倍を超えると適応外です。ここでは、目安の40秒と比べます。' }] },
    rtq('ap', '抗血小板薬・血栓溶解薬の使用', '抗血小板薬、ほかの血栓溶解薬'),
    rtq('defib', 'デフィブロチドの使用', 'デフィブロチド', '電子添文で併用禁忌です。'),
    { id: 'ab', label: '抗アミロイド抗体（レカネマブなど）', short: '抗アミロイド抗体', seg: true, v: true, how: 'アルツハイマー病の点滴の薬です。使っている（または不明の）ときはMRIでARIAがないかをみます。MRIを実施できない場合は除外です。', opts: [['n', '使っていない'], ['m', '使っていて、MRIでARIAなし'], ['a', '使っていて、ARIAあり'], ['x', '使っている（または不明）が、MRIを実施できない'], ['u', '使っているか、ARIAがあるかが分からない']] },
    Object.assign({ g: '適応外にあたる項目' }, rtq('ich0', '頭蓋内出血の既往', '頭蓋内出血の既往', '外傷によるものを除きます。')),
    { id: 'inf', label: '脳梗塞の既往', seg: true, how: '短い時間で症状が消えたものは含めません。1か月以内は適応外、1か月以上前（とくに糖尿病合併例）は指針で慎重投与、3か月以内は電子添文で禁忌です。', opts: [[0, 'なし'], [1, '1か月以内'], [2, '1-3か月'], [3, '3か月超']] },
    rtq('trau', '3か月以内の頭部・脊髄の重い外傷か手術', '3か月以内の、頭部か脊髄の重い外傷か手術'),
    rtq('gib', '21日以内の消化管・尿路出血', '21日以内の、消化管か尿路の出血'),
    rtq('surg', '14日以内の大手術・頭部以外の重い外傷', '14日以内の、大手術か頭部以外の重い外傷'),
    rtq('alg', 'アルテプラーゼの過敏症', 'アルテプラーゼの過敏症'),
    rtq('sah', 'くも膜下出血の疑い', 'くも膜下出血の疑い'),
    rtq('dis', '急性大動脈解離', '急性大動脈解離', '胸や背中を痛がらない人もいます。血圧の左右差と、胸部X線、頚部エコー、胸部CTのどれかで確かめます。'),
    rtq('bleed', '出血の合併', '今ある出血', '頭蓋内、消化管、尿路、後腹膜、喀血'),
    rtq('liver', '重い肝障害', '重い肝障害'),
    rtq('panc', '急性膵炎', '急性膵炎'),
    rtq('ie', '感染性心内膜炎', '感染性心内膜炎', '診断が確定しているもの'),
    rtq('eic', '広い範囲の早期虚血性変化', '広い範囲の早期虚血性変化', 'CTかMRIでみます。点数の決まりはありません。'),
    rtq('shift', '正中構造の偏位', '正中構造の偏位（圧排所見）'),
    Object.assign({ g: '慎重投与にあたる項目' }, rtq('mild', '軽症・急速な軽症化', '軽症、または急速に良くなっている')),
    { id: 'seiz', label: '発症時のけいれん', seg: true, wide: true, how: '電子添文では禁忌です。指針は、病歴などからてんかんが考えられるときを適応外とします。', opts: [[0, 'なし'], [1, 'あり'], [2, 'てんかんが疑わしい']] },
    rtq('biop', '10日以内の生検・外傷', '10日以内の、生検か外傷'),
    rtq('deliv', '10日以内の分娩・流早産', '10日以内の、分娩か流産・早産'),
    rtq('prot', '蛋白製剤のアレルギー', '蛋白製剤のアレルギー'),
    rtq('anv', '脳動脈瘤・頭蓋内腫瘍・脳動静脈奇形', '脳動脈瘤、頭蓋内腫瘍、脳動静脈奇形', '電子添文では禁忌です。'),
    rtq('moya', 'もやもや病', 'もやもや病'),
    rtq('taa', '胸部大動脈瘤', '胸部大動脈瘤'),
    rtq('ulcer', '消化管潰瘍・憩室炎・大腸炎', '消化管潰瘍、憩室炎、大腸炎'),
    rtq('tb', '活動性結核', '活動性結核'),
    rtq('eye', '出血性の網膜症・眼症', '糖尿病性出血性網膜症、出血性眼症'),
    rtq('mens', '月経中', '月経中'),
    rtq('renal', '重い腎障害', '重い腎障害'),
    rtq('dmx', 'コントロール不良の糖尿病', 'コントロール不良の糖尿病')
  ],
  fill: { label: '残りをすべて「なし」にする', score: 0, only: ['ap', 'defib', 'ich0', 'inf', 'trau', 'gib', 'surg', 'alg', 'sah', 'dis', 'bleed', 'liver', 'panc', 'ie', 'eic', 'shift', 'mild', 'seiz', 'biop', 'deliv', 'prot', 'anv', 'moya', 'taa', 'ulcer', 'tb', 'eye', 'mens', 'renal', 'dmx'], done: '残りを「なし」にしました。確かめていない項目は、選び直してください。' },
  fn: {
    T: function () { var h = this.n('hh'), m = this.n('mm'); return h === null || m === null ? null : h * 60 + m; },
    late: function () { var t = this.T(); return this.s('t_on') === 'u' && t !== null && t > 270; },
    F: function () { var h = this.n('fh'), m = this.n('fm'); return !this.late() || h === null || m === null ? null : h * 60 + m; },
    hm: function (x) { var h = Math.floor(x / 60), m = x % 60; return (h ? h + '時間' : '') + (m || !h ? m + '分' : ''); },
    com: function (x) { return String(x).replace(/\B(?=(\d{3})+$)/g, ','); },
    cut: function (a, n) { return a.slice(0, n).join('、') + (a.length > n ? '、ほか' + (a.length - n) + '項目' : ''); },
    nm: function (id) { var a = window.SCALE.items, i; for (i = 0; i < a.length; i++) if (a[i].id === id) return a[i].short || a[i].label; return id; },
    dose: rtDose
  },
  compute: function (C, R) {
    var X = [], K = [], Y = [], E = [], W = [], rows = [], I = [], T = C.T(), F = C.F(), on = C.s('t_on'), mi = C.s('mis'), left = null,
      ag = C.n('age'), w = C.n('wt'), sb = C.n('sbp'), db = C.n('dbp'), gl = C.n('glu'), pl = C.n('pltn'), ni = C.n('nihss'),
      ac = C.s('ac'), dt = C.s('dt'), ab = C.s('ab'), inf = C.s('inf'), sz = C.s('seiz'),
      inr = ac === 'w' || ac === 'x' || ac === 'c' ? C.n('inr') : null,
      ap = ac === 'x' || ac === 'h' || ac === 'c' || (ac === 't' && !C.yes('idar')) ? C.n('aptt') : null, Q, v, d, no, l;
    if (!R.any) return { rows: rows, warn: W };
    /* 時間 */
    var hh0 = C.n('hh'), mm0 = C.n('mm');
    if (T !== null) {
      I.push((on === 'u' ? '最終健常' : '発症') + 'から' + C.hm(T));
      if (T <= 270) left = 270 - T;
      else if (on === 'k') X.push('発症から' + C.hm(T) + '（4.5時間超）');
      else if (on === 'u') {
        if (F !== null) { I.push('発見から' + C.hm(F)); if (F > 270) X.push('発見から' + C.hm(F) + '（4.5時間超）'); else left = 270 - F; }
        if (mi === 'n') X.push('DWI/FLAIRミスマッチなし');
        if (mi === 'q') X.push('DWI/FLAIRミスマッチが未評価');
        if (mi === 'y' && (F === null || F <= 270)) Y.push('発症時刻が不明で、DWI/FLAIRミスマッチあり');
        if (F !== null && F > T) W.push('発見からの時間が、最後に元気だった時刻からの時間より長くなっています。**入力を確かめてください。**');
      }
    } else if (hh0 !== null && mm0 === null) {
      if (hh0 >= 5 && on === 'k') { I.push('発症から' + hh0 + '時間以上（分未入力）'); X.push('発症から' + hh0 + '時間以上（4.5時間超）'); }
      else if (hh0 >= 5 && on === 'u') W.push('最終健常から' + hh0 + '時間以上が入力されています。分（ちょうどなら 0）を入れると、発見からの時間とDWI/FLAIRミスマッチの確認欄が開きます。');
      else W.push('発症からの「分」が未入力です（ちょうどなら 0 を入れてください）。');
    }
    /* 測った値 */
    if (ag !== null) { I.push(ag + '歳'); if (ag >= 81) Y.push(ag + '歳（81歳以上）'); else if (ag >= 75) Y.push(ag + '歳（電子添文は75歳以上）'); }
    if (w !== null) I.push(w + ' kg');
    if (sb !== null || db !== null) I.push('血圧 ' + (sb === null ? '–' : sb) + '/' + (db === null ? '–' : db) + ' mmHg');
    if (sb !== null && sb >= 185) X.push('収縮期血圧 ' + sb + ' mmHg（185以上）');
    if (db !== null && db >= 110) X.push('拡張期血圧 ' + db + ' mmHg（110以上）');
    if ((sb !== null && sb >= 185) || (db !== null && db >= 110)) W.push('血圧は、下げる治療をしたあとの値で決めます。185/110 mmHg未満を保てなければ、投与は勧められません。');
    if (gl !== null) {
      I.push('血糖 ' + gl + ' mg/dL');
      if (gl < 50 || gl > 400) { X.push('血糖 ' + gl + ' mg/dL（' + (gl < 50 ? '50未満' : '400超') + '）'); W.push('血糖は、直したあとの値で決めます。直しても症状が続き、脳梗塞と診断できれば、適応外とはされません。'); }
    }
    if (pl !== null) { pl = C.round(pl, 2); I.push('血小板数 ' + pl + '万/µL'); if (pl <= 10) X.push('血小板数 ' + pl + '万/µL（10万以下）'); }
    else if (gl !== null) W.push('血小板数は、肝硬変や血液の病気の病歴がなければ、結果が出る前に始めてよいとされています。10万/µL以下と分かったら、すみやかに中止します。');
    if (ni !== null) {
      I.push('NIHSS ' + ni + '点');
      if (ni >= 26) Y.push('NIHSS ' + ni + '点（26点以上）'); else if (ni >= 23) Y.push('NIHSS ' + ni + '点（電子添文は23点以上）');
      if (ni <= 5 && C.s('mild') === 0) W.push('NIHSSは' + ni + '点です。指針に、軽症の点数の決まりはありません。**「軽症」に当たらないかを、もう一度確かめてください。**');
    }
    /* 薬 */
    if (ac === 'w') Y.push('ワルファリンの使用');
    if (ac === 'h') Y.push('ヘパリンなどの使用');
    if (ac === 'x' || ac === 't') {
      l = ac === 'x' ? '抗Xa薬' : 'ダビガトラン';
      if (C.yes('idar')) { Y.push('ダビガトランの使用（イダルシズマブで中和後）'); W.push('中和したあとに始めるときは、投与の開始直後に採血します。aPTTが正常になっていなければ、アルテプラーゼをすみやかに中止します。'); }
      else if (dt === '4') X.push(l + 'の最後の服用から4時間以内');
      else { Y.push(l + 'の使用'); if (dt === 'q') E.push(l + 'の最後の服用時刻'); }
    }
    if (inr !== null) { I.push('PT-INR ' + inr); if (inr > 1.7) X.push('PT-INR ' + inr + '（1.7超）'); }
    if (ap !== null) { I.push('aPTT ' + ap + '秒'); if (ap > 40) X.push('aPTT ' + ap + '秒（目安の40秒超）'); }
    if (C.yes('ap')) Y.push(C.nm('ap'));
    if (C.yes('defib')) K.push(C.nm('defib'));
    if (ab === 'a') X.push('抗アミロイド抗体の使用中で、ARIAあり');
    if (ab === 'x') X.push('抗アミロイド抗体使用中（または不明）でMRIを実施できない');
    if (ab === 'u') { E.push('抗アミロイド抗体の使用とARIA'); W.push('抗アミロイド抗体を使っているか不明な場合は、MRI（T2*強調・SWI・FLAIR）でARIAを確認します。**MRIを実施できない場合は除外**です。機械的血栓回収療法の適応があり速やかに行える場合は、血栓回収を優先的に考慮します（2023年9月追補 図4）。'); }
    /* 病歴と所見 */
    if (inf === 1) X.push('1か月以内の脳梗塞');
    if (inf === 2) { K.push('3か月以内の脳梗塞'); Y.push('1-3か月前の脳梗塞（とくに糖尿病合併例）'); }
    if (inf === 3) Y.push('脳梗塞の既往（3か月より前、とくに糖尿病合併例）');
    if (sz === 1) { K.push('発症時のけいれん'); Y.push('発症時のけいれん'); }
    if (sz === 2) X.push('てんかんが疑わしい、発症時のけいれん');
    if (C.yes('anv')) { K.push(C.nm('anv')); Y.push(C.nm('anv')); }
    ['ich0', 'trau', 'gib', 'surg', 'alg', 'sah', 'dis', 'bleed', 'liver', 'panc', 'ie', 'eic', 'shift'].forEach(function (i) { if (C.yes(i)) X.push(C.nm(i)); });
    ['mild', 'biop', 'deliv', 'prot', 'moya', 'taa', 'ulcer', 'tb', 'eye', 'mens', 'renal', 'dmx'].forEach(function (i) { if (C.yes(i)) Y.push(C.nm(i)); });
    if (ab === 'm') { W.push('抗アミロイド抗体を使っている患者で、機械的血栓回収療法の適応があり速やかに行える場合は、**機械的血栓回収療法を優先的に考慮**します（2023年9月追補 図4）。'); if (Y.length || K.length) W.push('抗アミロイド抗体を使っている人への投与は、ARIAがないことに加えて、**ほかの慎重投与の項目がないとき**に限られます。ほかにも当てはまる項目があります。'); Y.push('抗アミロイド抗体の使用中（ARIAなし）'); }
    Q = R.missS.concat(E);
    /* 結果 */
    v = X.length ? ['適応外に当たる項目あり', X.length + '項目', 4, '適応外あり', '指針は、**1つでも当てはまれば行わない**よう勧めています。', X]
      : K.length ? ['電子添文で禁忌の項目あり', K.length + '項目', 4, '添文で禁忌', C.yes('defib') && K.length === 1 ? '電子添文では併用禁忌です。指針のチェックリストに記載はありませんが、投与を避けます。' : '電子添文では禁忌、指針のチェックリストでは慎重投与です。**両方を読んで、担当医が判断します（行うときは十分な説明と同意が必要）。**', K]
      : Q.length ? ['未確認の項目あり', '残り' + Q.length + '項目', 2, '未確認あり', '残りを確かめるまで、結論は出せません。', E]
      : Y.length ? ['慎重投与に当たる項目あり', Y.length + '項目', 3, '慎重投与あり', '担当医が**利益のほうが大きいと判断し、十分に説明して同意を得たとき**に限られます。', Y]
      : ['当てはまる項目なし', 'すべて確認済み', 0, '該当なし', '適応外にも慎重投与にも当てはまりません。**投与してよいという判定ではありません。**症状の経過と画像をみて、担当医が決めます。', []];
    l = Q.length ? '確認した範囲ではなし' : 'なし';
    rows.push(['適応外', X.length ? X.length + '項目' : l, { tag: true, tone: X.length ? 4 : 0, note: X.join('、') }]);
    if (K.length) rows.push(['電子添文で禁忌', K.length + '項目', { tag: true, tone: 4, note: K.join('、') }]);
    rows.push(['慎重投与', Y.length ? Y.length + '項目' : l, { tag: true, tone: Y.length ? 3 : 0, note: Y.join('、') }]);
    if (Q.length) rows.push(['未確認', Q.length + '項目', { tag: true, tone: 2, note: C.cut(Q, 6) }]);
    if (left !== null) rows.push(['4.5時間までの余裕', C.hm(left), { note: C.late() ? '発見からの時間で数えています。' : '' }]);
    no = X.length ? '適応外に当たる項目' : C.yes('defib') ? '併用禁忌の薬' : '';
    if (w !== null && no) rows.push(['投与量', '–', { note: no + 'があるため、出していません。体重別の表は、下の説明にあります。' }]);
    if (w !== null && !no) {
      d = C.dose(w);
      rows.push(['総量', d.t.toFixed(1) + ' mL', { lg: true, note: C.com(d.U) + '万IU（' + d.g + ' mg）' + (w >= 100 ? '。100 kg以上は、上限のこの量です。' : w < 40 ? '。指針の換算表は40 kgからです。' : '') }]);
      rows.push(['急速投与（1-2分）', d.b.toFixed(1) + ' mL', { lg: true, note: d.B + '万IU' }]);
      rows.push(['残りを1時間で', d.r.toFixed(1) + ' mL', { lg: true, note: C.com(d.S) + '万IU' }]);
      if (w >= 40) rows.push(['溶かす量', d.t <= 30 ? '30 mL' : d.t <= 40 ? '40 mL' : d.t <= 50 ? '50 mL' : '60 mL', { note: (d.t <= 30 ? '600万IU 3瓶、または1,200万IU 1瓶と600万IU 1瓶' : d.t <= 40 ? '2,400万IU 1瓶、または1,200万IU 2瓶' : d.t <= 50 ? '2,400万IU 1瓶と600万IU 1瓶、または1,200万IU 2瓶と600万IU 1瓶' : '2,400万IU 1瓶と1,200万IU 1瓶、または2,400万IU 1瓶と600万IU 2瓶') + '。添付の溶解液で、60万IU/mLにします。' }]);
    }
    return {
      value: v[0], big: 't', valueLabel: '確認の結果', mean: v[4], dock: v[3], rows: rows, warn: W,
      band: v[0] === '未確認の項目あり' && R.miss.length ? null : { label: v[1], tone: v[2] },
      copy: {
        full: ['rt-PA静注療法の確認：' + v[0], '適応外：' + (X.length ? X.join('、') : l), K.length ? '電子添文で禁忌：' + K.join('、') : '', '慎重投与：' + (Y.length ? Y.join('、') : l), Q.length ? '未確認：' + C.cut(Q, 12) : '',
          I.length ? '値：' + I.join('、') : '',
          d ? 'アルテプラーゼ（0.6 mg/kg、60万IU/mL）：総量 ' + d.t.toFixed(1) + ' mL（' + C.com(d.U) + '万IU）、急速 ' + d.b.toFixed(1) + ' mL（' + d.B + '万IU）、残り ' + d.r.toFixed(1) + ' mL（' + C.com(d.S) + '万IU）を1時間で' : ''],
        brief: 'rt-PA確認：' + v[0] + (v[5].length ? '（' + C.cut(v[5], 3) + '）' : '') + (Q.length && v[5] !== E ? '、未確認' + Q.length + '項目' : '') + (d ? '、' + w + ' kg 総量' + d.t.toFixed(1) + ' mL（急速' + d.b.toFixed(1) + '、1時間' + d.r.toFixed(1) + '）' : ''),
        miss: false
      }
    };
  },
  ex: [
    [rt({}), { v: '当てはまる項目なし', band: 'すべて確認済み', warn: '', rows: { '適応外': 'なし', '慎重投与': 'なし', '4.5時間までの余裕': '2時間20分', '総量': '34.8 mL', '急速投与（1-2分）': '3.5 mL', '残りを1時間で': '31.3 mL', '溶かす量': '40 mL' },
      full: ['適応外：なし', '慎重投与：なし', '発症から2時間10分、70歳、60 kg、血圧 160/90 mmHg、血糖 110 mg/dL、血小板数 20万/µL、NIHSS 10点', '総量 34.8 mL（2,088万IU）、急速 3.5 mL（209万IU）、残り 31.3 mL（1,879万IU）を1時間で'], brief: 'rt-PA確認：当てはまる項目なし、60 kg 総量34.8 mL（急速3.5、1時間31.3）' }, '適応外も慎重投与もない例。60 kgの量は指針の換算表'],
    [rt({ hh: 4, mm: 30 }), { v: '当てはまる項目なし', rows: { '4.5時間までの余裕': '0分' } }, 'ちょうど4.5時間'],
    [rt({ hh: 4, mm: 31 }), { v: '適応外に当たる項目あり', band: '1項目', rows: { '適応外': '1項目', '投与量': '–' }, full: '適応外：発症から4時間31分（4.5時間超）' }, '4.5時間を1分過ぎた例。投与量は出さない'],
    [rt({ hh: 5, mm: '' }), { v: '適応外に当たる項目あり', rows: { '適応外': '1項目', '投与量': '–' }, full: '適応外：発症から5時間以上（4.5時間超）' }, '分が未入力でも5時間以上なら適応外'],
    [rt({ t_on: 'u', hh: 8, mm: 0, fh: 2, fm: 0, mis: 'y' }), { v: '慎重投与に当たる項目あり', band: '1項目', mean: '同意を得たとき', rows: { '4.5時間までの余裕': '2時間30分' }, full: ['慎重投与：発症時刻が不明で、DWI/FLAIRミスマッチあり', '最終健常から8時間、発見から2時間'] }, '時刻不明でミスマッチあり'],
    [rt({ t_on: 'u', hh: 8, mm: 0, fh: 2, fm: 0, mis: 'n' }), { v: '適応外に当たる項目あり', full: '適応外：DWI/FLAIRミスマッチなし' }, '時刻不明でミスマッチなし'],
    [rt({ t_on: 'u', hh: 8, mm: 0, fh: 2, fm: 0, mis: 'q' }), { v: '適応外に当たる項目あり', full: '適応外：DWI/FLAIRミスマッチが未評価' }, '時刻不明でミスマッチを調べていない'],
    [rt({ t_on: 'u', hh: 8, mm: 0, fh: 4, fm: 31, mis: 'y' }), { v: '適応外に当たる項目あり', band: '1項目', full: '適応外：発見から4時間31分（4.5時間超）' }, '発見からも4.5時間を過ぎた例'],
    [rt({ t_on: 'u', hh: 5, mm: 0, fh: 6, fm: 0, mis: 'y' }), { warn: '入力を確かめてください' }, '発見からの時間のほうが長い、つじつまの合わない入力'],
    [rt({ t_on: 'u', hh: 4, mm: 30 }), { v: '当てはまる項目なし', rows: { '4.5時間までの余裕': '0分' } }, '時刻不明でも、最後に元気だった時刻から4.5時間以内'],
    [rt({ sbp: 184, dbp: 109 }), { v: '当てはまる項目なし', warn: '' }, '血圧の境目（下）'],
    [rt({ sbp: 185 }), { v: '適応外に当たる項目あり', warn: '下げる治療をしたあとの値', full: '収縮期血圧 185 mmHg（185以上）' }, '収縮期血圧の境目'],
    [rt({ dbp: 110 }), { v: '適応外に当たる項目あり', full: '拡張期血圧 110 mmHg（110以上）' }, '拡張期血圧の境目'],
    [rt({ glu: 49 }), { v: '適応外に当たる項目あり', warn: '直したあとの値', full: '血糖 49 mg/dL（50未満）' }, '血糖の境目（低い側）'],
    [rt({ glu: 50 }), { v: '当てはまる項目なし' }, '血糖50は適応外でない'],
    [rt({ glu: 400 }), { v: '当てはまる項目なし' }, '血糖400は適応外でない'],
    [rt({ glu: 401 }), { v: '適応外に当たる項目あり', full: '血糖 401 mg/dL（400超）' }, '血糖の境目（高い側）'],
    [rt({ pltn: 10 }), { v: '適応外に当たる項目あり', full: '血小板数 10万/µL（10万以下）' }, '血小板数の境目'],
    [rt({ pltn: 10.1 }), { v: '当てはまる項目なし' }, '血小板数10.1万'],
    [rt({ pltn: 100, pltn_u: 1 }), { v: '適応外に当たる項目あり', full: '血小板数 10万/µL（10万以下）' }, '別の単位（100 ×10³/µL）'],
    [rt({ pltn: '' }), { v: '未確認の項目あり', band: '', mean: '結論は出せません', warn: '結果が出る前に始めてよい', full: '未確認：血小板数' }, '血小板数だけが未入力'],
    [rt({ age: 74 }), { v: '当てはまる項目なし' }, '74歳'],
    [rt({ age: 75 }), { v: '慎重投与に当たる項目あり', full: '慎重投与：75歳（電子添文は75歳以上）' }, '電子添文の年齢の境目'],
    [rt({ age: 80 }), { full: '80歳（電子添文は75歳以上）' }, '指針では慎重投与に入らない上限'],
    [rt({ age: 81 }), { v: '慎重投与に当たる項目あり', full: '慎重投与：81歳（81歳以上）' }, '指針の年齢の境目'],
    [rt({ nihss: 22 }), { v: '当てはまる項目なし' }, 'NIHSS 22点'],
    [rt({ nihss: 23 }), { v: '慎重投与に当たる項目あり', full: 'NIHSS 23点（電子添文は23点以上）' }, '電子添文のNIHSSの境目'],
    [rt({ nihss: 26 }), { v: '慎重投与に当たる項目あり', full: 'NIHSS 26点（26点以上）' }, '指針のNIHSSの境目'],
    [rt({ nihss: 5 }), { v: '当てはまる項目なし', warn: '軽症の点数の決まりはありません' }, '点の低いNIHSS。軽症かどうかを確かめる注意'],
    [rt({ nihss: 5, mild: 1 }), { v: '慎重投与に当たる項目あり', warn: '', full: '慎重投与：軽症・急速な軽症化' }, '軽症を選んだとき'],
    [rt({ ac: 'w', inr: 1.7 }), { v: '慎重投与に当たる項目あり', band: '1項目', full: '慎重投与：ワルファリンの使用' }, 'PT-INRの境目（1.7は適応外でない）'],
    [rt({ ac: 'w', inr: 1.8 }), { v: '適応外に当たる項目あり', full: 'PT-INR 1.8（1.7超）' }, 'PT-INRの境目'],
    [rt({ ac: 'w' }), { v: '未確認の項目あり', band: '', full: '未確認：PT-INR' }, 'ワルファリンを使っていて、PT-INRが未入力'],
    [rt({ ac: 'x', dt: '4', inr: 1, aptt: 30 }), { v: '適応外に当たる項目あり', full: '適応外：抗Xa薬の最後の服用から4時間以内' }, '4時間以内は、検査の値にかかわらず適応外'],
    [rt({ ac: 'x', dt: '5', inr: 1, aptt: 40 }), { v: '慎重投与に当たる項目あり', full: '慎重投与：抗Xa薬の使用' }, '4時間を過ぎ、検査の値も基準内'],
    [rt({ ac: 'x', dt: '5', inr: 1, aptt: 41 }), { v: '適応外に当たる項目あり', full: 'aPTT 41秒（目安の40秒超）' }, 'aPTTの目安の境目'],
    [rt({ ac: 'x', dt: 'q', inr: 1, aptt: 30 }), { v: '未確認の項目あり', band: '残り1項目', full: '未確認：抗Xa薬の最後の服用時刻' }, '最後の服用が分からない'],
    [rt({ ac: 't', idar: 1 }), { v: '慎重投与に当たる項目あり', warn: '開始直後に採血', full: 'ダビガトランの使用（イダルシズマブで中和後）' }, '中和したあとは、3つの所見を適応外としない'],
    [rt({ ac: 't', idar: 0, dt: '4', aptt: 45 }), { v: '適応外に当たる項目あり', band: '2項目', full: 'ダビガトランの最後の服用から4時間以内、aPTT 45秒（目安の40秒超）' }, '中和していないダビガトラン'],
    [rt({ ac: 'h', aptt: 40 }), { v: '慎重投与に当たる項目あり', full: '慎重投与：ヘパリンなどの使用' }, 'ヘパリン、aPTT 40秒'],
    [rt({ ac: 'c', inr: 1.7, aptt: 40 }), { v: '当てはまる項目なし' }, '凝固の異常を疑ったが、検査は基準内'],
    [rt({ ab: 'm' }), { v: '慎重投与に当たる項目あり', band: '1項目', warn: '機械的血栓回収療法を優先的に考慮', full: '抗アミロイド抗体の使用中（ARIAなし）' }, '抗アミロイド抗体、ARIAなし'],
    [rt({ ab: 'm', ap: 1 }), { v: '慎重投与に当たる項目あり', band: '2項目', warn: 'ほかの慎重投与の項目がないとき' }, 'ARIAがなくても、ほかの慎重投与の項目がある'],
    [rt({ ab: 'a' }), { v: '適応外に当たる項目あり', full: '適応外：抗アミロイド抗体の使用中で、ARIAあり' }, '抗アミロイド抗体、ARIAあり'],
    [rt({ ab: 'x' }), { v: '適応外に当たる項目あり', rows: { '投与量': '–' }, full: '適応外：抗アミロイド抗体使用中（または不明）でMRIを実施できない' }, '抗アミロイド抗体、MRI不可は除外'],
    [rt({ ab: 'u' }), { v: '未確認の項目あり', band: '残り1項目', warn: 'MRIを実施できない場合は除外', full: '未確認：抗アミロイド抗体の使用とARIA' }, '使っているかが分からない'],
    [rt({ inf: 1 }), { v: '適応外に当たる項目あり', full: '適応外：1か月以内の脳梗塞' }, '脳梗塞の既往（1か月以内）'],
    [rt({ inf: 2 }), { v: '電子添文で禁忌の項目あり', band: '1項目', mean: '指針のチェックリストでは慎重投与', rows: { '適応外': 'なし', '電子添文で禁忌': '1項目', '慎重投与': '1項目' }, full: ['電子添文で禁忌：3か月以内の脳梗塞', '慎重投与：1-3か月前の脳梗塞'] }, '指針（慎重投与）と電子添文（禁忌）で扱いが違う例'],
    [rt({ inf: 3 }), { v: '慎重投与に当たる項目あり', full: '慎重投与：脳梗塞の既往（3か月より前' }, '脳梗塞の既往（3か月より前）'],
    [rt({ seiz: 1 }), { v: '電子添文で禁忌の項目あり', rows: { '電子添文で禁忌': '1項目', '慎重投与': '1項目' }, full: ['電子添文で禁忌：発症時のけいれん', '慎重投与：発症時のけいれん'] }, 'けいれん'],
    [rt({ seiz: 2 }), { v: '適応外に当たる項目あり', full: '適応外：てんかんが疑わしい、発症時のけいれん' }, 'てんかんが疑わしいけいれん'],
    [rt({ anv: 1 }), { v: '電子添文で禁忌の項目あり', rows: { '慎重投与': '1項目', '総量': '34.8 mL' } }, '脳動脈瘤など'],
    [rt({ defib: 1 }), { v: '電子添文で禁忌の項目あり', rows: { '投与量': '–' } }, '併用禁忌の薬'],
    [rt({ sah: 1, gib: 1, tb: 1 }), { v: '適応外に当たる項目あり', band: '2項目', rows: { '適応外': '2項目', '慎重投与': '1項目' }, brief: 'rt-PA確認：適応外に当たる項目あり（21日以内の消化管・尿路出血、くも膜下出血の疑い）' }, '適応外が2つ、慎重投与が1つ'],
    [{ wt: 40 }, { v: '未確認の項目あり', band: '', rows: { '総量': '23.2 mL', '急速投与（1-2分）': '2.3 mL', '残りを1時間で': '20.9 mL', '溶かす量': '30 mL', '適応外': '確認した範囲ではなし' } }, '体重だけを入れたとき。換算表の40 kg'],
    [{ wt: 35 }, { rows: { '総量': '20.3 mL', '急速投与（1-2分）': '2.0 mL', '残りを1時間で': '18.3 mL' } }, '換算表にない35 kg'],
    [{ wt: 51 }, { rows: { '総量': '29.6 mL', '急速投与（1-2分）': '3.0 mL', '残りを1時間で': '26.6 mL', '溶かす量': '30 mL' } }, '換算表の51 kg'],
    [{ wt: 52 }, { rows: { '総量': '30.2 mL', '残りを1時間で': '27.2 mL', '溶かす量': '40 mL' } }, '換算表の52 kg'],
    [{ wt: 62.5 }, { rows: { '総量': '36.3 mL', '急速投与（1-2分）': '3.6 mL', '残りを1時間で': '32.7 mL' } }, '小数のある体重'],
    [{ wt: 69 }, { rows: { '総量': '40.0 mL', '溶かす量': '40 mL' } }, '換算表の69 kg'],
    [{ wt: 70 }, { rows: { '総量': '40.6 mL', '急速投与（1-2分）': '4.1 mL', '残りを1時間で': '36.5 mL', '溶かす量': '50 mL' } }, '換算表の70 kg'],
    [{ wt: 86 }, { rows: { '総量': '49.9 mL', '溶かす量': '50 mL' } }, '換算表の86 kg'],
    [{ wt: 87 }, { rows: { '総量': '50.5 mL', '急速投与（1-2分）': '5.1 mL', '残りを1時間で': '45.4 mL', '溶かす量': '60 mL' } }, '換算表の87 kg'],
    [{ wt: 100 }, { rows: { '総量': '58.0 mL', '急速投与（1-2分）': '5.8 mL', '残りを1時間で': '52.2 mL' } }, '上限の3,480万IU'],
    [{ wt: 130 }, { rows: { '総量': '58.0 mL', '急速投与（1-2分）': '5.8 mL', '残りを1時間で': '52.2 mL' }, brief: '130 kg 総量58.0 mL' }, '100 kgを超えても、上限の量']
  ],
  about: [
    'アルテプラーゼを投与する前に確かめる項目を、日本脳卒中学会の**適正治療指針（第三版、2023年9月追補）のチェックリスト**に沿って並べています[[1,2]]。',
    '指針は、**適応外の項目が1つでもあれば行わない**よう勧めています。慎重投与の項目があるときは、利益のほうが大きいと判断し、十分に説明して同意を得たときに限ります[[2]]。',
    '電子添文の禁忌は、指針の適応外と一部が違います。**違う項目は、分けて示します**[[3]]。'
  ],
  tips: [
    ['発症した時刻が分からない', '最後に元気だったと分かる時刻を、発症時刻とみなします。そこから4.5時間を過ぎていても、**発見から4.5時間以内に始められて、DWI/FLAIRミスマッチがあれば、慎重投与**です。ミスマッチがないときと、調べていないときは、適応外です[[2]]。'],
    ['4.5時間に間に合えばよいか', '早く始めるほど、良い結果が期待できます。**来院から遅くとも1時間以内**に始めるよう勧められています[[2,4]]。'],
    ['広い範囲の早期虚血性変化は、どこからか', '点数の決まりはありません。指針は、中大脳動脈領域の1/3を超えるもの（ASPECTS 7点未満）を「広い範囲」と言い切る根拠は乏しい、としています。海外の試験の見直しでは、2点以下で症候性の頭蓋内出血が20%でした（3点以上は5%）[[1]]。'],
    ['軽症なら、投与しないか', '軽症と、急速に良くなっているときは慎重投与です。NIHSSで何点からという決まりはありません[[2]]。電子添文は「投与しないことが望ましい」としています[[3]]。2025年改訂のガイドラインは、慎重に検討したうえで考えてもよいとしています（推奨度C）[[4]]。'],
    ['血圧が185/110 mmHg以上', '下げる治療をして、そのあとの値で決めます。**注射薬を使っても185/110 mmHg未満を保てないときは、投与は勧められません**[[1]]。'],
    ['血液検査を、すべて待つか', '始める前に必ず測るのは、血糖と血小板数です。血小板数は、肝硬変や血液の病気の病歴がなければ、結果が出る前に始めてよいとされています。10万/µL以下と分かったら、すみやかに中止します[[2]]。PT-INRとaPTTは、抗凝固薬を使っているときや、凝固の異常があるときにみます[[1,2]]。'],
    ['DOACを飲んでいる', '**最後の服用から4時間以内は、検査の値にかかわらず適応外**です。半減期が12時間前後であるため、4時間を過ぎても半日（12時間）程度までは有効性が危険性を上回るかを特に慎重に判断します[[1]]。4時間を過ぎていれば、抗Xa薬はPT-INRとaPTT、ダビガトランはaPTTを確かめます。どちらの検査も、薬の効きの強さを鋭くは示しません[[1]]。ダビガトランは、イダルシズマブで中和してからの投与を考えてもよいとされています（推奨度C1。血栓回収を速やかに行える施設では血栓回収の優先も考慮）[[1,2]]。一方、**ワルファリン（プロトロンビン複合体製剤）、ヘパリン（硫酸プロタミン）、抗Xa薬（他剤中和薬の転用）を中和薬で戻してからrt-PAを行うことは、凝固能を高めて脳梗塞を悪化させるおそれがあるため推奨されません**[[1]]。'],
    ['抗アミロイド抗体を使っている', '使っているか、分からないときは、まず機械的血栓回収療法の適応があり速やかに行えるかを確認し、行える場合は**機械的血栓回収療法を優先的に考慮**します。それ以外は投与の前にMRI（T2*強調、SWI、FLAIR）でARIAがないかをみます。**MRIを実施できない場合やARIAがある場合は適応外（除外）、ARIAがなければ他の慎重投与項目がないことを確かめたうえで慎重投与**です[[2]]。ARIAの重さは{{aria_severity|ARIA重症度}}で分けられます。'],
    ['血栓回収療法もする予定', '静注の適応があれば、**回収を始める前に静注を始める**よう、強く勧められています[[2]]。ただし2025年改訂のガイドラインでは、発症から2時間20分以降の内頚動脈・中大脳動脈M1部の急性閉塞で迅速に行える施設においては、アルテプラーゼを行わず機械的血栓回収療法を開始することを考慮しても良い（推奨度C）とされています[[4]]。ダビガトラン中和対象や抗アミロイド抗体投与中でも血栓回収の優先考慮が挙げられています[[1,2]]。回収の対象かどうかは、{{stroke_reperfusion|再灌流療法の適応判定ツール}}で確かめられます。'],
    ['ほかの血栓溶解薬は使えるか', 'アルテプラーゼ以外は勧められていません。テネクテプラーゼは、2025年改訂のガイドラインの時点で、国内では承認されていません[[4]]。']
  ],
  read: [
    { head: ['結果', '意味', '次に確かめること'], rows: [
      ['適応外に当たる項目あり', '指針は、1つでも当てはまれば行わないよう勧めている', '血圧と血糖は、治療したあとの値で見直す。血栓回収の適応は、別の基準でみる'],
      ['電子添文で禁忌の項目あり', '指針では適応外に入らないが、電子添文では禁忌', '両方の文面を読んで、担当医が判断する'],
      ['未確認の項目あり', '確かめた範囲では、適応外にも禁忌にも当たらない', '残った項目を、病歴、診察、検査で確かめる'],
      ['慎重投与に当たる項目あり', '考えてもよいが、副作用が出やすく、良い結果も必ずしも期待できない', '利益のほうが大きいかを判断し、十分に説明して同意を得る'],
      ['当てはまる項目なし', '一覧の項目には当てはまらない', '症状の経過と画像をみて、担当医が決める']
    ] },
    '**国内の成績：**承認後2年間の調査で、発症から3時間以内に治療した7,492人のうち、3か月後にmRS 0-1（目立った障害がない）だった人は33.1%、36時間以内に症候性の頭蓋内出血を起こした人は3.5%でした[[1]]。',
    '**慎重投与の項目があると、結果は良くない傾向でした。**同じ調査で、mRS 0-1は、項目がない人で45.1%、ある人で26.9%でした。死亡は5.7%と16.5%です。この比較は、指針に載っている未発表の集計です[[1]]。',
    '**重症度と効果：**9つの試験をまとめた解析では、NIHSS 4点以下の人で、症候性の頭蓋内出血が1.5%増え、mRS 0-1の人が8.0%増えました。22点以上の人では、それぞれ3.7%と1.0%でした[[1]]。'
  ],
  extra: [
    ['体重別の投与量', [
      '**0.6 mg/kg（34.8万IU/kg）で、上限は60 mg（3,480万IU）**です。総量の10%を1-2分で急速に静注し、残りを1時間で点滴します[[1,3]]。海外の標準の量は0.9 mg/kgなので[[1]]、**海外の計算表は使えません。**',
      { cap: '60万IU/mLに溶かしたときの量[[1]]', head: ['体重\n(kg)', '総量\n(万IU)', '総量\n(mL)', '急速\n(mL)', '残り\n(mL)'], rows: [40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100].map(rtRow), stack: false },
      { cap: '溶かす量と、瓶の組み合わせ（どちらか。「600万×3」は600万IUの瓶が3本）[[1]]', head: ['体重\n(kg)', '溶かす量\n(mL)', '瓶の組み合わせ'], rows: [
        ['40-51', '30', '600万×3\n1,200万×1と600万×1'],
        ['52-69', '40', '2,400万×1\n1,200万×2'],
        ['70-86', '50', '2,400万×1と600万×1\n1,200万×2と600万×1'],
        ['87以上', '60', '2,400万×1と1,200万×1\n2,400万×1と600万×2']
      ], stack: false },
      '生理食塩液で薄めると、mLの数が変わります。**そのときは万IUで合わせてください。**'
    ]],
    ['指針と電子添文で違うところ', [
      'どちらか一方だけを見ると、見落としが起きます。次は、2023年9月の追補と、2026年11月改訂の電子添文を比べたものです。',
      { cap: '扱いが違う項目[[1,2,3]]', head: ['項目', '指針', '電子添文'], rows: [
        ['脳梗塞の既往', '1か月以内は適応外、それより前は慎重投与', '3か月以内は禁忌'],
        ['脳動脈瘤、頭蓋内腫瘍、脳動静脈奇形', '慎重投与', '禁忌'],
        ['発症時のけいれん', '慎重投与。てんかんが考えられるときは適応外', '禁忌'],
        ['血小板数 10万/µL以下', '適応外。病歴がなければ、結果の前に始めてよい', '禁忌'],
        ['DOAC', '最後の服用から4時間以内は適応外', '時間の決まりはない。PT-INR 1.7超か、aPTTの延長があれば禁忌'],
        ['デフィブロチド', '記載なし', '禁忌'],
        ['感染性心内膜炎', '適応外', '亜急性細菌性心内膜炎は注意（禁忌ではない）'],
        ['抗アミロイド抗体', 'ARIAがあれば適応外、なければ慎重投与', 'レカネマブは併用注意'],
        ['年齢', '81歳以上は慎重投与', '75歳以上は慎重に検討'],
        ['重症', 'NIHSS 26点以上は慎重投与', 'NIHSS 23点以上か、JCS 100以上は注意'],
        ['軽症、急速な軽症化', '慎重投与', '投与しないことが望ましい'],
        ['発症時刻が不明', 'DWI/FLAIRミスマッチがあれば慎重投与', '発症から4.5時間以内に始める、とだけある'],
        ['妊娠', 'チェックリストに記載なし', '有益性が危険性を上回るときだけ']
      ], stack: true }
    ]],
    ['始めたあとの24時間', [
      { cap: '確かめる間隔[[1]]', head: ['始めてから', '神経の所見', '血圧'], rows: [['2時間まで', '30分ごと', '15分ごと'], ['2-8時間', '30分ごと', '30分ごと'], ['8-24時間', '1時間ごと', '1時間ごと']], stack: false },
      { ul: [
        '血圧は、180/105 mmHgを超えないように保ちます[[1,3]]。',
        '**激しい頭痛、吐き気や嘔吐、急な血圧の上昇、症状の悪化**があれば、すぐにCTを撮ります。投与中なら、ただちに中止します[[1]]。',
        '24時間は、抗血栓薬を制限します。抗血栓薬を始める前に、CTかMRIで出血がないかを確かめます[[1]]。',
        '口や舌の腫れ（血管浮腫）にも注意します。ACE阻害薬を使っている人では、とくに気をつけます[[1]]。'
      ] }
    ]]
  ],
  formula: [
    ['総量', '34.8万IU × 体重（kg）', '60万IU/mLに溶かすと、0.58 mL × 体重。100 kg以上は、100 kgとして計算する[[1,3]]'],
    ['急速投与', '総量 × 0.1', '1-2分で静注する。mLは、小数第2位を四捨五入[[1]]'],
    ['1時間の点滴', '総量 − 急速投与', '丸めた量どうしの差なので、足すと総量に一致する[[1]]']
  ],
  notes: [
    '**投与してよいかを決めるものではありません。**項目の見落としを減らすための確認に使います。',
    '「残りをすべて「なし」にする」は、病歴、診察、画像で確かめたあとに使ってください。',
    '小児での臨床試験は行われていません。妊婦では、有益性が危険性を上回ると判断したときだけ使います[[3]]。',
    '指針も電子添文も改訂されます。使う前に、最新のものを確かめてください。'
  ],
  next: [['nihss_score', '重症度を採点する'], ['aspects_calculator', '早期虚血性変化の広がり'], ['mtici_grade', '血栓回収のあとの再開通'], ['mrs_score', '3か月後の転帰']],
  related: ['aria_severity', 'toast_classification', 'cha2ds2vasc_score', 'gcs_score'],
  refs: [
    ['日本脳卒中学会. 静注血栓溶解（rt-PA）療法 適正治療指針 第三版. 脳卒中. 2019;41:205-246', 'https://www.jsts.gr.jp/img/rt-PA03.pdf', '抗凝固薬と検査の決まり（表4、表7）、体重別の換算表（表12）、投与後の管理（表13）、国内の成績'],
    ['日本脳卒中学会. 静注血栓溶解（rt-PA）療法 適正治療指針 第三版 2023年9月追補', 'https://www.jsts.gr.jp/img/rt-pa03_supple.pdf', 'チェックリスト（表4 改訂。第三版の表3にあたる）、推奨、抗アミロイド抗体を使っている人の扱い'],
    ['グルトパ注 電子添文. 2026年11月改訂（第4版）', 'https://www.pmda.go.jp/PmdaSearch/bookSearch/01/04987128911677', '禁忌、用法・用量、使用上の注意'],
    ['日本脳卒中学会. 脳卒中治療ガイドライン2021〔改訂2025〕 改訂項目', 'https://www.jsts.gr.jp/img/guideline2021_kaitei2025_kaiteikoumoku.pdf', '来院から1時間以内の開始、軽症の人の扱い、アルテプラーゼ以外の血栓溶解薬']
  ],
  checked: '2026-12-25'
};

module.exports = [wfns, huntHess, huntKosnik, mtici, fisher, ucas, rope, toast, rtpa];

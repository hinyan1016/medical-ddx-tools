"""Build standalone scoring pages from the guides embedded in the record tools."""
from pathlib import Path
import json
import re
import sys
from html import escape

# このスクリプトは使わない。採点ページは _src/scales/build.js が作る（作り方は _src/scales/README.md）。
# 動かすと新しいページを古い版で上書きするため、ここで止める。
sys.exit('このスクリプトは使いません。採点ページは node _src/scales/build.js で作ります。')

SRC = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC.parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf8")


def guides(name):
    html = read(name + '.html')
    if name == 'gait_ataxia':
        bundle = html.split('<script id="ics38-pages" type="application/json">')[1]
        html = json.loads(bundle.split('</script>')[0])['tool-24']['html']
    return json.JSONDecoder().raw_decode(html.split('var guides=')[1])[0]


def row(title, scores, note='', weight=1):
    return dict(title=title, scores=scores, keys=list(scores), note=note, weight=weight)


def original(entry, title=None):
    return row(title or entry['title'], entry['scores'], entry['note'])


def sources(entries):
    return list(dict.fromkeys((e['source'], e['url']) for e in entries))


def config():
    mrs, *nih = guides('stroke_followup')
    acute = guides('sah_initial')
    sofa = guides('sofa_handoff')[:6]
    sara = guides('gait_ataxia')
    assert [len(nih), len(sofa), len(sara)] == [15, 6, 8]
    assert [x['ids'][0] for x in sofa] == ['z_org'+str(i) for i in range(6)]
    gcs = []
    for letter, name in [('E','開眼'), ('V','言語反応'), ('M','運動反応')]:
        scores = {k[1:]:v for k,v in acute[0]['scores'].items() if k.startswith(letter)}
        scores['NT'] = '評価不能。妨げとなった要因を別途記録。'
        gcs.append(row(letter+'　'+name, scores))
    ataxia = []
    for i, item in enumerate(sara):
        name = str(i+1)+'　'+item['title'].split('・',1)[1]
        if i < 4:
            ataxia.append(original(item, name))
        else:
            for side in ['右', '左']:
                choices = dict(item['scores'])
                choices['保留'] = '未実施、または境界値の扱いを原票で確認中'
                ataxia.append(row(name+'（'+side+'）', choices, item['note'], 0.5))
    q = [
        row('呼吸数', {'0':'22回/分未満', '1':'22回/分以上'}),
        row('収縮期血圧', {'0':'100 mmHg超', '1':'100 mmHg以下'}),
        row('意識変容', {'0':'なし', '1':'あり（GCS 15未満）'})
    ]
    return {
        'nihss':dict(short='NIHSS', title='NIHSS｜脳卒中の重症度', max=42,
            desc='1回分の神経所見を15欄から選び、合計点と内訳を確認します。',
            complete='15欄の合計です。評価不能（UN）があるときは集計しません。',
            sets=[[original(x) for x in nih]], refs=sources(nih),
            parent='stroke_followup', link='NIHSS・mRSの経過を比較する'),
        'mrs':dict(short='mRS', title='mRS｜生活の自立度',max=6,
            desc='評価する時点を決め、生活状況に最も近い段階を1つ選びます。',
            sets=[[row('日常生活の状態',mrs['scores'],'発症前の状態を確認する場合は0〜5で評価します。6は死亡を含めて転帰を記録する場合のみ使います。')]],
            refs=sources([mrs]),parent='stroke_followup',link='発症前と現在のmRSを比較する'),
        'gcs':dict(short='GCS',title='GCS｜意識レベル',max=15,
            desc='開眼・言語・運動の最良反応を選びます。評価不能（NT）は1点とせず、合計を保留します。',
            complete='E・V・Mの内訳と合わせて確認してください。',
            sets=[gcs],refs=sources(acute[:1]),parent='neuro_exam_helper',link='神経診察の所見を記録する'),
        'sara':dict(short='SARA',title='SARA｜運動失調の評価',max=40,
            desc='8項目を1回分ずつ評価します。四肢の4項目は左右別に入力し、平均点を合計に使います。',
            complete='歩行・立位・座位・発話に、四肢4項目の左右平均を加えた値です。',
            sets=[ataxia],refs=sources(sara),parent='gait_ataxia#tool-24',link='SARAの前回と今回を比較する'),
        'sofa':dict(short='SOFA',title='SOFA｜臓器障害の評価',max=24,
            desc='SOFA原版の6臓器について、同じ24時間内の最も悪い値に対応する点数を選びます。',
            warn='J-SSCG 2024の配点を使用します。SOFA-2とは異なります。未確認の項目は選ばずに残してください。',
            complete='6臓器の合計です。この点数だけで敗血症の診断や除外はできません。',
            sets=[[original(x,x['title'].split('・')[-1]) for x in sofa]],
            refs=sources(sofa),parent='sofa_handoff',link='SOFAの経過比較と申し送りを開く'),
        'qsofa':dict(short='qSOFA',title='qSOFA｜3つの所見',max=3,
            desc='感染症が疑われるICU外の成人を対象に、同じ時点の3所見を確認します。',
            warn='qSOFAだけで敗血症をスクリーニングしたり、除外したりしないでください。評価のために連絡を遅らせないでください。',
            complete='3所見の合計です。診断基準ではありません。',
            sets=[q],refs=[('Sepsis-3・qSOFA','https://pmc.ncbi.nlm.nih.gov/articles/PMC4968574/'),('Surviving Sepsis Campaign・成人','https://www.sccm.org/clinical-resources/guidelines/guidelines/surviving-sepsis-campaign-international-guidelines-for-management-of-sepsis-and-septic-shock-2026')],
            parent='sofa_handoff',link='急変時の申し送りを開く'),
        'fisher':dict(short='Fisher',title='Fisher分類｜頭部CT所見',max=4,
            desc='くも膜下出血のCT所見を確認します。版を切り替えると、選択した群は解除されます。',
            sets=[[original(acute[-2])],[original(acute[-1])]],versions=['原版','改訂版'],
            refs=sources(acute[-2:]),parent='sah_initial',link='くも膜下出血の初療記録を開く')
    }


def render(slug, data):
    shell = read('stroke_followup.html')
    def block(start, end):
        return re.search(start+'.*?'+end, shell, re.S).group()
    head = shell.split('<title>')[0]
    head = head.replace("document.querySelector('#form :focus,#seek:focus')", "document.querySelector('#form :focus,#form input:checked')")
    title = escape(data['title'])
    desc = escape(data['desc'])
    css = (SRC/'score.css').read_text(encoding='utf8')
    js = (SRC/'score.js').read_text(encoding='utf8')
    conf = json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    refs = ''.join(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>' for label,url in data['refs'])
    warn = '<p class="notice">'+data['warn']+'</p>' if data.get('warn') else ''
    check = '<label class="check"><input id="eligible" type="checkbox">対象条件と、3所見が同じ時点のものであることを確認しました。</label>' if slug=='qsofa' else ''
    return f'''{head}<title>{title}｜医知創造ラボ</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:type" content="website"><meta property="og:url" content="https://tools.ichisouzo-lab.com/{slug}_score">
<meta property="og:image" content="https://tools.ichisouzo-lab.com/assets/og-tools.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:site_name" content="医知創造ラボ"><meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<style>
{css}</style>
{block('<style id="ics-copymode-style">','</script>')}
{block('<style id="ics-base">','</style>')}
{block('<style id="ics-nav-fit"','</style>')}
</head><body>
{block('<nav id="ics-globalnav"','</nav>')}
<main>
<p id="updateNotice" class="notice" hidden>新版があります。入力内容を確認してから再読み込みしてください。</p>
<header><div class="scope"><a href="index.html">← ツール一覧へ</a><span>医療者向け・学習用</span></div>
<h1>{title}</h1><p>{desc}</p>{warn}</header>
<div class="bar"><strong id="short" aria-live="polite"></strong><span id="count"></span><a href="#result" id="resultLink">結果へ ↓</a></div>
<noscript>採点にはJavaScriptが必要です。</noscript>
<div class="layout">
<section class="panel" id="form" aria-label="評価項目" tabindex="-1">
{check}<div class="switch" id="versions" role="group" aria-label="分類の版"{'' if slug=='fisher' else ' hidden'}></div>
<select id="jump" aria-label="評価項目を選ぶ" hidden></select>
<div id="parts"></div>
<div class="actions" {'' if len(data['sets'][0])>3 else 'hidden'}><button id="prev">前へ</button><button id="all">全項目を一覧表示</button><button class="primary" id="next">次の項目へ</button></div>
</section>
<aside class="rail"><section class="panel" id="result" tabindex="-1">
<h2>評価結果<button id="reset">リセット</button></h2>
<p id="value"></p><p id="explain"></p>
<progress id="progress" aria-label="選択済みの項目"></progress>
<button id="unfilled">未選択の項目へ</button>
<div id="output" hidden><div class="ics-copymode"{' hidden' if len(data['sets'][0])==1 else ''}></div><div id="summary"></div><button class="primary" id="copy">表示中の結果をコピー</button><p id="status" role="status"></p></div>
</section>
<a href="{data['parent'].split('#')[0]}.html{('#'+data['parent'].split('#')[1]) if '#' in data['parent'] else ''}">{data['link']} →</a>
<p class="note">入力内容は移動先に引き継がれません。</p></aside>
</div>
<div id="sources"><details><summary>採点基準の出典と原票</summary>{refs}</details>
<p>学習用に要約しています。正式な評価は原票と施設の手順で確認してください。この結果だけで診断や治療を決めることはできません。</p></div>
</main>
{block('<footer id="ics-footer"','</footer>')}
<script id="config" type="application/json">{conf}</script>
<script>
{js}</script>
</body></html>
'''


if __name__ == '__main__':
    for slug, data in config().items():
        (ROOT/(slug+'_score.html')).write_bytes(render(slug,data).encode('utf8'))

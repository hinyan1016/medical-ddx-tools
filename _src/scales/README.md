# 評価スケール・計算ページの作り方

1つの尺度・計算につき1ページ。採点内容は `defs/*.js` に書き、画面・採点・コピー・印刷・引き継ぎは共通の `engine.js` と `style.css` が受け持つ。HTMLは `build.js` が作るので、**できあがったHTMLを直接直さない**（次の生成で消える）。

```bash
node _src/scales/build.js                # 全ページを作り直す（追加・共通部品の変更をしたら必ず全ページ）
node _src/scales/build.js slug1 slug2    # 指定したページだけ
node _src/scales/build.js --check        # 定義とHTMLが一致しているか
python -X utf8 tests/test_scales.py slug # 画面の検査（引数なしは全ページ）
python -X utf8 -m pytest tests/test_scales.py tests/test_scales_engine.py -q   # 公開前の検査
```

## ページを増やす手順

1. `defs/*.js` に定義を書き、`build.js` で全ページを作り直す（切り替え一覧が全ページに入っているため）
2. `catalog.js` の `pages` に、分野・目的・検索語を1行足す。ほかの診療ツールから案内するなら `links` にも足す
3. `node _src/scales/register.js` で一覧・`sw.js`・`sitemap.xml`・各ページの案内へ登録する（何度実行しても同じ結果。`--check` は確認だけ）
4. `sw.js` の `CACHE_NAME` を1つ上げ（公開1回につき1つ）、`python -X utf8 check_sw_cache.py` で確かめる

`register.js` が書き換えるのは次の5か所。**目印のコメントに挟まれた部分は直接直さない。**

| 場所 | 内容 |
|---|---|
| `index.html` のカード | `pages` のページ。名前と1行説明は定義から取る |
| `index.html` の `moved` | 別のページに置き換えたツールの、お気に入りと履歴の引き継ぎ先（`catalog.js` の `moved`） |
| 既存ページの先頭の `#ics-scales` | 「一緒に使うスコア・計算」などの案内（`catalog.js` の `links`。作るのは `links.js`） |
| `sw.js` の `ASSETS` | 載っていないページだけ足す。版番号は変えない |
| `sitemap.xml` | 載っていないページだけ足す |

新しい既存ページに案内を付けるときは、そのページに `<!-- スコア案内：ここから（_src/scales/register.js が作る。直接直さない） --><!-- スコア案内：ここまで -->` を1か所だけ置き、`links` に1行足す。以前の `#tool-番号` 付きのリンクは、番号を `links` の3つ目に書いておくと、同じ役目のリンクの位置に着く。

## ファイル


| ファイル | 役割 |
|---|---|
| `defs/stroke.js` など | 採点内容の定義。1ファイルに同じ分野の定義を配列で並べる |
| `defs/groups.js` | 切り替え一覧の分野名（`g` は 0 から） |
| `defs/existing.js` | 別に作ってある既存ページ（切り替え一覧と関連リンクに出す） |
| `defs/planned.js` | これから作るページの名前。全部できたら空にする |
| `catalog.js` | トップの一覧での分野・目的・検索語、既存ページからの案内 |
| `register.js`、`links.js` | 一覧・キャッシュ・サイトマップ・案内への登録 |

見本：合計点 = `nihss_score`、`gcs_score`／1つ選ぶ = `mrs_score`／数値から自動採点 = `sofa_score`、`qsofa_score`／計算 = `renal_function`

## 定義の書き方

必須は `slug, name, sub, desc, type, g, items, about, refs, checked, ex`。

- `type`
  - `sum`：点を足す。`max` と `bands` を書く。配点の合計が `min`-`max` と合わないと生成が止まる（特殊な合計は `range:false`）
  - `pick`：1つ選ぶ分類。`items` は選択肢を持つ1項目だけ、`solo:true`、`pre:'mRS '`（値の前に付ける名前）
  - `calc`：計算や判定。`compute` を書く。版の切り替えや条件つきの判定もこれ
- 見出しなど：`kw`（検索語）、`lead`（最初の1-2文）、`meta`（対象や項目数）、`cite`（コピーに付く短い出典）、`copyName`、`dock`、`empty`、`resTitle`、`aboutTitle`、`tipsTitle`
- `bands: [[下限, 上限, '区分名', 色0-4, '意味']]`。色は 0=ふつう 1=注意 2=やや強い 3=強い 4=最も強い。区分名のない範囲を作らない。区分が文献にない尺度は `bands` を付けず、その旨を `read` に書く
- `cmp:true` で前回との比較。`change:function(d, prev, now)` で差の意味を返す
- `fill:{label, score, only, done}` で、残りをまとめて選ぶボタン
- `next:[slug | [slug,'説明']]`（続けて使う）、`related:[slug]`（あわせて使うもの）
- `fn:{ name:function(){ … this.n('id') … } }`。`compute` や `auto` から `C.name()` で呼べる
- `flow:[{q, h, a:[[答え, 次の番号 | {p:選択肢の番号}]]}]`。質問に答えて分類を選ぶ

### 項目 `items[]`

- `id`（英小文字・数字・_）、`code`、`label`、`short`（簡潔版での名前）、`sub`、`g`（小見出し）、`how`（見かた）、`tip`（迷ったとき。文字列か配列）
- `opts:[[点, '選択肢', '説明', '短い答え']]`。`yn:true` なら `[[0,'なし'],[1,'あり']]`。`seg:true` は点のない切り替え。`v:true` で縦並び、`wide` で全幅、`nc` は合計に入れない、`opt:true` は任意、`nopt` は「+1点」を出さない
- `f:[{id, label, short, abbr, unit, units:[['mg/dL',1],['µmol/L',0.0113]], min, max, int, type:'date', opt, key, help}]`。`units` は最初が基準単位、`min`・`max` も基準単位。`abbr` は簡潔版での名前（`''` なら名前なし）
- `auto:function(C)` が選択肢の番号を返すと自動で選ぶ。文字列を返すと案内だけ出す。`link:true` は、ほかの項目が変わったときも判定し直す
- `show:function(C)` が false の間は隠れ、合計にも入らない。`say:function(C)` はコピーに添える文。`why:function(C)` は、値から自動で選んだときに選択肢の見出しの代わりに表示・コピーする点の理由（手で選び直したときは使わない）
- `yn` や `seg` に `auto` を付けた行にも、入力した値からの判定と手で選んだ答えが違うとき、赤い注意が自動で出る
- `key`：引き継ぎの名前（下の表）

### `compute(C, R)` で返せるもの

`value, unit, big:'t'（文字の結果）, band:{label,s,tone}, mean, rows:[['名前','値',{lg,tag,tone,note,s,b}]], warn:['注意', ['d','危険']], valueLabel, dock, say, sayB, copy:{full:[…],brief:'…'}, copyable, pos`

- `rows` の `s` は簡潔版での短い名前、`b:false` で簡潔版から外す。`band.s` も簡潔版での短い区分名
- `say`（詳細版に添える文）・`sayB`（簡潔版の末尾に添える文）は、`copy` を自作しないとき `sum`・`calc`・`pick` のすべてで使える
- `C`：`s(id)` 点か値、`t(id)` 選んだ文、`yes(id)`、`n(欄のid)` 数値（基準単位）、`d(欄のid)` 日付、`o(id)` 番号、`round, fix(x,桁), sum([ids]), has([ids]), band(x, 表)`
- `R`：`total, done, any, miss, un, sc, mis`。必要な入力がそろったかは `R.done`。`R.mis` は入力した値からの判定と手で選んだ答えが違う項目の一覧（`[{id, nm, v, s}]`）で、1件でもあれば項目の赤い注意・結果の注意・コピー文に自動で知らせが出る。除外や継続可などの判定を保留するときは `R.mis.length` をみる

### 解説（すべて出典を確かめた内容だけ）

`about` わかること／`tips:[[質問, 答え]]` 採点で迷うところ／`read` 結果の読み方（文・表 `{cap,head,rows}`・`{ul:[…]}`・`{h:'…'}`・`{raw:'<svg…>',cap}`）／`extra:[[見出し, 中身]]`／`formula:[[名前, 式, 説明]]`／`notes:[…]` 使うときの注意／`refs:[[文献, URL, 使ったところ]]`

表は、短い語と数値を途中で折らない。スマートフォンの幅に収まらない表（3列以上）と、文章の長い表は、狭い画面だけ1行ずつ縦に並ぶ。自動の判断を変えるときは表に `stack:true` か `stack:false` を付ける。数字の早見表は、単位を見出しに書いてセルを数字だけにすると、表のまま収まる。

書式：`**強調**`、文献番号 `[[1]]` `[[1,2]]`、ページへのリンク `{{slug|文字}}`、改行 `\n`。文献番号とリンクは解説と `how`・`tip` だけで使える（結果欄に出す文では `**` と改行だけ）。

## 引き継ぎの共通名

同じ名前の `key` を持つページどうしで、入力した値を引き継ぐ（「続けて使う」のリンクから）。合計点など計算した値は `out` と `outKeys` で渡す。

| key | 内容 |
|---|---|
| age / sex | 年齢（歳、整数）／ `'m'` `'f'` |
| wt / ht | 体重 kg／身長 cm |
| cr / ccr / egfr | クレアチニン mg/dL／CCr mL/分／eGFR mL/分/1.73m² |
| gcs / gcs_m / ams | GCS合計／M／意識の変化 1・0 |
| sbp / dbp / map | 血圧 mmHg |
| plt, bil, pao2, fio2, spo2, uo, base, support, nad, adr, dopa, dobu | SOFAと同じ単位 |
| glu / alb | 血糖 mg/dL／血清アルブミン g/dL |
| chf / htn / dm / stroke / vasc | 心不全／高血圧（既往・治療中）／糖尿病／脳卒中・TIA・全身塞栓症の既往／血管疾患（1・0） |
| mrc / alsfrs | MRC sum score（0-60）／ALSFRS-R合計（0-48） |
| nihss / mrs / rass | NIHSS合計／mRS／RASS（-5から+4） |

意味が少しでも違う項目には同じ名前を使わない（例：HAS-BLEDの高血圧は「収縮期160 mmHg超」なので `htn` を付けない）。

## 採点例 `ex`

`ex: [[入力, 期待する結果, '出典や意図'], …]`。`sum`・`calc` は3件以上、`pick` は1件以上。原著の表、境目の値、いちばん低い例と高い例、引き継ぎを入れる。

- 入力：欄のid → 値、`欄のid_u` → 単位の番号、項目のid → 選択肢の点（または `'#番号'`）。`show` で出る項目は、先に条件のほうを書く
- 期待：`v`（大きな値）、`unit`、`band`、`mean`、`warn`（`''` は注意なし）、`rows:{名前:値}`、`full`、`brief`、`go:{slug:'gcs=12'}`

## 内容の決まり

- 配点・区分・式・計算例は、**原著かガイドラインの本文で確かめてから**書く。抄録しか読めないものは、抄録にあることだけを書く。確かめられないことは書かない
- 資料どうしで食い違うときは、黙って片方に合わせず、ページに両方を書く
- 文献の一言は「何をその文献から取ったか」を書く。PMID・URL・著者名は必ず照合する
- 公式の設問文や日本語版の文面は、許諾が確認できなければ転載しない。短い項目名と自分の言葉の要約にし、公式の用紙へリンクする
- 治療の指示にしない。点数の意味、次に確かめること、使えない場面を書く
- 結果は、値 → 区分 → 意味の順。未入力を0点や正常として扱わない。「軽い」に緑を使わない

## 文章

- 常体の名詞止めと「です・ます」を使い分け、1文は短く。主語と、点が動く条件をはっきり書く
- 範囲は半角ハイフン（`5-15点`）。波ダッシュは使えない（生成が止まる）。絵文字・記号の飾りは使わない
- コピーの文に「（学習用）」などの但し書きを入れない

## ブラウザーの制約

ページに埋め込まれる関数（`compute, auto, show, say, why, out, change, prev, fn`）は、古いiPhoneでも動くように `var` と `function(){}` だけで書く。`=>`・`let`・`const`・バッククォートがあると生成が止まる。関数は定義の外の変数を参照できない（埋め込むと外側が消えるため）。共通の計算は `fn` に置く。

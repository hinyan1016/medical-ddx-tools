# 医学診断ツール作成ガイド

画面の設計・改修・点検には [DESIGN.md](DESIGN.md) を併用する。既存のテーマカラーと共通部品を引き継ぎ、新しい項目には状態表示と操作の基準を適用する。

> このファイルは Claude_task_new/CLAUDE.md から分離した詳細ガイド。**新規診断ツールを作成・改修するときは必ず本ファイルを読むこと**。

## ファイル構成
- ツール本体: `C:\Users\jsber\OneDrive\Documents\Claude_task_new\medical-ddx-tools\`
- 全ツール単一HTMLファイル（CSS・JS内包、外部依存なし）
- `index.html` — ツール一覧ページ（カード型リンク集）
- `sw.js` — Service Worker（キャッシュ管理）
- `manifest.json` — PWA設定

## 新規ツール作成時の全手順
1. **HTMLファイル作成** — 下記アーキテクチャに従い `<tool_name>.html` を作成
2. **index.htmlにカード追加** — 適切な位置に `<a class="tool-card">` ブロックを追加
3. **sw.js更新** — ASSETS配列に `'./<tool_name>.html'` を追加し、`CACHE_NAME` のバージョンを1つ上げる（例: `ddx-tools-v8` → `ddx-tools-v9`）
4. **git commit & push** — `git add <files> && git commit && git push origin main`
5. **デプロイ確認** — 45秒待機後、WebFetchで `https://hinyan1016.github.io/medical-ddx-tools/<tool_name>.html` を確認

## HTMLテンプレート構造（`<head>`必須要素）
```html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<script>if('serviceWorker'in navigator){navigator.serviceWorker.getRegistrations().then(function(r){r.forEach(function(reg){reg.update()})});navigator.serviceWorker.addEventListener('message',function(e){if(e.data&&e.data.type==='SW_UPDATED')window.location.reload()})}</script>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#XXXXXX">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="manifest.json">
<link rel="apple-touch-icon" href="icons/icon-192.png">
<title>ツール名</title>
<meta name="description" content="一覧カード（index.html の tool-desc）と同じ説明">
<meta property="og:title" content="ツール名">
<meta property="og:description" content="一覧カードと同じ説明">
<meta property="og:type" content="website">
<meta property="og:url" content="https://tools.ichisouzo-lab.com/<tool_name>.html">
<meta property="og:image" content="https://tools.ichisouzo-lab.com/assets/og-tools.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:site_name" content="医知創造ラボ">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
```
- `<meta charset>` 直後にSW強制更新スクリプト（必須、省略不可）
- `theme-color` はツールごとのテーマカラーに合わせる
- 説明文・OGP・Twitterカードは SNS やチャットで共有したときのプレビューになる（2026-10-08 から全ツールに付与）。
  `<link rel="canonical">` は付けない（院内オフライン版の検証が外部 `<link>` を不合格にするため）。正規URL（拡張子なし）は `_headers` が全ツールに自動で付ける。`sitemap.xml` には拡張子なしのURLを書き、noindex や転送用のページは載せない。`404.html` は存在しないURL用で、`sw.js` の ASSETS にも `sitemap.xml` にも載せない。
- `<body>` 直後の共通ヘッダー `#ics-globalnav` は既存ツールからそのまま写す（幅360pxでも1行に収まる設定）。
- `</head>` 直前の共通基本スタイル `<style id="ics-base">`（フォント・チェックボックスの大きさ・タッチ端末でのボタン高さ・フォーカス枠・共通フッターの体裁）と、`</body>` 直前の共通フッター `<footer id="ics-footer">` も既存ツールからそのまま写す。基本スタイルは `:where()` で詳細度0にしてあるので、ツール固有の指定がそのまま優先される。ツール独自の `<footer>` がある場合、共通フッターは注意書きの段落を省き、リンクと著作権表示だけにする。
- ヘッダー内の一覧への戻りリンクは `<a href="index.html">← ツール一覧へ</a>` に表記を統一する。

## JSアーキテクチャ
```
DISEASES = { disease_id: { name, category, description, tags: {step_id: [tag_ids]}, keyFindings, workup } }
STEPS = [ { id, title, subtitle, multi, options: [{id, label, icon}] } ]
calcScores(answers) → {disease_id: score}
rankDiseases(scores) → [{id, score, ...}]
getProbLevel(score) → "high"/"moderate"/"low"/"very_low"
render() → DOM更新
```

## JS記法ルール（ブラウザ互換性）
- `var` を使用（`const`/`let` ではなく）
- `function(){}` を使用（アロー関数 `=>` ではなく）
- render()内は文字列連結（テンプレートリテラルではなく）
- これによりiOS Safari古いバージョンなどでの互換性を確保

## クリップボード出力の文字コード互換性
- コピーする文字列には全角チルダ `～`（U+FF5E）および波ダッシュ `〜`（U+301C）を含めない。文字化けを防ぐため、範囲表記は半角ハイフン `-` を用いる。
- コピー処理の直前に、必ず `text = text.replace(/[～〜]/g, '-');` を実行する。Clipboard API と `execCommand('copy')` のフォールバックの両方が、この置換済み文字列を使うことを確認する。

## カルテ用コピー文の詳細版／簡潔版
- 参考文献・出典・ガイドラインの注記・解説などを含むコピー文は、共通スクリプト `<style id="ics-copymode-style">`＋`<script id="ics-copymode">`（`</head>` 直前）を既存ツールからそのまま写し、詳細版／簡潔版を切り替えられるようにする。既定は詳細版。選択は localStorage（`ics-copy-mode`）に保存され、全ツールで共通。
- 詳細版だけに出す行は `ICSCopy.full(文字列)`、簡潔版だけに出す行（詳細行を短く言い換えたもの）は `ICSCopy.brief(文字列)` で作る。参考文献・出典・URL・根拠確認日・判定区分の凡例・長い解説は詳細版だけにする。入力値・結果・方針・安全上必須の一文は両方に残す。
- プレビュー欄は `ICSCopy.set(要素, 文字列)` で表示する（div は textContent、textarea は value）。切り替え時に自動で書き直される。プレビューのないツールはコピー直前に `text = ICSCopy.format(text);` を通す。
- 切り替えボタンはコピー欄の近くに `<div class="ics-copymode"></div>` を置くだけで入る（innerHTML で後から描く場合も自動で入る）。
- `dataset.plain` にコピー文を控えている場合、切り替え後に古い文が残るので、コピー時はプレビュー欄の現在の文を読む。
- テスト: `tests/test_copy_mode.py`（共通スクリプトが全ツールで同一か、各ツールが例外なく開けるか、整形規則、切り替えと保存）。

## テーマカラー一覧（既存ツール）
| ツール | primary-dark | primary | 用途 |
|--------|-------------|---------|------|
| AKI | #1A5276 | #2E86C1 | 腎臓系 |
| 浮腫 | #1A5276 | #2E86C1 | 腎臓系 |
| 低Na | #1A5276 | #2E86C1 | 電解質 |
| 高Na | #1A5276 | #2E86C1 | 電解質 |
| 高CK | #1A5276 | #2E86C1 | 筋疾患 |
| 低K | #1A5276 | #2E86C1 | 電解質 |
| 高BUN | #1A5276 | #2E86C1 | 腎臓系 |
| 腹痛 | #1A5276 | #2E86C1 | 消化器 |
| 両側視床 | #4A0E4E | #7B2D8E | 神経画像 |
| 感覚性PN | #1A5276 | #2E86C1 | 神経 |
| 二次性高血圧 | #8B1A1A | #C0392B | 循環器 |
| 外転神経麻痺 | #1A5276 | #2E86C1 | 神経 |
| PN鑑別・検査 | #2C6E49 | #4C956C | 神経 |
| 神経局在 | #1A5276 | #2E86C1 | 神経 |
| 多発脳神経 | #1A5276 | #2E86C1 | 神経 |

## index.htmlカード形式
```html
<a class="tool-card" href="<tool_name>.html">
  <div class="tool-emoji">絵文字</div>
  <div class="tool-name">ツール名</div>
  <div class="tool-desc">説明文</div>
  <span class="tool-tag">Nステップ / N疾患鑑別</span>
</a>
```

## Service Worker (sw.js) 仕様
- CACHE_NAME: `ddx-tools-vN`（新ツール追加ごとにN+1）
- ASSETS配列: 全HTML + manifest.json + icons
- フェッチ戦略: HTML=network-first / 静的アセット=cache-first
- activateイベントで古いキャッシュ削除 + `SW_UPDATED` postMessage
- 各HTMLのheadにSW更新リスナー（上記テンプレート参照）

## 参考ブログ記事からツール作成する際の流れ
1. WebFetchでブログ記事の内容を取得
2. 疾患リスト・鑑別ステップ・検査項目を抽出
3. 医学的正確性を確認（ガイドライン・基準値の照合）
4. 上記アーキテクチャに従いHTMLファイルを作成
5. index.html・sw.js更新 → git push → デプロイ確認

## 既知の注意点
- render()内でダブルクォートを含む文字列（例: "vanishing tumor"）は文字列連結で安全に処理する
- 空ページ問題の主原因はSWキャッシュ。sw.jsのバージョンを必ず上げること
- GitHub Pagesデプロイには約30-60秒かかる
- 公開URLは独自ドメイン `tools.ichisouzo-lab.com`（github.io は301でここへ転送）

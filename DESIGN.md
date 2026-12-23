---
name: 医知創造ラボ 医学ツール
description: 診断支援・計算・所見作成ツールの入力、状態表示、結果、出力の共通設計
colors:
  canvas: "#F2F6FB"
  surface: "#FFFFFF"
  ink: "#1E293B"
  muted: "#475569"
  navy: "#1A5276"
  primary: "#1F6391"
  focus: "#1F6FD1"
  selected: "#EDF4FD"
  divider: "#D7E2EF"
  control-edge: "#64748B"
  caution: "#8A5A10"
  caution-bg: "#FDF4E0"
  danger: "#9A2C2C"
  danger-bg: "#FBECEC"
  confirmed: "#1F6B45"
  confirmed-bg: "#E8F4ED"
typography:
  title: {fontFamily: "Hiragino Sans", fontSize: "1.5rem", fontWeight: 700, lineHeight: 1.4}
  section: {fontFamily: "Hiragino Sans", fontSize: "1.25rem", fontWeight: 700, lineHeight: 1.5}
  body: {fontFamily: "Hiragino Sans", fontSize: "1rem", fontWeight: 400, lineHeight: 1.6}
  note: {fontFamily: "Hiragino Sans", fontSize: "0.875rem", fontWeight: 400, lineHeight: 1.6}
rounded: {control: "8px", panel: "14px"}
spacing: {tight: "4px", related: "8px", field: "12px", section: "16px", group: "24px"}
components:
  button-primary: {backgroundColor: "{colors.primary}", textColor: "{colors.surface}", rounded: "{rounded.control}", padding: "10px 16px"}
  button-primary-hover: {backgroundColor: "{colors.navy}", textColor: "{colors.surface}"}
  field: {backgroundColor: "{colors.surface}", textColor: "{colors.ink}", rounded: "{rounded.control}", padding: "10px 12px"}
  pending: {backgroundColor: "{colors.canvas}", textColor: "{colors.muted}"}
  automatic: {backgroundColor: "{colors.selected}", textColor: "{colors.navy}"}
  caution: {backgroundColor: "{colors.caution-bg}", textColor: "{colors.caution}"}
  danger: {backgroundColor: "{colors.danger-bg}", textColor: "{colors.danger}"}
  confirmed: {backgroundColor: "{colors.confirmed-bg}", textColor: "{colors.confirmed}"}
---

## Overview

診療中に「誰のどちら側の、どの値を入力したか」「何が未確認か」「何を出力するか」を追える画面にする。新規画面と改修対象の部品に適用する。既存の配色や配置は引き継ぎ、表示の統一だけを目的にほかの画面へ変更を広げない。

[ツール作成ガイド](TOOL_AUTHORING_GUIDE.md) が共通ヘッダー、基本スタイル、コピー方式、動作環境の正本。上の値はテーマの指定がないときの初期値。既存ツールや疾患別テーマはその色を使い、下記の役割を保つ。判定条件・閾値・生成文は各ツールの仕様に従う。

## Colors

白い入力面と濃い本文を基調にし、青を主操作と選択中の項目に使う。色には必ず状態名や記号を添える。疾患のテーマ色と警告色が近い場合は、見出しや枠、警告の位置でも区別する。

| 状態 | 表示と扱い |
|---|---|
| 未入力・未測定 | 薄いグレーに「未入力」「未測定」。ゼロ、陰性、正常とは区別する。値を消した後も古い結果が有効に見えないか確かめる。 |
| 自動判定・下書き | 淡い青に「自動判定」「下書き」。結果の近くに対象・条件・単位と根拠を確認する入口を置く。 |
| 手動選択・確認待ち | 選択元を「手動選択」と明示する。追加確認が要るときは黄褐色で「要確認」と確認する項目を示す。手動選択だけで確認済みにしない。 |
| 入力エラー・危険 | 赤い文字と淡い赤の背景。入力エラーには対象欄と直し方を、医学的な警告には該当条件を示す。両者の見出しを分ける。 |
| 確認済み・正常範囲 | 実際に確認した状態や、既存基準で判定できた範囲だけに緑を使う。「確認済み」「基準範囲内」など何を示すか書く。コピー成功は「コピーしました」と別に伝える。 |

## Typography

書体は既存の `#ics-base` の日本語フォント列を継承する。見出し、入力値、補足の順に差をつける。長い日本語は自然に折り返す。数値の比較には等幅数字を使い、単位と左右をスクロール後も見失わない配置にする。警告や判定の限定条件を小さな脚注だけに置かない。

## Layout

1. 画面上部に用途、対象、最初の操作を示す。よく使う検査セットや必須の選択を先に置く。
2. 入力は項目名・欄・単位・補足をひとまとまりにする。PCで入力と結果を並べる場合も、狭い画面の読み順は「条件 → 入力 → 結果 → 出力」にする。頻用しない詳細は折りたためるが、開かなくても未解決の警告が分かるようにする。
3. 結果の直下に「所見だけコピー」「すべてコピー」など範囲の分かる操作を置く。簡潔版／詳細版の選択を出力のそばに置く。印刷は副操作にし、リセットは実行・コピーから離す。

## Elevation & Depth

同じ作業の中は見出しと余白で区切る。入力と結果のような大きな単位だけを面で分け、枠を何重にも重ねない。淡い区切り線は装飾に使い、入力欄の輪郭には背景と区別できる濃さを使う。

## Shapes

ボタンと入力欄は角丸をそろえる。タッチ時の高さは共通スタイルの対象で40px以上、主要操作は44pxを目安とする。固定高さで長いラベルを切らない。キーボードのフォーカスは共通の3px枠と2pxの間隔を保ち、濃い面でも見えるようにする。

## Components

- **表・グラフ**　単位を列名や軸に付け、系列は線種やラベルでも分ける。幅の広い表だけを横スクロールにし、続きがあることを示す。欠測の点をゼロとして結ばない。
- **入力・更新**　ラベルを入力欄に関連付ける。プレースホルダーだけで項目名を示さない。変更後も選択した側・手動指定・再計算の状態を追えるようにする。
- **出力**　コピー対象の文面を直前に確認できるようにする。印刷時はナビゲーションや操作ボタンを隠し、結果の解釈に必要な条件、注意書き、単位を残す。

## Do's and Don'ts

変更した箇所を架空の入力で確認する。PC幅1280pxとスマートフォン幅390pxで、空欄から入力、再編集、結果の確認、出力までをたどる。共通ナビは360px幅でも確認する。キーボード移動、折りたたみ、横はみ出し、コピー範囲を対象に応じて点検する。Impeccableの指摘は実際の操作への影響で判断する。

ツール内の説明用イラストには[画像・アニメーションの規約](../medical-content/production/DESIGN.md)を適用する。ブログ本文は[記事デザイン](../medical-content/production/BLOG_STYLE.md)に従う。画面を整えるために判定や原資料の表現を変えない。

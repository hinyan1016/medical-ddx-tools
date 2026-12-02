# 院内オフライン版の自動作成

トップページ（https://ichisouzo-lab.com/#offline）で配っているオフライン版ZIPを、ツールの更新に合わせて自動で作り直す仕組みです。

## 流れ

1. `.github/workflows/offline-release.yml` が毎日 JST 23:20 に動く（Actions 画面から手動実行も可）。
2. `release.py plan` が、最新の `offline-v*` リリース本文の「ソース」に書かれたコミットと今の master・symptom-checker を比べる。
   ツール（直下の .html・handouts/・infographics/・assets/）か症状チェッカーに変更が無ければ何もしない。
3. 変更があれば、版を 1 つ上げて（v1.5 → v1.6）通常版（PDFつき）と軽量版を `build_offline_bundle.py` で作る。
4. `verify_offline_bundle.py`（静的検査5項目）と `browser_check.py`（通信遮断した Chromium で全ページ）を通す。
   1 つでも失敗したらリリースしない（Actions の失敗通知が届く）。
5. `release.py finalize` が VALIDATION.md・リリースノートを書き、ZIP を `offline-vX.Y` リリースに載せる。
6. portal リポジトリの定期更新（JST 0:10 / 6:10 / 12:10 / 18:10）が最新リリースを読み、トップページの版・日付・件数・ZIPリンクを差し替える。

## 手で作るとき

```bash
python _offline/build_offline_bundle.py --pdf --version 1.6 --release-date 20261203 --checkers ../symptom-checker --out ~/ichisouzo-offline-build
python _offline/build_offline_bundle.py --lite --version 1.6 --release-date 20261203 --checkers ../symptom-checker --out ~/ichisouzo-offline-build
```

院内専用ページ（公開しないもの）を入れるときは `--inhouse <フォルダ>` を付ける。自動版には入らない。

## 注意

- リリース本文の件数表記「N件（ツールa・症状チェッカーb・ハンドアウトc・図解d）」と「軽量版M件」、ZIP名
  `ichisouzo-offline-v*.zip`・`ichisouzo-offline-lite-*.zip` は portal の `scripts/refresh_home.py` が読む。変えるときは両方直す。
- `licenses/` は MNI アトラスの配布条件・原データ。アトラスを更新したら作り直す。
- ツール一覧（index.html）の書き方が変わって変換できないと、ビルドが止まる（壊れた版は出さない）。エラー文に直す箇所が出る。

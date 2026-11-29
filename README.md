# pc-price-tracker

新PC（FRONTIER FRGHLMB650/WS1127/TCG、Ryzen 7 9700X / MSI B650 GAMING PLUS WIFI）の
将来の増設パーツの価格を、毎日自動で記録する自分用トラッカー。

- メモリ: 32GB×1 → 64GB（32GB×2 デュアルチャネル）化
- SSD: 空き M.2_2 スロット（Gen4 x4 / 2280）へ 2TB 増設

価格は価格.comの商品ページから最安値を取得する。履歴は `docs/data/prices.json` に蓄積し、
git が永続化層になる（GitHub Actions のランナーは使い捨てのため）。
初回からグラフが空にならないよう、価格.comの価格推移ページ（直近30日の日別最安値）も
取得して履歴をバックフィルする（自前の日次取得がある日付はそちらを正とし、欠けた日だけ補う）。
ページ上部にはカテゴリ別（メモリ / SSD）の全製品推移グラフを表示する。

## 構成

| パス | 役割 |
|---|---|
| `config/products.json` | 監視対象と買い目標価格（target_price）。製品追加はここに1件足すだけ |
| `scripts/fetch_prices.py` | 価格取得（標準ライブラリのみ）。1製品の失敗で全体を止めない |
| `scripts/test_fetch.py` | パーサのフィクスチャテスト（ネットワーク不要） |
| `docs/data/prices.json` | 価格履歴（自動生成・自動 commit） |
| `docs/index.html` | GitHub Pages の表示画面（最新価格・記録最安・前日比・推移グラフ・目標判定） |
| `.github/workflows/daily-fetch.yml` | 毎日 10:00 JST に取得 → 変化があれば commit |

## 導入手順（あなたの作業）

1. GitHub で空のリポジトリ `pc-price-tracker` を作る（Public でよい。価格データのみで個人情報なし）
2. このフォルダの中身を push する
3. リポジトリの Settings → Pages → Build and deployment → Source: **Deploy from a branch**、
   Branch: **main / /docs** を選んで Save
4. Actions タブ → `daily-price-fetch` → Run workflow で初回を手動実行し、
   `docs/data/prices.json` が commit されることと Pages が表示されることを確認する

以降は毎日 10:00 JST に自動で回ります。

## 買い目標の設定

`config/products.json` の各製品の `target_price` に税込の目標額を入れると、
画面に「あと ¥○○」/「目標達成」が出ます。初期値は未設定（null）です。

## 注意（実機確認が要るもの）

- **搭載メモリの仕様は FRONTIER の商品ページに速度表記がなかった**ため未確定です。
  PC到着後、CPU-Z（Memory / SPD タブ）で速度と CL、できれば型番を確認してから
  増設メモリを決めてください。JEDEC 準拠の DDR5-5600 CL46 が搭載されている可能性を想定し、
  監視対象は JEDEC 品を中心にしています。
- マザーボード MSI B650 GAMING PLUS WIFI: DDR5 スロット×4、M.2 は Gen4 x4 が2基
  （1基は標準 1TB で使用中、M.2_2 が空き・2280対応）。
- 価格.comのページ構造が変わると取得に失敗します。その場合も他の製品の取得は続き、
  失敗した製品は前日データのまま画面に残ります（Actions ログに WARN が出ます）。

## ローカル実行

```bash
python3 scripts/test_fetch.py    # パーサのテスト
python3 scripts/fetch_prices.py  # 実取得（docs/data/prices.json を更新）
```

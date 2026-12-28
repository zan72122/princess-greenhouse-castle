# PROGRESS — プリンセスと星花の温室城

正本ブリーフは BRIEF.md。実装者は作業の節目ごとにこのファイルを更新し、
フェーズの状態を下の STATUS 行で示すこと。

STATUS: COMPLETED

（残り1件：完了定義4のチャットへの投稿。この環境からは送れないため、文面だけを下に用意した）

## 記録欄
- セッション: https://claude.ai/code/session_017tygc2AUAXcjnMSj9vLB1z
- ブランチ: claude/intelligent-gauss-m87fqh
- 開始: 2026-12-28 05:27 JST
- 実装者モデル確認: 開始時にセッション情報で確認し、停止条件に該当しなかった
- 公開URL: https://zan72122.github.io/261228/games/princess-greenhouse/ （日本時間の終了日 2026-12-28 のリポジトリ zan72122/261228）
- 完了: 2026-12-28 JST

## 節目の記録
- 2026-12-28 06:33 JST — Phase A 完了。`shots_before/`（8枚）→ `VISION_BEFORE.md`（目視のみ、測定前にコミット 済）→ `eye_before/report.json`（hero、実深度パス `depth_before/hero_depth.png`、reliable=true）。以後この4点は変更しない。
  - 補助の測定：`eye_before/regions/`（hero の9領域）、`eye_before/views/`（残り7アングル）、`eye_before/extra.json`（横縞・白飛びの割合。`tools/eye_extra.py`）。
- 2026-12-28 JST — Phase B 完了。敵対的監査を3回（別エージェント、`audit/audit_1.md`〜`audit_3.md`）。点数は 71 → 82 → 86。3回目は S0 0件、S1 4件で、規則どおりここで監査を打ち切った。
  - S1 4件はその後に直し、監査官の検査スクリプトで実装者が解消を確認した。監査官による再判定は無い。
  - 新鮮な目の辛口批評を1回（`audit/critique_fresh.md`、12件）受け、望遠鏡の操作を除く項目に手を入れた。修正の記録は `audit/FIX_LOG.md`（55件）。
- 2026-12-28 JST — Phase C 完了。`shots_after/`（8枚）、`eye_after/report.json`（実深度 `depth_after/hero_depth.png`、reliable=true）、`VERIFICATION.md`。
- 2026-12-28 JST — 公開。公開URLに対して `tools/play.mjs` を 960×600 と 390×844 で実行し、全項目合格。

## 完了定義の確認
1. 公開URLで開けて触れる：確認済み（CPU描画の Chromium）。実機のスマートフォンとGPUは未確認。
2. 指定の成果物：`shots_before/` 8枚、`shots_after/` 8枚、`eye_before/report.json`、`eye_after/report.json`、`VISION_BEFORE.md`、`WORLDVIEW.md`、`VERIFICATION.md` がある。
3. 実深度パス：`depth_before/hero_depth.png`、`depth_after/hero_depth.png`。`eye_after` は `--depth` 付きで reliable=true。
4. チャットへの節目報告：**未完了**。作業環境に claude.ai のチャットへ投稿する手段が無い。報告文は下にある。貼り付けは人の手が要る。

## 節目報告の文面（「OpusにOpenCVを使わせてみる」チャット用）
### Phase A 完了時
> 公開URL：この時点では未公開。
> Phase A が終わりました。最初の一通りの版を固定8アングルで撮り、測定の前に目視レビューを書き、そのあと eye.py で測りました。深度は実際のカメラ距離から書き出し、reliable=true です。この4点は以後変えません。

### 完了時
> https://zan72122.github.io/261228/games/princess-greenhouse/
> 「プリンセスと星花の温室城」が完成しました。見回す、王女を歩かせる、扉が開く、ランプを8つ灯すと星花が一斉に開く、まで遊べます。
> 監査は 71 → 82 → 86 点。OpenCV が最初に見つけた修正は0件でした。役に立ったのは、横縞の原因の特定と、直ったつもりの所が直っていないと分かったことです。全体の鮮鋭度は8枚とも360pxで下がりました。
> 実機のスマートフォンとGPUでの見え方、音は未確認です。

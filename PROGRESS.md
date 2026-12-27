# PROGRESS — プリンセスと星花の温室城

正本ブリーフは BRIEF.md。実装者は作業の節目ごとにこのファイルを更新し、
フェーズの状態を下の STATUS 行で示すこと。

STATUS: PHASE_A_COMPLETED

## 記録欄
- セッション: https://claude.ai/code/session_017tygc2AUAXcjnMSj9vLB1z
- ブランチ: claude/intelligent-gauss-m87fqh
- 開始: 2026-12-28 05:27 JST
- 実装者モデル確認: 開始時にセッション情報で確認し、停止条件に該当しなかった
- 公開先（予定）: zan72122/261228 の GitHub Pages（タスク終了日が変わる場合はその日付のリポジトリ）

## 節目の記録
- 2026-12-28 06:33 JST — Phase A 完了。`shots_before/`（8枚）→ `VISION_BEFORE.md`（目視のみ、測定前にコミット 済）→ `eye_before/report.json`（hero、実深度パス `depth_before/hero_depth.png`、reliable=true）。以後この4点は変更しない。
  - 補助の測定：`eye_before/regions/`（hero の9領域）、`eye_before/views/`（残り7アングル）、`eye_before/extra.json`（横縞・白飛びの割合。`tools/eye_extra.py`）。

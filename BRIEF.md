# 本格3D新規制作＋OpenCV効果検証 ブリーフ（2026-12-28 本人指示）

## 題材（新規・既存と重複なし）
「プリンセスと星花の温室城」— 夕暮れ時、崖の上に建つ城。その天辺にガラスの温室ドームがあり、プリンセスが光る星花を育てている。
既存題材（氷の宮殿／真珠の海底宮殿／ホタルの泉／砂漠の月の泉／花びらの丘／時計塔広場／雲海の駅／時計仕掛けの庭園／港町B4／舞踏会／棚田）とは重複しない新規トピックであることを確認済み。
選定理由（検証上の必然）：ガラス・植物・夕景の暖光は、OpenCVで効いた指標（ハイライトの天井、微細ディテール、色の偏り、光の一方向性）が最も効く題材である。

## 実装者と場所（停止条件級の前提）
1. 実装者は Opus 5.6、思考量は超高（xhigh）。代替モデルで始めない。
2. 実装は完全クラウド（claude.ai/code の Cloud セッション）で行う。本人のMacとむぎのVMでは制作しない（2026-12-27 本人決定：クラウド実装は負荷軽減の術）。
3. 送信前に、むぎのPCのクラウドブラウザで表示アカウント（HK・Ultra／zan72122@yahoo.co.jp）とモデル表示「Opus 5.6」を読み取り、一致しなければ何も送信せず止めて報告する。

## 制作仕様
1. Three.js、真の3Dメッシュのみ（2.5D・スプライト・板ポリの重なり禁止）、透視投影。
2. 描画：PS2を最低ライン、PS4を目標。PBRマテリアル＋手続き生成テクスチャ（albedo/normal/roughness、≥1024²）、IBL（PMREM環境光）、PCFSoftの柔らかい影、ACESトーンマッピング＋ブルーム。色管理はOKLCH（純白・純黒・無彩色グレーを主役面に使わない、暖色キー／寒色フィル、接触影は青紫）。
3. 必須要素：城（石造りの塔と壁、窓は開口＋枠＋ガラス＋桟の実構造）、ガラス温室ドーム（フレームの実構造、ガラスは透過・屈折、内部に星花の花壇・棚・小道）、プリンセス（人間、ドレス、髪。平行移動＝滑走でよい）、夕暮れの空と崖・雲海の遠景、温室内外のランプ。
4. 遊べる形にする：自由オービット＋ズーム、プリンセスの滑走移動、温室の扉が開く、ランプが1つずつ灯り全部灯ると温室の星花が一斉に開く（世界との相互作用を最低1連鎖）。
5. 世界観ファイル WORLDVIEW.md を制作物と一緒に出力する（方向性・合うストーリー・プリンセス像と行動・描写スタイル・色温度・合わないもの）。
6. 実深度パスの出力は完了条件に含める（scene.overrideMaterial＋MeshDepthMaterial 等。方法の正本は ~/workspace/opus-opencv-eye/opus_trial/DEPTH_PASS.md）。

## OpenCV効果検証プロトコル（本案件の核。順序を変えない）
道具：eye.py v2（本ブリーフと同梱。リポジトリへ先にコミットしてからセッションを開始する。実行は `python3 -m pip install opencv-python-headless` 後に `python3 eye.py <画像> [--depth <深度画像>] --out <先>`。全指標は測定幅1440px統一）
- Phase A（Before）：一通り完成した最初の版で、固定8アングル（正面・斜め・背面・側面・高・低・温室内・プリンセス寄り）を撮影し shots_before/ に保存する。まず目視のみのレビュー VISION_BEFORE.md を書く。次にヒーローショット（正面斜め）と比較用の実深度パスを eye.py で測り、eye_before/report.json を保存する。Phase A の成果物は以後改変しない（凍結）。
- Phase B（OpenCV駆動の修正）：敵対的レビュー必須検査1〜10（正本 ~/workspace/3d-adversarial-review/PROMPT.md）を通し、修正は「数値根拠のある指摘」を優先して行う。PDCA停止規則：監査は最大3回／S0・S1がゼロで即終了／最高評価が3回連続未更新なら最良世代で凍結／悪化したら最良世代へ戻して打ち切り／S2以下は既知の制限として記録のみ／停止権限は実装者の外。
- Phase C（After・検証）：同一8アングル・同一条件で再撮影し shots_after/、eye.py を同一条件で再測定し eye_after/report.json を保存する。VERIFICATION.md に次を必ず書く：
  (1) Before/After 数値表（laplacian_var_by_scale の3スケール、micro_detail_ratio、brightness の p1/p99/highlight_ratio_ge250、lab_ab_mean、lr_gradient_index、grid_3x3 の最小セル、symmetry_error_mean_abs、実深度使用時は depth の reliable=true を明記）
  (2) 修正項目ごとの出所分類（OpenCV起源／目視起源／両方）と、各数値がどう動いたか
  (3) ノイズ水増しの自己点検：鮮鋭度の改善が micro_detail_ratio と360pxスケールでも裏付けられるか（上がったのがノイズだけなら改善と認めない）
  (4) 結論：OpenCVが無ければやらなかった修正は何か、数値で言える効果の大きさ、効かなかった指標

## 完了定義（全て満たすこと）
1. 公開URL（タスク終了日の日付リポジトリの GitHub Pages）で開けて触れること。静止画だけの報告は不完全。
2. shots_before/ と shots_after/ の同一アングル8枚ずつ、eye_before/report.json と eye_after/report.json、VISION_BEFORE.md、WORLDVIEW.md、VERIFICATION.md がリポジトリ内に実在する。
3. 実深度パス画像が1枚以上あり、eye_after は --depth 付き（reliable=true）で測られている。
4. 節目報告（Phase A完了時／完了時）を「OpusにOpenCVを使わせてみる」チャット（chat_id 137bf70e-ce60-41ba-a25f-fdd705394f5a）へ送る。報告は公開URLを先頭に置き、静止画は補助とする。

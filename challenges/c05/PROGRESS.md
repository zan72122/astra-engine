# C05　葉の回転落下と横風　｜　Codex Cloud B 第7波

基点は main の `dcbeebfbc668c2fbf4867707ac29ea89f635be64`。時刻は UTC。

## Heartbeat

- 2026-12-15 21:12 heartbeat　CHALLENGES、PLAN、ENGINE、KNOWHOW、BENCH を読了。直下の COMPARE.html は main と取得した履歴にない。C01〜C04、C1、C16 の COMPARE.html と A1 の記録 07・tests/browser.py を参照。
- 2026-12-15 21:13 heartbeat　seed 72122、32 枚、120 Hz、12 秒を固定。①中心と全頂点の接地 ②回転の更新頻度・周期・振幅 ③抵抗と風を比較する。解決後の最下点が床を 0.001 論理 px 超えた接地と、連続角の差が 6° を超えた tick を検査する。比較画像は同じ WebGL 画面から取得。

- 2026-12-15 21:16 heartbeat　第1周完了。初回貫通 32/32 → 0/32。最大深さ 27.1698 → 0 px。431 tick の画像と BENCH、KNOWHOW を記録。最大角度差 51.780°/tick は次周で検査。
- 2026-12-15 21:18 heartbeat　第2周完了。更新間隔・周期・振幅を順に比較。6° 超 1,729 → 0 / 46,080、振幅拡大後も最大 3.733°。画像 02〜04、BENCH、KNOWHOW を追記。
- 2026-12-15 21:20 heartbeat　第3周試作。姿勢で抵抗を変えた後に無風・一定風・そよ風を同条件で測定。採用候補 G は計 6 seed で貫通 0/192。既存 20 描画条件、接地・角度 8 項目、操作試験を通過。全 8 方式の 3 試行計時を開始。
- 2026-12-15 21:26 heartbeat　第3周完了。8 方式 × 3 試行の計時、比較画像 05〜08、BENCH と KNOWHOW を記録。採用方式は 54.02 FPS、p95 33.3 ms。3 回のビルドが一致。画像採取時のみ背景の Canvas 2D をソフトウェア描画に固定して、比較資料の 2 回の生成結果が一致。操作と画像の検査も通過。
- 2026-12-15 21:26 heartbeat　ad538a7 まで codex/c05 に push し、main 向け [PR #9](https://github.com/zan72122/astra-engine/pull/9) を作成。変更は challenges/c05/ 内と KNOWHOW.md への 7 項目 × 3 件の追記のみ。全コミットに生成バイナリがないことを確認。

STATUS: COMPLETED

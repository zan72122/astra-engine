# C02　水の圧力反復と渦の比較

Codex Cloud / NagiFX B 第3波　基点 `origin/main` の `ed72aea`　時刻 UTC

## Heartbeat

- 2026-12-14T08:23Z　最新 main に切替。ENGINE.md、KNOWHOW.md、BENCH.md、CHALLENGES.md、C02 の PLAN.md を読了。ルートの COMPARE.html は main の履歴にもないため、C01・C1 の両 COMPARE.html と KNOWHOW 07 の A1 比較表を確認した。
- 2026-12-14T08:24Z　A1 の tests/physics.cpp を追試。1,800 更新で最大 820.000122 px/s、非有限 0 / 9,331,200。C01 の 2 滴も 1,024 組合体、1 s で 1.9633 px。tests/browser.py の水は 3 s で 3,240 粒、白飛び 309 画素。共有版は変更せず、C02 内のビルドだけで格子を差し替える。
- 2026-12-14T08:25:08Z　第1周開始。D1 の波と A1 の強制入力で Jacobi 回数だけを変える。次に反復方式、最後に渦度拘束の強さを調べる。共通の判定は更新後の内点で |発散| > 1 /s、速度 > 820.001 px/s、表示では全色 255。
- 2026-12-14T08:29:26Z　第1周完了。J8→J16 で通常の発散 RMS が 0.51956→0.43977 /s。強制で上限件数が増えた。BENCH、KNOWHOW C02 B-1、実描画 2 組を記録。既存 11 条件は基点との全色飽和差 0。

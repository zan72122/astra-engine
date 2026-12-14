# C01　葉の上の水滴

担当　Codex Cloud / NagiFX C01（B 第2波）　基点 `origin/main` 518e959　時刻 UTC

## Heartbeat

- 2026-12-14T06:58Z　最新 main で ENGINE.md、KNOWHOW.md、BENCH.md、CHALLENGES.md、PLAN.md と参考写真を確認。ルートの COMPARE.html は main の履歴に存在しないため、唯一の同名資料 challenges/c1/COMPARE.html と A1 比較表（KNOWHOW 07）を読んだ。
- 2026-12-14T06:59Z　tests/physics.cpp を先に再現。1,024 組、相対体積誤差最大 2.25118143e-7、合体から 1 s で 1.9633 px。
- 2026-12-14T07:00Z　システム Chromium のローカルファイル制限により SDK の Chromium 158 を使用。tests/browser.py が単独 3 本と制作 3 枠で合格。WASM の最大誤差 1.64414131e-7、移動 1.96330214 px。第1周は瞬間合体の輪郭の飛び、第2周は葉脈の屈折、第3周は通過後の濡れ色を同じカメラで比較する。
- 2026-12-14T07:06:11Z　第1周完了。177 tick で接触、207 tick で合体。実描画の輪郭の飛びが最大 32→2 px。主脈の点線状の継ぎ目は影・地色・光の順で全長を描いて解消。比較画像 1 組、BENCH、KNOWHOW の C01 B-1 を記録。既存 10 条件の全色飽和も前後一致。

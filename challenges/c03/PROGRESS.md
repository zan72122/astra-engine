# C03　噴射の密度積分 ｜ Codex Cloud B 第5波

main の基点は `2ae2336f543d729fd58cc65d19ad38978bbaae0d`。時刻は UTC。

## Heartbeat

- 2026-12-14 10:46 heartbeat　PLAN、CHALLENGES、ENGINE、KNOWHOW、BENCH、C2 の実装・実測・比較資料を確認。直下の COMPARE.html は main と取得履歴にない。A1 記録 07、tests/browser.py、C2 の compare.html と各課題の比較資料で定義を確認。
- 2026-12-14 10:46 heartbeat　同じ C2 の補正済みバッチで ①密度から色への変換 ②疎な尾の連続性 ③画質と処理負荷 を順に比較する。先頭 80 断面の検査を保ち、81〜640 の途中の暗部と末端を分ける。
- 2026-12-14 10:48 heartbeat　C2 再ビルドは記録済みの SHA-256 と一致。強の 36 tick で白飛び 1,856、芯 411、先頭の穴 0、尾の暗区間 13 を再現。A1 の単独・並列と既存 17 条件を別コピーで検査し、飽和数と最長幅の差 0。
- 2026-12-14 10:51 heartbeat　第1周完了。密度積分で強 36 tick の白飛び 1,856→32、尾の 13 区間は変わらず。SwiftShader の計時、画像 01 と BENCH、KNOWHOW を記録。
- 2026-12-14 10:52 heartbeat　第2周完了。前後各 6 点で強 120 tick の穴 21→6、暗断面 133→37。無入力 D2 は終端が延びて穴が増加。画像 02、実測と KNOWHOW を追記。
- 2026-12-14 10:57 heartbeat　第3周試作。前後各 2 点と C2 の噴射光半径に連動する補正を実装。幅 320 px の制作画面の 9 px 超過を修正。停止ボタン、5 画角の単独・並列、保存・再読込、元の C2 との PNG 一致 9 条件を確認。
- 2026-12-14 11:00 heartbeat　第3周完了。強 120 tick の A→D で白飛び 1,806→14、穴 21→5 区間。強 36 tick のクエリ 28.06→59.70 ms。固定 33 条件＋別 seed 12 条件を検査。再ビルドと比較資料の再現、画像 4 組の表示を確認し、BENCH・KNOWHOW を追記。
- 2026-12-14 11:01 heartbeat　d7a946b まで codex/c03 に push し、main 向け [PR #7](https://github.com/zan72122/astra-engine/pull/7) を作成。差分は challenges/c03/ と KNOWHOW.md の 3 件の追記のみ。生成バイナリなし。実機 GPU 未測定と残る穴は [BENCH.md](BENCH.md) に記載。

STATUS: COMPLETED

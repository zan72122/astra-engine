# C03　噴射の密度積分 ｜ Codex Cloud B 第5波

main の基点は `2ae2336f543d729fd58cc65d19ad38978bbaae0d`。時刻は UTC。

## Heartbeat

- 2026-12-14 10:46 heartbeat　PLAN、CHALLENGES、ENGINE、KNOWHOW、BENCH、C2 の実装・実測・比較資料を確認。直下の COMPARE.html は main と取得履歴にない。A1 記録 07、tests/browser.py、C2 の compare.html と各課題の比較資料で定義を確認。
- 2026-12-14 10:46 heartbeat　同じ C2 の補正済みバッチで ①密度から色への変換 ②疎な尾の連続性 ③画質と処理負荷 を順に比較する。先頭 80 断面の検査を保ち、81〜640 の途中の暗部と末端を分ける。
- 2026-12-14 10:48 heartbeat　C2 再ビルドは記録済みの SHA-256 と一致。強の 36 tick で白飛び 1,856、芯 411、先頭の穴 0、尾の暗区間 13 を再現。A1 の単独・並列と既存 17 条件を別コピーで検査し、飽和数と最長幅の差 0。
- 2026-12-14 10:51 heartbeat　第1周完了。密度積分で強 36 tick の白飛び 1,856→32、尾の 13 区間は変わらず。SwiftShader の計時、画像 01 と BENCH、KNOWHOW を記録。
- 2026-12-14 10:52 heartbeat　第2周完了。前後各 6 点で強 120 tick の穴 21→6、暗断面 133→37。無入力 D2 は終端が延びて穴が増加。画像 02、実測と KNOWHOW を追記。

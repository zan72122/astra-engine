# C16 雨 × 反射/霧「雨のドック場面の環境VFX（上限測定用ベンチマーク）」
担当: Codex Cloud セッション（B第4波）
題材: CHALLENGES.md の C16。参考: refs/ref_mecha_rain_dock.jpeg。これは完成品づくりではなく、NagiFX の上限を測るためのベンチマークである。
CHALLENGES.md の指示: 反射用の描画先、濡れマスク、前後関係を扱う霧の3部品から始めること（現状はいずれも未実装: 反射・水たまりの部品なし、深度に応じた霧は0層）。
計測指標: 濡れ床・水たまりの反射ずれ、霧の層数、雨量別の p95 フレーム時間。
進め方: PDCA最低3周。各周で KNOWHOW.md へ追記（before/after比較画像＋確認方法つき）。PROGRESS.md に heartbeat と完了マーカー STATUS: COMPLETED。
完了条件: 完了前に担当ブランチ codex/c16 へ push し、PR を作るまでが仕事（push されていない完了は未完了）。

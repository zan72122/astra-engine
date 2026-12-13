# astra-engine — Astra独自エンジン + PDCAサイクル

GPT-6.3 Astra に独自ゲームエンジン環境を作らせ（A: ChatGPT Work マスターセッションで構築中）、
そのエンジンの上でサブセッションが PDCA を回してノウハウを共有し、全員でレベルアップする試行（B）。
元ネタ: X @yugen_matuni 氏の Astra 自作エンジン + PDCA 実践（2026-12-14 開始）。

## 運用（B: Codex Cloud）
- 実行環境: Codex Cloud / GPT-6.3 Astra / マックス、対象リポジトリはこのリポジトリ。
- チャレンジごとに担当フォルダを分ける（challenges/c1/, c2/, c3/, ...）。他人のフォルダと共有 index を上書きしない。
- 共有知見は KNOWHOW.md、計測は BENCH.md、課題一覧は CHALLENGES.md。ここが全セッションの同期点。
- ノウハウ共有は文章だけでなく before/after 比較画像 + 確認方法をセットにする。1件で見つけた同型の欠陥は他でも起きていないか横断確認し、数値で残す。
- 各タスクは PROGRESS.md（担当フォルダ内）に heartbeat と完了マーカー `STATUS: COMPLETED` を書く。
- 生成バイナリ（WASM等）はコミットしない。ソース・パラメータJSON・KNOWHOW・BENCH が資産。

## A（マスター）の成果の取り込み
ChatGPT Work 側の共有フォルダ /workspace/astra_engine_pdca/ で構築されたエンジン本体・ENGINE.md は、
むぎが回収してこのリポジトリへ移植する（2026-12-14 06:25 の確認ジョブ）。

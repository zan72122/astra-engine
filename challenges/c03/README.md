# C03　噴射の密度積分

[Before / After](COMPARE.html#p4) ／ [実測表](BENCH.md) ／ [横断検査](CROSSCHECK.md) ／ [進捗](PROGRESS.md)

## 同じ粒子で見比べる

1. リポジトリ直下で `python3 challenges/c03/build.py` を実行。Python 3 と Emscripten（EMXX または em++）を使う。生成先の `challenges/c03/work/C03.html` はオフラインで開ける。
2. WebGL 2 のブラウザで開き、右上の「強」→「1 秒」を押す。無入力 360 tick から論理座標 (840, 300) で 120 tick 押した 2,688 粒の状態で止まる。「無入力」「0.3 秒」はそれぞれ 360、396 tick。各ボタンは現在の設定と seed で最初から再生し直す。
3. 停止したままプルダウンで A と D を切り替える。噴射口の白い帯、左下に向かう尾の連続性と火線の太さを見る。方式だけを替えても時刻や粒子は変わらない。再生ボタンで自動飛行へ戻る。手動では押して加速し、ドラッグで移動する。
4. 弱は「弱」ボタンを押して同様に比較。D2 は制作画面の「JSON 読込」で [boost.json](../../presets/boost.json) を開く。HTML 保存は選択中の方式と各枠の設定を保持する。停止した tick は保持しない。

| 表示 | 描画の違い |
|---|---|
| A　粒子加算 | 第 1 波 C2 の最終版。長押しの光量補正を含む |
| B　密度積分 | RGBA16F に色と密度を合計し、高密度側を圧縮 |
| C　前後各 6 点 | B に加えて噴射軸の両側の密度を積分 |
| D　局所積分 | 初期表示。前後各 2 点を使い、噴射光の中心から離れるほど補正を弱める |

[ビルド](build.py) は C2 の出力先だけを C03 内に向け、同じ WASM・プリセット・背景を使う。C03 の HTML に [描画先](density.js)、[シェーダ](resolve.glsl)、[操作](controls.js) を組み込む。半精度描画非対応のときは A のみ。ここでの密度は描画用の重みの総和で、燃焼や 3D の体積散乱は計算しない。先頭 420 要素と続く HAZE は現在の C2 の並びに依存する。上流変更時は [plume.cpp](../c2/plume.cpp) と [core.cpp](../../src/core.cpp) を照合する。

## 検査を再現する

ビルド後、Python Playwright と Chromium を使って直下から順に実行する。必要に応じて CHROMIUM で実行ファイルを指定する。計時中は他の検査を走らせない。

```sh
python3 challenges/c03/verify.py
python3 challenges/c03/controls_test.py
python3 challenges/c03/report.py
python3 challenges/c03/bench.py
python3 challenges/c03/crosscheck.py
```

`work/` に checks.json、COMPARE.html、timing.json を出力。検査は 960×540、DPR 1、SwiftShader で実施する。ドライバーや Chromium の版により既存値との完全一致を満たさない場合がある。タイマー拡張非対応時は同期経過時間だけを使い、`invalid` がある試行のクエリは採用しない。[計時結果](results/time3.json) と [検査結果](results/checks.json) の数値は [実測表](BENCH.md) に対応する。

比較資料は HTML をローカルで開く。GitHub のコード表示では画像が展開されない。再生成した画像を確認後、`python3 challenges/c03/report.py --update` で追跡版も更新できる。

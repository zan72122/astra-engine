# C16　雨のドック

NagiFX A1 を使って環境 VFX の限界を測る実験。固定視点の構造物、荷役メカ、雨、霧と濡れ床を同じ WebGL 2 画面に描く。

[実測と限界](BENCH.md)　[Before / After](COMPARE.html)　[既存シーンの回帰検査](CROSSCHECK.md)　[進捗](PROGRESS.md)　[計画](PLAN.md)

## 開き方

1. リポジトリ直下から次のコマンドを実行。Bash、Emscripten の em++、Python 3 が必要。PATH にない場合は EMXX で指定する。この Cloud 環境では /workspace/.nagifx-sdk/em++ にも対応。
2. 出力された `challenges/c16/work/index.html` を WebAssembly と WebGL 2 対応ブラウザで開く。以降はサーバーもネットワークも不要。比較だけならビルドせずに [COMPARE.html](COMPARE.html) をローカルで開ける。

```bash
cd challenges/c16
./build.sh
```

既定は 4,800 粒/秒、64 層、接地行別の反射、表面の揺らぎ、雨の α 合成。起動時と雨量変更時に 3 秒まで進む。雨量はシミュレーション 1 秒あたりの発生要求。着水後は同じ粒子を 0.16 秒間の輪に使う。「棄却」はプールが満杯で作れなかった粒子の累計。無降雨でも床は濡れたまま。

「停止」して「3 秒へ戻る」を押し、以下の一つだけを切り替えて比較できる。「1 tick 進む」は 1/120 秒。濡れマスク表示では物体と雨を隠し、乾燥部を黒、濡れ床を緑、水たまりを黄で描く。

| 画像 | 雨量 | 霧 | 接地行ごとに反射 | 雨を α 合成 | 見る場所 |
|---|---:|---:|---|---|---|
| [01](COMPARE.html#p1) | 4,800 | 1 | オフ → オン | オフ | 右手前の柵の下 |
| [02](COMPARE.html#p2) | 4,800 | 1 → 64 | オン | オフ | 左の塔と奥のクレーン |
| [03](COMPARE.html#p3) | 24,000 | 64 | オン | オフ → オン | 右奥の照明と雨筋 |

## 再検査

上と同じディレクトリで実行する。Python Playwright と Chromium を使う。ブラウザは CHROMIUM で指定できる。計時は他の検査と並行しない。

```bash
python3 verify.py           # 反射の標点・霧の階調と遮蔽・雨量別の白飛び
python3 controls.py         # 操作・再現性・比較画像・横幅
node capacity.js --fine     # 同じ WASM で 30 秒の発生上限を測る
python3 bench.py            # 6 雨量 × 3 試行。全 RAF 間隔を work/bench.json に保存
python3 crosscheck.py       # 既存版の再ビルドと横断検査。Git 履歴が必要
```

比較資料を更新する場合は `python3 verify.py --compare`。各画像は同じビルドのキャンバスから直接取得し HTML に内蔵する。生成 WASM・単独 HTML・中間値は work/ に隔離する。検査時はビルドし直し、掲載の SHA-256 と一致しない場合はビルド環境と変更点を確認する。

## 共有部品と C16 の境界

- [rain.cpp](rain.cpp) から [A1 の実装](../../src/core.cpp) を取り込み、Scene のプール・乱数・Emitter::take・DT・draw と 12 float の描画要素を再利用。雨用の運動と着水は専用の更新関数。[streaks.js](streaks.js) は A1 の RGBA32F とインデックス方式を使い、雨筋・輪の描画と建物による遮蔽を追加。雨粒の深度で 3 枚の板を参照し、雨自体の透過率は距離別の固定値。霧の層を粒子ごとには積分しない。
- [yard.js](yard.js) と [loader.js](loader.js) は Canvas 2D で起動時に 5 枚の絵を作る。参考画像の読み込みや切り抜きはない。[renderer.js](renderer.js) は各フレームで鏡像を別ターゲットへ描き、床と物体を合成。雨はその後に重ねる。雨筋や波紋自体の鏡像はない。
- [maps.js](maps.js) の初期マスクは静的。[dock.glsl](dock.glsl) は粗さと移動するノイズで反射像を乱す。着水の輪と変位は独立しており、局所的な水深変化・蒸発・衝突した水滴ごとの屈折は扱わない。
- 共有の studio、プリセットと他のデモは未変更。雨量 10,000 超は C16 からの直接指定で、共有 JSON の許容範囲外。測定結果をそのまま他の機種や制作画面の上限に適用できない。

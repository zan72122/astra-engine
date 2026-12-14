# C2　ロケットブーストと噴射

[弱の JSON](presets/weak.json)　／　[強の JSON](presets/strong.json)　／　[比較画像](compare.html)　／　[実測と判定](BENCH.md)　／　[進捗](PROGRESS.md)

## 試す

リポジトリ直下で実行する。

```sh
python3 challenges/c2/build.py
```

生成された `challenges/c2/work/C2.html` をブラウザで開く。起動時は強。右上の **弱（Cruise）／強（Boost）** で切り替える。押して増速、ドラッグで移動、離すと自動飛行に戻る。スペースで一時停止し、右下のステップボタンで 1/120 秒進める。画面の FPS は停止中も更新される。

- **制作画面** で色や発生量を調整し、JSON の編集・読込・保存と単独 HTML 保存ができる。切替ボタンは D2 枠を選択し、対応する JSON にリセットして 360 tick 進める。前の設定を残すには切替前に保存する。プリセット間の補間は行わない。
- **ビルドせずに** 試すには、既存の [studio.html](../../studio.html) で D2 を選び、上記 JSON を片方ずつ「JSON 読込」で適用する。NagiFX の強弱・長押し・編集を確認できる。機体、軌道背景、芯の長さの連動と減光は C2 専用ビルドに含まれる。
- ビルドには Python 3 と Emscripten が必要。コンパイラは `EMXX`、PATH 上の `em++`、この環境の `/workspace/.nagifx-sdk/em++` の順。起動時には WebAssembly と WebGL 2 が必要。配布用 HTML はオフラインで動作し、生成物は Git の対象外。
- [plume.cpp](plume.cpp) は A1 の `src/core.cpp` と同じ翻訳単位でビルドする。発生・力・寿命・固定更新・入力・描画バッチは NagiFX を使用する。描画時に boost だけ `c2Render(alpha, 0)` を呼び、他の属性はそのまま。UI は [c2.js](c2.js) と [c2.css](c2.css)、機体は [craft.svg](craft.svg)、背景は [space.glsl](space.glsl)。共有ソースは読み取り専用で利用する。

## Unity Particle System との対応

ファイルは NagiFX の `style: "boost"` 用。以下は Unity の Particle System モジュール、スクリプトでのプロパティ名、移植時の単位の対応。Unity の Prefab への自動変換や実機上の一致は未検証。NagiFX の座標は 1280 × 720、右と下が正。Unity の Y 軸を上向きに取る場合は符号とワールド単位を換算する。

| NagiFX JSON | Unity Particle System | 弱 | 強 | 解釈 |
|---|---|---|---|---|
| `rateOverTime` | Emission / `emission.rateOverTime` | 640 | 1840 | 粒/秒、無入力・発生量 1 倍 |
| `startLifetime` | Main / `main.startLifetime` | 0.32–0.82 | 0.48–1.16 | 秒、2定数間の乱数 |
| `startSpeed` | Main / `main.startSpeed` | 285–680 | 680–1370 | 論理 px/s、2定数間の乱数 |
| `startSize` | Main / `main.startSize` | 1.2–3.5 | 1.35–4.1 | 論理半径、材質別の倍率あり |
| `spread` | Shape / `shape.angle` | 8° | 10° | 片側の角度。A1 の噴射では乱数に応じ 1.98 倍か 0.68 倍 |
| `drag` | Limit Velocity over Lifetime / `limitVelocityOverLifetime.drag` | 0.78 | 0.36 | 1/s。NagiFX は速度に exp(−drag × dt) を乗算 |
| `gravity` | Main / `main.gravityModifier` に相当 | [0, −46] | [0, −65] | NagiFX は直接加速度、px/s²。Unity は重力に掛ける倍率 |
| `wind` | Force over Lifetime / `forceOverLifetime.x`, `.y` | [−32, −8] | [−56, −10] | px/s² |
| `sizeOverLifetime` | Size over Lifetime / `sizeOverLifetime.size` | 4キー | 4キー | [寿命比, 倍率] の線形補間 |
| `colorOverLifetime` | Color over Lifetime / `colorOverLifetime.color` | 5キー | 5キー | [寿命比, 色, 強度]。色とアルファのキーに対応、加算合成 |
| `seed` | `randomSeed`、`useAutoRandomSeed=false` | 73123 | 73123 | NagiFX 内で再現用。エンジン間で乱数列は異なる |

`controls` は NagiFX の倍率 [発生量, 渦と変形, 発光, 流体追従]。両設定とも `fields`・`colliders` は空、`fluidCoupling` は 0。A1 の長押しは発生量・初速を追加で増やす。C2 では初速と寿命の各中点、抗力から芯の長さを計算し、発生が止まれば芯の描画を止める。発生済みの火花は寿命まで動く。押下時の光量補正は粒子の寿命比 1/3 で終了する。演出用の近似で、流体や燃焼の物理シミュレーションは行わない。

## 再検査

ビルド後、リポジトリ直下で実行する。検査だけ Python Playwright と Chromium を使う。以下の `CHROMIUM` は計測した環境の例。未指定なら PATH 上の Chromium を探す。

```sh
export CHROMIUM=/workspace/.nagifx-sdk/qa/bin/chromium
python3 challenges/c2/verify.py
python3 challenges/c2/report.py
python3 challenges/c2/bench.py
```

再現結果は `challenges/c2/work/` に生成する。検査の数値は `checks.json`、比較は `compare.html`、3試行の速度は `timing.json`。固定時点の画像と実時間の計測を分け、計測中は他の負荷試験を走らせない。採用時の条件・結果・残課題は [BENCH.md](BENCH.md) に記録した。

採用した数値は [results/checks.json](results/checks.json) と [results/timing.json](results/timing.json) に保存した。比較資料を改訂する場合は、再検査して画像と数値を確認したあと、`python3 challenges/c2/report.py --update` で C2 内の `compare.html` も更新できる。

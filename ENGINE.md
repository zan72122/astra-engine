# NagiFX（ナギ・エフエックス）

**名前の由来**　「凪」の静かな面から、ひとつ触れるだけで流れや光が立ち上がる。短く呼べる Nagi に、視覚効果を示す FX を合わせた。仮名は同名の既存ゲームがあったため変更した。今回調べた範囲で同名の有名エンジンは見当たらなかった。商標調査は行っていない。

A1　｜　2026-12-14 JST　｜　C++17 / WebAssembly / WebGL 2　｜　共有ルート `/workspace/astra_engine_pdca/`

## 最初の1〜3分で新しい演出を試す

1. [studio.html](studio.html) をブラウザで開く。下の3枚は同時に動く。選択した演出が上に拡大され、右に編集項目が出る。クリック、タップ、数字キー1〜3で切り替える。
2. たとえばD3を選び、発生量を0.65倍、渦を0.35倍、発光を0.85倍にする。左端の色を淡い桃色に変え、主画面でゆっくり円を描く。再生速度は1、0.5、0.25倍。停止中は1ステップずつ進められる。
3. 「JSON」で `name` を `Peach Trail`、`gravity` を `[0,-28]` にし、「適用」または⌘/Ctrl＋Enter。設定を変えた効果がすぐ見える。別のスロットに元の [stars.json](presets/stars.json) を読み込めば、元の配色と並べられる。
4. 「JSON 保存」でパラメータ、「HTML 保存」で選択中の演出から始まる単独HTMLを書き出す。後者は他の2スロットの適用済み設定も含む。ブラウザを閉じる前に保存する。画面の初期値は開いたファイルに埋め込まれた値。ブラウザからソースファイルを直接上書きしない。

この時間は既存の演出を派生させる作業の目安。新しい描画方式、複雑な素材、C++設計を数分で完成できるという計測結果ではない。

| 単独デモ | 目で見るところ | 操作 |
|---|---|---|
| [D1_water.html](demos/D1_water.html)　Tidal Bloom | 波の帯の周囲を運ばれる飛沫と泡 | 渦をドラッグ。流体の影響を0と1で比べる |
| [D2_boost.html](demos/D2_boost.html)　Solar Drive | 明るい噴射核、伸びる火線、遅れて散る火花 | 長押しで増速し、噴射口を移動 |
| [D3_stars.html](demos/D3_stars.html)　Wish Parade | 虹色の軌跡、瞬く星、薄い泡 | なぞって発生源を動かす。離すと自動軌道へ戻る |

各HTMLはダブルクリックでも動く。サーバー、ネット接続、画像、音源、CDN、別のWASMファイルは不要。WebAssemblyとWebGL 2に対応するブラウザが必要。単独表示からは「制作画面」またはEscで戻る。単独時は他のスロットの計算を止める。

## ビルド

プロジェクト直下で次の1コマンドを実行する。

```bash
./build.sh
```

Bash、Python 3、Node.jsを含むEmscripten SDK（em++）を使う。外部のゲームエンジン、描画ライブラリ、npmパッケージ、アセット取得は不要。Macでは導入済みのemsdkの環境を有効にしたシェルで実行する。EMXXでコンパイラを指定できる。今回のLinux環境ではPATHにem++がないため、Debian版3.1.69の専用コンパイラをユーザー領域に用意した。build.sh は通常のem++を優先し、なければこの環境の専用コンパイラを探す。配布ZIPにSDKは含めていない。

- `src/core.cpp` と `src/nagifx.hpp` を `-std=c++17 -O3 -fno-exceptions -fno-rtti --no-entry -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216` でWASMに変換。C++側の公開関数はC ABIで出力する。
- `src/studio.html` に `src/studio.js`、`src/gpu.js`、3つのJSON、Base64のWASMを埋め込む。実行時にファイルを取得しない。4つのHTMLは起動スロットだけが異なる。ビルド時の中間WASMは終了時に削除。
- 永続的に改修する場合は `src/`、`presets/` を編集する。ビルドで更新されるのはルートの制作画面と `demos/` の既定3本。派生HTMLは別名にする。C++変更時はビルド後にページ再読込。JSON編集はブラウザ内で即時反映できる。

## 実装の境界

| 部品 | 設計と制約 |
|---|---|
| 時間 | requestAnimationFrameで可変描画。経過秒を蓄積し1/120秒ずつ更新。1描画の追いつき上限は0.1秒＝12ステップ。低FPS時には実時間より遅くなる。前後の粒子位置を線形補間。初期状態は360ステップ進め、再スタートは0から。 |
| 状態 | 各スロットに同じコンパイル済みWASMの別インスタンスを作る。各16 MiBの線形メモリ。乱数はxorshift32。粒子上限12,000、描画要素上限31,000。死亡時は末尾と入れ替える。 |
| 入力 | Pointer Eventsとpointer captureでマウスとタッチの第一接点を受け取る。表示の倍率・中心を逆変換して1280×720の論理座標へ戻す。右と下が正。 |
| 発生 | 小数の発生残高を次回に持ち越す。初速・寿命・大きさは一様分布。移動区間の内部で発生位置を補間。ボタンを押すと短い追加発生。 |
| 力と接触 | 重力、風、局所の渦と正負の引力、指数ドラッグ。床・円・軸平行箱のめり込みを法線方向に補正。反発係数で法線速度を反転し、摩擦で接線速度を減衰。離散判定なので極端に薄い物体を高速で通過し得る。 |
| 流体 | D1の96×54の速度格子を60 Hzで更新。逆追跡、双線形補間、発散計算、Jacobi圧力反復8回、圧力勾配の減算。領域端は速度0。流線に沿う入力とドラッグで速度を注入し、粒子を流れに追従させる。青い主帯は手続き曲線を速度で変形する。自由表面の解法や液量保存は含まない。 |
| 描画 | C++が四角形の座標、法線、色、材質を生成。WebGL 2が1つのコンテキストで各表示領域を描く。位置・材質・色の12個のfloatをRGBA32Fテクスチャの3テクセルに詰め、固定インデックスで一括描画する。各粒は点・光芒・線・泡などを数式で描く。光は加算合成。画面の長辺やDPRに応じ総画素数を約225万までに制限。 |
| 水滴の実験 | `Drop` は接触する球2個を体積加重で統合する別部品。静止閾値は経験式。デモの泡とは独立。検査結果は [BENCH.md](BENCH.md)。 |

## Unity / Houdini と JSON の対応

概念・単位を移し替えるための表。UnityのPrefabやHoudiniのHIP、ノードグラフの読み書きには対応しない。とくに重力と風はNagiFX内では加速度で指定する。

| NagiFX のキー | Unity Particle System | Houdini | 形式・解釈 |
|---|---|---|---|
| rateOverTime | Emission / Rate over Time | POP Source / Const. Birth Rate | 粒/秒、0〜10,000 |
| startLifetime | Main / Start Lifetime | Life Expectancy ± Life Variance | [最小,最大]秒。中点と半幅に変換 |
| startSpeed, spread | Start Speed と Shape の Angle | Velocity と Variance | [最小,最大]px/s、広がりの片側角度°。噴射方向は演出依存 |
| startSize | Main / Start Size | pscale | [最小,最大]の論理半径。材質ごとの倍率あり |
| gravity | Gravity Modifierに相当する効果 | POP Force | [x,y] px/s² |
| wind | Force over Lifetime | POP Wind / Force の近似 | [x,y] px/s²の一定加速 |
| drag | Limit Velocity over Lifetime / Drag | POP Drag | 1/秒。速度に exp(−drag × dt) を掛ける |
| sizeOverLifetime | Size over Lifetime | pscale と寿命ランプ | [寿命比,倍率]のキー列 |
| colorOverLifetime | Color over Lifetime | Cd、Alpha と寿命ランプ | [寿命比,"#RRGGBB",強度]のキー列。D3は虹の色も乗算 |
| fields | External Forces / Force Field | POP Attract、POP Axis Force | center、radius、attraction（正で引力、負で斥力）、vortex（正で時計回り）。最大8個 |
| colliders | Collision / Bounce・Dampen | POP Collision Detect / Response | floor・circle・box。反発bounceと摩擦frictionは0〜1 |
| fluidCoupling | 速度場への追従に相当 | POP Advect by Volumes に相当 | 0〜40。0なら格子を更新しない。格子への注入経路は水向け |
| controls | 公開する倍率 | ノード上の調整用パラメータ | [発生量,渦と変形,発光,流体追従]の4倍率、各0〜2。渦の倍率は局所引力にも掛かる |

キー列は2〜8点、寿命比0〜1で厳密な昇順、点間は線形補間。nameは32文字以内、styleはwater / boost / stars、seedは1〜2,147,483,647の整数。設定ファイルはUTF-8、64 KiB以内。初期値は [water.json](presets/water.json)・[boost.json](presets/boost.json)・[stars.json](presets/stars.json)。JSONを一式検証してから適用する。未知のキーは動作を変えない。

例えば床・円・箱の設定は次の配列を既存JSONの colliders に入れる。centerは床ではyだけが有効。halfSizeは円では最初の値が半径、箱では半幅と半高。衝突面そのものは描かない。

```json
[
  {"type":"floor","center":[0,610],"halfSize":[0,0],"bounce":0.5,"friction":0.15},
  {"type":"circle","center":[540,370],"halfSize":[90,90],"bounce":0.8,"friction":0.1},
  {"type":"box","center":[850,530],"halfSize":[110,26],"bounce":0,"friction":0.03}
]
```

発生源の軌道・主帯・核・虹はstyle別のC++コード。発生量を0にしても装飾は残る。新しい材質や経路は `Scene::emit`、`Scene::frame`、必要に応じてフラグメントシェーダを拡張する。

用語を照合した一次資料　[Unity Main](https://docs.unity3d.com/ja/2020.2/Manual/PartSysMainModule.html) ／ [Unity Emission](https://docs.unity3d.com/ja/6000.0/ScriptReference/ParticleSystem.EmissionModule.html) ／ [SideFX POP Source](https://www.sidefx.com/docs/houdini/nodes/dop/popsource.html)

## 計測と検査

各描画で `window.__engineReady`（初回描画後true）、`window.__particleCount`（選択中の生存粒子のみ）、`window.__fps`（約0.5秒以上の窓で計算し毎フレーム代入、最初の窓は0）を更新。停止時のFPSは描画頻度。C++の固定更新数は `NagiFX.core.ticks()`。

```js
NagiFX.select(2, false)
const p = NagiFX.preset
p.gravity = [0, -28]
NagiFX.apply(p)
NagiFX.pause(true)
NagiFX.core.advance(120)
```

- `tests/physics.cpp` は標準C++17だけで実行できる。例は `c++ -std=c++17 -O2 tests/physics.cpp -o /tmp/nagifx-check && /tmp/nagifx-check && rm /tmp/nagifx-check`。
- 任意の自動検査にはPython PlaywrightとChromiumを使う。環境変数 CHROMIUM で実行ファイルを選べる。機能検査は `python3 tests/browser.py`、実測は `python3 tests/browser.py --bench`。ビルドとデモはこの検査環境に依存しない。
- [比較資料](COMPARE.html) ／ [基準値と限界](BENCH.md) ／ [共有手順・記録](KNOWHOW.md) ／ [次の実験](CHALLENGES.md)

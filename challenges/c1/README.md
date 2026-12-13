# C1　水のゆくえ

バケツを傾けると水が石畳に落ち、薄い膜になって広がる。最後の飛沫が落ちた後も水際が進み、やがて空の映り込みが消え、目地をまたいで染みが残る。12 秒で停止し、再生するまで最後の状態を保つ。

[描画の比較 4 組](COMPARE.html)　／　[計測条件と実測値](BENCH.md)　／　[進捗](PROGRESS.md)　／　[課題](PLAN.md)

## 再生する

リポジトリ直下から、C1 だけをビルドする。

```bash
./challenges/c1/build.sh
```

Bash、Python 3、Emscripten の em++ が必要。必要に応じて `EMXX` に em++ のパスを指定する。生成される `challenges/c1/C1.html` を WebGL 2 と WebAssembly が使えるブラウザで開く。ネット接続、サーバー、外部アセットは不要。ビルドで生成した WASM とそれを含む HTML は Git の対象外。

| 操作 | 動作 |
|---|---|
| 画面、再生ボタン、Space | 一時停止と再生。終端では先頭から再生 |
| 戻る矢印のボタン、R | 先頭から再生 |
| コマ送り、左右キー | 停止して 1/120 秒ずつ移動。コマ送りボタンは前進のみ |
| 時間バー | ドラッグした時刻で停止。逆方向にも移動できる |
| こぼす / 広がる / 染み込む / 濡れ跡 | 指定区間から再生。吸水は着水直後から進む |
| 1× | 0.5×、0.25×、1× の順に切り替え |

動きを減らす設定の端末では停止状態で始まる。吸水は累積放出量のうち床が吸った割合。粒数は現在飛行中の粒子数で、着水後はセルの量に移る。表示中の FPS は 0.5 秒以上の窓で更新し、停止時には「–」にする。

## NagiFX との接続

- [spill.cpp](spill.cpp) から [NagiFX の共有ヘッダ](../../src/nagifx.hpp) を直接参照し、`nq::Emitter::take`、`Emitter::birth`、`Random`、`V`、`DT` を使う。固定刻みで放出位置を補間し、床面座標と高さをもつ粒子を重力で落とす。二次飛沫の量も収支に含む。
- 床は 208×156 の水柱。隣接する水面の高低差と前の流量から辺ごとの移動量を更新する。各セルの流出を手持ち量で制限し、浸透分を水深から引いて累積吸収量へ移す。水深と吸収量を独立に保持するので、水面が引いた場所にも濡れ跡が残る。
- [garden.js](garden.js) で石と空のテクスチャを初回に生成。[surface.js](surface.js) が水深、吸収量、流量、着水時刻と位置から屈折・反射・波紋・濡れ色を描く。[pail.js](pail.js) は同じ WASM の姿勢と粒子を使って、バケツと水流を投影する。
- [app.js](app.js) が時刻と計測を管理。`window.__engineReady`、`window.__particleCount`、`window.__fps` と `NagiFX.core.ticks()` を公開。`NagiFX.frame(192)` で 1.6 秒に固定し、`NagiFX.stats()` で生存数・水量・セル数を読める。
- 専用シーンとして独立している。A1 の制作画面や JSON プリセットは変更していない。吸水係数、バケツの軌道と中の水位は演出用。実物の容量や材質を校正した物理モデルではない。濡れ跡の蒸発は扱わない。

## 検査する

```bash
cd challenges/c1
./build.sh
c++ -std=c++17 -O3 -Wall -Wextra check.cpp -o work/check
work/check
python3 verify.py
python3 verify.py --bench
```

ブラウザ検査には Python Playwright と Chromium が必要。必要に応じて `CHROMIUM` で実行ファイルを指定する。比較画像を更新するときだけ `python3 verify.py --compare` を使う。検査前に C1 をビルドし直す。

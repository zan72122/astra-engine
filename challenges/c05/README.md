# C05　風に舞う葉

[実描画の比較](COMPARE.html#p1) ／ [実測と判定式](BENCH.md) ／ [既存属性の再検査](CROSSCHECK.md) ／ [進捗](PROGRESS.md)

夕暮れの森で 32 枚の葉が表裏を返しながら風に乗り、地面で滑って寝る。採用した G は seed 72122 で貫通 0/32、角度の最大段差 3.733°/tick。固定 120 Hz の 12 秒を、同じ初期値から何度でも比較できる。

## 見る・操作する

**静止画** はこのフォルダの [COMPARE.html](COMPARE.html) をローカルで開く。WebGL の実描画を埋め込んだ。画像をクリックすると大きく表示できる。GitHub では HTML のソースが表示される。

**動かす場合** は Bash、Python 3、Emscripten の em++ を用意してリポジトリ直下で次を実行する。PATH 外なら環境変数 EMXX にコンパイラのパスを指定する。

```sh
bash challenges/c05/build.sh
```

生成された `challenges/c05/work/index.html` を WebAssembly と WebGL 2 対応ブラウザで開く。生成後はオフラインで動く。初期状態は G、360 tick（3 秒）。OS で動きを減らす設定の場合は停止して始まる。

- 右の方式を押すと、現在の seed と時刻を保ち、初期状態から計算し直して停止する。縦長画面では選択欄が下に回る。スライダーで時刻変更、右向きのコマ送りで 1 tick。速度は 1、0.5、0.25 倍。左端の矢印で 0 tick からやり直す。
- 下段の貫通と最大段差は先頭から現在時刻までの累計と最大値。1,440 tick で全試行を読める。等速再生はその次に初期配置へ戻る。1 周の最後と次の先頭は別の試行として扱う。
- 乱数 seed は 1〜2,147,483,647 の整数。変更を確定すると全方式が新しい seed を共有する。装飾用の背景は固定。

| 比較 | 停止位置 | 確認すること |
|---|---:|---|
| [A → B](COMPARE.html#p1) | 431 tick | 左下の黄葉の先が地面の明るい線を越えるか |
| [B → C](COMPARE.html#p2) | 359 → 360 | コマ送りで太陽の左上の葉が急に細くなるか |
| [C → D → E](COMPARE.html#period) | 360 | 周期を延ばしたときの角度差、振幅を広げたときの裏面 |
| [E → F](COMPARE.html#p3) | 360 | 抵抗で葉の高さが変わり接地数が 5 → 4 になるか |
| [H → F → G](COMPARE.html#still) | 540 | 無風・一定風・そよ風で同じ葉がどこまで右へ流れるか |

## 構成と追試

[落下モデル](leaf.cpp) は A1 の `nq::Random`、ベクトル、固定刻みを利用。湾曲したメッシュを傾け、長軸周りにも回転して正射影する。[WebGL 2 描画](renderer.js) は葉脈と表裏の色を計算し、[静止背景](grove.js) と影を含む固定インデックスの一括描画を行う。[再生](app.js) は可変描画に対し 1 フレーム最大 12 tick。角度と貫通の検査は更新ごとに行い、A1 の `__engineReady`、`__particleCount`、`__fps` も公開する。

ビルド後、Python Playwright と Chromium で順に実行する。必要に応じて CHROMIUM に実行ファイルのパスを指定する。横断検査には基点の Git 履歴と C++17（CXX で指定可）も必要。

```sh
cd challenges/c05
python3 verify.py
python3 report.py
python3 controls_test.py
python3 crosscheck.py
python3 bench.py
```

- [検査](verify.py) は 8 方式 × 6 seed を各 1,440 tick 進め、[判定](measure.js)で接地、角度、初期状態、一括・分割更新を照合する。既定 seed は画像と 360 tick の同期時間も取得。[計測値](results/checks.json)の extra は追試 5 seed の G を掲載。
- [比較資料の生成](report.py) は work/checks.json と WebP データから work/COMPARE.html を再構成する。[操作試験](controls_test.py) は単独 HTML と追跡版の比較資料を開き、操作・表示幅・画像を確認する。
- [横断検査](crosscheck.py) は既存版の一時コピーを work/ 内でビルドする。[計時](bench.py) は他の検査を終えた後に単独で実行し、work/timing.json に [全試行](results/timing.json) と同じ形式で保存する。環境により画像と時間は変動する。

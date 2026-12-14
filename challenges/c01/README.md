# はっぱと しずく ｜ C01

[参考写真](../../refs/ref_leaf_droplets.jpeg)のように斜めに伸びた葉の上で、小さな水滴が二つくっつき、葉先に向かって転がる。葉脈が曲がって見えるところと、後ろに残る濃い緑の跡を探してみよう。

[比較画像 3 組と目盛り](COMPARE.html) ／ [計測条件と結果](BENCH.md) ／ [他の属性の検査](CROSSCHECK.md) ／ [進捗](PROGRESS.md)

## 動かす

リポジトリ直下から以下を実行する。Bash、Python 3、Emscripten の `em++` が必要。コンパイラの場所は `EMXX` で指定できる。

```sh
cd challenges/c01
./build.sh
```

生成された `work/index.html` を WebGL 2 と WebAssembly 対応のブラウザで開く。この HTML だけで動作し、外部の画像、通信、サーバーは不要。ビルド不要の比較資料は `COMPARE.html` をローカルで開く。

- **はっぱをなぞる**　指やマウスで葉脈を右上から左下になぞると、滴が指の位置まで進んで止まる。逆になぞると濡れた跡も巻き戻る。
- **くっつくところ**　接触の 25 tick 前から 1/4 倍で再生する。カメの「ゆっくり」を押すと等速に戻る。
- **下の操作バー**　左から再生と停止、はじめから、ひとコマ進む。つまみで 0〜9 秒の好きな位置に移動する。左右の矢印キーでもつまみを 1 tick ずつ動かせる。端末で視差効果の低減を指定した場合は停止して始まる。

## 仕組みと転用範囲

- [drops.cpp](drops.cpp) は共有の [nq::Drop](../../src/nagifx.hpp) をそのまま使う。上側だけ傾斜を強めて接触させ、接触位置と入射速度を保持したまま液橋を描く。30 tick 後に `merge` し、体積加重で引き継いだ速度で `roll` を続ける。合体後の半径は約 6.30 で、付着の閾値 500/r は約 79.37。小滴を止めていた 85 の斜面でも進む。葉先側は 92、座標 30 で止める。子ども向けの遊びでは `core.joined()` の時刻を合体音や得点の契機に使える。
- [leaf.js](leaf.js) は固定 seed で葉、枝分かれした葉脈、細かな凹凸、背景の木漏れ日を一度描いてテクスチャにする。周囲の小さい露は背景の一部。動くのは主役の 2 滴だけ。写真の画素は使わない。
- [render.js](render.js) と [water.glsl](water.glsl) は 2 球の距離場を滑らかにつなぎ、合体後に減衰する振動と、水面法線による屈折を描く。濡れ色は接触履歴から作り、屈折で見える部分にも適用する。液橋や接触角は演出用の近似。実測した表面張力係数や蒸発速度を解くモデルではない。
- [app.js](app.js) は 120 Hz で更新する。1 フレームの追いつき上限は 0.1 秒。なぞる操作は既定の運動を時刻でたどる。自由な方向へ力を加えたり、滴を増やしたりする機能は含まない。

## 再検査

C01 ディレクトリで実施。ブラウザ検査には Python Playwright と Chromium を使う。必要に応じて環境変数 `CHROMIUM` に実行ファイルを指定する。Cloud の SDK 版は C01 のスクリプトが自動で選択する。

```sh
mkdir -p work
c++ -std=c++17 -O2 ../../tests/physics.cpp -o work/physics && work/physics
CHROMIUM=/workspace/.nagifx-sdk/qa/bin/chromium python3 ../../tests/browser.py
c++ -std=c++17 -O2 -Wall -Wextra check.cpp -o work/check && work/check
./build.sh
python3 verify.py
python3 crosscheck.py
```

`verify.py --compare` は同じ検査に加えて比較用 HTML を作り直す。画像は実際の描画から採り、単独 HTML の SHA-256 をページに記録する。`crosscheck.py` は `518e959` と作業ツリーから他の属性を一時複製にビルドする。共有デモの上書きは行わない。

開発者コンソールでは `NagiFX.frame(185)` で停止して液橋を確認できる。対照は `NagiFX.frame(185, {bridge:false, lens:false, wet:false})`。引数は 0〜1080 の整数 tick、各機能の既定値は true。

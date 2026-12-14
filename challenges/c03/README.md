# C03　噴射の密度積分

[比較画像](COMPARE.html) ／ [実測表](BENCH.md) ／ [横断検査](CROSSCHECK.md) ／ [進捗](PROGRESS.md)

リポジトリの直下で次を実行する。

```sh
python3 challenges/c03/build.py
python3 challenges/c03/verify.py
python3 challenges/c03/report.py
python3 challenges/c03/bench.py
python3 challenges/c03/crosscheck.py
```

Python 3 と Emscripten（EMXX または em++）で C2 を C03 の work 内にビルドし、その HTML にだけ描画方式と切替欄を加える。共有ソースや C2 のファイルは更新しない。検査には Python Playwright と Chromium が必要。必要に応じて CHROMIUM で実行ファイルを指定する。計時中は別の検査を走らせない。

`challenges/c03/work/C03.html` を WebGL 2 で開く。右上で強・弱を選び、画面を長押しして加速する。一時停止して方式を切り替えると同じ粒子を比較できる。浮動小数点描画非対応のときは加算のみ。検査の再生成先は work 内の checks.json、COMPARE.html、timing.json。比較資料を更新する場合のみ `report.py --update` で追跡版に反映する。

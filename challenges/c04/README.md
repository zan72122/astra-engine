# C04　雷の分岐ラインを変位させる

[Before / After 画像](COMPARE.html#p3) ／ [実測と判定式](BENCH.md) ／ [既存 19 条件](CROSSCHECK.md) ／ [進捗](PROGRESS.md)

**採用した設定** は確率分岐・中点の補間・親の到達後に伸長。seed 72122 の全長表示では一次枝から三次枝まで計 58 本。根元から親の折れ線までの最大距離は伸長中も 0 論理 px だった。

## 画面で確かめる

画像だけを見る場合は [COMPARE.html](COMPARE.html) をローカルで開く。画像は実描画から取得して HTML に埋め込んだ。GitHub のコード表示では展開されない。

動かす場合はリポジトリ直下で次を実行し、生成された `challenges/c04/work/index.html` を WebGL 2 対応ブラウザで開く。Bash、Python 3、Emscripten が必要。必要に応じて `EMXX` で em++ を指定する。生成後はオフラインで動く。

```sh
bash challenges/c04/build.sh
```

1. 初期設定は seed 72122、360 tick（3 秒）から再生。OS で動きを減らす設定にしていると停止で始まる。雷の明滅があるため、静止画を見る場合は比較資料を使う。
2. 「同じ時刻で比較」で条件を選び、Before / After を交互に押すと、同じ seed の指定時刻で止まる。seed を変えたときも各組で共通。画面下の「未接続 / 分岐」はその時刻に描いた本数。枝がまだないときは「— / 0」と表示する。
3. 手動で「生成方法」「中点の変位」「伸び方」を個別に変更できる。停止中なら時刻は変わらない。スライダーでシーク、「+1 tick」で 1/120 秒進む。再生速度は 1、0.5、0.25 倍。伸長は 144 tick ごとに繰り返し、3 回で最初の乱数列に戻る。

| 比較 | 時刻 | 見る場所 |
|---|---:|---|
| [01 根元](COMPARE.html#p1) | 360 tick | 右上の枝をたどり、主幹と離れた根元が戻るか |
| [02 密集](COMPARE.html#p2) | 360 tick | 右下で先端が固まっていた場所と細枝の本数 |
| [03 伸長](COMPARE.html#p3) | 24 tick | 画面下の主幹がまだ無い場所。After で 72 tick に進めると全枝を確認できる |
| [04 ゆらぎ](COMPARE.html#p4) | 35 tick | 各方式で「+1 tick」を押し、36 tick に変わるときの折れ目の動き |

## 実装と再現

[生成](bolt.cpp) は NagiFX のベクトル・乱数を使う。分岐候補は時間変位前の形に固定し、表示する根元はその時刻の親線から取る。[描画](renderer.js) は両端を丸めた線分を A1 と同じくテクスチャと固定インデックスで一括描画。継ぎ目で二重に光らないよう芯と光の強さをそれぞれ最大値で合成し、[背景](sky.glsl) に重ねる。雲と稜線は初回に生成して再利用。電場や大気中の放電を物理計算するものではない。

ビルド後、Python Playwright と Chromium を使う。必要なら `CHROMIUM` に実行ファイルのパスを指定する。計時は他の検査が終わってから単独で行う。

```sh
cd challenges/c04
python3 verify.py
python3 report.py
python3 controls_test.py
python3 crosscheck.py
python3 bench.py
```

- [検査](verify.py) は 9 条件と更新境界、2 方式の伸長各 144 時点を描き、[経路と時間変化](checks.js) を検査する。`work/checks.json` と WebP のデータ URI から [比較資料](report.py) を `work/COMPARE.html` に再生成。`python3 report.py --update` で追跡版に反映できる。版や描画環境によって画素数や画像のハッシュは変わり得る。
- [操作試験](controls_test.py) は比較 4 組、停止・ステップ・再開、seed、画面幅 320〜1440 px、比較画像の読込と拡大を検査。[横断検査](crosscheck.py) は着手前のコミットを参照できる Git 履歴が必要。
- [計時](bench.py) は同じフレームの同期時間と、別ページでの等速再生 8 条件 × 3 試行を `work/timing.json` に記録。今回の [検査値](results/checks.json) と [試行別の値](results/timing.json) を添付した。生成物は `work/` に閉じ、共有版は変更していない。

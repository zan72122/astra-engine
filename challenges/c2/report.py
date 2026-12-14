"""Assemble the comparison from actual WebGL captures produced by verify.py."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--update', action='store_true', help='replace the C2 comparison in the repository')
args = parser.parse_args()
work = Path(__file__).resolve().parent / 'work'
data = json.loads((work / 'checks.json').read_text())
parts = ['''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NagiFX ｜ C2 噴射の比較</title>
<style>
*{box-sizing:border-box}body{margin:4vw auto;max-width:1500px;padding:0 4%;background:#0b101a;color:#ecf2fa;
font:16px/1.7 system-ui,sans-serif}h1,h2{line-height:1.4}h2{margin:2.2em 0 .4em;border-top:1px solid #39475e;padding-top:1em}
b,a{color:#ffb579} p,figcaption{color:#b9cadc}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,430px),1fr));gap:14px}
figure{margin:0;min-width:0}article:has(figure:nth-child(3)){grid-template-columns:repeat(3,1fr)}
@media(max-width:880px){article:has(figure:nth-child(3)){grid-template-columns:1fr}}figcaption{font-size:14px;font-variant-numeric:tabular-nums}img{width:100%;display:block;margin:.5em 0;border-radius:6px}
.portrait{grid-template-columns:repeat(2,minmax(0,310px))}
h1{margin:.4em 0}img{border:1px solid #ffffff1a}small{color:#a8b8c6}
</style>
<b>NagiFX　 /　 C2</b><h1>ロケットブーストと噴射</h1>
<p>C2.html の右上のボタンで弱と強の JSON を切替。完成画面は無入力 3 秒、seed 73123。時刻依存の計測欄と通知のみ非表示。</p>
<!--scenes-->
<p>画素比較は 960 × 540、DPR 1。WebGL の画素を読み取ってから WebP に圧縮。数値は圧縮前。白飛びは RGB 全てが 255 の画素と、横に連続する最大幅。
<a href="BENCH.md">実測表</a>　<a href="verify.py">検査コード</a></p>
<h2 id="p1">01　発生数と白飛び</h2>
<p>A1 の D2 は加算で芯の色が失われる。発生数、寿命、サイズと発光を抑えた強弱を比べる。
seed 73123、無入力 360 tick。studio.html の D2 に各 JSON を読み込み、発光する白い領域の幅と外縁の火線を見る。</p>''']


def pair(*items):
    parts.append('<article>')
    for key, title in items:
        r = data['frames'][key]
        detail = ''
        if 'reach' in r:
            detail = f'　芯 {r["reach"]} px　穴 {r["holes"]} / 80'
        if 'residual' in r:
            detail = f'　背景との差 ≥ 224 は {r["residual"]:,} px'
        src = (work / (key+'.url')).read_text()
        parts.append(f'<figure><b>{title}</b><img src="{src}" alt="{title}">'
                     f'<figcaption>{r["count"]:,} 粒　白飛び {r["clip"]:,} / {r["pixels"]:,} px　'
                     f'最大 {r["maxRun"]} px{detail}</figcaption></figure>')
    parts.append('</article>')


def screenshots(items, css=''):
    figures=[]
    for key, title in items:
        src = (work / (key+'.url')).read_text()
        figures.append(f'<figure><b>{title}</b><img src="{src}" alt="{title}"></figure>')
    return f'<article class="{css}">'+''.join(figures)+'</article>'


scenes = screenshots([('scene-weak','弱　Cruise'), ('scene-strong','強　Boost')])
parts[0] = parts[0].replace('<!--scenes-->', scenes)
pair(('D2', 'Before　D2 / Solar Drive'), ('strong', 'After　強 / Boost'), ('weak', 'After　弱 / Cruise'))
parts.append("""<h2 id="p2">02　芯と初速・寿命の対応</h2>
<p>C2 の同一 HTML 上で旧描画（A1）と新描画を比較。いずれも seed 73123、無入力 360 tick。
機体と HUD を除く WebGL の出力。旧描画では弱でも外縁が遠くまで残る。
新描画は初速・寿命の各中点と抗力から火線の長さを決める。
噴射口から左下へ続く明部と、発生を止めたときに残る光を見比べる。</p>""")
for mode, label in [('weak', '弱'), ('strong', '強')]:
    pair(('old-'+mode, 'Before　'+label), ('new-'+mode, 'After　'+label))
pair(('off-old-strong', 'Before　強・発生 0'), ('off-new-strong', 'After　強・発生 0'))
parts.append("""<h2 id="p3">03　押し始めの白飛び</h2>
<p>無入力 360 tick 後、(840, 300) を 36 tick 押したまま撮影。seed 73123。
発生倍率が一時的に上がって芯の近くで白飛びが増える。
若い粒だけ補正し、同じ粒数で噴射口の白い部分と周辺の色を比較した。</p>""")
for mode, label in [('weak','弱'), ('strong','強')]:
    pair(('hold36-old-'+mode, 'Before　'+label), ('hold36-new-'+mode, 'After　'+label))
parts.append("""<h2>縦長画面での表示</h2>
<p>390 × 844、強、無入力 360 tick。左は A1 の狭い画面の指定 height:auto を再現。
親要素の高さが決まらず、単独表示の描画領域が消える。C2 では親の高さをビューポートに合わせた。</p>""")
parts.append(screenshots([('narrow-old','Before　高さ auto'), ('narrow-new','After　高さ 100dvh')], 'portrait'))
parts.append(f'<small>Chromium {data["chromium"]}　/　A1 {data["studioSHA256"][:12]}　/　C2 {data["c2SHA256"][:12]}</small>')
parts.append('</html>')
html = '\n'.join(parts)+'\n'
if args.update:
    (work.parent / 'compare.html').write_text(html)
(work / 'compare.html').write_text(html.replace('href="', 'href="../'))

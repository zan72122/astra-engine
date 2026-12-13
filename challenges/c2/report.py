"""Assemble the comparison from actual WebGL captures produced by verify.py."""
from pathlib import Path
import json

work = Path(__file__).resolve().parent / 'work'
data = json.loads((work / 'checks.json').read_text())
parts = ['''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NagiFX ｜ C2 噴射の比較</title>
<style>
*{box-sizing:border-box}body{margin:4vw auto;max-width:1500px;padding:0 4%;background:#0b101a;color:#ecf2fa;
font:16px/1.7 system-ui,sans-serif}h1,h2{line-height:1.4}h2{margin:2.2em 0 .4em;border-top:1px solid #39475e;padding-top:1em}
b,a{color:#ffb579} p,figcaption{color:#b9cadc}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,430px),1fr));gap:14px}
figure{margin:0}figcaption{font-size:14px;font-variant-numeric:tabular-nums}img{width:100%;display:block;margin:.5em 0;border-radius:6px}
</style>
<b>NagiFX　 /　 C2</b><h1>ロケットブーストと噴射</h1>
<p>960 × 540、DPR 1。WebGL の画素を読み取ってから WebP に圧縮。数値は圧縮前。白飛びは RGB 全てが 255 の画素と、横に連続する最大幅。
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


pair(('D2', 'Before　D2 / Solar Drive'), ('strong', 'After　強 / Boost'), ('weak', 'After　弱 / Cruise'))
parts.append("""<h2 id="p2">02　芯と初速・寿命の対応</h2>
<p>C2 の同一 HTML 上で旧描画（A1）と新描画を比較。いずれも seed 73123、無入力 360 tick。
機体と HUD を除く WebGL の出力。旧描画では弱でも外縁が遠くまで残る。
新描画は初速・寿命の各中点と抗力から火線の長さを決める。
噴射口から左下へ続く明部と、発生を止めたときに残る光を見比べる。</p>""")
for mode, label in [('weak', '弱'), ('strong', '強')]:
    pair(('old-'+mode, 'Before　'+label), ('new-'+mode, 'After　'+label))
pair(('off-old-strong', 'Before　強・発生 0'), ('off-new-strong', 'After　強・発生 0'))
parts.append('</html>')
(work / 'compare.html').write_text('\n'.join(parts)+'\n')

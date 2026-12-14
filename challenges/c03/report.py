"""Generate reviewable before/after pairs directly from verify.py's WebGL frames."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / 'work'

CASES = [
    ('strong', 36, 'add', 'density', '噴射口の色を残す',
     '8 bit 加算では芯が白い塊になる。色と密度を別々に積み、高密度だけを圧縮した。'
     '右寄りの青い噴射口から左下へ向かう白い帯と、その内側の橙色を比べる。'),
    ('strong', 120, 'density', 'axis', '尾の切れ目に前後の密度を補う',
     '点ごとの圧縮だけでは暗い断面が残る。軸に沿って前後各 6 点を読み、薄い側に合わせて補った。'
     '噴射口から左下、画面中央より左の光のつながりと、帯の右側にある橙の区間を見る。'),
    ('D2', 0, 'axis', 'local', '遠くの火花を強調しすぎない',
     '全域で補うと離れた火花まで明るくなり、最終明点が遠ざかる。前後各 2 点に絞り、噴射光の中心から離れるほど補正を弱めた。'
     '左端に近い細い火線と、断面図の灰色が始まる位置を見る。D2 の設定を C2 の描画系で比較した。'),
    ('strong', 120, 'add', 'local', '加算と最終候補を直接比べる',
     '強を 1 秒長押し。噴射口付近の色と、左下へ伸びる尾を比べる。最後の明点は同じ 632 px。'
     '白飛びと暗断面は減ったが、明るい領域は広くなり、隙間も残る。'),
]
LABEL = dict(add='A　C2 粒子加算', density='B　密度積分', axis='C　前後各 6 点', local='D　局所積分')
HEADER = """<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>C03 ｜ 噴射の密度積分</title>
<style>
*{box-sizing:border-box}body{margin:4vw auto;padding:0 4vw 5vw;max-width:1700px;background:#0a0f19;
color:#eaf0f7;font:16px/1.7 system-ui,sans-serif;font-variant-numeric:tabular-nums}
h1,h2{line-height:1.35;letter-spacing:.03em}h1{font-size:clamp(26px,4vw,46px);margin:.4em 0}
h2{font-size:23px;margin:.5em 0}section{margin-top:2.5em;border-top:1px solid #384258;padding-top:1.6em}
p{max-width:74ch;color:#bccce1;margin:.65em 0 1em}b,a,strong,summary{color:#ffba84}
article{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.4em}
figure{margin:0}img{display:block;width:100%;border-radius:7px;margin:.5em 0}
figcaption,small{font-size:14px;color:#bfcee4}svg{display:block;width:100%;height:12px;margin-top:10px}
code{overflow-wrap:anywhere}details{margin-top:1em}summary{cursor:pointer}
section:has(details[open]) article{grid-template-columns:1fr;max-width:960px}
@media(max-width:830px){article{grid-template-columns:1fr}}
</style>
<b>NagiFX　/　C03　　ROCKET BOOST</b>
<h1>噴射の密度を積分する</h1>
<p>各組で C2 の描画データを一度だけ作り、合成方式を切り替えた。
無入力 360 tick の後、押下ありの組は (840, 300) で長押し。seed 73123、120 Hz、固定画角、960 × 540、DPR 1。
機体と操作部を除く WebGL 画面。数値は WebP 圧縮前に読んだ。</p>
<p>画像下の帯は噴射口からの距離 81〜640 論理 px を左から右へ示す。水色は明るい断面、橙は途中の穴、灰色は最終明点より後。
白飛びは RGB 全て 255、明るい断面は法線 ±5 px の 11 点のいずれかで RGB の最大値が 224 以上。</p>
<a href="#p4">加算と最終候補の比較へ</a>　<a href="BENCH.md">実測表</a>　<a href="README.md">操作と再現</a>　<a href="measure.js">判定式</a>
"""


def figure(name, role, row, hold, preset):
    src = (WORK / f'{name}-{hold}.url').read_text()
    bars = ''.join(f'<rect x="{k-81}" width="{n}" height="12" fill="#ff8a4b"/>'
                   for k, n in row['gaps'])
    title = role+'　'+LABEL[name]
    return f"""<figure><strong>{title}</strong>
<img width="960" style="height:auto" src="{src}" alt="{title}　{preset}・押下 {hold} tick">
<figcaption>白飛び {row['clip']:,} / 518,400 px（{row['clip']/5184:.4f}%）　水平最長 {row['maxRun']} px
<br>尾の穴 {row['runs']} 区間・計 {row['dark']} / 560 断面　最長 {row['longest']} px　芯 {row['reach']} px　最終明点 {row['end']} px</figcaption>
<svg viewBox="0 0 560 12" preserveAspectRatio="none" role="img" aria-label="尾の断面">
<rect width="560" height="12" fill="#354056"/><rect width="{row['end']-80}" height="12" fill="#65c9cb"/>{bars}</svg></figure>"""


def report():
    data = json.loads((WORK / 'checks.json').read_text())
    parts = [HEADER]
    for i, (key, hold, before, after, title, detail) in enumerate(CASES, 1):
        frame = data['frames'][f'{key}-{hold}']
        preset = '強' if key=='strong' else key
        parts.append(f'<section id="p{i}"><b>0{i}　/　{preset}　/　押下 {hold} tick　・　計 {360+hold} tick　・　'
                     f'{frame["count"]:,} 粒</b><h2>{title}</h2><p>{detail}</p><article>')
        for name, role in [(before,'Before'), (after,'After')]:
            parts.append(figure(name, role, frame['modes'][name], hold, preset))
        parts.append('</article><details><summary>原寸まで拡大して縦に並べる</summary></details></section>')
    parts.append(f'<p><small>Chromium {data["chromium"]}　/　SwiftShader　/　C03 HTML SHA-256 '
                 f'<code>{data["sha256"]}</code></small></p></html>')
    return '\n'.join(parts)+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--update',action='store_true')
    html = report()
    if parser.parse_args().update:
        (HERE / 'COMPARE.html').write_text(html)
    (WORK / 'COMPARE.html').write_text(html.replace('href="','href="../').replace('href="../#','href="#'))

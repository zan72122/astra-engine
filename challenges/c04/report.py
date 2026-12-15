"""Pair captures from verify.py without drawing or touching the scene."""
import json
import sys
from lab import HERE, WORK, digest
from verify import CASES

pairs = [
    ('A','直線上の根元','B','変位後の頂点','枝の起点を主幹に戻す',
     '変位前の直線に起点を残すと、右上に浮いた枝が見える。変位後の親の頂点を参照する。'
     '主幹の上から 2 本目の枝を左へたどり、根元を見比べる。'),
    ('C','再帰・全候補','D','再帰・確率分岐','枝の先まで分け、密集を抑える',
     '一次枝 10 本を固定し、二次・三次の全候補を出すと先端が近づく。候補を経路ごとの乱数で選ぶ。'
     '中央右側と右下の細枝を見る。別の枝先が 16 論理 px 未満にある先端を密集と数えた。'),
    ('E','一斉に伸長','F','親の到達後に伸長','親より先に出る枝をなくす',
     '各線が同じ時刻に伸び始めると、画面の下半分に主幹のない枝が浮く。'
     '親の先端が分岐点に着く時刻を子の開始時刻にする。両方とも補間あり。'
     '主幹の先端を比べた後、最後の画像で残りの枝が現れたことを確認する。'),
    ('G','9 tick ごとに一括更新','H','9 tick の間を補間','ゆらぎの切り替わりを追う',
     '全長を表示して成長の影響を除いた。乱数を切り替える瞬間に主幹が飛ぶので、'
     '同じ二つの変位の間を滑らかにつなぐ。下のボタンで 35 ↔ 36 tick を往復し、中央の折れ目を見る。'),
]

log = json.loads((WORK/'checks.json').read_text())
assert digest() == log['sha256'], 'Re-run verify.py on this build'


def figure(side,key,title):
    s = log['cases'][key]
    url = (WORK/(key+'.uri')).read_text()
    alt = '<img class="next" alt="36 tick の実描画" width="960" height="540">' if key in 'GH' else ''
    return f"""<figure>
<figcaption><b>{side}　{key}</b>　{title}</figcaption>
<img width="960" height="540" alt="{title}の実描画" src="{url}">{alt}
<p>未接続 {s['gaps']} / {s['branches']} 枝　最大 {s['worst']:.2f} px　主幹の方向変化 ≥45° {s['bends']} / {s['turns']}<br>
白飛び {s['white']:,} 画素（{s['white']/5184:.4f}%）　水平最長 {s['longest']} px　密集 {s['crowded']} 本</p>
</figure>"""


html = """<!doctype html>
<html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>C04 ｜ 雷の分岐を比べる</title>
<style>
*{box-sizing:border-box}
body{background:#090d1b;color:#edf2ff;max-width:1520px;margin:auto;padding:4vw;font:16px/1.75 system-ui,sans-serif}
h1,h2,p,figure{margin:.4em 0}header,section{padding:1em 0 2em;border-bottom:1px solid #374056}
h1{font-size:clamp(28px,3.4vw,55px)}h2{font-size:clamp(21px,2vw,32px)}
p{max-width:64em;color:#bfcbe3}a,b{color:#91ddff}
small,footer{color:#aebada;overflow-wrap:anywhere}footer{margin-top:1em}
div{display:grid;gap:1em;grid-template-columns:repeat(2,minmax(0,1fr))}
.large div{grid-template-columns:minmax(0,960px)}
@media(max-width:820px){div{grid-template-columns:minmax(0,1fr)}}
img{display:block;width:100%;height:auto;border-radius:6px;margin:.5em 0}
figure p{font-size:14px;font-variant-numeric:tabular-nums}
.next,.advance figure img:first-of-type{display:none}
.advance .next{display:block}
.advance figure p{visibility:hidden}
#end figure{max-width:960px}
button{background:#232c49;color:inherit;border:1px solid #47557b;border-radius:6px;font:inherit;padding:.25em .8em;cursor:pointer}
</style>
<header><b>NagiFX　 /　 C04</b><h1>雷の分岐を比べる</h1>
<p>seed 72122　/　(805, 34) → (478, 663)　/　固定画角・無入力　/　120 Hz　/　960 × 540　/　DPR 1</p>
<p>描いた枝の根元から親の折れ線までが 1 論理 px を超えたら未接続。主幹の向きが 45° 以上変わる点を数える。
白飛びは RGB 全てが 255 の画素。数値は WebP 圧縮前に取得。</p>
<a href="#p3">伸長中</a>　<a href="#end">伸長後</a>　<a href="README.md">操作方法</a>　<a href="BENCH.md">実測表</a>　<a href="verify.py">検査コード</a>　<a href="measure.js">距離の計算</a>
</header>
"""
for i,(a,before,b,after,title,desc) in enumerate(pairs,1):
    tick = CASES[a]['tick']
    assert tick == CASES[b]['tick']
    advance = '<button id="step" aria-pressed="false">36 tick を見る</button>' if a=='G' else ''
    html += f"""<section id="p{i}">
<h2>{i:02}　{title}</h2><small>{tick} tick　/　{tick/120:.3f} s</small>
<p>{desc}</p>
<div>{figure('Before',a,before)}{figure('After',b,after)}</div>
<button aria-pressed="false">原寸で縦に並べる</button>{advance}
</section>
"""
html += f"""<section id="end"><h2>伸長後　/　360 tick　/　3.000 s</h2>
{figure("採用","I","確率分岐・親の到達後に伸長・中点を補間")}</section>
<template id="common">{(WORK/'common.uri').read_text()}</template>
<footer>Chromium {log['chromium']}　/　SwiftShader　/　HTML SHA-256　{log['sha256']}</footer>"""
html += """
<script>
// Both modes use the identical sample at 36 ticks, verified before export.
const source = document.getElementById('common').content.textContent;
for (const image of document.querySelectorAll('.next')) image.src = source;
document.getElementById('step').onclick = function() {
    const advanced = this.closest('section').classList.toggle('advance');
    this.setAttribute('aria-pressed',advanced);
    this.textContent = advanced ? '35 tick に戻す' : '36 tick を見る';
    this.closest('section').querySelector('small').textContent =
        advanced ? '36 tick　/　0.300 s　両方式が同じ形に到達' : '35 tick　/　0.292 s';
};
for (const button of document.querySelectorAll('button:not(#step)')) button.onclick=()=>{
    const section = button.closest('section');
    const zoom = section.classList.toggle('large');
    button.textContent = zoom?'横に並べる':'原寸で縦に並べる';
    button.setAttribute('aria-pressed',zoom);
    section.scrollIntoView();
};
</script>
</html>
"""
((HERE if '--update' in sys.argv else WORK)/'COMPARE.html').write_text(html)

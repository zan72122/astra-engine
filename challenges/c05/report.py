"""Generate a portable, self-contained report from verified WebGL captures."""
from html import escape
import json
from lab import WORK, digest

data = json.loads((WORK/'checks.json').read_text())
assert data['sha256'] == digest()
models = data['models']
html = ['''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>風に舞う葉 ｜ C05 比較</title>
<style>
*{box-sizing:border-box} body{max-width:1460px;margin:auto;padding:3vw;background:#0c1b1c;color:#edece3;
font:16px/1.8 system-ui,sans-serif} header,section{border-bottom:1px solid #38504b;padding:20px 0 32px}
h1,h2{font-family:serif;font-weight:500;line-height:1.4;margin:.45em 0} h1{font-size:clamp(32px,4vw,56px)}
a,b,small{color:#f8bb76} p{max-width:54em} a{margin-right:1em} code,figcaption{font-size:14px;
font-variant-numeric:tabular-nums} code{color:#9dcac5;overflow-wrap:anywhere}
div{display:grid;grid-template-columns:1fr 1fr;gap:18px} figure{margin:0 0 16px;min-width:0} img{width:100%;
display:block;border-radius:5px;margin:.6em 0;cursor:zoom-in} .large{grid-template-columns:1fr;
max-width:960px;margin:auto}.large img{cursor:zoom-out} [hidden]{display:none} button{margin-right:8px;font:inherit;font-size:14px;
border:1px solid #6c948b;color:#d8f8e8;background:none;border-radius:6px;cursor:pointer;padding:4px 16px}
@media(max-width:700px){div{grid-template-columns:1fr}}
</style>
<header><b>NagiFX　 /　 C05</b><h1>風に舞う葉</h1>
<p>同じ 32 枚を同じ時刻で比較。数値は 12 秒間の初回接地と角度の全区間を集計した。
画像は操作部を除く WebGL 画面。クリックで縦に並べて拡大できる。</p>
<code>seed 72122　/　120 Hz　/　固定画角・無入力　/　960 × 540　/　DPR 1</code><br>
<a href="#p1">接地</a><a href="#p2">回転</a><a href="#p3">抵抗</a><a href="#wind">横風</a>
<a href="BENCH.md">実測と判定式</a><a href="README.md">操作と再現</a><a href="verify.py">検査</a></header>''']


seen = set()


def pair(anchor, title, text, ticks, before, after):
    html.append(f'<section id="{anchor}"><h2>{title}</h2><p>{text}</p>')
    if len(ticks)>1:
        html.append('<button class="toggle" type="button">359 ↔ 360 tick を切り替える</button>')
    for tick in ticks:
        html.append(f'<article><code>{tick} tick　/　{tick/120:.3f} s</code><div>')
        for side, (name, label) in zip(('Before', 'After'), (before, after)):
            row = models[name]
            key = f'{name}{tick}'
            assert key in data['frames']
            if key in seen:
                source = f'data-copy="{key}"'
            else:
                seen.add(key)
                uri = (WORK/f'{key}.uri').read_text()
                assert uri.startswith('data:image/webp;base64,')
                source = f'id="{key}" src="{uri}"'
            html.append(f'''<figure><b>{side}　{name}　{escape(label)}</b>
<img alt="{side} {label} {tick} tick" width="960" style="height:auto" {source}>
<figcaption>貫通 {row['penetrations']} / {row['contacts']}　最大段差 {row['maxAngle']:.3f}° / tick　
平均接地 {row['meanTime']:.3f} 秒　平均横移動 {row['drift']:+.1f} px</figcaption></figure>''')
        html.append('</div></article>')
    html.append('<button type="button">原寸まで拡大・縮小</button></section>')


pair('p1', '01　葉の先まで床の上に置く',
     '中心で止めると傾いた葉の端が床に入る。柄を含む全頂点の一番下を毎回床に合わせた。'
     '左下の黄色い葉と、地面の明るい境界線が交わるところを見る。A の貫通が最も深い瞬間。',
     [models['A']['worstTick']], ('A','中心接地'), ('B','輪郭接地'))

pair('p2', '02　回転の飛びを 1 tick ずつ見る',
     '12 tick ごとにまとめて角度を変えると、更新の瞬間だけ大きく回る。毎 tick 位相から姿勢を求めた。'
     '359 と 360 tick を切り替え、太陽の左上の橙色の葉がどれだけ細くなるかを見比べる。',
     [359,360], ('B','12 tick ごと'), ('C','毎 tick'))
pair('period', '03　回転の周期を延ばす',
     '同じ振幅でも短い周期では反転が忙しい。基準周期を延ばして 1 tick の最大変化を 4.367° から 2.772° に下げた。'
     '太陽のすぐ上にある葉の傾きと、下段の葉が左右に滑った距離を見る。',
     [360], ('C','1.32 秒'), ('D','2.08 秒'))
pair('amplitude', '04　裏面の見える時間を増やす',
     '98° では反転しても裏面は細い線にしか見えない。最初の 0.6 秒で振幅を広げた。'
     '画面左中央の赤い葉、右下の黄色い葉に現れる明るい裏面を確認する。',
     [360], ('D','±98°'), ('E','±132°'))

pair('p3', '05　姿勢によって落下速度を変える',
     '一定の抵抗では 3 秒後の鉛直速度がほぼ一様になる。葉が重力に対してどれだけ面を向けるかで抵抗を変えた。'
     '下の黄葉と中央の橙の葉の高さを見る。接地済みは E の 5 枚から F の 4 枚に変わる。',
     [360], ('E','一定の抵抗'), ('F','姿勢別の抵抗'))
pair('still', '06　横風だけを加える',
     '無風でも傾きによる左右の滑りは残る。一定風を加え、太陽の左の大きな橙色の葉と、左上の 2 枚の黄葉が右へ動く距離を見る。',
     [540], ('H','無風'), ('F','一定風 +32 px/s'))
pair('wind', '07　場所と時間で風の強さを変える',
     '一定風では空中の葉にほぼ同じ横移動が加わる。周期の異なる 2 つの波を重ねた。'
     '太陽の左下の葉は少し右へ、地面の赤い葉はそれぞれ別の距離を移動する。高さはそのまま。',
     [540], ('F','一定風 +32 px/s'), ('G','そよ風・採用'))
pair('final', '08　最初の方式と採用方式',
     '上の比較の変更を全て重ねた結果。床の線、裏面の色、太陽の周りにある葉の位置を確認する。'
     '各変更の効果は 01〜07 で個別に比較した。',
     [360], ('A','中心接地・12 tick 更新'), ('G','輪郭接地・毎 tick 更新・そよ風'))

html.append(f"""<footer><code>Chromium {data['chromium']} / SwiftShader / WebP 96%<br>
HTML SHA-256　{data['sha256']}</code></footer>
<script>
document.querySelectorAll('[data-copy]').forEach(img=>img.src=document.getElementById(img.dataset.copy).src);
document.querySelectorAll('section').forEach(section=>{{
    const toggle=section.querySelector('.toggle');
    if (toggle) {{
        const [a,b]=section.querySelectorAll('article');
        b.hidden=true;
        toggle.onclick=()=>{{a.hidden=!a.hidden; b.hidden=!a.hidden;}};
    }}
    section.addEventListener('click',e=>{{
        if(e.target.matches('img,button:not(.toggle)')) section.querySelectorAll('div').forEach(d=>d.classList.toggle('large'));
    }});
}});
</script></html>""")
(WORK/'COMPARE.html').write_text('\n'.join(html)+'\n')

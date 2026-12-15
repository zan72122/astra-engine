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
div{display:grid;grid-template-columns:1fr 1fr;gap:18px} figure{margin:0} img{width:100%;
display:block;border-radius:5px;margin:.6em 0;cursor:zoom-in} .large{grid-template-columns:1fr;
max-width:960px;margin:auto}.large img{cursor:zoom-out} button{font:inherit;font-size:14px;
border:1px solid #6c948b;color:#d8f8e8;background:none;border-radius:6px;cursor:pointer;padding:4px 16px}
@media(max-width:700px){div{grid-template-columns:1fr}}
</style>
<header><b>NagiFX　 /　 C05</b><h1>風に舞う葉</h1>
<p>同じ 32 枚を同じ時刻で比較。数値は 12 秒間の初回接地と角度の全区間を集計した。
画像は操作部を除く WebGL 画面。クリックで縦に並べて拡大できる。</p>
<code>seed 72122　/　120 Hz　/　固定画角・無入力　/　960 × 540　/　DPR 1</code><br>
<a href="BENCH.md">実測と判定式</a><a href="README.md">操作と再現</a><a href="verify.py">検査</a></header>''']


def pair(anchor, title, text, ticks, before, after):
    html.append(f'<section id="{anchor}"><h2>{title}</h2><p>{text}</p>')
    for tick in ticks:
        html.append(f'<code>{tick} tick　/　{tick/120:.3f} s</code><div>')
        for side, (name, label) in zip(('Before', 'After'), (before, after)):
            row = models[name]
            uri = (WORK/f'{name}{tick}.uri').read_text()
            assert uri.startswith('data:image/webp;base64,')
            html.append(f'''<figure><b>{side}　{name}　{escape(label)}</b>
<img alt="{side} {label} {tick} tick" width="960" style="height:auto" src="{uri}">
<figcaption>貫通 {row['penetrations']} / {row['contacts']}　最大段差 {row['maxAngle']:.3f}° / tick　
平均接地 {row['meanTime']:.3f} 秒　平均横移動 {row['drift']:+.1f} px</figcaption></figure>''')
        html.append('</div>')
    html.append('<button type="button">原寸まで拡大・縮小</button></section>')


pair('p1', '01　葉の先まで床の上に置く',
     '中心で止めると傾いた葉の端が床に入る。柄を含む全頂点の一番下を毎回床に合わせた。'
     '左下の黄色い葉と、地面の明るい境界線が交わるところを見る。A の貫通が最も深い瞬間。',
     [models['A']['worstTick']], ('A','中心接地'), ('B','輪郭接地'))

pair('p2', '02　回転の飛びを 1 tick ずつ見る',
     '12 tick ごとにまとめて角度を変えると、更新の瞬間だけ大きく回る。毎 tick 位相から姿勢を求めた。'
     '上段から下段へ、太陽の左上の橙色の葉がどれだけ細くなるかを両方式で見比べる。',
     [359,360], ('B','12 tick ごと'), ('C','毎 tick'))
pair('period', '03　回転の周期を延ばす',
     '同じ振幅でも短い周期では反転が忙しい。基準周期を延ばして 1 tick の最大変化を 4.367° から 2.772° に下げた。'
     '太陽のすぐ上にある葉の傾きと、下段の葉が左右に滑った距離を見る。',
     [360], ('C','1.32 秒'), ('D','2.08 秒'))
pair('amplitude', '04　裏面の見える時間を増やす',
     '98° では反転しても裏面は細い線にしか見えない。最初の 0.6 秒で振幅を広げた。'
     '画面左中央の赤い葉、右下の黄色い葉に現れる明るい裏面を確認する。',
     [360], ('D','±98°'), ('E','±132°'))

html.append(f"""<footer><code>Chromium {data['chromium']} / SwiftShader / WebP 96%<br>
HTML SHA-256　{data['sha256']}</code></footer>
<script>
document.querySelectorAll('section').forEach(section=>{{
    section.addEventListener('click',e=>{{
        if(e.target.matches('img,button')) section.querySelectorAll('div').forEach(d=>d.classList.toggle('large'));
    }});
}});
</script></html>""")
(WORK/'COMPARE.html').write_text('\n'.join(html)+'\n')

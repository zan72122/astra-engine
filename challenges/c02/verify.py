"""Check actual rendered frames, sample before compression, optionally refresh COMPARE.html."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DEMO = HERE / "work/index.html"
SDK = Path("/workspace/.nagifx-sdk/qa/bin/chromium")
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--ignore-gpu-blocklist", "--disable-dev-shm-usage"]

PAIRS = [
    ("反復を増やす", "J8", "J16", 180, 0, ["heat", "water"],
     "速度を注入するたびに圧力をゼロから解くため、少ない反復では波の周囲まで発散が残る。"
     "反復だけを倍にして、流れの周りの色と飛沫の広がりを比べる。"),
    ("中心差分に合わせて圧力を解く", "J16", "S4", 180, 0, ["heat", "lines"],
     "発散と圧力勾配を続けて取ると 2 セル隣を参照する。圧力の増分をそのつど速度へ戻し、"
     "外周の速度は固定した。左端の橙の縦筋と、右上の渦を取り巻く水色の濃さを確認する。"),
    ("注入を止めた後の渦を残す", "S4", "S4v1.5", 240, 2, ["lines"],
     "移流と減衰で細い流れが消えていく。3 秒までは同じ SOR 4 回、拘束なし。"
     "その後の 1 秒だけ右に弱い渦度拘束を加えた。左側の小さな巻き返しと中央の輪を見比べる。"),
    ("強くしすぎると何が残るか", "S4v12", "S4v1.5", 360, 2, ["lines"],
     "注入停止から 3 秒。渦度の勾配から作る力が強いと細かい回転まで育つ。"
     "外側に残る短い線の向きと、中央の輪のまとまりを見比べる。"),
    ("D1 の波と飛沫に戻す", "J8", "S4v1.5", 180, 0, ["water","lines"],
     "現行と候補を通して比較。ここでは最初から拘束を有効にする。主帯の大きな形と、"
     "波の右肩を越える細い飛沫を見た後に、下の流線で渦の内側と外側をたどる。"),
]
NAMES = {"heat": "発散", "water": "D1 の粒子と主帯", "lines": "瞬間の流線"}

CAPTURE = """args => {
    NagiFX.frame(...args);
    return NagiFX.slots.map(({canvas,core,menu,labels})=>{
        let a;
        if (args[3]==='water') {
            const g=canvas.getContext('webgl2');
            a=new Uint8Array(960*540*4);
            g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,a);
            if (g.getError()) throw Error('WebGL readback');
        } else a=canvas.getContext('2d').getImageData(0,0,960,540).data;
        let clip=0, run=0, max=0;
        for(let i=0;i<a.length;i+=4){
            if(i%3840===0) run=0;
            if(Math.min(a[i],a[i+1],a[i+2])===255){
                clip++; max=Math.max(max,++run);
            } else run=0;
        }
        return {id:menu.value, name:menu.selectedOptions[0].textContent, clip, max, n:core.count(),
                stats:Array.from(labels,l=>l.textContent),
                src:args[3]==='heat'?canvas.toDataURL():canvas.toDataURL('image/webp',.9)};
    });
}"""

HEADER = """<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>C02 ｜ 水の流れを比べる</title>
<style>
*{box-sizing:border-box}body{max-width:1500px;margin:auto;padding:3vw;color:#edfafc;background:#081422;
font:16px/1.7 system-ui,sans-serif;font-variant-numeric:tabular-nums}
a,b{color:#78e9d5}h1,h2,h3,p{margin:.35em 0}p{max-width:58em}small{color:#acc1d4;overflow-wrap:anywhere}
section{border-top:1px solid #2a4659;margin:2em 0;padding:1.5em 0}h3{margin:1.2em 0 .4em}
div{display:flex;gap:1em}figure{margin:0;flex:1}img{width:100%;display:block;border-radius:9px}
figcaption{margin:.5em 0}button{color:#102a30;background:#7be1d0;padding:.45em 1em;
font:inherit;border:0;border-radius:8px;cursor:pointer}section.zoom div{display:block}
@media(max-width:800px){div{display:block}button{display:none}}
</style>
<b>NagiFX　/　C02　水</b><h1>水の流れを比べる</h1>
<p>左右で同じ時刻と入力を使い、格子の設定だけを切り替えた。発散は正が橙、負が水色。
絶対値 1.5 /s で色が飽和する。流線は明るい側が下流。数値は画像の瞬間値で、30 秒の集計は実測表に記載。</p>
<a href="BENCH.md">実測と判定</a>　<a href="README.md">操作と再現</a>　<a href="verify.py">検査コード</a><br>
<small>960 × 540　/　DPR 1　/　固定画角　/　D1 seed 34705　/　流線 seed 72122　/　ポインター入力なし<br>"""

FOOTER = """<p>再現は challenges/c02 で <code>./build.sh &amp;&amp; python3 verify.py --compare</code> を実行。
発散は PNG、ほかは WebP。画像は実際のキャンバスから記録した。</p>
<script>for (const b of document.querySelectorAll('button')) b.onclick=()=>{
const large=b.parentElement.classList.toggle('zoom');
b.textContent=large?'並べて見る':'大きく見る';
b.setAttribute('aria-pressed',large);b.parentElement.scrollIntoView();
}</script></html>"""


def compare(page, save):
    out = [HEADER, f'Chromium {page.context.browser.version}　/　SwiftShader　/　単独 HTML SHA-256　'
                   f'{sha256(DEMO.read_bytes()).hexdigest()}</small>']
    for i, (title, a, b, t, source, modes, text) in enumerate(PAIRS, 1):
        stimulus = ['D1 の波', '強い注入', '3 秒で注入停止'][source]
        out.append(f'<section id="p{i}"><b>0{i}　/　{stimulus}　/　{t} step　({t/60:.2f} s)</b>'
                   f'<h2>{title}</h2><p>{text}</p><button aria-pressed="false">大きく見る</button>')
        for mode in modes:
            pair = page.evaluate(CAPTURE, [t, a, b, mode, source])
            assert [s['id'] for s in pair] == [a, b] and pair[0]['src'] != pair[1]['src']
            out.append(f'<h3>{NAMES[mode]}</h3><div>')
            for side, s in zip(['Before', 'After'], pair):
                src = s.pop('src')
                print(i, mode, s)
                if mode == 'water':
                    assert s['clip'] < 5184 and s['n'] > 0
                    if s['id'] == 'J8':
                        assert (s['clip'], s['max'], s['n']) == (309, 8, 3240)
                label = f'{side}　{s["name"]}'
                d, cap, curl = s['stats']
                out.append(f'<figure><img alt="{NAMES[mode]}　{label}" src="{src}">'
                           f'<figcaption>{label}<br><small>発散 RMS {d} /s　渦度 RMS {curl} /s　上限 {cap}'
                           '</small></figcaption></figure>')
            out.append('</div>')
        out.append('</section>')
    if save:
        (HERE / 'COMPARE.html').write_text('\n'.join([*out, FOOTER, '']), 'utf8')


def check_frames(page):
    # Grid-only path must match the actual D1 particle scene. Check every float.
    page.evaluate("""() => {
        const {slots,frame}=NagiFX;
        for (const id of ['J8','S4','S4v1.5','S8v12']) {
            frame(180,id,id,'lines');
            const grid=field(slots[0].core).slice();
            frame(180,id,id,'water');
            const scene=field(slots[1].core);
            if (!scene.every((v,i)=>v===grid[i])) throw Error('D1 parity '+id);
        }
        frame(180,'S4','S4v12','lines',2);
        const off=field(slots[0].core);
        if (!field(slots[1].core).every((v,i)=>v===off[i])) throw Error('release field');
        for (const [mode,source] of [['water',0],['heat',1],['lines',2]]) {
            const seek=t=>frame(t,'J8','S4v1.5',mode,source);
            seek(240);
            const saved=slots.map(s=>s.canvas.toDataURL());
            seek(330); seek(45); seek(240);
            if (slots.some((s,i)=>s.canvas.toDataURL()!==saved[i])) throw Error('seek '+mode);
        }
    }""")


def check_controls(page):
    page.set_default_timeout(8000)
    clock = page.locator('input')
    for i, (_, a, b, t, source, modes, _) in enumerate(PAIRS):
        page.locator('#pairs button').nth(i).click()
        assert clock.input_value() == str(t)
        assert page.locator('#input').input_value() == str(source)
        assert page.locator('#view').input_value() == modes[0]
        assert page.evaluate('NagiFX.slots.map(s=>s.menu.value)') == [a, b]
    page.locator('#input').select_option('1')
    assert page.locator('#view').input_value() == 'lines'
    assert page.locator('option[value="water"]').is_disabled()
    page.locator('#rewind').click()
    assert clock.input_value() == '0'
    page.locator('#next').click()
    assert clock.input_value() == '1'
    page.locator('#play').click()
    page.wait_for_function('Number(document.querySelector("input").value)>1')
    page.locator('#play').click()
    assert page.locator('#play').text_content() == '再生'
    clock.focus()
    page.keyboard.press('End')
    assert clock.input_value() == '360'
    for w,h in [(1366,768),(960,540),(768,1024),(568,320),(390,844),(320,568)]:
        page.set_viewport_size({'width':w,'height':h})
        assert page.evaluate("""() => document.documentElement.scrollWidth<=innerWidth &&
            [...document.querySelectorAll('canvas:not([hidden]),select,button')].every(el=>{
                const r=el.getBoundingClientRect();
                return r.width>0 && r.left>=0 && r.right<=innerWidth;
            })"""), (w,h)
    page.locator('#rewind').tap()
    assert clock.input_value() == '0'
    page.goto((HERE / 'COMPARE.html').as_uri(), timeout=30000)
    assert page.evaluate("""() => document.images.length===16 &&
        [...document.images].every(img=>img.complete && img.naturalWidth===960 && img.naturalHeight===540)""")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare', action='store_true')
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or
                                    (str(SDK) if SDK.is_file() else None), args=FLAGS)
        page = browser.new_page(viewport={'width':960, 'height':540}, has_touch=True)
        errors=[]
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.goto(DEMO.as_uri())
        page.wait_for_function('window.__engineReady', timeout=5000)
        compare(page, args.compare)
        check_frames(page)
        check_controls(page)
        browser.close()
        assert not errors, errors
    print('PASS')

"""Measure the standalone WASM and actual WebGL frames, before WebP compression."""
import argparse
import hashlib
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from crosscheck import HERE, SATURATION, SDK

DEMO = HERE / 'work/index.html'
FLAGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
         '--ignore-gpu-blocklist', '--disable-dev-shm-usage']
MODES = [dict(bridge=i >= 1, lens=i >= 2, wet=i >= 3) for i in range(4)]

# Framebuffer reads use bottom-left coordinates. Everything reported uses top-left.
INIT = """() => {
    const canvas = document.querySelector('#scene'), g = canvas.getContext('webgl2');
    const {core:c,frame} = NagiFX;
    window.sample = (tick, options, x=0, y=0, w=960, h=540) => {
        frame(tick,options);
        const rgba = new Uint8Array(w*h*4);
        g.readPixels(x,540-y-h,w,h,g.RGBA,g.UNSIGNED_BYTE,rgba);
        if(g.getError()) throw Error('readPixels');
        return rgba;
    };
    window.capture = (t,options) => {
        frame(t,options);
        return canvas.toDataURL('image/webp',.94);
    };
    window.motion = options => {
        c.reset(+options.bridge);
        const vol=()=>c.radiusA()**3+c.radiusB()**3;
        const start=vol();
        for(let i=0;i<360 && c.joined()<0;++i)c.advance(1);
        const err=Math.abs(vol()-start)/start;
        const joined=c.joined(), contact=c.contact();
        const edges=[];
        for(let t=contact-1;t<=contact+30;t++){
            const rgba=sample(t,{...options,probe:1},400,100,340,260);
            let l=340,r=-1;
            for(let i=0;i<rgba.length;i+=4) if(rgba[i]>=128) {
                const x=(i/4)%340;
                l=Math.min(l,x); r=Math.max(r,x);
            }
            if(l===0||r===339||l>r) throw Error('silhouette outside crop');
            edges.push([l,r]);
        }
        const jumps=edges.slice(1).map(([l,r],i)=>Math.max(Math.abs(l-edges[i][0]),Math.abs(r-edges[i][1])));
        return {contact, joined, err, max:Math.max(...jumps), n:jumps.length, bad:jumps.filter(j=>j>8).length};
    };
}"""


def check_motion(page):
    for i in range(2):
        m = page.evaluate('motion', MODES[i])
        print('motion', i, m, flush=True)
        assert m['contact'] == 177 and m['joined'] - m['contact'] == i * 30
        assert m['err'] < 1e-6 and m['n'] == 31 and m['bad'] == 1 - i


def check_lens(page):
    # Use the same midrib and shader as the scene. Only the diagnostic pass
    # removes the lighting so glints cannot be mistaken for the centre line.
    coords = []
    for i in [1, 2]:
        rows = page.evaluate("""opts => {
            const line=sample(360,{...opts,ruler:true,probe:2},468,265,11,46);
            return Array.from({length:11},(_,x)=>{
                let moment=0, mass=0;
                for(let y=0;y<46;y++){
                    const w=line[4*(y*11+x)];
                    moment+=(310.5-y)*w;
                    mass+=w;
                }
                if (mass<255) throw Error('no line');
                return moment/mass;
            });
        }""", MODES[i])
        coords.append(rows)
    dy = [b-a for a,b in zip(*coords)]
    print('lens', coords[0][5], coords[1][5], 'dy', dy[5], 'min/mean/max', min(dy), sum(dy)/11, max(dy))
    assert 280 < coords[0][5] < 286 and all(7 < d < 14 for d in dy)


def check_wet(page):
    result = page.evaluate("""([dry,wet]) => {
        const g = document.querySelector('#scene').getContext('webgl2');
        const rgbDiff = (a,b,i=0)=>Math.max(...[0,1,2].map(k=>Math.abs(a[i+k]-b[i+k])));
        const read = (t,opts)=>sample(t,opts,474,264,1,1);
        const delta = t=>rgbDiff(read(t,dry),read(t,wet));
        // Keep the production shader, restrict rasterisation to the sampled pixel.
        g.enable(g.SCISSOR_TEST);
        g.scissor(474,540-1-264,1,1);
        const values=[];
        let exit, end;
        for (let t=360; t<=900; ++t) {
            const outside=read(t,{...dry,probe:1})[0]<128;
            if (outside && exit===undefined) exit=t;
            if (!outside && exit!==undefined) throw Error('unexpected return');
            if (!outside) continue;
            const d=delta(t);
            values.push(d);
            if (d<=8 && end===undefined) end=t;
            if (d>8 && end!==undefined) throw Error('wet trace reappeared');
        }
        const edge=[values[0],values[end-exit-1],values[end-exit],values.at(-1)];
        const peak=Math.max(...values);
        g.disable(g.SCISSOR_TEST);

        const a=sample(540,dry), b=sample(540,wet), mask=sample(540,{...dry,probe:1});
        let changed=0, total=0, max=0;
        for(let i=0;i<a.length;i+=4) if(mask[i]<128){
            const d=rgbDiff(a,b,i);
            ++total; if (d>24) ++changed;
            max=Math.max(max,d);
        }
        return {exit,end,edge,peak,changed,total,max};
    }""", MODES[2:4])
    print('wet', result, flush=True)
    duration = result['end'] - result['exit']
    assert 120 < duration < 360
    start, prev, final, cleared = result['edge']
    assert start > 8 and prev > 8 >= final and cleared == 0
    assert result["peak"] > 24
    assert result['changed'] > 1000


def check_clip(page):
    for i, mode in enumerate(MODES):
        s = page.evaluate('opts => (' + SATURATION + ')(sample(360,opts),960)', mode)
        print('saturation', i, s, flush=True)
        assert s['pixels'] == 518400 and s['clip'] < .01 * s['pixels']


def check_controls(page):
    # Compare pixel-exact replays after seeking backwards, including the wet trail.
    page.evaluate("""()=>{
        const image = t=>{
            NagiFX.frame(t);
            return document.querySelector('canvas').toDataURL();
        };
        const ticks=[0,176,185,207,360,540,720,1080];
        const reference = ticks.map(image);
        for (const i of [2,6,3,1,5,0,7,4]) {
            if (image(ticks[i])!==reference[i]) throw Error('seek '+ticks[i]);
        }
    }""")
    page.locator('#seek').fill('184')
    page.locator('#step').click()
    assert page.evaluate('NagiFX.paused && NagiFX.core.ticks()===185')
    page.locator('#join').tap()
    page.wait_for_function('NagiFX.core.ticks()>=177')
    assert page.evaluate('!NagiFX.paused && NagiFX.speed===.25')
    page.locator('#play').click()
    assert page.evaluate('NagiFX.paused')
    page.locator('#slow').tap()
    assert page.evaluate('NagiFX.speed===1')
    page.locator('#again').click()
    page.wait_for_function('NagiFX.core.ticks()>0')
    assert page.evaluate('!NagiFX.paused && NagiFX.core.ticks()<177')
    page.mouse.move(700,190)
    page.mouse.down()
    page.mouse.move(340,310,steps=3)
    assert page.evaluate('NagiFX.paused && NagiFX.core.ticks()>500')
    page.mouse.move(525,250,steps=3)
    page.mouse.up()
    assert page.evaluate('NagiFX.core.ticks()<350')
    page.locator('#seek').fill('1079')
    page.locator('#play').click()
    page.wait_for_function('NagiFX.paused && NagiFX.core.ticks()===1080')

    for w,h in [(1366,768), (960,540), (768,1024), (568,320), (480,270), (390,844), (320,568)]:
        page.set_viewport_size({'width': w, 'height': h})
        assert page.evaluate("""()=>{
            const d=document.documentElement;
            const controls=[...document.querySelectorAll('button,input')];
            return d.scrollWidth<=innerWidth && d.scrollHeight<=innerHeight+1 &&
                controls.every(el=>{
                    const r=el.getBoundingClientRect();
                    return r.width>=44 && r.height>=44 && r.left>=0 && r.right<=innerWidth &&
                        r.top>=0 && r.bottom<=innerHeight &&
                        el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                });
        }"""), (w,h)
        box = page.locator('#scene').bounding_box()
        page.touchscreen.tap(box['x']+box['width']*.49,box['y']+box['height']*.49)
        assert page.evaluate('NagiFX.paused && Math.abs(NagiFX.core.ticks()-360)<12'), (w,h)
    page.emulate_media(reduced_motion='reduce')
    page.reload()
    page.wait_for_function('window.__engineReady')
    assert page.evaluate('NagiFX.paused && NagiFX.core.ticks()===0')
    print('seek: 8/8, UI + touch: 7/7, reduced motion: paused')


PAIRS = [
    (185, '液橋が育つあいだ', '接触した瞬間に球を一つにすると、両端の輪郭が飛ぶ。'
     '二つの球の間を滑らかにつなぎ、30 tick かけて重心に寄せた。'
     '上側のくびれと二つの反射光を見比べる。', '即時合体', '液橋あり'),
    (360, '滴を通して見る主脈', '背景をその位置で読むと、透明な滴の中でも主脈が直進する。'
     '空気から水へ入る向きを法線から求めて葉の参照点をずらした。'
     '画面中央、滴の左右の主脈を結ぶ線より中の明るい線が下がって見えるか確認する。', '等倍', '屈折率 1.333'),
    (540, '通り過ぎたあとの濡れ色', '現在の位置だけで色を決めると、滴の後ろがすぐ乾く。'
     '葉の各点が最後に濡れた時刻を覚えて、少しずつ地の色へ戻す。'
     '滴の右上、画面中央に向かって残る深い緑の帯と、透けて見える葉脈を比べる。', '履歴なし', '接触履歴あり'),
]


def compare(page, version, digest):
    out = ['''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>はっぱと しずく ｜ C01 描画比較</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:4vw;max-width:1550px;color:#14352a;background:#f6f7ec;
font:16px/1.8 system-ui,sans-serif}h1,h2,p{margin:.4em 0}p{max-width:55em}a,b{color:#236449}
section{border-top:1px solid #b3c8af;margin:2em 0;padding-top:1em}small{overflow-wrap:anywhere}
.pair{display:flex;gap:1em;margin:1em 0}figure{margin:0;flex:1}figcaption{font-weight:bold}
img{display:block;width:100%;border-radius:12px}button{background:#164638;color:white;border:0;
padding:.6em 1.2em;border-radius:2em;cursor:pointer;font:inherit}.large{display:block}
.large figure{margin-bottom:1em}@media(max-width:770px){.pair{display:block}button{display:none}}
</style>
<b>NagiFX　/　C01　水 × 表面張力・屈折</b><h1>はっぱと しずく</h1>
<p>各組で一つの機能だけ切り替えた。前の組で採用した機能はそのまま使う。
操作パネルを除く描画全体を WebP で記録。数値は圧縮前に測定した。</p>
<a href="BENCH.md">判定式と実測</a>　<a href="verify.py">検査コード</a><br>
<small>seed 72122　/　無入力　/　固定画角　/　960 × 540　/　DPR 1　/　120 Hz<br>''',
           f'Chromium {version}　/　SwiftShader　/　HTML SHA-256　{digest}</small>']
    for i, (tick, title, details, before, after) in enumerate(PAIRS):
        out.append(f'<section id="p{i+1}"><b>0{i+1}　/　{tick} tick　({tick/120:.3f} s)</b>'
                   f'<h2>{title}</h2><p>{details}</p><div class="pair">')
        images = []
        for j, name in enumerate([f'Before　{before}', f'After　{after}']):
            img = page.evaluate('([t,opts])=>capture(t,opts)', [tick, MODES[i+j]])
            assert img.startswith('data:image/webp;base64,') and img not in images
            images.append(img)
            out.append(f'<figure><img width="960" style="height:auto" alt="{title} {name}" src="{img}">\n'
                       f'<figcaption>{name}</figcaption></figure>')
        out.append('</div><button aria-pressed="false">大きく見る</button>')
        if i == 1:
            out.append('<details><summary>計測用の主脈を見る（同時刻・目盛り間隔 10 px）</summary>'
                       '<p>主脈の経路を白線に替え、反射を除いた表示。左上 (368, 208) から 224 × 128 px。'
                       '中心付近の x = 473 列で線の明るさの重心を比較する。</p><div class="pair">')
            for j, name in enumerate(['Before', 'After']):
                crop = page.evaluate("""opts=>{
                    NagiFX.frame(360,{...opts,probe:2,ruler:true});
                    const c=document.createElement('canvas'); c.width=224; c.height=128;
                    c.getContext('2d').drawImage(document.querySelector('#scene'),-368,-208);
                    return c.toDataURL();
                }""", MODES[1+j])
                out.append(f'<figure><img src="{crop}" alt="主脈の目盛り {name}"><figcaption>{name}</figcaption></figure>')
            out.append('</div></details>')
        out.append('</section>')
    out.append('''<p>再現は challenges/c01 で <code>./build.sh &amp;&amp; python3 verify.py --compare</code>。</p>
<script>for (const btn of document.querySelectorAll('button')) btn.onclick=()=>{
    const zoom=btn.previousElementSibling.classList.toggle('large');
    btn.textContent=zoom?'並べて見る':'大きく見る';
    btn.setAttribute('aria-pressed',zoom);btn.parentElement.scrollIntoView();
};</script></html>''')
    (HERE/'COMPARE.html').write_text('\n'.join(out)+'\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare', action='store_true', help='regenerate COMPARE.html')
    args = parser.parse_args()
    digest = hashlib.sha256(DEMO.read_bytes()).hexdigest()
    with sync_playwright() as pw:
        chrome = os.getenv('CHROMIUM') or (str(SDK) if SDK.is_file() else None)
        browser = pw.chromium.launch(executable_path=chrome, args=FLAGS)
        print(browser.version, digest, flush=True)
        page = browser.new_page(viewport={'width': 960, 'height': 540}, has_touch=True)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.goto(DEMO.as_uri())
        page.wait_for_function('window.__engineReady')
        page.evaluate(INIT)
        check_motion(page)
        check_lens(page)
        check_wet(page)
        check_clip(page)
        if args.compare:
            compare(page, browser.version, digest)
        check_controls(page)
        browser.close()
        assert not errors, errors
    print('PASS')

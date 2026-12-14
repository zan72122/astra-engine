"""Scripted captures of the actual embedded C1 module. No server is needed."""
from pathlib import Path
import argparse
import hashlib
import os
import statistics
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SDK = Path('/workspace/.nagifx-sdk/qa/bin/chromium')
CHROME = os.environ.get('CHROMIUM', str(SDK) if SDK.is_file() else None)
FLAGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
         '--ignore-gpu-blocklist', '--disable-dev-shm-usage']


def open_demo(browser, errors):
    page = browser.new_page(viewport={'width': 960, 'height': 540},
                            device_scale_factor=1, has_touch=True)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    page.goto((HERE/'C1.html').as_uri())
    page.wait_for_function('window.__engineReady', timeout=20000)
    return page


# Read immediately after render because the WebGL buffer is not preserved.
SNAP = """([k,options])=>{
    const stats=NagiFX.frame(k,options);
    const frame=document.createElement('canvas');
    const ground=document.getElementById('floor');
    frame.width=ground.width; frame.height=ground.height;
    const c=frame.getContext('2d',{willReadFrequently:true});
    c.drawImage(ground,0,0);
    c.drawImage(document.getElementById('spray'),0,0);
    const rgba=c.getImageData(0,0,frame.width,frame.height).data;
    let clip=0,changed=0,worst=0;
    const prev=window.previous || rgba;
    for(let i=0;i<rgba.length;i+=4){
      const d=Math.max(Math.abs(prev[i]-rgba[i]),Math.abs(prev[i+1]-rgba[i+1]),Math.abs(prev[i+2]-rgba[i+2]));
      if(d>24)changed++;
      worst=Math.max(worst,d);
      if(Math.min(rgba[i],rgba[i+1],rgba[i+2])===255)clip++;
    }
    window.previous=rgba;
    return {stats,clip,changed,worst,n:rgba.length/4,image:frame.toDataURL('image/webp',.87)};
}"""


GAPS = """([k,ribbon])=>{
    NagiFX.frame(k,{ribbon});
    const canvas=document.getElementById('spray');
    const g=canvas.getContext('2d');
    const w=canvas.width,h=canvas.height,buf=g.getImageData(0,0,w,h).data;
    const l=NagiFX.line;
    let n=0,bad=0,max=0,run=0;
    for(let j=1;j<l.length;j++){
      const a=l[j-1],b=l[j];
      const count=Math.ceil(Math.hypot(a.x-b.x,a.y-b.y)*w/1280);
      for(let i=0;i<count;i++){
        const x=Math.floor((a.x+(b.x-a.x)*i/count)*w/1280);
        const y=Math.floor((a.y+(b.y-a.y)*i/count)*h/720);
        n++;
        if(buf[(y*w+x)*4+3]<128){bad++;max=Math.max(max,++run)}
        else run=0;
      }
    }
    return {k,ribbon,n,bad,max};
}"""


def inspect(page):
    def snap(t, **options):
        v = page.evaluate(SNAP, [round(t*120), options])
        print(t, options, {k: x for k, x in v.items() if k!='image'}, flush=True)
        assert v['n'] == 960*540
        s = v['stats']
        assert not s['bad'] and not s['edge']
        assert abs(s['input']-s['air']-s['water']-s['soil']) <= max(s['input'], 1)*1e-5
        return v

    base = snap(4, flow=False)
    spread = snap(4)
    assert spread['stats']['area'] > base['stats']['area']
    bright = snap(3, gain=1)
    three = snap(3)
    assert spread['stats']['area'] > three['stats']['area']
    assert three['clip'] < .01*three['n']
    snap(12, trace=False)
    plain = snap(12, trace=False)
    mark = snap(12)
    stable = snap(10)
    assert plain['changed'] == 0 and mark['changed'] > .1*mark['n']
    assert mark['stats']['water'] == 0 and mark['stats']['mark'] > 0
    assert stable['worst'] == 0
    single = snap(1.6, ribbon=False)
    stream = snap(1.6)
    for k in (150, 168, 192, 216, 240, 264, 288):
        a, b = [page.evaluate(GAPS, [k, ribbon]) for ribbon in (False, True)]
        print(a, b, flush=True)
        assert a['n'] == b['n'] > 0 and a['bad'] > b['bad'] == 0
    return [(base, spread), (plain, mark), (bright, three), (single, stream)]


def fixed_steps(page):
    result = page.evaluate("""()=>{
      NagiFX.frame(0);
      const m=NagiFX.core;
      let maxError=0,bad=0,edge=0,peak=0,maxArea=0,peakAt=0,dryAt=0;
      let first=0,last=0,firstContact=0,maxLiveAt=0,prev=0,loss=0,empty=0;
      for(let i=1;i<=1440;i++){
        m.advance(1);
        const s=NagiFX.stats();
        if(s.input>0&&first===0)first=i;
        if(s.input>prev)last=i;
        prev=s.input;
        if(s.landed&&!firstContact)firstContact=i;
        if(s.count>peak){peak=s.count;maxLiveAt=i}
        if(s.area>maxArea){maxArea=s.area;peakAt=i}
        if(firstContact&&!s.water&&!dryAt)dryAt=i;
        if(first&&!s.count&&!empty)empty=i;
        const err=Math.abs(s.input-s.air-s.water-s.soil)/Math.max(s.input,1);
        if(err>1e-5)loss++;
        maxError=Math.max(maxError,err);
        bad+=s.bad;edge+=s.edge;
      }
      const final=NagiFX.stats();
      NagiFX.frame(0);
      NagiFX.seek(1440);
      let mismatch=0;
      // Non-monotone seeks exercise restoration from several checkpoints.
      for(const k of [841,120,1186,319,0,192,560,1440]){
        NagiFX.seek(k);
        const stats=JSON.stringify(NagiFX.stats());
        const texture=new Uint8Array(m.memory.buffer,m.texture(),m.width()*m.height()*4);
        const sample=texture.slice();
        NagiFX.frame(k);
        m.texture();
        if(stats!==JSON.stringify(NagiFX.stats())||!sample.every((x,i)=>x===texture[i]))mismatch++;
      }
      return {maxError,loss,bad,edge,peak,maxLiveAt,first,last,firstContact,empty,
              maxArea,peakAt,dryAt,final,mismatch};
    }""")
    print('WASM', result, flush=True)
    assert result['loss'] == result['bad'] == result['edge'] == result['mismatch'] == 0
    assert result['maxError'] < 1e-5 and 0 < result['peak'] < 2048
    assert result['first'] < result['firstContact'] < result['last'] < result['empty']
    assert result['empty'] < result['peakAt'] < result['dryAt'] < 1440
    assert result['final']['born'] == result['final']['landed']
    assert result['final']['area'] == result['final']['count'] == 0


def controls(page):
    page.evaluate('NagiFX.frame(192)')
    page.locator('#step').click()
    assert page.evaluate('NagiFX.paused && NagiFX.core.ticks()===193')
    page.keyboard.press('ArrowLeft')
    assert page.evaluate('NagiFX.core.ticks()===192')
    for speed in ['0.5×', '0.25×', '1×']:
        page.locator('#speed').click()
        assert page.locator('#speed').inner_text() == speed
    page.locator('#seek').fill('560')
    assert page.evaluate('NagiFX.paused && NagiFX.core.ticks()===560')
    page.locator('#play').click()
    page.wait_for_function('NagiFX.core.ticks()>572')
    page.locator('main').click()
    assert page.evaluate('NagiFX.paused')
    page.locator('#restart').click()
    page.wait_for_function('NagiFX.core.ticks()>0 && NagiFX.core.ticks()<120')
    page.locator('[data-k="1186"]').click()
    page.wait_for_function('NagiFX.paused && NagiFX.core.ticks()===1440')
    assert page.locator('#absorbed').inner_text() == '100%'
    assert page.evaluate('NagiFX.stats().mark>0 && __particleCount===0')
    page.locator('#play').click()
    page.wait_for_function('!NagiFX.paused && NagiFX.core.ticks()<120')
    for w, h in [(390, 844), (844, 390), (1440, 900), (320, 568), (960, 540)]:
        page.set_viewport_size({'width': w, 'height': h})
        page.wait_for_function("Math.abs(document.querySelector('canvas').width-document.querySelector('canvas').getBoundingClientRect().width)<1")
        assert page.evaluate("""()=>{
          const controls=[...document.querySelectorAll('button,input')].filter(x=>x.offsetWidth);
          return document.documentElement.scrollWidth<=innerWidth &&
            controls.every(x=>{
              const r=x.getBoundingClientRect();
              return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight;
            });
        }"""), (w,h)
        if w == 390:
            page.locator('[data-k="560"]').tap()
            page.wait_for_function('NagiFX.core.ticks()>=560')
            page.locator('main').tap()
            assert page.evaluate('NagiFX.paused')
    print('PASS UI (play, stop, speed, single step, seek, restart, end hold, touch, 5 viewports)')


BENCH = """async()=>{
  const raf=()=>new Promise(requestAnimationFrame);
  const start=await raf();let now=start;
  while(now-start<2000)now=await raf();
  const base=now,t0=NagiFX.core.ticks(),dt=[],counts=[];
  while(now-base<6000){
    const t=await raf();dt.push(t-now);now=t;
    if(!__engineReady||!Number.isFinite(__fps)||NagiFX.paused||
        NagiFX.core.count()!==__particleCount)throw Error('telemetry');
    counts.push(__particleCount);
  }
  const end=NagiFX.core.ticks();
  dt.sort((a,b)=>a-b);
  return {start:t0,end,seconds:(now-base)/1000,simSeconds:(end-t0)/120,
          intervals:dt.length,fps:dt.length*1000/(now-base),
          p95ms:dt[Math.ceil(.95*dt.length)-1],maxGap:dt.at(-1),
          min:Math.min(...counts),max:Math.max(...counts),
          mean:counts.reduce((a,b)=>a+b,0)/counts.length};
}"""


def bench(browser, errors):
    runs = []
    for i in range(3):
        page = open_demo(browser, errors)
        run = page.evaluate(BENCH)
        print(i+1, run, flush=True)
        assert run['end'] > run['start'] and run['seconds'] >= 6
        runs.append(run['fps'])
        page.close()
    print('median FPS', statistics.median(runs))


def comparison(pairs, version):
    # Store actual rendered frames as data URIs. No WASM or network is needed
    # for the comparison. Counters are taken before lossy WebP compression.
    (base, spread), (plain, mark), (bright, three), (single, stream) = pairs
    captions = [
        ('水流の隙間', '粒子のみ', '帯を併用',
         '発生位置が散らばると粒子の間から床が見える。発生時刻で束ねた断面を接続し、流れの外側には飛沫を残した。口元から着水点まで拡大して確認する。'),
        ('着水後の広がり', '着地点に保持', '隣のセルへ移動',
         '同じ着地点でも移動を止めると水が深く積み上がる。水面の高さの差から辺の流量を求めた。水深 0.04 以上のセル数と、石の目地を越えて進む縁を見る。'),
        ('反射の白飛び', '反射 1.00 倍', '反射 0.58 倍',
         '着水時の波が重なると白い塊になった。光の寄与だけを下げた。水面の明るい側で、隣り合う波の輪郭を見分けられるか確認する。'),
        ('吸収後の濡れ色', '現在の深さだけ', '累積吸収量も表示',
         '深さだけを使うと水が引いた所はすぐ元に戻る。表面から差し引いた量を床に保持し、石の色に反映した。どちらも表面水量はゼロ。目地をまたぐ輪郭が残るか確認する。')
    ]
    header = """<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>C1　水のゆくえ ｜ 描画比較</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#f8f6ef;color:#163f44;font:16px/1.75 system-ui,sans-serif;max-width:1360px;padding:4vw}
header{margin-bottom:2rem}h1,h2{line-height:1.35;margin:.3em 0}h1{font-size:clamp(1.8rem,4vw,3.5rem)}
h2{font-size:clamp(1.2rem,2.2vw,1.65rem)}p{max-width:56em;margin:.55em 0}
strong,a{color:#00757e}small{overflow-wrap:anywhere}section{border-top:1px solid #c8d3cd;padding:1.65em 0 2.8em}
.pair{display:flex;gap:10px;margin-top:1em;position:relative}figure{margin:0;position:relative;flex:1}
figcaption{padding:.5em 0;color:#173d40;font-size:.9rem;font-weight:600}
img{width:100%%;height:auto;display:block;border-radius:8px}
button{cursor:pointer;color:white;background:#17454a;padding:.6em 1.2em;border:0;border-radius:3em;font:inherit;font-size:.9rem}
section.zoom .pair{display:block}section.zoom figure{margin-bottom:1em}
@media(max-width:640px){.pair{display:block}button{display:none}}
</style>
<header><strong>NagiFX　 /　 C1　 水 × 流体</strong><h1>水のゆくえ</h1>
<p>同じフレームを、変更箇所だけ切り替えて描画した。各組の左が Before、右が After。縦に並ぶ場合は上が Before。時刻は再生開始からの秒数。</p>
<small>seed 72122　/　入力なし　/　固定画角　/　960 × 540　/　DPR 1　/　Chromium %s　/　SwiftShader<br>
C1.html SHA-256　%s</small></header>""" % (
        version, hashlib.sha256((HERE/'C1.html').read_bytes()).hexdigest())
    sections = []
    for index, ((title, before, after, detail), (a, b)) in enumerate(
        zip(captions, [(single, stream), (base, spread), (bright, three), (plain, mark)]), 1
    ):
        assert a['stats']['ticks'] == b['stats']['ticks']
        t = a['stats']['ticks']/120
        figures = []
        for name, row in [(before, a), (after, b)]:
            metric = [
                f"生存 {row['stats']['count']:,} 粒",
                f"水面 {row['stats']['area']:,} セル",
                f"全色飽和 {row['clip']:,} 画素",
                f"対照から 24 階調超 {row['changed']:,} 画素"
            ][index-1]
            figures.append(f"""<figure><img width="960" height="540" alt="{title}　{name}" src="{row['image']}">
<figcaption>{name}　/　{metric}</figcaption></figure>""")
        sections.append(f"""<section><strong>0{index}　/　{t:.2f} s</strong>
<h2>{title}</h2><p>{detail}</p><div class="pair">{''.join(figures)}</div>
<button aria-pressed="false">大きく見る</button></section>""")
    footer = """<p>再現には C1 で <code>./build.sh</code>、続けて <code>python3 verify.py --compare</code> を実行する。
計数は WebP 圧縮前の画素から取得。バケツと飛沫を含み、操作パネルは含まない。</p>
<a href="BENCH.md">実測と判定式</a>　<a href="README.md">ビルドと操作</a>
<script>for(const button of document.querySelectorAll('button'))button.onclick=()=>{
const large=button.parentElement.classList.toggle('zoom');
button.textContent=large?'並べて見る':'大きく見る';
button.setAttribute('aria-pressed',large);button.parentElement.scrollIntoView();
}</script></html>"""
    (HERE/'COMPARE.html').write_text(header+'\n'+'\n'.join(sections)+'\n'+footer, 'utf8')


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--bench', action='store_true')
    group.add_argument('--compare', action='store_true', help='refresh COMPARE.html from real frames')
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=FLAGS)
        errors = []
        print('Chromium', browser.version, 'C1.html SHA-256',
              hashlib.sha256((HERE/'C1.html').read_bytes()).hexdigest(), flush=True)
        if args.bench:
            bench(browser, errors)
        else:
            page = open_demo(browser, errors)
            fixed_steps(page)
            pairs = inspect(page)
            controls(page)
            if args.compare:
                comparison(pairs, browser.version)
        browser.close()
        assert not errors, errors
        print('PASS')


if __name__ == '__main__':
    main()

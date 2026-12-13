"""Verify the actual embedded WASM and WebGL frame, without a development server."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
WORK = HERE / 'work'
HTML = WORK / 'index.html'
SDK_BROWSER = Path('/workspace/.nagifx-sdk/qa/bin/chromium')
LAUNCH = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
          '--ignore-gpu-blocklist', '--disable-dev-shm-usage']
VIEW = dict(width=960, height=540)

# readPixels and the capture have to happen in the same task as draw().
EXPOSURE = """function exposure() {
  const gpu = document.querySelector('#gpu'), g = gpu.getContext('webgl2');
  const pixels = new Uint8Array(gpu.width * gpu.height * 4);
  g.readPixels(0, 0, gpu.width, gpu.height, g.RGBA, g.UNSIGNED_BYTE, pixels);
  let clip = 0, maxRun = 0, peak = 0, run = 0, near = 0;
  for (let i = 0; i < pixels.length; i += 4) {
    if (i % (gpu.width * 4) === 0) run = 0;
    const v = Math.min(pixels[i], pixels[i+1], pixels[i+2]);
    peak = Math.max(peak, v);
    if (v >= 245) ++near;
    if (v === 255) { ++clip; maxRun = Math.max(maxRun, ++run); }
    else run = 0;
  }
  if (g.getError()) throw Error('WebGL');
  return {clip, pixels:pixels.length / 4, maxRun, near, peak, image:gpu.toDataURL('image/webp', .92)};
}"""

FRAME = """([ticks, flags, touch, coast = 0]) => {
  """ + EXPOSURE + """
  const {core:c, pause, reset, draw} = NagiFX;
  pause(true);
  reset(ticks, flags);
  if (coast) {
    NagiFX.emission(false);
    c.advance(coast);
  }
  let target = null;
  if (touch) {
    let i = 0;
    for (let j = 1; j < c.bubbleCount(); ++j)
      if (c.bubbleRadius(j) > c.bubbleRadius(i)) i = j;
    target = [c.bubbleX(i), c.bubbleY(i)];
    if (!c.tap(...target)) throw Error('tap missed');
    c.advance(18);
  }
  const n = draw();
  const data = new Float32Array(c.memory.buffer, c.data(), n * 12);
  if (!data.every(Number.isFinite) || n >= 31000) throw Error('GPU buffer');
  return {ticks:c.ticks(), target, live:c.count(), bubbles:c.bubbleCount(), orbits:c.orbits(),
    rain:c.rain(), popped:c.pops(), events:c.events(), fragments:c.fragments(), lost:c.dropped(),
    landed:c.contacts(), deposits:c.deposits(), marks:c.marks(),
    sprites:n, ...exposure()};
}"""

EVENTS = """flags => {
  const {core:c, reset} = NagiFX;
  reset(0, flags);
  let failures = 0, maxDelta = 0, previous = 0, previousEvents = 0;
  for (let tick = 1; tick <= 3600; ++tick) {
    c.advance(1);
    const exited = c.births() - c.bubbleCount();
    const delta = Math.abs((exited - previous) - (c.events() - previousEvents));
    failures += delta;
    maxDelta = Math.max(maxDelta, delta);
    previous = exited;
    previousEvents = c.events();
    if (exited !== c.pops() || c.fragments() !== 28 * c.events() ||
        c.count() !== c.bubbleCount()+c.rain()+c.orbits() || c.dropped())
      throw Error('accounting at ' + tick);
  }
  return {failed:failures, total:previous, maxDelta, children:c.fragments(), ticks:c.ticks()};
}"""


def cycle1(page):
    pair = [page.evaluate(FRAME, [360, mode, True]) for mode in [1, 0]]
    counts = [page.evaluate(EVENTS, mode) for mode in [1, 0]]
    a, b = pair
    assert a['target'] == b['target'] and a['popped'] == b['popped'] == 1
    assert a['events'] == 0 and b['events'] == 1 and b['rain']-a['rain'] == 28
    assert counts[0]['failed'] == counts[1]['total'] > 0 and counts[1]['failed'] == 0
    return pair, counts


HISTORY = """flags => {
  const {core:c, reset, emission} = NagiFX;
  const rows = [];
  const levels = () => Array.from({length:256}, (_,i)=>c.level(i));
  reset(0, flags);
  let contacts = 0, deposits = 0, failed = 0, maxDelta = 0;
  for (let tick = 1; tick <= 3600; ++tick) {
    if (tick === 2161) emission(false);
    c.advance(1);
    const delta = Math.abs(c.contacts()-contacts - (c.deposits()-deposits));
    failed += delta;
    maxDelta = Math.max(maxDelta, delta);
    contacts = c.contacts();
    deposits = c.deposits();
    if (c.fragments()+c.shed() !== c.rain()+contacts || c.dropped())
      throw Error('missing or duplicated grain at ' + tick);
    if ([360,720,1440,2160,3600].includes(tick))
      rows.push([tick/120,c.count(),contacts,deposits,Math.max(...levels())]);
  }
  const h = levels(), cells = h.filter(v=>v>0).length;
  c.advance(3600);
  const diff = levels().map((v,i)=>Math.abs(v-h[i]));
  if (c.count() || contacts!==c.contacts() || deposits!==c.deposits() ||
      diff.some(v=>v!==0) || h.some(v=>!(v>=0 && v<=47))) throw Error('unstable bed');
  reset();
  if (c.deposits() || c.marks() || levels().some(Boolean)) throw Error('reset');
  return {failed, contacts, maxDelta, cells, maxDrift:Math.max(...diff), rows};
}"""


def cycle2(page):
    pair = [page.evaluate(FRAME, [2160, mode, False, 1440]) for mode in [2, 0]]
    counts = [page.evaluate(HISTORY, mode) for mode in [2, 0]]
    a, b = pair
    assert a['live'] == b['live'] == 0 and a['landed'] == b['landed'] > 0
    assert a['deposits'] == 0 and b['deposits'] == b['landed']
    assert counts[0]['failed'] == a['landed'] and counts[1]['failed'] == 0
    assert counts[1]['cells'] > 0 and a['image'] != b['image']
    return pair, counts


# A1 exports are retained in C3. Use a distinct instance and the original
# presets so the control matches the shipped pages, including their camera.
def probes(page, presets):
    page.set_viewport_size(dict(width=1600, height=96))
    results = page.evaluate(A1, [presets, True])
    for i, pair in enumerate(results):
        for data in pair:
            assert data['gaps'] == data['seams'] == 0
        print('probe', ['D1', 'D2', 'D3', 'C3'][i], pair, flush=True)
    page.set_viewport_size(VIEW)


A1 = """async ([presets, test]) => {
  """ + EXPOSURE + """
  NagiFX.pause(true);
  const {instance} = await WebAssembly.instantiate(
    Uint8Array.from(atob(binary), ch => ch.charCodeAt(0)), {});
  const c = instance.exports;
  c._initialize();
  function probe(engine, idx, additive) {
    // A1 corrected path, same 160 spacings and 59 boundaries as tests/browser.py.
    const n = engine.probe(0);
    const buf = new Float32Array(engine.memory.buffer, engine.data(), 12*n);
    const gaps = Array.from({length:n-1}, (_,i)=>buf[(i+1)*12]-buf[i*12]);
    renderer.begin();
    renderer.paint({core:engine,idx,additive},canvas.getBoundingClientRect(),engine.probe(2),true);
    const gl = canvas.getContext('webgl2'), row = new Uint8Array(1600*4);
    gl.readPixels(0,48,1600,1,gl.RGBA,gl.UNSIGNED_BYTE,row);
    const delta = (x,y)=>Math.max(...[0,1,2].map(i=>Math.abs(row[4*x+i]-row[4*y+i])));
    const seams = Array.from({length:59}, (_,i)=>{
      const x=220+i*20;
      return Math.max(delta(x,x-5),delta(x-1,x-5));
    });
    if (gaps.length!==160 || gl.getError()) throw Error('probe');
    return {gaps:gaps.filter(v=>v>8).length,maxGap:Math.max(...gaps),
            seams:seams.filter(v=>v>24).length,maxDelta:Math.max(...seams)};
  }
  if (test) {
    NagiFX.reset();
    presets.push(null);
  }
  return presets.map((p, idx) => {
    if (!p) return [true,false].map(a=>probe(NagiFX.core,3,a));
    c.reset(idx, p.seed);
    c.emitter(p.rateOverTime, ...p.startLifetime, ...p.startSpeed, ...p.startSize,
      p.spread, p.drag, ...p.gravity, ...p.wind, p.fluidCoupling);
    p.colorOverLifetime.forEach(([u,col,a]) => c.colorKey(u,parseInt(col.slice(1),16),a));
    p.sizeOverLifetime.forEach(([u,s]) => c.sizeKey(u,s));
    for(const f of p.fields) c.field(...f.center, f.radius, f.attraction, f.vortex);
    for(const o of p.colliders) c.collider(['floor','circle','box'].indexOf(o.type),
      ...o.center, ...o.halfSize, o.bounce, o.friction);
    c.tune(...p.controls);
    if (test) return [true,false].map(a=>probe(c,idx,a));
    c.advance(360);
    const n = c.render(1);
    return [true, false].map(additive => {
      renderer.begin();
      renderer.paint({core:c, idx, additive},canvas.getBoundingClientRect(),n);
      return {ticks:c.ticks(), live:c.count(), sprites:n, seed:p.seed, ...exposure()};
    });
  });
}"""


def cycle3(page):
    presets = [json.loads((HERE.parents[1] / 'presets' / (name + '.json')).read_text())
               for name in ['water', 'boost', 'stars']]
    pairs = page.evaluate(A1, [presets, False])
    for a, ref in zip(pairs, [(3240, 309), (1950, 2792), (1240, 2893)]):
        assert (a[0]['live'], a[0]['clip']) == ref, (a[0]['live'], a[0]['clip'])
    for t in (3, 12, 45):
        pairs.append([page.evaluate(FRAME, [120*t, mode, False]) for mode in (4, 0)])
    names = ['D1 / 3s', 'D2 / 3s', 'D3 / 3s', 'C3 / 3s', 'C3 / 12s', 'C3 / 45s']
    results = [{}, {}]
    for name, (a, b) in zip(names, pairs):
        assert all(a[k] == b[k] for k in ('live', 'sprites', 'ticks', 'pixels'))
        assert b['pixels'] == 518400 and b['clip'] < b['pixels'] * .01
        assert b['clip'] <= a['clip'] and b['near'] <= a['near'], name
        for result, frame in zip(results, (a, b)):
            result[name] = [frame[k] for k in ('live', 'clip', 'maxRun', 'near', 'peak')]
    probes(page, presets)
    return pairs[4], results, list(zip(names, pairs))


def compare(round_id, pair, counts, digest, extra=None):
    # WebP from the running canvas, embedded as text so the report works offline.
    title, reason, fix, condition = {
        1: ('破裂の受け渡し', '寿命や接触で親だけを消すと、次の状態を描く粒子が残らない。',
            '親をプールから外す直前に一度だけ輪と28粒を発生。自然破裂とタップで同じ処理を使う。',
            '360 tick 時点の最大半径の泡を中心タップし、18 tick 後に描画。下段は別途無入力で30秒。'),
        2: ('接地後の残光', '着地した粒子のスロットだけを解放すると、発生停止後は空の背景に戻る。',
            '接地位置を256列の高さに反映し、直近3,600粒の色と位置を保持する。',
            '18秒まで発生し、以降は発生オフ。30秒時点で描画。rows は秒、空中の粒数、接地累計、堆積累計、最大高さ（論理px）。maxDrift は30〜60秒の最大高さ変化。'),
        3: ('光の重なり', '明るい粒が重なると加算だけでは色が失われ、白い塊になる。',
            '強い光を圧縮し、同時にその光の強度で下層の寄与を減らす。配置と粒数を共通にした。',
            '主画像は無入力12秒。下段の各配列は生存数、全色255の画素数、最長の水平連続長（px）、全色245以上の画素数、RGB最小成分の最大値。D1〜3は元のシードと画角。'),
    }[round_id]
    cards = []
    for label, frame, metrics in zip(['Before', 'After'], pair, counts):
        details = {k:v for k,v in frame.items() if k != 'image'}
        cards.append(f"""<section><h2>{label}</h2><a href="#{label}">
        <img alt="{label}の検査フレーム" id="{label}" width="960" height="540" src="{frame['image']}"></a>
        <pre>{json.dumps(details, indent=2)}</pre><pre>{json.dumps(metrics, indent=2)}</pre></section>""")
    gallery = ''
    for name, frames in extra or []:
        if frames is pair:
            continue
        gallery += f'<h2>{name}　seed {frames[0].get("seed",91827)}</h2><main>'
        for frame in frames:
            gallery += f'<img alt="{name}" src="{frame["image"]}">'
        gallery += '</main>'
    report = f"""<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>C3 ｜ {title}</title><style>
body{{background:#080b1e;color:#e7e9ff;font:16px/1.7 system-ui;margin:4vw auto;padding:0 3vw;max-width:1800px}}
h1,h2,b{{color:#ffdc9d}}main{{display:grid;grid-template-columns:1fr 1fr;gap:2vw}}
section{{min-width:0}}img{{width:100%;height:auto;display:block}}pre{{background:#121632;padding:16px;line-height:1.45}}
code,pre{{overflow-wrap:anywhere;white-space:pre-wrap}}@media(max-width:740px){{main{{display:block}}}}
</style><h1>星のなごり　/　0{round_id}　{title}</h1>
<p><b>原因　</b>{reason}<br><b>変更　</b>{fix}<br><b>確認　</b>{condition}</p>
<p>同一 HTML の対照モードと採用モード。seed 91827、正面固定、960×540、DPR 1、120 tick/s。
数値は圧縮前に測定。画像は WebGL 画面を直接 WebP 化。<br>
<code>python3 verify.py {round_id}</code>　HTML SHA-256　<code>{digest}</code></p>
<main>{''.join(cards)}</main>{gallery}</html>"""
    (WORK / f'compare{round_id}.html').write_text(report, encoding='utf-8')


def new_page(browser, errors):
    page = browser.new_page(viewport=VIEW, device_scale_factor=1, has_touch=True)
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: errors.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
    page.goto(HTML.as_uri())
    page.wait_for_function('window.__engineReady')
    return page


def interactions(page):
    page.set_viewport_size(VIEW)
    page.evaluate('() => {NagiFX.pause(true); NagiFX.reset(720); NagiFX.draw()}')
    play = page.locator('#play')
    assert play.get_attribute('aria-label') == '再生'
    page.locator('#step').click()
    assert page.evaluate('NagiFX.core.ticks()') == 721
    page.locator('#speed').click()
    assert page.locator('#speed').inner_text() == '0.5×'
    page.locator('#emit').click()
    assert page.locator('#emit').get_attribute('aria-pressed') == 'false'
    page.evaluate('NagiFX.core.advance(1440)')
    page.wait_for_function('__particleCount===0 && NagiFX.core.deposits()>0')
    page.locator('#restart').click()
    assert page.evaluate('NagiFX.core.ticks()===0 && NagiFX.core.deposits()===0')
    assert page.locator('#emit').get_attribute('aria-pressed') == 'true'
    play.click()
    page.wait_for_function('!NagiFX.paused && NagiFX.core.ticks()>20')
    play.click()
    assert page.evaluate('NagiFX.paused')
    # Use the actual displayed sprite centre to drive mouse and touch events.
    for w, h, tap in [(960, 540, page.mouse.click), (390, 844, page.touchscreen.tap)]:
        page.set_viewport_size(dict(width=w, height=h))
        target = page.evaluate("""() => {
          const {core:c, reset, draw} = NagiFX;
          reset(360);
          draw();
          let m=0;
          for (let i=1; i<c.bubbleCount(); ++i)
            if (c.bubbleRadius(i)>c.bubbleRadius(m)) m=i;
          const cam=camera();
          return [innerWidth/2 + (c.bubbleX(m)-640)*cam.x,
                  innerHeight/2 + (c.bubbleY(m)-360)*cam.y];
        }""")
        tap(*target)
        assert page.evaluate('held===null && core.events()===1 && core.fragments()===28')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print('input', w, h, target, 'PASS', flush=True)
    page.set_viewport_size(VIEW)


def endurance(page):
    stats = page.evaluate("""() => {
      const {core:c, reset, draw} = NagiFX;
      // Check actual stream bytes, including marks and animated glints.
      const sample = () => new Uint8Array(c.memory.buffer, c.data(), c.render(1)*48).slice();
      reset(1440);
      const first=sample();
      reset();
      for (let i=0;i<144;++i) c.advance(10);
      const second=sample();
      if (first.length!==second.length || first.some((v,i)=>v!==second[i]))
        throw Error('fixed-step split');
      reset();
      let maxLive=0, maxSprites=0;
      for(let s=1;s<=120;++s) {
        c.advance(120);
        const n=c.render(1);
        maxLive=Math.max(maxLive,c.count());
        maxSprites=Math.max(maxSprites,n);
        if (c.dropped() || n>=31000 || c.count()>=12000 ||
            c.contacts()!==c.deposits() || c.marks()!==Math.min(3600,c.contacts()) ||
            c.events()+c.bubbleCount()!==c.births() ||
            c.fragments()+c.shed()!==c.rain()+c.contacts() ||
            !new Float32Array(c.memory.buffer,c.data(),12*n).every(Number.isFinite))
          throw Error('long run at ' + s);
      }
      draw();
      const maxHeight = Math.max(...Array.from({length:256}, (_,i)=>c.level(i)));
      if (maxHeight>47 || !Number.isFinite(maxHeight)) throw Error('height');
      return {splitBytes:first.length, ticks:c.ticks(), live:c.count(), maxLive, maxSprites,
              pops:c.events(), contacts:c.contacts(), marks:c.marks(), maxHeight, lost:c.dropped()};
    }""")
    print('long run', stats, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('round', nargs='?', type=int, choices=[1, 2, 3],
                        help='omit to run all three plus interaction and endurance tests')
    parser.add_argument('--record', action='store_true', help='write fresh comparison reports in work/')
    args = parser.parse_args()
    digest = hashlib.sha256(HTML.read_bytes()).hexdigest()
    print('HTML', digest, flush=True)
    errors = []
    browser_path = os.getenv('CHROMIUM', str(SDK_BROWSER) if SDK_BROWSER.is_file() else None)
    os.environ['TMPDIR'] = str(WORK)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_path, args=LAUNCH)
        print('Chromium', browser.version, flush=True)
        page = new_page(browser, errors)
        for i, test in enumerate([cycle1, cycle2, cycle3], 1):
            if args.round is not None and i != args.round:
                continue
            pair, counts, *extras = test(page)
            for frame, result in zip(pair, counts):
                print({k:v for k,v in frame.items() if k != 'image'}, result, flush=True)
            if args.record:
                compare(i, pair, counts, digest, *extras)
        if args.round is None:
            interactions(page)
            endurance(page)
        page.close()
        browser.close()
    assert not errors, errors
    print('PASS', flush=True)


if __name__ == '__main__':
    main()

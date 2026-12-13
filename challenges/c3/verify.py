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
FRAME = """([ticks, flags, touch, coast = 0]) => {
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
  const gpu = document.querySelector('#gpu');
  const g = gpu.getContext('webgl2');
  const pixels = new Uint8Array(gpu.width * gpu.height * 4);
  g.readPixels(0, 0, gpu.width, gpu.height, g.RGBA, g.UNSIGNED_BYTE, pixels);
  let clip = 0;
  for (let i = 0; i < pixels.length; i += 4)
    if (Math.min(pixels[i], pixels[i+1], pixels[i+2]) === 255) ++clip;
  const data = new Float32Array(c.memory.buffer, c.data(), n * 12);
  if (!data.every(Number.isFinite) || n >= 31000 || g.getError()) throw Error('GPU buffer');
  return {ticks:c.ticks(), target, live:c.count(), bubbles:c.bubbleCount(), orbits:c.orbits(),
    rain:c.rain(), popped:c.pops(), events:c.events(), fragments:c.fragments(), lost:c.dropped(),
    landed:c.contacts(), deposits:c.deposits(), marks:c.marks(),
    sprites:n, clip, pixels:pixels.length / 4, image:gpu.toDataURL('image/webp', .92)};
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
    assert a['events'] == 0 and b['events'] == 1 and b['rain'] == 28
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


def compare(round_id, pair, counts, digest):
    # WebP from the running canvas, embedded as text so the report works offline.
    title, reason, fix, condition = {
        1: ('破裂の受け渡し', '寿命や接触で親だけを消すと、次の状態を描く粒子が残らない。',
            '親をプールから外す直前に一度だけ輪と28粒を発生。自然破裂とタップで同じ処理を使う。',
            '360 tick 時点の最大半径の泡を中心タップし、18 tick 後に描画。下段は別途無入力で30秒。'),
        2: ('接地後の残光', '着地した粒子のスロットだけを解放すると、発生停止後は空の背景に戻る。',
            '接地位置を256列の高さに反映し、直近3,600粒の色と位置を保持する。',
            '18秒まで発生し、以降は発生オフ。30秒時点で描画。rows は秒、空中の粒数、接地累計、堆積累計、最大高さ（論理px）。maxDrift は30〜60秒の最大高さ変化。'),
    }[round_id]
    cards = []
    for label, frame, metrics in zip(['Before', 'After'], pair, counts):
        details = {k:v for k,v in frame.items() if k != 'image'}
        cards.append(f"""<section><h2>{label}</h2><a href="#{label}">
        <img alt="{label}の検査フレーム" id="{label}" width="960" height="540" src="{frame['image']}"></a>
        <pre>{json.dumps(details, indent=2)}</pre><pre>{json.dumps(metrics, indent=2)}</pre></section>""")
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
<main>{''.join(cards)}</main></html>"""
    (HERE / f'compare{round_id}.html').write_text(report, encoding='utf-8')


def new_page(browser, errors):
    page = browser.new_page(viewport=VIEW, device_scale_factor=1, has_touch=True)
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: errors.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
    page.goto(HTML.as_uri())
    page.wait_for_function('window.__engineReady')
    return page


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('round', type=int, choices=[1, 2])
    parser.add_argument('--record', action='store_true', help='write the comparison report')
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
        pair, counts = {1:cycle1, 2:cycle2}[args.round](page)
        for frame, result in zip(pair, counts):
            print({k:v for k,v in frame.items() if k != 'image'}, result, flush=True)
        if args.record:
            compare(args.round, pair, counts, digest)
        page.close()
        browser.close()
    assert not errors, errors
    print('PASS', flush=True)


if __name__ == '__main__':
    main()

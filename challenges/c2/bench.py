"""Measure rendered frames. Usage: python3 bench.py [weak strong studio ...]."""
from statistics import median
import json
import sys

from verify import (BROWSER, C2, FLAGS, ROOT, WORK, digest, open_page, preset, sync_playwright)

# Same RAF warmup, window and nearest-rank p95 as tests/browser.py.
SAMPLE = """async () => {
  const raf=()=>new Promise(ok=>requestAnimationFrame(ok));
  const start=await raf();
  let now=start;
  while(now-start<2000) now=await raf();
  const base=now, ticks=NagiFX.core.ticks();
  const gaps=[], particles=[];
  while(now-base<6000) {
    const t=await raf();
    gaps.push(t-now);
    now=t;
    particles.push(__particleCount);
    if (!__engineReady || !Number.isFinite(__fps) || !__particleCount) throw Error('telemetry');
  }
  gaps.sort((a,b)=>a-b);
  const g=document.getElementById('gpu').getContext('webgl2');
  const ext=g.getExtension('WEBGL_debug_renderer_info');
  return {renderer:ext && g.getParameter(ext.UNMASKED_RENDERER_WEBGL),
          intervals:gaps.length, ms:now-base, fps:gaps.length*1000/(now-base),
          p95ms:gaps[Math.ceil(.95*gaps.length)-1], min:Math.min(...particles),
          max:Math.max(...particles), average:particles.reduce((a,b)=>a+b,0)/particles.length,
          simSeconds:(NagiFX.core.ticks()-ticks)/120};
}"""


def run(browser, key, errors):
    path = ROOT / 'demos/D2_boost.html' if key == 'D2' else C2
    page = open_page(browser, path, errors)
    if key == 'studio':
        page.evaluate('NagiFX.select(1,false)')
    elif key != 'D2':
        page.evaluate('p=>NagiFX.apply(p)', preset(key))
    data = page.evaluate(SAMPLE)
    page.close()
    return data


def bench(keys):
    runs = {name: [] for name in keys}
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=BROWSER, args=FLAGS)
        version = browser.version
        for trial in range(3):
            for key in keys:
                row = run(browser, key, errors)
                runs[key].append(row)
                print(key, trial+1, row, flush=True)
        browser.close()
    assert not errors, errors
    for key, trials in runs.items():
        print(key, median(r['fps'] for r in trials), 'FPS')
    results = dict(chromium=version, c2SHA256=digest(C2), runs=runs)
    (WORK/'timing.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    bench(sys.argv[1:] or ('D2', 'weak', 'strong', 'studio'))

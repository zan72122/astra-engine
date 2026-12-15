"""RAF wall time follows tests/browser.py. Use fresh pages and rotate trial order."""
import json
from math import ceil
from lab import WORK, chromium, digest, scene

FRAMES = """async index => {
    const {fx}=NagiFX;
    if (document.querySelector('[aria-pressed="true"]').dataset.model!==String(index))
        throw Error('model mismatch');
    const {gl}=fx, ext=gl.getExtension('WEBGL_debug_renderer_info');
    const gpu=gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
    const raf=()=>new Promise(ok=>requestAnimationFrame(ok));
    const start=await raf();
    let now=start;
    while (now-start<2000) now=await raf();
    const base=now, first=fx.ticks(), gaps=[];
    while (now-base<6000) {
        const t=await raf();
        gaps.push(t-now);
        now=t;
        if (!__engineReady || __particleCount!==32 || !Number.isFinite(__fps))
            throw Error('telemetry');
    }
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL error');
    return {gpu,gaps,ms:now-base,first,last:fx.ticks()};
}"""


def trial(page, name, number):
    result = page.evaluate(FRAMES, ord(name)-65)
    gaps = sorted(result.pop('gaps'))
    gpu = result.pop('gpu')
    ms = result.pop('ms')
    ticks = result['last']-result['first']
    assert ms >= 6000 and min(gaps) > 0 and ticks > 0
    return gpu, dict(name=name, trial=number, intervals=len(gaps),
                     seconds=round(ms/1000, 4), fps=round(1000*len(gaps)/ms, 3),
                     p95=round(gaps[ceil(.95*len(gaps))-1], 2),
                     **result, sim=round(ticks/120, 4))


if __name__ == '__main__':
    with chromium() as browser:
        runs = []
        log = dict(sha256=digest(), chromium=browser.version, trials=runs)
        order = 'ABCDEFGH'
        for i in range(3):
            for name in order[3*i:]+order[:3*i]:
                with scene(browser, ord(name)-65) as page:
                    gpu, row = trial(page, name, i+1)
                    assert log.setdefault('gpu', gpu) == gpu
                    runs.append(row)
                    print(row, flush=True)
                    (WORK/'timing.json').write_text(json.dumps(log, indent=2)+'\n')
        assert log['sha256'] == digest()
        for name in order:
            rows = [r for r in runs if r['name']==name]
            print('median', sorted(rows, key=lambda r:r['fps'])[1])

"""Fixed input cost includes WASM, submission and the wait for one output pixel."""
import json
from statistics import median
from math import ceil

from lab import WORK, chromium, digest, scene
from verify import CASES

SYNCHRONOUS = """opt => {
    const {draw,renderer:{gl}} = NagiFX;
    NagiFX.pause(true);
    const pixel = new Uint8Array(4);
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const gpu = gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
    const samples = [];
    for (let i=-5;i<25;++i) {
        const t = performance.now();
        draw(opt.tick,opt);
        gl.readPixels(480,270,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
        if (i>=0) samples.push(performance.now()-t);
    }
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL error');
    return {gpu,samples};
}"""


FRAMES = """async ({method,motion=0,growth=0}) => {
    const fx = NagiFX;
    for (const [key,value] of Object.entries({method,motion,growth}))
        document.getElementById(key).selectedIndex = value;
    fx.pause(false);
    const raf = ()=>new Promise(done=>requestAnimationFrame(done));
    const start = await raf();
    let t = start;
    while (t-start<2000) t = await raf();
    const base = t, tick = fx.ticks(), gaps = [];
    while (t-base<6000) {
        const next = await raf();
        gaps.push(next-t);
        t = next;
        if (!__engineReady || !Number.isFinite(__fps)) throw Error('telemetry');
    }
    const gl = fx.renderer.gl;
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL error');
    return {gaps,ms:t-base,sim:(fx.ticks()-tick)/120};
}"""


def trial(page, name, number):
    r = page.evaluate(FRAMES,CASES[name])
    gaps = r.pop('gaps')
    n = len(gaps)
    assert r['ms']>=6000 and min(gaps)>0 and r['sim']>0
    return dict(name=name,trial=number,intervals=n,seconds=round(r['ms']/1000,4),
                sim=round(r['sim'],4),fps=round(n*1000/r['ms'],3),
                p95=round(sorted(gaps)[ceil(.95*n)-1],2))


if __name__ == '__main__':
    with chromium() as browser:
        log = dict(sha256=digest(),chromium=browser.version,sync={},trials=[])
        with scene(browser) as page:
            for name, opt in CASES.items():
                record = page.evaluate(SYNCHRONOUS, {'seed':72122, **opt})
                log['gpu'] = record['gpu']
                log['sync'][name] = [round(v,2) for v in record['samples']]
                print(name, round(median(record['samples']),2), flush=True)
        # Two test conditions at a time move to the back on each pass.
        order = 'ABCDEFGH'
        for i in range(3):
            for name in order[2*i:]+order[:2*i]:
                with scene(browser) as page:
                    r = trial(page,name,i+1)
                    print(r,flush=True)
                    log['trials'].append(r)
                    (WORK/'timing.json').write_text(json.dumps(log,indent=2)+'\n')
        assert log['sha256'] == digest()
        for name in order:
            rows = [r for r in log['trials'] if r['name']==name]
            print('median',sorted(rows,key=lambda r:r['fps'])[1])

"""Fixed input cost includes WASM, submission and the wait for one output pixel."""
import json
from statistics import median

from lab import WORK, chromium, digest, scene
from verify import CASES

SYNCHRONOUS = """opt => {
    const {frame,renderer:{gl}} = NagiFX;
    const pixel = new Uint8Array(4);
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const gpu = gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
    const samples = [];
    for (let i=-5;i<25;++i) {
        const t = performance.now();
        frame(opt.tick,opt);
        gl.readPixels(480,270,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
        if (i>=0) samples.push(performance.now()-t);
    }
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL error');
    return {gpu,samples};
}"""


if __name__ == '__main__':
    with chromium() as browser:
        log = dict(sha256=digest(),chromium=browser.version,sync={})
        with scene(browser) as page:
            for name, opt in CASES.items():
                record = page.evaluate(SYNCHRONOUS, {'seed':72122, **opt})
                log['gpu'] = record['gpu']
                log['sync'][name] = record['samples']
                print(name, round(median(record['samples']),2), flush=True)
        (WORK / 'timing.json').write_text(json.dumps(log,indent=2)+'\n')

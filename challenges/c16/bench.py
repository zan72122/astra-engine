"""A1 RAF protocol on fresh pages. Keep all intervals in work, publish trial summaries."""
import json
from math import ceil
from statistics import mean

from lab import HERE, chromium, digest, scene

RATES = [0, 1200, 4800, 10000, 16000, 24000]
MEASURE = """async rate => {
    const sel=document.querySelector('#rate');
    sel.value=String(rate);
    if(+sel.value!==rate || !sel.value || document.querySelector('#layers').value!=='64' ||
        !document.querySelector('#bounded').checked) throw Error('wrong setup');
    sel.dispatchEvent(new Event('change',{bubbles:true}));
    const {core,renderer:{gl:g}}=NagiFX;
    const ext=g.getExtension('WEBGL_debug_renderer_info');
    const gpu=ext?g.getParameter(ext.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER);
    const raf=()=>new Promise(ok=>requestAnimationFrame(ok));
    const initial=await raf();
    let now=initial;
    while(now-initial<2000) now=await raf();
    const start=now,ticks=core.ticks(),lost=core.rainRejected(),requested=core.rainRequested();
    const gaps=[],counts=[];
    while(now-start<6000){
        const t=await raf();
        gaps.push(t-now);now=t;
        counts.push(__particleCount);
        if(!__engineReady || !Number.isFinite(__fps) || __particleCount!==core.count() ||
            g.isContextLost()) throw Error('telemetry');
    }
    if(g.getError() || __particleCount>12000 || (rate>0)!==(__particleCount>0))
        throw Error('rain frame');
    return {rate,gpu,gaps,counts,ms:now-start,sim:(core.ticks()-ticks)/120,
        rejected:core.rainRejected()-lost,requested:core.rainRequested()-requested};
}"""


def measure(browser, rate, trial):
    with scene(browser) as page:
        result = page.evaluate(MEASURE, rate)
    gaps = result['gaps']
    n = len(gaps)
    assert result['ms'] >= 6000 and result['sim'] > 0 and min(gaps) > 0
    result.update(trial=trial, intervals=n, fps=n*1000/result['ms'],
                  average=mean(result['counts']), p95=sorted(gaps)[ceil(.95*n)-1])
    return result


def brief(r):
    print(' | '.join([str(r['rate']), str(r['trial']), f"{r['fps']:.2f}",
                      f"{r['p95']:.1f}", str(r['intervals']), f"{r['ms']/1000:.4f}",
                      f"{r['sim']:.4f}", f"{r['average']:.1f}",
                      f"{r['rejected']} / {r['requested']}"]), flush=True)


if __name__ == '__main__':
    with chromium() as browser:
        log = {'sha256': digest(), 'chromium': browser.version, 'trials': []}
        for i in range(3):
            # Rotate to separate rate from start-up and time-of-run effects.
            for rate in RATES[2*i:] + RATES[:2*i]:
                record = measure(browser, rate, i+1)
                if not log['trials']:
                    print(record['gpu'])
                brief(record)
                log['trials'].append(record)
                (HERE / 'work/bench.json').write_text(json.dumps(log, indent=2))
    print('Median FPS trials')
    for rate in RATES:
        rows = [r for r in log['trials'] if r['rate'] == rate]
        brief(sorted(rows, key=lambda r: r['fps'])[1])

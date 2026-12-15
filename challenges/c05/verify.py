"""Measure the fixed-step motion and capture the actual WebGL canvas."""
import json
from lab import HERE, WORK, chromium, digest, scene

CAPTURE = """([model, tick]) => {
    const {fx}=NagiFX, {gl}=fx;
    fx.reset(72122,model);
    fx.advance(tick);
    fx.draw();
    const rgba=new Uint8Array(960*540*4);
    gl.readPixels(0,0,960,540,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL error');
    let white=0, longest=0, run=0;
    for (let i=0;i<rgba.length;i+=4) {
        if (i%(960*4)===0) run=0;
        if (Math.min(rgba[i],rgba[i+1],rgba[i+2])===255) {
            white++;
            longest=Math.max(longest,++run);
        } else run=0;
    }
    return {...fx.stats(),white,longest,image:gl.canvas.toDataURL('image/webp',.96)};
}"""

SYNC = """model => {
    const {fx}=NagiFX, {gl}=fx;
    fx.reset(72122,model);
    fx.advance(360);
    const pixel=new Uint8Array(4), samples=[];
    for (let i=-5;i<25;i++) {
        const start=performance.now();
        fx.draw();
        gl.readPixels(480,270,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
        if (i>=0) samples.push(performance.now()-start);
    }
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL error');
    return samples.sort((a,b)=>a-b).map(x=>+x.toFixed(2));
}"""


def verify(page, models=8):
    measure = (HERE/'measure.js').read_text()
    data = page.evaluate(measure, dict(seed=72122, models=models, middle=True))
    for key, values in data.items():
        print(key, values, flush=True)
    assert data['A']['penetrations'] and not data['B']['penetrations']
    assert data['B']['jumps'] and all(not data[k]['jumps'] for k in list(data)[2:])
    assert data['D']['maxAngle'] < data['C']['maxAngle']
    assert data['E']['reverse'] > data['D']['reverse']
    assert data['A']['worstTick'] == 431
    assert data['E']['maxFall'] < data['F']['maxFall']
    assert data['G']['drift'] > data['F']['drift'] > data['H']['drift']
    for key in ('meanTime', 'last', 'flips', 'maxAngle', 'vy360'):
        assert data['F'][key] == data['G'][key] == data['H'][key]
    return data


def capture(page, name, tick):
    result = page.evaluate(CAPTURE, [ord(name)-65, tick])
    (WORK/f'{name}{tick}.uri').write_text(result.pop('image'))
    assert result['white'] < 5184
    return result


if __name__ == '__main__':
    with chromium(fixed_canvas=True) as browser, scene(browser) as page:
        data = verify(page)
        extra = {}
        for seed in (1, 34705, 73123, 91827, 2147483647):
            rows = page.evaluate((HERE/'measure.js').read_text(),
                                 dict(seed=seed, models=8, middle=False))
            assert all(not rows[k]['jumps'] for k in 'CDEFGH')
            extra[seed] = rows['G']
            print(seed, extra[seed], flush=True)
        frames, sync = {}, {}
        times = dict(A=[431,360], B=[431,359,360], C=[359,360], D=[360],
                     E=[360], F=[360,540], G=[360,540,1200], H=[360,540])
        for name in data:
            for t in times[name]:
                frames[name+str(t)] = capture(page, name, t)
    with chromium() as browser, scene(browser) as page:
        page.evaluate("NagiFX.pause(true)")
        for i, name in enumerate(data):
            sync[name] = page.evaluate(SYNC, i)
            print(name, frames[name+'360'], sync[name][12], 'ms', flush=True)
        log = dict(sha256=digest(), chromium=browser.version, seed=72122,
                   models=data, extra=extra, frames=frames, sync=sync)
        (WORK/'checks.json').write_text(json.dumps(log, indent=2)+'\n')

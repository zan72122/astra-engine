"""Replay identical inputs and read pixels before encoding any comparison image."""
import json
from lab import HERE, WORK, chromium, digest, scene

CAPTURE = """opt=>{
    const {frame,renderer:{gl}} = NagiFX;
    const data = frame(opt.tick,opt);
    const stats = inspect(data);
    const rgba = new Uint8Array(960*540*4);
    gl.readPixels(0,0,960,540,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL readback');
    let white = 0, longest = 0, run = 0;
    for (let i=0;i<rgba.length;i+=4) {
        if (i%(960*4)===0) run = 0;
        if (Math.min(rgba[i],rgba[i+1],rgba[i+2])===255) {
            ++white;
            longest = Math.max(longest,++run);
        } else run = 0;
    }
    return {...stats,white,longest,image:gl.canvas.toDataURL('image/webp',.96)};
}"""

# A single final HTML is used for all comparisons, including earlier controls.
CASES = {
    'A': dict(method=0,tick=360),
    'B': dict(method=1,tick=360),
    'C': dict(method=2,tick=360),
    'D': dict(method=3,tick=360),
}


def check(page):
    result = {}
    for name, options in CASES.items():
        record = page.evaluate(CAPTURE, {'seed': 72122, **options})
        image = record.pop('image')
        (WORK / (name+'.uri')).write_text(image)
        print(name,record)
        assert record['white'] < 5184 and record['branches'] > 0
        result[name] = record
    a,b = result['A'],result['B']
    assert a['gaps'] > 0 and b['worst'] == 0 and a['branches'] == b['branches'] == 10
    assert a['bends'] == b['bends'] > 0
    c,d = result['C'],result['D']
    assert c['branches'] > d['branches'] > b['branches']
    assert c['crowded']/c['branches'] > d['crowded']/d['branches']
    return result


if __name__ == '__main__':
    with chromium() as browser, scene(browser) as page:
        records = check(page)
        stats = page.evaluate((HERE/'checks.js').read_text())
        print(stats)
        log = dict(sha256=digest(), chromium=browser.version, cases=records, **stats)
        (WORK / 'checks.json').write_text(json.dumps(log,indent=2)+'\n')

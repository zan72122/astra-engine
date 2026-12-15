"""Replay identical inputs and read pixels before encoding any comparison image."""
import json
from lab import HERE, WORK, chromium, digest, scene

CAPTURE = """opt=>{
    const {draw,renderer:{gl}} = NagiFX;
    NagiFX.pause(true);
    const data = draw(opt.tick,opt);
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
    const result = {...stats,white,longest};
    if (!opt.statsOnly) result.image = gl.canvas.toDataURL('image/webp',.96);
    return result;
}"""

# A single final HTML is used for all comparisons, including earlier controls.
CASES = {
    'A': dict(method=0,tick=360),
    'B': dict(method=1,tick=360),
    'C': dict(method=2,tick=360),
    'D': dict(method=3,tick=360),
    'E': dict(method=3,tick=24,motion=2,growth=1),
    'F': dict(method=3,tick=24,motion=2,growth=2),
    'G': dict(method=3,tick=35,motion=1,growth=0),
    'H': dict(method=3,tick=35,motion=2,growth=0),
    'I': dict(method=3,tick=360,motion=2,growth=2),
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
    e,f = result['E'],result['F']
    assert e['gaps'] and f['worst']==0 and e['branches'] > f['branches'] > 0
    for name in 'GHI':
        assert result[name]['worst']==0 and result[name]['branches']==d['branches']
    # At a keyframe both update rules must produce the same rendered image.
    next_frames = [page.evaluate(CAPTURE,dict(CASES[key],seed=72122,tick=36)) for key in 'GH']
    assert next_frames[0] == next_frames[1]
    (WORK/'common.uri').write_text(next_frames[0]['image'])
    return result


def cycle(page, growth, reference):
    # Read back every displayed phase of one strike, including the empty start.
    rows = [page.evaluate(CAPTURE,dict(seed=72122,method=3,motion=2,growth=growth,
                                       tick=t,statsOnly=True)) for t in range(144)]
    assert sum(r['branches'] for r in rows) == reference['branches']
    assert sum(r['gaps'] for r in rows) == reference['gaps']
    assert max(r['white'] for r in rows) < 5184
    return dict(growth=growth,white=[r['white'] for r in rows],
                longest=max(r['longest'] for r in rows))


if __name__ == '__main__':
    with chromium() as browser, scene(browser) as page:
        records = check(page)
        stats = page.evaluate((HERE/'checks.js').read_text())
        print(stats)
        cycles = [cycle(page,r['growth'],r) for r in stats['growthRows'] if r['seed']==72122]
        log = dict(sha256=digest(),chromium=browser.version,cases=records,cycles=cycles,**stats)
        (WORK / 'checks.json').write_text(json.dumps(log,indent=2)+'\n')

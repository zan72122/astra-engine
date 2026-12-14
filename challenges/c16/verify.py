"""Read actual WebGL pixels before compression. --compare saves a portable HTML."""
import argparse
import json
from math import ceil
from statistics import mean

from lab import HERE, chromium, digest, scene
from bench import RATES


def reflections(page):
    samples = page.evaluate((HERE / 'reflection.js').read_text('utf8'))
    (HERE / 'work/spots.json').write_text(json.dumps(samples, indent=2))
    for wave in [0, 1]:
        for mat in ['film', 'pool']:
            for aligned in [False, True]:
                row = [s for s in samples if (s['wave'], s['material'], s['aligned']) == (wave, mat, aligned)]
                assert {s['foot'] for s in row} == {362, 374, 390, 406}
                errors = sorted(s['error'] for s in row if s['error'] is not None)
                print(mat, 'wave', wave, 'aligned', aligned, 'n', len(row),
                      'lost', len(row)-len(errors), '>2', sum(e > 2 for e in errors),
                      'mean/p95/max', *(round(x, 4) for x in
                      [mean(errors), errors[ceil(.95*len(errors))-1], max(errors)]), flush=True)
                if aligned and not wave:
                    assert len(errors) == len(row) and max(errors) < 2


CAPTURE = """opt => {
    NagiFX.frame(360,opt);
    const {core,renderer:{gl:g}}=NagiFX, b=new Uint8Array(960*540*4);
    g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,b);
    if(g.getError() || core.ticks()!==360 || !__engineReady) throw Error('bad frame');
    let run=0,max=0,clip=0;
    for(let i=0;i<b.length;i+=4){
        if(i%3840===0) run=0;
        if(Math.min(b[i],b[i+1],b[i+2])===255){clip++;max=Math.max(max,++run);}
        else run=0;
    }
    return {clip,max,active:core.count(),requested:core.rainRequested(),lost:core.rainRejected(),
            src:g.canvas.toDataURL('image/webp',.94)};
}"""

PAIRS = [
    ('接地位置と反射', '中央の接地行のみ', '各物体の接地行', dict(layers=1, bounded=False),
     'aligned', False, True,
     '全景を y=390 で折り返すと手前の像は床に埋もれ、奥は離れる。物体別に鏡像を作り、右下の黄黒の柵と床の境目、左の小さな灯の下を見る。'),
    ('奥のクレーンと手前の塔', '霧 1 層', '霧 64 層', dict(bounded=False),
     'layers', 1, 64,
     '一様な霧では全景が白む。各物体までの層の透過率を累積し、奥から合成した。左の 16 の輪郭、メカの胸の暗部、右奥のクレーンの順にコントラストを比べる。'),
    ('雨筋の重なりと白飛び', '加算', 'α 合成', dict(rate=24000, layers=64),
     'bounded', False, True,
     '雨量を標準の 5 倍に上げた負荷試験。加算で明るい空と照明に雨筋が重なると色が飽和する。雨だけを α 合成に替えた。右奥の投光器と足元の波紋に注目。発生棄却は残る。'),
]


def rain(page):
    for rate in RATES:
        a, b = [page.evaluate(CAPTURE, dict(rate=rate, bounded=v)) for v in (False, True)]
        for key in ['active', 'requested', 'lost']:
            assert a[key] == b[key]
        assert a['active'] <= 12000 and abs(a['requested'] - rate * 3) <= 1
        assert (a["lost"] > 0) == (rate > 10000)
        assert b['clip'] < 5184
        if rate:
            assert a['clip'] > b['clip'] and a['src'] != b['src']
        else:
            assert a == b
        print('rain', rate, *(a[k] for k in ['active', 'requested', 'lost']),
              a['clip'], b['clip'], a['max'], b['max'], flush=True)


def fog(page):
    data = page.evaluate((HERE / 'fog.js').read_text('utf8'))
    for row in data['results']:
        print('fog', row, flush=True)
        assert row['inversions'] == 0
        if row['n'] == 64:
            assert row['distinct'] == 64 and row['bad'] == row['scene']['bad'] == 0
        if row['n'] == 1:
            assert row['scene']['bad'] > 0
    for sample in data['occlusion']:
        print('occlusion', sample)
        assert sample['hidden']['max'] <= 1 and sample['open']['bad'] == 96000


def compare(page, save):
    header = (HERE / 'comparison.html').read_text('utf8')
    out = [header.replace('BUILD', digest()).replace('BROWSER', page.context.browser.version)]
    for i, (title, before, after, common, key, a, b, detail) in enumerate(PAIRS, 1):
        out.append(f'<section id="p{i}"><h2>0{i}　{title}</h2><p>{detail}</p>'
                   f'<small>雨量 {common.get("rate",4800):,} 粒/秒</small>　'
                   '<button aria-pressed="false">拡大</button><div>')
        images = []
        for label, value in [('Before　'+before, a), ('After　'+after, b)]:
            opt = {**common, key: value}
            sample = page.evaluate(CAPTURE, opt)
            images.append(sample.pop('src'))
            print(i, opt, sample, flush=True)
            out.append(f'<figure><img alt="{title}　{label}" src="{images[-1]}">'
                       f'<figcaption>{label}<br><small>全色飽和 {sample["clip"]:,} 画素　'
                       f'最長 {sample["max"]} px　生存 {sample["active"]:,} 粒</small></figcaption></figure>')
        assert images[0] != images[1]
        out.append('</div></section>')
    if save:
        (HERE / 'COMPARE.html').write_text('\n'.join(out + ['</html>', '']), 'utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare', action='store_true')
    args = parser.parse_args()
    with chromium() as browser, scene(browser) as page:
        reflections(page)
        fog(page)
        rain(page)
        compare(page, args.compare)

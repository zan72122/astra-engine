"""Fixed-input C2 replays. Read C2's presets, frame probe and browser configuration."""
import json
import os
import re
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
C2 = HERE.parent / 'c2'
WORK = HERE / 'work'
APP = WORK / 'C03.html'
V = runpy.run_path(str(C2 / 'verify.py'))


def launch(p):
    sdk = Path('/workspace/.nagifx-sdk/qa/bin/chromium')
    executable = os.getenv('CHROMIUM') or (str(sdk) if sdk.is_file() else V['BROWSER'])
    return p.chromium.launch(executable_path=executable, args=V['FLAGS'])


def profile(bits, reference):
    """Retain both moving and fixed endpoints to expose a disappearing tail."""
    end = bits.rfind('1')+1
    assert bits[0] == '1' and end > 80
    gaps = [(m.start()+81, len(m.group())) for m in re.finditer('0+', bits[80:end])]
    return dict(reach=len(bits)-len(bits.lstrip('1')), holes=bits[:80].count('0'),
                end=end, lit=bits[80:].count('1'), runs=len(gaps),
                dark=sum(n for _, n in gaps), longest=max((n for _, n in gaps), default=0),
                fixedDark=bits[80:reference.rfind('1')+1].count('0'),
                lost=sum(a=='1' and b=='0' for a, b in zip(reference[80:], bits[80:])),
                gaps=gaps)


def check(page, key, hold, off=False, seed=None):
    config = V['preset'](key)
    if seed is not None:
        config['seed'] = seed
    if off:
        config['rateOverTime'] = 0
    capture = seed is None and not off and ((key=='strong' and hold in (36,120)) or (key=='D2' and hold==0))
    data = page.evaluate((HERE / 'measure.js').read_text(), dict(
        slot=V['SLOTS'][key], p=config, hold=hold, capture=capture))
    assert page.evaluate('NagiFX.preset') == config
    assert data['ticks']==360+hold and (data['count']==0)==off
    if off:
        assert data['sprites']==420
    modes = data['modes']
    base = modes['add']
    bits = base.get('bits')
    for name, row in modes.items():
        if capture:
            (WORK / f'{name}-{hold}.url').write_text(row.pop('image'))
        if bits:
            row.update(profile(row.pop('bits'), bits))
            assert not row['holes']
            if name!='add':
                assert row['clip'] < base['clip'] and row['near'] < base['near']
    if seed is not None:
        return data  # Additional seeds are reported independently of the C2 regression.
    if bits:
        assert data['skyHits']==0
        final = modes['local']
        assert final['lost']==0 and final['fixedDark']<=base['dark']
        if key=='strong':
            assert final['dark'] < base['dark']
            if hold:
                assert final['runs'] < base['runs']
    if hold<=120:
        ref = ('off-' if off else f'hold{hold}-' if hold else '')+'new-'+key
        expected = json.loads((C2 / 'results/checks.json').read_text())['frames'][ref]
        actual = {**base, **data}
        for field in ('seed','ticks','count','sprites','clip','maxRun','bright','reach','holes'):
            if field in expected:
                assert actual[field]==expected[field], (ref, field, actual[field], expected[field])
    return data


def verify():
    assert profile('1'*80+'0010010'+'0'*553, '1'*640)['gaps']==[(81,2),(84,2)]
    errors = []
    frames = {}
    with V['sync_playwright']() as p:
        browser = launch(p)
        page = V['open_page'](browser, APP, errors)
        result = dict(chromium=browser.version, sha256=V['digest'](APP),
                      c2SHA256=V['digest'](WORK/'C2.html'), frames=frames)
        for key in ('strong','weak','D2','D1','D3'):
            for hold in (0,12,36,120,360,600):
                data = check(page, key, hold)
                frames[f'{key}-{hold}'] = data
                print(key, hold, data['skyHits'],
                      [[r.get(k) for k in ('clip','reach','runs','dark','fixedDark','lost')]
                       for r in data['modes'].values()], flush=True)
            if V['SLOTS'][key]==1:
                frames[key+'-off'] = check(page,key,0,True)
        result['extra'] = {f'{seed}-{hold}': check(page,'strong',hold,seed=seed)
                           for seed in (72122,91827) for hold in (24,60,90,180,240,480)}
        page.close()
        browser.close()
    assert not errors, errors
    (WORK / 'checks.json').write_text(json.dumps(result, indent=2)+'\n')
    print('PASS')


if __name__ == '__main__':
    verify()

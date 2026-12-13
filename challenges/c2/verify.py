"""Repeatable C2 checks. Run from any directory with Python Playwright and Chromium."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = HERE / 'work'
C2 = WORK / 'C2.html'
STUDIO = ROOT / 'studio.html'
MODES = ('weak', 'strong')
SLOTS = {'D1': 0, 'D2': 1, 'D3': 2, 'weak': 1, 'strong': 1}
SIZE = dict(width=960, height=540)
BROWSER = os.getenv('CHROMIUM') or shutil.which('chromium')
FLAGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
         '--ignore-gpu-blocklist', '--disable-dev-shm-usage']


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def preset(key):
    if key in MODES:
        return json.loads((HERE / 'presets' / (key + '.json')).read_text())
    return json.loads((ROOT / 'presets' / (('water', 'boost', 'stars')[SLOTS[key]] + '.json')).read_text())


def open_page(browser, path, errors):
    page = browser.new_page(viewport=SIZE, device_scale_factor=1, has_touch=True)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    page.goto(path.as_uri())
    page.wait_for_function('window.__engineReady')
    return page


CAPTURE = (HERE / 'metrics.js').read_text()


def frame(page, key, legacy=False, hold=0, off=False, raw=False):
    config = preset(key)
    if off:
        config['rateOverTime'] = 0
    data = page.evaluate(CAPTURE, dict(slot=SLOTS[key], p=config, legacy=legacy, hold=hold, off=off, raw=raw))
    assert data['ticks'] == 360+hold and data['pixels'] == 960*540
    assert (data['count'] == 0) == off
    assert page.evaluate('NagiFX.preset') == config
    return data


def record(results, key, data):
    (WORK / (key+'.url')).write_text(data.pop('image'))
    results['frames'][key] = data
    print(key, data, flush=True)


def round_trip(page, key):
    """Exercise the built-in file controls, including reload of the saved HTML."""
    page.set_viewport_size(dict(width=1120, height=720))
    page.evaluate('p=>{NagiFX.select(1,false); NagiFX.apply(p)}', preset('D2'))
    page.locator('#file').set_input_files(HERE / 'presets' / (key + '.json'))
    page.wait_for_function('name=>NagiFX.preset.name===name', arg=preset(key)['name'])
    assert page.evaluate('NagiFX.preset') == preset(key)
    for button, ext in [('export', 'json'), ('save', 'html')]:
        with page.expect_download() as dl:
            page.locator('#'+button).click()
        dl.value.save_as(WORK / ('saved.'+ext))
    assert json.loads((WORK / 'saved.json').read_text()) == preset(key)
    page.goto((WORK / 'saved.html').as_uri())
    page.wait_for_function('window.__engineReady')
    assert page.evaluate('NagiFX.solo && NagiFX.preset') == preset(key)
    page.set_viewport_size(SIZE)


def check(browser, errors):
    results = {'chromium': browser.version, 'studioSHA256': digest(STUDIO), 'frames': {}}
    page = open_page(browser, STUDIO, errors)
    for key in SLOTS:
        record(results, key, frame(page, key))
    base, low, high = (results['frames'][k] for k in ('D2', *MODES))
    assert low['count'] < high['count'] and low['bright'] < high['bright']
    assert max(low['clip'], high['clip']) < base['clip']
    for key in MODES:
        page.goto(STUDIO.as_uri())
        page.wait_for_function('window.__engineReady')
        round_trip(page, key)
        assert frame(page, key)['image'] == (WORK / (key+'.url')).read_text()
    page.close()
    check_c2(browser, errors, results)
    check_controls(browser, errors, results)
    return results


def check_c2(browser, errors, results):
    results['c2SHA256'] = digest(C2)
    page = open_page(browser, C2, errors)
    for key in SLOTS:
        for off in (False, True):
            before = frame(page, key, legacy=True, off=off)
            after = frame(page, key, off=off)
            if key in ('D1', 'D3'):
                assert before == after
            elif off:
                assert after['residual'] == 0 < before['residual']
            else:
                assert after['holes'] == 0 and after['clip'] < before['clip']
            assert before['count'] == after['count']
            prefix = 'off-' if off else ''
            record(results, prefix+'old-'+key, before)
            record(results, prefix+'new-'+key, after)
        for hold in (12, 36, 120):
            before = frame(page, key, hold=hold, raw=True)
            after = frame(page, key, hold=hold)
            prefix = f'hold{hold}-'
            record(results, prefix+'old-'+key, before)
            record(results, prefix+'new-'+key, after)
            assert before['count'] == after['count']
            if key in ('D1', 'D3'):
                assert before == after
            else:
                assert after['clip'] < before['clip'] and after['holes'] == 0
    frames = results['frames']
    assert frames['new-weak']['reach'] < frames['new-strong']['reach']
    page.close()


def screenshot(page, name):
    jpeg = page.screenshot(type='jpeg', quality=94, animations='disabled')
    (WORK / (name+'.url')).write_text('data:image/jpeg;base64,' + b64encode(jpeg).decode())


def check_controls(browser, errors, results):
    page = open_page(browser, C2, errors)
    assert page.evaluate('NagiFX.solo && NagiFX.preset') == preset('strong')
    page.evaluate('NagiFX.pause(true)')
    # Hide only the variable FPS counter and transient notification in UI captures.
    page.add_style_tag(content='.stats, #msg { visibility:hidden!important }')
    for i, key in enumerate(MODES):
        button = page.locator('#throttle button').nth(i)
        button.click()
        page.wait_for_function("i=>document.querySelectorAll('#throttle button')[i].ariaPressed==='true'", arg=i)
        assert page.evaluate('NagiFX.preset') == preset(key)
        actual = page.evaluate("()=>{draw(1);return $('gpu').toDataURL('image/webp',.94)}")
        assert actual == (WORK / ('new-'+key+'.url')).read_text()
        screenshot(page, 'scene-'+key)

    # Exercise the height:auto failure inherited from the narrow A1 editor.
    sizes = {}
    for width, height in [(320, 640), (390, 844)]:
        page.set_viewport_size(dict(width=width, height=height))
        for key in ('D1', 'D2', 'D3'):
            pair = []
            for before in (True, False):
                rect = page.evaluate("""([slot,before])=>{
                  NagiFX.select(slot,true);
                  $('app').style.height=before?'auto':'';
                  draw(1);
                  const r=$('stage').getBoundingClientRect();
                  return [r.width,r.height,document.documentElement.scrollWidth];
                }""", [SLOTS[key], before])
                pair.append(rect)
                if width==390 and key=='D2':
                    screenshot(page, 'narrow-'+('old' if before else 'new'))
            sizes[f'{width}-{key}'] = pair
            assert pair[1] == [width, height, width], pair
    results['mobile'] = sizes
    page.locator('#throttle button').first.tap()
    assert page.evaluate('NagiFX.preset') == preset('weak')
    page.touchscreen.tap(180, 385)
    assert page.evaluate('held===null')
    page.set_viewport_size(dict(width=1120, height=720))
    page.locator('#open').click()
    assert page.locator('.tile').count() == 3
    for i in range(3):
        page.locator('.tile').nth(i).click()
        assert page.evaluate('!NagiFX.solo && NagiFX.slot===%d' % i)
        before = page.evaluate('worlds.map(w=>w.core.ticks())')
        page.locator('#step').click()
        assert page.evaluate('worlds.map(w=>w.core.ticks())') == [n+1 for n in before]
        page.locator('#restart').click()
        page.locator('#ranges input').first.fill('1.3')
        assert page.evaluate('NagiFX.preset.controls[0]') == 1.3
        page.locator('#reset').click()
        page.evaluate('NagiFX.pause(true)')
    page.locator('#throttle button').last.click()
    page.locator('#json').click()
    page.locator('#source').fill('{"style":"boost","startSpeed":[3,1]}')
    page.locator('#apply').click()
    assert page.evaluate('NagiFX.preset') == preset('strong')
    page.locator('#source').fill(json.dumps(preset('weak')))
    page.locator('#source').press('Control+Enter')
    assert page.evaluate('NagiFX.preset') == preset('weak')
    page.locator('#solo').click()
    page.mouse.move(630,300)
    page.mouse.down()
    page.mouse.move(550,360,steps=3)
    assert page.evaluate('held!==null')
    page.mouse.up()
    assert page.evaluate('held===null')
    page.locator('#play').click()
    page.wait_for_function('!NagiFX.paused && NagiFX.core.ticks()>360 && __fps>0')
    for key in MODES:
        round_trip(page, key)
        assert frame(page, key)['image'] == (WORK / ('new-'+key+'.url')).read_text()
    page.close()
    print('PASS: buttons, solo, Studio, touch, JSON, HTML reload', flush=True)


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=BROWSER, args=FLAGS)
        results = check(browser, errors)
        browser.close()
    assert not errors, errors
    (WORK / 'checks.json').write_text(json.dumps(results, indent=2)+'\n')
    print('PASS')

"""Repeatable C2 checks. Run from any directory with Python Playwright and Chromium."""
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
    page.evaluate('NagiFX.select(1, false)')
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

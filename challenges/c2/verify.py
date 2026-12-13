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


# Read back WebGL before the compositor clears it. Encode only after counting pixels.
CAPTURE = """({slot, p}) => {
  NagiFX.pause(true);
  NagiFX.select(slot, true);
  NagiFX.apply(p);
  const core = NagiFX.core;
  draw(1);
  const g = $('gpu').getContext('webgl2');
  const {width, height} = g.canvas;
  const b = new Uint8Array(width*height*4);
  g.readPixels(0,0,width,height,g.RGBA,g.UNSIGNED_BYTE,b);
  if (g.getError() !== g.NO_ERROR) throw Error('WebGL readback');
  let clip=0, maxRun=0, bright=0;
  for (let y=0; y<height; ++y) {
    let run=0;
    for (let x=0; x<width; ++x) {
      const i=(y*width+x)*4;
      if (Math.min(b[i],b[i+1],b[i+2])===255) {
        ++clip;
        maxRun=Math.max(maxRun,++run);
      } else run=0;
      if (Math.max(b[i],b[i+1],b[i+2])>=224) ++bright;
    }
  }
  return {ticks:core.ticks(), count:__particleCount, seed:p.seed,
          pixels:width*height, clip, maxRun, bright, image:g.canvas.toDataURL('image/webp',.94)};
}"""


def frame(page, key):
    data = page.evaluate(CAPTURE, dict(slot=SLOTS[key], p=preset(key)))
    assert data['ticks'] == 360 and data['pixels'] == 960*540
    assert data['count'] > 0 and data['clip'] < data['pixels']*.01
    assert page.evaluate('NagiFX.preset') == preset(key)
    return data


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
        data = frame(page, key)
        image = data.pop('image')
        (WORK / (key+'.url')).write_text(image)
        results['frames'][key] = data
        print(key, data, flush=True)
    base, low, high = (results['frames'][k] for k in ('D2', *MODES))
    assert low['count'] < high['count'] and low['bright'] < high['bright']
    assert max(low['clip'], high['clip']) < base['clip']
    for key in MODES:
        page.goto(STUDIO.as_uri())
        page.wait_for_function('window.__engineReady')
        round_trip(page, key)
        assert frame(page, key)['image'] == (WORK / (key+'.url')).read_text()
    page.close()
    return results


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

"""Replay the A1 RAF measurement on a fresh C3 page three times."""
import ast
import hashlib
import json
import os
from statistics import median

from playwright.sync_api import sync_playwright

from verify import HERE, WORK, HTML, SDK_BROWSER, LAUNCH, new_page


def run():
    # tests/browser.py runs the whole studio suite at import time. Only take
    # the literal RAF sampler so that the timing and p95 definitions stay equal.
    source = (HERE.parents[1] / 'tests/browser.py').read_text(encoding='utf-8')
    sampler = next(ast.literal_eval(node.value) for node in ast.parse(source).body
                   if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == 'frames')
    errors, trials = [], []
    os.environ['TMPDIR'] = str(WORK)
    browser_path = os.getenv('CHROMIUM', str(SDK_BROWSER) if SDK_BROWSER.is_file() else None)
    digest = hashlib.sha256(HTML.read_bytes()).hexdigest()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_path, args=LAUNCH)
        for trial in range(3):
            page = new_page(browser, errors)
            if not trial:
                renderer = page.evaluate("""() => {
                  const g=document.getElementById('gpu').getContext('webgl2');
                  const ext=g.getExtension('WEBGL_debug_renderer_info');
                  return ext ? g.getParameter(ext.UNMASKED_RENDERER_WEBGL) : null;
                }""")
                print(digest, browser.version, renderer, flush=True)
            result = page.evaluate(sampler)
            assert result['ms'] >= 6000 and result['intervals'] > 0 and result['simSeconds'] > 0
            assert page.evaluate('NagiFX.core.dropped() === 0 && devicePixelRatio === 1')
            trials.append(result)
            print(json.dumps(result), flush=True)
            page.close()
        browser.close()
    assert not errors, errors
    print('Median FPS', median(r['fps'] for r in trials))


if __name__ == '__main__':
    run()

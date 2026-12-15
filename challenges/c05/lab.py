"""Common local browser and fixed 960 x 540 drawing buffer."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
WORK = HERE / 'work'
PAGE = WORK / 'index.html'


def digest():
    return sha256(PAGE.read_bytes()).hexdigest()


@contextmanager
def chromium(*, fixed_canvas=False):
    sdk = '/workspace/.nagifx-sdk/qa/bin/chromium'
    executable = os.getenv('CHROMIUM') or (sdk if Path(sdk).is_file() else shutil.which('chromium'))
    with sync_playwright() as p:
        args = [
            '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
            '--ignore-gpu-blocklist', '--disable-dev-shm-usage']
        # Keep Chromium's 2D raster path stable for reference images only.
        if fixed_canvas:
            args.append('--disable-accelerated-2d-canvas')
        browser = p.chromium.launch(executable_path=executable, args=args)
        try:
            yield browser
        finally:
            browser.close()


@contextmanager
def scene(browser, model=6):
    page = browser.new_page(viewport={'width':960,'height':540}, device_scale_factor=1)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    try:
        page.goto(PAGE.as_uri()+f"?model={model}")
        assert not errors, errors
        page.wait_for_function('window.__engineReady')
        yield page
        assert not errors, errors
    finally:
        page.close()

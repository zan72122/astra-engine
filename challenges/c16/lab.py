"""Common browser and fixed input for C16 measurements."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DEMO = HERE / 'work/index.html'
SDK = Path('/workspace/.nagifx-sdk/qa/bin/chromium')
FLAGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
         '--ignore-gpu-blocklist', '--disable-dev-shm-usage']


def digest():
    return sha256(DEMO.read_bytes()).hexdigest()


@contextmanager
def chromium():
    path = os.getenv('CHROMIUM') or (str(SDK) if SDK.exists() else shutil.which('chromium'))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=path, args=FLAGS)
        print('Chromium', browser.version, 'SHA-256', digest(), flush=True)
        yield browser
        browser.close()


@contextmanager
def scene(browser):
    page = browser.new_page(viewport={'width': 960, 'height': 540}, device_scale_factor=1)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(DEMO.as_uri())
    if errors:
        raise RuntimeError(errors)
    page.wait_for_function('window.__engineReady')
    yield page
    page.close()
    if errors:
        raise RuntimeError(errors)

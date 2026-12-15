"""Run the C03 regression suite and add its own local-integration presets."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
WORK = HERE / "work/cross"
BASE = "7e836b06d00d25f7163c5104a2060bc7135352fb"

# Adapt only the isolated copy of the suite. Keep both scratch trees under C04.
suite = runpy.run_path(str(HERE.parent / "c03/crosscheck.py"))
measure = suite["measure"]
measure.__globals__["WORK"] = WORK
suite["C16"]["C02"]["INPUTS"].append("challenges/c03")
probes = suite["C16"]["C01"]
inspect_previous = probes["inspect"]


def inspect(browser, path):
    rows = inspect_previous(browser, path)
    subprocess.run([sys.executable, "challenges/c03/build.py"], cwd=path, check=True)
    page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
    page.goto((path / "challenges/c03/work/C03.html").as_uri())
    page.wait_for_function("window.__engineReady")
    # C03 defaults to method D and uses the C2 presets and rendering ABI.
    assert page.evaluate("!selector.disabled && method === 'local'"), "C03 D unavailable"
    for slot in range(2):
        row = page.evaluate(probes["FRAME"], ["C2", slot])
        assert row["pixels"] == 960 * 540 and row["clip"] < 5184
        rows["C03", slot] = row
    page.close()
    return rows


if __name__ == "__main__":
    probes["inspect"] = inspect
    WORK.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(WORK)
    sdk = probes["SDK"]
    chrome = os.getenv("CHROMIUM") or (str(sdk) if sdk.is_file() else shutil.which("chromium"))
    if not chrome:
        raise SystemExit("Set CHROMIUM to your Chromium executable.")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chrome, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--disable-dev-shm-usage"])
        print("Chromium", browser.version, flush=True)
        before = measure(browser, BASE, chrome)
        after = measure(browser, None, chrome)
        browser.close()
    for key, sample in before.items():
        print(*key, sample, "→", after[key])
    assert len(before) == 19 and before == after
    print("PASS")

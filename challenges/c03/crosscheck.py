"""Rebuild A1 through C16 twice in C03 scratch space and compare fixed frames."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
WORK = HERE / "work/cross"
BASE = "2ae2336f543d729fd58cc65d19ad38978bbaae0d"

# Extend the shared archive list in memory. Never build inside another challenge.
C16 = runpy.run_path(str(HERE.parent / "c16/crosscheck.py"))
C16["C02"]["INPUTS"].append("challenges/c16")
DOCK = """() => {
    NagiFX.frame(360, {rate:4800, layers:64, aligned:true, wave:1, bounded:true});
    const {core, renderer:{gl:g}} = NagiFX;
    if (core.ticks() !== 360 || !core.count() || core.rainRejected() ||
        g.canvas.width !== 960 || g.canvas.height !== 540) throw Error('unexpected C16 frame');
    const rgba = new Uint8Array(960*540*4);
    g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,rgba);
    if (g.getError()) throw Error('WebGL readback');
    return [(""" + C16["C01"]["SATURATION"] + """)(rgba, 960)];
}"""


def measure(browser, revision, chrome):
    with TemporaryDirectory(dir=WORK) as folder:
        path = Path(folder)
        print(revision or "working tree", flush=True)
        C16["C02"]["build"](path, revision)
        env = {**os.environ, "TMPDIR": folder, "CHROMIUM": chrome}
        for name in ("c02", "c16"):
            subprocess.run(["bash", f"challenges/{name}/build.sh"], cwd=path, env=env, check=True)
        subprocess.run([sys.executable, "tests/browser.py"], cwd=path, env=env, check=True)
        rows = C16["C01"]["inspect"](browser, path)
        for name in ("C01", "C02", "C16", "Parallel"):
            file = "studio.html" if name == "Parallel" else f"challenges/{name.lower()}/work/index.html"
            page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
            page.goto((path / file).as_uri())
            page.wait_for_function("window.__engineReady")
            samples = page.evaluate(DOCK) if name == "C16" else page.evaluate(C16["PROBE"], name)
            for slot, sample in enumerate(samples):
                assert sample["pixels"] == 960*540 and sample["clip"] < 5184
                rows[name, slot] = sample
            page.close()
        return rows


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(WORK)
    sdk = C16["C01"]["SDK"]
    chrome = os.getenv("CHROMIUM") or (str(sdk) if sdk.is_file() else shutil.which("chromium"))
    if not chrome:
        raise SystemExit("Set CHROMIUM to your Chromium executable.")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--disable-dev-shm-usage"])
        print("Chromium", browser.version, flush=True)
        before = measure(browser, BASE, chrome)
        after = measure(browser, None, chrome)
        browser.close()
    for key, sample in before.items():
        print(*key, sample, "→", after[key])
    assert len(before) == 17 and before == after
    print("PASS")

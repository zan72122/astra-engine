"""Rebuild pre-C02 demos in isolation and re-run C01's saturation test, including C01."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = HERE / "work" / "cross"
BASE = "ed72aeaa228887997c69b19efa0d660d86af3458"
# Read the same test code for both revisions, without importing local bytecode.
C01 = runpy.run_path(str(HERE.parent / "c01/crosscheck.py"))
INPUTS = [*C01["INPUTS"], "challenges/c01"]


def build(path, revision):
    if revision:
        data = subprocess.check_output(["git", "archive", revision, *INPUTS], cwd=ROOT)
        subprocess.run(["tar", "-x"], input=data, cwd=path, check=True)
    else:
        files = subprocess.check_output(["git", "ls-files", *INPUTS], cwd=ROOT, text=True)
        for name in files.splitlines():
            (path / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path / name)
    compiler = os.getenv("EMXX") or shutil.which("em++") or "/workspace/.nagifx-sdk/em++"
    for cmd in (["bash", "build.sh"], ["bash", "challenges/c1/build.sh"],
                [sys.executable, "challenges/c2/build.py"], [sys.executable, "challenges/c3/build.py"],
                ["bash", "challenges/c01/build.sh"]):
        subprocess.run(cmd, cwd=path, check=True, env={**os.environ, "EMXX": compiler, "TMPDIR": str(path)})


def measure(browser, revision):
    with TemporaryDirectory(dir=WORK) as folder:
        path = Path(folder)
        build(path, revision)
        results = C01["inspect"](browser, path)
        page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
        page.goto((path / "challenges/c01/work/index.html").as_uri())
        page.wait_for_function("window.__engineReady")
        # C01 has its own seek API. Draw and read on the same call stack.
        sample = page.evaluate("""() => {
            NagiFX.frame(360);
            const g = document.querySelector("#scene").getContext("webgl2");
            if (g.canvas.width !== 960 || g.canvas.height !== 540 ||
                NagiFX.core.ticks() !== 360 || NagiFX.core.joined() !== 207)
                throw Error("unexpected C01 frame");
            const rgba = new Uint8Array(960 * 540 * 4);
            g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,rgba);
            if (g.getError()) throw Error("WebGL readback");
            return (""" + C01["SATURATION"] + """)(rgba, 960);
        }""")
        page.close()
        assert sample["pixels"] == 960 * 540 and sample["clip"] < sample["pixels"] * .01
        results["C01", 0] = sample
        return results


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    sdk = C01["SDK"]
    chrome = os.getenv("CHROMIUM") or (str(sdk) if sdk.is_file() else shutil.which("chromium"))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--disable-dev-shm-usage"])
        print("Chromium", browser.version, flush=True)
        before = measure(browser, BASE)
        after = measure(browser, None)
        browser.close()
    for key, sample in before.items():
        print(*key, sample, "→", after[key])
    assert len(before) == 11 and before == after

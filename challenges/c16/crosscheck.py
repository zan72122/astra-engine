"""Compare pre-C16 scenes in disposable checkouts using the shared clipping probe."""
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
BASE = "0c56fc476eb26fdc5a6381069ccc9ab18992980e"

# Reuse the C02 scratch builder and C01 probes. Extend only the in-memory
# archive list, keeping both revisions' HTML, WASM and test output under WORK.
C02 = runpy.run_path(str(HERE.parent / "c02/crosscheck.py"))
C02["INPUTS"].extend(["challenges/c02", "tests/browser.py"])
C01 = C02["C01"]

# Use the full drawing buffer before the browser can discard its contents.
PROBE = """scene => {
    const read = canvas => {
        const g = canvas.getContext('webgl2');
        if (canvas.width !== 960 || canvas.height !== 540) throw Error('frame size');
        const rgba = new Uint8Array(960*540*4);
        g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,rgba);
        if (g.getError()) throw Error('WebGL readback');
        return (""" + C01["SATURATION"] + """)(rgba, 960);
    };
    if (scene === 'C01') {
        NagiFX.frame(360);
        if (NagiFX.core.ticks() !== 360 || NagiFX.core.joined() !== 207)
            throw Error('unexpected C01 frame');
        return [read(document.querySelector('#scene'))];
    }
    if (scene === 'C02') {
        NagiFX.frame(180,'J8','S4v1.5','water',0);
        return NagiFX.slots.map(({core,canvas}) => {
            if (core.ticks() !== 360 || !core.count()) throw Error('unexpected C02 frame');
            return read(canvas);
        });
    }
    NagiFX.pause(true);
    worlds.forEach((w,i) => applyPreset(w, defaults[i]));
    return worlds.map((w,i) => {
        NagiFX.select(i,false);
        draw(1);
        if (w.core.ticks() !== 360 || __particleCount !== w.core.count() ||
            !__particleCount || !Number.isFinite(__fps)) throw Error('studio frame');
        return read(document.querySelector('#gpu'));
    });
}"""


def measure(browser, revision, chrome):
    with TemporaryDirectory(dir=WORK) as folder:
        path = Path(folder)
        print(revision or "working tree", flush=True)
        C02["build"](path, revision)
        env = {**os.environ, "TMPDIR": folder, "CHROMIUM": chrome}
        subprocess.run(["bash", "challenges/c02/build.sh"], cwd=path, env=env, check=True)
        subprocess.run([sys.executable, "tests/browser.py"], cwd=path, env=env, check=True)
        results = C01["inspect"](browser, path)
        for name, file in [("C01", "challenges/c01/work/index.html"),
                           ("C02", "challenges/c02/work/index.html"),
                           ("Parallel", "studio.html")]:
            page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
            page.goto((path / file).as_uri())
            page.wait_for_function("window.__engineReady")
            for slot, sample in enumerate(page.evaluate(PROBE, name)):
                assert sample["pixels"] == 960*540 and sample["clip"] < 5184
                results[name, slot] = sample
            page.close()
        return results


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    sdk = C01["SDK"]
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
    assert len(before) == 16 and before == after
    print("PASS")

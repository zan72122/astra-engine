"""Rebuild the existing scenes in scratch copies and compare the same rendered frame."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SDK = Path("/workspace/.nagifx-sdk/qa/bin/chromium")
BASE = "518e9593b8726d537b62116c936c54ceadfb0f33"
INPUTS = ["src", "presets", "build.sh", "challenges/c1", "challenges/c2", "challenges/c3"]
SATURATION = """(rgba, width) => {
    let clip = 0, maxRun = 0, run = 0;
    for (let i = 0; i < rgba.length; i += 4) {
        if (i % (width * 4) === 0) run = 0;
        if (Math.min(rgba[i], rgba[i+1], rgba[i+2]) === 255) {
            ++clip;
            maxRun = Math.max(maxRun, ++run);
        } else run = 0;
    }
    return {clip, pixels:rgba.length / 4, maxRun};
}"""

# Sample before returning to requestAnimationFrame. WebGL buffers are not preserved.
FRAME = """([scene, slot]) => {
    const fx = window.NagiFX;
    fx.pause(true);
    const checkSize = c => {
        if (c.width !== 960 || c.height !== 540) throw Error('frame size');
    };
    let rgba;
    if (scene === 'C1') {
        fx.frame(360);
        const c = document.createElement('canvas');
        c.width = 960; c.height = 540;
        const ctx = c.getContext('2d');
        for (const layer of document.querySelectorAll('main canvas')) {
            checkSize(layer);
            ctx.drawImage(layer,0,0);
        }
        rgba = ctx.getImageData(0,0,960,540).data;
    } else {
        if (scene === 'C3') {
            fx.reset(360);
            fx.draw();
        } else {
            // Same per-slot, full-frame probe as tests/browser.py, including Studio.
            const boost = scene === 'C2', i = boost ? 1 : slot;
            fx.select(i,true);
            fx.apply(boost ? modes[slot] : fx.preset);
            gl.begin();
            const n = boost ? fx.core.c2Render(1,0) : fx.core.render(1);
            gl.paint(worlds[i],document.querySelector('#stage').getBoundingClientRect(),n);
        }
        const g = document.querySelector('#gpu').getContext('webgl2');
        checkSize(g.canvas);
        rgba = new Uint8Array(g.canvas.width * g.canvas.height * 4);
        g.readPixels(0,0,g.canvas.width,g.canvas.height,g.RGBA,g.UNSIGNED_BYTE,rgba);
        if (g.getError()) throw Error('WebGL readback');
    }
    if (fx.core.ticks() !== 360 || !fx.core.count()) throw Error('unexpected frame');
    return (""" + SATURATION + """)(rgba, 960);
}"""


def build_copy(path, before):
    if before:
        data = subprocess.check_output(["git", "archive", BASE, *INPUTS], cwd=ROOT)
        subprocess.run(["tar", "-x"], input=data, cwd=path, check=True)
    else:
        files = subprocess.check_output(["git", "ls-files", *INPUTS], cwd=ROOT, text=True)
        for name in files.splitlines():
            (path / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path / name)
    compiler = os.getenv("EMXX") or shutil.which("em++") or "/workspace/.nagifx-sdk/em++"
    for command in (["bash", "build.sh"], ["bash", "challenges/c1/build.sh"],
                    [sys.executable, "challenges/c2/build.py"], [sys.executable, "challenges/c3/build.py"]):
        subprocess.run(command, cwd=path, check=True, env={**os.environ, "EMXX": compiler, "TMPDIR": str(path)})


def inspect(browser, path):
    results = {}
    pages = [(f"D{i+1}", file, [i]) for i, file in enumerate(sorted((path / "demos").glob("D*.html")))]
    pages += [("Studio", "studio.html", range(3)), ("C1", "challenges/c1/C1.html", [0]),
              ("C2", "challenges/c2/work/C2.html", range(2)), ("C3", "challenges/c3/work/index.html", [0])]
    for name, file, slots in pages:
        page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
        page.goto((path / file).as_uri())
        page.wait_for_function("window.__engineReady")
        for slot in slots:
            sample = page.evaluate(FRAME, [name, slot])
            assert sample["pixels"] == 960 * 540 and sample["clip"] < sample["pixels"] * .01
            results[name, slot] = sample
        page.close()
    assert len(results) == 10
    return results


if __name__ == "__main__":
    (HERE / "work").mkdir(exist_ok=True)
    with sync_playwright() as p:
        chrome = os.getenv("CHROMIUM") or (str(SDK) if SDK.is_file() else shutil.which("chromium"))
        browser = p.chromium.launch(executable_path=chrome, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--disable-dev-shm-usage"])
        print("Chromium", browser.version, flush=True)
        runs = []
        for before in (True, False):
            with tempfile.TemporaryDirectory(dir=HERE / "work") as folder:
                build_copy(Path(folder), before)
                runs.append(inspect(browser, Path(folder)))
        browser.close()
        for key, sample in runs[0].items():
            print(*key, sample, "→", runs[1][key])
        assert runs[0] == runs[1]

"""Re-run C04's 19 checks and the C04 strike in isolated, disposable builds."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
WORK = HERE / "work/cross"
BASE = "dcbeebfbc668c2fbf4867707ac29ea89f635be64"

# C04 exports the C03 runner with a callback that adds the two C03 presets.
# Redirect its temporary trees before invoking it. No other checkout is built.
c04 = runpy.run_path(str(HERE.parent / "c04/crosscheck.py"))
measure = c04["measure"]
measure.__globals__["WORK"] = WORK
c04["suite"]["C16"]["C02"]["INPUTS"].append("challenges/c04")
probes = c04["probes"]
STRIKE = """() => {
    const {pause, draw, renderer:{gl}} = NagiFX;
    pause(true);
    const stats = inspect(draw(360, {seed:72122, method:3, motion:2, growth:2}));
    if (!stats.branches || stats.gaps || gl.canvas.width!==960 || gl.canvas.height!==540)
        throw Error('unexpected C04 frame');
    const rgba = new Uint8Array(960*540*4);
    gl.readPixels(0,0,960,540,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
    if (gl.getError() || gl.isContextLost()) throw Error('WebGL readback');
    return (""" + probes["SATURATION"] + """)(rgba, 960);
}"""


# The browser ABI hides collision circles. Build read-only native probes in
# each scratch tree. Include the original implementation in the same TU.
CHECKS = r"""
#include <cstdio>
#include <cassert>
struct Check {
    int count=0, bad=0;
    double worst=0;
    void sample(double x, double limit) {
        assert(std::isfinite(x));
        ++count; bad += x>limit; worst=std::max(worst,x);
    }
    void show(const char *name) const {
        assert(count>0 && bad==0);
        printf("%s  %d / %d  max %.9f\n", name,bad,count,worst);
    }
};
template<class Angle>
void rotation(const char *name, Angle at) {
    Check check;
    double last=at(0);
    for (int t=1;t<=1440;t++) {
        double a=at(t);
        check.sample(std::abs(std::remainder(a-last,2.*PI))*180/PI,6.);
        last=a;
    }
    check.show(name);
}
"""
CIRCLES = r"""
void contacts(const char *name) {
    Check check;
    assert(world.nc==1 && world.colliders[0].type==0);
    for (int t=1;t<=1440;t++) {
        advance(1);
        for (int i=0;i<count();i++) {
            const auto &p=world.particles[i];
            double delta=double(p.pos.y)+min(p.size*.42f,6.f)-world.colliders[0].c.y;
            if (delta>=-0.00004) check.sample(delta,.001);
        }
    }
    check.show(name);
}
"""
EXTRA = r"""
    rotation("D2 / C2 / C03", [](int t){
        auto a=world.jet(t*DT);
        return atan2f(a.y,a.x);
    });
    rotation("D3 gem", [](int t){
        world.ns=0;
        world.glitter(t*DT);
        const auto &gem=world.sprites[world.ns-1];
        assert(gem.kind==GEM);
        return atan2f(gem.axis.y,gem.axis.x);
    });
    rainReset(4800);
    Check rain;
    for(int t=1;t<=1440;t++) {
        rainAdvance(1);
        for (int i=0;i<count();i++) {
            const auto &p=world.particles[i];
            if (p.age>=p.life && p.age-DT<p.life)
                rain.sample(double(p.pos.y)-(364+174*p.noise*p.noise),.001);
        }
    }
    rain.show("C16");
"""


def motion(path):
    def probe(source, code):
        program = f'#include "{source}"\n' + CHECKS + code
        subprocess.run([os.getenv("CXX", "c++"), "-std=c++17", "-O2", "-Isrc",
                        "-Ichallenges/c02/work", "-x", "c++", "-", "-o", "check"],
                       cwd=path, check=True, text=True, input=program)
        return subprocess.check_output(["./check"], cwd=path, text=True)

    def preset(name, style):
        p = json.loads((path / "presets" / (name + ".json")).read_text())
        args = [p["rateOverTime"], *p["startLifetime"], *p["startSpeed"], *p["startSize"],
                p["spread"], p["drag"], *p["gravity"], *p["wind"], p["fluidCoupling"]]
        f, = p["fields"]
        c, = p["colliders"]
        assert c["type"] == "floor"
        calls = {
            "reset": [style, p["seed"]],
            "emitter": args,
            "field": [*f["center"], f["radius"], f["attraction"], f["vortex"]],
            "collider": [0, *c["center"], *c["halfSize"], c["bounce"], c["friction"]],
            "tune": p["controls"],
        }
        return "".join(f'{fn}({",".join(str(float(v)) for v in params)});'
                       for fn, params in calls.items())

    water = preset("water", 0)
    stars = preset("stars", 2)
    result = probe("challenges/c16/rain.cpp", CIRCLES +
                   f'int main(){{{water} contacts("D1");{stars} contacts("D3");' + EXTRA + '}')
    result += probe("challenges/c02/lab.cpp", CIRCLES +
                    f'int main(){{{water} configure(8,0,0); contacts("C02 J8");'
                    f'{water} configure(4,1.4,1.5); contacts("C02 S4v1.5");}}')
    result += probe("challenges/c1/spill.cpp",
                    'int main(){rotation("C1 bucket", [](int t){return bucket(t*DT).theta;});}')
    print(result, flush=True)
    return result


def inspect(browser, path):
    rows = c04["inspect"](browser, path)
    subprocess.run(["bash", "challenges/c04/build.sh"], cwd=path, check=True)
    page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=1)
    page.goto((path / "challenges/c04/work/index.html").as_uri())
    page.wait_for_function("window.__engineReady")
    row = page.evaluate(STRIKE)
    assert row["pixels"] == 960 * 540 and row["clip"] < 5184
    rows["C04", 0] = row
    page.close()
    rows["native", 0] = motion(path)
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
    native = before.pop(("native", 0)), after.pop(("native", 0))
    assert native[0] == native[1]
    for key, sample in before.items():
        print(*key, sample, "→", after[key])
    assert len(before) == 20 and before == after
    print("PASS")

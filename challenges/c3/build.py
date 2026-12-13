"""Build a standalone C3 scene, keeping A1 and its generated pages untouched."""
from pathlib import Path
import base64
import json
import os
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "src"
WORK = HERE / "work"


def read(path):
    return path.read_text(encoding="utf-8")


def patch(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise RuntimeError(f"NagiFX renderer changed. Check integration at {anchor!r}")
    return source.replace(anchor, replacement, 1)


def build():
    WORK.mkdir(exist_ok=True)
    compiler = os.getenv("EMXX") or shutil.which("em++") or "/workspace/.nagifx-sdk/em++"
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        wasm = Path(tmp) / "c3.wasm"
        subprocess.run([compiler, "-std=c++17", "-O3", "-fno-exceptions", "-fno-rtti",
                        "-Wall", "-Wextra", "--no-entry", "-sFILESYSTEM=0",
                        "-sINITIAL_MEMORY=16777216", "scene.cpp", "-o", str(wasm)],
                       check=True, cwd=HERE, env={**os.environ, "TMPDIR": tmp})
        binary = base64.b64encode(wasm.read_bytes()).decode("ascii")

    # Keep A1's vertex layout, draw calls and indexed batch. Add C3-only materials.
    gpu = read(SRC / "gpu.js")
    gpu = patch(gpu, "if(id==0)", read(HERE / "materials.glsl") + "\n      else if(id==0)")
    gpu = patch(gpu, "flat in vec4 c;out vec4 outColor;",
                "flat in vec4 c;out vec4 outColor;\n" + read(HERE / "light.glsl"))
    gpu = patch(gpu, "vec4(col*c.a*a,1.)", "lightLayer(col*c.a*a, 0.)")
    gpu = patch(gpu, "g.blendFunc(g.ONE,g.ONE)", "g.blendFunc(g.ONE,g.ONE_MINUS_SRC_ALPHA)")
    gpu = patch(gpu, "const vao=", "const coverage=g.getUniformLocation(fx,'coverage');\n  const vao=")
    gpu = patch(gpu, "g.useProgram(fx);", "g.useProgram(fx);g.uniform1f(coverage,w.additive?0:1);")
    gpu = patch(gpu, "if(mood==2)", read(HERE / "sky.glsl") + "\n      if(mood==2)")
    # Fit the orbital plane to narrow windows. Keep circular sprites circular.
    gpu = patch(gpu, "uniform vec2 ratio;", "uniform vec2 ratio, stretch;")
    gpu = patch(gpu, "vec2 ax=axes.zw;", """if(any(notEqual(stretch,vec2(1.)))){
        vec2 pivot=vec2(640.,360.);
        axes.xy=pivot+(axes.xy-pivot)*stretch;
        if(any(notEqual(tail,vec2(0.)))) axes.zw=pivot+(axes.zw-pivot)*stretch;
      }
      vec2 ax=axes.zw;""")
    gpu = patch(gpu, "const mood=", "const stretch=g.getUniformLocation(fx,'stretch');\n  const mood=")
    gpu = patch(gpu, "g.uniform2f(ratio,", """const cam=w.camera;
    if(cam)s=cam.unit;
    g.uniform2f(stretch,cam?cam.x/s:1,cam?cam.y/s:1);
    g.uniform2f(ratio,""")
    preset = json.loads(read(HERE / "preset.json"))
    html = read(HERE / "stage.html")
    for key, value in [("/*GPU*/", gpu), ("/*C3*/", read(HERE / "stage.js")),
                       ("__PRESET__", json.dumps(preset).replace("<", r"\u003c")),
                       ("__WASM__", binary)]:
        html = patch(html, key, value)
    out = WORK / "index.html"
    out.write_text(html, encoding="utf-8")
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    build()

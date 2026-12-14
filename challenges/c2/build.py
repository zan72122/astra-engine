"""Bundle only C2. Reuse A1's editor, validator, WebGL batching and offline export."""
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / 'work'
SRC = ROOT / 'src'


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def script_json(obj):
    return json.dumps(obj, ensure_ascii=False).replace('<', r'\u003c')


def insert(text, token, replacement):
    if text.count(token) != 1:
        raise ValueError(f'NagiFX の埋め込み箇所を確認してください {token}')
    return text.replace(token, replacement)


def build():
    emxx = os.environ.get('EMXX') or shutil.which('em++') or '/workspace/.nagifx-sdk/em++'
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        wasm = Path(tmp) / 'c2.wasm'
        subprocess.run([emxx, '-std=c++17', '-O3', '-fno-exceptions', '-fno-rtti',
                        '-Wall', '-Wextra', '--no-entry', '-sFILESYSTEM=0',
                        '-sINITIAL_MEMORY=16777216', 'plume.cpp', '-o', str(wasm)],
                       cwd=HERE, check=True)
        binary = base64.b64encode(wasm.read_bytes()).decode()
    modes = [read_json(HERE / 'presets' / (key+'.json')) for key in ('weak', 'strong')]
    presets = [read_json(ROOT / 'presets/water.json'), modes[1], read_json(ROOT / 'presets/stars.json')]
    app = insert((SRC/'studio.js').read_text(), 'const n=w.core.render(alpha);',
                 'const n=c2Frame(w,i,alpha);')
    app += '\n' + (HERE/'c2.js').read_text()
    gl = (SRC/'gpu.js').read_text()
    # Replace the boost backdrop only. Keep the shared sprite pipeline.
    gl = insert(gl, 'uniform int mood;', 'uniform int mood; uniform float aspect;\n' +
                (HERE/'space.glsl').read_text())
    gl = insert(gl, 'outColor=vec4(col+(noise-.5)*.009,1.);',
                'if(mood==1)col=space(q*vec2(aspect,1.));\n      outColor=vec4(col+(noise-.5)*.009,1.);')
    gl = insert(gl, "const mood=g.getUniformLocation", "const aspect=g.getUniformLocation(bg,'aspect');\n  const mood=g.getUniformLocation")
    gl = insert(gl, 'g.uniform1i(mood,w.idx);', 'g.uniform1i(mood,w.idx);g.uniform1f(aspect,width/height);')
    html = (SRC/'studio.html').read_text()
    svg = base64.b64encode((HERE/'craft.svg').read_bytes()).decode()
    css = (HERE/'c2.css').read_text().replace('__CRAFT__', svg)
    html = insert(html, '</style>', css+'\n</style>')
    for token, content in [('__WASM__', binary), ('__PRESETS__', script_json(presets)),
                           ('__START__', '1'), ('/*__GL__*/', gl),
                           ('/*__APP__*/', 'const modes='+script_json(modes)+';\n'+app)]:
        html = insert(html, token, content)
    output = OUT / 'C2.html'
    output.write_text(html, encoding='utf8')
    print(output, output.stat().st_size, 'bytes')


if __name__ == '__main__':
    build()

#!/usr/bin/env bash
# Canonical invocation from the project root: ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
: "${EMXX:=em++}"
if [[ "$EMXX" == em++ ]] && ! command -v em++ >/dev/null && [[ -x "$HOME/.local/opt/nagifx-3.1.69/em++" ]]; then EMXX="$HOME/.local/opt/nagifx-3.1.69/em++"; fi
command -v "$EMXX" >/dev/null || { echo 'Emscripten の em++ が必要です。emsdk_env.sh を読み込み、./build.sh を再実行してください。' >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$EMXX" -std=c++17 -O3 -fno-exceptions -fno-rtti -Wall -Wextra --no-entry -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216 src/core.cpp -o "$tmp/nagifx.wasm"
python3 - "$tmp/nagifx.wasm" <<'PY'
from pathlib import Path
import base64,json,sys
read=lambda p:Path(p).read_text(encoding='utf8')
presets=[json.loads(read('presets/'+s+'.json')) for s in ('water','boost','stars')]
html=read('src/studio.html').replace('/*__GL__*/',read('src/gpu.js')).replace('/*__APP__*/',read('src/studio.js')).replace('__WASM__',base64.b64encode(Path(sys.argv[1]).read_bytes()).decode()).replace('__PRESETS__',json.dumps(presets,ensure_ascii=True).replace('<',r'\u003c'))
Path('demos').mkdir(exist_ok=True)
for ix,name in enumerate(['studio.html','demos/D1_water.html','demos/D2_boost.html','demos/D3_stars.html']):
    out=Path(name)
    out.write_text(html.replace('__START__',str(ix-1)),encoding='utf8')
    print('%s  %d bytes'%(out,out.stat().st_size))
PY

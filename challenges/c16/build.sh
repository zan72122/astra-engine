#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work
EMXX="${EMXX:-$(command -v em++ || echo /workspace/.nagifx-sdk/em++)}"
TMPDIR="$PWD/work" "$EMXX" -std=c++17 -O3 -fno-exceptions -fno-rtti -Wall -Wextra \
    --no-entry -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216 -I../../src rain.cpp -o work/rain.wasm
python3 - <<'PY'
import base64
from pathlib import Path
src = Path('stage.html').read_text('utf8')
for name in ['yard.js','loader.js','maps.js','renderer.js','dock.glsl','streaks.js','app.js']:
    key = '/*' + name + '*/'
    assert src.count(key) == 1, key
    src = src.replace(key, Path(name).read_text('utf8'))
page = src.replace('__WASM__', base64.b64encode(Path('work/rain.wasm').read_bytes()).decode())
Path('work/index.html').write_text(page, 'utf8')
print(Path('work/index.html').resolve())
PY

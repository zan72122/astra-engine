#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work
EMXX="${EMXX:-$(command -v em++ || echo /workspace/.nagifx-sdk/em++)}"
# A private copy lets the shared particle path and the grid-only benchmark
# call exactly the same Scene::fluidStep. Fail if the upstream layout changes.
python3 - <<'PY'
from pathlib import Path
src = Path('../../src/core.cpp').read_text('utf8')
if src.count('Grid grid;') != 1:
    raise SystemExit('Check Scene::grid in src/core.cpp before adapting it.')
Path('work/scene.inc').write_text(src.replace('Grid grid;', 'Flow grid;'), 'utf8')
PY
TMPDIR="$PWD/work" "$EMXX" -std=c++17 -O3 -fno-exceptions -fno-rtti -Wall -Wextra \
    --no-entry -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216 -I../../src -Iwork lab.cpp -o work/lab.wasm
python3 - <<'PY'
import base64
from pathlib import Path
page = Path('stage.html').read_text('utf8')
for path in ['../../src/gpu.js','../../presets/water.json','measure.js','stream.js','app.js']:
    page = page.replace('/*' + Path(path).name + '*/', Path(path).read_text('utf8'))
page = page.replace('__WASM__',base64.b64encode(Path('work/lab.wasm').read_bytes()).decode())
Path('work/index.html').write_text(page,'utf8')
print(Path('work/index.html').resolve())
PY

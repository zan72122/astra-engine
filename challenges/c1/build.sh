#!/usr/bin/env bash
# Keep all outputs local to C1. No writes to the A1 demos or studio.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -z ${EMXX:-} ]]; then
  if command -v em++ >/dev/null; then EMXX=em++
  elif [[ -x /workspace/.nagifx-sdk/em++ ]]; then EMXX=/workspace/.nagifx-sdk/em++
  else EMXX="$HOME/.local/opt/nagifx-3.1.69/em++"; fi
fi
mkdir -p work
"$EMXX" -std=c++17 -O3 -Wall -Wextra -fno-exceptions -fno-rtti --no-entry \
  -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216 spill.cpp -o work/spill.wasm
python3 - <<'PY'
from pathlib import Path
from base64 import b64encode
html = Path('stage.html').read_text('utf8')
for name in ('garden.js','surface.js','pail.js','app.js'):
    html = html.replace('/*'+name+'*/', Path(name).read_text('utf8'))
html = html.replace('__WASM__', b64encode(Path('work/spill.wasm').read_bytes()).decode())
Path('C1.html').write_text(html,'utf8')
print('challenges/c1/C1.html', len(html.encode()), 'bytes')
PY

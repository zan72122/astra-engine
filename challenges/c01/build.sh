#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -z ${EMXX:-} ]]; then
    EMXX="$(command -v em++ || echo /workspace/.nagifx-sdk/em++)"
fi
mkdir -p work
tmp=$(mktemp -d "$PWD/work/build.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
TMPDIR="$tmp" "$EMXX" -std=c++17 -O3 -fno-exceptions -fno-rtti -Wall -Wextra \
    --no-entry -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216 drops.cpp -o "$tmp/drops.wasm"
python3 - "$tmp/drops.wasm" <<'PY'
import base64
from pathlib import Path
import sys
page = Path('stage.html').read_text('utf8')
for src in ['leaf.js', 'render.js', 'water.glsl', 'app.js']:
    page = page.replace('/*' + src + '*/', Path(src).read_text('utf8'))
page = page.replace('__WASM__', base64.b64encode(Path(sys.argv[1]).read_bytes()).decode())
out = Path('work/index.html')
out.write_text(page, 'utf8')
print(out.resolve(), out.stat().st_size, 'bytes')
PY

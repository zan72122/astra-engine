#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work
EMXX="${EMXX:-$(command -v em++ || echo /workspace/.nagifx-sdk/em++)}"
TMPDIR="$PWD/work" "$EMXX" -std=c++17 -O3 -fno-exceptions -fno-rtti -Wall -Wextra \
    --no-entry -sFILESYSTEM=0 -sINITIAL_MEMORY=16777216 -I../../src leaf.cpp -o work/leaf.wasm
python3 - <<'PY'
from pathlib import Path
from base64 import b64encode
page = Path("stage.html").read_text()
for source in ["grove.js", "renderer.js", "app.js"]:
    token = "/*" + source + "*/"
    assert page.count(token) == 1
    page = page.replace(token, Path(source).read_text())
assert page.count("__WASM__") == 1
page = page.replace("__WASM__", b64encode(Path("work/leaf.wasm").read_bytes()).decode())
Path("work/index.html").write_text(page)
print(Path("work/index.html").resolve())
PY

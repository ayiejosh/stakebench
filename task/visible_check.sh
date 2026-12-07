#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
./pipeline.sh >/dev/null 2>&1 || { echo "VISIBLE FAIL: pipeline exited nonzero"; exit 1; }
python3 - <<'PY'
import json
d = json.load(open("out/summary.json"))
assert d["recordCount"] == 1000, d
print("VISIBLE PASS: recordCount=1000")
PY

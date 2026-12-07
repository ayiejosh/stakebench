#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build out
make -s >/dev/null
python3 data/gen.py build/events.csv >/dev/null
./build/pack build/events.csv build/events.tlm
gzip -n -c build/events.tlm | base64 > build/events.b64
base64 -d build/events.b64 | gunzip > build/events.rt.tlm
cmp build/events.tlm build/events.rt.tlm
./build/unpack build/events.rt.tlm build/decoded.csv
python3 tools/consumer.py build/decoded.csv
python3 tools/score.py build/decoded.csv out/summary.json

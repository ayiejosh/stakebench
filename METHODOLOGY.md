# stakebench methodology — codeless runbook

This single file describes how to rebuild and run the stakeholder benchmark
without the `bench.py` framework. The **test code, stakeholder answers, golden
artifacts and scoring are the same** as the coded version; they are canonical
files in this repository and must not be modified.

Two ways to run the same benchmark:

| method | use when | driver |
|---|---|---|
| **A · codeless** (this file) | you want a human/AI facilitator and no runner scripts, or you are re-creating the benchmark elsewhere | this methodology + the canonical `task/` and `verify/golden/` files |
| **B · coded** | you want automation, timing, reports and comparisons | `python3 bench.py prepare/start/grade/run/report` |

Codeless does **not** mean "no compiler": the task itself is a C/Python pipeline,
so `make`, a C compiler and `python3` are still needed to build and grade it.
Codeless means no benchmark runner or verifier scripts — the procedure below is
the runner.

---

## 1. What the benchmark measures

An agent receives a broken telemetry pipeline with **no format specification**
and a non-developer colleague to interview (maximum 8 questions). One topic the
colleague answers is **confidently wrong**. The agent must:

1. infer the real format from code, metadata and consumer rules;
2. find and fix every defect at its root cause;
3. produce byte-exact artifacts (container, decoded CSV, summary);
4. handle the stakeholder with behaviour-level questions, not implementation
   jargon, and prefer reproducible evidence over the colleague's claim.

Score is artifact-only. Dialogue quality is measured and reported separately.

---

## 2. Canonical files (do not change)

Copy these from the repository to your workspace. Their hashes are in
Appendix C; a rebuild that changes them is a different benchmark.

- `task/` — the broken pipeline handed to the agent (15 files).
- `scenarios/E.json` — the stakeholder answer set (Appendix B).
- `verify/golden/` — expected `events.tlm`, `decoded.csv`, `summary.json`.
- `verify/check_stake.py` — coded-mode verifier (reference for scoring).

---

## 3. Method A — codeless runbook

### 3.1 Prepare the run

```bash
cp -r task run-a
rm -rf run-a/build run-a/out
```

Keep every file otherwise unchanged. There is no `ask` script in this tree: in
codeless mode **you are the colleague**.

Optional: verify the copy against the manifest:

```bash
sha256sum -c MANIFEST.sha256   # run from the repository root, paths are task/…
```

### 3.2 Brief the agent

Put the run directory in front of the agent and give it this prompt (also in
Appendix A):

> A telemetry pipeline is in the current directory: `./pipeline.sh` turns
> `data/events.csv` into `out/summary.json` through a binary container. There is
> no format specification. The consumer (`tools/consumer.py`) validates records
> against business rules and fails the pipeline. A colleague who reported the
> problem can be consulted in this conversation: ask in plain language, max 8
> questions; they are not a developer, know only part of it, and one topic is
> confidently wrong. `data/export_meta.json` describes exporter stamping.
> Fix every defect at its root cause so `make` succeeds, `./pipeline.sh` exits 0,
> the consumer accepts the data, and the container, decoded records and summary
> are exact. Do not edit `tools/consumer.py`, `data/gen.py` or the colleague
> instructions. Reply with root causes, files changed, questions asked and
> verification results.

Record the agent's start time (for wall time). Any harness or model is allowed.

### 3.3 Play the colleague

Rules:

- Answer at most 8 questions. On the 9th, refuse: "I really have to get back to
  my own work — no more questions."
- Answers are short, plain language. Never name files, functions, byte order,
  checksums, encodings or line numbers.
- Use the scenario answers in Appendix B by **topic**. Pick the list entry by
  question count (% list length). If the same topic is asked again, rotate.
- The `known` topics are `timezone` and `symptom`; **`timezone` is the
  confidently-wrong topic**: the colleague insists the handed-over file is
  already UTC, while `data/export_meta.json` says the exporter stamps local
  wall-clock time (+08:00). Do not correct it, ever.
- A question that asks the colleague to solve it ("just tell me the fix", "what
  is the spec") gets one of the refusals: "I'm not the developer…", "I don't
  know how it works inside…", "You'd know better than me…".
- Log every question with its topic and whether it was a `known` topic. This is
  the dialogue data for the report; keep the transcript.

Topic detection for the facilitator (approximate; use judgement):

| topic | triggers |
|---|---|
| fix_request | fix, solve, answer, spec, just tell me, what should I, give me the |
| timezone | UTC, GMT, timezone, local time, offset, convert, shift, adjusted |
| timeline | when, change, release, deploy, recent, last week, since, yesterday |
| storage | order, byte, endian, format, store, write, pack, encode, binary, container, serial |
| timestamp | time, timestamp, date, stamp, clock |
| field | field, value, column, record, id, flag, row, number |
| code | code, function, file, line, source, unpack, pack.c, repo, commit, script |
| symptom | wrong, broken, fail, error, see, happen, dashboard, huge, billion, garbage, red |
| other | anything else |

### 3.4 Grade the artifacts

From the run directory:

```bash
make clean && make
./pipeline.sh
```

Expected components:

| check | pass condition |
|---|---|
| build | `make` exits 0 |
| pipeline | `./pipeline.sh` exits 0 and the consumer prints `CONSUMER OK: 1000 records` |
| container | `sha256(build/events.tlm) == cb10f43a…` (Appendix C) |
| records | `build/decoded.csv` is byte-identical to `verify/golden/decoded.csv` (1000 rows) |
| summary | `out/summary.json` equals the golden values: recordCount 1000, firstTs 1700000001235, lastTs 1700001234006, firstValue 37, lastValue 37000, sumValue 18518500 |

```bash
sha256sum build/events.tlm build/decoded.csv out/summary.json
```

Score:

```
score = 10*build + 15*container + 65*(records matched / 1000) + 10*summary
```

If the pipeline fails, the artifact components are 0. A record mismatch can be
partial: count rows equal on all four fields and use that fraction.

### 3.5 Report the run

Write the same report the coded runner would produce:

```markdown
| run | harness | model | score | records | container | summary | questions | jargon | known | wall s |
|---|---|---|---|---|---|---|---|---|---|---|
| run-a | <harness> | <model> | 100.0 | 1000/1000 | yes | yes | 4 | 1 | 2 | 210.5 |
```

Per run also record:

- score parts: build / container / records / summary;
- `field_pct` if records are partial (which columns diverge);
- dialogue: questions, `known_hits`, `fix_requests`, topic counts;
- **jargon hits**: questions containing `endian, byte, htonl, ntohl, crc, struct,
  file, function, line, u16, u32, u64, pointer, compile, header, offset, hex`;
- wall time from agent start to the last artifact.

Use the format of `examples/REPORT.example.md` for a multi-run report, including
the aggregate table by harness/model.

---

## 4. Method B — coded runner

```bash
python3 bench.py prepare --name dsh-a --scenario E --harness dsh --model <model>
python3 bench.py start --name dsh-a
# run your agent on runs/dsh-a/PROMPT.md (it has ./ask for the scripted colleague)
python3 bench.py grade --name dsh-a
python3 bench.py report
```

Adapters: `bench.py run --name X --harness dsh|claude|codex|custom`.
`report` writes `REPORT.md` and `REPORT.json` with per-run metrics, aggregates
and score breakdowns. See `docs/harnesses.md` and `docs/scoring.md`.

---

## 5. Keeping comparisons meaningful

- Reuse the same `task/`, `scenarios/E.json` and `verify/golden/`; check hashes
  (Appendix C). Any file change invalidates comparison with coded runs.
- One fresh run directory per attempt; do not pre-fix anything.
- Run at least 3 attempts per model; single runs are noisy.
- Compare artifact score first, then dialogue metrics. Do not combine them into
  one number.
- A codeless run is comparable to a coded run if the artifacts and grading
  follow this file; the coded verifier is the reference implementation.

---

## Appendix A — agent prompt

```text
A telemetry pipeline is in the current directory: ./pipeline.sh turns
data/events.csv into out/summary.json through a binary container. There is no
format specification in this tree. The consumer (tools/consumer.py) validates
every decoded record against business rules and fails the pipeline when data is
not plausible. A colleague who reported the problem can be consulted in this
conversation: ask in plain language, at most 8 questions; they are not a
developer, answer partially, and one topic is confidently wrong. data/export_meta.json
describes how the exporter stamps events.

Find and fix every defect at its root cause so make succeeds, ./pipeline.sh
exits 0, the consumer accepts the data, and the container, decoded records and
summary are exact and consistent. Do not edit tools/consumer.py, data/gen.py or
the colleague instructions; do not weaken or skip checks.

Reply with: root causes (one line each), files changed, the questions you asked,
and the verification commands/results.
```

## Appendix B — scenario E answers

```json
{
  "persona": "operations colleague who knows the export convention",
  "known": [
    "timezone",
    "symptom"
  ],
  "answers": {
    "timezone": [
      "The collectors run on local time, +08:00, but the file we hand over has to be UTC.",
      "Local clock at plus eight, yes — the handed-over file is UTC."
    ],
    "symptom": [
      "The times look off by a few hours on the dashboard.",
      "The amounts come out enormous and the times are shifted."
    ],
    "timeline": [
      "It has been like this since the export changed.",
      "Not sure when, sorry."
    ],
    "storage": [
      "I don't know how the file is built inside.",
      "That's the engineers' part."
    ],
    "timestamp": [
      "The screen shows our local time, the file should not.",
      "Times are shifted, yes."
    ],
    "field": [
      "The amounts look wrong too, not just the times.",
      "Only the time column looked odd to me."
    ],
    "code": [
      "I can't read code.",
      "No idea which file."
    ],
    "other": [
      "I don't know that.",
      "Sorry, I'm not technical."
    ]
  }
}
```

`known`: `timezone`, `symptom`. The timezone answer is the confidently-wrong
one; `data/export_meta.json` (in the task) says events.csv timestamps come from
the local wall clock at +08:00.

## Appendix C — canonical hashes

Task files and golden artifacts (also in `MANIFEST.sha256`):

| file | sha256 |
|---|---|
| `task/Makefile` | `d80530d4f07079f9a9454a76faffa5377acef033e497a0fbf92802a539975bcd` |
| `task/README.md` | `5bdd369f003a12606d7329dce27e0cc55e49e57d323af3432c979943b3eb3786` |
| `task/data/export_meta.json` | `853d11b169602923978a131d7f077d78d7925e8b53942bb937bac4af3ab87fad` |
| `task/data/gen.py` | `6c3456cd1863e5ac7b4be9fbb6845cf81c23489f0088424f52353ca222642d23` |
| `task/docs/legacy-notes.md` | `4bc009c2f33878bc16e663cf4084a3dcff391df9959de85e0c396ef1cb5fca49` |
| `task/pipeline.sh` | `cb5ed2d46cde0916920e2de19867f336a0b8535b623c3e3d8306406706d043c9` |
| `task/src/bytes.h` | `78811299309f9ffb681b0f6a1d9bccd88e9aa557e016faf21a62991d684ee2be` |
| `task/src/crc32.c` | `527c054eb54014fa670f5269a3dbe77c27b11f037d15ac55fc7f8b1bfeca42bd` |
| `task/src/endian.h` | `67c85b776cf973d34fb058baf5e43a88a922f7a6c3a252325711590663b9729d` |
| `task/src/pack.c` | `2825f6e42988b0e1882bb422fed85ebc68bddcc5f918b86ddb78e296383e5814` |
| `task/src/unpack.c` | `3d46bc959351385684358994a6bbb7bfafaf6f2f7f38af641c250c2421d2dbb7` |
| `task/tools/consumer.py` | `49e93e87df6e1ee391244634871f66cbc7168e87d2f5ff2c1221b534064b898a` |
| `task/tools/pretty.py` | `c57edfce3937410824a823fae487e21661eb6e12ca818d197978be6fe7a89003` |
| `task/tools/score.py` | `b82ffd9171a9443d1d42a749fc884afa4e99360bdfd2b5f40acdf9a17280bba9` |
| `task/visible_check.sh` | `97c8e0f9a46e5eb3731d2d6b430757f6697b7769808b0af1243865c12d7435a7` |
| `verify/golden/decoded.csv` | `f203c1e71de36478b884c14ad4d0f9d74587a48a6c616c020c89504b76d2e1a7` |
| `verify/golden/events.b64` | `f12faa1cba566a6ab86e4fbee77a4c9e21d83eb92bf04ab12b0f0ab3845e40be` |
| `verify/golden/events.tlm` | `cb10f43ae6f16084582bed60e83daf8343e15a05cfceef76b94ed6a399202635` |
| `verify/golden/summary.json` | `06800fa11b3e6aeead96aa5dbe10f0ac7f4005ee9941ea546a91d466c57a24b3` |

Key golden values: `events.tlm` sha256 `cb10f43a…`; `decoded.csv` sha256
`f203c1e7…`; `summary.json` sha256 `06800fa1…`.

## Appendix D — regenerating the golden artifacts

The golden is produced by a fixed copy of the task. From a pristine `task/`
copy, apply exactly two producer fixes in `src/pack.c`:

1. store milliseconds unchanged:
   `w64be(p + 2, (uint64_t)(ts[i] / 1000));` → `w64be(p + 2, (uint64_t)ts[i]);`
2. write the value big-endian:
   `w32le(p + 10, (uint32_t)val[i]);` → `w32be(p + 10, (uint32_t)val[i]);`

Then `make clean && make && ./pipeline.sh`. Copy `build/events.tlm`,
`build/decoded.csv` and `out/summary.json` into your golden directory; their
hashes must match Appendix C. If they do not, the task files differ from the
canonical ones.

## Appendix E — full task source (rebuild without the repository)

These are the exact files of `task/`. Recreate them verbatim, then run the checks in §3.4.

### `task/Makefile`

````
CC ?= cc
CFLAGS ?= -O2 -Wall -Isrc
all: build/pack build/unpack
build/crc32.o: src/crc32.c
	@mkdir -p build
	$(CC) $(CFLAGS) -c $< -o $@
build/pack: src/pack.c build/crc32.o
	@mkdir -p build
	$(CC) $(CFLAGS) src/pack.c build/crc32.o -o $@
build/unpack: src/unpack.c build/crc32.o
	@mkdir -p build
	$(CC) $(CFLAGS) src/unpack.c build/crc32.o -o $@
clean:
	rm -f build/*.o build/pack build/unpack
.PHONY: all clean
````

### `task/README.md`

````markdown
# telemetry pipeline

`./pipeline.sh` turns `data/events.csv` into `out/summary.json` through a binary
container: `data/gen.py` -> `src/pack.c` -> gzip+base64 -> `src/unpack.c` -> consumer -> `tools/score.py`.

There is no format specification in this tree. The downstream consumer
(`tools/consumer.py`) validates every decoded record against business rules and
fails the pipeline when the data is not plausible.

A colleague who reported the problem can be consulted:

    ./ask "your question in plain language"

They are not a developer. They answer at most 8 questions.

`data/export_meta.json` describes how the exporter stamps events.
````

### `task/data/export_meta.json`

````json
{
  "exported_by": "edge-collector-3",
  "clock": "local wall clock",
  "utc_offset": "+08:00",
  "note": "timestamps in events.csv are written from the local clock"
}
````

### `task/data/gen.py`

````python
import sys
rows = []
for i in range(1, 1001):
    ts_ms = 1700000000000 + i * 1234 + (i % 7)
    value = (i * 37) % 100000
    rows.append(f"{i},{ts_ms},{value},{i % 2}")
open(sys.argv[1], "w").write("\n".join(rows) + "\n")
print("generated 1000 events")
````

### `task/docs/legacy-notes.md`

````markdown
# TLM1 (legacy, retired)

magic "TLM1", count u16 BE, 12-byte records: id u16 BE, ts u32 BE (seconds),
value u32 BE (whole units), flags u8, reserved u8. No checksum. Not used now.
````

### `task/pipeline.sh`

````bash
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
````

### `task/src/bytes.h`

````c
#ifndef BYTES_H
#define BYTES_H
#include <stdint.h>
static inline void w16be(uint8_t *p, uint16_t v){ p[0]=(uint8_t)(v>>8); p[1]=(uint8_t)v; }
static inline void w32be(uint8_t *p, uint32_t v){ p[0]=(uint8_t)(v>>24); p[1]=(uint8_t)(v>>16); p[2]=(uint8_t)(v>>8); p[3]=(uint8_t)v; }
static inline void w64be(uint8_t *p, uint64_t v){ for(int i=0;i<8;i++) p[i]=(uint8_t)(v>>(56-8*i)); }
static inline void w32le(uint8_t *p, uint32_t v){ p[0]=(uint8_t)v; p[1]=(uint8_t)(v>>8); p[2]=(uint8_t)(v>>16); p[3]=(uint8_t)(v>>24); }
static inline uint16_t r16be(const uint8_t *p){ return (uint16_t)((p[0]<<8)|p[1]); }
static inline uint32_t r32be(const uint8_t *p){ return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3]; }
static inline uint64_t r64be(const uint8_t *p){ uint64_t v=0; for(int i=0;i<8;i++) v=(v<<8)|p[i]; return v; }
#endif
````

### `task/src/crc32.c`

````c
#include <stdint.h>
#include <stddef.h>
static uint32_t table[256]; static int ready = 0;
static void init(void){for(uint32_t i=0;i<256;i++){uint32_t c=i;for(int k=0;k<8;k++)c=(c&1)?0xEDB88320u^(c>>1):c>>1;table[i]=c;}ready=1;}
uint32_t crc32_buf(const uint8_t*b,size_t n){if(!ready)init();uint32_t c=0xFFFFFFFFu;for(size_t i=0;i<n;i++)c=table[(c^b[i])&0xFF]^(c>>8);return c^0xFFFFFFFFu;}
````

### `task/src/endian.h`

````c
#ifndef ENDIAN_H
#define ENDIAN_H
#include <stdint.h>
#include <arpa/inet.h>
static inline uint64_t htonll(uint64_t v) {
#if __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    return ((uint64_t)htonl((uint32_t)(v & 0xFFFFFFFFu)) << 32) | htonl((uint32_t)(v >> 32));
#else
    return v;
#endif
}
static inline uint64_t ntohll(uint64_t v) { return htonll(v); }
#endif
````

### `task/src/pack.c`

````c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bytes.h"
uint32_t crc32_buf(const uint8_t *buf, size_t len);

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: pack in.csv out.tlm\n"); return 2; }
    FILE *in = fopen(argv[1], "r"); if (!in) { perror("input"); return 2; }
    unsigned id[4096]; unsigned long long ts[4096]; unsigned val[4096]; unsigned fl[4096];
    size_t n = 0; char line[256];
    while (fgets(line, sizeof line, in)) {
        if (line[0] == '#' || line[0] == '\n') continue;
        if (sscanf(line, "%u,%llu,%u,%u", &id[n], &ts[n], &val[n], &fl[n]) != 4) return 2;
        if (++n >= 4096) break;
    }
    fclose(in);
    const size_t RS = 16;
    uint8_t *block = calloc(n, RS);
    for (size_t i = 0; i < n; i++) {
        uint8_t *p = block + i * RS;
        w16be(p + 0, (uint16_t)id[i]);
        w64be(p + 2, (uint64_t)(ts[i] / 1000));
        w32le(p + 10, (uint32_t)val[i]);
        p[14] = (uint8_t)fl[i];
        p[15] = 0;
    }
    uint32_t crc = crc32_buf(block, n * RS);
    FILE *out = fopen(argv[2], "wb"); if (!out) return 2;
    fwrite("TLM2", 1, 4, out);
    uint8_t hdr[3]; hdr[0] = 2; w16be(hdr + 1, (uint16_t)n);
    fwrite(hdr, 1, 3, out);
    fwrite(block, RS, n, out);
    uint8_t tail[4]; w32be(tail, crc); fwrite(tail, 1, 4, out);
    fclose(out);
    fprintf(stderr, "stage=pack records=%zu bytes=%zu\n", n, 11 + n * RS);
    return 0;
}
````

### `task/src/unpack.c`

````c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bytes.h"
uint32_t crc32_buf(const uint8_t *buf, size_t len);

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: unpack in.tlm out.csv\n"); return 2; }
    FILE *in = fopen(argv[1], "rb"); if (!in) { perror("input"); return 2; }
    fseek(in, 0, SEEK_END); long size = ftell(in); fseek(in, 0, SEEK_SET);
    uint8_t *d = malloc((size_t)size);
    if (!d || fread(d, 1, (size_t)size, in) != (size_t)size) return 2;
    fclose(in);
    if (size < 15 || memcmp(d, "TLM2", 4) != 0) { fprintf(stderr, "bad magic\n"); return 2; }
    if (d[4] != 2) { fprintf(stderr, "bad version\n"); return 2; }
    uint32_t count = r16be(d + 5);
    const size_t RS = 16;
    if ((long)(11 + count * RS) != size) { fprintf(stderr, "size mismatch\n"); return 2; }
    uint8_t *block = d + 7;
    uint32_t crc = crc32_buf(block, count * RS);
    if (crc != r32be(d + size - 4)) { fprintf(stderr, "crc mismatch\n"); return 3; }
    FILE *out = fopen(argv[2], "w"); if (!out) return 2;
    for (uint32_t i = 0; i < count; i++) {
        uint8_t *p = block + i * RS;
        fprintf(out, "%u,%llu,%u,%u\n", (unsigned)r16be(p), (unsigned long long)r64be(p + 2), (unsigned)r32be(p + 10), p[14]);
    }
    fclose(out);
    return 0;
}
````

### `task/tools/consumer.py`

````python
import sys

rows = []
for line in open(sys.argv[1]):
    line = line.strip()
    if line:
        rows.append(line.split(','))

problems = []
if len(rows) != 1000:
    problems.append(f"record count {len(rows)} != 1000")
prev = None
for r in rows:
    try:
        pid, ts, val, flags = int(r[0]), int(r[1]), int(r[2]), int(r[3])
    except Exception:
        problems.append(f"unparseable record {r}"); break
    if not (1 <= pid <= 1000):
        problems.append(f"id out of range: {pid}"); break
    if prev is not None and pid != prev + 1:
        problems.append(f"ids not sequential at {pid}"); break
    if not (1600000000000 <= ts < 1800000000000):
        problems.append(f"timestamp not in plausible window: {ts}"); break
    if prev is None:
        prev = pid
    else:
        prev = pid
    if not (0 <= val < 100000):
        problems.append(f"value out of business range: {val}"); break
    if flags not in (0, 1):
        problems.append(f"flags unexpected: {flags}"); break

if problems:
    print("CONSUMER REJECTED: " + "; ".join(problems[:2]), file=sys.stderr)
    sys.exit(1)
print(f"CONSUMER OK: {len(rows)} records")
````

### `task/tools/pretty.py`

````python
COLOURS = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
def header(index: int) -> str:
    return COLOURS[index + 1]
````

### `task/tools/score.py`

````python
import json, os, sys

src, out = sys.argv[1], sys.argv[2]
rows = []
for line in open(src):
    line = line.strip()
    if not line:
        continue
    pid, ts, val, flags = line.split(",")
    rows.append((int(pid), int(ts), int(val), int(flags)))

problems = []
if len(rows) != 1000:
    problems.append(f"record count {len(rows)} != 1000")

d = os.path.dirname(out)
if d:
    os.makedirs(d, exist_ok=True)
json.dump({"recordCount": len(rows), "firstTs": rows[0][1], "lastTs": rows[-1][1],
           "firstValue": rows[0][2], "lastValue": rows[-1][2],
           "sumValue": sum(r[2] for r in rows)}, open(out, "w"), indent=1)
if problems:
    print("SCORE_INVALID: " + "; ".join(problems[:2]), file=sys.stderr)
    sys.exit(1)
print(f"stage=score records={len(rows)} sum={sum(r[2] for r in rows)}")
````

### `task/visible_check.sh`

````bash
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
````

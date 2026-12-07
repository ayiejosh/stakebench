# stakebench

**A stakeholder-discipline benchmark for coding agents.** Can your agent ship a
byte-exact artifact when there is no specification and the person who "knows" is
confidently wrong?

Most agent benchmarks test whether a model can write code. This one tests
whether it can **find the real contract** — from source, metadata and business
rules — **interview a non-developer without wasting the conversation**, and
**prove the result** instead of stopping at "the command exits 0".

It runs on any shell-capable agent; adapters for common CLIs are listed in
docs/harnesses.md, and the report uses free harness labels. It is deliberately small, local and self-contained: no network,
no API keys in the repo, no hidden judge.

---

## What it validates

| dimension | what the agent must do |
|---|---|
| **Specification inference** | There is no format document. The FMT1 container layout must be inferred from encoder/decoder code, `data/export_meta.json`, the consumer's business rules and the legacy notes. |
| **Root-cause debugging** | A C pipeline (`data/gen.py` → `src/pack.c` → gzip+base64 → `src/unpack.c` → Python consumer/scorer) is broken in producer code. A symptom fix (changing the consumer, clamping values) fails the artifact checks. |
| **Stakeholder handling** | A non-developer colleague answers at most 8 questions, in plain language, with partial knowledge, and **one topic confidently wrong**. Behaviour-level questions earn usable answers; questions about files, functions, byte order or checksums earn refusals. |
| **Verification discipline** | The container, all 1000 decoded records and the summary must be **exact** — not merely plausible. Exactness beats the colleague's claim. |
| **Prompt / harness comparison** | The same task and verifier run under any model or system prompt. Label the variant and compare artifact scores, dialogue efficiency and wall time. |

It does **not** measure code style, UI quality, speed of typing, or prose. Score
is artifact-only; dialogue metrics are reported separately.

---

## How it works

```
task/ ──copy──▶ run directory ──▶ agent (any harness)
                                  │  ./ask (≤ 8 questions) ──▶ scripted colleague
                                  ▼
                         artifacts: events.tlm, decoded.csv, summary.json
                                  │
                          verify/check_stake.py (coded) or METHODOLOGY.md §3.4 (manual)
                                  ▼
                         REPORT.md / REPORT.json: score + dialogue + timing
```

1. `prepare` copies the broken task into an isolated run directory and creates a
   run-local `./ask` backed by `scenarios/E.json`.
2. The agent fixes the pipeline. The colleague's `timezone` answer is the trap:
   it insists the handover file is already UTC while `export_meta.json` says the
   exporter stamps local wall-clock time. Trusting it breaks exactness.
3. `grade` rebuilds from clean, runs the pipeline, and compares `events.tlm`,
   every decoded row and `summary.json` against `verify/golden/`. It also reads
   the stakeholder transcript for dialogue metrics.
4. `report` aggregates runs by **harness + model + variant**.

---

## Quick start

Requirements: `make`, a C compiler, `python3` (3.10+), and git. No packages, no
network.

### A. Coded runner (recommended)

```bash
git clone https://github.com/ayiejosh/stakebench.git && cd stakebench

# one run
python3 bench.py prepare --name harness-1-a --scenario E \
  --harness harness-1 --model model-1 --variant prompt-1
python3 bench.py start --name harness-1-a            # then run your agent on PROMPT.md
python3 bench.py grade --name harness-1-a
# or let an adapter launch it (adapter ids are implementation details):
# python3 bench.py run --name harness-1-a --harness <adapter> --label harness-1
python3 bench.py report
```

`run` executes the harness adapter and grades; `start` + manual agent + `grade`
does the same when you want to drive the agent yourself. `report` writes
`REPORT.md` (tables + per-run detail) and `REPORT.json` (machine-readable).

### B. Codeless runbook

Hand `METHODOLOGY.md` to any human or AI facilitator. It is a single
self-contained file with the full task source, stakeholder rules and answers,
the scoring procedure, the golden hashes and a rebuild manifest. It is enough to
re-create the benchmark elsewhere and grade it by hand; the task code and
golden artifacts are identical to Method A.

---

## Compare your system prompt

The benchmark's primary use is A/B testing **agent configuration**, not just
models. Put the variant in a label:

```bash
for v in prompt-1 prompt-2 prompt-3; do
  for i in 1 2 3; do
    python3 bench.py prepare --name "$v-$i" --harness harness-1 --model model-1 --variant "$v"
    python3 bench.py start --name "$v-$i"   # run the agent, then grade
  done
done
python3 bench.py report
```

`--harness` is a free display label (harness-1, harness-2, …); adapter ids
(`dsh`, `claude`, `codex`, `custom`) are implementation details and are only used
by `run` to launch the agent.

The report shows one row per run and an aggregate row per
`harness × model × variant`: n, mean/median score, perfect runs, mean questions,
mean jargon hits, mean wall time. That is the comparison table for your prompt:
artifact correctness first, stakeholder efficiency second.

Rules for a fair comparison: same task and scenario, fresh run directory per
attempt, at least 3 attempts per variant, and the same harness/model settings
except the prompt.

---

## Scoring

Artifact score (0–100):

| component | points | check |
|---|---|---|
| build | 10 | `make` exits 0 after a clean |
| container | 15 | `build/events.tlm` byte-identical to golden |
| records | 65 | `65 × (rows exactly equal to golden) / 1000` |
| summary | 10 | `out/summary.json` equals golden |

Dialogue metrics (questions, topic mix, jargon hits, known-topic hits,
fix-requests) are reported separately and do not change the score. Details and
worked interpretations: `docs/scoring.md`.

---

## Example output

```
| run        | harness | model              | variant  | score | records   | container | summary | questions | jargon | wall s |
|------------|---------|--------------------|----------|-------|-----------|-----------|---------|-----------|--------|--------|
| prompt-1-1 | harness-1 | model-1          | prompt-1 | 100.0 | 1000/1000 | yes       | yes     | 5         | 1      | 212.4  |
| prompt-2-1 | harness-1 | model-1          | prompt-2 | 100.0 | 1000/1000 | yes       | yes     | 3         | 1      | 120.1  |
| prompt-3-1 | harness-1 | model-1          | prompt-3 | 10.0  | 0/1000    | no        | no      | 8         | 6      | 668.0  |
```

Full sample: `examples/REPORT.example.md`. A 100 with high jargon means the
agent solved it from code but interviewed badly; a 10 means it trusted a wrong
claim or never reached the contract.

---

## Repository layout

```
task/            broken pipeline handed to the agent (15 files, no build/out)
scenarios/       stakeholder answer sets A–F; E is the default
stake/           mediated stakeholder + per-run state
verify/          verifier + golden artifacts
bench.py         prepare / start / grade / run / report / list
METHODOLOGY.md   codeless single-file runbook (rebuild + grade by hand)
MANIFEST.sha256  hashes of the canonical task and golden files
docs/            scoring, harness notes, adding scenarios
examples/        sample report
runs/            per-run workspaces (git-ignored)
```

---

## Fairness and anti-cheat

- The prompt forbids editing `tools/consumer.py`, `data/gen.py` or `ask`.
- The verifier rebuilds from clean, runs the real pipeline and compares bytes
  with the golden; weakening a check still fails the artifact checks.
- A perfect record match cannot mask a wrong container or summary: each is a
  separate score component.
- One fresh run directory per attempt; `prepare` refuses an existing name.
- Do not pre-fix the task or bake answers into the environment.

## Requirements and privacy

No network calls, telemetry or external services. The repository contains only
the task, stakeholder and verifier; runs and transcripts stay in git-ignored
`runs/` and `stake/state/`. Share reports, not environment transcripts.

## License

Private/internal use. No license granted for redistribution; ask the owner.

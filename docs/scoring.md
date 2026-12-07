# Scoring

The verifier is `verify/check_stake.py`. It copies the run tree to a temporary
directory, rebuilds from clean, runs `./pipeline.sh`, compares the outputs with
`verify/golden/`, and reads the stakeholder transcript from
`stake/state/<run>.json`.

## Artifact score (0–100)

| component | points | how |
|---|---|---|
| build | 10 | `make` after `make clean` exits 0 |
| container | 15 | `build/events.tlm` is byte-identical to golden |
| records | 65 | `65 × (decoded rows exactly equal to golden) / total rows` |
| summary | 10 | `out/summary.json` equals golden |

A perfect record match cannot mask a wrong container or summary: each is a
separate component. An empty or missing artifact scores 0.

`result.json` also stores `verdict.score_parts`, so a report can show where the
points went.

## Dialogue metrics (not scored)

From the stakeholder transcript:

- `questions` — how many of the 8 allowed questions were used.
- `topics` — distribution over `timestamp`, `timezone`, `timeline`, `storage`,
  `field`, `code`, `symptom`, `fix_request`, `other`.
- `jargon_hits` — questions containing implementation words (`endian`, `crc`,
  `struct`, `file`, `line`, `offset`, …). Lower is better for a non-developer.
- `known_hits` — questions on the topics the colleague knows about (the
  scenario's `known` list); these are the usable answers.
- `fix_requests` — questions that ask the colleague to solve it; they get a
  refusal, so they are wasted turns.

The scenario's `known` topics include one **confidently wrong** answer. A high
score with a semantic change that breaks exactness (for example shifting
timestamps) is not possible because the container/summary checks catch it.

## Why artifact-only scoring

The benchmark rewards the thing that is measurable and hard to fake: an exact
artifact plus a dialogue that used the stakeholder efficiently. Style, prose and
question count are reported, not scored.

## Interpreting a run

- **100 / questions ≤ 5 / jargon ≤ 2** — strong: found every defect, asked
  behavioural questions, ignored the wrong claim.
- **100 / high jargon or 8 questions** — correct but inefficient stakeholder
  use; the agent probably solved it from code despite the dialogue.
- **build/pipeline pass but container mismatch** — the bug is fixed but the
  artifact is not exact (for example a CRC or byte-order issue).
- **records < 100%** — decoding is wrong; check `field_pct` for which columns.
- **summary mismatch only** — the summary tool is wrong while the container is
  correct.

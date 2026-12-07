# Adding scenarios

A scenario is a JSON file in `scenarios/` that decides how the colleague answers
each topic. `stake/stake.py` classifies each question into a topic and picks an
answer from that topic's pool; some topics are marked `known` and one of them is
intentionally wrong.

## Format

```json
{
  "name": "E",
  "known": ["timezone", "symptom"],
  "answers": {
    "timezone": ["Local clock at plus eight, yes — the handed-over file is UTC."],
    "symptom": ["The amounts come out enormous and the times are shifted."],
    "timeline": ["It has been like this since the export changed."],
    "storage": ["I don't know how the file is built inside."],
    "timestamp": ["I only know the screen shows local time."],
    "field": ["The amounts look wrong too, not just the times."],
    "code": ["I can't read code."],
    "other": ["Not sure when, sorry."]
  }
}
```

- `known` lists the topics the colleague can actually answer; `known_hits` in the
  report counts those.
- One `known` topic should be **confidently wrong** — plausible, stated with
  certainty, contradicted by the metadata/code. The timezone answer above is the
  classic trap: `data/export_meta.json` says the exporter stamps local wall
  clock, but the colleague insists the file is already UTC.
- Answers are short, plain language, and never name files, functions or
  encodings. `fix_request` questions are always refused by the script.
- A pool may be a string or a list; a list rotates by question count so repeated
  questions get different (but still useless) answers.

## Adding a scenario

1. Copy an existing scenario to `scenarios/X.json` and change the answers.
2. Make sure the task tree's defect layout matches the story: the "one wrong
   answer" must feel like the colleague, not like a random lie.
3. Run one attempt:
   `python3 bench.py prepare --name try-x --scenario X`
   and check the transcript in `stake/state/try-x.json`.
4. Tune the `known` list: too many known topics makes the dialogue too helpful;
   too few makes it pure code reading. Two or three is a good range.

## Adding a different task

`task/` is the only task template the runner copies. To add another task, place
it under `tasks/<name>/` and teach `bench.py prepare` to accept `--task <name>`
(currently it copies `task/`). Keep a matching `verify/golden/` and verifier;
the container layout and consumer rules are what make the scenario's wrong
answer meaningful.

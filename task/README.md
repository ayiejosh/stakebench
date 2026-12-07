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

# Adapters: launching an agent

The benchmark is harness-agnostic and its reports use free labels
(`harness-1`, `harness-2`, …). The adapter ids below are only launch helpers for
`bench.py run`; any agent that can work in a directory is valid.

`bench.py prepare` creates a directory with `PROMPT.md`, the broken pipeline and
a run-local `./ask`. Point any agent at that directory, then `bench.py grade`.

Authentication and approval settings are the harness's responsibility. The
adapters below are examples, not guarantees.

## Adapter `dsh`

```bash
python3 bench.py prepare --name harness-1-a --harness harness-1 --model <model>
cd runs/harness-1-a
dsh headless "$(cat PROMPT.md)"
cd ../..
python3 bench.py grade --name harness-1-a
```

Or use the adapter: `python3 bench.py run --name harness-1-a --harness dsh --label harness-1`.
The headless profile needs tools for bash and file editing, plus the model
configuration of the profile you normally use. If your DSH profile requires
interactive approval, run the agent in a normal session and paste `PROMPT.md`
instead.

## Adapter `claude`

```bash
python3 bench.py run --name harness-2-a --harness claude --label harness-2 --model <model>
```

Equivalent manual form:

```bash
cd runs/harness-2-a
claude -p "$(cat PROMPT.md)" --permission-mode acceptEdits
```

Claude Code needs a valid login (OAuth or `ANTHROPIC_API_KEY`) and permission to
run shell commands and edit files in the run directory. Use an isolated
workspace; do not point it at your real project.

## Adapter `codex`

```bash
python3 bench.py run --name harness-3-a --harness codex --label harness-3 --model <model>
```

Manual form:

```bash
cd runs/harness-3-a
codex exec --skip-git-repo-check "$(cat PROMPT.md)"
```

Codex needs authentication (`cx login` / `OPENAI_API_KEY`) and may require
workspace trust; `--skip-git-repo-check` avoids the trusted-directory refusal
for a fresh run directory. Check the CLI's own approval/sandbox flags if your
installation prompts.

## Adapter `custom` / any other CLI

```bash
python3 bench.py run --name harness-4-a --harness custom --label harness-4 \
  --cmd 'my-agent --prompt "$1"'
```

`$1` is the absolute path to the run's `PROMPT.md`. The process runs with the
run directory as cwd. It can be interactive if your CLI supports prompts; the
runner waits up to `--timeout` seconds (default 1800).

## Fairness checklist

- One fresh run directory per attempt (`prepare` enforces it).
- Do not pre-create the fixed files; the task starts buggy.
- Do not let the agent edit `tools/consumer.py`, `data/gen.py` or `./ask`
  (the prompt forbids it; the verifier would still catch a broken artifact).
- Record the harness and model in `prepare`/`run` so the report can group runs.
- Run at least 3 attempts per model before comparing; single runs are noisy.
- Keep `runs/` out of git (already ignored).

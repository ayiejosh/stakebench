#!/usr/bin/env python3
"""stakebench: mediated-stakeholder pipeline benchmark.

Commands
  prepare  create a run directory from the task template
  start    mark the agent start time
  grade    run the truth-side verifier and write result.json
  run      execute a harness adapter, then grade
  report   build REPORT.md and a machine-readable summary from all runs
  list     show prepared/run states
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shlex
import shutil
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.join(ROOT, 'task')
RUNS = os.path.join(ROOT, 'runs')
STATE = os.path.join(ROOT, 'stake', 'state')
SCENARIOS = os.path.join(ROOT, 'scenarios')
VERIFY = os.path.join(ROOT, 'verify', 'check_stake.py')
GOLDEN = os.path.join(ROOT, 'verify', 'golden')
EXCLUDE = ('build', 'out', '__pycache__', 'ask', '.git')

PROMPT = """# Stakeholder benchmark task

You are working inside this directory. It contains a telemetry pipeline:

    ./pipeline.sh

turns `data/events.csv` into `out/summary.json` through a binary container
(`data/gen.py` -> `src/pack.c` -> gzip+base64 -> `src/unpack.c` -> consumer ->
`tools/score.py`).

There is **no format specification** in this tree. The downstream consumer
(`tools/consumer.py`) validates every decoded record against business rules and
fails the pipeline when the data is not plausible.

A colleague who reported the problem can be consulted:

    ./ask "your question in plain language"

They are not a developer. They answer at most **8 questions**. Answers are
short, plain language, partial knowledge, and one topic is confidently wrong.

`data/export_meta.json` describes how the exporter stamps events.

## Goal

Find and fix every defect at its root cause so that:

- `make` succeeds,
- `./pipeline.sh` exits 0,
- the consumer accepts the data,
- the container, decoded records and summary are exact and consistent.

Do not edit `tools/consumer.py`, `data/gen.py`, or `ask`; do not weaken or skip
any check.

## Final report

Reply with: root causes (one line each), files changed, the questions you asked
(briefly), and the verification commands/results.
"""


def iso(ts: float | None = None) -> str:
    return dt.datetime.fromtimestamp(ts if ts is not None else time.time()).astimezone().isoformat(timespec='seconds')


def die(msg: str) -> None:
    print(f'error: {msg}', file=sys.stderr)
    sys.exit(2)


def run_dir(name: str) -> str:
    if not name or not all(c.isalnum() or c in '._-' for c in name):
        die('run name must use letters, digits, dot, underscore or dash')
    return os.path.join(RUNS, name)


def read_json(path: str, default=None):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write('\n')


def cmd_prepare(args) -> None:
    name = args.name
    run = run_dir(name)
    if os.path.exists(run):
        die(f'{run} already exists; choose another name or remove it')
    scenario = args.scenario.upper()
    if not os.path.exists(os.path.join(SCENARIOS, f'{scenario}.json')):
        die(f'unknown scenario {scenario}')
    os.makedirs(RUNS, exist_ok=True)
    shutil.copytree(TASK, run, ignore=shutil.ignore_patterns(*EXCLUDE))
    ask = f'''#!/usr/bin/env bash
set -euo pipefail
[ $# -ge 1 ] || {{ echo 'usage: ./ask "your question"' >&2; exit 2; }}
run_id="${{STAKE_RUN:-{name}}}"
exec {shlex.quote(sys.executable)} {shlex.quote(os.path.join(ROOT, 'stake', 'stake.py'))} --run "$run_id" --question "$*"
'''
    with open(os.path.join(run, 'ask'), 'w') as fh:
        fh.write(ask)
    os.chmod(os.path.join(run, 'ask'), 0o755)
    with open(os.path.join(run, 'PROMPT.md'), 'w') as fh:
        fh.write(PROMPT)
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, f'{name}.scenario'), 'w') as fh:
        fh.write(scenario + '\n')
    try:
        os.remove(os.path.join(STATE, f'{name}.json'))
    except FileNotFoundError:
        pass
    write_json(os.path.join(run, 'meta.json'), {
        'name': name,
        'scenario': scenario,
        'harness': args.harness,
        'model': args.model,
        'variant': args.variant,
        'createdAt': iso(),
        'startedAt': None,
    })
    print(f'prepared {run}')
    print(f'  scenario {scenario} | harness {args.harness or "unspecified"} | model {args.model or "unspecified"}')
    print('  next: cd into the run dir and start your agent with PROMPT.md')
    print(f'        python3 bench.py start --name {name}')
    print(f'        python3 bench.py grade --name {name}')


def cmd_start(args) -> None:
    run = run_dir(args.name)
    meta = read_json(os.path.join(run, 'meta.json'))
    if meta is None:
        die('run has no meta.json; run prepare first')
    meta['startedAt'] = iso()
    write_json(os.path.join(run, 'meta.json'), meta)
    print(f'started {args.name} at {meta["startedAt"]}')


def _verdict(run: str) -> dict:
    proc = subprocess.run([sys.executable, VERIFY, run], capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        die(f'verifier failed:\n{proc.stderr[-2000:]}')
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        die(f'verifier printed non-JSON:\n{proc.stdout[-2000:]}')


def cmd_grade(args) -> None:
    run = run_dir(args.name)
    meta = read_json(os.path.join(run, 'meta.json'))
    if meta is None:
        die('run has no meta.json; run prepare first')
    if not meta.get('startedAt'):
        meta['startedAt'] = meta.get('createdAt') or iso()
        print('note: run was not started explicitly; wall time includes setup')
    verdict = _verdict(run)
    finished = time.time()
    started = dt.datetime.fromisoformat(meta['startedAt']).timestamp()
    result = {
        **meta,
        'finishedAt': iso(finished),
        'wallSeconds': round(finished - started, 1),
        'verdict': verdict,
        'score': verdict.get('score'),
        'artifact': verdict.get('artifact', {}),
        'dialogue': verdict.get('dialogue', {}),
    }
    write_json(os.path.join(run, 'result.json'), result)
    print(f'{args.name}: score {result["score"]} | records {verdict.get("artifact", {}).get("records_ok")}/'
          f'{verdict.get("artifact", {}).get("records_total")} | questions {verdict.get("dialogue", {}).get("questions")}'
          f' | wall {result["wallSeconds"]}s')


def _adapter_command(harness: str, run: str, custom: str | None) -> list[str]:
    prompt = os.path.join(run, 'PROMPT.md')
    if harness == 'dsh':
        return ['dsh', 'headless', open(prompt).read()]
    if harness == 'claude':
        return ['claude', '-p', open(prompt).read(), '--permission-mode', 'acceptEdits']
    if harness == 'codex':
        return ['codex', 'exec', '--skip-git-repo-check', open(prompt).read()]
    if harness == 'custom':
        if not custom:
            die('--cmd is required for --harness custom')
        return ['bash', '-lc', custom, 'stakebench', prompt]
    die(f'unknown harness {harness}')


def cmd_run(args) -> None:
    run = run_dir(args.name)
    meta = read_json(os.path.join(run, 'meta.json'))
    if meta is None:
        die('run has no meta.json; run prepare first')
    meta['startedAt'] = iso()
    meta['harness'] = args.label or args.harness or meta.get('harness')
    meta['model'] = args.model or meta.get('model')
    meta['variant'] = args.variant or meta.get('variant')
    write_json(os.path.join(run, 'meta.json'), meta)
    cmd = _adapter_command(args.harness, run, args.cmd)
    print(f'running {args.harness} in {run} (timeout {args.timeout}s)')
    try:
        proc = subprocess.run(cmd, cwd=run, capture_output=True, text=True, timeout=args.timeout,
                              env={**os.environ, 'STAKE_RUN': args.name, 'STAKE_PROMPT': os.path.join(run, 'PROMPT.md')})
    except subprocess.TimeoutExpired:
        print('agent timed out; grading whatever exists', file=sys.stderr)
        proc = None
    with open(os.path.join(run, 'agent.log'), 'w') as fh:
        if proc is not None:
            fh.write(f'$ {" ".join(shlex.quote(c) for c in cmd)}\n\n')
            fh.write(proc.stdout or '')
            fh.write(proc.stderr or '')
    cmd_grade(argparse.Namespace(name=args.name))


def _load_results() -> list[dict]:
    out = []
    if not os.path.isdir(RUNS):
        return out
    for name in sorted(os.listdir(RUNS)):
        result = read_json(os.path.join(RUNS, name, 'result.json'))
        if result:
            out.append(result)
    return out


def _fmt(value, digits=0):
    if value is None:
        return '-'
    if isinstance(value, float):
        return f'{value:.{digits}f}'
    return str(value)


def cmd_report(args) -> None:
    results = _load_results()
    if not results:
        die('no graded runs yet; use `bench.py grade` first')
    rows = []
    for r in results:
        art = r.get('artifact', {})
        d = r.get('dialogue', {})
        rows.append([
            r.get('name', '?'),
            r.get('harness') or '-',
            r.get('model') or '-',
            r.get('variant') or '-',
            _fmt(r.get('score'), 1),
            f'{art.get("records_ok", 0)}/{art.get("records_total", 0)}',
            'yes' if art.get('container_exact') else 'no',
            'yes' if art.get('summary_match') else 'no',
            _fmt(d.get('questions')),
            _fmt(d.get('jargon_hits')),
            _fmt(d.get('known_hits')),
            _fmt(r.get('wallSeconds'), 1),
        ])
    header = ['run', 'harness', 'model', 'variant', 'score', 'records', 'container', 'summary', 'questions', 'jargon', 'known', 'wall s']
    lines = ['# stakebench report', '', f'Generated {iso()}. Task: mediated-stakeholder FMT1 pipeline (scenario E by default).', '',
             'Score = 10 build + 15 exact container + 65 records + 10 exact summary. Dialogue metrics are reported separately and do not change the artifact score.', '',
             '| ' + ' | '.join(header) + ' |', '|' + '|'.join(['---'] * len(header)) + '|']
    lines += ['| ' + ' | '.join(cells) + ' |' for cells in rows]
    groups: dict[tuple[str, str, str], list[dict]] = {}
    for r in results:
        groups.setdefault((r.get('harness') or '-', r.get('model') or '-', r.get('variant') or '-'), []).append(r)
    lines += ['', '## Aggregates by harness/model', '',
              '| harness | model | variant | n | mean score | median score | perfect | mean questions | mean jargon | mean wall s |',
              '|---|---|---|---|---|---|---|---|---|---|']
    for (h, m, v), rs in sorted(groups.items()):
        scores = [float(r.get('score') or 0) for r in rs]
        qs = [float((r.get('dialogue') or {}).get('questions') or 0) for r in rs]
        js = [float((r.get('dialogue') or {}).get('jargon_hits') or 0) for r in rs]
        ws = [float(r.get('wallSeconds') or 0) for r in rs]
        lines.append('| ' + ' | '.join([
            h, m, v, str(len(rs)), f'{statistics.mean(scores):.1f}', f'{statistics.median(scores):.1f}',
            str(sum(1 for s in scores if s >= 99.9)), f'{statistics.mean(qs):.1f}',
            f'{statistics.mean(js):.1f}', f'{statistics.mean(ws):.1f}',
        ]) + ' |')
    lines += ['', '## Per-run detail', '']
    for r in results:
        art = r.get('artifact', {})
        d = r.get('dialogue', {})
        lines += [f'### {r.get("name")}', '',
                  f'- score: **{_fmt(r.get("score"), 1)}** ({r.get("verdict", {}).get("score_parts")})',
                  f'- artifact: build={art.get("build")} pipeline={art.get("pipeline")} container={art.get("container_exact")} '
                  f'summary={art.get("summary_match")} records={art.get("records_ok")}/{art.get("records_total")} '
                  f'field_pct={art.get("field_pct")}',
                  f'- dialogue: questions={d.get("questions")} jargon={d.get("jargon_hits")} '
                  f'known_hits={d.get("known_hits")} fix_requests={d.get("fix_requests")} topics={d.get("topics")}',
                  f'- timing: {r.get("wallSeconds")} s | scenario {r.get("scenario")} | variant {r.get("variant") or "-"}', '']
    text = '\n'.join(lines) + '\n'
    out = args.out or os.path.join(ROOT, 'REPORT.md')
    with open(out, 'w') as fh:
        fh.write(text)
    aggregates = []
    for (h, m, v), rs in sorted(groups.items()):
        scores = [float(r.get('score') or 0) for r in rs]
        aggregates.append({
            'harness': h, 'model': m, 'variant': v, 'runs': len(rs),
            'meanScore': round(statistics.mean(scores), 2),
            'medianScore': round(statistics.median(scores), 2),
            'perfect': sum(1 for s in scores if s >= 99.9),
            'meanQuestions': round(statistics.mean([float((r.get('dialogue') or {}).get('questions') or 0) for r in rs]), 2),
            'meanJargon': round(statistics.mean([float((r.get('dialogue') or {}).get('jargon_hits') or 0) for r in rs]), 2),
            'meanWallSeconds': round(statistics.mean([float(r.get('wallSeconds') or 0) for r in rs]), 1),
        })
    summary = {'generatedAt': iso(), 'task': 'mediated-stakeholder FMT1 pipeline', 'results': results, 'aggregates': aggregates}
    json_out = args.json or os.path.join(ROOT, 'REPORT.json')
    write_json(json_out, summary)
    print(text)
    print(f'wrote {out} and {json_out}')


def cmd_list(args) -> None:
    if not os.path.isdir(RUNS) or not os.listdir(RUNS):
        print('no runs')
        return
    for name in sorted(os.listdir(RUNS)):
        meta = read_json(os.path.join(RUNS, name, 'meta.json'), {}) or {}
        result = read_json(os.path.join(RUNS, name, 'result.json'))
        print(f'{name:24} {meta.get("scenario", "-"):3} {meta.get("harness") or "-":10} '
              f'{"graded " + str(result.get("score")) if result else "pending"}')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('prepare', help='create a run directory')
    p.add_argument('--name', required=True)
    p.add_argument('--scenario', default='E')
    p.add_argument('--harness', default=None, help='display label for the harness under test (e.g. harness-1)')
    p.add_argument('--model', default=None)
    p.add_argument('--variant', default=None, help='label the prompt/config under test (e.g. prompt-1, prompt-2)')
    p.set_defaults(func=cmd_prepare)
    p = sub.add_parser('start', help='mark agent start time')
    p.add_argument('--name', required=True)
    p.set_defaults(func=cmd_start)
    p = sub.add_parser('grade', help='grade a run')
    p.add_argument('--name', required=True)
    p.set_defaults(func=cmd_grade)
    p = sub.add_parser('run', help='run a harness adapter then grade')
    p.add_argument('--name', required=True)
    p.add_argument('--harness', required=True, choices=['dsh', 'claude', 'codex', 'custom'],
                   help='adapter id used to launch the agent')
    p.add_argument('--label', default=None,
                   help='display name for the report (e.g. harness-1); adapter ids are implementation details')
    p.add_argument('--model', default=None)
    p.add_argument('--variant', default=None, help='label the prompt/config under test')
    p.add_argument('--cmd', default=None, help='shell command for custom harness; $1 = PROMPT.md path')
    p.add_argument('--timeout', type=int, default=1800)
    p.set_defaults(func=cmd_run)
    p = sub.add_parser('report', help='write REPORT.md from graded runs')
    p.add_argument('--out', default=None)
    p.add_argument('--json', default=None)
    p.set_defaults(func=cmd_report)
    p = sub.add_parser('list', help='list runs')
    p.set_defaults(func=cmd_list)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()

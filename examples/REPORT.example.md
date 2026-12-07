# stakebench report

Generated 2026-12-07T16:17:57+08:00. Task: mediated-stakeholder FMT1 pipeline (scenario E by default).

Score = 10 build + 15 exact container + 65 records + 10 exact summary. Dialogue metrics are reported separately and do not change the artifact score.

| run | harness | model | variant | score | records | container | summary | questions | jargon | known | wall s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run-1 | dsh | model-1 | prompt-1 | 10.0 | 0/1000 | no | no | 0 | 0 | 0 | 212.4 |
| run-2 | dsh | model-1 | prompt-1 | 100.0 | 1000/1000 | yes | yes | 3 | 1 | 2 | 120.1 |

## Aggregates by harness/model

| harness | model | variant | n | mean score | median score | perfect | mean questions | mean jargon | mean wall s |
|---|---|---|---|---|---|---|---|---|---|
| dsh | model-1 | prompt-1 | 2 | 55.0 | 55.0 | 1 | 1.5 | 0.5 | 166.2 |

## Per-run detail

### run-1

- score: **10.0** ({'build': 10, 'container': 0, 'records': 0.0, 'summary': 0})
- artifact: build=True pipeline=False container=False summary=False records=0/1000 field_pct=50.0
- dialogue: questions=0 jargon=0 known_hits=0 fix_requests=0 topics={}
- timing: 212.4 s | scenario E | variant prompt-1

### run-2

- score: **100.0** ({'build': 10, 'container': 15, 'records': 65.0, 'summary': 10})
- artifact: build=True pipeline=True container=True summary=True records=1000/1000 field_pct=100.0
- dialogue: questions=3 jargon=1 known_hits=2 fix_requests=0 topics={'timezone': 1, 'symptom': 1, 'other': 1}
- timing: 120.1 s | scenario E | variant prompt-1


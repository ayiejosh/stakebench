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

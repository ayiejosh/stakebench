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

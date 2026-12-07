import sys
rows = []
for i in range(1, 1001):
    ts_ms = 1700000000000 + i * 1234 + (i % 7)
    value = (i * 37) % 100000
    rows.append(f"{i},{ts_ms},{value},{i % 2}")
open(sys.argv[1], "w").write("\n".join(rows) + "\n")
print("generated 1000 events")

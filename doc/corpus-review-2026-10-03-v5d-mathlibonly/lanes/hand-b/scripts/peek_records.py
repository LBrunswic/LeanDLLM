"""Print the keys (and one example) of each record kind in one module's text records."""
import json, sys
REL = "/data/scmd/scratch/v5d/ml-review/release"
mod = sys.argv[1]
seen = {}
n = 0
with open(f"{REL}/text/modules/{mod}.jsonl", encoding="utf-8") as fh:
    for line in fh:
        o = json.loads(line)
        n += 1
        t = o["t"]
        if t not in seen:
            seen[t] = o
for t, o in seen.items():
    s = json.dumps(o, ensure_ascii=False)
    print(t, sorted(o.keys()), s[:600])
print("records", n)

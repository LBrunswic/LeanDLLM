"""Print the raw text/rows.jsonl record(s) for given row numbers (streamed; nothing else kept)."""
import json, sys
want = set(int(x) for x in sys.argv[1:])
with open("/data/scmd/scratch/v5d/ml-review/release/text/rows.jsonl") as f:
    for i, line in enumerate(f):
        if i in want:
            print(i, line.strip()[:3000])
            want.discard(i)
            if not want:
                break

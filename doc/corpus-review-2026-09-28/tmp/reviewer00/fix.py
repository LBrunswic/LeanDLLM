"""Apply a python patch function to one row's object in results/batch_00.jsonl (reviewer00)."""
import json, sys, os
OUT = "/data/scmd/scratch/v5c-review/results/batch_00.jsonl"
row = int(sys.argv[1]); code = sys.stdin.read()
lines = [json.loads(l) for l in open(OUT) if l.strip()]
for o in lines:
    if o["row"] == row:
        exec(code, {"o": o})
tmp = OUT + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    for o in lines:
        fh.write(json.dumps(o, ensure_ascii=False) + "\n")
os.replace(tmp, OUT)
print("patched", row)

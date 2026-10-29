"""Patch one already-written row of batch_08.jsonl: `patch.py <row>` with a JSON object on stdin whose
keys are dotted paths (e.g. "checks.C5") and whose values replace them. Rewrites the file in place."""
import json
import sys

OUT = "/data/scmd/scratch/v5c-review/results/batch_08.jsonl"
row = int(sys.argv[1])
upd = json.loads(sys.stdin.read())
lines = [json.loads(l) for l in open(OUT, encoding="utf-8") if l.strip()]
hit = 0
for o in lines:
    if o["row"] != row:
        continue
    hit += 1
    for path, val in upd.items():
        cur = o
        keys = path.split(".")
        for k in keys[:-1]:
            cur = cur[k]
        cur[keys[-1]] = val
assert hit == 1, f"row {row} found {hit} times"
with open(OUT, "w", encoding="utf-8") as fh:
    for o in lines:
        fh.write(json.dumps(o, ensure_ascii=False) + "\n")
print("patched", row, list(upd))

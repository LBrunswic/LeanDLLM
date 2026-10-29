"""Replace one row's line in results/batch_09.jsonl with res/<row>.json (same validation as append)."""
import json, sys
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5c-review/results/batch_09.jsonl")
d = json.loads(Path(sys.argv[1]).read_text())
lines = [l for l in OUT.read_text().splitlines() if l.strip()]
out, hit = [], 0
for l in lines:
    if json.loads(l)["row"] == d["row"]:
        out.append(json.dumps(d, ensure_ascii=False)); hit += 1
    else:
        out.append(l)
assert hit == 1, hit
OUT.write_text("\n".join(out) + "\n")
print("replaced", d["row"])

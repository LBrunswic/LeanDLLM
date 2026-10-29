"""Append one reviewer09 result (a JSON file) to results/batch_09.jsonl after validating keys."""
import json, sys
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5c-review/results/batch_09.jsonl")
REQ = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
       "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
       "what_it_teaches", "summary"]
d = json.loads(Path(sys.argv[1]).read_text())
missing = [k for k in REQ if k not in d]
assert not missing, missing
assert d["verdict"] in ("good", "usable_with_defects", "unusable")
assert d["severity"] in ("none", "minor", "major", "blocker")
for c in [f"C{i}" for i in range(1, 11)]:
    assert c in d["checks"], c
    assert d["checks"][c]["status"] in ("ok", "defect", "n/a", "unsure"), (c, d["checks"][c])
for x in d["defects"]:
    assert set(x) >= {"code", "stream", "evidence", "note"}, x
done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        if line.strip():
            done.add(json.loads(line)["row"])
assert d["row"] not in done, f"row {d['row']} already appended"
with OUT.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps(d, ensure_ascii=False) + "\n")
print("appended", d["row"], d["verdict"], d["severity"])

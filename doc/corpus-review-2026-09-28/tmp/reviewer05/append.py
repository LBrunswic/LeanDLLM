"""Append one reviewed row (a JSON object on stdin) to results/batch_05.jsonl, after validating shape."""
import json, sys

OUT = "/data/scmd/scratch/v5c-review/results/batch_05.jsonl"
obj = json.loads(sys.stdin.read())
need = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]
missing = [k for k in need if k not in obj]
assert not missing, missing
assert obj["verdict"] in ("good", "usable_with_defects", "unusable"), obj["verdict"]
assert obj["severity"] in ("none", "minor", "major", "blocker"), obj["severity"]
for c in [f"C{i}" for i in range(1, 11)]:
    assert c in obj["checks"], c
    assert obj["checks"][c].get("status") in ("ok", "defect", "n/a", "unsure"), (c, obj["checks"][c])
for d in obj["defects"]:
    assert d.get("evidence"), d
    assert set(d) >= {"code", "stream", "evidence", "note"}, d
c6 = obj["checks"]["C6"]
assert "slots_checked" in c6 and "slot_spelled_constants" in c6
done = set()
try:
    for line in open(OUT):
        done.add(json.loads(line)["row"])
except FileNotFoundError:
    pass
assert obj["row"] not in done, f"row {obj['row']} already written"
with open(OUT, "a") as fh:
    fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
print("appended row", obj["row"], "->", len(done) + 1, "rows")

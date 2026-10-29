"""Append one review JSON object (read from stdin) to batch_06.jsonl after validating its shape."""
import json, sys
OUT = "/data/scmd/scratch/v5c-review/results/batch_06.jsonl"
obj = json.loads(sys.stdin.read())
need = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]
missing = [k for k in need if k not in obj]
assert not missing, missing
assert obj["verdict"] in ("good", "usable_with_defects", "unusable")
assert obj["severity"] in ("none", "minor", "major", "blocker")
for k in [f"C{n}" for n in range(1, 11)]:
    assert k in obj["checks"] and obj["checks"][k]["status"] in ("ok", "defect", "n/a", "unsure"), k
for dft in obj["defects"]:
    assert dft.get("evidence"), dft
with open(OUT, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
print("appended row", obj["row"])

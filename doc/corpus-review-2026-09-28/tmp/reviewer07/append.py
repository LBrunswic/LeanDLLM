"""Validate one reviewer-07 row result (JSON file) and append it to results/batch_07.jsonl.

Usage: python append.py <row_json_file>
Refuses a duplicate row id, a missing key, or a status outside the brief's vocabulary.
"""
import json
import sys
from pathlib import Path

OUT = Path("/data/scmd/scratch/v5c-review/results/batch_07.jsonl")
CODES = {"T-SELFNAME", "T-KEYWORD", "T-PROOFTEXT", "T-COMMENT", "T-TRUNC", "T-OTHER", "P-MISMATCH",
         "P-TRUNC", "P-COMMENT", "PTR-WRONG", "PTR-ON-LOCAL", "PTR-SPLIT", "PTR-MISSED",
         "SPELL-CONST", "SPELL-FIELD", "BASE-MISSING", "BASE-UNUSED", "SLOT-TRUNC", "SLOT-BODY",
         "SLOT-PROOF", "SLOT-COMMENT", "SLOT-WRONGDECL", "SLOT-SPELLED", "SLOT-ARTEFACT",
         "CONCEPT-BY-NAME", "VAL-DEGENERATE", "VAL-BOILERPLATE", "VAL-LEAK", "VAL-RESTATES",
         "DOSSIER-ERROR", "OTHER"}
KEYS = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]

r = json.loads(Path(sys.argv[1]).read_text())
missing = [k for k in KEYS if k not in r]
assert not missing, missing
assert r["verdict"] in ("good", "usable_with_defects", "unusable"), r["verdict"]
assert r["severity"] in ("none", "minor", "major", "blocker"), r["severity"]
for c in [f"C{i}" for i in range(1, 11)]:
    assert c in r["checks"], c
    assert r["checks"][c]["status"] in ("ok", "defect", "n/a", "unsure"), (c, r["checks"][c])
for c in ("slots_checked", "slot_spelled_constants"):
    assert isinstance(r["checks"]["C6"].get(c), int), c
for dfc in r["defects"]:
    assert dfc["code"] in CODES, dfc["code"]
    assert dfc.get("evidence"), dfc
    for k in ("code", "stream", "evidence", "note"):
        assert k in dfc, (k, dfc)
assert r["top_defect"].split(":")[0] in CODES or r["top_defect"] == "", r["top_defect"]
for s in r["spelled_constants"]:
    assert s["kind"] in ("plain", "field"), s
    for k in ("token", "constant", "stream", "kind"):
        assert k in s, (k, s)
done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        if line.strip():
            done.add(json.loads(line)["row"])
assert r["row"] not in done, f"row {r['row']} already appended"
with OUT.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print("appended row", r["row"], "total", len(done) + 1)

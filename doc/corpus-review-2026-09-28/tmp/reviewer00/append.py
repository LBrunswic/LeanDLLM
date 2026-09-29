"""Validate one review object (stdin, JSON) and append it to results/batch_00.jsonl. reviewer00."""
import json, sys
OUT = "/data/scmd/scratch/v5c-review/results/batch_00.jsonl"
o = json.loads(sys.stdin.read())
need = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]
miss = [k for k in need if k not in o]
assert not miss, miss
assert o["verdict"] in ("good", "usable_with_defects", "unusable"), o["verdict"]
assert o["severity"] in ("none", "minor", "major", "blocker"), o["severity"]
for c in [f"C{i}" for i in range(1, 11)]:
    assert c in o["checks"], c
    assert o["checks"][c]["status"] in ("ok", "defect", "n/a", "unsure"), (c, o["checks"][c])
assert "slots_checked" in o["checks"]["C6"] and "slot_spelled_constants" in o["checks"]["C6"]
codes = {"T-SELFNAME","T-KEYWORD","T-PROOFTEXT","T-COMMENT","T-TRUNC","T-OTHER","P-MISMATCH","P-TRUNC",
         "P-COMMENT","PTR-WRONG","PTR-ON-LOCAL","PTR-SPLIT","PTR-MISSED","SPELL-CONST","SPELL-FIELD",
         "BASE-MISSING","BASE-UNUSED","SLOT-TRUNC","SLOT-BODY","SLOT-PROOF","SLOT-COMMENT",
         "SLOT-WRONGDECL","SLOT-SPELLED","SLOT-ARTEFACT","CONCEPT-BY-NAME","VAL-DEGENERATE",
         "VAL-BOILERPLATE","VAL-LEAK","VAL-RESTATES","DOSSIER-ERROR","OTHER"}
for d in o["defects"]:
    assert d["code"] in codes, d["code"]
    assert d.get("evidence"), ("defect without evidence", d)
try:
    done = {json.loads(l)["row"] for l in open(OUT) if l.strip()}
except FileNotFoundError:
    done = set()
assert o["row"] not in done, f"row {o['row']} already appended"
with open(OUT, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(o, ensure_ascii=False) + "\n")
print("appended row", o["row"], "defects", len(o["defects"]), "verdict", o["verdict"], o["severity"])

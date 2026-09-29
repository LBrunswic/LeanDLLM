"""Validate one review object (JSON on stdin) and append it as ONE line to batch_08.jsonl."""
import json
import sys

OUT = "/data/scmd/scratch/v5c-review/results/batch_08.jsonl"
CHECKS = [f"C{i}" for i in range(1, 11)]
STATUS = {"ok", "defect", "n/a", "unsure"}
CODES = set("""T-SELFNAME T-KEYWORD T-PROOFTEXT T-COMMENT T-TRUNC T-OTHER P-MISMATCH P-TRUNC P-COMMENT
PTR-WRONG PTR-ON-LOCAL PTR-SPLIT PTR-MISSED SPELL-CONST SPELL-FIELD BASE-MISSING BASE-UNUSED
SLOT-TRUNC SLOT-BODY SLOT-PROOF SLOT-COMMENT SLOT-WRONGDECL SLOT-SPELLED SLOT-ARTEFACT
CONCEPT-BY-NAME VAL-DEGENERATE VAL-BOILERPLATE VAL-LEAK VAL-RESTATES DOSSIER-ERROR OTHER""".split())

o = json.loads(sys.stdin.read())
for k in ("row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
          "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
          "what_it_teaches", "summary"):
    assert k in o, f"missing key {k}"
assert o["verdict"] in {"good", "usable_with_defects", "unusable"}, o["verdict"]
assert o["severity"] in {"none", "minor", "major", "blocker"}, o["severity"]
for c in CHECKS:
    assert c in o["checks"], f"missing check {c}"
    assert o["checks"][c]["status"] in STATUS, (c, o["checks"][c]["status"])
assert "slots_checked" in o["checks"]["C6"] and "slot_spelled_constants" in o["checks"]["C6"]
for d in o["defects"]:
    assert d["code"] in CODES, d["code"]
    assert d.get("evidence"), f"defect without evidence: {d}"
if o["top_defect"]:
    assert o["top_defect"].split(":")[0].strip() in CODES, o["top_defect"]
for s in o["spelled_constants"]:
    assert s["kind"] in {"plain", "field"}, s
done = set()
try:
    with open(OUT, encoding="utf-8") as fh:
        done = {json.loads(l)["row"] for l in fh if l.strip()}
except FileNotFoundError:
    pass
assert o["row"] not in done, f"row {o['row']} already written"
with open(OUT, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(o, ensure_ascii=False) + "\n")
print("appended row", o["row"], "defects", len(o["defects"]))

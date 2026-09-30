"""Reviewer 03: validate one row's review JSON (tmp/reviewer03/row_<i>.json) and append it as one line
to results/batch_03.jsonl. Refuses a row already present, a missing key or a bad status."""
import json, sys
from pathlib import Path

OUT = Path("/data/scmd/scratch/v5c-review/results/batch_03.jsonl")
row = int(sys.argv[1])
d = json.loads(Path(f"/data/scmd/scratch/v5c-review/tmp/reviewer03/row_{row}.json").read_text())
KEYS = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]
missing = [k for k in KEYS if k not in d]
assert not missing, missing
assert d["row"] == row
assert d["verdict"] in ("good", "usable_with_defects", "unusable"), d["verdict"]
assert d["severity"] in ("none", "minor", "major", "blocker"), d["severity"]
for c in [f"C{i}" for i in range(1, 11)]:
    assert c in d["checks"], c
    assert d["checks"][c]["status"] in ("ok", "defect", "n/a", "unsure"), (c, d["checks"][c])
for k in ("slots_checked", "slot_spelled_constants"):
    assert k in d["checks"]["C6"], k
CODES = set("""T-SELFNAME T-KEYWORD T-PROOFTEXT T-COMMENT T-TRUNC T-OTHER P-MISMATCH P-TRUNC P-COMMENT
PTR-WRONG PTR-ON-LOCAL PTR-SPLIT PTR-MISSED SPELL-CONST SPELL-FIELD BASE-MISSING BASE-UNUSED
SLOT-TRUNC SLOT-BODY SLOT-PROOF SLOT-COMMENT SLOT-WRONGDECL SLOT-SPELLED SLOT-ARTEFACT
CONCEPT-BY-NAME VAL-DEGENERATE VAL-BOILERPLATE VAL-LEAK VAL-RESTATES DOSSIER-ERROR OTHER""".split())
for x in d["defects"]:
    assert x["code"] in CODES, x["code"]
    assert x.get("evidence"), ("defect without evidence", x)
assert d["top_defect"] == "none" or d["top_defect"].split(":")[0] in CODES, d["top_defect"]
if OUT.exists():
    done = {json.loads(l)["row"] for l in OUT.read_text().splitlines() if l.strip()}
    assert row not in done, f"row {row} already appended"
with OUT.open("a", encoding="utf-8") as fh:
    fh.write(json.dumps(d, ensure_ascii=False) + "\n")
print("appended", row, d["verdict"], d["severity"], d["top_defect"][:80])

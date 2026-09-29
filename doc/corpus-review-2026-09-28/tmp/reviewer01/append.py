"""Validate one review object (read as JSON from stdin) and append it, compact, to batch_01.jsonl.

Refuses: missing keys, unknown defect codes, a defect without evidence, a check without a status,
a row not in batch_01, or a row already written.
"""
import json
import sys

OUT = "/data/scmd/scratch/v5c-review/results/batch_01.jsonl"
BATCH = "/data/scmd/scratch/v5c-review/batches/batch_01.txt"
CODES = set("""T-SELFNAME T-KEYWORD T-PROOFTEXT T-COMMENT T-TRUNC T-OTHER P-MISMATCH P-TRUNC P-COMMENT
PTR-WRONG PTR-ON-LOCAL PTR-SPLIT PTR-MISSED SPELL-CONST SPELL-FIELD BASE-MISSING BASE-UNUSED
SLOT-TRUNC SLOT-BODY SLOT-PROOF SLOT-COMMENT SLOT-WRONGDECL SLOT-SPELLED SLOT-ARTEFACT
CONCEPT-BY-NAME VAL-DEGENERATE VAL-BOILERPLATE VAL-LEAK VAL-RESTATES DOSSIER-ERROR OTHER""".split())
KEYS = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]

o = json.load(sys.stdin)
missing = [k for k in KEYS if k not in o]
assert not missing, f"missing keys {missing}"
assert o["verdict"] in ("good", "usable_with_defects", "unusable"), o["verdict"]
assert o["severity"] in ("none", "minor", "major", "blocker"), o["severity"]
for d in o["defects"]:
    assert d["code"] in CODES, f"unknown code {d['code']}"
    assert d.get("evidence"), f"defect {d['code']} without evidence"
    assert d.get("stream"), f"defect {d['code']} without stream"
for c in [f"C{i}" for i in range(1, 11)]:
    assert c in o["checks"], f"check {c} missing"
    assert o["checks"][c].get("status") in ("ok", "defect", "n/a", "unsure"), f"{c} bad status"
assert "slots_checked" in o["checks"]["C6"] and "slot_spelled_constants" in o["checks"]["C6"]
rows = {int(x) for x in open(BATCH).read().split()}
assert int(o["row"]) in rows, "row not in batch_01"
done = set()
try:
    for line in open(OUT):
        if line.strip():
            done.add(int(json.loads(line)["row"]))
except FileNotFoundError:
    pass
assert int(o["row"]) not in done, "row already written"
if o["top_defect"] and o["top_defect"] != "none":
    code = o["top_defect"].split(":")[0].strip()
    assert code in CODES, f"top_defect code {code} unknown"
with open(OUT, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(o, ensure_ascii=False) + "\n")
print(f"appended row {o['row']} ({len(done) + 1} rows now)")

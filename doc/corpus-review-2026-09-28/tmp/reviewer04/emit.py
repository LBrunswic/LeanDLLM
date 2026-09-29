"""Validate one row's review JSON (tmp/reviewer04/r_<row>.json) and append it as one line."""
import json, sys
OUT = "/data/scmd/scratch/v5c-review/results/batch_04.jsonl"
KEYS = ["row", "decl", "role", "verdict", "severity", "top_defect", "defects", "checks",
        "target_begins_with_own_name", "spelled_constants", "pointer_errors", "concepts",
        "what_it_teaches", "summary"]
CODES = set("""T-SELFNAME T-KEYWORD T-PROOFTEXT T-COMMENT T-TRUNC T-OTHER P-MISMATCH P-TRUNC P-COMMENT
PTR-WRONG PTR-ON-LOCAL PTR-SPLIT PTR-MISSED SPELL-CONST SPELL-FIELD BASE-MISSING BASE-UNUSED
SLOT-TRUNC SLOT-BODY SLOT-PROOF SLOT-COMMENT SLOT-WRONGDECL SLOT-SPELLED SLOT-ARTEFACT
CONCEPT-BY-NAME VAL-DEGENERATE VAL-BOILERPLATE VAL-LEAK VAL-RESTATES DOSSIER-ERROR OTHER""".split())
row = int(sys.argv[1])
r = json.load(open(f"/data/scmd/scratch/v5c-review/tmp/reviewer04/r_{row}.json"))
assert list(r.keys()) == KEYS, (list(r.keys()), KEYS)
assert r["row"] == row
assert r["verdict"] in ("good", "usable_with_defects", "unusable")
assert r["severity"] in ("none", "minor", "major", "blocker")
for d in r["defects"]:
    assert d["code"] in CODES, d["code"]
    assert set(d) == {"code", "stream", "evidence", "note"}, d
    assert d["evidence"], d
assert r["top_defect"] == "" or r["top_defect"].split(":")[0] in CODES, r["top_defect"]
for k in [f"C{i}" for i in range(1, 11)]:
    assert r["checks"][k]["status"] in ("ok", "defect", "n/a", "unsure"), k
assert "slots_checked" in r["checks"]["C6"] and "slot_spelled_constants" in r["checks"]["C6"]
dj = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
assert r["decl"] == dj["decl"], (r["decl"], dj["decl"])
# check that every defect evidence quote occurs verbatim somewhere in the dossier material
blob = json.dumps(dj, ensure_ascii=False) + open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.md").read()
for d in r["defects"]:
    if d["evidence"] not in blob and d["evidence"].replace("\n", "\\n") not in blob:
        print("WARNING evidence not verbatim in dossier:", d["code"], repr(d["evidence"][:80]))
with open(OUT, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print("appended row", row, r["verdict"], r["severity"], len(r["defects"]), "defects")

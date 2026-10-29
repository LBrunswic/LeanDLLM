"""Print one row's local records (`local`, `fvar` occurrences) whose text is not canonical: why the rename missed it."""
import json, re, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R
REL = "/data/scmd/scratch/v5d/ml-review/release"
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
rows = {int(x) for x in sys.argv[1:]}
db = R.Database(REL)
with open(f"{REL}/text/rows.jsonl") as fh:
    for i, l in enumerate(fh):
        if i not in rows:
            continue
        t = json.loads(l)
        p = t["proof"]
        print("=== row", i, t["module"], "renamed", t["renamed"])
        for o in db.proof_records_of(t, ("occ", "local")):
            txt = p[o["s"]:o["e"]]
            if o["t"] == "local" or o.get("prov") == "fvar":
                if not CANON.match(txt.strip()) and txt.strip() not in ("this", "_"):
                    print("  ", o["t"], o.get("prov"), "binder" if o.get("binder") else "", "orig" if o.get("original") else "synth",
                          o.get("kind"), repr(txt[:40]), o.get("fvar"), o.get("name"), "canon:", o.get("canon"))

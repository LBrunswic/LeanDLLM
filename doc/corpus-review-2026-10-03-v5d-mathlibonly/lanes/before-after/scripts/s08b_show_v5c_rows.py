"""s08b — print corpus_v5c rows for hand checks: the record (stmt_source, proof_source, deps) from the
verify_pointers join (rows/chunk_*.pkl), and the decoded target/proof model view with hidden names
(vplib.decode_marked). Usage: s08b_show_v5c_rows.py <v5c_row> [...]"""
import json, pickle, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L
VP = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows")
want = [int(x) for x in sys.argv[1:]]
b = json.load(open(VP / "prep_meta.json"))["bounds"]
rd = L.reader()
for r in want:
    k = int(np.searchsorted(b, r, side="right") - 1)
    rec = next(x for x in pickle.load(open(VP / f"chunk_{k:02d}.pkl", "rb")) if x["row"] == r)
    ex = rd.example(r)
    deps = rec["deps"]
    print("=" * 100); print("v5c row", r, rec["full_name"], rec["module"])
    print("DEPS:", deps)
    print("TARGET:", L.decode_marked(ex["target"]))
    print("PROOF:", L.decode_marked(ex["proof"]))
    print("STMT_SOURCE:", rec["stmt_source"]); print("PROOF_SOURCE:", rec["proof_source"])

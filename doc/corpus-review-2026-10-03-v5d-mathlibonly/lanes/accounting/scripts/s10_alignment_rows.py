"""s10 — the rows the first validate run (reader before 3fe533f) refused in proof_is_rewritten_source:
print the source declaration and the stored proof around the reported offset, to read what the
builder's rewrite did there."""
import json
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
want = {95562: 73, 17861: 51, 59268: 2368, 2676: 14, 96570: 14}
T = {}
with open(REL / "text/rows.jsonl", "rb") as fh:
    for k, line in enumerate(fh):
        if k in want:
            T[k] = json.loads(line)
for k, off in want.items():
    t = T[k]
    m = t["module"]
    src = (REL / "text/src" / f"{m}.lean").read_bytes().decode()
    d = None
    for line in open(REL / "text/modules" / f"{m}.jsonl", "rb"):
        if b'"t":"decl"' in line:
            o = json.loads(line)
            if o["t"] == "decl" and t["c"] in o["consts"] and "value" in o["regions"]:
                d = o
    vs = d["regions"]["value"][0]
    print("=" * 30, k, t["status"], t["check"], "renamed", t["renamed"][:12])
    print("SOURCE value @offset:", repr(src[vs + max(0, off - 60): vs + off + 80]))
    print("PROOF  @offset:", repr(t["proof"][max(0, off - 60): off + 80]))

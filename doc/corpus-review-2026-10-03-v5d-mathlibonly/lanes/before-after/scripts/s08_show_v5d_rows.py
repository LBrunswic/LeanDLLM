"""s08 — print v5d-ml rows by row id for hand checks: text row (status, proof, renamed), the statement
render (streamed from text/renders.jsonl), and the source declaration with the file's context lines
(text/src + the module's decl record). Usage: s08_show_v5d_rows.py <row> [<row> ...]"""
import json, sys, re
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R
want = [int(x) for x in sys.argv[1:]]
T = {}
for t in (json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8")):
    if t["row"] in want:
        T[t["row"]] = t
keys = {(t["c"], t.get("stmt")): r for r, t in T.items()}
S = {}
for r in (json.loads(l) for l in open(REL / "text" / "renders.jsonl", encoding="utf-8")):
    k = keys.get((r["c"], r["form"]))
    if k is not None:
        S[k] = r
db = R.Database(REL)
CTX = re.compile(r"^\s*(variable|open|namespace|section|end|local notation|notation|scoped|include)\b")
for r in want:
    t = T[r]
    print("=" * 100); print("row", r, t["module"], t["status"], t.get("check"), "renamed", t.get("renamed"))
    s = S.get(r)
    print("STATEMENT:", s and s["text"])
    print("PROOF:\n" + (t.get("proof") or "(none)"))
    m = db._module(t["module"])
    ds = m["decls"].get(t["c"], [])
    d = next((x for x in ds if "value" in x.get("regions", {})), ds[0] if ds else None)
    if d:
        src = m["src"]
        line0 = src.count("\n", 0, d["s"]) + 1
        ctx = [(i + 1, l) for i, l in enumerate(src[:d["s"]].split("\n")) if CTX.match(l)][-12:]
        print(f"SOURCE line {line0} (context):")
        for i, l in ctx: print(f"   {i:5d} {l}")
        print(src[d["s"]:d["e"]])

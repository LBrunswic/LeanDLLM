"""Re-check of PROOF-UNCOVERED with ONLY original occ/local records counting as coverage, so that an
identifier hidden under a wide synthetic span (a tactic macro's or notation's) is still reported.
Dossiers only; prints identifiers that are not canonical locals, keywords or `_`."""
import json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/hand-b/scripts")
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
src = open(ROOT / "lanes/hand-b/scripts/precheck.py").read()
ns = {}
exec(src.split("def strip_comments")[0].replace('OUT = Path(sys.argv[1])\nOUT.mkdir(parents=True, exist_ok=True)', ''), ns)
tokens, KEYWORDS, CANON = ns["tokens"], ns["KEYWORDS"], ns["CANON"]
rows = json.load(open(ROOT / "sample.json"))["hand-b"]
for r in rows:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    p = j.get("proof") or ""
    if not p:
        continue
    pr = j.get("proof_records") or []
    spans = [(o["s"], o["e"]) for o in pr if o["t"] in ("occ", "local") and (o.get("original", True) or o["t"] == "local")]
    tac = {o["s"] for o in pr if o["t"] == "tactic"}
    for a, b, w in tokens(p):
        if any(x <= a < y or x < b <= y for x, y in spans):
            continue
        if CANON.match(w) or w in KEYWORDS or w.split(".")[0] in KEYWORDS or w == "_" or a in tac:
            continue
        print(r, repr(w), repr(p[max(0, a - 30):b + 20].replace("\n", "⏎")))

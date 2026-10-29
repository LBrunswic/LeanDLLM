"""s14 — renders whose read-back verdict is `mismatch` while their own diff reports no structural
difference: count by form, and the share mentioning OfNat in the text."""
import collections, json
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
c = collections.Counter()
for line in open(REL / "text/renders.jsonl", "rb"):
    if b'"status":"mismatch"' not in line:
        continue
    o = json.loads(line)
    if o["status"] != "mismatch":
        continue
    nod = "no structural difference" in (o["err"] or "")
    c[(o["form"], nod, "OfNat" in (o["text"] or "") or "ofNat" in (o["text"] or ""))] += 1
out = {f"{f}|nodiff={n}|ofnat={k}": v for (f, n, k), v in sorted(c.items())}
(Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out") / "s14_mismatch_nodiff.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

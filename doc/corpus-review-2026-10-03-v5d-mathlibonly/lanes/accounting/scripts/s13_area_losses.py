"""s13 — per Mathlib area (second name component of the module): rows, ok, refused, elab_failed, and
not_written rows that carry an author-written proof (Prop instances, `where` auxiliaries, `mutual`
theorems; s3's classes), and the share of authored proofs not served as `ok`.
Reads out/s3_join.json and out/not_written.tsv only. Writes out/s13_area_losses.json."""
import collections
import csv
import json
from pathlib import Path

OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
AUTH = ("instance_decl/named_primary", "instance_decl/anon_primary(sole const)",
        "other_decl/Lean.Parser.Command.mutual", "thm_decl/attr:no_attr", "instance_decl/twin:no_attr",
        "definition_decl/no_attr", "definition_decl/other_attr")
o = json.load(open(OUT / "s3_join.json"))
inst = collections.Counter()
with open(OUT / "not_written.tsv") as fh:
    for x in csv.DictReader(fh, delimiter="\t"):
        if x["class"] in AUTH:
            inst[x["module"].split(".")[1]] += 1
rows = []
for a, v in o["by_area"].items():
    written = v.get("ok", 0) + v.get("refused", 0) + v.get("elab_failed", 0) + inst[a]
    lost = v.get("refused", 0) + v.get("elab_failed", 0) + inst[a]
    rows.append((a, v["_rows"], v.get("ok", 0), v.get("refused", 0), v.get("elab_failed", 0), inst[a], lost,
                 round(100 * lost / max(1, written), 2)))
rows.sort(key=lambda r: -r[6])
json.dump({"columns": ["area", "rows", "ok", "refused", "elab_failed", "authored_not_written", "lost", "lost_pct"],
           "area_losses": rows}, open(OUT / "s13_area_losses.json", "w"), indent=1)
for r in rows:
    print(r)

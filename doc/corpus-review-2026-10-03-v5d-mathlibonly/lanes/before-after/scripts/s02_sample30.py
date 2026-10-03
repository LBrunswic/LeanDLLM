"""s02 — the 30-row side-by-side sample: seeded (20261003, the review's seed), drawn uniformly without
replacement from ALL matched (v5c_row, v5d_row) pairs of out/pairs.tsv (sorted by v5c row first, so the
draw is reproducible from the file alone). Uniform rather than stratified on purpose: the sample shows
the matched population as it is, including v5d-ml rows with no text (not_written instances)."""
import json, random
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
pairs = [l.rstrip("\n").split("\t") for l in open(OUT / "pairs.tsv")][1:]
pairs.sort(key=lambda p: int(p[0]))
rng = random.Random(20261003)
pick = sorted(rng.sample(range(len(pairs)), 30))
rows = [{"v5c_row": int(pairs[k][0]), "v5d_row": int(pairs[k][1]), "module": pairs[k][2], "name": pairs[k][3],
         "v5d_status": pairs[k][4], "v5d_check": pairs[k][5]} for k in pick]
json.dump({"seed": 20261003, "population": len(pairs), "rows": rows}, open(OUT / "sample30.json", "w"), indent=1)
import collections
print(collections.Counter(r["v5d_status"] for r in rows))
for r in rows: print(r)

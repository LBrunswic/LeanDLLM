"""s01b — what are the matched pairs whose v5d-ml text row is `not_written`? Flags, keyword in v5c,
and the source text at the v5c record. Prints counts + seeded examples."""
import collections, json, random, sys
import numpy as np
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
V5C = Path("/data/scmd/shards/corpus_v5c")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
pairs = [l.rstrip("\n").split("\t") for l in open(OUT / "pairs.tsv")][1:]
nw = {int(p[1]): int(p[0]) for p in pairs if p[4] == "not_written"}
atlas = json.load(open(V5C / "atlas.json")); T = atlas["tables"]; z = np.load(V5C / "atlas.npz")
kwc = np.asarray(z["keyword"])
flags = collections.Counter(); kw = collections.Counter(); both = collections.Counter()
eg = []
for k, r in enumerate(json.loads(l) for l in open(REL / "rows.jsonl", encoding="utf-8")):
    if k in nw:
        f = r["flags"]; key = (f["instance"], f["shares_range"], f["private"])
        flags[key] += 1
        ck = T["keyword"][int(kwc[nw[k]])]
        kw[ck] += 1; both[(ck,) + key] += 1
        eg.append((k, nw[k], r["module"], r["name"], ck, f))
print("flags (instance, shares_range, private):", flags.most_common())
print("v5c keyword:", kw.most_common())
print("keyword x flags:", both.most_common())
random.seed(1)
for e in random.sample(eg, 12):
    print(e)

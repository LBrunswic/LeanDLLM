"""c4sample: seeded hand-check of claim 4 rows. usage: c4sample.py FILTER K SEED
FILTER: not032 | r03not032 | gap032_noval | r03_noval | cls:<name> | where_other | where_only"""
import json, pickle, random, sys
from collections import defaultdict
import numpy as np

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = "/data/scmd/scratch/v5c-review/tmp/verify_pointers"
flt, k, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rows = json.load(open(f"{HERE}/c4pass_rows.json"))
VAL = ("by_split", "term_split", "where_fields", "arms")


def keep(x):
    val = [c for c in x["cls"] if c in VAL]
    if flt == "not032":
        return val and not x["gap032"]
    if flt == "r03not032":
        return any(x["r03"]) and not x["gap032"]
    if flt == "gap032_noval":
        return x["gap032"] and not val
    if flt == "r03_noval":
        return any(x["r03"]) and not val
    if flt.startswith("cls:"):
        return flt[4:] in x["cls"] and not x["gap032"]
    return False


pool = [x for x in rows if keep(x)]
rng = random.Random(seed)
pick = rng.sample(pool, min(k, len(pool)))
meta = json.load(open(f"{HERE}/rows/prep_meta.json"))
bounds = meta["bounds"]
need = defaultdict(set)
for x in pick:
    need[int(np.searchsorted(bounds, x["row"], side="right") - 1)].add(x["row"])
recs = {}
for c, s in need.items():
    for r in pickle.load(open(f"{HERE}/rows/chunk_{c:02d}.pkl", "rb")):
        if r["row"] in s:
            recs[r["row"]] = r
print(f"filter {flt}: {len(pool)} rows; sampled {len(pick)} (seed {seed})")
for n_, x in enumerate(pick):
    r = recs[x["row"]]
    tgt = L._MARK.sub(lambda m: f"⟦P{m.group(1)}⟧", L.decode_marked(L.reader().example(x["row"])["target"]))
    print(f"\n[{n_}] row {x['row']} {r['full_name'][:100]} [{x['lib']}] kw={x['kw']} cls={x['cls']} "
          f"gap032={x['gap032']} r03={x['r03']} value_sep={r.get('value_sep')!r}")
    st = r["stmt_source"] or ""
    print("   STMT tail : " + st[-260:].replace("\n", "⏎"))
    print("   PROOF head: " + (r["proof_source"] or "")[:160].replace("\n", "⏎"))
    print("   TARGET tail: " + tgt[-200:])

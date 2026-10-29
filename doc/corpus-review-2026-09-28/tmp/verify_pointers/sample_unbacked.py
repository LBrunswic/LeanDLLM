"""sample_unbacked: seeded random sample of unbacked pointers per class, with wide context."""
import glob, json, pickle, random, sys
from collections import defaultdict
import numpy as np

HERE = "/data/scmd/scratch/v5c-review/tmp/verify_pointers"
cls_want = sys.argv[1]
k = int(sys.argv[2]) if len(sys.argv) > 2 else 20
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 20260928
width = int(sys.argv[4]) if len(sys.argv) > 4 else 160
unb = []
for f in sorted(glob.glob(f"{HERE}/out/unbacked_[0-9][0-9].jsonl")):
    for line in open(f):
        u = json.loads(line)
        if cls_want == "*" or u["cls"] == cls_want:
            unb.append(u)
# sample ROWS (one occurrence per row) so a row with many hits does not dominate
by_row = defaultdict(list)
for u in unb:
    by_row[u["row"]].append(u)
rows = sorted(by_row)
rng = random.Random(seed)
pick = rng.sample(rows, min(k, len(rows)))
meta = json.load(open(f"{HERE}/rows/prep_meta.json"))
bounds = meta["bounds"]
need = defaultdict(list)
for i in pick:
    need[int(np.searchsorted(bounds, i, side="right") - 1)].append(i)
recs = {}
for c, lst in need.items():
    s = set(lst)
    for r in pickle.load(open(f"{HERE}/rows/chunk_{c:02d}.pkl", "rb")):
        if r["row"] in s:
            recs[r["row"]] = r
print(f"class {cls_want}: {len(unb)} occurrences in {len(rows)} rows; sampled {len(pick)} rows (seed {seed})")
for n_, i in enumerate(pick):
    u = rng.choice(by_row[i])
    r = recs[i]
    src = r["proof_source"]
    s, e = u["s"], u["e"]
    print(f"\n[{n_}] row {i} {r['full_name'][:110]} [{r['lib']}] slot {u['j']} dep={u['dep']} written={u['w']!r} "
          f"({len(by_row[i])} in row)")
    print("   " + (src[max(0, s - width):s] + "⟦" + src[s:e] + "⟧" + src[e:e + 60]).replace("\n", "⏎\n   "))

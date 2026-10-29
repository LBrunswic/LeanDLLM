"""Step 0 (splits lane): splits.json vs atlas split columns, rows vs names, the three-way
intersection, per-role composition of each held-out side, duplicate names, and FLT family straddle.
Atlas + splits.json + decls.txt only (seconds). Writes s0_atlas_splits.json beside this file.
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import SPLIT_NAMES, load_assignment, split_indices

S = Path("/data/scmd/shards/corpus_v5c")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/splits/s0_atlas_splits.json")
ROLE = {1: "solution", 2: "solution_helper", 3: "theorem_shim", 4: "definition_support", 5: "library"}

decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
asg = load_assignment(S)
man = json.loads((S / "manifest.json").read_text())
aj = json.loads((S / "atlas.json").read_text())
z = np.load(S / "atlas.npz")
n = len(decls)
res: dict = {"corpus_id": man["corpus_id"], "n_rows": n, "n_names": len(set(decls)),
             "n_assignment": len(asg)}
assert aj["corpus_id"] == man["corpus_id"]

# 1. splits.json -> per-row columns, positionally, compared with the atlas's
recomputed = {}
for s in SPLIT_NAMES:
    v = np.full(n, -1, dtype=np.int8)
    for i, nm in enumerate(decls):
        a = asg.get(nm)
        if a and s in a:
            v[i] = 0 if a[s] == "train" else 1
    recomputed[s] = v
    at = z[f"split_{s}"]
    res[f"atlas_vs_splitsjson_{s}"] = {
        "rows_disagree": int((v != at).sum()), "rows_unassigned": int((v < 0).sum()),
        "test_rows": int((v == 1).sum()), "test_names": sum(1 for a in asg.values() if a[s] == "test"),
        "train_rows": int((v == 0).sum()), "train_names": sum(1 for a in asg.values() if a[s] == "train")}
names_not_in_asg = [nm for nm in set(decls) if nm not in asg]
res["names_in_decls_not_in_assignment"] = len(names_not_in_asg)
res["names_in_assignment_not_in_decls"] = len(set(asg) - set(decls))

# 2. three-way intersection, by split_indices (positional)
tr = split_indices(decls, asg, side="train")
res["trainable_rows"] = len(tr)
res["trainable_names"] = len({decls[i] for i in tr})
test_rows = {s: set(split_indices(decls, asg, side="test", splits=(s,))) for s in SPLIT_NAMES}
union = set().union(*test_rows.values())
res["heldout_union_rows"] = len(union)
res["heldout_frac"] = round(len(union) / n, 6)
res["pairwise_test_overlap_rows"] = {f"{a}&{b}": len(test_rows[a] & test_rows[b])
                                     for a in SPLIT_NAMES for b in SPLIT_NAMES if a < b}
res["all_three_test_rows"] = len(test_rows["file"] & test_rows["temporal"] & test_rows["novel_premises"])

role = z["role"]; lib = z["library"]; libs = aj["tables"]["library"]
deg = z["is_degenerate"]; priv = z["is_private"]
def comp(rows):
    rows = np.fromiter(rows, dtype=np.int64)
    c = Counter(ROLE.get(int(r), str(r)) for r in role[rows])
    return {"rows": int(len(rows)), "by_role": dict(c.most_common()),
            "by_library": dict(Counter(libs[int(x)] for x in lib[rows]).most_common()),
            "degenerate": int(deg[rows].sum()), "private": int(priv[rows].sum())}
res["composition"] = {"corpus": comp(range(n)), "trainable": comp(tr),
                      **{f"test_{s}": comp(test_rows[s]) for s in SPLIT_NAMES},
                      "heldout_union": comp(union)}

# 3. duplicate names: positional ranks, and whether every row of a name shares one side (by construction)
cnt = Counter(decls)
dup_names = {k: v for k, v in cnt.items() if v > 1}
res["dup_names"] = len(dup_names)
res["dup_rows"] = int(sum(dup_names.values()))
res["dup_excess_rows"] = int(sum(v - 1 for v in dup_names.values()))
res["dup_multiplicity_hist"] = dict(sorted(Counter(dup_names.values()).items()))
res["atlas_n_rows_same_name_gt1_rows"] = int((z["n_rows_same_name"] > 1).sum())
dup_rows_idx = np.flatnonzero(z["n_rows_same_name"] > 1)
res["dup_rows_by_role"] = dict(Counter(ROLE.get(int(r)) for r in role[dup_rows_idx]).most_common())
res["dup_rows_by_library"] = dict(Counter(libs[int(x)] for x in lib[dup_rows_idx]).most_common())
res["dup_rows_heldout"] = {s: int(sum(1 for i in dup_rows_idx if i in test_rows[s])) for s in SPLIT_NAMES}

# 4. FLT family (solution_key) straddle on each split, by rows
sk = z["solution_key"]; sktab = aj["tables"]["solution_key"]
fam = defaultdict(lambda: [0, 0])
fam_split = {s: defaultdict(lambda: [0, 0]) for s in SPLIT_NAMES}
for i in range(n):
    k = int(sk[i])
    if k < 0 or not sktab[k]:
        continue
    for s in SPLIT_NAMES:
        fam_split[s][k][int(recomputed[s][i] == 1)] += 1
for s in SPLIT_NAMES:
    f = fam_split[s]
    straddle = [k for k, (a, b) in f.items() if a and b]
    res[f"families_{s}"] = {"n_families": len(f),
                            "families_with_test_rows": sum(1 for a, b in f.values() if b),
                            "straddling": len(straddle),
                            "rows_in_straddling_test_side": int(sum(f[k][1] for k in straddle)),
                            "rows_in_straddling_train_side": int(sum(f[k][0] for k in straddle))}
# test-side FLT rows whose family has a train-side row, per role (file split)
flt_test = [i for i in test_rows["file"] if int(sk[i]) >= 0 and sktab[int(sk[i])]]
fs = fam_split["file"]
res["file_test_flt_rows_family_has_train_row"] = {
    "flt_test_rows": len(flt_test),
    "with_train_family_row": sum(1 for i in flt_test if fs[int(sk[i])][0] > 0),
    "by_role": {ROLE[r]: [sum(1 for i in flt_test if role[i] == r),
                          sum(1 for i in flt_test if role[i] == r and fs[int(sk[i])][0] > 0)]
                for r in (1, 2, 3)}}
# shim <-> own solution side agreement, file split
shim_side, sol_side = {}, {}
for i in range(n):
    k = int(sk[i])
    if k < 0 or not sktab[k]:
        continue
    if role[i] == 3:
        shim_side.setdefault(k, set()).add(int(recomputed["file"][i]))
    elif role[i] == 1:
        sol_side.setdefault(k, set()).add(int(recomputed["file"][i]))
both = set(shim_side) & set(sol_side)
res["shim_vs_own_solution_file_split"] = {
    "keys_with_both": len(both),
    "shim_test_solution_train": sum(1 for k in both if 1 in shim_side[k] and 0 in sol_side[k]),
    "shim_train_solution_test": sum(1 for k in both if 0 in shim_side[k] and 1 in sol_side[k]),
    "both_test": sum(1 for k in both if shim_side[k] == {1} and sol_side[k] == {1}),
    "both_train": sum(1 for k in both if shim_side[k] == {0} and sol_side[k] == {0})}
OUT.write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res, indent=1))

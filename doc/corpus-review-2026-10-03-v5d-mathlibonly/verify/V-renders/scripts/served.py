"""V-renders RND-02: level distribution and noise flags of SERVED statements (ok rows' statement render),
from out/rscan.pkl (my own flag definitions; see rscan.py)."""
import json, pickle, collections

OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
S = R["served_info"]
n = len(S)
lv = collections.Counter(f["level"] for f in S.values())
st = collections.Counter(f["status"] for f in S.values())
flags = ["univ", "named", "at", "scmdb", "internal_span", "internal_txt", "prefixnot", "long"]
fc = collections.Counter()
by_level_flag = collections.Counter()
noisy = 0
l0_clean = 0
clean_any_level = 0
lv_noisy = collections.Counter()
for f in S.values():
    any_flag = False
    for k in flags:
        if f[k]:
            fc[k] += 1
            by_level_flag[(f["level"], k)] += 1
            if k != "internal_txt":
                any_flag = True
    if any_flag:
        noisy += 1
        lv_noisy[f["level"]] += 1
    else:
        clean_any_level += 1
        if f["level"] == 0:
            l0_clean += 1
# all statements (not only served) by level, accepted only
counts = R["counts"]
acc = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
stmt_lv = collections.Counter()
for (form, l, s), v in counts.items():
    if form == "stmt" and s in acc:
        stmt_lv[l] += v
tot = sum(stmt_lv.values())
out = {
    "n_served": n,
    "served_level": {f"L{k}": [v, round(v / n, 4)] for k, v in sorted(lv.items())},
    "served_status": dict(st),
    "flag_counts": {k: [v, round(v / n, 4)] for k, v in fc.items()},
    "noisy_any_flag_excl_internal_txt": [noisy, round(noisy / n, 4)],
    "clean_L0": [l0_clean, round(l0_clean / n, 4)],
    "clean_any_level": [clean_any_level, round(clean_any_level / n, 4)],
    "noisy_by_level": {f"L{k}": v for k, v in sorted(lv_noisy.items())},
    "flag_by_level": {f"L{k[0]}|{k[1]}": v for k, v in sorted(by_level_flag.items())},
    "all_accepted_stmt_level": {f"L{k}": [v, round(v / tot, 4)] for k, v in sorted(stmt_lv.items())},
}
json.dump(out, open(f"{OUT}/served.json", "w"), indent=1)
print(json.dumps(out, indent=1))

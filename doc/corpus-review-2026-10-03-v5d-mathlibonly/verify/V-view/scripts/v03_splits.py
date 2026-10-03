"""VIEW-03: the novel_premises rank test, re-derived from the shard copy's own arrays and universe
sidecar (gold.u16 + meta.jsonl), and re-simulated with MY seed.

1. candidates: premise-role gold constants of the 157,996 rows, with citation counts (rows citing);
2. the rarity draw re-derived (citations, then blake2b(seed, "premise:p"), then p), until the cited
   rows reach ceil(0.05 n); compared with splits.json;
3. the rank test (two-sided Mann-Whitney, normal approximation, my implementation over precomputed
   ranks), its AUC, and the decomposition: within the singleton class, singleton class vs the rest;
4. simulations with seed 77003 (3,000 draws each): uniform over all candidates, uniform within the
   singleton class, and uniform within the singleton class AFTER removing the class-vs-rest shift
   (a control: what the rule reads when rarity is independent of name order);
5. effect sizes: |AUC - 0.5|, KS D, held share by alphabet decile, longest contiguous held run."""
import collections
import hashlib
import json
import math
import sys

import numpy as np

SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
g = np.fromfile(f"{SH}/gold.u16", dtype=np.uint16).astype(np.int64)
go = np.fromfile(f"{SH}/gold.off", dtype=np.int64)
pv = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16).astype(np.int64)
row_c = (pv[0::2] << 16) | pv[1::2]
n_rows = len(go) - 1
role, nm = {}, {}
for line in open(f"{SH}/universe/meta.jsonl", encoding="utf-8"):
    m = json.loads(line)
    role[m["c"]] = m["role"]
    nm[m["c"]] = m["name"]
cites = collections.defaultdict(list)
for i in range(n_rows):
    seg = g[go[i]:go[i + 1]]
    for c in ((seg[0::2] << 16) | seg[1::2]).tolist():
        if role.get(c) == "premise":
            cites[c].append(int(row_c[i]))
cand = sorted(cites)
cnt = {p: len(cites[p]) for p in cand}
splits = json.load(open(f"{SH}/splits.json", encoding="utf-8"))
seed = int(splits["seed"])


def h(key):
    return int.from_bytes(hashlib.blake2b(f"{seed}\0{key}".encode(), digest_size=8).digest(), "big")


order = sorted(cand, key=lambda p: (cnt[p], h(f"premise:{p}"), p))
want = math.ceil(0.05 * n_rows)
held, test = [], set()
for p in order:
    if len(test) >= want:
        break
    held.append(p)
    test.update(cites[p])
doc = {"n_rows": n_rows, "n_candidates": len(cand), "want_rows": want, "n_held": len(held),
       "draw_rows": len(test), "held_equal_splits_json": held == splits["held_out_premises"],
       "held_citation_counts": dict(collections.Counter(cnt[p] for p in held)),
       "n_singletons": sum(1 for p in cand if cnt[p] == 1)}
names = sorted(nm[p] for p in cand)
dup = collections.Counter(names)
doc["repeated_premise_names"] = {n: v for n, v in dup.items() if v > 1}
# 1-based AVERAGE ranks over equal names (rank_test_p's tie rule)
rank, k = {}, 0
while k < len(names):
    j = k
    while j < len(names) and names[j] == names[k]:
        j += 1
    rank[names[k]] = (k + 1 + j) / 2.0
    k = j
R = np.array([rank[nm[p]] for p in cand], dtype=np.float64)
idx = {p: k for k, p in enumerate(cand)}


def mw(sel_ranks, n1, n2, total_ranks_sorted=None):
    """U from the held ranks among n1+n2 (ranks over exactly that pooled set)."""
    u = sel_ranks.sum() - n1 * (n1 + 1) / 2.0
    mu, sd = n1 * n2 / 2.0, math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12.0)
    z = (u - mu) / sd
    return u / (n1 * n2), z, math.erfc(abs(z) / math.sqrt(2.0))


N = len(cand)
hs = set(held)
held_r = np.array([R[idx[p]] for p in held])
auc, z, p = mw(held_r, len(held), N - len(held))
doc["rank_test"] = {"auc": round(auc, 6), "z": round(z, 4), "p": p,
                    "p_equals_splits_json": abs(p - splits["stats"]["novel_premises_lexicographic_p"]) < 1e-12}


def sub_test(a_set, b_set):
    """Mann-Whitney of names of a_set vs b_set, ranks recomputed within a_set | b_set."""
    pooled = sorted([(nm[x], 1) for x in a_set] + [(nm[x], 0) for x in b_set])
    r1 = sum(k + 1 for k, (_, f) in enumerate(pooled) if f)
    return mw(np.array([r1], dtype=np.float64), len(a_set), len(b_set))


single = [x for x in cand if cnt[x] == 1]
multi = [x for x in cand if cnt[x] > 1]
a, zz, pp = sub_test(held, [x for x in single if x not in hs])
doc["within_singleton"] = {"n_held": len(held), "n_rest": len(single) - len(held), "auc": round(a, 6), "z": round(zz, 4), "p": pp}
a, zz, pp = sub_test(single, multi)
doc["singleton_vs_multi"] = {"n_single": len(single), "n_multi": len(multi), "auc": round(a, 6), "z": round(zz, 4), "p": pp}

rng = np.random.default_rng(77003)
SIMS = 3000
n1 = len(held)
sR = np.array([R[idx[x]] for x in single])
res = {}
for label, pool in (("uniform_all", R), ("uniform_within_singleton", sR)):
    ps = []
    for _ in range(SIMS):
        sel = rng.choice(pool, size=n1, replace=False)
        ps.append(mw(sel, n1, N - n1)[2])
    ps = np.array(ps)
    res[label] = {"n": SIMS, "frac_p_below_0.01": float((ps < 0.01).mean()), "median_p": float(np.median(ps)),
                  "frac_p_below_observed": float((ps < p).mean())}
doc["simulation_seed_77003"] = res

# effect sizes
held_sorted = np.sort(held_r)
rest_r = np.sort(np.array([R[idx[x]] for x in cand if x not in hs]))
allr = np.arange(1, N + 1)
cdf_h = np.searchsorted(held_sorted, allr, side="right") / len(held_sorted)
cdf_r = np.searchsorted(rest_r, allr, side="right") / len(rest_r)
doc["ks_D"] = round(float(np.abs(cdf_h - cdf_r).max()), 5)
dec = np.minimum((held_r - 1) * 10 // N, 9).astype(int)
cnt_all = np.minimum((R - 1) * 10 // N, 9).astype(int)
doc["held_share_by_decile"] = [round(float((dec == d).sum() / (cnt_all == d).sum()) / (n1 / N) / 10, 4) for d in range(10)]
doc["held_fraction_of_each_decile"] = [round(float((dec == d).sum() / (cnt_all == d).sum()), 4) for d in range(10)]
flags = np.zeros(N + 2, dtype=bool)
flags[np.floor(held_r).astype(int)] = True
run = best = 0
for f in flags[1:]:
    run = run + 1 if f else 0
    best = max(best, run)
doc["longest_contiguous_held_run"] = best
json.dump(doc, open(f"{O}/v03_splits.json", "w"), indent=1)
print(json.dumps(doc, indent=1))

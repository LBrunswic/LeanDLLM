"""s04_splits: the dev view's splits (brief item 5), re-derived from the shard, its universe sidecar and
splits.json (lane copies, sha-verified against the manifest), with LeanDLLM's split code where it
applies (scmd/data/view/splits.py at 9616663: family_of, _h, rank_test_p).

1. Re-derive the `file` family draw and the `novel_premises` rarity draw and compare with splits.json.
2. Check the split's guarantees: no held-out premise is gold in a train-side row; held families are
   test-side; what put every other test row there (alpha-class or frozen closure).
3. The lexicographic rank test, measured properly: AUC, alphabet deciles, top-level namespace
   composition, citation counts, runs/contiguity, and the decomposition that explains p: within the
   rarity class the draw is taken from, and that class against the rest. Seeded simulations give the
   null distribution of p for (a) a uniform draw of the same size and (b) a uniform draw from the
   rarity class the rule draws from.
4. The frozen populations: matched names, test-side in both splits.
Writes out/splits.json (the lane's measurements, not the view's file).
"""
from __future__ import annotations

import collections
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.data.view import splits as S  # noqa: E402
from scmd.data.view import universe as U  # noqa: E402

T0 = time.time()
LANE = Path("/data/scmd/scratch/v5d/ml-review/lanes/view")
SH = LANE / "shard"
OUT = LANE / "out"


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


doc = json.loads((SH / "splits.json").read_text())
seed = int(doc["seed"])
side = {int(c): s for c, s in doc["assignment_by_id"].items()}
r = ShardReader(SH)
ids = [int(c) for c in r.const_ids().tolist()]
uni = U.load(SH, expect_database_id=r.manifest.extra["view"]["database_id"])
go, gu = r._o["gold"], np.asarray(r._a["gold"], dtype=np.int64)
gold = []
for i in range(len(ids)):
    g = gu[go[i]:go[i + 1]]
    gold.append(((g[0::2] << 16) | g[1::2]).tolist())
module = [uni.module_of[str(c)] for c in ids]
name = [uni.name_of[str(c)] for c in ids]
log("rows", len(ids), "assignment", len(side))
res: dict = {"n_rows": len(ids)}
assert set(side) == set(ids)

# ---- 1. the file draw ----------------------------------------------------------------------------
fams = sorted({S.family_of(m) for m in module}, key=lambda f: (S._h(seed, "file:" + f), f))
held_f = set(fams[:math.ceil(0.05 * len(fams))])
res["file"] = {"n_families": len(fams), "n_held": len(held_f),
               "held_equal_splits_json": held_f == set(doc["held_out_families"]),
               "rows_in_held_families": sum(1 for m in module if S.family_of(m) in held_f),
               "held_family_rows_all_test": all(side[c]["file"] == "test" for c, m in zip(ids, module)
                                                if S.family_of(m) in held_f)}
fam_rows = collections.Counter(S.family_of(m) for m in module)
res["file"]["held_family_size"] = {"min": min(fam_rows[f] for f in held_f), "max": max(fam_rows[f] for f in held_f),
                                   "mean": round(sum(fam_rows[f] for f in held_f) / len(held_f), 3),
                                   "all_family_mean": round(len(ids) / len(fams), 3)}
area = lambda m: m.split(".")[1] if m.count(".") else "?"  # noqa: E731
ah = collections.Counter(area(m) for c, m in zip(ids, module) if side[c]["file"] == "test")
aa = collections.Counter(area(m) for m in module)
res["file"]["test_share_by_area"] = {a: [ah[a], aa[a], round(ah[a] / aa[a], 4)] for a in sorted(aa, key=lambda a: -aa[a])}

# ---- 1. the novel_premises draw -------------------------------------------------------------------
cites = collections.defaultdict(list)
for c, g in zip(ids, gold):
    for p in g:
        if uni.role_of.get(str(p)) == "premise":
            cites[p].append(c)
order = sorted(cites, key=lambda p: (len(cites[p]), S._h(seed, f"premise:{p}"), p))
want = math.ceil(0.05 * len(ids))
held_p, test_rows = [], set()
for p in order:
    if len(test_rows) >= want:
        break
    held_p.append(p)
    test_rows.update(cites[p])
res["novel"] = {"n_candidates": len(cites), "n_held": len(held_p), "want_rows": want,
                "draw_rows_before_closure": len(test_rows),
                "held_equal_splits_json": held_p == [int(x) for x in doc["held_out_premises"]],
                "held_citation_counts": dict(collections.Counter(len(cites[p]) for p in held_p)),
                "candidate_citation_counts_top": dict(sorted(collections.Counter(len(v) for v in cites.values()).items())[:6]),
                "n_singletons": sum(1 for v in cites.values() if len(v) == 1)}
held_set = set(held_p)
train_novel = [c for c in ids if side[c]["novel_premises"] == "train"]
pos = {c: i for i, c in enumerate(ids)}
leak = [(c, p) for c in train_novel for p in gold[pos[c]] if p in held_set]
res["novel"]["held_premise_gold_in_train_rows"] = len(leak)
res["novel"]["draw_rows_all_test"] = all(side[c]["novel_premises"] == "test" for c in test_rows)

# ---- 2. what else is test-side, and why --------------------------------------------------------------
frozen = S.frozen_names("/home/maxbrain/LeanDLLM-v5d-view/tests/fixtures/eval_populations.json")
frozen_set = set(frozen)
frozen_rows = {c for c, m, nm in zip(ids, module, name) if m.startswith("Mathlib.") and nm in frozen_set}
res["frozen"] = {"n_frozen_names": len(frozen), "n_matched_rows": len(frozen_rows),
                 "equal_splits_json": frozen_rows == set(int(x) for x in doc["frozen_rows"]),
                 "all_test_both": all(side[c]["file"] == "test" and side[c]["novel_premises"] == "test" for c in frozen_rows),
                 "names_matching_non_mathlib_rows": sum(1 for m, nm in zip(module, name) if nm in frozen_set and not m.startswith("Mathlib.")),
                 "names_matching_more_than_one_row": sum(1 for v in collections.Counter(nm for nm in name if nm in frozen_set).values() if v > 1)}
res["frozen"]["unmatched_names"] = sorted(frozen_set - set(name))
explained = {"file": {c for c, m in zip(ids, module) if S.family_of(m) in held_f} | frozen_rows,
             "novel_premises": test_rows | frozen_rows}
res["closure"] = {}
for s in S.SPLITS:
    t = {c for c in ids if side[c][s] == "test"}
    res["closure"][s] = {"test_rows": len(t), "test_frac": round(len(t) / len(ids), 6),
                         "draw": len((explained[s] - frozen_rows) & t), "frozen_only": len((frozen_rows - (explained[s] - frozen_rows)) & t),
                         "unexplained_test_rows (alpha-class closure)": len(t - explained[s]),
                         "explained_but_train": len(explained[s] - t)}
res["closure"]["train_both"] = sum(1 for c in ids if side[c]["file"] == "train" and side[c]["novel_premises"] == "train")
res["closure"]["test_both"] = sum(1 for c in ids if side[c]["file"] == "test" and side[c]["novel_premises"] == "test")
log("draws re-derived", json.dumps({k: res[k].get("held_equal_splits_json") for k in ("file", "novel")}))

# ---- 3. the rank test ------------------------------------------------------------------------------
pname = {p: uni.name_of[str(p)] for p in cites}
held_names = sorted(pname[p] for p in held_p)
rest_ids = [p for p in cites if p not in held_set]
rest_names = sorted(pname[p] for p in rest_ids)
p_code = S.rank_test_p(held_names, rest_names)
allp = sorted(cites, key=lambda p: pname[p])
rank = {p: i for i, p in enumerate(allp)}                     # 0-based lexicographic rank (names unique?)
n_unique = len({pname[p] for p in cites})
N = len(allp)
is_held = np.zeros(N, dtype=bool)
for p in held_p:
    is_held[rank[p]] = True


def mwu(mask: np.ndarray, base: np.ndarray | None = None):
    """AUC = P(rank_held > rank_rest) and the two-sided normal-approx p, within `base` (default all)."""
    if base is None:
        base = np.ones(len(mask), dtype=bool)
    rk = np.nonzero(base)[0]
    m = mask[base]
    n1, n2 = int(m.sum()), int((~m).sum())
    r1 = (np.arange(1, len(rk) + 1)[m]).sum()
    u = r1 - n1 * (n1 + 1) / 2
    auc = u / (n1 * n2)
    z = (u - n1 * n2 / 2) / math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
    return {"n_held": n1, "n_rest": n2, "auc": round(auc, 6), "z": round(z, 4), "p": math.erfc(abs(z) / math.sqrt(2))}


headline = mwu(is_held)
res["rank"] = {"rank_test_p_code": p_code, "recomputed": headline, "names_unique": n_unique == N,
               "abs_auc_minus_half": round(abs(headline["auc"] - 0.5), 6)}
# deciles of the alphabet (by lexicographic rank over all candidates)
dec = np.minimum((np.arange(N) * 10) // N, 9)
res["rank"]["held_share_by_decile"] = [round(float(is_held[dec == d].sum()) / int(is_held.sum()), 4) for d in range(10)]
res["rank"]["held_rate_by_decile"] = [round(float(is_held[dec == d].mean()), 4) for d in range(10)]
# first letters
fl = collections.Counter(pname[p][0].upper() for p in held_p)
fa = collections.Counter(pname[p][0].upper() for p in cites)
res["rank"]["first_letter"] = {k: [fl[k], fa[k], round(fl[k] / fa[k], 4)] for k in sorted(fa) if fa[k] >= 500}
# KS distance between held and rest rank distributions
ch = np.cumsum(is_held) / is_held.sum()
cr = np.cumsum(~is_held) / (~is_held).sum()
res["rank"]["ks_D"] = round(float(np.abs(ch - cr).max()), 5)
# runs / contiguity
runs = 1 + int((is_held[1:] != is_held[:-1]).sum())
n1, n2 = int(is_held.sum()), int((~is_held).sum())
mu = 2 * n1 * n2 / (n1 + n2) + 1
var = (mu - 1) * (mu - 2) / (n1 + n2 - 1)
longest = cur = 0
for x in is_held:
    cur = cur + 1 if x else 0
    longest = max(longest, cur)
res["rank"]["runs"] = {"runs": runs, "expected": round(mu, 1), "z": round((runs - mu) / math.sqrt(var), 3),
                       "longest_held_run": longest}
# top-level namespace composition
top = lambda s: s.split(".")[0] if "." in s else "(root)"  # noqa: E731
th = collections.Counter(top(pname[p]) for p in held_p)
ta = collections.Counter(top(pname[p]) for p in cites)
rate = n1 / N
comp = []
for k, v in ta.most_common(25):
    comp.append([k, th[k], v, round(th[k] / v, 4)])
res["rank"]["top_namespace"] = {"overall_held_rate": round(rate, 4), "top25": comp}
chi = sum((th[k] - ta[k] * rate) ** 2 / (ta[k] * rate) for k in ta if ta[k] * rate >= 5)
dof = sum(1 for k in ta if ta[k] * rate >= 5) - 1
res["rank"]["namespace_chi2"] = {"chi2": round(chi, 1), "dof": dof, "cramers_v": round(math.sqrt(chi / N), 4)}
# the decomposition: the rule draws from the rarest class (all held have the same citation count?)
cc = np.array([len(cites[p]) for p in allp])
kmax = max(len(cites[p]) for p in held_p)
cls = cc <= kmax
res["rank"]["decomposition"] = {
    "held_citation_max": kmax,
    "class": f"premises cited <= {kmax} times",
    "n_class": int(cls.sum()),
    "held_vs_rest_of_class": mwu(is_held, cls),
    "class_vs_rest": mwu(cls),
}
# depth (number of name components) as a covariate rarity carries
depth = np.array([pname[p].count(".") + 1 for p in allp])
res["rank"]["name_depth_mean"] = {"held": round(float(depth[is_held].mean()), 4), "rest": round(float(depth[~is_held].mean()), 4),
                                  "class": round(float(depth[cls].mean()), 4), "non_class": round(float(depth[~cls].mean()), 4)}
log("rank", json.dumps(res["rank"]["recomputed"]), json.dumps(res["rank"]["decomposition"]))

# ---- simulations: the null distribution of the rank test's p --------------------------------------
rng = np.random.default_rng(20261003)
sims = {"uniform_all": [], "uniform_within_class": []}
cls_idx = np.nonzero(cls)[0]
for _ in range(2000):
    m = np.zeros(N, dtype=bool)
    m[rng.choice(N, size=n1, replace=False)] = True
    sims["uniform_all"].append(mwu(m)["p"])
    m = np.zeros(N, dtype=bool)
    m[rng.choice(cls_idx, size=n1, replace=False)] = True
    sims["uniform_within_class"].append(mwu(m)["p"])
res["rank"]["simulation"] = {
    k: {"n": len(v), "frac_p_below_0.01": round(float(np.mean(np.array(v) < 0.01)), 4),
        "median_p": float(np.median(v)), "frac_p_below_observed": round(float(np.mean(np.array(v) <= headline["p"])), 4)}
    for k, v in sims.items()}
log("sims", json.dumps(res["rank"]["simulation"]))
(OUT / "splits.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
log("done")

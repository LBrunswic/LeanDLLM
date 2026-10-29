"""Step 2 (splits lane): reproduce the BUILD's three near-dup rows with the build's own function.

scmd.data.splits.near_duplicate_pairs is called UNCHANGED on the build's statement dict (s1) and the
build's Split sets (splits.json names). The only change is memory: `shingles` is wrapped so each
statement's shingle set is computed once by the ORIGINAL function and its members interned to ints.
Jaccard, the blocking rule and every count are invariant under that bijection.

Target: SUMMARY.json detail.near_dup (file 12,213/35,397), near_dup_by_split temporal (12/5,203),
novel_premises (15,099/34,716), near_dup_pptype (14,087/35,397).
"""
import json, pickle, resource, sys, time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import scmd.data.splits as SP

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
t0 = time.time()
statements = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
asg = json.loads((S / "splits.json").read_text())["assignment"]
summ = json.loads((S / "SUMMARY.json").read_text())["detail"]

_orig = SP.shingles
_tok: dict = {}


def build_cache(stmts):
    cache = {}
    for s in stmts.values():
        if s not in cache:
            cache[s] = frozenset(_tok.setdefault(t, len(_tok)) for t in _orig(s))
    return cache


cache = build_cache(statements)
print(f"cache {len(cache)} distinct statements, {len(_tok)} distinct shingles, "
      f"{time.time()-t0:.0f}s, rss {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.1f} GB",
      flush=True)
SP.shingles = lambda statement, *, n=SP.SHINGLE_N: cache[statement]

out = {}
want = {"file": summ["near_dup"], "temporal": summ["near_dup_by_split"]["temporal"],
        "novel_premises": summ["near_dup_by_split"]["novel_premises"]}
for s in SP.SPLIT_NAMES:
    tr = frozenset(n for n, a in asg.items() if a[s] == "train")
    te = frozenset(n for n, a in asg.items() if a[s] == "test")
    t1 = time.time()
    r = SP.near_duplicate_pairs(SP.Split(name=s, train=tr, test=te), statements, threshold=0.9)
    out[s] = {"n_test": r.n_test, "n_near_dup": r.n_near_dup, "frac": r.frac,
              "build_n_test": want[s]["n_test"], "build_n_near_dup": want[s]["n_near_dup"],
              "build_frac": want[s]["frac"],
              "reproduced": (r.n_test, r.n_near_dup) == (want[s]["n_test"], want[s]["n_near_dup"]),
              "wall_s": round(time.time() - t1, 1)}
    print(s, out[s], flush=True)

# pp_type basis, file split (the build's near_dup_pptype)
del cache
pp = pickle.load((T / "s1_pp_only.pkl").open("rb"))
_tok.clear()
cache = build_cache(pp)
SP.shingles = lambda statement, *, n=SP.SHINGLE_N: cache[statement]
tr = frozenset(n for n, a in asg.items() if a["file"] == "train")
te = frozenset(n for n, a in asg.items() if a["file"] == "test")
r = SP.near_duplicate_pairs(SP.Split(name="file", train=tr, test=te), pp, threshold=0.9)
w = summ["near_dup_pptype"]
out["file_pptype"] = {"n_test": r.n_test, "n_near_dup": r.n_near_dup, "frac": r.frac,
                      "build_n_test": w["n_test"], "build_n_near_dup": w["n_near_dup"],
                      "reproduced": (r.n_test, r.n_near_dup) == (w["n_test"], w["n_near_dup"])}
print("file_pptype", out["file_pptype"], flush=True)
out["wall_s"] = round(time.time() - t0, 1)
out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
(T / "s2_reproduce.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))

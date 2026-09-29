"""Step 9 (splits lane): what `shard.cross_library_dup_frac` 0.088272 is made of, and which of its
pairs straddle a split. Re-runs the build's own `cross_source_duplicates(..., method="prefix")`
(cli.py:2564-2566) on the build's statement dict (s1) and owner map (s1: attribute_sources with the
node1-v5 sources, exactly the build's call at cli.py:2562), keeping every pair.
"""
import json, pickle, sys, time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import SPLIT_NAMES, cross_source_duplicates

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
t0 = time.time()
stmts = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
meta = pickle.load((T / "s1_proof_meta.pkl").open("rb"))
owner = meta["owner"]
del meta
blk = pickle.load((T / "s1_blocks.pkl").open("rb"))
multi_all = blk["multi_all"]
del blk
decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
emitted = set(decls)
# the build's multi_source is attribute_sources over EMITTED names' kept files (cli.py:2481-2494, 2562);
# its name half read 0 pairs, so an empty map reproduces it when no emitted name keeps two sources.
multi_emitted = {}
r = cross_source_duplicates(decls, owner, multi_emitted, stmts, threshold=0.9,
                            max_offenders=10**9, method="prefix")
summ = json.loads((S / "SUMMARY.json").read_text())["detail"]["cross_source"]
out = {"reproduced": {k: (getattr(r, k), summ[k]) for k in
                      ("n_statement_pairs", "n_dup_decls", "n_names", "n_intra_source_extra_rows")},
       "frac": (r.frac, summ["frac"]), "wall_s": round(time.time() - t0, 1)}
asg = json.loads((S / "splits.json").read_text())["assignment"]
pairs = Counter(); straddle = {s: Counter() for s in SPLIT_NAMES}; train_vs_heldout = Counter()
tr3 = {n for n, a in asg.items() if all(a[s] == "train" for s in SPLIT_NAMES)}
for p in r.near_dups:
    a, b = p["a"], p["b"]
    key = " <-> ".join(sorted((p["a_source"], p["b_source"])))
    pairs[key] += 1
    for s in SPLIT_NAMES:
        if asg[a][s] != asg[b][s]:
            straddle[s][key] += 1
    if (a in tr3) != (b in tr3):
        train_vs_heldout[key] += 1
out["pairs_by_source_pair"] = dict(pairs.most_common())
out["pairs_straddling_by_split"] = {s: dict(c.most_common()) for s, c in straddle.items()}
out["pairs_trainable_vs_heldout"] = dict(train_vs_heldout.most_common())
ml = [p for p in r.near_dups if "mathlib" in (p["a_source"], p["b_source"])]
out["mathlib_pairs_examples"] = ml[:15]
(T / "s9_cross_source.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))

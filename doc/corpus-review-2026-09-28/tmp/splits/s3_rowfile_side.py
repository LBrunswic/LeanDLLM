"""Step 3 (splits lane): each ROW's own file side on the `file` split vs its assigned (name-keyed) side.

Re-derives the file split from `scmd.tok.split.seed0_split` per node1-v5 source (read-only: it lists
files and shuffles with seed 0), maps each row to its own file through the atlas `module` column
(the row's own record, joined by `prov`), and compares with splits.json. Mismatches are either the
728 forced frozen-eval names (assigned test, file train) or GAP-M2-013 (a duplicated name whose side
was decided by its FIRST record's file, cli.py:2500-2501).
"""
import json, pickle, sys
from collections import Counter
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.tok.split import seed0_split

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
ROLE = {1: "solution", 2: "solution_helper", 3: "theorem_shim", 4: "definition_support", 5: "library"}
cfg = load_host_config("node1-v5")
held, basis = set(), {}
for s in cfg.lean.sources:
    sp = seed0_split(s.package_root, subdir=s.subdir)
    held |= {str(p) for p in sp.holdout}
    basis[s.name] = f"{len(sp.holdout)}/{len(sp.train) + len(sp.holdout)} sha {sp.sha256[:8]}"
print("re-derived basis", basis)
built = json.loads((S / "splits.json").read_text())["splits"]["file"]["basis"]
print("build basis     ", built[:260])

decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
aj = json.loads((S / "atlas.json").read_text())
z = np.load(S / "atlas.npz")
modtab = aj["tables"]["module"]
blk = pickle.load((T / "s1_blocks.pkl").open("rb"))["blocks_of"]
mod2file = {}
for name, bl in blk.items():
    for m, f in bl:
        mod2file.setdefault(m, f)
asg = json.loads((S / "splits.json").read_text())["assignment"]
fx = json.loads(Path("tests/fixtures/eval_populations.json").read_text())["populations"]
forced = {n for k, v in fx.items() if k != "train400" for n in v["names"]}

n = len(decls)
role = z["role"]; nsame = z["n_rows_same_name"]; modcol = z["module"]   # NpzFile re-decompresses per access
res = Counter(); ex = {"dup_heldout_file_trains": [], "dup_train_file_heldout": []}
nofile = 0
for i in range(n):
    m = modtab[int(modcol[i])]
    f = mod2file.get(m)
    if f is None:
        nofile += 1
        continue
    own = "test" if f in held else "train"
    got = asg[decls[i]]["file"]
    dup = nsame[i] > 1
    key = ("dup" if dup else "uniq", "forced" if decls[i] in forced else "-", own, got)
    res[key] += 1
    if dup and own == "test" and got == "train" and len(ex["dup_heldout_file_trains"]) < 15:
        ex["dup_heldout_file_trains"].append([i, decls[i], m, ROLE[int(role[i])]])
    if dup and own == "train" and got == "test" and len(ex["dup_train_file_heldout"]) < 15:
        ex["dup_train_file_heldout"].append([i, decls[i], m, ROLE[int(role[i])]])
out = {"basis_rederived": basis, "rows_without_file": nofile,
       "table": {" | ".join(k): v for k, v in sorted(res.items())}, "examples": ex}
# three-way consequence: dup rows whose own file is held out but which are trainable in all three
tr3 = 0
for i in range(n):
    if nsame[i] <= 1:
        continue
    f = mod2file.get(modtab[int(modcol[i])])
    a = asg[decls[i]]
    if f in held and all(a[s] == "train" for s in ("file", "temporal", "novel_premises")):
        tr3 += 1
out["dup_rows_own_file_heldout_but_trainable_3way"] = tr3
(T / "s3_rowfile_side.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))

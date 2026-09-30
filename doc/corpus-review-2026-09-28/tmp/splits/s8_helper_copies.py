"""Step 8 (splits lane): are the FLT cross-family twins COPIES of one helper across problem files?

For every file-split held-out FLT name with a trainable statement twin (basis A, the build's
instrument), in the flt_cross_family class: does the best twin carry the same LOCAL name (the name
minus its `P2MW.S_<stem>.` problem prefix)? How many problem files does the helper recur in? Is the
proof byte-identical (whitespace-normalised)?
"""
import json, pickle, re, sys
from collections import Counter
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import SPLIT_NAMES

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
ROLE = {1: "solution", 2: "helper", 3: "shim", 4: "definition", 5: "mathlib"}
asg = json.loads((S / "splits.json").read_text())["assignment"]
decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
aj = json.loads((S / "atlas.json").read_text())
z = np.load(S / "atlas.npz")
role_c, sk_c = z["role"], z["solution_key"]
sktab = aj["tables"]["solution_key"]
first = {}
for i, nm in enumerate(decls):
    first.setdefault(nm, i)
proof = pickle.load((T / "s1_proof_meta.pkl").open("rb"))["proof"]
WS = re.compile(r"\s+")
PFX = re.compile(r"^P2MW\.[SD]_[^.]*\.")
trainable = {n for n, a in asg.items() if all(a[s] == "train" for s in SPLIT_NAMES)}
d = pickle.load((T / "s4_twins_A.pkl").open("rb"))
names = d["names"]


def role(n): return ROLE.get(int(role_c[first[n]]))
def key(n):
    k = int(sk_c[first[n]])
    return sktab[k] if k >= 0 else ""
def local(n): return PFX.sub("", n)


file_test = {n for n, a in asg.items() if a["file"] == "test"}
stats = Counter(); recur = Counter(); tmpl = Counter(); ex = []
for q, lst in d["twins"].items():
    qn = names[q]
    if qn not in file_test or role(qn) == "mathlib":
        continue
    tw = [(names[c], j) for c, j in lst if names[c] in trainable]
    tw = [(c, j) for c, j in tw if role(c) != "mathlib" and not (key(qn) and key(qn) == key(c))]
    if not tw:
        continue
    stats["flt_cross_family_test_names"] += 1
    same_local = [c for c, _ in tw if local(c) == local(qn)]
    stats["best_or_any_twin_same_local_name"] += bool(same_local)
    eqp = [c for c, _ in tw if WS.sub(" ", proof.get(c, "")).strip() == WS.sub(" ", proof.get(qn, "")).strip()]
    stats["any_twin_proof_byte_equal"] += bool(eqp)
    recur[min(len(tw), 20)] += 1
    tmpl[local(qn)] += 1
    if len(ex) < 12 and same_local and eqp:
        ex.append({"test": qn, "twin": same_local[0], "n_trainable_twins": len(tw),
                   "proof_chars": len(proof.get(qn, ""))})
out = {"stats": dict(stats), "n_trainable_twins_hist(capped20)": dict(sorted(recur.items())),
       "distinct_local_names": len(tmpl), "top_local_names": tmpl.most_common(15), "examples": ex}
(T / "s8_helper_copies.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))

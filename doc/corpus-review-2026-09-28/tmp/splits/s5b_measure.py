"""Step 5b (splits lane): per held-out split, what a held-out row IS once its train-side twins are known.

Mutually exclusive row categories, first match wins, against the TRAINABLE set (3-way train side):
  recall        a trainable twin with statement J >= 0.9 AND proof J >= 0.9 (build shingles)
  shim_slot     a theorem shim whose own solution is trainable (statement twin; its gold proof is a
                pointer to a BASE slot stating the target itself)
  stmt_only     another statement twin, proof different
  degenerate    no twin; the gold proof is one trivial closer (atlas is_degenerate)
  clean         none of the above
Also: per exclusive twin class, how many carry a proof twin.  Both statement bases (A build, B body).
"""
import json, pickle, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import SPLIT_NAMES, jaccard, shingles

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
ROLE = {1: "solution", 2: "helper", 3: "shim", 4: "definition", 5: "mathlib"}
asg = json.loads((S / "splits.json").read_text())["assignment"]
decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
aj = json.loads((S / "atlas.json").read_text())
z = np.load(S / "atlas.npz")
role_c, sk_c, deg_c = z["role"], z["solution_key"], z["is_degenerate"]
sktab = aj["tables"]["solution_key"]
rows_of = defaultdict(list)
for i, nm in enumerate(decls):
    rows_of[nm].append(i)
proof = pickle.load((T / "s1_proof_meta.pkl").open("rb"))["proof"]
fx = json.loads(Path("tests/fixtures/eval_populations.json").read_text())["populations"]
trainable = {n for n, a in asg.items() if all(a[s] == "train" for s in SPLIT_NAMES)}
_ps = {}


def ps(n):
    s = _ps.get(n)
    if s is None:
        s = _ps[n] = shingles(proof.get(n, ""))
    return s


def attrs(n):
    i = rows_of[n][0]
    k = int(sk_c[i])
    return ROLE.get(int(role_c[i])), (sktab[k] if k >= 0 else ""), int(deg_c[i])


def cls(a, b):
    ra, ka, _ = attrs(a); rb, kb, _ = attrs(b)
    if ka and ka == kb:
        return "shim<->own_solution" if {ra, rb} == {"shim", "solution"} else "same_family"
    fa, fb = ra != "mathlib", rb != "mathlib"
    if fa and fb:
        return "flt_cross_family"
    return "flt<->mathlib" if fa != fb else "mathlib<->mathlib"


PRI = ["shim<->own_solution", "same_family", "flt<->mathlib", "flt_cross_family", "mathlib<->mathlib"]
out = {}
for basis in ("A", "B"):
    d = pickle.load((T / f"s4_twins_{basis}.pkl").open("rb"))
    names = d["names"]
    tw = {names[q]: [(names[c], j) for c, j in lst if names[c] in trainable]
          for q, lst in d["twins"].items()}
    pops = {s: {n for n, a in asg.items() if a[s] == "test"} for s in SPLIT_NAMES}
    pops["union"] = set().union(*pops.values())
    pops["frozen_eval_heldout600"] = {n for n in fx["heldout600"]["names"] if n in asg}
    pops["frozen_eval_pinned200"] = {n for n in fx["pinned200"]["names"] if n in asg}
    res = {}
    for pop, mem in pops.items():
        cat_rows, cat_names = Counter(), Counter()
        per_cls = defaultdict(lambda: [0, 0])      # exclusive class -> [names, with proof twin]
        by_role = defaultdict(Counter)
        for n in mem:
            r, k, deg = attrs(n)
            lst = tw.get(n, [])
            prf = any(jaccard(ps(n), ps(c)) >= 0.9 for c, _ in lst)
            cs = {cls(n, c) for c, _ in lst}
            if lst:
                top = next(p for p in PRI if p in cs)
                per_cls[top][0] += 1
                per_cls[top][1] += prf
            if lst and prf:
                cat = "recall"
            elif lst and "shim<->own_solution" in cs and r == "shim":
                cat = "shim_slot"
            elif lst:
                cat = "stmt_only"
            elif deg:
                cat = "degenerate"
            else:
                cat = "clean"
            cat_names[cat] += 1
            cat_rows[cat] += len(rows_of[n])
            by_role[r][cat] += len(rows_of[n])
        nrows = sum(cat_rows.values())
        res[pop] = {"n_names": len(mem), "n_rows": nrows,
                    "rows": dict(cat_rows.most_common()),
                    "rows_frac": {k: round(v / nrows, 4) for k, v in cat_rows.most_common()},
                    "names": dict(cat_names.most_common()),
                    "exclusive_class_names_and_proof_twins": {k: v for k, v in per_cls.items()},
                    "rows_by_role": {k: dict(v.most_common()) for k, v in by_role.items()}}
        print(basis, pop, json.dumps(res[pop]), flush=True)
    out[basis] = res
(T / "s5b_measure.json").write_text(json.dumps(out, indent=1) + "\n")

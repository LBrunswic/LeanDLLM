"""Step 5 (splits lane): WHAT the cross-boundary near-twins are, and whether the PROOF is shared too.

Reads s4_twins_{A,B}.pkl (every held-out name's twins at Jaccard >= 0.9, any side), keeps twins that
are TRAINABLE (train-side in all three splits — what a run trains on), and classifies each pair by
atlas role / library / solution_key (the FLT problem). Proof test: the build's `shingles` over each
name's first-wins `proof_source` (s1), Jaccard >= 0.9, plus whitespace-normalised equality.
Also scores the frozen eval populations (tests/fixtures/eval_populations.json) the same way.
"""
import json, pickle, random, re, sys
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
first_row, rows_of = {}, defaultdict(list)
for i, nm in enumerate(decls):
    first_row.setdefault(nm, i)
    rows_of[nm].append(i)
meta = pickle.load((T / "s1_proof_meta.pkl").open("rb"))
proof = meta["proof"]
stmts = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
fx = json.loads(Path("tests/fixtures/eval_populations.json").read_text())["populations"]
WS = re.compile(r"\s+")


def attrs(nm):
    i = first_row[nm]
    k = int(sk_c[i])
    return ROLE.get(int(role_c[i]), "?"), (sktab[k] if k >= 0 else ""), int(deg_c[i])


def pclass(a, b):
    ra, ka, _ = attrs(a); rb, kb, _ = attrs(b)
    if ka and ka == kb:
        return "shim<->own_solution" if {ra, rb} == {"shim", "solution"} else f"same_family:{ra}<->{rb}"
    fa, fb = ra != "mathlib", rb != "mathlib"
    if fa and fb:
        return f"flt_cross_family:{ra}<->{rb}"
    if fa != fb:
        return f"flt<->mathlib:{ra if fa else rb}"
    return "mathlib<->mathlib"


_psh = {}


def psh(nm):
    s = _psh.get(nm)
    if s is None:
        s = _psh[nm] = shingles(proof.get(nm, ""))
    return s


def proof_twin(a, b):
    pa, pb = WS.sub(" ", proof.get(a, "")).strip(), WS.sub(" ", proof.get(b, "")).strip()
    return pa == pb, jaccard(psh(a), psh(b))


PRI = ["shim<->own_solution", "same_family", "flt<->mathlib", "flt_cross_family", "mathlib<->mathlib"]


def top(classes):
    for p in PRI:
        for c in classes:
            if c.startswith(p):
                return p
    return "?"


out = {"corpus_id": json.loads((S / "manifest.json").read_text())["corpus_id"]}
random.seed(20260928)
for basis in ("A", "B"):
    d = pickle.load((T / f"s4_twins_{basis}.pkl").open("rb"))
    names, twins = d["names"], d["twins"]
    trainable = {n for n, a in asg.items() if all(a[s] == "train" for s in SPLIT_NAMES)}
    res = {}
    pops = {s: {n for n, a in asg.items() if a[s] == "test"} for s in SPLIT_NAMES}
    pops["union"] = set().union(*pops.values())
    pops["frozen_eval_heldout600"] = {n for n in fx["heldout600"]["names"] if n in asg}
    pops["frozen_eval_pinned200"] = {n for n in fx["pinned200"]["names"] if n in asg}
    tw_by_name = {}
    for q, lst in twins.items():
        tw_by_name[names[q]] = [(names[c], j) for c, j in lst if names[c] in trainable]
    for pop, members in pops.items():
        nrows = sum(len(rows_of[n]) for n in members)
        hit, hit_rows, excl, nonexcl, by_role = 0, 0, Counter(), Counter(), defaultdict(Counter)
        ptw_eq, ptw_j, stmt_only = 0, 0, 0
        role_tot = Counter(attrs(n)[0] for n in members)
        examples = defaultdict(list)
        for n in sorted(members):
            tw = tw_by_name.get(n, [])
            if not tw:
                continue
            hit += 1
            hit_rows += len(rows_of[n])
            cls = {pclass(n, c) for c, _ in tw}
            t = top(cls)
            excl[t] += 1
            for c in cls:
                nonexcl[c.split(":")[0]] += 1
            by_role[attrs(n)[0]][t] += 1
            eq = jj = False
            for c, j in tw:
                e, pj = proof_twin(n, c)
                eq |= e
                jj |= pj >= 0.9
            ptw_eq += eq; ptw_j += jj; stmt_only += not jj
            if len(examples[t]) < 6 and random.random() < 0.02 or len(examples[t]) < 2:
                c, j = max(tw, key=lambda x: x[1])
                e, pj = proof_twin(n, c)
                examples[t].append({"test": n, "test_role": attrs(n)[0], "twin": c,
                                    "twin_role": attrs(c)[0], "stmt_j": round(j, 4),
                                    "proof_equal": e, "proof_j": round(pj, 4), "n_twins": len(tw)})
        res[pop] = {"n_names": len(members), "n_rows": nrows, "names_with_trainable_twin": hit,
                    "frac_names": round(hit / len(members), 6) if members else 0.0,
                    "rows_with_trainable_twin": hit_rows,
                    "frac_rows": round(hit_rows / nrows, 6) if nrows else 0.0,
                    "by_class_exclusive": dict(excl.most_common()),
                    "by_class_nonexclusive": dict(nonexcl.most_common()),
                    "test_role_totals": dict(role_tot.most_common()),
                    "by_test_role": {k: dict(v.most_common()) for k, v in by_role.items()},
                    "proof_also_equal": ptw_eq, "proof_also_j09": ptw_j,
                    "statement_only_twin": stmt_only, "examples": dict(examples)}
        print(basis, pop, {k: v for k, v in res[pop].items() if k not in ("examples", "by_test_role")},
              flush=True)
    out[basis] = res
(T / "s5_classify.json").write_text(json.dumps(out, indent=1) + "\n")
print("done")

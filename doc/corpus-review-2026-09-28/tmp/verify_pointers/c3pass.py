"""c3pass: field-notation references (first_piece = 0 after a `.`) by kernel kind, joined to deps.

Per row: top constants, module-prefix class, reviewer 05's definition variants, and the
"proof whose only constants are such references" population."""
import json, pickle, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
KINDS = None
ROWNAMES = None


def pkg(mod):
    if not mod:
        return "?"
    head = mod.split(".", 1)[0]
    if head in ("Init", "Std", "Lean"):
        return "core"
    if head in ("Batteries", "Aesop", "Qq", "Plausible", "ImportGraph", "ProofWidgets", "LeanSearchClient"):
        return "deps"
    if head == "Mathlib":
        return "mathlib"
    return "flt"


def work(k):
    rows = pickle.load(open(HERE / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    top_thm = Counter()
    top_def = Counter()
    top_proj = Counter()
    rows_thm_by_pkg = Counter()
    refs_thm_by_pkg = Counter()
    v = Counter()
    only_rows = []
    only_rows_strict = []
    for r in rows:
        src = r["proof_source"] or ""
        stmt = r["stmt_source"] or ""
        deps = set(r["deps"] or ())
        pr, sr = L.refs_of(r["ord"])
        fp1_proof = {c for a, b, c, fp in pr if fp == 1}
        fp1_any = fp1_proof | {c for a, b, c, fp in sr if fp == 1}
        seen_pkg = set()
        n_thm_field_proof_notdeps = 0
        r05a = r05b = r05c = 0
        proof_consts_other = 0   # proof refs that are NOT (field-notation & not in deps)
        proof_field_notdeps = 0
        for a, b, c, fp in pr:
            is_field = fp == 0 and a > 0 and src[a - 1] == "." and a >= 2 and \
                (L.is_id_char(src[a - 2]) or src[a - 2] in ")]}⟩»'!?`")
            is_dot = fp == 0 and a > 0 and src[a - 1] == "."
            kd = KINDS.get(c)
            kind = kd[0] if kd else "?"
            isthm = kind == "thm"
            if is_dot and c not in deps:
                proof_field_notdeps += 1
            else:
                proof_consts_other += 1
            if is_field and c not in deps:
                if isthm:
                    n_thm_field_proof_notdeps += 1
                    top_thm[c] += 1
                    p = pkg(kd[6] if kd else "")
                    refs_thm_by_pkg[p] += 1
                    seen_pkg.add(p)
                elif kd and kd[1]:
                    top_proj[c] += 1
                else:
                    top_def[c] += 1
            # reviewer 05 variants: proof field-notation theorem refs, const is a v5c row
            if is_field and isthm and c in ROWNAMES:
                if c not in fp1_any:
                    r05a += 1
                if c not in fp1_proof:
                    r05b += 1
                if c not in deps:
                    r05c += 1
        for p in seen_pkg:
            rows_thm_by_pkg[p] += 1
        v["rows_thm_field_proof_notdeps"] += n_thm_field_proof_notdeps > 0
        v["refs_thm_field_proof_notdeps"] += n_thm_field_proof_notdeps
        for nm, x in (("r05_not_fp1_any", r05a), ("r05_not_fp1_proof", r05b), ("r05_not_in_deps", r05c)):
            v["refs_" + nm] += x
            v["rows_" + nm] += x > 0
        # ONLY content: the proof has >=1 constant reference, and every one of them is a `.`-reference
        # to a constant outside BASE (so the model is handed nothing to select for the proof)
        if pr and proof_consts_other == 0 and proof_field_notdeps > 0:
            only_rows.append(r["row"])
            if not deps:
                only_rows_strict.append(r["row"])
    return {"top_thm": top_thm, "top_def": top_def, "top_proj": top_proj, "rows_thm_by_pkg": rows_thm_by_pkg,
            "refs_thm_by_pkg": refs_thm_by_pkg, "v": v, "only": only_rows, "only_strict": only_rows_strict}


if __name__ == "__main__":
    t0 = time.time()
    KINDS = pickle.load(open(HERE / "kinds_fp0.pkl", "rb"))
    ROWNAMES = frozenset(L.reader().decls)
    tot = {k: Counter() for k in ("top_thm", "top_def", "top_proj", "rows_thm_by_pkg", "refs_thm_by_pkg", "v")}
    only, only_s = [], []
    with Pool(12) as p:
        for out in p.imap_unordered(work, range(48)):
            for k in tot:
                tot[k].update(out[k])
            only += out["only"]
            only_s += out["only_strict"]
    res = {"v": dict(tot["v"]), "rows_thm_by_pkg": dict(tot["rows_thm_by_pkg"]),
           "refs_thm_by_pkg": dict(tot["refs_thm_by_pkg"]),
           "top_thm": tot["top_thm"].most_common(40), "top_def": tot["top_def"].most_common(25),
           "top_proj": tot["top_proj"].most_common(25),
           "only_rows": len(only), "only_rows_emptybase": len(only_s),
           "only_examples": sorted(only)[:40], "only_emptybase_examples": sorted(only_s)[:40],
           "elapsed": round(time.time() - t0, 1)}
    json.dump(res, open(HERE / "c3pass.json", "w"), indent=1, ensure_ascii=False)
    json.dump({"only": sorted(only), "only_emptybase": sorted(only_s)}, open(HERE / "c3_only_rows.json", "w"))
    print(json.dumps({k: res[k] for k in ("v", "rows_thm_by_pkg", "refs_thm_by_pkg", "only_rows",
                                          "only_rows_emptybase", "elapsed")}, indent=1))
    print("top_thm", res["top_thm"][:30])
    print("top_def", res["top_def"][:15])
    print("top_proj", res["top_proj"][:15])

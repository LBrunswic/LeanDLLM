"""c3sample: seeded hand-check sample for claim 3.
mode 'refs' : random (row, ref) pairs from proof field-notation THEOREM refs outside deps — shows the
             source context AND the model's decoded proof stream (pointers ⟦Pj⟧), so "spelled out, no
             slot" can be checked by eye.
mode 'only' : random rows whose proof's every constant is a `.`-reference outside BASE."""
import json, pickle, random, sys
from collections import defaultdict
import numpy as np

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L

HERE = "/data/scmd/scratch/v5c-review/tmp/verify_pointers"
mode, k, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rng = random.Random(seed)
KINDS = pickle.load(open(f"{HERE}/kinds_fp0.pkl", "rb"))
meta = json.load(open(f"{HERE}/rows/prep_meta.json"))
bounds = meta["bounds"]


def rec(i):
    c = int(np.searchsorted(bounds, i, side="right") - 1)
    for r in pickle.load(open(f"{HERE}/rows/chunk_{c:02d}.pkl", "rb")):
        if r["row"] == i:
            return r


def model_view(i):
    ex = L.reader().example(i)
    out = []
    for x in [L.decode_marked(ex["proof"])]:
        out.append(L._MARK.sub(lambda m: f"⟦P{m.group(1)}⟧", x))
    return out[0]


if mode == "refs":
    n_rows = len(L.reader())
    got = 0
    tried = 0
    while got < k and tried < 5000:
        tried += 1
        i = rng.randrange(n_rows)
        r = rec(i)
        src = r["proof_source"] or ""
        deps = set(r["deps"] or ())
        pr, sr = L.refs_of(r["ord"])
        cands = [(a, b, c) for a, b, c, fp in pr if fp == 0 and a >= 2 and src[a - 1] == "."
                 and (L.is_id_char(src[a - 2]) or src[a - 2] in ")]}⟩»'!?`") and c not in deps
                 and KINDS.get(c, ("?",))[0] == "thm"]
        if not cands:
            continue
        a, b, c = rng.choice(cands)
        got += 1
        mv = model_view(i)
        w = src[a:b]
        # locate the same spelled text in the model stream near the same relative place
        print(f"\n[{got}] row {i} {r['full_name'][:100]} [{r['lib']}] const={c} written='.{w}' n_deps={len(deps)}")
        print("   SRC  : " + src[max(0, a - 70):b + 30].replace("\n", "⏎"))
        j = mv.find("." + w)
        print("   MODEL: " + (mv[max(0, j - 70):j + len(w) + 31].replace("\n", "⏎") if j >= 0 else "(not found verbatim)"))
elif mode == "only":
    only = json.load(open(f"{HERE}/c3_only_rows.json"))
    pool = only[sys.argv[4]] if len(sys.argv) > 4 else only["only"]
    for n_, i in enumerate(rng.sample(pool, min(k, len(pool)))):
        r = rec(i)
        pr, sr = L.refs_of(r["ord"])
        print(f"\n[{n_}] row {i} {r['full_name'][:100]} [{r['lib']}] deps={r['deps'][:6]}{'…' if len(r['deps'])>6 else ''}")
        print("   proof refs: " + ", ".join(f"{c}@{a}" for a, b, c, fp in pr)[:300])
        print("   MODEL PROOF: " + model_view(i)[:400].replace("\n", "⏎"))

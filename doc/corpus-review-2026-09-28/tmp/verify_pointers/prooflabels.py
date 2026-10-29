"""prooflabels: REFERENCE-BACKED proof pointers that sit on a structure-instance field label written at
line start (`where`-style `  toFun x := …`), which the reference path's label tests
(`_is_alternative_label`, `_is_binding_before_assign`, align.py:573-576) do not cover."""
import json, pickle, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L
from tgtlabels import where_field

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")


def work(k):
    rows = pickle.load(open(HERE / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    rd = L.reader()
    c = Counter()
    eg = []
    for r in rows:
        src = r["proof_source"] or ""
        if ":=" not in src:
            continue
        occ, ok, _ = L.align(src, L.decode_marked(rd.example(r["row"])["proof"]), r["deps"])
        if not ok:
            continue
        pr, _sr = L.refs_of(r["ord"])
        hit = False
        for j, s, e, w in occ:
            if not any(a < e and s < b and cst == r["deps"][j] for a, b, cst, fp in pr):
                continue                                   # unbacked: counted in claims 1-2
            if where_field(src, s, e):
                c["occ"] += 1
                hit = True
                if len(eg) < 8:
                    eg.append((r["row"], r["deps"][j], src[max(0, s - 40):e + 40]))
        c["rows"] += hit
    return c, eg


if __name__ == "__main__":
    t0 = time.time()
    C, E = Counter(), []
    with Pool(12) as p:
        for c, eg in p.imap_unordered(work, range(48)):
            C.update(c)
            E += eg
    res = {"counts": dict(C), "examples": E[:10], "elapsed": round(time.time() - t0, 1)}
    json.dump(res, open(HERE / "prooflabels.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))

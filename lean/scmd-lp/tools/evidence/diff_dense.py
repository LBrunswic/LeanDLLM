"""Differential harness for `Scmd.Verify.DenseGuardInvariantClaim` (#21): the text guard before and after
the verifier's dense-name inversion (`--dense-names derive`, `scmd.lean.v5e_dense.invert_candidates` ->
scmd-bench's `scmdb.dense_invert`, the External's `W.invert`).

Two parts.

1. NAME SCAN (`--names-out DIR`): streams the release's `text/rows.jsonl` and writes every distinct local name
   the text layer carries — the served (dense) names of `proof_locals` / `stmt_locals`, and both sides of every
   `renamed` pair (the author's original binder name -> its canonical name) — one per line, to
   `DIR/dense_names.txt` and `DIR/renamed_originals.txt`, with Python's `text_guard` verdict counted on each.
   The files are then fed through `diff_textguard.py --names` so Lean's `textGuard` reads them too.
2. INVERSION (`--out`): for a seeded sample of `ok` rows whose served proof carries a canonical local, the
   served proof and seeded variants that put a forbidden token next to a local (`x₁.sorry`, `(x₁)native`,
   `«x₁»`, a trailing `sorry`, a leading `#eval`, `+ native` in a comment, an `x₁'`/`x₁!` suffix) are inverted
   by `invert_candidates` exactly as `v5e-verify --dense-names derive` calls it (the pinned scmd-bench
   checkout, the release), and one line per candidate is written:
       hex(drawn) TAB hex(sent) TAB kind TAB n_subst TAB only_locals(0/1) TAB py_drawn TAB py_sent
   `only_locals` says the two texts differ only inside canonical-local tokens (`[xh][₀-₉]+`); `py_*` is
   Python's guard verdict (`-` for none).

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        tools/evidence/diff_dense.py --rows 1500 --names-out /data/scmd/scratch/lp2-evidence/dense \
        --out /data/scmd/scratch/lp2-evidence/dense/inversion.tsv
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

RELEASE = "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"
SCMD_BENCH = "/home/maxbrain/scmd-bench-lead/v6-wpd"
LOCAL = re.compile(r"[xh][₀-₉]+")


def hx(s: str) -> str:
    return s.encode("utf-8").hex()


def variants(proof: str, rng: random.Random) -> list[str]:
    m = LOCAL.search(proof)
    out = [proof, proof + "\n  sorry", "#eval 0\n" + proof, proof + " -- + native"]
    if m:
        a, b = m.span()
        loc = proof[a:b]
        for rep in (loc + ".sorry", "(" + loc + ")native", "«" + loc + "»", loc + "'", loc + "!", loc + " extern"):
            out.append(proof[:a] + rep + proof[b:])
    rng.shuffle(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=RELEASE)
    ap.add_argument("--scmd-bench", default=SCMD_BENCH)
    ap.add_argument("--rows", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=20261024)
    ap.add_argument("--names-out", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.lean import v5e_dense as VD
    from scmd.lean.v5e_verify import Target, text_guard

    t0 = time.time()
    rng = random.Random(a.seed)
    dense_names: set[str] = set()
    originals: set[str] = set()
    sample: list[dict] = []
    seen = 0
    with open(Path(a.release) / "text" / "rows.jsonl", "rb") as fh:
        for line in fh:
            r = json.loads(line)
            for key in ("proof_locals", "stmt_locals"):
                for loc in r.get(key) or ():
                    dense_names.add(str(loc[3]))
            for pair in r.get("renamed") or ():
                originals.add(str(pair[0]))
                dense_names.add(str(pair[1]))
            if r.get("status") == "ok" and r.get("proof") and LOCAL.search(r["proof"]):
                seen += 1
                if len(sample) < a.rows:
                    sample.append(r)
                else:
                    j = rng.randrange(seen)
                    if j < a.rows:
                        sample[j] = r
    t_scan = time.time() - t0
    names_meta = {}
    if a.names_out:
        d = Path(a.names_out)
        d.mkdir(parents=True, exist_ok=True)
        (d / "dense_names.txt").write_text("\n".join(sorted(dense_names)) + "\n", encoding="utf-8")
        (d / "renamed_originals.txt").write_text("\n".join(sorted(originals)) + "\n", encoding="utf-8")
        names_meta = {"dense_names": len(dense_names),
                      "dense_names_python_refused": sorted(n for n in dense_names if text_guard(n)),
                      "dense_names_noncanonical": sorted(n for n in dense_names if not LOCAL.fullmatch(n))[:50],
                      "renamed_originals": len(originals),
                      "renamed_originals_python_refused": sorted(n for n in originals if text_guard(n))}
    layer = Scmdb5Layer(a.release)
    cands = []
    for r in sample:
        c = int(r["c"])
        t = Target(str(c), c, str(r["module"]), tuple(layer.parts(c)))
        for v in variants(r["proof"], rng):
            cands.append((t, v))
    t1 = time.time()
    res = VD.invert_candidates(cands, scmd_bench=a.scmd_bench, release=a.release)
    t_inv = time.time() - t1
    kinds: dict[str, int] = {}
    n_only = n_flip = 0
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="ascii") as fh:
        fh.write(f"# diff_dense release={a.release} scmd_bench={a.scmd_bench} rows={len(sample)} "
                 f"candidates={len(cands)}\n")
        for (t, drawn), (sent, info) in zip(cands, res):
            only = LOCAL.sub("L", drawn) == LOCAL.sub("L", sent)
            gd, gs = text_guard(drawn), text_guard(sent)
            kinds[info["kind"]] = kinds.get(info["kind"], 0) + 1
            n_only += int(only)
            n_flip += int((gd is None) != (gs is None))
            fh.write("\t".join([hx(drawn), hx(sent), info["kind"], str(info["n_subst"]), "1" if only else "0",
                                "-" if gd is None else gd, "-" if gs is None else gs]) + "\n")
    meta = {"out": str(out), "rows_with_locals": seen, "rows": len(sample), "candidates": len(cands),
            "kinds": kinds, "substituted": sum(1 for _, i in res if i["n_subst"] > 0),
            "only_locals": n_only, "python_guard_flips": n_flip, **names_meta,
            "seconds": {"scan": t_scan, "invert": t_inv, "total": time.time() - t0}}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in meta.items() if not isinstance(v, list)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""THE CROSS-CARD CONTROL ON THE v6 READ PATH: is a 5080 draw a 4090 draw, and if not, how far apart?

NOT A GATED MEASUREMENT. It writes no `measurements.json` and no campaign file; it reads two v5e-draw
jobs and their verdicts and prints (and with `--out`, writes) the comparison. `doc/xhost-control.md`
is the design and `tools/measure/xhost_control.py` the same read on `sampler_screen`'s format; the
statistics below are that tool's, line for line, so the two numbers mean the same thing.

WHY (the maintainer's ruling, 2026-11-10, option (a)). [S50]'s 1x reads put A0/A1/A4/A8 on 4090s and
A2/A5 on ws-rtx5080-top's 5080. A2's probe (A1's first 8 targets x 160 on the 5080 against node1's
4090, torch 2.11 both) reproduced 298 of 1,280 records: a 5080 draws a NEW sample. So the 4090-vs-5080
term every cross-class pair carries is measured here, on A1's 1x checkpoint: its mathlib headline
re-drawn on the 5080 at n = 64, against node1's own 4090 headline (n = 160) cut to its first 64 draws.

WHY THE CUT IS A PAIRING. v5e-draw seeds one generator per TARGET (`target_seed(draw_seed, key)`) and
draws it batch by batch, so on one card draws 0..63 of an n = 64 job ARE draws 0..63 of an n = 160 job
(same seed, same batch, same stream). Across cards the same (target, draw) is the same INTENDED draw,
and a difference is the card. Two things break that and are reported, never hidden: a draw whose
recorded `batch` is not the job's (`--oom-halve` re-drew the target smaller), and a target missing
from either side (refused).

THE TWO TIERS. (1) record identity per (target, draw < n): `proof_sha` and the emitted `ids`. All
equal: the cards agree exactly and the term is zero. (2) otherwise the verified pass@k: per target
from the `n` draws on each side, paired over targets, BOOTSTRAPPED OVER TARGETS (64 draws of one
theorem are 64 looks at one problem), Holm across the k family, and McNemar exact on `solved` (any of
the n draws accepted).

    python tools/measure/xhost_v6_read.py \\
        --ref-draws /data/scmd/data/s50_v1/draws/a1/seed1/epoch30/mathlib \\
        --ref-verdicts /data/scmd/data/s50_v1/verdicts/a1/seed1/epoch30/mathlib.jsonl \\
        --cand-draws /data/scmd/scratch/v6/science/xhost/a1-top-gpu1-n64 \\
        --cand-verdicts /data/scmd/scratch/v6/science/xhost/a1-top-gpu1-n64.verdicts.jsonl \\
        --n 64 --out /data/scmd/scratch/v6/science/xhost/a1-top-gpu1-n64.read.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from math import comb
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))


def _job(d: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    from scmd.eval.v5e_draw import read_draws

    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    return man, list(read_draws(d / "draws.jsonl"))


def _cut(draws: list[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    return [x for x in draws if int(x["draw"]) < n]


def tier1(ref: list[dict[str, Any]], cand: list[dict[str, Any]], *, batch_ref: int,
          batch_cand: int) -> dict[str, Any]:
    """Record identity over the shared (target, draw), and every draw drawn at a smaller batch."""
    a = {(x["target"], int(x["draw"])): x for x in ref}
    b = {(x["target"], int(x["draw"])): x for x in cand}
    shared = sorted(set(a) & set(b))
    same_text = sum(1 for k in shared if a[k].get("proof_sha") == b[k].get("proof_sha"))
    same_ids = sum(1 for k in shared if a[k].get("ids") == b[k].get("ids"))
    halved = {"ref": sum(1 for x in ref if int(x.get("batch", batch_ref)) != batch_ref),
              "cand": sum(1 for x in cand if int(x.get("batch", batch_cand)) != batch_cand)}
    return {"n_pairs": len(shared), "only_ref": len(set(a) - set(b)), "only_cand": len(set(b) - set(a)),
            "same_proof_sha": same_text, "same_ids": same_ids,
            "identical": bool(shared) and same_ids == len(shared) and len(a) == len(b) == len(shared),
            "draws_at_a_smaller_batch": halved}


def tier2(ref: dict[str, list[bool]], cand: dict[str, list[bool]], *, ks: list[int], n_boot: int,
          boot_seed: int) -> dict[str, Any]:
    """`xhost_control._verified_compare`, on `{target: [accepted per draw]}`: same bootstrap over
    targets, same Holm, same McNemar."""
    from scmd.common.rng import python_random
    from scmd.eval.passk import pass_at_k

    keys = sorted(set(ref) & set(cand))
    if not keys:
        raise SystemExit("no target is present on both sides")
    rng = python_random(boot_seed)
    boots = [[rng.choice(keys) for _ in keys] for _ in range(n_boot)]

    # each target's pass@k once per side (the resamples re-weight targets, never re-estimate them)
    memo = {(id(tg), k): {t: pass_at_k(len(tg[t]), sum(tg[t]), k) for t in keys}
            for tg in (ref, cand) for k in ks}

    def at(tg: dict[str, list[bool]], ts: list[str], k: int) -> float:
        pk = memo[(id(tg), k)]
        return statistics.fmean(pk[t] for t in ts)

    rows = []
    for k in ks:
        d = at(cand, keys, k) - at(ref, keys, k)
        ds = sorted(at(cand, bt, k) - at(ref, bt, k) for bt in boots)
        lo, hi = ds[int(0.025 * len(ds))], ds[int(0.975 * len(ds)) - 1]
        side = min(sum(1 for x in ds if x <= 0), sum(1 for x in ds if x >= 0)) / len(ds)
        rows.append({"k": k, "ref": round(at(ref, keys, k), 6), "cand": round(at(cand, keys, k), 6),
                     "delta": round(d, 6), "ci95_lo": round(lo, 6), "ci95_hi": round(hi, 6),
                     "p_raw": round(min(1.0, 2 * side), 6)})
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p_raw"])
    m, run = len(rows), 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * rows[i]["p_raw"])
        rows[i]["p_holm"] = round(min(1.0, run), 6)
    b = sum(1 for t in keys if any(ref[t]) and not any(cand[t]))
    c = sum(1 for t in keys if any(cand[t]) and not any(ref[t]))
    nn = b + c
    p_mc = min(1.0, 2 * sum(comb(nn, i) for i in range(min(b, c) + 1)) / 2 ** nn) if nn else 1.0
    return {"n_targets": len(keys), "only_ref": len(set(ref) - set(cand)), "only_cand": len(set(cand) - set(ref)),
            "rows": rows, "mcnemar_solved_p": round(p_mc, 6), "solved_ref_only": b, "solved_cand_only": c,
            "surviving_holm_0.05": [r["k"] for r in rows if r["p_holm"] < 0.05]}


def accepted(draws: list[dict[str, Any]], verdicts: Any) -> dict[str, list[bool]]:
    from scmd.eval.v5e_score import ACCEPTED, join

    per, _ = join(draws, verdicts)
    return {t: [v == ACCEPTED for v in vs] for t, vs in per.items()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref-draws", required=True)
    ap.add_argument("--ref-verdicts", required=True, action="append")
    ap.add_argument("--cand-draws", required=True)
    ap.add_argument("--cand-verdicts", required=True, action="append")
    ap.add_argument("--n", type=int, required=True, help="draws per target compared (both sides cut to < n)")
    ap.add_argument("--ks", default="1,2,4,8,16,32")
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--boot-seed", type=int, default=0)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    from scmd.lean.v5e_verify import read_verdicts

    rman, rdraws = _job(Path(a.ref_draws))
    cman, cdraws = _job(Path(a.cand_draws))
    for name, man in (("ref", rman), ("cand", cman)):
        if int((man.get("draw") or {}).get("n", 0)) < a.n:
            raise SystemExit(f"{name}: drew n = {(man.get('draw') or {}).get('n')} < --n {a.n}")
    same = ("arm", "seed", "view_id", "population_sha", "checkpoint")
    diff = {k: (rman.get(k), cman.get(k)) for k in same if rman.get(k) != cman.get(k)}
    sampler_ref = {k: v for k, v in (rman.get("draw") or {}).items() if k != "n"}
    sampler_cand = {k: v for k, v in (cman.get("draw") or {}).items() if k != "n"}
    if diff or sampler_ref != sampler_cand or rman.get("sampler") != cman.get("sampler"):
        raise SystemExit(f"the two jobs are not the same draw on two cards: {diff or ''} "
                         f"{'' if sampler_ref == sampler_cand else (sampler_ref, sampler_cand)}"
                         f"{'' if rman.get('sampler') == cman.get('sampler') else ' (sampler differs)'}")
    rdraws, cdraws = _cut(rdraws, a.n), _cut(cdraws, a.n)
    batch = int((rman.get("draw") or {}).get("batch", 0))
    t1 = tier1(rdraws, cdraws, batch_ref=batch, batch_cand=batch)
    rv, _, _ = read_verdicts(a.ref_verdicts)
    cv, _, _ = read_verdicts(a.cand_verdicts)
    t2 = tier2(accepted(rdraws, rv), accepted(cdraws, cv), ks=[int(x) for x in a.ks.split(",") if x.strip()],
               n_boot=a.n_boot, boot_seed=a.boot_seed)
    out = {"format": "scmd-xhost-v6-read/1", "n": a.n,
           "ref": {"draws": a.ref_draws, "identity": rman.get("identity"), "draws_sha256": rman.get("draws_sha256")},
           "cand": {"draws": a.cand_draws, "identity": cman.get("identity"), "draws_sha256": cman.get("draws_sha256")},
           "tier1": t1, "tier2": t2}
    print(json.dumps({"tier1": t1}, indent=1))
    print(f"\n── tier 2: verified pass@k, paired over {t2['n_targets']} targets, n = {a.n} ──")
    print(f"{'k':>4} {'ref':>9} {'cand':>9} {'delta':>10} {'CI95':>22} {'p_raw':>8} {'p_Holm':>8}")
    for r in t2["rows"]:
        print(f"{r['k']:>4} {r['ref']:9.5f} {r['cand']:9.5f} {r['delta']:+10.5f} "
              f"[{r['ci95_lo']:+.5f},{r['ci95_hi']:+.5f}] {r['p_raw']:8.4f} {r['p_holm']:8.4f}")
    print(f"solved: ref-only {t2['solved_ref_only']} · cand-only {t2['solved_cand_only']} · "
          f"McNemar exact p = {t2['mcnemar_solved_p']:.4f}; surviving Holm at 0.05: "
          f"{t2['surviving_holm_0.05'] or 'NONE'}")
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

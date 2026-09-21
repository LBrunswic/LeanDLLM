"""THE CROSS-HOST CONTROL: does a second card reproduce a screen node1 already measured?

NOT A GATED MEASUREMENT. It writes no `measurements.json`, spawns no REPL and lives in
`tools/measure/` so that it is structurally incapable of producing a gated row.

WHY IT EXISTS. node1's 4090 went out for repair on 2026-08-24 and the owed GPU queue moved to a
borrowed card. One of its jobs — `bh-pilot-train` — fills the fourth cell of a 2x2 whose other
three (0.168307 / 0.285558 / 0.163704) were measured on node1. Read naively, its result would
confound "main memorises more" with "a different machine measured it". So an ALREADY-MEASURED cell
is re-run on the borrowed card and compared here.

WHAT MAKES THE COMPARISON TIGHT, AND IT IS A PROPERTY OF THE SCREEN RATHER THAN OF THIS TOOL.
`sampler_screen.py --per-draw-seed` seeds draw `d` from `(seed, d)` rather than from how far into
one stream the process got. So the same `(decl, draw)` on two hosts is the same intended draw, and
any difference between them is the machine — not scheduling, not ordering, not resume position.
`ids_sha` is the emitted id sequence's digest, so equality is byte-equality of what the model
produced, not a summary statistic agreeing by luck.

THE TWO TIERS, CHEAPEST FIRST.
  1. `ids_sha` equality per `(decl, draw)`. If every pair matches, the hosts agree exactly and
     nothing further is owed — in particular NO Lean time, because identical candidates verify
     identically by construction.
  2. If they differ, this prints how many and how far, and the answer is no longer free: the new
     candidates must go through `verify_pool.py` on node1 and the verified pass@32 compared against
     the committed number. This tool says which tier you are in; it does not decide for you.

A DIFFERENCE IS NOT AUTOMATICALLY A DEFECT and this tool does not call it one. Two cards with
different drivers can select different cuBLAS kernels, and a reduction-order change of 1e-7 can
flip an argmax at a genuinely tied position. What the count distinguishes is "a handful of ties
resolved differently" from "these are different models" — and only the second invalidates the 2x2.

    python tools/measure/xhost_control.py \\
        --reference /data/scmd/data/ceiling_v1/broad/pilot-ep88-heldout600 \\
        --candidate /data/scmd/data/ceiling_v1/broad/XHOST-pilot-ep88-heldout600
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

SCREEN_GLOB = "screen-*-C1_quota_over_eligible.jsonl"


def _load(d: Path) -> tuple[dict[tuple[str, str], dict[str, Any]], dict[str, Any]]:
    """`{(decl, draw): row}` plus the summary, or a SystemExit naming what is missing."""
    hits = sorted(d.glob(SCREEN_GLOB))
    if not hits:
        raise SystemExit(f"no {SCREEN_GLOB} under {d}")
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for ln in hits[0].read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        # `(decl, draw)` is the identity of an intended draw under `--per-draw-seed`. A duplicate
        # would mean the screen wrote the same draw twice, which `--resume` can do across a kill;
        # last-wins matches what a reader of the file would take.
        rows[(r["decl"], str(r["draw"]))] = r
    summary = {}
    s = d / hits[0].name.replace(f"-C1_quota_over_eligible.jsonl", "-summary.json")
    if s.exists():
        summary = json.loads(s.read_text(encoding="utf-8"))
    return rows, summary


def _verdict_targets(p: Path) -> dict[str, list[bool]]:
    """`{decl: [verified per draw]}` from a `verify_pool.py` output."""
    tg: dict[str, list[bool]] = {}
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            tg.setdefault(r["decl"], []).append(bool(r.get("verified")))
    return tg


def _verified_compare(args: Any) -> dict[str, Any]:
    """TIER 2: paired pass@k across hosts, bootstrapped over TARGETS and Holm-corrected.

    THE RESAMPLING UNIT IS THE TARGET, NEVER THE DRAW. 64 draws of one theorem are 64 looks at the
    same problem, so treating them as independent would shrink every interval by ~8x and manufacture
    significance the data does not carry. This is the same block-bootstrap `logit_error.py` uses,
    for the same reason.

    HOLM ACROSS THE `k` FAMILY, and it is not optional. Six values of `k` on ONE pair of runs is six
    chances to find a difference; reporting whichever clears 0.05 is the error the correction
    exists to prevent. The raw p is printed beside the adjusted one so the reader can see what the
    correction did rather than take it on trust.

    THE SIX STATISTICS ARE NESTED, WHICH CUTS THE OTHER WAY TOO. They are computed from the same
    draws, so if every delta shares a sign that agreement is NOT six independent confirmations and
    must not be read as one. The sign pattern is reported; no test is run on it.
    """
    import statistics

    from scmd.common.rng import python_random
    from scmd.eval.passk import pass_at_k

    ref = _verdict_targets(Path(args.verdicts_ref))
    cand = _verdict_targets(Path(args.verdicts_cand))
    keys = sorted(set(ref) & set(cand))
    if not keys:
        raise SystemExit("no target is present in both verdict files")

    rng = python_random(args.boot_seed)
    boots = [[rng.choice(keys) for _ in keys] for _ in range(args.n_boot)]

    def at(tg: dict[str, list[bool]], ks: list[str], k: int) -> float:
        return statistics.fmean(pass_at_k(len(tg[t]), sum(tg[t]), k) for t in ks)

    ks = [int(x) for x in args.ks.split(",") if x.strip()]
    rows = []
    for k in ks:
        d = at(cand, keys, k) - at(ref, keys, k)
        ds = sorted(at(cand, b, k) - at(ref, b, k) for b in boots)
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

    # McNemar on SOLVED — the binary "did any of the n draws verify", which is the quantity a
    # discordant-cell test can actually speak to.
    b = sum(1 for t in keys if any(ref[t]) and not any(cand[t]))
    c = sum(1 for t in keys if any(cand[t]) and not any(ref[t]))
    from math import comb
    n = b + c
    p_mc = min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0

    print(f"\n── tier 2: verified pass@k, paired over {len(keys)} targets ──")
    print(f"{'k':>4} {'node1':>9} {'borrowed':>9} {'delta':>10} "
          f"{'CI95':>22} {'p_raw':>8} {'p_Holm':>8}")
    for r in rows:
        print(f"{r['k']:>4} {r['ref']:9.5f} {r['cand']:9.5f} {r['delta']:+10.5f} "
              f"[{r['ci95_lo']:+.5f},{r['ci95_hi']:+.5f}] {r['p_raw']:8.4f} {r['p_holm']:8.4f}")
    print(f"\nsolved (any draw): node1-only {b} · borrowed-only {c} · McNemar exact p = {p_mc:.4f}")
    signs = {1 if r["delta"] > 0 else -1 if r["delta"] < 0 else 0 for r in rows}
    if len(signs) == 1:
        print(f"  every delta shares a sign ({'+' if 1 in signs else '-'}). The six statistics are")
        print("  NESTED on the same draws, so this is a pattern to note, not six confirmations.")
    surv = [r["k"] for r in rows if r["p_holm"] < 0.05]
    print(f"  surviving Holm at 0.05: {surv if surv else 'NONE'}")
    return {"n_targets": len(keys), "rows": rows, "mcnemar_solved_p": round(p_mc, 6),
            "solved_ref_only": b, "solved_cand_only": c,
            "surviving_holm_0.05": surv}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True, help="the out-dir measured on node1")
    ap.add_argument("--candidate", required=True, help="the out-dir measured on the borrowed host")
    ap.add_argument("--out", default="", help="write the verdict as JSON as well as printing it")
    # TIER 2, ADDED 2026-08-25 AFTER THE FIRST RUN CAME BACK DIVERGENT — and what was added is a
    # MEASUREMENT, not a loosening. The `ids_sha` thresholds above are exactly as pre-registered;
    # no bound moved after seeing the result, which is the move WR-20 refuses. What the first run
    # showed is that the tool's own tier-2 instruction ("verify and compare pass@32") had no
    # implementation, so the comparison would have been hand-rolled once and lost.
    ap.add_argument("--verdicts-ref", default="", help="tier 2: node1's verdicts.jsonl")
    ap.add_argument("--verdicts-cand", default="", help="tier 2: the borrowed host's verdicts")
    ap.add_argument("--ks", default="1,2,4,8,16,32")
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--boot-seed", type=int, default=0)
    args = ap.parse_args()

    ref, ref_s = _load(Path(args.reference))
    cand, cand_s = _load(Path(args.candidate))

    print(f"reference  {ref_s.get('host', '?'):32s} {len(ref):6d} rows  "
          f"run={ref_s.get('run', '?')} at_step={ref_s.get('at_step', '?')} "
          f"draws={ref_s.get('draws', '?')} n={ref_s.get('n_targets', '?')}")
    print(f"candidate  {cand_s.get('host', '?'):32s} {len(cand):6d} rows  "
          f"run={cand_s.get('run', '?')} at_step={cand_s.get('at_step', '?')} "
          f"draws={cand_s.get('draws', '?')} n={cand_s.get('n_targets', '?')}")

    # A protocol difference makes an ids_sha comparison meaningless rather than merely noisy, so it
    # is refused here instead of being reported as a disagreement between hosts.
    for k in ("run", "at_step", "draws", "seed", "steps", "temperature", "arm"):
        if ref_s.get(k) != cand_s.get(k):
            raise SystemExit(
                f"REFUSING to compare: {k!r} differs ({ref_s.get(k)!r} vs {cand_s.get(k)!r}). "
                "This is a different protocol, not a different host — fix the argv and re-run.")

    shared = sorted(set(ref) & set(cand))
    if not shared:
        raise SystemExit("no (decl, draw) key is present in both — nothing to compare")

    same = [k for k in shared if ref[k].get("ids_sha") == cand[k].get("ids_sha")]
    diff = [k for k in shared if ref[k].get("ids_sha") != cand[k].get("ids_sha")]
    frac = len(same) / len(shared)

    print(f"\ncompared   {len(shared):6d} shared (decl, draw) keys "
          f"[ref-only {len(set(ref) - set(cand))}, cand-only {len(set(cand) - set(ref))}]")
    print(f"identical  {len(same):6d}  ({frac:.6f})")
    print(f"differing  {len(diff):6d}")

    # The bucket mix is the screen's own summary of WHAT the draws were, so a shift there is the
    # readable form of "these are different models" — where a raw sha count is not.
    rb = Counter(ref[k].get("bucket") for k in shared)
    cb = Counter(cand[k].get("bucket") for k in shared)
    if rb != cb:
        print("\nbucket mix over the shared keys (ref -> cand):")
        for b in sorted(set(rb) | set(cb)):
            if rb[b] != cb[b]:
                print(f"   {b}: {rb[b]} -> {cb[b]}  ({cb[b] - rb[b]:+d})")
    else:
        print("\nbucket mix over the shared keys: IDENTICAL")

    verdict = ("EXACT" if not diff else
               "NEAR" if frac >= 0.99 else "DIVERGENT")
    print(f"\nverdict    {verdict}")
    if verdict == "EXACT":
        print("  The hosts produced byte-identical candidates. The 2x2 may be read across hosts,")
        print("  and no Lean time is owed — identical candidates verify identically.")
    elif verdict == "NEAR":
        print(f"  {len(diff)} of {len(shared)} draws differ. Consistent with tie-breaking under a")
        print("  different kernel selection rather than a different model, BUT NOT ESTABLISHED BY")
        print("  THIS TOOL: run the candidates through verify_pool.py on node1 and compare")
        print("  verified pass@32 against the committed number before reading the 2x2.")
    else:
        print("  Too many draws differ to attribute to tie-breaking. Do NOT read the 2x2 across")
        print("  hosts until the verified numbers are compared and the cause is understood.")

    passk: dict[str, Any] = {}
    if args.verdicts_ref and args.verdicts_cand:
        passk = _verified_compare(args)

    if args.out:
        Path(args.out).write_text(json.dumps({
            "_doc": "cross-host control: does a second card reproduce a screen node1 measured?",
            "reference_host": ref_s.get("host"), "candidate_host": cand_s.get("host"),
            "reference_dir": args.reference, "candidate_dir": args.candidate,
            "run": ref_s.get("run"), "at_step": ref_s.get("at_step"), "draws": ref_s.get("draws"),
            "n_shared": len(shared), "n_identical": len(same), "n_differing": len(diff),
            "identical_frac": round(frac, 6), "verdict": verdict,
            "bucket_ref": dict(rb), "bucket_cand": dict(cb),
            "verified": passk,
        }, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

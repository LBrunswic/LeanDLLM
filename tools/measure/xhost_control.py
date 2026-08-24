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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True, help="the out-dir measured on node1")
    ap.add_argument("--candidate", required=True, help="the out-dir measured on the borrowed host")
    ap.add_argument("--out", default="", help="write the verdict as JSON as well as printing it")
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

    if args.out:
        Path(args.out).write_text(json.dumps({
            "_doc": "cross-host control: does a second card reproduce a screen node1 measured?",
            "reference_host": ref_s.get("host"), "candidate_host": cand_s.get("host"),
            "reference_dir": args.reference, "candidate_dir": args.candidate,
            "run": ref_s.get("run"), "at_step": ref_s.get("at_step"), "draws": ref_s.get("draws"),
            "n_shared": len(shared), "n_identical": len(same), "n_differing": len(diff),
            "identical_frac": round(frac, 6), "verdict": verdict,
            "bucket_ref": dict(rb), "bucket_cand": dict(cb),
        }, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

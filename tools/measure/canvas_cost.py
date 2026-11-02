"""What `LT` and `LY` actually cost on this card — the UPWARD half of the canvas ladder.

    python tools/measure/canvas_cost.py                      # the default grid, node1
    python tools/measure/canvas_cost.py --grid 512x768,1024x2048

NOT A GATED MEASUREMENT. It writes no `measurements.json`, satisfies no `required_measurement` and
touches no threshold. It reuses `scmd.model.cli.throughput` VERBATIM — same AdamW, same autocast
bf16, same forward + backward + optimiser step — so the number is the same quantity as the committed
`model.pilot_step_ms` rows; what it is not is `s9-gate`, and it produces no capability attestation.

WHY IT EXISTS
─────────────
`doc/canvas-ladder-2026-09-10.md` priced the canvas analytically, as `LY x (LT + K.Lp)` for the
cross-attention and `LY^2` for the decoder self-attention, and ran the ladder DOWNWARD on the
argument that the cheap direction licenses the expensive one. The downward arms then measured a 4x
canvas cut buying 12% of wall clock and then REVERSING (`doc/canvas-ladder-results-2026-09-11.md`
§4), which refutes the analytic model as a predictor of wall clock in the only direction it had been
checked. corpus_v5 needs the UPWARD direction — FLT's declarations run 5x mathlib's length and its
`theorem solution` statements 3.6x — and an analytic model that is wrong by 2-3x downward cannot be
used to price a multi-day run upward.

WHAT IT MEASURES, AND THE ONE THING TO READ CAREFULLY
────────────────────────────────────────────────────
Each geometry is timed at the LARGEST MICRO-BATCH THAT FITS, walking `--batches` downward, which is
`throughput()`'s own rule and the reason `_batch_ladder` exists. Geometries above `LY = 768` do not
fit at 16 on a 24 GB card, so the comparable quantity across rows is **ms per example**, not ms per
step — and that normalisation carries a known bias AGAINST the long geometries, because a row timed
at batch 4 amortises its one optimiser step over 4 examples rather than 16 (~2% at pilot width).
The bias runs against the conclusion the table supports, which is why it is stated rather than
corrected.

`ly` and `lt` both move the parameter count (`pos_dec` is `d x ly`, `pos_enc` covers `lt`), so
`params_m` is reported per row: the default grid spans 47.068M to 48.526M, a 3.1% span against a
21x span in `LY`. Disclosed rather than matched — matching it would need width to move, which is a
second axis.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: `LT x LY`. The first six walk the canvas at today's `LT`; the next three walk `LT` at the rung
#: §5 of the results document recommends; the last two are the long-canvas corners.
DEFAULT_GRID = "128x96,128x192,128x384,128x768,128x1536,128x2048,256x768,512x768,1024x768," \
               "512x2048,1024x2048"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--grid", default=DEFAULT_GRID, help="comma-separated LTxLY points")
    ap.add_argument("--tier", default="pilot", help="the tier whose width/depth is held fixed")
    ap.add_argument("--batches", default="32,16,8,4,2,1",
                    help="micro-batch ladder; the largest that FITS is timed")
    ap.add_argument("--iters", type=int, default=10)
    ap.add_argument("--warmup", type=int, default=3)
    ap.add_argument("--no-compile", action="store_true",
                    help="time the eager path; the default is the ADOPTED stack (compile + flex), "
                         "which is what both run configs ship and what the committed rows were "
                         "taken under")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    import torch

    from scmd.common.paths import load_host_config
    from scmd.model.cli import throughput
    from scmd.model.scmd import build, compile_model

    grid = [(int(a), int(b)) for a, b in (p.split("x") for p in args.grid.split(",") if p)]
    ladder = tuple(int(b) for b in args.batches.split(",") if b)
    cfg = load_host_config()

    out: list[dict[str, Any]] = []
    for lt, ly in grid:
        rec: dict[str, Any] = {"lt": lt, "ly": ly}
        # `flex` REQUIRES `compile` — uncompiled, `flex_attention` materialises the full score
        # matrix, which is the cost the flag exists to delete. Same pairing rule `RunSpec.check`
        # and `_built_for_throughput` enforce, for the same reason.
        stacks = ("eager",) if args.no_compile else ("flex+compile", "compile", "eager")
        model: Any = None
        for stack in stacks:
            t0 = time.time()
            try:
                model = build(args.tier, lt=lt, ly=ly)
                if stack == "flex+compile":
                    model = compile_model(model.use_flex_cross_attention(True), mode="default")
                elif stack == "compile":
                    model = compile_model(model, mode="default")
                r = throughput(model, batches=ladder, iters=args.iters, warmup=args.warmup)
                rec.update(r)
                rec.update({"stack": stack, "build_s": round(time.time() - t0, 1),
                            "params_m": sum(p.numel() for p in model.parameters()) / 1e6,
                            "ms_per_example": r["step_ms"] / r["batch"]})
                print("lt=%-5d ly=%-5d %-13s b=%-3d %8.2f ms  %6.2f ms/ex  %7.3f GB" % (
                    lt, ly, stack, r["batch"], r["step_ms"], rec["ms_per_example"],
                    r["peak_vram_gb"]), flush=True)
                break
            except Exception as e:  # noqa: BLE001 — a geometry that will not build or fit is a ROW
                rec["error_" + stack] = f"{type(e).__name__}: {str(e)[:200]}"
                print("lt=%-5d ly=%-5d %-13s FAILED %s" % (lt, ly, stack, type(e).__name__),
                      flush=True)
            finally:
                model = None
                torch.cuda.empty_cache()
        out.append(rec)

    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "canvas_ladder" / "upward_cost.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")

    base = next((r for r in out if r.get("lt") == 128 and r.get("ly") == 384 and "step_ms" in r),
                None)
    print("\n%-5s %-5s %-13s %5s %9s %9s %9s %9s %9s" % (
        "lt", "ly", "stack", "batch", "ms/step", "ms/ex", "rel/ex", "vram_gb", "params_M"))
    for r in out:
        if "step_ms" not in r:
            print("%-5d %-5d  did not fit / failed to build" % (r["lt"], r["ly"]))
            continue
        rel = r["ms_per_example"] / base["ms_per_example"] if base else float("nan")
        print("%-5d %-5d %-13s %5d %9.2f %9.2f %9.3f %9.3f %9.3f" % (
            r["lt"], r["ly"], r["stack"], r["batch"], r["step_ms"], r["ms_per_example"], rel,
            r["peak_vram_gb"], r["params_m"]))
    print(f"\n-> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

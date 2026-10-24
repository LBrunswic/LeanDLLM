"""Stage B's PRESENTATION knobs: which example a draw sees, built from the eval load in `scmd/eval`.

The view code (`scmd/data/view/*`, whose source is the view `code_sha`) is not touched: everything
here goes through the assembler's public seams — `V5eAssembler.plan`, `assemble(..., draw=, plan=)`
(which checks the plan is this load's) and `dataclasses.replace` on what they return.

  * `distractor_draw` (V-B1): the assembler's `draw=` (`U`, `H_match`, `H_top`, or `share`, the
    eval-side `scmd.eval.hardneg.SharePool`, installed on the assembler only when asked).

Every knob is OFF by default, and with all of them off `v5e_draw` never calls this module: the
example is `src.asm.assemble(row, seed=load_seed, epoch=load_epoch)`, the call every earlier draw
made. `assemble` returns the example and a small `info` dict (`n_slots`, `k`, …) the draw records
carry when a knob is on.
"""
from __future__ import annotations

from typing import Any

#: V-B1's draws (`DrawConfig.distractor_draw`): the view's three non-default tiers and `share`
DISTRACTOR_DRAWS = ("U", "H_match", "H_top", "share")


def is_on(cfg: Any) -> bool:
    """Any presentation knob set on a `DrawConfig`."""
    return getattr(cfg, "distractor_draw", None) is not None


def assemble(src: Any, row: int, cfg: Any) -> tuple[Any, dict[str, Any]]:
    """The example `row` presents under `cfg` at the eval load, and its `info` for the records."""
    asm = src.asm
    i, seed, epoch = int(row), cfg.load_seed, cfg.load_epoch
    how = cfg.distractor_draw
    if how == "share":
        from scmd.eval.hardneg import ensure_share_pool
        ensure_share_pool(asm)
    a = asm.assemble(i, seed=seed, epoch=epoch, draw=how)
    return a, {"n_slots": len(a.slot_consts), "k": int(a.k)}


__all__ = ["DISTRACTOR_DRAWS", "assemble", "is_on"]

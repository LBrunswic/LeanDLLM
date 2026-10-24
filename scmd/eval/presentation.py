"""Stage B's PRESENTATION knobs: which example a draw sees, built from the eval load in `scmd/eval`.

The view code (`scmd/data/view/*`, whose source is the view `code_sha`) is not touched: everything
here goes through the assembler's public seams — `V5eAssembler.plan`, `assemble(..., draw=, plan=)`
(which checks the plan is this load's) and `dataclasses.replace` on what they return.

  * `distractor_draw` (V-B1): the assembler's `draw=` (`U`, `H_match`, `H_top`, or `share` /
    `share_matched`, the eval-side `scmd.eval.hardneg.SharePool`, installed on the assembler only
    when asked).
  * `k_cap` / `k_fill` (V-B2), PLAN SURGERY: `plan(i, …)`, then `dataclasses.replace(plan, slots,
    tiers, k, n_distractors, n_context)` and `assemble(i, …, plan=)` — π, the handles and every
    pointer id are rebuilt from the new slot list by the assembler itself, so the id layout
    (`k_max`, which fixes every index-token id) is untouched. `cap_plan` keeps ALL gold, then
    distractors, then context, each in the plan's slot order — the load's uniform permutation, so
    the kept part of a tier is a uniform subset of it (the plan does not carry the cutoff's deal
    order, and recovering it would re-run view logic here) — and the kept slots keep their relative
    order. `fill_plan` adds F-draws from the assembler's pool on a derived RNG stream
    (`derive("stageb/k_fill", seed, epoch, i)`) until the count, inserted at positions drawn on a
    second stream; a pool that runs dry is counted (`k_fill_short`), never padded with anything else.
  * `slot_cut` (V-B3): after assembly, every slot longer than the model's `Lp` — which
    `collate_v5e` would prefix-cut, mid-companion — is replaced (`dataclasses.replace(a,
    premises=…)`) by `toks[:b]`: under `whole_segment`, `b` the last segment end <= `Lp`
    (`Shard2.segments`; a premise IS its slot view with every hole filled one-for-one, so the view's
    segment offsets apply — checked, refused otherwise); under `own_only` (the bracket), `b` the
    own-statement end. When `b` does not reach the own-statement end (the own statement alone
    exceeds `Lp`), the prefix cut stands; a slot without a segment table keeps it too and is counted.
    Slots that fit are never touched; under both modes only the cut slots move, so the two arms
    differ from the natural load on the same slots.

Every knob is OFF by default, and with all of them off `v5e_draw` never calls this module: the
example is `src.asm.assemble(row, seed=load_seed, epoch=load_epoch)`, the call every earlier draw
made. `assemble` returns the example and a small `info` dict (`n_slots`, `k`, …) the draw records
carry when a knob is on.
"""
from __future__ import annotations

from typing import Any

#: V-B1's draws (`DrawConfig.distractor_draw`): the view's three non-default tiers and `share`
DISTRACTOR_DRAWS = ("U", "H_match", "H_top", "share", "share_matched")


#: V-B3's modes (`DrawConfig.slot_cut`): `prefix` is `collate_v5e`'s cut, every earlier draw
SLOT_CUTS = ("prefix", "whole_segment", "own_only")

#: `cap_plan`'s tier priority: gold first (never dropped), then distractors, then context
_RANK = {"gold": 0, "distractor": 1, "context": 2}


def is_on(cfg: Any) -> bool:
    """Any presentation knob set on a `DrawConfig`."""
    return (getattr(cfg, "distractor_draw", None) is not None or int(getattr(cfg, "k_cap", 0) or 0) > 0
            or int(getattr(cfg, "k_fill", 0) or 0) > 0
            or str(getattr(cfg, "slot_cut", "prefix")) != "prefix")


def _error(msg: str) -> Exception:
    from scmd.eval.v5e_draw import DrawError
    return DrawError(msg)


def n_gold(plan: Any) -> int:
    return sum(1 for t in plan.tiers if t == "gold")


def cap_plan(asm: Any, plan: Any, k_cap: int) -> tuple[Any, dict[str, Any]]:
    """`plan` cut to `k_cap` slots (module docstring). REFUSES a cap below the plan's gold count
    (gold is never dropped) and a plan carrying a tier the rule does not rank (an ablation's
    `replacement`: the CLI refuses the combination before this is reached)."""
    from dataclasses import replace

    from scmd.data.view.assemble2 import k_bucket

    bad = sorted(set(plan.tiers) - set(_RANK))
    if bad:
        raise _error(f"example {plan.i}: tiers {bad} are not ranked by --k-cap (gold, distractor, "
                     "context only)")
    g = n_gold(plan)
    if g > int(k_cap):
        raise _error(f"example {plan.i}: {g} gold slots exceed --k-cap {k_cap}; gold is never dropped")
    order = sorted(range(len(plan.slots)), key=lambda j: (_RANK[plan.tiers[j]], j))
    keep = sorted(order[:int(k_cap)])
    slots = tuple(plan.slots[j] for j in keep)
    tiers = tuple(plan.tiers[j] for j in keep)
    p2 = replace(plan, slots=slots, tiers=tiers, k=k_bucket(len(slots), asm.buckets),
                 n_distractors=sum(1 for t in tiers if t == "distractor"),
                 n_context=sum(1 for t in tiers if t == "context"))
    return p2, {"k_cap_dropped": len(plan.slots) - len(slots)}


def fill_plan(asm: Any, plan: Any, k_fill: int) -> tuple[Any, dict[str, Any]]:
    """`plan` filled to `k_fill` slots with extra F-draws (module docstring). REFUSES a fill above
    the assembler's `k_max` (the pointer axis)."""
    import random
    from dataclasses import replace

    from scmd.common.rng import derive
    from scmd.data.view.assemble2 import k_bucket

    k_fill = int(k_fill)
    if k_fill > int(asm.k_max):
        raise _error(f"--k-fill {k_fill} exceeds the model's k_max {asm.k_max} (the pointer axis)")
    need = k_fill - len(plan.slots)
    if need <= 0:
        return plan, {"k_fill_added": 0}
    sh = asm.s
    i, seed, epoch = plan.i, plan.seed, plan.epoch
    rng = random.Random(derive("stageb/k_fill", seed, epoch, i))
    gold = [c for c, t in zip(plan.slots, plan.tiers) if t == "gold"]
    excl = set(asm.hidden) | set(plan.slots) | {int(plan.const_id)}
    extra: list[int] = []
    while len(extra) < need:
        got = [int(x) for x in asm.pool.draw(int(plan.const_id), gold, rng=rng, how="F",
                                             exclude=excl, limit=need - len(extra))
               if int(x) in sh.u_pos and int(x) not in excl]
        got = list(dict.fromkeys(got))
        if not got:
            break
        extra += got
        excl |= set(got)
    slots, tiers = list(plan.slots), list(plan.tiers)
    pos = random.Random(derive("stageb/k_fill_pos", seed, epoch, i))
    for x in extra:
        j = pos.randrange(len(slots) + 1)
        slots.insert(j, x)
        tiers.insert(j, "distractor")
    p2 = replace(plan, slots=tuple(slots), tiers=tuple(tiers), k=k_bucket(len(slots), asm.buckets),
                 n_distractors=plan.n_distractors + len(extra))
    info: dict[str, Any] = {"k_fill_added": len(extra)}
    if len(extra) < need:
        info["k_fill_short"] = need - len(extra)
    return p2, info


def recut(src: Any, a: Any, mode: str) -> tuple[Any, dict[str, int]]:
    """`a` with its over-long slots re-cut at whole segments (module docstring), and the counts:
    `n_slots_recut` (slots whose premise moved), `n_slots_cut_no_segments` (cut slots kept at the
    prefix cut for want of a segment table)."""
    from dataclasses import replace

    if mode not in SLOT_CUTS[1:]:
        raise _error(f"slot_cut {mode!r}: one of {SLOT_CUTS[1:]}")
    lp = int(src.cfg.lp)
    sh = src.shard
    prem = list(a.premises)
    n_recut = n_noseg = 0
    for j, c in enumerate(a.slot_consts):
        toks = prem[j]
        if len(toks) <= lp:
            continue
        n_view = len(sh.u("view", int(c)))
        if len(toks) != n_view:
            raise _error(f"example {a.i} slot {j} (constant {c}): premise length {len(toks)} is not "
                         f"its view's {n_view}; the segment offsets would not apply")
        segs = sh.segments(int(c))
        if not segs:
            n_noseg += 1
            continue
        own = int(segs[0][1])
        if mode == "whole_segment":
            b = max((int(s[1]) for s in segs if int(s[1]) <= lp), default=None)
        else:
            b = own if own <= lp else None
        if b is None or b < own:
            continue                      # the own statement alone exceeds Lp: the prefix cut stands
        prem[j] = list(toks[:b])
        n_recut += 1
    return replace(a, premises=prem), {"n_slots_recut": n_recut, "n_slots_cut_no_segments": n_noseg}


def assemble(src: Any, row: int, cfg: Any) -> tuple[Any, dict[str, Any]]:
    """The example `row` presents under `cfg` at the eval load, and its `info` for the records."""
    asm = src.asm
    i, seed, epoch = int(row), cfg.load_seed, cfg.load_epoch
    how = cfg.distractor_draw
    if how in ("share", "share_matched"):
        from scmd.eval.hardneg import ensure_share_pool
        ensure_share_pool(asm)
    info: dict[str, Any] = {}
    k_cap, k_fill = int(getattr(cfg, "k_cap", 0) or 0), int(getattr(cfg, "k_fill", 0) or 0)
    if k_cap or k_fill:
        p = asm.plan(i, seed=seed, epoch=epoch, draw=how)
        p2, info = cap_plan(asm, p, k_cap) if k_cap else fill_plan(asm, p, k_fill)
        a = asm.assemble(i, seed=seed, epoch=epoch, draw=how, plan=p2)
    else:
        a = asm.assemble(i, seed=seed, epoch=epoch, draw=how)
    mode = str(getattr(cfg, "slot_cut", "prefix"))
    if mode != "prefix":
        a, cut = recut(src, a, mode)
        info = {**info, **cut}
    return a, {"n_slots": len(a.slot_consts), "k": int(a.k), **info}


__all__ = ["DISTRACTOR_DRAWS", "SLOT_CUTS", "assemble", "cap_plan", "fill_plan", "is_on", "n_gold",
           "recut"]

"""`[S37]`'s aggregator — the twelve-arm screen, and the two validity questions that decide whether
its ranking means anything.

WHAT THE SCREEN IS. Twelve arms at PILOT tier, 16 epochs (21,104 steps), one seed per card, ranked
on held-out NELBO against each arm's OWN control with the sign required to agree across every seed
(`[S30]`'s promotion rule, reused rather than re-invented). It is the first sweep in this project's
history that can be believed, for a reason that is worth stating rather than assuming:

**EVERY LR/WARMUP SWEEP BEFORE IT WAS INVALID.** `--steps N` capped the run and did not cap the
cosine, so every arm of every previous sweep finished at ≥99.98% of peak LR — a comparison of
models that had not annealed. `optim.schedule_total_steps` (`scmd/train/loop.py:295`,
GAP-RUNS-019) is the repair, and `screen.schedule_completed` below is the row that says it was
actually used, on every arm, rather than shipped and forgotten.

AND IT IS WHY THE SCREEN ALSO RAN AT PILOT TIER AT 3x THE COST. A micro-tier screen does not
transfer: at pilot scale the gains shrink ~3.5x and the ranking INVERTS
(`doc/ceiling-review-2026-09.md`).

THE OTHER VALIDITY QUESTION IS THE ONE THAT ALREADY CAUGHT ME. `design_sha`
(`scmd/eval/heldout.py:194`) is `rows · chunks · t_grid · epoch · run_seed · arm · shard ·
corpus_id` — it includes the SHARD. The `p_tac` arms train on `corpus_v2s` (corpus_v2 with spans),
so their in-loop held-out losses are computed over a different design and are **not comparable to
the other ten arms' at all**. The screen partitions into two design groups for exactly that reason,
`ptac0` exists as the p_tac arms' own control, and a delta taken across the boundary is a number
about two populations. I computed one before noticing (`ptac50` against `ctl`, +0.029786 against
the correct +0.030438 — close enough to look right, which is the hazard). `control_for` therefore
RESOLVES a control inside the arm's own design group and refuses rather than falling back.

THE SEEDS ARE THREE AND WERE MEANT TO BE FIVE. `ws-rtx5080-bottom`'s two cards were withdrawn by
the maintainer on 2026-09-08 after three unclean crashes and zero completed arms. That is a
hardware loss and is reported as one; the bound below is `[S30]`'s own two-seed minimum, not three
chosen after the fact.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from scmd.report.s16 import _row

__all__ = ["INVARIANT_SETS", "RANKING_STRATUM", "ScreenError", "arm_key", "load_seed",
           "control_for", "paired_delta", "s37_measurements"]


class ScreenError(ValueError):
    """A screen that cannot be read as a comparison. Never a warning: the whole value of the
    artifact is that its arms are comparable, so an unreadable one must stop rather than rank."""


#: `sets` keys that do NOT make an arm an intervention. `schedule_total_steps` is set on every arm
#: (it is the repair, not a treatment); `data.shard`/`data.n_examples` identify the design GROUP
#: rather than the arm within it, which is precisely why they must not count — otherwise the p_tac
#: group has no arm with an empty set and no control can be resolved. `seed` is here for the same
#: reason one layer up: seeds 3 and 4 carry it and seed 0 does not, so without it EVERY arm of the
#: two borrowed-card seeds looks like an intervention, no control resolves anywhere, and the screen
#: reads as twelve unpaired numbers. The seed is the thing the sign-agreement rule VARIES; it
#: cannot also be what distinguishes an arm from its control.
INVARIANT_SETS: frozenset[str] = frozenset({
    "optim.schedule_total_steps", "data.shard", "data.n_examples", "seed"})

#: The held-out stratum the ranking reads. The three per-split figures are reported beside it in
#: every source string; `union` is what `[S30]`'s rule was written against.
RANKING_STRATUM: str = "union"


def arm_key(name: str) -> str:
    """The TREATMENT, with the batch prefix removed — `s37s4-ptraux` -> `ptraux`.

    `tools/sweep.py` prefixes each seed's batch id into its arm ids so that run ids are unique
    across seeds on one store (`s37-ctl`, `s37s3-ctl`, `s37s4-ctl`). That makes the raw arm name
    seed-specific, and a rule requiring the SIGN TO AGREE ACROSS SEEDS cannot group by it — every
    arm would read as one seed and the rule would never fire. It is the suffix that names the
    intervention and the suffix that is comparable.
    """
    return name.split("-", 1)[1] if "-" in name else name


def load_seed(path: Path | str) -> dict[str, Any]:
    """One seed's sweep artifact, with the arms keyed by name and the incomplete ones dropped.

    An arm with `train_rc != 0` did not finish and carries no comparable loss; it is removed here
    and its absence is what `screen.arms_complete` then reports, rather than being averaged in.
    """
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    arms = {a["arm"]: a for a in d.get("arms", []) if a.get("train_rc") == 0}
    return {"host": d.get("host"), "steps": d.get("steps"), "arms": arms,
            "ranked_on": d.get("ranked_on"), "batch": d.get("batch")}


def control_for(arm: str, arms: Mapping[str, Mapping[str, Any]]) -> str:
    """The control INSIDE this arm's own design group, or a refusal.

    An arm is a control when every key of its `sets` is invariant — it declares the schedule and its
    shard and nothing else. Refuses on zero or on more than one, because both mean the screen's
    structure is not what the ranking rule assumes and picking one would be a guess.
    """
    want = arms[arm].get("design_sha")
    group = [n for n, a in arms.items() if a.get("design_sha") == want]
    ctls = [n for n in group if not (set(arms[n].get("sets", {})) - INVARIANT_SETS)]
    if len(ctls) != 1:
        raise ScreenError(
            f"arm {arm!r} sits in a design group of {len(group)} with {len(ctls)} controls "
            f"({sorted(ctls)}); a delta needs exactly one. design_sha {str(want)[:16]}. "
            f"The `p_tac` arms are on `corpus_v2s` and have their OWN control (`ptac0`) for this "
            f"reason — `design_sha` includes the shard, so a cross-group delta compares two "
            f"populations.")
    return ctls[0]


def paired_delta(arm: Mapping[str, Any], control: Mapping[str, Any], *,
                 stratum: str = RANKING_STRATUM) -> dict[str, Any] | None:
    """Common-random-numbers paired delta on the per-chunk held-out losses.

    `scmd/eval/heldout.py` draws the corruption ONCE and reuses it, and `t` is a deterministic
    midpoint grid, so chunk *i* of two arms is literally the same tensors. Pairing elementwise is
    therefore the right estimator and the unpaired SE the artifact also carries is the wrong one —
    it is ~4x larger here and would call every arm inconclusive.

    Returns `None` when either arm has no chunk series for this stratum, and REFUSES when the two
    series have different lengths, which would mean the designs differ.
    """
    a = (arm.get("per_chunk") or {}).get(stratum)
    c = (control.get("per_chunk") or {}).get(stratum)
    if not a or not c:
        return None
    if len(a) != len(c):
        raise ScreenError(
            f"per-chunk series differ in length ({len(a)} vs {len(c)}) for stratum {stratum!r}; "
            f"the two arms did not score the same design and nothing may be paired across them.")
    diffs = [x - y for x, y in zip(a, c, strict=True)]
    n = len(diffs)
    mean = sum(diffs) / n
    if n > 1:
        var = sum((d - mean) ** 2 for d in diffs) / (n - 1)
        se = math.sqrt(var / n)
    else:
        se = float("nan")
    return {"delta": mean, "se_paired": se, "n_chunks": n,
            "arm_mean": sum(a) / n, "control_mean": sum(c) / n}


def _sign(x: float) -> int:
    return 1 if x > 0 else (-1 if x < 0 else 0)


def s37_measurements(seeds: Mapping[str, Mapping[str, Any]], gate: Mapping[str, Any]
                     ) -> list[dict[str, Any]]:
    """`({seed_label: load_seed(...)}, [S37.thresholds]) -> rows`. Pure.

    Report-only for every science row, gated for the four that say whether the screen can be read:
    arm count, seed count, the cosine actually finishing, and every delta living inside one design
    group.
    """
    rows: list[dict[str, Any]] = []
    labels = sorted(seeds)
    if not labels:
        raise ScreenError("no seeds: an empty screen ranks nothing and must not pass by vacuity.")

    want_arms = int(gate["screen_arms"])
    counts = {s: len(seeds[s]["arms"]) for s in labels}
    worst = min(counts.values())
    rows.append(_row("screen.arms_complete", worst, want_arms, "==",
                     f"[m]: arms with `train_rc == 0` per seed {counts}; the reported value is the "
                     f"WORST seed, because a rule requiring sign agreement across seeds is only as "
                     f"complete as its thinnest one.", worst == want_arms))

    want_seeds = int(gate["screen_seeds_min"])
    hosts = {s: seeds[s]["host"] for s in labels}
    rows.append(_row("screen.seeds_complete", len(labels), want_seeds, ">=",
                     f"[m]: {len(labels)} seeds, one per card ({hosts}). The round intended FIVE; "
                     f"`ws-rtx5080-bottom`'s two cards were withdrawn by the maintainer 2026-09-08 "
                     f"after three unclean crashes and zero completed arms. That is a hardware loss "
                     f"and the bar here is `[S30]`'s own two-seed minimum, NOT three chosen after "
                     f"the fact.", len(labels) >= want_seeds))

    bad_sched = sorted(
        f"{s}:{n}" for s in labels for n, a in seeds[s]["arms"].items()
        if str(a.get("sets", {}).get("optim.schedule_total_steps")) != str(seeds[s]["steps"]))
    rows.append(_row("screen.schedule_completed", not bad_sched, True, "==",
                     f"[m]: every arm of every seed sets `optim.schedule_total_steps` equal to its "
                     f"own step budget, so each arm completes its OWN scaled-down cosine. This is "
                     f"THE repair that makes this screen readable — before it, `--steps` capped the "
                     f"run and not the schedule and every arm of every previous sweep finished at "
                     f"≥99.98% of peak LR. Arms failing it: {bad_sched or 'none'}.",
                     not bad_sched))

    # ── the deltas, each inside its own design group ────────────────────────────────────────────
    per_arm: dict[str, dict[str, Any]] = {}
    crossings: list[str] = []
    for s in labels:
        arms = seeds[s]["arms"]
        for name in sorted(arms):
            try:
                ctl = control_for(name, arms)
            except ScreenError as e:
                crossings.append(f"{s}:{name}: {e}")
                continue
            if ctl == name:
                continue
            d = paired_delta(arms[name], arms[ctl])
            if d is None:
                continue
            if arms[name].get("design_sha") != arms[ctl].get("design_sha"):
                crossings.append(f"{s}:{name} vs {ctl}: design boundary")
                continue
            slot = per_arm.setdefault(arm_key(name),
                                       {"control": arm_key(ctl), "nelbo": {}, "mrr": {}})
            slot["nelbo"][s] = d
            if arms[name].get("mrr") is not None and arms[ctl].get("mrr") is not None:
                slot["mrr"][s] = arms[name]["mrr"] - arms[ctl]["mrr"]

    rows.append(_row("screen.design_partitions_respected", not crossings, True, "==",
                     f"[m]: every delta is computed against a control resolved INSIDE the arm's own "
                     f"`design_sha` group. `design_sha` includes the shard and the corpus_id, so the "
                     f"`p_tac` arms on `corpus_v2s` form their own group with `ptac0` as its "
                     f"control; a delta across the boundary compares two populations and reads "
                     f"plausible while meaning nothing. Violations: {crossings or 'none'}.",
                     not crossings))

    promoted: list[str] = []
    for name in sorted(per_arm):
        slot = per_arm[name]
        ds = {s: v["delta"] for s, v in slot["nelbo"].items()}
        if len(ds) < want_seeds:
            print(f"NOT MEASURED: eval.heldout_nelbo_delta_{name} has {len(ds)} seed(s), below "
                  f"screen_seeds_min {want_seeds}")
            continue
        signs = {_sign(v) for v in ds.values()}
        agree = len(signs) == 1 and 0 not in signs
        mean = sum(ds.values()) / len(ds)
        if agree and mean < 0:
            promoted.append(name)
        rows.append(_row(f"eval.heldout_nelbo_delta_{name.replace('-', '_')}", round(mean, 6),
                         None, "report-only",
                         f"[m] RETROSPECTIVE (the stanza postdates the screen): {name} against its "
                         f"OWN control {slot['control']}, paired over the common-random-numbers "
                         f"chunk series, mean of {len(ds)} seeds "
                         f"({ {s: round(v, 6) for s, v in sorted(ds.items())} }). Sign agreement "
                         f"across all seeds: {'YES' if agree else 'NO'}"
                         f"{' — PROMOTED (negative on every seed)' if (agree and mean < 0) else ''}."
                         f" Per-seed paired SE "
                         f"{ {s: round(v['se_paired'], 6) for s, v in sorted(slot['nelbo'].items())} }."))
        if slot["mrr"]:
            mm = sum(slot["mrr"].values()) / len(slot["mrr"])
            msigns = {_sign(v) for v in slot["mrr"].values()}
            rows.append(_row(f"eval.pointer_mrr_delta_{name.replace('-', '_')}", round(mm, 6),
                             None, "report-only",
                             f"[m] RETROSPECTIVE: {name} against {slot['control']}, mean of "
                             f"{len(slot['mrr'])} seeds "
                             f"({ {s: round(v, 6) for s, v in sorted(slot['mrr'].items())} }), sign "
                             f"agreement {'YES' if len(msigns) == 1 and 0 not in msigns else 'NO'}. "
                             f"MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records "
                             f"three arms that gained MRR and lost proofs, and `[S37c]` tested the "
                             f"best MRR arm here and came back inconclusive."))

    rows.append(_row("screen.promoted_arms", len(promoted), None, "report-only",
                     f"[m] RETROSPECTIVE: arms clearing `[S30]`'s rule — held-out NELBO below their "
                     f"own control with the sign agreeing across every seed: {promoted or 'none'}. "
                     f"The rule was fixed before the screen ran; this row is the count it produced, "
                     f"not a bound."))
    rows.append(_row("screen.ranking_emitted", all(
        a.get("mrr") is not None for s in labels for a in seeds[s]["arms"].values()), True, "==",
        "[m]: every complete arm of every seed carries the secondary ranking currency (pointer "
        "MRR) as well as the primary one."))
    return rows

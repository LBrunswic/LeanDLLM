"""`[S38]`'s aggregator — the ATTRIBUTION campaign, and why it is three stanzas' worth of rows in
one emitter.

The round's question was not "which arm wins" but "what is the headline made of". Three campaigns
answer it and they share every population, every sampler variant and every verdict-join rule, so
they share an emitter:

  · `[S38]`  — §9's ablations against a TRAINED model, for the first time. `gold_only` (BASE cut to
               the target's own dependencies) and `deps_removed` (the gold deps DELETED from BASE)
               beside the headline, on the same checkpoint and the same draws.
  · `[S38b]` — the dose curve. `gold_only` moves K, not just membership, so the ablation confounds
               "the right premises are present" with "there are few premises". The dose curve holds
               membership fixed and moves |BASE| alone: 8 / 16 / 32 / 64 slots.
  · `[S38c]` — the same dose curve at main-150M, which asks whether the curve is a fact about the
               47M model's capacity or about the geometry of the task.

WHAT IS AND IS NOT CLAIMED. **Every stanza here postdates its runs.** The campaigns ran 2026-09-08
to 2026-09-10; `[S38]` was written after they finished. So the SCIENCE rows are report-only
without exception — a bound fitted to a measurement it then judges is the move this project
refuses (WR-20), and calling a retrospective row "pre-registered" is the move it has caught itself
making (WR-125). What IS gated here is the campaign's VALIDITY, and those bounds are not
retrospective because they are properties of the estimator and of the join rather than of the
result: an arm count, a zero-conflict join, and the draw floor `pass_at_k` refuses below.

THE COMPLEMENT IS THE HEADLINE. `heldout600` is 98 ambient-reachable targets (a 15-tactic
zero-parameter battery closes them — GAP-M7-007, re-measured on this population at
`$data_root/data/ceiling_v1/pop/ambient-heldout600.summary.json`) plus 502 where a model's own
contribution lives. Every pass@k below is reported on the complement, with the whole-600 number
and the floor beside it, never in its place.

THE JOIN IS `s18.verdict_counts` AND THE ESTIMATOR IS `s18.stratum_pass_at_k`, reused rather than
re-implemented, so this emitter's number and `tools/measure/passk_strata.py`'s number cannot drift.

AND THE POPULATION IS IN THE KEY NAME ON PURPOSE. These rows were first spelled
`eval.pass32_complement_*`, and `tests/unit/test_main150m_eval_prereg.py::test_the_campaign_adds_no
_gate_key` turned red on them — a guard that reserves that spelling because the main-150M campaign's
primary key was the pinned-200's 147-target ambient complement and must never become a gate key.
The collision was a naming defect rather than a false positive: "the complement" names TWO different
populations in this project (147 of the pinned 200, and 502 of `heldout600`), they carry different
numbers, and a key that does not say which is a key a later reader will misread. The guard is left
exactly as it was.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from scmd.eval.verdict import mcnemar_exact
from scmd.report.s16 import _row
from scmd.report.s18 import KEY_VARIANT, stratum_pass_at_k, verdict_counts

__all__ = ["POPULATION_FIXTURE", "AMBIENT_HELDOUT600", "arm_per_target", "complement_of",
           "paired_ever_solved", "s38_measurements"]

#: The committed draw of every population this campaign scores. Guarded by
#: `tests/unit/test_eval_populations.py`, which pins each file's sha256 and asserts the three
#: populations are pairwise disjoint — a leak between them would make the memorisation gap a
#: measurement of nothing.
POPULATION_FIXTURE: str = "tests/fixtures/eval_populations.json"

#: The ambient battery's reach on `heldout600`, relative to `$data_root`. 98 of 600 (0.163333).
AMBIENT_HELDOUT600: str = "data/ceiling_v1/pop/ambient-heldout600.summary.json"

#: pass@k is read at this k throughout the round — the 2026-08-09 decision's ranking key.
K: int = 32


def arm_per_target(paths: Iterable[Path | str], *, variant: str = KEY_VARIANT
                   ) -> tuple[dict[str, list[bool]], int]:
    """`decl -> [verified per draw]` for ONE sampler variant, plus that variant's conflict count.

    A variant the shards do not carry returns an empty mapping rather than raising: the caller
    reports the arm as not measured, which is what makes `tools/scoreboard.py` say INCOMPLETE and
    name the key instead of the stage passing with a row missing.
    """
    by_variant, conflicts = verdict_counts(paths)
    return by_variant.get(variant, {}), int(conflicts.get(variant, 0))


def complement_of(names: Sequence[str], reachable: Iterable[str]) -> list[str]:
    """The targets in `names` the ambient battery does NOT close, order preserved."""
    hit = set(reachable)
    return [n for n in names if n not in hit]


def paired_ever_solved(arm: Mapping[str, Sequence[bool]], control: Mapping[str, Sequence[bool]],
                       decls: Iterable[str]) -> dict[str, Any]:
    """Exact two-sided McNemar over EVER-SOLVED, on the targets both arms drew.

    Ever-solved rather than per-draw: the draws are paired by `(decl, draw)` under
    `--per-draw-seed`, but two arms with different BASE sets do not see the same problem at a given
    draw index, so the only honest pairing is at the target. `b` is arm-only, `c` is control-only.
    """
    both = [d for d in decls if d in arm and d in control]
    b = sum(1 for d in both if any(arm[d]) and not any(control[d]))
    c = sum(1 for d in both if any(control[d]) and not any(arm[d]))
    return {"n_paired": len(both), "b_arm_only": b, "c_control_only": c,
            "p_exact": round(mcnemar_exact(b, c), 8)}


def _passk(per_target: Mapping[str, Sequence[bool]], decls: Sequence[str] | None,
           k: int = K) -> dict[str, Any] | None:
    return stratum_pass_at_k(per_target, decls, k)


def s38_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`(detail, [S38.thresholds]) -> rows`. Pure, so a test can feed it a synthetic campaign.

    `detail` carries, all already joined to `decl -> [verified per draw]` for the one variant:
      · `ablation`   — `{arm: {"h600": per_target, "p200": per_target}}`, arms `headline`,
                       `gold_only`, `deps_removed`
      · `dose`       — `{"pilot": {k: per_target}, "main": {k: per_target}}`, integer k
      · `conflicts`  — `{label: int}` over every shard read
      · `complement` — the 502 names, and `reachable` the 98
      · `populations`— the fixture's `populations` block, for the provenance sentence

    A quantity the campaign did not produce yields NO ROW.
    """
    rows: list[dict[str, Any]] = []
    abl: Mapping[str, Any] = detail.get("ablation", {})
    dose: Mapping[str, Any] = detail.get("dose", {})
    comp: Sequence[str] = list(detail.get("complement", []))
    reach: Sequence[str] = list(detail.get("reachable", []))
    conflicts: Mapping[str, int] = detail.get("conflicts", {})
    pop = detail.get("populations", {})
    h600_sha = str(pop.get("heldout600", {}).get("population_sha", "?"))

    # ── validity: the three bounds that are NOT retrospective ───────────────────────────────────
    want_arms = int(gate["ablation_arms"])
    have = sorted(a for a, v in abl.items() if v.get("h600"))
    rows.append(_row("eval.s38_ablation_arms_complete", len(have), want_arms, "==",
                     f"[m] node1: §9 ablation arms with a joined heldout600 verdict set ({have}), "
                     f"all three drawn on ONE card per GAP-M7-008 and verified deterministically.",
                     len(have) == want_arms))

    want_dose = int(gate["dose_arms"])
    have_dose = sorted(int(k) for k in dose.get("pilot", {}))
    rows.append(_row("eval.s38b_dose_arms_complete", len(have_dose), want_dose, "==",
                     f"[m] node1: |BASE| rungs with a joined verdict set at pilot-40M "
                     f"(K = {have_dose}); `gold_only` supplies the |deps| rung and is counted with "
                     f"the ablation arms, not here.", len(have_dose) == want_dose))

    total_conf = int(sum(conflicts.values()))
    rows.append(_row("eval.s38_verdict_conflicts", total_conf, int(gate["verdict_conflicts_max"]),
                     "<=", f"[m] node1: `(variant, decl, draw)` keys for which two verdict rows "
                           f"disagree, summed over every shard read ({dict(sorted(conflicts.items()))}). "
                           f"Lean answering differently for the same candidate is a fact about the "
                           f"toolchain, so it is counted and never averaged away.",
                     total_conf <= int(gate["verdict_conflicts_max"])))

    # READ THE DRAW COUNT FROM THE SHARDS, NEVER THROUGH `stratum_pass_at_k`. The estimator returns
    # None when NO target clears k, so an arm short enough to be void would be the one arm this row
    # cannot see, and the minimum would be taken over the arms that are fine — a guard that SKIPS
    # is indistinguishable from one that succeeded (S16's `getattr(..., None)` lesson, M7 edition).
    draws = [len(v) for arm in abl.values() for per in arm.values() for v in per.values()]
    if draws:
        worst = min(draws)
        want_draws = int(gate["draws_min"])
        rows.append(_row("eval.s38_draws_min", worst, want_draws, ">=",
                         f"[m] node1: fewest draws any scored target carries. `pass_at_k` REFUSES "
                         f"n <= k rather than degrading to the naive form, so a campaign below "
                         f"k + 1 = {K + 1} silently scores fewer targets than it names.",
                         worst >= want_draws))

    # ── the ambient floor, read beside every number below ───────────────────────────────────────
    if reach and comp:
        floor = len(reach) / (len(reach) + len(comp))
        rows.append(_row("eval.ambient_floor_heldout600", round(floor, 6), None, "report-only",
                         f"[m] node1: {len(reach)} of {len(reach) + len(comp)} heldout600 targets "
                         f"are closed by a ZERO-PARAMETER 15-tactic battery (GAP-M7-007 re-measured "
                         f"on this population). The complement is the other {len(comp)}, and is "
                         f"where every headline below is read. Population sha {h600_sha}."))

    # ── the science, report-only without exception ──────────────────────────────────────────────
    for arm in ("headline", "gold_only", "deps_removed"):
        got = abl.get(arm, {}).get("h600")
        if not got:
            print(f"NOT MEASURED: eval.pass32_heldout600_complement_{arm} — no joined heldout600 verdicts for "
                  f"arm {arm!r}")
            continue
        c = _passk(got, comp)
        w = _passk(got, None)
        if c is None:
            continue
        rows.append(_row(f"eval.pass32_heldout600_complement_{arm}", round(c["pass_at_k"], 6), None,
                         "report-only",
                         f"[m] node1 RETROSPECTIVE (the stanza postdates the run): pass@{K} over "
                         f"the {c['n_targets']} scored complement targets, {c['ever_solved']} ever "
                         f"solved; whole-600 {w['pass_at_k']:.6f} beside it, floor "
                         f"{len(reach) / 600:.6f}. Variant {KEY_VARIANT}."))

    head = abl.get("headline", {}).get("h600", {})
    for arm in ("gold_only", "deps_removed"):
        got = abl.get(arm, {}).get("h600")
        if not (got and head):
            continue
        a, h = _passk(got, comp), _passk(head, comp)
        if not (a and h):
            continue
        mc = paired_ever_solved(got, head, comp)
        rows.append(_row(f"eval.pass32_heldout600_complement_delta_{arm}",
                         round(a["pass_at_k"] - h["pass_at_k"], 6), None, "report-only",
                         f"[m] node1 RETROSPECTIVE: {arm} {a['pass_at_k']:.6f} against the SAME "
                         f"checkpoint's headline {h['pass_at_k']:.6f} on the complement. Exact "
                         f"two-sided McNemar over ever-solved on the {mc['n_paired']} targets both "
                         f"arms drew: b {mc['b_arm_only']} arm-only, c {mc['c_control_only']} "
                         f"headline-only, p = {mc['p_exact']}."))

    for tier in ("pilot", "main"):
        for k_base in sorted(int(x) for x in dose.get(tier, {})):
            got = dose[tier][k_base] if k_base in dose[tier] else dose[tier][str(k_base)]
            c = _passk(got, comp)
            if c is None:
                continue
            rows.append(_row(f"eval.pass32_heldout600_complement_dose_{tier}_k{k_base}",
                             round(c["pass_at_k"], 6), None, "report-only",
                             f"[m] node1 RETROSPECTIVE: |BASE| = {k_base} slots, membership held "
                             f"fixed (the gold deps stay in BASE; only the slot count moves), "
                             f"{c['n_targets']} complement targets, {c['ever_solved']} ever solved. "
                             f"Tier {tier}."))
    return rows

"""R4's verdict: the six `gate.*` rows `[S17]` pre-registered, computed from pass@1 payloads.

NAMED `verdict.py` AND NOT `gate.py`, WHICH IS TAKEN. `scmd/eval/gate.py` is [S15]'s measurement
pass (`render_roundtrip`, `run_oracle`, `stage1_floor`, `s15_measurements`) and has been since S15.
Two modules called "the gate" in one package would be a name a later reader has to disambiguate
every time; this one is the R4 VERDICT and says so.

WHY THIS MODULE EXISTS AT ALL — WR-79, the only BLOCKER since WR-03.
`[S17].required_measurements` names six rows and, until this file, **not one of them had a
producer** anywhere in the repository. The absence was held by prose in three documents and by no
test, while `test_every_stop_condition_names_a_live_instrument` passed — because `[S17]`'s clause
names five real THRESHOLD keys whose MEASUREMENTS nothing computed. This is that gap closed at the
layer it was displaced to.

WHAT THIS MODULE IS NOT
───────────────────────
It does not sample, it does not call Lean, and it does not decide whether a run happened. It reads
payloads that `s17-pass1` wrote and turns them into six numbers plus their evidence. That separation
is deliberate: the expensive half is resumable and the arithmetic half is re-runnable in a second,
so a disagreement about the verdict never costs a GPU-day to re-litigate.

THE PAIRING IS BY TARGET AND THE CODE REFUSES ANYTHING ELSE
────────────────────────────────────────────────────────────
McNemar is a test on DISCORDANT PAIRS. Two payloads scored over different target sets have no pairs,
and averaging their two pass@1 figures produces a "gap" that is a difference of two unrelated
samples. `paired_indicators` joins POSITIONALLY — both payloads come from one `--names-from` file in
one order — and asserts the two decl sequences are equal, so a differently-drawn or re-ordered
payload is a refusal rather than a scrambled pairing.

**Not a name join, and that is load-bearing.** `pass1_payload` writes `per_target` as a LIST of
`[decl, n, c]` triples rather than a dict, because 9 decl names repeat over corpus_v2 and a
name-keyed map merges two targets into one. Inside a paired test a merged pair is a fabricated
agreement, so this module keeps the payload's shape rather than convenience-indexing it.

EVERY THRESHOLD IS READ FROM `gates.toml`, NEVER DEFAULTED
──────────────────────────────────────────────────────────
A gate module carrying its own copy of a bound is a second place for that bound to drift from, and
`plan/plan.md`'s authority table says `gates.toml` wins. `verdict()` takes the thresholds mapping
and does not invent one.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

#: The six rows `[S17].required_measurements` names, in the order the verdict reads them. Named
#: here so `test_every_required_measurement_key_can_be_emitted` has one list to check against
#: rather than reconstructing it from six function names.
REQUIRED_ROWS: tuple[str, ...] = (
    "gate.deps_removed_ratio", "gate.mcnemar_p", "gate.pass1_gap_pp",
    "gate.novel_premises_gap_pp", "gate.shuffle_identical_frac", "gate.opaque_rel_drop",
)

__all__ = [
    "REQUIRED_ROWS", "GateError", "deps_removed_ratio", "mcnemar_exact", "mcnemar_p", "mde_pp",
    "novel_premises_gap_pp", "opaque_rel_drop", "paired_indicators", "pass1_gap_pp",
    "shuffle_identical_frac", "verdict", "wilson_paired_ci_pp",
]


class GateError(ValueError):
    """A payload that cannot support the row being asked of it."""


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar: a sign test on the `b + c` discordant pairs.

    The EXACT form, not the chi-square approximation, because R4's discordant counts are small —
    the pilot pair measured b + c = 23 — and the approximation is unreliable below ~25. Returns 1.0
    at b = c = 0, where there is no evidence in either direction rather than perfect agreement.

    Transcribed to agree with `tests/unit/test_r4_pilot_arm_comparison.py`'s own local copy, which
    is what verified the committed pilot fixture; that test now imports THIS definition, so the
    fixture and the gate cannot drift into two arithmetics with one name.
    """
    n, k = int(b) + int(c), min(int(b), int(c))
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def _per_target(payload: Mapping[str, Any]) -> list[tuple[str, bool]]:
    """`[(decl, solved at least once)]` IN PAYLOAD ORDER, from a pass@1 payload's per-target counts.

    `[S17].pass1_payload_per_target_counts` is pre-registered `true` precisely so this is possible:
    a payload carrying only an aggregate pass@1 can support a gap and can NEVER support McNemar.

    A LIST, NOT A DICT, AND THE SHAPE IS LOAD-BEARING. `pass1_payload` writes `[decl, n, c]` triples
    and its own comment says why: **`decls` repeat in the shard — 9 duplicate names over corpus_v2 —
    so a name-keyed map would silently merge two targets into one.** Keying on the name here would
    reintroduce exactly the defect the payload's shape was chosen to avoid, and it would do it
    inside a paired test, where a merged pair is a fabricated agreement.
    """
    per = payload.get("per_target")
    if not isinstance(per, Sequence) or isinstance(per, (str, bytes)) or not per:
        raise GateError(
            "payload has no `per_target` list, so it cannot be paired. "
            "`[S17].pass1_payload_per_target_counts = true` requires it and `pass1_payload` writes "
            "it as [decl, n, c] triples; a payload without it was produced by an older path and "
            "must be re-run, not aggregated.")
    out: list[tuple[str, bool]] = []
    for row in per:
        if isinstance(row, Mapping):            # tolerated: a fixture may have reshaped it
            decl, c = str(row.get("decl", "")), int(row.get("c", row.get("ok", 0)) or 0)
        else:
            decl, c = str(row[0]), int(row[2] or 0)
        out.append((decl, c > 0))
    return out


def paired_indicators(a: Mapping[str, Any], b: Mapping[str, Any],
                      ) -> tuple[list[bool], list[bool], list[str]]:
    """Two payloads reduced to per-target solved flags over the SAME targets, or a refusal.

    THE JOIN IS POSITIONAL AND THE NAMES ARE THE CHECK, not the key — see `_per_target`. Both
    payloads are scored from the same `--names-from` file in the same order, so position IS the
    target identity; the decl sequence is then asserted equal so a mis-ordered or differently-drawn
    payload is a refusal rather than a scrambled pairing.
    """
    pa, pb = _per_target(a), _per_target(b)
    if len(pa) != len(pb):
        raise GateError(
            f"the two payloads score {len(pa)} and {len(pb)} targets. R4 pairs BY TARGET, and "
            "truncating to the shorter would turn a paired test into a comparison of two different "
            "samples.")
    names_a, names_b = [d for d, _ in pa], [d for d, _ in pb]
    if names_a != names_b:
        first = next((i for i, (x, y) in enumerate(zip(names_a, names_b)) if x != y), None)
        raise GateError(
            f"the two payloads scored different targets, or the same targets in a different order "
            f"(first divergence at index {first}: {names_a[first]!r} vs {names_b[first]!r}). Both "
            "must come from one --names-from file.")
    return [ok for _, ok in pa], [ok for _, ok in pb], names_a


def _discordant(x: Sequence[bool], y: Sequence[bool]) -> tuple[int, int]:
    b = sum(1 for i, j in zip(x, y) if i and not j)
    c = sum(1 for i, j in zip(x, y) if j and not i)
    return b, c


def _pass1(payload: Mapping[str, Any]) -> float:
    v = payload.get("pass_at_1", payload.get("pass@1"))
    if v is None:
        raise GateError("payload carries no `pass_at_1`")
    return float(v)


def pass1_gap_pp(scmd: Mapping[str, Any], ar: Mapping[str, Any]) -> dict[str, Any]:
    """`gate.pass1_gap_pp` — SCMD minus AR, in percentage points, with its paired evidence.

    The SIGN is SCMD-favourable-positive, matching `pass1_gap_pp_min = 2.0`: the bar is that SCMD
    beats AR by at least 2 pp, so a negative value is the gate reading against the project.
    """
    xs, ys, _names = paired_indicators(scmd, ar)
    b, c = _discordant(xs, ys)
    gap = (_pass1(scmd) - _pass1(ar)) * 100.0
    n = len(xs)
    return {
        "value": round(gap, 6),
        "scmd_pass_at_1": _pass1(scmd), "ar_pass_at_1": _pass1(ar),
        "n_targets": n, "b_scmd_only": b, "c_ar_only": c,
        "discordant_frac": round((b + c) / n, 6) if n else None,
        "sign": "SCMD ahead" if gap > 0 else ("AR ahead" if gap < 0 else "tied"),
    }


def mcnemar_p(scmd: Mapping[str, Any], ar: Mapping[str, Any]) -> dict[str, Any]:
    """`gate.mcnemar_p` — the exact two-sided paired test over the same targets."""
    xs, ys, _names = paired_indicators(scmd, ar)
    b, c = _discordant(xs, ys)
    return {"value": round(mcnemar_exact(b, c), 8), "b_scmd_only": b, "c_ar_only": c,
            "n_discordant": b + c, "n_targets": len(xs)}


def novel_premises_gap_pp(scmd: Mapping[str, Any], ar: Mapping[str, Any]) -> dict[str, Any]:
    """`gate.novel_premises_gap_pp` — the same statistic on the `novel_premises` split.

    A separate function rather than a parameter, because `novel_premises_gap_pp_min = 0.0` is a
    NOT-WORSE bound where the headline's is a beat-by-2-pp bound, and two rows that read differently
    should not share one call site that a later edit could point at the wrong split.
    """
    row = pass1_gap_pp(scmd, ar)
    row["bound_is"] = "not-worse (>= 0.0), unlike the headline's >= 2.0 pp"
    return row


def deps_removed_ratio(headline: Mapping[str, Any], ablated: Mapping[str, Any]) -> dict[str, Any]:
    """`gate.deps_removed_ratio` — R1. Emptying BASE must collapse performance.

    Reported with its ABSOLUTE companion because `[S17]` gates on both
    (`deps_removed_ratio_max = 0.20` AND `deps_removed_abs_pp_max = 5.0`): a ratio alone is
    unreadable when the headline is small, and this headline is 0.10375.
    """
    h, a = _pass1(headline), _pass1(ablated)
    if h <= 0:
        raise GateError(
            "the headline pass@1 is zero, so the R1 ratio is undefined. That is condition 1's "
            "'stop; fix splits' branch arriving as a division, and it must not be reported as 0.0.")
    return {"value": round(a / h, 6), "abs_pp": round(a * 100.0, 6),
            "headline_pass_at_1": h, "ablated_pass_at_1": a,
            "note": "gated on BOTH the ratio and the absolute pp — a small headline makes the "
                    "ratio alone unreadable."}


def opaque_rel_drop(headline: Mapping[str, Any], ablated: Mapping[str, Any]) -> dict[str, Any]:
    """`gate.opaque_rel_drop` — R4(4). Names replaced by opaque ids, types kept.

    §9 predicts at most 25%: a model reading TYPES mostly survives, a model pattern-matching on
    `add_comm` collapses. Note the project has since decided that slot names are RANDOMISED in the
    corpus, which turns this ablation into the default and inverts the informative arm — so a small
    drop here is weaker evidence than §9 assumed when it wrote the bound.
    """
    h, a = _pass1(headline), _pass1(ablated)
    if h <= 0:
        raise GateError("the headline pass@1 is zero; a relative drop from zero is undefined")
    return {"value": round((h - a) / h, 6), "headline_pass_at_1": h, "ablated_pass_at_1": a}


def shuffle_identical_frac(payload: Mapping[str, Any]) -> dict[str, Any]:
    """`gate.shuffle_identical_frac` — §5.1's permutation invariance, end to end.

    S9 measured this on LOGITS (`perm_rel_err_fp64` 2.48e-14). This is the data-side test the gate
    actually reads: the same target under two BASE orderings must render the same proof text.
    """
    n = int(payload.get("n_targets") or 0)
    same = int(payload.get("n_identical") or 0)
    if not n:
        raise GateError("the shuffle payload records no targets")
    return {"value": round(same / n, 6), "n_identical": same, "n_targets": n,
            "n_differing": n - same,
            "differing_decls": list(payload.get("differing_decls") or ())[:20]}


def mde_pp(b: int, c: int, n_targets: int, *, alpha: float, power: float) -> float | None:
    """`gate_mde_pp_report_only` — the smallest gap this test could have detected.

    From the REALISED discordant count, not an assumed one, which is the whole point of the
    pre-registration: `[S17]` pins `gate_mde_pp_alpha` and `gate_mde_pp_power` so that a
    non-significant result is reported beside what it was capable of finding. **A gate that fails
    with an MDE larger than its own `pass1_gap_pp_min` has not tested that bound**, and saying so is
    the difference between "no effect" and "no power".

    The derivation, because a bare number here would be unauditable. McNemar's normal approximation
    rejects when `|b - c| / sqrt(b + c) >= z_(alpha/2)`; at power `1 - beta` the detectable
    difference is `|b - c| >= (z_(alpha/2) + z_beta) * sqrt(n)` with `n = b + c` the discordant
    count. The pass@1 gap is `(b - c) / n_targets`, so

        MDE (pp) = 100 * (z_(alpha/2) + z_beta) * sqrt(n) / n_targets

    Returns None below five discordant pairs, where the normal approximation says nothing — the
    exact test is what the gate reads there, and an MDE printed from four pairs would be a number
    with no content.
    """
    n = int(b) + int(c)
    if n < 5 or not n_targets:
        return None
    from statistics import NormalDist
    nd = NormalDist()
    z_a, z_b = nd.inv_cdf(1 - alpha / 2), nd.inv_cdf(power)
    return round(100.0 * (z_a + z_b) * math.sqrt(n) / int(n_targets), 6)


def wilson_paired_ci_pp(b: int, c: int, n_targets: int, *, conf: float = 0.99,
                        ) -> tuple[float, float] | None:
    """`gate_pass1_ci_report_only` — a paired interval on the gap, so the sign is visible.

    The gap is `(b - c) / n_targets`. Its variance under the paired design is driven by the
    discordant pairs alone, which is the same fact McNemar rests on.
    """
    n = int(b) + int(c)
    if not n_targets:
        return None
    from statistics import NormalDist
    z = NormalDist().inv_cdf(1 - (1 - conf) / 2)
    point = (b - c) / n_targets
    se = math.sqrt(max(n - (b - c) ** 2 / n_targets, 0.0)) / n_targets if n else 0.0
    return (round((point - z * se) * 100.0, 6), round((point + z * se) * 100.0, 6))


def verdict(rows: Mapping[str, Any], thresholds: Mapping[str, Any]) -> dict[str, Any]:
    """The four R4 conditions, evaluated in `[S17].do_not_proceed_if`'s own order.

    CONDITION 1 IS CHECKED FIRST AND SHORT-CIRCUITS THE READING, because the clause says so: R1's
    action is "stop; fix splits; re-run", and if the splits are broken the other rows are computed
    over a corpus whose held-out side is not held out. They are still REPORTED — suppressing them
    would hide evidence — but the verdict names condition 1 as the reason and does not claim the
    others mean anything.
    """
    def _v(name: str) -> float | None:
        r = rows.get(name)
        return None if r is None else float(r["value"])

    c1_ratio, c1_abs = _v("gate.deps_removed_ratio"), None
    if rows.get("gate.deps_removed_ratio") is not None:
        c1_abs = float(rows["gate.deps_removed_ratio"]["abs_pp"])
    cond: dict[str, Any] = {}

    cond["1_deps_removed"] = {
        "pass": (c1_ratio is not None and c1_abs is not None
                 and c1_ratio <= float(thresholds["deps_removed_ratio_max"])
                 and c1_abs <= float(thresholds["deps_removed_abs_pp_max"])),
        "ratio": c1_ratio, "ratio_max": float(thresholds["deps_removed_ratio_max"]),
        "abs_pp": c1_abs, "abs_pp_max": float(thresholds["deps_removed_abs_pp_max"]),
        "action_if_fail": "STOP and fix the splits; the other rows mean nothing until this passes",
    }
    p, gap = _v("gate.mcnemar_p"), _v("gate.pass1_gap_pp")
    cond["2_headline"] = {
        "pass": (p is not None and gap is not None
                 and p < float(thresholds["mcnemar_p_max"])
                 and gap >= float(thresholds["pass1_gap_pp_min"])),
        "mcnemar_p": p, "mcnemar_p_max": float(thresholds["mcnemar_p_max"]),
        "gap_pp": gap, "gap_pp_min": float(thresholds["pass1_gap_pp_min"]),
    }
    npg = _v("gate.novel_premises_gap_pp")
    cond["3_novel_premises"] = {
        "pass": npg is not None and npg >= float(thresholds["novel_premises_gap_pp_min"]),
        "gap_pp": npg, "gap_pp_min": float(thresholds["novel_premises_gap_pp_min"]),
    }
    sh, op = _v("gate.shuffle_identical_frac"), _v("gate.opaque_rel_drop")
    cond["4_ablations"] = {
        "pass": (sh is not None and op is not None
                 and sh >= float(thresholds["shuffle_identical_frac_min"])
                 and op <= float(thresholds["opaque_rel_drop_max"])),
        "shuffle_identical_frac": sh,
        "shuffle_identical_frac_min": float(thresholds["shuffle_identical_frac_min"]),
        "opaque_rel_drop": op, "opaque_rel_drop_max": float(thresholds["opaque_rel_drop_max"]),
    }

    missing = [k for k in ("gate.deps_removed_ratio", "gate.mcnemar_p", "gate.pass1_gap_pp",
                           "gate.novel_premises_gap_pp", "gate.shuffle_identical_frac",
                           "gate.opaque_rel_drop") if rows.get(k) is None]
    if missing:
        overall, why = "undecided", f"{len(missing)} required row(s) not computed: {missing}"
    elif not cond["1_deps_removed"]["pass"]:
        overall, why = "fail", ("condition 1 (R1) fails — STOP and fix the splits. The remaining "
                                "conditions are reported but do not carry a reading.")
    elif all(c["pass"] for c in cond.values()):
        overall, why = "pass", "all four conditions met"
    else:
        failed = [k for k, c in cond.items() if not c["pass"]]
        overall, why = "fail", f"condition(s) {failed} not met"
    return {
        "verdict": overall, "why": why, "conditions": cond,
        "read_this_against": (
            "A PASS here is a pass against the WEAKER of the two available tests — §9's baseline is "
            "fixed-order AR, and `du2026a3` argues an any-order arm would make the gate genuinely "
            "decisive. `[S17].do_not_proceed_if` requires the report to say so rather than let a "
            "green badge overstate it."),
    }

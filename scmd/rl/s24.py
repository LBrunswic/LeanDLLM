"""`[S24]`'s two rows: the pass@32 delta with its CI, and the finetune's wall clock.

WHAT THIS READS AND WHAT IT REFUSES TO DO
─────────────────────────────────────────
Two verdict JSONLs — the SAME 200 pinned targets, sampled before and after the policy finetune
with everything else held — plus `rl_finetune.py`'s summary for the wall clock. It computes
`pass_at_k` per target through `scmd.eval.passk` (S14-green, agreeing with exhaustive enumeration
at 1.0 over all 638 `(n, c, k)` with n ≤ 12) and never re-derives the estimator here.

It spawns nothing. The delta is arithmetic over files, so this module is importable on any host and
`test_scmd_rl_never_imports_scmd_lean` holds it like every other file in M9.

THE PAIRING IS THE POINT, AND THE CI IS OVER TARGETS
────────────────────────────────────────────────────
Both arms score the same target set, so the delta is a paired quantity and its uncertainty is the
target-to-target variation, not the draw-to-draw one. The CI is a seeded paired bootstrap over
TARGETS: resample the 200 targets with replacement, recompute both arms' mean pass@32 on the
resample, take the delta. Resampling draws instead would answer "would another 64 draws have said
this", which is not the question — the draws are already inside `pass_at_k`.

THE DELTA IS ALSO REPORTED PER STRATUM, AND THAT IS NOT DECORATION
──────────────────────────────────────────────────────────────────
GAP-M7-007 measured a ZERO-PARAMETER policy closing 53 of these same 200 targets (`by aesop` alone
45). A reward that pays for reaching that floor teaches the policy to steer toward it — reward
hacking with a Lean accent (`plan/P12-rl/caveats.md` §3) — and a headline delta living entirely in
the reachable stratum is that failure wearing a positive number. So the row's source string carries
both strata, and a delta concentrated in the reachable one is reported AS floor-seeking rather than
as improvement.

NO SUCCESS BAR, AND THE ABSENCE IS PRE-REGISTERED. `[S24.thresholds]` deliberately sets no bound on
`rl.policy_pass32_delta_pp`: the deliverable is the measured delta with its CI, whichever sign it
lands. A negative delta on an honest protocol is the result "the naive sampler is not the
bottleneck", and it is worth exactly as much as a positive one. What would make the row meaningless
is a protocol changed after seeing it.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Final, Mapping, Sequence

from scmd.eval.passk import pass_at_k

__all__ = ["load_verdicts", "per_target_counts", "mean_pass_at_k", "delta", "s24_measurements"]

#: `[S24]`'s headline k. The 2026-08-09 executive decision made verified pass@32+ the ranking key;
#: the estimator refuses `n <= k`, so an arm must draw strictly more than this.
K: Final[int] = 32

#: Bootstrap resamples for the paired CI. Seeded, so the interval is a property of the data.
N_BOOT: Final[int] = 10_000


def load_verdicts(paths: Sequence[str | Path]) -> dict[tuple[str, str, int], bool]:
    """`(variant, decl, draw) -> verified`, deduplicated on that key.

    Duplicates are the EXPECTED case for a resumed or re-sharded run; `score_passk.py` established
    the convention and this reads the same files the same way.
    """
    out: dict[tuple[str, str, int], bool] = {}
    for p in paths:
        for ln in Path(p).read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            out[(str(r.get("variant", "?")), str(r["decl"]), int(r["draw"]))] = \
                bool(r.get("verified", False))
    return out


def per_target_counts(verdicts: Mapping[tuple[str, str, int], bool]) -> dict[str, tuple[int, int]]:
    """`decl -> (n_draws, n_verified)`, over every variant present."""
    out: dict[str, list[int]] = {}
    for (_variant, decl, _draw), ok in verdicts.items():
        row = out.setdefault(decl, [0, 0])
        row[0] += 1
        row[1] += int(ok)
    return {d: (n, c) for d, (n, c) in out.items()}


def mean_pass_at_k(counts: Mapping[str, tuple[int, int]], k: int = K,
                   targets: Sequence[str] | None = None) -> float:
    """Mean over targets of the unbiased pass@k. `targets` may repeat — the bootstrap needs it to."""
    names = list(targets if targets is not None else counts)
    if not names:
        return 0.0
    return sum(pass_at_k(*counts[d], k) for d in names) / len(names)


def delta(before: Mapping[str, tuple[int, int]], after: Mapping[str, tuple[int, int]], *,
          k: int = K, n_boot: int = N_BOOT, seed: int = 0,
          strata: Mapping[str, Sequence[str]] | None = None) -> dict[str, Any]:
    """The paired pass@k delta in percentage points, with a seeded bootstrap CI over targets.

    Targets present in only one arm are REPORTED and excluded rather than defaulted to zero: a
    target the after-arm never sampled is a hole in the pairing, and filling it with 0.0 would
    charge the policy for a scheduling accident.
    """
    common = sorted(set(before) & set(after))
    if not common:
        raise ValueError("the two arms share no target — a paired delta over an empty pairing "
                         "would report 0.0 and read as 'the policy changed nothing'")
    b = mean_pass_at_k(before, k, common)
    a = mean_pass_at_k(after, k, common)

    rng = random.Random(seed)
    boots: list[float] = []
    for _ in range(n_boot):
        draw = [common[rng.randrange(len(common))] for _ in range(len(common))]
        boots.append(mean_pass_at_k(after, k, draw) - mean_pass_at_k(before, k, draw))
    boots.sort()
    lo = boots[int(0.025 * len(boots))]
    hi = boots[min(int(0.975 * len(boots)), len(boots) - 1)]

    out: dict[str, Any] = {
        "k": k, "n_targets": len(common),
        "only_before": sorted(set(before) - set(after)),
        "only_after": sorted(set(after) - set(before)),
        "pass_at_k_before": round(b, 6), "pass_at_k_after": round(a, 6),
        "delta_pp": round((a - b) * 100.0, 4),
        "ci95_pp": [round(lo * 100.0, 4), round(hi * 100.0, 4)],
        "n_boot": n_boot, "seed": seed,
        "draws_before": min(n for n, _ in before.values()),
        "draws_after": min(n for n, _ in after.values()),
    }
    if strata:
        out["strata"] = {}
        for name, members in strata.items():
            rows = [d for d in common if d in set(members)]
            if not rows:
                continue
            sb = mean_pass_at_k(before, k, rows)
            sa = mean_pass_at_k(after, k, rows)
            out["strata"][name] = {"n": len(rows), "before": round(sb, 6), "after": round(sa, 6),
                                   "delta_pp": round((sa - sb) * 100.0, 4)}
    return out


def s24_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`[S24]`'s rows, one per PRESENT detail key — `s23_measurements`'s shape, same reasons."""
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key: str, measured: Any, target: Any, tol: str, source: str,
            ok: bool | None = None) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    rows: list[dict[str, Any]] = []

    d = detail.get("delta")
    if d is not None:
        want_n = int(gate["smoke_targets"])
        st = d.get("strata") or {}
        strat = "; ".join(
            f"{nm} n={s['n']} {s['before']:.4f}->{s['after']:.4f} ({s['delta_pp']:+.2f} pp)"
            for nm, s in sorted(st.items())) or "not decomposed"
        floor_seeking = (
            st.get("ambient_reachable", {}).get("delta_pp", 0.0) > 0.0
            and st.get("ambient_hard", {}).get("delta_pp", 0.0) <= 0.0)
        rows.append(row(
            "rl.policy_pass32_delta_pp", d["delta_pp"], "—", "no success bar (pre-registered)",
            f"verified pass@{d['k']} over the {d['n_targets']} pinned file-split targets{on}, "
            f"paired: {d['pass_at_k_before']:.6f} before -> {d['pass_at_k_after']:.6f} after, "
            f"{d['delta_pp']:+.4f} pp, 95% CI [{d['ci95_pp'][0]:+.4f}, {d['ci95_pp'][1]:+.4f}] pp "
            f"from a seeded paired bootstrap over TARGETS ({d['n_boot']} resamples, seed "
            f"{d['seed']}) — the target-to-target variation, since the draws are already inside "
            f"pass@k. Both arms drew from the SAME checkpoint (s17-pilot40m-scmd step "
            f"{detail.get('at_step')}) with the same seed and settings and differ in exactly one "
            f"declared way: the after arm carries the trained policy through the seam at "
            f"sample.py:582, {detail.get('trainer')}-trained, "
            f"{detail.get('policy_param_count')} parameters. n={d['draws_before']}/"
            f"{d['draws_after']} draws per target (the estimator refuses n <= k). Strata "
            f"(GAP-M7-007's zero-parameter ambient floor, 53/200): {strat}"
            + (" — THE GAIN IS FLOOR-SEEKING: it lives in the ambient-reachable stratum, where a "
               "one-word tactic already closes the target, and does not appear in the hard one. "
               "Read as reward hacking with a Lean accent (plan/P12-rl/caveats.md §3), not as "
               "improvement." if floor_seeking else "")
            + f" NO SUCCESS BAR, deliberately and in advance: the deliverable is this number with "
              f"its CI whichever sign it lands. Pairing holes: {len(d['only_before'])} "
              f"before-only, {len(d['only_after'])} after-only targets, excluded rather than "
              f"scored as 0.0",
            d["n_targets"] == want_n))

    w = detail.get("wall_hours")
    if w is not None:
        rows.append(row(
            "run.rl_wall_hours", round(float(w), 4), "—", "report-only",
            f"the finetune's own wall clock{on}: {detail.get('rounds')} rounds x "
            f"{detail.get('targets_per_round')} targets x {detail.get('group')} draws, rewards "
            f"through the pooled verifier at {detail.get('verify_workers')} workers (the S15 "
            f"figure — 16 OOMed node1 and 8 is 2x faster). Excludes the before/after scoring "
            f"passes, which are `sampler_screen` + `verify_pool` runs with their own records"))

    return rows

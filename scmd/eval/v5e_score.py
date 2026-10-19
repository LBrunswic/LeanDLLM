"""`[S43f]`'s scoring: pass@k on the floor's complement, the paired gains, the bootstrap and D7.

PURE. Everything here is a function of files the draw, the verifier and the floor wrote; nothing
samples, verifies or opens a card, so the decision can be re-derived by anyone from the campaign
directory. `s43f_measurements(detail, gate)` is the emitter; `cmd_v5e_score` (`scmd.eval.cli`)
gathers `detail` and writes `measurements.json`, which `make report STAGE=S43f MODULE=runs
MEASUREMENTS=…` reads.

THE RULE IS THE SIGNED BLOCK'S, TRANSCRIBED (`config/gates.toml` `[S43f]`, signed 2026-10-04):
  gain_c,s(t) = arm c's pass@32 at seed s on target t, minus `none`'s at the same seed, over the
  complement of the ambient floor on the population, from 64 draws each (the unbiased estimator).
  Arm c QUALIFIES iff mean_t gain_c,s(t) > 0 for s = 1 AND s = 2, and the 95% bootstrap interval of
  the two-seed mean gain excludes 0. The interval resamples targets with replacement,
  `decision_resamples` times, with `decision_seed`. D7 = none if no arm qualifies, the qualifying
  arm if one does, and the larger two-seed mean gain if both do (lean_core on an exact tie).
Two readings the block leaves to the implementation, fixed here and nowhere else:
  * the two-seed mean gain of target t is (gain_c,1(t) + gain_c,2(t)) / 2, and the bootstrap
    statistic is its mean over a resample of the complement's targets (one index draw per
    resample, shared by both seeds, so the pairing by target is kept);
  * the interval is the percentile interval, `numpy.quantile` (linear) at (1 − ci)/2 and
    (1 + ci)/2 of the resampled statistics, drawn by `numpy.random.default_rng(decision_seed)`.

AND THE PILOT IS UNREAD — D7 stays `none` — if any validity row fails or is missing. `pass_at_k`
refuses n ≤ k, so a target short of draws is a validity failure and never a quietly dropped term.
An UNVERIFIED candidate (a worker that died at every bisection, or a candidate never answered) and a
candidate that did not DECODE are both failures: `c` counts `accepted` only.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from scmd.eval.passk import pass_at_k

ACCEPTED = "accepted"
UNVERIFIED = "unverified"
DECODE_ERROR = "decode_error"
NONE_ARM = "none"
TIE_ARM = "lean_core"          # "lean_core on an exact tie: the smaller core"
K_HEADLINE = 32
REPORT_KS = (1, 32, 128)


class ScoreError(ValueError):
    pass


@dataclass
class Job:
    """One checkpoint's draws, joined to their verdicts: `per_target[key]` is one verdict per draw,
    in draw order."""

    arm: str
    seed: int
    epochs_completed: int | None
    run_epochs: int | None
    identity: str
    population_sha: str
    per_target: dict[str, list[str]] = field(default_factory=dict)
    ablation: str | None = None
    #: The code-tree scorer's inputs (`scmd.eval.tt_score`), all defaulted so `s43f_measurements`,
    #: which reads none of them, is unchanged. `run_tier` is the RUN's tier (the manifest's, which
    #: `v5e-draw` records): `arm` above is the VIEW's D7 core arm and is `none` for X-066, X-067's
    #: flat reading and X-074 alike. `init_seed` is the seed the run's weights were built with, for
    #: the `distinct_init` row. `manifest` is the job's whole manifest (checkpoint, sampler entry,
    #: wall time, `tree_statuses`), and `tree_statuses` the per-draw `tree_status` counts of a tree
    #: job's records (None for a flat job), which the bug-counter row cross-checks against it.
    run_tier: str | None = None
    init_seed: int | None = None
    manifest: dict[str, Any] = field(default_factory=dict)
    tree_statuses: dict[str, int] | None = None
    #: X-074 fix (WP-C, 2026-10-19): the RUN's arm as the draw recorded it (`run_arm`, written by
    #: the AR branch of `v5e-draw` only), beside the VIEW's D7 `arm`. `label` is the name the
    #: scorer keys the job by — `arm` unless the stage declares `arms_by_tier`, in which case it is
    #: that table's name for `run_tier` (`label_jobs`). Two flat runs on one view (X-066's control
    #: and X-074's AR arm) both read `arm = "none"` and collided as "two headline jobs"; keyed by
    #: tier they are two arms.
    run_arm: str | None = None
    label: str = ""

    def __post_init__(self) -> None:
        if not self.label:
            self.label = str(self.arm)

    def nc(self, key: str) -> tuple[int, int]:
        v = self.per_target.get(key, [])
        return len(v), sum(1 for x in v if x == ACCEPTED)


#: the manifest key a TREE job's PRINTED layer carries (`render -> tree_print` filled each `ok`
#: tree's `text`, or its `decode_error`: `render_error:…` / `tree_print_failed:…`)
TEXT_LAYER_KEY = "printed_by"
TREE_SAMPLER = "TreeSampler"


def require_text_layer(manifest: Mapping[str, Any] | None,
                       draws: Sequence[Mapping[str, Any]] = ()) -> None:
    """REFUSE a code-tree draw job that has no rendered text layer. A `TreeSampler` job's raw
    `draws.jsonl` holds trees, not text (`v5e_draw.tree_record`: `text` null by design); scored as
    it stands, EVERY draw reads `decode_error` and the job's pass@k is a confident 0 that measures
    nothing. The job must first go through `render -> tree_print` (its manifest then carries
    `printed_by`). The record half is checked whatever the manifest says: an `ok` tree with neither
    a text nor a `decode_error` was never printed, and is refused too."""
    if (((manifest or {}).get("sampler") or {}).get("class") == TREE_SAMPLER
            and not (manifest or {}).get(TEXT_LAYER_KEY)):
        raise ScoreError("a TreeSampler draw job with no rendered text layer (no "
                         f"{TEXT_LAYER_KEY!r} in its manifest): render and tree_print it first — "
                         "scored raw, every draw would read decode_error")
    for d in draws:
        if d.get("tree_status") == "ok" and d.get("text") is None and d.get("decode_error") is None:
            raise ScoreError(f"tree draw {d.get('target')!r}#{d.get('draw')} is an ok tree with no "
                             "text and no decode_error: it was never rendered and printed")


def join(draws: Sequence[Mapping[str, Any]], verdicts: Mapping[tuple[str, str], str]
         ) -> tuple[dict[str, list[str]], Counter]:
    """Draw records + `(target, proof_sha) -> verdict` -> `key -> [verdict per draw]`, and the
    count of each verdict. A decodable draw with no verdict is UNVERIFIED (never verified is never
    a pass); an undecodable one is `decode_error`. An unprinted code-tree draw is REFUSED
    (`require_text_layer`), never counted as `decode_error`."""
    require_text_layer(None, draws)
    by: dict[str, list[tuple[int, str]]] = {}
    cnt: Counter = Counter()
    for d in draws:
        if d.get("decode_error") is not None or d.get("text") is None:
            v = DECODE_ERROR
        else:
            v = verdicts.get((d["target"], d["proof_sha"]), UNVERIFIED)
        by.setdefault(d["target"], []).append((int(d["draw"]), v))
        cnt[v] += 1
    out = {}
    for k, xs in by.items():
        idx = [i for i, _ in xs]
        if len(set(idx)) != len(idx):
            raise ScoreError(f"target {k!r}: a draw index repeats; two jobs were concatenated")
        out[k] = [v for _, v in sorted(xs)]
    return out, cnt


def pass_table(job: Job, keys: Sequence[str], k: int) -> dict[str, float]:
    """`key -> pass@k` over `keys`. RAISES (through `pass_at_k`) when a target has n ≤ k."""
    out = {}
    for t in keys:
        n, c = job.nc(t)
        out[t] = pass_at_k(n, c, k)
    return out


def mean(xs: Sequence[float]) -> float:
    if not xs:
        raise ScoreError("a mean over zero targets is not a number")
    return float(sum(xs) / len(xs))


def bootstrap_means(values: Sequence[float], *, resamples: int, seed: int) -> Any:
    """The resampled means of `values` (with replacement), one per resample, in the rng's order.
    `bootstrap_ci` and the two-sided p-value both read THIS vector, so the interval and the p are
    one draw and agree with each other by construction."""
    v = np.asarray(values, dtype=np.float64)
    if v.size == 0:
        raise ScoreError("a bootstrap over zero targets")
    rng = np.random.default_rng(int(seed))
    idx = rng.integers(0, v.size, size=(int(resamples), v.size))
    return v[idx].mean(axis=1)


def bootstrap_ci(values: Sequence[float], *, resamples: int, seed: int, ci: float) -> tuple[float, float]:
    """The percentile interval of the mean of `values` under resampling with replacement."""
    return ci_of(bootstrap_means(values, resamples=resamples, seed=seed), ci)


def ci_of(stats: Any, ci: float) -> tuple[float, float]:
    lo, hi = np.quantile(np.asarray(stats, dtype=np.float64), [(1.0 - ci) / 2.0, (1.0 + ci) / 2.0])
    return float(lo), float(hi)


def p_two_sided(stats: Any, mean_gain: float) -> float:
    """The bootstrap two-sided p-value of "the mean gain is 0": the fraction of resampled means on
    the OTHER side of 0 from the observed mean (<= 0 for a positive mean, >= 0 for a negative one),
    doubled, clamped to [0, 1]. A mean of exactly 0 is p = 1. Resolution is 1/resamples: a p of 0
    says "no resample crossed", not "impossible", which is why the stanza's `decision_resamples`
    is part of the rule."""
    st = np.asarray(stats, dtype=np.float64)
    if mean_gain == 0.0:
        return 1.0
    other = float(np.mean(st <= 0.0) if mean_gain > 0.0 else np.mean(st >= 0.0))
    return float(min(1.0, max(0.0, 2.0 * other)))


def holm_adjust(pvals: Mapping[str, float]) -> dict[str, float]:
    """Holm-Bonferroni step-down over one FAMILY of tests (Holm 1979, Scand. J. Statist. 6:65-70,
    "A simple sequentially rejective multiple test procedure"): sort the m raw
    p-values ascending, multiply the i-th (1-based) by (m - i + 1), take the running maximum so the
    adjusted values are monotone, clamp at 1. Reject H_i iff the adjusted p_i < alpha. Controls the
    family-wise error at alpha for any dependence between the tests — the arm-vs-control gains
    share the control run, so they are dependent, and Bonferroni's bound is the one that holds."""
    items = sorted(((str(k), float(v)) for k, v in pvals.items()), key=lambda kv: (kv[1], kv[0]))
    m = len(items)
    out: dict[str, float] = {}
    running = 0.0
    for i, (k, p) in enumerate(items, start=1):
        running = max(running, min(1.0, (m - i + 1) * p))
        out[k] = running
    return out


def decide(gains: Mapping[str, Mapping[int, Mapping[str, float]]], keys: Sequence[str], *,
           seeds: Sequence[int], resamples: int, seed: int, ci: float) -> dict[str, Any]:
    """D7 by the signed rule. `gains[arm][seed][key]` over the complement's `keys`."""
    per_arm: dict[str, Any] = {}
    for arm, by_seed in gains.items():
        if any(s not in by_seed for s in seeds):
            per_arm[arm] = {"qualifies": False, "reason": "a seed is missing"}
            continue
        means = {s: mean([by_seed[s][t] for t in keys]) for s in seeds}
        two = [sum(by_seed[s][t] for s in seeds) / len(seeds) for t in keys]
        lo, hi = bootstrap_ci(two, resamples=resamples, seed=seed, ci=ci)
        positive = all(m > 0 for m in means.values())
        excludes = not (lo <= 0.0 <= hi)
        per_arm[arm] = {"mean_gain": {f"seed{s}": means[s] for s in seeds},
                        "two_seed_mean_gain": mean(two), "ci": [lo, hi],
                        "positive_every_seed": positive, "ci_excludes_0": excludes,
                        "qualifies": bool(positive and excludes)}
    q = [a for a, r in per_arm.items() if r["qualifies"]]
    if not q:
        d7 = NONE_ARM
    elif len(q) == 1:
        d7 = q[0]
    else:
        best = max(per_arm[a]["two_seed_mean_gain"] for a in q)
        top = [a for a in q if per_arm[a]["two_seed_mean_gain"] == best]
        d7 = top[0] if len(top) == 1 else (TIE_ARM if TIE_ARM in top else sorted(top)[0])
    return {"d7": d7, "qualifying": q, "arms": per_arm}


def label_jobs(jobs: Sequence[Job], gate: Mapping[str, Any]) -> str:
    """Name every job by the STAGE's arm table and return the control arm's name.

    `[<stage>.thresholds].arms_by_tier = { "<run_tier>" = "<arm>" }` keys a job by the tier of the
    RUN that drew it (`Job.run_tier`, from the manifest `v5e-draw` writes), as `tt_score.assign`
    does for the code-tree campaign; a job with no `run_tier`, or a tier the table does not name,
    is REFUSED rather than filed under the view's D7 arm. `control_tier` names the control's tier;
    its arm name is returned. Without `arms_by_tier` ([S43f], [S43h]) the label is the view's
    `arm` and the control is `none`, byte for byte the pre-v6 reading.
    """
    by_tier = {str(k): str(v) for k, v in (gate.get("arms_by_tier") or {}).items()}
    control_tier = str(gate.get("control_tier") or "")
    if not by_tier:
        if control_tier:
            raise ScoreError("control_tier is declared without arms_by_tier: a control tier can only "
                             "be read through the tier -> arm table")
        for j in jobs:
            j.label = str(j.arm)
        return NONE_ARM
    for j in jobs:
        where = f"draw job (view arm {j.arm!r}, run_arm {j.run_arm!r}, seed {j.seed}, " \
                f"epoch {j.epochs_completed}, {j.identity})"
        if not j.run_tier:
            raise ScoreError(f"{where} records no run_tier: it cannot be keyed to a declared arm "
                             "(re-draw with a v5e-draw that records it, or keep it out of draws/)")
        if str(j.run_tier) not in by_tier:
            raise ScoreError(f"{where}: run_tier {j.run_tier!r} is not in arms_by_tier "
                             f"({sorted(by_tier)})")
        j.label = by_tier[str(j.run_tier)]
    if control_tier:
        if control_tier not in by_tier:
            raise ScoreError(f"control_tier {control_tier!r} is not in arms_by_tier ({sorted(by_tier)})")
        return by_tier[control_tier]
    if NONE_ARM not in by_tier.values():
        raise ScoreError(f"no control: arms_by_tier names no {NONE_ARM!r} arm and the stage declares "
                         "no control_tier")
    return NONE_ARM


#: THE SINGLE-RUN RULE'S GAIN FLOOR, pre-registered by the v6 deck (doc/v6beta-arms-2026-10-19.md
#: r4: one seed per arm; the test rejects AND |mean gain| >= 0.02). PROVENANCE OF 0.02 (review F3,
#: r4 change #12): the decision rule reads a PAIRED GAIN (arm minus control, by target, one seed),
#: so the relevant seed noise is the spread of that gain across seeds, which v5e measured —
#: `eval.s43f_paired_gain.lean_core` -0.012975 (seed 1) vs -0.032192 (seed 2), spread 0.019217
#: (/data/scmd/data/s43f_v1/score/SUMMARY.json); top100 0.005641; [S43h] lean_core_shown 0.011014,
#: init_shown 0.002579 (s43h_v1/score-headline). The largest, rounded UP to the next 0.01, is 0.02;
#: `tests/fixtures/v5e_paired_gain_spread.json` carries the four pairs and the test re-derives it.
#: It is the max of n = 2 draws per arm, not a variance estimate, and the deck says so. The gate
#: key `min_abs_gain` is authoritative; this constant is the deck's figure for the draft block and
#: for the test that pins the two equal, never a default the emitter falls back to.
MIN_ABS_GAIN_DECK = 0.02
#: r3's figure, SUPERSEDED: the seed spread of a LEVEL (lean_core pass@32 0.0895 vs 0.0780 = 0.0115),
#: which the rule never reads, and dominated anyway by the l1seq arm-minus-control CI (+-0.021).
MIN_ABS_GAIN_R3 = 0.012

BETTER, WORSE, UNDECIDED = "better", "worse", "undecided"


def decide_single(gains: Mapping[str, Mapping[int, Mapping[str, float]]], keys: Sequence[str], *,
                  seed_id: int, resamples: int, seed: int, ci: float,
                  min_abs_gain: float, holm: bool = False) -> dict[str, Any]:
    """The ONE-SEED rule, beside `decide()` (the two-seed rule, untouched for [S43f]/[S43h]).

    Per arm: the mean over the complement's `keys` of gain(t) at the single seed `seed_id`, its
    paired target-bootstrap percentile interval (`bootstrap_ci`, the same resampler and quantile
    as the two-seed rule), the two-sided bootstrap p-value of "gain = 0" (`p_two_sided`, read off
    the SAME resampled means), and a TWO-SIDED verdict:
      * `holm = False` (every stanza before the v6 draft): `better` iff the interval excludes 0,
        the mean is positive and |mean| >= `min_abs_gain`; `worse` symmetrically; `undecided`
        otherwise.
      * `holm = True` (v6, review F3): the arm-vs-control tests of one stanza are a FAMILY, and
        seven of them at 95% carry a family-wise error near 30%. The raw p-values are
        Holm-adjusted (`holm_adjust`) over every arm that has a seed, and `better` / `worse`
        require the ADJUSTED p below alpha = 1 - `ci` AND |mean| >= `min_abs_gain` (the sign from
        the mean). The interval is still reported; it no longer decides.
    No arm is chosen over another — each is its own question against the control.
    """
    if float(min_abs_gain) <= 0.0:
        raise ScoreError(f"min_abs_gain must be > 0 (got {min_abs_gain}): a one-seed rule with no "
                         "gain floor reads seed noise as a difference between arms")
    alpha = 1.0 - float(ci)
    per_arm: dict[str, Any] = {}
    raw_p: dict[str, float] = {}
    for arm, by_seed in gains.items():
        if int(seed_id) not in by_seed:
            per_arm[arm] = {"verdict": UNDECIDED, "reason": f"seed {seed_id} is missing"}
            continue
        g = [float(by_seed[int(seed_id)][t]) for t in keys]
        m = mean(g)
        stats = bootstrap_means(g, resamples=resamples, seed=seed)
        lo, hi = ci_of(stats, ci)
        p = p_two_sided(stats, m)
        raw_p[arm] = p
        per_arm[arm] = {"seed": int(seed_id), "mean_gain": m, "ci": [lo, hi],
                        "ci_excludes_0": not (lo <= 0.0 <= hi),
                        "abs_gain_ge_min": abs(m) >= float(min_abs_gain),
                        "min_abs_gain": float(min_abs_gain), "p": p, "alpha": alpha,
                        "p_holm": None, "rule": "holm" if holm else "ci"}
    adjusted = holm_adjust(raw_p) if holm else {}
    for arm, r in per_arm.items():
        if "ci" not in r:
            continue
        m, big = r["mean_gain"], r["abs_gain_ge_min"]
        if holm:
            r["p_holm"] = adjusted[arm]
            r["family_size"] = len(raw_p)
            rejects = adjusted[arm] < alpha
        else:
            rejects = r["ci_excludes_0"]
        r["rejects"] = bool(rejects)
        r["verdict"] = (BETTER if (rejects and big and m > 0) else
                        WORSE if (rejects and big and m < 0) else UNDECIDED)
    return {"arms": per_arm, "better": sorted(a for a, r in per_arm.items() if r["verdict"] == BETTER),
            "worse": sorted(a for a, r in per_arm.items() if r["verdict"] == WORSE),
            "holm": bool(holm), "alpha": alpha}


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    from scmd.report.s16 import _row as row
    return row(key, measured, target, tol, source, ok)


def s43f_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`(detail, [S43f.thresholds]) -> rows`. Pure. `detail` carries:
      · `population`  — `{"names": [...], "sha": str, "final": bool}`
      · `floor`       — `{"reachable": [...], "n_unverified": int, "battery": [...]}` or absent
      · `jobs`        — `[Job]`: every checkpoint's joined draws (headline and report-only epochs)
      · `conflicts`   — verdict conflicts over every verdict file read
      · `ptr16`       — `{(arm, seed): pointer_emission(...)}` at the epoch-16 checkpoint
      · `r9`          — `{arm: bool}` R9 at construction, when supplied (not this module's to measure)
      · `continuity`  — the fixture's `heldout600 ∩ test` block
    A quantity the campaign did not produce yields NO ROW (the scoreboard then names it missing)."""
    rows: list[dict[str, Any]] = []
    arms = [str(a) for a in gate["arms"]]
    seeds = [int(s) for s in gate["seeds"]]
    pop = detail.get("population") or {}
    names = list(pop.get("names") or [])
    jobs: list[Job] = list(detail.get("jobs") or [])
    floor = detail.get("floor")
    valid: dict[str, bool] = {}
    # X-074 fix: jobs are keyed by the stage's arm table over the RUN's tier (`label_jobs`), and the
    # control is the declared `control_tier`'s arm — `none` by the view's arm when the stage declares
    # no table, which is every stage before v6.
    control = label_jobs(jobs, gate)
    if control not in arms:
        raise ScoreError(f"the control arm {control!r} is not one of the stage's arms {arms}")
    single = len(seeds) == 1
    if single and gate.get("min_abs_gain") is None:
        raise ScoreError("a one-seed stanza (seeds = [s]) must pre-register `min_abs_gain`: the "
                         "single-run rule has no second seed to agree with, so its gain floor is the "
                         "whole protection against reading seed noise as an effect")

    epochs_ok = {int(gate["epochs"]), int(gate.get("epochs_fallback", gate["epochs"]))}
    headline: dict[tuple[str, int], Job] = {}
    for j in jobs:
        if j.ablation is None and j.run_epochs in epochs_ok and j.epochs_completed == j.run_epochs:
            if (j.label, j.seed) in headline:
                raise ScoreError(f"two headline jobs for {j.label} seed {j.seed} (view arm {j.arm!r}, "
                                 f"run_tier {j.run_tier!r}, run_arm {j.run_arm!r})")
            headline[(j.label, j.seed)] = j
    want = [(a, s) for a in arms for s in seeds]
    have = [p for p in want if p in headline]
    run_epochs = sorted({headline[p].run_epochs for p in have})
    ok = len(have) == len(want) and len(run_epochs) == 1
    valid["runs_complete"] = ok
    rows.append(_row("eval.s43f_runs_complete", len(have), len(want), "==",
                     f"[m] (arm, seed) pairs with draws at their LAST epoch ({sorted(have)}); every "
                     f"run at one epoch count {run_epochs} (100, or the pre-registered fallback, "
                     f"chosen once for all six).", ok))

    hosts = [str(h) for h in (gate.get("draw_hosts") or ())]
    if hosts:
        # AMENDED 2026-10-07 (the maintainer: draws may run on other cards). The decision rule pairs
        # arm c with `none` AT THE SAME SEED, so the unit that must be one card's is a (checkpoint
        # epoch, seed) group: its three arms on one card, every pairing the rule makes card-internal.
        # Different groups may use different cards among `draw_hosts`.
        groups: dict[tuple[Any, int], set[str]] = {}
        for j in jobs:
            groups.setdefault((j.epochs_completed, j.seed), set()).add(j.identity)
        split = {f"epoch{e}.seed{s}": sorted(v) for (e, s), v in sorted(groups.items(), key=str)
                 if len(v) > 1}
        outside = sorted({j.identity for j in jobs if j.identity.split("|")[0] not in hosts})
        worst = max((len(v) for v in groups.values()), default=0)
        ok = bool(jobs) and not split and not outside
        valid["draw_host"] = ok
        rows.append(_row("eval.s43f_draw_host", worst if ok else {"split": split, "outside": outside},
                         1, "== 1 distinct per (epoch, seed)",
                         f"[m] host|device|card per (checkpoint epoch, seed) group ({len(jobs)} jobs, "
                         f"{len(groups)} groups), each on one of {hosts}. GAP-M7-008: an identical "
                         f"checkpoint flipped 11 of 200 targets across machines, so every paired "
                         f"comparison the decision rule makes is drawn on ONE card.", ok))
    else:
        idents = sorted({j.identity for j in jobs})
        ok = len(idents) == 1
        valid["draw_host"] = ok
        rows.append(_row("eval.s43f_draw_host", idents[0] if ok else idents, 1, "== 1 distinct",
                         f"[m] host|device|card of every draw job ({len(jobs)} jobs). GAP-M7-008: an "
                         f"identical checkpoint flipped 11 of 200 targets across machines, so every "
                         f"draw of every arm is ONE card's.", ok))

    # The pinned sha: the scalar `test1000_population_sha` ([S43f]/[S43h]), or — a v6 stage, one
    # population per slice — `populations_sha = { <slice> = "<sha>" }` read at the population's
    # KEY (`detail["population"]["key"]`, the `--population-key`). A v6 stage scoring a key its
    # map does not pin reads an empty want and the row fails, which is the intended refusal.
    pop_key = str(pop.get("key") or "test1000")
    sha_map = {str(k): str(v) for k, v in (gate.get("populations_sha") or {}).items()}
    want_sha = str(sha_map.get(pop_key) or (gate.get("test1000_population_sha") if pop_key == "test1000"
                                           else "") or "")
    shas = sorted({j.population_sha for j in jobs} | ({pop.get("sha")} if pop.get("sha") else set()))
    ok = bool(want_sha) and shas == [want_sha] and bool(pop.get("final"))
    valid["population_sha"] = ok
    rows.append(_row("eval.s43f_population_sha", shas[0] if len(shas) == 1 else shas,
                     want_sha or "(not yet committed)", "==",
                     f"[m] the population's names sha (key {pop_key!r}, fixture final = "
                     f"{pop.get('final')}), and the sha each draw job recorded. The committed "
                     f"{'`populations_sha.' + pop_key + '`' if sha_map else '`test1000_population_sha`'} "
                     f"is the population; a draw over any other is a different measurement.", ok))

    floor_hit = set((floor or {}).get("reachable") or [])
    comp = [t for t in names if t not in floor_hit]
    draws_min = int(gate["draws_min"])
    counts = [len(j.per_target.get(t, [])) for j in headline.values() for t in comp]
    if counts:
        worst = min(counts)
        ok = worst >= draws_min
        valid["draws_min"] = ok
        rows.append(_row("eval.s43f_draws_min", worst, draws_min, ">=",
                         f"[m] fewest draws any scored complement target carries in any headline "
                         f"job. `pass_at_k` REFUSES n <= k, so a short job is a validity failure "
                         f"and never a dropped term.", ok))
    else:
        valid["draws_min"] = False

    vc: Counter = Counter()
    for j in headline.values():
        for t in names:
            vc.update(j.per_target.get(t, []))
    total = sum(vc.values())
    if total:
        frac = vc[UNVERIFIED] / total
        ok = frac <= float(gate["unverified_frac_max"])
        valid["unverified_frac"] = ok
        rows.append(_row("eval.s43f_unverified_frac", round(frac, 6), float(gate["unverified_frac_max"]),
                         "<=", f"[m] unverified headline candidates over all {total} "
                               f"({dict(sorted(vc.items()))}); each counted a FAILURE in pass@k.", ok))
    else:
        valid["unverified_frac"] = False

    if "conflicts" in detail:
        conf = int(detail["conflicts"])
        ok = conf <= int(gate["verdict_conflicts_max"])
        valid["verdict_conflicts"] = ok
        rows.append(_row("eval.s43f_verdict_conflicts", conf, int(gate["verdict_conflicts_max"]), "<=",
                         "[m] (target, proof sha) keys two verdict files answer differently. "
                         "Verification is the deterministic half and must be a function.", ok))
    else:
        valid["verdict_conflicts"] = False

    r9 = detail.get("r9") or {}
    for a in arms:
        valid[f"r9.{a}"] = bool(r9.get(a, False))
        # The R9 input is EMITTED as a row when given (post-mortem 2026-10-12 §2.4: it used to be
        # validity input only, so `eval.<stage>_r9_in_band.<arm>` had no producer). Not given, no row:
        # the scoreboard names it missing and the validity map already reads it as failed.
        if a in r9:
            rows.append(_row(f"eval.s43f_r9_in_band.{a}", bool(r9[a]), True, "==",
                             f"[m] R9 at construction for arm {a}, as the --r9 file states it (mass and "
                             f"argmax rate inside [S9.thresholds]'s band at the arm's own V_out).",
                             bool(r9[a])))

    # ── the stop clause at epoch 16 (a review trigger) ──────────────────────────────────────────
    ptr = detail.get("ptr16") or {}
    pmin = float(gate["pointer_emission_ratio_epoch16_min"])
    for (a, s), p in sorted(ptr.items()):
        r = p.get("ratio")
        rows.append(_row(f"eval.s43f_pointer_emission_ratio_epoch16.{a}.seed{s}",
                         None if r is None else round(float(r), 6), pmin, ">=",
                         f"[m] epoch-16 EMA: predicted pointer share {p.get('pred_share')} over gold "
                         f"pointer share {p.get('gold_share')} on {p.get('n_real_masked')} masked REAL "
                         f"proof positions of {p.get('n_rows')} held-out rows. Below the bound the "
                         f"arms STOP and return to the maintainer (a review trigger).",
                         r is not None and float(r) >= pmin))

    # ── the floor and the headline on its complement ────────────────────────────────────────────
    if floor is not None and names:
        f = len(floor_hit & set(names)) / len(names)
        # keyed by the POPULATION (`eval.ambient_floor_v5e_test1000` for every pre-v6 stage; a v6
        # slice's floor is `eval.ambient_floor_v5e_<slice>`), one floor per population.
        rows.append(_row(f"eval.ambient_floor_v5e_{pop_key}", round(f, 6), None, "report-only",
                         f"[m] {len(floor_hit & set(names))} of {len(names)} targets closed by the "
                         f"zero-parameter battery ({len(floor.get('battery') or [])} tactics, "
                         f"GAP-M7-007), kernel mode; {floor.get('n_unverified', 0)} battery checks "
                         f"unverified. The complement is the other {len(comp)}."))

    tables: dict[tuple[str, int], dict[str, float]] = {}
    for (a, s), j in sorted(headline.items()):
        if not comp or any(len(j.per_target.get(t, [])) <= K_HEADLINE for t in comp):
            continue
        tab = pass_table(j, comp, K_HEADLINE)
        tables[(a, s)] = tab
        rows.append(_row(f"eval.pass32_v5e_complement.{a}.seed{s}", round(mean(list(tab.values())), 6),
                         None, "report-only",
                         f"[m] pass@32 (Codex's unbiased estimator) over the {len(comp)} complement "
                         f"targets, EMA weights, epoch {j.epochs_completed}, "
                         f"{sum(1 for t in comp if j.nc(t)[1])} ever solved."))

    # ── the decision ────────────────────────────────────────────────────────────────────────────
    gains: dict[str, dict[int, dict[str, float]]] = {}
    for a in arms:
        if a == control:
            continue
        for s in seeds:
            if (a, s) in tables and (control, s) in tables:
                g = {t: tables[(a, s)][t] - tables[(control, s)][t] for t in comp}
                gains.setdefault(a, {})[s] = g
                rows.append(_row(f"eval.s43f_paired_gain.{a}.seed{s}", round(mean(list(g.values())), 6),
                                 0.0, "> (decision input)",
                                 f"[m] mean over the {len(comp)} complement targets of pass@32({a}) − "
                                 f"pass@32({control}), seed {s}, paired by target."))
    dec = None
    if gains and single:
        # THE SINGLE-RUN RULE (v6, one seed per arm): three rows per arm, no D7 pick, and the
        # two-seed rows (`_paired_gain_ci95`, `_qualifies`, `_d7`) are NOT emitted — they are the
        # two-seed rule's and a one-seed stanza has not run it.
        # `holm` (v6, review F3): Holm-Bonferroni over the stanza's arm-vs-control family. Absent
        # on every pre-v6 stanza, where the interval decides as it always did.
        holm = bool(gate.get("holm", False))
        sd = decide_single(gains, comp, seed_id=seeds[0], resamples=int(gate["decision_resamples"]),
                           seed=int(gate["decision_seed"]), ci=float(gate["decision_ci"]),
                           min_abs_gain=float(gate["min_abs_gain"]), holm=holm)
        unread = sorted(k for k, v in valid.items() if not v)
        for a, r in sd["arms"].items():
            if "ci" not in r:
                rows.append(_row(f"eval.s43f_single_verdict.{a}", UNDECIDED,
                                 f"{BETTER} | {WORSE} | {UNDECIDED}", "decision",
                                 f"[m] single-run rule for arm {a} against {control}: {r['reason']}."))
                continue
            rows.append(_row(f"eval.s43f_single_gain.{a}", round(float(r["mean_gain"]), 6),
                             f"|gain| >= {gate['min_abs_gain']}", "decision input",
                             f"[m] mean over the {len(comp)} complement targets of pass@32({a}) − "
                             f"pass@32({control}) at the single seed {r['seed']}, paired by target; "
                             f"|gain| >= min_abs_gain = {r['abs_gain_ge_min']}."))
            rows.append(_row(f"eval.s43f_single_ci95.{a}", [round(x, 6) for x in r["ci"]],
                             "excludes 0", "decision input",
                             f"[m] {gate['decision_resamples']} resamples of the complement's targets "
                             f"(seed {gate['decision_seed']}), percentile interval of the seed-"
                             f"{r['seed']} mean gain; excludes 0 = {r['ci_excludes_0']}."))
            rows.append(_row(f"eval.s43f_single_p.{a}", round(float(r["p"]), 6),
                             f"< {r['alpha']:.4g}" if not holm else "(input to Holm)",
                             "decision input" if not holm else "report-only",
                             f"[m] two-sided bootstrap p of 'mean gain = 0' for arm {a} against "
                             f"{control}: the fraction of the {gate['decision_resamples']} resampled "
                             f"means on the other side of 0 from the observed mean, doubled, "
                             f"clamped (resolution 1/{gate['decision_resamples']})."))
            if holm:
                rows.append(_row(f"eval.s43f_single_p_holm.{a}", round(float(r["p_holm"]), 6),
                                 f"< {r['alpha']:.4g}", "decision input",
                                 f"[m] Holm-Bonferroni adjusted p for arm {a} over the stanza's "
                                 f"family of {r['family_size']} arm-vs-{control} tests "
                                 f"(Holm 1979); rejects at alpha = {r['alpha']:.4g}: "
                                 f"{r['rejects']}."))
            verdict = UNDECIDED if unread else r["verdict"]
            test_says = (f"Holm-adjusted p {r['p_holm']:.6f} < alpha {r['alpha']:.4g}: {r['rejects']}"
                         if holm else f"interval excludes 0: {r['ci_excludes_0']}")
            why = (f"UNREAD — validity not met: {unread}" if unread else
                   f"{test_says}; |gain| >= {r['min_abs_gain']}: "
                   f"{r['abs_gain_ge_min']}; sign {'+' if r['mean_gain'] > 0 else '-'}")
            rule = ("Holm-adjusted bootstrap p < alpha" if holm else "CI excludes 0")
            rows.append(_row(f"eval.s43f_single_verdict.{a}", verdict,
                             f"{BETTER} | {WORSE} | {UNDECIDED}", "decision",
                             f"[m] the single-run rule for arm {a} against {control} ({rule} "
                             f"AND |mean gain| >= min_abs_gain, two-sided): {why}."))
    elif gains:
        dec = decide(gains, comp, seeds=seeds, resamples=int(gate["decision_resamples"]),
                     seed=int(gate["decision_seed"]), ci=float(gate["decision_ci"]))
        for a, r in dec["arms"].items():
            if "ci" in r:
                rows.append(_row(f"eval.s43f_paired_gain_ci95.{a}", [round(x, 6) for x in r["ci"]],
                                 "excludes 0", "decision input",
                                 f"[m] {gate['decision_resamples']} resamples of the complement's targets "
                                 f"(seed {gate['decision_seed']}), percentile interval of the two-seed mean "
                                 f"gain {r['two_seed_mean_gain']:.6f}; qualifies = {r['qualifies']}."))
            # Per-arm qualification, emitted on its own ([S43h] asks one question per arm; [S43f]
            # folds them into one D7 pick below, which is unchanged).
            rows.append(_row(f"eval.s43f_qualifies.{a}", bool(r["qualifies"]), True, "decision",
                             f"[m] the signed rule for arm {a} against none: gain > 0 at every seed AND "
                             f"the {gate['decision_ci']} bootstrap interval of the two-seed mean excludes "
                             f"0 — {r.get('reason') or 'computed'}; qualifies = {r['qualifies']}.",
                             True))
    unread = sorted(k for k, v in valid.items() if not v)
    if not single and (dec is not None or unread):
        d7 = NONE_ARM if (unread or dec is None) else dec["d7"]
        why = (f"UNREAD — validity not met: {unread}; D7 stays `none` by the signed rule" if unread
               else f"qualifying arms {dec['qualifying']}")
        rows.append(_row("eval.s43f_d7", d7, "none | lean_core | top100", "decision",
                         f"[m] D7 by [S43f]'s signed rule: {why}."))

    # ── report-only ─────────────────────────────────────────────────────────────────────────────
    for ep_key, ep in (("eval.s43f_pass32_epoch16", 16), ("eval.s43f_pass32_epoch50", 50)):
        got = {}
        for j in jobs:
            if j.ablation is None and j.epochs_completed == ep and comp and \
                    all(len(j.per_target.get(t, [])) > K_HEADLINE for t in comp):
                got[f"{j.label}.seed{j.seed}"] = round(mean(list(pass_table(j, comp, K_HEADLINE).values())), 6)
        if got:
            rows.append(_row(ep_key, got, None, "report-only",
                             f"[m] pass@32 on the complement at the epoch-{ep} checkpoint, per arm and "
                             f"seed (EMA)."))
    for kk, key in ((1, "eval.s43f_pass1"), (128, "eval.s43f_pass128")):
        got = {}
        for (a, s), j in sorted(headline.items()):
            if comp and all(len(j.per_target.get(t, [])) > kk for t in comp):
                got[f"{a}.seed{s}"] = round(mean(list(pass_table(j, comp, kk).values())), 6)
        if got:
            rows.append(_row(key, got, None, "report-only",
                             f"[m] pass@{kk} on the complement at the last epoch, per arm and seed."))
        elif kk > K_HEADLINE and headline:
            print(f"NOT MEASURED: {key} — pass@{kk} needs more than {kk} draws per target; the "
                  f"headline jobs carry {min(counts) if counts else 0}")
    cont = detail.get("continuity")
    if cont:
        rows.append(_row("eval.s43f_heldout600_continuity",
                         {k: cont.get(k) for k in ("n_heldout600", "in_view", "test_side",
                                                   "train_side", "not_in_view", "in_test1000")},
                         None, "report-only",
                         "[m] where the frozen heldout600 lands in this view (the fixture's "
                         "continuity block); not gated, by the signed block."))
    return rows


__all__ = ["ACCEPTED", "BETTER", "DECODE_ERROR", "Job", "K_HEADLINE", "MIN_ABS_GAIN_DECK", "NONE_ARM",
           "REPORT_KS", "ScoreError", "TEXT_LAYER_KEY", "TIE_ARM", "TREE_SAMPLER", "UNDECIDED",
           "UNVERIFIED", "WORSE", "bootstrap_ci", "decide", "decide_single", "join", "label_jobs",
           "mean", "pass_table", "require_text_layer", "s43f_measurements"]

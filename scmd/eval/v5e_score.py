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

TWO ADDITIONS FOR THE v6 DRAFT (WP-O, 2026-10-24), neither of which changes a pre-v6 stanza's rows:
  * R11 (#33): an arm read through the TREE view (the stanza's `tree_arms`, or any arm whose headline
    job was drawn by a `TreeSampler`) is UNREAD on a slice unless that slice's tree gold control
    (`tools/measure/tree_gold_control.py --source sidecar`'s control.json, `tree_control_rows`)
    accepts at least `gold_accept_frac_min` — absent, foreign, sampled or failing, the arm is
    `undecided` and the other arms are untouched (`arm_unread`). The text controls never stand in.
  * provenance (#23): every input file the scorer read is hashed, and a write-time
    `<file>.sha256` sidecar beside it, when present, must match (`provenance_of`,
    `provenance_row`). The section "I/O helpers" below is the only code here that reads a file; it
    is a function of the file bytes and nothing else.
AND A6 INSIDE THE MAIN CAMPAIGN (WP-P6, 2026-10-25): an arm read through A6's DV view (the stanza's
`dv_arms`, or any arm drawn by a `DvSampler`) is UNREAD on a slice unless that slice's A6 gold AND
corrupt controls (`controls/<slice>/dv_{gold,corrupt}/`, `dv_control_rows`) pass on A6's view — the
tree rule, for A6's view; the text controls are refused where they are A6's. So a6 pairs with a0
target by target in ONE campaign, as every other arm of the Holm family does.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from scmd.common.sidecar import (SHA256_SIDECAR_SUFFIX, SIDECAR_ABSENT, SIDECAR_MALFORMED,
                                 SIDECAR_MISMATCH, SIDECAR_VERIFIED, read_sha256_sidecar,
                                 sidecar_status)
from scmd.common.sidecar import file_sha256 as sha256_file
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
    #: the job's directory as `v5e_cli.load_job` read it (None for a synthetic job): the files under
    #: it are hashed into the provenance row (#23); nothing else reads it
    source_dir: str | None = None
    #: WP-S1 (the measurement contract): the job's `scmd.eval.contract.JobStats` — one streaming pass
    #: over its draw records — set by `v5e-score` ONLY when the stanza declares `measurement_contract`;
    #: None otherwise, and nothing then reads it ([S43f]/[S43h] score byte for byte as before)
    contract: Any = None

    def __post_init__(self) -> None:
        if not self.label:
            self.label = str(self.arm)

    def nc(self, key: str) -> tuple[int, int]:
        v = self.per_target.get(key, [])
        return len(v), sum(1 for x in v if x == ACCEPTED)

    @property
    def checkpoint_key(self) -> str:
        """The checkpoint this job was drawn from, as the scorer keys it (the per-target column,
        the draw-host group): `e<epoch>` at a whole epoch — every [S43f]/[S43h] checkpoint, so
        their keys are unchanged — else `s<step>` from the manifest's checkpoint record (every v6
        read: `epochs_completed` is None off a whole epoch, `v5e_cli._checkpoint`; WP-M V12-02,
        V12-03). A manifest that records neither reads `eNone` and so collides with every other
        such job of its seed — refused or grouped together, never told apart by a guess."""
        if self.epochs_completed is not None:
            return f"e{self.epochs_completed}"
        step = (self.manifest.get("checkpoint") or {}).get("step")
        return "eNone" if step is None else f"s{int(step)}"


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


def verdict_of(verdicts: Mapping[Any, str], rec: Mapping[str, Any], default: str = UNVERIFIED) -> str:
    """One draw record's verdict, looked up BASE-AWARE (S50 #20): through
    `v5e_verify.VerdictMap.lookup(target, proof_sha, rec["base"])` when `verdicts` is one — the
    record's own BASE digest picks its line, so one text verified under two BASEs (an
    `a0+deps_removed` job beside its a0 headline) is answered per BASE, never refused or guessed —
    and by the two-part `(target, proof_sha)` key for a plain mapping (a synthetic test's). A
    record without `base` (drawn before S50) falls back to the two-part key, which RAISES
    (`VerifyError`) where two BASEs answered differently."""
    lookup = getattr(verdicts, "lookup", None)
    if lookup is not None:
        return lookup(rec["target"], rec["proof_sha"], rec.get("base"), default)
    return verdicts.get((rec["target"], rec["proof_sha"]), default)


def join(draws: Sequence[Mapping[str, Any]], verdicts: Mapping[Any, str]
         ) -> tuple[dict[str, list[str]], Counter]:
    """Draw records + their verdicts (`verdict_of`: base-aware on a `VerdictMap`) ->
    `key -> [verdict per draw]`, and the count of each verdict. A decodable draw with no verdict is
    UNVERIFIED (never verified is never a pass); an undecodable one is `decode_error`. An unprinted
    code-tree draw is REFUSED (`require_text_layer`), never counted as `decode_error`."""
    require_text_layer(None, draws)
    by: dict[str, list[tuple[int, str]]] = {}
    cnt: Counter = Counter()
    for d in draws:
        if d.get("decode_error") is not None or d.get("text") is None:
            v = DECODE_ERROR
        else:
            v = verdict_of(verdicts, d)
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
    q, d7 = d7_of(per_arm)
    return {"d7": d7, "qualifying": q, "arms": per_arm}


def d7_of(per_arm: Mapping[str, Mapping[str, Any]]) -> tuple[list[str], str]:
    """`(qualifying arms, D7)` from `decide`'s per-arm records — the signed pick, factored out so a
    per-arm UNREAD (R11: a tree arm without its tree control) can withdraw one arm and re-pick."""
    q = [a for a, r in per_arm.items() if r["qualifies"]]
    if not q:
        d7 = NONE_ARM
    elif len(q) == 1:
        d7 = q[0]
    else:
        best = max(per_arm[a]["two_seed_mean_gain"] for a in q)
        top = [a for a in q if per_arm[a]["two_seed_mean_gain"] == best]
        d7 = top[0] if len(top) == 1 else (TIE_ARM if TIE_ARM in top else sorted(top)[0])
    return q, d7


def label_jobs(jobs: Sequence[Job], gate: Mapping[str, Any]) -> str:
    """Name every job by the STAGE's arm table and return the control arm's name.

    `[<stage>.thresholds].arms_by_tier = { "<run_tier>" = "<arm>" }` keys a job by the tier of the
    RUN that drew it (`Job.run_tier`, from the manifest `v5e-draw` writes), as `tt_score.assign`
    does for the code-tree campaign; a job with no `run_tier`, or a tier the table does not name,
    is REFUSED rather than filed under the view's D7 arm. `control_tier` names the control's tier;
    its arm name is returned. Without `arms_by_tier` ([S43f], [S43h]) the label is the view's
    `arm` and the control is `none`, byte for byte the pre-v6 reading.
    """
    control = _label_jobs(jobs, gate)
    # WP-H: an evaluation-control job (`ablation`, e.g. `v5e-draw --ablation deps_removed`) of an
    # arm's checkpoint is its OWN label, `<arm>+<ablation>`, so its `per_target.jsonl` column never
    # overwrites the headline's and it can never be read as the arm.
    for j in jobs:
        if j.ablation:
            j.label = f"{j.label}+{j.ablation}"
    return control


#: The stanza whose key names the scorer's rows carry (`eval.s43f_…`, `train.s43f_…`); `stage_key`
#: is the ONE rename rule (`v5e_cli.stage_keys` applies it to every row, the NOT MEASURED line below
#: to the row it names).
ROW_STAGE = "S43f"


def stage_key(key: str, stage: str) -> str:
    """`eval.s43f_x` -> `eval.<stage>_x` (and `train.` likewise); any other key, and every key under
    `ROW_STAGE` itself, unchanged — so a report can never file one stage's measurement under
    another's key."""
    if stage == ROW_STAGE:
        return key
    low = stage.lower()
    for fam in ("eval", "train"):
        if key.startswith(f"{fam}.s43f_"):
            return f"{fam}.{low}_" + key[len(f"{fam}.s43f_"):]
    return key


#: The checkpoint the stop clause reads (`pointer_emission_ratio_epoch16_min`): epoch 16.
PTR_EPOCH = 16


def ptr16_by_label(records: Sequence[tuple[str, Mapping[str, Any]]],
                   gate: Mapping[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    """The stop clause's input: every `v5e-ptr` record at the epoch-16 checkpoint, keyed
    `(label, seed)` by THE SAME RULE `label_jobs` keys a draw job (WP-M V12-07). `records` is
    `[(where, record)]` — `where` names the file in a refusal.

    Under `arms_by_tier` the label is the table's name for the record's `run_tier` (`cmd_v5e_ptr`
    writes the --config's tier): every flat v6 arm's VIEW arm is `none`, so keying by it let one
    arm's record silently overwrite another's and the row for each arm never existed. A record with
    no `run_tier`, or a tier the table does not name, is REFUSED, as a job is. Without a table
    ([S43f], [S43h]) the label is the view's `arm`, byte for byte the pre-v6 reading. Two records
    for one `(label, seed)` are refused rather than one silently winning (the sort order of a
    directory listing is not a pre-registration)."""
    by_tier = {str(k): str(v) for k, v in (gate.get("arms_by_tier") or {}).items()}
    out: dict[tuple[str, int], dict[str, Any]] = {}
    seen: dict[tuple[str, int], str] = {}
    for where, r in records:
        if (r.get("checkpoint") or {}).get("epochs_completed") != PTR_EPOCH:
            continue
        if by_tier:
            tier = r.get("run_tier")
            if not tier:
                raise ScoreError(f"{where}: the epoch-16 pointer record (view arm {r.get('arm')!r}, "
                                 f"seed {r.get('seed')}) records no run_tier: it cannot be keyed to a "
                                 "declared arm (re-run v5e-ptr, which records it)")
            if str(tier) not in by_tier:
                raise ScoreError(f"{where}: the epoch-16 pointer record's run_tier {tier!r} is not in "
                                 f"arms_by_tier ({sorted(by_tier)})")
            label = by_tier[str(tier)]
        else:
            label = str(r["arm"])
        key = (label, int(r["seed"]))
        if key in out:
            raise ScoreError(f"two epoch-16 pointer records for {label} seed {key[1]}: "
                             f"{seen[key]}, {where}")
        out[key], seen[key] = dict(r), str(where)
    return out


def _label_jobs(jobs: Sequence[Job], gate: Mapping[str, Any]) -> str:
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


# ══ WP-H (v6 generation 1): the bridge check, the per-slice controls, deps_removed ════════════════
#: The sampler-entry keys that do NOT change the distribution a draw is a sample of, and so are left
#: out of `sampler_signature`: `early_exit` is bitwise the full loop (`SamplerConfig.early_exit`,
#: `ArSampler`'s docstring), `compact` and `shared_memory` are "samples of the same per-row process"
#: (`SamplerConfig.compact` / `.shared_memory`), `oom_halve` and `batch` change WHICH draws a flat
#: job realises (one generator per target, consumed per batch shape: `v5e_draw`'s module docstring;
#: only a tree job's rows are drawn per (target seed, draw index)) but not the distribution each
#: draw is a sample of (a halved re-take reproduces a job drawn at the halved batch, not the one
#: requested; WP-M V10-g02), and `sidecar` is a path. Every OTHER key is part of the signature, an
#: unknown one included: a knob this table does not name is assumed to matter.
SAMPLER_PERF_KNOBS = frozenset({"early_exit", "compact", "shared_memory", "oom_halve", "batch",
                                "sidecar"})


def sampler_signature(entry: Mapping[str, Any] | None) -> str:
    """A draw job's sampler as one comparable string, from its manifest's `sampler` entry.

    `l1seq/steps=512/T=0.7` — the X-064 sequential sampler (`ConfidenceSampler` with `syntax = l1`
    and `max_take_per_step = 1`; early exit is a performance knob); `confidence/steps=32/T=0.7` —
    [S43f]'s headline parallel-confidence sampler; anything else is its class and every
    distribution-relevant key, sorted. Two jobs are drawn "under the same sampler" iff their
    signatures are equal. An absent entry is `unknown`, which equals nothing a caller can declare."""
    if not entry:
        return "unknown"
    e = {str(k): v for k, v in entry.items() if str(k) not in SAMPLER_PERF_KNOBS}
    cls = str(e.pop("class", "unknown"))

    def fmt(v: Any) -> str:
        return f"{float(v):g}" if isinstance(v, float) else str(v)

    if cls == "ConfidenceSampler":
        steps, temp = e.pop("steps", None), e.pop("temperature", None)
        name = "confidence"
        if e.get("syntax") == "l1" and int(e.get("max_take_per_step", 0) or 0) == 1:
            e.pop("syntax")
            e.pop("max_take_per_step")
            name = "l1seq"
        extra = "".join(f"/{k}={fmt(v)}" for k, v in sorted(e.items()))
        return f"{name}/steps={steps}/T={fmt(temp) if temp is not None else None}{extra}"
    return cls + "".join(f"/{k}={fmt(v)}" for k, v in sorted(e.items()))


#: The stanza's sampler pins, as the manifest `sampler` entry key each one constrains. `sampler_
#: early_exit` and `draw_batch` are pinned too but are performance knobs (`SAMPLER_PERF_KNOBS`): the
#: distribution a draw is a sample of does not depend on them, so the protocol row does not read them.
#: perf/draw-speed adds two (Leo's ruling 2026-11-02, the default for new reads from [S50b]):
#: `draw_precision` (the entry's `precision`, recorded only when not fp32 — `v5e_cli.
#: confidence_sampler_entry`) and `sampler_abort_after_step` (the step cap, `SamplerConfig.
#: abort_after_step`). A stanza that declares neither — [S43f], [S43h], [S50] — reads exactly as
#: before: only DECLARED pins are checked, and an entry without either key has the signature it had.
STANZA_SAMPLER_KEYS = (("sampler", "class"), ("sampler_steps", "steps"),
                       ("sampler_temperature", "temperature"), ("sampler_syntax", "syntax"),
                       ("sampler_max_take_per_step", "max_take_per_step"),
                       ("draw_precision", "precision"),
                       ("sampler_abort_after_step", "abort_after_step"))
#: What a `ConfidenceSampler` entry means by OMITTING a key: it records a knob only when it differs
#: from the default (`v5e_draw.DrawConfig.as_dict` drops `syntax = "off"`; `v5e_cli.confidence_knobs`
#: drops every `SamplerConfig` default; `confidence_sampler_entry` drops `precision = "fp32"`).
#: Pinned against all three by test.
SAMPLER_ENTRY_DEFAULTS = {"syntax": "off", "max_take_per_step": 0, "precision": "fp32",
                          "abort_after_step": 0}


#: The stanza's TREE-arm sampler pins, as the manifest `sampler` entry key each constrains. A tree
#: arm (R11, `tree_arm_labels`) is drawn by the `TreeSampler` under its own pre-registered policy —
#: never under the flat pins, which describe a `ConfidenceSampler` — so its jobs are checked against
#: these instead (WP-P, ruling R22 / WP-M V13-02 B: a policy other than the stanza's is refused).
STANZA_TREE_SAMPLER_KEYS = (("tree_sampler_policy", "policy"),
                            ("tree_sampler_temperature", "temperature"))
#: Arms whose QUESTION is their sampler class (WP-P1, 2026-10-25): the stanza key that declares them,
#: the class their jobs must be drawn by, and the flat pins (`STANZA_SAMPLER_KEYS`' stanza keys) that
#: class RECORDS — and so is held to. The matched natural AR (A5, X-085: `v5e-draw --sampler ar`,
#: `v5e_cli.ar_sampler`) has no step budget, syntax or take schedule; A6 (X-083: `--sampler dv`,
#: `v5e_cli.dv_sampler`) has a step budget and the l1 grammar but no take cap. Under the flat pins
#: either would fail the protocol row and leave EVERY arm unread; undeclared, an arm drawn by one of
#: these classes still is (the flat pins name `ConfidenceSampler`), so a class arm is always a
#: declared intent. A stanza declaring neither key ([S43f], [S43h]) reads exactly as before.
SAMPLER_CLASS_ARMS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ar_arms", "ArSampler", ("sampler_temperature",)),
    ("dv_arms", "DvSampler", ("sampler_steps", "sampler_temperature", "sampler_syntax")),
)


def _pin_problems(j: Job, entry: Mapping[str, Any], pins: Mapping[str, Any],
                  defaults: Mapping[str, Any]) -> list[str]:
    out = []
    for k, want in sorted(pins.items()):
        got = entry[k] if k in entry else defaults.get(k)
        if got is None or (str(got) != str(want) and not (
                isinstance(got, (int, float)) and isinstance(want, (int, float)) and
                float(got) == float(want))):
            out.append(f"{j.label}.seed{j.seed}: {k} {got!r}, the stanza pins {want!r}")
    return out


def sampler_protocol(jobs: Sequence[Job], gate: Mapping[str, Any],
                     tree_arms: Sequence[str] = ()) -> dict[str, Any]:
    """THE DRAW PROTOCOL (WP-M V10-03, V12-06): the headline jobs the decision pairs must be drawn
    under ONE sampler (`sampler_signature`), and each must match every sampler key the stanza pins
    (`STANZA_SAMPLER_KEYS`). The paired gain and the bridge compare arms draw for draw; an arm drawn
    at another temperature, syntax, take schedule or step count is another measurement, and was
    paired and read `better` with nothing raised. `problems` non-empty is a validity failure (the
    caller makes every arm UNREAD); a stanza that pins no `sampler` is one too.

    TREE ARMS (WP-P, 2026-10-25). An arm in `tree_arms` (R11: the stanza's `tree_arms` and any arm
    drawn by a `TreeSampler`) is read through the tree view, and its question IS the tree sampler
    against the flat control, so it is not held to the flat signature. Its jobs must be drawn by
    the `TreeSampler`, under one signature among themselves, and match every tree pin the stanza
    declares (`STANZA_TREE_SAMPLER_KEYS`; `tree_sampler_policy` is the pre-registered draw policy,
    ruling R22 / V13-02). `signatures` stays the FLAT jobs' map (the row's measured value);
    `tree_signatures` is the tree jobs'.

    SAMPLER-CLASS ARMS (WP-P1, 2026-10-25; `SAMPLER_CLASS_ARMS`). An arm in the stanza's `ar_arms`
    (`dv_arms`) is drawn by `ArSampler` (`DvSampler`) — its question is that sampler against the
    control, like a tree arm's — so its jobs are held to that class, to the flat pins the class
    records, and to one signature per class (`class_signatures`, `class_pins`). A declared label
    that names no arm of the stanza (`arms` or an `arms_by_tier` value), or an arm declared in two
    classes (tree included), is a stanza error."""
    tree = {str(a) for a in tree_arms}
    known = {str(a) for a in gate.get("arms") or ()} | \
        {str(v) for v in (gate.get("arms_by_tier") or {}).values()}
    classes: dict[str, tuple[str, set[str], dict[str, Any]]] = {}
    claimed: dict[str, str] = {a: TREE_ARMS_KEY for a in tree}
    for key, cls, gkeys in SAMPLER_CLASS_ARMS:
        declared = {str(a) for a in (gate.get(key) or ())}
        if not declared:
            continue
        bad = sorted(declared - known)
        if bad:
            raise ScoreError(f"{key} {bad} name no arm of the stanza ({sorted(known)})")
        for a in sorted(declared):
            if a in claimed:
                raise ScoreError(f"arm {a!r} is declared in more than one sampler class "
                                 f"({claimed[a]}, {key})")
            claimed[a] = key
        # the pins the stanza DECLARES among those the class records (an omitted `syntax` in a DV
        # entry reads as the draw path's default, `SAMPLER_ENTRY_DEFAULTS`, as a flat entry's does)
        cpins = {"class": cls, **{ek: gate[gk] for gk, ek in STANZA_SAMPLER_KEYS
                                  if gk in gkeys and gate.get(gk) is not None}}
        classes[key] = (cls, declared, cpins)
    in_class = {a for _cls, d, _p in classes.values() for a in d}
    flat = [j for j in jobs if j.label.split("+", 1)[0] not in tree | in_class]
    trees = [j for j in jobs if j.label.split("+", 1)[0] in tree]
    pins = {ek: gate[gk] for gk, ek in STANZA_SAMPLER_KEYS if gate.get(gk) is not None}
    tpins = {"class": TREE_SAMPLER,
             **{ek: gate[gk] for gk, ek in STANZA_TREE_SAMPLER_KEYS if gate.get(gk) is not None}}
    by_sig: dict[str, list[str]] = {}
    by_tsig: dict[str, list[str]] = {}
    problems: list[str] = []
    if flat and "class" not in pins:
        problems.append("the stanza pins no `sampler`")
    for j in sorted(flat, key=lambda x: (x.label, x.seed)):
        entry = j.manifest.get("sampler") or {}
        by_sig.setdefault(sampler_signature(entry), []).append(f"{j.label}.seed{j.seed}")
        problems += _pin_problems(j, entry, pins, SAMPLER_ENTRY_DEFAULTS)
    for j in sorted(trees, key=lambda x: (x.label, x.seed)):
        entry = j.manifest.get("sampler") or {}
        by_tsig.setdefault(sampler_signature(entry), []).append(f"{j.label}.seed{j.seed}")
        problems += _pin_problems(j, entry, tpins, {})
    if len(by_sig) > 1:
        problems.append(f"the headline jobs were drawn under {len(by_sig)} samplers: {by_sig}")
    if len(by_tsig) > 1:
        problems.append(f"the tree arms' headline jobs were drawn under {len(by_tsig)} samplers: "
                        f"{by_tsig}")
    class_sigs: dict[str, dict[str, list[str]]] = {}
    for key, (cls, declared, cpins) in classes.items():
        mine = [j for j in jobs if j.label.split("+", 1)[0] in declared]
        sigs: dict[str, list[str]] = {}
        for j in sorted(mine, key=lambda x: (x.label, x.seed)):
            entry = j.manifest.get("sampler") or {}
            sigs.setdefault(sampler_signature(entry), []).append(f"{j.label}.seed{j.seed}")
            problems += _pin_problems(j, entry, cpins, SAMPLER_ENTRY_DEFAULTS)
        if len(sigs) > 1:
            problems.append(f"the {key} ({cls}) headline jobs were drawn under {len(sigs)} samplers: "
                            f"{sigs}")
        class_sigs[key] = sigs
    if not jobs:
        problems.append("no headline job")
    return {"signatures": by_sig, "tree_signatures": by_tsig, "pins": pins, "tree_pins": tpins,
            "class_signatures": class_sigs,
            "class_pins": {k: dict(v[2]) for k, v in classes.items()}, "problems": problems}


#: The deck's bridge tolerance (r4, ruling (9): "A1's 1x endpoint vs v5e `none` on the
#: statement-identical carried test1000 rows, within 0.02 at p@32, or no arm is read"). The gate key
#: `bridge_tolerance` is authoritative; this is the figure the draft block is pinned against.
BRIDGE_TOLERANCE_DECK = 0.02


def bridge_check(job: Job | None, bridge: Mapping[str, Any] | None, names: Sequence[str],
                 floor_hit: set, *, tolerance: float, resamples: int, seed: int,
                 ci: float) -> dict[str, Any]:
    """THE A1 BRIDGE CHECK (X-080, r4): the v6 arm's per-target pass@32 against a REFERENCE
    campaign's (v5e `none`), paired by target NAME, on the carried mathlib rows whose statement is
    identical across the v4.33.1 -> v4.34.0 pin change.

    `bridge` carries `reference` (`{target: (n, c)}`, one column of a `per_target.jsonl`),
    `reference_floor` (the targets the reference campaign's floor reached), `reference_sampler`
    (its DECLARED `sampler_signature`), `identical` (the population's `stmt_identical` keys, None
    when the fixture does not carry them) and `source`.

    LIKE WITH LIKE, OR NOT AT ALL. The pair is REFUSED (`problems` non-empty; the caller makes it a
    validity failure, so every arm is UNREAD) when the two sides were drawn under different
    samplers (`sampler_signature`) or different per-target draw counts, when either side lacks a
    target, or when the population says nothing about which statements are identical.

    THE POPULATION, a choice stated here: identical ∩ the scored population ∩ the reference's
    targets, MINUS the targets either side's ambient floor reaches — the complement, as `decide`
    scores, so a target a one-word tactic closes in either toolchain adds nothing to either side.
    `n` and every exclusion are reported.

    THE STATISTIC: the mean over those targets of pass@32(arm) − pass@32(reference) (Codex's
    unbiased estimator, `pass_at_k`), and its target-bootstrap percentile interval (`bootstrap_ci`:
    the resampler, quantile and seed the decision rule uses). `bridge_pass` iff |mean| <= the
    tolerance — the deck's rule, which names the point estimate. THE INTERVAL IS REPORTED, AND
    WHETHER IT MUST ALSO LIE INSIDE ±tolerance IS A PRE-REGISTRATION CHOICE NOT MADE HERE: it is
    exposed as `ci_inside` beside the verdict and decides nothing. (The deck states the check's own
    limit: with one seed and an l1seq CI of ±0.02 it cannot see a defect under ~0.03, so it is a
    gross-error guard; and A1 runs WSD where v5e ran cosine.) The two sides are different models
    on different cards, so GAP-M7-008's one-card rule — which protects a PAIRED difference of one
    checkpoint's draws — does not apply; the reference's card is whatever its campaign used."""
    problems: list[str] = []
    out: dict[str, Any] = {"problems": problems, "tolerance": float(tolerance)}
    if job is None:
        problems.append("the bridge arm has no headline job")
    if not bridge:
        problems.append("no reference campaign (--bridge-reference)")
        return out
    ref: Mapping[str, Sequence[int]] = bridge.get("reference") or {}
    identical = bridge.get("identical")
    out["reference_source"] = bridge.get("source")
    out["reference_sampler"] = str(bridge.get("reference_sampler") or "unknown")
    out["reference_rule"] = bridge.get("reference_rule")
    out["arm_sampler"] = sampler_signature((job.manifest if job is not None else {}).get("sampler"))
    if out["arm_sampler"] != out["reference_sampler"]:
        problems.append(f"sampler differs: arm {out['arm_sampler']!r} vs reference "
                        f"{out['reference_sampler']!r}")
    if identical is None:
        problems.append("the population carries no per-entry stmt_identical (carry_entries)")
        identical = []
    ident = set(identical)
    pop = set(names)
    ref_floor = set(bridge.get("reference_floor") or ())
    in_both = sorted(ident & pop & set(ref))
    floored = [t for t in in_both if t in floor_hit or t in ref_floor]
    targets = [t for t in in_both if t not in floor_hit and t not in ref_floor]
    out.update(n_identical=len(ident), n_identical_in_population=len(ident & pop),
               n_identical_in_reference=len(ident & set(ref)), n_floor_excluded=len(floored),
               n=len(targets), targets=targets)
    if not targets:
        problems.append("no statement-identical target is scored on both sides")
    if job is not None and targets:
        n_arm = sorted({job.nc(t)[0] for t in targets})
        n_ref = sorted({int(ref[t][0]) for t in targets})
        out["draws_arm"], out["draws_reference"] = n_arm, n_ref
        if n_arm != n_ref or len(n_arm) != 1:
            problems.append(f"draw counts differ: arm {n_arm} vs reference {n_ref} per target")
        elif n_arm[0] <= K_HEADLINE:
            problems.append(f"{n_arm[0]} draws per target cannot carry pass@{K_HEADLINE}")
    if problems:
        return out
    g = [pass_at_k(*job.nc(t), K_HEADLINE) - pass_at_k(int(ref[t][0]), int(ref[t][1]), K_HEADLINE)
         for t in targets]
    m = mean(g)
    lo, hi = bootstrap_ci(g, resamples=resamples, seed=seed, ci=ci)
    out.update(gain=m, ci=[lo, hi], bridge_pass=abs(m) <= float(tolerance),
               ci_inside=(lo >= -float(tolerance) and hi <= float(tolerance)))
    return out


def _control_problems(r: Mapping[str, Any], kind: str, pop_sha: str) -> tuple[list[str], int, str]:
    """`(problems, n, detail)` of one `load_controls` record — what makes a gold or corrupt control
    no evidence (another population, nothing scored, a near miss left unanswered), shared by the text
    view's controls (`control_rows`) and A6's (`dv_control_rows`)."""
    problems = []
    if r.get("population_sha") != pop_sha:
        problems.append(f"drawn over population {str(r.get('population_sha'))[:16]}, not "
                        f"{pop_sha[:16]}")
    n = int(r.get("n", 0))
    if n == 0:
        problems.append("zero scored records")
    n_de, n_unv = int(r.get("decode_errors", 0)), int(r.get("unverified", 0))
    if kind == "corrupt" and (n_de or n_unv):
        # WP-M X3-g01: `accepted <= corrupt_accepted_max` is evidence only over near misses the
        # verifier ANSWERED; one that did not decode (a raising corruption is ONE record for
        # its target) or was never answered is no rejection, and all of them would pass at 0.
        # (The counts read as `detail` below reads them; `load_controls` always writes both.)
        problems.append(f"{n_de} near misses did not decode and {n_unv} were never verified: "
                        "every scored near miss must reach a verdict")
    detail = (f"{r.get('accepted', 0)} accepted of {n} ({r.get('decode_errors', 0)} decode errors, "
              f"{r.get('unverified', 0)} unverified, {r.get('excluded', 0)} excluded: no pointer "
              f"to move) from {r.get('source')}")
    return problems, n, detail


def control_rows(controls: Mapping[str, Any] | None, slice_key: str, pop_sha: str,
                 gate: Mapping[str, Any], *, view: str | None = None,
                 dv_view: str | None = None) -> tuple[list[dict[str, Any]], bool]:
    """The gold (positive) and corrupt (negative) verifier controls of ONE population as rows:
    `eval.s43f_gold_accept_frac.<slice>` (gold proofs accepted over gold records, a decode error or
    an unverified gold a failure) and `eval.s43f_corrupt_accepted.<slice>` (near misses accepted;
    records with no pointer to move are EXCLUDED and counted, never scored). Bounds:
    `gold_accept_frac_min`, `corrupt_accepted_max`. Returns `(rows, valid)`: a control that is
    ABSENT, drawn over another population, or empty (a corrupt control with nothing to corrupt)
    is a validity failure — the slice is UNREAD — never a silent pass.

    R11 (WP-P6): these are the TEXT view's controls. A control recorded on A6's view (`dv_view`, the
    DV arms' jobs' view) is refused here — A6's controls never stand in for the text arms — and one
    recorded on another view than the text arms' (`view`, when their jobs record exactly one) too.
    A control that records no view, or a campaign whose text arms record none, is not compared."""
    rows: list[dict[str, Any]] = []
    c = controls or {}
    ok_all = True
    gmin = float(gate["gold_accept_frac_min"])
    cmax = int(gate["corrupt_accepted_max"])
    for kind in ("gold", "corrupt"):
        r = c.get(kind)
        key = (f"eval.s43f_gold_accept_frac.{slice_key}" if kind == "gold"
               else f"eval.s43f_corrupt_accepted.{slice_key}")
        target, tol = ((gmin, ">=") if kind == "gold" else (cmax, "<="))
        if not r:
            ok_all = False
            rows.append(_row(key, None, target, tol,
                             f"[m] MISSING: no {kind} control under controls/{slice_key}/ ({kind}/ "
                             f"draws + {kind}.verdicts.jsonl). A slice without its controls is "
                             "UNREAD, never a silent pass.", False))
            continue
        problems, n, detail = _control_problems(r, kind, pop_sha)
        cv = r.get("view_id")
        if cv and dv_view and str(cv) == str(dv_view):
            problems.append(f"recorded on view {str(cv)[:12]}, the DV arms' view: A6's controls never "
                            f"stand in for the text arms (R11; A6's are controls/{slice_key}/dv_{kind}/)")
        elif cv and view and str(cv) != str(view):
            problems.append(f"recorded on view {str(cv)[:12]}, not the text arms' view {str(view)[:12]} "
                            "(R11: a control is its view's)")
        if kind == "gold":
            v = None if n == 0 else round(int(r["accepted"]) / n, 6)
            ok = not problems and v is not None and v >= gmin
            src = (f"[m] the positive control on slice {slice_key!r}: each target's gold proof, "
                   f"decoded as a draw is and verified the same way; {detail}.")
        else:
            v = int(r.get("accepted", 0))
            ok = not problems and v <= cmax
            src = (f"[m] the negative control on slice {slice_key!r}: near misses of each gold "
                   f"(a gold pointer moved to another slot), none of which may verify; {detail}.")
        if problems:
            src += " REFUSED: " + "; ".join(problems) + "."
        ok_all = ok_all and ok
        rows.append(_row(key, v, target, tol, src, ok))
    return rows, ok_all


# ══ R11 (#33): the TREE view's own gold control ══════════════════════════════════════════════════
#: The stanza key naming the arms read through the tree view (the draft: `tree_arms = ["a4"]`).
TREE_ARMS_KEY = "tree_arms"
#: The only source that is the control: the sidecar path renders a gold tree exactly as a model's
#: tree is rendered (`tree_gold_control.py`'s docstring); `raw` tests tree_print + verify alone.
TREE_CONTROL_SOURCE = "sidecar"
#: `control.json`'s `kind` (`tree_gold_control.py`): the gold control, or the `--corrupt K` one.
#: A gold control written before the field existed carries none, and is read as gold.
TREE_GOLD_KIND, TREE_CORRUPT_KIND = "gold", "corrupt"


def tree_arm_labels(jobs: Sequence[Job], gate: Mapping[str, Any]) -> list[str]:
    """The arms of `gate["arms"]` that are read through the TREE view: those the stanza declares in
    `tree_arms`, and — so a tree arm cannot escape its control by not being declared — every arm
    whose job (headline or ablated) was drawn by a `TreeSampler`. A declared tree arm that is not
    one of the stanza's arms is a stanza error. Call after `label_jobs`."""
    arms = [str(a) for a in gate["arms"]]
    declared = [str(a) for a in (gate.get(TREE_ARMS_KEY) or ())]
    bad = [a for a in declared if a not in arms]
    if bad:
        raise ScoreError(f"{TREE_ARMS_KEY} {bad} are not among the stanza's arms {arms}")
    seen = {j.label.split("+", 1)[0] for j in jobs
            if ((j.manifest or {}).get("sampler") or {}).get("class") == TREE_SAMPLER}
    return sorted((set(declared) | seen) & set(arms))


def tree_control_rows(tc: Mapping[str, Any] | None, slice_key: str, names: Sequence[str],
                      pop: Mapping[str, Any], gate: Mapping[str, Any],
                      tree_arms: Sequence[str]) -> tuple[list[dict[str, Any]], bool]:
    """R11: the tree view's gold positive control on ONE slice, as a row
    `eval.s43f_tree_gold_accept_frac.<slice>` (accepted / n_targets of the control.json
    `tools/measure/tree_gold_control.py` writes), bound `gold_accept_frac_min`. Returns
    `(rows, valid)`; `valid` False leaves every tree arm UNREAD on the slice (the caller's
    `arm_unread`), never the text arms. REFUSED — a validity failure, never a pass — when the
    control is:
      * absent, or the stanza pre-registers no `gold_accept_frac_min` to read it against;
      * of another slice (`population_key`), or of another view than the population fixture's
        (`view_id`), or of another population (`names_sha256` vs the slice's sha) — each compared
        when both sides record it, and the row SAYS which could not be compared;
      * verified under another accept rule than the stanza's `verify_citations` (S50 #20: its
        `citations` field, absent on a control written before the check);
      * not the sidecar path (`source`), or a `--limit` sample, or short of the population
        (`n_targets` != the slice's targets);
      * a `kind = "corrupt"` control (`--corrupt K`) where the gold one belongs (a gold control
        written before `kind` existed carries none and is read as gold);
      * one whose own print-failure refusal fired (`refuse_tree_comparisons`: more than 1% of gold
        trees could not be printed, which refuses every tree-path comparison, workload §4);
      * below the bar.
    """
    key = f"eval.s43f_tree_gold_accept_frac.{slice_key}"
    gmin = gate.get("gold_accept_frac_min")
    arms_s = ", ".join(tree_arms)
    if gmin is None:
        return [_row(key, None, None, ">=",
                     f"[m] REFUSED: tree arm(s) {arms_s} under a stanza that pre-registers no "
                     "`gold_accept_frac_min`: R11's tree control has no bar to be read against, so "
                     "the tree arm(s) are UNREAD.", False)], False
    gmin = float(gmin)
    if not tc:
        return [_row(key, None, gmin, ">=",
                     f"[m] MISSING: no tree gold control for slice {slice_key!r} "
                     f"(controls/{slice_key}/tree_gold/control.json, or --tree-gold-control; "
                     f"written by tools/measure/tree_gold_control.py --source sidecar "
                     f"--population-key {slice_key}). R11: tree arm(s) {arms_s} are UNREAD on this "
                     "slice; the text view's controls never stand in.", False)], False
    problems = _tree_control_head(tc, slice_key, names)
    if str(tc.get("kind") or TREE_GOLD_KIND) != TREE_GOLD_KIND:
        problems.append(f"a {tc.get('kind')!r} control, not the gold one (controls/{slice_key}/tree_gold/)")
    if tc.get("refuse_tree_comparisons"):
        problems.append(f"its print-failure refusal fired (tree_print_failed_rate "
                        f"{tc.get('tree_print_failed_rate')} > 0.01)")
    more, unchecked = _tree_control_identity(tc, pop, gate)
    problems += more
    n = int(tc.get("n_targets") or 0)
    cv = tc.get("view_id")
    acc = int(tc.get("accepted") or 0)
    v = None if n == 0 else round(acc / n, 6)
    ok = not problems and v is not None and v >= gmin
    src = (f"[m] R11, the TREE view's positive control on slice {slice_key!r}: {acc} of {n} gold "
           f"trees accepted through render -> tree_print -> kernel-mode verify (source "
           f"{tc.get('source')!r}, {tc.get('tree_print_failed', 0)} print failures, "
           f"{tc.get('no_gold_tree', 0)} without a gold tree, view {str(cv)[:12]}; {tc.get('path')}). "
           f"Gates tree arm(s) {arms_s} only.")
    if unchecked:
        src += (" Population identity checked by population_key and n_targets only; NOT checked: "
                + "; ".join(unchecked) + ".")
    if problems:
        src += " REFUSED: " + "; ".join(problems) + "."
    if not ok:
        src += f" Tree arm(s) {arms_s} are UNREAD on this slice."
    return [_row(key, v, gmin, ">=", src, ok)], ok


def _tree_control_head(tc: Mapping[str, Any], slice_key: str, names: Sequence[str]) -> list[str]:
    """The slice, the source, a `--limit` sample and the target count: what makes a tree control
    THIS slice's control at all (gold and corrupt alike)."""
    problems: list[str] = []
    if str(tc.get("population_key")) != slice_key:
        problems.append(f"control of slice {tc.get('population_key')!r}, not {slice_key!r}")
    if str(tc.get("source")) != TREE_CONTROL_SOURCE:
        problems.append(f"source {tc.get('source')!r}, not {TREE_CONTROL_SOURCE!r} (the renderer is "
                        "part of the path being controlled)")
    if tc.get("limit"):
        problems.append(f"a --limit {tc.get('limit')} sample, not the slice's control")
    n = int(tc.get("n_targets") or 0)
    if n == 0:
        problems.append("zero targets")
    elif names and n != len(names):
        problems.append(f"{n} targets, not the slice's {len(names)}")
    return problems


def _tree_control_identity(tc: Mapping[str, Any], pop: Mapping[str, Any],
                           gate: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """`(problems, unchecked)`: the population's identity — compared where both sides record it, and
    SAID where one cannot be — and the accept rule the control was verified under."""
    problems: list[str] = []
    unchecked: list[str] = []
    pv, cv = pop.get("view_id"), tc.get("view_id")
    if pv and cv:
        if str(pv) != str(cv):
            problems.append(f"view {str(cv)[:12]}, not the population's {str(pv)[:12]}")
    else:
        unchecked.append("view_id (" + ("the control records none" if not cv else
                                         "the population fixture entry records none") + ")")
    ps, cs = pop.get("sha"), tc.get("names_sha256")
    if ps and cs:
        if str(ps) != str(cs):
            problems.append(f"population names_sha256 {str(cs)[:12]}, not the slice's {str(ps)[:12]}")
    else:
        unchecked.append("names_sha256 (" + ("the control records none — written before "
                                              "tree_gold_control.py recorded it" if not cs else
                                              "the scorer has no population sha") + ")")
    # S50 #20: under a stanza that pre-registers the citation check, the tree control must have run
    # under it too (its verdicts carry the gold trees' BASE); a control without the field predates it
    want_rule = gate.get(ACCEPT_RULE_KEY)
    if want_rule is not None and str(tc.get("citations")) != str(want_rule):
        problems.append(f"verified under citations={tc.get('citations')!r}, not the stanza's "
                        f"{ACCEPT_RULE_KEY} = {want_rule!r} (re-run tree_gold_control.py --source sidecar, "
                        "whose default runs the citation check)")
    return problems, unchecked


def tree_corrupt_rows(tc: Mapping[str, Any] | None, slice_key: str, names: Sequence[str],
                      pop: Mapping[str, Any], gate: Mapping[str, Any],
                      tree_arms: Sequence[str]) -> tuple[list[dict[str, Any]], bool]:
    """R11, the other half (WP-P3): the TREE view's negative control on ONE slice, as a row
    `eval.s43f_tree_corrupt_accepted.<slice>` — near misses of each gold tree (a pointer leaf moved to
    another slot, `tools/measure/tree_gold_control.py --corrupt K`) accepted, bound
    `corrupt_accepted_max` (0). Returns `(rows, valid)`; `valid` False leaves every tree arm UNREAD
    on the slice, never the text arms. REFUSED — a validity failure, never a pass — when the control
    is absent or the stanza pre-registers no `corrupt_accepted_max`; is not `kind = "corrupt"`; is
    of another slice, source, view, population or accept rule, or a `--limit` sample, or short of
    the population (as the gold control, `tree_control_rows`); scored no near miss at all; or left a
    near miss UNANSWERED for any reason but a print failure (a render error, an unverified or too-heavy
    verdict): `accepted <= 0` is evidence only over near misses the pipeline judged (WP-M X3-g01's rule
    for the flat control). A near miss that FAILED TO PRINT counts as not accepted, as a print failure on
    an arm's own draw counts as a failure, and its count is stated (the maintainer's ruling of
    2026-11-05, (A): A4's mathlib control left 12 of 3,552 unprinted and 0 of 3,540 accepted)."""
    key = f"eval.s43f_tree_corrupt_accepted.{slice_key}"
    cmax = gate.get("corrupt_accepted_max")
    arms_s = ", ".join(tree_arms)
    if cmax is None:
        return [_row(key, None, None, "<=",
                     f"[m] REFUSED: tree arm(s) {arms_s} under a stanza that pre-registers no "
                     "`corrupt_accepted_max`: R11's tree corrupt control has no bound to be read against, "
                     "so the tree arm(s) are UNREAD.", False)], False
    cmax = int(cmax)
    if not tc:
        return [_row(key, None, cmax, "<=",
                     f"[m] MISSING: no tree corrupt control for slice {slice_key!r} "
                     f"(controls/{slice_key}/tree_corrupt/control.json, or --tree-corrupt-control; "
                     f"written by tools/measure/tree_gold_control.py --source sidecar --corrupt K "
                     f"--population-key {slice_key}). R11: tree arm(s) {arms_s} are UNREAD on this "
                     "slice; the text view's controls never stand in.", False)], False
    problems = _tree_control_head(tc, slice_key, names)
    if str(tc.get("kind")) != TREE_CORRUPT_KIND:
        problems.append(f"a {tc.get('kind') or 'gold'!r} control, not the corrupt one (--corrupt K)")
    nm = int(tc.get("n_near_misses") or 0)
    if nm == 0:
        problems.append("zero scored near misses (every target excluded: nothing to move)")
    una = int(tc.get("unanswered") or 0)
    # THE MAINTAINER'S RULING OF 2026-11-05 ((A), via the orchestrator; the draft header's note (20)): a
    # near miss that FAILED TO PRINT counts as NOT ACCEPTED — exactly as a print failure on any arm's own
    # draw counts as a failure — and is reported here, not refused. X3-g01's strict refusal (B11, approved
    # 2026-10-23) stays for what it was written against, the VACUOUS pass: a near miss that never reached
    # Lean for any other reason (a render error, an unverified or too-heavy verdict) refuses the row.
    printed_fail = int(tc.get("tree_print_failed") or 0)
    if printed_fail > una:
        problems.append(f"{printed_fail} print failures against {una} unanswered near misses: the control's "
                        "counts are inconsistent")
    elif una - printed_fail:
        problems.append(f"{una - printed_fail} near misses never reached a verdict for a reason other than a "
                        "print failure (render errors, unverified): every scored near miss must be judged")
    more, unchecked = _tree_control_identity(tc, pop, gate)
    problems += more
    acc = int(tc.get("accepted") or 0)
    ok = not problems and acc <= cmax
    src = (f"[m] R11, the TREE view's negative control on slice {slice_key!r}: {acc} of {nm} near misses "
           f"accepted ({tc.get('corrupt_k')} per target, a gold pointer leaf moved to another slot; "
           f"{tc.get('n_excluded_no_pointer', 0)} targets excluded, no pointer to move; {una} unanswered, of "
           f"which {printed_fail} failed to print and count as not accepted (the maintainer, 2026-11-05); "
           f"view {str(tc.get('view_id'))[:12]}; {tc.get('path')}). Gates tree arm(s) {arms_s} only.")
    if unchecked:
        src += (" Population identity checked by population_key and n_targets only; NOT checked: "
                + "; ".join(unchecked) + ".")
    if problems:
        src += " REFUSED: " + "; ".join(problems) + "."
    if not ok:
        src += f" Tree arm(s) {arms_s} are UNREAD on this slice."
    return [_row(key, acc, cmax, "<=", src, ok)], ok


# ══ R11 for A6 (WP-P6): the DV view's own gold and corrupt controls, inside the main campaign ════════
#: The stanza key naming the arms read through A6's view (the draft: `dv_arms = ["a6"]`; it also holds
#: them to the DvSampler pins, `SAMPLER_CLASS_ARMS`).
DV_ARMS_KEY = "dv_arms"
DV_SAMPLER = "DvSampler"
#: `controls/<slice>/<prefix><kind>/`: where A6's controls live beside the text view's
#: (`v5e_cli.load_controls(prefix=)`), written by `v5e-draw --sampler dv --gold` / `--gold-corrupt K`
#: on A6's config. The text view's are `controls/<slice>/{gold,corrupt}/`, the tree view's
#: `controls/<slice>/tree_{gold,corrupt}/`.
DV_CONTROL_PREFIX = "dv_"


def dv_arm_labels(jobs: Sequence[Job], gate: Mapping[str, Any]) -> list[str]:
    """The arms of `gate["arms"]` read through A6's (DV) view: those the stanza declares in `dv_arms`,
    and — so a DV arm cannot escape its controls by not being declared — every arm whose job (headline
    or ablated) was drawn by a `DvSampler`. A declared DV arm that is not one of the stanza's arms is
    a stanza error. `tree_arm_labels`' rule; call after `label_jobs`."""
    arms = [str(a) for a in gate["arms"]]
    declared = [str(a) for a in (gate.get(DV_ARMS_KEY) or ())]
    bad = [a for a in declared if a not in arms]
    if bad:
        raise ScoreError(f"{DV_ARMS_KEY} {bad} are not among the stanza's arms {arms}")
    seen = {j.label.split("+", 1)[0] for j in jobs
            if ((j.manifest or {}).get("sampler") or {}).get("class") == DV_SAMPLER}
    return sorted((set(declared) | seen) & set(arms))


def views_of(jobs: Sequence[Job], labels: Sequence[str], *, inside: bool = True) -> list[str]:
    """The `view_id`s the jobs of `labels` (or, `inside=False`, of every OTHER label) recorded."""
    want = set(labels)
    return sorted({str(j.manifest["view_id"]) for j in jobs
                   if ((j.label.split("+", 1)[0] in want) is inside) and (j.manifest or {}).get("view_id")})


def dv_control_rows(controls: Mapping[str, Any] | None, slice_key: str, pop_sha: str,
                    gate: Mapping[str, Any], dv_arms: Sequence[str],
                    dv_views: Sequence[str]) -> tuple[list[dict[str, Any]], dict[str, bool]]:
    """R11 for A6 (WP-P6): A6's view's gold (positive) and corrupt (negative) controls on ONE slice,
    as `eval.s43f_dv_gold_accept_frac.<slice>` (>= `gold_accept_frac_min`) and
    `eval.s43f_dv_corrupt_accepted.<slice>` (<= `corrupt_accepted_max`). `controls` is
    `v5e_cli.load_controls(campaign, slice, prefix=DV_CONTROL_PREFIX)`: `controls/<slice>/dv_gold/` and
    `dv_corrupt/` (the `v5e-draw --gold` / `--gold-corrupt K` jobs on A6's config, which decode A6's
    gold through `decode2.decode_proof_dv` exactly as an A6 draw is decoded) and their verdicts.
    Returns `(rows, {kind: valid})`; a kind not valid leaves every DV arm UNREAD on the slice (the
    caller's `arm_unread`), never the text or tree arms. REFUSED — a validity failure, never a pass —
    when the control is absent or the stanza pre-registers no bound for it; was drawn over another
    population; records no view, or another view than the DV arms' jobs (`dv_views`: exactly one, or
    the arms' own view cannot be named) — the text view's controls never stand in; is the other kind
    (a corrupt control in the gold place, or the gold in the corrupt); scored nothing; or — the
    corrupt one — left a near miss undecoded or unanswered (WP-M X3-g01); or is below its bar."""
    rows: list[dict[str, Any]] = []
    ok_by: dict[str, bool] = {}
    c = controls or {}
    arms_s = ", ".join(dv_arms)
    view_problem = (None if len(dv_views) == 1 else
                    "the DV arms' jobs record no view_id, so no control can be matched to their view"
                    if not dv_views else
                    f"the DV arms' jobs record {len(dv_views)} views {[v[:12] for v in dv_views]}: one "
                    "control set cannot be theirs")
    for kind in ("gold", "corrupt"):
        gold = kind == "gold"
        key = (f"eval.s43f_dv_gold_accept_frac.{slice_key}" if gold
               else f"eval.s43f_dv_corrupt_accepted.{slice_key}")
        bkey = "gold_accept_frac_min" if gold else "corrupt_accepted_max"
        tol = ">=" if gold else "<="
        d = f"controls/{slice_key}/{DV_CONTROL_PREFIX}{kind}/"
        if gate.get(bkey) is None:
            ok_by[kind] = False
            rows.append(_row(key, None, None, tol,
                             f"[m] REFUSED: DV arm(s) {arms_s} under a stanza that pre-registers no "
                             f"`{bkey}`: R11's A6 {kind} control has no bound to be read against, so the "
                             "DV arm(s) are UNREAD.", False))
            continue
        bound = float(gate[bkey]) if gold else int(gate[bkey])
        r = c.get(kind)
        if not r:
            ok_by[kind] = False
            flag = "--gold" if gold else "--gold-corrupt K"
            rows.append(_row(key, None, bound, tol,
                             f"[m] MISSING: no A6 {kind} control for slice {slice_key!r} ({d} draws + "
                             f"{DV_CONTROL_PREFIX}{kind}.verdicts.jsonl; written by v5e-draw --sampler dv "
                             f"{flag} on A6's config --population-key {slice_key}). R11: DV arm(s) "
                             f"{arms_s} are UNREAD on this slice; the text view's controls never stand in.",
                             False))
            continue
        problems, n, detail = _control_problems(r, kind, pop_sha)
        cv = r.get("view_id")
        if view_problem:
            problems.append(view_problem)
        elif not cv:
            problems.append("the control records no view_id: it cannot be matched to the DV arms' view")
        elif str(cv) != dv_views[0]:
            problems.append(f"view {str(cv)[:12]}, not the DV arms' view {dv_views[0][:12]} (R11: a "
                            "control is its view's; the text view's never stand in for A6)")
        gk = str(r.get("gold") or "")
        if gold and gk != "gold":
            problems.append(f"a {gk!r} control, not the gold one ({d})")
        if not gold and not gk.startswith("corrupted_gold"):
            problems.append(f"a {gk!r} control, not the corrupt one (--gold-corrupt K, {d})")
        if gold:
            v = None if n == 0 else round(int(r.get("accepted", 0)) / n, 6)
            ok = not problems and v is not None and v >= bound
            what = "positive control: each target's gold proof, decoded as an A6 draw is"
        else:
            v = int(r.get("accepted", 0))
            ok = not problems and v <= bound
            what = ("negative control: near misses of each gold (an entry pointer moved to another "
                    "shown entry), none of which may verify")
        src = (f"[m] R11, A6's VIEW's {what}, on slice {slice_key!r}: {detail}; view {str(cv)[:12]}. "
               f"Gates DV arm(s) {arms_s} only.")
        if problems:
            src += " REFUSED: " + "; ".join(problems) + "."
        if not ok:
            src += f" DV arm(s) {arms_s} are UNREAD on this slice."
        ok_by[kind] = ok
        rows.append(_row(key, v, bound, tol, src, ok))
    return rows, ok_by


# ══ S50 #20: the accept rule the evidence was produced under ════════════════════════════════════
#: The stanza key that pre-registers the verifier's accept rule (the draft: `verify_citations = "on"`).
#: Absent (every pre-S50 stanza): no row, nothing refused.
ACCEPT_RULE_KEY = "verify_citations"
CITATIONS_ON = "on"


def accept_rule_row(files: Sequence[Mapping[str, Any]] | None, want: str) -> tuple[dict[str, Any], bool]:
    """`eval.s43f_accept_rule`: which accept rule every verdict file the scorer read was written
    under. `files` are `{"path", "role", "citations", "unbased"}` records (`v5e_cli.verdict_rule`):
    `citations` the meta's `citations` field (None: no meta, or a meta written before S50 #20 — the
    old rule), `unbased` the count of verdict lines without a BASE digest. Under `want == "on"` the
    row FAILS — validity, every arm UNREAD, and `v5e-score` refuses the campaign (exit 1) — when
    any file's meta is absent or says anything but `on`, or any line of it carries no BASE: such a
    file was not produced under the citation check and is not this stanza's evidence. No file read
    at all fails too (nothing shows the rule ran)."""
    key = "eval.s43f_accept_rule"
    files = list(files or ())
    bad = []
    for f in files:
        rule = f.get("citations")
        if want == CITATIONS_ON and (rule != CITATIONS_ON or int(f.get("unbased") or 0) > 0):
            bad.append(f"{f['path']} ({f.get('role')}): citations={rule!r}, "
                       f"{int(f.get('unbased') or 0)} line(s) without a BASE")
    if want != CITATIONS_ON:
        bad = [f"the stanza pre-registers {ACCEPT_RULE_KEY} = {want!r}; the scorer knows only "
               f"{CITATIONS_ON!r}"]
    if not files:
        bad.append("no verdict file was read")
    ok = not bad
    cnt = Counter(str(f.get("citations")) for f in files)
    measured = {"n_files": len(files), "by_rule": dict(sorted(cnt.items())),
                "files": {str(f["path"]): {"role": f.get("role"), "citations": f.get("citations"),
                                           "unbased": f.get("unbased")} for f in files}}
    src = (f"[m] the accept rule each of the {len(files)} verdict file(s) read was written under "
           f"(its meta's `citations`, and its lines' BASE digests): the stanza pre-registers "
           f"{ACCEPT_RULE_KEY} = {want!r}, the S50 #20 citation check.")
    if bad:
        src += (f" REFUSED: {len(bad)} file(s) not produced under it ({bad[:5]}): every arm is "
                "UNREAD, and v5e-score refuses the campaign. Re-verify with `v5e-verify --citations on` "
                "(`--reassemble-base` for draws written before S50).")
    return _row(key, measured, want, "== (accept rule)", src, ok), ok


# ══ I/O helpers: the tree control doc and the write-time sha256 sidecars (#23) ═══════════════════
#: A write-time hash beside a file: `<file>.sha256`. The contract and its ONE reader are
#: `scmd.common.sidecar`'s (bare hex, `sha256sum` output, or a JSON object with a `sha256` field) —
#: the verifier's `check_sha256_sidecar` reads through the same function.


def provenance_of(paths: Sequence[str | Path], *, root: str | Path | None = None) -> list[dict[str, Any]]:
    """One record per existing input file, in path order: its sha256 now, and what its write-time
    sidecar says — `verified` (equal), `mismatch` (the file changed after it was written),
    `malformed`, or `absent` (no sidecar: recorded, not a failure — sidecars postdate most files).
    Paths are shown relative to `root` when under it."""
    out: list[dict[str, Any]] = []
    for p in sorted({str(Path(x)) for x in paths}):
        fp = Path(p)
        if not fp.is_file():
            continue
        actual, status, rec = sidecar_status(fp)
        shown = p
        if root is not None:
            try:
                shown = str(fp.resolve().relative_to(Path(root).resolve()))
            except ValueError:
                shown = p
        out.append({"path": shown, "sha256": actual, "sidecar": status, "recorded": rec})
    return out


def provenance_row(prov: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], bool]:
    """`eval.s43f_input_sha256`: every input file's sha256 and its sidecar status. FAILS (validity:
    every arm UNREAD) iff a sidecar disagrees with its file or is malformed — a file rewritten after
    its writer hashed it is not the file that was measured. An absent sidecar is reported, not
    failed."""
    cnt = Counter(str(r["sidecar"]) for r in prov)
    bad = [r["path"] for r in prov if r["sidecar"] in (SIDECAR_MISMATCH, SIDECAR_MALFORMED)]
    ok = not bad
    measured = {"n_files": len(prov), **{k: int(cnt[k]) for k in (SIDECAR_VERIFIED, SIDECAR_ABSENT,
                                                                   SIDECAR_MISMATCH, SIDECAR_MALFORMED)},
                "files": {str(r["path"]): {"sha256": r["sha256"], "sidecar": r["sidecar"]} for r in prov}}
    src = (f"[m] sha256 of every input the scorer read ({len(prov)} files: draws, manifests, verdicts, "
           f"controls, floor, tree control, pointer-emission records, bridge reference); each checked against its write-time "
           f"`<file>{SHA256_SIDECAR_SUFFIX}` sidecar when one exists — {cnt[SIDECAR_VERIFIED]} verified, "
           f"{cnt[SIDECAR_ABSENT]} without a sidecar (recorded, not failed).")
    if bad:
        src += (f" FAILED: {len(bad)} file(s) disagree with their sidecar or carry a malformed one "
                f"({bad[:5]}): every arm is UNREAD.")
    return _row("eval.s43f_input_sha256", measured, f"0 {SIDECAR_MISMATCH}", "== (provenance)", src, ok), ok


def load_tree_control(path: str | Path) -> dict[str, Any] | None:
    """`control.json` of `tools/measure/tree_gold_control.py`, reduced to what `tree_control_rows`
    reads, plus its `path`. None when the file is absent."""
    p = Path(path)
    if not p.is_file():
        return None
    g = json.loads(p.read_text("utf-8"))
    keep = ("n_targets", "accepted", "accepted_rate", "pass", "tree_print_failed",
            "tree_print_failed_rate", "refuse_tree_comparisons", "no_gold_tree", "render_error",
            "printed", "source", "population_key", "population", "view_id", "limit", "host",
            "names_sha256", "citations",
            # WP-P3: the corrupt control's fields (absent on a gold control: None)
            "kind", "corrupt_k", "n_near_misses", "n_excluded_no_pointer", "unanswered", "unverified")
    return {**{k: g.get(k) for k in keep}, "path": str(p)}


#: `draw_card_unit`, the stanza key naming what must be ONE card's. "group" (absent = every stanza
#: before 2026-10-31, [S43f]/[S43h] byte for byte): a (checkpoint, seed) across every arm. "arm" (the
#: maintainer, 2026-10-31, under the 2026-09-23 ruling, doc/fleet.md): an (arm, checkpoint, seed) —
#: GAP-M7-008's measured unit, one model at one seed — and two arms on two cards are compared with
#: their host term stated (`host_term_row`). "job" (the maintainer, 2026-11-01, rented RTX 4090s): ONE
#: draw job is one card's — A0's headline and its deps_removed control may sit on two cards — and every
#: cross-card pair, an ablation against its own arm included, carries its stated host term.
CARD_UNITS = frozenset({"group", "arm", "job"})
#: A card name -> the fleet's `perf_class` (config/fleet.toml). The scorer stays pure (no fleet read):
#: the identity a draw records ends in the card's own name (`v5e_draw.device_identity`).
CARD_CLASSES = (("Laptop", "ada-laptop-16g"), ("RTX 4090", "ada-24g"), ("RTX 5080", "blackwell-16g"))


def card_class(identity: str) -> str:
    """`host|device|card` -> the card's perf class, or `unclassified (<card>)` — never a guess."""
    card = identity.split("|")[-1]
    for needle, cls in CARD_CLASSES:
        if needle in card:
            return cls
    return f"unclassified ({card})"


def draw_admitted(j: Job, hosts: Sequence[str], gate: Mapping[str, Any]) -> bool:
    """Was job `j` drawn on a host `draw_hosts` admits: listed by hostname, or (the maintainer,
    2026-11-01) a `role:<role>` entry matching the role its manifest recorded, with that manifest's
    admission record passing the stanza's `draw_admission_tflops_min` for the card and container it
    names. A draw written before roles were recorded has no role and is judged by hostname alone."""
    if j.identity.split("|")[0] in hosts:
        return True
    ident = (j.manifest or {}).get("identity") or {}
    role = ident.get("host_role")
    if not role or f"role:{role}" not in hosts or gate.get("draw_admission_tflops_min") is None:
        return False
    from scmd.eval import admission

    return not admission.check(ident.get("admission"), min_tflops=float(gate["draw_admission_tflops_min"]),
                               card=ident.get("card"), host=ident.get("host"))


def host_term_row(jobs: Sequence[Job], control: str, gate: Mapping[str, Any]) -> dict[str, Any]:
    """REPORT-ONLY: for each arm read against the control at one (checkpoint, seed), the card relation
    of the pair and the host term its delta carries. Same card: none. Two cards of one class: the
    stanza's measured term for that class (`host_terms`, from doc/xhost-control.md), else UNMEASURED.
    Two classes: UNMEASURED — nothing in this project has measured a 4090 against a 5080 on a draw.
    The row decides nothing; a reader of a cross-card delta reads it with this row."""
    terms = {str(k): str(v) for k, v in (gate.get("host_terms") or {}).items()}
    per_job = str(gate.get("draw_card_unit") or "group") == "job"
    # under "job" an ablation (`a0+deps_removed`) is its own side, read against its arm; otherwise it
    # is its arm's card by construction and only arm-vs-control pairs exist
    cards: dict[tuple[str, int], dict[str, set[tuple[str, str]]]] = {}
    for j in jobs:
        side = j.label if per_job else j.label.split("+", 1)[0]
        torch_v = str(((j.manifest or {}).get("identity") or {}).get("torch") or "?")
        cards.setdefault((j.checkpoint_key, j.seed), {}).setdefault(side, set()).add((j.identity, torch_v))
    pairs: dict[str, str] = {}
    n_cross = 0
    for (c, s), by in sorted(cards.items(), key=str):
        at = f"{'step' if c.startswith('s') else 'epoch'}{c[1:]}.seed{s}"
        want = [(arm, control) for arm in sorted(by) if "+" not in arm and arm != control]
        want += [(side, side.split("+", 1)[0]) for side in sorted(by) if "+" in side]
        for side, ref in want:
            key = f"{side} vs {ref} @ {at}"
            mine, theirs = sorted(by.get(side) or ()), sorted(by.get(ref) or ())
            if len(theirs) != 1 or len(mine) != 1:
                pairs[key] = f"not one card per side ({mine} / {theirs}): see eval.s43f_draw_host"
                continue
            (a, ta), (b, tb) = mine[0], theirs[0]
            if a == b:
                pairs[key] = "same card" + ("" if ta == tb else f", torch {ta} / {tb}")
                continue
            n_cross += 1
            ca, cb = card_class(a), card_class(b)
            tv = "" if ta == tb else f", torch {ta} / {tb}"
            if ca == cb:
                # a term measured for this class AT this torch build (`host_terms["<class>|<torch>"]`)
                # wins when both sides share the build: the 2026-11-01 cross-host check found two 4090s
                # at one build drawing identically, so the build, not the card, carries the term
                term = terms.get(f"{ca}|{ta}") if ta == tb else None
                pairs[key] = (f"two cards, one class {ca} ({a} / {b}{tv}): host term "
                              f"{term or terms.get(ca, 'UNMEASURED')}")
            else:
                pairs[key] = f"two classes {ca} / {cb} ({a} / {b}{tv}): host term UNMEASURED"
    return _row("eval.s43f_host_term", {"cross_card_pairs": n_cross, "pairs": pairs}, None, "report-only",
                "[m] the card of each arm and of the control it is read against, per (checkpoint, seed). "
                "A cross-card delta carries the host term named here (doc/xhost-control.md; doc/fleet.md, "
                "the 2026-09-23 ruling); a same-card pair carries none.")


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    from scmd.report.s16 import _row as row
    return row(key, measured, target, tol, source, ok)


def ptr16_rows(ptr: Mapping[Any, Mapping[str, Any]], pmin: float) -> list[dict[str, Any]]:
    """The epoch-16 stop clause's rows, one per `(arm label, seed)` record of `v5e-ptr` — factored
    out (2026-11-03) so the tree/flat-path refusal is tested on the shipped path."""
    rows: list[dict[str, Any]] = []
    for (a, s), p in sorted(ptr.items()):
        r = p.get("ratio")
        path = str(p.get("arm_path") or "mdlm_corruption")
        # A code-tree checkpoint read through the FLAT path (every record before 2026-11-03: `v5e-ptr`
        # had no tree path) scored the tree model on text positions at the flat V_out — not its output
        # space. Such a record is INVALID, never a reading: the row names it and fails, so the stop
        # clause neither fires nor passes on it. Re-measure with the tree path.
        tier = str((p.get("checkpoint") or {}).get("model_tier") or "")
        tree_model = bool(p["model_tree"]) if "model_tree" in p else "tree" in tier
        if tree_model and not path.startswith("tree_"):
            rows.append(_row(f"eval.s43f_pointer_emission_ratio_epoch16.{a}.seed{s}",
                             "invalid: tree checkpoint read through the flat path", pmin, ">=",
                             f"[m] the epoch-16 record for {a} seed {s} scored a code-tree checkpoint "
                             f"(tier {tier}) under the FLAT corruption (arm_path {path}, ratio {r}) — "
                             f"not its output space. Re-measure with `v5e-ptr --tree-sidecar` on code "
                             f"with the tree path (2026-11-03).", False))
            continue
        where = ("scored tree holes (after the legality mask)" if path.startswith("tree_")
                 else "masked REAL proof positions")
        rows.append(_row(f"eval.s43f_pointer_emission_ratio_epoch16.{a}.seed{s}",
                         None if r is None else round(float(r), 6), pmin, ">=",
                         f"[m] epoch-16 EMA ({path}): predicted pointer share {p.get('pred_share')} "
                         f"over gold pointer share {p.get('gold_share')} on {p.get('n_real_masked')} "
                         f"{where} of {p.get('n_rows')} held-out rows. Below the bound the "
                         f"arms STOP and return to the maintainer (a review trigger).",
                         r is not None and float(r) >= pmin))
    return rows


# ══ WP-S1: the measurement contract's rows (scmd-science-audit-2026-10-24 §3.1) ═══════════════════
#: The stanza key that turns the contract on (its value names the contract's version, `"s1/1"`); absent
#: on every stanza before v6, which then emits none of these rows and reads no new input.
CONTRACT_KEY = "measurement_contract"
#: what a contract row reads when no job is a headline (its run short of the stanza's epochs): the
#: rows are about the headline read, so they are n/a — never an empty mapping that looks like a result
NO_HEADLINE = "n/a: no headline job (no run is complete at the stanza's epochs)"


def _pass_mean(job: Job, keys: Sequence[str], k: int = K_HEADLINE) -> float | str:
    if not keys:
        return "n/a: no targets"
    if any(len(job.per_target.get(t, [])) <= k for t in keys):
        return f"n/a: pass@{k} needs n > {k} on every target"
    return round(mean(list(pass_table(job, keys, k).values())), 6)


def contract_rows(detail: Mapping[str, Any], gate: Mapping[str, Any], *, headline: Mapping[tuple, Job],
                  comp: Sequence[str], names: Sequence[str], control: str, pop_key: str,
                  floor_hit: set, tables: Mapping[tuple, Mapping[str, float]], arms: Sequence[str],
                  seeds: Sequence[int]) -> list[dict[str, Any]]:
    """The contract's REPORT-ONLY rows for one population (WP-S1; `scmd.eval.contract` computes, this
    files them under the stage's keys): M1 (`m1_pass32`, `m1_nongold`, per slice; `m1_gain_8plus` per
    arm, the 8+ shadow primary with its Holm p), M2 (`m2_second_sampler`: the C1 companion,
    `aux/c1/`), M3 (`m3_distinct_init`; `m3_runlevel` per arm only with >= 2 seeds), M4 (`m4_diag`, per
    slice), M6 (`m6_floor_refreshed`, `m6_pass32_refreshed`, per slice) and the module-cluster
    bootstrap (`cluster_gain`, on the stanza's `cluster_slices`). A quantity the read cannot carry is a
    `"n/a: <why>"` value, never a missing row; a row whose INPUT is missing (no strata, no refreshed
    floor) fails, so the gap is visible. None of these rows decides; `decision_targets` is the contract's
    only seam into the decision (`s43f_measurements`)."""
    from scmd.eval import contract as K

    rows: list[dict[str, Any]] = []
    ver = str(gate[CONTRACT_KEY])
    rs = {"resamples": int(gate["decision_resamples"]), "seed": int(gate["decision_seed"]),
          "ci": float(gate["decision_ci"])}
    head = f"[m] measurement contract {ver} (WP-S1; scmd-science-audit-2026-10-24 §3.1), population {pop_key!r}"
    strata = detail.get("strata")
    no_strata = f"n/a: no strata ({detail.get('strata_error') or 'v5e-strata was not run for this slice'})"
    by_seed = {s: {a: j.contract for (a, s_), j in sorted(headline.items()) if s_ == s and j.contract is not None}
               for s in seeds}
    dv_len = detail.get("dv_strata_gold_len")
    # ── M1 and M4 ──────────────────────────────────────────────────────────────────────────────
    if strata is None:
        for key, what in ((f"eval.s43f_m1_pass32.{pop_key}", "M1 pass@32 by length x novelty"),
                          (f"eval.s43f_m1_nongold.{pop_key}", "M1 non-gold pass@32"),
                          (f"eval.s43f_m4_diag.{pop_key}", "M4 diagnostics")):
            rows.append(_row(key, no_strata, "per-target strata", "report-only",
                             f"{head}: {what} cannot be read without the slice's strata sidecar "
                             "(<campaign>/strata/<slice>.json, v5e-strata).", False))
    else:
        m1p: dict[str, Any] = {}
        m1n: dict[str, Any] = {}
        m4: dict[str, Any] = {}
        for s, st in by_seed.items():
            if not st:
                continue
            p, n = K.m1_rows(st, strata, comp, control=control, **rs)
            m1p[f"seed{s}"], m1n[f"seed{s}"] = p, n
            glen = ({a: dict(dv_len) for a, js in st.items() if js.kind == "dv"} if dv_len else None)
            m4[f"seed{s}"] = K.m4_rows(st, strata, comp, gold_len=glen)
        none_yet = NO_HEADLINE
        rows.append(_row(f"eval.s43f_m1_pass32.{pop_key}", m1p or none_yet, None, "report-only",
                         f"{head}: pass@32 over the {len(comp)} complement targets per gold-length bucket "
                         f"(1-7, 8-15, 16-23, >=24, 8+) x novelty (D0 / NEAR1 twin and non-twin against the "
                         f"{strata.get('n_train')} rows train-side in every split — an upper bound on an arm "
                         f"trained on a subset), every arm, with its paired gain over {control} "
                         f"({rs['resamples']} target resamples, seed {rs['seed']})."))
        rows.append(_row(f"eval.s43f_m1_nongold.{pop_key}", m1n or none_yet, None, "report-only",
                         f"{head}: NON-GOLD pass@32 — an accepted draw whose whitespace-stripped text equals "
                         f"the decoded gold (controls/{pop_key}/gold, dv_gold or tree_gold) counts as a "
                         "failure (VER-TWIN) — in the same cells."))
        rows.append(_row(f"eval.s43f_m4_diag.{pop_key}", m4 or none_yet, None, "report-only",
                         f"{head}: by gold-length bucket, every arm: canvas-fill and non-termination (exact "
                         "from --record-ids, or the labelled n_real >= 496 proxy), <eos> emission, the length "
                         "ratio to gold, pointer loops (period <= 4 with a pointer, >= 8 repeats), pointers "
                         "per draw and per non-terminating draw, and decoder-side pointer recall / precision "
                         "against the gold's citations. A tree arm has no canvas (n/a)."))
    # ── M1's 8+ shadow primary, per arm ──────────────────────────────────────────────────────────
    s0 = seeds[0]
    st0 = by_seed.get(s0) or {}
    g8 = (K.gain_8plus(st0, strata, comp, control=control, arms=arms, **rs)
          if strata is not None and control in st0 else {})
    for a in arms:
        if a == control:
            continue
        val = (no_strata if strata is None else g8.get(a) if a in g8 else NO_HEADLINE if not st0 else
               f"n/a: no headline job of {control if control not in st0 else a} carries contract statistics")
        rows.append(_row(f"eval.s43f_m1_gain_8plus.{a}", val, None, "report-only",
                         f"{head}: the SHADOW PRIMARY — arm {a}'s paired pass@32 gain over {control} on the "
                         f"complement's 8+-token targets, seed {s0}, its bootstrap p and the Holm adjustment "
                         "over the stanza's family. Reported, never decided: the decision reads the "
                         "stanza's decision_stratum."))
    # ── M2: the second sampler (C1) ──────────────────────────────────────────────────────────────
    comp_jobs = list(detail.get("companion_jobs") or [])
    if not comp_jobs:
        m2: Any = (f"n/a: no aux/c1 companion jobs over population {pop_key!r} (the C1 companion is drawn "
                   "on the primary slice)")
    else:
        m2 = {"sampler": sorted({sampler_signature(j.manifest.get("sampler")) for j in comp_jobs}),
              "by_arm": {}}
        cj = {(j.label, j.seed): j for j in comp_jobs if j.ablation is None}
        e8 = [] if strata is None else K.cells(strata, comp)["8+"]
        for (a, s), j in sorted(cj.items()):
            r: dict[str, Any] = {"pass32": _pass_mean(j, comp),
                                 "pass32_8plus": _pass_mean(j, e8) if strata is not None else no_strata}
            c = cj.get((control, s))
            if a != control and c is not None and isinstance(r["pass32"], float) and \
                    isinstance(_pass_mean(c, comp), float):
                ta, tc = pass_table(j, comp, K_HEADLINE), pass_table(c, comp, K_HEADLINE)
                r["gain_vs_" + control] = K.paired(ta, tc, comp, **rs)
                prim = tables.get((a, s)), tables.get((control, s))
                if all(x is not None for x in prim) and isinstance(r["gain_vs_" + control], dict):
                    pg = mean([prim[0][t] - prim[1][t] for t in comp])
                    cg = r["gain_vs_" + control]["mean"]
                    r["primary_gain"] = round(pg, 6)
                    r["sign_agrees_with_primary"] = bool((pg > 0) == (cg > 0) and pg != 0 and cg != 0)
            m2["by_arm"][f"{a}.seed{s}"] = r
    rows.append(_row("eval.s43f_m2_second_sampler", m2, None, "report-only",
                     f"{head}: M2's robustness check — every arm drawn by the SECOND sampler (C1: "
                     "ConfidenceSampler, schedule_domain eligible, 32 steps; aux/c1/) on this population: "
                     "pass@32 on the complement and on its 8+ targets, the paired gain over the control "
                     "under C1, and whether its sign agrees with the primary sampler's."))
    # ── M3: distinct initialisation, and the run-level rule ──────────────────────────────────────
    if not headline:
        # no headline job: nothing to compare (an empty set is not "distinct"), said so
        rows.append(_row("eval.s43f_m3_distinct_init", NO_HEADLINE, "distinct init_seed per seed",
                         "report-only", f"{head}: the init_seed each headline job records — {NO_HEADLINE}."))
    else:
        di = K.distinct_init_row([{"label": j.label, "seed": j.seed, "init_seed": j.init_seed}
                                  for j in headline.values()])
        rows.append(_row("eval.s43f_m3_distinct_init", di, "distinct init_seed per seed", "report-only",
                         f"{head}: the init_seed each headline job records, per arm and seed; "
                         + ("one seed per arm, so distinctness holds VACUOUSLY — the run-level rule needs a "
                            "second seed" if di["vacuous"] else "distinct across every arm's seeds: "
                            f"{di['distinct']}") + f"; init_seed == seed (init_seed_from_run): "
                         f"{di['init_seed_is_seed']}."))
    if len(seeds) >= 2:
        for a in arms:
            if a == control:
                continue
            g = {s: {t: tables[(a, s)][t] - tables[(control, s)][t] for t in comp}
                 for s in seeds if (a, s) in tables and (control, s) in tables}
            rows.append(_row(f"eval.s43f_m3_runlevel.{a}", K.decide_runlevel(g, comp, **rs), None,
                             "report-only", f"{head}: arm {a}'s paired pass@32 gain over {control} under a "
                             "SEED x TARGET bootstrap (training variance inside the interval)."))
    # ── the module-cluster bootstrap (module-held-out slices) ───────────────────────────────────
    if pop_key in [str(x) for x in (gate.get("cluster_slices") or K.CLUSTER_SLICES)]:
        if strata is None:
            cg: Any = no_strata
        else:
            mod = {t: strata["targets"][t]["module"] for t in comp if t in strata["targets"]}
            cg = {}
            for a in arms:
                if a == control:
                    continue
                if (a, s0) in tables and (control, s0) in tables:
                    gain = {t: tables[(a, s0)][t] - tables[(control, s0)][t] for t in comp}
                    cg[a] = K.cluster_gain(gain, mod, comp, **rs)
                else:
                    cg[a] = "n/a: no headline pass@32 table for the arm or the control"
        rows.append(_row(f"eval.s43f_cluster_gain.{pop_key}", cg, None, "report-only",
                         f"{head}: each arm's seed-{s0} paired pass@32 gain over {control} on this "
                         "module-held-out slice, its interval from a MODULE-CLUSTER bootstrap (modules "
                         "resampled, n_clusters reported), since targets of one module are not independent."))
    # ── M6: the refreshed floor, a second report-only complement ─────────────────────────────────
    fr = detail.get("floor_refresh")
    if fr is None:
        why = detail.get("floor_refresh_error") or f"no refreshed floor at floor/{pop_key}/refresh/floor.json"
        for key in (f"eval.s43f_m6_floor_refreshed.{pop_key}", f"eval.s43f_m6_pass32_refreshed.{pop_key}"):
            rows.append(_row(key, f"n/a: {why}", "v5e-floor --battery refresh", "report-only",
                             f"{head}: M6 needs the refreshed floor (grind, cat_disch, fun_prop, lia).", False))
    else:
        rhit = set(fr.get("reachable") or [])
        union = (floor_hit | rhit) & set(names)
        rows.append(_row(f"eval.s43f_m6_floor_refreshed.{pop_key}",
                         {"n_targets": len(names), "default": len(floor_hit & set(names)),
                          "refreshed": len(rhit & set(names)), "union": len(union),
                          "only_refreshed": len((rhit - floor_hit) & set(names)),
                          "union_frac": round(len(union) / len(names), 6) if names else None,
                          "per_tactic": fr.get("per_tactic"), "battery": fr.get("battery"),
                          "n_unverified": fr.get("n_unverified")}, None, "report-only",
                         f"{head}: the refreshed battery ({fr.get('battery')}) beside GAP-M7-007's; the "
                         "decision's complement is unchanged (the default floor's)."))
        comp2 = [t for t in names if t not in union]
        m6: dict[str, Any] = {"n_targets": len(comp2), "by_arm": {} if headline else NO_HEADLINE}
        for (a, s), j in sorted(headline.items()):
            r6: dict[str, Any] = {"pass32": _pass_mean(j, comp2)}
            c = headline.get((control, s))
            if a != control and c is not None and isinstance(r6["pass32"], float) and \
                    isinstance(_pass_mean(c, comp2), float):
                r6["gain_vs_" + control] = K.paired(pass_table(j, comp2, K_HEADLINE),
                                                    pass_table(c, comp2, K_HEADLINE), comp2, **rs)
            m6["by_arm"][f"{a}.seed{s}"] = r6
        rows.append(_row(f"eval.s43f_m6_pass32_refreshed.{pop_key}", m6, None, "report-only",
                         f"{head}: pass@32 over the REFRESHED complement — the {len(comp2)} targets neither "
                         "floor reaches — per arm, with the paired gain over the control. Report-only."))
    return rows


def s43f_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any], *,
                      stage: str = ROW_STAGE) -> list[dict[str, Any]]:
    """`(detail, [S43f.thresholds]) -> rows`. Pure (but for one NOT MEASURED line on stdout, which
    names the row by `stage`'s key; the rows themselves always carry [S43f]'s names and the caller
    renames them, `v5e_cli.stage_keys`). `detail` carries:
      · `population`  — `{"names": [...], "sha": str, "final": bool}`
      · `floor`       — `{"reachable": [...], "n_unverified": int, "battery": [...]}` or absent
      · `jobs`        — `[Job]`: every checkpoint's joined draws (headline and report-only epochs)
      · `conflicts`   — verdict conflicts over every verdict file read
      · `ptr16`       — `{(label, seed): pointer_emission(...)}` at the epoch-16 checkpoint,
                        keyed as the jobs are (`ptr16_by_label`)
      · `r9`          — `{arm: bool}` R9 at construction, when supplied (not this module's to measure)
      · `continuity`  — the fixture's `heldout600 ∩ test` block
      · `controls`    — the slice's text-view gold/corrupt controls (`v5e_cli.load_controls`)
      · `bridge`      — the A1 bridge's reference campaign (`v5e_cli.load_bridge_reference`)
      · `tree_control`— R11: the slice's TREE gold control (`load_tree_control`), read iff a tree
                        arm exists (`tree_arm_labels`)
      · `tree_corrupt`— R11: the slice's TREE corrupt control (`load_tree_control` of the
                        `--corrupt` control.json), read iff a tree arm exists (`tree_corrupt_rows`)
      · `dv_controls` — WP-P6: the slice's A6 gold/corrupt controls (`v5e_cli.load_controls(prefix=
                        "dv_")`), read iff a DV arm exists (`dv_arm_labels`, `dv_control_rows`)
      · `provenance`  — #23: `provenance_of(every input file)`; absent = no row
      · `accept_rule` — S50 #20: `[v5e_cli.verdict_rule(file)]` over every verdict file read; read
                        iff the stanza sets `verify_citations` (`accept_rule_row`)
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
    unit = str(gate.get("draw_card_unit") or "group")
    if unit not in CARD_UNITS:
        raise ScoreError(f"draw_card_unit {unit!r} is not one of {sorted(CARD_UNITS)}")
    if hosts and unit == "job":
        # AMENDED 2026-11-01 (the maintainer, "Go": gen-1 draws on rented RTX 4090s). ONE DRAW JOB is
        # one card's — a job is one process on one card, so the unit holds by construction and this
        # row checks admission only (`draw_admitted`: listed hostname, or an admitted role with a
        # passing admission record). Every cross-card pair, an ablation against its own arm included,
        # is stated in eval.s43f_host_term; the maintainer accepted that term as a known small error.
        outside = sorted({j.identity for j in jobs if not draw_admitted(j, hosts, gate)})
        n_cards = len({j.identity for j in jobs})
        ok = bool(jobs) and not outside
        valid["draw_host"] = ok
        rows.append(_row("eval.s43f_draw_host", n_cards if ok else {"outside": outside},
                         "every job admitted", "one card per job (draw_card_unit = 'job')",
                         f"[m] {len(jobs)} draw jobs on {n_cards} distinct host|device|card, each admitted by "
                         f"{hosts} (a hostname, or a role with a passing admission record). GAP-M7-008: one "
                         f"model at one seed differs across cards; the cross-card pairs are stated in "
                         f"eval.s43f_host_term.", ok))
        rows.append(host_term_row(jobs, control, gate))
    elif hosts and unit == "arm":
        # AMENDED 2026-10-31 (the maintainer: "Relax the rule to allow drawing across all available
        # remotes"), read under the 2026-09-23 ruling (doc/fleet.md): GAP-M7-008 measured ONE model at
        # ONE seed failing to reproduce across cards, so the unit that must be one card's is an (arm,
        # checkpoint, seed): the arm's headline and its ablations (`a0+deps_removed` is read against
        # a0's own draws) on one card. Two ARMS at one seed may sit on two cards and be compared; the
        # pair's delta then carries a host term, which `host_term_row` states beside it.
        groups3: dict[tuple[str, str, int], set[str]] = {}
        for j in jobs:
            groups3.setdefault((j.label.split("+", 1)[0], j.checkpoint_key, j.seed), set()).add(j.identity)
        split = {f"{a}.{'step' if c.startswith('s') else 'epoch'}{c[1:]}.seed{s}": sorted(v)
                 for (a, c, s), v in sorted(groups3.items(), key=str) if len(v) > 1}
        outside = sorted({j.identity for j in jobs if not draw_admitted(j, hosts, gate)})
        worst = max((len(v) for v in groups3.values()), default=0)
        ok = bool(jobs) and not split and not outside
        valid["draw_host"] = ok
        rows.append(_row("eval.s43f_draw_host", worst if ok else {"split": split, "outside": outside},
                         1, "== 1 distinct per (arm, epoch, seed)",
                         f"[m] host|device|card per (arm, checkpoint epoch, seed) ({len(jobs)} jobs, "
                         f"{len(groups3)} groups), each on one of {hosts}. GAP-M7-008: an identical "
                         f"checkpoint flipped 11 of 200 targets across machines, so ONE model at one seed "
                         f"is one card's; two arms may differ in card (draw_card_unit = 'arm', the "
                         f"2026-09-23 ruling), stated in eval.s43f_host_term.", ok))
        rows.append(host_term_row(jobs, control, gate))
    elif hosts:
        # AMENDED 2026-10-07 (the maintainer: draws may run on other cards). The decision rule pairs
        # arm c with `none` AT THE SAME SEED, so the unit that must be one card's is a (checkpoint
        # epoch, seed) group: its three arms on one card, every pairing the rule makes card-internal.
        # Different groups may use different cards among `draw_hosts`.
        # The group is the CHECKPOINT (`Job.checkpoint_key`): a v6 read at a step is its own group,
        # where keying by `epochs_completed` made every non-whole-epoch read of a seed one group.
        groups: dict[tuple[str, int], set[str]] = {}
        for j in jobs:
            groups.setdefault((j.checkpoint_key, j.seed), set()).add(j.identity)
        split = {f"{'step' if c.startswith('s') else 'epoch'}{c[1:]}.seed{s}": sorted(v)
                 for (c, s), v in sorted(groups.items(), key=str) if len(v) > 1}
        outside = sorted({j.identity for j in jobs if not draw_admitted(j, hosts, gate)})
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

    # ── S50 #20: the accept rule the verdicts were written under ────────────────────────────────
    # A stanza that says `verify_citations = "on"` reads only verdicts the citation check produced:
    # every verdict file the scorer reads (headline, ablated and the slice's control verdicts) must
    # record `citations = "on"` in its meta and carry no line without a BASE digest.
    if gate.get(ACCEPT_RULE_KEY) is not None:
        arow, aok = accept_rule_row(detail.get("accept_rule"), str(gate[ACCEPT_RULE_KEY]))
        rows.append(arow)
        valid["accept_rule"] = aok

    # ── #23: the inputs' sha256, checked against their write-time sidecars when present ─────────
    # Emitted when the caller hashed its inputs (`v5e-score` always does); a synthetic `detail`
    # without `provenance` emits no row, as before.
    if detail.get("provenance") is not None:
        prow, pok = provenance_row(detail["provenance"])
        rows.append(prow)
        valid["input_sha256"] = pok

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
    rows.extend(ptr16_rows(ptr, pmin))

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

    # ── WP-H: the verifier controls of THIS population (v6: one per slice) ──────────────────────
    # Declared by `gold_accept_frac_min` (the v6 draft; [S43f]/[S43h] declare no such key and are
    # unchanged). Absent, mismatched or empty controls fail validity: every arm is UNREAD.
    # WP-P6: the arms read through A6's view, and the views each side's jobs recorded — the text
    # controls are refused if they are A6's, and A6's are read for the DV arms below
    d_arms = dv_arm_labels(jobs, gate)
    d_views = views_of(jobs, d_arms)
    t_views = views_of(jobs, d_arms, inside=False)
    if gate.get("gold_accept_frac_min") is not None:
        # (A6's view is told apart only where it IS another view than the text arms')
        crow, cok = control_rows(detail.get("controls"), pop_key, str(pop.get("sha") or ""), gate,
                                 view=t_views[0] if len(t_views) == 1 else None,
                                 dv_view=d_views[0] if len(d_views) == 1 and d_views != t_views else None)
        rows.extend(crow)
        valid[f"controls.{pop_key}"] = cok
        # ── WP-M V10-03 / V12-06: the draw protocol the stanza pins, on the jobs the rule pairs.
        # A v6 row like the controls ([S43f]/[S43h] pin a sampler too, and score byte-for-byte as
        # they did: their committed campaigns are not re-read under a new validity row).
        sp = sampler_protocol(list(headline.values()), gate, tree_arm_labels(jobs, gate))
        sigs = sp["signatures"]
        valid["sampler"] = not sp["problems"]
        rows.append(_row("eval.s43f_sampler", next(iter(sigs)) if len(sigs) == 1 else sigs,
                         sp["pins"], "== (every pinned key; one signature)",
                         f"[m] the sampler of every headline job ({sum(len(v) for v in sigs.values())}"
                         f" jobs: {sigs}) against the stanza's pins {sp['pins']} — sampler, "
                         "sampler_steps, sampler_temperature, sampler_syntax, "
                         "sampler_max_take_per_step where declared (sampler_early_exit and "
                         "draw_batch are performance knobs and not read). The decision pairs arms "
                         "draw for draw, so every arm is drawn under one sampler, the pinned one."
                         + (f" Tree arm(s) are held to the TreeSampler pins {sp['tree_pins']} "
                            f"instead ({sp['tree_signatures']})." if sp["tree_signatures"] else "")
                         + "".join(f" {k} are held to the {sp['class_pins'][k]['class']} pins "
                                   f"{sp['class_pins'][k]} instead ({v})."
                                   for k, v in sorted(sp["class_signatures"].items()))
                         + (f" REFUSED: {'; '.join(sp['problems'])}." if sp["problems"] else ""),
                         valid["sampler"]))

    # ── R11 (#33): the TREE view's own gold control — gates the tree arm(s) only ────────────────
    # `arm_unread[arm]` collects validity failures that leave ONE arm unread; a failure in `valid`
    # leaves every arm unread. A tree CONTROL arm unread is every arm unread (each gain is read
    # against it).
    arm_unread: dict[str, list[str]] = {}
    t_arms = tree_arm_labels(jobs, gate)
    if t_arms:
        trow, tok = tree_control_rows(detail.get("tree_control"), pop_key, names, pop, gate, t_arms)
        rows.extend(trow)
        if not tok:
            if control in t_arms:
                valid[f"tree_control.{pop_key}"] = False
            for a in t_arms:
                arm_unread.setdefault(a, []).append(f"tree_control.{pop_key}")
        # WP-P3: the tree view's NEGATIVE control, gating the same arm(s) the same way
        crow, cok = tree_corrupt_rows(detail.get("tree_corrupt"), pop_key, names, pop, gate, t_arms)
        rows.extend(crow)
        if not cok:
            if control in t_arms:
                valid[f"tree_corrupt.{pop_key}"] = False
            for a in t_arms:
                arm_unread.setdefault(a, []).append(f"tree_corrupt.{pop_key}")

    # ── R11 for A6 (WP-P6): A6's view's own gold and corrupt controls — gate the DV arm(s) only ──
    # a6 is read INSIDE the main campaign (paired with a0 target by target); its controls are its
    # view's (`controls/<slice>/dv_{gold,corrupt}/`), never the text view's, and a DV CONTROL arm
    # unread is every arm unread (each gain is read against it), as for the tree.
    if d_arms:
        drows, dok = dv_control_rows(detail.get("dv_controls"), pop_key, str(pop.get("sha") or ""), gate,
                                     d_arms, d_views)
        rows.extend(drows)
        for kind, ok_k in dok.items():
            if not ok_k:
                if control in d_arms:
                    valid[f"dv_{kind}.{pop_key}"] = False
                for a in d_arms:
                    arm_unread.setdefault(a, []).append(f"dv_{kind}.{pop_key}")

    # ── WP-H: the bridge check (X-080) — read on the bridge slice only ──────────────────────────
    bridge_slice = str(gate.get("bridge_slice") or gate.get("primary_slice") or "mathlib")
    if gate.get("bridge_tolerance") is not None and pop_key == bridge_slice:
        b_arm = str(gate.get("bridge_arm") or "")
        b = bridge_check(headline.get((b_arm, seeds[0])), detail.get("bridge"), names, floor_hit,
                         tolerance=float(gate["bridge_tolerance"]),
                         resamples=int(gate["decision_resamples"]), seed=int(gate["decision_seed"]),
                         ci=float(gate["decision_ci"]))
        refused = b["problems"]
        ref_name = gate.get("bridge_reference", "(undeclared)")
        rows.append(_row("eval.s43f_bridge_n", b.get("n"), ">= 1", "report-only",
                         f"[m] the bridge population: statement-identical carried keys "
                         f"{b.get('n_identical')} -> in this population {b.get('n_identical_in_population')}"
                         f" -> in the reference {b.get('n_identical_in_reference')} (both: "
                         f"{(b.get('n') or 0) + (b.get('n_floor_excluded') or 0)}) -> minus "
                         f"{b.get('n_floor_excluded')} either floor reaches = {b.get('n')}. Arm "
                         f"{b_arm!r} seed {seeds[0]} ({b.get('arm_sampler')}) vs reference "
                         f"{ref_name!r} ({b.get('reference_sampler')}, {b.get('reference_source')})"
                         f"; draws per target {b.get('draws_arm')} vs {b.get('draws_reference')}."
                         + (f" REFUSED: {'; '.join(refused)}." if refused else ""),
                         None if not refused else False))
        if not refused:
            rows.append(_row("eval.s43f_bridge_gain", round(float(b["gain"]), 6),
                             f"|gain| <= {b['tolerance']}", "decision input",
                             f"[m] mean over the {b['n']} bridge targets of pass@32({b_arm}) − "
                             f"pass@32(reference {ref_name}), paired by target name."))
            rows.append(_row("eval.s43f_bridge_ci95", [round(x, 6) for x in b["ci"]],
                             f"[-{b['tolerance']}, {b['tolerance']}]", "report-only",
                             f"[m] {gate['decision_resamples']} resamples of the bridge targets "
                             f"(seed {gate['decision_seed']}), percentile interval of the mean "
                             f"difference. Reported; it does not decide (see _bridge_ci_inside)."))
            rows.append(_row("eval.s43f_bridge_ci_inside", bool(b["ci_inside"]), True,
                             "report-only (pre-registration choice NOT made)",
                             f"[m] whether the interval {[round(x, 6) for x in b['ci']]} lies inside "
                             f"±{b['tolerance']}. Whether the bridge must ALSO require this is a "
                             f"pre-registration choice this scorer does not make."))
        # S50 round 8: the accept rule of each SIDE. The arm is verified under the stanza's
        # `verify_citations` (S50 #20); the reference's rule is what `load_bridge_reference` recorded —
        # a v5e `none` campaign was scored before the citation check existed. Reported, never
        # decided: a bridge mixing the two rules says so here (the measured regression, 0 of 396
        # former accepts refused, bounds what the mix can move; it is not zero by construction).
        arm_rule = gate.get(ACCEPT_RULE_KEY)
        ref_rule = b.get("reference_rule") or (detail.get("bridge") or {}).get("reference_rule")
        arm_rule_s = "off (no citation check)" if arm_rule is None else str(arm_rule)
        ref_rule_s = "unrecorded" if ref_rule is None else str(ref_rule)
        mixed = (arm_rule_s.split(" ")[0] != ref_rule_s.split(" ")[0])
        rows.append(_row("eval.s43f_bridge_reference_rule",
                         {"arm": arm_rule_s, "reference": ref_rule_s, "mixed": mixed},
                         "recorded", "report-only",
                         f"[m] the accept rule each side of the bridge was scored under: arm {b_arm!r} "
                         f"verify_citations={arm_rule_s!r}, reference {ref_name!r} {ref_rule_s!r}."
                         + (" THE BRIDGE MIXES ACCEPT RULES: the arm's pass@32 counts a draw citing "
                            "outside its BASE as a failure, the reference's does not. Disclosed, not "
                            "corrected; the bridge's gain carries that asymmetry." if mixed else
                            " Both sides under the same rule.")))
        passed = (not refused) and bool(b.get("bridge_pass"))
        rows.append(_row("eval.s43f_bridge_pass", passed, True, "==",
                         (f"[m] |mean gain| {abs(b['gain']):.6f} <= bridge_tolerance "
                          f"{b['tolerance']}: {b['bridge_pass']}. A failed bridge leaves every arm "
                          f"UNREAD (r4: 'or no arm is read')." if not refused else
                          f"[m] REFUSED — not like with like, or not computable: {'; '.join(refused)}."
                          f" Every arm is UNREAD."), passed))
        valid["bridge"] = passed

    # the maintainer's ruling of 2026-11-09 (A) (`scmd.eval.known_refusals`): a target an arm's VIEW cannot
    # hold is scored as a FAILURE (`v5e_cli.load_job` gives it the job's n draws, none accepted) and STATED
    # here, beside the slice's rows — never dropped from the arm's population
    for (a, s), j in sorted(headline.items()):
        kr = (j.manifest or {}).get("known_refusals")
        if kr:
            n_kr = len(j.per_target.get(kr["keys"][0], [])) if kr.get("keys") else 0
            rows.append(_row(f"eval.s43f_known_refusals.{a}.seed{s}", list(kr["keys"]), None, "report-only",
                             f"[m] {len(kr['keys'])} target(s) of slice {kr.get('slice')!r} that arm {a}'s view "
                             f"{str(kr.get('view_id'))[:16]} cannot hold ({kr.get('record')}, sha "
                             f"{str(kr.get('record_sha256'))[:16]}), scored as FAILURES — {n_kr} draws each, none "
                             f"accepted — under the maintainer's ruling of 2026-11-09: {kr.get('ruling')}"))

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

    # ── WP-H: the deps_removed control (RV-04, X-087 (i); [S43f]/[S43h]'s report-only row) ──────
    # An ablated job (`v5e-draw --ablation deps_removed`: every gold slot replaced by a matched
    # distractor, `assemble2.ABLATIONS`) of a headline checkpoint is its own arm label
    # (`<arm>+deps_removed`, `label_jobs`); it never enters the decision. The row is the ratio of
    # its pass@32 to the same checkpoint's on the complement, over the seeds that have both.
    abl: dict[str, dict[int, float]] = {}
    for j in jobs:
        if j.ablation is None or j.run_epochs not in epochs_ok or j.epochs_completed != j.run_epochs:
            continue
        base = j.label.split("+", 1)[0]
        h = headline.get((base, j.seed))
        if h is None or not comp or any(len(x.per_target.get(t, [])) <= K_HEADLINE
                                        for x in (j, h) for t in comp):
            continue
        a_m = mean(list(pass_table(j, comp, K_HEADLINE).values()))
        rows.append(_row(f"eval.s43f_pass32_{j.ablation}.{base}.seed{j.seed}", round(a_m, 6), None,
                         "report-only",
                         f"[m] pass@32 over the {len(comp)} complement targets under the "
                         f"{j.ablation} evaluation control (gold slots replaced by matched "
                         f"distractors), the headline checkpoint's own weights, epoch "
                         f"{j.epochs_completed}."))
        abl.setdefault(base, {})[int(j.seed)] = a_m
    for a, by_seed in sorted(abl.items()):
        ss = sorted(by_seed)
        num = mean([by_seed[s] for s in ss])
        den = mean([mean(list(pass_table(headline[(a, s)], comp, K_HEADLINE).values())) for s in ss])
        rows.append(_row(f"eval.s43f_deps_removed_ratio.{a}", None if den == 0 else round(num / den, 6),
                         None, "report-only",
                         f"[m] pass@32(deps_removed) / pass@32(headline) for arm {a} on the "
                         f"complement, seeds {ss} (means over seeds): {num:.6f} / {den:.6f}. R1: a "
                         f"model that uses BASE collapses when the gold slots are gone."))

    # ── WP-S1: the measurement contract's report-only rows (only where the stanza declares it) ──
    contract_on = bool(gate.get("measurement_contract"))
    if contract_on:
        rows.extend(contract_rows(detail, gate, headline=headline, comp=comp, names=names,
                                  control=control, pop_key=pop_key, floor_hit=floor_hit,
                                  tables=tables, arms=arms, seeds=seeds))

    # ── the decision ────────────────────────────────────────────────────────────────────────────
    # WP-S1: the targets the decision reads — the complement itself, unless the stanza's
    # `decision_stratum` says "8+" (`contract.decision_targets`; absent = "all", every stanza before
    # the contract, byte for byte). Under "8+" a missing strata sidecar leaves every arm UNREAD.
    dkeys, over, rs_of = comp, f"{len(comp)} complement targets", "the complement's targets"
    if contract_on and str(gate.get("decision_stratum") or "all") != "all":
        from scmd.eval.contract import ContractError, decision_targets
        try:
            dkeys = decision_targets(comp, detail.get("strata"), gate)
            over = (f"{len(dkeys)} {gate['decision_stratum']}-token complement targets "
                    f"(decision_stratum; the complement has {len(comp)})")
            rs_of = f"the {gate['decision_stratum']}-token complement targets"
            valid["strata"] = bool(dkeys)
        except ContractError as exc:
            dkeys, over = [], f"0 targets ({exc})"
            valid["strata"] = False
    gains: dict[str, dict[int, dict[str, float]]] = {}
    for a in arms:
        if a == control or not dkeys:
            continue
        for s in seeds:
            if (a, s) in tables and (control, s) in tables:
                g = {t: tables[(a, s)][t] - tables[(control, s)][t] for t in dkeys}
                gains.setdefault(a, {})[s] = g
                rows.append(_row(f"eval.s43f_paired_gain.{a}.seed{s}", round(mean(list(g.values())), 6),
                                 0.0, "> (decision input)",
                                 f"[m] mean over the {over} of pass@32({a}) − "
                                 f"pass@32({control}), seed {s}, paired by target."))
    if contract_on and not dkeys and single:
        for a in arms:
            if a != control:
                rows.append(_row(f"eval.s43f_single_verdict.{a}", UNDECIDED,
                                 f"{BETTER} | {WORSE} | {UNDECIDED}", "decision",
                                 f"[m] the single-run rule for arm {a} against {control}: UNREAD — the "
                                 f"decision reads {over}."))
    dec = None
    if gains and single:
        # THE SINGLE-RUN RULE (v6, one seed per arm): three rows per arm, no D7 pick, and the
        # two-seed rows (`_paired_gain_ci95`, `_qualifies`, `_d7`) are NOT emitted — they are the
        # two-seed rule's and a one-seed stanza has not run it.
        # `holm` (v6, review F3): Holm-Bonferroni over the stanza's arm-vs-control family. Absent
        # on every pre-v6 stanza, where the interval decides as it always did.
        holm = bool(gate.get("holm", False))
        sd = decide_single(gains, dkeys, seed_id=seeds[0], resamples=int(gate["decision_resamples"]),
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
                             f"[m] mean over the {over} of pass@32({a}) − "
                             f"pass@32({control}) at the single seed {r['seed']}, paired by target; "
                             f"|gain| >= min_abs_gain = {r['abs_gain_ge_min']}."))
            rows.append(_row(f"eval.s43f_single_ci95.{a}", [round(x, 6) for x in r["ci"]],
                             "excludes 0", "decision input",
                             f"[m] {gate['decision_resamples']} resamples of {rs_of} "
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
            # R11: an arm's OWN validity (a tree arm's tree control) joins the stanza-wide list for
            # that arm only. The unread arm stays in the Holm family (the family is the stanza's
            # pre-registered arm-vs-control set; keeping it only raises the others' adjusted p).
            unread_a = sorted(set(unread) | set(arm_unread.get(a, ())))
            verdict = UNDECIDED if unread_a else r["verdict"]
            test_says = (f"Holm-adjusted p {r['p_holm']:.6f} < alpha {r['alpha']:.4g}: {r['rejects']}"
                         if holm else f"interval excludes 0: {r['ci_excludes_0']}")
            why = (f"UNREAD — validity not met: {unread_a}" if unread_a else
                   f"{test_says}; |gain| >= {r['min_abs_gain']}: "
                   f"{r['abs_gain_ge_min']}; sign {'+' if r['mean_gain'] > 0 else '-'}")
            rule = ("Holm-adjusted bootstrap p < alpha" if holm else "CI excludes 0")
            rows.append(_row(f"eval.s43f_single_verdict.{a}", verdict,
                             f"{BETTER} | {WORSE} | {UNDECIDED}", "decision",
                             f"[m] the single-run rule for arm {a} against {control} ({rule} "
                             f"AND |mean gain| >= min_abs_gain, two-sided): {why}."))
    elif gains:
        dec = decide(gains, dkeys, seeds=seeds, resamples=int(gate["decision_resamples"]),
                     seed=int(gate["decision_seed"]), ci=float(gate["decision_ci"]))
        # R11: an arm unread on its own validity (a tree arm without its tree control) cannot
        # qualify; D7 is re-picked over the rest by the signed rule (`d7_of`).
        for a in sorted(set(arm_unread) & set(dec["arms"])):
            r = dec["arms"][a]
            r["qualifies"] = False
            r["reason"] = f"UNREAD — validity not met for this arm: {sorted(arm_unread[a])}"
        if arm_unread:
            dec["qualifying"], dec["d7"] = d7_of(dec["arms"])
        for a, r in dec["arms"].items():
            if "ci" in r:
                rows.append(_row(f"eval.s43f_paired_gain_ci95.{a}", [round(x, 6) for x in r["ci"]],
                                 "excludes 0", "decision input",
                                 f"[m] {gate['decision_resamples']} resamples of {rs_of} "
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
            print(f"NOT MEASURED: {stage_key(key, stage)} — pass@{kk} needs more than {kk} draws "
                  f"per target; the "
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


__all__ = ["ACCEPTED", "ACCEPT_RULE_KEY", "CONTRACT_KEY", "contract_rows", "CITATIONS_ON", "accept_rule_row", "BETTER", "BRIDGE_TOLERANCE_DECK", "DECODE_ERROR", "Job", "K_HEADLINE",
           "PTR_EPOCH", "ROW_STAGE", "SAMPLER_CLASS_ARMS", "ptr16_by_label", "ptr16_rows", "stage_key",
           "MIN_ABS_GAIN_DECK", "NONE_ARM", "REPORT_KS", "SAMPLER_PERF_KNOBS", "SHA256_SIDECAR_SUFFIX",
           "ScoreError", "TEXT_LAYER_KEY", "TIE_ARM", "TREE_ARMS_KEY", "TREE_CONTROL_SOURCE",
           "TREE_SAMPLER", "UNDECIDED", "UNVERIFIED", "WORSE", "bootstrap_ci", "bridge_check",
           "control_rows", "d7_of", "decide", "decide_single", "join", "label_jobs",
           "load_tree_control", "mean", "pass_table", "provenance_of", "provenance_row",
           "read_sha256_sidecar", "require_text_layer", "s43f_measurements", "sampler_signature",
           "sha256_file", "tree_arm_labels", "tree_control_rows", "tree_corrupt_rows",
           "DV_ARMS_KEY", "DV_CONTROL_PREFIX", "DV_SAMPLER", "dv_arm_labels", "dv_control_rows", "views_of"]

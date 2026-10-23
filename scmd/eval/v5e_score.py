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
    control = _label_jobs(jobs, gate)
    # WP-H: an evaluation-control job (`ablation`, e.g. `v5e-draw --ablation deps_removed`) of an
    # arm's checkpoint is its OWN label, `<arm>+<ablation>`, so its `per_target.jsonl` column never
    # overwrites the headline's and it can never be read as the arm.
    for j in jobs:
        if j.ablation:
            j.label = f"{j.label}+{j.ablation}"
    return control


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
STANZA_SAMPLER_KEYS = (("sampler", "class"), ("sampler_steps", "steps"),
                       ("sampler_temperature", "temperature"), ("sampler_syntax", "syntax"),
                       ("sampler_max_take_per_step", "max_take_per_step"))
#: What a `ConfidenceSampler` entry means by OMITTING a key: it records a knob only when it differs
#: from the default (`v5e_draw.DrawConfig.as_dict` drops `syntax = "off"`; `v5e_cli.confidence_knobs`
#: drops every `SamplerConfig` default). Pinned against both by test.
SAMPLER_ENTRY_DEFAULTS = {"syntax": "off", "max_take_per_step": 0}


def sampler_protocol(jobs: Sequence[Job], gate: Mapping[str, Any]) -> dict[str, Any]:
    """THE DRAW PROTOCOL (WP-M V10-03, V12-06): the headline jobs the decision pairs must be drawn
    under ONE sampler (`sampler_signature`), and each must match every sampler key the stanza pins
    (`STANZA_SAMPLER_KEYS`). The paired gain and the bridge compare arms draw for draw; an arm drawn
    at another temperature, syntax, take schedule or step count is another measurement, and was
    paired and read `better` with nothing raised. `problems` non-empty is a validity failure (the
    caller makes every arm UNREAD); a stanza that pins no `sampler` is one too."""
    pins = {ek: gate[gk] for gk, ek in STANZA_SAMPLER_KEYS if gate.get(gk) is not None}
    by_sig: dict[str, list[str]] = {}
    problems: list[str] = []
    if "class" not in pins:
        problems.append("the stanza pins no `sampler`")
    for j in sorted(jobs, key=lambda x: (x.label, x.seed)):
        entry = j.manifest.get("sampler") or {}
        by_sig.setdefault(sampler_signature(entry), []).append(f"{j.label}.seed{j.seed}")
        for k, want in sorted(pins.items()):
            got = entry[k] if k in entry else SAMPLER_ENTRY_DEFAULTS.get(k)
            if got is None or (str(got) != str(want) and not (
                    isinstance(got, (int, float)) and isinstance(want, (int, float)) and
                    float(got) == float(want))):
                problems.append(f"{j.label}.seed{j.seed}: {k} {got!r}, the stanza pins {want!r}")
    if len(by_sig) > 1:
        problems.append(f"the headline jobs were drawn under {len(by_sig)} samplers: {by_sig}")
    if not jobs:
        problems.append("no headline job")
    return {"signatures": by_sig, "pins": pins, "problems": problems}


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


def control_rows(controls: Mapping[str, Any] | None, slice_key: str, pop_sha: str,
                 gate: Mapping[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    """The gold (positive) and corrupt (negative) verifier controls of ONE population as rows:
    `eval.s43f_gold_accept_frac.<slice>` (gold proofs accepted over gold records, a decode error or
    an unverified gold a failure) and `eval.s43f_corrupt_accepted.<slice>` (near misses accepted;
    records with no pointer to move are EXCLUDED and counted, never scored). Bounds:
    `gold_accept_frac_min`, `corrupt_accepted_max`. Returns `(rows, valid)`: a control that is
    ABSENT, drawn over another population, or empty (a corrupt control with nothing to corrupt)
    is a validity failure — the slice is UNREAD — never a silent pass."""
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
        # The group is the CHECKPOINT (`Job.checkpoint_key`): a v6 read at a step is its own group,
        # where keying by `epochs_completed` made every non-whole-epoch read of a seed one group.
        groups: dict[tuple[str, int], set[str]] = {}
        for j in jobs:
            groups.setdefault((j.checkpoint_key, j.seed), set()).add(j.identity)
        split = {f"{'step' if c.startswith('s') else 'epoch'}{c[1:]}.seed{s}": sorted(v)
                 for (c, s), v in sorted(groups.items(), key=str) if len(v) > 1}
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

    # ── WP-H: the verifier controls of THIS population (v6: one per slice) ──────────────────────
    # Declared by `gold_accept_frac_min` (the v6 draft; [S43f]/[S43h] declare no such key and are
    # unchanged). Absent, mismatched or empty controls fail validity: every arm is UNREAD.
    if gate.get("gold_accept_frac_min") is not None:
        crow, cok = control_rows(detail.get("controls"), pop_key, str(pop.get("sha") or ""), gate)
        rows.extend(crow)
        valid[f"controls.{pop_key}"] = cok
        # ── WP-M V10-03 / V12-06: the draw protocol the stanza pins, on the jobs the rule pairs.
        # A v6 row like the controls ([S43f]/[S43h] pin a sampler too, and score byte-for-byte as
        # they did: their committed campaigns are not re-read under a new validity row).
        sp = sampler_protocol(list(headline.values()), gate)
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
                         + (f" REFUSED: {'; '.join(sp['problems'])}." if sp["problems"] else ""),
                         valid["sampler"]))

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
        passed = (not refused) and bool(b.get("bridge_pass"))
        rows.append(_row("eval.s43f_bridge_pass", passed, True, "==",
                         (f"[m] |mean gain| {abs(b['gain']):.6f} <= bridge_tolerance "
                          f"{b['tolerance']}: {b['bridge_pass']}. A failed bridge leaves every arm "
                          f"UNREAD (r4: 'or no arm is read')." if not refused else
                          f"[m] REFUSED — not like with like, or not computable: {'; '.join(refused)}."
                          f" Every arm is UNREAD."), passed))
        valid["bridge"] = passed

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


__all__ = ["ACCEPTED", "BETTER", "BRIDGE_TOLERANCE_DECK", "DECODE_ERROR", "Job", "K_HEADLINE",
           "MIN_ABS_GAIN_DECK", "NONE_ARM", "REPORT_KS", "SAMPLER_PERF_KNOBS", "ScoreError",
           "TEXT_LAYER_KEY", "TIE_ARM", "TREE_SAMPLER", "UNDECIDED", "UNVERIFIED", "WORSE",
           "bootstrap_ci", "bridge_check", "control_rows", "decide", "decide_single", "join",
           "label_jobs", "mean", "pass_table", "require_text_layer", "s43f_measurements",
           "sampler_signature"]

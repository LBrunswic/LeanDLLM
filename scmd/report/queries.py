"""M6's read side: SQL in, frozen dataclasses out, and no path through this file that can write.

WHAT THIS FILE IS DEFENDING, IN ONE SENTENCE
────────────────────────────────────────────
The dashboard is the surface most people will actually read, so every number on it has to be a
query against the store rather than a summary someone computed once — and the store has to be
opened in a way that cannot corrupt a 57-hour run, cannot silently freeze, and cannot quietly drop
the one feature of a series the risk register depends on.

`mode=ro` PLUS `query_only=1`, AND NEVER `immutable=1`
─────────────────────────────────────────────────────
`immutable=1` tells SQLite the file cannot change, so it stops consulting the WAL. Against a LIVE
database that renders whatever the main file said when the handle was opened: a run that died an
hour ago shows its last heartbeat as current, the loss curve stops moving, and there is no error
anywhere — the dashboard reports a corpse as healthy. The connection is therefore built by
`scmd.train.metrics._connect_readonly`, which is imported under its private name ON PURPOSE. The
alternative is a second implementation of the same three lines in this file, and a second
implementation is exactly how one of the two ends up with `immutable=1` some evening.

TWO HANDLES, BOTH READ-ONLY, AND THE REASON IS NOT PERFORMANCE
─────────────────────────────────────────────────────────────
`StoreView` holds a `MetricStore(readonly=True)` for the typed accessors S12 already wrote
(`runs`, `latest`, `comparisons`, `events`) and a second bare connection for the bucketed
aggregates below. The alternative — reaching into `store._conn` — would make M6 depend on a private
attribute of M5, and the day that attribute is renamed the dashboard breaks in a way that looks
like a data problem. Both handles are `mode=ro`; a write through either one raises, and
`test_report_queries.py` asserts that at both layers rather than trusting the convention.

DOWNSAMPLING IS MIN/MAX/SUM/COUNT IN SQL, NEVER A MEAN IN PYTHON
───────────────────────────────────────────────────────────────
R8's precursor is *spikes*: "sustained high gradient norms well past warm-up" (§2.2,
`leang2026pythagoras`). A 3M-step run cannot be drawn at one pixel per step, and a mean-downsampled
grad-norm chart erases the exact feature the kill criterion is read from — so every series is
reduced to a **min/max band plus a mean**, and the reduction happens as `MIN`/`MAX`/`SUM`/`COUNT`
inside SQLite. Two consequences worth stating:

  * **The envelope is preserved exactly**, not approximately: `max(bucket.hi) == MAX(column)` over
    the whole run, because both are the same aggregate. `[S13].downsample_preserves_envelope` is
    therefore a property of the reduction rather than a tolerance on it.
  * `SUM` and `COUNT` are carried instead of `AVG` at identical cost, and that is what lets the
    whole-run mean be re-derived from the buckets exactly — `AVG` of `AVG`s is wrong the moment
    two buckets hold different row counts, which is every bucket at the end of a run.

`COUNT(col)` is per column and not per row, because an unsampled `loss_by_t` bucket is `NULL` and
must stay distinguishable from a bucket whose loss really was zero. That is S12's rule arriving
here intact: writing 0.0 for an unsampled bucket would paint a *low* loss into bucket 0, which is
precisely where R8 is read.

AN INFINITY IS NOT PLOTTED, AND IT IS COUNTED
────────────────────────────────────────────
SQLite cannot store a NaN — it writes `NULL` — but it stores `±Inf` happily, and a store whose file
was written by something other than `MetricStore.log_step` (a hand-repaired row, a future writer, a
half-restored backup) can contain one. An infinite bucket bound would scale the whole chart to
nothing: the axis would span infinity and every real point would collapse onto one line. So
non-finite aggregates become `None` and increment `n_nonfinite`, which the page prints. A number
that cannot be drawn is reported as undrawable rather than drawn wrong.

THE BADGE IS DERIVED, AND THE WORST OF TWO DERIVATIONS WINS
──────────────────────────────────────────────────────────
`StageEvidence.status` is a computed property over the committed report's own counts — failures,
XPASSes, errors, tiers that did not execute, `required_measurements` that were never taken — and it
is combined with the committed `status` string by taking the WORSE of the two. Nothing in this
module accepts a colour, a boolean or a status from a caller. That is what makes
"`[S13]`: a green badge renders for an INCOMPLETE evidence manifest" structurally unreachable
rather than merely tested: to get a green badge you would have to make the report green.

Agreement with `tools/scoreboard.py` — the authority — is asserted in the tests over every
committed report, not imported here. M6 reading a script out of `tools/` at import time would make
the dashboard fail to import because of an unrelated edit to the scoreboard's argument parser.
"""

from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Final, Mapping, Sequence

from scmd.common.paths import HostConfig, repo_root
from scmd.common.schemas import ABLATIONS
from scmd.train.metrics import (NAIVE_ESTIMATOR, N_T_BUCKETS, PASSK_ESTIMATOR, EvalPoint, Latest,
                                MetricStore, RunRow, StepRow, _connect_readonly, utc_epoch)

# ══ what the pages draw ══════════════════════════════════════════════════════════════════════════
#: The bucket count every series is reduced to. 600 is one bucket per two pixels of a 1200 px chart:
#: finer than that draws sub-pixel detail nobody can see and costs one aggregate step per row per
#: column, which is the whole of `[S13].render_ms_3m_rows_max`.
N_BUCKETS: Final[int] = 600

#: The `loss_by_t` small multiples, named once so the SQL, the charts and the tests cannot disagree.
T_COLUMNS: Final[tuple[str, ...]] = tuple(f"loss_t{i}" for i in range(N_T_BUCKETS))

#: Every column reduced to a band. Deliberately NOT every column in `step_metric`: each one costs
#: ~0.16 s per 3M rows and the gate is 5 s for the whole render, so a column earns its place by
#: being something a page draws as a curve. `lr`, `step_ms`, `tok_per_s`, `vram_peak_gb` and
#: `epoch` are read from the run's LAST row instead — they are scalars on the page, and
#: `last_step()` is one clustered seek at any run length.
SERIES_COLUMNS: Final[tuple[str, ...]] = (
    "loss",                 # the headline curve
    "grad_norm_preclip",    # R8 — the band, and the reason downsampling keeps min/max
    "mfu",                  # §2.2's reference line
    "ptr_frac_pred",        # R9 — pointer emission collapse
    "ptr_frac_gold",        #      its reference
    *T_COLUMNS,
)

#: `compare.html`'s x-axis input. Fetched on its own, and only when a comparison exists, because it
#: is not drawn as a curve anywhere — carrying it in `SERIES_COLUMNS` would spend ~0.2 s per 3M rows
#: on every run page in a store that has never declared a comparison.
TOKENS_COLUMN: Final[str] = "tokens"

#: Above this many rows in ONE run, the reduction is split across worker threads. Set ABOVE §8.1's
#: 284,800-step main run on purpose: the runs this project actually produces are reduced by a single
#: thread exactly as before, and the parallel path exists for the pathological store — a run an order
#: of magnitude longer than planned, or `[S13]`'s own 3M-row benchmark. A dashboard that took four
#: cores every 15 s from a training host would be paying for its own refresh out of the run's
#: dataloader.
PARALLEL_MIN_ROWS: Final[int] = 400_000

#: R9's band on `ptr_frac_pred`, as a multiple of the run's OWN gold pointer rate. R9's named
#: failures are emission collapsing to ~0 and to ~100%, so the band is a factor of five either side.
#: Named here rather than inlined because `scmd.report.s16` gates on the same band, and a risk box
#: that fires while the stage row passes is the disagreement this whole module is arranged to avoid.
R9_REL_LO: Final[float] = 0.2
R9_REL_HI: Final[float] = 5.0

#: Worker cap, and the pool is additionally capped at HALF the machine's cores. Bounded rather than
#: `cpu_count()` because a dashboard on a training host is a viewer competing with the thing it is
#: viewing — node1's dataloader has 6 workers of its own and the GPU must not starve for a page
#: refresh. Measured on the 3M-row bench store [m, laptop, 15 columns]: 6 workers 0.87 s, 12 workers
#: 0.68 s, 16 workers 0.56 s against ~4.5 s single-threaded, so most of the win is already at 12 and
#: the rest is not worth another six cores.
MAX_WORKERS: Final[int] = 12

#: §2.2 [m] node1, the 42M row of the MFU table — the closest tier to pilot-40M's 47.0M params.
#: Drawn as a REFERENCE, never as a threshold: §2.2 measured a generic bidirectional transformer at
#: seq 1024, and the pilot's encoder is 5,248 positions at `Lp = 80`, so the geometry differs. What
#: the line is for is stated in `plan/P6-report/grounding.md`: "a smoke run below it is an
#: environment problem, and finding that in hour 1 rather than hour 21 is the entire point."
MFU_REFERENCE: Final[float] = 0.33
MFU_REFERENCE_NOTE: Final[str] = (
    "§2.2 [m] node1: 42M params, seq 1024, batch 16 — the closest measured row to pilot-40M's "
    "47.0M. A reference, not a threshold: the pilot's encoder is 5,248 positions at Lp = 80, so a "
    "run above or below this line is being compared against a different geometry."
)

#: The eval metric names each risk panel reads. They are constants so that P7 has a target to write
#: to and the panel can name the instrument it is waiting for — a panel that silently shows nothing
#: is indistinguishable from a risk that is not firing, which is `[S7b]`'s
#: `test_every_stop_condition_names_a_live_instrument` applied to the presentation layer.
R5_METRICS: Final[tuple[str, ...]] = ("afp", "tau_b")
R10_METRICS: Final[tuple[str, ...]] = ("proof_len_mean", "eos_frac")

#: Status strings, spelled exactly as `tools/scoreboard.py` spells them. Ordered worst-first, which
#: is what `worst_status` walks.
RED: Final[str] = "RED"
INCOMPLETE: Final[str] = "INCOMPLETE"
GREEN: Final[str] = "green"
STATUS_ORDER: Final[tuple[str, ...]] = (RED, INCOMPLETE, GREEN)

#: A report file is `<stage>-<module>-<name>.json`; the stage sorts numerically with its letter
#: suffix after the number, so S8b follows S8 and precedes S9.
_STAGE_RE: Final[re.Pattern[str]] = re.compile(r"^S(\d+)([a-z]*)$")


def stage_sort_key(stage: str) -> tuple[int, str]:
    m = _STAGE_RE.match(stage)
    return (int(m.group(1)), m.group(2)) if m else (10_000, stage)


def worst_status(*statuses: str) -> str:
    """RED beats INCOMPLETE beats green. Unknown strings are treated as RED, deliberately.

    An unrecognised status is a report this renderer does not understand, and the safe rendering of
    something you do not understand is not `green`.
    """
    for s in STATUS_ORDER:
        if any(x == s for x in statuses):
            return s
    return RED


# ══ series ═══════════════════════════════════════════════════════════════════════════════════════
def _finite_or_none(v: Any) -> float | None:
    if v is None:
        return None
    f = float(v)
    return f if math.isfinite(f) else None


@dataclass(frozen=True)
class Bucket:
    """One downsampled interval: the step range it covers, and the band drawn over it.

    `lo`/`hi` are the true extremes of the rows inside, so a one-step spike survives the reduction
    at any run length. `mean` is `sum / n_values` and is `None` when the bucket held no usable
    value at all — which is a different fact from a mean of zero and is drawn differently.
    """

    x_lo: int
    x_hi: int
    n_rows: int
    n_values: int
    lo: float | None
    hi: float | None
    mean: float | None

    @property
    def has_value(self) -> bool:
        return self.lo is not None and self.hi is not None


@dataclass(frozen=True)
class Series:
    """A column of `step_metric`, reduced to `N_BUCKETS` bands.

    Everything a chart needs and nothing it does not: the whole-run envelope is re-derived from the
    buckets rather than queried again, which is both cheaper and the property `[S13]`'s
    `downsample_preserves_envelope` asserts — if these disagreed with a direct `MIN`/`MAX` the
    reduction would be lossy, and the test compares them against exactly that.
    """

    key: str
    run_id: str
    buckets: tuple[Bucket, ...]
    n_rows: int
    n_values: int
    n_nonfinite: int

    @property
    def lo(self) -> float | None:
        vals = [b.lo for b in self.buckets if b.lo is not None]
        return min(vals) if vals else None

    @property
    def hi(self) -> float | None:
        vals = [b.hi for b in self.buckets if b.hi is not None]
        return max(vals) if vals else None

    @property
    def mean(self) -> float | None:
        """Exact whole-run mean, recomposed from the buckets' sums rather than averaged over them.

        `sum(b.mean for b) / len(buckets)` is the classic wrong answer: the final bucket of a run
        holds fewer rows than the others, so an unweighted mean of bucket means silently over-weights
        the newest steps — the ones a live dashboard is watched for.
        """
        tot = 0.0
        n = 0
        for b in self.buckets:
            if b.mean is not None and b.n_values:
                tot += b.mean * b.n_values
                n += b.n_values
        return tot / n if n else None

    @property
    def last(self) -> float | None:
        for b in reversed(self.buckets):
            if b.mean is not None:
                return b.mean
        return None

    @property
    def x_lo(self) -> int:
        return self.buckets[0].x_lo if self.buckets else 0

    @property
    def x_hi(self) -> int:
        return self.buckets[-1].x_hi if self.buckets else 0

    @property
    def is_empty(self) -> bool:
        return not any(b.has_value for b in self.buckets)


def _bucket_rows(rows: Sequence[sqlite3.Row], key: str, run_id: str, *,
                 idx: int) -> Series:
    """Build one `Series` from the shared aggregate result. `idx` is the column's slot in the SQL.

    Every non-finite aggregate is dropped to `None` and counted here rather than at draw time,
    because a chart is not the place to discover that a bound is an infinity — by then the axis has
    already been scaled to it.
    """
    buckets: list[Bucket] = []
    n_rows = 0
    n_values = 0
    n_nonfinite = 0
    base = 4 + idx * 4                       # b, step_lo, step_hi, n_rows, then 4 per column
    for r in rows:
        lo = _finite_or_none(r[base])
        hi = _finite_or_none(r[base + 1])
        total = _finite_or_none(r[base + 2])
        cnt = int(r[base + 3] or 0)
        if cnt and (lo is None or hi is None or total is None):
            n_nonfinite += cnt
            lo = hi = total = None
            cnt = 0
        mean = (total / cnt) if (total is not None and cnt) else None
        buckets.append(Bucket(x_lo=int(r[1]), x_hi=int(r[2]), n_rows=int(r[3]), n_values=cnt,
                              lo=lo, hi=hi, mean=mean))
        n_rows += int(r[3])
        n_values += cnt
    return Series(key=key, run_id=run_id, buckets=tuple(buckets), n_rows=n_rows,
                  n_values=n_values, n_nonfinite=n_nonfinite)


# ══ per-run views ════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class PassKCell:
    """One scoreboard cell. `n` and `estimator` travel with the value because §9 labels every cell
    with both, and because of the one rule this cell exists to enforce."""

    name: str
    metric: str
    split: str
    ablation: str
    value: float
    step: int
    n: int | None
    estimator: str
    k: int | None

    @property
    def is_naive(self) -> bool:
        """A naive `n = k` pass@k is not an estimator, and must not be allowed to look like one.

        Two independent ways to be naive, because either one alone is defeatable: the row can SAY
        `naive` (P7's `pass_at_k_naive` returns a labelled object precisely so this is recordable),
        or its `n` can equal its `k` whatever the label claims. At `n = k` the estimator returns 0
        or 1 per problem and carries no information about the sampling distribution, so a pass@32
        quoted from it reads as a measurement and is not one — that is SCMD's own variance argument,
        recorded at `[S14]`, and it is why the word "unbiased" is suppressed for this cell even
        though `chen2021codex` would allow it.
        """
        if self.estimator == NAIVE_ESTIMATOR:
            return True
        return self.k is not None and self.n is not None and self.n <= self.k

    @property
    def estimator_label(self) -> str:
        if self.is_naive:
            return f"naive, n = k = {self.k} — NOT an estimator"
        if self.estimator == PASSK_ESTIMATOR:
            return f"{PASSK_ESTIMATOR}, unbiased at n = {self.n}"
        return self.estimator or "estimator not recorded"


@dataclass(frozen=True)
class AblationRow:
    """One of §9's five, always rendered, present or not.

    `deps_removed` is first and is the only one with a pass/fail: if withholding the true
    dependencies does not collapse performance, the model is reciting mathlib and every other
    number on the page means nothing (R1, `[S17]` condition 1).
    """

    ablation: str
    value: float | None
    step: int | None
    headline: float | None
    ratio: float | None
    verdict: str                 # 'pass' | 'fail' | 'not measured'
    note: str


@dataclass(frozen=True)
class RiskRow:
    """§10's register with a live reading attached where one exists.

    `state` is one of `fires` / `clear` / `no data` / `no live instrument`. The fourth is not an
    apology — it is the same discipline `[S7b]`'s `test_every_stop_condition_names_a_live_instrument`
    imposes on `gates.toml`, moved to the surface people read: a risk with no instrument must say so,
    because an empty panel and a quiet risk look identical.
    """

    rid: str
    title: str
    instrument: str
    state: str
    detail: str
    value: float | None = None


@dataclass(frozen=True)
class RunView:
    """Everything one run page needs, gathered in one aggregate pass plus two clustered seeks."""

    run: RunRow
    latest: Latest
    series: Mapping[str, Series]
    n_steps: int
    heartbeat_age_s: float | None
    evals: Mapping[str, EvalPoint]
    passk: tuple[PassKCell, ...]
    ablations: tuple[AblationRow, ...]
    risks: tuple[RiskRow, ...]
    events: tuple[Mapping[str, Any], ...]
    preclip_verdict: str
    preclip_reason: str

    @property
    def last_step(self) -> StepRow | None:
        return self.latest.step


@dataclass(frozen=True)
class ComparisonPanel:
    """One of `compare.html`'s three panels: the same metric for both arms against a common x."""

    name: str                    # 'equal params' | 'equal FLOPs' | 'equal epochs'
    x_label: str
    caption: str
    arms: tuple[tuple[str, tuple[tuple[float, float], ...]], ...]   # (arm run_id, [(x, y)])


@dataclass(frozen=True)
class ComparisonView:
    """The R4 gate as it is presented. The rule comes out of the store's `comparison` table with its
    `declared_at`, so what the page shows is the PRE-REGISTERED rule and not a rule someone typed
    after seeing the curves."""

    name: str
    arm_a: str
    arm_b: str
    metric: str
    rule: Mapping[str, Any]
    rule_sha: str
    declared_at: str
    declared_git_sha: str
    verdict: str
    decided_at: str | None
    evidence: Mapping[str, Any]
    panels: tuple[ComparisonPanel, ...]
    params: Mapping[str, int]
    notes: tuple[str, ...]


# ══ the evidence manifest ════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class StageEvidence:
    """One committed `reports/<stage>-<module>-<name>.json`, with its status RE-DERIVED.

    `status_committed` is what the report says about itself. `status_derived` is what this module
    concludes from the report's own counts. `status` is the worse of the two, and it is a property
    rather than a field so that there is no assignment anywhere — including in a test — that can
    make it green.
    """

    stage: str
    module: str
    module_name: str
    title: str
    status_committed: str
    status_reasons: tuple[str, ...]
    totals: Mapping[str, int]
    by_tier: Mapping[str, Mapping[str, Any]]
    required_tiers: tuple[str, ...]
    tiers_executed: tuple[str, ...]
    hosts: tuple[str, ...]
    not_run: tuple[Mapping[str, Any], ...]
    measurements: tuple[Mapping[str, Any], ...]
    required_measurements: tuple[str, ...]
    gaps: tuple[Mapping[str, Any], ...]
    evidence_id: str
    path: str
    runs: tuple[Mapping[str, Any], ...]

    @property
    def status_derived(self) -> str:
        """The status this report's own numbers imply, computed here rather than trusted.

        Deliberately a subset of `tools/scoreboard.py:compute_status` — it cannot see the raw
        session log, so it does not re-check attestations — and deliberately never MILDER than the
        committed string, because `status` is combined by `worst_status`. A subset that can only
        move a badge downwards is safe; one that could move it upwards would be a second authority.
        """
        if self.totals.get("failed", 0) or self.totals.get("xpassed", 0) \
                or self.totals.get("errors", 0):
            return RED
        if any(m.get("verdict") == "fail" for m in self.measurements):
            return RED
        missing_tiers = set(self.required_tiers) - set(self.tiers_executed)
        got = {m.get("key") for m in self.measurements}
        missing_measurements = [k for k in self.required_measurements if k not in got]
        if missing_tiers or missing_measurements:
            return INCOMPLETE
        return GREEN

    @property
    def status(self) -> str:
        return worst_status(self.status_committed, self.status_derived)

    @property
    def derivation_disagrees(self) -> bool:
        """True when the committed string and the re-derivation differ. Rendered, never hidden: a
        disagreement means the committed report was produced by a different rule than this one, and
        the reader should know which number they are looking at."""
        return self.status_committed != self.status_derived

    @property
    def skipped_needs_lean(self) -> int:
        """`not_run` entries for the `lean` tier. NOT a pass, and not a skip either — the tier
        contract's whole point is that these are a third state, and a modules page that folded them
        into the green count would reintroduce at the presentation layer exactly the failure
        `conftest.py` exists to prevent."""
        return sum(1 for nr in self.not_run if nr.get("tier") == "lean")

    @property
    def not_run_by_tier(self) -> Mapping[str, int]:
        out: dict[str, int] = {}
        for nr in self.not_run:
            out[str(nr.get("tier", "?"))] = out.get(str(nr.get("tier", "?")), 0) + 1
        return dict(sorted(out.items()))


@dataclass(frozen=True)
class Manifest:
    """Every committed report, with the project-level status derived from them.

    There is no constructor argument for the badge. `status` is the worst stage status, so a single
    INCOMPLETE report makes a project-level green unreachable — which is `[S13]`'s
    `do_not_proceed_if` expressed as a data structure rather than as a test.
    """

    stages: tuple[StageEvidence, ...]
    reports_dir: str

    @property
    def status(self) -> str:
        return worst_status(*(s.status for s in self.stages)) if self.stages else INCOMPLETE

    @property
    def counts(self) -> Mapping[str, int]:
        out = {GREEN: 0, INCOMPLETE: 0, RED: 0}
        for s in self.stages:
            out[s.status] = out.get(s.status, 0) + 1
        return out


def load_manifest(reports_dir: Path | str | None = None) -> Manifest:
    """Read `reports/*.json` — the committed evidence — and derive each stage's status.

    Sorted by stage so the page is byte-stable: `Path.glob` returns directory order, which differs
    between filesystems and between two checkouts of the same commit.
    """
    root = Path(reports_dir) if reports_dir is not None else repo_root() / "reports"
    stages: list[StageEvidence] = []
    if root.is_dir():
        for path in sorted(root.glob("S*-*.json")):
            try:
                d = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue                     # an unreadable report is not evidence; it is not fatal
            tests = d.get("tests", {})
            gate = d.get("gate", {})
            runs = tuple(d.get("provenance", {}).get("runs", []))
            executed: set[str] = set()
            for r in runs:
                executed |= set(r.get("tiers_executed", []))
            required = tuple(gate.get("required_tiers", []))
            if "all" in required:
                required = ("unit", "cpu", "lean", "gpu", "gpu24", "measure")
            stages.append(StageEvidence(
                stage=str(d.get("stage", path.stem)), module=str(d.get("module", "?")),
                module_name=str(d.get("module_name", "?")), title=str(d.get("title", "")),
                status_committed=str(d.get("status", RED)),
                status_reasons=tuple(d.get("status_reasons", [])),
                totals=dict(tests.get("totals", {})), by_tier=dict(tests.get("by_tier", {})),
                required_tiers=required, tiers_executed=tuple(sorted(executed)),
                hosts=tuple(sorted({str(r.get("host", "?")) for r in runs})),
                not_run=tuple(tests.get("not_run", [])),
                measurements=tuple(d.get("measurements", [])),
                required_measurements=tuple(gate.get("required_measurements", [])),
                gaps=tuple(d.get("gaps", [])), evidence_id=str(d.get("evidence_id", "")),
                path=path.name, runs=runs))
    stages.sort(key=lambda s: (stage_sort_key(s.stage), s.module))
    return Manifest(stages=tuple(stages), reports_dir=str(root))


# ══ gates ════════════════════════════════════════════════════════════════════════════════════════
def load_gates(path: Path | str | None = None) -> Mapping[str, Any]:
    """`config/gates.toml`, read rather than copied.

    Every reference line on every chart comes from here, so re-pinning a threshold moves the
    dashboard in the same commit that moves the gate. A constant transcribed into this module would
    be a second copy of a pre-registered number, and the first thing a second copy does is go stale
    — `[S9]`'s four throughput pins moved on 2026-08-03 and a transcribed 135.7 ms would still be
    drawn beside a 341.9 ms run.
    """
    p = Path(path) if path is not None else repo_root() / "config" / "gates.toml"
    with p.open("rb") as fh:
        return tomllib.load(fh)


def thresholds(gates: Mapping[str, Any], stage: str) -> Mapping[str, Any]:
    return dict((gates.get(stage) or {}).get("thresholds", {}))


# ══ the view ═════════════════════════════════════════════════════════════════════════════════════
class StoreView:
    """A read-only view of one metric store plus the committed evidence beside it.

    Constructed with an explicit `now` in every non-live path. That is not a testing convenience: a
    frozen report whose "heartbeat 42 s ago" was read from the wall clock would differ in every
    re-render, `scoreboard.py verify` would diff on noise, and the byte-stability gate would be
    unsatisfiable for any page showing an age. So `now` defaults to the store's OWN latest
    timestamp, and the live server is the only caller that passes the clock.
    """

    def __init__(self, db_path: Path | str, *, runs_root: Path | str,
                 journal_path: Path | str | None = None,
                 reports_dir: Path | str | None = None,
                 gates_path: Path | str | None = None,
                 now: float | None = None, n_buckets: int = N_BUCKETS) -> None:
        self.db_path = Path(db_path)
        self.n_buckets = max(1, int(n_buckets))
        if not self.db_path.exists():
            # `mode=ro` on a missing file raises `unable to open database file`, which reads as a
            # permissions problem. Say the true thing instead: the trainer has not started yet.
            raise FileNotFoundError(
                f"no metric store at {self.db_path}. It is created by the first run that logs a "
                "step (`scmd.train`), and this module never creates one — a dashboard that can "
                "write can corrupt a run.")
        self.store = MetricStore(self.db_path, runs_root=runs_root, journal_path=journal_path,
                                 readonly=True)
        self.conn = _connect_readonly(self.db_path)
        self.manifest = load_manifest(reports_dir)
        self.gates = load_gates(gates_path)
        self._now = now

    @classmethod
    def for_host(cls, cfg: HostConfig, **kw: Any) -> StoreView:
        """The same two paths the trainer writes to, resolved through `scmd.common.paths` alone —
        the S12 rule: two callers deriving the same locations is how a dashboard ends up reading a
        different database than the one being written."""
        return cls(cfg.metrics_db, runs_root=cfg.runs_root, **kw)

    def close(self) -> None:
        self.conn.close()
        self.store.close()

    def __enter__(self) -> StoreView:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    # ── time ─────────────────────────────────────────────────────────────────────────────────────
    def now(self) -> float | None:
        """The instant every age on the page is measured against.

        With no override this is the newest timestamp the STORE contains, so a frozen report says
        "heartbeat 30 s before the last thing that happened" rather than "…before whenever this was
        rendered" — the first is a fact about the run, the second is a fact about the render, and
        only the first can be committed.
        """
        if self._now is not None:
            return self._now
        stamps: list[float] = []
        for r in self.store.runs():
            for s in (r.heartbeat_at, r.finished_at, r.created_at):
                if s:
                    try:
                        stamps.append(utc_epoch(s))
                    except (ValueError, KeyError):
                        continue
        return max(stamps) if stamps else None

    # ── registry ─────────────────────────────────────────────────────────────────────────────────
    def runs(self) -> tuple[RunRow, ...]:
        """Newest first, ties broken by `run_id` so two renders of one store cannot differ."""
        return tuple(sorted(self.store.runs(), key=lambda r: (r.created_at, r.run_id),
                            reverse=True))

    def heartbeat_age_s(self, run_id: str) -> float | None:
        now = self.now()
        row = self.store.run(run_id)
        if row is None or row.heartbeat_at is None or now is None:
            return None
        return now - utc_epoch(row.heartbeat_at)

    def leases(self) -> tuple[Mapping[str, Any], ...]:
        return tuple(dict(r) for r in
                     self.conn.execute("SELECT * FROM lease ORDER BY gpu_key"))

    # ── series ───────────────────────────────────────────────────────────────────────────────────
    def step_range(self, run_id: str) -> tuple[int, int] | None:
        """`(min step, max step)`, as TWO queries — which is 300× faster than asking for both.

        SQLite's min/max optimisation applies to a statement with exactly ONE aggregate: it answers
        it with an index seek. `SELECT MIN(step), MAX(step) ...` has two, so the optimisation does
        not apply and the same question becomes a full scan — 0.316 s against 0.000 s over 3M rows
        [m, laptop]. There is no row count here for the same reason: `COUNT(*)` is a scan whatever
        else is in the statement, and the count is already implied by the buckets below.
        """
        lo = self.conn.execute("SELECT MIN(step) FROM step_metric WHERE run_id=?",
                               (run_id,)).fetchone()[0]
        if lo is None:
            return None
        hi = self.conn.execute("SELECT MAX(step) FROM step_metric WHERE run_id=?",
                               (run_id,)).fetchone()[0]
        return int(lo), int(hi)

    def series_pack(self, run_id: str,
                    columns: Sequence[str] = SERIES_COLUMNS) -> dict[str, Series]:
        """Every drawn column of one run, reduced to bands in ONE pass over its rows.

        One pass and not one per column: the table is `WITHOUT ROWID` clustered on `(run_id, step)`,
        so the scan is sequential, and the marginal cost of a column is its four aggregate steps
        rather than another traversal. The obvious loop — one query per column — costs fifteen
        scans, and at 3M rows that is the difference between seconds and a minute.

        The bucket key is `(step - lo) / width` on the STEP value, not on the row index, so a run
        with a gap — 0…99 then 5000…5099, which is what a crash and a resume leave behind —
        produces empty buckets that simply do not appear in the result. The chart then draws a break
        rather than a straight line across the missing hour, and the fact that nothing was recorded
        there stays visible.
        """
        rng = self.step_range(run_id)
        if rng is None:
            return {c: Series(key=c, run_id=run_id, buckets=(), n_rows=0, n_values=0,
                              n_nonfinite=0) for c in columns}
        lo, hi = rng
        width = max(1, (hi - lo + 1 + self.n_buckets - 1) // self.n_buckets)
        rows = self._aggregate(run_id, columns, lo=lo, hi=hi, width=width)
        return {c: _bucket_rows(rows, c, run_id, idx=i) for i, c in enumerate(columns)}

    def _aggregate(self, run_id: str, columns: Sequence[str], *, lo: int, hi: int,
                   width: int) -> list[sqlite3.Row]:
        """The reduction, split across threads when — and only when — one run is very long.

        The split is by BUCKET INDEX, so the ranges are disjoint and aligned to bucket boundaries
        and the concatenated result is byte-for-byte what the single-threaded query returns. That
        matters more than the speed: `[S13].byte_stable` would be unsatisfiable if a worker count
        that depends on `cpu_count()` could change the output.

        Each worker opens its OWN read-only connection, because a `sqlite3.Connection` may only be
        used in the thread that created it, and `sqlite3` releases the GIL for the duration of a
        statement — which is what makes the scan actually parallel rather than merely concurrent.
        """
        n_buckets = (hi - lo) // width + 1
        # The STEP SPAN, which is an upper bound on the row count and is deliberately not the count:
        # `COUNT(*)` is a full scan, and spending one to decide whether to parallelise the next one
        # would cost more than it saves. A run with a huge gap is over-estimated and takes the
        # parallel path for a handful of rows — wasteful, never wrong, since the split is exact.
        span = hi - lo + 1
        workers = 1
        if span >= PARALLEL_MIN_ROWS and n_buckets > 1:
            polite = max(1, (os.cpu_count() or 2) // 2)     # never more than half the machine
            workers = max(1, min(MAX_WORKERS, polite, n_buckets))
        aggs = ", ".join(f"MIN({c}), MAX({c}), SUM({c}), COUNT({c})" for c in columns)
        sql = (f"SELECT (step - {lo}) / {width} AS b, MIN(step), MAX(step), COUNT(*), {aggs} "
               "FROM step_metric WHERE run_id=? AND step>=? AND step<=? GROUP BY b ORDER BY b")

        def chunk(k: int) -> tuple[int, int]:
            b0 = n_buckets * k // workers
            b1 = n_buckets * (k + 1) // workers
            return lo + b0 * width, lo + b1 * width - 1

        if workers == 1:
            return self.conn.execute(sql, (run_id, lo, hi)).fetchall()

        def run(k: int) -> list[sqlite3.Row]:
            c0, c1 = chunk(k)
            conn = _connect_readonly(self.db_path)
            try:
                return conn.execute(sql, (run_id, c0, min(c1, hi))).fetchall()
            finally:
                conn.close()

        with ThreadPoolExecutor(max_workers=workers) as ex:
            parts = list(ex.map(run, range(workers)))
        return [r for part in parts for r in part]

    def column_extremes(self, run_id: str, column: str) -> tuple[float | None, float | None, int]:
        """`MIN`/`MAX`/`COUNT` straight from SQL, for the envelope test to compare the drawn band
        against. Not used by any page — its whole purpose is to be a second opinion."""
        r = self.conn.execute(
            f"SELECT MIN({column}), MAX({column}), COUNT({column}) FROM step_metric "
            "WHERE run_id=?", (run_id,)).fetchone()
        return (None if r[0] is None else float(r[0]),
                None if r[1] is None else float(r[1]), int(r[2] or 0))

    # ── evals ────────────────────────────────────────────────────────────────────────────────────
    def passk_cells(self, run_id: str) -> tuple[PassKCell, ...]:
        """§9's scoreboard: pass@k × split × ablation, latest value of each, labelled with `n`."""
        cells: list[PassKCell] = []
        for name, pt in sorted(self.store.latest_evals(run_id).items()):
            if not pt.key.is_passk:
                continue
            k: int | None = None
            tail = pt.key.metric.split("@", 1)[1] if "@" in pt.key.metric else ""
            if tail.isdigit():
                k = int(tail)
            cells.append(PassKCell(name=name, metric=pt.key.metric, split=pt.key.split,
                                   ablation=pt.key.ablation, value=float(pt.value), step=pt.step,
                                   n=pt.n, estimator=pt.estimator, k=k))
        return tuple(cells)

    def ablation_rows(self, run_id: str, *, split: str = "file",
                      metric: str = "pass@1") -> tuple[AblationRow, ...]:
        """§9's five, as a FIXED table with `deps_removed` first.

        Fixed because an ablation that produced no row must render as a missing row rather than as
        an absent one: "we did not run it" and "it is fine" are the two readings of a blank line,
        and only one of them is compatible with R1 being the gate's first condition.
        """
        evals = self.store.latest_evals(run_id)
        t = thresholds(self.gates, "S17")
        ratio_max = float(t.get("deps_removed_ratio_max", 0.20))
        abs_max = float(t.get("deps_removed_abs_pp_max", 5.0))

        def value_of(ab: str) -> EvalPoint | None:
            return evals.get(f"{metric}/{split}/{ab}")

        head = value_of("headline")
        rows: list[AblationRow] = []
        for ab in ("deps_removed", *[a for a in ABLATIONS if a != "deps_removed"]):
            pt = value_of(ab)
            v = None if pt is None else float(pt.value)
            hv = None if head is None else float(head.value)
            ratio = (v / hv) if (v is not None and hv) else None
            verdict, note = "not measured", f"no `{metric}/{split}/{ab}` row in the store"
            if ab == "deps_removed" and v is not None and hv is not None:
                pp = (v - 0.0) * 100.0
                ok = (ratio is not None and ratio <= ratio_max) and pp <= abs_max
                verdict = "pass" if ok else "fail"
                note = (f"R1, `[S17]` condition 1: {v:.4f} against a headline {hv:.4f} is "
                        f"{'' if ratio is None else f'{ratio:.3f}'} × — the bar is ≤ {ratio_max} × "
                        f"AND ≤ {abs_max} pp absolute. A model that keeps scoring without its "
                        "dependencies is reciting mathlib, and every other number here is then "
                        "about recall rather than about proving.")
            elif v is not None:
                verdict = "reported"
                note = f"§9 diagnostic, no pass/fail: {v:.4f}" + (
                    f" ({ratio:.3f} × headline)" if ratio is not None else "")
            rows.append(AblationRow(ablation=ab, value=v, step=None if pt is None else pt.step,
                                    headline=hv, ratio=ratio, verdict=verdict, note=note))
        return tuple(rows)

    # ── risks ────────────────────────────────────────────────────────────────────────────────────
    def risk_rows(self, run_id: str, series: Mapping[str, Series],
                  evals: Mapping[str, EvalPoint]) -> tuple[RiskRow, ...]:
        """§10's register, with a live reading wherever an instrument exists in this store.

        The rows with no instrument are rendered too, saying which measurement would populate them.
        A risk register that shows only the risks it can measure is a register that reads as "eight
        risks, all clear" when four of them were never looked at.
        """
        s16 = thresholds(self.gates, "S16")
        s9 = thresholds(self.gates, "S9")
        rows: list[RiskRow] = []

        def add(rid: str, title: str, instrument: str, state: str, detail: str,
                value: float | None = None) -> None:
            rows.append(RiskRow(rid=rid, title=title, instrument=instrument, state=state,
                                detail=detail, value=value))

        no_run_yet = "populated by the eval harness (M7); no row in this store yet"
        add("R1", "Memorisation, not assembly", "pass@1/*/deps_removed vs headline (`[S17]`)",
            *self._ablation_state(run_id))
        add("R2", "Distractors trivially separable", "premise precision vs pass@1 (§9)",
            *self._eval_state(evals, "premise_precision", no_run_yet))
        add("R3", "`BASE` not load-bearing", "pointer usage — `ptr_frac_pred` (§5.3)",
            *self._r9_state(series, s9, r3=True))
        add("R4", "Diffusion loses to matched AR", "`compare.html` — the pre-registered rule",
            *self._r4_state())
        add("R5", "Order collapse to left-to-right", "AFP and Kendall's τ-b (`zhong2026parallelism`)",
            *self._r5_state(evals))
        add("R6", "Long-proof tail excluded", "proofs above Ly = 384 — measured at S4 (0.69% [m])",
            "no live instrument", "a corpus property, fixed at S4; not a per-run reading")
        add("R7", "Source-level ≠ kernel-level sufficiency", "`#print axioms` in the verifier (M1)",
            "no live instrument", "S3's verifier checks it per proof; not a training-time series")
        add("R8", "Length-driven diffusion instability",
            f"`grad_norm_preclip` sustained > {s16.get('r8_sustained_ratio_max', 5.0)} × baseline",
            *self._r8_state(series, s16))
        add("R9", "Pointer/vocab logit competition", "`ptr_frac_pred` against `ptr_frac_gold`",
            *self._r9_state(series, s9))
        add("R10", "`<pad>`/`<eos>` early termination",
            " or ".join(f"`{m}`" for m in R10_METRICS),
            *self._r10_state(evals))
        add("R11", "Cheap AR→diffusion adaptation outcompetes from-scratch", "strategic, not measured",
            "no live instrument", "`wu2025fastdllmv2` converts an AR model with ~1B tokens; R4 does "
            "not cover it, and no number in this store bears on it")
        add("R12", "Substrate cannot express universe-polymorphic gold proofs",
            "GAP-M2-008 — `hyp_gold_elab_frac` (S7b)", "fires",
            "MEASURED 2026-08-02 and FIRED: 0.0721 gold re-elaboration against a 0.95 bar, universe "
            "class 0.6633 against 0.01. The fork is the maintainer's; it gates the finetuning "
            "corpus, not this run")
        add("R13", "`paraphrase` invalidates the gold label", "`paraphrase.label_valid_frac`",
            "no live instrument", "`paraphrase.py` is deliberately unwritten until the substrate is "
            "re-decided")
        add("R14", "Paraphrase supply is selection-biased and thin",
            "citation-weighted certificate coverage (S7b)", "no live instrument",
            "2,253 certified pairs plus 5,814 `arg_swap` survivors; a corpus property")
        add("R15", "A slot's premise is not nameable in the verification scope",
            "`slot_closure.per_example` (S7c)", "fires",
            "MEASURED 2026-08-02 [m, node1]: per-example usability 2.4e-13 minted / 7.9e-10 "
            "hypothesis at K = 64 against a pre-registered 0.99. The scope decision precedes the "
            "substrate fork")
        return tuple(rows)

    def _ablation_state(self, run_id: str) -> tuple[str, str, float | None]:
        rows = [r for r in self.ablation_rows(run_id) if r.ablation == "deps_removed"]
        if not rows or rows[0].value is None:
            return "no data", "no `pass@1/file/deps_removed` row yet", None
        r = rows[0]
        return ("fires" if r.verdict == "fail" else "clear"), r.note, r.value

    def _r4_state(self) -> tuple[str, str, float | None]:
        comps = self.store.comparisons()
        if not comps:
            return "no data", "no comparison declared — `compare.html` is empty until one is", None
        verdicts = sorted({str(c["verdict"]) for c in comps})
        state = "fires" if "b_wins" in verdicts else (
            "clear" if verdicts == ["a_wins"] else "no data")
        named = ", ".join(f"{c['name']} = {c['verdict']}" for c in comps)
        return state, f"declared comparisons: {named}", None

    def _eval_state(self, evals: Mapping[str, EvalPoint], prefix: str,
                    absent: str) -> tuple[str, str, float | None]:
        hits = {k: v for k, v in evals.items() if k.split("/")[0] == prefix}
        if not hits:
            return "no data", absent, None
        k = sorted(hits)[0]
        return "clear", f"{k} = {hits[k].value:.4f} at step {hits[k].step}", float(hits[k].value)

    def _r5_state(self, evals: Mapping[str, EvalPoint]) -> tuple[str, str, float | None]:
        afp = evals.get("afp")
        tau = evals.get("tau_b") or evals.get("tau")
        if afp is None and tau is None:
            return "no data", f"waiting on {' and '.join(R5_METRICS)} from the eval harness", None
        parts = []
        fires = False
        if afp is not None:
            parts.append(f"AFP = {afp.value:.3f}")
            fires = fires or afp.value < 1.05
        if tau is not None:
            parts.append(f"τ-b = {tau.value:.3f}")
            fires = fires or tau.value > 0.95
        return ("fires" if fires else "clear",
                ", ".join(parts) + " — order collapse is AFP ≈ 1 with τ ≈ 1",
                None if afp is None else float(afp.value))

    def r8_baseline(self, series: Mapping[str, Series]) -> tuple[float | None, float | None, float,
                                                                 str]:
        """`(baseline, worst bucket maximum, ratio_max, window)` for R8.

        Factored out of the risk row because the CHART draws the same band: if the line on the
        grad-norm chart and the number in the risk table came from two computations, a reader would
        have no way to tell which one the kill criterion is actually read from.

        The baseline is the MEDIAN of post-warm-up bucket means — a mean would be dragged upward by
        the very spikes it is supposed to be a baseline for — and the numerator is the worst bucket
        MAXIMUM rather than a mean, because R8's signature is a spike train and a ratio of two
        smoothed series reports 1.0 straight through an instability.

        **THAT NUMERATOR IS A PEAK, AND `[S16]`'s CLAUSE SAYS "SUSTAINED".** The gate reads *"R8
        fires (SUSTAINED grad norm > 5x the post-warm-up baseline, `r8_sustained_ratio_max`)"* and
        this returns worst-MAX over median-MEAN, which a single clipped step is enough to set. The
        two have disagreed since before any run existed; `r8_sustained` measures the clause's own
        quantity beside it so the difference is visible rather than argued. Neither replaces the
        other — a peak ratio catches a spike train that a bucket mean smooths away, which is what
        the paragraph above is about, and the clause's threshold was written for the other one.
        """
        s16 = thresholds(self.gates, "S16")
        ratio_max = float(s16.get("r8_sustained_ratio_max", 5.0))
        settle = int(s16.get("grad_norm_settled_by_step", 5000))
        g = series.get("grad_norm_preclip")
        if g is None or g.is_empty:
            return None, None, ratio_max, "no data"
        window = f"past step {settle}"
        post = [b for b in g.buckets if b.x_lo >= settle and b.mean is not None]
        if not post:
            # A run shorter than `[S16]`'s settle step has no post-warm-up window at all. Using the
            # back half and SAYING so is the honest option: reporting "past step 5000" for a
            # 500-step run would attach `[S16]`'s meaning to a number that does not have it, and
            # reporting nothing would leave a smoke run's most-watched chart without its band.
            usable = [b for b in g.buckets if b.mean is not None]
            post = usable[len(usable) // 2:]
            window = (f"back half of a run shorter than `grad_norm_settled_by_step` {settle}"
                      if post else "no data")
        if not post:
            return None, None, ratio_max, "no data"
        means = sorted(b.mean for b in post if b.mean is not None)
        baseline = means[len(means) // 2]
        peak = max((b.hi for b in post if b.hi is not None), default=None)
        return (baseline if baseline and baseline > 0 else None), peak, ratio_max, window

    def r8_sustained(self, series: Mapping[str, Series]) -> dict[str, Any]:
        """The quantity `[S16]`'s `do_not_proceed_if` actually names: SUSTAINED over baseline.

        Report-only, and deliberately not a second definition of the gated row. `r8_baseline`'s
        numerator is the worst bucket MAXIMUM, so one clipped step sets it; this one is the worst
        bucket MEAN, plus a count of how many buckets sustain above the threshold at all — which is
        the part that cannot be produced by a spike, however large.

        Measured over S16's three smoke arms **[m]** node1, and the pair is why both are reported:
        SCMD @ 3e-4 reads peak **189.50** against sustained **3.55** with **0 of 547** buckets
        sustained above 5x, while SCMD @ 6e-4 reads 41943 against **429.31** with **19 of 547**. So
        the sustained measure is not merely the smaller number — it separates an arm whose spikes
        are isolated and clipped from one that is genuinely unstable, and the isolated-spike arm is
        the one the pilot runs.
        """
        baseline, peak, ratio_max, window = self.r8_baseline(series)
        out: dict[str, Any] = {"baseline": baseline, "peak": peak, "ratio_max": ratio_max,
                               "window": window, "sustained": None, "ratio": None,
                               "n_buckets": 0, "n_sustained": 0}
        g = series.get("grad_norm_preclip")
        if baseline is None or g is None or g.is_empty:
            return out
        settle = int(thresholds(self.gates, "S16").get("grad_norm_settled_by_step", 5000))
        post = [b for b in g.buckets if b.x_lo >= settle and b.mean is not None]
        if not post:                        # the same back-half fallback `r8_baseline` describes
            usable = [b for b in g.buckets if b.mean is not None]
            post = usable[len(usable) // 2:]
        if not post:
            return out
        worst = max(b.mean for b in post if b.mean is not None)
        out["sustained"] = worst
        out["ratio"] = worst / baseline
        out["n_buckets"] = len(post)
        out["n_sustained"] = sum(1 for b in post
                                 if b.mean is not None and b.mean > ratio_max * baseline)
        return out

    def _r8_state(self, series: Mapping[str, Series],
                  s16: Mapping[str, Any]) -> tuple[str, str, float | None]:
        """R8 as a number: the worst post-warm-up bucket maximum over the post-warm-up baseline."""
        g = series.get("grad_norm_preclip")
        if g is None or g.is_empty:
            return "no data", "no `grad_norm_preclip` rows yet", None
        baseline, peak, ratio_max, window = self.r8_baseline(series)
        if baseline is None or peak is None:
            return "no data", "no positive post-warm-up baseline to compare against", None
        ratio = peak / baseline
        state = "fires" if ratio > ratio_max else "clear"
        return (state,
                f"baseline (median bucket mean, {window}) {baseline:.4f}, worst bucket maximum "
                f"{peak:.4f} — ratio {ratio:.2f} against `r8_sustained_ratio_max` {ratio_max}",
                ratio)

    def _r9_state(self, series: Mapping[str, Series], s9: Mapping[str, Any],
                  *, r3: bool = False) -> tuple[str, str, float | None]:
        p = series.get("ptr_frac_pred")
        if p is None or p.is_empty:
            return "no data", "no `ptr_frac_pred` rows yet", None
        last = p.last
        gold = series.get("ptr_frac_gold")
        g = None if gold is None else gold.last
        lo = float(s9.get("r9_init_ptr_argmax_lo", 2e-4))
        hi = float(s9.get("r9_init_ptr_argmax_hi", 0.30))
        if last is None:
            return "no data", "every `ptr_frac_pred` bucket is empty", None
        if r3:
            state = "fires" if last < lo else "clear"
            return (state, f"pointer emission {last:.4f}; `BASE` is not load-bearing if this "
                           f"collapses to ~0 (below {lo})", last)
        if g is not None and g > 0:
            rel = last / g
            state = "fires" if (rel < R9_REL_LO or rel > R9_REL_HI) else "clear"
            return (state, f"predicted {last:.4f} against gold {g:.4f} — {rel:.2f} ×. R9's named "
                           "failures are collapse to ~0 and to ~100%, so the band is a factor of "
                           "five either side of the gold rate", last)
        state = "fires" if (last < lo or last > hi) else "clear"
        return (state, f"predicted {last:.4f} against `[S9]`'s init band [{lo}, {hi}] — no "
                       "`ptr_frac_gold` in this store to compare against", last)

    def _r10_state(self, evals: Mapping[str, EvalPoint]) -> tuple[str, str, float | None]:
        hits = {m: evals[m] for m in R10_METRICS if m in evals}
        if not hits:
            return ("no data",
                    "the panel exists and names its instrument: M7 writes "
                    + " and ".join(f"`{m}`" for m in R10_METRICS)
                    + ". Nothing in this store bears on `<pad>` early termination yet", None)
        parts = ", ".join(f"{k} = {v.value:.4f}" for k, v in sorted(hits.items()))
        mean_len = hits.get("proof_len_mean")
        fires = mean_len is not None and mean_len.value < 8.0
        return ("fires" if fires else "clear",
                parts + " — collapse toward short outputs is the signature (`nie2025llada`)",
                None if mean_len is None else float(mean_len.value))

    # ── the run page ─────────────────────────────────────────────────────────────────────────────
    def run_view(self, run_id: str) -> RunView:
        row = self.store.run(run_id)
        if row is None:
            raise KeyError(f"run {run_id!r} is not in {self.db_path}")
        # `now()` is None only for a store with no registered runs, and this line is past the point
        # where one was found — the `or 0.0` is for the type checker, not for a reachable case.
        now = self.now() or 0.0
        latest = self.store.latest(run_id, now=now)
        series = self.series_pack(run_id)
        evals = self.store.latest_evals(run_id)
        audit = self.store.grad_norm_is_preclip(run_id)
        return RunView(
            run=row, latest=latest, series=series,
            n_steps=sum(b.n_rows for b in series["loss"].buckets) if series.get("loss") else 0,
            heartbeat_age_s=self.heartbeat_age_s(run_id), evals=evals,
            passk=self.passk_cells(run_id), ablations=self.ablation_rows(run_id),
            risks=self.risk_rows(run_id, series, evals),
            events=tuple(self.store.events(run_id))[-20:],
            preclip_verdict=audit.verdict, preclip_reason=audit.reason)

    # ── compare ──────────────────────────────────────────────────────────────────────────────────
    def comparison_views(self) -> tuple[ComparisonView, ...]:
        return tuple(self._comparison_view(c) for c in self.store.comparisons())

    def _comparison_view(self, c: Mapping[str, Any]) -> ComparisonView:
        """The three panels, all in **token presentations** rather than in steps.

        Steps are the wrong x-axis for §9's comparison and it is not a matter of taste: the two arms
        have different sequence geometries, so one step is not one unit of data for both. C2's whole
        claim is about how many times the model has been shown the corpus, which is
        `Σ tokens`, and a step-indexed chart would let the arm with the larger batch look faster at
        having seen less.
        """
        arms = (str(c["arm_a"]), str(c["arm_b"]))
        metric = str(c["metric"])
        rows = {a: self.store.run(a) for a in arms}
        params = {a: (rows[a].n_params if rows[a] is not None else 0) for a in arms}
        cum = {a: self._cumulative_tokens(a) for a in arms}
        pts = {a: self.store.eval_points(a, metric) for a in arms}

        def panel(name: str, x_label: str, caption: str,
                  x_of: Callable[[str, int], float]) -> ComparisonPanel:
            series: list[tuple[str, tuple[tuple[float, float], ...]]] = []
            for a in arms:
                xy = tuple((float(x_of(a, p.step)), float(p.value)) for p in pts[a]
                           if math.isfinite(p.value))
                series.append((a, xy))
            return ComparisonPanel(name=name, x_label=x_label, caption=caption,
                                   arms=tuple(series))

        def tokens_at(a: str, step: int) -> float:
            return cum[a](step)

        def flops_at(a: str, step: int) -> float:
            # 6ND: the standard forward+backward count, `chowdhery2022palm`'s numerator in the form
            # everyone quotes it. Derived [d] and labelled as such on the panel, because nothing in
            # the store records a FLOP count and inventing one silently would be worse than saying
            # which arithmetic produced the axis.
            return 6.0 * max(1, params.get(a, 0)) * cum[a](step)

        def epochs_at(a: str, step: int) -> float:
            r = self.conn.execute(
                "SELECT epoch FROM step_metric WHERE run_id=? AND step<=? ORDER BY step DESC "
                "LIMIT 1", (a, int(step))).fetchone()
            return float(r[0]) if r is not None else 0.0

        mismatch: list[str] = []
        if len({p for p in params.values() if p}) > 1:
            mismatch.append(
                f"the two arms do not have matched parameter counts ({params}) — §9's comparison is "
                "an argument about identity, and a mismatch here weakens every panel below it")
        mismatch.append(
            "A PASS here is a pass against the WEAKER of the two available tests: §9's baseline is "
            "fixed-order AR, and `du2026a3` argues an any-order arm would make the gate genuinely "
            "decisive (`xue2025anyorder`: the AR/MDM comparison is architecturally confounded).")
        vram_bound = float(thresholds(self.gates, "S9").get("pilot_peak_vram_gb_max", 0.0) or 0.0)
        if vram_bound > 24.0:
            # A pin ABOVE the card's own capacity is the honest record of §2.3's "VRAM — not
            # binding" being false at `Lp = 80`. The consequence belongs on this page rather than in
            # a commit message: the arms cannot co-reside, so they run sequentially, so wall clock
            # is not comparable between them — which is a second reason the x-axis is token
            # presentations rather than time or steps.
            mismatch.append(
                f"The two arms did NOT run concurrently: `[S9].pilot_peak_vram_gb_max` is "
                f"{vram_bound:g} GB against node1's 24 GB card, so the pilot and its matched AR arm "
                "do not co-reside and the comparison is sequential (~4.8 days for both). Wall-clock "
                "differences between the arms therefore measure the schedule, not the model.")
        return ComparisonView(
            name=str(c["name"]), arm_a=arms[0], arm_b=arms[1], metric=metric,
            rule=json.loads(c.get("rule_json") or "{}"), rule_sha=str(c.get("rule_sha", "")),
            declared_at=str(c.get("declared_at", "")),
            declared_git_sha=str(c.get("declared_git_sha", "")),
            verdict=str(c.get("verdict", "undecided")), decided_at=c.get("decided_at"),
            evidence=json.loads(c.get("evidence_json") or "{}"),
            panels=(
                panel("equal params", "token presentations",
                      "Both arms at matched parameter count; x is Σ tokens presented, not steps.",
                      tokens_at),
                panel("equal FLOPs", "model FLOPs [d] = 6 · N · Σ tokens",
                      "Derived [d], not stored: 6ND forward+backward, N from each run's registered "
                      "`n_params`.", flops_at),
                panel("equal epochs", "epochs",
                      "The C2 axis: how many times each arm has been shown the corpus.", epochs_at),
            ),
            params=params, notes=tuple(mismatch))

    def _cumulative_tokens(self, run_id: str) -> Callable[[int], float]:
        """A step → cumulative-tokens lookup built from ONE bucketed pass.

        Exact at every bucket boundary and linear inside a bucket. The alternative — one
        `SUM(tokens) WHERE step <= s` per eval point — is a full prefix scan per point, which on a
        3M-row run is the render budget spent several times over on an axis label.
        """
        pack = self.series_pack(run_id, (TOKENS_COLUMN,))
        buckets = pack[TOKENS_COLUMN].buckets
        cum: list[tuple[int, int, float, float]] = []     # x_lo, x_hi, start_total, bucket_total
        running = 0.0
        for b in buckets:
            total = (b.mean or 0.0) * b.n_values
            cum.append((b.x_lo, b.x_hi, running, total))
            running += total

        def at(step: int) -> float:
            out = 0.0
            for x_lo, x_hi, start, total in cum:
                if step < x_lo:
                    break
                if step > x_hi:
                    out = start + total
                    continue
                span = max(1, x_hi - x_lo + 1)
                return start + total * (step - x_lo + 1) / span
            return out

        return at

    # ── modules and env ──────────────────────────────────────────────────────────────────────────
    def modules(self) -> tuple[StageEvidence, ...]:
        return self.manifest.stages

    def env_records(self) -> tuple[Mapping[str, Any], ...]:
        """The attestation records, newest first, one per (stage, host).

        Rendered with the host attached to every count, which is the whole point: a module page
        showing 184 green ticks without saying they came from a host with no Lean is the failure the
        tier system exists to prevent, reintroduced at the presentation layer.
        """
        out: list[Mapping[str, Any]] = []
        for st in self.manifest.stages:
            for run in st.runs:
                out.append({"stage": st.stage, "module": st.module,
                            "host": run.get("host", "?"), "python": run.get("python", "?"),
                            "platform": run.get("platform", "?"),
                            "started_at": run.get("started_at", ""),
                            "tiers_executed": tuple(run.get("tiers_executed", [])),
                            "attestation": run.get("attestation", {})})
        out.sort(key=lambda r: (str(r["started_at"]), str(r["stage"])), reverse=True)
        return tuple(out)


__all__ = [
    "GREEN",
    "INCOMPLETE",
    "MFU_REFERENCE",
    "MFU_REFERENCE_NOTE",
    "N_BUCKETS",
    "R10_METRICS",
    "R5_METRICS",
    "RED",
    "MAX_WORKERS",
    "PARALLEL_MIN_ROWS",
    "SERIES_COLUMNS",
    "TOKENS_COLUMN",
    "T_COLUMNS",
    "AblationRow",
    "Bucket",
    "ComparisonPanel",
    "ComparisonView",
    "Manifest",
    "PassKCell",
    "RiskRow",
    "RunView",
    "Series",
    "StageEvidence",
    "StoreView",
    "load_gates",
    "load_manifest",
    "stage_sort_key",
    "thresholds",
    "worst_status",
]

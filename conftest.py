"""The tier contract, capability attestation, and the raw evidence log.

THE ONE IDEA IN THIS FILE
────────────────────────
A commit in this repo claims things like "these assertions were executed against real Lean at
commit 0cc6026". A `skip` turns that claim into a lie that *reads as a truth* — the suite is green,
the report says green, and nothing ran. So the usual pytest idiom

    @pytest.mark.skipif(not shutil.which("repl"), reason="no REPL")

is exactly wrong here. It makes the suite green on a machine that can test nothing, and green is
what gets committed.

The replacement is an asymmetry:

  * A tier NOT in `$SCMD_TIERS` is DESELECTED at collection. It does not appear as a skip, it does
    not appear as a pass, and the report records `not_run(tier-not-selected)`.
  * A tier IN `$SCMD_TIERS` whose dependency is MISSING is a session ERROR. Non-zero exit, and no
    report can be emitted at all.

Three states, always: `pass` / `fail` / `not_run(reason, fault_domain)`. A not-run test is never a
pass, and it is never invisible.

    SCMD_TIERS=unit,cpu               # fast inner loop (the default)
    SCMD_TIERS=unit,cpu,lean          # a host with the pinned REPL and built mathlib
    SCMD_TIERS=unit,cpu,lean,gpu      # laptop, full
    SCMD_TIERS=all                    # node1 gate run: everything, including `measure`

ATTESTATION — WHY DECLARING A TIER IS NOT EVIDENCE IT RAN
────────────────────────────────────────────────────────
`$SCMD_TIERS=lean` is a string anyone can type. So each selected tier must produce something only
the real dependency can: a 12-20 s `import Mathlib` wall-clock plus a real elaborator goal string; a
measured bf16 matmul TFLOPS that distinguishes node1's desktop 4090 from this laptop's part; the
sha256 of every fixture actually opened. `tools/scoreboard.py verify` checks these against the raw
session log, so you cannot hand-write an attestation and have it accepted.
"""

from __future__ import annotations

import json
import functools
import os
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Final

import pytest

_REPO: Final[Path] = Path(__file__).resolve().parent
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

# ══ tiers ════════════════════════════════════════════════════════════════════════════════════════
#: marker name -> tier name. An unmarked test is `unit` by construction, so the fast tier is the
#: default and a new test has to opt *out* of being fast.
MARKER_TIER: Final[dict[str, str]] = {
    "cpu_int": "cpu",
    "lean": "lean",
    "gpu": "gpu",
    "gpu24": "gpu24",
    "measure": "measure",
}
ALL_TIERS: Final[tuple[str, ...]] = ("unit", "cpu", "lean", "gpu", "gpu24", "measure")
#: Free VRAM below which a `needs_accelerator` test is skipped rather than left to OOM inside
#: Inductor. Only consulted when `nvidia-smi` is unavailable — the primary instrument is the
#: foreign-process list, which needs no CUDA context. Deliberately generous: the failure this
#: guards is a card that is FULL (24,058 of 24,564 MiB), not one that is merely busy.
_MIN_FREE_BYTES: Final[int] = 1_500_000_000
DEFAULT_TIERS: Final[tuple[str, ...]] = ("unit", "cpu")

#: Budgets are contracts, not aspirations: a `unit` test that takes 3 s is a bug in the test. The
#: session-end check names the offender rather than just failing.
TIER_BUDGET_S: Final[dict[str, float]] = {
    "unit": 90.0,
    "cpu": 300.0,
    "lean": 720.0,
    "gpu": 480.0,
    "gpu24": 480.0,
    "measure": float("inf"),
}

_RAW_DIR: Final[Path] = _REPO / "reports" / "_raw"


def selected_tiers() -> tuple[str, ...]:
    raw = os.environ.get("SCMD_TIERS", ",".join(DEFAULT_TIERS)).strip()
    if raw in ("all", "*"):
        return ALL_TIERS
    tiers = tuple(t.strip() for t in raw.split(",") if t.strip())
    unknown = [t for t in tiers if t not in ALL_TIERS]
    if unknown:
        raise pytest.UsageError(
            f"unknown tier(s) in SCMD_TIERS: {unknown}. Known: {list(ALL_TIERS)} (or 'all')."
        )
    if "unit" not in tiers:
        # The fast tier is where every load-bearing claim has its cheapest representative. Running
        # a suite without it produces a report that attests the expensive tiers while saying nothing
        # about the invariants they depend on.
        tiers = ("unit", *tiers)
    return tiers


def item_tier(item: pytest.Item) -> str:
    """The most demanding tier this test needs. `gpu24` outranks `gpu`, `measure` outranks all."""
    found = [MARKER_TIER[m.name] for m in item.iter_markers() if m.name in MARKER_TIER]
    if not found:
        return "unit"
    return max(found, key=ALL_TIERS.index)


# ══ session state ════════════════════════════════════════════════════════════════════════════════
class _Session:
    """Everything the report generator needs, accumulated during the run."""

    def __init__(self) -> None:
        self.started: float = time.time()
        self.tiers: tuple[str, ...] = ()
        self.attestation: dict[str, Any] = {}
        self.results: list[dict[str, Any]] = []
        self.not_run: list[dict[str, Any]] = []
        self.tier_seconds: dict[str, float] = dict.fromkeys(ALL_TIERS, 0.0)
        self.tier_executed: set[str] = set()
        self.fixture_shas: dict[str, str] = {}
        self.artifact_shas: dict[str, str] = {}

    def note_fixture(self, path: Path) -> None:
        """Record the sha256 of a fixture a test actually opened — the `cpu` tier's attestation.

        Called by the `fixture_sha` helper. A hand-edited fixture changes the attestation, so
        "the expectations were tweaked until it passed" is visible in the report.
        """
        from scmd.common.ids import sha256_file
        rel = str(path.resolve().relative_to(_REPO)) if path.is_relative_to(_REPO) else str(path)
        self.fixture_shas.setdefault(rel, sha256_file(path))

    def note_artifact(self, path: Path) -> None:
        """Record the sha256 of a `$data_root` artifact a `measure` test read — that tier's
        attestation (WR-30: the `cpu` tier's `note_fixture` pattern applied to corpus artifacts).

        The `measure` figures are derived from files that live OUTSIDE the repo tree, so without
        this the evidence chain records their provenance only as an authored `[host]` marker in a
        source string. With it, "this figure was produced from these bytes on this host" is
        checkable rather than stated.
        """
        from scmd.common.ids import sha256_file
        self.artifact_shas.setdefault(str(path), sha256_file(Path(path)))


_S: Final[_Session] = _Session()


# ══ dependency probes — a SELECTED tier must be genuinely available ══════════════════════════════
def _gpu24_idle_guard(tiers: tuple[str, ...]) -> list[list[str]] | None:
    """WR-62: a selected `gpu24` tier must OWN the card — a card someone else is using is a
    missing dependency, and a missing dependency in a selected tier is a session ERROR.

    Observed, not reasoned: `make report-S9` emitted RED with 3 spurious failures while an
    `s9-gate` pass shared the card, and the identical suite on a verified-idle card was clean
    (evidence `b14d2d537e3fab72`). The silent half is worse — `model.pilot_step_ms` carries a
    ±25% tolerance, so a 20% contention penalty lands inside it and is committed as an `[m]`
    row with nothing to distinguish it. So this is not a skip and not a warning: it refuses,
    naming the foreign processes, exactly as `_probe_gpu` refuses a missing CUDA.

    The check is `gpu_probes.foreign_compute_apps()` — the same guard the probe suite already
    has — and it runs BEFORE `_probe_gpu`, so the attestation matmul never lands on a card a
    multi-day run owns. `SCMD_ALLOW_SHARED_GPU=1` is the deliberate override (the shape of
    `gpu_probes.py --allow-shared`): the session proceeds and the foreign list is recorded in
    the attestation, so a shared-card run is *marked* rather than indistinguishable —
    `test_gpu_kb.py`'s rule that a draw with no `foreign_compute_apps` key is un-attested by
    construction, applied to the tier that emits committed evidence.

    Returns the rows to record beside the GPU attestation, or None when `gpu24` is not
    selected — in that case nothing is imported and nothing is probed, so a laptop or
    CPU-only unit run never pays for (or crashes on) `nvidia-smi`.
    """
    if "gpu24" not in tiers:
        return None
    from tools.measure.gpu_probes import foreign_compute_apps
    try:
        foreign = foreign_compute_apps()
    except (OSError, subprocess.SubprocessError) as exc:
        raise pytest.UsageError(
            f"tier 'gpu24' is selected but the idle check itself failed ({exc}). A gpu24 "
            "report must attest that nothing else held the card; a check that cannot run is a "
            "missing dependency, not a pass."
        ) from exc
    if foreign and os.environ.get("SCMD_ALLOW_SHARED_GPU") != "1":
        apps = "; ".join(f"pid {pid} {name} ({mem} MiB)" for pid, mem, name in foreign)
        raise pytest.UsageError(
            f"tier 'gpu24' is selected but the card is not idle: {apps}. A report emitted now "
            "would carry contaminated throughput/VRAM rows (WR-62 — observed: 3 spurious "
            "failures on a contended card, 0 idle, same code, and a contention penalty inside a "
            "row's tolerance commits silently). Wait for the card, or set "
            "SCMD_ALLOW_SHARED_GPU=1 to proceed with the foreign list recorded in the "
            "attestation."
        )
    return [list(t) for t in foreign]


@functools.cache
def accelerator_contention() -> str:
    """`""` when a test may touch the accelerator, else WHY it may not. WR-62, one tier down.

    `_gpu24_idle_guard` above already decided this question for `gpu24`: a card someone else is
    using is a missing dependency, and it refuses rather than skipping because a contention penalty
    inside a row's tolerance commits silently. But it returns early unless `gpu24` is selected, and
    the same contention lands on the UNIT tier through a different door — `torch.compile` and
    `flex_attention` initialise the accelerator even for CPU tensors, so when the card is full the
    compile raises `AcceleratorError: CUDA error: out of memory` and nine unit tests FAIL.

    Observed 2026-09-21: `sched-ep50` (a queued 50-epoch arm) held 24,058 of 24,564 MiB and those
    nine failed on node1 while all 76 tests in the same files passed on an idle card. That is the
    same defect WR-62 names — `make report-S9` emitting RED with 3 spurious failures on a shared
    card — arriving in a tier whose contract does NOT include owning the GPU.

    So the unit tier SKIPS rather than refusing, and that difference is the point. `gpu24` exists
    to attest throughput on a card it owns, so a shared card invalidates its reason to run.
    `unit` asserts value equality between two kernels, which is true whoever else is on the card;
    what it cannot do is run at all. A skip is counted and printed by pytest and lands in the
    report's `not_run` column, so this is marked rather than silent — the property
    `SCMD_ALLOW_SHARED_GPU` exists to preserve, honoured here exactly as `_gpu24_idle_guard`
    honours it.

    THE SIGNAL IS FREE MEMORY, NOT THE MERE EXISTENCE OF A FOREIGN PROCESS, and the first draft of
    this function had it the other way round. `_gpu24_idle_guard` refuses on ANY foreign process,
    which is right for a tier that must OWN the card to make a throughput claim. Applied to the
    unit tier it over-skips: run on the laptop's idle card (531 MiB of 16,376 used) it skipped all
    eight collected tests because `xdg-desktop-portal-gnome` held 8 MiB. Any machine with a desktop
    session has compositor helpers on the GPU, so "is anyone else here" is the wrong question and
    "can I allocate" is the right one. Caught by running the control on idle hardware rather than
    reasoning about it.

    Cheap and non-perturbing, in `_gpu24_idle_guard`'s own order: `nvidia-smi` first, so probing
    never itself allocates on a card another run owns, and only if that instrument is unavailable
    does it ask torch (which must create a context to answer). The foreign-process list is consulted
    ONLY to explain a refusal already decided on memory — naming `pid 4168754 (24,058 MiB)` is what
    turns a skip into a diagnosis. Cached, so a run pays once and a CPU-only box pays nothing.
    """
    if os.environ.get("SCMD_ALLOW_SHARED_GPU") == "1":
        return ""
    try:
        import torch
    except ImportError:
        return ""
    if not torch.cuda.is_available():
        # No accelerator at all is a DIFFERENT condition, and not this guard's business: these
        # tests already guard on `flex_attention_available()` and run their CPU path. Changing
        # that here would silently stop exercising the CPU kernel on every CPU-only box.
        return ""
    free = _free_vram_bytes()
    if free is None or free >= _MIN_FREE_BYTES:
        return ""
    who = ""
    try:
        from tools.measure.gpu_probes import foreign_compute_apps
        foreign = foreign_compute_apps()
        if foreign:
            who = " — " + "; ".join(f"pid {pid} {name} ({mem} MiB)" for pid, mem, name in foreign)
    except (ImportError, OSError, subprocess.SubprocessError):
        pass
    return f"only {free / 1e9:.2f} GB of VRAM free, under the {_MIN_FREE_BYTES / 1e9:.2f} GB a compile needs{who}"


def _free_vram_bytes() -> int | None:
    """Free VRAM, by `nvidia-smi` if it answers and by torch otherwise. `None` when neither can."""
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total",
             "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20)
        first = out.stdout.strip().splitlines()[0]
        used_mib, total_mib = (int(x.strip()) for x in first.split(","))
        return (total_mib - used_mib) * 1024 * 1024
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        pass
    try:
        import torch
        return int(torch.cuda.mem_get_info()[0])
    except Exception:                                        # noqa: BLE001 - unknown is not zero
        return None


def _probe_gpu(min_vram_gb: float) -> dict[str, Any]:
    try:
        import torch
    except ImportError as exc:
        raise pytest.UsageError(
            f"tier 'gpu' is selected but torch is not importable ({exc}). Deselect it "
            "(SCMD_TIERS=unit,cpu) rather than letting a GPU claim pass untested."
        ) from exc
    if not torch.cuda.is_available():
        raise pytest.UsageError(
            "tier 'gpu' is selected but torch.cuda.is_available() is False. This is an ERROR, not "
            "a skip: a report must never attest a GPU tier that had no GPU."
        )
    props = torch.cuda.get_device_properties(0)
    vram_gb = props.total_memory / 1e9
    if vram_gb + 0.5 < min_vram_gb:
        raise pytest.UsageError(
            f"tier 'gpu24' needs >= {min_vram_gb} GB VRAM, found {vram_gb:.1f} GB on "
            f"{props.name}. node1's desktop 4090 has 24 GB; this looks like the laptop part. "
            "Throughput and peak-VRAM claims are node1-only by design."
        )
    # The attestation that cannot be typed in: a measured matmul rate. node1's desktop 4090 lands
    # near 151 TFLOPS at 4096^2 (§2.1 [m] 161.4 at 8192^2); the laptop part and CPU are far off.
    a = torch.randn(4096, 4096, device="cuda", dtype=torch.bfloat16)
    b = torch.randn(4096, 4096, device="cuda", dtype=torch.bfloat16)
    for _ in range(3):
        a @ b
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    iters = 20
    for _ in range(iters):
        a @ b
    torch.cuda.synchronize()
    dt = (time.perf_counter() - t0) / iters
    tflops = (2 * 4096 ** 3) / dt / 1e12
    del a, b
    torch.cuda.empty_cache()
    return {
        "device_name": props.name,
        "vram_gb": round(vram_gb, 2),
        "capability": f"{props.major}.{props.minor}",
        "torch": torch.__version__,
        "torch_cuda": torch.version.cuda,
        "matmul_tflops_4096_bf16": round(tflops, 1),
    }


def _probe_lean() -> dict[str, Any]:
    """Start a real REPL, pay the mathlib import, and read back an elaborator goal.

    This is the attestation that is hardest to forge: you cannot produce a ~14 s import and a real
    goal string without a real elaborator.
    """
    from scmd.common.paths import load_host_config, validate

    cfg = load_host_config()
    validate(cfg, require_lean=True, require_data=False)

    try:
        from scmd.lean.repl import ReplSession, LeanPaths, repl_revision
    except ImportError as exc:
        raise pytest.UsageError(
            f"tier 'lean' is selected but scmd.lean.repl is not implemented yet ({exc}). "
            "This is stage S1. Run with SCMD_TIERS=unit,cpu until then."
        ) from exc

    paths = LeanPaths.from_host(cfg)
    rev = repl_revision(paths)
    t0 = time.perf_counter()
    with ReplSession(paths) as s:
        imp = s.import_mathlib()
        import_wall_s = time.perf_counter() - t0
        if not imp.ok or imp.env is None:
            raise pytest.UsageError(f"tier 'lean': `import Mathlib` failed: {imp.error or imp.messages}")
        canary = s.run("theorem _scmd_canary (x : Real) : 0 <= |x| := by sorry")
        goal = (canary.sorries[0].get("goal", "") if canary.sorries else "")
    return {
        "repl_rev": rev,
        "repl_commit_expected": cfg.lean.repl_commit,
        "mathlib_rev": cfg.lean.mathlib_rev,
        "import_wall_s": round(import_wall_s, 2),
        "canary_goal": goal,
    }


# ══ pytest hooks ═════════════════════════════════════════════════════════════════════════════════
def pytest_configure(config: pytest.Config) -> None:
    for marker, tier in MARKER_TIER.items():
        config.addinivalue_line(
            "markers",
            f"{marker}: tier '{tier}' — see conftest.py for what this tier requires",
        )
    config.addinivalue_line("markers", "gap(id): links an xfail to a GAP id from the plan")
    config.addinivalue_line(
        "markers",
        "needs_accelerator: touches the accelerator (torch.compile / flex_attention initialise "
        "CUDA even for CPU tensors), so it is SKIPPED when another process holds the card — "
        "see conftest.accelerator_contention")


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Skip a `needs_accelerator` test when the card is not ours, and record that it happened."""
    if not any(item.iter_markers("needs_accelerator")):
        return
    why = accelerator_contention()
    if why:
        _S.attestation.setdefault("accelerator_contention", {"reason": why, "skipped": []})
        _S.attestation["accelerator_contention"]["skipped"].append(item.nodeid)
        pytest.skip(f"accelerator contended — {why}. Set SCMD_ALLOW_SHARED_GPU=1 to run anyway.")


def pytest_sessionstart(session: pytest.Session) -> None:
    _S.tiers = selected_tiers()
    _S.attestation["host"] = {
        "hostname": socket.gethostname(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "tiers_declared": list(_S.tiers),
    }
    # Probe every selected tier UP FRONT, so a missing dependency fails in the first second rather
    # than after twenty minutes of unit tests.
    if "gpu" in _S.tiers or "gpu24" in _S.tiers:
        # WR-62: idle first, matmul second — the attestation's warm-up must not perturb a card
        # another run owns, and a busy card must refuse before anything touches CUDA.
        foreign = _gpu24_idle_guard(_S.tiers)
        _S.attestation["gpu"] = _probe_gpu(24.0 if "gpu24" in _S.tiers else 8.0)
        if foreign is not None:
            _S.attestation["gpu"]["foreign_compute_apps"] = foreign
    if "lean" in _S.tiers:
        _S.attestation["lean"] = _probe_lean()


def pytest_collection_modifyitems(config: pytest.Config,
                                  items: list[pytest.Item]) -> None:
    keep: list[pytest.Item] = []
    dropped: list[pytest.Item] = []
    for it in items:
        tier = item_tier(it)
        if tier in _S.tiers:
            keep.append(it)
        else:
            dropped.append(it)
            _S.not_run.append({
                "nodeid": it.nodeid,
                "tier": tier,
                "reason_code": "tier-not-selected",
                "fault_domain": "policy",
            })
    if dropped:
        # Deselected, not skipped. `--co -q` then shows only what will actually run, and the report
        # records the rest as `not_run` with a policy fault domain.
        config.hook.pytest_deselected(items=dropped)
        items[:] = keep


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        tier = item_tier(item)
        _S.tier_seconds[tier] = _S.tier_seconds.get(tier, 0.0) + rep.duration
        if rep.when == "call":
            _S.tier_executed.add(tier)
        gap = None
        for m in item.iter_markers("xfail"):
            reason = str(m.kwargs.get("reason", ""))
            if "GAP-" in reason:
                gap = reason.split("GAP-", 1)[1].split(":")[0]
                gap = f"GAP-{gap}"
        _S.results.append({
            "nodeid": item.nodeid,
            "tier": tier,
            "when": rep.when,
            "outcome": rep.outcome,
            "duration_s": round(rep.duration, 4),
            "xfail": bool(getattr(rep, "wasxfail", False)) or rep.outcome == "xfailed",
            "gap_id": gap,
            "longrepr": (str(rep.longrepr)[:2000] if rep.failed else None),
        })


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if _S.fixture_shas:
        _S.attestation["cpu"] = {"fixture_sha256": dict(sorted(_S.fixture_shas.items()))}
    if "measure" in _S.tier_executed or _S.artifact_shas:
        # Written whenever the tier ran, even with nothing recorded: an empty map is what lets
        # `scoreboard.py` refuse a measure run that read artifacts without attesting them, instead
        # of an absent key reading as "nothing to check" (REPORT_SCHEMA >= 2 enforces it).
        _S.attestation["measure"] = {
            "host": socket.gethostname(),
            "artifact_sha256": dict(sorted(_S.artifact_shas.items())),
        }

    over: list[str] = []
    for tier, spent in _S.tier_seconds.items():
        budget = TIER_BUDGET_S.get(tier, float("inf"))
        if spent > budget:
            over.append(f"{tier}: {spent:.1f}s > {budget:.0f}s budget")

    from scmd.common import ids
    payload = {
        "report_schema": 1,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(_S.started)),
        "duration_s": round(time.time() - _S.started, 2),
        "exitstatus": int(exitstatus),
        "git_sha": ids.git_sha(_REPO),
        "git_dirty": ids.git_dirty(_REPO),
        "pytest_argv": list(sys.argv[1:]),
        "tiers_declared": list(_S.tiers),
        "tiers_executed": sorted(_S.tier_executed, key=ALL_TIERS.index),
        "attestation": _S.attestation,
        "tier_seconds": {k: round(v, 3) for k, v in _S.tier_seconds.items() if v},
        "budget_violations": over,
        "results": _S.results,
        "not_run": _S.not_run,
    }
    _RAW_DIR.mkdir(parents=True, exist_ok=True)
    run_key = f"{payload['started_at'].replace(':', '')}-{socket.gethostname()}"
    (_RAW_DIR / f"{run_key}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if over:
        # Loud, and it names the offender. Tier budgets exist so the fast loop stays fast; a silent
        # 30 s creep in the unit tier is how a suite stops being run before every commit.
        tw = session.config.get_terminal_writer()
        tw.line("")
        tw.line("TIER BUDGET EXCEEDED:", red=True, bold=True)
        for line in over:
            tw.line(f"  {line}", red=True)
        slow = sorted((r for r in _S.results if r["when"] == "call"),
                      key=lambda r: -r["duration_s"])[:5]
        for r in slow:
            tw.line(f"    {r['duration_s']:7.2f}s  [{r['tier']}] {r['nodeid']}")


# ══ shared fixtures ══════════════════════════════════════════════════════════════════════════════
@pytest.fixture(scope="session")
def repo() -> Path:
    return _REPO


@pytest.fixture(scope="session")
def host_cfg():
    """The resolved host config. Session-scoped: reading it per test would be pure overhead."""
    from scmd.common.paths import load_host_config
    return load_host_config()


@pytest.fixture(scope="session")
def gates() -> dict[str, Any]:
    """`config/gates.toml`, so a test asserts the PRE-REGISTERED threshold, not an inline literal.

    This is the anti-p-hacking mechanism: a threshold lives in a committed file, and moving one
    requires a commit whose message states the reason.
    """
    import tomllib
    with (_REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)


@pytest.fixture
def fixture_sha():
    """`fixture_sha(path)` -> sha256, recording it in the `cpu` tier's attestation.

    Any test that reads a committed fixture should obtain it through here, so the report can prove
    which bytes the assertions actually ran against.
    """
    def _get(path: str | Path) -> str:
        p = Path(path)
        if not p.is_absolute():
            p = _REPO / p
        _S.note_fixture(p)
        return _S.fixture_shas[
            str(p.resolve().relative_to(_REPO)) if p.is_relative_to(_REPO) else str(p)
        ]
    return _get


@pytest.fixture(scope="session")
def artifact_sha():
    """`artifact_sha(path)` -> sha256, recording it in the `measure` tier's attestation (WR-30).

    Any `measure` test that reads a `$data_root` artifact should obtain its hash through here, so
    the report can prove which corpus bytes its figures were derived from — the `fixture_sha`
    pattern applied to data artifacts. Session-scoped so the module-scoped artifact fixtures the
    measure tests share can call it.
    """
    def _get(path: str | Path) -> str:
        p = Path(path)
        _S.note_artifact(p)
        return _S.artifact_shas[str(p)]
    return _get


@pytest.fixture(scope="session")
def attestation() -> dict[str, Any]:
    return _S.attestation


@pytest.fixture(scope="session")
def lean_session(host_cfg):
    """ONE REPL session for the whole `lean` tier.

    `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
    its 12-minute budget, so the session is shared and tests must not leave declarations behind —
    `scmd.lean` derives a child environment per check, and `test_int_lean_repl.py` asserts that
    hermeticity explicitly.
    """
    from scmd.lean.repl import LeanPaths, ReplSession
    paths = LeanPaths.from_host(host_cfg)
    with ReplSession(paths) as s:
        r = s.import_mathlib()
        assert r.ok and r.env is not None, f"import Mathlib failed: {r.error}"
        yield s


@pytest.fixture(scope="session")
def git_available() -> bool:
    try:
        return subprocess.run(["git", "--version"], capture_output=True,
                              timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

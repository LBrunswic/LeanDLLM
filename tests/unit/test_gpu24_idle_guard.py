"""WR-62: the `gpu24` tier refuses a card it does not own.

THE INCIDENT THIS PINS
──────────────────────
A `make report-S9` started while an `s9-gate` measurement pass shared the card emitted a committed
report — RED, 3 spurious failures — and the identical suite on a verified-idle card was clean
(WORK_REVIEW WR-62, evidence `b14d2d537e3fab72`). The worse half is silent: a contention penalty
inside `model.pilot_step_ms`'s ±25% tolerance commits as a clean `[m]` row. So the tier contract's
own asymmetry applies: a selected tier whose dependency is missing is a SESSION ERROR, and a card
someone else is using is a missing dependency — not a skip, not a warning.

Everything here is mocked; no test in this module may probe a live GPU. The real check is
`tools.measure.gpu_probes.foreign_compute_apps()` (`nvidia-smi --query-compute-apps`), which the
probe suite already trusts, and these tests substitute it at the module attribute the guard
resolves at call time.
"""

from __future__ import annotations

import subprocess

import pytest

import conftest as _c
import tools.measure.gpu_probes as gp

FOREIGN = [("263801", "13512", "python -m scmd.train.cli fit")]


# ── the guard itself ─────────────────────────────────────────────────────────────────────────────

def test_a_selected_gpu24_tier_with_a_foreign_process_is_a_session_error(monkeypatch):
    """Refuse, and NAME the intruder — pid and process — so the operator knows what to wait for."""
    monkeypatch.delenv("SCMD_ALLOW_SHARED_GPU", raising=False)
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: list(FOREIGN))
    with pytest.raises(pytest.UsageError) as exc:
        _c._gpu24_idle_guard(("unit", "gpu24"))
    msg = str(exc.value)
    assert "263801" in msg, "the error must name the foreign pid"
    assert "scmd.train" in msg, "the error must name the foreign process"
    assert "WR-62" in msg, "the error must cite the finding that mandates it"


def test_a_selected_gpu24_tier_on_an_idle_card_proceeds_with_an_empty_attestation(monkeypatch):
    """An idle card returns [] — present, not absent: `test_gpu_kb.py`'s rule is that a draw with
    no `foreign_compute_apps` key is un-attested by construction, so 'nobody was there' and
    'nobody looked' must stay distinguishable."""
    monkeypatch.delenv("SCMD_ALLOW_SHARED_GPU", raising=False)
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: [])
    assert _c._gpu24_idle_guard(("unit", "gpu24")) == []


def test_an_unselected_gpu24_tier_never_probes(monkeypatch):
    """The guard must cost a laptop/CPU-only run nothing: no probe call, no nvidia-smi."""
    calls: list[int] = []
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: calls.append(1) or [])
    assert _c._gpu24_idle_guard(("unit", "cpu")) is None
    assert _c._gpu24_idle_guard(("unit", "cpu", "lean", "gpu")) is None, \
        "the laptop's `gpu` tier carries no committed throughput claim and must not pay either"
    assert calls == [], "foreign_compute_apps was probed for a tier that was not selected"


def test_the_override_is_explicit_and_records_rather_than_hides(monkeypatch):
    """SCMD_ALLOW_SHARED_GPU=1 is `gpu_probes.py --allow-shared`'s shape: proceed deliberately,
    with the foreign list returned so the attestation MARKS the run as shared."""
    monkeypatch.setenv("SCMD_ALLOW_SHARED_GPU", "1")
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: list(FOREIGN))
    assert _c._gpu24_idle_guard(("unit", "gpu24")) == [list(FOREIGN[0])]


def test_a_check_that_cannot_run_is_a_missing_dependency_not_a_pass(monkeypatch):
    """No nvidia-smi on a host claiming gpu24 is itself the evidence something is wrong."""
    def _boom() -> list:
        raise FileNotFoundError("nvidia-smi")
    monkeypatch.delenv("SCMD_ALLOW_SHARED_GPU", raising=False)
    monkeypatch.setattr(gp, "foreign_compute_apps", _boom)
    with pytest.raises(pytest.UsageError):
        _c._gpu24_idle_guard(("unit", "gpu24"))


def test_a_hung_nvidia_smi_is_a_session_error_too(monkeypatch):
    """`foreign_compute_apps` runs nvidia-smi with timeout=20; the expiry must not escape as an
    unhandled traceback in sessionstart."""
    def _hang() -> list:
        raise subprocess.TimeoutExpired(cmd=["nvidia-smi"], timeout=20)
    monkeypatch.delenv("SCMD_ALLOW_SHARED_GPU", raising=False)
    monkeypatch.setattr(gp, "foreign_compute_apps", _hang)
    with pytest.raises(pytest.UsageError):
        _c._gpu24_idle_guard(("unit", "gpu24"))


# ── the wiring — sessionstart must actually consult the guard ────────────────────────────────────
# These run `pytest_sessionstart` against a FRESH `_Session` (the `test_harness_report.py` idiom)
# with `_probe_gpu` stubbed, so nothing here touches CUDA or pollutes the live session's record.
# Deleting the guard call in `pytest_sessionstart` turns both red; the direct tests above cannot
# see that mutation, which is why these exist.

def _fresh_sessionstart(monkeypatch, tiers: str) -> "_c._Session":
    s = _c._Session()
    monkeypatch.setattr(_c, "_S", s)
    monkeypatch.setenv("SCMD_TIERS", tiers)
    return s


def test_sessionstart_refuses_a_contended_card_before_the_matmul(monkeypatch):
    _fresh_sessionstart(monkeypatch, "unit,gpu24")
    monkeypatch.delenv("SCMD_ALLOW_SHARED_GPU", raising=False)
    matmul_ran: list[int] = []
    monkeypatch.setattr(_c, "_probe_gpu", lambda min_vram_gb: matmul_ran.append(1) or {})
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: list(FOREIGN))
    with pytest.raises(pytest.UsageError) as exc:
        _c.pytest_sessionstart(session=None)
    assert "263801" in str(exc.value)
    assert matmul_ran == [], \
        "the refusal must fire BEFORE _probe_gpu's warm-up matmul lands on someone else's run"


def test_sessionstart_records_the_idle_attestation_beside_the_gpu_one(monkeypatch):
    s = _fresh_sessionstart(monkeypatch, "unit,gpu24")
    monkeypatch.delenv("SCMD_ALLOW_SHARED_GPU", raising=False)
    monkeypatch.setattr(_c, "_probe_gpu",
                        lambda min_vram_gb: {"device_name": "stub", "vram_gb": 25.28})
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: [])
    _c.pytest_sessionstart(session=None)
    assert s.attestation["gpu"]["foreign_compute_apps"] == [], \
        "an idle gpu24 session must still carry the key — absence means nobody looked"


def test_sessionstart_leaves_the_laptop_gpu_attestation_unchanged(monkeypatch):
    s = _fresh_sessionstart(monkeypatch, "unit,gpu")
    calls: list[int] = []
    monkeypatch.setattr(_c, "_probe_gpu", lambda min_vram_gb: {"device_name": "laptop"})
    monkeypatch.setattr(gp, "foreign_compute_apps", lambda: calls.append(1) or [])
    _c.pytest_sessionstart(session=None)
    assert calls == []
    assert "foreign_compute_apps" not in s.attestation["gpu"], \
        "a `gpu`-only session must not carry a key claiming an idle check that never ran"

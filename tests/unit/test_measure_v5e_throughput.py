"""`tools/measure/v5e_throughput.py` — the per-K throughput / VRAM probe, up to its first step.

The probe times the run's own step (`run._objective_for`, `loop.build_optimizer`) on the run's own
source; for that to be true of the AR arm, the model must be built the way `run.build_runner` builds
it — `causal=(spec.arm == "ar")`. Without it `ArObjective` refuses the bidirectional model at the
first optimizer step and the causal arm cannot be priced at all (WP-M V14-01). No card and no view:
the lease, the source and the card check are stood in for, and the build is intercepted at the call.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "measure" / "v5e_throughput.py"


class _Built(Exception):
    """`build` was reached; carries its arguments."""


def _tool():
    spec = importlib.util.spec_from_file_location("_v5e_throughput", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Source:
    universe = [0, 1, 2, 3]
    n_examples = 4

    def final_k(self, epoch: int, row: int) -> int:
        return 16


class _Lease:
    def acquire(self) -> None:
        pass

    def release(self) -> None:
        pass


def _build_args(monkeypatch, config: str) -> tuple[tuple, dict]:
    """Run the tool's `main` on `config` until it builds the model; return what `build` got."""
    import scmd.common.paths as paths
    import scmd.model.scmd as scmd_mod
    from scmd.train import run as R

    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(paths, "load_host_config", lambda *a, **k: SimpleNamespace(name="test"))
    monkeypatch.setattr(R.daemon_mod.GpuLease, "for_host", classmethod(lambda cls, *a, **k: _Lease()))
    monkeypatch.setattr(R.ShardSource, "from_host", classmethod(lambda cls, *a, **k: _Source()))

    def build(*a, **kw):
        raise _Built(a, kw)

    monkeypatch.setattr(scmd_mod, "build", build)
    with pytest.raises(_Built) as hit:
        _tool().main(["--config", str(REPO / "configs" / config), "--host", "test",
                      "--out", "unused.json"])
    return hit.value.args


def test_the_ar_arm_is_built_causal(monkeypatch):
    """V14-01: `ar40m-v6.toml` (run.arm = "ar") must be built causal, as the run path builds it, so
    the AR objective the probe times accepts the model; the diffusion arm stays bidirectional."""
    from scmd.model.objective import ArObjective, MdlmObjective, require_arm
    from scmd.model.scmd import build
    from scmd.train import run as R

    (tier,), kw = _build_args(monkeypatch, "ar40m-v6.toml")
    # absent means `build`'s own default, `causal=False` — the defect itself
    assert tier == "pilot_v6" and kw.get("causal", False) is True
    spec = R.RunSpec.load(REPO / "configs" / "ar40m-v6.toml", ())
    assert isinstance(R._objective_for(spec), ArObjective)
    # what the tool's step then meets: `ArObjective` admits the model built with those arguments
    # (the micro twin of the tier, so the check is cheap; the flag is the property, not the size)
    require_arm(build("micro_v6", **kw), causal=True, who="ArObjective")

    (tier,), kw = _build_args(monkeypatch, "pilot40m-v6-none.toml")
    assert tier == "pilot_v6" and kw.get("causal", False) is False
    spec = R.RunSpec.load(REPO / "configs" / "pilot40m-v6-none.toml", ())
    assert isinstance(R._objective_for(spec), MdlmObjective)

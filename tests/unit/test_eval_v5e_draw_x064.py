"""X-064 M0: `v5e-draw --targets-file` and the schedule knobs. Default-off is what keeps every
[S43f] draw bitwise; the subset keeps population order and refuses an unknown name."""
from __future__ import annotations

import argparse
from types import SimpleNamespace

import pytest

from scmd.eval import v5e_cli as C
from scmd.eval import v5e_population as P
from scmd.model.sample import SamplerConfig

NAMES = ["a.x", "b.y", "c.z", "d.w"]


def _src():
    return SimpleNamespace(shard=SimpleNamespace(manifest={"view": {"view_id": "V"}}))


@pytest.fixture
def fixture(monkeypatch):
    doc = {"final": True, "populations": {"test1000": {"view_id": "V", "names": NAMES,
                                                       "names_sha256": "s"}}}
    monkeypatch.setattr(P, "load_fixture", lambda p: doc)


def _args(**kw):
    base = dict(population="pop.json", dev_n=0, dev_seed=0, limit=0, targets_file="")
    base.update(kw)
    return argparse.Namespace(**base)


def test_no_targets_file_is_the_population(fixture):
    keys, info = C._keys(_args(), _src())
    assert keys == NAMES and "targets_file" not in info


def test_targets_file_keeps_population_order(fixture, tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("c.z\na.x\n\n")
    keys, info = C._keys(_args(targets_file=str(f)), _src())
    assert keys == ["a.x", "c.z"] and info["targets_file_n"] == 2


def test_targets_file_refuses_unknown_names(fixture, tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("a.x\nnope\n")
    with pytest.raises(SystemExit, match="not in the population"):
        C._keys(_args(targets_file=str(f)), _src())


def test_knob_defaults_are_sampler_defaults():
    """The CLI's knob defaults equal SamplerConfig's, so an unflagged job records no knob and
    builds the campaign's sampler."""
    from scmd.eval.cli import build_parser
    ns = build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o"])
    for k in ("max_take_per_step", "seq_prefix_frac", "seq_prefix_order", "schedule_domain"):
        assert getattr(ns, k) == getattr(SamplerConfig, k)

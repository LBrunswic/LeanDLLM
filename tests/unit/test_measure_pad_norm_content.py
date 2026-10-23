"""`tools/measure/pad_norm_content.py` — ruling R8's instrument (A2's `clip_norm` rescale), up to the
checkpoint load.

R8 reads `train.a2_clip_ratio_median` off this tool on an A0 trunk checkpoint, and an A0 trunk trains
on an `scmd-view/2` view. `a2_ratio_row` is held by `test_v6_gates_draft.py`; these hold `main()`:
that it reads a v6 view at all (WP-M V06-01), and that the ratio it reports is the ARM's — measured
at the config's micro-batch, because `len_bucket` sizes the canvas per micro-batch and the ratio is
a property of the canvas (WP-M V06-02). No view, no checkpoint and no card: the source is stopped at
the seam it is built through.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "measure" / "pad_norm_content.py"
CONFIG = REPO / "configs" / "pilot40m-v6-none.toml"


class _Reached(Exception):
    """The source seam was reached; carries what it was called with."""


def _tool():
    spec = importlib.util.spec_from_file_location("_pad_norm_content", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def host(tmp_path, monkeypatch):
    """A host whose shard root holds the config's shard as an `scmd-view/2` manifest and nothing else."""
    import scmd.common.paths as paths
    from scmd.train import v5e
    from scmd.train.run import RunSpec

    shard = RunSpec.load(CONFIG, ()).shard
    (tmp_path / "shards" / shard).mkdir(parents=True)
    (tmp_path / "shards" / shard / v5e.MANIFEST).write_text(
        '{"format": "%s"}' % v5e.VIEW_FORMAT, encoding="utf-8")
    cfg = SimpleNamespace(name="test", shard_root=tmp_path / "shards", data_root=tmp_path)
    monkeypatch.setattr(paths, "load_host_config", lambda *a, **k: cfg)
    return cfg


def _run(monkeypatch, *extra: str) -> None:
    monkeypatch.setattr(sys, "argv", ["pad_norm_content.py", "--run", "s-v6-a0-test", "--config",
                                      str(CONFIG), "--device", "cpu", "--n-steps", "1", *extra])
    _tool().main()


def test_pad_norm_content_builds_its_source_from_a_v6_view(host, monkeypatch):
    """V06-01: the tool built its source without `v5e_ok`, so `ShardSource.from_host` refused the
    v6 view with a RunError before any checkpoint was read. It must reach the v5e source."""
    from scmd.train.run import ShardSource

    def from_view_v5e(cls, cfg, spec, **kw):
        raise _Reached(spec.shard, kw)

    monkeypatch.setattr(ShardSource, "_from_view_v5e", classmethod(from_view_v5e))
    with pytest.raises(_Reached) as hit:
        _run(monkeypatch)
    shard, kw = hit.value.args
    assert shard == "corpus_v6_ml_view" and kw["device"] == "cpu"


@pytest.mark.parametrize("extra", [("--micro", "16", "--accum", "4"), ("--micro", "16"),
                                   ("--accum", "4")])
def test_pad_norm_content_refuses_a_micro_batch_other_than_the_configs(host, monkeypatch, extra):
    """V06-02: `D_base / D_content` is a property of the bucketed canvas, so a `--micro`/`--accum`
    other than the config's measures some other arm's ratio (the docstring's own `--micro 16
    --accum 4` read ~1.29x high on an 8 x 8 config). Refused before the source is built."""
    from scmd.train.run import ShardSource

    def from_host(cls, *a, **kw):
        raise _Reached(kw)

    monkeypatch.setattr(ShardSource, "from_host", classmethod(from_host))
    with pytest.raises(SystemExit) as hit:
        _run(monkeypatch, *extra)
    msg = str(hit.value)
    assert msg.startswith(f"{extra[0]} {extra[1]} is not the config's optim.")
    assert "= 8" in msg and "len_bucket" in msg


@pytest.mark.parametrize("extra", [(), ("--micro", "8", "--accum", "8")])
def test_pad_norm_content_accepts_the_configs_own_geometry(host, monkeypatch, extra):
    """The guard refuses a DIFFERENT geometry only: the default (0 = the config's) and the config's
    own values stated explicitly both reach the source."""
    from scmd.train.run import ShardSource

    def from_host(cls, *a, **kw):
        raise _Reached(kw)

    monkeypatch.setattr(ShardSource, "from_host", classmethod(from_host))
    with pytest.raises(_Reached):
        _run(monkeypatch, *extra)

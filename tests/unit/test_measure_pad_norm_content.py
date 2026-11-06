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
    from scmd.train.run import RunSpec
    assert shard == RunSpec.load(CONFIG, ()).shard and shard.startswith("corpus_v6") and kw["device"] == "cpu"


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


# ── `--write-config` (WP-P2, 2026-10-25): A2's config FROM the measurement (R8, X-086) ──────────────
A2_TIER = "pilot40m-v6-contentnorm"


def _epoch1_step() -> int:
    """A0's epoch-1 checkpoint step: one epoch of the view the config pins (`steps_per_epoch`)."""
    from scmd.train.run import RunSpec
    return RunSpec.load(CONFIG, ()).steps_per_epoch


def _record(**over) -> dict:
    """A synthetic measurement record in the shape `main()` writes (the keys `--write-config`
    reads), measured on A0's config at A0's geometry, at its epoch-1 checkpoint."""
    rec = {"run": "s50-a0-s1", "step": _epoch1_step(), "epoch": 1, "config": "configs/pilot40m-v6-none.toml",
           "host": "node1", "micro": 8, "accum": 8, "clip_norm": 1.0, "seed": 20261019,
           "wall_s": 12.0, "pad_weight": 0.1, "n_steps": 32, "n_steps_zero_content": 0,
           "tail_only_micro": 0, "median_ratio_d_base_over_d_content": 5.0371234567,
           "median_grad_norm_preclip": {"base": 0.8, "content": 4.03}, "per_step": [],
           "clip_norm_rescaled_by_median_ratio": 5.0371234567}
    rec.update(over)
    rec["gate_row"] = _tool().a2_ratio_row(rec)
    return rec


@pytest.fixture()
def tree(tmp_path):
    """A throwaway repo shape: every committed config copied (the include chain resolves) but A2's own,
    which `--write-config` writes — the shape before R8's record existed — the S50 draft copied, and an
    empty `config/measurements/`."""
    import shutil
    (tmp_path / "configs").mkdir()
    for p in (REPO / "configs").glob("*.toml"):
        if p.name == "pilot40m-v6-contentnorm.toml":   # the COMMITTED A2 (2026-11-06): the tree is pre-write
            continue
        shutil.copy(p, tmp_path / "configs" / p.name)
    (tmp_path / "doc").mkdir()
    shutil.copy(REPO / "doc" / "v6-gates-draft-2026-10-19.toml", tmp_path / "doc")
    return tmp_path


def _write(tree, rec: dict, *, force: bool = False, name: str = "rec.json"):
    import json
    src = tree / name
    src.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return _tool().write_config(src, repo=tree, force=force), src


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        out.update(_flat(v, f"{pre}{k}.") if isinstance(v, dict) else {f"{pre}{k}": v})
    return out


def test_write_config_writes_a2_as_a0_plus_three_keys_and_commits_the_record_beside_it(tree):
    """The written `configs/pilot40m-v6-contentnorm.toml` includes A0's config and sets exactly
    `run.tier`, `objective.pad_norm = "content"` and `optim.clip_norm = a2_clip_norm_base x the
    record's median ratio`; the record is copied BYTE FOR BYTE to `config/measurements/
    a2_clip_ratio.json`, and the header cites that path, its sha256 and the run/step measured."""
    import hashlib
    import tomllib
    from scmd.train.run import RunSpec

    rec = _record()
    (cfg_path, rec_path), src = _write(tree, rec)
    assert cfg_path == tree / "configs" / f"{A2_TIER}.toml"
    assert rec_path == tree / "config" / "measurements" / "a2_clip_ratio.json"
    assert rec_path.read_bytes() == src.read_bytes()
    text = cfg_path.read_text(encoding="utf-8")
    sha = hashlib.sha256(rec_path.read_bytes()).hexdigest()
    assert f"# a2-record: config/measurements/a2_clip_ratio.json sha256={sha} run=s50-a0-s1 step={_epoch1_step()}" in text
    body = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    assert body == ['include = "pilot40m-v6-none.toml"', "[run]", f'tier = "{A2_TIER}"', "[objective]",
                    'pad_norm = "content"', "[optim]", f"clip_norm = {1.0 * 5.0371234567!r}"]
    assert tomllib.loads(text)["optim"]["clip_norm"] == 1.0 * rec["median_ratio_d_base_over_d_content"]
    a0 = RunSpec.load(tree / "configs" / "pilot40m-v6-none.toml", ["seed=1"])
    a2 = RunSpec.load(cfg_path, ["seed=1"])
    x, y = _flat(a0.resolved), _flat(a2.resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == \
        ["objective.pad_norm", "optim.clip_norm", "run.tier"]
    assert (a2.tier, a2.pad_norm, a2.clip_norm) == (A2_TIER, "content", 5.0371234567)
    # and the committed-config check passes on what the writer wrote
    assert _tool().check_contentnorm_config(cfg_path, repo=tree)["clip_norm"] == 5.0371234567


@pytest.mark.parametrize("over, match", [
    ({"median_ratio_d_base_over_d_content": None}, "no median"),
    ({"micro": 16, "accum": 4}, "16 x 4"),
    ({"config": "configs/pilot40m-v6-a1.toml"}, "A0 trunk"),
    ({"clip_norm": 2.0}, "a2_clip_norm_base"),
    ({"pad_weight": 1.0}, "pad_weight"),
])
def test_write_config_refuses_a_record_that_is_not_r8s_measurement(tree, over, match):
    """R8: the ratio is A0's, at A0's geometry and pad weight, under A0's clip — another record
    is another arm's number, refused by name before anything is written."""
    with pytest.raises(SystemExit, match=match):
        _write(tree, _record(**over))
    assert not (tree / "configs" / f"{A2_TIER}.toml").exists()
    assert not (tree / "config" / "measurements").exists()


def test_write_config_refuses_to_overwrite_unless_forced(tree):
    _write(tree, _record())
    with pytest.raises(SystemExit, match="exists"):
        _write(tree, _record(median_ratio_d_base_over_d_content=6.0), name="rec2.json")
    (cfg, _rec), _ = _write(tree, _record(median_ratio_d_base_over_d_content=6.0), force=True, name="rec3.json")
    assert _tool().check_contentnorm_config(cfg, repo=tree)["clip_norm"] == 6.0


def test_the_contentnorm_check_refuses_a_hand_edited_clip_or_a_moved_record(tree):
    (cfg, rec), _ = _write(tree, _record())
    text = cfg.read_text(encoding="utf-8")
    cfg.write_text(text.replace("clip_norm = 5.0371234567", "clip_norm = 5.0"), encoding="utf-8")
    with pytest.raises(SystemExit, match="clip_norm"):
        _tool().check_contentnorm_config(cfg, repo=tree)
    cfg.write_text(text, encoding="utf-8")
    rec.write_text(rec.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="sha256"):
        _tool().check_contentnorm_config(cfg, repo=tree)


def test_write_config_through_the_cli(tree, monkeypatch, capsys):
    import json
    src = tree / "rec.json"
    src.write_text(json.dumps(_record()), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pad_norm_content.py", "--write-config", str(src),
                                      "--repo", str(tree)])
    assert _tool().main() == 0
    assert (tree / "configs" / f"{A2_TIER}.toml").is_file()


def test_every_committed_contentnorm_config_is_held_to_its_committed_record():
    """R8's guard on the REPO: any `configs/*-contentnorm.toml` cites a committed record whose
    sha256 matches, whose median ratio x `a2_clip_norm_base` IS its `clip_norm`, and whose
    resolved diff against A0 is exactly the three keys. None is committed until A0's first trunk
    checkpoint has been measured (the writer's own output is checked by the tests above)."""
    for path in sorted((REPO / "configs").glob("*-contentnorm.toml")):
        _tool().check_contentnorm_config(path, repo=REPO)

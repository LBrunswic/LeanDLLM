"""GAP-RUNS-018: `[S22].ambient_version_required` was pre-registered and read by nothing.

The row's whole job is to stop a multi-day GPU run from training on the wrong corpus, and a gate
that no code consults is a comment. These tests are what make it a refusal.

They also pin the two design choices the fix rests on, because both are the kind that quietly rot:
the answer comes from `LEGACY_CORPORA` rather than from the shard manifest (the manifest CANNOT
carry it without moving every published id), and an UNREGISTERED corpus is refused rather than
defaulted.
"""
from __future__ import annotations

import json
import types

import pytest

from scmd.data.build import LEGACY_CORPORA, ambient_version_of_corpus
from scmd.train.cli import PreflightError, check_ambient_version

V3 = "4495a6dfe922184d"
V2 = "9831f3a0501bc66a"


@pytest.fixture
def host(tmp_path):
    return types.SimpleNamespace(shard_root=tmp_path)


def _shard(host, name: str, corpus_id: str):
    d = host.shard_root / name
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps({"corpus_id": corpus_id, "n_examples": 1}),
                                     encoding="utf-8")
    return d


def test_the_frozen_corpus_v3_shard_passes_the_s22_precondition(host):
    _shard(host, "corpus_v3", V3)
    row = check_ambient_version(host, "corpus_v3", stage="S22")
    assert row["ambient_version"] == 2 and row["ambient_version_required"] == 2
    assert row["corpus_id"] == V3


def test_a_corpus_v2_shard_is_refused_by_the_stage_that_exists_to_train_on_v3(host):
    """`[S22].do_not_proceed_if`: a v2 run here "would silently duplicate the S17 arm instead of
    measuring the corpus". It is refused for the reason it is wrong — ambient version 1 — rather
    than by an id blacklist, so a future v2-era shard is caught too."""
    _shard(host, "corpus_v2", V2)
    with pytest.raises(PreflightError, match="ambient version 1"):
        check_ambient_version(host, "corpus_v2", stage="S22")


def test_an_unregistered_corpus_is_refused_rather_than_assumed(host):
    """The corpus_v3 PROBE (`ca4de482f8021bc3`) is the live example: same builder, same host, same
    ambient boundary, and superseded. Defaulting an unknown id to the required version would pass
    it, which is exactly the run this row exists to stop."""
    _shard(host, "scratch", "ca4de482f8021bc3")
    with pytest.raises(PreflightError, match="not in `scmd.data.build.LEGACY_CORPORA`"):
        check_ambient_version(host, "scratch", stage="S22")


def test_a_missing_shard_is_refused_before_anything_else(host):
    with pytest.raises(PreflightError, match="no shard manifest"):
        check_ambient_version(host, "corpus_v3", stage="S22")


def test_a_stage_that_pins_no_ambient_version_is_an_error_not_a_pass(host):
    """Naming a stage with no such threshold is a typo. Returning 0 would report a check that never
    ran, which is the `statement_half_ran` lesson: a pass that never executed is not a pass."""
    _shard(host, "corpus_v3", V3)
    with pytest.raises(PreflightError, match="declares no `ambient_version_required`"):
        check_ambient_version(host, "corpus_v3", stage="S11")


def test_the_requirement_is_read_from_gates_toml_and_not_typed_in_the_module():
    """If `[S22].ambient_version_required` moves, this test moves with it and the code does not."""
    import tomllib

    from scmd.common.paths import repo_root

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        want = tomllib.load(fh)["S22"]["thresholds"]["ambient_version_required"]
    assert want == 2, "the pre-registered value; changing it needs a commit that says why"
    assert ambient_version_of_corpus(V3) == want


def test_the_registry_is_the_only_place_the_ambient_version_lives():
    """The shard manifest deliberately does NOT carry `ambient_version`, and this pins that it must
    not start: `build_manifest` sets `extra = dict(build_config)` AFTER computing the id, so a key
    added to `extra` is read back as part of `build_config` by any rebuild that round-trips it and
    all three published ids move."""
    for published, spec in LEGACY_CORPORA.items():
        assert "ambient_version" in spec, f"{published} must state the ambient theory it was built against"
        assert "ambient_version" not in spec["build_config"], \
            f"{published}: ambient_version is an ARGUMENT to corpus_id, never part of build_config"
    assert ambient_version_of_corpus("6776fcb5c8fd4521") == 1
    assert ambient_version_of_corpus(V2) == 1
    assert ambient_version_of_corpus(V3) == 2
    assert ambient_version_of_corpus("0" * 16) is None


# ══ the [S22] run config ═════════════════════════════════════════════════════════════════════════
def _resolved(name: str):
    from pathlib import Path

    from scmd.common import config as config_mod
    from scmd.common.paths import repo_root

    return config_mod.resolve(Path(repo_root()) / "configs" / name)


def test_the_s22_config_trains_on_corpus_v3_and_the_v2_lineage_is_untouched():
    """`[S22].do_not_proceed_if`: "the training corpus_id is 9831f3a0501bc66a (that is corpus_v2 —
    this stage exists to train on v3, and a v2 run here would silently duplicate the S17 arm)".

    The second half is the reason this is a NEW file: `pilot40m.toml` is what S17's completed arm
    ran under and what `ar40m.toml` includes, so re-pointing it would repoint a finished run's
    config at a corpus it never saw.
    """
    v3, v2 = _resolved("pilot40m-v3.toml"), _resolved("pilot40m.toml")
    assert v3["data"]["shard"] == "corpus_v3"
    assert v2["data"]["shard"] == "corpus_v2", "S17's arm keeps its corpus"
    assert v2["data"]["n_examples"] == 168_807


def test_the_s22_configs_epoch_is_the_one_its_throughput_pin_was_derived_from():
    """`data.n_examples` is the three-way train-side intersection (GAP-RUNS-004), and
    `[S22].epochs_per_day` is a `[d]` quantity computed FROM it with `[S9]`'s 225.533 ms step. If
    the config and the gate disagree, one of them is describing a corpus the other is not.
    """
    import tomllib

    from scmd.common.paths import repo_root

    n = _resolved("pilot40m-v3.toml")["data"]["n_examples"]
    assert n == 195_151, "the frozen shard's three-way train-side intersection"

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        t = tomllib.load(fh)["S22"]["thresholds"]
    assert round(86_400 * 32 / (0.225533 * n), 2) == t["epochs_per_day"]


def test_the_s22_config_changes_the_corpus_and_nothing_about_the_model():
    """[S22] measures the CORPUS. A run that also moved the model would measure a confound — the
    same argument `ar40m.toml` makes on the other axis, where the arm moves and the corpus does
    not. `run.tier` is exempt: it names the run directory and the systemd instance, and nothing
    about the model or the data reads it.
    """
    v3, v2 = _resolved("pilot40m-v3.toml"), _resolved("pilot40m.toml")
    moved = {f"{table}.{k}" for table in v2 if isinstance(v2[table], dict)
             for k in v2[table] if v2[table][k] != v3.get(table, {}).get(k)}
    assert moved == {"data.shard", "data.n_examples", "run.tier"}, moved


def test_node1_allows_the_new_tier_because_it_is_where_the_run_happens():
    """`gpu.tiers_allowed` is not a capability limit — it is what stops a run on the laptop from
    producing a throughput or peak-VRAM number that looks comparable with node1's. A tier absent
    from it cannot start on any GPU at all."""
    from scmd.common.paths import load_host_config

    assert "pilot40m-v3" in tuple(load_host_config("node1").gpu.tiers_allowed)
    assert "pilot40m-v3" not in tuple(load_host_config("hyperlolipop").gpu.tiers_allowed)

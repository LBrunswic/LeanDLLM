"""Config loading: include chains, override strictness, and hash stability.

The sharpest test here is `test_override_of_a_nonexistent_key_raises`. A typo'd
`--set optim.lr_peak=3e-4` against a config whose key is `optim.peak_lr` would otherwise be accepted,
change nothing, and produce a 21.5-hour run that used the default learning rate while its report
claimed otherwise. That failure is invisible in every log line, so it has to be impossible.
"""

from __future__ import annotations

import pytest

from scmd.common import config
from scmd.common.schemas import CONFIG_SCHEMA, SchemaMismatch


@pytest.fixture
def cfgdir(tmp_path):
    (tmp_path / "base.toml").write_text(
        f"schema_version = {CONFIG_SCHEMA}\n"
        "seed = 0\n"
        "[model]\nd = 768\nheads = 12\nn_enc = 6\n"
        "[optim]\npeak_lr = 3e-4\nwd = 0.1\n"
        "[data]\nk_choices = [8, 16, 32, 64]\n",
        encoding="utf-8")
    (tmp_path / "pilot.toml").write_text(
        'include = "base.toml"\n'
        "[model]\nd = 512\nheads = 8\n"
        "[optim]\npeak_lr = 6e-4\n",
        encoding="utf-8")
    return tmp_path


def test_include_is_parent_then_child(cfgdir):
    """The child overrides the parent — the only intuitive direction."""
    c = config.load_toml(cfgdir / "pilot.toml")
    assert c["model"]["d"] == 512            # overridden
    assert c["model"]["n_enc"] == 6          # inherited
    assert c["optim"]["peak_lr"] == 6e-4     # overridden
    assert c["optim"]["wd"] == 0.1           # inherited, sibling key survives the table merge
    assert "include" not in c, "the include directive must not leak into the resolved config"


def test_arrays_replace_rather_than_concatenate(cfgdir):
    """Element-wise merging would make an override that REMOVES an entry inexpressible, and a
    silently-growing list is a classic config surprise."""
    (cfgdir / "child.toml").write_text(
        'include = "base.toml"\n[data]\nk_choices = [8, 16]\n', encoding="utf-8")
    assert config.load_toml(cfgdir / "child.toml")["data"]["k_choices"] == [8, 16]


def test_cycle_is_detected_with_the_chain_in_the_message(cfgdir):
    (cfgdir / "a.toml").write_text('include = "b.toml"\n', encoding="utf-8")
    (cfgdir / "b.toml").write_text('include = "a.toml"\n', encoding="utf-8")
    with pytest.raises(config.ConfigError, match="cyclic include"):
        config.load_toml(cfgdir / "a.toml")


def test_missing_file_names_the_path(tmp_path):
    with pytest.raises(config.ConfigError, match="config not found"):
        config.load_toml(tmp_path / "nope.toml")


def test_override_of_a_nonexistent_key_raises(cfgdir):
    """The test this module exists for. A silently-ignored override is worse than a crash."""
    c = config.load_toml(cfgdir / "pilot.toml")
    with pytest.raises(config.ConfigError, match="no such key"):
        config.apply_overrides(c, ["optim.lr_peak=3e-4"])
    with pytest.raises(config.ConfigError, match="no such table"):
        config.apply_overrides(c, ["optimizer.peak_lr=3e-4"])


def test_override_applies_and_uses_toml_scalar_rules(cfgdir):
    c = config.apply_overrides(
        config.load_toml(cfgdir / "pilot.toml"),
        ["model.d=1024", "optim.peak_lr=1e-3", "seed=7"])
    assert c["model"]["d"] == 1024 and isinstance(c["model"]["d"], int)
    assert c["optim"]["peak_lr"] == pytest.approx(1e-3)
    assert c["seed"] == 7


def test_override_booleans_are_booleans_not_strings(cfgdir):
    """`--set x=true` yielding the string `"true"` would be truthy for the wrong reason, and
    `x=false` would be truthy too — the worst kind of silent inversion."""
    (cfgdir / "b2.toml").write_text(
        f"schema_version = {CONFIG_SCHEMA}\n[flags]\nema = true\n", encoding="utf-8")
    c = config.apply_overrides(config.load_toml(cfgdir / "b2.toml"), ["flags.ema=false"])
    assert c["flags"]["ema"] is False


def test_override_requires_an_equals_sign(cfgdir):
    with pytest.raises(config.ConfigError, match="not of the form"):
        config.apply_overrides(config.load_toml(cfgdir / "pilot.toml"), ["model.d 1024"])


def test_resolve_enforces_the_schema_version(cfgdir):
    assert config.resolve(cfgdir / "pilot.toml")["model"]["d"] == 512
    (cfgdir / "v0.toml").write_text("schema_version = 0\n", encoding="utf-8")
    with pytest.raises(SchemaMismatch):
        config.resolve(cfgdir / "v0.toml")
    (cfgdir / "vnone.toml").write_text("seed = 1\n", encoding="utf-8")
    with pytest.raises(SchemaMismatch, match="missing"):
        config.resolve(cfgdir / "vnone.toml")


def test_hash_is_stable_under_key_reordering_and_sensitive_to_values():
    """`config_hash` is compared across a resume and across the R4 gate's two arms.

    A hash that varied with insertion order would report drift where there is none; one that
    ignored a value would report agreement where there is drift. Both are fatal to §9's argument.
    """
    a = {"model": {"d": 768, "heads": 12}, "optim": {"peak_lr": 3e-4}}
    b = {"optim": {"peak_lr": 3e-4}, "model": {"heads": 12, "d": 768}}
    assert config.hash_of(a) == config.hash_of(b)
    assert config.hash_of({**a, "seed": 1}) != config.hash_of(a)


def test_describe_is_sorted_so_diffs_are_readable(cfgdir):
    text = config.describe(config.load_toml(cfgdir / "pilot.toml"))
    lines = text.splitlines()
    assert lines == sorted(lines)
    assert "model.d = 512" in lines


def test_repo_configs_all_resolve(repo):
    """Every committed config must load, so a broken one fails here rather than at run launch.

    Skips cleanly while `configs/` is still empty — the tier files arrive with the modules that own
    their fields, and an empty directory at S0 is expected rather than a failure.
    """
    paths = sorted((repo / "configs").glob("*.toml"))
    if not paths:
        pytest.skip("configs/ not populated yet — tier files land with S9/S11")
    for p in paths:
        if p.name == "base.toml":
            continue
        resolved = config.resolve(p)
        assert resolved["schema_version"] == CONFIG_SCHEMA
        assert config.hash_of(resolved)

"""`doctor` must FAIL, not warn, on the two things a training host cannot run without.

MEASURED COST, on `ws-rtx5080-top`, 2026-09-06: twelve arms died in about fifteen seconds each for
want of `tokenizers`, which `doctor` reported as `warn`; twelve more died the same way for want of
`$data_root/lean/env_names_v1.tsv`, which `doctor` did not look at. Two launch cycles, and both
were read past because `doctor` exited 0 and said "no problems."

The rule: a host whose `tiers_allowed` names a tier may run a training arm, so for that host these
are prerequisites and not diagnostics. A host that declares no tier — a pure verification box — is
unaffected, and both stay warnings there.
"""

from __future__ import annotations

import pytest

from scmd.common import doctor, paths


def _host(cfgdir, data_root, *, tiers: str, name: str = "testbox") -> None:
    (cfgdir / "hosts").mkdir(exist_ok=True)
    (cfgdir / "hosts" / f"{name}.toml").write_text(
        f'[host]\nname = "{name}"\nrole = "train"\nram_gb = 8\n\n'
        f'[paths]\ndata_root = "{data_root}"\n\n'
        f'[lean]\nenabled = false\n\n'
        f'[gpu]\nindex = 0\nname = "test"\nvram_gb = 16\ntiers_allowed = {tiers}\n\n'
        f'[dashboard]\nbind = "127.0.0.1"\nport = 8787\n',
        encoding="utf-8")


@pytest.fixture
def box(tmp_path, monkeypatch):
    data = tmp_path / "data"
    (data / "lean").mkdir(parents=True)
    monkeypatch.setenv(paths.ENV_CONFIG_DIR, str(tmp_path / "cfg"))
    monkeypatch.setenv(paths.ENV_HOST, "testbox")
    (tmp_path / "cfg").mkdir()
    return tmp_path / "cfg", data


def test_a_training_host_without_env_names_fails(box, capsys):
    """`lean/`-prefixed but NOT the Lean toolchain — a 37 MB TSV of names, no oleans. A
    Lean-DISABLED host still needs it, because `_name_pool` checks the randomised slot names
    against the whole public name table and a pool built against nothing would collide silently.
    `ws-rtx4090` has `lean.enabled = false` and this file, necessarily."""
    cfgdir, data = box
    _host(cfgdir, data, tiers='["pilot40m"]')
    rc = doctor.main([])
    out = capsys.readouterr().out
    assert rc != 0
    assert "env_names_v1.tsv" in out
    assert "every training arm on this host dies at the name pool" in out


def test_a_training_host_with_env_names_passes_that_check(box, capsys):
    cfgdir, data = box
    (data / "lean" / "env_names_v1.tsv").write_text("x\n", encoding="utf-8")
    _host(cfgdir, data, tiers='["pilot40m"]')
    doctor.main([])
    out = capsys.readouterr().out
    assert "env_names_v1.tsv" in out
    assert "every training arm" not in out


def test_a_host_that_declares_no_tier_is_only_warned(box, capsys):
    """A pure verification box runs no arm, so the same absence is a diagnostic there. The rule is
    about what the host says it may DO, not about what is on its disk."""
    cfgdir, data = box
    _host(cfgdir, data, tiers="[]")
    rc = doctor.main([])
    out = capsys.readouterr().out
    assert "env_names_v1.tsv" in out
    # Absent, but not counted: the exit code must not be driven by this check on such a host.
    assert "[ warn]   env_names_v1.tsv" in out or "[  ok ]   env_names_v1.tsv" in out
    assert rc == 0 or "env_names" not in out.split("problem(s)")[0][-200:]


def test_the_summary_says_why_the_exit_code_matters_on_a_training_host(box, capsys):
    cfgdir, data = box
    _host(cfgdir, data, tiers='["pilot40m", "micro"]')
    doctor.main([])
    out = capsys.readouterr().out
    assert "declares training tiers" in out
    assert "dies in seconds and takes its queue slot with it" in out


def test_tokenizers_is_fatal_only_where_a_tier_is_declared(box, capsys, monkeypatch):
    """`ShardSource.from_host` calls `LeanTokenizer.from_artifact` before the first step, so a host
    that declares a tier and cannot import it has arms that die at start-up. `numpy` and `pytest`
    stay warnings: neither is needed to run an arm."""
    import builtins

    real = builtins.__import__

    def no_tokenizers(name, *a, **kw):
        if name == "tokenizers":
            raise ImportError("simulated")
        return real(name, *a, **kw)

    cfgdir, data = box
    (data / "lean" / "env_names_v1.tsv").write_text("x\n", encoding="utf-8")
    _host(cfgdir, data, tiers='["pilot40m"]')
    monkeypatch.setattr(builtins, "__import__", no_tokenizers)
    rc = doctor.main([])
    out = capsys.readouterr().out
    assert rc != 0
    assert "REQUIRED: this host declares training tiers" in out

    _host(cfgdir, data, tiers="[]")
    doctor.main([])
    out = capsys.readouterr().out
    assert "REQUIRED: this host declares training tiers" not in out

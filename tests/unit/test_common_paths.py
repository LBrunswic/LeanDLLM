"""Host config resolution. No silent defaults, and every failure reported at once.

Two behaviours are load-bearing:

  * An unknown host is a HARD ERROR listing what was tried. A fallback would quietly point at the
    wrong mathlib, and the resulting corpus would be built against an unrecorded revision.
  * `validate(require_lean=True)` on a host whose config says `lean.enabled = false` is a FAILURE,
    not a skip. That asymmetry is the tier contract: a declared capability that is absent must fail
    loudly, because a skipped Lean test is exactly the evidence a commit claims to carry.
"""

from __future__ import annotations

import os

import pytest

from scmd.common import paths
from scmd.common.schemas import PINNED_LEAN_TOOLCHAIN, PINNED_MATHLIB_REV, PINNED_REPL_COMMIT

MINIMAL = """
[host]
name = "{name}"
role = "dev"
ram_gb = 8

[paths]
data_root = "{data}"

[lean]
enabled = false

[gpu]
index = 0
vram_gb = 0
tiers_allowed = []
"""


def write_host(cfgdir, name, *, data=None, lean_block=None):
    """Write a host TOML whose declared name matches its filename.

    Keeping these in sync is not incidental: `load_host_config` refuses a mismatch precisely so a
    report cannot attribute measurements to the wrong machine, and a helper that got it wrong would
    make every test here fail for that reason instead of the one it is testing.
    """
    body = MINIMAL.format(name=name, data=data if data is not None else cfgdir / "data")
    if lean_block is not None:
        body = body.replace("[lean]\nenabled = false", lean_block)
    p = cfgdir / "hosts" / f"{name}.toml"
    p.write_text(body, encoding="utf-8")
    return p


@pytest.fixture
def cfgdir(tmp_path, monkeypatch):
    (tmp_path / "hosts").mkdir()
    write_host(tmp_path, "testbox")
    monkeypatch.setenv(paths.ENV_CONFIG_DIR, str(tmp_path))
    monkeypatch.setenv(paths.ENV_HOST, "testbox")
    return tmp_path


def test_unknown_host_lists_every_path_tried(tmp_path, monkeypatch):
    monkeypatch.setenv(paths.ENV_CONFIG_DIR, str(tmp_path))
    monkeypatch.setenv(paths.ENV_HOST, "ghost")
    with pytest.raises(paths.HostConfigMissing) as ei:
        paths.load_host_config()
    msg = str(ei.value)
    assert "ghost.toml" in msg
    assert "no default on purpose" in msg, "the error must explain why there is no fallback"
    assert str(tmp_path) in msg


def test_env_override_selects_the_file(cfgdir):
    cfg = paths.load_host_config()
    assert cfg.name == "testbox" and cfg.role == "dev"
    assert cfg.source == cfgdir / "hosts" / "testbox.toml"


def test_declared_name_must_match_the_filename(cfgdir):
    """Otherwise a report attributes measurements to the wrong machine."""
    (cfgdir / "hosts" / "liar.toml").write_text(
        MINIMAL.format(name="somebody-else", data=cfgdir / "data"), encoding="utf-8")
    with pytest.raises(ValueError, match="loaded as"):
        paths.load_host_config("liar")


def test_data_root_is_required(cfgdir):
    (cfgdir / "hosts" / "nodata.toml").write_text(
        '[host]\nname = "nodata"\n[lean]\nenabled = false\n', encoding="utf-8")
    with pytest.raises(ValueError, match="data_root is required"):
        paths.load_host_config("nodata")


def test_derived_paths_all_live_under_data_root(cfgdir):
    """Structural isolation: everything generated is outside the repo, so it cannot be committed."""
    cfg = paths.load_host_config()
    repo = paths.repo_root()
    for p in (cfg.corpus_root, cfg.shard_root, cfg.cache_root, cfg.runs_root,
              cfg.metrics_db, cfg.locks_root, cfg.run_dir("r1")):
        assert cfg.data_root in p.parents or p == cfg.data_root
        assert not p.is_relative_to(repo), f"{p} is inside the repo tree"


def test_validate_reports_every_problem_at_once(cfgdir):
    """Being told one problem per fix-and-rerun cycle is how a first-run setup wastes an afternoon."""
    write_host(cfgdir, "broken", data=cfgdir / "absent",
               lean_block="[lean]\nenabled = true")
    cfg = paths.load_host_config("broken")
    with pytest.raises(paths.PathValidationError) as ei:
        paths.validate(cfg, require_lean=True)
    msg = str(ei.value)
    assert "data_root" in msg
    # Five unset Lean paths plus the missing data_root — all of them, not just the first.
    for label in ("toolchain_bin", "library_root", "mathlib_root", "repl_dir", "repl_bin"):
        assert label in msg, f"{label} problem was swallowed"
    assert msg.splitlines()[0].endswith("):")
    assert msg.count("- ") >= 6, "each problem must be listed, not just the first"


def test_validate_refuses_lean_on_a_host_that_declares_it_disabled(cfgdir):
    """The tier contract, at the lowest level: `enabled = false` + `require_lean` is an error."""
    cfg = paths.load_host_config()
    (cfg.data_root).mkdir(parents=True, exist_ok=True)
    with pytest.raises(paths.PathValidationError, match="DESELECTED by tier, never skipped"):
        paths.validate(cfg, require_lean=True)


def test_validate_passes_when_data_root_exists(cfgdir):
    cfg = paths.load_host_config()
    cfg.data_root.mkdir(parents=True, exist_ok=True)
    paths.validate(cfg, require_lean=False)


def test_missing_repl_error_includes_the_build_recipe(cfgdir):
    """The pinned commit is the point: `master` does not compile at v4.31.0, so the message has to
    say so or someone will clone master and spend an hour on a confusing Lean error."""
    write_host(cfgdir, "withlean", lean_block=(
        f'[lean]\nenabled = true\ntoolchain_bin = "{cfgdir}"\n'
        f'library_root = "{cfgdir}"\nmathlib_root = "{cfgdir}"\n'
        f'repl_dir = "{cfgdir}"\nrepl_commit = "{PINNED_REPL_COMMIT}"'))
    (cfgdir / "data").mkdir(parents=True, exist_ok=True)
    cfg = paths.load_host_config("withlean")
    with pytest.raises(paths.PathValidationError) as ei:
        paths.validate(cfg, require_lean=True)
    msg = str(ei.value)
    assert "lake build" in msg and PINNED_REPL_COMMIT in msg
    assert "does NOT compile at v4.31.0" in msg


def test_ensure_data_layout_is_idempotent(cfgdir):
    cfg = paths.load_host_config()
    cfg.data_root.mkdir(parents=True, exist_ok=True)
    first = paths.ensure_data_layout(cfg)
    assert first, "should have created the subtree"
    assert paths.ensure_data_layout(cfg) == [], "second call must be a no-op"


def test_repl_bin_is_derived_not_configured(cfgdir):
    """One less thing to get inconsistent: the binary path follows from the checkout directory."""
    cfg = paths.load_host_config()
    assert cfg.lean.repl_bin is None      # repl_dir unset in the minimal config
    lean = paths.LeanConfig(enabled=True, toolchain_bin=None, library_root=None,
                            mathlib_root=None, mathlib_rev=None, toolchain=None,
                            repl_dir=cfgdir / "repl", repl_commit="0cc6026")
    assert lean.repl_bin == cfgdir / "repl" / ".lake" / "build" / "bin" / "repl"


def test_host_name_falls_back_to_hostname(monkeypatch):
    monkeypatch.delenv(paths.ENV_HOST, raising=False)
    import socket
    assert paths.host_name() == socket.gethostname()


# ══ the committed host configs ═══════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("host", ["node1", "hyperlolipop"])
def test_committed_host_configs_parse_and_agree_with_the_pins(host, monkeypatch, repo):
    """Every committed host config must load, and its Lean pins must match `scmd.common.schemas`.

    A host TOML naming a different mathlib revision than the one every `[m]` figure was measured
    against is the single most consequential typo available in this repo.
    """
    monkeypatch.delenv(paths.ENV_CONFIG_DIR, raising=False)
    cfg = paths.load_host_config(host)
    assert cfg.name == host
    assert cfg.role in ("train", "dev")
    assert cfg.lean.mathlib_rev == PINNED_MATHLIB_REV
    assert cfg.lean.toolchain == PINNED_LEAN_TOOLCHAIN
    assert cfg.lean.repl_commit == PINNED_REPL_COMMIT
    assert not cfg.data_root.is_relative_to(repo), "data must live outside the repo tree"
    # Ports 8100/8101/8200/8300/8400 are taken by node1's root docker stack.
    assert cfg.dashboard_port not in (8100, 8101, 8200, 8300, 8400, 80, 5432)
    assert cfg.dashboard_bind == "127.0.0.1", \
        "node1 has a public IP; an unauthenticated metrics dashboard must be loopback-only"


def test_only_node1_may_run_the_large_tiers(monkeypatch):
    """The laptop's 4090 is a different part at a different power cap running a different torch.

    Keeping `tiers_allowed` short is what stops a well-meaning `--tier pilot40m` there from
    producing a throughput number that reads as comparable to node1's.
    """
    monkeypatch.delenv(paths.ENV_CONFIG_DIR, raising=False)
    node1 = paths.load_host_config("node1")
    laptop = paths.load_host_config("hyperlolipop")
    assert "main150m" in node1.gpu.tiers_allowed and node1.gpu.vram_gb >= 24
    # `micro` joined `tiny` on 2026-08-08: the architecture-search tier, allowed here
    # because ranking configurations against each other needs neither node1's peak
    # VRAM nor its clocks. Neither tier can reach a gated row — `gpu24` refuses this
    # card outright — which is what keeps the list safe to extend.
    assert laptop.gpu.tiers_allowed == ("tiny", "micro")
    assert laptop.gpu.vram_gb < 24
    assert node1.is_train_host() and not laptop.is_train_host()


def test_a_gpu_host_is_node1_or_a_borrowed_card_never_a_dev_host(monkeypatch, repo):
    """`is_gpu_host` is what the `tools/measure/` drivers ask before touching CUDA.

    It replaced a `name == "node1"` check written when the laptop was the only other card, so the
    borrowed cards — which have run 100-epoch arms and pass@k draws — stop needing
    `--force-local-gpu`, while the laptop (thermal reboots) and a rented VM (no claim) still do.
    Every committed host file must carry a role the predicate classifies: a typo'd role fails
    closed, and a card that silently lost its GPU permission would surface at its first launch.
    `rented-gpu` (the maintainer, 2026-11-01: gen-1 draws on rented RTX 4090s) is a GPU host; what
    admits it to DRAW is its admission record (`v5e_cli.role_admission`), not this predicate. A GCP VM
    keeps role `dev` and stays refused.
    """
    monkeypatch.delenv(paths.ENV_CONFIG_DIR, raising=False)
    roles = {f.stem: paths.load_host_config(f.stem).role
             for f in (repo / "config" / "hosts").glob("*.toml")}
    unclassified = {h: r for h, r in roles.items() if r not in ("train", "borrowed-gpu", "rented-gpu", "dev")}
    assert not unclassified, f"roles is_gpu_host() does not classify: {unclassified}"
    assert paths.load_host_config("node1").is_gpu_host()
    assert paths.load_host_config("jiaming-US-Desktop-Infinite-RS").is_gpu_host()
    assert not paths.load_host_config("hyperlolipop").is_gpu_host()
    assert not paths.load_host_config("gcp-l4").is_gpu_host()
    assert paths.load_host_config("vast-4090").is_gpu_host() and roles["vast-4090"] == "rented-gpu"


def test_no_driver_gates_cuda_on_the_host_name(repo):
    """The node1-by-name refusal had been copied into eight drivers; a ninth copy would bring back
    "GPU work belongs on node1" for every borrowed card — a statement with no justification behind
    it, and one of the ways the fleet came to read evaluation as node1's."""
    import re

    name_check = re.compile(r"\.name\s*!=\s*[\"']node1[\"']")
    hits = sorted(str(p.relative_to(repo)) for d in ("tools", "scmd")
                  for p in (repo / d).rglob("*.py")
                  if name_check.search(p.read_text(encoding="utf-8")))
    assert not hits, f"use HostConfig.is_gpu_host(), not the host's name: {hits}"


def test_node1_declares_the_elan_path_explicitly(monkeypatch):
    """elan/lake/lean are NOT on node1's non-interactive PATH, so it must be configured or every
    `ssh node1 <lean thing>` resolves nothing."""
    monkeypatch.delenv(paths.ENV_CONFIG_DIR, raising=False)
    cfg = paths.load_host_config("node1")
    assert cfg.lean.toolchain_bin is not None
    assert cfg.lean.toolchain_bin.name == "bin" and ".elan" in str(cfg.lean.toolchain_bin)


def test_node1_uses_a_frozen_mathlib_copy_not_another_project_tree(monkeypatch):
    """`~/LeanAI/library` is a live working tree; a `lake update` there would silently repoint
    mathlib underneath our corpus. node1 must read a frozen copy under `/data`."""
    monkeypatch.delenv(paths.ENV_CONFIG_DIR, raising=False)
    cfg = paths.load_host_config("node1")
    assert "LeanAI" not in str(cfg.lean.library_root)
    assert str(cfg.lean.library_root).startswith("/data/")
    assert cfg.lean.mathlib_root.is_relative_to(cfg.lean.library_root)


def test_this_host_has_a_config(monkeypatch):
    """If someone develops on a third machine, they must add its TOML rather than get a default."""
    monkeypatch.delenv(paths.ENV_CONFIG_DIR, raising=False)
    monkeypatch.delenv(paths.ENV_HOST, raising=False)
    import socket
    try:
        cfg = paths.load_host_config()
    except paths.HostConfigMissing:
        pytest.fail(
            f"no config/hosts/{socket.gethostname()}.toml. Add one — resolution has no fallback "
            "because a default would point at the wrong mathlib."
        )
    assert cfg.name == socket.gethostname()
    assert os.environ.get(paths.ENV_HOST) is None

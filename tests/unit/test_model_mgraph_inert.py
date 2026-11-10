"""V-C3a's slot-graph switch (`ScmdConfig.slot_graph`, WP-S2) is INERT for every existing tier and config.

WHY A GOLDEN, AND WHEN IT WAS TAKEN
───────────────────────────────────
WP-S2 adds `ScmdConfig.slot_graph` (`"none"` by default), the module `scmd.model.slot_graph`, the
encoder's `slot_refine=` seam, the diagnostics probe and the arm configs. The claim is that every
tier and every run config that existed before them builds, draws, computes and hashes exactly what
it did. Comparing the edited code with itself proves nothing, so
`tests/fixtures/model_mgraph_inert_golden.json` is captured by `_write_golden` from
`v6/wp-s2-mgraph` at `40ee9ec` — the branch point, BEFORE any slot-graph code exists — and is never
regenerated.

WHAT IS PINNED
──────────────
* `registry`: EVERY tier in `TIERS` at the branch point, through `test_model_dv_inert`'s own
  `registry_fingerprint` (the R9 solve patched out — it is pinned by `micro_v6` / `pilot_v6` below
  and by the older goldens), with that file's R16 capture override cleared so each tier is built as
  it stands today: the `state_dict` names / shapes / dtypes, `n_params`, the seeded draw, the GLOBAL
  torch RNG state after the construction (one extra module built with the switch off moves it even
  if every number survived), and the checkpoint geometry key (`tier_key` — the slot-graph component
  must be an empty tuple when off, so no existing key moves).
* `micro_v6`: `test_model_tree_inert.micro_fingerprint` on the v6 micro tier — the build, the R9
  solve, a float32 decode, the MDLM loss and a sampler draw, bit for bit on the golden's torch.
* `pilot_v6`: `test_model_tree_inert.pilot_fingerprint` on A0's trunk tier — keys, the draw, the
  global RNG and the R9 record. The encoder's forward is what R9 solves on, and the slot-graph seam
  sits inside that forward.
* `config_hash`: `config_hash` (`scmd.common.config.hash_of` of the resolved table, what
  `RunSpec.config_hash` returns) of every `configs/*.toml` at the branch point. WP-S2 adds two arm
  configs and declares no new key, so none of these may move.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

torch = pytest.importorskip("torch")

import test_model_dv_inert as DV  # noqa: E402
from test_model_tree_inert import _same_r9, micro_fingerprint, pilot_fingerprint  # noqa: E402

from scmd.model.scmd import PILOT_V6, TIERS  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "tests" / "fixtures" / "model_mgraph_inert_golden.json"
#: The branch point the golden was captured at (v6/gen1's tip when WP-S2 was cut).
BRANCH_POINT = "40ee9ec"


def registry_fingerprint(name: str) -> dict[str, Any]:
    """`test_model_dv_inert.registry_fingerprint`, reused as is, with its R16 capture override
    (`AT_CAPTURE`: the three v6 tiers at H = 2,048) cleared — this golden pins every tier as it
    stands at the branch point, H = 1,024 included."""
    with mock.patch.dict(DV.AT_CAPTURE, clear=True):
        return DV.registry_fingerprint(name, calibrate=False)


def config_hashes() -> dict[str, str]:
    """`configs/<name>.toml` -> its `config_hash` (the resolved table's hash, no override)."""
    from scmd.common import config as config_mod
    return {f"configs/{p.name}": config_mod.hash_of(config_mod.resolve(p))
            for p in sorted((REPO / "configs").glob("*.toml"))}


def _write_golden() -> None:
    """Run ONCE, at the branch point, from the repository root:

        PYTHONNOUSERSITE=1 python -c "import sys; sys.path.insert(0, 'tests/unit'); \\
            import test_model_mgraph_inert as t; t._write_golden()"
    """
    import subprocess

    if GOLDEN.exists():
        raise SystemExit(f"{GOLDEN} exists; it pins the pre-slot-graph model and is never regenerated")
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         check=True, cwd=REPO).stdout.strip()
    if git != BRANCH_POINT:
        raise SystemExit(f"HEAD is {git}, not the branch point {BRANCH_POINT}")
    doc = {"note": "scmd.model and configs/ at the pre-slot-graph branch point; never regenerated "
                   "(test_model_mgraph_inert.py)",
           "git": git, "torch": torch.__version__,
           "registry": {n: registry_fingerprint(n) for n in sorted(TIERS)},
           "micro_v6": micro_fingerprint(TIERS["micro_v6"]),
           "pilot_v6": pilot_fingerprint(PILOT_V6),
           "config_hash": config_hashes()}
    GOLDEN.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")


@pytest.fixture
def golden(fixture_sha) -> dict[str, Any]:
    fixture_sha(GOLDEN)
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_the_golden_was_taken_at_the_branch_point_before_the_slot_graph_existed(golden):
    assert golden["git"] == BRANCH_POINT
    assert not any("mgraph" in n for n in golden["registry"]), sorted(golden["registry"])
    assert not any("mgraph" in c for c in golden["config_hash"]), sorted(golden["config_hash"])
    assert len(golden["config_hash"]) == 71 and len(golden["registry"]) == len(set(golden["registry"]))


#: Configs edited ON PURPOSE after the branch point, each with the commit that moved it, why, and the
#: hash it moved TO — so the move is a recorded fact and any further one is still a red test. WP-S2
#: itself edits none of them.
MOVED_SINCE_BRANCH_POINT: dict[str, tuple[str, str]] = {
    "configs/pilot40m-v6-dv.toml": (
        "1059932 (2026-11-08): A6's config pinned to its BUILT v6b DV view — data.view_id, "
        "n_examples 534,139, splits_sha256 and the R19 trunk at that count — the one commit its own "
        "placeholder comment prescribed",
        "19ceafbad3ff607e69e4d4b19d54ac0b4dd8f44efe385a8b7959726f8e16cf2e"),
}

#: Configs ADDED after the branch point by other packages, with the commit that added each and why.
ADDED_SINCE_BRANCH_POINT: dict[str, str] = {
    "configs/pilot40m-v6-contentnorm.toml": "a1b56c1 (2026-11-06): A2's config, written from R8's "
                                            "measurement (clip_norm 4.929) when A2 was placed on node1",
}


def test_every_config_hashes_as_it_did_at_the_branch_point(golden):
    """No key was declared and no config edited by WP-S2: every config that existed hashes exactly as
    it did — or as the recorded later edit moved it to — and the only new ones are the two V-C3a arm
    configs."""
    now = config_hashes()
    moved = {c: (h, now.get(c)) for c, h in golden["config_hash"].items()
             if now.get(c) != MOVED_SINCE_BRANCH_POINT.get(c, ("", h))[1]}
    assert not moved, f"configs whose config_hash moved (or vanished): {moved}"
    assert set(MOVED_SINCE_BRANCH_POINT) <= set(golden["config_hash"])
    assert set(now) - set(golden["config_hash"]) <= {"configs/pilot40m-v6-mgraph.toml",
                                                     "configs/pilot40m-v6-mgraph-attend.toml",
                                                     *ADDED_SINCE_BRANCH_POINT}


@pytest.mark.cpu_int
def test_every_tier_registered_before_the_slot_graph_keeps_its_keys_its_draw_and_its_global_rng(golden):
    for name, want in sorted(golden["registry"].items()):
        assert name in TIERS, f"{name} was a registered tier before the slot graph and is gone"
        got = registry_fingerprint(name)
        assert got["keys"] == want["keys"], f"{name}: the state_dict's names, shapes or dtypes moved"
        assert got["n_params"] == want["n_params"], name
        assert got["rng_params_sha256"] == want["rng_params_sha256"], (
            f"{name}: the seeded draw moved — a parameter was added, renamed or re-ordered")
        assert got["rng_after_sha256"] == want["rng_after_sha256"], (
            f"{name}: building it drew a different amount from the GLOBAL torch RNG")
        assert got["tier_key"] == want["tier_key"], f"{name}: its checkpoint geometry key moved"


@pytest.mark.cpu_int
def test_micro_v6_with_the_slot_graph_off_is_the_branch_point_model_bit_for_bit(golden):
    want = golden["micro_v6"]
    got = micro_fingerprint(TIERS["micro_v6"])
    assert got["keys"] == want["keys"]
    assert got["n_params"] == want["n_params"]
    assert got["rng_params_sha256"] == want["rng_params_sha256"]
    _same_r9(got["r9"], want["r9"], "micro_v6")
    assert got["logits_shape"] == want["logits_shape"]
    assert got["logits_nonfinite_sha256"] == want["logits_nonfinite_sha256"]
    assert got["logit_projections"] == pytest.approx(want["logit_projections"], rel=1e-5)
    assert got["loss"] == pytest.approx(want["loss"], rel=1e-5)
    assert got["loss_denom"] == want["loss_denom"]
    assert got["loss_n_masked"] == want["loss_n_masked"]
    assert got["rng_after_sha256"] == want["rng_after_sha256"]
    if torch.__version__ == golden["torch"]:
        for k in ("params_sha256", "logits_sha256", "loss_sha256", "sample_sha256",
                  "sample_resolved_at_sha256"):
            assert got[k] == want[k], f"micro_v6: {k} is no longer bit-identical"


@pytest.mark.cpu_int
def test_pilot_v6_with_the_slot_graph_off_keeps_its_keys_its_draw_and_its_r9_solve(golden):
    want = golden["pilot_v6"]
    got = pilot_fingerprint(PILOT_V6)
    assert got["keys"] == want["keys"]
    assert got["n_params"] == want["n_params"]
    assert got["rng_params_sha256"] == want["rng_params_sha256"]
    assert got["rng_after_sha256"] == want["rng_after_sha256"]
    _same_r9(got["r9"], want["r9"], "pilot_v6")

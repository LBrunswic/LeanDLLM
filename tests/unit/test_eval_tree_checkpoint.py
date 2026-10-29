"""A code-tree checkpoint through the EVAL loader (`scmd.eval.smoke.load_eval_model`), unit tier.

Two stage-2 open issues, settled at the integration merge (cb26a36 / ed8b616) and pinned here end to
end through the loader rather than through its parts:

* the X-068 tree-AR arm is `run.arm = "ar"` with a tree tier (`configs/pilot40m-tree-ar.toml`), and a
  checkpoint whose `config_resolved` says so is BUILT CAUSAL by `load_eval_model` (a bidirectional
  build would read the pre-order canvas with the future visible); a `scmd` tree arm builds
  bidirectional;
* the registry key does not depend on `n_cons` (D25: the vocabulary is authoritative): a tree
  checkpoint at the BUILT sidecar's 587 constructors — not stage 1's 586 — resolves to its tier, and
  the model is rebuilt at the checkpoint's own 587.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from scmd.model.scmd import TIERS, Scmd, ScmdConfig  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
#: the built sidecar's figures (`/data/scmd/scratch/tree-train/sidecar`, vocab_sha f88228ea…)
SIDECAR_N_CONS, SIDECAR_N_SLOTS = 587, 4674


def _tiny(**kw) -> ScmdConfig:
    base = dict(vocab_size=32, d=24, h=2, n_enc=1, n_dec=2, lt=12, ly=10, lp=6, k_max=4, index_pool=4,
                n_roles=3, init_seed=3, tree=True, n_cons=SIDECAR_N_CONS, n_slots=9, ln=20)
    base.update(kw)
    return ScmdConfig(**base)


@pytest.fixture
def ckpt(monkeypatch):
    """`load_eval_model`'s checkpoint I/O replaced by one in-memory checkpoint of a registered
    tiny tree tier, `arm` set per test."""
    from scmd.train import ckpt as C
    monkeypatch.setitem(TIERS, "t_tree_tiny", replace(_tiny(), n_cons=0, n_slots=0))
    sd = {"model/" + k: v for k, v in Scmd(_tiny()).state_dict().items()}
    state = {}

    def load(stem, map_location=None):
        return SimpleNamespace(tensors=sd, meta=SimpleNamespace(
            config_resolved={"arm": state["arm"]}, ema_decay=0.999, step=1))

    monkeypatch.setattr(C, "latest_valid", lambda d: Path("ckpt_000001"))
    monkeypatch.setattr(C, "load", load)
    monkeypatch.setattr(C, "restore", lambda *a, **k: None)
    cfg = SimpleNamespace(run_dir=lambda run: Path("/nonexistent") / run)
    return cfg, state


@pytest.mark.parametrize("arm,causal", [("ar", True), ("scmd", False)])
def test_load_eval_model_builds_a_tree_ar_checkpoint_causal(ckpt, arm, causal):
    from scmd.eval.smoke import load_eval_model
    cfg, state = ckpt
    state["arm"] = arm
    vocab = SimpleNamespace(n_cons=SIDECAR_N_CONS, n_slots=9)
    model, _ema, _meta = load_eval_model(cfg, "run", model_tier="t_tree_tiny", device="cpu",
                                         tree_vocab=vocab)
    assert model.cfg.causal is causal and model.cfg.tree
    assert model.cfg.n_cons == SIDECAR_N_CONS


def test_the_tree_ar_config_is_arm_ar_on_a_tree_tier():
    """The label the loader reads: X-068's config resolves to `run.arm = "ar"` on a TREE model tier
    under the `preorder` policy — the one arm label, used by the trainer (`require_arm`) and the
    loader alike."""
    from scmd.train.run import RunSpec
    spec = RunSpec.load(REPO / "configs" / "pilot40m-tree-ar.toml", [])
    assert spec.arm == "ar" and TIERS[spec.model_tier].tree and spec.tree_policy == "preorder"


def test_a_tree_checkpoint_at_the_sidecar_s_587_resolves_to_its_tier():
    """D25: `tier_key` carries the tree MODE, not `n_cons`, so the registry resolves a checkpoint at
    the vocabulary's own constructor count, and `tree_shapes` reads that count back."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import test_eval_tier_of_checkpoint as TC

    from scmd.eval.smoke import tier_of_checkpoint, tree_shapes
    for name in ("micro_tree", "pilot_tree", "pilot_tree_pe", "pilot_tree_anc", "pilot_v6_tree",
                 "micro_v6_tree"):
        c = replace(TIERS[name], n_cons=SIDECAR_N_CONS, n_slots=SIDECAR_N_SLOTS)
        assert TIERS[name].n_cons == 0                         # no registry constant (D25)
        w = TC._weights(c)
        assert tuple(w["model/tree_cons.weight"].shape)[0] == SIDECAR_N_CONS
        assert tier_of_checkpoint(w) == name
        if c.tree_pe == "struct":
            w["model/tree_slot.weight"] = TC._T(SIDECAR_N_SLOTS + 1, c.d)
            assert tree_shapes(w) == {"n_cons": SIDECAR_N_CONS, "n_slots": SIDECAR_N_SLOTS}

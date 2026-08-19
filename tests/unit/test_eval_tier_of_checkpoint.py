"""GAP-RUNS-021: a checkpoint does not record its architecture, so the weights are read for it.

WHAT WENT WRONG. `ckpt.meta.config_resolved` carries `arm`, `tier` and every `[optim]` value and
NOT `model_tier`, so `load_eval_model` took the shape from the caller's `--config`. That is right
while `model_tier` is a property of the config and wrong the moment `tools/sweep.py`'s `arch` batch
varies it per arm: `sweep-arch-l5` trained at d = 304 and the scorer built d = 256 from the same
`configs/micro.toml`. The arm trained for 71 minutes and then could not be scored.

WHY THESE TESTS ARE SYNTHETIC. `tier_of_checkpoint` takes a tensor mapping, so the whole contract
is exercisable from key names and shapes — no checkpoint, no GPU, no fixture to go stale. The two
live checkpoints were checked by hand at the time (`micro_l5` and `micro` both inferred correctly)
and that is recorded in the ledger rather than pinned here, because a test that needed a run
directory would be deselected on every host that has none.
"""

from __future__ import annotations

import pytest

from scmd.eval.smoke import tier_of_checkpoint
from scmd.model.scmd import TIERS


class _T:
    """The two attributes `tier_of_checkpoint` reads off a tensor."""

    def __init__(self, *shape: int) -> None:
        self.shape = shape


def _weights(cfg) -> dict[str, _T]:
    """The subset of a real checkpoint's keys the inference looks at, at `cfg`'s geometry."""
    t: dict[str, _T] = {
        "model/encoder.emb.weight": _T(cfg.vocab_size, cfg.d),
        "model/encoder.pos_enc.weight": _T(max(cfg.lt, cfg.lp), cfg.d),
        "model/pos_dec.weight": _T(cfg.ly, cfg.d),
    }
    for i in range(cfg.n_enc):
        t[f"model/encoder.layers.{i}.n1.weight"] = _T(cfg.d)
        t[f"model/encoder.layers.{i}.att.q.weight"] = _T(cfg.d, cfg.d)
    for i in range(cfg.n_dec):
        t[f"model/dec.{i}.n1.weight"] = _T(cfg.d)
        t[f"model/dec.{i}.att.q.weight"] = _T(cfg.d, cfg.d)
    t["ema/encoder.emb.weight"] = _T(cfg.vocab_size, cfg.d)   # must be ignored: not `model/`
    return t


@pytest.mark.parametrize("name", sorted(TIERS))
def test_every_registered_tier_is_recoverable_from_its_own_weights(name):
    """The property the fix rests on: `(vocab, d, n_enc, n_dec)` identifies a tier uniquely."""
    assert tier_of_checkpoint(_weights(TIERS[name])) == name


def test_the_geometry_key_really_is_unique_across_the_registry():
    """If two tiers ever collide on it, inference silently becomes a coin flip — so assert the
    precondition rather than only the behaviour it enables.

    THIS TEST ALREADY EARNED ITS KEEP: on the first run it failed, because the obvious four-field
    key `(vocab, d, n_enc, n_dec)` makes `SMALL` and `PERM` identical — they differ only in sequence
    lengths. The two positional tables were added to the key because of it.
    """
    keys = [(c.vocab_size, c.d, c.n_enc, c.n_dec, max(c.lt, c.lp), c.ly)
            for c in TIERS.values()]
    assert len(set(keys)) == len(keys), sorted(keys)


def test_the_depth_ladder_is_distinguishable_from_its_own_control():
    """The specific confusion that cost an arm: `micro_l5` weights must not read as `micro`."""
    assert tier_of_checkpoint(_weights(TIERS["micro_l5"])) == "micro_l5"
    assert tier_of_checkpoint(_weights(TIERS["micro"])) == "micro"


def test_an_unrecognised_geometry_returns_none_rather_than_a_wrong_tier():
    """A guess would be worse than a refusal: `load_eval_model` keeps the caller's declaration when
    inference is silent, so `None` must mean 'cannot tell', never 'closest match'."""
    import dataclasses

    # d must stay divisible by h — `ScmdConfig` refuses otherwise, so an "impossible" geometry
    # cannot be used to test this. 264 is valid, registered nowhere, and one step off `micro`.
    odd = dataclasses.replace(TIERS["micro"], d=264)
    assert tier_of_checkpoint(_weights(odd)) is None


def test_a_tensor_map_with_no_model_prefix_is_silent_rather_than_raising():
    """EMA-only or optimizer-only mappings reach this helper; they must not crash a scoring pass."""
    assert tier_of_checkpoint({"ema/encoder.emb.weight": _T(16384, 256)}) is None
    # and a `model/` map missing a positional table is silent too, rather than half-inferring
    assert tier_of_checkpoint({"model/encoder.emb.weight": _T(16384, 256)}) is None
    assert tier_of_checkpoint({}) is None

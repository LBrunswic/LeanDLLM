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

from scmd.eval.smoke import UNDECIDABLE_FROM_WEIGHTS, tier_key, tier_of_checkpoint
from scmd.model.scmd import TIERS


class _T:
    """The two attributes `tier_of_checkpoint` reads off a tensor."""

    def __init__(self, *shape: int) -> None:
        self.shape = shape


def _weights(cfg) -> dict[str, _T]:
    """The subset of a real checkpoint's keys the inference looks at, at `cfg`'s geometry."""
    t: dict[str, _T] = {
        # The tied table, `V_tok + n_core` rows: a v5e arm's core rows follow the tokenizer's.
        "model/encoder.emb.weight": _T(cfg.vocab_size + cfg.n_core, cfg.d),
        "model/encoder.pos_enc.weight": _T(max(cfg.lt, cfg.lp), cfg.d),
        "model/pos_dec.weight": _T(cfg.ly, cfg.d),
    }
    for i in range(cfg.n_enc):
        t[f"model/encoder.layers.{i}.n1.weight"] = _T(cfg.d)
        t[f"model/encoder.layers.{i}.att.q.weight"] = _T(cfg.d, cfg.d)
    for i in range(cfg.n_dec):
        t[f"model/dec.{i}.n1.weight"] = _T(cfg.d)
        # `self_att`, not `att` — the decoder block has THREE attentions and the stub said `att`,
        # a name no real checkpoint carries. Harmless for the layer COUNT, which reads only the
        # `dec.<i>.` prefix, and exactly the kind of drift a synthetic source hides; caught by the
        # seam test at the bottom of this file, on the day that test was written.
        t[f"model/dec.{i}.self_att.q.weight"] = _T(cfg.d, cfg.d)
        t[f"model/dec.{i}.cross_att.q.weight"] = _T(cfg.d, cfg.d)
    # The two S30 channels. They are what separates an arm from the base it is matched against —
    # every geometry field is identical by construction — so a stub that omits them cannot tell the
    # 16-tier registry apart, and this helper silently claimed it could until 2026-08-22.
    # `test_the_weight_stub_matches_a_real_state_dict` is what keeps these names honest.
    if cfg.encoder_kind != "set":
        t["model/refiner.msg.0.weight"] = _T(cfg.d, cfg.d)
        t["model/refiner.upd.0.weight"] = _T(cfg.d, cfg.d)
    if cfg.sig_bag:
        t["model/sigbag.emb.weight"] = _T(cfg.sig_vocab, cfg.d)
    # THE POINTER KEY'S WIDTH, carried UNCONDITIONALLY because every tier has one — S34's readout
    # arms are identical to their base in every field above (same vocabulary, same width, same layer
    # counts, same positional tables, no refiner, no bag), so this is the only thing on the bytes
    # that tells them apart, and a stub that omitted it would make the registry collide again.
    t["model/ptr.ptr_k.weight"] = _T(cfg.d, 2 * cfg.d if cfg.dual_key else cfg.d)
    # RV-07(c)'s pointer gate: the gated arm is its base plus this one tensor.
    if getattr(cfg, "ptr_gate", False):
        t["model/ptr.gate.weight"] = _T(1, cfg.d)
    # The code-tree tiers: their v5e base plus the tree tables, which show the MODE — `tree_cons`
    # always, `tree_depth` under the struct PE, `tree_anc` under the ancestor bias. A registered
    # tree tier carries no `n_cons` (D25: the sidecar supplies it), so the stub uses any row count:
    # the key does not read it. `test_model_tree.py`'s checkpoint test crosses this seam with real
    # `state_dict`s.
    if getattr(cfg, "tree", False):
        t["model/tree_cons.weight"] = _T(cfg.n_cons or 7, cfg.d)
        if cfg.tree_pe == "struct":
            t["model/tree_depth.weight"] = _T(64, cfg.d)
        if cfg.anc_bias:
            t["model/tree_anc"] = _T(cfg.n_dec, cfg.h, 22)
    # A6 (`ScmdConfig.dv`): a DV tier is its v6 base minus the η/core tables plus `dv.*`, which is
    # the only thing on the bytes separating `pilot_v6_dv` from `pilot_v5e` (same vocabulary,
    # widths and positional tables).
    if getattr(cfg, "dv", False):
        t["model/dv.kind.weight"] = _T(4, cfg.d)
    # V-C3a (`ScmdConfig.slot_graph`, WP-S2): the slot-graph block, `mgraph.*`; only the arm builds
    # the edge table, so it is what separates `pilot_v6_mgraph` from its graph-blind twin.
    if getattr(cfg, "slot_graph", "none") != "none":
        t["model/mgraph.q.weight"] = _T(64, cfg.d)
        if cfg.slot_graph == "mention_bias":
            t["model/mgraph.edge.weight"] = _T(5, 8)
    t["ema/encoder.emb.weight"] = _T(cfg.vocab_size + cfg.n_core, cfg.d)   # ignored: not `model/`
    return t


@pytest.mark.parametrize("name", sorted(set(TIERS) - UNDECIDABLE_FROM_WEIGHTS))
def test_every_registered_tier_is_recoverable_from_its_own_weights(name):
    """The property the fix rests on: `(vocab, d, n_enc, n_dec)` identifies a tier uniquely."""
    assert tier_of_checkpoint(_weights(TIERS[name])) == name


def test_the_geometry_key_really_is_unique_across_the_registry():
    """If two tiers ever collide on it, inference silently becomes a coin flip — so assert the
    precondition rather than only the behaviour it enables.

    THIS TEST ALREADY EARNED ITS KEEP TWICE. On the first run it failed, because the obvious
    four-field key `(vocab, d, n_enc, n_dec)` makes `SMALL` and `PERM` identical — they differ only
    in sequence lengths. The two positional tables were added to the key because of it.

    THE SECOND TIME WAS THE 2026-08-22 MERGE, and it is the more instructive one. S30's eight channel
    arms are `replace()`d off `PILOT`/`MICRO`/`SMALL`/`PERM` with IDENTICAL geometry — that is the
    point of a controlled arm — so on the merged 16-tier registry the six-field key collided 8 ways
    and `tier_of_checkpoint` returned `None` for `pilot` and `micro` themselves. Neither branch was
    red alone. Both files auto-merged with no conflict marker, so the only thing that could have
    caught it is this assertion, and it did.
    """
    # IMPORTED, NOT TRANSCRIBED. This tuple was written out here as well, and a copy of a key is a
    # copy that can fall behind the original — the test would then assert uniqueness of a key
    # inference no longer uses, which is the failure it exists to catch, wearing a green tick.
    #
    # THE THIRD TIME IS A TIE THAT CANNOT BE BROKEN, and it is excluded rather than papered over.
    # `micro_null` is `micro_dual` with `null_channel` set — a config flag, not a tensor — so its
    # state_dict is shape-for-shape identical and NO key read off the bytes can separate them.
    # `UNDECIDABLE_FROM_WEIGHTS` names it, `tier_of_checkpoint` answers `None`, and the caller's
    # declaration stands. The exclusion is one name, not a predicate, so a tier that COULD be told
    # apart cannot quietly join it.
    keys = [tier_key(c) for n, c in TIERS.items() if n not in UNDECIDABLE_FROM_WEIGHTS]
    assert len(set(keys)) == len(keys), sorted(keys)


def test_the_undecidable_tier_is_undecidable_for_the_stated_reason_and_no_other():
    """The exclusion above is a claim, so it is checked: `micro_null` must be shape-identical to
    `micro_dual` and must therefore read as `None`, and `micro_dual` must still read as itself when
    the control is not in the registry's way."""
    assert tier_key(TIERS["micro_null"]) == tier_key(TIERS["micro_dual"])
    assert TIERS["micro_null"].expected_params() == TIERS["micro_dual"].expected_params()
    # BOTH answer None, and that pairing is the point: excluding only the control would leave its
    # key matching `micro_dual` UNIQUELY, so a null checkpoint would be recovered as a dual one —
    # same shapes, model builds, and the control gets scored as the arm it controls for.
    for name in ("micro_null", "micro_dual"):
        assert tier_of_checkpoint(_weights(TIERS[name])) is None, name
    # and the pilot-scale readout arm, which has no control beside it, is unaffected
    assert tier_of_checkpoint(_weights(TIERS["pilot_dual"])) == "pilot_dual"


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


def test_a_channel_arm_is_distinguishable_from_the_base_it_is_matched_against():
    """The merge's collision, pinned. These four pairs share every geometry field by construction.

    `pilot_gnn` is `PILOT` plus a message-passing refiner and `pilot_sig` is `PILOT` plus a
    bag-of-key-symbols channel; both keep `PILOT`'s width, depth, vocabulary and every sequence
    length, because an arm that changed those would measure something other than the channel. So the
    only thing that separates them is the presence of `refiner.*` and the row count of
    `sigbag.emb.weight` — read off the weights, never declared.
    """
    for base in ("pilot", "micro"):
        for suffix in ("", "_gnn", "_sig", "_gnnsig"):
            name = base + suffix
            assert tier_of_checkpoint(_weights(TIERS[name])) == name, name


def test_the_two_channels_are_separated_from_each_other_and_not_merely_from_the_base():
    """`_gnn` and `_sig` differ from `PILOT` in different ways; a key that only counted "has an
    extra module" would map both to whichever was registered first."""
    assert tier_of_checkpoint(_weights(TIERS["pilot_gnn"])) != "pilot_sig"
    assert tier_of_checkpoint(_weights(TIERS["pilot_sig"])) != "pilot_gnn"
    # And the combo arm is not either single-channel arm.
    assert tier_of_checkpoint(_weights(TIERS["pilot_gnnsig"])) == "pilot_gnnsig"


def test_the_weight_stub_matches_a_real_state_dict():
    """THE SEAM TEST, and this file is the reason the rule exists.

    S16's pre-flight found that every test in `test_train_run.py` used a `SyntheticSource` building
    tensors directly, so a whole module's dtype contract went unchecked until step 1 of a 7.6-hour
    run. The rule it left: where a module has a synthetic and a real source, one test must cross the
    seam with the real one. `_weights` above is a synthetic source — it invents key NAMES — and on
    2026-08-22 it invented a set that omitted both S30 channels while `tier_of_checkpoint` read them,
    which made eight tiers unidentifiable with nothing red.

    Real models are built at `PERM`'s geometry (2,048 x 48) so this costs nothing, and at an ad-hoc
    tiny `sig_bag` config because no registered sig tier is small.
    """
    import dataclasses

    from scmd.model.scmd import Scmd

    for cfg in (TIERS["perm"], TIERS["perm_gnn"],
                dataclasses.replace(TIERS["perm"], sig_bag=True, sig_vocab=64)):
        real = {f"model/{k}" for k in Scmd(cfg).state_dict()}
        stub = {k for k in _weights(cfg) if k.startswith("model/")}
        assert stub <= real, f"the stub invents keys no real checkpoint has: {sorted(stub - real)}"
        # And every key the inference actually reads must be present in both.
        assert ("model/refiner.msg.0.weight" in real) == (cfg.encoder_kind != "set")
        assert ("model/sigbag.emb.weight" in real) == bool(cfg.sig_bag)
        if cfg.sig_bag:
            assert Scmd(cfg).state_dict()["sigbag.emb.weight"].shape[0] == cfg.sig_vocab, (
                "the row count IS `sig_vocab` — that is what makes it readable off the weights")


def test_the_s43h_shown_core_pair_is_undecidable_together_and_its_large_core_twin_is_not():
    """[S43h]: `core_shown` is a forward-pass switch, so `pilot_v5e_leancore_shown` is shape-identical
    to `pilot_v5e_leancore` and BOTH must read as `None` (the declaration stands). Excluding only the
    shown tier would recover a shown checkpoint as the hidden-core arm it is compared against.
    `pilot_v5e_init_shown` has its own core size, so its weights still name it."""
    a, b = TIERS["pilot_v5e_leancore"], TIERS["pilot_v5e_leancore_shown"]
    assert tier_key(a) == tier_key(b) and a.expected_params() == b.expected_params()
    for name in ("pilot_v5e_leancore", "pilot_v5e_leancore_shown"):
        assert name in UNDECIDABLE_FROM_WEIGHTS
        assert tier_of_checkpoint(_weights(TIERS[name])) is None, name
    assert tier_of_checkpoint(_weights(TIERS["pilot_v5e_init_shown"])) == "pilot_v5e_init_shown"


def test_s43h_arm3_is_the_none_model_under_its_own_name_and_both_are_declared():
    """[S43h] arm 3 trains the none model on the deep view under tier `pilot_v5e_deep`, so its records
    carry arm `none_deep`; the two tiers are shape-identical, so BOTH read `None` from weights and the
    declaration stands — a deep checkpoint can never be recovered as `pilot_v5e` (its comparator)."""
    assert tier_key(TIERS["pilot_v5e"]) == tier_key(TIERS["pilot_v5e_deep"])
    for name in ("pilot_v5e", "pilot_v5e_deep"):
        assert name in UNDECIDABLE_FROM_WEIGHTS
        assert tier_of_checkpoint(_weights(TIERS[name])) is None, name

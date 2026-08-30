"""The dual pointer key: the split, the fallback, the refusals, and the control that it is not inert.

WHAT THIS ARM IS. A sig shard writes its structural channel as a SUFFIX inside the slot's own `Lp`
budget, and `SetEncoder` pools the whole slot with one masked mean — so the channel is averaged INTO
the text rather than read beside it. Measured from the shipped shards, the suffix is 28.9% of a d8
slot's tokens and 47.0% of a tele slot's. `dual_key` splits at the `<sig>` marker, pools each half
apart and concatenates, so the pointer key is `[text ; signature]` at `2d`.

WHY IT IS WORTH A TEST FILE OF ITS OWN. Every way this arm can fail leaves it looking like a
correctly-built model that happens not to help: a `sig_split_id` from the wrong artifact, the bare
`<sig>` spelling instead of the vocabulary's `▁<sig>`, a shard with no suffix, or the field left at
its `0` default. In all four the A half IS the flat masked mean and the B half is one constant, and
every other assertion in this suite is satisfied. `test_the_dual_arm_is_not_the_base_arm` is the one
that discriminates, and its own negative twin proves it discriminates rather than merely passes.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from scmd.model.encoder import SetEncoder  # noqa: E402
from scmd.model.heads import PointerHead  # noqa: E402
from scmd.model.premise_graph import ENCODERS  # noqa: E402
from scmd.model.scmd import MICRO, MS16KS_SIG_ID, PILOT, SMALL, TIERS, Scmd  # noqa: E402

#: An ordinary id inside SMALL's vocabulary — this file never needs the real 15848, because the
#: marker is whatever the config names and the tokenizer agreement is `run.py`'s guard, not M3's.
SPLIT = 100
SMALL_DUAL = replace(SMALL, dual_key=True, sig_split_id=SPLIT)


def _batch(cfg, *, k_eff: int, lens: list[int], sep_at: list[int | None]):
    """One example, `k_eff` real slots, a marker planted per slot (`None` = truncated away)."""
    b, k = 1, cfg.k_max
    premise = torch.full((b, k, cfg.lp), 9, dtype=torch.long)
    premise_len = torch.zeros(b, k, dtype=torch.long)
    premise_mask = torch.zeros(b, k, dtype=torch.bool)
    for i, (n, at) in enumerate(zip(lens, sep_at)):
        premise[0, i, :n] = torch.arange(11, 11 + n)
        if at is not None:
            premise[0, i, at] = SPLIT
        premise_len[0, i] = n
        premise_mask[0, i] = True
    assert int(premise_mask.sum()) == k_eff
    return {"target": torch.arange(9, 9 + cfg.lt).unsqueeze(0),
            "target_mask": torch.ones(b, cfg.lt, dtype=torch.bool),
            "premise": premise, "premise_len": premise_len, "premise_mask": premise_mask}


def _encode(model, batch):
    return model.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                        premise_len=batch["premise_len"], premise_mask=batch["premise_mask"])


# ── the seam is inert until a config turns it on ─────────────────────────────────────────────────
def test_the_seam_costs_the_shipped_model_nothing():
    """Commit-A's claim, asserted rather than argued: `dual_key = False` is the pre-S34 model.

    Not "approximately the same" — the same `state_dict` keys and the same formula. `no_sig` is
    created only when splitting, so a shipped checkpoint neither gains a tensor nor loses one, and
    `[S11]`'s bitwise resume is untouched.
    """
    assert not PILOT.dual_key and PILOT.sig_split_id == 0
    m = Scmd(SMALL)
    assert not any("no_sig" in k for k in m.state_dict())
    assert m.ptr.ptr_k.in_features == SMALL.d and m.ptr.ptr_in.in_features == SMALL.d
    assert m.n_params() == SMALL.expected_params()


def test_the_dual_delta_is_exactly_two_key_projections_and_the_fallback_vector():
    """`2*d^2 + d`, and nothing else. A drift here is a parameter someone added without saying so."""
    for base in (SMALL, MICRO, PILOT):
        dual = replace(base, dual_key=True, sig_split_id=SPLIT)
        assert dual.expected_params() - base.expected_params() == 2 * base.d ** 2 + base.d
        # The variant-tier contract: a channel arm stays a MINIATURE of its base, matched to <2%.
        assert 1.0 < dual.expected_params() / base.expected_params() < 1.02


def test_expected_params_matches_the_built_dual_module():
    m = Scmd(SMALL_DUAL)
    assert m.n_params() == SMALL_DUAL.expected_params()
    assert m.ptr.ptr_k.in_features == 2 * SMALL.d
    assert m.ptr.ptr_in.in_features == 2 * SMALL.d
    assert m.ptr.ptr_q.in_features == SMALL.d, "the QUERY stays d-wide; only the key widened"


# ── the split itself ─────────────────────────────────────────────────────────────────────────────
def test_the_split_lands_at_the_marker_and_the_marker_is_in_neither_half():
    """The A half must equal a masked mean over the tokens BEFORE the marker — not before-and-including.

    Averaging the separator into either side would make that side's mean a function of the other
    side's existence, which is the dilution this readout exists to remove, reintroduced at one token.
    """
    enc = SetEncoder(vocab_size=SMALL.vocab_size, d=SMALL.d, h=SMALL.h, n_layers=SMALL.n_enc,
                     lt=SMALL.lt, lp=SMALL.lp, final_norm=SMALL.enc_final_norm, sig_split_id=SPLIT)
    torch.manual_seed(0)
    batch = _batch(SMALL, k_eff=1, lens=[20], sep_at=[12])
    out = enc(batch["target"], batch["target_mask"], batch["premise"],
              batch["premise_len"], batch["premise_mask"])
    assert out.pooled.shape == (1, SMALL.k_max, 2 * SMALL.d)

    # Re-derive both halves from a hand-built mask, which shares no code with the split.
    xp = (enc.emb(batch["premise"].reshape(-1, SMALL.lp))
          + enc.pos_enc(torch.arange(SMALL.lp)) + enc.seg.weight[1])
    mask = torch.zeros(SMALL.k_max, SMALL.lp, dtype=torch.bool)
    mask[0, :20] = True
    for layer in enc.layers:
        xp = layer(xp, key_padding_mask=mask)
    xp = enc.final_norm(xp)
    want_text = xp[0, :12].mean(0)
    want_sig = xp[0, 13:20].mean(0)
    assert torch.allclose(out.pooled[0, 0, :SMALL.d], want_text, atol=1e-6)
    assert torch.allclose(out.pooled[0, 0, SMALL.d:], want_sig, atol=1e-6)


def test_a_slot_with_no_marker_takes_the_learned_bias_and_stays_distinguishable_from_padding():
    """The 3.06% case, and the whole reason the fallback is a parameter rather than zero.

    Measured over every shipped sig shard: 0.9694 of slots carry the marker, and the ones that do
    not are EXACTLY those whose text alone reached the 72-token budget. If their B half were zero it
    would be the vector a PADDED slot pools to — and `ptr_k` sums the halves, so the head would read
    "no suffix" and "no slot" as one input, while the model learned `B == 0 => the text was long`:
    a length signal delivered through the channel that is supposed to carry structure.
    """
    enc = SetEncoder(vocab_size=SMALL.vocab_size, d=SMALL.d, h=SMALL.h, n_layers=SMALL.n_enc,
                     lt=SMALL.lt, lp=SMALL.lp, final_norm=SMALL.enc_final_norm, sig_split_id=SPLIT)
    torch.manual_seed(0)
    with torch.no_grad():
        enc.no_sig.normal_()                       # a trained fallback is not the zero vector
    batch = _batch(SMALL, k_eff=2, lens=[20, 20], sep_at=[12, None])
    out = enc(batch["target"], batch["target_mask"], batch["premise"],
              batch["premise_len"], batch["premise_mask"])
    d = SMALL.d
    assert torch.equal(out.pooled[0, 1, d:], enc.no_sig), "the fallback is exactly the constant"
    assert not torch.equal(out.pooled[0, 1, :d], torch.zeros(d)), "its TEXT half is still real"
    assert torch.equal(out.pooled[0, 2], torch.zeros(2 * d)), "a PAD slot is zero in both halves"
    assert not torch.equal(out.pooled[0, 1], out.pooled[0, 2]), "and the two are distinguishable"


def test_a_real_slot_whose_marker_is_its_first_token_is_refused():
    """The mirror of the fix-2 guard: an empty TEXT half pools to zero, the padding signature.

    A suffix is appended AFTER the rest and can never be first, so a batch where it is names the
    wrong id or the wrong tokenizer — and the message says so instead of training on it.
    """
    enc = SetEncoder(vocab_size=SMALL.vocab_size, d=SMALL.d, h=SMALL.h, n_layers=SMALL.n_enc,
                     lt=SMALL.lt, lp=SMALL.lp, final_norm=SMALL.enc_final_norm, sig_split_id=SPLIT)
    batch = _batch(SMALL, k_eff=1, lens=[20], sep_at=[0])
    with pytest.raises(ValueError, match="begins with the split token"):
        enc(batch["target"], batch["target_mask"], batch["premise"],
            batch["premise_len"], batch["premise_mask"])


def test_the_fix_2_guard_still_names_its_own_cause():
    """Folding the new refusal into the same reduction must not blur the two messages."""
    enc = SetEncoder(vocab_size=SMALL.vocab_size, d=SMALL.d, h=SMALL.h, n_layers=SMALL.n_enc,
                     lt=SMALL.lt, lp=SMALL.lp, final_norm=SMALL.enc_final_norm, sig_split_id=SPLIT)
    batch = _batch(SMALL, k_eff=1, lens=[20], sep_at=[12])
    batch["premise_len"][0, 0] = 0
    with pytest.raises(ValueError, match="premise_mask disagrees with premise_len"):
        enc(batch["target"], batch["target_mask"], batch["premise"],
            batch["premise_len"], batch["premise_mask"])


# ── THE CONTROL: the arm is not the base arm ─────────────────────────────────────────────────────
def test_the_dual_arm_is_not_the_base_arm():
    """If the split silently did nothing, the A half IS the flat masked mean — bit for bit.

    That is the signature of every way this can land inert, and nothing else in this file would
    notice: a dual model whose B half is a constant and whose A half is the base's pooled vector
    satisfies every other assertion here.
    """
    torch.manual_seed(0)
    base = Scmd(SMALL)
    dual = Scmd(SMALL_DUAL)
    batch = _batch(SMALL, k_eff=2, lens=[20, 30], sep_at=[12, 18])
    a, b = _encode(base, batch), _encode(dual, batch)
    assert not torch.allclose(b.pooled[..., :SMALL.d], a.pooled), (
        "the text half equals the flat masked mean — the marker was never found and this arm is "
        "the base arm wearing a wider key")


def test_the_control_discriminates_because_an_absent_marker_makes_it_fail():
    """The negative twin. A `sig_split_id` naming a token the batch never contains must reproduce
    the inert signature exactly — otherwise the test above passes for reasons of its own."""
    torch.manual_seed(0)
    base = Scmd(SMALL)
    absent = Scmd(replace(SMALL, dual_key=True, sig_split_id=SMALL.vocab_size - 1))
    absent.load_state_dict({k: v for k, v in base.state_dict().items()
                            if not k.startswith(("ptr.ptr_k", "ptr.ptr_in", "encoder.no_sig"))},
                           strict=False)
    batch = _batch(SMALL, k_eff=2, lens=[20, 30], sep_at=[12, 18])
    a, b = _encode(base, batch), _encode(absent, batch)
    assert torch.allclose(b.pooled[..., :SMALL.d], a.pooled, atol=1e-6), (
        "with no marker in the batch the A half MUST be the flat masked mean; if it is not, the "
        "control above is not measuring what it claims to")


# ── the invariants the rest of the model rests on ────────────────────────────────────────────────
def test_pooled_stays_permutation_equivariant_under_the_split():
    """The split is per-slot, so this is structural — asserted anyway, at fp64, because it is the
    first question a reviewer asks of anything that touches `pooled`."""
    torch.manual_seed(0)
    model = Scmd(SMALL_DUAL).double()
    batch = _batch(SMALL, k_eff=3, lens=[20, 30, 25], sep_at=[12, 18, None])
    out = _encode(model, batch)
    perm = torch.randperm(SMALL.k_max)
    swapped = {**batch, "premise": batch["premise"][:, perm],
               "premise_len": batch["premise_len"][:, perm],
               "premise_mask": batch["premise_mask"][:, perm]}
    out2 = _encode(model, swapped)
    with torch.no_grad():
        rel = (out2.pooled - out.pooled[:, perm]).abs().max() / out.pooled.abs().max()
    assert float(rel) < 1e-12, rel


def test_the_ptr_aux_probe_still_runs_because_the_query_stayed_d_wide():
    """`objective.py`'s report-only pointer BCE calls `ptr.logits` with a `d`-wide target summary.

    Widening `ptr_k`'s INPUT is the safe direction and widening `ptr_q` would not be; this pins the
    distinction, because a later "symmetrise the head" edit would break it silently.
    """
    torch.manual_seed(0)
    model = Scmd(SMALL_DUAL)
    batch = _batch(SMALL, k_eff=2, lens=[20, 30], sep_at=[12, 18])
    enc = _encode(model, batch)
    tsum = torch.zeros(1, 1, SMALL.d)
    assert model.ptr.logits(tsum, enc.pooled, enc.slot_mask).shape == (1, 1, SMALL.k_max)


def test_r9_calibrates_against_a_batch_that_actually_carries_markers():
    """`R9_CAL_EDGE_DENSITY`'s rule for the other channel: a calibration batch the arm never visits
    calibrates a model that never runs. Uniform ids carry the marker only by accident, so without
    planting it the whole synthetic batch takes the fallback and the balance is solved against a
    model whose second half is one constant everywhere."""
    rec = Scmd(SMALL_DUAL).r9_calibration
    assert rec["cal_sig_frac"] > 0.9, rec
    assert Scmd(SMALL).r9_calibration["cal_sig_frac"] == 0.0


# ── the refusals ─────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("kw, match", [
    ({"dual_key": True, "sig_split_id": 0}, "split every slot at a special or at nothing"),
    ({"dual_key": True, "sig_split_id": 3}, "split every slot at a special or at nothing"),
    ({"dual_key": False, "sig_split_id": SPLIT}, "knob that does nothing"),
    ({"dual_key": True, "sig_split_id": SPLIT, "sig_bag": True}, "two routes to ONE hypothesis"),
    ({"dual_key": True, "sig_split_id": SPLIT, "encoder_kind": "gnn_mp", "mp_rounds": 2},
     "shape error rather than a combination"),
])
def test_the_dual_key_refusals(kw, match):
    with pytest.raises(ValueError, match=match):
        replace(SMALL, **kw)


def test_two_d_may_never_equal_k_max():
    """The `sig_vocab == k_max` rule restated for the doubled key: `k_axis_offenders` would flag it,
    and it should — a key axis that happens to equal K is how a K-shaped parameter gets in."""
    with pytest.raises(ValueError, match="would carry a K-sized axis"):
        replace(SMALL, dual_key=True, sig_split_id=SPLIT, k_max=2 * SMALL.d)


def test_the_head_defaults_to_a_d_wide_key_so_every_existing_caller_is_unchanged():
    h = PointerHead(SMALL.d)
    assert h.key_dim == SMALL.d and h.ptr_k.in_features == SMALL.d


# ── the registered arms ──────────────────────────────────────────────────────────────────────────
def test_the_registered_dual_tiers_are_the_pre_registered_ones():
    """`ENCODERS` gains no key — the split is inside `SetEncoder`, not a refiner in the seam — so the
    fixture that pins the legal arm set cannot name these through the registry and names them
    directly. An arm not in the fixture is not an arm; adding one is a dated commit."""
    fx = json.loads((pathlib.Path(__file__).parent.parent / "fixtures"
                     / "encoder_kinds_prereg.json").read_text())
    assert sorted(n for n, c in TIERS.items() if c.dual_key) == fx["dual_key_tiers"]
    assert sorted(ENCODERS) == fx["kinds"], "the readout arm must not have added an encoder kind"


def test_every_registered_dual_tier_splits_at_the_ms16ks_marker():
    """Both sig shard families are built with `ms16ks`, so a registered arm naming any other id
    would be refused at run start — better to be unable to express it."""
    for name, cfg in TIERS.items():
        if cfg.dual_key:
            assert cfg.sig_split_id == MS16KS_SIG_ID, name


# ── the attribution control ──────────────────────────────────────────────────────────────────────
SMALL_NULL = replace(SMALL_DUAL, null_channel=True)


def test_the_null_arm_differs_from_the_dual_arm_in_exactly_two_solved_scalars() -> None:
    """The property that makes `dual - null` a clean contrast, asserted rather than assumed.

    Both arms have the same shapes, so the init RNG stream is the same and every WEIGHT is drawn
    identically. The only tensors that may differ are the two R9 solves — `ptr.balance` and
    `ptr.ptr_q.weight`, the latter by a single scalar — and that difference is MATCHING rather than
    confounding: both arms are calibrated to the same two pre-registered bands, so they start at the
    same pointer mass and the same argmax rate. A third differing tensor would mean the control and
    the arm are not the same model with one switch flipped.
    """
    torch.manual_seed(0)
    dual, null = Scmd(SMALL_DUAL), Scmd(SMALL_NULL)
    a, b = dual.state_dict(), null.state_dict()
    assert set(a) == set(b)
    differ = sorted(k for k in a if not torch.equal(a[k], b[k]))
    assert differ == ["ptr.balance", "ptr.ptr_q.weight"], differ
    ratio = (a["ptr.ptr_q.weight"] / b["ptr.ptr_q.weight"]).flatten()
    assert torch.allclose(ratio, ratio[0]), "ptr_q must differ by R9's scalar alone, not elementwise"


def test_the_null_arm_costs_no_parameters_over_the_dual_arm() -> None:
    """`null_channel` must not appear in `expected_params`, and this absence IS the contract: a
    control that is cheaper or dearer than the arm prices something other than the switch."""
    assert SMALL_NULL.expected_params() == SMALL_DUAL.expected_params()
    assert Scmd(SMALL_NULL).n_params() == SMALL_NULL.expected_params()


def test_the_null_arms_text_half_is_the_flat_masked_mean_the_single_stream_arm_computes() -> None:
    """What makes it the right control: stream A is bit-for-bit the `-tok` arm's pooled key.

    This is the exact assertion `test_the_dual_arm_is_not_the_base_arm` REFUSES for a real dual arm,
    and the two must not be confused — the control is defined by being what that test rejects.
    """
    torch.manual_seed(0)
    base, null = Scmd(SMALL), Scmd(SMALL_NULL)
    batch = _batch(SMALL, k_eff=2, lens=[20, 30], sep_at=[12, 18])
    a, b = _encode(base, batch), _encode(null, batch)
    assert torch.allclose(b.pooled[..., :SMALL.d], a.pooled, atol=1e-6), (
        "the null arm's A half must BE the flat masked mean — if it is not, the marker was still "
        "found and this is not a null channel")


def test_the_null_arms_second_half_is_one_constant_across_every_real_slot() -> None:
    torch.manual_seed(0)
    enc = Scmd(SMALL_NULL).encoder
    with torch.no_grad():
        enc.no_sig.normal_()
    batch = _batch(SMALL, k_eff=3, lens=[20, 30, 25], sep_at=[12, 18, None])
    out = enc(batch["target"], batch["target_mask"], batch["premise"],
              batch["premise_len"], batch["premise_mask"])
    d = SMALL.d
    for i in range(3):
        assert torch.equal(out.pooled[0, i, d:], enc.no_sig), i
    assert torch.equal(out.pooled[0, 3], torch.zeros(2 * d)), "a pad slot is still zero in both"


def test_null_channel_without_dual_key_is_refused() -> None:
    with pytest.raises(ValueError, match="knob that does nothing"):
        replace(SMALL, null_channel=True)

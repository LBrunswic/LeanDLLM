"""P17's objective knobs: the pad weight, the `<eos>` terminator, and flat / CART weighting.

Every knob is inert at its default, and the first tests here are the ones that say so against the
shipped arithmetic written out independently — a knob that moves the default path moves every
committed loss figure and every resume.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, PAD_ID  # noqa: E402
from scmd.model.noise import corrupt  # noqa: E402
from scmd.model.objective import (  # noqa: E402
    CLASS_CONTENT,
    CLASS_EOS,
    CLASS_POINTER,
    CLASS_TAIL,
    MdlmObjective,
    ObjectiveError,
    _ce_from_gathered,
    _gather_masked,
    _terms_from_positions,
    cart_weights,
    encode_batch,
    position_classes,
    with_eos,
)
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 12
LENGTHS = (5, LY, 3)


def model() -> Scmd:
    return Scmd(ScmdConfig(vocab_size=V, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP,
                           k_max=K, init_seed=0))


def padded_batch(seed: int = 0) -> dict:
    """Right-padded proofs of unequal length, one filling the canvas, with a pointer label each."""
    g = torch.Generator().manual_seed(seed)
    b = len(LENGTHS)
    proof = torch.full((b, LY), PAD_ID, dtype=torch.long)
    mask = torch.zeros(b, LY, dtype=torch.bool)
    for i, n in enumerate(LENGTHS):
        proof[i, :n] = torch.randint(8, V, (n,), generator=g)
        proof[i, 1] = V + int(torch.randint(0, K, (1,), generator=g))
        mask[i, :n] = True
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof, "proof_mask": mask}


def fixed_corruption(obj: MdlmObjective, batch: dict, seed: int = 7):
    g = torch.Generator().manual_seed(seed)
    t = torch.tensor([0.3, 0.6, 0.95])
    return corrupt(obj.target(batch), t=t, schedule=obj.schedule, spans=None, p_tac=0.0,
                   generator=g, mask_id=obj.mask_id)


def shipped_terms(obj: MdlmObjective, m: Scmd, batch: dict, c) -> tuple[float, float]:
    """The pre-P17 `terms`, written out: gather, fp32 CE, `1/t` per position, Σw·ce and Σw."""
    enc = encode_batch(m, batch)
    logits = m.decode(enc, c.y_noisy)
    flat, gold = _gather_masked(logits, batch["proof"], c.masked)
    losses = _ce_from_gathered(flat, gold)
    t_pos = c.t.unsqueeze(1).expand_as(c.masked).reshape(-1)[c.masked.reshape(-1)]
    w = obj.schedule.weight(t_pos).to(losses.dtype)
    out = _terms_from_positions(losses, w, t_pos, n_examples=3)
    return float(out.loss_sum.detach()), out.denom


# ── defaults are the shipped objective ───────────────────────────────────────────────────────────
def test_the_default_objective_is_bitwise_the_shipped_arithmetic():
    torch.manual_seed(0)
    m, batch = model(), padded_batch()
    obj = MdlmObjective(p_tac=0.0, seed=0)
    c = fixed_corruption(obj, batch)
    got = obj.terms(m, batch, corruption=c)
    want_sum, want_denom = shipped_terms(obj, m, batch, c)
    assert float(got.loss_sum) == want_sum
    assert got.denom == want_denom
    assert not obj.reweighted


def test_explicit_defaults_are_the_same_objective_as_no_arguments():
    m, batch = model(), padded_batch()
    a = MdlmObjective(p_tac=0.0, seed=3)
    b = MdlmObjective(p_tac=0.0, seed=3, pad_weight=1.0, pad_norm="base", eos_terminator=False,
                      t_weight="inv_t", cart_p=0.0, cart_prefix=True)
    ta, tb = a.terms(m, batch), b.terms(m, batch)
    assert float(ta.loss_sum) == float(tb.loss_sum)
    assert ta.denom == tb.denom and ta.bucket_sums == tb.bucket_sums


# ── `<eos>` ──────────────────────────────────────────────────────────────────────────────────────
def test_eos_is_written_at_each_proofs_end_and_nowhere_else():
    batch = padded_batch()
    y = with_eos(batch["proof"], batch["proof_mask"])
    for i, n in enumerate(LENGTHS):
        assert torch.equal(y[i, :n], batch["proof"][i, :n]), "the proof itself must be untouched"
        if n < LY:
            assert int(y[i, n]) == EOS_ID
            assert bool((y[i, n + 1:] == PAD_ID).all())
        else:
            assert torch.equal(y[i], batch["proof"][i]), "a canvas-filling proof gets no <eos>"
    assert int((y == EOS_ID).sum()) == sum(1 for n in LENGTHS if n < LY)


def test_eos_needs_the_proof_mask_and_says_so():
    batch = padded_batch()
    del batch["proof_mask"]
    with pytest.raises(ObjectiveError, match="proof_mask"):
        MdlmObjective(p_tac=0.0, eos_terminator=True).target(batch)


def test_the_eos_arm_trains_the_terminator_as_the_gold_label():
    m, batch = model(), padded_batch()
    obj = MdlmObjective(p_tac=0.0, seed=0, eos_terminator=True)
    c = obj.draw(batch, t=torch.full((3,), 0.999))
    s = obj.score_positions(m, batch, corruption=c)
    assert int((s.gold == EOS_ID).sum()) == int((s.classes == CLASS_EOS).sum()) > 0
    assert int((s.gold[s.classes == CLASS_EOS] != EOS_ID).sum()) == 0


# ── classes ──────────────────────────────────────────────────────────────────────────────────────
def test_position_classes_partition_the_canvas():
    batch = padded_batch()
    y = with_eos(batch["proof"], batch["proof_mask"])
    cls = position_classes(y, batch["proof_mask"], V)
    for i, n in enumerate(LENGTHS):
        assert int(cls[i, 1]) == CLASS_POINTER
        body = cls[i, :n]
        assert bool(((body == CLASS_CONTENT) | (body == CLASS_POINTER)).all())
        if n < LY:
            assert int(cls[i, n]) == CLASS_EOS
            assert bool((cls[i, n + 1:] == CLASS_TAIL).all())
    plain = position_classes(batch["proof"], batch["proof_mask"], V)
    assert int((plain == CLASS_EOS).sum()) == 0, "a corpus with no <eos> has an empty eos class"
    assert torch.equal(plain == CLASS_TAIL, ~batch["proof_mask"])


def test_class_losses_add_up_to_the_whole_loss():
    m, batch = model(), padded_batch()
    obj = MdlmObjective(p_tac=0.0, seed=0)
    s = obj.score_positions(m, batch, corruption=fixed_corruption(obj, batch))
    whole = float((s.losses * s.base_weights).sum())
    parts = sum(float((s.losses * s.base_weights)[s.classes == k].sum()) for k in range(4))
    assert math.isclose(whole, parts, rel_tol=1e-6)


# ── the pad weight ───────────────────────────────────────────────────────────────────────────────
def test_base_norm_reweights_the_tail_and_leaves_the_denominator_alone():
    m, batch = model(), padded_batch()
    ref = MdlmObjective(p_tac=0.0, seed=0)
    c = fixed_corruption(ref, batch)
    s = ref.score_positions(m, batch, corruption=c)
    wl = s.losses * s.base_weights
    tail = s.classes == CLASS_TAIL
    obj = MdlmObjective(p_tac=0.0, seed=0, pad_weight=0.1, pad_norm="base")
    got = obj.terms(m, batch, corruption=c)
    assert got.denom == pytest.approx(float(s.base_weights.double().sum()), rel=1e-12)
    want = float(wl[~tail].sum()) + 0.1 * float(wl[tail].sum())
    assert float(got.loss_sum) == pytest.approx(want, rel=1e-5)


def test_weighted_norm_shrinks_the_denominator_with_the_tail():
    m, batch = model(), padded_batch()
    ref = MdlmObjective(p_tac=0.0, seed=0)
    c = fixed_corruption(ref, batch)
    s = ref.score_positions(m, batch, corruption=c)
    tail = s.classes == CLASS_TAIL
    obj = MdlmObjective(p_tac=0.0, seed=0, pad_weight=0.1, pad_norm="weighted")
    got = obj.terms(m, batch, corruption=c)
    want = float(s.base_weights[~tail].double().sum()) + 0.1 * float(
        s.base_weights[tail].double().sum())
    # the class weight multiplies in fp32 before the fp64 sum, so the tolerance is fp32's
    assert got.denom == pytest.approx(want, rel=1e-6)
    assert sum(got.bucket_denoms) == pytest.approx(got.denom, rel=1e-9)


def test_content_norm_divides_by_content_and_pointer_weight_only():
    """V6 generation 1 (A2): the numerator is `base`'s — the tail at `pad_weight`, `<eos>` at 1 —
    and the denominator is `Σ base_w` over CONTENT and POINTER positions only, `<eos>` excluded so
    an arm with the terminator and one without share the key."""
    from scmd.model.objective import PAD_NORMS

    assert PAD_NORMS == ("base", "weighted", "content")
    m, batch = model(), padded_batch()
    for eos in (False, True):
        ref = MdlmObjective(p_tac=0.0, seed=0, eos_terminator=eos)
        c = fixed_corruption(ref, batch)
        s = ref.score_positions(m, batch, corruption=c)
        wl = s.losses * s.base_weights
        tail = s.classes == CLASS_TAIL
        keep = (s.classes == CLASS_CONTENT) | (s.classes == CLASS_POINTER)
        obj = MdlmObjective(p_tac=0.0, seed=0, pad_weight=0.1, pad_norm="content",
                            eos_terminator=eos)
        assert obj.reweighted
        got = obj.terms(m, batch, corruption=c)
        assert got.denom == pytest.approx(float(s.base_weights[keep].double().sum()), rel=1e-12)
        assert got.denom < float(s.base_weights.double().sum())
        want = float(wl[~tail].sum()) + 0.1 * float(wl[tail].sum())
        assert float(got.loss_sum) == pytest.approx(want, rel=1e-5)
        base = MdlmObjective(p_tac=0.0, seed=0, pad_weight=0.1, pad_norm="base",
                             eos_terminator=eos).terms(m, batch, corruption=c)
        assert float(got.loss_sum) == float(base.loss_sum), "same numerator as base"
        assert sum(got.bucket_denoms) == pytest.approx(got.denom, rel=1e-9)
        if eos:
            n_eos = int((s.classes == CLASS_EOS).sum())
            assert n_eos > 0
            assert got.denom == pytest.approx(float(s.base_weights[keep].double().sum()))
            assert got.denom < float(s.base_weights[~tail].double().sum()), "<eos> is out"
    # The ratio the clip rescale is pre-registered from, on this toy: strictly above 1.
    assert float(s.base_weights.double().sum()) / got.denom > 1.0


def test_a_zero_pad_weight_is_refused_because_length_lives_in_the_tail():
    with pytest.raises(ObjectiveError, match="pad_weight"):
        MdlmObjective(pad_weight=0.0)


def test_unknown_knob_values_are_refused():
    with pytest.raises(ObjectiveError):
        MdlmObjective(pad_norm="mean")
    with pytest.raises(ObjectiveError, match="pad_norm"):
        MdlmObjective(pad_norm="contents")          # the new value's near-miss is still a typo
    with pytest.raises(ObjectiveError, match="pad_norm"):
        MdlmObjective(pad_norm="Content")
    with pytest.raises(ObjectiveError):
        MdlmObjective(t_weight="linear")
    with pytest.raises(ObjectiveError, match="cart_p"):
        MdlmObjective(t_weight="cart")
    with pytest.raises(ObjectiveError, match="does nothing"):
        MdlmObjective(cart_p=0.1)


# ── flat and CART ────────────────────────────────────────────────────────────────────────────────
def test_flat_weighting_scores_every_masked_position_at_one():
    m, batch = model(), padded_batch()
    obj = MdlmObjective(p_tac=0.0, seed=0, t_weight="flat")
    c = fixed_corruption(obj, batch)
    got = obj.terms(m, batch, corruption=c)
    assert got.denom == float(c.masked.sum())


def cart_by_hand(masked: torch.Tensor, p: float, prefix: bool) -> torch.Tensor:
    """Eq. 5 as a double loop: ½ Σ_{i unmasked} p (1−p)^(|n−i|−1), plus the virtual position −1."""
    b, ly = masked.shape
    out = torch.zeros(b, ly, dtype=torch.float64)
    for r in range(b):
        for n in range(ly):
            acc = 0.0
            for i in range(ly):
                if i != n and not bool(masked[r, i]):
                    acc += p * (1 - p) ** (abs(n - i) - 1)
            if prefix:
                acc += p * (1 - p) ** n
            out[r, n] = 0.5 * acc
    return out


@pytest.mark.parametrize("p", [0.05, 0.3, 0.9])
@pytest.mark.parametrize("prefix", [True, False])
def test_cart_weights_match_dreams_equation_written_as_a_loop(p, prefix):
    g = torch.Generator().manual_seed(1)
    masked = torch.rand(4, LY, generator=g) < 0.6
    got = cart_weights(masked, p, prefix=prefix).double()
    assert torch.allclose(got, cart_by_hand(masked, p, prefix), atol=2e-6)


def test_cart_underweights_the_far_tail_at_high_noise_when_the_prefix_is_clean():
    """The mechanism CART is in this campaign for: at t≈1 nothing on the canvas is unmasked, so the
    only context is the clean conditioning at the head, and weight decays along the canvas."""
    ly = 384
    masked = torch.ones(1, ly, dtype=torch.bool)
    w = cart_weights(masked, 0.05, prefix=True)[0]
    assert float(w[0]) > 10.0 * float(w[80]) > 0.0
    assert float(w[300]) < 1e-6
    assert float(cart_weights(masked, 0.05, prefix=False).abs().max()) == 0.0


def test_cart_objective_runs_end_to_end_and_puts_less_weight_on_the_tail():
    m, batch = model(), padded_batch()
    obj = MdlmObjective(p_tac=0.0, seed=0, t_weight="cart", cart_p=0.3)
    c = obj.draw(batch, t=torch.full((3,), 0.999))
    s = obj.score_positions(m, batch, corruption=c)
    out = obj.fold(s)
    assert torch.isfinite(out.loss_sum) and out.denom > 0
    head = s.base_weights[s.classes != CLASS_TAIL].mean()
    tail = s.base_weights[s.classes == CLASS_TAIL].mean()
    assert float(tail) < float(head)

"""M3's primitives: the failures GAP-M3-001 is made of, each excluded by name.

The gap is not "attention cannot take a mask" — the skeleton's attention took one. It is that every
call site passed `None`, and a forward pass with `None` looks exactly like a forward pass without it.
So these tests are about what a mask MUST change and about the two ways a correct mask still goes
wrong: a fully-masked row is `NaN` rather than zero, and `True` means the opposite thing in the two
conventions that could plausibly be meant.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.model.layers import (  # noqa: E402
    MASK_TRUE_MEANS_REAL,
    DecoderLayer,
    EncoderLayer,
    MultiHeadAttention,
    lengths_to_mask,
    masked_mean,
)

D, H = 16, 4


def _seeded(fn, seed: int = 0):
    torch.manual_seed(seed)
    return fn()


# ── the convention ───────────────────────────────────────────────────────────────────────────────
def test_the_mask_convention_is_true_means_real():
    """The two plausible conventions differ by a `~`, and the wrong one trains without complaint.

    A model that attends only to padding still produces logits, still has a falling loss for a
    while, and is wrong in a way no shape check can see. `MASK_TRUE_MEANS_REAL` exists so the
    convention is asserted rather than trusted, and the assertion is that a key marked `False` is
    the one that gets ignored.
    """
    assert MASK_TRUE_MEANS_REAL is True
    att = _seeded(lambda: MultiHeadAttention(D, H))
    x = torch.randn(1, 6, D)
    keep_first_three = torch.tensor([[True, True, True, False, False, False]])
    with torch.no_grad():
        base = att(x, key_padding_mask=keep_first_three)
        x2 = x.clone()
        x2[:, 3:] = torch.randn(1, 3, D) * 100      # scribble over the IGNORED half
        changed = att(x2, key_padding_mask=keep_first_three)
    assert torch.allclose(base[:, :3], changed[:, :3], atol=0, rtol=0), (
        "keys marked False still reached the attention output: the convention is inverted"
    )


def test_a_key_padding_mask_is_required_and_has_no_default():
    """GAP-M3-001's fix at the level the defect was at.

    The skeleton's signature read `kpm=None`, and all four call sites took the default. A caller
    with genuinely no padding — the decoder over the proof block, where `<pad>` is a token to be
    PREDICTED — must type `None` and say why.
    """
    att = MultiHeadAttention(D, H)
    with pytest.raises(TypeError):
        att(torch.randn(1, 4, D))          # type: ignore[call-arg]


def test_a_non_bool_mask_is_refused_rather_than_silently_broadcast():
    """A float mask is additive in SDPA and a bool mask is boolean. Passing 1.0/0.0 floats would be
    read as +1/0 attention bias — a mild reweighting instead of a hard exclusion, which is exactly
    the kind of wrong that trains."""
    att = MultiHeadAttention(D, H)
    with pytest.raises(TypeError, match="bool"):
        att(torch.randn(1, 4, D), key_padding_mask=torch.ones(1, 4))


# ── the NaN that survives a multiply by zero ─────────────────────────────────────────────────────
def test_a_fully_padded_slot_does_not_poison_the_batch_with_nan():
    """`softmax` over a row of `-inf` is `0/0`, and `0 * NaN` is `NaN`.

    A padded `BASE` slot has `premise_len = 0`, so every key in its own self-attention is masked and
    every one of its `Lp` rows is dead. Left as `NaN` it reaches the pooled vectors of the slots that
    ARE real through a single reduction, and the loss becomes `nan` on the step that first draws
    `K = 8`. The fix is structural: a dead row is given a permissive mask so the softmax is finite,
    and its output is then zeroed explicitly.
    """
    att = _seeded(lambda: MultiHeadAttention(D, H))
    x = torch.randn(3, 5, D)
    kpm = torch.ones(3, 5, dtype=torch.bool)
    kpm[1] = False                                   # row 1 is entirely padding
    with torch.no_grad():
        y = att(x, key_padding_mask=kpm)
    assert torch.isfinite(y).all(), "a fully-masked attention row produced NaN"
    assert torch.equal(y[1], torch.zeros_like(y[1])), "a dead row's output must be exactly zero"
    assert not torch.equal(y[0], torch.zeros_like(y[0])), "live rows must be unaffected"


def test_a_dead_row_does_not_change_its_neighbours():
    """The zeroing must not be achieved by anything that couples rows.

    Rows are independent in attention, so row 1 going dead must leave rows 0 and 2 bitwise identical
    to a run where row 1 was live. A `nan_to_num` applied to the whole tensor would pass the previous
    test and fail this one only if it also perturbed the others — this pins that it does not.
    """
    att = _seeded(lambda: MultiHeadAttention(D, H))
    x = torch.randn(3, 5, D)
    live = torch.ones(3, 5, dtype=torch.bool)
    dead = live.clone()
    dead[1] = False
    with torch.no_grad():
        a, b = att(x, key_padding_mask=live), att(x, key_padding_mask=dead)
    assert torch.equal(a[0], b[0]) and torch.equal(a[2], b[2])


# ── causality ────────────────────────────────────────────────────────────────────────────────────
def test_causal_self_attention_cannot_see_the_future():
    """§9's AR arm is `causal=True` and nothing else, so this mask is the entire baseline.

    Tested by perturbing a later position and checking an earlier output is bitwise unchanged —
    `allclose` would let a 1e-9 leak through, and a leak of any size means the AR arm is not
    autoregressive.
    """
    att = _seeded(lambda: MultiHeadAttention(D, H, causal=True))
    x = torch.randn(1, 8, D)
    with torch.no_grad():
        base = att(x, key_padding_mask=None)
        x2 = x.clone()
        x2[:, 5:] += 10.0
        after = att(x2, key_padding_mask=None)
    assert torch.equal(base[:, :5], after[:, :5])
    assert not torch.equal(base[:, 5:], after[:, 5:])


def test_bidirectional_self_attention_does_see_the_future():
    """The negative control. Without it the previous test also passes on a model that ignores its
    input entirely, which is the failure mode of a mask applied twice."""
    att = _seeded(lambda: MultiHeadAttention(D, H, causal=False))
    x = torch.randn(1, 8, D)
    with torch.no_grad():
        base = att(x, key_padding_mask=None)
        x2 = x.clone()
        x2[:, 5:] += 10.0
        after = att(x2, key_padding_mask=None)
    assert not torch.equal(base[:, :5], after[:, :5])


# ── masked mean ──────────────────────────────────────────────────────────────────────────────────
def test_masked_mean_ignores_padding_and_agrees_with_the_hand_computation():
    """Fix 2. `xp.mean(1)` over all `Lp` positions is the skeleton's pooling; at `K = 8` it averages
    56 slots of `<pad>` into every pointer key."""
    x = torch.arange(12, dtype=torch.float64).reshape(1, 6, 2)
    mask = torch.tensor([[True, True, True, False, False, False]])
    got = masked_mean(x, mask, dim=1)
    want = x[0, :3].mean(0, keepdim=True)
    assert torch.allclose(got, want, atol=0, rtol=0)
    assert not torch.allclose(got, x.mean(1)), "the unmasked mean must differ, or the test is empty"


def test_an_empty_group_pools_to_exactly_zero_and_not_to_nan():
    """`sum / count` at `count = 0` is `NaN`, and `torch.where` does not stop a `NaN` in the
    discarded branch from producing `NaN` gradients. Zero is what fix 2 asks for — 'empty slots
    pooled to zero' — and the other half of that fix is `-inf` in the pointer logits, because a zero
    vector is a perfectly good pointer key that a bilinear form can score high."""
    x = torch.randn(2, 4, 3, dtype=torch.float64, requires_grad=True)
    mask = torch.tensor([[True, True, False, False], [False, False, False, False]])
    got = masked_mean(x, mask, dim=1)
    assert torch.equal(got[1], torch.zeros(3, dtype=torch.float64))
    got.sum().backward()
    assert torch.isfinite(x.grad).all(), "an empty group produced NaN gradients"
    assert torch.equal(x.grad[1], torch.zeros_like(x.grad[1]))


def test_masked_mean_refuses_a_non_bool_mask():
    with pytest.raises(TypeError, match="bool"):
        masked_mean(torch.randn(1, 3, 2), torch.ones(1, 3), dim=1)


def test_lengths_to_mask_is_the_one_definition_of_which_tokens_are_real():
    """`collate` ships `premise_len` beside `premise_mask` because a masked mean needs the count and
    recomputing it from the mask is the kind of thing that silently disagrees. This is the single
    derivation both sides use."""
    m = lengths_to_mask(torch.tensor([[0, 3, 5]]), 5)
    assert m.tolist() == [[[False] * 5, [True] * 3 + [False] * 2, [True] * 5]]


# ── the layers ───────────────────────────────────────────────────────────────────────────────────
def test_the_encoder_layer_threads_its_mask_all_the_way_down():
    """A layer that accepts a mask and drops it on the floor is GAP-M3-001 one level up."""
    layer = _seeded(lambda: EncoderLayer(D, H))
    x = torch.randn(1, 6, D)
    kpm = torch.tensor([[True] * 3 + [False] * 3])
    with torch.no_grad():
        a = layer(x, key_padding_mask=kpm)
        x2 = x.clone()
        x2[:, 3:] = 99.0
        b = layer(x2, key_padding_mask=kpm)
    assert torch.equal(a[:, :3], b[:, :3])


def test_the_decoder_layer_masks_its_memory_but_not_its_own_positions():
    """Two different decisions in one layer, and confusing them is a real bug in both directions.

    The MEMORY is masked (a padded `BASE` slot must contribute nothing). The decoder's own `Ly`
    positions are NOT: every one of them is a position the model must produce a token for, and
    `<pad>` past the proof's end is one of the tokens it must produce (§6). Masking them would make
    the model unable to learn where the proof ends; R10 is about the SAMPLER not finalising them
    early, which is `scmd.model.sample`'s problem and not this layer's.
    """
    layer = _seeded(lambda: DecoderLayer(D, H))
    x = torch.randn(1, 4, D)
    mem = torch.randn(1, 7, D)
    mem_mask = torch.tensor([[True] * 4 + [False] * 3])
    with torch.no_grad():
        a = layer(x, mem=mem, mem_mask=mem_mask)
        mem2 = mem.clone()
        mem2[:, 4:] = 99.0
        b = layer(x, mem=mem2, mem_mask=mem_mask)
        x2 = x.clone()
        x2[:, 3:] += 5.0
        c = layer(x2, mem=mem, mem_mask=mem_mask)
    assert torch.equal(a, b), "masked memory positions reached the decoder"
    assert not torch.equal(a[:, :3], c[:, :3]), (
        "a non-causal decoder must see its own later positions; if it does not, the proof block has "
        "been masked as if it were padding"
    )

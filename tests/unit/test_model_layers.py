"""M3's primitives: the failures GAP-M3-001 is made of, each excluded by name.

The gap is not "attention cannot take a mask" — the skeleton's attention took one. It is that every
call site passed `None`, and a forward pass with `None` looks exactly like a forward pass without it.
So these tests are about what a mask MUST change and about the two ways a correct mask still goes
wrong: a fully-masked row is `NaN` rather than zero, and `True` means the opposite thing in the two
conventions that could plausibly be meant.

The last section is about the SECOND kernel path — the FlexAttention `BlockMask` on the decoder's
cross-attention (`references/gpu/notes/optimizations.md` O-14). A faster kernel that computes a
slightly different function is the same class of defect one layer down, so it is held to `[S9]`'s
own fp32 tolerance, and the call-site restriction (cross only, because the encoder's mask is
measured at 0.964x) is a refusal rather than a comment.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.model.layers import (  # noqa: E402
    CROSS_ATTN_BLOCK_SIZE,
    MASK_TRUE_MEANS_REAL,
    DecoderLayer,
    EncoderLayer,
    FlexAttentionUnavailable,
    MultiHeadAttention,
    cross_attention_block_mask,
    flex_attention_available,
    lengths_to_mask,
    masked_mean,
)

D, H = 16, 4

#: `[S9.thresholds].impl_equiv_rel_err_max`, read from `config/gates.toml` by the `gates` fixture
#: rather than written here. It is deliberately the same number as `perm_rel_err_fp32_max`: "the two
#: kernels agree" and "the two premise orders agree" are the same kind of claim — that a change of
#: implementation detail did not change the computed value — and two tolerances would mean one of
#: them was chosen. The dtype is half the rule (`impl_equiv_dtype = "fp32"`): the same comparison
#: measures 1.276e-06 in fp32 and 4.213e-05 in bf16 at the real cross-attention shape, and the
#: second is reduction-order noise over a 5,120-term sum that `[S9]` prices with a different
#: instrument (`bf16_argmax_agree`). Every tensor below is fp32 for that reason.
def _bar(gates) -> float:
    th = gates["S9"]["thresholds"]
    assert th["impl_equiv_dtype"] == "fp32", (
        "the equivalence bar is pre-registered as an fp32 bar; comparing in bf16 measures a "
        "5,120-term reduction order and would refuse a correct implementation 4x over")
    return float(th["impl_equiv_rel_err_max"])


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


# ── the FlexAttention cross-attention path (O-14) ────────────────────────────────────────────────
# `references/gpu/notes/attention.md` §1/§3: the encoder's self-attention mask costs NOTHING (0.964x
# to remove it — a loss) and the decoder's cross-attention mask costs 1.294x, of which a `BlockMask`
# recovers 1.252x. So there is one fast path, it is the cross one, and the tests below are about the
# two things a second kernel can quietly get wrong: computing a different function, and computing
# the same function on the wrong call site.
#
# These run UNCOMPILED, which torch warns about — the unfused path materialises the full score
# matrix. That is the right way round for a test: it is the same arithmetic, it runs on CPU, and it
# means the equivalence claim does not depend on Inductor having been available.


def _rel_err(a, b):
    return float((a - b).abs().max() / b.abs().max())


def _cross_inputs(seed: int = 0, b: int = 3, t: int = 24, s: int = 400):
    #: fp32 explicitly, because the pre-registered bar is an fp32 bar (`impl_equiv_dtype`) and
    #: torch's default dtype is a global anything can move.
    torch.manual_seed(seed)
    x = torch.randn(b, t, D, dtype=torch.float32)
    mem = torch.randn(b, s, D, dtype=torch.float32)
    mask = torch.zeros(b, s, dtype=torch.bool)
    mask[0, :137] = True                 # a partial block boundary, deliberately not a multiple
    mask[1, :s] = True                   # fully real
    mask[2, :1] = True                   # one real key, so the softmax is a single term
    return x, mem, mask


def test_flex_attention_is_either_available_or_says_so_by_name():
    """No third state. `flex_attention_available()` is for a report row and for this test; nothing
    in the model may consult it to choose a path, because a dense kernel taken silently under a
    config that asked for flex is a run 1.25x slower than its own record says."""
    if flex_attention_available():
        from scmd.model.layers import flex_attention_ops
        create_block_mask, flex = flex_attention_ops()
        assert callable(create_block_mask) and callable(flex)
    else:                                                   # pragma: no cover - torch < 2.5
        with pytest.raises(FlexAttentionUnavailable, match="flex_attention"):
            cross_attention_block_mask(torch.ones(1, 8, dtype=torch.bool), q_len=4)


@pytest.mark.skipif(not flex_attention_available(), reason="torch has no flex_attention")
@pytest.mark.needs_accelerator
def test_the_flex_path_and_the_dense_path_compute_the_same_cross_attention(gates):
    """The port's whole claim, in fp32 at `[S9]`'s own `perm_rel_err_fp32_max = 1e-5`.

    Not `allclose` with default tolerances and not bitwise: the two kernels sum the same terms in a
    different order, which is exactly the residual §5.1's invariance gate is written around. What
    the bar excludes is a DIFFERENT function — an off-by-one in the mask, an inverted convention, a
    block that was skipped when it should not have been — all of which are O(1), five orders above.
    """
    x, mem, mask = _cross_inputs()
    att = _seeded(lambda: MultiHeadAttention(D, H, cross=True))
    bm = cross_attention_block_mask(mask, q_len=x.shape[1])
    with torch.no_grad():
        dense = att(x, mem=mem, key_padding_mask=mask)
        flex = att(x, mem=mem, key_padding_mask=mask, block_mask=bm)
    assert _rel_err(flex, dense) < _bar(gates), _rel_err(flex, dense)


@pytest.mark.skipif(not flex_attention_available(), reason="torch has no flex_attention")
@pytest.mark.needs_accelerator
def test_the_flex_path_zeroes_a_dead_row_exactly_as_the_dense_path_does(gates):
    """The module's fix 1, on the second kernel.

    A row with no real key at all is handed a permissive mask so the softmax stays finite, and its
    output is then discarded. Both halves have to be on the flex path too — the `BlockMask` is built
    from the same `mem_mask | ~alive`, so the kernel never meets a query with no live KV block, and
    `alive` still zeroes the row afterwards. Without the first half the kernel divides by an empty
    softmax denominator; without the second the batch carries a meaningless-but-finite row that
    `masked_mean` and the pointer logits would then read.
    """
    x, mem, mask = _cross_inputs()
    mask[1] = False                                          # example 1 has no memory at all
    att = _seeded(lambda: MultiHeadAttention(D, H, cross=True))
    bm = cross_attention_block_mask(mask, q_len=x.shape[1])
    with torch.no_grad():
        dense = att(x, mem=mem, key_padding_mask=mask)
        flex = att(x, mem=mem, key_padding_mask=mask, block_mask=bm)
    assert torch.isfinite(flex).all(), "a dead row produced NaN on the flex path"
    assert torch.equal(flex[1], torch.zeros_like(flex[1]))
    assert torch.equal(dense[1], torch.zeros_like(dense[1]))
    assert _rel_err(flex, dense) < _bar(gates)


@pytest.mark.skipif(not flex_attention_available(), reason="torch has no flex_attention")
def test_the_encoder_self_attention_refuses_a_block_mask():
    """0.964x, measured. Removing the encoder's mask is a 3.6% LOSS, because §5.1's `(B·K, Lp)`
    reshape already turned the slot boundary into a batch boundary and left no block-diagonal to
    skip. So the fast kernel on a self-attention buys nothing and costs; it is refused rather than
    accepted, because in a diff it reads as a speedup being applied more widely."""
    att = MultiHeadAttention(D, H)
    mask = torch.ones(2, 12, dtype=torch.bool)
    bm = cross_attention_block_mask(mask, q_len=12)
    with pytest.raises(ValueError, match="CROSS"):
        att(torch.randn(2, 12, D), key_padding_mask=mask, block_mask=bm)


@pytest.mark.skipif(not flex_attention_available(), reason="torch has no flex_attention")
def test_the_block_mask_is_built_at_the_measured_block_size_and_does_not_need_to_divide_Lp():
    """128 on both axes, and `Lp = 80` does not divide it — which is fine and is a correction.

    The earlier prediction that a non-dividing block would recover only "16.01x of the 64.65x
    ideal" was arithmetic about the ENCODER's slot block-diagonal. The mask that actually costs is
    a cross-attention *padding* mask, whose structure is contiguous valid-prefix runs, and 128 vs 64
    measured 0.41% apart — inside run-to-run noise (`attention.md` §3).
    """
    assert CROSS_ATTN_BLOCK_SIZE == 128
    mask = torch.ones(2, 5 * 80, dtype=torch.bool)          # 400 keys: not a multiple of 128
    bm = cross_attention_block_mask(mask, q_len=24)
    assert bm.BLOCK_SIZE == (128, 128)
    assert tuple(bm.shape) == (2, 1, 24, 400)


def test_a_non_bool_memory_mask_cannot_become_a_block_mask():
    """The same refusal `_alive_rows` makes, one layer earlier: a float mask read as `True == real`
    would build a `BlockMask` that permits every key with a non-zero score."""
    with pytest.raises(TypeError, match="bool"):
        cross_attention_block_mask(torch.ones(2, 8), q_len=4)
    with pytest.raises(ValueError, match=r"\(B, S\)"):
        cross_attention_block_mask(torch.ones(2, 3, 8, dtype=torch.bool), q_len=4)


@pytest.mark.skipif(not flex_attention_available(), reason="torch has no flex_attention")
@pytest.mark.needs_accelerator
def test_the_eager_cpu_flex_path_materialises_the_matrix_this_change_exists_to_avoid():
    """A FACT ABOUT TORCH, pinned so it is re-checked instead of remembered — and the pin had to be
    rewritten once already, which is the more useful half of the story.

    THE FIRST DRAFT PINNED THE WRONG HOST'S TORCH. It asserted
    `NotImplementedError: FlexAttention does not support backward on CPU`, which is what the laptop's
    **torch 2.13.0+cu130** raises. node1 runs **2.10.0+cu128**, where the same call RUNS and produces
    a finite gradient — so the test went red on the one machine whose behaviour matters. Measured on
    both hosts the same day **[m]**:

    | | laptop 2.13.0+cu130 | node1 2.10.0+cu128 |
    |---|---|---|
    | eager CPU backward | `NotImplementedError` | runs, `grad` finite |
    | Inductor CPU lowering, small shape | works | works |
    | eager CPU forward warns it materialises | yes | yes |

    Two corrections fall out. The claim that *"Inductor's CPU backend does not lower flex_attention"*
    is **false at this shape on both hosts** — whatever raised `LoweringException` in the model-level
    composition is shape- or graph-specific and is not a property of the CPU backend, so it must not
    be written down as one. And backward availability is a **version** fact, not a platform fact, so
    it cannot carry the CUDA refusal: a pin that is version-dependent turns a torch upgrade into a
    red suite for no defect.

    WHAT DOES CARRY THE REFUSAL is the row below, and it holds on both hosts because it is what torch
    itself says: an uncompiled `flex_attention` *"will use an unfused implementation that materializes
    the full scores matrix instead of generating a fused kernel"*. That is precisely the cost this
    whole change exists to delete — a materialised `(Ly, K·Lp)` score matrix is the 200 MiB object
    `references/gpu/` finding 6 measures the `(B·K, Lp)` reshape against. So the eager CPU path is not
    a degraded fast path, it is the slow path wearing the fast path's name, and
    `scmd.train.run.build_runner` is right to refuse it on a non-CUDA device whether or not backward
    happens to work there.

    **If this test fails, torch has fused the CPU path** — a note to update and a refusal to revisit,
    not a test to delete.
    """
    import warnings

    from torch.nn.attention import flex_attention as _fa

    x, mem, mask = _cross_inputs()
    att = _seeded(lambda: MultiHeadAttention(D, H, cross=True))
    bm = cross_attention_block_mask(mask, q_len=x.shape[1])

    # `_warn_once` is per PROCESS, not per call: torch keeps a `_WARNINGS_SHOWN` set and stays
    # silent forever after the first hit. Under `pytest` some earlier test in the same process has
    # usually already spent it, so a naive `catch_warnings` here records nothing and the assertion
    # below passes or fails on test ORDER rather than on torch's behaviour. Snapshot and restore it
    # rather than clearing it outright, so this test cannot suppress a warning another one is
    # waiting for.
    shown = set(_fa._WARNINGS_SHOWN)
    try:
        _fa._WARNINGS_SHOWN.clear()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with torch.no_grad():
                att(x, mem=mem, key_padding_mask=mask, block_mask=bm)
    finally:
        _fa._WARNINGS_SHOWN.clear()
        _fa._WARNINGS_SHOWN.update(shown)
    said = [str(w.message) for w in caught]
    assert any("materializes the full scores matrix" in m for m in said), (
        "torch no longer warns that the uncompiled CPU flex path materialises the full score "
        f"matrix. If it has been fused, build_runner's non-CUDA refusal can be revisited. Got: "
        f"{said}")

    # The dense path on the same inputs is differentiable, so nothing this module does to the graph
    # is responsible for whatever the flex path's backward does on a given torch.
    x.requires_grad_(True)
    att(x, mem=mem, key_padding_mask=mask).sum().backward()
    assert x.grad is not None and torch.isfinite(x.grad).all()

"""X-071's block-AR masking: the estimator is exact for the block factorisation, and its negatives fail.

THE IDENTITY. Under a context-independent model (per-position cross-entropy `c_i` that does not
depend on the canvas), a block row's estimator `n · w(t) · Σ_{i ∈ block b, masked} c_i`, with `b`
uniform over the row's `n` blocks, has expectation `Σ_{i < E} c_i` — `E = min(Ly, L + 1)`, the
proof plus its end marker — for ANY `t`: the `1/t` cancels the masking rate inside the block (MDLM's
reduction, `objective.py`'s module docstring) and the `n` cancels the uniform block pick. That is
`Σ_b NELBO_b`, the block factorisation's bound (`arriola2025blockdiffusion`).

Checked two ways, as the workload's §3 asks of the tree estimator:
  * EXACT enumeration over every mask of a 6-position canvas and every block, conditional on `t`,
    through the shipped `block_ar` and `MdlmObjective.terms` (`unit`);
  * Monte Carlo through `nelbo_monte_carlo`, the shipped draw path, within 2% at 1e5 draws (`cpu`).
Each paired with NEGATIVE CONTROLS that must fail: the weight without the block count, a block
pick that is not uniform, and a forward process that masks later blocks but scores them.
"""
from __future__ import annotations

import itertools
from dataclasses import replace

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, PAD_ID  # noqa: E402
from scmd.model.noise import (  # noqa: E402
    BLOCK_LEN,
    Corruption,
    NoiseError,
    Span,
    block_ar,
    block_bounds,
    corrupt,
)
from scmd.model.objective import (  # noqa: E402
    MdlmObjective,
    ObjectiveError,
    nelbo_monte_carlo,
    per_position_ce,
)

V, K, LT = 24, 3, 5


class FixedLogits:
    """Context-independent: the logits do not read `y`, so `c_i` is a constant per position."""

    def __init__(self, ly: int, seed: int = 3) -> None:
        g = torch.Generator().manual_seed(seed)
        self.logits = torch.randn(1, ly, V + K, generator=g) * 1.5
        self.logits[..., MASK_ID] = float("-inf")
        self.ly = ly

        class cfg:  # noqa: N801
            causal = False
            vocab_size = V
            k_max = K
        cfg.ly = ly
        self.cfg = cfg

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        return self.logits.expand(y.shape[0], self.ly, V + K)


def one_row(ly: int, length: int, *, seed: int = 0, spans=None) -> dict:
    g = torch.Generator().manual_seed(seed)
    proof = torch.full((1, ly), PAD_ID, dtype=torch.long)
    proof[0, :length] = torch.randint(8, V, (length,), generator=g)
    if length > 1:
        proof[0, 1] = V + 1                                    # a pointer label
    mask = torch.zeros(1, ly, dtype=torch.bool)
    mask[0, :length] = True
    out = {"target": torch.randint(8, V, (1, LT), generator=g),
           "target_mask": torch.ones(1, LT, dtype=torch.bool),
           "premise": torch.randint(8, V, (1, K, 2), generator=g),
           "premise_len": torch.full((1, K), 2), "premise_mask": torch.ones(1, K, dtype=torch.bool),
           "proof": proof, "proof_mask": mask}
    if spans is not None:
        out["spans"] = [spans]
    return out


# ── the partition ────────────────────────────────────────────────────────────────────────────────
def test_fixed_blocks_are_aligned_at_zero_and_end_one_past_the_proof():
    assert block_bounds(70, 512, 32) == ([0, 32, 64, 71], False)
    assert block_bounds(64, 512, 32) == ([0, 32, 64, 65], False), "the end marker is its own block"
    assert block_bounds(512, 512, 32)[0][-1] == 512, "a canvas-filling proof has no end marker"
    assert block_bounds(0, 512, 32) == ([0, 1], False), "an empty proof still scores its <eos>"
    assert block_bounds(5, 512)[0] == [0, 6] and BLOCK_LEN == 32


def test_tactic_blocks_cut_at_span_starts_and_fall_back_without_one():
    units = [Span(0, 4), Span(10, 20), Span(25, 31)]
    assert block_bounds(30, 512, 32, units=units) == ([0, 10, 25, 31], False)
    assert block_bounds(30, 512, 8, units=[]) == ([0, 8, 16, 24, 31], True)
    assert block_bounds(30, 512, 8, units=[Span(40, 44)])[1] is True, "no span inside the extent"
    assert block_bounds(30, 512, 8, units=[Span(0, 31)]) == ([0, 31], False)


def test_a_block_row_is_clean_before_scored_inside_and_masked_after():
    ly, length = 20, 13
    y0 = one_row(ly, length)["proof"].expand(4, ly).clone()
    t = torch.full((4,), 0.6, dtype=torch.float64)
    c = corrupt(y0, t=t, generator=torch.Generator().manual_seed(1))
    picks = torch.tensor([0.1, 0.4, 0.6, 0.95])
    out = block_ar(c, y0, torch.full((4,), length), p_block=1.0, block_len=4,
                   draws=(torch.zeros(4), picks))
    bounds = [0, 4, 8, 12, 14]
    for r in range(4):
        k = int(float(picks[r]) * 4)
        lo, hi = bounds[k], bounds[k + 1]
        assert (int(out.block_lo[r]), int(out.block_hi[r])) == (lo, hi)
        assert torch.equal(out.y_noisy[r, :lo], y0[r, :lo]), "the prefix is the gold, unmasked"
        assert bool((out.y_noisy[r, hi:] == MASK_ID).all()), "later blocks are all <mask>"
        assert torch.equal(out.y_noisy[r, lo:hi], c.y_noisy[r, lo:hi]), "block b keeps c's mask"
        assert torch.equal(out.masked[r], c.masked[r] & (torch.arange(ly) >= lo)
                           & (torch.arange(ly) < hi)), "only block b's masked positions are scored"
        assert float(out.row_scale[r]) == 4.0
    assert bool(out.block.all())


def test_a_token_row_of_a_block_batch_is_corrupted_exactly_as_at_p_block_zero():
    """`block_ar`'s two uniforms are drawn AFTER `corrupt`'s, so the token rows are the p_block = 0
    rows, and the stream advances by exactly 2B uniforms more."""
    b, ly = 6, 16
    batch = {"proof": torch.randint(8, V, (b, ly), generator=torch.Generator().manual_seed(2)),
             "proof_mask": torch.ones(b, ly, dtype=torch.bool)}
    a = MdlmObjective(p_tac=0.0, seed=9)
    z = MdlmObjective(p_tac=0.0, seed=9, p_block=0.5, block_len=4)
    ca, cz = a.draw(batch), z.draw(batch)
    tok = ~cz.block
    assert bool(tok.any()) and bool(cz.block.any()), "seed 9 should give both kinds of row"
    assert torch.equal(ca.y_noisy[tok], cz.y_noisy[tok]) and torch.equal(ca.masked[tok], cz.masked[tok])
    assert torch.equal(ca.t, cz.t)
    torch.rand(2 * b, generator=a.generator)
    assert torch.equal(a.generator.get_state(), z.generator.get_state())


# ── the identity, exactly ────────────────────────────────────────────────────────────────────────
def _enumerate(obj: MdlmObjective, m: FixedLogits, batch: dict, t: float, *,
               transform=None, picks=None) -> float:
    """`E_{b, mask | t}` of the shipped loss over a one-row batch, by enumeration: every subset of
    the canvas as `corrupt`'s mask (probability `t^k (1-t)^(Ly-k)`) and every block pick."""
    y0 = obj.target(batch)
    ly = int(y0.shape[1])
    length = int(batch["proof_mask"].sum())
    units = None
    if obj.block_unit == "tactic":
        units = [Span(a, e) for a, e in batch["spans"][0]]
    n = len(block_bounds(length, ly, obj.block_len, units=units)[0]) - 1
    picks = [(k + 0.5) / n for k in range(n)] if picks is None else picks
    tt = torch.tensor([t], dtype=torch.float64)
    total = 0.0
    for bits in itertools.product((False, True), repeat=ly):
        mask = torch.tensor([bits])
        k = int(mask.sum())
        p_mask = (t ** k) * ((1.0 - t) ** (ly - k))
        c = Corruption(y_noisy=torch.where(mask, torch.full_like(y0, MASK_ID), y0), masked=mask,
                       t=tt, tactic=torch.zeros(1, dtype=torch.bool))
        for pick in picks:
            cb = block_ar(c, y0, torch.tensor([length]), p_block=1.0, block_len=obj.block_len,
                          unit=obj.block_unit,
                          spans=[units] if units is not None else None,
                          draws=(torch.zeros(1), torch.tensor([pick])))
            if transform is not None:
                cb = transform(cb)
            if int(cb.masked.sum()) == 0:
                continue                         # an empty draw contributes exactly 0 and is counted
            total += p_mask * float(obj.terms(m, batch, corruption=cb).loss_sum) / len(picks)
    return total


@pytest.mark.parametrize("t", [0.05, 0.37, 0.9])
@pytest.mark.parametrize("eos", [False, True])
def test_the_block_estimator_is_exactly_the_sum_over_the_scored_extent(t, eos):
    ly, length = 6, 4                                      # E = 5: blocks [0,2) [2,4) [4,5)
    m, batch = FixedLogits(ly), one_row(ly, length)
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=1.0, block_len=2, eos_terminator=eos)
    y0 = obj.target(batch)
    ce = per_position_ce(m, {**batch, "proof": y0})[0].double()
    want = float(ce[: length + 1].sum())
    got = _enumerate(obj, m, batch, t)
    assert abs(got - want) <= 1e-6 * want, (got, want)
    # the extent is the point: the full-canvas sum is NOT what a block row estimates
    assert abs(float(ce.sum()) - want) > 1e-3


def test_the_tactic_cut_satisfies_the_same_identity():
    ly, length = 6, 5                                       # E = 6; spans start at 0 and 3
    m, batch = FixedLogits(ly), one_row(ly, length, spans=[(0, 2), (3, 5)])
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=1.0, block_unit="tactic", block_len=4)
    ce = per_position_ce(m, batch)[0].double()
    got = _enumerate(obj, m, batch, 0.42)
    assert abs(got - float(ce.sum())) <= 1e-6 * float(ce.sum())


def test_negative_control_dropping_the_block_count_is_caught():
    ly, length = 6, 4
    m, batch = FixedLogits(ly), one_row(ly, length)
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=1.0, block_len=2)
    want = float(per_position_ce(m, batch)[0, : length + 1].double().sum())
    got = _enumerate(obj, m, batch, 0.37,
                     transform=lambda c: replace(c, row_scale=torch.ones_like(c.row_scale)))
    assert abs(got - want / 3) <= 1e-6 * want, "without n the estimate is the sum over n"
    assert abs(got - want) > 0.5 * want


def test_negative_control_a_non_uniform_block_pick_is_caught():
    ly, length = 6, 4
    m, batch = FixedLogits(ly), one_row(ly, length)
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=1.0, block_len=2)
    want = float(per_position_ce(m, batch)[0, : length + 1].double().sum())
    got = _enumerate(obj, m, batch, 0.37, picks=[0.01])          # always the first block, weight n
    assert abs(got - want) > 0.05 * want


def test_negative_control_scoring_the_masked_later_blocks_is_caught():
    """A block row that SCORED its fully-masked later blocks would charge them at weight `n/t`
    while they are masked with probability 1, not `t`: the cancellation breaks."""
    ly, length = 6, 4
    m, batch = FixedLogits(ly), one_row(ly, length)
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=1.0, block_len=2)
    want = float(per_position_ce(m, batch)[0, : length + 1].double().sum())

    def leaky(c):
        after = torch.arange(c.masked.shape[1]).unsqueeze(0) >= c.block_hi.unsqueeze(1)
        return replace(c, masked=c.masked | (after & (c.y_noisy == MASK_ID)))

    got = _enumerate(obj, m, batch, 0.37, transform=leaky)
    assert abs(got - want) > 0.05 * want


# ── the identity, by Monte Carlo through the shipped path ────────────────────────────────────────
@pytest.mark.cpu_int
@pytest.mark.parametrize("p_block", [1.0, 0.5])
def test_monte_carlo_through_the_shipped_draw_agrees_within_two_percent(p_block):
    ly, length = 12, 9                                       # E = 10, three blocks of 4 (+ a 2)
    m, batch = FixedLogits(ly), one_row(ly, length, seed=5)
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=p_block, block_len=4)
    ce = per_position_ce(m, batch)[0].double()
    want = p_block * float(ce[: length + 1].sum()) + (1.0 - p_block) * float(ce.sum())
    chk = nelbo_monte_carlo(obj, m, batch, samples=100_000, chunk=5000)
    rel = abs(chk.estimate - want) / want
    assert rel < 0.02, (chk, want)
    assert chk.stderr / want < 0.02 / 4, "the sample must be large enough to fail"


@pytest.mark.cpu_int
def test_monte_carlo_negative_control_without_the_block_count_fails():
    ly, length = 12, 9
    m, batch = FixedLogits(ly), one_row(ly, length, seed=5)

    class NoCount(MdlmObjective):
        def draw(self, batch, *, t=None):
            c = super().draw(batch, t=t)
            return replace(c, row_scale=torch.ones_like(c.row_scale))

    obj = NoCount(p_tac=0.0, seed=0, p_block=1.0, block_len=4)
    want = float(per_position_ce(m, batch)[0, : length + 1].double().sum())
    chk = nelbo_monte_carlo(obj, m, batch, samples=20_000, chunk=5000)
    assert abs(chk.estimate - want) / want > 0.02, chk


# ── what the objective refuses ───────────────────────────────────────────────────────────────────
def test_the_objective_refuses_what_it_cannot_honour():
    with pytest.raises(ObjectiveError, match="p_block"):
        MdlmObjective(p_block=1.5)
    with pytest.raises(ObjectiveError, match="does nothing"):
        MdlmObjective(p_block=0.0, block_len=16)
    with pytest.raises(ObjectiveError, match="does nothing"):
        MdlmObjective(p_block=0.0, block_unit="tactic")
    with pytest.raises(ObjectiveError, match="block_unit"):
        MdlmObjective(p_block=0.3, block_unit="sentence")
    with pytest.raises(ObjectiveError, match="cart"):
        MdlmObjective(p_block=0.3, t_weight="cart", cart_p=0.1)
    obj = MdlmObjective(p_tac=0.0, p_block=0.3, block_unit="tactic")
    with pytest.raises(ObjectiveError, match="spans"):
        obj.draw(one_row(8, 4))
    with pytest.raises(NoiseError, match="p_block"):
        c = corrupt(torch.zeros(1, 4, dtype=torch.long), t=torch.tensor([0.5], dtype=torch.float64))
        block_ar(c, torch.zeros(1, 4, dtype=torch.long), torch.tensor([2]), p_block=-0.1)


def test_a_tactic_block_batch_counts_the_rows_that_fell_back():
    ly = 10
    batch = one_row(ly, 6, spans=[])
    obj = MdlmObjective(p_tac=0.0, seed=0, p_block=1.0, block_unit="tactic", block_len=4)
    c = obj.draw(batch)
    assert c.n_block_fallback == 1 and float(c.row_scale[0]) == 2.0       # [0,4) [4,7)


def test_a_block_objective_trains_a_real_model_end_to_end():
    from scmd.model.scmd import Scmd, ScmdConfig

    ly = 12
    m = Scmd(ScmdConfig(vocab_size=V + 16, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=ly, lp=2,
                        k_max=K, init_seed=0))
    rows = [one_row(ly, n, seed=n) for n in (3, 7, 11)]
    batch = {k: torch.cat([r[k] for r in rows]) for k in rows[0]}
    obj = MdlmObjective(p_tac=0.0, seed=4, p_block=1.0, block_len=4, eos_terminator=True,
                        pad_weight=0.1)
    terms = obj.terms(m, batch)
    assert torch.isfinite(terms.loss_sum) and terms.denom > 0
    terms.loss_sum.backward()
    assert any(p.grad is not None and bool(p.grad.abs().sum() > 0) for p in m.parameters())

"""X-064: `SamplerConfig.early_exit` is EXACT, CPU.

On the X-063 synthetic cst layout (`test_model_syntax_l1`), with a DETERMINISTIC model whose logits
depend on the canvas (position bias plus the left neighbour's id — so the draw depends on commit
order, and `<eos>` grows likelier to the right so rows end early):
  * with and without `early_exit`, the same seed gives the same stream up to the first `<eos>`, row
    for row, sequential (`max_take_per_step = 1`) with and without the l1 grammar, at T > 0;
  * the generator is left in the SAME state, so a target's later batches (one shared generator, as
    `v5e_draw.draw_target` uses it) are identical too;
  * the exit happens (fewer steps) and the returned canvas holds no `<mask>`;
  * at T = 0 any schedule is allowed and exact; at T > 0 a schedule whose remaining RNG use is
    unknowable is refused.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import EOS_ID, MASK_ID  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SampleError, SamplerConfig  # noqa: E402
from scmd.tok.render import split_at_eos  # noqa: E402
from test_model_syntax_l1 import GRAMMAR, K_AXIS, LY, N_IDS, V, batch  # noqa: E402


class DetModel:
    class cfg:
        causal, ly, vocab_size, k_max = False, LY, V, K_AXIS

    def __init__(self, seed: int) -> None:
        g = torch.Generator().manual_seed(1000 + seed)
        self.base = torch.randn(LY, N_IDS, generator=g) * 2.0
        self.base[:, EOS_ID] += torch.linspace(-2.0, 8.0, LY)
        self.base[:, MASK_ID] = float("-inf")
        self.trans = torch.randn(N_IDS, N_IDS, generator=g)
        self.calls = 0

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        self.calls += 1
        left = torch.cat([torch.full_like(y[:, :1], MASK_ID), y[:, :-1]], dim=1)
        return self.base.unsqueeze(0) + self.trans[left]


def run(seed, *, early, grammar, steps=LY, temperature=0.8, n_batches=1, b=16, **kw):
    s = ConfidenceSampler(SamplerConfig(steps=steps, temperature=temperature, early_exit=early, **kw))
    gen = torch.Generator().manual_seed(seed)
    m = DetModel(seed)
    outs = [s.sample(m, batch(b), generator=gen, grammar=grammar) for _ in range(n_batches)]
    return outs, gen.get_state(), m.calls


def cut(res):
    return [split_at_eos(r) for r in res.y.tolist()]


@pytest.mark.parametrize("grammar", [None, GRAMMAR], ids=["seq", "l1seq"])
@pytest.mark.parametrize("steps", [LY, LY + 8, LY // 2])
def test_early_exit_draws_the_same_text_and_leaves_the_generator_where_it_was(grammar, steps):
    n_exit = saved = 0
    for seed in range(6):
        full, st_full, calls_full = run(seed, early=False, grammar=grammar, steps=steps,
                                        max_take_per_step=1, n_batches=3)
        fast, st_fast, calls_fast = run(seed, early=True, grammar=grammar, steps=steps,
                                        max_take_per_step=1, n_batches=3)
        for a, b in zip(full, fast):
            assert cut(a) == cut(b)
            assert not bool((b.y == MASK_ID).any())
            n_exit += b.early_exited
        assert torch.equal(st_full, st_fast)
        assert calls_fast <= calls_full
        saved += calls_full - calls_fast
    if steps >= LY:          # the canvas cannot be sequentially exhausted before the budget ends
        assert n_exit > 0 and saved > 0


def test_at_temperature_zero_any_schedule_is_exact():
    for seed in range(4):
        for kw in ({}, {"max_take_per_step": 2}, {"schedule_domain": "eligible"}):
            full, _, _ = run(seed, early=False, grammar=GRAMMAR, temperature=0.0, steps=LY, **kw)
            fast, _, _ = run(seed, early=True, grammar=GRAMMAR, temperature=0.0, steps=LY, **kw)
            assert cut(full[0]) == cut(fast[0])


def test_an_unreplayable_schedule_is_refused_at_temperature():
    for kw in ({}, {"max_take_per_step": 2}, {"max_take_per_step": 1, "pad_draw_policy": "remask"}):
        with pytest.raises(SampleError, match="early_exit/compact"):
            SamplerConfig(steps=8, temperature=0.7, early_exit=True, **kw)
    SamplerConfig(steps=8, temperature=0.7, early_exit=True, max_take_per_step=1)


def test_off_is_bitwise_the_shipped_sampler():
    a, sa, _ = run(3, early=False, grammar=GRAMMAR, max_take_per_step=1)
    s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1))
    gen = torch.Generator().manual_seed(3)
    b = s.sample(DetModel(3), batch(16), generator=gen, grammar=GRAMMAR)
    assert torch.equal(a[0].y, b.y) and torch.equal(sa, gen.get_state())
    assert not b.early_exited and b.burned_steps == 0


@pytest.mark.parametrize("grammar", [None, GRAMMAR], ids=["seq", "l1seq"])
@pytest.mark.parametrize("early", [False, True])
def test_compact_decodes_fewer_rows_and_draws_the_same_text(grammar, early):
    """`compact`: the decoder runs on live rows only; with a row-independent model the cut streams
    and the generator state are those of the uncompacted sampler."""
    saved = 0
    for seed in range(4):
        full, st_full, _ = run(seed, early=False, grammar=grammar, max_take_per_step=1, n_batches=2)
        s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, early_exit=early, compact=True,
                                            max_take_per_step=1))
        gen = torch.Generator().manual_seed(seed)
        m = DetModel(seed)
        comp = [s.sample(m, batch(16), generator=gen, grammar=grammar) for _ in range(2)]
        for a, b in zip(full, comp):
            assert cut(a) == cut(b)
            assert not bool((b.y == MASK_ID).any()) or not early
            saved += 16 * a.steps_taken - b.decoded_rows
        assert torch.equal(st_full, gen.get_state())
    assert saved > 0


def test_compact_is_refused_with_guidance():
    with pytest.raises(SampleError, match="compact"):
        SamplerConfig(compact=True, guidance_scale=2.0)
    with pytest.raises(SampleError, match="compact"):
        SamplerConfig(compact=True, temperature=0.7, steps=8)

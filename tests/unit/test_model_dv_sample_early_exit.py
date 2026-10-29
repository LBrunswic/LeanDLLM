"""`DvSamplerConfig.early_exit` (WP-P6, 2026-10-25): A6's sequential draw stops once every row is done,
and nothing a draw records can tell.

WP-P5 measured why it matters: `DvSampler` at `steps = Ly` (the l1seq budget, R22) ran every one of
its 512 steps, ~4.5x l1seq's cost, because only the flat sampler had X-064's exit. The exit is the
flat one's argument transcribed (`SamplerConfig.early_exit`): a row is DONE once it has a committed
`<eos>` with every position left of it committed; every consumer (`decode2.decode_proof_dv`, the
draw's `n_real`/`n_ptr`/`n_alloc`) cuts at the first `<eos>`; so once every row is done the rest is
filled with `<pad>` without a model call, and at temperature > 0 the generator is advanced by
replaying the remaining steps' categorical draws on a dummy of the same shape — exact because at
`steps >= Ly` every step takes exactly one position per row with anything masked (the loop's length
is known without the model) and the l1 grammar's `settle` never re-draws right of a committed
`<eos>` (`ViewGrammar.legal_at`'s `~live`). Below that budget at temperature > 0 it is REFUSED.

Driven by a REAL untrained `small_v6_dv`, steered (a large logit on each row's chosen prefix and its
`<eos>`) so the exit fires well before the canvas ends: the decoded streams, the generator's state
afterwards, and therefore every later batch, are bitwise the full loop's.

`unit` tier: CPU.
"""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from test_model_dv_sample import V_OUT, example, static_grammar  # noqa: E402

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402
from scmd.model.dv_sample import DvSampler, DvSamplerConfig  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.tok.render import split_at_eos  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

LY = 16
B = 3


class Steered:
    """The real model with +30 on `want[r, p]` at every position `p <= stop[r]` (the row's prefix and
    its `<eos>`), so those commit first (confidence ~1) and the rest of the canvas — the real model's
    own draws — is what the full loop keeps sampling after every row is done."""

    def __init__(self, model, want: torch.Tensor, stop: list[int]):
        self.m, self.want = model, want
        self.upto = torch.arange(want.shape[1]).unsqueeze(0) <= torch.tensor(stop).unsqueeze(1)
        self.calls = 0

    def encode_dv(self, batch):
        return self.m.encode_dv(batch)

    def dv_layout(self, denc, ly):
        return self.m.dv_layout(denc, ly)

    def decode_dv(self, denc, y):
        self.calls += 1
        lg = self.m.decode_dv(denc, y).float()
        bonus = torch.zeros_like(lg).scatter_(-1, self.want.unsqueeze(-1), 30.0)
        return lg + bonus * self.upto.unsqueeze(-1)


@pytest.fixture(scope="module")
def model():
    torch.manual_seed(0)
    return build("small_v6_dv").eval()


def _batch():
    return collate_dv([example()] * B, v_out=V_OUT, ly=LY, dynamic_size=2048)


def _steer(model, b, stop, *, only_eos_at_stop=False):
    """Each row r keeps the gold columns left of `stop[r]` and an `<eos>` AT `stop[r]` (with
    `only_eos_at_stop`, the gold's own `<eos>` is steered to `<pad>`, so `stop[r]` is the row's only one)."""
    want = b["proof"].clone()
    if only_eos_at_stop:
        want = torch.where(want == EOS_ID, torch.full_like(want, PAD_ID), want)
    for r, f in enumerate(stop):
        want[r, f] = EOS_ID
    return Steered(model, want, stop)


def _draw(model, b, stop, cfg, *, grammar=None, seed=11, only_eos_at_stop=False):
    gen = torch.Generator().manual_seed(seed)
    m = _steer(model, b, stop, only_eos_at_stop=only_eos_at_stop)
    s = DvSampler(cfg).sample(m, b, grammar=grammar, generator=gen)
    return s, gen, m.calls


@pytest.mark.parametrize("temperature", [0.7, 0.0])
@pytest.mark.parametrize("grammar", [False, True])
def test_the_exit_is_bitwise_the_full_loop_on_every_decoded_stream_and_the_generator(model, temperature,
                                                                                    grammar):
    b = _batch()
    # the hand example's gold proof ends `<eos>` at 8; without the grammar each row stops elsewhere
    stop = [8, 8, 8] if grammar else [5, 8, 3]
    g = static_grammar() if grammar else None
    full, gfull, nfull = _draw(model, b, stop, DvSamplerConfig(steps=LY, temperature=temperature), grammar=g)
    fast, gfast, nfast = _draw(model, b, stop, DvSamplerConfig(steps=LY, temperature=temperature,
                                                              early_exit=True), grammar=g)
    assert fast.early_exited and not full.early_exited
    assert nfast < nfull == LY, "the exit fired before the canvas ran out"
    assert fast.burned_steps == (LY - max(stop) - 1 if temperature > 0 else 0)
    for r, f in enumerate(stop):
        cut = split_at_eos(full.y[r].tolist())
        assert len(cut) == f, "the row's first <eos> is where it was steered"
        assert split_at_eos(fast.y[r].tolist()) == cut
        assert torch.equal(fast.y[r, :f + 1], full.y[r, :f + 1])
        # right of the cut: what was committed before the exit (the full loop's own), else <pad>
        tail, ref = fast.y[r, f + 1:], full.y[r, f + 1:]
        assert bool(((tail == ref) | (tail == PAD_ID)).all())
    assert not bool((fast.y == MASK_ID).any())
    assert fast.steps_taken == nfast and full.steps_taken == nfull
    # THE GENERATOR: left exactly where the full loop leaves it, so a target's next batch is identical
    assert torch.equal(gfast.get_state(), gfull.get_state())
    assert torch.equal(torch.rand(4, generator=gfast), torch.rand(4, generator=gfull))


def test_a_later_batch_on_the_shared_generator_is_identical():
    """`v5e_draw.draw_target_dv` draws a target's `n` candidates in batches on ONE generator; the
    second batch after an early-exited first is the full loop's second batch, bit for bit."""
    torch.manual_seed(0)
    m = build("small_v6_dv").eval()
    b = _batch()
    out = {}
    for ee in (False, True):
        gen = torch.Generator().manual_seed(5)
        cfg = DvSamplerConfig(steps=LY, temperature=0.7, early_exit=ee)
        first = DvSampler(cfg).sample(_steer(m, b, [4, 6, 2]), b, generator=gen)
        second = DvSampler(DvSamplerConfig(steps=LY, temperature=0.7)).sample(m, b, generator=gen)
        out[ee] = ([split_at_eos(r) for r in first.y.tolist()], second.y, second.resolved_at)
    assert out[True][0] == out[False][0]
    assert torch.equal(out[True][1], out[False][1]) and torch.equal(out[True][2], out[False][2])


def test_below_ly_at_temperature_the_exit_is_refused_and_at_zero_it_is_allowed(model):
    b = _batch()
    with pytest.raises(ValueError, match="steps >= Ly"):
        DvSampler(DvSamplerConfig(steps=LY - 1, temperature=0.7, early_exit=True)).sample(
            _steer(model, b, [3, 3, 3]), b, generator=torch.Generator().manual_seed(0))
    # temperature 0 consumes no randomness: any schedule exits exactly
    fast = DvSampler(DvSamplerConfig(steps=4, temperature=0.0, early_exit=True)).sample(_steer(model, b, [3, 3, 3]), b)
    full = DvSampler(DvSamplerConfig(steps=4, temperature=0.0)).sample(_steer(model, b, [3, 3, 3]), b)
    assert [split_at_eos(r) for r in fast.y.tolist()] == [split_at_eos(r) for r in full.y.tolist()]


def test_off_by_default_and_a_row_never_done_never_exits(model):
    assert DvSamplerConfig().early_exit is False
    b = _batch()
    # every row's only <eos> is the canvas's last position: done only when nothing is masked, so the
    # exit never fires and the loop is the full one
    s, _g, calls = _draw(model, b, [LY - 1] * B, DvSamplerConfig(steps=LY, temperature=0.7, early_exit=True),
                         only_eos_at_stop=True)
    assert not s.early_exited and calls == LY == s.steps_taken and s.burned_steps == 0
    assert [len(split_at_eos(r)) for r in s.y.tolist()] == [LY - 1] * B

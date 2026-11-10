"""perf/draw-speed: `SamplerConfig.abort_after_step` (the step cap) is EXACT CENSORING, CPU.

On the X-063 synthetic layout with the deterministic canvas-dependent model of
`test_model_sample_early_exit.py` (rows end at different lengths; some never emit `<eos>`):
  * the cap is refused outside early exit's regime, at or above the step budget, and at T > 0 with
    an `eos_mode` (whose fill would make the remaining draws model-dependent);
  * against the uncapped early-exit draw from the same seed, batch after batch on ONE generator: a
    row done by step P is the same stream and the same done step, a row not done by P is exactly
    an aborted row, and the generator is left in the same state — so a target's later batches are
    the uncapped job's too;
  * a batch whose every row is done by P is bitwise the early-exit batch;
  * `done_step` is the step a row's prefix up to its first `<eos>` was complete.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import EOS_ID, PAD_ID  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SampleError, SamplerConfig  # noqa: E402
from scmd.tok.render import split_at_eos  # noqa: E402
from test_model_sample_early_exit import DetModel  # noqa: E402
from test_model_syntax_l1 import GRAMMAR, LY, batch  # noqa: E402

B = 16
#: caps that split this model's batches (its rows are done at steps ~12..24 of LY = 24)
CAPS = (14, 20)


class TailModel(DetModel):
    """`DetModel` with a real checkpoint's tail: `<eos>` likelier from mid-canvas, and `<pad>` the
    confident argmax right of a committed `<eos>` (so R10 keeps the tail out of the ranking and a
    row is done soon after its `<eos>`) — rows then finish at varied steps, which `DetModel`'s
    (done at ~LY) never do, and a cap below LY has something to keep and something to abort."""

    def __init__(self, seed: int) -> None:
        super().__init__(seed)
        self.base[:, EOS_ID] += torch.linspace(-4.0, 6.0, LY) - torch.linspace(-2.0, 8.0, LY)

    def decode(self, enc, y, **k):
        out = super().decode(enc, y).clone()
        pos = torch.arange(y.shape[1]).unsqueeze(0)
        first = torch.where(y == EOS_ID, pos, torch.full_like(pos, y.shape[1])).min(
            dim=1, keepdim=True).values
        out[..., PAD_ID] = torch.where(pos > first, out[..., PAD_ID] + 30.0, out[..., PAD_ID])
        return out


def run(seed, *, cap, grammar, compact, n_batches=3):
    s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1,
                                        early_exit=True, compact=compact, abort_after_step=cap))
    gen = torch.Generator().manual_seed(seed)
    m = TailModel(seed)
    outs = [s.sample(m, batch(B), generator=gen, grammar=grammar) for _ in range(n_batches)]
    return outs, gen.get_state()


def test_the_cap_is_refused_outside_its_regime():
    base = {"steps": LY, "temperature": 0.8, "max_take_per_step": 1}
    with pytest.raises(SampleError, match="early_exit"):
        SamplerConfig(**base, abort_after_step=4)
    with pytest.raises(SampleError, match="not below steps"):
        SamplerConfig(**base, early_exit=True, abort_after_step=LY)
    with pytest.raises(SampleError, match="eos_mode"):
        SamplerConfig(**base, early_exit=True, abort_after_step=4, eos_mode="cut")
    with pytest.raises(SampleError, match=">= 0"):
        SamplerConfig(**base, early_exit=True, abort_after_step=-1)
    assert not SamplerConfig(**base, early_exit=True, abort_after_step=4).is_shipped_default


def test_off_returns_no_aborted_and_early_exit_returns_done_steps():
    res, _ = run(0, cap=0, grammar=None, compact=False, n_batches=1)
    assert res[0].aborted is None and res[0].done_step is not None
    plain = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8)).sample(
        DetModel(0), batch(4), generator=torch.Generator().manual_seed(0))
    assert plain.aborted is None and plain.done_step is None


@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize("grammar", [False, True])
@pytest.mark.parametrize("cap", CAPS)
def test_the_cap_censors_exactly_the_rows_not_done_by_p_and_leaves_the_generator_where_it_was(
        cap, grammar, compact):
    g = GRAMMAR if grammar else None
    n_ab = n_kept = 0
    for seed in range(6):
        full, st_full = run(seed, cap=0, grammar=g, compact=compact)
        capped, st_cap = run(seed, cap=cap, grammar=g, compact=compact)
        assert torch.equal(st_full, st_cap), "the generator was left somewhere else"
        for f, c in zip(full, capped):
            assert c.aborted is not None and c.aborted.shape == (B,)
            for r in range(B):
                d = int(f.done_step[r])
                if 0 < d <= cap:
                    assert not bool(c.aborted[r])
                    assert split_at_eos(c.y[r].tolist()) == split_at_eos(f.y[r].tolist())
                    assert int(c.done_step[r]) == d
                    n_kept += 1
                else:
                    assert bool(c.aborted[r]) and int(c.done_step[r]) == -1
                    n_ab += 1
            if bool((f.done_step > 0).all()) and int(f.done_step.max()) <= cap:
                # every row done by P: the cap never fired, the batch is early exit's, bit for bit
                assert torch.equal(c.y, f.y) and c.steps_taken == f.steps_taken
                assert not bool(c.aborted.any())
            else:
                assert c.steps_taken == cap
    assert n_ab > 0 and n_kept > 0, "the cap never split a batch; the test proves nothing"


def test_done_step_is_where_the_prefix_up_to_the_first_eos_was_complete():
    for seed in range(4):
        res, _ = run(seed, cap=0, grammar=GRAMMAR, compact=True, n_batches=1)
        r = res[0]
        for i in range(B):
            ids = r.y[i].tolist()
            cut = split_at_eos(ids)
            d = int(r.done_step[i])
            if len(cut) < len(ids):                  # the row holds an <eos> at len(cut)
                f = len(cut)
                assert d == int(r.resolved_at[i, :f + 1].max())
            else:
                assert d == -1

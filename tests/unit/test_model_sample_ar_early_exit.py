"""X-074's instrument: `ArSampler(early_exit=…, compact=…)` is EXACT, CPU.

Mirrors `test_model_sample_early_exit.py` (the sequential diffusion sampler's proof,
`doc/seq-early-exit.md`) for the left-to-right arm, on a deterministic causal stub whose `<eos>`
grows likelier to the right so rows end at different lengths:
  * with and without `early_exit`, the same seed gives the same `y`, bitwise, at T = 0 and T > 0,
    with and without top-k truncation;
  * the generator is left in the SAME state, so a target's later batches (one shared generator, as
    `v5e_draw.draw_target` uses it) are identical too;
  * the exit happens and costs fewer decoder rows; `compact` decodes fewer rows on its own;
  * off, and spelled out at its defaults, the sampler is the C0 golden (`test_flat_inert.py`).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import EOS_ID  # noqa: E402
from scmd.model.sample import ArSampler, SampleError  # noqa: E402
from test_flat_inert import ArStub, _assert_matches, capture, padded_batch  # noqa: E402,F401
from test_flat_inert import golden  # noqa: E402,F401  (the fixture)


def run(seed: int, *, n_batches: int = 3, **kw):
    s = ArSampler(eos_id=EOS_ID, **kw)
    gen = torch.Generator().manual_seed(seed)
    m = ArStub(seed)
    outs = [s.sample(m, padded_batch(j), generator=gen) for j in range(n_batches)]
    return outs, gen.get_state(), m.calls


DRAWS = [{"temperature": 0.0}, {"temperature": 0.8}, {"temperature": 0.8, "top_k": 5},
         {"temperature": 1.3, "top_p": 0.9}]


@pytest.mark.parametrize("kw", DRAWS, ids=["greedy", "t08", "t08_topk", "t13_topp"])
def test_early_exit_draws_the_same_ids_and_leaves_the_generator_where_it_was(kw):
    exits = saved = 0
    for seed in range(8):
        full, st_full, calls_full = run(seed, **kw)
        fast, st_fast, calls_fast = run(seed, early_exit=True, **kw)
        for a, b in zip(full, fast):
            assert torch.equal(a.y, b.y), "the drawn canvas moved"
            assert (a.content_takes, a.pad_takes, a.against_argmax) == \
                (b.content_takes, b.pad_takes, b.against_argmax)
            assert b.steps_taken <= a.steps_taken
            exits += b.early_exited
            if b.early_exited and kw["temperature"] > 0:
                assert b.burned_steps == a.steps_taken - b.steps_taken
        assert torch.equal(st_full, st_fast), "the generator was left somewhere else"
        assert calls_fast <= calls_full
        saved += calls_full - calls_fast
    assert exits > 0 and saved > 0, "no row set ever finished early; the test proves nothing"


@pytest.mark.parametrize("early", [False, True])
@pytest.mark.parametrize("kw", DRAWS[:3], ids=["greedy", "t08", "t08_topk"])
def test_compact_decodes_fewer_rows_and_draws_the_same_ids(kw, early):
    saved = 0
    for seed in range(6):
        full, st_full, _ = run(seed, **kw)
        comp, st_comp, _ = run(seed, compact=True, early_exit=early, **kw)
        for a, b in zip(full, comp):
            assert torch.equal(a.y, b.y)
            saved += a.y.shape[0] * a.steps_taken - b.decoded_rows
        assert torch.equal(st_full, st_comp)
    assert saved > 0


def test_the_knobs_need_a_terminator():
    for kw in ({"early_exit": True}, {"compact": True}):
        with pytest.raises(SampleError, match="eos_id"):
            ArSampler(**kw)
    ArSampler(eos_id=EOS_ID, early_exit=True, compact=True)


def test_off_and_spelled_out_at_its_defaults_the_sampler_is_the_c0_golden(golden):  # noqa: F811
    _assert_matches(capture(ar_extra={"early_exit": False, "compact": False}), golden)


def test_the_exit_fills_nothing_the_full_loop_did_not_write():
    """Past the exit the full loop writes `<pad>` (`done` absorbs); here `y` simply keeps its
    initial `<pad>`. The two canvases agree, and the counters say what was skipped."""
    for seed in range(8):
        (a,), _, _ = run(seed, n_batches=1, temperature=0.8)
        (b,), _, _ = run(seed, n_batches=1, temperature=0.8, early_exit=True)
        if b.early_exited:
            assert bool(b.argmax_was_pad[:, b.steps_taken:].all())
            assert b.decoded_rows == b.y.shape[0] * b.steps_taken
            return
    pytest.fail("no early exit in eight seeds")

"""The draw path's three exact fixes (perf/draw-speed, 2026-11-02), CPU.

  * `_categorical` is the exponential race `torch.multinomial(p, 1)` runs internally: the SAME ids
    and the SAME generator state as the multinomial call it replaced, on every input shape the
    samplers hand it (`-inf` entries, ties, a one-hot row, non-contiguous logits, the default
    generator), and an invalid row is still refused before any RNG is consumed;
  * `_burn_draws` leaves a CPU generator exactly where `n` multinomial replays on a dummy left it;
  * the counters `ConfidenceSampler` now accumulates on the device come back as the same Python
    ints the per-step trace sums to, and a NaN row is still refused (at the end of the trajectory);
  * the l1seq `settle` skip rests on one lemma, checked directly: on a canvas, every id
    `ViewGrammar.allowed` admits at a masked position is `legal_at` there.

The CUDA half (the Philox offset jump, the race on the card) is `test_model_sample_cuda_rng.py`.
The goldens that pin whole trajectories across all of this are `test_flat_inert` and
`test_model_sample_ptr_knobs`; AR and DV are proven here at unit level only — neither arm has a
real draw to byte-compare against yet.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.sample import (  # noqa: E402
    _BAD_PROBS,
    ConfidenceSampler,
    SamplerConfig,
    _burn_draws,
    _categorical,
)
from scmd.model.syntax import NAME  # noqa: E402
from test_model_sample_early_exit import DetModel  # noqa: E402
from test_model_syntax_l1 import GRAMMAR, LY, N_IDS, batch  # noqa: E402


def _legacy(logits, *, generator):
    """The `_categorical` this branch replaced, verbatim."""
    b, t, c = logits.shape
    probs = torch.softmax(logits, dim=-1).reshape(-1, c)
    gdev = torch.device("cpu") if generator is None else generator.device
    idx = torch.multinomial(probs.to(gdev), num_samples=1, generator=generator)
    return idx.reshape(b, t).to(logits.device)


def _cases():
    g = torch.Generator().manual_seed(0)
    plain = torch.randn(4, 9, 33, generator=g) * 3
    neg = plain.clone()
    neg[..., ::3] = float("-inf")
    ties = torch.zeros(3, 5, 17)
    onehot = torch.full((2, 6, 11), float("-inf"))
    onehot[..., 4] = 0.0
    wide = torch.randn(2, 64, 3188, generator=g)
    strided = torch.randn(9, 4, 33, generator=g).transpose(0, 1)
    return {"plain": plain, "neg_inf": neg, "ties": ties, "one_hot": onehot, "wide": wide,
            "non_contiguous": strided}


@pytest.mark.parametrize("name", list(_cases()))
@pytest.mark.parametrize("deferred", [False, True])
def test_the_race_is_multinomial_bitwise_ids_and_generator(name, deferred):
    x = _cases()[name]
    for seed in (0, 1, 7):
        g1 = torch.Generator().manual_seed(seed)
        g2 = torch.Generator().manual_seed(seed)
        bad = torch.zeros((), dtype=torch.bool) if deferred else None
        for _ in range(3):
            assert torch.equal(_legacy(x, generator=g1), _categorical(x, generator=g2, bad=bad))
        assert torch.equal(g1.get_state(), g2.get_state())
        assert bad is None or not bool(bad)


def test_the_race_on_the_default_generator_matches_multinomial_on_it():
    x = _cases()["plain"]
    torch.manual_seed(5)
    a = _legacy(x, generator=None)
    s_a = torch.get_rng_state()
    torch.manual_seed(5)
    b = _categorical(x, generator=None)
    assert torch.equal(a, b) and torch.equal(s_a, torch.get_rng_state())


def test_an_invalid_row_is_refused_before_any_rng_is_consumed_or_flagged_when_deferred():
    x = _cases()["plain"].clone()
    x[1, 2, :] = float("nan")
    g = torch.Generator().manual_seed(3)
    before = g.get_state()
    with pytest.raises(RuntimeError, match="probability tensor contains"):
        _categorical(x, generator=g)
    assert torch.equal(before, g.get_state())
    with pytest.raises(RuntimeError, match="probability tensor contains"):
        _legacy(x, generator=torch.Generator().manual_seed(3))
    bad = torch.zeros((), dtype=torch.bool)
    _categorical(x, generator=torch.Generator().manual_seed(3), bad=bad)
    assert bool(bad)


@pytest.mark.parametrize("n", [0, 1, 3, 17])
@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_the_cpu_burn_consumes_what_n_multinomial_replays_did(n, dtype):
    shape = (96, 41)
    g1 = torch.Generator().manual_seed(11)
    g2 = torch.Generator().manual_seed(11)
    dummy = torch.ones(shape, dtype=dtype)
    for _ in range(n):
        torch.multinomial(dummy, num_samples=1, generator=g1)
    _burn_draws(g2, shape, dtype, n)
    assert torch.equal(g1.get_state(), g2.get_state())
    x = _cases()["plain"]
    assert torch.equal(_legacy(x, generator=g1), _categorical(x, generator=g2))


def test_the_offset_api_is_cuda_only_so_the_cpu_path_must_loop():
    with pytest.raises(RuntimeError):
        torch.Generator().get_offset()


def test_the_counters_are_python_ints_and_equal_the_trace_sums():
    """Accumulated on the device, read once: the same integers the per-step trace adds up to."""
    for seed in range(3):
        s = ConfidenceSampler(SamplerConfig(steps=LY // 2, temperature=0.8))
        res = s.sample(DetModel(seed), batch(8), generator=torch.Generator().manual_seed(seed),
                       trace=True)
        tot = {k: sum(sum(getattr(r, k)) for r in res.trace)
               for k in ("revise", "forced", "eligible", "quota_bound", "against_argmax",
                         "pad_against_argmax", "content_taken", "pad_taken")}
        got = {"revise": res.would_revise, "forced": res.forced, "eligible": res.n_eligible,
               "quota_bound": res.quota_bound_steps, "against_argmax": res.against_argmax,
               "pad_against_argmax": res.pad_against_argmax, "content_taken": res.content_takes,
               "pad_taken": res.pad_takes}
        assert all(type(v) is int for v in got.values())
        assert got == tot
        assert type(res.remasked) is int and type(res.ptr_forced) is int


def test_a_nan_step_is_still_refused_with_multinomial_s_message():
    class NanAt(DetModel):
        def decode(self, enc, y, **k):
            out = super().decode(enc, y)
            if self.calls == 3:
                out = out.clone()
                out[0, :, :] = float("nan")
            return out

    s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1))
    with pytest.raises(RuntimeError, match=_BAD_PROBS.split("`")[0].strip()):
        s.sample(NanAt(0), batch(4), generator=torch.Generator().manual_seed(0))


def test_one_take_is_always_legal_against_the_mask_it_was_drawn_from():
    """The `settle` skip's lemma: `allowed(y, masked)[b, i, v]` implies `legal_at(y, masked, i, v)`
    (NAME takes are committed unchecked anyway). Checked on every masked position and every id of
    canvases from real l1seq trajectories, partially rolled back to every intermediate step."""
    s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.9, max_take_per_step=1))
    for seed in range(4):
        res = s.sample(DetModel(seed), batch(6), generator=torch.Generator().manual_seed(seed),
                       grammar=GRAMMAR)
        b, ly = res.y.shape
        non_name = GRAMMAR.kind_of(torch.arange(N_IDS)) != NAME
        # every (row, position, id) as one batch row of `legal_at`: one call per canvas
        rows = torch.arange(b).repeat_interleave(ly * N_IDS)
        pos = torch.arange(ly).repeat_interleave(N_IDS).repeat(b)
        tok = torch.arange(N_IDS).repeat(b * ly)
        for t in range(0, res.steps_taken):
            masked = ~((res.resolved_at > 0) & (res.resolved_at <= t))
            y = torch.where(masked, torch.full_like(res.y, MASK_ID), res.y)
            want = (GRAMMAR.allowed(y, masked, N_IDS) & masked.unsqueeze(-1)
                    & non_name.view(1, 1, -1)).reshape(-1)
            legal = GRAMMAR.legal_at(y[rows], masked[rows], pos, tok)
            assert bool((legal | ~want).all()), (seed, t)

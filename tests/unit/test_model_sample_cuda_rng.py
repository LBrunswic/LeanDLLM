"""The draw path's exact fixes ON THE CARD (perf/draw-speed, 2026-11-02), `gpu` tier.

The CPU half is `test_model_sample_race.py`. Here, with CUDA generators — the production draws'
(`v5e_draw.draw_target` seeds `torch.Generator(device=device)`):
  * `_categorical`'s exponential race is `torch.multinomial(p, 1)` bitwise, ids and generator
    state, at the l1seq draw's own shape (32 x 512 rows, 3,188 ids) and two others;
  * `_burn_draws`' Philox offset jump leaves the generator exactly where `k` multinomial replays on
    a dummy did, for every `k` an early exit can ask for — the step is MEASURED per card (it is a
    function of the SM count), so this test is what makes a new card class safe;
  * each sampler's early exit, driven with a CUDA generator, still leaves it where the full loop
    does (the CPU proofs' fixtures, generator moved to the card).

Every test here is a few seconds of GPU at most — hyperlolipop's rule is <= 5 s bursts.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import EOS_ID  # noqa: E402
from scmd.model.sample import (  # noqa: E402
    _OFFSET_STEP,
    ArSampler,
    ConfidenceSampler,
    SamplerConfig,
    _burn_draws,
    _categorical,
)
from scmd.tok.render import split_at_eos  # noqa: E402
from test_model_sample_race import _legacy  # noqa: E402

pytestmark = pytest.mark.gpu

C = 3188                                    # pilot_v6's V_out + K: the l1seq draw's class axis


def _gen(seed: int) -> torch.Generator:
    return torch.Generator(device="cuda").manual_seed(seed)


@pytest.mark.parametrize("rows,cls", [(32 * 512, C), (777, 1001), (1, 7)])
def test_the_race_is_multinomial_bitwise_on_cuda(rows, cls):
    x = torch.randn(1, rows, cls, device="cuda", generator=_gen(99)) * 3
    x[..., ::5] = float("-inf")
    g1, g2 = _gen(3), _gen(3)
    for _ in range(3):
        assert torch.equal(_legacy(x, generator=g1), _categorical(x, generator=g2))
    assert torch.equal(g1.get_state(), g2.get_state())


@pytest.mark.parametrize("b", [32, 16, 1])
@pytest.mark.parametrize("k", [0, 1, 2, 7, 465])
def test_the_offset_jump_is_k_multinomial_replays(b, k):
    shape = (b * 512, C)
    g1, g2 = _gen(17), _gen(17)
    dummy = torch.ones(shape, device="cuda")
    for _ in range(k):
        torch.multinomial(dummy, num_samples=1, generator=g1)
    _burn_draws(g2, shape, torch.float32, k)
    assert torch.equal(g1.get_state(), g2.get_state())
    probs = torch.softmax(torch.randn(64, 50, device="cuda"), dim=-1)
    for _ in range(3):
        assert torch.equal(torch.multinomial(probs, 1, generator=g1),
                           torch.multinomial(probs, 1, generator=g2))
    steps = [v for key, v in _OFFSET_STEP.items() if key[2] == shape]
    assert all(s > 0 and s % 4 == 0 for s in steps)


def test_the_measured_step_is_cached_per_shape_and_survives_a_moved_generator():
    shape = (512, C)
    g = _gen(1)
    _burn_draws(g, shape, torch.float32, 1)
    torch.multinomial(torch.ones(4, 9, device="cuda"), 1, generator=g)   # move it elsewhere
    ref = _gen(1)
    ref.set_state(g.get_state())
    dummy = torch.ones(shape, device="cuda")
    for _ in range(5):
        torch.multinomial(dummy, 1, generator=ref)
    _burn_draws(g, shape, torch.float32, 5)
    assert torch.equal(g.get_state(), ref.get_state())


# ── each sampler's early exit, with the generator on the card ─────────────────────────────────────
@pytest.mark.parametrize("grammar", [False, True])
def test_the_confidence_sampler_s_exit_leaves_a_cuda_generator_where_the_full_loop_does(grammar):
    from test_model_sample_abort import TailModel
    from test_model_syntax_l1 import GRAMMAR, LY, batch

    class Early(TailModel):
        """`<eos>` likelier still, so a batch of 4 is often done before the canvas runs out (on
        CPU about half the batches exit early) and the test cannot pass vacuously."""

        def __init__(self, seed: int) -> None:
            super().__init__(seed)
            self.base[:, EOS_ID] += 3.0

    g = GRAMMAR if grammar else None
    exits = 0
    for seed in range(6):
        out = {}
        for early in (False, True):
            s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1,
                                                early_exit=early, compact=early))
            gen = _gen(seed)
            res = [s.sample(Early(seed), batch(4), generator=gen, grammar=g) for _ in range(3)]
            out[early] = ([[split_at_eos(r) for r in x.y.tolist()] for x in res], gen.get_state(),
                          sum(x.early_exited for x in res))
        assert out[True][0] == out[False][0]
        assert torch.equal(out[True][1], out[False][1])
        exits += out[True][2]
    assert exits > 0, "no batch exited early; the test proves nothing"


def test_the_ar_sampler_s_exit_leaves_a_cuda_generator_where_the_full_loop_does():
    from test_flat_inert import ArStub, padded_batch

    exits = 0
    for seed in range(8):
        out = {}
        for early in (False, True):
            s = ArSampler(eos_id=EOS_ID, temperature=0.8, early_exit=early)
            gen = _gen(seed)
            res = [s.sample(ArStub(seed), padded_batch(j), generator=gen) for j in range(3)]
            out[early] = ([x.y for x in res], gen.get_state(), sum(x.early_exited for x in res))
        assert all(torch.equal(a, b) for a, b in zip(out[True][0], out[False][0]))
        assert torch.equal(out[True][1], out[False][1])
        exits += out[True][2]
    assert exits > 0, "no batch exited early; the test proves nothing"


def test_the_dv_sampler_s_exit_leaves_a_cuda_generator_where_the_full_loop_does():
    from scmd.model.dv_sample import DvSampler, DvSamplerConfig
    from scmd.model.scmd import build
    from test_model_dv_sample_early_exit import LY, _batch, _steer

    torch.manual_seed(0)
    m = build("small_v6_dv").eval()
    b = _batch()
    states = {}
    for early in (False, True):
        gen = _gen(11)
        res = DvSampler(DvSamplerConfig(steps=LY, temperature=0.7, early_exit=early)).sample(
            _steer(m, b, [5, 8, 3]), b, generator=gen)
        states[early] = (gen.get_state(), res.early_exited, [split_at_eos(r) for r in res.y.tolist()])
    assert states[True][1] and not states[False][1]
    assert states[True][2] == states[False][2]
    assert torch.equal(states[True][0], states[False][0])


# ── the step cap with the generator on the card ───────────────────────────────────────────────────
@pytest.mark.parametrize("cap", [14, 20])
def test_the_cap_is_exact_censoring_with_a_cuda_generator(cap):
    from test_model_sample_abort import TailModel
    from test_model_syntax_l1 import GRAMMAR, LY, batch

    n_ab = 0
    for seed in range(3):
        out = {}
        for c in (0, cap):
            s = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1,
                                                early_exit=True, compact=True, abort_after_step=c))
            gen = _gen(seed)
            res = [s.sample(TailModel(seed), batch(16), generator=gen, grammar=GRAMMAR)
                   for _ in range(3)]
            out[c] = (res, gen.get_state())
        assert torch.equal(out[0][1], out[cap][1]), "the generator was left somewhere else"
        for f, k in zip(out[0][0], out[cap][0]):
            keep = (f.done_step > 0) & (f.done_step <= cap)
            assert torch.equal(k.aborted, ~keep)
            n_ab += int((~keep).sum())
            for r in torch.nonzero(keep).flatten().tolist():
                assert split_at_eos(k.y[r].tolist()) == split_at_eos(f.y[r].tolist())
    assert n_ab > 0


# ── a bf16 draw on the card: shared memory, compaction, early exit and the cap together ───────────
def _bf16_box(tmp_path, monkeypatch):
    import test_stageb_inert as SH
    from scmd.model.scmd import build

    SH.install_tiers(monkeypatch)
    src = SH.make_source(tmp_path)
    torch.manual_seed(0)
    return SH, src, build("t_v5e").eval().cuda()


def test_a_bf16_draw_runs_in_bf16_on_the_card_with_every_draw_flag(tmp_path, monkeypatch):
    import test_train_v5e as TV
    from scmd.eval import v5e_draw as D

    SH, src, model = _bf16_box(tmp_path, monkeypatch)
    key, row = SH.held(src)[0]
    ly = int(src.cfg.ly)
    seen: list[torch.dtype] = []
    lin = next(m for m in model.modules() if isinstance(m, torch.nn.Linear))
    h = lin.register_forward_hook(lambda m, i, o: seen.append(o.dtype))
    smp = ConfidenceSampler(SamplerConfig(steps=ly, temperature=0.7, max_take_per_step=1,
                                          early_exit=True, compact=True, shared_memory=True,
                                          abort_after_step=ly // 2))
    try:
        for prec in ("fp32", "bf16"):
            seen.clear()
            cfg = D.DrawConfig(n=8, batch=4, steps=ly, temperature=0.7, syntax="l1",
                               record_ids=True, precision=prec)
            recs = D.draw_target(model, src, key, row, cfg, sampler=smp, tok=TV._Tok(),
                                 name_parts=SH.NAMES, device="cuda")
            assert len(recs) == 8 and all("done_step" in r or prec == "fp32" for r in recs)
            assert seen and set(seen) == {torch.bfloat16 if prec == "bf16" else torch.float32}
    finally:
        h.remove()


def test_oom_halve_retries_a_bf16_draw_at_half_the_batch(tmp_path, monkeypatch):
    import test_train_v5e as TV
    from scmd.eval import v5e_draw as D

    SH, src, model = _bf16_box(tmp_path, monkeypatch)
    key, row = SH.held(src)[0]
    ly = int(src.cfg.ly)
    smp = ConfidenceSampler(SamplerConfig(steps=ly, temperature=0.7, max_take_per_step=1,
                                          early_exit=True))
    real = smp.sample

    def tight(model, batch, **kw):
        assert torch.is_autocast_enabled("cuda"), "the retry left the bf16 region"
        if int(batch["target"].shape[0]) > 2:
            raise torch.OutOfMemoryError("synthetic")
        return real(model, batch, **kw)

    monkeypatch.setattr(smp, "sample", tight)
    cfg = D.DrawConfig(n=4, batch=4, steps=ly, temperature=0.7, oom_halve=True, precision="bf16")
    recs = D.draw_target(model, src, key, row, cfg, sampler=smp, tok=TV._Tok(), name_parts=SH.NAMES,
                         device="cuda")
    assert len(recs) == 4 and {r["batch"] for r in recs} == {2}

"""P17's schedule and optimiser arms: WSD + cooldown beta2, the Muon/AdamW hybrid, SAM.

Each is inert at its default (the shipped cosine/AdamW path is untouched and every existing
checkpoint's `resolved()` is unchanged), and each does the one thing it claims when switched on.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from torch import nn  # noqa: E402

from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402
from scmd.train import ckpt as C  # noqa: E402
from scmd.train.loop import LrSchedule, MicroLoss, TrainConfig, Trainer, build_optimizer  # noqa: E402
from scmd.train.optim import HybridMuonAdamW, muon_params, sam_perturbation  # noqa: E402
from scmd.train.run import RunError, RunSpec  # noqa: E402

from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent


def tiny_scmd() -> Scmd:
    return Scmd(ScmdConfig(vocab_size=48, d=16, h=2, n_enc=1, n_dec=2, lt=8, ly=12, lp=6, k_max=4,
                           init_seed=0))


# ── WSD ──────────────────────────────────────────────────────────────────────────────────────────
def test_cosine_is_still_the_default_and_its_dict_is_unchanged():
    s = LrSchedule(peak=3e-4, floor=3e-5, warmup_steps=10, total_steps=100)
    assert set(s.as_dict()) == {"peak", "floor", "warmup_steps", "total_steps"}
    assert s.lr(100) == pytest.approx(3e-5)


@pytest.mark.parametrize("shape, mid", [("linear", 0.5), ("sqrt", 1 - math.sqrt(0.5)),
                                        ("cosine", 0.5)])
def test_wsd_holds_peak_then_decays_over_the_last_fraction(shape, mid):
    s = LrSchedule(peak=1.0, floor=0.0 + 1e-9, warmup_steps=10, total_steps=100, shape="wsd",
                   decay_frac=0.2, decay_shape=shape)
    assert s.decay_start == 80
    assert s.lr(10) == 1.0 and s.lr(79) == 1.0
    assert s.lr(90) == pytest.approx(mid, abs=1e-6)
    assert s.lr(100) == pytest.approx(0.0, abs=1e-6)
    assert s.as_dict()["shape"] == "wsd"


def test_train_config_omits_every_p17_field_at_default_and_records_a_set_one():
    base = TrainConfig(n_examples=1000).resolved()
    for k in ("schedule_shape", "decay_frac", "decay_shape", "cooldown_beta2", "optimizer",
              "muon_momentum", "sam_rho", "sam_adaptive"):
        assert k not in base
    arm = TrainConfig(n_examples=1000, optimizer="muon_hybrid", sam_rho=0.05).resolved()
    assert arm["optimizer"] == "muon_hybrid" and arm["sam_rho"] == 0.05
    assert C.config_diff(base, arm), "resuming under a different optimiser must be refused"


# ── the trainer ──────────────────────────────────────────────────────────────────────────────────
class NoisyQuadratic:
    """A loss that draws from a HELD generator — so a SAM replay that did not rewind it would
    compute its second gradient on different noise, and the generator would end in a different
    state from a plain step."""

    def __init__(self, seed: int = 0) -> None:
        self.generator = torch.Generator().manual_seed(seed)

    def __call__(self, model: nn.Module, batch) -> MicroLoss:
        x = batch
        noise = torch.randn(x.shape, generator=self.generator)
        per = (model(x + 0.1 * noise) - 1.0).pow(2).sum(-1)
        return MicroLoss.from_positions(per)


def trainer(**cfg_kw) -> Trainer:
    torch.manual_seed(0)
    model = nn.Sequential(nn.Linear(6, 8), nn.Tanh(), nn.Linear(8, 3))
    cfg = TrainConfig(n_examples=32, micro_batch=4, accum_steps=2, epochs=4, seed=3,
                      warmup_steps=2, peak_lr=1e-2, floor_lr=1e-3, ema_decay=0.9, **cfg_kw)
    data = torch.randn(32, 6, generator=torch.Generator().manual_seed(1))
    return Trainer(model=model, cfg=cfg, loss_fn=NoisyQuadratic(),
                   make_batch=lambda idx: data[list(idx)])


def test_sam_rewinds_the_generator_and_steps_from_theta_not_from_the_perturbed_point():
    plain, sam = trainer(), trainer(sam_rho=0.05)
    theta0 = [p.detach().clone() for p in sam.model.parameters()]
    plain.run_step()
    out = sam.run_step()
    assert torch.equal(plain.loss_fn.generator.get_state(), sam.loss_fn.generator.get_state())
    assert sam.ema.n_updates == sam.step == 1
    moved = [p.detach() for p in sam.model.parameters()]
    assert any(not torch.equal(a, b) for a, b in zip(moved, [p.detach() for p in plain.model.parameters()],
                                                         strict=True)), "SAM must change the step"
    assert math.isfinite(out.loss) and not out.skipped
    # the step is a small move from theta0, not from theta0 + eps
    for a, b in zip(theta0, moved, strict=True):
        assert float((a - b).abs().max()) < 0.1


def test_sam_rho_zero_is_bitwise_the_plain_step():
    a, b = trainer(), trainer(sam_rho=0.0)
    for _ in range(3):
        a.run_step()
        b.run_step()
    for x, y in zip(a.model.parameters(), b.model.parameters(), strict=True):
        assert torch.equal(x, y)


def test_the_sam_perturbation_has_norm_rho():
    p = nn.Parameter(torch.tensor([3.0, 4.0]))
    p.grad = torch.tensor([3.0, 4.0])
    (e,) = sam_perturbation([p], 0.5)
    assert float(e.norm()) == pytest.approx(0.5)


def test_cooldown_beta2_switches_at_the_decay_start_only():
    t = trainer(schedule_shape="wsd", decay_frac=0.25, cooldown_beta2=0.999)
    start = t.schedule.decay_start
    while t.step < start:
        t.run_step()
        assert t.opt.param_groups[0]["betas"][1] == 0.95
    t.run_step()
    assert t.opt.param_groups[0]["betas"][1] == 0.999


# ── Muon ─────────────────────────────────────────────────────────────────────────────────────────
def test_muon_takes_exactly_the_layer_stack_matrices():
    m = tiny_scmd()
    mu = {id(p) for p in muon_params(m)}
    names = {n for n, p in m.named_parameters() if id(p) in mu}
    assert names and all(n.startswith(("encoder.layers.", "dec.")) for n in names)
    assert all(dict(m.named_parameters())[n].dim() == 2 for n in names)
    for n in ("encoder.emb.weight", "pos_dec.weight", "ptr.ptr_q.weight", "ptr.ptr_in.weight"):
        assert n not in names


def test_the_hybrid_checkpoints_through_the_one_optimizer_format_and_resumes_exactly():
    torch.manual_seed(0)
    m1 = tiny_scmd()
    cfg = TrainConfig(n_examples=100, optimizer="muon_hybrid")
    o1 = build_optimizer(m1, cfg, fused=False)
    assert isinstance(o1, HybridMuonAdamW)
    groups = {g["scmd_group"] for g in o1.param_groups}
    assert groups == {"muon", "decay", "no_decay"}

    def one_step(model, opt, seed):
        g = torch.Generator().manual_seed(seed)
        for p in model.parameters():
            p.grad = torch.randn(p.shape, generator=g) * 0.01
        opt.step()

    one_step(m1, o1, 1)
    tensors: dict = {}
    scalars, pgroups = C._flatten_optimizer(o1, tensors)

    m2 = tiny_scmd()
    m2.load_state_dict(m1.state_dict())
    o2 = build_optimizer(m2, cfg, fused=False)

    class _L:
        pass
    loaded = _L()
    # CLONED: `state_dict()` hands back the live state tensors (AdamW's `step` included), and a
    # checkpoint read from disk never aliases the optimizer that wrote it.
    loaded.tensors = {k: v.clone() for k, v in tensors.items()}
    loaded.meta = _L()
    loaded.meta.opt_scalars = scalars
    loaded.meta.opt_param_groups = pgroups
    o2.load_state_dict(C._unflatten_optimizer(loaded))

    one_step(m1, o1, 2)
    one_step(m2, o2, 2)
    for a, b in zip(m1.parameters(), m2.parameters(), strict=True):
        assert torch.equal(a, b)


def test_the_run_spec_refuses_meaningless_arm_values():
    def micro(*sets):
        return RunSpec.load(REPO / "configs/micro.toml", list(sets))
    with pytest.raises(RunError, match="decay_frac"):
        micro("optim.schedule_shape=wsd")
    with pytest.raises(RunError, match="cooldown_beta2"):
        micro("optim.cooldown_beta2=0.999")
    with pytest.raises(RunError, match="optimizer"):
        micro("optim.optimizer=lion")
    with pytest.raises(RunError, match="sam_adaptive"):
        micro("optim.sam_adaptive=true")
    ok = micro("optim.schedule_shape=wsd", "optim.decay_frac=0.2", "optim.cooldown_beta2=0.999",
               "optim.optimizer=muon_hybrid", "optim.sam_rho=0.05")
    tc = ok.train_config(tokens_per_example=1, corpus_id="c")
    assert (tc.schedule().shape, tc.optimizer, tc.sam_rho) == ("wsd", "muon_hybrid", 0.05)


# ── Phase 0b · D: the learning-rate spread ───────────────────────────────────────────────────────
def test_no_spread_is_the_default_and_leaves_the_schedule_dict_unchanged():
    s = LrSchedule(peak=3e-4, floor=3e-5, warmup_steps=10, total_steps=100)
    assert "spread" not in s.as_dict()
    assert "lr_spread" not in TrainConfig(n_examples=1000).resolved()


def test_loguniform_spread_is_a_pure_function_of_the_step_within_ratio_and_one():
    s = LrSchedule(peak=1.0, floor=0.5, warmup_steps=10, total_steps=10_000, shape="wsd",
                   decay_frac=0.01, spread="loguniform", spread_ratio=0.1)
    mults = [s.lr(k) for k in range(10, 5000)]
    assert all(0.1 - 1e-12 <= m <= 1.0 for m in mults)
    assert [s.lr(k) for k in range(10, 50)] == [s.lr(k) for k in range(10, 50)]
    logs = [math.log10(m) for m in mults]
    assert sum(logs) / len(logs) == pytest.approx(-0.5, abs=0.02), "log-uniform: mean log10 = -0.5"
    assert s.lr(5) == pytest.approx(0.6), "warmup is untouched"


def test_cycle_spread_alternates_blocks_after_warmup():
    s = LrSchedule(peak=1.0, floor=0.5, warmup_steps=10, total_steps=10_000, shape="wsd",
                   decay_frac=0.01, spread="cycle", spread_ratio=0.25, spread_block=5)
    assert [s.lr(k) for k in range(10, 30)] == [0.25] * 5 + [1.0] * 5 + [0.25] * 5 + [1.0] * 5


def test_the_run_spec_carries_the_spread_and_refuses_it_half_set():
    def micro(*sets):
        return RunSpec.load(REPO / "configs/micro.toml", list(sets))
    with pytest.raises(RunError, match="lr_spread_ratio"):
        micro("optim.lr_spread=loguniform")
    with pytest.raises(RunError, match="lr_spread_block"):
        micro("optim.lr_spread=cycle", "optim.lr_spread_ratio=0.1")
    tc = micro("optim.lr_spread=cycle", "optim.lr_spread_ratio=0.1",
               "optim.lr_spread_block=500").train_config(tokens_per_example=1, corpus_id="c")
    assert tc.schedule().spread == "cycle" and tc.resolved()["lr_spread_block"] == 500

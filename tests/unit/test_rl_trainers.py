"""The two trainers and the reward adapter, each tested on what it must refuse or provably do.

THE PLACKETT–LUCE CHECK SHARES NO ALGEBRA WITH THE IMPLEMENTATION
─────────────────────────────────────────────────────────────────
`plackett_luce_logprob` is the quantity both trainers stand on, so it is checked S14-style:
against a direct enumeration of the sequential-softmax product, written here with its own
arithmetic. And the Gumbel-top-k equivalence is checked by frequency — 4,000 seeded draws against
the analytic softmax — because "the trick is standard" is a citation, not a test.

THE GRPO SIGN CHECK IS FIRST-ORDER EXACT
────────────────────────────────────────
With two draws and rewards (1, 0), advantages are (+a, −a), so one SGD step moves parameters
along `∇logp₁ − ∇logp₀` (scaled). To first order the rewarded trajectory's log-prob rises
RELATIVE to the unrewarded one's by `lr·‖∇logp₁ − ∇logp₀‖² ≥ 0`, strict unless the two
trajectories' gradients coincide — so the assertion is on the RELATIVE movement, which is the
guarantee the algebra actually gives, not on absolute movement, which it does not.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from scmd.model.sample import SamplerConfig  # noqa: E402
from scmd.rl.env import DenoiseEnv  # noqa: E402
from scmd.rl.gfn import tb_loss, uniform_backward_logprob  # noqa: E402
from scmd.rl.grpo import group_advantages, grpo_loss, trajectory_logprob  # noqa: E402
from scmd.rl.policy import CnnPolicy, plackett_luce_logprob  # noqa: E402
from scmd.rl.reward import (  # noqa: E402
    VerifyReward,
    binary_reward,
    offline_verdicts,
    oracle_agreement,
)

from tests.unit.test_rl_env import GOLD, LY, PadCascade, make_batch  # noqa: E402


def _rollouts(n: int, *, seed: int = 0):
    env = DenoiseEnv(SamplerConfig(steps=LY))
    policy = CnnPolicy()
    outs = env.rollout(PadCascade(), make_batch(GOLD), policy, n_draws=n,
                       policy_generator=torch.Generator().manual_seed(seed))
    return policy, [r.buffer for r in outs]


# ── Plackett–Luce, against its own enumeration ───────────────────────────────────────────────────
def test_plackett_luce_logprob_matches_direct_enumeration():
    scores = torch.tensor([0.3, -1.2, 2.0, 0.0])
    support = torch.tensor([True, True, True, False])
    order = torch.tensor([2, 0])
    got = float(plackett_luce_logprob(scores, order, support))
    e = [math.exp(s) for s in (0.3, -1.2, 2.0)]
    want = math.log(e[2] / sum(e)) + math.log(e[0] / (e[0] + e[1]))
    assert abs(got - want) < 1e-6


def test_gumbel_perturbed_argmax_realises_the_softmax_frequencies():
    """Gumbel(0,1) noise on scores, then argmax, IS a categorical draw from softmax(scores) —
    the equivalence the rollout's stochastic take rests on, measured rather than cited."""
    scores = torch.tensor([1.0, 0.0, -1.0, 0.5])
    g = torch.Generator().manual_seed(7)
    n = 4000
    u = torch.rand((n, 4), generator=g).clamp_(1e-9, 1 - 1e-9)
    picks = (scores - torch.log(-torch.log(u))).argmax(dim=1)
    freq = torch.bincount(picks, minlength=4).float() / n
    want = torch.softmax(scores, dim=0)
    assert (freq - want).abs().max() < 0.03, f"freq {freq.tolist()} vs softmax {want.tolist()}"


# ── GRPO ─────────────────────────────────────────────────────────────────────────────────────────
def test_a_uniform_group_teaches_nothing():
    """All-equal rewards centre to zero advantage, so the group contributes zero gradient — the
    property that makes a sparse binary reward usable: only discordant groups teach."""
    assert group_advantages(torch.tensor([1.0, 1.0, 1.0])).abs().max() == 0.0
    policy, buffers = _rollouts(2)
    loss = grpo_loss(policy, buffers, torch.tensor([1.0, 1.0]))
    loss.backward()
    for p in policy.parameters():
        assert p.grad is None or p.grad.abs().max() == 0.0


def test_grpo_moves_the_rewarded_trajectory_up_relative_to_the_unrewarded_one():
    policy, buffers = _rollouts(2, seed=5)
    before = [float(trajectory_logprob(policy, b).detach()) for b in buffers]
    loss = grpo_loss(policy, buffers, torch.tensor([1.0, 0.0]))
    loss.backward()
    grads = [p.grad.clone() for p in policy.parameters()]
    assert any(g.abs().max() > 0 for g in grads), "a discordant group produced no gradient"
    with torch.no_grad():
        for p, g in zip(policy.parameters(), grads):
            p -= 1e-4 * g
    after = [float(trajectory_logprob(policy, b).detach()) for b in buffers]
    assert (after[0] - before[0]) - (after[1] - before[1]) > 0.0, (
        "the rewarded trajectory did not gain log-prob relative to the unrewarded one")


def test_grpo_refuses_a_group_whose_rewards_are_not_its_draws():
    policy, buffers = _rollouts(2)
    with pytest.raises(ValueError, match="same draws"):
        grpo_loss(policy, buffers, torch.tensor([1.0, 0.0, 1.0]))


# ── GFN trajectory balance ───────────────────────────────────────────────────────────────────────
def test_tb_loss_is_finite_on_a_failed_draw_and_the_floor_is_refused_at_zero():
    """A binary Lean reward is mostly 0.0; `reward_floor` is what keeps `log R` finite exactly
    where the data is. A floor of 0 would make every unsolved target's residual infinite."""
    z = torch.zeros((), requires_grad=True)
    loss = tb_loss(z, logpf=torch.tensor(-3.0), logpb=torch.tensor(-2.0),
                   reward=torch.tensor(0.0))
    assert torch.isfinite(loss)
    loss.backward()
    assert z.grad is not None and torch.isfinite(z.grad)
    with pytest.raises(ValueError, match="reward_floor"):
        tb_loss(z, logpf=torch.tensor(0.0), logpb=torch.tensor(0.0),
                reward=torch.tensor(1.0), reward_floor=0.0)


def test_uniform_backward_is_minus_log_factorial_of_the_taken_count():
    _, buffers = _rollouts(1, seed=2)
    n = sum(buffers[0].taken_per_step(0))
    got = float(uniform_backward_logprob(buffers[0]))
    assert abs(got + math.lgamma(n + 1)) < 1e-5


# ── the policy baseline's shape ──────────────────────────────────────────────────────────────────
def test_the_cnn_policy_is_actually_shallow_and_differentiable():
    """`policy_param_count_report_only`'s quantity, bounded here so "shallow CNN" stays a checked
    property rather than a description: two conv layers, thousands of parameters, not millions."""
    p = CnnPolicy()
    assert 0 < p.param_count < 50_000, p.param_count
    feats = torch.randn(2, len(next(p.conv1.parameters())[0]), 16)
    scores = p.scores_from_features(feats)
    assert scores.shape == (2, 16)
    scores.sum().backward()
    assert all(q.grad is not None for q in p.parameters())


# ── the reward adapter ───────────────────────────────────────────────────────────────────────────
class _Verdict:
    def __init__(self, ok: bool) -> None:
        self.ok = ok


def test_the_adapter_returns_the_verdict_and_nothing_softer():
    calls = []

    def verify(ids, example):
        calls.append((tuple(ids), example["name"]))
        return _Verdict(example["name"] == "good")

    r = VerifyReward(verify)
    assert r([1, 2], {"name": "good"}) == 1.0
    assert r([3], {"name": "bad"}) == 0.0
    assert calls == [((1, 2), "good"), ((3,), "bad")]
    assert binary_reward(True) == 1.0 and binary_reward(_Verdict(False)) == 0.0


def test_oracle_agreement_measures_and_refuses_an_empty_measurement():
    r = VerifyReward(lambda ids, ex: _Verdict(ex["ok"]))
    cases = [((1,), {"ok": True}, True), ((2,), {"ok": False}, False)]
    assert oracle_agreement(r, cases) == 1.0
    disagree = [((1,), {"ok": True}, False)]
    assert oracle_agreement(r, disagree) == 0.0
    with pytest.raises(ValueError, match="unmeasured"):
        oracle_agreement(r, [])


def test_offline_verdicts_read_verify_pool_records_and_refuse_a_verdict_that_is_not_one(tmp_path):
    p = tmp_path / "verdicts.jsonl"
    p.write_text('{"key": "a", "ok": true, "extra": 1}\n{"key": "b", "ok": false}\n',
                 encoding="utf-8")
    assert offline_verdicts(p) == {"a": True, "b": False}
    p.write_text('{"key": "c"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="refusing"):
        offline_verdicts(p)

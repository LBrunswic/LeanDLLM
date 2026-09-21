"""M9's trainer and S24's driver against what `[S24]` pre-registered.

Two properties are load-bearing here and neither is about convergence.

**The group is the unit, and only discordant groups teach.** A binary reward centred on the group
mean is exactly zero when every draw solved or none did, so a trainer that produced gradient there
would be learning from a constant. That is checked as arithmetic rather than asserted in a comment.

**The rollout targets are not the evaluation targets.** `[S24.thresholds].rollout_targets_disjoint`
was added 2026-08-11 before any driver existed, and `test_rl_rollout_targets_are_disjoint_from_the_eval_set`
is the instrument its `do_not_proceed_if` names. It is a REFUSAL and not a filter: a draw that
silently drops the overlap is the shape the gold-oracle failure had.
"""

from __future__ import annotations

import importlib.util
import sys
import tomllib
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

REPO = Path(__file__).resolve().parent.parent.parent

from scmd.rl.env import RolloutBuffer, RolloutStep          # noqa: E402
from scmd.rl.policy import CnnPolicy, N_FEATURES           # noqa: E402
from scmd.rl.train import Group, PolicyTrainer, TrainConfig  # noqa: E402


def _driver():
    spec = importlib.util.spec_from_file_location(
        "_rl_finetune_under_test", REPO / "tools" / "measure" / "rl_finetune.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _gates() -> dict:
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S24"]


def _buffer(*, ly: int = 12, n_steps: int = 3, batch: int = 2, seed: int = 0) -> RolloutBuffer:
    """A closed trajectory of the right SHAPE — the loss never asks whether a model produced it."""
    g = torch.Generator().manual_seed(seed)
    steps = []
    take = ly // n_steps
    for s in range(n_steps):
        feats = torch.randn(batch, N_FEATURES, ly, generator=g)
        support = torch.zeros(batch, ly, dtype=torch.bool)
        support[:, s * take:] = True
        order = tuple(torch.arange(s * take, (s + 1) * take) for _ in range(batch))
        steps.append(RolloutStep(step=s, features=feats, support=support, order=order))
    return RolloutBuffer(steps=tuple(steps))


# ── the group ────────────────────────────────────────────────────────────────────────────────────
def test_a_group_whose_draws_and_rewards_disagree_is_refused():
    """The advantage is centred on the same draws it scores, or it is centred on something else."""
    with pytest.raises(ValueError, match="same draws"):
        Group(example=0, buffers=[_buffer(), _buffer()], rewards=torch.tensor([1.0, 0.0, 1.0]))


@pytest.mark.parametrize("rewards,discordant", [
    ([0.0, 0.0, 0.0], False),          # nothing solved it — no signal
    ([1.0, 1.0, 1.0], False),          # everything solved it — no signal
    ([1.0, 0.0, 0.0], True),
])
def test_only_a_discordant_group_carries_signal(rewards, discordant):
    g = Group(example=0, buffers=[_buffer() for _ in rewards], rewards=torch.tensor(rewards))
    assert g.discordant is discordant


def test_a_concordant_group_produces_no_gradient_and_a_discordant_one_does():
    """GRPO's baseline is the group mean, so the all-solved and none-solved groups are free.

    This is the McNemar observation wearing a training loop: the discordant cells are the only
    ones that carry information, and here that is arithmetic rather than an analogy.
    """
    policy = CnnPolicy()
    tr = PolicyTrainer(policy, TrainConfig(trainer="grpo"))
    flat = [Group(example=0, buffers=[_buffer(seed=i) for i in range(4)],
                  rewards=torch.zeros(4))]
    loss, stats = tr.loss(flat)
    loss.backward()
    assert stats.n_discordant == 0
    assert all(p.grad is None or float(p.grad.abs().sum()) == 0.0 for p in policy.parameters())

    policy.zero_grad(set_to_none=True)
    mixed = [Group(example=0, buffers=[_buffer(seed=i) for i in range(4)],
                   rewards=torch.tensor([1.0, 0.0, 0.0, 0.0]))]
    loss, stats = tr.loss(mixed)
    loss.backward()
    assert stats.n_discordant == 1
    assert any(p.grad is not None and float(p.grad.abs().sum()) > 0.0 for p in policy.parameters())


# ── both trainers, one interface ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("trainer", ["grpo", "gfn"])
def test_both_trainers_step_the_policy_and_report_a_pre_clip_grad_norm(trainer):
    """`[S23]`'s "both trainers behind one interface" is only true if `step()` takes both."""
    policy = CnnPolicy()
    before = [p.detach().clone() for p in policy.parameters()]
    tr = PolicyTrainer(policy, TrainConfig(trainer=trainer, lr=1e-2))
    stats = tr.step([Group(example=0, buffers=[_buffer(seed=i) for i in range(4)],
                           rewards=torch.tensor([1.0, 0.0, 1.0, 0.0]))])
    assert stats.grad_norm > 0.0
    assert stats.n_draws == 4
    assert any(not torch.equal(a, b) for a, b in zip(before, policy.parameters()))


def test_the_gfn_arm_learns_log_z_and_the_grpo_arm_leaves_it_alone():
    """`log_z` is TRAINER state, not policy state — which is what keeps a saved policy loadable by
    `sampler_screen.py --policy` with no trainer in scope."""
    for trainer, moves in (("gfn", True), ("grpo", False)):
        tr = PolicyTrainer(CnnPolicy(), TrainConfig(trainer=trainer, lr=1e-1))
        z0 = float(tr.log_z.detach())
        tr.step([Group(example=0, buffers=[_buffer(seed=i) for i in range(3)],
                       rewards=torch.tensor([1.0, 0.0, 0.0]))])
        assert (abs(float(tr.log_z.detach()) - z0) > 0.0) is moves
        assert "log_z" not in tr.policy.state_dict()


def test_an_empty_batch_is_refused_rather_than_counted_as_a_step():
    tr = PolicyTrainer(CnnPolicy(), TrainConfig())
    with pytest.raises(ValueError, match="no groups"):
        tr.loss([])


def test_state_round_trips_through_a_state_dict():
    a = PolicyTrainer(CnnPolicy(), TrainConfig(trainer="gfn", lr=1e-2))
    a.step([Group(example=0, buffers=[_buffer(seed=i) for i in range(3)],
                  rewards=torch.tensor([1.0, 0.0, 1.0]))])
    b = PolicyTrainer(CnnPolicy(), TrainConfig(trainer="gfn", lr=1e-2))
    b.load_state_dict(a.state_dict())
    assert float(a.log_z) == float(b.log_z)
    for pa, pb in zip(a.policy.parameters(), b.policy.parameters()):
        assert torch.equal(pa, pb)


def test_distinct_frac_reports_within_group_diversity():
    """P12 caveat 1's stand-in at this stage: the GFN arm exists for diversity, and a collapse to
    one candidate per target has to be visible at step granularity, not at the delta."""
    tr = PolicyTrainer(CnnPolicy(), TrainConfig())
    _, stats = tr.loss([Group(example=0, buffers=[_buffer(seed=i) for i in range(4)],
                              rewards=torch.tensor([1.0, 0.0, 1.0, 0.0]),
                              ids_sha=("a", "a", "b", "c"))])
    assert stats.distinct_frac == pytest.approx(0.75)


# ── the pre-registration `[S24].do_not_proceed_if` names ─────────────────────────────────────────
def test_rl_rollout_targets_are_disjoint_from_the_eval_set():
    """The instrument `[S24].do_not_proceed_if` names, and a REFUSAL rather than a filter.

    The check is on NAMES: `decls.txt` repeats nine names over corpus_v2, so a row-level check
    would pass while the policy trained on a duplicate of an evaluation target under another row.
    """
    d = _driver()
    decls = [f"T{i}" for i in range(20)]
    assignment = {f"T{i}": {"file": "train" if i < 15 else "test",
                            "temporal": "train", "novel_premises": "train"} for i in range(20)}

    rows = d.rollout_targets(decls, assignment, split="file", n=5, seed=0,
                             eval_names=["T17", "T18"])
    assert rows and not ({decls[i] for i in rows} & {"T17", "T18"})

    # The overlap case is manufactured through the split itself: a name that is train-side AND in
    # the evaluation set must stop the run rather than be dropped from the draw.
    with pytest.raises(SystemExit, match="rollout_targets_disjoint"):
        d.rollout_targets(decls, assignment, split="file", n=15, seed=0,
                          eval_names=[f"T{i}" for i in range(15)])


def test_the_driver_reads_the_pinned_eval_names_from_the_committed_artifact_shape(tmp_path):
    """`stageA-names.jsonl` is one `{"decl": …}` per line; a plain JSON list is also accepted."""
    d = _driver()
    jl = tmp_path / "names.jsonl"
    jl.write_text('{"decl": "A"}\n{"decl": "B"}\n', encoding="utf-8")
    assert d.read_eval_names(jl) == ["A", "B"]
    js = tmp_path / "names.json"
    js.write_text('{"targets": ["A", "B"]}', encoding="utf-8")
    assert d.read_eval_names(js) == ["A", "B"]


def test_the_gate_block_pins_where_the_policy_learns_and_not_only_where_it_is_scored():
    """WR-79's shape, avoided: the row exists, is read by this file, and names its split."""
    g = _gates()
    t = g["thresholds"]
    assert t["rollout_targets_split"] == "file"
    assert t["rollout_targets_disjoint"] is True
    assert t["smoke_targets"] == 200 and t["verify_workers"] == 8
    assert "rollout_targets_disjoint" in g["do_not_proceed_if"]


def test_the_driver_freezes_the_model_and_says_so_in_code():
    """`[S24]`'s frozen-model constraint is a line of code, not a promise in a docstring."""
    src = (REPO / "tools" / "measure" / "rl_finetune.py").read_text(encoding="utf-8")
    assert "requires_grad_(False)" in src, "the frozen-model constraint is gone from the driver"
    assert "verify_pool.py" in src, "rewards must route through the pooled verifier (P12 caveat 2)"

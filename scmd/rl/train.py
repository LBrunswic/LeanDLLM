"""The finetuning loop: groups in, one optimizer step out — both trainers behind one interface.

WHAT THIS OWNS AND WHAT IT REFUSES
──────────────────────────────────
It owns the optimizer, the per-group bookkeeping, the gradient step and the state a run resumes
from. It does NOT own rollouts (that is `DenoiseEnv`), rewards (`scmd.rl.reward`, injected by the
caller that owns the REPL) or the model — S24 finetunes the POLICY ONLY, and the frozen-model
constraint is `[S24].do_not_proceed_if`'s, so this module never receives a model at all. A trainer
that cannot see the model cannot accidentally train it.

THE GROUP IS THE UNIT, AND ONLY DISCORDANT GROUPS TEACH
───────────────────────────────────────────────────────
A `Group` is one target's `n` draws with their binary verified rewards. GRPO centres on the group
mean, so a target every draw solves — or none does — contributes exactly zero gradient. That is
what makes a sparse binary reward usable, and it is McNemar's discordant-cell observation wearing
a training loop (`grpo.py`'s header). `n_discordant` is therefore reported on every step: a run
whose groups are never discordant is a run that is not learning from Lean, and the number says so
before the delta does.

WHY THE STATS ARE WHAT THEY ARE
───────────────────────────────
`grad_norm` is PRE-CLIP, the same convention `scmd.train` logs under (a post-clip norm is a
statement about the clip, not about the step). `distinct_frac` is the fraction of distinct
candidates within a group, and it stands in for P12 caveat 1's re-proposal instrument at this
stage: caveat 1 is about REMASK — a remask whose denoiser re-proposes the same token is a wasted
step — and S24's policy-only finetune re-orders the demasking within one absorbing segment, where
no remask action is taken. Rather than report a number about an action the stage does not perform,
the trace reports the diversity the objective is supposed to be buying. A GFN arm that collapses
to one candidate per target is visible here, at step granularity, instead of at the delta.

`log_z` is a single learned scalar for the trajectory-balance arm. It is part of the trainer's
state and not of the policy, which is what keeps the saved policy loadable by
`sampler_screen.py --policy` with no trainer in scope.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import torch
from torch import Tensor

from scmd.rl.env import RolloutBuffer
from scmd.rl.gfn import tb_loss, uniform_backward_logprob
from scmd.rl.grpo import grpo_loss, trajectory_logprob
from scmd.rl.policy import CnnPolicy

TRAINERS = ("grpo", "gfn")


@dataclass(frozen=True)
class Group:
    """One target's group: which example of the rollout batch it is, its draws, its rewards."""

    example: int
    buffers: list[RolloutBuffer]
    rewards: Tensor                      # (n_draws,) — binary verified verdicts
    #: per-draw candidate digests, for `distinct_frac`. Optional: the loss never reads them.
    ids_sha: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if len(self.buffers) != int(self.rewards.numel()):
            raise ValueError(
                f"group for example {self.example} has {len(self.buffers)} buffers against "
                f"{int(self.rewards.numel())} rewards — a group's draws and its rewards must be "
                "the same draws, or the advantage is centred on a different set than it scores")

    @property
    def n_draws(self) -> int:
        return len(self.buffers)

    @property
    def discordant(self) -> bool:
        """Some draw solved it and some did not — the only groups with a non-zero advantage."""
        s = float(self.rewards.sum())
        return 0.0 < s < float(self.n_draws)


@dataclass
class TrainConfig:
    """Every knob, defaulted to the precedent's values and named where it departs from one."""

    trainer: str = "grpo"
    lr: float = 1e-3
    #: GRPO's group-std normalisation. With a binary reward the std is a function of the group's
    #: success rate alone, so this mostly rescales the per-group learning rate; kept True for
    #: comparability with `jazbec2025unmasking`.
    normalise_advantages: bool = True
    #: No KL term, and the omission is stated rather than defaulted: the precedent removes it for a
    #: policy trained FROM SCRATCH, and this policy is trained from scratch — there is no reference
    #: policy to stay close to.
    reward_floor: float = 1e-4
    grad_clip: float = 1.0
    log_z_init: float = 0.0

    def __post_init__(self) -> None:
        if self.trainer not in TRAINERS:
            raise ValueError(f"trainer must be one of {TRAINERS}, got {self.trainer!r}")


@dataclass
class StepStats:
    loss: float = 0.0
    mean_reward: float = 0.0
    n_groups: int = 0
    n_discordant: int = 0
    n_draws: int = 0
    grad_norm: float = 0.0               # PRE-clip, as scmd.train logs it
    distinct_frac: float = 0.0
    log_z: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if k != "extra"}
        d.update(self.extra)
        return d


def _distinct_frac(groups: list[Group]) -> float:
    """Mean over groups of `#distinct candidates / #draws`. 0.0 when no digests were passed."""
    fracs = [len(set(g.ids_sha)) / g.n_draws for g in groups if g.ids_sha]
    return float(sum(fracs) / len(fracs)) if fracs else 0.0


class PolicyTrainer:
    """One interface, two objectives. `loss()` is pure and is what the tests hold; `step()` adds
    the optimizer so a driver has one call to make."""

    def __init__(self, policy: CnnPolicy, cfg: TrainConfig | None = None) -> None:
        self.policy = policy
        self.cfg = cfg or TrainConfig()
        # `log_z` is trainer state, not policy state — see the header. It is created for both arms
        # so the optimizer's parameter set does not depend on the objective, which keeps a resumed
        # `state_dict` loadable across an arm change.
        #
        # On the POLICY's device, for the same reason `trajectory_logprob` moves the buffer there:
        # a trainer whose only parameter sits on a different device from the rest is one mixed-
        # device op away from failing, and the GFN arm is where it would fail first (`tb_loss`
        # combines `log_z` with a `logpf` that came off the policy). 0-dim CPU tensors happen to
        # interoperate with CUDA ones, so this would have read as working until an op that does
        # not — the failure a `--trainer gfn` run would have hit and a CPU test never can.
        self.log_z = torch.nn.Parameter(
            torch.tensor(float(self.cfg.log_z_init),
                         device=next(policy.parameters()).device))
        params = list(policy.parameters()) + [self.log_z]
        self.opt = torch.optim.Adam(params, lr=self.cfg.lr)

    # ── the objective ────────────────────────────────────────────────────────────────────────────
    def loss(self, groups: list[Group]) -> tuple[Tensor, StepStats]:
        """Mean loss over groups, plus the stats the trace records. No optimizer, no side effects."""
        if not groups:
            raise ValueError("no groups — an optimizer step on an empty batch would be a no-op "
                             "reported as a step, which is how a run that stopped learning looks "
                             "exactly like one that is learning")
        losses: list[Tensor] = []
        for g in groups:
            if self.cfg.trainer == "grpo":
                losses.append(grpo_loss(self.policy, g.buffers, g.rewards, example=g.example,
                                        normalise=self.cfg.normalise_advantages))
            else:
                per_draw: list[Tensor] = []
                # `.to(log_z.device)` for the same reason `grpo_loss` moves its rewards: `r` is a
                # Lean verdict off a subprocess, and `log_z` now lives on the policy.
                for b, r in zip(g.buffers, g.rewards):
                    logpf = trajectory_logprob(self.policy, b, g.example)
                    logpb = uniform_backward_logprob(b, g.example)
                    per_draw.append(tb_loss(self.log_z, logpf, logpb, r.to(self.log_z.device),
                                            reward_floor=self.cfg.reward_floor))
                losses.append(torch.stack(per_draw).mean())
        total = torch.stack(losses).mean()

        n_draws = sum(g.n_draws for g in groups)
        stats = StepStats(
            loss=float(total.detach()),
            mean_reward=float(torch.cat([g.rewards.flatten().float() for g in groups]).mean()),
            n_groups=len(groups),
            n_discordant=sum(1 for g in groups if g.discordant),
            n_draws=n_draws,
            distinct_frac=_distinct_frac(groups),
            log_z=float(self.log_z.detach()),
        )
        return total, stats

    # ── the step ─────────────────────────────────────────────────────────────────────────────────
    def step(self, groups: list[Group]) -> StepStats:
        total, stats = self.loss(groups)
        self.opt.zero_grad(set_to_none=True)
        total.backward()
        # PRE-CLIP, and measured before `clip_grad_norm_` mutates anything: `clip_grad_norm_`
        # returns the pre-clip norm, so this is one call rather than two passes over the grads.
        norm = torch.nn.utils.clip_grad_norm_(
            list(self.policy.parameters()) + [self.log_z], self.cfg.grad_clip)
        stats.grad_norm = float(norm)
        self.opt.step()
        stats.log_z = float(self.log_z.detach())
        return stats

    # ── state ────────────────────────────────────────────────────────────────────────────────────
    def state_dict(self) -> dict[str, Any]:
        return {"policy": self.policy.state_dict(), "opt": self.opt.state_dict(),
                "log_z": self.log_z.detach().clone(), "cfg": vars(self.cfg)}

    def load_state_dict(self, sd: dict[str, Any]) -> None:
        self.policy.load_state_dict(sd["policy"])
        self.opt.load_state_dict(sd["opt"])
        with torch.no_grad():
            self.log_z.copy_(sd["log_z"])

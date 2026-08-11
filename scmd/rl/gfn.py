"""GFN — trajectory balance over denoising orders, the second trainer behind the same interface.

WHAT IS EXACT AND WHAT IS DECLARED
──────────────────────────────────
Trajectory balance (`malkin2022tb`'s objective): for a trajectory τ ending at terminal x with
reward R(x),  loss = (log Z + log P_F(τ) − log R(x) − log P_B(τ|x))².  `log P_F` here is exact —
the same Plackett–Luce step log-probabilities GRPO scores, summed over the trajectory
(`trajectory_logprob`). `log P_B` is the DECLARED simplification: uniform over the complete
orderings of the finally-taken positions, `−log N!`. That treats every ordering as reachable
backward, which the quota schedule does not strictly guarantee — a schedule-infeasible ordering
gets backward mass it cannot have, biasing Z. Stated here, in the gate's spirit (a disclosed
approximation is auditable; a silent one is WR-38), and revisited only if S24's measured delta
makes the GFN arm worth sharpening.

WHY A GFN ARM AT ALL
────────────────────
GRPO maximises expected reward and collapses happily onto one mode; a GFlowNet samples
proportionally to reward, which is the DIVERSITY objective — and diversity (pass@k saturating
slower) is the very property the 2026-08-11 decision retired R4 over. If the method's value is
many distinct verified proofs, the trainer whose stationary policy is reward-proportional is not
the exotic option; it is the aligned one. Both are behind one interface so S24 can say which,
with a number.
"""

from __future__ import annotations

import torch
from torch import Tensor

from scmd.rl.env import RolloutBuffer


def uniform_backward_logprob(buffer: RolloutBuffer, example: int = 0) -> Tensor:
    """`−log N!` for the N positions the trajectory finally took — the declared uniform P_B."""
    n = sum(buffer.taken_per_step(example))
    return -torch.lgamma(torch.tensor(float(n) + 1.0))


def tb_loss(log_z: Tensor, logpf: Tensor, logpb: Tensor, reward: Tensor, *,
            reward_floor: float = 1e-4) -> Tensor:
    """One trajectory's squared trajectory-balance residual.

    `reward_floor` keeps `log R` finite on the failed draws a binary Lean reward mostly returns:
    R = floor + r, so a failure is a small-but-positive terminal reward rather than −inf, which
    would make every unsolved target's residual infinite and the loss unusable exactly where the
    data is. The floor is a hyperparameter of the OBJECTIVE, not of the verifier — the verdict
    stays binary and the floor is declared at the call site.
    """
    if reward_floor <= 0.0:
        raise ValueError(f"reward_floor must be > 0, got {reward_floor} — log R must stay finite")
    log_r = torch.log(reward_floor + reward.float())
    return (log_z + logpf - log_r - logpb) ** 2

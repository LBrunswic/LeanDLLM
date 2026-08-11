"""GRPO — group-relative policy gradient on the verified binary reward.

WHY GRPO FIRST, AND WHY NO KL TERM
──────────────────────────────────
The decision named both trainers; GRPO is first because it is the lightest thing that learns from
a verifiable binary reward — no value network, no reward model, the baseline is the group mean.
The external precedent is exact: `jazbec2025unmasking` trains its unmasking policy "with group
relative policy optimization (GRPO)" and, for a policy trained from scratch, "remove[s] the KL
regularization term" — SCMD's policy is trained from scratch (there is no reference policy to
stay close to), so the KL term is omitted here for the same reason, stated rather than defaulted.

WHAT THE GROUP IS
─────────────────
One target's `n` draws. The reward is per-draw (verified: 1.0, else 0.0); the advantage is the
reward centred within the group, so a target every draw solves — or none does — contributes zero
gradient, which is what makes the sparse reward usable: only DISCORDANT groups teach. That is the
McNemar observation wearing a training loop.
"""

from __future__ import annotations

import torch
from torch import Tensor

from scmd.rl.env import RolloutBuffer
from scmd.rl.policy import CnnPolicy, plackett_luce_logprob


def group_advantages(rewards: Tensor, *, normalise: bool = True, eps: float = 1e-6) -> Tensor:
    """`(n,)` rewards → `(n,)` advantages: centred on the group mean, optionally scale-normalised.

    `normalise=True` divides by the group std — the common GRPO form. With a binary reward the
    std is a function of the group's success rate alone, so normalising mostly rescales the
    learning rate per group; it is kept as the default for comparability with the precedent and
    the flag exists so an ablation is a call-site change, not a fork.
    """
    adv = rewards - rewards.mean()
    if normalise:
        adv = adv / (rewards.std(unbiased=False) + eps)
    return adv


def trajectory_logprob(policy: CnnPolicy, buffer: RolloutBuffer, example: int = 0) -> Tensor:
    """Σ over steps of the Plackett–Luce log-prob of the realised pick order — WITH grad.

    Scores are recomputed from the STORED features (`caveats.md` §5: the rollout kept the summary,
    not the logits), so this is the only place the policy runs with `requires_grad` and nothing
    here touches the model. Steps whose take was empty (or whose support was) contribute zero.
    """
    total = torch.zeros((), dtype=torch.float32)
    for step in buffer.steps:
        order = step.order[example]
        if not order.numel():
            continue
        scores = policy.scores_from_features(step.features[example: example + 1])[0]
        total = total + plackett_luce_logprob(scores, order, step.support[example])
    return total


def grpo_loss(policy: CnnPolicy, buffers: list[RolloutBuffer], rewards: Tensor, *,
              example: int = 0, normalise: bool = True) -> Tensor:
    """The group's loss: `−mean(advantage · log π(trajectory))` over the `n` draws.

    `buffers[i]` and `rewards[i]` are draw `i` of ONE target (the group). A caller batching
    targets sums this per group — the centring must stay within the group or the baseline stops
    being the group mean and the whole variance argument dissolves.
    """
    if len(buffers) != int(rewards.numel()):
        raise ValueError(f"{len(buffers)} buffers against {int(rewards.numel())} rewards — "
                         "a group's draws and rewards must be the same draws")
    adv = group_advantages(rewards.float(), normalise=normalise)
    logps = torch.stack([trajectory_logprob(policy, b, example) for b in buffers])
    return -(adv.detach() * logps).mean()

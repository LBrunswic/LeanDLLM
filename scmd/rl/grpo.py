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

    The buffer is moved to the POLICY's device, not the other way round. A rollout is recorded
    wherever the model ran and is then parked wherever the caller can afford to hold it — the
    driver stores every round's buffers on CPU, because a round's features at `(B, C, Ly)` per
    step would otherwise sit in VRAM beside the frozen model. Where a record was parked is not
    the trainer's business, so the transfer happens here rather than being a precondition the
    caller has to remember. Every `.to()` below is a no-op when the two already agree, which is
    why the CPU path `[S23]` measured is bit-identical across this change.
    """
    dev = next(policy.parameters()).device
    total = torch.zeros((), dtype=torch.float32, device=dev)
    for step in buffer.steps:
        order = step.order[example]
        if not order.numel():
            continue
        scores = policy.scores_from_features(step.features[example: example + 1].to(dev))[0]
        total = total + plackett_luce_logprob(scores, order.to(dev),
                                              step.support[example].to(dev))
    return total


def grpo_loss(policy: CnnPolicy, buffers: list[RolloutBuffer], rewards: Tensor, *,
              example: int = 0, normalise: bool = True) -> Tensor:
    """The group's loss: `−mean(advantage · log π(trajectory))` over the `n` draws.

    `buffers[i]` and `rewards[i]` are draw `i` of ONE target (the group). A caller batching
    targets sums this per group — the centring must stay within the group or the baseline stops
    being the group mean and the whole variance argument dissolves.

    Rewards are aligned to the policy's device for the reason the buffer is: a reward here is a
    Lean VERDICT, so it arrives off a subprocess through JSON and is host-side by construction —
    there is no device it could plausibly already be on. Centring happens after the transfer and
    on one group's draws, so nothing about the advantage changes.
    """
    if len(buffers) != int(rewards.numel()):
        raise ValueError(f"{len(buffers)} buffers against {int(rewards.numel())} rewards — "
                         "a group's draws and rewards must be the same draws")
    dev = next(policy.parameters()).device
    adv = group_advantages(rewards.float().to(dev), normalise=normalise)
    logps = torch.stack([trajectory_logprob(policy, b, example) for b in buffers])
    return -(adv.detach() * logps).mean()

"""Denoising policies: the fixed planner, the shallow-CNN baseline, and the recording wrapper.

THE FIXED PLANNER IS A POLICY, AND THAT IS THE PARITY GATE
──────────────────────────────────────────────────────────
`ConfidencePolicy.rank` returns `obs.rank` unchanged — the shipped confidence ordering, read back
to the sampler through the same hook a trained policy uses. `[S23].env_parity_frac_min = 1.0`
asserts that a trajectory drawn this way is id-for-id the trajectory drawn with no policy at all:
that pins the WIRING (the observation carries exactly what the loop ranks on), which is the
property every later measurement stands on. `liu2025ddpd` Remark 3.2 is the framing: masked
diffusion is "a denoiser-only modeling paradigm with a fixed planner" — this class is that
planner, made explicit.

FEATURES ARE THE STORED OBSERVABLE, NEVER THE LOGITS
────────────────────────────────────────────────────
`plan/P12-rl/caveats.md` §5: rollouts store per-step action log-probs and the observable summary
the policy consumed, never the full logits tensor (the S2 infotree lesson — never RETAIN the heavy
object). So `CnnPolicy` is split: `features(obs)` reduces `(B, Ly, V+K)` logits to `(B, C, Ly)`
with `C = N_FEATURES` (≈ tens, not thousands), and `scores_from_features` is the trainable part.
A trainer recomputes scores from STORED features with grad; the rollout itself runs under the
sampler's `no_grad` and keeps nothing heavier than the features.

STOCHASTIC TAKE-SETS ARE GUMBEL-TOP-K, AND THE LOG-PROB IS PLACKETT–LUCE
────────────────────────────────────────────────────────────────────────
The sampler turns scores into a take via `_topk_mask`. Adding Gumbel(0,1) noise to the scores
before that top-k IS sampling the take sequence without replacement from the Plackett–Luce
distribution over the support — so the policy stays a pure ranking function, the sampler keeps
selection, and the realised order's log-probability is exactly computable from the unperturbed
scores (`plackett_luce_logprob`). Both trainers consume that quantity.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

import torch
from torch import Tensor, nn

from scmd.common.schemas import PAD_ID
from scmd.model.sample import PolicyObs

#: `CnnPolicy.features` channel count: 8 top-log-prob values + 7 scalar per-position signals.
TOPK_FEAT: Final[int] = 8
N_FEATURES: Final[int] = TOPK_FEAT + 7


class ConfidencePolicy:
    """The shipped sampler as a policy — the DDPD fixed planner. `rank` is the identity on
    `obs.rank`, and the parity gate is the proof that the identity is wired, not assumed."""

    def rank(self, obs: PolicyObs) -> Tensor:
        return obs.rank


def obs_features(obs: PolicyObs) -> Tensor:
    """`(B, C, Ly)` float32 — the observable summary a policy consumes and a rollout stores.

    Derived from the loop's own tensors, cheap, and small enough to retain per step: at the
    shipped geometry one step's features are `C × Ly ≈ 15 × 384` floats per example, against the
    `(Ly, V+K)` logits this deliberately forgets. Everything is computed from `obs.logits` (the
    carry-over-constrained view), so a policy sees the same distribution the sampler draws from.
    """
    # Clamped ONCE, at the source: a resolved position's carry-over distribution is a one-hot
    # with `-inf` everywhere else, and `-inf` in any channel walks through a convolution as NaN.
    # `-30` is past every probability the policy could act on (`e^-30 ≈ 1e-13`), so the clamp
    # changes no ordering — it changes only whether a gradient exists.
    logp = torch.log_softmax(obs.logits.float(), dim=-1).clamp(min=-30.0)
    probs = logp.exp()
    top = logp.topk(TOPK_FEAT, dim=-1).values                       # (B, Ly, TOPK_FEAT)
    entropy = -(probs * logp).sum(dim=-1)                           # (B, Ly)
    p_pad = probs[..., PAD_ID]
    margin = top[..., 0] - top[..., 1]
    step_frac = torch.full_like(p_pad, obs.step / max(obs.steps, 1))
    scalars = torch.stack([
        obs.conf.float(), entropy, p_pad, margin,
        obs.masked.float(), obs.eligible.float(), step_frac,
    ], dim=-1)                                                      # (B, Ly, 7)
    return torch.cat([top, scalars], dim=-1).permute(0, 2, 1).contiguous()


class CnnPolicy(nn.Module):
    """The decision's baseline, verbatim: a shallow CNN on (features of) the logits with
    max-pooling. Two Conv1d layers over the block axis with a stride-1 MaxPool between them, so
    the receptive field sees a neighbourhood (an unmasked island's edge, a `<pad>` frontier)
    without the model growing past "shallow". Output: one score per position; the sampler's
    quota machinery turns scores into a take, which keeps termination the sampler's property."""

    def __init__(self, *, hidden: int = 32, kernel: int = 5, pool: int = 3,
                 init_seed: int = 0) -> None:
        super().__init__()
        g = torch.Generator().manual_seed(init_seed)
        self.conv1 = nn.Conv1d(N_FEATURES, hidden, kernel, padding=kernel // 2)
        self.pool = nn.MaxPool1d(pool, stride=1, padding=pool // 2)
        self.conv2 = nn.Conv1d(hidden, 1, 3, padding=1)
        with torch.no_grad():
            for p in self.parameters():
                p.copy_(torch.empty_like(p).normal_(0.0, 0.02, generator=g))

    def scores_from_features(self, feats: Tensor) -> Tensor:
        """`(B, C, Ly)` → `(B, Ly)` scores. The trainable half; grad flows through here only."""
        h = torch.relu(self.conv1(feats))
        h = self.pool(h)
        return self.conv2(h).squeeze(1)

    def features(self, obs: PolicyObs) -> Tensor:
        return obs_features(obs)

    def rank(self, obs: PolicyObs) -> Tensor:
        return self.scores_from_features(self.features(obs))

    @property
    def param_count(self) -> int:
        """`[S23.thresholds].policy_param_count_report_only`'s quantity."""
        return sum(p.numel() for p in self.parameters())


def plackett_luce_logprob(scores: Tensor, order: Tensor, support: Tensor) -> Tensor:
    """log P of picking `order` sequentially without replacement, ∝ softmax(`scores`) on `support`.

    One example at a time: `scores` `(Ly,)`, `order` `(q,)` long — the realised pick sequence,
    best-first — `support` `(Ly,)` bool. This is the exact log-probability of the take a
    Gumbel-perturbed top-k realised (`kool2019gumbeltopk`'s equivalence), so a trainer can score
    a stored rollout from stored features with no re-sampling. Differentiable in `scores`.
    """
    s = scores.masked_fill(~support, float("-inf"))
    total = torch.tensor(0.0, dtype=scores.dtype, device=scores.device)
    alive = s.clone()
    for pos in order.tolist():
        logz = torch.logsumexp(alive, dim=0)
        total = total + alive[pos] - logz
        alive = alive.clone()
        alive[pos] = float("-inf")
    return total


@dataclass
class RecordingPolicy:
    """The rollout wrapper: a `DenoisePolicy` that records what a trainer needs and nothing more.

    Per step it stores the features, the support (where the shipped ranking was finite — the set
    the sampler lets any policy act on), and the scores it returned. The realised ORDER is not
    known here — the sampler applies the quota — so `close(sampled)` reconstructs it after the
    trajectory from `resolved_at` plus the stored scores: within one step's take, the sampler's
    top-k took positions in descending perturbed-score order, which is exactly the sequence
    Plackett–Luce assigns probability to.

    `stochastic=True` adds Gumbel(0,1) noise from `generator` — sampling the take WOR from the
    PL distribution over the stored scores. `False` is the greedy policy (evaluation draws).
    """

    policy: CnnPolicy
    stochastic: bool = True
    generator: torch.Generator | None = None
    steps: list[RolloutStepRaw] = field(default_factory=list)

    def rank(self, obs: PolicyObs) -> Tensor:
        with torch.no_grad():
            feats = self.policy.features(obs)
            scores = self.policy.scores_from_features(feats)
            support = torch.isfinite(obs.rank) & obs.masked
            perturbed = scores
            if self.stochastic:
                u = torch.rand(scores.shape, generator=self.generator,
                               device=scores.device).clamp_(1e-9, 1 - 1e-9)
                perturbed = scores - torch.log(-torch.log(u))
            self.steps.append(RolloutStepRaw(step=obs.step, features=feats,
                                             support=support, perturbed=perturbed))
        return perturbed


@dataclass(frozen=True)
class RolloutStepRaw:
    """One recorded step, before the trajectory closes: what `rank()` saw and returned."""

    step: int
    features: Tensor    # (B, C, Ly)
    support: Tensor     # (B, Ly) bool
    perturbed: Tensor   # (B, Ly) — the scores the sampler ranked on (noise included)

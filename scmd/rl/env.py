"""The denoising environment: rollouts through the REAL sampler, parity as a measured property.

THE ENV IS THE SAMPLER, NOT A RE-IMPLEMENTATION OF IT
─────────────────────────────────────────────────────
`plan/P12-rl/caveats.md` §4: two implementations of the reverse process drift (`pure.py` vs the HF
tokenizer is the standing precedent), so this module never re-writes the loop. A rollout is
`ConfidenceSampler(cfg, policy=…).sample(model, batch)` — the exact object every committed figure
came from — with a `RecordingPolicy` plugged into the seam `sample.py` declares. `env_parity` is
the gate's producer-shape: the fixed `ConfidencePolicy` through the hook against no policy at all,
compared id-for-id.

WHAT A ROLLOUT RETAINS
──────────────────────
Per step: the features `(B, C, Ly)`, the support, and the realised pick order (reconstructed from
`Sampled.resolved_at` + the recorded perturbed scores after the trajectory closes). Never the
logits — caveat §5. A trainer recomputes scores from the stored features WITH grad and evaluates
the Plackett–Luce log-probability of the realised order; nothing about the trajectory needs the
model again.

REMASK IS A SEGMENT BOUNDARY
────────────────────────────
`remask(y, positions)` re-opens resolved positions to `<mask>` and the next `rollout(…,
y_init=…)` continues the trajectory — the same composition `scmd.model.repair` uses. The shipped
loop stays absorbing WITHIN a segment; the action space widens BETWEEN segments, where every
invariant is re-established by construction.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import torch
from torch import Tensor

from scmd.model.sample import ConfidenceSampler, Sampled, SamplerConfig
from scmd.rl.policy import CnnPolicy, ConfidencePolicy, RecordingPolicy


@dataclass(frozen=True)
class RolloutStep:
    """One closed step: what the policy saw, where it could act, and what was realised."""

    step: int
    features: Tensor            # (B, C, Ly) float32 — the stored observable
    support: Tensor             # (B, Ly) bool — where the shipped ranking was finite
    #: per example: the positions taken at this step, best-first by the perturbed score the
    #: sampler ranked on — the sequence `plackett_luce_logprob` scores.
    order: tuple[Tensor, ...]


@dataclass(frozen=True)
class RolloutBuffer:
    """A closed trajectory's training record: steps plus the sizes a loss needs."""

    steps: tuple[RolloutStep, ...]

    @property
    def n_steps(self) -> int:
        return len(self.steps)

    def taken_per_step(self, example: int) -> list[int]:
        return [int(s.order[example].numel()) for s in self.steps]


@dataclass(frozen=True)
class Rollout:
    """One draw: the sampler's own result plus the policy-side record (`None` for a fixed policy
    or an unrecorded evaluation draw)."""

    sampled: Sampled
    buffer: RolloutBuffer | None


class DenoiseEnv:
    """Rollouts, parity, and the remask segment boundary — P12's environment object.

    Holds nothing heavy: a `SamplerConfig` (the anchor settings; a policy is refused beside
    `conf_threshold` by the sampler itself) and the ids it needs to re-open positions. The model
    and batch arrive per call, because the env must not become a second place a model lives.
    """

    def __init__(self, cfg: SamplerConfig | None = None) -> None:
        self.cfg = cfg or SamplerConfig()

    # ── rollouts ─────────────────────────────────────────────────────────────────────────────────
    def rollout(self, model: Any, batch: Mapping[str, Any], policy: CnnPolicy, *,
                n_draws: int = 1, stochastic: bool = True,
                generator: torch.Generator | None = None,
                policy_generator: torch.Generator | None = None,
                y_init: Tensor | None = None, trace: bool = False) -> list[Rollout]:
        """`n_draws` trajectories through the real sampler, each with its own closed buffer.

        `generator` seeds the token draws (temperature), `policy_generator` the Gumbel noise on
        the take order — two generators because the two sources of stochasticity answer different
        questions (a screen may want the same token draws under two policies).
        """
        out: list[Rollout] = []
        for _ in range(n_draws):
            rec = RecordingPolicy(policy, stochastic=stochastic, generator=policy_generator)
            sampled = ConfidenceSampler(self.cfg, policy=rec).sample(
                model, batch, y_init=y_init, generator=generator, trace=trace)
            out.append(Rollout(sampled=sampled, buffer=_close(rec, sampled)))
        return out

    # ── the remask action, at its segment boundary ───────────────────────────────────────────────
    def remask(self, y: Tensor, positions: Tensor) -> Tensor:
        """Re-open `positions` (bool `(B, Ly)`) to `<mask>` for a continuation segment.

        Returns a new tensor — the caller's `y` is a trajectory record and records are not edited.
        """
        return torch.where(positions, torch.full_like(y, self.cfg.mask_id), y)


def _close(rec: RecordingPolicy, sampled: Sampled) -> RolloutBuffer:
    """Reconstruct each step's realised pick order from `resolved_at` + the recorded scores.

    Within one step the sampler's `_topk_mask` took the top-quota by the perturbed score, so the
    take, ordered by that score descending, IS the sequential pick sequence Plackett–Luce assigns
    probability to. `resolved_at == step` recovers the take; the recorded `perturbed` orders it.

    `& raw.support` is load-bearing, not defensive: the post-loop fill stamps `resolved_at` with
    the FINAL step's index, and a filled position (R10-excluded at every step, so `-inf` in the
    ranking) was never the policy's to order — scoring it would hand `plackett_luce_logprob` a
    pick outside its own support and return `-inf` for a trajectory the policy executed exactly.
    """
    steps: list[RolloutStep] = []
    b = sampled.batch
    for raw in rec.steps:
        took = (sampled.resolved_at == raw.step) & raw.support     # (B, Ly) bool
        order: list[Tensor] = []
        for i in range(b):
            idx = took[i].nonzero(as_tuple=True)[0]
            if idx.numel():
                key = raw.perturbed[i, idx]
                idx = idx[key.argsort(descending=True)]
            order.append(idx)
        steps.append(RolloutStep(step=raw.step, features=raw.features,
                                 support=raw.support, order=tuple(order)))
    return RolloutBuffer(steps=tuple(steps))


def env_parity(model: Any, batch: Mapping[str, Any], cfg: SamplerConfig | None = None, *,
               seed: int = 0) -> float:
    """The fraction of examples whose trajectory is IDENTICAL with and without the policy hook —
    `[S23].rl.env_parity_frac`'s core, and the DDPD fixed-planner identity as arithmetic.

    Identical means `y`, `resolved_at` and `steps_taken` all equal, per example. Token draws are
    seeded identically on both sides; the fixed policy adds no noise, so any difference is a
    wiring defect in the hook or the observation — exactly what the gate exists to catch.
    """
    cfg = cfg or SamplerConfig()
    base = ConfidenceSampler(cfg).sample(
        model, batch, generator=torch.Generator().manual_seed(seed))
    hooked = ConfidenceSampler(cfg, policy=ConfidencePolicy()).sample(
        model, batch, generator=torch.Generator().manual_seed(seed))
    same_y = (base.y == hooked.y).all(dim=1)
    same_at = (base.resolved_at == hooked.resolved_at).all(dim=1)
    same = same_y & same_at & (base.steps_taken == hooked.steps_taken)
    return float(same.float().mean())

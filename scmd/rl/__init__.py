"""M9 — the RL/GFN denoising-policy module. P12's code, behind the seam M3 declares.

WHAT THIS MODULE IS
───────────────────
The 2026-08-11 executive decision's priority 2: the denoising strategy becomes trainable against
Lean's verifiable reward. Environment spec, the maintainer's verbatim: **observable =
logits/probabilities; action = token to demask/remask**. `scmd.model.sample` declares the seam
(`PolicyObs`, `DenoisePolicy`) so the sampler can type it without importing this module; M9
implements it. `liu2025ddpd` names the mechanism: masked diffusion is the FIXED-PLANNER special
case of a planner/denoiser factorisation — `ConfidencePolicy` here IS that fixed planner, and
`[S23].env_parity_frac_min = 1.0` is the identity as a gate.

WHAT THIS MODULE MUST NOT OWN (plan/P12-rl/objective.md)
────────────────────────────────────────────────────────
  * Sampler knobs — `SamplerConfig` and its semantics stay in `scmd.model.sample`; named
    experiment combinations stay in `scmd.eval.variants`. This module adds a POLICY, never a knob.
  * Lean — nothing here spawns `lake`/`lean`/`repl`. Rewards arrive through an injected
    callable one render away from `scmd.eval.harness`'s `VerifyFn` (the REPL-owning caller
    composes it — `scmd/eval/agreement.py`), or from `tools/measure/verify_pool.py` output read
    as data. `test_rl_env.py::test_scmd_rl_never_imports_scmd_lean` asserts the import direction
    over every file here, function bodies included.
  * Anything a gate reads, until `[S23]`/`[S24]` emit their own reports.

THE TWO ACTIONS, AND WHERE EACH LIVES
─────────────────────────────────────
DEMASK is the in-loop action: the policy re-orders the take within the shipped ranking's support
(`sample.py`'s hook), so R10, the unrankable fallback, the absorbing property and termination are
enforced by the sampler whatever the policy outputs. REMASK is a BETWEEN-SEGMENTS action:
`DenoiseEnv.remask` re-opens resolved positions and the next segment continues via `y_init` —
exactly the composition `scmd.model.repair` already uses. In-loop remasking would change the
process class the shipped loop's invariants are stated for, and is a later, pre-registered change
if S24's measured delta argues for it.
"""

from scmd.rl.env import DenoiseEnv, Rollout, RolloutBuffer, RolloutStep, env_parity
from scmd.rl.gfn import tb_loss, uniform_backward_logprob
from scmd.rl.grpo import group_advantages, grpo_loss, trajectory_logprob
from scmd.rl.policy import (
    CnnPolicy,
    ConfidencePolicy,
    RecordingPolicy,
    plackett_luce_logprob,
)
from scmd.rl.reward import VerifyReward, binary_reward, oracle_agreement
from scmd.rl.train import Group, PolicyTrainer, StepStats, TrainConfig

__all__ = [
    "CnnPolicy",
    "ConfidencePolicy",
    "DenoiseEnv",
    "Group",
    "PolicyTrainer",
    "StepStats",
    "TrainConfig",
    "RecordingPolicy",
    "Rollout",
    "RolloutBuffer",
    "RolloutStep",
    "VerifyReward",
    "binary_reward",
    "env_parity",
    "grpo_loss",
    "group_advantages",
    "oracle_agreement",
    "plackett_luce_logprob",
    "tb_loss",
    "trajectory_logprob",
    "uniform_backward_logprob",
]

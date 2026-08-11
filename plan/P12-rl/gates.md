# P12 — gates (digest)

**`config/gates.toml` is authoritative; this is a digest.** `[S23]`/`[S24]` + thresholds.

## S23 — the module

| | |
|---|---|
| module | `M9` (`scmd.rl` — new; `MODULE_NAMES` and the commit-msg hook gained it with the block) |
| required tiers | `unit`, `cpu` |
| required measurements | `rl.env_parity_frac`, `rl.reward_oracle_agreement` |

| gated row | bound | meaning |
|---|---|---|
| `env_parity_frac_min` | 1.0 | fixed-policy env trace == `ConfidenceSampler` trace, id-for-id, over the committed sampler fixtures, both schedule domains — the DDPD fixed-planner identity as a test |
| `reward_oracle_agreement_min` | 1.0 | reward adapter verdict == S3 verifier verdict over the 200-target gold-oracle fixture |

Report-only: `policy_param_count`, `policy_forward_ms` — the baseline's shape is a starting
point, not a gate.

**What a firing means.** Parity < 1.0: the env is measuring a different process than the shipped
sampler — every downstream figure would be about the wrong sampler; fix the env, never the
fixture. Agreement < 1.0: the reward disagrees with the oracle on proofs the oracle scores
1.000000 — the policy would train against verifier bugs; fix the adapter.

## S24 — the smoke finetune

| | |
|---|---|
| module | `runs` |
| required tiers | `all` |
| required measurements | `rl.policy_pass32_delta_pp`, `run.rl_wall_hours` |

**`do_not_proceed_if`:** S23 not green (its two gated rows are the instruments); or the
frozen-model constraint violated — this stage finetunes the POLICY ONLY, on the
`s17-pilot40m-scmd` terminal checkpoint at step 263,800.

**The protocol is pre-registered in `[S24.thresholds]`** — 200 pinned targets
(`smoke_targets = 200`, the stageA set), verified pass@32 before vs after,
`verify_workers = 8`, reward = the binary verified verdict, anchor sampler settings — and the
delta row carries **no success bar deliberately**: the measured delta with its CI is the
deliverable, whichever sign. What would void the row is a protocol change after seeing it; the
pre-registration exists in the block that predates the module.

**Why the order of evaluation is a gate property here too:** parity before reward before
finetune. A finetune on an unverified env is GPU spent training against an artifact — the same
reasoning that put R1 first in the retired gate.

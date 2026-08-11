# S23 · M9 (rl) — RL/GFN denoising-policy module — env, policy, two trainers, verifiable reward

**Status: green** · evidence_id `7b73a47504148a72` · git `e11d53214efa` (parent of the commit carrying this report)

Plan item: RL/GFN denoising-policy module — env, policy, two trainers, verifiable reward

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 2525 | 0 | 6 | 0 | 74.7 |
| cpu | 201 | 0 | 0 | 0 | 36.1 |
| **total** | **2726** | **0** | 6 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu']` (declared `['unit', 'cpu']`)
- python 3.13.14 · Linux-7.0.0-29-generic-x86_64-with-glibc2.43
- pytest -q · 114.0s
- cpu: 14 fixture(s) hashed

### Known gaps (xfail-strict)

- `tests/unit/test_corpus_sources.py::test_a_quote_char_literal_desyncs_the_lexer` → GAP-M1-007
- `tests/unit/test_data_splits.py::test_a_duplicate_names_twin_in_a_held_out_file_must_not_train` → GAP-M2-013
- `tests/unit/test_lean_corpus.py::test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused` → GAP-M1-005
- `tests/unit/test_lean_verify.py::test_a_where_clause_field_head_is_not_a_term_reference` → GAP-M1-006
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` → GAP-M3-005

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu/tier-not-selected: 11
- gpu24/tier-not-selected: 6
- lean/tier-not-selected: 127
- measure/tier-not-selected: 25

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `rl.env_parity_frac` | 1.0 | 1.0 | >= | MIN over the 6 committed battery cases (tests/fixtures/rl_parity_battery.json, sha fe39aed24b04c1e2) [node1]: schedule domains ['block', 'eligible'] × substrates ['cascade', 'scmd'] (the R10 pad-cascade adversary, and a real tiny seed-0 Scmd at temperature, where an unshared draw generator would let parity pass on luck). Each case compares one trajectory drawn through the policy hook under the fixed ConfidencePolicy against one with no hook, id-for-id on y, resolved_at and steps_taken, draws seeded identically on both sides — the DDPD fixed-planner identity (liu2025ddpd Remark 3.2) as arithmetic. Worst case: cascade-block-t0 at 1.000000. The min and not the mean, so one broken domain cannot hide behind five working ones; a break here means the observation or the hook is mis-wired, and the fix is the env, never the fixture (plan/P12-rl/caveats.md §4) | pass |
| `rl.reward_oracle_agreement` | 1.0 | 1.0 | >= | 324/324 cases agree [node1]: the M9 adapter (scmd.rl.reward.VerifyReward over an INJECTED render_candidate -> lean_verifier composition — M9 spawned nothing) against the oracle's expected verdict, in each target's true prefix environment. 200 gold proofs from the committed 200-target fixture, expect verified (S15's repaired 1.000000 set; 200 verified live), plus 124 ids-level corrupted companions, expect not (0 verified live — must be 0): the corruption appends `exact scmd_absurd_nonsense_xyz_not_a_lemma` AS TOKEN IDS, because a sampled proof is wrong at the ids level, and it is byte-identical to S15's source-level negative arm on tactic proofs. 76 term-mode proofs are excluded from the corrupted arm only (the term corruption wraps the proof rather than appending, which no ids suffix can express) and are named in the detail. 8 pooled REPL workers (8, not 16 — the S15 cliff), sessions retired per target, 0 failed jobs, 34.4s. Below 1.0 the policy would train against verifier bugs rather than against Lean, which is why this is a do_not_proceed_if and not a threshold with a tolerance | pass |
| `rl.policy_param_count` | 2529 | — | report-only | CnnPolicy at its defaults — two Conv1d layers over the block axis with a stride-1 MaxPool between them, 15 feature channels (8 top-log-probs + 7 per-position scalars), one score per position. The 2026-08-11 decision's 'shallow CNN on logits with max-pooling', priced; report-only because the baseline's shape is a starting point, not a gate | pass |
| `rl.policy_forward_ms` | 12.06 | — | report-only | mean of 20 calls to CnnPolicy.rank on a synthetic PolicyObs at the SHIPPED geometry (B=1, Ly=384, V+K=16448), cpu [node1] — includes obs_features' log_softmax over the full vocabulary width, the dominant term a toy-width figure would hide. A CPU wall-clock: the operational overhead beside the model forward is a GPU question and belongs to S24 on node1 | pass |

## Do not proceed if

> `env_parity_frac_min` is not met — the environment's fixed confidence-policy must reproduce
> `ConfidenceSampler`'s trajectory EXACTLY (the DDPD fixed-planner identity: the shipped sampler is
> the fixed-planner special case of the planner/denoiser factorisation, so an env that cannot
> reproduce it is measuring a different process, and every figure it produces is about the wrong
> sampler); or `reward_oracle_agreement_min` is not met — a reward adapter that disagrees with S3's
> gold oracle on proofs the oracle scores 1.000 is a reward that trains the policy against the
> verifier's bugs rather than against Lean.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.

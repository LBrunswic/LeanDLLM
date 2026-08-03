# S10 · M3 (model) — Objectives, noise schedule, sampler, repair loop

**Status: green** · evidence_id `76cc4ac9e416d7a0` · git `2f8b12210465` (parent of the commit carrying this report)

Plan item: Objectives, noise schedule, sampler, repair loop

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 1677 | 0 | 0 | 0 | 38.8 |
| cpu | 193 | 0 | 0 | 0 | 33.5 |
| lean | 123 | 0 | 2 | 0 | 815.8 |
| gpu | 10 | 0 | 1 | 0 | 71.8 |
| **total** | **2003** | **0** | 3 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'gpu', 'lean']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'gpu']` (declared `['unit', 'cpu', 'gpu', 'lean']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 1001.7s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.54s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 150.7 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 13 fixture(s) hashed

### Known gaps (xfail-strict)

- `tests/integration/test_int_eval_oracle.py::test_the_gold_proof_oracle_is_one_through_the_pointer_path` → GAP-M7-001
- `tests/integration/test_int_eval_oracle.py::test_a_localising_verifier_reports_a_position_inside_the_candidate` → GAP-M7-003
- `tests/unit/test_model_scmd.py::test_bf16_joint_argmax_agreement_at_the_shipped_tier[main]` → GAP-M3-003

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu24/tier-not-selected: 6
- measure/tier-not-selected: 24

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `obj.nelbo_rel_err` | 0.001041 | 0.02 | <= | the `1/t` estimator against the closed form `Σ c_i` over 100,000 draws of `(t, mask)` [node1]: estimate 88.608555 against 88.700874, stderr 0.167443 (0.00189 of the closed form). Run through the SHIPPED `MdlmObjective.terms`, which calls `noise.corrupt`, so the check covers the weight and the forward process TOGETHER — the hand-written weight check cannot see whether they agree. The identity holds for any distribution over `t` because the `t` in the weight cancels the `t` in the masking probability, which is MDLM's whole reduction. The stderr ratio is reported because a pass on a sample too small to fail is not a pass | pass |
| `noise.tactic_atomic_frac` | 1.0 | 1.0 | >= | worst over 12 draws at `p_tac = 1.0`, 64 spans [node1]: every span masked in full or kept intact. §6 quotes `leang2026pythagoras` — 'a whole tactic is therefore either masked in full or kept intact; partial masking inside a tactic does not occur'. The WORST draw is reported, not the mean: a partial mask is a per-draw event and a mean would let one violating draw hide under eleven clean ones. Every row flagged tactic-masked: True | pass |
| `sample.overfit_loss` | 0.003633 | 0.05 | <= | eight examples to memorisation over 400 CPU steps [node1], reported as a running mean at the END of the budget rather than at the moment it first crossed — stopping early makes the figure a measurement of the stopping rule. Reached the bar at step 169; reconstruction 8 of 8 exact through the sampler. Both halves at once, because a loss that fell without the proofs decoding back is a loss that fell on a different problem. `[S10]`'s `do_not_proceed_if`: if one batch does not overfit, the loss is not wired up and every later number is noise | pass |
| `repair.locality_exact` | 1.0 | 1.0 | >= | exactly the enclosing span re-masked and everything else bitwise unchanged, over 8 rounds on 8 examples [node1] (1.0000 verified), deepest round 1 against a cap of 4. A fraction of ROUNDS and not of examples: an example that needed no repair contributes no round, so a loop that never fired would report 1.0 having re-masked nothing. The verifier is injected — `scmd.model` never imports `scmd.lean` | pass |

## Open gaps

- **GAP-M3-002** (medium) blocks ['S9'] — `perm_rel_err_fp32_max = 1e-5` no longer has the ~20x margin it was pre-registered with, and how close it sits depends on the CARD. On this laptop's RTX 4090 Laptop the worst over 200 permutations x seeds {0,1,2} is 1.081e-5 at the pilot tier — outside. On node1's desktop 4090 the same code measures 8.547e-6 pilot and 9.507e-6 main — inside, and that is the host the gate is taken on. The split says where the error is: vocab half 2.0e-6, pointer half 1.08e-5. fp64 is 2.5e-14 on both hosts, so §5.1's structural claim is intact and this is arithmetic conditioning, not a coupling between slots.
- **GAP-M3-003** (medium) blocks ['S9'] — `bf16_argmax_agree_min = 1.0` holds at the pilot tier and FAILS at the main tier on BOTH hosts: 0.994401 on the laptop, 0.995469 on node1, over 200 permutations x seeds {0,1,2}. Every disagreement is inside the bf16 noise floor at an UNTRAINED init — the worst top1-top2 gap at a disagreeing position is 0.03125 against an absolute logit deviation of 0.156, and agreement counting exact ties as agreement is 0.99681. S9 is RED on this row.

## Gaps closed at this stage

- **GAP-M3-001** (high) — The inherited M3 skeleton pooled premises with `xp.mean(1)` over all `K_MAX` slots including `<pad>`, and passed `kpm=None` at every one of its four attention call sites. At K=8 that is 56 of 64 pointer keys made of the padding embedding, competing for probability mass against 8 real premises — so `K ~ U{8, 16, 32, 64}` was not a curriculum over BASE sizes but a curriculum over how much padding to ignore.
  - closed by: —
- **GAP-M3-004** (low) — The four throughput/VRAM rows were UNMEASURED at the laptop: the `gpu24` tier refuses a card under 23.5 GB. Taken on node1 2026-08-03 and re-pinned as the DEVIATION `plan/P4-model/gates.md` pre-registers: pilot 341.916 ms/step and 21.946 GB at batch 32, main 221.936 ms/step and 13.509 GB at batch 8, all at Lp = 80 against pins taken at Lp = 32.
  - closed by: —

## Do not proceed if

> The overfit-one-batch test does not converge (`overfit_loss_max`) — the loss is then not wired up
> and every later number is noise; or tactic-granular masking is not all-or-nothing per span
> (`tactic_atomic_frac`; §6 quotes Pythagoras-Prover: "a whole tactic is therefore either masked in
> full or kept intact").

## Tier budget violations

- lean: 815.8s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.

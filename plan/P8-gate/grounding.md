# P8 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §9 | the entire comparison protocol: matched baseline, five ablations, three splits, the pass@k estimator, and the caveat that the baseline is fixed-order AR. **Amended at S7b/S17**: ablation-pair inversion, the paraphrase pair, the deployment scope note. |
| §5.1 | why SCMD's shuffle number is a near-tautology and the AR arm's is the informative one |
| §2.3, §7.2 | **C2**'s repetition argument, which the 100-epoch matched schedule assumes |
| §10 | **R1** (condition 1), **R2** (distractor quality, read off premise precision), **R4** (the gate itself), R8/R9/R10 (caught at S16) |
| §11 P3 | the eval budget the full campaign fits inside |

## External references — the ones that shape the criteria

| key | binds | local |
|---|---|---|
| `du2026a3` | **challenges C1/C2 and R4's framing.** AR models rival diffusion at any-order generation — so a fixed-order AR baseline is the weaker of two available tests, and the report must say so. | [notes](../../references/notes/du2026a3.md) · [pdf](../../references/pdf/2601.13228.pdf) |
| `xue2025anyorder` | **R4** — the AR/MDM comparison is *architecturally confounded* unless the arms are matched exactly. This is why `ScmdConfig.causal` is the only structural difference. | [notes](../../references/notes/xue2025anyorder.md) · [pdf](../../references/pdf/2506.19935.pdf) |
| `chen2024premiseorder` | condition 4's informative half — **over 30%** lost to premise permutation alone on models that read premises as a prompt | [notes](../../references/notes/chen2024premiseorder.md) · [pdf](../../references/pdf/2402.08939.pdf) |
| `muennighoff2023scaling` | **C2**, R_D\* — and the reason the AR arm's **best-epoch** checkpoint is reported beside epoch 100 (AR saturation near 4 epochs) | [notes](../../references/notes/muennighoff2023scaling.md) · [pdf](../../references/pdf/2305.16264.pdf) |
| `prabhudesai2025diffusion` | **C2**'s core result, §2.3, §7.2 | [notes](../../references/notes/prabhudesai2025diffusion.md) · [pdf](../../references/pdf/2507.15857.pdf) |
| `ye2025beyond` | **C1** — the any-order advantage the gate tests for | [notes](../../references/notes/ye2025beyond.md) · [pdf](../../references/pdf/2410.14157.pdf) |
| `leang2026pythagoras` | **its own context-matched control puts the AR-vs-diffusion gap at 11.4 points, not the 23 its prose quotes** — the calibration for what a plausible gap looks like | [notes](../../references/notes/leang2026pythagoras.md) · [pdf](../../references/pdf/2606.12594.pdf) |
| `chen2021codex` | the pass@k estimator | [notes](../../references/notes/chen2021codex.md) · [pdf](../../references/pdf/2107.03374.pdf) |
| `pannatier2024sigmagpt` | §9's **optional any-order AR arm** — the answer to `du2026a3` if budget appears | [notes](../../references/notes/pannatier2024sigmagpt.md) · [pdf](../../references/pdf/2404.09562.pdf) |
| `qu2021rocketqa` | the `retrieval-hard` false-negative sampling that lands at S16, keyed | [notes](../../references/notes/qu2021rocketqa.md) · [pdf](../../references/pdf/2010.08191.pdf) |
| `meng2009relevance`, `robertson2009bm25` | the `k1`/`b` re-decision that lands at S16 | [mepo](../../references/notes/meng2009relevance.md) · [bm25](../../references/notes/robertson2009bm25.md) |
| `xu2026dataconstrained` | **caveat 12 — the verdict inverts on weight decay.** At 257M: wd 0.1 → dLLM 3.60 / AR 3.88; tuned → AR 3.42 / dLLM 3.48 | [notes](../../references/notes/xu2026dataconstrained.md) · [pdf](../../references/pdf/2606.06888.pdf) |
| `gao2025whatmakes`, `kim2026infinitecompute` | caveat 12 — wd 0.1 "fails to prevent overfitting"; optimal wd 0.8–3.2 and optimal epochs 8–16 | [gao](../../references/notes/gao2025whatmakes.md) · [kim](../../references/notes/kim2026infinitecompute.md) |
| `wang2025adamwwd`, `lingle2024mutransfer`, `yang2022mutransfer` | caveat 12 — `torch.optim.AdamW` decays wd with the LR schedule and breaks LR transfer; regularisation HPs are **not** μTransferable | [wang](../../references/notes/wang2025adamwwd.md) · [lingle](../../references/notes/lingle2024mutransfer.md) · [yang](../../references/notes/yang2022mutransfer.md) |
| `miller2024errorbars`, `card2020power` | **caveat 13 — the gate's missing power calculation.** ~500–1,000 targets for a 5 pp gap at 80% power; McNemar's power lives in the discordant cell | [miller](../../references/notes/miller2024errorbars.md) · [card](../../references/notes/card2020power.md) |
| `mollersen2025multiplicity` | caveat 13 — multiplicity across the five §9 ablations read off one run | [notes](../../references/notes/mollersen2025multiplicity.md) · [pdf](../../references/pdf/2303.07272.pdf) |
| `wang2026blockwise` | caveat 13 — 4M–134M from scratch, 8 seeds, "frequent optimization failures" → ≥3 seeds per arm | [notes](../../references/notes/wang2026blockwise.md) · [pdf](../../references/pdf/2604.24832.pdf) |
| `ni2025superdata`, `ni2025quokka` | **caveat 14 — the crossover is a curve.** Crossover arrives later for smaller models; the data-constrained fit puts SCMD's optimum near 62M params / ~297 epochs | [superdata](../../references/notes/ni2025superdata.md) · [quokka](../../references/notes/ni2025quokka.md) |
| `zhao2026stilltransfer`, `lourie2025unreliable`, `feng2025theoreticalmdm` | **caveat 15 — loss does not license pass@1.** 2–3% loss / 6–16 downstream points; 39% of 46 tasks; steps linear in length | [zhao](../../references/notes/zhao2026stilltransfer.md) · [lourie](../../references/notes/lourie2025unreliable.md) · [feng](../../references/notes/feng2025theoreticalmdm.md) |
| `olausson2026twotemperatures` | caveat 15 — confidence ordering maximises pass@1 and flattens pass@k, so the sampler is not neutral between R4 and C3 | [notes](../../references/notes/olausson2026twotemperatures.md) · [pdf](../../references/pdf/2604.09921.pdf) |
| `zhang2025redllm` | caveat 12 — parameter-matching and compute-matching invert the encoder-decoder verdict independently of the objective | [notes](../../references/notes/zhang2025redllm.md) · [pdf](../../references/pdf/2510.26622.pdf) |

## Two audit items that bear directly on how the gate is read

From `references/DISCREPANCIES.md`, "Unsourced risks" — logged, not applied, and both belong in
this phase's report:

- **`C_crit` is a validation-loss crossover while R4's gate is pass@1.** The compute-optimality
  argument and the gate measure different things.
- **C2's repetition tolerance was fitted on natural language, not Lean.**

Neither invalidates the gate. Both change what a PASS licenses you to conclude, which is exactly the
kind of thing a gate report is for.

## Deferred decisions that land here, keyed

| decision | from | protocol |
|---|---|---|
| BM25 `k1`/`b` against verified pass@1 | GAP-M2-002, S7 | re-decide at S16; **escalate to S17 and say so** if the smoke cannot separate the grid |
| `retrieval-hard` false-negative rate | `qu2021rocketqa`, S7 | sample **per `k1`**; instrument is the surviving battery; **sample, do not filter** |

## Gap ledger

No gaps open against this phase. It inherits every open gap's consequences, which is why P7's oracle
must be 1.000 first.

## Re-derivation

```bash
ssh node1 'cd ~/LeanDLLM && SCMD_TIERS=all make test'
python tools/scoreboard.py emit --module gate --stage S17
ssh -N -L 8787:127.0.0.1:8787 node1     # compare.html is the gate's presentation
```

Runs are annotated tags `run/<run_id>`. A **dirty tree is refused for gate runs** — every checkpoint
and run row carries `git_sha` and `git_dirty`, and §9's matched-comparison argument rests on that
tie.

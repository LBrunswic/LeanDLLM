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

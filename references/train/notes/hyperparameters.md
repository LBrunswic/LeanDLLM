# THE REGISTER — every shipped hyperparameter, and what this corpus has ever measured about it

**Consumer:** `tools/sweep.py`'s `BATCHES` · `configs/*.toml` · `[S9.thresholds]` · R4's
`MATCHED_FIELDS` · `plan/P10-tuning/objective.md`'s axis grouping.

The sibling of `references/gpu/notes/optimizations.md`. That file scores every proposed SPEEDUP on
four axes of which three are not speed; this one scores every shipped HYPERPARAMETER on five axes of
which **only the first is its value**.

| # | axis | why it is not the value |
|---|---|---|
| 1 | value, and where in `configs/` it lives | — |
| 2 | provenance | literature / copied from a sibling recipe / never chosen |
| 3 | μTransferable? | `yang2022mutransfer` Table 1: **regularisation is not**, so what the pilot settles cannot be carried to main |
| 4 | can R4 vary it per arm? | `MATCHED_FIELDS` forbids most — a correct sweep result can be **unusable** |
| 5 | what this corpus has measured | for almost every row: **nothing** |

## The register

| hyperparameter | value | provenance | μT? | per-arm? | measured here |
|---|---|---|---|---|---|
| optimizer | AdamW fused | field default | — | no | — |
| β₁ | 0.9 | unchallenged everywhere | yes | no | — |
| **β₂** | **0.95** | **INCONSISTENT with warmup by 50×** (`ma2021warmup`) | yes | no | **nothing.** Unreachable from any config until 2026-08-09 |
| ε | 1e-8 | unexamined | yes | no | — |
| **weight decay** | **0.1, both arms** | **CONTRADICTED** — `xu2026dataconstrained` measures R4's verdict *inverting* when tuned per arm | **no** | **no** | nothing |
| wd coupling | torch-coupled | inconsistent: anneals with the cosine | no | no | — |
| **peak LR** | **3e-4 (spec 6e-4)** | contested; 2–10× low per `li2025steplaw` | yes | no | **S16's smoke — and it ran under a truncated cosine** (GAP-RUNS-013) |
| **schedule** | **cosine → 3e-5** | **CONTRADICTED** — the dominated rung (`bergsma2025d2z`) | — | no | nothing |
| warmup | 2,000 | inconsistent with β₂ | — | no | one sweep batch, unresolved and truncated |
| **EMA decay** | **0.999** | contested — ~16× short at batch 64 | no | no | nothing |
| **dropout (decoder)** | **0.0** (spec 0.1) | **had no implementation at all until 2026-08-09** | **no** | **no** | nothing |
| `p_tac` | 0.0 (spec 0.5) | **UNTESTED, and no support anywhere** | — | no | nothing |
| epochs | 100 | contradicted (~3× under the diffusion optimum) | — | matched | **now measured** — see [learning-curves](learning-curves.md) |
| `t` sampling | i.i.d. U(0.001,0.999) | contradicted — "Pareto-worst unbiased sampler" | — | no | nothing |
| positions | learned absolute | contradicted — worst-of-six at 125M | — | no | nothing |
| depth / width | 4+6, d 512, h 8 | **never chosen by evidence** | — | matched | nothing |
| sampler T | 0.7 | a pre-registered protocol constant | — | matched | never swept in either direction |
| seed | 0, one per arm | inconsistent — §8/§9 name no training seed | — | matched | no noise floor exists |

## The two facts the table is for

**Fourteen of `A-provenance.tex`'s 42 rows are contradicted, inconsistent or untested**, and column 5
is empty almost everywhere: **no hyperparameter in this project has ever been chosen by a search on
this corpus.** `tools/sweep.py`'s docstring says the same thing about architecture.

**Column 4 is the one people forget.** An axis R4 cannot vary per arm is one where a correct sweep
result still cannot be adopted without a pre-registration change — that is a different problem from
not knowing the answer, and weight decay and dropout are both in it.


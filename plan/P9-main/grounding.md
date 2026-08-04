# P9 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §1.1 | the 43.0% LeanHammer line and its framing |
| §2.3 | the compute-optimal arithmetic behind the 150M tier |
| §5.4 | ms/step, epochs/day, VRAM — re-pinned at P4 (2026-08-03) and again on 2026-08-04 for the adopted stack. **This phase's headline is 4.52 days** (6.19 unoptimised); 2.39 days was this tier's `Lp = 32` figure and is now pilot-40M's |
| §7.2 | the data-ceiling argument, which the 160,654-example corpus moved |
| §9 | the full campaign protocol and the **two qualifications** on the 43.0% line |
| §11 | the programme phases; this is the last one the plan covers |

## External references

| key | binds | local |
|---|---|---|
| `zhu2025premise` | the **43.0%** calibration line — an upper bound, kernel-level premises | [notes](../../references/notes/zhu2025premise.md) · [pdf](../../references/pdf/2506.07477.pdf) |
| `hoffmann2022chinchilla` | §2.3's optimal-N arithmetic for the 150M tier | [notes](../../references/notes/hoffmann2022chinchilla.md) · [pdf](../../references/pdf/2203.15556.pdf) |
| `prabhudesai2025diffusion` | **C2** — the repetition tolerance the 100-epoch schedule assumes; `C_crit ≈ 2.12×10^1.956 · U^2.174` | [notes](../../references/notes/prabhudesai2025diffusion.md) · [pdf](../../references/pdf/2507.15857.pdf) |
| `muennighoff2023scaling` | **C2** — R_D\* 513/32 | [notes](../../references/notes/muennighoff2023scaling.md) · [pdf](../../references/pdf/2305.16264.pdf) |
| `ren2025deepseekproverv2` | §9's scale context — what the number means beside a frontier system | [notes](../../references/notes/ren2025deepseekproverv2.md) · [pdf](../../references/pdf/2504.21801.pdf) |
| `chen2021codex` | the pass@k estimator | [notes](../../references/notes/chen2021codex.md) · [pdf](../../references/pdf/2107.03374.pdf) |

**Citation hygiene, restated because this is the report people will read:** never alter a figure
marked **[m]** — those are this repo's own measurements and are not externally verifiable. **[d]**
marks derived quantities; show the derivation. Cite by bib key inline and add a row to Appendix B.
New external claims need a note file with a **verbatim quote**, not a paraphrase.

## Lean knowledge base

| note | why it matters here |
|---|---|
| [sufficiency-source-vs-kernel](../../references/lean/notes/sufficiency-source-vs-kernel.md) | **R7** — the measured source-vs-kernel gap that makes the 43.0% comparison a comparison of different things |
| [ambient-reach](../../references/lean/notes/ambient-reach.md) | **R3** — 97,393 simp lemmas free through one admissible token |

`references/lean/OPEN.md` **L-7** specifies the corpus-scale version of the R7 measurement and says
it belongs to *a stage's evidence chain, not to a documentation pass*. This is that stage.

## Beyond the plan

§11's **P5 saturation generator** (`wu2021int`) is outside these nineteen stages. It is the answer
to C2's data ceiling if the main run lands and the corpus is the binding constraint.

| key | binds | local |
|---|---|---|
| `wu2021int` | §11 P5 — the saturation generator | [notes](../../references/notes/wu2021int.md) · [pdf](../../references/pdf/2007.02924.pdf) |
| `wu2025alchemy` | §11 P5 — 110k → 6M by keeping provable mutants; the same operation the withdrawn near-miss tier ran with the opposite filter | [notes](../../references/notes/wu2025alchemy.md) · [pdf](../../references/pdf/2410.15748.pdf) |
| `kapur2024syntaxtrees`, `shao2026constrained` | scale-up directions: typed denoising, constraints in the loop | [kapur](../../references/notes/kapur2024syntaxtrees.md) · [shao](../../references/notes/shao2026constrained.md) |
| `wu2025fastdllmv2`, `gong2025diffullama` | **R11** — cheap AR→diffusion adaptation, the standing challenge to building from scratch | [wu](../../references/notes/wu2025fastdllmv2.md) · [gong](../../references/notes/gong2025diffullama.md) |

## Gap ledger

No gaps open against this phase. It inherits the consequences of every open gap, and the preflight
chain in `objective.md` is what surfaces them.

## Re-derivation

```bash
ssh node1 'cd ~/LeanDLLM && SCMD_TIERS=all make test'
python tools/scoreboard.py emit --module runs --stage S18
python tools/scoreboard.py verify reports/
python -m scmd.report.cli freeze --run <run_id>
```

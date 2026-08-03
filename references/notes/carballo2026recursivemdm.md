# carballo2026recursivemdm — Recursive Scaling in Masked Diffusion Models (R-MDM)

Alba Carballo-Castro, Julianna Piskorz, Paulius Rauba, Mihaela van der Schaar, Pascal Frossard
arXiv:2606.18022 · fetched 2026-08-03 · `pdf/2606.18022.pdf`

## Substantiates
- **whitepaper §5.2 — parameters vs depth inside a masked diffusion model**, on *structured
  combinatorial* tasks (Sudoku, Countdown) rather than web text. The independent replication of
  `lee2026loopmdm`, by a different group, with a different loop schedule and different tasks.
- **§8.1 / §5.4 — the denoising step budget.** It is the only source that measures recursion and
  step count as *substitutable* axes, which is the trade SCMD's 32/64-step grid sits on.
- **C1** — the task family (globally coupled constraint satisfaction) is the closest published
  proxy for "selection and arrangement over a finite presented set".

## Verified quotes

> "Scaling MDMs is conventionally achieved by increasing the parameter count or the number of
> denoising steps." — Abstract

> "Recursion enables iterative refinement of the output through parameter reuse, increasing
> effective model depth without increasing parameter count." — Abstract

> "a model with L recursive iterations often matches the performance of non-recursive baselines with
> roughly L" — Abstract

> "recursive refinement can partially substitute for additional denoising steps, allowing recursive
> models to reach the same generation quality with fewer forward passes at inference time."
> — Abstract

> "Recent works in MDMs have mostly followed the same recipe, scaling by increasing the depth and
> width of the underlying transformers" — §1

> "a 6-layer model looped 5 times (10.6M parameters) matches the performance of a 30-layer
> single-pass model" — §1, Our results

> "on Sudoku at the same number of denoising steps, while outperforming it in low-step regimes."
> — §1, Our results

> "a looped model reaches a 95% valid puzzle rate in only 15 total forward passes (T=5, Ls=3),
> whereas a comparable single-pass model requires 40 denoising steps, corresponding to a 2.7"
> — §1, Our results

> "on structured tasks, R-MDMs match single-pass models with up to 5" — §1, Impact

> "In Sudoku 9" — §4.2.1

> "recursive models are especially stronger in low-compute regimes (small T), and they remain
> competitive or better as T increases, indicating that recursion improves final accuracy." — §4.2.1

> "in Countdown-3 at T=10, L=3 already reaches 92.4" — §4.2.1

## Caveats
- **Sudoku 9×9 / 25×25 and Countdown, not language.** These are synthetic constraint-satisfaction
  tasks with a fixed canvas and a verifiable answer — structurally close to SCMD's regime, and very
  far from it in vocabulary, length and the existence of a natural-language prior. No Lean, no code,
  no perplexity on text.
- **10.6M–53.1M parameters.** The models are at or below `pilot-40M`. That is a strength for
  transfer of *shape* and a weakness for anything about absolute capability.
- **Decoder-only denoising transformers**, with task-specific 2-D positional encodings for Sudoku.
  SCMD is an encoder-decoder with a block-diagonal premise memory.
- **Recursion trades inference compute for parameters, and SCMD's constraint is wall clock.** A
  `(K ⊗ L)` model at `L = 5` runs its block five times *per denoising step*; at `T = 32` that is
  160 block applications per sample. The RQ2 result (recursion partially substitutes for steps,
  2.7× fewer forward passes) is what makes the trade potentially net-positive, and it is the part
  that most needs re-measuring at SCMD's shape.
- **Iso-parameter comparisons are not iso-FLOP**, and the paper says so: the recursive model "incurs
  higher inference-time cost per denoising step (by a factor of L)". The iso-FLOP arm exists but the
  headline is the iso-parameter one.

## What it settles for SCMD
**Second independent confirmation, on different tasks and by a different group, that depth inside a
masked diffusion model is real and buyable without parameters** — and the first that says it also
buys back *denoising steps*.

The two results to carry into P4:
1. **6 layers × 5 loops (10.6M) ≈ 30 layers single-pass (53.1M) at equal step count.** A 5× parameter
   saving on Sudoku. Read against `takase2021sharing` (61M cycled ≈ 149M deep, AR NMT) and
   `lee2026loopmdm` (14-layer looped > 21-layer at matched per-step FLOPs, masked diffusion at
   `d = 512`), three papers in three settings agree that SCMD's depth should be bought by repetition
   rather than by parameters.
2. **Recursion and denoising steps are partial substitutes.** 15 total forward passes at `T = 5,
   L_s = 3` reached what 40 single-pass denoising steps reached. If that holds at SCMD's shape it
   changes §8.1's step-count decision and §5.4's sampling cost together — and it is the first
   published lever that makes the 32-vs-64-step choice something other than a pure quality/latency
   trade.

**The caution that goes with it:** these are combinatorial puzzles with total constraint coupling,
which is the regime C1 claims Lean proving resembles. If C1 is right, this paper transfers well; if
C1 is wrong, it is the least transferable entry in Tier G.1. That makes it a useful *diagnostic* as
much as a recipe — a recursion ablation on the pilot is a cheap partial test of C1 itself.

# everett2024exponents — Scaling Exponents Across Parameterizations and Optimizers

Katie Everett, Lechao Xiao, Mitchell Wortsman, Alexander A. Alemi, Roman Novak, Peter J. Liu,
Izzeddin Gur, Jascha Sohl-Dickstein, Leslie Pack Kaelbling, Jaehoon Lee, Jeffrey Pennington
(Google DeepMind · MIT)
ICML 2024 · arXiv:2407.05872 · fetched 2026-08-03 · `pdf/2407.05872.pdf`

## Substantiates
- **whitepaper §8.1 `eps 1e-8`** — the one §8.1 line the library flags as asserted rather than
  defended. `choi2019comparisons` (held) says epsilon needs tuning; this paper says *why*, gives the
  failure mode a name (**epsilon underflow**), predicts which models hit it, measures it over tens of
  thousands of runs, and proposes three mitigations including removing the hyperparameter entirely.
- **whitepaper §8.1 `peak LR 6e-4 / 3e-4`, and §5.2's init** — per-layer learning-rate exponents and
  constants, and the finding that hyperparameter transfer is not exclusive to µP.

## Verified quotes

The contribution, in the abstract:

> "we demonstrate that an overlooked aspect of parameterization, the epsilon parameter in Adam, must
> be scaled correctly to avoid gradient underflow and propose Adam-atan2, a new numerically stable,
> scale-invariant version of Adam that eliminates the epsilon hyperparameter entirely." — Abstract

> "all parameterizations, not just maximal update parameterization (muP), can achieve hyperparameter
> transfer; moreover, our novel per-layer learning rate prescription for standard parameterization
> outperforms muP." — Abstract

The mechanism, stated precisely:

> "the epsilon parameter prevents Adam from being perfectly scale-invariant in that multiplying the
> gradients by a constant would not alter the resulting update." — §4.3

> "if the gradient scale drops below the size of epsilon then epsilon dominates the gradients instead
> of acting as a negligible additive constant." — §4.3

> "in theory, for any constant value of epsilon there exists a sufficiently large model that will
> encounter this scenario." — §4.3

It is not hypothetical — and the citation is to a source the library already holds:

> "Wortsman et al. (2023) observes that gradient norms in standard parameterization models decrease
> with model size and approach 1e-8 for 1.2B parameter models, suggesting this epsilon underflow is
> relevant in practice. As a mitigation, they propose using a smaller constant value for epsilon and
> show that decreasing epsilon from 1e-8 to 1e-15 improves the loss in a 4.6B parameter model." — §4.3

> "More recently, Choi et al. (2019) shows that epsilon is a hyperparameter that requires tuning." — §4.3

The measurement and its scope:

> "running tens of thousands of experiments in a Transformer language model across all combinations
> of the three optimizers, four parameterizations, learning rate sweeps with a granularity of" — §4

> "We see significant performance improvements from three strategies to mitigate epsilon underflow,
> including our proposal Adam-atan2 that eliminates epsilon entirely. After addressing epsilon
> underflow, parameterizations that are theoretically equivalent give very similar performance,
> illustrating that finite precision plays a practical role in the study of parameterization." — §1

The per-layer prescription's honest status:

> "This approach has not been empirically validated and adds significant implementation complexity,
> but should ensure that epsilon and the gradients scale in tandem across width." — §4.3

## Caveats
- **NanoDO decoder-only AR transformers on C4**, learned absolute positions, pre-LN, GeLU, widths up
  to 26.8B parameters. Single pass, cross-entropy, no masked objective, no diffusion, no
  encoder–decoder.
- **The predicted underflow is driven by *model width*.** Their theory says gradient scale falls with
  width at a parameterization-dependent exponent, and mean-field (`1/n^1.5`) hits it first. SCMD is
  47M/145M in **standard** parameterization at `d = 512/768` — far below the widths where their
  measurements show the effect. **On width alone, SCMD is not at risk.**
- The per-layer epsilon prescription is explicitly unvalidated by the authors; the validated
  mitigations are "use a much smaller constant" and "use Adam-atan2".
- Adam-atan2 changes the update rule's *shape*, not just a constant, so adopting it in one arm of R4
  and not the other would be an unmatched comparison.

## What it settles for SCMD
**It defends `eps 1e-8` on the axis the paper measures, and identifies a different axis on which SCMD
is exposed that the paper does not measure.**

The defence: epsilon underflow is a *width* phenomenon, gradient norms approach 1e-8 around 1.2B
parameters, and SCMD is an order of magnitude smaller with a much narrower `d_model`. So `eps = 1e-8`
is not the thing that will break the pilot, and this closes `choi2019comparisons`' open flag in the
narrow sense: the line is now defended rather than assumed.

The exposure the paper does not cover, and which P4 should record rather than resolve: **SCMD's
gradient scale varies within a run for a reason no AR model has — the `1/t` NELBO weight.** Epsilon
underflow is a statement about the gradient scale falling *below* a fixed constant; SCMD's weight is
unbounded as `t → 0.001` and small as `t → 1`, so its per-step gradient scale spans orders of
magnitude *by design*, driven by a random variable. Two consequences:

1. **The relevant statistic is not the mean gradient norm but its distribution stratified by `t`.**
   The same logged series `kumar2025zclip` and `defazio2024linear` want serves this too — bucket it
   by `t` and check the low-`t` and high-`t` tails against 1e-8 rather than checking a global mean.
   If the high-`t` (lightly-masked, small-weight) bucket approaches 1e-8, epsilon is silently
   changing the update for those steps, and the symptom would be indistinguishable from the model
   simply learning less from low-corruption examples — which is a hypothesis `ye2024dinoiser` (held)
   already puts on the table for a different reason.
2. **This is a genuine gap.** No source in the library measures epsilon's interaction with a
   `t`-dependent loss weight. It is cheap to instrument and expensive to discover late, which makes
   it a supervisor assertion rather than an experiment: **log `min` gradient norm by `t`-bucket and
   assert it stays ≥ 100× `eps`.**

The per-layer learning-rate result is a separate, larger finding and is **agent A's surface**
(§5.2 architecture and init); cross-referenced here because it is the same paper, not duplicated.

# roulet2024steppingedge — Stepping on the Edge: Curvature Aware Learning Rate Tuners

Vincent Roulet, Atish Agarwala, Jean-Bastien Grill, Grzegorz Swirszcz, Mathieu Blondel,
Fabian Pedregosa (Google DeepMind)
arXiv:2407.06183 · fetched 2026-09-18 · `pdf/2407.06183.pdf`

*(Added 2026-09-18, Tier N — P17 round-2. **A closure, not a discovery**: `doc/p16-literature.md`
§3 already cites this paper as the sole support for "D5 is a ceiling, never a setting", and it had
no bib key, no note and no archived PDF. It is now in the library with its quotes checked.)*

## Substantiates

- **`doc/p16-literature.md` §3's rule that D5 (the curvature-derived learning rate) is a CEILING and
  never a setting.** That instruction rests entirely on this paper, whose central finding is that
  classical curvature-aware tuners win the one-step loss reduction and lose in the long run against a
  well-chosen constant, because greedy tuning breaks the sharpness stabilisation.
- **It is the standing objection to the maintainer's dynamic-LR goal**, stated in
  `doc/p17-langevin-eos-literature.md` §4: a controller that reads local curvature and sets eta from
  it is precisely the family this paper measures as underperforming. The paper's own constructive
  answer — prioritise long-term curvature stabilisation over instantaneous progress — is the design
  constraint any SCMD controller inherits, and it is a stronger statement than "be careful".
- **Its mini-batch caveat is directly about SCMD's regime.** It reports that stochasticity introduces
  confounding effects that explain the previous success of some tuners at appropriate batch sizes —
  i.e. a tuner validated at one batch size is not validated at another, and SCMD's batch of 64 is
  small by every standard in this literature.
- Its CDAT behaving like a prefixed warm-up schedule in the full-batch regime is an independent
  arrival at `kalra2024warmup`'s (Tier K) account of what warmup is for.

## Verified quotes

> "Curvature information – particularly, the largest eigenvalue of the loss Hessian, known as the
> sharpness – often forms the basis for learning rate tuners." — Abstract

> "We find that classical learning rate tuners may yield greater one-step loss reduction, yet they
> ultimately underperform in the long term when compared to constant learning rates in the full batch
> regime. These models break the stabilization of the sharpness" — Abstract

> "In the mini batch regime, we observe that stochasticity introduces confounding effects that
> explain the previous success of some learning rate tuners at appropriate batch sizes." — Abstract

> "Our findings highlight the critical role of understanding the joint dynamics of the learning rate
> and curvature, beyond greedy minimization, to diagnose failures and design effective adaptive
> learning rate tuners." — Abstract

## Caveats

- **The headline negative result is stated FOR THE FULL BATCH REGIME**, and the paper is explicit
  that the mini-batch picture is confounded. SCMD trains mini-batch at 64, so the "tuners lose" claim
  does not transfer as stated — what transfers is the mechanism (greedy tuning breaks sharpness
  stabilisation) and the warning that a tuner's success is batch-size-specific.
- **Preprint (July 2024), not a refereed venue as of this note.**
- Deep-learning objectives here are vision-scale; nothing at SCMD's architecture, objective or epoch
  count. Its curvature quantity is the full-batch sharpness, which `andreyev2024eoss` (Tier L) says
  is not what mini-batch training regulates.

Quotes re-derive with: `pdftotext -q references/pdf/2407.06183.pdf - | grep -n '<phrase>'`.

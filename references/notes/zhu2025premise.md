# zhu2025premise — Premise Selection for a Lean Hammer

Thomas Zhu, Joshua Clune, Jeremy Avigad, Albert Qiaochu Jiang, Sean Welleck
arXiv:2506.07477 · fetched 2026-07-29 · `pdf/2506.07477.pdf`

## Substantiates
- **whitepaper §1.1 and §9** — the 43.0% "number to beat".
- **§9 external calibration** — and the caveat that it is not like-for-like.

## Verified quotes
> "LEANHAMMER proves a significant proportion of test theorems, with 33.3% proved by the large
> model in the cumul setting, and 37.3% when accumulated over model sizes. We also test giving
> ground-truth premises (those that appear in the human-written proof) to LEANHAMMER, which
> serves as a theoretical best-case scenario of how LEANHAMMER would perform if the models
> achieved 100% recall, and this proves 43.0% of the theorems. Compared to previous work,
> LEANHAMMER approaches this limit in the settings considered." — §5

(Corrected 2026-08-02: the first transcription elided *"serves as a theoretical best-case scenario
of how LEANHAMMER would perform if the models"* without marking it, which turned a hypothetical
into an assertion that LeanHammer achieved 100% recall. The caveat below always said the right
thing; the quote did not.)

Table footnote: > "*Performance upper bound, excluding errors."

> "the entire proof, so the definitions of ground-truth premises are different (Section 3.2.2)." — §6

## Caveats
- **43.0% is an upper bound, not a competitor's score.** It is what LeanHammer achieves when
  *handed* the ground-truth premises at 100% recall. LeanHammer's own realised result is 33.3%
  (large model, cumulative) / 37.3% (accumulated over model sizes). The whitepaper's framing of
  43.0% as "the number to beat" is the right *comparison* — it is the same sufficiency assumption
  SCMD makes — but it should not read as a rival system's headline.
- The paper explicitly warns its own comparison to ReProver is confounded: ReProver's ground-truth
  premises are the premises of the **next tactic**, while LeanPremise's are those needed to finish
  the **entire proof**. Any SCMD-vs-ReProver comparison inherits this.
- Ground truth here is drawn from the compiled **proof term** (kernel-level), e.g.
  `exists_exists_and_eq_and` implicitly invoked — i.e. definition **(b)** in whitepaper §3.1, not
  the source-level definition **(a)** SCMD adopts. So 43.0% is measured under a *different*
  premise-set construction than SCMD's. This is a sharper version of the whitepaper's own caveat.

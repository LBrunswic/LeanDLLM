# xue2025anyorder — Any-Order GPT as Masked Diffusion Model: Decoupling Formulation and Architecture

Shuchen Xue, Tianyu Xie, Tianyang Hu, Zijin Feng, Jiacheng Sun, Kenji Kawaguchi, Zhenguo Li, Zhi-Ming Ma
arXiv:2506.19935 · fetched 2026-08-01 · `pdf/2506.19935.pdf`

## Substantiates
- **whitepaper §9 — the matched AR baseline, and R4.** This is the paper that says *why* SCMD's
  baseline design is the right one, and it arrived after the design. §9 specifies "an autoregressive
  decoder on the *same* premise encoder, same parameter count, same data, same wall-clock"; the plan
  makes `ScmdConfig.causal` the only structural difference between the two arms, with
  `assert scmd.n_params() == ar.n_params()`. This paper's whole contribution is that comparisons not
  built that way are confounded.
- **§10 R4** — sharpens what the gate must report. A pass@1 gap between a diffusion arm and an AR arm
  is only evidence about *paradigm* if architecture is held fixed.

## Verified quotes
> "difference: AR models are often decoder-only, while MDMs have largely been
> encoder-only. This practice of changing both the modeling paradigm and architecture
> simultaneously makes direct comparisons unfair, as it's hard to distinguish" — abstract

The sentence completes as the effect being attributable to the paradigm or to "the architectural
shift". Figure 1's own label for the conventional comparison is a single word:

> "Unfair!"

> "This research evaluates MDMs within a decoder-only framework to: (1) equitably compare MDM (as
> Any-Order AR, or AO-AR) and standard AR paradigms." — abstract

> "often overlooked: the former typically operates within a causal attention, decoder-only setting,
> whereas the latter commonly employs full attention within an encoder-only setup." — §1

> "within a decoder-only framework, a deliberate choice to enable a more equitable comparison" — §1

**What this licenses SCMD to claim, and what it does not.** SCMD holds architecture fixed in the
strong sense — one encoder, one decoder, one parameter count, one flag — so its comparison is not the
one this paper calls unfair. What the paper does *not* license is the inverse inference: R4 winning
would still be a result about *this* architecture at *this* scale on *this* task, not about paradigms
in general. The framing to adopt in §9 is that `causal` is the control, and to say so.

## Caveats
- **It also reframes MDM as Any-Order AR, which is the `du2026a3` argument arriving by a second
  route.** If MDM *is* AO-AR under a decoder-only architecture, then "diffusion vs autoregression"
  is partly a distinction about training objective and decoding order rather than about model class,
  and C1's framing ("the regime where discrete diffusion decisively beats autoregression") is doing
  less work than it appears. Read alongside `du2026a3`; the two together are the strongest standing
  challenge to the project's framing, and neither is answered by winning R4 against a fixed-order
  baseline.
- **The AO-AR objective is critiqued, not endorsed.** The paper reports that averaging over all
  orders is not obviously the right objective. SCMD does not use AO-AR, so this bears on the
  *interpretation* of a diffusion win rather than on the implementation.
- **Not in §10's risk table** as a risk in its own right — it is a constraint on how R4 is reported.

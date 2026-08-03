# haviv2022nopos — Transformer Language Models without Positional Encodings Still Learn Positional Information

Adi Haviv, Ori Ram, Ofir Press, Peter Izsak, Omer Levy
Findings of EMNLP 2022 · arXiv:2203.16634 · fetched 2026-08-03 · `pdf/2203.16634.pdf`

## Substantiates
- **whitepaper §5.1 / §8.1** — SCMD's *learned absolute positional embeddings* in **both** stacks,
  where both stacks are **bidirectional**. This paper is the one that settles whether NoPE is even
  admissible for SCMD (it is not) *and* quantifies what learned-absolute costs against the
  alternatives at SCMD's parameter scale.
- **R8** — the encoding choice is one of the few free levers on a from-scratch 47M model.

## Verified quotes

> "To test our hypothesis, we run similar experiments for masked language models (MLM) (Devlin et
> al., 2019), which use order-invariant attention (since no causal mask is applied). Indeed,
> bidirectional models fail to converge when position information is absent, substantiating our
> hypothesis." — §1

> "We show that the success of NoPos models is unique to causal language models." — §1,
> *contributions*

**This closes the NoPE question for SCMD outright.** Every "you can drop positional encoding"
result in the literature (`kazemnejad2023nope` included) is a result about *causal* transformers,
and it holds because the causal mask itself leaks position — a token can count its predecessors.
SCMD has **no causal mask anywhere**: bidirectional encoder, bidirectional decoder. NoPE is not an
option, and the section of the literature that recommends it does not apply. Worth recording
explicitly so nobody re-opens it at P4.

> "Validation set perplexity on the Pile, as a function of positional encoding method and model
> size. All models operate on sequences of 1024 tokens. Smaller models benefit from fixed,
> non-parametric positional encodings (Sinusoidal and ALiBi), but these performance gaps diminish
> as the models scale up." — Table 2 caption

Table 2, Pile validation perplexity at 1,024 tokens:

| | 125M | 350M | 760M | 1.3B |
|---|---|---|---|---|
| NoPos | 22.15 | 16.87 | 14.29 | 13.10 |
| **Learned** | **22.04** | **16.84** | **14.21** | **13.05** |
| Sinusoidal | 21.49 | 16.58 | 14.04 | 12.93 |
| ALiBi | 19.94 | 15.66 | 13.53 | 12.51 |

**This is a direct, in-distribution challenge to SCMD's spec, and the gap is largest exactly at
SCMD's scale.** At 125M — between pilot-40M (47M) and main-150M (144.8M) — *learned absolute is the
worst encoding that still converges*: Sinusoidal is **0.55 ppl (2.5%)** better and ALiBi is
**2.10 ppl (9.5%)** better. By 1.3B the ALiBi advantage has shrunk to 0.54 ppl (4.1%). The
project's plan is a from-scratch run at the small end of that table, i.e. the regime where the paper
says the choice matters *most*, and it has picked the losing option. Note also §5's own noise floor:

> "with 5 different seeds can result in gaps of up to 0.9 perplexity" — footnote 2

so the 0.11 ppl NoPos–Learned gap at 125M is inside seed noise, but the 2.10 ppl ALiBi–Learned gap
is not.

> "In this experiment, the gaps between NoPos, Learned, and Sinusoidal remain almost constant, while
> the benefit of using ALiBi increases as sequences become longer." — §4

Measured over lengths {256, 512, 1024, 2048}. SCMD's sequences are 80 / 128 / 384 — the *short* end,
where ALiBi's margin is smallest. So the honest read is: at 47M and length ≤384 the expected gain
from switching is somewhere between 0.5 and 2 ppl-equivalent, not the full 2.10.

## Caveats
- **Every model here is a causal decoder-only LM measured by perplexity.** The transfer to SCMD's
  bidirectional masked-diffusion NELBO is an assumption, not a result. In particular ALiBi's linear
  distance bias is *defined* on the causal direction; using it bidirectionally requires a symmetric
  variant that this paper never trained. **T5-style learned relative bias (`raffel2020t5`, not in
  this library) is the bidirectionally-native member of the family** and is what SCMD would actually
  have to adopt — this note is evidence that *some* relative scheme beats learned-absolute at
  small scale, not that ALiBi specifically does in SCMD's setting.
- **1,024-token sequences over the Pile/WikiText-103.** SCMD's premise slots are 80 tokens, the
  target 128, the proof 384. Relative-vs-absolute differences shrink with sequence length, so treat
  the 125M column as an upper bound.
- **The bidirectional non-convergence claim is stated, not tabulated.** §1 reports it as the outcome
  of a confirmatory MLM experiment; there is no table of MLM perplexities in the paper. It is
  strong enough to rule NoPE out for SCMD, but if anyone wants the magnitude they must re-run it.
- **This says nothing about *cross-item* position.** SCMD's deliberate absence of cross-premise
  position is a permutation-invariance decision, not an encoding decision; see
  `wang2025blockattention` for the only measurement of what a positionless block costs.

# clark2020electra — ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators

Kevin Clark, Minh-Thang Luong, Quoc V. Le, Christopher D. Manning
Stanford University / Google Brain · ICLR 2020 · arXiv:2003.10555 · fetched 2026-08-03 · `pdf/2003.10555.pdf`

## Substantiates
- **whitepaper §6 — the "plausible-but-wrong replacement instead of `MASK`" arm**, which agent D's
  `chen2026augmentation` (held) recommends on data-repetition grounds and which `austin2021d3pm`
  (held) makes available as a uniform-transition forward process. ELECTRA is the paper that isolated
  that variable from every other variable in 2020, at 14M–335M, from scratch. **The isolated effect
  is +0.2 GLUE.**
- **whitepaper §6 / §8.1 — the fraction of positions the loss is defined over**, which is the
  arithmetic behind the `t ~ U(0.001, 0.999)` floor (finding (b) of the second Tier G.3 pass) seen
  from an entirely independent direction.

## Verified quotes
> "we propose a more sample-efficient pre-training task called replaced token detection. Instead of
> masking the input, our approach corrupts it by replacing some tokens with plausible alternatives
> sampled from a small generator network." — Abstract

> "Thorough experiments demonstrate this new pre-training task is more efficient than MLM because the
> task is defined over all input tokens rather than just the small subset that was masked out."
> — Abstract

> "these masked language modeling (MLM) approaches incur a substantial compute cost because the
> network only learns from 15% of the tokens per example" — §1

> "The gains are particularly strong for small models; for example, we train a model on one GPU for
> 4 days that outperforms GPT (trained using 30x more compute) on the GLUE natural language
> understanding benchmark." — Abstract

**Table 5 — the decomposition, BERT-Base geometry, 500k steps, identical data and compute.** These
are "stepping stones" constructed so that each row changes one thing:

| model | what it changes | GLUE |
|---|---|---|
| **ELECTRA** | plausible replacement + discriminative loss over **all** positions | **85.0** |
| All-Tokens MLM | plausible replacement + generative loss over **all** positions | 84.3 |
| Replace MLM | plausible replacement + generative loss over the **masked subset** | 82.4 |
| ELECTRA 15% | plausible replacement + discriminative loss over the **masked subset** | 82.4 |
| BERT | `[MASK]` + generative loss over the masked subset | 82.2 |

> "ELECTRA 15%: This model is identical to ELECTRA except the discriminator loss only comes from the
> 15% of the tokens that were masked out of the input." — §3.2

> "Replace MLM: This objective is the same as masked language modeling except instead of replacing
> masked-out tokens with " … " they are replaced with tokens from a generator model. This objective
> tests to what extent ELECTRA's gains come from solving the discrepancy of exposing the model to "
> … " tokens during pre-training but not fine-tuning." — §3.2

> "First, we find that ELECTRA is greatly benefiting from having a loss defined over all input tokens
> rather than just a subset: ELECTRA 15% performs much worse than ELECTRA. Secondly, we find that
> BERT performance is being slightly harmed from the pre-train fine-tune mismatch from " … " tokens,
> as Replace MLM slightly outperforms BERT." — §3.2

One incidental finding that lands on R9:

> "We found it improved results to train this model with an explicit copy mechanism that outputs a
> copy probability D for each token using a sigmoid layer." — §3.2

That is a pointer-generator gate (`see2017pointergen`, `merity2017pointersentinel`, both held) built
into a **bidirectional masked LM** — the only instance of that combination the library has, and it
was needed for exactly the reason SCMD needs one: without it, the model trivially learns to emit
from the vocabulary at masked positions and copy elsewhere.

## Caveats
- **ELECTRA is a discriminative pre-training objective. It cannot generate.** The transferable
  content for SCMD is the *decomposition* (Table 5), not the method: SCMD needs a generative
  denoiser, so the ELECTRA and ELECTRA-15% rows are not options. The two rows that map onto SCMD's
  design space are **Replace MLM** (corrupt with a plausible token, predict the original at those
  positions — the D3PM-uniform analogue) and **BERT** (`[MASK]`, absorbing — SCMD's current forward
  process). The measured difference between them is **82.4 vs 82.2**.
- GLUE fine-tuning transfer at 110M on 2020-vintage data, English natural language, single-mask
  corruption at a **fixed 15% rate**. A diffusion objective trains across all rates, so the
  "15% of tokens" framing does not translate arithmetically — but SCMD's *expected* supervised
  fraction under `t ~ U(0.001, 0.999)` is 50%, and its *modal low-`t`* supervised fraction is near
  zero, so the mechanism applies at the low-`t` end with force.
- GLUE variance is not reported per cell; the paper's own ablations elsewhere note run-to-run spread
  on GLUE of a few tenths, which is the size of the Replace-MLM-vs-BERT effect. **Treat +0.2 as
  indistinguishable from zero, not as a small positive.**

## What it settles for SCMD
1. **The "corrupt with a plausible-but-wrong token instead of masking" arm is not worth an ablation
   on its own.** Isolated at 110M from scratch with everything else held fixed, it buys **+0.2
   GLUE** — inside the noise. `chen2026augmentation`'s Finding 2 (held, agent D's) argues for it on
   *repetition* grounds, which is a different and untested mechanism at 100 epochs, and
   `liu2025ddpd` shows that under a diffusion objective it also imports a second learning problem
   (detection). The recommendation to P4 is: **do not spend a pilot arm on uniform/plausible
   corruption; if the repetition argument is to be tested, test it as a `chen2026augmentation`-style
   augmentation, not as a forward-process change.**
2. **What the ELECTRA gain actually was is the thing SCMD's objective cannot have, and that is worth
   stating plainly in §6.** 2.6 of ELECTRA's 2.8 GLUE points come from defining the loss over **all**
   positions rather than the corrupted subset. A masked-diffusion NELBO is defined over masked
   positions by construction. So SCMD pays a known, measured sample-efficiency cost for using a
   diffusion objective at all — and the cost is *largest where the mask rate is lowest*.
3. **This is the third independent argument for raising the `t` floor** (with `ye2024dinoiser` and
   `jia2025stablemdm`, both held, and the Binomial arithmetic in the second pass's finding (b)).
   DINOISER's argument is that low-`t` training is trivial and stops the model consulting the
   source; `jia2025stablemdm`'s is gradient variance; ELECTRA's is that supervised-position count is
   the dominant lever on sample efficiency, measured. Three mechanisms, one direction. **At `t` near
   the floor SCMD supervises ~0.4 of 384 canvas positions and weights that position by 1000.** §8.1
   states the floor as though it were a division guard; it is a sample-efficiency decision and
   should be justified or moved at P4.

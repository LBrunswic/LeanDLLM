# reid2021subformer — Subformer: Exploring Weight Sharing for Parameter Efficiency in Generative Transformers

Machel Reid, Edison Marrese-Taylor, Yutaka Matsuo
Findings of EMNLP 2021 · arXiv:2101.00234 · fetched 2026-08-03 · `pdf/2101.00234.pdf`

## Substantiates
- **whitepaper §5.2/§5.3 — the counter-measurement to `lan2020albert`.** It runs the *same five*
  sharing strategies in a **generative encoder-decoder trained from scratch** and finds naive
  sharing catastrophic where ALBERT found it nearly free. This is the paper that tells SCMD which
  side of the split it is on, and why the question is not already answered.
- **§5.3 — embedding factorisation under a tied head.** Its SAFE component narrows the embedding
  while keeping the body wide, at 61M and 210M.

## Verified quotes

> "naive parameter sharing/tying approaches do not offer any advantages, hurting performance
> significantly (" — §2.2

> "when compared to the regular Transformer. However, our results also show that when combined
> properly, using Sandwich-style parameter sharing, we can attain a good balance of parameter
> reduction and performance." — §2.2

> "generative tasks such as machine translation require informative token-level representations for
> each input token to be accurately translated. In this context, we surmise that the success of
> Sandwich-style parameter sharing on this sequence-to-sequence task is a result of it being able to
> have the input and output layers (arguably, the most important layers) be trained independently,
> allowing them to learn different operations than the sandwich layers." — §2.2

> "we only share the middle or central layers" — §2.2

> "leaving layers 1 and L to have independent sets of parameters." — §2.2

### Table 2 — WMT14 En-De, five sharing strategies on the same 6+6 encoder-decoder

| strategy | #Params | BLEU |
|---|---|---|
| **All-Shared** (ALBERT-style, both sub-layers, every layer) | 24M | **14.3** |
| All-Shared, `d_model` = 768 | 41M | 22.0 |
| All-Shared (Independent FFN) | 27M | 22.4 |
| All-Shared (except last) | 31M | 23.2 |
| Every 2 layers shared | 38M | 27.2 |
| **Sandwich** (share only layers 2…L−1) | **38M** | **27.3** |
| Sandwich, L = 8 | 38M | **27.7** |
| Transformer-base (their reimplementation) | 61M | 27.7 |

Naive all-sharing costs **13.4 BLEU of 27.7 — roughly half the model's quality.** Leaving the first
and last layers unshared recovers all of it at 62% of the parameters. Table 4: `Sandwich-big` at
**122M matches Transformer-big at 210M (28.6 vs 28.6)**.

## Caveats
- **Autoregressive NMT/summarisation/LM, Transformer base and big, single pass.** Not masked
  diffusion. The contrast with `lan2020albert` is between a *generative* seq2seq objective and a
  *representation-learning* masked one; SCMD is generative with a bidirectional decoder and a
  denoising objective, so it is not cleanly on either side.
- **The all-shared collapse is partly a width confound**: at `d_model = 768` the same all-shared
  model recovers 14.3 → 22.0, i.e. more than half the gap is capacity, not sharing per se. The
  clean comparison is `All-Shared (except last)` 23.2 vs `Every 2 layers` 27.2 at 31M vs 38M.
- **Subformer bundles three changes** (sandwich sharing, a wider shared layer with projections, and
  SAFE embedding factorisation). Only Table 2 isolates the sharing strategy; the headline
  SUBFORMER rows do not.
- **SAFE is unavailable to SCMD as specified.** Narrowing the input embedding independently of the
  body requires untying the input and output shapes, which SCMD's tied joint `[vocab ; pointer]`
  softmax forbids — the pointer logits are dot products against `d_model`-wide encoder states.

## What it settles for SCMD
**Where you share matters far more than how much you share, and the endpoints of a stack must stay
independent.** Read beside `lan2020albert` and `takase2021sharing`, the three papers agree on a
policy and disagree only on magnitude:

- share *nothing* in the first and last layer of either stack (Subformer);
- share *attention* rather than FFN if forced to choose (ALBERT);
- prefer repeating an `M`-layer block to deepen than sharing one layer everywhere
  (`takase2021sharing`, and Subformer's `Every 2 layers` 27.2 vs `All-Shared` 14.3 says the same).

For P4 the actionable number is Table 4's: **122M with sandwich sharing = 210M without.** SCMD's
`main-150M` is in that band. If depth is what the encoder wants (`wang2019deeptransformer`,
`tay2022scale`) and parameters are what the 24 GB card constrains, sandwich sharing is the cheapest
way to buy the first without the second — and unlike `takase2021sharing`'s CYCLE, it has an explicit
mechanism for why the ends must stay free, which matters for a model whose last decoder layer feeds
a joint softmax over vocabulary *and* pointer.

**The open question stays open**: every one of these is single-pass. Under 100 epochs of a 31.6M-token
corpus, sharing is also a regulariser, and the sign of that term is unmeasured.

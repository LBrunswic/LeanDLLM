# mutisya2026attentionsinks — Attention Sinks in Massively Multilingual Neural Machine Translation: Discovery, Analysis, and Mitigation

Hillary Mutisya (Thiomi NLP), John Mugane (Harvard University)
arXiv preprint, 2 May 2026 · arXiv:2605.01229 (v1) · fetched 2026-08-03 · `pdf/2605.01229.pdf`

**Preprint, not peer-reviewed, v1, two authors, no venue.** It is in the library for one reason: it
is the only measurement found of attention-sink behaviour in **encoder–decoder cross-attention**,
which is the exact mechanism the G.2 second pass's F6 flagged as *"unmeasured anywhere"*. Read the
Caveats before using any number from it.

## Substantiates
- **whitepaper §5.1/§5.2 and F6's `<pad>` residual.** SCMD's decoder cross-attends over 5,248
  encoder positions, ~2,600 of them `<pad>`, at every one of `Ly = 384` canvas positions and every
  denoising step. `clark2019bertattention` measured the analogous effect in encoder self-attention;
  this measures it in cross-attention, in a 600M encoder–decoder, and puts a number on it.
- **§9 / R2 — reading premise selection off attention.** If SCMD ever reports "which slot the model
  attended to" as evidence, this paper is the warning about what an unfiltered aggregate means.

## Verified quotes

> "non-content tokens—dominated by the end-of-sequence token </s>, with additional contributions
> from language identifier tags and punctuation—capture between 83 and 91 percent of total
> cross-attention mass." — abstract

> "We term these concentrations attention sinks, extending prior findings on attention sink phenomena
> in large language models … to the cross-attention mechanism of multilingual NMT and identifying a
> distinct causal mechanism rooted in tokenization and vocabulary design rather than position-based
> bias." — abstract

> "This averaging is precisely what makes attention sinks damaging: sink tokens are present at every
> step and every sentence, so their inflated weights dominate any aggregate statistic." — §2.2

> "The </s> token alone absorbs 78–87% of all cross-attention mass. Content tokens receive only
> 9–17%." — Table 1 caption (1,000 sentences per language, summed across all layers, heads and
> decoder steps)

### The mechanism, and why it maps onto `<pad>` rather than onto position

> "First, structural ubiquity: </s> appears as the final source token in every sentence. The decoder
> learns to attend to it as a default "no-op" target whenever no content token is strongly
> relevant—a cross-attention analog of the initial-token sink documented by Xiao et al." — §3.4

> "because softmax attention must sum to one, the decoder distributes residual attention mass to
> tokens that are present in every sentence." — §3.4

> "In NLLB-200, the sinks are not positionally determined but are vocabulary-determined: the language
> tag token type itself consistently receives high attention, and punctuation tokens receive
> attention proportional to their frequency in the training corpus. This distinction has implications
> for mitigation: unlike the LLM case, the sinks can be cleanly identified and filtered by token
> identity without disrupting the model architecture." — §2.3

> "Non-content tokens—language identifier tags, punctuation, and special tokens—absorb 80–91% of
> cross-attention mass across eight languages spanning seven language families, three scripts, and
> both SVO and SOV word orders" — §8

### The consequence for anything read off raw attention

> "The filtered content tokens account for 30–35% of original attention mass" — §4.3

> "causing raw similarity metrics to underestimate content-level values by nearly half and masking
> genuine linguistic signal" — §8

## Caveats
- **Provenance is the weakest in the library's G tier.** arXiv v1, May 2026, no venue, two authors,
  one of whom cites their own unpublished dataset paper. Nothing here has been independently
  reproduced. The headline percentages are consistent across eight languages *within one model*,
  which is internal consistency, not external validation.
- **It is an interpretability/measurement artifact paper, not an architecture paper.** The
  "mitigation" is a post-hoc filter applied to stored attention matrices for *analysis*; no model is
  retrained and no architectural change is proposed or measured. It cannot say whether the sink
  costs quality.
- **One pretrained model** (NLLB-200 distilled, 600M), one task (translation), inference only. The
  encoder input is a natural-language sentence of a few dozen tokens with a language tag; SCMD's is
  64 Lean premise renderings under a block-diagonal mask.
- **`</s>` is not `<pad>`.** The paper's dominant sink is a *semantically meaningful boundary marker*
  the decoder needs; SCMD's `<pad>` marks nothing. The paper's own second factor — "tokens that are
  present in every sentence" — is what transfers, and by that criterion `<pad>` at ~50% of SCMD's
  encoder positions is a far larger candidate surface than `</s>` at one.
- Table 1 is reported as 78–87% for `</s>` and the abstract as 83–91% for all non-content tokens
  combined; the two are different aggregates and the paper is loose about which is quoted where
  (§8 says 80–91%). Use the ranges, not a point value.

## What it settles for SCMD

1. **F6's question now has a directional answer: yes, an encoder–decoder decoder does sink into
   content-free source positions, and the fraction is large.** The best available prior for SCMD is
   therefore *not* "the pad tail is probably ignored"; it is "the pad tail probably takes the
   majority of the cross-attention mass". That is not by itself a defect — see
   `kobayashi2020attention` and `clark2019bertattention`, which say a large weight with a small
   norm-weighted contribution is a healthy no-op — but it settles that **the instrument must be
   added rather than assumed away.**
2. **It sharpens the criterion for what becomes a sink, and SCMD's `<pad>` satisfies it maximally.**
   The paper's mechanism is structural ubiquity: present in every input, at every step, carrying no
   sentence-specific content. `<pad>` is present in ~50% of encoder positions in **every one of
   192,836 examples**, and the decoder sees it at every one of `Ly = 384` positions across every
   denoising step. There is no token in SCMD's vocabulary with a stronger claim to the role.
3. **It is a direct warning for §9's ablations, and this is the part that would change what SCMD
   reports.** §9 plans to read premise-selection behaviour off the model. If any of that is read off
   raw cross-attention, this paper's own headline is what happens: content mass drops from ~71% to
   ~37% of the measured similarity purely from unfiltered non-content tokens. **Any SCMD statistic
   computed over cross-attention must renormalise over content (non-`<pad>`) positions first, and the
   report should say it did.** This is a reporting rule, not an architecture change, and it costs
   nothing to adopt now.

# sinha2022curiousape — The Curious Case of Absolute Position Embeddings

Koustuv Sinha, Amirhossein Kazemnejad, Siva Reddy, Joelle Pineau, Dieuwke Hupkes, Adina Williams
Findings of EMNLP 2022 · arXiv:2210.12574 · fetched 2026-08-03 · `pdf/2210.12574.pdf`

## Substantiates
- **whitepaper §5.1** — the failure mode of learned absolute positional embeddings, and (more
  usefully for SCMD) the structural property that makes SCMD *immune* to it: every premise slot,
  the target and the proof each begin at position 0 of their own table, always, so no representation
  is ever asked to survive a position offset.
- **§5.2 / `Lp`** — a caution about what changes when `Lp` moves again: an APE table is trained on
  the *length distribution it saw*, and a from-scratch table has learned nothing about positions it
  rarely reached.

## Verified quotes

> "we observe that models trained with APE over-rely on positional information to the point that
> they breakdown when subjected to sentences with shifted position information. Specifically, when
> models are subjected to sentences starting from a non-zero position (excluding the effect of
> priming), they exhibit noticeably degraded performance on zero- to full-shot tasks, across a range
> of model families and model sizes." — abstract

> "During fine-tuning models suffer drastically on cross phase-shifted evaluation, suggesting
> position specific overfitting." — §1

> "Masked Language Models (MLMs) encode sentences in non-standard positions better than their
> autoregressive counterparts." — §1

**Three readings for SCMD, in decreasing order of confidence.**
1. *SCMD is structurally exempt from the headline failure.* Phase shift means "the same content at a
   different absolute offset". SCMD's independent per-statement encoding gives every premise the
   same offsets `0…79`; there is no cross-premise position (that is what makes the invariance
   structural). A premise in slot 3 and the same premise in slot 40 are byte-identical inputs to the
   encoder. This paper is therefore *supporting evidence for the current spec*, not a challenge to
   it: the design already avoids the pathology the paper documents.
2. *It is a warning about the proof decoder.* The decoder's 384 learned positions are the one place
   in SCMD where absolute offset is real. Every proof starts at position 0, so the high positions of
   that table are trained on the tail of the proof-length distribution only — S4 measured 0.69% of
   proofs above `Ly = 384` at ms16k, so positions near 384 see comparatively few gradient updates.
   Position-specific under-training is the same mechanism this paper names, arriving through
   frequency rather than through shift.
3. *MLMs degrade less than autoregressive models.* SCMD is bidirectional and masked, i.e. on the
   more robust side of the one architectural comparison the paper makes.

> "Due to the non-shiftable nature of the [CLS] token in masked language models (MLMs), we first fix
> the position of [CLS] token to start position during phase shifting, which results in
> significantly improved performance for all models" — §2

A sentinel at position 0 anchors the rest. SCMD has no `[CLS]`, but the same mechanism argues for
keeping whatever slot-delimiter token exists at a *fixed* offset in every premise rendering rather
than letting it float with content length.

## Caveats
- **Off-the-shelf pretrained RoBERTa / BART / GPT-2 / OPT, evaluated zero-/few-/full-shot.** No model
  is trained from scratch; every result is about what a pretrained APE table learned from a specific
  length distribution. SCMD trains its own tables on its own fixed geometry, which is a materially
  easier problem.
- **The phenomenon requires a shift to exist.** SCMD's geometry admits none, so the transfer is by
  *mechanism* (position-specific overfitting of a learned table) rather than by result. Confidence
  is medium at best; nothing here is a number SCMD can act on directly.
- **All results are perplexity/accuracy curves over shift `k` in figures**; the paper reports no
  single degradation constant to quote.
- **Natural-language sentences of ≤ a few hundred tokens.** Lean statements are shorter, denser, and
  their token distribution has no positional prior at all beyond "the binder list comes first".

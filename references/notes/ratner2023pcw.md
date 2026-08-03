# ratner2023pcw — Parallel Context Windows for Large Language Models

Nir Ratner, Yoav Levine, Yonatan Belinkov, Ori Ram, Inbal Magar, Omri Abend, Ehud Karpas,
Amnon Shashua, Kevin Leyton-Brown, Yoav Shoham (AI21 Labs)
ACL 2023 · arXiv:2212.10947 · fetched 2026-08-03 · `pdf/2212.10947.pdf`

## Substantiates
- **whitepaper §5.1 — the *exact* construction of SCMD's premise encoder, applied to an existing
  model.** `wang2025blockattention` re-encodes each block's positions to its true global offset;
  PCW does not — it gives every parallel window **the same position vectors**, which is what SCMD
  does. As far as this pass could find, PCW is the only published system that does that and reports
  results.
- **§7.1 / `K = 64`** — it is also the only source that reports where *parallel* item count stops
  paying, in the position-reset configuration.

## Verified quotes

> "The key to the approach is to carve a long context into chunks ("windows"), restrict the attention
> mechanism to apply only within each window, and re-use the positional embeddings across the
> windows." — abstract

> "In words, via this mapping, the model effectively identifies B replicas of the first C original
> positional embeddings, and the T task tokens retain the last T positional embeddings, now seeing
> these B replicas as context in their near past." — §2.1

> "We impose a restriction on the attention mechanism which implies that tokens within each context
> window replica perform autoregressive attention to other tokens in their context window replica,
> and do not attend to tokens in other context window replicas. In contrast, the task tokens attend
> to context tokens within all context window replicas." — §2.2

**Substitute "premise slot" for "context window replica" and "decoder" for "task tokens" and that is
SCMD's §5.1 verbatim.** Independent per-item encoding, no cross-item attention, identical positions
per item, and a consumer that attends across all of them. The one difference is that SCMD's
per-slot attention is bidirectional rather than autoregressive.

> "Our main results test the PCW approach on in-context learning with models that range in size
> between 750 million and 178 billion parameters, and show substantial improvements for tasks with
> diverse input and output spaces." — abstract

### The honest reading, which is a warning about the *untrained* case

> "Notably, while the above re-use of the positional embeddings assigns meaningful positions to all
> tokens within the longer input sequence, the memory cost of this expansion is quadratic, and
> moreover, the model was not trained to have two tokens in the same position attend to each other."
> — §2.1

**PCW is `wang2025blockattention`'s "condition 1" — the mask imposed on a model that never trained
under it — and the paper says so in its own words.** Block-Attention measures that condition at
−16.2 points and the trained condition at −1.3. So PCW's *ceiling* is not informative about SCMD;
what is informative is that even in the untrained condition, giving 3–7 parallel windows the same
positions produces substantial gains rather than collapse.

> "The results are task dependent, but at a high level we find that there are diminishing returns
> around B in the range of 5 to 7. We leave further investigation of how to effectively benefit from
> more windows for future work." — Limitations

> "However, for some tasks, PCW does not improve performance. This might indicate that some tasks are
> not suited for parallel processing." — Limitations

**`B` = 5–7 against SCMD's `K = 64` is a nine-fold gap and the single most uncomfortable number in
this note.** Three reasons it is not a verdict on `K = 64`, in descending strength:

1. **The untrained-condition confound above.** The model has to reconcile duplicated position ids it
   has never seen; at `B = 7` the same position index appears seven times in one forward pass.
   SCMD trains from step 1 with 64 slots sharing one 80-entry table, so "two tokens in the same
   position attend to each other" is the only thing it has ever known.
2. **PCW's windows carry `C = N/B` tokens each — the windows *shrink* as `B` grows**, because the
   underlying model's context is fixed. SCMD's slots are a constant `Lp = 80` regardless of `K`, so
   more slots is more information, not finer slicing of the same information.
3. **The task is in-context learning**, where the marginal value of the 30th demonstration is small
   for reasons that have nothing to do with parallelism (`lu2022fantastically` Figure 3 shows the
   same saturation with sequential demonstrations).

**What survives as a live question for P4**: nobody has published a parallel-window result at
`K = 64` in any condition, trained or not. `izacard2021fid` (up to 100 passages, trained) and
`hsia2025ragged` are the closest, and they re-encode positions per passage rather than resetting
them. **`K = 64` with shared positions is unmeasured territory**, and the `K` ablation in §9 is the
project's own answer rather than a literature lookup.

## Caveats
- **Off-the-shelf models, no training**: GPT-2 (0.75B–1.5B), LLaMA (7B–65B), J1 (7B/17B/178B).
  Causal decoders throughout.
- Most results use **B = 3**; the `B` sweep is in Appendix C.
- Positional handling differs by model family — J1 and GPT-2 use learned absolute tables, LLaMA uses
  RoPE — and the paper applies the same replica scheme to both, which is a confound the paper does
  not ablate.
- **Memory cost is unchanged**: PCW restricts *what attends to what*, not what is computed. Its
  attention is still `N²` in the concatenated length. SCMD's is not, because it batches the slot
  axis (`dao2024flashattention2`, `dong2024flexattention`).
- No proof, code or formal-mathematics task anywhere in the paper.

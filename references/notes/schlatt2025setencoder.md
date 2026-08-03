# schlatt2025setencoder — Set-Encoder: Permutation-Invariant Inter-Passage Attention for Listwise Passage Re-Ranking with Cross-Encoders

Ferdinand Schlatt, Maik Fröbe, Harrisen Scells, Shengyao Zhuang, Bevan Koopman, Guido Zuccon,
Benno Stein, Martin Potthast, Matthias Hagen
ECIR 2025 · arXiv:2404.06912 (v5) · fetched 2026-08-03 · `pdf/2404.06912.pdf`

## Substantiates
- **whitepaper §5.1 — SCMD's encoder construction, built and trained by someone else.** The
  Set-Encoder processes `k` items **in parallel as separate sequences whose positional encodings each
  restart at zero**, exactly SCMD's `K` slots of `Lp` tokens with no slot index. It is the only
  published *trained* system with that construction at `k` on SCMD's order, and it is the direct
  counter-datapoint to `ratner2023pcw`'s untrained "diminishing returns at `B = 5–7`", which the
  second pass recorded (F7) as the most uncomfortable external evidence against `K = 64`.
- **§5.2 — the cost of inter-item information flow.** SCMD's decoder cross-attends to all `K × Lp`
  positions; the Set-Encoder allows item interaction through **one token per item**, and measures
  what that costs and buys. It is the cheap end of the design space §5.2 holds open beside
  `hofstatter2023fidlight` and `jaegle2022perceiverio`.

## Verified quotes

> "To enable efficient permutation-invariant passage interactions during re-ranking, we propose a
> new cross-encoder architecture with inter-passage attention: the Set-Encoder." — abstract

> "Instead of concatenating passages, our new inter-passage attention pattern processes the passages
> in parallel with individual input sequences per passage … Each input sequence's positional
> encodings start from zero, so no information about the passage order is encoded" — §3

> "Our batched input encoding is permutation-invariant because each input sequence's positional
> encodings start from zero. For example, the [INT] token is always at position 1 and the first token
> of each passage is at position" — §3.1

> "The model then cannot distinguish between different permutations of the input sequences and,
> therefore, also not between different permutations of the passages." — §3.1

> "To ensure permutation-invariance, the Set-Encoder assigns every [INT] token the same positional
> encoding." — §1

### Why concatenation is the wrong construction — the same two reasons SCMD gives

> "However, concatenation violates the second challenge: the language model's positional encodings
> (used to determine a token's position) span across passage boundaries and thus encode the order of
> passages in the sequence. Furthermore, concatenation also violates the third challenge
> (efficiency), as the language model's computational cost scales quadratically with the length of
> the input sequence." — §3

> "Existing cross-encoders that model passage interactions are not permutation-invariant because they
> concatenate passages into a single input sequence." — §2

### The scale, and the result

> "We fine-tune all models for 20k steps with a batch size of 32 using InfoNCE loss and 7 negatives
> per query. We then use the ColBERTv2–RankZephyr distillation scores from RankDistiLLM for
> second-stage fine-tuning with a batch size of 32 and 100 passages per query and fine-tune for 3
> epochs using RankNet loss." — §4.1

> "We truncate queries to at most 32 tokens and passages to 256 tokens" — §4.1

> "the Set-Encoder is as effective as state-of-the-art re-rankers … At the same time, the Set-Encoder
> is robust to input permutations and orders of magnitude more efficient." — §1

> "the results in Table 4 show that the Set-Encoder adds only minimal overhead over monoELECTRA
> (i.e., over a similar model but without inter-passage attention). The Set-Encoder models are
> slightly slower than the respective monoELECTRA counterparts and the 110M parameter model uses
> marginally more memory. Interestingly, the 330M Set-Encoder uses slightly less memory than
> monoELECTRA, despite adding the additional [INT] interaction tokens." — §4.5

> "All models were fine-tuned on a single NVIDIA A100 40GB GPU" — §4.1

### The honest negative result, which is the most useful sentence in the paper for SCMD

> "Interestingly, contrasting previous work […], we find listwise interactions to not really be
> necessary in the Deep Learning and TIREx scenarios. A pointwise model fine-tuned with the currently
> best available data […] is as effective as state-of-the-art listwise models and the Set-Encoder."
> — §1

> "To still demonstrate the potential advantages of listwise models, we fine-tune the Set-Encoder to
> re-rank passages according to both relevance and novelty and find it to then be more effective than
> its pointwise counterpart and other state-of-the-art listwise models." — §1

## Caveats
- **Fine-tuned from `ELECTRA-base`/`ELECTRA-large` checkpoints, not trained from scratch.** The
  positional table those checkpoints carry was learned on ordinary single sequences; restarting
  positions per passage is a *re-purposing*. SCMD trains its table under the parallel-slot layout
  from step 1, which is the stronger condition, but it also means the numbers here do not transfer as
  a from-scratch prediction.
- 110M / 330M encoders, `k = 100` passages of ≤256 tokens each — **25,600 item tokens against SCMD's
  5,120**. Larger on both axes than SCMD, which is the direction that makes the `K = 64` datapoint
  reassuring rather than marginal.
- **Inter-passage attention is one `[INT]` token per passage, not full cross-attention.** This is a
  much narrower channel than SCMD's decoder, which cross-attends to every encoder position. The
  paper measures that the narrow channel is cheap; it does not measure SCMD's wide one.
- The task is *ranking*, and the paper's own headline is that inter-passage interaction is **not
  needed** for standard relevance ranking — it becomes useful only under a novelty objective where
  the items are genuinely interdependent.
- IR effectiveness metrics (nDCG@10, α-nDCG@10) on TREC DL and TIREx; no generation, no pass@1.

## What it settles for SCMD

1. **F7 is materially weakened, and this is the finding worth carrying.** The second pass recorded
   "`K = 64` with shared positions is unmeasured territory" and cited `ratner2023pcw`'s `B = 5–7` as
   the nearest and most uncomfortable point. **The Set-Encoder runs `k = 100` items with identical
   per-item position vectors, trained, and is as effective as the state of the art while being
   permutation-invariant and orders of magnitude faster than the listwise LLM baselines.** PCW's
   ceiling was a property of the *untrained* condition, exactly as the second pass's discount (i)
   guessed; the trained condition does not show it at 100. **`K = 64` is no longer unsupported.**
2. **It confirms the construction detail SCMD chose and the literature otherwise only argues for.**
   "Each input sequence's positional encodings start from zero" is SCMD's per-slot table verbatim,
   and the paper states the *proof* of invariance from it rather than measuring robustness across
   sampled permutations — the same structural guarantee `ruoss2023randomized` and F5 argue for over
   augmentation.
3. **It is a warning about what SCMD's inter-slot channel is for.** The paper's own result is that
   passage interaction buys nothing on plain relevance and only pays under a *novelty* objective —
   i.e. when the right answer for one item depends on the others. **SCMD's task is exactly that
   case**: `BASE` is sufficient as a *set*, the gold premises are jointly rather than individually
   correct, and a proof must not cite two slots that are paraphrases of each other. So the one
   condition under which this paper finds inter-item attention necessary is the condition SCMD is in
   — which is a positive argument for the cross-attending decoder over any per-slot-scored
   alternative, and it should be in §5.1 as such.
4. **The efficiency shape is reassuring for the reshape option (F1).** Processing `k` items as
   separate sequences in a batch, with one narrow interaction channel, cost "only minimal overhead"
   over a plain pointwise cross-encoder at `k = 100` on a single 40 GB card — and at 330M the
   interaction version used *less* memory. That is the closest published measurement to SCMD's
   `(B·K, Lp)` reshape, and it says the construction is not where the cost is.

# sinha2021maskedorder — Masked Language Modeling and the Distributional Hypothesis: Order Word Matters Pre-training for Little

Koustuv Sinha, Robin Jia, Dieuwke Hupkes, Joelle Pineau, Adina Williams, Douwe Kiela
(Facebook AI Research · McGill / Mila · USC)
EMNLP 2021 · arXiv:2104.06644 (v2) · fetched 2026-08-03 · `pdf/2104.06644.pdf`

## Substantiates
- **whitepaper §5.1 — how much the position table is actually worth in a bidirectional masked
  objective, measured by destroying word order in pre-training.** The library's positional evidence
  is all "which scheme"; this is the only entry that asks "how much of the signal is positional at
  all", inside a from-scratch masked-LM pre-training run.
- **§5.1's `BASE` shuffle and §9's shuffled arm.** SCMD deliberately destroys order *across* slots
  and preserves it *within* a slot. This paper is the controlled version of that experiment on the
  within-sequence axis, including the negative control (**no** position table at all) that F5's
  `ruoss2023randomized` entry does not have at pre-training scale.

## Verified quotes

> "we pre-train MLMs on sentences with randomly shuffled word order, and we show that these models
> still achieve high accuracy after fine-tuning on many downstream tasks - including tasks
> specifically designed to be challenging for models that ignore word order." — abstract

> "Overall, our results show that purely distributional information largely explains the success of
> pre-training" — abstract

> "In all of our experiments, we use the original 16GB BookWiki corpus … We denote the model trained
> on the original, un-modified BookWiki corpus as" — §3.1

> "given a sentence S containing N words, we permute the sentence using a seeded random function …
> such that no word can remain in its original position." — §3.1

### The measurement

> "the model pre-trained on completely shuffled sentences, is on average only 3.3 points lower than
> … on the accuracy-based tasks, and within 0.3 points of … on QQP. Even on PAWS, which was designed
> to require knowledge of word order," — §4.1

> "Randomizing n-grams instead of words during pre-training results in a (mostly) smooth increase on
> these tasks: … the model pre-trained on shuffled 4-grams, trails … by only 1.3 points on average"
> — §4.1

> "the model without access to distributional or word order information, … (unigram) performs much
> worse than … overall" — §4.1, on the corpus-level unigram-resampled control

### The result SCMD needs, and it points the other way

> "Crucially, we observe that … outperforms … by a large margin. This shows that positional
> embeddings are critical for learning, even when the word orders themselves are not natural." — §4.1

> "Recall, … is fed natural sentences as … while not having the ability to learn positional
> embeddings. To further quantify the effect of positional embeddings, we also investigated the
> effect of shuffling the entire context window, to keep the co-occurrence information same as … in
> Appendix D. We observed this model to be worse than … but significantly better than … to support
> the claim about the importance of positional embeddings while training." — §4.1, fn. 6

## Caveats
- **RoBERTa-base, 16 GB BookWiki, 100K updates**, English natural language. Every downstream number
  is a *fine-tuned* GLUE/PAWS score, not a generation metric.
- The paper's own conclusion is partly about the **evaluation sets**: it argues GLUE and PAWS fail to
  require the linguistic knowledge they claim to, and calls for "curating challenging evaluation
  datasets". A reader who takes "order matters little" as a fact about language rather than about
  these benchmarks is misreading it.
- **Lean is not English, and this is the caveat that does most of the work.** In natural language,
  word order is largely recoverable from co-occurrence; in `Nat.add_le_add h₁ h₂` the order of the
  arguments *is* the meaning, and `a ≤ b` and `b ≤ a` are different propositions. Nothing here says
  a formal language tolerates shuffling — the note records this as a bound on how much the
  *positional table* is worth as a mechanism, not on how much order matters in SCMD's data.
- Word-order permutation is applied per sentence; longer-range document structure survives.

## What it settles for SCMD

1. **The negative control the second pass wanted, at pre-training scale, and it is a warning rather
   than a licence.** `ruoss2023randomized` (F5) measured that on a permutation-invariant *task* the
   learned absolute table is the worst option and no encoding is the best, at 249K parameters on a
   synthetic suite. This paper runs the analogous ablation in a real masked-LM pre-training run and
   finds the opposite for the *within-sequence* axis: **removing the position table entirely is far
   worse than keeping it and shuffling the words**. Both are true and they are about different axes —
   which is exactly the distinction SCMD's design already makes (invariant *across* slots, ordered
   *within* a slot). **§5.1 can now cite a measurement for each half rather than an argument for one
   and a measurement for the other.**
2. **It is the strongest available statement that the `Lp = 80` table earns its 40,960 parameters
   for a reason unrelated to syntax.** The table survives total destruction of the order it is
   supposed to encode, so what it buys is *binding* — the ability to tell two occurrences of the same
   token apart, and to give the slot's fixed-role head position a stable identity. That is the same
   mechanism `wang2021posbert` isolates as the fully-learnable APE's one advantage (the unshiftable
   `[CLS]`), reached independently. **Three entries in this pass now converge on it, which is why the
   learned table should be pinned rather than ablated at P4.**
3. **It bounds the upside of any within-slot positional redesign.** If a masked LM loses only 1.3–3.3
   points when word order is destroyed *and it keeps the table*, then the difference between two
   reasonable within-slot positional schemes is well below that. Any P4 arm on within-slot positions
   would be measuring an effect smaller than SCMD's seed noise (`picard2021seed`,
   `sellam2022multiberts`). **Do not spend a pilot run on it.**

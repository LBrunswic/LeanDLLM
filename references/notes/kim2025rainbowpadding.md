# kim2025rainbowpadding — Rainbow Padding: Mitigating Early Termination in Instruction-Tuned Diffusion LLMs

Bumjun Kim, Dongjae Jeon, Dueun Kim, Wonje Jeung, Albert No (Yonsei University)
arXiv preprint, Oct 2025 · arXiv:2510.03680 · fetched 2026-08-03 · `pdf/2510.03680.pdf`

## Substantiates
- **whitepaper §10 R10 — `<pad>` early termination — measured, mechanised, and worse than R10
  describes.** R10 is currently a one-line risk. This paper gives it a name (`<eos>` overflow), a
  cause (one symbol serving both *termination* and *padding*), a mechanism (high padding confidence
  at the tail cascades backwards under confidence-ordered decoding), and a magnitude: **MATH accuracy
  0.9% vs 34.3%** on the same base model, same data, differing only in the padding scheme.
- **§8.1 sampling — and this is the part that re-prices SCMD's current mitigation.** SCMD's fix is
  to exclude `<pad>` from the confidence ranking. The paper measures the closest published version of
  that fix and reports it *overshoots*.
- **§5.3 output space** — the argument is entirely about probability mass on one symbol in a shared
  softmax, which is R9's territory viewed from the other side.

**Why it is the right source for SCMD's regime.** It is the only source in the library whose subject
*is* the padding token in a fixed-length masked-diffusion decoder under confidence-ordered decoding —
SCMD's exact three-way combination.

## Verified quotes

> "However, instruction-tuned dLLMs exhibit a critical vulnerability we term [<eos>] overflow: as
> allocated sequence length increases, responses paradoxically become shorter, collapsing into early
> termination or degenerating into streams of [<eos>] tokens. … We trace its root cause to the dual
> role of [<eos>] as both termination and padding, which concentrates probability mass on [<eos>] at
> later positions and propagates backward to trigger early termination." — Abstract

> "Experiments show that Rainbow Padding substantially improves length robustness and output quality,
> with as few as seven padding tokens sufficient to prevent early termination." — Abstract

### Table 1 — LLaDA-Base after instruction tuning, `max_length = 1024`, confidence-based decoding

| padding | #blocks | MATH acc | MATH res len | GSM8K acc | HumanEval acc |
|---|---|---|---|---|---|
| **Rainbow** | 1 | **34.3** | 285.7 | **79.6** | **40.2** |
| **Rainbow** | 16 | 34.3 | 284.4 | 78.0 | 39.6 |
| `<eos>` | 1 | **0.9** | **1.4** | 40.2 | 20.7 |
| `<eos>` | 4 | 4.8 | 81.4 | 42.4 | 24.4 |
| `<eos>` | 16 | 25.7 | 305.4 | 76.5 | 41.5 |

**A mean response length of 1.4 tokens is total collapse, and it is caused by the padding convention
alone.** The `#blocks = 16` row is the diagnostic: semi-autoregressive block decoding masks the
pathology (25.7 on MATH) because a block boundary prevents a tail `<eos>` from being visible early.
**SCMD has no block structure** — its decoder denoises all 384 positions at once — so it is in the
`#blocks = 1` row's regime, which is where the collapse is complete. Table 2 reproduces it on
Dream-Base at 0.0 vs 34.3 on MATH at `max_length = 1024`.

> "Figure 6a shows that the probability of predicting [<eos>] rises steeply toward the sequence end,
> approaching 1.0 even before generation begins. Once a tail position is sampled as [<eos>] due to
> this high probability, earlier positions are also biased toward the same outcome, as quantified by
> … This cascading effect, [<eos>] overflow, causes termination probabilities to propagate backward
> from the tail, ultimately collapsing the response. Figure 6b confirms this dynamic: longer
> [max length] allocations lead to substantially higher fractions of [<eos>] tokens unmasked within
> the first 50% of decoding steps, preventing the generation of richer content." — §4

**This is the mechanism, and every clause of it holds for SCMD.** `Ly = 384` against a proof-length
distribution where only 0.69% of proofs exceed it means the *typical* example is mostly padding;
those padding positions are the easiest predictions in the sequence, so under confidence ordering
they are unmasked first; and once a run of them is committed at the tail, the positions just before
them acquire the same bias.

### The part that re-prices SCMD's stated mitigation

> "For example, Zhu et al. (2025) manually suppressed [<eos>] probabilities during decoding and
> reported modest gains. However, dampening confidence in this token often causes the model to
> overshoot the true response length, leading to failed termination and repetitive outputs (e.g.,
> solving the same problem multiple times), which degrades quality" — §4

**SCMD's R10 mitigation — "`<pad>` must be excluded from confidence ranking" — is the strong form of
the heuristic this paper measures and rejects**, and the failure it produces is *over*-generation:
the model never terminates and repeats itself. In Lean that is a proof that keeps emitting tactics
after the goal is closed, which is a **verification failure, not a cosmetic one** (`no goals to prove`
is an error). **§8.1 and R10 should record that suppression trades one failure for its mirror
image**, and that neither the suppressed nor the unsuppressed variant has been measured on SCMD's
decoder.

The paper's own remedy is cheap and is available to SCMD **at corpus-build time, not at sampling
time**:

> "As shown in Figure 8, the true end of a response is marked with a single [<eos>] token, while all
> remaining padding positions are filled with a cyclic sequence from a dedicated set of [K] distinct
> padding tokens" — §4

> "At the same time, distributing the padding region across [K] distinct tokens prevents probability
> mass from concentrating on a single symbol. Each [<pad_k>] appears regularly but sparsely, so the
> model learns them as low-probability placeholders rather than high-confidence guesses." — §4

> "One might consider randomly sampling each padding token from a uniform distribution as an
> alternative way to distribute probability mass. However, this creates a challenging stochastic
> prediction task that diverts model capacity from instruction following. We observe that models fail
> to learn appropriate padding placement under this random scheme." — §4

**Seven cyclic pad symbols cost seven vocabulary entries out of 16,384/32,768 and require no
architectural change** — but they do change the tokenizer's special-token set and therefore
`corpus_id`, which makes this a P4-or-never decision rather than something to try after the pilot
runs. Note also the negative result: **random padding does not work**; the cycle must be
deterministic and learnable.

## Caveats
- **Instruction *tuning* of pre-trained 7–8B models (LLaDA-Base, Dream-Base) with LoRA**, not
  from-scratch pretraining. The mechanism is a property of the padding convention and the decoder, so
  it should transfer down; the magnitudes should not be assumed to.
- The pathology is exhibited under **`max_length` far exceeding the answer** (1024 vs ~100–300 token
  answers). SCMD's ratio is milder but in the same direction, and unlike these models SCMD cannot
  shorten its canvas per example.
- Rainbow Padding's benchmark suite is MATH/GSM8K/HumanEval/MMLU/HellaSwag with accuracy metrics;
  no formal-verification oracle.
- **SCMD does not have LLaDA's dual-use problem in full**: its schema can distinguish an
  end-of-proof marker from filler already. Whether it *does* — and whether the filler is one symbol
  or seven — is a `scmd/tok` question the note cannot answer from outside the repo, and the answer
  determines how much of this paper applies.

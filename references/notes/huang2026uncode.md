# huang2026uncode — Empirical Analysis of Decoding Biases in Masked Diffusion Models (UNCODE)

Pengcheng Huang, Tianming Liu, Zhenghao Liu, Yukun Yan, Shuo Wang, Tong Xiao, Zulong Chen, Maosong Sun
Northeastern University (China) / Tsinghua University / Alibaba · arXiv:2508.13021 (v3, Jan 2026) · fetched 2026-08-03 · `pdf/2508.13021.pdf`

*(Published first as "PC-Sampler: Position-Aware Calibration of Decoding Bias in Masked Diffusion
Models"; v3 is retitled. The archived PDF is v3.)*

## Substantiates
- **whitepaper §8.1 and R5/R9 — the closest measured analogue of the joint `[vocab ; pointer]`
  softmax problem.** Nobody measures confidence calibration across two heads sharing one normaliser
  (still a negative, searched again in this pass). What this paper measures is the *same shape*: when
  one class of positions is systematically easier to predict than another, greedy
  lowest-uncertainty-first decoding commits the easy class first, at **twice** the rate a
  left-to-right model would, and that hurts.
- **R5 / §9's decoding-order ablation** — the strongest counterweight in the library to
  `kim2025tokenordering`'s pro-confidence result, and it is *task-shaped* rather than flatly negative.

## Verified quotes
> "we reveal that prevalent uncertainty-based decoding strategies induce two decoding biases in MDMs:
> rigid boundary bias and trivial token bias. These biases limit the model's reasoning ability and
> ultimately degrade generation quality." — Abstract

> "we observe that uncertainty-based samplers consistently induce a boundary-first decoding pattern,
> which we refer to as Rigid Boundary Bias." — §3

> "tokens near the sequence boundaries are systematically prioritized early, yielding a characteristic
> " … "decoding trajectory" — §3 (the elided word is "U-shaped")

> "this bias stems from the premature unmasking of boundary tokens (BOS and EOS), where the attention
> mechanism's local positional bias leads to elevated confidence for tokens near the sequence
> boundaries. This effect subsequently causes the unmasking process to move from both ends toward the
> center, resulting in a rigid boundary-first decoding pattern." — §3

> "We further observe that uncertainty-based samplers disproportionately prioritize semantically
> trivial, high-frequency tokens" — §3

> "trivial tokens consistently constitute nearly 40% of the selections in MDMs. This significantly
> exceeds the " … "baseline observed in ARMs." — §3

> "the performance of MDMs improves monotonically as trivial-token selections are suppressed more
> frequently, indicating that over-selecting trivial tokens is not always necessary and can sometimes
> hinder reasoning." — §3

The mechanism, stated plainly:

> "We hypothesize that trivial tokens are prioritized because greedy uncertainty-based decoding
> selects, at each step, the positions with the lowest uncertainty globally. Since trivial tokens
> (e.g., whitespace and punctuation) are typically easier to predict than content-bearing tokens,
> they are assigned lower uncertainty scores and are consequently unmasked earlier." — §3

**Figure 2(b) — decoding order is task-shaped, and the effect is enormous.** LLaDA-8B-Instruct,
same weights, three samplers:

| sampler | GSM8K (sequential reasoning) | 4×4 Sudoku (global planning) |
|---|---|---|
| uniform (random order) | 48.8 | 2.2 |
| **confidence** (SCMD's choice) | **59.1** | **23.8** |
| semi-autoregressive | **77.9** | 0.0 |

> "On GSM8K, the uncertainty-based sampler struggles, achieving only 59.1% accuracy, substantially
> lower than the 77.9% attained by Semi-AR decoding. Conversely, on Sudoku, the uncertainty-based
> sampler obtains the highest accuracy, outperforming both Semi-AR and uniform decoding." — §3

## Caveats
- **≥7B instruction-tuned dLLMs (LLaDA, Dream and one more), seven benchmarks, decoder-only,
  block-decoded.** SCMD is a 47–145M from-scratch encoder-decoder with no blocks. Both biases are
  argued from *attention positional structure* and from *token frequency*, and SCMD has different
  versions of each: no BOS, a `<pad>` tail rather than an EOS, and a Lean vocabulary whose "trivial"
  class is brackets, commas and newlines rather than English function words.
- The trivial-token quantification depends on an appendix definition of "trivial" that is
  English-specific. The 40%-vs-20% comparison is against an AR model on the same benchmark, which is
  the right control, but neither number transfers to Lean without re-deriving the class.
- `UNCODE` itself (the two priors, the >7% average gain) is an inference-time patch for
  instruction-tuned models. It is **not** recommended for SCMD and is not why this entry is here; the
  diagnostic half is.
- Single-run numbers; the 8B models are third-party checkpoints.

## What it settles for SCMD
1. **The joint `[vocab ; pointer]` softmax now has a measured precedent for its failure mode, even
   though nobody has run the exact experiment.** SCMD's canvas mixes positions whose right answer is
   a Lean delimiter (`[`, `]`, `,`, `↵`, `exact`, `simp`) with positions whose right answer is a
   *premise pointer* over 64 slots. The first class is near-deterministic given a partial proof; the
   second is the actual proof-search decision. Trivial Token Bias predicts that confidence-ordered
   unmasking commits **every bracket and keyword before any pointer**, and the intervention
   experiment says suppressing exactly that improves accuracy monotonically. **This upgrades "R9
   blocks R5" from a structural worry to a predicted, instrumentable behaviour**, and the instrument
   is one line: log the vocab/pointer split of committed positions as a function of step index during
   the pilot.
2. **`kim2025tokenordering`'s endorsement of confidence decoding is now bounded by task type, not
   contradicted.** Confidence wins by 21.6 points on the planning task and loses by 18.8 to a
   semi-autoregressive decoder on the sequential-reasoning task, on one model. A Lean proof is both:
   premise **selection** over a presented set (C1's regime — planning, where confidence wins) written
   as a **dependency-ordered tactic chain** (reasoning, where it loses). §9's decoding-order ablation
   should therefore include a semi-autoregressive arm, which SCMD's spec does not currently have —
   and the pilot is where it is affordable.
3. **Rigid Boundary Bias interacts with R10 and makes it worse than the register says.**
   The bias is attributed to BOS/EOS confidence and produces a U-shaped commitment order — the tail
   of the canvas is committed *early*. `kim2025rainbowpadding` (held) measures the consequence at
   0.9% vs 34.3% MATH accuracy when the tail is `<eos>`. Two independent papers, same mechanism,
   pointing at SCMD's `Ly = 384` `<pad>` tail. **The `<pad>` region is not passive padding under a
   confidence-ordered sampler; it is the first thing the model decides.**

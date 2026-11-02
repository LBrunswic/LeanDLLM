# singh2024tokenization — Tokenization counts: the impact of tokenization on arithmetic in frontier LLMs

Aaditya K. Singh (Gatsby, UCL), DJ Strouse (Google DeepMind)
arXiv 2024 (preprint) · arXiv:2402.14903v1 · `pdf/singh2024tokenization.pdf`. Code and full results: github.com/aadityasingh/TokenizationCounts (stated, not checked).

**Tier: T3** — an unreviewed preprint with concrete, well-controlled methods: a delimiter control, a "thinking-token" control, an input/output tokenization cross-over, answer-length-controlled problem sets, error taxonomies, logprob analyses and released code. Against it: **inference-time only**, via a closed API on models of undisclosed size. There is no training ablation, which the authors name as the missing "gold experiment". Evaluation sets are small (90 problems for the main result, 1,300 for the error analysis), with no confidence intervals and admitted API non-determinism at temperature 0. The abstract's scaling clause outruns the evidence (see Limitations).
**Relevance: 2** — Q6 (number/index tokens: chunk direction, alignment between input and output, atomic vs multi-token numbers) and Q1 (BPE's idiosyncratic number vocabulary). It is the KB's only direct evidence on multi-digit token alignment, which is what binds de Bruijn indices ≥10. The setting (frontier AR models, few-shot addition) is far from the regime.
**Read:** full text (§1–8, App. A–E)

## Summary
GPT-3.5 and GPT-4 use `cl100k_base`, which has a token for every 1-, 2- and 3-digit string and splits longer numbers into 3-digit chunks **left to right** (L2R). The authors force **right-to-left** (R2L) chunking at inference by inserting a comma, or any other single-token delimiter, every three digits from the right. They then compare few-shot accuracy on addition of 7–9-digit numbers. R2L raises 8-shot accuracy from 75.6% to 97.8% (GPT-3.5) and from 84.4% to 98.9% (GPT-4). Controls show the effect is tokenization and not comma familiarity, since any delimiter works. Extra "thinking tokens" do not recover it. The L2R deficit is almost entirely on problems whose answer has **more digits than the addends** (a final carry). There L2R accuracy falls to 8.25%, with a stereotyped error: digit 4, the first digit of the second output token, is always wrong. The authors attribute it to misaligned chunk boundaries between inputs and output. Remaining errors in both directions are off-by-one errors at the **last digit of an output token**, i.e. at token boundaries. Models can convert L2R input to R2L when prompted to repeat the problem, which recovers accuracy. The gap is smaller in some GPT-4 versions and larger again in GPT-4 Turbo.

## Key points
- [V] **Headline:** 8-shot addition accuracy, L2R vs R2L: GPT-3.5 75.6% vs 97.8%; GPT-4 84.4% vs 98.9% (Fig. 1).
- [V] Shots help L2R more (68.5% → 75.6% from 1 to 8 shots) than R2L (95.6% → 97.8%) (§3.1).
- [V] **The delimiter does not matter, the direction does.** Any single-token separator enforcing R2L gives the gain (§3.2, Fig. 5). Separators that enforce L2R, or extra spaces that add "thinking tokens", do not recover it. L2R separators "often hurt performance" (§3.3, Fig. 6).
- [V] **Mechanism = alignment.** With the answer length equal to an addend's, L2R ≈ R2L. With the answer longer (length mismatch), L2R drops to **8.25%** (§4.1, Fig. 7). The authors attribute this to "misalignment between input and output tokenizations".
- [V] **Stereotyped error:** in the mismatch condition the model "always gets the fourth digit wrong" (§4.3). The first 3-digit output token is correct and the second is a near-random guess (App. D: top-5 entropy ≈ 2.06 nats on both correct and incorrect answers).
- [V] **Errors sit at token boundaries.** Of 25 R2L errors, 24 are off-by-one. Of 56 L2R length-match errors, 53 are off-by-one. Nearly all fall on the last digit of an output token (§4.4).
- [P] The number of carries does not predict errors (§4.2, Fig. 8). BPE merge-rank frequency explains little (App. C).
- [V] **BPE-learned number vocabularies are idiosyncratic:** in `p50k_base` (GPT-3), "710 may get a dedicated token, while 711 will not", so numbers of equal length are partitioned differently (§1, Figs. 2–3). Claude's tokenizer (65k) also uses pure BPE for numbers (App. A).
- [V] **Single-digit tokens avoid the misalignment by construction:** "Such misalignment would not be an issue when using single-digit tokens" (§7). PaLM, LLaMA and Mistral use single digits (Table 1). The authors add that 3-digit tokens may *help* length generalisation, because a model crosses a token boundary only every third digit (§4.4). This is preliminary.
- [V] Models convert L2R to R2L when asked to repeat the problem, and recover performance. Answering in R2L without repeating the input does not (§5).
- [V] **Scale:** later GPT-3.5 versions show an effect as strong as before. GPT-4 versions show a weaker one. GPT-4 Turbo (assumed smaller) shows a stronger one again (§6, Figs. 12–13). Model sizes are assumed, not known.
- [V] The authors state the missing experiment: train the same architecture on the same data with different number tokenizations, compute-controlled, since 3-digit tokens let a token-matched model "see" more data (§8).

## Verified quotes
> "GPT 3.5 Accuracy: 75.6% 97.8% GPT 4 Accuracy: 84.4% 98.9%"

> "finding that right-to-left tokenization (enforced by comma separating numbers at inference time) leads to largely improved performance."

> "GPT-3.5 and GPT-4 have separate tokens for each 1-, 2-, and 3-digit numbers."

> "In the training phase, which numbers receive dedicated tokens is very adhoc – for example, 710 may get a dedicated token, while 711 will not (Figure 2)."

> "Tokenization of numbers by these GPT models defaults to breaking a long number into 3-digit chunks, left-to-right"

> "We control for addend digit length, ranging from 7 to 9 digits (chosen since this way each addend is 3 tokens long). For most experiments, we use 90 random problems"

> "the number of shots (Figure 4) led to a larger increase for the L2R tokenization (from 68.5% 1-shot to 75.6% 8-shot) than for the R2L tokenization (from 95.6% 1-shot to 97.8% 8-shot)"

> "We find that the model is largely agnostic to the separator used, indicating that tokenization is likely the dominant effect, rather than the specific choice of using commas."

> "In fact, we found that using separators with the L2R tokenization often hurt performance"

> "We believe these experiments effectively rule out the “thinking token” confound."

> "We sampled 100 problems for each triplet, for a total of 1300 problems."

> "When the answer is longer than the inputs (due to a final carry), L2R tokenization is significantly worse, with accuracy dropping down to 8.25%"

> "We suspect that this strong effect may be due to the misalignment between input and output tokenizations"

> "Specifically, in the length mismatch condition, the model always gets the fourth digit wrong."

> "For R2L tokenization, of the 25 problems missed, 24 are due to off-by-one (either above or below) errors. For L2R tokenization, of the 56 problems missed, 53 are due to off"

> "we find that the error itself occurs in the last digit of an output token. This result suggests that off-by-one errors are more likely across token boundaries as opposed to in the middle of a 3-digit token."

> "using 3-digit tokens may make length generalization easier as models only need to cross token boundaries every third digit (as opposed to every digit)."

> "These results indicate that models can convert between tokenizations to solve problems correctly, but do not do so implicitly in the forward pass."

> "Such misalignment would not be an issue when using single-digit tokens."

> "Later versions of GPT-3.5 exhibit as strong an effect due to tokenization direction."

> "Interestingly, in the most recent GPT-4 Turbo model, the effect of tokenization becomes stronger again."

> "We assume this is a smaller, maybe distilled, version of GPT-4."

> "We also find the gap between tokenization directions decreases when models are scaled, possibly indicating that larger models are better able to override this tokenization-dependent inductive bias."

> "the “gold experiment” would be to train the same model architecture on the same dataset, but with varying number tokenization strategies."

> "The better compression ratio of up-to-3 digit tokens means a token-controlled experiment would result in some models “seeing” more data."

> "likely in part because the Claude tokenizer has a larger vocabulary size (65k tokens) than OpenAI’s p50k base (50k tokens)."

> "but did notice some non-determinism, even at temperature 0"

## Methods and evidence
- Data / setting: few-shot addition (1–8 shots) through the OpenAI Chat Completions API: gpt-3.5-turbo-0301/0613/1106, gpt-4-0314/0613, gpt-4-1106-preview. Greedy decoding. Addends of 7–9 digits (3 tokens each). 90 input-length-balanced problems, plus 1,300 answer-length-controlled problems for the error analysis.
- Baselines / controls: L2R (default) vs R2L (comma); alternative R2L delimiters (space, `.`, `$`, `#`); L2R with separators and with 1–2 extra spaces (thinking tokens); input/output tokenization cross-over (repeat-and-answer vs answer-only); an alternative system prompt (App. B); merge rank as a frequency proxy (App. C); top-5 logprob entropy (App. D).
- Evaluation: exact numeric match. No seeds are meaningful (greedy), no CIs, and API non-determinism is admitted (App. E.2).
- Artifacts: code and raw results on GitHub (stated).

## Limitations and caveats
- Conceded: no training-time ablation (the "gold experiment"). Frequency is measured only through merge ranks. Model sizes are unknown. There is API non-determinism.
- Not conceded: **the abstract's scaling clause exceeds the evidence.** "The gap … decreases when models are scaled" rests on ≤5 closed models of undisclosed size. The pattern is non-monotone (GPT-4-0314 large, 0613 small, GPT-4 Turbo larger again), and "scale" is inferred from assumed sizes. The main L2R vs R2L result is well supported. **`claims_exceed_evidence` is set for the scaling clause only.**
- Not conceded: 90 problems for the headline cells, so a 1-point difference is one problem.
- Not conceded: the task is multi-digit **addition**. The evidence concerns arithmetic across misaligned multi-token numbers, not the *identity* or *copying* of numeric tokens.
- Scale validated: frontier AR chat models (presumably ≫10B params, pre-trained on web-scale data, ~100k vocabularies), inference-time intervention only. Nothing is at the regime's scale, objective or data.

## Contradictions and tensions
- [[dagan2024getting]]: Dagan recommends the GPT-4 (cl100k) pre-tokenization regex, "digits capped at 3", as the best compression/performance trade-off for code. That regex is exactly the **L2R 3-digit chunking** Singh shows to be harmful for arithmetic. There is no conflict on code pass@1, which rarely needs multi-digit arithmetic, but a formal/numeric corpus should take Singh's direction (R2L) or single digits, not the cl100k default. Mirrored in dagan's Contradictions section; Dagan's tier is unaffected.
- [[liu2025superbpe]]: already pre-tokenizes digits in **right-aligned** groups of 3 in both arms (App. A.1.3), citing Singh. It is independent adoption of the R2L rule in a controlled pre-training study, though it does not test the rule.
- [[land2024fishing]]: consistent. Pure-BPE number vocabularies are idiosyncratic (710 has a token, 711 does not), and land found tokenizer configuration errors around digit splitting (StableLM2) that left old multi-digit tokens reachable. Both favour a *specified* number policy over a *learned* one.
- [[schmidt2024tokenization]]: digit pre-tokenization could not be judged there (non-mathematical tasks). Singh supplies the arithmetic evidence Schmidt lacked, at a very different scale and only at inference.
- **Plan row C4 ("Direction and granularity of number tokenization, which binds de Bruijn index tokens"): answered at frontier scale, inference-time only.** Direction: R2L ≫ L2R for 3-digit chunks (97.8 vs 75.6 at GPT-3.5), with the loss concentrated where chunk boundaries misalign between input and output. Granularity: single-digit tokens avoid misalignment by construction, and 3-digit tokens may aid length generalisation (preliminary). Nothing is trained, and nothing is at small scale. The view it supports, a design rule and not a measured one: index tokens should be atomic (one token per value up to the depth cap), so an index never changes token count when it shifts. The SYNTHESIS recommendation (atomic reserved index tokens) is **strengthened, not changed**.

## Open questions
- Does the direction effect appear when a *small* model is *trained* with each scheme (the gold experiment)? The authors predict smaller models are *more* affected.
- Does misalignment matter for tasks that *compare or copy* indices, as in de Bruijn shifting, rather than add them?
- Is the benefit of 3-digit tokens for length generalisation (fewer boundary crossings) real, and does it outweigh the alignment cost?
- **For the regime:** a de Bruijn index is a small integer that the model must copy, compare and shift. The same bound variable is `#i` in one scope and `#(i+k)` under k more binders. Singh's two robust findings transfer as **design rules by extrapolation**, not as findings at comparable scale. (1) Errors concentrate where a number's token boundaries differ between the positions being related. (2) Growing past a chunk boundary (a carry producing an extra digit, "length mismatch") is catastrophic under L2R chunking (8.25%). For indices this argues for **one atomic token per index value** (`#0 … #N`, N ≥ the corpus's maximum binder depth), so that a shift 9 → 10 changes one token's identity and never the token count. A fixed token count per slot also matters more for masked diffusion than for AR, because the number of masked positions is fixed before the value is known. If an overflow scheme is ever needed beyond the cap, it should be fixed-width or right-aligned (R2L), never BPE-learned and never left-aligned chunks. BPE must not be allowed to mint index tokens (the 710/711 idiosyncrasy). None of this is measured on a trained small model, a denoising objective or index arithmetic.

## Leads for next round
- term: right-to-left digit grouping; number tokenization; reversed-order arithmetic; xVal continuous number encoding; token healing; length generalisation across token boundaries.
- cited: Lee et al. 2023 "Teaching arithmetic to small transformers" (arXiv 2307.03381) and Zhou et al. 2023 (what algorithms transformers can learn; length generalisation) — **trained small models** where format (reversal) matters, the closest to a regime test; Nogueira et al. 2021 (limitations of transformers with simple arithmetic — position/number representation ablations); Golkar et al. 2023 (xVal); Anil et al. 2022 (length generalisation); Razeghi et al. 2022 (term-frequency effects on numerical reasoning).
- later (not in the paper): trained-from-scratch comparisons of single-digit vs 3-digit vs R2L number tokenization, which the authors call the missing experiment.
- author: Aaditya K. Singh (Gatsby/UCL; in-context learning, tokenization).

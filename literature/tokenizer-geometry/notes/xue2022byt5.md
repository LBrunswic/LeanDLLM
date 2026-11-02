# xue2022byt5 — ByT5: Towards a Token-Free Future with Pre-trained Byte-to-Byte Models

Linting Xue, Aditya Barua, Noah Constant, Rami Al-Rfou, Sharan Narang, Mihir Kale, Adam Roberts, Colin Raffel (Google Research)
TACL 10:291–306, 2022 · doi:10.1162/tacl_a_00461 · arXiv:2105.13626 (v3 read) · `pdf/xue2022byt5.pdf`

**Tier: T1** — journal-reviewed (TACL). Models, code and data are released. It is the standard byte-level baseline that later work compares against: ReProver uses ByT5, and CANINE/Charformer-era work compares with it. The design is parameter-matched against mT5 across five sizes (300M–12.9B), with ablations of depth split, span length and a character vocabulary. The caveats sit at claim level: every cell is a single pre-training run with no variance, and the parameter match is against mT5's **250k multilingual vocabulary**, which makes the subword baseline unusually embedding-heavy at small sizes.
**Relevance: 2** — Q3 (what moving vocabulary parameters into the body buys at small scale; tiny vocabularies favour a deeper encoder; the output-softmax and FLOP accounting). Q1 (robustness to noise and case). Q2/Q4 indirectly (4.1 bytes/token compression vs data seen).
**Read:** full text (§1–8, Tables 1–10)

## Summary
ByT5 makes the minimal changes to mT5 needed to run on raw UTF-8 bytes. It uses a 256-byte vocabulary plus 3 specials, and the last 100 byte IDs serve as span-corruption sentinels. The mean masked span is 20 bytes instead of 3 subword tokens, and the encoder is 3× deeper than the decoder. Hidden and FFN sizes are widened so that each model is parameter-matched to its mT5 counterpart; at Small, 85% of mT5's parameters are vocabulary-related. Both are trained for 1M steps × 2^20 tokens at length 1024, so ByT5 sees ~4× less text. ByT5 beats mT5 on GLUE and SuperGLUE at Small and Base and loses slightly at Large and above. It wins every English generation task at every size, as well as in-language multilingual QA, word-level tasks (transliteration, G2P, inflection) and all noise conditions. Its costs are ~1.2× pre-training FLOPs, ~0.75× sequences/s and 1–9.5× slower inference. Ablations: the heavy encoder matters far more for bytes than for subwords, and a 47K character vocabulary is slightly worse than bytes at matched parameters.

## Key points
- [V] Vocabulary share of mT5's parameters (input embedding + softmax) is 85% at Small (300M), 66% at Base (582M), 42% at Large and 16% at XXL. ByT5's share is 0.3% down to 0.02% (Table 1).
- [V] GLUE for mT5 vs ByT5 is Small 75.6 vs 80.5, Base 83.0 vs 85.3, Large 87.6 vs 87.0, XL 88.7 vs 87.9, XXL 90.7 vs 90.1. SuperGLUE is Small 60.2 vs 67.8 and Base 72.5 vs 74.0, with mT5 ahead from Large (Table 2).
- [P] The authors attribute ByT5's small-size advantage to replacing sparsely accessed vocabulary parameters with dense body parameters, which is their hypothesis (§4.1).
- [V] ByT5 wins every English generation task at every size. At Small, GEM-XSum BLEU is 6.9 → 9.1 (Table 3).
- [V] Heavy-encoder ablation: going to 36/12 gains ByT5 +2.9/+4.8/+5.2 on XNLI/TyDiQA/XSum, against only +0.4/+1.8/+0.7 for mT5 (§6.2, Table 8). The authors cite Wies et al. (2021): "models with tiny vocabularies benefit from additional depth".
- [V] A 47,198-character vocabulary (CharT5, 11% vocabulary parameters) is slightly worse than ByT5 on all three ablation tasks: XNLI 79.0 vs 79.7, TyDiQA 87.6 vs 87.7, XSum 11.2 vs 11.5 (§6.4, Table 8).
- [V] Span length: 20 bytes is best for XNLI and 40 is best for generation. Short 3-byte spans are worse on generation (XSum 10.2 vs 11.5) (§6.3, Table 8).
- [V] ByT5 needs ~1.2× more operations for pre-training and processes ~0.75× as many sequences per second. Inference is 3.7–6.4× slower on GEM-XSum and 6.4–9.5× on XNLI (§7, Tables 9–10).
- [V] mT5's SentencePiece compresses mC4 at 4.1 bytes/token overall, so at a fixed token budget ByT5 sees ~4× less text (§3.2).
- [V] Robustness to learnable noise: random case costs mT5 −25.7 (XNLI) and −14.3 (TyDiQA), against ByT5's −1.5 and −0.2 (§5, Table 6).
- [P] Across languages, a *higher* SentencePiece compression rate tends to favour mT5 and a lower one favours ByT5. No robust trend was found with morphology, script or data availability (§4.3, Fig. 3).
- [P] "Byte-level models may be more data efficient learners" is inferred from beating mT5 after seeing 4× less text at equal tokens. That is not a controlled data-efficiency test, since ByT5 also spends ~1.2× the FLOPs (§8).

## Verified quotes
> "Small 300M 85% 512 / 1024 Base 582M 66% 768 / 2048 Large 1.23B 42% 1024 / 2816 XL 3.74B 27% 2048 / 5120 XXL 12.9B 16% 4096 / 10240"

> "“Vocab” shows the percentage of vocabulary-related parameters, counting both the input embedding matrix and the decoder softmax layer."

> "For example, the vocabulary and softmax output matrices in the mT5-Base model amount to 256 million parameters, or about 66% of the total parameter count."

> "75.6 83.0 87.6 88.7 90.7 80.5 85.3 87.0 87.9 90.1"

> "60.2 72.5 81.9 84.7 89.2 67.8 74.0 80.4 83.2 88.6"

> "we find ByT5 beats mT5 at the Small and Base sizes, but mT5 has the advantage at larger sizes"

> "The strong performance of ByT5 at smaller sizes likely stems from the large increase in dense parameters over mT5."

> "6.9 8.4 10.1 11.9 14.3 9.1 11.1 11.5 12.4 15.3"

> "However, the gains (+0.4, +1.8, +0.7) are much smaller than those of ByT5 (+2.9, +4.8, +5.2)."

> "In concurrent work, Wies et al. (2021) also observe that models with tiny vocabularies benefit from additional depth."

> "We suspect a heavy encoder may be particularly important in vocabulary-free models as the encoder stack must stand in for the missing high-capacity token embedding matrix"

> "ByT5-Large (1.23B) mT5-Large (1.23B) 79.7 81.1 87.7 85.3 11.5 10.1"

> "(e) ByT5-Large-Span3 (f) ByT5-Large-Span40 79.4 78.9 87.4 88.3 10.2 12.6"

> "(g) CharT5-36/12-1.23B 79.0 87.6 11.2"

> "The resulting proportion of vocab-related parameters is 11% (compared to 42% for mT5-Large and 0.06% for ByT5-Large)."

> "Across all model sizes, ByT5 requires ∼1.2× more operations, resulting in ∼0.75× as many sequences per second."

> "is 3.7 to 6.4 times slower than mT5, while on XNLI zero-shot classification it is 6.4 to 9.5 times slower."

> "we have an overall compression rate of 4.1 bytes per SentencePiece token."

> "given a fixed input sequence length and number of training steps, the model will be exposed to roughly 4× less actual text during pre-training."

> "rANdOm CaSE (often used as an affective device on social media7 ) is hugely detrimental to mT5, with losses of −25.7 and −14.3 points, while ByT5 only drops by −1.5 and −0.2 points."

> "languages with a higher SentencePiece token compression rate (e.g. Thai and Telugu) tend to favor mT5, whereas those with a lower compression rate (e.g. Indonesian and Vietnamese) tend to favor ByT5."

> "This suggests that bytelevel models may be more data efficient learners."

> "Specifically, we set our mean mask span length to 20 bytes"

## Methods and evidence
- Data / setting: mC4 (100+ languages), span-corruption encoder-decoder (T5 family), 1M steps × 2^20 tokens, length 1024, single pass. Five sizes, 300M–12.9B, parameter-matched to mT5 with a d_ff/d_model ratio of about 2.5.
- Baselines: mT5 at each size (same data and steps; SentencePiece 250k vocabulary). Ablations at Large: matched layer width (668M), balanced and heavy-decoder splits, heavy-encoder mT5, span 3 and 40, CharT5.
- Evaluation: GLUE/SuperGLUE, GEM-XSum, TweetQA, DROP, XTREME (6 tasks in three transfer settings), Dakshina, SIGMORPHON G2P and inflection, and five synthetic noise schemes. Best validation checkpoint per task. **Single pre-training run per model and no variance reported.**
- Artifacts: models, code and data released (github.com/google-research/byt5).

## Limitations and caveats
- Conceded: extra compute (+33% pre-training wall time, up to ~10× slower inference). Slightly worse English classification above 1B. More fine-tuning steps needed on some tasks.
- Not conceded: the parameter match is against a **250k multilingual vocabulary**, where 85% of mT5-Small is embeddings. "Bytes beat subwords at small scale" is really "a 300M model with 15% body parameters loses to one with 99.7%". The test does not tell us how bytes compare with a *small* subword vocabulary. CharT5, the one mid-point with 11% vocabulary parameters, is close behind ByT5.
- Not conceded: best-checkpoint selection on validation, with single runs and no seeds, for gaps that are often under 1 point at Large+.
- The data-efficiency claim is not isolated from compute: ByT5 spends ~1.2× FLOPs per token on 4× less text.
- Scale range validated: 300M–12.9B total params, ~1T tokens, single epoch, multilingual natural language. No code, no formal language, no repetition. The smallest model is ~6× SCMD's pilot.

## Contradictions and tensions
- [[chung2025exploiting]] (App. E), [[pearce2024reconciling]], [[tang2024pangu]]: **consistent, and the strongest parameter-matched datum in the KB for "embedding parameters are worth less than body parameters at small total size".** The subword/byte gap closes and reverses as mT5's vocabulary share falls from 85% to 42%. Mirrored in chung's note.
- [[huang2025over]]: Huang finds a large *output* vocabulary hurts small models. ByT5's 256-way softmax against mT5's 250k-way is the extreme case of that manipulation, but it is confounded with the input side and with sequence length.
- [[tao2024scaling]]: Tao's compute-optimal vocabulary at small budgets is small but not bytes. ByT5's 1.2× FLOPs per token and 4× length show the other side of that trade-off. Bytes minimise vocabulary parameters and maximise sequence cost.
- [[goldman2024unpacking]]: both find character-level input worse than subword at matched *tokens*: in Goldman's CHAR arm, and in ByT5's weaker classification at larger sizes and its slowdown. But ByT5 at matched *parameters* with a heavy encoder recovers or wins at small size. Goldman does not re-balance depth or span length for its character arm, which may explain part of its CHAR penalty.
- [[chai2024tokenization]]: the controlled version of Chai's robustness claim. Byte models are far more robust to case and noise.
- **Plan row 11 ("Byte-level may beat subword at small scale or on noisy/symbol-heavy text"):** confirmed in form, re-attributed in mechanism. Byte-level wins at 300M–582M parameter-matched, but against a baseline that spends 85%/66% of its parameters on a 250k vocabulary. The evidence supports Q3's "embedding tax" more than bytes per se. For a 16k tied vocabulary (~18% of a 47M model), the relevant comparison is CharT5-like and was close. The price is ~4× sequence length, ~1.2× FLOPs and a need for a deeper encoder and longer mask spans. That is heavy for SCMD, whose encoder is already the length bottleneck. **Transferable design facts:** tiny vocabularies want a deeper encoder, and finer units want longer masked spans (ByT5 20–40 bytes vs T5's 3 tokens). The second bears on masking granularity in masked diffusion.
- [[wies2021which]] (round 3): **scopes the 'tiny vocabularies want depth' fact.** Wies proves and measures that depth gains an extra advantage only when the embedding rank r = min(d, V) is below the width. ByT5's 259-way vocabulary at d_model 1472+ is deep in that regime. A 2k vocabulary at d ≈ 512–768 is not (r = d), so the heavy-encoder lesson does not transfer to V > d. The span-length lesson is a separate claim and is untouched.
- (round 3) [[bunzeck2024small]] (COLING 2025, T3) agrees in direction at a much smaller scale: 15M Llama character models (V≈260–360) come within ~1.4 BLiMP points of a 58M 16k-subword BabyLlama. Unlike ByT5 it is not parameter-matched (the character model is 4× smaller), there is no depth rebalancing, and it is a single seed.

## Open questions
- Is there a parameter-matched byte vs small-subword (8k–32k) comparison below 200M? Wies et al. (2021) is the lead.
- Does the span-length finding carry over to masked diffusion, where the masking schedule rather than a span length sets granularity?
- ReProver uses ByT5 for Lean premise retrieval and tactic generation. Is there a Lean-specific byte vs subword comparison?

## Leads for next round
- term: token-free models; vocabulary-related parameter share; heavy encoder / light decoder; mean noise span length for byte denoising; hash embeddings; down-sampling (Charformer, CANINE).
- cited: Wies et al. 2021 (tiny vocabularies benefit from depth; cited in §6.2) — **priority lead for Q3**; Choe et al. 2019 (byte LMs match word-level perplexity at the same parameter budget); Clark et al. 2021 (CANINE); Tay et al. 2021 (Charformer); Durrani et al. 2019 (character models more robust to noise across tagging tasks); Shaham & Levy 2021 (MT from non-English with characters).
- author: Linting Xue, Noah Constant, Rami Al-Rfou (byte-level LMs).

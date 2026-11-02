# bunzeck2024small — Small Language Models Also Work With Small Vocabularies: Probing the Linguistic Abilities of Grapheme- and Phoneme-Based Baby Llamas

Bastian Bunzeck, Daniel Duran, Leonie Schade, Sina Zarrieß (Bielefeld University)
COLING 2025 (Proceedings of the 31st International Conference on Computational Linguistics, pp. 6039–6048, per ACL Anthology 2025.coling-main.404; the arXiv text read carries no venue header) · arXiv:2410.01487 · `pdf/bunzeck2024small.pdf`

**Tier: T3** — peer-reviewed (COLING 2025) and released (models and datasets on Hugging Face), but with a notable methodological weakness for the claim this KB cares about. The only subword comparison is an off-the-shelf **58M, 16k-vocabulary BabyLlama** (a distilled model from a different recipe) against four **15M** character models. Everything is a single seed with no variance. The abstract's "phoneme-based models almost match grapheme-based models" is contradicted by the lexical-decision row (68.20% vs 99.00%). The authors themselves call the results "preliminary" and a "proof-of-concept".
**Relevance: 1** — Q5 at the far small-V end (V≈260–360 vs 16k) and in a smaller model (15M). Natural English, autoregressive, 5 epochs; nothing on code, formal language, masked objectives or V≈2k.
**Read:** full text (§1–6, Limitations, App. A–B)

## Summary
Four small Llama models (≈15M params: 8 layers, 8 heads, d=512, context 64) are trained for five epochs on the BabyLM 2024 100M data set with character-level vocabularies. Two use graphemes (≈360 symbols) and two use G2P-converted phonemes (≈260 symbols), each with and without whitespace. They are evaluated on BLiMP, the BLiMP supplement, a new wuggy-based lexical-decision task, and rhyme and child-age probes, against the BabyLM 2024 BabyLlama baseline (16k subword vocabulary, 58M params). The grapheme model scores 71.69% on BLiMP against BabyLlama's 73.10%, is far better on lexical decision (99% vs 69%), and loses on the BLiMP supplement (52–56% vs 60.6%). Phoneme models trail grapheme models on syntax and badly on lexical decision, but tie on the phonetic probes. Removing whitespace hurts syntax and helps some lexical/phonological scores.

## Key points
- [V] Models: ≈15M params, 8 layers, 8 heads, embedding 512, context 64, trained 5 epochs on the 100M BabyLM 2024 data (§3.1, App. A.1).
- [V] Vocabularies: grapheme ≈360, phoneme ≈260 (unit types = unique characters or IPA symbols of the corpus). Baseline BabyLlama: subword, V=16,000, 58M params (§3.1).
- [V] Table 2, in the order grapheme / grapheme-no-ws / phoneme / phoneme-no-ws / BabyLlama. BLiMP 71.69 / 68.88 / 66.90 / 64.88 / 73.10. BLiMP supplement 52.30 / 56.28 / 55.42 / 54.13 / 60.60. Lexical decision 99.00 / 99.10 / 68.20 / 63.80 / 69.00. Rhyme 88.50 / 91.50 / 85.00 / 78.49 / 92.50. Age 60.50 / 58.90 / 61.10 / 57.80 / 60.90 (Table 2).
- [P] Direction of results: the subword baseline is best on BLiMP (+1.4 over grapheme), the BLiMP supplement (+4.3 to +8.3) and rhyme (+1.0). Character models win lexical decision by ~30 points and tie on age. Graphemes beat phonemes except on age. So the headline "small models also work with small vocabularies" holds for the syntactic benchmark to within ~1.4 points, against a baseline with ~4× the parameters (Table 2, §4).
- [V] The authors concede the supplementary phenomena: character models "only perform slightly above chance" (§4).
- [P] The subword comparison is not controlled. BabyLlama differs in parameters (58M vs 15M), in training recipe (knowledge distillation from an ensemble of teachers, per its citation), and its context length and epoch count are not reported here. There is no subword model at 15M and no character model at 58M (§3.1).
- [P] Lexical decision compares perplexities of a word and a nonce word. For a subword model the two strings are split into different numbers of tokens, and the per-token normalisation is not stated, so the 99% vs 69% gap may be partly a tokenization artefact of the metric (§3.2).
- [V] The abstract's "phoneme-based models almost match grapheme-based models in standard tasks and novel evaluations" against Table 2's lexical decision (68.20 vs 99.00) and BLiMP (66.90 vs 71.69): claims exceed evidence.

## Verified quotes
> "All models are comparatively “small” (approx. 15M parameters)."

> "are trained on the same 100Mtoken BabyLM 2024 data set"

> "For the grapheme-based models, this adds up to a vocabulary size of approx. 360."

> "For the phoneme models, the vocabulary size is approx. 260 (including “noise” like emojis and other irrelevant characters)."

> "which uses regular subword tokenization (vocab. size of 16.000) and has almost four times more parameters (58M) than our models."

> "8 hidden layers, 8 attention heads, an embedding size of 512 and a short context size of 64."

> "We train all models for five epochs."

> "BLiMP BLiMP supplement Lexical decision task Rhyme prediction Age prediction"

> "Grapheme model Grapheme model, no whitesp. Phoneme model Phoneme model, no whitesp. BabyLlama"

> "71.69% 52.30% 99.00% 88.50% 60.50%"

> "68.88% 56.28% 99.10% 91.50% 58.90%"

> "66.90% 55.42% 68.20% 85.00% 61.10%"

> "64.88% 54.13% 63.80% 78.49% 57.80%"

> "73.10% 60.60% 69.00% 92.50% 60.90%"

> "We find a WER of 5.8% (tokens=363, errors=21)."

> "On the supplementary phenomena, the subword-based model achieves the best score, whereas our models only perform slightly above chance."

> "The most striking result is that the subword-based BabyLlama does not generally perform better on linguistic benchmarks than character-based models."

> "We further show that phoneme-based models almost match grapheme-based models in standard tasks and novel evaluations."

> "The deletion of white spaces has a negative effect on syntactic evaluations"

> "Several conclusions follow from our current, preliminary results"

## Methods and evidence
- Data / setting: BabyLM 2024 100M data (English, developmentally plausible text), graphemes as-is or G2P-converted with Gi2Pi (WER 5.8% on a 363-token manual check), each with and without whitespace. Llama architecture, 15M params, context 64, 5 epochs. Autoregressive.
- Baselines: the BabyLM 2024 BabyLlama baseline (58M, 16k subword), taken off the shelf rather than retrained.
- Evaluation: BLiMP / supplement / lexical decision by perplexity preference in minimal pairs; rhyme and age by linear probes on sentence embeddings with 10-fold cross-validation. One training run per model; no variance.
- Artifacts: all four models and the derived datasets (phoneme BabyLM, PhonemeBLiMP, wug words, rhyme sentences) on Hugging Face.

## Limitations and caveats
- Conceded: G2P tool and transcription choices; decoder-only architecture; limited phonological benchmarks; "preliminary" results.
- Not conceded: the character vs subword comparison changes parameters (4×), training recipe (distillation) and vocabulary at once. The paper cannot say whether the small vocabulary or the small model causes any of the differences.
- Not conceded: lexical decision by perplexity is not tokenization-neutral, since token counts differ between real and nonce words under a subword tokenizer.
- Scale validated: 15M params, V≈260–360 vs 16k, 100M words, 5 epochs, English, autoregressive, context 64. None of this reaches 50–100M params, V≈2k, code/Lean, masked diffusion or ~100 epochs.

## Contradictions and tensions
- [[xue2022byt5]]: agrees in direction (byte/character units are competitive at small scale), but ByT5 was **parameter-matched** against mT5 and needed a deeper encoder. Here the character model is 4× *smaller* than its comparator and no depth is rebalanced, so the two support "small V is viable at small scale" by different, and differently confounded, designs.
- [[goldman2024unpacking]]: its CHAR arm loses to subword at matched tokens. This paper's character model nearly ties a larger subword model on BLiMP at matched *data*. The settings differ (matched tokens vs matched corpus; different tasks), so this is a tension, not a contradiction.
- [[gowda2020finding]], [[tao2024scaling]]: small data favours small V. Consistent in spirit (100M words is small data), but this paper never varies V at fixed model size, so it adds no sizing evidence.
- [[chirkova2023codebpe]]: its 2K arm at ~100M on code is a far better proxy for this regime than this paper's 360-symbol English models.
- **Plan row B2 ("Direct small-LM evidence for grapheme/character-level units"): weakly supports, does not size.** At 15M params with V≈360 on 100M English words, a character vocabulary does not collapse an autoregressive LM. It comes within ~1.4 points of a 4×-larger 16k-vocab model on BLiMP, wins lexical decision, and loses on the BLiMP supplement. It is an existence proof that tiny V is workable at small scale. It is not a controlled V comparison and says nothing about 2k vs 16k.

## Open questions
- Would a 15M subword model trained with the same recipe beat or lose to the character model? That is the missing control.
- Does the lexical-decision advantage survive per-character (byte-fair) normalisation of the perplexity comparison?
- For the regime: this is an extrapolation in every axis — 15M vs 50–100M, V≈360 vs ~2k, English vs de Bruijn Lean, AR vs masked diffusion, 5 vs ~100 epochs. The only transferable reading is weak and directional: going far below 16k did not break a small model's syntactic competence, so a ~2k vocabulary is not ruled out by small-model evidence. The one axis where it is informative at all is that removing boundary markers (whitespace) hurt syntax. That weakly argues for keeping explicit structure tokens (layout, binder, application boundaries) in a small Lean vocabulary rather than dropping them.

## Leads for next round
<!-- Concrete handles for round N+1: terms of art you had not searched, named methods, datasets,
     benchmarks, authors/groups, specific cited works (with the reference number from the paper). -->
- term: tokenization-free / character-level LMs at BabyLM scale; phoneme LMs; lexical decision as a tokenization probe.
- cited: Bunzeck et al. 2024, "Graphemes vs. phonemes: battling it out in character-based language models" (BabyLM @ CoNLL 2024); Goriely et al. 2024, "From Babble to Words" (BabyLM @ CoNLL 2024); Hahn & Baroni 2019 (TACL, character RNNs on unsegmented text); Cao 2023 (ACL, best recipe for character-level encoder-only models); Timiryasov & Tastet 2023 (BabyLlama, distillation — the baseline's recipe).
- follow-up (web search, unread): arXiv 2504.03338, "BabyLM's First Words: Word Segmentation as a Phonological Probing Task".
- author: Bastian Bunzeck, Sina Zarrieß (Bielefeld); Zébulon Goriely, Paula Buttery (Cambridge).

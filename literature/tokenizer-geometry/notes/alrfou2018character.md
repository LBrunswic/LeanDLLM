# alrfou2018character — Character-Level Language Modeling with Deeper Self-Attention

Rami Al-Rfou, Dokook Choe, Noah Constant, Mandy Guo, Llion Jones (Google AI Language)
AAAI 2019 (the text carries the AAAI 2019 copyright line) · arXiv:1808.04444 (v2 read) · `pdf/alrfou2018character.pdf`

**Tier: T2** — peer-reviewed at AAAI. The setup is fully specified (depth, width, heads, dropout, optimiser, steps, batch). It set state of the art on text8 and enwik8 and is cited as a character-LM benchmark by [[xue2022byt5]]. Against that: every number is a single run with no variance; the ablations reuse T64's hyperparameters without retuning; and the depth claim (T12 → T64) is **confounded with a 5.3× increase in parameters** at fixed width. The abstract's claims match the tables (1.13 bpc text8, 1.06 bpb enwik8), so `claims_exceed_evidence` is false. The only overreach is the implied attribution of the gain to depth rather than to size.
**Relevance: 2** — Q5 (the cost side of V → very small: what depth, auxiliary losses, context length and dropout a sub-d vocabulary needs; data repetition at hundreds of passes). It answers plan row A4. A 2k vocabulary is far above character level, so most of this paper's recipe bears on SCMD only by contrast.
**Read:** full text (all sections, Tables 1–6, Figs. 1–7).

## Summary
A causal Transformer with no recurrence and a fixed 512-character context is trained on character and byte data. The final model, T64, has 64 layers at width 512 with 2 heads per layer, FFN 2048, a 256-way byte softmax and learned per-layer positional embeddings. Dropout is 0.55, because its ~235M parameters exceed text8's 90M training characters. It reaches 1.13 bpc on text8 and 1.06 bpb on enwik8, both state of the art at the time. A 12-layer, 41M model (T12) already beats the LSTMs at 1.18 bpc. The authors found models deeper than ~10 layers hard to train. They made depth trainable with three auxiliary losses: prediction at every sequence position, prediction from every intermediate layer (dropped progressively over the first half of training), and prediction of a second future character (weight 0.5). The ablation at 64 layers attributes most of the benefit to all-position losses and intermediate-layer losses. At the lm1b scale the byte model still trails a word-level model badly: 40.6 vs 23.7 word perplexity.

## Key points
- [V] Headline: a 64-layer Transformer with fixed context reaches 1.13 bpc on text8 and 1.06 on enwik8. "To get good results at this depth", auxiliary losses at intermediate layers and positions are "important" (Abstract).
- [V] **Depth was hard without the auxiliary losses:** "training a network deeper than ten layers" was "challenging, with slow convergence and poor accuracy" (Auxiliary Losses).
- [V] T64 shape: 64 layers, two heads per layer, hidden 512, filter 2048, sequence length 512 (Experimental Setup). Output: "logistic regression layers over the full 256 outputs". text8 has 27 unique characters and enwik8 has 205 unique bytes (Datasets, Experimental Setup).
- [V] T64 parameter count: ~235M ("larger than the number of characters in the text8 training corpus"), 219M at inference (Table 1). Dropout 0.55; momentum 0.99; LR fixed at 0.003; 4M steps × batch 16. The best checkpoint came at ~2.5M steps, 175 h on one TPU v2 (Experimental Setup, Evaluation).
- [V] T12: 12 layers, **41M parameters** (44M in training), 8M steps, dropout 0.2, **1.18 bpc** text8 test. That already beats the ~45M LSTMs (mLSTM 1.27) and mLSTM with dynamic evaluation (1.19) (Results, Table 1).
- [V] Auxiliary-loss schedule. Intermediate layer l stops contributing after l/2n of training, so all intermediate losses are gone at the halfway point. Extra future targets get weight 0.5. The intermediate-position losses are added without decay (Auxiliary Losses).
- [V] Ablation of T64 on text8 dev, ctx 512, single runs with hyperparameters reused: baseline 1.062. Without Multiple Positions 2.482 (Δ1.420); without Intermediate Layer Losses 1.158 (Δ0.096); without per-layer positional embeddings 1.069 (Δ0.007); without Multiple Targets 1.068 (Δ0.006); SGD 1.065 (Δ0.003) (Table 4).
- [V] Context matters for characters: text8 test bpc 1.34 / 1.26 / 1.20 / 1.16 / 1.13 at contexts 32 / 64 / 128 / 256 / 512 (Table 2).
- [V] The cost of V → bytes at scale: on lm1b, word-level (Józefowicz et al.) reaches 23.7 ppl against T64's 40.6 (1.03 bpb). The authors call it "a gap in performance between the two classes of language models" (Table 5).
- [V] enwik8 test bpb: T12 1.11 and T64 1.06, against FS-LSTM-4 1.25, mLSTM 1.24, cmix v13 1.23 and mLSTM+dynamic eval 1.08 (Table 3).
- [P] "Multiple Positions", the largest ablation effect, means scoring every position rather than only the last. The authors themselves note this is "standard practice in RNNbased approaches". It is an auxiliary loss only relative to their last-position-only baseline (Multiple Positions paragraph).

**Derived for the regime (this reader's arithmetic, not the paper's):**
- [P] **Repetition.** 4M steps × 16 × 512 = 32.8B position-visits over 90M training characters is ~364 passes. The best checkpoint (~2.5M steps) is ~228 passes. T12's 8M steps would be ~728 passes, but its best checkpoint is not reported. **A Transformer trained usefully at hundreds of passes over a ~90M-symbol corpus, with dropout 0.55 at 235M parameters and 0.2 at 41M.** That is far more repetition than the only multi-epoch arm SYNTHESIS.md lists ([[huang2025over]], 10 epochs), and it bears on SCMD's ~100 epochs. Note that these are random windows with passes counted as position-visits, and the task is character LM rather than Lean.
- [P] **Depth vs size.** T12 → T64 moves text8 test bpc 1.18 → 1.13 (−0.05) while inference parameters grow 41M → 219M (5.3×) at the same width 512. Removing intermediate-layer losses from T64 costs +0.096 bpc on dev, about twice the whole T12 → T64 gain, though on a different split. So a 64-layer model without that loss may well not beat T12. The paper does not run that comparison.
- [P] **Parameter accounting.** Per-layer positional embeddings are 512 × 64 × 512 ≈ 16.8M parameters, bought for a 0.007 bpc gain. Training-only classifier parameters are ~16M (235M − 219M).
- [P] **Rank regime.** A 256-way softmax (27 or 205 symbols used) at d = 512 is squarely in [[wies2021which]]'s r < d regime. The need for depth here is the vocabulary bottleneck's predicted symptom. A 2k vocabulary at d = 512–768 is not in that regime.

## Verified quotes
> "we show that a deep (64-layer) transformer model (Vaswani et al. 2017) with fixed context outperforms RNN variants by a large margin, achieving state of the art on two popular benchmarks: 1.13 bits per character on text8 and 1.06 on enwik8."

> "To get good results at this depth, we show that it is important to add auxiliary losses, both at intermediate network layers and intermediate sequence positions."

> "Copyright © 2019, Association for the Advancement of Artificial Intelligence (www.aaai.org)."

> "In initial experiments, we found training a network deeper than ten layers to be challenging, with slow convergence and poor accuracy."

> "If there are n layers total, then the lth intermediate layer stops contributing any loss after finishing l/2n of the training. This schedule drops all intermediate losses after half of the training is done."

> "The losses of the extra targets get weighted by a multiplier of 0.5 before being added to their corresponding layer loss."

> "We add these losses during training without decaying their weights."

> "predicting over all sequence positions is standard practice in RNNbased approaches"

> "with 64 transformer layers and each layer using two attention heads. Each transformer layer has a hidden size of 512 and a filter size of 2048. We feed our model sequences of length 512."

> "The prediction layers are logistic regression layers over the full 256 outputs (the number of unique bytes)."

> "a minimal character vocabulary of 27 unique characters"

> "There are 205 unique bytes in the dataset."

> "we split the data into 90M characters for train, 5M characters for dev, and 5M characters for test."

> "The model has approximately 235 million parameters, which is larger than the number of characters in the text8 training corpus."

> "To regularize the model, we apply dropout in the attention and ReLU layers with a probability of 0.55."

> "We use the momentum optimizer with 0.99 momentum. The learning rate is fixed during training to 0.003. We train our model for 4 million steps, with each step processing a batch of 16 randomly selected sequences."

> "Our best model is achieved after around 2.5 million steps of training, which takes 175 hours on a single Google Cloud TPU v2."

> "we also train a smaller model (T12) with 41M parameters. This model consists of 12 layers, and trained for 8M steps, with a reduced dropout rate of 0.2."

> "Our smaller model still outperforms previous models, achieving 1.18 bpc on the test dataset."

> "Increasing the depth of the network from 12 layers to 64 improved the results significantly, with the auxiliary losses enabling the training to better utilize the depth of the network."

> "44 41 235 219"

> "1.43 1.36 1.29 1.27 1.27 1.18 1.13 - 1.19"

> "1.25 1.34 1.17 1.26 1.12 1.20 1.09 1.16 1.06 1.13"

> "1.25 1.24 1.23 1.11 1.06 1.08"

> "1.062 2.482 1.158 1.069 1.068 1.065"

> "1.420 0.096 0.007 0.006 0.003"

> "The biggest win comes from adding multiple positions and intermediate layers losses."

> "For the ablation experiments, we reuse the hyperparameters from our best model to avoid a prohibitively expensive parameter search for each ablation."

> "the model learns a unique 512-dimensional embedding vector for each of the L context positions within each of N layers"

> "bpb 1.03 ppl 23.7 40.6"

> "On the test dataset, T64 achieves 0.85 bpb."

> "Table 5 shows a gap in performance between the two classes of language models."

## Methods and evidence
- Data / setting: text8 (27 characters; 90M/5M/5M split), enwik8 (205 unique bytes; 90M/5M/5M), lm1b (standard split, UNK-replaced; dropout 0), and enwik9 for generation samples (0.85 bpb). Causal decoder-only Transformer, random 512-character windows, no state passed across batches.
- Baselines: published LSTM variants (LSTM, BN-LSTM, HM-LSTM, RHN, mLSTM, FS-LSTM-4), cmix v13, and mLSTM with dynamic evaluation (not used by T64). A word-level lm1b model (Józefowicz et al. 2016).
- Evaluation: best dev checkpoint (evaluated every ~10k steps), then test. One run per configuration, no variance. The ablation is on dev only.
- Artifacts: tensor2tensor is referenced. No specific model release is stated in the text.

## Limitations and caveats
- Conceded: inference is expensive, since each character recomputes the full 512 context. The byte model is far behind the word-level one on lm1b.
- Not conceded: depth and parameter count move together (T12 at 41M vs T64 at 219M, same width). The paper never trains a 64-layer model at 41M, nor a wide 12-layer model at 219M. "Depth helps" is not isolated from "size helps".
- Not conceded: "Multiple Positions" (Δ1.420) is the ordinary all-position LM loss relative to a last-position-only baseline. Any objective that scores every position gets it for free, so the headline ablation says little about auxiliary losses in the modern sense. Only intermediate-layer losses (Δ0.096) are a genuinely extra device.
- Not conceded: single runs with hyperparameters inherited from the full model. The small Δs (0.003–0.007) are within plausible seed noise.
- Scale validated: 41M–235M, causal AR, byte/character vocabularies (27–256 symbols) at d = 512, English Wikipedia text, hundreds of passes over 90M characters [d]. No subword vocabulary, no masked objective, no code or formal language.

## Contradictions and tensions
- [[wies2021which]]: **consistent.** V ≤ 256 ≪ d = 512 is the rank-bottlenecked regime, where depth is predicted to pay. Wies explains *why* this model had to be 64 layers deep, and why a V > d model would not need to be.
- [[xue2022byt5]] (shares authors Al-Rfou and Constant): consistent. The byte-level encoder-decoder also needed a heavier (deeper) encoder and longer spans. ByT5's parameter-matched win at small sizes contrasts with this paper's lm1b gap (40.6 vs 23.7 ppl). ByT5 compares against a 250k-vocabulary baseline at matched parameters, while this paper compares against a word-level model with no size match stated.
- [[goldman2024unpacking]]: consistent on the cost side. Character tokenization loses to subword at matched tokens, more so for small models.
- [[ding2019call]]: nuance. In low-resource MT a 6-layer Transformer at d = 512 is fine at the character level (best in 2 of 8 directions), while the 2-layer model pays ~1.35 BLEU. Moderate depth suffices there. Al-Rfou's >10-layer difficulty concerns a much deeper stack trained as an LM.
- `[[references:levine2020depthwidth]]`: at small parameter counts a network can be too deep. Al-Rfou's T12 (41M) winning over LSTMs while T64 needs aux losses to train is consistent with a depth threshold that tooling and losses shift.
- **Plan row A4 ("What a character-level LM needs (depth, auxiliary losses) — the cost side of V→small"): answered.** A 256-way model at d = 512 needed more than 10 layers to be competitive, 64 layers (235M train / 219M inference) for state of the art, and intermediate-layer losses (Δ0.096 bpc) to train that depth. It needs ~512 characters of context and still trails word-level by 40.6 vs 23.7 ppl at lm1b. **These costs belong to V ≪ d.** A 2k vocabulary at d ≈ 512–768 avoids them per [[wies2021which]], so this row moves the lower bound on a sensible V: below ~d, costs like these appear. It does not argue against 2k.

## Open questions
- Does a 64-layer model without intermediate-layer losses beat T12 at all? The ablation suggests it might not; this is derived and cross-split.
- Do intermediate-layer (deep-supervision) losses help a *masked-diffusion* denoiser, where every masked position is already scored? The transferable part of this paper is the intermediate-layer loss, not the all-position loss.
- How does dropout 0.55 at >1 parameter per training symbol compare with the regularisation SCMD uses at ~100 epochs?
- **For the regime:** at ~2k vocabulary and d ≈ 512–768, a Lean action model is **not** in the regime this paper had to fight. V > d, so [[wies2021which]]'s bottleneck is absent, and the 64-layer-plus-auxiliary-losses recipe is a response to V ≪ d. What does transfer is by analogy, not at comparable scale: (i) intermediate-layer prediction losses make much deeper stacks trainable, relevant only if SCMD goes well past ~10 layers; (ii) a Transformer can be trained usefully over hundreds of passes of a ~90M-symbol corpus with heavy dropout, which is encouraging for ~100 epochs over 21M tokens; (iii) the cost of going too small in V is real sequence length (bpc keeps improving up to 512 characters of context) and a large quality gap to word-level models at scale. A 2k vocabulary sits between these extremes and pays neither cost fully.

## Leads for next round
- term: deep supervision / intermediate-layer losses; multi-token (multiple-target) prediction; per-layer positional embeddings; dynamic evaluation.
- cited: Choe et al. 2019 (via [[xue2022byt5]]: byte LMs can match word-level perplexity at the same parameter budget — the direct counter to this paper's lm1b gap); Józefowicz et al. 2016 (Exploring the limits of LM; character/word hybrids); Krause et al. 2017 (dynamic evaluation); Mujika et al. 2017 (Fast-Slow RNN); Khandelwal et al. 2018 (LSTM LMs use ~200 tokens of context).
- author: Rami Al-Rfou, Noah Constant (byte/character models: ByT5, CANINE lineage).

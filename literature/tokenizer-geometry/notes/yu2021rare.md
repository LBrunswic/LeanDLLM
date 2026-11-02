# yu2021rare — Rare Tokens Degenerate All Tokens: Improving Neural Text Generation via Adaptive Gradient Gating for Rare Token Embeddings

Sangwon Yu, Jongyoon Song, Heeseung Kim, Seong-min Lee, Woo-Jong Ryu, Sungroh Yoon (Seoul National University; Hyundai AIRS)
ACL 2022 (long) · doi:10.18653/v1/2022.acl-long.3 · arXiv:2109.03127 · `pdf/yu2021rare.pdf`

**Tier: T2** — peer-reviewed at ACL main. The mechanism experiment is clean: it freezes the rare-group embeddings, then separately detaches individual gradient terms, with full hyperparameters given. But **every result is a single run** (App. B), there is no code link, the headline gains are on per-group rare perplexity and isotropy while total perplexity is unchanged, and no independent replication is in this KB.
**Relevance: 2** — Q1 (rare and under-trained tokens as a training caveat); Q3 (tied embedding and output-softmax geometry at ~42M params with a 44k vocabulary); Gap 1 (the mechanism by which rare rows damage all rows).
**Read:** full text, including Appendices A–D and the hyperparameter table (Table 12).

## Summary
The paper asks *how* the representation degeneration problem arises during training, the problem being that token embeddings collapse into a narrow anisotropic cone. It splits the vocabulary by corpus frequency into frequent (30%), medium (50%) and rare (20%) groups, and trains a 6-layer, 42M-parameter Transformer LM on WikiText-103 with tied input and output embeddings. SVD snapshots show the rare group degenerating first, with the others following. Freezing the rare rows at initialisation raises isotropy I(W) from 0.293 to 0.739 and slightly lowers frequent-group perplexity. The authors then decompose the softmax gradient on a rare row into three parts: (a) pull toward contexts whose target is that token; (b) push away from contexts whose target is a *non-rare* token; (c) push away from contexts whose target is another rare token. Detaching (b) alone reproduces the benefit, so (b) is the cause. Their fix, AGG, gates term (b) (and term (c) for "very rare" tokens) in proportion to each token's recent frequency, with rare tokens grouped dynamically from a one-epoch counter. On a 358M GPT-2-medium LM it doubles I(W) and cuts rare-group perplexity 438.67 → 75.39 at an unchanged total perplexity of 15.51. It lifts word-similarity scores and adds ~1.4 BLEU on WMT14 En→De.

## Key points
- [V] Setting for the mechanism study: 6 layers, d=512, vocabulary 44,256, **42M parameters**, 40k steps, WikiText-103 (Table 12). The vocabulary is ~54% of the parameters [d: 44,256 × 512 = 22.7M of 42M]. Output softmax weights are the token embeddings (tied) (§2.1, §1).
- [V] Rare groups degenerate first and the others follow (Fig. 1, §3.1).
- [V] Freezing rare-token embeddings: total I(W) 0.293 → 0.739, frequent-group PPL 16.58 → 16.48, total PPL 20.77 → 20.78, while rare-group PPL explodes 813.76 → 3017.53 (Table 1).
- [V] Gradient-part ablation: detaching part (b) (rare row pushed away from non-rare contexts) drops rare PPL to ~66, versus 645.24 when only (c) is detached. The authors conclude (b) is "the bedrock cause" (Table 2, §3.3).
- [V] AGG on the 358M LM: rare PPL 438.67 → 75.39, total PPL 15.51 → 15.51 (unchanged), I(W) 0.377 → 0.813, rare-group unique predictions 91 → 345 (human 300) (Table 3).
- [V] Word similarity (Spearman ×100) improves, e.g. RG65 35.48 → 65.45 and MEN 33.57 → 55.13 (Table 6).
- [V] MT: WMT14 En→De BLEU 27.30 → 28.70 (base) and 28.40 → 29.81 (big), with a 37K shared BPE vocabulary (Table 7, §5.3).
- [V] All experiments are single runs on one A40 GPU (App. B).
- [P] Rare tokens are defined dynamically: a token is rare if its count over the last K steps (K = one epoch of steps) divided by K is below α ∈ {0.01…0.05}. A static group fixed after one epoch is worse (I(W) 0.752 vs 0.813) (§4.1, Table 9).
- [P] Hyperparameter sensitivity: past some α (a rare group that is too large), non-rare Uniq rises while I(W) and PPL worsen, which the authors call "another degeneration problem" (App. D).

## Verified quotes
> "We demonstrate that the specific part of the gradient for rare token embeddings is the key cause of the degeneration problem for all tokens during training stage."

> "Based on the appearance frequency in the training corpus, the 30%, 50%, and 20% tokens are assigned to the frequent, medium, and rare group."

> "rare groups degenerate first, as they emerge from the entire embedding distribution. Subsequently, other groups also start to degenerate, following the degeneration of the rare group."

> "Surprisingly, the PPL of frequent group tokens and overall I(W) improved by simply not training the rare token embeddings."

> "813.76"

> "3017.53"

> "0.739"

> "we conclude that part (b) of Eq. 4 is the bedrock cause for the degeneration problem."

> "Part (b) pushes away wr from the feature vectors whose target tokens are not rare."

> "645.24"

> "438.67"

> "75.39"

> "0.813"

> "The I(W) for all token embeddings increased over 2 times the baseline."

> "Our method achieves 1.4 and 1.41 BLEU score improvements on the machine translation task for the base and big baseline models."

> "All the experiments were conducted with a single GPU on our machine (GPU: NVIDIA A40) and from single run."

> "44256"

> "42M"

> "358M"

> "65.45"

> "55.13"

> "0.293"

> "16.58"

> "16.48"

> "20.77"

> "20.78"

> "65.76"

> "0.377"

> "3945 91"

> "4287 345"

> "7146 300"

> "35.48"

> "33.57"

> "27.30 28.40"

> "28.70 29.81"

> "0.752"

> "15.51"

> "32k"

> "The source and target sentences are encoded by 37K shared tokens based on byte-pair encoding"

> "we consider this phenomenon to be another degeneration problem, as the increase of Uniq with negative impacts on isotropy and likelihood does not imply improvement of text quality"

## Methods and evidence
- Data / setting: WikiText-103 (~103M words), BPE vocabulary 44,256, for the LM and the mechanism study; WMT14 En→De 4.5M pairs with 37K shared BPE for MT.
- Models: a 6-layer, d=512 decoder (42M) for the mechanism study; GPT-2-medium architecture (24 layers, d=1024, 358M) trained from scratch for 50k steps for the LM results; Transformer base/big for MT. Adam, weight decay 0.01, warmup 4k.
- Baselines: MLE; unlikelihood training (UL, Welleck 2020) and UL+AGG; for MT, CosReg (Gao 2019), Adv-MLE (Wang 2019) and SC (Wang 2020).
- Evaluation: per-frequency-group perplexity, Uniq (unique next-token predictions), isotropy I(W) = min/max of the partition function over the eigenvectors of WᵀW, word-similarity Spearman, BLEU. **Single run, no variance.** α tuned on the LM task (the split used for tuning is not stated beyond "validation perplexity").
- Artifacts: none linked in the text.

## Limitations and caveats
- **Scale.** The mechanism is shown at 42M/40k steps and the method at 358M/50k steps, both on WikiText-103, plus Transformer-base/big MT. That is AR LM and NMT on English text. The runs are implicitly multi-epoch, ~10–13 passes [d: 40k–50k steps × 32k max tokens per batch ≈ 1.3–1.6B tokens over WikiText-103's ~103M words; the paper states no epoch count and batches may be under-full]. So the mechanism is shown under moderate repetition, but not at ~100 epochs. There are no code or formal languages and no masked or bidirectional objective.
- **Claims vs tables.** The abstract says the experiments "quantitatively … verify the effectiveness of AGG". On the LM, total perplexity is *identical* (15.51 vs 15.51, Table 3), and freezing rare rows leaves total PPL flat (20.77 vs 20.78). The gains are in *rare-group* perplexity, isotropy, diversity (Uniq), word similarity and BLEU. The intro's "outperforms the baseline … in all tasks" holds only if tied total PPL counts as not-worse. I flag this mildly: the abstract does not quote a number that the tables contradict, so `claims_exceed_evidence` = false, but read "effective" as *on the rare tail and on embedding geometry*.
- Isotropy I(W) is treated as intrinsically desirable. Its link to downstream quality is argued from citations, not shown here beyond word similarity and BLEU.
- The rare-group PPL drop under freezing (b) is huge (813 → 66). That is plausibly because rare rows stop being pushed to a region of low logit, not because rare tokens are *learned* better, and the paper does not separate these.
- The frequency grouping is by corpus counts. With a much smaller vocabulary (e.g. 16k on 21M tokens), the "rare 20%" may be far less rare in absolute counts. The paper gives no absolute count threshold for when (b) dominates.

## Contradictions and tensions
- [[chung2025exploiting]] — **mechanism for** chung's finding that larger vocabularies raise loss on the rarest words (11.18 → 13.40 nats). Yu's part-(b) gradient is the tied-softmax mechanism by which a larger rare tail both under-trains itself and degrades the geometry of the frequent rows.
- [[huang2025over]] — consistent: huang finds a large *output* vocabulary hurts small models while a large input vocabulary does not. Yu locates the damage precisely in the output softmax gradient (the push term exists only because the rare row is a softmax class). With tied embeddings the input table inherits it, which is our setting.
- [[land2024fishing]] — land detects under-trained tokens post hoc. Yu shows rare rows are not merely *untrained* but actively pushed (term b). That is why, in a tied model, their rows move away from the mean and become detectable by cosine distance, the indicator land uses for tied models.
- [[provilkov2020bpe]] — BPE-dropout removes the separated rare cluster by exposing sub-units more often. AGG does it by gating the gradient. These are two routes to the same geometric symptom, and neither is compared with the other.
- [[gowda2020finding]] — Gowda measures the classifier-side symptom (rare-class recall falls as imbalance grows). Yu gives an embedding-side mechanism for it.
- **Plan row #6 ("Mechanism by which rare-token rows damage all embeddings; how it scales with V at fixed data"): mechanism answered, scaling not.** The mechanism is identified and ablated: the softmax gradient that pushes rare output rows away from non-rare contexts, shared through tied embeddings, degenerates the whole matrix. The paper does **not** vary V at fixed data, so "how it scales with V" is untested. The inference that a larger V at fixed 21M tokens enlarges the rare group and so the damage is ours, not the paper's.
- (round 3) [[godey2026lost]] (T3) is a second output-head mechanism that penalises large V at small d: the logit update through a rank-D head is rank ≤ 2D against a near-full-rank V−1 error. It is independent of the rare-row degeneration here, and the two papers do not test each other's mechanism.

## Open questions
- Under ~100 epochs, do "rare" tokens stay rare enough (per-step appearance < α) for term (b) to dominate? Exposure counts rise 100× but the per-step rate does not, so the dynamic criterion suggests yes.
- In a masked-diffusion denoiser the softmax is applied only at masked positions. Does that change the balance of (a) against (b) for rare rows?
- How do I(W) and the rare-group share behave for a 16k Lean BPE vs an 8k one at 47M tied parameters? This is measurable on existing checkpoints without retraining.

## Leads for next round
- term: "representation degeneration problem", "anisotropy", "narrow cone", "isotropy I(W) partition function", "frequency bias of embeddings", "stolen probability".
- cited: Gao et al. 2019 (representation degeneration, CosReg); Gong et al. 2018 FRAGE (frequency-agnostic embeddings); Demeter et al. 2020 "Stolen probability" (norm dominance in the softmax); Biś et al. 2021 "Too much in common" (embedding drift, also cited by land2024fishing); Wang et al. 2020 spectrum control (SC); Mu & Viswanath 2018 all-but-the-top; Ott et al. 2018 (under-estimation of rare tokens in NMT); Welleck et al. 2020 unlikelihood.
- author: Sungroh Yoon group (SNU).

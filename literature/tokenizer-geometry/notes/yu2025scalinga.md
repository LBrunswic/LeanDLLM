# yu2025scalinga — Scaling Embedding Layers in Language Models

Da Yu, Edith Cohen, Badih Ghazi, Yangsibo Huang, Pritish Kamath, Ravi Kumar, Daogao Liu, Chiyuan Zhang (Google)
NeurIPS 2025 (the archived arXiv v3 text carries the "39th Conference on Neural Information Processing Systems (NeurIPS 2025)" footer) 2025 · arXiv:2502.01637 · `pdf/yu2025scalinga.pdf`

**Tier: T2** — peer-reviewed at NeurIPS. The GPT-2 ablations are controlled (same architecture and tokens, parameter-matched baselines), and it compares against the concurrent over-tokenized transformer. Against that: the headline downstream margin is small (57.0 vs 56.8 average) and comes from single runs; only the K-sweep reports a three-seed average; code is promised, not released; nobody else has reproduced it yet.
**Relevance: 2** — Q2/Q3: it separates input-embedding capacity from the output vocabulary, and its Appendix D is a direct vocabulary sweep (32K–2M, 85M–708M non-embedding params) with a measured rare-row update-sparsity mechanism. The method itself (an offloaded n-gram table) targets inference cost, which is not our constraint.
**Read:** full text (main paper, App. A, B, D, F.1; E skimmed)

## Summary
SCONE adds a second input-embedding path for frequent n-grams ("f-grams", up to length K = 5) while keeping the token vocabulary, and so the output softmax, unchanged. During training the f-gram embeddings are produced by a separate transformer (A_f-gram) from the constituent token embeddings. This avoids a huge, sparsely updated table. At inference the outputs are precomputed into an off-accelerator lookup table. More f-grams (512K → 100M) and a larger A_f-gram both lower perplexity at fixed inference FLOPs. At 1T-token OLMo scale, 1B accelerator parameters + 1B f-grams slightly beat a 1.9B baseline. Appendix D motivates the design: growing the *token* vocabulary from 32K to 2M first improves and then worsens bits-per-character beyond ~512K, which the authors attribute to sparse updates of rare rows.

## Key points
- [V] Plain vocabulary scaling (GPT-2, BPE with cross-word merges following Tao et al., 85M/302M/708M non-embedding params, 80B tokens, six vocabularies 32,768–2,097,152): BPC first improves, then deteriorates; the deterioration begins past 512K (Intro; App. D, Fig. 8).
- [V] Update sparsity: over 100M training tokens, 97.6% of a 32K vocabulary's tokens get >100 updates, against 7.3% for a 2M vocabulary (§3.2; App. D, Fig. 9).
- [V] f-gram scaling at GPT-2 scale: 76M/340M/510M non-embedding (128M/419M/589M total) models trained for 80B tokens; with 100M f-grams the 419M and 589M models match or beat parameter-doubled baselines (759M, 1099M) (§4.1.2, Fig. 4).
- [V] Scaling A_f-gram: at 419M, a 170M A_f-gram lowers WikiText-103 perplexity 26.1 → 23.4 (beats the 589M baseline's 24.7); a 1020M A_f-gram gives 22.1, slightly worse than the 1099M baseline's 21.9, so returns diminish (§4.1.3, Fig. 6).
- [V] OLMo, 1T-token baselines vs 500B-token SCONE (FLOP-matched training): average zero-shot accuracy 53.7 (OLMo-1B), 56.8 (OLMo-1.9B), 54.4 (1B + OE-12.8M from [[huang2025over]]), 57.0 (1B + 1B f-grams) (§4.2, Table 1).
- [V] The authors' own wording is "slightly outperforms" the 1.9B baseline (§4.2).
- [P] Maximum f-gram length: perplexity improves from K = 2 to K = 4 and then plateaus; longer n-grams are too rare to be selected or matched (§4.1.1, Fig. 5).
- [P] Mechanism claim (for Q3): the benefit of more input capacity comes through *parameterising* the extra rows with a shared network, not through the raw row count. Directly back-propagated rows suffer the update sparsity above. This is the authors' argument, supported by the SCONE > OE comparison, but it is not isolated by an ablation that holds A_f-gram fixed and varies only the parameterisation.
- [P] Scale caveat: AR decoder-only; GPT-2 WebText (9B-token corpus, 80B tokens trained, i.e. ~9 epochs [d]) and OLMo/Dolma (500B–1T tokens); ≥76M non-embedding params; English. Max 3B parameters during training (App. A).

## Verified quotes
> "observe performance degradation as the vocabulary size exceeds 512K. We attribute this degradation"

> "with three sizes of non-embedding parameters: 85M (small), 302M (medium), and 708M"

> "Each model is trained on 80B tokens."

> "three models initially improves with larger vocabulary sizes but eventually deteriorates."

> "97.6% of tokens in a 32K vocabulary receive more than 100 updates, compared to only 7.3% in a 2M"

> "We consider three main model sizes with 76M, 340M, and 510M non-embedding parameters."

> "the 419M and 589M models trained with S CONE match or surpass the performance"

> "with the 419M main model, a 170M Af-gram model improves the perplexity from 26.1 to 23.4,"

> "1020M (resulting in 1439M total parameters during training) lowers the perplexity to 22.1, which"

> "is slightly higher than the 1099M baseline (21.9)."

> "53.7 (+0)"

> "56.8 (+3.1)"

> "54.4 (+0.7)"

> "57.0 (+3.3)"

> "With 1B f-grams, OLMo-1B slightly outperforms the OLMo-1.9B baseline while requiring"

> "We show that scaling both aspects enables a model with 1B accelerator-resident"

> "Models equipped with S CONE are trained for 500B tokens, half the number of tokens used by the"

> "One limitation of the current study is that we evaluate SCONE only on models with up to 3B"

> "they hash n-grams into a fixed number of embeddings"

> "54.9 (+1.2)"

> "outperforming the 589M baseline (24.7) by a clear margin."

> "resulting in models with 204M, 759M, and 1099M parameters for the"

> "corpus contains 9B training tokens, from which we extract f-grams using the method in Section 3.1."

## Methods and evidence
- Data / setting: GPT-2 tokenizer (50,257) on WebText (9B-token corpus, 80B tokens trained, seq 1024, batch 512, AdamW, peak LR 2e-4, cosine). OLMo codebase on Dolma for the 1T-token runs. App. D vocabulary sweep with BPE tokenizers retrained per size, cross-word merges allowed.
- Baselines: same-architecture no-SCONE models; non-embedding-doubled baselines to match training-time parameters; OLMo-1.9B; the over-tokenized transformer OE-12.8M ([[huang2025over]]).
- Evaluation: perplexity on WebText validation and WikiText-103; OLMo eval set; six zero-shot tasks. BPC (not per-token loss) for the vocabulary sweep, correctly, since loss depends on V. Seeds: the K-sweep figure averages three seeds; nothing else reports variance.
- Artifacts: code "will be released after the reviewing process" (checklist); not verified here.

## Limitations and caveats
- Authors concede: ≤3B training-time parameters; longer-than-n-gram caching is left open.
- The abstract says the 1B model "outperform[s] a 1.9B-parameter baseline across diverse corpora". Table 1's downstream average supports this only narrowly (57.0 vs 56.8, single run), and the SCONE arm is below the 1.9B baseline on ARC-E (72.5 vs 74.2) and ARC-C (36.4 vs 36.8). The body text says "slightly outperforms". I do not set claims_exceed_evidence, because the perplexity figure (Fig. 2) and the text agree with the direction, but the downstream margin should not be quoted as a win.
- The App. D vocabulary sweep is at ≥85M non-embedding and 80B tokens (~9 WebText epochs). Its optimum (a few hundred K) is where the tail becomes sparse *at that data size*. It does not transfer as a number to 21M tokens.
- Training-time cost is real: A_f-gram roughly doubles training FLOPs, which is why SCONE arms get 500B tokens rather than 1T.

## Contradictions and tensions
- **Independent confirmation of [[huang2025over]]'s central claim**: input-side capacity decoupled from the output vocabulary improves models at fixed inference cost. Yu reproduces the direction with a different mechanism (a neural parameterisation over frequent n-grams, against hashed tables) and beats OE-12.8M head-to-head at OLMo-1B (Table 1, 54.9 vs 54.4 at 10M f-grams). This raises huang2025over's input-side claim from single-group to two-group evidence. Mirrored in huang2025over's note.
- [[takase2024large]] (monotone gains to 500K at 680M) vs Yu App. D (BPC improves and then deteriorates past 512K at 85M–708M non-embedding): **consistent below 512K**. The two disagree only on whether there is a turnover, and takase never went past 500K.
- [[tao2024scaling]]: Yu cites tao's predicted 216K optimum at 70B as evidence that token embeddings cannot absorb much capacity. Yu's own sweep turnover (degradation only past 512K at 85M–708M, 80B tokens; the exact optimum is readable only from Fig. 8) is far above tao's data-scarce 10K–16K optimum. The difference is data: 80B tokens against tao's data-limited arm. This is consistent with tao's claim that the optimum falls when data is scarce, and it is not evidence that small models want large vocabularies.
- [[chung2025exploiting]]: its finding that larger vocabularies raise loss on the rarest words shares Yu's mechanism (sparse row updates). Yu measures the sparsity directly (Fig. 9).
- [[land2024fishing]]: under-trained tokens are the extreme of the same update-sparsity curve.
- Plan row 12 ("Input-embedding capacity that costs no body FLOPs, relevant to tied small models"): **partly answered**. The input-capacity gain is confirmed from 128M upward. But the gain comes from a *separate, untied* input path parameterised by a second transformer, and its training cost roughly doubles FLOPs. For a tied 47M/145M model the transferable lesson is the negative one: adding raw rows to a tied table raises the output-softmax cost and adds rarely updated rows. Only a decoupled input path is the lever. There is no evidence below 76M non-embedding params, and none for bidirectional/masked-diffusion models.
- For our setting [d]: at 21M tokens × ~100 epochs ≈ 2.1B token presentations, a 16K vocabulary gets ~21× more presentations per row than Yu's 100M-token Fig. 9 measurement. So *update count* is unlikely to be the binding problem for 16K rows (though repetition means those updates come from the same contexts). The update-sparsity mechanism argues against vocabulary growth rather than for it.

## Open questions
- Does a decoupled n-gram input path help a bidirectional (masked-diffusion) encoder, where every position already sees its neighbours through attention in one step?
- Below ~100M params, is the A_f-gram capacity better spent in the body?

## Leads for next round
- term: f-grams; contextualized n-gram embeddings; off-accelerator embedding; update sparsity per token; BPC for cross-vocabulary comparison
- cited: Roy et al. 2022, N-grammer (bi-gram latent embeddings; the earliest input/output decoupling cited)
- cited: Jie et al. 2025, Mixture of Lookup Experts (ICML 2025)
- cited: Liao et al. 2021; Dou et al. 2024 (Sailor) — low-quality rare-token embeddings
- cited: Huang et al. 2024 "Compression represents intelligence linearly" (COLM) — BPC as a vocabulary-insensitive metric (bears on Q4)
- cited: Berges et al. 2024, Memory layers at scale
- term (Gap 1): the GPT-2 WebText runs are ~9 epochs over a 9B-token corpus [d], so App. D's vocabulary sweep is one of the few multi-epoch vocabulary sweeps in the KB. Worth a check against tao's data-limited arm
- author: Chiyuan Zhang, Da Yu (Google)

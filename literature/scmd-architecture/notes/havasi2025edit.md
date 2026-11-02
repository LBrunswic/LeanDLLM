# havasi2025edit — Edit Flows: Flow Matching with Edit Operations

Marton Havasi, Brian Karrer, Itai Gat, Ricky T. Q. Chen (FAIR at Meta)
NeurIPS 2025 (poster, under the title "Edit Flows: Variable Length Discrete Flow Matching with Sequence-Level Edit Operations") · arXiv:2506.09018v3, 12 Nov 2025 · `pdf/havasi2025edit.pdf`

**Tier: T2** — peer-reviewed (NeurIPS 2025 poster, checked at neurips.cc/virtual/2025/poster/119031), method fully specified with a training-loop listing; held at T2 because every result is a single run with no variance, the baseline saw 3× fewer tokens and 5–10× fewer sampling steps, and no code or weights are announced in the text.
**Relevance: 3** — Q1 (length without a fixed canvas or pad tokens); touches Q4 (compute spent only on tokens that are present).
**Read:** full text of the archived arXiv v3 — §1–§7, appendices A, C, D, E, F and the training listing; appendix B (proofs) skimmed. The camera-ready was not compared against v3.

## Summary
Masked and other token-wise discrete diffusion/flow models fix the number of positions in advance, so variable length has to be modelled with pad tokens on a fixed canvas. Edit Flows instead defines a continuous-time Markov chain over whole sequences whose only transitions are single insertions, deletions and substitutions; the network reads the current variable-length sequence and outputs, per position, three rates and two token distributions. Training is made tractable by sampling an auxiliary alignment between a source and the target sequence, using a blank symbol that the model never sees. At 280M parameters on image captioning the method beats both the autoregressive and the masked baseline; at 1.3B on code and text it beats the masked baseline clearly and stays behind the authors' own autoregressive model. Because no position is spent on padding or on tokens not yet inserted, the model takes in 3× the training tokens of the masked baseline for the same steps, compute and memory.

## Key points
- [V] Length is handled by the process itself: the state space is every sequence up to a maximum length N, and the claim is that this removes mask and pad tokens from training and inference. (§1, §3.1)
- [V] The only allowed transitions are one insertion, one deletion or one substitution; the network outputs per-position rates for each and token distributions for insertion and substitution. Sampling applies all sampled edits of a step simultaneously. (§3.1 eq. 13–15, §3.3)
- [V] The training signal comes from an auxiliary alignment with a blank token that is never an input or output of the model; the loss is the sum of all predicted rates minus a weighted log-rate of the edits still needed. (§3.2, eq. 23, Figure 13)
- [V] The masked construction is a special case (substitution-only, from the mask token), and the paper names its length problem: padding makes the model over-confident in predicting pad tokens. (§2.2, §3.1)
- [V] Scale: 280M and 1.3B Llama-architecture models, vocabulary 32k, maximum training length 1024, 500,000 steps at batch size 4096 on 16 × 8 H100 GPUs. 280M = width 1024, 12 layers; 1.3B = width 2048, 16 layers. (§5, appendix E, Table 4)
- [V] Training cost: at equal steps, compute and memory, Edit Flows took in 6T tokens against 2T for the autoregressive and masked baselines — "3× more training data per iteration". Variable-length batches are run with FlexAttention and no pad tokens. (§5, appendix E)
- [P] The 3× is not only a padding saving. Appendix E attributes it to not spending compute on "tokens that are missing from the sequence"; with an empty source and schedule κ_t = t³ the input x_t holds only the tokens inserted so far, so the network also skips what a masked model would carry as mask positions. The paper does not separate the two contributions. (appendix E, §5; the decomposition is this reader's inference)
- [V] The masked baseline is padded to 1024 and the pad token is stripped at inference; 54% (DCLM) and 50% (CodeLlama datamix) of training sequences are shorter than 1024. (appendix D Figures 9–10, appendix E)
- [V] Code, 1.3B, CodeLlama datamix (Table 3). HumanEval Pass@1: masked (Gat et al.) 6.7, masked with oracle length 11.6, masked (own) 9.1, uniform-source Edit Flow 9.7, Edit Flow 12.8, localized Edit Flow 14.0. MBPP Pass@1, same order: 6.7, 13.1, 6.2, 9.4, 10.0, 14.8. (Table 3)
- [V] The headline "138%" is one cell: localized Edit Flow against the authors' own masked baseline on MBPP Pass@1 (14.8 vs 6.2). Against the oracle-length masked model of Gat et al. the same cell is 14.8 vs 13.1. (§5, Table 3)
- [V] Against autoregression on code the method loses: the authors' Llama3 autoregressive model scores 17.0 HumanEval Pass@1 and 25.6 MBPP Pass@1. (Table 3, §5)
- [V] Text, 1.3B, DCLM (Table 2): HellaSwag 49.5 autoregressive, 38.3 masked, 49.0 Edit Flow; the paper's own reading is "significantly better than the Mask DFM model, but ... slightly behind Autoregressive". These are likelihood-style benchmarks scored with a noisy ELBO estimate. (§5, §6)
- [V] Short outputs, 280M (Table 1, captioning): MS COCO CIDEr 95.5 autoregressive, 95.6 masked, 108.1 Edit Flow, 105.1 localized. The paper attributes the gain to native handling of variable length. (§5, Table 1)
- [V] The localized variant (edits incite neighbouring edits) helps long outputs: +48% Pass@1 on MBPP over plain Edit Flow; on captions it is on par, not better. (§3.3, §5)
- [P] Sampling is expensive: Table 5 lists 10000 / 5000 sampling steps for Edit Flow (Pass@1 / Pass@10) and 5000 / 5000 for the uniform-source variant, against 1000 / 1000 for the masked baseline. Read from a layout-mode extraction of Table 5; the text layer flattens the table so no verbatim quote is possible. (appendix E, Table 5)
- [V] Sampler settings were tuned per model by random search on HumanEval itself (200 runs for Pass@1), then re-scored with a new seed. (appendix E, Table 5)
- [V] The authors concede the pre-training configuration favours autoregression and that the text benchmarks do not measure generation quality. (§6)

## Verified quotes
> "This enables modeling based on relative token positions and eliminates the need for masking or padding tokens during training or inference." — §1

> "An edit operation is one of either insertion, deletion, or substitution, which we use to transition between sequences in our generative model." — §3.1

> "then perform all edit operations simultaneously." — §3.3

> "The special token ε is a blank token that is not added to the vocabulary, i.e., it is not part of the input or output of the model." — §3.2

> "This loss can be interpreted as minimizing all the output rates of the model, while having a weighted cross-entropy over edit operations" — §3.2

> "padding can be done during training but the excessive padding makes the model over-confident in predicting padding tokens, an issue that currently relies on semi-autoregressive sampling to get around (Nie et al., 2025)." — §2.2

> "We use 280M and 1.3B parameter variants of the Llama architecture" — §5

> "The maximum sequence length during training is set to 1024 tokens for all models." — §5

> "32k 1024 32 12 16 8 1740 6963" — sec. E, Table 4, 280M column: vocabulary, model dimension, conditioning dimension, layers, heads, KV heads, feed-forward dimension, feed-forward hidden dimension

> "32k 2048 64 16 32 8 3072 12288" — sec. E, Table 4, 1.3B column, same row order

> "For Edit Flow, we use FlexAttention (Dong et al., 2024) to handle batches of variable lengths, allowing us to not require special padding tokens and significantly increasing token efficiency during training." — §5

> "In our experiments, Edit Flows are able ingest 3× more training data per iteration while using the same compute and memory as Mask DFM." — §5

> "Training: All models were trained of 500,000 steps with batch size of 4096 distributed across 16 × 8 H100 GPUs, which resulted in 2T tokens used for the Autoregressive and Mask DFM models." — sec. E

> "models do not use compute for tokens that are missing from the sequence, they are considerably more compute efficient. They were able to ingest 6T tokens during the same 500,000 training steps." — sec. E

> "Training data that does not meet the sequence length 1024 used by the model is padded using a padding token. This padding token, if generated by the model, is removed at inference time." — sec. E

> "Figure 9 54% of the training data consists of sequences of" — sec. D, Figure 9 caption (DCLM)

> "Figure 10 50% of the training data consists of sequences of" — sec. D, Figure 10 caption (CodeLlama datamix)

> "6.7 11.6 9.1 9.7 12.8 14.0" — sec. 5, Table 3, HumanEval Pass@1 column, non-autoregressive rows top to bottom

> "6.7 13.1 6.2 9.4 10.0 14.8" — sec. 5, Table 3, MBPP Pass@1 column, non-autoregressive rows top to bottom

> "14.3 17.0" — sec. 5, Table 3, HumanEval Pass@1, the two autoregressive rows (Gat et al., then the authors' Llama3)

> "17.0 25.6" — sec. 5, Table 3, MBPP Pass@1, the two autoregressive rows

> "with a relative improvement of 48% at Pass@1 over the non-localized Edit Flow and a 138% relative improvement over Mask DFM." — §5

> "Edit Flow models are competitive with the Autoregressive model reported by Gat et al. (2024), though it still falls short compared to our own implementation." — §5

> "we see that Edit Flows can outperform even the model with oracle length provided." — §5

> "49.5 38.3 49.0" — sec. 5, Table 2, HellaSwag column: autoregressive, masked, Edit Flow

> "The Edit Flow model is significantly better than the Mask DFM model, but it is slightly behind Autoregressive." — §5

> "95.5 95.6 108.1 105.1" — sec. 5, Table 1, MS COCO CIDEr column: autoregressive, masked, Edit Flow, localized Edit Flow

> "We see that for generation of short sequences such as captions, non-autoregressive models can be better than autoregressive models." — §5

> "We see that the Localized Edit Flow performs on par but does not outperform the default Edit Flow, which is expected for short length generation." — §5

> "The parameters were tuned by running random search (N=200 runs for pass@1 and N=20 runs for pass@10) on the HumanEval benchmark. The HumanEval results were then re-computed using a new random seed to avoid evaluation set leakage." — sec. E, Table 5 caption

> "The pre-training configuration we employed favors autoregressive models." — §6

> "The text benchmarks used in our study focus on likelihood estimation rather than text generation." — §6

> "have considered edit operations, though many of the existing constructions are heuristic-based and do not show that they properly sample from the target distribution." — §4

## Methods and evidence
- Data / setting: image captioning trained from scratch on MS COCO and a 3M image-caption set with frozen CLIP embeddings as a prefix (280M); DCLM-baseline 1.0 for text and the CodeLlama datamix for code (1.3B). Vocabulary 32k, maximum length 1024, 500k steps, batch 4096, AdamW 3e-4, β = (0.9, 0.95), 2000 warmup steps, cosine schedule. Scheduler κ_t = t³ for both Edit Flows and the masked baseline. The conditioning prefix is a random fraction c³ of each sequence, dropped for 10% of sequences.
- Baselines: the authors' own Llama3 autoregressive model and their own masked discrete-flow model ("Mask DFM", equivalent to masked diffusion), plus the numbers Gat et al. (2024) published, including a masked model given the true length.
- Evaluation (metrics, seeds, variance, held-out?): METEOR / CIDEr / SPICE / ROUGE-L for captions; zero-shot accuracy on six text benchmarks from an ELBO estimate; Pass@1 and Pass@10 on HumanEval, HumanEval+ and MBPP. One run per cell, no seeds or intervals reported. Sampler hyperparameters were searched per model on HumanEval; classifier-free-guidance scale on the text benchmarks was swept per benchmark and the best reported.
- Artifacts (code / data / weights): a simplified training listing (Figure 13). No repository, weights or data release is named in the archived text.

## Limitations and caveats
- The authors concede: the conditioning scheme favours autoregression, and the text benchmarks measure likelihood through a noisy ELBO rather than generation.
- Not conceded: **the comparison with the masked model is equal-compute, not equal-data.** Edit Flows saw 6T tokens and the masked baseline 2T. The quality gain and the throughput gain cannot be separated from this evidence, and part of the throughput gain is a property of the baseline's padding-to-1024 implementation rather than of the masked objective.
- Not conceded: **sampling budgets differ by 5–10×** (Table 5). A masked model at 1000 steps is compared with an edit model at 5000–10000.
- The abstract carries no number and agrees with Tables 1–3. The introduction's "138%" is the most favourable cell in Table 3; the same table gives +54% on HumanEval Pass@1 (14.0 vs 9.1) and +13% against the oracle-length masked model on MBPP (14.8 vs 13.1) [derived from the quoted cells]. `claims_exceed_evidence` is left false.
- Tuning the sampler by 200-run random search on HumanEval and re-scoring with a new seed removes seed leakage, not benchmark leakage.
- "The maximum sequence length N" still exists: the state space is bounded and training sequences are cropped at 1024.
- Every experiment is at 280M–1.3B on trillions of tokens. Nothing is measured below 280M or on repeated data.

## Contradictions and tensions
- [[gu2019levenshtein]] — this paper files the Levenshtein Transformer under constructions that are "heuristic-based and do not show that they properly sample from the target distribution". The two are not measured against each other. LevT reached parity with its autoregressive baseline on translation at Transformer-base size (with distillation); Edit Flows stays behind its own autoregressive baseline on code at 1.3B.
- [[krell2021efficient]] — two routes to the same waste. Packing keeps the masked objective and fixed tensor shapes and recovers about 2× on a corpus that is 50% padding; Edit Flows changes the objective and uses variable-length batches for 3×. A packed or bucketed masked baseline was not run here, so the 3× overstates what the edit formulation itself buys over a well-implemented masked model.
- [[references:kim2025flexmdm]] — the alternative answer to the same limitation: keep the mask construction and add an insertion expectation. Edit Flows argues the mask construction should be abandoned; neither paper compares with the other in the archived texts.
- [[references:nie2025llada]] — agrees: both report that padding on a fixed canvas makes a masked model over-confident on pad tokens and that semi-autoregressive sampling is the current workaround.
- [[references:arriola2025blockdiffusion]] — block diffusion obtains variable length by reintroducing left-to-right order across blocks; Edit Flows obtains it with no order at all. No shared benchmark.

## Open questions
- How much of the reported gain survives at equal tokens seen and equal sampling steps?
- Does the advantage on short outputs (captions, 280M) hold when the conditioning is a set of text passages rather than an image prefix?
- What is the wall-clock cost of a training step with variable-length batches under FlexAttention, relative to a static-shape step? The paper reports tokens, not milliseconds.
- For SCMD: this is an **extrapolation**, not a finding at comparable scale — the smallest model is 280M trained on a 128-GPU cluster, against 47M on one card and 59M proof tokens seen ~100 times. What transfers is the accounting: SCMD's decoder canvas is 88% padding, and a model that spends nothing on padding or on not-yet-inserted tokens took in 3× the tokens at equal compute here. The closest regime to SCMD's proofs (median 18 tokens) is the captioning experiment, where the edit model beat both baselines, not the code experiment, where it lost to autoregression. Properties touched: (i) **the pointer head** — the insertion and substitution distributions are plain softmaxes over a 32k vocabulary; a joint softmax over syntax tokens and K slot pointers is compatible in form but untested, and nothing here uses a copy mechanism; (ii) **the matched autoregressive arm** — the loss, the three rate heads and the variable-length batching all differ from the autoregressive arm, so a matched pair would have to fix tokens seen, which this paper did not do; (iii) **bitwise resume** — alignments and x_t are resampled every step and batches change shape, so resume needs the sampler state restored and gives up the static shapes that compilation relies on; (iv) permutation invariance over slots is untouched, since the change is on the decoder side. The sampling bill (5000–10000 steps in Table 5) is two orders of magnitude above a 32–64 step masked sampler and would bind on any pass@k budget.

## Leads for next round
- term: "variable-length discrete flow matching"; "insertion expectation"; "trans-dimensional jump diffusion"; "localized propagation path"; "auxiliary alignment process"
- cited: Campbell et al. 2024a, "Trans-dimensional generative modeling via jump diffusion models" (NeurIPS 36) — insertion in a jump-diffusion framework, called the most similar prior work
- cited: Gat et al. 2024, "Discrete flow matching" (NeurIPS 37) — source of the masked code baseline and the oracle-length row
- cited: Reid, Hellendoorn, Neubig 2022, "DiffusER: Discrete diffusion via edit-based reconstruction" (arXiv:2210.16886)
- cited: Stern et al. 2019, "Insertion Transformer" (ICML); Chan et al. 2020, "Imputer" (ICML)
- cited: Shaul et al., "Flow matching with general discrete paths: a kinetic-optimal perspective" (ICLR 2025) — source of the ELBO used for the masked captioning baseline
- cited: Dong et al. 2024, FlexAttention — already in the curated library as [[references:dong2024flexattention]]
- follow-up seen in search results, not read: "Branching Flows: Discrete, Continuous, and Manifold Flow Matching with Splits and Deletions" (arXiv:2511.09465)
- author: Ricky T. Q. Chen, Itai Gat, Marton Havasi (FAIR flow-matching group)

# schiff2024simple — Simple Guidance Mechanisms for Discrete Diffusion Models

Yair Schiff, Subham Sekhar Sahoo, Hao Phung, Guanghan Wang, Sam Boshar, Hugo Dalla-Torre, Bernardo P. de Almeida, Alexander M. Rush, Thomas Pierrot, Volodymyr Kuleshov (Cornell / InstaDeep)
ICLR 2025 (arXiv v3 header "Published as a conference paper at ICLR 2025"; confirmed on proceedings.iclr.cc and OpenReview i5MrJ6g5G1) · arXiv:2412.10193 · `pdf/schiff2024simple.pdf`

**Tier: T2** — peer-reviewed (ICLR 2025, confirmed), code and datasets released, guidance experiments over five seeds with ±sd. Against that: every perplexity cell is one training run; the vocabulary "trend" is a **cross-dataset** comparison (different domains, architectures, context lengths and step counts), not a vocabulary sweep; and the abstract's image-guidance claim is contradicted by its own Table 6 (MDLM + D-CFG beats UDLM + D-CFG on FID and IS).
**Relevance: 2** — Q5 (how the discrete-diffusion noise family interacts with vocabulary size; few-step sampling and revisable samples). It is the only paper in the KB that reports a diffusion result *as a function of V*. It does not vary V for a masked model, and it has no arm between V=256 and V=30,522.
**Read:** full text (§1–6, App. A–F including Tables 8, 11–13, 35–37)

## Summary
The paper derives discrete classifier-free guidance (D-CFG) and classifier-based guidance (D-CBG) for discrete diffusion. It also revisits uniform-noise diffusion (the noisy prior is uniform over the N tokens, not a [MASK] state), deriving a continuous-time NELBO (UDLM). Uniform noise lets a token be re-edited at every step, which masked diffusion (MDLM) cannot do once a token is unmasked. Table 1 compares AR, MDLM and UDLM perplexity on six datasets whose vocabularies are 12, 35, 40, 256, 30,522 and 30,522. The authors read it as "the MDLM–UDLM gap is negligible at small vocabularies and grows at large ones", with an intuition that uniform noise must predict over a combinatorially larger set of clean sequences as V grows. The rest of the paper shows guidance is more effective with diffusion than AR on genomes, QM9 SMILES and CIFAR-10, and that UDLM degrades less than MDLM when the number of sampling steps T is cut.

## Key points
- [V] Table 1 perplexities (AR / MDLM / UDLM; diffusion values are upper bounds): Species10, V=12: 2.88 / 3.17 / 3.15. QM9, V=40: 2.19 / 2.12 / 2.02. text8, V=35: 2.35 / 2.62 / 2.71. CIFAR10, V=256: — / 9.14 / 11.21. Amazon, V=30,522: 21.67 / 24.93 / 27.27. LM1B, V=30,522: 22.32 / 27.04 / 31.28 (§5.1, Table 1).
- [P] Relative UDLM-over-MDLM gap [d]: Species10 −0.6%, QM9 −4.7% (UDLM better), text8 +3.4%, **CIFAR10 +22.6%**, Amazon +9.4%, LM1B +15.7%. The one point between the character-level datasets and BERT-wordpiece (V=256, pixels) has the **largest** gap. So the monotone "small V ⇒ negligible gap" story holds only for V ≤ 40 (Table 1).
- [V] The authors' claim: "in small vocabulary regimes, uniform noise is on par or better than absorbing state". Their mechanism is an intuition, not a measurement: a uniform-noise model must predict over a combinatorially larger set of clean sequences as V grows (§5.1, §6).
- [P] The within-domain "trend" (text8 V=35 vs Amazon/LM1B V=30,522) compares different corpora, tokenizers (character vs bert-base-uncased), context lengths (256 vs 128) and step counts. It is not a controlled V sweep. No dataset is re-tokenized at a second V (Tables 1, 8, 13).
- [V] Model scale: DiT-style Transformer with 12 layers, d=768, 12 heads (92.4M for QM9 and text8, 139M for Amazon and LM1B). CIFAR10 uses a 35.8M UNet; Species10 uses 3.5M (AR Mamba) / 4.8M (Caduceus) (App. D.2, Table 11).
- [V] Training (App. D.3, Table 13): steps 30K/25K/300K/1000K/184K/1000K; context 32,768/32/32×32×3/256/128/128; batch 32/2048/512/512/512/512 (Species10, QM9, CIFAR10, text8, Amazon, LM1B). All diffusion models use a log-linear noise schedule.
- [P] Implied repetition [d, from Table 13 and App. D.1]: QM9 ≈ 25K×2048 = 51.2M sequences over ~126k training molecules ≈ **~400 epochs** (reported at an early-stopped checkpoint). text8 ≈ 1000K×512×256 = 131B characters over 90M ≈ **~1,450 epochs**. Amazon ≈ 26 epochs, LM1B ≈ 73 epochs. The small-V arms are therefore heavily repeated, which is the nearest the KB has to a ~100-epoch diffusion setting.
- [V] Few-step robustness is **not** a small-V property. On CIFAR10 (V=256) at T=128, FID is MDLM 64.09 vs UDLM 30.48; at T=1024 the gap closes (27.94 vs 26.70) (Table 7/35). On LM1B (V=30,522), generative perplexity at T=16 is MDLM 170.64 vs UDLM 82.09 (AR 67.46), even though UDLM has the worse validation PPL (Table 36).
- [V] Masked-diffusion "lock-in" failure: under D-CBG with γ > 1, MDLM "tends to decode the full sequence early on ... and cannot recover from mistakes" (App. E.2).
- [V] Syntactic validity on a formal string language (QM9 SMILES, V=40, validity = RDKit parses), D-CFG for QED: valid molecules out of 1,024 are AR 946.4, MDLM 317.4, UDLM 1013.6 (Table 5; MDLM at its tuned γ).
- [P] Abstract vs tables: the abstract says uniform-noise guidance improves controllable generation "relative to autoregressive and diffusion baselines" including image generation. Table 6 has MDLM + D-CFG at FID 15.56 / IS 9.02 against UDLM + D-CFG at 23.21 / 8.66. The text itself says all methods perform comparably on QED with D-CFG (Tables 5, 6).

## Verified quotes
> "contrary to a widely-held belief, uniform noise diffusion can attain state-of-the-art performance on small vocabulary datasets (Table 1), and that"

> "Table 1: UDLM performs best with smaller vocabs."

> "* indicates values reported from early stop ... ping on the validation set"

> "Species10 12 2.88 3.17≤ 3.15≤"

> "QM9* 40 2.19 2.12≤ 2.02≤"

> "CIFAR10 256 9.14≤ 11.21≤"

> "text8 35 2.35$ 2.62≤ 2.71≤"

> "Amazon* 30,522 21.67 24.93≤ 27.27≤"

> "LM1B 30,522 22.32† 27.04†≤ 31.28≤"

> "Even within a single do ... main, we find a trend between vocabulary size ... and performance gap, with the text8 results of ... UDLM on par with MDLM, and a more per ... sistent gap for larger vocabularies."

> "Intuitively, ... for larger vocabulary regimes, uniform noise ... diffusion models need to predict over a com ... binatorially larger set of potential clean data ... sequences compared to absorbing-state; smaller vocabularies reduce this complexity."

> "We also highlighted that contrary to previous findings, in small vocabulary regimes, uniform noise is on par or better than absorbing state."

> "Base-pair Regex (Schwaller et al., 2019) Binned Pixel Intensity Character bert-base-uncased bert-base-uncased 12 40 256 35 30,522 30,522"

> "3.5 M (AR) / 4.8 M (Diffusion) 92.4 M 35.8 M 92.4 M 139 M 139 M"

> "Our Transformer consists of 12 layers, a hidden dimension of 768, and 12 attention heads."

> "30K 25K 300K 1000K 184K 1000K"

> "32,768 32 32×32×3 256 128 128 32 2048 512 512 512 512"

> "All diffusion models were trained and evaluated using a log-linear noise schedule."

> "The dataset is comprised of ∼133k small molecules."

> "The first 90M characters were used for the training set and the final 5M characters were used as a validation set."

> "with 3.6 M sequences in the training data and 400k sequences in the validation set."

> "our training set consisted of 7M sequences and our validation set consisted of 72k sequences."

> "MDLM’s performance deteriorates with smaller T , whereas UDLM is robust to this setting."

> "T = 128 MDLM UDLM 64.09 30.48 5.81 7.30 0.63 0.80"

> "27.94 26.70 7.14 7.43 0.81 0.81"

> "67.46 170.64 140.47 130.62 120.93 119.96 118.34 116.80 82.09 79.80 79.93 79.87 79.07 79.14 78.22"

> "For MDLM, however, we observe instability for γ > 1, as the model tends to decode the full sequence early on in the generation process and cannot recover from mistakes."

> "946.4±9.0 317.4±11.5 1013.6±2.5"

> "Validity is measured by whether the generated SMILES string can be parsed by the RDKit library"

> "41.28 33.75 15.56 6.26 6.74 9.02"

> "51.27 33.65 23.21 5.99 6.86 8.66"

## Methods and evidence
- Data / setting: six discrete domains. Species10 genomes (V=12, context 32,768, ~16.5B bp train). QM9 SMILES (V=40 regex tokens, context 32, ~133k molecules). CIFAR10 pixels (V=256). text8 characters (V=35, context 256, 90M characters). Amazon Polarity and LM1B (bert-base-uncased, V=30,522, context 128). Objectives: AR, MDLM (absorbing) and UDLM (uniform, continuous-time NELBO), all log-linear schedule.
- Baselines: AR at the same backbone per dataset; MDLM; prior uniform-noise models (D3PM Uniform, SEDD Uniform; Tables 2–3); for guidance, AR + D-CFG, FUDGE, PPLM and NOS.
- Evaluation: validation perplexity (diffusion values are NELBO upper bounds, some early-stopped); guidance metrics over five seeds (mean ± sd); FID/IS/F1 on 50k CIFAR samples; generative perplexity under GPT-2 Large for LM1B samples. The perplexity table is one run per cell with no variance.
- Artifacts: code is linked from the abstract; QM9 tokenizer and datasets on Hugging Face.

## Limitations and caveats
- Conceded: masked diffusion remains better in perplexity at large vocabularies. The first-order D-CBG approximation matters for MDLM stability.
- Not conceded: the "vocabulary trend" confounds V with domain, tokenizer type, architecture (UNet vs DiT vs Mamba), sequence length and repetition (~26–1,450 epochs [d]). The V=256 point contradicts the small-V story, and there is **no arm between 256 and 30,522**, so nothing is measured at V≈2k.
- Not conceded: Table 1's caption "UDLM performs best with smaller vocabs" overstates. AR beats both diffusion models on Species10 and text8, and UDLM beats MDLM only on QM9 and (by 0.02) Species10.
- Not conceded: the abstract's image-generation claim; Table 6 favours MDLM + D-CFG over UDLM + D-CFG.
- Generative perplexity (Table 36) can reward low-entropy samples; no sample-entropy figure is reported beside it.
- Scale validated: 3.5M–139M params, AR/masked/uniform diffusion, V ∈ {12, 35, 40, 256, 30,522}, natural language / DNA / SMILES / pixels. No code, no formal language, no V near 2k.

## Contradictions and tensions
- [[references:schiff2025guidance]]: the curated note on the same paper (guidance, Table 4). It records only the guidance half; this note adds the vocabulary half and the Table 6 inconsistency.
- [[references:sahoo2026scalingbeyond]]: independently, at 1.7B, uniform-state diffusion has *worse* validation perplexity but wins GSM8K. That matches this paper's Table 36, where UDLM samples beat MDLM samples on LM1B at every T despite worse NELBO. Both show that UDLM's sampling advantage survives at V≈30k–50k; only the likelihood penalty scales with V.
- [[references:austin2021d3pm]], [[references:lou2024sedd]]: the "widely-held belief" that absorbing beats uniform noise, which this paper qualifies for V ≤ 40 only.
- [[xue2022byt5]]: finer units want longer masked spans in a denoising objective. That is the only KB evidence on how unit granularity interacts with a masked objective, and it concerns span length, not noise type. The two do not conflict.
- [[chirkova2023codebpe]]: its 2K arm on a 140M denoising (BART) code model is the nearest *masked-objective* evidence at V≈2k, and it found 2K ≈ 10K on code generation. This paper adds nothing at V=2k for a masked model.
- [[tao2024scaling]] (Q4.4): cross-tokenizer perplexity is not comparable. Table 1's within-row MDLM vs UDLM comparison is fair (same tokenizer); its across-row "trend" compares perplexities over different units and is not.
- **Plan row B1 ("If uniform noise matches masking at small V, a 2k vocabulary opens the sampler/noise design space"): not established at 2k, and split in two.** (i) The *likelihood* parity holds only for V ≤ 40. The nearest measured point above that, V=256, shows a 23% perplexity gap, and nothing is measured between 256 and 30,522. (ii) The *sampler* advantages (few-step robustness, revisable tokens, validity under guidance) are measured at V=40, 256 and 30,522, so they do not require a small vocabulary. A 2k vocabulary does not unlock uniform noise on this evidence. Uniform noise is a sampler-side option whose likelihood cost at 2k is unknown.

## Open questions
- Is the gap monotone in V within one domain? Re-tokenizing one corpus (e.g. text8 at 35 / 256 / 2k / 8k) would answer it, and the paper does not.
- Why is CIFAR10 (V=256) the worst gap? Ordinal pixel values under a truncated-logistic output head may favour the absorbing model; the paper does not discuss it.
- Does UDLM's revisability survive the pointer-head setting? A uniform prior over V + K would put the noise on slot pointers as well as tokens.
- For the regime: moving SCMD from masked to uniform noise at V≈2k would rest on extrapolation. The measured neighbours are V=35 (text8, 92.4M, +3.4% gap, ~1,450 epochs [d]) and V=256 (CIFAR10, 35.8M UNet, +22.6% gap), and a 2k-token de Bruijn Lean vocabulary is far from both in V and in domain. What does transfer at comparable model scale (92.4M) and heavy repetition (~400 epochs on QM9 [d]) is qualitative: masked diffusion "locks in" early commitments while uniform noise can revise them. The revisability advantage is also measured at V=30,522, so it is not contingent on a small vocabulary. That bears on C3 repair, not on choosing V. The only way to know the NELBO cost at 2k is a same-tokenizer MDLM-vs-UDLM pilot on the corpus, judged on pass@k rather than NELBO.

## Leads for next round
<!-- Concrete handles for round N+1: terms of art you had not searched, named methods, datasets,
     benchmarks, authors/groups, specific cited works (with the reference number from the paper). -->
- term: uniform-state diffusion; absorbing vs uniform noise; "vocabulary size vs noise family"; generative perplexity vs NELBO dissociation; remasking / revisable masked diffusion.
- cited: Nisonoff et al. 2024 (guidance for CTMC discrete diffusion, arXiv 2406.01572); Shi et al. 2024 (MD4/GenMD4, state-dependent masking); Zheng et al. 2023 (reparameterized discrete diffusion); Ou et al. 2024 (RADD); Gruver et al. 2024 (NOS).
- follow-up: Sahoo et al. 2025 "The Diffusion Duality" (Duo, uniform-state with curriculum); arXiv 2607.13431 "Discrete Diffusion Models: A Unified Framework from Tokenization to Generation" (surfaced by web search, unread — a possible direct source on tokenization × diffusion).
- author: Yair Schiff, Subham Sekhar Sahoo, Volodymyr Kuleshov (Cornell diffusion-LM group).

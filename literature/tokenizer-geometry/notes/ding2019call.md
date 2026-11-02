# ding2019call — A Call for Prudent Choice of Subword Merge Operations in Neural Machine Translation

Shuoyang Ding, Adithya Renduchintala, Kevin Duh (Johns Hopkins University, CLSP / HLTCOE)
MT Summit XVII, Research Track, 2019, pp. 204–213 (ACL Anthology W19-6620). The venue is [S], from a 2026-09-25 web search, because the arXiv text read here carries only a CC-BY-ND notice · arXiv:1905.10453 (v2 read) · `pdf/ding2019call.pdf`

**Tier: T2** — peer-reviewed (MT Summit research track [S]). It is a broad, controlled sweep: 8 merge settings × 5 architectures × 8 translation directions, plus 6 extra language pairs, a 4-seed check and a high-resource arm. It agrees with independent later work ([[gowda2020finding]]: NMT peak ≤ 8K on small data; [[chirkova2023codebpe]]: 2K ≈ 10K > 50K on code at ~100–140M). Against that: every cell except the seed check is a single run; the IWSLT corpus size is **never stated**; and the abstract's headline ("for Transformer architectures, smaller BPE size tends to be a typically optimal choice") drops the low-resource scope that §4.5 shows is essential, since the trend reverses at 2.61M sentence pairs (`claims_exceed_evidence`).
**Relevance: 3** — Q5 (quality vs vocabulary size for a small Transformer at d = 512, 19–40M, small data; depth × tiny vocabulary) and Q2 (V vs data size). It answers plan row A3.
**Read:** full text (§1–5, Tables 1–8, Fig. 2).

## Summary
A community survey of WMT 2017–18 papers finds BPE sizes clustered at 30k–40k and 90k, with nothing ever below 6k. The authors sweep joint BPE at 0 (characters), 0.5k, 1k, 2k, 4k, 8k, 16k and 32k merges on IWSLT 2016 (en↔ar/cs/de/fr) with five fairseq architectures. There are two Transformers, both d = 512 with 4 heads: a 2-layer model of 18.8M parameters and a 6-layer model of 39.8M. There are three LSTMs, of 5.6M–35.3M. For both Transformers the best BLEU is in the 0–1k range, there is little loss up to 2k–4k, and the drop is steep beyond 8k. The best-to-worst gap is 2.4–4.0 BLEU, usually with 32k worst. LSTMs show no consistent optimum. Joint vs separate BPE hardly matters. Four seeds on ar↔en preserve the ranking. The 0.5k > 32k pattern extends to 6 more language pairs. On 2.61M-pair WMT17 ru-en, the trend reverses and 16k–32k is best. The authors recommend sweeping 0–4k for low-resource Transformers.

## Key points
- [V] Architectures (Table 1, parameters counted at 8k merges): shallow-transformer 2 layers, d = 512, 4 heads, **18.8M**; deep-transformer **6 encoder + 6 decoder layers, d = 512, 4 heads, 39.8M**; tiny-lstm 5.6M; shallow-lstm 16.4M; deep-lstm 35.3M (§3.2).
- [V] Sweep: 0 (character-level), 0.5k, 1k, 2k, 4k, 8k, 16k and 32k merges, over both directions of 4 language pairs × 5 architectures (§3). Data are "all the data from IWSLT 2016", English ↔ ar/cs/fr/de (§3.1). **The paper gives no sentence or token counts for this data.** It only calls the setting low-resource and contrasts it with 2.61M sentence pairs.
- [V] Transformers: the best BLEU is "somewhere in the 0-1k range", with "not much drop for 2k-4k" and "a drastic performance drop" beyond 8k. Best-to-worst gap ≈3 BLEU (§4.1, Table 2). Abstract: "3–4 BLEU points".
- [V] Deep-transformer best-to-worst δ across the 8 directions: 3.3, 4.0, 3.4, 3.2 (X→en) and 2.4, 3.5, 3.5, 2.8 (en→X) (Table 2).
- [P] Deep-transformer, derived from Table 2 by this reader. **2k merges is within 0.1–1.9 BLEU of the best setting (mean 0.74), beats 16k in all 8 directions by 0.3–2.5 (mean 1.64), and beats 32k in all 8 by 1.7–3.2 (mean 2.48).** The best setting is 0, 0.5k or 1k in all 8 directions, and characters are best outright for cs-en and en-cs.
- [P] **Depth × tiny vocabulary**, derived from Table 2 by this reader. The character-level penalty (char minus best) averages **1.35 BLEU for the 2-layer Transformer against 0.51 for the 6-layer** one, and is larger for the shallow model in 7 of 8 directions. This is the direction [[wies2021which]] and [[xue2022byt5]] predict: the smallest vocabularies want depth. It is single runs.
- [V] LSTMs: "there is no typical optimal BPE configuration setting for the LSTM architecture". Moving from tiny to deep LSTMs, "deeper models tends to make use of smaller BPE size better" (§4.1, Table 3).
- [V] The authors attribute deep-lstm's larger variance and lower BLEU to "the overfitting effect on the small training data" (§4.1).
- [V] Merge count ≠ vocabulary size. Joint 2k merges on ar-en yield 2.46k (ar) / 1.27k (en) types, and characters alone are 0.49k / 0.24k. On fr-en, joint 2k gives 2.18k / 1.94k (Table 4).
- [P] Joint vs separate BPE: best scores nearly equal. Separate 32k is worse still for the Transformer, which the authors read as a continuation of the larger-is-worse trend (§4.2, Table 5).
- [V] Extra 6 language pairs (deep-transformer, 0.5k vs 32k only): δ 1.6–4.0 (X→en) and 2.5–3.4 (en→X), 0.5k better in every case (§4.3, Table 6). The regression of δ on linguistic features finds type/token ratio and alignment ratio not significant. Agglutinative-source and fusional-target features have p = 0.043 and 0.013 (Table 7; 10 language pairs, 9 features).
- [V] Seed check: deep-transformer on ar-en and en-ar only, "three more times with different random seeds resulting in four points for each system configuration". Top-3 settings cluster and the ranking is preserved (§4.4, Fig. 2; no numbers tabulated).
- [V] **High-resource reversal**: WMT17 ru-en, 2.61M sentence pairs, deep-transformer. 16k is best (31.0 / 30.0) and characters are worst (29.3 / 28.0), with δ 1.7 / 2.0. The authors state the results "should not be generalized to high-source settings" (§4.5, Table 8).
- [V] Recommendation: "For Transformer-based architectures, we recommend the sweep be concentrated in the 0 − 4k range" (§5).
- [V] Community context: no WMT 2017–18 paper explored a BPE size below 6k (§2, Fig. 1).

## Verified quotes
> "whereas for Transformer architectures, smaller BPE size tends to be a typically optimal choice"

> "a sub-optimal BPE configuration alone could easily reduce the system performance by 3–4 BLEU points"

> "for Transformer architectures, the optimal choice lays between 0–4k, and systems using the traditional 32k merge operations could lose as much as 4 points in BLEU score compared to the optimal choice."

> "experiment with the following BPE merge operation setup: 0 (character-level), 0.5k, 1k, 2k, 4k, 8k, 16k, and 32k, on both translation directions of 4 language pairs and 5 architectures."

> "Our experiments are conducted with the all the data from IWSLT 2016 shared task, covering translation of English (en) from and into Arabic (ar), Czech (cs), French (fr) and German (de)."

> "512 512 256 384 384 512 512 256 384 384 512 512 256 384 384 2 6 1 2 6 4 4 1 1 1 18.8M 39.8M 5.6M 16.4M 35.3M"

> "Np is the number of parameters of the model at 8k BPE merge operations."

> "while the later has 6 encoder and decoder layers"

> "the best BLEU score for Transformer-based architectures are somewhere in the 0-1k range. Although there is not much drop for 2k-4k, there is generally a drastic performance drop as the number of BPE merge operation is increased beyond 8k."

> "30.3 24.6 28.1 28.8 30.8 23.3 28.6 29.8 30.6 23.0 28.0 29.6 30.5 22.7 28.4 29.3 30.4 21.2 27.7 28.7 29.8 22.6 27.5 28.5 28 20.6 26.7 27.5 27.5 21.0 25.2 26.6 3.3 4.0 3.4 3.2"

> "12.6 17.3 26.1 25.2 13.0 17.1 27.4 25.6 12.1 16.7 27.4 25.3 12.3 16.4 26.1 25.5 11.8 16.1 26.3 25.3 11.3 15.6 26.1 24.7 10.7 14.7 25.8 24.1 10.6 13.8 23.9 22.8 2.4 3.5 3.5 2.8"

> "26.4 22.4 25.5 26.3 27.9 22.6 27.4 28.0 28.7 22.3 27.1 28.9 28.5 21.8 27.3 28.0 28.6 21.7 27.1 28.0 27.7 21.1 25.9 27.4 26.2 21.1 24.6 26.1 25.5 20.1 23.7 26.1 3.2 2.5 3.7 2.7"

> "11.7 16.4 23.8 23.5 11.2 16.7 25.7 24.7 11.5 16.0 25.4 25.1 11.0 16.2 25.3 24.6 11.3 14.4 25.2 24.5 10.5 14.2 24.3 23.8 9.5 13.9 24.1 22.7 9.0 13.9 22.1 22.1 2.7 2.8 3.6 3.0"

> "Table 2: BLEU score for Transformer architectures with multiple BPE configurations."

> "there is no typical optimal BPE configuration setting for the LSTM architecture"

> "deeper models tends to make use of smaller BPE size better"

> "We conjecture that the larger variation and lower BLEU score from the deep-lstm experiments is largely due to the overfitting effect on the small training data."

> "0.49k 0.24k 2.48k 2.23k 8.47k 8.17k 32.36k 30.45k 2.46k 1.27k 7.98k 4.06k 26.11k 13.45k"

> "2.18k 1.94k 7.14k 6.10k 24.48k 20.45k"

> "0.5k and 32k merge operations always roughly correspond to the best and worst BPE configurations, respectively."

> "1.6 2.5 3.1 1.9 2.6 4.0"

> "2.9 3.3 3.2 2.5 3.3 3.4"

> "0.677 0.738 0.333 0.415 0.123 0.043 0.013 0.373 0.116"

> "three more times with different random seeds resulting in four points for each system configuration."

> "which includes 2.61M sentence pairs in total"

> "29.3 28.0 30.4 29.1 30.0 29.1 30.3 29.5 30.6 29.5 30.9 29.8 31.0 30.0 30.9 30.0 1.7 2.0"

> "It could hence be concluded that the analysis results in this paper should not be generalized to high-source settings."

> "we recommend the sweep be concentrated in the 0 − 4k range."

> "none of the work published in WMT has ever explored BPE size lower than 6k"

## Methods and evidence
- Data / setting: IWSLT 2016 TED (en↔ar/cs/de/fr), Moses-tokenised and truecased; 6 extra pairs from the multilingual TED corpus (Qi et al. 2018); a high-resource arm on WMT17 ru-en (2.61M pairs, UN data excluded). Corpus sizes for the IWSLT sets are not given. Joint BPE with subword-nmt (§3.1). fairseq, Adam, inverse-sqrt schedule with 4000 warmup updates and label smoothing 0.1 for Transformers (§3.2).
- Baselines: the sweep is its own baseline. The comparison is across merge sizes within each architecture and direction.
- Evaluation: SacreBLEU on concatenated IWSLT test sets. One run per cell, except 4 seeds for deep-transformer on ar↔en (plotted, not tabulated). No significance tests on the sweep. OLS regression over 10 language pairs for the linguistic analysis.
- Artifacts: data-processing scripts released (github.com/shuoyangd/prudent-bpe).

## Limitations and caveats
- Conceded: low-resource only; the high-resource arm reverses the trend and the authors say not to generalise.
- Not conceded: **the abstract's Transformer headline omits the low-resource condition**, so a reader of the abstract alone would generalise it.
- Not conceded: corpus sizes are absent, so "low-resource" cannot be placed on a token scale. It cannot be said whether a 21M-token corpus falls on the 0–4k side or the 16k side of this paper's reversal.
- Not conceded: most within-0–4k differences are ≤1 BLEU from single runs. The robust finding is "≤4k beats 16k–32k", not the location of the optimum inside 0–4k.
- Not conceded: merges ≠ types. With joint BPE on ar-en, "2k" is 2.46k/1.27k types per side (Table 4).
- Scale validated: 18.8M–39.8M Transformers at d = 512 (4 heads, 2 or 6+6 layers), encoder-decoder, cross-entropy with label smoothing, natural-language MT (5 language families), trained to convergence on small data (epochs not stated). No LM pretraining, no masked or denoising objective, no code or formal language.

## Contradictions and tensions
- [[gowda2020finding]]: **consistent.** It finds the NMT BLEU peak at ≤8K for small and medium data, and larger V as data grow, the same reversal as Ding's §4.5. **Tension:** Gowda reports character vocabularies never best, while Ding's deep-transformer is best at characters for cs-en and en-cs. Both are single runs; Ding's gaps within 0–1k are ≤1 BLEU.
- [[chirkova2023codebpe]]: **consistent on code.** 2K ties 10K and both beat 50K for code generation at ~100–140M under a denoising objective. That is the nearest in-domain corroboration of "≤4k is enough on small data".
- [[tao2024scaling]]: consistent direction (its data-limited arm moves the optimum 16K → 10K; less data, smaller V). Ding sits at an even smaller V on even less data, and the size of that data is unknown. [[limisiewicz2026compute]] also favours a small V at small *compute*, a different axis from Ding's data axis.
- [[takase2024large]]: the dissent (larger is better at 680M / 1T tokens). Ding's own high-resource reversal is consistent with Takase being a large-data result rather than a contradiction.
- [[wies2021which]]: **tension.** Ding's best Transformer settings (0–1k merges, about 0.24k–1.3k types per side) are below d = 512, i.e. in Wies's rank-bottlenecked regime, yet they win on small data. Expressivity is evidently not what binds in low-resource MT. The shallow-vs-deep character penalty above does follow Wies's direction.
- [[xue2022byt5]]: consistent with "tiny vocabularies want depth". Here that shows up as the 2-layer model's larger character penalty.
- **Plan row A3 ("Transformer-specific evidence that tiny V is optimal on small data"): confirmed, with a scope limit.** At 18.8M/39.8M, d = 512, on low-resource MT, 0–1k merges are best, 2k is within ~0.7 BLEU of best on average, and ≥16k loses 1.6–2.5 BLEU. The limit: "small data" is unquantified in the paper, and the trend reverses at 2.61M sentence pairs. Whether a 21M-token Lean corpus sits on the small side cannot be read off this paper.

## Open questions
- How many tokens were in the IWSLT 2016 training sets used? Without that, the crossover between "0–4k best" and "16k+ best" cannot be placed on a data axis. [[gowda2020finding]]'s Table 1 is the better-calibrated source for the data axis.
- Does the ~2k optimum survive when the evaluation is exact (verified proof) rather than n-gram overlap (BLEU)? BLEU rewards partial matches that a verifier does not.
- Label smoothing 0.1 was on for all Transformer runs. Does it interact with vocabulary size, since it spreads more mass at larger V?
- **For the regime:** Ding's deep-transformer (d = 512, 6+6 layers, 39.8M) is almost exactly SCMD pilot-40M's shape (d = 512, 4+6). In that shape, on small seq2seq data, 0.5k–2k merges beat 16k by ~1.6 BLEU and 32k by ~2.5 BLEU on average. Nothing below 2k helps reliably, and characters are fine only with enough depth. This is the **closest-shape Transformer evidence in the KB that a ~2k vocabulary is at or near optimal at 40M on small data.** It is an extrapolation to Lean: MT on natural language, BLEU, single runs, unstated corpus size, and a known reversal once the data reach 2.61M sentence pairs.

## Leads for next round
- term: BPE merge operations sweep; low-resource NMT; joint vs separate BPE; character-level NMT capacity.
- cited: Cherry et al. 2018 (character-based NMT with capacity and compression; deep LSTMs where performance falls as merges grow); Denkowski & Neubig 2017 (32k/16k recommendation); Renduchintala et al. 2018 (character-aware decoder; no typical optimum for LSTMs); Kudo 2018 (subword regularisation, untested here); Qi et al. 2018 (multilingual TED corpus).
- author: Kevin Duh, Shuoyang Ding (JHU); later work on BPE size in low-resource MT.

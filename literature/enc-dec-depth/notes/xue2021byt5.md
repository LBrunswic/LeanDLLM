# xue2021byt5 — ByT5: Towards a token-free future with pre-trained byte-to-byte models

Linting Xue, Aditya Barua, Noah Constant, Rami Al-Rfou, Sharan Narang, Mihir Kale, Adam Roberts, Colin Raffel (Google)
TACL 2022 · doi:10.1162/tacl_a_00461 · arXiv:2105.13626 · `pdf/xue2021byt5.pdf`

**Tier: T2** — peer-reviewed (TACL) with code, data and models released; ByT5 is a widely used baseline. The encoder/decoder ablation is run once per configuration (single seed) on three tasks at ~0.7B, so the split result rests on the paper's own evidence and has not been independently replicated.
**Relevance: 3** — Q1 (split by task, near-matched parameters). It is also the clearest stated mechanism linking a tiny vocabulary to encoder depth, which bears directly on a 2,560-token-vocabulary design.
**Read:** full text (§3.1 design, Table 1, §6 ablations, Tables 7–8, §7 speed).

## Summary
ByT5 adapts mT5 to raw UTF-8 bytes (vocabulary 256 + specials). The parameters freed from the embedding and softmax go into the transformer layers, and the encoder is made three times deeper than the decoder (e.g. 36/12 at Large). An ablation at d_model/d_ff matched to mT5-Large compares 36/12 (668M), 24/24 (718M) and 12/36 (768M). The heavy-encoder model wins on all three tasks: XNLI classification, TyDiQA-GoldP extractive QA and GEM-XSum summarization. It does so despite having the fewest parameters, and the margins are large (+2.9 / +4.8 / +5.2 over balanced). The same 36/12 switch applied to subword mT5-Large helps only slightly (+0.4 / +1.8 / +0.7). The authors explain the difference with a vocabulary-size mechanism: without a large embedding matrix, the encoder must learn a "soft lexicon". A second reason they give is that a byte decoder already gets 2–9× more forward passes per output.

## Key points
- [V] Tasks/metrics in the split ablation: XNLI zero-shot (accuracy), TyDiQA-GoldP (F1), GEM-XSum (BLEU). Decoder is **autoregressive** (Table 8, §6.2).
- [V] Configurations, all at d_model/d_ff matched to mT5-Large: (a) ByT5-36/12 with 668M parameters, (b) 24/24 with 718M, (c) 12/36 with 768M. Decoder layers carry the extra cross-attention, so the heavy-encoder model is the *smallest* (Table 7, §6.2). The comparison is near-matched in parameters, and slightly in favour of the arms that lost. It is not matched in FLOPs, because decoder depth is paid once per output byte.
- [V] Results, 36/12 vs 24/24 vs 12/36: XNLI 78.3 / 75.4 / 73.5; TyDiQA 87.8 / 83.0 / 83.1; XSum 12.3 / 7.1 / 8.3 (Table 8).
- [P] The ordering is monotone only on XNLI. On TyDiQA and XSum the heavy-decoder 12/36 slightly beats balanced 24/24, so the effect is "36/12 wins", not "deeper encoder is always better" (Table 8).
- [V] Applying 36/12 to subword mT5-Large (1.18B) also helps, but much less: +0.4 / +1.8 / +0.7, against ByT5's +2.9 / +4.8 / +5.2 (§6.2, Table 8).
- [V] Authors' reason 1, the vocabulary mechanism: "the encoder stack must stand in for the missing high-capacity token embedding matrix, allowing the model to learn a “soft lexicon”". They cite Wies et al. 2021 for tiny vocabularies benefiting from depth (§6.2).
- [V] Authors' reason 2, decoder passes: the decoder runs once per output token, and byte sequences give 2–9× more passes than mT5, so "even a shallower byte decoder may be sufficient" (§6.2).
- [V] The production design uses a 3:1 ratio at every size: Small 12/4, Base 18/6, Large/XL/XXL 36/12 (Table 1, §3.1). Vocabulary parameters are 0.3% (Small) down to 0.02% (XXL), against 85%→16% for mT5 (Table 1).
- [V] The expected cost on generation did not appear: heavy-encoder models were better on both classification and generation (§3.1).
- [V] Inference-cost side effect: the deep-encoder/shallow-decoder design makes ByT5 relatively faster on short-input/long-target tasks. XNLI (single-digit output) is the worst case (§7).
- [P] This is a **real ablation**, though small: one seed, three tasks, one scale (~0.7B). No reasoning, code or math task, and nothing in the 40–100M range.

## Verified quotes
> "we find byte-level models benefit significantly from a “heavier” encoder. Specifically, we set our encoder depth to 3 times that of the decoder."

> "By decreasing decoder capacity, one might expect quality to deteriorate on tasks like summarization that require generation of fluent text. However, we find this is not the case, with heavy-encoder byte models performing better on both classification and generation tasks."

> "(a) ByT5-36/12-668M (b) ByT5-24/24-718M (c) ByT5-12/36-768M 668M encoder:36, decoder:12 718M encoder:24, decoder:24 768M encoder:12, decoder:36"

> "(a) ByT5-36/12-668M (b) ByT5-24/24-718M (c) ByT5-12/36-768M 78.3 75.4 73.5 87.8 83.0 83.1 12.3 7.1 8.3"

> "ByT5-Large (1.23B) mT5-Large (1.23B) 79.7 81.1 87.7 85.3 11.5 10.1"

> "(d) mT5-36/12-1.18B 81.5 87.1 10.8"

> "As decoder layers have extra parameters used for decoder-encoder attention, these models are bigger than our default heavy encoder setup. Yet despite the extra parameters, these configurations underperform on all tasks, including even the generative GEM-XSum task that we might expect to benefit from a stronger decoder."

> "However, the gains (+0.4, +1.8, +0.7) are much smaller than those of ByT5 (+2.9, +4.8, +5.2)."

> "We suspect a heavy encoder may be particularly important in vocabulary-free models as the encoder stack must stand in for the missing high-capacity token embedding matrix, allowing the model to learn a “soft lexicon” covering potentially millions of idiosyncratic mappings from word forms to meanings."

> "In concurrent work, Wies et al. (2021) also observe that models with tiny vocabularies benefit from additional depth."

> "One reason the decoder may not need as much capacity is that in inference, the decoder is run autoregressively, using a full forward pass for every token prediction. Given the increased resolution of byte sequences, this means ByT5 predictions will benefit from 2–9 times more passes through the decoder stack depending on the language"

> "In this light, even a shallower byte decoder may be sufficient to compete with a larger subword decoder."

> "8/8 0.3% 1472 / 3584 12/4 12/12 0.1% 1536 / 3968 18/6 24/24 0.06% 1536 / 3840 36/12"

> "we observe that—as expected due to its deeper encoder and shallower decoder—ByT5 achieves more competitive inference speed (relative to mT5) on tasks with short inputs and/or long targets."

## Methods and evidence
- Data / setting: mC4 pretraining for 1M steps, span corruption with mean span 20 bytes; fine-tuning on XNLI, TyDiQA-GoldP, GEM-XSum and others.
- Baselines: parameter-matched mT5 at every size; for the split question, the ablation arms (b)–(d).
- Evaluation: single run per configuration, no variance reported; standard dev/test splits.
- Artifacts: code, models and data released (google-research/byt5).

## Limitations and caveats
- One seed per arm. Several gaps are large (5 BLEU on XSum), but XNLI's 1.9-point gap between 24/24 and 12/36 has no error bar.
- The arms are matched in parameters, not FLOPs: 12/36 costs more inference compute per output byte. The ablation sits at ~0.7B only.
- The "soft lexicon" mechanism is offered as a suspicion ("We suspect"), not tested. The mT5 contrast is consistent with it, but no vocabulary-size sweep isolates it.
- The tasks are classification, extractive QA and summarization: no reasoning, code or theorem proving, and the outputs are short or extractive.
- Abstract vs tables: the abstract makes no split claim. §3.1's "benefit significantly" matches Table 8's magnitudes, though significance is untested.

## Contradictions and tensions
- [[li2022competition]] goes the opposite way (shallow encoder, deep decoder, 1:6) for code generation with an 8k vocabulary. Its justification is efficiency and it has no balanced control, so the two are not in measured conflict. They are opposite design choices for different vocabulary sizes and output lengths.
- [[wang2023codet5]] says the decoder "should be enhanced with a larger number of neural parameters" because generation is complex. ByT5's 12/36 heavy-decoder arm loses even on generative XSum, which contradicts that premise for byte-level models.
- [[zhang2025encoder]] agrees in direction: a large encoder over a small decoder helps comprehension tasks without hurting WMT generation. But its flat BBH/MATH-500 suggests reasoning-heavy generation may not follow.

## Open questions
- Does the soft-lexicon effect scale smoothly with vocabulary size? For a 2,560-token vocabulary, between bytes (256) and mT5 (250k), the predicted benefit of a heavier encoder would be intermediate. The Wies et al. 2021 depth-vocabulary result might quantify it.
- Does the conclusion hold when the decoder is non-autoregressive or iterative? The "2–9× more decoder passes" argument then changes form: number of denoising steps instead of output length.

## Leads for next round
- term: "soft lexicon", "heavier encoder", "token-free", "vocabulary bottleneck", "depth-to-width with small vocabulary"
- cited: Wies et al. 2021 (tiny vocabularies benefit from depth; likely "Which transformer architecture fits my data? A vocabulary bottleneck in self-attention", ICML 2021); Clark et al. 2021 CANINE; Tay et al. 2021 Charformer; Durrani et al. 2019
- follow-ups: MrT5 / byte-level enc-dec follow-ups re-examining the 3:1 ratio; Kasai et al. 2020 deep-encoder/shallow-decoder (from [[zhang2025encoder]])
- author: Linting Xue, Noah Constant, Colin Raffel

### Round-2 addition (2026-10-05)
- [P] The "soft lexicon" mechanism is scoped by [[wies2021which]]. The embedding-rank bottleneck binds
  only when the vocabulary is smaller than the width; ByT5's 256-byte vocabulary is in that regime.
  [[wies2021which]] states that V = 2000 "does not constitute a bottleneck". So this paper's
  heavy-encoder result transfers to a byte- or character-level model, not to a ~2–3k subword
  vocabulary at width 512. The mT5 arm, with V much larger than d, gained a third as much from the
  same switch, which is consistent with that scoping.

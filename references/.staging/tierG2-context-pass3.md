# Tier G.2 — context length, third pass (2026-08-03)

13 new entries · **12 new PDFs (37 MB)** · one NO_PDF entry · **187 checked fragments across 13
notes, 0 unreproducible** against a standalone replica of `test_refs_quotes.py`'s normaliser
(`/home/maxbrain/.claude/jobs/2b76a831/tmp/g2p3/verify.py` + `keymap.txt`; the real test cannot see
these notes until the bib entries merge). **Three transcription errors were caught and fixed by that
checker before any note was final** — one `×`→`x` (the same class the second pass caught twice), one
sentence split by a footnote + page break, one paraphrased abstract.

Area: the questions the second pass left open — `wang2021posbert`, the `<pad>` sink (F6), un-padding
as a live throughput lever (F2), `K = 64` support (F7), scaled sinusoidal positions, and the
deferred candidates. Existing G.2 keys untouched.

**Headline: `wang2021posbert` was obtained.** Not from OpenReview — that is now hard-403 behind a
challenge on every endpoint including both API hosts — but from the Wayback Machine, which serves a
truncated first megabyte and the rest only on a `Range` resume. Command is in the note.

---

## Bib entries

```bibtex
@inproceedings{wang2021posbert,
  title        = {On Position Embeddings in {BERT}},
  author       = {Wang, Benyou and Shang, Lifeng and Lioma, Christina and Jiang, Xin and Yang, Hao and Liu, Qun and Simonsen, Jakob Grue},
  booktitle    = {9th International Conference on Learning Representations (ICLR 2021)},
  year         = {2021},
  url          = {https://openreview.net/forum?id=onxoVA9FxMw}
}

@inproceedings{he2021deberta,
  title        = {DeBERTa: Decoding-enhanced BERT with Disentangled Attention},
  author       = {He, Pengcheng and Liu, Xiaodong and Gao, Jianfeng and Chen, Weizhu},
  booktitle    = {ICLR 2021},
  year         = {2021},
  eprint       = {2006.03654},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2006.03654}
}

@inproceedings{sinha2021maskedorder,
  title        = {Masked Language Modeling and the Distributional Hypothesis: Order Word Matters Pre-training for Little},
  author       = {Sinha, Koustuv and Jia, Robin and Hupkes, Dieuwke and Pineau, Joelle and Williams, Adina and Kiela, Douwe},
  booktitle    = {EMNLP 2021},
  year         = {2021},
  eprint       = {2104.06644},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2104.06644}
}

@inproceedings{clark2019bertattention,
  title        = {What Does BERT Look At? An Analysis of BERT's Attention},
  author       = {Clark, Kevin and Khandelwal, Urvashi and Levy, Omer and Manning, Christopher D.},
  booktitle    = {BlackboxNLP Workshop @ ACL 2019},
  year         = {2019},
  eprint       = {1906.04341},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1906.04341}
}

@inproceedings{kobayashi2020attention,
  title        = {Attention is Not Only a Weight: Analyzing Transformers with Vector Norms},
  author       = {Kobayashi, Goro and Kuribayashi, Tatsuki and Yokoi, Sho and Inui, Kentaro},
  booktitle    = {EMNLP 2020},
  year         = {2020},
  eprint       = {2004.10102},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2004.10102}
}

@inproceedings{bondarenko2023quantizable,
  title        = {Quantizable Transformers: Removing Outliers by Helping Attention Heads Do Nothing},
  author       = {Bondarenko, Yelysei and Nagel, Markus and Blankevoort, Tijmen},
  booktitle    = {NeurIPS 2023},
  year         = {2023},
  eprint       = {2306.12929},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2306.12929}
}

@inproceedings{darcet2024registers,
  title        = {Vision Transformers Need Registers},
  author       = {Darcet, Timoth{\'e}e and Oquab, Maxime and Mairal, Julien and Bojanowski, Piotr},
  booktitle    = {ICLR 2024},
  year         = {2024},
  eprint       = {2309.16588},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2309.16588}
}

@article{mutisya2026attentionsinks,
  title        = {Attention Sinks in Massively Multilingual Neural Machine Translation: Discovery, Analysis, and Mitigation},
  author       = {Mutisya, Hillary and Mugane, John},
  journal      = {arXiv preprint arXiv:2605.01229},
  year         = {2026},
  eprint       = {2605.01229},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2605.01229}
}

@inproceedings{schlatt2025setencoder,
  title        = {Set-Encoder: Permutation-Invariant Inter-Passage Attention for Listwise Passage Re-Ranking with Cross-Encoders},
  author       = {Schlatt, Ferdinand and Fr{\"o}be, Maik and Scells, Harrisen and Zhuang, Shengyao and Koopman, Bevan and Zuccon, Guido and Stein, Benno and Potthast, Martin and Hagen, Matthias},
  booktitle    = {ECIR 2025},
  year         = {2025},
  eprint       = {2404.06912},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2404.06912}
}

@article{zeng2022boosting,
  title        = {Boosting Distributed Training Performance of the Unpadded BERT Model},
  author       = {Zeng, Jinle and Li, Min and Wu, Zhihua and Liu, Jiaqi and Liu, Yuang and Yu, Dianhai and Ma, Yanjun},
  journal      = {arXiv preprint arXiv:2208.08124},
  year         = {2022},
  eprint       = {2208.08124},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2208.08124}
}

@inproceedings{ivanov2021datamovement,
  title        = {Data Movement Is All You Need: A Case Study on Optimizing Transformers},
  author       = {Ivanov, Andrei and Dryden, Nikoli and Ben-Nun, Tal and Li, Shigang and Hoefler, Torsten},
  booktitle    = {MLSys 2021},
  year         = {2021},
  eprint       = {2007.00072},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2007.00072}
}

@inproceedings{zhang2024raft,
  title        = {RAFT: Adapting Language Model to Domain Specific RAG},
  author       = {Zhang, Tianjun and Patil, Shishir G. and Jain, Naman and Shen, Sheng and Zaharia, Matei and Stoica, Ion and Gonzalez, Joseph E.},
  booktitle    = {COLM 2024},
  year         = {2024},
  eprint       = {2403.10131},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2403.10131}
}

@article{chowdhury2026middleatbirth,
  title        = {Lost in the Middle at Birth: An Exact Theory of Transformer Position Bias},
  author       = {Chowdhury, Borun D},
  journal      = {arXiv preprint arXiv:2603.10123},
  year         = {2026},
  eprint       = {2603.10123},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2603.10123}
}
```

**`wang2021posbert` deliberately carries no `eprint` field** — there is no arXiv version, so it
cannot live at `pdf/<eprint>.pdf` without orphaning under
`test_every_archived_pdf_is_claimed_by_a_bib_entry`. Same shape as `clune2024duper` and
`carneiro2019leantt`. **See "Merge notes" item 1: this needs a one-line `tests/` edit.**

---

## INDEX rows

Append to `references/INDEX.md`, **Tier G.2** table.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `wang2021posbert` | On Position Embeddings in BERT | ICLR 2021 · no arXiv | whitepaper §5.1/§8.1 — the only 13-way positional comparison run inside a *bidirectional MLM pre-training* setup at 110M on 11 tasks; the learned absolute table is never notably outperformed on classification, and the reason it wins is its ability to special-case an unshiftable fixed-role position. | *no pdf* — OpenReview 403s; retrieval command in the note |
| `he2021deberta` | DeBERTa: Decoding-enhanced BERT with Disentangled Attention | ICLR 2021 · 2006.03654 | whitepaper §5.1 — the one bidirectional-encoder ablation of moving absolute positions out of the input layer and into the decoding head: 0.1–1.4 points, measured against a from-scratch RoBERTa re-implementation at base scale. | [pdf](pdf/2006.03654.pdf) |
| `sinha2021maskedorder` | Masked Language Modeling and the Distributional Hypothesis: Order Word Matters Pre-training for Little | EMNLP 2021 · 2104.06644 | whitepaper §5.1 — how much of a masked LM's signal is positional at all: pre-training on fully shuffled word order costs 3.3 GLUE points, but **removing the position table costs far more**, which is the within-sequence half of the invariance argument `ruoss2023randomized` supplies the across-item half of. | [pdf](pdf/2104.06644.pdf) |
| `clark2019bertattention` | What Does BERT Look At? An Analysis of BERT's Attention | BlackboxNLP @ ACL 2019 · 1906.04341 | whitepaper §5.1/§5.2 — the original measurement of a bidirectional encoder parking its attention on content-free positions: 1.6% of positions take >50% of the mass in layers 6–10, with near-zero gradient, i.e. a no-op. The prior for F6's `<pad>` question. | [pdf](pdf/1906.04341.pdf) |
| `kobayashi2020attention` | Attention is Not Only a Weight: Analyzing Transformers with Vector Norms | EMNLP 2020 · 2004.10102 | whitepaper §5.4 / P4 instrumentation — the correction that makes F6's ask usable: attention *weight* on content-free tokens is large while the norm-weighted *contribution* is small, and the two are negatively correlated (Spearman −0.69 on `[SEP]`, −0.06 elsewhere). | [pdf](pdf/2004.10102.pdf) |
| `bondarenko2023quantizable` | Quantizable Transformers: Removing Outliers by Helping Attention Heads Do Nothing | NeurIPS 2023 · 2306.12929 | whitepaper §5.2 and R8 — the mechanism behind the no-op sink (softmax Σ=1 forces logits to diverge) and two fixes measured by pre-training BERT-base from scratch on MLM; gated attention costs ≈`d_model` parameters per layer and improves FP perplexity 4.49 → 4.45. | [pdf](pdf/2306.12929.pdf) |
| `darcet2024registers` | Vision Transformers Need Registers | ICLR 2024 · 2309.16588 | whitepaper §5.2 — the remedy half of the sink question in a *bidirectional* stack: models recycle low-information positions as scratch (≈10× output norm, ~2% of positions); adding `N` learnable register tokens removes the artifact entirely at no quality cost, with one register sufficient. | [pdf](pdf/2309.16588.pdf) |
| `mutisya2026attentionsinks` | Attention Sinks in Massively Multilingual Neural Machine Translation | arXiv preprint, May 2026 · 2605.01229 | whitepaper §5.1/§9 — the only measurement found of attention sinks in **encoder–decoder cross-attention**: non-content source tokens absorb 83–91% of cross-attention mass in NLLB-200, which halves any statistic read off unfiltered attention. Preprint; read with its caveats. | [pdf](pdf/2605.01229.pdf) |
| `schlatt2025setencoder` | Set-Encoder: Permutation-Invariant Inter-Passage Attention for Listwise Passage Re-Ranking with Cross-Encoders | ECIR 2025 · 2404.06912 | whitepaper §5.1 — SCMD's encoder construction built and trained by someone else: `k = 100` items processed in parallel with **per-item positional encodings restarting at zero**, permutation-invariant by construction, as effective as the state of the art. The direct counter-datapoint to `ratner2023pcw`'s `B = 5–7`. | [pdf](pdf/2404.06912.pdf) |
| `zeng2022boosting` | Boosting Distributed Training Performance of the Unpadded BERT Model | arXiv preprint (Baidu), Aug 2022 · 2208.08124 | whitepaper §5.2/§5.4 — the training-side primary source for un-padding: the `(B·L) → Σ real tokens` merge with a prefix-sum offset array (i.e. `cu_seqlens`), length grouping, and 20–52% on the attention module; plus the length histogram framing (23.2% of Wikipedia samples reach the padded length). | [pdf](pdf/2208.08124.pdf) |
| `ivanov2021datamovement` | Data Movement Is All You Need: A Case Study on Optimizing Transformers | MLSys 2021 · 2007.00072 | whitepaper §5.4 — the cause underneath the padding penalty: **39% of BERT training runtime is in operators holding 0.2% of the flop** (statistical normalization 25.5%, element-wise 13.5%), all strictly linear in real positions. Padding costs its share of *runtime*, not of FLOPs. | [pdf](pdf/2007.00072.pdf) |
| `zhang2024raft` | RAFT: Adapting Language Model to Domain Specific RAG | COLM 2024 · 2403.10131 | whitepaper §7.1/R2 — the only ablation of the *train-time* distractor count and of the fraction of training examples containing the gold at all; training with more distractors beats training with none, and `P = 100%` gold is measured to be sub-optimal — which SCMD's sufficiency invariant forecloses by construction. | [pdf](pdf/2403.10131.pdf) |
| `chowdhury2026middleatbirth` | Lost in the Middle at Birth: An Exact Theory of Transformer Position Bias | arXiv preprint, Mar 2026 · 2603.10123 | whitepaper §5.1/R5 — the U-shape derived in closed form as a property of **causal masking plus residual connections at random initialization**, identical with and without RoPE; SCMD's bidirectional stacks lack the causal half, so the mechanism is architecturally absent rather than merely unexercised. Preprint. | [pdf](pdf/2603.10123.pdf) |

---

## CLAUDE.md rows

Append to **Tier G.2** in `CLAUDE.md`'s index.

| key | paper | substantiates | local |
|---|---|---|---|
| `wang2021posbert` | On Position Embeddings in BERT | whitepaper §5.1 — 13 positional schemes inside one bidirectional MLM pre-training run; the learned absolute table is never notably beaten, and it wins by special-casing an unshiftable fixed-role position | [notes](references/notes/wang2021posbert.md) · *no pdf* |
| `he2021deberta` | DeBERTa | whitepaper §5.1 — absolute positions moved from the input layer to the decoding head, ablated at base scale: 0.1–1.4 points | [notes](references/notes/he2021deberta.md) · [pdf](references/pdf/2006.03654.pdf) |
| `sinha2021maskedorder` | Order Word Matters Pre-training for Little | whitepaper §5.1 — shuffling word order in MLM pre-training costs 3.3 GLUE points; **removing the position table costs far more** | [notes](references/notes/sinha2021maskedorder.md) · [pdf](references/pdf/2104.06644.pdf) |
| `clark2019bertattention` | What Does BERT Look At? | whitepaper §5.1/§5.2 — >50% of attention in layers 6–10 lands on `[SEP]`, 1.6% of positions, with near-zero gradient: the no-op | [notes](references/notes/clark2019bertattention.md) · [pdf](references/pdf/1906.04341.pdf) |
| `kobayashi2020attention` | Attention is Not Only a Weight | P4 instrumentation — measure `‖α·f(x)‖`, not `α`; weight and contribution are negatively correlated on exactly the content-free tokens | [notes](references/notes/kobayashi2020attention.md) · [pdf](references/pdf/2004.10102.pdf) |
| `bondarenko2023quantizable` | Quantizable Transformers | whitepaper §5.2/R8 — the softmax's Σ=1 forces a no-op sink; gated attention gives one for ≈`d_model` params/layer, measured on BERT-base MLM from scratch | [notes](references/notes/bondarenko2023quantizable.md) · [pdf](references/pdf/2306.12929.pdf) |
| `darcet2024registers` | Vision Transformers Need Registers | whitepaper §5.2 — a bidirectional stack recycles redundant positions as scratch; `N` register tokens remove it at no quality cost, one is enough | [notes](references/notes/darcet2024registers.md) · [pdf](references/pdf/2309.16588.pdf) |
| `mutisya2026attentionsinks` | Attention Sinks in Multilingual NMT | whitepaper §5.1/§9 — 83–91% of **cross-attention** mass on non-content source tokens in an encoder-decoder; any attention statistic must renormalise over content first | [notes](references/notes/mutisya2026attentionsinks.md) · [pdf](references/pdf/2605.01229.pdf) |
| `schlatt2025setencoder` | Set-Encoder | whitepaper §5.1 — `k = 100` items, positions restarting at zero per item, trained and permutation-invariant: `K = 64` is no longer unsupported | [notes](references/notes/schlatt2025setencoder.md) · [pdf](references/pdf/2404.06912.pdf) |
| `zeng2022boosting` | Boosting Distributed Training of the Unpadded BERT Model | whitepaper §5.2/§5.4 — the un-padded training layout (`cu_seqlens`), length grouping, and why the load-imbalance objection is a cluster objection | [notes](references/notes/zeng2022boosting.md) · [pdf](references/pdf/2208.08124.pdf) |
| `ivanov2021datamovement` | Data Movement Is All You Need | whitepaper §5.4 — 39% of BERT training runtime sits in operators holding 0.2% of the flop; padding costs its share of runtime, not of FLOPs | [notes](references/notes/ivanov2021datamovement.md) · [pdf](references/pdf/2007.00072.pdf) |
| `zhang2024raft` | RAFT | whitepaper §7.1/R2 — training with distractors beats training without; `P = 100%` gold is measured sub-optimal, and C1 forecloses the alternative | [notes](references/notes/zhang2024raft.md) · [pdf](references/pdf/2403.10131.pdf) |
| `chowdhury2026middleatbirth` | Lost in the Middle at Birth | whitepaper §5.1/R5 — the U-shape is causal masking + residuals at initialization, identical with and without RoPE; SCMD has no causal mask | [notes](references/notes/chowdhury2026middleatbirth.md) · [pdf](references/pdf/2603.10123.pdf) |

---

## whitepaper Appendix B rows

Format is the existing `| *Title* (id) | key | relation |`.

| work | key | relation |
|---|---|---|
| *On Position Embeddings in BERT* (ICLR 2021) | `wang2021posbert` | 13 PEs benchmarked in one bidirectional MLM pre-training setup at 110M; the fully-learnable absolute table tops GLUE (82.2) and is never notably outperformed, while no PE at all costs 5.6 GLUE points and 53 SQuAD F1 |
| *DeBERTa: Decoding-enhanced BERT with Disentangled Attention* (2006.03654) | `he2021deberta` | Moving absolute positions from the input layer to the decoding head is worth 0.1–1.4 points against a from-scratch RoBERTa re-implementation at base scale |
| *Masked Language Modeling and the Distributional Hypothesis* (2104.06644) | `sinha2021maskedorder` | An MLM pre-trained on fully shuffled word order loses only 3.3 GLUE points, but a model with no positional embeddings at all loses far more — the table buys binding, not syntax |
| *What Does BERT Look At?* (1906.04341) | `clark2019bertattention` | Over half of BERT's attention in layers 6–10 lands on `[SEP]` — 1.6% of positions — with near-zero gradient, i.e. a learned no-op |
| *Attention is Not Only a Weight* (2004.10102) | `kobayashi2020attention` | Attention weight and norm-weighted contribution are negatively correlated on `[SEP]` (Spearman −0.69) and uncorrelated on ordinary tokens (−0.06); the sink absorbs weight and moves nothing |
| *Quantizable Transformers* (2306.12929) | `bondarenko2023quantizable` | The softmax's unit-sum constraint forces logits to diverge when a head wants a no-op; gated attention supplies one at ≈`d_model` extra parameters per layer, improving BERT-base MLM perplexity 4.49 → 4.45 and cutting the max activation ∞-norm 735 → 39 |
| *Vision Transformers Need Registers* (2309.16588) | `darcet2024registers` | Bidirectional transformers recycle redundant positions as internal scratch (≈10× output norm, ~2.37% of tokens); `N` learnable register tokens remove the artifact entirely, one suffices, four used |
| *Attention Sinks in Massively Multilingual NMT* (2605.01229) | `mutisya2026attentionsinks` | Non-content source tokens absorb 83–91% of cross-attention mass in NLLB-200; filtering them roughly doubles measured content-level similarity (36.7% → 70.7%) |
| *Set-Encoder* (2404.06912) | `schlatt2025setencoder` | `k = 100` passages encoded in parallel with per-item positions restarting at zero — permutation-invariant by construction, as effective as state-of-the-art listwise re-rankers, at minimal overhead over a pointwise encoder |
| *Boosting Distributed Training Performance of the Unpadded BERT Model* (2208.08124) | `zeng2022boosting` | Only 23.2% of Wikipedia samples reach the padded length; the un-padded layout is a merged `(batch × max_seq_len)` buffer plus a prefix-sum offset array, worth 20–52% on the attention module against Apex FMHA |
| *Data Movement Is All You Need* (2007.00072) | `ivanov2021datamovement` | Tensor contractions are 99.8% of BERT training FLOPs but 61% of runtime; statistical normalization and element-wise ops are 0.2% of FLOPs and 39% of runtime |
| *RAFT: Adapting Language Model to Domain Specific RAG* (2403.10131) | `zhang2024raft` | Fine-tuning with only the gold document is worse than including distractors; the optimal fraction of training examples containing the gold ranges 40–100% and is not 100% in two of three datasets |
| *Lost in the Middle at Birth* (2603.10123) | `chowdhury2026middleatbirth` | The U-shaped position bias is derived in closed form from causal masking plus residual connections and is present at random initialization, identical with and without RoPE (Spearman 0.99) |

---

## Findings

Eight items. **F11, F12 and F13 would change what P4 builds. F14 and F16 change what P4
*measures*. F15 closes an open question in SCMD's favour.** Numbering continues the second pass's
F1–F10; every `[m]` is a committed SCMD measurement and `[d]` is arithmetic shown inline.

### F11 — a `BlockMask` at FlexAttention's default block size recovers 16×, not 65×, because `Lp = 80` is smaller than the block. The reshape is not an alternative; it is the only option that gets the sparsity

F1 established that SCMD's encoder is 98.5% block-sparse and recommended "`flex_attention` with a
`BlockMask`, **or** a batched reshape `(B·K, Lp)`". Those two are **not** equivalent, and the reason
is a granularity mismatch F1 did not price.

> "their memory footprint scales with O(⌈Q LEN/BS⌉ × ⌈KV LEN/BS⌉), where BS is the block size (=128
> by default)" — `dong2024flexattention` §4, "Overhead Analysis"

**`Lp = 80 < 128`.** No `128 × 128` tile can lie entirely inside one slot, so no tile is fully
unmasked; and because a 128-wide tile spans 2–3 slots, the live band around the diagonal is three
tiles wide instead of one. Exact enumeration over SCMD's layout (`Lt = 128` target positions then 64
slots of 80, `N = 5,248`) [d]:

| BlockMask `BS` | tiles | live tiles | live % | recoverable factor | useful work inside computed tiles |
|---|---|---|---|---|---|
| **128 (default)** | 1,681 | **105** | 6.25% | **16.0×** | **24.8%** |
| 64 | 6,724 | 212 | 3.15% | 31.7× | 49.1% |
| 32 | 26,896 | 560 | 2.08% | 48.0× | 74.3% |
| **16** | 107,584 | 1,664 | 1.55% | **64.7×** | **100.0%** |

The ideal is 64.65× (`5248² / (128² + 64·80²)`). **At the default block size a `BlockMask` throws
away three quarters of the work it schedules.** `BS = 16` is exact — 80 and 128 are both multiples of
16 — but 16-wide tiles are below the tensor-core tile size and the metadata grows 64×.

**Action, P4: implement encoder self-attention as the `(B·K, Lp)` reshape (equivalently
FlashAttention-2 `varlen` with `cu_seqlens` — `zeng2022boosting` §IV.A.1 is the layout written
down), not as one 5,248-token sequence under any mask.** The reshape gets 100% useful work with no
mask tensor at all, and `dao2024flashattention2` §3.3's occupancy argument says `B × K × heads`
thread blocks saturate the GPU trivially. If `flex_attention` is used anyway, **pass
`BLOCK_SIZE = 16` explicitly** and know it costs kernel efficiency. F1's "never dense SDPA with a
materialised boolean mask" (27.5 MB/example, 0.88 GB at micro-batch 32 [d]) stands unchanged.

### F12 — `<pad>` in the encoder and the no-op sink are the *same* phenomenon, and the obvious fix has the wrong sign

F6 recorded the `<pad>` sink as "unmeasured anywhere". It is measured, three times, and the picture
is coherent:

- **Bidirectional self-attention:** `clark2019bertattention` §3.2 — "over half of BERT's attention in
  layers 6-10 focuses on [SEP]", against a uniform expectation of ~1/64, with gradients that go
  "very small" from layer 5 on.
- **Encoder–decoder cross-attention:** `mutisya2026attentionsinks` — non-content source tokens take
  **83–91%** of cross-attention mass in NLLB-200, and the paper's own mechanism is *structural
  ubiquity*: "the decoder distributes residual attention mass to tokens that are present in every
  sentence".
- **Why:** `bondarenko2023quantizable` abstract — "To achieve the exact zeros needed in the attention
  matrix for a no-update, the input to the softmax is pushed to be larger and larger during training".

**SCMD ships ~2,600 always-present, information-free positions per example and cross-attends over all
of them at every canvas position and every denoising step.** By every criterion in this literature
they are the ideal sink. **So the prior is: the majority of SCMD's cross-attention mass will land on
`<pad>`, and that is the model working, not failing.**

**The actionable inversion:** masking `<pad>` to −∞ — or removing it, which is what un-padding does —
deletes the escape valve. The heads still need a no-op and must manufacture one out of a **real
premise slot**, which in SCMD is a *pointer target*. That is R9 (pointer/vocab logit competition) and
R2 (spurious selection) at once. **If P4 adopts un-padding for F2's throughput reasons, it must ship
a no-op escape in the same change.** Two options, both measured:

| option | cost | evidence |
|---|---|---|
| **gated attention** on decoder cross-attention | ≈`d_model` = 512 params/layer, <0.01% of the model | `bondarenko2023quantizable` Table 2: BERT-base MLM 4.49 → 4.45 ppl, max ∞-norm 735 → 39 |
| **`N` register slots** in the encoder memory | 4 of 5,248 positions (0.08%), `4 × d` = 2,048 params | `darcet2024registers` §3.2: one register removes the artifact, four used, "does not degrade performance" |

Registers are the cheaper and more SCMD-shaped of the two (they live in the memory, which is exactly
where the pads were). Gated attention is the more general. **Pre-register one, conditional on F14's
instrument.**

### F13 — padding costs its share of *runtime*, not of FLOPs, and the difference is the whole F2 budget

`ivanov2021datamovement` §1 partitions a BERT training iteration: tensor contractions are **99.80% of
flop and 61.0% of runtime**; statistical normalization is **0.17% of flop and 25.5% of runtime**;
element-wise is **0.03% and 13.5%**.

> "Over a third (37%) of the runtime in a BERT training iteration is spent in memory-bound operators"

Those 39% of runtime scale **strictly linearly in the number of positions processed** with no `O(L²)`
term. A `<pad>` position costs its full share of them for zero flop. **So an estimate that prices
SCMD's padding as "half the encoder FLOPs" understates it**, and the understatement is exactly the
39% that a FLOP-count cannot see. This is the mechanism under `zhai2023bytetransformer`'s 24.7% for
un-padding the non-attention stack alone, and the two agree.

Two consequences for P4's ordering:
1. **Re-pin §5.4's ms/step with a fused stack (`torch.compile`, fused norm) before treating the
   geometry as the problem.** The 39% is what fusion attacks and it is cheaper than any `Lp`
   decision, which is a corpus rebuild.
2. The reshape in F11 is right on this axis too: putting slots in the batch dimension is the layout
   that makes per-position operators contiguous and fusible.

### F14 — the P4 instrument F6 asked for would have been misleading; here is the corrected one-liner

F6's ask was "log per-layer cross-attention mass on `<pad>` versus content positions". On F12's
evidence that number is *expected* to be large in a healthy model, so it cannot be read as a defect.
`kobayashi2020attention` supplies the correction: attention weight and the norm-weighted contribution
`‖α·f(x)‖` are **negatively correlated on exactly the content-free tokens** — Spearman **−0.69** on
`[SEP]`, **−0.34** `[CLS]`, **−0.25** punctuation, **−0.06** on everything else (Table 2) — so the two
cancel and the sink moves almost no information.

> "The vectors for specific tokens—[CLS], [SEP], and punctuations—have remarkably large attention
> weights … In contrast, our norm-based analysis demonstrated that the contributions of vectors
> corresponding to these tokens were generally small" — `kobayashi2020attention` §4.2

**Instrument to add at P4 — two scalars per decoder layer, both already materialised in the
cross-attention forward:**

```
pad_weight_frac  = Σ_{k ∈ pad} α_k                    / Σ_k α_k
pad_contrib_frac = Σ_{k ∈ pad} ‖α_k · V_k‖            / Σ_k ‖α_k · V_k‖
```

- large first / small second → healthy no-op. **Leave the pads in.** Do not mask them to −∞.
- large **both** → padding is entering the decoder state. Un-padding becomes a *quality* fix and F13's
  throughput argument becomes free.

Two more one-liners fall out of the same literature and cost nothing:
- **max activation ∞-norm per epoch** (`bondarenko2023quantizable`: 735 in vanilla BERT-base, 21–39
  with a no-op escape) — also R8's detector, also `wortsman2023proxies`' ask.
- **output-norm histogram over encoder positions, bucketed by `is_pad` and within-slot index**
  (`darcet2024registers`: recycled positions sit at ~10× the median norm on ~2.37% of tokens).

**A reporting rule, not an instrument:** any SCMD statistic computed over cross-attention — §9's
ablations, any premise-selection evidence — must renormalise over content positions first.
`mutisya2026attentionsinks` measures that failing to do so halves the effect being reported (36.7%
raw against 70.7% filtered).

### F15 — F7 is answered, and `K = 64` is no longer unsupported

The second pass recorded: *"`K = 64` with shared positions is unmeasured territory"*, with
`ratner2023pcw`'s "diminishing returns around `B` in the range of 5 to 7" as the nearest and most
uncomfortable data point.

**`schlatt2025setencoder` (ECIR 2025) is the missing measurement.** It processes `k = 100` passages
in parallel as separate sequences, and:

> "Each input sequence's positional encodings start from zero, so no information about the passage
> order is encoded" — §3

which is SCMD's per-slot table verbatim. Trained, evaluated on TREC DL and TIREx, it is "as effective
as state-of-the-art re-rankers … robust to input permutations and orders of magnitude more
efficient", at 110M/330M on a single A100, with "only minimal overhead" over a pointwise encoder.
**PCW's ceiling was a property of the untrained condition** — exactly the second pass's own discount
(i) — and the trained condition does not show it at 100 items.

`zhang2024raft` adds the train-time half: training with distractors beats training with only the
gold, and the trained model degrades more slowly as the test-time item count grows. SCMD trains at
`K = 64` with distractors from step 1 and evaluates at `K = 64` — the matched condition.

Two riders worth carrying, both from the same papers:
- **Set-Encoder's own headline is that inter-item attention buys nothing on plain relevance ranking
  and only pays under a *novelty* objective** — where the right answer for one item depends on the
  others. **SCMD is in that regime by construction** (`BASE` is sufficient as a *set*; `paraphrase`
  deliberately makes two slots interchangeable-looking). That is a positive argument for the
  cross-attending decoder over any per-slot-scored alternative and belongs in §5.1.
- **`zhang2024raft` §4.4 measures that `P = 100%` gold in training is *sub-optimal*** (optimum 40/60/100
  by dataset). **SCMD cannot adopt `P < 100` without breaking C1** — an insufficient `BASE` has no
  correct pointer answer. This is a known, forced divergence from RAG-finetuning best practice and
  §7.1 should say so rather than leave it unstated; the place to revisit it is the Lean-reward
  finetuning step, where "no proof exists from this `BASE`" is a legitimate label.

### F16 — `wang2021posbert` obtained: the learned absolute table is confirmed, and the reason it wins is a mechanism SCMD's slot layout has in a stronger form

The second pass's F4 concluded from indirect evidence that "nothing supports moving SCMD off the
learned absolute table". The direct evidence now exists and agrees — **13 positional schemes, one
bidirectional MLM pre-training setup, 110M parameters, 11 tasks, 5 runs each.**

GLUE mean: no PE **76.6**, learned absolute **82.2**, best overall 82.5 (learned APE + learnable sin.
RPE), worst real scheme 80.5. SQuAD V1.1 F1: no PE **36.47**, learned absolute **89.44**, best 90.72.

> "Tab. 3 shows that the fully-learnable APE (a.k.a, BERT-style APE) performs well in GLUE. No PE
> variants, especially BERT with solely APEs or RPEs, notably outperform the fully-learnable APE."
> — §5.1

**The mechanism matters more than the ranking.** Table 2 shows the learned table's translation
invariance is 0.5030 *with* `[CLS]`/`[SEP]` counted and **0.0143 without** — a 35× gap, worse than
every other APE on the first and better on the second. Its one measured advantage is handling an
**unshiftable fixed-role position**. **SCMD's slot has exactly that structure and more of it:** the
randomised premise name sits at a fixed offset at the head of all 64 slots in all 192,836 examples.
So the property the learned table is measured to be uniquely good at is the property SCMD's slot
layout demands. That is a *positive* argument for the current design, not just an absence of a
negative one — and `he2021deberta` (absolute positions kept because relative ones cannot separate two
identically-contextualised words) and `sinha2021maskedorder` (the table survives total destruction of
word order, so it buys *binding*) reach it independently. **Three sources converge; pin the learned
table in `[S9.thresholds]` and spend no pilot arm on it.**

Two bounds the same paper supplies:
- **The usable positional signal reaches 5–20 offsets**, and fixed sinusoidal PEs "can only strictly
  perceive a maximum distance of 50" (§3.1/§6.2). `Lp = 80` contains positions the architecture
  cannot distinguish by distance. Third independent confirmation after `shaw2018relative`'s `k = 2`
  plateau and `haviv2022nopos`. Not an argument to cut `Lp` — the budget is a coverage gate — but it
  says the quality cost of cutting it is smaller than a token count suggests.
- **The cheap arm is the `learnable sinusoidal APE` (`D/2` = 256 params against 40,960), not RoPE**,
  and it loses 1.6 GLUE points. Its wins are all on span prediction, whose defining feature SCMD does
  not have. **Save the arm.**

### F17 — lost-in-the-middle is architecturally absent from SCMD, not merely unexercised, and the claim is now two-source

F6 argued the position half of lost-in-the-middle "is not instantiated" because SCMD has no slot
index for `bias(k)` to be a function of. `chowdhury2026middleatbirth` derives the U-shape in closed
form and finds it needs **two** ingredients:

> "the U-shape is already present at initialization, before any training or positional encoding takes
> effect. It is an inherent geometric property of the causal decoder with residual connections."

Causal masking supplies the primacy tail (via Cesàro-matrix mixing); residual connections supply the
recency anchor. **SCMD has the residual half and not the causal half** — both stacks are bidirectional
and the decoder's cross-attention is unmasked in the slot direction — and a recency anchor with no
primacy tail is not a U. The paper also measures that removing RoPE from an untrained 24-layer Qwen2
leaves the topology **identical** (Spearman 0.99), which decouples the positional-scheme question
(F16) from this one entirely.

It further closes an open problem the library's own `wu2025positionbias` entry left: that paper's
attention-only model predicts *pure primacy*, not a U, and its authors flagged the gap. Two
independent treatments now agree the causal mask is the necessary ingredient.

**One residual, and it is cheap:** the recency anchor comes from residuals alone, and SCMD's decoder
has those over an ordered `Ly = 384` canvas. **Diagnostic: per-canvas-position unmasking rate and
loss, to check the tail of `Ly` is not systematically finalised first.** S14's AFP/τ machinery
(`zhong2026parallelism`) already produces the ordering data, so this is free.

### F18 — the scaled-sinusoidal recommendation traces to a footnote in a paper that never ablated it

Question (e) asked whether `hua2022transformerquality` (2202.10447, *Transformer Quality in Linear
Time*) supports scaled sinusoidal positions. **It does not.** `geiping2023cramming` §"Embedding"
says:

> "We implement scaled sinusoidal positional embeddings as described in Hua et al. (2022), finding
> incremental benefits over learned or unscaled sinusoidal embeddings."

Reading the cited paper: `ScaledSin` appears **only** in Tables 8/9/10 as a configuration row and in
one footnote — *"ScaleSin re-scales sinusoidal position embedding (Vaswani et al., 2017) with a
lin[e]arnable scalar for stability"* — plus pseudocode in Appendix (Code 2). **There is no ablation,
no comparison, and no measurement of scaled versus learned or unscaled anywhere in the paper.** Every
model in that paper that uses `ScaledSin` also uses RoPE, so the two are confounded by construction.

**So the only measurement behind the recommendation is Cramming's own one-sentence "incremental
benefits", unquantified.** Against `wang2021posbert`'s 13-way comparison at the same scale in the
same stack type, that is not evidence to move on. **The PDF was fetched, read, and not archived; the
key is not added.** Recorded here so a fourth pass does not re-derive the chain. `geiping2023cramming`
is agent A's note — see Handoffs.

---

## Searched and rejected

- **`hua2022transformerquality` (2202.10447, ICML 2022)** — fetched to `/tmp`, title-verified, read in
  full, **rejected**; PDF not placed in `references/pdf/` so no orphan exists. Reason in F18: the
  ScaledSin claim is a table row and a footnote with no ablation, and every ScaledSin model in the
  paper also carries RoPE. Its actual contribution (GAU / mixed-chunk linear attention) is off this
  lane's surface and its bidirectional MLM arm at 110M is confounded across three simultaneous
  changes — the exact defect `narang2021modifications` warns about.
- **"Attention Basin: Why Contextual Position Matters in Large Language Models" (2508.05128)** —
  deferred by the second pass; **re-rejected with a reason.** Fetched the abstract only. It measures
  item-level attention in *decoder-only causal* LLMs and proposes a training-free reranking method
  (AttnRank) for deployment. Its mechanism is the one `chowdhury2026middleatbirth` and
  `wu2025positionbias` both trace to causal masking, which SCMD lacks; and its remedy — reorder items
  to put salient content in high-attention positions — is meaningless in a permutation-invariant
  encoder. No bearing on the `<pad>` sink.
- **"Position Bias Correction is Insufficient for One-Pass Attention Sorting" (2606.27793)** —
  deferred by the second pass; **re-rejected.** Abstract only. A negative result about iterative
  document reordering in long-context causal LLMs at 7B. Deployment-time reranking, causal, no
  bidirectional arm, nothing about padding.
- **`xiao2024streamingllm` (2309.17453)** — the attention-sink origin. Not added: `gu2025attentionsink`
  (Tier G.1, agent A) is the controlled ~60M-scale study of the same phenomenon and is already held,
  and `clark2019bertattention` is the bidirectional-encoder version with the number this lane needed.
  Adding the origin would duplicate G.1's territory.
- **`sun2024massiveactivations` (2402.17762)** — proposes explicit learned attention bias `k'/v'` as a
  sink replacement, which is a third variant of F12's fix. Not added: measured on decoder-only LLMs at
  ≥7B, and `bondarenko2023quantizable` (masked objective, BERT-base, from scratch) and
  `darcet2024registers` (bidirectional, ablated register count) between them cover the mechanism and
  both shapes of remedy at scales closer to SCMD's.
- **`fang2021turbotransformers` (2010.05680, PPoPP 2021)** — variable-length *inference* serving with a
  memory allocator and batch scheduler. Overlaps `zhai2023bytetransformer` on the un-padding half and
  adds only serving-side machinery SCMD has no use for; `zeng2022boosting` is the training-side source
  this lane was missing.
- **`dufter2022position` (2102.11090, Computational Linguistics 2022)** — the position-encoding
  taxonomy survey. A survey with no measurements of its own; every scheme it catalogues is already
  represented in G.2 by a primary source.
- **`shah2024flashattention3` (2407.08608)** — Hopper-specific (WGMMA, TMA, FP8). node1 is an Ada
  RTX 4090; none of the mechanism is available. `dao2024flashattention2` is the kernel SCMD runs.
- **`likhomanenko2021cape` (2106.03143)** — on the second pass's rejected list; no new reason arose,
  not re-fetched.
- **Existing G.2 and G.1 keys cross-referenced rather than duplicated**: `ratner2023pcw`,
  `ruoss2023randomized`, `shaw2018relative`, `su2024roformer`, `haviv2022nopos`, `ke2021tupe`,
  `kazemnejad2023nope`, `sinha2022curiousape`, `krell2022packing`, `zhai2023bytetransformer`,
  `dong2024flexattention`, `dao2022flashattention`, `dao2024flashattention2`, `zhao2024seqcomposition`,
  `hsieh2024foundinmiddle`, `wu2025positionbias`, `jin2025longcontextrag`, `hsia2025ragged`,
  `izacard2021fid`, `hofstatter2023fidlight`, `jaegle2022perceiverio`, `wagstaff2019limitations`,
  `gu2025attentionsink`, `geiping2023cramming`, `warner2024modernbert`, `portes2023mosaicbert`,
  `kim2025rainbowpadding`, `zhong2026parallelism`, `wortsman2023proxies`.

### Queries run that produced nothing new (so a fourth pass need not repeat them)

- OpenReview retrieval for `onxoVA9FxMw`: `openreview.net/pdf?id=…`, the content-hash endpoint
  `openreview.net/pdf/be0283e323f1b118c975dbc46f7f75c59b467fe0.pdf`, `api.openreview.net/notes?id=…`,
  `api2.openreview.net/notes?id=…` — **all HTTP 403 `ChallengeRequiredError`** under Chrome and
  Mozilla user agents. Semantic Scholar's graph API rate-limited (429) on both attempts. **The
  Wayback Machine works and is the recorded route.**
- "quality vs number of items for a multi-item encoder **trained from scratch**" — **still no answer.**
  Everything found (`schlatt2025setencoder`, `izacard2021fid`, `hofstatter2023fidlight`,
  `zhang2024raft`, `hsia2025ragged`, `jin2025longcontextrag`) fine-tunes a pretrained checkpoint.
  **F15 weakens F7 substantially but does not close it; §9's `K` ablation remains the project's own
  answer.**
- "attention mass on padding tokens, encoder-decoder cross-attention" — the only direct hit is
  `mutisya2026attentionsinks`, and its sinks are `</s>` and language tags rather than `<pad>`.
  **Nobody has measured attention on `<pad>` specifically.** F14's instrument would be, as far as this
  pass can tell, novel.
- "per-slot position table shared across parallel items, measured" — `schlatt2025setencoder` and
  `ratner2023pcw` are the two systems that do it; **neither ablates it against a per-item offset
  table**, so the construction is used and never priced.
- "block-diagonal attention kernel efficiency at 64–128 token blocks" — no measurement found. F11's
  table is derived from `dong2024flexattention`'s stated default block size plus exact enumeration
  over SCMD's own layout; **it is arithmetic, not a citation, and P4 should confirm it empirically
  when the encoder is written.**

---

## Handoffs

- **Agent A (architecture).** Three items.
  1. **`geiping2023cramming`'s scaled-sinusoidal sentence is a dead-end citation** (F18). The note
     may want a line: Cramming's own "incremental benefits" is the only measurement; `hua2022transformerquality`
     never ablated it and confounds it with RoPE. Not a correction to A's note as written — a
     provenance caveat.
  2. **`gu2025attentionsink`'s conclusion is in mild tension with `bondarenko2023quantizable`.** A's
     note concludes the sink is unlikely to appear in SCMD because SCMD's 31.6M unique tokens sit
     below the bottom of that paper's 50M-token sweep, and therefore "the attention-sink literature
     is **not** a design input for P4". But `bondarenko2023quantizable` observes the same no-op
     behaviour in **BERT-base pre-trained from scratch on a masked objective**, and
     `clark2019bertattention` observes it in a released BERT checkpoint. The two literatures measure
     different things (where softmax mass goes vs. whether logits diverge), and SCMD can have the
     first without the second — see F12/F14. **Suggest softening "not a design input" to "not a
     design change, but two cheap instruments".** A owns the note; flagged, not edited.
  3. **The ModernBERT / MosaicBERT un-padding half is still uncovered** and A's notes explicitly
     defer it ("unpadding … are agent B's territory"). It is now covered by *primary* sources on this
     side — `zeng2022boosting` (the training layout and grouping) and `ivanov2021datamovement` (why it
     pays) — so **the cleanest merge is a one-line cross-reference from A's two notes to those keys**,
     rather than a new G.2 entry duplicating ModernBERT.
- **Agent C (diffusion objective).** `kim2025rainbowpadding` (already G.3) is the *decoder*-side
  padding story; F12/F14 here are the *encoder*-side one, and they are different failure modes with
  the same token. Worth a mutual cross-reference so a reader does not conflate `<eos>` overflow on the
  canvas with `<pad>` sinking in the memory. No new entry requested.
- **Agent D (optimiser / schedule / numerics).** `bondarenko2023quantizable` produces an R8-relevant
  number D's lane will want: **max activation ∞-norm 735 ± 55 in vanilla BERT-base from scratch**,
  falling to 21–39 with a no-op escape, with the causal chain *softmax no-op → diverging logits →
  activation outliers → fragile low-precision numerics*. That is the same detector
  `wortsman2023proxies` asks for and it interacts with the bf16 + fp32-master decision
  (`micikevicius2018mixed`, `zamirai2021bfloat16`). Cross-reference, not a new entry.

---

## Merge notes for whoever integrates

1. **`tests/unit/test_refs_library.py` needs a one-line edit — the only `tests/` change this pass
   requires.** `wang2021posbert` has no arXiv preprint, so it must join `NO_PDF`:
   ```python
   NO_PDF = frozenset({"robertson2009bm25", "meng2009relevance", "clune2024duper",
                       "carneiro2019leantt", "wang2021posbert"})
   ```
   and the comment above it should gain the reason, in the file's existing idiom: *ICLR 2021 with no
   arXiv preprint; OpenReview now serves HTTP 403 to scripted clients, and the note names and quotes
   its public copy with the retrieval command.* **The retrieved PDF is deliberately NOT placed in
   `references/pdf/`** — it has no eprint to be keyed by and would orphan under
   `test_every_archived_pdf_is_claimed_by_a_bib_entry`.
2. **`MIN_KEYS` in the same file is 130 and must rise.** This pass adds 13 keys; three siblings are
   adding more. **Re-derive once, after all four merges, from `scmd.bib`.** Same for
   `MIN_CHECKED_FRAGMENTS` / `MIN_QUOTING_NOTES` in `test_refs_quotes.py` — this pass alone adds 187
   fragments across 12 PDF-backed notes (`wang2021posbert` is not PDF-backed and contributes nothing
   to that test).
3. **`.githooks/large-allowlist`** — `test_the_allowlist_comment_states_the_pdf_count_it_actually_covers`
   asserts the stated count and size against the directory. **This pass adds 12 PDFs / 37 MB.** At the
   time of writing the directory already held 241 PDFs / 610 MB with siblings still fetching.
   **Update the comment once, after all four merges, from the filesystem — do not add 12 to whatever
   number is written there now.**
4. **Four indexes must move together** — `scmd.bib`, `references/INDEX.md` (Tier G.2 table),
   `CLAUDE.md` (Tier G.2 index), `whitepaper.md` Appendix B. Rows for all four are above.
   `test_refs_library.py` asserts the key sets are equal.
5. **`references/INDEX.md`'s Tier G header sentence** states entry and fragment counts; both need
   re-deriving after all four passes merge. `CLAUDE.md`'s Tier G intro paragraph carries the same
   numbers ("145 entries", "the second added 64 with 0 withdrawals") and needs the same treatment —
   plus a third-pass sentence.
6. **`references/DISCREPANCIES.md` — one candidate entry, at the merger's discretion.** F18 is not a
   misquote in this repo: `geiping2023cramming`'s note quotes Cramming correctly, and Cramming
   describes its own finding accurately. What is wrong is the *implication* a reader draws — that
   `hua2022transformerquality` supports scaled sinusoidal embeddings, when it contains no such
   measurement. If DISCREPANCIES.md tracks citation-chain provenance as well as verbatim accuracy,
   this belongs there; if it tracks only quotes, it does not. **Nothing in this pass required a quote
   correction or withdrawal.**
7. **Verification replica** at `/home/maxbrain/.claude/jobs/2b76a831/tmp/g2p3/{verify.py,keymap.txt}`
   plus `wang2021posbert.pdf`. Not committed and not needed once the bib entries land — at which
   point `test_refs_quotes.py` covers the 12 PDF-backed notes natively. **`wang2021posbert` will
   never be covered by it**, which is the standing cost of the NO_PDF row; its 13 fragments were
   checked once, here, against the retrieved file.
8. **No note outside `references/notes/<my 13 keys>.md` was edited, no PDF I did not fetch was
   touched, and nothing was committed.**

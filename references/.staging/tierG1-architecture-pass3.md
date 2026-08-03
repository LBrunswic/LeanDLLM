# Tier G.1 — architecture, third pass (2026-08-03)

**16 new entries — 15 PDF-backed, 1 NO_PDF.** Every verbatim fragment was checked against
`pdftotext` output *before* it was written, using a standalone mirror of `test_refs_quotes.py`'s own
extractor and normaliser (script at `/home/maxbrain/.claude/jobs/2b76a831/tmp/g1p3/check.py`):

> **144 fragments across 16 notes, 0 unreproducible.**

The NO_PDF entry (`huang2020tfixup`) was checked against the PMLR PDF the note names; its 12
fragments are included in the 144 and reproduce from
`https://proceedings.mlr.press/v119/huang20f/huang20f.pdf`.

No existing note, index, bib or test file was touched. One PDF was fetched and then deleted unused
(`2602.04556`, PIT — see *Searched and rejected*).

---

## Bib entries

```bibtex
@inproceedings{michel2019heads,
  title        = {Are Sixteen Heads Really Better than One?},
  author       = {Paul Michel and Omer Levy and Graham Neubig},
  booktitle    = {NeurIPS 2019},
  year         = {2019},
  eprint       = {1905.10650},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1905.10650}
}

@inproceedings{wang2019deeptransformer,
  title        = {Learning Deep Transformer Models for Machine Translation},
  author       = {Qiang Wang and Bei Li and Tong Xiao and Jingbo Zhu and Changliang Li and Derek F. Wong and Lidia S. Chao},
  booktitle    = {ACL 2019},
  year         = {2019},
  eprint       = {1906.01787},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1906.01787}
}

@inproceedings{xiao2019sharedattention,
  title        = {Sharing Attention Weights for Fast Transformer},
  author       = {Tong Xiao and Yinqiao Li and Jingbo Zhu and Zhengtao Yu and Tongran Liu},
  booktitle    = {IJCAI 2019},
  year         = {2019},
  eprint       = {1906.11024},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1906.11024}
}

@inproceedings{lan2020albert,
  title        = {ALBERT: A Lite BERT for Self-supervised Learning of Language Representations},
  author       = {Zhenzhong Lan and Mingda Chen and Sebastian Goodman and Kevin Gimpel and Piyush Sharma and Radu Soricut},
  booktitle    = {ICLR 2020},
  year         = {2020},
  eprint       = {1909.11942},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1909.11942}
}

@inproceedings{fan2020layerdrop,
  title        = {Reducing Transformer Depth on Demand with Structured Dropout},
  author       = {Angela Fan and Edouard Grave and Armand Joulin},
  booktitle    = {ICLR 2020},
  year         = {2020},
  eprint       = {1909.11556},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1909.11556}
}

@inproceedings{bhojanapalli2020lowrank,
  title        = {Low-Rank Bottleneck in Multi-head Attention Models},
  author       = {Srinadh Bhojanapalli and Chulhee Yun and Ankit Singh Rawat and Sashank J. Reddi and Sanjiv Kumar},
  booktitle    = {ICML 2020},
  year         = {2020},
  eprint       = {2002.07028},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2002.07028}
}

@inproceedings{huang2020tfixup,
  title        = {Improving Transformer Optimization Through Better Initialization},
  author       = {Xiao Shi Huang and Felipe P{\'e}rez and Jimmy Ba and Maksims Volkovs},
  booktitle    = {ICML 2020 (PMLR 119)},
  year         = {2020},
  url          = {https://proceedings.mlr.press/v119/huang20f.html}
}

@article{xu2021tradinglayers,
  title        = {Probing Word Translations in the Transformer and Trading Decoder for Encoder Layers},
  author       = {Hongfei Xu and Josef van Genabith and Qiuhui Liu and Deyi Xiong},
  journal      = {arXiv preprint arXiv:2003.09586},
  year         = {2021},
  eprint       = {2003.09586},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2003.09586}
}

@inproceedings{yang2020sublayer,
  title        = {On the Sub-layer Functionalities of Transformer Decoder},
  author       = {Yilin Yang and Longyue Wang and Shuming Shi and Prasad Tadepalli and Stefan Lee and Zhaopeng Tu},
  booktitle    = {Findings of EMNLP 2020},
  year         = {2020},
  eprint       = {2010.02648},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2010.02648}
}

@inproceedings{kasai2021deepshallow,
  title        = {Deep Encoder, Shallow Decoder: Reevaluating Non-autoregressive Machine Translation},
  author       = {Jungo Kasai and Nikolaos Pappas and Hao Peng and James Cross and Noah A. Smith},
  booktitle    = {ICLR 2021},
  year         = {2021},
  eprint       = {2006.10369},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2006.10369}
}

@inproceedings{reid2021subformer,
  title        = {Subformer: Exploring Weight Sharing for Parameter Efficiency in Generative Transformers},
  author       = {Machel Reid and Edison Marrese-Taylor and Yutaka Matsuo},
  booktitle    = {Findings of EMNLP 2021},
  year         = {2021},
  eprint       = {2101.00234},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2101.00234}
}

@article{takase2021sharing,
  title        = {Lessons on Parameter Sharing across Layers in Transformers},
  author       = {Sho Takase and Shun Kiyono},
  journal      = {arXiv preprint arXiv:2104.06022},
  year         = {2021},
  eprint       = {2104.06022},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2104.06022}
}

@inproceedings{chang2023pointer,
  title        = {Revisiting the Architectures like Pointer Networks to Efficiently Improve the Next Word Distribution, Summarization Factuality, and Beyond},
  author       = {Haw-Shiuan Chang and Zonghai Yao and Alolika Gon and Hong Yu and Andrew McCallum},
  booktitle    = {Findings of ACL 2023},
  year         = {2023},
  eprint       = {2305.12289},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2305.12289}
}

@inproceedings{tao2024scalingvocab,
  title        = {Scaling Laws with Vocabulary: Larger Models Deserve Larger Vocabularies},
  author       = {Chaofan Tao and Qian Liu and Longxu Dou and Niklas Muennighoff and Zhongwei Wan and Ping Luo and Min Lin and Ngai Wong},
  booktitle    = {NeurIPS 2024},
  year         = {2024},
  eprint       = {2407.13623},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2407.13623}
}

@article{lee2026loopmdm,
  title        = {Looped Diffusion Language Models},
  author       = {Sanghyun Lee and Chunsan Hong and Seungryong Kim and Jonghyun Lee and Jongho Park and Dongmin Park},
  journal      = {arXiv preprint arXiv:2605.26106},
  year         = {2026},
  eprint       = {2605.26106},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2605.26106}
}

@article{carballo2026recursivemdm,
  title        = {Recursive Scaling in Masked Diffusion Models},
  author       = {Alba Carballo-Castro and Julianna Piskorz and Paulius Rauba and Mihaela van der Schaar and Pascal Frossard},
  journal      = {arXiv preprint arXiv:2606.18022},
  year         = {2026},
  eprint       = {2606.18022},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2606.18022}
}
```

---

## INDEX rows

Append to `INDEX.md`'s **Tier G.1** table (5 columns: key · paper · venue · substantiates · pdf).

| `michel2019heads` | Are Sixteen Heads Really Better than One? | NeurIPS 2019 · 1905.10650 | whitepaper §5.2 — the only source that prices self-attention heads and **cross-attention** heads separately: pruning >60% of encoder-decoder heads is catastrophic where the self-attention layers survive at 20% | [pdf](pdf/1905.10650.pdf) |
| `wang2019deeptransformer` | Learning Deep Transformer Models for Machine Translation | ACL 2019 · 1906.01787 | whitepaper §5.2 — encoder depth scaling in a from-scratch encoder-decoder with the decoder held at 6 layers; a **144M** 25-encoder-layer model matches a **257M** wide one, and post-norm fails to train at all past L = 20 | [pdf](pdf/1906.01787.pdf) |
| `xiao2019sharedattention` | Sharing Attention Weights for Fast Transformer | IJCAI 2019 · 1906.11024 | whitepaper §5.2/§5.4 — **cross-attention frequency**, swept independently of self-attention: recomputing the encoder-decoder attention only every 3rd decoder layer is +0.06 BLEU and +38.8% throughput | [pdf](pdf/1906.11024.pdf) |
| `lan2020albert` | ALBERT: A Lite BERT for Self-supervised Learning of Language Representations | ICLR 2020 · 1909.11942 | whitepaper §5.2/§5.3 — cross-layer parameter sharing in a **bidirectional masked LM**, stated as a regulariser; sharing *attention* parameters beats sharing nothing (81.7 at 64M vs 81.6 at 89M), sharing FFN parameters does not | [pdf](pdf/1909.11942.pdf) |
| `fan2020layerdrop` | Reducing Transformer Depth on Demand with Structured Dropout | ICLR 2020 · 1909.11556 | whitepaper §5.2/§8.1 and R8 — depth as a *regularised* resource; a 12-encoder/6-decoder model reaches 30.2 BLEU where the unregularised version **diverges**, and the paper's stated motivation is overfitting on a small corpus | [pdf](pdf/1909.11556.pdf) |
| `bhojanapalli2020lowrank` | Low-Rank Bottleneck in Multi-head Attention Models | ICML 2020 · 2002.07028 | whitepaper §5.2 — the `head_dim = d/h` convention is a rank constraint; head size should be compared to **sequence length**, which puts SCMD's 64 against `Ly = 384` and against `Lp = 80` | [pdf](pdf/2002.07028.pdf) |
| `huang2020tfixup` | Improving Transformer Optimization Through Better Initialization (T-Fixup) | ICML 2020 · PMLR 119 · *no preprint* | whitepaper §5.2/§8.1 — the **third** published derivation of separate encoder and decoder initialisation constants, disagreeing with both held ones; removes warmup *and* LayerNorm; and the only from-scratch encoder-decoder depth curve under data constraint (overfitting past 50 layers on 160k pairs) | *no pdf* |
| `xu2021tradinglayers` | Probing Word Translations in the Transformer and Trading Decoder for Encoder Layers | arXiv preprint · 2003.09586 | whitepaper §5.2 — the depth trade as a **quality curve at constant total depth**: 6-6 → 8-4 is +0.65 BLEU, 9-3 and 10-2 hold, and **11-1 collapses by 1.59**; the interior optimum keeps four decoder layers | [pdf](pdf/2003.09586.pdf) |
| `yang2020sublayer` | On the Sub-layer Functionalities of Transformer Decoder | Findings of EMNLP 2020 · 2010.02648 | whitepaper §5.1/§5.2 — which decoder sub-layer is load-bearing, layer by layer, from scratch: **cross-attention leads the representation trajectory**, decoder self-attention barely moves it, and the whole decoder FFN can be dropped for 0.1–0.3 BLEU and 11–14% of train *and* inference time | [pdf](pdf/2010.02648.pdf) |
| `kasai2021deepshallow` | Deep Encoder, Shallow Decoder: Reevaluating Non-autoregressive Machine Translation | ICLR 2021 · 2006.10369 | whitepaper §5.2 and R4 — the same deep-encoder/shallow-decoder manipulation run under **autoregressive and under parallel iterative-refinement decoding**, with the sign flipping: free for AR, −0.60 BLEU for the NAR arm, mechanism stated (a parallel decoder must *compute* target order) | [pdf](pdf/2006.10369.pdf) |
| `reid2021subformer` | Subformer: Exploring Weight Sharing for Parameter Efficiency in Generative Transformers | Findings of EMNLP 2021 · 2101.00234 | whitepaper §5.2/§5.3 — ALBERT's five sharing strategies re-run in a **generative encoder-decoder**, where naive all-sharing costs 13.4 of 27.7 BLEU; leaving the first and last layer unshared recovers all of it, and 122M sandwich-shared = 210M unshared | [pdf](pdf/2101.00234.pdf) |
| `takase2021sharing` | Lessons on Parameter Sharing across Layers in Transformers | arXiv preprint · 2104.06022 | whitepaper §5.2 — the most SCMD-shaped table in Tier G: a **61M** encoder-decoder cycling a 6-layer block over 18 layers scores above a genuinely-18-deep **149M** model and above a **210M** wide one, at comparable throughput | [pdf](pdf/2104.06022.pdf) |
| `chang2023pointer` | Revisiting the Architectures like Pointer Networks to Efficiently Improve the Next Word Distribution, Summarization Factuality, and Beyond | Findings of ACL 2023 · 2305.12289 | whitepaper §5.3 and R9 — **the one-softmax-vs-gate ablation**, at matched parameters on one base model: CopyNet-style logit merging, Pointer-Sentinel probability merging and Pointer-Generator's `p_gen` gate land within 0.15 ppl at 133M and 0.03 at 371M; and the gain is attributed to the **softmax bottleneck**, not to copying | [pdf](pdf/2305.12289.pdf) |
| `tao2024scalingvocab` | Scaling Laws with Vocabulary: Larger Models Deserve Larger Vocabularies | NeurIPS 2024 · 2407.13623 | whitepaper §5.3/§5.4 and §2.3 — the embedding-vs-body split, fitted from 33M to 3B (`γ ≈ 0.83`), plus the data-constrained arm where the empirical optimum moves **16K → 10K** as a mechanism to prevent over-fitting | [pdf](pdf/2407.13623.pdf) |
| `lee2026loopmdm` | Looped Diffusion Language Models (LoopMDM) | arXiv preprint · 2605.26106 | whitepaper §5.2 — the depth question asked **inside** a masked diffusion model at `d = 512`/8 heads/14 layers, against 14-, 18- and 21-layer baselines; states SCMD's own open question ("MDMs already perform iterative computation across denoising steps") and answers it | [pdf](pdf/2605.26106.pdf) |
| `carballo2026recursivemdm` | Recursive Scaling in Masked Diffusion Models (R-MDM) | arXiv preprint · 2606.18022 | whitepaper §5.2/§8.1 and C1 — independent replication on **combinatorial constraint tasks**: 6 layers × 5 loops (10.6M) matches 30 layers single-pass (53.1M), and recursion partially substitutes for **denoising steps** (15 forward passes ≈ 40) | [pdf](pdf/2606.18022.pdf) |

---

## CLAUDE.md rows

Append to the **Tier G.1 — Architecture** table (4 columns: key · short name · substantiates · local).

| `michel2019heads` | Are Sixteen Heads Really Better than One? | §5.2 — cross-attention heads priced separately from self-attention heads: >60% pruned is catastrophic, self-attention survives at 20% | [notes](references/notes/michel2019heads.md) · [pdf](references/pdf/1905.10650.pdf) |
| `wang2019deeptransformer` | Learning Deep Transformer Models for MT | §5.2 — 144M with a 25-layer encoder = 257M wide, decoder held at 6; and post-norm does not train past L = 20 where pre-norm does | [notes](references/notes/wang2019deeptransformer.md) · [pdf](references/pdf/1906.01787.pdf) |
| `xiao2019sharedattention` | Sharing Attention Weights for Fast Transformer | §5.2/§5.4 — cross-attention frequency swept independently: recompute every 3rd decoder layer for +0.06 BLEU and +38.8% throughput | [notes](references/notes/xiao2019sharedattention.md) · [pdf](references/pdf/1906.11024.pdf) |
| `lan2020albert` | ALBERT | §5.2/§5.3 — cross-layer sharing as a *regulariser* in a bidirectional masked LM; share attention (81.7 at 64M > 81.6 at 89M), never FFN | [notes](references/notes/lan2020albert.md) · [pdf](references/pdf/1909.11942.pdf) |
| `fan2020layerdrop` | LayerDrop / structured dropout | §5.2/§8.1 and R8 — 12 encoder layers reach 30.2 BLEU where the unregularised model diverges; depth regularisation aimed at small-corpus overfitting | [notes](references/notes/fan2020layerdrop.md) · [pdf](references/pdf/1909.11556.pdf) |
| `bhojanapalli2020lowrank` | Low-Rank Bottleneck in Multi-head Attention | §5.2 — head size should be compared to sequence length, not to `d/h`; SCMD's 64 against `Ly = 384`, and a warning against more heads at fixed `d` | [notes](references/notes/bhojanapalli2020lowrank.md) · [pdf](references/pdf/2002.07028.pdf) |
| `huang2020tfixup` | T-Fixup | §5.2/§8.1 — a **third**, contradicting encoder-decoder init derivation; removes warmup and LayerNorm; overfits past 50 layers on 160k pairs (the small-data depth ceiling) | [notes](references/notes/huang2020tfixup.md) · *no pdf* |
| `xu2021tradinglayers` | Trading Decoder for Encoder Layers | §5.2 — the whole 6-6 → 11-1 curve at constant depth: +0.65 at 8-4, −1.59 at 11-1. The optimum keeps four decoder layers | [notes](references/notes/xu2021tradinglayers.md) · [pdf](references/pdf/2003.09586.pdf) |
| `yang2020sublayer` | On the Sub-layer Functionalities of Transformer Decoder | §5.1/§5.2 — cross-attention leads the decoder's representation trajectory; the decoder FFN drops for 0.1–0.3 BLEU and 11–14% of train and inference time | [notes](references/notes/yang2020sublayer.md) · [pdf](references/pdf/2010.02648.pdf) |
| `kasai2021deepshallow` | Deep Encoder, Shallow Decoder | §5.2 and R4 — the deep-encoder trade **reverses under parallel decoding**: free for AR, −0.60 BLEU for the iterative NAR arm, because a parallel decoder must compute target order | [notes](references/notes/kasai2021deepshallow.md) · [pdf](references/pdf/2006.10369.pdf) |
| `reid2021subformer` | Subformer | §5.2/§5.3 — ALBERT's sharing strategies in a *generative* encoder-decoder: naive all-sharing costs half the BLEU; keep the first and last layer unshared; 122M shared = 210M unshared | [notes](references/notes/reid2021subformer.md) · [pdf](references/pdf/2101.00234.pdf) |
| `takase2021sharing` | Lessons on Parameter Sharing across Layers | §5.2 — 61M cycling a 6-layer block over 18 layers beats a genuinely-18-deep 149M and a 210M wide model; SCMD's two tiers are literal rows | [notes](references/notes/takase2021sharing.md) · [pdf](references/pdf/2104.06022.pdf) |
| `chang2023pointer` | Revisiting Pointer Networks (softmax bottleneck) | §5.3 and R9 — **the missing ablation**: gate vs sentinel vs one-softmax within 0.15 ppl at 133M and 0.03 at 371M; the gain is rank, not copying | [notes](references/notes/chang2023pointer.md) · [pdf](references/pdf/2305.12289.pdf) |
| `tao2024scalingvocab` | Scaling Laws with Vocabulary | §5.3/§2.3 — vocabulary parameters scale *slower* than body parameters (`γ ≈ 0.83`), and under data constraint the empirical optimum moves 16K → 10K | [notes](references/notes/tao2024scalingvocab.md) · [pdf](references/pdf/2407.13623.pdf) |
| `lee2026loopmdm` | LoopMDM | §5.2 — depth measured **inside** masked diffusion at `d = 512`/8 heads; looping a small early-middle block beats a 21-layer baseline at matched per-step FLOPs | [notes](references/notes/lee2026loopmdm.md) · [pdf](references/pdf/2605.26106.pdf) |
| `carballo2026recursivemdm` | Recursive Scaling in MDMs | §5.2/§8.1 and C1 — 10.6M looped = 53.1M single-pass on Sudoku, and recursion partially substitutes for denoising steps (15 passes ≈ 40) | [notes](references/notes/carballo2026recursivemdm.md) · [pdf](references/pdf/2606.18022.pdf) |

---

## whitepaper Appendix B rows

| citation | claim it supports | § |
|---|---|---|
| `kasai2021deepshallow` | Depth reallocated from the decoder to the encoder is free under autoregressive decoding and costs quality under parallel decoding | §5.2 |
| `xu2021tradinglayers` | Trading decoder layers for encoder layers improves quality to a point and collapses at a 1-layer decoder | §5.2 |
| `wang2019deeptransformer` | At ~144M an encoder-depth allocation matches a 257M width allocation; post-norm does not train deep encoders | §5.2 |
| `yang2020sublayer` | Cross-attention, not decoder self-attention or the decoder FFN, is the load-bearing decoder sub-layer | §5.1, §5.2 |
| `michel2019heads` | Encoder-decoder attention depends on multi-headedness far more than self-attention does | §5.2 |
| `xiao2019sharedattention` | The cross-attention distribution is layer-redundant; recomputing it every 3rd layer is free | §5.2, §5.4 |
| `lan2020albert` | Cross-layer sharing acts as a regulariser; attention parameters are shareable, FFN parameters are not | §5.2, §5.3 |
| `reid2021subformer` | Naive all-layer sharing is catastrophic for generation; the first and last layers must stay independent | §5.2, §5.3 |
| `takase2021sharing` | Depth bought by repeating a parameter block beats depth bought with parameters at 61M–149M | §5.2 |
| `fan2020layerdrop` | Structured depth dropout makes a deep encoder trainable and is motivated as overfitting control | §5.2, §8.1 |
| `lee2026loopmdm` | Depth still pays inside a masked diffusion model; denoising steps do not substitute for it | §5.2 |
| `carballo2026recursivemdm` | Recursive depth substitutes for parameters and partially for denoising steps on combinatorial tasks | §5.2, §8.1 |
| `huang2020tfixup` | Encoder and decoder want different initialisation scales; warmup is removable; depth overfits past ~50 layers on small data | §5.2, §8.1 |
| `bhojanapalli2020lowrank` | `head_dim = d/h` imposes a rank constraint relative to sequence length | §5.2 |
| `tao2024scalingvocab` | Vocabulary parameters should scale slower than body parameters, and the optimum falls under data constraint | §5.3, §2.3 |
| `chang2023pointer` | The merging rule for a pointer head (gate vs shared softmax) is within noise; the benefit is extra output rank | §5.3, R9 |

---

## Findings

### 1. The library's only "put depth in the encoder" measurement comes from an **autoregressive** decoder, and the same experiment reverses under parallel decoding

This is the finding that most changes what P4 builds, because it retracts a recommendation the
second pass made in its Finding 1.

`tay2022scale`'s `Small 32EL` — 32 encoder layers, 6 decoder layers, 143M, beating a 223M Base
downstream — is a **T5 encoder-decoder with a left-to-right decoder**. `kasai2021deepshallow` runs
the identical manipulation in one codebase under both decoding regimes and reports the sign flip:

| | 6-6 | 12-1 | Δ |
|---|---|---|---|
| AR decoder | 28.34 BLEU | ≈ 6-6 | ~0 |
| **DisCo (parallel, iterative)** | **27.35** | **26.75** | **−0.60** |

with a stated mechanism — *"an NAR decoder needs to learn target word ordering from scratch"* — and
a controlled test of it (reordering the source to match target word order recovers more for NAR 12-1
than for NAR 6-6). SCMD's decoder is on the parallel side of that line and its canvas is a
`Ly = 384` Lean proof with no monotone alignment to the premise set at all.

`xu2021tradinglayers` gives the AR-side interior optimum for the same trade at constant total depth:
**8-4 is the peak (+0.65 BLEU), 9-3 and 10-2 hold, and 11-1 falls 1.59 below the peak.** The
recommendation that survives both papers is asymmetric and modest: **add encoder layers; do not pay
for them by removing decoder layers.**

**Whitepaper line affected:** §5.2's stack shape (4+6 pilot, 6+8 main). The second pass's
"`tay2022scale` says put the layers in the encoder" should be amended to "…in an AR encoder-decoder;
`kasai2021deepshallow` measures the opposite under parallel decoding."

### 2. Depth should be bought with **repetition**, not parameters — and this now reproduces inside masked diffusion

Three papers, three settings, three scales, same answer, and one of them is at SCMD's exact geometry:

| source | setting | comparison | result |
|---|---|---|---|
| `takase2021sharing` Table 1 | **AR encoder-decoder, WMT16 En-De, 3 seeds** | 61M cycling a 6-layer block to N = 18 vs **Vanilla (deep) 18+18 at 149M** vs **Vanilla (big) at 210M** | **27.31 vs 26.94 vs 26.81** |
| `carballo2026recursivemdm` §1 | **masked diffusion**, Sudoku/Countdown | 6 layers × 5 loops (10.6M) vs 30 layers single-pass (53.1M) | matches, at equal denoising steps |
| `lee2026loopmdm` §4.2 | **masked diffusion**, `d = 512`, 8 heads, 14 layers | 14-layer looped vs 21-layer baseline at **matched per-step FLOPs** | **+2.7 / +3.4 points GSM8K** |

`takase2021sharing`'s table has SCMD's two parameter tiers as literal rows — 61M and 149M — and the
cycled 61M wins. `lee2026loopmdm`'s downstream model is `d_model = 512`, 8 heads, 14 layers, which is
`pilot-40M`'s width and `main-150M`'s layer count.

**And it answers the open question the second pass could not.** `liu2024mobilellm`'s note flagged
that depth is supposed to buy sequential computation and SCMD's 32–64 denoising steps might already
supply it. `lee2026loopmdm` states that hypothesis in its own words — *"It is unclear whether looping
should help in this setting since MDMs already perform iterative computation across denoising
steps"* — and measures that it does help.

**Whitepaper line affected:** §5.2's layer counts, and §5.4's parameter budget. This is a
config-flag experiment with no parameter cost, and it should be on the pilot's ablation list ahead of
any absolute size change. Placement is not free: looping near the input or output layers, or looping
more than six layers, is *worse than baseline* in `lee2026loopmdm` Table 4.

### 3. In an encoder-decoder, cross-attention is the load-bearing path — measured three ways, from three directions

The second pass called cross-attention "SCMD's largest unsourced architecture line". It is now
sourced on three of its four axes, and every source points the same way:

- **Which sub-layer matters** — `yang2020sublayer`: *"SEM guides the representation evolution within
  NMT decoder"* (SEM = the cross-attention block), *"TEMs do not significantly affect the"*
  trajectory (TEM = decoder self-attention), and the entire decoder **FFN** can be dropped for
  0.1–0.3 BLEU and **11–14% of both training and inference speed**.
- **How many heads** — `michel2019heads`: *"pruning more than 60% of the Enc-Dec attention heads
  will result in catastrophic performance degradation, while the encoder and decoder self-attention
  layers can still produce reasonable translations … with only 20% of the original attention
  heads."*
- **How often** — `xiao2019sharedattention`: recomputing the cross-attention weight matrix only every
  3rd decoder layer is **+0.06 BLEU and +38.8% throughput**; pushed further it costs 0.63 BLEU. Its
  own tuning found cross-attention tolerates *less* sharing than self-attention.

**Whitepaper line affected:** §5.2's decoder composition and §5.4's FLOP accounting. Two concrete
P4 experiments fall out, both parameter-freeing: **cut the decoder FFN** (≈37.8M at `main-150M`,
26% of the model [d]) and **recompute cross-attention every k-th decoder layer** (the largest single
matmul in the decoder at `384 × 5,248`). Neither should be cut in the cross-attention *heads*.

### 4. The one-softmax-vs-gate ablation exists, and it says the choice does not matter

The second pass recorded this as unmeasured in either direction. It is measured, in
`chang2023pointer` Table 2, at matched parameter counts on one base model, twice:

| mechanism | 133M: Wiki / OWT ppl | 371M: Wiki / OWT ppl |
|---|---|---|
| no pointer | 18.74 / 24.08 | 15.71 / 20.07 |
| **Pointer-Generator `p_gen` gate** | 18.43 / 23.43 | 15.60 / 19.89 |
| **Pointer-Sentinel (merges probabilities)** | 18.48 / 23.53 | 15.60 / 19.87 |
| **shared softmax (merges logits, CopyNet-style)** | 18.58 / 23.66 | 15.63 / 19.90 |

**Spread across the three: 0.15 ppl at 133M, 0.03 at 371M** — an order of magnitude below the
0.31/0.11 gap to the no-pointer baseline. SCMD ships one softmax; **this closes the question and
frees the ablation slot.**

The more interesting half is the mechanism. A variant with *no copy semantics at all* (a separate
normalisation partition using the same global embeddings) matches the copy-based ones, and the
authors conclude *"the improvement of pointer networks come from breaking the softmax
bottleneck."* For SCMD — whose pointer selects among 64 premises rather than copying surface tokens
— that is both a better story for why the joint head should work and a redirection for R9's
instrumentation: measure the **rank** of the joint `[vocab ; pointer]` distribution, not the
pointer's isolated accuracy.

### 5. The encoder-decoder initialisation question is now **three-way** contradictory, which settles it by exhaustion

The second pass found `wang2022deepnet` and `wang2022magneto` disagreeing by ~2.6× on the encoder
constant. `huang2020tfixup` is a third derivation — encoder `0.67·N^(−1/4)`, decoder `(9N)^(−1/4)`,
i.e. `0.4281` / `0.3689` at N = 6 [d] — and it removes LayerNorm as part of the same package, so it
is not even scaling the same object. Meanwhile `walsh2025olmo2` *measured* the depth-scaled family
and replaced it with flat `N(0, 0.02)`, and `narang2021modifications` found Fixup the worst row in
its sweep.

**None of the three derivations handles asymmetric stack depths**, which is what SCMD has. T-Fixup
assumes `L_e = 2N` and `L_d = 3N` for a single `N`. **Recommendation stands: flat `N(0, 0.02)`.**

Two things T-Fixup does settle:
- **Warmup is a speed knob** — third independent statement, after `xiong2020onlayernorm` and
  `ma2021warmup`. T-Fixup removes warmup entirely and raises the *initial* LR from 1e-7 to 5e-4.
  `[S9.thresholds]`'s `warmup = 2,000` still has no source that requires it, and the `2/(1−β₂)`
  inconsistency the second pass flagged is unresolved.
- **The small-data depth ceiling is ~50 layers on 160k sentence pairs** (*"After 50 layers we observe
  over-fitting which can be attributed to the small dataset size"*). SCMD is at 14 layers on 31.6M
  tokens. **Depth is not where SCMD's overfitting risk lives**, which removes the standing objection
  to Findings 1 and 2.

### 6. `ms16k` is defensible and more likely large than small — and the tie makes the embedding expensive

`tao2024scalingvocab` fits `N_v^opt ∝ N_nv^0.83` over 33M–3B and its published prediction table
*starts* at `N_nv = 3B → V ≈ 37–43K`. SCMD's tiers sit below the smallest model in the fit. Its
data-constrained arm is the directly applicable one: holding `N_nv = 302M` and shrinking the data,
the empirically best vocabulary moves **16K → 10K**, described as *"a mechanism to prevent
over-fitting"*.

Both directions — small model, scarce data — push the optimum *down*. At `pilot-40M` the tied
16,384-row embedding is **8.4M of 47.0M, 18% of the model** [d]. Nothing in the literature argues
for a larger vocabulary here; if P4 wants embedding parameters back, this is the source that
supports shrinking it — and S4's frontier is the instrument to re-measure chars/token and the
`Ly = 384` overflow rate before doing so.

### 7. Sharing is cheap for representation learning and catastrophic for generation, and SCMD is between them

Two papers run the *same five* sharing strategies and disagree by an order of magnitude:

| | `lan2020albert` (bidirectional masked LM) | `reid2021subformer` (generative encoder-decoder) |
|---|---|---|
| all-shared | 79.8 vs 82.3 not-shared (−2.5 of ~82) | **14.3 vs 27.7 (−13.4 of 27.7)** |
| the working variant | **shared-attention 81.7 at 64M > not-shared 81.6 at 89M** | Sandwich 27.3 at 38M ≈ 27.7 at 61M; **122M ≈ 210M** |

The policy they jointly support: **share attention rather than FFN; never share the first or last
layer of a stack; prefer repeating an `M`-layer block to sharing one layer everywhere.** SCMD is a
*generative* encoder-decoder with a *bidirectional* decoder under a *denoising* objective — on
neither side cleanly, which is why the pilot has to measure it rather than inherit it.

At `pilot-40M` the attention block is `4·d²` = 1.05M parameters per layer at `d = 512` [d]; sharing
it across 10 layers frees ~9.4M, 20% of the model.

### 8. `head_dim = 64` has a stated failure mode, and it bites the decoder rather than the encoder

`bhojanapalli2020lowrank` proves that a head size below the sequence length rank-limits what the
head can represent, and observes the corresponding empirical degradation past `h = 8` at
`d = 1024, n = 128` in BERT-large. Applied to SCMD [d]:

- **premise encoder: `n = 80` per slot** under the block-diagonal mask against `head_dim = 64` — a
  factor of 1.25, essentially clean. The bottleneck barely bites where most encoder FLOPs are.
- **decoder: `n = 384` against 64** — a 6× shortfall, worse than the BERT-base case the paper cites.
- **the actionable negative:** do **not** raise head count at fixed `d`. That is the cheapest-looking
  attention change and the one the theorem says is actively harmful.

This sits against `tay2022scale`'s empirical *"`d_kv` and `NH` does not influence the Pareto
frontier as much as other knobs"*, which is a downstream-Pareto statement over 100+ checkpoints.
They are not formally in conflict; a P4 proposal to change head geometry must say which it relies on.

---

### What the literature still does not answer at SCMD's scale

Recorded with the queries run, so the fourth pass does not repeat them.

- **Cross-attention *width*, *normalisation* and *initialisation*, ablated in a from-scratch
  encoder-decoder at ≤150M.** Frequency (`xiao2019sharedattention`), head count
  (`michel2019heads`), sub-layer importance (`yang2020sublayer`), insertion in a frozen-LM setting
  (`alayrac2022flamingo`, held), inference-time layer sparsity (`dejong2023fido`, held) and a
  one-sentence policy statement (`wang2022magneto`, held) now exist. A study that varies
  cross-attention `d_kv` or its normalisation placement while holding everything else fixed does
  not. Queries run this pass: *"cross-attention layer frequency ablation encoder-decoder transformer
  trained from scratch how many cross-attention layers needed"*; *"cross-attention pruning OR
  sub-layer ablation transformer decoder which layers machine translation encoder-decoder attention
  removed BLEU"*; *"interleave cross-attention every k layers encoder-decoder speech translation
  ablation cross-attention frequency parameter cost"*; *"cross-attention dimension head count
  normalization initialization ablation encoder-decoder small model from scratch design choices
  study 2024 2025"*. Four queries, three passes, nothing.
- **Encoder/decoder parameter sharing (or cross-layer sharing) under *data repetition*.** Every
  source in Finding 7 is single-pass. `xue2023repeat` (held) shows dropout flipping sign from −0.9
  to **+1.2** in exactly this regime, so the expected value of a sharing-as-regularisation term
  under 100 epochs is *different from* and probably larger than its single-pass value — and nobody
  has measured it. Query run: *"parameter sharing weight tying multi-epoch repeated data
  regularization language model pretraining data-constrained ablation"* — returns
  `xu2026dataconstrained` and `chen2026augmentation` (both already held, both about data
  augmentation and weight decay, neither about sharing).
- **An initialisation rule for *asymmetric* encoder/decoder depths.** All three published
  derivations (`wang2022deepnet`, `wang2022magneto`, `huang2020tfixup`) assume symmetric or
  jointly-parameterised stacks, and the two that take both depths disagree with each other.
- **Whether looping/cycling interacts with the `1/t` NELBO weighting.** `lee2026loopmdm` and
  `carballo2026recursivemdm` both use standard MDM losses; SCMD's reweighting changes the gradient
  scale per timestep, and a looped block sees every timestep.

---

## Searched and rejected

**Fetched, inspected, and deleted:**
- `2602.04556` — *Rethinking Weight Tying: Pseudo-Inverse Tying for LM Stable Training and Updates*
  (Gu et al.). Names a real failure mode of the tie SCMD ships ("token-interface drift" between the
  input embedding and the output projection during training), but it is **256M–1.3B decoder-only
  on-device models**, its headline results are *continued* pretraining, and its own abstract says the
  from-scratch arm "reveals a trade-off between strict interface consistency and unconstrained
  optimization" — i.e. the fix does not clearly win in SCMD's setting. The library already holds five
  sources on tying (`chung2021rethinking`, `batley2026leviathan`, `liu2024mobilellm`,
  `stollenwerk2026oec`, `geiping2023cramming`). **PDF deleted; re-fetch only if a pilot run shows
  logit-lens/probe instability on the tied head.**

**Considered and not fetched, with the reason:**
- Xia et al., *Tied Transformers: Neural Machine Translation with Shared Encoder and Decoder*
  (AAAI 2019) — the literal encoder↔decoder sharing experiment, and therefore the best-titled match
  for open question 3. **No arXiv preprint** (AAAI OJS only), so it would need a second `NO_PDF`
  entry and a second `tests/` edit in the same merge. Its content is a subset of
  `reid2021subformer`'s Table 2 plus `takase2021sharing`'s Table 1, both of which *are* archivable
  and both of which report the strategy sweep this one does not. **Worth adding if the merger is
  already touching `NO_PDF` for `huang2020tfixup` and wants the direct citation.**
- He et al., *Layer-Wise Coordination between Encoder and Decoder for NMT* (NeurIPS 2018) — the
  closest thing to a cross-attention *insertion pattern* study, but no arXiv preprint and its
  intervention (tying encoder layer `i` to decoder layer `i`) is an architecture SCMD would not
  adopt. Superseded for the "which decoder layer needs the source" question by `yang2020sublayer`.
- Gheini et al., *Cross-Attention is All You Need* (2104.08771) — **re-rejected**, same reason as
  the second pass: it studies cross-attention under fine-tuning *transfer*, not from-scratch design.
  Surfaced again in this pass's searches; no new reason to include it.
- Zhang et al., *On Sparsifying Encoder Outputs in Sequence-to-Sequence Models* (2004.11854) — how
  much of the encoder output the decoder actually needs. Real and relevant, but it is a *length*
  and *memory-size* question, i.e. agent B's §5.4 territory rather than architecture. **Handed off
  below rather than claimed.**
- Cordonnier et al., *Multi-Head Attention: Collaborate Instead of Concatenate* (2006.16362) — head
  redundancy via a shared key/query subspace. Overlaps `michel2019heads` (held now) on the finding
  and `bhojanapalli2020lowrank` on the mechanism, and its intervention is a re-parameterisation
  SCMD would not adopt from scratch.
- Zhang et al., *Improving Deep Transformer with Depth-Scaled Initialization* (1908.11365) — the
  second pass fetched and deleted this. **Not re-fetched**: `huang2020tfixup` supersedes it on the
  same question (T-Fixup's Table 3 compares against DS-Init directly and wins at comparable depth),
  and DS-Init targets post-norm.
- Dehghani et al., *Universal Transformers* (1807.03819) — the origin of share-one-layer-everywhere.
  **Measured and beaten** inside `takase2021sharing` Table 1 (26.90 at ×1.00 speed, and deepening it
  changes nothing), which is a stronger reason to hold that note than the original.
- *Simplifying Transformer Blocks* (2311.01906) and nGPT — surfaced again; both change the residual
  stream, both validated ≥0.5B decoder-only, both entangle several interventions. Second pass's
  rejection stands.
- Chinese-room / blog-tier "optimal architecture for small language models" results surfaced by the
  depth-vs-width query — no controlled experiment, not archivable.

---

## Handoffs

**To agent B (context length, positional encoding, packing, attention efficiency):**
- **Zhang et al., *On Sparsifying Encoder Outputs in Sequence-to-Sequence Models* (2004.11854)** —
  measures how much of the encoder's output the decoder's cross-attention actually consults. SCMD's
  encoder emits 5,248 positions of which most are `<pad>` inside `Lp = 80` slots and 61 of 64 slots
  are distractors; this is the paper that asks whether the memory can be pruned before the decoder
  sees it. I did not fetch it — it is a length/memory result, not an architecture one.
- `xiao2019sharedattention` §3.1 also **shares the encoder-produced value tensor `V` across decoder
  layers**, and Table 4 attributes *half* the total speed-up to that alone. At SCMD's shape `V` is
  the 5,248-position memory; that is a §5.4 accounting item.
- `kasai2021deepshallow` Table 1's complexity algebra (`O(EN + DTN)` parallel time for an iterative
  decoder, `T` = iteration count) is the cleanest published statement of why SCMD's 32–64 steps put
  the cost in the decoder, and it belongs beside `dejong2023fido`'s FLOP split.
- `bhojanapalli2020lowrank`'s criterion — head size vs *sequence length* — interacts with every
  positional-encoding entry B holds, because it says the attention geometry that matters is set by
  `n`, not by `d`.

**To agent C (masking, diffusion objective, sampling):**
- **`lee2026loopmdm` and `carballo2026recursivemdm` are as much C's as mine.**
  `carballo2026recursivemdm`'s RQ2 is that **recursion partially substitutes for denoising steps**
  (a looped model at `T = 5, L_s = 3` = 15 forward passes reached what a single-pass model needed
  40 steps for). That lands directly on §8.1's 32/64-step grid and beside `benhamu2025ebsampler`
  and `sedykh2026stepsched` (both held).
- `lee2026loopmdm` §4.3's Sudoku figure disables adaptive unmasking and shows errors going
  **24 → 7 → 0** as the loop count rises — within-step revision, which is the mechanism C3 needs and
  `yu2026revise`'s (held) *preservation bias* says is absent by default.
- Neither paper's loss is SCMD's `1/t`-weighted NELBO. Whether looping interacts with the
  reweighting is unmeasured and is C's question, not mine.

**To agent D (optimiser, schedule, numerics, regularisation):**
- **`huang2020tfixup` is the strongest warmup-removal result in the library** and it is a NO_PDF
  entry whose quotes are already verified: warmup *and* LayerNorm removed, **initial LR raised from
  1e-7 to 5e-4** without divergence, on five NMT datasets. Third independent source (after
  `xiong2020onlayernorm` and `ma2021warmup`) saying `warmup = 2,000` is unsourced.
- **`fan2020layerdrop` is a regularisation axis D should price**, not just an architecture one:
  `p = 0.2` everywhere, motivated explicitly by overfitting on a small corpus, and interacting with
  SCMD's `dropout 0.0 encoder / 0.1 decoder` line and with `xue2023repeat`'s (held) sign flip under
  repetition. **Three dropout axes, never measured together.**
- **`lan2020albert` frames parameter sharing as a regulariser** — *"The parameter reduction
  techniques also act as a form of regularization that stabilizes the training and helps with
  generalization"* — which makes it a candidate for the 100-epoch regime alongside weight decay and
  dropout, and nobody has measured it there.
- `tao2024scalingvocab` Figure 7: the optimal vocabulary **falls** when data is the bottleneck
  (16K → 10K at 302M). If D re-derives the token budget, the vocabulary is coupled to it.

---

## Merge notes

1. **`tests/unit/test_refs_library.py` needs one line changed** for `huang2020tfixup`:
   ```python
   NO_PDF = frozenset({"robertson2009bm25", "meng2009relevance", "clune2024duper",
                       "carneiro2019leantt", "huang2020tfixup"})
   ```
   with the docstring above it extended: *T-Fixup is ICML 2020 / PMLR v119 with no arXiv preprint;
   its note names and quotes the open-access PMLR PDF and carries a `curl` line.* This is the
   `tests/` edit the second pass declined to make, and it is the only reason T-Fixup was skipped
   then. **All 12 of its quote fragments have been verified against that PMLR PDF** with the same
   normaliser `test_refs_quotes.py` uses, so the entry is as auditable as a PDF-backed one; it is
   simply outside `test_refs_quotes.py`'s reach (that test only parametrises over PDF-backed keys).
2. **`MIN_KEYS` must be raised** from 130 to at least the merged total. This lane adds 16.
3. **`.githooks/large-allowlist`'s header comment states a PDF count and total size**
   (`190 PDFs, ~476 MB`) and `test_the_allowlist_comment_states_the_pdf_count_it_actually_covers`
   asserts both against the filesystem. **It is already stale** — with three lanes fetching
   concurrently the directory held **240 PDFs / ~637 MB** at the time this file was written. The
   merger must recompute at merge time; this lane contributes **15** files. No glob change is needed
   (`references/pdf/*.pdf` already covers them) and no new subdirectory was created.
4. **Two of this lane's PDFs are over 2 MB** — `2010.02648.pdf` (3.75 MB) and `2407.13623.pdf`
   (3.64 MB) — both covered by the existing glob, both flagged here only so the size delta in
   note 3 is explained.
5. **The coverage matrix** (`INDEX.md`, near line 378) has a **§5.1/§5.2/§5.3/§5.4 block for the
   P4/P5 build surface** whose rows this lane materially changes. Suggested edits, all in the
   "bounds or complicates it" column:
   - §5.2 depth/shape row (currently absent; the second pass's Finding 1 lives only in CLAUDE.md):
     add a row **"§5.2 stack depth and its split"** — primary support `tay2022scale`,
     `wang2019deeptransformer`, `turc2019wellread`, `takase2021sharing`; bounded by
     **`kasai2021deepshallow`** (the encoder-heavy trade reverses under parallel decoding, −0.60
     BLEU) and **`xu2021tradinglayers`** (the AR-side optimum keeps four decoder layers; 11-1
     collapses).
   - **§5.3 pointer head** row: the counter-claim *"parallel pointer emission untested; all four
     precedents are AR, one pointer per step"* stands, but the *support* column should gain
     **`chang2023pointer`** — gate vs sentinel vs shared softmax within 0.15 ppl at 133M.
   - **§5.4 cost and attention shape** row: add `xiao2019sharedattention` and `yang2020sublayer` to
     the support column (cross-attention frequency, decoder-FFN removal), and
     `kasai2021deepshallow`'s `O(EN + DTN)` to the accounting beside `dejong2023fido`.
6. **`DISCREPANCIES.md`**: nothing to withdraw from this lane — 144 fragments, 0 failures. One item
   worth *adding* under "Unsourced risks" or an equivalent heading: the second pass's published
   statement that the one-softmax-vs-gate ablation is "unmeasured in either direction" is **now
   false** (`chang2023pointer`), and the second pass's Finding 1 ("`tay2022scale` says put the layers
   in the encoder") needs the parallel-decoding qualifier from `kasai2021deepshallow`. Both are
   corrections to this repo's own prose rather than to a source, so they belong wherever
   `WORK_REVIEW`-style self-corrections are recorded, not in a note.
7. **CLAUDE.md's Tier G intro paragraph** currently reads "the second pass added **64** … with
   **0 withdrawals**". If a third-pass sentence is added, this lane's number is **16 entries,
   144 fragments, 0 unreproducible**, and its four settled questions are: the depth split reverses
   under parallel decoding; depth is buyable by repetition and this reproduces inside masked
   diffusion; cross-attention is the load-bearing decoder path on three independent measures; and
   the pointer merging rule is within noise.
8. **Verification command** for the merger, after `scmd.bib` is updated:
   ```
   python -m pytest tests/unit/test_refs_quotes.py -q
   python -m pytest tests/unit/test_refs_library.py -q
   ```
   The standalone checker used during this pass is at
   `/home/maxbrain/.claude/jobs/2b76a831/tmp/g1p3/check.py` (same extractor, same normaliser, plus
   a mode that takes a filesystem path so the NO_PDF entry can be checked too).

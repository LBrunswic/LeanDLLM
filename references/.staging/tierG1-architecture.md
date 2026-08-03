# Tier G.1 — architecture, second pass (2026-08-03)

17 new entries, all PDF-backed, all quotes checked against `pdftotext` with
`test_refs_quotes.py`'s own extractor and normaliser (script mirrored at `/tmp/g1/check.py`
during the pass): **157 fragments across 17 notes, 0 unreproducible.**

Existing G.1 keys were not touched. One PDF was fetched and then deleted unused
(`1908.11365`, Zhang et al. DS-Init — see *Searched and rejected*).

---

## Bib entries

```bibtex
@inproceedings{gu2016copying,
  title        = {Incorporating Copying Mechanism in Sequence-to-Sequence Learning},
  author       = {Jiatao Gu and Zhengdong Lu and Hang Li and Victor O. K. Li},
  booktitle    = {ACL 2016},
  year         = {2016},
  eprint       = {1603.06393},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1603.06393}
}

@article{turc2019wellread,
  title        = {Well-Read Students Learn Better: On the Importance of Pre-training Compact Models},
  author       = {Iulia Turc and Ming-Wei Chang and Kenton Lee and Kristina Toutanova},
  journal      = {arXiv preprint arXiv:1908.08962},
  year         = {2019},
  eprint       = {1908.08962},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1908.08962}
}

@inproceedings{nguyen2019transformers,
  title        = {Transformers without Tears: Improving the Normalization of Self-Attention},
  author       = {Toan Q. Nguyen and Julian Salazar},
  booktitle    = {IWSLT 2019},
  year         = {2019},
  eprint       = {1910.05895},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1910.05895}
}

@inproceedings{zhang2019rmsnorm,
  title        = {Root Mean Square Layer Normalization},
  author       = {Biao Zhang and Rico Sennrich},
  booktitle    = {NeurIPS 2019},
  year         = {2019},
  eprint       = {1910.07467},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1910.07467}
}

@article{raffel2020t5,
  title        = {Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer},
  author       = {Colin Raffel and Noam Shazeer and Adam Roberts and Katherine Lee and Sharan Narang and Michael Matena and Yanqi Zhou and Wei Li and Peter J. Liu},
  journal      = {Journal of Machine Learning Research 21(140)},
  year         = {2020},
  eprint       = {1910.10683},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1910.10683}
}

@inproceedings{xiong2020onlayernorm,
  title        = {On Layer Normalization in the Transformer Architecture},
  author       = {Ruibin Xiong and Yunchang Yang and Di He and Kai Zheng and Shuxin Zheng and Chen Xing and Huishuai Zhang and Yanyan Lan and Liwei Wang and Tie-Yan Liu},
  booktitle    = {ICML 2020},
  year         = {2020},
  eprint       = {2002.04745},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2002.04745}
}

@inproceedings{levine2020depthwidth,
  title        = {The Depth-to-Width Interplay in Self-Attention},
  author       = {Yoav Levine and Noam Wies and Or Sharir and Hofit Bata and Amnon Shashua},
  booktitle    = {NeurIPS 2020},
  year         = {2020},
  eprint       = {2006.12467},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2006.12467}
}

@inproceedings{chung2021rethinking,
  title        = {Rethinking Embedding Coupling in Pre-trained Language Models},
  author       = {Hyung Won Chung and Thibault F{\'e}vry and Henry Tsai and Melvin Johnson and Sebastian Ruder},
  booktitle    = {ICLR 2021},
  year         = {2021},
  eprint       = {2010.12821},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2010.12821}
}

@inproceedings{izsak2021budget,
  title        = {How to Train BERT with an Academic Budget},
  author       = {Peter Izsak and Moshe Berchansky and Omer Levy},
  booktitle    = {EMNLP 2021},
  year         = {2021},
  eprint       = {2104.07705},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2104.07705}
}

@inproceedings{so2021primer,
  title        = {Primer: Searching for Efficient Transformers for Language Modeling},
  author       = {David R. So and Wojciech Ma{\'n}ke and Hanxiao Liu and Zihang Dai and Noam Shazeer and Quoc V. Le},
  booktitle    = {NeurIPS 2021},
  year         = {2021},
  eprint       = {2109.08668},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2109.08668}
}

@inproceedings{tay2022scale,
  title        = {Scale Efficiently: Insights from Pre-training and Fine-tuning Transformers},
  author       = {Yi Tay and Mostafa Dehghani and Jinfeng Rao and William Fedus and Samira Abnar and Hyung Won Chung and Sharan Narang and Dani Yogatama and Ashish Vaswani and Donald Metzler},
  booktitle    = {ICLR 2022},
  year         = {2022},
  eprint       = {2109.10686},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2109.10686}
}

@article{shleifer2021normformer,
  title        = {NormFormer: Improved Transformer Pretraining with Extra Normalization},
  author       = {Sam Shleifer and Jason Weston and Myle Ott},
  journal      = {arXiv preprint arXiv:2110.09456},
  year         = {2021},
  eprint       = {2110.09456},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2110.09456}
}

@article{wang2022magneto,
  title        = {Foundation Transformers},
  author       = {Hongyu Wang and Shuming Ma and Shaohan Huang and Li Dong and Wenhui Wang and Zhiliang Peng and Yu Wu and Payal Bajaj and Saksham Singhal and Alon Benhaim and Barun Patra and Zhun Liu and Vishrav Chaudhary and Xia Song and Furu Wei},
  journal      = {arXiv preprint arXiv:2210.06423},
  year         = {2022},
  eprint       = {2210.06423},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2210.06423}
}

@inproceedings{geiping2023cramming,
  title        = {Cramming: Training a Language Model on a Single GPU in One Day},
  author       = {Jonas Geiping and Tom Goldstein},
  booktitle    = {ICML 2023},
  year         = {2023},
  eprint       = {2212.14034},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2212.14034}
}

@inproceedings{portes2023mosaicbert,
  title        = {MosaicBERT: A Bidirectional Encoder Optimized for Fast Pretraining},
  author       = {Jacob Portes and Alexander Trott and Sam Havens and Daniel King and Abhinav Venigalla and Moin Nadeem and Nikhil Sardana and Daya Khudia and Jonathan Frankle},
  booktitle    = {NeurIPS 2023},
  year         = {2023},
  eprint       = {2312.17482},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2312.17482}
}

@article{warner2024modernbert,
  title        = {Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder for Fast, Memory Efficient, and Long Context Finetuning and Inference},
  author       = {Benjamin Warner and Antoine Chaffin and Benjamin Clavi{\'e} and Orion Weller and Oskar Hallstr{\"o}m and Said Taghadouini and Alexis Gallagher and Raja Biswas and Faisal Ladhak and Tom Aarsen and Nathan Cooper and Griffin Adams and Jeremy Howard and Iacopo Poli},
  journal      = {arXiv preprint arXiv:2412.13663},
  year         = {2024},
  eprint       = {2412.13663},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2412.13663}
}

@article{walsh2025olmo2,
  title        = {2 OLMo 2 Furious},
  author       = {Pete Walsh and Luca Soldaini and Dirk Groeneveld and Kyle Lo and Shane Arora and Akshita Bhagia and Yuling Gu and Shengyi Huang and Matt Jordan and Nathan Lambert and Dustin Schwenk and Oyvind Tafjord},
  journal      = {arXiv preprint arXiv:2501.00656},
  year         = {2025},
  eprint       = {2501.00656},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2501.00656}
}
```

---

## INDEX rows

Append to `INDEX.md`'s **Tier G.1** table (5 columns: key · paper · venue · substantiates · pdf).

| `gu2016copying` | Incorporating Copying Mechanism in Sequence-to-Sequence Learning (CopyNet) | ACL 2016 · 1603.06393 | whitepaper §5.3 and R9 — the only published architecture that normalises copy and generate logits in **one softmax**, which is exactly SCMD's pointer head; names the competition through the shared `Z` | [pdf](pdf/1603.06393.pdf) |
| `turc2019wellread` | Well-Read Students Learn Better: On the Importance of Pre-training Compact Models | arXiv preprint · 1908.08962 | whitepaper §5.2 — 24 **bidirectional masked-LM** models pretrained from scratch over `L ∈ {2..12} × H ∈ {128..768}`, 4.4M–110M: the depth-vs-width question answered in SCMD's own architecture family at `pilot-40M`'s size | [pdf](pdf/1908.08962.pdf) |
| `nguyen2019transformers` | Transformers without Tears: Improving the Normalization of Self-Attention | IWSLT 2019 · 1910.05895 | whitepaper §5.2 — PreNorm/ScaleNorm/FixNorm on 6–8M encoder-decoders at low resource **and** at WMT scale, with the two regimes disagreeing; the true source of the +1.1 BLEU figure `DISCREPANCIES.md` G-2 withdrew from `henry2020qknorm` | [pdf](pdf/1910.05895.pdf) |
| `zhang2019rmsnorm` | Root Mean Square Layer Normalization | NeurIPS 2019 · 1910.07467 | whitepaper §5.2 — the origin of RMSNorm, and the only LayerNorm→RMSNorm swap measured on an encoder-decoder at `d_model = 512` with 8 heads (`pilot-40M`'s geometry): +0.2/0.0 BLEU, 6.9% off the step | [pdf](pdf/1910.07467.pdf) |
| `raffel2020t5` | Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer | JMLR 21(140), 2020 · 1910.10683 | whitepaper §5.1/§5.2 — the canonical from-scratch encoder-decoder SCMD silently departs from on four lines, plus §3.2's **iso-parameter** depth comparison under a denoising objective (+1.93 GLUE for depth) and the params-vs-FLOPs matching argument behind R4 | [pdf](pdf/1910.10683.pdf) |
| `xiong2020onlayernorm` | On Layer Normalization in the Transformer Architecture | ICML 2020 · 2002.04745 | whitepaper §5.2 — the derivation behind "pre-norm": last-layer gradient scale `O(d√ln d)` for post-LN against `O(d√(ln d / L))` for pre-LN, with MT and BERT-base arms; also prices SCMD's 2,000 warmup steps as optional rather than load-bearing | [pdf](pdf/2002.04745.pdf) |
| `levine2020depthwidth` | The Depth-to-Width Interplay in Self-Attention | NeurIPS 2020 · 2006.12467 | whitepaper §5.2 — a fitted optimal depth per parameter count over models from 10⁶ to 6×10⁸ (23 layers at 125M), and the only source reporting the **too-deep** failure at small sizes | [pdf](pdf/2006.12467.pdf) |
| `chung2021rethinking` | Rethinking Embedding Coupling in Pre-trained Language Models | ICLR 2021 · 2010.12821 | whitepaper §5.3 — the tying source `geiping2023cramming` and `warner2024modernbert` both cite; naive untying is +0.4 average, the real lever is decoupling the **shapes**, which SCMD's tie forbids | [pdf](pdf/2010.12821.pdf) |
| `izsak2021budget` | How to Train BERT with an Academic Budget | EMNLP 2021 · 2104.07705 | whitepaper §5.2/§5.4 — the "train large under a fixed wall clock" pole of the budget question (24 layers, ~4×RTX-3090-days), and the sparse-token-prediction head trick SCMD's spec does not have | [pdf](pdf/2104.07705.pdf) |
| `so2021primer` | Primer: Searching for Efficient Transformers for Language Modeling | NeurIPS 2021 · 2109.08668 | whitepaper §5.2 — squared ReLU as a **parameter-free** substitute for a GLU gate, validated from 20M up; and the authors' own measured warning that decoder-only AR architecture results do not transfer to encoder-decoder masked LMs | [pdf](pdf/2109.08668.pdf) |
| `tay2022scale` | Scale Efficiently: Insights from Pre-training and Fine-tuning Transformers | ICLR 2022 · 2109.10686 | whitepaper §5.2 — 100+ T5 **encoder-decoder** checkpoints with depth, width, `d_kv` and head count scaled independently; the `Small 32EL` row scales only the encoder and beats a 1.6× larger model downstream while having the worst pre-training loss in the table | [pdf](pdf/2109.10686.pdf) |
| `shleifer2021normformer` | NormFormer: Improved Transformer Pretraining with Extra Normalization | arXiv preprint · 2110.09456 | whitepaper §5.2 and R8 — pre-norm's own gradient-magnitude mismatch and three cheap fixes, measured from **125M** including a masked-LM arm; its 125M rows also show a 5× peak-LR change moving perplexity by 0.02 | [pdf](pdf/2110.09456.pdf) |
| `wang2022magneto` | Foundation Transformers (MAGNETO) | arXiv preprint · 2210.06423 | whitepaper §5.2/§5.1 — Sub-LN plus a DeepNet-derived **encoder-decoder** initialisation with separate encoder and decoder constants and an explicit cross-attention policy; masked-LM and 18+18-layer `d=512` MT arms | [pdf](pdf/2210.06423.pdf) |
| `geiping2023cramming` | Cramming: Training a Language Model on a Single GPU in One Day | ICML 2023 · 2212.14034 | whitepaper §5.2/§5.4 — the closest published budget to SCMD's (one consumer GPU, one day, masked LM from scratch) with every architecture line re-ablated; the one source that finds deep-and-narrow, GLU compensation, extra LNs and embedding decoupling all worthless | [pdf](pdf/2212.14034.pdf) |
| `portes2023mosaicbert` | MosaicBERT: A Bidirectional Encoder Optimized for Fast Pretraining | NeurIPS 2023 · 2312.17482 | whitepaper §5.2/§8.1 — a seed-resolved (n=5) Pareto curve for a 137M bidirectional encoder; the GLU parameter policy opposite to Cramming's, plus a measured claim that LayerNorm runs safely in bf16 | [pdf](pdf/2312.17482.pdf) |
| `warner2024modernbert` | Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder | arXiv preprint · 2412.13663 | whitepaper §5.2/§5.3 — **149M at `d = 768`, SCMD's `main-150M` budget exactly, spent on 22 layers with a 1.5×d GeGLU FFN**; LayerNorm≈RMSNorm and GeGLU≈SwiGLU ablations at the 8–20B-token scale; hardware shape rules fitted on a basket including the RTX 4090 | [pdf](pdf/2412.13663.pdf) |
| `walsh2025olmo2` | 2 OLMo 2 Furious | arXiv preprint · 2501.00656 | whitepaper §5.2 and R8 — the only source that ablates normalisation placement **and** QK-norm together and reports that neither works alone, corroborating `DISCREPANCIES.md` G-2's confound; also abandons depth-scaled init for a flat `N(0, 0.02)` | [pdf](pdf/2501.00656.pdf) |

---

## CLAUDE.md rows

Append to the **Tier G.1 — Architecture** table (4 columns: key · short name · substantiates · local).

| `gu2016copying` | CopyNet: Incorporating Copying Mechanism in Seq2Seq | §5.3 and R9 — copy and generate logits in ONE softmax, the exact form of SCMD's pointer head; the competition through the shared normaliser is the design, not a defect | [notes](references/notes/gu2016copying.md) · [pdf](references/pdf/1603.06393.pdf) |
| `turc2019wellread` | Well-Read Students Learn Better (24 miniature BERTs) | §5.2 — depth vs width for **bidirectional masked LMs** across 24 pretrained sizes from 4.4M to 110M; 6L/512H beats 2L/768H at fewer parameters | [notes](references/notes/turc2019wellread.md) · [pdf](references/pdf/1908.08962.pdf) |
| `nguyen2019transformers` | Transformers without Tears (ScaleNorm / PreNorm) | §5.2 — PreNorm and ScaleNorm at low resource and at WMT scale, with opposite verdicts; the real source of the +1.1 BLEU figure withdrawn from `henry2020qknorm` | [notes](references/notes/nguyen2019transformers.md) · [pdf](references/pdf/1910.05895.pdf) |
| `zhang2019rmsnorm` | Root Mean Square Layer Normalization | §5.2/§5.4 — the RMSNorm origin, measured on a `d=512`/8-head encoder-decoder: quality unchanged, 6.9% off the step time | [notes](references/notes/zhang2019rmsnorm.md) · [pdf](references/pdf/1910.07467.pdf) |
| `raffel2020t5` | T5: Exploring the Limits of Transfer Learning | §5.1/§5.2 and R4 — the canonical encoder-decoder, its iso-parameter depth result (+1.93 GLUE), and the params-vs-FLOPs matching argument | [notes](references/notes/raffel2020t5.md) · [pdf](references/pdf/1910.10683.pdf) |
| `xiong2020onlayernorm` | On Layer Normalization in the Transformer Architecture | §5.2 — the `1/√L` gradient-scale argument for pre-norm, and why the 2,000 warmup steps are a speed knob rather than a crash guard | [notes](references/notes/xiong2020onlayernorm.md) · [pdf](references/pdf/2002.04745.pdf) |
| `levine2020depthwidth` | The Depth-to-Width Interplay in Self-Attention | §5.2 — a fitted optimal depth per parameter count (23 layers at 125M) plus the measured "too deep at small size" failure the rest of the depth literature does not price | [notes](references/notes/levine2020depthwidth.md) · [pdf](references/pdf/2006.12467.pdf) |
| `chung2021rethinking` | Rethinking Embedding Coupling in Pre-trained LMs | §5.3 — untying is +0.4 average and not uniform; the lever is decoupling the shapes, which SCMD's tie forbids | [notes](references/notes/chung2021rethinking.md) · [pdf](references/pdf/2010.12821.pdf) |
| `izsak2021budget` | How to Train BERT with an Academic Budget | §5.2/§5.4 — "train large" under a fixed wall clock, against Cramming's "size barely matters"; plus sparse token prediction | [notes](references/notes/izsak2021budget.md) · [pdf](references/pdf/2104.07705.pdf) |
| `so2021primer` | Primer: Searching for Efficient Transformers | §5.2 — squared ReLU as a parameter-free GLU substitute from 20M up, and the authors' own null when the same changes are moved to encoder-decoder masked LM | [notes](references/notes/so2021primer.md) · [pdf](references/pdf/2109.08668.pdf) |
| `tay2022scale` | Scale Efficiently (T5 DeepNarrow) | §5.2 and R4 — encoder-decoder depth scaling over 100+ checkpoints, including encoder-only depth scaling, and the upstream-loss/downstream-quality inversion that justifies gating on pass@1 | [notes](references/notes/tay2022scale.md) · [pdf](references/pdf/2109.10686.pdf) |
| `shleifer2021normformer` | NormFormer: Extra Normalization | §5.2 and R8 — pre-norm's gradient-magnitude mismatch and three cheap fixes, measured from 125M with an MLM arm | [notes](references/notes/shleifer2021normformer.md) · [pdf](references/pdf/2110.09456.pdf) |
| `wang2022magneto` | MAGNETO / Foundation Transformers | §5.2/§5.1 — Sub-LN plus separate encoder and decoder initialisation constants and an explicit cross-attention policy; contradicts DeepNet's own printed direction | [notes](references/notes/wang2022magneto.md) · [pdf](references/pdf/2210.06423.pdf) |
| `geiping2023cramming` | Cramming: a Language Model on One GPU in One Day | §5.2/§5.4 — SCMD's exact budget, every architecture line re-ablated; architecture buys ~2 GLUE points and architecture *shape* buys nothing | [notes](references/notes/geiping2023cramming.md) · [pdf](references/pdf/2212.14034.pdf) |
| `portes2023mosaicbert` | MosaicBERT: a Bidirectional Encoder for Fast Pretraining | §5.2/§8.1 — a 5-seed Pareto curve at 137M, the GLU parameter policy opposite to Cramming's, and bf16 LayerNorm | [notes](references/notes/portes2023mosaicbert.md) · [pdf](references/pdf/2312.17482.pdf) |
| `warner2024modernbert` | ModernBERT | §5.2/§5.3 — 149M at `d=768` spent on 22 layers with a 1.5×d GeGLU FFN, the direct counterpart to SCMD's 14 wide-FFN layers; LayerNorm≈RMSNorm, GeGLU≈SwiGLU | [notes](references/notes/warner2024modernbert.md) · [pdf](references/pdf/2412.13663.pdf) |
| `walsh2025olmo2` | OLMo 2 | §5.2 and R8 — norm placement and QK-norm work only together (the `henry2020qknorm` confound, reproduced deliberately); depth-scaled init measured and abandoned | [notes](references/notes/walsh2025olmo2.md) · [pdf](references/pdf/2501.00656.pdf) |

---

## Findings

### The five questions, answered

**(a) LayerNorm vs RMSNorm at ≤150M from scratch — ANSWERED, and the answer is "nothing".**
Five independent measurements, none of which finds a quality difference:

| source | setting | result |
|---|---|---|
| `zhang2019rmsnorm` Table 4 | 65M encoder-decoder, `d=512`, 8 heads, WMT14 | 26.8 vs 26.6 (Test14), 27.7 vs 27.7 (Test17); **231s vs 248s per 1k steps = 6.9%** |
| `nguyen2019transformers` Table 6 | 65M encoder-decoder, WMT14 | ScaleNorm 27.07 vs LayerNorm 26.83 (pre-norm); 27.57 vs 27.58 (post-norm); **~5% faster** |
| `geiping2023cramming` §4.2 | BERT-base, 1 GPU, 1 day | *"replacing Layer Normalization with RMS Normalization provides no gains"* |
| `warner2024modernbert` App. D | **149M bidirectional**, 8–20B tokens | *"very similar results"*; chose LayerNorm **because PyTorch had no native RMSNorm kernel** |
| `walsh2025olmo2` §3.3.1 | 7B decoder-only | *"no difference"* vs non-parametric LayerNorm |

**The swap costs nothing and buys 5–7% of step time — and even that is a 2019/2024 kernel fact, not
a property of the operation.** SCMD's LayerNorm line needs no P4 decision. The genuinely free
change hiding here is the **LayerNorm bias**: `raffel2020t5` removed it in 2019 (*"only rescaled
and no additive bias is applied"*), `warner2024modernbert` disables *all* LayerNorm biases, and
`zhang2019rmsnorm` is the argument for why (re-centering is the dispensable half).

**(b) Is `liu2024mobilellm`'s 24–30-layer optimum a decoder-only artifact? — NO. It reproduces in
every family SCMD belongs to, and SCMD's `main-150M` is the shallowest configuration anybody
reports.**

| source | family | iso-parameter comparison | margin |
|---|---|---|---|
| `raffel2020t5` Table 2 | **encoder-decoder, denoising** | 12+12 with tied stacks (P params) vs 6+6 untied (P params) | **+1.93 GLUE for depth** |
| `tay2022scale` Table 4 | **encoder-decoder, denoising** | T5-Small 6+6 (61M) → 16L (134M) → 24L (193M) | 73.57 → 78.73 → **79.92** avg |
| `tay2022scale` Table 4 | **encoder depth only** | `Small 32EL` 143M vs `Base` 223M | **79.81 vs 79.16 at 36% fewer params** |
| `turc2019wellread` §6.1 | **bidirectional masked LM** | 6L/512H (35.4M) vs 2L/768H (39.2M) | *"dramatically worse"* for the shallow one |
| `warner2024modernbert` | **bidirectional masked LM** | 22 layers at `d=768`, 149M | ships deep by choice, citing Tay + MobileLLM |
| `levine2020depthwidth` Table 1 | decoder-only AR, fitted | optimal depth at 125M | **23 layers** at width 555 |
| `geiping2023cramming` §4.2 | bidirectional, 1 GPU/1 day | *"deep-narrow … provides no gains"* | **the sole dissent** |

**The dissent has a mechanism that does not bind SCMD.** Cramming caps wall clock and trains
single-epoch, so a slower deep model ingests fewer tokens and tokens are the binding resource.
SCMD's corpus is fixed at 31.6M tokens and revisited 100 times: a deeper model costs wall clock,
not data. **Weight `tay2022scale` and `turc2019wellread` above Cramming on this question.**

**The arithmetic that makes this concrete, and the single most actionable number in this pass:**
ModernBERT-base and SCMD's `main-150M` are the **same width, the same parameter count and the same
architecture family, with the budget spent oppositely** [d, both reconstructed exactly in
`notes/warner2024modernbert.md`]:

| | ModernBERT-base | SCMD `main-150M` |
|---|---|---|
| `d_model` | 768 | 768 |
| layers | **22** | **14** (6 enc + 8 dec) |
| FFN inner dim | **1,152 = 1.5×d**, GeGLU | **3,072 = 4×d**, GELU |
| per-layer params | 5.01M | 7.08M (enc) / 9.44M (dec) |
| total | **149.0M** | **143.2M** + positional tables |

**SCMD can buy ~8 more layers at zero parameter cost by narrowing the FFN**, and every
encoder-decoder and bidirectional depth source says that is the better trade. `tay2022scale`'s
`32EL` row further says the **encoder** is the cheap place to put them — which is where SCMD is
currently thinnest (4 and 6 layers) and where the 64-premise reading job actually lives.

**(c) Encoder-decoder initialisation at this depth — UNSETTLED, and the two derivations
CONTRADICT each other.** `wang2022deepnet` (held) prescribes an encoder weight scale of
`0.87·(N⁴M)^(−1/16)` = **0.550** at `N=4, M=6`; `wang2022magneto`, claiming the same derivation,
prints `gain = sqrt((1/3)·log 3M·log 2N)` = **1.415** at the same shape — one shrinks the encoder's
initialisation ~2×, the other grows it ~1.4×. Meanwhile `walsh2025olmo2` *measured* a depth-scaled
rule (the `1/√(2·d·layer_idx)` family), found it worse for activation-scale preservation and for
width-wise hyperparameter transfer, and replaced it with a flat `N(0, 0.02)` for every parameter;
and `narang2021modifications` (held) found Fixup — the third member of that family — to be the
worst row in its sweep. **Recommendation: plain `N(0, 0.02)` or Xavier with no depth term.** It is
the only option anyone reports having *chosen after measuring*, and it is what SCMD would default
to anyway. What survives from Magneto/DeepNet is structural and worth encoding regardless:
**encoder and decoder want different constants, the constant depends on *both* depths, and
cross-attention and the Q/K projections are excluded.**

**(d) GELU vs GEGLU/SwiGLU at ≤150M with the 2/3 correction actually applied — NOT MEASURED BY
ANYONE.** Four recipes at 110–150M, four different parameter policies, no clean arm:

| source | policy | result |
|---|---|---|
| `geiping2023cramming` | uncompensated — inner dim halves, params ≈ constant | *"small improvements"*, no number |
| `portes2023mosaicbert` | uncompensated + grow the model 110M → **137M** | *"a Pareto improvement across all timescales"*, entangled with 4 other changes |
| `warner2024modernbert` | inner dim **1.5×d**, i.e. FFN *shrunk* below 4×d GELU and below the 2/3 rule's 2,048 | GeGLU ≈ SwiGLU; no GELU arm |
| `shazeer2020glu` (held) | **2/3 rule**, params and FLOPs matched | +0.3–0.6, at 220M, on span corruption |

**SCMD's `4×d GELU` line is not refuted.** The cheapest defensible upgrade is Cramming's version
(gate it, halve the inner dimension, keep the parameter count) — the only variant measured at
SCMD's compute budget. `so2021primer` offers a third option that costs *nothing*: squared ReLU,
argued to be algebraically ReGLU-with-`U = V`, *"without additional parameters"*, validated from
20M up. **But Primer's own App. A.12 ran it on encoder-decoder masked LM and found it merely equal
to Transformer++**, with the authors concluding that *"modifications that work well for
auto-regressive language modeling may not be as effective for masked language modeling"* — which
is the single best-sourced warning in this pass and applies to half of Tier G.1.

**(e) A tied output head competing with an untied pointer head in one softmax — the mechanism has a
precedent, the ablation does not exist.** `gu2016copying` (CopyNet) is the architecture: generate-
and copy-mode scores share one normaliser `Z`, and the paper states plainly that *"the two modes
are basically competing through a softmax function"*, that no mode labels are needed because the
gradient coordinates them, and that when the target is not copyable *"the copy-mode is discouraged
due to the competition from the shared normalization term Z"*. **That negative gradient is R9,
stated in 2016.** Two consequences for SCMD: a pointer-supervision loss is unnecessary; and the
pointer head spends most of every step being actively suppressed, so its logit scale — not just its
accuracy — is worth logging in the pilot. **Nobody has ablated one-softmax against a gate**, in
either direction: `see2017pointergen` and `merity2017pointersentinel` (both held) never train the
shared-`Z` variant and CopyNet never trains theirs.

On the tie itself, three measurements say it is approximately free at this scale —
`geiping2023cramming` (*"no improvements from decoupling"*), `chung2021rethinking` (+0.4 average,
non-uniform), `liu2024mobilellm` (−0.2, held) — so **keep it**. The unexplored lever is
`chung2021rethinking`'s: decoupling the *shapes* (small input embedding, full-width output head)
beat the reverse allocation with 43% fewer fine-tuning parameters. SCMD's tie forbids it, and at
`pilot-40M` the tied embedding is 8.4M of 47.0M — **18% of the model** [d].

### Findings that would change what SCMD builds

1. **Narrow the FFN, deepen the stack.** The exact-arithmetic comparison above. This is one config
   change, parameter-neutral, and it is the recommendation of four independent sources in SCMD's
   own architecture families. `tay2022scale` says put the layers in the **encoder**.
2. **Upstream loss and downstream quality INVERT under encoder-depth scaling.** `tay2022scale`'s
   `Small 32EL` has the worst `Ppl (C4)` in Table 4 (−1.897, against Base's −1.752) and the
   second-best downstream average. **Anyone selecting SCMD's architecture on validation NELBO would
   pick the wrong model.** This is independent corroboration that R4's pass@1 gate is not merely
   more expensive than a loss gate — it is measuring a different ordering.
3. **Three free changes, each shipped by at least two of the from-scratch bidirectional recipes:**
   a LayerNorm after the embedding block (Cramming, ModernBERT); no bias terms in any linear layer
   or LayerNorm (ModernBERT, Cramming — *"allow us to spend more of our parameter budget in linear
   layers"*); and sparse token prediction, i.e. computing the vocabulary projection **only at
   supervised positions** (`izsak2021budget`, Cramming). The third is the one to check first: with
   `Ly = 384` and a `16,384 + 64`-wide head, and a masked-diffusion loss that is only defined at
   masked positions, SCMD may already be computing the full head at every position.
4. **A decoder bias is a 16,384-parameter mitigation for tying that SCMD does not have.**
   `warner2024modernbert` keeps exactly one bias in the whole model, in the final decoder linear
   layer, *"hypothesiz[ing] a decoder bias might help alleviate weight tying's negative effects"*.
   Under SCMD's shared softmax the tied head has one degree of freedom fewer than the pointer head
   it competes with; a per-token bias restores it. 0.03% of `pilot-40M`.
5. **QK-Norm remains un-isolated, and now it is explained rather than merely noticed.**
   `walsh2025olmo2` ablates norm placement and QK-norm together and reports *"In isolation,
   neither of these changes yield good results, but together they improve both the growth and the
   spikiness of the L2 norm of the gradient"*. `DISCREPANCIES.md` G-2's standing finding — that
   `henry2020qknorm`'s headline is the joint effect of QK-Norm and a ScaleNorm→LayerNorm swap —
   is not a defect of that paper's design so much as a property of the intervention. **Any future
   QK-Norm proposal for SCMD must arrive with its normalisation placement attached.**
6. **Pre-norm is right for SCMD, but it is not free and it is not the whole story.**
   `nguyen2019transformers` measures pre-norm **losing 0.75 BLEU** to post-norm at high resource
   (26.83 vs 27.58) while being the only configuration that trains without warmup past 4 layers.
   SCMD is in the low-resource arm where pre-norm wins (+0.27). `shleifer2021normformer` then shows
   pre-norm's *own* pathology — early-layer gradients much larger than late-layer ones — and fixes
   it for ~6% memory and step time at 125M, worth 57% of the compute to match baseline MLM
   perplexity; but `geiping2023cramming` tested that exact fix at a one-GPU budget and got nothing.
   **A P4 candidate to try, not a change to adopt.**
7. **The 6e-4 peak LR at 47M is probably not leaving anything on the table** (agent D's line, but
   the datum is here): `shleifer2021normformer`'s Table 1 raises the peak LR **5×** on an
   unmodified 124M pre-LN baseline — `6e-4 → 3e-3` — and perplexity moves by **0.02** (21.11 →
   21.09), without divergence. The ~1.0 perplexity NormFormer gains at that size comes from the
   normalisation, not from the LR it enables. The stability payoff of extra norms appears at 2.7B,
   where the baseline diverged at the same LR.

### What the literature does not answer at SCMD's scale

- **How to split a depth budget between two stacks.** `tay2022scale`'s `32EL` row is the only
  measurement of asymmetric encoder/decoder depth anywhere in the library, and it is one row.
- **Cross-attention design.** `alayrac2022flamingo` (held) covers insertion frequency and gating in
  a frozen-LM setting; `wang2022magneto` states a normalisation/initialisation policy for it in one
  sentence; `dejong2023fido` (held, G.2) reduces its layer count for inference. **Nobody measures
  cross-attention frequency, width or normalisation in a from-scratch encoder-decoder at ≤150M.**
- **Encoder/decoder parameter *sharing*.** `raffel2020t5` shows it costs 0.47 GLUE and halves the
  non-embedding parameters at 220M on single-pass data. **In a data-constrained 100-epoch regime it
  is a regularisation lever, not just a memory one, and nothing measures it there.**
- **Whether any of the depth results survive a masked-diffusion objective.** Every depth source is
  AR or single-mask MLM. `liu2024mobilellm`'s own note already flags the mechanism gap: depth buys
  sequential computation that SCMD's 32–64 denoising steps may already supply.
- **The one-softmax-vs-gate ablation for a pointer head.** Unmeasured in either direction.

---

## Searched and rejected

**Fetched, read, and dropped:**
- `zhang2019dsinit` — *Improving Deep Transformer with Depth-Scaled Initialization and Merged
  Attention* (EMNLP 2019, 1908.11365). Real encoder-decoder init work at NMT scale (+1.1 BLEU at 12
  layers), but it targets **post-norm** deep transformers, and question (c) is already covered — and
  better contested — by `wang2022deepnet` (held) + `wang2022magneto` + `walsh2025olmo2`. **The PDF
  was fetched and then deleted**; re-fetch only if P4 revisits post-norm.

**Considered and not fetched, with the reason:**
- `vaswani2017attention` — deliberately not added. Every architecture line SCMD departs from
  (LayerNorm bias, positions, activation, tying, head_dim) is better sourced by `raffel2020t5`,
  which is the encoder-decoder SCMD actually resembles.
- `press2017tying` / `inan2016tying` — the tying origin. Superseded for SCMD's regime by
  `chung2021rethinking` (bidirectional, ablated), `batley2026leviathan` (held, scale-resolved) and
  `liu2024mobilellm` (held, param-matched at 135M).
- `hendrycks2016gelu` — the GELU origin, measured on MNIST/CIFAR/small nets with no LM-scale
  comparison. `geiping2023cramming`'s null (*"no benefits from changing to another activation than
  GELU"*) is stronger evidence for SCMD's spec line than the origin paper.
- Huang et al., *Improving Transformer Optimization Through Better Initialization* (T-Fixup, ICML
  2020) — encoder-decoder, warmup-free, small-data NMT, and squarely on question (c). **No arXiv
  preprint to archive**, and adding a `NO_PDF` entry means editing `tests/unit/test_refs_library.py`
  which is outside this pass's territory. Its content is covered by `xiong2020onlayernorm` +
  `nguyen2019transformers`. **Worth revisiting if the merge agent can touch `tests/`.**
- `dehghani2023vit22b` — QK-Norm's other well-known adoption, but vision at 22B; the isolation
  problem is not solved there either.
- `biderman2023pythia`, `allal2025smollm2`, `groeneveld2024olmo` — small-model *suites* with
  configuration tables but no architecture ablations at ≤150M. `walsh2025olmo2` supersedes OLMo 1
  for the ablation content, and Pythia/SmolLM2's contributions are data and training-order, i.e.
  agents C and D.
- `loshchilov2025ngpt` (nGPT) — hypersphere normalisation; changes the optimiser and the residual
  simultaneously, validated at 0.5–1B decoder-only. Too entangled and too far from the regime.
- Gheini et al., *Cross-Attention is All You Need* — cross-attention under **fine-tuning transfer**,
  not from-scratch design. Does not answer the open cross-attention question above.
- Nguyen et al., *Do Wide and Deep Networks Learn the Same Things?* — the representation-analysis
  paper `warner2024modernbert` cites for Deep&Narrow "learning patterns"; it has no language-model
  training result, so it adds nothing over `tay2022scale`/`turc2019wellread`.
- Bondarenko et al., *Quantizable Transformers* — attention no-ops and softmax variants, but the
  objective is post-training quantisation; overlaps `gu2025attentionsink` (held) on the mechanism.

---

## Handoffs

**To agent B (positional encoding, packing, attention efficiency/length):**
- Krell et al., *Efficient Sequence Packing without Cross-contamination* (2107.02027) — cited by
  `warner2024modernbert` for its >99% packing efficiency. SCMD packs 64 fixed-width slots, so the
  question is whether the same machinery applies to the `Ly = 384` decoder side.
- `portes2023mosaicbert` §2.2.3 and `warner2024modernbert` §2.1.2 both ship **unpadding** —
  concatenating a minibatch into a single sequence of batch size 1, reported at *"a 10-to-20
  percent performance improvement over other unpadding methods"* for ModernBERT. SCMD's premise
  slots are padded to `Lp = 80` by construction and most are shorter; this is a live throughput
  lever on the 5,248-position encoder and belongs in B's §5.4 accounting.
- Hua et al., *Transformer Quality in Linear Time* (2202.10447) — the source of Cramming's **scaled
  sinusoidal** positional embeddings, which Cramming found *"incremental benefits over learned or
  unscaled sinusoidal embeddings"*. SCMD uses learned absolute tables.

**To agent C (masking and diffusion objectives):**
- `portes2023mosaicbert` measured a **30% masking ratio** beating 15% on both MLM loss and GLUE;
  `geiping2023cramming` §4.3 measured 40% (Wettig et al.) and found **no improvement** at a
  one-GPU budget. Two from-scratch bidirectional measurements disagreeing on mask rate is C's
  territory and bears on `p_tac = 0.5`.
- `raffel2020t5` §3.1.4/§3.2.3 (span corruption, denoising vs LM objective) — the objective half of
  T5, explicitly not covered here.

**To agent D (optimiser, LR, batch, numerics):**
- `shleifer2021normformer` Table 1's 125M rows: a 5× peak-LR change worth 0.02 perplexity on an
  unmodified baseline (see Finding 7).
- `geiping2023cramming` §4.3 (Adam β₂ = 0.98, wd 0.01, **grad clip 0.5**, one-cycle schedules;
  higher-order and adaptive alternatives all null at this budget) and `izsak2021budget` §3.1/§4
  (LAMB no better than AdamW at 24h).
- `warner2024modernbert` Table 6: **StableAdamW**, a trapezoidal schedule, `wd = 1e-5` (not 0.1),
  batch-size **warmup** from 768 to 4,608 over 50B tokens, and *"fully decoupled weight decay"* —
  a complete published recipe for a 149M bidirectional encoder, and several lines diverge sharply
  from SCMD's spec.
- `walsh2025olmo2` §3.3.3 on **z-loss**, including the finding that Flash Attention's fused z-loss
  does not match a manual PyTorch implementation.
- `portes2023mosaicbert` §2.2.3: LayerNorm in **bfloat16** with no observed instability — a
  numerics decision that interacts with SCMD's `bf16 autocast + fp32 master` line.

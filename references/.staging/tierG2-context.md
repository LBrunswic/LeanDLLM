# Tier G.2 — context length, second pass (2026-08-03)

17 new entries · 17 new PDFs (29.0 MB) · **117 block quotes, 144 checked fragments, 0
unreproducible** against `test_refs_quotes.py`'s own normaliser, run from a standalone replica
driven by the key→eprint map below (the real test cannot see these notes until the bib entries
merge).

Area: positional design, the many-short-sequences regime, padding and packing, retrieval position
effects. Existing G.2 keys untouched.

---

## Bib entries

```bibtex
@article{su2024roformer,
  title        = {RoFormer: Enhanced Transformer with Rotary Position Embedding},
  author       = {Jianlin Su and Yu Lu and Shengfeng Pan and Ahmed Murtadha and Bo Wen and Yunfeng Liu},
  journal      = {Neurocomputing},
  volume       = {568},
  pages        = {127063},
  year         = {2024},
  eprint       = {2104.09864},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2104.09864}
}

@inproceedings{shaw2018relative,
  title        = {Self-Attention with Relative Position Representations},
  author       = {Peter Shaw and Jakob Uszkoreit and Ashish Vaswani},
  booktitle    = {NAACL-HLT 2018},
  year         = {2018},
  eprint       = {1803.02155},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1803.02155}
}

@inproceedings{ruoss2023randomized,
  title        = {Randomized Positional Encodings Boost Length Generalization of Transformers},
  author       = {Anian Ruoss and Gr{\'e}goire Del{\'e}tang and Tim Genewein and Jordi Grau-Moya and R{\'o}bert Csord{\'a}s and Mehdi Bennani and Shane Legg and Joel Veness},
  booktitle    = {ACL 2023},
  year         = {2023},
  eprint       = {2305.16843},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2305.16843}
}

@article{krell2022packing,
  title        = {Efficient Sequence Packing without Cross-contamination: Accelerating Large Language Models without Impacting Performance},
  author       = {Mario Michael Krell and Matej Kosec and Sergio P. Fonseca and Andrew Fitzgibbon},
  journal      = {arXiv preprint arXiv:2107.02027},
  year         = {2022},
  eprint       = {2107.02027},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2107.02027}
}

@inproceedings{dao2022flashattention,
  title        = {FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness},
  author       = {Tri Dao and Daniel Y. Fu and Stefano Ermon and Atri Rudra and Christopher R{\'e}},
  booktitle    = {NeurIPS 2022},
  year         = {2022},
  eprint       = {2205.14135},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2205.14135}
}

@inproceedings{dao2024flashattention2,
  title        = {FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning},
  author       = {Tri Dao},
  booktitle    = {ICLR 2024},
  year         = {2024},
  eprint       = {2307.08691},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2307.08691}
}

@inproceedings{zhai2023bytetransformer,
  title        = {ByteTransformer: A High-Performance Transformer Boosted for Variable-Length Inputs},
  author       = {Yujia Zhai and Chengquan Jiang and Leyuan Wang and Xiaoying Jia and Shang Zhang and Zizhong Chen and Xin Liu and Yibo Zhu},
  booktitle    = {IEEE IPDPS 2023},
  year         = {2023},
  eprint       = {2210.03052},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2210.03052}
}

@article{dong2024flexattention,
  title        = {FlexAttention: A Programming Model for Generating Optimized Attention Kernels},
  author       = {Juechu Dong and Boyuan Feng and Driss Guessous and Yanbo Liang and Horace He},
  journal      = {arXiv preprint arXiv:2412.05496},
  year         = {2024},
  eprint       = {2412.05496},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2412.05496}
}

@inproceedings{zhao2024seqcomposition,
  title        = {Analysing The Impact of Sequence Composition on Language Model Pre-Training},
  author       = {Yu Zhao and Yuanbin Qu and Konrad Staniszewski and Szymon Tworkowski and Wei Liu and Piotr Mi{\l}o{\'s} and Yuxiang Wu and Pasquale Minervini},
  booktitle    = {ACL 2024},
  year         = {2024},
  eprint       = {2402.13991},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2402.13991}
}

@inproceedings{ding2024truncations,
  title        = {Fewer Truncations Improve Language Modeling},
  author       = {Hantian Ding and Zijian Wang and Giovanni Paolini and Varun Kumar and Anoop Deoras and Dan Roth and Stefano Soatto},
  booktitle    = {ICML 2024},
  year         = {2024},
  eprint       = {2404.10830},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2404.10830}
}

@inproceedings{hsieh2024foundinmiddle,
  title        = {Found in the Middle: Calibrating Positional Attention Bias Improves Long Context Utilization},
  author       = {Cheng-Yu Hsieh and Yung-Sung Chuang and Chun-Liang Li and Zifeng Wang and Long T. Le and Abhishek Kumar and James Glass and Alexander Ratner and Chen-Yu Lee and Ranjay Krishna and Tomas Pfister},
  booktitle    = {Findings of ACL 2024},
  year         = {2024},
  eprint       = {2406.16008},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2406.16008}
}

@inproceedings{levy2024sametask,
  title        = {Same Task, More Tokens: the Impact of Input Length on the Reasoning Performance of Large Language Models},
  author       = {Mosh Levy and Alon Jacoby and Yoav Goldberg},
  booktitle    = {ACL 2024},
  year         = {2024},
  eprint       = {2402.14848},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2402.14848}
}

@inproceedings{lu2022fantastically,
  title        = {Fantastically Ordered Prompts and Where to Find Them: Overcoming Few-Shot Prompt Order Sensitivity},
  author       = {Yao Lu and Max Bartolo and Alastair Moore and Sebastian Riedel and Pontus Stenetorp},
  booktitle    = {ACL 2022},
  year         = {2022},
  eprint       = {2104.08786},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2104.08786}
}

@inproceedings{ratner2023pcw,
  title        = {Parallel Context Windows for Large Language Models},
  author       = {Nir Ratner and Yoav Levine and Yonatan Belinkov and Ori Ram and Inbal Magar and Omri Abend and Ehud Karpas and Amnon Shashua and Kevin Leyton-Brown and Yoav Shoham},
  booktitle    = {ACL 2023},
  year         = {2023},
  eprint       = {2212.10947},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2212.10947}
}

@inproceedings{jin2025longcontextrag,
  title        = {Long-Context LLMs Meet RAG: Overcoming Challenges for Long Inputs in RAG},
  author       = {Bowen Jin and Jinsung Yoon and Jiawei Han and Sercan {\"O}. Ar{\i}k},
  booktitle    = {ICLR 2025},
  year         = {2025},
  eprint       = {2410.05983},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2410.05983}
}

@inproceedings{wagstaff2019limitations,
  title        = {On the Limitations of Representing Functions on Sets},
  author       = {Edward Wagstaff and Fabian B. Fuchs and Martin Engelcke and Ingmar Posner and Michael A. Osborne},
  booktitle    = {ICML 2019},
  year         = {2019},
  eprint       = {1901.09006},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1901.09006}
}

@inproceedings{wu2025positionbias,
  title        = {On the Emergence of Position Bias in Transformers},
  author       = {Xinyi Wu and Yifei Wang and Stefanie Jegelka and Ali Jadbabaie},
  booktitle    = {ICML 2025},
  year         = {2025},
  eprint       = {2502.01951},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2502.01951}
}
```

---

## INDEX rows

Append to `references/INDEX.md`, **Tier G.2** table.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `su2024roformer` | RoFormer: Enhanced Transformer with Rotary Position Embedding | Neurocomputing 568 (2024) · 2104.09864 | whitepaper §5.1/§8.1 — the RoPE primary source the library cited only through its descendants; its §4.2/§4.3 BERT-base MLM arm is the one bidirectional learned-absolute-vs-RoPE comparison, and it wins on loss while losing on 5 of 6 GLUE tasks. | [pdf](pdf/2104.09864.pdf) |
| `shaw2018relative` | Self-Attention with Relative Position Representations | NAACL-HLT 2018 · 1803.02155 | whitepaper §5.1/§5.2 — the origin of the relative-position bias, and the only measurement of a non-causal stack with no positional information at all (`k = 0` → 12.5 BLEU against 25.8); its `k` sweep says the usable positional signal spans ~2 tokens. | [pdf](pdf/1803.02155.pdf) |
| `ruoss2023randomized` | Randomized Positional Encodings Boost Length Generalization of Transformers | ACL 2023 · 2305.16843 | whitepaper §5.1/§7.1 — the closest published analogue of SCMD's per-example `BASE` shuffle, with the negative control (unsorted randomized positions carry no extractable signal, −15.7%) and a bidirectional 10-seed sweep in which the learned absolute table is the worst option on a permutation-invariant task. | [pdf](pdf/2305.16843.pdf) |
| `krell2022packing` | Efficient Sequence Packing without Cross-contamination: Accelerating Large Language Models without Impacting Performance | arXiv preprint (Graphcore), v2 Oct 2022 · 2107.02027 | whitepaper §5.2/§5.4 — the padding-fraction and packing literature's primary source (50% of Wikipedia-512 is `<pad>`; 2× available), and the first of two independent measurements that the block-diagonal mask itself costs ~4.3% of throughput. | [pdf](pdf/2107.02027.pdf) |
| `dao2022flashattention` | FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness | NeurIPS 2022 · 2205.14135 | whitepaper §5.4 — why the 5,248-position encoder does not decide peak VRAM (attention memory is linear, up to 20× more efficient), plus the compute/memory-bound taxonomy that says SCMD's `Lp = 80` slots are not attention-bound at all. | [pdf](pdf/2205.14135.pdf) |
| `dao2024flashattention2` | FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning | ICLR 2024 · 2307.08691 | whitepaper §5.4 — the kernel SCMD will run and the 72%-MFU ceiling any §5.4 number is read against; §3.1.2's causal block-skipping is the 50%-sparse case of SCMD's 98.5%-sparse encoder mask, and §3.3's occupancy argument is why the `K` axis belongs in the batch dimension. | [pdf](pdf/2307.08691.pdf) |
| `zhai2023bytetransformer` | ByteTransformer: A High-Performance Transformer Boosted for Variable-Length Inputs | IEEE IPDPS 2023 · 2210.03052 | whitepaper §5.4 — the only source that decomposes the padding penalty by module, in a bidirectional BERT encoder at sequence lengths 64–384: at 60% mean occupancy, un-padding the non-attention stack alone is worth 24.7%. | [pdf](pdf/2210.03052.pdf) |
| `dong2024flexattention` | FlexAttention: A Programming Model for Generating Optimized Attention Kernels | arXiv preprint (PyTorch/Meta), Dec 2024 · 2412.05496 | whitepaper §5.2/§5.4 — names SCMD's encoder mask (a document mask), ships it, and measures what it costs to get wrong: 5.49–8.00× against a materialised boolean mask, whose cost grows quadratically with length. | [pdf](pdf/2412.05496.pdf) |
| `zhao2024seqcomposition` | Analysing The Impact of Sequence Composition on Language Model Pre-Training | ACL 2024 · 2402.13991 | whitepaper §5.1/§5.4 — block-diagonal (intra-document) masking measured in *pre-training from scratch* at 1.3B rather than in finetuning: best on all three downstream axes, margin growing with context length, at a 4.0% throughput cost. | [pdf](pdf/2402.13991.pdf) |
| `ding2024truncations` | Fewer Truncations Improve Language Modeling | ICML 2024 · 2404.10830 | whitepaper §5.2 — what SCMD's `Lp` coverage gate trades away if over-length premises are truncated rather than dropped: truncation in training data accounts for up to 58.3% of closed-domain hallucination. | [pdf](pdf/2404.10830.pdf) |
| `hsieh2024foundinmiddle` | Found in the Middle: Calibrating Positional Attention Bias Improves Long Context Utilization | Findings of ACL 2024 · 2406.16008 | whitepaper §5.1/§9 — the decomposition `attention = relevance + positional bias` that makes "does permutation invariance remove lost-in-the-middle?" answerable: SCMD has no slot index for the bias term to be a function of, so it cancels rather than averaging. | [pdf](pdf/2406.16008.pdf) |
| `levy2024sametask` | Same Task, More Tokens: the Impact of Input Length on the Reasoning Performance of Large Language Models | ACL 2024 · 2402.14848 | whitepaper §5.2/§7.1 — the residual after position and distractor-relevance are both controlled away: length alone degrades reasoning (0.92 → 0.68 over 250–3,000 tokens), so `K = 64` has a quality cost even when every distractor is ignorable. | [pdf](pdf/2402.14848.pdf) |
| `lu2022fantastically` | Fantastically Ordered Prompts and Where to Find Them: Overcoming Few-Shot Prompt Order Sensitivity | ACL 2022 · 2104.08786 | whitepaper §5.1/§9 — the price of *not* being permutation-invariant, measured: an arbitrary ordering of four i.i.d. items swings accuracy from ~85% to chance, against <1% seed variance for fine-tuning, and more items does not help. | [pdf](pdf/2104.08786.pdf) |
| `ratner2023pcw` | Parallel Context Windows for Large Language Models | ACL 2023 · 2212.10947 | whitepaper §5.1/§7.1 — the only published system that gives every parallel item the *same* position vectors, i.e. SCMD's encoder exactly; its `B = 5–7` diminishing-returns finding is the most uncomfortable external data point for `K = 64`. | [pdf](pdf/2212.10947.pdf) |
| `jin2025longcontextrag` | Long-Context LLMs Meet RAG: Overcoming Challenges for Long Inputs in RAG | ICLR 2025 · 2410.05983 | whitepaper §7.1/R2 — quality versus number of retrieved items is *non-monotone*, and the shape depends on the retriever: an inverted U for a strong retriever, monotone for BM25 (SCMD's `retrieval_hard`); training with the distractors present flattens it. | [pdf](pdf/2410.05983.pdf) |
| `wagstaff2019limitations` | On the Limitations of Representing Functions on Sets | ICML 2019 · 1901.09006 | whitepaper §5.1/§5.2 — the correction to Deep Sets' central theorem: universal set-function representation needs a latent dimension at least the set size, which does not bind SCMD's cross-attending encoder but bounds every latent-bottleneck option at `L ≥ K = 64`. | [pdf](pdf/1901.09006.pdf) |
| `wu2025positionbias` | On the Emergence of Position Bias in Transformers | ICML 2025 · 2502.01951 | whitepaper §5.1/R5 — position bias traced to two mechanisms (causal masking and relative positional encodings), neither present in SCMD's bidirectional position-free-across-slots encoder; and lost-in-the-middle shown to need a training-data end-bias as well, which a per-example shuffle precludes. | [pdf](pdf/2502.01951.pdf) |

---

## CLAUDE.md rows

Append to **Tier G.2** in `CLAUDE.md`'s index.

| key | paper | substantiates | local |
|---|---|---|---|
| `su2024roformer` | RoFormer: Enhanced Transformer with Rotary Position Embedding | whitepaper §5.1/§8.1 — the RoPE primary source; its BERT-base bidirectional arm wins on MLM loss and loses on 5 of 6 GLUE tasks | [notes](references/notes/su2024roformer.md) · [pdf](references/pdf/2104.09864.pdf) |
| `shaw2018relative` | Self-Attention with Relative Position Representations | whitepaper §5.1/§5.2 — the relative-bias origin; `k = 0` (no position) halves BLEU in a non-causal stack and `k = 2` is already the plateau | [notes](references/notes/shaw2018relative.md) · [pdf](references/pdf/1803.02155.pdf) |
| `ruoss2023randomized` | Randomized Positional Encodings | whitepaper §5.1/§7.1 — the closest analogue of SCMD's `BASE` shuffle, with the negative control; on a permutation-invariant task the learned absolute table is the worst option | [notes](references/notes/ruoss2023randomized.md) · [pdf](references/pdf/2305.16843.pdf) |
| `krell2022packing` | Efficient Sequence Packing without Cross-contamination | whitepaper §5.2/§5.4 — 50% of tokens are padding at BERT-512, 2× available, and the block-diagonal mask itself costs 4.3% | [notes](references/notes/krell2022packing.md) · [pdf](references/pdf/2107.02027.pdf) |
| `dao2022flashattention` | FlashAttention | whitepaper §5.4 — attention memory is linear, so 5,248 encoder positions do not decide peak VRAM; and `Lp = 80` slots are not attention-bound at all | [notes](references/notes/dao2022flashattention.md) · [pdf](references/pdf/2205.14135.pdf) |
| `dao2024flashattention2` | FlashAttention-2 | whitepaper §5.4 — the kernel SCMD runs, the 72%-MFU ceiling, and the block-skipping and occupancy arguments that put the `K` axis in the batch dimension | [notes](references/notes/dao2024flashattention2.md) · [pdf](references/pdf/2307.08691.pdf) |
| `zhai2023bytetransformer` | ByteTransformer | whitepaper §5.4 — the padding penalty decomposed by module in a bidirectional encoder at lengths 64–384: 24.7% from un-padding the non-attention stack alone | [notes](references/notes/zhai2023bytetransformer.md) · [pdf](references/pdf/2210.03052.pdf) |
| `dong2024flexattention` | FlexAttention | whitepaper §5.2/§5.4 — SCMD's encoder mask is a document mask; a materialised boolean mask is 5.49–8.00× slower and degrades with length | [notes](references/notes/dong2024flexattention.md) · [pdf](references/pdf/2412.05496.pdf) |
| `zhao2024seqcomposition` | Analysing The Impact of Sequence Composition on Language Model Pre-Training | whitepaper §5.1/§5.4 — intra-document (block-diagonal) masking in from-scratch pre-training at 1.3B: best on all three axes, 4.0% slower | [notes](references/notes/zhao2024seqcomposition.md) · [pdf](references/pdf/2402.13991.pdf) |
| `ding2024truncations` | Fewer Truncations Improve Language Modeling | whitepaper §5.2 — what the `Lp` gate trades away if over-length premises are truncated: up to 58.3% of closed-domain hallucination is truncation-caused | [notes](references/notes/ding2024truncations.md) · [pdf](references/pdf/2404.10830.pdf) |
| `hsieh2024foundinmiddle` | Found in the Middle | whitepaper §5.1/§9 — attention decomposes as relevance + positional bias; SCMD has no slot index, so the bias term cancels rather than averaging | [notes](references/notes/hsieh2024foundinmiddle.md) · [pdf](references/pdf/2406.16008.pdf) |
| `levy2024sametask` | Same Task, More Tokens | whitepaper §5.2/§7.1 — with position and distraction controlled away, length alone still costs 0.92 → 0.68; `K` is never free | [notes](references/notes/levy2024sametask.md) · [pdf](references/pdf/2402.14848.pdf) |
| `lu2022fantastically` | Fantastically Ordered Prompts | whitepaper §5.1/§9 — the price of not being permutation-invariant: ~85% to chance across orderings of four i.i.d. items | [notes](references/notes/lu2022fantastically.md) · [pdf](references/pdf/2104.08786.pdf) |
| `ratner2023pcw` | Parallel Context Windows | whitepaper §5.1/§7.1 — the only system that reuses the same positions across parallel items, i.e. SCMD's encoder; diminishing returns at `B = 5–7` | [notes](references/notes/ratner2023pcw.md) · [pdf](references/pdf/2212.10947.pdf) |
| `jin2025longcontextrag` | Long-Context LLMs Meet RAG | whitepaper §7.1/R2 — quality vs item count is non-monotone with a strong retriever and monotone with BM25; training with distractors flattens it | [notes](references/notes/jin2025longcontextrag.md) · [pdf](references/pdf/2410.05983.pdf) |
| `wagstaff2019limitations` | On the Limitations of Representing Functions on Sets | whitepaper §5.1/§5.2 — Deep Sets' sufficiency theorem corrected; bounds every latent-bottleneck option at `L ≥ K = 64` | [notes](references/notes/wagstaff2019limitations.md) · [pdf](references/pdf/1901.09006.pdf) |
| `wu2025positionbias` | On the Emergence of Position Bias in Transformers | whitepaper §5.1/R5 — position bias comes from causal masking and relative PEs; SCMD has neither across slots, and a shuffled `BASE` removes the data half too | [notes](references/notes/wu2025positionbias.md) · [pdf](references/pdf/2502.01951.pdf) |

---

## Appendix B rows (whitepaper.md)

`test_appendix_b_carries_the_same_key_set` requires these; format is the existing
`| *Title* (id) | key | relation |`.

| work | key | relation |
|---|---|---|
| *RoFormer: Enhanced Transformer with Rotary Position Embedding* (2104.09864) | `su2024roformer` | RoPE's primary source; at BERT-base bidirectional it converges faster on MLM loss and loses 5 of 6 GLUE tasks against a learned absolute table |
| *Self-Attention with Relative Position Representations* (1803.02155) | `shaw2018relative` | No positional information halves BLEU in a non-causal encoder-decoder (12.5 vs 25.8); a clipping distance of 2 already reaches the plateau |
| *Randomized Positional Encodings Boost Length Generalization of Transformers* (2305.16843) | `ruoss2023randomized` | Unsorted randomized positions carry no extractable signal (−15.7%), which is the negative control for SCMD's `BASE` shuffle; on a permutation-invariant task NoPE beats the learned table by 12.9 points |
| *Efficient Sequence Packing without Cross-contamination* (2107.02027) | `krell2022packing` | Up to 50% of tokens are padding at BERT-512, worth 2×; the block-diagonal masking scheme itself costs 4.3% of throughput |
| *FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness* (2205.14135) | `dao2022flashattention` | Attention memory is linear in sequence length, so 5,248 encoder positions do not decide peak VRAM; block-sparse speedup is proportional to sparsity |
| *FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning* (2307.08691) | `dao2024flashattention2` | 50%-sparse causal masking buys 1.7–1.8× by block skipping; SCMD's encoder mask is 98.5% sparse. 72% MFU is the published ceiling |
| *ByteTransformer: A High-Performance Transformer Boosted for Variable-Length Inputs* (2210.03052) | `zhai2023bytetransformer` | At 60% mean/max occupancy, un-padding the non-attention modules alone accelerates a BERT encoder by 24.7%; 60% total with fused MHA |
| *FlexAttention: A Programming Model for Generating Optimized Attention Kernels* (2412.05496) | `dong2024flexattention` | A materialised boolean document mask is 5.49–8.00× slower than a BlockMask and its cost grows quadratically with length |
| *Analysing The Impact of Sequence Composition on Language Model Pre-Training* (2402.13991) | `zhao2024seqcomposition` | Intra-document masking is best on ICL, memorisation and context utilisation in 1.3B from-scratch pre-training, with the margin growing with context length, at 4.0% throughput |
| *Fewer Truncations Improve Language Modeling* (2404.10830) | `ding2024truncations` | Truncation in training data accounts for up to 58.3% of closed-domain hallucination; encoder-decoder pipelines historically avoided it by construction |
| *Found in the Middle: Calibrating Positional Attention Bias Improves Long Context Utilization* (2406.16008) | `hsieh2024foundinmiddle` | Attention decomposes as relevance + positional bias (0.76 rank correlation); removing the bias term roughly triples middle-document recall at K = 20 |
| *Same Task, More Tokens* (2402.14848) | `levy2024sametask` | With position and distraction both neutralised, length alone drops accuracy 0.92 → 0.68 between 250 and 3,000 tokens |
| *Fantastically Ordered Prompts and Where to Find Them* (2104.08786) | `lu2022fantastically` | Order of four i.i.d. items swings accuracy from ~85% to chance, against <1% seed variance for fine-tuning, and does not improve with more items |
| *Parallel Context Windows for Large Language Models* (2212.10947) | `ratner2023pcw` | The only published system reusing identical positions across parallel windows; diminishing returns at B = 5–7 in the untrained condition |
| *Long-Context LLMs Meet RAG* (2410.05983) | `jin2025longcontextrag` | Inverted-U in retrieved-item count with a strong retriever (e5, Recall@40 0.90), monotone with BM25 (0.73); training with hard negatives flattens the curve |
| *On the Limitations of Representing Functions on Sets* (1901.09006) | `wagstaff2019limitations` | Universal set-function representation via sum-pooling needs latent dimension ≥ set size; does not bind a cross-attending encoder, bounds every latent bottleneck at 64 |
| *On the Emergence of Position Bias in Transformers* (2502.01951) | `wu2025positionbias` | Position bias is produced by causal masking and relative PEs; lost-in-the-middle additionally requires an end-biased training distribution |

---

## Findings

Ten items. **F1–F3 and F6 are the ones that would change what SCMD builds or how it is
measured.** Every `[m]` cited is a committed SCMD measurement; `[d]` is derived arithmetic shown
inline.

### F1 — SCMD's encoder is 64 short sequences, not a 5,248-token context, and implementing it as the latter is measured at 5.5–8× slower

The 5,248 encoder positions are `Lt = 128` target tokens plus `K = 64 × Lp = 80`. Written as one
sequence with a block-diagonal mask, the live score density is `(128² + 64·80²) / 5248²` =
`425,984 / 27,541,504` = **1.55%, i.e. 98.5% block-sparse [d]**.

- `dong2024flexattention` §6.2: variants without native FAv2 support run **5.49×–8.00× faster**
  under a `BlockMask` than under "SDPA kernels with itemized attention masks". §6.3: a precomputed
  `B × N × N` boolean document mask causes "a 25% decrease in the training throughput when the
  sequence length increases from 2k to 8k" — the penalty *grows* with length.
- Arithmetic for SCMD [d]: a `5248 × 5248` boolean mask is **27.5 MB per example**, **0.88 GB at
  micro-batch 32**, re-read from HBM at every encoder layer.
- `dao2024flashattention2` §3.1.2 measures the same block-skipping idea at the causal mask's 50%
  sparsity: **1.7–1.8×**. At 98.5% the recoverable factor is ~65×.

**Action, P4:** implement encoder self-attention either as a batched reshape `(B·K, Lp)` — no mask
at all, and `dao2024flashattention2` §3.3's occupancy argument says `B × K × heads` thread blocks
saturate the GPU trivially — or via `flex_attention` with a `BlockMask`. **Never dense SDPA with a
materialised boolean mask.** If §5.4's re-measured ms/step comes back surprisingly large, this is the
first thing to check, not the model size.

**Corollary the same arithmetic produces:** the place FlashAttention actually pays for SCMD is the
*decoder cross-attention*, `Ly = 384` against 5,248 memory positions = 2,015,232 scores per head per
layer → at 8 heads and micro-batch 32, **1.03 GB in bf16 per decoder layer** if materialised, ~6.2 GB
over 6 layers [d]. That is a quarter of the 24 GB card spent on attention intermediates, and it goes
to zero under FlashAttention (`dao2022flashattention` §4.3: memory "grows linearly with sequence
length", "up to 20× more memory efficient").

### F2 — roughly half the encoder is `<pad>`, and the honest recoverable budget is ~20–25%, not the 2× the packing literature advertises

SCMD's SOURCE premise rendering has mean **34.483 tokens [m]** over 100,107 names, with the
randomised slot name charged at `NAME_LP = 8`; `Lp = 80` was set by a coverage gate on the *tail*
(0.9439 of distinct premises fit [m]), so the mean necessarily pays for the tail. Occupancy is
therefore on the order of **45–55%** [d, from committed means — this is an estimate, not a
measurement].

- `krell2022packing` abstract: "up to 50% of all tokens can be padding"; on Wikipedia-512 "8.33
  billion tokens, of which 4.17 billion are padding tokens", worth 2×.
- **But that 2× is dominated by `512²` attention, which SCMD does not have.** SCMD's per-slot
  attention is `80²` and is negligible against the per-position FFN (`dao2022flashattention` §2.1's
  compute/memory-bound taxonomy).
- `zhai2023bytetransformer` §IV.D is the source that separates the two: "When the average sequence
  length is equal to 60% of the maximum, turning on the zero padding algorithm further accelerates
  the BERT transformer by **24.7%**" — that is the *non-attention* modules alone. Its §V
  decomposition is 7.1% (kernel fusion) + 24% (un-padding the linear stack) + 20% (fused padding-free
  MHA) = 60% on a single BERT layer, at lengths 64–384, i.e. SCMD's per-slot regime.

**Budget to carry into P4: ~20–25% of encoder step time is padding, recoverable by varlen /
un-padded attention rather than by bin-packing.** `krell2022packing`'s standard objection to
un-padding — load imbalance across devices — is a *cluster* objection; on node1's single 4090 the
paper's own Figure 5 puts un-padding above packing's theoretical ceiling.

**Instrumentation ask:** §5.4's re-measurement should report **mean and p90 slot occupancy** so this
stops being derived from a mean.

### F3 — the block-diagonal mask costs ~4%, measured twice independently, and it is a quality *gain* not a concession

- `krell2022packing` Table 1: overhead **4.287%** at packing depth 3 (IPU, BERT, hand-written
  masking + loss unpacking), stable at 4.28–4.48% across depths 2–8.
- `zhao2024seqcomposition` §3.1: "Compared to causal masking, we observe a **4.0%** efficiency
  degradation on intra-document causal masking" (A100, FlashAttention-2, LLaMA 1.3B, 150B tokens).

Two accelerators, two frameworks, two scales, agreeing to 0.3 points. **And the quality side is
positive and grows with context**: `zhao2024seqcomposition` Table 2, in-context learning average —
`IntraDoc` 11.60 vs `MixChunk` 10.33 at 2K (+1.27), and **10.99 vs 7.99 at 8K (+3.00, +37.5%
relative)**; +12.3% EM on knowledge memorisation at 8K. It is best or tied-best on all three axes.

This is the from-scratch pre-training counterpart to `wang2025blockattention`'s finetuning result
(−16.2 points imposed, −1.3 trained), and it lands on SCMD's side of that distinction: **SCMD trains
with independent slot encoding from step 1 and therefore never occupies the condition every
"parallel encoding hurts" result is measured in.**

### F4 — (a) answered: nothing supports moving SCMD off the learned absolute table, and the cheapest thing worth testing is *not* RoPE

`kazemnejad2023nope` is decoder-only length-generalization; the bidirectional evidence is:

- **`su2024roformer` §4.2/§4.3** — RoPE swapped into `bert-base-uncased` (110M, bidirectional MLM,
  100k steps): faster MLM convergence, then GLUE **MRPC +0.6, STS-B +1.2, SST-2 −2.8, QNLI −2.5,
  MNLI −4.4/−3.6**. (QQP's +15.2 is against a BERT baseline of 71.2 where published BERT-base F1 is
  ~88 — a broken run, and it is what carries the paper's "three out of six" sentence.) **RoPE wins the
  loss curve and loses downstream at SCMD's scale in SCMD's stack type.** Its one clean win is a
  *length* win (512 → 1024 cut-off, 64.13 → 66.07), which SCMD has declared a non-goal.
  *Note also recorded in the note:* the paper says it replaces BERT's "sinusoidal position encoding";
  `bert-base-uncased` uses a learned absolute table. The mislabelling makes the arm *more* relevant
  to SCMD, not less.
- **`shaw2018relative` Table 2** — clipping distance `k`: 0 → **12.5 BLEU**, 1 → 25.5, 2 → 25.8,
  256 → 25.8. Two things: a non-causal stack cannot go position-free (third independent confirmation
  after `haviv2022nopos` and `ruoss2023randomized`), and **the usable positional signal spans about
  two tokens**. Table 3: dropping the value-side term is free; dropping the key-side term costs 0.5.

**So the live question is not "RoPE or learned absolute" but "does SCMD need an 80-entry learned
table at all".** It spends 40,960 params at `d = 512` / 61,440 at `d = 768` to distinguish position
57 from 58, for a property `shaw2018relative` says saturates at offset 2. A T5-style bucketed
relative bias is a few hundred parameters, natively symmetric (hence natively bidirectional), and is
the scheme `kazemnejad2023nope` ranks first among explicit ones. **One P4 arm, not a redesign.**

### F5 — (b) answered with a number, and it favours SCMD: on a permutation-invariant task the learned absolute table is the *worst* option and no encoding is the best

`ruoss2023randomized` Table 4 (encoder-only **bidirectional** transformer, 5 blocks, 8 heads,
`d = 64`, **249,026 params**, 10 seeds × 3 LRs), `CYCLE NAVIGATION`†, a task the paper's own caption
marks "permutation-invariant … can be solved without positional information", random = 20%:

| None | ALiBi | sin/cos | RoPE | Relative | **Learned** |
|---|---|---|---|---|---|
| **33.9 ± 10.5** | 31.1 ± 3.8 | 23.8 ± 1.4 | 22.3 ± 0.9 | 21.7 ± 0.8 | **21.0 ± 1.2** |

**12.9 points between no encoding and a learned absolute table, in the direction SCMD's design
predicts.** The honest qualification is in the note: these are out-of-distribution lengths, and
`BUCKET SORT`† points the other way because its *output* is ordered. The narrow defensible claim —
which is the one SCMD needs — is that along a dimension invariant on both the input and the output
side, positions are a liability rather than a neutral extra. **SCMD's slot index is such a dimension;
its within-slot token index is not.**

The same paper supplies the **negative control §7.1 never had**: randomised positions must be kept
*sorted*, and "sorting the positions is crucial, as it increases the test accuracy by **15.7%** on
average". SCMD's per-example `BASE` shuffle has no order to preserve, which is exactly the ablated
configuration — so the whitepaper's claim that the pointer head cannot learn a slot-position prior is
now measured rather than asserted.

`lu2022fantastically` prices the counterfactual: an arbitrary ordering of four i.i.d. demonstrations
swings SST-2 accuracy from over 85% to ~50%, against "less than 1% standard deviation" for
supervised fine-tuning seeds, and the variance does not shrink with more items ("can even
increase"). **The objection that these models were never *trained* for order-robustness is real and
recorded** — what structure buys over augmentation is a guarantee (zero variance across `64!`
orderings) rather than a rate, which matters specifically because R4 is a single pass@1 comparison
whose power depends on removing variance components (`miller2024errorbars`, `card2020power`).

### F6 — (d) answered: the position half of lost-in-the-middle is not instantiated, and there are two residuals, one of them unmeasured and cheap to instrument

`hsieh2024foundinmiddle` §3.1 models observable attention as **`rel(x_doc) + bias(k) + ε`**,
validated at 0.76 Spearman correlation and 83%/72% condition validity, and its `bias(k)` is a
function of position *alone*. **SCMD has no `k` for `bias` to be a function of** — every slot is
embedded by the same encoder with the same positional table and the slot index enters nothing. The
term is not averaged away; it is not instantiated. §5.1 should make that claim in this stronger form.

`wu2025positionbias` (ICML 2025) supplies the mechanism and a second, independent removal: position
bias is produced by **causal masking** and **relative positional encodings**, neither of which SCMD's
encoder has, and lost-in-the-middle additionally requires an **end-biased training distribution** —
"the 'lost-in-the-middle' phenomenon only emerges when the training sequences are biased toward both
the beginning and the end". SCMD's per-example shuffle makes the gold slot index uniform by
construction, so the data half is removed too.

**Two residuals survive, and the second is the actionable one:**

1. **Within-slot position.** Each slot carries its own learned `0..79` table, so a head/tail bias
   *inside* a slot is possible. `wu2025positionbias` covers causal masks and relative PEs, not
   bidirectional absolute tables — **no theory covers this case**.
2. **The `<pad>` tail, and nothing in the library measures it.** ~2,600 of the 5,248 encoder
   positions are `<pad>` (F2), and the decoder cross-attends over all of them.
   `hsieh2024foundinmiddle` estimates `bias(k)` using a **dummy document** precisely because a
   content-free span still absorbs attention mass — the same phenomenon `gu2025attentionsink` (G.1)
   studies. **What a masked-diffusion decoder does with a half-empty memory is unmeasured anywhere.**
   **Cheap P4 instrumentation: log per-layer cross-attention mass on `<pad>` versus content
   positions.** If it is large, the fix is varlen (which deletes the positions) and F2's throughput
   argument becomes a quality argument as well.

`levy2024sametask` bounds what invariance cannot buy: with position neutralised (the answer is
everywhere) *and* distraction neutralised (the padding is duplicated relevant text), accuracy still
falls with length — 0.92 → 0.68 from 250 to 3,000 tokens. **`K` is not free even in the ideal case.**
The transfer is weak (≥7B prompted causal models) and the note says so.

### F7 — `K = 64` has no support in the literature in SCMD's configuration, and the nearest data point is uncomfortable

`ratner2023pcw` is the **only published system that gives every parallel item the same position
vectors** — SCMD's encoder exactly — and reports "diminishing returns around B in the range of **5 to
7**" against SCMD's 64. Three discounts, in descending strength, all in the note: (i) PCW is the
untrained condition, which `wang2025blockattention` prices at −16.2 points and the paper itself flags
("the model was not trained to have two tokens in the same position attend to each other");
(ii) PCW's windows *shrink* as `B` grows because the base context is fixed, while SCMD's slots stay
at `Lp = 80`; (iii) ICL saturates in `B` for reasons unrelated to parallelism.

`jin2025longcontextrag` (ICLR 2025) adds the shape: with a **strong** retriever the curve is an
inverted U driven by hard negatives; with **BM25** it is "a continuous increase or a slight
decrease". SCMD's `retrieval_hard` tier is BM25, and its gold set is *guaranteed present* by the
sufficiency invariant rather than retrieved — so SCMD sits in the benign arm, but pays the pure-
negative cost the paper isolates in §3.3.

**`K = 64` with shared positions is unmeasured territory. §9's `K` ablation is the project's own
answer, and the literature will not supply it.**

### F8 — GAP-M2-002's recall@10 / mean-rank disagreement is plausibly a feature, and there is now external evidence

`jin2025longcontextrag` Figure 1: the e5 retriever has **Recall@40 = 0.90** against BM25's **0.73**
and produces the *sharper* end-to-end decline, "revealing that precision alone is an inadequate
measure of retrieval quality in this context, when the end-to-end performance is considered."

GAP-M2-002 selected `k1 = 20` on mean-rank-of-true-deps while recall@10 peaked at `k1 = 3.0` (0.2609,
falling to 0.2356 at the selected setting) [m], and stayed report-only rather than re-deciding on the
metric that disagreed. **This paper says the head of a strong ranking is exactly where hard negatives
concentrate**, so a tier tuned to maximise head recall is a tier tuned to maximise hard-negative
density. The gap's stated protocol — re-decide at S16 against verified pass@1 — is corroborated
rather than merely defensible. `qu2021rocketqa`'s false-negative point (already in Tier E) and this
are the same mechanism seen from the two sides.

### F9 — an `Lp` policy question P4 must state in one line

`ding2024truncations` (ICML 2024): document truncation in training data "reduces the amount of
context within each segment, causing next-token prediction to be potentially ungrounded to its
context", and eliminating it "reduces closed-domain hallucination effectively by up to **58.3%**".
It also records that "Data grouping strategies that preserve the entirety of individual samples have
been widely adopted for encoder-only and encoder-decoder models" — SCMD's architecture is in the
class that historically avoided this.

**The repo does not currently state, in one findable place, whether an over-`Lp` premise is
truncated into its slot or excluded with its citing block.** The two differ sharply here: an excluded
premise costs corpus size (the 65-premise / GAP-M2-001 policy, already understood), while a truncated
one puts a **syntactically incomplete Lean type** in a slot the model must select over — ~5.6% of
distinct premises, 3.3% citation-weighted [m]. **Action: record the policy; if it is truncation,
either switch to exclusion or add an `is_truncated` flag excluded from the pointer-label universe.**
This is the same species as GAP-M2-012 — a builder behaviour the documents do not state.

### F10 — a Deep Sets correction that does not bind today and bounds tomorrow

`wagstaff2019limitations` (ICML 2019) corrects `zaheer2017deepsets`' central theorem: "Practical
universal function representation for set inputs can only be achieved with a latent dimension at
least the size of the maximum number of input elements."

- **It does not bind SCMD as specified.** The decoder cross-attends over all `K × Lp` positions;
  nothing is pooled into a fixed-dimensional latent, so there is no bottleneck for Theorem 4.1 to
  constrain. **§5.1's Deep Sets citation is doing *symmetry* work, not *capacity* work**, and the
  distinction is worth one clause in the whitepaper since the theorem being cited is the one
  corrected here.
- **It bounds every compression option §5.2 holds open**, at `K` rather than at `Lp`: a
  Perceiver-style latent array (`jaegle2022perceiverio`) pooling 64 premises needs **`L ≥ 64`**
  latents for a universal-representation guarantee, and the requirement scales linearly with `K`.
  `hofstatter2023fidlight`'s first-`k`-vectors compression is *within* a slot and is unaffected —
  so the cheap direction to compress is `Lp` and the expensive one is `K`, which is the opposite of
  where the tokens went when `Lp` moved 32 → 80.
  Empirically the paper's critical points sit *below* `M` (§4.2), so a smaller bottleneck is not
  ruled out by measurement — only by the worst-case guarantee.

---

## Searched and rejected

- **`wang2021posbert` — "On Position Embeddings in BERT" (ICLR 2021, Wang et al.)** — the single best
  answer to question (a): 13 positional-encoding variants compared in a *bidirectional* MLM
  pre-training setup. **No arXiv version exists** (checked via the arXiv API) and OpenReview refuses
  scripted download — both `openreview.net/pdf?id=onxoVA9FxMw` and the `attachment` endpoint return
  an HTML shell to `curl` under three user agents. **Not added rather than quoted from a paraphrase**,
  per the G-1 lesson. Worth a manual browser fetch: it is the one real hole left in this lane.
- **`likhomanenko2021cape` — CAPE (NeurIPS 2021, 2106.03143)** — fetched, title-verified, read, then
  dropped and the PDF deleted to avoid an orphan (`test_every_archived_pdf_is_claimed_by_a_bib_entry`).
  Its mechanism (random global shift / local jitter / global scaling of absolute positions) overlaps
  `ruoss2023randomized`; its measurements are ASR and MT; and its headline benefit is length
  robustness, a declared SCMD non-goal.
- **`vaswani2017attention`** — the sinusoidal-PE origin is two paragraphs and is transitively covered
  by `shaw2018relative` (which ablates against it) and `su2024roformer`. Not worth an entry.
- **Position interpolation / YaRN / LongRoPE / NTK-scaling family** — all serve length extrapolation.
  SCMD's geometry is fixed at build time and never evaluated at an unseen length.
- **`pouransari2024datasetdecomposition` (2405.13226)** — variable-sequence-length curriculum;
  overlaps `zhao2024seqcomposition` on the cross-contamination mechanism and adds a curriculum
  SCMD's fixed geometry cannot use.
- **"Attention Basin" (2508.05128), "Lost in the Middle at Birth" (2603.10123), "Position Bias
  Correction is Insufficient for One-Pass Attention Sorting" (2606.27793)** — surfaced in search,
  not fetched. `wu2025positionbias` is the peer-reviewed treatment of the same mechanism and was
  preferred; these are candidates for a later pass if the `<pad>`-sink residual (F6) turns out to
  matter.
- **Set-Based Prompting (2406.06581)** — position-invariant sub-sequences imposed on off-the-shelf
  LLMs; `ratner2023pcw` covers the construction with a real evaluation.
- **`press2022alibi`, `kazemnejad2023nope`, `ke2021tupe`, `haviv2022nopos`, `sinha2022curiousape`,
  `wang2025blockattention`, `wang2025pine`, `liu2024lostinmiddle`, `izacard2021fid`,
  `hsia2025ragged`, `cuconasu2024powerofnoise`** — existing G.2 entries, cross-referenced from the
  new notes rather than duplicated.

## Handoffs

- **ModernBERT (2412.13663)** — the PDF appeared in `references/pdf/` at 03:00 today, fetched by a
  concurrent sibling and not yet noted. It is a bidirectional encoder (agent A's architecture lane),
  **but its unpadding + sequence-packing story and its alternating local/global attention are
  squarely G.2's question (c)**. Not written here to avoid a key collision. **If agent A's note does
  not cover the unpadding half, it belongs in G.2 on the next pass** — it would be the only
  from-scratch bidirectional encoder in the library that ships un-padded training.
- **`gu2025attentionsink` (already G.1, agent A)** — F6's second residual (does a masked-diffusion
  decoder's cross-attention sink into the ~2,600 `<pad>` positions?) is the concrete question that
  entry could speak to. Flagged as a cross-reference, not a request for a note.
- **`lasri2022wordorder` (already G.2)** — the mask-rate × positional-information interaction it
  measures belongs partly to agent C's objective lane; SCMD samples `t ~ U(0,1)`, so the high-mask
  regime where word order matters most is sampled every step. No new entry, but C should know the
  existing one is there.
- **Nothing found in this pass belongs to agent D** (optimiser / LR / batch / numerics).

## Merge notes for whoever integrates

1. **`.githooks/large-allowlist`** — `test_the_allowlist_comment_states_the_pdf_count_it_actually_covers`
   asserts the stated PDF count and size against the directory. The comment currently reads
   "126 PDFs, ~357 MB"; **this pass adds 17 PDFs / 29.0 MB**, and three siblings are adding more in
   the same tree. Update the count **once, after all four merges**, from the filesystem.
2. **Four indexes must move together** — `scmd.bib`, `references/INDEX.md` (Tier G.2 table),
   `CLAUDE.md` (Tier G.2 index), `whitepaper.md` Appendix B. Rows for all four are above.
   `test_refs_library.py` asserts the key sets are equal.
3. **`references/DISCREPANCIES.md`** — nothing to add. No quote in this pass required correction or
   withdrawal; the 144 checked fragments passed on the first verification run for 15 of 17 notes,
   and the two failures were both my own `×` → `x` transcription in `dao2022flashattention`, fixed
   before the note was final.
4. `references/INDEX.md`'s Tier G header sentence states "80 entries" / "822 block-quote fragments
   across 81 notes"; both need re-deriving after the four passes merge.
5. The verification replica used here is at `/tmp/g2/verify.py` — not committed, and not needed once
   the bib entries land, at which point `tests/unit/test_refs_quotes.py` covers these notes natively.

# Tier G.4 second pass — pretraining design (optimiser, schedule, batch, numerics, EMA, repetition, run hygiene)

**16 new entries, 2026-08-03.** All 16 PDFs fetched and title-page-verified; **157 quote fragments
checked against the archived PDFs with `test_refs_quotes.py`'s own normaliser, 0 unreproducible**
(the check script mirrors the test's `_verbatim_fragments` / `_found_in_pdf` exactly, including the
`-raw` fallback pass).

**Merge surfaces this pass touches that I did NOT edit** (three siblings are writing in the same
tree): `references/INDEX.md`, `references/scmd.bib`, `CLAUDE.md`, `whitepaper.md`,
`references/DISCREPANCIES.md`, `tests/`. **One extra item for the merger:**
`.githooks/large-allowlist` carries a comment stating the PDF count, and
`test_the_allowlist_comment_states_the_pdf_count_it_actually_covers` asserts it — **+16 PDFs from
this pass, 37.0 MB** (the directory stood at 191 PDFs when this file was written, with three
siblings still adding). I removed one PDF I fetched and rejected (`2408.09621`) so the directory has
no orphan; `2107.02027.pdf` was already present, fetched by a sibling three minutes before my own
downloads, and I left it untouched.

---

## Bib entries

```bibtex
@inproceedings{loshchilov2019adamw,
  title        = {Decoupled Weight Decay Regularization},
  author       = {Ilya Loshchilov and Frank Hutter},
  booktitle    = {ICLR 2019 (University of Freiburg)},
  year         = {2019},
  eprint       = {1711.05101},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1711.05101}
}

@inproceedings{marek2025smallbatch,
  title        = {Small Batch Size Training for Language Models: When Vanilla SGD Works, and Why Gradient Accumulation Is Wasteful},
  author       = {Martin Marek and Sanae Lotfi and Aditya Somasundaram and Andrew Gordon Wilson and Micah Goldblum},
  booktitle    = {NeurIPS 2025 (New York University · Columbia University)},
  year         = {2025},
  eprint       = {2507.07101},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2507.07101}
}

@inproceedings{ma2021warmup,
  title        = {On the Adequacy of Untuned Warmup for Adaptive Optimization},
  author       = {Jerry Ma and Denis Yarats},
  booktitle    = {AAAI 2021 (University of Chicago · New York University · Facebook AI Research)},
  year         = {2021},
  eprint       = {1910.04209},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1910.04209}
}

@inproceedings{busbridge2023scaleema,
  title        = {How to Scale Your EMA},
  author       = {Dan Busbridge and Jason Ramapuram and Pierre Ablin and Tatiana Likhomanenko and Eeshan Gunesh Dhekane and Xavier Suau and Russ Webb},
  booktitle    = {NeurIPS 2023 (Apple)},
  year         = {2023},
  eprint       = {2307.13813},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2307.13813}
}

@article{moralesbrotons2024ema,
  title        = {Exponential Moving Average of Weights in Deep Learning: Dynamics and Benefits},
  author       = {Daniel Morales-Brotons and Thijs Vogels and Hadrien Hendrikx},
  journal      = {Transactions on Machine Learning Research (EPFL · Inria Grenoble)},
  year         = {2024},
  eprint       = {2411.18704},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2411.18704}
}

@inproceedings{micikevicius2018mixed,
  title        = {Mixed Precision Training},
  author       = {Paulius Micikevicius and Sharan Narang and Jonah Alben and Gregory Diamos and Erich Elsen and David Garcia and Boris Ginsburg and Michael Houston and Oleksii Kuchaiev and Ganesh Venkatesh and Hao Wu},
  booktitle    = {ICLR 2018 (NVIDIA · Baidu Research)},
  year         = {2018},
  eprint       = {1710.03740},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1710.03740}
}

@article{zamirai2021bfloat16,
  title        = {Revisiting BFloat16 Training},
  author       = {Pedram Zamirai and Jian Zhang and Christopher R. Aberger and Christopher De Sa},
  journal      = {arXiv preprint arXiv:2010.06192},
  year         = {2021},
  eprint       = {2010.06192},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2010.06192}
}

@article{kumar2024precision,
  title        = {Scaling Laws for Precision},
  author       = {Tanishq Kumar and Zachary Ankner and Benjamin F. Spector and Blake Bordelon and Niklas Muennighoff and Mansheej Paul and Cengiz Pehlevan and Christopher Ré and Aditi Raghunathan},
  journal      = {arXiv preprint arXiv:2411.04330},
  year         = {2024},
  eprint       = {2411.04330},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2411.04330}
}

@article{chen2026augmentation,
  title        = {Demystifying Training-Time Augmentation for Data-Constrained Language Model Pretraining},
  author       = {Michael K. Chen and Xikun Zhang and Fan Bai and Zhengding Hu and Zhen Wang},
  journal      = {arXiv preprint arXiv:2606.16246},
  year         = {2026},
  eprint       = {2606.16246},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2606.16246}
}

@article{hernandez2022repeated,
  title        = {Scaling Laws and Interpretability of Learning from Repeated Data},
  author       = {Danny Hernandez and Tom Brown and Tom Conerly and Nova DasSarma and Dawn Drain and Sheer El-Showk and Nelson Elhage and Zac Hatfield-Dodds and Tom Henighan and Tristan Hume and Scott Johnston and Ben Mann and Chris Olah and Catherine Olsson and Dario Amodei and Nicholas Joseph and Jared Kaplan and Sam McCandlish},
  journal      = {arXiv preprint arXiv:2205.10487},
  year         = {2022},
  eprint       = {2205.10487},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2205.10487}
}

@inproceedings{sellam2022multiberts,
  title        = {The MultiBERTs: BERT Reproductions for Robustness Analysis},
  author       = {Thibault Sellam and Steve Yadlowsky and Ian Tenney and Jason Wei and Naomi Saphra and Alexander D'Amour and Tal Linzen and Jasmijn Bastings and Iulia Turc and Jacob Eisenstein and Dipanjan Das and Ellie Pavlick},
  booktitle    = {ICLR 2022 (Google Research)},
  year         = {2022},
  eprint       = {2106.16163},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2106.16163}
}

@article{picard2021seed,
  title        = {torch.manual\_seed(3407) is all you need: On the influence of random seeds in deep learning architectures for computer vision},
  author       = {David Picard},
  journal      = {arXiv preprint arXiv:2109.08203},
  year         = {2021},
  eprint       = {2109.08203},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2109.08203}
}

@article{gupta2023rewarm,
  title        = {Continual Pre-Training of Large Language Models: How to (re)warm your model?},
  author       = {Kshitij Gupta and Benjamin Thérien and Adam Ibrahim and Mats L. Richter and Quentin Anthony and Eugene Belilovsky and Irina Rish and Timothée Lesort},
  journal      = {arXiv preprint arXiv:2308.04014},
  year         = {2023},
  eprint       = {2308.04014},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2308.04014}
}

@article{ibrahim2024continual,
  title        = {Simple and Scalable Strategies to Continually Pre-train Large Language Models},
  author       = {Adam Ibrahim and Benjamin Thérien and Kshitij Gupta and Mats L. Richter and Quentin Anthony and Timothée Lesort and Eugene Belilovsky and Irina Rish},
  journal      = {Transactions on Machine Learning Research (Mila · Université de Montréal · Concordia · EleutherAI)},
  year         = {2024},
  eprint       = {2403.08763},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2403.08763}
}

@article{liu2025muon,
  title        = {Muon is Scalable for LLM Training},
  author       = {Jingyuan Liu and Jianlin Su and Xingcheng Yao and Zhejun Jiang and Guokun Lai and Yulun Du and Yidao Qin and Weixin Xu and Enzhe Lu and Junjie Yan and Yanru Chen and Huabin Zheng and Yibo Liu and Shaowei Liu and Bohong Yin and Weiran He and Han Zhu and Yuzhi Wang and Jianzhou Wang and Mengnan Dong and Zheng Zhang and Yongsheng Kang and Hao Zhang and Xinran Xu and Yutao Zhang and Yuxin Wu and Xinyu Zhou and Zhilin Yang},
  journal      = {arXiv preprint arXiv:2502.16982},
  year         = {2025},
  eprint       = {2502.16982},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2502.16982}
}

@article{choi2019comparisons,
  title        = {On Empirical Comparisons of Optimizers for Deep Learning},
  author       = {Dami Choi and Christopher J. Shallue and Zachary Nado and Jaehoon Lee and Chris J. Maddison and George E. Dahl},
  journal      = {arXiv preprint arXiv:1910.05446},
  year         = {2019},
  eprint       = {1910.05446},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1910.05446}
}
```

---

## INDEX rows

Append to `### Tier G.4 — Pretraining design` (columns: key · paper · venue · substantiates · pdf).

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `busbridge2023scaleema` | How to Scale Your EMA | NeurIPS 2023 (Apple) · 2307.13813 | whitepaper §8.1 EMA 0.999 — the only stated decay↔batch rule (ρ̂ = ρ^κ); at SCMD's 64-example batch a large-batch 0.999 becomes 0.99994, a 16x longer horizon | [pdf](pdf/2307.13813.pdf) |
| `chen2026augmentation` | Demystifying Training-Time Augmentation for Data-Constrained Language Model Pretraining | arXiv preprint (UC San Diego · RMIT · Bloomberg AI), Jun 2026 · 2606.16246 | whitepaper §8.1 and §2.3/C2 — the closest published run to SCMD's regime: 150M parameters, 75M tokens, 100 epochs on a fixed corpus, WSD schedule, 100 warmup steps, wd 0.033 | [pdf](pdf/2606.16246.pdf) |
| `choi2019comparisons` | On Empirical Comparisons of Optimizers for Deep Learning | arXiv preprint (Google Brain · Vector Institute · DeepMind), 2019 · 1910.05446 | R4's matched-baseline methodology — optimizer/recipe comparisons are dominated by the tuning protocol and flip when the search space moves; also §8.1's unexamined eps 1e-8 | [pdf](pdf/1910.05446.pdf) |
| `gupta2023rewarm` | Continual Pre-Training of Large Language Models: How to (re)warm your model? | arXiv preprint (Mila · Université de Montréal · Concordia · EleutherAI), 2023 · 2308.04014 | whitepaper §8.1 warmup and P5's bitwise resume — its §4.4 re-warms with the data held fixed, isolating the loss transient as an optimizer-state effect | [pdf](pdf/2308.04014.pdf) |
| `hernandez2022repeated` | Scaling Laws and Interpretability of Learning from Repeated Data | arXiv preprint (Anthropic), 2022 · 2205.10487 | whitepaper §2.3/C2 — the shape of the repetition penalty (double descent, worst in the middle) and the free diagnostic for it; R1, since the damage lands hardest on copying | [pdf](pdf/2205.10487.pdf) |
| `ibrahim2024continual` | Simple and Scalable Strategies to Continually Pre-train Large Language Models | TMLR (06/2024) · 2403.08763 | whitepaper §8.1 LR schedule — the only cosine-vs-constant-then-anneal comparison from random init on one dataset (405M/300B, matched final loss), and the argument that a cosine commits to a step count | [pdf](pdf/2403.08763.pdf) |
| `kumar2024precision` | Scaling Laws for Precision | arXiv preprint (Harvard · Stanford · MIT · Databricks · CMU), v2 2024 · 2411.04330 | whitepaper §8.1 bf16 autocast — 465 pretraining runs up to 1.7B use BF16 as the infinite-precision reference with no real difference from FP32; and the reason not to chase sub-bf16 | [pdf](pdf/2411.04330.pdf) |
| `liu2025muon` | Muon is Scalable for LLM Training | arXiv preprint (Moonshot AI · UCLA), 2025 · 2502.16982 | whitepaper §8.1 optimiser — the primary source for the strongest AdamW competitor, its two required fixes, and the AdamW/Muon parameter split that falls across SCMD's tied vocab + pointer head | [pdf](pdf/2502.16982.pdf) |
| `loshchilov2019adamw` | Decoupled Weight Decay Regularization | ICLR 2019 (University of Freiburg) · 1711.05101 | whitepaper §8.1 wd 0.1 — AdamW itself, and the only scaling rule in the literature whose weight-decay normalisation carries the epoch count T, which is the axis SCMD is extreme on | [pdf](pdf/1711.05101.pdf) |
| `ma2021warmup` | On the Adequacy of Untuned Warmup for Adaptive Optimization | AAAI 2021 (University of Chicago · NYU · FAIR) · 1910.04209 | whitepaper §8.1 warmup 2,000 steps — the closed-form default, linear warmup over 2/(1-beta2) iterations, which is 40 steps at SCMD's beta2 = 0.95 | [pdf](pdf/1910.04209.pdf) |
| `marek2025smallbatch` | Small Batch Size Training for Language Models: When Vanilla SGD Works, and Why Gradient Accumulation Is Wasteful | NeurIPS 2025 (New York University · Columbia University) · 2507.07101 | whitepaper §8.1 effective batch 64 and beta = (0.9, 0.95) — recommends against gradient accumulation on a single device, and gives the token-half-life rule that prices SCMD's inherited beta2 | [pdf](pdf/2507.07101.pdf) |
| `micikevicius2018mixed` | Mixed Precision Training | ICLR 2018 (NVIDIA · Baidu Research) · 1710.03740 | whitepaper §8.1 fp32 master weights — the origin, and the mantissa argument that says how much of SCMD's cosine tail the master copy is rescuing | [pdf](pdf/1710.03740.pdf) |
| `moralesbrotons2024ema` | Exponential Moving Average of Weights in Deep Learning: Dynamics and Benefits | TMLR (04/2024) · 2411.18704 | whitepaper §8.1 EMA 0.999 evaluated instead of the raw weights — the only study of the EMA alone, and the only measurement of its interaction with the LR schedule | [pdf](pdf/2411.18704.pdf) |
| `picard2021seed` | torch.manual_seed(3407) is all you need | arXiv preprint (LIGM, École des Ponts), v2 2023 · 2109.08203 | R4's single-seed comparison — a 10,000-seed scan showing a 1.82-point max-min spread against a 0.23-point standard deviation, i.e. a range several sigma wide | [pdf](pdf/2109.08203.pdf) |
| `sellam2022multiberts` | The MultiBERTs: BERT Reproductions for Robustness Analysis | ICLR 2022 (Google Research) · 2106.16163 | R4 — 25 pretraining seeds of a 110M bidirectional masked LM, plus the Multi-Bootstrap, which is the missing variance source in SCMD's McNemar plan | [pdf](pdf/2106.16163.pdf) |
| `zamirai2021bfloat16` | Revisiting BFloat16 Training | arXiv preprint (Michigan · SambaNova · Cornell), v2 2021 · 2010.06192 | whitepaper §8.1 bf16 autocast with fp32 master weights — isolates the whole 16-bit penalty in the weight update, and shows the error floor grows as the step size shrinks | [pdf](pdf/2010.06192.pdf) |

---

## CLAUDE.md rows

Append to **Tier G.4 — Pretraining design**.

| key | paper | substantiates | local |
|---|---|---|---|
| `busbridge2023scaleema` | How to Scale Your EMA | whitepaper §8.1 EMA 0.999 — the decay↔batch scaling rule; SCMD's batch-64 horizon is ~0.35 of one epoch | [notes](references/notes/busbridge2023scaleema.md) · [pdf](references/pdf/2307.13813.pdf) |
| `chen2026augmentation` | Training-Time Augmentation for Data-Constrained Pretraining | whitepaper §8.1 / §2.3 / C2 — 150M, 75M tokens, 100 epochs on a fixed corpus: the closest published run to SCMD's, and the AR baseline bottoms out at epoch 16 | [notes](references/notes/chen2026augmentation.md) · [pdf](references/pdf/2606.16246.pdf) |
| `choi2019comparisons` | On Empirical Comparisons of Optimizers | R4's matched baseline — rankings are dominated by the tuning protocol; §8.1's eps 1e-8 needs defending, not assuming | [notes](references/notes/choi2019comparisons.md) · [pdf](references/pdf/1910.05446.pdf) |
| `gupta2023rewarm` | How to (re)warm your model? | whitepaper §8.1 warmup and P5's bitwise resume — re-warming costs loss even with zero distribution shift | [notes](references/notes/gupta2023rewarm.md) · [pdf](references/pdf/2308.04014.pdf) |
| `hernandez2022repeated` | Scaling Laws and Interpretability of Learning from Repeated Data | whitepaper §2.3 / C2 / R1 — repetition damage is a double descent with a peak in the middle, and it hits copying 3x harder than loss | [notes](references/notes/hernandez2022repeated.md) · [pdf](references/pdf/2205.10487.pdf) |
| `ibrahim2024continual` | Simple and Scalable Strategies to Continually Pre-train LLMs | whitepaper §8.1 LR schedule — cosine ties constant-then-anneal on final loss but commits to a step count; the other does not | [notes](references/notes/ibrahim2024continual.md) · [pdf](references/pdf/2403.08763.pdf) |
| `kumar2024precision` | Scaling Laws for Precision | whitepaper §8.1 bf16 — BF16 serves as the infinite-precision reference across 465 runs; and the floor below which precision stops paying | [notes](references/notes/kumar2024precision.md) · [pdf](references/pdf/2411.04330.pdf) |
| `liu2025muon` | Muon is Scalable for LLM Training | whitepaper §8.1 optimiser; §5.3 / R9 — Muon covers matrices, AdamW covers embeddings and the LM head, and SCMD's output layer straddles the boundary | [notes](references/notes/liu2025muon.md) · [pdf](references/pdf/2502.16982.pdf) |
| `loshchilov2019adamw` | Decoupled Weight Decay Regularization | whitepaper §8.1 wd 0.1 — AdamW's origin, and the only weight-decay normalisation carrying the epoch count | [notes](references/notes/loshchilov2019adamw.md) · [pdf](references/pdf/1711.05101.pdf) |
| `ma2021warmup` | On the Adequacy of Untuned Warmup | whitepaper §8.1 warmup 2,000 steps — the rule is 2/(1-beta2), i.e. 40 steps at SCMD's beta2 | [notes](references/notes/ma2021warmup.md) · [pdf](references/pdf/1910.04209.pdf) |
| `marek2025smallbatch` | Small Batch Size Training for Language Models | whitepaper §8.1 effective batch 64 and beta2 — against gradient accumulation on one device; hold the second-moment half-life fixed in tokens | [notes](references/notes/marek2025smallbatch.md) · [pdf](references/pdf/2507.07101.pdf) |
| `micikevicius2018mixed` | Mixed Precision Training | whitepaper §8.1 fp32 master weights — the origin, and the swamping threshold that makes the master copy load-bearing in the cosine tail | [notes](references/notes/micikevicius2018mixed.md) · [pdf](references/pdf/1710.03740.pdf) |
| `moralesbrotons2024ema` | EMA of Weights: Dynamics and Benefits | whitepaper §8.1 EMA-evaluated — an EMA needs less LR decay, and the best EMA checkpoint is not the last one | [notes](references/notes/moralesbrotons2024ema.md) · [pdf](references/pdf/2411.18704.pdf) |
| `picard2021seed` | torch.manual_seed(3407) is all you need | R4 — the max-min seed spread is several sigma wide, so a one-run-per-arm difference may be a seed | [notes](references/notes/picard2021seed.md) · [pdf](references/pdf/2109.08203.pdf) |
| `sellam2022multiberts` | The MultiBERTs | R4 — 25 pretraining seeds at 110M on a masked objective, plus the Multi-Bootstrap for pretraining-seed variance | [notes](references/notes/sellam2022multiberts.md) · [pdf](references/pdf/2106.16163.pdf) |
| `zamirai2021bfloat16` | Revisiting BFloat16 Training | whitepaper §8.1 bf16 + fp32 masters — the 16-bit penalty is entirely in the weight update, and it worsens as the LR decays | [notes](references/notes/zamirai2021bfloat16.md) · [pdf](references/pdf/2010.06192.pdf) |

---

## Findings

Ordered by what they would change. Every number marked **[d]** is derived here from a source's
stated rule plus SCMD's own spec; nothing marked **[m]** is claimed.

### 1. `warmup 2,000` and `β2 = 0.95` are internally inconsistent by 50×, and two independent rules agree on the fix

`ma2021warmup`'s untuned default is **linear warmup over `2/(1−β2)` iterations**. At SCMD's
`β2 = 0.95` that is **40 steps**, not 2,000. 2,000 is the value the rule returns at **`β2 = 0.999`**
— which is exactly what `chen2026augmentation` uses at 150M on 100 epochs of a fixed corpus.

Independently, `marek2025smallbatch` says to hold Adam's second-moment **half-life fixed in tokens**.
SCMD's step is 64 × Ly 384 = **24,576 decoder positions** (≈12,288 supervised, since
`E[t] ≈ 0.5`). At `β2 = 0.95` the half-life is `13.5 steps × 24,576 = 0.33M tokens`, against
**7.09M** for the GPT-3/nanoGPT recipe the 0.95 was copied from (512 × 1024 = 524,288 tokens/step)
— **a 21× shorter second-moment memory, and 43× on supervised positions**. Restoring it gives
**`β2 ≈ 0.9976`–`0.9988` [d]**, and `2/(1−β2)` at those values is **833–1,665 steps**, i.e.
essentially SCMD's 2,000.

**Two rules derived from different arguments, applied to two different spec lines, converge on
raising `β2` to ≈0.998 and keeping warmup where it is.** The alternative — keep `β2 = 0.95` and cut
warmup to ~100 steps — is also coherent and is what the closest-regime run in the literature does.
What is *not* coherent is the current pair. This is a P4 decision costing one line.
Caveat: the reference half-life is anchor-dependent (`chen2026augmentation`'s `β2 = 0.999` at 1.05M
tokens/step implies **727M** tokens), so the direction is far more robust than the value.

### 2. `wd 0.1` is right at pilot and half-strength at main, and there is a closed form that says so

`loshchilov2019adamw` App. B.1: `λ = λ_norm · sqrt(b/(B·T))`, with `T` the **epoch count** — the
only rule in the library with `T` in it, and SCMD is at `T = 100`. The unit trap is that PyTorch's
AdamW decays by `lr · wd`, while the paper's `λ` is *not* multiplied by the base LR, so the paper's
`λ` = `peak_lr × wd_torch`. With `b = 64`, `B ≈ 182,300` (train split implied by 284,800 steps / 100
epochs / 64), `T = 100`:

| tier | peak LR | `wd` | paper's `λ` | `λ_norm` **[d]** |
|---|---|---|---|---|
| pilot-40M | 6e-4 | 0.1 | 6.0e-5 | **0.0320** |
| main-150M | 3e-4 | 0.1 | 3.0e-5 | **0.0160** |

The paper's measured optima, across two datasets and both SGDW and AdamW, were
**`λ_norm` ∈ {0.025, 0.05}**. **Pilot lands in the band; main is 2× below it purely because its
peak LR halves and `wd` does not.** Holding `λ_norm` fixed across tiers needs **`wd = 0.2` at
main-150M**. Whether to hold it fixed is a judgement — but the pilot→main step currently changes
the regularisation strength by accident, and the pilot is the tier R4 fires on.

Second-order but real: a `wd 0.1` inherited from a single-epoch recipe has `T = 1`; at `T = 100`
the same `λ` is `sqrt(100) = 10×` stronger in normalised terms. That is not obviously wrong — this
is the data-constrained regime where `xu2026dataconstrained` and `gao2025whatmakes` (both held) say
*more* regularisation is what the AR arm needs — but it means `wd 0.1` is not a neutral inheritance.

### 3. The fp32 master weights are rescuing most of the run, not a rounding digit

Two sources agree from different arguments. `micikevicius2018mixed`: an update swamps on the add
when the weight:update ratio exceeds `2^(mantissa+1)`; FP16's 10 mantissa bits give 2048, **bf16's 7
give 256–512**, so bf16 is 4–8× *more* prone to this than FP16 (it trades mantissa for range).
`zamirai2021bfloat16` reaches the same place from a convergence bound whose floor **grows as the
step size shrinks** — *"the opposite of the usual effect of diminishing the step size"*.

Estimated for SCMD **[d]**, with `|w| ≈ 1/√768 = 0.036` and Adam update RMS `≈0.3` (from
`liu2025muon`'s "usually around 0.2 to 0.4"): swamping begins around **`lr ≲ 2.3e-4`**, which the
cosine crosses roughly two-thirds of the way through pilot and ~80% of the way through main.
**Without fp32 masters, most of SCMD's LR decay would produce no weight change at all — silently, with
no NaN, no spike and no gradient-norm signal.** SCMD already has them; this is a spec line that is
now defended rather than assumed, and a standing reason never to trade them for VRAM.

Corollary, in the other direction: **the float64 EMA shadow is over-provisioned.** An EMA at
`ρ = 0.999` adds increments of relative size 1e-3; fp32's 6e-8 relative resolution clears the
swamping threshold by four orders of magnitude. float64 costs 2× the shadow (1.16 GB at main tier)
on a 24 GB card. It is a choice, not a necessity — and Kahan summation in fp32 buys the same
guarantee for half the memory (`zamirai2021bfloat16` §3.2).

`kumar2024precision` closes the other half: across **465 pretraining runs up to 1.7B** they use a
BF16 model as the "infinite-precision" reference, *"finding no real difference"* from FP32. **The
bf16 autocast costs nothing; the fp32 master copy is where the whole 16-bit question lives.**

### 4. The EMA horizon is shorter than one epoch, and SCMD's data distribution has an epoch period

`busbridge2023scaleema`'s rule is `ρ̂ = ρ^κ` for `B̂ = κB`. **`EMA 0.999` at SCMD's 64-example batch
averages over 1,000 steps ≈ 0.35 of one epoch** (2,848 steps/epoch); half-life 693 steps ≈ 0.24
epochs **[d]**. The *same* 0.999 quoted at batch 1024 transports to **0.99994 at batch 64**, a
~16,000-step horizon covering ~5.6 epochs.

This matters for SCMD in a way it does not for a single-pass run: **SCMD resamples distractors and
reshuffles per epoch, so the training distribution has a period of 2,848 steps, and an EMA whose
horizon is shorter than that period cannot average across it.** No source measures this.

`moralesbrotons2024ema` adds the interaction with the schedule: an EMA *"requires less learning rate
decay"*, and in their runs the EMA peaks at ~75% of training and then **deteriorates** as the cosine
decays further, because at `η → 0` the EMA converges onto the raw iterate and loses the implicit
regularisation it was providing. **If SCMD evaluates the EMA, "the last checkpoint" is not obviously
the right one to hand R4.** The cheap fix is theirs: keep M EMA shadows at different decays in one
run (M weight copies, negligible compute) and early-stop on EMA validation. A
`{0.999, 0.9995, 0.9999, 0.99995}` ladder in the pilot answers the horizon question once.
**Unanswered anywhere in the library: whether the EMA↔raw gap has the same sign on a generation
metric (verified pass@1) as on loss.** Both EMA sources measure classification accuracy or loss.

### 5. Question (a) — repetition — now has a run at SCMD's exact scale, and its baseline dies at epoch 16

`chen2026augmentation` is a **150M** model, **75M tokens**, **100 epochs**, one fixed corpus, AdamW,
`peak LR 6e-4`, `grad clip 1.0` — SCMD's regime with a different architecture. Findings that bind:

- The unaugmented AR baseline reaches **min loss 4.015 at epoch 16** and rises monotonically for the
  remaining 84. **"100 epochs" is not a budget an unregularised AR model can spend.**
- Input corruption buys later overfitting at the cost of the loss floor, monotonically: best
  individual (random-replace 15%) **3.841 @ ep 28**; best combination **3.805 @ ep 68**; heaviest
  corruption **4.003 @ ep 176**.
- Its stated reason for expecting diffusion to be different is C2's mechanism verbatim: *"each
  sequence is presented as many varied, stochastic views, so the model rarely solves the same
  prediction problem twice"* — and the authors declined to build the diffusion arm because they
  judged it impractical. **SCMD is the arm they did not build.**

**Testable prediction for R4 that falls straight out**: if C2 is right, the diffusion arm's
advantage should appear as *still improving at epoch 100*, not as a lower loss at epoch 16 — so
**both arms' full trajectories must be logged and plotted, not just their endpoints.** A comparison
of final numbers could easily miss the actual effect, or attribute it to the wrong cause.

`hernandez2022repeated` supplies the shape and one free instrument: the damage is a **double descent
with a peak in the middle** (few repeats safe, very many repeats safe), and *"the peak performance
hit coincides with where the train loss on the repeated data approaches zero"*. For SCMD, **train
loss IS the loss on repeated data**, so **train-loss→0 crossing while held-out loss turns up is a
supervisor condition P5 can add for free**. Its sharpest result for SCMD specifically: repetition
damages **copying 3× more than test loss** (and induction heads 32% vs 15% in effective-model-size
terms). **SCMD's pointer head is mechanically a copying head**, so if the damage concentrates the
same way, validation loss will understate it roughly 2×.

**Nothing tunes wd/dropout/LR for a diffusion arm under repetition.** `gao2025whatmakes` (held)
decomposes the advantage into token dropout / MLP dropout / weight decay at 120 epochs, and
`xu2026dataconstrained` (held) tunes the *AR* arm's regularisation. Neither produces a recipe. This
remains open.

### 6. Question (b) — the schedule — has no measurement in SCMD's cell, and one operational tiebreaker

The state of the evidence, honestly: `bergsma2025d2z` (held) argues linear-to-zero at ≥1B on
single-pass data; `hagele2024cooldown` and `hu2024minicpm` (held) argue WSD at similar scales;
`ibrahim2024continual` §7.3 is **the only cosine-vs-constant-then-anneal comparison from random
initialisation on one fixed dataset** — 405M on 300B tokens, *"all methods reach similar final
validation loss"*; and `chen2026augmentation` runs WSD at 150M/100 epochs **with no cosine arm**.
**Nobody has measured cosine vs WSD at ≤150M on a fixed corpus over many epochs.** The answer to (b)
is that the literature does not have it.

What does break the tie is operational, and it is unusually pointed for SCMD right now:
*"a cosine decay schedule requires us to know the total number of tokens we want to pre-train on in
advance. This limits the ability to continue to pre-train a converged checkpoint."* A
constant-then-anneal schedule does not commit to a step count, its pre-anneal checkpoint is
reusable, and a restart re-enters a constant phase where there is nothing to re-warm.
**Given node1's hardware fault and the memory note that no multi-day run should start, a schedule
that is not committed to 284,800 steps is worth more than a fraction of a nat.**

### 7. Question (c) — warmup as a fraction — is 0.70%, and every comparable source is lower

2,000 / 284,800 = **0.70% of the run**. `chen2026augmentation` uses **100 steps** at 150M on 100
epochs (a comparable model on a comparable corpus). `gupta2023rewarm` sweeps warmup token count on
an already-trained model and reports *"the amount of tokens used for warm-up does not significantly
alter performance"*, while the **peak LR** does. `ma2021warmup` gives 40. Three sources, three
methods, same direction. Warmup length is not where SCMD's risk is — see Finding 1 for the one
reading under which 2,000 is correct.

### 8. Question (d) — loss normalisation under accumulation — is the one the literature does not answer, and P5's exit criterion does not pin it

**No source found measures per-example vs per-token loss normalisation bias under gradient
accumulation for a masked-diffusion objective.** The closest results are: `marek2025smallbatch`'s
recommendation against accumulation entirely, and `krell2022packing` (2107.02027 — **agent B's
territory**, PDF already in the tree) which handles per-sequence vs per-token weighting for packed
AR batches with unequal counts. Both are AR. So this is a genuine gap, and here is what I can say
about it that is not in a paper:

- **P5's exit criterion (10 vs 90 masked tokens across microbatches must match one batch of 64 to
  1e-5 in fp32) tests *equivalence*, not *correctness*.** Both normalisers can be made
  accumulation-exact; the test passes either way. It cannot distinguish them.
- **The objective already specifies the normaliser, and it is per-example, not per-token.**
  `sahoo2024mdlm` eq. (10) — which `DISCREPANCIES.md` already checks §6's `1/t` weight against — is
  a **per-sequence** NELBO: an integral over `t` of a sum over positions. The batch loss is
  therefore `(1/B) Σ_examples NELBO_i`, i.e. **sum over all masked tokens divided by the number of
  examples**, not by the number of masked tokens.
- **Normalising per-token silently reweights the objective.** Dividing by the realised masked-token
  count downweights high-`t` (heavily-masked) examples relative to the ELBO, which is a `t`-dependent
  reweighting on top of the `1/t` weight the ELBO already specifies. It would be defensible as a
  variance-reduction choice — `shi2025reweighted` (held, agent C) is exactly about reweighted
  diffusion losses being better bounds — but it must be **chosen and recorded**, not arrived at.
- **The known-bad third option** — averaging per-microbatch means — is the documented gradient
  accumulation bug and is wrong under either normaliser, because it weights microbatches equally
  regardless of content. P5's exit criterion does catch this one.

Recommendation: state in `[S<P5>]`'s pre-registration **which** normaliser is the objective, cite
`sahoo2024mdlm` eq. (10) for per-example, and keep the 1e-5 equivalence test as the implementation
check it is.

### 9. R4 is a single-seed comparison, and there is a 110M masked-LM measurement of what that costs

`sellam2022multiberts` trained **25 BERT-Base (110M, bidirectional, masked-objective) pretraining
seeds** varying init and data order. Original BERT — a legitimate draw of the same procedure —
falls **outside** the 25-seed range on two of ten tasks, **in both directions**. A single-checkpoint
comparison drawing it would have reported a significant win on QQP and a significant loss on SQuAD,
from seed alone. `picard2021seed` gives the magnitude shape from 10,000 seeds: **σ = 0.20–0.23
points, max−min = 1.3–1.8 points**, i.e. the reachable range is ~±4σ.

SCMD's R4 plans McNemar's test on one diffusion checkpoint against one AR checkpoint. **That
conditions on both pretraining seeds and therefore estimates a property of two artifacts, not of two
procedures** — which is `sellam2022multiberts`' opening sentence, written about this exact mistake.
`card2020power`, `miller2024errorbars` and `mollersen2025multiplicity` (all held) each handle a
different variance source; **none of them handles the pretraining seed.**

Concrete and affordable: **run the pilot 2–3 times per arm and report the between-seed spread beside
the p-value.** Three seeds per arm is ~5.4 days of pilot time. If the spread is comparable to the
effect, the gate has not fired — a conclusion R4 currently cannot reach at any p-value.
`zhao2026stilltransfer` (held, G.1) makes the same argument from 2026 and 1–3B; these agree across
four years, two architectures and two scales.

And `choi2019comparisons` supplies the other half of "matched": comparisons of this shape are
dominated by the **tuning protocol**, and rankings *flip* when only the search space changes. A
matched AR baseline that inherits the diffusion arm's `peak LR`, `wd`, `β2` and `warmup` is not
matched. The affordable form of compliance is one shared tuning axis — **sweep peak LR
independently per arm, same budget, and report it.**

### 10. Optimizer choice is very probably not where SCMD's margin is, from both ends

`liu2025muon` measures Muon at ~2× the compute efficiency of AdamW — **at compute-optimal training,
on 399M–822M dense Llama models**, which is a regime SCMD is roughly 100× away from in tokens per
parameter. `marek2025smallbatch` sweeps SGD/Adafactor/Adam/Muon across batch sizes on a 30M model
and finds all four land together at small batch, the gap opening only as batch grows. **SCMD's
batch is 64 examples.** `choi2019comparisons` completes it structurally: AdamW is a general case in
the inclusion hierarchy and, once tuned, does not lose to its specialisations.

One thing worth stealing from Muon regardless: **AdamW's update RMS is empirically 0.2–0.4.** That
constant makes Finding 3's swamping estimate computable, and it is a free training-time assertion —
an observed update RMS outside that band means something is wrong with `β2`, `ε` or clipping.

### 11. `micro-batch 32 × accum 2` on one GPU is the configuration `marek2025smallbatch` §5 names

*"We therefore recommend avoiding gradient accumulation unless training on multiple devices with
multiple model replicas."* SCMD has one device and one replica, so the exemption does not apply.
Accumulation also **still costs memory** (the accumulated-gradient buffer) relative to simply using
the smaller batch. The paper's criterion is *"the smallest batch size that maximizes model
throughput (measured in tokens / second)"* — a **measurement P4 must take on node1**, not a value to
copy, because SCMD's step is dominated by a 5,248-position encoder whose arithmetic intensity at
micro-batch 32 may already be past the useful point. Note the paper's own scope caveat cuts in
SCMD's favour: it studies single-epoch training, and cites evidence that small-batch gradient noise
helps *more* in multi-epoch settings.

### 12. Resume semantics: restoring the scheduler is worth measurable loss, not just reproducibility

`gupta2023rewarm` §4.4 re-warms the LR **with the data held fixed** (Pile → Pile) and the transient
loss increase survives, so it is *"the optimization dynamics"*, not distribution shift. **A resumed
SCMD run that reconstructs its scheduler from step 0 pays a real loss regression at every restart,
against the same corpus it was already training.** P5's bitwise-resume requirement therefore has a
performance justification and not only a reproducibility one — and on a machine that has been
crash-looping, the number of restarts is not one. Corollary for the supervisor: if a restarted run's
loss jumps, check the scheduler state before suspecting the data, the checkpoint or the hardware.

---

## Searched and rejected

- **`2408.09621` — Refining Packing and Shuffling Strategies for Enhanced Performance in Generative
  Language Models.** Fetched, title-verified, read, **PDF deleted** so the directory has no orphan
  (`test_every_archived_pdf_is_claimed_by_a_bib_entry`). It is entirely about concatenate-vs-pad
  packing of variable-length documents and the "atom size" for shuffling. SCMD has no packing at
  all — one example is one fixed-shape training instance — so the finding (match atom size to MSL)
  has no referent. Packing is also agent B's surface.
- **`2107.02027` — Efficient Sequence Packing without Cross-contamination** (Krell et al.). Already
  in `references/pdf/`, fetched by a sibling minutes before my own downloads; **left untouched.** Its
  per-sequence-vs-per-token loss-weighting section is the nearest thing in the literature to my
  question (d) — recorded under **Handoffs** rather than duplicated.
- **The gradient-accumulation normalisation bug.** Best-documented in vendor engineering write-ups
  (Unsloth, verl, OpenRLHF issue threads), not in an archivable paper. The RL-side treatments
  (length-normalisation bias in GRPO-family objectives) are a different objective and would import
  more confusion than they resolve. Recorded as prose in Finding 8 instead of as an entry.
- **`2603.25047` — The Order Is The Message** (ordering consistency vs random reshuffling). The
  measurement is on grokking/modular-arithmetic-style tasks and the mechanism is about bypassing a
  memorisation phase, not about multi-epoch reshuffling in a language corpus. Too far from SCMD's
  per-epoch reshuffle to carry weight, and the claim would need a caveat longer than the finding.
- **`jordan2024muon` (the original Muon blog post).** Not archivable as a PDF and superseded for
  citation purposes by `liu2025muon`, which contains the small-scale claim as a citation and adds
  the two fixes that make it transfer.
- **AdEMAMix, Sophia, Lion, SOAP as separate entries.** `wen2025optimizers` (held) already compares
  them under one tuning protocol and finds the reported speedups shrink with scale; adding four
  primaries would be four shallow entries for a decision Findings 10 says is not SCMD's margin.
- **`2606.25331` — Improved Large Language Diffusion Models**, **`2607.25157` — PreDiff-LM**,
  **`2605.26106` — Looped Diffusion Language Models.** Each carries a masked-diffusion pretraining
  recipe, but the recipe is incidental to a modelling contribution and the surface is agent C's
  (diffusion objective) or G.5's. Listed under Handoffs.
- **`2411.00999` — Normalization Layer Per-Example Gradients Predict Gradient Noise Scale.** A
  cheaper estimator for `mccandlish2018noisescale`'s noise scale (held). Genuinely useful if SCMD
  ever wants to measure its critical batch size, but it is an instrument for a question SCMD has
  not asked, and the batch size is fixed by VRAM rather than by noise scale.
- **Bitwise-deterministic training / checkpoint-resume reproducibility.** Searched; the material is
  framework documentation (NVIDIA determinism guides, `torch.use_deterministic_algorithms`), not
  literature. **P5's bitwise-resume requirement has no academic source and one is not available** —
  `gupta2023rewarm` §4.4 is the closest, and it argues for it on loss grounds rather than
  reproducibility grounds. Recorded here so nobody re-runs the search.

---

## Handoffs

- **→ agent B (positional encoding, packing, attention efficiency).** `krell2022packing`
  (arXiv 2107.02027, "Efficient Sequence Packing without Cross-contamination", Krell, Kosec, Perez,
  Fitzgibbon; the PDF is already in the tree). If you write it, **§ on adjusting the loss and
  accuracy computation for packed sequences with unequal per-sequence token counts** is the piece
  G.4 wants cross-referenced — it is the only archived treatment of per-sequence vs per-token
  weighting under unequal counts, which is my Finding 8's open question seen from the AR side.
- **→ agent C (diffusion objective).** `chen2026augmentation`'s **Finding 2** is a direct empirical
  criticism of absorbing-state masking: at matched corruption rates, replacing a token with a
  *plausible-but-wrong* one regularises better than masking it, *"because the model must judge
  correctness from context instead of detecting an obvious gap"*. SCMD's MDLM forward process is
  pure absorbing-state. Whether a D3PM-style uniform/plausible-corruption arm is worth an ablation
  is your call against `austin2021d3pm` (held); the entry lives in G.4 because the evidence is a
  regularisation-under-repetition measurement, and the note flags the handoff explicitly.
- **→ agent C or G.5.** `2606.25331` (Improved Large Language Diffusion Models), `2607.25157`
  (PreDiff-LM), `2605.26106` (Looped Diffusion Language Models), `2606.10829`
  (Attention-Discounted Adaptive Sampler for MDLMs). Each carries a stated MDM pretraining recipe
  (one uses warmup-to-2e-4-constant-then-cosine-to-5e-6 with AdamW wd 0.1) but the contribution is
  modelling, not the recipe. None fetched.
- **→ agent A (architecture).** `liu2025muon`'s observation that **weight and layer-output RMS grow
  until they exceed bf16's usable range**, fixed by decoupled weight decay, is an architecture-side
  numerics fact as much as an optimiser one, and it interacts with normalisation placement
  (`kim2025perilin`) and logit control (`stollenwerk2026oec`, `rybakov2024stability`), all held in
  G.1. Cited in my note; not duplicated.

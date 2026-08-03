# Tier G.3 second pass — diffusion-LM hyperparameters (2026-08-03)

14 new entries on the forward process, time sampling, loss weighting, masking granularity,
conditioning and decoding. Every quote in every note was checked against the archived PDF with
`test_refs_quotes.py`'s own normaliser before the note was written: **167 fragments, 0 failing.**
One near-miss was caught and corrected during that check (`li2026granularity` §3, "only the answer
denoised" for the paper's "only the **target** answer is denoised") — the exact failure mode of the
first Tier G pass, caught before shipping rather than after.

**T5 (`raffel2020t5`) was on this pass's list and is NOT included**: a sibling agent created
`references/notes/raffel2020t5.md` mid-pass. Its §3.3.3/§3.3.4 objective-ablation content is
load-bearing for `p_tac` and is provided under `## Handoffs` as a ready-to-paste addendum.

---

## Bib entries

```bibtex
@inproceedings{ghazvininejad2019maskpredict,
  title        = {Mask-Predict: Parallel Decoding of Conditional Masked Language Models},
  author       = {Marjan Ghazvininejad and Omer Levy and Yinhan Liu and Luke Zettlemoyer},
  booktitle    = {EMNLP-IJCNLP 2019},
  year         = {2019},
  eprint       = {1904.09324},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1904.09324}
}

@inproceedings{zheng2024rdm,
  title        = {A Reparameterized Discrete Diffusion Model for Text Generation},
  author       = {Lin Zheng and Jianbo Yuan and Lei Yu and Lingpeng Kong},
  booktitle    = {COLM 2024},
  year         = {2024},
  eprint       = {2302.05737},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2302.05737}
}

@inproceedings{lou2024sedd,
  title        = {Discrete Diffusion Modeling by Estimating the Ratios of the Data Distribution},
  author       = {Aaron Lou and Chenlin Meng and Stefano Ermon},
  booktitle    = {ICML 2024 (Best Paper)},
  year         = {2024},
  eprint       = {2310.16834},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2310.16834}
}

@inproceedings{gong2023diffuseq,
  title        = {DiffuSeq: Sequence to Sequence Text Generation with Diffusion Models},
  author       = {Shansan Gong and Mukai Li and Jiangtao Feng and Zhiyong Wu and Lingpeng Kong},
  booktitle    = {ICLR 2023},
  year         = {2023},
  eprint       = {2210.08933},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2210.08933}
}

@article{ye2024dinoiser,
  title        = {DINOISER: Diffused Conditional Sequence Learning by Manipulating Noises},
  author       = {Jiasheng Ye and Zaixiang Zheng and Yu Bao and Lihua Qian and Mingxuan Wang},
  journal      = {Transactions of the Association for Computational Linguistics (TACL) 2024},
  year         = {2024},
  eprint       = {2302.10025},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2302.10025}
}

@article{joshi2020spanbert,
  title        = {SpanBERT: Improving Pre-training by Representing and Predicting Spans},
  author       = {Mandar Joshi and Danqi Chen and Yinhan Liu and Daniel S. Weld and Luke Zettlemoyer and Omer Levy},
  journal      = {Transactions of the Association for Computational Linguistics (TACL) 2020},
  year         = {2020},
  eprint       = {1907.10529},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1907.10529}
}

@inproceedings{lewis2020bart,
  title        = {BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension},
  author       = {Mike Lewis and Yinhan Liu and Naman Goyal and Marjan Ghazvininejad and Abdelrahman Mohamed and Omer Levy and Ves Stoyanov and Luke Zettlemoyer},
  booktitle    = {ACL 2020},
  year         = {2020},
  eprint       = {1910.13461},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1910.13461}
}

@inproceedings{tay2023ul2,
  title        = {UL2: Unifying Language Learning Paradigms},
  author       = {Yi Tay and Mostafa Dehghani and Vinh Q. Tran and Xavier Garcia and Jason Wei and Xuezhi Wang and Hyung Won Chung and Siamak Shakeri and Dara Bahri and Tal Schuster and Huaixiu Steven Zheng and Denny Zhou and Neil Houlsby and Donald Metzler},
  booktitle    = {ICLR 2023},
  year         = {2023},
  eprint       = {2205.05131},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2205.05131}
}

@inproceedings{levine2021pmimasking,
  title        = {PMI-Masking: Principled masking of correlated spans},
  author       = {Yoav Levine and Barak Lenz and Opher Lieber and Omri Abend and Kevin Leyton-Brown and Moshe Tennenholtz and Yoav Shoham},
  booktitle    = {ICLR 2021 (spotlight)},
  year         = {2021},
  eprint       = {2010.01825},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2010.01825}
}

@inproceedings{chen2023analogbits,
  title        = {Analog Bits: Generating Discrete Data using Diffusion Models with Self-Conditioning},
  author       = {Ting Chen and Ruixiang Zhang and Geoffrey Hinton},
  booktitle    = {ICLR 2023},
  year         = {2023},
  eprint       = {2208.04202},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2208.04202}
}

@article{kim2026confidenceshortcut,
  title        = {The Confidence Shortcut: A Reasoning Failure Mode of Masked Diffusion Models},
  author       = {Dueun Kim and Albert No},
  journal      = {arXiv preprint arXiv:2605.29123},
  year         = {2026},
  eprint       = {2605.29123},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2605.29123}
}

@inproceedings{benhamu2025ebsampler,
  title        = {Accelerated Sampling from Masked Diffusion Models via Entropy Bounded Unmasking},
  author       = {Heli Ben-Hamu and Itai Gat and Daniel Severo and Niklas Nolte and Brian Karrer},
  booktitle    = {NeurIPS 2025},
  year         = {2025},
  eprint       = {2505.24857},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2505.24857}
}

@article{kim2025rainbowpadding,
  title        = {Rainbow Padding: Mitigating Early Termination in Instruction-Tuned Diffusion LLMs},
  author       = {Bumjun Kim and Dongjae Jeon and Dueun Kim and Wonje Jeung and Albert No},
  journal      = {arXiv preprint arXiv:2510.03680},
  year         = {2025},
  eprint       = {2510.03680},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2510.03680}
}

@article{li2026granularity,
  title        = {When to Plan, When to Polish: Noise Level as a Granularity Axis for Diffusion Language Models},
  author       = {Peihong Li and Yuanjie Shi and Yan Yan},
  journal      = {arXiv preprint arXiv:2606.21802},
  year         = {2026},
  eprint       = {2606.21802},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2606.21802}
}
```

---

## INDEX rows

Append to `### Tier G.3 — Diffusion-LM hyperparameters` in `references/INDEX.md`.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `benhamu2025ebsampler` | Accelerated Sampling from Masked Diffusion Models via Entropy Bounded Unmasking | NeurIPS 2025 · 2505.24857 | whitepaper §8.1 — the 32/64-step budget priced as *joint dependence error*; §5.4 — a `generate_until` rule that cuts NFE 512→101.71 at equal pass@1 | [pdf](pdf/2505.24857.pdf) |
| `chen2023analogbits` | Analog Bits: Generating Discrete Data using Diffusion Models with Self-Conditioning | ICLR 2023 · 2208.04202 | whitepaper §5/§6 — the origin of self-conditioning and its measured cost ceiling (<25% training time); §8.1 — asymmetric time intervals, which matter only at low step counts | [pdf](pdf/2208.04202.pdf) |
| `ghazvininejad2019maskpredict` | Mask-Predict: Parallel Decoding of Conditional Masked Language Models | EMNLP-IJCNLP 2019 · 1904.09324 | whitepaper §5.1/§8.1 and R10 — a bidirectional encoder-decoder with an uncorrupted encoder memory, confidence-ordered iterative unmasking and `<pad>`-free length handling, at transformer-base geometry; the null hypothesis for `1/t` | [pdf](pdf/1904.09324.pdf) |
| `gong2023diffuseq` | DiffuSeq: Sequence to Sequence Text Generation with Diffusion Models | ICLR 2023 · 2210.08933 | whitepaper §6 conditioning — the paper that named *partial noising*, and the per-step anchoring hack SCMD's encoder makes unnecessary; R10 — the `<pad>`-decides-length precedent | [pdf](pdf/2210.08933.pdf) |
| `joshi2020spanbert` | SpanBERT: Improving Pre-training by Representing and Predicting Spans | TACL 2020 · 1907.10529 | whitepaper §6 — the origin of span-vs-token masking as a controlled ablation, including the one task where token masking wins; §7.1 — random spans beat linguistically informed spans | [pdf](pdf/1907.10529.pdf) |
| `kim2025rainbowpadding` | Rainbow Padding: Mitigating Early Termination in Instruction-Tuned Diffusion LLMs | arXiv preprint (Yonsei University), Oct 2025 · 2510.03680 | R10 — `<eos>` overflow measured at 0.9% vs 34.3% MATH accuracy on the same model; §8.1 — and the finding that suppressing the pad token's confidence, SCMD's stated mitigation, overshoots into failed termination | [pdf](pdf/2510.03680.pdf) |
| `kim2026confidenceshortcut` | The Confidence Shortcut: A Reasoning Failure Mode of Masked Diffusion Models | arXiv preprint (Yonsei University), May 2026 · 2605.29123 | whitepaper §8.1 and R5 — confidence-ordered decoding at 0.4M-21M params on tasks with a known dependency order; §6 — confidence-*aligned training* takes hard-tail accuracy 0.992 → 0.026 | [pdf](pdf/2605.29123.pdf) |
| `levine2021pmimasking` | PMI-Masking: Principled masking of correlated spans | ICLR 2021 (spotlight) · 2010.01825 | whitepaper §6 — the shortcut mechanism behind tactic-granular masking, with the whole-unit-vs-token gap measured as a function of tokens per unit (+0.4 → +4.8 F1); §2.3/C2 — and its plateau under data scarcity | [pdf](pdf/2010.01825.pdf) |
| `lewis2020bart` | BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension | ACL 2020 · 1910.13461 | whitepaper §6 — the span-vs-token corruption ablation run on a 6+6 encoder-decoder that has to generate, and the length-hiding mechanism SCMD's per-position masking cannot use | [pdf](pdf/1910.13461.pdf) |
| `li2026granularity` | When to Plan, When to Polish: Noise Level as a Granularity Axis for Diffusion Language Models | arXiv preprint (Washington State University), Jun 2026 · 2606.21802 | whitepaper §6 — the direct re-pricing of `p_tac = 0.5`: masking granularity should be a function of `t`, with training exposure and inference commitment ablated separately in a *conditional* masked diffusion | [pdf](pdf/2606.21802.pdf) |
| `lou2024sedd` | Discrete Diffusion Modeling by Estimating the Ratios of the Data Distribution | ICML 2024 (Best Paper) · 2310.16834 | whitepaper §6 — the alternative (ratio) parameterisation MDLM was written against; §6 conditioning — infilling for free by Bayes' rule from an unconditionally trained score, which reframes what SCMD's encoder buys | [pdf](pdf/2310.16834.pdf) |
| `tay2023ul2` | UL2: Unifying Language Learning Paradigms | ICLR 2023 · 2205.05131 | whitepaper §6 — the only ablation of *mixing* masking granularities in one objective, at 335M encoder-decoder; and the mode token, worth a 48% Rouge-1 gap, that SCMD's `p_tac` mixture has no analogue of | [pdf](pdf/2205.05131.pdf) |
| `ye2024dinoiser` | DINOISER: Diffused Conditional Sequence Learning by Manipulating Noises | TACL 2024 · 2302.10025 | whitepaper §6/§8.1 time sampling — the measured case against training at the low-corruption end; §5.1/R2 — "neglecting source conditions" as a named failure mode of conditional diffusion | [pdf](pdf/2302.10025.pdf) |
| `zheng2024rdm` | A Reparameterized Discrete Diffusion Model for Text Generation | COLM 2024 · 2302.05737 | whitepaper §6 loss weighting — the proof that the discrete-diffusion ELBO is a reweighted cross-entropy and is invariant to the sampler's routing distribution up to that reweighting; §8.1 — confidence top-k routing derived rather than assumed | [pdf](pdf/2302.05737.pdf) |

---

## CLAUDE.md rows

Append to the **Tier G.3 — Diffusion-LM hyperparameters** table in `CLAUDE.md`'s `### Index`.

| key | paper | substantiates | local |
|---|---|---|---|
| `benhamu2025ebsampler` | Accelerated Sampling from Masked Diffusion Models via Entropy Bounded Unmasking | whitepaper §8.1 — the 32/64-step budget, priced as joint dependence error; §5.4 — a stopping rule worth 5× NFE | [notes](references/notes/benhamu2025ebsampler.md) · [pdf](references/pdf/2505.24857.pdf) |
| `chen2023analogbits` | Analog Bits (self-conditioning) | whitepaper §5/§6 — the origin of self-conditioning; §8.1 — asymmetric time intervals at low step counts | [notes](references/notes/chen2023analogbits.md) · [pdf](references/pdf/2208.04202.pdf) |
| `ghazvininejad2019maskpredict` | Mask-Predict / CMLM | whitepaper §5.1/§8.1 and R10 — the closest published system to SCMD's decoder, at transformer-base geometry; the null hypothesis for `1/t` | [notes](references/notes/ghazvininejad2019maskpredict.md) · [pdf](references/pdf/1904.09324.pdf) |
| `gong2023diffuseq` | DiffuSeq | whitepaper §6 — *partial noising*, and why a shared stack needs a per-step anchoring hack that SCMD's encoder does not; R10 | [notes](references/notes/gong2023diffuseq.md) · [pdf](references/pdf/2210.08933.pdf) |
| `joshi2020spanbert` | SpanBERT | whitepaper §6 — span-vs-token masking, including the task where token masking wins | [notes](references/notes/joshi2020spanbert.md) · [pdf](references/pdf/1907.10529.pdf) |
| `kim2025rainbowpadding` | Rainbow Padding | **R10** — `<eos>` overflow, 0.9% vs 34.3%; and the finding that SCMD's stated mitigation overshoots | [notes](references/notes/kim2025rainbowpadding.md) · [pdf](references/pdf/2510.03680.pdf) |
| `kim2026confidenceshortcut` | The Confidence Shortcut | whitepaper §8.1, R5 — confidence decoding at SCMD's scale; §6 — confidence-aligned training is catastrophic, plain random masking is not | [notes](references/notes/kim2026confidenceshortcut.md) · [pdf](references/pdf/2605.29123.pdf) |
| `levine2021pmimasking` | PMI-Masking | whitepaper §6 — the shortcut mechanism behind `p_tac`, measured against tokens-per-unit; §2.3/C2 — its plateau under data scarcity | [notes](references/notes/levine2021pmimasking.md) · [pdf](references/pdf/2010.01825.pdf) |
| `lewis2020bart` | BART | whitepaper §6 — span-vs-token corruption on a 6+6 encoder-decoder, and the length-hiding mechanism SCMD cannot use | [notes](references/notes/lewis2020bart.md) · [pdf](references/pdf/1910.13461.pdf) |
| `li2026granularity` | Noise Level as a Granularity Axis (NDGC) | whitepaper §6 — `p_tac` should be a function of `t`; conditional masked diffusion with an uncorrupted context | [notes](references/notes/li2026granularity.md) · [pdf](references/pdf/2606.21802.pdf) |
| `lou2024sedd` | SEDD (score entropy discrete diffusion) | whitepaper §6 — the alternative parameterisation; conditioning for free by Bayes' rule, which reframes what SCMD's encoder buys | [notes](references/notes/lou2024sedd.md) · [pdf](references/pdf/2310.16834.pdf) |
| `tay2023ul2` | UL2 (Mixture-of-Denoisers) | whitepaper §6 — the only ablation of mixing masking granularities in one objective; the mode token SCMD lacks | [notes](references/notes/tay2023ul2.md) · [pdf](references/pdf/2205.05131.pdf) |
| `ye2024dinoiser` | DINOISER | whitepaper §6/§8.1 — the case against training at the low-corruption end; R2 — "neglecting source conditions" | [notes](references/notes/ye2024dinoiser.md) · [pdf](references/pdf/2302.10025.pdf) |
| `zheng2024rdm` | RDM (reparameterized discrete diffusion) | whitepaper §6 — the ELBO is a reweighted CE, invariant to the sampler's routing distribution; §8.1 — confidence top-k derived, not assumed | [notes](references/notes/zheng2024rdm.md) · [pdf](references/pdf/2302.05737.pdf) |

---

## whitepaper Appendix B rows

`test_refs_library.test_appendix_b_carries_the_same_key_set` asserts Appendix B's key set **equals**
the bib's, so these must land with the bib entries or the suite goes red. Suggested placement:
"Bounding, calibrating, or complicating the claims".

| work | key | relation |
|---|---|---|
| *Mask-Predict: Parallel Decoding of Conditional Masked Language Models* (1904.09324, EMNLP 2019) | `ghazvininejad2019maskpredict` | bidirectional encoder-decoder + confidence-ordered iterative unmasking at transformer-base, five years early; T=1→5 buys +8.25 BLEU and cuts repetition 16.72%→0.72%; **raw-data training costs 2.4 BLEU vs distilled** |
| *A Reparameterized Discrete Diffusion Model for Text Generation* (2302.05737, COLM 2024) | `zheng2024rdm` | the discrete ELBO is a reweighted CE, invariant to the sampler's routing distribution — the licence for training with `1/t` and decoding by confidence; **absorbing diffusion ties matched AR on raw MT targets** |
| *Discrete Diffusion Modeling by Estimating the Ratios of the Data Distribution* / SEDD (2310.16834, ICML 2024) | `lou2024sedd` | the ratio parameterisation MDLM was written against; conditioning free by Bayes' rule — so §5.1's encoder buys set invariance, not conditioning |
| *DiffuSeq* (2210.08933, ICLR 2023) | `gong2023diffuseq` | *partial noising*; the per-step anchoring hack a shared stack needs and SCMD's encoder does not; `<pad>` as the length mechanism |
| *DINOISER* (2302.10025, TACL 2024) | `ye2024dinoiser` | small-noise training is trivially easy **and impedes conditional learning** — the case for raising `t`'s floor above 0.001 |
| *SpanBERT* (1907.10529, TACL 2020) | `joshi2020spanbert` | span masking beats token masking on 6 of 7 tasks and **loses coreference**; random spans ≥ linguistic spans |
| *BART* (1910.13461, ACL 2020) | `lewis2020bart` | span infilling beats token masking on every generation column at 6+6 layers — via length-hiding, which SCMD's per-position masking forfeits |
| *UL2: Unifying Language Learning Paradigms* (2205.05131, ICLR 2023) | `tay2023ul2` | mixing granularities beats any component alone; a component that helps at 20% **hurts at 50%**; the mode token is worth a 48% Rouge-1 gap |
| *PMI-Masking* (2010.01825, ICLR 2021) | `levine2021pmimasking` | the whole-unit-vs-token gap grows +0.4 → +4.8 F1 as tokens per unit goes 1.08 → 2.06 — and **plateaus when data is scarce** |
| *Analog Bits* (2208.04202, ICLR 2023) | `chen2023analogbits` | self-conditioning, its 50%-dropout training recipe and its <25% cost; asymmetric time intervals matter only below ~100 steps |
| *The Confidence Shortcut* (2605.29123) | `kim2026confidenceshortcut` | confidence-**aligned training** takes hard-tail accuracy 0.992 → 0.026; plain random masking + confidence decoding stays at 0.992 — §8.1's sampler exonerated at 0.4M–21M params |
| *Accelerated Sampling from MDMs via Entropy Bounded Unmasking* (2505.24857, NeurIPS 2025) | `benhamu2025ebsampler` | joint dependence error grows in `k`; "all strategies work best in the single token unmasking regime"; a stopping rule alone cuts NFE 512 → 101.71 |
| *Rainbow Padding* (2510.03680) | `kim2025rainbowpadding` | **R10 measured**: `<eos>` overflow gives 0.9% vs 34.3% MATH on the same model; suppressing pad confidence — SCMD's mitigation — overshoots into failed termination |
| *When to Plan, When to Polish* / NDGC (2606.21802) | `li2026granularity` | masking granularity should track the noise level; structured exposure + token commitment (SCMD's combination) captures most of the gain |

---

## Findings

### (a) Is `1/t` still right over an augmented output space with a pointer head?

**Nothing measures NELBO reweighting against a copy/pointer mechanism.** That is a genuine negative,
searched for directly (`pointer`/`copy`/`extended vocabulary` × `diffusion`), and it should be
recorded rather than papered over. What the pass *did* establish narrows the question usefully:

1. **`1/t` cannot be the cause of R9, and cannot be its cure.** `zheng2024rdm` §4.2 proves the
   discrete-diffusion ELBO reduces to a **reweighted cross-entropy over noised positions**, with the
   weight a *scalar per position*. A scalar multiplies the gradient into the vocab logits and into
   the K pointer logits **identically**. Whatever pointer/vocab logit competition turns out to be, it
   is a property of the shared softmax and the tied head (`stollenwerk2026oec`, `see2017pointergen`,
   both held), not of the time weighting. This removes a plausible-sounding hypothesis from R9's
   space at zero experimental cost.
2. **The same theorem is the licence SCMD's §8.1 needs and does not state.** The objective is
   *invariant to the sampler's routing distribution up to reweighting*, so training with
   `t ~ U(0.001, 0.999)` and decoding by confidence-ordered top-k is not a train/test mismatch —
   it is a family the shared surrogate covers.
3. **The one reweighting that is measured, and is catastrophic, is by *confidence*, not by time.**
   `kim2026confidenceshortcut` Table 1: PAPL's confidence-weighted per-token loss takes hard-tail
   exact-match from **0.992 → 0.026** (a 38× error-rate increase) at 0.4M–21M parameters; at its
   default `α = 5` it collapses to 0.000 under both decode policies. `1/t` weights by *masking rate*,
   which is independent of the model's own predictions, so nothing here impugns it — but any future
   "let's weight the loss toward positions the model already gets right" proposal is now
   pre-registered as prohibited, cheaply.
4. For the record on how settled `1/t` is: `lou2024sedd` — an ICML best paper — states it "did not
   systemically explore noise schedules or alternative loss weightings". `1/t` is the NELBO's default,
   not a tuned choice, and `shi2025reweighted` (held) is the only source that interrogates it.

### (b) `t ~ U(0.001, 0.999)`, and whether the 0.001 floor is defensible

**The floor is a variance control, and §8.1 currently reads as though it were a division-by-zero
guard.** Arithmetic computable from SCMD's own spec, `Ly = 384`, `t = 0.001`, per-token Bernoulli
masking: `P(0 masked) = 0.999^384 = 0.681`, `P(exactly 1) = 0.262`, `P(≥2) = 0.057`. **Two-thirds of
draws at the floor supervise nothing at all**, and the modal supervised draw is a *single* token
carrying a per-token weight of 1000. That is the heavy tail `jia2025stablemdm` (held) decomposes,
made concrete at SCMD's geometry.

**`ye2024dinoiser` supplies a second, independent and conditional-specific reason to raise it.**
O2: diffusion losses at small noise scales "approach almost zero … it is quite trivial to recover the
corrupted embeddings". O4: at small noise the target reconstructs itself, so the model **stops
consulting the source**, and the paper exhibits this as hallucination against the condition. C1: *"We
should not train on too small noise scales."* Transposed: at `t = 0.05`, ~19 of 384 proof positions
are masked and Lean's syntax plus the surrounding gold proof pin most of them without any premise
slot being read. **The low-`t` band is where SCMD's premise encoder is least likely to receive
gradient** — a candidate mechanism for both a slow-training pointer head (R9) and premise-blind
generation (R2). **This is a hypothesis, not a transferred result**: DINOISER is continuous embedding
diffusion and its stated mechanism (embedding-space discreteness) has no masked analogue; only its
statistical claim transposes.

**Actionable at P4, cheap:** log cross-attention mass into the encoder memory as a function of `t`
during the pilot. If it is near-zero below `t ≈ 0.1`, DINOISER's O4 has an SCMD analogue and the
floor should move; the fix is a reweighted surrogate rather than the NELBO, which `zheng2024rdm`
legitimises and `shi2025reweighted` (held) may even prefer — but it is a decision, and no
pre-registered rule for it exists.

**Not answered by anything:** whether low-discrepancy or antithetic `t` sampling (VDM's, which MDLM
inherits) is worth anything at 47M. No source below 100M ablates it.

### (c) `p_tac = 0.5` — span vs token, and mixing them. Five sources, and they disagree.

**For the span half — the strongest number in this pass.** `levine2021pmimasking` Table 1 varies the
one axis that matters for Lean: **tokens per semantic unit**. Whole-unit masking beats random-token
masking by **+0.4 SQuAD F1 at 1.08 tokens/unit, +1.7 at 1.22, and +4.8 at 2.06** — a 12× amplification
for less than a doubling of unit length. SCMD's ms16k tokenizer runs at **3.82 chars/token on Lean**,
so a tactic is emphatically multi-token, i.e. squarely in the regime where token masking degrades.

**Against it, from the same paper, and this is the finding that most restrains §6.** In the
*data-limited* arm (16GB, 2.4M steps), PMI-Masking's advantage is **transient**: it reaches the
baseline's final score in half the steps, then plateaus, and *the baseline catches up*. It becomes a
permanent quality advantage only after the corpus is enlarged 3.5×. **SCMD's corpus is 31.6M tokens
seen 100 times — orders of magnitude deeper into data scarcity than that arm.** The honest prediction
is that `p_tac`'s span half buys **convergence speed and possibly no final quality**. That is still
worth having on a 21.5-hour pilot; §6 should just not claim quality.

**The token half is not redundant.** `joshi2020spanbert` Table 6: geometric spans win 6 of 7 columns
(+1.6 SQuAD 2.0 F1) but **lose coreference resolution, 76.4 vs 77.7**, the one task requiring binding
a mention to a distant antecedent. A Lean proof is dense with exactly that (`h₁` introduced by an
early `intro`, consumed by a late `exact`). If the effect is task-shaped as that table suggests, the
token half is what trains cross-tactic binding and 50/50 is closer to right than either extreme.

**Span length is an unmeasured risk.** `raffel2020t5` Table 7 (note owned by a sibling; content in
Handoffs): span length **10 is worse than i.i.d. token corruption** on GLUE (82.85 vs 83.28) and
SuperGLUE (70.44 vs 71.36), while lengths 2–3 beat it on both. **SCMD has never measured Lean tactic
length in ms16k tokens.** `simp only [Nat.succ_le_iff, Finset.mem_range]` is plausibly ≥10 tokens. If
the median is, `p_tac`'s span half runs at the length T5 measured turning negative.
**Concrete recommendation: histogram tactic token length over `corpus_v2` at P4 — one pass, no Lean
toolchain, and it decides whether `p_tac` is a hedge or a hazard.**

**The mixture weight is not a constant.** `tay2023ul2` §4.5: mixtures beat every component alone
(Var-H, all-long-span, "performs poorly"), and a component that helps at ~20% of the mixture **hurts
at 50%**. `p_tac = 0.5` is an unswept mixture weight with a non-monotone, task-dependent effect and
no pre-registered rule for moving it.

**The cheapest actionable change found in this whole pass: give the decoder a granularity flag.**
UL2 feeds a mode token `{[R],[S],[X]}` telling the model which denoiser produced the corruption, and
measures that "using the right or wrong prompt can lead to a **48% gap in performance** (on XSum,
Rouge-1)". Under `p_tac = 0.5` SCMD's decoder is solving two different inverse problems — "complete
this partial tactic" and "produce a whole tactic from nothing" — with no way to tell which. One extra
input bit alongside the timestep embedding. (Caveat: UL2's 48% is downstream prompting at 20B where
mode switching also selects fine-tuning behaviour, so it is an upper bound.)

**And `p_tac` should probably not be `t`-independent.** `li2026granularity` argues granularity should
track the noise level — spans at high mask rate, tokens at low — while preserving the marginal mask
rate. Its ablation is the reassuring part: **structured training exposure + token-level commitment,
which is SCMD's exact combination**, reaches 82.7% final topic coverage against NDGC's 84.2% and
46.7% vs 50.4% exact skeleton. The large remaining gap is in *early* recovery (57.5% → 79.1%), i.e.
how fast the skeleton forms. SCMD is on the good side of the big effect. But a constant 50/50 spends
half its low-`t` draws masking whole tactics (the polishing regime) and half its high-`t` draws
masking isolated tokens ("scattered word crumbs"), which is the one spec line this literature
directly contradicts.

**Structural mismatch worth recording.** `lewis2020bart` Table 1 shows text infilling beating token
masking on **every generation column** at a 6+6 encoder-decoder (CNN/DM 5.83 vs 6.10 PPL, XSum 6.61
vs 7.08, ConvAI2 11.05 vs 11.73) — but the mechanism BART credits is that a span collapses to **one**
`[MASK]`, so the model must infer how many tokens are missing. **SCMD emits one `MASK` per position**,
so masking a 7-token tactic announces its exact length before a character is predicted; `rfl` and
`linarith [sq_nonneg (a - b)]` are distinguishable by mask count alone. Token *deletion* also beats
masking (5.87 CNN/DM), same direction: both winning schemes withhold length/position information.
This is unavoidable in absorbing-state masked diffusion (`kim2025flexmdm`, held, is the only escape
and it changes the forward process) — but §6 should record that SCMD's span masking is
**SpanBERT-shaped, not BART-shaped**, and that the difference is the whole mechanism BART's gain is
attributed to.

One mild challenge to the premise: `joshi2020spanbert` §6.1 finds **random spans ≥ linguistically
informed spans** (named entities, noun phrases). Lean tactics are exact syntactic constituents rather
than noisy NLP guesses, so the analogy is imperfect — but §6 should not assert "semantic units are
the right unit" as though the literature supported it, because at this scale it does not.

### (d) A large encoder memory that is never corrupted

**Still not directly measured by anyone, at any scale.** No source studies masked diffusion with a
5,248-position, K-block, permutation-invariant conditioning memory. `fujinuma2026infilling` (held)
measures the cost of never corrupting the conditioning block, not the effect of its size or
structure. What this pass adds is three flanking results:

1. **`gong2023diffuseq` shows what the alternative costs.** It puts source and target in one shared
   stack, noises only the target half — and then has to bolt on an **anchoring function at every one
   of 2,000 sampling steps** that overwrites the recovered source with the original, because the
   network keeps altering it. SCMD's encoder–decoder split makes that anchoring structural and free.
   **§5.1 currently justifies the encoder on permutation-invariance grounds only; this is a second,
   independent justification and it is the one that costs a competing design a per-step hack.**
2. **`lou2024sedd` §4.2 reframes what the encoder buys.** For a ratio-parameterised model,
   conditioning is free at inference by Bayes' rule from an *unconditionally* trained score, and SEDD
   demonstrates prompting and infilling with no conditional training at all. So SCMD's 5,248 encoder
   positions do not buy conditioning *capability* — they buy the ability to present `BASE` as a
   **permutation-invariant set of K slots** rather than a serialised prefix. That is C1, and it is not
   expressible as a prompt. **The encoder is a §5.1 invariance decision, not a §6 conditioning
   decision**, and §5.1 should say so explicitly.
3. **`ghazvininejad2019maskpredict` is the same design in 2019** at transformer-base geometry —
   bidirectional decoder, uncorrupted encoder, loss over masked target positions only — and it is
   the **null hypothesis for `1/t`**, because it applies no time weighting whatsoever and every
   masking rate contributes with weight 1. Nobody has run that comparison.

### (e) Confidence-ordered unmasking with a pointer head

**Nobody measures confidence calibration across two heads sharing one softmax.** Reported as a
negative; searched directly.

**But the sampler itself is exonerated at SCMD's scale, and the headline reading of the best source
is the wrong one.** `kim2026confidenceshortcut`'s abstract sounds like an indictment of
confidence-ordered unmasking; Table 1 is not. With **plain uniform-random-mask training — SCMD's
scheme — confidence decoding scores 0.992 on the hardest carry-chain stratum**, within 0.008 of the
dependency-respecting oracle order, at 0.4M–21M parameters with greedy decoding. The collapse belongs
entirely to confidence-*aligned training*. This is a positive result §8.1 can cite and currently
does not.

**The step budget is priced, and 32 steps is on the wrong side of the measured knee.**
`benhamu2025ebsampler` names the error a fixed-`k` parallel sampler incurs — **joint dependence
error**, growing in `k` because the `k` commitments are drawn from factorised conditionals. On
89-token Sudoku with a **6M-parameter** model, near-full accuracy survives at 10–15 NFE, i.e. **6–9
positions committed per step**, with an *adaptive* rule; fixed top-`k` degrades earlier; and "**all
strategies work best in the single token unmasking regime**". SCMD's final-sample setting is
384/64 = **6 positions per step** (inside the good range); its eval setting is 384/32 = **12**
(outside it). **Consequence: a §9 ablation comparing 32-step and 64-step pass@1 is partly measuring
sampler error rather than the model**, and EB-Sampler's entropy bound is a drop-in fix at no extra
per-step cost.

**Free throughput, and it interacts with R10.** Same paper, §6.1: on MBPP with `max_gen_len = 512`
and ~50-token answers, adding a stopping rule alone cuts NFE from **512 to 101.71 at identical
pass@1 (58.8%)** — 5×, purely from not denoising padding. SCMD's `Ly = 384` against a proof-length
distribution with p90 far below it is the same arithmetic. §5.4's PENDING throughput figures should
be taken with and without an equivalent rule, because the difference dwarfs most architectural
choices.

**R10 is worse than the risk register says, and SCMD's stated mitigation is the wrong fix.**
`kim2025rainbowpadding` measures `<eos>` overflow on the same base model with the only difference
being the padding convention: **MATH accuracy 0.9% vs 34.3%, mean response length 1.4 tokens**
(LLaDA-Base, `max_length = 1024`, `#blocks = 1`); Dream-Base reproduces it at 0.0 vs 34.3. The
mechanism is exactly SCMD's: pad-token probability approaches 1.0 at the tail *before generation
begins*, confidence-ordered decoding commits those positions first, and the bias propagates backward.
The `#blocks = 16` row recovers to 25.7% because block decoding hides the tail — **SCMD has no block
structure and is therefore in the `#blocks = 1` regime, where the collapse is total.**
**And the paper measures the closest published version of SCMD's fix** — manually suppressing the pad
token's confidence during decoding — and reports it "often causes the model to overshoot the true
response length, leading to failed termination and repetitive outputs". In Lean, emitting tactics
after the goal is closed is `no goals to prove`: a **verification failure**, not a cosmetic one. So
R10's mitigation trades one failure for its mirror image and neither variant has been measured on
SCMD's decoder. The paper's own remedy — **seven distinct cyclic padding symbols**, with random
padding explicitly failing — costs seven vocabulary entries and no architecture change, but it
changes the tokenizer's special-token set and therefore `corpus_id`. **That makes it a P4-or-never
decision.**

**One tension to hold consciously.** `zheng2024rdm` licenses the *sampler* drifting from the training
distribution (the objective is invariant up to reweighting). `kim2026confidenceshortcut` forbids
dragging *training* toward the sampler. Both are true and they are not symmetric; §8.1 should record
the asymmetry rather than discover it.

### Cross-cutting: distillation, and the size of the effect R4 is hunting

**Every parallel-decoding result in this literature that beats an AR baseline either uses
sequence-level distillation or explicitly says it does not.** `ghazvininejad2019maskpredict` Table 6:
the same CMLM trained on **raw** targets loses **2.4 BLEU at T = 10 and 7.4 BLEU at T = 1** against
the distilled version. Distillation exists to collapse the multi-modal target distribution that
conditional-independence decoding cannot represent — and SCMD trains on raw, human-written mathlib
proofs, which is that distribution. **R4 should record which side of that line it is on**, because
"MDM beats AR on raw targets" is a strictly harder claim than the one this literature established.

**The clean counterexample is `zheng2024rdm` Table 1, and it is the nearest published analogue to
R4's shape** (methodology is Tier G.5's; this is the datapoint). Reparameterised **absorbing-state
discrete diffusion**, conditional encoder-decoder at transformer-base, **no knowledge distillation**,
25 iterations: **34.49 / 33.99 / 27.59** on IWSLT14 DE-EN / WMT16 EN-RO / WMT14 EN-DE, against a
matched autoregressive transformer-base's **34.51 / 34.16 / 27.53** — dead heat on two, a **0.06 BLEU
win** on the third, and 2.3–2.6 BLEU above the distilled CMLM. **The margin is ≤ 0.1 BLEU**, which is
the sobering part: it is far inside what `card2020power` and `miller2024errorbars` (both held) would
require a stated eval size and seed count for. R4's pass@1 gate should be sized against an effect of
that magnitude, not against a hoped-for landslide.

**And a hazard for the gate's metric choice.** `gong2023diffuseq` §4.2 finds seq2seq diffusion
"significantly outperforms 4 AR baselines in terms of sentence-level diversity" while conceding
"there is still room for improvement … in diffusion models' token-level choice". If that shape holds,
**a diffusion prover's advantage over a matched AR baseline appears faster at k > 1 than at k = 1**,
and R4 gates on **pass@1** — the metric this literature's diffusion models are weakest on. Not
recorded in §9.

### One thing to add that costs almost nothing

`chen2023analogbits` gives self-conditioning's recipe and its cost ceiling: concatenate the previous
`x̃0` estimate, zero it 50% of the time in training, do not backpropagate through it, "**less than
25%**" extra training time and negligible sampling cost. **In a masked diffusion the mechanism is
already half-present** — an unmasked position *is* a committed prediction — so what self-conditioning
would restore is the previous step's *soft* prediction at positions that are **still masked**. That is
the quantity `peng2025pathplanning` and `wang2025remdm` (both held) exploit by other means, and
**no source in the library ablates it for a masked diffusion**. If it is ever adopted, note the
warning: Analog Bits reports 400 sampling steps giving "drastically worse sample quality" than 100
because of how self-conditioning interacts with the schedule, so the 32-vs-64-step ablation would
have to be re-run rather than carried over.

---

## Searched and rejected

| candidate | why not |
|---|---|
| `sahoo2025duality` — The Diffusion Duality / Duo (2506.10892, ICML 2025) | Fetched and title-page verified, then rejected and **the PDF deleted** to avoid an orphan. Its curriculum learning and consistency distillation are specific to **uniform-state** diffusion via the Gaussian↔uniform duality; SCMD is absorbing-state, where the duality does not hold. |
| `gat2024discreteflow` — Discrete Flow Matching (2407.15595, NeurIPS 2024) | Verified real. Validated at 1.7B on code generation. Its generalisations (arbitrary source distributions, corrector sampling) do not move an SCMD spec line that `wang2025remdm` / `peng2025pathplanning` (both held) do not already cover. |
| DAEDAL — Beyond Fixed: Training-Free Variable-Length Denoising (2508.00819) | **Fetched, title-page verified, then rejected and the PDF deleted** to avoid an orphan. It solves dynamic length *expansion*, which a fixed `Ly = 384` canvas cannot use; its EOS-confidence-signals-length diagnostic is subsumed by `kim2025rainbowpadding` §4. |
| GLAT — Glancing Transformer (2008.07905, ACL 2021) | Curriculum masking driven by the model's own first-pass predictions — i.e. precisely the confidence-aligned training `kim2026confidenceshortcut` measures as harmful. Also a training-schedule surface, which is agent D's. |
| Re-evaluating Confidence Remasking in MDLMs (2606.12232) | Overlaps `wang2025remdm` (held) on the remasking axis; the corrective is interesting but C3's repair rounds are already sourced. Deferred rather than rejected. |
| SeqDiffuSeq (2212.10325) | Encoder-decoder continuous text diffusion with a token-level adaptive schedule. Its conditioning findings are `gong2023diffuseq`'s and its noise-scale findings are `ye2024dinoiser`'s, both better measured. |
| 2026 dLLM sampler preprints — Beyond Confidence (2512.02044), attention-discounted adaptive sampler (2606.10829), lookahead unmasking (2511.05563), information-gain sampling (2602.18176), confidence-aware calibration (2512.07173) | All inference-time sampler variants evaluated on ≥7B instruction-tuned dLLMs. `benhamu2025ebsampler` is the best-argued, has an error analysis rather than a heuristic, and is the only one with a from-scratch small-model arm. |
| Guo et al., On Calibration of Modern Neural Networks (2017) | General classifier calibration; nothing about two-head softmaxes, MDM decoding order, or generation. Would not answer (e). |
| DiffRetriever (2605.07210), Self-Augmenting Retrieval for Diffusion LMs (2606.06474) | Retrieval *with* a dLLM as the retriever/reader. SCMD's pointer head is inside the output softmax; different problem. |
| `see2017pointergen`, `merity2017pointersentinel` | Already held (Tier C, R9). |
| Frequency-informed MDM training (2509.05056), cluster-level parallel decoding (2605.29607) | Skimmed; the granularity axis is better covered by `li2026granularity` and the parallel-commitment axis by `benhamu2025ebsampler`. |

---

## Handoffs

**1. `raffel2020t5` — objective-ablation addendum (agent A owns the note).** A sibling created
`references/notes/raffel2020t5.md` for the architecture surface mid-pass, so I did not touch it. Its
§3.3.3/§3.3.4 content is load-bearing for `p_tac` and is not in the note. Ready to paste as a new
section; **all four quote fragments were verified against `pdf/1910.10683.pdf` with the
`test_refs_quotes.py` normaliser (0 failing)**:

> ### Addendum — §3.3.3/§3.3.4, the unsupervised-objective ablations (Tier G.3)
>
> > "The approach we have used so far makes an i.i.d. decision for each input token as to whether to
> > corrupt it or not. When multiple consecutive tokens have been corrupted, they are treated as a
> > "span" and a single unique mask token is used to replace the entire span." — §3.3.4
>
> > "Since we are using an i.i.d. corruption strategy, it is not always the case that a significant
> > number of corrupted tokens appear consecutively. As a result, we might obtain additional speedup
> > by specifically corrupting spans of tokens rather than corrupting individual tokens in an i.i.d.
> > manner." — §3.3.4
>
> #### Table 7 — span length sweep, 15% corruption throughout
>
> | span length | GLUE | CNNDM | SQuAD | SGLUE | EnDe | EnFr | EnRo |
> |---|---|---|---|---|---|---|---|
> | Baseline (i.i.d.) | 83.28 | 19.24 | 80.88 | 71.36 | 26.98 | 39.82 | 27.65 |
> | 2 | **83.54** | 19.39 | **82.09** | 72.20 | 26.76 | **39.99** | 27.63 |
> | 3 | 83.49 | **19.62** | 81.84 | **72.53** | 26.86 | 39.65 | 27.62 |
> | 5 | 83.40 | 19.24 | 82.05 | 72.23 | 26.88 | 39.40 | 27.53 |
> | 10 | 82.85 | 19.33 | 81.84 | 70.44 | 26.79 | 39.49 | 27.69 |
>
> **Span length 10 is worse than i.i.d. token corruption** on GLUE (82.85 vs 83.28) and SuperGLUE
> (70.44 vs 71.36), while 2–3 beat it on both. SCMD's masking unit is a whole Lean tactic and its
> token length is unmeasured; if the median is ≥10 ms16k tokens, `p_tac`'s span half runs at the
> length T5 measured turning negative. See `joshi2020spanbert`, `lewis2020bart`, `tay2023ul2`,
> `levine2021pmimasking`, `li2026granularity`.
>
> #### Table 6 — corruption rate at fixed span geometry
>
> | rate | GLUE | CNNDM | SQuAD | SGLUE | EnDe | EnFr | EnRo |
> |---|---|---|---|---|---|---|---|
> | 10% | 82.82 | 19.00 | 80.38 | 69.55 | 26.87 | 39.28 | 27.44 |
> | 15% | **83.28** | 19.24 | 80.88 | **71.36** | 26.98 | 39.82 | **27.65** |
> | 25% | 83.00 | 19.54 | **80.96** | 70.48 | **27.04** | 39.83 | 27.47 |
> | 50% | 81.27 | 19.32 | 79.80 | 70.33 | 27.01 | **39.90** | 27.49 |
>
> > "Overall, we find that the corruption rate had a limited effect on the model's performance. The
> > only exception is that the largest corruption rate we consider (50%) results in a significant
> > degradation of performance on GLUE and SQuAD." — §3.3.3
>
> This is **not** an argument against SCMD's mask-rate range — a diffusion objective must train
> across all rates — but it is evidence that the high-rate regime is where a denoiser's downstream
> quality falls off. `tay2023ul2`'s Var-H reproduces the collapse; `wettig2023masking` (held)
> disagrees with both. Three sources, three regimes, no consensus.

**2. `lewis2020bart` — architecture half available to agent A.** I created the note for the §4
objective ablation only. Its §2.1 architecture content (6+6 encoder-decoder, GeLU, `N(0, 0.02)` init,
"roughly 10% more parameters than the equivalently sized BERT") is quoted there and may be what agent
A wants for the encoder-decoder surface. **Append a section; do not create a second note.**

**3. Agent D (optimiser/schedule/EMA/numerics).** Nothing in this pass belongs to you outright, but
two items touch your surface and are recorded in my notes rather than yours:
- `jia2025stablemdm` (already held) plus the Binomial arithmetic in `ye2024dinoiser`'s note make the
  `t` floor a **gradient-variance** question. If you are sizing grad-clip or LR warmup against
  gradient-norm spikes, the floor is a plausible source.
- `chen2023analogbits`' self-conditioning costs "less than 25%" extra training time. If it is ever
  adopted, the §5.4 throughput budget moves.

**4. Not a sibling handoff — an engineering one for P4.** `kim2025rainbowpadding`'s remedy (seven
cyclic distinct pad symbols) is a change to `scmd/tok`'s special-token set, which changes
`tokenizer_id` and therefore `corpus_id`. It is **P4-or-never**, and it should be decided before the
pilot runs rather than after R10 fires.

**5. Merge-surface checklist.** Beyond `INDEX.md`, `scmd.bib` and `CLAUDE.md`, these 14 keys must
also land in **`whitepaper.md` Appendix B** (rows above) or
`test_refs_library.test_appendix_b_carries_the_same_key_set` goes red; and
`.githooks/large-allowlist`'s "N PDFs, ~M MB" comment must be updated (both sides of that assertion
are derived from the filesystem, so recount rather than add). **This pass leaves exactly 14 new PDFs
in `references/pdf/`, one per new key.** `1910.10683.pdf` (T5) was fetched by this pass but is
claimed by the sibling's `raffel2020t5` entry and is not counted here; `2508.00819.pdf` (DAEDAL) and
`2506.10892.pdf` (Duality) were fetched, title-page verified, rejected and **deleted**, so no orphan
is left behind.

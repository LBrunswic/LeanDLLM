# Tier G.3 third pass — diffusion-LM hyperparameters (2026-08-03)

13 new entries on distillation and the matched comparison, self-conditioning, masking granularity and
corruption type, decoding order, and the `t` distribution. Every quote in every note was checked
against the archived PDF with `test_refs_quotes.py`'s own normaliser before the note shipped:
**119 fragments, 0 failing.** Two near-misses were caught and corrected during that check — a `×`
inside a DDPD quote (the PDF's multiplication sign does not normalise to my `x`), and a
DiffusionBERT sentence that `pdftotext` splits across a figure caption in *both* extraction modes.

**One provenance exception, flagged loudly rather than buried:** `singh2023codefusion`'s arXiv
version is **withdrawn** (the notice concerns an unsourced third-party parameter-count conjecture in
its baseline table, not the diffusion results). `pdf/2310.17680.pdf` is therefore the **EMNLP 2023
version of record from the ACL Anthology**. It is the only PDF in the library whose bytes did not
come from arXiv. The note says so in a box at the top. **If the maintainer would rather not carry
that exception, drop the entry — the finding it carries is restated in `## Findings` §1 and survives
without it.**

---

## Bib entries

```bibtex
@inproceedings{zhou2020understanding,
  title        = {Understanding Knowledge Distillation in Non-autoregressive Machine Translation},
  author       = {Chunting Zhou and Jiatao Gu and Graham Neubig},
  booktitle    = {ICLR 2020},
  year         = {2020},
  eprint       = {1911.02727},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1911.02727}
}

@inproceedings{huang2022datransformer,
  title        = {Directed Acyclic Transformer for Non-Autoregressive Machine Translation},
  author       = {Fei Huang and Hao Zhou and Yang Liu and Hang Li and Minlie Huang},
  booktitle    = {ICML 2022},
  year         = {2022},
  eprint       = {2205.07459},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2205.07459}
}

@inproceedings{singh2023codefusion,
  title        = {CodeFusion: A Pre-trained Diffusion Model for Code Generation},
  author       = {Mukul Singh and Jos{\'e} Cambronero and Sumit Gulwani and Vu Le and Carina Negreanu and Gust Verbruggen},
  booktitle    = {EMNLP 2023},
  year         = {2023},
  eprint       = {2310.17680},
  archivePrefix= {arXiv},
  note         = {arXiv version withdrawn by the authors; archived PDF is the ACL Anthology version of record},
  url          = {https://aclanthology.org/2023.emnlp-main.716/}
}

@article{cardei2026selfcond,
  title        = {Simple Self-Conditioning Adaptation for Masked Diffusion Models},
  author       = {Michael Cardei and Huu Binh Ta and Ferdinando Fioretto},
  journal      = {arXiv preprint arXiv:2604.26985},
  year         = {2026},
  eprint       = {2604.26985},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2604.26985}
}

@inproceedings{liu2025ddpd,
  title        = {Think While You Generate: Discrete Diffusion with Planned Denoising},
  author       = {Sulin Liu and Juno Nam and Andrew Campbell and Hannes St{\"a}rk and Yilun Xu and Tommi Jaakkola and Rafael G{\'o}mez-Bombarelli},
  booktitle    = {ICLR 2025},
  year         = {2025},
  eprint       = {2410.06264},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2410.06264}
}

@article{frkovic2026remasking,
  title        = {Re-evaluating Confidence Remasking in Masked Diffusion Language Models},
  author       = {Stipe Frkovic and Metod Jazbec and Dan Zhang and Christian A. Naesseth and Ilija Bogunovic and Eric Nalisnick},
  journal      = {arXiv preprint arXiv:2606.12232},
  year         = {2026},
  eprint       = {2606.12232},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2606.12232}
}

@article{huang2026uncode,
  title        = {Empirical Analysis of Decoding Biases in Masked Diffusion Models},
  author       = {Pengcheng Huang and Tianming Liu and Zhenghao Liu and Yukun Yan and Shuo Wang and Tong Xiao and Zulong Chen and Maosong Sun},
  journal      = {arXiv preprint arXiv:2508.13021},
  year         = {2026},
  eprint       = {2508.13021},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2508.13021}
}

@inproceedings{he2023diffusionbert,
  title        = {DiffusionBERT: Improving Generative Masked Language Models with Diffusion Models},
  author       = {Zhengfu He and Tianxiang Sun and Kuanning Wang and Xuanjing Huang and Xipeng Qiu},
  booktitle    = {ACL 2023},
  year         = {2023},
  eprint       = {2211.15029},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2211.15029}
}

@inproceedings{clark2020electra,
  title        = {ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators},
  author       = {Kevin Clark and Minh-Thang Luong and Quoc V. Le and Christopher D. Manning},
  booktitle    = {ICLR 2020},
  year         = {2020},
  eprint       = {2003.10555},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2003.10555}
}

@article{nie2026illada,
  title        = {Improved Large Language Diffusion Models},
  author       = {Shen Nie and Qiyang Min and Shaoxuan Xu and Zihao Huang and Yuxuan Song and Yong Shan and Yankai Lin and Wayne Xin Zhao and Chongxuan Li and Ji-Rong Wen},
  journal      = {arXiv preprint arXiv:2606.25331},
  year         = {2026},
  eprint       = {2606.25331},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2606.25331}
}

@article{yao2026prediff,
  title        = {PreDiff-LM: Pretrained Discrete Masked Diffusion Language Modeling with Hybrid Attention},
  author       = {Zhengtao Yao and Runhao Li and Xupeng Chen and Jiayi Cheng and Chenqian Le and Michael Yue and Jesson Wang and Siheng Wang and Guang Yang and Haoyan Xu and Chenhao Wei and Zhengqing Yuan and Youran Shen and Yanfang Ye and Junhao Dong},
  journal      = {arXiv preprint arXiv:2607.25157},
  year         = {2026},
  eprint       = {2607.25157},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2607.25157}
}

@inproceedings{piskorz2026masks,
  title        = {Masks Can Be Distracting: On Context Comprehension in Diffusion Language Models},
  author       = {Julianna Piskorz and Cristina Pinneri and Alvaro H. C. Correia and Motasem Alfarra and Risheek Garrepalli and Christos Louizos},
  booktitle    = {ICML 2026},
  year         = {2026},
  eprint       = {2511.21338},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2511.21338}
}

@article{catruna2026induction,
  title        = {Induction in Both Directions: A Mechanistic Analysis of In-Context Learning in Masked Diffusion Language Models},
  author       = {Andy Catruna and Emilian Radoi},
  journal      = {arXiv preprint arXiv:2607.15893},
  year         = {2026},
  eprint       = {2607.15893},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2607.15893}
}
```

---

## INDEX rows

Append to `### Tier G.3 — Diffusion-LM hyperparameters` in `references/INDEX.md`.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `cardei2026selfcond` | Simple Self-Conditioning Adaptation for Masked Diffusion Models | arXiv preprint (University of Virginia), Jun 2026 · 2604.26985 | whitepaper §5/§6 — the first ablation of self-conditioning *inside* an absorbing-mask MDM: 44.7–49.1% generative perplexity at multi-step budgets, 0.63 test PPL; and Analog Bits' 50% dropout captures under a third of it in the post-training regime | [pdf](pdf/2604.26985.pdf) |
| `catruna2026induction` | Induction in Both Directions: A Mechanistic Analysis of In-Context Learning in Masked Diffusion Language Models | arXiv preprint (POLITEHNICA Bucharest), Jul 2026 · 2607.15893 | whitepaper §5.3/R9 — the only mechanistic study of copy circuits in an absorbing-mask DLM: the circuit forms, it is **local**, and at matched visibility it does not beat the AR one; plus causal evidence for an implicit timestep | [pdf](pdf/2607.15893.pdf) |
| `clark2020electra` | ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators | ICLR 2020 · 2003.10555 | whitepaper §6 — the isolation of "corrupt with a plausible token instead of `[MASK]`" (**+0.2 GLUE**) from "define the loss over all positions" (+2.1–2.6), which is what a masked-diffusion NELBO cannot have | [pdf](pdf/2003.10555.pdf) |
| `frkovic2026remasking` | Re-evaluating Confidence Remasking in Masked Diffusion Language Models | arXiv preprint (UvA-Bosch Delta Lab), Jun 2026 · 2606.12232 | **C3** — the negative control on training-free remasking: 75–95% of remasked positions are re-predicted to the *same* token, so the binding constraint on repair is proposal, not detection; §8.1 — pass@1 +2.6% shrinking to +0.7% at pass@64 | [pdf](pdf/2606.12232.pdf) |
| `he2023diffusionbert` | DiffusionBERT: Improving Generative Masked Language Models with Diffusion Models | ACL 2023 · 2211.15029 | whitepaper §5/§6 — the timestep input measured on a **from-scratch** absorbing diffusion (D3PM 82.34 → 125.15 PPL without it) against a pretrained one that *improves*; and the spindle schedule, masking as a function of per-token entropy | [pdf](pdf/2211.15029.pdf) |
| `huang2022datransformer` | Directed Acyclic Transformer for Non-Autoregressive Machine Translation | ICML 2022 · 2205.07459 | **R4** — the second independent no-distillation parity result, with three seeds and stated σ; and the price: strip the beam search and the raw-data gap goes 0.32 → 1.58 BLEU | [pdf](pdf/2205.07459.pdf) |
| `huang2026uncode` | Empirical Analysis of Decoding Biases in Masked Diffusion Models (UNCODE) | arXiv preprint (Northeastern University China / Tsinghua), v3 Jan 2026 · 2508.13021 | whitepaper §8.1/R5/R9 — *trivial token bias*: confidence decoding commits easy tokens at 40% against an AR baseline's 20%, and suppressing them improves accuracy monotonically; plus the boundary-first commitment order and an 18.8-point loss to semi-AR on sequential reasoning | [pdf](pdf/2508.13021.pdf) |
| `liu2025ddpd` | Think While You Generate: Discrete Diffusion with Planned Denoising | ICLR 2025 · 2410.06264 | whitepaper §8.1/R5/R9 — the structural answer to decoding order under a heterogeneous label space: a **scalar planner logit per position**, derived from the ELBO rather than read off the generative softmax; and Remark 3.2, the formal statement of why masked diffusion cannot repair itself (**C3**) | [pdf](pdf/2410.06264.pdf) |
| `nie2026illada` | Improved Large Language Diffusion Models (iLLaDA) | arXiv preprint (Renmin University / ByteDance Seed), Jun 2026 · 2606.25331 | whitepaper §6/§8.1 — the recipe of record for from-scratch masked diffusion at 8B/12T: SCMD's `1/t` NELBO weight unchanged, **`t ~ U[0,1]` with no floor**, warmup→2e-4 constant→cosine 5e-6, AdamW wd 0.1, tied head, GQA; and variable-length generation as the deployed answer to R10 | [pdf](pdf/2606.25331.pdf) |
| `piskorz2026masks` | Masks Can Be Distracting: On Context Comprehension in Diffusion Language Models | ICML 2026 · 2511.21338 | whitepaper §6/§5.1 — MDLM locality bias traced to the **`1/t` weight itself**, and mask tokens measured as active distractors: a from-scratch 8B loses 23–27 points to appended masks against 3–10 for an equal-length ordinary-token control | [pdf](pdf/2511.21338.pdf) |
| `singh2023codefusion` | CodeFusion: A Pre-trained Diffusion Model for Code Generation | EMNLP 2023 (oral) · 2310.17680 | **R4** — the metric hazard on **code** at **75M**: a diffusion model 1.8 points behind the best AR system at top-1 and 4.5 ahead at top-5, a 6.3-point swing from `k` alone. *Archived PDF is the ACL version; the arXiv version is withdrawn* | [pdf](pdf/2310.17680.pdf) |
| `yao2026prediff` | PreDiff-LM: Pretrained Discrete Masked Diffusion Language Modeling with Hybrid Attention | arXiv preprint (USC / NYU / Columbia / Berkeley), Jul 2026 · 2607.25157 | **R4** — a third matched AR-vs-diffusion comparison at equal scale (AR 18.9 vs diffusion 28.7 PPL at 355M) whose gap **narrows with scale**, 14.1 points at Small to 2.0 at Large; **R11** — the AR-init multiplier, 8K steps vs ~350K | [pdf](pdf/2607.25157.pdf) |
| `zhou2020understanding` | Understanding Knowledge Distillation in Non-autoregressive Machine Translation | ICLR 2020 · 1911.02727 | **R4** — the raw-target penalty measured across seven parallel decoders at once, falling **8.88 → 1.35 BLEU** as the decoder gains refinement passes; and `C(d)`, a computable corpus-complexity metric for the multi-modality KD exists to remove | [pdf](pdf/1911.02727.pdf) |

---

## CLAUDE.md rows

Append to the **Tier G.3 — Diffusion-LM hyperparameters** table in `CLAUDE.md`'s `### Index`.

| key | paper | substantiates | local |
|---|---|---|---|
| `cardei2026selfcond` | Simple Self-Conditioning Adaptation for MDMs | §5/§6 — the first self-conditioning ablation inside a masked diffusion: 45% generative PPL, 0 likelihood; Analog Bits' λ = 0.5 captures under a third of it | [notes](references/notes/cardei2026selfcond.md) · [pdf](references/pdf/2604.26985.pdf) |
| `catruna2026induction` | Induction in Both Directions | §5.3/R9 — the copy circuit forms in an MDM, is **local**, and at matched visibility does not beat AR; implicit timestep computed at layer 0 | [notes](references/notes/catruna2026induction.md) · [pdf](references/pdf/2607.15893.pdf) |
| `clark2020electra` | ELECTRA | §6 — plausible-token corruption instead of `[MASK]` is worth **+0.2 GLUE**; the 2.6 points is the all-positions loss support a diffusion NELBO cannot have | [notes](references/notes/clark2020electra.md) · [pdf](references/pdf/2003.10555.pdf) |
| `frkovic2026remasking` | Re-evaluating Confidence Remasking | **C3** — 75–95% of remasked positions come back the same token; repair is bounded by proposal, not detection | [notes](references/notes/frkovic2026remasking.md) · [pdf](references/pdf/2606.12232.pdf) |
| `he2023diffusionbert` | DiffusionBERT (spindle schedule) | §5/§6 — a from-scratch absorbing diffusion **needs** its timestep input (125.15 vs 82.34 PPL); masking rate as a function of per-token entropy | [notes](references/notes/he2023diffusionbert.md) · [pdf](references/pdf/2211.15029.pdf) |
| `huang2022datransformer` | DA-Transformer | **R4** — no-KD parity replicated, with 3 seeds and σ; the parity needs a beam search, and without it the raw gap is 5× wider | [notes](references/notes/huang2022datransformer.md) · [pdf](references/pdf/2205.07459.pdf) |
| `huang2026uncode` | Decoding Biases in MDMs (UNCODE) | §8.1/R5/R9 — trivial-token bias 40% vs 20%; confidence loses 18.8 points to semi-AR on sequential reasoning and wins 21.6 on planning | [notes](references/notes/huang2026uncode.md) · [pdf](references/pdf/2508.13021.pdf) |
| `liu2025ddpd` | DDPD (planner + denoiser) | §8.1/R5/R9 — a scalar planner logit per position replaces confidence across a heterogeneous softmax; Remark 3.2 is C3's formal limit | [notes](references/notes/liu2025ddpd.md) · [pdf](references/pdf/2410.06264.pdf) |
| `nie2026illada` | iLLaDA (8B from-scratch MDM) | §6/§8.1 — the `1/t` weight and `t ~ U[0,1]` with no floor at 8B/12T; variable-length generation instead of a `<pad>` tail | [notes](references/notes/nie2026illada.md) · [pdf](references/pdf/2606.25331.pdf) |
| `piskorz2026masks` | Masks Can Be Distracting | §6/§5.1 — locality bias traced to the `1/t` weight; appended masks cost a from-scratch 8B 23–27 points against a 3–10 point control | [notes](references/notes/piskorz2026masks.md) · [pdf](references/pdf/2511.21338.pdf) |
| `singh2023codefusion` | CodeFusion | **R4** — on code at 75M, diffusion is 1.8 behind AR at top-1 and 4.5 ahead at top-5; the gate's metric is the one it is weakest on | [notes](references/notes/singh2023codefusion.md) · [pdf](references/pdf/2310.17680.pdf) |
| `yao2026prediff` | PreDiff-LM | **R4/R11** — AR 18.9 vs diffusion 28.7 PPL at 355M, gap narrowing 14.1 → 2.0 with scale; AR init is worth 44× in steps | [notes](references/notes/yao2026prediff.md) · [pdf](references/pdf/2607.25157.pdf) |
| `zhou2020understanding` | Understanding KD in NAT | **R4** — the raw-target penalty falls 8.88 → 1.35 BLEU with refinement passes; SCMD runs 32–64 | [notes](references/notes/zhou2020understanding.md) · [pdf](references/pdf/1911.02727.pdf) |

---

## whitepaper Appendix B rows

`test_refs_library.test_appendix_b_carries_the_same_key_set` asserts Appendix B's key set **equals**
the bib's, so these must land with the bib entries or the suite goes red. Suggested placement:
"Bounding, calibrating, or complicating the claims".

| work | key | relation |
|---|---|---|
| *Understanding Knowledge Distillation in Non-autoregressive MT* (1911.02727, ICLR 2020) | `zhou2020understanding` | the raw-target penalty is a function of **refinement passes**, not a constant: 8.88 BLEU for a single-pass decoder, 1.35 for a 3-pass one; and `C(d)`, a computable complexity metric for the multi-modality KD removes |
| *Directed Acyclic Transformer* (2205.07459, ICML 2022) | `huang2022datransformer` | no-KD parity with a matched AR baseline replicated independently — **but only with a sequential beam search**; without it the raw gap is 1.58 not 0.32. Three seeds, σ 0.05–0.25 BLEU |
| *CodeFusion* (2310.17680, EMNLP 2023) | `singh2023codefusion` | 75M diffusion on **code**: 1.8 behind the best AR at top-1, 4.5 ahead at top-5 — a 6.3-point swing from `k`, on the axis R4 gates |
| *Simple Self-Conditioning Adaptation for MDMs* (2604.26985) | `cardei2026selfcond` | self-conditioning is worth 44.7–49.1% generative perplexity in a masked diffusion and **0.63 test PPL** — invisible to likelihood; the 50% dropout recipe captures under a third of it post-training |
| *Think While You Generate / DDPD* (2410.06264, ICLR 2025) | `liu2025ddpd` | masked diffusion is a denoiser-only paradigm whose **fixed planner is optimal only under a perfect denoiser**; a scalar planner logit per position is the well-posed alternative to confidence across a heterogeneous softmax |
| *Re-evaluating Confidence Remasking in MDLMs* (2606.12232) | `frkovic2026remasking` | **75–95% of remasked positions are re-predicted to the same token** — C3's binding constraint is proposal, not detection; pass@1 +2.6% shrinks to +0.7% at pass@64 |
| *Empirical Analysis of Decoding Biases in MDMs* (2508.13021) | `huang2026uncode` | confidence decoding commits semantically trivial tokens at 40% against an AR baseline's 20%, and suppressing them improves accuracy monotonically; it also loses 18.8 points to semi-AR on sequential reasoning while winning 21.6 on planning |
| *DiffusionBERT* (2211.15029, ACL 2023) | `he2023diffusionbert` | a **from-scratch** absorbing diffusion without a timestep input goes 82.34 → 125.15 PPL, while a pretrained one *improves*: the time-agnostic results do not license dropping the embedding at SCMD's scale |
| *ELECTRA* (2003.10555, ICLR 2020) | `clark2020electra` | corrupting with a plausible token instead of `[MASK]` is worth **+0.2 GLUE**; supervising every position rather than the corrupted subset is worth +2.1–2.6, and a diffusion NELBO cannot have it |
| *Improved Large Language Diffusion Models / iLLaDA* (2606.25331) | `nie2026illada` | the largest from-scratch MDM keeps SCMD's `1/t` weight and samples `t ~ U[0,1]` with **no floor**; and answers R10 with variable-length generation rather than pad suppression |
| *PreDiff-LM* (2607.25157) | `yao2026prediff` | a third matched AR-vs-diffusion result at equal scale (18.9 vs 28.7 PPL) whose gap **narrows with scale**, 14.1 → 2.0 — SCMD's pilot is the worst size at which to grade on a likelihood metric |
| *Masks Can Be Distracting* (2511.21338, ICML 2026) | `piskorz2026masks` | MDLM locality bias attributed to the **`1/t` weight**, and mask tokens measured as distractors: 23–27 points lost in a from-scratch 8B against 3–10 for an ordinary-token control of equal length |
| *Induction in Both Directions* (2607.15893) | `catruna2026induction` | the copy circuit in an absorbing-mask DLM is **local** and, at matched context visibility, no better than the AR one — any diffusion advantage is bidirectional access, not better selection |

---

## Findings

### 1. The raw-target penalty is a function of refinement passes, and SCMD is at the good end — but the parity results are bought with search

The second pass's sharpest finding was that every parallel-decoding win either uses sequence-level KD
or says it does not, priced from one table. **It is now priced from seven decoders at once.**
`zhou2020understanding` Fig. 4 trains the same seven parallel decoders on real targets and on four
distilled variants; the raw-target penalty falls **monotonically with the number of refinement
passes**, not with parameters (InsT/MaskT/LevT are all 66M):

| decoder | passes | raw-target penalty (BLEU) |
|---|---|---|
| Vanilla NAT | 1 | **−8.88** |
| FlowSeq | 1 | −3.45 |
| iNAT / InsT | ≈log₂n | −4.82 / −4.76 |
| MaskT (CMLM) | 10 | −2.90 |
| LevT | ≈3 | −2.25 |
| LevT-big | ≈3 | −1.35 |

**SCMD runs 32–64 denoising steps** — an order of magnitude past MaskT's 10. This is the first
quantitative reason in the library to expect SCMD's no-distillation stance to cost *less* than
`ghazvininejad2019maskpredict`'s 2.4 BLEU rather than more, and it belongs beside R4 rather than
staying a hope. **It is also an extrapolation off the end of the measured range, and the penalty is
never zero in that table.**

`huang2022datransformer` supplies the independent replication the second pass wanted — 0.32 average
BLEU gap against a *retrained, stronger* AR baseline, on raw data, no KD. **But the parity is bought
with a beam search over DAG paths.** Strip it and the same trained model's raw gap is **1.58**
(greedy) or 1.22 (lookahead) — a 4–5× widening from the decoding rule alone. **SCMD's sampler is
search-free.** §9 should not read this literature's "NAT matches AR without KD" headlines as applying
to confidence-ordered parallel unmasking.

**And a hard number for R4's design.** DA-Transformer reports mean ± σ over three seeds: σ ≈
0.05–0.25 BLEU against arm-to-arm differences of 0.32–1.58. Signal-to-seed-noise in the closest
published analogue of R4 is **2–6×, not 50×**. With `wang2026blockwise`'s ≥3-seeds recommendation
(held) that becomes concrete: **a one-seed-per-arm R4 is not a decisive experiment.** Budget 3 seeds
× 2 arms in the pilot, or state explicitly that R4's verdict carries seed risk.

**Still open (question 1's second half):** nothing measures sequence-level KD's effect on a
non-autoregressive or diffusion model with **code or formal-language targets**. Searched directly.
`singh2023codefusion` is code and diffusion but runs no KD arm. `zhou2020understanding`'s `C(d)`
metric is computable over `corpus_v2` with an aligner and no Lean toolchain — **that is the cheapest
way to find out whether SCMD's target distribution is even multi-modal enough for KD to matter**, and
it can be run before the pilot.

### 2. The `1/t` weight is now implicated as the *cause* of a measured failure, and question (b) has a mechanism

The second pass left the `t = 0.001` floor as arithmetic plus a transposed DINOISER argument. Three
things changed.

**(i) `piskorz2026masks` §4.2 names the `1/t` weight as the source of MDLM locality bias.** Verbatim:
the loss "is scaled by 1/p, where p is the probability of masking a token", so "training places
greater weight on cases where only few tokens are masked—scenarios where nearby context is usually
sufficient for prediction", and they hypothesise "this encourages MDLMs to rely on nearby context".
Measured consequence: an 8B from-scratch MDM's accuracy depends strongly on how near the relevant
information sits to the target. **SCMD's entire architecture exists to make the decoder read a
distant, permutation-invariant premise set through cross-attention. Its loss weight is the one that
most rewards ignoring distant context.** This is a hypothesis in the source, not an ablation — but it
now joins `ye2024dinoiser` (low noise ⇒ the model stops consulting the source), `jia2025stablemdm`
(low-`t` gradient variance) and `clark2020electra` (supervised-position count is the dominant
sample-efficiency lever). **Four independent mechanisms, one direction.**

**(ii) The answer to "should the `t` floor move?" is already in a HELD source and nobody noticed.**
`arriola2025blockdiffusion` **§5.2 is titled "Clipped Schedules for Low-Variance Gradients"** and
proposes sampling `1 − α_t ∼ U[β, ω]`, learning β and ω during training by directly minimising the
variance of the NELBO estimator; Table 2 shows that variance correlates with test perplexity and that
a **unique optimal clipping exists for each block size**, with candidates like `U[0, .5]`, `U[.3, .8]`
and `U[.5, 1]`. **SCMD's `t ~ U(0.001, 0.999)` is a clipped schedule with the clipping switched off.**
This is a "read the note you already have" finding: `references/notes/arriola2025blockdiffusion.md`
should record §5.2 (it currently carries the gradient-variance point without the clipped-schedule
remedy), and §8.1's floor should be restated as **a variance control with an unoptimised parameter**,
not a division guard.

**(iii) The counterweight, stated fairly.** `nie2026illada` trains an 8B MDM from scratch on 12T
tokens with `t ~ U[0, 1]` — **no floor at all** — and the `1/t` weight unchanged, and reports no
instability. The reconciliation is almost certainly batch size: at 8B the degenerate low-`t` draws
average out within a step; SCMD's effective batch is 64 examples, and `jia2025stablemdm`'s own result
is that the stratified-`t` benefit is largest at small batch. **That reconciliation is a hypothesis
and should be labelled as one.**

**Actionable at P4, cheap, and now doubly motivated:** log cross-attention mass into the encoder
memory as a function of `t` during the pilot. Two independent papers predict it is near-zero at low
`t`.

### 3. 384 mask tokens is a risk nobody priced, and it reproduces across three orders of magnitude

Question (d) — "a large encoder memory that is never corrupted" — was a pure negative in the second
pass. It is now partly answered, from the *other* side of the cross-attention boundary.

`piskorz2026masks` appends mask tokens to a prompt and measures comprehension. **LLaDA-8B, trained
from scratch, loses 23 (base) and 27 (instruct) percentage points**; the control — appending the same
number of an ordinary repeated token — costs 3 and 10. Dream-7B, initialised from an AR checkpoint,
loses only 6–8, and the authors attribute the difference to mask tokens being "less integral" to a
model whose weights were learned without them. **SCMD trains from scratch and its decoder carries up
to 384 mask positions.** Gradient attribution (Table 1) shows mask tokens dominate the prediction's
gradient over both local and global context in every model.

`catruna2026induction` reproduces the same intervention at attention-only toy scale: local context
held fixed, distant masks added, prediction entropy rises **0.29–0.45 nats**. Two papers, ~three
orders of magnitude apart, same sign.

The proposed mechanism is distribution shift — "during training, random noising rarely produces long
unmasked prefixes followed by large contiguous mask spans". **SCMD's confidence-ordered sampler
produces exactly those states by construction, and i.i.d. Bernoulli masking never trains for them.
`p_tac`'s span half partially closes that gap — which is a new argument for tactic-granular masking
the whitepaper does not make.**

The measured range stops at ~50 masks; SCMD's canvas is 384, so the magnitude does not transfer. The
direction does, and the remedy in the source (enforce invariance to mask count) is a fine-tuning
objective SCMD has no stage for.

### 4. Keep the timestep embedding — the "time-agnostic" results do not apply to a small from-scratch model

`he2023diffusionbert` Table 2 runs the time-agnostic ablation on two models and gets **opposite
signs**: D3PM **from scratch** goes 82.34 → **125.15** PPL without a time input (a 52% degradation),
while BERT-initialised DiffusionBERT *improves* (79.95 → 78.76) and reaches its best result at 63.78
with a spindle schedule and no time input. The authors' reading: a Transformer "trained from scratch
needs a specific time-aware module to model the reverse process".

`catruna2026induction` adds the mechanism: a linear probe recovers the global mask fraction from the
residual stream at **R² 0.82–0.91 after layer 0** in models given no timestep embedding, and patching
that direction causally shifts prediction entropy (13–88% of the low-to-high gap recovered). **The
model spends its first attention layer computing something it could have been handed** — at depth
1–3, a large fraction of the network.

**SCMD trains from scratch at 47M. `zheng2024timeagnostic` and `ou2024radd` (both held) describe what
a converged model *can* do, not what a small from-scratch model should be made to do. Any future
"the time input is provably redundant, drop it" simplification is pre-registered as prohibited for
the pretraining run.**

### 5. Question (e) has a structural answer — a scalar planner head — and the failure it avoids is now measured

Nobody measures confidence calibration across two heads sharing one softmax. That negative survives a
third round of searching. Two things flank it now.

**The structural answer.** `liu2025ddpd` factors the sampler into a **planner** — one scalar logit per
position, trained from the ELBO on a well-posed binary target ("is this position corrupted?") — and a
**denoiser** emitting the `S`-way distribution. **A scalar per position is comparable across positions
however heterogeneous the value distributions are.** SCMD's joint head asks the sampler to compare a
probability normalised over ~16k vocabulary entries with one normalised over 64 slots; a planner
logit sidesteps the comparison entirely and costs one extra output channel. And DDPD's *undertrained*
arm is the one describing SCMD: at 20k iterations separate planner+denoiser matched a denoiser-only
model at 750k. If a planner head is ever tried, **the pilot is where it is affordable**.

**The measured failure.** `huang2026uncode` names *trivial token bias*: greedy lowest-uncertainty
decoding selects semantically trivial high-frequency tokens at **~40% of commitments against an AR
baseline's ~20%**, and probabilistically suppressing them improves GSM8K accuracy **monotonically**.
That is the same shape as the vocab/pointer split — Lean delimiters and keywords are near-deterministic
given a partial proof, premise pointers are the actual proof-search decision. **This upgrades "R9
blocks R5" from a structural worry to a predicted, instrumentable behaviour**, and the instrument is
one line of logging in the pilot.

Same paper, and this is the part that should change §9: on one model, confidence decoding **loses
18.8 points to a semi-autoregressive decoder on sequential reasoning (59.1 vs 77.9) and wins 21.6 on
global planning (23.8 vs 2.2)**. `kim2025tokenordering`'s pro-confidence result is therefore bounded
by task type rather than contradicted. **A Lean proof is both** — selection over a presented set
(planning, where confidence wins) written as a dependency-ordered tactic chain (reasoning, where it
loses). §9's decoding-order ablation has no semi-autoregressive arm and should.

Third flank: `frkovic2026remasking` shows the *detector* is not the problem — WINO's confidence
approximation agrees with the exact leave-one-out oracle at ~100%. The problem is downstream.

### 6. C3's binding constraint is proposal, not detection — 75–95% of repairs are no-ops

`frkovic2026remasking` defines a **flip-flop**: a position is remasked and later re-predicted to the
same token. Along the entire Pareto frontier, flip-flops run **∼75–90% for LLaDA and ∼85–95% for
Dream**. `liu2025ddpd`'s Remark 3.2 is the formal reason: masked diffusion is a denoiser-only
paradigm whose fixed planner "is optimal under the assumption of a perfect denoiser, which rarely
holds in practice. When the denoiser makes errors, this approach does not provide a mechanism for
correcting those mistakes."

**SCMD's C3 is better off than these systems in one respect and no better in the other.** Its repair
is driven by a *Lean verifier*, so the detection half is solved externally and exactly. The proposal
half is untouched: a masked denoiser asked to redo a position mostly redoes it identically.
**§6's repair loop needs a pre-registered instrument — the fraction of verifier-flagged positions
whose re-decoded token differs — and if that fraction is small, C3 is not demonstrated no matter what
pass@1 does.** The fixes are training-time (`wang2025remdm`, `yu2026revise`, `zhang2026reflective`,
all held), which is exactly why those entries exist.

Cost note for §5.4: a repair round that changes nothing still costs a full forward pass, and the
paper reports its method reaching its best score at *lower* throughput than the baseline once
overhead is counted.

### 7. Self-conditioning is the largest effect-per-line-of-code in this pass, and it is invisible to likelihood

`cardei2026selfcond` is the masked-diffusion self-conditioning ablation the second pass asked for.
Generative perplexity on OWT: **87.64 → 44.59 at 128 steps (49.1%)**, 42.89 → 23.72 at 1000 (44.7%).
Test perplexity over the same models: **≤23.73 → ≤23.10**. Token entropy and both autoregressiveness
statistics unchanged, so the cheap explanations are ruled out.

Three readings for SCMD:
- **At 1 step it buys nothing** (4169 → 4060, inside the param-matched control). The effect is purely
  cross-step and its *relative* size is largest at the smallest multi-step budget measured (128).
  **SCMD samples at 32/64 — 2–4× below anything measured**, and `chen2023analogbits` (held) warns the
  other way, that self-conditioning interacts badly enough with the schedule that 400 steps was worse
  than 100. Any adoption re-opens the 32-vs-64 ablation rather than carrying it over.
- **The headline regime is post-training adaptation of a converged 262B-token backbone.** For
  from-scratch training the paper's own reasoning keeps Analog Bits' **λ = 0.5** dropout. So the
  P4-relevant claim is "measure it", not "always-on".
- **The gain is invisible to likelihood.** Third independent instance in the library (with
  `tay2022scale` for depth and `shi2025reweighted` for loss weighting). **Standing rule: §9's
  ablations must be read on generation metrics.** R4's choice of verified pass@1 is vindicated again.

### 8. `p_tac = 0.5` — the plausible-corruption arm is refuted cheaply, the span-vs-token question stays open

**Refuted:** `clark2020electra` Table 5 isolates the two variables at BERT-Base from scratch with
identical data and compute. Replacing `[MASK]` with a **plausible generator sample** and predicting
the original: **82.4 vs BERT's 82.2 — +0.2 GLUE, inside the noise.** Defining the loss over **all**
positions rather than the corrupted subset: **+2.1 to +2.6**. Agent D's `chen2026augmentation`
Finding 2 argues for plausible corruption on *repetition* grounds, a different and untested
mechanism; `liu2025ddpd` shows that under a diffusion objective it also imports a second learning
problem (detection) that needs a planner to solve. **Recommendation to P4: do not spend a pilot arm
on a uniform/plausible forward process. If the repetition argument is to be tested, test it as a
`chen2026augmentation`-style augmentation, not as a change to the forward process.**

The corollary is uncomfortable and belongs in §6: **the 2.6 points ELECTRA banked is the thing a
masked-diffusion NELBO structurally cannot have** — it is defined over masked positions by
construction, and the deficit is largest exactly where the mask rate is lowest. That is finding (2)'s
fourth mechanism.

**Still open:** no source, at any scale, ablates **span-vs-token corruption under a diffusion
objective**. Searched three times across two passes. The nearest neighbours remain
`joshi2020spanbert` / `lewis2020bart` / `tay2023ul2` / `raffel2020t5` (single-mask-rate MLM and
encoder-decoder denoising, all held) and `li2026granularity` / `chao2025mdmprime` (held, diffusion
but a different axis).

**A third source now says the schedule should not be uniform over positions.**
`he2023diffusionbert`'s spindle schedule gives each token its own `α_t` from its entropy, masking
informative tokens first so the reverse process is easy-first; the authors report perplexity improved
18% (D3PM) and 19% (DiffusionBERT). In Lean, tactic keywords are the low-entropy class and premise
names the high-entropy one, so spindle is the **training-side** counterpart of the sampling-side
trivial-token bias `huang2026uncode` patches. Computable over `corpus_v2` with a unigram count.
**Three sources (spindle, `li2026granularity`, `levine2021pmimasking`) and none supports a constant
`p_tac`; none contradicts the tactic as the unit.** The unsupported part is still the constant.

### 9. R4's metric hazard now has a code number, and the pilot is the worst scale for a likelihood gate

`singh2023codefusion`: on Python, a 75M diffusion model is **1.8 points behind** the best AR system at
top-1 and **4.5 ahead** at top-5 — a **6.3-point swing from `k` alone** on one pair of fixed models,
and it holds on all three languages. **§9 should pre-register pass@{1,3,5} on both arms** so the
shape is measured rather than inferred; `olausson2026twotemperatures` (held) already explains why
confidence-ordered unmasking sharpens that trade, and `frkovic2026remasking` (finding 6) shows
repair sharpens it further.

`yao2026prediff` adds a third matched AR-vs-diffusion result (AR 18.9 vs diffusion 28.7 PPL at 355M,
four seeds) with a scale trend: **the gap narrows from 14.1 points at Small to 2.0 at Large.** Same
direction as `ni2025superdata`'s later crossover for smaller models and `tay2022scale`'s
upstream/downstream inversion. **SCMD's 47M pilot is the worst size at which to compare the arms on
anything likelihood-shaped**, which is an independent argument that R4's gate must be verified pass@1
and never validation NELBO.

### 10. The pointer head is the project's largest untested mechanism, and three findings now converge on it

`catruna2026induction` is the only mechanistic study of copy circuits in an absorbing-mask DLM. Three
results, all pointed at §5.3:
- The circuit **forms**, built from previous-token and next-token heads feeding induction heads.
- **At matched context visibility it does not beat the AR model's.** The DLM's advantage comes
  entirely from seeing both sides of the target. **Transposed: any pointer-head advantage over the
  matched AR baseline should come from bidirectional canvas access, not from better selection** — a
  testable §9 prediction (a left-context-only diffusion arm should lose it) that costs only an
  attention-mask change.
- **The circuit is local.** With the ±2 neighbours protected the induction score survives 90%
  masking; with the neighbours masked it collapses from ~4.3 to ~0.5.

Put that beside `piskorz2026masks`' locality bias (finding 2) and `huang2026uncode`'s
positional-attention-driven boundary bias (finding 5), and **three independent findings say an MDLM's
context use is local while SCMD's architecture requires it to be global** — the pointer must reach
across cross-attention into a permutation-invariant memory with no positional cue at all. §5.3 treats
the pointer head as a modelling detail. It is the mechanism the whole design rests on and nothing in
the library measures it directly (searched four times across three passes).

### 11. Small things worth not rediscovering

- **`nie2026illada` ships SCMD's `1/t` weight at 8B/12T, unchanged.** That is a *practice* datapoint
  against `shi2025reweighted`'s measurement that the ELBO weighting is dominated by five alternatives
  on FID. Both can be true. **P4 should not treat "drop the `1/t`" as a free win**; if the weighting
  moves, it moves in a pre-registered arm.
- **iLLaDA ties input embedding and LM-head at 8B, reversing LLaDA's untied choice** in the same
  model family. SCMD's output softmax is a *joint* `[vocab ; pointer]` head, so the tie is already
  only half a tie.
- **iLLaDA masks the SFT prompt too** — "prompt tokens, response tokens, and `|EOS|` tokens may all
  be masked" — the opposite of SCMD's uncorrupted encoder memory and of `fujinuma2026infilling`
  (held). Not ablated, so it is a live disagreement rather than evidence.
- **Variable-length generation is the deployed answer to R10** (iLLaDA appends a mask block, decodes,
  extends if no `|EOS|`). With `kim2025rainbowpadding` and `kim2025flexmdm` (both held) that is
  **three sources converging: the fixed `Ly = 384` canvas with a passive `<pad>` tail is the weakest
  line in §6, and it is P4-or-never because it changes the tokenizer's special-token set and
  therefore `corpus_id`.**
- **`yao2026prediff` puts a number on R11**: AR initialisation reaches the same perplexity in **8K
  steps vs ~350K**, 24 GPU-hours vs 480. R11's threat is to the method's *novelty*, not to SCMD's
  results — but §10 should say so with the number.

---

## Searched and rejected

| candidate | why not |
|---|---|
| Deep Encoder, Shallow Decoder (2006.10369) | **Not rejected — claimed by a sibling** as `references/notes/kasai2021deepshallow.md` (PDF fetched at 03:50). It is an architecture/layer-allocation paper and the sibling is the right owner. Its Tier G.3-relevant half — the AR baseline in NAT comparisons was under-tuned in three specific ways — is in `## Handoffs`. **I did not create the note and did not touch the PDF.** |
| Looped Diffusion Language Models (2605.26106) | Assigned to me in the brief; **a sibling fetched it at 03:51 and has claimed it** as `references/notes/lee2026loopmdm.md`. It is a depth/looping architecture result. Not duplicated here. The framing note in `## Handoffs` still applies: its MDM-specific depth result bears on the second pass's "SCMD is too shallow" conclusion. |
| Attention-discounted adaptive sampler (2606.10829) | Handed to me by agent D with a *new* reason (a stated pretraining recipe) over the second pass's rejection. **The new reason does not hold**: the four recipe-bearing candidates were checked and the recipe agent D described (warmup→2e-4 constant→cosine 5e-6, AdamW wd 0.1) is **iLLaDA's** (`nie2026illada` §2.1), which is taken. 2606.10829 remains what the second pass called it — an inference-time sampler variant on ≥7B instruction-tuned dLLMs — and `benhamu2025ebsampler` (held) plus `huang2026uncode` cover the axis better. Rejected again; **PDF not fetched, so no orphan.** |
| PreDiff-LM (2607.25157) | **Taken**, but it is the weakest entry in this pass and the merge should know why it is in: it is the *third* matched AR-vs-diffusion comparison at equal scale and the only measurement of the AR-init convergence multiplier besides `gong2025diffullama` (held). Its own contribution (hybrid causal/bidirectional attention) does not transfer to a from-scratch encoder-decoder and the note says so. |
| Frequency-Informed MDM Training (2509.05056) | Rejected by the second pass, re-surfaced by a granularity search. Its POS-tag/entropy masking comparison is now covered better by `he2023diffusionbert`'s spindle schedule, which is the same idea measured three years earlier with a cleaner two-model control. |
| Imputer / Non-Autoregressive MT with Latent Alignments (2004.07437) | Its raw-vs-distilled numbers are already in `huang2022datransformer`'s Table 1 (Raw 25.0 / KD 28.2), and its CTC alignment machinery has no SCMD analogue. Nothing added that the two taken KD entries do not carry. |
| GLAT / Glancing Transformer (2008.07905) | Rejected again for the second pass's reason (confidence-aligned training, which `kim2026confidenceshortcut` measures as harmful) — and it also appears in `huang2022datransformer`'s Table 1 as a baseline, which is enough. |
| DiffRetriever (2605.07210), Adaptive Guidance for Retrieval-Augmented Masked Diffusion (2603.17677) | Retrieval *using* a dLLM, or guidance over retrieved documents. SCMD's pointer head is inside the output softmax and its premises are given, not retrieved. Same rejection as the second pass, re-confirmed against a new search. |
| Soft-Masked Diffusion LMs (2510.17206 / 2304.04746), Loopholing Discrete Diffusion (2510.19304), CANDI (2510.22510), Residual Context DLMs | All change the *state space* of the forward process (soft masks, deterministic latent bypasses, hybrid discrete-continuous). Each is a different model, not a hyperparameter SCMD can set, and `cardei2026selfcond` §2 already summarises the family and why its post-training variant is the cheap member. |
| Sequence-Level Knowledge Distillation (Kim & Rush, EMNLP 2016) | The origin of seq-KD, but `zhou2020understanding` restates its mechanism, measures it, and explains it. Adding the origin would be a citation, not a finding. |
| Guo et al., On Calibration of Modern Neural Networks; calibration-of-NMT literature | Re-searched for question (e) with copy/pointer terms. Nothing addresses a partitioned label space or an MDM decoding order. Confirmed negative. |
| T⋆ (2601.11214), TRIMS (2604.00666), GeoBlock (2603.26675), Corrective DLMs (2512.15596) | Block-granularity / RL-post-training sampler and curriculum papers on ≥7B instruction-tuned dLLMs. SCMD has no blocks, no RL stage and no instruction tuning at P4/P5. |

**Three questions answered "nobody has measured this", with the queries recorded:**
1. **Span-vs-token corruption under a diffusion objective.** Queries: `"masked diffusion" span versus
   token corruption ablation`; `span masking diffusion language model semantic units contiguous`;
   `block masking contiguous span corruption ablation from scratch`. Nothing. Third failed attempt
   across two passes.
2. **Sequence-level KD's effect on code or formal-language targets for a non-autoregressive or
   diffusion model.** Queries: `knowledge distillation non-autoregressive code generation formal
   language multimodality`; `sequence-level KD semantic parsing structured output NAT`. Nothing —
   every KD-for-NAT measurement is machine translation.
3. **Confidence calibration across a mixed/partitioned softmax, or decoding order with a
   copy/pointer mechanism.** Queries: `decoding order confidence copy mechanism pointer calibration
   mixed output distribution`; `masked diffusion pointer copy extended vocabulary premise selection`.
   Nothing direct; `liu2025ddpd` and `huang2026uncode` are the flanks. Fourth failed attempt across
   three passes — **this should be recorded in `INDEX.md`'s matrix as a standing negative, not
   re-searched a fifth time.**

---

## Handoffs

### 0. Carried forward so it is not lost — `raffel2020t5` addendum (agent A owns the note)

The **second** Tier G.3 pass wrote a ready-to-paste §3.3.3/§3.3.4 addendum for
`references/notes/raffel2020t5.md` because a sibling created that note mid-pass. It is in
`references/.staging/tierG3-diffusion.md` under `## Handoffs`, item 1, with **all four quote
fragments verified against `pdf/1910.10683.pdf`**. It carries T5's Table 7 span-length sweep — **span
length 10 is worse than i.i.d. token corruption on GLUE (82.85 vs 83.28) and SuperGLUE (70.44 vs
71.36) while 2–3 beat it** — and Table 6's corruption-rate sweep. **It has still not been pasted.**
Agent A: it is your note. The recommendation it generates is unchanged and is still not scheduled:
**histogram Lean tactic token length over `corpus_v2` in ms16k at P4** — one pass, no Lean toolchain
— because if the median tactic is ≥10 tokens, `p_tac`'s span half runs at the length T5 measured
turning negative.

### 1. Agent A — architecture

- **`pdf/2006.10369.pdf` (Kasai et al., *Deep Encoder, Shallow Decoder*, ICLR 2021) was fetched by a
  sibling this session and is unclaimed.** If it is yours: its Tier G.3-relevant half is that the
  NAT-vs-AR speed/quality comparison was inflated by "suboptimal layer allocation, insufficient speed
  measurement, and lack of knowledge distillation" in the AR baseline — which is the same
  under-tuned-baseline hazard `wen2025optimizers` (held) names for optimisers, applied to R4's arm.
  Worth a `## What it settles for SCMD` line even in an architecture note.
- **`pdf/2605.26106.pdf` (Looped Diffusion Language Models) was fetched by a sibling at 03:51.** It
  was on my brief's list; I did not claim it. Its MDM-specific content — selective looping of
  early-middle layers matching comparable models at up to 3.3× fewer training FLOPs, and beating
  *deeper* non-looped MDMs at comparable per-step compute — bears on the second pass's "SCMD is too
  shallow" conclusion. **Whoever claims it should keep that framing.**
- `nie2026illada` Table 1 is an 8B architecture datapoint I have quoted but not analysed: **GQA with
  8 KV heads (LLaDA used 32), tied input embedding and LM-head (LLaDA untied), RMSNorm, SwiGLU,
  RoPE, no attention or MLP bias.** The tie reversal within one model family is the interesting part
  for `batley2026leviathan` / `chung2021rethinking`.
- `yao2026prediff`'s hybrid attention mask (causal in the prompt, bidirectional in the target) is an
  *AR-initialisation* artifact and should not be read as an argument against SCMD's bidirectional
  encoder. My note says so; if you cite it for attention structure, keep the caveat.

### 2. Agent B — positional encoding / packing / context

Three of my entries are really position findings dressed as sampler findings, and they belong in your
matrix rows too:
- `huang2026uncode`'s **Rigid Boundary Bias**: confidence decoding produces a U-shaped commitment
  order because "the attention mechanism's local positional bias leads to elevated confidence for
  tokens near the sequence boundaries". That is a *positional* effect with a decoding consequence,
  and it is the same U-shape `hsieh2024foundinmiddle` and `liu2024lostinmiddle` (both held) describe.
- `piskorz2026masks`' **locality bias** measured in bidirectional MDLMs — "similarly to ARLMs, MDLMs
  exhibit a strong locality bias" — which directly bounds the claim that a bidirectional stack
  removes position bias. `wu2025positionbias` (held) attributes AR position bias to causal masking
  and relative PEs; this says an MDLM with neither still has it, and blames the loss weight.
- `catruna2026induction`: the copy circuit is built from previous-token/next-token heads and
  collapses (≈4.3 → ≈0.5) when the ±2 neighbours are masked. **Relative-position information is what
  the circuit runs on.** SCMD's decoder uses learned absolute positions on the canvas and *no*
  position across encoder slots by design.

### 3. Agent D — optimiser / schedule / EMA / numerics

Three stated recipes I quoted for other reasons, all yours to use:
- **`nie2026illada` §2.1 (8B, 12T tokens, from scratch)**: LR linearly warmed to **2 × 10⁻⁴**, then
  **held constant**, then switched to **cosine decay to 5 × 10⁻⁶ when the loss plateaued** —
  triggered by observation, not by step count. AdamW, **weight decay 0.1**. SFT: warm to 5 × 10⁻⁶,
  constant, linear to 5 × 10⁻⁷ over the last 10%. Also: random-length training (30% chance of
  splitting an 8192-token sequence in two) and variable-length FlashAttention packing with cumulative
  sequence offsets instead of padding — relevant to `krell2022packing` (held).
- **`yao2026prediff` §4.1 (355M)**: AdamW lr 5 × 10⁻⁵, **weight decay 0.01**, effective batch 256,
  sequence length 256, bfloat16, 90K steps, ~24 GPU-hours. Four seeds with σ reported.
- **`catruna2026induction` §3.4 (toy, but a *matched* AR/DLM recipe)**: AdamW **wd 0.1, grad clip
  1.0**, LR 10⁻³, **10k warmup steps**, cosine decay to 10% of peak, 250k steps at batch 128.
  Deliberately overtrained. Three seeds per cell.
- **The `t` floor is your problem too, and the answer is in a note you may be editing.**
  `arriola2025blockdiffusion` **§5.2, "Clipped Schedules for Low-Variance Gradients"** — sample
  `1 − α_t ∼ U[β, ω]` and *learn* β, ω by minimising NELBO variance; Table 2 shows that variance
  correlates with test perplexity. **SCMD's `U(0.001, 0.999)` is an unclipped clipped schedule.** If
  you are sizing grad-clip or warmup against gradient-norm spikes, this is the mechanism and the
  remedy, and it is already in the library.
- `cardei2026selfcond` costs **two forward passes per step** in the post-training regime (vs Analog
  Bits' "<25%" from scratch). If self-conditioning is ever adopted, §5.4's throughput budget moves.

### 4. Not a sibling handoff — engineering items for P4

- **`corpus_id`-affecting, therefore P4-or-never.** The `<pad>`-tail decision is now supported by
  three independent sources (`kim2025rainbowpadding`, `nie2026illada`'s variable-length generation,
  `huang2026uncode`'s boundary-first commitment order) plus `kim2025flexmdm` (held) as the
  from-scratch alternative. Any of the remedies changes `scmd/tok`'s special-token set.
- **Two pilot instruments, both one line, both pre-registerable now:** (i) cross-attention mass into
  the encoder memory as a function of `t` — two papers predict it is near-zero at low `t`; (ii) the
  vocab-vs-pointer split of committed canvas positions as a function of step index — `huang2026uncode`
  predicts every delimiter commits before any pointer.
- **One corpus instrument, no Lean toolchain:** `zhou2020understanding`'s `C(d)` over `corpus_v2`
  with an aligner, to find out whether SCMD's target distribution is multi-modal enough for the
  distillation question to matter at all.
- **A C3 instrument that does not exist:** the fraction of verifier-flagged positions whose
  re-decoded token *differs* from the original. `frkovic2026remasking` says the field's answer is
  5–25%.

---

## Merge notes

- **13 new keys, 13 new PDFs, one per key.** `references/pdf/` gains ~40 MB, of which
  **`2410.06264.pdf` (DDPD) alone is 26.7 MB** — by far the largest single PDF in the library.
  `.githooks/large-allowlist`'s `references/pdf/*.pdf` glob covers it, but
  `test_the_allowlist_comment_states_the_pdf_count_it_actually_covers` asserts both the stated count
  and the stated size to within max(5 MB, 10%). **Recount from the filesystem after all four agents
  merge; do not add my numbers to the current comment.**
- **The one provenance exception: `pdf/2310.17680.pdf` is the ACL Anthology version, not arXiv's**,
  because the arXiv version is withdrawn. The note carries a boxed explanation and the bib entry
  carries a `note` field. `INDEX.md`'s Provenance section may need a sentence, or the entry may be
  dropped — the finding survives in `## Findings` §9 either way. **Maintainer's call.**
- **Two PDFs overlapping my brief were fetched and claimed by siblings, so I did not duplicate
  them:** `2006.10369.pdf` → `notes/kasai2021deepshallow.md`, `2605.26106.pdf` →
  `notes/lee2026loopmdm.md`. Re-verified at the end of my pass; no orphan. **Neither of my staging
  tables lists them — do not add them from this file.**
- **Sibling overlap worth checking at merge, not a conflict:** `notes/chang2023pointer.md` (Pointer
  Networks for the next-word distribution, Findings of ACL 2023) and `notes/carballo2026recursivemdm.md`
  (Recursive Scaling in MDMs) both landed while I was writing. Neither answers my question (e) — the
  first is autoregressive next-word modelling, the second is a scaling result — so **my
  "nobody measures confidence calibration across a partitioned softmax" negative still stands**, but
  `chang2023pointer` is the natural cross-reference from `liu2025ddpd`'s R9 discussion and
  `carballo2026recursivemdm` shares an author with `piskorz2026masks`.
- **Key-collision check done** against the full `references/notes/` listing: none of the 13 keys
  collides. Near neighbours to watch when sorting tables: `huang2022datransformer` vs
  `huang2026uncode`; `liu2024mobilellm` / `liu2025muon` vs `liu2025ddpd`; `nie2025llada` /
  `nie2025smdm` vs `nie2026illada`; `kim2025*` / `kim2026*` (held) are unaffected.
- **Quote verification: 119 fragments, 0 failures** across all 13 notes, using a local mirror of
  `test_refs_quotes.py`'s normaliser (checker at
  `/home/maxbrain/.claude/jobs/2b76a831/tmp/g3p3/check.py`). Two failures were caught and fixed
  during writing and are described at the top of this file. `MIN_CHECKED_FRAGMENTS` and
  `MIN_QUOTING_NOTES` in that test are anti-vacuity floors that should be **raised** with the
  library, never lowered — this pass adds 119 fragments and 13 quoting notes to both counts.
- **Matrix rows in `INDEX.md`** (near line ~378) that this pass changes, for whoever edits that file:
  - **§6 loss weighting** — add to "bounds or complicates": `piskorz2026masks` (the `1/t` weight
    named as the source of locality bias); add to "primary support": `nie2026illada` (`1/t` shipped
    unchanged at 8B/12T).
  - **§6 time sampling** — add `nie2026illada` (`t ~ U[0,1]`, no floor, at 8B) and the pointer to
    `arriola2025blockdiffusion` §5.2's clipped schedules.
  - **§6 decoding order** — add `huang2026uncode` (confidence loses 18.8 points to semi-AR on
    sequential reasoning, wins 21.6 on planning) and `liu2025ddpd` (the scalar planner) to both
    columns as appropriate; **"R9 blocks R5" now has a proposed fix, not just a diagnosis.**
  - **§6 masking granularity** — the row currently reads "— " under primary support. It can now read
    `he2023diffusionbert` (spindle: per-token entropy-scheduled masking, 18–19% PPL); the "bounds"
    column gains `clark2020electra` (+0.2 GLUE for plausible corruption).
  - **C3** — add `frkovic2026remasking` and `liu2025ddpd` (Remark 3.2) to "bounds or complicates".
  - **§5.3 pointer head / R9** — add `catruna2026induction` to "bounds": the copy circuit is local and
    at matched visibility no better than AR's.
  - **A new row is warranted: §5/§6 the timestep input** — support `he2023diffusionbert` (from-scratch
    D3PM needs it), `catruna2026induction` (the model computes it at layer 0 anyway); bounded by
    `zheng2024timeagnostic` / `ou2024radd` (held), which describe converged models.
- **CLAUDE.md's Tier G intro paragraph** ("Four things the second pass settled that P4 must not
  re-derive") is the natural place for this pass's headline. If it is extended, the two candidates
  are **(a)** the `1/t` weight is now implicated in MDLM locality bias and SCMD's premise encoder is
  the thing that loses, and **(b)** keep the timestep embedding — the time-agnostic results are
  about converged and/or pretrained models, and a from-scratch D3PM pays 52% PPL for dropping it.

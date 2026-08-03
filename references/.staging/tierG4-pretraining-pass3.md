# Tier G.4 third pass — pretraining design (loss normalisation, schedule×epochs, β2, seeds, EMA, regularisation, run hygiene)

**12 new entries, 2026-08-03.** All 12 PDFs fetched and title-page-verified; **133 quote fragments
checked against the archived PDFs with `test_refs_quotes.py`'s own normaliser, 0 unreproducible**
(the checker mirrors `_verbatim_fragments` / `_found_in_pdf` exactly, including the `-raw` fallback).
One PDF fetched and rejected (`2510.03478`) was **deleted**, so the directory carries no orphan from
this pass.

This pass answered the second pass's numbered open questions. **Two of the seven now have a
measurement where they had none (Q1 loss normalisation, Q3 β2), two got their instrument rather than
their answer (Q2 schedule, Q5 EMA), one got a variance source nobody had named (Q4), one is closed
by held entries (Q6), and Q7 produced the finding with the largest practical consequence** — the
peak-LR correction `li2025steplaw` demands and the `grad_clip 1.0` line are the *same* decision, and
taking one without the other is a published failure mode.

**Merge surfaces I did NOT edit** (three siblings are writing in the same tree): `references/INDEX.md`,
`references/scmd.bib`, `CLAUDE.md`, `whitepaper.md`, `references/DISCREPANCIES.md`, `tests/`,
`.githooks/large-allowlist`, `config/gates.toml`. See **Merge notes** at the bottom — the allowlist
comment states a PDF count and a total size, and both move.

---

## Bib entries

```bibtex
@article{naveriani2026asrdlm,
  title        = {Diffusion Language Models for Speech Recognition},
  author       = {Davyd Naveriani and Albert Zeyer and Ralf Schlüter and Hermann Ney},
  journal      = {arXiv preprint arXiv:2604.14001 (RWTH Aachen University · AppTek)},
  year         = {2026},
  eprint       = {2604.14001},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2604.14001}
}

@inproceedings{morishita2017minibatch,
  title        = {An Empirical Study of Mini-Batch Creation Strategies for Neural Machine Translation},
  author       = {Makoto Morishita and Yusuke Oda and Graham Neubig and Koichiro Yoshino and Katsuhito Sudoh and Satoshi Nakamura},
  booktitle    = {First Workshop on Neural Machine Translation (WNMT), ACL 2017 (NTT · NAIST · Carnegie Mellon University)},
  year         = {2017},
  eprint       = {1706.05765},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/1706.05765}
}

@inproceedings{karras2024posthocema,
  title        = {Analyzing and Improving the Training Dynamics of Diffusion Models},
  author       = {Tero Karras and Miika Aittala and Jaakko Lehtinen and Janne Hellsten and Timo Aila and Samuli Laine},
  booktitle    = {CVPR 2024 (NVIDIA · Aalto University)},
  year         = {2024},
  eprint       = {2312.02696},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2312.02696}
}

@article{orvieto2025secretsauce,
  title        = {In Search of Adam's Secret Sauce},
  author       = {Antonio Orvieto and Robert M. Gower},
  journal      = {arXiv preprint arXiv:2505.21829 (ELLIS Institute Tübingen / MPI-IS · Flatiron Institute)},
  year         = {2025},
  eprint       = {2505.21829},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2505.21829}
}

@article{shen2024powerscheduler,
  title        = {Power Scheduler: A Batch Size and Token Number Agnostic Learning Rate Scheduler},
  author       = {Yikang Shen and Matthew Stallone and Mayank Mishra and Gaoyuan Zhang and Shawn Tan and Aditya Prasad and Adriana Meza Soria and David D. Cox and Rameswar Panda},
  journal      = {arXiv preprint arXiv:2408.13359 (IBM Research)},
  year         = {2024},
  eprint       = {2408.13359},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2408.13359}
}

@article{defazio2024linear,
  title        = {Optimal Linear Decay Learning Rate Schedules and Further Refinements},
  author       = {Aaron Defazio and Ashok Cutkosky and Harsh Mehta and Konstantin Mishchenko},
  journal      = {arXiv preprint arXiv:2310.07831 (Meta FAIR · Boston University · Google Research · Samsung AI Center)},
  year         = {2024},
  eprint       = {2310.07831},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2310.07831}
}

@inproceedings{singh2025infiniteschedule,
  title        = {Beyond Cosine Decay: On the effectiveness of Infinite Learning Rate Schedule for Continual Pre-training},
  author       = {Vaibhav Singh and Paul Janson and Paria Mehrbod and Adam Ibrahim and Irina Rish and Eugene Belilovsky and Benjamin Thérien},
  booktitle    = {CoLLAs 2025 (Mila · Concordia University · Université de Montréal)},
  year         = {2025},
  eprint       = {2503.02844},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2503.02844}
}

@inproceedings{hochlehnert2025soberlook,
  title        = {A Sober Look at Progress in Language Model Reasoning: Pitfalls and Paths to Reproducibility},
  author       = {Andreas Hochlehnert and Hardik Bhatnagar and Vishaal Udandarao and Samuel Albanie and Ameya Prabhu and Matthias Bethge},
  booktitle    = {COLM 2025 (Tübingen AI Center, University of Tübingen · University of Cambridge)},
  year         = {2025},
  eprint       = {2504.07086},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2504.07086}
}

@article{kumar2025zclip,
  title        = {ZClip: Adaptive Spike Mitigation for LLM Pre-Training},
  author       = {Abhay Kumar and Louis Owen and Nilabhra Roy Chowdhury and Fabian Güra},
  journal      = {arXiv preprint arXiv:2504.02507 (BluOrion)},
  year         = {2025},
  eprint       = {2504.02507},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2504.02507}
}

@inproceedings{everett2024exponents,
  title        = {Scaling Exponents Across Parameterizations and Optimizers},
  author       = {Katie Everett and Lechao Xiao and Mitchell Wortsman and Alexander A. Alemi and Roman Novak and Peter J. Liu and Izzeddin Gur and Jascha Sohl-Dickstein and Leslie Pack Kaelbling and Jaehoon Lee and Jeffrey Pennington},
  booktitle    = {ICML 2024 (Google DeepMind · MIT)},
  year         = {2024},
  eprint       = {2407.05872},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2407.05872}
}

@inproceedings{agarwal2021precipice,
  title        = {Deep Reinforcement Learning at the Edge of the Statistical Precipice},
  author       = {Rishabh Agarwal and Max Schwarzer and Pablo Samuel Castro and Aaron Courville and Marc G. Bellemare},
  booktitle    = {NeurIPS 2021 (Google Research, Brain Team · Mila, Université de Montréal)},
  year         = {2021},
  eprint       = {2108.13264},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2108.13264}
}

@inproceedings{liu2025dropdropout,
  title        = {Drop Dropout on Single-Epoch Language Model Pretraining},
  author       = {Houjun Liu and John Bauer and Christopher D. Manning},
  booktitle    = {Findings of ACL 2025 (Stanford University)},
  year         = {2025},
  eprint       = {2505.24788},
  archivePrefix= {arXiv},
  url          = {https://arxiv.org/abs/2505.24788}
}
```

---

## INDEX rows

Append to `### Tier G.4 — Pretraining design` (columns: key · paper · venue · substantiates · pdf).

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `agarwal2021precipice` | Deep Reinforcement Learning at the Edge of the Statistical Precipice | NeurIPS 2021 (Google Brain · Mila) · 2108.13264 | R4's arm count — the only methodology written for the 3–10-runs-per-arm regime SCMD is actually in: stratified-bootstrap intervals, IQM, and average probability of improvement instead of a point estimate | [pdf](pdf/2108.13264.pdf) |
| `defazio2024linear` | Optimal Linear Decay Learning Rate Schedules and Further Refinements | arXiv preprint (Meta FAIR · BU · Google Research · Samsung AI), v2 2024 · 2310.07831 | whitepaper §8.1 schedule — the only schedule comparison resolved on the **epoch axis** (cosine loses below 30 epochs, wins at 30) plus an LM arm at 117M/284M where linear ≥ cosine everywhere | [pdf](pdf/2310.07831.pdf) |
| `everett2024exponents` | Scaling Exponents Across Parameterizations and Optimizers | ICML 2024 (Google DeepMind · MIT) · 2407.05872 | whitepaper §8.1 `eps 1e-8` — epsilon underflow named, predicted and measured over tens of thousands of runs; gradient norms approach 1e-8 only around 1.2B, which defends SCMD's value on the width axis | [pdf](pdf/2407.05872.pdf) |
| `hochlehnert2025soberlook` | A Sober Look at Progress in Language Model Reasoning | COLM 2025 (Tübingen AI Center · Cambridge) · 2504.07086 | R4 — the **decoding-seed** variance nobody in the library had measured: Pass@1 std 5–15 points over 20 seeds, and `K ≥ 30` draws as the minimal standard | [pdf](pdf/2504.07086.pdf) |
| `karras2024posthocema` | Analyzing and Improving the Training Dynamics of Diffusion Models | CVPR 2024 (NVIDIA · Aalto) · 2312.02696 | whitepaper §8.1 EMA — the only source treating the EMA horizon as a hyperparameter of a **diffusion** model measured on a **generation** metric, expressed as a fraction of training time, and sweepable *post hoc* from stored snapshots | [pdf](pdf/2312.02696.pdf) |
| `kumar2025zclip` | ZClip: Adaptive Spike Mitigation for LLM Pre-Training | arXiv preprint (BluOrion), 2025 · 2504.02507 | whitepaper §8.1 `grad clip 1.0` — the mechanism by which a static threshold under-clips late, and a 1B measurement where `c = 1.0` fails to converge at exactly the peak LR `li2025steplaw` recommends | [pdf](pdf/2504.02507.pdf) |
| `liu2025dropdropout` | Drop Dropout on Single-Epoch Language Model Pretraining | Findings of ACL 2025 (Stanford) · 2505.24788 | whitepaper §8.1 `dropout 0.0 encoder / 0.1 decoder` — the negative control for `xue2023repeat`, with a **masked (BERT)** arm: without repetition, dropout at p = 0.1 and 0.3 both lose to p = 0 | [pdf](pdf/2505.24788.pdf) |
| `morishita2017minibatch` | An Empirical Study of Mini-Batch Creation Strategies for NMT | WNMT 2017, ACL (NTT · NAIST · CMU) · 1706.05765 | the G.4 Finding 8 open question from the AR side — states SCMD's exact worry (per-batch loss scale varies with token count), tests it, and reports a **null**; also measures batch composition as a first-order lever under Adam and a non-lever under SGD | [pdf](pdf/1706.05765.pdf) |
| `naveriani2026asrdlm` | Diffusion Language Models for Speech Recognition | arXiv preprint (RWTH Aachen · AppTek), Apr 2026 · 2604.14001 | the **only** archived head-to-head of the three loss normalisers for a masked-diffusion model — sequence-length vs sample-level mask vs global mask — with the ranking measured (4.73% → 4.59% WER); at scoring time, not gradient time | [pdf](pdf/2604.14001.pdf) |
| `orvieto2025secretsauce` | In Search of Adam's Secret Sauce | arXiv preprint (ELLIS Tübingen / MPI-IS · Flatiron), v2 2025 · 2505.21829 | whitepaper §8.1 `β1 = 0.9, β2 = 0.95` — 500+ tuned runs at 160M with LR re-tuned per `(β1, β2)` cell: `β1 = β2` is near-optimal, the betas are correlated, and at 410M SCMD's exact pair is named *quite suboptimal* | [pdf](pdf/2505.21829.pdf) |
| `shen2024powerscheduler` | Power Scheduler: A Batch Size and Token Number Agnostic LR Scheduler | arXiv preprint (IBM Research), v2 2024 · 2408.13359 | whitepaper §8.1 schedule — the correction to the WSD story the library tells: WSD's *shape* is budget-free but its **optimal peak LR is still a power law in the token count**, so it moves the commitment rather than removing it | [pdf](pdf/2408.13359.pdf) |
| `singh2025infiniteschedule` | Beyond Cosine Decay: Infinite Learning Rate Schedule for Continual Pre-training | CoLLAs 2025 (Mila · Concordia · UdeM) · 2503.02844 | whitepaper §8.1 schedule — `ibrahim2024continual`'s successor, with a masked (MAE) arm; its one non-continual result has the infinite schedule beating cosine on the **first** dataset from random init | [pdf](pdf/2503.02844.pdf) |

---

## CLAUDE.md rows

Append to **Tier G.4 — Pretraining design**.

| key | paper | substantiates | local |
|---|---|---|---|
| `agarwal2021precipice` | Deep RL at the Edge of the Statistical Precipice | R4 — the method for 3–10 runs per arm: stratified-bootstrap intervals and probability of improvement, not a point estimate | [notes](references/notes/agarwal2021precipice.md) · [pdf](references/pdf/2108.13264.pdf) |
| `defazio2024linear` | Optimal Linear Decay LR Schedules | whitepaper §8.1 schedule — cosine loses to linear below 30 epochs and wins at 30; SCMD runs 100, so the epoch axis and the token axis disagree | [notes](references/notes/defazio2024linear.md) · [pdf](references/pdf/2310.07831.pdf) |
| `everett2024exponents` | Scaling Exponents Across Parameterizations and Optimizers | whitepaper §8.1 `eps 1e-8` — epsilon underflow is a width phenomenon that bites near 1.2B; SCMD's exposure is the `1/t` weight instead | [notes](references/notes/everett2024exponents.md) · [pdf](references/pdf/2407.05872.pdf) |
| `hochlehnert2025soberlook` | A Sober Look at Progress in LM Reasoning | R4 — the decoding seed: Pass@1 std 5–15 points over 20 seeds, `K ≥ 30` draws as the minimal standard, and the same checkpoint scoring differently on five clusters | [notes](references/notes/hochlehnert2025soberlook.md) · [pdf](references/pdf/2504.07086.pdf) |
| `karras2024posthocema` | Analyzing and Improving the Training Dynamics of Diffusion Models | whitepaper §8.1 EMA — the EMA horizon is a diffusion hyperparameter measured on FID, stated as a fraction of training time, and reconstructable post hoc from snapshots | [notes](references/notes/karras2024posthocema.md) · [pdf](references/pdf/2312.02696.pdf) |
| `kumar2025zclip` | ZClip: Adaptive Spike Mitigation | whitepaper §8.1 `grad clip 1.0` — a static threshold under-clips as the gradient-norm distribution drifts; at LR 3e-3 the `c = 1.0` arm does not converge and the adaptive one does | [notes](references/notes/kumar2025zclip.md) · [pdf](references/pdf/2504.02507.pdf) |
| `liu2025dropdropout` | Drop Dropout on Single-Epoch Pretraining | whitepaper §8.1 dropout — the negative control for `xue2023repeat`, on a masked BERT arm: the case for dropout rests entirely on repetition | [notes](references/notes/liu2025dropdropout.md) · [pdf](references/pdf/2505.24788.pdf) |
| `morishita2017minibatch` | Mini-Batch Creation Strategies for NMT | §8.1 accumulation — the one time anyone tested "unequal scored-token counts destabilise the batch loss" and got a null; batch composition matters under Adam, not under SGD | [notes](references/notes/morishita2017minibatch.md) · [pdf](references/pdf/1706.05765.pdf) |
| `naveriani2026asrdlm` | Diffusion Language Models for Speech Recognition | §6/§8.1 — the only measured comparison of the three masked-diffusion loss normalisers; both mask-count normalisers beat length normalisation, at scoring time | [notes](references/notes/naveriani2026asrdlm.md) · [pdf](references/pdf/2604.14001.pdf) |
| `orvieto2025secretsauce` | In Search of Adam's Secret Sauce | whitepaper §8.1 betas — 500+ tuned runs at 160M: set `β1 = β2`; at 410M SCMD's `(0.9, 0.95)` is named *quite suboptimal* | [notes](references/notes/orvieto2025secretsauce.md) · [pdf](references/pdf/2505.21829.pdf) |
| `shen2024powerscheduler` | Power Scheduler | whitepaper §8.1 schedule — WSD's optimal peak LR is still a power law in token count, so WSD moves the step-count commitment rather than removing it | [notes](references/notes/shen2024powerscheduler.md) · [pdf](references/pdf/2408.13359.pdf) |
| `singh2025infiniteschedule` | Beyond Cosine Decay | whitepaper §8.1 schedule — infinite/constant-plateau beats repeated cosine, and beats it on the *first* dataset too; masked (MAE) arm included | [notes](references/notes/singh2025infiniteschedule.md) · [pdf](references/pdf/2503.02844.pdf) |

---

## whitepaper Appendix B rows

| bib key | cited at | claim it carries |
|---|---|---|
| `orvieto2025secretsauce` | §8.1 | Adam's momentum parameters are correlated; `β1 = β2` is near-optimal at 160M–410M, and `(0.9, 0.95)` is measured suboptimal at 410M |
| `everett2024exponents` | §8.1 | `eps 1e-8` underflows only once the gradient scale falls to it, which happens with model width around 1.2B |
| `kumar2025zclip` | §8.1, §10 R8 | a fixed clipping threshold under-clips as the gradient-norm distribution drifts; it fails to converge at LR 3e-3 where an adaptive rule does not |
| `defazio2024linear` | §8.1 | the cosine schedule's advantage over linear-to-zero appears only above ~30 epochs; at 117M–3.5B on C4 linear ≥ cosine |
| `shen2024powerscheduler` | §8.1 | the optimal peak LR under WSD is a power law in the token count, so WSD is not token-count agnostic |
| `singh2025infiniteschedule` | §8.1 | a constant-plateau schedule matches or beats repeated cosine and removes the re-warm penalty |
| `karras2024posthocema` | §8.1 | EMA length is a first-class hyperparameter of a diffusion model's generation metric, best stated as a fraction of training time and tunable post hoc |
| `liu2025dropdropout` | §8.1 | without repetition, dropout at p = 0.1 and p = 0.3 both underperform p = 0 in masked and AR pretraining |
| `naveriani2026asrdlm` | §6, §8.1 | for a masked-diffusion estimator, mask-count normalisation beats sequence-length normalisation (4.73% → 4.59% WER) |
| `morishita2017minibatch` | §8.1 | unequal per-batch scored-token counts were hypothesised to destabilise training and measured not to |
| `hochlehnert2025soberlook` | §9, §10 R4 | pass@1 has a 5–15-point standard deviation across decoding seeds; ≥30 draws is the minimal reporting standard |
| `agarwal2021precipice` | §9, §10 R4 | with 3–10 runs per arm, report stratified-bootstrap intervals and probability of improvement rather than point estimates |

---

## Findings

Ordered by what they would change. Every number marked **[d]** is derived here from a source's stated
rule plus SCMD's own spec; nothing marked **[m]** is claimed.

### 1. The peak-LR correction and the `grad_clip 1.0` line are ONE decision, and taking the first alone is a measured failure mode

`li2025steplaw` (held) puts SCMD's peak LR **2–10× low**: its fitted optimum is **1.4e-3–5.8e-3** at
the pilot tier against the spec's **6e-4**. That is the single largest open discrepancy in §8.1, and
the obvious P4 response is to raise the peak.

`kumar2025zclip` measures what happens when you do, with `grad_clip 1.0` still in place. On a 1B
LLaMA-style model:

| peak LR | train loss, fixed `c = 1.0` | train loss, adaptive | HellaSwag, fixed | HellaSwag, adaptive |
|---|---|---|---|---|
| 3e-3 | **5.14** | **2.14** | **25.60** (chance) | **50.82** |
| 1e-3 | 2.34 | 2.18 | 43.01 | 49.30 |
| 5e-4 | 2.27 | 2.24 | 45.27 | 45.62 |

**At SCMD's current 6e-4 the clipping rule buys nothing. At the LR Step Law recommends, the fixed
threshold does not converge.** The mechanism is stated and is not exotic: the gradient-norm
distribution's central tendency *falls* as training proceeds, so a constant threshold that clips
correctly at step 1,000 under-clips at step 100,000 — *"The distribution of gradient norms evolves
over time—often decreasing in central tendency as the model converges."*

**P4 must not re-pin `[S9.thresholds]`'s peak LR without re-pinning the clipping rule in the same
commit.** The cheapest compliant form is not adopting ZClip — it is **logging the gradient-norm
series and its running mean/variance from step 0** (free; the norm is already computed for clipping)
and making the threshold decision from SCMD's own measured distribution. That same series is what
`defazio2024linear`'s refinement procedure and `wortsman2023proxies`' divergence detector both want.
One logged series, three uses.

**Caveat that is SCMD-specific and unpublished:** the `1/t` NELBO weight is unbounded as `t → 0.001`,
so SCMD's gradient-norm distribution is heavier-tailed *by construction* than any AR study's. A
z-score threshold calibrated on AR norms would clip legitimate low-`t` steps. **Stratify the logged
norms by `t` before trusting any global statistic** — if the between-`t` spread dominates the
between-step spread, the right instrument is a per-`t`-bucket normaliser, which is a small real
finding SCMD would own.

### 2. `(β1 = 0.9, β2 = 0.95)` is now named suboptimal by a measurement at SCMD's parameter scale, and the fix has a shape

The second pass's Finding 1 established that `warmup 2,000` and `β2 = 0.95` are internally
inconsistent by 50× (`ma2021warmup`'s `2/(1−β2)` returns 40 at 0.95, 2,000 at 0.999), and that
`marek2025smallbatch`'s token-half-life rule independently wants `β2 ≈ 0.998`. Both were *rules*.

`orvieto2025secretsauce` is the measurement: ~10,000 A100-hours, **265 runs at 160M** in the headline
figure and **500 more** across batch sizes 128/256/512, with the learning rate re-tuned inside every
`(β1, β2)` cell, plus 44 runs at 410M. Three results bind:

- *"we recommend adopting [β1 = β2] as the default setting for Adam for training language models at
  similar data and parameter scales."*
- *"For each [β1], the optimal corresponding [β2] (after learning rate tuning) is similar. The higher
  [β1], the higher [β2] for optimal performance."* — the two are **not** independent knobs.
- At 410M: *"Note that the standard setting (0.9, 0.95) is quite suboptimal here."* — **SCMD's exact
  pair.**

The three sources do not conflict: equal-betas is about the *relation*, the half-life rule is about
the *level*, `ma2021warmup` couples the level to warmup. Composing them gives a defensible re-pin:
**`β1 = β2`, common value set by holding the second-moment half-life fixed in supervised tokens
against the recipe the 0.95 came from** — which lands near **0.99–0.998 [d]** and leaves warmup 2,000
correct. The equally coherent cheap alternative is `β1 = β2 = 0.95` with warmup cut to ~40–100 steps,
which is what `chen2026augmentation` (held, 150M / 100 epochs — the closest-regime published run)
effectively does.

**What is no longer defensible is leaving the current pair unremarked.** The commit that re-pins
`[S9.thresholds]` should name which coherent pair it takes and why. Scope caveat: Orvieto & Gower's
batch sizes are 0.26M–1.05M tokens/step against SCMD's ~24,576 positions (~12,288 supervised) —
**21–86× larger [d]** — and their "robust to batch size" claim spans a 4× window, not that gap.

### 3. Question (d) — loss normalisation under accumulation — HAS been measured for a masked-diffusion model, just not at gradient time; and the answer moves the null hypothesis

The second pass concluded no source measures per-example vs per-token normalisation for a masked
diffusion objective, and recommended pre-registering **per-example** on the strength of
`sahoo2024mdlm` eq. (10). Two new entries change that.

**`naveriani2026asrdlm` compares all three normalisers head to head**, over a `K`-sample Monte Carlo
estimate whose per-sample mask counts differ — structurally identical to SCMD's microbatch
aggregation:

- *"Sample-level mask normalization. We normalize each sample by its own mask count before averaging
  over K"*
- *"Global mask normalization. We pool all masked predictions across all K samples and divide by the
  total mask count"*
- *"Sample-level normalization weights each Monte Carlo sample equally, whereas global normalization
  weights each predicted token equally. As shown in Figure 3, they significantly improve WER over
  sequence-length normalization."*
- measured: *"While standard sequence-length normalization achieves a WER of 4.73% … our proposed
  sample-level mask normalization yields a further reduction to 4.59%"*

**The load-bearing caveat: this is a SCORE, not a gradient.** But the framing —"sample equally" vs
"token equally" — is exactly SCMD's fork, and in the one place it has been measured, **both
mask-count normalisers beat the length normaliser.** So the P5 pre-registration should not read
"per-example, because that is the ELBO" and stop; it should read **"per-example, and here is the
measured alternative we are declining, and why."**

**`morishita2017minibatch` supplies the other half, and it is a null.** It states SCMD's worry
verbatim — *"because the loss function for the mini-batch is equal to the sum of the losses incurred
for each word, the scale of the losses will vary greatly from mini-batch to mini-batch, which could
be potentially detrimental to training"* — hypothesises instability, tests it, and concludes
*"Mini-batch units do not effect to the training process."*

Together they say the risk in Finding 8 is a **specification risk (which objective am I optimising)
and not a stability risk (will this diverge)** — which is how the second pass framed the
recommendation, now with evidence on both sides.

**The experiment P5 should run to pin it, since the gradient-time version remains unmeasured
anywhere:** hold everything fixed and train three short pilot arms differing only in the batch-loss
reduction — (a) `Σ_i Σ_{j∈M_i} ℓ_ij / B` (per-example, the ELBO), (b) `Σ_i (Σ_{j∈M_i} ℓ_ij)/|M_i| / B`
(sample-level mask), (c) `Σ_i Σ_{j∈M_i} ℓ_ij / Σ_i |M_i|` (global mask) — same seed, same `t` draws,
accumulation-exactness already asserted by P5's 1e-5 test — and read off (i) validation NELBO,
(ii) the gradient-norm distribution **stratified by `t`**, (iii) verified pass@1. The three differ by
a *scalar per example*, so all three can be **computed from one forward pass and logged together from
step 0**; only the backward differs. The `1/t` weight makes them diverge most at small `t`, which is
where the stratified gradient-norm plot will show it before the loss does.

Also confirmed, so nobody re-searches it: **the gradient-accumulation normalisation bug still lives
only in vendor engineering write-ups** (Unsloth, verl, OpenRLHF), not in an archivable paper. The
second pass's rejection stands.

### 4. Question (b) — the schedule — now has an epoch-resolved measurement, and it points OPPOSITE to the token-resolved one

The library's schedule evidence was all fitted on the **token** axis: `bergsma2025d2z` ranks
Linear-D2Z > Cosine-D2Z > WSD > cosine-10× at ≥1B on single-pass data, with the margin *growing* as
batch size falls — which reads as a clean case against SCMD's cosine→3e-5 (the dominated "10×" rung).

`defazio2024linear` adds the **epoch** axis, and it disagrees:

| CIFAR-10 test error % | 1 epoch | 5 epochs | 30 epochs |
|---|---|---|---|
| Cosine | 35.80 | 15.07 | **6.08** |
| Linear decay | **33.84** | **14.36** | 6.12 |

*"the cosine schedule begins to under-perform the linear decay schedule and the refined schedules
when training for less than 30 epochs"* — i.e. **cosine's advantage is what long training buys.**
SCMD runs **100 epochs.** Its LM arm (117M/284M/1B/3.5B on C4, single pass) has linear ≥ cosine
everywhere, but by 0.002–0.014 nats *with no error bars*, i.e. at or below the seed floor
`picard2021seed` predicts.

**So the honest state is: the two axes disagree, SCMD is extreme on both, and the crossover has never
been measured in SCMD's cell.** What this rules out is treating "linear-to-zero is better" as
settled.

Two further corrections to the schedule story, both new:

- **`shen2024powerscheduler` removes WSD's free lunch.** *"although the WSD scheduler could, in
  theory, continue in the stable phase forever, the optimal learning rates are different for
  different amounts of training tokens … the WSD scheduler still faces the same issue as the cosine
  scheduler."* WSD's *shape* is budget-free; its *peak* is not (`γ = 4.6·T^(−0.51)` under µP). A P4
  paragraph reading "WSD, so the step count does not matter" would be repeating the refuted claim.
- **`singh2025infiniteschedule` reports a constant-plateau schedule beating cosine on the FIRST
  dataset**, from random init — *"even in this pre-training phase, rapid annealing in the case of
  infinite schedule yields a lower validation loss compared to the cosine schedule"* — which is the
  only evidence in the library that the flexibility is not bought at a loss cost. One dataset, one
  size, one seed, 440M AR.

Composite recommendation: **if P4 wants a schedule change, do it inside the pilot** — cosine→3e-5
against linear→0 at matched peak and matched steps, **≥2 seeds per arm**, read on verified pass@1.
At 117M the published margin is smaller than the seed spread, so a single-seed schedule comparison
would be uninterpretable.

### 5. R4's third variance source is the decoding seed, and it is the one SCMD can afford to close

The library holds sources for two variance terms and SCMD's plan budgets for neither. This pass adds
a third that nobody had named — and it is the cheap one.

| source | held / new | SCMD's exposure |
|---|---|---|
| pretraining seed | `sellam2022multiberts`, `picard2021seed`, `zhao2026stilltransfer` | one run per arm |
| eval-set size | `miller2024errorbars`, `card2020power` | unstated |
| **decoding seed** | **`hochlehnert2025soberlook` (new)** | **the sampler is stochastic; R4 reads pass@1 at k = 1** |
| few-run reporting | **`agarwal2021precipice` (new)** | McNemar point estimate, no interval |

`hochlehnert2025soberlook`: 20 evaluation seeds × 9 models — *"Pass@1 values show surprisingly high
standard deviation—ranging from 5 to 15 percentage points across seeds"*, and
*"Bootstrapping over 30 runs substantially stabilizes Pass[@]1 estimates and should be considered a
minimal standard for reliable evaluation."* Also: temperature alone moves accuracy by up to 15
points, and the **same checkpoint scored differently on five compute clusters** — which is the
published justification for this repo's `Host:`-trailer discipline extending to the *eval* path
(torch build, kernel selection), not only to throughput claims.

`agarwal2021precipice` makes 2–3 seeds per arm a *method* rather than a shortfall: *"As a practical
solution that is easily applicable with 3-10 runs per task, we identify three statistical tools"* —
stratified-bootstrap intervals, IQM, and **average probability of improvement**, which for a two-arm
gate is the most legible statistic available ("over random (target, seed) pairs, how often does
diffusion beat AR?"), needs no effect-size assumption, and degrades gracefully at `N = 3`.

**Concretely for R4**, in ascending cost: (a) report pass@1 as a mean over **≥30 decoding seeds** with
a bootstrap interval, not one number — inference cost only; (b) sweep the decoding temperature/
unmasking rule **per arm**, same budget, both reported, because a matched AR baseline evaluated at
the diffusion arm's temperature is not matched (`choi2019comparisons`' argument at decoding time);
(c) run the pilot **2–3 times per arm** (~5.4 days for three) and bootstrap over targets *and* seeds
jointly. **An R4 that fires on a difference smaller than its own interval has not fired.**

### 6. The EMA horizon should be a fraction of training, not a decay — and the sweep is free if planned before the run

`karras2024posthocema` is the first source in the library to treat the EMA horizon as a hyperparameter
of a **diffusion** model measured on a **generation** metric: *"It is well known that exponential
moving average (EMA) of model weights plays an important role in generative image synthesis"* and
*"the choice of its decay parameter has a significant impact on results"*, with
*"little is known about the relationships between the decay parameter and other aspects of training
and sampling."* Three consequences:

1. **Evaluating the EMA weights is the right default for a diffusion sampler.** That closes the doubt
   the second pass's Finding 4 raised, whose two EMA sources both measured loss or classification
   accuracy.
2. **The horizon is naturally expressed as a fraction of training time (`σ_rel`), not a per-step
   decay** — the same reparameterisation Finding 4 reached from the other end when it noticed
   `ρ = 0.999` gives a horizon of *0.35 of one epoch* while SCMD's data distribution has a period of
   exactly one epoch. Their measured optima sit at `σ_rel` = 9–13%; at SCMD's 284,800 steps that is a
   horizon of **~26k–37k steps, i.e. `ρ ≈ 0.99996–0.99997` — two to three orders of magnitude longer
   than the spec's 0.999 [d]**. Cross-modality extrapolation: a hypothesis to test, not a value to
   adopt.
3. **Post-hoc EMA makes the sweep free.** Store a few dozen snapshots of two power-function averages
   during the run and reconstruct *any* profile afterwards by least squares —
   *"In practice, a few dozen snapshots is more than sufficient for a virtually perfect EMA
   reconstruction."* This strictly dominates the second pass's proposal of `M` fixed-decay shadows,
   because it also answers profiles nobody thought of at launch. **P5's checkpointer should write the
   two pre-integrated averages beside the raw weights**; the cost is disk, not compute, and on a host
   that has been crash-looping and where a pilot is ~21.5 h, answering "which EMA?" without a second
   run is worth it.

Consistent with the second pass's Finding 3 corollary: at a ~30k-step horizon the per-step EMA
increment is ~3e-5 relative, still four orders above fp32's ~6e-8 resolution, so **the float64 shadow
stays over-provisioned even at the longer horizon.**

**Still unanswered anywhere, and searched again this pass: EMA (or any weight averaging) when the
data order is periodic.** No source measures it. Queries recorded under *Searched and rejected* so a
fourth pass does not repeat them.

### 7. `eps 1e-8` is defended on the axis anyone has measured, and SCMD's real exposure is a different axis

`choi2019comparisons` (held) flagged `eps 1e-8` as asserted rather than defended.
`everett2024exponents` supplies the defence and the failure mode: *"if the gradient scale drops below
the size of epsilon then epsilon dominates the gradients instead of acting as a negligible additive
constant"*, and *"in theory, for any constant value of epsilon there exists a sufficiently large
model that will encounter this scenario."* Empirically, citing a source the library already holds:
*"Wortsman et al. (2023) observes that gradient norms in standard parameterization models decrease
with model size and approach 1e-8 for 1.2B parameter models."*

**Epsilon underflow is a *width* phenomenon and it bites near 1.2B. SCMD is 47M/145M at
`d = 512/768`. The line is defended.**

The exposure the paper does not cover: **SCMD's gradient scale varies *within* a run for a reason no
AR model has — the `1/t` weight, unbounded as `t → 0.001` and small as `t → 1`.** The relevant
statistic is therefore not the mean gradient norm but its distribution **stratified by `t`**. Cheap
supervisor assertion for P5: **log `min` gradient norm per `t`-bucket and assert it stays ≥ 100× `eps`.**
If the high-`t` (lightly-masked, small-weight) bucket approaches 1e-8, epsilon is silently altering
those updates and the symptom is indistinguishable from the model simply learning less from
low-corruption examples — a hypothesis `ye2024dinoiser` (held) already raises for a different reason.
**No source in the library measures epsilon against a `t`-dependent loss weight.** Genuine gap.

### 8. Question (f) — which regulariser to spend on — is closed by held entries, and the one thing this pass adds is that the decoder's dropout 0.1 is the weakly-defended half

Nothing new was worth an entry on the *ranking* of regularisers: `kim2026infinitecompute` (optimal
wd 0.8–3.2, plus ensembling below the single-model asymptote), `xu2026dataconstrained` (tuned wd
inverts the AR-vs-dLLM verdict), `gao2025whatmakes` (decomposes the advantage into token dropout /
MLP dropout / weight decay at 120 epochs) and `chen2026augmentation` (augmentation at 150M / 100
epochs) already cover it, and all four are held. **Weight decay is the bigger lever; SCMD's `wd 0.1`
is 8–32× below the data-constrained optimum those sources report.**

What `liu2025dropdropout` adds is the **negative control**, on a masked (BERT) arm as well as an AR
one: without repetition, *"downstream performance … improves when dropout is not applied during
pretraining"* at both p = 0.1 and p = 0.3. So the library's position is now fully keyed:

| condition | source | verdict on dropout |
|---|---|---|
| single pass, plentiful data | **`liu2025dropdropout`** (BERT MLM + Pythia AR) | **hurts** at 0.1 and 0.3 |
| heavy repetition | `xue2023repeat` (T5 enc-dec MLM, 2²⁷ tokens × 2⁸ epochs) | **helps**, +1.2, optimum **0.2–0.3** |
| diffusion, overfitting visible | **`karras2024posthocema`** §4 | helps at large sizes, **harmful at small** |

SCMD sits in the repetition row, so `0.1` in the decoder is on the right *side* — but
`xue2023repeat`'s measured optimum is **0.2–0.3, not 0.1**, and a diffusion model at small size is
where Karras found dropout actively harmful. Two sources push opposite ways on the same knob and the
spec's value matches neither. **The encoder's `0.0` is the better-defended half**: the masked arm in
`liu2025dropdropout` is a bidirectional encoder and prefers `p = 0`, and SCMD's encoder input is
already stochastic (distractors resampled per epoch) in a way the decoder's target canvas is not.

**Recommendation:** make the decoder dropout one axis of the pilot's regularisation sweep
(`0.0 / 0.1 / 0.25`) crossed with weight decay, and **give the AR arm the same sweep** — otherwise
`xu2026dataconstrained`'s inversion is the outcome R4 is manufacturing.

### 9. Batch composition is a first-order lever under Adam and a non-lever under SGD — a free constraint on any future `scmd.data` optimisation

`morishita2017minibatch`, incidentally to its null: *"in the case of using SHUFFLE or SRC,
perplexities drop faster and tend to converge to lower perplexities than the other methods for all
mini-batch sizes"*, and *"in the case of using Adam, the learning curves greatly depend on the
sorting method, but in the case of using SGD there was little effect."* Their explanation is content
homogeneity — length-sorting groups semantically similar examples.

SCMD reshuffles per epoch, which is the good condition. **The constraint this places on the future:
any change that groups examples by a shared property to save padding — same file, same `|deps|`,
same premise count, a bucketed length sampler — is reintroducing this paper's `TRG` sort**, whose
measured cost was convergence speed *and* final accuracy, under Adam specifically. Worth a comment in
`scmd/data/` rather than a rediscovery at P5.

Note it also finds *"the largest mini-batch size that could be loaded into the memory was the best
for the NMT training"* — the **opposite** direction to `marek2025smallbatch`'s "avoid gradient
accumulation, use the smallest batch that maximises throughput". Both are measured; they are 8 years
and one architecture apart, and SCMD's batch is fixed by VRAM anyway. Recorded so the disagreement is
visible rather than resolved by recency.

---

## Searched and rejected

- **`2510.03478` — How to Set β1, β2 in Adam: An Online Learning Perspective** (ALT 2026). Fetched,
  title-verified, read, **PDF deleted** so the directory carries no orphan. It is pure online-learning
  theory: FTRL regret bounds generalised to `β1 ≥ √β2` and `β1 ≤ √β2`, with the conclusion that
  `β1 = √β2` is optimal *for an oblivious adversary*. **No experiments** — its only figure is
  reproduced from `orvieto2025secretsauce`. The brief asked for a measurement of β2, not a third
  rule; adding it would put a worst-case regret bound beside a 500-run sweep as if they were
  comparable evidence.
- **`2502.11034` — AdaGC: Enhancing LLM Pretraining Stability via Adaptive Gradient Clipping.** Not
  fetched. Same finding as `kumar2025zclip` (fixed thresholds are wrong because the gradient-norm
  distribution drifts) with a different adaptation rule; a second primary would be a second shallow
  entry for one decision.
- **AdEMAMix / Sophia / Lion / SOAP as separate entries.** Rejected by the second pass; the rejection
  stands, and `orvieto2025secretsauce` reinforces it — tuned Adam is not beaten by its
  simplifications at 160M–410M.
- **`2003.01897` — Optimal Regularization Can Mitigate Double Descent** (Nakkiran et al.) and
  **`1912.02292` — Deep Double Descent.** Not fetched. The double-descent shape under repetition is
  already held via `hernandez2022repeated`, whose measurement is on language models and repeated
  data; these are linear-regression theory plus vision experiments, and would add a caveat longer
  than the finding.
- **`2601.22450` — Tuning the Implicit Regularizer of Masked Diffusion Language Models.** Not fetched.
  Regularisation-under-repetition adjacent, but the contribution is about the MDM objective's implicit
  bias (a `k`-parity analysis), which is **agent C's** surface. Listed under Handoffs.
- **The gradient-accumulation normalisation bug.** Re-searched once with a new query ("gradient
  accumulation micro-batch loss averaging incorrect estimator variable length sequences unbiased").
  **The second pass's conclusion is confirmed**: it lives in vendor write-ups (Unsloth, verl,
  OpenRLHF, Llama-Factory) and framework guides, not in an archivable paper. Do not search again.
- **RL-side length-normalisation bias (Dr. GRPO and relatives).** Rejected by the second pass as a
  different objective; the rejection stands and no new reason was found. `naveriani2026asrdlm` covers
  the same structural question *inside* a masked-diffusion model, which is strictly closer.
- **EMA / weight averaging under a periodic data distribution.** Searched with three phrasings
  ("exponential moving average weight averaging cyclical data ordering epoch boundary periodic
  training distribution"; EMA + epoch length selection; EMA decay vs epoch count). **Nothing exists.**
  The literature selects EMA decay against a step count or a batch size (`busbridge2023scaleema`), or
  against total training length (`karras2024posthocema`), never against a data period. Finding 4's
  gap survives this pass. Recorded so a fourth pass does not repeat it.
- **Bitwise-deterministic resume.** Not re-searched — the second pass established there is no
  academic source and one is not available. Its finding stands.
- **`2402.17834` (Stable LM 2), `2504.02107` (TiC-LM), `2310.16226` (TiC-CLIP).** Surfaced repeatedly
  in schedule searches; all are continual/time-shifted pretraining with a distribution-shift axis
  SCMD does not have, and `singh2025infiniteschedule` + `ibrahim2024continual` already carry that
  literature's conclusion.
- **`2503.07329` — Assessing the Macro and Micro Effects of Random Seeds on Fine-Tuning LLMs.** Not
  fetched. Fine-tuning seeds on GLUE at 5 seeds; strictly weaker than `sellam2022multiberts` (25
  pretraining seeds, masked objective) and `hochlehnert2025soberlook` (20 seeds, pass@1), both of
  which SCMD now holds.
- **`2409.02060` (OLMoE)'s epsilon ablation.** Not fetched. One line in a MoE systems paper;
  `everett2024exponents` measures the same thing with a mechanism, a theory and tens of thousands of
  runs.

---

## Handoffs

- **→ agent C (diffusion objective).** `naveriani2026asrdlm`'s normaliser ablation is applied to an
  `α'_t / (1−α_t)`-weighted MDLM score at a **fixed** `t = 0.5`. Whether the normaliser choice and
  the loss weight are separable is a §6 question, and it sits directly beside `shi2025reweighted` and
  `jia2025stablemdm` (both held). If the `1/t` weight is revisited, the normaliser must be revisited
  in the same commit — they are one estimator. Also unfetched and yours if wanted: **`2601.22450`**
  (Tuning the Implicit Regularizer of Masked Diffusion Language Models, via a `k`-parity analysis) and
  **`2509.05056`** (Masked Diffusion Language Models with Frequency-Informed Training).
- **→ agent A (architecture).** `everett2024exponents`' main contribution is **per-layer learning-rate
  exponents and constants for standard parameterization, reported to outperform µP**, over tens of
  thousands of runs up to 26.8B. That is a §5.2 init/parameterization result, not an optimiser one; my
  note cites it and deliberately does not develop it. It also interacts with `yang2022mutransfer` and
  `lingle2024mutransfer` (both held).
- **→ agent B (positional / packing).** `krell2022packing` is in the tree and held; the second pass
  asked for its per-sequence-vs-per-token loss-weighting section to be cross-referenced. **That
  request is now partly superseded**: `naveriani2026asrdlm` and `morishita2017minibatch` cover the
  question from inside masked diffusion and from AR respectively. Still worth one sentence in
  `krell2022packing`'s note pointing at Finding 3 here.
- **→ G.5 / whoever owns R4's statistics.** `agarwal2021precipice` sits on the boundary with
  `card2020power`, `miller2024errorbars` and `mollersen2025multiplicity`. I filed it in G.4 because
  the decision it drives — *how many training runs to budget* — is a P4/P5 GPU-scheduling decision.
  If G.5 would rather own it, move the row; the note is written to survive either filing.

---

## Merge notes

- **12 PDFs added, 63.3 MB.** Individually: 2312.02696 **23.0 MB** and 2108.13264 **21.8 MB** are the
  two large ones (both figure-heavy; 2312.02696 is still below the existing largest, 2204.14198 at
  ~31.6 MB). The rest: 2407.05872 5.4 MB, 1706.05765 3.6 MB, 2505.21829 2.0 MB, 2310.07831 1.9 MB,
  2504.02507 1.7 MB, 2504.07086 1.4 MB, 2503.02844 0.9 MB, 2408.13359 0.7 MB, 2505.24788 0.5 MB,
  2604.14001 0.4 MB.
- **`.githooks/large-allowlist` carries a comment stating the PDF count and total size** and
  `test_the_allowlist_comment_states_the_pdf_count_it_actually_covers` asserts it. The comment read
  "190 PDFs, ~476 MB total, largest ~31.6 MB (2204.14198)" when this file was written; the directory
  stood at **241 PDFs** after my downloads, with siblings still adding. **The merger must recount, not
  arithmetic** — I did not edit the file.
- **`test_refs_quotes.py`'s anti-vacuity floors** (`MIN_CHECKED_FRAGMENTS = 100`,
  `MIN_QUOTING_NOTES = 30`) are stated to be raised with the library. This pass adds **133 fragments
  across 12 quoting notes**; the four passes together will move both floors well past their current
  values.
- **One PDF fetched and deleted**: `2510.03478`. Verified absent from `references/pdf/` at the end of
  this session, so `test_every_archived_pdf_is_claimed_by_a_bib_entry` sees no orphan from me.
- **I touched no PDF I did not fetch**, and no note I did not create.
- **Coverage-matrix rows worth updating** (`references/INDEX.md` §"Coverage by claim", the P4/P5
  table): §8.1 peak learning rate — add `kumar2025zclip` to the *bounds* column (the fixed clip is
  what fails when the peak is raised); §8.1 schedule — add `defazio2024linear` and
  `shen2024powerscheduler` to *bounds* (the epoch axis disagrees with the token axis; WSD is not
  token-count agnostic); §8.1 regularisation under repetition — add `liu2025dropdropout` to *bounds*;
  §9/R4 — add `hochlehnert2025soberlook` and `agarwal2021precipice`. Two rows that do not yet exist
  and probably should: **§8.1 betas** (primary `orvieto2025secretsauce`, bounds `marek2025smallbatch`
  / `ma2021warmup`) and **§8.1 EMA** (primary `karras2024posthocema`, bounds `busbridge2023scaleema` /
  `moralesbrotons2024ema` — no source covers a periodic data distribution).

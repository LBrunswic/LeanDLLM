# SCMD reference library — index

29 references supporting `../whitepaper.md`. Every arXiv ID was verified to resolve to the stated
paper on 2026-07-29, and every number the whitepaper reuses was checked against the archived PDF
(not against an abstract or a search snippet).

- **Notes** — `notes/<key>.md`: what it substantiates, verbatim quotes for cited numbers, caveats.
- **PDFs** — `pdf/<arxiv-id>.pdf`. 28 of 29; `robertson2009bm25` is a paywalled monograph.
- **BibTeX** — `scmd.bib`, keyed as below.
- **Audit** — `DISCREPANCIES.md`: what was wrong, what was corrected, and 10 unsourced risks.

---

## Tier A — cited in the whitepaper

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `prabhudesai2025diffusion` | Diffusion Beats Autoregressive in Data-Constrained Settings | arXiv 2507.15857 | **C2**; §2.3 data ceiling; §7.2 `C_crit` crossover | [pdf](pdf/2507.15857.pdf) |
| `ye2025beyond` | Beyond Autoregression: Discrete Diffusion for Complex Reasoning and Planning (MGDM) | ICLR 2025 · 2410.14157 | **C1**; the 6M/303M/13B comparison | [pdf](pdf/2410.14157.pdf) |
| `zhu2025premise` | Premise Selection for a Lean Hammer | arXiv 2506.07477 | §1.1, §9 — the **43.0%** bar | [pdf](pdf/2506.07477.pdf) |
| `wang2026diffusionproof` | Diffusion-Proof: Recipe for Formal Theorem Proving Beyond Auto-Regressive Generation | arXiv 2606.19315 | §1.1 prior art; **C3** (separate corrector) | [pdf](pdf/2606.19315.pdf) |
| `leang2026pythagoras` | Pythagoras-Prover: Advancing Efficient Formal Proving via Augmented Lean Formalisation | arXiv 2606.12594 | §6 tactic-granular masking; §2.2 context wall | [pdf](pdf/2606.12594.pdf) |
| `sahoo2024mdlm` | Simple and Effective Masked Diffusion Language Models (MDLM) | NeurIPS 2024 · 2406.07524 | §6 forward process + `1/t` NELBO; §8.1 | [pdf](pdf/2406.07524.pdf) |
| `yang2023leandojo` | LeanDojo: Theorem Proving with Retrieval-Augmented Language Models | NeurIPS 2023 oral · 2306.15626 | §1.1 ReProver incumbent; §7.3 leakage / `novel_premises` | [pdf](pdf/2306.15626.pdf) |
| `zhong2026parallelism` | Parallelism and Generation Order in Masked Diffusion Language Models | arXiv 2601.15593 | §9 AFP / Kendall's τ; **R5** | [pdf](pdf/2601.15593.pdf) |
| `sun2023difusco` | DIFUSCO: Graph-based Diffusion Solvers for Combinatorial Optimization | NeurIPS 2023 spotlight · 2302.08224 | §5.3 subset-selection precedent | [pdf](pdf/2302.08224.pdf) |
| `kapur2024syntaxtrees` | Diffusion On Syntax Trees For Program Synthesis | arXiv 2405.20519 | App. B — typed-denoising scale-up path | [pdf](pdf/2405.20519.pdf) |
| `shao2026constrained` | Constrained Code Generation with Discrete Diffusion (CDC) | arXiv 2605.16829 | App. B — constraints inside the denoising loop | [pdf](pdf/2605.16829.pdf) |
| `xin2025realprover` | REAL-Prover: Retrieval Augmented Lean Prover for Mathematical Reasoning | CSIAM Trans. Appl. Math. · 2505.20613 | §1.1 — premise-conditioned AR prior art | [pdf](pdf/2505.20613.pdf) |

## Tier B — added to substantiate previously uncited claims

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `muennighoff2023scaling` | Scaling Data-Constrained Language Models | NeurIPS 2023 · 2305.16264 | §1 C2, §2.3 — **origin of R_D\*** (15.4) | [pdf](pdf/2305.16264.pdf) |
| `hoffmann2022chinchilla` | Training Compute-Optimal Large Language Models | NeurIPS 2022 · 2203.15556 | §2.3 — every Chinchilla-optimal N | [pdf](pdf/2203.15556.pdf) |
| `chowdhery2022palm` | PaLM: Scaling Language Modeling with Pathways | JMLR 2023 · 2204.02311 | §2.2 — definition of MFU | [pdf](pdf/2204.02311.pdf) |
| `zaheer2017deepsets` | Deep Sets | NeurIPS 2017 · 1703.06114 | §5.1 — permutation invariance | [pdf](pdf/1703.06114.pdf) |
| `lee2019settransformer` | Set Transformer | ICML 2019 · 1810.00825 | §5.1 — attention route to invariance; cost argument | [pdf](pdf/1810.00825.pdf) |
| `vinyals2015pointer` | Pointer Networks | NeurIPS 2015 · 1506.03134 | §5.3 — the pointer head | [pdf](pdf/1506.03134.pdf) |
| `chen2021codex` | Evaluating Large Language Models Trained on Code | arXiv 2107.03374 | §9 — pass@k and its unbiased estimator | [pdf](pdf/2107.03374.pdf) |
| `first2023baldur` | Baldur: Whole-Proof Generation and Repair with LLMs | ESEC/FSE 2023 · 2303.04910 | §6 repair; **bounds C3** | [pdf](pdf/2303.04910.pdf) |
| `arriola2025blockdiffusion` | Block Diffusion (BD3-LM) | ICLR 2025 oral · 2503.09573 | §6 length / §5.2 scale-up; **R6** | [pdf](pdf/2503.09573.pdf) |
| `nie2025llada` | Large Language Diffusion Models (LLaDA) | arXiv 2502.09992 | §6 confidence-ordered unmasking; from-scratch precedent | [pdf](pdf/2502.09992.pdf) |
| `wu2025fastdllm` | Fast-dLLM: Training-free Acceleration of Diffusion LLM | arXiv 2505.22618 | §6 parallel decoding; §9 inference cost | [pdf](pdf/2505.22618.pdf) |
| `wu2025fastdllmv2` | Fast-dLLM v2: Efficient Block-Diffusion LLM | arXiv 2509.26328 | §1.1 — Diffusion-Proof's base; "neither from scratch" | [pdf](pdf/2509.26328.pdf) |
| `karpukhin2020dpr` | Dense Passage Retrieval for Open-Domain QA | EMNLP 2020 · 2004.04906 | §7.1 — distractor tiers, hard-negative mining | [pdf](pdf/2004.04906.pdf) |
| `robertson2009bm25` | The Probabilistic Relevance Framework: BM25 and Beyond | FnTIR 3(4), 2009 | §7.1 — `retrieval-hard` tier | — *paywalled* |
| `wu2021int` | INT: An Inequality Benchmark for Evaluating Generalization in Theorem Proving | ICLR 2021 · 2007.02924 | §11 P5 — forward-saturation generator | [pdf](pdf/2007.02924.pdf) |
| `ren2025deepseekproverv2` | DeepSeek-Prover-V2 | arXiv 2504.21801 | §1.1, §9 — AR state of the art on Lean 4 | [pdf](pdf/2504.21801.pdf) |

## On file as counter-evidence

| key | paper | why it is here | pdf |
|---|---|---|---|
| `du2026a3` | Autoregressive Models Rival Diffusion Models at ANY-ORDER Generation (A3) | Not cited by the whitepaper. Most direct published challenge to C1/C2 and to **R4**'s premise: §9's matched AR baseline is fixed-order. See `DISCREPANCIES.md` item 6. | [pdf](pdf/2601.13228.pdf) |

---

## Coverage by claim

| whitepaper claim / section | primary support | bounds or complicates it |
|---|---|---|
| **C1** — combinatorial tasks favour diffusion | `ye2025beyond`, `sun2023difusco` | `du2026a3`; Countdown-4 margin 0.9 pts |
| **C2** — data regime favours diffusion | `prabhudesai2025diffusion`, `muennighoff2023scaling`, `hoffmann2022chinchilla` | fitted on natural language, not Lean; validation-loss crossover ≠ pass@1 |
| **C3** — localised repair | `wang2026diffusionproof`, `shao2026constrained`, `kapur2024syntaxtrees` | `first2023baldur` — AR provers do repair |
| §5.1 permutation invariance | `zaheer2017deepsets`, `lee2019settransformer` | no cross-premise composition at encode time |
| §5.3 pointer head | `vinyals2015pointer`, `sun2023difusco` | parallel pointer emission untested |
| §6 diffusion formulation | `sahoo2024mdlm`, `leang2026pythagoras`, `nie2025llada`, `wu2025fastdllm` | `arriola2025blockdiffusion` (gradient variance); `<pad>` early termination |
| §7.1 distractors | `karpukhin2020dpr`, `robertson2009bm25` | lexical BM25 may be too easy |
| §7.3 splits | `yang2023leandojo` | `novel_premises` split not adopted |
| §9 evaluation | `chen2021codex`, `zhu2025premise`, `zhong2026parallelism` | 43.0% is an upper bound; pass@32 needs n > k |
| §11 P5 synthetic data | `wu2021int` | narrow domain; no distractor pressure |
| §2.2 / §2.3 budgets | `chowdhery2022palm`, `hoffmann2022chinchilla` | MFU excludes rematerialization |

## Provenance

- Fetched 2026-07-29 from `arxiv.org/pdf/<id>`; all 28 returned HTTP 200 with MIME `application/pdf`.
- Quotes in `notes/` were extracted with `pdftotext` from these exact files, so they are
  reproducible: `pdftotext -q pdf/<id>.pdf - | grep -n '<phrase>'`.
- `pdftotext` output collapses some math and ligatures; quotes are lightly repaired for readability
  (e.g. `RD∗` → `R_D*`) and any inserted words are marked with `[brackets]`.
- The four post-cutoff IDs (`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`, plus
  `2601.13228`) are **real and verified** — no need to re-litigate them in a future session.

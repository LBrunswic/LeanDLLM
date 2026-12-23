# SCMD reference library — index

**419 references** supporting `../whitepaper.md`. Every arXiv ID was verified to resolve to the
stated paper — Tiers A and B on 2026-07-29, Tiers C and E on 2026-08-01, Tier F on 2026-08-02, Tier
G on 2026-08-03 across three passes, Tier G.6 on 2026-08-07, Tier H on 2026-08-11, **Tiers I and
J on 2026-08-17**, **Tier K on 2026-09-16**, **Tier L on 2026-09-17** and **Tiers M and N on 2026-09-18** and **Tier O on 2026-12-23** — and every number the whitepaper reuses was checked against the archived PDF (not
against an abstract or a search snippet).

**219 of the 398 are Tier G**, the P4/P5 build surface: 198 added in three passes on 2026-08-03
(81, then 64, then 54), **Tier G.6's 8 added on 2026-08-07** for the macro-design axis those three
passes did not cover, and **Tier G.7's 13 added on 2026-08-09** for hyperparameter search
METHODOLOGY, on which the library previously had nothing at all. Tiers A–F are the 50 that preceded
them, Tier H is 4, **Tier I is 46** (the graph-tokenization and lossy-graph-embedding surface) and
**Tier J is 34** (the solution hunt), both added 2026-08-17 — Tier I asking what the literature *is*,
Tier J what could be *built*. **Tier K is 19** (P17: `<pad>` overweight, measured LR, optimiser),
added 2026-09-16. **Tier L is 7** (P17 Phase 0c follow-up: the stochastic-to-classical LR
phase-transition literature — Langevin/SDE models, edge-of-stability, the noisy quadratic model),
added 2026-09-17. **Tier M is 3** (the catapult / large-LR phase surface), added
2026-09-18. **Tier N is 16** (the P17 round-2 review: catapults from a mid-training checkpoint,
flatness-versus-generalisation, learning-rate schedule laws, critical batch size and anomalous
diffusion — plus two closures for sources `../doc/p16-literature.md` was already resting on without
a bib key), added 2026-09-18. **Tier O is 21** (the tokens-per-parameter ratio in theory and practice,
for the ICML paper's page-1 figure), added 2026-12-23. 50 + 219 + 4 + 46 + 34 + 19 + 7 + 3 + 16 + 21 = 419.

*This preamble's counts have been stale twice and are recomputed here rather than carried forward.*
They once read 256/250 against an actual 260/254, because Tier H's four were never folded in. Then
G.7 and I/J were written on branches that could not see each other, so each said 269 and 340 — both
right about the library it knew and both wrong about the merged one. The two key sets are disjoint,
so the 2026-08-22 merge is a plain union. These numbers are prose and no test asserts them; the
figures below are the directory's, and `MIN_KEYS` in `tests/unit/test_refs_library.py` is the one
that is checked.

- **Notes** — `notes/<key>.md`: what it substantiates, verbatim quotes for cited numbers, caveats.
- **PDFs** — `pdf/<arxiv-id>.pdf`. **407 of 419.** The twelve with no archived PDF have no arXiv
  preprint to archive, and each names and quotes its public copy in its own note:
  `robertson2009bm25` (paywalled Now Publishers monograph), `meng2009relevance` (Journal of Applied
  Logic 7(1)), `clune2024duper` (LIPIcs open access), `carneiro2019leantt` (CMU thesis, GitHub
  release), `huang2020tfixup` (PMLR v119), `wang2021posbert` (ICLR 2021 — every OpenReview
  endpoint now answers HTTP 403; the note carries the Wayback Machine command that recovers it),
  Tier G.7's `bergstra2012randomsearch` (JMLR 13 — searched, zero arXiv hits on the exact title),
  and Tier I's four pre-arXiv or proceedings-only classics: `shervashidze2011wl` (JMLR 12, open
  access), `shiv2019treepe` (NeurIPS 2019 proceedings), `schulz2012fingerprint` (IJCAR 2012, LNCS
  7364) and `schulz2013fvindexing` (LNAI 7788) — the last two from the author's own paper index at
  eprover.org — and Tier J's `schneider2025slottedegraphs` (PLDI 2025 / PACMPL 9). Each of the five
  carries a `curl` line that recovers the exact bytes.
  This list is `NO_PDF` in `tests/unit/test_refs_library.py`; the two must agree. **A NO_PDF entry
  is outside `test_refs_quotes.py`'s reach** — its quotes were checked by hand against the copy its
  note names, and nothing re-checks them on later runs. That is the standing cost of the row, and
  Tier I doubled the number of rows paying it, deliberately: a review of depth-*k* graph encodings
  that cannot cite the Weisfeiler-Lehman subtree kernel is not a review.
- **Quotes** — every block quote in a `notes/<key>.md` that has an archived PDF is checked against
  that PDF's `pdftotext` output by `tests/unit/test_refs_quotes.py`. A quote nobody can reproduce
  is a red test, not a paragraph a later reader has to catch.
- **BibTeX** — `scmd.bib`, keyed as below.
- **Audit** — `DISCREPANCIES.md`: what was wrong, what was corrected, and 10 unsourced risks.
- **Solutions** — `SOLUTIONS.md`: one row per open problem in `../WORK_REVIEW.md` and §10, and
  whether anything published or public solves it. **Four say "nothing does, and here is why" —
  read it before searching for a library.**

Consistency across `INDEX.md`, `scmd.bib`, `CLAUDE.md`'s copy of this table and the whitepaper's
Appendix B is asserted by `tests/unit/test_refs_library.py`, not by hand.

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

## Tier C — added to close §10's uncited risk surface

R1, R2, R3, R4, R6, R7 and R9 carried no citation at all; R9 additionally claimed *"no literature
precedent to fall back on"* for a mitigation with nine years of precedent. These ten close most of
that surface. Added 2026-08-01; see `SOLUTIONS.md` for the problem each answers.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `xue2025anyorder` | Any-Order GPT as Masked Diffusion Model: Decoupling Formulation and Architecture | arXiv 2506.19935 | §9 matched baseline; **R4** — AR-vs-MDM comparisons are architecturally confounded | [pdf](pdf/2506.19935.pdf) |
| `yu2026revise` | Revise, Don't Freeze: Sampler-Matched Training for Self-Correcting Masked Diffusion LMs | arXiv 2606.01026 | §6 repair loop; **bounds C3** — *preservation bias* | [pdf](pdf/2606.01026.pdf) |
| `wang2025remdm` | Remasking Discrete Diffusion Models with Inference-Time Scaling (ReMDM) | arXiv 2503.00307 | §6 remasking sampler; **C3** | [pdf](pdf/2503.00307.pdf) |
| `zhang2026reflective` | Multi-Turn Reflective Masking Elicits Reasoning in Mask Diffusion Models | arXiv 2606.16700 | **C3** — the local-edit mechanism, stated independently | [pdf](pdf/2606.16700.pdf) |
| `gong2025diffullama` | Scaling Diffusion Language Models via Adaptation from Autoregressive Models | ICLR 2025 · 2410.17891 | **R11** — the general AR→diffusion result | [pdf](pdf/2410.17891.pdf) |
| `kim2025flexmdm` | Any-Order Flexible Length Masked Diffusion | arXiv 2509.01025 | **R6** — variable length by token insertion | [pdf](pdf/2509.01025.pdf) |
| `pannatier2024sigmagpt` | σ-GPTs: A New Approach to Autoregressive Models | arXiv 2404.09562 | §9's optional any-order AR arm | [pdf](pdf/2404.09562.pdf) |
| `see2017pointergen` | Get To The Point: Summarization with Pointer-Generator Networks | ACL 2017 · 1704.04368 | **R9** — the `p_gen` soft switch | [pdf](pdf/1704.04368.pdf) |
| `merity2017pointersentinel` | Pointer Sentinel Mixture Models | ICLR 2017 · 1609.07843 | **R9** — the sentinel gate | [pdf](pdf/1609.07843.pdf) |
| `mikula2024magnushammer` | Magnushammer: A Transformer-Based Approach to Premise Selection | ICLR 2024 · 2303.04488 | §7.1 dense `retrieval-hard` tier; `DISCREPANCIES` risk (e) | [pdf](pdf/2303.04488.pdf) |

## Tier E — added for the data-pipeline surface (S7/S8)

Added **2026-08-01, second pass**, against the question "does anything published or public solve a
problem this build currently has?". These six answer the parts of the pipeline being written now:
§7.1's four distractor tiers, §5.1's invariance, §11's synthetic path. `SOLUTIONS.md` carries the
disposition of each — including the two that **change what S7 should measure** rather than merely
citing it. Lettered E because Tier D is the pinned-repo tier and keeps its letter; it sits after
this table in the file for that reason.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `wu2025alchemy` | Alchemy: Amplifying Theorem-Proving Capability through Symbolic Mutation | ICLR 2025 · 2410.15748 | §7.1 `near-miss` — symbolic mutation of mathlib at scale, with the **inverse** acceptance test; §11 P5 | [pdf](pdf/2410.15748.pdf) |
| `xin2024deepseekprover` | DeepSeek-Prover: Advancing Theorem Proving in LLMs through Large-Scale Synthetic Data | arXiv 2405.14333 | §7.1 `near-miss` verification — hypothesis rejection, and proving the negation for a two-sided certificate | [pdf](pdf/2405.14333.pdf) |
| `qu2021rocketqa` | RocketQA: An Optimized Training Approach to Dense Passage Retrieval | NAACL 2021 · 2010.08191 | §7.1 `retrieval-hard` — **false negatives** in BM25-mined hard negatives; §9 `premise_precision` | [pdf](pdf/2010.08191.pdf) |
| `meng2009relevance` | Lightweight Relevance Filtering for Machine-Generated Resolution Problems (MePo) | J. Applied Logic 7(1), 2009 | §7.1 — the ITP precedent for lexical relevance over formal statements; a prior for `b` | — *journal* |
| `chen2024premiseorder` | Premise Order Matters in Reasoning with Large Language Models | ICML 2024 · 2402.08939 | §5.1 — the **motivation** for permutation invariance; §7.1's shuffle mandate; S17's BASE-shuffled arm | [pdf](pdf/2402.08939.pdf) |
| `mirzadeh2025gsmsymbolic` | GSM-Symbolic: Understanding the Limitations of Mathematical Reasoning in LLMs | ICLR 2025 · 2410.05229 | §7.1 — measured cost of one plausible irrelevant clause (up to 65%); **R2** calibration | [pdf](pdf/2410.05229.pdf) |

## On file as counter-evidence

| key | paper | why it is here | pdf |
|---|---|---|---|
| `du2026a3` | Autoregressive Models Rival Diffusion Models at ANY-ORDER Generation (A3) | Not cited by the whitepaper. Most direct published challenge to C1/C2 and to **R4**'s premise: §9's matched AR baseline is fixed-order. See `DISCREPANCIES.md` item 6. | [pdf](pdf/2601.13228.pdf) |

`xue2025anyorder` is filed in Tier C rather than here because it substantiates §9's baseline design —
but its reframing of MDM as Any-Order AR is `du2026a3`'s argument by a second route, and the two
together are the standing challenge to C1's framing. It appears in both columns of the matrix below.

## Tier F — added at the S7b substrate fork (2026-08-02)

Added when GAP-M2-008 fired: the solutions survey for the universe-rigidity failure of the
hypothesis substrate. Two foundational sources pin that the rigidity is the type theory; three
supply the working precedent for the **minted-globals** candidate (declaration-level polymorphism,
instantiated per use; premises reified as named global facts). Lettered F because D and E keep
their letters; it sits after the counter-evidence table for the same reason E does.

**All five rows were re-verified against their sources on 2026-08-02 and three were corrected**
(`blanchette2013enctypes`'s quotes were unreproducible; `qian2025leanauto` and `clune2024duper` were
over-read). Each note now carries the correction and the `pdftotext | grep` line that reproduces
every quote. The tier was added fast, at a fork, which is exactly when a citation gets stretched to
fit the decision it is supporting.

| key | paper | substantiates | local |
|---|---|---|---|
| `carneiro2019leantt` | The Type Theory of Lean (MS thesis, CMU 2019) | §7.1 fork — "(There are no universe binding operations, so all variables are free.)" (§6.1, p. 33); the §2.8 Coq duplicate-constants passage, which is **per-instantiation** and so *not* a substrate precedent — see the note | [notes](notes/carneiro2019leantt.md) · *no pdf (GitHub release, URL in note)* |
| `clune2024duper` | Duper (ITP 2024) | §7.1 fork — per-use universe instantiation of named premises. **Not** a minting precedent: its Skolems are internal clause symbols, never `addDecl`'d — see the note's warning | [notes](notes/clune2024duper.md) · *no pdf (LIPIcs open access, URL in note)* |
| `qian2025leanauto` | Lean-auto (CAV 2025) | §7.1 fork — Lean-4 monomorphisation ("sound … incomplete") and universe lifting, which the paper implements as a *sound* translation (`GLift`, Thm 5). Unavailable to SCMD for SCMD's reasons, not the paper's — see the note | [notes](notes/qian2025leanauto.md) · [pdf](pdf/2505.14929.pdf) |
| `blanchette2013enctypes` | Encoding Monomorphic and Polymorphic Types (LMCS 2016) | §7.1 fork — the encodings taxonomy; monomorphisation's "nonmodular nature" = the deployment constraint | [notes](notes/blanchette2013enctypes.md) · [pdf](pdf/1609.08916.pdf) |
| `wang2023legoprover` | LEGO-Prover (ICLR 2024) | §7.1 fork — the one **found** precedent reifying premises into the checked artifact: named file-scope globals, never binders | [notes](notes/wang2023legoprover.md) · [pdf](pdf/2310.00656.pdf) |

## Tier G — the P4/P5 build surface

**145 entries, added 2026-08-03 in two passes**, closing the gap that mattered most: the library was
strong on masked-diffusion *formulation*, premise retrieval and theorem proving, and nearly empty on
the four things P4 and P5 actually have to decide — transformer architecture, context and positional
design, diffusion-LM hyperparameters, and the pretraining optimisation recipe. The first pass was 81
entries by five parallel research agents against `plan/P4-model/` and `plan/P5-train/`, quote-verified
as a whole: **822 block-quote fragments across 81 notes, 0 unreproducible** after seven withdrawals.

**The second pass added 64** — 17 architecture, 17 context, 14 diffusion, 16 pretraining — by four
agents each briefed with the specific questions the first pass had left open and each holding
disjoint file territory. It landed **0 withdrawals**: every fragment in all 64 notes reproduced
against its archived PDF on the first run of `test_refs_quotes.py` after the merge. The difference
from the first pass is that these agents were told to verify with `pdftotext` *before* writing a
quote rather than after, and were shown the first pass's own defect table.

Every entry carries, in its manifest and its note, the **scale it was validated at**. That is the
load-bearing metadata for this tier: SCMD is 47M–145M parameters, from scratch, bidirectional,
encoder-decoder, masked-diffusion, on ~31.6M tokens repeated 100×, on one consumer GPU, and most of
this literature is decoder-only autoregressive, ≥1B, single-epoch, on clusters. A recipe validated
only at 7B on 1T unique tokens is a weak prior here and each note says so.

**Seven quotes were withdrawn during verification**, four of them substantive — a fabricated
sentence, a misattribution of prior work's result to the citing paper, a reversed quote and a wrong
magnitude. They are recorded in `DISCREPANCIES.md` rather than silently repaired.

### Tier G.1 — Architecture — normalisation, activations, attention, init, tying, depth, cross-attention, output heads

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `ainslie2023gqa` | GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints | EMNLP 2023 · 2305.13245 | whitepaper §5.2 (attention head design) and §5.4 (throughput) — it is an encoder-decoder study that explicitly applies GQA to cross-attention, so it… | [pdf](pdf/2305.13245.pdf) |
| `alayrac2022flamingo` | Flamingo: a Visual Language Model for Few-Shot Learning | NeurIPS 2022 · 2204.14198 | whitepaper §5.1/§5.3 — cross-attention design: how to initialise the cross-attention pathway, and how often to insert cross-attention layers. | [pdf](pdf/2204.14198.pdf) |
| `batley2026leviathan` | Leviathan: Decoupling Input and Output Representations in Language Models | arXiv preprint · 2601.22040 | whitepaper §5.3 ('output vocab head tied to the token embedding') — a controlled, scale-resolved measurement of tying with a fully untied arm, at… | [pdf](pdf/2601.22040.pdf) |
| `gu2025attentionsink` | When Attention Sink Emerges in Language Models: An Empirical View | ICLR 2025 · 2410.10781 | whitepaper §5.2 (the attention softmax) and R5/R10 — a controlled study of attention sinks in ~60M LMs pretrained from scratch, with the same d/L/H… | [pdf](pdf/2410.10781.pdf) |
| `henry2020qknorm` | Query-Key Normalization for Transformers | Findings of EMNLP 2020 · 2010.04245 | whitepaper §5.2 (attention) — the origin of QK-Norm, measured on 31M-48M encoder-decoders trained from scratch on 10k-214k examples, which is SCMD's… | [pdf](pdf/2010.04245.pdf) |
| `kim2025perilin` | Peri-LN: Revisiting Normalization Layer in the Transformer Architecture | ICML 2025 · 2502.02732 | whitepaper §5.2 ('pre-norm LayerNorm') and R8 — normalisation placement, with 5 seeds per cell at 400M/1.5B/3.2B. | [pdf](pdf/2502.02732.pdf) |
| `liu2024mobilellm` | MobileLLM: Optimizing Sub-billion Parameter Language Models for On-Device Use Cases | ICML 2024 · 2402.14905 | whitepaper §5.2 — the only large iso-parameter depth-vs-width sweep run at 125M and 350M, i.e. straddling SCMD's tiers instead of extrapolating down… | [pdf](pdf/2402.14905.pdf) |
| `narang2021modifications` | Do Transformer Modifications Transfer Across Implementations and Applications? | EMNLP 2021 · 2102.11972 | whitepaper §5.1/§5.2 — the closest control experiment to SCMD's regime: a 223M encoder-decoder on a masked-denoising objective, ~40 modifications… | [pdf](pdf/2102.11972.pdf) |
| `rybakov2024stability` | Methods of Improving LLM Training Stability | arXiv preprint · 2410.16682 | whitepaper §5.2 (attention normalisation) and R9 — the only head-to-head ablation of seven logit-control mechanisms under one recipe, reporting both… | [pdf](pdf/2410.16682.pdf) |
| `shazeer2020glu` | GLU Variants Improve Transformer | arXiv preprint · 2002.05202 | whitepaper §5.2 (the MLP) and §5.4 (parameter accounting) — the origin of both the GEGLU result and the 2/3-width rule that makes a 'same params'… | [pdf](pdf/2002.05202.pdf) |
| `stollenwerk2026oec` | Output Embedding Centering for Stable LLM Pretraining | arXiv preprint (under review) · 2601.02031 | R9 (pointer/vocab logit competition) and §5.3/§8.1 — a 350-run controlled comparison of baseline vs logit soft-capping vs z-loss vs output-embedding… | [pdf](pdf/2601.02031.pdf) |
| `wang2022deepnet` | DeepNet: Scaling Transformers to 1,000 Layers | IEEE TPAMI 2024 · 2203.00555 | whitepaper §5.2 (initialisation) — the only source found that derives separate encoder and decoder initialisation constants for an encoder-decoder… | [pdf](pdf/2203.00555.pdf) |
| `zhang2025redllm` | Encoder-Decoder or Decoder-Only? Revisiting Encoder-Decoder Large Language Model | arXiv preprint · 2510.26622 | whitepaper §5.1 (the encoder-decoder choice) and R4 (matched-baseline methodology) — the only modern scaling-law comparison of encoder-decoder vs… | [pdf](pdf/2510.26622.pdf) |
| `zhao2026stilltransfer` | Most Transformer Modifications Still Do Not Transfer at 1-3B: A 2020-2026 Update to Narang et al. (2021) with Downstream Evaluation and a Noise Floor | arXiv preprint · 2605.20798 | R4 — the methodological case for gating on a downstream metric with a measured multi-seed noise floor rather than on loss; and §5.2, where it prices… | [pdf](pdf/2605.20798.pdf) |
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
| `tay2022scale` | Scale Efficiently: Insights from Pre-training and Fine-tuning Transformers | ICLR 2022 · 2109.10686 | whitepaper §5.2 — 100+ T5 **encoder-decoder** checkpoints with depth, width, `d_kv` and head count scaled independently; the `Small 32EL` row scales only the encoder (143M) and beats the 1.6× larger 223M `Base` downstream (AVG 79.81 vs 79.16) while holding the worse pre-training loss of the two (Ppl(C4) −1.897 vs −1.752) — an upstream/downstream inversion, not a table-wide worst (Table 4's `Small` and `Mini-8L` are lower still) | [pdf](pdf/2109.10686.pdf) |
| `shleifer2021normformer` | NormFormer: Improved Transformer Pretraining with Extra Normalization | arXiv preprint · 2110.09456 | whitepaper §5.2 and R8 — pre-norm's own gradient-magnitude mismatch and three cheap fixes, measured from **125M** including a masked-LM arm; its 125M rows also show a 5× peak-LR change moving perplexity by 0.02 | [pdf](pdf/2110.09456.pdf) |
| `wang2022magneto` | Foundation Transformers (MAGNETO) | arXiv preprint · 2210.06423 | whitepaper §5.2/§5.1 — Sub-LN plus a DeepNet-derived **encoder-decoder** initialisation with separate encoder and decoder constants and an explicit cross-attention policy; masked-LM and 18+18-layer `d=512` MT arms | [pdf](pdf/2210.06423.pdf) |
| `geiping2023cramming` | Cramming: Training a Language Model on a Single GPU in One Day | ICML 2023 · 2212.14034 | whitepaper §5.2/§5.4 — the closest published budget to SCMD's (one consumer GPU, one day, masked LM from scratch) with every architecture line re-ablated; the one source that finds deep-and-narrow, GLU compensation, extra LNs and embedding decoupling all worthless | [pdf](pdf/2212.14034.pdf) |
| `portes2023mosaicbert` | MosaicBERT: A Bidirectional Encoder Optimized for Fast Pretraining | NeurIPS 2023 · 2312.17482 | whitepaper §5.2/§8.1 — a seed-resolved (n=5) Pareto curve for a 137M bidirectional encoder; the GLU parameter policy opposite to Cramming's, plus a measured claim that LayerNorm runs safely in bf16 | [pdf](pdf/2312.17482.pdf) |
| `warner2024modernbert` | Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder | arXiv preprint · 2412.13663 | whitepaper §5.2/§5.3 — **149M at `d = 768`, SCMD's `main-150M` budget exactly, spent on 22 layers with a 1.5×d GeGLU FFN**; LayerNorm≈RMSNorm and GeGLU≈SwiGLU ablations at the 8–20B-token scale; hardware shape rules fitted on a basket including the RTX 4090 | [pdf](pdf/2412.13663.pdf) |
| `walsh2025olmo2` | 2 OLMo 2 Furious | arXiv preprint · 2501.00656 | whitepaper §5.2 and R8 — the only source that ablates normalisation placement **and** QK-norm together and reports that neither works alone, corroborating `DISCREPANCIES.md` G-2's confound; also abandons depth-scaled init for a flat `N(0, 0.02)` | [pdf](pdf/2501.00656.pdf) |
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

### Tier G.2 — Context length — positional design, the many-short-sequences regime, retrieval position bias

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `ainslie2023colt5` | CoLT5: Faster Long-Range Transformers with Conditional Computation | EMNLP 2023 · 2303.09752 | whitepaper §5.2/§5.4 — conditional computation over items, aimed at the fact that 61 of SCMD's 64 slots are distractors on average. | [pdf](pdf/2303.09752.pdf) |
| `chen2024densex` | Dense X Retrieval: What Retrieval Granularity Should We Use? | EMNLP 2024 · 2312.06648 | whitepaper §5.2/§8.1 — the K x Lp budget split, framed as allocation of a fixed token budget across a fixed number of items rather than as a… | [pdf](pdf/2312.06648.pdf) |
| `cuconasu2024powerofnoise` | The Power of Noise: Redefining Retrieval for RAG Systems | SIGIR 2024 · 2401.14887 | whitepaper §7.1 — the composition of the K=64 slot set; §10 R2; §7.1 GAP-M2-002. | [pdf](pdf/2401.14887.pdf) |
| `dejong2023fido` | FiDO: Fusion-in-Decoder optimized for stronger performance and faster inference | Findings of ACL 2023 · 2212.08153 | whitepaper §5.2/§5.4 — closed-form FLOP and operational-intensity expressions for a K-item encoder plus a cross-attending decoder, evaluable at… | [pdf](pdf/2212.08153.pdf) |
| `haviv2022nopos` | Transformer Language Models without Positional Encodings Still Learn Positional Information | Findings of EMNLP 2022 · 2203.16634 | whitepaper §5.1/§8.1 — SCMD's learned absolute positional embeddings in two bidirectional stacks; settles whether NoPE is admissible (it is not) and… | [pdf](pdf/2203.16634.pdf) |
| `hofstatter2023fidlight` | FiD-Light: Efficient and Effective Retrieval-Augmented Text Generation | SIGIR 2023 · 2209.14290 | whitepaper §5.2 — the per-slot latent-bottleneck option (keep only the first k encoder vectors of each premise in the decoder's memory). | [pdf](pdf/2209.14290.pdf) |
| `hsia2025ragged` | RAGGED: Towards Informed Design of Scalable and Stable RAG Systems | arXiv preprint · 2403.09040 | whitepaper §7.1/§5.2 — how quality scales with the number of retrieved items, and the finding that the answer is a property of the consumer rather… | [pdf](pdf/2403.09040.pdf) |
| `izacard2021fid` | Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering | EACL 2021 · 2007.01282 | whitepaper §5.1/§5.2 — SCMD's premise encoder IS Fusion-in-Decoder; the only measurement of how quality scales with the number of… | [pdf](pdf/2007.01282.pdf) |
| `jaegle2022perceiverio` | Perceiver IO: A General Architecture for Structured Inputs & Outputs | ICLR 2022 · 2107.14795 | whitepaper §5.2 — the latent-bottleneck alternative to cross-attending over a 5,248-position memory; §5.3 output queries. | [pdf](pdf/2107.14795.pdf) |
| `kazemnejad2023nope` | The Impact of Positional Encoding on Length Generalization in Transformers | NeurIPS 2023 · 2305.19466 | whitepaper §5.1/§8.1 — the reference from-scratch comparison of APE/RoPE/ALiBi/T5-bias/NoPE at ~107M, and the reason its headline does not transfer… | [pdf](pdf/2305.19466.pdf) |
| `ke2021tupe` | Rethinking Positional Encoding in Language Pre-training | ICLR 2021 · 2006.15595 | whitepaper §5.1/§8.1 — the closest setting in the literature to SCMD's encoder: a bidirectional stack at fixed length with learned absolute positions… | [pdf](pdf/2006.15595.pdf) |
| `lasri2022wordorder` | Word Order Matters when you Increase Masking | arXiv preprint · 2211.04427 | whitepaper §6 x §5.1 — the interaction between mask rate and the value of positional information, in a bidirectional masked LM. SCMD samples t ~… | [pdf](pdf/2211.04427.pdf) |
| `liu2024lostinmiddle` | Lost in the Middle: How Language Models Use Long Contexts | TACL 2024 · 2307.03172 | whitepaper §5.1 — the magnitude of the position bias SCMD's structural invariance removes; §9's shuffled ablation; §7.1/R2 K-saturation. | [pdf](pdf/2307.03172.pdf) |
| `press2022alibi` | Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation | ICLR 2022 · 2108.12409 | whitepaper §5.1/§8.1 — the implementation cost of each positional scheme, which is what decides whether haviv2022nopos's 2.10 ppl is worth collecting… | [pdf](pdf/2108.12409.pdf) |
| `sinha2022curiousape` | The Curious Case of Absolute Position Embeddings | Findings of EMNLP 2022 · 2210.12574 | whitepaper §5.1 — the failure mode of learned absolute position tables (position-specific overfitting), and the structural property that exempts SCMD… | [pdf](pdf/2210.12574.pdf) |
| `wang2025blockattention` | Block-Attention for Efficient Prefilling | ICLR 2025 · 2409.15355 | whitepaper §5.1 — the direct ablation of SCMD's core structural choice: block-diagonal attention over K retrieved items with per-item position reset. | [pdf](pdf/2409.15355.pdf) |
| `wang2025pine` | Eliminating Position Bias of Language Models: A Mechanistic Approach | ICLR 2025 · 2407.01100 | whitepaper §5.1 — the only head-to-head comparison of two DIFFERENT provably position-invariant architectures, one of which is SCMD's. | [pdf](pdf/2407.01100.pdf) |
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

### Tier G.3 — Diffusion-LM hyperparameters — schedules, time sampling, loss weighting, masking, decoding

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `austin2021d3pm` | Structured Denoising Diffusion Models in Discrete State-Spaces | NeurIPS 2021 · 2107.03006 | whitepaper §6 — provenance of the absorbing-state formulation and of the linear masking schedule; the auxiliary CE term | [pdf](pdf/2107.03006.pdf) |
| `chao2025mdmprime` | Beyond Masked and Unmasked: Discrete Diffusion Models via Partial Masking | NeurIPS 2025 · 2505.18495 | whitepaper §6 — masking granularity, **against** `p_tac = 0.5`: the only granularity measurement runs the opposite way (*finer* than a token wins, OWT PPL 21.52 → 15.36) | [pdf](pdf/2505.18495.pdf) |
| `dieleman2022cdcd` | Continuous diffusion for categorical data | arXiv preprint (DeepMind), Dec 2022 · 2211.15089 | whitepaper §6 — time sampling and conditioning-mask construction; §8.1 — sampling-step spacing | [pdf](pdf/2211.15089.pdf) |
| `fujinuma2026infilling` | Unlocking Prompt Infilling Capability for Diffusion Language Models | arXiv preprint (Patronus AI / Tohoku University, RIKEN), Apr 2026 · 2604.03677 | whitepaper §6 conditioning — the measured cost of never corrupting the conditioning block | [pdf](pdf/2604.03677.pdf) |
| `jia2025stablemdm` | Bringing Stability to Diffusion: Decomposing and Reducing Variance of Training Masked Diffusion Models | arXiv preprint (Cambridge / Qwen team, Alibaba / Peking University), Nov 2025 · 2511.18159 | R8 (MDM training instability); whitepaper §6/§8.1 time sampling; R4 (variance is not matched between the MDM and AR arms) | [pdf](pdf/2511.18159.pdf) |
| `kim2025tokenordering` | Train for the Worst, Plan for the Best: Understanding Token Ordering in Masked Diffusions | ICML 2025 (venue not printed on the arXiv title page) · 2502.06768 | whitepaper §8.1 sampling ('confidence-ordered unmasking'); R5; R4 as a small-scale MDM-vs-ordered-AR precedent | [pdf](pdf/2502.06768.pdf) |
| `kingma2021vdm` | Variational Diffusion Models | NeurIPS 2021 · 2107.00630 | whitepaper §6/§8.1 — how `t` is sampled; the schedule-invariance theorem MD4 transports to discrete data | [pdf](pdf/2107.00630.pdf) |
| `nichol2021improvedddpm` | Improved Denoising Diffusion Probabilistic Models | ICML 2021 (venue not printed on the arXiv title page) · 2102.09672 | whitepaper §6/§8.1 — importance sampling of `t`; the origin of the cosine schedule | [pdf](pdf/2102.09672.pdf) |
| `ou2024radd` | Your Absorbing Discrete Diffusion Secretly Models the Conditional Distributions of Clean Data | ICLR 2025 · 2406.03736 | whitepaper §5/§6 (the timestep input); §6 loss weighting; §8.1 step count; C1 | [pdf](pdf/2406.03736.pdf) |
| `peng2025pathplanning` | Path Planning for Diffusion Language Model Sampling | arXiv preprint (Duke / Mila / Oxford / UPenn), v5 Mar 2026 · 2502.03540 | whitepaper §8.1 sampling and C3 (verifier-guided repair); R5 | [pdf](pdf/2502.03540.pdf) |
| `schiff2025guidance` | Simple Guidance Mechanisms for Discrete Diffusion Models | ICLR 2025 · 2412.10193 | whitepaper §6 conditioning / §8.1 sampling; R4 | [pdf](pdf/2412.10193.pdf) |
| `sedykh2026stepsched` | Not All Denoising Steps Are Equal: Model Scheduling for Faster Masked Diffusion Language Models | arXiv preprint, Apr 2026 · 2604.02340 | whitepaper §8.1 — the 32/64-step budget; R8 — a per-`t` sensitivity profile | [pdf](pdf/2604.02340.pdf) |
| `shi2024md4` | Simplified and Generalized Masked Diffusion for Discrete Data | NeurIPS 2024 (venue not printed on the arXiv title page) · 2406.04329 | whitepaper §6 — whether the masking schedule matters; §8.1 — the 32/64-step sampling grid | [pdf](pdf/2406.04329.pdf) |
| `shi2025reweighted` | Demystifying Diffusion Objectives: Reweighted Losses are Better Variational Bounds | arXiv preprint (Google DeepMind), Nov 2025 · 2511.19664 | whitepaper §6/§8.1 — the `1/t` continuous-time NELBO weight; R4 (pass@1 is a generation metric, not a likelihood metric) | [pdf](pdf/2511.19664.pdf) |
| `wang2026blockwise` | On the Trainability of Masked Diffusion Language Models via Blockwise Locality | arXiv preprint (Fudan University / Alibaba Group), Apr 2026 · 2604.24832 | R8 (training instability at SCMD's scale); R4 (single-seed comparisons are not decisive) | [pdf](pdf/2604.24832.pdf) |
| `zheng2024timeagnostic` | Masked Diffusion Models are Secretly Time-Agnostic Masked Models and Exploit Inaccurate Categorical Sampling | ICLR 2025 · 2409.02908 | whitepaper §6 (the time input) and §8.1 (the sampler); R4 (published MDM-beats-AR text results were partly a numerics artefact) | [pdf](pdf/2409.02908.pdf) |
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

### Tier G.4 — Pretraining design — optimiser, schedule, batch, HP transfer, stability, repetition

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `ajroldi2025averaging` | When, Where and Why to Average Weights? | arXiv preprint (ELLIS Institute Tübingen · MPI-IS · Tübingen AI Center), 2025 · 2502.06761 | whitepaper §8.1 EMA 0.999 (EMA weights are what gets evaluated) | [pdf](pdf/2502.06761.pdf) |
| `bergsma2025d2z` | Straight to Zero: Why Linearly Decaying the Learning Rate to Zero Works Best for LLMs | ICLR 2025 (Cerebras Systems) · 2502.15938 | whitepaper §8.1 'cosine peak->3e-5' and wd 0.1 | [pdf](pdf/2502.15938.pdf) |
| `dangelo2024weightdecay` | Why Do We Need Weight Decay in Modern Deep Learning? | NeurIPS 2024 (EPFL) · 2310.04415 | whitepaper §8.1 wd 0.1 and bf16 autocast | [pdf](pdf/2310.04415.pdf) |
| `hagele2024cooldown` | Scaling Laws and Compute-Optimal Training Beyond Fixed Training Durations | NeurIPS 2024 (EPFL · Hugging Face) · 2405.18392 | whitepaper §8.1 LR schedule and EMA 0.999; the multi-configuration-in-a-week constraint | [pdf](pdf/2405.18392.pdf) |
| `hu2024minicpm` | MiniCPM: Unveiling the Potential of Small Language Models with Scalable Training Strategies | COLM 2024 (Tsinghua University · Modelbest) · 2404.06395 | whitepaper §8.1 LR schedule (origin of WSD) and effective batch | [pdf](pdf/2404.06395.pdf) |
| `kosson2024warmup` | Analyzing & Reducing the Need for Learning Rate Warmup in GPT Training | NeurIPS 2024 (EPFL) · 2410.23922 | whitepaper §8.1 warmup 2,000 optimizer steps | [pdf](pdf/2410.23922.pdf) |
| `li2025steplaw` | Predictable Scale: Part I, Step Law – Optimal Hyperparameter Scaling Law in Large Language Model Pre-training | arXiv preprint (StepFun / Fudan / Xi'an Jiaotong / Megvii), 2025 · 2503.04715 | whitepaper §8.1 peak LR (6e-4 / 3e-4) and effective batch — closed-form optima for both, fitted over 3,700 models | [pdf](pdf/2503.04715.pdf) |
| `lingle2024mutransfer` | An Empirical Study of µP Learning Rate Transfer | arXiv preprint, 2024 (v6 2025) · 2404.05728 | whitepaper §8.1 peak LR transfer and wd 0.1 under torch.optim.AdamW | [pdf](pdf/2404.05728.pdf) |
| `mccandlish2018noisescale` | An Empirical Model of Large-Batch Training | arXiv preprint (OpenAI), 2018 · 1812.06162 | whitepaper §8.1 effective batch 64 / micro-batch 32 x accum 2 | [pdf](pdf/1812.06162.pdf) |
| `takase2025spike` | Spike No More: Stabilizing the Pre-training of Large Language Models | COLM 2025 (SB Intuitions · Tohoku University) · 2312.16903 | whitepaper §8.1 grad clip 1.0; R8; §5's embedding/tying design | [pdf](pdf/2312.16903.pdf) |
| `wang2025adamwwd` | How to set AdamW's weight decay as you scale model and dataset size | ICML 2025 (Johns Hopkins University · University of Bristol) · 2405.13698 | whitepaper §8.1 wd 0.1 and the pilot->main LR step | [pdf](pdf/2405.13698.pdf) |
| `wen2025optimizers` | Fantastic Pretraining Optimizers and Where to Find Them | arXiv preprint (Stanford University), 2025 · 2509.02046 | whitepaper §8.1 optimiser + peak LR; R4's matched-baseline methodology | [pdf](pdf/2509.02046.pdf) |
| `wettig2023masking` | Should You Mask 15% in Masked Language Modeling? | EACL 2023 (Princeton University) · 2202.08005 | whitepaper §8.1 effective batch (supervised tokens per step); §6 time sampling | [pdf](pdf/2202.08005.pdf) |
| `wortsman2023proxies` | Small-scale proxies for large-scale Transformer training instabilities | ICLR 2024 (Google DeepMind) · 2309.14322 | whitepaper §8.1 grad clip / wd / warmup / peak LR; R8's detectors; R9's logit calibration | [pdf](pdf/2309.14322.pdf) |
| `xue2023repeat` | To Repeat or Not To Repeat: Insights from Scaling LLM under Token-Crisis | NeurIPS 2023 · 2305.13230 | whitepaper §8.1 dropout 0.0 encoder / 0.1 decoder; §2.3 / C2's repetition tolerance | [pdf](pdf/2305.13230.pdf) |
| `yang2022mutransfer` | Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer | arXiv preprint (Microsoft · OpenAI), 2022 · 2203.03466 | whitepaper §8.1's implicit pilot-tune-then-main-run plan | [pdf](pdf/2203.03466.pdf) |
| `zhang2024criticalbatch` | How Does Critical Batch Size Scale in Pre-training? | ICLR 2025 (Harvard · Kempner Institute · UC Berkeley · HKU · Amazon) · 2410.21676 | whitepaper §8.1 effective batch 64 examples and warmup 2,000 steps | [pdf](pdf/2410.21676.pdf) |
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

### Tier G.5 — Scaling and the matched comparison — allocation, loss→task transfer, R4 methodology

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `card2020power` | With Little Power Comes Great Responsibility | EMNLP 2020 · 2010.06595 | R4 — SCMD plans McNemar's test; this specifies what its power depends on (the accuracy difference and the agreement rate Pa) and shows NLP's habitual… | [pdf](pdf/2010.06595.pdf) |
| `feng2025theoreticalmdm` | Theoretical Benefit and Limitation of Diffusion Language Model | arXiv preprint (v2, 2025-06-09) · 2502.09622 | R4 and whitepaper §6 sampling — separates token error rate (perplexity) from sequence error rate, which is what verified pass@1 actually is | [pdf](pdf/2502.09622.pdf) |
| `gao2025whatmakes` | What Makes Diffusion Language Models Super Data Learners? | arXiv preprint (2025-10-05) · 2510.04071 | R4 and C2 — the ablation decomposing diffusion's data-efficiency advantage into token dropout, MLP dropout and weight decay, at 120 epochs (the… | [pdf](pdf/2510.04071.pdf) |
| `kim2026infinitecompute` | Pre-training under infinite compute | ICLR 2026 (Oral) · 2509.14786 | §8.1 and R4 — SCMD's exact regime (fixed small corpus, compute the only slack, many epochs); gives the tuned hyperparameters for it, and proposes… | [pdf](pdf/2509.14786.pdf) |
| `lourie2025unreliable` | Scaling Laws Are Unreliable for Downstream Tasks: A Reality Check | arXiv preprint (v2, 2025-10-09) · 2507.00885 | the open item in references/DISCREPANCIES.md that C_crit is a validation-loss crossover while R4's gate is verified pass@1 — this measures how often… | [pdf](pdf/2507.00885.pdf) |
| `miller2024errorbars` | Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations | arXiv preprint (Anthropic, 2024-11-01) · 2411.00640 | R4 — the missing half of the gate: eval set size, resampling count and minimum detectable effect, none of which SCMD has stated | [pdf](pdf/2411.00640.pdf) |
| `mollersen2025multiplicity` | Accounting for multiplicity in machine learning benchmark performance | arXiv preprint (v6, 2025-07-14; JMLR format) · 2303.07272 | §9 and R4 — SCMD reads five ablations plus R4 off one run against one eval set, and reports the best; this quantifies the resulting winner's-curse… | [pdf](pdf/2303.07272.pdf) |
| `ni2025quokka` | Training Optimal Large Diffusion Language Models | arXiv preprint (v2, 2025-11-05) · 2510.03280 | whitepaper §2.3 / §8.1 — the first diffusion-fitted scaling law covering both compute-constrained and data-constrained regimes; its fitted grid… | [pdf](pdf/2510.03280.pdf) |
| `ni2025superdata` | Diffusion Language Models are Super Data Learners | arXiv preprint (2025-11-05) · 2511.03276 | C2 and R4 — the strongest matched evidence for diffusion's data-efficiency advantage, measured on Python code as well as text, and the source of the… | [pdf](pdf/2511.03276.pdf) |
| `nie2025smdm` | Scaling up Masked Diffusion Models on Text | ICLR 2025 · 2410.18514 | R4's definition of 'matched' — measures the MDM/AR compute multiplier at 16x for equal validation loss, with the compute-optimal MDM about half the… | [pdf](pdf/2410.18514.pdf) |
| `olausson2026twotemperatures` | A Tale of Two Temperatures: Simple, Efficient, and Diverse Sampling from Diffusion Language Models | arXiv preprint (2026-04-10) · 2604.09921 | R4's metric choice, R5 and C3 — confidence-ordered unmasking maximises single-sample accuracy and collapses sample diversity, so SCMD's sampler is… | [pdf](pdf/2604.09921.pdf) |
| `peng2025dlmefficiency` | How Efficient Are Diffusion Language Models? A Critical Examination of Efficiency Evaluation Practices | arXiv preprint (v3, 2025-11-10) · 2510.18480 | R4 methodology and §5.4's PENDING throughput figures — a taxonomy of how DLM-vs-AR efficiency comparisons are usually done wrong, with measurements | [pdf](pdf/2510.18480.pdf) |
| `sahoo2026scalingbeyond` | Scaling Beyond Masked Diffusion Language Models | arXiv preprint (2026-02-16) · 2602.15014 | the loss-to-downstream dissociation measured on a reasoning task, plus an independent reproduction of nie2025smdm's 16x and half-size results; same… | [pdf](pdf/2602.15014.pdf) |
| `vicentino2026controlled` | Autoregressive vs. Masked Diffusion Language Models: A Controlled Comparison | arXiv preprint (2026-03-23) · 2603.22075 | R4 — the only published head-to-head AR-vs-MDLM comparison at SCMD's scale (123-163M parameters, 50M tokens, one GPU), and the source of a… | [pdf](pdf/2603.22075.pdf) |
| `vonruette2026dlmscaling` | Scaling Behavior of Discrete Diffusion Language Models | ICLR 2026 · 2512.10858 | §2.3 / §5.4 / §8.1 — the second independent diffusion scaling law, fitted with batch size and learning rate tuned per point rather than fixed, and a… | [pdf](pdf/2512.10858.pdf) |
| `xu2026dataconstrained` | Data-Constrained Language Model Pretraining: Improved Regularization and Scaling Laws | arXiv preprint (v2, 2026-06-09) · 2606.06888 | R4 directly — re-runs the AR-vs-dLLM data-constrained comparison with the AR arm's regularisation tuned, and the diffusion advantage largely… | [pdf](pdf/2606.06888.pdf) |


### Tier G.6 — Architecture evolution — the macro-design axis: residual-stream topology, and the small-model recipe two years on

**Added 2026-08-07 (8 entries).** Tiers G.1–G.5 vary what happens *inside* a block — norm placement,
activation, head count, init, position scheme, schedule. **None of the 198 covered the topology
BETWEEN blocks**, which is where architecture practice actually moved between 2024 and 2026. The
lane has one spine: `pagliardini2024denseformer` (aggregate across depth, cheap, and the only
data-efficiency claim in the family) → `zhu2025hyperconnections` (widen the residual stream `n`-fold;
`n = 1` is *worse* than a residual connection, so the width is the mechanism) → `xiao2025muddformer`
(dynamic, per-position, per-input-stream, at 0.23% params) → `xie2025mhc` (the Birkhoff constraint
that restores identity mapping, and the paper that prices the I/O) → `deepseekai2026v4` (shipped at
32T tokens). `dandachi2026gomhc` and `lyubinin2026tbpmhc` are unrefereed preprints held only for the
parameterisation cost menu — **flagged as such in their own notes, and nothing from them may reach
`whitepaper.md` or `config/gates.toml`.**

**Why this is the "MoE-like" axis.** `xie2025mhc` §2 splits architecture into *micro-design* (inside
the block: attention variants, FFN → MoE) and *macro-design* (topology between blocks). MoE is the
sparse-capacity trick on the micro axis; residual-stream widening is the capacity trick on the macro
axis, and the two are orthogonal — every arm in `xie2025mhc` is an MoE model *with* HC or mHC on top,
and HC's headline figure is an OLMoE arm. That matters here because SCMD cannot spend the MoE trick
(routing at 47M buys nothing one card can use, and `[S17]`'s matched-pair rule would have to match a
router across both arms) but the macro axis is open to it.

**Read the scale column before reading anything else.** The refereed empirical arms in this lane run
at **405M–27B**, single-pass, decoder-only, autoregressive. SCMD is 47M/145M, ~100 epochs over 21.2M
tokens, encoder-decoder, masked-diffusion, with a pointer head. The one claim made directly about the
data-constrained regime is DenseFormer's, and the one made lowest is MUDDFormer's 405M-on-7B-tokens
arm. **Nothing here is adopted, and this tier proposes nothing** — per `doc/techreport/`'s framing
rule, architecture proposals are the maintainer's.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `pagliardini2024denseformer` | DenseFormer: Enhancing Information Flow in Transformers via Depth Weighted Averaging | arXiv preprint · 2402.02622 | §5.2 and **C2** — a depth-weighted average over all previous block outputs, adding `d(d+3)/2` scalars per stack and, by its own argument, **no** activation memory (it re-reads what backprop already retains); the only entry in the family claiming **data efficiency at fixed parameters**, which is C2's own currency. Measured at depths up to 72 — the opposite end of the depth range from SCMD's 10–14 | [pdf](pdf/2402.02622.pdf) |
| `zhu2025hyperconnections` | Hyper-Connections | ICLR 2025 · 2409.19606 | §5.2 and R8 — the origin: expand the residual stream to `n` streams with learnable depth- and width-connections. **`n = 1` is worse than a plain residual connection** (2.822 vs 2.811 V2 loss), `n = 4` is the optimum and `n = 8` adds 0.002 — so the *width* is the mechanism, not the learnability. Whole spread 0.034 nats at OLMo-1B/500B tokens; no loss spikes in any dynamic arm. Its "overhead is negligible" is a FLOP claim and `xie2025mhc` contradicts it on I/O — `DISCREPANCIES.md` G-11 | [pdf](pdf/2409.19606.pdf) |
| `xiao2025muddformer` | MUDDFormer: Breaking Residual Bottlenecks in Transformers via Multiway Dynamic Dense Connections | ICML 2025 · 2502.12170 | §5.2/§5.1 — the best cost-to-benefit in the family and the arm closest to SCMD's scale: connection weights generated **per sequence position and per decoupled input stream** (Q, K, V, residual), 1.8×–2.4× compute-equivalence for **0.23% parameters and 0.4% computation**, from 405M-on-7B-tokens to 2.8B against the public Pythia family. Its "multiway" idea has no stated mapping onto a decoder block's *cross*-attention, which is the §5.1 decision it would force on SCMD | [pdf](pdf/2502.12170.pdf) |
| `xie2025mhc` | mHC: Manifold-Constrained Hyper-Connections | arXiv preprint (DeepSeek) · 2512.24880 | §5.2/§5.4 and R8 — constrains each mixing matrix to the **Birkhoff polytope** so identity mapping is conserved across arbitrary depth, and is the paper that **prices HC honestly**: memory traffic ~`n×` per residual layer, retained activations often forcing gradient checkpointing, `n`-fold PP communication. **6.7% wall-clock at `n = 4`** — after TileLang fused kernels, selective recomputation and DualPipe overlap, so read it as a floor. Scaling 3B→27B, **all MoE, no dense arm and no small arm** | [pdf](pdf/2512.24880.pdf) |
| `deepseekai2026v4` | DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence | arXiv preprint · 2606.19348 | §5.2 — **production adoption is a different kind of evidence from a paper**: mHC ships in a frontier model trained on >32T tokens, listed as contribution (2) of three. Not independent (same team as `xie2025mhc`) and carries no matched ablation of its own, so it licenses "this survives a production run", never an effect size. Its §5 "cost-effective mHC implementation via recomputation and fused kernels" corroborates the cost analysis rather than the origin paper's "negligible" | [pdf](pdf/2606.19348.pdf) |
| `dandachi2026gomhc` | go-mHC: Direct Parameterization of Manifold-Constrained Hyper-Connections via Generalized Orthostochastic Matrices | arXiv preprint (**unrefereed**) · 2604.02309 | §2.3 — states the framing this tier is organised around, that the number of residual streams is "a new scaling dimension complementing that of traditional scaling laws". **A claim, not a result** — nothing here fits a scaling law in `n`, and the one measurement that exists (`zhu2025hyperconnections` Table 1) says the axis saturates by `n = 4`. Also corroborates, independently, that mHC's Sinkhorn constraint is *approximate* | [pdf](pdf/2604.02309.pdf) |
| `lyubinin2026tbpmhc` | TBP-mHC: Full Expressivity for Manifold-Constrained Hyper Connections through Transportation Polytopes | arXiv preprint (**unrefereed**, single author, no affiliation) · 2605.21724 | §5.4 — the clearest published statement of the doubly-stochastic **cost menu**: mHC's Sinkhorn is approximate and iterative, mHC-lite is exact at factorial cost, KromHC is cheap on a restricted submanifold. Its own practical conclusion points away from itself: at `n = 4`, `n! = 24` and `(n−1)² = 9`, so the parameterisation debate is a large-`n` debate and the binding cost is the residual stream's I/O | [pdf](pdf/2605.21724.pdf) |
| `zhao2026mobilellmr1` | MobileLLM-R1: Exploring the Limits of Sub-Billion Language Model Reasoners with Open Training Recipes | ICLR 2026 · 2509.24945 | §5.2/§5.3 — **what the MobileLLM lab ships two years after `liu2024mobilellm`**: 140M at **15 layers** where the 2024 paper ships 30 and calls ~30 optimal. Not a reversal — the LLaMA-3.2 **128k** vocabulary (against 32k) puts **52.6% of the model in the tied embedding** **[d]**, halving the body it had left to be deep with at a comparable budget per layer. SCMD's ms16k puts 17.8%/8.7% there, so the 2024 depth evidence applies to it *more*. A data/recipe paper: cite for what is shipped, never for why | [pdf](pdf/2509.24945.pdf) |

---

## Tier H — the P12 RL/GFN sampler-policy surface (2026-08-11)

**Added 2026-08-11 (4 entries) — the maintainer's four citations from the executive decision that
retired R4 and opened P12** (`plan/plan.md`, "The 2026-08-11 executive decision"; the phase is
`plan/P12-rl/`). The lane is the decision's point 5: the sampler is naive, and Lean's verifiable
reward makes the denoising strategy trainable. One entry is the direct precedent
(`jazbec2025unmasking` — the same MDP as S23's env spec, policy trained with **GRPO**), one is the
training-free control arm (`zhou2026attnsampler`), one the training-side mirror (`ye2025dream`,
sampler-aware noise rescheduling), and one a **computer-vision** cross-domain precedent for the
CNN-probe policy shape (`cui2026diffusionprobe` — flagged in its own note; no figure from it may
ground an SCMD claim). Scale caveat as everywhere in this library: 7B-class general models or T2I
diffusion; nothing here is a number for a 47M encoder-decoder prover.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `jazbec2025unmasking` | Learning Unmasking Policies for Diffusion Language Models | arXiv preprint · 2512.09106 | P12/S23 directly — masked-diffusion sampling formalised as an MDP with the dLLM as environment; a lightweight policy over token confidences picks unmasking decisions, trained with **GRPO** (KL term dropped from scratch); heuristics degrade with larger blocks and the trained policy wins in the full-diffusion setting. Same lab lane as `olausson2026twotemperatures`/`frkovic2026remasking` | [pdf](pdf/2512.09106.pdf) |
| `zhou2026attnsampler` | Attention-Based Sampler for Diffusion Language Models | arXiv preprint · 2604.08564 | P12 — unmasking-order selection is **NP-hard** under log-likelihood maximisation, so every sampler is a heuristic; the tractable surrogate is optimised by descending attention-column sums (Attn-Sampler, training-free) — the zero-parameter control arm a trained policy must beat | [pdf](pdf/2604.08564.pdf) |
| `ye2025dream` | Dream 7B: Diffusion Large Language Models | arXiv preprint · 2508.15487 | P12 — **sampler-aware training** at 7B: context-adaptive token-level noise rescheduling credited as load-bearing, plus arbitrary-order generation as a measured strength. Its other credited technique (AR init) is unavailable to a from-scratch design and adjacent to R11. First author = `ye2025beyond`'s; distinct paper, do not conflate | [pdf](pdf/2508.15487.pdf) |
| `cui2026diffusionprobe` | Diffusion Probe: Generated Image Result Prediction Using CNN Probes | arXiv preprint (**cs.CV**) · 2602.23783 | P12 — cross-domain precedent for the baseline policy's shape: a lightweight CNN probe on early diffusion state predicts final quality and steers sampling off low-potential paths before they are paid for. Vision-domain; mechanism only, never a number | [pdf](pdf/2602.23783.pdf) |

### Tier G.7 — Hyperparameter search METHODOLOGY: how to spend a fixed budget deciding among arms

**Added 2026-08-09 (13 entries), because the library had nothing at all.** Grepped across all 256
prior notes for random search, Bayesian optimisation, Hyperband, successive halving, BOHB, Optuna,
ASHA, population-based training, grid search, multi-fidelity, LR range test and tuning budget:
**zero hits**. What existed instead were the two adjacent surfaces — *transfer instead of search*
(`yang2022mutransfer`, `li2025steplaw`, `everett2024exponents`, `hu2024minicpm`) and
*tuning-protocol validity* (`choi2019comparisons`, `wen2025optimizers`).

**Why a separate tier rather than more of G.4.** G.4 is the CONTENT axis — which optimiser, which
schedule, which decay. G.7 is the PROTOCOL axis — how to allocate a fixed GPU budget across arms and
how to report the result. `tools/sweep.py`'s own docstring states the consequence of having had
neither: *"'which architecture' has been answered from the literature (Tier G, 206 entries) and never
from this corpus."* This tier is what `plan/P14-tuning/` is grounded in.

**The tier deliberately holds a contradiction and does not resolve it.**
`bergstra2012randomsearch` is the founding argument for random over grid; `turner2021bbo` is a
competition analysis whose title asserts the opposite about random vs model-based. Both are here,
and `plan/P14-tuning/gates.md` declares no threshold, so nothing in this tier can settle a bound.

**One `NO_PDF`, and the cost is stated rather than absorbed.** `bergstra2012randomsearch` is
JMLR-only — searched 2026-08-09, zero arXiv hits on the exact title — so it lands outside
`test_refs_quotes.py`'s reach, taking the count 6 → 7. Its quotes were read from the public JMLR PDF
on 2026-08-09 rather than from memory, and `references/OPEN.md` **R-6** carries the standing cost.
The judgement: a tier on search methodology that omitted the paper which founded the field would be
a conspicuous hole, and the contradiction above needs both sides.

**Read `references/OPEN.md` R-9 before quoting a formula from any of these.** Several are
maths-heavy, and `pdftotext` cannot read the maths in 44 of this repo's 250 archived PDFs. Every
quote below is PROSE, which is what `test_refs_quotes.py` can actually certify.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `bergstra2012randomsearch` | Random Search for Hyper-Parameter Optimization | JMLR 13 (2012) · **NO_PDF** | **The indictment of `tools/sweep.py`'s shape.** Every batch this project defines is a *coordinate* sweep — one axis varied, the rest pinned. Random search dominates grid exactly when few axes matter and you do not know which, because functions of interest have a **low effective dimensionality**. Contested head-on by `turner2021bbo`; the two disagree about *random vs model-based*, not about grids | *no pdf* |
| `li2018hyperband` | Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization | JMLR 18 · ICLR 2017 · 1603.06560 | How to spend a fixed budget across arms when a **cheap early signal** exists — which SCMD acquired only on 2026-08-08, when `scmd/eval/heldout.py` made a partially-trained checkpoint scoreable. Before that no multi-fidelity method was implementable here at all | [pdf](pdf/1603.06560.pdf) |
| `jamieson2016successivehalving` | Non-stochastic Best Arm Identification and Hyperparameter Optimization | AISTATS 2016 · 1502.07943 | The halving primitive under Hyperband, and the `n`-vs-`B/n` trade Hyperband hedges over. **Non-stochastic** is the right framing here: a loss curve is a converging sequence, not i.i.d. noise around a mean | [pdf](pdf/1502.07943.pdf) |
| `li2020asha` | A System for Massively Parallel Hyperparameter Tuning | MLSys 2020 · 1810.05934 | Asynchronous halving — held for **what the single-GPU sequential case LOSES**. `plan/P14-tuning/` runs one laptop GPU with arms in sequence, where ASHA degrades to successive halving and its entire contribution is unavailable | [pdf](pdf/1810.05934.pdf) |
| `falkner2018bohb` | BOHB: Robust and Efficient Hyperparameter Optimization at Scale | ICML 2018 · 1807.01774 | The budget threshold at which model-based search starts to pay. Its framing of the practitioner budget — *"not much larger than that of fully training a handful of models"* — is SCMD's situation exactly, and it records that Hyperband stops beating random search at LARGE budgets | [pdf](pdf/1807.01774.pdf) |
| `snoek2012practicalbo` | Practical Bayesian Optimization of Machine Learning Algorithms | NeurIPS 2012 · 1206.2944 | The GP-BO baseline, and the cost model when one evaluation is hours. Its *"black art"* framing is this project's own situation stated by someone else — 14 of `A-provenance`'s 42 rows are inherited rather than searched. Predates multi-fidelity: assumes every evaluation runs to completion | [pdf](pdf/1206.2944.pdf) |
| `turner2021bbo` | Bayesian Optimization is Superior to Random Search for ML Hyperparameter Tuning: Analysis of the Black-Box Optimization Challenge 2020 | NeurIPS 2020 Competition Track · 2104.10201 | **The counter-evidence row** — belongs in the coverage matrix's *bounds or complicates it* column against `bergstra2012randomsearch`. The transferable finding is smaller and sharper than the title: **the warping (log vs linear scale) does much of the work**, and SCMD's `lr` batch is four raw values rather than a log-uniform range — a search-space decision nobody recorded | [pdf](pdf/2104.10201.pdf) |
| `jaderberg2017pbt` | Population Based Training of Neural Networks | DeepMind tech report · 1711.09846 | Schedule-as-search. Binds because SCMD's cosine is a **decided object**: `bergsma2025d2z` ranks its rung dominated and `A-provenance` grades the schedule row CONTRADICTED. Not affordable here — PBT trains a population concurrently and SCMD has one GPU | [pdf](pdf/1711.09846.pdf) |
| `swersky2014freezethaw` | Freeze-Thaw Bayesian Optimization | arXiv preprint · 1406.3896 | Learning-curve extrapolation — what to do with the 32 checkpoints per arm already on disk. **Weakest transfer in the tier and flagged as such**: its GP prior assumes exponentially-decaying curves, and SCMD's held-out curves are non-monotone on both arms | [pdf](pdf/1406.3896.pdf) |
| `dodge2019showyourwork` | Show Your Work: Improved Reporting of Experimental Results | EMNLP-IJCNLP 2019 · 1909.03004 | **Directly binds R4.** Expected validation performance as a function of BUDGET is the honest way to report a one-seed-per-arm comparison, which is exactly what S17 is. Asks for more reporting, not more compute — the cost is a column in an artifact | [pdf](pdf/1909.03004.pdf) |
| `bouthillier2021accounting` | Accounting for Variance in Machine Learning Benchmarks | MLSys 2021 · 2103.03098 | How many seeds, and which variance sources — the evidence behind `plan/P14-tuning/objective.md` clause 2. Its counter-intuitive result is the useful one: **adding more sources of variation approaches the ideal estimator at a 51× compute reduction**, so the noise floor should not be bought with seeds alone | [pdf](pdf/2103.03098.pdf) |
| `smith2017lrrange` | Cyclical Learning Rates for Training Neural Networks | WACV 2017 · 1506.01186 | **The one search SCMD could run tonight** — the LR range test is minutes and one arm, and it bears on the discrepancy the matrix already records (`li2025steplaw` puts the pilot optimum 2–10× above the shipped 3e-4). Held for the RANGE TEST, never for the cyclical schedule, which `bergsma2025d2z` does not rank | [pdf](pdf/1506.01186.pdf) |
| `akiba2019optuna` | Optuna: A Next-generation Hyperparameter Optimization Framework | KDD 2019 · 1907.10902 | Not for adoption — for the **pruning-API semantics**. `tools/sweep.py` would need a report-and-maybe-stop interface to run any multi-fidelity method, and this is the reference design for it | [pdf](pdf/1907.10902.pdf) |

---

## Tier I — graph tokenization and lossy graph embedding (2026-08-17)

**Added 2026-08-17 (46 entries, five lanes) for the depth-`k` signature surface.**
`doc/signature-tokenization.md` measures a depth-`k` encoding of a Lean premise — the `DiscrTree`
conclusion key path, truncated at 8/16/24/32 — and cites **nothing**. The library had essentially
nothing to cite: a grep of `scmd.bib` for graph, GNN, Weisfeiler-Lehman or AST returned
`sun2023difusco`, `kapur2024syntaxtrees` and `carneiro2019leantt`, none of them about representing a
term. This tier is that gap, organised around the question a typed lambda-term poses: it *is* a
labelled graph (`blaauwbroek2024hashingcontext` proves the equality on it is bisimulation), so what
is a depth-`k` encoding of one that is less naive than tokenizing its source text?

**Two literatures that barely cite each other.** Lanes I.1/I.2 are the ATP/ITP line, which has been
engineering term features since 2017 and feeds them to gradient-boosted trees and GNNs; lane I.3 is
the LLM graph-tokenizer line, which quantises structure into codes for a frozen language model.
Neither cites the other, and SCMD needs both: the first knows what a term's features are, the second
knows how to fit them in a token budget. Lane I.4 is the theory that bounds both, and lane I.5 is
how a structural code enters a transformer at all.

**The review is `../doc/signature-tokenization-literature.md`** — it maps each lane onto the
measurements already in the tree and ranks nine candidate encodings on five axes. Nothing in this
tier is adopted; no number from it appears in `whitepaper.md` or `config/gates.toml`.

**Scale caveat, as everywhere in this library.** Lanes I.1/I.2 are first-order or simply-typed
higher-order logic inside saturation provers and Coq; lane I.3 is frozen billion-parameter LLMs on
graph-QA and industrial recommenders; lane I.4 is molecule and social-network classification. SCMD
is a 47M/145M encoder-decoder masked-diffusion prover over dependent type theory. Nothing here is a
number for it, and every note says so in its own caveats.

### Tier I.1 — ATP/ITP term features and term indexing

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `jakubuv2017enigma` | ENIGMA: Efficient Learning-based Inference Guiding Machine | CICM 2017 · 1701.06532 | The origin of depth-`k` term features: **term walks of length 3**, counted as a multiset over the term tree, with variables and Skolem symbols collapsed to one special symbol. SCMD's key path is a *linearisation*, not a walk multiset — the review's candidate **C2** is this paper, and the difference is what C0 drops | [pdf](pdf/1701.06532.pdf) |
| `chvalovsky2019enigmang` | ENIGMA-NG: Efficient Neural and Gradient-Boosted Inference Guidance for E | CADE-27 2019 · 1903.03182 | Names the feature families: **vertical** (top-down walks of length 3) and **horizontal** (a cut across one node's children). SCMD's key path has no horizontal signal beyond the arity suffix. Also the honest counterweight — its learned arm is "promising and not yet practical" inside a prover loop | [pdf](pdf/1903.03182.pdf) |
| `jakubuv2020enigmaanon` | ENIGMA Anonymous: Symbol-Independent Inference Guiding Machine | IJCAR 2020 · 2002.05406 | The answer to SCMD's **randomised slot names**: substitute each symbol by its arity, and two clauses differing by a consistent renaming get identical vectors *by construction*. Candidate **C1**. It also prices the trade in the same breath — features merge, and the paper compensates with statistics | [pdf](pdf/2002.05406.pdf) |
| `jakubuv2019mizar` | Hammering Mizar by Learning Clause Guidance | CPP 2019 · 1904.01677 | The large-ITP-library scaling limb: hundreds of thousands of hand-crafted features make guidance impractically slow, and **feature hashing** recovers the performance at a fraction of the width. The evidence that a *short* signature is not obviously a worse one | [pdf](pdf/1904.01677.pdf) |
| `goertzel2021parental` | Fast and Slow Enigmas and Parental Guidance | FroCoS 2021 · 2107.06750 | The cheap-code/expensive-code **cascade**: a fast engineered representation pre-filters for a slow learned one, beating both. Reframes C0/C1/C7 and C6 as complementary rather than competing. Also states why "slower but better" is not automatically better | [pdf](pdf/2107.06750.pdf) |
| `nagashima2018pamper` | PaMpeR: Proof Method Recommendation System for Isabelle/HOL | ASE 2018 · 1806.07239 | The floor of the design space: **108 hand-written assertions** as the whole representation, deliberately independent of user-defined constants. The precedent for candidate **C4** — SCMD already emits `n_binders`, `binder_kinds` and `head` and encodes none of them | [pdf](pdf/1806.07239.pdf) |
| `kaliszyk2012flyspeck` | Learning-Assisted Automated Reasoning with Flyspeck | JAR 53(2) 2014 · 1211.7012 | **The `star` question, asked and answered over a typed library.** Four variable-normalisation arms; the coarsest — all variables to one name, which is what Lean's `DiscrTree` does for 0.65305 of SCMD's key path — is named "the most liberal" and its cost is stated: it "removes also the information that the variables in a particular subterm were (not) equal" | [pdf](pdf/1211.7012.pdf) |
| `blaauwbroek2024lgarsurvey` | Learning Guided Automated Reasoning: A Brief Survey | arXiv preprint · 2403.04017 | The lane's own map, by the people who built it: symbol overlap → normalised subterms → term walks → semantic features → term graphs, with TF-IDF weighting as what made the string-feature era work. The bridge to `scmd/data/bm25.py` | [pdf](pdf/2403.04017.pdf) |
| `schulz2012fingerprint` | Fingerprint Indexing for Paramodulation and Rewriting | IJCAR 2012 · LNCS 7364 | Candidate **C7**: a **short, constant length vector of samples of term positions**. A *fixed* width is what `ShardGeometry.lp`'s scalar shape wants and what a depth-truncated path cannot give. Also the correct historical framing of `DiscrTree` — a member of Graf's term-indexing family, not a new idea | [notes](notes/schulz2012fingerprint.md) · *no pdf (IJCAR/Springer; author copy URL in note)* |
| `schulz2013fvindexing` | Simple and Efficient Clause Subsumption with Feature Vector Indexing | LNAI 7788, 2013 | The other half of C7: cheap order-free numeric summaries, with the feature list itself as the tuning surface — fewer features, coarser index, less work. That knob is what a depth ladder lacks, because truncating a path amputates structure while truncating a feature list drops chosen features | [notes](notes/schulz2013fvindexing.md) · *no pdf (Springer LNAI; author copy URL in note)* |

### Tier I.2 — Neural formula-graph representations in ITP

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `wang2017deepgraph` | Premise Selection for Theorem Proving by Deep Graph Embedding | NeurIPS 2017 · 1709.09994 | **Name-invariance without deletion**: a variable's identity becomes an edge to its binder, so renaming invariance costs nothing and co-reference survives — where `star` destroys it. Its *treelet* (head, left child, right child) is the learned cousin of ENIGMA's horizontal features, and FormulaNet-vs-basic is its own ablation on whether edge order matters | [pdf](pdf/1709.09994.pdf) |
| `paliwal2019graphrepr` | Graph Representations for Higher-Order Logic and Theorem Proving | AAAI 2020 · 1905.10006 | **The only controlled representation ablation in the tier, and it cuts both ways.** Subexpression sharing is the best representation at every hop count ≥ 4 (49.95% proofs closed at 12 hops vs AST 45.67%); **variable blinding costs 12.6 points** (49.95% → 37.36%) and the paper concludes human-chosen variable names should not be discarded. Leaf sharing compresses 40% and lands *below* the 0-hop baseline. See `DISCREPANCIES.md` **I-1** | [pdf](pdf/1905.10006.pdf) |
| `olsak2019property` | Property Invariant Embedding for Automated Reasoning | ECAI 2020 · 1911.12073 | The ceiling of name-free structure: symbols are unlabelled nodes and meaning is recovered from incidences — invariant under variable renaming, symbol renaming, negation **and clause reordering** (`[S9]`'s permutation invariance, from the representation side). Recovers **65% of symbol names** from structure alone | [pdf](pdf/1911.12073.pdf) |
| `blaauwbroek2024graph2tac` | Graph2Tac: Online Representation Learning of Formal Math Concepts | ICML 2024 · 2401.02949 | The nearest system to SCMD on the representation axis — dependent type theory, faithful term graph, premises the model has never seen. **Hierarchical definition embeddings are worth 1.5×** (17.4% → 26.1% theorems solved), which is the strongest evidence that SCMD's per-slot-independent encoding leaves something on the table | [pdf](pdf/2401.02949.pdf) |
| `blaauwbroek2024tacticianweb` | The Tactician's Web of Large-Scale Formal Knowledge | arXiv preprint · 2401.02950 | Why a graph beats a string for a bound-variable language, in one move: replace a name with an edge to its binder and name resolution disappears, **and two terms are equal iff their graph encodings are bisimilar**. Also the tier's model of even-handedness — it weighs text vs AST vs graph rather than asserting | [pdf](pdf/2401.02950.pdf) |
| `crouse2019subgraphpooling` | Improving Graph Neural Network Representations of Logical Formulae with Subgraph Pooling | arXiv preprint · 1911.06904 | Names the failure mode of every purely local depth-`k` encoding: a formula summarised by pooling embeddings that each see only their own neighbourhood. Exploits the **DAG** structure rather than the tree, and wired into E as premise selection finds 61.6% more proofs | [pdf](pdf/1911.06904.pdf) |
| `purgal2021study` | A Study of Continuous Vector Representations for Theorem Proving | JLC 2021 · 2101.09142 | The one paper that asks SCMD's actual question — *how much of the term survives?* — by training **decoders** off the embedding to recover the top symbol and subtree embeddings. The instrument the review recommends for open question 1, and the tier's only transformer-encoder arm | [pdf](pdf/2101.09142.pdf) |
| `fokoue2023ensemble` | An Ensemble Approach for ATP Based on Efficient Name Invariant Graph Neural Representations | IJCAI 2023 · 2305.08676 | States name-invariance and cost as a **trade** rather than a free consequence of the right graph, and anonymises variables explicitly. Fourth independent vote for invariance in a lane whose one controlled ablation votes the other way | [pdf](pdf/2305.08676.pdf) |
| `li2024dltpsurvey` | A Survey on Deep Learning for Theorem Proving | COLM 2024 · 2404.09939 | The outside map, from a different community, converging on the same three structural anchors (FormulaNet, Olšák, Paliwal). Its premise-selection definition is the one SCMD's `BASE` construction *inverts*, which is claim **C1** — and it contains nothing on tokenization, which is itself the finding | [pdf](pdf/2404.09939.pdf) |

### Tier I.3 — Graph tokenization for language models

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `li2025discretetokensurvey` | Discrete Tokenization for Multimodal LLMs: A Comprehensive Survey | TPAMI 2026 · 2507.22920 | The lane's map and the definition of candidate **C6**: turn a continuous representation into a short discrete code an LM consumes. Names the three failure modes that decide viability — **codebook collapse**, unstable gradient estimation, modality-specific constraints — and contains no formal-maths entry at all | [pdf](pdf/2507.22920.pdf) |
| `perozzi2024graphtoken` | Let Your Graph Do the Talking: Encoding Structured Data for LLMs | arXiv preprint · 2402.05862 | A *learned* structural prefix beats a *written-out* one by up to 73 points on GraphQA. The direct analogue of SCMD's choice inside a slot — and the boundary: soft tokens are available to the encoder and unavailable to a decoder that emits discrete tokens and points at slots | [pdf](pdf/2402.05862.pdf) |
| `fatemi2023talklikeagraph` | Talk like a Graph: Encoding Graphs for Large Language Models | ICLR 2024 · 2310.04560 | The measurement that *how you write the structure down* changes performance — and that it depends on the encoder, the task, **and the graph's own structure**. The third factor is the argument against one depth for all premises, which `slot_buckets.py` independently reinvented | [pdf](pdf/2310.04560.pdf) |
| `yu2025graph2token` | Graph2text or Graph2token: A Perspective of LLMs for Graph Learning | arXiv preprint · 2501.01124 | The top-level split the review's menu is built on: render structure as text the tokenizer eats (**SCMD's shipped signature encoding**) or emit tokens/embeddings directly (**C6**). Organised around the transformation rather than the model, which is the right axis for a from-scratch project | [pdf](pdf/2501.01124.pdf) |
| `zhang2026graphtokeneval` | Revisiting Graph-Tokenizing LLMs: A Systematic Evaluation of Graph Token Understanding | arXiv preprint · 2605.03514 | **The adversarial entry.** Six graph-token LLMs do not fully understand their graph tokens: over- or under-sensitive to instruction changes and relying heavily on text. Presence, attention and *use* are three different things — the GAP-RUNS-016 lesson arriving from outside, and the reason any signature channel needs a gold-control from step 1 | [pdf](pdf/2605.03514.pdf) |
| `rajput2023tiger` | Recommender Systems with Generative Retrieval | NeurIPS 2023 · 2305.05065 | The concrete C6 construction, and the output shape matches SCMD's budget: a **tuple of codewords** from a residual-quantizing autoencoder. Its cold-start result — better retrieval for items with no prior interaction — is the mechanism SCMD's `novel_premises` split would test. Note R9: it *generates* identifiers where SCMD *points* | [pdf](pdf/2305.05065.pdf) |
| `ju2025semanticidhandbook` | Generative Recommendation with Semantic IDs: A Practitioner's Handbook | arXiv preprint · 2507.22224 | The ablation companion to TIGER, and the warning: the field needed a handbook because re-implementation is complicated and open-source implementations scarce. C6 is a research project, not an adopted recipe, and the menu prices it that way | [pdf](pdf/2507.22224.pdf) |
| `yang2023vqgraph` | VQGraph: Rethinking Graph Representation Space for Bridging GNNs and MLPs | ICLR 2024 · 2308.02117 | The missing middle: a VQ tokenizer whose codes are explicitly **structural** — each node's local substructure as one discrete code, the codebook a space of local structures. A *learned* `shervashidze2011wl`, which makes C3 and C6 one design space with the vocabulary trade resolved in opposite directions | [pdf](pdf/2308.02117.pdf) |
| `wang2024gqt` | Learning Graph Quantized Tokenizers | ICLR 2025 · 2410.13798 | The most complete C6 instance for structured input, and the one whose decisions fit SCMD: **tokenizer training decoupled** from model training (so it freezes into the shard like `ms16k` does) and **residual** quantization giving hierarchical codes that degrade gracefully under truncation, where a key path amputates a subtree. States the lane's premise: graph tokenizers lag other modalities | [pdf](pdf/2410.13798.pdf) |
| `luo2024nodeids` | Node Identifiers: Compact, Discrete Representations for Efficient Graph Learning | arXiv preprint · 2405.16435 | How small a structural code can be: **6–15 dimensions of int4**, quantized per GNN layer so each code is one neighbourhood radius. A second answer to the depth question that sidesteps `alon2020bottleneck` — nothing is summed across depths. Codes are joint-trained with the model, which is the wrong side of SCMD's reproducibility trade | [pdf](pdf/2405.16435.pdf) |

### Tier I.4 — Lossy graph embedding, and what depth-`k` cannot see

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `shervashidze2011wl` | Weisfeiler-Lehman Graph Kernels | JMLR 12, 2011 | **The formal parent of "depth-`k` tokenization".** After `i` refinement rounds a node's compressed label *is* a canonical name for the subtree pattern of height `i` rooted at it, and a graph is the histogram of those labels — a token multiset. `O(hm)`, so the refinement is never the expensive part; getting the DAG is | [notes](notes/shervashidze2011wl.md) · *no pdf (JMLR open access; URL in note)* |
| `xu2018gin` | How Powerful are Graph Neural Networks? | ICLR 2019 · 1810.00826 | The ceiling for C0/C2/C3/C8: neighbourhood aggregation is **at most as powerful as 1-WL**, and reaching that ceiling requires an **injective** multiset aggregation. SCMD's BM25 bag is a sum and drops `star` as a stopword — two non-injective steps, so the current encoding sits *below* the bound rather than at it | [pdf](pdf/1810.00826.pdf) |
| `morris2018wlneural` | Weisfeiler and Leman Go Neural: Higher-order Graph Neural Networks | AAAI 2019 · 1810.02244 | The same bound, independently, in the form the review needs — *"both algorithms also have the same shortcomings"* — plus the priced escape: lift refinement from nodes to `k`-tuples. A second knob beside depth, and SCMD has only ever turned the first | [pdf](pdf/1810.02244.pdf) |
| `morris2021wlsurvey` | Weisfeiler and Leman go Machine Learning: The Story so far | JMLR 24, 2023 · 2112.09992 | Supplies the vocabulary (colour refinement, subtree pattern, feature vector of colour counts) and **the criticism that binds**: these representations enumerate subgraph classes and compare by *exact match*, so near-misses get no credit. That is why signature-alone ranks 3.2× worse than lexical while the hybrid improves monotonically | [pdf](pdf/2112.09992.pdf) |
| `narayanan2017graph2vec` | graph2vec: Learning Distributed Representations of Graphs | arXiv preprint · 1707.05005 | The graph→token move, named: a graph is a *document* and its rooted subgraphs are the *words*. Predates the LLM graph-tokenizer lane by six years. Also fixes the definition SCMD's ladder blurs — a `d`-hop neighbourhood is not a `d`-prefix of a linearisation | [pdf](pdf/1707.05005.pdf) |
| `narayanan2016subgraph2vec` | subgraph2vec: Learning Distributed Representations of Rooted Sub-graphs from Large Graphs | arXiv preprint · 1606.08928 | **Diagonal dominance** — the WL feature space grows with the number of substructures and few are shared, so every graph is similar to itself and nothing else. The one arithmetic obstacle in front of C3, given that `ms16k` is 16,384 tokens total. Its remedy (contexts, learned embeddings) is the argument for a model consumer over BM25 | [pdf](pdf/1606.08928.pdf) |
| `ivanov2018anonymouswalk` | Anonymous Walk Embeddings | ICML 2018 · 1805.11921 | The positive result: record a walk's **pattern of first occurrences** instead of node identities and the distribution reconstructs the subgraph within a fixed radius exactly. Name-free, depth-bounded, and lossless up to that radius — so `star` is a lossy shortcut, not the only way to be renaming-invariant | [pdf](pdf/1805.11921.pdf) |
| `morris2016hashkernels` | Faster Kernels for Graphs with Continuous Attributes via Hashing | ICDM 2016 · 1610.00064 | The licence for hashing a WL label into a bounded alphabet, with an approximation analysis — the graph-side statement of what `jakubuv2019mizar` reports works in a prover. Also the distinction that prunes this literature: only kernels with **explicit feature maps** can become tokens at all | [pdf](pdf/1610.00064.pdf) |
| `alon2020bottleneck` | On the Bottleneck of Graph Neural Networks and its Practical Implications | ICLR 2021 · 2006.05205 | **Over-squashing**: information reachable within `k` hops grows exponentially and is compressed into a fixed-size vector, so deeper is not simply better. The reason not to read `signature_ranking.json`'s monotone depth improvement as a general law — it was measured through BM25, where nothing is being squashed | [pdf](pdf/2006.05205.pdf) |
| `besta2018compression` | Survey and Taxonomy of Lossless Graph Compression and Space-Efficient Graph Representations | ACM CSUR 2019 · 1806.01799 | The lossless/lossy vocabulary, and the entry that marks the gap: this literature is exhaustive on the *lossless* half and there is no comparable taxonomy for the lossy half. Recorded in `SOLUTIONS.md` rather than papered over | [pdf](pdf/1806.01799.pdf) |

### Tier I.5 — Structure into a transformer, and α-equivalence

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `maziarz2021hashingalpha` | Hashing Modulo Alpha-Equivalence | PLDI 2021 · 2105.02856 | **The correction a Lean reader needs first: de Bruijn indexing does not solve subterm α-equivalence**, and the false positives it creates cannot be removed by unique naming because with de Bruijn there are no binders. Lean's `Expr` uses de Bruijn indices, so α-invariance of a depth-`k` code sliced out of a premise's type must be checked, not assumed | [pdf](pdf/2105.02856.pdf) |
| `blaauwbroek2024hashingcontext` | Hashing Modulo Context-Sensitive α-Equivalence | PLDI 2024 · 2401.02948 | **The theorem that makes this whole tier apply to Lean**: context-sensitive α-equivalence of λ-terms coincides exactly with **bisimulation** when the terms are read as graphs. Plus the `O(n log n)` canonical hash — same hash iff equivalent — that built the Coq mono-graph. The sharing primitive candidate **C5** needs | [pdf](pdf/2401.02948.pdf) |
| `shiv2019treepe` | Novel positional encodings to enable tree-based transformers | NeurIPS 2019 | Candidate **C8**'s design question answered from the geometry rather than the vocabulary: put the tree position in the *positional encoding* — a sequence of transforms indexed by branch choices — instead of prefixing each atom with its depth. Costs no tokens; costs `scmd/model/encoder.py` and therefore `[S9]`'s invariance suite. Incompatible as stated with subexpression sharing | [notes](notes/shiv2019treepe.md) · *no pdf (NeurIPS proceedings; URL in note)* |
| `dufter2021positioninfo` | Position Information in Transformers: An Overview | Computational Linguistics 2022 · 2102.11090 | The systematisation of *where* a structural signal can enter: position embeddings, attention-matrix manipulation, or input preprocessing. Every menu candidate lands in exactly one, and they cost very different amounts. Also states the baseline the exercise escapes — a sequence without position information is a multiset | [pdf](pdf/2102.11090.pdf) |
| `gong2024astt5` | AST-T5: Structure-Aware Pretraining for Code Generation and Understanding | ICML 2024 · 2401.03003 | Structure entering a **denoising objective** with no architecture change: span corruption whose spans align with AST subtrees, in an encoder-decoder. The outside citation P13's `p_tac` decision currently lacks. Its free assumption — that each subtree is a consecutive span of subword tokens — is what S5 had to *engineer* for Lean at a 3.40% token cost | [pdf](pdf/2401.03003.pdf) |
| `gong2025astfim` | Structure-Aware Fill-in-the-Middle Pretraining for Code | arXiv preprint · 2506.00204 | The scaled successor with an effect size: masking **complete subtrees** beats random-character FIM by up to 5 pts at 1B and 8B. Its distributional argument is SCMD's own — real edits are complete syntactic units, and a repair is a re-mask of one tactic span (claim **C3**) | [pdf](pdf/2506.00204.pdf) |
| `li2025tokdrift` | TokDrift: When LLM Speaks in Subwords but Code Speaks in Grammar | arXiv preprint · 2510.14972 | The measured case that subword tokenization of code is grammar-blind: semantics-preserving rewrites change behaviour across nine models including >30B, and the damage **originates in the early embeddings** where subword segmentation misses grammar boundaries. The outside evidence that S5's 3.40% bought something | [pdf](pdf/2510.14972.pdf) |

---

## Tier J — the solution hunt: mechanisms integrable into SCMD (2026-08-17)

**Added 2026-08-17 (34 entries, three lanes) — round 2 to Tier I's round 1.** Tier I asked what the
literature on depth-`k` graph encodings **is**; this asks what could be **built**. Ranked on
technical merit per the maintainer's scoping decision: M1's stdlib-only-against-REPL-`0cc6026`
contract, Tier D's read-not-import rule and artifact stability are recorded as *information*, not as
filters. **Nothing here is adopted** and no number from it reaches `whitepaper.md` or
`config/gates.toml`.

**The reading is `../doc/integration-candidates.md`**, which is organised by SCMD *problem* rather
than by paper: where each problem lives at `file:line`, which candidates address it, what each would
change, and what would have to be re-measured.

**Scale caveat.** Lane J.1 is Lean tooling at miniF2F/CoqGym scale; J.2 is off-the-shelf diffusion
LLMs on JSON/C++/TypeScript benchmarks; J.3 spans Agda premise selection, PL equality saturation and
2017-era semantic parsing. SCMD is a 47M/145M encoder-decoder masked-diffusion prover over
dependent type theory. Nothing here is a number for it, and every note says so.

### Tier J.1 — Lean interaction and verification throughput (M1)

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `aniva2024pantograph` | Pantograph: A Machine-to-Machine Interaction Interface for Advanced Theorem Proving, High Level Reasoning, and Data Extraction in Lean 4 | IJCAR 2025 · 2410.16429 | The direct alternative to the substrate every M1 figure rests on — an API and REPL for Lean 4 built as a *machine* interface because the LSP is a human one. Supports proof sketching, MCTS-style search, and **before/after goal states per tactic execution, "usually not" available** — which is GAP-M7-003's missing payload, the hole that blocks §6's repair loop and therefore claim **C3**. Adopting it re-measures every M1 number, which is the dossier's largest single bill | [pdf](pdf/2410.16429.pdf) |
| `shen2026snapshotting` | Keep the Proof State Live: Snapshotting for Efficient Tactic Search in Lean 4 | arXiv preprint · 2605.25556 | **Decomposes SCMD's verification cost and names the half it has not solved.** Import loading ≈60 s per branch (SCMD already amortises this — 13.78 s cold / 2.47 s warm, and S15's 0.48 → 31.055 checks/s is the same 64× discovery) **and theorem-body elaboration 18–735 s, which SCMD pays every time**. Together >99% of per-branch wall time. Snapshot once at the `sorry` boundary and fork: **9.7×**, and the speedup *grows with branch count* — SCMD's exact regime at pass@32/128/256. Explicitly orthogonal to import caching | [pdf](pdf/2605.25556.pdf) |
| `hu2024minictx` | miniCTX: Neural Theorem Proving with (Long-)Contexts | ICLR 2025 · 2408.03350 | Proving theorems that depend on **context not seen during training** — the `novel_premises` split as a benchmark. Its finding is a lane-C argument: context-conditioning substantially beats state-only methods, and **miniF2F cannot see the difference**, which is a benchmark-design failure of the same family as SCMD's own measured 0.2650 ambient floor. Ships NTP-TOOLKIT, the Tier D repo this project pins and has never used | [pdf](pdf/2408.03350.pdf) |
| `asher2025leanexplore` | LeanExplore: A search engine for Lean 4 declarations | arXiv preprint · 2506.11085 | A shipped hybrid retriever over Lean 4 declarations: semantic embedding + **BM25+** + a **PageRank score over the reference graph**. The third term is the proof/dependency DAG used as a *prior*, which SCMD has the raw material for (`deps.jsonl`, 8,169 modules) and does not use. Two of its four embedding sources — docstrings, informal translations — are exactly the evidence GAP-M2-020 says the model is denied | [pdf](pdf/2506.11085.pdf) |
| `mohamed2025leansmt` | lean-smt: An SMT tactic for discharging proof goals in Lean | CAV 2025 · 2505.15796 | **The ambient-reach hazard, industrialised.** A tactic that translates a goal to SMT and *reconstructs the solver's proof into native Lean* — every such tactic raises the zero-parameter floor GAP-M7-007 measures at 0.2650. Its trusted-base discipline mirrors `AMBIENT_V1`'s frozen digest, and its reconstruction direction is the inverse of what C3's repair loop needs | [pdf](pdf/2505.15796.pdf) |
| `rowney2026dslean` | DSLean: A Framework for Type-Correct Interoperability Between Lean 4 and External DSLs | FMCAD 2026 · 2602.18657 | Specification-driven **bidirectional** `Expr` ↔ external-syntax translation — the principled version of `hypo.py`'s five-rung pretty-printer ladder (0.992639 over 110,181, each rung defeq-verified) and of the Layer 3→4 seam where `ppExpr` prints for a reader, not a parser. If lane J.2 ever needs a Lean tactic grammar, this is where the specification would live | [pdf](pdf/2602.18657.pdf) |
| `tang2025leansurvey` | A Comprehensive Survey of the Lean 4 Theorem Prover: Architecture, Applications, and Advances | arXiv preprint (single author) · 2501.18639 | The outside map of what `references/lean/` maps from the inside — architecture, type system, **metaprogramming and elaboration** as the two innovations, which are the layers every J.1 candidate operates at. Not version-pinned; where it and `references/lean/` disagree, the pinned notes win | [pdf](pdf/2501.18639.pdf) |

### Tier J.2 — Constrained decoding for masked diffusion

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `muendler2025constraineddiffusion` | Constrained Decoding of Diffusion LLMs with Context-Free Grammars | arXiv preprint (ETH SRI) · 2508.10111 | **The most directly integrable mechanism in this tier**, aimed at SCMD's largest measured defect (parse failure at **3.15–3.86×** the matched AR arm's rate, the largest identified cause of the pass@1 deficit). First CFG-constrained decoding for *diffusion*, by reduction to **additive infilling** — can a partial output with holes be completed? — which is the question a denoiser faces and no prefix-based AR constrainer can answer. Public implementation | [pdf](pdf/2508.10111.pdf) |
| `dang2026automatadiffusion` | Constrained Decoding for Diffusion Language Models via Efficient Inference over Finite Automata | arXiv preprint · 2607.07026 | **The theoretical core: *masking tokens independently at each position is not enough*** — a dLLM samples from a fully-factorized mean-field distribution while constraints act globally, so locally valid tokens combine into invalid sequences. Any naive per-position rule bolted onto `sample.py` is that unsound construction. Gives the exact constrained mean-field posterior for **finite automata** — and GAP-M3-005 (no content after the first `<pad>`; 194/800 draws, **none succeeds**) is a two-state automaton | [pdf](pdf/2607.07026.pdf) |
| `jin2026epic` | EPIC: Efficient and Parallel Inference under CFG Constraints for Diffusion Language Models | arXiv preprint · 2606.00722 | **The cost line, measured**: existing CFG methods are up to **4× slower** and "substantially diminish one of the key advantages of diffusion models, namely parallel decoding" — which is SCMD's whole architectural bet. Three named recoveries: lexing memoization, Earley-style parsing over deterministic automata, and **relaxed compatible-subset selection for parallel commit**, the one that preserves a multi-position schedule | [pdf](pdf/2606.00722.pdf) |
| `zhang2026lookahead` | Lookahead-then-Verify: Reliable Constrained Decoding for Diffusion LLMs under Context-Free Grammars | arXiv preprint · 2602.00612 | States **why AR grammar machinery does not port**: existing parsers process *complete prefixes* — prefixes with no ungenerated token — which aligns with left-to-right generation and not with a partially-filled array. Its own device is lookahead verification preserving *extendability* rather than local legality, which is the right invariant for a denoiser. Fourth distinct mechanism in two years: the lane is unsettled | [pdf](pdf/2602.00612.pdf) |
| `li2025diffusioncode` | Beyond Autoregression: An Empirical Study of Diffusion Large Language Models for Code Generation | arXiv preprint · 2509.11252 | The largest external evidence on SCMD's paradigm bet for a code-shaped task, and it reads **for** it: 9 diffusion LLMs, 4 benchmarks, best diffusion pass@1 **89.6% / 79.4%** on HumanEval/MBPP against **84.8% / 70.8%** AR — where SCMD's own paired evidence read against it (0.10750 vs 0.18125, p = 0.0347). Also: stronger length extrapolation, which bears on R6 and `Ly = 384`. Not a matched-pair control | [pdf](pdf/2509.11252.pdf) |
| `biagiola2026alignment` | The Alignment Problem in Constrained Code Generation | arXiv preprint · 2606.21619 | **The finding that could kill this lane, and it must be read first.** When the constrainer is **incomplete**, unconstrained decoding *significantly outperforms* constrained decoding on functional correctness — incompleteness pushes the model into low-probability regions. A Lean sublanguage grammar is incomplete by construction. Second number: only **~6% of TypeScript compilation errors are purely syntactic**, so the addressable share may be small. None of the diffusion entries above has been audited this way | [pdf](pdf/2606.21619.pdf) |
| `park2024grammaraligned` | Grammar-Aligned Decoding | NeurIPS 2024 · 2405.21047 | Constrained decoding **distorts the model's distribution** — grammatical outputs at likelihoods not proportional to the model's, hence low-quality. SCMD's ranking key since 2026-08-09 is verified **pass@32+**, and R4's retirement rested on reading SCMD as a *diversity* method; narrowing the sampled distribution attacks that property directly. ASAp is the repair, and it is **prefix-based, so AR-only** | [pdf](pdf/2405.21047.pdf) |
| `ugare2024syncode` | SynCode: LLM Generation with Grammar Augmentation | arXiv preprint · 2403.01632 | The **soundness-and-completeness** yardstick the diffusion entries each trade against, via an offline DFA mask store; **96.07%** of syntax errors eliminated in Python and Go. Its failure mode for Lean is quiet: an *incomplete* sublanguage grammar silently forbids valid proofs, showing up as a pass@k regression no syntax metric explains | [pdf](pdf/2403.01632.pdf) |
| `dong2024xgrammar` | XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models | arXiv preprint · 2411.15100 | The production engineering: split the vocabulary into **context-independent** tokens prechecked offline and context-dependent ones interpreted at runtime, up to **100× over prior solutions** and near-zero end-to-end overhead when co-designed with the inference engine. The precheckable fraction for a Lean tactic grammar over `ms16k` is measurable without a model, and it decides whether this lane costs 4× or ~0 | [pdf](pdf/2411.15100.pdf) |
| `beurerkellner2024domino` | Guiding LLMs The Right Way: Fast, Non-Invasive Constrained Generation | ICML 2024 · 2403.06988 | **Token misalignment named**: subword tokens do not align with syntactic constraints, and methods that get it wrong *significantly impair task accuracy*. SCMD paid the Lean version at S5 — BPE merged a tactic's last character with the following delimiter, and isolating a pre-token-final `)` cost **3.40% of the token budget** to move alignment 0.9609 → 0.9967. `ms16kt`/`ms32kt`'s 83/83 single-token base tactics are the asset a subword-aligned Lean constraint would start from | [pdf](pdf/2403.06988.pdf) |
| `xu2025minimalistproof` | A Minimalist Proof Language for Neural Theorem Proving over Isabelle/HOL | arXiv preprint · 2507.18885 | **The alternative to constraining the output: shrink it.** Minilang is **10 proof operations**, with a rule-based Isar translator converting **~340K proofs at ~85%** and a controlled finetuned comparison against Isar. The honest fallback if the Lean-grammar feasibility question comes back negative — and the ~15% loss is the shape of what SCMD would pay, a corpus-schema change on the scale of S8b's `Lp` move | [pdf](pdf/2507.18885.pdf) |

### Tier J.3 — Representation and the combinatorics: the lambda-term graph and the proof DAG

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `kogkalidis2024quill` | Learning Structure-Aware Representations of Dependent Types | NeurIPS 2024 · 2402.02104 | **The closest published system to what SCMD's premise slots should be, and it names the property in the maintainer's own words: *structural rather than nominal*.** Dependent type theory, premise selection, a **Transformer** rather than a GNN. Gives the de Bruijn critique (an index is "not much good in itself" — enumerably infinite, meaning only by ancestry) and the fix: *resolve* the index into a pointer to the binder node. Its "Reference Representations" section is the dependency DAG encoded — lemmas form a poset, partitioned into levels, encoded level-by-level into a dynamic embedding table: **adaptive-depth encoding by a fixed-depth network**. The plain Transformer baseline *"collapses, utterly and completely"* | [pdf](pdf/2402.02104.pdf) |
| `bauer2023mlfmf` | MLFMF: Data Sets for Machine Learning for Mathematical Formalization | NeurIPS 2023 D&B · 2310.16005 | **mathlib itself, published as a graph** — every library represented two ways at once: a heterogeneous network carrying modular structure and references between entries, *and* s-expressions giving every entry's syntax tree. Term structure and dependency DAG side by side, for Lean 4 Mathlib among others, >250,000 entries. SCMD's corpus is a list of examples and carries neither | [pdf](pdf/2310.16005.pdf) |
| `willsey2020egg` | egg: Fast and Extensible Equality Saturation | POPL 2021 · 2004.03082 | **The canonical structure for "the combinatorics of rewriting a term with a set of lemmas"** — an exponential set of equivalent terms in space that grows with the *sharing*. Originally developed for automated theorem provers and repurposed for compilers, which closes the same loop Tier I found for term indexing. `rebuilding` and **e-class analyses** (a domain-specific analysis riding inside the e-graph) are the two contributions; the second is where a Lean typecheck or an admissibility screen would live | [pdf](pdf/2004.03082.pdf) |
| `schneider2025slottedegraphs` | Slotted E-Graphs: First-Class Support for (Bound) Variables in E-Graphs | PLDI 2025 · PACMPL 9 | Makes bound variables a **first-class feature of the data structure**: e-classes parameterised by *slots* abstracting over free variables, so terms differing only by variable names are represented **uniquely**. Name-invariance as an invariant of the structure rather than a preprocessing step. Its evaluation includes a theorem-proving case study and reports problems solvable with slots and **not** with de Bruijn indices — a direct statement about the representation Lean's `Expr` uses | [notes](notes/schneider2025slottedegraphs.md) · *no pdf (PLDI/ACM; authors' copy URL in note)* |
| `tiurin2025categoricalegraphs` | Categorical E-Graphs for Lambda Calculi | arXiv preprint · 2505.00807 | The **second independent 2025 attack** on the same open problem — e-graphs "lacked native support for variable binding" — via string diagrams in monoidal closed categories, realised as **hierarchical hypergraphs** with DPO rewriting. The hypergraph realisation is the natural common object between the search structure and Tier I lane I.2's learned hypergraph representations, a bridge nobody has built | [pdf](pdf/2505.00807.pdf) |
| `zucker2026liftingegraphs` | Lifting E-Graphs: A Function Isn't a Constant | arXiv preprint (**unrefereed**, single author) · 2606.22734 | The **third** distinct approach in two years — α-canonical variables via thinning bitvectors and a thinning-aware union-find. Held for the mechanism and for what three approaches in two years means: the capability is new, so this is a build and not an adoption. Its opening line is the lane's warning, and this project has the receipts: *"Variables are quite subtle and easy to get wrong"* | [pdf](pdf/2606.22734.pdf) |
| `yang2019astactic` | Learning to Prove Theorems via Interacting with Proof Assistants | ICML 2019 · 1905.09381 | **The ITP precedent for a grammar action space**: ASTactic *generates tactics as programs in the form of ASTs*, under a CFG fixed at train and test time, so a syntactically impossible tactic is unreachable rather than unlikely. The bridge between lane J.2 (legality at sampling time) and J.3 (change what is emitted). CoqGym's environment — an agent starting from *a set of premises and a goal* — is SCMD's framing from the interactive side | [pdf](pdf/1905.09381.pdf) |
| `bansal2019holist` | HOList: An Environment for Machine Learning of Higher-Order Theorem Proving | ICML 2019 · 1904.03241 | Fixes the ITP action space as **(tactic, arguments)** — the decomposition SCMD realises as a vocabulary head plus a pointer head, and whose tension is R9. Also the environment Tier I's `paliwal2019graphrepr` runs in, which supplies the missing context for that ablation's 49.95% / 45.67% / 37.36% proofs-closed figures | [pdf](pdf/1904.03241.pdf) |
| `sanchezstern2019proverbot` | Generating Correctness Proofs with Neural Networks | MAPL 2020 · 1907.07794 | The cheap end of the action-space family — separate tactic and argument heads, small networks — producing proofs for **28%** of CompCert's obligations *when combined with* other machinery. The right control arm: some of what a structured decoder buys is available from a very small model with the right action space | [pdf](pdf/1907.07794.pdf) |
| `wu2021tacticzero` | TacticZero: Learning to Prove Theorems from Scratch with Deep Reinforcement Learning | NeurIPS 2021 · 2102.09756 | Search strategy *and* tactic-and-argument prediction learned end-to-end, with ITP as an MDP whose **state is a set of potential derivation paths** — the combinatorial object neither SCMD's encoder nor its decoder represents. Same reward source as P12, different action space: P12 makes the *denoising policy* learnable, this makes the *proof search* learnable | [pdf](pdf/2102.09756.pdf) |
| `wang2020generatetheorems` | Learning to Prove Theorems by Learning to Generate Theorems | NeurIPS 2020 · 2002.07019 | Makes the derivation DAG a **generative** object: the generator walks it forward by repeatedly applying inference rules, so the walk *is* the proof. The second member of the family `wu2025alchemy` anchors, and the one whose objects are proofs rather than mutated statements. Metamath's one-substitution step has no Lean analogue, which is exactly the transfer cost | [pdf](pdf/2002.07019.pdf) |
| `rabinovich2017asn` | Abstract Syntax Networks for Code Generation and Semantic Parsing | ACL 2017 · 1704.07535 | The origin of the modular grammar decoder, and the source of the constraint ladder the dossier reuses: **well-formedness, well-typedness, executability** — which is `verified = admissible ∧ closed ∧ axioms_ok` under other names, and SCMD's decoder addresses none of the three. Also names the shape of the problem: *structured but not synchronous* | [pdf](pdf/1704.07535.pdf) |
| `yin2017syntacticneural` | A Syntactic Neural Model for General-Purpose Code Generation | ACL 2017 · 1704.01696 | The grammar as **prior knowledge**, and ASTs as free supervision — "deterministically generated for all well-formed programs using standard parsers". SCMD has that asset and discards it: S5 aligned tactic spans to token boundaries at 0.9967 (S26: 0.99723) at a deliberate 3.40% budget cost, and nothing at generation time uses them. The "standard parsers" clause is exactly where Lean differs | [pdf](pdf/1704.01696.pdf) |
| `yin2018tranx` | TranX: A Transition-based Neural Abstract Syntax Parser for Semantic Parsing and Code Generation | EMNLP 2018 · 1810.02720 | The general statement of grammar-as-action-space: the target syntax **constrains the output space** and the grammar is supplied as external knowledge, so a new language costs a new abstract syntax description. Separates the *representation* (a linearised transition sequence, adoptable into SCMD's flat `Ly` budget) from the *decoder* that walks it — the cheap version of this candidate | [pdf](pdf/1810.02720.pdf) |
| `guo2019hoogleplus` | Program Synthesis by Type-Guided Abstraction Refinement | POPL 2020 · 1911.04091 | **Type-directed component-based synthesis** — typed components plus a query type, which is `BASE` plus `TARGET` minus the learning. Names why the naive version fails at library scale and why it is SCMD's failure too: **polymorphic components "infinitely explode" the search graph**, which is GAP-M2-008 from the substrate side. TYGAR's answer — a graph over *abstract* types, refined where wrong — is a **self-repairing lossy index**, a point Tier I's static depth-`k` codes do not occupy | [pdf](pdf/1911.04091.pdf) |
| `zhang2024tacticrules` | Learning Rules Explaining Interactive Theorem Proving Tactic Prediction | arXiv preprint · 2411.01188 | Prices the structural-feature half honestly from inside the ITP community — AST path features, and *"for complex and precise features, pre-computation is prohibitively expensive"*. Its use of the learned rules is the pattern to note: **filter an existing selector's output**, not replace it, which is Tier I's `goertzel2021parental` cascade in a second setting and the shape SCMD's structural signal most plausibly pays off in | [pdf](pdf/2411.01188.pdf) |

---

## Tier K — the P17 pad-overweight / measured-LR / optimiser surface (2026-09-16)

**Added 2026-09-16 (19 entries) — the library half of P17's step 1** (`../doc/p16-literature.md`,
which cites these by arXiv id and says they are "added to the library separately"; that document
calls the tier "Tier I", a letter already taken by the 2026-08-17 graph-tokenization tier, so it
lands here as **K**). The maintainer's brief: a `<pad>`-weight sweep, a learning-rate schedule
chosen from the known overfitting profile, hyperparameters chosen from gradient-noise and curvature
**measurement** rather than blind screens, and Muon or a sharpness-aware method as candidates. Four
lanes: `<pad>`/`<eos>` in diffusion LMs (`xie2025dreamcoder`, `liu2026voidpadding`,
`yeo2026dllmvsr`), schedules (`wen2024rivervalley`, `dremov2025cooldown`, `kalra2024warmup`),
measurement (`cohen2021eos`, `cohen2022adaptive`, `yao2020pyhessian`, `liu2020gsnr`,
`balles2018dissecting`, `li2024surge`, `malladi2022adamsde`, `byrd2019importance`,
`kunstner2024heavytail`) and optimisers (`wang2025muontail`, `foret2021sam`, `kwon2021asam`,
`bahri2022samlm`). **Nothing here is adopted and no number from it reaches `whitepaper.md` or
`config/gates.toml`**; the arms these motivate are inert behind `_OPTIONAL` config keys until
P17's Phase 0 measurements admit them.

**One correction found while writing the notes.** `doc/p16-literature.md` §1 reads VoidPadding's
Table 5 as *"the EOS cut alone is worth +9.64"*. The table says the `[EOS]Termination` rule is worth
+9.64 **only on the VoidPadding-trained model**, −0.13 on original LLaDA and −0.01 on RainbowPadding
— the cut is not separable from the single-terminator target. `notes/liu2026voidpadding.md` carries
the detail; the P17 document was not edited from here. Its other *(summary)* figures for VoidPadding
(43.28 / 46.75 / 50.34 and 42.37 / 53.26 / 60.21) and DLLM-VSR (17.8% / 275% / 20.5%) re-derive
exactly from the archived PDFs.

**Scale caveat, as everywhere in this library.** The curvature and edge-of-stability evidence is
CIFAR/ImageNet/WMT-scale and mostly full-batch; the schedule evidence is 124M–1.2B single-pass AR
pretraining; the padding evidence is 7–8B instruction tuning or LoRA fine-tuning; the Muon tail
result is a 160M NanoGPT on synthetic biographies. None of it is a number for a 47M encoder-decoder
trained ~100 epochs at batch 64 on a canvas that is 91.3% `<pad>`.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `cohen2021eos` | Gradient Descent on Neural Networks Typically Occurs at the Edge of Stability | ICLR 2021 · 2103.00065 | P17 D4 — full-batch GD drives the top Hessian eigenvalue up (*progressive sharpening*) until it hovers at `2/η`. The vocabulary and the phenomenon; its own §2 says SGD's sharpness does **not** flatline, which is the caveat at batch 64 | [pdf](pdf/2103.00065.pdf) |
| `cohen2022adaptive` | Adaptive Gradient Methods at the Edge of Stability | arXiv preprint (Google) · 2207.14484 | P17 D4's threshold — full-batch Adam's **preconditioned** sharpness equilibrates at `38/η` at `β1 = 0.9`; minibatch sits below it, further below at smaller batch; warmup pushes it down on a WMT Transformer | [pdf](pdf/2207.14484.pdf) |
| `kunstner2024heavytail` | Heavy-Tailed Class Imbalance and Why Adam Outperforms Gradient Descent on Language Models | NeurIPS 2024 · 2402.19449 | P17's rare-class reading — under GD the loss on infrequent classes falls far more slowly; Adam and sign descent are less sensitive; reproduced with deterministic training, so the cause is the class distribution, not noise | [pdf](pdf/2402.19449.pdf) |
| `wang2025muontail` | Muon Outperforms Adam in Tail-End Associative Memory Learning | arXiv preprint · 2509.26030 | P17 `muon_hybrid` admission — Muon learns **tail classes** better than Adam (group-15 FTA 0.976 vs 0.264 at 10k steps, 160M NanoGPT), with the gain localised to V/O attention and FFN matrices — the layer-stack weights the hybrid selects | [pdf](pdf/2509.26030.pdf) |
| `liu2020gsnr` | Understanding Why Neural Networks Generalize Well Through GSNR of Parameters | ICLR 2020 · 2001.07384 | P17 D3 — the definition: a parameter's gradient signal-to-noise ratio is its gradient's squared mean over its variance across the data; larger GSNR tracks a smaller generalization gap (under stated approximations) | [pdf](pdf/2001.07384.pdf) |
| `balles2018dissecting` | Dissecting Adam: The Sign, Magnitude and Variance of Stochastic Gradients | ICML 2018 · 1705.07774 | P17 D3 and the AdamW channel analysis — Adam = per-coordinate **sign** × a **variance adaptation factor** `sqrt(1/(1 + relative variance))`, i.e. `sqrt(GSNR/(1+GSNR))` **[d]**: low-GSNR groups get shorter steps | [pdf](pdf/1705.07774.pdf) |
| `byrd2019importance` | What is the Effect of Importance Weighting in Deep Learning? | ICML 2019 · 1812.03372 | **The prior against the pad-weight sweep** — on a net that separates its training data, importance weighting's effect fades over epochs; L2 and BatchNorm (not dropout) restore some of it, via "the wrong abstraction". SGD classification, so a prior, not a prediction for AdamW | [pdf](pdf/1812.03372.pdf) |
| `foret2021sam` | Sharpness-Aware Minimization for Efficiently Improving Generalization | ICLR 2021 · 2010.01412 | P17 `sam_rho` — minimise loss and sharpness together; one hyperparameter `ρ`; two backprops per update. Vision only | [pdf](pdf/2010.01412.pdf) |
| `kwon2021asam` | ASAM: Adaptive Sharpness-Aware Minimization for Scale-Invariant Learning of Deep Neural Networks | ICML 2021 · 2102.11600 | P17 `sam_adaptive` — a scale-invariant sharpness that fixed-radius SAM lacks; its `ρ` lives on a different scale (0.5–1.0 vs 0.05), so a SAM grid does not carry over. One IWSLT Transformer arm | [pdf](pdf/2102.11600.pdf) |
| `bahri2022samlm` | Sharpness-Aware Minimization Improves Language Model Generalization | ACL 2022 · 2110.08529 | P17's case for SAM under limited data — gains on T5/mT5 fine-tuning grow as the training split shrinks; ~25% overhead with a sub-batch approximation; `ρ` 0.05 (Small) / 0.15 (Base+). Fine-tuning, not repeated pretraining | [pdf](pdf/2110.08529.pdf) |
| `li2024surge` | Surge Phenomenon in Optimal Learning Rate and Batch Size Scaling | NeurIPS 2024 · 2405.14578 | P17 D2's LR cap — for Adam-style (sign) optimisers the optimal LR is non-monotone in batch, peaks at `B = B_noise`, and scales as `√B` for `B ≪ B_noise`; the peak moves to larger batch as training progresses | [pdf](pdf/2405.14578.pdf) |
| `malladi2022adamsde` | On the SDEs and Scaling Rules for Adaptive Gradient Algorithms | NeurIPS 2022 · 2205.10287 | P17 κ-batch arm — Adam's square-root scaling rule from an SDE: `η√κ`, `1−β1` and `1−β2` scaled by `κ`, `ε/√κ`. At `β2 = 0.95`, κ = 4 gives `β2 = 0.80` **[d]** | [pdf](pdf/2205.10287.pdf) |
| `wen2024rivervalley` | Understanding Warmup-Stable-Decay Learning Rates: A River Valley Loss Landscape Perspective | arXiv preprint (Stanford) · 2410.05192 | P17 WSD arm — the stable phase progresses along a "river" while oscillating across hills, the decay removes the oscillation; decay fraction insensitive near 10%. 0.1B–1.2B single-pass | [pdf](pdf/2410.05192.pdf) |
| `dremov2025cooldown` | Training Dynamics of the Cooldown Stage in Warmup-Stable-Decay Learning Rate Scheduler | TMLR 2025 · 2508.01483 | P17 `cooldown_beta2` — consistent gains from **higher `β2` during the cooldown**, comparable in size to choosing the cooldown shape; shape is a bias-variance trade-off. 210M single-pass | [pdf](pdf/2508.01483.pdf) |
| `kalra2024warmup` | Why Warmup the Learning Rate? Underlying Mechanisms and Improvements | NeurIPS 2024 · 2406.09405 | Reading P17's early checkpoints — warmup's benefit is tolerating a larger target LR by moving to better-conditioned regions; for Adam the controlling quantity is the preconditioned sharpness, which starts high, and instabilities are retained in Adam's memory | [pdf](pdf/2406.09405.pdf) |
| `yao2020pyhessian` | PyHessian: Neural Networks Through the Lens of the Hessian | IEEE BigData 2020 · 1912.07145 | P17 D4's implementation pattern — top eigenvalues by power iteration on Hessian-vector products (one backprop each), trace by Hutchinson, density by stochastic Lanczos quadrature; warns the top eigenvalue alone may not be representative | [pdf](pdf/1912.07145.pdf) |
| `xie2025dreamcoder` | Dream-Coder 7B: An Open Diffusion Language Model for Code | arXiv preprint (HKU · Huawei) · 2509.01142 | P17 pad-overweight precedent — SFT showed "excessive loss from padding tokens"; fixed by **random truncation** of responses in a batch and a **decaying `[PAD]` logit penalty** at inference. No isolating ablation. Distinct from `xie2025mhc` | [pdf](pdf/2509.01142.pdf) |
| `liu2026voidpadding` | VoidPadding: Let [VOID] Handle Padding in Masked Diffusion Language Models so that [EOS] Can Focus on Semantic Termination | arXiv preprint (Tsinghua) · 2606.17999 | P17 `eos_terminator` + `G1_eos_cut`/`G2_eos_void` — train on one `[EOS]` then `[VOID]*`, ban `[VOID]` at sampling, stop at the leftmost `[EOS]`. Four-task means LLaDA 43.28/46.75/50.34, Dream 42.37/53.26/60.21 (orig/Rainbow/Void). The EOS cut is worth +9.64 **only** with the `[VOID]` target (−0.13 on original LLaDA) | [pdf](pdf/2606.17999.pdf) |
| `yeo2026dllmvsr` | Diffusion Large Language Models for Visual Speech Recognition | EMNLP 2026 (accepted) · 2605.28456 | P17's **`pad_weight > 0`** rule — a DLLM trained with padding excluded from the loss (EOS still supervised) reaches WER 17.8% at oracle length and **275.0%** when it chooses the length; adding full-canvas PAD training restores 20.5%. Lip reading, Dream-7B + LoRA, single runs | [pdf](pdf/2605.28456.pdf) |

---

## Tier L — the stochastic-to-classical LR phase-transition surface (2026-09-17)

**Added 2026-09-17 — the P17 Phase 0c follow-up.** Phase 0b's branch-replica measurement
(`tools/measure/lr_branches.py`, `plan/queue/2026-09-17-node1-p17-phase0c.toml`) found the
current peak LR indistinguishable from a pure-diffusion signature (raw-distance exponent ≈ 1/2,
drift²/D signal fraction ≈ 0.5) and Phase 0c was pre-registered to separate the LR axis from the
elapsed-steps axis in that reading. This tier is the literature review requested alongside it:
Langevin/SDE models of SGD (the "stochastic" half), discretization-stability / edge-of-stability
(the "classical" half, extending `cohen2021eos` and `cohen2022adaptive` — already Tier K — to the
mini-batch setting), and the noisy-quadratic-model precedent for the drift-plus-diffusion split
`doc/p17-langevin-eos-literature.md` uses to read Phase 0b/0c's numbers. **Nothing here is adopted
and no number from it reaches `whitepaper.md` or `config/gates.toml`** — Phase 0c's own measured
`gammaD(m, n)` grid is the evidence; this tier is the theoretical vocabulary for reading it.

**Scale and provenance caveat.** Four entries (`mandt2017sgdbayes`, `li2021sdevalidity`,
`jastrzebski2018three`, `zhang2019nqm`) are refereed or long-standing widely-cited preprints on
convex/simple or vision-scale settings; `andreyev2024eoss` is a December-2024 preprint extending
`cohen2021eos` to mini-batch SGD, not yet at a refereed venue as of this note. **Two are
single-author 2026 preprints held for mechanism/pattern only, flagged in their own notes exactly
as Tier G.6 flags its two unrefereed entries**: `litman2026originofeos` and `xu2026spectraledge`
(the latter's "phase transition" is grokking over training time, a different phenomenon from
Phase 0c's transition over the learning-rate axis — see its note's caveat before citing it as
support for anything about SCMD).

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `mandt2017sgdbayes` | Stochastic Gradient Descent as Approximate Bayesian Inference | JMLR 18 (2017) · 1704.04289 | The Langevin/stationary-distribution picture of constant-LR SGD — the mechanism behind Phase 0b's held-out-loss ordering (lower constant multiplier → smaller noise floor, not just a slower walk to the same one) | [pdf](pdf/1704.04289.pdf) |
| `li2021sdevalidity` | On the Validity of Modeling SGD with Stochastic Differential Equations (SDEs) | arXiv preprint (Princeton/IAS) · 2102.12470 | States that the SDE/diffusion approximation is formally justified only for "tiny LR" and that direct experimental verification is computationally infeasible — the gap Phase 0c's empirical `gammaD(m, n)` grid fills for SCMD's own trajectory rather than assuming it | [pdf](pdf/2102.12470.pdf) |
| `jastrzebski2018three` | Three Factors Influencing Minima in SGD | arXiv preprint · 1711.04623 | LR/batch ratio as the single "temperature" governing the SDE regime — the quantity Phase 0b/0c's multiplier `m` rescales at fixed batch, and the precedent for reading a `spread`/`cycle` LR arm as equivalent in kind to a batch-size intervention | [pdf](pdf/1711.04623.pdf) |
| `zhang2019nqm` | Which Algorithmic Choices Matter at Which Batch Sizes? Insights From a Noisy Quadratic Model | NeurIPS 2019 · 1907.04164 | The exactly-solvable analytic model of the SAME drift-plus-diffusion decomposition Phase 0c's `drift² = D − S/2` estimates empirically, and the "critical batch size" precedent for asking where `gammaD(m, n)` would plateau rather than keep climbing | [pdf](pdf/1907.04164.pdf) |
| `andreyev2024eoss` | Edge of Stochastic Stability: Revisiting the Edge of Stability for SGD | arXiv preprint · 2412.20553 | Extends `cohen2021eos`'s full-batch `2/η` result to mini-batch SGD: what stabilizes is **Batch Sharpness**, not the full Hessian's λmax, which is "generally smaller" — the literature-level account of why Phase 0b's SLQ `mass_above_adam_cutoff` can be tiny while the raw λmax/threshold ratio is not | [pdf](pdf/2412.20553.pdf) |
| `litman2026originofeos` | The Origin of Edge of Stability | arXiv preprint (Stanford) · 2604.20446 | A forcing derivation for WHY curvature is driven toward `2/η` from arbitrary initialization, rather than only self-regulating once near it — grounds reading a small measured `mass_above_adam_cutoff` as informative about the dynamical regime, not estimator noise. Single-author, 2026-04, unrefereed | [pdf](pdf/2604.20446.pdf) |
| `xu2026spectraledge` | Spectral Edge Dynamics: An Analytical-Empirical Study of Phase Transitions in Neural Network Training | arXiv preprint · 2603.28964 | An explicit dimensionless "adiabatic parameter" pattern (`A = ‖K̇‖/(ηg²)`, `A ≪ 1` stable / `A ~ 1` transitional) — structurally the same kind of object as `gammaD(m, n)`, though its own "phase transition" (grokking over training time) is a different phenomenon from Phase 0c's (over the LR axis). Single-author, 2026-03/05, unrefereed | [pdf](pdf/2603.28964.pdf) |

---

## Tier M — the catapult / large-learning-rate phase surface (2026-09-18)

**Added 2026-09-18 for P17 Phase 0e.** Phase 0c found the SDE collapse breaking between m=10 and
m=30 with **zero** non-finite steps, a loss that jumps and then falls, and replica spread *below*
what the continuous description predicts. That is `lewkowycz2020catapult`'s catapult phase clause by
clause, and not its divergent phase at all — so the tier exists to test whether SCMD found something
new or re-found a named phenomenon. `cohen2022adaptive` (Tier K) is the bridge to AdamW; the Tier L
entries are the collapse description whose breakdown is at issue. **Nothing here is adopted and no
number from it reaches `whitepaper.md` or `config/gates.toml`** — Phase 0e's own traces are the
evidence.

**Scale caveat.** Every threshold in this tier is derived for squared loss under plain GD at
initialisation, on wide or quadratic models, with vision-scale empirics. SCMD is a 47M
encoder-decoder under masked-diffusion cross-entropy with AdamW, branching from mid-training
checkpoints at batch 64. What transfers is the **ordered phase structure**, which is what makes the
hypothesis falsifiable; the constants do not.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `lewkowycz2020catapult` | The Large Learning Rate Phase of Deep Learning: The Catapult Mechanism | arXiv preprint (Google) · 2003.02218 | The mechanism and the three phases — "the loss initially grows, while the weight norm and curvature decrease. Once the curvature is low enough, optimization converges", against a divergent phase where loss *and* parameters diverge. Phase 0c's m=30 matches the first and not the second | [pdf](pdf/2003.02218.pdf) |
| `zhu2023quadraticcatapult` | Quadratic Models for Understanding Catapult Dynamics of Neural Networks | arXiv preprint · 2205.11787 | The phases as NAMED thresholds (`ηcrit < η < ηmax`), which turns "is this a catapult" into a prediction about order — and the point that a *linear* model has no catapult at all, so the effect belongs exactly where a locally-linear description breaks | [pdf](pdf/2205.11787.pdf) |
| `zhu2024catapultssgd` | Catapults in SGD: Spikes in the Training Loss and Their Impact on Generalization Through Feature Learning | ICML 2024 · 2306.04815 | The bridge to mini-batch: SGD's loss spikes ARE catapults. Also that they live in a low-dimensional top-eigenvector subspace (why a mass-weighted SLQ statistic misses them) and that smaller batches give MORE of them — SCMD's batch 64 is small for this literature | [pdf](pdf/2306.04815.pdf) |

---

## Tier N — the P17 round-2 surface: catapults mid-training, flatness, schedule laws, critical batch, anomalous diffusion (2026-09-18)

**Added 2026-09-18 for the P17 round-2 literature review** (`../doc/p17-literature-round2.md`), which
read Tiers K, L and M claim-by-claim against what the campaign has actually measured — Phase 0's two
failed sanity gates, Phase 0b's SLQ and MC-noise records, Phase 0c's `(m, n)` branch grid, and
S37's twelve-arm × three-seed screen — and searched the five surfaces those three passes left open.
**Nothing here is adopted and no number from it reaches `whitepaper.md` or `config/gates.toml`.**

Five lanes, plus two closures:

1. **Catapults from a MID-TRAINING checkpoint.** Every Tier M threshold is stated for squared loss
   under plain GD *at initialisation*; SCMD branches from epoch-10 and epoch-49 AdamW checkpoints.
   **The negative result is worth as much as the entries**: no study was found that measures the
   catapult phenomenon from a mid-training checkpoint of a language model. The four entries here are
   the nearest neighbours — early-phase-determines-trajectory, catapults under momentum, a mechanism
   for spike shape, and the instrument problem.
2. **Flatness ↛ generalization.** Tier M's advertised payoff is a flatter endpoint; SCMD's own
   held-out loss *rises* monotonically with the multiplier. Three independent lines say the payoff
   does not follow.
3. **Learning-rate schedule laws.** Tier K left cosine-vs-WSD "unsettled at 100 epochs"; these
   predict the loss curve across schedules rather than running them.
4. **Critical batch size and η/B.** `jastrzebski2018three` (Tier L) makes η/B the control variable
   and Phase 0 admitted a batch arm that has never run.
5. **Anomalous diffusion.** Phase 0c's `β_S ≈ 0.9` with no trend over three decades is a null Tier
   L's noisy-quadratic model does not predict. These two entries measure the same exponent, the same
   way, from the same kind of checkpoint — and report the same range.

**Scale caveat.** Lanes 1, 2 and 5 are vision-scale and mostly plain SGD or full-batch GD; lanes 3
and 4 are single-pass decoder-only AR pretraining at 25M–7B. None of it is a 47M encoder-decoder
under masked-diffusion cross-entropy at batch 64 over a corpus seen ~100 times. What each entry is
cited for is stated in its own note, and every note carries a scale line.

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `jastrzebski2020breakeven` | The Break-Even Point on Optimization Trajectories of Deep Neural Networks | ICLR 2020 · 2002.09572 | Lane 1 — *when* in training a learning rate acts is itself a variable: SGD's early hyperparameters set the curvature and gradient-covariance conditioning the rest of the trajectory inherits. Makes Phase 0e run D's "does the onset move between epoch 10 and epoch 49" a real prediction. Reaches `2/η` independently of `cohen2021eos` | [pdf](pdf/2002.09572.pdf) |
| `phunyaphibarn2024largecatapults` | Gradient Descent with Polyak's Momentum Finds Flatter Minima via Large Catapults | arXiv preprint · 2311.15051 | Lane 1 — the momentum half Tier M omits: momentum makes catapults LARGER, via "prolonging" self-stabilization. SCMD runs AdamW at `β1 = 0.9`, and `cohen2022adaptive`'s `38/η` is stated *for* that β1 | [pdf](pdf/2311.15051.pdf) |
| `li2024lossspike` | Loss Spike in Training Neural Networks | arXiv preprint · 2305.12133 | Lane 1 — a mechanism for the *shape* of the m=30 trace (lower-loss-as-sharper region → exponential rise → stabilise on a flat region), and an independent arrival at lane 2's conclusion from the spike side | [pdf](pdf/2305.12133.pdf) |
| `huang2026instabilitymonitors` | Mechanism-Driven Monitors for Preemptive Detection of LLM Training Instability | arXiv preprint · 2606.28116 | Lane 1, the INSTRUMENT half — "Loss, gradient norms, and weight norms are the most delayed indicators", which is `doc/p17-catapult.md` §2's "a mean is the wrong summary for a transient" as a general result. Recent, unrefereed | [pdf](pdf/2606.28116.pdf) |
| `kaur2023maxhessian` | On the Maximum Hessian Eigenvalue and Generalization | arXiv preprint · 2206.10654 | Lane 2, load-bearing — scaling batch and LR together changes λmax without changing generalization. Second author is `cohen2021eos`/`cohen2022adaptive`'s author, i.e. the EoS line's own qualification of its flatness reading. Settles what a Phase 0f sharpness number could and could not conclude | [pdf](pdf/2206.10654.pdf) |
| `dinh2017sharpminima` | Sharp Minima Can Generalize For Deep Nets | ICML 2017 · 1703.04933 | Lane 2 — Euclidean flatness is not reparametrisation-invariant, so a curvature number is a fact about coordinates as much as about the surface. The caveat to state *before* Phase 0f runs | [pdf](pdf/1703.04933.pdf) |
| `andriushchenko2023modernsharpness` | A Modern Look at the Relationship between Sharpness and Generalization | ICML 2023 · 2302.07011 | Lane 2 — tests the *reparametrisation-invariant* fix (`kwon2021asam`, Tier K) at scale and finds sharpness correlates with the learning rate rather than with generalization. The only lane-2 entry covering transformers | [pdf](pdf/2302.07011.pdf) |
| `luo2025multipower` | A Multi-Power Law for Loss Curve Prediction Across Learning Rate Schedules | ICLR 2025 · 2503.12811 | Lane 3 — predicts a whole loss curve for an unseen schedule from a few fitted runs; minimising over schedules discovers one resembling WSD that beats cosine. A third independent route away from cosine, after `bergsma2025d2z` and `hagele2024cooldown` | [pdf](pdf/2503.12811.pdf) |
| `tissue2024annealing` | Scaling Law with Learning Rate Annealing | arXiv preprint · 2408.11029 | Lane 3 — the same decomposition in closed form (`S1` the area under the LR curve, `S2` the annealing area), fitted from one or two curves. Held beside `luo2025multipower` because agreement between two independent fits is the evidence | [pdf](pdf/2408.11029.pdf) |
| `lewkowycz2021decay` | How to decay your learning rate | arXiv preprint · 2103.12682 | Lane 3, and the bridge to lane 1 (same author as `lewkowycz2020catapult`) — decay after the weight norm bounces; where it does not bounce, a complex schedule matches a constant LR with a decay at the end. A measurable trigger, from a series SCMD already logs | [pdf](pdf/2103.12682.pdf) |
| `merrill2025cbsrevisited` | Critical Batch Size Revisited: A Simple Empirical Approach to Large-Batch Language Model Training | arXiv preprint · 2505.23971 | Lane 4 — the direct challenge to `mccandlish2018noisescale`'s noise-scale proxy, which is the estimator P17's `batch_x4_malladi` trigger reads. Also: CBS is near 0 at initialisation and rises, so a `B_simple` measured at one checkpoint prices one checkpoint | [pdf](pdf/2505.23971.pdf) |
| `shallue2019dataparallelism` | Measuring the Effects of Data Parallelism on Neural Network Training | JMLR 20 (2019) · 1811.03600 | Lane 4 — the 35-workload study behind `zhang2019nqm`'s model, naming the three regions (perfect scaling → diminishing returns → no benefit), and the finding that batch-size disagreements in the literature are mostly metaparameter tuning | [pdf](pdf/1811.03600.pdf) |
| `kunin2023limitingdynamics` | The Limiting Dynamics of SGD: Modified Loss, Phase Space Oscillations, and Anomalous Diffusion | arXiv preprint · 2107.09133 | Lane 5, **the closest match in the library to what Phase 0b/0c measured** — the same log-log displacement exponent, from resumed *converged* checkpoints, reported at c = 1.075–1.616 against SCMD's `gammaD` 1.091–1.368 at the shipped peak LR. Says the persistence past convergence is the phenomenon, not a measurement failure | [pdf](pdf/2107.09133.pdf) |
| `chen2021anomalousdiffusion` | Anomalous diffusion dynamics of learning in deep neural networks | Neural Networks (2022) · 2009.10588 | Lane 5 — the exponent's *trajectory* (superdiffusion → subdiffusion), and an insensitivity-to-LR claim that is the literature's version of Phase 0c's `S = m·g(t)` collapse. Also a competing non-catapult mechanism for the m=30 breakdown: intermittent big jumps off a fractal-like landscape | [pdf](pdf/2009.10588.pdf) |
| `roulet2024steppingedge` | Stepping on the Edge: Curvature Aware Learning Rate Tuners | arXiv preprint · 2407.06183 | **A closure.** `doc/p16-literature.md` §3 already rested "D5 is a ceiling, never a setting" on this paper and cited it by arXiv id alone — no bib key, no note, no archived PDF. Also the standing objection to the maintainer's dynamic-LR goal | [pdf](pdf/2407.06183.pdf) |
| `yu2020pcgrad` | Gradient Surgery for Multi-Task Learning | NeurIPS 2020 · 2001.06782 | **A closure.** `doc/p16-literature.md` §3 lists PCGrad as D1's class-cosine estimator, by arXiv id alone. Its three-condition diagnosis is why Phase 0's measured `1 − cos ≤ 4.4e-4` is a null on the first condition rather than a weak signal | [pdf](pdf/2001.06782.pdf) |

---

## Tier O — the tokens-per-parameter ratio, theory and practice (2026-12-23)

**Added 2026-12-23 for the ICML paper's page-1 figure** (`../doc/tokens-per-parameter-literature-2026-12.md`),
which plots the size of the largest model one could pretrain on the public Lean code that exists at
each quarter, by applying a tokens-per-parameter rule to the unique Lean token count. The library
already held the spine — `hoffmann2022chinchilla`, `muennighoff2023scaling`,
`prabhudesai2025diffusion`, `hernandez2022repeated`, `xue2023repeat`, `hu2024minicpm`,
`ni2025quokka`, `ni2025superdata` — and this pass adds what the question needed besides: the
Kaplan/Chinchilla resolution, the Chinchilla replication, the data-quality dependence, the
inference-aware and over-training laws, what shipped models actually used, and how much Lean the
code models and provers saw. Three lanes: **O.1** theory (5), **O.2** inference-aware scaling and
practice (10), **O.3** code models and Lean provers (6).

**Scale caveat.** Every rule here was fitted on natural-language or general code corpora, mostly
single-epoch, mostly decoder-only autoregressive at ≥100M parameters; every practice row is a report
of what a lab did, not an optimum. None of it was measured on Lean. Model-card numbers that a report
does not state are flagged as unverified in the note concerned (Llama 3 8B's token count is one).

| key | paper | venue | substantiates | pdf |
|---|---|---|---|---|
| `kaplan2020scaling` | Scaling Laws for Neural Language Models | arXiv preprint (OpenAI) · 2001.08361 | O.1 — the original compute-optimal allocation (`N ∝ C^0.73`, `D ∝ C^0.27`, ratio falling with C), in non-embedding parameters; and Eq. (4.4) `D ≳ 5×10^3·N^0.74`, the only rule stated as a data requirement under early stopping on a fixed dataset | [pdf](pdf/2001.08361.pdf) |
| `porian2024resolving` | Resolving Discrepancies in Compute-Optimal Scaling of Language Models | NeurIPS 2024 · 2406.19146 | O.1 — the experimental Kaplan/Chinchilla resolution: last-layer FLOPs, warmup length and per-size optimiser tuning take `a` from 0.835 to 0.497, with a near-constant ratio of 14–16 tokens/param; LR decay is not needed | [pdf](pdf/2406.19146.pdf) |
| `pearce2024reconciling` | Reconciling Kaplan and Chinchilla Scaling Laws | TMLR 2024 · 2406.12907 | O.1 — the analytical resolution: non-embedding counting at small scale turns Chinchilla's 0.51 into a local 0.78; use total parameters | [pdf](pdf/2406.12907.pdf) |
| `besiroglu2024chinchilla` | Chinchilla Scaling: A replication attempt | arXiv preprint (Epoch AI) · 2404.10102 | O.1 — Chinchilla's Approach 3 re-fitted: the published constants imply ~70 tokens/param, the corrected fit ~20 (25.6 point estimate; 4–40 at ≥1e26 FLOP), so all three approaches agree | [pdf](pdf/2404.10102.pdf) |
| `bi2024deepseekllm` | DeepSeek LLM: Scaling Open-Source Language Models with Longtermism | arXiv preprint (DeepSeek-AI) · 2401.02954 | O.1 — the ratio depends on data quality: `a` rises 0.450 → 0.524 → 0.578 with quality, so higher-quality data favours larger models; the FLOPs/token measure `M`; 7B/67B trained on 2T tokens | [pdf](pdf/2401.02954.pdf) |
| `sardana2024beyond` | Beyond Chinchilla-Optimal: Accounting for Inference in Language Model Scaling Laws | ICML 2024 · 2401.00448 | O.2 — the inference-aware regime: with large inference demand, train smaller and longer than Chinchilla; 47 models from 150M to 6B at 10 to 10,000 tokens/param, single epoch, no saturation found | [pdf](pdf/2401.00448.pdf) |
| `gadre2024overtraining` | Language models scale reliably with over-training and on downstream tasks | arXiv preprint · 2403.08540 | O.2 — the token multiplier M = D/N; over-training from M = 20 to 640 leaves the compute exponent unchanged and moves only the offset; M = 20 near compute-optimal; single epoch | [pdf](pdf/2403.08540.pdf) |
| `touvron2023llama` | LLaMA: Open and Efficient Foundation Language Models | arXiv preprint · 2302.13971 | O.2 practice — 7B/13B on 1.0T and 33B/65B on 1.4T (149 to 21.5 tokens/param [d]); the inference-budget argument; per-source epochs reach ~2.5 at most | [pdf](pdf/2302.13971.pdf) |
| `touvron2023llama2` | Llama 2: Open Foundation and Fine-Tuned Chat Models | arXiv preprint · 2307.09288 | O.2 practice — 2.0T tokens for every size from 7B to 70B (~286 to ~29 tokens/param [d]), "no sign of saturation" | [pdf](pdf/2307.09288.pdf) |
| `grattafiori2024llama3` | The Llama 3 Herd of Models | arXiv preprint · 2407.21783 | O.2 practice — its own compute-optimal fit gives 402B on 16.55T, ~41 tokens/param [d]; the 405B trained on 15.6T; smaller models trained "much longer than is compute-optimal". The 8B's token count is not in the paper | [pdf](pdf/2407.21783.pdf) |
| `yang2025qwen3` | Qwen3 Technical Report | arXiv preprint (Qwen Team, Alibaba), 2025 · 2505.09388 | O.2 practice — one ~36T-token corpus for every size from 0.6B to 235B, so Qwen3-0.6B sits at ~60,000 tokens/param [d]; tokens seen, no unique count or epoch figure | [pdf](pdf/2505.09388.pdf) |
| `gemmateam2024gemma2` | Gemma 2: Improving Open Language Models at a Practical Size | arXiv preprint (Google DeepMind), 2024 · 2408.00118 | O.2 practice — 2T/8T/13T tokens for 2B/9B/27B; the 2B and 9B distilled on more than 50× the compute-optimal token count | [pdf](pdf/2408.00118.pdf) |
| `abdin2024phi3` | Phi-3 Technical Report: A Highly Capable Language Model Locally on Your Phone | arXiv preprint (Microsoft), 2024 · 2404.14219 | O.2 practice — 3.8B on 3.3T tokens (~870/param [d]), 7B and 14B on 4.8T; names a "data optimal" regime its own footnote calls aspirational | [pdf](pdf/2404.14219.pdf) |
| `allal2025smollm2` | SmolLM2: When Smol Goes Big — Data-Centric Training of a Small Language Model | arXiv preprint (Hugging Face), 2025 · 2502.02737 | O.2 practice — 135M/360M/1.7B on 2T/4T/11T tokens (~14,800/11,100/6,500 per param [d]); about 2 epochs overall, a 4–5 epoch cap per dataset | [pdf](pdf/2502.02737.pdf) |
| `zhang2024tinyllama` | TinyLlama: An Open-Source Small Language Model | arXiv preprint (SUTD), 2024 · 2401.02385 | O.2 practice — 1.1B on ~950B unique tokens × ~3 epochs = 3T tokens seen (~2,700 seen / ~860 unique per param [d]) | [pdf](pdf/2401.02385.pdf) |
| `lozhkov2024starcoder2` | StarCoder 2 and The Stack v2: The Next Generation | arXiv preprint (BigCode) · 2402.19173 | O.3 — data-constrained code pretraining in practice: 3B/7B/15B on 3.1–4.1T tokens over 622–913B unique tokens, ~4.5–5.3 epochs, capped by citing `muennighoff2023scaling` | [pdf](pdf/2402.19173.pdf) |
| `guo2024deepseekcoder` | DeepSeek-Coder: When the Large Language Model Meets Programming | arXiv preprint (DeepSeek-AI) · 2401.14196 | O.3 — 1.3B–33B on 2T tokens (87% code); the only stated Lean share of a code corpus: 0.52 GB, 0.07% | [pdf](pdf/2401.14196.pdf) |
| `shao2024deepseekmath` | DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models | arXiv preprint (DeepSeek-AI) · 2402.03300 | O.3 — the base of the DeepSeek provers: 7B, 500B continued-pretraining tokens, AlgebraicStack at 4% (a 10.3B-token corpus); no Lean count | [pdf](pdf/2402.03300.pdf) |
| `xin2024deepseekproverv15` | DeepSeek-Prover-V1.5: Harnessing Proof Assistant Feedback for Reinforcement Learning and Monte-Carlo Tree Search | arXiv preprint (DeepSeek-AI) · 2408.08152 | O.3 — 7B; continued pretraining on Lean/Isabelle/Metamath of unstated size; SFT of 9B tokens over 9,645k sequences | [pdf](pdf/2408.08152.pdf) |
| `lin2025goedelv2` | Goedel-Prover-V2: Scaling Formal Theorem Proving with Scaffolded Data Synthesis and Self-Correction | arXiv technical report · 2508.03613 | O.3 — the open Lean state of the art at 8B/32B is SFT+RL on Qwen3, with no Lean pretraining; RL uses ~46K/67K inputs for one epoch | [pdf](pdf/2508.03613.pdf) |
| `wang2025kimina` | Kimina-Prover Preview: Towards Large Formal Reasoning Models with Reinforcement Learning | arXiv technical report · 2504.11354 | O.3 — 72B trained by RL from Qwen2.5-72B after a ~20K-example SFT cold start; 1.5B/7B distillates trained 3 epochs; says Lean 4 is under-represented in pretraining | [pdf](pdf/2504.11354.pdf) |

---

## Tier D — reference implementations

**Not dependencies.** node1 carries `tokenizers`, `pytest` and `rich`, with `constraints.txt` pinning
torch as a tripwire; nothing here is installed or imported. These are artifacts to *validate
against*, pinned the way `PINNED_REPL_COMMIT` and `PINNED_MATHLIB_REV` are, because an unpinned
reference implementation is not a reference. Pins resolved 2026-08-01 with `git ls-remote <url> HEAD`.

| repo | pin | what it validates | stage |
|---|---|---|---|
| `kuleshov-group/mdlm` | `c112c526d193` | the `1/t` NELBO and the SUBS parameterisation — §6 flags SUBS re-verification over the augmented `[vocab;pointer]` space as an open must-check | S10 |
| `kuleshov-group/remdm` | `f830d659fb98` | the remasking backward process (`wang2025remdm`) | S10 |
| `kuleshov-group/bd3lms` | `1c3e8f43d88d` | block diffusion, the R6/R8 scale-up path (`arriola2025blockdiffusion`) | scale-up |
| `ML-GSAI/LLaDA` | `9182493720ed` | confidence-ordered unmasking and R10's `<pad>` behaviour (`nie2025llada`) | S10 |
| `NVlabs/Fast-dLLM` | `a9b81e4caa24` | parallel decoding and KV caching (`wu2025fastdllm`) | S10 |
| `HKUNLP/DiffuLLaMA` | `c17e897f6476` | R11's adaptation cost (`gong2025diffullama`) | R11 |
| `idiap/sigma-gpt` | `46c4a865b52c` | the optional any-order AR arm (`pannatier2024sigmagpt`) | S17 |
| `cmu-l3/ntp-toolkit` | `64c9047dc53b` | prior art for GAP-M2-001's env-name extraction; LeanHammer's pipeline behind §9's 43.0% bar | S7 |
| `lean-dojo/LeanDojo` | `7a9f600b250a` | the `novel_premises` split construction §7.3 cites | S6 (built) |
| `wclsn/Alchemy` | `f4ab11ba45cb` | mathlib symbolic mutation at 6M scale (`wu2025alchemy`) — the P5 alternative to INT, and the machinery `near-miss` inverts | S7 (read) / P5 |
| `hanwenzhu/premise-selection` | `d25e7b41f0af` | the Lean-side client of `zhu2025premise`'s LeanPremise selector — the entry point to the dense tier if S7's `discriminability_gap` says the lexical one is too easy. Note the split: this is the tactic, the retriever is served (`hanwenzhu/lean-premise-server`) and its weights are a HuggingFace checkpoint, so adopting it means standing up a service, not reading a file | S7 (contingency) |
| `leanprover/Pantograph` | `d704b851542b` | `aniva2024pantograph`'s implementation — the machine-facing alternative to the pinned REPL, and the only tool that offers before/after goal states per tactic, which is GAP-M7-003's missing payload. **Read, not adopted**: swapping the substrate re-measures every M1 figure | J.1 (read) |
| `augustepoiroux/LeanInteract` | `976edd7d38a9` | a Python interface to the Lean 4 REPL with incremental and parallel elaboration (`Elab.async`) — the closest thing to a drop-in comparison for `scmd/lean/repl.py` + `pool.py`. No paper; pinned so the claim can be checked rather than repeated | J.1 (read) |
| `eth-sri/constrained-diffusion` | `268235989f7b` | `muendler2025constraineddiffusion`'s implementation — CFG-constrained decoding for diffusion LLMs by reduction to additive infilling. The reference for whether the additive-infilling test is affordable at SCMD's step budget | J.2 (read) |
| `egraphs-good/egg` | `2f31b28e3f9d` | `willsey2020egg`'s library. Rust, so adopting it is a dependency decision rather than an import; pinned to make the e-class-analysis API checkable when candidate C4 is priced | J.3 (read) |
| `omelkonian/agda2train` | `8deda12752cb` | the extractor behind `kogkalidis2024quill`'s dataset — Agda-side, so the value is the *schema* it emits (what a structure-first, name-free export of a dependently-typed library contains), not the code | J.3 (read) |

---


## Coverage by claim

| whitepaper claim / section | primary support | bounds or complicates it |
|---|---|---|
| **§7.1 substrate fork (GAP-M2-008)** — rigidity is foundational; minted globals are the precedented move | `carneiro2019leantt` (rigidity), `clune2024duper` + `wang2023legoprover` (per-use instantiation of *named* facts). The minting itself is precedented in-toolchain by `Lean.Meta.mkAuxLemma`, not by any paper here | `qian2025leanauto`, `blanchette2013enctypes` — monomorphisation and universe lifting are the field's own moves and are its *preferred* ones; each fails a constraint SCMD has and they do not |
| **C1** — combinatorial tasks favour diffusion | `ye2025beyond`, `sun2023difusco` | `du2026a3`, `xue2025anyorder` (MDM *is* any-order AR under a decoder-only architecture); Countdown-4 margin 0.9 pts |
| **C2** — data regime favours diffusion | `prabhudesai2025diffusion`, `muennighoff2023scaling`, `hoffmann2022chinchilla` | fitted on natural language, not Lean; validation-loss crossover ≠ pass@1 |
| ICML page-1 figure — largest model pretrainable on the public Lean code (tokens-per-parameter rule) | `hoffmann2022chinchilla`, `besiroglu2024chinchilla` (~20 tokens/param, single epoch); `muennighoff2023scaling` (~4 epochs ≈ fresh; `R_N*` 5.3, `R_D*` 15.4); `ni2025quokka` (diffusion joint optimum at fixed unique data) | every rule fitted on natural language or general code, none on Lean; `bi2024deepseekllm` — the ratio moves with data quality; `hu2024minicpm` — 192 tokens/param under WSD; `sardana2024beyond`, `gadre2024overtraining` — practice trains far smaller than the data supports |
| **C3** — localised repair | `wang2026diffusionproof`, `shao2026constrained`, `kapur2024syntaxtrees`, `zhang2026reflective`, `wang2025remdm` | `first2023baldur` — AR provers do repair; **`yu2026revise` — *preservation bias*: an MDM reproduces its own errors unless post-trained to revise** |
| §5.1 permutation invariance | `zaheer2017deepsets`, `lee2019settransformer` (mechanism); **`chen2024premiseorder`** (motivation — a >30% swing from premise order alone) | no cross-premise composition at encode time; the >30% is prompted NL reasoning, not Lean |
| §5.3 pointer head | `vinyals2015pointer`, `sun2023difusco`, `see2017pointergen`, `merity2017pointersentinel` | parallel pointer emission untested; all four precedents are AR, one pointer per step |
| §6 diffusion formulation | `sahoo2024mdlm`, `leang2026pythagoras`, `nie2025llada`, `wu2025fastdllm` | `arriola2025blockdiffusion` (gradient variance); `<pad>` early termination |
| §7.1 distractors | `karpukhin2020dpr`, `robertson2009bm25`, `meng2009relevance` (lexical filtering over formal statements); `mirzadeh2025gsmsymbolic` (one plausible irrelevant clause costs up to 65%); `chen2024premiseorder` (shuffling `BASE`) | lexical BM25 may be too easy — `mikula2024magnushammer` is the dense alternative, and strengthening the tier moves toward R2; **`qu2021rocketqa` — BM25-mined hard negatives are disproportionately unlabelled *positives*, which lands on §9's `premise_precision`** |
| §7.1 `near-miss` (the novel tier) | none in the retrieval literature; **`wu2025alchemy`** is the mutation machinery at mathlib scale, `xin2024deepseekprover` the verification discipline | Alchemy's filter is the **inverse** (it keeps provable mutants), which is exactly why the three-sided check exists; a bounded battery gives a one-sided answer |
| §7.3 splits | `yang2023leandojo` | `novel_premises` split not adopted |
| §9 evaluation | `chen2021codex`, `zhu2025premise`, `zhong2026parallelism`, `xue2025anyorder` | 43.0% is an upper bound; pass@32 needs n > k; **`leang2026pythagoras` — a matched AR-vs-diffusion arm in Lean at 4B: 86.1% / 74.6% context-matched / 63.2% diffusion** |
| §9 any-order AR arm (optional) | `pannatier2024sigmagpt` | a third arm, not parameter-matched, and unbudgeted in §11 |
| §10 R6 long-proof tail | `arriola2025blockdiffusion` | `kim2025flexmdm` — variable length by insertion, without cross-block AR dependence |
| §10 R9 pointer/vocab competition | `see2017pointergen`, `merity2017pointersentinel` | the *gate* has precedent; parallel emission under a `1/t` objective does not |
| §10 R11 AR→diffusion adaptation | `wu2025fastdllmv2`, `gong2025diffullama` | neither does premise conditioning; the compositional threat is undemonstrated |
| §11 P5 synthetic data | `wu2021int`, `wu2025alchemy` | INT's domain is narrow; Alchemy's is mathlib's own (110k→6M) but costly — **neither exercises distractor discrimination, because both make `BASE` sufficient by construction** |
| §2.2 / §2.3 budgets | `chowdhery2022palm`, `hoffmann2022chinchilla` | MFU excludes rematerialization |

**The P4/P5 build surface (Tier G, 2026-08-03).**

| whitepaper claim / section | primary support | bounds or complicates it |
|---|---|---|
| **§5.1 independent premise encoding** | `izacard2021fid` — FiD is the architecture this copies; `wang2025blockattention` — block-diagonal encoding costs 16.2 pts *imposed*, but recovers to 70.0 vs 71.3 once trained for, in 500–1,000 steps (SCMD trains from scratch, i.e. the good condition) | `wang2025pine` — training-free parallel encoding with shared positions scores 56.5/61.7 vs 73.4/66.7 at 8B. **And FiD prepends the query to every passage; SCMD does not** — invariance and independent encoding are separable, and §5.1 conflates them |
| **§5.2 positional encoding** | `ke2021tupe` — untying position from the token embedding is +1.51 GLUE on a *bidirectional, fixed-length* model, and TUPE-R at 300k steps beats BERT-R at 1M; `kazemnejad2023nope` ranks T5 relative bias first | `haviv2022nopos` — learned absolute is the worst option at **125M** (22.04 vs ALiBi 19.94), and the gap closes to 0.54 by 1.3B, i.e. the penalty is largest exactly at SCMD's scale. **NoPE is closed, not open**: "bidirectional models fail to converge when position information is absent" |
| **§5.2 the MLP** | `shazeer2020glu` — GELU 1.983 vs GEGLU 1.942 param- and FLOP-matched on a 12+12 encoder-decoder under a *denoising* objective, against inter-run std 0.005; `narang2021modifications` reproduces it; `liu2024mobilellm` 42.6→43.9 at 125M | `zhao2026stilltransfer` — GeGLU falls inside the noise band at 1.2B on downstream metrics, so the effect may be scale- or metric-bound |
| **§5.3 pointer/vocab logit competition (R9)** | `stollenwerk2026oec` — at 16M–221M, tied *and* untied, the copied z-loss default 1e-4 sits 1000× below its measured optimum of 1e-1 | `rybakov2024stability` — logit soft-capping buys nothing (11.24 vs 11.19). Parallel pointer emission under a `1/t` objective still has no precedent; searched three times |
| **§5.4 cost and attention shape** | `dejong2023fido` — layer-sparse cross-attention; at SCMD's shape cross-attention is ~29% of forward FLOPs and the decoder ~95% of sampling | `ainslie2023gqa` — GQA/MQA solve an **autoregressive KV-cache bandwidth** bottleneck; SCMD's 384 parallel queries make its decoder compute-bound, so the saving does not transfer |
| **§6 loss weighting** | `shi2025reweighted` — FID 6.84 (ELBO/MD4, i.e. SCMD's objective) → 2.96 ("simple") at 204M, fixed architecture/data/steps; under `α_t = 1−t` the simple weight makes the CE weight exactly 1; `austin2021d3pm` attributes the mechanism to gradient noise varying less with `t` | Non-monotonic reweightings are *worse* than the ELBO (11.14) — this is not "any reweighting helps". The `1/t` weight is the **likelihood** objective and R4 grades **pass@1** |
| **§6 time sampling** | `kingma2021vdm` — the low-discrepancy sampler in one line; `jia2025stablemdm` — stratified `t` with `k = ⌈√n⌉`, benefit largest at small batch | MDLM's own App. D.3 already does this and SCMD's spec draws `t` i.i.d. — SCMD samples `t` worse than its own base paper |
| **§6 decoding order** | `kim2025tokenordering` — at 6M params, top-probability-*margin* 89.49% vs top-probability 18.51% (SCMD's choice) vs 6.88% vanilla, beating a 42M correctly-ordered AR at 87.18% | `olausson2026twotemperatures` — confidence ordering maximises pass@1 while flattening pass@k, so it is pessimal for C3's repair rounds. The margin is ill-posed across the joint `[vocab ; pointer]` softmax, so **R9 blocks R5** |
| **§6 masking granularity** | — | `chao2025mdmprime` — the only granularity measurement runs the *opposite* way (sub-token masking, OWT PPL 21.52 → 15.36, past matched AR at 17.54). `p_tac = 0.5` has no support anywhere |
| **§8.1 peak learning rate** | `li2025steplaw` — `η = 1.79·N^−0.713·D^0.307` over 3,700 models puts SCMD at 1.4e-3–5.8e-3 (pilot) and 6.2e-4–2.6e-3 (main) | `wen2025optimizers` names "AdamW w/ lr 6e-4" — SCMD's exact pilot LR — as its under-tuned baseline. SCMD's pilot/main *ratio* is right (2.0 vs 2.24); the level is 2–10× low. Untested defence: the `1/t` weight changes gradient scale |
| **§8.1 schedule** | `bergsma2025d2z` — Linear-D2Z > Cosine-D2Z > WSD > cosine-10× > InvSqrt > Constant, margin *growing* as batch size falls | SCMD's cosine → 3e-5 is the dominated "10×" rung, at ~100× smaller supervised-token count than the study's |
| **§8.1 regularisation under 100× repetition** | `xue2023repeat` — T5 encoder-decoder, MLM, 2²⁷ tokens × 2⁸ epochs: dropout is −0.9 with plentiful data and **+1.2 under repetition** (61.7→62.9), optimum 0.2–0.3; `kim2026infinitecompute` — optimal wd 0.8–3.2 | `wang2025adamwwd`, `lingle2024mutransfer` — `torch.optim.AdamW` applies `η·λ·s_t`, so wd **decays with the cosine** and breaks LR transfer; `yang2022mutransfer` Table 1 — regularisation HPs are **not** μTransferable, so what the pilot settles cannot be carried to the main run |
| **§9 / R4 the matched comparison** | `xu2026dataconstrained` — at 257M, wd 0.1 gives dLLM 3.60 vs AR 3.88, and tuned weight decay gives **AR 3.42 vs dLLM 3.48**: the verdict inverts on the one hyperparameter SCMD holds equal; `zhang2025redllm` — parameter-matching and compute-matching also invert | `ni2025superdata` — the crossover arrives *later* for smaller models and later on generative than multiple-choice benchmarks, so one checkpoint samples a curve that changes sign; `wang2026blockwise` (4M–134M from scratch, 8 seeds) reports "frequent optimization failures" → ≥3 seeds/arm |
| **§9 statistical power of the gate** | `miller2024errorbars` — detecting a 5-point pass@1 gap at 80% power needs ~500–1,000 verified targets; resampling K=1→10 cuts MDE 13.2%→7.5% | `card2020power` — McNemar's power lives in the **discordant** cell, and two arms sharing corpus, tokenizer and encoder agree nearly everywhere. R4 states a threshold and no eval-set size; an underpowered *pass* exaggerates via Type-M |
| **§2.3 / §11 epoch budget** | `ni2025quokka` — the data-constrained fit, whose grid contains SCMD's point, puts the optimum near **62M params / 297 epochs** for ~31.6M unique tokens, i.e. 100 epochs is ~3× too *few* | The authors' own caveat: "The fitted contours tend to overshoot epochs and underestimate model size", pushing the true optimum toward fewer epochs and a larger model |
| **§10 R8 stability instruments** | `wortsman2023proxies` — max attention logit ≥1e4 preceded divergence in every case, measured 2.4M–300M; `takase2025spike` — scale the embedding by √d_model | SCMD's spec has no embedding scale at all, which is condition (2) of takase's two stability conditions |
| **§10 loss → downstream** | — | `lourie2025unreliable` — predictable scaling in only 39% of 46 tasks; `zhao2026stilltransfer` — two variants sat within 2–3% of baseline loss while dropping 6–16 downstream points; `feng2025theoreticalmdm` — sequence-level correctness needs steps *linear* in length, and SCMD runs 32–64 at `Ly = 384` |

**The P17 surface (Tier K, 2026-09-16)** — rows are P17 levers (`../doc/p16-literature.md` §5), not whitepaper sections.

| P17 lever / measurement | primary support | bounds or complicates it |
|---|---|---|
| `pad_weight` sweep (never 0) | `yeo2026dllmvsr` — pad excluded from the loss: WER 17.8% at oracle length, 275.0% at model-chosen length; `xie2025dreamcoder` — pad loss too heavy in SFT | `byrd2019importance` — a class weight's effect fades once the data are separated, and SCMD fits `<pad>` by epoch 1; `balles2018dissecting` — AdamW's per-coordinate normalisation absorbs part of any class rescale |
| `eos_terminator` + `G1_eos_cut` / `G2_eos_void` | `liu2026voidpadding` — one `[EOS]` then `[VOID]*`, cut at the leftmost `[EOS]`; `kim2025rainbowpadding` | `liu2026voidpadding` Table 5 — the cut alone is −0.13 on a model not trained with a single terminator |
| D4 — is the step pinned at stability? | `cohen2022adaptive` (`38/η`), `cohen2021eos`, `yao2020pyhessian` (power iteration) | `cohen2022adaptive` Fig. 6 and `cohen2021eos` §2 — at small batch the sharpness sits below the threshold for noise reasons; `kalra2024warmup` — read it after warmup |
| D2/D3 — noise scale, GSNR, LR headroom | `li2024surge`, `malladi2022adamsde`, `liu2020gsnr`, `balles2018dissecting`, `mccandlish2018noisescale` | `li2024surge` treats Adam as sign descent; `B_noise` grows through training, so one checkpoint prices one phase |
| WSD + `cooldown_beta2` | `wen2024rivervalley`, `dremov2025cooldown`, `hu2024minicpm`, `hagele2024cooldown` | all single-pass; under ~100 epochs a decay can cash in memorisation as readily as progress |
| `muon_hybrid` | `wang2025muontail` (tail classes, V/O + FFN), `kunstner2024heavytail`, `liu2025muon` | `marek2025smallbatch` — optimisers converge at small batch; no Muon study under repetition found |
| `sam_rho` / `sam_adaptive` | `foret2021sam`, `kwon2021asam`, `bahri2022samlm` (gains grow as data shrink) | `bahri2022samlm`'s "limited data" is fine-tuning, not repeated pretraining; 2× step cost at SCMD's implementation |

## Provenance

- Tiers A and B fetched 2026-07-29 from `arxiv.org/pdf/<id>`; all 28 returned HTTP 200 with MIME
  `application/pdf`.
- Tier C fetched **2026-08-01** the same way; all 10 returned HTTP 200 with MIME `application/pdf`,
  and each PDF's title page was checked against the expected title before a note was written.
- Tier E fetched **2026-08-01, second pass**, the same way. Five of the six are arXiv; all five
  returned HTTP 200 with MIME `application/pdf` and had their title page checked with
  `pdftotext -f 1 -l 1`, which also settled two attributions a search result got wrong (Alchemy's
  first author is **Shaonan Wu**, not the corresponding author Shuai Lu; GSM-Symbolic has six
  authors, not the four the abstract page renders first). `meng2009relevance` is a Journal of
  Applied Logic article with no preprint; its quotes come from the public Cambridge author copy
  named in its note.
- Tier F added **2026-08-02** at the S7b substrate fork. Three of its five have arXiv PDFs;
  `clune2024duper` and `carneiro2019leantt` do not, and each note carries a direct download URL, a
  `curl` line, and chapter/section/page provenance for every quote.
- Tier G was fetched **2026-08-03** in three passes the same day (81, then 64, then 54), every PDF
  title-page checked with `pdftotext -f 1 -l 1` before its note was written. Two of its entries have
  no arXiv preprint: `huang2020tfixup` (ICML 2020 / PMLR v119) and `wang2021posbert` (ICLR 2021 —
  every OpenReview endpoint, including both API hosts, now answers HTTP 403 to scripted clients;
  the note carries the Wayback Machine `Range`-resume command that recovers the same file). Both
  notes name their public copy and were quote-checked against it by hand.
- **One archived PDF is deliberately not the arXiv copy.** `pdf/2310.17680.pdf` (`singh2023codefusion`)
  is the ACL Anthology version, because the arXiv version is **withdrawn**. The bib entry carries a
  `note` field saying so and the note carries the explanation. It is filed under the arXiv id
  anyway, so that `test_every_archived_pdf_is_claimed_by_a_bib_entry` can key it like every other
  entry — the id identifies the paper, not the byte stream.
- Quotes in `notes/` were extracted with `pdftotext` from these exact files, so they are
  reproducible: `pdftotext -q pdf/<id>.pdf - | grep -n '<phrase>'`.
- **Reproducibility is now enforced, not asserted.** `tests/unit/test_refs_quotes.py` re-extracts
  every archived PDF and requires each block quote in the matching note to appear in it. It was
  written on 2026-08-02 after an audit found that `blanchette2013enctypes` quoted three passages
  none of which occur in the archived PDF — a defect `test_refs_library.py`'s fifteen green tests
  could not see, because they check key sets and file existence and never open a PDF. The audit
  also found smaller unmarked drift in five older notes (`chen2024premiseorder`, `du2026a3`,
  `sahoo2024mdlm`, `zhang2026reflective`, `zhu2025premise`), all repaired the same day.
- `pdftotext` output collapses some math and ligatures; quotes are lightly repaired for readability
  (e.g. `RD∗` → `R_D*`) and any inserted words are marked with `[brackets]`.
- The four post-cutoff IDs (`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`, plus
  `2601.13228`) are **real and verified** — no need to re-litigate them in a future session. Tier C
  adds three more in the same class: `2606.01026`, `2606.16700` and `2509.01025`, all fetched and
  title-checked on 2026-08-01. Do not re-litigate these either.
- **A web summary is not a source, and Tier C produced a fresh example.** The search result for
  `2606.16700` listed an author the PDF's title page does not carry. The archived title page won.
- Tier D pins were resolved on 2026-08-01 with `git ls-remote https://github.com/<repo> HEAD`.
  They are pins, not vendored code — nothing under `references/` is installed or imported.
- **Tier I, 2026-08-17.** 46 entries in five lanes. All 42 arXiv IDs were fetched from
  `arxiv.org/pdf/<id>` and returned HTTP 200 with MIME `application/pdf`; each title page was read
  with `pdftotext -q -f 1 -l 1` and checked against the expected title **before** its note was
  written, which is the step that catches a misattributed id. One candidate id (`2503.16469`, a
  guess at a "quantized graph representation learning" survey) returned HTTP 404 and was dropped
  rather than approximated — `wang2024gqt` and `luo2024nodeids` cover that lane instead. The four
  NO_PDF entries were fetched from the public copies their notes name (JMLR, NeurIPS proceedings,
  and Schulz's own paper index at eprover.org, where the fingerprint-indexing file is
  `schulz_fp-index.pdf` and not the `Schulz2012-*` pattern its sibling follows) and hand-checked
  once with the same fragment extractor the test uses. Two author-order notes: the NeurIPS
  proceedings copy of `shiv2019treepe` prints Quirk's column first while the paper's author order is
  Shiv then Quirk, and `crouse2019subgraphpooling`/`besta2018compression`/`alon2020bottleneck` are
  keyed to their arXiv submission year rather than their publication year, per the file's convention.
- **Tier J, 2026-08-17.** 34 entries in three lanes, added the same day as Tier I and by the same
  procedure: fetch from `arxiv.org/pdf/<id>`, require HTTP 200 and `application/pdf`, then read the
  title page with `pdftotext -q -f 1 -l 1` and check it against the expected title **before** the
  note is written. **Two candidates were dropped rather than approximated** — `2511.20782`
  (*Optimism in Equality Saturation*) verified fine but is about SSA and cyclic program analysis,
  too thin a relevance to keep; and a NO_PDF row for GHC's typed-hole-fits paper was cut because
  `guo2019hoogleplus` already establishes the type-directed lane with an archived PDF. The single
  NO_PDF entry, `schneider2025slottedegraphs`, was fetched from the authors' copy at `steuwer.info`
  and hand-checked with the same fragment extractor the test uses. Two author-order notes: the
  Pantograph title page prints Chuyue Sun's column first while the paper's first author is **Leni
  Aniva** (the `{aniva,…}` email block is the tell), and the *Minimalist Proof Language* first author
  is **Qiyuan Xu**. Keys follow the file's arXiv-submission-year convention, so
  `sanchezstern2019proverbot` (MAPL 2020), `guo2019hoogleplus` (POPL 2020) and
  `wang2020generatetheorems` (2002.07019 → 2020) are keyed to the submission, not the venue.
- **Tier K, 2026-09-16.** 19 entries for P17. All 19 are arXiv and were fetched from
  `arxiv.org/pdf/<id>` (HTTP 200, `application/pdf`); each title was checked twice — against the
  `citation_title` meta tag of `arxiv.org/abs/<id>` and against the PDF's own title page via
  `pdftotext` — before its note was written, and author lists were taken from the abs page's
  `citation_author` tags. Every block quote was checked with the same normaliser
  `tests/unit/test_refs_quotes.py` uses before the test was run. Two keys were chosen from the first
  author because the P17 brief named them by paper: `liu2026voidpadding` (Chunyu Liu) and
  `yeo2026dllmvsr` (Jeong Hun Yeo). The other seventeen keep the keys the P17 brief assigned, which
  follow the **venue** year where one exists (`balles2018dissecting`, `byrd2019importance`,
  `foret2021sam`, `bahri2022samlm`, `yao2020pyhessian`) rather than the arXiv-submission year
  Tier J used — the file has never had a single convention. The *(summary)* figures
  `doc/p16-literature.md` carries for VoidPadding and DLLM-VSR were re-derived from the archived PDFs
  and hold, with the one Table 5 reading corrected in the Tier K preamble.

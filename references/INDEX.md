# SCMD reference library — index

50 references supporting `../whitepaper.md`. Every arXiv ID was verified to resolve to the stated
paper — Tiers A and B on 2026-07-29, Tiers C and E on 2026-08-01, Tier F on 2026-08-02 — and every
number the whitepaper reuses was checked against the archived PDF (not against an abstract or a
search snippet).

- **Notes** — `notes/<key>.md`: what it substantiates, verbatim quotes for cited numbers, caveats.
- **PDFs** — `pdf/<arxiv-id>.pdf`. **46 of 50.** The four with no archived PDF have no arXiv
  preprint to archive, and each names and quotes its public copy in its own note:
  `robertson2009bm25` (paywalled Now Publishers monograph), `meng2009relevance` (Journal of Applied
  Logic 7(1)), `clune2024duper` (LIPIcs open access) and `carneiro2019leantt` (CMU thesis, GitHub
  release). This list is `NO_PDF` in `tests/unit/test_refs_library.py`; the two must agree.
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

---

## Coverage by claim

| whitepaper claim / section | primary support | bounds or complicates it |
|---|---|---|
| **§7.1 substrate fork (GAP-M2-008)** — rigidity is foundational; minted globals are the precedented move | `carneiro2019leantt` (rigidity), `clune2024duper` + `wang2023legoprover` (per-use instantiation of *named* facts). The minting itself is precedented in-toolchain by `Lean.Meta.mkAuxLemma`, not by any paper here | `qian2025leanauto`, `blanchette2013enctypes` — monomorphisation and universe lifting are the field's own moves and are its *preferred* ones; each fails a constraint SCMD has and they do not |
| **C1** — combinatorial tasks favour diffusion | `ye2025beyond`, `sun2023difusco` | `du2026a3`, `xue2025anyorder` (MDM *is* any-order AR under a decoder-only architecture); Countdown-4 margin 0.9 pts |
| **C2** — data regime favours diffusion | `prabhudesai2025diffusion`, `muennighoff2023scaling`, `hoffmann2022chinchilla` | fitted on natural language, not Lean; validation-loss crossover ≠ pass@1 |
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

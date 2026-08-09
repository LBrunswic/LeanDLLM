# Open problems and whether anything published or public solves them

One row per open problem in `../WORK_REVIEW.md`, `../reports/gaps/*.json` and `../whitepaper.md` §10.
Written 2026-08-01 against `86ec885` (S0…S6 green, S7 in flight); **second pass the same day**, which
added Tier E and changed two answers; **third pass the same day against `4204f04`** (the v1.2
redesign: near-miss withdrawn, `paraphrase`-as-gold, hypothesis-style substrate, randomised names —
and `scmd/lean/hypo.py` built and green), which re-pointed the rows the redesign had moved and
surveyed the two modules S7b is writing.

**Read this before searching for a library.** Four of the project's open problems have *no* external
solution, and the reason in every case is that the work is already done or already in the repo. That
finding is the point of this file: it is cheap to re-derive badly and expensive to re-derive twice.

The scientific surface is the opposite — seven of the eleven risks in §10 carried no citation at all,
and R9 claimed its own mitigation had no precedent when it has nine years of it. Tier C in
`INDEX.md` closes most of that.

**What the second pass changed, in one paragraph.** The first pass looked at the *gap ledger*; this
one looked at what S7 and S8 are actually writing, and the near-miss tier turned out to be the row
that was wrong. §7.1 says the tier *"has no precedent in that literature"* — true of the retrieval
literature it was written against, and false of the neural-theorem-proving one, where
`wu2025alchemy` mutates mathlib statements into 6M new theorems with `rw` and `apply`. Its filter is
the **exact inverse** of `nearmiss.py`'s (it keeps the mutants that stay provable), which makes it
the best available evidence that the "silently correct" hazard is common rather than hypothetical.
`xin2024deepseekprover` then supplies two checks worth adopting outright. Neither changes a
committed number; both change what S7 should measure before it commits one.

**What the third pass changed, in one paragraph.** The file's own rule — *search what is being
written, not only what is in the ledger* — applied to the redesign that landed between the second
pass and this one. Four rows below were written against constructions v1.2 withdrew or superseded
and are updated **in place with their disposition**, not deleted: the near-miss "no precedent" row
(the tier is withdrawn; §7.1 as amended now reads Alchemy the right way round, as `paraphrase`'s
*direct* precedent), the DeepSeek-Prover row (hypothesis rejection retained and pre-registered;
`refuted_frac` withdrawn with the tier it certified), the `Lp` encoder-cost row (the measured
figure is Lp = 128 / 8,320 tokens / 3.83×, not the ~2× it argued from Lp = 64), and GAP-M2-001
(the fix stopped being a fourth TSV column and became `scmd/lean/hypo.py`, built and green). Two
rows are added for the S7b build surface itself — `hypo.py`, built, with what its gates do *not*
cover; and `paraphrase.py`, unwritten, with the two searches that returned nothing recorded so they
are not run again.

---

## Where an external solution does NOT exist

| problem | what it is | why nothing external applies |
|---|---|---|
| **GAP-M2-001** | 9,328 of 110,181 cited premises have no declaration record, so 34,978 of 196,929 blocks (17.8%) are dropped for want of a type string. Corpus is 160,654, not §3.2's 182,250. | **Fixed in-repo at S7b, and the fix outgrew the shape this row first named.** The first pass said "a fourth TSV column" joining `DumpEnvNames.lean` to `DumpModuleDecls.lean`'s `ppExpr`; what shipped is `scmd/lean/hypo.py` (`8890d99`) — a `#check`-shaped REPL pass over every cited premise, which is the shape `E-equation-lemmas-are-lazy` demanded (a passive environment walk cannot see a lazily-materialised lemma; `#check` forces it), with a five-rung pretty-printer ladder and every rendering **defeq-verified** by `noncomputable example : β := @name` rather than merely printed. It rendered 9,263 of the 9,328 = **0.9930** with a type Lean confirmed. `cmu-l3/ntp-toolkit` and `lean-dojo/LeanDojo` (Tier D) remain prior art for the approach and remain unusable — M1's contract is stdlib-only against the REPL pinned at `0cc6026`. **The join landed too** (`27d5534`): `build_examples` consults the bank wherever S2's records carry no `pp_type`, S2 keeping precedence, and 34,836 of the 34,978 dropped blocks = **0.99594** have every missing dep in the bank (informational; the authoritative count is the rebuild's `shard.n_examples`). Of the first pass's "real decisions", both resolved the way it flagged: `premise.under_lp_frac` is measured on the real population (the 0.90 gate clears at `Lp = 128`, ms16k), and the `_from_source` mangling concern is honoured *and pinned* — a bank type routes through `render_premise(style=HYP)`, never `SOURCE`, with `tests/unit/test_data_build_join.py` asserting the road not taken really does mangle. **What remains is the corpus rebuild** (`make shards`, node1), blocked behind the `Lp` fork §5.2 owns at S9. |
| **GAP-M4-001** | `dep_occurrences` matched premises by text, so it also matched non-term identifiers — `\| one =>` became `\| Submonoid.one =>` and Lean answered `Invalid alternative name`. Was `tok.repl_clean_canonical_frac` 196/200. | **Implemented at S7b (`03442e7`), where the first pass said it would be — in-repo, no library.** The filter lives where the matching lives (`scmd/tok/align.py`), three signals in ascending authority: LEXICAL position (an atom after `\|` reaching `=>` is an alternative label; the name half of `name := value` is a named argument — both counted, never rewritten), `used_constants` wired where labels are built (a case label is never in it, a constructor in a match pattern always is — the first pass's "usable weak signal", now a signal in use), and a `term_spans` parameter that exists *ahead of* the pass that will fill it. Re-measured live: **197/200**, and the recovered failure is exactly the gap's named defect. **Not closed, and the fourth pass (2026-08-03) changed what "closes it" means — this row's last sentence was wrong.** Under `[S15]`'s fired stop clause the three residuals were re-derived against a live REPL and the env table, and **the offsets pass closes ONE of them.** (1) The tactic keyword is the gap's own class and needs no offsets pass at all: `induction` is already in `NON_IDENTIFIER_TOKENS`, `resolve_deps` already skips those tokens, and `dep_occurrences` simply never asks — one membership test, and exactly **1 of 602 occurrences** on the gold fixture is affected. (2) `CategoryTheory.Sigma.desc` is **not** "a resolved full name the declaration's own scope will not parse back" — it is a MISRESOLUTION, and an M1 one: two constants end in `Sigma.desc`, and probes `E-resolution-is-relative-to-the-import-closure` / `E-import-mathlib-offers-a-nearer-namespace-match` show the same source selecting different ones under the target's own closure and under `import Mathlib`. A `TermInfo` node exists for it, so the offsets filter keeps it and the rewrite still breaks. (3) is **not** stage-1 conservatism — `admissibility()` returns `(True, ())` on both texts and the verdict records `decided_at='stage2'`; the offender is a `TermInfo` `ident` whose range covers one character *inside* a longer identifier, which `ident_atoms`'s macro guard admits because a one-character slice does lex as one atom. So the remaining work is three separate changes in two modules, and the offsets pass is the smallest of them — worse, it would be fed from the very nodes defect (3) is in, so the maximality rule must land before or with it. Full derivation and the probes: `references/lean/notes/syntax-and-parsing.md`. |
| **`Lp` 32 → 128 encoder cost** | S7b re-derived `Lp` for the hypothesis rendering: the 0.90 coverage gate clears first at **Lp = 128** (0.9184 renderable-and-fitting at ms16k, 0.9600 citation-weighted), so encoder length is 2,176 → **8,320** tokens/example — **3.83×**, superseding both §5.4's table and this row's own first-pass arithmetic (~2× at Lp = 64 / 4,224). The type alone clears at 112; the substrate costs 2.28× per slot against SOURCE. | **Still nothing to import — the structural argument survives the numbers that outgrew it.** The skeleton encodes premises block-diagonally: `prem.reshape(B * K, Lp)` folds K into the batch dimension, so premise self-attention is `K·Lp²` and never `(K·Lp)²`. At d=768 the quadratic term is ~1.3% of encoder FLOPs at Lp=32, ~2.7% at 64, ~5.3% at 128 — same derivation, still not the cost driver; the 3.83× is the *linear* term and no architecture removes it, only the §5.2 fork (accept 8,320 / cut `K_MAX` / move the gate — S9's entry criterion, deliberately not taken at S7b). `lee2019settransformer`'s ISAB is the fallback §5.1 names, but it addresses *expressivity* (no cross-premise composition), not cost. **The correctness issue the first pass surfaced got worse, not better:** the skeleton passes no key-padding mask, and at Lp = 128 against a mean rendering of 77.9 tokens the padding fraction rises further, so `xp.mean(1)` — the pointer key §5.3 rests on — is diluted by pad embeddings on most of every slot. That is GAP-M3-001, and it is fixed by writing S9 correctly. |
| **BM25 as a library (S7)** | `retrieval-hard` needs a BM25 index and a `k1`/`b` sweep over ~100k documents. | **`rank_bm25` and `bm25s` would both be worse.** The in-repo BM25 splits `gather()` from `score_all()` specifically so a 50-cell grid is 25 re-weightings of one gather; `rank_bm25` has no such split. Two non-default choices are justified against measurements a library would never have made: the idf clamp is worth 4 terms of 198,322, and the document is `name : type` rather than prose. `mikula2024magnushammer` is a *different* tier — dense retrieval — and is documented as an option for later, not a replacement. **What the second pass found is not a library but a corroboration, and it arrived after the measurement rather than before it:** `meng2009relevance` (MePo, in Sledgehammer since 2009) scores a formal statement by `m/n` — matched symbols over *total* symbols, i.e. `b = 1` — and carries **no term-frequency saturation term at all**. GAP-M2-002 reports exactly that shape from the real premise universe: `b`'s argmin sits at the 1 boundary, and mean-rank-of-true-deps improves monotonically as `k1` rises, so the shipped `k1 = 20` effectively disables saturation. Two independent routes to the same instrument, seventeen years apart, and §7.1's stated reason (a repeated symbol is a repeated occurrence of the same object) is why. **Say "corroboration", not "prediction" — the sweep ran first**, and the distinction is WR-11's. MePo does *not* settle GAP-M2-002's open half (which end of the ranking distractors should be tuned for): its pass-mark selects the head, but it selects premises to *help* a prover, which is this tier's inverse. |

Record-level problems are tracked in `../WORK_REVIEW.md`, not here. The first pass named **WR-27**
and the eight MINOR findings around it; the 2026-08-01 `wr/*` waves closed them, and WR-31 — the
last one, its ledger half transiting S7b's measure-tier artifact gate — closed 2026-08-02 on
`bde7564`'s four-tier S5 re-emission. Standing: **44 findings · 44 closed · 0 open**. No
literature bears on any of those.

---

## Where an external solution DOES exist

| problem | risk / claim | what answers it | disposition |
|---|---|---|---|
| R4's baseline may be architecturally confounded | **R4**, §9 | `xue2025anyorder` | AR models are decoder-only and MDMs encoder-only, so a paradigm comparison that changes both is unfair. SCMD holds architecture fixed — `ScmdConfig.causal` is the only structural difference, with `assert scmd.n_params() == ar.n_params()` — specified at S9 (plan), not yet code: `scmd/model/` is empty. **§9 should say so;** the control predates the paper. |
| A matched AR-vs-diffusion result in Lean already exists and is unrecorded | **R4** | `leang2026pythagoras` — *already archived* | Three bars, not two: AR at 8,192 ctx **86.1%**, AR re-trained at the matched 4,096 ctx **74.6%**, diffusion **63.2%** (pass@32, MiniF2F-Test, same corpus and harness, 4B throughout). The paper's prose quotes the 23-point gap against the *unrestricted* arm; **its own context-matched control puts the gap at 11.4 points**, and it attributes the residual to backbone maturity — the Qwen initialisation was pretrained under the AR objective. Neither factor transfers to SCMD: a 384-token decoder, and no pretrained backbone. See `DISCREPANCIES.md` item 10. |
| C3 assumes revision is free | **C3**, §6 | `yu2026revise`, `wang2025remdm`, `zhang2026reflective` | ReMDM supplies a principled remasking process; but `yu2026revise` reports **preservation bias** — an MDM reproduces its own incorrect tokens unless post-trained to revise — and both it and `zhang2026reflective` reach that via "lightweight post-training". C3's "no second *model*" survives; "no second *training stage*" does not, on this evidence. **Measure preservation bias at S10** rather than inferring it from a flat repair curve at S15. |
| R9 claims no precedent for its own mitigation | **R9**, §5.3 | `see2017pointergen`, `merity2017pointersentinel` | R9's action is *"ablate a separate pointer-vs-vocab gate"*. `p_gen` (a learned scalar soft switch mixing two separately-normalised distributions) and the sentinel (an extra key inside the pointer softmax) are both that gate. The sentinel is the cheaper fit: one extra column in `ptr_k`, no change to the `V + K_max` output dimension the shard schema freezes. **Narrow R9, don't delete it** — parallel emission under a `1/t`-weighted masked objective is still without precedent. |
| R6's excluded long-proof tail | **R6**, §5.2 | `kim2025flexmdm` | Variable length by token insertion, without `arriola2025blockdiffusion`'s cross-block AR dependence. **Contingency only** — the measured tail is 0.5814% / 0.6901% **[m]** against R6's "<1%", so `Ly = 384` stands for the pilot. It changes the objective, not just the sampler, so adopting it is an S9/S10 decision. |
| R11's adaptation threat is under-sourced | **R11** | `gong2025diffullama` | The general AR→diffusion result (127M–7B, <200B tokens), where R11 currently cites only the block-diffusion special case. Neither does premise conditioning, so R11 stays a strategic risk rather than a demonstrated one. |
| §9's baseline is the weaker of two available tests | **R4**, §9 | `pannatier2024sigmagpt` | The cheapest any-order AR arm: shuffle during training, add an output positional encoding, everything else unchanged. **Costs a third arm** — not parameter-matched (one extra embedding table) and unbudgeted in §11. |
| §7.1's lexical tier may be too easy | §7.1, `DISCREPANCIES` risk (e) | `mikula2024magnushammer` | Contrastive SELECT→RERANK premise retrieval, 433K premises. Documented as an option, **not an S7 change** — it needs a trained model, which is outside M2's contract. Note strengthening the tier moves toward R2's opposite failure. |
| S10 must reproduce MDLM exactly | §6 | Tier D `kuleshov-group/mdlm` | §6 flags SUBS re-verification over the augmented `[vocab;pointer]` space as an open must-check. The reference implementation is pinned at `c112c526d193` — to check against, not to import. |

### Added by the second pass, 2026-08-01 — the S7/S8 build surface

| problem | risk / claim | what answers it | disposition |
|---|---|---|---|
| The `near-miss` tier claims no precedent | §7.1, S7 — **tier WITHDRAWN at v1.2** | `wu2025alchemy` | **Precedent exists for the machinery and it was the inverse of ours — and v1.2 resolved the inversion by switching sides.** Alchemy mutates each mathlib statement with an *invocable* theorem — `rw [h]` for an `=`/`↔`, `apply` for a `→` — and keeps what stays provable, 110k → 6M (ICLR 2025). `nearmiss.py` kept only what a bounded battery **cannot** close; §7.1 as amended calls that *"inverted relative to its own precedent, which should have been the warning"*, and the near-miss tier is withdrawn. The disposition this row used to carry — amend §7.1's "no precedent" — is **overtaken**: §7.1 now cites Alchemy as the `paraphrase` transformation's *direct* precedent (same operation, same acceptance test, no longer inverted) and as the sharpest argument for the withdrawal. What survives of the original reading: Alchemy's 6M is a supply argument for *operators*, not for coverage — §7.1's supply clause is explicit that it does not license assuming certified coverage of *cited* premises is sufficient. Still nothing to import: the operator families do not overlap. |
| Side 2's answer is one-sided, and a mutated hypothesis set is never checked for consistency | §7.1 — **one check retained, one withdrawn at v1.2** | `xin2024deepseekprover` | **The two checks this row proposed met opposite fates, and the split is the redesign in miniature.** (1) *Hypothesis rejection* — `theorem <binders> : False := by <battery>` — is **retained and pre-registered** (`nearmiss_inconsistent_max = 0`): no operator now weakens a binder, but a paraphrase with an inconsistent binder set is still a degenerate fact in a slot, and it is the one guard that would catch a future operator reintroducing the failure. (2) *Prove the negation* / **`refuted_frac` is withdrawn with the tier it served**: it turned "the battery did not close it" into a certificate for a statement asserted to be FALSE, and under v1.2 no slot is false — there is nothing left for the certificate to certify. For the record: the S7 bank ran three-sided; the fourth side was pre-registered before any code for it existed and was never measured. |
| `retrieval-hard` distractors may be usable premises | §7.1, §9, **R2** | `qu2021rocketqa` | **The known failure mode of the exact construction §7.1 uses.** RocketQA hand-checked BM25 top-ranked non-labelled passages and found *"70% of them are actually positives"*. SCMD draws distractors from the non-*dependencies* of this target, which is not the same as "unusable for this target" — mathlib carries several routes to one fact, and the lexical top-k is where they live. **Sufficiency is untouched** (`gold_deps ⊆ BASE` cannot be falsified by adding a usable premise), so nothing in the corpus becomes unsound; what it lands on is **§9's `premise_precision`**, measured against the gold dep set, and therefore on R2's *"near-100% premise precision with low pass@1"* reading. RocketQA needed a trained cross-encoder to denoise; SCMD has the REPL, and `nearmiss.py`'s battery already pooled. **Measure the rate on a sample, do not filter** — removing retrievable alternatives makes the tier easier in the one direction §7.1 already fears. **It also bears on GAP-M2-002's open half.** That gap asks which end of the ranking the tier should be tuned for — recall@10 peaks at `k1 = 3.0` while mean rank keeps improving, and `retrieval-hard` draws from the head. The head is *also* where false negatives concentrate, by the same mechanism that puts true deps there. So "tune for the head" and "the head is where usable-but-uncited siblings live" are the same measurement seen twice, and the false-negative rate should be sampled **per `k1` setting** rather than once, or S16's re-decision against verified pass@1 will be reading a confound. |
| §5.1's invariance is argued from mechanism only | §5.1, §7.1, S17 | `chen2024premiseorder` | **The motivation, measured: *"permuting the premise order can cause a performance drop of over 30%"*** (ICML 2024), on a task where order carries no information — and the effect is *magnified* by distracting rules, which is §7.1's regime. SCMD has no such failure mode by construction, and S9 measures it (`< 1e-12` fp64, bf16 joint-argmax agreement 1.0000) rather than assuming it. Two consequences: §5.1's expressivity cost (`DISCREPANCIES` risk (c)) is now payable against a named benefit; and the S17 BASE-shuffled ablation should run **on both arms**, where SCMD's ≥99.5% is near-tautological and the AR arm's number is the informative one. |
| §7.1's central assertion carries no citation | §7.1, **R2** | `mirzadeh2025gsmsymbolic` | §7.1 calls distractor sampling *"the single largest risk to the validity of the result"* on intuition alone. GSM-NoOp measures the intuition: one *"seemingly relevant but ultimately inconsequential"* clause costs **up to 65%** across state-of-the-art models. Use it for §7.1's premise and as R2's missing scale — if pass@1 barely moves from the `random` to the `retrieval-hard` curriculum, the tier is not doing its job. **Do not use it as a bar**: SCMD trains *on* the perturbed distribution, so a good score under distractors is in-distribution by construction and is not evidence of what GSM-NoOp withholds credit for. R1's deps-removed collapse and the `novel_premises` split remain the load-bearing ablations. |
| P5's synthetic generator is domain-narrow | §11 | `wu2025alchemy` | §11 already flags that *"INT's domain is algebraic equalities and inequalities, so the distribution is narrow relative to mathlib"*. Alchemy's seeds **are** mathlib, and it is CPU-only, so it answers that objection directly. It does **not** answer the second one, which is the same for both: an Alchemy mutant arrives with a proof, so `BASE` is sufficient by construction and the tier that teaches distractor discrimination is still not exercised. **v1.2 made that closing clause load-bearing for `paraphrase`, in the inverse direction:** "arrives with a proof" is exactly what a paraphrased slot needs and does not automatically have — the equivalence certificate proves the *pair*, not that the **gold proof still elaborates against the paraphrased slot**, and §7.1's label-validity clause (`paraphrase.label_valid_frac`: equivalence preserves provability, not the proof term; the failing pair is repaired through its certificate or withheld) is the machinery that restores per-instance what Alchemy gets by construction. The clause that disqualified Alchemy as a distractor generator is the requirement the paraphrase tier must gate. Its own limitations are worth reading first — two operators only, and *"the cost of synthesizing remains huge"*. **P5 stays gated on P3.** |

### Added by the third pass, 2026-08-01 — the S7b modules themselves

The redesign's build surface, surveyed module by module as the standing rule requires. Both rows
are in-repo answers; the external searches they occasioned returned nothing and are recorded in the
next section.

| module | state, and what its evidence covers | what is NOT yet covered, so nobody reads green too widely |
|---|---|---|
| **`scmd/lean/hypo.py`** | **Built and green** (`8890d99`): every cited premise rendered as a binder type over a five-rung pretty-printer ladder, each rung **defeq-verified** by `noncomputable example : β := @name` — 0.992639 standalone over 110,181, `hyp_unparseable` 0, joint 50/50 at K=64. Nothing external applies for the same reason as GAP-M2-001 above: the pass is REPL-shaped against the pinned `0cc6026`, and Tier D's extractors are prior art, not dependencies. | **Two scope limits, both stated in the plan's contract and neither gated yet.** The joint gate elaborates the *assembled signature* — K binder types parsing and elaborating together — which is **signature-elaboration, not per-slot defeq**; per-slot defeq is the standalone gate's property, and nothing re-checks it inside the K-slot assembly. And the joint check runs with **neutral `scmd_p{i}` names**, so the randomised-name interaction (collision, shadowing — `references/lean/notes/binder-names.md`) is ungated until the randomiser's own checks land. A green `hyp.joint_frac` says nothing about either. |
| **`scmd/data/paraphrase.py`** | **Unwritten — and the pre-registration window was used rather than merely held open** (WR-11): the whole acceptance is committed ahead of any code that computes it — `wr/gates-reconciliation`'s six-clause block at the `5ad2628` merge, extended at `ef795aa` with the review's clauses, both verified against `ls scmd/data/paraphrase.py`: no such file. The four review clauses, as committed: (1) the certified supply is the **2,253** REPL-proved pairs — the 5,814 symmetric-relation `arg_swap` survivors are *candidates*, side 3's verdict being precisely that the battery could not prove them, and enter only through their own certificate pass (stated in the block's comments; an undecided pair is NOT a paraphrase); (2) **citation-weighted certificate coverage bounds `p`** — report-only, and deliberately no `p` key exists until it is measured (R14); (3) the **closing-tactic and emitted-operator splits** are report-only rows — battery-closable by construction and `arg_swap`-dominated is a selection bias with a type-level signature, GAP-M2-003 one layer down; (4) **label validity** — `paraphrase_label_valid_frac = 1.0` **gated over emitted examples** (repair-or-withhold makes the emitted rate 1.0 by construction, so the informative number, the PRE-repair rate, is its own report-only key), sharing GAP-M2-008's harness. The randomiser's legality rules are unit tests per the plan's contract — `references/lean/notes/binder-names.md` pins the Lean facts they enforce. | **Searched, nothing external:** no published treatment of paraphrase-as-gold augmentation and the equivalence-shortcut it can leak, and no precedent for premises-as-hypothesis-binders as a task format — both recorded below so they are not searched twice. The nearest misses are named there; none supplies a gate, an estimator, or a number. |

---

## Solved next door — `~/LeanAI`, not a library and not in-repo

A third category, added 2026-08-09. The rows above are "nothing external exists, the work is
in-repo". This one is "the work exists in an ADJACENT project of the maintainer's, already measured,
and must not be rebuilt here".

| problem | where it is solved | what transfers |
|---|---|---|
| **Reading maths out of an archived PDF.** `pdftotext` recovers ZERO Greek from **44 of this repo's 250 PDFs** despite 23k–191k characters of text, and flattens `10^1.956` to `101.956` in `prabhudesai2025diffusion` — the exact ambiguity behind the 13-orders-of-magnitude error `CLAUDE.md` warns about. `references/OPEN.md` **R-9**. | **`~/LeanAI/math-landscape/pdf_latex.py`** — a pluggable pixel-transcription pass with a `(file hash, span, backend)` cache and a `--probe` that reports what is usable *here*. | Four findings, all measured there and all applying unchanged: (1) **every text-layer reader inherits the corruption identically** — `-layout`/`-raw`/`-nodiag` are byte-identical and **`marker` without `--force_ocr` reproduces the damage verbatim**, so "use a better parser" is wrong unless the parser reads pixels; (2) `olmocr` (~7B VLM, ~14.8 GB VRAM) measures **12/12 ground-truth formulas against pdftotext's 1/12**, and `--probe` reports it READY on `hyperlolipop`; (3) transcription is expensive, so it is cached and keyed on the file's content hash, because a re-issued PDF must invalidate; (4) **never silently substitute** — a missing backend returns an honest `available=False`, since *"a degraded extraction that PRESENTS as a clean one is the failure mode this whole file exists to remove"*. That last one is this KB's own doctrine, reached independently. |

**What this does NOT license.** Nothing here is a dependency: `~/LeanAI` is outside this repo and is
not vendored, imported or pinned — the same rule Tier D states for reference implementations. Using
it means reading it and reproducing the pattern under `tools/measure/`, with the GPU dependency
declared and the fallback honest.

---

## Searched, and nothing exists — recorded so it is not searched again

| problem | what was looked for | outcome |
|---|---|---|
| **R9 — pointer/vocab logit competition under a `1/t` masked objective** | a copy/pointer mechanism inside a diffusion or non-autoregressive language model | **Nothing.** The 2026 diffusion-plus-retrieval work is retrieval *conditioning* (queries built from partially denoised states) and generative document retrieval, not a pointer distribution mixed into the token softmax. `see2017pointergen` and `merity2017pointersentinel` remain the precedent for the **gate**, and all of it is autoregressive: one pointer per step. **R9's narrowed claim stands as written** — parallel pointer emission under a `1/t`-weighted masked objective is without precedent, and the S9 init band (`pointer mass ∈ [0.5,2.0]×K/(V+K)`) is the project's own instrument. |
| **GAP-M2-001, GAP-M4-001** | re-checked this pass | Unchanged from the first pass — both are in-repo work, and no library has appeared. See the rows above. *(Third pass: GAP-M2-001's in-repo work has since been done — `hypo.py` — which closes the search, not just the row.)* |
| **`paraphrase`-as-gold under an equivalence certificate** (third pass, 2026-08-01) | training-data augmentation that *replaces* a gold input with a certified-equivalent restatement, and any treatment of the shortcut it can leak — a model learning the certificate's closing move (the `eq_comm`/`simp` bridge) rather than recognising the statement through its type | **Nothing.** The nearest hits are the wrong object three ways: autoformalization paraphrase-robustness work paraphrases the *informal* statement to measure output stability, not to replace a training slot; Alchemy (`wu2025alchemy`) rewrites with *licensed* theorems and keeps provability, not certified equivalence to a cited premise; and general NL paraphrase augmentation has no verifier and so no certificate to leak. §7.1's closing-tactic split is therefore the project's own instrument with no external prior — which is exactly why it is pre-registered rather than borrowed. |
| **premises-as-hypothesis-binders as a task format** (third pass, 2026-08-01) | any generation task that presents the premise set as *binders of the target theorem* (`theorem τ (p₁ : β₁) … : goal`) rather than as retrieved context | **Nothing.** Proof-state conditioning (`yang2023leandojo`, `xin2024deepseekprover`) conditions on the tactic state's local context — Lean's own object, not a manufactured premise list — and premise-conditioned AR (`xin2025realprover`) passes premises as prompt text under their real names. Nobody else renders a premise *set* into one declaration's binder telescope, which is why the substrate's failure surface (rigid universes, shadowing, instance visibility) had to be probed here rather than read anywhere: `references/lean/notes/hypothesis-style.md` and `notes/binder-names.md` are the only treatment we know of. |

---

## Standing rules this file exists to enforce

- **Nothing in Tier D is a dependency.** node1 carries `tokenizers`, `pytest` and `rich`;
  `constraints.txt` pins torch as a tripwire so a transitive upgrade fails loudly. A pinned repo is
  something to read and diff against, and that is all.
- **"No external solution" is a finding, not an absence of one.** Each of the four rows above cites
  the in-repo code that already does the work. If a future session disagrees, the thing to do is
  read that code and say why it is wrong — not to add a package.
- **A paper that bounds a claim belongs here as much as one that supports it.** `yu2026revise` and
  `xue2025anyorder` are uncomfortable references. They are in the library for the same reason
  `du2026a3` and `first2023baldur` already are.
- **Search what is being *written*, not only what is in the ledger.** The first pass surveyed the gap
  ledger and §10 and found four in-repo answers. The second surveyed the two modules S7 had open and
  found the row that was wrong. A gap ledger records what is already understood to be missing; the
  code being written is where an unexamined assumption still is.
- **A precedent whose acceptance test is the inverse of yours is still a precedent — and usually a
  better one.** `wu2025alchemy` keeps exactly the mutants `nearmiss.py` throws away. That makes it
  the strongest available evidence for the check rather than a competing method, and it is the sort
  of hit a search for "near-miss distractors" will never return.

---

## The S7b substrate fork (GAP-M2-008) — surveyed 2026-08-02, after the fork clause fired

**The problem has an external answer, but it is not the field's own preference — it is the field's
fallback, which SCMD's deployment constraint promotes to first choice.** That distinction is the
whole row; the first edition of this paragraph flattened it into "twenty years of hammer literature
answers it one way", and it does not.

The rigidity is foundational — Carneiro (`carneiro2019leantt`, Ch. 6 §6.1, p. 33):
*"(There are no universe binding operations, so all variables are free.)"*

**What the literature actually prefers is monomorphisation, everywhere it appears.** Duper
(`clune2024duper` §4.3) calls it *"Duper's preferred method of addressing universe polymorphism"*;
lean-auto (`qian2025leanauto`) is a monomorphisation pipeline end to end; Blanchette et al.
(`blanchette2013enctypes` §5.6) call heuristic monomorphisation *"simple and effective"* and note
it *"considerably simplifies the generated formulae, leading to very efficient encodings"*. Per-use
instantiation of a still-polymorphic named fact is what each of them falls back to when
monomorphisation cannot be applied — Duper's §4.3 exists precisely because *"the procedure
described in Section 5 cannot be applied to all problems"*.

**SCMD cannot take the default, and the reason is stated in the same literature.** Heuristic
monomorphisation is *"generally incomplete"* and its *"nonmodular nature makes it unsuitable for
some applications that need to export an entire polymorphic theory independently of any
conjecture"* (`blanchette2013enctypes` §6) — which is SCMD's deployment setting exactly: the
premises are presented before any proof exists, so the instantiations a proof will need cannot be
known when the slots are built. The other move, universe **lifting/erasure**, is implemented by
lean-auto as a *sound* translation (`GLift`, Thm 5, Appendix E) — the paper does **not** condition
it on a kernel re-check, and in fact ships a mode that marks a problem solved with only a warning
that *"Lean-auto trusts the ATPs' output"*. It is unavailable to SCMD for SCMD's own reason:
SCMD's substrate **is** the final kernel check, so a lifted premise is never re-related to the real
one, and it is not the statement the model was shown. That inference is this project's, not
lean-auto's, and it is labelled as such in `notes/qian2025leanauto.md`.

So: the field's default fails SCMD's constraint, and what remains is the field's fallback.
Duper §4.3's worked example is SCMD's failure verbatim, working: one premise needed at `Type 1` and
`Type 2` in one goal, handled *because it stays a global constant* with level metavariables per
use. **This corroborates the minted-globals candidate** (each slot a fresh private
universe-polymorphic declaration with a witness proof), which the 2026-08-02 probe pass then
confirmed at probe scale (`references/lean/notes/minted-globals.md`; registry 46).

**Precedent for the *minting* itself is in-toolchain, not in any paper here.**
`Lean.Meta.mkAuxLemma` (pinned v4.31.0, `src/lean/Lean/Meta/Tactic/AuxLemma.lean:43`) mints private
universe-polymorphic `thmDecl`s mid-elaboration. Duper's universe-polymorphic Skolems are **not** a
second instance: they are internal clause symbols carried through saturation and discharged during
reconstruction, and Duper's contract is to return a term checkable in *the environment it was
given*. Citing them as minting precedent over-reads the paper — see the warning at the head of
`notes/clune2024duper.md`. ML-side precedent: LEGO-Prover (`wang2023legoprover`) is the one system
**found** that reifies conditioning premises into the checked artifact — as named file-scope
lemmas, never binders.

**Searched, and nothing exists** (recorded so neither is repeated):

| problem | what was looked for | outcome |
|---|---|---|
| A universe-sound premise-binding substrate in any ITP-ML system (2026-08-02) | any system verifying generated proofs against a manufactured premise representation that is NOT the real global environment | **Nothing.** Every premise-conditioned system checked (ReProver/LeanDojo, LeanHammer, REAL-Prover, DeepSeek-Prover, miniCTX, Pantograph pipelines) verifies in the real environment; the premise list is prompt conditioning only. Nearest miss: LEGO-Prover copies retrieved lemmas into the checked file — with their own full proofs, real names, and Isabelle's generalise-at-the-lemma-boundary semantics, so the universe question never arises there. |
| Cost of adding K≈64 small declarations per verification (2026-08-02) | any published figure or thread on `Environment.addDecl` throughput for many small declarations | **Nothing quantitative.** Measured locally instead: K=59 minted prelude 0.919 s vs binder telescope 0.903 s, one warm REPL command (`tools/measure/minted_cost.py` [m]). |

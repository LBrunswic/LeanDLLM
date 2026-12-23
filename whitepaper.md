# SCMD — Set-Conditioned Masked Diffusion for Lean

**A from-scratch, Lean-in/Lean-out diffusion prover over a guaranteed-sufficient premise set**

Version 1.2 (in progress) · 2026-08-01 · target hardware: `node1` · Lean 4.31.0 / mathlib4 `v4.31.0` (`fabf563a`)

Every quantity in this document marked **[m]** was measured on this repository's actual corpus or on
`node1` itself. Nothing marked **[m]** is an estimate. Derived quantities are marked **[d]** and their
derivation is shown.

Every **external** claim has been checked against the primary source, archived under `references/`
(Appendix C). Citation keys like `prabhudesai2025diffusion` resolve in `references/scmd.bib` and
`references/notes/`. v1.1 changes were citation and framing corrections only — no `[m]` figure was
altered; `references/DISCREPANCIES.md` records what changed and why, and
`references/whitepaper.v1.0.orig.md` / `references/whitepaper.v1.1.orig.md` preserve v1.0 and v1.1.

v1.2 is a **design revision**, amended in stage by stage with the measurement that forces each
change rather than in one rewrite: the distractor redesign (§7.1 — every slot true, `paraphrase` in
place of the gold, randomised slot names), the hypothesis-style substrate (§3, §7.1), and the `Lp`
re-derivations (§5.2). The rule for figures is unchanged — nothing marked **[m]** is ever edited; a
superseded figure stays in place under a marker naming the stage that re-measures it.

---

## 1. Thesis

Train a model that only ever sees Lean and only ever emits Lean. The input is

- `TARGET` — one Lean statement to be proved,
- `BASE` — a list of Lean statements that may be used freely,

with the standing guarantee that **`BASE` is sufficient**: a proof of `TARGET` exists using only `BASE`
plus a fixed ambient theory. The output is a Lean proof. Training examples are manufactured from the
library: take a theorem, put its statement in `TARGET`, put its extracted dependencies in `BASE`, and
pad `BASE` with distractor statements.

Three claims justify building this rather than fine-tuning an existing prover.

**C1 — the task is combinatorial, and combinatorial tasks are where diffusion wins.** With `BASE` given
and sufficient, proof search stops being open-world recall and becomes *selection and arrangement over a
finite presented set*. This is the regime where discrete diffusion decisively beats autoregression: a
6M-parameter diffusion model beat a 303M from-scratch GPT-2 and a pretrained 13B LLaMA on Countdown and
Sudoku (Ye et al., ICLR 2025 — `ye2025beyond`). The parameter counts in this paper are small on purpose.
*Margin, stated honestly:* on Sudoku the gap is decisive (100 vs 20.7 AR / 32.9 for 13B LLaMA); on
Countdown-4 it is 52.0 vs 51.1 over the 13B model — under one point. The claim is that modelling
approach can outweigh scale on these tasks, not that it dominates uniformly. Note also that MGDM's
margin owes partly to its subgoal-imbalance reweighting, which SCMD does not adopt.

**C2 — the data regime favours from-scratch diffusion.** mathlib4 is 31.6M tokens **[m]**. Masked
diffusion treats up to ~100 epochs of repeated data as near-fresh (fitted R_D\* ≈ 513, measured 512.85)
— Prabhudesai et al., NeurIPS 2025 (`prabhudesai2025diffusion`). Autoregression's horizon is far
shorter, though the literature gives two figures and they must be kept apart: Muennighoff et al.
(NeurIPS 2023, `muennighoff2023scaling`) — the paper that introduced R_D\* — find repetition beyond
~4 epochs yields diminishing returns and fit **R_D\* ≈ 15.4**, while Prabhudesai et al.'s own
independent AR re-fit gives **R_D\* ≈ 31.9**. On identical hardware and identical corpus that asymmetry
supports a larger diffusion model than AR model — but *how much* larger depends on which AR figure you
take: **~6.7×** against R_D\* = 15.4, and only **~3.2×** against R_D\* = 31.9 (§2.3). The 6.7× headline
is the most favourable reading, not the conservative one; 3.2× is the figure to plan against.

**C3 — masked diffusion makes *localised* proof repair native rather than bolted on.** The Lean kernel
returns an error *with a position*. A masked-diffusion decoder can re-mask exactly that span and
re-denoise it with full bidirectional context, using the same network and no second model. An AR
decoder cannot repair a token without regenerating everything after it. The stronger claim — that only
diffusion can repair at all — would be false: Baldur (First et al., ESEC/FSE 2023, `first2023baldur`)
repairs whole Isabelle proofs with an *autoregressive* model conditioned on the error message, gaining
+8.7% of theorems. The defensible claim is about locality and cost: Baldur and Diffusion-Proof each
need a **separately trained repair model**, and SCMD does not, because verifier-guided local repair is
what the forward process already is.

### 1.1 Relation to prior work

Two June 2026 preprints already put diffusion LLMs on Lean, and both claim to be first.
Diffusion-Proof (arXiv 2606.19315, `wang2026diffusionproof`) fine-tunes Fast-dLLM-V2-7B into a
`dLLM-Prover-7B` plus a separate `dLLM-Corrector-7B`. *Pythagoras-Prover* (arXiv 2606.12594,
`leang2026pythagoras`) is in fact an **autoregressive-first family** — 4B and 32B AR provers — whose
`Pythagoras-Prover-Diffusion-4B` is a block-diffusion **prototype** included for a controlled
comparison across decoding paradigms; its tactic-granular masking is what SCMD adopts in §6.
**Neither trains from scratch, and neither conditions on a premise set** — Diffusion-Proof's input is
just the NL+FL statement (verified: the word "premise" does not occur anywhere in that paper outside
its bibliography). Its base model, Fast-dLLM-V2-7B (`wu2025fastdllmv2`), is itself a *pretrained AR
model adapted* to block diffusion with ~1B tokens of fine-tuning, so it carries an AR prior. The
premise-conditioned framing exists only in autoregressive/retrieval form (ReProver
`yang2023leandojo`, REAL-Prover `xin2025realprover`, LeanHammer `zhu2025premise`). SCMD is the
intersection nobody occupies: from-scratch, set-conditioned, non-autoregressive.

Pythagoras-Prover also supplies an argument for the from-scratch choice that its own authors make
explicitly: the residual advantage they measure for AR over their diffusion arm is attributed to
*backbone maturity* — "the Qwen backbone has been pretrained and post-trained far more extensively
under the AR objective than under any diffusion objective, so the AR initialisation we fine-tune from
is itself a stronger prior for Lean". A from-scratch design has no such asymmetry to overcome.

One prior-art number sets the bar and must be stated up front. LeanHammer, *given the ground-truth
premises* (i.e. 100% retrieval recall — exactly our sufficiency assumption), proves **43.0%** of
theorems. Sufficiency does not make the problem easy; roughly 57% of the difficulty is the assembly
step. That is precisely the difficulty SCMD is aimed at, and 43.0% is the number to beat — with the
two qualifications in §9: it is an *upper bound* reported by that paper, not a system's realised
score, and its premise sets are built kernel-level rather than source-level.

---

## 2. Training environment

### 2.1 `node1`, measured

| | |
|---|---|
| CPU | Intel i9-14900K, 24 cores / 32 threads **[m]** |
| RAM | 94 GB **[m]** |
| GPU | 1× RTX 4090, 24 GB (25.25 GB reported), driver 595.71.05, sm_89 **[m]** |
| Storage | 3.0 TB free on `/`, 48 TB on `/data` **[m]** |
| Software | torch 2.10.0+cu128, tokenizers 0.22.2, transformers 5.3.0 **[m]** |
| BF16 matmul | 151.0 TFLOPS @ 4096², **161.4 TFLOPS** @ 8192² **[m]** |

The card is at spec (161 of a nominal 165 TFLOPS), so it is neither thermally nor power crippled.

### 2.2 Achievable training MFU

Generic bidirectional (MDM-style) transformer, fused AdamW, bf16 autocast, no checkpointing **[m]**:

| params | seq | batch | tok/s | MFU | peak VRAM |
|---|---|---|---|---|---|
| 42M | 1024 | 16 | 265k | 33% | 8.5 GB |
| 111M | 1024 | 16 | 122k | 47% | 12.5 GB |
| 337M | 1024 | 8 | 45.0k | 59% | 14.7 GB |
| 732M | 1024 | 4 | 21.2k | 60% | 17.1 GB |
| 113M | 4096 | 4 | 93.7k | 56% | 12.5 GB |
| 340M | 4096 | 2 | 34.6k | 65% | 14.8 GB |

MFU is model FLOPs utilisation in the sense of Chowdhery et al. (`chowdhery2022palm`): observed
throughput over theoretical peak, counting forward+backward only and *not* rematerialisation. PaLM's
own reference point is 46.2%.

Two consequences. MFU *rises* with size (small models are launch- and bandwidth-bound), so there is no
efficiency penalty for the 150M tier. And long context is cheap at this scale: 111M → 113M at seq 4096
costs only **−23%** throughput.

**On Pythagoras-Prover's 8192→4096 context wall — we should not assume we escape it.** An earlier draft
argued that wall "belonged to a 4B model". Its source does not support that reading
(`leang2026pythagoras`): the stated cause is that the *diffusion objective* destabilises as target
length grows, producing sustained high gradient norms well past warm-up, and the authors control for
size by re-training the **same 4B autoregressive** model at 4096, where it also shows a large
performance drop. So the wall is attributed to the diffusion regime and to length, not to parameter
count. SCMD's decoder is short (`Ly = 384`, §5.2), which is a genuine reason to expect stability — but
that is an argument from *sequence length*, not from model size, and it becomes load-bearing again on
the block-diffusion scale-up path (§6, R6). Tracked as **R8** in §10.

### 2.3 The three ceilings

- **VRAM — ~~not binding~~ BINDING at `Lp = 80` (v1.2, refuted at P4).** The generic figure below is
  unaltered and still true of what it measures: 732M fits in 17.1 GB with plain 16 B/param AdamW
  **[m]**, extrapolated cap ≈ 1.0B plain, ≈ 1.8B with 8-bit Adam, ≈ 2.5B adding activation
  checkpointing. What made it *irrelevant at our tier* was `Lp = 32`. At the `Lp = 80` this project
  ships, pilot-40M peaks at **21.946 GB** of node1's 25.281 GB at micro-batch 32 **[m]**, and
  main-150M does not fit at micro-batch 16 at all — it was measured at **8** (§5.4). Two things
  follow and neither is a tuning detail: the micro-batch is now the knob (§8.1, GAP-M5-006), and
  §9's two R4 arms cannot co-reside on one card, so the paired comparison runs sequentially. A
  ceiling stated as "irrelevant at our tier" is a claim about a geometry, not about a model size.
- **Compute — not binding.** ~8.2e18 FLOP/day at the measured 95 TFLOPS **[d]**; Chinchilla-optimal
  N ≈ 1.4B for a month of wall-clock, ≈ 800M after a 3× masked-diffusion overhead.
- **Unique data — binding.** 31.6M tokens **[m]**. At diffusion's ~100-epoch repetition tolerance the
  usable budget is 3.16B token-presentations → Chinchilla-matched **N ≈ 158M** **[d]**. The same
  arithmetic for AR at Muennighoff et al.'s R_D\* ≈ 15 gives N ≈ 24M; at Prabhudesai et al.'s AR re-fit
  of R_D\* ≈ 32 it gives N ≈ 50M. The 158M/24M ratio is the source of the ~6.7× in §1 C2; against 50M
  it is ~3.2×. **Both are reported here because the choice of AR figure changes the headline.**

"Chinchilla-optimal" means the ~20-tokens-per-parameter compute-optimal ratio of Hoffmann et al.
(`hoffmann2022chinchilla`). Two honest caveats on this arithmetic: that ratio was fitted on **unique,
single-epoch** data for **autoregressive** decoders, and it is being applied here to repeated
token-presentations of a masked-diffusion encoder–decoder. Neither Hoffmann et al. nor
`prabhudesai2025diffusion` licenses that composition; the 3× masked-diffusion overhead is a
correction for it, not a derivation. Read N ≈ 158M as a design anchor, not a computed optimum.

**The 150M tier is where all three ceilings agree.** §7 shows distractor resampling relaxes even the
data ceiling.

---

## 3. Task definition

Fix an **ambient theory** `A`: the Lean 4.31.0 core, the structural tactics (`intro`, `exact`, `refine`,
`rcases`, `constructor`, `calc`, `induction`, …), and a *declared, frozen* automation set
(`rfl`, `omega`, `ring`, `norm_num`, `positivity`, `decide`, `linarith`). `A` is part of the model's
implicit knowledge and never appears in `BASE`.

An instance is `(TARGET τ, BASE B = ⟨β₁ … β_K⟩)` where each `βᵢ` is a full Lean statement
`name : type`. A solution is Lean proof source `π` such that

```
theorem τ := π      -- typechecks in environment A ∪ B
```

with every library reference in `π` drawn from `B ∪ A`. The **sufficiency guarantee** is that at least
one such `π` exists — by construction, since `B` contains the dependencies of a known reference proof.
Sufficiency asserts *existence*, not uniqueness.

**Substrate (v1.2, 2026-08-01) — the instance is posed hypothesis-style.** What is actually
elaborated is

```
theorem τ (p₁ : β₁) … (p_K : β_K) : goal := π      -- typechecks in environment A (import Mathlib)
```

with `BASE` presented as binders carrying **randomised** Lean-conventional names (§7.1) and `π`
referring to premises through those binder names. The v1.1 rendering above — `B` as ambient
constants — is superseded: it is not sound under §7.1's `paraphrase` transformation, because the
premise the verifier saw would not be the one the model was shown. Two consequences are measured
and carried rather than hoped away (§7.1): admissibility is **still a checker's job**, since a
hypothesis-style proof can ignore every binder and cite the global constant with only an
unused-variable warning **[m]**; and a binder cannot be universe-polymorphic, so a target whose
gold proof uses one premise at two universes cannot be posed in this substrate at all
(GAP-M2-008 — measured 2026-08-02: the fork clause fired; §7.1).

### 3.1 Which dependencies? The one decision that defines the task

Two inequivalent notions:

- **(a) Source-level premises** — the identifiers written in the proof text. Measured: mean **7.8**,
  p50 4, p75 10, p90 19, p95 26, p99 48, max 207 **[m]**.
- **(b) Kernel-level closure** — every constant in the elaborated proof term
  (`Expr.getUsedConstants` over `ConstantInfo.value?`). A large superset: `simp` and `omega` bake in
  dozens to hundreds of lemmas.

**SCMD uses (a).** The model emits *source*, so `BASE` must be exactly what makes that source writable.
Definition (b) would fill `BASE` with hundreds of constants the human proof never names.

This exposes a real defect that must be handled rather than hidden: **11.2% of mathlib proofs have zero
source-level dependencies** **[m]** — `by simp`, `by omega`, `by aesop` discharge them from the *global*
simp set, not from `BASE`. For those, `BASE` is not load-bearing and the sufficiency framing is vacuous.
Three mitigations, in order of value:

1. **Canonicalisation pass.** For every proof containing a global-simp-set call, attempt
   `simp only [d₁ … dₙ]` with the dependencies made explicit, and accept the rewrite iff the REPL
   confirms it still closes the goal. This converts automation-carried proofs into `BASE`-carried ones
   and raises the dependency count where it matters. **Measured at S3 over the whole corpus —
   10,846 whole-proof canonicalisable calls, 2,744 files, 13.9 min at 16 workers, 0 failures: yield
   0.8649 (9,381 REPL-confirmed), zero-dependency 0.2918 → 0.0480, mean `|deps|` 1.1161 → 3.2978,
   23,663 premises made explicit** **[m]**. Both directions were pre-registered in
   `config/gates.toml` before the pass ran, and both hold. A 120-proof sample run first agreed on
   both directions at a higher rate (yield 0.9333 **[m]**), and the 6.8-point gap is **not
   explained**: re-weighting the sample's per-tactic yields to the corpus tactic mix moves it 0.2
   points the wrong way, because `simp`'s corpus yield (0.8658) is within 0.001 of the corpus overall.
   The gap is entirely *within* `simp` — 105/112 against 9,122/10,536 — a z = −2.19 draw, recorded as
   open in `config/gates.toml` rather than given a mechanism its own numbers refute. The corpus
   figure is the reported one. The denominator is `simp`, `simp_all`,
   `aesop` and `exact?` — the automation with a `?` form that reports what it used; `omega`, `decide`
   and `ring` have none, and for those mitigation 2 is the only honest answer.
2. **Declare `A` explicitly** and report all results as "provable from `B ∪ A`". Honest, and it is
   exactly how a hammer is specified.
3. **Bucket, don't discard.** Keep zero-dependency proofs as an `automation-only` bucket (they teach the
   model when to *stop* reading `BASE` and just call a tactic), but exclude them from the headline
   premise-utilisation metrics.

**Measured at S3 — how a written identifier is resolved, and two decisions this forces.** The
extractor takes tokens from the parser and names from the environment, the same division of labour
§3.2's v2 counts use. Two consequences are design decisions rather than implementation details, and
both narrow the task:

- **Dot notation on a receiver is not a premise.** `hp.le` reaches `LT.lt.le` through `hp`'s *type*,
  not by naming it, so it is excluded — as Appendix A4 asks. The same holds when the receiver is a
  *term* rather than a local: `(apply_update … j).symm` reaches `Eq.symm` the same way. Measured cost:
  **8.6%** of the kernel-confirmed premises on a 14-file sample, and **16,630** such projections
  corpus-wide **[m]**. The verifier makes the identical call, so a gold proof written with dot
  notation stays admissible against its own `BASE`; if the two ever disagree the gold-proof oracle
  drops below 1.0, which is what holds the pair honest. **Re-derived corpus-wide 2026-08-01
  (WR-25), and the 8.6% does not reproduce**: joining every proof's `n_dot_on_local` to its span
  `used_constants` filtered to the premise universe (`tools/measure/dot_on_local_rate.py`, fixture
  `tests/fixtures/dot_on_local_rate.json` — pure artifact join, no Lean) gives **16,630 / 3,389,082
  = 0.49%** **[m]**, and no plausible reading of the never-instrumented denominator reaches 8.6%
  (per confirmed dep 5.0%, per source-level dep 3.5%). The 14-file sample — its list unrecorded —
  overstated the exclusion's cost; the corpus-wide rate supersedes it, and the design call it
  supports (a projection is not a premise) only gets cheaper.
- **A proof that cites the theorem it proves cannot be posed as a task.** Structural recursion and
  equation-compiler alternatives produce **958 of 182,904 proofs (0.52%)** **[m]** whose own name is
  in their dependency set. §3's framing has no place for them — `TARGET` would have to appear in its
  own `BASE` — so they are excluded from instance manufacture and counted rather than silently
  dropped.
- **Notation introduces no identifier.** A `TermInfo` node whose syntax is an `ident` may carry a
  range covering the surface syntax that produced it — `Iff` over `a ↔ b`, `And.intro` over a whole
  `⟨…⟩` body. Those constants are core, hence ambient, so nothing selectable is lost.

- **A dotted declaration name opens its own namespace.** `theorem Foo.b : True := a` resolves `a` to
  `Foo.a`; `theorem b2 : True := a` does not. So the namespace in force inside a body is `full_name`
  minus its *last* component, whether that prefix was written into the name or established by a
  `namespace` command — **16.2%** of mathlib declarations (40,193) write part of it into the name
  **[m]**. `Mathlib/NumberTheory/Height/MvPolynomial.lean` is the clean case: it declares
  `private lemma Height.iSup_fun_eq_max`, contains no `namespace` command at all, and its proof cites
  bare `max_eq_iSup`, which is `Height.max_eq_iSup` and resolves no other way. The verifier must
  preserve that prefix when it renames the target, or the renamed proof loses the scope it was
  written in.

**The infotree cannot resolve names on its own**, which is worth recording because it is the obvious
thing to try. Under `open Nat`, the token `succ_le_of_lt` elaborates to a node reporting
`expr = "@succ_le_of_lt"`: the pretty-printer re-abbreviates the constant under the *same* `open`
context the source was written in and hands back the token. Resolution therefore runs Lean's own rule
— namespace prefixes longest-first, then `open`ed namespaces excluding `protected` names, then root —
against a name table dumped from the environment (**536,783 rows, 6.7 s** **[m]**).

**And that name table is the wrong environment (v1.2, measured 2026-08-03 — the finding behind
`[S15]`'s fired stop clause).** Lean's rule is implemented faithfully; what is not faithful is the
*environment it is run against*. The table is dumped from `import Mathlib`, and a declaration is
elaborated — and later verified — in its own file's import closure. Where a name exists in the
former and not the latter, longest-prefix priority can select a constant the file cannot see.
Measured on the case that exposed it: two constants end in `Sigma.desc`, and the same source, under
the same namespaces and the same `open`s, selects `CategoryTheory.Limits.Sigma.desc` under the
target's own import (**correct** — it is the coproduct the proof means) and
`CategoryTheory.Sigma.desc` under `import Mathlib`, where a nearer namespace match exists. Both are
correct Lean; only one is the right question. Probes
`E-resolution-is-relative-to-the-import-closure` and `E-import-mathlib-offers-a-nearer-namespace-match`
pin the pair, and `references/lean/notes/syntax-and-parsing.md` carries the derivation.

Three consequences, ascending. It puts a floor under the gold-proof oracle, which is what §9's
harness rests on. It means **`deps` can contain a name the target's own file cannot mention**, which
is a statement about §3's sufficiency guarantee and not only about a harness — a premise the file
cannot name is not one its proof could have used. And it is the same asymmetry S7b measured on the
pretty-printer, one layer down: **SCMD extracts in one environment and verifies in another**, and
every place those two differ is a place to check rather than to assume. The rate is **not yet
measured corpus-wide**; the cheap instrument is to count resolved deps that are absent from their
own target's import closure, which needs no Lean beyond the closure itself.

**47.8% of mathlib proofs are term-mode** **[m]** — 87,417 of 182,904 carry no `by` block at all, and
therefore no tactic spans and no `usedConstants`. Any dependency extractor built on tactic spans
alone reports the empty set for nearly half the corpus.

### 3.2 Corpus, measured

mathlib4 @ `v4.31.0`, all figures **[m]**:

| quantity | value |
|---|---|
| `.lean` files | 8,169 |
| lines / characters | 2,244,317 / 94,723,694 |
| declarations (all kinds) | 221,262 |
| distinct full names / simple names | 186,442 / 165,940 |
| `theorem`/`lemma` headers | 183,683 |
| parsed into (statement, proof) | **182,250** ← examples per epoch |
| distinct Unicode codepoints | 1,457 (379 occur ≥100×) |

**v2 — the same corpus read by the Lean parser instead of by a regex.** Measured at S2 on node1
(`python -m scmd.lean.cli extract-corpus`, 8,169/8,169 files, 0 failures, 98 min at 16 workers;
evidence `reports/S2-M1-lean.md`). The v1 column above is unchanged: no **[m]** figure is ever
altered. All figures **[m]**:

| quantity | v1 (source regex) | v2 (REPL syntax tree) |
|---|---|---|
| `.lean` files under `Mathlib/` | 8,169 | 8,169 |
| characters | 94,723,694 | 94,723,694 |
| `theorem`/`lemma` headers | 183,683 | 183,524 |
| parsed into (statement, proof) | **182,250** | **182,904** ← examples per epoch |
| declarations (all kinds) | 221,262 | 248,902 |
| distinct full names | 186,442 | 248,885 |

Three of those differences are worth stating plainly, because two of them mean v1 was wrong.

**The header count.** v1's 183,683 is a count of *source lines matching a regex*, not of declarations.
Re-running a same-shaped regex over the same files gives 183,730, and removing comments — Lean's block
comments **nest**, and `Mathlib/Data/Nat/Squarefree.lean` disables its obsolete `norm_num` extension
with a `/-` at line 403 closing at line 583 — gives 183,482. So **248 of the baseline's matches are
inside comments**. The parser's 183,524 sits 42 *above* that corrected figure, because it also sees
`open X in theorem …` written on one line, which the regex cannot, and excludes `theorem` text inside
macro templates (`Mathlib/Data/UInt.lean` generates its declarations from a `$typeName` template the
regex reads as six headers). The residual +47 between our raw reproduction and the published 183,683
is unattributed: the original script is not in this repo. What *is* established independently is that
the population is identical — the character count reproduces to the byte.

**More declarations, more names.** v2's 248,902 exceeds v1's 221,262 because the elaborator reports
every declaration a module adds, including 2,736 `private` ones that v1's source scan and an earlier
version of this extractor both dropped. `distinct full names` rises correspondingly. These are
**not** all premises: a private declaration cannot be cited from another module, so §7's premise
universe must exclude them, and `is_private` travels with every record for exactly that reason.

**Parsed blocks up 654.** 182,904 against 182,250, so the pre-registered floor holds. 16,832
declarations are reached only by unwrapping a `set_option … in` / `open … in` / `variable … in`
wrapper, which nests the declaration rather than preceding it; those wrappers are kept verbatim
because a proof that only elaborates under `set_option maxHeartbeats 400000 in` does not verify
without its prefix.

Two limits of the v2 pass, recorded rather than smoothed over: **177 of 8,169 files do not elaborate
cleanly** under the REPL, and **40 files' declaration dumps fail**. Together they cost 8 theorem
headers.

**S3 measured why, and the S2-era guess was wrong.** That parenthetical used to read "mostly heartbeat
exhaustion". mathlib's `lakefile.lean` sets no heartbeat option at all — it sets `pp.unicode.fun`,
`autoImplicit false` and `maxSynthPendingDepth 3` — and a 14-file sample of the non-elaborating set
contains **zero** heartbeat failures **[m]**. What it does contain: 7 of 14 produce no elaboration
error at all and fail only the *declaration dump* (the flag requires both), and of the 7 with a real
error, **6 elaborate cleanly once mathlib's own `leanOptions` are re-applied**. `maxSynthPendingDepth`
is the load-bearing one — Lean's default is 1, mathlib needs 3, and without it real declarations fail
with "failed to synthesize instance of type class". So the *cause* was named correctly (the REPL reads
a file, not a lake target, and inherits none of its options) and the *mechanism* was not.
`scmd/lean/env_cache.py` re-applies all three, which is why S3's verifier is unaffected; the corpus
pass's `run_file` path still is, and that is a known and bounded 2.1% of files.

**Instrumented 2026-08-01 (WR-25), and the seeded re-derivation reproduces the mechanism, not the
letter.** The 14-file list behind the figures above was never recorded, so
`tools/measure/nonelab_audit.py` re-derives an equivalent sample and commits it as
`tests/fixtures/nonelab_audit.json`. The population, re-read from S2's own records: **177 `ok =
false` files** — 137 with elaboration errors, 39 failing *only* the declaration dump, 1 neither, so
the artifact partitions the "177 … and 40 more" of the paragraph above as 177 **total**, dump-only
failures included. A seed-0 draw of 14, each re-elaborated bare and again with the three options
inserted after its last import, measures **[m]** (hyperlolipop, pinned REPL `0cc6026`): 11 of 14
carry a real elaboration error and **7 of 11 clear under the options**; **2 of 14** fail only the
dump; **1 of 14 IS heartbeat exhaustion** bare (`(deterministic) timeout at whnf`,
`Mathlib.RingTheory.ZariskisMainTheorem`) — and that one *also clears* once `maxSynthPendingDepth 3`
is applied, the timeout being synthesis work the option removes. So the earlier 0/14, 6/7 and 7/14
were draw-dependent point estimates, while the finding they carried — no lakefile heartbeat option,
the missing `leanOptions` as the cause — survives its own re-measurement, heartbeat *symptom*
included. The 4 files the options do not clear share one cause the fixture records verbatim:
`Unknown identifier` for a `private` declaration of the same module, a REPL visibility failure the
options never claimed to fix.

Token lengths under the SCMD tokenizer (§4) **[m]**:

| | mean | p50 | p75 | p90 | p95 | p99 |
|---|---|---|---|---|---|---|
| `TARGET` statement | 28.9 | 25 | 35 | 48 | 58 | 89 |
| proof | 39.2 | 17 | 43 | 90 | 143 | 336 |
| \|deps\| | 7.8 | 4 | 10 | 19 | 26 | 48 |

**Sizing `BASE` from coverage** — fraction of theorems whose full dependency set fits in K slots **[m]**:

| K | 8 | 16 | 32 | **64** | 128 |
|---|---|---|---|---|---|
| coverage | 69.6% | 86.8% | 97.0% | **99.6%** | 100% |

**K = 64 is the design point**: 99.6% coverage at a quarter the cross-attention cost of K = 128.

**v2 — `|deps|` resolved against the environment instead of counted as text.** Measured at S3 on node1
(`python -m scmd.lean.cli resolve-deps -w 16`, 8,169/8,169 files, 0 failures, 100 min at 16 workers;
evidence `reports/S3-M1-lean.md`). Every identifier in a proof is now resolved by Lean's own rule —
namespace prefixes longest-first, then `open`ed namespaces, then root — against a 536,783-row table
dumped from the pinned environment, and kept only if it names a constant whose *defining module* is
under `Mathlib.`. Locals, ambient core/Batteries names and dot-notation on a local are excluded.
The v1 rows are unchanged: no **[m]** figure is ever altered. All figures **[m]**:

| `\|deps\|` | mean | p50 | p75 | p90 | p95 | p99 | max | zero |
|---|---|---|---|---|---|---|---|---|
| v1 — source-identifier regex, 182,250 blocks | 7.785 | 4 | 10 | 19 | 26 | 48 | 207 | 11.2% |
| **v2 — resolved, 182,904 proofs** | **2.595** | **1** | **3** | **6** | **10** | **21** | **100** | **25.8%** |
| v2, tactic-mode only (95,487) | 4.053 | — | — | — | — | — | — | — |
| v2, term-mode only (87,417) | 1.003 | — | — | — | — | — | — | — |

| K | 8 | 16 | 32 | **64** | 128 |
|---|---|---|---|---|---|
| coverage, v1 | 69.6% | 86.8% | 97.0% | **99.6%** | 100% |
| coverage, **v2** | 93.9% | 98.3% | 99.7% | **99.985%** | 100% |

**K = 64 survives, with far more margin than it was chosen on** — and the design point does not move,
because K is now set by distractor budget rather than by coverage.

Appendix A4 predicted the true distribution would be "somewhat tighter". It is 3.0× tighter, and the
reason is not the one A4 named. Pairing 181 theorems exactly (by file, name *and* occurrence — the
name alone collides for 17.1% of blocks) and bucketing every v1 token: **41.3%** is a real premise,
10.6% names no constant at all (`f`, `hε`, `h`), 8.9% is a local hypothesis, 1.3% a projection on a
local, 0.5% a double-count — and **36.2% is not the proof text at all**. v1 takes a proof as the
source up to the next declaration-header match, and that regex requires a *name* after the keyword, so
an **anonymous `instance … : Bar := …` does not terminate a block**. `Mathlib/Order/Interval/Lex.lean`'s
`toLex_lt_toLex`, whose proof is the single premise `Prod.lex_def`, absorbs two anonymous instances, a
`#guard_msgs` and a six-line `#eval`. `#eval`, `notation`, `macro`, `attribute` and `open … in`-wrapped
declarations leak the same way. So 7.785 is not 2.595 inflated by a factor; it is a different quantity,
and `config/gates.toml` records why the pre-registered drift tripwire moved rather than the extractor.

What replaces it as a check is a comparison against the *elaborator* rather than against a baseline:
of the deps extracted for a tactic-mode proof, **84.4%** also appear in Lean's own `usedConstants`
for that proof term. The residue is expected and must not be removed, and that explanation is now
measured rather than asserted: sampling 130 unconfirmed deps and classifying each by where its token
is written, **93.8% sit inside a tactic's `[...]` argument list** — a `simp [foo]` argument that never
fires is written in the source and must be in `BASE` for the human proof to elaborate, yet leaves no
trace in the term. 5.4% are elsewhere in the proof and 0.8% could not be re-located **[m]**.

The consequence for §3 is the one that matters: **25.8% of mathlib proofs cite no premise at all**, up
from 11.2%. Those are `by simp` / `by omega` / `by aesop` — automation whose real dependencies are
invisible in the source. That is precisely the bucket §3.1's canonicalisation exists to convert, and it
is more than twice the size v1 suggested.

---

## 4. The Lean tokenizer

Trained on 7,761 mathlib files, evaluated on a held-out 408 files, all figures **[m]**:

| pre-tokenizer | vocab | chars/token |
|---|---|---|
| cl100k (baseline) | 100k | 2.86 |
| byte-level BPE (GPT-2 style) | 32k / 65k | 3.00 / 3.04 |
| whitespace + **isolate punctuation** | 8k/16k/32k/65k | 3.05 / 3.14 / 3.19 / 3.22 |
| whitespace + isolate brackets only | 32k / 65k | 4.01 / 4.14 |
| **whitespace only** (identifiers merge whole) | **32k** / 65k | **4.81** / 5.07 |

**The finding that matters: do not split identifiers.** The intuitive design — isolate `.` and `_` so
name morphology becomes compositional (`add_comm`, `mul_comm`, `add_assoc` sharing pieces) — is the
*worst* option tested, capping at 3.19 chars/token, barely above cl100k. Letting BPE merge
`Nat.succ_le_iff` into a small number of units yields **4.81 chars/token, +68% over cl100k**. Because
sequence length is dominated by the K=64 `BASE` statements, that 68% is a direct 68% cut in the
conditioning budget.

*(Methodological note: an earlier run appeared to show identifier-splitting as costless. It was void —
`_` is Unicode category `Pc` and `.` is `Po`, so the punctuation pre-tokenizer had already isolated both
and the two arms were the same tokenizer. The corrected comparison is the table above.)*

**Adopted configuration.**

- BPE, `pre_tokenizers.WhitespaceSplit()`, **no** punctuation or identifier splitting.
- Character-level initial alphabet: the 456 codepoints occurring ≥20× **[m]**. Not byte-level — byte-level
  fragments `∀ ∃ ↦ ≤ ∈ 𝕜 ℝ` into 3 tokens each before merges and measures 1.8 chars/token worse.
- `vocab = 32,768`. 65k buys +5.4% compression for +25M embedding params and doubles output-head FLOPs
  (2·d·V per position: 11% of forward FLOPs at 65k vs 5.5% at 32k) — roughly a wash, and the pointer
  head (§5.3) removes most of the reason to want rare names in-vocab. Revisit at ≥400M.
- Special tokens: `<pad> <mask> <target> <base> <premise> <proof> <eos> <unk>`, plus K pointer slots
  `<ptr:0…63>` which live in the *output* space only (§5.3).

**Measured at S4 — the adopted configuration above is not decodable, and the fix costs 12%.**
`WhitespaceSplit` is a *destructive* pre-tokenizer: it keeps the words and discards the separators.
The shipped `lean_ws32k.json` also has `decoder: null`, so `decode()` returns the words joined by
single spaces and **every newline and indent is gone**. Lean 4 is indentation-sensitive, so that
artifact cannot emit a compilable multi-line proof and verified pass@k is unmeasurable on it
(GAP-TOK-001). Measured: it recovers **0 of the 408 holdout files** **[m]**. A decoder cannot be
bolted on afterwards, because the information is destroyed at *encode* time.

The layout has to become part of the token stream. Two moves, exactly invertible: a newline and the
indent that follows it become one pre-token `↵<n>`, and Metaspace (`▁`) carries the remaining
spaces. Both markers occur **0 times** in all 8,169 mathlib files **[m]**, and the codec refuses any
input containing them, or any whitespace but `' '` and `'\n'` — Metaspace would decode a tab back as
a space with nothing raised. A third detail is worth 2.74% of the corpus's tokens: the codec always
prepends one space and strips exactly one on decode, so a statement or proof — always a *fragment*
starting at position 0 — gets the `▁`-prefixed first word the corpus actually trained rather than
its unmerged bare form.

**A fourth, added at S5 and the most expensive of them.** The pre-tokenizer also isolates a `;`, `)`
or `⟩` that ends a pre-token. Without it, BPE merges a tactic's last token with the punctuation that
follows — `▁ext;`, `▁simp)` — and a tactic span then ends one character inside its final token, so
§6's masking granularity is 0.9609 rather than the 0.995 the plan requires **[m]**. The frontier was
measured over ten retrains: nothing reaches 0.995 without isolating a `)`, because 18% of the misses
are a tactic ending immediately before one, and `)` is the most common non-alphanumeric character in
Lean. Isolating it *everywhere* costs 5.00% of the corpus's tokens; isolating only a pre-token-final
one costs **3.40%** and reaches 0.9967. The whole table, and the fact that `span_separable_frac` —
no tactic sharing a token with another tactic — is 1.000000 with or without it, are recorded in
`config/gates.toml`.

Retrained on the same seed-0 7,761/408 split, all figures **[m]**:

| artifact | vocab | chars/token | holdout round-trip | `<unk>` |
|---|---|---|---|---|
| `legacy` (`lean_ws32k.json`) | 32,768 | **4.8094** | **0 / 408** | — |
| **`ms32k`** (codec + Metaspace + trailing split) | 32,768 | **4.0888** | **408 / 408** | 0 |
| **`ms16k`** (same) | 16,384 | **3.8206** | **408 / 408** | 0 |

*(The intermediate configuration, codec + Metaspace with no trailing split, measured 4.2326 and
3.9370 **[m]** — inside the ±0.01 pre-registered for it, and superseded at S5 rather than missed.)*

Decodability and masking granularity together cost **14.98%** of the compression **[d]**, so §4's
headline against cl100k's 2.86 becomes **+43%**, not +68%. Neither is optional: a proof that cannot
be compiled cannot be scored, and a mask that does not respect tactic boundaries is not the
granularity §6 defines. Over the whole corpus — 393,857 statements and proofs from 196,929 parsed
blocks — the round-trip is **byte-exact for every one**, at both vocabulary sizes, with an `<unk>`
rate of **0** **[m]**. The initial alphabet is §4's 456 codepoints plus the two codec markers, and
neither vocabulary contains a `<ptr:*>` token (§5.3).

The legacy artifact is kept read-only as the provenance of the 4.8094 above and is never trained on.
It tokenizes a dense statement as:

```
theorem Nat.succ_le_iff {m n : ℕ} : succ m ≤ n ↔ m < n := by omega
→ ['theorem','Nat.succ','_le_iff','{m','n',':','ℕ}',':','succ','m','≤','n','↔','m','<','n',':=','by','omega']
```

19 tokens for 66 characters. Note `ℕ}` as a single unit and `Nat.succ_le_iff` in two — the merges the
punctuation-isolating variant is structurally forbidden from finding.

**`ms32k` and `ms16k` reproduce that split token for token — 19 tokens, the same pieces with `▁`
prefixes, and unlike the legacy artifact the string comes back** **[m]**. Without the codec's
leading space it was 20 and 21: a 66-character fragment is all first word, which is what makes that
count the clearest single reading of what the leading space does.

---

## 5. Architecture

**SCMD** = a permutation-invariant premise encoder + a masked-diffusion proof decoder with a pointer
head. Reference implementation: `research/scmd/model.py` (benchmarked below).

```
TARGET  ──►┐
           ├─► shared bidirectional ENCODER (n_enc layers) ─► memory  ──┐
BASE β₁…β_K ┘   applied INDEPENDENTLY per statement                     │
                                                                cross-attention
                                                                        │
   y_t (partially masked proof) ─► DECODER (n_dec layers, bidir.) ◄──────┘
                                          │
                                    ┌─────┴─────┐
                              vocab head   pointer head
                              (32,768)     (K=64 slots)
```

### 5.1 Permutation invariance, by construction

Each `βᵢ` is encoded **independently** — no cross-premise attention, no premise-index positional
encoding. Attention is permutation-equivariant over its keys, so cross-attention over the concatenated
premise states is exactly invariant to reordering `BASE`. Invariance is a structural property, not
something learned from shuffle augmentation.

The invariance framing follows Deep Sets (`zaheer2017deepsets`); the mechanism used here is the
attention route of Set Transformer (`lee2019settransformer`) — attention blocks without positional
encoding are permutation-equivariant, and attending over them yields invariance.

**What that is worth, measured elsewhere.** `chen2024premiseorder` (ICML 2024) finds that LLMs are
*"surprisingly brittle to the ordering of the premises, despite the fact that such ordering does not
alter the underlying task"*, with **over 30%** lost to permutation alone — and the effect is
amplified as distracting rules are added, which is precisely §7.1's regime. A decoder-only prover
reading `BASE` as a prompt inherits that swing and must spend either shuffle augmentation or
order-canonicalisation on it; canonicalising is worse than it sounds, since the order that helps is
the *proof* order and supplying it leaks the answer. SCMD pays for the property once, structurally.
Note the asymmetry this creates inside §9's comparison: the matched AR baseline is subject to the
effect and SCMD is not, so §9's BASE-shuffled ablation is run on **both** arms — for SCMD it is a
near-tautology, and the AR arm's number is the one that carries information.

This is also the efficiency argument. Encoding 64 premises as one 2048-token sequence costs 2048² ≈ 4.2M
attention pair-ops; encoding them as 64 independent 32-token sequences costs 64 × 32² ≈ 65k — **64×
cheaper** — while cross-attention from the short decoder stays linear in K. It is what makes K=64
affordable at 150M on one 4090.

*(v1.2 note: at the hypothesis rendering's `Lp = 128` (§5.2) the same arithmetic is 64 × 128² ≈
1.05M against (128 + 64×128)² ≈ 69M pair-ops — the **~66×** ratio survives, but both absolute terms
are 16× larger, and "affordable at 150M on one 4090" is re-established or revised at S9 with §5.4's
re-measurement, not assumed.)*

**The cost of this choice, stated.** Set Transformer permits attention *between* set elements while
staying equivariant; SCMD forbids it. That buys exact invariance and the 64× saving, but it means no
premise is ever encoded in the context of another. Two lemmas that are only useful *composed* cannot be
represented jointly at encode time — all such composition must happen in the decoder's cross-attention
over independently-encoded states. If premise interaction turns out to matter more than expected, an
ISAB-style encoder with a small number of inducing points is the fallback, at the cost of exact
invariance becoming approximate.

### 5.2 Sequence budget

Set from the measured percentiles: `Lp = 32` (premise slot; mean statement is 28.9), `Lt = 128`
(`TARGET`; p99 is 89), `Ly = 384` (proof; p99 is 336, so >99% coverage), `K = 64`.
Encoder sees 128 + 64×32 = 2,176 tokens/example; decoder 384. Proofs over 384 tokens (<1%) are dropped
in the pilot and handled by block diffusion at scale-up.

**`Lp = 32` was wrong and is now 64 — measured at S6, and it is the most expensive correction in
this document.** A truncation budget cannot be sized from a mean: half of everything is above it.
Over the 100,853 distinct premises any dependency set cites, rendered as mathlib's own signature and
tokenised at ms16k, the fraction fitting in `Lp` tokens is **[m]**:

| `Lp` | 24 | **32** | 40 | 48 | 56 | **64** | 80 |
|---|---|---|---|---|---|---|---|
| distinct premises | 0.400 | **0.611** | 0.755 | 0.844 | 0.896 | **0.928** | 0.962 |
| weighted by citation | 0.592 | 0.772 | 0.869 | 0.921 | 0.949 | 0.965 | 0.981 |

At 32, **39% of premises have their type truncated** — and §5.3's claim is that the only route to
the right slot is through the type, so a truncated slot fails silently, as a model that learns to
guess. 64 is the first value clearing the pre-registered 90%. The elaborator's `pp_type` rendering
is a factor of two worse (0.201 at 32) because it makes every implicit and instance binder explicit;
the source signature is what §3.2's 28.9 measured and what is adopted.

Encoder length is therefore **128 + 64×64 = 4,224** tokens/example, not 2,176: the dominant term
doubles. **§5.4's ms/step, epochs/day, peak-VRAM and the "100 epochs in 21.5 h" headline were all
measured at 2,176 and were re-measured at P4 on node1 (2026-08-03), at the `Lp = 80` the next
paragraph resolves rather than at this intermediate 64.** They are not corrected here because
nothing outside a GPU run can correct them; §5.4 carries the result.

**Measured at S7b — the hypothesis-style rendering moves `Lp` again, and the decision is
deliberately still open.** Over all 109,370 verified renderings at ms16k: mean **77.878** tokens,
p90 114, and the pre-registered 0.90 coverage is cleared first at **`Lp = 128`** — 0.9184 of the
cited universe renderable *and* within `Lp`, 0.9600 citation-weighted **[m]**. The slot's **type
alone** clears at **112**: slot names are randomised (§7.1), so the mathlib name — 7.193 tokens
mean **[m]** — is a string the model never sees and `Lp` should not be charged for. Against the
source signature over the same 100,107 names the substrate costs **2.28×** per slot (34.483 vs
78.499 **[m]**), and the encoder becomes 128 + 64×128 = **8,320** tokens/example — 3.83× what §5.4
was measured at. Three options and one owner: **accept 8,320**, **cut `K_MAX`** (v2 coverage at
K=32 is 99.7%, §3.2), or **move the coverage gate**. That choice belongs to the **verifier-facing**
premise surface — the finetuning corpus — and it is still open; it is not what the pretraining
corpus is built on, and the row below is what pretraining resolved instead.

**Resolved at S8b for the pretraining corpus — `Lp = 80`, by a rule pre-registered before the
curve was measured.** The 2026-08-02 reorganisation split the substrate question out of the
critical path: pretraining consumes Lean statements as *text* and elaborates nothing, so `corpus_v2`
ships **SOURCE**-rendered slots joined with S7b's defeq-verified bank where S2's extraction has no
record (GAP-M2-001). `[S8b]` pre-registered `lp_ladder = [64, 80, 96, 112, 128]` and the arbiter
`premise_under_lp_frac_min = 0.90` — **the rule, not the value** — and then measured the mixed
population it actually ships: 110,116 of 110,181 cited premises (100,853 SOURCE + 9,263 bank), the
randomised slot name charged at `NAME_LP = 8` rather than the mathlib name's 7.193-token mean,
ms16k **[m]**:

| `Lp` | 32 | 40 | 48 | 56 | **64** | **80** | 96 | 112 | 128 |
|---|---|---|---|---|---|---|---|---|---|
| distinct premises | .512 | .687 | .794 | .858 | **.899** | **.944** | .964 | .976 | .983 |
| weighted by citation | .652 | .798 | .872 | .913 | .941 | .967 | .981 | .987 | .992 |

64 gives **0.8994** against the 0.90 bar — a miss by 0.0006, which is exactly the shape that invites
rounding a bar to fit a result. Because the *rule* was pre-registered rather than a value, the next
rung is simply taken: **`Lp = 80`**, at 0.9439 (0.9674 citation-weighted). Encoder length is
therefore **128 + 64×80 = 5,248** tokens/example, and **§5.4's ms/step, epochs/day, peak-VRAM and
the "100 epochs in 21.5 h" headline were re-pinned against this geometry at P4 on node1
(2026-08-03)** — not against 2,176 and not against 4,224. The result is §5.4's second table: pilot
341.593 ms / 21.946 GB at micro 32, main 221.848 ms / 13.512 GB at micro 8 **[m]**, i.e. 42.0 and
16.2 epochs/day, so the pilot's 100 epochs was 2.38 days and main's 6.19. **§5.4 carries a third
table, re-measured 2026-08-04 with the adopted stack** (`torch.compile` + a cross-attention
`BlockMask`, both ON in the two run configs): pilot 225.533 ms / 20.289 GB, main 161.995 ms /
12.609 GB **[m]**, i.e. 63.57 and 22.13 epochs/day, **1.57 and 4.52 days**. The shard is `corpus_v2` — 192,836 examples,
`corpus_id 9831f3a0501bc66a` — and `corpus_v1` is kept, because S6's and S8's committed reports
were measured against it.

**`corpus_v3` FROZE 2026-08-19 and every figure above is a `corpus_v2` figure.** The 79-source
multi-library corpus — mathlib, batteries and 77 downstream Lean 4 libraries — emitted **257,349
examples**, `corpus_id 4495a6dfe922184d`, ambient version **2**, against `[S21]`'s pre-registered
`yield_refuse_below = 1.25`: **×1.334549 [m]**, node1, `reports/S21-M2-dataset.md`. 67 libraries
contribute at least one row and 13 are excluded with a recorded reason, so the accounting identity
`emitters + excluded = 79` closes. All 13 required rows PASS, including the three that can refuse a
freeze: `sufficiency_frac` **1.0**, `leakage_count` **0**, `emitted_sorry_count` **0**.

Two consequences the run configs inherit, both **[d]** from the freeze rather than re-measured.
First, the *epoch* is not the shard: `[S17]` scores one checkpoint on `file`, `temporal` and
`novel_premises`, so a row trains only if it is train-side in all three, and over `corpus_v3` that
intersection is **195,151 of 257,349** — **24.17% held out**, against `corpus_v2`'s 12.46%. The jump
is entirely `temporal`, which alone takes **16.06%**: mathlib holds 5.06% at its cut and the
downstream libraries are young. Second, `epochs_per_day` therefore re-derives at the same 225.533 ms
to **62.82** for the pilot — `[S22.thresholds]`, 100 epochs in **1.59 days** rather than 1.40. The
model is not slower; the epoch is 15.6% bigger. And the premise-length arbiter re-measured on the
v3 universe holds `Lp = 80` without moving it: **0.9171** of 173,466 cited premises against the
0.90 bar **[m]**, against `corpus_v2`'s 0.9439 over 110,181.

**Measured at S5 on the shipped artifacts**, over all 196,929 parsed blocks: the excluded tail is
**0.5814%** at ms32k and **0.6901%** at ms16k **[m]**, against §3.2's 0.740% under the legacy
tokenizer. R6's "<1%" holds at both vocabulary sizes and at the 3.40% longer tokenisation the S5
pre-tokenizer costs, so `Ly = 384` stands and does not need re-deriving for the pilot. Mean proof
length is **31.76** tokens at ms16k against §3.2's 39.197 **[m]**.

### 5.3 The pointer head — where "combinatorial" becomes literal

At each decoder position the output distribution is a softmax over the concatenation
`[vocab logits (32,768) ; pointer logits (K)]`. Pointer logits are
`⟨W_q · h_t , W_k · pool(βᵢ)⟩ / √d`. Emitting `<ptr:i>` splices premise `i`'s **name** into the proof;
generation continues normally afterwards, so `<ptr:17>.mp h` renders as `Nat.succ_le_iff.mp h`.

This is a pointer network (`vinyals2015pointer`) — attention scores used directly as an output
distribution over a variable-length input set — unioned with a fixed vocabulary, i.e. the
copy-mechanism pattern. DIFUSCO (`sun2023difusco`) is the precedent for a *diffusion* model whose
output space is a selection over presented elements.

Three properties follow, and they are the architectural core of the proposal:

1. **Generalisation to unseen premises.** A premise's name never needs to be in-vocabulary — the encoder
   *reads* it. New mathlib lemmas, downstream-project lemmas, and user-local `have`s are all usable
   without retraining. This is the failure mode LeanPremise had to solve with dynamic adaptation.
2. **The model is forced to read statements, not memorise names.** Pointer logits depend only on the
   encoded statement, so the only route to the right slot is through the type.
3. **The output space is literally "select and arrange over the presented set"** — claim C1 made
   mechanical.

**The inverse direction is where the cost sits, and §9's harness is measured on it (v1.2).** Emitting
a pointer splices a name *in*; building the training label requires deciding, for each occurrence of
a premise name already written in the source, whether that occurrence is a **term reference** — and
then rewriting it to the resolved full name, because one slot renders one string. That rewrite
touches **69.1%** of proofs **[m]**. Deciding it by matching text is what `dep_occurrences` does, and
the position filter has now been extended three times (case-alternative labels after `|`, the name
half of `name := value`, and tactic heads) because a text matcher keeps finding new positions. The
filter that is right by construction rather than by enumeration is the elaborator's own `TermInfo`
nodes — a tactic keyword produces none. §9's gold-proof oracle is the measurement that keeps this
honest, and at S15 it read **0.985**, so the cost is real rather than hypothetical; see §3.1 for the
second mechanism behind that number and `references/lean/notes/syntax-and-parsing.md` for all three.

*(v1.2: the rendered name is the slot's randomised name, not the premise's mathlib name — §7.1.
Property 2 was a design intent in v1.1 and is a structural fact in v1.2. Note what the redesign
does to the pointer's target: with names randomised and the gold slot possibly holding a
`paraphrase`, the correct emission is a **semantic** match on an encoded type, not a lexical copy —
every published copy mechanism, including the R9 precedents, keys on lexical identity, so R9's
untested surface widens.)*

**Untested in the literature.** Pointer Networks are autoregressive and emit one pointer per step.
Emitting pointers at arbitrary positions *in parallel*, mixed with vocab tokens in a single softmax,
trained under a `1/t`-weighted masked objective, has no precedent we can cite. The specific worry is
logit competition: the vocab head has 32,768 tied-embedding logits against 64 pointer logits computed
by a different bilinear form, and nothing balances their scales at initialisation. Tracked as **R9**.

### 5.4 Configurations, measured on `node1`

> **These figures were measured at `Lp = 32`, and `Lp` has moved twice since: S6 moved it to 64
> and S8b resolved it at 80 for the pretraining corpus, by a rule pre-registered before the curve
> was measured (§5.2).** Encoder length went 2,176 → 4,224 → **5,248** tokens/example, so every
> `ms/step`, `ex/s`, `epoch`, `epochs/day` and `peak VRAM` in the first table below — the 2.39-day
> and 21.5-hour headlines that followed from them, the derived 226k tok/s figure and its ~1.9×
> comparison, and every place §8, §10 and §11 quoted those headlines — were superseded.
> **P4 re-measured them on node1 on 2026-08-03 and the second table is the result; the pending
> marker is discharged.** (S7b's hypothesis-style rendering clears its own coverage gate first at
> 128, for 8,320 tokens/example; that is the *verifier-facing* surface and belongs to the finetuning
> corpus, not to the run these figures size.)
> The `Lp = 32` row is left in place, unaltered, because it is an `[m]` figure of a real run and
> this project does not edit those; what changed is the configuration it describes. Parameter counts
> are unaffected: no dimension in either table depends on `Lp`. §2.3's "VRAM — not binding" and
> §8.1's micro-batch were likewise established at 2,176 tokens/example, and the re-measurement below
> refutes the first and moves the second.

`K=64, Lp=32, Lt=128, Ly=384`; params counted, throughput measured, 182,250 examples/epoch **[m]**:

| tier | d | heads | n_enc | n_dec | vocab | params | batch | ms/step | ex/s | epoch | epochs/day | peak VRAM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **pilot** | 512 | 8 | 4 | 6 | 16,384 | **47.0M** | 32 | 135.7 | 235.8 | 12.9 min | **111.8** | 11.7 GB |
| **main** | 768 | 12 | 6 | 8 | 32,768 | **144.8M** | 16 | 181.1 | 88.3 | 34.4 min | **41.9** | 13.8 GB |
| stretch | 1024 | 16 | 8 | 14 | 32,768 | **371.8M** | 8 | 210.2 | 38.1 | 79.8 min | 18.0 | 15.5 GB |

The architecture processes 88.3 × 2,560 = **226k tokens/s** at 145M **[d]**, against 122k tok/s for a
generic dense 111M model at seq 1024 **[m]** — ~1.9× better, because most tokens traverse only the
6-layer encoder over short sequences. Peak VRAM never exceeds 15.5 GB, leaving headroom for larger K.

**Headline at `Lp = 32`: a complete 100-epoch main run is 2.39 days. The pilot is 21.5 hours.**
**[d]** — superseded by the row below, which moves both figures down one tier.

#### Re-measured at `Lp = 80` — P4 on `node1`, 2026-08-03 (`reports/S9-M3-model.json`)

`K=64, Lp=80, Lt=128, Ly=384`; 5,248 encoder positions/example; forward + backward + fused AdamW
under bf16 autocast at the largest batch that fits, over `corpus_v2`'s **192,836** examples **[m]**:

| tier | params | batch | ms/step | ex/s | epoch | epochs/day | peak VRAM | 100 epochs |
|---|---|---|---|---|---|---|---|---|
| **pilot** | **47.216M** | 32 | **341.593** | 93.7 | 34.31 min | **42.0** | **21.946 GB** | **2.38 days** **[d]** |
| **main** | **145.353M** | **8** | **221.848** | 36.1 | 89.13 min | **16.2** | **13.512 GB** | **6.19 days** **[d]** |

**Four things this table says that the `Lp = 32` one does not, each a consequence rather than a
bookkeeping change.**

1. **The pilot is 2.66× slower per step and the headline moves from 21.5 hours to 2.38 days.** The
   encoder grew 2.41× in positions (2,176 → 5,248) and the step time grew 2.52×, so the cost is
   very nearly linear in `Lp` — the geometry, not an implementation defect. §5.2 records the
   independent check: at SCMD's real cross-attention shape a `BlockMask` over the encoder buys
   1.42× on the operator in bf16 and 1.00× on peak memory, so the 341.6 ms is not a masking
   artifact waiting to be optimised away.
2. **`2.39 days` and `41.9 epochs/day` are now the *pilot's* numbers, and main's are `6.19 days`
   and `16.2`.** The same two figures moved down one tier. Any sentence elsewhere in this document
   or in the plan tree that pairs them with **main-150M** is reading the superseded table; §8, §10
   and §11 are corrected against this row rather than left to be reconciled by a reader.
3. **main-150M's micro-batch halved, 16 → 8, and that is why its peak VRAM *fell*.** The
   measurement takes the largest batch in `(32, 16, 8, 4, 2, 1)` that fits; main no longer fits at
   16. So 13.512 GB against the old 13.8 GB is not an improvement — it is the same card holding
   half as much work, and §8.1's "effective batch 64" must now be reached with twice the gradient
   accumulation on the main tier. This is the knob §2.3 said would have to move, already moved,
   and it is recorded here because a VRAM figure that falls while the model gets bigger reads as
   good news until you see the batch column.
4. **§2.3's "VRAM — not binding" is false at this geometry, and the two R4 arms cannot share the
   card.** The pilot peaks at 21.946 GB of node1's 25.281 GB (decimal GB, the unit
   `torch.cuda.max_memory_allocated` reports; 23.545 GiB), so 2 × 21.946 = 43.9 GB does not
   co-reside. §9's paired comparison therefore runs **sequentially** — ~4.8 days for both pilot
   arms — against a plan written for concurrent 21.5-hour runs. That is a scheduling fact, and it
   belongs before the days are spent rather than on day three.

Derived at this geometry **[d]**: 36.06 ex/s × (5,248 + 384) = **203k tokens/s** at 145M, against the
same 122k tok/s reference — **~1.66×**, down from 1.9×, because the encoder's share of the work grew
while the decoder's did not. The `[m]` inputs are the committed rows above; the arithmetic is
`epochs_per_day = 86,400 · batch / (ms/step × 10⁻³ × 192,836)`.

**[d]** — superseded by the row below, which is the same geometry running a different program.

#### Re-measured with the adopted stack — `node1`, 2026-08-04 (`reports/S9-M3-model.json`, `b14d2d537e3fab72`)

Same geometry, same corpus, same pass (`scmd.model.cli throughput`), each tier at **its own config's
micro-batch** rather than the ladder's free choice. What changed is the program:
`[perf].compile_model` (`torch.compile`, default mode) and `[perf].flex_cross_attention` (a
FlexAttention `BlockMask` on the decoder cross-attention) are both **ON** in
`configs/pilot40m.toml` and `configs/main150m.toml` as of that date, under the adoption rule
pre-registered at `[S9.thresholds].impl_*` before the code existed **[m]**:

| tier | params | batch | ms/step | ex/s | epoch | epochs/day | peak VRAM | 100 epochs |
|---|---|---|---|---|---|---|---|---|
| **pilot** | 47.216M | 32 | **225.533** | 141.9 | 22.65 min | **63.57** | **20.289 GB** | **1.57 days** **[d]** |
| **main** | 145.353M | **8** | **161.995** | 49.4 | 65.08 min | **22.13** | **12.609 GB** | **4.52 days** **[d]** |
| pilot, micro-16 | 47.216M | 16 | 115.806 | 138.2 | 23.26 min | 61.90 | **10.485 GB** | 1.62 days **[d]** |

**1.516× at the pilot and 1.370× at main**, with peak VRAM down 1.66 GB and 0.90 GB. Four things
this table carries that the one above does not:

1. **R4's calendar is a third shorter.** The pilot pair is **3.15 days** sequential rather than
   4.77, and main-150M is **4.52 days** rather than 6.19. §10's and §11's cost tables are restated
   against this row.
2. **Neither figure above was edited, and that is the point.** `schemas.MEASURED` now carries three
   sets of the same four quantities — the `Lp = 32` originals, the `_p4` set, and `_adopted` — each
   the provenance of a different published headline. A superseded `[m]` gains a row; it never gains
   a correction.
3. **The third row is the split the pilot run actually launches.** `configs/pilot40m.toml` ships
   §8.1's micro-16 × accum-4, and the micro-16 measurement (10.485 GB, 115.806 ms) is what
   `[S16].peak_vram_gb_max` is now pinned to at 11.533. Halving the micro-batch costs **2.6% per
   example** — a VRAM knob, not a free win, and not the 12.595 GB that had been projected for it
   (the projection was 1.20× high).
4. **§2.3's "VRAM — not binding" is still false and the arms still cannot share the card.** 2 ×
   20.289 = 40.6 GB against 25.281, so §9's paired comparison is still sequential. The speedup
   bought calendar, not co-residence.

The adoption was function-preserving by a pre-registered test rather than by assertion: flex against
the dense-mask path measures **1.276e-06** relative in fp32 at the real cross-attention shape,
against a bar of 1e-5 that is `[S9]`'s own `perm_rel_err_fp32_max` **[m]**. Two of the rule's six
conditions — the invariance suite and bitwise resume under the new path — are pre-registered and
**not yet taken**, because the passes that produce those rows do not read `[perf]`; `[S9.thresholds]`
records that openly rather than as satisfied.

---

## 6. Diffusion formulation

**Forward process** — absorbing-state (masked) diffusion in the MDLM parameterisation (Sahoo et al.,
NeurIPS 2024 — `sahoo2024mdlm`). Sample `t ~ U(0.001, 0.999)`; mask each proof token independently with
probability `t`. `TARGET` and `BASE` are never corrupted: they are clean conditioning, as in
Pythagoras-Prover's fixed input block.

**Loss** — the continuous-time NELBO reduces to weighted cross-entropy on masked positions only:

```
L = E_t E_q [ (1/t) · Σ_{i : y_t^i = <mask>} −log p_θ(y_0^i | y_t, TARGET, BASE) ]
```

over the joint `[vocab ; pointer]` space. Where a gold token is a premise reference, the gold label is
the pointer slot, not the name's text tokens.

The `1/t` weight is not a heuristic: MDLM's continuous-time NELBO is
`∫₀¹ (α′_t / (1 − α_t)) · E_q log⟨x_θ(z_t,t), x⟩ dt`, and under the linear schedule `α_t = 1 − t` of
§8.1 we have `α′_t = −1` and `1 − α_t = t`, so the weight is exactly `1/t`. One thing SCMD must check
that MDLM does not: the SUBS parameterisation relies on zero masking probabilities and carry-over
unmasking, and the reduction must be re-verified over the *augmented* `[vocab ; pointer]` output space
— in particular that no pointer slot carries probability mass for the `<mask>` symbol. That
re-verification is a committed test, not prose: S9 asserts `logits[MASK_ID] = -inf` over the
augmented space and S10 asserts carry-over never revises (the staged plan's M3 criteria).

**Tactic-granular masking.** With probability `p_tac = 0.5`, mask whole Lean tactics as units rather
than random tokens. The unit of masking is Pythagoras-Prover's (`leang2026pythagoras`, Eq. (1)):
"a whole tactic is therefore either masked in full or kept intact; partial masking inside a tactic
does not occur", which it notes is a strict generalisation of token-level masking. Tactic spans come
from the REPL's syntax tree, not regex.

**Two corrections to this paragraph's earlier form, both made 2026-08-03 and both against the
archived PDF.** (1) It read that Pythagoras "reports this is what keeps training stable on long Lean
proofs." **It reports the opposite about masking.** That phrase belongs to the paper's §2.2
*data-filtering* scheme; its Appendix C.3 derives `Var ≈ ℓ̄²·s̄·L(1−t)/t` for the tactic-level
objective and concludes verbatim: *"Tactic-based masking therefore inherits the same L- and
t-dependence and amplifies it by roughly s̄, so the instability is, if anything, more pronounced."*
Tactic granularity is adopted here for the reason §6 gives elsewhere — a tactic is the unit a
verifier accepts or rejects — **not** for stability, and R8 should read it as a variance *risk*.
(2) **`p_tac = 0.5` is SCMD's own choice and no source supports it.** Pythagoras has no
token/tactic mixture at all: Eq. (1) masks every tactic with probability `t`, the diffusion time, so
its regime is `p_tac = 1.0`. The only granularity measurement in the library
(`chao2025mdmprime`) runs the *opposite* way — sub-token masking, OWT PPL 21.52 → 15.36, past a
matched AR baseline at 17.54. `p_tac` is therefore an open P4 decision, not an inherited default,
and `[S10.thresholds]` should say so.

**Length.** Fixed `Ly = 384` with a learned `<eos>` and `<pad>` tail; the model learns to place `<eos>`.
Block diffusion (blocks of 64, AR across blocks — BD3-LM, `arriola2025blockdiffusion`) is the scale-up
path for long proofs. It is not a free one: that paper's central practical finding is high gradient
variance requiring data-driven noise schedules, and blockwise AR factorisation reintroduces
left-to-right dependence *across* blocks, which partially surrenders the bidirectional-repair property
C3 rests on. See R6.

**Sampling.** 32–64 denoising steps with confidence-ordered unmasking (top-k most-confident positions
finalised per step) — equivalently LLaDA's low-confidence remasking (`nie2025llada`), stated from the
other end; Fast-dLLM (`wu2025fastdllm`) is the reference for making this cheap via KV caching and
confidence-thresholded parallel decoding. **Watch for `<pad>`-driven early termination:** LLaDA reports
that confidence-based schedules truncate when the model is over-confident on padding, and a fixed `Ly`
with a learned `<eos>` and `<pad>` tail is exactly that configuration. Tracked as **R10**.

**Verifier-guided local repair — claim C3, operationally.** Sample a candidate, check it with
`harness.tools.ToolBus`. On failure, Lean returns an error *position*; map it to the enclosing tactic
span, re-mask exactly that span, and re-denoise conditioned on the surviving proof and the error
message. Iterate up to `r = 4` rounds. This is the same forward process, not an extra corrector model —
Diffusion-Proof needed a separately fine-tuned dLLM-Corrector-7B for the equivalent capability, and
Baldur (`first2023baldur`) likewise needed a separately fine-tuned repair model. The claim is the
*absence of a second model* and the *locality of the edit*, not that AR provers cannot repair (they
can; see §1 C3).

---

## 7. Data pipeline

```
mathlib4 v4.31.0
   │  (1) declaration extraction — ToolBus, per-file environment
   ├──► (name, statement source, proof source, syntax tree, file, namespace, date)
   │  (2) canonicalisation — simp → simp only [deps], REPL-verified   (§3.1)
   │  (3) dependency extraction — source-level identifiers, resolved against the environment
   │  (3b) hypothesis-style premise rendering — the verified ladder  (§7.1)
   │  (4) distractor sampling — three tiers + paraphrase             (§7.1)
   │  (5) randomise slot names; shuffle BASE; sample K per example; tokenize
   └──► training shards on /data
```

Steps 1–3b run once (hours, CPU-parallel over 24 cores; the rendering pass measured **49.4 min**
at 20 workers on node1 **[m]**). **Steps 4–5 run every epoch** — see §7.2.

### 7.1 Distractor sampling is the whole experiment

If distractors are uniform draws from 186,442 names, a topology lemma sits beside a `Nat` goal and the
model learns a shallow topic filter, not proof combinatorics. **This is the single largest risk to the
validity of the result.** The cost of getting it wrong has been measured in an adjacent setting:
GSM-NoOp (`mirzadeh2025gsmsymbolic`, ICLR 2025) adds a single *"seemingly relevant but ultimately
inconsequential"* clause to a grade-school problem and loses **up to 65%** of accuracy across
state-of-the-art models. That result is about models meeting distractor pressure at *test* time;
SCMD's answer is to make it the training signal. It is also why a good SCMD score under distractors
is not by itself evidence of reasoning — it is in-distribution by construction (§7.2), and the
ablations that carry weight are R1's deps-removed collapse and the `novel_premises` split (§7.3).

**EVERY SLOT CARRIES A TRUE STATEMENT (v1.2, 2026-08-01).** This is the constraint the tier design
is built under, and v1.1 violated it. Three tiers, mixed on a curriculum, plus one transformation of
the gold slot that is not a tier at all:

| tier | source | purpose |
|---|---|---|
| `random` | uniform over the library | easy negatives, teaches basic filtering |
| `sibling` | same file / same namespace — **but see the amendment below: this document defines the tier twice, incompatibly** | shared vocabulary, no topic shortcut |
| `retrieval-hard` | top-scoring non-dependencies under BM25 over statement text | *looks* applicable |

| transformation | source | purpose |
|---|---|---|
| `paraphrase` | the gold premise, restated in a verified-equivalent form and presented *instead of* it | the premise must be recognised through its type, not its surface form |

Curriculum over the run: mixture weights anneal from `(0.70, 0.25, 0.05)` to `(0.10, 0.25, 0.65)`,
with the `paraphrase` rate a separate knob annealed from `0.00` to `p` over the same schedule.

**Amendment (v1.2, forced by S8b's RED `assemble.tier_mix_maxdev`): a mixture specified as a
*fraction of K* is only satisfiable by pools that scale with K, and `sibling` is the one tier that
does not.** This section defines the tier twice and the two definitions are different tiers. The row
above says *"same file / same namespace"* — a **locality predicate**, whose pool is one file and is
therefore O(1) in K. The precedent paragraph below maps it to DPR's type (3), *"positive passages
paired with other questions"* — **gold-of-other-queries**, whose pool is the entire cited-premise
universe (110,181 names) and is unbounded in K. `scmd/data/distractors.py` asserts both in one
docstring sentence, which is how the contradiction survived.

The demand is linear in K and the supply is not, so the endpoint cannot be met at `K = 64`. Measured
over `corpus_v2`'s 5,392,230 distractor slots **[m]**: demand **0.250196**, realised **0.211033**
after S8b repaired the module lookup (the shortfall was 0.0562 before it and is **0.0390** after),
and the widest legal reading of *"same file / same namespace"* ceilings at **0.233219** — a floor of
**0.016977** on the miss, 4.1× the gate's own budget. **No correct implementation clears it**, which
is why `assemble.tier_mix_maxdev` stays RED and is a fact about mathlib rather than a gate to widen;
the gate on *us* is `assemble.mixture_vs_achievable_maxdev`, which asks whether the sampler delivered
what its pools offered, and reads **0.0 exactly** over the same 5.39M slots **[m]**.

Which definition §7.1 means is a **specification decision, and it is not taken here.** The DPR
reading dissolves the shortfall by construction and forfeits *"no topic shortcut"*, which is the
tier's stated purpose. A middle reading — the target's module **unioned with the modules it imports
directly** — keeps locality and raises the constant: mathlib's import graph has 24,844 Mathlib→Mathlib
edges over 8,169 modules, a mean out-degree of **3.04**, so the neighbourhood is ~4 modules and is
*still* O(1) in K — it does not "scale with K", and any claim that it does belongs only to the DPR
reading — but ~4 × 15.7 cited premises is ~63 against a ~15.4-slot demand at `K = 64`, so the
constant clears where one file cannot. Its cost is measured elsewhere in this section: gold
dependencies lie in the target's import closure *by construction*, so widening `sibling` to that
neighbourhood puts the tier exactly where usable-but-uncited alternatives concentrate — the
`qu2021rocketqa` false-negative surface below. That lands on §9's premise precision and on how R2 is
read, never on sufficiency. The ladder and its arbiter are pre-registered in `[S8b]`
(`sibling_scope_ladder`) so the rung is taken by rule rather than after seeing which one clears.

(v1.1's endpoint gave the withdrawn tier 0.30 and `retrieval-hard` 0.35; the withdrawal reallocates
that mass to `retrieval-hard`, whose endpoint nearly doubles — which is why `qu2021rocketqa`'s
false-negative rate and GAP-M2-002's head-vs-tail question now carry roughly twice the weight they
were measured under. The move from four tiers to three is also a **non-additive schema change**:
`DISTRACTOR_TIERS` and the curriculum endpoints are S0-frozen constants whose checker hard-fails on
any other arity, so S7b carries a deliberate SHARD/CONFIG major bump and readers refuse the old
shards rather than misread them. `p`'s endpoint is pre-registered against measured supply — see the
correction below — not chosen free.)

#### Why v1.1's `near-miss` tier was withdrawn

v1.1 specified a fourth tier — *"a true dependency, syntactically mutated: `≤`↔`<`, swapped
arguments, dropped or weakened hypothesis"* — whose slots were **false statements**, accepted only
if the REPL confirmed they were *not* provably equal to the original. It was built and measured at
S7 (128,911 verified mutants over 45,300 premises, 69.7 REPL-hours) and then withdrawn. Three
reasons, in ascending order of severity:

1. **The deployment distribution has no false premises.** At inference `BASE` comes from a retriever
   over a *proved* library, so every candidate is true. A tier whose distractors are false offers a
   shortcut — reject the one that looks wrong — that deployment never offers, so the discrimination
   trained is not the discrimination needed. This is R2's concern in a form §7.1 measured lexically
   (`bm25.discriminability_gap`) and did not measure at all here.
2. **A false statement has no slot semantics.** Non-theorems do occur in Lean practice — `by_contra`,
   `suffices`, a `sorry`-backed conjecture — but always in a **structural role**, never as an
   unmarked entry in a premise list. There is nothing a false unmarked premise corresponds to.
3. **Under a hypothesis-style substrate it is exploitable, and it corrupts the gate.** If `BASE` is
   presented as hypotheses (§3, and see the substrate note below), a false premise lets the model
   derive `False` and close *any* goal — a uniform strategy that scores on verified pass@1 without
   doing premise selection at all. R4 is decided on verified pass@1, so this is not a data-quality
   issue but a threat to the instrument.

The acceptance test was also inverted relative to its own precedent, which should have been the
warning. Alchemy (`wu2025alchemy`) performs the same operation on the same object and keeps the
mutants that **remain provable**; v1.1's near-miss kept exactly the ones that did not.

The evidence for all of this is the S7 bank itself, and it is kept rather than deleted. Two figures
from it **[m]** carry the argument: `nearmiss.per_example` reached **1.776** against a pre-registered
3.0, and the realised endpoint mixture gave the tier **0.038** against a nominal 0.30 — because a
mean of 2.6 dependencies per target cannot fill ~18 near-miss slots at `K = 64`. Under the strict
reading — a mutation of *this* target's own dependencies, which is what made the tier hard — those
numbers are unreachable in principle rather than under-delivered.

#### `paraphrase` replaces it, and inverts the check

A paraphrase is the gold premise restated so that the two are **provably equivalent**, presented in
place of the original. It is *not* a distractor: the label still points at one slot and there is
still one right answer, which is deliberate — pretraining assumes a unique preferred solution to a
problem, and accepting-either belongs to a later finetuning step with a Lean reward, not to the
pretraining objective. What it tests is the real retriever failure: `le_antisymm`,
`PartialOrder.le_antisymm` and `antisymm` are one fact wearing three faces.

The machinery is the one already built — S7's side 3 proves `mutant ↔ original`, and the paraphrase
tier is that verdict **inverted**: what side 3 rejected is what this tier keeps. S7 measured 2,253
pairs the battery proved equivalent outright, and a further 5,814 that survived only because
`arg_swap` exchanged the operands of a *symmetric* relation (`=`, `≠`, `≡`) and proving
`a = b ↔ b = a` needs `eq_comm`, which is not a default simp lemma **[m]**. Both populations are
paraphrases; under v1.1 they were contamination.

**The certified supply is the 2,253, and the two populations are not interchangeable (v1.2
correction).** Side 3's verdict on the 5,814 is precisely that the battery could **not** prove them
equivalent — they are certain by inspection (a symmetric relation with operands exchanged) but
carry no REPL certificate, and S7b's acceptance clause is *every paraphrase REPL-proved equivalent
to its original*. They enter the tier only through their own certificate pass (`eq_comm`-shaped,
cheap, unrun), so until that runs the measured supply is **2,253 pairs over 45,300 mutated
premises**. Three consequences, each pre-registered before `paraphrase.py` exists rather than
discovered after it ships:

- **Supply bounds `p`, and the binding number is citation-weighted coverage, which is unmeasured.**
  A certified pair is reusable across every example citing its premise, so the reachable
  `paraphrase` rate is the citation-weighted fraction of premises carrying a certificate — not
  2,253 over the corpus size. That coverage is measured first and `p`'s endpoint pre-registered
  against it; a nominal `p` above measured coverage is GAP-M2-004's arithmetic ("unreachable in
  principle") repeating one tier over. Alchemy's 6M is not a counterexample: it counts mutants
  that stay *provable*, not certified-equivalent restatements of *cited* premises, so it licenses
  operator extension, not the assumption that supply is already sufficient.
- **The certificate's provenance is a selection effect and must be reported.** Every certified
  pair is, by construction, one the battery (`rfl … simp simp_all exact?`) closed — an equivalence
  within reach of ambient automation. Report the split by **closing tactic**: a tier dominated by
  `simp`-closable equivalences trains a discrimination one admissible token can bridge. Report the
  **per-operator mix** for the same reason: the supply is dominated by `arg_swap` on symmetric
  relations, which stamps a type-level signature — operands in the unusual order — on exactly the
  slots that carry the transformation. That is GAP-M2-003's hazard moved from the name to the
  type, and no name randomisation removes it.
- **Label validity — the sharpest clause in the tier.** Equivalence preserves *provability*, not
  the proof term: the gold proof `π` was written against the original's syntactic form, and a `rw`
  or `simp only` step that cared about that form can fail against the paraphrase for exactly the
  reason substitute-back is rejected below. So *presented instead of it* is licensed per instance,
  not per tier — every emitted example whose gold slot holds a paraphrase has `π` **re-elaborated
  against the paraphrased slot** before it becomes a label (`paraphrase.label_valid_frac`,
  pre-registered; a failing pair is repaired through its equivalence certificate or not used on
  that target). The instrument is the one GAP-M2-008 already requires — gold proofs re-elaborated
  against hypothesis-style targets — so the two measurements share one harness and one stage.

**Precedent.** DPR (`karpukhin2020dpr`) reaches the same conclusion for dense retrieval — "how to
select negative examples is often overlooked but could be decisive" — and uses three tiers that map
almost one-to-one onto the first three above: Random, BM25 ("top passages returned by BM25 which don't
contain the answer but match most question tokens"), and Gold (positives of *other* queries ≈ our
`sibling`). BM25 itself is Robertson & Zaragoza (`robertson2009bm25`).
*(v1.2: **this "≈" is the second of the two incompatible definitions** the amendment above names.
DPR's type (3) draws from the whole positive universe and is unbounded in K; the tier table's "same
file / same namespace" is a locality predicate bounded by one file. The mapping is a fair reading of
DPR and an unfair reading of the row above it, and GAP-M2-012 is the measured consequence.)*

The `paraphrase` transformation has a direct precedent, and after the v1.2 withdrawal it is no longer
an inverted one: Alchemy (`wu2025alchemy`) mutates each mathlib statement using another mathlib
theorem — `rw` for an equality or `iff`, `apply` for an implication — and keeps the mutants that
*remain provable*, taking the library from 110k to 6M theorems. That is the same operation with the
same acceptance test as `paraphrase`, at a scale which says the supply is not the binding constraint.
It was also the sharpest argument against v1.1's near-miss tier, and was read the wrong way round:
"six million syntactically-mutated mathlib statements that are all still true" was taken as the
danger to guard against rather than as the resource to use.

The two DeepSeek-Prover checks (`xin2024deepseekprover`) specified in v1.1 lose most of their reason
to exist with the false-mutation tier. *Hypothesis rejection* — attempt `… : False` from the slot's
own binders — was there to catch a dropped or weakened hypothesis leaving an inconsistent set that
is vacuously true; no operator now weakens a binder, but the check is **retained** and stays
pre-registered, because a paraphrase whose binder set is inconsistent is still a degenerate fact in
a slot, and because it is the one guard that would catch a future operator reintroducing the
failure. *Proving the negation* is withdrawn with the tier it served: it turned "the battery did not
close it" into a certificate for a statement asserted to be **false**, and no slot is now false.

**Two cautions on `retrieval-hard`.** First, BM25 is lexical, and Lean statements are short,
symbol-dense, and share heavy boilerplate (`{m n : ℕ}`). Two statements can be semantically
near-identical with disjoint surface tokens, or share many tokens while being unrelated — so a purely
lexical tier may be *easier* than intended rather than harder. Default `k1`/`b` are tuned for prose
and should be re-tuned or at minimum reported; note that the interactive-theorem-proving precedent for
lexical filtering, MePo (`meng2009relevance`, in Sledgehammer since 2009), scores a fact by matched
symbols over *total* symbols, which is `b = 1` rather than the prose default, and weights by symbol
rarity — idf arrived at independently from the ITP side. If the tier proves weak, add a
dense-retrieval tier (cf. REAL-Prover's LeanSearch-PS, `xin2025realprover`, or Magnushammer's
SELECT→RERANK, `mikula2024magnushammer`).

Second, and less obvious: a top-scoring **non-dependency is not a non-premise**. It is a name this
proof did not cite, which is not the same as a name no proof of this target could use — mathlib
routinely carries several routes to one fact, and the lexical top-k is exactly where the siblings
sit. RocketQA (`qu2021rocketqa`) hand-checked this construction in open-domain QA and found *"70% of
[top-retrieved unlabelled passages] are actually positives"*. Sufficiency is unaffected: adding a
usable premise cannot falsify `gold_deps ⊆ BASE`, so the guarantee of §3 and the shard's
`sufficiency_frac = 1.0` stand. What it lands on is §9's **premise precision**, which is scored
against the gold dep set — a model that selects a working alternative and produces a verifying proof
is counted as imprecise. Since R2's detection is "near-100% premise precision with low pass@1", the
rate matters for reading R2 at all. The specified treatment — **deferred to S16, sampled per `k1`
alongside GAP-M2-002's `k1`/`b` re-decision against verified pass@1** — is to sample it
and report it, not to filter on it: removing every retrievable alternative would make the tier
easier in the one direction this section already worries about. The instrument is already built and
needs no model, unlike RocketQA's cross-encoder — run the equivalence battery on `TARGET` with the
distractor substituted for the gold premise, and a success is a demonstrated false negative.

Also mandatory: **shuffle `BASE` per example** (else the pointer head learns position priors — true
dependencies must be uniform over slots) and **vary K per example**, `K ~ U{8, 16, 32, 64}` with padding,
so the model generalises across `BASE` sizes rather than overfitting one arity.

**`K ~ U{8,16,32,64}` is a claim about the DRAW, and the arity the model sees is a different
distribution — one this document can write down (v1.2, measured at S8b).** §3's sufficiency
guarantee is not negotiable: `gold_deps ⊆ BASE` for every example, so a target with 9 dependencies
cannot be presented at `K = 8`. The draw is therefore *raised* to the smallest rung that fits, and
the realised law follows in closed form. Writing `a = P(|gold| ≤ 8)`, `b = P(8 < |gold| ≤ 16)`,
`c = P(16 < |gold| ≤ 32)`, `d = P(|gold| > 32)` over the emitted corpus **[d]**:

```
P(K=8) = a/4      P(K=16) = (a+2b)/4      P(K=32) = (a+b+3c)/4      P(K=64) = (1+3d)/4
```

— because a class-`j` example is raised exactly when the draw falls below its rung, which happens
with probability `j/4`. Two consequences that are not bookkeeping:

- **The realised arity cannot be uniform while the guarantee holds, and its deviation from uniform
  is fixed by one corpus property.** The `K = 8` bucket's deficit is `P(|gold| > 8)/4` and is the
  largest deviation for any steeply-decaying tail (mathlib's: `2·P(>16) = 0.0219` against
  `P(>8) = 0.050452`, so `K = 8` wins with 2.3× margin — but the maximum is a max over all four
  expressions, not a theorem about `K = 8`, and a flatter tail would move it to `K = 32`).
  Measured on `corpus_v2`: predicted maxdev **0.012613** against a realised **0.012705** **[m]**,
  and predicted 2,986 raises against 3,006 **[m]** — 0.66%.
- **The same law explains why the pre-join corpus looked fine.** On `corpus_v1` the tail is
  `P(>8) = 0.015462` **[m]**, so the law predicts **0.003865** and S8 measured **0.003869** **[m]**
  — agreement to 4×10⁻⁶ on a second population. GAP-M2-001's bank join raised the tail 3.26× and
  the deviation followed it. Nothing about the sampler changed between the two, which is the point:
  a bound written against uniformity was never measuring the sampler, in either direction.

The design question this leaves open is **§5.2's, not §7.1's** — whether `K_MAX` should be 64 at
all given that ~1.6% of targets are forced to the top rung — and it is answered against verified
pass@1 at S16. Truncating `BASE` to hold the draw would make §3's guarantee false, which is the one
promise the task makes, so it is not among the options.

**And randomise the names (v1.2, 2026-08-01).** Every `BASE` slot carries a *randomised,
Lean-conventional* name rather than the premise's real one. Statement names must not be memorisable;
only *tactic* names are, because they are the language's fixed vocabulary. The task §3 poses is the
combinatorial one — selection and arrangement over a finite presented set (C1) — and a model that has
learned `le_antisymm ↦ its statement` is solving an easier problem, with a route to the right slot
that does not pass through the type. §5.3's claim that "the only route to the right slot is through
the type" is a design intent in v1.1 and a structural fact in v1.2.

This **turns an ablation into the default.** §9's `opaque_names` arm existed to *measure* how much
the model leans on name recall, with a pre-registered tolerance of a ≤ 25% drop. Randomising by
construction makes that arm the baseline, and the informative arm inverts: it becomes *real* names,
measuring what memorisation would have bought. R1 stops being a risk to check for and becomes one
the data cannot express.

Stated precisely: what the data can no longer express is the *memorisation channel* — no training
instance associates a real mathlib name with its statement. The **bypass channel is untouched**: a
hypothesis-style proof can still cite a global constant it never saw named, `import Mathlib`
resolves it, and only §3's admissibility stage rejects it (the withdrawal below). So R1's ablation
pair inverts (§9) while the admissibility check becomes load-bearing for R1 as well as R7, and §9
reports the admissibility-rejection rate rather than folding it silently into pass@1.

`scmd.tok.render.render_proof(ids, base_names, …)` already takes the name list as a parameter, so
what the model sees and what the verifier receives are separable with no new machinery.

**The verification substrate is hypothesis-style** — `theorem τ (p₁ : β₁) … (p_K : β_K) : … := π`
(v1.2, 2026-08-01). The premise the verifier sees IS the one the model was shown, so `paraphrase` is
sound by construction, and it is C1 stated literally. The alternative, substituting the real name
back before elaboration, leaves M1 untouched but is unsound with `paraphrase`: the slot text and the
substituted lemma differ syntactically, and `rw` cares about argument order.

**Two properties this choice was made on do not hold, both measured 2026-08-01** and pinned as
probes (`references/lean/notes/hypothesis-style.md`). The claim that *admissibility becomes
structural rather than a lexer's job* is **withdrawn**: a hypothesis-style proof can ignore every
slot and cite the global constant, and Lean's only complaint is an unused-variable warning **[m]**.
It cannot be otherwise — elaborating a slot's own type requires `import Mathlib`, which is the same
scope that makes every mathlib lemma reachable by name — so §3's admissibility check stays exactly
where it was. And **a hypothesis cannot be universe-polymorphic**: a universe parameter is rigid
inside its own declaration, so the same premise applied at `Type 0` and at `Type 1` in one term
elaborates cleanly as a global constant and fails as a binder **[m]**. A target whose gold proof
needs that cannot be expressed in hypothesis style at all. **The rate is unmeasured**, it cannot be
estimated from the rendering pass, and it is the measurement that would send the substrate back to
substitute-back: the gold proofs re-elaborated against hypothesis-style targets. That measurement
is **owned** — it is S7b's remaining blocker (GAP-M2-008, risk R12), its gate key is pre-registered
before it runs, and its harness is shared with `paraphrase.label_valid_frac` above. The same pass
settles three subsidiary questions: whether `rw` fires through a binder; whether instance
resolution scales through them — probed 2026-08-01, an explicit class binder `(p : Fintype α)`
**is** a local instance and synthesis finds it (`K-an-explicit-class-binder-is-a-local-instance`
**[m]**, refuting this document's earlier draft of the risk), so the open question is not
reachability but `maxSynthPendingDepth 3` behaviour with 64 slots' worth of candidates in one
scope — and whether GAP-M4-001's occurrence filter can do the binder-name substitution at all.

**Measured, 2026-08-02 — the fork clause FIRED** (`reports/gaps/S7b.json`; artifacts
`goldhyp_v1` on node1; both keys pre-registered at `b9cdea8` before the harness existed). Over a
1,500-target stratified sample elaborated in the S3-oracle scope, where the same proofs score
1.000: gold re-elaboration **0.0721** (107/1,485) against `hyp_gold_elab_frac_min = 0.95`, and
the gated universe-rigidity class alone **0.6633** against its 0.01 bound **[m]**. The rigidity
is broader than the two-universe corner above: a slot's universe parameter is rigid against
*every* target universe and every concrete level, and keeping the printed universe names instead
of renumbering recovers nothing — zero verdict flips **[m]**. Two further substrate facts arrived
with it: a `def` premise bound as a hypothesis is an **opaque variable**, not the definition
(112 of 1,378 failures), and the bank's root-scope rendering guarantee does not transfer into the
header environment. The harness is exonerated: the control arm — real names as binders, proof
byte-unmodified — fails the same way at 85% universe-class, and the harness's own class is
**0.0155** **[m]**. The subsidiaries resolved along the way: `rw` fires through a binder when
universes permit (motive class 0.152 — form-sensitivity, not absence), instance resolution is a
non-problem at these K (16/1,378), and the occurrence filter held. The full 134k pass was
deliberately not run — the protocol conditions it on a clean sample. **The fork is open and this
document does not take it**: substitute-back does not face the rigidity (a global constant
instantiates freshly per use) but forfeits `paraphrase` (R12) — a fork, not a fix — and
`paraphrase.py` stays unwritten until the substrate is re-decided.

**The fork has a measured candidate (2026-08-02): minted private globals.** The rigidity is the
type theory, not the rendering — *"there are no universe binding operations, so all variables are
free"*, and polymorphism is quantified only *"at the point of definition"* (`carneiro2019leantt`)
— so the fix was always to make the slot **be** a declaration: each slot becomes
`private noncomputable def <name>.{u,…} : <slot text> := <witness>` in a prelude before the
target, witness `@real_name` for a verbatim slot (the bank's defeq check reused as a proof) or the
pair's equivalence certificate for a `paraphrase` slot. Probed against live Lean
(`references/lean/notes/minted-globals.md`, registry now 46): the exact shape that fails as a
binder elaborates **clean** when minted, used at two universes and a concrete type in one proof
**[m]**; a minted paraphrase behaves as its *stated* form and not its witness's — `rw` fires on
the paraphrase's form and refuses the original's **[m]**, which is the soundness property
demonstrated; cost is a wash (0.919 s vs 0.903 s at K=59, and a 64-slot minted prelude emits
**zero** warnings against the binder telescope's 64 **[m]**); the fallbacks are closed by
measurement, not assumption (a section variable is *identically* rigid; a `let`-slot leaks its
name into the goal statement). Builder rules that fell out, each pinned: uniform
`private noncomputable def` (`theorem` demands a Prop and the bank does not record Prop-ness); the
type ascription is what carries soundness; universe lists declared explicitly and derived
mechanically from the rendering; class-typed slots mint with the `instance` keyword — a
class-typed *binder* was a free local instance, a class-typed minted `def` is invisible to
synthesis **[m]**; `name_collision_max = 0` already covers minted names. The precedent
trail, read at corrected strength (the notes carry the verbatim sources): Duper instantiates
*"the same fact multiple times with different universe levels"* per use — possible only because
the premise stays a declaration-level polymorphic constant, though per-use instantiation is its
*fallback* where monomorphisation cannot apply, and its Skolems are internal clause symbols, never
environment declarations (`clune2024duper`); the minting precedent proper is the pinned toolchain
itself, which mints private universe-polymorphic theorems dynamically (`Lean.Meta.mkAuxLemma`,
v4.31.0 `src/lean/Lean/Meta/Tactic/AuxLemma.lean:43`); and the one ML-proving system that reifies
premises into the checked artifact reifies them as named file-scope globals, never binders
(`wang2023legoprover`). The hammer tradition's only other moves each fail one of this section's
two constraints: monomorphisation, *"sound … incomplete"* (`qian2025leanauto`), whose *"nonmodular
nature makes it unsuitable for some applications that need to export an entire polymorphic theory
independently of any conjecture"* (`blanchette2013enctypes`) — this substrate is such an
application; and universe erasure, which lean-auto implements as a *sound* translation into an
ATP's logic — unavailable here because SCMD's substrate IS the final kernel check and a
`GLift`-wrapped premise is not the premise the model was shown, an inference this project draws,
not a claim the paper makes. **Three residuals keep this a
candidate rather than a decision**: the def-premise class dissolves in *legality* but not
*direction* (goals spell the real name, and `simp [slot]` does not reach a real-name-headed goal
**[m]** — some share of the 112 persists), the scope-transfer class is untouched, and the
population-scale interaction is unmeasured. What separates candidate from substrate is one run:
**the 1,500-target sample under a minted builder, its bar pre-registered before it runs** — same
harness, same strata, same discipline that fired the fork.

**Measured 2026-08-02, after the candidate paragraph above: the fork is not the live question,
because BOTH substrates fail a population the GAP-M2-008 sample could not contain.** The sample
bound gold deps only (`goldhyp.build_case` binds `row["deps"]` and nothing else), so it carried
**no distractor slots** — ~2.6 gold slots per instance against the `K = 64` this section poses —
and gold deps are inside their own target's import closure by construction. But an instance is
verified in the target's **header environment**, and the bank above was rendered in the **root**
`import Mathlib` scope: a premise whose defining module is outside the target's closure cannot be
*named* there at all. Over 5,000 targets on node1 (`tools/measure/slot_closure.py`, visibility
computed through the module system's `public import` re-export semantics), the fraction of drawn
premises nameable in the target's header env **[m]**: gold **0.9977** (the control — a proof cites
what its own file imports, which is what validates the instrument), `sibling` 0.9974,
`retrieval-hard` **0.6486**, `random` **0.1794**; as a binder *type* instead of a minted witness
the same tiers read 0.9869 / 0.9778 / 0.7444 / 0.2726 **[m]**. At `K = 64` under the
`(0.10, 0.25, 0.65)` endpoint, P(every slot usable) is **2.4 × 10⁻¹³** minted and
**7.9 × 10⁻¹⁰** hypothesis-style **[d]** — the fork chooses between ten and thirteen orders of
magnitude below usable. The live question is therefore **what scope an instance is verified in**,
and neither fork branch asks it; the options (verify in root scope, restrict tier draws to the
target's closure, synthesise per-instance headers) are priced at S7c before any substrate re-run.
`[S7c]` pre-registers `slot_closure_per_example_usable_frac_min = 0.99`, derived from §3's
sufficiency guarantee rather than from the measurement — an example whose slot cannot be named
where the verifier elaborates is an example that cannot be verified, the same argument that drops
GAP-M2-001's blocks rather than emitting them. One hazard this scoping question does *not* carry:
the minted substrate unions each witness's axiom closure into the target's, and the whole cited
universe is measured clean — 110,181 of 110,181 premises have closures inside
`{propext, Classical.choice, Quot.sound}`, no `sorryAx`, no `native_decide` axiom **[m]**
(`tools/measure/premise_axioms.py`, node1, 95 s).

**The rendering it needs does not exist yet, and that is a larger obstacle than the token budget
(GAP-M2-006).** A hypothesis needs the fully-explicit form, and `Lp` re-derived on node1 clears the
0.90 gate first at `Lp = 128` **[m]** (0.9337 of distinct premises at ms16k, 0.9649 weighted by
citation) against the source signature's 0.928 at `Lp = 64` — so `Lt + K × Lp` goes 4,224 → 8,320
tokens/example, 3.83× what §5.4's throughput table was measured at. But the stored `pp_type` is not
re-parseable as a binder type at anything like the rate this assumes: **6.7%** of cited premises
elaborate as `example (h : pp_type) : True := trivial`, and **43.5%** once the universe variables
they mention are bound **[m]** — a floor rather than a converged figure. The structural cause is
§7's own lesson one layer up: a mathlib source signature is not self-contained (7.7% elaborate
standalone **[m]**), and neither is its pretty-printed type, which is printed relative to whatever
namespaces were open where it was elaborated. `pp.fullNames true` removes that dependence at a mean
of 106.4 tokens against 63.1 **[m]**. And hypothesis-style requires `K` premises from `K` *different
files* to be simultaneously well-formed in one scope, which is strictly harder than the per-file
context chain S7 built for its bank.

**The rendering now exists** (`scmd/lean/hypo.py`, 2026-08-01), and the fix was not the one that
paragraph expected. `pp.fullNames` is unnecessary: Lean's pretty-printer shortens names *against the
open scope*, so a type re-printed in the **root scope** after `import Mathlib` is printed with names
that resolve in the root scope — the same scope that parses it back. Measured over 150 cited
premises, root-scope re-printing takes standalone elaboration from 0.450 to **0.807** at 70.4 tokens
against 60.6, and adding `pp.fullNames` on top of it changes the rate to 0.783 — i.e. by nothing
**[m]**. The 106.4-token figure above was `pp.fullNames` *plus* `pp.universes`; it is the universes
that cost.

The remaining ~19% is not one problem, so the rendering is a **ladder** of five pretty-printer option
sets — root scope; coercions and field notation written out; `pp.analyze`; `pp.analyze` with
instance checking; `pp.explicit` — and each rung's output is **verified before it is accepted** by
elaborating `noncomputable example : βᵢ := @name`. That check is *definitional equality*, not
parseability: it asks whether the premise's own constant inhabits the rendered type, where the
weaker `example (h : βᵢ) : True := trivial` asks only whether `βᵢ` is *a* type and lets a dropped
coercion or a shadowed rebinding through. `pp.explicit` is last because it is the most reliable
rendering and the least usable one — mean 518 tokens against the first rung's 70 **[m]** — so
coverage and length are reported as separate gates, and the second is the binding one.

**That measurement has now run, and it is green** (`reports/S7b-M2-dataset.md`): over all 110,181
cited premises on node1 the ladder reaches **0.992639** standalone against the pre-registered 0.99,
0 chunks failed, 49.4 min at 20 workers, and K premises from K *different* files render jointly in
one scope at **50/50 for K = 64** **[m]**; realised rung mix root 0.860, fix 0.041, analyze 0.051,
analyzeI 0.024, explicit 0.024 **[m]**. Two scope notes travel with the joint figure: it is
elaboration of the assembled signature, not a per-slot defeq — a slot defeq alone and silently
wrong beside 63 others is caught by the standalone gate, not this one — and it ran with neutral
`scmd_p{i}` binder names, so the randomised-name interaction (collision between slots, shadowing a
constant used in another slot's type, colliding with a universe variable) is gated by the
randomiser's own checks at S7b, not by this pass. GAP-M2-006 is closed, and GAP-M2-001's fix
arrived as a side effect: 9,263 of the 9,328 typeless premises rendered with a type Lean confirmed
(0.9930 **[m]**), leaving only the join in `scmd/data/build.py`.

`Lp` stays **not frozen** and the corpus **not rebuilt**, for three reasons that are no longer the
rendering: the §5.2 fork (accept 8,320 / cut `K_MAX` / move the gate — S9's entry criterion),
**GAP-M2-008** (the substrate's decisive measurement, above), and the `paraphrase` half of
`[S7b]`'s gate, which must be pre-registered before `paraphrase.py` exists. §5.4's ms/step,
epochs/day and peak-VRAM figures were superseded twice and **have now been re-measured** at P4
(2026-08-03, node1) against the `Lp = 80` the pretraining corpus ships; §5.4 carries both rows.

Hypothesis-style is also what makes reason 3 above bite, which is why "every slot is true" and
"names are randomised" are one decision rather than two.

### 7.2 Distractor resampling relaxes the data ceiling

§2.3 caps the model at ~158M from 31.6M unique tokens. That bound is conservative here. Re-drawing
distractors every epoch means the theorem repeats but *the instance does not*: the number of distinct
`BASE` sets per target is combinatorially large, and the discrimination problem is fresh each epoch.
Nothing in the corpus repeats verbatim except the target statement and its gold proof.

*(v1.2 tightens this and moves it outside its evidence at the same time: with slot names randomised
the surface repeats even less — but `R_D*` was fitted on **verbatim-repeated** data, and per-epoch
distractor resampling plus name randomisation is a data-**augmentation** regime that neither
`prabhudesai2025diffusion` nor `muennighoff2023scaling` measured. That direction favours C2
informally and weakens the fits' authority over it formally — a third limit to read beside the two
below.)*

Per epoch the model processes 182,250 × 2,560 = **466.6M token-presentations** **[d]**; the 100-epoch run
is 46.7B. Total training cost ≈ **1.33e19 FLOPs** **[d]**. For calibration, the Prabhudesai et al.
crossover `C_crit ≈ 192 · U^2.174` at U = 3.16e7 gives **≈ 3.9e18 FLOPs** **[d]** — the planned run sits
**~3.4× past the predicted point where diffusion overtakes autoregression** at this corpus size.

*Provenance of that constant, since it is easy to mistake for an error.* `prabhudesai2025diffusion` §3.3
reports the log-log fit `log₁₀(U) = 0.460 · log₁₀(C) − 1.050`, hence
`C_crit(U) = 2.12 × 10^1.956 · U^2.174`, and `2.12 × 10^1.956 = 191.6` with **U in raw tokens** — so 192
is the paper's own constant, not a rescaling. Re-derivation:
`log₁₀(C) = (log₁₀(U) + 1.050)/0.460 = 2.174·log₁₀(U) + 2.283` → `C = 10^2.283 · U^2.174 = 191.7 · U^2.174`.
Then `192 × (3.16e7)^2.174 = 3.87e18` and `1.33e19 / 3.87e18 = 3.44`.

> **The arithmetic above was superseded in both of its inputs, and both are now settled (v1.2,
> 2026-08-03).** 182,250 was the v1 parse count; GAP-M2-001's join landed at S8b and the shipped
> shard is **`corpus_v2`, 192,836 examples**. And 2,560 tokens/example was `Lp = 32`; `Lp` is
> resolved at **80**, so an example is `Lt 128 + K·Lp 5,120 + Ly 384 =` **5,632** tokens. (The
> hypothesis rendering clears its own gate at 128, for 8,704 — that is the verifier-facing surface
> and belongs to the finetuning corpus, §5.2.) Re-derived **[d]**:
>
> ```
> presentations/epoch  192,836 × 5,632   = 1.086e9      (was 4.666e8, ×2.33)
> 100-epoch run                          = 1.086e11     (was 4.666e10)
> total training cost  1.086e11 × 2.85e8 = 3.10e19 FLOPs
> C_crit multiple      3.10e19 / 3.87e18 = 8.0×         (was 3.44×)
> ```
>
> **The 2.85e8 FLOP/presentation is recovered, not recomputed, and that is stated rather than
> hidden.** The original pair prints its result and not its formula, so the constant here is
> `1.33e19 / 4.666e10 = 2.850e8` — the value the superseded line must have used. Carrying it forward
> assumes the per-presentation cost is unchanged by the geometry, which is very nearly right and not
> exactly right: `Lp` grows the encoder's share of the work, and §5.4's measured throughput fell by
> less than the token count rose (2.52× step time against 2.33× presentations). So **8.0× is a
> floor on the multiple under the stated assumption**, and anyone republishing it should re-derive
> the constant from §5.4's measured ms/step and node1's 161 TFLOPS rather than inherit it.
>
> The direction is what the superseded box predicted: cost rises and the run moves *further* past
> the crossover. Read it with §7.2's own two limits — `C_crit` is a validation-loss crossover and R4
> is verified pass@1, and the fits are natural-language.

**Two limits on how much this predicts.** `C_crit` is defined by equal **validation loss**, whereas the
R4 gate is **verified pass@1** — crossing the threshold does not entail winning the gate. And the fits
behind it were measured on natural-language corpora, not formal mathematics; whether Lean source, which
is far more templated and self-similar, has the same repetition tolerance is the largest untested
transfer in claim C2. Treat §9's AR baseline as the thing that actually decides this, not §7.2.

### 7.3 Splits — leakage is the default failure

A random theorem split leaks badly: neighbouring lemmas in one file are near-duplicates, and a `_iff`
variant sitting next to its `_le` sibling makes the test set trivial. LeanDojo (`yang2023leandojo`)
identified this exact failure independently — "in human-written Lean code, a common idiom is to have a
block of similar theorems … the model can easily prove the other one by memorization" — which is
external confirmation that this section is not paranoia. Three held-out sets, all reported:

- **File/namespace split** — hold out whole files, 5% (408 files **[m]**, matching the tokenizer split).
- **Temporal split** — hold out theorems added after a fixed mathlib date. The honest generalisation test.
- **Novel-premises split** — LeanDojo's `novel_premises` criterion: every test proof must use at least
  one premise never used in any training proof. **For SCMD this is arguably the sharpest of the three**,
  because the pointer head's failure mode is exactly memorising premise↔goal associations, and file and
  temporal splits both permit a held-out theorem to be closed with entirely familiar premises. This is
  the split most directly aimed at risk R1 — and under v1.2's randomised names it does double duty:
  with the name channel closed by construction (§7.1), it is the arm that would catch memorisation
  leaking back in through type surfaces.

The tokenizer is trained on the training files only **[m]** — already the case for the artifacts in §4.

---

## 8. Hyperparameters

### 8.1 main-150M (the data-matched run)

> **The data row below is three revisions behind and kept as measured provenance**: `Lp` moved
> 32 → 64 at S6 and 64 → **80** at S8b, where the pre-registered ladder rule resolved it against
> the mixed population `corpus_v2` actually ships (§5.2). The micro-batch and the 13.8 GB peak were
> established at 2,176 encoder tokens/example and are re-established at **P4** with §5.4's
> re-measurement, at 5,248. The examples/epoch figure moves too — `corpus_v2` is 192,836, against
> the 182,250 this row was derived from — so `steps_per_epoch` and `total_steps` are re-derived
> against the shipped `corpus_id` at S11 rather than carried.

| group | parameter | value | note |
|---|---|---|---|
| model | d_model / heads / head_dim | 768 / 12 / 64 | |
| | n_enc / n_dec | 6 / 8 | 144.8M params **[m]** |
| | MLP | 4× d, GELU | |
| | norm | LayerNorm, pre-norm | |
| | attention | bidirectional both stacks; SDPA/flash | no causal mask anywhere |
| | positional | learned, separate enc/dec tables | **no** cross-premise positions (§5.1) |
| | tying | output vocab head ↔ token embedding | |
| | dropout | 0.0 encoder / 0.1 decoder | masking + resampling are the main regularisers |
| data | K / Lp / Lt / Ly | 64 / 32 / 128 / 384 | from measured percentiles §3.2 |
| | vocab | 32,768 | §4 |
| diffusion | schedule | linear, `t ~ U(0.001, 0.999)` | MDLM absorbing state |
| | loss weight | `1/t` on masked positions | continuous-time NELBO |
| | `p_tac` | 0.5 | tactic-granular vs token masking |
| optim | AdamW, fused | β=(0.9, 0.95), eps=1e-8, wd=0.1 | |
| | peak LR | 3e-4 | cosine → 3e-5 |
| | warmup | 2,000 optimizer steps | |
| | grad clip | 1.0 | |
| | precision | bf16 autocast, fp32 master | 13.8 GB peak **[m]** |
| | EMA | 0.999 | evaluate the EMA weights |
| batch | micro-batch | 16 examples | measured max at this tier **[m]** — *at `Lp = 32`; **8** at `Lp = 80`, below* |
| | grad accum | 4 → **64 effective** | 2,848 optimizer steps/epoch **[d]** |
| schedule | epochs | 100 | diffusion repetition budget (§1, C2) |
| | wall-clock | **2.39 days** | 41.9 epochs/day **[m]** — *see the collision note below* |
| | total optimizer steps | 284,800 **[d]** | |
| sampling | denoise steps | 32 (eval) / 64 (final) | confidence-ordered unmasking |
| | repair rounds | 4 | REPL-guided re-masking (§6) |

**The `Lp = 80` companion rows for the four that moved (P4, node1, 2026-08-03) — and the collision
this table is the reason WR-53 exists for.** Every row above is kept as measured; these are added
beside them, not over them:

| row | above, at `Lp = 32` | at `Lp = 80` |
|---|---|---|
| micro-batch | 16 | **8** — 32 and 16 both raised `OutOfMemoryError` on node1 **[m]** |
| grad accum | 4 → 64 effective | **8** → 64 effective; the effective batch is unchanged |
| peak VRAM | 13.8 GB **[m]** | **13.512 GB [m]** — *lower because the micro-batch halved* |
| wall-clock | 2.39 days · 41.9 epochs/day | **6.19 days · 16.2 epochs/day** **[m/d]**, and **4.52 days · 22.13** under the adopted stack (§5.4's third table) |
| optimizer steps/epoch | 2,848 **[d]** | **3,014 [d]** = ⌈192,836 / 64⌉ (GAP-M5-001) |
| total optimizer steps | 284,800 **[d]** | **301,400 [d]** |

> **Read `2.39 days` and `41.9 epochs/day` twice.** At `Lp = 32` they are **main-150M's** figures,
> which is what the row above says. At `Lp = 80` they are **pilot-40M's** (§5.4). The same two
> numbers moved down one tier, so a sentence quoting them without its `Lp` is ambiguous rather than
> merely stale. `configs/main150m.toml` specified `micro_batch = 16`, which P4 measured as not
> fitting; it **moved to 8 × 8 on 2026-08-04** (WORK_REVIEW WR-61), effective batch unchanged at 64.

### 8.2 pilot-40M (run this first)

Identical except: d=512, heads=8, n_enc=4, n_dec=6, vocab=16,384 (47.0M **[m]**); peak LR 6e-4;
micro-batch 32, accum 2 (64 effective); **111.8 epochs/day**, 100 epochs in **21.5 hours** **[m/d]**.

**At `Lp = 80` (P4, node1, 2026-08-03):** **42.0 epochs/day**, 100 epochs in **2.38 days**
**[m/d]**, peak **21.946 GB** of 25.281 at micro-batch 32. The micro-batch moves **32 → 16** with
accum 2 → 4 (`configs/pilot40m.toml`, GAP-M5-006) because 21.946 GB leaves 13% of the card, not
because 32 failed to fit; the resulting peak is *projected* at 11.45 GB by linear activation
scaling and **has since been measured** — GAP-M5-006's two `gpu24` tests ran and passed on node1 on
2026-08-04, and the pilot at micro-16 peaks at **10.485 GB** and steps in **115.806 ms** under the
adopted stack **[m]**. The projection was 1.20× high, and `[S16].peak_vram_gb_max` is now pinned to
11.533 (10.485 + 10%) rather than to the micro-32 bound. Halving the micro-batch costs 2.6% per
example, so it is a VRAM knob rather than free. (GAP-M5-006's own ledger entry still reads
`open-not-yet-under-test`; it is coupled to the committed S12 report by test and moves when S12 is
re-emitted from node1.)

A 20-epoch smoke test is 4.3 hours, so several configurations fit in a day and the AR-vs-diffusion
question is answerable inside a week. **At `Lp = 80` that becomes 11.4 hours [d]** — so *two*
configurations fit in a day rather than several, and the week becomes ~1.5–2 weeks (§11). The
20-epoch smoke is `[S16]`. **Under the adopted stack the smoke is 7.6 hours [d] and what it protects
is 1.57 days per arm** — so the stage is still worth more than when it was specified (21.5 h), and
the pilot pair it guards is 3.15 days rather than the 4.77 the unoptimised figures gave.

---

## 9. Evaluation

**Primary metric: verified pass@k** via `harness.tools.ToolBus` against Lean 4.31.0 — not string match.
Report pass@1, pass@8, pass@32, using the unbiased estimator of Chen et al. (`chen2021codex`),
`pass@k = E[1 − C(n−c, k)/C(n, k)]`. Codex requires only **n ≥ k**; SCMD budgets **n = 64** for
`k = 32` on a *variance* argument of its own, not a bias one — see the eval-cost paragraph below.

**The baseline that decides the project.** An autoregressive decoder on the *same* premise encoder, same
parameter count, same data, same wall-clock — three matched comparisons (equal params / equal FLOPs /
equal epochs), since the C2 claim is specifically about repetition tolerance. Without this the run
proves nothing. Note the baseline as specified is a **fixed-order** AR decoder; A3 (`du2026a3`) argues
that AR models reformulated for any-order prediction rival diffusion while keeping flexible decoding,
so beating a left-to-right decoder is the weaker of the two available tests. An any-order AR arm would
make R4 a genuinely decisive gate; it is not budgeted for in §11 and is flagged as optional.

Under §8's schedule the single P2 pair realises all three matchings at once — same architecture
sizes, same data and the same 100 epochs make equal-params, equal-FLOPs and equal-epochs one run.
What it does **not** realise is the AR arm at its *own* optimum: `muennighoff2023scaling`'s fit
says AR saturates near 4 epochs, so a matched-schedule AR arm at epoch 100 may be past its best,
and the fair C2 comparison also reports the AR arm's **best-epoch checkpoint** (free — it is a
checkpoint, not a second run), not only its epoch-100 one.

**External calibration:** LeanHammer with ground-truth premises = **43.0%**, with two qualifications
that must travel with the number. First, that paper reports it as a *performance upper bound* — what
LeanHammer achieves when *handed* premises at 100% recall — not as a system's realised score; its
realised results are 33.3% (large model, cumulative) and 37.3% (accumulated over model sizes). Second,
its ground truth is the union of premises in the compiled **proof term**, i.e. the kernel-level
definition **(b)** of §3.1, whereas SCMD deliberately adopts source-level definition **(a)** — so the
two sufficiency assumptions are not the same assumption. It remains the standing number for "given
sufficient premises, how often can you finish", but it is not a like-for-like target. For scale
context, DeepSeek-Prover-V2-671B (`ren2025deepseekproverv2`) reports 88.9% on MiniF2F-test — a
different benchmark (competition problems, not library lemmas), listed only so that SCMD's contribution
reads as architecture and efficiency rather than absolute state of the art.

**Diagnostics.**

- Premise utilisation: precision/recall of pointer emissions against gold dependencies.
- Robustness curves: pass@1 as a function of K, and of distractor tier mixture.
- Parallelism/order: Average Finalization Parallelism and Kendall's τ of the unmasking order
  (`zhong2026parallelism`, which introduces AFP — take the definition from its **§5.1, Eq. (6) and
  (7)**, rather than reimplementing from the name; AFP is Average Finalization *Parallelism* and the
  phrase "average forward progress" occurs nowhere in the paper), to see whether the model actually
  decodes non-sequentially or collapses to left-to-right. *(v1.2 correction: earlier editions of this
  line said §3, which is the paper's Preliminaries and defines neither metric.)*
- Repair yield: pass@1 before vs after each of the 4 REPL-guided repair rounds — this isolates C3.

**The sufficiency ablations, which are honesty checks and not optional.**

| ablation | expected | if violated |
|---|---|---|
| `BASE` = gold deps only, K = \|deps\| | ceiling | — |
| `BASE` = gold deps + distractors | headline | — |
| **gold deps *removed* from `BASE`** | **collapse to ~0** | the model memorised mathlib; the whole result is void |
| `BASE` shuffled at eval | identical to unshuffled | invariance claim (§5.1) is broken |
| premise names replaced by **real** mathlib names, types intact *(v1.2 — training names are randomised, so v1.1's `opaque_names` arm is the baseline by construction and this arm is the inversion)* | no significant change | the model is sensitive to name surface form — the route to the slot is not the type |
| gold slot presented **verbatim** instead of as its `paraphrase`, and vice versa *(v1.2)* | drop bounded and reported, as a pair | a large asymmetry says the tier trained surface matching, not type reading (§7.1) |

The third row is the load-bearing one. If performance does not collapse when the true dependencies are
withheld, the model is reciting mathlib and every other number in the report is meaningless.

Two v1.2 re-definitions keep these rows meaningful. **Premise utilisation is scored slot-indexed,
never name-matched** — the gold slot may hold a paraphrase and every name is randomised, so "the
right premise" is a slot identity, not a string. And **the admissibility-rejection rate is reported
beside pass@k**: `verified` is `closed ∧ admissible ∧ axioms_ok` (§3), and with the memorisation
channel closed by construction the admissibility stage is what stands between a global-citing proof
and the metric (§7.1) — folding its rejections silently into pass@1 would hide exactly the failure
R1's ablation can no longer express. §3.1's `automation-only` bucket is likewise excluded from
headline premise-utilisation and reported separately.

Eval cost: pass@32 over ~1,000 held-out theorems at n = k = 32 is ~32,000 kernel checks; at 1–5 s each
across 24 cores that is 1–2 hours **[d]**, and it runs on CPU concurrently with GPU training. **SCMD
budgets n = 64 for k = 32 anyway** — this doubles to ~64,000 checks and 2–4 hours. *(v1.2 correction:
earlier editions justified this as "the unbiased estimator needs n > k". Codex says `n ≥ k` and that
unbiasedness holds "with any number of samples n"; the `n = k` degenerate case is the Kulal et al.
empirical estimate the same appendix calls unbiased, and Codex's own reference implementation
evaluates it. The real objection to `n = k` is **variance**: the estimator returns 0 or 1 per problem
and carries no information about the sampling distribution.)* Codex uses n = 200 for k ≤ 100; kernel
checks are far more expensive than unit tests, so n = 64 is where this project buys variance
reduction and stops. Do not quote a pass@32 computed at n = k as though it were well-sampled — it is
unbiased and maximally noisy, which is a different complaint and the one that actually applies. *(v1.2: the 1–5 s/check figure predates the hypothesis-style
substrate — each verification now elaborates a K-binder signature under `import Mathlib` — so the
per-check cost is re-measured at S15 before this budget is trusted.)*

**Deployment, distinguished from evaluation (v1.2).** Everything above assumes the guarantee;
deployment cannot. At inference `BASE` comes from a retriever over a proved library (§7.1), and no
retriever is specified, trained or budgeted in this document — deliberately: SCMD is the
assembly-step experiment, and 43.0% is the assembly-step bar. Three consequences are stated here so
they are scoped rather than discovered. First, the deps-removed row above is also a *prediction
about deployment*: it says performance collapses exactly when retrieval recall fails, so the
deployment-relevant diagnostic is the **graded-sufficiency curve** — pass@1 with gold deps
progressively withheld, i.e. `BASE` at measured recall levels — reported from the same eval harness
at no extra training cost. Second, a deployed hypothesis-style proof proves
`τ (p₁ : β₁) … : goal`, not the user's bare goal; the **discharge step** — instantiating each
binder with the real library lemma, through the pair's equivalence certificate when the slot held a
`paraphrase` — is mechanical precisely because every paraphrase carries a committed certificate
(§7.1), and it is specified with the finetuning step below rather than left implicit. Third,
deployment shows the model *real* names where training showed randomised ones — which is §9's
real-names arm, so that arm doubles as the train/deploy shift measurement. The accept-either
objective (§7.1) and the retriever belong to the same later Lean-reward finetuning proposal;
neither has a phase in §11, and neither may silently acquire one.

---

## 10. Risks and kill criteria

| # | risk | detection | action |
|---|---|---|---|
| R1 | Memorisation, not assembly | deps-removed ablation does not collapse; gap between file/temporal and `novel_premises` splits (§7.3). *v1.2: randomised names close the data channel; the ablation pair inverts (§9) and admissibility carries the residual (§7.1)* | stop; fix splits; re-run |
| R2 | Distractors trivially separable | near-100% premise precision with low pass@1 — read alongside the false-negative rate in the `retrieval-hard` tier (`qu2021rocketqa`, §7.1), since a working alternative scores as imprecise; for scale, one plausible irrelevant clause costs up to 65% elsewhere (`mirzadeh2025gsmsymbolic`) | raise the `paraphrase` rate toward measured coverage and harden `retrieval-hard` (dense tier, `mikula2024magnushammer`) — the near-miss rung is withdrawn (v1.2, §7.1); if still separable, the bottleneck is synthesis, re-scope |
| R3 | `BASE` not load-bearing | 11.2% zero-dep proofs **[m]** — superseded by v2's **25.8%** **[m]**, 0.048 after canonicalisation (§3.1/§3.2); low pointer usage | canonicalisation pass (§3.1); bucket separately |
| R4 | Diffusion loses to matched AR | pilot pass@1 after 100 epochs | **kill before the main run** — C1/C2 are false at this scale |
| R5 | Order collapse to left-to-right | Kendall's τ ≈ 1, AFP ≈ 1 | raise `p_tac`; the parallelism audit (arXiv 2601.15593) finds this is common |
| R6 | Long-proof tail excluded | 336-token p99 vs Ly=384 **[m]**; at ms16k the excluded tail is 0.69% **[m]** (§5.2), so the risk stands down at the pilot | block diffusion at scale-up; report the excluded <1% |
| R7 | Source-level ≠ kernel-level sufficiency | a proof typechecks using an `A` member we did not declare | freeze and publish `A`; audit with `#print axioms` |
| R8 | **Length-driven diffusion instability** (§2.2) | sustained high gradient norms past warm-up, as Pythagoras-Prover saw at 8192 | short decoder (`Ly = 384`) is the mitigation at pilot scale; on the block-diffusion path adopt BD3-LM's data-driven noise schedules (`arriola2025blockdiffusion`) |
| R9 | **Pointer/vocab logit competition** (§5.3) | pointer emissions collapse to ~0 or ~100% regardless of `BASE`; premise precision uninformative | rescale pointer logits at init; ablate a separate pointer-vs-vocab gate — the gate itself has precedent, in `p_gen` (`see2017pointergen`) and the sentinel column (`merity2017pointersentinel`), the latter costing one extra `ptr_k` key and no output-dim change. What has no precedent, re-checked 2026-08-01, is **parallel** pointer emission under a `1/t`-weighted masked objective: every published copy mechanism is autoregressive, one pointer per step |
| R10 | **`<pad>`/`<eos>` early termination** (§6) | proof length distribution collapses toward short outputs; truncation before `<eos>` is semantically due | exclude `<pad>` positions from confidence ranking, or unmask the tail last (`nie2025llada`) |
| R11 | Cheap AR→diffusion adaptation outcompetes from-scratch | a premise-conditioned fine-tune of an adapted dLLM beats SCMD at a fraction of the cost | strategic, not technical: Fast-dLLM-V2 (`wu2025fastdllmv2`) converts an AR model with ~1B tokens, 500× less than training from scratch. R4 does not cover this |
| R12 | **Substrate cannot express universe-polymorphic gold proofs** (v1.2, §3/§7.1) | GAP-M2-008: gold proofs re-elaborated against hypothesis-style targets — **MEASURED 2026-08-02, FIRED**: 0.0721 elab, universe class 0.6633 vs 0.01, harness exonerated (§7.1) | the rate is material, so the fork is live: substitute-back — which forfeits `paraphrase` (§7.1), a fork, not a fix — or the probe-confirmed **minted-globals** candidate (§7.1), pending its pre-registered sample re-run; the decision is the maintainer's and everything after S7b waits on it — **and R15 now precedes it**: both branches assume a slot's premise can be mentioned in the verification scope, and at K=64 neither survives that assumption (§7.1) |
| R13 | **`paraphrase` invalidates the gold label** — equivalence preserves provability, not the proof term (§7.1) | `paraphrase.label_valid_frac`: every paraphrased instance's gold proof re-elaborated against the paraphrased slot, same harness as R12 | repair the label through the pair's equivalence certificate, or withhold the paraphrase on that target; never ship an unverified label |
| R14 | **Paraphrase supply is selection-biased and thin** — certified pairs are battery-closable by construction and `arg_swap`-dominated (§7.1) | citation-weighted certificate coverage; per-closing-tactic and per-operator splits, all reported at S7b | cap `p` at measured coverage; extend operators before raising it — a type-level operator signature is GAP-M2-003 one layer down |
| R15 | **A slot's premise is not nameable in the verification scope** (v1.2, §7.1) — distractors are drawn without regard to the target's import closure, and both R12 fork branches assume they can be mentioned there | `slot_closure.per_example` — **MEASURED 2026-08-02 [m, node1]**: `random` 0.1794 / `retrieval-hard` 0.6486 nameable; K=64 per-example 2.4×10⁻¹³ minted, 7.9×10⁻¹⁰ hypothesis (§7.1); gate `slot_closure_per_example_usable_frac_min = 0.99` pre-registered from §3's sufficiency argument | decide the verification **scope** before re-running any substrate arm (root scope / closure-restricted draws / per-instance headers — priced at S7c); the R12 fork is downstream of this decision, not beside it |

**R4 is the gate.** The pilot costs **1.57 days** per arm under the adopted stack **[m/d]** — 21.5
hours was the `Lp = 32` figure and 2.38 days the unoptimised `Lp = 80` one — and answers the research
question. Do not start the **4.52-day** main run until the pilot beats its matched AR baseline on
verified pass@1. Note the caveat in §9: the specified baseline is fixed-order AR, which is the weaker
of the two available tests. And note what the two re-measurements did to the gate's economics: `Lp`
32 → 80 made both the thing R4 protects and R4 itself 2.6× more expensive and ended their
co-residence on one card (§2.3); the adopted stack then gave back a third of the calendar (1.516× /
1.370×) and did **not** restore co-residence — 2 × 20.289 GB still does not fit in 25.281.

---

## 11. Execution plan

| phase | deliverable | cost |
|---|---|---|
| P0 | Extraction + canonicalisation + distractor sampler; shards on `/data`; deps-removed ablation harness. *v1.2: not closed — remaining are `paraphrase.py` with its certificates, the name randomiser, the GAP-M2-001 join, the schema major bump and the corpus rebuild (§7.1); the rendering pass itself measured 49.4 min on node1 **[m]*** | 2–3 days CPU as scoped in v1.1; re-costed at S7b |
| P1 | Tokenizer frozen at 32k **and** 16k, layout-codec retrain, byte-exact round-trip | done at S4 |
| P2 | pilot-40M + matched AR baseline, 100 epochs each | ~~2 × 21.5 h~~ → ~~2 × 57.2 h = 4.77 days~~ → **2 × 37.8 h = 3.15 days**, run **sequentially** **[m/d]** |
| P3 | **Gate on R4 + the sufficiency ablations** | 1 day eval |
| P4 | main-150M, 100 epochs, EMA, full eval | ~~2.4 days~~ → ~~6.19 days~~ → **4.52 days** **[m/d]** |
| P5 | Only if P4 clears: synthetic saturation data → stretch-372M | 5.6 days/run — **still `Lp = 32`; P4 measured no stretch tier** |

Total to a defensible yes/no on the central claim: ~~**~1 week**, of which 43 hours is GPU~~ →
~~**~1.5–2 weeks, of which 114.4 hours is GPU**~~ → **~1 week, of which 75.6 hours is GPU** **[d]**,
re-totalled against §5.4's third table (the adopted stack, 2026-08-04). Three things behind the two
changes, stated rather than absorbed: `Lp` 32 → 80 took the per-arm cost 21.5 h → 57.2 h; the two P2
arms stopped fitting on one card together (§2.3), so the 2× is serial rather than parallel and stays
serial; and `torch.compile` plus a cross-attention `BlockMask` then took the per-arm cost to
**37.8 h**. **The P5 row is deliberately not scaled** — the stretch tier's 18.0
epochs/day is an `Lp = 32` measurement and P4 ran `throughput` for the pilot and main tiers only, so
multiplying it here would be a derived number dressed as a measured one.

Two things this table deliberately excludes, named so they cannot drift in: the retriever that
deployment needs and the accept-either Lean-reward finetuning step (§7.1, §9) have **no phase
here** — each is a separate proposal with its own gate, not a P6 that arrives by momentum.

The stretch tier is data-gated, not compute-gated: 372M needs ~7.4B token-presentations at
Chinchilla-matching, which mathlib alone cannot supply even at 100 epochs. That is what a
forward-saturation generator (à la INT — Wu et al., ICLR 2021, `wu2021int` — or E-prover saturation over
the mathlib environment) is for — it manufactures `(TARGET, sufficient BASE, proof)` triples with
sufficiency free by construction, in "theoretically unlimited" quantity. Build it only after P3 clears.

Two constraints on that plan. INT's domain is algebraic equalities and inequalities, so the
distribution is narrow relative to mathlib; a 372M model trained predominantly on synthetic triples
risks generalising to synthetic structure rather than to the library. And because forward saturation
makes `BASE` sufficient *by construction*, it never exercises the distractor-discrimination skill §7.1
identifies as the whole experiment — distractors must be layered on separately, using the §7.1 tiers.
INT's six generalisation axes are, however, directly reusable for the §9 robustness curves.

The first constraint has an alternative that the second does not. Alchemy (`wu2025alchemy`) mutates
mathlib itself — each statement rewritten by an invocable mathlib theorem — and reports **110k → 6M**
theorems, CPU-only, with the proof of each mutant derived from the original's. Its seeds are the
library, so the narrow-domain objection does not apply, and it is the same machinery §7.1's
`paraphrase` transformation runs — after v1.2 withdrew the `near-miss` tier, in the same direction
rather than the opposite one. It does not escape the second constraint:
an Alchemy triple arrives with its `BASE` sufficient by construction, exactly as INT's does. Its own
reported limits are worth reading before committing to it — two mutation operators, and *"the cost of
synthesizing remains huge"*. P5 remains gated on P4, which is gated on the R4 result.

---

## Appendix A — provenance of every measurement

| # | quantity | how |
|---|---|---|
| A1 | node1 specs, 161 TFLOPS BF16 | `ssh node1`, `nvidia-smi`, torch matmul bench |
| A2 | MFU table §2.2 | 42M–732M bidirectional transformer, fused AdamW, seq 1024/4096 |
| A3 | corpus counts §3.2 v1 | 8,169 files under `library/.lake/packages/mathlib/Mathlib`, source regex |
| A3b | corpus counts §3.2 **v2** | the same 8,169 files through the Lean REPL, `infotree: "full"` plus a per-module `#eval` over `env.constants.map₂`. node1, 16 workers, 98 min, 0 failures; `python -m scmd.lean.cli extract-corpus`, re-derivable from `$data_root/corpus/extract_v2/records.jsonl` with `corpus-summary` and no Lean toolchain |
| A4 | \|deps\| distribution | source-identifier extraction resolved against 186,442 declared names |
| A4b | \|deps\| distribution **v2** | every identifier in every proof resolved by Lean's own name-resolution rule against a 536,783-row table dumped from the pinned environment (`env.constants` + `env.getModuleIdxFor?`), kept iff its defining module is under `Mathlib.`; locals excluded structurally via the infotree's `isBinder`. node1, 16 workers, 100 min, 8,169/8,169 files, 0 failures; `python -m scmd.lean.cli resolve-deps`, re-derivable from `$data_root/corpus/deps_v2/deps.jsonl` with `deps-summary` and no Lean toolchain |
| A5 | tokenizer table §4 | 6 BPE configs × 2 vocabs trained on 7,761 files, evaluated on 408 held out |
| A6 | statement/proof token lengths | the adopted 32k tokenizer applied to all 182,250 parsed blocks *(superseded at S4/S5 by the ms artifacts over 196,929 blocks — A8)* |
| A7 | SCMD throughput §5.4 | the reference implementation, three tiers, on node1 |
| A8 | tokenizer retrain + alignment (§4, §5.2) | ms32k/ms16k on the seed-0 7,761/408 split; `make tok-holdout`, `tok-roundtrip`, `tok-align`; evidence `reports/S4-M4-tokenizer.md`, `reports/S5-M4-tokenizer.md` |
| A9 | `Lp` table + corpus shards (§5.2, §7.2) | 100,853-premise rendering at ms16k; `make shards` (node1), `corpus_id 6776fcb5c8fd4521`, 160,654 examples; evidence `reports/S6-M2-dataset.md` |
| A10 | BM25 sweep + near-miss bank (§7.1) | 128,911 mutants over 45,300 premises, 69.7 REPL-hours; the sweep and the withdrawn tier's two failing gates; evidence `reports/S7-M2-dataset.md` |
| A11 | hypothesis rendering ladder + `Lp` re-derivation (§5.2, §7.1) | `scmd/lean/hypo.py` over all 110,181 cited premises, node1, 49.4 min at 20 workers, defeq-verified per rung; evidence `reports/S7b-M2-dataset.md` |

**Caveat on A3.** The v1 corpus counts are a regex over source lines, and S2 measured how far that is
from a count of declarations: 248 of the 183,683 header matches are inside comments, and the scan
misses `open X in theorem …` written on one line. §3.2's v2 table carries the parser's figures beside
them. A3's *population* is confirmed exactly — v2 reproduces the 94,723,694 character count to the
byte.

**Caveat on A4.** Dependency extraction for these measurements was *source-regex* (identifiers resolved
against the declared-name set), not REPL elaboration. It over-counts: local hypotheses and dot-notation
projections are picked up as premises (e.g. `f`, `trans_le` appeared in sampled examples). The
production pipeline (§7, step 3) must resolve identifiers through the actual Lean environment via
`ToolBus`. Expect the true |deps| distribution to be somewhat *tighter* than mean 7.8 — which moves K=64
coverage above the measured 99.6%, so the K=64 design point is safe either way.

**Caveat on A4, part two — the direction was right and the magnitude was not, for a reason A4 does not
name.** S3 did the elaborator-resolved extraction and measured mean **2.581**, 3.0× tighter rather than
"somewhat". The two causes A4 anticipated are real but small: local hypotheses are 8.9% of v1's tokens
and projections on a local 1.3%. The dominant cause, 36.2%, is a **defect in v1's block segmentation**,
not in its resolution — its declaration-header regex requires a name after the keyword, so an anonymous
`instance` never terminates a proof and the block swallows whatever follows. A further 10.6% of v1's
tokens name no constant at all. Full decomposition and the worked `toLex_lt_toLex` example are in §3.2
and in `config/gates.toml`. K=64 coverage is 99.985%, so A4's closing sentence stands: the design point
was safe either way.

## Appendix B — key prior art

Titles below are the papers' actual titles. Every entry is archived locally with a note file
recording the verbatim quotes behind each number — see `references/INDEX.md`, keyed as shown.
All arXiv IDs were verified to resolve to the stated paper: the first two groups on 2026-07-29, the
risk-register and data-pipeline groups on 2026-08-01, each by checking the archived PDF's own title
page rather than a search result.

**Directly shaping the design**

| work | key | relation |
|---|---|---|
| *Diffusion-Proof: Recipe for Formal Theorem Proving Beyond Auto-Regressive Generation* (2606.19315) | `wang2026diffusionproof` | first dLLM prover; fine-tunes Fast-dLLM-V2-7B into a prover + a separate `dLLM-Corrector-7B`; **no premise conditioning** (verified: zero occurrences of "premise") |
| *Pythagoras-Prover: Advancing Efficient Formal Proving via Augmented Lean Formalisation* (2606.12594) | `leang2026pythagoras` | **AR-first family** (4B/32B AR) with a 4B block-diffusion *prototype*; tactic-granular masking (adopted here); source of the 8192→4096 length-instability finding (§2.2, R8) |
| *Beyond Autoregression: Discrete Diffusion for Complex Reasoning and Planning* / MGDM (2410.14157, ICLR 2025) | `ye2025beyond` | 6M diffusion > 303M GPT-2 > 13B LLaMA on Sudoku/Countdown — basis of C1 |
| *Diffusion Beats Autoregressive in Data-Constrained Settings* (2507.15857, NeurIPS 2025) | `prabhudesai2025diffusion` | R_D\* 512.85 vs 31.93; `C_crit(U) = 2.12×10^1.956 · U^2.174` — basis of C2 |
| *Scaling Data-Constrained Language Models* (2305.16264, NeurIPS 2023) | `muennighoff2023scaling` | **introduced R_D\***; AR fit 15.4, ~4 epochs before diminishing returns — the AR side of C2 |
| *Simple and Effective Masked Diffusion Language Models* / MDLM (2406.07524, NeurIPS 2024) | `sahoo2024mdlm` | the parameterisation §6 and §8.1 are built on; source of the `1/t` NELBO weight |
| *Premise Selection for a Lean Hammer* (2506.07477) | `zhu2025premise` | **43.0%** with ground-truth premises — the number to beat (an upper bound; see §9) |
| *Pointer Networks* (1506.03134, NeurIPS 2015) | `vinyals2015pointer` | the pointer head of §5.3 |
| *Deep Sets* (1703.06114) / *Set Transformer* (1810.00825) | `zaheer2017deepsets`, `lee2019settransformer` | permutation invariance, §5.1 — and the expressivity cost of forbidding cross-premise attention |
| *Dense Passage Retrieval for Open-Domain QA* (2004.04906, EMNLP 2020) | `karpukhin2020dpr` | hard-negative tiering — the precedent for §7.1 |

**Bounding, calibrating, or complicating the claims**

| work | key | relation |
|---|---|---|
| *Baldur: Whole-Proof Generation and Repair with LLMs* (2303.04910, ESEC/FSE 2023) | `first2023baldur` | AR whole-proof repair from error messages, +8.7% — **bounds C3** to a locality/cost claim |
| *Autoregressive Models Rival Diffusion Models at ANY-ORDER Generation* / A3 (2601.13228) | `du2026a3` | the strongest published challenge to C1/C2; §9's matched baseline is fixed-order, so R4 is the weaker test |
| *Parallelism and Generation Order in Masked Diffusion Language Models* (2601.15593) | `zhong2026parallelism` | AFP / Kendall's τ methodology for R5 — and finds MDLMs still trail AR at scale |
| *Block Diffusion* / BD3-LM (2503.09573, ICLR 2025) | `arriola2025blockdiffusion` | the §6 scale-up path — with high gradient variance and cross-block AR dependence (R6, R8) |
| *Large Language Diffusion Models* / LLaDA (2502.09992) | `nie2025llada` | confidence-ordered unmasking; from-scratch 8B precedent; `<pad>` early-termination warning (R10) |
| *Fast-dLLM* (2505.22618) / *Fast-dLLM v2* (2509.26328) | `wu2025fastdllm`, `wu2025fastdllmv2` | parallel decoding and KV caching; v2 is Diffusion-Proof's AR-adapted base — evidence for "neither from scratch", and the R11 threat |
| *Training Compute-Optimal LLMs* / Chinchilla (2203.15556) | `hoffmann2022chinchilla` | the ~20 tok/param ratio behind every N in §2.3 — fitted outside this regime |
| *PaLM* (2204.02311) | `chowdhery2022palm` | definition of MFU used in §2.2 |
| *Evaluating LLMs Trained on Code* / Codex (2107.03374) | `chen2021codex` | pass@k and its unbiased estimator (`n ≥ k`); §9 budgets n = 64 for k = 32 on a variance argument of its own |
| *DeepSeek-Prover-V2* (2504.21801) | `ren2025deepseekproverv2` | AR state of the art on Lean 4 (88.9% MiniF2F) — scale context for §9 |
| *LeanDojo* (2306.15626, NeurIPS 2023) / ReProver | `yang2023leandojo` | premise retrieval + AR tactic generation — the autoregressive incumbent; `novel_premises` split for §7.3 |
| *REAL-Prover* (2505.20613) | `xin2025realprover` | premise-conditioned AR prior art; retrieval ablation +1.1 pts ProofNet / +12 FATE-M |

**Scale-up and synthetic data**

| work | key | relation |
|---|---|---|
| *DIFUSCO* (2302.08224, NeurIPS 2023) | `sun2023difusco` | discrete graph diffusion for MIS/TSP — the subset-selection precedent |
| *Diffusion On Syntax Trees For Program Synthesis* (2405.20519) | `kapur2024syntaxtrees` | CFG-valid diffusion + value-guided search — scale-up path for typed denoising |
| *Constrained Code Generation with Discrete Diffusion* / CDC (2605.16829) | `shao2026constrained` | constraint enforcement inside the denoising loop — path to type-correct intermediates |
| *INT: An Inequality Benchmark for Evaluating Generalization in Theorem Proving* (2007.02924, ICLR 2021) | `wu2021int` | the forward-saturation generator model for P5 |
| *The Probabilistic Relevance Framework: BM25 and Beyond* (FnTIR 2009) | `robertson2009bm25` | BM25, for the `retrieval-hard` distractor tier |

**Covering the risk register** — added 2026-08-01, when R1–R4, R6, R7 and R9 carried no citation at
all. Bibliography rows only; the corresponding text amendments are logged in
`references/DISCREPANCIES.md` items 10–13 and ride along with the stage that measures them.

| work | key | relation |
|---|---|---|
| *Any-Order GPT as Masked Diffusion Model: Decoupling Formulation and Architecture* (2506.19935) | `xue2025anyorder` | AR is decoder-only, MDM encoder-only, so changing both at once confounds the comparison — §9's `causal`-flag design is the control this asks for; **R4** |
| *Revise, Don't Freeze: Sampler-Matched Training for Self-Correcting Masked Diffusion Language Models* (2606.01026) | `yu2026revise` | *preservation bias* — an MDM reproduces its own errors unless post-trained to revise; **bounds C3** |
| *Remasking Discrete Diffusion Models with Inference-Time Scaling* / ReMDM (2503.00307) | `wang2025remdm` | a principled remasking backward process for §6's repair loop; **C3** |
| *Multi-Turn Reflective Masking Elicits Reasoning in Mask Diffusion Models* (2606.16700) | `zhang2026reflective` | independent statement of C3's local-edit mechanism; History Reference |
| *Scaling Diffusion Language Models via Adaptation from Autoregressive Models* (2410.17891, ICLR 2025) | `gong2025diffullama` | 127M–7B AR→diffusion on <200B tokens — the general result behind **R11** |
| *Any-Order Flexible Length Masked Diffusion* (2509.01025) | `kim2025flexmdm` | variable length by token insertion — **R6**'s alternative to block diffusion |
| *σ-GPTs: A New Approach to Autoregressive Models* (2404.09562) | `pannatier2024sigmagpt` | any-order AR by a second positional encoding — §9's optional arm |
| *Get To The Point: Summarization with Pointer-Generator Networks* (1704.04368, ACL 2017) | `see2017pointergen` | the `p_gen` soft switch — **R9**'s own named mitigation |
| *Pointer Sentinel Mixture Models* (1609.07843, ICLR 2017) | `merity2017pointersentinel` | the sentinel gate; one extra `ptr_k` column, no output-dim change — **R9** |
| *Magnushammer: A Transformer-based Approach to Premise Selection* (2303.04488, ICLR 2024) | `mikula2024magnushammer` | contrastive SELECT→RERANK premise retrieval — the dense §7.1 tier |

**Covering the data pipeline** — added 2026-08-01 in a second pass, against the modules S7 and S8
were writing rather than against the risk register. The dispositions are in
`references/SOLUTIONS.md` — written before the v1.2 redesign, so its S7-facing rows are superseded
by §7.1 as amended. The `qu2021rocketqa` false-negative sampling is **deferred to S16** (§7.1); the
GSM-NoOp-calibrated mixture assertion was measured lexically at S7 (`bm25.discriminability_gap`)
and its behavioural half waits on a model.

| work | key | relation |
|---|---|---|
| *Alchemy: Amplifying Theorem-Proving Capability through Symbolic Mutation* (2410.15748, ICLR 2025) | `wu2025alchemy` | mathlib symbolic mutation, 110k→6M — the precedent for §7.1's `paraphrase` transformation (same acceptance test), and the mathlib-native alternative to INT for P5. Cited in v1.1 as the near-miss operation with the **inverse** test; v1.2 withdrew that tier and read the precedent the right way round |
| *DeepSeek-Prover: Advancing Theorem Proving in LLMs through Large-Scale Synthetic Data* (2405.14333) | `xin2024deepseekprover` | hypothesis rejection (`… : False`) — retained in v1.2 against a degenerate slot; the dual `Γ ⊢ P` / `Γ ⊢ ¬P` search is withdrawn with the false-mutation tier it served |
| *RocketQA: An Optimized Training Approach to Dense Passage Retrieval* (2010.08191, NAACL 2021) | `qu2021rocketqa` | 70% of top-ranked unlabelled passages were actually positives — the false-negative failure of BM25-mined hard negatives, §7.1 and **R2** |
| *Lightweight Relevance Filtering for Machine-Generated Resolution Problems* (JAL 7(1), 2009) | `meng2009relevance` | MePo: symbol-count relevance filtering over a formal fact base, with rarity weighting and `m/n` length normalisation — the ITP precedent behind §7.1's BM25 and a prior for `b` |
| *Premise Order Matters in Reasoning with Large Language Models* (2402.08939, ICML 2024) | `chen2024premiseorder` | >30% lost to premise permutation alone, amplified by distractors — the measured motivation for §5.1 |
| *GSM-Symbolic: Understanding the Limitations of Mathematical Reasoning in LLMs* (2410.05229, ICLR 2025) | `mirzadeh2025gsmsymbolic` | GSM-NoOp: one plausible irrelevant clause costs up to 65% — the measurement behind §7.1's central assertion |

**Covering the substrate fork** — added 2026-08-02, when GAP-M2-008 fired: the foundational
grounding of the universe rigidity, and the precedent trail for §7.1's minted-globals candidate.
Every quote was checked against the fetched source; two entries have no arXiv preprint and are
quoted from their public copies (named in the notes).

| work | key | relation |
|---|---|---|
| *The Type Theory of Lean* (CMU MS thesis, 2019) | `carneiro2019leantt` | "there are no universe binding operations" — the rigidity is foundational; §2.8's per-instantiation duplicate-constants remark supports the metatheory (nothing lost in provability), not the substrate — duplicating per instantiation is the conjecture-dependent move nonmodularity disqualifies |
| *Duper: A Proof-Producing Superposition Theorem Prover for Dependent Type Theory* (ITP 2024) | `clune2024duper` | instantiates one premise "multiple times with different universe levels" per use — the declaration-level precedent; its Skolems are internal clause symbols, never environment declarations, and per-use instantiation is its fallback where monomorphisation cannot apply |
| *Lean-auto: An Interface between Lean 4 and Automated Theorem Provers* (2505.14929, CAV 2025) | `qian2025leanauto` | Lean-4 monomorphisation ("sound … incomplete") and universe erasure — the two hammer moves, each unavailable as a verification substrate |
| *Encoding Monomorphic and Polymorphic Types* (1609.08916, LMCS 2016) | `blanchette2013enctypes` | the encodings taxonomy; monomorphisation's "nonmodular nature" is §7.1's deployment constraint stated in 2013 |
| *LEGO-Prover: Neural Theorem Proving with Growing Libraries* (2310.00656, ICLR 2024) | `wang2023legoprover` | the one found precedent for reifying premises into the checked artifact — named file-scope globals, never binders |


**The P4/P5 build surface (added 2026-08-03)**

Eighty-one references behind the architecture, context, diffusion-hyperparameter and pretraining
decisions taken at P4/P5. The `relation` column names either what the entry contradicts in this
document, or the single concrete action it implies. Full notes and caveats in `references/notes/`.

**Architecture — normalisation, activations, attention, init, tying, depth, cross-attention, output heads**

| work | key | relation |
|---|---|---|
| *GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints* (2305.13245) | `ainslie2023gqa` | Keep full multi-head attention. GQA's entire benefit is inference-time KV-cache bandwidth under autoregressive decoding at 11B;… |
| *Flamingo: a Visual Language Model for Few-Shot Learning* (2204.14198) | `alayrac2022flamingo` | Keep cross-attention at EVERY decoder layer (every-layer is quality-optimal; every-4th was a cost trade at 32-80 layers and SCMD… |
| *Leviathan: Decoupling Input and Output Representations in Language Models* (2601.22040) | `batley2026leviathan` | Keep the tie and stop considering untying. A fully untied model with 50% more parameters underperformed the tied baseline… |
| *When Attention Sink Emerges in Language Models: An Empirical View* (2410.10781) | `gu2025attentionsink` | **contradicts §:** Contradicts kim2025perilin's suggestion that 10x weight decay (0.33) is an acceptable price for Pre-LN stability — at 60M it… |
| *Query-Key Normalization for Transformers* (2010.04245) | `henry2020qknorm` | **contradicts §:** §5.2 has no QK normalisation. Note the measured delta here is QKNorm plus a ScaleNorm->LayerNorm swap, and nearly half the… |
| *Peri-LN: Revisiting Normalization Layer in the Transformer Architecture* (2502.02732) | `kim2025perilin` | **contradicts §:** §5.2's pre-norm LayerNorm, but only at >=400M and >=24 layers. The mechanism is exponential variance accumulation across depth;… |
| *MobileLLM: Optimizing Sub-billion Parameter Language Models for On-Device Use Cases* (2402.14905) | `liu2024mobilellm` | **contradicts §:** §8.1's 4-enc/6-dec (10 layers) and 6-enc/8-dec (14 layers). Its nearest row, 12 layers at d=768/134M, scores 43.9 against 44.8… |
| *Do Transformer Modifications Transfer Across Implementations and Applications?* (2102.11972) | `narang2021modifications` | **contradicts §:** GELU and LayerNorm are both dominated at identical parameter count by GeGLU/SwiGLU and RMSNorm respectively; and the paper's own… |
| *Methods of Improving LLM Training Stability* (2410.16682) | `rybakov2024stability` | **contradicts §:** §5.2 has no QK normalisation. It also refutes the cheapest R9 candidate: soft-capping bounds logits without making two… |
| *GLU Variants Improve Transformer* (2002.05202) | `shazeer2020glu` | **contradicts §:** §5.2's 'MLP 4x d with GELU'. GELU is measured at 1.983 against GEGLU's 1.942 on a param-matched encoder-decoder denoising task;… |
| *Output Embedding Centering for Stable LLM Pretraining* (2601.02031) | `stollenwerk2026oec` | **contradicts §:** Not the spec directly — SCMD specifies no output-logit regulariser at all. It contradicts the z-loss=1e-4 default that… |
| *DeepNet: Scaling Transformers to 1,000 Layers* (2203.00555) | `wang2022deepnet` | **contradicts §:** Only indirectly: it implies a per-stack init rule that ignores cross-attention coupling is wrong. DeepNorm itself is Post-LN and… |
| *Encoder-Decoder or Decoder-Only? Revisiting Encoder-Decoder Large Language Model* (2510.26622) | `zhang2025redllm` | **contradicts §:** Nothing in the spec, but it flags the enc/dec layer split as an acknowledged open question — it studied only balanced N/N stacks… |
| *Most Transformer Modifications Still Do Not Transfer at 1-3B: A 2020-2026 Update to Narang et al. (2021) with Downstream Evaluation and a Noise Floor* (2605.20798) | `zhao2026stilltransfer` | **contradicts §:** Challenges any temptation to substitute validation NELBO or loss_by_t for R4's verified pass@1: two modifications sat within 2-3%… |
| *Incorporating Copying Mechanism in Sequence-to-Sequence Learning (CopyNet)* (1603.06393) | `gu2016copying` | whitepaper §5.3 and R9 — the only published architecture that normalises copy and generate logits in **one softmax**, which is exactly SCMD's pointer head; names the competition through the shared `Z` |
| *Well-Read Students Learn Better: On the Importance of Pre-training Compact Models* (1908.08962) | `turc2019wellread` | whitepaper §5.2 — 24 **bidirectional masked-LM** models pretrained from scratch over `L ∈ {2..12} × H ∈ {128..768}`, 4.4M–110M: the depth-vs-width question answered in SCMD's own architecture family at `pilot-40M`'s size |
| *Transformers without Tears: Improving the Normalization of Self-Attention* (1910.05895) | `nguyen2019transformers` | whitepaper §5.2 — PreNorm/ScaleNorm/FixNorm on 6–8M encoder-decoders at low resource **and** at WMT scale, with the two regimes disagreeing; the true source of the +1.1 BLEU figure `DISCREPANCIES.md` G-2 withdrew from `henry2020qknorm` |
| *Root Mean Square Layer Normalization* (1910.07467) | `zhang2019rmsnorm` | whitepaper §5.2 — the origin of RMSNorm, and the only LayerNorm→RMSNorm swap measured on an encoder-decoder at `d_model = 512` with 8 heads (`pilot-40M`'s geometry): +0.2/0.0 BLEU, 6.9% off the step |
| *Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer* (1910.10683) | `raffel2020t5` | whitepaper §5.1/§5.2 — the canonical from-scratch encoder-decoder SCMD silently departs from on four lines, plus §3.2's **iso-parameter** depth comparison under a denoising objective (+1.93 GLUE for depth) and the params-vs-FLOPs matching argument behind R4 |
| *On Layer Normalization in the Transformer Architecture* (2002.04745) | `xiong2020onlayernorm` | whitepaper §5.2 — the derivation behind "pre-norm": last-layer gradient scale `O(d√ln d)` for post-LN against `O(d√(ln d / L))` for pre-LN, with MT and BERT-base arms; also prices SCMD's 2,000 warmup steps as optional rather than load-bearing |
| *The Depth-to-Width Interplay in Self-Attention* (2006.12467) | `levine2020depthwidth` | whitepaper §5.2 — a fitted optimal depth per parameter count over models from 10⁶ to 6×10⁸ (23 layers at 125M), and the only source reporting the **too-deep** failure at small sizes |
| *Rethinking Embedding Coupling in Pre-trained Language Models* (2010.12821) | `chung2021rethinking` | whitepaper §5.3 — the tying source `geiping2023cramming` and `warner2024modernbert` both cite; naive untying is +0.4 average, the real lever is decoupling the **shapes**, which SCMD's tie forbids |
| *How to Train BERT with an Academic Budget* (2104.07705) | `izsak2021budget` | whitepaper §5.2/§5.4 — the "train large under a fixed wall clock" pole of the budget question (24 layers, ~4×RTX-3090-days), and the sparse-token-prediction head trick SCMD's spec does not have |
| *Primer: Searching for Efficient Transformers for Language Modeling* (2109.08668) | `so2021primer` | whitepaper §5.2 — squared ReLU as a **parameter-free** substitute for a GLU gate, validated from 20M up; and the authors' own measured warning that decoder-only AR architecture results do not transfer to encoder-decoder masked LMs |
| *Scale Efficiently: Insights from Pre-training and Fine-tuning Transformers* (2109.10686) | `tay2022scale` | whitepaper §5.2 — 100+ T5 **encoder-decoder** checkpoints with depth, width, `d_kv` and head count scaled independently; the `Small 32EL` row scales only the encoder and beats a 1.6× larger model downstream while having the worst pre-training loss in the table |
| *NormFormer: Improved Transformer Pretraining with Extra Normalization* (2110.09456) | `shleifer2021normformer` | whitepaper §5.2 and R8 — pre-norm's own gradient-magnitude mismatch and three cheap fixes, measured from **125M** including a masked-LM arm; its 125M rows also show a 5× peak-LR change moving perplexity by 0.02 |
| *Foundation Transformers (MAGNETO)* (2210.06423) | `wang2022magneto` | whitepaper §5.2/§5.1 — Sub-LN plus a DeepNet-derived **encoder-decoder** initialisation with separate encoder and decoder constants and an explicit cross-attention policy; masked-LM and 18+18-layer `d=512` MT arms |
| *Cramming: Training a Language Model on a Single GPU in One Day* (2212.14034) | `geiping2023cramming` | whitepaper §5.2/§5.4 — the closest published budget to SCMD's (one consumer GPU, one day, masked LM from scratch) with every architecture line re-ablated; the one source that finds deep-and-narrow, GLU compensation, extra LNs and embedding decoupling all worthless |
| *MosaicBERT: A Bidirectional Encoder Optimized for Fast Pretraining* (2312.17482) | `portes2023mosaicbert` | whitepaper §5.2/§8.1 — a seed-resolved (n=5) Pareto curve for a 137M bidirectional encoder; the GLU parameter policy opposite to Cramming's, plus a measured claim that LayerNorm runs safely in bf16 |
| *Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder* (2412.13663) | `warner2024modernbert` | whitepaper §5.2/§5.3 — **149M at `d = 768`, SCMD's `main-150M` budget exactly, spent on 22 layers with a 1.5×d GeGLU FFN**; LayerNorm≈RMSNorm and GeGLU≈SwiGLU ablations at the 8–20B-token scale; hardware shape rules fitted on a basket including the RTX 4090 |
| *2 OLMo 2 Furious* (2501.00656) | `walsh2025olmo2` | whitepaper §5.2 and R8 — the only source that ablates normalisation placement **and** QK-norm together and reports that neither works alone, corroborating `DISCREPANCIES.md` G-2's confound; also abandons depth-scaled init for a flat `N(0, 0.02)` |
| *Deep Encoder, Shallow Decoder: Reevaluating Non-autoregressive Machine Translation* (2006.10369) | `kasai2021deepshallow` | §5.2 — Depth reallocated from the decoder to the encoder is free under autoregressive decoding and costs quality under parallel decoding |
| *Probing Word Translations in the Transformer and Trading Decoder for Encoder Layers* (2003.09586) | `xu2021tradinglayers` | §5.2 — Trading decoder layers for encoder layers improves quality to a point and collapses at a 1-layer decoder |
| *Learning Deep Transformer Models for Machine Translation* (1906.01787) | `wang2019deeptransformer` | §5.2 — At ~144M an encoder-depth allocation matches a 257M width allocation; post-norm does not train deep encoders |
| *On the Sub-layer Functionalities of Transformer Decoder* (2010.02648) | `yang2020sublayer` | §5.1, §5.2 — Cross-attention, not decoder self-attention or the decoder FFN, is the load-bearing decoder sub-layer |
| *Are Sixteen Heads Really Better than One?* (1905.10650) | `michel2019heads` | §5.2 — Encoder-decoder attention depends on multi-headedness far more than self-attention does |
| *Sharing Attention Weights for Fast Transformer* (1906.11024) | `xiao2019sharedattention` | §5.2, §5.4 — The cross-attention distribution is layer-redundant; recomputing it every 3rd layer is free |
| *ALBERT: A Lite BERT for Self-supervised Learning of Language Representations* (1909.11942) | `lan2020albert` | §5.2, §5.3 — Cross-layer sharing acts as a regulariser; attention parameters are shareable, FFN parameters are not |
| *Subformer: Exploring Weight Sharing for Parameter Efficiency in Generative Transformers* (2101.00234) | `reid2021subformer` | §5.2, §5.3 — Naive all-layer sharing is catastrophic for generation; the first and last layers must stay independent |
| *Lessons on Parameter Sharing across Layers in Transformers* (2104.06022) | `takase2021sharing` | §5.2 — Depth bought by repeating a parameter block beats depth bought with parameters at 61M–149M |
| *Reducing Transformer Depth on Demand with Structured Dropout* (1909.11556) | `fan2020layerdrop` | §5.2, §8.1 — Structured depth dropout makes a deep encoder trainable and is motivated as overfitting control |
| *Looped Diffusion Language Models* (2605.26106) | `lee2026loopmdm` | §5.2 — Depth still pays inside a masked diffusion model; denoising steps do not substitute for it |
| *Recursive Scaling in Masked Diffusion Models* (2606.18022) | `carballo2026recursivemdm` | §5.2, §8.1 — Recursive depth substitutes for parameters and partially for denoising steps on combinatorial tasks |
| *Improving Transformer Optimization Through Better Initialization* (ICML 2020 (PMLR 119)) | `huang2020tfixup` | §5.2, §8.1 — Encoder and decoder want different initialisation scales; warmup is removable; depth overfits past ~50 layers on small data |
| *Low-Rank Bottleneck in Multi-head Attention Models* (2002.07028) | `bhojanapalli2020lowrank` | §5.2 — `head_dim = d/h` imposes a rank constraint relative to sequence length |
| *Scaling Laws with Vocabulary: Larger Models Deserve Larger Vocabularies* (2407.13623) | `tao2024scalingvocab` | §5.3, §2.3 — Vocabulary parameters should scale slower than body parameters, and the optimum falls under data constraint |
| *Revisiting the Architectures like Pointer Networks to Efficiently Improve the Next Word Distribution, Summarization Factuality, and Beyond* (2305.12289) | `chang2023pointer` | §5.3, R9 — The merging rule for a pointer head (gate vs shared softmax) is within noise; the benefit is extra output rank |

**Context length — positional design, the many-short-sequences regime, retrieval position bias**

| work | key | relation |
|---|---|---|
| *CoLT5: Faster Long-Range Transformers with Conditional Computation* (2303.09752) | `ainslie2023colt5` | Note first that independent encoding made the ATTENTION cheap, not the ENCODER: SCMD's encoder cost is 12*n_s*d^2*L applied to… |
| *Dense X Retrieval: What Retrieval Granularity Should We Use?* (2312.06648) | `chen2024densex` | Measure realised slot token occupancy in corpus_v2 and pack. At a fixed budget, finer/denser units beat coarser ones by +1.6 to… |
| *The Power of Noise: Redefining Retrieval for RAG Systems* (2401.14887) | `cuconasu2024powerofnoise` | Treat the retrieval_hard mixture fraction as a hyperparameter to ablate rather than a fixed design. One high-scoring non-answer… |
| *FiDO: Fusion-in-Decoder optimized for stronger performance and faster inference* (2212.08153) | `dejong2023fido` | **contradicts §:** FiDO's asymmetric-decoder result (shrinking the decoder to encoder size costs a mean 3.4 EM) argues SCMD's 4-enc/6-dec and… |
| *Transformer Language Models without Positional Encodings Still Learn Positional Information* (2203.16634) | `haviv2022nopos` | **contradicts §:** SCMD specifies learned absolute positional embeddings. At 125M on the Pile that is 2.10 ppl (9.5%) worse than ALiBi and 0.55… |
| *FiD-Light: Efficient and Effective Retrieval-Augmented Text Generation* (2209.14290) | `hofstatter2023fidlight` | Do not compress the per-slot memory. FiDO's independent re-measurement puts token-sparse encoder-output compression at -10.2 EM… |
| *RAGGED: Towards Informed Design of Scalable and Stable RAG Systems* (2403.09040) | `hsia2025ragged` | Run the pilot at K in {16, 32, 64} with coverage held constant on the K=16 subset and read verified pass@1, not loss.… |
| *Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering* (2007.01282) | `izacard2021fid` | **contradicts §:** SCMD encodes premises WITHOUT conditioning on the target; FiD, the architecture SCMD copies, conditions every passage on the… |
| *Perceiver IO: A General Architecture for Structured Inputs & Outputs* (2107.14795) | `jaegle2022perceiverio` | Skip the bottleneck, take layer-sparse cross-attention instead. Table 1 shows 8x input compression (2048 to 256 latents) loses… |
| *The Impact of Positional Encoding on Length Generalization in Transformers* (2305.19466) | `kazemnejad2023nope` | If SCMD moves off learned absolute, choose T5's relative bias: this paper ranks it first among explicit schemes (above ALiBi and… |
| *Rethinking Positional Encoding in Language Pre-training* (2006.15595) | `ke2021tupe` | **contradicts §:** SCMD's spec adds learned absolute positional embeddings to the token embedding in both stacks. This is the formulation TUPE… |
| *Word Order Matters when you Increase Masking* (2211.04427) | `lasri2022wordorder` | Expect the positional-encoding choice to matter MORE for SCMD than for BERT, and instrument for it: a positional deficiency… |
| *Lost in the Middle: How Language Models Use Long Contexts* (2307.03172) | `liu2024lostinmiddle` | **contradicts §:** Prompted readers saturate around K=20. SCMD's K=64 is justified by S3's 0.99985 sufficiency coverage, which is a different… |
| *Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation* (2108.12409) | `press2022alibi` | T5 relative bias is affordable in SCMD specifically BECAUSE of the block-diagonal geometry. This paper reports T5 bias as… |
| *The Curious Case of Absolute Position Embeddings* (2210.12574) | `sinha2022curiousape` | SCMD is structurally immune to the phase-shift failure (every slot starts at position 0), so this is supporting evidence for the… |
| *Block-Attention for Efficient Prefilling* (2409.15355) | `wang2025blockattention` | Keep independent per-premise encoding: the penalty is -16.2 points when imposed on a full-attention model and -1.3 once trained… |
| *Eliminating Position Bias of Language Models: A Mechanistic Approach* (2407.01100) | `wang2025pine` | **contradicts §:** SCMD's premise slots cannot attend to anything outside themselves. This paper measures that configuration (PCW) as 16.9 points… |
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
| *On Position Embeddings in BERT* (ICLR 2021) | `wang2021posbert` | 13 PEs benchmarked in one bidirectional MLM pre-training setup at 110M; the fully-learnable absolute table tops GLUE (82.2) and is never notably outperformed, while no PE at all costs 5.6 GLUE points and 53 SQuAD F1 |
| *DeBERTa: Decoding-enhanced BERT with Disentangled Attention* (2006.03654) | `he2021deberta` | Moving absolute positions from the input layer to the decoding head is worth 0.1–1.4 points against a from-scratch RoBERTa re-implementation at base scale |
| *Masked Language Modeling and the Distributional Hypothesis* (2104.06644) | `sinha2021maskedorder` | An MLM pre-trained on fully shuffled word order loses only 3.3 GLUE points, but a model with no positional embeddings at all loses far more — the table buys binding, not syntax |
| *What Does BERT Look At?* (1906.04341) | `clark2019bertattention` | Over half of BERT's attention in layers 6–10 lands on `[SEP]` — 1.6% of positions — with near-zero gradient, i.e. a learned no-op |
| *Attention is Not Only a Weight* (2004.10102) | `kobayashi2020attention` | Attention weight and norm-weighted contribution are negatively correlated on `[SEP]` (Spearman −0.69) and uncorrelated on ordinary tokens (−0.06); the sink absorbs weight and moves nothing |
| *Quantizable Transformers* (2306.12929) | `bondarenko2023quantizable` | The softmax's unit-sum constraint forces logits to diverge when a head wants a no-op; gated attention supplies one at ≈`d_model` extra parameters per layer, improving BERT-base MLM perplexity 4.49 → 4.45 and cutting the max activation ∞-norm 735 → 39 |
| *Vision Transformers Need Registers* (2309.16588) | `darcet2024registers` | Bidirectional transformers recycle redundant positions as internal scratch (≈10× output norm, ~2.37% of tokens); `N` learnable register tokens remove the artifact entirely, one suffices, four used |
| *Attention Sinks in Massively Multilingual NMT* (2605.01229) | `mutisya2026attentionsinks` | Non-content source tokens absorb 83–91% of cross-attention mass in NLLB-200; filtering them roughly doubles measured content-level similarity (36.7% → 70.7%) |
| *Set-Encoder* (2404.06912) | `schlatt2025setencoder` | `k = 100` passages encoded in parallel with per-item positions restarting at zero — permutation-invariant by construction, as effective as state-of-the-art listwise re-rankers, at minimal overhead over a pointwise encoder |
| *Boosting Distributed Training Performance of the Unpadded BERT Model* (2208.08124) | `zeng2022boosting` | Only 23.2% of Wikipedia samples reach the padded length; the un-padded layout is a merged `(batch × max_seq_len)` buffer plus a prefix-sum offset array, worth 20–52% on the attention module against Apex FMHA |
| *Data Movement Is All You Need* (2007.00072) | `ivanov2021datamovement` | Tensor contractions are 99.8% of BERT training FLOPs but 61% of runtime; statistical normalization and element-wise ops are 0.2% of FLOPs and 39% of runtime |
| *RAFT: Adapting Language Model to Domain Specific RAG* (2403.10131) | `zhang2024raft` | Fine-tuning with only the gold document is worse than including distractors; the optimal fraction of training examples containing the gold ranges 40–100% and is not 100% in two of three datasets |
| *Lost in the Middle at Birth* (2603.10123) | `chowdhury2026middleatbirth` | The U-shaped position bias is derived in closed form from causal masking plus residual connections and is present at random initialization, identical with and without RoPE (Spearman 0.99) |

**Diffusion-LM hyperparameters — schedules, time sampling, loss weighting, masking, decoding**

| work | key | relation |
|---|---|---|
| *Structured Denoising Diffusion Models in Discrete State-Spaces* (2107.03006) | `austin2021d3pm` | State in §6 that SCMD's `alpha_t = 1 - t` is the *mutual-information-linear* schedule (D3PM §3.2), not an inherited default — it… |
| *Beyond Masked and Unmasked: Discrete Diffusion Models via Partial Masking* (2505.18495) | `chao2025mdmprime` | **contradicts §:** SCMD masks *coarser* than a token half the time. No paper found supports coarser-than-token masking in a diffusion LM; this one… |
| *Continuous diffusion for categorical data* (2211.15089) | `dieleman2022cdcd` | **contradicts §:** The mixed prefix/random conditioning-mask result is direct evidence against SCMD's pure-clean-conditioning design being free. |
| *Unlocking Prompt Infilling Capability for Diffusion Language Models* (2604.03677) | `fujinuma2026infilling` | **contradicts §:** Same clean-conditioning design as `nie2025smdm`, from the training-practice side: 'training practices, not architectural… |
| *Bringing Stability to Diffusion: Decomposing and Reducing Variance of Training Masked Diffusion Models* (2511.18159) | `jia2025stablemdm` | **contradicts §:** SCMD samples `t ~ U(0.001,0.999)` i.i.d. per example. This paper proves that choice is the Pareto-worst unbiased t-sampler, and… |
| *Train for the Worst, Plan for the Best: Understanding Token Ordering in Masked Diffusions* (2502.06768) | `kim2025tokenordering` | **contradicts §:** SCMD specifies confidence (top-probability) ordering, which this paper measures as the weaker of the two oracles by 4.8x on the… |
| *Variational Diffusion Models* (2107.00630) | `kingma2021vdm` | **contradicts §:** whitepaper §6 says 't ~ U(0.001, 0.999)' per example; MDLM, whose parameterisation SCMD adopts, samples t_i ~ U[(i-1)/N, i/N]… |
| *Improved Denoising Diffusion Probabilistic Models* (2102.09672) | `nichol2021improvedddpm` | If SCMD keeps the `1/t` weight, add online importance sampling of `t` with p_t proportional to sqrt(E[L_t^2]) over a history of… |
| *Your Absorbing Discrete Diffusion Secretly Models the Conditional Distributions of Clean Data* (2406.03736) | `ou2024radd` | **contradicts §:** Theorem 2 shows the absorbing-diffusion objective *is* the any-order AR objective, so any C1 advantage must come from… |
| *Path Planning for Diffusion Language Model Sampling* (2502.03540) | `peng2025pathplanning` | **contradicts §:** Table 1 classifies SCMD's sampler as the special case with remasking disabled; the paper's ELBO extension says a non-uniform… |
| *Simple Guidance Mechanisms for Discrete Diffusion Models* (2412.10193) | `schiff2025guidance` | If guidance is added, sweep gamma with an interior optimum in mind: Table 4 shows both AR and MDLM degrade past gamma=2, and the… |
| *Not All Denoising Steps Are Equal: Model Scheduling for Faster Masked Diffusion Language Models* (2604.02340) | `sedykh2026stepsched` | Before fixing the 32/64-step grid, measure step importance the way this paper does (per-timestep loss and KL between… |
| *Simplified and Generalized Masked Diffusion for Discrete Data* (2406.04329) | `shi2024md4` | Stop treating the schedule as a free choice and start treating the *sampling grid* as one: with a linearly-trained model, use the… |
| *Demystifying Diffusion Objectives: Reweighted Losses are Better Variational Bounds* (2511.19664) | `shi2025reweighted` | **contradicts §:** Directly. whitepaper §6/§8.1 specifies the continuous-time NELBO `1/t` weight; this paper says that is the best likelihood… |
| *On the Trainability of Masked Diffusion Language Models via Blockwise Locality* (2604.24832) | `wang2026blockwise` | **contradicts §:** 'isotropic random masking is likely a suboptimal inductive bias for ordered generation' — and the plan's R4 gate as specified is… |
| *Masked Diffusion Models are Secretly Time-Agnostic Masked Models and Exploit Inaccurate Categorical Sampling* (2409.02908) | `zheng2024timeagnostic` | **contradicts §:** The time embedding is provably redundant for masked diffusion (Prop 3.1/3.2), so SCMD's timestep conditioning is capacity spent… |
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

**Pretraining design — optimiser, schedule, batch, HP transfer, stability, repetition**

| work | key | relation |
|---|---|---|
| *When, Where and Why to Average Weights?* (2502.06761) | `ajroldi2025averaging` | **contradicts §:** SCMD evaluates the EMA weights as the deliverable; this says averaging 'cannot fully replace learning rate schedules' and buys… |
| *Straight to Zero: Why Linearly Decaying the Learning Rate to Zero Works Best for LLMs* (2502.15938) | `bergsma2025d2z` | **contradicts §:** SCMD's schedule decays to 1/20 (pilot) and 1/10 (main) of peak — the '10x decay' family this paper shows is dominated at every… |
| *Why Do We Need Weight Decay in Modern Deep Learning?* (2310.04415) | `dangelo2024weightdecay` | **contradicts §:** nothing directly; it establishes that SCMD's regime (Adam + multi-epoch + LM objective) is a cell of the 2x2 that no published… |
| *Scaling Laws and Compute-Optimal Training Beyond Fixed Training Durations* (2405.18392) | `hagele2024cooldown` | **contradicts §:** reports EMA performing WORSE than a 500-step uniform (SWA) window in the same setup, and says neither replaces an explicit LR… |
| *MiniCPM: Unveiling the Potential of Small Language Models with Scalable Training Strategies* (2404.06395) | `hu2024minicpm` | If SCMD adopts WSD, use a >=10% decay phase — 10% is measured sufficient and 2.5% measured insufficient at 0.036B. And schedule… |
| *Analyzing & Reducing the Need for Learning Rate Warmup in GPT Training* (2410.23922) | `kosson2024warmup` | **contradicts §:** SCMD's 2,000 steps is 8x the absolute count at which a comparable-size model with a 7.5x larger batch already gets the full… |
| *Predictable Scale: Part I, Step Law – Optimal Hyperparameter Scaling Law in Large Language Model Pre-training* (2503.04715) | `li2025steplaw` | **contradicts §:** SCMD's peak LR 6e-4 (pilot) / 3e-4 (main) is 2x-10x below Step Law's prediction on every reading of D |
| *An Empirical Study of µP Learning Rate Transfer* (2404.05728) | `lingle2024mutransfer` | **contradicts §:** SCMD uses learnable-affine LayerNorm, the standard 1/sqrt(head_dim) SDPA scale, and torch.optim.AdamW — all three are named… |
| *An Empirical Model of Large-Batch Training* (1812.06162) | `mccandlish2018noisescale` | Implement Appendix A.1's zero-overhead estimator inside SCMD's existing gradient-accumulation loop (micro-batch norm = B_small,… |
| *Spike No More: Stabilizing the Pre-training of Large Language Models* (2312.16903) | `takase2025spike` | **contradicts §:** SCMD's §5 records no embedding scaling factor, which is condition (2) of the paper's two stability conditions |
| *How to set AdamW's weight decay as you scale model and dataset size* (2405.13698) | `wang2025adamwwd` | **contradicts §:** SCMD holds wd = 0.1 across both tiers while halving the LR, which doubles the AdamW timescale between them; and the paper shows… |
| *Fantastic Pretraining Optimizers and Where to Find Them* (2509.02046) | `wen2025optimizers` | **contradicts §:** Figure 1 names peak LR 6e-4 from the GPT-3 recipe — SCMD's exact pilot value — as the under-tuned baseline, with up to 2x speedup… |
| *Should You Mask 15% in Masked Language Modeling?* (2202.08005) | `wettig2023masking` | Reason about SCMD's batch in supervised POSITIONS, not examples: 64 x 384 x E[t] ~ 12,288 with a per-step range of ~25 to… |
| *Small-scale proxies for large-scale Transformer training instabilities* (2309.14322) | `wortsman2023proxies` | **contradicts §:** PyTorch's AdamW couples weight decay to the LR schedule; this paper's independent-decay setting uses lambda=1e-4 and its coupled… |
| *To Repeat or Not To Repeat: Insights from Scaling LLM under Token-Crisis* (2305.13230) | `xue2023repeat` | **contradicts §:** SCMD sets encoder dropout 0.0 and decoder 0.1 — the single-pass convention. Also: the one cell that adds weight decay on top of… |
| *Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer* (2203.03466) | `yang2022mutransfer` | **contradicts §:** SCMD halves the LR from 47M to 145M by convention, which is the standard-parameterisation move muP exists to remove; and its plan… |
| *How Does Critical Batch Size Scale in Pre-training?* (2410.21676) | `zhang2024criticalbatch` | Carry the batch size unchanged from pilot to main (fitted exponent 0.087 in N at fixed data => 10% change over 47M->145M), but do… |
| *How to Scale Your EMA* (2307.13813) | `busbridge2023scaleema` | whitepaper §8.1 EMA 0.999 — the only stated decay↔batch rule (ρ̂ = ρ^κ); at SCMD's 64-example batch a large-batch 0.999 becomes 0.99994, a 16x longer horizon |
| *Demystifying Training-Time Augmentation for Data-Constrained Language Model Pretraining* (2606.16246) | `chen2026augmentation` | whitepaper §8.1 and §2.3/C2 — the closest published run to SCMD's regime: 150M parameters, 75M tokens, 100 epochs on a fixed corpus, WSD schedule, 100 warmup steps, wd 0.033 |
| *On Empirical Comparisons of Optimizers for Deep Learning* (1910.05446) | `choi2019comparisons` | R4's matched-baseline methodology — optimizer/recipe comparisons are dominated by the tuning protocol and flip when the search space moves; also §8.1's unexamined eps 1e-8 |
| *Continual Pre-Training of Large Language Models: How to (re)warm your model?* (2308.04014) | `gupta2023rewarm` | whitepaper §8.1 warmup and P5's bitwise resume — its §4.4 re-warms with the data held fixed, isolating the loss transient as an optimizer-state effect |
| *Scaling Laws and Interpretability of Learning from Repeated Data* (2205.10487) | `hernandez2022repeated` | whitepaper §2.3/C2 — the shape of the repetition penalty (double descent, worst in the middle) and the free diagnostic for it; R1, since the damage lands hardest on copying |
| *Simple and Scalable Strategies to Continually Pre-train Large Language Models* (2403.08763) | `ibrahim2024continual` | whitepaper §8.1 LR schedule — the only cosine-vs-constant-then-anneal comparison from random init on one dataset (405M/300B, matched final loss), and the argument that a cosine commits to a step count |
| *Scaling Laws for Precision* (2411.04330) | `kumar2024precision` | whitepaper §8.1 bf16 autocast — 465 pretraining runs up to 1.7B use BF16 as the infinite-precision reference with no real difference from FP32; and the reason not to chase sub-bf16 |
| *Muon is Scalable for LLM Training* (2502.16982) | `liu2025muon` | whitepaper §8.1 optimiser — the primary source for the strongest AdamW competitor, its two required fixes, and the AdamW/Muon parameter split that falls across SCMD's tied vocab + pointer head |
| *Decoupled Weight Decay Regularization* (1711.05101) | `loshchilov2019adamw` | whitepaper §8.1 wd 0.1 — AdamW itself, and the only scaling rule in the literature whose weight-decay normalisation carries the epoch count T, which is the axis SCMD is extreme on |
| *On the Adequacy of Untuned Warmup for Adaptive Optimization* (1910.04209) | `ma2021warmup` | whitepaper §8.1 warmup 2,000 steps — the closed-form default, linear warmup over 2/(1-beta2) iterations, which is 40 steps at SCMD's beta2 = 0.95 |
| *Small Batch Size Training for Language Models: When Vanilla SGD Works, and Why Gradient Accumulation Is Wasteful* (2507.07101) | `marek2025smallbatch` | whitepaper §8.1 effective batch 64 and beta = (0.9, 0.95) — recommends against gradient accumulation on a single device, and gives the token-half-life rule that prices SCMD's inherited beta2 |
| *Mixed Precision Training* (1710.03740) | `micikevicius2018mixed` | whitepaper §8.1 fp32 master weights — the origin, and the mantissa argument that says how much of SCMD's cosine tail the master copy is rescuing |
| *Exponential Moving Average of Weights in Deep Learning: Dynamics and Benefits* (2411.18704) | `moralesbrotons2024ema` | whitepaper §8.1 EMA 0.999 evaluated instead of the raw weights — the only study of the EMA alone, and the only measurement of its interaction with the LR schedule |
| *torch.manual_seed(3407) is all you need* (2109.08203) | `picard2021seed` | R4's single-seed comparison — a 10,000-seed scan showing a 1.82-point max-min spread against a 0.23-point standard deviation, i.e. a range several sigma wide |
| *The MultiBERTs: BERT Reproductions for Robustness Analysis* (2106.16163) | `sellam2022multiberts` | R4 — 25 pretraining seeds of a 110M bidirectional masked LM, plus the Multi-Bootstrap, which is the missing variance source in SCMD's McNemar plan |
| *Revisiting BFloat16 Training* (2010.06192) | `zamirai2021bfloat16` | whitepaper §8.1 bf16 autocast with fp32 master weights — isolates the whole 16-bit penalty in the weight update, and shows the error floor grows as the step size shrinks |
| *In Search of Adam's Secret Sauce* (2505.21829) | `orvieto2025secretsauce` | §8.1 — Adam's momentum parameters are correlated; `β1 = β2` is near-optimal at 160M–410M, and `(0.9, 0.95)` is measured suboptimal at 410M |
| *Scaling Exponents Across Parameterizations and Optimizers* (2407.05872) | `everett2024exponents` | §8.1 — `eps 1e-8` underflows only once the gradient scale falls to it, which happens with model width around 1.2B |
| *ZClip: Adaptive Spike Mitigation for LLM Pre-Training* (2504.02507) | `kumar2025zclip` | §8.1, §10 R8 — a fixed clipping threshold under-clips as the gradient-norm distribution drifts; it fails to converge at LR 3e-3 where an adaptive rule does not |
| *Optimal Linear Decay Learning Rate Schedules and Further Refinements* (2310.07831) | `defazio2024linear` | §8.1 — the cosine schedule's advantage over linear-to-zero appears only above ~30 epochs; at 117M–3.5B on C4 linear ≥ cosine |
| *Power Scheduler: A Batch Size and Token Number Agnostic Learning Rate Scheduler* (2408.13359) | `shen2024powerscheduler` | §8.1 — the optimal peak LR under WSD is a power law in the token count, so WSD is not token-count agnostic |
| *Beyond Cosine Decay: On the effectiveness of Infinite Learning Rate Schedule for Continual Pre-training* (2503.02844) | `singh2025infiniteschedule` | §8.1 — a constant-plateau schedule matches or beats repeated cosine and removes the re-warm penalty |
| *Analyzing and Improving the Training Dynamics of Diffusion Models* (2312.02696) | `karras2024posthocema` | §8.1 — EMA length is a first-class hyperparameter of a diffusion model's generation metric, best stated as a fraction of training time and tunable post hoc |
| *Drop Dropout on Single-Epoch Language Model Pretraining* (2505.24788) | `liu2025dropdropout` | §8.1 — without repetition, dropout at p = 0.1 and p = 0.3 both underperform p = 0 in masked and AR pretraining |
| *Diffusion Language Models for Speech Recognition* (2604.14001) | `naveriani2026asrdlm` | §6, §8.1 — for a masked-diffusion estimator, mask-count normalisation beats sequence-length normalisation (4.73% → 4.59% WER) |
| *An Empirical Study of Mini-Batch Creation Strategies for Neural Machine Translation* (1706.05765) | `morishita2017minibatch` | §8.1 — unequal per-batch scored-token counts were hypothesised to destabilise training and measured not to |
| *A Sober Look at Progress in Language Model Reasoning: Pitfalls and Paths to Reproducibility* (2504.07086) | `hochlehnert2025soberlook` | §9, §10 R4 — pass@1 has a 5–15-point standard deviation across decoding seeds; ≥30 draws is the minimal reporting standard |
| *Deep Reinforcement Learning at the Edge of the Statistical Precipice* (2108.13264) | `agarwal2021precipice` | §9, §10 R4 — with 3–10 runs per arm, report stratified-bootstrap intervals and probability of improvement rather than point estimates |

**Scaling and the matched comparison — allocation, loss→task transfer, R4 methodology**

| work | key | relation |
|---|---|---|
| *With Little Power Comes Great Responsibility* (2010.06595) | `card2020power` | **contradicts §:** Nothing in the spec directly; it makes explicit that R4's planned test has an unstated precondition (adequate discordance) that… |
| *Theoretical Benefit and Limitation of Diffusion Language Model* (2502.09622) | `feng2025theoreticalmdm` | **contradicts §:** §6's 32 (eval) / 64 (final) denoise steps at Ly=384. The paper's synthetic AR-vs-MDM tables show the largest SER gap in exactly… |
| *What Makes Diffusion Language Models Super Data Learners?* (2510.04071) | `gao2025whatmakes` | **contradicts §:** C2's mechanism claim. If the data-efficiency advantage 'primarily stems from token dropout, rather than the diffusion objective… |
| *Pre-training under infinite compute* (2509.14786) | `kim2026infinitecompute` | **contradicts §:** §8.1's wd=0.1 and, more seriously, the provenance of R_D*: the paper shows Muennighoff et al.'s functional form is monotone in… |
| *Scaling Laws Are Unreliable for Downstream Tasks: A Reality Check* (2507.00885) | `lourie2025unreliable` | **contradicts §:** The inference from prabhudesai2025diffusion's loss crossover to R4's pass@1 gate. Six behaviours are catalogued (linear, inverse,… |
| *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations* (2411.00640) | `miller2024errorbars` | **contradicts §:** Nothing in the spec — it fills a hole in it. R4 pre-registers a direction and a threshold but no n, no K and no MDE, which makes… |
| *Accounting for multiplicity in machine learning benchmark performance* (2303.07272) | `mollersen2025multiplicity` | **contradicts §:** Nothing in the spec; SCMD's pre-registration culture is already the strongest mitigation. The gap is that gates.toml records… |
| *Training Optimal Large Diffusion Language Models* (2510.03280) | `ni2025quokka` | **contradicts §:** Not the spec, but the framing: whitepaper §2.3 justifies 100 epochs as an aggressive repetition bet against overfitting. The only… |
| *Diffusion Language Models are Super Data Learners* (2511.03276) | `ni2025superdata` | **contradicts §:** R4 as a single-checkpoint comparison. Also: the paper's stated mechanism for 'rising val loss does not hurt downstream' is… |
| *Scaling up Masked Diffusion Models on Text* (2410.18514) | `nie2025smdm` | **contradicts §:** R4's 'same parameter count' clause. The 16x is measured in the abundant-data regime and must not be quoted as applying to SCMD's… |
| *A Tale of Two Temperatures: Simple, Efficient, and Diverse Sampling from Diffusion Language Models* (2604.09921) | `olausson2026twotemperatures` | **contradicts §:** §6's confidence-ordered unmasking in combination with C3's repair rounds. A pass@1 gate read on a confidence-ordered sampler does… |
| *How Efficient Are Diffusion Language Models? A Critical Examination of Efficiency Evaluation Practices* (2510.18480) | `peng2025dlmefficiency` | **contradicts §:** Nothing in the model spec — it bears on §5.4's pending numbers and on how the R4 report should frame cost. SCMD's own-codebase,… |
| *Scaling Beyond Masked Diffusion Language Models* (2602.15014) | `sahoo2026scalingbeyond` | **contradicts §:** The implicit assumption that better validation loss means a better prover. Uniform-state diffusion beats both AR and masked… |
| *Autoregressive vs. Masked Diffusion Language Models: A Controlled Comparison* (2603.22075) | `vicentino2026controlled` | **contradicts §:** R4's 'same premise encoder, same parameter count, differing in one flag' — three constraints of which at most two can hold… |
| *Scaling Behavior of Discrete Diffusion Language Models* (2512.10858) | `vonruette2026dlmscaling` | **contradicts §:** §8.1's fixed effective batch of 64 examples and per-tier peak LR. Also flags that masked diffusion is not the best noise type in… |
| *Data-Constrained Language Model Pretraining: Improved Regularization and Scaling Laws* (2606.06888) | `xu2026dataconstrained` | **contradicts §:** §8.1's wd = 0.1 for both arms, and R4's definition of 'matched' as same-value-everywhere. The paper names insufficient AR… |
| *DenseFormer: Enhancing Information Flow in Transformers via Depth Weighted Averaging* (2402.02622) | `pagliardini2024denseformer` | §5.2, C2 — Depth-weighted averaging over previous blocks; data efficiency at fixed parameters and no added activation memory |
| *Hyper-Connections* (2409.19606) | `zhu2025hyperconnections` | §5.2, R8 — The residual stream widened to n streams; n=1 is worse than a residual connection, so width is the mechanism |
| *MUDDFormer: Breaking Residual Bottlenecks in Transformers* (2502.12170) | `xiao2025muddformer` | §5.2, §5.1 — Dynamic per-position, per-input-stream dense connections at 0.23% parameters; the arm nearest SCMD's scale |
| *mHC: Manifold-Constrained Hyper-Connections* (2512.24880) | `xie2025mhc` | §5.2, §5.4, R8 — The Birkhoff constraint restoring identity mapping, and the honest price of the n-wide residual stream |
| *DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence* (2606.19348) | `deepseekai2026v4` | §5.2 — mHC shipped in a frontier model at >32T tokens; adoption evidence, not an effect size |
| *go-mHC: Direct Parameterization via Generalized Orthostochastic Matrices* (2604.02309) | `dandachi2026gomhc` | §2.3 — Residual-stream count proposed as a scaling axis; unrefereed, and the one measurement says it saturates by n=4 |
| *TBP-mHC: Full Expressivity through Transportation Polytopes* (2605.21724) | `lyubinin2026tbpmhc` | §5.4 — The doubly-stochastic parameterisation cost menu; unrefereed, held for the menu only |
| *MobileLLM-R1: Exploring the Limits of Sub-Billion Language Model Reasoners* (2509.24945) | `zhao2026mobilellmr1` | §5.2, §5.3 — What the MobileLLM lab ships two years on: 15 layers at 140M, explained by a 128k vocabulary rather than a depth reversal |
| *Random Search for Hyper-Parameter Optimization* (JMLR 13) | `bergstra2012randomsearch` | §8.1, §11 — Random beats grid when few axes matter and you do not know which; the indictment of one-axis-at-a-time sweeps. NO_PDF |
| *Hyperband: A Novel Bandit-Based Approach* (1603.06560) | `li2018hyperband` | §8.1, §11 — Allocating a fixed budget across arms once a cheap early signal exists |
| *Non-stochastic Best Arm Identification* (1502.07943) | `jamieson2016successivehalving` | §11 — The successive-halving primitive and the n-vs-B/n trade |
| *A System for Massively Parallel Hyperparameter Tuning* (1810.05934) | `li2020asha` | §11 — Asynchronous halving; held for what the single-GPU sequential case loses |
| *BOHB: Robust and Efficient HPO at Scale* (1807.01774) | `falkner2018bohb` | §11 — The budget threshold at which model-based search starts to pay |
| *Practical Bayesian Optimization of ML Algorithms* (1206.2944) | `snoek2012practicalbo` | §11 — The GP-BO baseline when one evaluation costs hours |
| *Bayesian Optimization is Superior to Random Search* (2104.10201) | `turner2021bbo` | §11 — Counter-evidence to Bergstra; the warping does much of the work |
| *Population Based Training of Neural Networks* (1711.09846) | `jaderberg2017pbt` | §8.1 — Schedule-as-search; SCMD's cosine is a decided object, not a searched one |
| *Freeze-Thaw Bayesian Optimization* (1406.3896) | `swersky2014freezethaw` | §11 — Learning-curve extrapolation over checkpoints already on disk |
| *Show Your Work: Improved Reporting of Experimental Results* (1909.03004) | `dodge2019showyourwork` | §9, R4 — Expected performance as a function of budget: how to report one seed per arm honestly |
| *Accounting for Variance in ML Benchmarks* (2103.03098) | `bouthillier2021accounting` | §9 — How many seeds and which variance sources; more sources beat more seeds at 51x less compute |
| *Cyclical Learning Rates for Training Neural Networks* (1506.01186) | `smith2017lrrange` | §8.1 — The LR range test: minutes, one arm, and it bears on the 2-10x peak-LR discrepancy |
| *Optuna: A Next-generation HPO Framework* (1907.10902) | `akiba2019optuna` | §11 — Pruning-API semantics, for what a sweep driver would have to grow |

**The RL/GFN sampler-policy surface (added 2026-08-11)** — the maintainer's four citations from
the executive decision that opened the trainable-denoising-policy phase (`plan/P12-rl/`); the
sampler question §6 fixed by heuristic becomes a policy.

| work | key | relation |
|---|---|---|
| *Learning Unmasking Policies for Diffusion Language Models* (2512.09106) | `jazbec2025unmasking` | §6 sampling — masked-diffusion sampling as an MDP, dLLM as environment; lightweight confidence-reading policy trained with GRPO; the direct precedent for the P12 environment |
| *Attention-Based Sampler for Diffusion Language Models* (2604.08564) | `zhou2026attnsampler` | §6 sampling — unmasking-order selection is NP-hard; attention-column-sum rule as a training-free control arm |
| *Dream 7B: Diffusion Large Language Models* (2508.15487) | `ye2025dream` | §6/§8.1 — sampler-aware training at 7B (context-adaptive token-level noise rescheduling); AR-init caveat adjacent to R11 |
| *Diffusion Probe: Generated Image Result Prediction Using CNN Probes* (2602.23783) | `cui2026diffusionprobe` | cross-domain (cs.CV) — a lightweight CNN probe on early diffusion state predicts final quality and steers sampling; mechanism precedent for the policy shape, never a number |

**The graph-tokenization and lossy-graph-embedding surface (added 2026-08-17)** — the depth-`k`
signature question: a typed lambda-term is a labelled graph, so what is a depth-`k` encoding of one
that is less naive than tokenizing its source text? Five lanes, 46 entries, none adopted and none
supplying a figure to this document. The reading is `doc/signature-tokenization-literature.md`;
the measurements it prices against are `doc/signature-tokenization.md`'s, all report-only.

| work | key | relation |
|---|---|---|
| *ENIGMA: Efficient Learning-based Inference Guiding Machine* (1701.06532) | `jakubuv2017enigma` | §7.1 — term walks of length 3 as a feature multiset; the origin of depth-k term features, and not what a linearised key path is |
| *ENIGMA-NG: Efficient Neural and Gradient-Boosted Inference Guidance for E* (1903.03182) | `chvalovsky2019enigmang` | §7.1 — vertical (depth) vs horizontal (breadth) term-tree features; the engineered/learned cost boundary inside a prover loop |
| *ENIGMA Anonymous: Symbol-Independent Inference Guiding Machine* (2002.05406) | `jakubuv2020enigmaanon` | §7.1, R1 — arity-based symbol anonymisation; renaming invariance by construction, and the feature merging it costs |
| *Hammering Mizar by Learning Clause Guidance* (1904.01677) | `jakubuv2019mizar` | §7.1 — feature hashing at large-ITP-library scale; a short representation is not obviously a worse one |
| *Fast and Slow Enigmas and Parental Guidance* (2107.06750) | `goertzel2021parental` | §7.1 — the cheap-code/expensive-code cascade; a fast engineered code pre-filtering for a slow learned one |
| *PaMpeR: Proof Method Recommendation System for Isabelle/HOL* (1806.07239) | `nagashima2018pamper` | §7.1 — 108 hand-written assertions as a whole representation, deliberately independent of user-defined constants |
| *Learning-Assisted Automated Reasoning with Flyspeck* (1211.7012) | `kaliszyk2012flyspeck` | §7.1, §5.2 — four variable-normalisation arms over a typed library; what collapsing all variables to one symbol removes |
| *Learning Guided Automated Reasoning: A Brief Survey* (2403.04017) | `blaauwbroek2024lgarsurvey` | §7.1 — the premise-feature lineage from symbol overlap to term graphs, and TF-IDF weighting as what made it work |
| *Fingerprint Indexing for Paramodulation and Rewriting* (IJCAR 2012) | `schulz2012fingerprint` | §5.2, §7.1 — a fixed-width vector of sampled term positions; the term-indexing family Lean's DiscrTree belongs to |
| *Simple and Efficient Clause Subsumption with Feature Vector Indexing* (LNAI 7788) | `schulz2013fvindexing` | §5.2 — cheap order-free numeric summaries, with the feature list itself as the tuning surface |
| *Premise Selection for Theorem Proving by Deep Graph Embedding* (1709.09994) | `wang2017deepgraph` | §5.1, §7.1 — renaming invariance by rewiring rather than deletion; treelets as learned horizontal features |
| *Graph Representations for Higher-Order Logic and Theorem Proving* (1905.10006) | `paliwal2019graphrepr` | §7.1, R1 — the controlled representation ablation: subexpression sharing helps, variable blinding costs 12.6 points |
| *Property Invariant Embedding for Automated Reasoning* (1911.12073) | `olsak2019property` | §5.1, R1 — invariance under variable, symbol and clause reordering by construction; 65% of symbol names recovered from structure |
| *Graph2Tac: Online Representation Learning of Formal Math Concepts* (2401.02949) | `blaauwbroek2024graph2tac` | §7.3 — hierarchical definition embeddings in dependent type theory, worth 1.5x on theorems solved for unseen definitions |
| *The Tactician's Web of Large-Scale Formal Knowledge* (2401.02950) | `blaauwbroek2024tacticianweb` | §4, §5.2 — names as binder edges; two terms are equal iff their graph encodings are bisimilar |
| *Improving GNN Representations of Logical Formulae with Subgraph Pooling* (1911.06904) | `crouse2019subgraphpooling` | §5.1 — the failure mode of purely local depth-k summaries, and the DAG rather than the tree as the object |
| *A Study of Continuous Vector Representations for Theorem Proving* (2101.09142) | `purgal2021study` | §5.2 — recoverability as the criterion: decoders trained off the embedding to recover the top symbol and subtrees |
| *An Ensemble Approach for ATP Based on Name Invariant Graph Neural Representations* (2305.08676) | `fokoue2023ensemble` | §5.1 — name-invariance and computation cost stated as a trade rather than a free consequence |
| *A Survey on Deep Learning for Theorem Proving* (2404.09939) | `li2024dltpsurvey` | §1.1, §7.1 — the outside map of the structural line, and the premise-selection definition C1 inverts |
| *Discrete Tokenization for Multimodal LLMs: A Comprehensive Survey* (2507.22920) | `li2025discretetokensurvey` | §4 — the VQ taxonomy, and the three failure modes that decide whether a learned premise code is viable |
| *Let Your Graph Do the Talking: Encoding Structured Data for LLMs* (2402.05862) | `perozzi2024graphtoken` | §5.1, §4 — a learned structural prefix against a written-out one; soft tokens usable in the encoder, not the decoder |
| *Talk like a Graph: Encoding Graphs for Large Language Models* (2310.04560) | `fatemi2023talklikeagraph` | §4 — encoding choice, task and the object's own structure all change the outcome; the case against one depth for all premises |
| *Graph2text or Graph2token: A Perspective of LLMs for Graph Learning* (2501.01124) | `yu2025graph2token` | §4 — the two-paradigm split the candidate menu is built on: render as text, or emit tokens directly |
| *Revisiting Graph-Tokenizing LLMs: A Systematic Evaluation of Graph Token Understanding* (2605.03514) | `zhang2026graphtokeneval` | §9 — graph tokens present and attended to but not used; the reason a signature channel needs a gold-control from step 1 |
| *Recommender Systems with Generative Retrieval* (2305.05065) | `rajput2023tiger` | §4, §7.3 — a tuple of residual-quantized codewords as an identifier, and its cold-start generalisation |
| *Generative Recommendation with Semantic IDs: A Practitioner's Handbook* (2507.22224) | `ju2025semanticidhandbook` | §4 — the ablation companion, and the warning that this is a research project rather than an adopted recipe |
| *VQGraph: Rethinking Graph Representation Space for Bridging GNNs and MLPs* (2308.02117) | `yang2023vqgraph` | §4 — a VQ tokenizer whose codes are local substructures; a learned Weisfeiler-Lehman relabelling |
| *Learning Graph Quantized Tokenizers* (2410.13798) | `wang2024gqt` | §4 — tokenizer training decoupled from model training, and hierarchical residual codes that degrade gracefully under truncation |
| *Node Identifiers: Compact, Discrete Representations for Efficient Graph Learning* (2405.16435) | `luo2024nodeids` | §5.4 — how small a structural code can be, and one code per neighbourhood radius instead of one truncation depth |
| *Weisfeiler-Lehman Graph Kernels* (JMLR 12, 2011) | `shervashidze2011wl` | §5.2 — the formal parent of depth-k tokenization: a compressed label is a canonical name for a height-i subtree pattern |
| *How Powerful are Graph Neural Networks?* (1810.00826) | `xu2018gin` | §5.1 — neighbourhood aggregation is bounded by 1-WL, and reaching that bound requires an injective multiset aggregation |
| *Weisfeiler and Leman Go Neural: Higher-order Graph Neural Networks* (1810.02244) | `morris2018wlneural` | §5.1 — the same bound independently, plus refinement dimension as a second knob beside depth |
| *Weisfeiler and Leman go Machine Learning: The Story so far* (2112.09992) | `morris2021wlsurvey` | §7.1 — subgraph-enumeration representations compare by exact match, so near-misses get no credit |
| *graph2vec: Learning Distributed Representations of Graphs* (1707.05005) | `narayanan2017graph2vec` | §4 — rooted subgraphs as words; a d-hop neighbourhood is not a d-prefix of a linearisation |
| *subgraph2vec: Learning Distributed Representations of Rooted Sub-graphs* (1606.08928) | `narayanan2016subgraph2vec` | §4 — diagonal dominance: the substructure vocabulary grows faster than sharing, which bounds a hashed depth-k alphabet |
| *Anonymous Walk Embeddings* (1805.11921) | `ivanov2018anonymouswalk` | §5.2 — first-occurrence patterns reconstruct a bounded-radius subgraph exactly, so anonymisation need not delete co-reference |
| *Faster Kernels for Graphs with Continuous Attributes via Hashing* (1610.00064) | `morris2016hashkernels` | §4 — hashing a structural label into a bounded alphabet, and explicit feature maps as the tokenizability criterion |
| *On the Bottleneck of Graph Neural Networks and its Practical Implications* (2006.05205) | `alon2020bottleneck` | §5.4 — over-squashing: exponentially growing k-hop information compressed into a fixed-size vector; deeper is not simply better |
| *Survey and Taxonomy of Lossless Graph Compression* (1806.01799) | `besta2018compression` | §4 — the lossless/lossy vocabulary, and the absence of a comparable taxonomy for the lossy half |
| *Hashing Modulo Alpha-Equivalence* (2105.02856) | `maziarz2021hashingalpha` | §5.2 — de Bruijn indexing does not give subterm alpha-invariance, and its false positives survive unique naming |
| *Hashing Modulo Context-Sensitive Alpha-Equivalence* (2401.02948) | `blaauwbroek2024hashingcontext` | §5.2 — context-sensitive alpha-equivalence coincides with bisimulation on term graphs, with an O(n log n) canonical hash |
| *Novel positional encodings to enable tree-based transformers* (NeurIPS 2019) | `shiv2019treepe` | §5.1, §5.3 — tree position in the positional encoding rather than in the tokens; incompatible as stated with subexpression sharing |
| *Position Information in Transformers: An Overview* (2102.11090) | `dufter2021positioninfo` | §5.1 — the three injection points for positional signal, and the multiset a sequence becomes without one |
| *AST-T5: Structure-Aware Pretraining for Code Generation and Understanding* (2401.03003) | `gong2024astt5` | §6 — structure entering a denoising objective with no architecture change: spans aligned to AST subtrees |
| *Structure-Aware Fill-in-the-Middle Pretraining for Code* (2506.00204) | `gong2025astfim` | §6, C3 — masking complete subtrees beats random-character masking by up to 5 pts; mask distribution matched to real edits |
| *TokDrift: When LLM Speaks in Subwords but Code Speaks in Grammar* (2510.14972) | `li2025tokdrift` | §4 — subword tokenization of code is grammar-blind, and the damage originates in the early embeddings |

**The solution hunt (added 2026-08-17)** — round 2 to the tier above: what could be *built* rather
than what the literature *is*. Three lanes — Lean interaction and verification throughput,
constrained decoding for masked diffusion, and representation for the combinatorics of tactic and
premise selection. 34 entries, none adopted, none supplying a figure to this document. The reading
is `doc/integration-candidates.md`.

| work | key | relation |
|---|---|---|
| *Pantograph: A Machine-to-Machine Interaction Interface ... in Lean 4* (2410.16429) | `aniva2024pantograph` | §11 — a machine-facing Lean 4 API and REPL; before/after goal states per tactic, the payload a verifier needs for verifier-guided repair |
| *Keep the Proof State Live: Snapshotting for Efficient Tactic Search in Lean 4* (2605.25556) | `shen2026snapshotting` | §9, §11 — import loading and theorem-body elaboration are >99% of per-branch cost; snapshot once at the sorry boundary, 9.7x, growing with branch count |
| *miniCTX: Neural Theorem Proving with (Long-)Contexts* (2408.03350) | `hu2024minictx` | §7.3, §9 — proving under context unseen in training, and the finding that miniF2F cannot see the difference |
| *LeanExplore: A search engine for Lean 4 declarations* (2506.11085) | `asher2025leanexplore` | §7.1 — a hybrid Lean retriever: semantic embedding, BM25+, and a PageRank score over the library reference graph |
| *lean-smt: An SMT tactic for discharging proof goals in Lean* (2505.15796) | `mohamed2025leansmt` | §3.1, R7 — proof-reconstructing automation, and the ambient-reach floor every added tactic raises |
| *DSLean: A Framework for Type-Correct Interoperability Between Lean 4 and External DSLs* (2602.18657) | `rowney2026dslean` | §4 — specification-driven bidirectional translation between Lean expressions and an external syntax |
| *A Comprehensive Survey of the Lean 4 Theorem Prover* (2501.18639) | `tang2025leansurvey` | §3 — the outside map of Lean 4's architecture, metaprogramming and elaboration |
| *Constrained Decoding of Diffusion LLMs with Context-Free Grammars* (2508.10111) | `muendler2025constraineddiffusion` | §6 — the first CFG-constrained decoding for diffusion models, by reduction to additive infilling |
| *Constrained Decoding for Diffusion Language Models via Efficient Inference over Finite Automata* (2607.07026) | `dang2026automatadiffusion` | §6 — per-position masking is unsound under a factorized mean field; exact constrained posterior for finite automata |
| *EPIC: Efficient and Parallel Inference under CFG Constraints for Diffusion Language Models* (2606.00722) | `jin2026epic` | §6, §5.4 — CFG constraining costs up to 4x and erodes parallel decoding; three named recoveries |
| *Lookahead-then-Verify: Reliable Constrained Decoding for Diffusion LLMs* (2602.00612) | `zhang2026lookahead` | §6 — why prefix-based grammar parsers do not port to a denoiser; extendability as the right invariant |
| *Beyond Autoregression: An Empirical Study of Diffusion LLMs for Code Generation* (2509.11252) | `li2025diffusioncode` | §2.3, R6 — diffusion competitive with autoregressive on code at scale, with stronger length extrapolation |
| *The Alignment Problem in Constrained Code Generation* (2606.21619) | `biagiola2026alignment` | §6, §9 — an incomplete constrainer is worse than none; only ~6% of compilation errors are purely syntactic |
| *Grammar-Aligned Decoding* (2405.21047) | `park2024grammaraligned` | §6, §9 — constrained decoding distorts the sampled distribution, which is the property pass@k ranks on |
| *SynCode: LLM Generation with Grammar Augmentation* (2403.01632) | `ugare2024syncode` | §6 — soundness and completeness with respect to a CFG, via an offline DFA mask store |
| *XGrammar: Flexible and Efficient Structured Generation Engine* (2411.15100) | `dong2024xgrammar` | §5.4 — context-independent versus context-dependent tokens, and near-zero overhead when co-designed |
| *Guiding LLMs The Right Way: Fast, Non-Invasive Constrained Generation* (2403.06988) | `beurerkellner2024domino` | §4 — subword vocabularies do not align with syntactic constraints, and misalignment impairs accuracy |
| *A Minimalist Proof Language for Neural Theorem Proving over Isabelle/HOL* (2507.18885) | `xu2025minimalistproof` | §6, §11 — shrink the emittable proof language instead of constraining it; 10 operations, ~85% translation |
| *Learning Structure-Aware Representations of Dependent Types* (2402.02104) | `kogkalidis2024quill` | §5.1, §7.1 — structural rather than nominal representation of dependent types; de Bruijn indices resolved to binder pointers; dependency levels encoded into a dynamic table |
| *MLFMF: Data Sets for Machine Learning for Mathematical Formalization* (2310.16005) | `bauer2023mlfmf` | §3.2, §7.1 — Lean and Agda libraries published as a reference network plus per-entry syntax trees |
| *egg: Fast and Extensible Equality Saturation* (2004.03082) | `willsey2020egg` | §5.2, C1 — the data structure for the combinatorics of rewriting a term with a set of lemmas |
| *Slotted E-Graphs: First-Class Support for (Bound) Variables in E-Graphs* (PLDI 2025) | `schneider2025slottedegraphs` | §5.2 — bound variables as a first-class feature; terms differing only by variable names represented uniquely |
| *Categorical E-Graphs for Lambda Calculi* (2505.00807) | `tiurin2025categoricalegraphs` | §5.2 — the second 2025 approach to binders in e-graphs, via hierarchical hypergraphs and DPO rewriting |
| *Lifting E-Graphs: A Function Isn't a Constant* (2606.22734) | `zucker2026liftingegraphs` | §5.2 — a third approach, via thinning bitvectors; unrefereed, held for the mechanism only |
| *Learning to Prove Theorems via Interacting with Proof Assistants* (1905.09381) | `yang2019astactic` | §6 — tactics generated as abstract syntax trees under a fixed context-free grammar |
| *HOList: An Environment for Machine Learning of Higher-Order Theorem Proving* (1904.03241) | `bansal2019holist` | §5.3, R9 — the (tactic, arguments) action space, and the environment behind the graph-representation ablation |
| *Generating Correctness Proofs with Neural Networks* (1907.07794) | `sanchezstern2019proverbot` | §5.3 — separate tactic and argument heads at small scale, as the structured-decoder control arm |
| *TacticZero: Learning to Prove Theorems from Scratch with Deep RL* (2102.09756) | `wu2021tacticzero` | §11 — proof search and tactic-argument prediction learned end-to-end, with a set of derivation paths as state |
| *Learning to Prove Theorems by Learning to Generate Theorems* (2002.07019) | `wang2020generatetheorems` | §11 — the derivation DAG walked forward as a generator, so the walk is the proof |
| *Abstract Syntax Networks for Code Generation and Semantic Parsing* (1704.07535) | `rabinovich2017asn` | §6 — the well-formedness, well-typedness, executability ladder, and structured-but-not-synchronous outputs |
| *A Syntactic Neural Model for General-Purpose Code Generation* (1704.01696) | `yin2017syntacticneural` | §6 — the grammar as prior knowledge, and ASTs as supervision a parser supplies for free |
| *TranX: A Transition-based Neural Abstract Syntax Parser* (1810.02720) | `yin2018tranx` | §6 — grammar as action space: the target syntax constrains the output space, supplied as external knowledge |
| *Program Synthesis by Type-Guided Abstraction Refinement* (1911.04091) | `guo2019hoogleplus` | §5.2, C1 — type-directed component synthesis; polymorphic components explode the search graph, and abstraction refinement is the answer |
| *Learning Rules Explaining Interactive Theorem Proving Tactic Prediction* (2411.01188) | `zhang2024tacticrules` | §7.1 — AST-path features and their pre-computation cost, used to filter an existing selector rather than replace it |

**The P17 pad-overweight / measured-LR / optimiser surface (added 2026-09-16)** — the library half
of `doc/p16-literature.md`: `<pad>`/`<eos>` handling in diffusion LMs, schedules under repetition,
curvature and gradient-noise measurement, and Muon/SAM as optimiser candidates. 19 entries, none
adopted, none supplying a figure to this document.

| work | key | relation |
|---|---|---|
| *Gradient Descent on Neural Networks Typically Occurs at the Edge of Stability* (2103.00065) | `cohen2021eos` | §8.1 — full-batch GD sharpness rises to and hovers at 2/η; the vocabulary for reading a step against its stability threshold |
| *Adaptive Gradient Methods at the Edge of Stability* (2207.14484) | `cohen2022adaptive` | §8.1 — Adam's preconditioned sharpness equilibrates at 38/η (β1 = 0.9); below it in minibatch, further below at small batch |
| *Heavy-Tailed Class Imbalance and Why Adam Outperforms Gradient Descent on Language Models* (2402.19449) | `kunstner2024heavytail` | §6/§8.1 — GD is slow on infrequent classes, Adam much less so; the rare-pointer-class reading |
| *Muon Outperforms Adam in Tail-End Associative Memory Learning* (2509.26030) | `wang2025muontail` | §8.1 — Muon learns tail classes better than Adam, localised to V/O and FFN matrices |
| *Understanding Why Neural Networks Generalize Well Through GSNR of Parameters* (2001.07384) | `liu2020gsnr` | §8.1 — the gradient signal-to-noise ratio of a parameter, defined |
| *Dissecting Adam: The Sign, Magnitude and Variance of Stochastic Gradients* (1705.07774) | `balles2018dissecting` | §8.1 — Adam as sign times a variance adaptation factor; low-GSNR coordinates take shorter steps |
| *What is the Effect of Importance Weighting in Deep Learning?* (1812.03372) | `byrd2019importance` | §6 — a per-class loss weight's effect fades once the training data are separated; the prior against a pad-weight sweep |
| *Sharpness-Aware Minimization for Efficiently Improving Generalization* (2010.01412) | `foret2021sam` | §8.1 — SAM: loss and sharpness minimised together, one hyperparameter ρ, two backprops per step |
| *ASAM: Adaptive Sharpness-Aware Minimization* (2102.11600) | `kwon2021asam` | §8.1 — scale-invariant sharpness for SAM |
| *Sharpness-Aware Minimization Improves Language Model Generalization* (2110.08529) | `bahri2022samlm` | §8.1 — SAM on T5 fine-tuning, gains largest when training data are limited |
| *Surge Phenomenon in Optimal Learning Rate and Batch Size Scaling* (2405.14578) | `li2024surge` | §8.1 — Adam's optimal LR peaks at B = B_noise and scales as √B below it |
| *On the SDEs and Scaling Rules for Adaptive Gradient Algorithms* (2205.10287) | `malladi2022adamsde` | §8.1 — Adam's square-root batch scaling rule, with β and ε adjustments |
| *Understanding Warmup-Stable-Decay Learning Rates: A River Valley Loss Landscape Perspective* (2410.05192) | `wen2024rivervalley` | §8.1 schedule — WSD's stable phase progresses along the river, the decay removes oscillation |
| *Training Dynamics of the Cooldown Stage in WSD Learning Rate Scheduler* (2508.01483) | `dremov2025cooldown` | §8.1 schedule — higher β2 during the cooldown helps, as much as cooldown shape |
| *Why Warmup the Learning Rate? Underlying Mechanisms and Improvements* (2406.09405) | `kalra2024warmup` | §8.1 — warmup moves Adam to lower preconditioned sharpness so a larger target LR is tolerated |
| *PyHessian: Neural Networks Through the Lens of the Hessian* (1912.07145) | `yao2020pyhessian` | §8.1 — power iteration, Hutchinson and SLQ on Hessian-vector products |
| *Dream-Coder 7B: An Open Diffusion Language Model for Code* (2509.01142) | `xie2025dreamcoder` | §6, R10 — excessive padding loss in diffusion-LM SFT; random truncation and a decaying PAD penalty |
| *VoidPadding: Let [VOID] Handle Padding in Masked Diffusion LMs* (2606.17999) | `liu2026voidpadding` | §6, R10 — a single EOS terminator plus a separate never-sampled pad symbol; stop at the leftmost EOS |
| *Diffusion Large Language Models for Visual Speech Recognition* (2605.28456) | `yeo2026dllmvsr` | §6, R10 — zero pad loss breaks model-chosen length (WER 275%); pad supervision restores it |

**The stochastic-to-classical LR phase-transition surface (added 2026-09-17)** — the P17 Phase 0c
follow-up literature review: Langevin/SDE models of SGD, discretization-stability /
edge-of-stability extended to mini-batch, and the noisy-quadratic-model precedent for the
drift-plus-diffusion split `doc/p17-langevin-eos-literature.md` reads Phase 0b/0c's numbers
against. 7 entries, none adopted, none supplying a figure to this document.

| work | key | relation |
|---|---|---|
| *Stochastic Gradient Descent as Approximate Bayesian Inference* (1704.04289) | `mandt2017sgdbayes` | §8.1 — constant-LR SGD as a Markov chain with a stationary distribution; the noise-floor mechanism behind Phase 0b's held-out-loss ordering |
| *On the Validity of Modeling SGD with Stochastic Differential Equations (SDEs)* (2102.12470) | `li2021sdevalidity` | §8.1 — the SDE approximation is formally justified only for tiny LR; direct experimental verification is computationally infeasible, which Phase 0c's branch grid substitutes for |
| *Three Factors Influencing Minima in SGD* (1711.04623) | `jastrzebski2018three` | §8.1 — the LR/batch ratio as the SDE regime's temperature; the precedent for reading Phase 0c's multiplier m as that ratio |
| *Which Algorithmic Choices Matter at Which Batch Sizes? Insights From a Noisy Quadratic Model* (1907.04164) | `zhang2019nqm` | §8.1 — the exactly-solvable model of the drift-plus-diffusion decomposition Phase 0c estimates empirically as drift² = D − S/2 |
| *Edge of Stochastic Stability: Revisiting the Edge of Stability for SGD* (2412.20553) | `andreyev2024eoss` | §8.1 — mini-batch SGD stabilizes Batch Sharpness at 2/η, not the full Hessian's λmax, which is generally smaller |
| *The Origin of Edge of Stability* (2604.20446) | `litman2026originofeos` | §8.1 — a forcing derivation for why curvature is driven toward 2/η from arbitrary initialization |
| *Spectral Edge Dynamics: An Analytical-Empirical Study of Phase Transitions in Neural Network Training* (2603.28964) | `xu2026spectraledge` | §8.1 — a dimensionless adiabatic-parameter pattern for classifying a training regime, structurally analogous to gammaD(m, n) |

**The catapult / large-learning-rate phase surface (added 2026-09-18)** — P17 Phase 0e: whether the
SDE-collapse breakdown between m=10 and m=30 is the catapult phase rather than a novel SCMD
phenomenon. 3 entries, none adopted, none supplying a figure to this document.

| work | key | relation |
|---|---|---|
| *The Large Learning Rate Phase of Deep Learning: The Catapult Mechanism* (2003.02218) | `lewkowycz2020catapult` | §8.1 — loss grows while curvature drops, then converges; distinct from a divergent phase where loss and parameters diverge together |
| *Quadratic Models for Understanding Catapult Dynamics of Neural Networks* (2205.11787) | `zhu2023quadraticcatapult` | §8.1 — the phases as ordered thresholds, and the catapult as a non-linear effect absent from linear models |
| *Catapults in SGD: Spikes in the Training Loss and Their Impact on Generalization Through Feature Learning* (2306.04815) | `zhu2024catapultssgd` | §8.1 — SGD's training-loss spikes are catapults; they occupy a low-dimensional top-eigenvector subspace, and smaller batches produce more |

### Tier N — P17 round-2: catapults mid-training, flatness, schedule laws, critical batch, anomalous diffusion

Added 2026-09-18 by the round-2 review (`doc/p17-literature-round2.md`), which read Tiers K, L and M
claim-by-claim against Phase 0/0b/0c and S37's twelve-arm screen and then searched the five surfaces
those passes left open. 16 entries, none adopted, none supplying a figure to this document. Two are
closures: `roulet2024steppingedge` and `yu2020pcgrad` were already load-bearing in
`doc/p16-literature.md` §3 and were cited there by arXiv id alone.

| work | key | relation |
|---|---|---|
| *The Break-Even Point on Optimization Trajectories of Deep Neural Networks* (2002.09572) | `jastrzebski2020breakeven` | §8.1 — the early phase sets the curvature and gradient-covariance conditioning the rest of the trajectory inherits, so two checkpoints of one run are not two draws of one experiment |
| *Gradient Descent with Polyak's Momentum Finds Flatter Minima via Large Catapults* (2311.15051) | `phunyaphibarn2024largecatapults` | §8.1 — catapults under momentum, which every SCMD optimiser has and no Tier M entry studies; momentum makes them larger |
| *Loss Spike in Training Neural Networks* (2305.12133) | `li2024lossspike` | §8.1 — a mechanism for the shape of a loss spike: a lower-loss-as-sharper region, exponential rise, stabilisation on a flat region |
| *Mechanism-Driven Monitors for Preemptive Detection of LLM Training Instability* (2606.28116) | `huang2026instabilitymonitors` | §8.1 — loss, gradient norms and weight norms are the most delayed indicators; the instrument lesson stated as a general result |
| *On the Maximum Hessian Eigenvalue and Generalization* (2206.10654) | `kaur2023maxhessian` | §8.1 — scaling batch and learning rate together moves the maximum Hessian eigenvalue without moving generalisation |
| *Sharp Minima Can Generalize For Deep Nets* (1703.04933) | `dinh2017sharpminima` | §8.1 — Euclidean flatness is not invariant under function-preserving reparametrisation, so a curvature number is partly a fact about coordinates |
| *A Modern Look at the Relationship between Sharpness and Generalization* (2302.07011) | `andriushchenko2023modernsharpness` | §8.1 — reparametrisation-invariant sharpness still fails to track generalisation at scale, and correlates instead with the learning rate |
| *A Multi-Power Law for Loss Curve Prediction Across Learning Rate Schedules* (2503.12811) | `luo2025multipower` | §8.1 — predicts loss curves for unseen schedules from a few fitted runs; the schedule that minimises predicted loss resembles WSD and beats cosine |
| *Scaling Law with Learning Rate Annealing* (2408.11029) | `tissue2024annealing` | §8.1 — the same decomposition in closed form: area under the learning-rate curve, plus a separate annealing term |
| *How to decay your learning rate* (2103.12682) | `lewkowycz2021decay` | §8.1 — decay after the weight norm bounces; absent a bounce, a complex schedule matches a constant rate with a decay at the end |
| *Critical Batch Size Revisited: A Simple Empirical Approach to Large-Batch Language Model Training* (2505.23971) | `merrill2025cbsrevisited` | §8.1 — the gradient-noise-scale proxy for critical batch size is unvalidated, and critical batch size rises through training |
| *Measuring the Effects of Data Parallelism on Neural Network Training* (1811.03600) | `shallue2019dataparallelism` | §8.1 — the three regions of the steps-versus-batch curve, and the finding that batch-size disagreements are mostly metaparameter tuning |
| *The Limiting Dynamics of SGD: Modified Loss, Phase Space Oscillations, and Anomalous Diffusion* (2107.09133) | `kunin2023limitingdynamics` | §8.1 — networks keep moving by anomalous diffusion long after performance converges, with a log-log displacement exponent measured the same way as gammaD |
| *Anomalous diffusion dynamics of learning in deep neural networks* (2009.10588) | `chen2021anomalousdiffusion` | §8.1 — the diffusion exponent's trajectory through training, and its reported insensitivity to batch size and learning rate |
| *Stepping on the Edge: Curvature Aware Learning Rate Tuners* (2407.06183) | `roulet2024steppingedge` | §8.1 — curvature-derived learning rates win one step and lose the run by breaking sharpness stabilisation; the standing objection to a dynamic-LR controller |
| *Gradient Surgery for Multi-Task Learning* (2001.06782) | `yu2020pcgrad` | §8.1 — three conditions for harmful gradient interference, of which a negative cosine alone is only the first |

Added 2026-12-23 by the tokens-per-parameter pass (`doc/tokens-per-parameter-literature-2026-12.md`),
which supplies the model-size rule behind the ICML paper's page-1 figure: the largest model one could
pretrain on the public Lean code that exists at each quarter. 21 entries, none supplying a figure to
this document; `references/INDEX.md` Tier O.

| work | key | relation |
|---|---|---|
| *Scaling Laws for Neural Language Models* (2001.08361) | `kaplan2020scaling` | the original compute-optimal law (optimal tokens/param falls with compute), superseded for allocation; its overfitting bound `D ≳ 5×10^3·N^0.74` is a data-constrained size rule |
| *Resolving Discrepancies in Compute-Optimal Scaling of Language Models* (2406.19146) | `porian2024resolving` | head FLOPs, warmup and per-size tuning explain the Kaplan/Chinchilla gap; corrected training gives a near-constant ratio of ~14–16 tokens/param |
| *Reconciling Kaplan and Chinchilla Scaling Laws* (2406.12907) | `pearce2024reconciling` | non-embedding parameter counting at small scale explains most of the 0.73 vs 0.50 gap |
| *Chinchilla Scaling: A replication attempt* (2404.10102) | `besiroglu2024chinchilla` | corrected Approach-3 fit implies ~20 tokens/param (25.6 point estimate, 4–40 band at large compute), consistent with Approaches 1–2 |
| *DeepSeek LLM: Scaling Open-Source Language Models with Longtermism* (2401.02954) | `bi2024deepseekllm` | the optimal allocation depends on data quality: higher-quality data shifts compute toward model size |
| *Beyond Chinchilla-Optimal: Accounting for Inference in Language Model Scaling Laws* (2401.00448) | `sardana2024beyond` | inference demand pushes the optimum to hundreds or thousands of tokens/param; loss keeps falling to 10,000 tokens/param |
| *Language models scale reliably with over-training and on downstream tasks* (2403.08540) | `gadre2024overtraining` | the token multiplier M = D/N; over-training changes the offset, not the exponent |
| *LLaMA: Open and Efficient Foundation Language Models* (2302.13971) | `touvron2023llama` | open models trained past Chinchilla for inference budgets; per-source epoch counts |
| *Llama 2: Open Foundation and Fine-Tuned Chat Models* (2307.09288) | `touvron2023llama2` | one 2T budget across 7B to 70B |
| *The Llama 3 Herd of Models* (2407.21783) | `grattafiori2024llama3` | a frontier lab's own compute-optimal fit at ~41 tokens/param; small models deliberately over-trained |
| *Qwen3 Technical Report* (2505.09388) | `yang2025qwen3` | every size from 0.6B to 235B is pretrained on the same ~36T tokens |
| *Gemma 2: Improving Open Language Models at a Practical Size* (2408.00118) | `gemmateam2024gemma2` | small models distilled on more than 50× the compute-optimal token count |
| *Phi-3 Technical Report: A Highly Capable Language Model Locally on Your Phone* (2404.14219) | `abdin2024phi3` | 3.8B on 3.3T tokens, and an aspirational "data optimal" regime |
| *SmolLM2: When Smol Goes Big — Data-Centric Training of a Small Language Model* (2502.02737) | `allal2025smollm2` | 135M on 2T tokens, with a 4–5 epoch repetition cap per dataset |
| *TinyLlama: An Open-Source Small Language Model* (2401.02385) | `zhang2024tinyllama` | 1.1B on ~950B unique tokens repeated about 3 times |
| *StarCoder 2 and The Stack v2: The Next Generation* (2402.19173) | `lozhkov2024starcoder2` | data-constrained code pretraining in practice: ~4–5 epochs over ≤913B unique tokens |
| *DeepSeek-Coder: When the Large Language Model Meets Programming — The Rise of Code Intelligence* (2401.14196) | `guo2024deepseekcoder` | 2T tokens for 1.3B–33B; Lean is 0.07% of the source code |
| *DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models* (2402.03300) | `shao2024deepseekmath` | the base of DeepSeek-Prover: 500B maths continued-pretraining tokens; formal code is at most 4% |
| *DeepSeek-Prover-V1.5: Harnessing Proof Assistant Feedback for Reinforcement Learning and Monte-Carlo Tree Search* (2408.08152) | `xin2024deepseekproverv15` | Lean enters at SFT scale (9B tokens) on top of a generic base |
| *Goedel-Prover-V2: Scaling Formal Theorem Proving with Scaffolded Data Synthesis and Self-Correction* (2508.03613) | `lin2025goedelv2` | the 2025 small-prover state of the art is post-trained, not Lean-pretrained |
| *Kimina-Prover Preview: Towards Large Formal Reasoning Models with Reinforcement Learning* (2504.11354) | `wang2025kimina` | RL from a general 72B model; Lean 4 is under-represented in pretraining corpora |

---


## Appendix C — reference library

`references/` holds the archived evidence for everything above:

| path | contents |
|---|---|
| `references/INDEX.md` | full index, coverage-by-claim matrix, provenance |
| `references/notes/<key>.md` | per-paper: what it substantiates, verbatim quotes, caveats |
| `references/pdf/<arxiv-id>.pdf` | archived PDFs (126 of 130; BM25, MePo, Duper and the Lean-TT thesis have no arXiv preprint) |
| `references/scmd.bib` | BibTeX for all 130 entries |
| `references/SOLUTIONS.md` | one row per open problem: does anything published or public solve it? |
| `references/DISCREPANCIES.md` | the citation audit: what was wrong, what was fixed, and 12 unsourced risks |
| `references/whitepaper.v1.0.orig.md` | this document as of v1.0, before the citation corrections |
| `references/whitepaper.v1.1.orig.md` | this document as of v1.1, before the v1.2 design revision |

Quotes in the notes are reproducible against the archived files, e.g.
`pdftotext -q references/pdf/2507.15857.pdf - | grep -n '512.85'`.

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

- **VRAM — not binding.** 732M fits in 17.1 GB with plain 16 B/param AdamW **[m]**. Extrapolated cap
  ≈ 1.0B plain, ≈ 1.8B with 8-bit Adam, ≈ 2.5B adding activation checkpointing. Irrelevant at our tier.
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
measured at 2,176 and are pending re-measurement at S9 on node1.** They are not corrected here
because nothing outside a GPU run can correct them.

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
the "100 epochs in 21.5 h" headline are re-pinned against this geometry at P4 on node1**, not
against 2,176 and not against 4,224. The shard is `corpus_v2` — 192,836 examples,
`corpus_id 9831f3a0501bc66a` — and `corpus_v1` is kept, because S6's and S8's committed reports
were measured against it.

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
> `ms/step`, `ex/s`, `epoch`, `epochs/day` and `peak VRAM` below — the 2.39-day and 21.5-hour
> headlines that follow from them, the derived 226k tok/s figure and its ~1.9× comparison, and every
> place §8, §10 and §11 quote those headlines — are **superseded and pending re-measurement at P4
> on node1, against `corpus_v2` at `Lp = 80`**. (S7b's hypothesis-style rendering clears its own
> coverage gate first at 128, for 8,320 tokens/example; that is the *verifier-facing* surface and
> belongs to the finetuning corpus, not to the run these figures size.)
> They are left in place, unaltered, because they are `[m]` figures of a real run and this project
> does not edit those; what changed is the configuration they describe. Parameter counts are
> unaffected: no dimension in the table depends on `Lp`. §2.3's "VRAM — not binding" and §8.1's
> micro-batch were likewise established at 2,176 tokens/example and are re-established at S9, not
> assumed.

`K=64, Lp=32, Lt=128, Ly=384`; params counted, throughput measured, 182,250 examples/epoch **[m]**:

| tier | d | heads | n_enc | n_dec | vocab | params | batch | ms/step | ex/s | epoch | epochs/day | peak VRAM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **pilot** | 512 | 8 | 4 | 6 | 16,384 | **47.0M** | 32 | 135.7 | 235.8 | 12.9 min | **111.8** | 11.7 GB |
| **main** | 768 | 12 | 6 | 8 | 32,768 | **144.8M** | 16 | 181.1 | 88.3 | 34.4 min | **41.9** | 13.8 GB |
| stretch | 1024 | 16 | 8 | 14 | 32,768 | **371.8M** | 8 | 210.2 | 38.1 | 79.8 min | 18.0 | 15.5 GB |

The architecture processes 88.3 × 2,560 = **226k tokens/s** at 145M **[d]**, against 122k tok/s for a
generic dense 111M model at seq 1024 **[m]** — ~1.9× better, because most tokens traverse only the
6-layer encoder over short sequences. Peak VRAM never exceeds 15.5 GB, leaving headroom for larger K.

**Headline: a complete 100-epoch main run is 2.39 days. The pilot is 21.5 hours.** **[d]**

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
than random tokens — Pythagoras-Prover (`leang2026pythagoras`) reports this is what keeps training
stable on long Lean proofs: "a whole tactic is therefore either masked in full or kept intact; partial
masking inside a tactic does not occur", which it notes is a strict generalisation of token-level
masking. Tactic spans come from the REPL's syntax tree, not regex.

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
| `sibling` | same file / same namespace | shared vocabulary, no topic shortcut |
| `retrieval-hard` | top-scoring non-dependencies under BM25 over statement text | *looks* applicable |

| transformation | source | purpose |
|---|---|---|
| `paraphrase` | the gold premise, restated in a verified-equivalent form and presented *instead of* it | the premise must be recognised through its type, not its surface form |

Curriculum over the run: mixture weights anneal from `(0.70, 0.25, 0.05)` to `(0.10, 0.25, 0.65)`,
with the `paraphrase` rate a separate knob annealed from `0.00` to `p` over the same schedule.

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
epochs/day and peak-VRAM figures remain PENDING; they have now been superseded twice without being
re-measured.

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

> **The arithmetic above is superseded and pending S9, in both of its inputs.** 182,250 is the v1
> parse count; the committed shard is **160,654** examples (GAP-M2-001 dropped 17.8% of blocks for
> missing premise types; S7b's rendering pass recovered 9,263 of the 9,328 missing types, and the
> count returns toward 182,904 when the join lands and the corpus is rebuilt). And 2,560
> tokens/example was `Lp = 32`; the committed shard is at 64 (4,608) and the hypothesis rendering
> clears its gate at 128 (8,704). Presentations, FLOPs and the `C_crit` multiple are re-derived at
> S9 when the §5.2 decision fixes `Lp` — the direction is that cost rises up to ~3× and the run
> moves *further* past the crossover, but no re-derived number is quoted before the decision that
> fixes its inputs.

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
| batch | micro-batch | 16 examples | measured max at this tier **[m]** |
| | grad accum | 4 → **64 effective** | 2,848 optimizer steps/epoch **[d]** |
| schedule | epochs | 100 | diffusion repetition budget (§1, C2) |
| | wall-clock | **2.39 days** | 41.9 epochs/day **[m]** |
| | total optimizer steps | 284,800 **[d]** | |
| sampling | denoise steps | 32 (eval) / 64 (final) | confidence-ordered unmasking |
| | repair rounds | 4 | REPL-guided re-masking (§6) |

### 8.2 pilot-40M (run this first)

Identical except: d=512, heads=8, n_enc=4, n_dec=6, vocab=16,384 (47.0M **[m]**); peak LR 6e-4;
micro-batch 32, accum 2 (64 effective); **111.8 epochs/day**, 100 epochs in **21.5 hours** **[m/d]**.

A 20-epoch smoke test is 4.3 hours, so several configurations fit in a day and the AR-vs-diffusion
question is answerable inside a week. *(Both wall-clock figures inherit §5.4's supersession:
measured at `Lp = 32`, pending S9.)*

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

**R4 is the gate.** The pilot costs 21.5 hours (measured at `Lp = 32`; §5.4's supersession applies
here too) and answers the research question. Do not start the
2.4-day main run until the pilot beats its matched AR baseline on verified pass@1. Note the caveat in
§9: the specified baseline is fixed-order AR, which is the weaker of the two available tests.

---

## 11. Execution plan

| phase | deliverable | cost |
|---|---|---|
| P0 | Extraction + canonicalisation + distractor sampler; shards on `/data`; deps-removed ablation harness. *v1.2: not closed — remaining are `paraphrase.py` with its certificates, the name randomiser, the GAP-M2-001 join, the schema major bump and the corpus rebuild (§7.1); the rendering pass itself measured 49.4 min on node1 **[m]*** | 2–3 days CPU as scoped in v1.1; re-costed at S7b |
| P1 | Tokenizer frozen at 32k **and** 16k, layout-codec retrain, byte-exact round-trip | done at S4 |
| P2 | pilot-40M + matched AR baseline, 100 epochs each | 2 × 21.5 h |
| P3 | **Gate on R4 + the sufficiency ablations** | 1 day eval |
| P4 | main-150M, 100 epochs, EMA, full eval | 2.4 days |
| P5 | Only if P4 clears: synthetic saturation data → stretch-372M | 5.6 days/run |

Total to a defensible yes/no on the central claim: **~1 week**, of which 43 hours is GPU *(both
totalled at `Lp = 32`; §5.4's supersession applies, re-totalled at S9)*.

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

## Appendix C — reference library

`references/` holds the archived evidence for everything above:

| path | contents |
|---|---|
| `references/INDEX.md` | full index, coverage-by-claim matrix, provenance |
| `references/notes/<key>.md` | per-paper: what it substantiates, verbatim quotes, caveats |
| `references/pdf/<arxiv-id>.pdf` | archived PDFs (43 of 45; BM25 and MePo are journal publications with no preprint) |
| `references/scmd.bib` | BibTeX for all 45 entries |
| `references/SOLUTIONS.md` | one row per open problem: does anything published or public solve it? |
| `references/DISCREPANCIES.md` | the citation audit: what was wrong, what was fixed, and 12 unsourced risks |
| `references/whitepaper.v1.0.orig.md` | this document as of v1.0, before the citation corrections |
| `references/whitepaper.v1.1.orig.md` | this document as of v1.1, before the v1.2 design revision |

Quotes in the notes are reproducible against the archived files, e.g.
`pdftotext -q references/pdf/2507.15857.pdf - | grep -n '512.85'`.

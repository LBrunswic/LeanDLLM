# Tier G — consolidation review (2026-08-03)

Index and synthesis over the four lane reports. Written after the third pass merged, by the parent
of the four review agents; every number below was re-derived by the parent from a primary source
(the archived PDF, `gates.toml`, or a direct computation) rather than carried from a lane report.

| lane | notes | fragments re-checked | unreproducible | report |
|---|---|---|---|---|
| G.1 Architecture | 47 | 394 | 0 | [review-tierG1-architecture.md](review-tierG1-architecture.md) |
| G.2 Context length | 47 | 422 | 0 | [review-tierG2-context.md](review-tierG2-context.md) |
| G.3 Diffusion hyperparameters | 43 | 442 | 0 | [review-tierG3-diffusion.md](review-tierG3-diffusion.md) |
| G.4 Pretraining design (+G.5) | 45 (+16) | 555 (+217) | 0 | [review-tierG4-pretraining.md](review-tierG4-pretraining.md) |
| **total** | **198** | **1,813 (+217)** | **0** | |

Library after the merge: **248 entries, 242 archived PDFs, 2,155 checked fragments across 233
quoting notes.** `test_refs_library.py` 15/15, `test_refs_quotes.py` 243/243, full `unit` tier
1,858 passed.

---

## 1. The headline: the defect class changed

The first Tier G pass produced **seven withdrawn quotes**. The second produced none. The third
produced none, and **its review produced none either** — 1,813 fragments re-checked across four
independent lanes, zero unreproducible, zero notes needing a quote repair.

**What the review found instead were false claims in prose this repo wrote about its sources.**
Every one of them sits in a paraphrase, an index column, or a summary sentence — never in a block
quote — which is exactly the region `test_refs_quotes.py` structurally cannot see. The test reads
`references/notes/` and matches `> "` blocks against PDFs. It has no opinion about `whitepaper.md`,
about an `INDEX.md` `substantiates` cell, or about a sentence in `CLAUDE.md` that frames an accurate
quote with an inaccurate claim.

Three were found and all three are now corrected in tracked files; see
`references/DISCREPANCIES.md`, "The third pass and its review".

### 1.1 §6 inverted its own masking rationale — CORRECTED

§6 read: Pythagoras-Prover "reports this is what keeps training stable on long Lean proofs".

The phrase is the paper's. It belongs to its **§2.2 data-filtering scheme** (`pdftotext` line 649).
About masking, Appendix C.3 says the opposite, verbatim:

> "Tactic-based masking therefore inherits the same L- and t-dependence and amplifies it by roughly
> s̄, so the instability is, if anything, more pronounced for Pythagoras-Prover-Diffusion than for a
> token-level masked-diffusion model."

The block quote §6 used was accurate. The sentence framing it inverted the source. Tactic
granularity is still the right unit for SCMD — a tactic is what a verifier accepts or rejects — but
it is a variance **risk** under R8, not a stability argument.

### 1.2 `p_tac = 0.5` is SCMD's own invention, presented as adopted — CORRECTED

Pythagoras Eq. (1) masks **every** tactic with probability `t`, the diffusion time. There is no
token/tactic mixture in the paper at all; its regime is `p_tac = 1.0`. Nothing in 248 references
supports 0.5, and the library's only granularity measurement (`chao2025mdmprime`) runs the
*opposite* way: sub-token masking, OWT PPL 21.52 → 15.36, past a matched AR baseline at 17.54.

`p_tac` is an open P4 decision. `chao2025mdmprime`'s `substantiates` column in both `INDEX.md` and
`CLAUDE.md` read as *supporting* 0.5 and has been corrected to say it bounds it.

### 1.3 `tay2022scale`'s `Small 32EL` superlative was false — CORRECTED

CLAUDE.md's Tier G preamble and `INDEX.md`'s row both said 32EL beats `Base` downstream "while
holding the worst pre-training perplexity in the table". Table 4's `Ppl (C4)` is a **log
likelihood**:

| model | params | Ppl (C4) | AVG downstream |
|---|---|---|---|
| `Small` | 61M | −2.021 | 73.57 |
| `Mini-8L` | 50M | −2.056 | 73.52 |
| `Base` | 223M | −1.752 | 79.16 |
| `Small 32EL` | 143M | **−1.897** | **79.81** |

32EL is not the worst; `Small` and `Mini-8L` are below it. The **inversion is real and still
load-bearing** — 143M beats 223M downstream on the worse loss of the two — but the superlative was
not. This matters because the inversion is cited as independent corroboration of R4, and a
falsifiable overstatement in the supporting claim weakens the argument it was meant to carry.

---

## 2. Three verified findings that change what P4 does

Each was re-derived by the parent, not taken from a lane report.

### 2.1 The R4 kill gate is underpowered against its own thresholds

`gates.toml` `[S17.thresholds]` pins `n_theorems_min = 1000`, `mcnemar_p_max = 0.01`,
`pass1_gap_pp_min = 2.0`. McNemar's test on `n` paired trials with discordance ψ:

| ψ (discordance) | MDE at 80% power | **power at the gate's own 2.0 pp floor** |
|---|---|---|
| 0.034 | 1.99 pp | 80% |
| 0.05 | 2.42 pp | 60% |
| 0.10 | 3.42 pp | **28%** |
| 0.20 | 4.83 pp | **12%** |
| 0.30 | 5.92 pp | 8% |

**The two clauses are jointly satisfiable only for ψ ≤ 3.4%.** For any plausible discordance between
two ~47M provers, a *true* 2 pp win is more likely missed than caught. n for 80% power at 2 pp:
≈2,920 (ψ=0.10), ≈5,839 (ψ=0.20), ≈8,759 (ψ=0.30).

R4 kills the project. As pinned, it can kill it by being underpowered rather than by the model being
worse — and a false negative here is indistinguishable from a real one.

**This is a threshold question and therefore the maintainer's.** Choosing `n` or the effect floor
after seeing this arithmetic is the move WR-20 refuses unless the reasoning is committed with it.
The cheap first step is not a decision: **measure ψ at the 20-epoch smoke.** It is the only unknown
in the table, and everything else follows from it.

### 2.2 "Reshape **or** `flex_attention`" was wrong — CORRECTED in CLAUDE.md

Re-derived directly for the shipped geometry (`Lp = 80`, `K = 64`, `T = 128`, N = 5,248):

| | value |
|---|---|
| live score density | 1.54670% (matches the 1.547% on file) |
| boolean mask | 27,541,504 B = 27.5 MB/example, re-read every layer |
| ideal speedup | **64.65×** |
| `BlockMask` at default `BLOCK_SIZE = 128` | 105/1,681 blocks → **16.01×**, 75.2% dead scores |
| `BlockMask` at `BLOCK_SIZE = 64` | 212/6,724 → 31.72×, 50.9% dead |
| `BlockMask` at `BLOCK_SIZE = 32` | 560/26,896 → 48.03×, 25.7% dead |

`Lp = 80` does not divide 128, so **no block aligns to a slot boundary**. The `(B·K, Lp)` reshape
gets the full 64.65× because the slot boundary becomes a batch boundary. The 5.49–8.00× figure on
file is also measured on alibi/sliding-window/prefix-LM rather than a document mask, so it was never
the right number for this shape.

### 2.3 The depth claim has two dissents, not one

CLAUDE.md named Cramming, whose dissent is explicable by its wall-clock cap.
`narang2021modifications` is not explicable that way, and it is **the closest setting in the entire
tier** — a 223M encoder-decoder under span-corruption denoising, iso-parameter, five seeds. Depth
6→24L spans **0.026 nats, non-monotone**, against 0.049 nats from a single activation change.

It should be the null hypothesis for any depth change, not a footnote. Corrected in CLAUDE.md.

---

## 3. Logged, not applied — derived prose, not transcription

- **`stollenwerk2026oec`'s "50×"** pointer/vocab logit-ratio assumes a bare bilinear form; §5.3
  specifies `⟨W_q h, W_k pool(β)⟩/√d`. Under the specified head the ratio at init is **2.21× at
  d=512, 1.80× at d=768**, and it *falls* with width rather than being independent of it. A P4
  correcting for 50× would over-correct by ~23×.
- **`build.py:272–278` truncates over-`Lp` premises with no per-example marker.** The truncation
  itself is deliberate, commented, counted (`stats.n_premise_truncated`) and gated corpus-wide
  (`premise.under_lp_frac`) — so it is *not* the silent defect it was first reported as. The true
  residue is narrower: a downstream consumer cannot tell *which* slots were truncated, and a
  truncated type is still a valid pointer target. `ding2024truncations` is the mechanism.

---

## 4. The transfer problem, stated once

CLAUDE.md's standing warning is that most of this literature is decoder-only AR at ≥1B on
single-pass data. After three passes and a review the sharper statement is:

**SCMD is off-distribution from this library on four axes simultaneously** — encoder-decoder (not
decoder-only), masked diffusion (not AR), ~47M/145M (not ≥1B), and ~100 epochs on a fixed 31.6M-token
corpus (not single-pass). Very few entries are in-regime on more than two axes at once. The ones
that are in-regime on three or more are disproportionately valuable and are named in each lane
report: `narang2021modifications`, `raffel2020t5`, `turc2019wellread`, `tay2022scale`,
`ghazvininejad2019maskpredict`, `chen2026augmentation`, `vicentino2026controlled`.

The practical consequence for P4 is the same in all four lanes: **a recommendation supported only by
out-of-regime evidence is a hypothesis to test in the pilot, not a default to adopt.** Each lane
report marks which of its recommendations are which.

---

## 5. Open, and whose call

| item | lane | whose |
|---|---|---|
| `p_tac` — no source supports 0.5; the one measurement runs the other way | G.3 | P4 |
| R4's `n` and effect floor; measure ψ at the 20-epoch smoke first | G.4 | **maintainer** (threshold) |
| `warmup` / `β2` — internally inconsistent by 50×; the closest-regime run uses 100 steps at β2=0.999 | G.4 | P4, in the `[S9.thresholds]` re-pin |
| `<pad>` handling — P4-or-never, changes `corpus_id` | G.3 | P4 |
| `K = 64` never verified from scratch; pilot at K ∈ {16,32,64} | G.2 | P4 |
| positional scheme for a bidirectional encoder — the literature inverts between MLM loss and downstream | G.2 | P4 |
| FFN ratio ↔ depth at constant parameters | G.1 | P4 |
| `stollenwerk2026oec`'s 50× → 2.21×/1.80× restatement | G.1 | P4 |

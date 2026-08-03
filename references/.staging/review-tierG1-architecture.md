# Tier G.1 — architecture: lane review and consolidation (2026-08-03)

**47 notes reviewed · 394 verbatim quote fragments checked against the PDFs · 0 unreproducible ·
17 contradictions catalogued (11 real, 3 definitional, 3 stale repo prose) · 2 notes edited.**

Scope: the 31 merged G.1 keys plus the 16 pass-3 keys, which landed in `scmd.bib`/`INDEX.md` while
this review ran. This is a review, not an acquisition pass — no paper was fetched except a fresh
copy of the T-Fixup PMLR PDF for independent verification.

---

## 0. Verification

**Method.** Two independent runs.

1. `python -m pytest tests/unit/test_refs_quotes.py -q` — **243 passed** after the pass-3 bib merge
   landed (191 before it). All 46 PDF-backed lane keys are parametrized; `huang2020tfixup` is
   correctly excluded as `NO_PDF`.
2. A standalone mirror of the test's extractor and normaliser at
   `$CLAUDE_JOB_DIR/tmp/g1review/check.py`, driven by an explicit key→eprint map so the lane could
   be checked before the merge and so the `NO_PDF` entry could be checked at all. Run in the same
   two extraction modes the test uses (default layout, then `-raw`).

| | notes | fragments | unreproducible |
|---|---|---|---|
| merged 31 | 31 | 242 | **0** |
| pass 3, PDF-backed 15 | 15 | 140 | **0** |
| pass 3, `NO_PDF` (`huang2020tfixup`) | 1 | 12 | **0** |
| **total** | **47** | **394** | **0** |

`huang2020tfixup` was checked against a PDF re-downloaded during this review from the URL its note
names (`https://proceedings.mlr.press/v119/huang20f/huang20f.pdf`); it is byte-identical to the copy
pass 3 used — `sha256 1ad8e175d169c485b1e3f7e7a14f971b5cf4919d1d0252c373f90acce8d7ffc7`, 3,797,822
bytes — and its title page reads *Improving Transformer Optimization Through Better Initialization*,
Huang / Pérez / Ba / Volkovs. All 12 fragments reproduce.

**No fragment required the `-layout` extraction mode**, i.e. none is passing only under an
extraction the committed test does not perform. The lane's quote surface is clean.

### What the quote check does *not* cover, and where the two real errors were

`test_refs_quotes.py` verifies block quotes. It does not verify **tables, derived arithmetic, or
prose paraphrase**, and both defects found in this review are in exactly those places. This is worth
recording as a structural gap: the lane's quote hygiene is perfect and its *table* hygiene is not.

---

## 1. Defects found

### D-1 · `tay2022scale` — "the worst pre-training perplexity in the table" is false — **FIXED in the note**

The claim appears in three places, propagated from one: `notes/tay2022scale.md` finding 2,
`INDEX.md`'s `substantiates` column ("*beats a 1.6× larger model downstream while having the worst
pre-training loss in the table*"), and **CLAUDE.md's Tier G preamble** ("*`tay2022scale`'s
encoder-only-scaled `Small 32EL` beats a 223M Base downstream while holding the worst pre-training
perplexity in the table*").

Table 4's `Ppl (C4)` column, verbatim from the PDF
(`pdftotext -q -layout references/pdf/2109.10686.pdf - | sed -n '605,635p'`):

| Model | #Params | Ppl (C4) | AVG |
|---|---|---|---|
| Small | 61M | **−2.021** | 73.57 |
| Mini-8L | 50M | **−2.056** | 73.52 |
| Base | 223M | −1.752 | 79.16 |
| Small 16L | 134M | −1.825 | 78.73 |
| Small 20L | 164M | −1.798 | 79.30 |
| Small 22L | 179M | −1.798 | 79.54 |
| Small 24L | 193M | −1.783 | 79.92 |
| **Small 32EL** | **143M** | **−1.897** | **79.81** |

`Ppl (C4)` is a log-likelihood (higher is better). **`Small` and `Mini-8L` are both worse than
`Small 32EL`.** The claim is false as written.

**The finding it was reaching for is real and survives restated**: `Small 32EL` has the worst
upstream number of *every model that beats it downstream* — worse than `16L` (−1.825, which scores
78.73 against 32EL's 79.81), worse than `20L`/`22L` (−1.798), worse than `24L` (−1.783), and much
worse than `Base` (−1.752, 79.16). A loss-ranked shortlist deselects `32EL` in favour of four models
it outperforms downstream. That is the inversion, and it is still independent corroboration of R4.

*Action taken:* `notes/tay2022scale.md` — Table 4 extract extended to include `Mini-8L`, `Small 20L`
and `Small 22L` so the claim is checkable in place; finding 2 restated; a dated `Correction` block
added naming the propagation into `INDEX.md` and `CLAUDE.md`.
*Action still needed (outside this review's edit permissions):* the `INDEX.md` row and the
CLAUDE.md Tier G preamble sentence.

### D-2 · `chang2023pointer` — Table 2's two perplexity columns are label-swapped — **FIXED in the note**

The paper's Table 2 heads them **`OWT (↓) | Wiki (↓)`**; the note printed them `Wiki | OWT`. The
*values* were transcribed correctly (verified row by row against
`pdftotext -q -layout references/pdf/2305.12289.pdf - | sed -n '375,392p'`), so no downstream
conclusion changes — but the 18.xx numbers are OpenWebText and the 23–24.xx numbers are
Wikipedia-2021, not the reverse.

One consequence worth carrying: the note's headline "**0.15 ppl at 133M**" is the *OWT* spread. On
Wiki the same three mechanisms span **0.23** (23.43 / 23.53 / 23.66). Both are far below the
0.31 (OWT) / 0.65 (Wiki) gap to the no-pointer baseline, so the conclusion is unchanged and now
stated with the metric attached.

*Action taken:* headers corrected, a dated parenthetical added, the spread restated per corpus.

### D-3 · `stollenwerk2026oec` — the "50×" R9 init arithmetic contradicts whitepaper §5.3 — **NOT edited, needs a decision**

This is the most consequential item in the review and I have deliberately **not** edited it, because
it is derived prose rather than a transcription error against a PDF (the note itself flags it
"*derived here, not measured*") and the fix changes a number P4 would act on.

The note derives:

> The pointer logits come from a *bilinear* form `h_dec^T W h_slot` with `W ∈ R^{d×d}`; if
> `W ~ N(0, σ_w²)` then `Var = d² σ_w²` … A default Xavier/`1/√d` init gives `σ_w = 1/√d`, i.e.
> `ratio = 1/σ_e = 50`, **independent of `d`**.

**Whitepaper §5.3 does not specify that form.** It specifies

> Pointer logits are `⟨W_q · h_t , W_k · pool(βᵢ)⟩ / √d`.

— two projections *and an explicit `1/√d`*. Redo the arithmetic on the specified head [d]:

- `W_q, W_k` Xavier at `σ = 1/√d`, post-LayerNorm `h` with unit per-entry RMS
  → `q`, `k` have unit per-entry RMS → `⟨q,k⟩` has `std = √d` → after `/√d`, **pointer logit
  `std ≈ 1`**, independent of `d`.
- tied vocab head, rows `~N(0, σ_e²)` with `σ_e = 0.02`
  → **vocab logit `std ≈ σ_e √d`** = 0.4525 at `d = 512`, 0.5543 at `d = 768`.

| | `d = 512` (pilot) | `d = 768` (main) |
|---|---|---|
| pointer/vocab logit std ratio at init | **2.21×** | **1.80×** |
| note's stated ratio | 50× | 50× |

So the note's **magnitude is ~23× too large and its "independent of `d`" is backwards** — under the
spec'd head the ratio is `1/(σ_e√d)` and *falls* with width. The **sign** of the finding survives:
the pointer branch does start hotter than the tied vocab head, and the imbalance is real. It is a
2× problem, not a 50× problem.

The one-line fix also changes: not `σ_w = σ_e/√d`, but **initialise `W_k` (or `W_q`) at
`N(0, σ_e²) = N(0, 0.02²)` instead of Xavier's `1/√d`** — 0.02 against 0.0442 at `d = 512` and
against 0.0361 at `d = 768`, which is exactly the 2.21× / 1.80× above. Equivalently, scale the
pointer score by `σ_e √d`.

Suggested replacement for the note's derivation block (for whoever owns the edit):

> SCMD's pointer logits are `⟨W_q h_t , W_k pool(βᵢ)⟩ / √d` (§5.3), not a bare bilinear form. With
> `W_q, W_k` Xavier-initialised at `1/√d` and a post-LN hidden state of unit per-entry RMS, `q` and
> `k` have unit per-entry RMS, `⟨q,k⟩` has `std = √d`, and the explicit `/√d` returns a pointer
> logit of `std ≈ 1`. The tied vocab logit is `⟨E_v, h⟩` with `E_v ~ N(0, σ_e²)`, i.e.
> `std ≈ σ_e √d`. The ratio is therefore `1/(σ_e √d)` = **2.21 at `d = 512`** and **1.80 at
> `d = 768`** — modest, and *decreasing* in width, not scale-free. The cheapest correction is to
> initialise one of the two pointer projections at `N(0, σ_e²)` rather than Xavier.

*Why this matters beyond the note:* whitepaper §5.3's R9 paragraph says "*nothing balances their
scales at initialisation*". That is true, and it can now be replaced with a number and a one-line
fix. A P4 that had adopted the 50× figure would have over-corrected the pointer branch by ~23×.

---

## 2. What the 47 notes collectively say, axis by axis

Every row carries the scale and objective the claim was measured at. **Bold** = validated in an
encoder-decoder and/or a bidirectional/denoising objective at ≤250M, i.e. transferable without a
regime argument.

### 2.1 Normalisation — type

**Settled: the choice of normaliser does not matter for quality; it matters for wall clock.**

| source | setting | LayerNorm vs alternative |
|---|---|---|
| **`zhang2019rmsnorm` Tab. 4** | **65M enc-dec, `d=512`/8 heads, WMT14** | RMS 26.8/27.7 vs LN 26.6/27.7; **6.9% off the step** |
| **`nguyen2019transformers` Tab. 6** | **65M enc-dec, WMT14** | ScaleNorm 27.07 vs LN 26.83 (pre-norm); ~5% faster |
| **`narang2021modifications` Tab. 1** | **223M enc-dec, span corruption, 5 seeds** | **RMS 2.167 ± 0.008 vs LN 2.182 ± 0.005 (≈2σ better), 3.68 vs 3.50 steps/s** |
| **`geiping2023cramming` §4.2** | **BERT-base, 1 GPU, 1 day** | *"provides no gains"* |
| **`warner2024modernbert` App. D** | **149M bidirectional, 8–20B tokens** | *"very similar results"*; chose LN because PyTorch lacked a native RMSNorm kernel |
| `walsh2025olmo2` §3.3.1 | 7B decoder-only | *"no difference"* vs **non-parametric** LayerNorm |

**Correction to CLAUDE.md's stated claim.** CLAUDE.md says *"LayerNorm vs RMSNorm is settled — five
independent nulls."* Two qualifications, both material:

1. The **sixth** measurement, and the one in the closest setting to SCMD (223M encoder-decoder,
   masked denoising, iso-parameter, five seeds), is **not a null**: `narang2021modifications` finds
   RMSNorm better by 0.015 early / 0.017 final nats *and* 5% faster, and the paper states it as a
   result — *"Replacing layer normalization with RMS normalization yields improvements while also
   improving training speed."* It is not cited in the LayerNorm-vs-RMSNorm claim anywhere in the
   repo.
2. Of the five nulls, only two (`geiping2023cramming`, `warner2024modernbert`) are literally
   LayerNorm-vs-RMSNorm at ≤150M. `nguyen2019transformers` measures **ScaleNorm** (which that paper
   itself identifies as RMSNorm with per-unit scales) and `walsh2025olmo2` compares RMSNorm to
   **non-parametric** LayerNorm at 7B.

**Net for P4: the direction of every measurement that moves at all favours RMSNorm** (quality within
noise-to-slightly-better, 5–7% of step time), and the only reason on record to keep LayerNorm is
ModernBERT's 2024 kernel-availability argument, which `torch.nn.RMSNorm` has since retired. This is
a *smaller* claim than "settled, no decision needed" and a *different* one — it is now "free, take
the throughput" rather than "irrelevant".

**The genuinely free change hiding in this axis is the LayerNorm bias.** `raffel2020t5` removed it
in 2019 (*"the activations are only rescaled and no additive bias is applied"*),
`warner2024modernbert` disables all LayerNorm biases *and* all linear biases except one
(*"These two changes allow us to spend more of our parameter budget in linear layers"*), and
`zhang2019rmsnorm` supplies the reason (re-centering is the dispensable half). Nobody ablated it;
three from-scratch recipes ship it.

### 2.2 Normalisation — placement

**Pre-norm is right for SCMD, for a reason that is about depth and data scarcity, not about
quality.**

- `xiong2020onlayernorm` (ICML 2020, MT + BERT-base): last-layer gradient scale `O(d√ln d)` for
  post-LN, `O(d√(ln d / L))` for pre-LN. The `1/√L` is the whole content — **pre-norm gets more
  valuable as the stack deepens**, so any depth increase is cheaper under SCMD's existing spec.
- **`wang2019deeptransformer` (ACL 2019, from-scratch enc-dec): post-norm *fails to train* at
  `L_enc = 20`;** pre-norm reaches its optimum there. A shallow post-norm model is fine and slightly
  better; a deep one does not converge.
- **`nguyen2019transformers` measures the quality cost: pre-norm loses 0.75 BLEU to post-norm at
  high resource (26.83 vs 27.58) and wins by 0.27 at low resource.** SCMD is in the low-resource
  arm.
- `kim2025perilin` (ICML 2025, 400M–3.2B, 5 seeds/cell): pre-LN has its *own* failure — hidden-state
  variance accumulating exponentially through the residual stream — and Peri-LN buys 0.09 nats at
  400M **and halves the seed spread** (±1.63 → ±0.81 on ARC-Easy). The mechanism is depth-driven and
  the smallest arm is 400M excl. embeddings at 24+ layers; at SCMD's 10–14 layers the expected
  benefit is unknown and plausibly small. **The seed-variance halving is the part R4 should want.**
- `shleifer2021normformer` (125M, incl. an MLM arm): pre-norm's mismatch runs the other way —
  early-layer gradients much larger than late — and three extra norms fix it for 6% memory/step
  time, worth 57% of the compute to match baseline MLM perplexity.
  **`geiping2023cramming` tested that exact modification at a one-GPU budget and got nothing.**
- `walsh2025olmo2` uses a *third* placement (`h := x + RMSNorm(Attention(x))` — normaliser on the
  sublayer output, inside the residual), and only in combination with QK-norm.

### 2.3 QK-norm — and a stale repo claim

**`henry2020qknorm` never isolates QK-Norm** (its +0.928 BLEU is QK-Norm **and** a
ScaleNorm→LayerNorm swap, no single-variable arm) — `DISCREPANCIES.md` G-2 states this correctly and
narrowly, about that paper.

`walsh2025olmo2` explains *why* nobody isolates it: *"In isolation, neither of these changes yield
good results, but together they improve both the growth and the spikiness of the L2 norm of the
gradient"* (spike score 0.108 → 0.069). The entanglement is a property of the intervention.

**But the broader repo sentence is now stale.** `notes/nguyen2019transformers.md` says *"The
standing finding stands: nothing in the library isolates QK-Norm's effect"* and
`notes/walsh2025olmo2.md` repeats it. Two lane entries do isolate the **modern** operation:

- `rybakov2024stability` Tab. 4 (830M, 0.2T tokens, LR 3e-4 = SCMD's main-tier peak): QK norm
  **10.84 vs bf16 baseline 11.19**, a 0.35 improvement against a stated ±0.1 CI — single seed.
- `zhao2026stilltransfer` (1.2B, 3 seeds, Bonferroni): QK-Norm is **one of only two of twenty
  modifications to survive correction**, and the only one that also trains stably at 3B
  (`z = +2.51`, Welch's `t = +4.39`, `p = 0.015`).

The reconciliation is that "QK-norm" names two different operations. `henry2020qknorm` is **ℓ₂
normalisation along the head dimension with a learned scalar `g` and no `1/√d`**; `rybakov2024`,
`walsh2025` and `zhao2026` all mean **LayerNorm/RMSNorm applied to Q and K, keeping `1/√d`**. The
correct standing finding is narrower and should be restated as: *nothing isolates
`henry2020qknorm`'s ℓ₂-plus-learned-scalar operation; the LayerNorm/RMSNorm variant is isolated
twice, at 830M and 1.2B, both above SCMD's regime, and `walsh2025olmo2` reports it does not work
without a matching norm placement.*

`henry2020qknorm`'s surviving unique content is (a) its regime — 31M–48M encoder-decoders from
scratch on 10k–214k examples, closer to SCMD than almost anything in the lane — and (b) the
`g₀ = log₂(L² − L)` initialisation, which for SCMD would want **four different values**: 12.63
(per-slot encoder, `Lp = 80`), 13.99 (target encoder, `Lt = 128`), 17.17 (decoder self-attention,
`Ly = 384`) and **24.71 (decoder cross-attention over the 5,248-position memory)**.

### 2.4 Activation and FFN

**No source at ≤150M has run a parameter-matched GELU-vs-GEGLU arm on a bidirectional model.** Four
recipes, four different answers to "who pays for the gate":

| source | scale/objective | policy | result |
|---|---|---|---|
| **`shazeer2020glu` Tab. 1** | **223M enc-dec, span corruption, 4 runs** | **2/3 rule** — params *and* FLOPs matched | GELU 1.983 → GEGLU **1.942**, σ 0.004–0.005, i.e. **~9σ** |
| **`narang2021modifications` Tab. 1** | **223M enc-dec, denoising, 5 seeds** | iso-param | GeLU 2.179 → GeGLU **2.130**, SwiGLU 2.127; free in steps/s |
| **`geiping2023cramming` §4.2** | **BERT-base, 1 GPU/1 day** | uncompensated (inner dim halves) | *"small improvements"*, no number |
| **`portes2023mosaicbert` §2.2.2** | **137M bidirectional, 8×A100** | uncompensated **and grow the model** 110M → 137M | *"a Pareto improvement across all timescales"* — entangled with 4 other changes |
| **`warner2024modernbert`** | **149M bidirectional** | inner dim **1.5×d** (below both 4×d GELU and the 2/3 rule's 2,048) | GeGLU ≈ SwiGLU; **no GELU arm** |
| `liu2024mobilellm` §2.2.1 | 125M decoder-only AR | unstated | SwiGLU +1.3 points zero-shot, **at 125M only** |
| `zhao2026stilltransfer` | 1.2B decoder-only, 3 seeds | iso-param | **GeGLU falls inside the baseline bootstrap 95% interval on downstream** |

Two cautions the tables hide. `shazeer2020glu` and `narang2021modifications` are **the same lab,
codebase and baseline** — "treat them as one measurement replicated, not two", as the note says. And
`shazeer2020glu`'s own `FFN_Bilinear` row (1.960 / 1.648) shows a GLU with *no nonlinearity on the
gate at all* beating GELU — **most of the gain is the multiplicative gating, not the activation.**

`so2021primer` offers the parameter-free third option (squared ReLU, argued to be ReGLU with
`U = V`, validated from 20M up) — **and then refutes its own transfer**: App. A.12 runs Primer on
encoder-decoder masked LM and finds it merely equal to Transformer++, concluding
*"architectural modifications that work well for decoder-only auto-regressive language models may
not necessarily be as effective for encoder-based masked language models."* That is the single
best-sourced transfer warning in the lane and it applies to roughly half of it.

**Verdict: SCMD's `4×d GELU` line is not refuted.** The two defensible upgrades are Shazeer's
2/3-corrected GEGLU (param- and FLOP-neutral, 8–9σ at 223M in-family, untested at 47M) and
ModernBERT's 1.5×d GeGLU (which is a *depth* move, see §2.5).

### 2.5 Depth vs width — and the single most actionable arithmetic in the lane

The chorus, in SCMD's own families:

| source | family | iso-parameter comparison | margin |
|---|---|---|---|
| **`raffel2020t5` Tab. 2** | **enc-dec, denoising** | 12+12 tied stacks (P) vs 6+6 untied (P) | **+1.93 GLUE** — but the 6+6 row is at **cost `M/2`** |
| **`tay2022scale` Tab. 4** | **enc-dec, denoising** | Small 6+6 (61M) → 16L (134M) → 24L (193M) | 73.57 → 78.73 → **79.92** |
| **`turc2019wellread` §6.1** | **bidirectional MLM, 35–40M** | 6L/512H (35.4M) vs 2L/768H (39.2M) | *"dramatically worse"* for the shallow one |
| **`warner2024modernbert`** | **bidirectional MLM, 149M @ d=768** | ships **22 layers**, citing Tay + MobileLLM | design choice |
| **`wang2019deeptransformer` Tab. 3** | **enc-dec NMT, 144M** | 25-enc-layer 144M vs wide 257M | **51.68 vs 51.66** at 56% of params |
| `levine2020depthwidth` Tab. 1 | decoder-only AR, fitted | optimal depth at 125M | **23 layers at width 555** |
| `liu2024mobilellm` Tab. 11 | decoder-only AR, 135M/380M | optimum | **24–30 layers**; 12L/768 is 0.9 below |
| **`narang2021modifications` Tab. 1** | **223M enc-dec, denoising, 5 seeds** | 6L → 24L at iso-param | **flat, 0.026 nats total, non-monotone** |
| **`geiping2023cramming` §4.2** | **bidirectional, 1 GPU/1 day** | deep-narrow | *"provides no gains"* |
| `levine2020depthwidth` §5.2.2 | decoder-only AR, small sizes | too-deep regime | *"deeper self-attention networks perform worse than shallow ones"* |

**CLAUDE.md's "SCMD is too shallow" claim needs two amendments, both material.**

*Amendment 1 — the `raffel2020t5` +1.93 is not a clean depth result.* The two rows are iso-parameter
but **not** iso-compute (row 3 is at `M/2`), and the deeper row additionally *ties the encoder and
decoder stacks* while the shallow one does not. What the pair measures is "depth-with-stack-sharing
beats parameter-independence-at-half-depth at equal parameters and double compute". The note states
this correctly; CLAUDE.md's summary ("+1.93 GLUE for depth at equal parameters under a denoising
objective") drops both qualifiers.

*Amendment 2 — CLAUDE.md names one dissent (Cramming) and there are two.* The second is
`narang2021modifications`, and it is **the most transferable measurement in the lane**: 223M
encoder-decoder, span-corruption denoising, iso-parameter, **five seeds**, and depth 6 → 24 spans
**0.026 nats, non-monotone at the deep end** (final loss 18L 1.831 < 12L 1.838 < 24L 1.843 < 8L
1.847 < 6L 1.857), against a **0.049-nat** effect from changing one activation function. Its own
prose overstates its table, and the note says so. Cramming's dissent is explicable by its
wall-clock-capped single-pass budget (a mechanism that does not bind SCMD); **Narang's is not
explicable away** — it is the same objective, same architecture family, same iso-parameter protocol,
with error bars, and it says depth-vs-width at fixed parameters is the cheapest place to stop
optimising.

**The arithmetic that survives all of it.** `warner2024modernbert` and SCMD's `main-150M` are the
same width, the same parameter count and the same family, with the budget spent oppositely — and the
reconstruction closes to the stated totals [d]:

| | ModernBERT-base | SCMD `main-150M` |
|---|---|---|
| `d_model` | 768 | 768 |
| layers | **22** | **14** (6 enc + 8 dec) |
| FFN inner dim | **1,152 = 1.5×d**, GeGLU | **3,072 = 4×d**, GELU |
| per-layer params | 5.013M | 7.078M enc / 9.437M dec |
| embedding (tied) | 38.7M (V = 50,368) | 25.17M (V = 32,768) |
| **total** | **149.0M** (stated: "149 million") | 42.47 + 75.50 + 25.17 + 0.455 pos + 1.180 pointer = **144.77M** (stated: 144.8M) |

`pilot-40M` closes the same way: `4 × 3.146 + 6 × 4.194 + 8.389 + 0.303 + 0.524 = 46.97M` against
the stated 47.0M. **Both reconstructions are exact once the pointer head's two `d×d` projections are
counted**, which is a useful check that P4 can re-run on any candidate shape.

**What narrowing the FFN buys, at constant parameters [d].** Substituting ModernBERT's 1.5×d GeGLU
(enc layer 5.013M, dec layer 7.372M at `d = 768`; enc 2.229M, dec 3.278M at `d = 512`) into the same
budget:

| tier | current | same budget, 1.5×d GeGLU FFN |
|---|---|---|
| `pilot-40M` (47.0M) | 4 enc + 6 dec = **10 layers** | ≈ **8 enc + 6 dec** or **6 enc + 8 dec** = **14 layers** |
| `main-150M` (144.8M) | 6 enc + 8 dec = **14 layers** | ≈ **11 enc + 9 dec** = **20 layers** (148.3M) |

**+40% depth for zero parameters, one config change.** That is the lane's most concrete
recommendation, and it is the one that survives Narang's flat-depth result *least* well — see the
transfer table in §4.

### 2.6 How to split a depth budget between two stacks — the pass-2 recommendation is retracted

The lane's only "put depth in the encoder" measurements — `tay2022scale`'s `Small 32EL` and
`wang2019deeptransformer`'s 144M/25-enc-layer row — are both **autoregressive** encoder-decoders.
`kasai2021deepshallow` runs the identical manipulation in one codebase under both decoding regimes:

| | 6-6 | 12-1 | Δ |
|---|---|---|---|
| AR decoder | 28.34 BLEU | ≈ 6-6 | ~0 |
| **DisCo (parallel, iterative)** | **27.35** | **26.75** | **−0.60** |

with a stated and separately tested mechanism — *"an NAR decoder needs to learn target word ordering
from scratch"*. SCMD's decoder is on the parallel side and its canvas is a `Ly = 384` Lean proof with
no monotone alignment to the premise set at all.

`xu2021tradinglayers` gives the AR-side interior optimum at constant total depth (verified against
the PDF): 6-6 = 27.96, **8-4 = 28.61 (the peak)**, 9-3 = 28.53, 10-2 = 28.47, **11-1 = 27.02**
(−1.59 from the peak). The paper's own headline configuration keeps **four** decoder layers.

**Joint recommendation: add encoder layers; do not remove decoder layers to pay for them.** SCMD's
current 4+6 and 6+8 are *decoder-heavier* than every configuration in `xu2021tradinglayers`' table,
which under the AR literature is the conservative side and under `kasai2021deepshallow` is the
correct side.

### 2.7 The FLOP arithmetic nobody in the lane states — and it inverts "encoder depth is cheap" [d]

Every depth-split source in the lane is a *sentence-to-sentence* model where the encoder and decoder
see comparable numbers of positions. SCMD's encoder sees **5,248** positions and its decoder **384**.
Counting projection MACs per training example, in units of `d²`:

| block | count | share |
|---|---|---|
| encoder (`n_enc × 5,248 × 12d²`), `n_enc = 6` | 377,856 | **74.8%** |
| decoder cross-attention Q/K/V/O (`n_dec × (384 + 5,248 + 5,248 + 384) d²`), `n_dec = 8` | 90,112 | 17.9% |
| decoder self-attention + FFN (`n_dec × 384 × 12d²`) | 36,864 | 7.3% |

Three consequences P4 must price:

1. **At training time one encoder layer costs ≈ 13.7 decoder layers.** "Encoder depth is cheap" is a
   fact about `O(EN)` vs `O(DTN)` at *inference* (`kasai2021deepshallow` Tab. 1) and is **false for
   SCMD at training**. The `Lp` move made it worse: the encoder's share was 66.8% at `Lp = 32` and
   is 74.8% at `Lp = 80`.
2. **At sampling time it flips.** The memory is fixed across denoising steps, so cross-attention K/V
   can be cached; per step the decoder costs `n_dec × 384 × 12d² + n_dec × 768 d²` = 43,008 `d²`.
   At `T = 32` the decoder is **78%** of sampling cost, at `T = 64` **87%**. So **encoder depth is
   expensive to train and free to sample; decoder depth is cheap to train and expensive to sample.**
   R4's gate is a *sampling* metric measured after a *training* budget, so the two directions are
   not interchangeable and the pilot's 21.5 hours prices only one of them.
3. **The decoder's cross-attention K/V projections over the 5,248-position memory are 2.4× the
   entire decoder self-attention + FFN cost.** `xiao2019sharedattention` §3.1 shares exactly that
   tensor across decoder layers and Tab. 4 attributes *half* its total speed-up to it. Computing K/V
   from the memory **once** and reusing across all 8 decoder layers saves `7 × 5,248 × 2d²` =
   73,472 `d²` — **14.6% of total training forward FLOPs**, for an architecture change that
   `xiao2019sharedattention` measured at +0.06 BLEU in MT.

### 2.8 Depth bought by repetition — three settings, three scales, one answer

| source | setting | comparison | result |
|---|---|---|---|
| **`takase2021sharing` Tab. 1** | **AR enc-dec, WMT16, 3 seeds** | 61M cycling a 6-layer block to N=18 vs **18+18 at 149M** vs **210M wide** | **27.31 vs 26.94 vs 26.81** (verified against the PDF) |
| **`lee2026loopmdm` §4.2** | **masked diffusion, `d = 512`, 8 heads, 14 layers** | 14-layer looped vs 21-layer baseline at **matched per-step FLOPs** | **+2.7 (S=8) / +3.4 (S=16)** GSM8K |
| **`carballo2026recursivemdm` §1** | **masked diffusion**, Sudoku/Countdown | 6 layers × 5 loops (10.6M) vs 30 layers single-pass (53.1M) | matches at equal denoising steps |

`takase2021sharing`'s table has SCMD's two parameter tiers as literal rows and the cycled 61M wins.
`lee2026loopmdm`'s model is `d = 512` / 8 heads / 14 layers — `pilot-40M`'s width and `main-150M`'s
layer count — and it **states and answers the exact open question** `liu2024mobilellm`'s note left:
*"It is unclear whether looping should help in this setting since MDMs already perform iterative
computation across denoising steps."* It does.

Three costs, all stated in the notes and all binding on SCMD:
- **Throughput.** `takase2021sharing`'s CYCLE(REV) at N=18 runs at ×0.98 against the 61M Vanilla's
  ×2.02 — **half the throughput**. Depth is free in parameters and not in wall clock, which is
  SCMD's binding resource.
- **Placement is a three-way tuned optimum.** `lee2026loopmdm` Tab. 4: loop near input or output is
  *worse than baseline*; `n_m > 6` looped layers is *worse than baseline*; `S_max` too large is
  worse. Not a free flag.
- **Neither MDM paper uses SCMD's `1/t`-weighted NELBO.** A looped block sees every timestep;
  whether looping interacts with the reweighting is unmeasured (this is lane C's question).

`carballo2026recursivemdm`'s RQ2 — **recursion partially substitutes for denoising steps** (15 total
forward passes at `T=5, L_s=3` ≈ 40 single-pass steps) — is the one result that could make the trade
net-positive on wall clock, and it is the one most needing re-measurement at SCMD's shape.

### 2.9 Cross-attention — sourced on three of four axes, all pointing the same way

- **Which sub-layer matters.** `yang2020sublayer` (62.9M/213.9M enc-dec, from scratch, 3 runs):
  *"SEM guides the representation evolution within NMT decoder"* (SEM = cross-attention), *"TEMs do
  not significantly affect the"* trajectory (TEM = decoder self-attention), and the **entire decoder
  FFN** can be dropped for **0.1–0.3 BLEU and 11–14% of both training and inference time**. At
  `main-150M` that is 8 × 4.719M = **37.75M, 26% of the model**.
- **How many heads.** `michel2019heads`: *"pruning more than 60% of the Enc-Dec attention heads will
  result in catastrophic performance degradation, while the encoder and decoder self-attention
  layers can still produce reasonable translations … with only 20% of the original attention
  heads."* Substituting a single head for the last encoder-decoder attention layer costs **≥13.5
  BLEU**.
- **How often.** `xiao2019sharedattention` Tab. 3: recomputing cross-attention only every 3rd of 6
  decoder layers is **+0.06 BLEU and +38.8% throughput**; pushed further it costs 0.63 BLEU. Its own
  tuning found cross-attention tolerates *less* sharing than self-attention.
- **Insertion frequency, from a different direction.** `alayrac2022flamingo` §3.3: every-layer is
  quality-optimal; every-4th at 32 layers is −1.9% for +66% training speed. **SCMD's decoder is 6/8
  layers — far below where the trade becomes attractive**, so every-layer cross-attention is the
  right default and Flamingo should not be cited to thin it.
- **The zero-init tanh gate.** `alayrac2022flamingo`: one learnable scalar per layer, `α = 0` at
  init, worth 4.2% plus removal of an instability — **but its primary motivation is catastrophic
  forgetting in a frozen LM, which does not apply to SCMD at all.** The note calls this its
  weakest-grounded recommendation; treat it as a one-scalar experiment.

**Still unmeasured anywhere: cross-attention width (`d_kv`), its normalisation placement and its
initialisation, in a from-scratch encoder-decoder at ≤150M.** Pass 3 records four search queries
across three passes returning nothing. `wang2022magneto` is the only source with a *policy*
(one LayerNorm inside cross-attention; cross-attention weights **not** scaled at init), stated in one
sentence.

### 2.10 Head count and head_dim

- `bhojanapalli2020lowrank` (ICML 2020, theorem + BERT-family): head size below the *sequence
  length* rank-limits the head. Applied to SCMD [d]: per-slot encoder `n = 80` against
  `head_dim = 64` (factor 1.25, essentially clean); **decoder `n = 384` against 64 — a 6× shortfall,
  worse than the BERT-base case the paper cites**; cross-attention is `384` queries against `5,248`
  keys, which the theorem does not cover. **The actionable negative: do not raise head count at
  fixed `d`** — *"the only way to increase the number of heads without introducing the low-rank
  bottleneck is by increasing the embedding size `d`"*.
- `tay2022scale` §4.3, empirically and over 100+ checkpoints: *"`d_kv` and `NH` does not influence
  the Pareto frontier as much as other knobs."*
- `liu2024mobilellm` App. D at 125M/350M: 16 heads with **head_dim ≈ 64** is the best accuracy/memory
  point.
- `geiping2023cramming`: fewer heads parallelise better and give a slight pre-training boost, *"Yet,
  reducing the amount of heads also decreases finetuning performance, so we ultimately keep all 12
  heads."*
- `ainslie2023gqa`: **does not transfer.** The authors state the mechanism themselves — the benefit
  is decode-time KV-cache bandwidth under autoregressive decoding, and *"larger models suffer
  relatively less from memory bandwidth overhead."* SCMD has no incrementally-grown KV cache; the
  cross-attention K/V is computed once per example. Keep full MHA.

### 2.11 Initialisation — three-way contradictory, which settles it by exhaustion

| derivation | encoder scale | decoder scale | scaling what |
|---|---|---|---|
| `wang2022deepnet` | `0.87·(N⁴M)^(−1/16)` = **0.550** at 4/6 | `(12M)^(−1/4)` = 0.343 | **post-LN / DeepNorm** residual |
| `wang2022magneto` | `√((1/3)·log 3M·log 2N)` = **1.415** at 4/6 | `√(log 3M)` = 1.700 | **Sub-LN** |
| `huang2020tfixup` | `0.67·N^(−1/4)` = **0.4281** at N=6 | `(9N)^(−1/4)` = 0.3689 | **no LayerNorm at all** |

Both DeepNet and Magneto claim the *same* derivation for the *same* purpose and print constants
2.6× apart in opposite directions. T-Fixup is a third answer and removes LayerNorm as part of the
package, so it is not scaling the same object. **None of the three handles asymmetric stack depths**
— T-Fixup assumes `L_e = 2N`, `L_d = 3N` for a single `N`, which is exactly what SCMD does not have.

Against them: `walsh2025olmo2` *measured* the depth-scaled family (`1/√(2·d·layer_idx)`), found it
worse for activation-scale preservation and for width-wise hyperparameter transfer, and replaced it
with a **flat `N(0, 0.02)` for every parameter**; and `narang2021modifications` found Fixup the
**worst row in its entire table** (2.382 ± 0.012 against a 2.182 baseline, and 2.95 vs 3.50 steps/s).

**Recommendation: plain `N(0, 0.02)`, no depth term.** It is the only option anyone reports having
chosen *after* measuring. What survives from DeepNet/Magneto is structural and worth encoding
anyway: **encoder and decoder want different constants, the constant depends on *both* depths
(cross-attention couples the stacks), and cross-attention and the Q/K projections are excluded.**

### 2.12 Embedding tying and the output head

**Keep the tie.** Five measurements, one direction:

| source | scale/objective | result |
|---|---|---|
| **`narang2021modifications`** | **223M enc-dec denoising, 5 seeds** | untied costs +50M params and is **worse** on early loss (2.195 vs 2.182, ~2.6σ) |
| **`geiping2023cramming`** | **BERT-base, 1 GPU/1 day** | *"no improvements from decoupling"* |
| `batley2026leviathan` §5.2 | 400M decoder-only, V=200k | fully untied with **50% more parameters** underperforms tied (2.801 vs 2.784); gap is front-loaded |
| `liu2024mobilellm` Tab. 1 | 135M decoder-only AR | tying costs 0.2 points, saves 12% params; **reinvesting them in 2 layers returns 45.0 > 44.8 untied** |
| **`chung2021rethinking` §4** | **177M bidirectional MLM, multilingual** | naive untying is **+0.4 average**, *"not uniformly observed"* |

`batley2026leviathan`'s scale curve is the decisive one for SCMD: the benefit of *any* decoupling is
0.7% at 200M, 2.2% at 400M, 3.5% at 1.2B — **below 1% at the smallest scale measured, which is still
1.4× `main-150M`.** Extrapolating down, at 47M–145M it is at or under the noise floor.

**The unexplored lever is `chung2021rethinking`'s and SCMD's tie forbids it:** decoupling the
*shapes* (small input embedding, full-width output head) beat the reverse allocation with 43% fewer
fine-tuning parameters. SCMD cannot do it because the pointer logits are dot products against
`d_model`-wide encoder states, so the output side cannot be narrowed independently — the same reason
`reid2021subformer`'s SAFE and `lan2020albert`'s `E = 128` factorisation are unavailable.

**One cheap mitigation SCMD does not have.** `warner2024modernbert` keeps exactly one bias in the
whole model, in the final decoder linear layer, *"hypothesiz[ing] a decoder bias might help
alleviate weight tying's negative effects."* Under SCMD's shared softmax the tied head has one degree
of freedom fewer than the pointer head it competes with. At `V = 16,384` that is 16,384 parameters —
**0.03% of `pilot-40M`**.

### 2.13 The pointer head — the ablation exists and says the choice does not matter

`gu2016copying` (CopyNet) is the published architecture with SCMD's normalisation structure, and it
states the R9 mechanism in 2016: *"Due to the shared normalization term, the two modes are basically
competing through a softmax function"*; *"there is no need for any additional labels for modes"*;
and when the target is not copyable *"the copy-mode is discouraged due to the competition from the
shared normalization term Z."*

`chang2023pointer` Tab. 2 then measures the merging rule at matched parameters on one base model,
twice (OWT perplexity, corrected labels):

| mechanism | 133M | 371M |
|---|---|---|
| no pointer | 18.74 | 15.71 |
| Pointer-Generator `p_gen` **gate** | 18.43 | 15.60 |
| Pointer-Sentinel (merges **probabilities**) | 18.48 | 15.60 |
| shared softmax (merges **logits**, CopyNet-style) | 18.58 | 15.63 |

**Spread across the three: 0.15 at 133M, 0.03 at 371M**, against a 0.31/0.11 gap to the no-pointer
baseline. **This closes the question and frees an ablation slot.** `notes/gu2016copying.md`'s caveat
*"The choice between SCMD's one-softmax and a gated head is unmeasured in the literature, in either
direction"* is now stale and should be cross-referenced to `chang2023pointer`.

The mechanism half is the more useful. A variant with *no copy semantics at all* (a separate
normalisation partition using global embeddings) matches the copy-based ones, and the authors
conclude *"the improvement of pointer networks come from breaking the softmax bottleneck."* For SCMD
— whose pointer selects among 64 *slots* rather than copying surface tokens, and whose slot names are
now randomised so the target is a **semantic** match rather than a lexical copy (§5.3 v1.2 note) —
that is both a better story for why the joint head works and a redirection for R9's instrumentation:
**measure the rank of the joint `[vocab ; pointer]` distribution, not the pointer's isolated
accuracy.**

Also on this axis: `narang2021modifications`'s **Mixture of Softmaxes** row is a clean negative for
the other route to extra output rank — 2.227 early (worse), 1.821 final (0.017 better), and
**2.24 vs 3.50 steps/s, i.e. 36% of throughput gone.**

### 2.14 Vocabulary size

`tao2024scalingvocab` fits `N_v^opt ∝ N_nv^0.83` over 33M–3B; its published prediction table *starts*
at `N_nv = 3B → V ≈ 37–43K`, two to three orders of magnitude above SCMD's tiers. The applicable arm
is the data-constrained one: holding `N_nv = 302M` and shrinking the data, the empirically best
vocabulary moves **16K → 10K**, described as *"a mechanism to prevent over-fitting"*.

**Both of SCMD's directions — small model, scarce data — push the optimum down.** At `pilot-40M` the
tied 16,384-row embedding is **8.389M of 47.0M, 17.9%** [d]; at `main-150M`, 25.17M of 144.8M,
17.4%. Nothing in the literature argues for a larger vocabulary here. If P4 wants embedding
parameters back, this is the source that supports shrinking — but `ms16k` was selected at S4 on
measured chars/token (3.8206), holdout recovery (408/408), `<unk>` = 0 and `Ly = 384` overflow
(0.69%), all `[m]` on mathlib, which is stronger evidence for this corpus than a web-text scaling
law. **Not a change to make blind.**

### 2.15 Parameter sharing

Two papers run the *same five* strategies and disagree by an order of magnitude:

| | `lan2020albert` (bidirectional MLM) | `reid2021subformer` (generative enc-dec) |
|---|---|---|
| all-shared | 79.8 vs 82.3 not-shared (**−2.5 of ~82**) | **14.3 vs 27.7 (−13.4 of 27.7)** |
| the working variant | **shared-attention 81.7 at 64M > not-shared 81.6 at 89M** | Sandwich 27.3 at 38M ≈ 27.7 at 61M; **122M ≈ 210M** |

Not a contradiction as measurements — sharing is cheap for *representation learning* and
catastrophic for *generation*. **SCMD is a generative encoder-decoder with a bidirectional decoder
under a denoising objective, on neither side cleanly.** The joint policy the three sharing papers
support: **share attention rather than FFN; never share the first or last layer of a stack; prefer
repeating an `M`-layer block to sharing one layer everywhere** (`takase2021sharing`'s Universal row:
26.90 at ×1.00, and deepening it changes nothing).

`raffel2020t5`'s **encoder↔decoder stack sharing** is a *different object* and should not be
conflated: it costs 0.47 GLUE and halves the non-embedding parameters at 220M. In a 100-epoch
data-constrained regime that is a regularisation lever, not just a memory one — and
`lan2020albert` states the framing explicitly (*"The parameter reduction techniques also act as a
form of regularization"*). **Nobody has measured sharing under data repetition**, and
`xue2023repeat` (held, lane D) shows dropout flipping from −0.9 to **+1.2** in exactly this regime,
so the expected value of the regularisation term is different from — and probably larger than — its
single-pass value.

At `pilot-40M` the attention block is `4d² = 1.049M` per layer; sharing it across 9 of 10 layers
frees **9.4M, 20% of the model** [d].

### 2.16 Depth as a regularised resource

`fan2020layerdrop`'s rows are the direct precedent for the asymmetric stacks the depth literature
recommends: **12 enc + 6 dec reaches 30.2 BLEU where the unregularised model *diverges* at 12
encoder layers**; 6 enc + 8 dec beats 6+6 on CNN-DailyMail. Its stated motivation is overfitting on
a small corpus (Wikitext-103), which is the closest published analogue to 31.6M tokens × 100 epochs.

Against it, `huang2020tfixup` §4.5 pins the small-data depth ceiling: *"After 50 layers we observe
over-fitting which can be attributed to the small dataset size"* — on **160k sentence pairs**. SCMD
is at 14 layers on 31.6M tokens. **Depth is not where SCMD's overfitting risk lives**, which removes
the standing objection to §2.5/§2.8's recommendations. And SCMD already has pre-norm, which
`wang2019deeptransformer` measures as sufficient to `L = 20`; **LayerDrop is the fallback, not the
first move.**

---

## 3. Contradictions — 17 catalogued

### Real (different scale, objective, or setting)

| # | axis | who disagrees | is it real, and why |
|---|---|---|---|
| R-1 | deep-narrow | `geiping2023cramming` *"no gains"* vs `tay2022scale`/`turc2019wellread`/`warner2024modernbert`/`raffel2020t5`/`wang2019deeptransformer` | **Real — budget mechanism.** Cramming caps wall clock on single-pass data, so a slower deep model ingests fewer tokens and tokens are the binding resource. SCMD's corpus is fixed and revisited 100×: depth costs wall clock, not data. Documented in the Cramming note. |
| R-2 | depth at the closest setting | **`narang2021modifications`** flat (0.026 nats, 6→24L, 5 seeds, 223M enc-dec denoising) vs the whole depth chorus | **Real and under-weighted.** Same objective, same family, iso-parameter, with error bars. Differs from the chorus in *metric* (held-out loss vs downstream) and *scale*. **Not named in CLAUDE.md's "SCMD is too shallow" claim.** |
| R-3 | encoder-heavy split | `tay2022scale` `32EL` / `wang2019deeptransformer` vs **`kasai2021deepshallow`** (−0.60 BLEU under parallel decoding) and `xu2021tradinglayers` (11-1 collapses −1.59) | **Real — decoding regime**, with a stated and separately tested mechanism. Retracts the second pass's Finding 1. |
| R-4 | too-deep at small size | `levine2020depthwidth` §5.2.2 vs everyone | **Real** — an empirical finding its own theory does not predict, and a possible mechanism for R-1 independent of Cramming's wall clock. Threshold `L_th ~ log(d_x)`, so at `d = 512` the depth-efficient region extends well past 10 layers. |
| R-5 | encoder-decoder init | `wang2022deepnet` 0.550 vs `wang2022magneto` 1.415 vs `huang2020tfixup` 0.4281, all claiming derivation; vs `walsh2025olmo2` (measured, abandoned) and `narang2021modifications` (Fixup worst row) | **Partly definitional** (three different normalisation regimes) **and partly a real unresolved contradiction** between DeepNet and Magneto, who claim the *same* derivation. Neither PDF reconciles it. |
| R-6 | extra normalisation | `shleifer2021normformer` (57% of compute to match on MLM at 125M) vs `geiping2023cramming` (*"no additional benefit"*, tested by name) and `wang2022magneto` Sub-LN (+0.6 GLUE at BERT-base) | **Real — budget.** The null agrees with SCMD's budget; the positive agrees with SCMD's scale and objective family. |
| R-7 | pre-norm quality vs stability | `nguyen2019transformers` (post-norm +0.75 BLEU at high resource) vs `wang2019deeptransformer`/`xiong2020onlayernorm` (post-norm does not train deep) vs `kim2025perilin` (pre-LN's own failure ≥400M) | **Real — data regime × depth.** All three are simultaneously true; SCMD is low-resource and shallow, so pre-norm wins on both counts. |
| R-8 | GLU parameter policy | 4 policies at 110–150M, no clean arm; plus `shazeer2020glu` 9σ at 223M on loss vs `zhao2026stilltransfer` GeGLU **inside the 95% bootstrap** at 1.2B on downstream | **Real, and unresolved.** The 1.2B null could be scale, metric or architecture; `zhao2026stilltransfer` does not disentangle them and says so. |
| R-9 | head geometry | `bhojanapalli2020lowrank` (theorem: `head_dim` ≥ `n`) vs `tay2022scale` (`NH`/`d_kv` barely move the Pareto frontier) vs `michel2019heads` (heads redundant at test time, except cross-attention) | **Not formally in conflict** — a worst-case representational theorem, a downstream Pareto statement, and a post-hoc pruning study. But a P4 proposal to change head geometry must say which it relies on. |
| R-10 | parameter sharing | `lan2020albert` −2.5 of 82 vs `reid2021subformer` −13.4 of 27.7 for the same all-shared strategy | **Real — representation vs generation objective.** SCMD is between them. |
| R-11 | weight decay | `gu2025attentionsink` Tab. 2 (γ = 0.5 costs 0.07 nats at 60M) vs `kim2025perilin` Fig. 10 (wd 0.33, 10× baseline, suppresses pre-LN divergence at 400M) | **Real — scale.** At 60M the 10× weight decay is not free. Cross-lane (D) but the mechanism is architectural. |

### Definitional — a conflation, not a disagreement

| # | apparent conflict | resolution |
|---|---|---|
| D-a | `raffel2020t5` "sharing parameters across the encoder and decoder performed nearly as well" (−0.47 GLUE) vs `reid2021subformer`'s all-shared collapse (−13.4 BLEU) | **Different objects.** T5 shares *stack to stack* (encoder layer `i` with decoder layer `i`); Subformer shares *layer to layer within* a stack. Easy to conflate and the notes do not cross-reference. |
| D-b | "QK-norm is/isn't isolated" | **Two operations sharing a name.** `henry2020qknorm` = ℓ₂ along the head dim + a learned scalar `g`, no `1/√d`. `rybakov2024stability`/`walsh2025olmo2`/`zhao2026stilltransfer` = LayerNorm or RMSNorm on Q and K, keeping `1/√d`. Both rybakov and zhao isolate the *latter*. |
| D-c | tying: `chung2021rethinking` +0.4 for untying vs four sources finding null-to-negative | **Scale and shape.** The +0.4 is a *naive* untie at fixed shape on a 177M multilingual model with V ≈ 250k where embeddings are ~50% of parameters; SCMD's are 18%. The real lever chung identifies (decoupled *shapes*) is unavailable to SCMD. |

### Stale repo prose — internal, not a source contradiction

| # | where | what |
|---|---|---|
| S-1 | `notes/nguyen2019transformers.md`; echoed in `notes/walsh2025olmo2.md` | *"nothing in the library isolates QK-Norm's effect"* — **false since pass 1**, per `rybakov2024stability` Tab. 4 and `zhao2026stilltransfer`. `DISCREPANCIES.md` G-2's own narrower wording ("this paper never isolates QK-Norm") is correct and should be the canonical form. |
| S-2 | `notes/gu2016copying.md` caveat; `.staging/tierG1-architecture.md` Finding (e) | *"the choice between SCMD's one-softmax and a gated head is unmeasured in the literature, in either direction"* — **false since pass 3** (`chang2023pointer` Tab. 2). Pass 3's Merge note 6 already flags this; the note itself was not updated. |
| S-3 | `INDEX.md` `tay2022scale` row; CLAUDE.md Tier G preamble | *"the worst pre-training perplexity in the table"* — **false against the PDF** (D-1). Fixed in the note only. |

---

## 4. Transfer pricing — every recommendation, with the regime it was validated in

SCMD is a **47M / 145M encoder-decoder**, **masked-diffusion** objective, **bidirectional decoder**,
**31.6M tokens × 100 epochs**, **one 24 GB consumer GPU**, gated on **verified pass@1**. Most of this
lane is decoder-only AR at ≥1B on single-pass data. `so2021primer` App. A.12 is the lane's own
warning, from authors who ran the check: *"architectural modifications that work well for
decoder-only auto-regressive language models may not necessarily be as effective for encoder-based
masked language models."*

| recommendation | strongest evidence | scale / objective validated at | transfers? |
|---|---|---|---|
| **keep pre-norm** | `xiong2020onlayernorm`, `wang2019deeptransformer`, `nguyen2019transformers` | 6–110M enc-dec + BERT-base, AR/MLM, from scratch | **Yes.** In-family, in-scale, and the low-resource arm is SCMD's. |
| **keep the tie** | `narang2021modifications`, `geiping2023cramming`, `batley2026leviathan` | 223M enc-dec denoising (5 seeds); BERT-base 1-GPU; 200M–1.2B decoder-only | **Yes.** Two of three are in-family; the third's scale curve extrapolates the right way. |
| **keep full MHA, `head_dim = 64`, 8/12 heads** | `tay2022scale`, `liu2024mobilellm`, `ainslie2023gqa` (negative) | 61M–11B enc-dec; 125–350M AR | **Yes**, and GQA is refused for a mechanism the GQA authors state. |
| **do not raise head count at fixed `d`** | `bhojanapalli2020lowrank` | theorem + BERT-family bidirectional at `n = 128` | **Yes** as a negative; the theorem is architecture-independent. |
| **flat `N(0, 0.02)` init, no depth term** | `walsh2025olmo2`, `narang2021modifications` | 7B decoder-only; 223M enc-dec denoising | **Yes**, weakly — it is the only option chosen after measurement, and the three alternatives contradict each other. |
| **swap LayerNorm → RMSNorm for throughput** | `zhang2019rmsnorm`, `narang2021modifications` | 65M enc-dec `d=512`/8 heads; 223M enc-dec denoising 5 seeds | **Yes.** Both in-family, both at or near SCMD's geometry. 5–7% of step time; ModernBERT's kernel objection is obsolete. |
| **remove LayerNorm and linear biases** | `raffel2020t5`, `warner2024modernbert`, `geiping2023cramming` | 220M enc-dec; 149M bidirectional; BERT-base | **Yes**, but **never ablated by anyone** — three recipes ship it, none measured it. |
| **add a LayerNorm after the embedding block** | `geiping2023cramming`, `warner2024modernbert` | BERT-base 1-GPU; 149M bidirectional | **Yes**, in-family and in-scale, but likewise unablated. |
| **sparse token prediction (vocab projection only at supervised positions)** | `izsak2021budget`, `geiping2023cramming` | BERT-Large 24h; BERT-base 24h | **Yes** — it is an identity-preserving implementation change, not a modelling one. **Check first whether SCMD already does it**: with `Ly = 384`, a `16,384 + 64`-wide head and a loss defined only at masked positions, this may be free VRAM and FLOPs sitting on the table. |
| **narrow the FFN to 1.5×d GeGLU, spend it on layers** | `warner2024modernbert` (design), `tay2022scale`, `turc2019wellread`, `raffel2020t5` | 149M bidirectional (unablated design choice); 61M–11B enc-dec AR-decoder; 35–110M bidirectional MLM | **Contested.** The depth half is in-family; **`narang2021modifications` is the one iso-parameter multi-seed depth sweep in SCMD's exact objective and it is flat.** The FFN-narrowing half is a *design choice* ModernBERT never ablated. **Do not adopt; make it the pilot's first architecture arm.** |
| **buy depth by looping a shared block** | `takase2021sharing`, `lee2026loopmdm`, `carballo2026recursivemdm` | 61M/149M AR enc-dec (3 seeds); 125M masked diffusion at `d=512`/8 heads; 10–53M masked diffusion on Sudoku | **Best-transferring depth result in the lane** — two of three are masked diffusion, one at SCMD's exact width. **But: half the throughput, a three-way tuned optimum, no encoder-decoder arm, and none uses a `1/t`-weighted NELBO.** |
| **cut the decoder FFN** | `yang2020sublayer` | 62.9M/213.9M AR enc-dec NMT, 3 runs | **Weak.** The one null result for decoder self-attention is explicitly the paper's least transferable claim (SCMD's decoder self-attention does a different job), and the FFN result *worsens* at the Big setting. 26% of `main-150M` is a large prize for a 0.1–0.3 BLEU result on a different objective. |
| **recompute cross-attention every k-th decoder layer / share the memory K,V** | `xiao2019sharedattention` | Transformer-base AR NMT, 6-layer decoder, 2019 kernels | **Quality half transfers; throughput half does not** (pre-FlashAttention). But §2.7's arithmetic says the *prize* at SCMD's geometry is ~5× MT's, because SCMD's memory is 5,248 positions rather than a 25-token sentence. |
| **zero-init tanh gate on the cross-attention residual** | `alayrac2022flamingo` | 3.2B–80B frozen-LM vision-language, single runs | **No** — its primary motivation (catastrophic forgetting) is absent for SCMD, and its own note calls it the weakest-grounded item. Cheap enough to try (one scalar/layer). |
| **QK-norm** | `rybakov2024stability`, `zhao2026stilltransfer` | 830M decoder-only single seed; 1.2B decoder-only 3 seeds | **Out of regime**, 6–25× SCMD's size, both decoder-only, no cross-attention arm anywhere. And `walsh2025olmo2` says it does not work without a matching norm placement. **Flagged: any QK-norm proposal must arrive with its normalisation placement attached.** |
| **Peri-LN** | `kim2025perilin` | 400M–3.2B decoder-only, 5 seeds | **Out of regime** — the mechanism is depth-driven exponential variance accumulation over 24+ layers; SCMD has 10–14. **The seed-variance halving is the transferable part and it matters for R4.** |
| **shrink the vocabulary** | `tao2024scalingvocab` | 33M–3B decoder-only AR on web text | **Out of regime in absolute terms** (SCMD is below the smallest tabulated prediction) **but both of its directions point down.** S4's `[m]` mathlib measurements outrank it. |
| **µ-centering / z-loss on the joint softmax** | `stollenwerk2026oec` | 16M–221M decoder-only, tied and untied, 350 runs | **In scale, out of objective and out of head structure.** Its own grid shows these are *stability* interventions with zero loss cost, and SCMD's 3e-4/6e-4 LR sits at the bottom of its sweep. **The transferable datum is the negative: `λ = 1e-4` is 1000× below the measured optimum.** |
| **logit soft-capping for R9** | `rybakov2024stability` Tab. 4 | 830M decoder-only | **Negative result, and it transfers as one:** soft cap 11.24 vs baseline 11.19 — a bound, not a calibration. It cannot make a bilinear pointer branch and a tied vocab branch commensurate; that has to be fixed at init (see D-3). |

**Recommendations resting only on out-of-regime evidence** (flagged as required): QK-norm, Peri-LN,
GQA (refused), the Flamingo gate, vocabulary shrinkage, and every logit-control mechanism for R9.
**Recommendations resting on unablated design choices** (a different weakness): no-bias linears, the
post-embedding LayerNorm, and ModernBERT's 1.5×d FFN ratio.

---

## 5. Redundant vs load-bearing

**Load-bearing — the lane's unique measurements.** Each is the only source in the library for what
it says: `kasai2021deepshallow` (AR-vs-parallel depth split), `chang2023pointer` (the merging-rule
ablation), `xiao2019sharedattention` (cross-attention frequency), `yang2020sublayer` (decoder
sub-layer importance), `michel2019heads` (self- vs cross-attention head pricing),
`takase2021sharing` (61M/149M cycled-vs-deep), `lee2026loopmdm` + `carballo2026recursivemdm` (depth
*inside* masked diffusion), `narang2021modifications` (the only multi-seed iso-param enc-dec
denoising sweep), `tay2022scale` (100+ enc-dec checkpoints + the loss/downstream inversion),
`warner2024modernbert` (149M @ `d=768` bidirectional at SCMD's exact budget), `geiping2023cramming`
(SCMD's exact hardware budget, everything re-ablated), `turc2019wellread` (bidirectional depth grid
at pilot size), `stollenwerk2026oec` (16M–221M tied/untied output-head grid),
`bhojanapalli2020lowrank` (the head-size theorem), `gu2016copying` (the one-softmax precedent),
`fan2020layerdrop` (depth regularisation with a divergence datum), `zhang2019rmsnorm` (LN→RMS at
`d=512`/8 heads enc-dec), `xiong2020onlayernorm` (the derivation), `levine2020depthwidth` (the
too-deep failure), `wang2019deeptransformer` (independent 144M-vs-257M replication),
`xu2021tradinglayers` (the interior optimum curve), `lan2020albert` + `reid2021subformer` (the
sharing split), `zhao2026stilltransfer` (the noise-floor methodology), `zhang2025redllm` (enc-dec vs
dec-only scaling, and the param/compute basis problem), `tao2024scalingvocab` (the vocabulary law),
`huang2020tfixup` (the third init derivation + the small-data depth ceiling), `gu2025attentionsink`
(60M sink study + the weight-decay table).

**Redundant or corroborating only — 8 entries, none worth dropping but none worth re-reading first:**

| key | why it adds little | what to keep it for |
|---|---|---|
| `shazeer2020glu` | Same lab, codebase and baseline as `narang2021modifications`; the two GLU numbers are one measurement replicated | **The 2/3 rule** — the bookkeeping that makes "same params" honest — and the `FFN_Bilinear` row |
| `nguyen2019transformers` | Third confirmation that norm *choice* is a wash | The pre/post-norm reversal at high resource; Table 5's no-warmup-by-depth grid; the G-2 provenance fix |
| `liu2024mobilellm` | Decoder-only AR; `turc2019wellread`/`tay2022scale`/`raffel2020t5` cover the same conclusion in-family | Table 1's tying-plus-reinvest-in-depth row |
| `levine2020depthwidth` | Decoder-only AR with a 2,000-token vocabulary, i.e. embedding-light parameter accounting that does not match SCMD's 18% | The `L_th ~ log(d_x)` threshold and the too-deep regime |
| `ainslie2023gqa` | Verdict is "does not transfer" | A documented negative, so the question is not reopened |
| `alayrac2022flamingo` | Frozen-LM motivation absent; own note calls it weakest-grounded | The every-layer cross-attention ablation (−1.9% at every-4th, 32 layers) |
| `henry2020qknorm` | Headline is a confounded joint effect (G-2) | The `g₀ = log₂(L²−L)` rule and the 31–48M from-scratch regime |
| `izsak2021budget` | "Train large" is adopted, not derived, and Cramming measured it and disagreed | **Sparse token prediction** — the one directly applicable trick |

`wang2022deepnet` and `wang2022magneto` are jointly **one** finding ("the two published constants
contradict each other"), not two, and should always be read as a pair.

---

## 6. Prose audit — CLAUDE.md, INDEX.md, whitepaper

### CLAUDE.md's four "second pass settled" claims — the two that are G.1's

**(1) "SCMD is too shallow, and it is not a decoder-only artifact."** *Direction correct, three
qualifications missing.*
- `raffel2020t5` Table 2's +1.93 GLUE is **iso-parameter but not iso-compute** (the 6+6 row is at
  cost `M/2`) and the deep row additionally **ties the two stacks**. Both numbers verified against
  the PDF; both qualifiers are in the note and absent from CLAUDE.md.
- `tay2022scale`'s `Small 32EL` does **not** hold "the worst pre-training perplexity in the table"
  (D-1). The inversion is real; the superlative is false.
- `turc2019wellread` verified: 6L/512H (35.4M) beats 2L/768H (39.2M) after masked-LM pretraining,
  and the effect **appears only for pretrained students** — randomly-initialised models track
  parameter count and nothing else, which strengthens the claim for a 100-epoch pretraining project.
- **Missing: `narang2021modifications`.** The one iso-parameter, multi-seed, encoder-decoder,
  masked-denoising depth sweep in the library is **flat and non-monotone**. CLAUDE.md names Cramming
  as the sole dissent. It is not.

**(3) "LayerNorm vs RMSNorm is settled — five independent nulls, ModernBERT choosing LayerNorm for
kernel availability."** *Substantially correct; two amendments (see §2.1).* The sixth measurement —
`narang2021modifications`, the closest setting — is a small **positive** for RMSNorm (0.015 early /
0.017 final nats, 5% faster), and two of the "five nulls" measure a different operation
(ScaleNorm) or a different baseline (non-parametric LayerNorm at 7B). The practical conclusion
strengthens rather than weakens: **RMSNorm is free-to-slightly-better and 5–7% faster, and the only
recorded reason to keep LayerNorm has expired.**

### INDEX.md

All 47 lane rows are present and their `substantiates` columns match their notes, with **one
exception**: the `tay2022scale` row carries D-1's false superlative. Suggested replacement for that
clause: *"…and the `Small 32EL` row scales only the encoder and beats a 1.6× larger model downstream
while having worse pre-training loss than every model it outranks."*

### whitepaper §5.1 / §5.2 / §5.3

Nothing in this lane's evidence contradicts §5.1's permutation-invariance argument. Four items:

1. **§5.3's R9 paragraph can now be quantified.** *"…nothing balances their scales at
   initialisation"* is true; the imbalance is **2.21× at `d = 512` and 1.80× at `d = 768`** [d], and
   the fix is a one-line init change on one pointer projection (D-3). Note that the correct number is
   **not** the 50× currently in `notes/stollenwerk2026oec.md`.
2. **§5.3's "Untested in the literature" is now half-sourced.** The *parallel* emission claim stands
   — nothing emits pointers at arbitrary positions in one softmax under a masked objective. But
   `gu2016copying` is the published one-softmax precedent (and names the competition as the design),
   and `chang2023pointer` measures the merging rule at matched parameters and finds it within noise.
   Both should be cited there.
3. **§5.1's efficiency arithmetic is stale twice over.** It states `64 × 32² ≈ 65k` against
   `2048² ≈ 4.2M` and a "64× cheaper" ratio; the v1.2 note updates it only to the *hypothesis*
   rendering's `Lp = 128`. At the shipped `Lp = 80`: `64 × 80² = 409,600` against
   `5,248² = 27.5M` — **the ratio is 67× and both absolute terms are 6.3× the original.** The
   conclusion survives; the numbers do not.
4. **§5.4's table is `Lp = 32` and correctly banner-marked PENDING** — but §2.7's FLOP split says the
   *shape* of the pending re-measurement matters, not just its magnitude: the encoder's share of
   training projection FLOPs moved from 66.8% at `Lp = 32` to **74.8% at `Lp = 80`** [d], so any
   depth decision priced against the old table will price encoder layers roughly 12% too cheap.

Minor: §5.3 writes the vocabulary as 32,768 while §5.4's pilot row is 16,384; §5.2's opening
paragraph still states `Lp = 32` and "2,176 tokens/example" before its own corrections.

---

## 7. The P4 decision surface

Ordered by how much evidence there is, not by how much they matter.

### Decide by adopting — the evidence is one-directional and in-family

| line | decision | evidence |
|---|---|---|
| norm placement | **pre-norm** (unchanged) | §2.2; becomes load-bearing if depth increases (`1/√L`) |
| norm type | **RMSNorm**, for the 5–7% | §2.1; the ModernBERT kernel objection is obsolete |
| biases | **remove all LayerNorm and linear biases**, except a single output bias on the decoder's final linear layer | `raffel2020t5`, `warner2024modernbert` (incl. the tying rationale), `geiping2023cramming`. 16,384 params = 0.03% of pilot |
| embedding | **one LayerNorm after the embedding block** | Cramming + ModernBERT both ship it |
| tying | **keep the tie**; do not spend parameters on untying | §2.12, five sources |
| heads | **8 at `d = 512`, 12 at `d = 768`, `head_dim = 64`, full MHA everywhere.** Do **not** raise head count at fixed `d`; do **not** cut cross-attention heads | §2.10 |
| init | **flat `N(0, 0.02)`**, no depth term; exclude Q/K and cross-attention from any scaling that is later added | §2.11 |
| pointer merging rule | **one softmax** (unchanged); **remove the gate-vs-softmax ablation from the pilot slate** | `chang2023pointer`: 0.15 ppl at 133M, 0.03 at 371M |
| pointer init | **initialise one of `W_q`/`W_k` at `N(0, σ_e²)` rather than Xavier** — 2.21× at `d=512`, 1.80× at `d=768` | D-3 [d]; cheaper than any auxiliary loss |
| output-head stabilisers | **none by default.** If z-loss is added, sweep `λ ∈ {1e-7, 1e-4, 1e-1, 1e2}` — the copied `1e-4` is 1000× below the measured optimum | `stollenwerk2026oec`; soft-capping is a measured null (`rybakov2024stability`) |
| implementation | **verify sparse token prediction is in place** — vocab projection only at supervised positions | `izsak2021budget`, `geiping2023cramming`. Free if missing |

### Decide by measuring — the pilot's architecture slate, in priority order

1. **FFN ratio ↔ depth, at constant parameters.** The single largest lever, fully specified [d]:
   `pilot-40M` 4+6 @ 4×d GELU → **8+6 or 6+8 @ 1.5×d GeGLU (14 layers, same 47.0M)**;
   `main-150M` 6+8 @ 4×d GELU → **11+9 @ 1.5×d GeGLU (20 layers, 148.3M)**. Four in-family sources
   endorse the depth; **`narang2021modifications` is flat and multi-seeded and must be the null
   hypothesis.** Confounded by construction (FFN ratio and depth move together) — run the
   parameter-matched 2/3-GEGLU-at-fixed-depth arm too, or the result is uninterpretable.
2. **Looping a shared block, decoder-first.** Zero parameters, one flag, and the only depth result in
   the lane measured **inside masked diffusion at SCMD's width**. Loop a small (≤6-layer)
   early-middle block; expect ~½ throughput; `carballo2026recursivemdm`'s step-substitution result
   is what could pay for it. It is also a **cheap partial test of C1** — the tasks it works on are
   globally-coupled constraint satisfaction.
3. **Cross-attention memory K/V sharing across decoder layers.** §2.7: **14.6% of training forward
   FLOPs** [d], `xiao2019sharedattention` measured the quality cost at +0.06 BLEU in MT. Cheaper and
   better-evidenced than cutting the decoder FFN.
4. **Cross-layer attention-parameter sharing** — `lan2020albert`'s policy (share attention, never
   FFN, never the first or last layer of a stack). Frees **20% of `pilot-40M`** [d] and, under 100
   epochs, is a *regularisation* lever whose sign nobody has measured. `xue2023repeat`'s dropout sign
   flip (−0.9 → +1.2 under repetition) is the reason to expect it to beat its single-pass value.
5. **The decoder FFN removal** — 26% of `main-150M`, but the weakest transfer in the top five.

### Genuinely undetermined — record as open, do not resolve by preference

- **How to split a depth budget between two stacks under a parallel decoder.** One row exists
  (`tay2022scale` `32EL`), it is AR, and `kasai2021deepshallow` says the sign flips.
  `zhang2025redllm` names imbalanced stacks as an open question in its own future work.
- **Cross-attention width, normalisation placement and initialisation** in a from-scratch
  encoder-decoder at ≤150M. Four search queries over three passes returned nothing.
- **Parameter sharing under data repetition.** Every source in §2.15 is single-pass.
- **Whether any depth result survives a `1/t`-weighted masked-diffusion objective.** The two MDM
  depth papers use standard losses.
- **Param-matched GELU vs GEGLU at ≤150M on a bidirectional model.** Four policies, no clean arm.
- **Whether encoder depth should be paid for at all**, given §2.7's 13.7× training-time cost ratio
  and the fact that it is free at sampling time. This trade is not stated anywhere in the lane.

### Two things P4 must carry into how it *reads* its own results

- **Do not select the architecture on validation NELBO.** `tay2022scale`'s `Small 32EL` (D-1,
  restated) and `zhao2026stilltransfer` (*"Sigmoid Attention's validation loss is only 2.4% above
  baseline and SSMax's only 3.0%, yet their CLIMB accuracies drop by 16 and 6 percentage points"*)
  are two independent demonstrations that loss and downstream quality can invert under an
  architecture change. R4's pass@1 gate is measuring a different ordering, not a more expensive
  version of the same one.
- **R4 has no stated noise floor.** `zhao2026stilltransfer` measured σ = 0.00208 on its downstream
  metric with three seeds and used it to eliminate 18 of 20 candidate improvements;
  `kim2025perilin` reports seed spreads of ±1.63 on ARC-Easy at 400M; `portes2023mosaicbert` runs
  n=5 for exactly this reason. A single-seed diffusion-vs-AR pass@1 comparison cannot distinguish a
  win from a seed.

---

## 8. Files touched

| file | change |
|---|---|
| `references/notes/tay2022scale.md` | Table 4 extract extended (`Mini-8L`, `Small 20L`, `Small 22L`); finding 2 restated; dated `Correction` block added. **D-1.** |
| `references/notes/chang2023pointer.md` | Table 2 column headers corrected `Wiki\|OWT` → `OWT\|Wiki`; dated parenthetical added; the 0.15/0.03 spread restated per corpus. **D-2.** |
| `references/.staging/review-tierG1-architecture.md` | this document |

Nothing else was modified. `scmd.bib`, `INDEX.md`, `CLAUDE.md`, `whitepaper.md` and `tests/` were
read only.

**Post-edit verification:** `python -m pytest tests/unit/test_refs_quotes.py -q` → **243 passed**;
the standalone lane checker → **47 notes · 394 fragments · 0 unreproducible**.

**Outstanding edits this review could not make:**
1. `INDEX.md`'s `tay2022scale` row and CLAUDE.md's Tier G preamble — D-1's false superlative.
2. `notes/stollenwerk2026oec.md` — D-3's 50× arithmetic; replacement text supplied in §1.
3. `notes/gu2016copying.md` and `notes/nguyen2019transformers.md` / `notes/walsh2025olmo2.md` —
   S-1 and S-2's stale "unmeasured" / "nothing isolates" sentences.
4. CLAUDE.md's "SCMD is too shallow" claim — add `narang2021modifications` as the second dissent and
   the iso-compute/stack-tying qualifiers on `raffel2020t5`'s +1.93.
5. CLAUDE.md's "five independent nulls" — add `narang2021modifications`'s positive.

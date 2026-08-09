# Reference library — open questions

What the library has not settled. `references/gpu/OPEN.md` and `references/lean/OPEN.md` have
carried this for the two measured KBs since they were written; the paper library was the one without
it, which meant an unresolved citation question had nowhere to live except inside whichever prose
paragraph last touched it.

**The rule both other ledgers state and this one inherits: unresolved is a result, an absent row is
not.** A question closed by "we looked and there is nothing" is an *answer* and belongs in
`SOLUTIONS.md`'s own "Searched, and nothing exists" table, which is where those live — this file
points at them rather than copying them. What is listed here is what is genuinely still open.

Listed in the order a stage is likely to hit it. `tests/unit/test_refs_library.py` checks that every
bib key named below exists.

---

## R-1. Four `DISCREPANCIES.md` items are ⏳ NOT APPLIED, and three ride with stages that have run

`DISCREPANCIES.md` items 1–9 are ✅ APPLIED. The remaining four are not, and the "rides with" clause
is what makes them a ledger entry rather than a to-do:

| item | what | rides with | status of that stage |
|---|---|---|---|
| **10** | a matched AR-vs-diffusion result in Lean exists and the library never extracted it | S16/S17 | **both have run** — the window is open now |
| **11** | §5.3 and §10 R9 — "no precedent" is too strong, in two places | S9 | **S9 is done** |
| **12** | §5.1 — the ISAB fallback is uncited and the citation already exists (`lee2019settransformer`) | S9 | **S9 is done** |
| **13** | §5.3 names "LeanPremise", which is not a bib key and not a paper in this library | — | no carrier named |

**Item 10 is the one that bites.** It is a *matched AR-vs-diffusion result in Lean* — the exact
comparison R4 is, from the literature the project already holds — and it was deferred to the stage
that would need it most. S17's arms have now both landed and `doc/r4-pilot-comparison.md` reads the
result without it. **How to settle:** extract it, and read the pilot comparison against it.

**Item 13 is the cheapest and is pure hygiene:** either "LeanPremise" is `zhu2025premise` under a
wrong name, or it is a paper nobody archived. One grep and one edit.

## R-2. Six of the ten unsourced risks are logged and never applied

`DISCREPANCIES.md` §"Unsourced risks not in §10's risk table" surfaced ten. Four became **R8–R11**
in the whitepaper. Six remain logged-only, and **two of them bear directly on how R4 is read**:

- **`C_crit` is a validation-loss crossover while R4's gate is pass@1.** Marked ✅ APPLIED for the
  supersession, with the re-derivation still riding with S9. This is now more than a citation
  question: `doc/heldout-curves.md` measured a *loss* result that points C2's way, and
  `doc/r4-pilot-comparison.md` measured a *pass@1* result that points the other way. The gap between
  the two objectives is no longer hypothetical in this project — it has been observed once.
- **C2's repetition tolerance was fitted on natural language, not Lean.** Applied as §7.2's third
  limit. Still nothing measures the Lean-specific rate, and the project now has exactly one data
  point on it (SCMD flat at ≥85 epochs, AR turning at 8).

**How to settle:** neither is a search. Both are readings of measurements the project now owns, and
they belong in `references/train/notes/learning-curves.md`.

## R-3. Hyperparameter *search methodology* is absent from all 256 notes — **ANSWERED 2026-08-09**

> **ANSWERED — Tier G.7 landed, 13 entries.** `bergstra2012randomsearch` (grid vs random, and the
> low-effective-dimensionality mechanism), `li2018hyperband` / `jamieson2016successivehalving` /
> `li2020asha` (multi-fidelity, actionable here only since `heldout.py` gave the project a cheap
> early signal on 2026-08-08), `falkner2018bohb`, `snoek2012practicalbo`, `turner2021bbo` (the
> counter-evidence row), `jaderberg2017pbt`, `swersky2014freezethaw`, `dodge2019showyourwork` and
> `bouthillier2021accounting` (both of which bind R4's one-seed-per-arm reporting directly),
> `smith2017lrrange` (the one search runnable in minutes) and `akiba2019optuna`. Every arXiv id was
> fetch-verified against its real title before its bib entry was written, and all 12 archivable
> notes pass `test_refs_quotes.py`. `plan/P10-tuning/grounding.md` now cites the lane.
>
> **The tier holds a contradiction on purpose and does not resolve it** — Bergstra says random beats
> grid, `turner2021bbo`'s title says model-based beats random. Both are archived; P10 declares no
> threshold, so nothing here can settle a bound.

Grepped across `references/notes/*.md` for random search, Bayesian optimisation, Hyperband,
successive halving, BOHB, Optuna, ASHA, population-based training, grid search, multi-fidelity, LR
range test and tuning budget: **zero hits.**

What the library has instead is the two adjacent surfaces — *transfer instead of search*
(`yang2022mutransfer`, whose Table 1 says regularisation HPs are **not** μTransferable;
`lingle2024mutransfer`, `li2025steplaw`, `everett2024exponents`, `hu2024minicpm`) and
*tuning-protocol validity* (`choi2019comparisons` — "the ranking flips when only the search space
changes"; `wen2025optimizers` Table 4).

**Why it was open rather than merely missing.** `tools/sweep.py`'s `BATCHES` are one-axis-at-a-time
coordinate sweeps, which is the design `bergstra2012randomsearch` exists to indict, and nothing in
the library could have said so.

*(When this row was written that paper had to be named in prose, because
`test_the_coverage_matrix_and_the_prose_files_name_only_keys_that_exist` refuses a forward reference
to a key that does not exist — the guard working, not an obstacle. It is a real key now.)*

## R-4. `p_tac = 0.5` has no support anywhere, and the only granularity measurement runs the other way

`references/INDEX.md`'s coverage matrix, §6 masking granularity, states it flatly: the one entry in
the lane is `chao2025mdmprime`, and it measures **sub-token** masking (OWT PPL 21.52 → 15.36, past
matched AR at 17.54) — the opposite direction from coarser-than-token tactic masking.

The value ships at **0.0** in every config for an unrelated reason (`collate` emits no `spans`,
GAP-M5-007), so nothing has ever run at the specified 0.5. **This is an open question with no
external answer and no internal measurement** — the rarest combination in this library, and the
reason it gets a row rather than a footnote.

## R-5. Three "SCMD's own value is dominated" rows have never been contested by a measurement

Each is a coverage-matrix row where the library says the shipped choice is on the losing side, and
where this corpus has never checked:

| shipped | what the library says | bib |
|---|---|---|
| peak LR 3e-4 (spec 6e-4) | the level is **2–10× low**; `wen2025optimizers` names "AdamW w/ lr 6e-4" — SCMD's exact spec LR — as its *under-tuned baseline* | `li2025steplaw`, `wen2025optimizers` |
| cosine → 3e-5 | the dominated "10×" rung of Linear-D2Z > Cosine-D2Z > WSD > cosine-10× > InvSqrt > Constant, margin *growing* as batch size falls | `bergsma2025d2z` |
| dropout 0.0 (spec: 0.1 decoder) | dropout is −0.9 with plentiful data and **+1.2 under repetition**, optimum 0.2–0.3, measured on a T5 encoder-decoder under MLM at 2⁸ epochs — SCMD's regime almost exactly. **The knob now exists** (2026-08-09, default 0.0, bitwise-inert); it has still never been run at another value, and `MATCHED_FIELDS` forbids varying it per arm | `xue2023repeat`, `xu2026dataconstrained` |

**These are not the same kind of open as R-3.** The literature is present and clear; what is missing
is any measurement on this corpus, and until 2026-08-08 there was no tier to take one on. **How to
settle:** `plan/P14-tuning/`. Note the standing trap the same matrix records — `yang2022mutransfer`
Table 1 means whatever the pilot settles about *regularisation* cannot be carried to the main run.

## R-6. The `NO_PDF` rows are outside `test_refs_quotes.py` and always will be

Six keys have no archivable PDF (`robertson2009bm25`, `meng2009relevance`, `clune2024duper`,
`carneiro2019leantt`, `huang2020tfixup`, `wang2021posbert`). Their quotes were checked once by hand
and are re-checked by nothing — the standing cost the comment block above
`test_refs_library.py`'s `NO_PDF` frozenset spells out.

**Not a defect and not fixable by effort**: `huang2020tfixup` is PMLR-only, and every OpenReview
endpoint for `wang2021posbert` answers HTTP 403 (its note carries the Wayback command). Open because
the count should stay small and deliberate, and because each addition is a decision rather than an
oversight. **The rule:** a `NO_PDF` addition states its reason in the tier preamble that introduces
it.

## R-7. `MIN_KEYS` lags the library by 8 — **ANSWERED 2026-08-09**

> **ANSWERED — it was drift, and it is closed.** `MIN_KEYS` went 248 → **269**, the true bib count,
> in the Tier G.7 commit. The bump is deliberately larger than the tier (13) because it also absorbs
> the 8-key slack: 8 keys could have been deleted with nothing going red, which is not what an
> anti-vacuity guard is for. The comment above the constant now records both halves separately, as
> this row asked.

`test_refs_library.py` floors the key count at **248** against a library of **256**. The floor is an
anti-vacuity guard, so lagging is safe in the direction that matters — but 8 keys of slack means 8
keys could be deleted with nothing going red, which is not what the guard was for.

The comment history does not record whether the gap is intentional headroom or three tier-additions
that never bumped it. **How to settle:** one commit raising it to the true count, with a sentence
saying which it was. Cheap, and it should ride with the next tier addition rather than alone.

## R-9. `pdftotext` cannot read the maths in 44 of the 250 archived PDFs, and the quote test does not try

**Measured 2026-08-09**, over every archived PDF: **44 of 250 recover ZERO Greek characters** from
their text layer despite carrying 23k–191k characters of text — an ML paper with no α, β, λ or σ in
it does not exist, so that is a damage signature rather than a property of the papers. A further 54
recover fewer than ten. `pdffonts` names the mechanism: the affected files embed a maths font with a
**Builtin** encoding (Chinchilla's is `XCharterMathMI`), whose glyph names carry no usable mapping to
Unicode.

**The clearest single instance is in this project's own most-warned-about number.**
`references/pdf/2507.15857.pdf`'s text layer renders `C_crit`'s fit as

```
Ccrit (U ) = 2.12 × 101.956 · U 2.174 .
```

— the superscript **flattened**, `10` and `1.956` concatenated. `CLAUDE.md`'s citation-hygiene
section warns that "a web-retrieved summary misreported the fit as `2.12×10^15`", making a correct
constant look 13 orders of magnitude wrong. **That is this exact ambiguity**: a reader handed
`2.12 × 101.956` has to guess where the exponent starts. The warning is right and its recommended
remedy — read the archived PDF — reproduces the ambiguity when the reader is `pdftotext`.

**The quote test is NOT compromised by this, and the reason is worth stating precisely.**
`test_refs_quotes.py`'s `NON_PROSE` splits a quote on any character outside
`[A-Za-z0-9 ,.;:'"()%-]`, so `^`, `×`, `·`, `−` and `∝` are split points, and `MIN_FRAGMENT = 24`
then drops the sub-fragments. **A formula is therefore never checked at all** — there are no false
verifications, which is the safety property that matters. Confirmed by measurement: of 2,191 checked
fragments, **zero** contain superscript structure.

**What IS wrong is a sentence.** `CLAUDE.md` and `DISCREPANCIES.md` both state that *"every
load-bearing number — 43.0%, R_D\* 513/32, 6M/303M/13B, `C_crit ≈ 192·U^2.174` — is confirmed
verbatim against the archived PDF."* Of those four, only **43.0%** sits inside a fragment the test
checks. `2.174` and `1.956` appear in the note and in no checked fragment; `R_D* 513` is a
*derivation* (`prabhudesai2025diffusion.md:14` shows the arithmetic from quoted inputs) rather than a
quote. The numbers may well all be right — a human read them — but "confirmed verbatim" names a
mechanical guarantee that exists for one of the four. Corrected in place.

**There is a solution and it is not a search.** `~/LeanAI/math-landscape/pdf_latex.py` already solved
this for an adjacent corpus and its findings transfer wholesale:

- every text-layer reader inherits the corruption identically — **`marker` without `--force_ocr`
  reproduces it verbatim**, and `-layout`/`-raw`/`-nodiag` are byte-identical to each other;
- the only repair is to ignore the text layer and read the **rendered pixels**;
- `olmocr` (a ~7B VLM, ~14.8 GB VRAM) measured **12/12 ground-truth formulas against pdftotext's
  1/12**, and `--probe` reports it **READY on `hyperlolipop`** today;
- transcription is cached on `(file content hash, span, backend)`, and a missing backend returns an
  honest `available=False` rather than silently degrading — *"a degraded extraction that PRESENTS as
  a clean one is the failure mode this whole file exists to remove"*, which is this KB's doctrine
  arrived at independently.

**How to settle it.** Not by OCR-ing 250 PDFs. The scoped version is a second, opt-in fragment class
— *math* quotes, verified against a cached pixel transcription of the page they came from — so that
a formula can be quoted and checked instead of being dropped. That is a real build with a GPU
dependency, and it is the maintainer's call; see `SOLUTIONS.md`'s row.

## R-8. `references/.staging/` is 704 KB of raw agent transcripts that nothing indexes

Thirteen tracked files (`review-tierG*.md`, `tierG*-pass3.md`, `review-tierG-consolidation.md`) —
the raw output of the Tier G passes. Referenced by no INDEX, read by no test, and claimed by no note.

**Deleting them is refused by doctrine** (superseded evidence is kept beside its successor, the same
rule that keeps `-CONTAMINATED` draws in the GPU fixture). **Re-verifying them is pointless**: they
are *inputs* to passes whose *outputs* `test_refs_quotes.py` already checks against the PDFs.

**How to settle:** a `README.md` in that directory naming each transcript, the pass that produced it
and the notes that came out of it, plus one test asserting the two sets match. ~2 h, lowest priority
in this file, and listed only because "nobody knows what these are" is exactly the state an OPEN.md
is for.

---

## What is NOT open, and where the answers live

Do not re-search these. `references/SOLUTIONS.md` carries the full table with what was looked for and
what came back; these are the headlines:

- **Parallel pointer emission under a `1/t` masked objective** — nothing, **searched three times**.
- **`paraphrase`-as-gold under an equivalence certificate**, and the shortcut it can leak — nothing;
  the three nearest hits are the wrong object in three different ways.
- **Premises-as-hypothesis-binders as a task format** — nothing.
- **A universe-sound premise-binding substrate in any ITP-ML system** — nothing.
- **`Environment.addDecl` throughput for many small declarations** — nothing quantitative.
- **Four of the project's open problems** have no external solution because the work is already
  in-repo; `SOLUTIONS.md` names the `file:line` for each.

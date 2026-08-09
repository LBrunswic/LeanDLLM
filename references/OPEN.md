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

## R-3. Hyperparameter *search methodology* is absent from all 256 notes — **being filled as Tier G.7**

Grepped across `references/notes/*.md` for random search, Bayesian optimisation, Hyperband,
successive halving, BOHB, Optuna, ASHA, population-based training, grid search, multi-fidelity, LR
range test and tuning budget: **zero hits.**

What the library has instead is the two adjacent surfaces — *transfer instead of search*
(`yang2022mutransfer`, whose Table 1 says regularisation HPs are **not** μTransferable;
`lingle2024mutransfer`, `li2025steplaw`, `everett2024exponents`, `hu2024minicpm`) and
*tuning-protocol validity* (`choi2019comparisons` — "the ranking flips when only the search space
changes"; `wen2025optimizers` Table 4).

**Why it is open rather than merely missing.** `tools/sweep.py`'s `BATCHES` are one-axis-at-a-time
coordinate sweeps, which is the design Bergstra & Bengio's random-search result (JMLR 13, 2012)
exists to indict, and nothing in the library could have said so. **Being settled by Tier G.7**; this
row closes when that tier lands and `plan/P10-tuning/grounding.md` cites it.

*(The paper is named in prose rather than as a bib key on purpose: the key does not exist yet, and
`test_the_coverage_matrix_and_the_prose_files_name_only_keys_that_exist` refuses a forward
reference — which is the guard working, not an obstacle. It becomes a key when G.7 lands.)*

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
| no dropout | dropout is −0.9 with plentiful data and **+1.2 under repetition**, optimum 0.2–0.3, measured on a T5 encoder-decoder under MLM at 2⁸ epochs — SCMD's regime almost exactly | `xue2023repeat` |

**These are not the same kind of open as R-3.** The literature is present and clear; what is missing
is any measurement on this corpus, and until 2026-08-08 there was no tier to take one on. **How to
settle:** `plan/P10-tuning/`. Note the standing trap the same matrix records — `yang2022mutransfer`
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

## R-7. `MIN_KEYS` lags the library by 8, and nothing says whether that is slack or drift

`test_refs_library.py` floors the key count at **248** against a library of **256**. The floor is an
anti-vacuity guard, so lagging is safe in the direction that matters — but 8 keys of slack means 8
keys could be deleted with nothing going red, which is not what the guard was for.

The comment history does not record whether the gap is intentional headroom or three tier-additions
that never bumped it. **How to settle:** one commit raising it to the true count, with a sentence
saying which it was. Cheap, and it should ride with the next tier addition rather than alone.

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

# Board — 2026-10-07 · two questions, both blocking today's pilot launch

<!-- Written by /board-secretary. Both questions are §E of doc/v5e-S43f-amendment-2026-10-07.md,
     which asks for a signature. Nothing here is a conclusion; the recommendation is a
     recommendation. Every figure names the artifact it was reduced from. -->

## BD-019 — Adopt `locals_dense` before the `[S43f]` signature, or with the dynamic-vocabulary redesign after the pilot?

**The ask.** Do we (a) **launch today** on the view as it stands and fold `locals_dense` into the
dynamic-vocabulary rebuild after the pilot, or (b) **adopt `locals_dense` now**, spending about a day
re-emitting everything downstream of it before any arm starts?

**Where this came from.** The six-arm v5e pilot is staged and waiting on your signature: queue files
committed, six cards idle, node1's card at 0%. On 2026-10-06 you stated the principle that *"a
skipped index may mean an idle token downstream"*. `locals_dense` is the piece of that principle
that lives in the corpus builder, and it was built yesterday morning. The design document that
derives from your intent asks the builder for exactly this pass — so adopting it is starting the
redesign, not tidying up before the pilot. The amendment flags it as the one thing that must be
decided before the signature, because adopting it changes the identity of the corpus the pilot would
train on.

**Terminology.**
- `[S43f]` — the pre-registered block that authorises the pilot: its arms, seeds, decision rule and
  stop condition, signed before anything runs so the result cannot be read after the fact.
- **the pilot** — six training runs (three variants × two seeds), ~2.0 days each on an RTX 5080,
  spread over six cards; ~12 card-days in total.
- **view** — the training-ready encoding of the corpus: the rows, their tokens and their labels.
  Identified by a hash (`view_id`) so a run records exactly which data it read.
- **index token** — a token that stands for a named thing (a local variable, a hypothesis) by
  position rather than by spelling, since the project does not serve real names to the model.
- **local** — a variable or hypothesis bound inside a statement or proof, written `x₀, x₁, …` and
  `h₀, h₁, …` after renaming.
- **dense** — the indices a text actually shows are `0, 1, 2, …` with no gap. The corpus builder
  numbers binders in *binding* order, counting binders the printer hides, so a served text can show
  `x₀ x₁ x₂ x₄` — `x₃` went to a binder nobody ever sees.
- `locals_dense` — a pass in the corpus builder that renumbers each served text so its indices are
  dense. Pure text; it changes no Lean and no proof.
- `local_overflow` — the refusal a row gets when it needs a 65th local of one kind, because the
  vocabulary has exactly 64 rows per family.
- **dynamic vocabulary (D1–D7)** — the redesign derived from your 2026-10-06 intent: every token
  that denotes something draws from one dense range, allocated per example, replacing today's fixed
  `x₀…x₆₃` / `h₀…h₆₃` rows entirely. Slide BD-020.
- **re-emit** — rebuild the downstream artifacts: the corpus text layer, then the view, then the
  stage report that certifies it, then the evaluation population drawn from it.
- `[S43e]` — the stage report that certifies the view: 39 measured rows, all currently passing. It is
  bound to the view's hash, so a new view means re-running it.
- `tools/compact_release.py` — the tool that applies `locals_dense` to an existing corpus release
  without rebuilding it, and reports what would change. It is how the figures below were measured.
- `fold_binders` — a pass on this project's side, added under your 2026-10-05 ruling, that renumbers
  any binder past the 64-row cap into a free index in its own scope. It is why no row is refused for
  overflow today.

**Example.** On the corpus release the pilot reads (`release-b5`, `database_id 0b031c70…`), measured
by `tools/compact_release.py` on node1: **5,324 of 186,012** servable rows and **12,713 of 268,397**
renders are not dense — 2.9% and 4.7%. One real case, row `c=205` (`AList.casesOn`): a recursor's
hidden arrow binder takes `x₃`, so the text the model would read shows `x₀ x₁ x₂ x₄`, and the
embedding row for `x₃` sits idle in that example. Running the pass takes both counts to **0** and
removes 7,258 idle `x` indices and 1,075 idle `h` indices across rows. It changes **no** verdict:
the print-mode oracle re-ran all 5,325 changed rows (10,650 requests, 705 s) and every one keeps the
status it had. The cost is that `database_id` moves `0b031c70… → d9f4c927…`, and every artifact
bound to that id must be re-emitted.

**Options.**

| | what it does | cost | what it buys | what it loses | reversible? |
|---|---|---|---|---|---|
| **(a) after the pilot** | Launch today on view `545a1e67…`. `locals_dense` lands with D1–D7, in one rebuild. | none now | the pilot starts today; one re-emit serves both changes instead of two | the pilot trains with gaps on ~2.9–4.7% of rows, so its index distribution is slightly dirtier than the design intends | yes — the redesign re-emits everything anyway |
| **(b) now** | Re-emit the release text layer, the view (1 h 40 min), the `[S43e]` stage report, and re-draw the evaluation population; then re-sign. | ~1 day of node1, six cards idle through it, and a second signature cycle | a clean index distribution for the pilot, and the corpus-builder half of the redesign already in place | a day of six-card idleness; voids the population draw and view id already committed into `[S43f]` | yes, but the day is spent |

**Recommendation.** **(a)**, because the thing `locals_dense` tidies is the fixed `x₀…x₆₃` / `h₀…h₆₃`
vocabulary that D1 deletes outright, so paying a re-emit now buys a cleaner version of a scheme
already slated for replacement — and the gaps cost the pilot **no rows**: `local_overflow` is
already **0** on this view (it was 18), because a LeanDLLM-side pass, `fold_binders`, renumbers
binders past the cap per scope under your 2026-10-05 ruling. The one finding that would change this:
evidence that index gaps measurably hurt what the pilot is for — pointer learning. The nearest
measurement points the other way (RV-03: real index-token shares 0.176 / 0.142 / 0.171 against an
assumed 0.25, and re-solving the calibration at the real shares leaves every arm on the same
targets), but **nobody has measured gap-rate against pointer accuracy directly.**

**Not claimed.** This slide does not establish that the gaps are harmless to the pilot — only that
they cost it no rows and that the one adjacent measurement is insensitive. The ~1 day cost of (b) is
**derived**: it sums measured stage times (view 1 h 40 min; the reader's full verify 695 s; the
`[S43e]` oracle 32 min) plus an un-measured release text re-emit and a re-draw, and nobody has run
the sequence end to end. The 2.9% / 4.7% are measured on `release-b5` as a whole, **not** on the
178,717 rows this view actually serves; the served fraction is unmeasured and could differ. Whether
cst2k would need re-fitting rather than only re-encoding is **not settled** — the amendment says
"encode", and the 2026-10-05 rulings moved no `tokenizer_id`, but a text change has not been tested
against the fit.

---

## BD-020 — Does the dynamic-vocabulary redesign land after the pilot, as proposed?

**The ask.** Do we (a) **run the pilot first** on today's fixed vocabulary and build D1–D7
afterwards, or (b) **build D1–D7 first**, re-opening the model and delaying the pilot past this week?

**Where this came from.** Your 2026-10-06 intent — every token takes a dynamic spot, a skipped index
is an idle token, proof constants join the vocabulary as they are introduced — was turned into seven
design choices and six checkable properties yesterday. Four of those properties now have certified
checkers. The design explicitly hands LeanDLLM the part that touches the model: "D1–D7 in the
assembler, tokenizer and model". That is a different model from the one `[S43f]` was signed for, so
it cannot be slipped in; the amendment proposes it for after the pilot and asks you to confirm.

**Terminology.**
- **D1** — one dense id range per example for everything that denotes something: a constant, a
  premise slot, a local, a hypothesis. Replaces the current split between read-only position handles
  and slot pointers, and removes the fixed `x` / `h` vocabulary rows.
- **D3 — declared before use** — the first appearance of an id *is* its declaration, so the model
  learns to introduce a constant and then refer to it. Today a proof has no declaration event: a
  binding occurrence and a use are the same token.
- **η handle** — today's read-only position token for a named constant, drawn at random from 512 per
  example, which is why most of those rows are idle in any given example.
- **assembler / tokenizer / model** — the three layers a change like this touches: what builds an
  example, what turns it into tokens, and the network geometry those tokens index.
- **GAP-M2-044** — the recorded defect where a constant that is named but never shown still gets a
  handle that anchors to nothing: 19 of 102 compliance rows.
- `[S43f]` — the pre-registered block authorising the pilot (see slide BD-019). Its own text says a
  change to the model or the objective re-opens it, which is why this cannot be slipped in.

**Example.** The concrete thing D1–D7 fixes, and the pilot will have: in view `545a1e67…` each
premise slot restarts its locals at `x₀`, so the same vocabulary row stands for a different binder
in every slot of the same example — and the η handles are a random sparse draw from 512, so most of
those rows are idle in any example. D4 ("one entity per id") forbids exactly that reuse. The pilot
would train for ~12 card-days on the scheme D4 refuses.

**Options.**

| | what it does | cost | what it buys | what it loses | reversible? |
|---|---|---|---|---|---|
| **(a) after the pilot** | Pilot runs on the static vocabulary; D1–D7 built against its results. | none now | a measured baseline, on a signed block, this week; the redesign gets a comparison point | ~12 card-days spent on a scheme that will be replaced | yes |
| **(b) before the pilot** | Build D1–D7 in the assembler, tokenizer and model; re-pre-register `[S43f]`. | the pilot slips past this week; geometry, tokenizer and `[S43f]` all re-open | the pilot measures the design you actually want | no baseline for some weeks; a larger unmeasured change goes straight to a 12-card-day spend | yes, but the calendar is spent |

**Recommendation.** **(a)**, as the amendment proposes — a 12-card-day spend on a scheme with a known
successor is still the cheapest way to get a baseline the successor can be read against, and (b)
sends an unmeasured redesign straight into that spend with nothing to compare it to. The one finding
that would change it: if D1–D7 turns out to be small in the assembler and model — days, not weeks —
then the ordering argument weakens, and nobody has scoped that work.

**Not claimed.** This slide does not establish how long D1–D7 takes to build; **nobody has scoped
it**, and the "past this week" in (b) is an assumption, not an estimate. It does not establish that
the pilot's results transfer to the redesigned vocabulary — they may not, which is the real cost of
(a) and it is unquantified. The claim that four properties have certified checkers is read from the
design document's own status line, not independently verified here.

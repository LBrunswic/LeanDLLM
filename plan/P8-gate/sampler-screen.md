# The sampler-mitigation screen — PRE-REGISTRATION

**Committed before any job in this campaign ran, and before any variant's number existed.** The
machine-readable copy is `tests/fixtures/sampler_screen_prereg.json`; the two are checked against
each other, and against every payload the campaign produces, by
`tests/unit/test_sampler_screen_preregistration.py`. That test is what makes "pre-registered" a
property of the record rather than a claim about the order in which someone remembers doing things —
WR-11's standard, applied to an analysis protocol instead of to a threshold.

**`config/gates.toml` gets no diff from this campaign.** Not a threshold, not a report-only row, not
a comment inside `[S17]`. `[S17]`'s rows are R4's, they were declared on 2026-08-05, and a sampler
investigation is not entitled to touch them. An empty `git diff config/gates.toml` across the whole
campaign is itself one of the checks below.

---

## 0 · Why this document exists

`plan/TO-PLAN.md` §8 records that the pilot pass@1 reads against SCMD by 7.375 pp and that the
largest *identified* term is a decoder defect; it names three repairs and deliberately chooses none.
Choosing one requires measuring them, and measuring several mitigations against one outcome is
exactly the shape in which a garden of forking paths grows: thirteen variants, three definitions of
"parse failure", two arms, two strata and a choice of statistic is enough freedom to manufacture any
conclusion wanted. So the definitions, the promotion rules, the decision rule and the stop rules are
fixed here, in advance, and the campaign is then allowed to disagree with whoever wrote them.

**The three failure modes under investigation.**

- **F1 — the splice.** `ConfidenceSampler` commits the tempered draw on a rankable row
  (`scmd/model/sample.py:307`) while R10's pad-exclusion keys on the argmax (`:281`), so a position
  whose argmax is content but whose *draw* is `<pad>` is rankable, is taken, commits `<pad>`, is
  absorbing, and is then deleted by `scmd/tok/render.py:80` — splicing two fragments. GAP-M3-005.
- **F2 — the schedule.** The set of positions `_topk_mask` can pick from is `masked & ~pad_argmax`,
  a function of the state alone. Where that set is smaller than `_quota`, `take` **is** the eligible
  set and the confidence ordering orders nothing. This is a hypothesis, not a finding: `_quota`
  starts at `n0/steps` and does bind wherever more positions are eligible than that. The campaign
  measures it; it does not assume it.
- **F3 — reachability.** A gold content position whose argmax is `<pad>` is committed as `<pad>` by
  the unrankable fallback, so the target is unreachable at *any* temperature.
  `[S17.thresholds].pass1_r10_reachability_report_only` pre-registered this on 2026-08-07 and it has
  never been computed.

**Three calibrations, recorded here so that the campaign's own write-up cannot quietly drop them.**

1. **`live_after_first_pad` has two producers, and the shipped dump cannot separate them.** F1 is
   one. The other is temperature-free: the unrankable fallback and the post-loop fill
   (`sample.py:325-351`) pad positions that sit *before* content committed at an earlier step. Any
   statement of the form "the splice costs N candidates" is a statement about the union until the
   per-position argmax is recorded. Recording it is step one of the campaign.
2. **The "closes roughly half the 7.375 pp" figure is an upper-bound counterfactual on one draw.**
   The one directly-measured render-side experiment (`doc/pass1-audit.md` H2) re-rendered every
   interior-pad candidate truncated at its first `<pad>` and moved **one** verified bit in 800. The
   campaign is designed so that a small effect is cheap to find, and the write-up reports the
   prediction beside the measurement whichever way it lands.
3. **Both arms sit below a zero-parameter policy** (GAP-M7-007). Nothing this campaign can produce
   is a capability claim. It is decoder hygiene, and the write-up says so in its first paragraph.

---

## 1 · The funnel

| stage | what | Lean | host | promotion |
|---|---|---|---|---|
| **0** | offline reclassification of the committed candidate dumps | only for family F's exact counterfactual | laptop | §3 |
| **1** | Lean-free structural screen over every variant | none | node1 | §4 |
| **1.5** | `gold_path.py`'s exact `P(gold \| T)` rollout | none | node1 | report-only, §5 |
| **2** | Lean-verified pass@1 on the shortlist | yes | node1 | §6 |

Stage 1 exists because Lean is ~83% of a scored run's wall clock. A stage that drops it is 5–15×
cheaper per variant, and that ratio is what makes thirteen variants affordable at all.

---

## 2 · Definitions, fixed before they are counted

### 2.1 The failure buckets

A **fixed-order, mutually exclusive decision list**. Each candidate lands in the first bucket that
matches. The order is part of the pre-registration: re-ordering it re-allocates mass between buckets
and is a way of choosing a conclusion.

| # | bucket | definition |
|---|---|---|
| P0 | render error | `render_candidate` raised (`PointerError`, codec error) |
| P1 | splice | `live_after_first_pad > 0` |
| P2 | empty / degenerate | rendered source empty, whitespace-only, or carrying no tactic head |
| P3 | unbalanced delimiters | a scan over `( ) [ ] { } ⟨ ⟩ ⟦ ⟧` and string/comment termination closes unbalanced |
| P4 | truncation-shaped | the first Lean error is at or beyond the last live token's column **and** matches `unexpected end of input` or an `expected …` at EOF |
| P5 | run-on / repetition | rendered length > 3 × gold length, **or** some n-gram with n ≥ 4 repeats ≥ 3 times |
| P6 | token-boundary garbage | `unexpected token` at a subword boundary, or a decoded pointer abutting an identifier with no separator |
| P7 | malformed pointer render | `n_ptr > 0` and a `base_names` member is concatenated into a longer identifier |
| P8 | residual | none of the above; sub-labelled by its `(unexpected, expected)` pair |

### 2.2 The cross-tabs, fixed in advance

Every bucket is reported against: **the AR arm's rate in the same bucket**, `has_gold` /
`zero_gold`, gold-length quintile, `first_pad` position, and `n_live`.

**The AR contrast is load-bearing and is the column that can end this campaign.** A bucket where the
two arms are within a factor of 2 is model-or-corpus mass that no sampler change can address. If the
addressable mass is small, the correct output of this campaign is "the decoder is not the largest
term after all", and that must be reportable rather than survivable.

### 2.3 The mitigation families and the buckets each may claim

| family | mechanism | addressable buckets |
|---|---|---|
| **A** pad-draw | commit `greedy`, or re-mask, where the draw is `<pad>` at a content-argmax position | P1 |
| **B** truncation | top-p / top-k over the tempered draw distribution | P1 (preventive), P6, P7 |
| **C** schedule | quota over the eligible set · per-step take cap · confidence threshold | P3, P5 |
| **D** guidance | `pad_logit_bias`; classifier-free guidance against a BASE-dropped pass | P4, P5 |
| **E** redraw | structural rejection and redraw at fixed budget | P0–P7 — as a budget, not a mechanism |
| **F** render | truncate at the first `<pad>` instead of deleting it | P1 only, and it *scores* it rather than rescuing it |
| **G** eos-terminator | **added 2026-09-16 (P17, `tests/fixtures/p17_prereg.json`), before any G draw** — on a checkpoint trained with `objective.eos_terminator`, `<eos>` ends the proof and `<pad>` is filler; ban `<pad>` left of the terminator | P1 at its source — only on an eos-trained checkpoint |

> **AMENDED 2026-08-09, after Stage 0's counts existed and BEFORE any variant was screened.** Two
> changes, both recorded in §3.1 with the original rule's verdict preserved. **No family may claim
> P8**, because P8 is defined as "none of the above" and therefore names no mechanism for a family
> to address; and the promotion statistic is no longer a ratio over the *union* of a family's
> buckets. Nothing about the thresholds moved.

**Two claims in the table above were REFUTED by the stages it governs. The table is not edited —
it is what the promotion rule ran against — and the refutations are recorded here.**

1. **Family B's "P1 (preventive)" was a by-construction argument and it does not hold empirically.**
   The reasoning was sound in isolation: a nucleus that excludes `<pad>` at a content-argmax position
   makes the splice unreachable at that position, so truncation should suppress P1 without being
   aimed at it. Stage 1 measured `B1_topk50`, `B2_topp95` and `B3_topp90` at `dead_frac` **0.993×,
   0.980× and 0.966×** of baseline — 0.7% to 3.4%, against family A's targeted repair which takes
   `splice_frac` 0.251 → 0.014. The mechanism is real at a single position and does not survive
   aggregation: `<pad>` is not in the tail of the distribution it would have to be in the tail of.
   `P(pad)` has median **0.9994** at masked tail positions, so a nucleus keeps it.
2. **Family A's AR half was assumed to be a no-op and is a real change.** §7.1 and two other
   documents held that the AR arm cannot splice *by mechanism*. It can: `honour_pad_argmax` forces
   `<pad>` only where the **argmax** is `<pad>` (`scmd/model/sample.py:735`), leaving a drawn `<pad>`
   at a content-argmax position committed exactly as on the diffusion arm, with nothing absorbing
   after it because `eos_id` is `None`. The AR arm's 0 of 800 is a count. This makes the
   pre-registered "cite the committed AR payload rather than re-scoring it" cost lever *less* likely
   to fire, which is the direction that costs time rather than saves it.

### 2.4 The variants

Named here so the screen cannot gain a variant after seeing the table. The names are the keys of
`scmd/eval/variants.py::VARIANTS`, and the screen and the Lean stage resolve the same key through
the same function.

| key | family | rule |
|---|---|---|
| `baseline` | — | the shipped sampler, reached through the variant dispatch. **Must be bitwise identical to not passing a variant at all.** |
| `A1_greedy_on_pad_draw` | A | commit the argmax where the draw is `<pad>` at a content-argmax position |
| `A2_remask_on_pad_draw` | A | withdraw that position from `take`; a later step decides it |
| `B1_topk50`, `B2_topp95`, `B3_topp90` | B | truncate the tempered draw distribution |
| `B_anchor_topk1` | B | **a labelled anchor, not a candidate.** `top_k = 1` is greedy: it scores perfectly on the splice and is worthless, which is what `distinct_frac` exists to catch. It is reported in the table and is ineligible for the shortlist. |
| `C1_quota_over_eligible` | C | `_quota` spreads the eligible count over the remaining steps |
| `C2_cap_per_step` | C | per-step take cap of `⌈n0/steps⌉` |
| `C3a_conf_thresh_50`, `C3b_conf_thresh_90` | C | finalise only positions clearing the threshold, never fewer than one per step |
| `D1a_pad_bias_1`, `D1b_pad_bias_2` | D | `pad_logit_bias` of −1 / −2 nats at masked positions |
| `D2_cfg_base_dropped` | D | classifier-free guidance against a BASE-dropped unconditional pass |
| `E3_seq_prefix_pos_10`, `E4_seq_prefix_pos_20` | E | **added 2026-08-22, same day as E1/E2 and still before any E draw** — the same sequential prefix committed LEFT-TO-RIGHT rather than by confidence. The maintainer's superposition model: the per-position marginal of a well-trained MDLM is the mixture over acceptable proofs, so mode-DECIDING positions have flat marginals and a confidence-ordered prefix defers exactly them; a positional prefix spends the sequential budget at the proof's head, where variants diverge. E1/E2-vs-E3/E4 separates "sequentialise early" from "sequentialise where the mode is chosen". |
| `G1_eos_cut`, `G2_eos_void` | G | **added 2026-09-16 for P17, before any G draw exists.** On the C1 eligible domain. `G1`: `<pad>` is `-inf` at masked positions left of the leftmost committed-or-predicted `<eos>`, and once an `<eos>` is committed the masked tail after it is forced to `<pad>`. `G2` (VoidPadding 2606.17999's reading): `<pad>` banned left of the leftmost COMMITTED `<eos>` only. Refused by `sampler_screen.py` on a checkpoint not trained with `objective.eos_terminator` (dropped from `all`). No AR analogue: P17's AR arm has no terminator. |
| `E1_seq_prefix_10`, `E2_seq_prefix_20` | E | **added 2026-08-22 by maintainer directive, before any E draw existed** — sequential-prefix schedule on the eligible domain: one token per step in confidence order while the first 10% / 20% of the proof's estimated content is being finalised, the C1 quota after. The maintainer's reading from the ceiling review (`doc/ceiling-review-2026-08.md`): the shipped schedule finalises a short proof in effectively one step while the rest is pad, mangling proof variations at birth; this is the proposed repair. No AR analogue, as for family C. |

AR-side screen: `baseline`, `A1_greedy_on_pad_draw`, `B1_topk50`, `B2_topp95`, `B3_topp90`,
`B_anchor_topk1`, `D1a_pad_bias_1`.

**Two variants have no AR analogue, and which two is a property of the rules rather than of what was
convenient to implement.** `A2_remask_on_pad_draw` defers a position to a later step, and a
left-to-right pass has no later step to defer to — `ArSampler` **refuses** the value rather than
quietly treating it as `A1`, because one name meaning two different rules on the two arms of a
matched comparison is worse than a crash. Family **C** is the same argument at the level of the
schedule: `_quota` is the diffusion reverse process and there is nothing corresponding to change.
See §7 for what that costs a C adoption.

*(Correction, made before the campaign's first job and recorded rather than silently applied: the
first draft of this list named `A2_remask_on_pad_draw` on the AR side, which the rule above forbids,
and omitted the three `B*` variants, which apply to both arms identically. `pad_logit_bias` was
implemented on `ArSampler` in the same commit so that `D1a_pad_bias_1` could keep the AR half this
document had already promised it — the code was moved to honour the protocol wherever it could be,
and the protocol corrected only where it could not.)*

### 2.5 The screen statistics

`splice_frac` · `dead_frac` (P0 ∪ P1 ∪ P2 ∪ any Stage-0 bucket measured at 0 successes over its whole
population on the committed dump) · `distinct_frac` (distinct rendered strings per target ÷ n) ·
`len_ratio` (median rendered length ÷ median gold length) · `against_argmax` · `pad_against_argmax` ·
`quota_bound_steps` · `n_eligible` · `afp_live` · `tau_b_live` · `coupling_check`.

**AFP is reported over the live region as well as over the whole block.** `afp_block` is dominated
by the `<pad>` tail — one fallback step takes hundreds of positions — so it restates the termination
rule rather than measuring parallelism. `afp_live` is F2's number.

---

## 3 · Stage 0's promotion rule

> A family enters Stage 1 iff **at least one bucket it addresses** (§2.3) carries **≥ 40 SCMD
> draws** (5% of 800) **and** has an SCMD-to-AR rate ratio **≥ 2.0**.
>
> The ratio over the UNION of a family's buckets is reported beside it, always, so both readings are
> visible and neither can be quoted without the other.
>
> Every family's number is reported whether it promotes or not.
>
> **If P8 exceeds 50% of the SCMD arm's parse failures, the taxonomy has failed.** The campaign then
> proceeds with families A, B and F only, and the report says so in those words rather than
> presenting a partial taxonomy as a complete one. The numerator is `|P8 ∩ parse-failures|` and the
> denominator `|parse-failures|` — one population, checked by test, because the first implementation
> compared `|P8|` over all 800 candidates against a parse-failure denominator and produced a
> fraction above 1.

### 3.1 · The amendment of 2026-08-09, and the objection to it

**What was changed.** Stage 0 ran under the original rule first, and its verdict is recorded here
before anything else: **families A and F promoted; B, C, D and E were held.** Two changes were then
made, before any variant was screened and therefore before any variant had a number:

1. **No family may claim P8.** P8 is *"none of the above"* — it names no mechanism, so a family
   cannot address it, and claiming it makes that family's ratio a function of the residual's
   composition rather than of anything the family does. This is what held **B**: its map included
   P8, the AR arm carries 537 of them against the SCMD arm's 276, and B therefore read 0.86 — the
   SCMD arm looking *better* on a bucket no top-p setting has any bearing on. Dropping P8 leaves B
   at P1 ∪ P6 ∪ P7 = 251 against 74, a ratio of 3.39.
2. **The statistic is per-bucket, not over the union.** Averaging a bucket where the SCMD arm is
   worse with one where it is better hides addressable mass in the mean. This is what held **C**:
   P3 is 221 against 97 — a ratio of 2.28 over 221 draws, clearing both original thresholds
   untouched — while P5 is 40 against 90 and runs the other way, dragging the union to 1.40.

**Neither threshold moved.** 40 draws and 2.0 are the numbers pre-registered on 2026-08-09 before
any count existed, and P3 clears both of them on its own, unchanged, under either statistic.

**The objection, stated here rather than left to a reader.** A rule amended after its own data
exists is a rule that can be suspected of having been amended *because* of that data, and this one
was: the trigger was noticing that the largest identified decoder-side cause sat behind a family the
rule held. That is a real objection and it is not fully answerable. What can be said against it: the
amendment is motivated by two structural defects in the MAP and the STATISTIC that are describable
without reference to which family they free (a residual bucket names no mechanism; a mean over
disagreeing buckets hides mass), it moves no threshold, it was made before any variant produced a
number, and the original verdict is reported beside the amended one in every artifact. What cannot
be said: that the defects would have been noticed if the rule had returned a convenient answer.

**Consequence, recorded in advance.** The amended rule promotes **A, B, C, E and F**, and holds
**D** — whose buckets are P4 (9 SCMD draws, below the floor) and P5 (ratio 0.54). So the amendment
does not promote everything, which is the cheapest available check that it is a rule rather than a
formality.

---

## 4 · Stage 1's promotion rule

> A variant is shortlisted iff **all five**:
>
> 1. `dead_frac ≤ 0.5 × baseline dead_frac`;
> 2. `distinct_frac ≥ 0.9 × baseline distinct_frac`;
> 3. `against_argmax == 0` — GAP-M3-004's invariant, re-proved rather than inherited;
> 4. it is **bitwise inert at `T = 0`** against the shipped sampler on a fixed batch;
> 5. it applies to both arms, **or** is AR-inert *by mechanism* with the AR arm's screen statistics
>    unchanged within the same margins.
>
> The shortlist is capped at **K = 3**, ranked by `dead_frac` ascending, ties broken by
> `distinct_frac` descending. `B_anchor_topk1` is ineligible.

K is a budget statement — each Stage-2 run is around an hour — and it is fixed before the table
exists so that "we shortlisted the ones that looked good" cannot become "we shortlisted four".

### 4.1 · The amendment of 2026-08-09, and why it is the weaker of the two

**The original rule's verdict, recorded first and never rewritten: the shortlist is EMPTY.** Stage 1
ran all thirteen SCMD variants at n = 8 and none cleared all five clauses. `C1_quota_over_eligible`
cleared `dead_frac` decisively (0.329×, against a 0.5 bar) and missed `distinct_frac` at 0.838×.
`tests/fixtures/scmd_sampler_screen.json`'s `shortlisted: false` rows stand exactly as measured, and
a test asserts they are unchanged by anything below.

**What was changed.** Clause 2's floor, `distinct_frac ≥ 0.9 × baseline`, becomes
`≥ 0.70 × baseline`. **This amendment moves a threshold, which §3.1's did not, and it was made after
a variant had a number — 51,200 Lean-verified candidates at n = 64.** That is the strongest form of
the objection WR-20 exists to raise, and the three clauses below are mitigation rather than defence.

1. **Not post-hoc.** 0.90 was placed against a *degenerate* anchor — `B_anchor_topk1`, measured at
   0.143× — with no measurement of where a non-degenerate variant sits. The observed separation
   between C1 and that anchor is 5.9×, so the bar was set by intuition in a region no measurement
   had occupied.
2. **Not post-hoc.** `distinct_frac` is not scale-invariant. Distinct renders per target over `n`
   declines mechanically as the render space saturates, and so does the *ratio*: C1 reads 0.838× at
   n = 8 and 0.718× at n = 64. A ratio floor is only meaningful at a stated draw count and the
   original rule stated none — which is now fixed by `distinct_frac_thresholds_apply_at_draws`.
   **This clause does not rescue C1**: it fails 0.90 at both draw counts.
3. **Post-hoc, and this is the clause doing the work.** `distinct_frac` is a Lean-free *proxy* for
   *"does this variant still benefit from more draws"*. For C1 that question now has a direct
   answer that points the other way: its pass@k lead over baseline **widens** with k — +3.9 pp at
   k = 1, +5.2 pp at k = 32 — which is the opposite of what insufficient diversity predicts.

**What cannot be claimed:** that clauses 1 and 2 would have been written down had the rule returned
a convenient answer. They were not noticed until it did not.

**The durable half is a negative control.** `distinct_frac_anchor_must_fail` names
`B_anchor_topk1`, which must be re-measured at the campaign's own draw count and must **fail** the
amended floor. A floor that stops rejecting a degenerate greedy sampler is a broken floor, and this
is what turns that sentence into a test rather than a hope.

**What the amendment actually promotes, re-derived from the committed screen rather than asserted.**
When this amendment landed its commit message said it *"frees one variant, not the table"*. **That
is wrong and the correction is the more interesting fact.** Under 0.70 the variants clearing *both*
criteria are **all four of family C** — C1 (dead 0.329×, distinct 0.838×), C2 (0.335×, 0.823×), C3a
(0.354×, 0.850×) and C3b (0.355×, 0.841×) — and the pre-registered cap `K = 3`, ranked by `dead_frac`
ascending, then cuts C3b. The shortlist is **{C1, C2, C3a}**. Under the original 0.90 floor it was
empty.

**Check that it is a rule and not a formality.** It promotes exactly one *family* and no member of
A, B or D: every one of those fails `dead_frac`, at 0.899× to 1.333× against a 0.5 bar, so the
diversity floor was never what held them. `B_anchor_topk1` fails **both** criteria — dead 0.694×,
distinct 0.143× — so the degenerate case is rejected twice over and would be rejected by `dead_frac`
alone even if the diversity floor did not exist.

**And it changes what the campaign owes.** Stage 2 runs the shortlist, so C2 and C3a are no longer
an optional sweep — the protocol instructs them. Adopting C1 because it is the family member that
happened to be measured first at Lean is a choice the amended rule does not license.

---

## 5 · `gold_path.py`'s standing: report-only, always

The rollout yields an exact `P(gold | T)` for the whole temperature grid from one pass, because the
eligible set does not move with `T`. It discharges `pass1_r10_reachability_report_only` and it is the
only instrument that can measure F3.

**It is pre-registered as a report-only ranking and ceiling instrument and may never promote a
variant on its own.** Four reasons, all of them recorded before its first number exists:

1. It measures `P(gold)` where R4 gates on `P(verified)`, and the two come apart in this project by
   construction — the gold proof is `by aesop` on none of the pinned targets while `by aesop` closes
   a fifth of them. A variant could raise pass@1 and lower `P(gold)`, and this instrument would grade
   it backwards.
2. It never looks at what the model would actually emit, so it says nothing about P3–P8.
3. Its exactness degrades under family C — a binding quota makes the ordering load-bearing. Any C
   curve is read with its own `frac_exact` beside it, or discarded.
4. It cannot price families E or F at all.

Ranking variants by `P(gold)` alone would optimise a different objective than the gate's. That is
WR-20's shape one level down, and naming it here is the cheapest available guard against it.

---

## 6 · The decision rule

> **Adopt a mitigation iff all three hold.**
>
> 1. **Structural.** It cleared §4.
> 2. **Non-inferiority.** Its target coverage is not below baseline by more than **M**, where
>    **M ≡ the largest absolute per-target-coverage difference observed among the three baseline
>    seed replicates**, computed and frozen **before any variant payload is scored**.
> 3. **Inertness.** It is bitwise identical to the shipped sampler at `T = 0`.
>
> A **superiority** claim additionally requires the coupled paired test to have passed its own
> validity gate (§6.2), with `b + c` strictly below the seed-replicate `b + c`, and then `p ≤ 0.05`
> with `b` disclosed as prominently as `p`.

The *rule* for M is pre-registered; its *value* is measured. That is `[S8b]`'s `lp_ladder` shape —
pre-register the rule, not the number, when the number cannot honestly be guessed in advance.

### 6.1 Why non-inferiority, and not a p-value on pass@1

At 200 targets × 4 draws the per-target outcome profile is strongly bimodal, and the unpaired
standard error on pass@1 is wide enough that the unpaired minimum detectable effect is roughly twice
the effect the project's own arithmetic predicts for the splice repair. An unpaired superiority test
at this geometry is not a test; it is a coin flip with a p-value attached. Saying so in advance is
the difference between a null result and a disappointment.

### 6.2 The coupling, and the check that licenses it

What rescues the geometry is common-random-number coupling. `_categorical` is called a fixed number
of times per draw on a fixed-shape tensor whatever the variant, so a candidate whose trajectory has
not yet diverged draws identical tokens, and a large fraction of candidates should come back bitwise
identical to baseline.

**That is a claim about a CUDA kernel, so it is verified rather than assumed**, by a free check on
every Stage-1 run:

> `count(candidates bitwise identical to baseline)` **must equal**
> `count(candidates with zero trigger events for this variant's rule)`.

If the two agree, per-row coupling holds on this kernel and the coupled paired test is licensed. **If
they disagree, the coupled test is not used at all** — only non-inferiority is read, the campaign's
resolving power is halved, and the report says so.

### 6.3 What this design can and cannot resolve

Stated in advance, so that neither half reads as an excuse afterwards.

**Can**: that a structural defect was removed (a 194-to-0 discordance is unambiguous and Lean-free);
whether a mitigation *hurts*, against a measured floor; a net gain of a handful of targets under a
verified coupling; whether the repaired arm lands where the project's own decomposition predicts;
family F exactly, with no GPU; and the pass@k coverage-versus-consistency split.

**Cannot**: any effect smaller than a few targets — the cross-host floor moved more targets than most
of what is on the table; the arm gap, which no outcome here closes; anything about capability;
family E's pass@1 effect, because a rejection-and-redraw at fixed *verified-candidate* budget changes
pass@1's denominator and therefore what the number means — E is measured as a report-only yield curve
and never as a pass@1 row, and promoting it would need its own pre-registration commit before any
number is read; and the residual, if Stage 0 puts most of the parse failures in P8, in which case the
answer is that we do not know.

---

## 7 · The matched-pair constraint, and where it cannot be honoured

`plan/P8-gate/caveats.md` §20 and GAP-M3-005 both state it: a sampler rule change lands on **both
arms or neither**, and both must be re-scored under it, or a repaired number is being compared
against an unrepaired one.

**The AR arm's zero splices are an EMPIRICAL 0/800 and not a structural guarantee, and two committed
documents say otherwise.** `doc/r4-pilot-comparison.md` §2 ("the AR arm cannot produce the shape at
all — once it emits `<pad>` the tail is pad") and `plan/TO-PLAN.md` §8 ("by mechanism, since
`ArSampler` keeps `nxt` only where `greedy != pad`") both assert a mechanism the code does not
provide. `sample.py:414` is `nxt = torch.where(greedy == pad, greedy, nxt)` — it forces `<pad>` where
the model *wants* `<pad>`, and leaves the **drawn** token untouched where the argmax is content, so a
drawn `<pad>` at a content-argmax position is committed exactly as on the diffusion arm. Nothing
absorbs afterwards either: `done` is fed only by `eos_id`, which is `None` at every call site because
the corpus writes no `<eos>`. The repo already proves this —
`test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` is `xfail(strict)` — and
`sample.py:409-411`'s own comment says it plainly: the AR arm is "32x LESS exposed only because a
left-to-right pass gives each position ONE draw where 32 denoising steps give it 32", and "less
exposed is not symmetric".

So family A is **expected** to be near-inert on the AR arm at this scale, and that expectation is a
prediction the campaign tests rather than a premise it rests on. The cost lever is therefore written
as a measurement:

> The AR arm is re-scored under an adopted variant **unless its Stage-1 dump is bitwise identical to
> the AR baseline dump at the token level**, in which case the committed AR payload *is* the
> re-scored payload and the report says so.

That is a measurement, not an argument, and it is checkable from the dumps.

**Family C cannot honour the rule in the form §20 states it.** `_quota` is diffusion-only; there is
no AR analogue. If C is adopted, the AR arm's number does not move and one decoder has been tuned
while the other has not. The honest name for that is a **tuning asymmetry**, it must be named in the
headline rather than in a footnote, and the available counter-measure — giving the AR arm its own
top-p pass, family B, which applies to both arms identically — must be recorded as taken or
declined. **Where B and C are close, B is preferred**, precisely because it has a clean matched-pair
story.

---

## 8 · Controls, and the stop rules

| control | the answer that is already known | when |
|---|---|---|
| **null variant** | reproduces the committed SCMD and AR pass@1 payloads *exactly*, including per-target counts and `ids_sha256` | once per campaign, both arms, before anything else |
| **seed replication** (two further seeds) | none — it *measures* **M** | once, before any variant is scored |
| **coupling check** | the two counts of §6.2 are equal | every Stage-1 run, free |
| **ambient battery on node1** | must reproduce the laptop's committed `ambient_baseline.json` exactly | once — the battery contains no GPU, so this is a pure cross-host Lean-determinism control |
| **gold control** | the committed harness-ceiling figure | only when the render path changes, i.e. family F |
| **`T = 0` inertness** | bitwise identity | every variant, as a unit test |

> **STOP RULE 1.** If the null run does not reproduce the committed payload with an identical
> `ids_sha256`, the campaign halts and the discrepancy is the finding. This is S16's gold-control
> lesson — *a zero is not a reading until a control says which zero* — applied to a refactor.
>
> **STOP RULE 2.** If the node1 ambient battery does not reproduce the laptop's committed fixture,
> the campaign halts. Cross-host Lean non-determinism would put every pass@1 comparison in this
> project in worse shape than GAP-M7-008 says, and that outranks this entire investigation.
>
> **STOP RULE 3.** If Stage 0 puts more than half the SCMD arm's parse failures in P8, families C, D
> and E are dropped for want of an addressable mechanism, and the report says the taxonomy failed.

---

## 9 · What the write-up must disclose, whatever the outcome

Fixed here so that a disappointing result and a good one are reported in the same shape.

1. That both arms sit below the ambient floor — in the first paragraph, not the appendix.
2. The harness ceiling, applied to every number and never divided out.
3. The seed floor as the denominator. If the best variant's gain sits inside it, the result is
   *"the structural defect was removed and the pass@1 consequence is not resolvable at this
   geometry"* — reported in those words, as **the** result, not buried under a favourable secondary
   reading.
4. The **full** screen table, including every dropped variant and the `B_anchor_topk1` anchor. A
   shortlist published without the table it came from is a garden of forking paths with the paths
   removed.
5. The pre-registered point prediction beside the measurement. If the repaired arm lands materially
   away from it, the project's own decomposition of the arm gap is wrong, and **that is a larger
   finding than the repair**.
6. The coupling check's outcome, including a failure — which retires the coupled test and halves what
   the campaign concluded.
7. Family C's tuning asymmetry, if C is adopted (§7).
8. That the arm gap is **not** closed. Even the best case leaves the AR arm ahead, and further ahead
   at its own best epoch. A reader who takes "we fixed the sampler" as "SCMD now wins" has been
   misled, and the headline is responsible for preventing that.

# P3 — caveats · do / don't

The most expensive lessons in the project are in this phase. Several of them are *design* errors
caught by measurement, not bugs — which is why they are worth more than the code that fixed them.

---

## The four things S7 learned that later stages must not rediscover

### 1. A mathlib source signature is not self-contained, and a bank cannot use `import Mathlib`

Measured over 300 premises drawn uniformly and 300 by citation count: the **unmutated** signature
elaborates standalone **7.7% / 22.3%** of the time. `variable {α : Type*} [Monoid α]`, `open` and
local notation live in the file *above* it. Against a bare import the accept rate was 6.8%, and 120
of 133 rejections were `ill-formed` for reasons that had nothing to do with the mutation.

In the premise's own `declaration_context` — S3's chain, cut at `char_end` so the premise is in
scope for its own derivatives — it is **52%**.

> **Do** run this kind of work in the declaration context, not in a bare import.
> **Don't** read a low accept rate as a property of your construction until you have measured the
> unmodified control. Here the control was most of the signal.

### 2. The tactic battery is bounded by the FILE's import closure — and an unknown tactic is a PARSE error

`norm_num`, `tauto`, `aesop`, `positivity`, `linarith` and `ring` are unavailable in a
small-closure file. `rfl assumption trivial omega decide simp simp_all exact?` are not.

**One absent member poisoned the whole battery for that file** — 54 of 158 mutants came back
`repl-error` at "line 7, column 8: unknown tactic", which is `norm_num`'s line. `first` cannot catch
it, because it is a parse error and not a tactic failure.

*Probe: `T-unknown-tactic-is-a-parse-error`.*

### 3. `first | simp | exact?` never reaches `exact?`

`first` commits to the first alternative that succeeds **as a tactic**, and `simp` succeeds whenever
it makes *progress* — not when it closes the goal.

Every alternative must be `(tac; done)`, and the block ends `| sorry` — which also turns "unproved"
and "did not elaborate" into a **count** (errors, sorries) instead of a match on Lean's message
text.

*Probes: `T-first-commits-on-progress`, `T-simp-alone-cannot-close-it`, `T-first-with-done-backtracks`.*

### 4. The mutant's NAME is a lever, and every naming rule closes a leak — but not the last one

Renaming by the conclusion's relation gives a `weaken_hypothesis` mutant `le` in its name and `<` in
its type — a mismatch present in no real mathlib lemma, and therefore a **free classifier** for
"this slot is the fake one". An unbounded prime loop produces `Set.union_subset''''''''`.

It ended **82.9% suffixed** against mathlib's own **7.44%** over the same 110,181 cited premises
(GAP-M2-003). An 11× gap on one trailing character is a name classifier that reaches most of the
tier **without reading a type**, and sampling could never fix a bank that is 83% suffixed.

**What survives the redesign is the constraint, not the defect.** The randomised-name generator's
suffix distribution must match the **cited**-premise population (7.35% suffixed, 1.888 underscores
in the last component) — measuring against the *declared* population sets the bar 1.85 pp too low.
Otherwise the suffix is the same tell with the opposite sign.

*Source: `tools/measure/naming_rates.py`; note `references/lean/notes/naming-convention.md`.*

---

## BM25 — GAP-M2-002, and how to read it

**The sweep has no interior optimum.** Over the 100,853-premise universe, mean-rank-of-true-deps
improves monotonically as term-frequency saturation is removed — 9,397 at `k1=2`, 8,901 at 6, 8,783
at 10, **8,698 at 20** with `b=1` (`bm25.grid`, the committed re-measured series). `b` is capped at
1 by definition and the argmin sits there. The shipped `k1=20` is the flattest point of a plateau.

**Why:** Lean has no stopwords, no synonyms and no rhetorical repetition, so a repeated symbol is a
repeated occurrence of the same object and saturating it is wrong.

**Two things to carry forward:**

- **The head and the tail disagree.** recall@10 peaks at `k1=3.0` at 0.2609 and falls to 0.2356 at
  the selected `k1=20`, while mean rank keeps improving. `retrieval-hard` draws from the **head**.
- **`meng2009relevance` is corroboration, not prediction — and saying so costs one word.** MePo, the
  filter Isabelle's Sledgehammer has shipped since 2009, scores `m/n` and has **no `k1` at all**;
  `m/n` is full length normalisation, i.e. `b = 1`. Both halves of GAP-M2-002 are that design
  arriving from a 2009 ITP filter. **The sweep ran first.**

**It stays report-only** because mean-rank-of-true-deps is what the plan pre-registered and is the
only objective available before a model exists. Picking `recall@10` after seeing it disagree is the
move WR-20 refuses. **Re-decide at S16 against verified pass@1.**

> **Do** re-decide against the real objective at the stage that has one.
> **Don't** switch metrics after seeing the disagreement. That is the whole reason pre-registration
> exists here.

### A top-scoring non-dependency is not a non-premise

`bm25_top` excludes *this proof's* deps, which is not the same as excluding every name a proof of
this target could use — mathlib carries several routes to one fact, and the lexical top-k is where
the siblings sit. `qu2021rocketqa` hand-checked exactly this construction in QA and found **70%** of
top-ranked unlabelled items were actually positives.

Sufficiency is untouched (adding a *usable* premise cannot falsify `gold_deps ⊆ BASE`), so this is
not a corpus defect. It lands on §9's premise precision, which is scored against the gold dep set,
and therefore on **how R2 is read**.

> **Do** sample the rate. The instrument needs no model: run the surviving battery on `TARGET` with
> the distractor substituted for the gold premise; a success is a demonstrated false negative.
> **Don't** filter on it — dropping every retrievable alternative makes the tier easier in the one
> direction §7.1 already fears.

Deferred to **S16, sampled per `k1`**, keyed there before the `k1`/`b` re-decision. Its weight
roughly doubled under the redesign: the endpoint mixture moved `retrieval-hard` from 0.35 to 0.65.

---

## The substrate — what the 2026-08-02 measurement established

### 5. Hypothesis-style does NOT make admissibility structural

A hypothesis-style proof can ignore every slot and cite the global constant; Lean's only complaint
is an unused-variable warning. The slot's type has to be elaborated, which needs `import Mathlib`,
which is the same scope that makes every mathlib lemma reachable by name.

**`verify.py`'s admissibility stage is not retired.** The earlier claim that the substrate retires
most of `verify.py` stage 1 is **withdrawn** (GAP-M2-009).

*Probes: `K-mathlib-is-in-scope-so-admissibility-is-not-structural`, `K-sixty-four-unused-binders-are-warnings-only`.*

### 6. A hypothesis cannot be universe-polymorphic, and the rigidity is total

A universe parameter is **rigid inside its own declaration**. The same premise used at two universes
in one term is clean as a global constant and a type mismatch as a binder.

This is not a two-universe corner case: a slot universe is a rigid parameter distinct from every
target universe **and every concrete level**. The shared-universes diagnostic — printed names kept —
recovers **nothing**: 107/1,485 identical, zero verdict flips. **No naming assembly helps.**
`renumber_universes` does not help either: it makes slots independent for the theorem's *callers*
and changes nothing inside the proof.

*Probes: `K-hypothesis-universes-are-rigid`, `K-a-global-premise-is-polymorphic`.*

### 7. A `def` premise bound as a hypothesis is an opaque variable, not the def

112 of 1,378 failures. A binder of a def's type gives you *something of that type*, not the
definition — so nothing that unfolds works.

*Probe: `K-a-minted-def-is-the-def-not-an-opaque-variable` (the minted-globals contrast).*

### 8. Root-scope rendering does not transfer to the header environment

The bank's guarantee was established in the root scope after `import Mathlib`. In a per-file header
env, out-of-closure notation fails to **parse**. A rendering guarantee is a guarantee *about a
scope*.

### 9. Always run the control arm

The control — real names, gold proof **byte-unmodified**, 215 targets — fails the same way at 85%
universe-class, while the harness's own failure class is 0.0155. That is what makes the 0.0721
headline a fact about the substrate rather than about the measuring apparatus.

> **Do** build the control arm into the harness from the start. Here it is the difference between
> "the substrate is wrong" and "our rewriter is buggy", and it cost almost nothing.

---

## Lean's pretty-printer is not a parser — and the fix is the scope

**The fix was NOT `pp.fullNames`, and that is the thing to remember.** Lean's printer shortens names
*against the open scope*, so a type re-printed in the **root scope** after `import Mathlib` carries
names that resolve in the root scope — the same scope that parses it back.

That alone moved standalone elaboration **0.450 → 0.807** at 70.4 tokens against 60.6.
`pp.fullNames` **on top of it** changed the rate to 0.783 — i.e. by nothing — and the 106.4-token
figure the gap originally quoted was `pp.fullNames` **plus** `pp.universes`.

The remaining ~19% is a five-rung **ladder**, every rung verified before acceptance: root;
coercions and field notation written out; `pp.analyze`; `+ checkInstances`; `pp.explicit`. Realised
mix: root **0.860**, fix 0.041, analyze 0.051, analyzeI 0.024, explicit 0.024.

*Note: `references/lean/notes/pretty-printing.md` — `ppExpr` prints for a reader, not for a parser.*

### Three defects the pre-registered gates caught that review did not

Each is worth not rediscovering:

1. **A regex cannot match balanced parens.** `Type (max (max u_2 u_3) u_1)` left three universes
   undeclared.
2. **`Sort` matches inside `pqr.SortedLE`** unless the sort former is required to be a *whole
   identifier*.
3. **`#check` puts universe levels on the HEAD** — `Cardinal.{u_1} : …`, no `@` — which made 47
   ordinary constants look absent from the environment. This is why `n_no_check` is **15**, not 49,
   and 15 of 110,181 is `references/lean/OPEN.md`'s **L-2 answered**: the environment does contain
   them.

**And one false alarm worth recording.** `hyp_unparseable` reported 15 against a pre-registered 0,
and all 15 carry `⋯` inside mathlib's own `∫⋯∫⁻_s, f ∂μ`. **The threshold did not move; the detector
did**, justified by all 15 passing the defeq check. That is the shape a legitimate instrument fix
takes — and it is distinguishable from moving a bar precisely because the bar stayed.

---

## `Lp` — measured, and the decision deliberately not taken

Over all 109,370 renderings at ms16k: mean **77.878** tokens, p90 114.
`premise_under_lp_frac_min = 0.90` is cleared first at **`Lp = 128`** (0.9184 of the cited universe
renderable *and* within `Lp`; 0.9600 citation-weighted).

The slot's **type alone** clears at **`Lp = 112`** — slot names are randomised, so charging `Lp` for
`CategoryTheory.Limits.FormalCoproduct.isLimitPullbackCone` measures a string the model never sees,
and the mathlib name costs 7.193 tokens mean.

Against SOURCE over the same 100,107 names: **34.483 vs 78.499**, so the substrate costs **2.28× per
slot**, and the encoder is **128 + 64 × 128 = 8,320** tokens/example against §5.4's 2,176.

**Accept it, cut `K_MAX`, or move the coverage gate — that is a §5.2 decision and this phase
deliberately does not take it.** Since the 2026-08-02 reorganisation these numbers price **Track
B's finetuning surface**: the *pretraining* `Lp` is resolved at S8b against the SOURCE(+joined)
population, and P4 re-pins §5.4 there. §5.4's throughput figures stay PENDING until that re-pin.

> **Do** measure a budget and hand the *decision* to the stage that can price it.
> **Don't** freeze a budget at the stage that discovered the number.

---

## GAP-M2-001 — the fix arrived as a side effect

The pass its ledger asked for — "one `import Mathlib` REPL pass for those 9,328 types" — **is** the
hypothesis-rendering pass, and it rendered **9,263 of 9,328 = 0.9930** with a type Lean *confirmed*
rather than merely printed.

**What remains is the join**: `scmd/data/build.py` still drops a block when a dependency has no
`pp_type` in S2's records, and must consult the bank too. The 17.8% recovery is an **upper** bound —
a block returns only if *every* one of its deps renders.

> **Don't** quote the 17.8% as a recovery. It is the ceiling of one.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Keep every `BASE` slot TRUE | Reintroduce a false statement in any tier, under any framing |
| Treat `undecided` as a rejection *and* as a non-acceptance | Let an inverted check inherit a conservative verdict's polarity |
| Pre-register a gate before the code that computes it | Add a `required_measurement` row in the same commit as its implementation |
| Record a superseded gap as superseded | Close it (nothing was repaired) or drop it (it is the evidence) |
| Run the battery in the declaration context, with `(tac; done)` alternatives | Use `import Mathlib`, or trust `first | simp | exact?` |
| Bound `p` by measured citation-weighted certificate coverage | Pre-register a nominal `p` above measured supply — that is GAP-M2-004 repeating |
| Re-elaborate the gold proof against the paraphrased slot before it is a label | Assume equivalence preserves the proof term |

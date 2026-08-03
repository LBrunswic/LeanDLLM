# library-structure — modules, import closures, and why a locality tier does not scale with K

**Consumer:** **GAP-M2-012** (the `sibling` tier's supply, `[S8b].mixture_realised_maxdev` RED);
`PremisePools.siblings_of` (`scmd/data/distractors.py`); the `sibling_scope_ladder` pre-registered
in `[S8b]`; §7.3's splits.

mathlib is a **module graph**, and three of SCMD's constructions are predicates over it: the
`sibling` distractor tier ("same file"), the file-level split (§7.3), and the scope every verified
proof runs in. All three inherit the same constants, and the constants are not the ones the
whitepaper's prose assumes.

## The shape of the graph, measured

| quantity | value | source |
|---|---|---|
| modules (`.lean` files) | **8,169** | `corpus.lean_files` **[m]** |
| Mathlib→Mathlib import edges | **24,844** | `tools/measure/slot_closure.py`'s `build_graph` **[m]** |
| of those, `public import` | **24,334** (97.9%) | `slot_closure_visibility_upper_bound_report_only` **[m]** |
| mean out-degree | **3.04** | 24,844 / 8,169 **[d]** |
| cited premises (the universe a `BASE` slot draws from) | **110,181**, 100,853 with types | `premise.universe_cited_s6` **[m]** |

**The out-degree is the number to remember.** A distance-1 import neighbourhood is the target's
module plus ~3 others — about **4 modules**, not "a large fraction of the library". Any argument
that widening a locality predicate to the import neighbourhood makes it *scale with K* is wrong:
it stays O(1) in K and buys a **constant factor of about four**. That is still the difference
between failing and clearing at `K = 64`, which is the whole point, but the two claims must not be
confused.

## Why a fraction-of-K mixture cannot be filled from a file

§7.1 specifies the distractor mixture as **weights on K** — the endpoint is `(0.10, 0.25, 0.65)` —
so the `sibling` tier's demand grows linearly in K. Its pool does not: it is one file. At `K = 64`
the demand is ~15.4 slots per example against a mathlib file holding on the order of a dozen or so
cited premises. Measured over `corpus_v2`'s 5,392,230 distractor slots **[m]**:

| | value |
|---|---|
| demand at the curriculum endpoint | **0.250196** |
| realised, as shipped | **0.211033** (miss **0.0390**) |
| ceiling, "same file" only, before the `drawable` repair | 0.203288 |
| ceiling, file ∪ namespace — the widest legal reading of §7.1's slash | **0.233219** |
| ⇒ floor on the miss under **any** correct implementation | **0.016977**, 4.1× the 0.0041 gate |

So `[S8b].mixture_realised_maxdev` firing is a **fact about mathlib's module sizes**, not a defect in
the sampler — and the sampler is separately exonerated by `assemble.mixture_vs_achievable_maxdev`,
which compares the realised mixture against what the pools actually offered during the draw and
reads **0.0 exactly**.

**The specification defect is upstream of all of it, and it is in the whitepaper.** §7.1 defines
`sibling` twice: as *"same file / same namespace"* (a locality predicate, O(1) in K) and, a hundred
lines later, as DPR's type (3) *"positive passages paired with other questions"* — gold-of-other-
queries, which draws from the whole 110,181-name cited universe and is unbounded in K.
`scmd/data/distractors.py` asserts both in one docstring sentence. **A mixture specified as a
fraction of K is only satisfiable by pools that scale with K**, and only one of those two readings
does.

## One repair that was tried, its measured effect, and why it is not monotone

`PremisePools.build`'s `module_of` was keyed by the **premise universe**, while `siblings_of` looks
up the **target's** module — and a target no theorem cites is not in the premise universe. So the
lookup returned `()` for **108,165 of corpus_v2's 192,836 targets** and "same file" was silently
unavailable for 56% of the corpus. Reading the target's module from S2's records instead:

- examples with no eligible sibling **16,784 → 2,885** **[m]**
- in-draw supply ceiling **0.203288 → 0.211033** **[m]**, and the realised miss **0.0562 → 0.0390**
- **but it is not monotone**: 50,046 examples get a *smaller* pool, their file being thinner than the
  namespace they had been reaching by accident, against 40,507 that gain.

That non-monotonicity is the reason the repair was taken as a decision with the measurement in hand
rather than as a patch when the gate fired, and it is the general warning for this note: **"same
file" and "same namespace" are different predicates with different distributions, and mathlib's
files and namespaces do not nest.**

## The import closure is also the scope the verifier runs in

The same graph decides a second thing, and the two uses pull in opposite directions. A premise is
nameable in a target's prefix environment **iff** it is in that target's import closure — which is
why `sibling` has near-gold slot resolvability (**0.9974** witness / **0.9778** type, against
`retrieval_hard`'s 0.6486 / 0.7444 and `random`'s 0.1794 / 0.2726 **[m]**,
`tests/fixtures/slot_closure.json`): a same-file premise is in the closure by construction. Gold
dependencies are in it for the same reason.

Two consequences that are easy to get backwards:

- **Redistributing `sibling`'s shortfall makes the corpus harder, not easier.** `_redistribute`
  moves the deficit hardest-first, onto `retrieval_hard` — the tier with the second-worst closure
  rate — so per-slot expected resolvability falls and the compounded per-example cost over 64 slots
  is a factor of **3.63×** (minted) / **2.20×** (hypothesis) **[d]** at the committed realised
  mixture. Nothing downstream is flattered by the miss.
- **Widening `sibling` to the import neighbourhood helps both problems and creates a third.** It
  raises the ceiling *and* keeps every drawn slot in closure. But gold deps live in that closure by
  construction, so it puts the tier exactly where usable-but-uncited alternatives concentrate —
  `qu2021rocketqa`'s false negatives. Sufficiency is untouched (adding a usable premise cannot
  falsify `gold_deps ⊆ BASE`); §9's **premise precision** is not, and neither is how R2 is read.

## What is not pinned, and should be before a rung is taken

- **The three ceilings above have no committed fixture.** `tools/measure/sibling_supply.py` computes
  them from `$data_root`, and `tests/unit/test_measure_sibling_supply.py` pins only the *arithmetic*
  on a 7-premise toy corpus. They live in prose in six places. Commit its `--json` output the way
  `tests/fixtures/slot_closure.json` pins S7c.
- **The module graph is not an artifact.** `build_graph` lives in `tools/measure/slot_closure.py` and
  is recomputed from `cfg.lean.mathlib_root` at run time. M2 may not read the mathlib tree, so a
  production `import_nbhd_d1` rung needs the graph as an **M1 artifact** folding into `corpus_id`,
  exactly as the rendered bank's sha256 does.
- **"15.7 cited premises per mathlib file" is quoted in several places and is unpinned.**
  `100,853 / 8,169 = 12.35` and `110,181 / 8,169 = 13.49`, so 15.7 implies a denominator of ~6,424
  — plausibly "modules with at least one cited premise", but no committed row says so.
  `sibling_supply.py` emits `premises_per_module` and nothing records it.

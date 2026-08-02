# LeanDLLM — SCMD

## What this project is

**SCMD** (Set-Conditioned Masked Diffusion) is a proposed from-scratch, Lean-in/Lean-out masked
diffusion prover. Input: a `TARGET` Lean statement plus `BASE`, a list of premise statements carrying a
**sufficiency guarantee** (a proof of `TARGET` exists using only `BASE` + a frozen ambient theory `A`).
Output: Lean proof source. Training instances are manufactured from mathlib4 by taking a theorem, its
source-level dependencies as `BASE`, and padding with distractors.

Current state: **implementation in progress. S0…S6, S7b and S8 green; S7 RED on one gate that
measures a withdrawn construction. `reports/SCOREBOARD.md` is authoritative — read it first.**

**The staged plan lives at `plan/plan.md`** — ten phases along the module dependency DAG, each with
an objective, its order, its dependencies, and four support documents (`objective.md`,
`caveats.md`, `gates.md`, `grounding.md`) so that whoever executes a stage does not rediscover what
an earlier one paid for. **If you are executing a stage, read `plan/plan.md`'s row for your phase,
that phase's four documents, and `SCOREBOARD.md` — then start.** `plan/plan.md` also carries the
authority table: which file wins when a document and a measurement disagree (short version:
`gates.toml` for thresholds, `SCOREBOARD.md` for status, `reports/*.json` for `[m]` figures,
`reports/gaps/*.json` for gap state — never the prose).

The single-document predecessor is kept unmodified at
`~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (19 stages, S0…S18). It is what the
first six editions of `WORK_REVIEW.md` audited against, so rewriting it would invalidate those
findings; where the two disagree, **`plan/` is current** and the divergence is recorded rather than
silently resolved.

**`WORK_REVIEW.md` audits the built work against that plan.** Sixth edition, 2026-08-01 15:25 UTC,
the first to audit S7, S8 and the two S7b design commits; the 2026-08-01 merge of `wr/integration`
(four `wr/*` branches, second wave) then closed its findings, and the standing re-derived by
counting the merged table was **44 · 43 closed · 1 open (WR-31, PARTIAL)**; the overnight
2026-08-02 passes then re-emitted S7 on node1 (`42c3ea7`, RED where the record is RED, its
stale-gate warning cleared) and S5 four-tier on node1 (`bde7564`, green, the 197/200 in committed
evidence), and **WR-31 closed on that evidence (`e0988db`): 44 findings · 44 closed · 0 open ·
0 in flight, none blocking.** All eleven committed reports re-derive (`EXIT=0`, one expected
warning — the S7b stale gate, which rides the GAP-M2-008 fork decision).
The fifth edition shipped in `737ce03` still marking WR-27/28 `IN FLIGHT` after its own parent had
closed them, which is why a re-audit precedes any stage claim.

**WR-37 is CLOSED in full, and the window it held open was used rather than lost.** `[S7b]` and
`[S7b.thresholds]` landed in `13fc7ce`, before `hypo-bank` reported anything on node1 —
`hyp_standalone_frac_min`/`hyp_joint_frac_min` at 0.99, `hyp_unparseable_max = 0`, two report-only
keys, and a `do_not_proceed_if` gating the DEFEQ failure a parse-only check cannot see. All five
then PASSED at `8890d99`, and the block's own comment has been corrected in the direction WR-37
pointed: 0.99 was committed at `4d3c289` and `scmd/lean/hypo.py` first appears at `ff65c29` —
**the bar predates the instrument**, and the probe corroborated a committed number rather than
motivating it. **The paraphrase half is pre-registered too** (`wr/gates-reconciliation`, merged
2026-08-01): `paraphrase_equiv_proved_frac = 1.0`, `paraphrase_planted_negative_rejected`,
per-operator yield and per-example report-only, `mixture_endpoint = [0.10, 0.25, 0.65]`,
`name_collision_max = 0` — then extended the same day with the design review's clauses
(`paraphrase_label_valid_frac = 1.0` gated over emitted examples; pre-repair rate,
citation-weighted certificate coverage bounding `p`, closing-tactic split and emitted operator
mix report-only; the 2,253-certified / 5,814-candidate supply basis and the randomiser's
unit-test legality rules in the comments) — all committed while `paraphrase.py` still does not
exist, which is pre-registration in the full sense WR-11 established. **WR-38 is CLOSED** by the cheaper honest
option — `test_every_stop_condition_names_a_live_instrument`, so a `do_not_proceed_if` clause
naming no live instrument is now a red test; full clause evaluation remains the stronger future
option. **WR-44 is CLOSED**: `nearmiss_refuted_frac_report_only` is removed as row 10 of
`gates.toml`'s pre-registration table, and `[S7]`'s four-sided clause is restated against the
tiers that exist — the S7 stale-gate warning above is that removal waiting for node1's re-emit.

**WR-40 and WR-35 are closed (2026-08-01).** The S7 report no longer contradicts itself on BM25:
GAP-M2-002's ledger summary is re-derived from the shipped grid and propagated into the committed
report, and the BM25 paragraph below carries the committed figures with their parameterisation.
The durable half is `tests/unit/test_reports_gap_prose.py` — gap prose that restates a `k1` series
or a recall claim is checked against the measurement rows it sits beside, so the next half-updated
series is a red test rather than a paragraph a later reader must be warned about. The rest were
record-level and are closed — WR-22, WR-24…WR-26, WR-29…WR-32, WR-36, WR-42, WR-43 — including
**WR-31, closed 2026-08-02** (`bde7564`/`e0988db`): its ledger half landed as committed evidence
once `bbfd88f` marked inherited pre-contract runs historical and `539a3a3` fixed the emit
ordering. Read WORK_REVIEW before claiming a
stage, close findings in the commit that carries the evidence, and re-audit with the
**`stage-audit`** skill (`.claude/skills/stage-audit/`), which re-runs every `Verify` command and
checks each `Close by` clause was really satisfied rather than merely claimed.

**S7 is committed RED (`3698361`) and S8 committed green (`eb55806`). Both are done; the tier S7
built has since been WITHDRAWN by design.** S7 is red on one gate — `nearmiss.per_example` 1.776
against a pre-registered 3.0 — and that gate measures a construction the project no longer builds.

**Next action (reorganised 2026-08-02, `plan/plan.md`): pretraining first, on two tracks.** S7c
measured the slot-scope question GAP-M2-008's sample could not ask (it carried no distractor
slots): a distractor premise is usually not nameable in the target's **header env**, where the
bank renders in root `import Mathlib` scope — per-example usability of an unfiltered K=64 draw is
**2.4e-13** minted / **7.9e-10** hypothesis, and the in-closure filtered draw fails the
pre-registered 0.99 bar on **BOTH** substrates (minted_full 0.947006, hypothesis_full 0.952118,
`[m]` node1, `tests/fixtures/slot_closure.json`). Every decision that keeps failing gates
*verification*, not *pretraining* — so the plan is re-cut. **Track A** (Lean-free critical path):
**S8b — the pretraining corpus freeze — is BUILT** (3-tier schema major bump, randomised slot
names, the position-impossible dep filter for S7c's 958 self-cites + 137 below-target cites, the
GAP-M2-001 bank join decided by its `under_lp` gate; slot text stays SOURCE, draws stay
unfiltered). `corpus_v2` is **192,836 examples** at `Lp = 80`, `corpus_id 9831f3a0501bc66a`.
**Next: P4 → P5 → the multi-day pilot-40M + matched-AR runs on node1.** **Track B**, concurrent
with the GPU runs (CPU/REPL — S12's core split was designed for the coexistence): the maintainer's
**scope** decision, then the substrate fork, then `paraphrase.py`/the finetuning corpus and P7's
substrate layer — **S14 is already green** and needed none of it. **R4 does not wait on the fork**:
the kill-gate comparison verifies emitted proofs in each target's true prefix environment via S3's
verifier (gold oracle 1.000), pointers decoded to real names. The fork gates the finetuning corpus
and the deployment-realism arm (R12/R15), not the project.

**Track B's first item is still the maintainer's substrate decision — now scope-first, and no
longer blocking pretraining. GAP-M2-008 is MEASURED (2026-08-02) and its pre-registered fork
clause FIRED.** Gold proofs re-elaborated hypothesis-style in the S3-oracle
scope (where the same proofs score 1.000): **0.0721** on a 1,500-target stratified sample
(107/1,485; fixture shakeout 0.0496) against `hyp_gold_elab_frac_min = 0.95`, with the gated
substrate class alone — universe rigidity — at **0.6633** against 0.01, both committed at
`b9cdea8` before the harness existed. The rigidity is total for instantiation, not a two-universe
corner: a slot universe is a rigid parameter distinct from every target universe and every
concrete level, and the shared-universes diagnostic (printed names kept) recovers **nothing** —
107/1,485 identical, zero verdict flips — so no naming assembly helps. Two more mechanisms
measured: a DEF premise bound as a hypothesis is an opaque variable, not the def (112/1,378
failures); and the bank's root-scope rendering guarantee does not transfer to the header env
(out-of-closure notation fails to parse). The control arm (real names, proof unmodified, 215
targets) fails the same way at 85% universe-class, exonerating the harness (its own class:
0.0155). The full 134k pass was deliberately not run — the protocol conditions it on a clean
sample. `paraphrase.py` stays unwritten until the substrate is re-decided; substitute-back does
not face the rigidity (a global constant instantiates freshly per use) but forfeits `paraphrase`
(R12) — a fork, not a fix. Ledger: `reports/gaps/S7b.json` (GAP-M2-008, `open-measured-at-S7b`);
artifacts: `$data_root/data/goldhyp_v1/` on node1.

**Every `BASE` slot must carry a TRUE statement, and slot names are randomised (decided
2026-08-01).** The `near-miss` tier — mutating a real premise into a **false** one — was built,
measured (128,911 verified mutants over 45,300 premises, 69.7 REPL-hours, 0 chunks failed) and
withdrawn. Three reasons, ascending: the deployment distribution has no false premises, so a false
distractor trains the shortcut "reject the one that looks wrong" that deployment never offers; a
false statement has no slot semantics, because the non-theorems in real Lean practice (`by_contra`,
`suffices`, a `sorry`-backed conjecture) always arrive in a *structural role*; and under a
hypothesis-style substrate a false premise lets a model derive `False`, close any goal, and score on
verified pass@1 without selecting anything — which corrupts **R4 itself**. `wu2025alchemy` was the
warning read backwards: it runs the same mutation and keeps the ones that **remain provable**.

`paraphrase` replaces it — the gold premise restated in a provably-equivalent form and presented
*instead of* it. Not a distractor: one slot, one right answer, deliberately, because pretraining
assumes a unique preferred solution and accept-either belongs to a later Lean-reward finetuning
step. The check is S7's side 3 **inverted**, and S7 already measured the supply: 2,253 pairs proved
equivalent outright plus 5,814 that survived only because `arg_swap` exchanged the operands of a
*symmetric* relation and `a = b ↔ b = a` needs `eq_comm`, not a default simp lemma.

Names become randomised Lean-conventional ones: statement names must not be memorisable, only
*tactic* names are. This **turns §9's `opaque_names` ablation into the default** and inverts the
informative arm to *real* names — R1 stops being a risk to measure and becomes one the data cannot
express. `render_proof(ids, base_names, …)` already takes the name list as a parameter.

**The substrate is HYPOTHESIS-STYLE** (`theorem τ (p₁ : β₁) … : … := π`), decided 2026-08-01 on
the principle *"I favor sound solutions"*: it is the only substrate under which `paraphrase` is
sound, because the premise the verifier sees IS the one the model was shown. Substitute-back was
rejected — minimal and M1-preserving, but the slot text and the substituted lemma differ
syntactically and `rw` cares about form. It is C1 stated literally.

**Two of the three properties it was chosen for do not survive contact with Lean, and both are now
probed** (`references/lean/notes/hypothesis-style.md`). **It does NOT make admissibility
structural** — the earlier claim that it retires most of `verify.py` stage 1 is withdrawn. A
hypothesis-style proof can ignore every slot and cite the global constant, and the only complaint is
an unused-variable warning: the slot's type has to be *elaborated*, which needs `import Mathlib`,
which is the same scope that makes every mathlib lemma reachable by name. And **a hypothesis cannot
be universe-polymorphic**: a universe parameter is rigid inside its own declaration, so the same
premise used at two universes in one term is clean as a global constant and a type mismatch as a
binder. A target whose gold proof needs that cannot be written in hypothesis style at all. **The
rate is MEASURED (2026-08-02) and the fork clause FIRED** — see the Next-action block above:
gold re-elaboration 0.0721 on the stratified sample, universe class 0.6633 against the 0.01
bound, harness exonerated at 0.0155. The check has answered; the substrate decision is the
maintainer's.

**S7b's rendering sub-step is DONE and GAP-M2-006 is CLOSED** (`reports/S7b-M2-dataset.md`,
evidence `8f10a22088a17d8a`, green on all four tiers). `scmd/lean/hypo.py` renders every cited
premise as a binder type and proves it did, by elaborating `noncomputable example : β := @name` —
a **defeq** check, not a parse check, so a rendering that parses and means something else fails.
Over all 110,181 cited premises on node1: **0.992639** standalone, 0 chunks failed, 49.4 min at 20
workers. K premises from K different files in one scope: **50/50 at K=64**.

**The fix was not `pp.fullNames`, and that is the thing to remember.** Lean's pretty-printer
shortens names *against the open scope*, so a type re-printed in the **root scope** after
`import Mathlib` carries names that resolve in the root scope — the same scope that parses it back.
That alone moved standalone elaboration 0.450 → **0.807** at 70.4 tokens against 60.6, where
`pp.fullNames` on top of it changed the rate to 0.783, i.e. by nothing; the 106.4-token figure the
gap originally quoted was `pp.fullNames` **plus** `pp.universes`. The remaining ~19% is a five-rung
**ladder** — root; coercions and field notation written out; `pp.analyze`; `+ checkInstances`;
`pp.explicit` — every rung verified before acceptance. Realised mix: root **0.860**, fix 0.041,
analyze 0.051, analyzeI 0.024, explicit 0.024. Full detail in
`references/lean/notes/pretty-printing.md`: `ppExpr` prints for a reader, not for a parser.

**`Lp` is measured and the decision it forces is NOT taken.** Over all 109,370 renderings at ms16k:
mean **77.878** tokens, p90 114, and `premise_under_lp_frac_min = 0.90` is cleared first at
**Lp = 128** (0.9184 of the cited universe renderable *and* within `Lp`; 0.9600 citation-weighted).
The slot's **type alone** clears at **Lp = 112** — slot names are randomised, so charging `Lp` for
`CategoryTheory.Limits.FormalCoproduct.isLimitPullbackCone` measures a string the model never sees,
and the mathlib name costs 7.193 tokens mean. Against SOURCE over the same 100,107 names: 34.483 vs
78.499, so the substrate costs **2.28× per slot**, and the encoder is **128 + 64 × 128 = 8,320**
tokens/example against §5.4's 2,176. **Accept it, cut `K_MAX`, or move the coverage gate — that is a
§5.2 decision and this stage deliberately does not take it.** §5.4's throughput figures stay PENDING.

**GAP-M2-001 has its fix, and the join is now implemented (`27d5534`).** The pass its ledger asked
for — "one `import Mathlib` REPL pass for those 9,328 types" — rendered **9,263 of 9,328 = 0.9930**
with a type Lean confirmed rather than merely printed, and `scmd/data/build.py` now consults the
bank when a dependency has no `pp_type` in S2's records — routed through `render_premise(style=HYP)`,
**never** `_from_source`, which deletes a leading token and would mangle a rendered type. Streamed
against the real bank (no Lean): **34,836 of the 34,978 dropped blocks (0.99594) recover; 142
remain** — an upper bound, since the authoritative figure is the rebuild's `shard.n_examples`, and
the rebuild stays deliberately behind the `Lp`/§5.2 decision. The bank's sha256 folds into
`corpus_id` only when a bank is joined, so the committed `corpus_id 6776fcb5c8fd4521` still
re-derives bank-less.

**Three defects the gates caught that review did not**, each worth not rediscovering: a regex cannot
match balanced parens, so `Type (max (max u_2 u_3) u_1)` left three universes undeclared; `Sort`
matches inside `pqr.SortedLE` unless the sort former is required to be a whole identifier;
and `#check` puts universe levels **on the head** (`Cardinal.{u_1} : …`, no `@`), which made 47
ordinary constants look absent from the environment. The third is why `n_no_check` is **15**, not 49
— and 15 of 110,181 is `references/lean/OPEN.md`'s **L-2** answered: the environment does contain them.

**GAP-M2-008 is measured and is now the fork** (`open-measured-at-S7b`, still blocking S7b): the
substrate question it settles is above, in the Next-action block. The subsidiary questions it was
also carrying are answered along the way — `rw` does fire through a binder when universes permit
(the rw/motive class is 0.152, form-sensitivity rather than absence), instance resolution through
binders is a non-problem at these K (16/1,378), and the occurrence filter held (harness class
0.0155, none of it substitution into term positions). Ledger: `reports/gaps/S7b.json`.

**GAP-M2-004** (per_example 1.776), **GAP-M2-005** (realised mixture off by 0.2618) and
**GAP-M2-003** (mutant names 82.9% suffixed) are
`superseded-at-S7b` — not closed (nothing was repaired) and not dropped (they are the evidence the
redesign rests on). GAP-M2-003 is moot twice over — the tier is withdrawn AND every slot name is
randomised — but its surviving constraint is recorded in its supersession prose: the
randomised-name generator's suffix distribution must match the cited-premise population (7.35%
suffixed), or the suffix becomes the tell with the opposite sign. The 109 MB bank is kept for the
same reason, and its equivalent pairs are the
paraphrase tier's raw material. S8's label builder's inherited **GAP-M4-001** now has its filter
implemented (`03442e7`, below) — 197/200 re-measured on node1, open on three characterised
residuals rather than closed.

**What the 2026-08-01 literature pass left, after the redesign.** `xin2024deepseekprover`'s
*hypothesis rejection* (`… : False` from the slot's own binders) is **retained and pre-registered**:
no operator now weakens a binder, but a paraphrase with an inconsistent binder set is still a
degenerate fact in a slot, and it is the one guard that would catch a future operator reintroducing
the failure. `refuted_frac` is **withdrawn with the tier it served** — it turned "the battery did
not close it" into a certificate for a statement asserted to be FALSE, and no slot is now false.
The bank ran three-sided; the fourth side was pre-registered before any code for it existed and has
not been measured. The BM25 half is
already measured and therefore only ever a corroboration: MePo (`meng2009relevance`) scores `m/n`
and has no `k1` at all, which is both halves of GAP-M2-002 arriving from a 2009 ITP filter.
`qu2021rocketqa` adds the one thing neither measured — a top-scoring non-dependency is not a
non-premise, and the head of the ranking is where usable-but-uncited siblings concentrate, so the
false-negative rate wants sampling **per `k1`** before S16 re-decides the sweep against pass@1.

Four things S7 learned that later stages must not rediscover:

- **A mathlib source signature is not self-contained, and a near-miss bank cannot use
  `import Mathlib`.** Measured over 300 premises drawn uniformly and 300 by citation count, the
  UNMUTATED signature elaborates standalone **7.7% / 22.3%** of the time — `variable {α : Type*}
  [Monoid α]`, `open` and local notation live in the file above it. Against a bare import the accept
  rate was 6.8% and 120 of 133 rejections were `ill-formed` for reasons that had nothing to do with
  the mutation. In the premise's own `declaration_context` (S3's chain, cut at `char_end` so the
  premise is in scope for its own mutants) it is **52%**.
- **The tactic battery is bounded by the FILE's import closure, and an unknown tactic is a PARSE
  error `first` cannot catch.** `norm_num`, `tauto`, `aesop`, `positivity`, `linarith` and `ring`
  are unavailable in a small-closure file; `rfl assumption trivial omega decide simp simp_all
  exact?` are not. One absent member poisoned the whole battery for that file — 54 of 158 mutants
  came back `repl-error` at "line 7, column 8: unknown tactic", which is `norm_num`'s line.
- **`first | simp | exact?` never reaches `exact?`.** `first` commits to the first alternative that
  succeeds AS A TACTIC, and `simp` succeeds whenever it makes progress. Every alternative is
  `(tac; done)` and the block ends `| sorry`, which also turns "unproved" and "did not elaborate"
  into a count (errors, sorries) instead of a match on Lean's message text.
- **The mutant's NAME is a lever, and every naming rule closes a leak — but not the last one.**
  Renaming by the conclusion's relation gives a `weaken_hypothesis` mutant `le` in its name and `<`
  in its type, a mismatch present in no real mathlib lemma and so a free classifier for "this slot
  is the fake one"; an unbounded prime loop produces `Set.union_subset''''''''`. The rename is per
  operator and the fallback walks `DISAMBIGUATORS` (`'`, `''`, `₂`, `_aux`, `_left`, `_right`).
  **It ended 82.9% suffixed against mathlib's own 7.44% over the same 110,181 cited premises —
  GAP-M2-003, superseded at S7b: the tier is withdrawn and slot names are randomised, so the
  'variant of X' tell is unexpressible.** An 11× gap on one trailing character is a name classifier
  that reaches most of the tier without reading a type, and sampling could never fix a bank that is
  83% suffixed. What survives the redesign is the constraint, not the defect: the randomised-name
  generator's suffix distribution must match the cited-premise population (7.35% suffixed), or the
  suffix is the tell with the opposite sign.

**BM25's `k1`/`b` sweep has no interior optimum (GAP-M2-002).** Over the 100,853-premise universe
mean-rank-of-true-deps improves monotonically as term-frequency saturation is removed — 9,397 at
`k1=2`, 8,901 at 6, 8,783 at 10, **8,698 at 20** with `b=1` (`bm25.grid`, the committed re-measured
series) — because Lean has no stopwords, no
synonyms and no rhetorical repetition, so a repeated symbol is a repeated occurrence of the same
object and saturating it is wrong. Two things to carry forward: the head and the tail **disagree**
(recall@10 peaks at `k1=3.0` at 0.2609 and falls to 0.2356 at the selected `k1=20`, while mean rank
keeps improving), and the **gold↔hard gap is NEGATIVE** (gold 32.6674 against 54.4892 for the
top-16 hard negatives at the selected `k1=20, b=1`, over 1,920 targets — gap −21.8217). A negative
gap is the good direction for R2: the hard negatives are lexically closer to
the target than the gold premises are, so the tier is not filterable by lexical score. `k1`/`b`
should be re-decided at S16 against verified pass@1, which is the objective mean rank is a proxy for.

**`Lp` went 32 → 64 at S6 and 64 → 80 at S8b, and it is the most expensive correction in the
project.** A truncation budget cannot be sized from a mean. S6's curve, over the 100,853 distinct
premises any dep set cites, rendered as mathlib's own signature at ms16k **[m]**:

| `Lp` | 24 | **32** | 40 | 48 | 56 | **64** | 80 |
|---|---|---|---|---|---|---|---|
| distinct premises fitting | 0.400 | **0.611** | 0.755 | 0.844 | 0.896 | **0.928** | 0.962 |
| weighted by citation | 0.592 | 0.772 | 0.869 | 0.921 | 0.949 | 0.965 | 0.981 |

GAP-F2-001 estimated 0.668; it is 0.611, and the fallback `gates.toml` named (`Lp→40`) reaches
0.755. **S8b then re-measured on the MIXED population the corpus actually ships** — S2's SOURCE
records plus S7b's verified bank where S2 has none (GAP-M2-001's join), with the randomised slot
name charged at `NAME_LP = 8` rather than the mathlib name's 7.193-token mean. 110,116 of the
110,181 cited premises, ms16k **[m]**:

| `Lp` | 32 | 40 | 48 | 56 | **64** | **80** | 96 | 112 | 128 |
|---|---|---|---|---|---|---|---|---|---|
| distinct premises fitting | .512 | .687 | .794 | .858 | **.899** | **.944** | .964 | .976 | .983 |
| weighted by citation | .652 | .798 | .872 | .913 | .941 | .967 | .981 | .987 | .992 |

**64 gives 0.8994 against the 0.90 bar — a miss by 0.0006**, which is exactly the shape that invites
rounding. `[S8b]` pre-registered the *rule* (the smallest rung of `lp_ladder` clearing 0.90) before
the measurement, so the next rung is simply taken: **`Lp = 80`**. Nothing there was a judgement
call, which is the whole value of pre-registering a rule rather than a value. **Encoder length went
2,176 → 4,224 → 5,248 tokens/example**, so §5.4's ms/step, epochs/day, peak VRAM and the 2.39-day /
21.5-hour headlines are superseded and pending re-measurement at **P4** on node1 against
`corpus_v2`. They are marked as pending in §5.2/§5.4 rather than silently left standing.

The pretraining corpus is at `$data_root/shards/corpus_v2` — **192,836 examples** (corpus_v1's
160,654 plus the bank join's recovery, less the position filter's 1,095), sufficiency 1.0, zero
leakage on all three splits, near-dup 0.002648, `novel_premises` 0.049998, `corpus_id
9831f3a0501bc66a`. Re-derivable with `make shards` (node1); **corpus_v1 is kept**, because S6's and
S8's committed reports were measured against it and `verify` re-derives them from the bytes on
disk.

**S14 is green (`1942c8a`) — the first P7 stage, and the only one whose figures are
host-independent.** `pass_at_k` is Codex's estimator transcribed from Figure 3, agreeing with
exhaustive enumeration at **1.0 over all 638 `(n,c,k)` with n ≤ 12** — the enumeration shares no
algebra with either implementation, which is what makes 1.0 evidence rather than one expression
compared to a rearrangement of itself. AFP and Kendall's τ come from `zhong2026parallelism`
**§5.1 Eq. (6)/(7)** and are exact on six hand-derived decoding orders. Two corrections landed
with it and are worth not re-making: **Codex says `n ≥ k`, not `n > k`**, and calls the `n = k`
value *unbiased* — SCMD refuses it on a **variance** argument of its own; and **AFP is Average
Finalization *Parallelism***, defined in §5.1, not the "average forward progress" of §3 that four
repo documents named (the phrase occurs 0 times in the paper). Eq. (7) is τ-a with **no tie
handling stated**, and parallel finalization guarantees ties, so τ-a deflates whenever AFP > 1;
τ-b is reported beside it and the choice is recorded rather than defaulted.

S4 and S5 are done and **GAP-TOK-001 is closed**. `scmd/tok/artifacts/{ms32k,ms16k}/tokenizer.json`
are committed beside a `CARD.json` recording the split, alphabet and holdout figures; `legacy/` is
the read-only exhibit. Every figure **[m]**, re-derivable with `make tok-holdout` (no Lean
toolchain), `make tok-roundtrip` and `make tok-align` (node1 — they read S2's `records.jsonl`), and
`make tok-repl` (a live REPL):

| | legacy | ms32k | ms16k |
|---|---|---|---|
| chars/token, 408-file holdout | **4.8094** | **4.0888** | **3.8206** |
| holdout files recovered | **0 / 408** | 408 / 408 | 408 / 408 |
| corpus texts recovered | — | **393,857 / 393,857** | **393,857 / 393,857** |
| `<unk>` | — | 0 | 0 |
| proofs above `Ly`=384 | — | 0.58% | 0.69% |

S5: span↔token alignment **0.9967**, separability **1.000000**, gold-label render **1.0** over
the 135,672 blocks that carry a premise, of 196,929 parsed, and 200/200 gold proofs still verify
after `decode(encode(p))`.

Six things S4/S5 learned that later stages must not rediscover:

- **A destructive pre-tokenizer cannot be fixed by adding a decoder.** `WhitespaceSplit` throws the
  separators away at ENCODE time. The layout has to become tokens: `↵<n>` for a newline plus its
  indent, Metaspace for the rest. Both markers occur 0 times in mathlib, and `LayoutCodec.check`
  raises rather than producing an ambiguous string.
- **Metaspace maps *any* whitespace to a space on decode** — a tab would round-trip to a space with
  nothing raised, GAP-TOK-001 one layer down. The codec accepts `' '` and `'\n'` only.
- **A leading space in the codec is worth 2.74% of the corpus's tokens.** Every statement and proof
  is a FRAGMENT starting at position 0, so without it each one pays the unmerged bare form of its
  first word. The 408-file holdout cannot see this — one file is one fragment — and HF's
  `prepend_scheme="always"` is not a fix: it adds conditionally and strips unconditionally.
- **`sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`.** `'.'` sorts before `'/'` as a
  character and after it as a boundary, so the two orders differ from index 12 of mathlib. Same
  8,169 files, same 7,761/408 sizes, and **34 of 408 holdout files different** once the seed-0
  shuffle turns order into membership. `scmd.tok.split` is the one definition.
- **Masking granularity cost 3.40% of the token budget, deliberately.** A tactic ends immediately
  before `;`, `)` or `⟩` often enough that BPE merged the two and alignment was 0.9609. Nothing
  reaches the pre-registered 0.995 without isolating `)`; isolating it *everywhere* costs 5.00% and
  a pre-token-*final* one costs 3.40%. The whole ten-point frontier is in `[S4.thresholds]`. Note
  `span_separable_frac` was **1.000000 before and after** — no tactic ever shared a token with
  another tactic, so §6's masking was never at risk; the 3.40% buys boundary exactness, not
  correctness.
- **A pointer label cannot be made by substituting into a tokenisation.** `simp only [Set.mem_setOf]`
  tokenises as `▁[Set.mem` + `_setOf]`: the premise shares tokens with both brackets. Labels are
  built by cutting the codec string at the occurrence and encoding the pieces, which is also what
  makes the render exact by construction.

S3 is done. Its artifact is `$data_root/corpus/deps_v3/deps.jsonl` (one JSON line per module, every
theorem's resolved `deps`), re-derivable with `python -m scmd.lean.cli deps-summary` and no Lean
toolchain. Headline figures, all **[m]**: mean `|deps|` **2.5955** against §3.2's v1 7.785, K=64
coverage **0.99985**, zero-dependency **25.8%**, elaborator-confirmed **84.4%**, local hypotheses in
`deps` **0**, gold-proof oracle **1.000** over 200 targets. The corpus canonicalisation pass is at
`$data_root/corpus/canon_v1/canon.jsonl` — 10,846 attempts, yield **0.8649**, **23,663 premises made
explicit**, zero-dep 0.2918 → 0.0480 on that bucket, 13.9 min at 16 workers.

Four things S3 learned that later stages must not rediscover:

- **A dotted declaration NAME opens its own namespace.** `theorem Foo.b : True := a` resolves `a` to
  `Foo.a`; `theorem b2` does not. 16.2% of mathlib declarations write part of the namespace into the
  name, and reading the namespace as `full_name` minus `source_name` silently mis-resolves all of
  them. `namespace_of` is `full_name` minus its LAST component.
- **`Target.render` must preserve that prefix and the value separator.** Renaming to a bare
  `scmd_target` moves the proof out of its namespace; and the separator is not always `:=` — it is
  `=>` for equation-compiler alternatives and structure fields, `<|` for a piped value. `value_sep`
  carries it verbatim.
- **The cheap verifier stage may only reject what it can justify.** It has no `usedConstants`, so it
  must defer on an ambiguous name; and its lexer must skip comments and dot-notation on a term, or it
  rejects correct proofs for premises that exist only in prose.
- **`verified` is three conjuncts.** `closed ∧ admissible ∧ axioms_ok`. `native_decide` is clean,
  error-free and `sorry`-free, and only `#print axioms` sees it.
- **A declaration's context must be built as a CHAIN, never per target.** The contexts of one file's
  targets are nested, and the REPL retains every environment it creates whatever a cache does with
  its reference. Elaborating the full prefix per target took node1 from 90 GB available to 2 and had
  to be killed; elaborating one prefix per chunk and a small delta per target ran the same work in
  13.9 min with memory flat at 87 GB.

Four things S2 learned, kept because they still bind:

- **`infotree: "full"` is mandatory.** The cheaper `"original"` returns *zero* declarations: it filters
  out the `CommandInfo` declaration roots. There is no cheaper rung, so the "size ladder" question is
  closed. What works instead: never RETAIN a full infotree, a heavy-file admission gate
  (`HeavyGate`, 8 of 16 workers), size-scaled timeouts, and interleaved scheduling. Sixteen concurrent
  heavy files reached 71 GB of 94 and blew every budget; the shipped configuration holds ~36 GB.
- **`set_option … in` / `open … in` / `variable … in` NEST the declaration.** Reading only infotree
  roots lost 9,636 theorem headers — 5.2% — spread over 2,855 files so thinly that no per-file check
  saw it. `wrapped_decl` unwraps a level at a time, and the wrapper text is kept as `prefix_source`
  because a proof that only elaborates under `set_option maxHeartbeats 400000 in` will not verify
  without it. **S3's verifier must re-emit the prefix.**
- **`private` declarations are in the corpus** (2,736 of them), recovered via `privateToUserName?`.
  They are legitimate TARGETs and never premises — no other module can cite them — so §7's premise
  universe must filter on `is_private`.
- **177 files do not elaborate cleanly under the REPL** and 40 more have failing decl dumps. NOT
  heartbeat exhaustion — the lakefile sets no heartbeat option, and a 14-file sample contains zero.
  It sets `pp.unicode.fun`, `autoImplicit false` and `maxSynthPendingDepth 3`, and re-applying those
  fixes 6 of the 7 sampled files that had a real elaboration error; the other 7 of 14 fail only the
  decl dump. `env_cache.declaration_context` re-applies all three, so S3's verifier is unaffected.
  Instrumented 2026-08-01 (`tools/measure/nonelab_audit.py`, fixture
  `tests/fixtures/nonelab_audit.json`): the artifact partitions the population as 177 TOTAL (137
  elab-error, 39 dump-only, 1 neither), and a seed-0 re-draw measures 7 of 11 real errors cleared,
  2 of 14 dump-only, and 1 of 14 a bare-run heartbeat that itself clears under the options — the
  mechanism holds, the published fractions were draw-dependent. The 8.6% dot-on-local sibling in
  `verify.py` is superseded corpus-wide by `tools/measure/dot_on_local_rate.py`: **0.49%**.

§3.2's v1 corpus figures are a regex over source lines, not a count of declarations; §3.2 now carries
v2 tables beside them for both the corpus counts and `|deps|`, and `gates.toml` records every gate
that has moved, removals included. Measured pool throughput
on node1: 15.09× at 24 workers, ~0.74 GB marginal Pss per worker — CPU-bound, not RAM-bound.
`whitepaper.md` is v1.1 and is being amended to v1.2 as each stage measures a correction (v1.1 will
be preserved at `references/whitepaper.v1.1.orig.md`, as v1.0 already is). No `[m]` figure is ever
altered — new measurements are added as new rows with their own provenance.

Target hardware is `node1` (i9-14900K / 94 GB / 1× RTX 4090 24 GB, 161 TFLOPS BF16 measured).
Two tiers: **pilot-40M** (47.0M params, 100 epochs in 21.5 h) and **main-150M** (144.8M, 2.39 days).

### Where you are, and where node1 is

**You are almost certainly NOT on node1.** Development happens on the laptop `hyperlolipop`
(RTX 4090 *Laptop*, 16 GB VRAM, 45 GB RAM, no `/data`); node1 is remote and reachable as
`ssh node1`. Consequences worth internalising before running anything:

- The laptop **can** run the Lean tier — the pinned REPL is built at `0cc6026` and mathlib v4.31.0
  has all 8,176 oleans. It **cannot** carry a throughput, MFU or peak-VRAM claim: different GPU
  part, different power cap, torch 2.13.0+cu130 against node1's measured 2.10.0+cu128. Those live
  in the `gpu24` tier, which is node1-only — the stage gate refuses an attestation from a card
  under 23 GB. The `measure` tier is corpus-scale rather than GPU-bound and has run green on both
  hosts; since WR-30 closed (2026-08-01) a `measure` run attests host + sha256 of every
  `$data_root` artifact it read, so *where a figure came from* is checkable, not host-refused.
- `origin` is a **bare repo on node1** at `/data/git/LeanDLLM.git`. Both hosts commit. From node1
  that path is local, so a multi-day run records its own results with no network.
- Both hosts run **conda** environments, and node1's is `~/miniconda3/envs/scmd` (python 3.13.14,
  torch 2.10.0+cu128). It replaced a `--system-site-packages` venv on 2026-07-30, after a workstation
  update moved the system python 3.13 → 3.14 and removed 3.13: the venv's interpreter resolved to
  3.14, its `lib/python3.13` tree became unreachable, and the torch it had inherited from
  `~/.local/lib/python3.13` was left serving no interpreter at all. **A venv does not own its python;
  a conda env does**, and §2.2/§5.4's throughput figures are only comparable while the interpreter and
  the torch build stay pinned by the project rather than by apt. `PYTHONNOUSERSITE=1` is mandatory —
  a conda interpreter puts the user site *ahead* of its own site-packages, and the orphaned 3.13 tree
  is still there — so the `Makefile` exports it and `conda activate scmd` sets it.
- All generated data lives at `$data_root` (`/data/scmd` on node1), **outside the repo tree** — not
  a `.gitignore` entry but a path that cannot be committed at all.
- Nothing is hardcoded and nothing environmental comes from `__file__`: paths resolve through
  `config/hosts/<hostname>.toml`. An unknown host is a hard error, deliberately, because a fallback
  would silently point at the wrong mathlib. Run `make doctor` first when anything looks wrong.

### Repo map

| path | what |
|---|---|
| `scmd/common/` | paths, config, **frozen schemas**, rng, ids, logging. No heavy imports — `import scmd` must work on a bare interpreter. |
| `scmd/lean/` | **M1** — the only module that talks to Lean. Nothing else may spawn `lake`/`lean`/`repl`. |
| `scmd/tok/` | **M4** — artifacts, layout codec, encode/decode, pointer rendering, alignment. `pure.py` is a second implementation of encode/decode for node1 (no `tokenizers` there) and is parity-tested id-for-id against the HF path on every committed fixture. |
| `scmd/data/` | **M2** — shard schema, splits, distractors, per-epoch assembly, ablations. `splits.file` CALLS `scmd.tok.split.seed0_split` rather than reimplementing it, so "byte-identical" is true by construction. `ablate.DepsRemoved` requires `acknowledged=True`. `nearmiss.py` is the one M2 module that talks to Lean — it asks `scmd.lean.pool` for sessions and `scmd.lean.env_cache` for the context cut, but never spawns anything; the driver lives here rather than in `scmd/lean/corpus.py` because M1 importing M2 would be a cycle. |
| `scmd/model/` | **M3** — architecture, objectives, samplers, repair. Never imports `scmd.lean`. |
| `scmd/train/` | **M5** — loop, EMA, checkpoints, metric store, supervisor. |
| `scmd/eval/` | **M7** — pass@k, the five §9 ablations, the R4 gate. |
| `scmd/report/` | **M6** — dashboard; the same `render()` produces the live page and the committed report. |
| `config/gates.toml` | **pre-registered** required tiers and thresholds per stage. Moving one needs a commit that says why. |
| `reports/` | committed evidence: one `<stage>.json` + rendered `.md` per stage, plus `SCOREBOARD.md`. |

### Working rules that are enforced, not suggested

- **Tiers, not skips.** `SCMD_TIERS` selects; an unselected tier is *deselected at collection*, and
  a **selected** tier whose dependency is missing is a **session error**. A skipped Lean test is
  exactly the evidence a commit claims to carry, so it must never pass silently.
- **`status` is computed.** `green` needs every tier `gates.toml` declares to have executed, zero
  failures, zero XPASS, and every capability attestation to validate. `INCOMPLETE` is not a milder
  green. `tools/scoreboard.py verify` re-derives each report and runs in `pre-commit`.
- **Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself.
- **The `Host:` trailer is checked against `hostname`.** You cannot commit `Host: node1` from the
  laptop. Commit from the host that ran the tests.
- **`xfail(strict=True)` with a GAP id is the only way to record a known gap** — fixing it turns the
  suite red, which forces the report update.

### Known gaps

**No blocking gap is open.** GAP-TOK-001 — the shipped `lean_ws32k.json` had `decoder: null` and a
`WhitespaceSplit` pre-tokenizer, so `decode()` destroyed all whitespace, newlines and indentation —
**closed at S4**, evidence in `reports/S4-M4-tokenizer.md` and the ledger at `reports/gaps/S4.json`.
The legacy artifact stays vendored read-only and is pinned by a NEGATIVE test in both directions:
4.8094 chars/token and **0 of 408** holdout files recovered, so the defect stays measurable instead
of becoming a paragraph.

**GAP-M2-001 — the join LANDED at S8b (`fix-landed-at-S8b`).** 34,978 of 196,929 parsed blocks
(17.8%) were dropped because at least one resolved dependency had no declaration record in S2's
extraction — 9,328 of the 110,181 cited premises are environment names (auto-generated projections,
recursors, `to_additive` derivations) that a SOURCE extraction never produced a record for. S7b's
rendering pass produced 9,263 of those as defeq-verified binder types, and `build.py` now consults
the bank through `premise_rest(style=HYP)` — **never** `_from_source`, which deletes a leading token
and would mangle a rendered type. **corpus_v2 is 192,836 examples against corpus_v1's 160,654.**

**The join was decided by a rule, not by preference, and the rule cost 24% of the encoder.** The
mixed SOURCE/pp_type surface is longer, so `[S8b]` pre-registered `lp_ladder` and the arbiter
`premise_under_lp_frac_min = 0.90` on the mixed population *before* measuring: 0.8994 at `Lp = 64`,
0.9439 at 80. A miss by 0.0006 takes the next rung. The clause's other branch — refuse the join and
ship SOURCE-only at 64 — is reached only if NO rung clears, and choosing it after seeing that it
would keep the cheaper geometry is the move WR-20 refuses. **65 cited premises still have no usable
rendering in either source**, and the blocks citing them are still dropped, for exactly the reason
S6 dropped them.

**GAP-M2-002, opened at S7, report-only.** The BM25 `k1`/`b` sweep has no interior optimum: `b` is
capped at 1 by definition and the argmin sits there, and `k1` improves monotonically to the
no-saturation limit at every grid width tried. The shipped `k1=20` is the flattest point of a
plateau. Not a defect in the ranking — the shape is a fact about the corpus — but the head and the
tail of that ranking disagree, and `retrieval-hard` draws from the head. It stays report-only
because mean-rank-of-true-deps is what the plan pre-registered and is the only objective available
before a model exists; picking `recall@10` after seeing it disagree is the move WR-20 refuses.
Re-decide at S16 against verified pass@1. Ledger: `reports/gaps/S7.json`.

Five gaps remain, none blocking. **GAP-M4-001** is the one S8 must act on: `dep_occurrences` matches
a premise by TEXT, so it also matches an identifier that is not a term reference, and expanding a
case-alternative label to its full name breaks the proof — `| one =>` becomes `| Submonoid.one =>`
and Lean answers `Invalid alternative name`. Measured: `tok.repl_clean_canonical_frac` 196/200. The
string property is unaffected (`render_exact_frac` 1.0 over the 135,672 blocks that carry a
premise, of 196,929 parsed); the fix is a position-aware occurrence filter, which belongs to S6
because S6 builds the labels.
**Surveyed 2026-08-01: the filter already exists** (`references/SOLUTIONS.md` #2). `ident_atoms`
(`scmd/lean/deps.py`) selects on `kind == "TermInfo"` — a case-alternative label produces no
`TermInfo` node — while `dep_occurrences` (`scmd/tok/align.py`) calls the pure lexer `lean_atoms`
instead. It is a call-site change, not a search. The one real decision: `ident_atoms` needs an
infotree, and `DepResolution.as_dict()` emits no offsets, so either S3's pass re-runs emitting
per-atom rows or a new pass does. `used_constants` in `records.jsonl` is a usable weak signal
meanwhile — a case label is never in it.
**Implemented 2026-08-01 (`03442e7`, node1):** `dep_occurrences` now classifies each matched atom —
lexical case-alternative-label and `name :=` binding detection → `non_term`, counted, never
rewritten; `used_constants` wired where labels are built; `term_spans` left as the slot for the
future infotree-offsets pass. Re-measured live: `tok.repl_clean_canonical_frac` **197/200**, from
196/200 — the recovered failure is exactly the gap's named defect. Open, not closed
(`fix-implemented-at-S7b`): three residuals, each characterised in the ledger — a tactic-keyword
suffix match in `using`-position (same class, `term_spans` subsumes it), a resolved full name the
declaration's scope won't parse back, and a cheap-verifier stage-1 artifact. The committed S5
report deliberately keeps its pre-fix 196/200 until a host runs all four S5 tiers green.

The rest: **GAP-M1-002** and **GAP-M3-001** (both in `reports/S0-M0-harness.md`; M1-002's ledger
entry still reads `open` although `scmd/lean/tactics.py` implements the fix — the record was never
updated at S2, and the next audit should settle it), and **GAP-F2-001**, whose 66.8%-fit figure S4
invalidated by retraining the artifact it was measured on. S6 re-measures it.

### The three claims the project rests on

- **C1** — with `BASE` given and sufficient, proving becomes *selection and arrangement over a finite
  presented set*, the regime where discrete diffusion beats autoregression.
- **C2** — masked diffusion tolerates ~100 epochs of repeated data (R_D\* ≈ 513) where AR saturates far
  sooner, so the same 31.6M-token corpus supports a much larger diffusion model.
- **C3** — masked diffusion makes *localised*, verifier-guided proof repair native rather than bolted on.

### The gate

**R4 kills the project.** Do not start the 2.4-day main run until pilot-40M beats a matched
autoregressive baseline on verified pass@1. Everything else is downstream of that.

---

## Lean knowledge base

**`references/lean/` is the place to look before rediscovering a Lean fact.** Every stage so far
learned Lean the hard way — S2's `infotree` flag, S3's dotted-namespace rule, S7's parse-time
`unknown tactic` — and all of it was one REPL command away. Read `references/lean/INDEX.md` first.

A claim there is pinned, not asserted: behavioural claims are **probes** (`scmd/lean/probes.py`,
22 of them) whose replies are recorded in `tests/fixtures/lean_probes/replies.json` and re-run live
in the `lean` tier, one test per claim; structural claims quote the pinned toolchain source at
`file:line`; anything measurable over mathlib gets a script under `tools/measure/`. Re-derive with
`make lean-probes` (~8 s, one session). **A failing probe is a fact about Lean having changed, not a
stale fixture** — read the diff, fix the note, then `make lean-probes-force`.

Five things it found that nothing in the repo recorded, each with its probe:

- **The default simp set is 97,393 lemmas** — 27% of the 358,640-name premise universe, reachable by
  one admissible token without occupying a `BASE` slot. `simp` is in `STRUCTURAL_TACTICS`.
- **A `simp` proof whose source names zero premises consumes 16 constants**, one of them an ordinary
  mathlib lemma (`add_zero`); the same theorem proved explicitly consumes 2. That is **R7**'s gap,
  measured — and the mechanism behind §3.1's 25.8% zero-dependency proofs.
- **Equation lemmas do not exist until something asks**, and asking *mutates the environment*. A
  whole-environment dump cannot see them, so GAP-M2-001's fourth-TSV-column fix inherits the problem
  with a smaller number and the same shape.
- **Generated declarations DO carry source positions**, pointing at the parent command — so
  GAP-M2-001 is "ask for a type", not "recover a lost position".
- **Cited names differ systematically from declared names** (7.35% suffixed vs 5.50%, 1.888
  underscores vs 1.378). **GAP-M2-003's target population is *cited*** — 7.35%, not 5.50% (the gap
  is superseded at S7b; the figure now binds the randomised-name generator instead).

`references/lean/OPEN.md` carries what it could not settle, including two that could change a
shipped behaviour: whether the `AUTOMATION`/`STRUCTURAL` split is consumed anywhere the
classification matters (eleven tactics are on the wrong side of `ambient.py`'s own stated
criterion), and whether the 9,328 typeless premises are even present in a fresh environment.

## Reference library

`references/` is the archived evidence for every external claim in the whitepaper — **45 entries, 43
archived PDFs**. Read `references/INDEX.md` first — it has the full table, a coverage-by-claim
matrix, and provenance.

| what | where |
|---|---|
| Full index + coverage matrix | `references/INDEX.md` |
| Per-paper notes (verbatim quotes, caveats) | `references/notes/<key>.md` |
| Archived PDFs | `references/pdf/<arxiv-id>.pdf` — 43 of 45 |
| BibTeX | `references/scmd.bib` |
| **Citation audit** | `references/DISCREPANCIES.md` |
| **Open problems → does anything solve them?** | `references/SOLUTIONS.md` |
| Pinned reference implementations (**not** dependencies) | `references/INDEX.md` — Tier D |
| Pre-correction whitepaper | `references/whitepaper.v1.0.orig.md` |

**Before searching for a library, read `references/SOLUTIONS.md`.** Four of the project's open
problems have no external solution because the work is already in-repo, and each row names the
`file:line` that does it. Consistency across `INDEX.md`, `scmd.bib`, the index below and the
whitepaper's Appendix B is asserted by `tests/unit/test_refs_library.py`, not by hand.

**The 2026-08-01 second pass changed two S7 answers, and neither is a library.** §7.1's *"the
`near-miss` tier has no precedent"* is true of the retrieval literature and false of the
theorem-proving one — `wu2025alchemy` mutates mathlib statements exactly as `nearmiss.py` does and
keeps the ones that stay **provable**, 110k→6M, which makes it the best evidence that side 3 is
load-bearing rather than defensive. `xin2024deepseekprover` supplies two checks worth adding:
`… : False` from the mutant's own binders (a dropped hypothesis can leave an inconsistent set that
is vacuously true and passes every existing side), and proving `¬M` to replace a battery timeout
with a certificate. And `qu2021rocketqa` names a failure of `retrieval-hard` the whitepaper did not
track: a top-scoring non-dependency is not a non-premise, which is harmless for sufficiency and
lands squarely on §9's premise precision and on how R2 is read.

### Index

Keyed as in `scmd.bib`. "Substantiates" points at the whitepaper section that needs it.

| key | paper | substantiates | local |
|---|---|---|---|
| `prabhudesai2025diffusion` | Diffusion Beats AR in Data-Constrained Settings (NeurIPS 2025) | **C2**, §2.3, §7.2 | [notes](references/notes/prabhudesai2025diffusion.md) · [pdf](references/pdf/2507.15857.pdf) |
| `ye2025beyond` | Beyond Autoregression / MGDM (ICLR 2025) | **C1** | [notes](references/notes/ye2025beyond.md) · [pdf](references/pdf/2410.14157.pdf) |
| `muennighoff2023scaling` | Scaling Data-Constrained LMs (NeurIPS 2023) | **C2** — origin of R_D\* | [notes](references/notes/muennighoff2023scaling.md) · [pdf](references/pdf/2305.16264.pdf) |
| `zhu2025premise` | Premise Selection for a Lean Hammer | §1.1, §9 — the 43.0% bar | [notes](references/notes/zhu2025premise.md) · [pdf](references/pdf/2506.07477.pdf) |
| `wang2026diffusionproof` | Diffusion-Proof | §1.1, **C3** | [notes](references/notes/wang2026diffusionproof.md) · [pdf](references/pdf/2606.19315.pdf) |
| `leang2026pythagoras` | Pythagoras-Prover | §6 tactic masking, §2.2, **R8** | [notes](references/notes/leang2026pythagoras.md) · [pdf](references/pdf/2606.12594.pdf) |
| `sahoo2024mdlm` | MDLM (NeurIPS 2024) | §6 forward process, `1/t` NELBO | [notes](references/notes/sahoo2024mdlm.md) · [pdf](references/pdf/2406.07524.pdf) |
| `first2023baldur` | Baldur (ESEC/FSE 2023) | §6 repair — **bounds C3** | [notes](references/notes/first2023baldur.md) · [pdf](references/pdf/2303.04910.pdf) |
| `du2026a3` | A3: AR Models Rival Diffusion at ANY-ORDER Generation | **challenges C1/C2 and R4** | [notes](references/notes/du2026a3.md) · [pdf](references/pdf/2601.13228.pdf) |
| `vinyals2015pointer` | Pointer Networks (NeurIPS 2015) | §5.3 pointer head | [notes](references/notes/vinyals2015pointer.md) · [pdf](references/pdf/1506.03134.pdf) |
| `zaheer2017deepsets` | Deep Sets (NeurIPS 2017) | §5.1 invariance | [notes](references/notes/zaheer2017deepsets.md) · [pdf](references/pdf/1703.06114.pdf) |
| `lee2019settransformer` | Set Transformer (ICML 2019) | §5.1 mechanism + cost | [notes](references/notes/lee2019settransformer.md) · [pdf](references/pdf/1810.00825.pdf) |
| `karpukhin2020dpr` | Dense Passage Retrieval (EMNLP 2020) | §7.1 distractor tiers | [notes](references/notes/karpukhin2020dpr.md) · [pdf](references/pdf/2004.04906.pdf) |
| `robertson2009bm25` | BM25 and Beyond (FnTIR 2009) | §7.1 `retrieval-hard` | [notes](references/notes/robertson2009bm25.md) · *no pdf* |
| `yang2023leandojo` | LeanDojo / ReProver (NeurIPS 2023) | §1.1, §7.3 `novel_premises` | [notes](references/notes/yang2023leandojo.md) · [pdf](references/pdf/2306.15626.pdf) |
| `xin2025realprover` | REAL-Prover | §1.1 premise-conditioned AR | [notes](references/notes/xin2025realprover.md) · [pdf](references/pdf/2505.20613.pdf) |
| `ren2025deepseekproverv2` | DeepSeek-Prover-V2 | §9 scale context | [notes](references/notes/ren2025deepseekproverv2.md) · [pdf](references/pdf/2504.21801.pdf) |
| `hoffmann2022chinchilla` | Chinchilla (NeurIPS 2022) | §2.3 every optimal N | [notes](references/notes/hoffmann2022chinchilla.md) · [pdf](references/pdf/2203.15556.pdf) |
| `chowdhery2022palm` | PaLM (JMLR 2023) | §2.2 MFU definition | [notes](references/notes/chowdhery2022palm.md) · [pdf](references/pdf/2204.02311.pdf) |
| `chen2021codex` | Codex | §9 pass@k estimator | [notes](references/notes/chen2021codex.md) · [pdf](references/pdf/2107.03374.pdf) |
| `zhong2026parallelism` | Parallelism & Generation Order in MDLMs | §9 AFP/τ, **R5** | [notes](references/notes/zhong2026parallelism.md) · [pdf](references/pdf/2601.15593.pdf) |
| `arriola2025blockdiffusion` | Block Diffusion / BD3-LM (ICLR 2025) | §6 length, **R6/R8** | [notes](references/notes/arriola2025blockdiffusion.md) · [pdf](references/pdf/2503.09573.pdf) |
| `nie2025llada` | LLaDA | §6 sampling, **R10** | [notes](references/notes/nie2025llada.md) · [pdf](references/pdf/2502.09992.pdf) |
| `wu2025fastdllm` | Fast-dLLM | §6 parallel decoding | [notes](references/notes/wu2025fastdllm.md) · [pdf](references/pdf/2505.22618.pdf) |
| `wu2025fastdllmv2` | Fast-dLLM v2 | §1.1, **R11** | [notes](references/notes/wu2025fastdllmv2.md) · [pdf](references/pdf/2509.26328.pdf) |
| `sun2023difusco` | DIFUSCO (NeurIPS 2023) | §5.3 subset-selection precedent | [notes](references/notes/sun2023difusco.md) · [pdf](references/pdf/2302.08224.pdf) |
| `kapur2024syntaxtrees` | Diffusion On Syntax Trees | scale-up: typed denoising | [notes](references/notes/kapur2024syntaxtrees.md) · [pdf](references/pdf/2405.20519.pdf) |
| `shao2026constrained` | Constrained Code Generation with Discrete Diffusion | scale-up: constraints in the loop | [notes](references/notes/shao2026constrained.md) · [pdf](references/pdf/2605.16829.pdf) |
| `wu2021int` | INT (ICLR 2021) | §11 P5 saturation generator | [notes](references/notes/wu2021int.md) · [pdf](references/pdf/2007.02924.pdf) |

**Tier C — added 2026-08-01 to close §10's uncited risk surface** (R1–R4, R6, R7 and R9 carried no
citation at all). Tiers are provenance-of-addition, not citation status: a Tier B or C entry the
whitepaper later cites stays where it is.

| key | paper | substantiates | local |
|---|---|---|---|
| `xue2025anyorder` | Any-Order GPT as Masked Diffusion Model | §9 matched baseline, **R4** — the AR/MDM comparison is architecturally confounded | [notes](references/notes/xue2025anyorder.md) · [pdf](references/pdf/2506.19935.pdf) |
| `yu2026revise` | Revise, Don't Freeze | §6 repair, **bounds C3** — *preservation bias* | [notes](references/notes/yu2026revise.md) · [pdf](references/pdf/2606.01026.pdf) |
| `wang2025remdm` | ReMDM: Remasking Discrete Diffusion Models | §6 remasking sampler, **C3** | [notes](references/notes/wang2025remdm.md) · [pdf](references/pdf/2503.00307.pdf) |
| `zhang2026reflective` | Multi-Turn Reflective Masking | **C3** — the local-edit mechanism | [notes](references/notes/zhang2026reflective.md) · [pdf](references/pdf/2606.16700.pdf) |
| `gong2025diffullama` | DiffuGPT / DiffuLLaMA (ICLR 2025) | **R11** — the general AR→diffusion result | [notes](references/notes/gong2025diffullama.md) · [pdf](references/pdf/2410.17891.pdf) |
| `kim2025flexmdm` | Any-Order Flexible Length Masked Diffusion | **R6** — variable length by insertion | [notes](references/notes/kim2025flexmdm.md) · [pdf](references/pdf/2509.01025.pdf) |
| `pannatier2024sigmagpt` | σ-GPTs | §9's optional any-order AR arm | [notes](references/notes/pannatier2024sigmagpt.md) · [pdf](references/pdf/2404.09562.pdf) |
| `see2017pointergen` | Pointer-Generator Networks (ACL 2017) | **R9** — the `p_gen` soft switch | [notes](references/notes/see2017pointergen.md) · [pdf](references/pdf/1704.04368.pdf) |
| `merity2017pointersentinel` | Pointer Sentinel Mixture Models (ICLR 2017) | **R9** — the sentinel gate | [notes](references/notes/merity2017pointersentinel.md) · [pdf](references/pdf/1609.07843.pdf) |
| `mikula2024magnushammer` | Magnushammer (ICLR 2024) | §7.1 dense retrieval tier | [notes](references/notes/mikula2024magnushammer.md) · [pdf](references/pdf/2303.04488.pdf) |

**Tier E — added 2026-08-01 (second pass) against the modules S7/S8 are writing**, not against the
gap ledger. Two of these change what S7 must measure; both amendments are marked **pending at S7**
in §7.1.

| key | paper | substantiates | local |
|---|---|---|---|
| `wu2025alchemy` | Alchemy: symbolic mutation of mathlib (ICLR 2025) | §7.1 `near-miss` — the same mutation, the **inverse** filter; §11 P5 | [notes](references/notes/wu2025alchemy.md) · [pdf](references/pdf/2410.15748.pdf) |
| `xin2024deepseekprover` | DeepSeek-Prover (V1) | §7.1 — hypothesis rejection and proving the negation | [notes](references/notes/xin2024deepseekprover.md) · [pdf](references/pdf/2405.14333.pdf) |
| `qu2021rocketqa` | RocketQA (NAACL 2021) | §7.1 `retrieval-hard` false negatives; **R2** | [notes](references/notes/qu2021rocketqa.md) · [pdf](references/pdf/2010.08191.pdf) |
| `meng2009relevance` | MePo — lightweight relevance filtering (JAL 2009) | §7.1 — the ITP precedent for lexical filtering, and a prior for `b` | [notes](references/notes/meng2009relevance.md) · *no pdf* |
| `chen2024premiseorder` | Premise Order Matters (ICML 2024) | §5.1 — the motivation for invariance; §9's shuffled arm | [notes](references/notes/chen2024premiseorder.md) · [pdf](references/pdf/2402.08939.pdf) |
| `mirzadeh2025gsmsymbolic` | GSM-Symbolic / GSM-NoOp (ICLR 2025) | §7.1's central assertion; **R2** scale | [notes](references/notes/mirzadeh2025gsmsymbolic.md) · [pdf](references/pdf/2410.05229.pdf) |

**Tier F — added 2026-08-02 at the S7b substrate fork**, when GAP-M2-008 fired: the foundational
grounding of the universe rigidity and the precedent trail for the **minted-globals** candidate.

| key | paper | substantiates | local |
|---|---|---|---|
| `carneiro2019leantt` | The Type Theory of Lean (CMU thesis) | §7.1 fork — "no universe binding operations"; §2.8's per-instantiation duplicate constants (metatheory, not a substrate) | [notes](references/notes/carneiro2019leantt.md) · *no pdf* |
| `clune2024duper` | Duper (ITP 2024) | §7.1 fork — per-use instantiation of named premises (its fallback; Skolems are internal clause symbols, never declarations) | [notes](references/notes/clune2024duper.md) · *no pdf* |
| `qian2025leanauto` | Lean-auto (CAV 2025) | §7.1 fork — monomorphisation/erasure, both unavailable as a substrate | [notes](references/notes/qian2025leanauto.md) · [pdf](references/pdf/2505.14929.pdf) |
| `blanchette2013enctypes` | Encoding Monomorphic and Polymorphic Types (LMCS 2016) | §7.1 fork — the taxonomy; "nonmodular" = the deployment constraint | [notes](references/notes/blanchette2013enctypes.md) · [pdf](references/pdf/1609.08916.pdf) |
| `wang2023legoprover` | LEGO-Prover (ICLR 2024) | §7.1 fork — premises reified as named file-scope globals, never binders | [notes](references/notes/wang2023legoprover.md) · [pdf](references/pdf/2310.00656.pdf) |

---

## Citation hygiene

**All post-cutoff arXiv IDs in this project are real and verified — do not re-litigate them.**
`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`, `2601.13228` were each fetched and confirmed on
2026-07-29; `2606.01026`, `2606.16700` and `2509.01025` on **2026-08-01**, each with its PDF title page
checked against the expected title. **Tier D repos are pinned by commit and are not dependencies** —
read them at the stage `INDEX.md` names; never import or vendor them.
Nothing in the whitepaper's bibliography is fabricated, and every load-bearing number
(43.0%, R_D\* 513/32, 6M/303M/13B, `C_crit ≈ 192·U^2.174`) is confirmed verbatim against the archived
PDF.

**Prefer `references/pdf/` over re-searching.** The audit found that a web-retrieved summary misreported
`prabhudesai2025diffusion`'s critical-compute fit as `2.12×10^15 · U^2.174` (actual:
`2.12×10^1.956 · U^2.174`), which made a correct constant look 13 orders of magnitude wrong. Quotes in
`notes/` are reproducible with `pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'`.

**When editing `whitepaper.md`:**
- Never alter a figure marked **[m]** — those are this repo's own measurements of mathlib/`node1` and
  are not externally verifiable. **[d]** marks derived quantities; show the derivation.
- Cite by bib key inline (e.g. `` `sahoo2024mdlm` ``) and add a row to Appendix B.
- New external claims need a note file in `references/notes/` with a verbatim quote, not a paraphrase.

**Open items from the audit** (`references/DISCREPANCIES.md`, "Unsourced risks"): ten design risks
surfaced from the sources. Four were added to §10 as **R8–R11** (length-driven diffusion instability,
pointer/vocab logit competition, `<pad>` early termination, cheap AR→diffusion adaptation). The
remaining six are logged but not applied — notably that `C_crit` is a validation-loss crossover while
R4's gate is pass@1, and that C2's repetition tolerance was fitted on natural language rather than
Lean.

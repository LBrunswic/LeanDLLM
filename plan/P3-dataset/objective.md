# P3 — dataset · M2 `scmd.data`

> **Objective.** An example is **sufficient, true and unfilterable**. `gold_deps ⊆ BASE` without a
> single exception; zero leakage on all three splits; every `BASE` slot a **true** statement; the
> distractor tiers not separable by lexical score; and per-epoch assembly pure in
> `(seed, epoch, example_id)`.
>
> **Stages:** S6, S7, S7b, S7c, S8b, S8 · **Depends on:** P1, P2 · **State: SPLIT (2026-08-02)** —
> Track A (pretraining corpus) unblocked at S8b; Track B (verification substrate) on the
> maintainer's scope + substrate decision. See `../plan.md`'s reorganisation section.

| stage | track | state |
|---|---|---|
| S6 | A | green — its re-entry executes inside S8b |
| S7 | B | **committed RED** on a gate measuring a withdrawn construction |
| S7b | B | rendering half green; **substrate half stopped by the fired fork clause** |
| S7c | B | probationary — the slot-scope measurement; instrument control gated and PASSING, findings `[m]` on node1 |
| **S8b** | **A** | **BUILT** (2026-08-02) — `corpus_v2`, 192,836 examples at `Lp = 80`, `corpus_id 9831f3a0501bc66a`. RED on **two** rows, both corpus properties rather than sampler ones: `k_freq_maxdev` (GAP-M2-011) and `tier_mix_maxdev` (GAP-M2-012, the `sibling` pool short by **0.0390** — 0.0562 before P4's entry repaired the module lookup). Both re-decide at P4's entry. |
| S8 | A | green — its 3-tier re-entry executes inside S8b |

---

## Module contract — M2 `scmd.data`

**Owns** the shard schema, splits, distractors, per-epoch assembly, ablation variants.

**Must not spawn Lean or import torch modules.** One deliberate exception: `nearmiss.py` *talks to*
Lean — it asks `scmd.lean.pool` for sessions and `scmd.lean.env_cache` for the context cut, but
never spawns anything. The driver lives here rather than in `scmd/lean/corpus.py` because M1
importing M2 would be a cycle.

**`splits.file` CALLS `scmd.tok.split.seed0_split`** rather than reimplementing it, so
"byte-identical to the tokenizer split" is true by construction.

**`ablate.DepsRemoved` requires `acknowledged=True`** and is unreachable by default.

### The one non-obvious schema choice

Proof labels store `V + j` where `j` indexes **this example's dep list**, *not* a `BASE` slot. Slots
are reshuffled every epoch, so slot-indexed labels would force re-tokenising 182k proofs 100 times.
Per-epoch relabel becomes one gather.

### What is once-only, and why §7.2 is affordable at all

§7's frequency table carried a factor-100 error. Corrected: extraction, canonicalisation, dep
resolution, **tokenisation of all statements and proofs**, **BM25 top-256 per target**, the
near-miss bank and S7b's hypothesis rendering bank are all **once-only**. Only the tier draw, the
`K` sample, the shuffle and the pad are per-epoch — which reduces "resample distractors" to
*drawing 64 row-indices from cached pools*, seconds of background work.

---

## S6 — shard schema, once-only build, three splits

**Builds.** `shard.py`, `build.py`, `splits.py`; the shards on `$data_root`.

**Schema v1.** numpy memmap ragged arrays plus one JSON manifest — no pyarrow, no duckdb on node1.
`V + K ≤ 32,832 < 65,536` so `uint16` throughout.

**Splits.** **file** (byte-identical to the tokenizer's seed-0 sorted-glob split, 408 / 7,761);
**temporal** via `git log --diff-filter=A` **file**-creation date (0.50 s/file — per-declaration
blame is corrupted by mathlib's `lemma` → `theorem` reformatting churn, and this is documented as a
deviation from §7.3's wording); **novel_premises** per LeanDojo. `assert_no_leakage` runs in the
suite, not by hand.

**Delivered.** `$data_root/shards/corpus_v1` — **160,654 examples**, sufficiency 1.0, zero leakage on
all three splits, `corpus_id 6776fcb5c8fd4521`. Re-derivable with `make shards` on node1.

**The most expensive correction in the project.** S6 moved `Lp` from 32 to 64. A truncation budget
cannot be sized from a mean. Over the 100,853 distinct premises any dep set cites, rendered as
mathlib's own signature at ms16k **[m]**:

| `Lp` | 24 | **32** | 40 | 48 | 56 | **64** | 80 |
|---|---|---|---|---|---|---|---|
| distinct premises fitting | 0.400 | **0.611** | 0.755 | 0.844 | 0.896 | **0.928** | 0.962 |
| weighted by citation | 0.592 | 0.772 | 0.869 | 0.921 | 0.949 | 0.965 | 0.981 |

GAP-F2-001 estimated 0.668; it is 0.611, and the fallback `gates.toml` named (`Lp → 40`) reaches
only 0.755. Encoder length went **2,176 → 4,224 → 5,248 tokens/example** (S8b resolved `Lp` at 80),
so §5.4's ms/step, epochs/day, peak VRAM and the 2.39-day / 21.5-hour headlines were superseded and
**were re-measured at P4** on 2026-08-03: pilot 341.593 ms / 21.946 GB / 42.0 epochs/day, main
221.848 ms / 13.512 GB / 16.2 — so the pilot's 100 epochs was 2.38 days and main's 6.19. **Superseded
again on 2026-08-04** by the adopted stack (`[perf].compile_model` + `[perf].flex_cross_attention`,
1.516× / 1.370×): pilot 225.533 ms / 20.289 GB / 63.57 epochs/day = **1.57 days**, main 161.995 ms /
12.609 GB / 22.13 = **4.52 days**. All three sets are in `schemas.MEASURED`; none was edited.

**Re-enters:** the 3-tier mixture is a **schema major bump**, so the shard rebuilds.

---

## S7 — BM25 hard negatives, near-miss bank

**Builds.** `bm25.py`, `nearmiss.py`.

**`bm25.py`** is hand-rolled (~120 lines; nothing is installed): over **pre-token words, not BPE
pieces**; a 20-term boilerplate stopword list; `k1` / `b` exposed and **swept**, scored by mean rank
of true deps. §7.1's own caution is that prose defaults are wrong for short symbol-dense Lean.

**Status: committed RED at `3698361`, re-emitted on node1 at `42c3ea7`.** Red on
`nearmiss.per_example` 1.776 against a pre-registered 3.0 — and **that gate measures a construction
the project no longer builds.** See `gates.md` for why the row stays red.

**What passed and carries forward:** BM25 vs brute force to 1e-9; true deps excluded from
`bm25_top` for all rows; the idf clamp (4 of 198,322 terms negative unclamped — the guard is real
but small); `score(retrieval-hard) > score(random)` at 50.70; and the **gold ↔ hard gap NEGATIVE**
(gold 32.6674 against 54.4892 for the top-16 hard negatives at `k1=20, b=1`, over 1,920 targets —
gap −21.8217). A negative gap is the **good** direction for R2: the hard negatives are lexically
closer to the target than the gold premises are, so the tier is not filterable by lexical score.

**Three defects the stage's own checks found and fixed:** the tier absent for 58% of examples (the
query was keyed by the premise universe, not the target); duplicate slots from per-batch rather than
per-name exclusion; and a shadowed slot count.

**Still not measured, and it carries forward to S16:** the `retrieval-hard` false-negative rate
(`qu2021rocketqa`), sampled **per `k1`**.

---

## S7b — the v1.2 distractor redesign

**Builds.** `paraphrase.py`; retirement of `nearmiss.py`'s false-mutation operators; randomised slot
names. **`paraphrase.py` is not yet written and must not be written until the substrate fork below
is decided.**

### The three decisions this stage rests on

**1 · Every `BASE` slot carries a TRUE statement.** The `near-miss` tier — mutating a real premise
into a **false** one — was built, measured (128,911 verified mutants over 45,300 premises, 69.7
REPL-hours, 0 chunks failed) and **withdrawn**. Three reasons, ascending:

- the deployment distribution has no false premises, so a false distractor trains the shortcut
  "reject the one that looks wrong" that deployment never offers;
- a false statement has **no slot semantics** — the non-theorems that occur in real Lean practice
  (`by_contra`, `suffices`, a `sorry`-backed conjecture) always arrive in a *structural role*, never
  as an unmarked premise;
- under a hypothesis-style substrate a false premise lets a model derive `False`, close any goal,
  and score on verified pass@1 **without selecting anything** — which corrupts **R4 itself**.

`wu2025alchemy` was the warning read backwards: it runs the same mutation and keeps the ones that
**remain provable**, 110k → 6M.

**2 · `paraphrase` replaces it.** The gold premise restated in a provably-equivalent form and
presented **instead of** it. Not a distractor: one slot, one right answer, deliberately — pretraining
assumes a unique preferred solution, and accept-either belongs to a later Lean-reward finetuning
step. The check is **S7's side 3 inverted**: what side 3 rejected is what this keeps.

Supply, already measured at S7: **2,253** pairs proved equivalent outright — the **certified**
supply — plus **5,814** that survived only because `arg_swap` exchanged the operands of a
*symmetric* relation and `a = b ↔ b = a` needs `eq_comm`, not a default simp lemma. Those 5,814 are
**candidates**, not supply: side 3's verdict is precisely that the battery *could not* prove them,
and the `undecided` verdict **flips meaning under inversion** — as a rejection it was conservative,
as an acceptance it is not.

**3 · Slot names are randomised** Lean-conventional names. Statement names must not be memorisable;
only *tactic* names are, being the language's fixed vocabulary. This **turns §9's `opaque_names`
ablation into the default** and inverts the informative arm to *real* names — R1 stops being a risk
to measure and becomes one the data cannot express. `render_proof(ids, base_names, …)` already takes
the name list as a parameter, so no new machinery.

### The substrate, and the fork

**DECIDED 2026-08-01: hypothesis-style** — `theorem τ (p₁ : β₁) … (p_K : β_K) : … := π`, on the
principle *"I favor sound solutions"*. It is the only substrate under which `paraphrase` is sound,
because **the premise the verifier sees IS the one the model was shown**. Substitute-back was
rejected: minimal and M1-preserving, but the slot text and the substituted lemma differ
syntactically and `rw` cares about form. It is C1 stated literally.

**Two of the three properties it was chosen for do not survive contact with Lean.** Both are now
probed (`references/lean/notes/hypothesis-style.md`):

- **It does not make admissibility structural** (GAP-M2-009). A hypothesis-style proof can ignore
  every slot and cite the global constant; the only complaint is an unused-variable warning. The
  slot's type has to be *elaborated*, which needs `import Mathlib`, which is the same scope that
  makes every mathlib lemma reachable by name. **`verify.py`'s admissibility stage stays.**
- **A hypothesis cannot be universe-polymorphic** (GAP-M2-008). A universe parameter is rigid inside
  its own declaration.

**GAP-M2-008 is MEASURED (2026-08-02) and the pre-registered fork clause FIRED.** Gold proofs
re-elaborated hypothesis-style in the S3-oracle scope — where the same proofs score 1.000 —
**0.0721** on a 1,500-target stratified sample (107/1,485) against `hyp_gold_elab_frac_min = 0.95`,
with the gated substrate class alone (universe rigidity) at **0.6633** against 0.01. Both keys were
committed at `b9cdea8` **before the harness existed**; evidence at `b606c78`.

What the measurement established beyond the headline:

- **The rigidity is total for instantiation**, not a two-universe corner. A slot universe is a rigid
  parameter distinct from every target universe and every concrete level. The shared-universes
  diagnostic (printed names kept) recovers **nothing** — 107/1,485 identical, zero verdict flips —
  so no naming assembly helps.
- **A `def` premise bound as a hypothesis is an opaque variable, not the def** (112/1,378 failures).
- **The bank's root-scope rendering guarantee does not transfer to the header env** —
  out-of-closure notation fails to parse.
- **The harness is exonerated.** The control arm (real names, proof byte-unmodified, 215 targets)
  fails the same way at 85% universe-class; the harness's own class is 0.0155.
- The full 134k pass was **deliberately not run** — the protocol conditions it on a clean sample.

### The fork — the maintainer's decision, and the next action

| branch | keeps | forfeits | status |
|---|---|---|---|
| **minted private globals** | `paraphrase` **and** expressibility | — | **candidate, probe-confirmed** |
| substitute-back | expressibility (a global constant instantiates freshly per use) | `paraphrase`, and with it R12 | the fallback the original clause named |
| hypothesis-style as decided | — | ~93% of targets | closed by the measurement |

**Minted private globals**: each slot becomes a
`private noncomputable def <name>.{u,…} : <slot text> := <witness>` prelude declaration, witness
`@real_name` — which is the bank's defeq check reused — and certificate-applied for paraphrase
slots. Two independent searches converged on it: the KB/probe pass (`56eb372`, probe registry 46,
`references/lean/notes/minted-globals.md`) and the literature survey (Tier F, five references).
Rigidity dissolves clean at probe scale, the paraphrase form carries through a minted name, cost is
a wash (0.919 s vs 0.903 s) with zero warnings, and section-variable and `let` fallbacks are closed
by measurement. Class slots must mint with `instance`.

Residuals that keep it a candidate rather than a decision: the def-slot direction (legality
dissolves, the goal-side direction does not — the share of the 112 is unknown), scope transfer, and
population-scale interaction.

> **Ordering corrected by S7c (2026-08-02): decide slot SCOPE first.** The minted-arm re-run this
> section originally ordered is a choice between 1e-13 and 1e-10 until scope is decided — the
> 1,500-target sample carried no distractor slots and was structurally immune to the failure that
> dominates at K=64. Any later gold-elaboration sample must include distractor slots at the real
> K and mixture. **Neither decision blocks pretraining any more** — see `../plan.md`'s
> reorganisation and §S8b below.

### What is already done and must not be redone

- **The rendering sub-step, green — GAP-M2-006 CLOSED.** `scmd/lean/hypo.py` renders every cited
  premise as a binder type and *proves it did*, by elaborating `noncomputable example : β := @name`
  — a **defeq** check, so a rendering that parses and means something else fails. Over all 110,181
  cited premises on node1: **0.992639** standalone, 0 chunks failed, 49.4 min at 20 workers. K
  premises from K different files in one scope: **50/50 at K=64**.
- **The paraphrase half of `[S7b]` is pre-registered** — `paraphrase_equiv_proved_frac = 1.0`,
  `paraphrase_planted_negative_rejected`, per-operator yield and per-example report-only,
  `mixture_endpoint = [0.10, 0.25, 0.65]`, `name_collision_max = 0`, then extended with the design
  review's clauses (`paraphrase_label_valid_frac = 1.0` gated over emitted examples; pre-repair
  rate, citation-weighted certificate coverage bounding `p`, closing-tactic split and emitted
  operator mix report-only). **All committed while `paraphrase.py` verifiably did not exist** —
  pre-registration in the full sense WR-11 established.
- **The randomiser legality probes** (`4291a6b` / `cb75deb`).

### What `paraphrase.py`'s own commit must still add

1. `paraphrase.*` rows in `[S7b].required_measurements`, with reason-code membership asserted on
   every row.
2. The certified-supply correction as **assertions** (2,253 certified; 5,814 candidates entering
   only through their own `eq_comm`-shaped certificate pass) — currently only in gate comments.
3. The **schema major bump** for the 3-tier mixture. `DISTRACTOR_TIERS` is 4-tier-frozen and the
   arity checker hard-fails, so this is a deliberate SHARD/CONFIG major bump and readers refuse v1
   shards — exactly as the versioning rule requires.
4. Every certificate recording its **closing tactic** (a tier dominated by `simp`-closable
   equivalence trains a discrimination one admissible token bridges) and every operator its share.
5. **Label validity.** Equivalence preserves provability, **not the proof term**: the gold proof was
   written against the original's form, and the argument that rejected substitute-back binds the
   *training label* too. Every paraphrased instance's gold proof is re-elaborated against the
   paraphrased slot before it becomes a label; a failing pair is repaired through its certificate or
   withheld on that target. **Shares its harness with GAP-M2-008's re-elaboration.**
6. **Supply bounds `p`.** A certificate is reusable across every example citing its premise, so the
   reachable rate is **citation-weighted certificate coverage** — measured first, `p` pre-registered
   against it. A nominal `p` above measured coverage is GAP-M2-004's arithmetic repeating.
7. **Name randomiser rules** — **MOVED to S8b** (2026-08-02): nothing about the randomiser needs
   the fork, so it lands with the pretraining corpus. `paraphrase.py` consumes it; see §S8b item 2
   for the rules, the S7c collision-universe correction, and the per-epoch knob.
8. **Retained checks:** hypothesis rejection (`… : False` from the slot's own binders,
   `nearmiss_inconsistent_max = 0`) and planted-negative rejection.

---

## S7c — the slot-scope measurement · Track B · probationary

**Builds.** `tools/measure/slot_closure.py` — a graph query over the pinned mathlib import graph
joined against env-names, deps_v3, hard_negatives and the bank; no REPL, no model; draws taken
through the real `PremisePools`. Fixture `tests/fixtures/slot_closure.json` (not a stage report —
S7c makes no stage claim). Authority: `config/gates.toml` `[S7c]`; commits `d08a6f1` → `b35244c`.

**The question GAP-M2-008's sample could not ask.** `goldhyp.py` bound gold deps only, so the
1,500-target sample carried **no distractor slots** — and gold deps sit inside their own target's
import closure by construction. Meanwhile an instance is verified in the TARGET's **header env**
(`verify.py`, `cache.env_for(target.header)`) while the bank renders in **root `import Mathlib`
scope**. A premise declared outside the target's closure is not in that environment: a minted
witness is `unknown constant` and the instance dies; a binder is weaker but not safe, since the
slot's *type* still has to elaborate there.

**Measured (node1, 5,000 targets, `[m]`, laptop corroboration within 0.004 on every tier):**

| tier | witness resolvable (minted) | type resolvable (hypothesis) |
|---|---|---|
| gold (control) | 0.9977 | 0.9869 |
| sibling | 0.9974 | 0.9778 |
| retrieval_hard | 0.6486 | 0.7444 |
| random | 0.1794 | 0.2726 |

At K=64 under the (0.10, 0.25, 0.65) endpoint: P(all slots usable) **2.4e-13** minted, **7.9e-10**
hypothesis `[d]`. The committed sibling figure is a module-granularity artifact — the verifier's
env is the file *cut at the target*, so a below-target sibling is dead; `slot_closure.py` carries
the position-aware filter.

**The scope options, each priced:**

- **verify under `import Mathlib`** — dead three ways: statements elaborate in root scope at
  ~2.5%; and 24.2% of corpus theorems are `@[simp]`, so `by simp` closes them name-free, which
  corrupts R4 itself.
- **in-closure filtered draw (Option 2)** — fails `slot_closure_per_example_usable_frac_min =
  0.99` on **both** substrates: minted_full **0.947006**, hypothesis_full **0.952118**,
  full-population `[m]` node1. Residue fully attributed: 1.1% bank coverage, 3.7 pts root-scope
  type identifiers the target env cannot name, 1.5 pts witness closure, 0.8% position-impossible
  dep records. And the realised mixture collapses to 0.146/0.244/0.610 — an in-closure BM25
  re-rank at depth ≥ 64 is a *precondition* of this option, not an optimisation.
- **per-instance synthesized headers** — unmeasured.

**Gate shape.** Two gated keys only: the instrument's control
(`slot_closure_gold_witness_frac_min`, PASSING at 0.9977 — gold must resolve or the script is
reading its own bug) and the sufficiency-derived requirement
(`slot_closure_per_example_usable_frac_min = 0.99` — an example whose slot cannot be *named* in
the verifier's scope is GAP-M2-001's missing-slot argument again). Findings stay report-only:
gating a number the phase just learned is the move WR-20 refuses.

**Byproducts that outlive the probation:** S3's deps contain **position-impossible entries** — 958
targets citing themselves, 135 citing a below-target own-module premise — shipping as corpus slots
today (S8b filters them); the axiom hazard is measured to **zero** (all 110,181 cited premises rest
on `{propext, Classical.choice, Quot.sound}`, no `sorryAx`); and the collision gate's true universe
is corrected (the 130,180 ambient names own 45% of root names ≤ 4 chars — instance-killers under
minting, silent shadows under binders; the randomiser's collision check must include them).

---

## S8b — the pretraining corpus freeze · Track A · **BUILT 2026-08-02**

**Builds.** The S6/S8 re-entry executed as one stage: `build.py` + `assemble.py` changes, the name
randomiser, `$data_root/shards/corpus_v2`, regenerated `batch_golden.npz` and fixtures
(`make fixtures-review --accept`). **Lean-free by construction** — nothing in this stage spawns a
REPL; every input (S2 records, deps_v3, the rendered bank, BM25 pools) is already on disk.

**Why it exists.** The 2026-08-02 reorganisation: everything the fork blocks binds the *verifier's*
corpus, not the trainer's. This stage freezes the corpus the pretraining runs consume, so P4/P5
and the multi-day pilot + AR runs proceed while Track B decides scope and substrate.

**Contents — each item's authority named:**

1. **The 3-tier mixture schema major bump.** `DISTRACTOR_TIERS` 4 → 3, endpoint
   `[0.10, 0.25, 0.65]` (pre-registered in `[S7b]`), readers refuse v1 shards — the versioning
   rule as written. The mixture gate re-measures against the new endpoint; GAP-M2-005's
   supersession is evidence, not a pass.
2. **Randomised slot names become real data.** The decided default (2026-08-01), moved here from
   `paraphrase.py`'s commit because nothing about it needs the fork: un-dotted, no Lean keywords,
   alphabet inside the tokenizer's 456 codepoints, collision-free against the **489k-name universe
   including the 130,180 ambient names** (S7c's correction), no shadowing, morphology matched to
   the cited-name population **7.35% suffixed** (GAP-M2-003's surviving constraint) — each a unit
   test or a committed probe (`4291a6b`/`cb75deb`), not prose. **The per-epoch re-randomisation
   knob is decided and recorded here** — recommendation: fixed per example, because per-epoch
   re-drawing changes what "repeated data" means and C2's repetition argument must stay clean.
3. **The position-impossible dep filter.** Self-citing targets and below-target own-module cites
   (958 + 135, S7c) are S3 resolver defects and do not ship in `corpus_v2`. Graph-level,
   position-aware, no REPL.
4. **The GAP-M2-001 bank join, DECIDED (2026-08-02) — the join stands and `Lp` moves to 80.**
   Joining recovers ~34,836 dropped blocks (~22% more examples — §7.2's data ceiling moves the
   right way) at the cost of a mixed SOURCE/pp_type slot surface. The arbiter was
   `premise_under_lp_frac ≥ 0.90` **on the mixed population**, and it measured **0.8994 at
   `Lp` = 64** — a miss by 0.0006 — so the pre-registered ladder took the next rung: **80, at
   0.9439** (0.9674 citation-weighted). 110,116 of 110,181 cited premises, 100,853 SOURCE +
   9,263 bank, the randomised name charged at `NAME_LP` = 8 `[m]`. Encoder cost 4,224 → 5,248
   tokens/example, and this is the `Lp` P4 re-pins §5.4 against.
5. **What does not change:** slot text stays SOURCE-rendered; draws stay **unfiltered** (the
   byte-stable default path `b35244c` re-derived unchanged — the in-closure filter is Track B's);
   splits stay byte-identical through `scmd.tok.split.seed0_split`; sufficiency 1.0 and zero
   leakage re-assert on `corpus_v2`.

**What this stage must NOT do:** write `paraphrase.py`; take the scope or substrate decision;
apply the in-closure filter; touch `verify.py` or anything in M1. Any of these appearing in the
S8b commit is scope creep into a maintainer decision.

**Gates: `[S8b]` lands in `gates.toml` before the code.** The block pre-registers: `sufficiency_frac
= 1.0` and `leakage_count_max = 0` (unchanged, re-measured); `mixture_realised` within 3σ of the
3-tier endpoint, **gated** this time; `name_collision_max = 0` over the full 489k universe;
the randomiser suffix-fraction band around 0.0735; `position_impossible_dep_count = 0`;
`premise_under_lp_frac_min = 0.90` on the mixed population; and the S8 re-measures
(`slot_chi2`, `k_freq_maxdev`, `dataloader_ex_per_s`) against `corpus_v2`. Report:
`reports/S8b-M2-dataset.md`; the shard rebuild runs on node1 (`make shards`).

**Outcome: S8b lands RED on two rows, both of them corpus properties and neither of them
repaired.** Every other row passed — sufficiency 1.0, zero leakage, `position_impossible_dep_count`
0, zero name collisions, morphology inside both bands, `slot_chi2` 51.63 of 111.9, dataloader
1,269.8 ex/s of 707.4, and the `Lp` ladder resolving to 80. The two that fired:

- **`assemble.k_freq_maxdev` 0.012705 against 0.0041 — GAP-M2-011.** The gate reads the REALISED
  arity distribution, which §3's sufficiency guarantee makes non-uniform by design; `choose_k`
  alone, which is what §7.1's `K ~ U{8,16,32,64}` claims, is 0.000545.
  **The realised law is a closed form, derived at P4's entry** (`[S8b]` §1b.1, whitepaper §7.1):
  with `a = P(|gold| ≤ 8)` and so on, `P(8) = a/4`, `P(16) = (a+2b)/4`, `P(32) = (a+b+3c)/4`,
  `P(64) = (1+3d)/4`, so the deviation is fixed by the gold-size tail alone. It predicts corpus_v2's
  0.012705 to **0.000092** and corpus_v1's committed 0.003869 to **4e-6** — which shows S8's green
  was the pre-join tail (`P(>8) = 0.015462`), not the gate working, since 0.0041 requires
  `P(>8) < 0.0164` and the bank join raised it 3.26×. `assemble.k_freq_vs_predicted_maxdev` is
  pre-registered at the same 0.0041 against that law and tests the sampler, the raise path and the
  tail together.
- **`assemble.tier_mix_maxdev` 0.0390 against 0.0041 — GAP-M2-012.** (0.0562 before P4's entry
  repaired the module lookup; the committed report reads **0.0390** and prose quoting 0.0562 as
  current is stale.) The `sibling` tier cannot be filled: realised **0.211033** against a nominal
  0.25. The sampler asks for 0.250196 and the corpus cannot answer. Measured under every legal
  reading of §7.1's "same file / same namespace" (`tools/measure/sibling_supply.py`, `[m]` node1):
  the ceiling is 0.203288 as shipped before the repair, 0.222107 with the target's real module,
  0.233219 with the two unioned — **no rule clears the bound**, the widest leaving a floor of
  0.016977. This is the firing `[S8b]`'s own block predicted in advance: "a firing here means a POOL
  could not supply the mixture, which is a fact about mathlib".
  **The root cause is a §7.1 specification defect, not a fact about mathlib alone**: the mixture is
  specified as a *fraction of K* while `sibling`'s pool is one file and does not grow with K — and
  §7.1 defines the tier twice, as that locality predicate and as DPR's unbounded
  gold-of-other-queries. `[S8b].sibling_scope_ladder` pre-registers the rungs
  (`file` → `file_or_namespace` → `import_nbhd_d1` → `cited_universe`) and the arbiter, so the
  choice is made by rule. Full treatment: `references/lean/notes/library-structure.md`.

Neither bar is moved and neither gated row is swapped for the passing row beside it — both would be
choosing after seeing the result, and S7's committed-RED row is the precedent. **Both re-decide at
P4's entry**, where the arity distribution is being pinned anyway: they are one decision surface,
since each is a consequence of K=64 being large relative to what one mathlib file holds.

---

## S8 — per-epoch assembler, dataset, ablation wrappers

**Builds.** `distractors.py`, `assemble.py`, `dataset.py`, `ablate.py`.

**Status: committed green at `eb55806`.**

`__getitem__` pure in `(seed, epoch, example_id)` — epoch 37 built alone equals epoch 37 built in
sequence over 200 examples. Gold slot uniformity passes (worst χ² 57.0 of 111.9). `K ~ U{8,16,32,64}`
passes at 0.003869, and **the deviation is not the sampler**: `choose_k` alone is 0.000345 (0.32σ)
and the rest is §3's sufficiency guarantee raising `K` for gold sets that do not fit the draw —
which the report separates. Curriculum exact at both endpoints. Dataloader **1050.7 ex/s** with 6
workers against a floor of 707.4. `DepsRemoved` default off. `batch_golden.npz` committed and
*rebuilt from the shard* by the `measure` tier, not compared to itself.

One gate failed: **realised mixture within 3σ of nominal** — GAP-M2-005, max deviation 0.2618 on the
withdrawn tier, an artefact of the same construction.

**The re-entry executes inside S8b** (2026-08-02 reorganisation — it no longer waits on S7b): the
3-tier mixture is a schema major bump, so the shard, `batch_golden.npz` and the fixtures regenerate
(`make fixtures-review --accept`), and the mixture gate is re-measured **gated** against the new
endpoint. **GAP-M2-005's supersession is evidence, not a pass.**

**Ablation wrappers** `DepsRemoved` / `BaseShuffled` / `OpaqueNames` / `GoldOnly` exist so that no
model code is ablation-aware. Note that under the redesign `OpaqueNames` inverts: randomised names
are the *default*, so the informative arm is **real names**.

---

## Gaps that are superseded, not closed

**GAP-M2-004** (`per_example` 1.776), **GAP-M2-005** (realised mixture off by 0.2618) and
**GAP-M2-003** (mutant names 82.9% suffixed) are `superseded-at-S7b` — **not closed** (nothing was
repaired) and **not dropped** (they are the evidence the redesign rests on).

GAP-M2-003 is moot twice over — the tier is withdrawn *and* every slot name is randomised — but its
surviving constraint is recorded in its supersession prose and **binds the new randomiser**: the
generated suffix distribution must match the cited-premise population (7.35% suffixed), or the
suffix becomes the tell with the opposite sign.

The 109 MB bank is **kept**, for the same reason: it cost 69.7 REPL-hours, it is the evidence the
argument rests on, and its equivalent pairs are the paraphrase tier's raw material.

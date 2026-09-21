# The gold-control ceiling: ~6% of corpus_v2 rows have an incomplete `BASE`

**Status: analysis-grade, not yet a gate row and not yet a gap ledger entry.** Measured 2026-08-21
on node1 from artifacts already on disk; every figure below is **[m]** and re-derivable with the
commands in the last section. Written for the **corpus_v4 thread** — the design consequence is in
§5 and it binds on how v4 builds `BASE`, not on how v3 was frozen.

## 1. The observation

`s16-pass1 --gold-control` replaces the sampler with `_GoldSampler`, the identity on
`batch["proof"]` (`scmd/eval/cli.py:429`). The model generates nothing; the harness is handed the
**known-correct mathlib proof** and asked to carry it through `render_candidate` → `lean_verifier`
→ scoring. The code states the contract:

> GOLD CONTROL: the sampler is replaced by the gold proof block. A pass@1 below 1.0 here is a
> defect in the harness, not in the checkpoint.

It never reaches 1.0. Every gold-control on disk:

| artifact | run | pass@1 | verified |
|---|---|---:|---|
| `s16_v1/pass1-gold-control.json` | `s16-scmd-lr3e4` (pilot) | 0.915 | 366/400 |
| `s27_v1/gold-control-pilot.json` | `s27-pilot40m-smoke` | 0.915 | 366/400 |
| `s27_v1/gold-control-main.json` | `s27-main150m-smoke` | 0.920 | 368/400 |
| `s18_v1/gold-control/` | `s18-main150m` under `main150m.toml` | **0.300** | 120/400 |
| `s18_v1/gold-control-shardvocab/` | same checkpoint, shard's vocab | 0.915 | 366/400 |
| `s29_v1/gold-control.json` | `s29-main150m` | 0.920 | 368/400 |

(The 0.300 row is GAP-RUNS-016 and is *not* what this note is about — same checkpoint, one changed
field, `render_errors = 0` in both, so the mis-paired decode turned 194 correct gold proofs into
plausible-looking wrong ones. It is included because it is the reason the control exists.)

## 2. The failures are deterministic, not noise

Comparing the failing-target sets across the four healthy runs — two model tiers (47M / 145M), two
vocabularies (ms16k / ms32k), three checkpoints:

```
s27-pilot    17 failing targets   pass@1 0.915
s27-main     16                   pass@1 0.920
s18-shardv   17                   pass@1 0.915
s29-main     16                   pass@1 0.920

fail in ALL four: 16      fail in >=1: 17      stable 16/17 = 0.941
```

One target flickers (`MvPolynomial.esymmAlgHom_fin_surjective`); the other sixteen fail every time.
The model contributes nothing, so this is a fixed property of those corpus rows and of the
verification path — not sampling variance and not GAP-M7-008 host nondeterminism.

## 3. What each failure actually is

| target | class | status | what is missing / what Lean said |
|---|---|---|---|
| `Algebra.IsStandardOpenImmersion.inst` | BASE | inadmissible | `Function.bijective_id`, `IsLocalization.away_of_isUnit_of_bijective`, `isUnit_one` |
| `AlgebraicGeometry.PresheafedSpace.instHasColimitsOfShape` | BASE | inadmissible | `AlgebraicGeometry.PresheafedSpace.colimitCocone`, `AlgebraicGeometry.PresheafedSpace.colimitCoconeIsColimit` |
| `CategoryTheory.CartesianMonoidalCategory.associator_hom…` | BASE | inadmissible **(Lean ACCEPTS)** | `CategoryTheory.MonoidalCategory.whiskerLeft_comp_assoc`, `CategoryTheory.MonoidalCategory.whiskerLeft_rightUnitor`, `CategoryTheory.MonoidalCategory.whiskerLeft_rightUnitor_assoc` |
| `CategoryTheory.InjectiveResolution.isoRightDerivedObj_i…` | BASE | inadmissible | `CategoryTheory.Category.assoc`, `CategoryTheory.Category.comp_id` |
| `CategoryTheory.instIsIsoFunctorToRightDerivedZero` | BASE | inadmissible | `CategoryTheory.NatIso.isIso_of_isIso_app` |
| `FirstOrder.Language.age.fg_substructure` | BASE | inadmissible | `FirstOrder.Language.Substructure.subtype` |
| `FirstOrder.Language.simpleGraph_model` | BASE | inadmissible | `FirstOrder.Language.Theory.simpleGraph_model_iff` |
| `IsNonarchimedeanLocalField.instFiniteResidueFieldSubtyp…` | BASE | inadmissible | `CompactSpace`, `IsTopologicalAddGroup.rightUniformSpace`, `MonoidWithZeroHom.ValueGroup₀.embedding` +5 more |
| `Module.FinitePresentation.prod` | BASE | inadmissible | `LinearEquiv.ofInjective`, `LinearMap.fst_surjective`, `LinearMap.inr` +3 more |
| `ProbabilityTheory.Kernel.instIsMarkovKernelSectLOfProd` | BASE | inadmissible **(Lean ACCEPTS)** | `ProbabilityTheory.Kernel.sectL` |
| `ProbabilityTheory.Kernel.instIsZeroOrMarkovKernelSectRO…` | BASE | inadmissible **(Lean ACCEPTS)** | `ProbabilityTheory.Kernel.sectR` |
| `Set.PiSetCoe.canLift'` | BASE | inadmissible | `Set.PiSetCoe.canLift` |
| `borel_eq_generateFrom_isClosed` | M1-elab | incorrect | `Application type mismatch: The argument   TopologicalSpace.generateFro` |
| `MvPolynomial.esymmAlgHom_fin_surjective` | M1-name | incorrect | `Unknown constant `MvPolynomial.R`` |
| `Nat.size_le` | M4-label | incorrect | `Invalid alternative name `Nat.bit`: Expected `bit`` |
| `borel_eq_generateFrom_of_subbasis` | M4-label | incorrect | `Invalid alternative name `TopologicalSpace.GenerateOpen.basic`: Expect` |
| `Finset.truncatedInf_union_left` | S2-ctx | error | `header env: header env reported errors: [{'severity': 'error', 'pos': ` |


## 4. Attribution

**12 of 17 — `BASE` incompleteness. This one is the corpus.** The gold proof cites constants the
extractor never put in `BASE`. Three are stamped `correct_but_inadmissible`: Lean accepts the
proof and the admissibility rule rejects it.

Read the names. `.inst`, `instHasColimitsOfShape`, `instIsIsoFunctorToRightDerivedZero`,
`instIsMarkovKernelSectLOfProd` — **instance declarations**, and what is missing is what typeclass
resolution and category-theory automation pull in (`Category.assoc`, `Category.comp_id`,
`CompactSpace`, `Valued.v`). This is the documented divergence between `deps` (source-level, what
S3 extracts) and `usedConstants` (elaboration-level, what the verifier charges) — the same
mechanism as R7 and the 97,393-lemma default simp set.

**Rate: 12/200 = 6.0%, Wilson 95% CI [3.0%, 9.7%].**

**5 of 17 — not the corpus.** Two are **GAP-M4-001's still-open named residuals** verbatim
(`Invalid alternative name`, a case-alternative label expanded to its full name; the entry is
`fix-implemented-at-S7b` with the `term_spans` offsets pass still owed). One is a section variable
rendered into its namespace, one an unsolved metavariable, one a header env from S2's known
177-file non-elaborating population.

## 5. THE POINT FOR CORPUS_V4: `sufficiency = 1.0` cannot see this

`sufficiency_violations` (`scmd/data/build.py:474`) compares **slot count to dep count** — "every
dep the extractor found got a slot". It re-reads the shard rather than trusting the builder's
memory, which is good discipline, but the question it asks is answerable only in the *extractor's
own terms*. It is 1.0 substantially by construction.

The gold-control asks a **strictly stronger** question the build's check cannot pose: *is every
constant the verifier charges present in `BASE`?* On ~6% of rows the answer is no. The two are not
in contradiction and both are honestly measured — but a corpus can be green on `sufficiency` and
still ship rows no rule-abiding model can solve.

**What v4 should consider:**

1. **Make the gold-control an admission criterion, not a post-hoc probe.** A row whose own gold
   proof is inadmissible is unwinnable. It can be detected at build time by charging
   `usedConstants` against `BASE` rather than only counting slots.
2. **Decide the instance/automation question explicitly.** Either widen `BASE` to include what
   elaboration charges (larger K, and `BASE` stops being "the source-level dependency set"), or
   widen the *ambient* set A to absorb typeclass-resolution constants, or exclude instance
   declarations as TARGETs. All three are defensible; picking by accident is not.
3. **Pre-register the rate.** v3 froze without measuring it. Whatever v4's number is, it should be
   a declared row with a bound, because it is a **floor on every pass@k the corpus can ever
   report**.

## 5b. THE TWO SCREENS ARE DISJOINT, AND THAT IS WHY THEY COMPOSE

Established 2026-08-21, after this note was first written, jointly with the corpus_v4 thread and
re-derived independently by both of us. Cross-cutting the 17 failures above against GAP-M7-007's
53 **ambient-reachable** targets (`tests/fixtures/ambient_baseline.json`'s `reachable_decls` — the
rows a ZERO-PARAMETER one-word-tactic policy closes):

```
universe                    200
ambient-reachable            53
gold-control failures        17   (12 of them BASE-incomplete)
OVERLAP                       0
expected if independent    4.50
P(overlap = 0)           0.0041   hypergeometric, N=200 K=53 n=17
```

Against s29's 16-failure set the same holds: overlap 0, expected 4.24, P = 0.0058. **The pinned 200
partition cleanly into 53 ambient-trivial + 17 unwinnable + 130 informative, with no row in both
pathologies.** The mechanism is explicable rather than lucky: ambient-reachable targets are the ones
a one-word tactic closes, so their goals are simple and their gold proofs do not lean on typeclass
machinery, while the failures here are instance declarations where elaboration charges what
source-level extraction never saw. Two different tails of one distribution.

**Consequence, and it is stronger than either finding alone.** Because the two screens do not
overlap they COMPOSE rather than compete, so the usable evaluation universe is **130/200 = 65%**,
not 200 minus one screen. A v4 admission rule applying both removes 35% of the pinned set — a
number to pre-register, not to discover after the shard exists.

**Which figure to hedge:** 130 is a COUNT of a partition — arithmetic on two measured sets,
`200 - |53 ∪ 17|` with the union disjoint — and carries no CI. §4's 6.0% is a RATE estimated from
12 of 200 and carries Wilson [3.0%, 9.7%]. Hedge the rate, not the count.

**S29 CONFIRMED THE 17 ARE UNWINNABLE IN FACT.** Its terminal checkpoint drew 102,400 candidates
over these 200 targets (256 draws × 2 variants). On the 17 the score is **0.0000 at pass@1,
pass@32 and pass@128, both variants, not one success** — while on the 130 informative rows it
reaches 0.1345 (C1) and ever-solves 19. A target whose own gold proof is inadmissible is not merely
inadmissible in principle.

## 5c. A RELATED HOLE IN THE IDENTITY MACHINERY (not corpus — recorded so a v4 touching `A` knows)

`AmbientTheory.digest` (`scmd/lean/ambient.py:191`) is content-addressed over all five declared
sets and is test-pinned at `0d7206a64be4000c`. But `corpus_id` folds the **integer** from
`ambient_version_of(premise_prefixes)` (`:112`), which is `1` unless the *module-prefix tuple*
changes. Four of the five sets therefore move the digest while every `corpus_id` still claims
version 1:

| widen | digest | `ambient_version` |
|---|---|---|
| *(pinned default)* | `0d7206a64be4000c` | 1 |
| `automation` | moved — value depends on the mutation | **1** |
| `structural` | moved — value depends on the mutation | **1** |
| `keywords` | moved — value depends on the mutation | **1** |
| `axioms` | moved — value depends on the mutation | **1** |
| `premise_module_prefixes` + `"Batteries."` | `69fa93c8c75274c5` | **2** |

Only the prefix row's literal is quotable: it reproduced byte-identically across two independent
sessions. The other four are **mutation-dependent** — the same field with three different probe
strings gives three different digests, all correct — so printing them as constants invites a false
refutation.

Not an active bug: the digest test goes red, which is the guard working. But **the strong guard is
the one that does not travel in the published identity and the weak one is the one that does**, and
whoever re-pins the digest to proceed has nothing stopping the `corpus_id` from recording version 1.

This also bounds §5's fork. Option 2 — *widen A to absorb typeclass constants* — is not merely
expensive, it is **not expressible**: ambience is decided by `is_ambient_module(module)` =
`not module.startswith(premise_module_prefixes)`, a module-prefix test, and every constant the
failures charge (`Category.assoc`, `Category.comp_id`, `CompactSpace`, `Valued.v`) lives inside
`Mathlib.`. There is no constant-set field. Saying it requires ADDING one, which moves the pinned
digest — the different-task bump by another door. Options 1 and 3 preserve `ambient_version = 1`
and stay comparable; option 2 does not. Two implementable branches plus one that needs a schema
change first, not three peers.

## 6. Direction of the bias

Toward harder, not easier. An unwinnable row depresses pass@k uniformly across arms, so it is a
floor rather than an inflation, and it cancels in the discordant cells of a paired comparison
(R4-style contrasts are unaffected). What it corrupts is any **absolute** claim: quoting a pass@k
against an implicit ceiling of 1.00 overstates the shortfall by ~8 points. The S29 campaign's
numbers should be read against **0.92**.

## 7. Re-derivation

```bash
# the six gold-control artifacts
ls /data/scmd/data/{s16_v1/pass1-gold-control.json,s27_v1/gold-control-*.json,\
s18_v1/gold-control*/pass1-gold-control.json,s29_v1/gold-control.json}

# stability across runs + per-failure classification (reads `per_target` and `failures`)
python - <<'EOF'
import json
F={k:json.load(open(v)) for k,v in {
 "s27-pilot":"/data/scmd/data/s27_v1/gold-control-pilot.json",
 "s27-main":"/data/scmd/data/s27_v1/gold-control-main.json",
 "s18-shardv":"/data/scmd/data/s18_v1/gold-control-shardvocab/pass1-gold-control.json",
 "s29-main":"/data/scmd/data/s29_v1/gold-control.json"}.items()}
S={k:{t[0] for t in d["per_target"] if t[2]==0} for k,d in F.items()}
i=set.intersection(*S.values()); u=set.union(*S.values())
print(len(i), len(u), len(i)/len(u))
EOF

# `failures` (with `outside_base` per candidate) is on the S16 payload only:
python -c "import json;d=json.load(open('/data/scmd/data/s16_v1/pass1-gold-control.json'));\
print(len({f['decl'] for f in d['failures']}))"
```

Note `pass1_payload` writes `held_out: False` as a **hardcoded literal** on this path
(`scmd/eval/cli.py:647`; the S17 path at `:890` passes `True`). It dates from when GAP-RUNS-004 was
open. That gap has closed — S29's training set is the 169,166-row three-way intersection and
**0 of the 200 eval targets are in it**, checked — so the field currently misreports. Separate
finding, recorded here so it is not rediscovered.

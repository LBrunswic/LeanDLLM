# The error model of logit estimation — main-150M against pilot-40M

**2026-08-24 · node1 · theory + pre-registration, not evidence.** Nothing here satisfies a
`required_measurement`. Companion to `doc/theory-superposition-demasking.md`, which prices what
*mode superposition* costs a parallel commit and leaves open the question this document answers:
**how much of the entropy the sampler sees is the data's, and how much is the model's own
estimation error.** §5's register is dated before any number exists, per the house rule that made
`[S8b]`'s `Lp` decision a rule rather than a preference.

Written while `bh-main-heldout` runs; the instruments named in §6 are queued behind it.

---

## 0 · The question, and why this model can answer it

The maintainer's question (2026-08-23): *what is the error model of the logit estimation, for main
and for pilot — give ourselves an error model, build estimators, apply them, get a precise answer.*

The reason it is answerable **without a ground-truth distribution** is a property of this
architecture that no document has yet used:

> `SCMD.decode(enc, y_noisy) -> (B, Ly, V+K)` (`scmd/model/scmd.py:657`) takes **no noise level**.
> There is no `t`, no timestep embedding, no `sigma` — `grep -n "t_emb\|timestep\|noise_level"
> scmd/model/*.py` returns nothing. The predictive distribution is a function of the **revealed set
> alone**.

Write `R` for a revealed context (a partially-filled proof block: every unmasked position with its
token) and `p̂(· | R)` for the model's per-position distribution at a masked position. Then `p̂` is a
family of conditionals indexed by `R`, and nothing else. Three consequences, all load-bearing:

1. **`t`-inconsistency is vacuous here and no instrument should be built for it.** In a
   time-conditioned MDLM the same `R` presented at two noise levels must give the same marginal —
   a free error probe. This model cannot fail that test because it cannot see `t`. Recording the
   non-result is the point: it is one estimator this project does *not* owe.
2. **The family `{p̂(· | R)}_R` is over-determined.** A joint distribution on the masked block has
   far fewer degrees of freedom than the conditionals the model can emit for every `R`. Over-
   determination is what makes an internal contradiction detectable, and a contradiction needs no
   labels. §3.1 is that estimator.
3. **The sampler's own operations are exactly conditioning operations.** Committing token `a` at
   position `i` *is* the map `R ↦ R ∪ {y_i = a}`. So the error functional below is measured on the
   contexts the sampler actually visits, not on a proxy.

---

## 1 · The decomposition

For a masked position `i` in context `R`, the model's logit vector is `ẑ_i(R)`, and

```
ẑ_i(R)  =  z*_i(R)  +  b(·)  +  ε_epi  +  ε_inc
            ↑           ↑        ↑         ↑
        the truth   systematic  parameter  internal
                      bias      noise     contradiction
```

| term | what it is | identified by | sign of what it means |
|---|---|---|---|
| `z*_i(R)` | the data's own conditional. Its entropy is **aleatoric** — genuine mode ambiguity, C1's `m` modes — and is **not error** | unobservable directly; bounded below by what survives §3 | high entropy here ⇒ serialization helps (superposition §2) |
| `b` | calibration bias: the map from stated probability to empirical frequency | gold-anchored reliability, §3.2 | a single scalar `τ*` fixes it if it is pure temperature |
| `ε_epi` | which parameters you happened to land on | the flat held-out basin as an ensemble, §3.3 | large ⇒ the run is under-determined by the data |
| `ε_inc` | the conditionals do not come from **any** joint | order-asymmetry, §3.1 | large ⇒ conditioning on the model's own commit injects error |

**These are not an ANOVA and the document does not pretend they are.** `z*` is never observed, so
the four terms are not a partition summing to a measured total. What each estimator delivers is a
*certificate* of its own term — §3.1 especially, which is exact — and the four are read side by
side. Claiming a decomposition of the total would be `doc/pass256-audit.md`'s Chao1 mistake in a
new costume.

---

## 2 · Why this is the ceiling question and not a side quest

`doc/ceiling-review-2026-08.md` left two rival explanations for main-150M buying nothing over
pilot-40M, and the family-E verdicts (2026-08-23) killed the schedule branch: complement pass@32
reads C1 0.096842, E1 0.096745, E2 0.096745, E3 0.096700, E4 0.096701 — flat to five decimals, and
`E1 ≡ E2` in outcome (7.48% of candidate texts differ; **not one of the differing candidates
verifies under either arm**). That is the superposition register's **P-8 antecedent** half-fired.

But the same table says something the register did not predict: **on the pilot, order matters and
on main it does not.** Pilot complement pass@32: C1 0.105123, E1 = E2 0.099597, E3 0.107263,
E4 0.110833. The positional prefix beats the confidence prefix by 1.1 pp on the 40M model and by
0.000 pp on the 145M one.

The decomposition explains that in one line if — and only if — `ε_inc` is larger on main:
**serialization can only help a model whose conditionals cohere.** Conditioning on your own commit
is worth doing when `p̂(· | R ∪ commit)` is a better estimate than `p̂(· | R)`; if the conditionals
are mutually contradictory, the commit moves you to a context where the model is differently wrong,
and the gain cancels. That is a *prediction*, registered in §5 before the numbers, and it is
falsifiable in the cheapest possible way: if `A` (§3.1) comes back equal on the two tiers, this
explanation is dead and the ceiling reverts to data/objective.

---

## 3 · The estimators

### 3.1 The order-asymmetry functional `A` — a label-free certificate of estimation error

Let `R` be a context and `i ≠ j` two masked positions. Define the two order-implied joints on the
pair:

```
J_{i→j}(a,b) = p̂(y_i = a | R) · p̂(y_j = b | R ∪ {y_i = a})
J_{j→i}(a,b) = p̂(y_j = b | R) · p̂(y_i = a | R ∪ {y_j = b})
```

Each sums to 1 exactly: `Σ_{a,b} J_{i→j} = Σ_a p̂(a|R) Σ_b p̂(b|R,a) = Σ_a p̂(a|R) = 1`.

**Proposition 3.1.** *If there exists a single joint `Q` on the masked block with
`p̂(y_i | S) = Q(y_i | y_S)` for every context `S` and position `i` — call such a model
**consistent** — then `J_{i→j} = J_{j→i} = Q(y_i, y_j | R)` for every `R, i, j`.*

*Proof.* `J_{i→j}(a,b) = Q(y_i=a | y_R) · Q(y_j=b | y_R, y_i=a) = Q(y_i=a, y_j=b | y_R)` by the
chain rule; the other order gives the same object by the chain rule taken the other way. ∎

Define **`A_ij(R) := JS(J_{i→j} ‖ J_{j→i}) ≥ 0`** (Jensen–Shannon, bounded, symmetric, in nats).

> **`A > 0` certifies estimation error, and no distribution over proofs — however multimodal, however
> heavy-tailed, however many modes `m` — can produce it.** Aleatoric ambiguity is invisible to `A`:
> it enters both orders identically and cancels. This is the property that makes `A` the right
> object for the maintainer's question, because it separates *the model is uncertain* from *the
> model is incoherent*, which every entropy-based marker in `theory-superposition-demasking.md` §5
> necessarily conflates.

Two honesties, stated rather than discovered later:

* **`A = 0` does not certify correctness.** A model can be perfectly consistent with the *wrong*
  joint. `A` is a one-sided certificate; §3.2 is the arm that faces the data.
* **The support is truncated and the truncation is reported.** Conditioning on every `a ∈ V+K` is
  32,832 forwards per position. The instrument conditions on the **top-`κ`** tokens of `p̂(·|R)` at
  each of `i` and `j` (default `κ = 8`), renormalises both orders on the same `κ × κ` support, and
  reports the covered mass `Σ_{a ∈ top-κ} p̂(a|R)` per pair. `A` on a truncated support is a lower
  bound on the untruncated `A` only when the truncation is order-symmetric, which this one is by
  construction; the covered mass is what says whether the bound is tight.

**Normalisation, and the quantity the sampler actually cares about.** A parallel commit of `{i, j}`
draws from the product `p̂(·|R) ⊗ p̂(·|R)`; a sequential commit draws from a chain-rule joint. The
gap is priced by the model's own estimated dependence

```
I_ij(R) := KL( J̄ ‖ J̄_i ⊗ J̄_j ),   J̄ := ½(J_{i→j} + J_{j→i})
```

so the reported headline is the pair `(A_ij, I_ij)` and the ratio `A_ij / (A_ij + I_ij)` — **the
fraction of the apparent coupling at a glob that is contradiction rather than structure.** This is
the number that decides whether the E family was ever able to work.

**Sampling design.** Contexts `R` are drawn from real trajectories (the sampler run with the
campaign's own variant and seed, snapshotted at `s ∈ {2, 8, 16, 24}` of 32 steps), not from random
masking, because the error that matters is the error on the manifold the sampler visits. Pairs are
drawn from the **eligible** set (`masked & isfinite(rank)`), preferentially co-committed pairs —
those a parallel glob would take together — with a uniform-pair control arm so the selection is
readable. Targets cluster by mathlib file (`card2020power`), so intervals are per-target block
bootstrap, never raw counts.

### 3.2 Calibration `b` — gold-anchored, with its bias stated

Mask a random `ρ`-fraction of a held-out gold proof, read `p̂` at the masked gold positions, bin by
stated probability, and compare to empirical frequency. Report **ECE**, the reliability curve, and
the single temperature `τ*` minimising NLL on a fitting half with the curve re-read on the other.

**The bias is structural and is not fixable by binning:** the gold proof is *one* mode of `m`, so a
confident prediction of a different *valid* token counts as a miss. Measured ECE is therefore an
**upper** bound on true miscalibration, and the arm is read two ways — over all masked gold
positions, and restricted to the low-entropy subset (`H(p̂) < 0.2` nats), where `m = 1` is nearly
forced and the bound is nearly tight. A tier comparison is legitimate on either subset because the
bias is common to both tiers by construction (same targets, same gold, same masking seed).

### 3.3 Epistemic variance `ε_epi` — the flat basin is an ensemble nobody has spent

`ceiling_v1/heldout-s29.json`: main's union NELBO over epochs 66–71 reads
0.260448, 0.260371, 0.260458, 0.260359, 0.260328, 0.260372 — a spread of **1.3 × 10⁻⁴ against a
per-chunk SE of 5.7 × 10⁻³**. Six checkpoints statistically indistinguishable on the objective, all
already on disk. Treat them as draws from the posterior over parameters given the data and read the
**disagreement of their predictive distributions** on identical `(R, i)`:

```
D_epi(R,i) := mean_{c<c'} JS( p̂_c(· | R) ‖ p̂_{c'}(· | R) )      over the basin's checkpoints
```

Pilot's basin around ep 88 (terminal overshoot only **+0.71%**) supplies the matched arm.

**This is a lower bound and the reason is EMA.** Checkpoints one epoch apart share most of their
exponential-moving-average horizon, so they are far from independent draws; `D_epi` measured this
way under-states the true parameter noise. It is still the right comparison **between tiers**,
because both are EMA'd by the same rule at the same cadence.

### 3.4 What is deliberately not estimated

The aleatoric term. `H(p̂(·|R))` is observable and `H(z*(·|R))` is not, and no combination of the
three arms above recovers the difference — the honest statement is `H(p̂) ≥ (what is real)` with
`A` and `D_epi` as two independent floors on the gap. `theory-superposition-demasking.md` §4.4's
`m̂` routes are the other half of this and remain the highest-leverage missing measurement.

---

## 4 · What each outcome would mean

| pattern | reading |
|---|---|
| `A` large and larger on main | the ceiling is **incoherent conditionals**. Explains the E family's null on main and its success on pilot in one mechanism. Repair is training-side (consistency regularisation, loop/refinement à la `lee2026loopmdm`), not schedule-side |
| `A` small on both, ECE large and worse on main | the ceiling is **fit**: main is over-trained on 21.2M tokens × 100 epochs (its +4.38% overshoot against pilot's +0.71% already says so) and the repair is data or early stopping |
| `A` small, ECE comparable, `D_epi` large | the run is **under-determined**; seeds/ensembling would move the number and a single arm was never going to decide anything |
| all three small | the logits are fine and the ceiling is **the objective or the corpus** — `ceiling-review` §1.3, and the schedule family closes for good |

---

## 5 · Predictions register — dated 2026-08-24, before any `A`, ECE or `D_epi` exists

| id | prediction | deciding artifact |
|---|---|---|
| L-1 | `A > 0` materially on both tiers: these conditionals come from no joint. Concretely mean `A ≥ 0.02` nats on co-committed pairs at step 8 | `ceiling_v1/logit-error-{s29,s17}.json` |
| L-2 | **`A` is larger on main than on pilot**, per-target paired, on matched contexts and matched pairs. This is §2's mechanism and the register's load-bearing row | the same, paired bootstrap |
| L-3 | `A/(A+I)` exceeds ½ on main at the head of the proof (steps ≤ 8), i.e. most apparent coupling there is contradiction. If it is below ¼ on both tiers, L-2's mechanism is dead whatever L-2 reads | the same |
| L-4 | `A` grows with glob size / with step index early and falls late, tracking where `theory-superposition-demasking.md` §5's marker predicts incoherent commits | joined to `ceiling_v1/entropy-*.jsonl` by `ids_sha` |
| L-5 | Both tiers are **over**-confident (ECE with the reliability curve below the diagonal), main more so — the standard consequence of 100 epochs on 21.2M tokens | `logit-error-*.json` calibration block |
| L-6 | `D_epi ≪ A` on both tiers: the contradiction is a property of the fit, not of which checkpoint in the basin you took. If `D_epi ≈ A`, every single-checkpoint number in this project carries that much noise and the campaigns need ensembling | the basin arm |
| L-7 | Null outcome that closes the line: `A_main ≈ A_pilot` within the paired interval **and** `A/(A+I) < ¼`. Then §4 row 4 and the logit-error explanation is closed, not weakened | the same |

Power honesty: pairs are nested in targets and targets cluster by file; the register is scored on
the per-target paired bootstrap of the tier difference, not on the pooled mean of pairs, and the
pooled mean is reported only with its cluster-robust interval beside it.

---

## 6 · Instruments

| what | where | cost |
|---|---|---|
| `A`, `I`, ECE, `D_epi` | `tools/measure/logit_error.py` (new) | forward-only; `enc` computed once per target, only `decode` re-run per conditioning. ~17 decodes per pair at `κ = 8` |
| trajectory contexts | reuses `scmd.model.sample` with the campaign's variant + per-draw seed | shared code, so a context this measures is a context the sampler visits |
| the basin's checkpoints | already on disk: main 66–71, pilot around 88 | none |
| entropy trajectory join | `tools/measure/entropy_probe.py`, queued as `bh-ent-*` | ~40 min |

**Not a gated measurement, by construction**: the tool lives in `tools/measure/`, writes no
`measurements.json` and spawns no REPL, per the fence `sampler_screen.py`'s docstring sets out.

## 7 · Open, and honest about it

**The consistency identity of §3.1 is elementary but it is almost certainly not new**, and
`references/` has no note on the masked-LM conditional-inconsistency line (grep over
`references/notes/` for `inconsisten|pseudo-likelihood|MRF` returns nothing on point). Under this
project's citation hygiene a paraphrase-citation is worse than none, so nothing is cited here and
**a literature pass is owed** before any of this reaches `whitepaper.md` or a report — the claim to
check is whether the JS-asymmetry-between-conditioning-orders functional already has a name and a
measured scale in the MLM/MDLM literature.

## Re-derive

```bash
# the model takes no noise level — the fact §0 rests on
grep -n "def decode" -A 3 scmd/model/scmd.py
grep -rn "t_emb\|timestep\|noise_level\|sigma" scmd/model/*.py      # expect: nothing on point

# the flat basin §3.3 spends
python - <<'PY'
import json
c=sorted(json.load(open('/data/scmd/data/ceiling_v1/heldout-s29.json'))['checkpoints'],
         key=lambda r:r['step'])
for r in c:
    if 174000 <= r['step'] <= 188000:
        print(r['step'], round(r['populations']['union']['loss'], 6),
              round(r['populations']['union']['se_unpaired'], 6))
PY

# the family-E table §2 quotes
for d in e1-main e2-main e3-main e4-main e1-pilot e2-pilot e3-pilot e4-pilot; do
  python tools/measure/passk_strata.py --verdicts /data/scmd/data/ceiling_v1/$d/verdicts.jsonl \
      --ks 1,8,32 | tail -1
done
```

# S7b · M2 (dataset) — v1.2 distractors: hypothesis-style substrate, paraphrase-as-gold, randomised slot names

**Status: green** · evidence_id `7126cd2aaace35fd` · git `fccf6a802b3f` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: v1.2 distractors: hypothesis-style substrate, paraphrase-as-gold, randomised slot names

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 692 | 0 | 0 | 0 | 2.3 |
| cpu | 112 | 0 | 0 | 0 | 2.4 |
| lean | 98 | 0 | 0 | 0 | 574.5 |
| measure | 23 | 0 | 0 | 0 | 14.3 |
| **total** | **925** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean', 'measure']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu', 'lean', 'measure']` (declared `['unit', 'cpu', 'lean', 'measure']`)
- python 3.12.13 · Linux-7.0.0-28-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 659.8s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.9s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 11 fixture(s) hashed

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `hyp.standalone_frac` | 0.992639 | 0.99 | >= | hypo.jsonl over 110181 cited premises [hyperlolipop] | pass |
| `hyp.unparseable` | 0 | 0 | <= | accepted renderings carrying ⋯ or ✝ [hyperlolipop] | pass |
| `hyp.joint_frac` | 1.0 | 0.99 | >= | K=64 over 50 groups [hyperlolipop] | pass |
| `hyp.lp_at_gate` | 128 | report-only |  | ms16k, premise_under_lp_frac_min [hyperlolipop] | pass |
| `hyp.rung_mix` | {"root": 0.860309, "fix": 0.041117, "analyze": 0.050754, "analyzeI": 0.02412, "explicit": 0.023699} | report-only |  | fraction of accepted renderings per ladder rung [hyperlolipop] | pass |

## Open gaps

- **GAP-M2-008** (major) blocks ['S7b'] — A HYPOTHESIS CANNOT BE UNIVERSE-POLYMORPHIC, and the hypothesis-style substrate was chosen without this being on the list of costs. A universe parameter of a declaration is rigid inside that declaration's own body, where a global constant is instantiated freshly at every use site. Probed: the same identity function used at `Type 0` and at `Type 1` in one term elaborates cleanly as a global `def` (`K-a-global-premise-is-polymorphic`) and fails as a binder with `of sort 'Type scmd_u' but is expected to have type Type of sort 'Type 1'` (`K-hypothesis-universes-are-rigid`). So a target whose gold proof applies one premise at two different universes CANNOT BE EXPRESSED in hypothesis style at all — not rendered badly, not verified slowly: not expressible. `renumber_universes` does not help and was never for this; it makes slots independent for the theorem's CALLERS and changes nothing inside the proof, where both forms are rigid. In most of mathlib this never arises; in `CategoryTheory`, where `Type u` and `Type (u+1)` appear in one statement routinely, it is not obviously rare. MEASURED 2026-08-02, AND THE FORK CLAUSE FIRED. Harness `scmd/data/goldhyp.py` (gates pre-registered at `b9cdea8` BEFORE it existed at `4c177f9`): slot binders from the DEFEQ-verified bank via `render_premise(style=HYP)`, per-slot `renumber_universes` (the committed `joint_scope` assembly), occurrences rewritten through the position-aware filter, elaborated by `Target.render` in the declaration's own context — the scope where S3 measured these same proofs at 1.000, so every failure is the substrate transformation's. Fixture shakeout (141 of 200 oracle rows carry deps): **hyp.gold_elab_frac 0.0496 (7/141)**. Stratified sample (1,500 of the 134,175 eligible targets, strata |deps| x universe-mentioning deps, seed 0, 4.2 min at 16 workers, 0 chunks failed): **0.0721 (107/1,485)** against the pre-registered 0.95, and the gated substrate class alone — universe rigidity — at **0.6633 (985/1,485)** against 0.01, sixty-six times the bound. Taxonomy (main arm): universe 985, rw/motive 226, def_premise 112, harness 23 (0.0155), instance 16, other 16; 15 context failures outside the denominator. THREE MECHANISMS BEYOND THE ONE THIS ENTRY NAMED, each measured: (1) the rigidity is TOTAL for instantiation, not a two-universe corner — a renumbered slot universe is a rigid parameter distinct from every target universe and every concrete level, so `su_i_j =?= u_k` and `su_i_j =?= 0` both fail, and the entry's own `renumber_universes does not help` undersold it: the SHARED-universes diagnostic arm (printed names kept, identification allowed) recovers NOTHING — 107/1,485 IDENTICAL to the main arm, zero verdict flips, the failures merely reclassify — so no naming assembly recovers any of it, and `hypothesis-style.md`'s 'renumbering changes nothing inside the proof' is refuted in the letter but confirmed in the spirit: nothing about universe NAMES changes expressibility, because the loss is instantiation itself; (2) a DEF premise bound as a hypothesis is an opaque variable, not the def — `simp [slot]` answers 'is not a proposition or let-declaration' (112/1,378 failures) — proof irrelevance covers Prop slots, nothing covers def slots: a second inexpressibility class, report-only so the gated class was not widened post hoc; (3) the bank's root-scope rendering guarantee does NOT transfer to the header env — out-of-closure notation (`fun\u2080`, `\u03a0\u2080`) fails to PARSE in a citing file whose import closure lacks the notation module (inside the 23-row harness class). The CONTROL arm (215 all-atomic-dep targets, REAL names as binders, proof UNMODIFIED — the substitution harness out of the loop): 10/215 pass and the 205 failures are 85% universe-class, so the harness is exonerated by an arm that never touched the proof text.
- **GAP-M2-001** (medium) blocks [] — S6 recorded that 9,328 of 110,181 cited premises have no declaration record in S2's SOURCE extraction — auto-generated projections, recursors, `to_additive` derivations — so there is no type to put in a `BASE` slot, and 34,978 of 196,929 parsed blocks (17.8%) are dropped, taking the corpus to 160,654 against §3.2's 182,250. The stated fix was 'one `import Mathlib` REPL pass for those 9,328 types'. **`hypo-bank` IS that pass**, asked for something stronger than a printed type, and it rendered **9,263 of the 9,328 = 0.9930** [m]. The 65 it did not are not absent names: they are `CategoryTheory` classes and structures that fail with `universe level metavariables` or `stuck at solving universe constraint`.

## Gaps closed at this stage

- **GAP-M2-006** (major) — Hypothesis-style verification was chosen (2026-08-01) because it is the only substrate under which `paraphrase` is sound, and it needs every BASE premise to be a well-formed BINDER TYPE. No such rendering exists today. Measured over 200 cited premises at ms16k against `import Mathlib` with mathlib's own options (`autoImplicit false`, `maxSynthPendingDepth 3`): the stored `pp_type` elaborates as `example (h : <pp_type>) : True := trivial` for 6.7% as-is, and 43.5% once the universe variables it mentions are bound by a `universe` command. That 43.5% is a FLOOR, not a converged figure — the probe's own universe extractor missed the `Category.{v_1, u_1}` application syntax, and the number should be re-measured before it is quoted. Four causes: unbound universe levels (fixable); pretty-printer output the parser will not take back ('expected token', 14 of 200); instance synthesis failures (8 + 7 of 200); and — the structural one — NAMESPACE-RELATIVE NAMES: `pp_type` is printed relative to whatever namespaces were open where it was elaborated, so `Unknown identifier 'Lp'`. That is S7's own lesson arriving one layer up: a mathlib source signature is not self-contained (7.7% elaborate standalone) and neither is its pretty-printed type. Hypothesis-style additionally requires K premises from K DIFFERENT FILES to be simultaneously well-formed in ONE scope, which is strictly harder than the per-file context chain S7 built for the bank. CLOSED 2026-08-01. `scmd/lean/hypo.py` renders every cited premise as a binder type and PROVES it did, by elaborating `noncomputable example : B := @name` — a DEFEQ check, not a parse check. Over all 110,181 cited premises on node1: **0.992639** standalone (109,370 rendered), 0 chunks failed, 49.4 min at 20 workers. The fix was not `pp.fullNames`: Lean's printer shortens names AGAINST THE OPEN SCOPE, so a type re-printed in the ROOT scope after `import Mathlib` carries names that resolve in the root scope — the same scope that parses it back. That alone took standalone elaboration from 0.450 to 0.807 at 70.4 tokens against 60.6, where `pp.fullNames` on top changed it to 0.783, i.e. by nothing; the 106.4-token figure this entry originally quoted was `pp.fullNames` PLUS `pp.universes`. The remaining ~19% is a five-rung LADDER (root; coercions and field notation written out; `pp.analyze`; `pp.analyze` with instance checking; `pp.explicit`), each rung verified before acceptance. Realised mix: root 0.8603, fix 0.0411, analyze 0.0508, analyzeI 0.0241, explicit 0.0237. K premises from K different files in ONE scope: 50/50 at K=64, with a universe-name collision present in all 50 groups before renumbering.
  - closed by: —
- **GAP-M2-007** (low) — `Lp` re-derived against the VERIFIED binder rendering, over all 109,370 renderings at ms16k: mean **77.878** tokens, p90 114, and the pre-registered `premise_under_lp_frac_min = 0.90` is cleared first at **Lp = 128** (0.9184 of the cited universe renderable AND within Lp; 0.9600 weighted by citation). The slot's TYPE alone clears at **Lp = 112** — slot names are randomised, so the mathlib name is not what `Lp` should be charged for, and it costs 7.193 tokens mean / 10 at p90. Against the SOURCE signature over the same 100,107 names: mean 34.483 against 78.499, so the substrate costs **2.28x per slot**. Encoder `Lt + K_MAX x Lp` = 128 + 64 x 128 = **8,320** tokens/example, 3.83x the 2,176 §5.4's table was measured at. The earlier estimate in this entry (Lp = 128 from the FLAT `pp_type` curve, and a `Lp = 96` compact variant) is superseded: it was sized against a rendering that does not elaborate, and the compact variant's saving is now obtained soundly instead — `drop_instance_names` is applied as a candidate and VERIFIED, and 0.6867 of accepted renderings took it.
  - closed by: —
- **GAP-M2-009** (low) — HYPOTHESIS-STYLE DOES NOT MAKE ADMISSIBILITY STRUCTURAL. The 2026-08-01 substrate decision recorded that it would, 'retiring most of `verify.py` stage 1'. It does not: `theorem scmd_probe_bypass (p : forall (a b : Nat), a + b = b + a) (x y : Nat) : x + y = y + x := Nat.add_comm x y` elaborates CLEAN, the proof having ignored the slot and cited the global constant, with an unused-variable linter warning as the only complaint (`K-mathlib-is-in-scope-so-admissibility-is-not-structural`). It cannot be otherwise: elaborating a slot's own type requires `import Mathlib`, which is precisely the scope that makes every mathlib lemma reachable by name. Randomised slot names do not help either — the bypass does not use a slot name, it uses mathlib's.
  - closed by: —

## Do not proceed if

> A `BASE` slot carries a statement that is not TRUE, or not a well-formed binder type in the scope
> the verifier elaborates in — the hypothesis-style substrate makes both structural rather than
> checked, and a slot that fails either is a slot that cannot be verified at all; or the rendering
> accepted for a slot is not DEFEQ to the premise it claims to present, which is the failure a
> parse-only check cannot see; or `Lp` is frozen against a rendering that has not cleared
> `hyp_standalone_frac_min`.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.

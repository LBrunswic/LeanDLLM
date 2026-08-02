# Open Lean questions — what this pass could not settle

`references/SOLUTIONS.md`'s rule applied to Lean: **"unresolved" is a result, an absent row is not.**
Every question below came out of writing a note, has a named consumer, and has a command that would
settle it. Written 2026-08-01 against Lean v4.31.0 · mathlib `fabf563a` · REPL `0cc6026`.

## Could change a shipped behaviour

L-2 was settled on 2026-08-01 and is kept below with its answer rather than deleted — the rule is that a resolved question is evidence, and an absent row is not.

| # | question | why it matters | how to settle it |
|---|---|---|---|
| **L-1** | **Is the `AUTOMATION_TACTICS` / `STRUCTURAL_TACTICS` split consumed anywhere that the classification changes?** `ambient.py` justifies the automation set as tactics that *"discharge goals from global state"*, then puts `simp`, `simp_all`, `simpa`, `aesop`, `tauto`, `field_simp`, `continuity`, `measurability`, `fun_prop`, `polyrith` and `nlinarith` in the structural set — whose criterion is *"never name a library fact"*, true lexically and false semantically for all eleven. **Promoted 2026-08-01 by the paraphrase redesign:** the tier's equivalence *certificate* is produced by the S7 battery, which contains `exact?` — the tactic INDEX.md's own coverage table says *"must never be admissible"*. That is not a contradiction, and it must be recorded as a decision so it does not read as drift: **admissibility constrains what the MODEL may emit; a build-time certificate may use any automation it likes**, because the certificate never appears in a training label — only its verdict does. What the classification then has to answer is the closing-tactic split §7.1 pre-registers (a tier dominated by `simp`-closable equivalence trains a discrimination one *admissible* token bridges) — which reads the AUTOMATION/STRUCTURAL line semantically, i.e. exactly where the eleven tactics sit on the wrong side. | `simp` alone reaches 97,393 lemmas (`ambient-reach`). If the split gates anything, at least eleven tactics are on the wrong side of it. If it gates nothing beyond `NON_IDENTIFIER_TOKENS` — which takes the union — then the wording was the only defect *before* the closing-tactic split existed; once that split is a reported gate figure, the classification is consumed and the eleven matter. | `grep -rn "\.automation\|\.structural\|AUTOMATION_TACTICS\|STRUCTURAL_TACTICS" scmd/ tests/ tools/ --include='*.py'` then read each consumer, now including `paraphrase.py`'s closing-tactic report when it lands. Cheap; it was not done here because a knowledge base should not silently retune a frozen `AMBIENT_V1`. |
| **L-8** | **Can a def slot's SEMANTICS be surfaced without breaking direction?** *(Added 2026-08-02 with the `minted-globals` pass.)* A def premise minted as a private global dissolves the "not a proposition or let-declaration" refusal, but the goal spells the REAL name, slot equations point slot→real, and neither `simp` nor `rw` reaches a real-name goal through the slot name at any reducibility (`K-the-minted-name-does-not-reach-the-real-name-in-a-goal`). Candidates: mint a defining-equation twin beside the slot (which orientation avoids a loop?); carry the def slot's body in the slot text; or accept the class as residual. | Decides the def-premise route in the GAP-M2-008 successor substrate. The RATE half — how much of the 112-row `def_premise` class is a goal-side unfold — belongs to the 1,500-sample harness re-run under a minted builder, not to a probe. | Split the `def_premise` rows in `goldhyp.jsonl` by whether the failing tactic's argument names a slot whose occurrence in the goal is real-name; then a small REPL experiment with an equation twin in both orientations. |
| **L-2** | ~~Does a fresh `import Mathlib` environment contain the 9,328 typeless cited premises at all?~~ **SETTLED 2026-08-01: yes.** `make hypo-bank` asked `#check @name` for every one of the 110,181 cited premises and got a usable reply for all but **15**; of GAP-M2-001's 9,328 typeless ones it rendered **9,263 = 0.9930** **[m]**. The lazily-materialised-equation-lemma worry does not bite at this scale. Two cautions the number carries: `#check` FORCES what a passive `env.constants` walk would miss, so the fix must be a `#check`-shaped pass and not a walk — which is what makes the result a settlement rather than a contradiction of `E-equation-lemmas-are-lazy`; and 47 names looked absent until `_first_type` learned that `Cardinal.{u_1} : …` is a head, so a smaller number here would have been a parser artefact before it was a fact about Lean. | — | settled by `make hypo-bank`; entry in `reports/gaps/S7b.json` |

## Sizing questions — cheap, and they decide how a fix is built

| # | question | consumer |
|---|---|---|
| **L-3** | **What is the composition of the 9,328?** Recursors, structure projections, `to_additive` images, equation lemmas, match auxiliaries — in what proportion? | Decides whether GAP-M2-001 is one `ppExpr` column or a column plus a forcing pass. Join the cited-premise list against `env.constants` and bucket by `ConstantInfo` variant and name shape. |
| **L-4** | **Are any of the 3,292 `opaqueInfo` constants cited by a mathlib proof?** | `constantinfo` lists them as premise-eligible-in-principle and untested in practice. One pass over `deps.jsonl`. |
| **L-5** | **How many of the 9,328 are `to_additive` images, and can the type be recovered from the multiplicative source instead?** | `to-additive`. The attribute's extension carries the pairing, which would let the join reuse a record S2 already has rather than printing a fresh type. |
| **L-6** | **Does a generated Lean-conventional slot name land in mathlib's name space, and how often does it collide with a real constant?** *(Re-pointed 2026-08-01: the consumer was the near-miss mutant renamer; it is now the S7b name randomiser — same question, harder population, since every slot now carries a generated name rather than 17% of them.)* Partially settled by the `binder-names` probes: what a collision DOES is now pinned — the binder silently shadows the global for `exact` and `simp` alike, no warning, no ambiguity even under `open` (`T-a-binder-shadows-the-global-lemma`, `T-shadowing-under-open-is-not-ambiguous`) — which is why the collision *rate* cannot be left to Lean to report. Two legality rules the old consumer never needed, also pinned: a dotted name is not a legal binder — the elaborator refuses it as non-atomic, so the 16.2% dotted-declaration convention must NOT be imitated (`T-a-dotted-name-is-not-a-binder`) — and a keyword is a parse error that poisons the whole declaration (`T-a-keyword-is-not-a-binder`). | The randomiser (GAP-M2-003's successor). `naming-convention` gives the rates a generator must hit but a rate is a constraint, not a construction. The open half is the collision RATE of the generator's actual distribution, checkable against the environment's name table, which `nearmiss.py` already loads — the plan's acceptance is "no committed name matches a mathlib constant". |

## The R7 measurement, which is bigger than a knowledge base

| # | question | consumer |
|---|---|---|
| **L-7** | **What is the realised size of the source-vs-kernel gap over the corpus?** For each of the 200 gold proofs — each already elaborated against its own extracted `BASE` — take the proof term's transitive constant closure, subtract `BASE`, subtract the ambient modules, and report the count and distribution of Mathlib-defined constants a source-level-admissible proof consumes without naming. | **R7**, currently mitigated by "freeze and publish `A`" rather than by a number. `sufficiency-source-vs-kernel` measures it on two hand-written proofs (16 constants against a source naming zero; 2 against a source naming one) and that is a demonstration, not a distribution. |

Deliberately not run here. A corpus-scale figure belongs to a stage's evidence chain — it needs a
pre-registered threshold in `gates.toml` and a report that attests it — and producing one inside a
documentation pass would create an `[m]` figure with no gate behind it. The pieces exist: S3 already
builds the session, and the `#eval` is in `K-elaborator-introduces-unwritten-constants`.

## Coverage gaps

Five topics have a named consumer and no note yet: `type-theory`, `syntax-and-parsing`,
`simp-and-automation`, `errors-and-positions`, `library-structure`. The table in
[INDEX.md](INDEX.md) says what each is for. Two of them block nothing; three are wanted before the
stage that consumes them — `errors-and-positions` before S15, `syntax-and-parsing` before S8's
labels, `simp-and-automation` before the next change to `canon.py` (and before L-1's promotion
above is acted on — the `exact?` admissibility rule lives there). `pretty-printing` left this list
on 2026-08-01: GAP-M2-006's closure wrote the note.

# Integration candidates — mechanisms that could be built into SCMD

**2026-08-17, node1. Report-only.** Nothing here is adopted, `git diff config/gates.toml` over the
commit carrying it is empty, `scmd/` is untouched, and no `[m]` figure is altered. Every SCMD number
below is quoted from a committed fixture, ledger or report already in the tree.

**Round 2 to `doc/signature-tokenization-literature.md`'s round 1.** Round 1 (references **Tier I**,
46 entries) asked what the literature on depth-`k` graph encodings *is*. This asks **what could be
built**, and is organised by SCMD problem rather than by paper. Evidence: references **Tier J**, 34
entries in three lanes, every quote reproducing from an archived PDF under
`tests/unit/test_refs_quotes.py`.

**Two scoping decisions from the maintainer bind this document.** Candidates are ranked on
**technical merit only** — M1's stdlib-only-against-REPL-`0cc6026` contract, Tier D's
read-not-import rule and artifact stability are recorded as information and do **not** veto or
reorder anything. And the deliverable is a dossier, so every candidate carries where it attaches,
what it changes, what would have to be re-measured, and what would falsify it.

---

## 0. The short version

| # | problem | best candidate | cost class | the number that says it matters |
|---|---|---|---|---|
| **B1** | proof does not parse | `dang2026automatadiffusion` (regular) / `muendler2025constraineddiffusion` (CFG) | module | **3.15–3.86×** the AR arm's parse-failure rate |
| **B2** | `<pad>` commits the draw | `dang2026automatadiffusion` | **flag** | 194/800 draws, **none succeeds** |
| **A1** | verification memory asymmetry | `shen2026snapshotting` | pass | 30.789 checks/s at 8 workers; 16 is 2× slower and OOMs |
| **A3** | `Verdict` has no error position | `aniva2024pantograph` | **substrate** | blocks §6's repair loop, i.e. claim **C3** |
| **C1** | representation is nominal | `kogkalidis2024quill` | pass + model | randomised name is **worse than no name** (14147.60 vs 12944.88) |
| **C3** | decoder's action space is raw tokens | `yin2018tranx` (linearised) / `yang2019astactic` (tree) | model | `head_sockets` exists at 8.93 tok and is consumed by nothing |
| **C4** | no searchable structure over premise combinations | `schneider2025slottedegraphs` + `willsey2020egg` | **build** | — (no SCMD instrument exists yet) |
| **C2** | proof/library DAG unrepresented | `bauer2023mlfmf`, `asher2025leanexplore` | pass | `deps.jsonl` over 8,169 modules, unused |

**Three things to read before acting on any of it**: `references/DISCREPANCIES.md` **J-1** (an
incomplete constrainer is *worse* than none, and a Lean grammar is incomplete by construction),
**J-2** (e-graphs learned to hold binders two years ago and no design has won), and §5 below (what
no candidate answers).

---

## Lane A — Lean interaction and verification throughput

### A1 · A verification worker retains every header environment; 8 workers is the figure and 16 is *slower*

**Where it lives.** `scmd/eval/gate.py:643`, `tools/measure/verify_pool.py:24`, guarded by
`tests/unit/test_verify_accel_controls.py:106-110`. Pool model in `scmd/lean/pool.py:570-598`.

**Why it is a problem.** A corpus worker's mathlib oleans are mmapped and shared (marginal Pss
0.87 GB, 13.98 GB total for 16); a verification worker retains every elaborated header environment
as **anonymous** memory shared with nothing. Measured: **30.789 checks/s at peak 10 GB with 8
workers** against 15.5–23.7/s at peak ~80 GB with 16. Past the cliff, more workers is slower.
GAP-RUNS-014 is the tail: one malformed `rw` chain drove a single worker **4.5 → 40 GB in 45
seconds**, and at 8 workers the same target peaked at **89.2 GB on a 93 GB box and OOM-killed node1
twice**.

**Candidate — proof-state snapshotting (`shen2026snapshotting`).**
- *mechanism*: per-branch cost is import loading plus theorem-body elaboration, together **>99% of
  wall time**. Capture the elaborated state once at the `sorry` boundary and fork it across
  branches. **9.7×** on 45 benchmarks, and the speedup **grows with branch count**.
- *attaches at*: `scmd/lean/env_cache.py` (which already solves the import half — 13.78 s cold /
  2.47 s warm, 33.7×) and `scmd/eval/gate.py`'s verification loop.
- *what changes*: the paper extends the Lean 4 **language server**; SCMD drives a pinned REPL over
  JSON. Either an LSP client or a port of the extension to `repl.py`.
- *what re-derives*: `eval.verify_per_s` (committed 31.055 ≥ 8.0 at S15) and every wall-clock figure
  in an eval campaign. No `[m]` corpus figure moves; no `corpus_id`, no `tokenizer_id`.
- *cost class*: **pass** (new M1 code, no new artifact, no schema change).
- *merit*: **highest in lane A.** It is aimed at the one cost that scales with pass@k, it is
  additive to what SCMD already has (the paper says explicitly it is orthogonal to import caching),
  and SCMD independently discovered the same decomposition — S15's 0.48 → 31.055 checks/s is a 64×
  gap of exactly this shape, and S3's chain-context trick (`corpus.py:2223-2238`) is a hand-rolled
  Level-1 version on the corpus side.
- *what would falsify it*: measure how much elaboration is genuinely **shared across candidate
  proofs for one target**. If each candidate re-elaborates a different context, there is nothing to
  snapshot and the 9.7× does not exist here. That measurement is cheap and is the first thing to do.
- *what it does not fix*: the memory pathology. A shared snapshot does not bound a single runaway
  elaboration; `pool.py:602-679`'s `guarded_candidates` is still what turns 40 GB into a verdict.

### A3 · `Verdict` carries neither an error position nor tactic spans — and that blocks claim C3

**Where it lives.** GAP-M7-003, `reports/gaps/S15.json`, state `open-worked-around`;
`scmd/lean/verify.py:242-251`.

**Why it is a problem.** C3 is one of the three claims the project rests on — *masked diffusion
makes localised, verifier-guided proof repair native rather than bolted on*. Localised repair needs
to know **where** the proof failed and **which span** to re-mask. `Verdict` reports
`admissible ∧ closed ∧ axioms_ok` and nothing positional. `scmd/model/` has a repair path; it has no
input.

**Candidate — Pantograph (`aniva2024pantograph`).**
- *mechanism*: an API and REPL for Lean 4 built as a machine interface because the LSP is a human
  one; supports proof sketching, search, and **before/after goal states per tactic execution**,
  which it names as data *"usually not"* extractable.
- *attaches at*: `scmd/lean/repl.py` — i.e. the substrate, not a module above it.
- *what changes*: `PINNED_REPL_COMMIT` (`schemas.py:57-63`), and with it the behaviour every M1
  figure is a property of — `verify.py`'s two stages, the gold oracle at 1.000, `infotree: "full"`'s
  reply-size behaviour, `env_cache`'s header keying, `pool.py`'s memory model, and the
  poison-on-timeout guard (GAP-M1-001) that lives on SCMD's side of the boundary and would not
  survive a move into Lean-side code.
- *what re-derives*: **every S1/S2/S3/S15 figure**, and `verify.gold_oracle` would have to return
  1.000 again before anything else could be believed.
- *cost class*: **substrate** — the largest bill in this dossier, recorded as a line item because
  the maintainer's instruction is that contracts do not veto.
- *merit*: **highest-value, highest-cost.** It is the only candidate found that supplies the
  payload C3 needs. The dossier's own recommendation is not "adopt Pantograph" but **"find out
  whether the pinned REPL already emits enough"**: `scmd/lean/tactics.py` already reconstructs
  tactic spans from the REPL's own `tactics` array, and `verify.py` already requests
  `infotree="full"`. Error *positions* are in the REPL's message objects and are being discarded.
  Reading them is a `verify.py` change, not a substrate change.
- *what would falsify the cheap version*: check whether the pinned REPL's error messages carry
  positions that survive `strip_attributes` and the proof-window offset (`proof_start`). If they do,
  GAP-M7-003 closes for the price of a struct field and Pantograph is unnecessary.

### A2, A4, A5 · header amortisation, REPL fragility, the chain trick

Recorded without a ranked candidate. `env_cache.py` already implements the header half (A2) and the
gains are taken. A4's poison-on-timeout, size-scaled timeouts and `HeavyGate` are SCMD-side
mitigations that a substrate change would have to re-earn; `aniva2024pantograph`'s note carries that
warning. A5 is subsumed by A1's candidate. **`hu2024minictx`, `asher2025leanexplore`,
`mohamed2025leansmt`, `rowney2026dslean` and `tang2025leansurvey`** are archived as context for this
lane rather than as candidates — with one exception worth stating: `mohamed2025leansmt` is a
**hazard**, not a solution. Every proof-reconstructing automation tactic added to `AMBIENT_V1` raises
the zero-parameter floor GAP-M7-007 measures at **0.2650** against the pilot's 0.10375, and moves the
frozen digest `0d7206a64be4000c` and R1's floor 0.907582 with it.

---

## Lane B — constrained decoding for masked diffusion

### B1 · SCMD fails to emit parseable Lean at 3.15–3.86× the matched AR arm's rate

**Where it lives.** `plan/TO-PLAN.md:455`; the pilot comparison in `doc/r4-pilot-comparison.md`
(SCMD 0.10750 vs AR 0.18125, McNemar p = 0.0347).

**Why it is a problem.** It is recorded as *the largest identified cause* of the pass@1 deficit. A
proof that does not parse cannot be admissible, closed or axiom-clean; it fails all three conjuncts
at once, for a reason that has nothing to do with mathematics.

**Candidates, in merit order.**

**B1-a · exact constrained posterior over a finite automaton (`dang2026automatadiffusion`).**
- *mechanism*: a masked diffusion model samples positions from a **fully-factorized mean-field**
  distribution while a constraint acts globally, so *"masking tokens independently at each position
  is not enough: locally valid tokens can still combine into invalid sequences"*. Viewing the
  automaton as a graphical model gives a tractable representation of the **constrained mean-field
  posterior**, with satisfaction guaranteed by construction, for greedy and stochastic decoding and
  for parallel schedules.
- *attaches at*: `scmd/model/sample.py`, at the ranking-and-commit step.
- *what changes*: the sampler only. No artifact, no shard, no geometry.
- *cost class*: **module**, and for the regular fragment it is close to a **flag**.
- *merit*: **highest in lane B**, because it is the one that is *sound*. Its scope — finite automata
  — is a real limit and also covers more of SCMD's actual failures than it looks: B2 below is a
  two-state automaton.

**B1-b · CFG constraining by additive infilling (`muendler2025constraineddiffusion`).**
- *mechanism*: reduce constrained decoding to **additive infilling** — can this partial output with
  holes be completed to a valid word? — which is the question a denoiser faces and a prefix parser
  cannot answer; then to emptiness of the intersection of the target CFL with the regular language
  of completions. Public implementation (`eth-sri/constrained-diffusion`, Tier D).
- *cost class*: **module**, with a real per-step price — `jin2026epic` measures existing CFG methods
  at **up to 4× slower**, and worse, *"substantially diminish[ing] … parallel decoding"*, which is
  SCMD's architectural bet. `jin2026epic`'s three recoveries (lexing memoization, Earley parsing,
  **relaxed compatible-subset selection for parallel commit**) are the named path back.
- *merit*: second. Needed only for the nesting SCMD's tactic blocks actually contain.

### B3 · The feasibility question, adjudicated: **there is no static CFG for Lean**

This is a finding, not a blocker, and it is the first thing this lane owes.

Lean 4's parser is recursive-descent plus **Pratt** with a **mutable token table**: `notation`,
`macro` and even `open` can turn a formerly-valid identifier into a keyword *inside a file*. So no
static context-free grammar for Lean exists, and every candidate above needs one.

**What may exist instead** is a grammar for the **tactic sublanguage the corpus actually uses** at
the frozen pin (mathlib `fabf563a`, Lean v4.31.0). Three assets already point that way:
`ms16kt`/`ms32kt` make all **83 frozen base tactics single tokens** (S26, `tactic_single_frac`
83/83); `scmd/tok/complete.py:50` already excludes the query forms `exact?`/`apply?`/`rw?`; and S5's
span alignment (0.9967, S26: 0.99723) means tactic boundaries are already token boundaries.
`yang2019astactic` is the precedent that a restricted tactic grammar is workable — ASTactic
generates tactics as ASTs under a CFG *fixed at training and test time*.

**And here is why it cannot be assumed.** `biagiola2026alignment` measures that when the constrainer
is **incomplete** — which a sublanguage approximation is by construction — *unconstrained decoding
significantly outperforms constrained decoding on functional correctness*, because incompleteness
pushes the model into low-probability regions. It also reports that only **~6% of TypeScript
compilation errors are purely syntactic**, so the addressable share may be smaller than it looks.
Separately, `park2024grammaraligned` measures that even a **correct** constrainer distorts the
sampled distribution — and SCMD's ranking key since 2026-08-09 is verified **pass@32+**, chosen
precisely because SCMD is read as a diversity method. The published repair (ASAp) is prefix-based
and therefore **AR-only**. See `references/DISCREPANCIES.md` **J-1**.

**The measurement this lane owes, before any code.** Decompose SCMD's failed draws: what fraction
fail to *parse*, what fraction parse and fail admissibility, what fraction are admissible and do not
close. The 3.15–3.86× is a ratio against the AR arm, not a share of SCMD's own failures, and the
whole case for lane B rests on that share being large.

**The fallback if the answer is negative — `xu2025minimalistproof`.** Shrink the emittable language
instead of policing it: Minilang is **10 proof operations**, with a rule-based Isar translator
converting **~340K proofs at ~85%**, and a controlled finetuned comparison against the original. For
SCMD that is a corpus-schema change on the scale of S8b's `Lp` move — `corpus_id` moves, the
sufficiency guarantee is re-established per translated proof, the gold oracle is re-run — and the
~15% loss is the shape of the bill.

### B2 · Above `temperature = 0` a rankable position commits the DRAW

**Where it lives.** GAP-M3-005, `reports/gaps/S17.json`; `scmd/model/sample.py`.

**Why it is a problem.** A drawn `<pad>` at a content-argmax position is committed, absorbed and
render-deleted. Measured **one-sided and total**: 194 of 800 SCMD draws leave content after the first
`<pad>`, and **none of them succeeds**.

**Candidate — the same mechanism as B1-a, at its cheapest.** "No content after the first `<pad>`" is
a two-state finite automaton. Under `dang2026automatadiffusion` it is inside the exact, tractable
class; under a naive per-position mask it is *unsound* for the reason that paper states. This is the
smallest, sharpest, highest-confidence item in the whole dossier: a known-total defect, a known-exact
method, and a change confined to one file.

**Cost class: flag.** *What re-derives*: pass@k for any checkpoint re-scored — which is a
re-measurement, not a corpus change. *What would falsify it*: nothing about the mechanism; the risk
is entirely `park2024grammaraligned`'s, and the test is pass@1 **and** pass@32 with and without,
both required to improve.

**B4 · the pointer head is unconstrained by every method in this lane.** SCMD's decoder emits over
`[vocab; pointer]` with `V + K_max` outputs frozen in the shard schema, and R9 records pointer/vocab
logit competition as an open risk. All eleven lane-J.2 entries mask a token vocabulary. A constrainer
applied to the vocabulary half alone leaves the other half free **and silently shifts the
pointer/vocab balance** — R9 made worse, not addressed. Nothing published covers this; see §5.

---

## Lane C — premise/target representation and the combinatorics

The maintainer's framing: *tokenization currently works as if Lean code were sufficient; it should
guide the combinatorics of tactic and premise combinations; the graph structure of lambda terms and
the DAG structure of proofs suggest graph tokenization.* Two graphs, and a purpose.

### C1 · The representation is nominal where it should be structural

**Where it lives.** GAP-M2-020, `reports/gaps/S17.json`; `scmd/data/bm25.py:41-44`;
`scmd/data/assemble.py:236-253`.

**Why it is a problem, measured.** Slot names are randomised from a 65,536-name pool assigned by
slot *position* after the shuffle, and the shard's `premise` array is rest-only. In the model's own
view: the real name is worth **half the lexical retriever's performance** (8698.15 → 12944.88 mean
rank without it, recall@10 falling 38%), and the **randomised name is worse than no name at all**
(14147.60) — because `names.VOCAB` is built from mathlib's own most-cited fragments, so a drawn name
spuriously matches the query's vocabulary. Meanwhile `bm25.py:41-44` ranks documents as `name : type`
on the stated grounds that the name *"is evidence the model has too"*, which it is not.

**Candidate — structure-first dependent-type representation (`kogkalidis2024quill`).**
- *mechanism*: a Transformer for dependently-typed programs on **structural rather than nominal**
  principles, complete and **α-equivalence-respecting**, evaluated on premise selection. Two
  transferable parts. (i) **Resolve** the de Bruijn index into a *pointer to the binder node*,
  encoded as a composition of positional matrices — because an index alone is "not much good in
  itself", being enumerably infinite and meaningful only through its ancestry. (ii) Encode the
  **dependency poset level by level** into a dynamic embedding table, so a lemma's representation is
  available to lemmas that reference it: adaptive-depth encoding from a fixed-depth network.
- *attaches at*: `scmd/tok/` (the encoding) and `scmd/model/encoder.py` (the positional scheme).
- *what changes*: a new M1 pass to export `Expr` structure; a new artifact or a schema field; and —
  the part to price honestly — the paper requires **variable-sized batches**, where SCMD's static
  shapes are what buy `torch.compile` its measured 1.19×.
- *what re-derives*: `corpus_id`, every shard-keyed figure, `[S9]`'s invariance suite
  (`main_perm_rel_err_fp32`, 4.93e-07 of headroom against 1e-5), and P5's bitwise resume.
- *cost class*: **pass + model**.
- *merit*: **highest in lane C on fit.** It is the only entry anywhere that is dependent types +
  premise selection + Transformer + structure-not-nominal, and SCMD's randomisation decision makes
  it *more* applicable here than where it was published. Its plain-Transformer baseline
  *"collapses, utterly and completely"*, which is the strongest available statement that this is not
  a marginal encoding tweak.
- *what would falsify it*: run round 1's cheap pair first — arity-anonymised keys and the telescope
  encoding (`doc/signature-tokenization-literature.md` C1/C4) — both of which reuse
  `signature_keys.py` and `signature_ranking.py` with no Lean pass. If neither moves mean rank, the
  structural hypothesis is weaker than it looks and the QUILL port is not warranted.

### C2 · Nothing represents the proof's structure or the library's

**Where it lives.** The decoder emits a flat `Ly = 384` token sequence; `deps.jsonl` records
per-target dependency *sets* over 8,169 modules and is consumed by `scmd/data/distractors.py` only
as a membership test.

**Candidates.**
- **`bauer2023mlfmf`** — mathlib published as a **heterogeneous network plus per-entry s-expression
  syntax trees**, >250,000 entries across Lean and Agda. Term structure and dependency DAG, side by
  side. *Cost class*: **pass** to build the SCMD-side equivalent at the pin; its own snapshot is a
  different revision and is incomparable row-for-row.
- **`asher2025leanexplore`** — a shipped hybrid retriever whose third ranking term is a **PageRank
  score over the reference graph**. *Cost class*: **flag** for the graph term alone (SCMD has the
  graph). **Caution, and it is not small**: a popularity prior could make `retrieval-hard` *easier*
  by making gold premises graph-distinguishable from distractors, which cuts against R2. Two of its
  four embedding sources (docstrings, informal translations) are the exact evidence GAP-M2-020 says
  the model is denied.
- **`wang2020generatetheorems`** — the derivation DAG walked forward as a generator. Filed as the
  second member of the family `wu2025alchemy` anchors; SCMD's P5 is gated on P3 and this does not
  reopen that.

*Merit*: modest and cheap. The PageRank term is one afternoon and one sweep through
`signature_ranking.py`'s existing harness, whose control reproduces 8698.15 / −21.8217 to the digit.
Its downside risk is well-defined and testable in the same run.

### C3 · The decoder's action space is raw source tokens

**Where it lives.** `scmd/model/sample.py`, `scmd/tok/` — the model emits `ms16k` tokens; nothing
constrains them to be a *tactic applied to premises*.

**Two families, and SCMD already owns half of one.**

**Grammar as action space** — emit grammar productions rather than characters.
`yang2019astactic` is the ITP instance (tactics as ASTs under a fixed CFG, so a syntactically
impossible tactic is unreachable); `yin2018tranx` is the general transition system, where the target
syntax *"constrain[s] the output space"* and the grammar is supplied as external knowledge;
`rabinovich2017asn` supplies the ladder SCMD's own `verified` conjuncts already implement —
**well-formedness, well-typedness, executability**.
- *cost class*: **model** for a tree decoder; **pass** for the cheap version, which is emitting a
  *linearised transition sequence* into the existing flat `Ly` budget and leaving the decoder alone.
- *the honest caveat*: every entry is autoregressive. Whether a transition sequence can be
  **denoised** rather than generated left to right is unanswered by this literature and by lane B's.
  That is a genuine research question, not an engineering gap.
- *interaction with `Ly = 384`*: transition sequences are typically longer than surface text, and
  SCMD's measured tail above 384 is already 0.58–0.69%.

**Type-directed synthesis** — let the goal type prune before anything ranks.
`guo2019hoogleplus` states the problem as *typed components plus a query type*, which is `BASE` plus
`TARGET` minus the learning, and names why the naive version fails at library scale: **polymorphic
components "infinitely explode" the search graph** — which is GAP-M2-008 from the substrate side.
TYGAR's answer is a graph over **abstract types**, refined where the abstraction turns out wrong.
- *why this one matters here*: it is a **self-repairing lossy index**, a point round 1's static
  depth-`k` codes do not occupy. And SCMD already emits half of the input: `head_sockets` (8.93
  tokens: head symbol plus binder kinds, fitting 0.9689 of citation-weighted slots) **is a socket
  description that nothing consumes**.
- *cost class*: **pass** to consume what is already emitted; **build** for anything resembling TYGAR.

### C4 · No searchable structure over premise combinations — and e-graphs only just learned to hold a lambda term

**Where it lives.** Nowhere: SCMD has no representation of the space of terms reachable by combining
`BASE` premises. This is the item with no in-repo instrument at all.

**Candidates.** `willsey2020egg` for the structure — an e-graph compactly represents an exponential
set of equivalent terms by sharing sub-terms, and *e-class analyses* let a domain-specific check
(typechecks? admissible under `AMBIENT_V1`?) ride inside it. `schneider2025slottedegraphs` for
binders — e-classes parameterised by **slots**, so terms differing only by variable names are
represented **uniquely**, with a theorem-proving case study and problems solvable with slots and
**not** with de Bruijn indices. `tiurin2025categoricalegraphs` and `zucker2026liftingegraphs` are the
second and third approaches.

- *cost class*: **build.** Three approaches in two years, none benchmarked against the others, none
  implemented for Lean, and all three defined over lambda calculus rather than dependent type theory
  — Lean's binders carry types that mention earlier binders, universe parameters and instance
  information (263,696 `instImplicit` of 766,826 censused). See `references/DISCREPANCIES.md` **J-2**.
- *merit*: **highest ceiling, lowest readiness.** It is the only candidate that addresses the
  maintainer's framing directly — the combinatorics as a *structure* rather than as something the
  model must internalise — and it is the furthest from being a thing one could try next week.
- *the cheapest real experiment*: not an e-graph. Use `blaauwbroek2024hashingcontext`'s canonical
  hash (Tier I) to measure **how much sharing mathlib's premise types actually have**. If subterm
  sharing is thin, the e-graph's whole advantage evaporates and C4 is answered for the price of one
  pass.

### C5 · Round 1's open items, inherited rather than repeated

Unchanged and still the cheapest things on any list:
renumber `star` by first occurrence (65.305% of the key path; a *rendering* change,
`ivanov2018anonymouswalk`); encode the telescope (`n_tele_keys` mean 54.91, 766,826 binders
censused, none encoded); check whether ENIGMA-style walk multisets are recoverable from `mkPath`'s
flattened array; and measure 1-WL collisions over term DAGs. All four are in
`doc/signature-tokenization-literature.md` §3 with their instruments named.

---

## 5. What no candidate answers

- **Constrained decoding over `[vocab; pointer]`.** Every lane-B entry masks a token vocabulary.
  SCMD's decoder selects premises by pointing, and R9's logit competition is an open risk with no
  precedent for the parallel case. Constraining one half and not the other is not neutral.
- **Distributional alignment for a constrained denoiser.** `park2024grammaraligned` shows
  constraining narrows the distribution; its repair is prefix-based.
  `dang2026automatadiffusion` guarantees *satisfaction*, not alignment. For a project ranked on
  pass@32+ this gap sits exactly where it hurts.
- **Whether a transition sequence can be denoised.** C3's cheap version assumes it can. Nobody has
  shown it.
- **Equality saturation over dependent binders.** All three e-graph approaches are lambda calculus.
- **A rewrite rule set for mathlib.** The 97,393-lemma default simp set is a tactic's database, not
  a rule set with the confluence and termination properties equality saturation assumes.

All five are recorded in `references/SOLUTIONS.md`'s "searched, and nothing exists" section, so the
next session does not repeat the search.

---

## 6. What is NOT claimed

- **Nothing is adopted, and nothing is recommended for adoption.** `config/gates.toml` is unchanged,
  no `required_measurement` names anything here, no stage owns this work, and `scmd/` is untouched.
- **No number from Tier J is transferred to SCMD.** Every figure is quoted with its setting — Lean
  tooling at miniF2F/CoqGym scale, diffusion LLMs on JSON and C++, Agda premise selection, PL
  equality saturation, 2017-era semantic parsing. SCMD is a 47M/145M encoder-decoder masked-diffusion
  prover over dependent type theory, ~100 epochs over 21.2M tokens.
- **The rankings are on technical merit, per the maintainer's instruction, and merit is not
  feasibility.** A1's candidate is a pass and C4's is a multi-quarter build; both are ranked highest
  in their lanes. The cost-class column is the only place feasibility appears, deliberately.
- **Lane B's case is not established.** Its whole value rests on parse failure being a large share
  of SCMD's *own* failures, and that decomposition has never been run. `biagiola2026alignment`'s ~6%
  figure for TypeScript is the reason to run it before building anything.
- **The Pantograph recommendation is deliberately weaker than the problem justifies.** The dossier
  recommends checking whether the pinned REPL already carries error positions before contemplating a
  substrate change. If it does, the highest-value hole in lane A closes for the price of a struct
  field.

---

## Provenance

34 references, `references/INDEX.md` Tier J, added 2026-08-17. 33 fetched from arXiv (HTTP 200,
`application/pdf`, title page checked with `pdftotext -f 1 -l 1` against the expected title before
any note was written); one NO_PDF (`schneider2025slottedegraphs`, PLDI 2025) fetched from the
authors' copy and hand-checked with the same fragment extractor the test uses. Two candidates were
dropped rather than approximated. Five repos added to Tier D, pinned by `git ls-remote`. Every quote
reproduces under `tests/unit/test_refs_quotes.py`. Two disagreements recorded as
`references/DISCREPANCIES.md` **J-1** and **J-2**; ten rows added to `references/SOLUTIONS.md`, four
of them in the "searched, and nothing exists" section.

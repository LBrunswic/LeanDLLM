# Module contracts — the taxonomy

Generated from `spec/SCMDContracts.lean` and `spec/contracts-taxonomy.toml` by `python tools/contracts_taxonomy.py --write`. Do not edit this page: `tests/unit/test_contracts_taxonomy.py` fails when it and its inputs disagree. The judgements are in the sidecar; the review that motivates them is `doc/module-contracts-review.md`.

The sidecar was judged at `5280730 (spec unchanged through 06e8588), 2026-09-30, node1; MC.SRC.02, MC.SRC.04, MC.SRC.11, MC.SRC.12, MC.CON.05, MC.CON.06 and MC.CON.13 re-judged 2026-10-01 against corpus_v5d's branches`. Its scope, type, class, mode and conformance are judgements. The depth and evidence columns are derived from the spec, so they cannot drift.

## The facets

**Class.** Apply these rules in order; the first that applies decides:

1. structural, if the clause's content is a relationship between modules or repositories. It stays structural even with every value in it replaced by an opaque token.
2. otherwise intent, if a well-engineered pipeline without SCMD's claims, risks or task definition would state it differently, or not at all.
3. otherwise boilerplate.

A second class the clause also carries is listed under `also`.

| class | meaning |
|---|---|
| `structural` | its content is a relationship between modules or repositories: ownership, dependency direction, dataflow (who produces what for whom), division of labour, hand-off order, or how the seams compose |
| `intent` | it exists because of SCMD's thesis (C1-C3), its risk register (R1-R11) or its task definition. Changing it changes what the project claims or measures |
| `boilerplate` | any well-engineered ML or data pipeline would state it. Breaking it is a bug, not a threat to a claim |

| scope | meaning |
|---|---|
| `repo` | between repositories or branches: the builder, the constitution branch |
| `package` | a whole package: what it may import or spawn, and what it owns |
| `seam` | one module's output that another module reads as input |
| `unit` | one function, class or file |
| `artifact` | a persisted format: its layout, identity or schema version |
| `corpus` | the rows as a population: a property of every row, or of their distribution |
| `run` | one process's lifecycle: a training run or an evaluation campaign |
| `experiment` | a relation between runs, such as two matched arms |
| `config` | configuration values and their defaults |
| `system` | the whole pipeline, composed from its seams |
| `process` | how evidence is produced: tests, negative controls, gates |

| type | meaning |
|---|---|
| `shape` | layout, dtype, width or bound of data |
| `identity` | content ids, digests, keys, provenance, immutability |
| `version` | schema majors and compatibility between versions |
| `dependency` | who may import, spawn or call whom |
| `order` | what must happen before what: a state machine or a call order |
| `functional` | the input-to-output relation of a computation, or two implementations agreeing |
| `refusal` | reject rather than default or truncate (fail closed) |
| `determinism` | purity, seeding, bitwise reproducibility |
| `symmetry` | invariance or equivariance under a transformation |
| `soundness` | logical validity of the task: sufficiency, admissibility, verification |
| `coverage` | completeness: every X is in Y, every row is accounted for |
| `statistical` | a measured bound on a population: a rate, uniformity, near-duplicates |
| `termination` | bounded steps or rounds, and progress |

| mode | meaning |
|---|---|
| `normative` | states what must hold |
| `as-is` | models the code's current behaviour, defect included. Its `violated` tag marks the defect it models, not a failure to model it |

| conformance | meaning |
|---|---|
| `holds` | satisfied, with executable evidence |
| `holds-sampled` | satisfied on a measured sample, not shown for every row or case |
| `holds-unchecked` | satisfied today by reading or by scan; nothing executable checks it |
| `wrong-guard` | the property holds, but the guard that exists checks another expression |
| `unguarded-risk` | nothing checks it, and a configuration that is reachable would break it |
| `defect` | the code does the wrong thing at run time |
| `dependency-breach` | an import or ownership rule is broken |
| `doc-drift` | prose, a docstring or a comment contradicts the code |
| `decision-pending` | no code change can settle it without a maintainer ruling |
| `coverage-gap` | the tests leave part of the statement unexercised |
| `external` | checked only in another repository or branch |
| `planned` | not in force |

| depth | meaning |
|---|---|
| `P0` | a name, a type or a constant; no Prop, and no theorem touches it |
| `P1` | a Prop that restates the clause; no theorem touches it |
| `P2` | a theorem proves something about it; no `@headline` theorem touches it |
| `P3` | a `@headline` theorem touches it |

The evidence column is derived from the spec's tags. It lists every executable kind the clause cites: `test`, `gate`, `measured` and `order`. Without one of those it falls back to `code only` (a cited function exists), then `prose`, `external` or `planned`.

## Counts

| class \ depth | P0 | P1 | P2 | P3 | total |
|---|---:|---:|---:|---:|---:|
| structural | 2 | 7 | 1 | 4 | 14 |
| intent | 2 | 13 | 5 | 23 | 43 |
| boilerplate | 1 | 27 | 5 | 5 | 38 |
| **total** | 5 | 47 | 11 | 32 | **95** |

| scope \ class | structural | intent | boilerplate | total |
|---|---:|---:|---:|---:|
| repo | 3 | 3 | · | 6 |
| package | 5 | · | · | 5 |
| seam | 1 | 4 | 5 | 10 |
| unit | · | 16 | 13 | 29 |
| artifact | · | 2 | 12 | 14 |
| corpus | · | 13 | 3 | 16 |
| run | 2 | 1 | 3 | 6 |
| experiment | · | 4 | · | 4 |
| config | · | · | 1 | 1 |
| system | 3 | · | · | 3 |
| process | · | · | 1 | 1 |
| **total** | 14 | 43 | 38 | **95** |

| primary type \ class | structural | intent | boilerplate | total |
|---|---:|---:|---:|---:|
| shape | · | 5 | 6 | 11 |
| identity | 3 | 5 | 7 | 15 |
| version | · | · | 3 | 3 |
| dependency | 5 | · | · | 5 |
| order | 3 | · | 2 | 5 |
| functional | 1 | 10 | 6 | 17 |
| refusal | · | 2 | 5 | 7 |
| determinism | · | 1 | 3 | 4 |
| symmetry | · | 3 | · | 3 |
| soundness | 1 | 11 | 1 | 13 |
| coverage | 1 | 6 | 3 | 10 |
| statistical | · | · | 1 | 1 |
| termination | · | · | 1 | 1 |
| **total** | 14 | 43 | 38 | **95** |

| primary conformance \ class | structural | intent | boilerplate | total |
|---|---:|---:|---:|---:|
| holds | 3 | 22 | 16 | 41 |
| holds-sampled | · | 3 | 1 | 4 |
| holds-unchecked | 2 | 4 | 4 | 10 |
| unguarded-risk | 1 | · | 2 | 3 |
| defect | 1 | 3 | 9 | 13 |
| dependency-breach | 3 | · | · | 3 |
| doc-drift | · | · | 2 | 2 |
| decision-pending | 1 | 2 | · | 3 |
| coverage-gap | · | 1 | 1 | 2 |
| external | 3 | 8 | 3 | 14 |
| **total** | 14 | 43 | 38 | **95** |

| evidence \ class | structural | intent | boilerplate | total |
|---|---:|---:|---:|---:|
| test + gate + measured | · | 3 | 2 | 5 |
| test + gate + order | · | · | 1 | 1 |
| gate + measured | · | 5 | · | 5 |
| test + gate | · | 1 | 2 | 3 |
| test + measured | · | 2 | · | 2 |
| test + order | 2 | · | · | 2 |
| test | 3 | 15 | 18 | 36 |
| code only | 3 | 5 | 11 | 19 |
| prose | 2 | 1 | · | 3 |
| external | 4 | 11 | 4 | 19 |
| **total** | 14 | 43 | 38 | **95** |

## Structural clauses (14)

| id | subject | scope | type | also | depth | evidence | conformance | why |
|---|---|---|---|---|---|---|---|---|
| `MC.COM.05` | M1 owns the Lean runtime | package | dependency | — | P1 | prose | holds-unchecked | An ownership rule: exactly one package may start Lean. It holds today by scan (no subprocess outside scmd/lean starts lake, lean or the REPL), but it is prose-only and nothing executable checks it. |
| `MC.SRC.05` | the builder's release gate | repo | order, refusal | intent | P3 | external | external | The hand-off protocol by which one repository publishes data to the other. Its 'constitutional' precondition carries intent. |
| `MC.SRC.11` | row 7: a tokenizer-free database, and views over it | repo | identity, refusal | intent | P0 | external | external, unguarded-risk | Row 7 re-cuts the corpus seam into a tokenizer-free database and tokenizer-bound views, adopted on corpus/v5d-view. The Lean states only that a view build refuses a foreign database. The run half, refusing a shard whose view_id differs from the config's, is not built (CF-34). |
| `MC.CON.09` | Article 8: one admissibility contract on both sides of training | system | soundness | intent | P1 | external | decision-pending, external | A relationship between two modules: the corpus builder and the evaluator must share one boundary and one A. Today there are three As (CF-30). |
| `MC.CON.13` | Article 12: a database of declarations; training sets are views | repo | identity | intent | P2 | external | external | An architecture statement: the corpus is a stored reference graph, and a training set is a query over it. Built in scmdb/4 and in the v5d view, on an unmerged branch. |
| `MC.TOK.07` | M4 does not import M1 | package | dependency | — | P1 | prose | dependency-breach | A dependency direction. The breach is wider than CF-09 says: tok/cli.py imports scmd.lean eight more times (see the review's import graph). |
| `MC.ARC.09` | M3 imports neither M1, M2 nor M4 | package | dependency | — | P1 | test | holds | A dependency direction. It holds: the measured graph shows scmd.model importing scmd.common only. Only the M1 half is tested (CF-16). |
| `MC.TRN.01` | the run lifecycle | run | order | intent | P3 | test + order | holds | It orders the hand-offs between modules: M2's vocabulary contract, M5's GPU lease, provenance, then the store. Vocabulary-before-lease is GAP-RUNS-016's repair. |
| `MC.TRN.08` | M5 imports neither M1 nor M7 | package | dependency | — | P1 | test | dependency-breach, doc-drift | A dependency direction. run.py:1963 imports scmd.eval.inloop lazily, and inloop.py:67 imports scmd.train.evalspec at module level, so the two packages form a cycle. evalspec.py's prose contradicts itself (CF-20). |
| `MC.EVL.05` | the evaluation pipeline order | run | order | intent | P0 | test + order | holds | The cross-module hand-off: sampler (M3), then renderer with real names (M4), then verifier (M1), then repair (M3). In Lean it is a List constant; the order is checked by @order. |
| `MC.EVL.06` | every pass@k reaches the metric store | seam | coverage | boilerplate | P1 | code only | defect | A dataflow edge the design assumes, from M7 to M5's store, and the code does not have: pass@k goes to a JSON payload (CF-26). M6's passk_cells and ablation_rows therefore never fill from a real run. |
| `MC.EVL.07` | M7 never imports M9 | package | dependency | — | P1 | test | dependency-breach, coverage-gap | A dependency direction. eval imports rl at three sites, not two: agreement.py:81, cli.py:316 and cli.py:361. rl imports eval at module level, which makes a cycle. The cited guard never looks at scmd.rl (CF-29, WR-112). |
| `MC.SYS.01` | a compatible pipeline | system | identity | intent | P3 | code only | unguarded-risk | It composes the seams: tokenizer, shard, model and checkpoint must be bound to one another. The geometry limb is unchecked (CF-08), and a mismatch is silent misuse, not an error. |
| `MC.SYS.02` | who guarantees an emitted pointer names a BASE premise | system | functional | intent | P3 | code only | holds-unchecked | A division of labour: the model constrains support (heads.py:171 for absent slots, 206-211 for <mask>), the sampler commits within it, and the renderer names the slot. PointerError backstops pointers only: render drops a <mask> id silently (render.py DROPPED), and guidance breaks the support constraint (see MC.SMP.03). |

## Intent clauses (43)

| id | subject | scope | type | also | depth | evidence | conformance | why |
|---|---|---|---|---|---|---|---|---|
| `MC.COM.03` | corpus_id folds every row-deciding input | artifact | identity | boilerplate | P1 | test | holds, coverage-gap | Content addressing is boilerplate. The intent is the decision that the tokenizer and the ambient theory are part of the task's identity, which row 7 contests (CF-33). The Lean states injectivity, which is stronger than the single-input sensitivity the test checks. |
| `MC.COM.04` | two arms saw the same data | experiment | identity | — | P1 | test | holds-unchecked, coverage-gap | The matched-data rule is the comparison design behind the AR-vs-diffusion claim: two arms compare only on the same tokenizer, corpus and shard. The cited test records the identities and never compares two arms' identities. The three-identity diff exists, uncited, at report/s16.py:142. |
| `MC.ALP.01` | the V + K output space | seam | shape | structural | P2 | test | holds, coverage-gap | Pointers into BASE, disjoint from the vocabulary, are C1's selection mechanism. M2, M3, M4 and M7 all share this alphabet. The theorem proves only that the Fin encoding is a bijection. |
| `MC.KER.01` | sufficiency as the verifier checks it | corpus | soundness | — | P3 | gate + measured | holds-sampled | It defines the task: some proof cites only BASE and A. For the corpus it is measured by the 200-target gold oracle, not established per row. |
| `MC.KER.02` | hypothesis-style sufficiency (whitepaper §3 v1.2) | corpus | soundness | — | P3 | prose | decision-pending, external | The whitepaper's form of the task. The builder certifies it, and the verifier elaborates a different substrate (CF-31), so which one is the contract is a ruling. The whitepaper disagrees with itself: §3 poses it, and §7.1 calls the fork open. |
| `MC.SRC.01` | every row a source hands the trainer is sufficient | seam | soundness | structural | P3 | gate + measured | defect, holds-sampled | The one promise every source makes to the trainer. On the as-built path no per-row check establishes it: the cited guard is the count check that MC.SRC.08 and cex_bookkeeping show buys nothing, and the project's own ledger measures it false on a fraction of rows. |
| `MC.SRC.02` | the scmdb roundtrip certificate | repo | soundness | — | P3 | external | external | The builder's per-row kernel certificate: the gold term still checks with every premise reduced to an axiom, save those a proof by well-founded recursion needs real (`transparent`, since 6755c9d; 1 row of the compliance subset's 8,355). |
| `MC.SRC.03` | the scmdb premise partition | repo | soundness, coverage | — | P3 | external | external | Every constant the gold term cites is a premise or ambient: the second half of the sufficiency certificate. |
| `MC.SRC.04` | a view's BASE covers the premises; distractors are never cited | corpus | coverage, soundness | — | P3 | test | holds, coverage-gap | It makes a row both solvable and honest: every premise is presented, and no distractor is secretly load-bearing. The cited test checks draws against the deps list on a synthetic pool, never against the proof. 'BASE holds every premise' is untested. A corpus_v5d view does not promise that half: its BASE is the text's depth-1 set (MC.SRC.12). |
| `MC.SRC.07` | the builder's role partition | repo | functional | — | P0 | external | external | Which constants are premises, vocabulary or ambient decides what the model points at and what it spells. The clause is only the Role type: the rule roleOf is untagged, and no theorem uses it. |
| `MC.SRC.09` | the S3 gold oracle | corpus | soundness, statistical | — | P3 | gate + measured | holds-sampled | The hypothesis the as-built path's sufficiency rests on. It was measured at 1.000 on 200 targets, and it is proved for no row. |
| `MC.SRC.12` | a v5d view row's gold oracle | corpus | soundness, statistical | — | P3 | external | holds-sampled, external | The evidence a view row carries, since its BASE is read from the text and the release's kernel certificate does not reach it (cex_view_surplus). It passed on every row of the compliance subset's view, it is pre-registered on a pinned 1,000 of the full database, and it is proved for no row. |
| `MC.CON.01` | Article 1: a constant is one token | corpus | shape | — | P3 | external | external | Constants are references, never names. This representation choice turns premise selection into a pointer decision. |
| `MC.CON.02` | Article 2: A is declared by exact name | corpus | soundness | — | P1 | external | decision-pending, external | It fixes the ambient theory. Three definitions of A exist today (CF-30), and choosing one is a ruling. |
| `MC.CON.03` | Article 3: BASE carries the boundary minus A | corpus | coverage | — | P3 | external | external | It is what makes Article 1 total (art3_makes_art1_total). |
| `MC.CON.04` | Article 3: the kernel term's references are recorded | corpus | coverage | — | P1 | external | external | It records the term-level boundary beside the source-level one. Its surplus is reported, not required. |
| `MC.CON.05` | Article 4: canonical locals | corpus | shape | — | P1 | external | external | Local names become positional, which extends the anonymisation decision to binders. Deferred to corpus_v5d by row 4 and built there: the database renames every binder, and its row check refuses a row the rename breaks. |
| `MC.CON.12` | Article 11: every slot is true | corpus | soundness | — | P3 | external | external | A false slot trivialises every target (false_slot_trivializes), which is why the near-miss tier was withdrawn. |
| `MC.CON.14` | Article 13: comments are not data | corpus | coverage | — | P1 | external | coverage-gap, external | It decides what the model learns from. The stream half is live; the attestation half fails, because no tokenizer card carries a fit_text record (CF-12). |
| `MC.TOK.08` | render_proof names the real premise | seam | functional, refusal | structural | P3 | test + gate + measured | holds | Here the model's randomised-name view meets Lean's real names: the opaque-names design lives in this function, and PointerError is the renderer's share of MC.SYS.02. |
| `MC.SHD.02` | the vocabulary contract | seam | identity | boilerplate | P3 | test | holds, coverage-gap | Tokenizer-id agreement alone is boilerplate. The intent half is V as the pointer offset: it exists only because of the pointer convention, and it is the half GAP-RUNS-016 broke. |
| `MC.SHD.03` | dependency-indexed disk labels | artifact | shape | — | P3 | test | holds | Disk labels index the dependency list, so slots can be re-dealt every epoch without rewriting the shard: the per-epoch shuffle design. The stated bound j < D_MAX is loose; Example.check enforces j < \|deps\| <= K_MAX, and the loose bound is what misled CF-07. |
| `MC.SHD.04` | assembly re-points dependencies to slots | unit | functional | — | P3 | test | holds | The per-epoch deal, proved to preserve the rendered proof (repoint_render) and to lose nothing (repoint_injective). |
| `MC.SHD.05` | K is raised, never is gold truncated | unit | refusal, functional | — | P3 | test | holds | It keeps every per-epoch row sufficient: the gold premises always fit in BASE. raiseK matches assemble at K_CHOICES. raiseK_within_kMax assumes a drawn K, whereas the FixedK ablation accepts any k >= 1, and by reading, collate truncates a k above 64 silently. |
| `MC.SHD.06` | a uniform, injective slot deal | unit | symmetry, statistical | — | P1 | test | holds, coverage-gap | It removes positional tells: the gold is never first. The Lean models injectivity only; the uniformity the tests check is not modelled. |
| `MC.SHD.07` | randomised slot names are pure | unit | determinism | — | P1 | code only | holds-unchecked | Randomised slot names (statement names must not be memorisable) are an SCMD decision; purity is the reproducibility half. The only citation is the function names_for. |
| `MC.SHD.10` | trainable = train side of every split | corpus | coverage | — | P2 | test | holds, coverage-gap | It follows from scoring one checkpoint on three held-out populations (file, temporal, novel_premises). |
| `MC.ARC.01` | the output width is V + K_MAX | unit | shape | — | P0 | code only | holds-unchecked | A joint vocabulary-and-pointer softmax is the pointer-head design (R9). The clause is a def, and its only citations are functions. |
| `MC.ARC.02` | the AR arm is the same config with causal set | experiment | identity | — | P2 | test + measured | holds | The matched autoregressive baseline differs in one field: the design of the comparison. |
| `MC.ARC.03` | K is an input shape, never a weight's | unit | symmetry, shape | — | P3 | test + measured | holds | Set-conditioning: the pointer head is generic in K. The Lean Forward type does not model 'no parameter has a K-sized axis'; the test and the S9 row, which carries a verdict, do. The row is not a required measurement (CF-17). |
| `MC.ARC.04` | slot equivariance | unit | symmetry | — | P3 | test + gate + measured | holds, coverage-gap | §5.1's structural claim; shuffle_invariant turns it into the BASE-shuffle ablation's outcome, for greedy decoding. The cited tests use an all-<mask> canvas, so committed pointer ids on the canvas, which Canvas.relabel is about, are never relabelled. |
| `MC.ARC.05` | the output constraint: no <mask>, no absent slot | unit | functional | structural | P3 | test | holds | R9's mitigation, and the model's share of MC.SYS.02's division of labour. |
| `MC.ARC.06` | MATCHED_FIELDS covers every shared knob | experiment | coverage | — | P1 | code only | defect | A matched comparison is only matched on the fields it lists. CF-13 names dropout_dec, p_tac and k_choices; re-verification finds beta1, beta2, eps, schedule_total_steps and the eleven P17 optimiser-arm knobs missing too, so a pair differing in any of them reads as matched. |
| `MC.ARC.10` | the MDLM NELBO objective | unit | functional | — | P1 | gate + measured | holds | The 1/t-weighted masked objective, with TARGET and BASE never corrupted, is the training rule C2 rests on. The Lean body (0 < t ≤ tMax over Nat) models none of it. |
| `MC.TRN.06` | the pointer guard | run | refusal | — | P1 | test | holds | A backstop that exists only because pointer supervision can go silently dark (GAP-RUNS-016). |
| `MC.SMP.01` | a denoising step: carry-over and progress | unit | functional, termination | — | P3 | test | holds | Carry-over makes repair local (C3) and bounds every chain (steps_le_length). |
| `MC.SMP.04` | <pad> is excluded from ranking | unit | functional | — | P1 | test | holds | R10's mitigation: an over-confident <pad> tail cannot end a proof early. |
| `MC.SMP.05` | repair is local and bounded | unit | functional, termination | — | P3 | test + gate | holds, coverage-gap | C3. repair_is_local derives locality from carry-over alone. |
| `MC.SMP.07` | the AR arm is one unmasking order | unit | functional | — | P2 | code only | holds-unchecked | It lets every Step theorem cover the matched AR arm. The only citation is ArSampler.sample. |
| `MC.EVL.02` | Codex's pass@k estimator, with n > k | unit | functional | — | P2 | test + gate + measured | holds | The evaluation metric, with SCMD's own variance rule n > k. Verified pass@32+ is the ranking key. |
| `MC.VER.01` | the axiom check *(as-is)* | unit | soundness, refusal | — | P3 | code only | defect, coverage-gap | The axiom audit is what makes 'verified' exclude native_decide. The Lean models its fail-open behaviour as written (CF-27). There are seven fail-open paths, including a reply reworded without 'depends on axioms:'. A unit test's fake session pins fail-open implicitly. No normative fail-closed clause exists. |
| `MC.VER.02` | verified = admissible ∧ correct ∧ axioms_ok | unit | soundness | — | P3 | gate + measured | holds | It is the only success pass@k may count, and so the definition of the headline metric's numerator. |
| `MC.SYS.03` | a matched comparison | experiment | identity, coverage | — | P1 | test | holds, coverage-gap | R4's comparison rule: MC.COM.04 plus MC.ARC.06. Its field list inherits CF-13's gap. |

## Boilerplate clauses (38)

| id | subject | scope | type | also | depth | evidence | conformance | why |
|---|---|---|---|---|---|---|---|---|
| `MC.COM.01` | readers of every versioned artifact | artifact | version, refusal | — | P1 | test | holds, coverage-gap | Refusing an unknown schema major is ordinary versioned-format discipline, nothing SCMD-specific. The cited require_schema is on neither the shard reader's path nor the test's; only the manifest's inline check at major + 1 is exercised. |
| `MC.COM.02` | schema evolution within a major | artifact | version | — | P1 | test | holds, coverage-gap | Additive-only evolution is schema hygiene. The Lean models only that fields are never removed. The cited golden test is a tripwire that fires on any change, bump or no bump. The on-disk dtype (uint16, hard-coded in shard.py) lies outside it. |
| `MC.SRC.06` | a release is never overwritten | artifact | identity | — | P2 | external | external | Immutable publication of versioned releases is standard practice. |
| `MC.SRC.08` | build.py's sufficiency count check *(as-is)* | unit | coverage | — | P3 | code only | defect | This is not a contract. It describes a bookkeeping check (gold slots = deps), and its @violated marks the defect it describes (CF-04). The contract it falls short of is MC.SRC.01 together with Article 6. |
| `MC.SRC.10` | deps keyed by name; the shard is not self-contained | artifact | identity | structural | P1 | code only | defect | Key uniqueness is basic data engineering, and the Lean body is identical to MC.CON.10's. The docstring's structural half is not modelled: a run reads M1's records and deps live, so the shard is not self-contained. |
| `MC.CON.06` | Article 5: every row-deciding input is folded | artifact | identity, coverage | — | P1 | external | external | Every input that decides a row is named and hashed. This is standard reproducibility practice, codified as an article. On corpus/v5d-view a run compares no view_id (CF-34). |
| `MC.CON.07` | Article 6: refuse, never default | corpus | refusal | — | P1 | external | defect, external | Fail-closed construction is good practice. The as-built path defaults a missing deps record to the empty list (CF-04). |
| `MC.CON.08` | Article 7: every row is accounted for | corpus | coverage | — | P1 | test | coverage-gap, external | Input = emitted + itemised refusals is data accounting. The cited test asserts only that n_dropped is the sum of its counters, which is the property's own definition. Its fixture (0 blocks, 0 emitted, 91 dropped) breaks the clause's identity and still passes. WR-122 found corpus_v3's itemisation 2,037 short. |
| `MC.CON.10` | Article 9: rows keyed by position | artifact | identity | — | P1 | test | defect, external | The same rule and the same Lean body as MC.SRC.10, filed twice. The split code already obeys it; the deps join does not. |
| `MC.CON.11` | Article 10: every guard ships a failing control | process | coverage | — | P1 | external | external | A negative control for every guard is test-engineering practice. |
| `MC.TOK.01` | the frozen vocabulary layout | artifact | shape | intent | P1 | test | holds | Specials at fixed ids are ordinary. The 'no <ptr:*> token' half restates MC.ALP.01's intent. |
| `MC.TOK.02` | encode/decode round trip | unit | functional | — | P2 | test + gate + measured | holds, coverage-gap | A lossless tokenizer is a precondition for emitting indentation-sensitive Lean (GAP-TOK-001), not a thesis choice. The cited fixture covers four artifacts; ms16ks and ms16kv4 are absent. |
| `MC.TOK.03` | the layout codec refuses ambiguous text | unit | refusal | — | P3 | test | holds | Input validation that refuses rather than corrupts. |
| `MC.TOK.04` | the HF and pure implementations agree | unit | functional | — | P1 | test | defect, coverage-gap | Two implementations of one function must agree. They disagree on literal special spellings (CF-10), and parity is untested on two artifacts (CF-11). |
| `MC.TOK.05` | a tokenizer's content id | artifact | identity | — | P1 | code only | holds-unchecked | Content addressing. The only citation is the function tokenizer_id; no test is cited. |
| `MC.TOK.06` | ms32k extends ms16k id for id | artifact | version | — | P1 | test | holds, coverage-gap | Nested vocabularies are a compatibility property of two shipped artifacts. The cited test decodes single ids on every 97th id, and a single id cannot tell '▁quot' from 'quot'. The property holds over all 16,384 ids by token-string comparison (re-verified). |
| `MC.SHD.01` | shard geometry agrees with the model tier's | seam | shape | — | P1 | test | unguarded-risk, coverage-gap | A reader must check the shape it reads. Nothing compares a tier's lt, ly, lp or k_max with the shard's (CF-08, confirmed). PILOT_V5 on a corpus_v2 shard runs silently: 5,248-token memory against the tier's 2,944, pointer slots clamped, and MFU computed from the wrong geometry. No shipped config selects PILOT_V5. |
| `MC.SHD.08` | per-epoch assembly is pure | unit | determinism | — | P1 | test | holds | Reproducibility of data loading. |
| `MC.SHD.09` | batch dtypes across M2 to M5 | seam | shape | — | P2 | test | holds | A dtype contract at a seam: merely types. |
| `MC.SHD.11` | no leakage; near-duplicates bounded | corpus | statistical | — | P1 | test + gate | holds, coverage-gap | Train/test hygiene. The Lean models only exact membership; the near-duplicate bound is a gate, not a statement. |
| `MC.SHD.12` | pointer labels fit uint16 | artifact | shape | — | P1 | code only | doc-drift | A dtype bound on the shard format. The guard is the right one: every written example passes Example.check, which bounds a disk label below V + K_MAX (scmd/data/shard.py:229-247). The stale text is schemas.py:127-128 ('D_MAX bounds the label alphabet above V') and this clause's own model. |
| `MC.ARC.07` | batch K never exceeds the model's k_max | seam | shape | — | P1 | code only | unguarded-risk | A bounds check. It holds for every batch whose K was drawn from K_CHOICES (raiseK_within_kMax). Any other batch is silently clamped (CF-14): a CPU probe ran PILOT_V5, whose k_max is 32, on a K = 64 batch without error, mapping slots 40 and 63 both to 31. |
| `MC.ARC.08` | one default per knob (p_tac) | config | functional | — | P1 | code only | doc-drift | A single source of truth for defaults. The objective says 0.5 and base.toml says 0.0 (CF-15). Every production MdlmObjective passes p_tac explicitly, so the 0.5 is never used, and base.toml's stated reason (GAP-M5-007) is stale. The Lean body is 'a = b'. |
| `MC.TRN.02` | provenance is complete; a gate run is clean | run | identity | — | P1 | test | holds, coverage-gap | Reproducible provenance, and a clean tree for gated evidence. |
| `MC.TRN.03` | a checkpoint is valid only with its marker | artifact | identity | — | P1 | test | holds | An atomic-write marker checked against a digest. |
| `MC.TRN.04` | bitwise resume | run | determinism | — | P3 | test + gate + measured | defect, coverage-gap | Reproducibility across a restart. By reading (not run): a fresh-process resume rebuilds MdlmObjective(seed=spec.seed), so the t and mask draws replay from the start (CF-18). The gated probe draws from the global RNG, so it cannot see this, and objective.py:411-412 wrongly says [S11] checks it. |
| `MC.TRN.05` | the optimizer step order | unit | order | — | P2 | test + gate + order | holds | A standard training step: the norm before clipping, then one EMA update per step. The code holds on both. @order is a lexical first-occurrence check: it sees SAM's clip_grads_ first, sees opt.step only in the no-scaler branch, and ignores unscale_. The Lean models only the counters. |
| `MC.TRN.07` | the in-loop eval schedule is honoured | run | order | — | P1 | code only | defect | A configured schedule should run. at_step_zero never fires (CF-19), yet it defaults to True and three configs set it. |
| `MC.TRN.09` | eval samples inside the EMA weights | seam | functional | — | P1 | code only | holds-unchecked | Evaluating the EMA weights is common practice. The Lean body is 'a Bool = true', and the only citation is load_eval_model. |
| `MC.SMP.02` | the block-quota schedule | unit | termination | — | P3 | test | holds | A schedule that never overdraws: ordinary correctness. _quota matches the model as a function, but block_quota_completes is stronger than the loop. In code a step can take fewer than its quota, and completion comes from the last-step override and the post-loop fill. |
| `MC.SMP.03` | the sampler never returns <mask> | unit | functional | — | P1 | code only | holds-unchecked, defect | Output completeness. The main path fills every masked position; the only citation is the function sample. |
| `MC.SMP.06` | tempered draws are seeded | unit | determinism | — | P1 | test | defect | Reproducible sampling. The repair loop's rounds sample at T = 0.7 with no generator (CF-22). Latent: no production EvalHarness passes repair=. |
| `MC.SMP.08` | frames_of's reconstruction rule *(as-is)* | unit | functional | — | P3 | code only | defect | It models frames_of as written, reading 0 as never revealed. reconstruct is the normative reference, and framesOf_correct_iff locates the gap (CF-23). Latent: nothing emits repair-survivor resolved_at, and no AR trajectory dump exists. |
| `MC.SMP.09` | guidance requires an unconditional batch | unit | refusal | — | P1 | code only | holds-unchecked | Refuse an incomplete call; the refusal is real (sample.py:523). What it guards is broken: with an unconditional batch, guided logits go NaN (see MC.SMP.03). CF-25's 'never exercised' understates it. |
| `MC.EVL.01` | protocol refusals at configuration time | unit | refusal | intent | P2 | test | holds, coverage-gap | Validating a config early is ordinary. Its k < n limb is SCMD's pass@k rule (MC.EVL.02). |
| `MC.EVL.03` | a pass@k row never holds the naive estimate | artifact | shape | intent | P0 | test + gate | holds | Type discipline for metrics: estimators are kept apart. The clause is a structure with no property. |
| `MC.EVL.04` | the protocol's temperature reaches the sampler | seam | refusal | — | P1 | test | holds | Configuration must reach the component it configures, or the call is refused. |
| `MC.VER.03` | stage 1 rejects only what it can justify | unit | soundness | — | P1 | test | holds-sampled, coverage-gap | A fast path must never change the verdict: an optimisation-soundness rule. The cited test is weak: its fake session has no infotree, so stage 2 reuses stage 1's lexer. The real evidence is the S17 pass@1 audit: 35 stage-1 rejections re-verified without stage 1, and none closed (GAP-RUNS-008). |

## Where this taxonomy disagrees with the spec (3)

The spec's status is its strongest tag. Each row below is a clause whose judged conformance says otherwise, and why. Each is a correction the spec should take, or a judgement the maintainer should overrule.

| id | the spec says | judged | why |
|---|---|---|---|
| `MC.SRC.01` | enforced | defect, holds-sampled | The spec files it `enforced`, and the dashboard would level it certified, both on shard.sufficiency_frac = 1.0, which is the count check. GAP-RUNS-008 (reports/gaps/S17.json, open) measures 12,997 of corpus_v2's 196,929 parsed blocks (6.60%, a lower bound; 1.67% over the population S3 extracted) whose gold proof cites a premise its own BASE does not contain. The spec cites neither GAP-RUNS-008 nor GAP-RUNS-009. |
| `MC.SHD.12` | violated | doc-drift | The spec tags it @violated CF-07, saying the guard checks V + K_MAX where the disk format needs V + D_MAX. Re-verified: len(deps) <= K_MAX and j < len(deps) are enforced for every example written, so V + K_MAX is exactly the needed bound and D_MAX bounds nothing. CF-07 is refuted; the fix is prose (schemas.py:127-128, this clause, MC.SHD.03), not code. |
| `MC.SMP.03` | enforced | holds-unchecked, defect | The spec files it enforced with no @violated. On the guided path it fails: decode emits -inf at MASK_ID (scmd.py:826), so u + w(c - u) (sample.py:570) is NaN there, argmax returns the <mask> id at T = 0, and multinomial raises at T = 0.7. The comment at sample.py:566-568 says the opposite. This is latent, since nothing runs guidance (CF-25). |

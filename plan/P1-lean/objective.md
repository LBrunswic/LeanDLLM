# P1 — lean · M1 `scmd.lean`

> **Objective.** Lean becomes a **library**, not a subprocess. A REPL pool that poisons a session on
> timeout instead of desynchronising it; the corpus extracted in its *true prefix environment*;
> dependencies resolved through the real environment with **zero local hypotheses**; and a two-stage
> verifier whose gold-proof oracle is 1.000.
>
> **Stages:** S1, S2, S3 · **Depends on:** P0 · **State:** green

This is the expensive module — roughly 9 of the plan's ~34 build days. §11's "P0 = 2–3 days, CPU" is
the *compute* cost of extraction, not the cost of a tested extraction module.

**The keystone deliverable is a fixture, not a function.** `tactic_spans(repl_tactics,
proof_source, base)` is **pure** — it takes REPL JSON, not a session. Committed verbatim infotree
JSON lets P2, P3, P4 and P7 test masking, repair and alignment with **no live Lean**. That edge is
why the rest of the project is testable on any machine.

---

## Module contract — M1 `scmd.lean`

**Owns** every `lake` / `lean` / `repl` subprocess. Nothing else in the repo may spawn one.

**Must not own** tokenisation, tensors, retrieval or denylists, or any notion of a "certificate".

One deliberate exception at the other end: `scmd/data/nearmiss.py` is the one M2 module that *talks
to* Lean — it asks `scmd.lean.pool` for sessions and `scmd.lean.env_cache` for the context cut, but
never spawns anything. The driver lives in M2 because M1 importing M2 would be a cycle.

---

## S1 — REPL driver, GAP-M1-001 fix, `ReplPool`

**Builds.** `repl.py` vendored from `/home/maxbrain/LeanAI/benchmark/lean_repl.py` with the three
`Path(__file__).parent.parent`-derived constants replaced by an injected `LeanPaths`, plus
`run_file()`; the GAP-M1-001 fix; `ReplPool`; the REPL cloned and `lake build`-ed at `0cc6026` on
node1; the mathlib copy frozen `chmod a-w`.

**`ReplPool`** — `map` / `map_ordered`, per-job timeouts, crash → restart → retry-once, recycle
after 500 jobs or 1.5× Pss growth. **A timeout kills and replaces the worker**, because the
request → reply stream desynchronises.

**Exit criteria.** REPL builds on node1; import ≤ 25 s and a reused command < 2 s; a timeout poisons
the session; 8 threads × 20 commands never cross-attribute; 16 workers ≥ 10× single-session;
steady-state Pss per worker measured (this is what sets pool size under 94 GB); 0 orphans after 100
induced crashes.

---

## S2 — declaration extraction, tactic spans, committed fixtures

**Builds.** `extract.py`, `lean_src/DumpModuleDecls.lean`, `tactics.py`, `cli fixtures`; the
full-corpus extraction.

**Approach.** `extract_file` / `extract_corpus` via `{"path": f, "allTactics": true}` — the whole
file in its **true prefix environment**, so there is no bracket-depth scan and no `DECL` regex.
`dump_environment` yields the premise universe and `stmt_canonical` (`name : type`, pretty-printed
from the environment — **premise slots are rendered, never sliced from source**).

**Exit criteria.** ≥ 183,482 theorem headers; ≥ 182,250 (stmt, proof) pairs — *the regex baseline is
a floor the REPL must beat, not a target*; **span extraction reproduces the REPL's own `tactic` text
byte-exactly**, including a `𝕜` / `∀` / `⟨⟩`-before-tactic case that a byte-indexed implementation
fails; the outermost antichain tiles the proof; `corpus_mini` covering all ten categories.

**`cli fixtures`** emits `tests/fixtures/corpus_mini/` deterministically: 60 declarations stratified
over zero-dep, `simp`-canonicalisable, > 384-token, nesting-depth-≥2, Unicode-heavy, dot-notation,
`open`-shortened, the `|deps|` ≈ 200 outlier, `calc`, `conv`; plus 20 **over-count traps** with
`must_not_contain`, and 20 broken proofs carrying the REPL's actual error positions.

---

## S3 — dependency resolution, canonicalisation, ambient `A`, the verifier

**Builds.** `deps.py`, `canon.py`, `ambient.py`, `verify.py`, `env_cache.py`; the corpus
canonicalisation run.

**`resolve_deps`** is §3.1(a) done properly, fixing the Appendix-A over-count: collect identifiers
excluding tactic-name positions → drop everything bound in scope (statement binders, `intro` /
`obtain` / `rcases` / `have` / `set` / `let`, `fun` binders, `case` labels, `this`, `‹…›`) → resolve
through `EnvIndex` honouring the file's `open` / `namespace` chain → drop ambient `A` → drop self →
dot-notation resolves only on inferable globals.

**`Canonicaliser`** pins §3.1's under-specified `d₁…dₙ`: rewrite the automation call to its `?`
variant (`simp?`, `aesop?`) and harvest the `Try this: simp only [...]` info message; fall back to
per-tactic `usedConstants`. `omega` / `decide` / `ring` / `norm_num` / `positivity` / `linarith`
have no `?` variant and go straight to the `automation_only` bucket. **Hard rule: accepted only if
the REPL confirms the rewrite still closes the original goal in the original environment.**

**`AMBIENT_V1` is data**, versioned in git — structural and automation tactic sets, allowed axioms
`propext, Classical.choice, Quot.sound`.

**`verify()` is a two-stage gate**: `closed ∧ admissible ∧ axioms_ok`, run in a **per-file header
environment where the target does not exist**. §9 says "verified pass@k" but only §3 says references
must come from `B ∪ A`; without stage 2 the metric measures a different task, and a model citing the
target itself would score.

**Exit criteria.** 60/60 exact dep-set equality; **zero local hypotheses in any output**; every dep
∈ `∪ usedConstants`; a wrong `simp only` rejected; canonicalisation idempotent and the statement
byte-identical; K=64 coverage ≥ 99.6%; zero-dep reduced and mean `|deps|` increased by
canonicalisation; the verifier's five-case matrix; **gold-proof oracle 200/200**.

**Artifacts.** `$data_root/corpus/deps_v3/deps.jsonl` (one JSON line per module) and
`$data_root/corpus/canon_v1/canon.jsonl`. Both re-derivable with no Lean toolchain via
`python -m scmd.lean.cli deps-summary`.

---

## What re-enters this phase later

- **P7/S15** — `verify()` must construct **hypothesis-style targets** with the instance's randomised
  binder names, and the 200-fixture oracle runs on the *rewritten* gold proofs. This is contingent
  on P3's substrate fork; if the fork lands on substitute-back, `verify()` is unchanged.
- **GAP-M1-002's ledger entry** still reads `open` although `scmd/lean/tactics.py` implements the
  fix. Settle the record, do not re-implement.
- **`AMBIENT_V1`** — eleven tactics in `STRUCTURAL_TACTICS` meet `AUTOMATION_TACTICS`' own stated
  criterion (`references/lean/OPEN.md` L-1). Whether it matters depends on where the split is
  consumed, which is one grep and is deliberately **not** done: a knowledge base does not silently
  retune a frozen `A`.

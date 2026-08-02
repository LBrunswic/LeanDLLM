# P1 — caveats · do / don't

Every one of these was learned by running something. Each names its source; numbers are snapshots.

> **Before rediscovering a Lean fact, read `references/lean/INDEX.md`.** Every stage in this phase
> learned Lean the hard way and all of it was one REPL command away. A behavioural claim there is
> pinned by a **probe** (`scmd/lean/probes.py`, 46 of them) whose reply is recorded and re-run live
> in the `lean` tier. **A failing probe is a fact about Lean having changed, not a stale fixture.**

---

## S1 — the REPL is a stream, not a function

### 1. A timeout must poison the session

`ReplSession.send` returned correctly on timeout but abandoned a reader thread on the shared stdout.
Measured: the next command was correct but took **9.16 s instead of 0.08 s**, and two abandoned
readers can cross reply ↔ request. (GAP-M1-001.)

> **Do** kill and replace the worker on timeout.
> **Don't** treat a timeout as "not clean" — it is a distinct classification, and `[S1]`'s
> `do_not_proceed_if` gates exactly that confusion.

### 2. Pool size is RAM-bound, not core-bound — and `Rss` lies

Measure with **`Pss` from `/proc/<pid>/smaps_rollup`**, not `Rss`, which double-counts the ~5.8 GB
of shared mmapped oleans across every worker. Measured throughput on node1: **15.09× at 24 workers,
~0.74 GB marginal Pss per worker** — CPU-bound, not RAM-bound, at that size.

### 3. `elan` / `lake` / `lean` are not on node1's non-interactive PATH

They live in `~/.elan/bin`. Every unit and every `ssh node1 <cmd>` sets it.

---

## S2 — extraction

### 4. `infotree: "full"` is mandatory, and there is no cheaper rung

The cheaper `"original"` returns **zero** declarations: it filters out the `CommandInfo` declaration
roots. The "size ladder" question is therefore closed.

What works instead: never *retain* a full infotree; a heavy-file admission gate (`HeavyGate`, 8 of
16 workers); size-scaled timeouts; interleaved scheduling. Sixteen concurrent heavy files reached
71 GB of 94 and blew every budget; the shipped configuration holds ~36 GB.

*Probes: `T-infotree-original-drops-roots`, `T-infotree-full-keeps-roots`.*

### 5. `set_option … in` / `open … in` / `variable … in` **nest** the declaration

Reading only infotree roots lost **9,636 theorem headers — 5.2%** — spread over 2,855 files so
thinly that no per-file check saw it. `wrapped_decl` unwraps a level at a time.

**The wrapper text is kept as `prefix_source`**, because a proof that only elaborates under
`set_option maxHeartbeats 400000 in` will not verify without it. **S3's verifier must re-emit the
prefix.**

### 6. `private` declarations are in the corpus and are never premises

2,736 of them, recovered via `privateToUserName?`. They are legitimate TARGETs and never premises —
no other module can cite them — so §7's premise universe must filter on `is_private`.

*Note: `references/lean/notes/names-and-visibility.md`; probe `E-private-name-mangling`.*

### 7. 177 files do not elaborate cleanly, and it is not heartbeats

40 more have failing decl dumps. The lakefile sets no heartbeat option and a 14-file sample contains
zero heartbeat failures. It *does* set `pp.unicode.fun`, `autoImplicit false` and
`maxSynthPendingDepth 3`, and re-applying those fixes most of the sampled files with a real
elaboration error. `env_cache.declaration_context` re-applies all three, so S3's verifier is
unaffected.

Instrumented 2026-08-01 (`tools/measure/nonelab_audit.py`): the population partitions as **177 total
= 137 elab-error + 39 dump-only + 1 neither**. A seed-0 re-draw measured 7 of 11 real errors cleared
and 2 of 14 dump-only — **the mechanism holds; the published fractions were draw-dependent**, and
saying so is the correct disposition.

> **Do** state a rate with its draw when it came from a sample.
> **Don't** quote a sampled fraction as if it were the population's.

### 8. Tactic spans are codepoint-indexed and nested

REPL `Tactic` spans are `{line, column}` in **codepoints**, and `InfoTree.tactics` returns **nested**
nodes for combinators — "spans tile the proof" holds only for the outermost antichain. A
byte-indexed implementation passes the ASCII case and fails on `𝕜`. (GAP-M1-002; `tactics.py`
implements the fix, the ledger entry was never updated.)

Bonus the REPL gives you free: each tactic's **text** and its **`usedConstants`** — an oracle for
span extraction and for the Appendix-A over-count bug.

---

## S3 — dependencies, canonicalisation, verification

### 9. A dotted declaration NAME opens its own namespace

`theorem Foo.b : True := a` resolves `a` to `Foo.a`; `theorem b2` does not. **16.2% of mathlib
declarations** write part of the namespace into the name, and reading the namespace as `full_name`
minus `source_name` silently mis-resolves **all of them**.

`namespace_of` is `full_name` minus its **LAST** component.

*Probe: `E-dotted-decl-opens-namespace`.*

### 10. `Target.render` must preserve the prefix and the value separator

Renaming to a bare `scmd_target` moves the proof out of its namespace. And the separator is not
always `:=` — it is `=>` for equation-compiler alternatives and structure fields, `<|` for a piped
value. `value_sep` carries it verbatim.

### 11. The cheap verifier stage may only reject what it can justify

It has no `usedConstants`, so it must **defer** on an ambiguous name; and its lexer must skip
comments and dot-notation on a term, or it rejects correct proofs for premises that exist only in
prose.

The 8.6% dot-on-local sibling figure in `verify.py` is superseded corpus-wide by
`tools/measure/dot_on_local_rate.py`: **0.49%**.

### 12. `verified` is three conjuncts

`closed ∧ admissible ∧ axioms_ok`. **`native_decide` is clean, error-free and `sorry`-free, and only
`#print axioms` sees it.**

*Note: `references/lean/notes/kernel-and-axioms.md`; probes `K-native-decide-axioms`,
`K-sorry-axioms`.*

### 13. A declaration's context must be built as a CHAIN, never per target

The contexts of one file's targets are nested, and **the REPL retains every environment it creates**
whatever a cache does with its reference. Elaborating the full prefix per target took node1 from
90 GB available to 2 and had to be killed. Elaborating one prefix per chunk plus a small delta per
target ran the same work in **13.9 min with memory flat at 87 GB**.

> **Do** cut the chain at `char_end` so a premise is in scope for anything derived from it.
> **Don't** hold a `ReplSession` reference and assume the environment is collectable.

### 14. Source-level dependencies are not kernel-level ones, and the gap is large

A `simp` proof whose source names **zero** premises consumes **16 constants**, one of them an
ordinary mathlib lemma (`add_zero`); the same theorem proved explicitly consumes 2. The default simp
set is **97,393 lemmas** — 27% of the premise universe, reachable by one admissible token without
occupying a `BASE` slot.

That is **R7** measured, and the mechanism behind §3.1's 25.8% zero-dependency proofs. It is not a
defect in this phase; it is the thing R1/R3/R7 are read against.

*Notes: `sufficiency-source-vs-kernel.md`, `ambient-reach.md`.*

---

## Do / don't, condensed

| do | don't |
|---|---|
| Ask `references/lean/` first; add a probe when it does not know | Infer Lean behaviour from a name or from another prover |
| Keep `tactic_spans` pure and fixture-driven | Let a downstream module need a live session to test |
| Re-emit `prefix_source` before verifying | Assume a declaration's text is self-contained |
| Measure REPL memory with `Pss` | Size a pool from `Rss` or from core count |
| Defer when the cheap stage cannot justify a rejection | Reject on an ambiguous name |
| Confirm every canonicalisation through the REPL in the original environment | Accept a `Try this:` rewrite because it parses |

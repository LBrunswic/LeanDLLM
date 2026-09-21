# shen2026snapshotting — Keep the Proof State Live: Snapshotting for Efficient Tactic Search in Lean 4

Austin Shen (University of Michigan), Yunong Shi (Amazon Web Services)
2026 · arXiv:2605.25556 · fetched 2026-08-17 · `pdf/2605.25556.pdf`

## Substantiates

- **The paper that decomposes SCMD's verification cost into its two parts and names the one SCMD has
  not addressed.** Per-branch overhead in Lean 4 with Mathlib is (1) **import loading**, ≈60 s per
  branch, and (2) **theorem-body elaboration**, 18–735 s depending on proof complexity — together
  **>99% of per-branch wall time**. SCMD already solved the first: `env_cache.py` is header-keyed
  and measures `import Mathlib` at 13.78 s cold against 2.47–2.66 s warm, a 33.7× ratio, and S15's
  grouped path reaches 31.055 checks/s where the naive one managed 0.48 — a 64× gap that is exactly
  this decomposition, discovered independently. **The second part SCMD pays every time**: a
  verification worker re-elaborates the declaration context, which is why it retains anonymous
  memory that a corpus worker does not, why 8 workers is 2× faster than 16, and why one malformed
  `rw` chain drove a worker 4.5 → 40 GB and OOM-killed node1 twice (GAP-RUNS-014).
- **Its fix is the generalisation of S3's chain-context trick.** SCMD's corpus pass elaborates one
  prefix per chunk and a small delta per target (`corpus.py:2223-2238`) because doing it per target
  took node1 from 90 GB available to 2. Snapshotting captures the elaborated proof state **once** at
  the `sorry` boundary and forks it across branches, via a small extension to the Lean 4 language
  server. That is the same insight, implemented at the toolchain rather than in the driver, and
  applied to the *verification* side where SCMD has no equivalent.
- **The measured shape is the argument for pass@k economics.** 9.7× across 45 hand-crafted
  benchmarks, and **speedup increases with the number of branches** — which is precisely SCMD's
  regime, since pass@32/128/256 verifies many candidates against *the same target header*. The
  paper's own breakdown says tactic execution is a few ms to 500 ms (95th percentile 289 ms) while
  the rest is elaboration overhead the method eliminates.
- **It is explicitly orthogonal to import-level caching**, which is the sentence that says SCMD's
  existing `env_cache` and this are additive rather than alternatives.

## Verified quotes

The decomposition, abstract:

> "systems, each search branch reconstructs a proof state by re-running elaboration (Lean's process of typechecking and resolving implicit arguments), leading to substantial per-branch overhead. In Lean 4 with Mathlib, this cost has two components: (1) import loading, which deserializes pre-compiled libraries" — abstract

> "per branch); and (2) theorem-body elaboration, which re-checks the theorem context up to the target goal (estimated 18" — abstract

> "s depending on proof complexity). Together, these account for" — abstract

> "of per-branch wall time in a standard single-machine setting, making portfolio-based search (trying a fixed set of candidate tactics in parallel across each proof hole) impractical at scale." — abstract

**The diagnosis and the mechanism**, abstract:

> "We observe that this overhead arises from a mismatch between the structure of proof search and its execution model: branching is implemented via repeated reconstruction of proof states rather than direct reuse. To address this, we introduce proof-state snapshotting, which captures the elaborated proof state once and reuses it across branches. We implement this mechanism via a small extension to the Lean 4 language server, enabling lightweight forking of proof states for parallel tactic execution." — abstract

The result and the cost breakdown, abstract:

> "across the 45 hand-crafted benchmarks). Speedup increases with the number of proof branches." — abstract

> "Tactic execution itself accounts for only a few ms to 500 ms per branch in typical cases (95th percentile" — abstract

> "the remaining" — abstract

> "of runtime is elaboration overhead that our approach eliminates." — abstract

Orthogonality to what SCMD already has:

> "Our method is orthogonal to import-level caching" — abstract

## Caveats

- **Scale and setting: 48 miniF2F-v2 problems, 2026 preprint, a single machine.** miniF2F is
  competition-style and small; mathlib's declaration contexts are far more varied, and the 18–735 s
  elaboration range is theirs, not SCMD's.
- **It extends the Lean 4 *language server*, which SCMD does not use.** M1 drives a pinned REPL
  (`0cc6026`) over JSON, one command at a time, and `repl.py:25-30` records that a timeout poisons
  the session. Adopting snapshotting means either an LSP client or porting the extension to the
  REPL — real work, and the dossier prices it as such rather than as a flag.
- **The 9.7× is for *portfolio tactic search* over a shared proof hole.** SCMD's verification loads
  a full candidate proof against a target header; how much of the elaboration is genuinely shared
  across candidates for the same target is unmeasured here and would decide the win. The measurement
  exists in-repo in embryo — S15's 0.48 vs 31.055 is the same quantity for the *header* half.
- **Nothing here addresses the memory pathology.** GAP-RUNS-014's runaway is a single elaboration
  consuming 40 GB, and a shared snapshot does not bound that; `pool.py`'s `guarded_candidates` is
  still the mechanism that turns it into a verdict rather than an OOM.

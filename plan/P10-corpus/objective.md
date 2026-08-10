# P10 — corpus_v3: the pretraining corpus beyond mathlib4

**This document is authoritative.** It is the plan text S19/S20/S21 are audited against.

## What this phase is for

corpus_v2 is one library at one revision: 8,169 files under `mathlib_root/Mathlib`, mathlib
`fabf563a`, 192,836 examples, **21,240,825 tokens seen 100 times**. C2 — the claim that masked
diffusion tolerates that repetition where AR saturates — is a claim about a data-CONSTRAINED
regime, and 21.2M tokens is the constraint. More *unique* mathematics is the one lever that tests
C2 instead of assuming it.

**The property that must hold when this phase ends:** an example carries its library and its pin,
is scored against the ambient theory of the source that produced it, and is not a duplicate of a
mathlib example wearing another name — while corpus_v2 re-derives byte-identically from the same
code.

## Two things this phase is NOT

**It is not a response to R4.** The pilot pair reads against SCMD (AR 0.18125 vs 0.10750, McNemar
p = 0.0347) and both arms sit below a zero-parameter ambient floor (0.2650, GAP-M7-007). A larger
corpus does not address a model that loses to `by aesop`. This phase is worth running because the
corpus is a durable asset under any verdict.

**It is not a bigger corpus_v2.** Admitting new premise sources changes `A`, which bumps
`AMBIENT_VERSION`, which changes `corpus_id`. Every figure keyed to `9831f3a0501bc66a` — R4's two
completed arms included — is incomparable to anything trained on v3. `[S21].ambient_version = 2`
records that as a gate rather than a paragraph.

## The decision that shapes the whole phase: the port is a checkout

There is no Lean 4 → Lean 4 porting tool. mathlib's only mechanism is `@[deprecated] alias` under a
hard *"deprecated declarations can be deleted after 6 months"* policy, with no machine-readable
rename map — `fix_deprecations.py` reconstructs one from compiler warning TEXT at each build — and a
hard break has no tooling at all beyond `git bisect` on a mathlib clone. Maintaining a ported set
was priced by the sibling project at ~30M tokens up front plus 50–100M/yr.

**We need none of it, for two independent reasons.**

1. **Extraction only reads.** `ReplSession.run_file` hands the REPL an absolute source path, the
   file supplies its own imports, and `LEAN_PATH` comes from `lake env printenv` in whatever
   workspace a source names. The one-mathlib-per-workspace rule binds a project that *proves on
   top of* its dependencies; it does not bind this one.
2. **Reservoir already ran the experiment.** Its index is mirrored at
   `github.com/leanprover/reservoir-index` and each `builds.json` names a `(toolchain, revision)`
   pair that BUILT. At our pin, 249 of 796 packages have such a revision and 196 built as
   committed. A package on v4.33 today may have a v4.31 revision — you check that one out.

## Module contract

**Owns:** the `CorpusSource` list on `LeanConfig`; per-source enumeration, name tables and premise
prefixes; the cross-source merge and its dedup; `corpus_v3`'s shard and manifest.

**Must not own:** the eval environment. **Verification stays at mathlib `fabf563a`**
(`[S21].eval_source_pin`) so S15's oracle, the R4 gate and every `[S17]` row keep the environment
they were measured in. Multi-environment verification is a scheduling problem and becomes one when
a stage asks for it, not as a side effect of the corpus growing.

## Deliverables

| stage | deliverable |
|---|---|
| **S19** | `tools/corpus/reservoir_cohort.py`, `tools/corpus/source_audit.py`, `config/sources/v4.31-{cohort,audit}.json`, `reports/S19-corpus-sources.md` |
| **S20** | `CorpusSource`, per-source `A`, `corpus_id` v2 encoding, per-source splits, the `lake-manifest.json` package reader — **landed inert**, `reports/S20-corpus-plumbing.md` |
| **S21** | `$data_root/shards/corpus_v3`, `AMBIENT_VERSION = 2`, `reports/S21-corpus-v3.md` |

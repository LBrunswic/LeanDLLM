# `repl_patches/` — patches to the pinned Lean REPL, rebuilt from first principles

A patch here is never applied to an existing `/data` checkout by hand. The build script clones the
upstream REPL at the pinned commit, applies the patch with `git apply --check` first, builds, and prints
both digests — so a binary is reproducible from `(repl_commit, toolchain, patch_sha256)` and verifiable by
`binary_sha256`, independent of any host's copy.

## `repl-bbeedf3-skeleton.patch`

| | |
|---|---|
| base | `leanprover-community/repl` @ `bbeedf3` (the v4.33.0 commit `[S40]` pins as `v5_repl_commit`) + `lean-toolchain` → `leanprover/lean4:v4.33.1` |
| patch sha256 | `511d7a2befd2bc2d4907b741e212ac21da560e0628af88cab98883dbc5c9eef6` |
| binary sha256 (node1, 2026-09-13) | `c0e00824f299c7067565ad1cbd1949c5a25d7934db9d51c43a517b5c15bcb523` — rebuilt from a fresh clone, bit-identical to the prototype |
| stock binary for comparison | `559dfbb1…` (`/data/scmd/tools/repl-v4.33.1`) |
| build | `tools/repl_patches/build_skeleton_repl.sh <dest-dir>` |

**What it adds.** One command option, `"skeleton": true`. With it, `infotree` nodes serialise only
`{kind, node: {stx: {kind, range}, isBinder}, children}`, and `allTactics` entries carry `goals = ""` and
`proofState = null` with `pos`, `endPos`, `tactic` and `usedConstants` intact. Without it, behaviour is
byte-for-byte the stock REPL's.

**Why.** Corpus extraction (`extract_one`, fused with deps since `c73f5d3`) calls
`run_file(allTactics, infotree="full")`, and the stock serialiser pretty-prints the syntax, expression and
expected type of every `TermInfo` and snapshots a proof state and pretty-prints goals for every tactic
(`REPL/Lean/InfoTree/ToJson.lean`, `REPL/Main.lean`). None of that reaches a corpus record:
`ident_atoms` reads `kind`, `stx.kind`, `stx.range`, `isBinder`; `extract_from_reply` reads kinds and
ranges; tactic spans read positions, text and `usedConstants`. Profiled on node1 over P2M/Sol, the fused
pass projects to 1,422 CPU-h with the flags and 49.6 CPU-h for the same elaboration without them.

**What it must not be used for.** Anything that reads `goals`, `proofState` or `pp` — the verifier's
repair loop and `scmd/lean/probes.py` do. That is why it is a flag and not a replacement.

**Evidence.** `tools/measure/lean_pass_profile.py --modes skel_pair` runs the shipped
`extract_one(..., deps_universe=U)` on the stock and the skeleton REPL in fresh sessions and compares the
whole extraction record and the whole deps record (`elapsed_s` aside), printing every differing field.
Results and the adoption conditions are in `doc/lean-speedup-proposal-2026-09-13.md`.

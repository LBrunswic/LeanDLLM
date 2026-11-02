import Lake
open Lake DSL

/-! `scmd-lp`: LeanDLLM's surface in LeanPrince2's Core language.

* `Core`     — LeanPrince2's trusted core, byte-identical to `lean/LeanPrince2/Core/` (prelude only).
* `Scmd`     — the surface: geometry, corpus (v6b), view, tokenizer, assembly, verifier, store, score,
               pressures and the pipeline registry. No Mathlib; `import Lean` only in `*/Observable.lean`.
* `ScmdReal` — the GPU actuator's model over ℝ (Mathlib): tensors, architecture, objective, optimiser,
               sampler. Floating-point error is neglected: the GPU link's tolerance is ε = 0.

Pins: Lean v4.34.0, Mathlib v4.34.0 (`5ed2965`), the v6b packages at scmd-bench `ed45d7f`
(origin `main` of `/data/git/scmd-bench.git`). -/

package «scmd-lp» where
  leanOptions := #[⟨`autoImplicit, false⟩]

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "5ed2965256430c3649e86755f9576b54eca72435"

-- corpus v6b: the constitution, the shared byte helpers, the database reader and the rule checkers
require «scmd-spec» from git "/data/git/scmd-bench.git" @ "ed45d7fa2b8762c085b4f0687b930e6ce2f4e986" / "spec"
require «scmd-core» from git "/data/git/scmd-bench.git" @ "ed45d7fa2b8762c085b4f0687b930e6ce2f4e986" / "lean" / "scmd-core"
require «scmd-db» from git "/data/git/scmd-bench.git" @ "ed45d7fa2b8762c085b4f0687b930e6ce2f4e986" / "lean" / "scmd-db"
require «scmd-check» from git "/data/git/scmd-bench.git" @ "ed45d7fa2b8762c085b4f0687b930e6ce2f4e986" / "lean" / "scmd-check"

@[default_target] lean_lib Core
@[default_target] lean_lib Scmd
@[default_target] lean_lib ScmdReal

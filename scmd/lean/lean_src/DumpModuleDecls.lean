-- Emit one JSON object per declaration ADDED BY THE CURRENT MODULE.
--
-- Sent to the REPL as a `#eval` after `run_file` has processed the file, so `env` is the
-- post-elaboration environment for that module.
--
-- WHY THIS EXISTS RATHER THAN RECONSTRUCTING NAMES FROM SOURCE
-- ───────────────────────────────────────────────────────────
-- `declId` in the syntax tree gives the name AS WRITTEN (`iff_assoc`), while the premise universe is
-- keyed by full name (`Nat.iff_assoc`). Reconstructing the prefix from the source needs a
-- namespace/section stack, and that is not merely fiddly — it is IMPOSSIBLE from the infotree alone,
-- because `end` produces no `CommandInfo` node. An earlier attempt tracked `namespace` pushes
-- correctly and never popped, so every declaration after the first `section` would have carried the
-- wrong full name, silently, and dependency resolution would have failed on exactly the declarations
-- written inside a namespace — which is most of mathlib.
--
-- So: the parser is authoritative for BOUNDARIES (infotree ranges) and the elaborator is
-- authoritative for NAMES AND TYPES (here). They are joined on the selection range, which is the
-- name's own position and is reported identically by both.
--
-- `env.constants.map₂` holds only what this module added; `map₁` is everything imported. Iterating
-- `map₂` is therefore the module filter — `Environment.getModuleFor?` does not exist at v4.31.0.
-- `.size` is likewise absent from `PersistentHashMap` at this version, hence the manual count.
--
-- `type` is the pretty-printed type, and it is what §5.2/F2 wants for a premise slot: canonical
-- `name : type` rendered from the environment, not sliced from source. Source carries the `theorem`
-- keyword, attributes, docstrings and layout — all pure overhead in a 32-token slot.
--
-- EVERY NAME IS FULLY QUALIFIED, AND `match` IS AVOIDED. THIS IS NOT STYLE.
-- ────────────────────────────────────────────────────────────────────────
-- This snippet is elaborated in the FILE'S OWN scope, and a file's `open` directives are still active
-- at its end. The previous version opened `Lean Elab Meta` and matched `| none => ... | some dr => ...`,
-- which in a file that also had its own opens made `some` resolve to a syntax node kind instead of
-- `Option.some`. Lean then tried to elaborate the whole `match` as a SYNTAX match and failed with
-- "unsupported pattern in syntax match: some dr" — the `#eval` produced no records at all, every
-- parser root went unjoined, and the affected modules contributed **zero** declarations to the corpus
-- while looking like ordinary files. Measured on the first full pass: 718 files in, 1,381 theorem
-- headers already lost this way, with whole modules (`Mathlib.Algebra.MvPolynomial.Eval`: 131 headers,
-- 0 declarations) reduced to nothing.
--
-- So: `open Elab` is gone (nothing here ever used it, and it is the most likely source of the
-- competing `some`), and the `match` is replaced by `Option.isNone` / `Option.get!`, which cannot be
-- reinterpreted as a syntax pattern whatever else is in scope. `open Lean Meta` stays, because
-- `_root_.Lean.CoreM` does not resolve in this position — measured, "Unknown identifier".
--
-- PRIVATE DECLARATIONS ARE RECOVERED, NOT DROPPED
-- ──────────────────────────────────────────────
-- A `private theorem` is stored as `_private.<Module>.0.<Namespace>.<name>`, and `Name.isInternal` is
-- true for it — so filtering on `isInternal` alone silently dropped all 1,550 of mathlib's private
-- theorems and lemmas (0.84% of §3.2's 183,683 headers). They are real headers with real proofs and
-- they belong in the corpus as TARGETs. `privateToUserName?` recovers the user-facing name and
-- `is_private` travels with the record, so §7's premise universe can still exclude them — a private
-- lemma is unreachable from another module, so it can never legitimately appear in `BASE`.

open Lean Meta in
#eval show CoreM Unit from do
  let env ← getEnv
  let mut n : Nat := 0
  for (nm, ci) in env.constants.map₂.toList do
    let userName := (privateToUserName? nm).getD nm
    -- Internal/compiler-generated constants (`.eq_def`, equation lemmas, `deriving` output) carry a
    -- range inherited from their parent; they are never premises and never targets. Checked on the
    -- USER name, so a private declaration is not mistaken for one of them.
    if userName.isInternal then
      pure ()
    else
      let dr? ← findDeclarationRanges? nm
      if dr?.isNone then
        pure ()
      else
        let dr := dr?.get!
        let ty ← MetaM.run' (ppExpr ci.type)
        let j := Json.mkObj [
          ("name", Json.str (toString userName)),
          ("raw_name", Json.str (toString nm)),
          ("type", Json.str (toString ty)),
          -- CORE LEAN ONLY, and this line is why. `ci.isThm` is a MATHLIB helper
          -- (`Mathlib/Lean/Expr/Basic.lean`, definitionally this same match) — present in every
          -- mathlib file's environment and in NONE of batteries', so the dump failed in all 175
          -- batteries files at once while every mathlib file passed. A dump that runs in the
          -- extracted file's own environment may assume nothing beyond core.
          ("is_thm", Json.bool (match ci with | .thmInfo _ => true | _ => false)),
          ("is_private", Json.bool (isPrivateName nm)),
          ("has_value", Json.bool ci.value?.isSome),
          ("decl_start_line", Json.num dr.range.pos.line),
          ("decl_start_col", Json.num dr.range.pos.column),
          ("decl_end_line", Json.num dr.range.endPos.line),
          ("decl_end_col", Json.num dr.range.endPos.column),
          ("sel_line", Json.num dr.selectionRange.pos.line),
          ("sel_col", Json.num dr.selectionRange.pos.column)]
        n := n + 1
        IO.println ("SCMD_DECL " ++ j.compress)
  IO.println s!"SCMD_DONE {n}"

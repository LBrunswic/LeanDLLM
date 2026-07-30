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

open Lean Elab Meta in
#eval show CoreM Unit from do
  let env ← getEnv
  let mut n : Nat := 0
  for (nm, ci) in env.constants.map₂.toList do
    match ← findDeclarationRanges? nm with
    | none => pure ()
    | some dr =>
      -- Internal/compiler-generated constants carry a range inherited from their parent; they are
      -- never premises and never targets, so they are dropped here rather than downstream.
      if nm.isInternal then
        pure ()
      else
        let ty ← MetaM.run' (do ppExpr ci.type)
        let j := Json.mkObj [
          ("name", Json.str (toString nm)),
          ("type", Json.str (toString ty)),
          ("is_thm", Json.bool ci.isThm),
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

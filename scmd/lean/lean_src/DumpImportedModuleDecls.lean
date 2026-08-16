-- Emit one JSON object per declaration a module added — THE FALLBACK PATH, used when the module's
-- own environment cannot run a metaprogram at all.
--
-- `{MODULE}` is substituted by `scmd.lean.extract.dump_module_decls` before this is sent.
--
-- WHY A SECOND SNIPPET EXISTS
-- ──────────────────────────
-- `DumpModuleDecls.lean` is sent as a `#eval` into the environment `run_file` produced, which is the
-- module's own post-elaboration environment. That is the right place to ask — it is authoritative for
-- names and types — but it works only if `Lean` is in that environment, and for a module that does not
-- transitively `import Lean` it is NOT. Measured on node1 2026-08-15 in the environment of
-- `Batteries.Control.AlternativeMonad`: `CoreM`, `Lean.CoreM` AND `Lean.Environment.const2ModIdx` all
-- answer "Unknown identifier". So the failure is not a name that needs qualifying and not an `open`
-- that needs adding — the environment contains no `Lean.*` whatever, and no metaprogram can run in it.
--
-- That is why `b6626e8`'s repair does not transfer. It prepended `import Lean` to the `env-names`
-- header, which works because that pass BUILDS its header; this pass receives an environment and
-- cannot add an import to one.
--
-- MEASURED COST OF NOT HAVING THIS: 235 of the 11,478 records in the v3d extract contributed ZERO
-- declarations while looking like ordinary files — batteries 59 of 175, existentialrules 51 of 51,
-- foam 38 of 38, game 29 of 414, itree 16 of 16, latticecrypto 13 of 66, and one mathlib module
-- (`Mathlib.Data.List.SplitOn`). Every one is a module that does not reach `Lean`. This is the same
-- silent-zero shape `DumpModuleDecls.lean`'s own header records twice already (the syntax-`match`
-- collision, and the `ci.isThm` mathlib helper that failed all 175 batteries files at once); it is the
-- third instance, and the rule those two induced is the one that binds here — a dump that runs in the
-- extracted file's own environment may assume nothing beyond core, and when the file's core is not
-- enough, the dump must move rather than the assumption.
--
-- WHY `map₂` IS REPLACED BY A MODULE-INDEX FILTER
-- ──────────────────────────────────────────────
-- The primary snippet iterates `env.constants.map₂`, which holds exactly what the current module
-- added. Here the module is IMPORTED, so its constants are in `map₁` alongside everything `import
-- Lean` brought, and `map₂` is empty. `Environment.getModuleIdx?` resolves the module name to its
-- index and `getModuleIdxFor?` reports where a constant came from; both exist at v4.31.0, verified by
-- `#check`, unlike `Environment.getModuleFor?`, which does not and whose absence is why the primary
-- snippet uses `map₂` in the first place.
--
-- WHAT THIS PATH DOES NOT PRESERVE, STATED SO IT IS NOT DISCOVERED LATER
-- ────────────────────────────────────────────────────────────────────
-- `ppExpr` renders against the ambient scope, and here that scope is `import Lean` + the module
-- rather than the module's own file scope with its `open` directives still active. So a type printed
-- through this path is printed in a MORE qualified scope than one printed through the primary path.
-- That is the direction S7b measured as the good one — a type re-printed in root scope carries names
-- that resolve in root scope, which is the scope that parses it back — but it is a difference, and a
-- record produced here is not byte-identical to what the primary path would have produced had it
-- worked. It is reached only by modules where the primary path produced NOTHING, so nothing that ever
-- had a type loses one.
--
-- The declaration ranges are unaffected: `findDeclarationRanges?` reads an environment extension that
-- is persisted into the olean, so an imported declaration reports the same range its own module did.

open Lean Meta in
#eval show CoreM Unit from do
  let env ← getEnv
  -- A module that is not imported is a caller error, not an empty result: reporting zero here would
  -- reproduce the exact silent zero this snippet exists to end.
  let some midx := env.getModuleIdx? `{MODULE}
    | throwError "SCMD: module `{MODULE}` is not in this environment"
  let mut n : Nat := 0
  for (nm, ci) in env.constants.toList do
    if env.getModuleIdxFor? nm != some midx then
      pure ()
    else
      let userName := (privateToUserName? nm).getD nm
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
            -- CORE LEAN ONLY, for the same reason the primary snippet says so: `ci.isThm` is a
            -- MATHLIB helper, and this path runs in environments that have no mathlib by definition.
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

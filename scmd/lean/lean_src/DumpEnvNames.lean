-- Emit `name <TAB> defining-module <TAB> flag` for every constant reachable after `import Mathlib`.
--
-- WHY A NAME SET IS THE THING S3 NEEDS
-- ────────────────────────────────────
-- §7 step 3 says dependency extraction resolves "source-level identifiers **against the
-- environment**". Measured at S3, the infotree cannot do that job: a `TermInfo` node for the written
-- token `succ_le_of_lt` under `open Nat` carries `expr = "@succ_le_of_lt"` — the pretty-printer
-- re-abbreviates the name under the *same* `open` context the source was written in, so it hands
-- back the token we already had. Full names would need `pp.fullNames true` in every elaboration
-- context, i.e. re-running all 8,169 files with injected options.
--
-- What actually resolves a token is Lean's own rule: try `N.tok` for each prefix `N` of the current
-- namespace (longest first), then `O.tok` for each `open`ed namespace, then `tok` at the root, and
-- take the first that NAMES A CONSTANT. That rule needs exactly one input this repo did not yet
-- have: the set of constants that exist. This snippet is that input, and it costs one `import
-- Mathlib` rather than a corpus pass. Measured: 488,820 names, 16.6 MB, **1.1 s**.
--
-- THE MODULE TAG IS WHAT SEPARATES `A` FROM THE PREMISE UNIVERSE
-- ─────────────────────────────────────────────────────────────
-- §3 fixes an ambient theory `A` = "the Lean 4.31.0 core, the structural tactics, and a declared,
-- frozen automation set", which never appears in `BASE`. `env.getModuleIdxFor?` turns that from a
-- hand-maintained list into a property of the environment: `Nat.le_add_right` is defined in
-- `Init.Data.Nat.Basic` and is therefore ambient, while `le_trans` is defined in
-- `Mathlib.Order.Defs.PartialOrder` and is therefore a premise. Both measured here. Without the tag
-- the alternative was "is it in `records.jsonl`", which would have silently made every declaration
-- the S2 parser/elaborator join missed into an ambient constant.
--
-- `Environment.getModuleFor?` does not exist at v4.31.0 — `getModuleIdxFor?` plus
-- `env.header.moduleNames` does, and is what the S2 dump would have used had it needed this.
--
-- PRIVATE NAMES ARE EMITTED, FLAGGED, NOT DROPPED
-- ──────────────────────────────────────────────
-- A private constant is stored as `_private.<Module>.0.<Namespace>.<name>` and `Name.isInternal` is
-- TRUE for it, so an `isInternal` filter deletes all of them — which is what an earlier version of
-- the S2 dump did, losing 2,736 declarations. They matter here for a narrower reason: a proof may
-- cite its OWN module's private lemma, and that citation must resolve. So they are emitted under
-- their user-facing name with flag `p`, and `scmd.lean.ambient` admits such a name only when the
-- citing declaration lives in the same module. Any other constant that is genuinely internal
-- (`.eq_def`, `.match_1`, `_proof_1`, `deriving` output) is dropped: a source token can never be
-- one of those, so keeping them would only add false resolution targets.
--
-- `protected` IS EMITTED BECAUSE `open` DOES NOT BRING IT INTO SCOPE
-- ────────────────────────────────────────────────────────────────
-- `Nat.add_comm` is `protected`, so under `open Nat` the token `add_comm` resolves to the ROOT
-- `add_comm` (`Mathlib.Algebra.Group.Defs`), not to `Nat.add_comm`. A resolver that walks the
-- `open` list without the flag picks the wrong constant, and picks it silently — the wrong premise
-- goes into `BASE` and the dependency set still looks perfectly plausible. Flag `P`.
--
-- WHY IT WRITES A FILE INSTEAD OF PRINTING
-- ────────────────────────────────────────
-- The first version did `IO.println` per name. The REPL collects `#eval` output into ONE JSON
-- message, so that built a single ~16 MB string, JSON-escaped it and shipped it through the pipe:
-- measured, it had not returned after 10 minutes. `IO.FS.writeFile` returns in ~1 s and the reply
-- carries only the count. `SCMD_OUT_PATH` is substituted by `scmd.lean.ambient.dump_env_names`
-- before the snippet is sent — the one templated value in this repo's Lean sources, and it is a
-- path the caller owns rather than anything derived from `__file__`.

open Lean in
#eval show CoreM Unit from do
  let env ← getEnv
  let mods := env.header.moduleNames
  let mut rows : Array String := #[]
  let mut skipped : Nat := 0
  for (nm, ci) in (env.constants.map₁.toList ++ env.constants.map₂.toList) do
    let user := (privateToUserName? nm).getD nm
    -- Checked on the USER name: a private declaration must not be mistaken for compiler output.
    if user.isInternal then
      pure ()
    else
      let s := toString user
      -- A tab or newline inside an `«escaped»` name would corrupt the row. None exist in mathlib;
      -- counting rather than assuming is what makes that a measurement.
      if s.any (fun c => c == '\t' || c == '\n') then
        skipped := skipped + 1
      else
        -- NO BRACKET SUGAR HERE, AND THAT IS THE POINT. This read `mods[i?.get!.toNat]!`, and `]!`
        -- is a TOKEN: Lean's token table is global, so a library that declares its own `[…]!`
        -- notation makes those two characters lex as its token everywhere in the file, whatever
        -- this snippet meant by them. That is unreachable after `import Mathlib` and reachable now
        -- that the snippet runs after a SOURCE's own imports (see `cmd_env_names`) — measured
        -- 2026-08-14: `foundation` alone died at `77:71` with
        -- `unexpected token ']!'; expected ':' or ']'`, killing that source and nothing else.
        -- `Array.getD` is an ordinary identifier reached by dot-notation on the head type, which no
        -- library can shadow. Note v4.31.0 has no plain `Array.get!` (only `Array.get!Internal`;
        -- Prelude's docstring points at `a[i]!`), so `getD` with an explicit fallback is the form
        -- that both exists and avoids the token. `getModuleIdxFor?` returning `some i` means `i` is
        -- an index into `env.header.moduleNames`, so the fallback is unreachable and the value
        -- emitted is the one `mods[i]!` emitted — byte-identical output, demonstrated by running
        -- both forms against ONE environment and diffing the TSVs rather than asserted.
        -- `#[]` on line 62 is the only other bracket notation in this file and carries no `!`.
        let m := match env.getModuleIdxFor? nm with
                 | none => "?"
                 | some i => toString (mods.getD i.toNat Name.anonymous)
        -- `t` = the constant is a theorem (a proof of a Prop), as opposed to a definition,
        -- structure, class or instance. §7 needs the split at S6: `Set` and `MonCat` are Mathlib
        -- declarations a proof can legitimately name, but they are type vocabulary rather than
        -- facts, and whether they should occupy one of K=64 premise slots is a different question
        -- from whether they are ambient. Recorded here so that question can be answered from data.
        let flag := (if isPrivateName nm then "p" else "") ++
                    (if isProtected env nm then "P" else "") ++
                    -- Core-only, same reason as DumpModuleDecls: `isThm` is mathlib's helper. This
                    -- dump happens to run after `import Mathlib`, where it resolves — but a dump
                    -- snippet that works only in environments containing mathlib is a latent copy
                    -- of the bug that cost all 175 batteries files their decl dump.
                    (if (match ci with | .thmInfo _ => true | _ => false) then "t" else "")
        rows := rows.push (s ++ "\t" ++ m ++ "\t" ++ (if flag == "" then "." else flag))
  IO.FS.writeFile "SCMD_OUT_PATH" (String.intercalate "\n" rows.toList)
  IO.println s!"SCMD_DONE {rows.size} skipped {skipped}"

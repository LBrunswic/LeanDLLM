import Lean
import Core
import Scmd
import ScmdReal
open Lean

def ours (m : Name) : Bool :=
  let r := m.getRoot
  r == `Core || r == `Scmd || r == `ScmdReal

#eval show CoreM Unit from do
  let env ← getEnv
  let mut out : Array (String × String) := #[]
  let mut priv : Array (String × String) := #[]
  for (n, ci) in env.constants.map₁.toList do
    match ci with
    | .thmInfo _ =>
      match env.getModuleIdxFor? n with
      | some idx =>
        let m := env.header.moduleNames[idx.toNat]!
        if ours m && m != `Scmd && m != `ScmdReal then
          let hasRange := (← findDeclarationRanges? n).isSome
          if !hasRange then pure ()
          else if isPrivateName n then priv := priv.push (m.toString, n.toString)
          else if n.isInternalDetail then pure ()
          else out := out.push (m.toString, n.toString)
      | none => pure ()
    | _ => pure ()
  let sorted := out.qsort (fun a b => a.1 < b.1 || (a.1 == b.1 && a.2 < b.2))
  IO.FS.writeFile "/tmp/lp2gen/theorems.tsv" (String.intercalate "\n" (sorted.toList.map (fun (m, n) => m ++ "\t" ++ n)) ++ "\n")
  let ps := priv.qsort (fun a b => a.1 < b.1 || (a.1 == b.1 && a.2 < b.2))
  IO.FS.writeFile "/tmp/lp2gen/private.tsv" (String.intercalate "\n" (ps.toList.map (fun (m, n) => m ++ "\t" ++ n)) ++ "\n")
  IO.println s!"{sorted.size} public theorems, {ps.size} private"

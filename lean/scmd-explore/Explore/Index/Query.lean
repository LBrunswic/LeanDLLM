import Explore.Db

/-!
# `scmd-explore-index query <index.sqlite> <op> …` — exercise `Explore.Db` from the shell

A smoke and latency probe for the read API (the server calls the same functions). Every op prints
its result as JSON on one line, then `ms=<wall ms>` on stderr.

ops: `meta` · `checks` · `row <row>` · `textrow <row>` · `const <c>` · `constline <c>` ·
`render <c> <stmt|sig>` · `search <q> [limit] [kind]` · `view <i>` · `viewofrow <row>` ·
`universe <c>` · `split <c>` · `module <name>` · `decls <c>` · `warm` · `bench` (a fixed latency battery) ·
`warmbench`.
-/

namespace Explore.Query

open Explore.Db Lean

def str? : Option String → Json
  | some s => .str s
  | none => .null

def timed {α : Type} (act : IO α) : IO (α × Nat) := do
  let t ← IO.monoNanosNow
  let a ← act
  return (a, ((← IO.monoNanosNow) - t) / 1000)

/-- Median of microsecond samples. -/
def median (xs : Array Nat) : Nat :=
  let s := xs.qsort (· < ·)
  if s.isEmpty then 0 else s[s.size / 2]!

/-- Run `act` `n` times and report median / max microseconds. -/
def lat (label : String) (n : Nat) (act : Nat → IO Unit) : IO Json := do
  let mut xs := #[]
  for k in [0:n] do
    let (_, us) ← timed (act k)
    xs := xs.push us
  let mx := xs.foldl max 0
  IO.println s!"{label}: median {median xs} us, max {mx} us over {n}"
  return Json.mkObj [("op", .str label), ("n", .num (n : Int)), ("median_us", .num (median xs : Int)),
                     ("max_us", .num (mx : Int))]

def bench (db : Db) : IO Unit := do
  let nRows := ((← meta? db "count.rows").bind String.toNat?).getD 1
  let nConsts := ((← meta? db "count.consts").bind String.toNat?).getD 1
  let nView ← viewCount db
  let pick (k m : Nat) : Nat := (k * 2654435761 + 12345) % (max m 1)
  let mut out := #[]
  out := out.push (← lat "rowLine" 200 fun k => do discard (rowLine db (pick k nRows)))
  out := out.push (← lat "textRowLine" 200 fun k => do discard (textRowLine db (pick k nRows)))
  out := out.push (← lat "rowInfo" 200 fun k => do discard (rowInfo db (pick k nRows)))
  out := out.push (← lat "constInfo" 200 fun k => do discard (constInfo db (pick k nConsts)))
  out := out.push (← lat "constLine" 200 fun k => do discard (constLine db (pick k nConsts)))
  out := out.push (← lat "render.stmt" 200 fun k => do discard (render db (pick k nConsts) "stmt"))
  out := out.push (← lat "constInfos×156" 50 fun k => do
    discard (constInfos db ((Array.range 156).map (fun j => pick (k * 1000 + j) nConsts))))
  out := out.push (← lat "rowOfConst" 200 fun k => do discard (rowOfConst db (pick k nConsts)))
  if nView > 0 then
    out := out.push (← lat "viewRow" 200 fun k => do discard (viewRow db (pick k nView)))
    out := out.push (← lat "viewIndexOfRow" 200 fun k => do discard (viewIndexOfRow db (pick k nRows)))
    out := out.push (← lat "viewUniverse" 200 fun k => do discard (viewUniverse db (pick k nConsts)))
    out := out.push (← lat "viewSplit" 200 fun k => do discard (viewSplit db (pick k nConsts)))
  let qs := #["nat.add_comm", "add_comm", "mul_le", "Finset.sum", "zeta", "ProbabilityTheory",
              "isdedekind", "lt_irrefl", "xyzzyq", "continuous_of", "fermat", "_proof_1"]
  for q in qs do
    out := out.push (← lat s!"search '{q}'" 5 fun _ => do discard (searchNames db q {}))
    out := out.push (← lat s!"search '{q}' prefixOnly" 5 fun _ => do
      discard (searchNames db q { prefixOnly := true }))
  out := out.push (← lat "search 'add' inView" 5 fun _ => do
    discard (searchNames db "add" { inView := some true }))
  out := out.push (← lat "search 'xyzzyq' kind=thm" 5 fun _ => do
    discard (searchNames db "xyzzyq" { kind := some "thm" }))
  IO.println (Json.arr out).compress

def run (args : List String) : IO UInt32 := do
  match args with
  | path :: op :: rest =>
    let db ← openDb path
    let t0 ← IO.monoNanosNow
    let r : Json ← match op, rest with
      | "meta", _ => pure <| Json.mkObj ((← metaAll db).toList.map fun (k, v) => (k, .str v))
      | "checks", _ => pure <| Json.mkObj ((← checks db).toList.map fun (k, v) => (k, .num v))
      | "row", [n] => pure <| str? (← rowLine db n.toNat!)
      | "rowinfo", [n] => pure <| toJson (← rowInfo db n.toNat!)
      | "textrow", [n] => pure <| str? (← textRowLine db n.toNat!)
      | "const", [n] => pure <| toJson (← constInfo db n.toNat!)
      | "constline", [n] => pure <| str? (← constLine db n.toNat!)
      | "render", [n, f] => pure <| str? (← render db n.toNat! f)
      | "search", q :: more => do
        let limit := (more.head?.bind String.toNat?).getD 50
        let kind := more[1]?
        pure (toJson (← searchNames db q { limit, kind }))
      | "view", [n] => pure <| toJson (← viewRow db n.toNat!)
      | "viewofrow", [n] => pure <| toJson (← viewIndexOfRow db n.toNat!)
      | "universe", [n] => pure <| toJson (← viewUniverse db n.toNat!)
      | "split", [n] => pure <| str? (← viewSplit db n.toNat!)
      | "module", [m] => pure <| toJson (← moduleFiles db m)
      | "decls", [n] => pure <| toJson (← declsOfConst db n.toNat!)
      | "bench", _ => do bench db; pure .null
      | "warm", _ => do let ms ← warm db; pure (Json.mkObj [("warm_ms", .num (ms : Int))])
      | "warmbench", _ => do
        let ms ← warm db
        IO.println s!"warm: {ms} ms"
        bench db; pure .null
      | _, _ => throw (IO.userError s!"unknown query op {op} {rest}")
    let us := ((← IO.monoNanosNow) - t0) / 1000
    IO.println r.compress
    IO.eprintln s!"us={us}"
    return 0
  | _ =>
    IO.eprintln "usage: scmd-explore-index query <index.sqlite> <op> [args…]"
    return 2

end Explore.Query

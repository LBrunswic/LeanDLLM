import Lean.Data.Json

/-!
# Explore.View.Splits — a view's `splits.json`, as a compact map

`splits.json` (`scmd-view-splits/3`, 69 MB for the v6 view) is one object
`{"assigned_on", "assignment_by_id": {"<c>": {"<slice>": "train"|"test", …}, …}, "audit", "format",
"scheme", "seed", "sizes", "slices", "splits", "stats"}`, indent 1. Its 556,042 assignments take only
SIX distinct values (552,219 all-train; one per slice with that slice `test`), so the map holds each
distinct assignment once and, per constant, a one-byte index into them — 556,042 × (8 + 1) bytes
instead of a parsed 69 MB JSON tree.

The file is read in one pass: cut at the first indent-1 `}` (the end of `assignment_by_id`, which is
the second key, so every earlier `\n }` is impossible), split the block at each indent-2 key, parse each
DISTINCT object text once with `Lean.Json`, and parse everything after the block (`audit` … `stats`)
as one JSON object (`info`). A view whose layout differs (an entry not at indent 2) reads as an error
rather than a partial map.
-/

namespace Explore.View
open Lean

structure Splits where
  /-- constants with an assignment, ascending -/
  cs : Array Nat := #[]
  /-- each constant's assignment, an index into `values` -/
  which : ByteArray := .empty
  /-- the distinct assignments -/
  values : Array Json := #[]
  /-- every top-level key after `assignment_by_id` (`format`, `scheme`, `splits`, `stats`, …) -/
  info : Json := Json.null
  assignedOn : String := ""
  deriving Inhabited

namespace Splits

/-- Constant `c`'s assignment `{slice: "train"|"test"}`. -/
def get? (S : Splits) (c : Nat) : Option Json := Id.run do
  let mut lo := 0
  let mut hi := S.cs.size
  while lo < hi do
    let mid := (lo + hi) / 2
    let v := S.cs[mid]!
    if v < c then lo := mid + 1
    else if c < v then hi := mid
    else return S.values[(S.which.get! mid).toNat]?
  return none

/-- Whether `c` is train-side in every slice (`rows_for`'s "trained" test). -/
def allTrain (S : Splits) (c : Nat) : Option Bool := do
  let j ← S.get? c
  let o ← j.getObj?.toOption
  pure (o.toArray.all fun ⟨_, v⟩ => v == Json.str "train")

/-- **Load `splits.json`.** -/
def load (path : System.FilePath) : IO Splits := do
  let s ← IO.FS.readFile path
  let err (m : String) : IO Splits := throw <| IO.userError s!"{path}: {m}"
  let blocks := s.splitOn "\n }"
  let some body := blocks.head? | err "empty"
  let tail := "\n }".intercalate blocks.tail
  let pieces := body.splitOn "\n  \""
  let some header := pieces.head? | err "no header"
  if !(header.splitOn "\"assignment_by_id\": {").length == 2 then
    return ← err "assignment_by_id is not the block the first indent-1 `}` closes"
  let assignedOn := match (header.splitOn "\"assigned_on\": \"") with
    | [_, r] => (r.splitOn "\"").headD ""
    | _ => ""
  let mut seen : Std.HashMap String Nat := {}
  let mut values : Array Json := #[]
  let mut pairs : Array (Nat × UInt8) := Array.mkEmpty pieces.length
  for p in pieces.tail do
    -- `<c>": {\n   "init": "train", … \n  }` (a trailing `,` on every entry but the last)
    match p.splitOn "\": " with
    | k :: rest =>
      let some c := k.toNat? | return ← err s!"key {k.quote} is not a constant id"
      let obj := ("\": ".intercalate rest)
      let key : String := if obj.endsWith "," then (obj.dropEnd 1).toString else obj
      let idx ← match seen[key]? with
        | some i => pure i
        | none =>
          match Json.parse key with
          | .ok j =>
            seen := seen.insert key values.size
            values := values.push j
            pure (values.size - 1)
          | .error e => return ← err s!"constant {c}: {e}"
      if idx ≥ 256 then return ← err "more than 255 distinct assignments"
      pairs := pairs.push (c, idx.toUInt8)
    | [] => return ← err "an empty entry"
  let sorted := pairs.qsort (fun a b => a.1 < b.1)
  let info := if tail.startsWith "," then
      match Json.parse ("{" ++ (tail.drop 1).toString) with
      | .ok j => j
      | .error _ => Json.null
    else Json.null
  return { cs := sorted.map (·.1), which := ⟨sorted.map (·.2)⟩, values, info, assignedOn }

end Splits
end Explore.View

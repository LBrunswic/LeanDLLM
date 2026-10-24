import Lean.Data.Json
import Std.Sync.Mutex
import Explore.Db
import Explore.Api.Json
import Explore.Api.Context

/-! # Explore.Api.SearchMem — the substring stage of `/api/search`, in memory and in parallel

`Explore.Db.searchNames`' last stage is a SQLite `instr` scan over the `search` table (2.2 M rows, ~290 MB
on v6b): 0.2–1 s per query, against the contract's ≤ 150 ms. The prefix stages (exact, full-name prefix,
last-component prefix) are B-tree descents and stay in SQLite (`prefixOnly := true`); the substring stage
runs here over the same lower-cased names, loaded once (`SELECT c, lname, kind, flags FROM search`, ~3 s,
~120 MB) into one byte buffer, scanned by 16 tasks. Hits come out in `c` order, as the SQLite scan's do. -/

open Lean Explore.Db

namespace Explore.Api

structure NameIndex where
  bytes : ByteArray
  /-- start of name `k` in `bytes`; `starts[n]` is the end -/
  starts : Array Nat
  cs : Array Nat
  kinds : ByteArray
  kindNames : Array String
  flags : ByteArray

def NameIndex.size (ix : NameIndex) : Nat := ix.cs.size

def NameIndex.load (db : Db) : IO NameIndex := do
  let st ← db.conn.prepare "SELECT c, lname, kind, flags FROM search ORDER BY c"
  let mut bytes := ByteArray.emptyWithCapacity (120 * 1024 * 1024)
  let mut starts : Array Nat := #[]
  let mut cs : Array Nat := #[]
  let mut kinds := ByteArray.empty
  let mut kindNames : Array String := #[]
  let mut flags := ByteArray.empty
  while ← st.step do
    let c := (← colInt st 0).toNat
    let n ← st.columnText 1
    let k := (← colText? st 2).getD ""
    let f := (← colInt st 3).toNat
    starts := starts.push bytes.size
    bytes := bytes.append n.toUTF8
    cs := cs.push c
    let ki ← match kindNames.idxOf? k with
      | some i => pure i
      | none => kindNames := kindNames.push k; pure (kindNames.size - 1)
    kinds := kinds.push ki.toUInt8
    flags := flags.push f.toUInt8
  starts := starts.push bytes.size
  return { bytes, starts, cs, kinds, kindNames, flags }

/-- Does `q` occur in `b[s, e)`? -/
@[inline] def occursIn (b : ByteArray) (s e : Nat) (q : ByteArray) : Bool := Id.run do
  let m := q.size
  if m == 0 then return true
  if e < s + m then return false
  let q0 := q.get! 0
  for i in [s:e - m + 1] do
    if b.get! i == q0 then
      let mut ok := true
      for j in [1:m] do
        if b.get! (i + j) != q.get! j then ok := false; break
      if ok then return true
  return false

def scanRange (ix : NameIndex) (q : ByteArray) (lo hi : Nat) (kind : Option Nat) (inView : Option Bool)
    (limit : Nat) : Array Nat := Id.run do
  let mut out := #[]
  for k in [lo:hi] do
    if out.size ≥ limit then break
    if let some ki := kind then
      if (ix.kinds.get! k).toNat != ki then continue
    if let some v := inView then
      let isV := (ix.flags.get! k).toNat &&& Explore.Schema.flagViewExample != 0
      if isV != v then continue
    if occursIn ix.bytes ix.starts[k]! ix.starts[k+1]! q then out := out.push k
  return out

/-- The name indices (in `c` order) of the first `limit` names containing `q`, scanned by `nTasks` tasks. -/
def NameIndex.substring (ix : NameIndex) (q : String) (kind : Option String) (inView : Option Bool)
    (limit : Nat) (nTasks : Nat := 16) : IO (Array Nat) := do
  let qb := q.toUTF8
  let ki : Option Nat ← match kind with
    | some k => match ix.kindNames.idxOf? k with
      | some i => pure (some i)
      | none => return #[]
    | none => pure none
  let n := ix.size
  let step := (n + nTasks - 1) / nTasks
  let mut tasks := #[]
  for t in [0:nTasks] do
    let lo := t * step
    let hi := min n (lo + step)
    if lo ≥ hi then continue
    tasks := tasks.push (Task.spawn (fun _ => scanRange ix qb lo hi ki inView limit) Task.Priority.dedicated)
  let mut out := #[]
  for t in tasks do
    if out.size ≥ limit then break
    out := out ++ t.get
  return out.extract 0 limit

structure SearchMem where
  idx : Std.Mutex (Std.HashMap String (Except String NameIndex))
  loading : Std.Mutex Unit

def SearchMem.new : IO SearchMem := do return { idx := ← Std.Mutex.new {}, loading := ← Std.Mutex.new () }

def SearchMem.get (S : SearchMem) (ds : String) (db : Db) : IO (Except String NameIndex) := do
  let m : Std.HashMap String (Except String NameIndex) ← S.idx.atomically MonadState.get
  if let some r := m.get? ds then return r
  S.loading.atomically do
    let m : Std.HashMap String (Except String NameIndex) ← S.idx.atomically MonadState.get
    if let some r := m.get? ds then return r
    let r ← try pure (Except.ok (← NameIndex.load db)) catch e => pure (.error (toString e))
    S.idx.atomically (modify (·.insert ds r))
    return r

/-- The search: SQLite's prefix stages, then the in-memory substring stage. -/
def searchFast (S : SearchMem) (ds : String) (db : Db) (q : String) (limit : Nat) (kind : Option String)
    (inView : Option Bool) : IO Json := do
  let t0 ← IO.monoMsNow
  let pre ← searchNames db q { limit, kind, inView, prefixOnly := true }
  let mut results := pre.map toJson
  let mut seen : Std.HashSet Nat := pre.foldl (fun s h => s.insert h.c) {}
  let mut substrMs := 0
  let mut stage := "prefix"
  let ql := normalize q
  if pre.size < limit && !ql.isEmpty then
    match ← S.get ds db with
    | .error e => return Json.mkObj [("error", .str s!"name index: {e}")]
    | .ok ix =>
      let t1 ← IO.monoMsNow
      let ks ← ix.substring ql kind inView (limit + pre.size)
      substrMs := (← IO.monoMsNow) - t1
      stage := "substring"
      let cs := (ks.map (ix.cs[·]!)).filter (!seen.contains ·)
      let cs := cs.extract 0 (limit - pre.size)
      let infos ← constInfos db cs
      let stRow ← db.conn.prepare "SELECT row FROM rows WHERE c = ? ORDER BY row LIMIT 1"
      let stView ← db.conn.prepare "SELECT i FROM view_rows WHERE c = ? ORDER BY i LIMIT 1"
      for h : j in [0:cs.size] do
        let c := cs[j]
        seen := seen.insert c
        let info := infos[j]!.getD { c, name := "" }
        stRow.bindInt64 1 (Int64.ofNat c)
        let row ← if ← stRow.step then colNat? stRow 0 else pure none
        stRow.reset
        stView.bindInt64 1 (Int64.ofNat c)
        let view ← if ← stView.step then colNat? stView 0 else pure none
        stView.reset
        let hit : SearchHit := {
          c, name := info.display, module := info.module, kind := info.kind,
          role := info.role, row, view, stage := "substring" }
        results := results.push (toJson hit)
  return Json.mkObj [("q", .str q), ("results", .arr results), ("n", jnat results.size),
    ("ms", jnat ((← IO.monoMsNow) - t0)), ("substring_ms", jnat substrMs), ("last_stage", .str stage)]

end Explore.Api

import Lean.Data.Json
import Std.Sync.Mutex
import Std.Data.HashMap
import Explore.Api.Json
import Explore.Api.Context
import Explore.Api.Verify
import Explore.Server.Http
import Explore.Oracle.Pool
import Explore.Draws.Datasets

/-! # Explore.Api.Routes — the API CONTRACT's router

| method | path | answer |
|---|---|---|
| GET | `/api/status` | datasets, index progress, oracle pool, helper, surface registers |
| GET | `/api/search?q=&limit=&kind=&in_view=&ds=` | constants by name (backend) |
| GET | `/api/row/<row>?ds=` | one release row (backend); warms its module's oracle worker |
| GET | `/api/const/<c>?ds=` | one constant (backend) |
| GET | `/api/view/<i>`, `/api/view?row=` | one view example (backend) |
| GET | `/api/assemble?row=&seed=&epoch=&arm=` | one load (helper `assemble`) |
| GET | `/api/noise?row=&t=&seed=&arm=&canvas=` | the forward-process mask (helper `noise`) |
| GET | `/api/draws/datasets` | recorded draw datasets |
| GET | `/api/draws/targets?dataset=&q=&offset=&limit=&sort=` | a dataset's targets with counts and pass@k |
| GET | `/api/draws?dataset=&target=&limit=` | one target's draws, joined with verdicts |
| POST | `/api/verify` (`?async=1` → `{job}`) | live verification |
| GET | `/api/verify/jobs/<id>` | an async verification's state |
| GET | `/api/oracle/warm?module=&ds=` | warm a module's worker |
| GET | `/api/helper/info?ds=&arm=` | the helper's `info` | -/

open Lean Explore.Server

namespace Explore.Api

def ans (a : Ans) : Resp :=
  match a with
  | .ok j => .ok j
  | .error (s, m) => .err s m

def readSurface (p : System.FilePath) : IO Json := do
  try
    match Json.parse (← IO.FS.readFile p) with
    | .ok j => return j
    | .error e => return errJ s!"surface snapshot {p}: {e}"
  catch e => return errJ s!"surface snapshot {p}: {e} (run Explore/Helper/Snapshot.lean)"

def status (c : Ctx) : IO Json := do
  let surface ← readSurface c.surfaceFile
  let helpers ← c.helpers.atomically (return (← get).toList)
  let mut hs := #[]
  for (k, h) in helpers do hs := hs.push ((← h.status).setObjVal! "dataset" (.str k))
  let dsets ← c.backends.datasets
  let draws ← c.draws.datasetsJson
  return Json.mkObj [
    ("datasets", .arr dsets),
    ("index", ← c.backends.indexStatus),
    ("oracle", ← c.pool.status),
    ("helpers", .arr hs),
    ("draws", Json.mkObj [("n_datasets", jnat (arrD draws "datasets").size), ("indexing", (field? draws "indexing").getD .null)]),
    ("surface", Json.mkObj [("registers", (field? surface "registers").getD .null), ("counts", (field? surface "counts").getD .null),
      ("headline", (field? surface "headline").getD (.str "open")), ("headline_theorem", (field? surface "headline_theorem").getD .null),
      ("source", (field? surface "source").getD .null), ("error", (field? surface "error").getD .null)]),
    ("uptime_s", jnat (((← IO.monoMsNow) - c.startedMs) / 1000))]

/-- A query value as JSON: a number when it reads as one. -/
def qv (s : String) : Json :=
  match s.toNat? with
  | some n => jnat n
  | none => match s.toInt? with
    | some i => jint i
    | none => .str s

/-- Asynchronous verification jobs. -/
structure Jobs where
  next : IO.Ref Nat
  tasks : Std.Mutex (Std.HashMap Nat (Nat × Task (Except IO.Error Ans)))

def Jobs.new : IO Jobs := do return { next := ← IO.mkRef 1, tasks := ← Std.Mutex.new {} }

def Jobs.submit (js : Jobs) (act : IO Ans) : IO Nat := do
  let id ← js.next.modifyGet fun n => (n, n + 1)
  let t ← IO.asTask act Task.Priority.dedicated
  let now ← IO.monoMsNow
  js.tasks.atomically (modify fun m =>
    let m := if m.size > 512 then (m.toList.filter (fun (k, _) => k + 512 > id)).foldl (fun acc (k, v) => acc.insert k v) {} else m
    m.insert id (now, t))
  return id

def Jobs.get (js : Jobs) (id : Nat) : IO Resp := do
  let m : Std.HashMap Nat (Nat × Task (Except IO.Error Ans)) ← js.tasks.atomically MonadState.get
  let some (t0, t) := m.get? id | return .err 404 s!"no job {id}"
  if ← IO.hasFinished t then
    match (t.get : Except IO.Error Ans) with
    | .ok (.ok j) => return .ok ((j.setObjVal! "job" (jnat id)).setObjVal! "state" (.str "done"))
    | .ok (.error (s, m)) => return .ok (Json.mkObj [("id", jnat id), ("state", .str "failed"), ("status", jnat s), ("error", .str m)])
    | .error e => return .ok (Json.mkObj [("id", jnat id), ("state", .str "failed"), ("status", jnat 500), ("error", .str (toString e))])
  else
    return .ok (Json.mkObj [("id", jnat id), ("state", .str "running"), ("elapsed_ms", jnat ((← IO.monoMsNow) - t0))])

/-- Warm the module of a row answer (asynchronously), when it belongs to the v6 release. -/
def warmFromRow (c : Ctx) (ds : String) (j : Json) : IO Unit := do
  if helperDs ds none != "v6" then return
  let some m := str? j "module" | return
  let _ ← c.pool.warm (Explore.Oracle.workerKey "v6" m) m

def route (c : Ctx) (jobs : Jobs) (r : Req) : IO Resp := do
  let ds := r.qD "ds" c.defaultDs
  if r.overBody then return .err 413 "request body exceeds the 8 MB limit"
  match r.method, r.segs.toList with
  | "GET", ["api", "status"] => return .ok (← status c)
  | "GET", ["api", "search"] =>
    let q := r.qD "q" ""
    let lim := min 500 (r.qNatD "limit" 50)
    let inView := (r.q? "in_view").map fun s => s == "1" || s == "true"
    return ans (← c.backends.search ds q lim (r.q? "kind") inView)
  | "GET", ["api", "row", n] =>
    let some row := n.toNat? | return .err 400 s!"row {n}: not a natural number"
    let a ← c.backends.row ds row
    if let .ok j := a then
      let _ ← IO.asTask (warmFromRow c ds j) Task.Priority.dedicated
    return ans a
  | "GET", ["api", "const", n] =>
    let some k := n.toNat? | return .err 400 s!"const {n}: not a natural number"
    return ans (← c.backends.const ds k)
  | "GET", ["api", "view", n] =>
    let some i := n.toNat? | return .err 400 s!"view {n}: not a natural number"
    return ans (← c.backends.view ds i)
  | "GET", ["api", "view"] =>
    let some row := r.qNat? "row" | return .err 400 "view?row=<release row>"
    match ← c.backends.viewOfRow ds row with
    | some i => return ans (← c.backends.view ds i)
    | none => return .err 404 s!"release row {row} is not served by the view"
  | "GET", ["api", "assemble"] =>
    let some row := r.qNat? "row" | return .err 400 "assemble?row=<release row>"
    let arm := r.q? "arm"
    let p := Json.mkObj ([("row", jnat row), ("epoch", jnat (r.qNatD "epoch" 0))] ++
      (match r.q? "seed" with | some s => [("seed", qv s)] | none => []) ++
      (match arm with | some a => [("arm", .str a)] | none => []) ++
      (match r.q? "texts" with | some s => [("texts", .bool (s != "0" && s != "false"))] | none => []) ++
      (match r.q? "collated" with | some s => [("collated", .bool (s != "0" && s != "false"))] | none => []))
    let t0 ← IO.monoMsNow
    let a ← c.callHelper (helperDs ds arm) "assemble" p
    let ms := (← IO.monoMsNow) - t0
    return ans (a.map fun j => (j.setObjVal! "dataset" (.str (helperDs ds arm))).setObjVal! "server_ms" (jnat ms))
  | "GET", ["api", "noise"] =>
    let some row := r.qNat? "row" | return .err 400 "noise?row=<release row>"
    let arm := r.q? "arm"
    -- validate `t` as a number here, so a non-numeric value is a clean 400 rather than a leaked
    -- Python `float()` ValueError (502) from the helper
    let tRes : Except String (Option Json) := match r.q? "t" with
      | none => .ok none
      | some s => match s.toNat? with
        | some n => .ok (some (jnat n))
        | none => match Json.parse s with
          | .ok (j@(.num _)) => .ok (some j)
          | _ => .error s!"t: a number in [0, 1], got {s.quote}"
    let tField ← match tRes with
      | .error e => return .err 400 e
      | .ok t => pure t
    match r.q? "canvas" with
      | some cn => if cn != "train" && cn != "full" then return .err 400 "canvas: train or full"
      | none => pure ()
    let p := Json.mkObj ([("row", jnat row), ("seed", jnat (r.qNatD "seed" 0))] ++
      (match tField with | some t => [("t", t)] | none => []) ++
      (match arm with | some a => [("arm", .str a)] | none => []) ++
      (match r.q? "canvas" with | some s => [("canvas", .str s)] | none => []) ++
      (match r.q? "load_seed" with | some s => [("load_seed", qv s)] | none => []))
    return ans (← c.callHelper (helperDs ds arm) "noise" p)
  | "GET", ["api", "draws", "datasets"] => return .ok (← c.draws.datasetsJson)
  | "GET", ["api", "draws", "targets"] =>
    let some d := r.q? "dataset" | return .err 400 "draws/targets?dataset=<id>"
    let j ← c.draws.targets d (r.qD "q" "") (r.qNatD "offset" 0) (min 2000 (r.qNatD "limit" 100)) (r.qD "sort" "")
    return if (str? j "error").isSome then .json 404 j else .ok j
  | "GET", ["api", "draws"] =>
    let some d := r.q? "dataset" | return .err 400 "draws?dataset=<id>&target=<name>"
    let some t := r.q? "target" | return .err 400 "draws?dataset=<id>&target=<name>"
    let j ← c.draws.draws d t (min 5000 (r.qNatD "limit" 256))
    return if (str? j "error").isSome then .json 404 j else .ok j
  | "POST", ["api", "verify"] =>
    let body ← match r.json with
      | .ok j => pure j
      | .error e => return .err 400 s!"body: {e}"
    if r.qD "async" "0" == "1" || (bool? body "async").getD false then
      let id ← jobs.submit (verify c body)
      return .json 202 (Json.mkObj [("job", jnat id), ("poll", .str s!"/api/verify/jobs/{id}")])
    return ans (← verify c body)
  | "GET", ["api", "verify", "jobs", n] =>
    let some id := n.toNat? | return .err 400 "job id"
    jobs.get id
  | "GET", ["api", "oracle", "warm"] =>
    let some m := r.q? "module" | return .err 400 "oracle/warm?module=<Module>"
    let st ← c.pool.warm (Explore.Oracle.workerKey (helperDs ds none) m) m
    return .ok (Json.mkObj [("module", .str m), ("state", .str st)])
  | "GET", ["api", "helper", "info"] =>
    let arm := r.q? "arm"
    return ans (← c.callHelper (helperDs ds arm) "info" (Json.mkObj (match arm with | some a => [("arm", .str a)] | none => [])))
  | "GET", ["api", "helper", "ping"] =>
    return ans (← c.callHelper (helperDs ds none) "ping" (Json.mkObj []))
  | "OPTIONS", _ => return .json 200 (Json.mkObj [("ok", .bool true)])
  | _, "api" :: _ => return .err 404 s!"no endpoint {r.method} /{"/".intercalate r.segs.toList}"
  | "GET", _ => serveStatic c.webDir r.segs
  | "HEAD", _ => serveStatic c.webDir r.segs
  | m, _ => return .err 405 s!"method {m}"

end Explore.Api

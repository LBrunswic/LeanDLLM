import Std.Http
import Lean.Data.Json
import Explore.Api.Json
import Explore.Api.Context
import Explore.Api.Release
import Explore.Api.Routes
import Explore.Api.Verify
import Explore.Server.Http
import Explore.Helper.Client
import Explore.Oracle.Pool
import Explore.Draws.Datasets
import Explore.View.Service

/-! # `scmd-explore` — the explorer's HTTP server

    scmd-explore --host 0.0.0.0 --port 8790 --data /data/scmd/explorer \
                 --web /home/maxbrain/LeanDLLM-lp2/lean/scmd-explore/web

A LeanPrince2 client over the `scmd-lp` surface, on `Std.Http.Server`. Every endpoint of the API CONTRACT is
in `Explore.Api.Routes`; the release index (`Explore.Db`) and the view (`Explore.View.Service`) are opened
lazily per dataset; the Python helper (`helper/helper.py`, one process per helper dataset), the oracle pool
(`scmd-oracle serve` per module, `oracle/resolve.py`) and the draw store are started here.

Options (defaults in brackets):
  --host [0.0.0.0]  --port [8790]  --data [/data/scmd/explorer]  --web [<pkg>/web]
  --helper [<pkg>/helper/helper.py]  --python [~/miniconda3/envs/scmd/bin/python]
  --resolver [<pkg>/oracle/resolve.py]  --draw-roots [/data/scmd/data/s43f_v1,/data/scmd/scratch/v6]
  --max-warm [4, ≤ 6]  --max-inflight [2]  --timeout-ms [60000]  --memory-max [8G]  --no-systemd-run
  --default-ds [v6b]  --no-index-draws  --no-preload  --[no-]mem-search [on]  --warm-row [132849]  --max-connections [256] -/

open Lean Std Http Async Explore.Server Explore.Api

structure Opts where
  host : String := "0.0.0.0"
  port : Nat := 8790
  data : System.FilePath := "/data/scmd/explorer"
  web : Option System.FilePath := none
  helper : Option System.FilePath := none
  python : String := "/home/maxbrain/miniconda3/envs/scmd/bin/python"
  resolver : Option System.FilePath := none
  drawRoots : Array System.FilePath := #["/data/scmd/data/s43f_v1", "/data/scmd/scratch/v6"]
  maxWarm : Nat := 4
  maxInflight : Nat := 2
  timeoutMs : Nat := 60000
  memoryMax : String := "8G"
  systemdRun : Bool := true
  defaultDs : String := "v6b"
  indexDraws : Bool := true
  maxConnections : Nat := 256
  preload : Bool := true
  memSearch : Bool := true
  /-- a release row whose `request` warms the helper's lazy parts at startup -/
  warmRow : Option Nat := some 132849

partial def parseArgs (o : Opts) : List String → Except String Opts
  | [] => .ok o
  | "--host" :: v :: r => parseArgs { o with host := v } r
  | "--port" :: v :: r => match v.toNat? with
    | some n => parseArgs { o with port := n } r
    | none => .error s!"--port {v}"
  | "--data" :: v :: r => parseArgs { o with data := v } r
  | "--web" :: v :: r => parseArgs { o with web := some v } r
  | "--helper" :: v :: r => parseArgs { o with helper := some v } r
  | "--python" :: v :: r => parseArgs { o with python := v } r
  | "--resolver" :: v :: r => parseArgs { o with resolver := some v } r
  | "--draw-roots" :: v :: r =>
    parseArgs { o with drawRoots := ((v.splitOn ",").filter (· != "")).toArray.map System.FilePath.mk } r
  | "--max-warm" :: v :: r => parseArgs { o with maxWarm := min 6 (v.toNat?.getD o.maxWarm) } r
  | "--max-inflight" :: v :: r => parseArgs { o with maxInflight := v.toNat?.getD o.maxInflight } r
  | "--timeout-ms" :: v :: r => parseArgs { o with timeoutMs := v.toNat?.getD o.timeoutMs } r
  | "--memory-max" :: v :: r => parseArgs { o with memoryMax := v } r
  | "--no-systemd-run" :: r => parseArgs { o with systemdRun := false } r
  | "--default-ds" :: v :: r => parseArgs { o with defaultDs := v } r
  | "--no-index-draws" :: r => parseArgs { o with indexDraws := false } r
  | "--no-preload" :: r => parseArgs { o with preload := false } r
  | "--mem-search" :: r => parseArgs { o with memSearch := true } r
  | "--no-mem-search" :: r => parseArgs { o with memSearch := false } r
  | "--warm-row" :: v :: r => parseArgs { o with warmRow := v.toNat? } r
  | "--max-connections" :: v :: r => parseArgs { o with maxConnections := v.toNat?.getD o.maxConnections } r
  | a :: _ => .error s!"unknown argument {a}"

def parseIPv4 (s : String) : Option Net.IPv4Addr := do
  let ps := s.splitOn "."
  if ps.length != 4 then none
  let ns ← ps.mapM (·.toNat?)
  if ns.any (· > 255) then none
  pure (Net.IPv4Addr.ofParts ns[0]!.toUInt8 ns[1]!.toUInt8 ns[2]!.toUInt8 ns[3]!.toUInt8)

/-- The views, loaded once per dataset (the directory is the index's `meta.view_dir`). -/
structure Views where
  R : Releases
  svcs : Std.Mutex (Std.HashMap String (Except String Explore.View.ViewService))
  loading : Std.Mutex Unit

def Views.get (V : Views) (ds : String) : IO (Except String Explore.View.ViewService) := do
  let ds := canonical ds
  let m0 : Std.HashMap String (Except String Explore.View.ViewService) ← V.svcs.atomically MonadState.get
  if let some r := m0.get? ds then return r
  V.loading.atomically do
    let m1 : Std.HashMap String (Except String Explore.View.ViewService) ← V.svcs.atomically MonadState.get
    if let some r := m1.get? ds then return r
    let r : Except String Explore.View.ViewService ← do
      match ← V.R.get ds with
      | .error e => pure (.error e)
      | .ok db =>
        match ← Explore.Db.meta? db "view_dir" with
        | none => pure (.error s!"index {ds} records no view_dir")
        | some dir =>
          try pure (.ok (← Explore.View.ViewService.open ds dir))
          catch e => pure (.error s!"view {dir}: {e}")
    V.svcs.atomically (modify (·.insert ds r))
    return r

def mkBackends (R : Releases) (V : Views) : Backends where
  row ds n := rowJson R ds n
  const ds c := do
    match ← constJson R ds c with
    | .ok j =>
      match ← V.get ds with
      | .ok svc =>
        let u := svc.universeJson c
        let j := j.setObjVal! "view_universe_detail" (optJ u)
        let j := match u with
          | some uj => j.setObjVal! "segs" ((field? uj "segs").getD .null)
          | none => j
        return .ok (j.setObjVal! "view_const" ((svc.constJson c).getD ((field? j "view_const").getD .null)))
      | .error e => return .ok (j.setObjVal! "view_error" (.str e))
    | .error e => return .error e
  search ds q lim kind inView := searchJson R ds q lim kind inView
  view ds i := do
    match ← V.get ds with
    | .ok svc =>
      match svc.exampleJson i with
      | .ok j => return .ok j
      | .error e => return .error (404, e)
    | .error e => return .error (503, e)
  viewOfRow ds row := do
    match ← R.get ds with
    | .ok db => Explore.Db.viewIndexOfRow db row
    | .error _ => return none
  indexStatus := R.status
  datasets := R.datasets
  nameOf ds c := nameOfConst R (if ds == "v5e" then "b5" else "v6b") c
  namesOf ds cs := namesOfConsts R (if ds == "v5e" then "b5" else "v6b") cs

def main (args : List String) : IO UInt32 := do
  let o ← match parseArgs {} args with
    | .ok o => pure o
    | .error e => IO.eprintln s!"scmd-explore: {e}"; return 2
  let pkg : System.FilePath := "/home/maxbrain/LeanDLLM-lp2/lean/scmd-explore"
  let web := o.web.getD (pkg / "web")
  let helperPy := o.helper.getD (pkg / "helper" / "helper.py")
  let resolver := o.resolver.getD ((web.parent.getD pkg) / "oracle" / "resolve.py")
  let logs := o.data / "logs"
  IO.FS.createDirAll logs
  let R ← Releases.new o.data o.memSearch
  let V : Views := { R, svcs := ← Std.Mutex.new {}, loading := ← Std.Mutex.new () }
  let pool ← Explore.Oracle.Pool.new {
    resolver, logDir := logs, maxWarm := o.maxWarm, maxInflight := o.maxInflight,
    requestTimeoutMs := o.timeoutMs, memoryMax := o.memoryMax, useSystemdRun := o.systemdRun }
  let draws ← Explore.Draws.Store.new o.drawRoots
  let helperCfg (ds : String) : Explore.Helper.Config :=
    { argv := #[o.python, "-u", helperPy.toString, "--dataset", ds],
      cwd := helperPy.parent, env := #[("PYTHONNOUSERSITE", some "1")],
      log := logs / s!"helper-{ds}.log", timeoutMs := 300000 }
  let ctx : Ctx := {
    backends := mkBackends R V, helpers := ← Std.Mutex.new {}, helperCfg, pool, draws,
    dataDir := o.data, webDir := web, surfaceFile := o.data / "surface.json", startedMs := ← IO.monoMsNow,
    asmCache := ← Std.Mutex.new #[], defaultDs := o.defaultDs }
  let jobs ← Jobs.new
  if o.indexDraws then
    let _ ← IO.asTask draws.indexAll Task.Priority.dedicated
  if o.preload then
    -- the default dataset's view (~10 s) and helper (~30 s to its first answer) are loaded in the background,
    -- so the first page and the first verification do not pay for them
    let _ ← IO.asTask (do let _ ← V.get o.defaultDs; pure ()) Task.Priority.dedicated
    let _ ← IO.asTask (R.preloadSearch o.defaultDs) Task.Priority.dedicated
    -- the index's compact tables into the page cache (~4 s on v6b): /data is spinning disk, and a cold
    -- search or row lookup otherwise pays ~15 ms per random page
    let _ ← IO.asTask (do
      if let .ok db ← R.get o.defaultDs then
        let ms ← Explore.Db.warm db
        IO.eprintln s!"scmd-explore: index {o.defaultDs} warmed in {ms} ms") Task.Priority.dedicated
    let _ ← IO.asTask (do
      let hds := helperDs o.defaultDs none
      let _ ← ctx.callHelper hds "ping" (Json.mkObj [])
      if let some row := o.warmRow then
        let _ ← ctx.callHelper hds "request" (Json.mkObj [("row", jnat row), ("text", .str ":=\n  rfl"), ("mode", .str "kernel")])
      pure ()) Task.Priority.dedicated
  let access ← IO.FS.Handle.mk (logs / "access.log") .append
  let accessLock ← Std.Mutex.new ()
  let handler := Server.Handler.ofFn fun request => do
    let t0 ← IO.monoMsNow
    let r ← readReq request
    let resp ← blocking (do
      try route ctx jobs r
      catch e => pure (Resp.err 500 s!"internal error: {e}"))
    let ms := (← IO.monoMsNow) - t0
    let line := s!"{t0} {r.method} {r.raw} {resp.status} {ms}ms"
    let _ ← blocking (accessLock.atomically do
      access.putStrLn line
      access.flush)
    toResponse resp
  let some ip := parseIPv4 o.host | IO.eprintln s!"--host {o.host}: an IPv4 address"; return 2
  let addr : Net.SocketAddress := .v4 ⟨ip, o.port.toUInt16⟩
  let cfg : Std.Http.Config := { maxConnections := o.maxConnections }
  let server ← (Server.serve addr handler cfg).block
  let nd := (← draws.datasets.atomically MonadState.get).size
  IO.eprintln s!"scmd-explore: listening on http://{o.host}:{o.port} (web {web}, data {o.data}, {nd} draw datasets)"
  server.waitShutdown.block
  pool.shutdown
  return 0

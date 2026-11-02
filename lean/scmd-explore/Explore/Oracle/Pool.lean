import Lean.Data.Json
import Std.Sync.Mutex
import Std.Data.HashMap
import Scmd.Verify
import Explore.Api.Json
import Explore.Helper.Client

/-! # Explore.Oracle.Pool — persistent `scmd-oracle serve` workers, one per module

A verification is a `rowcheck` request answered by a worker that has the target's module LOADED
(elaborated once, `scmd-oracle serve <setup> <src>`). Loading a module costs its whole elaboration, so the
pool keeps up to `maxWarm` (6) modules warm, least-recently-used evicted, and warms a module as soon as a
row page names it (`warm`, asynchronous).

* **Resolution.** `python3 -I oracle/resolve.py <Module>` prints the worker's argv and the environment delta
  it must see (the oracle-serve owner's rules); cached per module.
* **Isolation.** Every worker runs as `systemd-run --user --scope -p MemoryMax=8G --nice=10 -- env … argv`,
  in its own process group (`setsid`), stderr appended to `<data>/logs/oracle-<Module>.log`.
* **Protocol.** After the load the worker prints ONE header line (`{"module","n_errors","aligned",…}` or
  `{"module","error"}`); then one request line in, one answer line out.
* **Limits.** At most `maxInflight` (2) verifications in flight across the pool, the rest queued; a
  request that takes longer than `requestTimeoutMs` (60 s) kills its worker (which is respawned in the
  background) and answers the harness status `module_failed` / `timeout`, which `classify` reads as
  `unverified (timeout)`. A module whose family needs more memory than the 8 GB cap is refused up front
  (`Scmd.Verify.tooHeavy 8`, i.e. P2M): `module_too_heavy`. -/

open Lean Explore.Helper

namespace Explore.Oracle

structure PoolConfig where
  resolver : System.FilePath           -- oracle/resolve.py
  python : String := "python3"
  logDir : System.FilePath
  maxWarm : Nat := 4
  maxInflight : Nat := 2
  maxLoads : Nat := 2
  requestTimeoutMs : Nat := 60000
  loadTimeoutMs : Nat := 900000
  memoryMax : String := "8G"
  heavyCapGB : Nat := 8
  useSystemdRun : Bool := true
  /-- the bubblewrap binary; the jail is the security boundary (the text guard is a convenience). -/
  bwrap : String := "/usr/bin/bwrap"
  /-- outer systemd user-scope caps added beside `MemoryMax`. -/
  cpuQuota : String := "200%"
  tasksMax : Nat := 64
  /-- a per-module OOM circuit breaker: after this many kill respawns, refuse the key for `oomBreakerMs`. -/
  maxOomRespawns : Nat := 5
  oomBreakerMs : Nat := 300000
  /-- how long `acquire` waits for a warm slot to free before answering `pool_full` (queueing). -/
  poolQueueMs : Nat := 120000
  /-- refuse to spawn any worker with no sandbox spec — the jail is mandatory. -/
  sandboxRequired : Bool := true

/-- The read-only filesystem and the environment a worker runs under (from `resolve.py`'s `sandbox`
object). `--unshare-all`, `--clearenv`, no `$HOME`, no network: everything outside `roBinds` is simply
absent from the mount namespace, which is the security boundary. -/
structure Sandbox where
  roBinds : Array (String × String)
  setenv : Array (String × String)
  cwd : String
  tmpfs : Array String := #["/tmp"]

structure Resolved where
  argv : Array String
  envDelta : Array (String × Option String)
  cwd : Option String
  sandbox : Option Sandbox := none

structure Worker where
  module : String
  proc : Proc
  header : Json
  loadMs : Nat
  lastUsed : IO.Ref Nat
  lastMs : IO.Ref Nat
  nReq : IO.Ref Nat
  busy : IO.Ref Bool
  lock : Std.Mutex Unit

inductive Slot
  | loading (startedMs : Nat) (t : Task (Except IO.Error Worker))
  | ready (w : Worker)
  | failed (msg : String) (atMs : Nat)

structure Pool where
  cfg : PoolConfig
  slots : Std.Mutex (Std.HashMap String Slot)
  resolved : Std.Mutex (Std.HashMap String (Except String Resolved))
  inflight : Std.Mutex Nat
  queued : IO.Ref Nat
  served : IO.Ref Nat
  timeouts : IO.Ref Nat
  /-- module loads in progress (at most `maxLoads` at once) -/
  loads : Std.Mutex Nat
  /-- per-key respawn ledger `(count, windowStartMs)`: OOM/EOF/timeout kills in the current window. -/
  oom : Std.Mutex (Std.HashMap String (Nat × Nat))
  /-- per-key circuit breaker: the ms after which the key may be warmed again (trips on too many respawns). -/
  breaker : Std.Mutex (Std.HashMap String Nat)

def Pool.new (cfg : PoolConfig) : IO Pool := do
  IO.FS.createDirAll cfg.logDir
  return { cfg, slots := ← Std.Mutex.new {}, resolved := ← Std.Mutex.new {}, inflight := ← Std.Mutex.new 0,
           queued := ← IO.mkRef 0, served := ← IO.mkRef 0, timeouts := ← IO.mkRef 0, loads := ← Std.Mutex.new 0,
           oom := ← Std.Mutex.new {}, breaker := ← Std.Mutex.new {} }

/-- `some untilMs` when `key` is under the circuit breaker (too many OOM/timeout respawns): do not spawn. -/
def Pool.breakerUntil (p : Pool) (key : String) : IO (Option Nat) := do
  let now ← IO.monoMsNow
  p.breaker.atomically do
    match (← get).get? key with
    | some t => if now < t then return some t else do modify (·.erase key); return none
    | none => return none

/-- Record one respawn of `key` (OOM/EOF/timeout). Returns `true` when it trips the breaker. -/
def Pool.noteRespawn (p : Pool) (key : String) : IO Bool := do
  let now ← IO.monoMsNow
  let tripped ← p.oom.atomically do
    let (n, start) := ((← get).get? key).getD (0, now)
    -- reset the window once it is older than the breaker interval
    let (n, start) := if now - start > p.cfg.oomBreakerMs then (0, now) else (n, start)
    let n := n + 1
    modify (·.insert key (n, start))
    return decide (n ≥ p.cfg.maxOomRespawns)
  if tripped then
    p.breaker.atomically (modify (·.insert key (now + p.cfg.oomBreakerMs)))
    p.oom.atomically (modify (·.erase key))
  return tripped

/-- A module the pool refuses up front: its family needs more than the worker's memory cap (P2M). -/
def Pool.tooHeavy (p : Pool) (module : String) : Bool := Scmd.Verify.tooHeavy p.cfg.heavyCapGB module

/-- Seed the resolution of a worker key (a dataset whose workers `resolve.py` does not know: the helper's
`worker` answer). -/
def Pool.setResolved (p : Pool) (key : String) (r : Resolved) : IO Unit :=
  p.resolved.atomically (modify (·.insert key (.ok r)))

/-- The worker key of a module of a dataset: `<ds>:<Module>` (two releases share module names). -/
def workerKey (ds module : String) : String := ds ++ ":" ++ module

/-- `resolve.py <Module>` for a `v6:` key, cached; any other key must have been seeded (`setResolved`). -/
def Pool.resolve (p : Pool) (key module : String) : IO (Except String Resolved) := do
  if let some r := (← p.resolved.atomically (return (← get).get? key)) then return r
  if !key.startsWith "v6:" then
    return .error s!"no oracle resolver for {key} (only v6 modules resolve through oracle/resolve.py)"
  let r : Except String Resolved ← try
      let out ← IO.Process.output { cmd := p.cfg.python, args := #["-I", p.cfg.resolver.toString, module] }
      match Json.parse out.stdout.trimAscii.toString with
      | .error e => pure (.error s!"resolve.py: {e}: {out.stderr.take 300}")
      | .ok j =>
        match Explore.Api.str? j "error" with
        | some e => pure (.error e)
        | none =>
          let argv := (Explore.Api.arrD j "argv").filterMap (·.getStr?.toOption)
          let delta := (Explore.Api.arrD j "env_delta").filterMap fun e =>
            match e.getArr?.toOption with
            | some #[k, v] => (k.getStr?.toOption).map fun k => (k, v.getStr?.toOption)
            | _ => none
          let sandbox : Option Sandbox := (Explore.Api.field? j "sandbox").bind fun sb =>
            let ro := (Explore.Api.arrD sb "ro_binds").filterMap fun e =>
              match e.getArr?.toOption with
              | some #[s, d] => match s.getStr?.toOption, d.getStr?.toOption with
                | some s, some d => some (s, d)
                | _, _ => none
              | _ => none
            let setenv := match (Explore.Api.field? sb "setenv") with
              | some (.obj kvs) => kvs.toArray.filterMap fun ⟨k, v⟩ => (v.getStr?.toOption).map fun s => (k, s)
              | _ => #[]
            let tmpfs := (Explore.Api.arrD sb "tmpfs").filterMap (·.getStr?.toOption)
            (Explore.Api.str? sb "cwd").map fun cwd =>
              { roBinds := ro, setenv, cwd, tmpfs := if tmpfs.isEmpty then #["/tmp"] else tmpfs }
          if argv.isEmpty then pure (.error "resolve.py: no argv") else
          pure (.ok { argv, envDelta := delta, cwd := Explore.Api.str? j "cwd", sandbox })
    catch e => pure (.error s!"resolve.py: {e}")
  p.resolved.atomically (modify (·.insert key r))
  return r

/-- The bubblewrap jail around a worker's `argv`: a new user/net/pid/ipc/uts/cgroup namespace
(`--unshare-all`), a fresh session, the dynamic loader's host-universal paths (`/usr` plus the
`/lib`→`usr/lib` symlinks and `/etc/ld.so*`), the sandbox's own read-only binds, a tmpfs over every
writable mount the worker needs, `/proc` and `/dev`, a cleared environment set to exactly the worker's
env, and a cwd inside a read-only bind. Everything else — `$HOME`, `/data`, the repo, `~/.ssh` — is
absent from the namespace, which is the boundary.

`--die-with-parent` is deliberately NOT used: it arms `PR_SET_PDEATHSIG`, which Linux delivers when the
parent THREAD exits, and the pool spawns every worker from a short-lived `IO.asTask` thread that exits
as soon as it has read the load header — so the flag would kill the worker the instant it finishes
loading. The pool owns worker lifecycle explicitly instead (`killWorker` SIGKILLs the process group on
evict / timeout / EOF, `Pool.shutdown` on server exit), and each worker's own `systemd --scope` unit
plus its `MemoryMax` cap bound an orphan if the server dies abnormally. -/
def bwrapArgv (cfg : PoolConfig) (sb : Sandbox) (argv : Array String) : Array String := Id.run do
  let mut out := #[cfg.bwrap, "--unshare-all", "--new-session",
    "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
    "--ro-bind-try", "/etc/ld.so.cache", "/etc/ld.so.cache",
    "--ro-bind-try", "/etc/ld.so.conf", "/etc/ld.so.conf",
    "--ro-bind-try", "/etc/ld.so.conf.d", "/etc/ld.so.conf.d"]
  for (s, d) in sb.roBinds do out := out ++ #["--ro-bind", s, d]
  for t in sb.tmpfs do out := out ++ #["--tmpfs", t]
  out := out ++ #["--proc", "/proc", "--dev", "/dev", "--clearenv"]
  for (k, v) in sb.setenv do out := out ++ #["--setenv", k, v]
  out := out ++ #["--chdir", sb.cwd, "--"] ++ argv
  return out

def sanitize (m : String) : String := String.map (fun c => if c.isAlphanum || c == '.' || c == '_' then c else '_') m

/-- Spawn and load one worker (blocking until its header line, or the load timeout). Every worker is
jailed with bubblewrap; a resolution that carries no sandbox spec is refused rather than run bare. -/
partial def Pool.spawnWorker (p : Pool) (key module : String) (niceFlag : Bool := true) : IO Worker := do
  let r ← match ← p.resolve key module with
    | .ok r => pure r
    | .error e => throw (IO.userError e)
  let sb ← match r.sandbox with
    | some sb => pure sb
    | none =>
      if p.cfg.sandboxRequired then
        throw (IO.userError s!"{module}: refusing to spawn an un-sandboxed worker (no sandbox spec from the resolver); the bubblewrap jail is mandatory")
      else
        pure { roBinds := #[], setenv := r.envDelta.filterMap (fun (k, v) => v.map (k, ·)), cwd := r.cwd.getD "/" }
  let inner := bwrapArgv p.cfg sb r.argv
  let argv := if p.cfg.useSystemdRun then
      #["systemd-run", "--user", "--scope", "-q", "-p", s!"MemoryMax={p.cfg.memoryMax}", "-p", "MemorySwapMax=0",
        "-p", s!"CPUQuota={p.cfg.cpuQuota}", "-p", s!"TasksMax={p.cfg.tasksMax}"] ++
        (if niceFlag then #["--nice=10", "--"] else #["--"]) ++
        (if niceFlag then inner else #["nice", "-n", "10"] ++ inner)
    else #["nice", "-n", "10"] ++ inner
  let log := p.cfg.logDir / s!"oracle-{sanitize key}.log"
  let proc ← spawnProc { argv, cwd := r.cwd.map System.FilePath.mk, log }
  let t0 ← IO.monoMsNow
  match ← getLineTimeout proc.child.stdout p.cfg.loadTimeoutMs with
  | none => killProc proc; throw (IO.userError s!"{module}: load timed out after {p.cfg.loadTimeoutMs} ms")
  | some l =>
    if l.isEmpty then
      killProc proc
      -- `systemd-run --nice` can be refused (`Failed to set nice level`): retry with an inner `nice`
      let tail ← try pure ((← IO.FS.readFile log).takeEnd 400).toString catch _ => pure ""
      if niceFlag && (tail.splitOn "Failed to set nice level").length > 1 then
        return ← p.spawnWorker key module false
      if (tail.splitOn "usage: scmd-oracle").length > 1 then
        throw (IO.userError s!"{module}: this dataset's oracle binary has no `serve` mode (it printed its usage; see {log}): live verification needs a `scmd-oracle serve` built at this release's pin")
      throw (IO.userError s!"{module}: the worker exited during load (see {log}): {tail.takeEnd 200}")
    let hdr ← match Json.parse l with
      | .ok j => pure j
      | .error e => killProc proc; throw (IO.userError s!"{module}: bad header line: {e}: {l.take 200}")
    if let some e := Explore.Api.str? hdr "error" then
      killProc proc
      throw (IO.userError s!"{module}: load failed: {e.take 500}")
    let now ← IO.monoMsNow
    return { module, proc, header := hdr, loadMs := now - t0, lastUsed := ← IO.mkRef now,
             lastMs := ← IO.mkRef 0, nReq := ← IO.mkRef 0, busy := ← IO.mkRef false,
             lock := ← Std.Mutex.new () }

def killWorker (w : Worker) : IO Unit := do
  killProc w.proc
  -- SIGTERM may not reach a hung elaborator promptly: SIGKILL the whole group a little later
  let pid := w.proc.child.pid
  let _ ← IO.asTask (do
      IO.sleep 1500
      let _ ← IO.Process.output { cmd := "kill", args := #["-KILL", s!"-{pid}"] }
      let _ ← IO.Process.output { cmd := "kill", args := #["-KILL", s!"{pid}"] }
      pure ()) Task.Priority.dedicated

/-- Evict least-recently-used idle ready workers until fewer than `maxWarm` slots are taken (call holding
the slot map). `false` when nothing could be evicted. -/
def Pool.makeRoom (p : Pool) : StateRefT (Std.HashMap String Slot) IO Bool := do
  -- drop failed slots older than a minute
  let now ← IO.monoMsNow
  for (m, s) in (← get).toList do
    if let .failed _ t0 := s then
      if now - t0 > 60000 then modify (·.erase m)
  let mut tries := 0
  while (← get).size ≥ p.cfg.maxWarm && tries < 16 do
    tries := tries + 1
    let mut best : Option (String × Worker × Nat) := none
    for (m, s) in (← get).toList do
      match s with
      | .ready w =>
        if !(← w.busy.get) then
          let lu ← w.lastUsed.get
          match best with
          | some (_, _, b) => if lu < b then best := some (m, w, lu)
          | none => best := some (m, w, lu)
      | .failed _ _ => best := best <|> none
      | .loading _ _ => pure ()
    -- failed slots are evicted first
    match (← get).toList.find? (fun (_, s) => match s with | .failed _ _ => true | _ => false) with
    | some (m, _) => modify (·.erase m)
    | none =>
      match best with
      | some (m, w, _) => killWorker w; modify (·.erase m)
      | none => return false
  return true

/-- Start loading `module` unless it is warm, loading, or refused. Returns the slot's state name. -/
def Pool.warm (p : Pool) (key module : String) : IO String := do
  if module.isEmpty then return "none"
  if p.tooHeavy module then return "too_heavy"
  if (← p.breakerUntil key).isSome then return "circuit_breaker"
  p.slots.atomically do
    match (← get).get? key with
    | some (.ready _) => return "ready"
    | some (.loading _ _) => return "loading"
    | some (.failed _ t0) =>
      if (← IO.monoMsNow) - t0 < 30000 then return "failed"
      modify (·.erase key)
    | none => pure ()
    if !(← p.makeRoom) then return "pool_full"
    let t ← IO.asTask (do
        repeat
          let ok ← p.loads.atomically do
            if (← MonadState.get) < p.cfg.maxLoads then modify (· + 1); return true else return false
          if ok then break
          IO.sleep 50
        try p.spawnWorker key module
        finally p.loads.atomically (modify (· - 1))) Task.Priority.dedicated
    modify (·.insert key (.loading (← IO.monoMsNow) t))
    -- settle the slot when the load finishes
    let _ ← IO.mapTask (fun r => p.slots.atomically do
        match (← get).get? key with
        | some (.loading _ _) =>
          match r with
          | .ok w => modify (·.insert key (.ready w))
          | .error e => modify (·.insert key (.failed (toString e) (← IO.monoMsNow)))
        | some (.ready w') =>
          -- `acquire` may have installed this very worker first; any other worker in the slot wins
          if let .ok w := r then
            if w'.proc.child.pid != w.proc.child.pid then killWorker w
        | _ =>
          -- the slot was evicted (or failed) while loading: drop the worker
          if let .ok w := r then killWorker w) t Task.Priority.dedicated
    return "loading"

/-- Wait for `module`'s worker (warming it first). A `pool_full` — every warm slot held by a busy or
loading worker, so none can be evicted — is QUEUED, not refused: the call waits for a slot to free and
re-warms, up to `poolQueueMs`, and only then gives up with `pool_full`. -/
partial def Pool.acquire (p : Pool) (key module : String) : IO (Except String (Worker × Nat)) := do
  let t0 ← IO.monoMsNow
  let mut st ← p.warm key module
  if st == "pool_full" then
    p.queued.modify (· + 1)
    try
      let deadline := t0 + p.cfg.poolQueueMs
      repeat
        if (← IO.monoMsNow) ≥ deadline then break
        IO.sleep 50
        st ← p.warm key module
        if st != "pool_full" then break
    finally p.queued.modify (· - 1)
  if st == "pool_full" then return .error "pool_full: every warm worker is busy"
  if st == "too_heavy" then return .error "module_too_heavy"
  if st == "circuit_breaker" then
    let untilMs := (← p.breakerUntil key).getD 0
    let now ← IO.monoMsNow
    return .error s!"circuit_breaker: {module} killed too many workers (OOM/timeout); refused for {(untilMs - now) / 1000}s"
  let slot ← p.slots.atomically (return (← get).get? key)
  match slot with
  | some (.ready w) => return .ok (w, 0)
  | some (.failed e _) => return .error e
  | some (.loading _ t) =>
    match ← IO.wait t with
    | .ok w =>
      -- the settle task may not have run yet
      p.slots.atomically (modify (·.insert key (.ready w)))
      return .ok (w, (← IO.monoMsNow) - t0)
    | .error e => return .error (toString e)
  | none => return .error "the worker slot vanished"

/-- Take one of the `maxInflight` permits, queueing. Returns the queue wait in ms. -/
def Pool.enter (p : Pool) : IO Nat := do
  let t0 ← IO.monoMsNow
  p.queued.modify (· + 1)
  repeat
    let ok ← p.inflight.atomically do
      if (← get) < p.cfg.maxInflight then modify (· + 1); return true else return false
    if ok then break
    IO.sleep 20
  p.queued.modify (· - 1)
  return (← IO.monoMsNow) - t0

def Pool.leave (p : Pool) : IO Unit := p.inflight.atomically (modify (· - 1))

/-- What one verification got back from the pool. -/
structure Answer where
  /-- the oracle's result line (or a synthesised harness status: `module_failed`/`timeout`, …) -/
  result : Json
  queueMs : Nat
  loadMs : Nat
  requestMs : Nat
  worker : Json := .null
  /-- `true` when the request timed out (the worker was killed) -/
  timedOut : Bool := false

def harness (status detail : String) : Json :=
  Json.mkObj [("status", .str status), ("detail", .str detail)]

def Worker.rssMb (w : Worker) : IO (Option Nat) := do
  try
    let s ← IO.FS.readFile s!"/proc/{w.proc.child.pid}/status"
    match (s.splitOn "\n").find? (·.startsWith "VmRSS:") with
    | some l =>
      let n := (l.drop 6).trimAscii.toString.takeWhile Char.isDigit
      return n.toString.toNat?.map (· / 1024)
    | none => return none
  catch _ => return none

/-- Is `w` still the live worker of `key`? -/
def Pool.current (p : Pool) (key : String) (w : Worker) : IO Bool := do
  if (← w.proc.child.tryWait).isSome then return false
  let m : Std.HashMap String Slot ← p.slots.atomically MonadState.get
  match m.get? key with
  | some (.ready w') => return w'.proc.child.pid == w.proc.child.pid
  | _ => return false

/-- Kill `key`'s worker, drop its slot and respawn it in the background — unless this respawn trips the
per-module circuit breaker (too many OOM/EOF/timeout kills in the window), in which case the key is left
refused for `oomBreakerMs` instead of respawned, so a heavy proof that OOM-kills its worker cannot churn
the pool indefinitely. -/
def Pool.restartWorker (p : Pool) (key module : String) (w : Worker) : IO Unit := do
  killWorker w
  p.slots.atomically (modify fun m => match m.get? key with
    | some (.ready w') => if w'.proc.child.pid == w.proc.child.pid then m.erase key else m
    | _ => m)
  if ← p.noteRespawn key then
    let now ← IO.monoMsNow
    p.slots.atomically (modify (·.insert key (.failed s!"circuit_breaker: {module} killed {p.cfg.maxOomRespawns} workers (OOM/timeout)" now)))
  else
    let _ ← IO.asTask (do IO.sleep 500; let _ ← p.warm key module; pure ()) Task.Priority.dedicated

/-- Send one request line to `module`'s worker. The load is waited for OUTSIDE the in-flight gate (a module
elaborating for minutes holds no permit); the permit is taken once the worker's own lock is held, so it
counts Lean work, not waiting. A worker found dead (or replaced) when its lock is obtained is re-acquired
once; a worker that dies DURING the request (EOF) is restarted and the request retried once on the fresh
one; a request that times out is not retried (`module_failed` / `timeout`). -/
def Pool.request (p : Pool) (key module : String) (req : Json) : IO Answer := do
  if p.tooHeavy module then
    return { result := harness "module_too_heavy" s!"family {Scmd.Verify.familyOf module} needs more than {p.cfg.heavyCapGB} GB", queueMs := 0, loadMs := 0, requestMs := 0 }
  let mut lastErr := "no attempt"
  let mut loadTot := 0
  let mut queueTot := 0
  for _ in [0:3] do
    match ← p.acquire key module with
    | .error e =>
      let st := if e == "module_too_heavy" then "module_too_heavy" else "module_failed"
      return { result := harness st e, queueMs := queueTot, loadMs := loadTot, requestMs := 0 }
    | .ok (w, loadMs) =>
      loadTot := loadTot + loadMs
      let r : Except String Answer ← w.lock.atomically do
        if !(← p.current key w) then return .error "stale worker"
        let queueMs ← p.enter
        try
          w.busy.set true
          let t0 ← IO.monoMsNow
          let out ← try
              w.proc.child.stdin.putStrLn req.compress
              w.proc.child.stdin.flush
              let l? ← getLineTimeout w.proc.child.stdout p.cfg.requestTimeoutMs
              pure (Except.ok l?)
            catch e => pure (Except.error (toString e))
          let ms := (← IO.monoMsNow) - t0
          w.busy.set false
          w.lastUsed.set (← IO.monoMsNow)
          w.lastMs.set ms
          w.nReq.modify (· + 1)
          p.served.modify (· + 1)
          let qT := queueTot + queueMs
          match out with
          | .ok none =>
            p.timeouts.modify (· + 1)
            p.restartWorker key module w
            return .ok { result := harness "module_failed" "timeout", queueMs := qT, loadMs := loadTot, requestMs := ms, timedOut := true }
          | .ok (some l) =>
            if l.isEmpty then
              p.restartWorker key module w
              return .error "worker exited (EOF)"
            match Json.parse l with
            | .ok j => return .ok { result := j, queueMs := qT, loadMs := loadTot, requestMs := ms,
                                    worker := Json.mkObj [("pid", Explore.Api.jnat w.proc.child.pid.toNat), ("load_ms", Explore.Api.jnat w.loadMs), ("n_requests", Explore.Api.jnat (← w.nReq.get))] }
            | .error e => return .ok { result := harness "module_failed" s!"bad answer line: {e}", queueMs := qT, loadMs := loadTot, requestMs := ms }
          | .error e =>
            p.restartWorker key module w
            return .error s!"worker write failed: {e}"
        finally
          p.leave
      match r with
      | .ok a => return a
      | .error e => lastErr := e
  return { result := harness "module_failed" lastErr, queueMs := queueTot, loadMs := loadTot, requestMs := 0 }

/-- The pool for `/api/status`: `{workers:[{module,state,rss_mb,last_ms,…}], queue, inflight, …}`. -/
def Pool.status (p : Pool) : IO Json := do
  let slots ← p.slots.atomically (return (← get).toList)
  let now ← IO.monoMsNow
  let mut ws := #[]
  for (m, s) in slots do
    match s with
    | .ready w =>
      let busy ← w.busy.get
      ws := ws.push <| Json.mkObj [("module", .str w.module), ("key", .str m), ("state", .str (if busy then "busy" else "ready")),
        ("rss_mb", Explore.Api.optJ (← w.rssMb)), ("last_ms", Explore.Api.jnat (← w.lastMs.get)),
        ("load_ms", Explore.Api.jnat w.loadMs), ("n_requests", Explore.Api.jnat (← w.nReq.get)),
        ("idle_s", Explore.Api.jnat ((now - (← w.lastUsed.get)) / 1000)), ("pid", Explore.Api.jnat w.proc.child.pid.toNat),
        ("header", w.header)]
    | .loading st _ =>
      ws := ws.push <| Json.mkObj [("module", .str ((m.splitOn ":").getLast?.getD m)), ("key", .str m), ("state", .str "loading"), ("rss_mb", .null),
        ("last_ms", .null), ("loading_s", Explore.Api.jnat ((now - st) / 1000))]
    | .failed e _ =>
      ws := ws.push <| Json.mkObj [("module", .str ((m.splitOn ":").getLast?.getD m)), ("key", .str m), ("state", .str "failed"), ("rss_mb", .null),
        ("last_ms", .null), ("error", .str (e.take 400).toString)]
  return Json.mkObj [("workers", .arr ws), ("queue", Explore.Api.jnat (← p.queued.get)),
    ("inflight", Explore.Api.jnat (← p.inflight.atomically get)), ("max_warm", Explore.Api.jnat p.cfg.maxWarm),
    ("loading", Explore.Api.jnat (← p.loads.atomically get)), ("max_loads", Explore.Api.jnat p.cfg.maxLoads),
    ("max_inflight", Explore.Api.jnat p.cfg.maxInflight), ("request_timeout_ms", Explore.Api.jnat p.cfg.requestTimeoutMs),
    ("served", Explore.Api.jnat (← p.served.get)), ("timeouts", Explore.Api.jnat (← p.timeouts.get)),
    ("memory_max", .str p.cfg.memoryMax)]

/-- Kill every worker. -/
def Pool.shutdown (p : Pool) : IO Unit := do
  let slots ← p.slots.atomically (do let s ← get; set ({} : Std.HashMap String Slot); return s.toList)
  for (_, s) in slots do
    if let .ready w := s then killWorker w

end Explore.Oracle

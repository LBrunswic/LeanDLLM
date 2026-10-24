import Lean.Data.Json
import Std.Sync.Mutex
import Explore.Api.Json

/-! # Explore.Helper.Client — the Python helper as a line-protocol child process

The per-load assembly (`scmd.data.view` + the arm's config), the noise masks, the oracle REQUEST of a
candidate and Python's own citation verdict are computed by a persistent Python process (the helper),
spawned once with `IO.Process` and spoken to over stdin/stdout, one JSON line each way:

    → {"id": n, "op": "<op>", ...params}
    ← {"id": n, ...result}            (or {"id": n, "error": msg})

A mutex serialises requests (one in flight; the helper is single-threaded). A dead helper (EOF, a write
failure, a malformed answer, a timeout) is killed and respawned, and the request is retried once. Lines on
the helper's stdout that do not parse as a JSON object, or carry another `id`, are skipped (a stray print
cannot desynchronise the protocol). stderr goes to a log file. -/

open Lean

namespace Explore.Helper

abbrev PipedCfg : IO.Process.StdioConfig := { stdin := .piped, stdout := .piped, stderr := .null }

structure Proc where
  child : IO.Process.Child PipedCfg
  startedMs : Nat

structure Config where
  /-- argv: `[cmd, args…]` -/
  argv : Array String
  cwd : Option System.FilePath := none
  env : Array (String × Option String) := #[]
  /-- where the helper's stderr is appended -/
  log : System.FilePath
  timeoutMs : Nat := 180000

structure Client where
  cfg : Config
  proc : Std.Mutex (Option Proc)
  nextId : IO.Ref Nat
  restarts : IO.Ref Nat
  lastMs : IO.Ref Nat
  lastError : IO.Ref String

def Client.new (cfg : Config) : IO Client := do
  return { cfg, proc := ← Std.Mutex.new none, nextId := ← IO.mkRef 1, restarts := ← IO.mkRef 0,
           lastMs := ← IO.mkRef 0, lastError := ← IO.mkRef "" }

/-- Spawn through `sh` so stderr can be appended to the log file. -/
def spawnProc (cfg : Config) : IO Proc := do
  if cfg.argv.isEmpty then throw (IO.userError "helper: empty argv")
  let script := "echo \"[$(date -u +%FT%TZ)] exec: $0 $*\" >> \"$SCMD_EXPLORE_HELPER_LOG\"; exec \"$0\" \"$@\" 2>>\"$SCMD_EXPLORE_HELPER_LOG\""
  let child ← IO.Process.spawn {
    cmd := "sh", args := #["-c", script] ++ cfg.argv, cwd := cfg.cwd,
    env := cfg.env.push ("SCMD_EXPLORE_HELPER_LOG", some cfg.log.toString) |>.push ("PYTHONUNBUFFERED", some "1"),
    stdin := .piped, stdout := .piped, stderr := .null, setsid := true }
  return { child, startedMs := ← IO.monoMsNow }

def killProc (p : Proc) : IO Unit := do
  try p.child.kill catch _ => pure ()
  let _ ← IO.asTask (do let _ ← p.child.wait; pure ()) Task.Priority.dedicated

/-- Read one line with a timeout (the read runs on a dedicated thread). `none` on timeout. -/
def getLineTimeout (h : IO.FS.Handle) (ms : Nat) : IO (Option String) := do
  let t ← IO.asTask h.getLine Task.Priority.dedicated
  let deadline := (← IO.monoMsNow) + ms
  repeat
    if ← IO.hasFinished t then break
    if (← IO.monoMsNow) ≥ deadline then return none
    IO.sleep 2
  match t.get with
  | .ok l => return some l
  | .error e => throw e

/-- One exchange on a live process: write the request, read lines until the answer with our id. -/
def exchange (p : Proc) (id : Nat) (line : String) (timeoutMs : Nat) : IO Json := do
  p.child.stdin.putStrLn line
  p.child.stdin.flush
  let deadline := (← IO.monoMsNow) + timeoutMs
  for _ in [0:100000] do
    let now ← IO.monoMsNow
    if now ≥ deadline then throw (IO.userError s!"helper: timeout after {timeoutMs} ms")
    match ← getLineTimeout p.child.stdout (deadline - now) with
    | none => throw (IO.userError s!"helper: timeout after {timeoutMs} ms")
    | some l =>
      if l.isEmpty then throw (IO.userError "helper: EOF (the helper died)")
      match Json.parse l with
      | .ok j@(.obj _) =>
        match Explore.Api.nat? j "id" with
        | some i => if i == id then return j
        | none => return j      -- a helper that does not echo ids: the next object is the answer
      | _ => pure ()
  throw (IO.userError "helper: too many stray lines")

/-- `call op params`: one request, retried once on a fresh helper when the first attempt fails at the
process level. A helper-level `{"error": …}` is returned as is (not retried). -/
def Client.call (c : Client) (op : String) (params : Json := Json.mkObj []) (timeoutMs? : Option Nat := none) :
    IO Json := do
  let timeoutMs := timeoutMs?.getD c.cfg.timeoutMs
  c.proc.atomically do
    let attempt (fresh : Bool) : StateRefT (Option Proc) IO (Except String Json) := do
      if fresh then
        if let some p := (← get) then killProc p
        set (none : Option Proc)
      let p ← match (← get) with
        | some p =>
          match ← p.child.tryWait with
          | none => pure p
          | some _ =>
            let p ← spawnProc c.cfg
            c.restarts.modify (· + 1)
            pure p
        | none =>
          let p ← spawnProc c.cfg
          c.restarts.modify (· + 1)
          pure p
      set (some p)
      let id ← c.nextId.modifyGet fun n => (n, n + 1)
      let req := (Json.mkObj [("id", Explore.Api.jnat id), ("op", .str op)]).mergeObj params
      let t0 ← IO.monoMsNow
      try
        let j ← exchange p id req.compress timeoutMs
        c.lastMs.set ((← IO.monoMsNow) - t0)
        return .ok j
      catch e =>
        c.lastError.set (toString e)
        killProc p
        set (none : Option Proc)
        return .error (toString e)
    match ← attempt false with
    | .ok j => return j
    | .error _ =>
      match ← attempt true with
      | .ok j => return j
      | .error e => return Explore.Api.errJ s!"helper ({op}): {e}"

/-- The helper's state for `/api/status`. -/
def Client.status (c : Client) : IO Json := do
  let alive ← c.proc.atomically do
    match (← get) with
    | some p => return (← p.child.tryWait).isNone
    | none => return false
  return Json.mkObj [("argv", .arr (c.cfg.argv.map .str)), ("alive", .bool alive),
    ("restarts", Explore.Api.jnat (← c.restarts.get)), ("last_ms", Explore.Api.jnat (← c.lastMs.get)),
    ("last_error", .str (← c.lastError.get))]

/-- Stop the helper. -/
def Client.stop (c : Client) : IO Unit := c.proc.atomically do
  if let some p := (← get) then killProc p
  set (none : Option Proc)

end Explore.Helper

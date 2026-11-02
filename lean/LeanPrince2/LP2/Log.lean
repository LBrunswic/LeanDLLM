import LP2.Ptx.Observable
import LP2.Model.Bit
/-!
# LP2.Log — the observation log as the models read it

A log is a session header, `obs` lines and an `end` line. The header names the external the harness ran on; a
log from another external is refused, not classified. The `obs` lines become `Core.Observation`s in order, until
the first line the harness could not observe (`obs: null`): the trace is that prefix, and what follows is reported as
unmeasured, never as corroborating or refuting.
-/

namespace LP2.Log
open Lean LP2.Ptx

/-- The external we declare: hyperlolipop's GPU, as `cuDeviceGetName`, `cuDeviceGetAttribute` and
`cuDriverGetVersion` report it, with the pinned assembler. -/
structure HostSpec where
  hostname : String
  gpu : String
  ccMajor : Nat
  ccMinor : Nat
  sms : Nat
  driver : Nat
  ptxasSha256 : String
  deriving DecidableEq, Repr

def hyperlolipop : HostSpec :=
  { hostname := "hyperlolipop", gpu := "NVIDIA GeForce RTX 4090 Laptop GPU", ccMajor := 8, ccMinor := 9, sms := 76,
    driver := 13040, ptxasSha256 := Hashes.ptxasSha256 }

/-- The session header as written (`{"kind":"session",…}`). -/
structure Session where
  hostname : String
  gpu : String
  cc : Nat × Nat
  driver : Nat
  sms : Nat
  ptxasSha256 : String
  planSha256 : String
  started : String
  deriving Repr

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption

def session? (s : String) : Option Session := do
  let j ← (Json.parse s).toOption
  guard ((str? j "kind") == some "session")
  let cc ← (j.getObjVal? "cc").toOption
  let ccs ← (cc.getArr?).toOption
  guard (ccs.size == 2)
  let major ← (ccs[0]!.getNat?).toOption; let minor ← (ccs[1]!.getNat?).toOption
  let ptxas ← (j.getObjVal? "ptxas").toOption
  let plan ← (j.getObjVal? "plan").toOption
  pure { hostname := ← str? j "hostname", gpu := ← str? j "gpu", cc := (major, minor), driver := ← nat? j "driver",
         sms := ← nat? j "sms", ptxasSha256 := ← str? ptxas "sha256", planSha256 := ← str? plan "sha256",
         started := ← str? j "started" }

def Session.matches (s : Session) (h : HostSpec) : Bool :=
  s.hostname == h.hostname && s.gpu == h.gpu && s.cc == (h.ccMajor, h.ccMinor) && s.sms == h.sms &&
  s.driver == h.driver && s.ptxasSha256 == h.ptxasSha256

/-- What a log gives the models. -/
structure Loaded where
  session : Session
  /-- The observations, in order, up to the first unmeasured line. -/
  obs : List (Core.Observation S)
  /-- The first unmeasured line, if any: its number, its input and the harness's reason. -/
  stoppedAt : Option (Nat × String × String)
  /-- Lines after the stop, not classified. -/
  unmeasured : Nat
  /-- The `end` line's verdict, if the log has one. -/
  ended : Option Bool

/-- Load a log. `sidecar b` gives the words of upload `b` (the plan's `in/<b>.hex`). -/
def load (host : HostSpec) (sidecar : Buf → Option (Array UInt32)) (text : String) : Except String Loaded := do
  let lines := (text.splitOn "\n").filter (· ≠ "")
  let some first := lines.head? | throw "empty log"
  let some session := session? first | throw "the first line is not a session header"
  if !session.matches host then
    throw s!"the log's external is not the declared one: {repr session} vs {repr host}"
  let mut obs : Array (Core.Observation S) := #[]
  let mut stopped : Option (Nat × String × String) := none
  let mut unmeasured := 0
  let mut ended : Option Bool := none
  for l in lines.tail do
    if l.startsWith "{\"kind\":\"end\"" then
      ended := (Json.parse l).toOption.bind fun j => (j.getObjValAs? Bool "ok").toOption
      continue
    let some ln := Observable.line? l | throw s!"unreadable line: {l.take 80}"
    let some input := Input.parse? sidecar ln.input | throw s!"line {ln.n}: unreadable input `{ln.input.take 80}`"
    match stopped, ln.obs with
    | none, some o => obs := obs.push { n := ln.n, input, obs := o }
    | none, none => stopped := some (ln.n, ln.input, ln.why)
    | some _, _ => unmeasured := unmeasured + 1
  pure { session, obs := obs.toList, stoppedAt := stopped, unmeasured, ended }

/-- The trace an observation list is. -/
def trace (obs : List (Core.Observation S)) : Core.Trace S := obs.map fun o => (o.input, o.obs)

end LP2.Log

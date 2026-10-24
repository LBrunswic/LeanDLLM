import Lean.Data.Json
import LP2.Ptx.Actuator
/-!
# LP2.Ptx.Observable — reading what the harness wrote

`lp2-run` writes one JSON object per line (`obs.jsonl`). This module turns an `obs` line into an `Obs`, which is
the surface's `Observable.read`. It is the only module of LP2 that imports `Lean`, and only for `Lean.Data.Json`.

The line schema (written by `tools/lp2-run/src/log.rs`):
```
{"kind":"obs","n":7,"input":"<plan line>","obs":<OBS>|null,"why":"<text when obs is null>","aux":{…}}
OBS = {"t":"ok"} | {"t":"fault"} | {"t":"data","words":N,"sha256":"…","hex":"<8·N hex digits>"}
    | {"t":"launched","status":"ok"|"refusedContract"|"refusedSha"|{"cudaError":N},"timing":null|<TIMING>}
TIMING = {"ns_med":N,"ns_min":N,"rounds_clean":N,"sm_khz_mean":N,"sm_khz_min":N,"sm_khz_max":N,"mem_khz_mean":N,
          "throttle":"0x…","temp_start_c":N,"temp_max_c":N,"samples":N}
```
Only `input` and `obs` reach the model; `aux` is for people.
-/

namespace LP2.Ptx.Observable
open Lean

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption

def status? (j : Json) : Option LaunchStatus :=
  match j with
  | .str "ok" => some .ok
  | .str "refusedContract" => some .refusedContract
  | .str "refusedSha" => some .refusedSha
  | _ => (nat? j "cudaError").map .cudaError

def timing? (j : Json) : Option Timing := do
  let nsMed ← nat? j "ns_med"; let nsMin ← nat? j "ns_min"; let roundsClean ← nat? j "rounds_clean"
  let smClkKHzMean ← nat? j "sm_khz_mean"; let smClkKHzMin ← nat? j "sm_khz_min"; let smClkKHzMax ← nat? j "sm_khz_max"
  let memClkKHzMean ← nat? j "mem_khz_mean"
  let thr ← str? j "throttle"
  let throttle ← if thr.startsWith "0x" then parseHex? (thr.drop 2).toString else none
  let tempStartC ← nat? j "temp_start_c"; let tempMaxC ← nat? j "temp_max_c"; let samples ← nat? j "samples"
  pure { nsMed, nsMin, roundsClean, smClkKHzMean, smClkKHzMin, smClkKHzMax, memClkKHzMean,
         throttle := throttle.toUInt64, tempStartC, tempMaxC, samples }

/-- `8·n` hex digits → `n` words. -/
def wordsOfHex? (n : Nat) (hex : String) : Option (Array UInt32) :=
  if hex.length != 8 * n then none else
  let cs := hex.toList.toArray
  (List.range n).foldlM (fun acc i =>
    (parseHex? (String.ofList (cs.extract (8 * i) (8 * i + 8)).toList)).map fun w => acc.push w.toUInt32) #[]

def obs? (j : Json) : Option Obs := do
  match ← str? j "t" with
  | "ok" => some .ok
  | "fault" => some .fault
  | "data" => do
    let n ← nat? j "words"
    let hex ← str? j "hex"
    let ws ← wordsOfHex? n hex
    some (.data ws)
  | "launched" => do
    let s ← status? (← (j.getObjVal? "status").toOption)
    let tm ← match j.getObjVal? "timing" with
      | .ok .null => some none
      | .ok t => (timing? t).map some
      | .error _ => some none
    some (.launched s tm)
  | _ => none

/-- One `obs` line of the log. `obs = none` means the harness could not observe (its `why` says what happened). -/
structure Line where
  n : Nat
  input : String
  obs : Option Obs
  why : String
  deriving Repr

def line? (s : String) : Option Line := do
  let j ← (Json.parse s).toOption
  guard ((str? j "kind") == some "obs")
  let n ← nat? j "n"
  let input ← str? j "input"
  let why := (str? j "why").getD ""
  match j.getObjVal? "obs" with
  | .ok .null => some { n, input, obs := none, why }
  | .ok o => do let ob ← obs? o; some { n, input, obs := some ob, why }
  | .error _ => none

/-- The surface's `read`: the bytes of one `obs` line. -/
def read (bytes : ByteArray) : Option Obs := do
  let s ← String.fromUTF8? bytes
  let l ← line? s
  l.obs

/-- The observable: the harness's JSONL, read by `read`. The instrument is `lp2-run` with `cuMemcpyDtoH` for data,
CUDA events for time and NVML for the clock. -/
def observable : Core.Observable S :=
  { id := observableId, instrument := "lp2-run: cuMemcpyDtoH, cuEventElapsedTime, NVML", channel := .kernelLaunch, read }

end LP2.Ptx.Observable

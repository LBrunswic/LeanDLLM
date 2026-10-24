import Core.Core
/-!
# LP2.Ptx.Surface — the PTX surface of the hyperlolipop 4090: what we can send, what comes back

One instruction per certified LeanPTX kernel launch, plus the memory operations around it. A launch names its
stem, the three shas the harness must reproduce, the grid, the block, the dynamic shared memory, and its arguments
in the order of the stem's host contract: buffers by handle, 32-bit integers, f32 bits. The surface knows no model
and no harness: it is the type of the plan file (`render`/`parse`, one line per instruction) and of the observable
the harness writes back. No `import Lean`.
-/

namespace LP2.Ptx

/-- A buffer handle, an index in the model's table. Never a device address. -/
abbrev Buf := Nat

/-- A kernel as sent: its stem (`~/LeanPTX/certified/<stem>.ptx`) and the three shas the harness must reproduce
before loading anything (the PTX text, the cubin ptxas produces from it, and ptxas itself). -/
structure Kernel where
  stem : String
  ptxSha256 : String
  cubinSha256 : String
  ptxasSha256 : String
  deriving DecidableEq, Repr, Inhabited

structure Dim3 where
  x : Nat
  y : Nat
  z : Nat
  deriving DecidableEq, Repr, Inhabited

/-- One argument of a launch, in the order of the contract's `param` lines. -/
inductive Arg
  | buf (b : Buf)
  | u32 (v : UInt32)
  | f32 (bits : UInt32)
  deriving DecidableEq, Repr, Inhabited

/-- The measurement condition requested of a launch. It is part of the input so that a domain can require it: the
harness is obliged to enforce it, and a launch it could not measure inside it is no observation at all. -/
structure Meas where
  reps : Nat
  rounds : Nat
  warmMs : Nat
  coolC : Nat
  clkLoMHz : Nat
  clkHiMHz : Nat
  throttleMask : UInt64
  minClean : Nat
  /-- The SM clock must be steady within a round: `(max − min) · 100 ≤ min · spreadPct` over its samples. -/
  spreadPct : Nat
  deriving DecidableEq, Repr, Inhabited

inductive Input
  | alloc (b : Buf) (bytes : Nat)
  | upload (b : Buf) (words : Array UInt32)
  | launch (k : Kernel) (grid block : Dim3) (dynShared : Nat) (args : List Arg) (meas : Meas)
  | download (b : Buf)
  | free (b : Buf)
  | sync
  deriving DecidableEq, Repr, Inhabited

/-- What a timed launch gave back, as the harness measured it. -/
structure Timing where
  nsMed : Nat
  nsMin : Nat
  roundsClean : Nat
  smClkKHzMean : Nat
  smClkKHzMin : Nat
  smClkKHzMax : Nat
  memClkKHzMean : Nat
  throttle : UInt64
  tempStartC : Nat
  tempMaxC : Nat
  samples : Nat
  deriving DecidableEq, Repr, Inhabited

/-- The observed cycles: the median time at the mean SM clock. -/
def Timing.cycles (t : Timing) : Nat := t.nsMed * t.smClkKHzMean / 1000000

inductive LaunchStatus
  | ok
  | refusedContract
  | refusedSha
  | cudaError (code : Nat)
  deriving DecidableEq, Repr, Inhabited

inductive Obs
  | ok
  | data (words : Array UInt32)
  | launched (status : LaunchStatus) (timing : Option Timing)
  | fault
  deriving DecidableEq, Repr, Inhabited

abbrev S : Core.Surface := ⟨Input, Obs⟩

/-! ## Text: hex words and the plan file -/

def hexW (w : Nat) (n : Nat) : String :=
  let s := String.ofList (Nat.toDigits 16 n)
  let full := String.ofList (List.replicate (w - s.length) '0') ++ s
  String.ofList (full.toList.drop (full.length - w))

def hex8 (x : UInt32) : String := hexW 8 x.toNat
def hex16 (x : UInt64) : String := hexW 16 x.toNat

def parseHex? (s : String) : Option Nat :=
  if s.isEmpty then none else
  s.toList.foldlM (fun acc c =>
    let d := if c.isDigit then some (c.toNat - '0'.toNat)
      else if 'a' ≤ c && c ≤ 'f' then some (c.toNat - 'a'.toNat + 10)
      else if 'A' ≤ c && c ≤ 'F' then some (c.toNat - 'A'.toNat + 10)
      else none
    d.map fun d => acc * 16 + d) 0

def renderWords (ws : Array UInt32) : String := String.join (ws.toList.map fun w => hex8 w ++ "\n")

def parseWords? (text : String) : Option (Array UInt32) :=
  let lines := (text.splitOn "\n").filter (· ≠ "")
  lines.foldlM (fun acc l => if l.length = 8 then (parseHex? l).map fun n => acc.push n.toUInt32 else none) #[]

def uploadFile (b : Buf) : String := s!"in/{b}.hex"

def Dim3.render (d : Dim3) : String := s!"{d.x},{d.y},{d.z}"
def Dim3.parse? (s : String) : Option Dim3 :=
  match s.splitOn "," with
  | [a, b, c] => do pure ⟨← a.toNat?, ← b.toNat?, ← c.toNat?⟩
  | _ => none

def Arg.render : Arg → String
  | .buf b => s!"b{b}"
  | .u32 v => s!"u{hex8 v}"
  | .f32 v => s!"f{hex8 v}"

def Arg.parse? (s : String) : Option Arg :=
  match s.toList with
  | 'b' :: rest => (String.ofList rest).toNat?.map .buf
  | 'u' :: rest => (parseHex? (String.ofList rest)).map fun n => .u32 n.toUInt32
  | 'f' :: rest => (parseHex? (String.ofList rest)).map fun n => .f32 n.toUInt32
  | _ => none

def Meas.render (m : Meas) : String :=
  s!"{m.reps},{m.rounds},{m.warmMs},{m.coolC},{m.clkLoMHz},{m.clkHiMHz},0x{hex16 m.throttleMask},{m.minClean},{m.spreadPct}"

def Meas.parse? (s : String) : Option Meas :=
  match s.splitOn "," with
  | [a, b, c, d, e, f, g, h, i] => do
    let reps ← a.toNat?; let rounds ← b.toNat?; let warmMs ← c.toNat?; let coolC ← d.toNat?
    let lo ← e.toNat?; let hi ← f.toNat?
    let mask ← if g.startsWith "0x" then parseHex? (g.drop 2).toString else none
    let minClean ← h.toNat?; let spreadPct ← i.toNat?
    pure { reps, rounds, warmMs, coolC, clkLoMHz := lo, clkHiMHz := hi, throttleMask := mask.toUInt64, minClean, spreadPct }
  | _ => none

def Input.render : Input → String
  | .alloc b bytes => s!"alloc {b} {bytes}"
  | .upload b ws => s!"upload {b} {ws.size} {uploadFile b}"
  | .launch k grid block dyn args m =>
    s!"launch {k.stem} ptx={k.ptxSha256} cubin={k.cubinSha256} ptxas={k.ptxasSha256} " ++
    s!"grid={grid.render} block={block.render} dyn={dyn} args={",".intercalate (args.map Arg.render)} meas={m.render}"
  | .download b => s!"download {b}"
  | .free b => s!"free {b}"
  | .sync => "sync"

private def field? (toks : List String) (key : String) : Option String :=
  toks.findSome? fun tok => if tok.startsWith (key ++ "=") then some (tok.drop (key.length + 1)).toString else none

/-- Parse one plan line. `sidecar b` supplies the words of upload `b`. -/
def Input.parse? (sidecar : Buf → Option (Array UInt32)) (line : String) : Option Input :=
  match (line.splitOn " ").filter (· ≠ "") with
  | ["alloc", b, n] => do pure (.alloc (← b.toNat?) (← n.toNat?))
  | ["upload", b, n, f] => do
    let b ← b.toNat?; let n ← n.toNat?
    guard (f = uploadFile b)
    let ws ← sidecar b
    guard (ws.size = n)
    pure (.upload b ws)
  | "launch" :: stem :: rest => do
    let k : Kernel := { stem, ptxSha256 := ← field? rest "ptx", cubinSha256 := ← field? rest "cubin",
                        ptxasSha256 := ← field? rest "ptxas" }
    let grid ← Dim3.parse? (← field? rest "grid")
    let block ← Dim3.parse? (← field? rest "block")
    let dyn ← (← field? rest "dyn").toNat?
    let args ← ((← field? rest "args").splitOn ",").mapM Arg.parse?
    let m ← Meas.parse? (← field? rest "meas")
    pure (.launch k grid block dyn args m)
  | ["download", b] => do pure (.download (← b.toNat?))
  | ["free", b] => do pure (.free (← b.toNat?))
  | ["sync"] => some .sync
  | _ => none

def planHeader : String := "lp2 plan 2"

def renderPlan (is : List Input) : String :=
  planHeader ++ "\n" ++ String.join (is.map fun i => i.render ++ "\n")

def parsePlan? (sidecar : Buf → Option (Array UInt32)) (text : String) : Option (List Input) :=
  match (text.splitOn "\n").filter (· ≠ "") with
  | h :: ls => if h = planHeader then ls.mapM (Input.parse? sidecar) else none
  | [] => none

def sidecars (is : List Input) : List (Buf × Array UInt32) :=
  is.filterMap fun | .upload b ws => some (b, ws) | _ => none

end LP2.Ptx

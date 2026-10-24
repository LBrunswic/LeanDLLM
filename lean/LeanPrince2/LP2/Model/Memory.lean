import LP2.Ptx.Actuator
/-!
# LP2.Model.Memory — the model's memory management

The model state is a table of global buffers by handle: byte size and contents as 32-bit words. Allocation poisons
the contents (`0xcdcdcdcd`, as the harness does), an upload replaces them, a download reads them, a free removes
the handle, a launch overwrites the words of its output parameters and nothing else. Any misuse puts the state in
`faulted`, after which every prediction is `fault`.

Shared memory, registers and barriers are not in this state: they are internal to a launch, and the certificate of
each kernel proves that its interleavings are race-free and all end in the one result (`*_every_interleaving`,
`BarrierRaceFree` for the shuffle kernels), under LeanPTX's assumption A2 that the hardware schedules as the PTX
model says. Between launches on one stream the GPU is sequentially consistent (A5). So a launch is one step here.

For the host contract the model gives every buffer an address: `addr b = (b + 1) · 2^32`, 16-byte aligned and
pairwise apart by construction, so that `LeanPTX.Host.Contract.check` can be run on the model's table exactly as the
harness runs it on the driver's allocations.
-/

namespace LP2.Model
open LP2.Ptx

structure Entry where
  bytes : Nat
  words : Array UInt32
  deriving DecidableEq, Repr, Inhabited

structure Mem where
  bufs : List (Buf × Entry) := []
  faulted : Bool := false
  deriving DecidableEq, Repr, Inhabited

namespace Mem

def init : Mem := {}

def lookup (m : Mem) (b : Buf) : Option Entry := (m.bufs.find? (·.1 == b)).map (·.2)

def set (m : Mem) (b : Buf) (e : Entry) : Mem :=
  { m with bufs := (b, e) :: m.bufs.filter (·.1 != b) }

def remove (m : Mem) (b : Buf) : Mem := { m with bufs := m.bufs.filter (·.1 != b) }

def fault (m : Mem) : Mem := { m with faulted := true }

def poison : UInt32 := 0xcdcdcdcd

def alloc (m : Mem) (b : Buf) (bytes : Nat) : Mem :=
  if m.faulted || (m.lookup b).isSome || bytes % 4 != 0 || bytes == 0 || bytes > 4294967296 then m.fault
  else m.set b { bytes, words := Array.replicate (bytes / 4) poison }

def upload (m : Mem) (b : Buf) (ws : Array UInt32) : Mem :=
  match m.lookup b with
  | some e => if m.faulted || ws.size * 4 != e.bytes then m.fault else m.set b { e with words := ws }
  | none => m.fault

def free (m : Mem) (b : Buf) : Mem :=
  if m.faulted || (m.lookup b).isNone then m.fault else m.remove b

/-- The words of `b` when it is allocated and holds at least `n` words. -/
def wordsOf (m : Mem) (b : Buf) (n : Nat) : Option (Array UInt32) :=
  match m.lookup b with
  | some e => if n ≤ e.words.size then some e.words else none
  | none => none

/-- Overwrite the first `ws.size` words of `b`; a fault if `b` is smaller. -/
def writeOut (m : Mem) (b : Buf) (ws : Array UInt32) : Mem :=
  match m.lookup b with
  | some e => if ws.size ≤ e.words.size then m.set b { e with words := ws ++ e.words.extract ws.size e.words.size } else m.fault
  | none => m.fault

/-- The model's address of a handle: aligned, apart, below `2^64`. -/
def addr (b : Buf) : Nat := (b + 1) * 4294967296

def allocs (m : Mem) : List LeanPTX.Host.Alloc := m.bufs.map fun (b, e) => ⟨addr b, e.bytes⟩

/-- A launch as the host contract sees it, with the model's addresses. -/
def hostLaunch (grid block : Dim3) (dyn : Nat) (args : List Arg) : LeanPTX.Host.HostLaunch :=
  { grid := grid.toPtx, block := block.toPtx,
    values := args.map fun | .buf b => addr b | .u32 v => v.toNat | .f32 v => v.toNat,
    dynShared := dyn }

end Mem

end LP2.Model

import LP2.Model.Memory
import LeanPTX.Flash.Spec
/-!
# LP2.Model.Bit — the bit-level model of the 4090 running the certified kernels

A launch admitted by its contract writes its output parameters with the kernel's certified specification, bit for
bit, and touches nothing else (the certificate's frame condition). The specifications are LeanPTX's own
(`matmul_fma`: `MMF.dotAt`, the fma fold from `+0`; `matmulNT_fma`: `MMF.dotAtNT`; `scale`: `F32.mul`;
`row_softmax`: `SM.spec`, max then `exp32` of the shifted scores then the sum then `div.rn`; the flash stems:
`flashAtB`). These are the families `wired` here; every other certified stem is admitted and timed but its value
is not modelled, and the bit model's domain excludes it.

Control is `exact` on every download: bit equality, which is what LeanPTX's assumption A1 (the GPU agrees with
`Ptx.Sem`) certifies.
-/

namespace LP2.Model.Bit
open LP2.Ptx LeanPTX LeanPTX.Flash

def asF32 (ws : Array UInt32) : Nat → F32 := fun e => (ws.getD e 0).toBitVec

/-- The flash stems' tile geometry and head width (`Flash/I/<stem>.lean`). -/
def flashGeo : String → Option (FGeo × Nat)
  | "flash_d64" => some (⟨64, 64, 3, 8⟩, 64)
  | "flash_d128" => some (⟨64, 32, 3, 4⟩, 128)
  | "flash_d64b" => some (⟨64, 16, 2, 4⟩, 64)
  | _ => none

/-- The stems whose value the bit model computes. -/
def wired : String → Bool
  | "flash_d64" | "flash_d128" | "flash_d64b" => true
  | "matmulNT_fma" | "matmulNT_db" | "matmul_fma" | "matmul_db" | "matmul_db_v4" => true
  | "scale" | "row_softmax" => true
  | _ => false

/-- The contract check with the model's addresses: the same `Contract.check` the harness runs. -/
def launchOk (m : Mem) (k : Kernel) (grid block : Dim3) (dyn : Nat) (args : List Arg) : Bool :=
  match instr? k.stem with
  | some i => i.kernel == some k && (match i.contract with
      | some c => c.check (Mem.hostLaunch grid block dyn args) m.allocs
      | none => false)
  | none => false

/-- The output of a wired launch, or `none` when the stem is not wired or the arguments do not fit. -/
def value (m : Mem) (stem : String) (grid : Dim3) (args : List Arg) : Option (Buf × Array UInt32) :=
  match flashGeo stem, args with
  | some (geo, d), [.buf o, .buf q, .buf kk, .buf v, .f32 sc, .u32 cz, .u32 nq, .u32 nk] => do
    let bh := grid.x
    let fd : FDims := { nq := nq.toNat, nk := nk.toNat, d, dv := d }
    let Q ← m.wordsOf q (bh * nq.toNat * d); let K ← m.wordsOf kk (bh * nk.toNat * d); let V ← m.wordsOf v (bh * nk.toNat * d)
    let out := Array.ofFn (n := bh * nq.toNat * d) fun idx =>
      let e := idx.val
      UInt32.ofBitVec (flashAtB geo fd sc.toBitVec (cz != 0) (asF32 Q) (asF32 K) (asF32 V) (e / (nq.toNat * d)) ((e / d) % nq.toNat) (e % d))
    pure (o, out)
  | none, _ =>
    match stem, args with
    | "matmulNT_fma", [.buf o, .buf a, .buf b, .u32 kd, .u32 n] | "matmulNT_db", [.buf o, .buf a, .buf b, .u32 kd, .u32 n] => do
      let M := grid.y
      let A ← m.wordsOf a (M * kd.toNat); let B ← m.wordsOf b (n.toNat * kd.toNat)
      let out := Array.ofFn (n := M * n.toNat) fun idx =>
        UInt32.ofBitVec (Ptx.Examples.MMF.dotAtNT kd.toBitVec (asF32 A) (asF32 B) (idx.val / n.toNat) (idx.val % n.toNat))
      pure (o, out)
    | "matmul_fma", [.buf o, .buf a, .buf b, .u32 kd, .u32 n] | "matmul_db", [.buf o, .buf a, .buf b, .u32 kd, .u32 n]
    | "matmul_db_v4", [.buf o, .buf a, .buf b, .u32 kd, .u32 n] => do
      let M := grid.y
      let A ← m.wordsOf a (M * kd.toNat); let B ← m.wordsOf b (kd.toNat * n.toNat)
      let out := Array.ofFn (n := M * n.toNat) fun idx =>
        UInt32.ofBitVec (Ptx.Examples.MMF.dotAt kd.toBitVec n.toBitVec (asF32 A) (asF32 B) (idx.val / n.toNat) (idx.val % n.toNat))
      pure (o, out)
    | "scale", [.buf o, .buf x, .f32 s, .u32 n] => do
      let X ← m.wordsOf x n.toNat
      pure (o, Array.ofFn (n := n.toNat) fun j => UInt32.ofBitVec (F32.mul s.toBitVec (asF32 X j.val)))
    | "row_softmax", [.buf o, .buf x, .u32 n, .u32 mm, .u32 cz] => do
      let X ← m.wordsOf x (mm.toNat * n.toNat)
      pure (o, Array.ofFn (n := mm.toNat * n.toNat) fun idx =>
        UInt32.ofBitVec (Ptx.Examples.SM.spec n.toBitVec cz.toBitVec (asF32 X) (idx.val / n.toNat) (idx.val % n.toNat)))
    | _, _ => none
  | some _, _ => none

def next (m : Mem) : Input → Mem
  | .alloc b bytes => m.alloc b bytes
  | .upload b ws => m.upload b ws
  | .download _ => m
  | .free b => m.free b
  | .sync => m
  | .launch k grid block dyn args _ =>
    if m.faulted then m
    else if !launchOk m k grid block dyn args then m   -- refused by the contract: the harness launches nothing
    else if !wired k.stem then m                         -- admitted, value not modelled
    else match value m k.stem grid args with
      | some (o, ws) => m.writeOut o ws
      | none => m.fault

def predict (m : Mem) : Input → Obs
  | .alloc b bytes => if (m.alloc b bytes).faulted then .fault else .ok
  | .upload b ws => if (m.upload b ws).faulted then .fault else .ok
  | .download b => if m.faulted then .fault else match m.lookup b with
    | some e => .data e.words
    | none => .fault
  | .free b => if (m.free b).faulted then .fault else .ok
  | .sync => if m.faulted then .fault else .ok
  | i@(.launch k grid block dyn args _) =>
    if m.faulted then .fault
    else if !i.admits then .launched .refusedSha none
    else if !launchOk m k grid block dyn args then .launched .refusedContract none
    else .launched .ok none

/-- Equality everywhere, except that a launch is compared on its status only (its timing is the time model's). -/
def near : Input → Obs → Obs → Bool
  | .launch .., .launched s _, .launched s' _ => s == s'
  | _, p, o => p == o

def model : Core.Model S := { MState := Mem, predict, next, near }

/-- The bit model's domain: admitted inputs whose launches are of wired stems. -/
def domain : Core.Domain S
  | i@(.launch k ..) => i.admits && wired k.stem
  | i => i.admits

theorem exactOn_download (b : Buf) : model.exactOn (.download b) := by
  intro a c h
  simp only [model, near] at h
  exact eq_of_beq h

end LP2.Model.Bit

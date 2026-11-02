import ScmdReal.Gpu.Observable

/-!
# Gpu.ObservableChecks — the read-back parser's checks, in the kernel

The ustar writer for the examples (`tarOf`) and the `readRaw` checks on example bundles.

Split out of `ScmdReal.Gpu.Observable` (section 9) on 2026-10-24 so that no single module's elaboration exceeds the
16 GB per-process limit on node1: the `decide +kernel` checks over example ustar bundles together peaked above
16 GB in one file. The statements and proofs are unchanged; the names stay in `ScmdReal.Gpu.Observable`.
-/

namespace ScmdReal.Gpu.Observable

open ScmdReal.Gpu (DataPos DrawRecord ControlRecord)

/-! ## 9. Checks, in the kernel

A ustar WRITER for the examples (`tarOf`): a 512-byte header with the name, the octal size, the type `0` and the
`ustar` magic; the data padded to 512; two zero blocks. -/

/-- `n` zero bytes. -/
def zeros (n : Nat) : List UInt8 := List.replicate n 0

/-- An octal field of width `w` (`w - 1` digits and a NUL). -/
def octalField (x w : Nat) : List UInt8 :=
  let ds := (Nat.toDigits 8 x).map (fun c => c.toNat.toUInt8)
  List.replicate (w - 1 - ds.length) 48 ++ ds ++ [0]

/-- One member's header and padded data. -/
def tarEntry (name : String) (data : List UInt8) : List UInt8 :=
  let n := ascii name
  n ++ zeros (100 - n.length) ++ zeros 24 ++ octalField data.length 12 ++ zeros 20 ++ [48] ++ zeros 100 ++
    ascii "ustar" ++ [0] ++ zeros 249 ++ data ++ zeros ((512 - data.length % 512) % 512)

/-- An archive of members. -/
def tarOf (ms : List (String × List UInt8)) : ByteArray :=
  ByteArray.mk ((ms.flatMap fun (n, d) => tarEntry n d) ++ zeros 1024).toArray

/-- A step row's line, as `metrics.py` writes it (fields beyond the five are ignored). -/
def exampleStepLine : List UInt8 :=
  ascii "{\"kind\": \"step\", \"step\": 1, \"loss\": 1.0, \"grad_norm_preclip\": 2.5, \"grad_norm_postclip\": 1.0, \"lr\": 1.5e-06, \"mfu\": 0.01}\n"

/-- A launch that took one step with loss `1.0`. -/
def exampleLoss : ByteArray := tarOf [("exit", ascii "0\n"), ("metrics.jsonl", exampleStepLine)]

theorem readRaw_exampleLoss : readRaw [] exampleLoss =
    some (.trained 0 [{ step := 1, loss := 1, gradPre := 5 / 2, gradPost := 1, lr := 3 / 2000000 }] [] [] []) := by
  decide +kernel

/-- A diverging launch's journal: a skipped step's event and an unrelated event, exit 1. -/
def exampleDraws : ByteArray := tarOf [("exit", ascii "1\n"), ("metrics.jsonl",
  ascii "{\"kind\": \"event\", \"event\": \"nonfinite_step\", \"payload\": {\"step\": 7, \"reason\": \"x\"}}\n{\"kind\": \"event\", \"event\": \"start\", \"payload\": {}}\n")]

/-- It is a training record (one skip, exit 1), not a refusal. -/
theorem readRaw_exampleDraws : readRaw [] exampleDraws = some (.trained 1 [] [7] [] []) := by decide +kernel

/-- A refusal: exit 2, nothing written. -/
def exampleLogits : ByteArray := tarOf [("exit", ascii "2\n")]

theorem readRaw_exampleLogits : readRaw [] exampleLogits = some (.refused 2) := by decide +kernel

/-- An archive with no `exit` member is refused. -/
theorem readRaw_trailing : readRaw [] (tarOf [("metrics.jsonl", exampleStepLine)]) = none := by decide +kernel

/-- A `NaN` loss (Python's `json` writes the bare token) is refused. -/
theorem readRaw_nan : readRaw [] (tarOf [("exit", ascii "0\n"),
    ("metrics.jsonl", ascii "{\"kind\": \"step\", \"step\": 1, \"loss\": NaN, \"grad_norm_preclip\": 1, \"grad_norm_postclip\": 1, \"lr\": 1}\n")]) = none := by
  decide +kernel

/-- The example launch reads as one step of real loss `1`. -/
theorem read_exampleLoss {ι : Type} {N : Nat} (enum : ι ≃ Fin N) :
    read enum exampleLoss = some (.trained ⟨0, [⟨1, ((1 : ℚ) : ℝ), ((5 / 2 : ℚ) : ℝ), ((1 : ℚ) : ℝ),
      ((3 / 2000000 : ℚ) : ℝ)⟩], [], [], []⟩) := by
  simp only [read, readWith, readRaw_exampleLoss, Option.bind_some, Raw.toObs, List.mapM_nil, List.map_cons,
    List.map_nil]
  rfl

end ScmdReal.Gpu.Observable

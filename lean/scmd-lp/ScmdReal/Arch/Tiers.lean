import ScmdReal.Arch
import ScmdReal.Objective.Variants

/-!
# Arch.Tiers — `ScmdConfig` with every switch, the 43-key `TIERS` registry, the run tiers, `tier_key`

`ScmdReal/Arch.lean` is the forward pass of ONE configuration family: the v6 gen-1 switches. This file states the
whole configuration record (`ScmdConfig`, every field with the code's default) so that every switch the forward pass
fixes is named with its gen-1 value, and carries the registry as DATA, generated from `scmd.model.scmd.TIERS` at
`47b70ba` (43 keys; a throwaway script read the frozen dataclasses — the values are the code's, not retyped).

What is proved here:
* the three v6 model tiers are `Scmd.Geometry`'s (`pilotV6_geometry` …) and are exactly the configurations
  `Arch.forward` models (`ArchConfig.Modelled`, `v6_modelled`); the DV and tree tiers are not (`pilotV6Dv_not_modelled`);
* `expected_params` (the code's own formula) gives 47,744,513 / 7,677,697 / 407,473 for the three v6 tiers, and
  `Arch.Params` holds exactly that many scalars (`numScalars_eq`);
* every `pilot40m-v6*` run tier reads model tier `pilot_v6`, except `pilot40m-v6-dv` (`pilot_v6_dv`);
* `tier_key` (`scmd/eval/smoke.py:105-139`) omits `index_pool` (H) and `k_max`: two configurations differing only
  there collide (`tierKey_ignores_H`), and the registry's declared-undecidable pairs collide as declared;
* the init/noise seed coupling: under `init_seed_from_run` the model's init generator and the objective's noise
  generator are seeded with the SAME integer, with no domain separation (`init_noise_seed_coupled`).

The real-valued fields are `ℚ` here (data, decidable); the forward pass reads none of them except `init_std`
(an init, not modelled) and `dropout_dec` (`0`, the case modelled).
-/

namespace ScmdReal.Arch.Tiers

/-- `ScmdConfig`: every field, with the code's default. src: scmd/model/scmd.py:212-436 -/
structure ArchConfig where
  name : String
  vocabSize : Nat
  d : Nat
  h : Nat
  nEnc : Nat
  nDec : Nat
  lt : Nat := 128
  ly : Nat := 384
  lp : Nat := 80
  kMax : Nat := 64
  /-- `N(0, init_std)` on every ≥2-D parameter (`scmd.py:232`). -/
  initStd : ℚ := 1 / 50
  /-- the encoder's final LayerNorm (`scmd.py:235`); gen-1 ON. -/
  encFinalNorm : Bool := true
  /-- R9's two-knob init solve (`scmd.py:237`); gen-1 ON. -/
  r9Calibrate : Bool := true
  r9TargetRatio : ℚ := 1
  r9TargetArgmaxRatio : ℚ := 1
  r9CalExamples : Nat := 4
  /-- `"set"` or S30's `"gnn_mp"` refiner (`scmd.py:257`); gen-1 `"set"`. -/
  encoderKind : String := "set"
  mpRounds : Nat := 0
  mpShared : Bool := true
  /-- S30's signature bag (`scmd.py:265`); gen-1 OFF. -/
  sigBag : Bool := false
  sigVocab : Nat := 4096
  /-- the dual `[text ; signature]` pointer key (`scmd.py:278`); gen-1 OFF. -/
  dualKey : Bool := false
  sigSplitId : Nat := 0
  /-- the dual key's attribution control (`scmd.py:297`); gen-1 OFF. -/
  nullChannel : Bool := false
  /-- pointer ids in the target stream (`scmd.py:305`); gen-1 OFF. -/
  targetPointers : Bool := false
  initSeed : Nat := 0
  /-- A5's matched AR arm (`scmd.py:308`; `build(…, causal=True)`). -/
  causal : Bool := false
  /-- decoder dropout (`scmd.py:319`); gen-1 `0`. -/
  dropoutDec : ℚ := 0
  nCore : Nat := 0
  indexPool : Nat := 0
  nRoles : Nat := 0
  /-- `"none"` or `"late"` handle anchoring (`scmd.py:354`); gen-1 `"late"`. -/
  anchor : String := "none"
  slotPack : Bool := false
  poolOwn : Bool := false
  /-- RV-07(c)'s factorised pointer gate (`scmd.py:379`); gen-1 OFF. -/
  ptrGate : Bool := false
  /-- A4, the code-tree decoder (`scmd.py:385`); gen-1 OFF. `nCons`/`nSlots` are the sidecar's (D25). -/
  tree : Bool := false
  nCons : Nat := 0
  nSlots : Nat := 0
  ln : Nat := 0
  treePe : String := "struct"
  ancBias : Bool := false
  /-- [S43h]'s shown static core (`scmd.py:417`); gen-1 ON. -/
  coreShown : Bool := false
  /-- A6, the dynamic vocabulary (`scmd.py:427`); gen-1 OFF. -/
  dv : Bool := false
  dynamicSize : Nat := 0
  dvBindLayer : Nat := 0
  deriving Repr, DecidableEq

/-- The tied table's row count `V_out = vocab_size + n_core`. -/
def ArchConfig.vOut (c : ArchConfig) : Nat := c.vocabSize + c.nCore

/-! ## The registry — generated from `scmd.model.scmd.TIERS` -/

/-- `pilot` = `PILOT`. src: scmd/model/scmd.py:741 -/
def pilot : ArchConfig :=
  { name := "pilot", vocabSize := 16384, d := 512, h := 8, nEnc := 4, nDec := 6 }
/-- `main` = `MAIN`. src: scmd/model/scmd.py:742 -/
def main : ArchConfig :=
  { name := "main", vocabSize := 32768, d := 768, h := 12, nEnc := 6, nDec := 8 }
/-- `micro` = `MICRO`. src: scmd/model/scmd.py:785 -/
def micro : ArchConfig :=
  { name := "micro", vocabSize := 16384, d := 256, h := 8, nEnc := 3, nDec := 4 }
/-- `small` = `SMALL`. src: scmd/model/scmd.py:752 -/
def small : ArchConfig :=
  { name := "small", vocabSize := 2048, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 20, ly := 36 }
/-- `perm` = `PERM`. src: scmd/model/scmd.py:758 -/
def perm : ArchConfig :=
  { name := "perm", vocabSize := 2048, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 12, ly := 36, lp := 14,
    kMax := 16 }
/-- `micro_l5` = `MICRO_L5`. src: scmd/model/scmd.py:816 -/
def microL5 : ArchConfig :=
  { name := "micro_l5", vocabSize := 16384, d := 304, h := 8, nEnc := 2, nDec := 3 }
/-- `micro_l14` = `MICRO_L14`. src: scmd/model/scmd.py:817 -/
def microL14 : ArchConfig :=
  { name := "micro_l14", vocabSize := 16384, d := 184, h := 8, nEnc := 6, nDec := 8 }
/-- `micro_l20` = `MICRO_L20`. src: scmd/model/scmd.py:818 -/
def microL20 : ArchConfig :=
  { name := "micro_l20", vocabSize := 16384, d := 152, h := 8, nEnc := 8, nDec := 12 }
/-- `pilot_v5` = `PILOT_V5`. src: scmd/model/scmd.py:914 -/
def pilotV5 : ArchConfig :=
  { name := "pilot_v5", vocabSize := 16384, d := 512, h := 8, nEnc := 4, nDec := 6, lt := 384, ly := 1024,
    kMax := 32 }
/-- `pilot_gnn` = `PILOT_GNN`. src: scmd/model/scmd.py:830 -/
def pilotGnn : ArchConfig :=
  { name := "pilot_gnn", vocabSize := 16384, d := 512, h := 8, nEnc := 4, nDec := 6, encoderKind := "gnn_mp",
    mpRounds := 2 }
/-- `micro_gnn` = `MICRO_GNN`. src: scmd/model/scmd.py:831 -/
def microGnn : ArchConfig :=
  { name := "micro_gnn", vocabSize := 16384, d := 256, h := 8, nEnc := 3, nDec := 4, encoderKind := "gnn_mp",
    mpRounds := 2 }
/-- `pilot_dual` = `PILOT_DUAL`. src: scmd/model/scmd.py:852 -/
def pilotDual : ArchConfig :=
  { name := "pilot_dual", vocabSize := 16384, d := 512, h := 8, nEnc := 4, nDec := 6, dualKey := true,
    sigSplitId := 15848 }
/-- `micro_dual` = `MICRO_DUAL`. src: scmd/model/scmd.py:853 -/
def microDual : ArchConfig :=
  { name := "micro_dual", vocabSize := 16384, d := 256, h := 8, nEnc := 3, nDec := 4, dualKey := true,
    sigSplitId := 15848 }
/-- `micro_null` = `MICRO_NULL`. src: scmd/model/scmd.py:856 -/
def microNull : ArchConfig :=
  { name := "micro_null", vocabSize := 16384, d := 256, h := 8, nEnc := 3, nDec := 4, dualKey := true,
    sigSplitId := 15848, nullChannel := true }
/-- `pilot_sig` = `PILOT_SIG`. src: scmd/model/scmd.py:840 -/
def pilotSig : ArchConfig :=
  { name := "pilot_sig", vocabSize := 16384, d := 512, h := 8, nEnc := 4, nDec := 6, sigBag := true,
    sigVocab := 1024 }
/-- `micro_sig` = `MICRO_SIG`. src: scmd/model/scmd.py:841 -/
def microSig : ArchConfig :=
  { name := "micro_sig", vocabSize := 16384, d := 256, h := 8, nEnc := 3, nDec := 4, sigBag := true,
    sigVocab := 512 }
/-- `pilot_gnnsig` = `PILOT_GNNSIG`. src: scmd/model/scmd.py:842 -/
def pilotGnnsig : ArchConfig :=
  { name := "pilot_gnnsig", vocabSize := 16384, d := 512, h := 8, nEnc := 4, nDec := 6, encoderKind := "gnn_mp",
    mpRounds := 2, sigBag := true, sigVocab := 1024 }
/-- `micro_gnnsig` = `MICRO_GNNSIG`. src: scmd/model/scmd.py:844 -/
def microGnnsig : ArchConfig :=
  { name := "micro_gnnsig", vocabSize := 16384, d := 256, h := 8, nEnc := 3, nDec := 4, encoderKind := "gnn_mp",
    mpRounds := 2, sigBag := true, sigVocab := 512 }
/-- `small_gnn` = `SMALL_GNN`. src: scmd/model/scmd.py:857 -/
def smallGnn : ArchConfig :=
  { name := "small_gnn", vocabSize := 2048, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 20, ly := 36,
    encoderKind := "gnn_mp", mpRounds := 2 }
/-- `perm_gnn` = `PERM_GNN`. src: scmd/model/scmd.py:858 -/
def permGnn : ArchConfig :=
  { name := "perm_gnn", vocabSize := 2048, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 12, ly := 36, lp := 14,
    kMax := 16, encoderKind := "gnn_mp", mpRounds := 2 }
/-- `pilot_v5e` = `PILOT_V5E`. src: scmd/model/scmd.py:984 -/
def pilotV5e : ArchConfig :=
  { name := "pilot_v5e", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512, lp := 256,
    kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `pilot_v5e_leancore` = `PILOT_V5E_LEANCORE`. src: scmd/model/scmd.py:988 -/
def pilotV5eLeancore : ArchConfig :=
  { name := "pilot_v5e_leancore", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, nCore := 164, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true,
    poolOwn := true }
/-- `pilot_v5e_top100` = `PILOT_V5E_TOP100`. src: scmd/model/scmd.py:990 -/
def pilotV5eTop100 : ArchConfig :=
  { name := "pilot_v5e_top100", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, nCore := 100, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true,
    poolOwn := true }
/-- `pilot_v5e_e4d7` = `PILOT_V5E_E4D7`. src: scmd/model/scmd.py:999 -/
def pilotV5eE4d7 : ArchConfig :=
  { name := "pilot_v5e_e4d7", vocabSize := 2560, d := 512, h := 8, nEnc := 4, nDec := 7, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `pilot_v5e_e3d4` = `PILOT_V5E_E3D4`. src: scmd/model/scmd.py:1000 -/
def pilotV5eE3d4 : ArchConfig :=
  { name := "pilot_v5e_e3d4", vocabSize := 2560, d := 512, h := 8, nEnc := 3, nDec := 4, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `pilot_v5e_e6d5` = `PILOT_V5E_E6D5`. src: scmd/model/scmd.py:1001 -/
def pilotV5eE6d5 : ArchConfig :=
  { name := "pilot_v5e_e6d5", vocabSize := 2560, d := 512, h := 8, nEnc := 6, nDec := 5, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `pilot_v5e_foundation` = `PILOT_V5E_FOUNDATION`. src: scmd/model/scmd.py:1003 -/
def pilotV5eFoundation : ArchConfig :=
  { name := "pilot_v5e_foundation", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, nCore := 401, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true,
    poolOwn := true }
/-- `pilot_v5e_leancore_shown` = `PILOT_V5E_LEANCORE_SHOWN`. src: scmd/model/scmd.py:1008 -/
def pilotV5eLeancoreShown : ArchConfig :=
  { name := "pilot_v5e_leancore_shown", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024,
    ly := 512, lp := 256, kMax := 128, nCore := 164, indexPool := 1024, nRoles := 11, anchor := "late",
    slotPack := true, poolOwn := true, coreShown := true }
/-- `pilot_v5e_init_shown` = `PILOT_V5E_INIT_SHOWN`. src: scmd/model/scmd.py:1009 -/
def pilotV5eInitShown : ArchConfig :=
  { name := "pilot_v5e_init_shown", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, nCore := 1164, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true,
    poolOwn := true, coreShown := true }
/-- `pilot_v5e_deep` = `PILOT_V5E_DEEP`. src: scmd/model/scmd.py:1014 -/
def pilotV5eDeep : ArchConfig :=
  { name := "pilot_v5e_deep", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `micro_v5e` = `MICRO_V5E`. src: scmd/model/scmd.py:1020 -/
def microV5e : ArchConfig :=
  { name := "micro_v5e", vocabSize := 2560, d := 256, h := 8, nEnc := 1, nDec := 5, lt := 1024, ly := 512, lp := 256,
    kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `small_v5e` = `SMALL_V5E`. src: scmd/model/scmd.py:1023 -/
def smallV5e : ArchConfig :=
  { name := "small_v5e", vocabSize := 2560, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 1024, ly := 512, lp := 256,
    kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true }
/-- `micro_v5e_gate` = `MICRO_V5E_GATE`. src: scmd/model/scmd.py:1022 -/
def microV5eGate : ArchConfig :=
  { name := "micro_v5e_gate", vocabSize := 2560, d := 256, h := 8, nEnc := 1, nDec := 5, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    ptrGate := true }
/-- `pilot_v6` = `PILOT_V6`. src: scmd/model/scmd.py:1049 -/
def pilotV6 : ArchConfig :=
  { name := "pilot_v6", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512, lp := 256,
    kMax := 128, nCore := 500, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    coreShown := true }
/-- `micro_v6` = `MICRO_V6`. src: scmd/model/scmd.py:1051 -/
def microV6 : ArchConfig :=
  { name := "micro_v6", vocabSize := 2560, d := 256, h := 8, nEnc := 1, nDec := 5, lt := 1024, ly := 512, lp := 256,
    kMax := 128, nCore := 500, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    coreShown := true }
/-- `small_v6` = `SMALL_V6`. src: scmd/model/scmd.py:1053 -/
def smallV6 : ArchConfig :=
  { name := "small_v6", vocabSize := 2560, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 1024, ly := 512, lp := 256,
    kMax := 128, nCore := 500, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    coreShown := true }
/-- `pilot_v6_dv` = `PILOT_V6_DV`. src: scmd/model/scmd.py:1086 -/
def pilotV6Dv : ArchConfig :=
  { name := "pilot_v6_dv", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, slotPack := true, dv := true, dynamicSize := 2048, dvBindLayer := 4 }
/-- `micro_v6_dv` = `MICRO_V6_DV`. src: scmd/model/scmd.py:1087 -/
def microV6Dv : ArchConfig :=
  { name := "micro_v6_dv", vocabSize := 2560, d := 256, h := 8, nEnc := 1, nDec := 5, lt := 1024, ly := 512,
    lp := 256, kMax := 128, slotPack := true, dv := true, dynamicSize := 2048, dvBindLayer := 2 }
/-- `small_v6_dv` = `SMALL_V6_DV`. src: scmd/model/scmd.py:1088 -/
def smallV6Dv : ArchConfig :=
  { name := "small_v6_dv", vocabSize := 2560, d := 48, h := 4, nEnc := 2, nDec := 2, lt := 1024, ly := 512,
    lp := 256, kMax := 128, slotPack := true, dv := true, dynamicSize := 2048, dvBindLayer := 1 }
/-- `micro_tree` = `MICRO_TREE`. src: scmd/model/scmd.py:1107 -/
def microTree : ArchConfig :=
  { name := "micro_tree", vocabSize := 2560, d := 256, h := 8, nEnc := 1, nDec := 5, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    tree := true, ln := 1024 }
/-- `pilot_tree` = `PILOT_TREE`. src: scmd/model/scmd.py:1108 -/
def pilotTree : ArchConfig :=
  { name := "pilot_tree", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    tree := true, ln := 1024 }
/-- `pilot_tree_pe` = `PILOT_TREE_PE`. src: scmd/model/scmd.py:1114 -/
def pilotTreePe : ArchConfig :=
  { name := "pilot_tree_pe", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    tree := true, ln := 1024, treePe := "preorder" }
/-- `pilot_tree_anc` = `PILOT_TREE_ANC`. src: scmd/model/scmd.py:1115 -/
def pilotTreeAnc : ArchConfig :=
  { name := "pilot_tree_anc", vocabSize := 2560, d := 512, h := 8, nEnc := 2, nDec := 9, lt := 1024, ly := 512,
    lp := 256, kMax := 128, indexPool := 1024, nRoles := 11, anchor := "late", slotPack := true, poolOwn := true,
    tree := true, ln := 1024, ancBias := true }

/-- `TIERS`, in registry order (43 keys). src: scmd/model/scmd.py:1117-1147 -/
def registry : List ArchConfig :=
  [pilot, main, micro, small, perm, microL5, microL14, microL20, pilotV5, pilotGnn, microGnn, pilotDual, microDual,
   microNull, pilotSig, microSig, pilotGnnsig, microGnnsig, smallGnn, permGnn, pilotV5e, pilotV5eLeancore,
   pilotV5eTop100, pilotV5eE4d7, pilotV5eE3d4, pilotV5eE6d5, pilotV5eFoundation, pilotV5eLeancoreShown,
   pilotV5eInitShown, pilotV5eDeep, microV5e, smallV5e, microV5eGate, pilotV6, microV6, smallV6, pilotV6Dv,
   microV6Dv, smallV6Dv, microTree, pilotTree, pilotTreePe, pilotTreeAnc]


theorem registry_length : registry.length = 43 := by decide

/-! ## The v6 tiers are `Scmd.Geometry`'s, and are what `Arch.forward` models -/

/-- A tier's geometry record (`Scmd.Geometry.Tier`). -/
def ArchConfig.toTier (c : ArchConfig) : Scmd.Geometry.Tier :=
  { name := c.name, d := c.d, h := c.h, nEnc := c.nEnc, nDec := c.nDec }

theorem pilotV6_geometry : pilotV6.toTier = Scmd.Geometry.pilotV6 ∧ pilotV6.vOut = Scmd.Geometry.vOut ∧
    pilotV6.lt = Scmd.Geometry.lt ∧ pilotV6.ly = Scmd.Geometry.ly ∧ pilotV6.lp = Scmd.Geometry.lp ∧
    pilotV6.kMax = Scmd.Geometry.kMax ∧ pilotV6.indexPool = Scmd.Geometry.indexPool ∧
    pilotV6.nRoles = Scmd.Geometry.nRoles ∧ pilotV6.nCore = Scmd.Geometry.nCore := by decide
theorem microV6_geometry : microV6.toTier = Scmd.Geometry.microV6 ∧ microV6.vOut = Scmd.Geometry.vOut := by decide
theorem smallV6_geometry : smallV6.toTier = Scmd.Geometry.smallV6 ∧ smallV6.vOut = Scmd.Geometry.vOut := by decide

/-- **The switches `Arch.forward` fixes**, each at the value it models: the set encoder with its final norm, no
signature bag / dual key / null channel / target pointers / pointer gate, no tree, no DV, no decoder dropout; late
anchoring of a 1024-handle pool, own-statement pooling, the shown 500-constant core, 11 roles, the v6 geometry.
`slot_pack` is free (`Attn.apply_congr_keys`), `causal` is `Arch.forward`'s parameter. -/
def ArchConfig.Modelled (c : ArchConfig) : Bool :=
  c.encoderKind == "set" && c.encFinalNorm && !c.sigBag && !c.dualKey && !c.nullChannel && !c.targetPointers &&
  !c.ptrGate && !c.tree && !c.dv && c.dropoutDec == 0 && c.anchor == "late" && c.poolOwn && c.coreShown &&
  c.indexPool == Scmd.Geometry.indexPool && c.nRoles == Scmd.Geometry.nRoles && c.nCore == Scmd.Geometry.nCore &&
  c.vocabSize == Scmd.Geometry.vTok && c.lt == Scmd.Geometry.lt && c.ly == Scmd.Geometry.ly &&
  c.lp == Scmd.Geometry.lp && c.kMax == Scmd.Geometry.kMax

theorem v6_modelled : pilotV6.Modelled = true ∧ microV6.Modelled = true ∧ smallV6.Modelled = true := by decide

/-- Exactly three registry tiers are modelled: the v6 ones. -/
theorem modelled_registry : (registry.filter ArchConfig.Modelled).map (·.name) = ["pilot_v6", "micro_v6", "small_v6"] := by
  decide

theorem pilotV6Dv_not_modelled : pilotV6Dv.Modelled = false ∧ pilotTree.Modelled = false := by decide

/-- Every gen-1 switch's value, stated (the older arms' switches all OFF). -/
theorem pilotV6_switches :
    pilotV6.encoderKind = "set" ∧ pilotV6.encFinalNorm = true ∧ pilotV6.r9Calibrate = true ∧
    pilotV6.sigBag = false ∧ pilotV6.dualKey = false ∧ pilotV6.nullChannel = false ∧
    pilotV6.targetPointers = false ∧ pilotV6.ptrGate = false ∧ pilotV6.tree = false ∧ pilotV6.dv = false ∧
    pilotV6.dropoutDec = 0 ∧ pilotV6.anchor = "late" ∧ pilotV6.slotPack = true ∧ pilotV6.poolOwn = true ∧
    pilotV6.coreShown = true ∧ pilotV6.causal = false ∧ pilotV6.initStd = 1 / 50 := by decide +kernel

/-- A6's switches (`_dv_tier`, `scmd.py:1081-1084`): no core rows, no handle pool, no anchoring, no roles, DV on. -/
theorem pilotV6Dv_switches : pilotV6Dv.dv = true ∧ pilotV6Dv.nCore = 0 ∧ pilotV6Dv.indexPool = 0 ∧
    pilotV6Dv.anchor = "none" ∧ pilotV6Dv.poolOwn = false ∧ pilotV6Dv.nRoles = 0 ∧ pilotV6Dv.dynamicSize = 2048 ∧
    pilotV6Dv.dvBindLayer = 4 := by decide

/-- A4's switches (`scmd.py:1106-1115`): the tree decoder on `pilot_v5e`, `ln = 1024`, the constructor and slot
counts unsupplied (D25). -/
theorem pilotTree_switches : pilotTree.tree = true ∧ pilotTree.ln = 1024 ∧ pilotTree.nCons = 0 ∧
    pilotTree.nSlots = 0 ∧ pilotTreePe.treePe = "preorder" ∧ pilotTreeAnc.ancBias = true := by decide

/-! ## `expected_params` -/

/-- @mirror scmd.model.scmd.TREE_MAX_DEPTH/TREE_MAX_CHILD/TREE_PATH_LEN/TREE_PATH_CODES/TREE_N_REL (`scmd.py:187-205`). -/
def treeMaxDepth : Nat := 64
def treeMaxChild : Nat := 80
def treePathLen : Nat := 16
def treePathCodes : Nat := 8
def treeNRel : Nat := 22

/-- `ScmdConfig.expected_params`; `none` where the count needs a formula from another module (the GNN refiner, the
signature bag, A6's `DvModule`). src: scmd/model/scmd.py:682-738 -/
def ArchConfig.expectedParams (c : ArchConfig) : Option Nat :=
  if c.encoderKind != "set" || c.sigBag || c.dv then none
  else
    let d := c.d
    let dd := d * d
    let emb := d * (c.vocabSize + c.nCore + max c.lt c.lp + c.ly + (if c.nRoles = 0 then 2 else c.nRoles))
    let enc := c.nEnc * (4 * d + 12 * dd)
    let dec := c.nDec * (6 * d + 16 * dd)
    let norms := (if c.encFinalNorm then 2 * d else 0) + 2 * d
    let keyD := if c.dualKey then 2 * d else d
    let extra := (if c.dualKey then d else 0) + (if c.indexPool ≠ 0 then d * (c.indexPool + 1) else 0) +
      (if c.anchor = "late" then d else 0) + (if c.ptrGate then d + 1 else 0) +
      (if c.tree then d * c.nCons +
        (if c.treePe = "struct" then d * (treeMaxDepth + treeMaxChild + c.nSlots + 1 + treePathLen * treePathCodes)
          else 0) + (if c.ancBias then c.nDec * c.h * treeNRel else 0) else 0)
    some (emb + enc + dec + norms + dd + 2 * (d * keyD) + 1 + extra)

/-- **The v6 tiers' counts**: pilot 47,744,513, micro 7,677,697, small 407,473 (`pilot40m-v6.toml`'s `[d]`). -/
theorem expectedParams_v6 : pilotV6.expectedParams = some 47744513 ∧ microV6.expectedParams = some 7677697 ∧
    smallV6.expectedParams = some 407473 := by decide

/-- The scalars `Arch.Params h dk nEnc nDec` holds, field by field (`E`, `IDX`, `Penc`, `Pdec`, `seg`, `U`, the
encoder layers, `encNorm`, the decoder layers, `decNorm`, `Win`, `Wq`, `Wk`, `β`). -/
def numScalars (h dk nEnc nDec : Nat) : Nat :=
  let d := h * dk
  Scmd.Geometry.vOut * d + (Scmd.Geometry.indexPool + 1) * d + Scmd.Geometry.lt * d + Scmd.Geometry.ly * d +
  Scmd.Geometry.nRoles * d + d +
  nEnc * (2 * d + 4 * (d * d) + 2 * d + 2 * (Scmd.Geometry.ffMult * d * d)) + 2 * d +
  nDec * (2 * d + 4 * (d * d) + 2 * d + 4 * (d * d) + 2 * d + 2 * (Scmd.Geometry.ffMult * d * d)) + 2 * d +
  3 * (d * d) + 1

/-- **`Arch.Params` is exactly the model the code counts**: its scalars are `expected_params` at every v6 tier. -/
theorem numScalars_eq :
    some (numScalars 8 64 2 9) = pilotV6.expectedParams ∧ some (numScalars 8 32 1 5) = microV6.expectedParams ∧
    some (numScalars 4 12 2 2) = smallV6.expectedParams := by decide

theorem tierParams_dims : Arch.tierDk Scmd.Geometry.pilotV6 = 64 ∧ Arch.tierDk Scmd.Geometry.microV6 = 32 ∧
    Arch.tierDk Scmd.Geometry.smallV6 = 12 := by decide

/-! ## The run tiers (`[run].tier` → `[run].model_tier`) -/

/-- A run config's tier, the model tier it builds, its arm. src: configs/*-v6*.toml (`[run]`, after `include`) -/
structure RunTier where
  name : String
  modelTier : String
  arm : String
  config : String
  deriving Repr, DecidableEq

/-- Every v6 run tier. `a1`, `a1b` and `curriculum` set no `model_tier` and inherit `pilot40m-v6.toml`'s; `ar40m-v6`
inherits `pilot40m-v6-none.toml`'s and builds it causal. src: configs/pilot40m-v6*.toml, ar40m-v6.toml, micro-v6*.toml -/
def runTiers : List RunTier :=
  [ ⟨"pilot40m-v6", "pilot_v6", "scmd", "configs/pilot40m-v6.toml"⟩,
    ⟨"pilot40m-v6-none", "pilot_v6", "scmd", "configs/pilot40m-v6-none.toml"⟩,
    ⟨"pilot40m-v6-a1", "pilot_v6", "scmd", "configs/pilot40m-v6-a1.toml"⟩,
    ⟨"pilot40m-v6-a1b", "pilot_v6", "scmd", "configs/pilot40m-v6-a1b.toml"⟩,
    ⟨"pilot40m-v6-curriculum", "pilot_v6", "scmd", "configs/pilot40m-v6-curriculum.toml"⟩,
    ⟨"pilot40m-v6-dv", "pilot_v6_dv", "scmd", "configs/pilot40m-v6-dv.toml"⟩,
    ⟨"ar40m-v6", "pilot_v6", "ar", "configs/ar40m-v6.toml"⟩,
    ⟨"micro-v6", "micro_v6", "scmd", "configs/micro-v6.toml"⟩,
    ⟨"micro-v6-dv", "micro_v6_dv", "scmd", "configs/micro-v6-dv.toml"⟩ ]

/-- The registry entry a model-tier name resolves to. -/
def lookup (name : String) : Option ArchConfig := registry.find? (·.name == name)

/-- **Every `pilot40m-v6*` run tier maps to `pilot_v6`**, bar the A6 arm (`pilot_v6_dv`); every run tier's model tier
is registered. -/
theorem pilot40m_v6_tiers :
    (runTiers.filter (fun r => r.name.startsWith "pilot40m-v6" && r.name != "pilot40m-v6-dv")).all
      (·.modelTier == "pilot_v6") = true ∧
    runTiers.all (fun r => (lookup r.modelTier).isSome) = true := by decide +kernel

/-! ## `tier_key` and its collisions -/

/-- `tier_key`'s tuple. src: scmd/eval/smoke.py:105-139 -/
structure TierKey where
  rows : Nat
  d : Nat
  nEnc : Nat
  nDec : Nat
  posEnc : Nat
  posDec : Nat
  gnn : Bool
  sig : Nat
  keyD : Nat
  gate : Bool
  treeMode : Option (String × Bool)
  dvMode : Bool
  deriving Repr, DecidableEq

/-- `tier_key(cfg)`: the tied table's rows, widths and depths, the two positional tables, the channel switches, the
tree and DV modes. It reads NEITHER `index_pool` (H) NOR `k_max`. src: scmd/eval/smoke.py:105-139 -/
def ArchConfig.tierKey (c : ArchConfig) : TierKey :=
  { rows := c.vocabSize + c.nCore, d := c.d, nEnc := c.nEnc, nDec := c.nDec, posEnc := max c.lt c.lp,
    posDec := c.ly, gnn := c.encoderKind != "set", sig := if c.sigBag then c.sigVocab else 0,
    keyD := if c.dualKey then 2 * c.d else c.d, gate := c.ptrGate,
    treeMode := if c.tree then some (c.treePe, c.ancBias) else none, dvMode := c.dv }

/-- **The H collision**: R9's reverted `H = 2048` pilot (`scmd.py:1029-1046`) has `pilot_v6`'s key — `tier_key`
cannot tell the two handle pools apart, though their `encoder.index` tables differ by 1,024 rows. Likewise `k_max`. -/
theorem tierKey_ignores_H : ({ pilotV6 with indexPool := 2048 } : ArchConfig).tierKey = pilotV6.tierKey ∧
    ({ pilotV6 with kMax := 64 } : ArchConfig).tierKey = pilotV6.tierKey := ⟨rfl, rfl⟩

/-- `UNDECIDABLE_FROM_WEIGHTS`'s pairs do collide (declared, never inferred). src: scmd/eval/smoke.py:98-102 -/
theorem undecidable_pairs : microDual.tierKey = microNull.tierKey ∧
    pilotV5eLeancore.tierKey = pilotV5eLeancoreShown.tierKey ∧ pilotV5e.tierKey = pilotV5eDeep.tierKey := by
  decide

/-- The v6 model tiers' keys are distinct from every other registry tier's. -/
theorem v6_keys_unique : ∀ c ∈ registry, c.tierKey = pilotV6.tierKey → c.name = "pilot_v6" := by decide

/-! ## The init / noise seed coupling -/

/-- The model's init seed (`run.py:2884-2887`: `init_seed = spec.seed` when `init_seed_from_run`, else `0`) and the
objective's generator seed (`run.py:3286`, `objective.py:523`: `torch.Generator("cpu").manual_seed(seed)`). -/
def initSeedOf (runSeed : Nat) (initSeedFromRun : Bool) : Nat := if initSeedFromRun then runSeed else 0
def noiseSeedOf (runSeed : Nat) : Nat := runSeed

/-- Two generators started from the same integer: the init's `N(0, init_std)` draw (`scmd.py:1295-1299`) and the
objective's `t`/mask uniforms read the SAME MT19937 stream from its start, with no domain separation. -/
def InitNoiseCoupled (runSeed : Nat) (initSeedFromRun : Bool) : Prop :=
  initSeedOf runSeed initSeedFromRun = noiseSeedOf runSeed

/-- Gen-1 runs (`init_seed_from_run = true`, `pilot40m-v6.toml`) are coupled at every seed. -/
theorem init_noise_seed_coupled (runSeed : Nat) : InitNoiseCoupled runSeed true := rfl

/-! ## The objective each run builds -/

/-- `run._objective_for`: A6's objective on a DV tier, the tree source's on a tree tier, A5's natural AR on the AR
arm, `MdlmObjective` otherwise. src: scmd/train/run.py:3262-3291 -/
def objectiveFor (c : ArchConfig) (arm : String) (cfg : Objective.ObjConfig) (sc : Objective.ArScoring) :
    Objective.ObjectiveKind :=
  if c.dv then .dv cfg.eosTerminator cfg.padW
  else if c.tree then .treeMdlm
  else if arm = "ar" then .ar sc
  else .mdlm cfg

end ScmdReal.Arch.Tiers

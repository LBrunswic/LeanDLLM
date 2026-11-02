import Core.Core
import Constitution
import Scmd.Geometry
import Scmd.Tok
import Scmd.Tok.Fit
import Scmd.Assembly

/-!
# View — the gen-1 encode view as a value, its contract with a tier, and the view-builder External

What this file formalises, and from where (`~/LeanDLLM-v6`, `47b70ba`):

* the view spec: `config/views/v6a-ml-cst2k-encode.toml`, read by `scmd/data/view/spec2.py:173-288`
  (`ViewSpec2.from_dict`; the validity clauses at `:176-205`). `v6aEncode` is that file as a value;
* the manifest the build writes (`scmd/data/view/cli2.py:58-69` → `ViewBuilder2.build`), at the
  fields the run side reads: `view.view_id`, `view.database_id`, `view.code_sha`, `tokenizer.*`,
  `n_examples`, `n_universe`, the spec's `[geometry]`. `view_id = sha256(canonical{format,
  database_id, tokenizer_id, spec, code_sha})` (`spec2.py:350-355`) — the hash is a parameter
  (`ViewIdDerives`);
* the run-side contract between a view and a model tier: `scmd/train/v5e.py:155-172`
  (`check_view_id`) and `:208-296` (`contract`);
* the link to the constitution: `Spec.toConstitution` gives `SCMDB.Constitution.ViewSpec`, and
  `viewTok` reads a model id as a constitution `Tok`; `pointer_named_iff_presented` says the proof
  decoder (`Scmd.Tok.named`) writes a pointer exactly when `V01`'s `presented` admits it;
* the view-builder as an External: `Core.Surface` (Input: the `build` argv and the spec it names;
  Obs: the manifest), `Core.Actuator` (channel `exec`, admitting a spec `from_dict` accepts), a
  `Core.Model` predicting the manifest the pinned spec implies, and the `Core.Link` as a `Prop`
  (`BuildLink`), never an axiom. The manifest's parser is `Scmd/View/Observable.lean`;
* the rest of what the builder writes into the same `manifest.json` and the assembler checks before it
  assembles: the shard header (`ShardHeader`, `Manifest.header`, the `files` table, `decodedFiles_pinned`),
  the companion markers, and the Article 7 tally (`stats.refusals`, `v6aEncode_identity`);
* the row level, as data where the code is clear: the fifteen-kind refusal order (`Refusal`,
  `firstRefusal`, `classifyRows`, build2.py:683-780) checked against the observed tally's keys
  (`v6aEncodeRefusalTally`; the per-row facts stay the build's, `RefusalTallyClaim`), the print fallback
  (`ownView`), the slot layout `[handle] + view + [marker, handle, view]` per companion (`slotStream`,
  shared with the assembler; `SlotLayoutClaim`), and the inert `[dv]` table (`DvTable`);
* the tokenizer hand-off card → manifest → launch (`TokHandoff`, `tokHandoffOk`, `pinned_tokHandoff`);
* the post-build step (`cli2 splits|cores|audit|probes`) is its own External, `Scmd.View.PostBuild`: the
  trainable count, the held-out count, the split names and the core list below are the MODEL's
  predictions of the files that step writes (`PostBuild.pinnedSplits_counts`), corroborated by a
  read-back (`PostBuild.log20261024`), not trusted transcriptions.

No Mathlib and no `import Lean`.
-/

namespace Scmd.View
open Scmd.Geometry

/-! ## The spec -/

/-- `[tokenizer] stage`. src: scmd/data/view/spec2.py:190-192 -/
inductive Stage
  | symbols | encode
  deriving Repr, DecidableEq

/-- `[filters] skip`: the uncertified skip list, a file named by path and pinned by its sha256, with an
optional provenance note (folded into the view id with the rest of the spec). src: scmd/data/view/spec2.py:252-261 -/
structure SkipList where
  path : String
  sha256 : String
  note : Option String
  deriving Repr, DecidableEq

/-- `[dv]`: A6's dynamic vocabulary table, read by the A6 SOURCE, not by the build (it is folded into the view
id with the rest of the spec, and inert for every other arm): `capacity` (`|D|`, R7: a power of two), `stubs`
(R13, default true), `couple_decl_uses` (R14, default true). No other key is accepted.
src: scmd/data/view/spec2.py:47-48, 139-140, 280-289 -/
structure DvTable where
  capacity : Nat
  stubs : Bool := true
  coupleDeclUses : Bool := true
  deriving Repr, DecidableEq

/-- `capacity` is a positive power of two (`cap <= 0 or cap & (cap - 1)` is refused). src: scmd/data/view/spec2.py:285-287 -/
def isPow2 (n : Nat) : Bool := 0 < n && n &&& (n - 1) == 0

/-- `[dv]`'s clause: absent, or a power-of-two capacity. -/
def DvTable.valid : Option DvTable → Bool
  | none => true
  | some t => isPow2 t.capacity

/-- The view spec at the keys gen-1 reads. src: scmd/data/view/spec2.py:173-299 (`ViewSpec2.from_dict`)

`tokenizerArtifact` is `none` when `[tokenizer] artifact` is absent (the committed default directory is
then read, `scmd/train/v5e.py:176-189`); `some ""` and an absolute path are refused by `Spec.valid`. -/
structure Spec where
  name : String
  databaseId : String
  needs : List String
  tokenizerKey : String
  tokenizerArtifact : Option String
  stage : Stage
  lt : Nat
  ly : Nat
  lp : Nat
  kMax : Nat
  kBuckets : List Nat
  indexPool : Nat
  refuse : Bool
  proofEos : Bool
  families : List String
  /-- `[term] strip_mdata` (default false). -/
  termStripMdata : Bool
  /-- `[term] drop_autoparam` (default false). -/
  termDropAutoparam : Bool
  /-- `[term] budget` (default 50,000). -/
  termBudget : Nat
  /-- `[companions] equations`: a definition's defining equations are its companions (default true). -/
  companionsEquations : Bool
  /-- `[companions] ctors_max`: at most this many constructors of an inductive (default 8). -/
  companionsCtorsMax : Nat
  cutoffPolicy : String
  cutoffBudget : Nat
  draw : String
  /-- `[distractors] report`: draws built and reported beside `draw`, never trained on. -/
  drawReport : List String
  dedup : String
  statuses : List String
  /-- `[filters] modules`; `none` when the key is absent (every module kept). -/
  modules : Option (List String)
  excludePrivate : Bool
  excludeUnjudged : Bool
  /-- `[filters] skip`, the uncertified skip list. -/
  skip : Option SkipList
  binderLinks : Bool
  splitsScheme : String
  splitsSeed : Nat
  /-- `[splits]` slice sizes (`init`, `ns_euler`, `p2m`, `std`; `mathlib` is the carried population). -/
  splitsSizes : List (String × Nat)
  /-- `[splits] carry` / `carry_key`: the fixture the `mathlib` slice is carried over from. -/
  splitsCarry : String
  splitsCarryKey : String
  arms : List String
  /-- `[dv]`, A6's table; `none` for every view that is not A6's (the gen-1 encode view has none: its
  manifest's `view.spec` carries no `dv` key). -/
  dv : Option DvTable := none
  deriving Repr, DecidableEq

/-- @mirror config/views/v6a-ml-cst2k-encode.toml `[filters] skip.sha256` — the uncertified skip list
(`UNCERTIFIED.jsonl` of the v6.beta release, 20,291 text rows of 427 unjudged modules). -/
def uncertifiedSkipSha : String := "3cd665abe6844d9399226cc165d124099efa25a24835160d5ab4e2c2926586b2"

/-- The skip list's provenance note, as the spec carries it (folded into the view id). -/
def uncertifiedSkipNote : String :=
  "v6.beta README 2026-10-19: gate 5 phase A on ws-rtx5080-third finished 2026-10-19T00:34Z with 6,741 rows in 427 modules unjudged (module_failed); phase A on those modules still running; the 20,291 text rows of those modules are skipped (maintainer option A, 2026-10-18)"

/-- `config/views/v6a-ml-cst2k-encode.toml`, the v6 TRAINING view of corpus v6a with the fitted
cst2k_v6, at every key `ViewSpec2.from_dict` reads for it (the manifest's `view.spec` echoes the same
table: `/data/scmd/shards/corpus_v6_ml_view/manifest.json`). src: config/views/v6a-ml-cst2k-encode.toml -/
def v6aEncode : Spec where
  name := "v6a-ml-cst2k-encode"
  databaseId := "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"
  needs := ["premise_rule_v3", "relations", "text_layer", "row_check_kernel", "eqns", "structures",
            "binder_links"]
  tokenizerKey := "cst2k"
  tokenizerArtifact := some "scmd/tok/artifacts/cst2k_v6"
  stage := .encode
  lt := 1024
  ly := 512
  lp := 256
  kMax := 128
  kBuckets := [16, 32, 64, 128]
  indexPool := 1024
  refuse := true
  proofEos := true
  families := ["print", "term"]
  termStripMdata := false
  termDropAutoparam := false
  termBudget := 50000
  companionsEquations := true
  companionsCtorsMax := 8
  cutoffPolicy := "sym_total"
  cutoffBudget := 64
  draw := "F"
  drawReport := ["H_match", "U"]
  dedup := "alpha"
  statuses := ["ok"]
  modules := some ["Mathlib.**", "P2M.Sol.**", "Definitions.**", "NavierStokes", "NavierStokes.**",
              "Euler", "Euler.**", "Init.**", "Std.**"]
  excludePrivate := true
  excludeUnjudged := true
  skip := some { path := "/data/scmd-bench/releases/v6.beta-59a84fd0825ec6e1/UNCERTIFIED.jsonl",
                 sha256 := uncertifiedSkipSha
                 note := some uncertifiedSkipNote }
  binderLinks := true
  splitsScheme := "slices"
  splitsSeed := 20261019
  splitsSizes := [("init", 1000), ("ns_euler", 250), ("p2m", 500), ("std", 1000)]
  splitsCarry := "tests/fixtures/eval_populations_v5e.json"
  splitsCarryKey := "test1000"
  arms := ["none"]

/-! ## Hex digests -/

/-- A lowercase hex digit's value. -/
def hexVal (c : Char) : Option Nat :=
  if '0' ≤ c ∧ c ≤ '9' then some (c.toNat - 48)
  else if 'a' ≤ c ∧ c ≤ 'f' then some (c.toNat - 87)
  else none

/-- Pairs of hex digits to bytes. -/
def hexBytes : List Char → Option (List Nat)
  | [] => some []
  | [_] => none
  | a :: b :: t =>
    match hexVal a, hexVal b, hexBytes t with
    | some x, some y, some r => some ((16 * x + y) :: r)
    | _, _, _ => none

/-- A 64-hex digest string as the constitution's `Digest` (32 bytes). -/
def hexDigest (s : String) : Option SCMDB.Constitution.Digest :=
  if s.length = 64 then (hexBytes s.toList).map (fun bs => ⟨bs⟩) else none

/-- `[view] database_id must be a 64-hex scmdb database_id`. src: scmd/data/view/spec2.py:177-179 -/
def isHex64 (s : String) : Bool := (hexDigest s).isSome

/-- The largest of a list (0 when empty). -/
def maxOf (xs : List Nat) : Nat := xs.foldl max 0

/-- `[tokenizer] artifact`'s clause: absent, or a non-empty repo-relative directory under key `cst2k`.
src: scmd/data/view/spec2.py:286-291 (`if not art or Path(art).is_absolute()`, then `key != "cst2k" and art`) -/
def artifactOk (key : String) : Option String → Bool
  | none => true
  | some a => !a.toList.isEmpty && a.toList.head? != some '/' && key == "cst2k"

/-- Every `.`-separated component of a character list is non-empty (structural, so `decide` reduces it). -/
def componentsNonEmpty : List Char → Bool
  | [] => false
  | '.' :: _ => false
  | _ :: t => go t
where
  go : List Char → Bool
    | [] => true
    | '.' :: t => componentsNonEmpty t
    | _ :: t => go t

/-- `scmd-bench`'s `check_glob`: `**`, `A.B` or `A.B.**`, no empty component and no other `*`.
src: scmd/data/view/spec2.py:302-308 -/
def checkGlob (g : String) : Bool :=
  let cs := g.toList
  cs == ['*', '*'] ||
    (let body := if (cs.reverse.take 3) == ['*', '*', '.'] then cs.take (cs.length - 3) else cs
     !body.contains '*' && componentsNonEmpty body)

/-- What `ViewSpec2.from_dict` refuses, at the keys modelled:
* a database id that is not 64 hex (`:176-179`);
* a stage other than `symbols`/`encode` (by construction of `Stage`);
* a largest K bucket that is not `k_max`, or an index pool below `k_max` (`:192-197`);
* target families not inside `{print, term}` or without `term` (`:198-201`);
* a cutoff policy other than `sym_total`, `p5`, `sym_deep` (`:203-206`);
* a dedup other than `alpha`/`none` (`:226-228`);
* an explicitly empty module list, or a bad module pattern (`:232-239`);
* a skip list whose sha256 is not 64 hex (`:240-251`);
* `binder_links` without `binder_links` in `[database] needs` (`:258-261`);
* an artifact that is empty, absolute, or named under a non-cst2k key (`:286-291`);
* a `[dv]` capacity that is not a positive power of two (`:280-289`; an unknown `[dv]` key is refused by
  construction of `DvTable`).
src: scmd/data/view/spec2.py:173-299 -/
def Spec.valid (s : Spec) : Bool :=
  isHex64 s.databaseId && maxOf s.kBuckets == s.kMax && decide (s.kMax ≤ s.indexPool) &&
    s.families.all (fun f => f == "print" || f == "term") && s.families.contains "term" &&
    (s.cutoffPolicy == "sym_total" || s.cutoffPolicy == "p5" || s.cutoffPolicy == "sym_deep") &&
    (s.dedup == "alpha" || s.dedup == "none") &&
    (match s.modules with | none => true | some ms => !ms.isEmpty && ms.all checkGlob) &&
    (match s.skip with | none => true | some k => isHex64 k.sha256) &&
    (!s.binderLinks || s.needs.contains "binder_links") &&
    artifactOk s.tokenizerKey s.tokenizerArtifact && DvTable.valid s.dv

theorem v6aEncode_valid : v6aEncode.valid = true := by decide +kernel

/-- An empty artifact is refused, whatever the rest of the spec. -/
theorem valid_refuses_empty_artifact (s : Spec) (h : s.tokenizerArtifact = some "") : s.valid = false := by
  simp only [Spec.valid, h, artifactOk]
  have : ("".toList.isEmpty) = true := by decide +kernel
  simp only [this, Bool.not_true, Bool.false_and, Bool.and_false]

/-- An absolute artifact is refused. -/
theorem valid_refuses_absolute_artifact (s : Spec) (a : String) (h : s.tokenizerArtifact = some a)
    (ha : a.toList.head? = some '/') : s.valid = false := by
  simp only [Spec.valid, h, artifactOk, ha, bne_self_eq_false, Bool.false_and, Bool.and_false]

/-- A glob check on two of the spec's patterns, and two refusals. -/
example : checkGlob "Mathlib.**" = true ∧ checkGlob "NavierStokes" = true ∧ checkGlob "**" = true ∧
    checkGlob "Mathlib.*" = false ∧ checkGlob "A..B" = false := by decide +kernel

/-- The view's geometry is the gen-1 geometry `Scmd.Geometry` states. -/
theorem v6aEncode_geometry :
    v6aEncode.lt = Geometry.lt ∧ v6aEncode.ly = Geometry.ly ∧ v6aEncode.lp = Geometry.lp ∧
    v6aEncode.kMax = Geometry.kMax ∧ v6aEncode.kBuckets = Geometry.kBuckets ∧
    v6aEncode.indexPool = Geometry.indexPool := by decide +kernel

/-! ## The manifest — what the build writes and the run side reads -/

/-- The manifest at the fields the run side reads. src: scmd/train/v5e.py:161,217-296;
`<view>/manifest.json` keys `format`, `stage`, `view.{name,view_id,database_id,code_sha}`,
`tokenizer.{name,tokenizer_id,vocab_size,self_id}`, `n_examples`, `n_universe`,
`view.spec.geometry`.

The view builder writes the WHOLE file (`ViewBuilder2.finish`, scmd/data/view/build2.py:930-1002), so the
keys the assembler checks before it reads a byte are the builder's observable too, and are read here:
`hole_id`, the `files` table (every array's sha256, which `Shard2(verify=True)` checks, shard2.py:266-277),
`companions.marker_ids` (the companion markers `Scmd.Assembly.eqnMarker`/`ctorMarker` mirror) and the
Article 7 tally `stats.{n_rows, refusals}` (build2.py:96-128, `Stats2`). They carry defaults so that a value
built at the original keys still elaborates; a parsed manifest always sets them. -/
structure Manifest where
  format : String
  stage : String
  name : String
  viewId : String
  databaseId : String
  codeSha : String
  tokenizerName : String
  tokenizerId : String
  vocabSize : Nat
  selfId : Nat
  nExamples : Nat
  nUniverse : Nat
  lt : Nat
  ly : Nat
  lp : Nat
  kMax : Nat
  kBuckets : List Nat
  indexPool : Nat
  refuse : Bool
  proofEos : Bool
  /-- `hole_id` (`shard2.HOLE_ID`). -/
  holeId : Int := -1
  /-- `files`: every shard file's sha256, in key order. -/
  files : List (String × String) := []
  /-- `companions.marker_ids`: the ids that open a companion segment, by marker. -/
  markerIds : List (String × List Nat) := []
  /-- `stats.n_rows`: database rows read (Article 7's left side). -/
  nRows : Nat := 0
  /-- `stats.refusals`: rows cut, by reason key, in key order. -/
  refusals : List (String × Nat) := []
  deriving Repr, DecidableEq

/-- @mirror scmd.data.view.spec2.FORMAT -/
def format : String := "scmd-view/2"

/-- @mirror configs/pilot40m-v6.toml `data.view_id` — the built encode view's id. -/
def v6aEncodeViewId : String := "9ba56a785b214a99e39625bfe0c4b2f666e45ddd79271c0584aa8105b397fb89"
/-- The view code's sha the build recorded (`view.code_sha`, folded into the view id). -/
def v6aEncodeCodeSha : String := "422073515e81491951f1d0758f02940dbaca8a3e067a343274514817f9d66b4d"
/-- `n_examples`: rows shipped (`manifest.json`; `configs/pilot40m-v6.toml:19`). -/
def v6aEncodeNExamples : Nat := 556042
/-- `n_universe`: showable slot constants (`manifest.json`). -/
def v6aEncodeNUniverse : Nat := 526399
/-- Rows the five slices hold out (`configs/pilot40m-v6.toml:19,55`); the post-build model's prediction of
`splits.json`'s `Σ stats.test_rows` (`Scmd.View.PostBuild.pinnedSplits_counts`). -/
def v6aEncodeHeldOut : Nat := 3823
/-- @mirror configs/pilot40m-v6.toml `data.n_examples` — the trainable count `identity` checks; the
post-build model's prediction of `splits.json`'s `stats.train_rows` (`Scmd.View.PostBuild.splits_real`). -/
def nTrainable : Nat := 552219

theorem trainable_eq : v6aEncodeNExamples - v6aEncodeHeldOut = nTrainable := by decide

/-- `ceil(552,219 / 64) = 8,629` optimiser steps per epoch (8 micro-batches of 8),
`configs/pilot40m-v6.toml:20`. -/
theorem steps_per_epoch : (nTrainable + 63) / 64 = 8629 := by decide

/-- @mirror the pinned shard's directory on node1 (`corpus_v6_ml_view` → the encode view's build directory). -/
def pinnedShardDir : String := "/data/scmd/shards/corpus_v6_ml_view"

/-- The pinned build's `files` table, `[m]` node1 (`/data/scmd/shards/corpus_v6_ml_view/manifest.json`). -/
def v6aEncodeFiles : List (String × String) := [
   ("consts.jsonl", "6b65cdcb8cea6fcaf9e46e0723288367a3c4130c62ee6ef16ab229b043bf0c08"),
   ("examples/alpha.b16", "5ac662837ada21d9fbaffc519bea095487fbc54db878b0afb014c64848614f22"),
   ("examples/const.i64", "ca5bcfe241eb894752810ff96eee66a2d7807e3ec0b9f581f1eea41d698bec29"),
   ("examples/d1.i32", "9fcaa40a3dfaefb902750ad1cf849213f0df8fd7b28f883fd87df1913b9502f0"),
   ("examples/d1.off", "7a897611c76da78054d6a72850a64192159f5b40fa6a71b57c8c687bc36037f0"),
   ("examples/family.u8", "8fd67f764552f9cefb688e55dc9423baf6bd1d119e62aae36fab6e8994ebcdb7"),
   ("examples/module.i32", "081e653242a68ab3d1a0c9bf981a1680789ca704f9dad69facbf958c04ba2902"),
   ("examples/proof.i32", "b881fa79e03ee672fa4b954dba9fcaa3a662de51c20990ba2ce405f9b47897c9"),
   ("examples/proof.off", "91fc59b722a1ee908746db46069b2446907f7b7579123a8af57ac4c33fc2fa31"),
   ("examples/proof_holes.i32", "57ffa748c346bd1ca37b399749920a77eaf312d96253f46a1819b5488d8ccf1d"),
   ("examples/proof_holes.off", "0043e422af8f91a03c677c60ff7c4415914233c735958af8f8af47db6595eade"),
   ("examples/proof_links.i32", "f8b9fd167109b1d66a4458429cb1bff0aa3b3110bff4eb9460ffaa03300e53cd"),
   ("examples/proof_links.off", "614b03abee693b4597910530d40b4a490c7af0367b8067e8d12d74922896aae9"),
   ("examples/row.i64", "6e05bd23b6022ab1fef0d7a55087c793c7ec9021d6c40c5ad4a1bb9b6f29785c"),
   ("examples/spans.i32", "c13ed6ea86cc048a98e356695e983b518fbc7dfbb323b465ad2861e5e5a5f924"),
   ("examples/spans.off", "9a7a9cbfe7b80294c9a24e700cd9d1113ab040ccdd2ce47f90a56aee7083d359"),
   ("examples/stmt_links.i32", "14c8db5abb916a2ed1a50729213f22d8e161f9d78a27d34ccf8a69d36b41ebe1"),
   ("examples/stmt_links.off", "b72f34af2b11479cc67b6ac42418e3f43997f6b6f4051453319c9b854ac6059e"),
   ("examples/target.i32", "cbd905eb8704760c87497c7b2cc7a5354b6e8f1736456a1c171bb9bddd43d9a6"),
   ("examples/target.off", "274ec25f0afa29fc799a6d9f8248778a96d5c4da538855a3c9a441b073eb57b0"),
   ("examples/target_holes.i32", "2e294620b4f921371e27a3095f6861c38a322828d89cc48a5dc46403dc0156ae"),
   ("examples/target_holes.off", "9df9d353b714a100e109d0de2edfbfeca3a446c7a53172d61b6f38497e890e15"),
   ("examples/trefs.i32", "1b49d78a43f9035888b957dccb1e4b8b99c5b3355ec4917eb8a731ab5efa1ecf"),
   ("examples/trefs.off", "14693695182752b5499ce48058d7fd275cc121ccb3b1257b4ec50d8560067081"),
   ("examples/w.i32", "3da22bd1ccf24efc5adcd32c4a9a2caf489d0a9e48e6c349686ff21e00b196f0"),
   ("examples/w.off", "4c060735ff74ef28cd2fd99e6bbe5a2dab54add2564cb08c3c34943c80063aa3"),
   ("modules.txt", "b12f06c87754698b842f9e656dee3ed1d7b8abf00db558e507b757369539c6d3"),
   ("universe/comp.u8", "41863ddc4e61461389e4b72caf9b76b75cb9918ba332df49976ec37e01cb67d2"),
   ("universe/d1.i32", "a467ed856b30a5939777f3d84f58a4af96845e0eabc7d70cb7de49932de0186b"),
   ("universe/d1.off", "c415ec1280deb0949f8785cb2fac446f8bf2e3e3f7ad8371e17db02c81c524d5"),
   ("universe/family.u8", "c05bedc3872e929fdb9c42e9da6bc4dc1db67d2d15dcf5f64d434930c7de10b8"),
   ("universe/ids.i64", "f1981aecd73c8c493ec6950cc4dd916899c37ba766159701c7b19a119220793f"),
   ("universe/ncomp.i32", "c1f80845162e60c7125bac263ba1fb8216f2ba6731b7d1dc40a8d1be2402c509"),
   ("universe/role.u8", "b26b7224c4f9473917723a93bd9d7e12c3779dadb590f2ea6971cdcc630988bd"),
   ("universe/segs.i32", "a29b86878df0489afdf36fbfe73bb19e51ff92998f5fe62541080f92de0f0153"),
   ("universe/segs.off", "3c8ab70a09c95fc29d7eaaafce3e0807813dc11e002b4f26e4b88eb4a6ab1860"),
   ("universe/trefs.i32", "3a9944a782f0b30e0a3ca15ba169123e32a5e37e28d00c759e2e4ba8fc16e0f2"),
   ("universe/trefs.off", "e59bf5fb3462874b70383fb17c2a29a38d08717708606f3786690c790250d605"),
   ("universe/view.i32", "1707468db874ca255c1684f50c96f38381d2de3b349eb99ab72c54cb920d4917"),
   ("universe/view.off", "7a50e862a336511d3aeddabacc80b9d687ef4b720b2e8b0caab539ddbbf521fb"),
   ("universe/view_holes.i32", "ddb76ece34cbd5e63ce7fe19641c498ad9a7385d7637604bcc68dff47bafad87"),
   ("universe/view_holes.off", "58bbb6e42126a23e9b5dcfb5a2f1aa938af3623420933583ac0b2ca01d003b09")]

/-- @mirror manifest `companions.marker_ids` — `%ctor` and `%eqn`, one cst2k_v6 id each. -/
def v6aEncodeMarkerIds : List (String × List Nat) := [("%ctor", [2232]), ("%eqn", [2231])]

/-- `stats.n_rows`, `[m]` node1: every database row the build read. -/
def v6aEncodeNRows : Nat := 981826

/-! ## The row refusal order — `scmd/data/view/build2.py:1-30, 683-780` -/

/-- Why a database row is not an example: the first refusal that applies, in this order (`example`,
build2.py:683-780). Fifteen kinds; `filter`, `status` and `tokenizer` carry the key's tail. -/
inductive Refusal
  /-- `filter:family:<root>`, `filter:private`, `filter:uncertified`, `filter:unjudged`: kept out by `[filters]`
  before any text is read (`row.filtered`, :689-692). The tail is everything after `filter:`. -/
  | filter (tail : String)
  /-- `status:<s>`: a status the spec does not serve, or no proof (:693-695). -/
  | status (s : String)
  | noStatement
  | writtenOutNotation
  /-- only with a `local_links` sidecar (:701-703). -/
  | auxUsedBeforeDecl
  | spelledOutsideReference
  | wOverKMax
  /-- term family only (:727-729). -/
  | targetTermTooLarge
  /-- term family only (:730-732). -/
  | targetHeaderUnaligned
  /-- `tokenizer:<reason>`: cst2k's `SymbolRefusal`/`EncodeRefusal` reason (:750-752). -/
  | tokenizer (reason : String)
  /-- `tokenizer:holes_differ_from_spans` (:755-758). -/
  | holesDifferFromSpans
  /-- `[filters] dedup = "alpha"` (:759-769). -/
  | duplicate
  | goldUnencodable
  /-- `[geometry] refuse` only (:774-776). -/
  | targetOverLt
  /-- `[geometry] refuse` only; with `proof_eos` the `<eos>` counts (:777-779). -/
  | proofOverLy
  deriving Repr, DecidableEq

/-- The refusal's key in `stats.refusals`. -/
def Refusal.key : Refusal → String
  | .filter t => "filter:" ++ t
  | .status s => "status:" ++ s
  | .noStatement => "no_statement"
  | .writtenOutNotation => "written_out_notation"
  | .auxUsedBeforeDecl => "aux_used_before_decl"
  | .spelledOutsideReference => "spelled_outside_reference"
  | .wOverKMax => "w_over_k_max"
  | .targetTermTooLarge => "target_term_too_large"
  | .targetHeaderUnaligned => "target_header_unaligned"
  | .tokenizer r => "tokenizer:" ++ r
  | .holesDifferFromSpans => "tokenizer:holes_differ_from_spans"
  | .duplicate => "duplicate"
  | .goldUnencodable => "gold_unencodable"
  | .targetOverLt => "target_over_lt"
  | .proofOverLy => "proof_over_ly"

/-- What the build has decided about one row by the time each check runs. The tokenizer's verdict, the
dedup key, the NC-11 spelling check and the encodability of each gold view are the build's own (computed
from the release and the tokenizer, never here); the order they are consulted in is the model.
src: scmd/data/view/build2.py:683-780 (`ViewBuilder2.example`) -/
structure RowFacts where
  /-- `row.filtered`, after its `filter:` prefix (`family:<root>`, `private`, `uncertified`, `unjudged`) -/
  filtered : Option String
  status : String
  hasProof : Bool
  hasStatement : Bool
  writtenOut : Bool
  /-- the sidecar's `_aux_used_before_decl` (false without a sidecar) -/
  auxUsedBeforeDecl : Bool
  /-- `row.family`: `"print"` or `"term"` -/
  family : String
  /-- NC-11 spellings: in the proof, and in a print target -/
  spelledInProof : Bool
  spelledInPrintTarget : Bool
  /-- `|cut constants − {c}|` -/
  nW : Nat
  termTooLarge : Bool
  headerMismatch : Bool
  /-- a tokenizer refusal of the target or the proof stream, by reason -/
  tokRefusal : Option String
  holesDiffer : Bool
  /-- the alpha dedup key (blake2b of the statement digest and the encoded proof), as a number -/
  dedupKey : Nat
  goldUnencodable : Bool
  targetLen : Nat
  proofLen : Nat

/-- The family the target is served in: the row's own when the spec serves prints, else `term`. -/
def rowFamily (sp : Spec) (f : RowFacts) : String :=
  if sp.families.contains "print" then f.family else "term"

/-- **The first refusal that applies** to a row, given the dedup keys seen so far, in build2's order.
`none` means the row is emitted. src: scmd/data/view/build2.py:683-780 -/
def firstRefusal (sp : Spec) (seen : List Nat) (f : RowFacts) : Option Refusal :=
  let fam := rowFamily sp f
  if let some t := f.filtered then some (.filter t)
  else if !sp.statuses.contains f.status || !f.hasProof then some (.status f.status)
  else if !f.hasStatement then some .noStatement
  else if f.writtenOut then some .writtenOutNotation
  else if f.auxUsedBeforeDecl then some .auxUsedBeforeDecl
  else if f.spelledInProof || (fam == "print" && f.spelledInPrintTarget) then some .spelledOutsideReference
  else if sp.kMax < f.nW then some .wOverKMax
  else if fam == "term" && f.termTooLarge then some .targetTermTooLarge
  else if fam == "term" && f.headerMismatch then some .targetHeaderUnaligned
  else if let some r := f.tokRefusal then some (.tokenizer r)
  else if f.holesDiffer then some .holesDifferFromSpans
  else if sp.dedup == "alpha" && seen.contains f.dedupKey then some .duplicate
  else if f.goldUnencodable then some .goldUnencodable
  else if sp.refuse && sp.lt < f.targetLen then some .targetOverLt
  else if sp.refuse && sp.ly < f.proofLen + (if sp.proofEos then 1 else 0) then some .proofOverLy
  else none

/-- Every row, in database order: its refusal or `none` (emitted). A dedup key enters the seen set only when
the row got past the dedup check (`self._seen_keys.add(key)` runs before `gold_unencodable`, :767-769).
src: scmd/data/view/build2.py:862-895 (the row pass) -/
def classifyRows (sp : Spec) : List Nat → List RowFacts → List (Option Refusal)
  | _, [] => []
  | seen, f :: fs =>
    let r := firstRefusal sp seen f
    let reachedDedup : Bool := match r with
      | none | some .goldUnencodable | some .targetOverLt | some .proofOverLy => true
      | _ => false
    let seen' := if sp.dedup == "alpha" && reachedDedup then f.dedupKey :: seen else seen
    r :: classifyRows sp seen' fs

/-- A list of options splits into its `none`s and its `some`s. -/
theorem options_split {α : Type} (cs : List (Option α)) :
    cs.length = (cs.filter Option.isNone).length + (cs.filter Option.isSome).length := by
  induction cs with
  | nil => rfl
  | cons c cs ih => cases c <;> simp [ih] <;> omega

/-- One classification per row. -/
theorem classifyRows_length (sp : Spec) (seen : List Nat) (rows : List RowFacts) :
    (classifyRows sp seen rows).length = rows.length := by
  induction rows generalizing seen with
  | nil => rfl
  | cons f fs ih => simp only [classifyRows, List.length_cons, ih]

/-- Article 7's identity, by construction: every row read is emitted or refused exactly once.
src: scmd/data/view/build2.py:118-122 (`Stats2.identity`) -/
theorem classifyRows_identity (sp : Spec) (seen : List Nat) (rows : List RowFacts) :
    rows.length = ((classifyRows sp seen rows).filter Option.isNone).length +
      ((classifyRows sp seen rows).filter Option.isSome).length := by
  rw [← classifyRows_length sp seen rows]
  exact options_split _

/-- The pinned build's `stats.refusals`, `[m]` node1 (`/data/scmd/shards/corpus_v6_ml_view/manifest.json`), as
modelled refusals, in key order. Twelve of the fifteen kinds occur; `no_statement`, `written_out_notation`,
`aux_used_before_decl` and `tokenizer:holes_differ_from_spans` do not. -/
def v6aEncodeRefusalTally : List (Refusal × Nat) := [
  (.duplicate, 48225),
  (.filter "family:Theorems", 29512),
  (.filter "private", 155341),
  (.filter "uncertified", 14601),
  (.filter "unjudged", 17),
  (.goldUnencodable, 273),
  (.proofOverLy, 20627),
  (.spelledOutsideReference, 483),
  (.status "elab_failed", 529),
  (.status "not_written", 95279),
  (.status "refused", 3315),
  (.targetHeaderUnaligned, 36),
  (.targetOverLt, 38489),
  (.targetTermTooLarge, 2),
  (.tokenizer "literal_unsupported", 214),
  (.tokenizer "local_overflow", 4310),
  (.tokenizer "noncanonical_local", 2462),
  (.tokenizer "span_misaligned", 14),
  (.tokenizer "undeclared_word", 8604),
  (.tokenizer "unresolved_identifier", 2300),
  (.tokenizer "unseen_local", 3),
  (.wOverKMax, 1148)]

/-- The tally as the manifest spells it. -/
def v6aEncodeRefusals : List (String × Nat) := v6aEncodeRefusalTally.map (fun (r, n) => (r.key, n))

/-- **Article 7 holds of the pinned tally**: 981,826 rows read = 556,042 emitted + 425,784 refused. -/
theorem v6aEncode_identity :
    v6aEncodeNRows = v6aEncodeNExamples + (v6aEncodeRefusals.map Prod.snd).sum := by decide

/-- Tally the classification of a row list into `stats.refusals`' counts, for one key. -/
def tallyOf (cs : List (Option Refusal)) (r : Refusal) : Nat := (cs.filter (· == some r)).length

/-- **Open**: the pinned build's rows, classified in order by `firstRefusal` from the empty seen set, give the
observed tally: `facts` are the 981,826 rows' `RowFacts` (the build's own per-row decisions, which nothing here
re-derives), and the emitted count is `n_examples`. -/
def RefusalTallyClaim (facts : List RowFacts) : Prop :=
  facts.length = v6aEncodeNRows ∧
  ((classifyRows v6aEncode [] facts).filter Option.isNone).length = v6aEncodeNExamples ∧
  ∀ p ∈ v6aEncodeRefusalTally, tallyOf (classifyRows v6aEncode [] facts) p.1 = p.2

/-! ## The slot layout and the print fallback — `scmd/data/view/build2.py:384-418, 584-660` -/

/-- A constant's own view, as the builder chooses it (`view`, build2.py:384-418): its L0 print when the print
is faithful, the spec serves prints, the print spells no name outside a reference span (NC-11) and the
tokenizer accepts it; otherwise its kernel term (family 1); `none` when neither encodes (`view_term_too_large`
or `view_term_refused:*`, counted, and the constant is then not in the universe). `printEnc`/`termEnc` are the
tokenizer's encodings (`none` = a refusal). -/
def ownView {α : Type} (sp : Spec) (faithful spellsName : Bool) (printEnc termEnc : Option α) :
    Option (α × Nat) :=
  match (if faithful && sp.families.contains "print" && !spellsName then printEnc else none) with
  | some v => some (v, 0)
  | none => termEnc.map (·, 1)

/-- The print is preferred whenever it is admissible and encodes. -/
theorem ownView_print {α : Type} (sp : Spec) (hp : sp.families.contains "print" = true) (v : α) (t : Option α) :
    ownView sp true false (some v) t = some (v, 0) := by
  have hp' : "print" ∈ sp.families := by simpa using hp
  simp [ownView, hp']

/-- A print that spells a name falls back to the term. -/
theorem ownView_spelled {α : Type} (sp : Spec) (p t : Option α) :
    ownView sp true true p t = t.map (·, 1) := by
  simp [ownView]

/-- **The slot layout** the builder writes for a universe constant (`slot`, build2.py:584-660): `[handle]` +
own view + `[marker, handle, view]` per companion, the companions the rule `Scmd.Assembly.companionsOf` keeps.
The assembler reads exactly this stream (`universe/view.i32`), so the definition is shared, not restated. -/
abbrev slotStream := Scmd.Assembly.slotStream
/-- The companion rule (`[companions] equations`, `ctors_max`), shared with the assembler. -/
abbrev companionsOf := Scmd.Assembly.companionsOf

/-- The slot stream starts with its own handle and own view (`segs`' first segment, `own_len`). -/
theorem slotStream_head (c : Nat) (own : List Scmd.Assembly.Cell) (comps : List Scmd.Assembly.Companion) :
    (slotStream c own comps).take (own.length + 1) = .hole c :: own :=
  Scmd.Assembly.slotStream_own_prefix c own comps

/-- The manifest's marker ids are the companion markers the assembler fills (`Scmd.Assembly.eqnMarker`,
`ctorMarker`). -/
theorem v6aEncode_markers :
    v6aEncodeMarkerIds.lookup "%eqn" = some [Scmd.Assembly.eqnMarker] ∧
    v6aEncodeMarkerIds.lookup "%ctor" = some [Scmd.Assembly.ctorMarker] := by decide

/-- **Evidenced** (#5, `Scmd.Evidence.View.SlotLayoutLink`; on the evidence register): the pinned universe's slot
streams are the layout. For every universe constant `c`, the
`universe/view.i32` row the shard holds (`stored c`) is `slotStream c (own c) (comps c)`, with `own c` its
`ownView` and `comps c` its `companionsOf` (each companion's own view). `stored`, `own` and `comps` are the
build's; nothing here re-reads them. -/
def SlotLayoutClaim (ids : List Nat) (stored : Nat → List Scmd.Assembly.Cell) (own : Nat → List Scmd.Assembly.Cell)
    (comps : Nat → List Scmd.Assembly.Companion) : Prop :=
  ∀ c ∈ ids, stored c = slotStream c (own c) (comps c)

/-- The manifest the pinned spec implies, `[m]` node1 (`/data/scmd/shards/corpus_v6_ml_view`, built
2026-10-19 by `encode_pipeline.sh`). -/
def v6aEncodeManifest : Manifest where
  format := format
  stage := "encode"
  name := v6aEncode.name
  viewId := v6aEncodeViewId
  databaseId := v6aEncode.databaseId
  codeSha := v6aEncodeCodeSha
  tokenizerName := "cst2k"
  tokenizerId := Scmd.Tok.cst2kV6Id
  vocabSize := vTok
  selfId := Geometry.selfId
  nExamples := v6aEncodeNExamples
  nUniverse := v6aEncodeNUniverse
  lt := v6aEncode.lt
  ly := v6aEncode.ly
  lp := v6aEncode.lp
  kMax := v6aEncode.kMax
  kBuckets := v6aEncode.kBuckets
  indexPool := v6aEncode.indexPool
  refuse := v6aEncode.refuse
  proofEos := v6aEncode.proofEos
  holeId := -1
  files := v6aEncodeFiles
  markerIds := v6aEncodeMarkerIds
  nRows := v6aEncodeNRows
  refusals := v6aEncodeRefusals

/-! ## The shard header — the part of the builder's manifest the assembler checks

The assembler (`Shard2(root, verify=True)`, scmd/data/view/shard2.py:266-277) reads `manifest.json` before
a byte is assembled and checks every file against its sha256. It does not WRITE that file: the view builder
does (`ViewBuilder2.finish`). So the header is a projection of the builder's observable, and the read-back
that once stood as the assembler's corroboration (`Scmd.Assembly.External.log20261024`) is the builder's
(`buildLog20261024`). -/

/-- The shard's manifest header, at the keys the assembler and the run side read: the format, the counts,
the hole id, the view and tokenizer ids, and every file's sha256. src: scmd/data/view/shard2.py:266-277 -/
structure ShardHeader where
  format : String
  stage : String
  nExamples : Nat
  nUniverse : Nat
  holeId : Int
  viewId : String
  tokenizerId : String
  files : List (String × String)
  deriving Repr, DecidableEq

/-- The header a manifest carries. -/
def Manifest.header (m : Manifest) : ShardHeader :=
  { format := m.format, stage := m.stage, nExamples := m.nExamples, nUniverse := m.nUniverse,
    holeId := m.holeId, viewId := m.viewId, tokenizerId := m.tokenizerId, files := m.files }

/-- The pinned shard's header. -/
def pinnedHeader : ShardHeader := v6aEncodeManifest.header

/-- Every array the assembler's decoder reads (`Scmd.Assembly.Shard`) is pinned by the header (so
`Shard2(verify=True)` checks it). -/
def decodedFiles : List String :=
  ["examples/const.i64", "examples/target.i32", "examples/target.off", "examples/target_holes.i32",
   "examples/target_holes.off", "examples/proof.i32", "examples/proof.off", "examples/proof_holes.i32",
   "examples/proof_holes.off", "examples/w.i32", "examples/w.off", "examples/d1.i32", "examples/d1.off",
   "universe/ids.i64", "universe/role.u8", "universe/view.i32", "universe/view.off", "universe/view_holes.i32",
   "universe/view_holes.off", "universe/d1.i32", "universe/d1.off", "universe/segs.i32", "universe/segs.off"]

theorem decodedFiles_pinned : decodedFiles.all (fun f => (pinnedHeader.files.lookup f).isSome) = true := by
  decide +kernel

/-! ## The tokenizer hand-off — card → manifest → launch

Three places name the tokenizer and must agree: the fitted artifact's `CARD.json` (`Scmd.Tok.Fit.pinnedCard`,
its `key` and `tokenizer_id`), the view's manifest (`tokenizer.name`, `tokenizer.tokenizer_id`, which the build
copied from the card it loaded), and the launch's `data.tokenizer` key (`configs/pilot40m-v6.toml`), which
`contractTok` compares to the manifest's name. These are the fields an integrator reads; `tokHandoffOk` is the
check. src: scmd/data/view/build2.py:200-262 (the build loads the card), scmd/train/v5e.py:208-298 (`contract`) -/

/-- The tokenizer identity as each stage records it. -/
structure TokHandoff where
  /-- `CARD.json` `key` -/
  cardKey : String
  /-- `CARD.json` `tokenizer_id` -/
  cardTokenizerId : String
  /-- `manifest.json` `tokenizer.name` -/
  manifestName : String
  /-- `manifest.json` `tokenizer.tokenizer_id` -/
  manifestTokenizerId : String
  /-- the launch's `data.tokenizer` -/
  launchKey : String
  deriving Repr, DecidableEq

/-- Read the hand-off off a card, a manifest and a launch key. -/
def tokHandoff (card : Scmd.Tok.Fit.Card) (m : Manifest) (launchKey : String) : TokHandoff :=
  { cardKey := card.key, cardTokenizerId := card.tokenizerId, manifestName := m.tokenizerName,
    manifestTokenizerId := m.tokenizerId, launchKey := launchKey }

/-- The hand-off agrees: one key, one id, end to end. -/
def TokHandoff.ok (h : TokHandoff) : Bool :=
  h.cardKey == h.manifestName && h.manifestName == h.launchKey && h.cardTokenizerId == h.manifestTokenizerId

/-- `Fit.pinnedCard.tokenizerId = manifest.tokenizerId = launch key's tokenizer`, as one Bool. -/
def tokHandoffOk (card : Scmd.Tok.Fit.Card) (m : Manifest) (launchKey : String) : Bool :=
  (tokHandoff card m launchKey).ok

/-- **The pinned hand-off agrees**: the fitted cst2k_v6 card, the encode view's manifest and the gen-1 launch's
`data.tokenizer = "cst2k"` (also the spec's `[tokenizer] key`) name one tokenizer. -/
theorem pinned_tokHandoff :
    tokHandoffOk Scmd.Tok.Fit.pinnedCard v6aEncodeManifest v6aEncode.tokenizerKey = true ∧
    v6aEncode.tokenizerKey = "cst2k" ∧
    Scmd.Tok.Fit.pinnedCard.tokenizerId = v6aEncodeManifest.tokenizerId := by decide +kernel

/-- An agreeing hand-off passes `contractTok`'s tokenizer clause: the launch key and the manifest name are the
card's key, and if that key is `cst2k` the manifest id is the card's. -/
theorem tokHandoff_ok_ids {card : Scmd.Tok.Fit.Card} {m : Manifest} {k : String}
    (h : tokHandoffOk card m k = true) :
    card.key = m.tokenizerName ∧ m.tokenizerName = k ∧ card.tokenizerId = m.tokenizerId := by
  simp only [tokHandoffOk, tokHandoff, TokHandoff.ok, Bool.and_eq_true, beq_iff_eq] at h
  exact ⟨h.1.1, h.1.2, h.2⟩

/-! ## The universe rule — `scmd/data/view/build2.py:39-46, 896-921` -/

/-- The constants a slot may show: every write-set member of every emitted row (`gold`), and every D1
row of every emitted target and of every such member. The universe is those with an encodable slot
stream, ascending (`universe/ids.i64`). src: scmd/data/view/build2.py:896-921 (`uni_ids`) -/
def universeIds (gold targets : List Nat) (d1 : Nat → List Nat) : List Nat :=
  (gold ++ targets.flatMap d1 ++ gold.flatMap d1).eraseDups.mergeSort (fun a b => decide (a ≤ b))

/-- @mirror manifest `stats.universe.gold_pool` — the distinct write-set members over the emitted rows. -/
def v6aEncodeGoldPool : Nat := 478286
/-- @mirror manifest `stats.universe.universe_unencodable` — universe ids whose slot stream did not encode. -/
def v6aEncodeUniverseUnencodable : Nat := 2

/-- **Evidenced** (#6, `Scmd.Evidence.View.UniverseRuleLink`; on the evidence register): the pinned build's 526,399
universe entries are `universeIds` of its emitted rows, less
the 2 whose slot stream does not encode. `gold`, `targets`, `d1` (cutoff_v1's `d1_ranked` over the
release's type references) and `encodable` are the build's; nothing here re-derives them. -/
def UniverseRuleClaim (gold targets : List Nat) (d1 : Nat → List Nat) (encodable : Nat → Bool) : Prop :=
  gold.eraseDups.length = v6aEncodeGoldPool ∧
  ((universeIds gold targets d1).filter encodable).length = v6aEncodeNUniverse ∧
  (universeIds gold targets d1).length = v6aEncodeNUniverse + v6aEncodeUniverseUnencodable

/-- The view-id rule: the manifest's `view_id` is `view_id2` of its inputs. `viewId2 fmt db tok
spec code` is `sha256(canonical{...})` and `specCanon` the spec's canonical JSON (`spec.raw`):
both parameters. src: scmd/data/view/spec2.py:346-355 -/
def ViewIdDerives (viewId2 : String → String → String → String → String → String) (specCanon : String)
    (m : Manifest) : Prop :=
  m.viewId = viewId2 format m.databaseId m.tokenizerId specCanon m.codeSha

/-- **Evidenced** (#3, `Scmd.Evidence.Hashes.HashLink`, the script re-run; on the evidence register): the pinned
manifest's id derives. With `viewId2` the real `sha256(canonical{...})` and
`specCanon` the canonical JSON of the manifest's own `view.spec` table, `ViewIdDerives` holds of
`v6aEncodeManifest`. `code_sha`'s scope is every `scmd/data/view/*.py` plus
`scmd/data/vendor/scmdb_reader.py` (`scmd/data/view/spec.py:123-130`) — NOT the tokenizer, whose
identity enters through `tokenizer_id` instead. Re-derivable in Python; no sha256 is computed in Lean. -/
def ViewIdDerivesClaim (viewId2 : String → String → String → String → String → String)
    (specCanon : String) : Prop :=
  ViewIdDerives viewId2 specCanon v6aEncodeManifest

/-! ## The run-side contract — `scmd/train/v5e.py:155-172, 208-296` -/

/-- What a view and a model tier can disagree on. src: scmd/train/v5e.py:208-296 -/
inductive Problem
  | viewIdNotHex
  | viewIdMismatch
  | tokenizerNotCst2k
  | tokenizerId
  | coreNotShown
  | vocabOutside
  | encodeVocab
  | selfId
  | geometry (key : String)
  | indexPoolShort
  | bucketsMax
  | roles
  deriving Repr, DecidableEq

/-- `check_view_id`: the run's declared `data.view_id` must be 64 hex and the shard's.
src: scmd/train/v5e.py:155-172 -/
def checkViewId (declared : String) (m : Manifest) : List Problem :=
  if !isHex64 declared then [.viewIdNotHex] else if declared ≠ m.viewId then [.viewIdMismatch] else []

/-- `contract(manifest, model_cfg, tokenizer_key=…)`, for a v6 tier: every tier shares the geometry
in `Scmd.Geometry`, so the model side is that geometry. `tokenizerKey` is the RUN's `data.tokenizer`;
`repoTokId` is the repo's re-derived cst2k id of the artifact the view names (`repo_cst2k_id`);
`coreShown` the tier's `core_shown`. Empty means it holds. Python refuses a run key or a shard
tokenizer other than `cst2k` in one clause, and checks the id only when both are `cst2k`.
src: scmd/train/v5e.py:208-298 (the DV and pre-v5e branches, `:229-245`, are not modelled) -/
def contractTok (tokenizerKey : String) (m : Manifest) (repoTokId : String) (tier : Tier) (coreShown : Bool) :
    List Problem :=
  (if tokenizerKey ≠ "cst2k" ∨ m.tokenizerName ≠ "cst2k" then [Problem.tokenizerNotCst2k]
   else if m.tokenizerId ≠ repoTokId then [.tokenizerId] else []) ++
  (if tier ∈ tiers ∧ !coreShown then [.coreNotShown] else []) ++
  (if ¬ (0 < m.vocabSize ∧ m.vocabSize ≤ vTok) then [.vocabOutside]
   else if m.stage = "encode" ∧ m.vocabSize ≠ vTok then [.encodeVocab] else []) ++
  (if m.selfId < max m.vocabSize 1 then [] else [.selfId]) ++
  (if Geometry.lt ≠ m.lt then [.geometry "lt"] else []) ++
  (if Geometry.ly ≠ m.ly then [.geometry "ly"] else []) ++
  (if Geometry.lp ≠ m.lp then [.geometry "lp"] else []) ++
  (if Geometry.kMax ≠ m.kMax then [.geometry "k_max"] else []) ++
  (if Geometry.indexPool < m.indexPool then [.indexPoolShort] else []) ++
  (if maxOf m.kBuckets ≠ Geometry.kMax then [.bucketsMax] else []) ++
  (if nRoles ≠ 11 then [.roles] else [])

/-- The contract for a run whose `data.tokenizer` is `cst2k` (every gen-1 config). Kept under this name
for the files that call it; `contractTok` takes the run's key. -/
def contract (m : Manifest) (repoTokId : String) (tier : Tier) (coreShown : Bool) : List Problem :=
  contractTok "cst2k" m repoTokId tier coreShown

theorem contract_eq_contractTok (m : Manifest) (r : String) (t : Tier) (c : Bool) :
    contract m r t c = contractTok "cst2k" m r t c := rfl

/-- A run whose `data.tokenizer` is not `cst2k` is refused whatever the shard says. -/
theorem contractTok_refuses_key (k : String) (hk : k ≠ "cst2k") (m : Manifest) (r : String) (t : Tier)
    (c : Bool) : Problem.tokenizerNotCst2k ∈ contractTok k m r t c := by
  simp [contractTok, hk]

/-- **The pinned view passes the pilot tier's contract** (and its declared view id). -/
theorem v6aEncode_contract :
    contract v6aEncodeManifest Scmd.Tok.cst2kV6Id pilotV6 true = [] ∧
    checkViewId v6aEncodeViewId v6aEncodeManifest = [] := by decide +kernel

/-- A tier that does not show its core is refused. -/
theorem contract_refuses_hidden_core :
    Problem.coreNotShown ∈ contract v6aEncodeManifest Scmd.Tok.cst2kV6Id pilotV6 false := by decide +kernel

/-! ## The link to the constitution -/

/-- The spec as the constitution's `ViewSpec`: its database and tokenizer digests, `k_max`, and the
core and declared-ambient constants (the database's and the arm's, which the spec does not carry). -/
def Spec.toConstitution {C : Type} (s : Spec) (tokId : String) (core ambient : List C) :
    Option (SCMDB.Constitution.ViewSpec C) :=
  match hexDigest s.databaseId, hexDigest tokId with
  | some db, some tk => some { databaseId := db, tokenizerId := tk, kMax := s.kMax, core, ambient }
  | _, _ => none

theorem v6aEncode_toConstitution (core ambient : List Nat) :
    (v6aEncode.toConstitution Scmd.Tok.cst2kV6Id core ambient).map (·.kMax) = some Geometry.kMax := by
  simp only [Spec.toConstitution]
  have h1 : (hexDigest v6aEncode.databaseId).isSome = true := by decide +kernel
  have h2 : (hexDigest Scmd.Tok.cst2kV6Id).isSome = true := by decide +kernel
  obtain ⟨d1, e1⟩ := Option.isSome_iff_exists.mp h1
  obtain ⟨d2, e2⟩ := Option.isSome_iff_exists.mp h2
  rw [e1, e2]
  rfl

/-- A model id as a constitution `Tok`: a tokenizer id is a word, a core id its constant's core
token, a pointer the slot, an index id `η_h` the constant π gave handle `h` (`inv`), `⟨self⟩` the
target; `⟨c⟩` and anything past it denote nothing a view row may hold.
src: scmd/data/view/assemble2.py:13-21 (the fill), scmd/model/scmd.py:601-627 (the layout) -/
def viewTok (core : List (Option Nat)) (inv : Nat → Option Nat) (x : Nat) :
    Option (SCMDB.Constitution.Tok Nat) :=
  if x = Geometry.selfId then some .self else
  match kind x with
  | .special => some (.word x)
  | .token => some (.word x)
  | .core =>
    match core[x - vTok]? with
    | some (some c) => some (.core c)
    | _ => none
  | .pointer j => some (.slot j)
  | .index h => (inv h).map .index
  | .overflow => none
  | .outOfRange => none

theorem kind_pointer (j : Nat) (hj : j < kMax) : kind (vOut + j) = .pointer j := by
  have h1 : ¬ (vOut + j < nSpecial) := by simp only [vOut, vTok, nCore, nSpecial]; omega
  have h2 : ¬ (vOut + j < vTok) := by simp only [vOut, vTok, nCore]; omega
  have h3 : ¬ (vOut + j < vOut) := by omega
  have h4 : vOut + j < outDim := by simp only [outDim]; omega
  unfold kind
  simp only [h1, h2, h3, h4, ↓reduceIte, Nat.add_sub_cancel_left]

theorem pointer_ne_self (j : Nat) : vOut + j ≠ Geometry.selfId := by
  simp only [vOut, vTok, nCore, Geometry.selfId]; omega

/-- A pointer id is the constitution's slot token. -/
theorem viewTok_pointer (core : List (Option Nat)) (inv : Nat → Option Nat) (j : Nat) (hj : j < kMax) :
    viewTok core inv (vOut + j) = some (.slot j) := by
  simp only [viewTok, pointer_ne_self, ↓reduceIte, kind_pointer j hj]

/-- **The decoder writes a pointer exactly when V01 admits it.** For a view row whose BASE is the
example's slots, the proof decoder resolves pointer `V_out + j` iff the constitution's `presented`
admits the slot token it denotes. -/
theorem pointer_named_iff_presented (E : Scmd.Tok.ProofEnv) (S : SCMDB.Constitution.ViewSpec Nat)
    (r : SCMDB.Constitution.ViewRow Nat) (hbase : r.base = E.slots) (j : Nat) (hj : j < kMax) :
    (∃ v, Scmd.Tok.named E (vOut + j) = .ok v) ↔ r.presented S (.slot j) = true := by
  simp only [SCMDB.Constitution.ViewRow.presented, decide_eq_true_eq, hbase]
  simp only [Scmd.Tok.named, pointer_ne_self, ↓reduceIte, kind_pointer j hj]
  constructor
  · rintro ⟨v, hv⟩
    cases h : E.slots[j]? with
    | none => rw [h] at hv; cases hv
    | some c => exact (List.getElem?_eq_some_iff.mp h).1
  · intro h
    exact ⟨(E.slots[j], .pointer), by simp [List.getElem?_eq_getElem h]⟩

/-! ## The view builder as an External -/

/-- What is sent: the `build` argv's values and the spec the `--spec` file holds. -/
structure BuildInput where
  specPath : String
  spec : Spec
  database : String
  out : String
  limit : Option Nat
  every : Nat

/-- The argv the actuator runs. src: scmd/data/view/cli2.py:440-449 -/
def BuildInput.argv (i : BuildInput) : List String :=
  ["python", "-m", "scmd.data.view.cli2", "build", "--spec", i.specPath, "--database", i.database,
   "--out", i.out] ++ (match i.limit with | some n => ["--limit", toString n] | none => []) ++
  ["--every", toString i.every]

/-- The view builder's surface: a build in, its manifest out. -/
abbrev surface : Core.Surface := { Input := BuildInput, Obs := Manifest }

/-- The actuator: `python -m scmd.data.view.cli2 build`, over `exec`. It admits a spec
`ViewSpec2.load` accepts (`Spec.valid`); the database-id check (`Scmdb5Layer(expect_database_id)`)
is against the release on disk and runs inside the build. src: scmd/data/view/cli2.py:58-69 -/
def actuator : Core.Actuator surface where
  id := "scmd.data.view.cli2 build"
  channel := .exec
  admits := fun i => i.spec.valid

/-- What the model expects of a build it can predict in full: the ids and counts the pinned build
recorded. -/
structure Expect where
  viewId : String
  codeSha : String
  tokenizerId : String
  nExamples : Nat
  nUniverse : Nat
  files : List (String × String) := []
  markerIds : List (String × List Nat) := []
  nRows : Nat := 0
  refusals : List (String × Nat) := []
  deriving Repr, DecidableEq

/-- The builds this repo has pinned: the gen-1 encode view. -/
def pinned (s : Spec) : Option Expect :=
  if s = v6aEncode then
    some { viewId := v6aEncodeViewId, codeSha := v6aEncodeCodeSha, tokenizerId := Scmd.Tok.cst2kV6Id,
           nExamples := v6aEncodeNExamples, nUniverse := v6aEncodeNUniverse, files := v6aEncodeFiles,
           markerIds := v6aEncodeMarkerIds, nRows := v6aEncodeNRows, refusals := v6aEncodeRefusals }
  else none

/-- The manifest a spec implies: its own name, database, geometry and stage, the format, the cst2k
tokenizer at `V_tok` with `⟨self⟩ = 8`, and the expected ids and counts. -/
def predictManifest (s : Spec) (e : Expect) : Manifest where
  format := format
  stage := match s.stage with | .encode => "encode" | .symbols => "symbols"
  name := s.name
  viewId := e.viewId
  databaseId := s.databaseId
  codeSha := e.codeSha
  tokenizerName := s.tokenizerKey
  tokenizerId := e.tokenizerId
  vocabSize := vTok
  selfId := Geometry.selfId
  nExamples := e.nExamples
  nUniverse := e.nUniverse
  lt := s.lt
  ly := s.ly
  lp := s.lp
  kMax := s.kMax
  kBuckets := s.kBuckets
  indexPool := s.indexPool
  refuse := s.refuse
  proofEos := s.proofEos
  holeId := -1
  files := e.files
  markerIds := e.markerIds
  nRows := e.nRows
  refusals := e.refusals

/-- The empty expectation, for a spec nothing pins (out of the domain). -/
def noExpect : Expect := { viewId := "", codeSha := "", tokenizerId := "", nExamples := 0, nUniverse := 0 }

/-- The builder's model: no state; the prediction is the manifest the spec implies; the tolerance
is equality (`exactOn` every input). -/
def model : Core.Model surface where
  MState := Unit
  predict := fun _ i => predictManifest i.spec ((pinned i.spec).getD noExpect)
  next := fun _ _ => ()
  near := fun _ p o => decide (p = o)

theorem model_exact (i : surface.Input) : model.exactOn i := by
  intro a b h
  exact of_decide_eq_true h

/-- The model's domain: an admitted, pinned spec, built whole (`--limit` unset). -/
def domain : Core.Domain surface := fun i =>
  actuator.admits i && (pinned i.spec).isSome && i.limit.isNone

/-- The model predicts the recorded manifest for the pinned spec. -/
theorem predict_v6aEncode (i : BuildInput) (h : i.spec = v6aEncode) :
    model.predict () i = v6aEncodeManifest := by
  simp only [model, h, pinned, ↓reduceIte, Option.getD_some]
  decide +kernel

/-- **The view builder's law**: every in-domain build writes exactly the manifest its spec implies.
A PREMISE (`Core.Link`), never an axiom; its status is computed from the build log by `Core.status`. -/
def BuildLink (E : Core.External surface) : Prop :=
  Core.Link E model domain (fun _ _ => True)

/-- Under the law, a build of the pinned spec writes the pinned manifest. -/
theorem build_v6aEncode {E : Core.External surface} (hL : BuildLink E) {s s' : E.State}
    {i : BuildInput} {o : Manifest} (hs : i.spec = v6aEncode) (hl : i.limit = none)
    (hstep : E.step s i o s') : o = v6aEncodeManifest := by
  have hD : domain i = true := by
    simp only [domain, actuator, hs, hl, v6aEncode_valid, pinned, ↓reduceIte, Option.isSome_some,
      Option.isNone_none, Bool.and_self]
  have ⟨hn, _⟩ := hL s () i o s' hD trivial hstep
  rw [← predict_v6aEncode i hs]
  exact (model_exact i _ _ hn).symm

/-- **The 2026-10-24 observation**, node1: a BUILD observation — what the one `cli2 build` that made the pinned view
wrote at its `--out`. The argv is the run's own, as `/usr/bin/time` recorded it
(`/data/scmd/scratch/v6/view/logs/build-encode.time`: `cli2 build --spec config/views/v6a-ml-cst2k-encode.toml
--database /data/scmd-bench/releases/v6a-59a84fd0825ec6e1 --out /data/scmd/scratch/v6/view/v6a-ml-cst2k-encode
--every 20000`, exit status 0; no `--limit`, so whole); `/data/scmd/shards/corpus_v6_ml_view` is a symlink to that
`--out`. Its `manifest.json`, parsed by `Scmd.View.Observable.read`, equalled `v6aEncodeManifest`, so it is recorded
by reference to it (a later read that differs must be recorded literally). Re-read at 04:12Z with the parser
extended to the shard-header keys (`hole_id`, the 42-entry `files` table, `companions.marker_ids`,
`stats.{n_rows, refusals}`): equal again, and its header equal to `pinnedHeader`. That header read-back was once
logged as the ASSEMBLER's corroboration (`Scmd.Assembly.External.log20261024`); the builder wrote the file, so it is
this link's. The model reads only the spec and `--limit` of the input, and the transfer theorem
(`build_v6aEncode`) goes through the same input kind, a whole build of the pinned spec. The bytes are not committed;
`Smoke/Readbacks.lean` (`lake env lean --run Smoke/Readbacks.lean`) re-reads `<out>/manifest.json` through `Scmd.View.Observable.observable.read`, checks equality with this entry
and the `/usr/bin/time` record (exit 0, this argv), and exits 1 on a mismatch. -/
def buildLog20261024 : List (Core.Observation surface) :=
  [{ n := 0,
     input := { specPath := "config/views/v6a-ml-cst2k-encode.toml", spec := v6aEncode,
                database := "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1",
                out := "/data/scmd/scratch/v6/view/v6a-ml-cst2k-encode", limit := none, every := 20000 },
     obs := v6aEncodeManifest }]

theorem buildLog20261024_status :
    Core.status (Core.replay model domain () buildLog20261024) = .corroborated := by
  simp only [buildLog20261024, Core.replay, Core.classify, domain, actuator, v6aEncode_valid, pinned,
    ↓reduceIte, Option.isSome_some, Option.isNone_none, Bool.and_self, model]
  decide +kernel

end Scmd.View

import Explore.Tok.Decode
import Explore.View.Reader

/-!
# Smoke.Decode — the standalone Lean decoder and view reader against Python, two ways

    lake env lean --run Smoke/Decode.lean [DUMP|-] [PYDUMP] [VIEW]

(`-` skips Part A, whose harness is the v6 view's; Part B runs on any view `tools/py_decode_dump.py`
dumped, e.g. the v5e view `/data/scmd/shards/corpus_v5e_ml_view` with release
`/data/scmd/scratch/v5e/ml/release-b5`.)

**Part A — the recorded harness** (`DUMP`, default `/data/scmd/scratch/lp2-evidence/decode/dump.tsv`,
written by `diff_decode.py` for `scmd-lp`'s `Smoke/DiffDecode.lean`; format in
`scmd-lp/Scmd/Evidence/DiffDecode.lean:41-64`). There `scmd-lp` TABLES the tokenizer; here every record
is recomputed by `Explore.Tok`:
* `N seq slots` — `nameSlots seq` must equal `slots`;
* `F seq n text|-` — the sentinel decode of `seq` with `n` fills must equal `text`, or refuse with it;
* `W c how prev rep` — `writeName how (parts c) prev` must equal `rep`, where the name parts come from
  the VIEW's `consts.jsonl` display name (`Explore.View.Consts`) — except where Python's declaration-
  scope `bare` resolver stripped `_root_.`, which needs the declaration's open namespaces: those agree
  "modulo bare" and are counted apart;
* `O seed epoch row ids text|-` — `decodeProof` at the row's assembly (`C`: target and slot constants;
  `A`: the arm's core list; `V_out = V + |core|`) must give `text` or refuse with it, with `bare` read
  from the `W` table (the one input not recomputed).

**Part B — a fresh Python decode** (`PYDUMP`, default `/data/scmd/explorer/decode-evidence/py_dump.tsv`,
`tools/py_decode_dump.py`: 2,002 view examples, numpy reads, release-side names). For each:
* `E` — the reader's const, row, module, family, alpha, `w`, `d1`, every ragged length, the split
  assignment (`Explore.View.Splits`) and the `consts.jsonl` name must equal numpy/`json`'s;
* `S` — the stream's ids and holes as `exampleAt` reads them must equal numpy's; then name slots,
  sentinel text, the `lean`-mode text and the `display`-mode text (term family: `term_text`) must equal
  Python's, or both refuse;
* `U` — the universe entry `universeOf c` (pos, role, family, ncomp, comp, view length, view holes,
  segments) must equal `Shard2`'s, and each segment's `lean`-mode text Python's.

Exit 1 on any mismatch or unparsed line.
-/

open Explore.Tok Explore.View Lean

def hexVal (c : Char) : Option Nat :=
  if '0' ≤ c ∧ c ≤ '9' then some (c.toNat - '0'.toNat)
  else if 'a' ≤ c ∧ c ≤ 'f' then some (c.toNat - 'a'.toNat + 10) else none

def unhexBytes : List Char → Option (List UInt8)
  | [] => some []
  | a :: b :: t => do pure (UInt8.ofNat (16 * (← hexVal a) + (← hexVal b)) :: (← unhexBytes t))
  | [_] => none

/-- `-` is `none`; anything else must be hex UTF-8. -/
def unhex (s : String) : Option (Option String) :=
  if s == "-" then some none else do
    let bs ← unhexBytes s.toList
    pure (some (← String.fromUTF8? ⟨bs.toArray⟩))

def ints (s : String) : Option (Array Int) :=
  if s.isEmpty then some #[] else (s.splitOn ",").toArray.mapM String.toInt?

def nats (s : String) : Option (Array Nat) :=
  if s.isEmpty then some #[] else (s.splitOn ",").toArray.mapM String.toNat?

/-- Tallies by check. -/
structure Tally where
  agree : Std.HashMap String Nat := {}
  bad : Std.HashMap String Nat := {}
  shown : Nat := 0

def Tally.ok (t : Tally) (k : String) : Tally := { t with agree := t.agree.alter k (fun v => some (v.getD 0 + 1)) }

def Tally.no (t : Tally) (k : String) (msg : String) : IO Tally := do
  if t.shown < 12 then IO.println s!"  MISMATCH {k}: {msg}"
  pure { t with bad := t.bad.alter k (fun v => some (v.getD 0 + 1)), shown := t.shown + 1 }

def Tally.check (t : Tally) (k : String) (b : Bool) (msg : Unit → String) : IO Tally :=
  if b then pure (t.ok k) else t.no k (msg ())

def Tally.nBad (t : Tally) : Nat := t.bad.fold (fun a _ v => a + v) 0

def Tally.report (t : Tally) : IO Unit := do
  let keys := (t.agree.toList.map (·.1) ++ t.bad.toList.map (·.1)).eraseDups.toArray.qsort (· < ·)
  for k in keys do
    IO.println s!"    {k}: {(t.agree[k]?).getD 0} agree, {(t.bad[k]?).getD 0} disagree"

def clip (s : String) : String := if s.length > 160 then String.ofList (s.toList.take 160) ++ "…" else s
def showO (o : Option String) : String := match o with | some s => (clip s).quote | none => "<refused>"

/-! ## Part A -/

def partA (A : Artifact) (T : Consts) (path : String) : IO (Tally × Nat) := do
  let s ← IO.FS.readFile path
  let lines := (s.splitOn "\n").filter (fun l => !l.isEmpty && !l.startsWith "#")
  let mut core : Array (Option Nat) := #[]
  let mut ctx : Std.HashMap Nat (Nat × Array Nat) := {}
  let mut writes : Std.HashMap (Nat × String × String) String := {}
  let mut obs : Array (Nat × Array Int × Option String) := #[]
  let mut t : Tally := {}
  let mut unparsed := 0
  let mut bareW := 0
  -- pass 1: context, writes (O needs them), and the stand-alone checks
  for l in lines do
    match l.splitOn "\t" with
    | ["A", cs] =>
      match ints cs with
      | some xs => core := xs.map (fun x => if x < 0 then none else some x.toNat)
      | none => unparsed := unparsed + 1
    | ["C", r, tg, sc] =>
      match r.toNat?, tg.toNat?, nats sc with
      | some r, some tg, some sc => ctx := ctx.insert r (tg, sc)
      | _, _, _ => unparsed := unparsed + 1
    | ["N", seq, sl] =>
      match ints seq, nats sl with
      | some seq, some sl =>
        let got := A.nameSlots seq
        t ← t.check "A.N name_slots" (got.toOption == some sl) fun _ => s!"seq {seq.toList.take 20}: lean {repr (got.toOption)} python {sl}"
      | _, _ => unparsed := unparsed + 1
    | ["F", seq, n, tx] =>
      match ints seq, n.toNat?, unhex tx with
      | some seq, some n, some want =>
        let got := (A.sentinelText seq n).toOption
        t ← t.check "A.F sentinel decode" (got == want) fun _ => s!"seq {seq.toList.take 20}: lean {showO got} python {showO want}"
      | _, _, _ => unparsed := unparsed + 1
    | ["W", c, how, prev, rep] =>
      match c.toNat?, unhex prev, unhex rep with
      | some c, some (some prev), some (some rep) =>
        writes := writes.insert (c, how, prev) rep
        let h := match how with | "self" => How.self | "core" => .core | _ => .pointer
        match T.name? c with
        | none => t ← t.no "A.W name write" s!"constant {c} not in consts.jsonl"
        | some nm =>
          let mine := writeName h (parse nm) prev.toList.toArray
          if mine == rep then t := t.ok "A.W name write"
          else if mine == "_root_." ++ rep then
            t := t.ok "A.W name write (modulo bare)"; bareW := bareW + 1
          else t ← t.no "A.W name write" s!"c {c} {how} after {(clip prev).quote}: lean {mine.quote} python {rep.quote}"
      | _, _, _ => unparsed := unparsed + 1
    | ["O", _ls, _le, r, ids, tx] =>
      match r.toNat?, ints ids, unhex tx with
      | some r, some ids, some want => obs := obs.push (r, ids, want)
      | _, _, _ => unparsed := unparsed + 1
    | _ => unparsed := unparsed + 1
  -- pass 2: whole proofs
  let vOut := A.V + core.size
  for (r, ids, want) in obs do
    let (tg, sc) := (ctx[r]?).getD (0, #[])
    let E : Artifact.ProofEnv := { vOut, slots := sc, core, target := tg }
    let bare := fun (c : Nat) (h : How) (prev : Array Char) (rest : String) =>
      writes[(c, h.name, String.ofList prev.toList)]? == some rest
    let got := ((A.decodeProof E ids T.name? (some bare)).toOption).map (·.2.text)
    t ← t.check "A.O decode_proof" (got == want) fun _ => s!"row {r} ids {ids.toList.take 24}: lean {showO got} python {showO want}"
  return (t, unparsed)

/-! ## Part B -/

def partB (A : Artifact) (V : View) (T : Consts) (S : Splits) (path : String) (t0 : Tally) : IO (Tally × Nat) := do
  let s ← IO.FS.readFile path
  let lines := (s.splitOn "\n").filter (fun l => !l.isEmpty)
  let mut t := t0
  let mut unparsed := 0
  for l in lines do
    match l.splitOn "\t" with
    | "H" :: _ => pure ()
    | ["E", i, c, row, mod, fam, alpha, w, d1, lens, sp, nm] =>
      match i.toNat?, c.toNat?, row.toNat?, unhex mod, fam.toNat?, ints w, ints d1, nats lens, unhex sp, unhex nm with
      | some i, some c, some row, some (some mod), some fam, some w, some d1, some lens, some sp, some nm =>
        match V.exampleAt i with
        | none => t ← t.no "B.E example fields" s!"example {i} missing"
        | some e =>
          let mine := #[e.target.size, e.targetHoles.size, e.proof.size, e.proofHoles.size, e.spans.size,
                        e.trefs.size, e.stmtLinks.size, e.proofLinks.size]
          t ← t.check "B.E example fields" (e.c == c && e.row == row && e.moduleName == mod && e.family == fam &&
              hex e.alpha == alpha && e.w == w && e.d1 == d1 && mine == lens)
            fun _ => s!"example {i}: lean c {e.c} row {e.row} fam {e.family} lens {mine} / python c {c} row {row} fam {fam} lens {lens}"
          t ← t.check "B.E indexOfRow" (V.indexOfRow row == some i) fun _ => s!"row {row} → {V.indexOfRow row}, want {i}"
          let mineSp := S.get? c
          let wantSp := sp.bind (fun x => (Json.parse x).toOption)
          t ← t.check "B.E split" (mineSp == wantSp) fun _ => s!"c {c}: lean {mineSp.map (·.compress)} python {sp}"
          t ← t.check "B.E consts name" (T.name? c == nm) fun _ => s!"c {c}: lean {T.name? c} python {nm}"
      | _, _, _, _, _, _, _, _, _, _ => unparsed := unparsed + 1
    | ["S", i, st, fam, ids, holes, slots, sent, lean, disp, err] =>
      match i.toNat?, fam.toNat?, ints ids, ints holes, unhex sent, unhex lean, unhex disp, unhex err with
      | some i, some fam, some ids, some holes, some sent, some lean, some disp, some _err =>
        let some e := V.exampleAt i | do t ← t.no "B.S stream ids" s!"example {i} missing"; continue
        let (myIds, myHoles) := if st == "t" then (e.target, e.targetHoles) else (e.proof, e.proofHoles)
        t ← t.check "B.S stream ids+holes (reader)" (myIds == ids && myHoles == holes)
          fun _ => s!"example {i} {st}: ids differ"
        let wantSlots := if slots == "-" then none else nats slots
        let gotSlots := (A.nameSlots ids).toOption
        t ← t.check "B.S name_slots" (gotSlots == wantSlots || (wantSlots.isNone && lean.isNone))
          fun _ => s!"example {i} {st}: lean {gotSlots} python {slots}"
        if fam == 0 then
          let gotSent := (A.sentinelText ids (gotSlots.getD #[]).size).toOption
          t ← t.check "B.S sentinel decode" (gotSent == sent || lean.isNone)
            fun _ => s!"example {i} {st}: lean {showO gotSent} python {showO sent}"
        let k := if fam == 1 then "term" else "print"
        let gotL := ((A.decodeStream ids holes T.name? fam .lean (some e.c)).toOption).map (·.text)
        t ← t.check s!"B.S text lean-mode ({k})" (gotL == lean)
          fun _ => s!"example {i} {st}: lean {showO gotL} python {showO lean}"
        let gotD := ((A.decodeStream ids holes T.name? fam .display (some e.c)).toOption).map (·.text)
        t ← t.check s!"B.S text display-mode ({k})" (gotD == disp)
          fun _ => s!"example {i} {st}: lean {showO gotD} python {showO disp}"
      | _, _, _, _, _, _, _, _ => unparsed := unparsed + 1
    | ["U", c, pos, role, fam, ncomp, comp, vlen, vh, segs, texts] =>
      match c.toNat?, pos.toNat?, role.toNat?, fam.toNat?, ncomp.toInt?, comp.toNat?, vlen.toNat?, ints vh, nats segs with
      | some c, some pos, some role, some fam, some ncomp, some comp, some vlen, some vh, some segs =>
        match V.universeOf c with
        | none => t ← t.no "B.U universe entry" s!"constant {c} not in the universe"
        | some u =>
          let mySegs := u.segs.foldl (fun a (s, e, h, f, k) => a ++ #[s, e, h, f, k]) #[]
          t ← t.check "B.U universe entry" (u.pos == pos && u.role == role && u.family == fam &&
              u.ncomp == ncomp && u.comp == comp && u.view.size == vlen && u.viewHoles == vh && mySegs == segs)
            fun _ => s!"c {c}: lean pos {u.pos} role {u.role} segs {mySegs} / python pos {pos} role {role} segs {segs}"
          let want := if texts == "_" then #[] else (texts.splitOn ";").toArray.map unhex
          for q in [0:u.segs.size] do
            let (s0, e0, h0, f0, k0) := u.segs[q]!
            let seg := u.view.extract s0 e0
            let nh := (seg.filter (· == -1)).size
            let got := ((A.decodeStream seg (u.viewHoles.extract h0 (h0 + nh)) T.name? f0 .lean (some k0)).toOption).map (·.text)
            let w := (want[q]?).getD none
            t ← t.check s!"B.U segment text ({if f0 == 1 then "term" else "print"})" (some got == w)
              fun _ => s!"c {c} segment {q}: lean {showO got} python {repr (w.map showO)}"
      | _, _, _, _, _, _, _, _, _ => unparsed := unparsed + 1
    | _ => unparsed := unparsed + 1
  return (t, unparsed)

def main (args : List String) : IO UInt32 := do
  let dump := args.getD 0 "/data/scmd/scratch/lp2-evidence/decode/dump.tsv"
  let pyd := args.getD 1 "/data/scmd/explorer/decode-evidence/py_dump.tsv"
  let viewDir := args.getD 2 "/data/scmd/shards/corpus_v6_ml_view"
  let t0 ← IO.monoMsNow
  let V ← View.load viewDir
  let A ← Artifact.forView viewDir
  IO.println s!"view {viewDir}: {V.n} examples, {V.nUniverse} universe entries; tokenizer {A.dir} ({A.tokenizerId.take 16}…, V = {A.V}, self {A.selfId})"
  let T ← V.consts
  let S ← V.splits
  IO.println s!"  consts.jsonl {T.size} constants, splits {S.cs.size} assignments ({S.values.size} distinct); loaded in {(← IO.monoMsNow) - t0} ms"
  let (tA, uA) ← if dump == "-" then pure ({}, 0) else partA A T dump
  if dump != "-" then
    IO.println s!"Part A {dump}: {uA} unparsed"
    tA.report
  let (tB, uB) ← partB A V T S pyd {}
  IO.println s!"Part B {pyd}: {uB} unparsed"
  tB.report
  let bad := tA.nBad + tB.nBad + uA + uB
  IO.println s!"{if bad == 0 then "AGREE" else "DISAGREE"}: {bad} mismatches or unparsed; {(← IO.monoMsNow) - t0} ms"
  return (if bad == 0 then 0 else 1)

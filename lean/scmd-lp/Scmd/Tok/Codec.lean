import Core.Core
import Scmd.Tok.Fit

/-!
# Tok.Codec — the Python encode/decode as an External, linked to `Scmd.Tok.Tokenizer`

`Scmd.Tok.Tokenizer` is the interface the pipeline holds the cst2k tokenizer to; the merges are not
reimplemented, so the tokenizer is a parameter. What talks to the world is the Python `Cst2k`
(`scmd/tok/cst/tokenizer.py:140-295`), and the one command that runs encode and decode over a whole
population and reports what came back is the certification pass (`~/LeanDLLM-v6`, `47b70ba`):

```
tools/measure/cst2k_release.py measure --db R --artifact A --census C --out O
                                       [--fit-text X] [--term-streams S] [--view-splits P] [--workers N] [--limit N]
```
src: tools/measure/cst2k_release.py:955-1027 (`cmd_measure`), :795-833 (`_measure_one`: `ids, holes =
tok.encode(sym)`, `rt = tok.decode(ids, sym.hole_text) == text`), :1067-1116 (`MeasureAcc`), :1295-1304.

It writes `O/texts.jsonl` (one record per text: its stream, split, refusal `r` or round trip `rt`, `unk`)
and `O/measurements.json` (the `[S43e]` rows). `Scmd.Tok.Observable` reads either back into a
`MeasureObs` (the counts). The model predicts those counts from the tokenizer interface over the
population the release holds: **the round trip is the predicted observation** — under
`Tokenizer.RoundTripOn`, every text the tokenizer encodes decodes back (`nRoundTrip = nEncoded`), and
under `Tokenizer.NoUnk` no `<unk>` is emitted.

The population (each text with the names its holes are filled with, `sym.hole_text`) is the External's
own data, read from the release; it is an explicit model parameter, not an input. No Mathlib and no
`import Lean`.
-/

namespace Scmd.Tok.Codec
open Scmd.Geometry

/-! ## The tokenizer clauses the measurement observes -/

/-- One text of the population: its text and the names its holes are filled with (`sym.hole_text`). -/
abbrev Text := String × List String

/-- **The round trip over a population**: every text the tokenizer does not refuse decodes, its holes
filled with their names, back to itself. src: tools/measure/cst2k_release.py:810 (`rt`) -/
def _root_.Scmd.Tok.Tokenizer.RoundTripOn (T : Tokenizer) (pop : List Text) : Prop :=
  ∀ p ∈ pop, ∀ ids, T.encode p.1 = some ids → T.decodeFilled ids p.2 = some p.1

/-- No encoding emits `<unk>` (Article 6: a symbol outside the base refuses its text instead). -/
def _root_.Scmd.Tok.Tokenizer.NoUnk (T : Tokenizer) : Prop :=
  ∀ x ids, T.encode x = some ids → unkId ∉ ids

/-- One text's round trip, as the measure records it: refused, or whether it came back. -/
def rtOf (T : Tokenizer) (p : Text) : Option Bool :=
  (T.encode p.1).map (fun ids => decide (T.decodeFilled ids p.2 = some p.1))

/-- One text's `<unk>` count (`unk`). -/
def unkOf (T : Tokenizer) (p : Text) : Nat :=
  match T.encode p.1 with
  | some ids => ids.count unkId
  | none => 0

/-! ## What is sent and what comes back -/

/-- `measure`'s argv values. -/
structure MeasureArgs where
  db : String
  artifact : String
  census : String
  out : String
  fitText : String
  termStreams : Option String
  viewSplits : Option String
  workers : Nat
  limit : Nat
  deriving Repr, DecidableEq

inductive Input
  | measure (a : MeasureArgs)
  /-- `cat` of a file `measure` wrote (`texts.jsonl` or `measurements.json`). -/
  | readBack (path : String)
  deriving Repr, DecidableEq

private def opt (flag : String) : Option String → List String
  | some v => [flag, v]
  | none => []

/-- The argv. src: tools/measure/cst2k_release.py:1295-1304 -/
def Input.argv : Input → List String
  | .measure a =>
    ["python", "tools/measure/cst2k_release.py", "measure", "--db", a.db, "--artifact", a.artifact, "--census",
     a.census, "--out", a.out, "--workers", toString a.workers, "--limit", toString a.limit] ++
      (if a.fitText.isEmpty then [] else ["--fit-text", a.fitText]) ++ opt "--term-streams" a.termStreams ++
      opt "--view-splits" a.viewSplits
  | .readBack p => ["cat", p]

/-- What a measurement gives back: the counts `MeasureAcc` keeps. `tokenizerId` is
`measurements.json`'s (`none` when read off `texts.jsonl`, which does not carry it). -/
structure MeasureObs where
  tokenizerId : Option String
  nTexts : Nat
  nEncoded : Nat
  nRoundTrip : Nat
  unk : Nat
  deriving Repr, DecidableEq

abbrev surface : Core.Surface := { Input := Input, Obs := Option MeasureObs }

/-- The actuator: `cst2k_release.py measure`, and `cat`, over `exec`. -/
def actuator : Core.Actuator surface where
  id := "tools/measure/cst2k_release.py measure"
  channel := .exec
  admits := fun
    | .measure a => decide (0 < a.workers)
    | .readBack _ => true

/-! ## The model -/

/-- The counts `T` gives over `pop`. -/
def predictCounts (T : Tokenizer) (pop : List Text) : MeasureObs where
  tokenizerId := some T.id
  nTexts := pop.length
  nEncoded := (pop.filter (fun p => (T.encode p.1).isSome)).length
  nRoundTrip := (pop.filter (fun p => rtOf T p = some true)).length
  unk := (pop.map (unkOf T)).sum

/-- Within tolerance: the same counts, and the same tokenizer id wherever the file states one. -/
def near (p o : Option MeasureObs) : Bool :=
  match p, o with
  | some p, some o =>
    p.nTexts == o.nTexts && p.nEncoded == o.nEncoded && p.nRoundTrip == o.nRoundTrip && p.unk == o.unk &&
      (match o.tokenizerId with | none => true | some t => some t == p.tokenizerId)
  | none, none => true
  | _, _ => false

/-- The measure's model, for tokenizer `T` over population `pop` (the release's texts the measure reads,
with `--limit 0`). A read-back of `texts.jsonl` or `measurements.json` under `out` predicts the same counts. -/
def model (T : Tokenizer) (pop : List Text) : Core.Model surface where
  MState := Unit
  predict := fun _ _ => some (predictCounts T pop)
  next := fun _ _ => ()
  near := fun _ p o => near p o

/-- The domain: a whole measurement (`--limit 0`) of the gen-1 artifact on the gen-1 release, and the
read-back of what it wrote under `out`. -/
def domain (out : String) : Core.Domain surface := fun
  | .measure a => decide (0 < a.workers ∧ a.limit = 0 ∧ a.artifact = Fit.artifactDir ∧ a.db = Fit.gen1Release ∧
      a.out = out)
  | .readBack p => decide (p = out ++ "/texts.jsonl" ∨ p = out ++ "/measurements.json")

/-- **The codec's law**: the Python `Cst2k` behaves on the release's population as the interface `T` does.
A PREMISE (`Core.Link`), never an axiom. It is what ties `Scmd.Tok.Tokenizer` to the code the view build
and every draw run. -/
def CodecLink (T : Tokenizer) (pop : List Text) (out : String) (E : Core.External surface) : Prop :=
  Core.Link E (model T pop) (domain out) (fun _ _ => True)

/-! ## The round trip is the prediction -/

theorem rtOf_true_of_roundTripOn {T : Tokenizer} {pop : List Text} (h : T.RoundTripOn pop) :
    ∀ p ∈ pop, (T.encode p.1).isSome = true → rtOf T p = some true := by
  intro p hp he
  obtain ⟨ids, hids⟩ := Option.isSome_iff_exists.mp he
  simp only [rtOf, hids, Option.map_some, h p hp ids hids, decide_true]

/-- **Under the round-trip clause the model predicts a perfect round trip**: every encoded text comes back. -/
theorem predict_roundTrip {T : Tokenizer} {pop : List Text} (h : T.RoundTripOn pop) :
    (predictCounts T pop).nRoundTrip = (predictCounts T pop).nEncoded := by
  simp only [predictCounts]
  congr 1
  apply List.filter_congr
  intro p hp
  cases he : (T.encode p.1).isSome
  · cases h' : (T.encode p.1) with
    | none => simp [rtOf, h']
    | some ids => simp [h'] at he
  · simp [rtOf_true_of_roundTripOn h p hp he]

theorem unkOf_zero {T : Tokenizer} (h : T.NoUnk) (p : Text) : unkOf T p = 0 := by
  unfold unkOf
  cases he : T.encode p.1 with
  | none => rfl
  | some ids => exact List.count_eq_zero.mpr (h _ _ he)

/-- Under `NoUnk` the model predicts no `<unk>`. -/
theorem predict_noUnk {T : Tokenizer} {pop : List Text} (h : T.NoUnk) : (predictCounts T pop).unk = 0 := by
  simp only [predictCounts]
  induction pop with
  | nil => rfl
  | cons p ps ih => simp only [List.map_cons, List.sum_cons, unkOf_zero h, ih]

/-- **Transfer**: under the law, the round-trip clause and `NoUnk`, a whole measurement's counts show a
perfect round trip and no `<unk>` — `v5e.cst2k_round_trip_frac = 1` and `v5e.cst2k_unk = 0`. -/
theorem measure_real {T : Tokenizer} {pop : List Text} {out : String} {E : Core.External surface}
    (hL : CodecLink T pop out E) (hrt : T.RoundTripOn pop) (hunk : T.NoUnk) {s s' : E.State} {i : Input}
    {o : Option MeasureObs} (hD : domain out i = true) (hstep : E.step s i o s') :
    ∃ x, o = some x ∧ x.nRoundTrip = x.nEncoded ∧ x.unk = 0 := by
  have ⟨hn, _⟩ := hL s () i o s' hD trivial hstep
  cases o with
  | none => simp [model, near] at hn
  | some x =>
    simp only [model, near, Bool.and_eq_true, beq_iff_eq] at hn
    obtain ⟨⟨⟨⟨_, h2⟩, h3⟩, h4⟩, _⟩ := hn
    refine ⟨x, rfl, ?_, ?_⟩
    · rw [← h3, ← h2]; exact predict_roundTrip hrt
    · rw [← h4]; exact predict_noUnk hunk

end Scmd.Tok.Codec

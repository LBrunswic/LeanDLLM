import Lean.Data.Json

/-! # Explore.Api.Json — small JSON helpers shared by every endpoint

Readers that never throw (`str?`, `nat?`, …: a missing or mistyped field is `none`), builders, and the
error envelope `{"error": msg}` every endpoint answers with on a 4xx/5xx. -/

open Lean

namespace Explore.Api

/-- A field of an object, `none` when absent or `null`. -/
def field? (j : Json) (k : String) : Option Json :=
  match j.getObjVal? k with
  | .ok .null => none
  | .ok v => some v
  | .error _ => none

def str? (j : Json) (k : String) : Option String := (field? j k).bind fun v => v.getStr?.toOption
def nat? (j : Json) (k : String) : Option Nat := (field? j k).bind fun v => v.getNat?.toOption
def int? (j : Json) (k : String) : Option Int := (field? j k).bind fun v => v.getInt?.toOption
def bool? (j : Json) (k : String) : Option Bool := (field? j k).bind fun v => v.getBool?.toOption
def arr? (j : Json) (k : String) : Option (Array Json) := (field? j k).bind fun v => v.getArr?.toOption
def arrD (j : Json) (k : String) : Array Json := (arr? j k).getD #[]

def strD (j : Json) (k d : String) : String := (str? j k).getD d

/-- An optional value as JSON (`none` ↦ `null`). -/
def optJ {α} [ToJson α] : Option α → Json
  | some a => toJson a
  | none => .null

def jstr (s : String) : Json := .str s
def jnat (n : Nat) : Json := .num (n : JsonNumber)
def jint (n : Int) : Json := .num (JsonNumber.fromInt n)
def jbool (b : Bool) : Json := .bool b

/-- A float as JSON, rounded to 6 decimals (NaN/inf ↦ `null`). -/
def jfloat (x : Float) : Json :=
  if x.isNaN || x.isInf then .null
  else
    let m := (x * 1000000.0).round
    match JsonNumber.fromFloat? (m / 1000000.0) with
    | .inr n => .num n
    | .inl _ => .null

def jarr (xs : Array Json) : Json := .arr xs

/-- The error envelope. -/
def errJ (msg : String) : Json := Json.mkObj [("error", .str msg)]

/-- Merge two objects (the right one wins). -/
def merge (a b : Json) : Json := a.mergeObj b

/-- Set a field of an object. -/
def setF (j : Json) (k : String) (v : Json) : Json := j.setObjVal! k v

/-- Elapsed milliseconds since `t0` (`IO.monoMsNow`). -/
def msSince (t0 : Nat) : IO Nat := do return (← IO.monoMsNow) - t0

/-- Parse a natural number from a decimal string. -/
def parseNat? (s : String) : Option Nat := s.trimAscii.toString.toNat?

end Explore.Api

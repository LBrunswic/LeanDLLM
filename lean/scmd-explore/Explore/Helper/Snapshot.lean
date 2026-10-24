import Lean.Data.Json
import ScmdReal.Pipeline

/-! # Explore.Helper.Snapshot — the surface's registers, as a JSON snapshot for `/api/status`

`ScmdReal.Pipeline` imports Mathlib, so linking it into the server would link Mathlib's object code. Instead
this script is run once (at build time, or whenever the surface moves) by the interpreter over the built
`.olean`s and its output is served:

    lake env lean --run Explore/Helper/Snapshot.lean > /data/scmd/explorer/surface.json

What it prints is COMPUTED from the registers (`chainClaims`, `ScmdReal.Tree.laneClaims`, `offChainClaims`,
`Evidence.chainEvidence {}` / `laneEvidence {}` / `populationEvidence {}` / `depsRemovedEvidence {}` with their
replayed statuses, `closedClaims`, `refutedClaims`, `premises` with `premiseStatus`), never written by hand.
The headline's tier is `open` by `ScmdReal.Pipeline.headline_open_now`, which is cited, not re-derived. -/

open Lean ScmdReal.Pipeline

def statusStr : Core.Status → String
  | .corroborated => "corroborated" | .untested => "untested" | .refuted => "refuted"

def evJ (e : Evidence.EvidenceClaim) : Json :=
  Json.mkObj [("name", .str e.claim.name), ("link", .str e.link), ("status", .str (statusStr e.status)),
    ("transfer", match e.transfer with | some t => .str t.name | none => .null), ("smoke", .str e.smoke),
    ("log", .str e.log), ("note", .str e.note)]

def main : IO Unit := do
  let openJ : Array Json :=
    (chainClaims.map fun c => Json.mkObj [("name", .str c.name), ("where", .str "chain")]).toArray ++
    (ScmdReal.Tree.openClaimNames.map fun n => Json.mkObj [("name", .str n), ("where", .str "lane (A4)")]).toArray ++
    (offChainClaims.map fun (c, why) => Json.mkObj [("name", .str c.name), ("where", .str "off-chain"), ("note", .str why)]).toArray
  let ev : List Evidence.EvidenceClaim :=
    Evidence.chainEvidence {} ++ Evidence.laneEvidence {} ++ [Evidence.populationEvidence {}, Evidence.depsRemovedEvidence {}]
  let closed := closedClaims.map fun c =>
    Json.mkObj [("name", .str c.claim.name), ("proof", .str c.proof.name), ("premises", .arr (c.premises.map Json.str).toArray),
      ("note", .str c.note)]
  let refuted := refutedClaims.map fun c =>
    Json.mkObj [("name", .str c.claim.name), ("refutation", .str c.refutation.name), ("replaced_by", .str c.replacedBy),
      ("note", .str c.note)]
  let prem := premises.map fun p =>
    Json.mkObj [("name", .str p.decl.name), ("ruling", .str p.ruling), ("status", .str (statusStr (premiseStatus p))),
      ("on_chain", .bool ((chainPremises.map (·.decl.name)).contains p.decl.name))]
  let out := Json.mkObj [
    ("format", .str "scmd-explore-surface/1"),
    ("source", .str "ScmdReal.Pipeline (chainClaims, ScmdReal.Tree.laneClaims, offChainClaims, Evidence.*, closedClaims, refutedClaims, premises)"),
    ("registers", Json.mkObj [
      ("open", .arr openJ), ("evidenced", .arr (ev.map evJ).toArray), ("closed", .arr closed.toArray),
      ("refuted", .arr refuted.toArray), ("premises", .arr prem.toArray)]),
    ("counts", Json.mkObj [("open", (openJ.size : Nat)), ("evidenced", ev.length), ("closed", closedClaims.length),
      ("refuted", refutedClaims.length), ("premises", premises.length)]),
    ("headline", .str "open"),
    ("headline_theorem", .str "ScmdReal.Pipeline.headline_open_now"),
    ("all_claim_names", .arr (allClaimNames.map Json.str).toArray)]
  IO.println out.compress

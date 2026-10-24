import Lean.Data.Json
import Scmd.Verify
import Explore.Api.Json
import Explore.Api.Context
import Explore.Oracle.Pool
import Explore.Oracle.Refs
import Explore.Oracle.Verdict

/-! # Explore.Api.Verify — `POST /api/verify`: live Lean feedback on an edited proof

    {row, proof, mode: "syntax"|"kernel", base: "eval"|"none", arm?, ds?}
    → {verdict, reason, status, errors, goals?, refs, cites, cites_outside, tactics, axioms,
       timings: {queue_ms, load_ms, request_ms, total_ms}, model: {predicted, classified, blame, …},
       parity: {python_verdict, agree}, …}

1. The helper builds the oracle request exactly as the verifier would (`request` op: the dense-name rewrite,
   `build_request` with the family's audit mode) and names the BASE of the eval load (`base = "eval"`); the
   BASE's names come from the same load's `assemble` (slot names, core ids, the allowed set).
2. Lean decides the pre-Lean refusals (`Explore.Oracle.Live.pre`: `preLean`, the guard and the search scan).
3. Otherwise the request goes to the module's warm `scmd-oracle serve` worker (`Explore.Oracle.Pool`).
4. Lean computes the verdict from the answer (`classifyBased` with the citation check `citesOk`), maps
   errors / goals / references to proof-relative positions, and asks the helper for PYTHON's verdict on the
   same answer (`citation` op) for the parity column; the observation `(input, python verdict)` is
   classified against the model (`Core.classify`, `Core.blame`). -/

open Lean Scmd.Verify Explore.Oracle

namespace Explore.Api

def parseName (j : Json) : Option VName := nameOfJson? j

/-- The BASE of the eval load, with names, from an `assemble` answer. -/
def liveBaseOf (c : Ctx) (ds : String) (asm : Json) (targetName : Option VName) : IO LiveBase := do
  let base := (field? asm "base").getD (Json.mkObj [])
  let slots := arrD asm "slots"
  let slotIds := slots.filterMap (nat? · "c")
  let slotNames : Array VName := slots.filterMap fun s => (str? s "name").map nameOfString
  let core := (field? asm "core").getD (Json.mkObj [])
  let coreIds := (arrD core "ids").filterMap (·.getNat?.toOption)
  let coreNames : Array VName := (← c.backends.namesOf ds coreIds).filterMap id
  let allowed := (arrD base "allowed").filterMap (·.getStr?.toOption) |>.map nameOfString
  let allowed := match targetName with
    | some t => allowed.push t
    | none => allowed
  return { digest := strD base "digest" "", slots := slotIds.toList, core := coreIds.toList,
           shown := (slotNames ++ coreNames).toList, allowed := (allowed ++ slotNames ++ coreNames).toList }

def tacJ (t : TacRow) : Json :=
  Json.mkObj [("s", jnat t.s), ("e", jnat t.e), ("kind", .str t.kind), ("text", .str t.text)]

def dedup (xs : List String) : List String := xs.foldl (fun acc x => if acc.contains x then acc else acc ++ [x]) []

/-- Map one syntax-mode error to proof-relative coordinates. -/
def errorJ (rd : Reading) (e : Json) : Json :=
  let pos := match nat? e "s" with
    | some b => rd.pos b
    | none => Json.mkObj [("line", .null), ("col", .null)]
  (Json.mkObj [("s", (field? e "s").getD .null), ("text", (field? e "text").getD .null),
     ("cls", (field? e "cls").getD .null), ("n_goals", (field? e "n_goals").getD .null),
     ("src_line", (field? e "line").getD .null), ("src_col", (field? e "col").getD .null)]).mergeObj pos

def goalJ (rd : Reading) (g : Json) : Json :=
  let s := (nat? g "s").getD 0
  let e := (nat? g "e").getD 0
  let ps := rd.pos s
  let pe := rd.pos e
  Json.mkObj [("kind", (field? g "k").getD .null), ("orig", (field? g "orig").getD .null),
    ("start", ps), ("stop", pe), ("before", (field? g "before").getD (.arr #[])),
    ("after", (field? g "after").getD (.arr #[])), ("pp_error", (field? g "pp_error").getD .null)]

/-- `POST /api/verify`. -/
def verify (c : Ctx) (body : Json) : IO Ans := do
  let t0 ← IO.monoMsNow
  let some row := nat? body "row" | return .error (400, "row: a release row (natural number)")
  let some proof := str? body "proof" | return .error (400, "proof: the candidate proof text (with its separator, e.g. ':= by …')")
  let mode := strD body "mode" "syntax"
  if mode != "syntax" && mode != "kernel" then return .error (400, "mode: syntax or kernel")
  let baseMode := strD body "base" "eval"
  if baseMode != "eval" && baseMode != "none" then return .error (400, "base: eval or none")
  let arm := str? body "arm"
  let dsIn := strD body "ds" c.defaultDs
  let hds := helperDs dsIn arm
  let mut notes : Array Json := #[]
  -- 1. the request, as the verifier builds it
  let reqParams (b : String) : Json := Json.mkObj ([("row", jnat row), ("text", .str proof), ("mode", .str mode),
      ("base", .str b), ("roundtrip", .bool false), ("goals", .str (strD body "goals" "orig"))] ++
      (match arm with | some a => [("arm", .str a)] | none => []))
  let tH ← IO.monoMsNow
  let mut baseMode := baseMode
  let mut rq ← c.callHelper hds "request" (reqParams baseMode)
  if let .error (_, e) := rq then
    if baseMode == "eval" && ((e.splitOn "not in the view").length > 1 || (e.splitOn "no BASE").length > 1) then
      notes := notes.push (.str s!"base=eval impossible ({e}); checked with base=none (no citation check)")
      baseMode := "none"
      rq ← c.callHelper hds "request" (reqParams "none")
  let R ← match rq with
    | .ok r => pure r
    | .error e => return .error e
  let helperMs := (← IO.monoMsNow) - tH
  let tgtJ := (field? R "target").getD (Json.mkObj [])
  let target : Target := { key := strD tgtJ "key" "", constId := (nat? tgtJ "c").getD 0, module := strD tgtJ "module" "" }
  let targetName := (field? tgtJ "parts").bind parseName
  let sent := strD R "sent" proof
  let denseMode := match (field? R "dense").bind (str? · "mode") with
    | some "derive" => DenseMode.derive
    | _ => DenseMode.reject
  -- the BASE's names, from the eval load
  let binfo := (field? R "base").getD (Json.mkObj [])
  let based := strD binfo "mode" "none" == "eval"
  let mut lbase : Option LiveBase := none
  let mut asmMs := 0
  if based then
    let tA ← IO.monoMsNow
    let armA := strD binfo "arm" (arm.getD "")
    let key := s!"{hds}|{armA}|{row}|{strD binfo "load_seed" "20261004"}|{(nat? binfo "load_epoch").getD 0}"
    let asm ← match ← c.asmCached key with
      | some j => pure (Except.ok j)
      | none =>
        let p := Json.mkObj ([("row", jnat row), ("texts", .bool false), ("collated", .bool false),
          ("core_ids", .bool true), ("allowed", .bool true), ("epoch", (field? binfo "load_epoch").getD (jnat 0))] ++
          (match field? binfo "load_seed" with | some s => [("seed", s)] | none => []) ++
          (if armA.isEmpty then [] else [("arm", .str armA)]))
        let r ← c.callHelper hds "assemble" p
        if let .ok j := r then c.asmPut key j
        pure r
    match asm with
    | .ok a =>
      let lb ← liveBaseOf c hds a targetName
      lbase := some { lb with digest := strD binfo "digest" lb.digest }
      if (field? a "core_names_n").isNone then
        c.asmPut key (a.setObjVal! "core_names_n" (jnat lb.shown.length))
    | .error (_, e) => return .error (502, s!"the eval load's BASE could not be assembled: {e}")
    asmMs := (← IO.monoMsNow) - tA
  let dbId := strD ((field? R "worker").getD .null) "database_id" ""
  let live : Live := { target, text := proof, sent, base := lbase, release := strD body "release" "explorer",
                       databaseId := if dbId.isEmpty then "explorer" else dbId, dense := denseMode }
  let pyRefused := (field? R "refused").bind (str? · "verdict")
  -- 2. before Lean
  if let some (v, why) := live.pre then
    let tot := (← IO.monoMsNow) - t0
    return .ok <| Json.mkObj [("verdict", .str v.name), ("reason", .str why), ("status", .null),
      ("stage", .str "pre_lean"), ("errors", .arr #[]), ("refs", .arr #[]), ("cites", .arr #[]),
      ("cites_outside", .arr #[]), ("tactics", .arr #[]), ("axioms", .null),
      ("timings", Json.mkObj [("queue_ms", jnat 0), ("load_ms", jnat 0), ("request_ms", jnat 0),
        ("helper_ms", jnat helperMs), ("assemble_ms", jnat asmMs), ("total_ms", jnat tot)]),
      ("model", modelJson live v ((pyRefused.bind Verdict.ofName?).orElse fun _ => some .unverified)),
      ("parity", Json.mkObj [("python_verdict", optJ pyRefused), ("agree", .bool (pyRefused == some v.name)),
        ("source", .str "helper request op: pre (text_guard, search_token, too_heavy)")]),
      ("target", tgtJ), ("sent", .str sent), ("base", binfo), ("notes", .arr notes), ("mode", .str mode)]
  -- 3. the oracle
  let wreq := match field? R "worker_request_line" with
    | some w => w
    | none => (field? R "request").getD (Json.mkObj [])
  let key := workerKey hds target.module
  if !(key.startsWith "v6:") then
    -- a dataset whose workers resolve.py does not know: the helper's own worker description
    if let some w := field? R "worker" then
      let argv0 := (arrD w "argv").filterMap (·.getStr?.toOption)
      if argv0.size ≥ 4 then
        let argv := #[argv0[0]!, "serve", argv0[2]!, argv0[3]!]
        let setE := match field? w "env_set" with
          | some (.obj kvs) => kvs.toArray.filterMap fun ⟨k, v⟩ => (v.getStr?.toOption).map fun s => (k, some s)
          | _ => #[]
        let unsetE := (arrD w "env_unset").filterMap fun k => (k.getStr?.toOption).map fun s => (s, (none : Option String))
        c.pool.setResolved key { argv, envDelta := unsetE ++ setE, cwd := str? w "cwd" }
  let ans ← c.pool.request key target.module wreq
  -- syntax mode does not carry the oracle audit's `axioms` (the probe's extra fields replace them): when the
  -- audit was asked for and an accepted status came back without them, ask the same worker in kernel mode
  let mut res := ans.result
  let mut auditNote : Option String := none
  if mode == "syntax" && (bool? wreq "audit").getD false && (field? res "axioms").isNone &&
      acceptedStatuses.contains (strD res "status" "") then
    let kreq := (wreq.setObjVal! "mode" (.str "kernel"))
    let a2 ← c.pool.request key target.module kreq
    match field? a2.result "axioms" with
    | some ax =>
      res := res.setObjVal! "axioms" ax
      auditNote := some s!"axioms from a kernel-mode re-check ({a2.requestMs} ms): syntax mode does not return them"
    | none => auditNote := some s!"the kernel-mode re-check returned no axioms either (status {strD a2.result "status" "?"})"
  if let some n := auditNote then notes := notes.push (.str n)
  let rd := Explore.Oracle.read res sent
  let (v, cr) := live.afterOracle rd
  let reason := reasonOf v rd cr
  -- 4. Python's verdict on the same answer
  let tP ← IO.monoMsNow
  let pyP := Json.mkObj ([("row", jnat row), ("oracle_response", res), ("text", .str sent), ("base", .str baseMode)] ++
      (match arm with | some a => [("arm", .str a)] | none => []))
  let py ← c.callHelper hds "citation" pyP
  let parityMs := (← IO.monoMsNow) - tP
  let pyV := match py with
    | .ok j => str? j "verdict"
    | .error _ => none
  -- references, for display
  let shown := (lbase.map (·.shown)).getD []
  let allowed := (lbase.map (·.allowed)).getD []
  let refsU := rd.refs.foldl (fun (acc : Array RefRow) r =>
    if acc.any (fun x => x.s == r.s && x.e == r.e && x.name == r.name && x.kind == r.kind) then acc else acc.push r) #[]
  let refs := refsU.map fun r =>
    let nm := r.name.map display
    let inside : Json := match r.name, lbase with
      | some n, some _ =>
        if r.denoting then .bool (refOk explorerClass shown allowed { name := n, start := r.bs, stop := r.be, kind := r.kind })
        else .null
      | _, _ => .null
    Json.mkObj [("s", jnat r.s), ("e", jnat r.e), ("text", .str r.text), ("name", optJ nm), ("prov", .str r.prov),
      ("syntax_kind", .str r.stxKind), ("kind", optJ r.kind), ("denoting", .bool r.denoting),
      ("internal", match r.name with | some n => .bool (isInternal explorerClass n) | none => .null),
      ("tactic", .str r.tactic), ("inside_base", inside)]
  let cites := dedup ((rd.refs.filter (·.denoting)).toList.filterMap (fun r => r.name.map display))
  let outside := dedup ((cr.map (·.outside)).getD [] |>.map display)
  -- kernel mode answers carry the failure as `detail` only, with no position: for a non-accepted answer, ask
  -- the same worker the same request in syntax mode, for DISPLAY (positioned errors and goals). The verdict
  -- above is still the kernel answer's; the note records that the positions come from the re-check.
  let mut posRes := res
  let mut posRd := rd
  if mode == "kernel" && (arr? res "errors").isNone && !ans.timedOut &&
      !acceptedStatuses.contains rd.status && rd.status != "" then
    let sreq := (wreq.setObjVal! "mode" (.str "syntax")).setObjVal! "goals" (.str (strD body "goals" "orig"))
    let a3 ← c.pool.request key target.module sreq
    if (arr? a3.result "errors").isSome then
      posRes := a3.result
      posRd := Explore.Oracle.read a3.result sent
      notes := notes.push (.str s!"error positions and goals from a syntax-mode re-check ({a3.requestMs} ms, status {strD a3.result "status" "?"}); the verdict is the kernel answer's")
  if (arr? res "errors").isNone then
    if let some es := arr? posRes "errors" then
      res := (res.setObjVal! "errors" (.arr es)).setObjVal! "goals" (((arr? posRes "goals").map Json.arr).getD .null)
  let rd := if (arr? posRes "errors").isSome then posRd else rd
  let errors : Array Json :=
    match arr? res "errors" with
    | some es => es.map (errorJ rd)
    | none =>
      if rd.status == "elab_error" || (rd.status != "" && !acceptedStatuses.contains rd.status && !rd.detail.isEmpty) then
        #[Json.mkObj [("line", .null), ("col", .null), ("text", .str rd.detail), ("cls", .str rd.status)]]
      else #[]
  let goals := (arr? res "goals").map (·.map (goalJ rd))
  let tot := (← IO.monoMsNow) - t0
  let pyNote := match py with
    | .ok _ => Json.null
    | .error (_, e) => .str e
  return .ok <| Json.mkObj [
    ("verdict", .str v.name), ("reason", .str reason), ("status", .str rd.status), ("detail", .str rd.detail),
    ("stage", .str (if ans.timedOut then "timeout" else "oracle")),
    ("errors", .arr errors), ("goals", match goals with | some g => .arr g | none => .null),
    ("holes", (field? res "holes").getD .null),
    ("refs", .arr refs), ("cites", .arr (cites.map Json.str).toArray), ("cites_outside", .arr (outside.map Json.str).toArray),
    ("search_tactic", optJ rd.search),
    ("tactics", .arr (rd.tactics.map tacJ)), ("axioms", match rd.axioms with | some a => .arr (a.map Json.str).toArray | none => .null),
    ("timings", Json.mkObj [("queue_ms", jnat ans.queueMs), ("load_ms", jnat ans.loadMs), ("request_ms", jnat ans.requestMs),
      ("oracle_request_ms", (field? res "request_ms").getD .null), ("elab_ms", (field? res "elab_ms").getD .null),
      ("helper_ms", jnat helperMs), ("assemble_ms", jnat asmMs), ("parity_ms", jnat parityMs), ("total_ms", jnat tot)]),
    ("model", modelJson live v ((pyV.bind Verdict.ofName?))),
    ("parity", Json.mkObj [("python_verdict", optJ pyV), ("agree", match pyV with | some p => .bool (p == v.name) | none => .null),
      ("python_reason", match py with | .ok j => (field? j "reason").getD .null | .error _ => .null),
      ("python_cites_outside", match py with | .ok j => ((field? j "citations").bind (field? · "cites_outside")).getD .null | .error _ => .null),
      ("error", pyNote)]),
    ("target", tgtJ), ("sent", .str sent), ("proof_sha", (field? R "proof_sha").getD .null), ("base", binfo),
    ("base_names", Json.mkObj [("shown", jnat shown.length), ("allowed", jnat allowed.length)]),
    ("printed", (field? res "printed").getD .null),
    ("worker", ans.worker), ("module", .str target.module), ("mode", .str mode), ("notes", .arr notes)]

end Explore.Api

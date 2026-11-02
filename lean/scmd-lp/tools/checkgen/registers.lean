/-! ## The claim registers and the premises, checked against the environment

Every claim the package states is on exactly one register, each carrying the declaration itself, so a renamed or
deleted claim already breaks the build:

* **open** — `ScmdReal.Pipeline.chainClaims`, `ScmdReal.Tree.laneClaims`, `ScmdReal.Pipeline.offChainClaims`;
* **evidenced** — `ScmdReal.Pipeline.Evidence.chainEvidence`, `laneEvidence`, `depsRemovedEvidence` (each with its
  link's COMPUTED status and its transfer theorem);
* **closed** — `ScmdReal.Pipeline.closedClaims` (each with its theorem);
* **refuted** — `ScmdReal.Pipeline.refutedClaims` (each with its refutation and the corrected claim);

and the **premises** (`ScmdReal.Pipeline.premises`, `ScmdReal.Tree.lanePremises`) are a register of their own. This
check adds what the elaborator cannot: every entry's `name` is its declaration's own name (claims, premises and
theorems alike); every carried theorem is a theorem; a closing theorem's type (or a definition it mentions, one level
down) mentions the claim it closes, and a refutation's type mentions the claim it refutes; a refuted claim's
replacement is an OPEN claim; a closure's premises are registered premises; no premise is a claim; and every `…Claim`
definition of `Scmd`/`ScmdReal` is on some register (a new claim cannot be silently left off). It fails (an error,
non-zero exit) on any mismatch. -/

open Lean Meta in
/-- The applications of `f` (with `n` arguments) in an expression, by structural descent bounded by `fuel`. -/
def appsOf (f : Name) (n : Nat) : Nat → Expr → Array Expr
  | 0, _ => #[]
  | fuel + 1, e =>
    let here := if e.isAppOfArity f n then #[e] else #[]
    here ++ match e with
      | .app g a => appsOf f n fuel g ++ appsOf f n fuel a
      | .mdata _ b => appsOf f n fuel b
      | .lam _ t b _ => appsOf f n fuel t ++ appsOf f n fuel b
      | .letE _ t v b _ => appsOf f n fuel t ++ appsOf f n fuel v ++ appsOf f n fuel b
      | _ => #[]

open Lean Meta in
/-- The constant an `OpenClaim.of name decl` (`@OpenClaim.of T name decl`: name at 1) or `TheoremRef.of name h`
(`@TheoremRef.of name P h`: name at 0) application carries, checked against its literal name. -/
def carried (what : String) (e : Expr) (nameIdx declIdx : Nat) : MetaM (String × Name) := do
  let args := e.getAppArgs
  let .lit (.strVal name) := (args[nameIdx]!).consumeMData | throwError m!"{what}: an entry's name is not a literal"
  let some decl := (args[declIdx]!).getAppFn.consumeMData.constName? | throwError m!"{what}: {name} carries no constant"
  unless decl.toString == name do throwError m!"{what}: entry named {name} carries {decl}"
  pure (name, decl)

open Lean Meta in
/-- The constants a theorem's type mentions, and those mentioned one definition down (a closing theorem may state
the claim through a definitional wrapper, e.g. `SlotLayoutOn`). -/
def mentions (thm : Name) : MetaM (Array Name) := do
  let env ← getEnv
  let some ci := env.find? thm | throwError m!"no constant {thm}"
  let direct := ci.type.getUsedConstants
  let mut out := direct
  for c in direct do
    if let some (.defnInfo d) := env.find? c then
      if c.getRoot == `Scmd || c.getRoot == `ScmdReal then out := out ++ d.value.getUsedConstants
  pure out

open Lean Meta in
#eval show MetaM Unit from do
  let env ← getEnv
  let val (l : Name) : MetaM Expr := do
    let some ci := env.find? l | throwError m!"no constant {l}"
    let some v := ci.value? | throwError m!"{l} has no value"
    pure v
  let isThm (n : Name) : Bool := match env.find? n with | some (.thmInfo _) => true | _ => false
  let openLists := [``ScmdReal.Pipeline.chainClaims, ``ScmdReal.Tree.laneClaims, ``ScmdReal.Pipeline.offChainClaims]
  let evLists := [``ScmdReal.Pipeline.Evidence.chainEvidence, ``ScmdReal.Pipeline.Evidence.laneEvidence,
    ``ScmdReal.Pipeline.Evidence.populationEvidence, ``ScmdReal.Pipeline.Evidence.depsRemovedEvidence]
  let premLists := [``ScmdReal.Pipeline.premises, ``ScmdReal.Tree.lanePremises]
  -- open claims
  let mut openNames : Array String := #[]
  for l in openLists do
    for e in appsOf ``ScmdReal.Pipeline.OpenClaim.of 3 10000 (← val l) do
      openNames := openNames.push (← carried l.toString e 1 2).1
  -- evidenced claims: claim, transfer theorem mentions it
  let mut evNames : Array String := #[]
  for l in evLists do
    for e in appsOf ``ScmdReal.Pipeline.Evidence.EvidenceClaim.mk 7 10000 (← val l) do
      let args := e.getAppArgs
      let some c := (appsOf ``ScmdReal.Pipeline.OpenClaim.of 3 100 args[0]!)[0]? | throwError m!"{l}: no claim"
      let (cn, cd) ← carried l.toString c 1 2
      evNames := evNames.push cn
      for t in appsOf ``ScmdReal.Pipeline.TheoremRef.of 3 100 args[2]! do
        let (_, td) ← carried l.toString t 0 2
        unless isThm td do throwError m!"{l}: {cn}'s transfer {td} is not a theorem"
        unless (← mentions td).contains cd do throwError m!"{l}: transfer {td} does not mention {cd}"
  -- closed claims: theorem mentions the claim; premises registered
  let mut premNames : Array String := #[]
  for l in premLists do
    for e in appsOf ``ScmdReal.Pipeline.OpenClaim.of 3 10000 (← val l) do
      let (pn, pd) ← carried l.toString e 1 2
      if isThm pd then throwError m!"{l}: premise {pd} is a theorem, not a statement"
      premNames := premNames.push pn
  let mut closedNames : Array String := #[]
  for e in appsOf ``ScmdReal.Pipeline.ClosedClaim.of 4 10000 (← val ``ScmdReal.Pipeline.closedClaims) do
    let args := e.getAppArgs
    let (cn, cd) ← carried "closedClaims" args[0]! 1 2
    let (_, td) ← carried "closedClaims" args[1]! 0 2
    unless isThm td do throwError m!"closedClaims: {cn}'s proof {td} is not a theorem"
    unless (← mentions td).contains cd do throwError m!"closedClaims: {td} does not mention {cd}"
    for p in appsOf ``List.cons 3 100 args[2]! do
      if let .lit (.strVal pn) := (p.getAppArgs[1]!).consumeMData then
        unless premNames.contains pn do throwError m!"closedClaims: {cn} rests on unregistered premise {pn}"
    closedNames := closedNames.push cn
  -- refuted claims: refutation mentions the claim; replacement is open, closed, or itself refuted (a chain of
  -- corrections ending on the open or closed register)
  let refutedEntries := appsOf ``ScmdReal.Pipeline.RefutedClaim.mk 4 10000 (← val ``ScmdReal.Pipeline.refutedClaims)
  let mut allRefuted : Array String := #[]
  for e in refutedEntries do
    allRefuted := allRefuted.push (← carried "refutedClaims" e.getAppArgs[0]! 1 2).1
  let mut refutedNames : Array String := #[]
  for e in refutedEntries do
    let args := e.getAppArgs
    let (cn, cd) ← carried "refutedClaims" args[0]! 1 2
    let (_, td) ← carried "refutedClaims" args[1]! 0 2
    unless isThm td do throwError m!"refutedClaims: {cn}'s refutation {td} is not a theorem"
    unless (← mentions td).contains cd do throwError m!"refutedClaims: {td} does not mention {cd}"
    let .lit (.strVal rn) := (args[2]!).consumeMData | throwError m!"refutedClaims: {cn}'s replacement is not a literal"
    unless openNames.contains rn || closedNames.contains rn || allRefuted.contains rn do
      throwError m!"refutedClaims: {cn}'s replacement {rn} is on no open, closed or refuted register"
    refutedNames := refutedNames.push cn
  -- every chain of replacements ends on the open or closed register (no cycle among the refuted)
  for e in refutedEntries do
    let mut cur := (← carried "refutedClaims" e.getAppArgs[0]! 1 2).1
    let mut steps := 0
    while allRefuted.contains cur do
      steps := steps + 1
      if steps > allRefuted.size then throwError m!"refutedClaims: a replacement cycle through {cur}"
      let some e' := refutedEntries.find? (fun x => match (x.getAppArgs[0]!).getAppArgs[1]?.map Expr.consumeMData with
        | some (.lit (.strVal n)) => n == cur | _ => false) | throwError m!"refutedClaims: lost {cur}"
      let .lit (.strVal rn) := (e'.getAppArgs[2]!).consumeMData | throwError m!"refutedClaims: non-literal replacement"
      cur := rn
    unless openNames.contains cur || closedNames.contains cur do
      throwError m!"refutedClaims: the corrections end at {cur}, which is neither open nor closed"
  let claims := openNames ++ evNames ++ closedNames ++ refutedNames
  for p in premNames do
    if claims.contains p then throwError m!"premise {p} is also listed as a claim"
  -- every …Claim definition is on a register
  let registers := openLists ++ evLists ++ premLists ++ [``ScmdReal.Pipeline.closedClaims, ``ScmdReal.Pipeline.refutedClaims]
  let mut missing : Array String := #[]
  for (n, ci) in env.constants.map₁.toList do
    if let .defnInfo _ := ci then
      if let some idx := env.getModuleIdxFor? n then
        let r := (env.header.moduleNames[idx.toNat]!).getRoot
        if (r == `Scmd || r == `ScmdReal) && !n.isInternalDetail && !isPrivateName n then
          if let .str _ s := n then
            if s.endsWith "Claim" && !registers.contains n && !claims.contains n.toString then
              missing := missing.push n.toString
  unless missing.isEmpty do throwError m!"…Claim definitions on no register: {missing.toList}"
  IO.println s!"claims: {openNames.size} open ({openNames.toList}), {evNames.size} evidenced, {closedNames.size} closed, {refutedNames.size} refuted; premises: {premNames.size} ({premNames.toList}); every name its declaration's, every …Claim on a register"

import Scmd.Evidence.DiffTextGuard
/-!
# Smoke.DiffTextGuard — replay `tools/evidence/diff_textguard.py`'s log against `textGuard` (#22)

    lake env lean --run Smoke/DiffTextGuard.lean [LOG]

Streams the log (default `Scmd.Evidence.DiffTextGuard.logPath`) line by line through the link's `parseLine`,
classifies each observation against the model (`classOf`, which is `Core.replay`'s class by `replay_map`), folds
the classes into a `Tally` and prints its status (`Tally.status`, which is `Core.status` of the classes by
`Scmd.Evidence.status_foldl`), the exact two-sided agreement (reported, not the link), and the first refuting lines.
Exit 1 unless the status is `corroborated` and every line parsed.
-/

open Scmd.Evidence Scmd.Evidence.DiffTextGuard

structure St where
  tally : Tally := Tally.zero
  bad : Nat := 0
  agree : Nat := 0
  leanOnly : Nat := 0
  shown : Nat := 0

def step (s : St) (l : String) : IO St := do
  if l.isEmpty || l.startsWith "#" then return s
  match parseLine l with
  | none => return { s with bad := s.bad + 1 }
  | some x =>
    let c := classOf x
    let lean := (Scmd.Verify.textGuard x.1).isSome
    let mut s := { s with tally := s.tally.add c,
                          agree := s.agree + (if lean == x.2.isSome then 1 else 0),
                          leanOnly := s.leanOnly + (if lean && x.2.isNone then 1 else 0) }
    if lean && x.2.isNone && s.leanOnly ≤ 5 then
      IO.println s!"  lean-only refusal (within tolerance): {repr (String.ofList (x.1.toList.take 160))} lean={repr (Scmd.Verify.textGuard x.1)}"
    if c == .refuting && s.shown < 10 then
      IO.println s!"  REFUTING: {repr x.1} python={repr x.2} lean={repr (Scmd.Verify.textGuard x.1)}"
      s := { s with shown := s.shown + 1 }
    return s

/-- Read lines until EOF; fuel is the file's byte count (every line consumes at least one byte). -/
def loop : Nat → IO.FS.Handle → St → IO St
  | 0, _, s => pure s
  | fuel + 1, h, s => do
    let l ← h.getLine
    if l.isEmpty then return s
    let l := if l.endsWith "\n" then String.ofList l.toList.dropLast else l
    loop fuel h (← step s l)

def main (args : List String) : IO Unit := do
  let path := args.headD logPath
  let size := (← System.FilePath.metadata path).byteSize.toNat
  let h ← IO.FS.Handle.mk path .read
  let r ← loop (size + 1) h {}
  let t := r.tally
  let n := t.corroborating + t.refuting + t.outOfDomain
  IO.println s!"{path}: {n} observations, {r.bad} unparsed lines"
  IO.println s!"  replay: {t.corroborating} corroborating, {t.refuting} refuting, {t.outOfDomain} out of domain"
  IO.println s!"  status: {repr t.status}"
  IO.println s!"  two-sided agreement on refusal: {r.agree}/{n}; Lean refuses where Python does not: {r.leanOnly}"
  if r.bad != 0 || t.status != .corroborated then IO.Process.exit 1

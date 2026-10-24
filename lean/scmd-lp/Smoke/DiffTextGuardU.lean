import Scmd.Evidence.DiffTextGuardU
/-!
# Smoke.DiffTextGuardU — replay #22's log against `textGuardU` at Python's classes, two-sided

    lake env lean --run Smoke/DiffTextGuardU.lean [LOG] [TABLE]

Reads the class table (default `Scmd.Evidence.DiffTextGuardU.tablePath`, written by `tools/evidence/uclass_table.py`)
into `Table.uclass`, streams the log (default `Scmd.Evidence.DiffTextGuard.logPath`) line by line through
`DiffTextGuard.parseLine`, classifies each observation against the two-sided model (`classOf`, `Core.replay`'s class
by `replay_map`), folds the classes into a `Tally` and prints its status. It also counts the texts on which the ASCII
guard and the uclass guard disagree (where the ASCII link's one-sided tolerance was doing work). Exit 1 unless the
status is `corroborated`, every line parsed and the table parsed.
-/

open Scmd.Evidence Scmd.Evidence.DiffTextGuardU

structure St where
  tally : Tally := Tally.zero
  bad : Nat := 0
  nonAscii : Nat := 0
  asciiDiffers : Nat := 0
  shown : Nat := 0

def step (U : Scmd.Verify.UClass) (T : Table) (s : St) (l : String) : IO St := do
  if l.isEmpty || l.startsWith "#" then return s
  match DiffTextGuard.parseLine l with
  | none => return { s with bad := s.bad + 1 }
  | some x =>
    let c := classOf T x
    let isAscii := Scmd.Verify.asciiText x.1
    let differs := if isAscii then false else Scmd.Verify.textGuard x.1 != Scmd.Verify.textGuardU U x.1
    let mut s := { s with tally := s.tally.add c, nonAscii := s.nonAscii + (if isAscii then 0 else 1),
                          asciiDiffers := s.asciiDiffers + (if differs then 1 else 0) }
    if c == .refuting && s.shown < 10 then
      IO.println s!"  REFUTING: {repr (String.ofList (x.1.toList.take 200))} python={repr x.2} lean={repr (Scmd.Verify.textGuardU U x.1)}"
      s := { s with shown := s.shown + 1 }
    return s

/-- Read lines until EOF; fuel is the file's byte count (every line consumes at least one byte). -/
def loop (U : Scmd.Verify.UClass) (T : Table) : Nat → IO.FS.Handle → St → IO St
  | 0, _, s => pure s
  | fuel + 1, h, s => do
    let l ← h.getLine
    if l.isEmpty then return s
    let l := if l.endsWith "\n" then String.ofList l.toList.dropLast else l
    loop U T fuel h (← step U T s l)

def main (args : List String) : IO Unit := do
  let path := args.headD DiffTextGuard.logPath
  let tpath := (args.drop 1).headD tablePath
  let some T := parseTable (← IO.FS.readFile tpath)
    | IO.println s!"{tpath}: table did not parse"; IO.Process.exit 1
  IO.println s!"{tpath}: word {T.word.size} ranges, digit {T.digit.size}, isdigit {T.isdigit.size}"
  let U := T.uclass
  let size := (← System.FilePath.metadata path).byteSize.toNat
  let h ← IO.FS.Handle.mk path .read
  let r ← loop U T (size + 1) h {}
  let t := r.tally
  let n := t.corroborating + t.refuting + t.outOfDomain
  IO.println s!"{path}: {n} observations, {r.bad} unparsed lines"
  IO.println s!"  replay (two-sided, textGuardU at Python's classes): {t.corroborating} corroborating, {t.refuting} refuting, {t.outOfDomain} out of domain"
  IO.println s!"  status: {repr t.status}"
  IO.println s!"  non-ASCII texts: {r.nonAscii}; of them, ASCII guard ≠ uclass guard: {r.asciiDiffers}"
  if r.bad != 0 || t.status != .corroborated then IO.Process.exit 1

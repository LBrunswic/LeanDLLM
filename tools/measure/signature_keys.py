"""SIGNATURE KEYS — what a theorem's type looks like once Lean tokenises it.

    python tools/measure/signature_keys.py                       # the whole cited universe
    python tools/measure/signature_keys.py --limit 4000           # a shakeout
    python tools/measure/signature_keys.py --out /tmp/keys.json

NOT A GATED MEASUREMENT. It reads `deps_v3/deps.jsonl` for the cited-premise universe and one live
`import Mathlib` REPL environment; it writes no report row and no `gates.toml` key can match it.
Requires a Lean toolchain (node1 or the laptop), not a GPU.

WHY IT EXISTS
-------------
A theorem is a typed block `A_1..A_p -> B`. Assembling a proof means choosing which block, oriented
how, plugged where — which is only a computation if a block's SIGNATURE is comparable. Lean already
answers that: `Lean/Meta/DiscrTree/Types.lean:16-24` flattens any type into a flat sequence over
seven symbols, and `simp`, `exact?` and `aesop` all index on it. `references/lean/notes/
signature-keys.md` is the note; `E-discr-tree-key-is-conclusion-only` and its two siblings are the
probes.

Three live questions this bears on:

  * **GAP-M2-002** (`reports/gaps/S17.json`, `open-escalated-to-S17`). BM25's `k1`/`b` sweep has no
    interior optimum and the gold<->hard-negative gap is NEGATIVE (-21.8217) — the hard negatives
    are lexically closer to the target than the gold premises are. That is precisely the condition
    under which a TYPED signal should beat a lexical one, and the ledger's fix clause names only two
    repairs, neither of them this.
  * **The premise-slot token budget.** A slot's rest is capped at `Lp - NAME_LP = 72` and averages
    23.39 tokens (`tests/unit/test_measure_corpus_shape.py`), so ~48.6 positions per slot are
    already `<pad>` — and the cross-attention mask's measured sparsity is 0.0000
    (`references/gpu/notes/packing.md`), so every position is computed regardless. A signature that
    fits in existing pad is free in FLOPs. Whether it fits is what the key-length distribution here
    decides.
  * **Heterogeneous premise slots.** The same pad, spent the other way. The two are alternatives;
    `tools/measure/slot_buckets.py` prices the other side.

WHAT A "KEY PATH" IS HERE
-------------------------
`mkPath` on the CONCLUSION, after `forallMetaTelescopeReducing` has turned every hypothesis into a
metavariable — which is exactly what `#discr_tree_key` does, and it means the `A_i` side is absent
by construction. So this pass paths the conclusion AND each binder's type separately, and records
each binder's `BinderInfo`, because the socket side is half the question.

Two properties of the key sequence that shape the encoding (both probe-pinned):

  * It is ~2/3 `star`. Instance-implicit args, proofs and most implicits are wildcards by design —
    those are sockets that fill themselves by typeclass search.
  * It carries NO universe levels, while `keysAsPattern` prints them anyway. So the compact
    rendering below is built from the `Key` constructors, never from the toolchain's own pattern
    string, which is both longer and unfaithful.

The emitted key string is capped at `--keep` keys per path. A discrimination tree matches by
descending from the root, so the first N keys ARE its top N levels — a depth-limited prefix is the
representation the data structure itself uses at every internal node. The TRUE length is recorded
separately, so nothing about the distribution is lost by the cap.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
from argparse import RawDescriptionHelpFormatter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: How many names go into one `#eval`. `premise_axioms.py` uses 400 for `#print axioms`; this
#: command is a pure MetaM loop with no per-name parsing, so it takes a bigger bite.
BATCH = 1000

#: Names are passed as STRINGS and mapped through `String.toName`, never as backtick literals —
#: mathlib carries names («») that are not writable as Lean identifiers in a list literal.
LEAN_TEMPLATE = r"""
open Lean Meta DiscrTree in
#eval show MetaM Unit from do
  let names : List String := [{names}]
  for s in names do
    let n := s.toName
    try
      let ci ← getConstInfo n
      let (mvars, bis, concl) ← withReducible <| forallMetaTelescopeReducing ci.type
      let ck ← mkPath concl
      let renderCap := fun (ks : Array Key) (cap : Nat) => Id.run do
        let mut out := ""
        let mut i := 0
        for k in ks do
          if i < cap then
            out := out ++ (match k with
              | .star => "*" | .other => "?" | .arrow => ">"
              | .lit _ => "#" | .fvar _ _ => "v" | .proj _ _ _ => "j"
              | .const c a => s!"{{c}}/{{a}} ")
          i := i + 1
        out
      let mut tele := ck.size
      let mut bikinds := ""
      let mut bkeys := ""
      for (m, bi) in mvars.zip bis do
        let bk ← mkPath (← inferType m)
        tele := tele + bk.size
        bikinds := bikinds ++ (match bi with
          | .instImplicit => "i" | .implicit => "m"
          | .strictImplicit => "s" | .default => "e")
        bkeys := bkeys ++ renderCap bk {tele_keep} ++ "\x1f"
      let compact := renderCap ck {keep}
      let head := match ck[0]? with
        | some (.const c a) => s!"{{c}}/{{a}}"
        | some .arrow => ">"
        | _ => "*"
      IO.println s!"SK\t{{n}}\t{{ck.size}}\t{{tele}}\t{{mvars.size}}\t{{bikinds}}\t{{head}}\t{{compact}}\t{{bkeys}}"
    catch _ =>
      IO.println s!"SKFAIL\t{{n}}"
"""

#: THE CONTENT-DEPTH FAMILY — the same alphabet, a different budget.
#:
#: `LEAN_TEMPLATE` above spends its budget the way `#discr_tree_key` does: flatten the conclusion
#: and keep the first `--keep` keys. Measured over 216,608 declarations, 52.1% of that emitted
#: prefix is `star` — the prefix is dominated by argument positions that are wildcards by design.
#: The content-depth rule spends the budget only on descent into an APPLICATION ARGUMENT: binders,
#: lets, projections and the application head are traversed free, and only an argument step costs
#: one of `--cdepth-budget`. Origin: `~/GraphTokennizer/gtok/expr/ast.py::cdepth` (with
#: `conclusion()` and `close_free_bvars()`), commit 05196dc, vendored not imported — the spin-off
#: and this repo do not import each other in either direction.
#:
#: Two rules make it comparable with `d8` rather than merely different:
#:   * the SAME conclusion object — `forallMetaTelescopeReducing` under `withReducible`, so both
#:     families path the same expression and only the traversal differs;
#:   * the SAME alphabet — `Name/arity` heads plus the six structural atoms, and the frontier at
#:     budget 0 is `*`, which is what a DiscrTree writes for a position it does not descend into.
#:     `split_keys` therefore inverts this rendering too, and `scmd.tok.sigatoms`'s frozen splice
#:     list applies unchanged.
#:
#: Only explicit arguments are descended into. That is not a shortcut: `elide(mode="pp")` is what
#: the GraphTokennizer measurement was made on, implicit and instance-implicit arguments are what
#: DiscrTree stars anyway, and they are the positions typeclass search fills by itself.
#:
#: THE GUARDS ARE MEASURED, NOT DEFENSIVE HABIT. A first version asked `getFunInfoNArgs` of every
#: application head and lost **367 of 3,000** sampled declarations (12.2%) to `goal ?[anonymous]`:
#: the heads `forallMetaTelescopeReducing` leaves are metavariables whose own type is an
#: unassigned metavariable. Asking only of a `.const` head, inside a `try`, and descending into
#: every argument of a non-const head took the same sample to **0 failures**. `whnfR` is guarded
#: for the same reason — a term it cannot reduce is walked unreduced rather than dropping the row.
CDEPTH_TEMPLATE = r"""
set_option maxHeartbeats 0 in
set_option maxRecDepth 4000 in
open Lean Meta in
private partial def cdAtoms (e0 : Expr) (r : Nat) : MetaM (Array String) := do
  let e ← (try whnfR e0 catch _ => pure e0)
  match e with
  | .forallE _ t b _ => do
      let a ← cdAtoms t r
      let c ← cdAtoms b r
      return #[">"] ++ a ++ c
  | .lam _ t b _ => do
      let a ← cdAtoms t r
      let c ← cdAtoms b r
      return #[">"] ++ a ++ c
  | .letE _ t v b _ => do
      let a ← cdAtoms t r
      let c ← cdAtoms v r
      let d ← cdAtoms b r
      return a ++ c ++ d
  | .proj _ _ s => do
      let a ← cdAtoms s r
      return #["j"] ++ a
  | .const c _ => return #[s!"{{c}}/0"]
  | .lit _ => return #["#"]
  | .fvar _ => return #["v"]
  | .mvar _ => return #["*"]
  | .bvar _ => return #["*"]
  | .sort _ => return #["?"]
  | .mdata _ e' => cdAtoms e' r
  | .app .. => do
      if r == 0 then return #["*"]
      let f := e.getAppFn
      let args := e.getAppArgs
      match f with
      | .const c _ => do
          let explicit : Array Bool ←
            (try
              let info ← getFunInfoNArgs f args.size
              pure (args.mapIdx fun i _ =>
                if h : i < info.paramInfo.size then info.paramInfo[i].binderInfo.isExplicit
                else true)
             catch _ => pure (args.map fun _ => true))
          let mut out := #[s!"{{c}}/{{args.size}}"]
          for i in [0:args.size] do
            if explicit[i]! then
              out := out ++ (← cdAtoms args[i]! (r - 1))
          return out
      | _ => do
          let head : String := match f with
            | .fvar _ => "v"
            | .mvar _ => "*"
            | .proj _ _ _ => "j"
            | .lit _ => "#"
            | _ => "?"
          let mut out := #[head]
          for a in args do
            out := out ++ (← cdAtoms a (r - 1))
          return out

open Lean in
private partial def cdPool (e : Expr) (acc : Array String) (fuel : Nat) : Array String :=
  if fuel == 0 then acc else
  match e with
  | .app .. =>
      let f := e.getAppFn
      let args := e.getAppArgs
      let acc := match f with
        | .const c _ => acc.push s!"{{c}}/{{args.size}}"
        | _ => acc
      args.foldl (fun a x => cdPool x a (fuel - 1)) acc
  | .forallE _ t b _ => cdPool b (cdPool t acc (fuel - 1)) (fuel - 1)
  | .lam _ t b _ => cdPool b (cdPool t acc (fuel - 1)) (fuel - 1)
  | .letE _ t v b _ => cdPool b (cdPool v (cdPool t acc (fuel - 1)) (fuel - 1)) (fuel - 1)
  | .proj _ _ s => cdPool s acc (fuel - 1)
  | .const c _ => acc.push s!"{{c}}/0"
  | .mdata _ e' => cdPool e' acc (fuel - 1)
  | _ => acc

open Lean Meta in
#eval show MetaM Unit from do
  let names : List String := [{names}]
  for s in names do
    let n := s.toName
    try
      let ci ← getConstInfo n
      let (_, _, concl) ← withReducible <| forallMetaTelescopeReducing ci.type
      let atoms ← cdAtoms concl {budget}
      -- `renderCap`'s contract, verbatim: a structural atom is one character with no separator,
      -- a const atom is `Name/arity ` space-terminated. `split_keys` inverts exactly this.
      let structural : Array String := #["*", "?", ">", "#", "v", "j"]
      let mut out := ""
      let mut i := 0
      for a in atoms do
        if i < {keep} then
          out := out ++ (if structural.contains a then a else a ++ " ")
        i := i + 1
      -- THE CONTROL'S POOL, exported here rather than derived later. The `cdepthrand` arm redraws
      -- every const atom of the channel from THE DECLARATION'S OWN constants, so the pool has to
      -- be a property of the declaration and it has to live in the same artifact under the same
      -- sha — a control assembled from a second bank would be reproducible only by accident.
      -- The walk is over the WHOLE type, not the conclusion: the redraw pool is what the
      -- statement is about, and the hypotheses are half of that.
      --
      -- IT IS A PLAIN LINEAR TRAVERSAL, and that is a correction rather than a preference. Reusing
      -- `cdAtoms` at budget 8 over a whole type spent ELEVEN MINUTES of one core on 300
      -- declarations (node1, 2026-08-25): free binder traversal under a budget that keeps
      -- re-descending is exponential on the terms that matter, and the emitted cap bounds only the
      -- output, never the walk. `cdPool` reduces nothing, spends no budget, and reads every
      -- constant exactly once with a depth fuel as the backstop. The pool wants the declaration's
      -- constants, not a shaped path, so nothing is lost.
      let poolAtoms := cdPool ci.type #[] {pool_budget}
      let mut pool := ""
      let mut seen : Array String := #[]
      for a in poolAtoms do
        if !structural.contains a && !seen.contains a && seen.size < {pool_cap} then
          seen := seen.push a
          pool := pool ++ a ++ " "
      IO.println s!"CD\t{{n}}\t{{atoms.size}}\t{{out}}\t{{pool}}"
    catch _ =>
      IO.println s!"CDFAIL\t{{n}}"
"""

KINDS = {"*": "star", "?": "other", ">": "arrow", "#": "lit", "v": "fvar", "j": "proj"}


def split_keys(compact: str) -> list[str]:
    """Split the compact rendering back into key atoms.

    A `const` atom is `Name/arity ` (space-terminated); every other kind is one character. The
    space terminator is what makes this unambiguous even though mathlib names contain `/` nowhere
    but do contain almost everything else.
    """
    out: list[str] = []
    i = 0
    n = len(compact)
    while i < n:
        c = compact[i]
        if c in KINDS:
            out.append(c)
            i += 1
        else:
            j = compact.find(" ", i)
            if j < 0:
                out.append(compact[i:])
                break
            out.append(compact[i:j])
            i = j + 1
    return out


def parse_rows(lines: "list[str]") -> tuple[list[dict], set[str], list[str]]:
    """`(rows, names Lean printed, names it printed as FAILED)` from one command's output lines.

    Both passes parse the same way — the main sweep and the retry — so this is one function rather
    than two copies that can drift. A name Lean never printed at all is NOT decided here: the
    caller knows which names it asked for, and the difference between "asked and not answered" and
    "answered with a failure" is exactly what the retry pass exists to resolve.
    """
    rows: list[dict] = []
    seen: set[str] = set()
    failed: list[str] = []
    for line in lines:
        if line.startswith("CD\t"):
            f = line.split("\t")
            if len(f) < 4:
                continue
            _, name, nk, compact = f[:4]
            atoms = split_keys(compact)
            rows.append({"name": name, "n_keys": int(nk), "keys": compact,
                         "const_pool": split_keys(f[4]) if len(f) > 4 else [],
                         "head": atoms[0] if atoms else "*"})
            seen.add(name)
        elif line.startswith("SK\t"):
            f = line.split("\t")
            if len(f) < 8:
                continue
            _, name, nk, tele, nb, bik, head, compact = f[:8]
            bkeys = f[8] if len(f) > 8 else ""
            rows.append({"name": name, "n_keys": int(nk), "n_tele_keys": int(tele),
                         "n_binders": int(nb), "binder_kinds": bik,
                         "head": head, "keys": compact,
                         "binder_keys": [b for b in bkeys.split("\x1f") if b != ""]})
            seen.add(name)
        elif line.startswith(("CDFAIL\t", "SKFAIL\t")):
            name = line.split("\t")[1]
            seen.add(name)
            failed.append(name)
    return rows, seen, failed


def dist(vals: list[int]) -> dict[str, float]:
    if not vals:
        return {}
    s = sorted(vals)
    n = len(s)

    def p(q: int) -> int:
        return s[min(n - 1, (n * q) // 100)]

    return {"n": n, "mean": sum(s) / n, "p50": p(50), "p75": p(75), "p90": p(90),
            "p95": p(95), "p99": p(99), "max": s[-1]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0,
                    help="stop after N premises (0 = the whole cited universe)")
    ap.add_argument("--names-file", default="",
                    help="one name per line; extract exactly these instead of the cited universe. "
                         "The ranking arms need keys for the QUERY targets, which are a different "
                         "population from the premises they are ranked against.")
    ap.add_argument("--query-targets", action="store_true",
                    help="write to the QUERY artifact names (query_summary.json / "
                         "query_keys.jsonl) rather than the premise ones, so a target extraction "
                         "cannot overwrite the premise universe it will be ranked against")
    ap.add_argument("--keep", type=int, default=48,
                    help="cap the emitted key string at N keys; the true length is recorded anyway")
    ap.add_argument("--tele-keep", type=int, default=4,
                    help="cap each BINDER's emitted key path at N keys (the telescope channel; "
                         "the C4 arm that measured +0.041 MRR rendered depth-4 paths)")
    ap.add_argument("--export", action="store_true",
                    help="write the S30 training artifact to $corpus_root/sigkeys_v1/ "
                         "(sigkeys.jsonl + summary.json, sha recorded). In this mode --names-file "
                         "UNIONS with the cited universe instead of replacing it, because the "
                         "artifact must cover premises AND targets AND distractors; --query-targets "
                         "is refused (one artifact, one population, one sha).")
    ap.add_argument("--content-depth", action="store_true",
                    help="export the CONTENT-DEPTH family instead of the DiscrTree one: the same "
                         "conclusion, the same alphabet, but the budget spent only on descent into "
                         "an application argument (CDEPTH_TEMPLATE). Writes its own artifact "
                         "directory, so sigkeys_v1 is never touched.")
    ap.add_argument("--cdepth-budget", type=int, default=3,
                    help="argument-descent budget b. Measured over 3,000 declarations: b=1 gives "
                         "3.19 atoms mean, b=2 6.31, b=3 8.82 (p99 23, max 51) — every rung inside "
                         "the 72-token rest, so this cap does not bind the way --keep does for d8")
    ap.add_argument("--cdepth-pool-budget", type=int, default=64,
                    help="DEPTH FUEL for the control's redraw pool: a plain linear walk of the "
                         "whole type collecting `Name/arity` atoms, deduplicated. Not a content "
                         "budget — the pool wants the declaration's constants, not a shaped path. "
                         "64 is a backstop against a pathological term, not a shaping choice "
                         "(measured type depths run to 78 in the sibling corpus)")
    ap.add_argument("--cdepth-pool-cap", type=int, default=128,
                    help="cap the redraw pool at N distinct const atoms")
    ap.add_argument("--cdepth-keep", type=int, default=48,
                    help="cap the emitted content-depth string at N atoms; the true length is "
                         "recorded anyway")
    ap.add_argument("--batch", type=int, default=BATCH)
    ap.add_argument("--retry-batch", type=int, default=25,
                    help="re-ask unresolved names in batches of N (0 = no retry pass). A batch "
                         "that loses its tail and a name that cannot resolve are indistinguishable "
                         "in one pass; this separates them")
    ap.add_argument("--out", default="", help="summary JSON (default: $data_root/data/...)")
    ap.add_argument("--rows-out", default="", help="per-premise JSONL (default: beside the summary)")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.lean.corpus import DEPS_DIR, SIGKEYS_CDEPTH_DIR, SIGKEYS_DIR, cited_premise_counts
    from scmd.lean.repl import LeanPaths, ReplSession

    if args.content_depth and args.query_targets:
        print("--content-depth and --query-targets are exclusive: the content-depth pass exists to "
              "produce the channel artifact, and the query-target survey reads the DiscrTree family",
              file=sys.stderr)
        return 2

    if args.export and args.query_targets:
        print("--export and --query-targets are exclusive: the export IS one artifact over one "
              "population with one sha, never two files racing for the name", file=sys.stderr)
        return 2

    cfg = load_host_config()
    deps = Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl"
    if not deps.exists():
        print(f"no deps artifact at {deps}", file=sys.stderr)
        return 2

    counts = cited_premise_counts(deps)
    file_names = ({ln.strip() for ln in Path(args.names_file).read_text().splitlines()
                   if ln.strip()} if args.names_file else set())
    if args.export:
        # The artifact must resolve every name assembly can look up: cited premises (the gold and
        # distractor banks draw from them) UNION the targets a caller hands in (`decls.txt`).
        names = sorted(set(counts) | file_names)
    elif args.names_file:
        names = sorted(file_names)
    else:
        names = sorted(counts)
    if args.limit:
        names = names[: args.limit]
    print(f"{len(names)} cited premises from {deps}", file=sys.stderr)

    if args.export:
        # The content-depth family gets its OWN directory. Extending sigkeys_v1's rows in place
        # would mutate the bytes `scmd.tok.sigatoms` cites for its splice provenance and the bytes
        # every d8/tele shard manifest names by sha — `run.py`'s drift guard would then refuse the
        # very shards that are already built. A sibling artifact costs one directory and keeps both
        # families reproducible from their own bytes.
        art_dir = SIGKEYS_CDEPTH_DIR if args.content_depth else SIGKEYS_DIR
        out = Path(args.out) if args.out else (
            Path(cfg.corpus_root) / art_dir / "summary.json")
        rows_out = Path(args.rows_out) if args.rows_out else out.with_name("sigkeys.jsonl")
    else:
        stem = "query_summary.json" if args.query_targets else "summary.json"
        out = Path(args.out) if args.out else (
            Path(cfg.data_root) / "data" / "signature_keys" / stem)
        rows_out = Path(args.rows_out) if args.rows_out else out.with_name(
            "query_keys.jsonl" if args.query_targets else "keys.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)

    retry_batch = int(args.retry_batch)
    t0 = time.time()
    session = ReplSession(LeanPaths.from_host(cfg))
    rows: list[dict] = []
    failed: list[str] = []
    try:
        r = session.import_mathlib(timeout_s=cfg.lean.repl_import_timeout_s)
        if not r.ok or session.base_env is None:
            print("import Mathlib failed", file=sys.stderr)
            return 2
        env = session.base_env
        for start in range(0, len(names), args.batch):
            chunk = names[start: start + args.batch]
            lit = ", ".join(json.dumps(x) for x in chunk)
            if args.content_depth:
                src = CDEPTH_TEMPLATE.format(names=lit, budget=args.cdepth_budget,
                                             keep=args.cdepth_keep,
                                             pool_budget=args.cdepth_pool_budget,
                                             pool_cap=args.cdepth_pool_cap)
            else:
                src = LEAN_TEMPLATE.format(names=lit, keep=args.keep, tele_keep=args.tele_keep)
            res = session.run(src, env=env, timeout_s=1800)
            batch_rows, got, batch_failed = parse_rows(
                [ln for m in res.messages for ln in (m.get("data") or "").splitlines()])
            rows.extend(batch_rows)
            failed.extend(batch_failed)
            # Matched by the name Lean printed, never by position — one unresolvable name must not
            # silently shift every later row onto the wrong premise.
            for miss in chunk:
                if miss not in got:
                    failed.append(miss)
            print(f"  {start + len(chunk)}/{len(names)}  rows={len(rows)} failed={len(failed)}",
                  file=sys.stderr)

        # ── THE RETRY PASS, AND WHY A BATCH-SIZED HOLE NEEDS ONE ─────────────────────────────────
        # The 2026-08-25 content-depth export lost 126 names in ONE batch (7,001-8,000 of 218,337),
        # every one of them `AlgebraicGeometry.*` with a mean d8 key length of 78 against the
        # corpus's 33 — the biggest terms there are, sorted into one contiguous block. Each of them
        # resolves in isolation in under a second, so the batch did not contain a bad name: it lost
        # its TAIL, the way a command that runs out of its window does. Above, a name Lean never
        # printed is counted failed, which is right, and is also indistinguishable from a genuinely
        # unresolvable one. Re-asking in small batches separates the two: what fails alone is
        # unresolvable, what succeeds alone was collateral. Without this the artifact silently
        # under-covers exactly the largest premises, which is the correlation least safe to have.
        if failed and retry_batch:
            todo = sorted(set(failed))
            print(f"retrying {len(todo)} unresolved names in batches of {retry_batch}",
                  file=sys.stderr)
            failed = []
            for start in range(0, len(todo), retry_batch):
                chunk = todo[start: start + retry_batch]
                lit = ", ".join(json.dumps(x) for x in chunk)
                if args.content_depth:
                    src = CDEPTH_TEMPLATE.format(names=lit, budget=args.cdepth_budget,
                                                 keep=args.cdepth_keep,
                                                 pool_budget=args.cdepth_pool_budget,
                                                 pool_cap=args.cdepth_pool_cap)
                else:
                    src = LEAN_TEMPLATE.format(names=lit, keep=args.keep,
                                               tele_keep=args.tele_keep)
                res = session.run(src, env=env, timeout_s=1800)
                batch_rows, got, batch_failed = parse_rows(
                    [ln for m in res.messages for ln in (m.get("data") or "").splitlines()])
                rows.extend(batch_rows)
                failed.extend(batch_failed)
                for miss in chunk:
                    if miss not in got:
                        failed.append(miss)
            print(f"  after retry: rows={len(rows)} failed={len(failed)}", file=sys.stderr)
    finally:
        session.close()
    wall = time.time() - t0

    kind_census: dict[str, int] = {}
    n_const = 0
    for row in rows:
        for atom in split_keys(row["keys"]):
            k = KINDS.get(atom, "const")
            kind_census[k] = kind_census.get(k, 0) + 1
            if k == "const":
                n_const += 1

    doc = {
        "population": {
            "cited_premises": len(counts),
            "requested": len(names),
            "resolved": len(rows),
            "failed": len(failed),
            "failed_sample": sorted(failed)[:20],
        },
        "conclusion_keys": dist([r["n_keys"] for r in rows]),
        "telescope_keys": dist([r["n_tele_keys"] for r in rows if "n_tele_keys" in r]),
        "binders": dist([r["n_binders"] for r in rows if "n_binders" in r]),
        # The census is over the EMITTED prefix (capped at --keep), which is what any encoding
        # would actually carry. Stated rather than inferred, because a census over full paths
        # would be a different number and the difference is the long tail.
        "kind_census_over_emitted_prefix": dict(sorted(kind_census.items())),
        "kind_frac_over_emitted_prefix": {
            k: v / max(1, sum(kind_census.values())) for k, v in sorted(kind_census.items())},
        "binder_kind_census": _binder_census([r for r in rows if "binder_kinds" in r]),
        "head_symbol_top": _top_heads(rows),
        "rule": (
            ("A content-depth path walks the SAME conclusion — `forallMetaTelescopeReducing` under "
             "`withReducible` — but spends its budget only on descent into an application "
             "argument; binders, lets, projections and the application head are free, and only "
             "EXPLICIT arguments are descended into. The frontier at budget 0 is `*`, so the "
             "alphabet is the DiscrTree one and `scmd.tok.sigatoms`'s splice list applies "
             f"unchanged. Budget b = {args.cdepth_budget}; `keys` is capped at "
             f"{args.cdepth_keep} atoms, `n_keys` is the true length. Origin of the rule: "
             "GraphTokennizer `gtok/expr/ast.py::cdepth`, vendored not imported.")
            if args.content_depth else
            ("A key path is `mkPath` on the CONCLUSION after `forallMetaTelescopeReducing`, "
             "which is what `#discr_tree_key` indexes and what `simp`/`exact?` match on. The "
             "telescope count adds one `mkPath` per binder type. `keys` is the compact "
             f"rendering capped at {args.keep} keys; `n_keys` is the true, uncapped length.")),
        "family": "cdepth" if args.content_depth else "discrtree",
        "keep": args.cdepth_keep if args.content_depth else args.keep,
        "host": socket.gethostname(),
        "wall_s": round(wall, 1),
        "premises_per_s": round(len(rows) / wall, 1) if wall else 0.0,
    }

    with rows_out.open("w", encoding="utf-8") as fh:
        for row in rows:
            if args.export and args.content_depth:
                # `cdepth_keys` rather than `conclusion_keys`: a consumer that reaches for the
                # wrong field gets a KeyError, not a silently different channel. The budget rides
                # on every row for the same reason — a b=2 artifact and a b=3 artifact are
                # different corpora and must not be distinguishable only by their directory name.
                row = {"name": row["name"], "head": row["head"], "n_keys": row["n_keys"],
                       "cdepth_budget": args.cdepth_budget,
                       "cdepth_keys": split_keys(row["keys"]),
                       "const_pool": row["const_pool"]}
            elif args.export:
                row = {"name": row["name"], "head": row["head"], "n_keys": row["n_keys"],
                       "n_tele_keys": row["n_tele_keys"], "n_binders": row["n_binders"],
                       "binder_kinds": row["binder_kinds"],
                       "conclusion_keys": split_keys(row["keys"]),
                       "binder_keys": [split_keys(b) for b in row["binder_keys"]]}
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    if args.export:
        import hashlib
        doc["tele_keep"] = args.tele_keep
        doc["export"] = True
        doc["sigkeys_sha"] = hashlib.sha256(rows_out.read_bytes()).hexdigest()
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"\nwrote {out} and {rows_out}", file=sys.stderr)
    print(f"  resolved {len(rows)}/{len(names)} in {wall:.1f}s "
          f"({doc['premises_per_s']}/s), {len(failed)} failed", file=sys.stderr)
    ck = doc["conclusion_keys"]
    print(f"  conclusion keys: mean {ck.get('mean', 0):.2f} p50 {ck.get('p50')} "
          f"p90 {ck.get('p90')} max {ck.get('max')}", file=sys.stderr)
    print(f"  star fraction: {doc['kind_frac_over_emitted_prefix'].get('star', 0):.4f}",
          file=sys.stderr)
    return 0


def _binder_census(rows: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    long = {"i": "instImplicit", "m": "implicit", "s": "strictImplicit", "e": "explicit"}
    for r in rows:
        for c in r["binder_kinds"]:
            k = long.get(c, c)
            out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


def _top_heads(rows: list[dict], n: int = 25) -> list[list]:
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["head"]] = counts.get(r["head"], 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
    return [[k, v] for k, v in top]


if __name__ == "__main__":
    os.environ.setdefault("PYTHONNOUSERSITE", "1")
    raise SystemExit(main())

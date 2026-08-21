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
    ap.add_argument("--batch", type=int, default=BATCH)
    ap.add_argument("--out", default="", help="summary JSON (default: $data_root/data/...)")
    ap.add_argument("--rows-out", default="", help="per-premise JSONL (default: beside the summary)")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.lean.corpus import DEPS_DIR, SIGKEYS_DIR, cited_premise_counts
    from scmd.lean.repl import LeanPaths, ReplSession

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
        out = Path(args.out) if args.out else (
            Path(cfg.corpus_root) / SIGKEYS_DIR / "summary.json")
        rows_out = Path(args.rows_out) if args.rows_out else out.with_name("sigkeys.jsonl")
    else:
        stem = "query_summary.json" if args.query_targets else "summary.json"
        out = Path(args.out) if args.out else (
            Path(cfg.data_root) / "data" / "signature_keys" / stem)
        rows_out = Path(args.rows_out) if args.rows_out else out.with_name(
            "query_keys.jsonl" if args.query_targets else "keys.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)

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
            src = LEAN_TEMPLATE.format(names=lit, keep=args.keep, tele_keep=args.tele_keep)
            res = session.run(src, env=env, timeout_s=1800)
            got = set()
            for m in res.messages:
                for line in (m.get("data") or "").splitlines():
                    if line.startswith("SK\t"):
                        f = line.split("\t")
                        if len(f) < 8:
                            continue
                        _, name, nk, tele, nb, bik, head, compact = f[:8]
                        bkeys = f[8] if len(f) > 8 else ""
                        rows.append({"name": name, "n_keys": int(nk), "n_tele_keys": int(tele),
                                     "n_binders": int(nb), "binder_kinds": bik,
                                     "head": head, "keys": compact,
                                     "binder_keys": [b for b in bkeys.split("\x1f") if b != ""]})
                        got.add(name)
                    elif line.startswith("SKFAIL\t"):
                        failed.append(line.split("\t")[1])
                        got.add(line.split("\t")[1])
            # Matched by the name Lean printed, never by position — one unresolvable name must not
            # silently shift every later row onto the wrong premise.
            for miss in chunk:
                if miss not in got:
                    failed.append(miss)
            print(f"  {start + len(chunk)}/{len(names)}  rows={len(rows)} failed={len(failed)}",
                  file=sys.stderr)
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
        "telescope_keys": dist([r["n_tele_keys"] for r in rows]),
        "binders": dist([r["n_binders"] for r in rows]),
        # The census is over the EMITTED prefix (capped at --keep), which is what any encoding
        # would actually carry. Stated rather than inferred, because a census over full paths
        # would be a different number and the difference is the long tail.
        "kind_census_over_emitted_prefix": dict(sorted(kind_census.items())),
        "kind_frac_over_emitted_prefix": {
            k: v / max(1, sum(kind_census.values())) for k, v in sorted(kind_census.items())},
        "binder_kind_census": _binder_census(rows),
        "head_symbol_top": _top_heads(rows),
        "rule": ("A key path is `mkPath` on the CONCLUSION after `forallMetaTelescopeReducing`, "
                 "which is what `#discr_tree_key` indexes and what `simp`/`exact?` match on. The "
                 "telescope count adds one `mkPath` per binder type. `keys` is the compact "
                 f"rendering capped at {args.keep} keys; `n_keys` is the true, uncapped length."),
        "keep": args.keep,
        "host": socket.gethostname(),
        "wall_s": round(wall, 1),
        "premises_per_s": round(len(rows) / wall, 1) if wall else 0.0,
    }

    with rows_out.open("w", encoding="utf-8") as fh:
        for row in rows:
            if args.export:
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

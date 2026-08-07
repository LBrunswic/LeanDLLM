"""GAP-M1-006: what would repairing the `where`-field-head rule cost R1's `deps_removed_floor`?

THE QUESTION THIS EXISTS TO ANSWER, AND WHY IT IS A MEASUREMENT AND NOT A PATCH
──────────────────────────────────────────────────────────────────────────────
GAP-RUNS-009's Phase 1 pre-flight scored 65/67 and both failures were one mechanism: stage 1 reads
the field LABEL of a `where`-clause field definition as a term reference (`scmd/lean/verify.py`
`_challengeable`, the site that already defers a tactic-head atom for the same reason). The repair
is small. Taking it blind is not, because `admissibility` may only be wrong by being TOO PERMISSIVE
— so removing an atom from the challengeable set can only move a verdict inadmissible -> admissible,
and R1's `deps_removed_floor` counts exactly the rows that must come back inadmissible when `BASE`
is emptied. The floor can therefore only FALL. That is the same interaction GAP-RUNS-008's corrected
`fix` clause measured for the non-theorem filter (7,123 rows, 0.9076 -> 0.8551) and refused on.

So this pass measures both floors over the same rows in one walk and changes nothing. It does NOT
edit `verify.py`: the counterfactual is built by filtering the atom list the way the proposed
`_challengeable` change would, then calling the SAME `_resolve`. Two resolvers is the bug
`_resolve`'s own docstring refuses, and a probe that reimplements resolution would measure itself.

TWO VARIANTS, because the narrow one may be enough
──────────────────────────────────────────────────
`strict` additionally requires `where` in the statement, so the rule cannot fire on a declaration
that is not structure-style at all. `loose` keys only on the proof text. Both are reported: if they
agree, the extra condition buys nothing and the simpler rule is the one to ship.

RUN (CPU, no REPL, ~2 min over corpus_v2's population):
    python tools/measure/field_head_floor.py [--limit N]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from scmd.common.paths import load_host_config
from scmd.lean.ambient import NameUniverse
from scmd.lean.corpus import ARTIFACT_DIRS
from scmd.lean.deps import lean_atoms
from scmd.lean.verify import Target, _challengeable, _is_tactic_mode, _resolve, local_binders

#: An identifier that OPENS the proof text and is followed, after optional parameters, by `:=`.
#: `scmd.tok.align._is_binding_before_assign` does not reach this shape: it anchors on `(`/`{`/`,`
#: immediately before and `:=` immediately after, and a field head has neither.
_HEAD = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_'!?]*)(?:[ \t]+[^:=\n][^\n]*?)?[ \t]*:=")

#: Heads that open a TERM or TACTIC and merely happen to be followed by `:=`. Without this the rule
#: eats `let x := e` and `have h := e`, which is how the first cut of this scan read 16.63%/5.68%
#: against the corrected 11.22%/0.39%.
_KEYWORDS = frozenset({
    "let", "have", "show", "suffices", "fun", "by", "calc", "match", "if", "then", "else", "do",
    "open", "set", "obtain", "rcases", "rintro", "refine", "exact", "intro", "intros", "apply",
    "simp", "cases", "induction", "conv", "with", "where", "return", "try", "first", "repeat",
})


def field_head_span(proof: str, stmt: str, *, strict: bool) -> tuple[int, int] | None:
    """`(start, end)` of the field-label atom this stage must not challenge, or None."""
    if strict and not re.search(r"\bwhere\b", stmt or ""):
        return None
    m = _HEAD.match(proof)
    if m is None or m.group(1) in _KEYWORDS:
        return None
    return m.start(1), m.end(1)


def _outside(proof: str, target: Target, universe: NameUniverse,
             drop: tuple[int, int] | None) -> tuple[str, ...]:
    """`admissibility(proof, target, base=(), universe)`'s `outside_base`, optionally dropping one
    atom. Mirrors the shipped body line for line so the two arms differ ONLY by `drop`.

    It deliberately does NOT pass `stmt_source` into `_challengeable`, so this pass measures the
    same two arms whatever `verify.FIELD_HEAD_RULE` is set to. A measurement whose baseline moves
    when the thing it is pricing gets switched on cannot price it twice.
    """
    binders = local_binders(target.stmt_source, proof)
    atoms = _challengeable(lean_atoms(proof), proof, tactic_mode=_is_tactic_mode(proof))
    if drop is not None:
        lo, hi = drop
        atoms = [a for a in atoms if not (a.char_start == lo and a.char_end == hi)]
    r = _resolve(atoms, target, universe, binders)
    return tuple(sorted((set(r.deps) - set(r.ambiguous))))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=0, help="stop after N eligible rows (a smoke)")
    ap.add_argument("--out", default="", help="write the JSON result here as well as to stdout")
    args = ap.parse_args()

    cfg = load_host_config(None)
    corpus = Path(cfg.corpus_root)
    records = corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps_path = corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    universe = NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv")

    deps_by_name: dict[str, tuple[str, ...]] = {}
    with deps_path.open(encoding="utf-8") as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                deps_by_name[d["full_name"]] = tuple(d.get("deps") or ())

    st = {k: 0 for k in ("n_blocks", "n_eligible", "n_inadmissible", "n_head_strict",
                         "n_head_loose", "n_flip_strict", "n_flip_loose")}
    flips: list[dict[str, object]] = []

    with records.open(encoding="utf-8") as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                if not (d.get("is_thm") and d.get("proof_source")):
                    continue
                st["n_blocks"] += 1
                gold = deps_by_name.get(d["full_name"], ())
                if not gold:                      # `deps_removed_floor` skips these: no BASE to empty
                    continue
                st["n_eligible"] += 1
                proof, stmt = d["proof_source"], d.get("stmt_source") or ""
                t = Target(full_name=d["full_name"], source_name=d.get("source_name") or "",
                           module=d.get("module") or "", stmt_source=stmt,
                           prefix_source=d.get("prefix_source") or "",
                           opens=tuple(d.get("opens") or ()))
                base_out = _outside(proof, t, universe, None)
                if base_out:
                    st["n_inadmissible"] += 1
                for tag, strict in (("strict", True), ("loose", False)):
                    span = field_head_span(proof, stmt, strict=strict)
                    if span is None:
                        continue
                    st[f"n_head_{tag}"] += 1
                    if base_out and not _outside(proof, t, universe, span):
                        st[f"n_flip_{tag}"] += 1
                        if tag == "strict" and len(flips) < 25:
                            flips.append({"decl": d["full_name"], "was": list(base_out),
                                          "proof": proof[:120]})
                if args.limit and st["n_eligible"] >= args.limit:
                    break
            else:
                continue
            break

    n = st["n_eligible"] or 1
    res = dict(st)
    res["floor_shipped"] = round(st["n_inadmissible"] / n, 6)
    for tag in ("strict", "loose"):
        res[f"floor_if_{tag}"] = round((st["n_inadmissible"] - st[f"n_flip_{tag}"]) / n, 6)
        res[f"delta_{tag}"] = round(res[f"floor_if_{tag}"] - res["floor_shipped"], 6)
    res["flip_examples"] = flips
    text = json.dumps(res, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

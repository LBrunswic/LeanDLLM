#!/usr/bin/env python3
"""Classify the deps the elaborator's `usedConstants` does NOT confirm (WORK_REVIEW WR-07).

WHY THIS EXISTS
───────────────
The plan's criterion for dependency extraction is universal — *"every dep ∈ ∪ usedConstants"*. What
shipped is `deps_confirmed_frac_tactic_min = 0.80`, measured 0.8437: 60,167 of 384,943 deps of
tactic-mode proofs are written in the source and absent from the elaborated term.

The stated reason is sound in kind — a `simp [foo]` argument that never fires is written, must be in
`BASE` for the human proof to elaborate, and leaves no trace in the proof term. It does not on its
own justify *this* residue, because nobody had measured what fraction of the 60,167 it accounts for.
If unfired simp arguments are 5% of them, the other 95% is an extractor defect wearing a correct
explanation, and it would inflate every `BASE` with names the proof never needed — the Appendix-A4
over-count arriving by a different route.

WHAT IT MEASURES
────────────────
For a sample of files it re-runs the S3 extraction and, for every unconfirmed dep, finds the source
token that produced it and classifies where that token sits:

  * `tactic-arg`   — inside a `[...]` list attached to a tactic (`simp [foo]`, `rw [bar]`,
                     `simp only [baz]`). This is the bucket the explanation names.
  * `term`         — anywhere else in the proof: an `exact`, a `calc` step, an argument position.
                     A name here that the term does not use is the direction that would be a defect.

`term` is not automatically wrong — `Finset.card_pos` written in a `have` that a later tactic
discharges by another route is genuinely written and genuinely absent from the term — so this reports
a distribution rather than a pass/fail. The number that matters is whether `tactic-arg` dominates.

Sampled by design: the corpus records carry counts, not the unconfirmed NAMES, and re-running 8,169
files to add one field is a 100-minute pass for a question a sample answers.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.lean.ambient import NameUniverse              # noqa: E402
from scmd.lean.deps import lean_atoms                   # noqa: E402
from scmd.lean.fixtures import _walk                    # noqa: E402
from scmd.lean.repl import LeanPaths, ReplSession       # noqa: E402

#: Tactics whose bracketed argument list names lemmas rather than terms. These are exactly the ones
#: whose arguments can be written and never fire.
_ARG_TACTICS: frozenset[str] = frozenset({
    "simp", "simp_all", "simp_rw", "simpa", "rw", "rwa", "norm_num", "field_simp", "aesop",
    "push_cast", "norm_cast", "unfold", "gcongr", "nth_rewrite", "nth_rw", "omega", "decide",
})


def bracket_spans(src: str) -> list[tuple[int, int]]:
    """`[...]` ranges whose bracket is attached to a tactic in `_ARG_TACTICS`.

    Scans for the tactic token, skips whitespace and a `only`/`+config` modifier, and takes the
    matching bracket. Nested brackets are matched by depth so `simp [Finset.sum_congr rfl fun x _ =>
    h [i]]` does not terminate early.
    """
    out: list[tuple[int, int]] = []
    atoms = lean_atoms(src)
    for a in atoms:
        if a.text not in _ARG_TACTICS:
            continue
        i = a.char_end
        while i < len(src):
            if src[i].isspace():
                i += 1
            elif src.startswith("only", i):
                i += 4
            elif src[i] in "+-" and i + 1 < len(src) and src[i + 1].isalpha():
                i += 1
                while i < len(src) and (src[i].isalnum() or src[i] == "_"):
                    i += 1
            else:
                break
        if i < len(src) and src[i] == "[":
            depth, j = 0, i
            while j < len(src):
                if src[j] == "[":
                    depth += 1
                elif src[j] == "]":
                    depth -= 1
                    if depth == 0:
                        out.append((i, j + 1))
                        break
                j += 1
    return out


def classify(proof: str, name: str, source_tokens: dict[str, list[int]]) -> str:
    """`tactic-arg` when every written occurrence of the dep's token is inside such a list."""
    spans = bracket_spans(proof)
    positions = source_tokens.get(name) or []
    if not positions:
        return "no-token"
    inside = sum(1 for p in positions if any(lo <= p < hi for lo, hi in spans))
    if inside == len(positions):
        return "tactic-arg"
    return "mixed" if inside else "term"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--files", type=int, default=40, help="how many files to sample")
    ap.add_argument("--target", type=int, default=100, help="stop after this many unconfirmed deps")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    paths = LeanPaths.from_host(cfg)
    universe = NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv")
    root = Path(cfg.lean.mathlib_root)

    buckets: Counter[str] = Counter()
    examples: dict[str, list[str]] = {}
    n_deps = n_unconf = n_proofs = 0

    for _path, rows in _walk(lambda: ReplSession(paths), root, universe,
                             seed=args.seed, max_files=args.files, recycle_after=6,
                             with_confirmed=True):
        for row in rows:
            if not row["has_tactic_proof"] or not row["deps"]:
                continue
            n_proofs += 1
            n_deps += len(row["deps"])
            proof = row["proof_source"] or ""
            # Where each dep's token is written. The dep is a FULL name; the source may write any
            # suffix of it, so match on the last component and on the whole name.
            tokens: dict[str, list[int]] = {}
            atoms = lean_atoms(proof)
            for d in row["deps"]:
                last = d.rsplit(".", 1)[-1]
                tokens[d] = [a.char_start for a in atoms
                             if a.text == d or a.text == last or a.text.endswith("." + last)]
            for d in row["deps"]:
                if d in (row.get("confirmed") or ()):
                    continue
                n_unconf += 1
                b = classify(proof, d, tokens)
                buckets[b] += 1
                examples.setdefault(b, [])
                if len(examples[b]) < 4:
                    examples[b].append(f"{row['full_name']} :: {d}")
        if n_unconf >= args.target:
            break

    total = sum(buckets.values()) or 1
    print(f"\nsampled {n_proofs} tactic-mode proofs, {n_deps} deps, {n_unconf} unconfirmed")
    for k, v in buckets.most_common():
        print(f"  {k:12s} {v:5d}  {v / total:6.1%}")
        for e in examples.get(k, []):
            print(f"       {e}")
    if args.out:
        Path(args.out).write_text(json.dumps(
            {"n_proofs": n_proofs, "n_deps": n_deps, "n_unconfirmed": n_unconf,
             "buckets": dict(buckets), "examples": examples}, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
